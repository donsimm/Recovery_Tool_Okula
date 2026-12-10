"""Datei-Backups (Tool-Seite): Auswahl, Ablage auf dem NAS, Zurückspielen und Herunterladen.

Ablage:  NAS/Backups/<Gerät>/<JJJJ-MM-TT_HHMM>/
             okula-backup.json      Beschreibung (Gerät, Auswahl, Anzahl, übersprungene Dateien)
             dateien.tsv            je Datei: SHA-256, Grösse, Änderungszeit, Pfad
             Dateien/<Partition>/…  bei Ablage „Dateien“ (im Reiter Dateien durchsuchbar)
             backup.tar.zst         bei Ablage „Archiv“
Pfade im Backup beginnen mit dem Partitionsnamen, z. B. „sda3/Users/Anna/Documents/Offerte.docx“.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable, Iterator

from okula_recovery import agentclient, nas, nasfiles, wire

BACKUP_DIR = "Backups"
MANIFEST = "okula-backup.json"
INDEX = "dateien.tsv"
FILES_DIR = "Dateien"
ARCHIVE = "backup.tar.zst"
RESTORE_DIR = "Okula-Wiederherstellung"
FRAME_READ = 4 * 1024 * 1024
TIMEOUT_TRANSFER = 900     # Sekunden ohne Daten vom Agent (Bitmap lesen, Schätzung)
TIMEOUT_REPLY = 300        # Standard-Antwortzeit auf eine Anfrage

# Benutzerdaten (Windows): Kategorie → (Anzeige, Pfade relativ zum Benutzerordner; Platzhalter erlaubt)
WINDOWS_CATEGORIES = {
    "desktop": ("Desktop", ["Desktop"]),
    "documents": ("Dokumente", ["Documents"]),
    "pictures": ("Bilder", ["Pictures"]),
    "music": ("Musik", ["Music"]),
    "videos": ("Videos", ["Videos"]),
    "downloads": ("Downloads", ["Downloads"]),
    "favorites": ("Favoriten und Links", ["Favorites", "Links"]),
    "onedrive": ("OneDrive (lokale Kopie)", ["OneDrive", "OneDrive - *"]),
    "outlook": ("Outlook-Datendateien (PST)", ["AppData/Local/Microsoft/Outlook/*.pst",
                                               "AppData/Roaming/Microsoft/Outlook/*.pst"]),
    "browser": ("Browser-Lesezeichen (Chrome, Edge, Firefox)",
                ["AppData/Local/Google/Chrome/User Data/*/Bookmarks",
                 "AppData/Local/Microsoft/Edge/User Data/*/Bookmarks",
                 "AppData/Roaming/Mozilla/Firefox/Profiles/*/places.sqlite",
                 "AppData/Roaming/Mozilla/Firefox/Profiles/*/favicons.sqlite"]),
}
DEFAULT_CATEGORIES = ("desktop", "documents", "pictures", "music", "videos", "downloads", "favorites", "outlook",
                      "browser")

# OneDrive (Known Folder Move) leitet diese Ordner um – das Backup mit Standard-Kategorien verpasst sie dann
KNOWN_FOLDERS = ("desktop", "documents", "pictures")
ONEDRIVE_HINT = ("Gesichert werden nur lokal vorhandene Dateien (nicht „nur online“) – OneDrive vorher auf "
                 "„Alles aktuell“ bringen.")
ONEDRIVE_BUTTON = "OneDrive mitsichern"
# Anmeldedaten sind pro Benutzer und Gerät verschlüsselt – ein Datei-Backup kann sie nicht übernehmen
CREDENTIALS_HINT = ("Gespeicherte Kennwörter (Remote Desktop, Netzlaufwerke, WLAN) werden nicht übernommen – "
                    "vorher notieren.")
CREDENTIALS_RESTORE_NOTE = ("Hinweis: Gespeicherte Kennwörter (Remote Desktop, Netzlaufwerke, WLAN) sind nicht im "
                            "Backup – am Gerät neu eingeben.")
# Vault fehlt bewusst: dort liegt auf jedem Windows eine Policy-Datei, das gäbe immer einen Treffer
CREDENTIAL_DIRS = ("AppData/Local/Microsoft/Credentials", "AppData/Roaming/Microsoft/Credentials")

Progress = Callable[[dict], None]


class BackupError(Exception):
    pass


# ---------- Auswahl → Quellen für den Agent ----------

def profile_sources(part: str, user_path: str, kind: str, categories: list[str]) -> list[dict]:
    """Benutzerdaten eines Profils. Linux/home: ganzer Benutzerordner (Caches werden ohnehin übersprungen)."""
    if kind != "windows":
        return [{"part": part, "path": user_path}]
    paths = [p for c in categories for p in WINDOWS_CATEGORIES[c][1]]
    return [{"part": part, "path": f"{user_path}/{p}"} for p in paths]


def describe_selection(mode: str, items: list[str], storage: str) -> list[str]:
    what = {"profiles": "Benutzerdaten", "partitions": "Ganze Partitionen", "folders": "Eigene Ordner"}[mode]
    return [f"{what}: {', '.join(items)}", "Ablage: " + ("normale Dateien" if storage == "files" else "Archiv tar.zst")]


# ---------- Vor dem Start: OneDrive-Umleitung und gespeicherte Anmeldedaten ----------

def _is_onedrive(name: str) -> bool:
    low = name.lower()
    return low == "onedrive" or low.startswith("onedrive - ")


def redirected_folders(home: list[dict], folders: dict[str, list[dict] | None]) -> list[str]:
    """Desktop/Dokumente/Bilder, die vermutlich nach OneDrive umgeleitet sind: Ordner fehlt oder ist leer
    (desktop.ini zählt nicht) und im Benutzerordner liegt ein OneDrive-Ordner.

    home: Einträge des Benutzerordners; folders: Ordnername (klein) → Einträge, None = nicht lesbar (zählt nicht)."""
    names = {e["name"].lower() for e in home if e.get("dir")}
    if not any(_is_onedrive(n) for n in names):
        return []
    out = []
    for key in KNOWN_FOLDERS:
        label, (folder, *_rest) = WINDOWS_CATEGORIES[key]
        if folder.lower() not in names:
            out.append(label)
            continue
        content = folders.get(folder.lower())
        if content is not None and not [e for e in content if e["name"].lower() != "desktop.ini"]:
            out.append(label)
    return out


def rdp_files(folders: dict[str, list[dict] | None]) -> list[str]:
    """Namen der Remote-Desktop-Verbindungen (.rdp) in den gelesenen Ordnern."""
    return sorted({e["name"] for content in folders.values() for e in content or []
                   if not e.get("dir") and e["name"].lower().endswith(".rdp")}, key=str.lower)


def onedrive_warnings(scans: dict[str, dict], categories) -> list[str]:
    """⚠-Zeilen je Benutzer, solange „OneDrive (lokale Kopie)“ nicht angehakt ist."""
    if "onedrive" in categories:
        return []
    return [f"⚠ {user}: {', '.join(s['redirected'])} liegen vermutlich in OneDrive (umgeleitet) – ohne "
            f"„{WINDOWS_CATEGORIES['onedrive'][0]}“ fehlen diese Dateien im Backup."
            for user, s in scans.items() if s.get("redirected")]


def credential_notes(scans: dict[str, dict]) -> list[str]:
    """Gefundene Anmeldedaten und .rdp-Dateien je Benutzer – zum Notieren vor dem Löschen."""
    out = []
    for user, s in scans.items():
        parts = []
        if s.get("credentials"):
            parts.append(f"{s['credentials']} Datei(en) in der Anmeldeinformationsverwaltung")
        if s.get("rdp"):
            parts.append("Remote Desktop: " + ", ".join(s["rdp"]))
        if parts:
            out.append(f"{user}: " + "; ".join(parts))
    return out


# ---------- Ablage ----------

def backup_root(root: str | Path, device_name: str) -> Path:
    base = nasfiles.resolve(root, BACKUP_DIR)
    base.mkdir(exist_ok=True)
    dev = base / agentclient.safe_name(device_name or "Gerät")
    dev.mkdir(exist_ok=True)
    return dev


def _safe_rel(rel: str) -> PurePosixPath:
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise BackupError(f"Ungültiger Pfad im Backup: {rel}")
    return p


class _FrameReader:
    """Daten-Frames einer Datei als lesbarer Strom (für tarfile); kürzer als angekündigt → mit Nullen auffüllen."""

    def __init__(self, sock, size: int):
        self.sock, self.size, self.pos, self.buf = sock, size, 0, b""
        self.h = hashlib.sha256()
        self.end: dict | None = None

    def _next(self) -> None:
        if self.end is not None:
            return
        kind, payload = wire.recv_frame(self.sock)
        if kind == wire.FRAME_DATA:
            self.h.update(payload)
            self.buf += payload
        elif payload.get("type") == "file_end":
            self.end = payload
        else:
            raise BackupError(f"Unerwartete Nachricht: {payload.get('type')}")

    def read(self, n: int = -1) -> bytes:
        want = self.size - self.pos if n < 0 else min(n, self.size - self.pos)
        while len(self.buf) < want and self.end is None:
            self._next()
        if len(self.buf) < want:  # Lesefehler am Gerät: Rest mit Nullen (Datei wird als defekt vermerkt)
            self.buf += bytes(want - len(self.buf))
        out, self.buf = self.buf[:want], self.buf[want:]
        self.pos += len(out)
        return out

    def finish(self) -> dict:
        while self.end is None:
            self._next()
        return self.end


class FilesStore:
    def __init__(self, dest: Path):
        self.base = dest / FILES_DIR
        self.base.mkdir(parents=True, exist_ok=True)

    def add(self, rel: str, size: int, mtime: int, frames: _FrameReader) -> dict:
        path = self.base.joinpath(*_safe_rel(rel).parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as out:
            while True:
                chunk = frames.read(FRAME_READ)
                if not chunk:
                    break
                out.write(chunk)
        end = frames.finish()
        if end.get("error"):
            path.unlink(missing_ok=True)  # unvollständig: nicht als gute Datei liegen lassen
        elif mtime:
            os.utime(path, (mtime, mtime))
        return end

    def close(self) -> None:
        pass


class TarStore:
    def __init__(self, dest: Path):
        if not shutil.which("zstd"):
            raise BackupError("zstd fehlt auf dem Server – install.sh erneut ausführen")
        self.out = open(dest / ARCHIVE, "wb")
        self.proc = subprocess.Popen(["zstd", "-q", "-T0", "-3", "-c"], stdin=subprocess.PIPE, stdout=self.out)
        self.tar = tarfile.open(fileobj=self.proc.stdin, mode="w|", format=tarfile.PAX_FORMAT)

    def add(self, rel: str, size: int, mtime: int, frames: _FrameReader) -> dict:
        info = tarfile.TarInfo(str(_safe_rel(rel)))
        info.size, info.mtime, info.mode = size, mtime, 0o644
        self.tar.addfile(info, frames)
        return frames.finish()

    def close(self) -> None:
        self.tar.close()
        self.proc.stdin.close()
        if self.proc.wait() != 0:
            raise BackupError("zstd: Archiv konnte nicht geschrieben werden")
        self.out.close()


@dataclass
class BackupInfo:
    path: Path
    manifest: dict

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def device(self) -> str:
        return self.manifest.get("device_name") or self.path.parent.name

    @property
    def size(self) -> int:
        return int(self.manifest.get("bytes") or 0)

    @property
    def created(self) -> datetime:
        try:
            return datetime.fromisoformat(self.manifest.get("created", ""))
        except ValueError:
            return datetime.fromtimestamp(self.path.stat().st_mtime)

    @property
    def storage(self) -> str:
        return self.manifest.get("storage", "files")

    @property
    def note(self) -> str:
        return str(self.manifest.get("note") or "")

    @property
    def summary(self) -> str:
        m = self.manifest
        mode = {"profiles": "Benutzerdaten", "partitions": "Partitionen", "folders": "Ordner"}.get(m.get("mode"), "")
        return f"{mode} · {m.get('files', 0)} Dateien · {'Dateien' if self.storage == 'files' else 'tar.zst'}"


def list_backups(root: str | Path) -> list[BackupInfo]:
    base = Path(root) / BACKUP_DIR
    found = []
    if not base.is_dir():
        return found
    for dev in sorted(base.iterdir()):
        if not dev.is_dir() or dev.is_symlink():
            continue
        for b in sorted(dev.iterdir(), reverse=True):
            if b.name.endswith(".partial") or not (b / MANIFEST).is_file():
                continue
            try:
                found.append(BackupInfo(b, json.loads((b / MANIFEST).read_text())))
            except (OSError, ValueError):
                continue
    return found


def set_note(backup: str | Path, note: str) -> None:
    """Notiz im Manifest speichern; Manifest wird atomar ersetzt (bricht nie halb geschrieben ab)."""
    path = Path(backup) / MANIFEST
    manifest = json.loads(path.read_text())
    manifest["note"] = note.strip()
    tmp = path.with_name(MANIFEST + ".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    tmp.replace(path)


def read_index(backup: Path) -> list[tuple[str, int, int, str]]:
    """[(Pfad, Grösse, mtime, sha256)] aus dateien.tsv."""
    rows = []
    try:
        for line in (backup / INDEX).read_text(encoding="utf-8").splitlines():
            sha, size, mtime, path = line.split("\t", 3)
            rows.append((path, int(size), int(mtime), sha))
    except (OSError, ValueError):
        pass
    return rows


# ---------- Sichern (Tool ← Agent) ----------

def run_backup(ip: str, key: bytes, port: int, disk: str, sources: list[dict], root: str | Path, device: dict,
               mode: str, storage: str, description: list[str], progress: Progress,
               cancel: threading.Event, note: str = "", bitlocker: dict | None = None) -> Path:
    """Backup vom Agent holen und auf dem NAS ablegen. device: {id, name}. Gibt den Backup-Ordner zurück.
    bitlocker: Wiederherstellungsschlüssel {partition: schlüssel} – nur an den Agent, nie ins Manifest."""
    final = backup_root(root, device.get("name", "")) / time.strftime("%Y-%m-%d_%H%M")
    if final.exists():
        final = final.with_name(final.name + time.strftime("%S"))
    work = final.with_name(final.name + ".partial")
    work.mkdir()
    store = None
    index_lines: list[str] = []
    defective: list[dict] = []
    sock = agentclient._connect(ip, key, port)
    try:
        sock.settimeout(TIMEOUT_TRANSFER)
        wire.send_json(sock, _with_keys({"cmd": "backup", "disk": disk, "sources": sources}, bitlocker))
        plan = agentclient._expect(sock, "plan")
        progress({"phase": "plan", "files": plan.get("files", 0), "bytes": plan.get("bytes", 0)})
        total = int(plan.get("bytes") or 0) or 1
        store = FilesStore(work) if storage == "files" else TarStore(work)
        received, count, started, last = 0, 0, time.monotonic(), 0.0
        while True:
            msg = wire.recv_json(sock)
            if msg.get("type") == "done":
                done = msg
                break
            if msg.get("type") == "error":
                raise BackupError(str(msg.get("message")))
            if msg.get("type") != "file":
                raise BackupError(f"Unerwartete Nachricht: {msg.get('type')}")
            if cancel.is_set():
                raise BackupError("Abgebrochen")
            rel, size, mtime = str(msg["path"]), int(msg.get("size") or 0), int(msg.get("mtime") or 0)
            frames = _FrameReader(sock, size)
            end = store.add(rel, size, mtime, frames)
            received += size
            count += 1
            if end.get("error"):
                defective.append({"path": rel, "reason": end["error"]})
            elif end.get("sha256") != frames.h.hexdigest():
                raise BackupError(f"Prüfsumme von {rel} stimmt nicht – Übertragung fehlerhaft")
            else:
                index_lines.append(f"{end['sha256']}\t{size}\t{mtime}\t{rel}")
            if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                last = time.monotonic()
                progress({"phase": "data", "fraction": min(1.0, received / total), "file": rel, "files": count,
                          "speed": received / max(time.monotonic() - started, 0.001)})
        store.close()
        store = None
        (work / INDEX).write_text("\n".join(index_lines) + ("\n" if index_lines else ""), encoding="utf-8")
        skipped = list(done.get("skipped") or []) + defective
        manifest = {"format": "okula-backup", "version": 1, "device_id": device.get("id", ""),
                    "device_name": device.get("name", ""), "created": datetime.now().isoformat(timespec="seconds"),
                    "mode": mode, "storage": storage, "sources": sources, "description": description,
                    "note": note.strip(), "files": len(index_lines), "bytes": received, "skipped_count": int(done.get("skipped_count") or 0)
                    + len(defective), "skipped": skipped[:500], "tool_version": agentclient.__version__}
        (work / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        nas.rename_retry(work, final, again="Backup wiederholen",   # SMB hält Dateien noch kurz offen
                         on_wait=lambda: progress({"phase": "data", "fraction": 1.0, "file": nas.FINISHING}))
        progress({"phase": "done", "files": len(index_lines), "skipped": manifest["skipped_count"]})
        return final
    except wire.ProtocolError as e:
        raise BackupError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise BackupError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()
        if store is not None:
            try:
                store.close()
            except (BackupError, OSError, tarfile.TarError):
                pass
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)


# ---------- Dateien eines Backups lesen ----------

def iter_files(backup: Path, prefixes: list[str] | None = None) -> Iterator[tuple[str, int, int, object]]:
    """(Pfad, Grösse, mtime, lesbarer Strom) aller (bzw. der gewählten) Dateien – Dateien oder tar.zst."""
    def wanted(rel: str) -> bool:
        return not prefixes or any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in prefixes)

    manifest = json.loads((backup / MANIFEST).read_text())
    if manifest.get("storage", "files") == "files":
        for rel, size, mtime, _sha in read_index(backup):
            if wanted(rel):
                path = backup / FILES_DIR / Path(*_safe_rel(rel).parts)
                with open(path, "rb") as fh:
                    yield rel, size, mtime, fh
        return
    proc = subprocess.Popen(["zstd", "-dc", "-q", str(backup / ARCHIVE)], stdout=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for info in tar:
                if info.isfile() and wanted(info.name):
                    _safe_rel(info.name)
                    yield info.name, info.size, int(info.mtime), tar.extractfile(info)
    finally:
        proc.stdout.close()
        proc.wait()


def selection_size(backup: Path, prefixes: list[str] | None) -> tuple[int, int]:
    rows = [r for r in read_index(backup)
            if not prefixes or any(r[0] == p or r[0].startswith(p.rstrip("/") + "/") for p in prefixes)]
    return len(rows), sum(r[1] for r in rows)


def download(backup: Path, target: Path, prefixes: list[str] | None, progress: Progress,
             cancel: threading.Event) -> int:
    """Dateien in einen Ordner auf dem Server/USB kopieren bzw. entpacken. Gibt die Anzahl zurück."""
    _, total = selection_size(backup, prefixes)
    done = n = 0
    last = 0.0
    for rel, _size, mtime, fh in iter_files(backup, prefixes):
        if cancel.is_set():
            raise BackupError("Abgebrochen")
        dest = target.joinpath(*_safe_rel(rel).parts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as out:
            while chunk := fh.read(FRAME_READ):
                out.write(chunk)
                done += len(chunk)
                if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                    last = time.monotonic()
                    progress({"phase": "data", "fraction": done / (total or 1), "file": rel})
        if mtime:
            os.utime(dest, (mtime, mtime))
        n += 1
    progress({"phase": "done", "files": n})
    return n


# ---------- Zurückspielen (Tool → Agent) ----------

@dataclass
class RestorePlan:
    part: str                              # Zielpartition, z. B. /dev/sda3
    mapping: list[tuple[str, str]]         # (Präfix im Backup, Ziel relativ zur Partition)
    owner: str = ""                        # Linux: Besitzer der Dateien
    overwrite: bool = False
    prefixes: list[str] = field(default_factory=list)  # nur diese Teile des Backups

    def target(self, rel: str) -> str | None:
        for src, dst in sorted(self.mapping, key=lambda m: -len(m[0])):
            if rel == src or rel.startswith(src.rstrip("/") + "/") or not src:
                rest = rel[len(src):].lstrip("/") if src else rel
                return str(PurePosixPath(dst) / rest) if dst else rest
        return None


def run_restore(ip: str, key: bytes, port: int, disk: str, backup: Path, plan: RestorePlan, progress: Progress,
                cancel: threading.Event) -> dict:
    _, total = selection_size(backup, plan.prefixes)
    sock = agentclient._connect(ip, key, port)
    try:
        sock.settimeout(TIMEOUT_TRANSFER)
        wire.send_json(sock, {"cmd": "filerestore", "disk": disk, "part": plan.part, "owner": plan.owner,
                              "overwrite": plan.overwrite, "bytes": total})
        agentclient._expect(sock, "ready")
        sent, n, started, last = 0, 0, time.monotonic(), 0.0
        for rel, size, mtime, fh in iter_files(backup, plan.prefixes):
            dest = plan.target(rel)
            if dest is None:
                continue
            if cancel.is_set():
                raise BackupError("Abgebrochen – bereits geschriebene Dateien bleiben auf dem Gerät")
            h = hashlib.sha256()
            got = 0
            try:
                wire.send_json(sock, {"type": "file", "path": dest, "size": size, "mtime": mtime})
                while chunk := fh.read(wire.CHUNK):
                    wire.send_data(sock, chunk)
                    h.update(chunk)
                    got += len(chunk)
                    sent += len(chunk)
                wire.send_json(sock, {"type": "file_end", "file": dest, "size": got, "sha256": h.hexdigest()})
            except (BrokenPipeError, ConnectionResetError) as e:
                raise BackupError(agentclient._agent_error(sock) or f"Verbindung zum Agent abgebrochen: {e}") from None
            n += 1
            if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                last = time.monotonic()
                progress({"phase": "data", "fraction": min(1.0, sent / (total or 1)), "file": dest, "files": n,
                          "speed": sent / max(time.monotonic() - started, 0.001)})
        wire.send_json(sock, {"type": "end"})
        result = agentclient._expect(sock, "done")
        progress({"phase": "done", "files": result.get("files", n), "renamed": result.get("renamed", 0)})
        return result
    except agentclient.AgentError as e:
        raise BackupError(str(e)) from None
    except wire.ProtocolError as e:
        raise BackupError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise BackupError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()


# ---------- kurze Abfragen beim Agent ----------

def _ask(ip: str, key: bytes, port: int, req: dict, wanted: str, timeout: int = TIMEOUT_REPLY) -> dict:
    with agentclient._connect(ip, key, port) as sock:
        sock.settimeout(timeout)
        wire.send_json(sock, req)
        return agentclient._expect(sock, wanted)


def _with_keys(req: dict, bitlocker: dict | None) -> dict:
    """BitLocker-Schlüssel {partition: schlüssel} nur mitschicken, wenn vorhanden (nie loggen)."""
    if bitlocker:
        req["bitlocker"] = dict(bitlocker)
    return req


def get_profiles(ip: str, key: bytes, port: int, bitlocker: dict | None = None) -> list[dict]:
    return _ask(ip, key, port, _with_keys({"cmd": "profiles"}, bitlocker), "profiles").get("partitions", [])


def browse(ip: str, key: bytes, port: int, part: str, path: str, bitlocker: dict | None = None) -> list[dict]:
    req = _with_keys({"cmd": "browse", "part": part, "path": path}, bitlocker)
    return _ask(ip, key, port, req, "entries", 120).get("entries", [])


def estimate(ip: str, key: bytes, port: int, sources: list[dict], bitlocker: dict | None = None) -> dict:
    return _ask(ip, key, port, _with_keys({"cmd": "estimate", "sources": sources}, bitlocker), "estimate", TIMEOUT_TRANSFER)


def scan_user(ip: str, key: bytes, port: int, part: str, user_path: str, bitlocker: dict | None = None) -> dict:
    """Windows-Benutzer vor dem Backup prüfen – nur mit „browse“ und „estimate“ (kein neuer Agent-Stick nötig).

    {"redirected": [Anzeigenamen], "credentials": Anzahl Dateien, "rdp": [Dateinamen]}"""
    home = browse(ip, key, port, part, user_path, bitlocker)
    present = {e["name"].lower(): e["name"] for e in home if e.get("dir")}
    wanted = KNOWN_FOLDERS if any(_is_onedrive(n) for n in present) else ("desktop", "documents")
    folders: dict[str, list[dict] | None] = {}
    for cat in wanted:
        folder = WINDOWS_CATEGORIES[cat][1][0].lower()
        if folder in present:
            try:
                folders[folder] = browse(ip, key, port, part, f"{user_path}/{present[folder]}", bitlocker)
            except Exception:   # nicht lesbar: weder als leer werten noch abbrechen
                folders[folder] = None
    try:
        credentials = estimate(ip, key, port, [{"part": part, "path": f"{user_path}/{d}"} for d in CREDENTIAL_DIRS],
                               bitlocker).get("files", 0)
    except Exception:
        credentials = 0
    return {"redirected": redirected_folders(home, folders), "credentials": credentials, "rdp": rdp_files(folders)}
