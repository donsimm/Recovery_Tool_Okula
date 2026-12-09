"""Tool-Seite: Agent ansprechen, Disk-Image empfangen und auf das NAS schreiben.

Ablage auf dem NAS:
    <NAS>/images/<Maschine>/<JJJJ-MM-TT_HHMM>_<disk>/   (während der Arbeit: ….partial)
        okula-image.json   Metadaten, Dateiliste mit SHA256
        sda.sfdisk, sda-head.img, sda-tail.img, sda1.ntfs.pcl.zst, …
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import secrets
import shutil
import ssl
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from okula_recovery import __version__, clonezilla, config, wire

IMAGE_META = "okula-image.json"
DEMO_IP = "127.0.0.1"   # das Demo-Gerät läuft immer auf dem Server selbst
SAFE_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")

# Socket-Zeitgrenzen in Sekunden
TIMEOUT_INVENTORY = 180    # das erste Sammeln hängt Partitionen ein und dauert etwas
TIMEOUT_HWTEST = 180       # der Agent meldet sich mindestens alle paar Sekunden
TIMEOUT_BITMAP = 900       # partclone liest zuerst die Belegungs-Bitmap
TIMEOUT_SEND = 900         # Datei-Übertragung zum Agent
TIMEOUT_ISO = 1800         # ISO-Übertragung, lange Pausen beim Schreiben
TIMEOUT_SCRIPT = 300       # Skripte auf dem Agent (Offline-Anpassung, Tweaks)
NOTIFY_INTERVAL = 2.0      # Mindestabstand der Statusmeldungen des Notifiers

# Fehlermeldungen von partclone → Hinweis
IMAGE_HINTS = (
    ("NTFS is inconsistent", "Windows wurde nicht vollständig heruntergefahren (Schnellstart/Ruhezustand). "
                             "Windows starten und mit Shift+Herunterfahren beenden oder chkdsk ausführen"),
    ("Input/output error", "Lesefehler auf der Disk – Disk ist vermutlich defekt"),
    ("bad sectors", "Lesefehler auf der Disk – Disk ist vermutlich defekt"),
)

Progress = Callable[[dict], None]


class AgentError(Exception):
    pass


def key_path() -> Path:
    return config.config_path().parent / "agent.key"


def _read_key(path: Path) -> bytes | None:
    """Schlüssel aus der Datei; None = Datei fehlt. Vorhanden, aber leer/ungültig → AgentError:
    nie still einen neuen Schlüssel erzeugen, sonst lehnen alle Agent-Sticks ab."""
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as e:
        raise AgentError(f"Schlüsseldatei {path} nicht lesbar: {e}") from None
    try:
        key = bytes.fromhex(text.strip())
    except ValueError:
        key = b""
    if len(key) != wire.KEY_LEN:
        raise AgentError(f"Schlüsseldatei {path} ist leer oder ungültig – Datei aus einer Sicherung zurückholen "
                         "(Einstellungen übertragen) oder löschen; nach dem Löschen wird ein neuer Schlüssel "
                         "erzeugt und alle Agent-Sticks müssen neu erstellt werden")
    return key


def load_or_create_key() -> bytes:
    """Gemeinsamer Schlüssel Tool ↔ Agent-Sticks; wird beim ersten Gebrauch erzeugt.
    Neu: erst in eine .tmp-Datei (0600), dann atomar an den Platz – nie eine halb geschriebene Schlüsseldatei."""
    path = key_path()
    key = _read_key(path)
    if key is not None:
        return key
    key = secrets.token_bytes(wire.KEY_LEN)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(key.hex() + "\n")
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp, path)            # legt nur an, wenn noch keine Datei da ist (zwei Erstaufrufe)
        except FileExistsError:
            return _read_key(path) or key
        except OSError:
            os.replace(tmp, path)         # Dateisystem ohne harte Links
        _fsync_dir(path.parent)
    finally:
        tmp.unlink(missing_ok=True)
    return key


def _fsync_dir(path: Path) -> None:
    """Ordnereintrag auf die Platte bringen; manche Netzlaufwerke können das nicht – dann ohne."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _fsync_file(fh) -> None:
    fh.flush()
    try:
        os.fsync(fh.fileno())
    except OSError as e:
        if e.errno not in (errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP):
            raise


def _hint(message: str) -> str:
    for needle, hint in IMAGE_HINTS:
        if needle in message:
            return f"{message} – {hint}"
    return message


def _connect(ip: str, key: bytes, port: int) -> ssl.SSLSocket:
    try:
        return wire.connect(ip, key, port)
    except ssl.SSLError:
        raise AgentError("Agent lehnt den Schlüssel ab – Agent-Stick mit diesem Tool neu erstellen") from None
    except OSError as e:
        raise AgentError(f"Agent {ip}:{port} nicht erreichbar: {e}") from None


def get_info(ip: str, key: bytes, port: int = wire.PORT) -> dict:
    with _connect(ip, key, port) as sock:
        wire.send_json(sock, {"cmd": "info"})
        reply = wire.recv_json(sock)
    if reply.get("type") == "error":
        raise AgentError(reply.get("message", "Fehler"))
    return reply


def get_inventory(ip: str, key: bytes, port: int = wire.PORT, refresh: bool = False) -> dict:
    """Inventar des Geräts (Hardware, Disks, Betriebssystem); refresh = neu sammeln lassen."""
    with _connect(ip, key, port) as sock:
        sock.settimeout(TIMEOUT_INVENTORY)
        wire.send_json(sock, {"cmd": "inventory", "refresh": refresh})
        reply = wire.recv_json(sock)
    if reply.get("type") != "inventory":
        raise AgentError(reply.get("message", "Agent liefert kein Inventar"))
    return reply.get("data") or {}


def power(ip: str, key: bytes, action: str = "poweroff", port: int = wire.PORT, delay: int = 5) -> None:
    """Zielmaschine herunterfahren („poweroff“) oder neu starten („reboot“)."""
    with _connect(ip, key, port) as sock:
        wire.send_json(sock, {"cmd": "power", "action": action, "delay": delay})
        reply = wire.recv_json(sock)
    if reply.get("type") != "ok":
        raise AgentError(reply.get("message", "Agent hat abgelehnt"))


def bootorder(ip: str, key: bytes, action: str = "status", saved: list[str] | None = None,
              port: int = wire.PORT) -> dict:
    """UEFI-Startreihenfolge des Geräts: „status“, „netfirst“ (Netzwerkstart zuerst) oder „normal“ (zurück)."""
    with _connect(ip, key, port) as sock:
        wire.send_json(sock, {"cmd": "bootorder", "action": action, "saved": saved or []})
        reply = wire.recv_json(sock)
    if reply.get("type") != "bootorder":
        message = reply.get("message", "Agent hat abgelehnt")
        if "Unbekannter Befehl" in message:
            message = "Agent zu alt – Agent-Stick bzw. Netzwerkstart mit dem aktuellen Tool neu erstellen"
        raise AgentError(message)
    return reply


def bootnext(ip: str, key: bytes, target: str, port: int = wire.PORT) -> dict:
    """Startziel für den nächsten Start („windows“ oder „agent“) über UEFI-BootNext.
    Antwort {set, label, via, uefi, message}; set = "" heisst: nicht steuerbar (Grund in message)."""
    with _connect(ip, key, port) as sock:
        wire.send_json(sock, {"cmd": "bootnext", "target": target})
        reply = wire.recv_json(sock)
    if reply.get("type") != "bootnext":
        message = reply.get("message", "Agent hat abgelehnt")
        if "Unbekannter Befehl" in message:
            message = "Agent zu alt – Agent-Stick bzw. Netzwerkstart mit dem aktuellen Tool neu erstellen"
        raise AgentError(message)
    return reply


def _bios_call(ip: str, key: bytes, port: int, request: dict, kind: str) -> dict:
    with _connect(ip, key, port) as sock:
        wire.send_json(sock, request)
        reply = wire.recv_json(sock)
    if reply.get("type") != kind:
        message = reply.get("message", "Agent hat abgelehnt")
        if "Unbekannter Befehl" in message:
            message = "Agent zu alt – Agent-Stick bzw. Netzwerkstart mit dem aktuellen Tool neu erstellen"
        raise AgentError(message)
    return reply


def bios(ip: str, key: bytes, port: int = wire.PORT) -> dict:
    """BIOS lesen: Grundangaben, UEFI-Startreihenfolge, Einstellungen über firmware-attributes."""
    return _bios_call(ip, key, port, {"cmd": "bios"}, "bios")["data"]


def bios_set(ip: str, key: bytes, name: str, value: str, password: str = "", port: int = wire.PORT) -> dict:
    """Eine BIOS-Einstellung setzen; gilt nach dem Neustart. Das Passwort geht nur verschlüsselt an den Agent."""
    return _bios_call(ip, key, port, {"cmd": "bios_set", "name": name, "value": value, "password": password},
                      "bios_set")


def hwtest(ip: str, key: bytes, level: str, disks: list[str], progress: Callable[[dict], None],
           cancel: threading.Event, port: int = wire.PORT) -> dict:
    """Hardware-Test auf dem Agent; progress(ev) für step_start/progress/step. Gibt den Bericht zurück."""
    with _connect(ip, key, port) as sock:
        sock.settimeout(TIMEOUT_HWTEST)
        wire.send_json(sock, {"cmd": "hwtest", "level": level, "disks": disks})
        net_left, cancelled = None, False
        while True:
            if cancel.is_set() and not cancelled:
                cancelled = True
                wire.send_json(sock, {"type": "cancel"})
            kind, msg = wire.recv_frame(sock, limited=False)     # Durchsatzmessung ohne Bandbreitengrenze
            if kind == wire.FRAME_DATA:
                if net_left is not None:
                    net_left -= len(msg)
                    if net_left <= 0:
                        net_left = None
                        wire.send_json(sock, {"type": "cancel" if cancel.is_set() else "net_ack"})
                continue
            t = msg.get("type")
            if t == "hw":
                if msg.get("event") == "net_begin":
                    net_left = int(msg.get("bytes") or 0)
                progress(msg)
            elif t == "done":
                return msg["report"]
            else:
                message = msg.get("message", "Agent hat abgelehnt")
                if "Unbekannter Befehl" in message:
                    message = "Agent zu alt – Agent-Stick bzw. Netzwerkstart mit dem aktuellen Tool neu erstellen"
                raise AgentError(message)


class Notifier:
    """Meldet dem Agent, was das Tool gerade für ihn vorbereitet (z. B. Image-Prüfung).

    Höchstens alle `interval` Sekunden; Fehler werden ignoriert, nach dem ersten
    Fehlschlag (z. B. alter Stick ohne „notify“) wird nichts mehr gesendet.
    """

    def __init__(self, ip: str, key: bytes, port: int, title: str, job: str, interval: float = NOTIFY_INTERVAL):
        self.ip, self.key, self.port = ip, key, port
        self.title, self.job, self.interval = title, job, interval
        self.last = 0.0
        self.enabled = True

    def _send(self, **fields) -> None:
        if not self.enabled:
            return
        try:
            with _connect(self.ip, self.key, self.port) as sock:
                sock.settimeout(5)
                wire.send_json(sock, {"cmd": "notify", "title": self.title, "job": self.job, **fields})
                if wire.recv_json(sock).get("type") != "ok":
                    self.enabled = False
        except (AgentError, OSError, ssl.SSLError, wire.ProtocolError):
            self.enabled = False

    def progress(self, fraction: float, label: str = "", force: bool = False) -> None:
        now = time.monotonic()
        if force or now - self.last >= self.interval:
            self.last = now
            self._send(fraction=fraction, label=label)

    def result(self, text: str) -> None:
        self._send(result=text)


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")[:80] or "maschine"


def image_dir(nas_root: str | Path, machine: str, disk: str, now: datetime | None = None) -> Path:
    stamp = (now or datetime.now()).strftime("%Y-%m-%d_%H%M")
    return Path(nas_root) / "images" / safe_name(machine) / f"{stamp}_{Path(disk).name}"


def _new_image_dir(base: Path) -> tuple[Path, Path]:
    """Freien Ordnernamen suchen (…, …-2, …-3); legt den .partial-Arbeitsordner an.
    Ein .partial-Rest gleichen Namens wird übersprungen, nicht gelöscht (kann zu einem laufenden Auftrag gehören)."""
    base.parent.mkdir(parents=True, exist_ok=True)
    for n in range(1, 1000):
        final = base if n == 1 else base.with_name(f"{base.name}-{n}")
        work = final.with_name(final.name + ".partial")
        if final.exists() or work.exists():
            continue
        try:
            work.mkdir()
        except FileExistsError:
            continue                      # gleichzeitig angelegt
        return final, work
    raise AgentError(f"Kein freier Ordnername für das Image in {base.parent}")


def _missing_files(meta: dict, current: dict | None) -> str:
    """Was fehlt noch, damit das Image vollständig ist? Leer = vollständig."""
    if "plan" not in meta:
        return "Beginn der Übertragung (begin)"
    if current is not None:
        return f"Ende von {current['name']}"
    got = {f["name"] for f in meta["files"]}
    missing = [s["file"] for s in meta["plan"]
               if isinstance(s, dict) and s.get("file") and not s.get("optional") and s["file"] not in got]
    return ", ".join(missing)


def create_image(ip: str, key: bytes, disk: str, nas_root: str | Path, machine: str,
                 progress: Progress, cancel: threading.Event, port: int = wire.PORT,
                 source: dict | None = None) -> Path:
    final, work = _new_image_dir(image_dir(nas_root, machine, disk))

    meta: dict = {"format": "okula-image", "version": 1, "tool_version": __version__, "machine": machine,
                  "source": source or {}, "agent_ip": ip, "started": datetime.now().isoformat(timespec="seconds"),
                  "files": []}
    current = None
    sock = None
    try:
        sock = _connect(ip, key, port)
        # partclone liest zuerst die Belegungs-Bitmap; bei grossen HDDs kommen minutenlang keine Daten
        sock.settimeout(TIMEOUT_BITMAP)
        wire.send_json(sock, {"cmd": "image", "disk": disk})
        received = 0
        started = time.monotonic()
        last_report = 0.0
        state: dict = {}
        while True:
            if cancel.is_set():
                raise AgentError("Abgebrochen")
            kind, payload = wire.recv_frame(sock)
            if kind == wire.FRAME_DATA:
                if current is None:
                    raise wire.ProtocolError("Daten ohne Datei")
                current["fh"].write(payload)
                current["hash"].update(payload)
                current["size"] += len(payload)
                received += len(payload)
                now = time.monotonic()
                if now - last_report >= wire.PROGRESS_INTERVAL:
                    last_report = now
                    progress({**state, "phase": "data", "file_bytes": current["size"], "total_bytes": received,
                              "speed": received / max(now - started, 0.001)})
                continue

            msg = payload
            t = msg.get("type")
            if t == "begin":
                if msg.get("demo"):
                    meta["demo"] = True   # Demo-Gerät: lässt sich nur auf das Demo-Gerät zurückspielen
                meta["disk"] = msg.get("disk", {})
                meta["plan"] = msg.get("plan", [])
                meta["compression"] = msg.get("compression", "")
                progress({"phase": "begin", "disk": meta["disk"], "plan": meta["plan"]})
            elif t == "file":
                name = str(msg.get("file") or "")
                if not SAFE_FILE_RE.match(name) or name == IMAGE_META:
                    raise wire.ProtocolError(f"Ungültiger Dateiname vom Agent: {name!r}")
                if current is not None:
                    raise wire.ProtocolError(f"Neue Datei {name}, bevor {current['name']} fertig ist")
                current ={"name": name, "fh": open(work / name, "xb"), "hash": hashlib.sha256(), "size": 0}
                state = {"phase": "file", "file": name, "part": msg.get("part", ""), "total": msg.get("total", 0),
                         "pct": None}
                progress(state)
            elif t == "progress":
                state = {**state, "pct": msg.get("pct")}
            elif t == "file_end":
                if current is None or msg.get("file") != current["name"]:
                    raise wire.ProtocolError("file_end ohne passende Datei")
                _fsync_file(current["fh"])
                current["fh"].close()
                digest = current["hash"].hexdigest()
                if msg.get("sha256") != digest or msg.get("size") != current["size"]:
                    raise AgentError(f"Prüfsumme von {current['name']} stimmt nicht – Übertragung fehlerhaft")
                meta["files"].append({"name": current["name"], "size": current["size"], "sha256": digest})
                current = None
            elif t == "error":
                raise AgentError(_hint(str(msg.get("message", "Fehler auf dem Agent"))))
            elif t == "end":
                missing = _missing_files(meta, current)
                if missing:
                    raise AgentError(f"Image unvollständig: {missing} fehlt – Image wurde verworfen")
                break

        meta["completed"] = datetime.now().isoformat(timespec="seconds")
        meta["bytes"] = received
        with open(work / IMAGE_META, "w") as fh:
            fh.write(json.dumps(meta, indent=2, ensure_ascii=False))
            _fsync_file(fh)
        _fsync_dir(work)
        from okula_recovery import nas   # erst hier: nas.py liegt nicht auf dem Restore-Stick (RESTORE_MODULES)
        nas.rename_retry(work, final, again="Image nochmals erstellen",   # SMB hält Dateien noch kurz offen
                         on_wait=lambda: progress({"phase": "note", "message": nas.FINISHING}))
        _fsync_dir(final.parent)
        progress({"phase": "done", "path": str(final), "total_bytes": received})
        return final
    except OSError as e:
        if e.errno == errno.ENOSPC:
            raise AgentError("Kein Platz mehr auf dem NAS") from None
        if isinstance(e, (ConnectionError, TimeoutError, ssl.SSLError)):
            raise AgentError(f"Verbindung zum Agent abgebrochen: {e}") from None
        raise
    except wire.ProtocolError as e:
        raise AgentError(f"Verbindung zum Agent gestört: {e}") from None
    finally:
        if current is not None:
            current["fh"].close()
        if sock is not None:
            sock.close()
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)  # nur unser eigener .partial-Ordner


# ---------- Zurückspielen ----------

def load_image(path: str | Path) -> dict:
    path = Path(path)
    try:
        meta = json.loads((path / IMAGE_META).read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise AgentError(f"Kein gültiges Okula-Image: {e}") from None
    if meta.get("format") != "okula-image" or meta.get("version") != 1:
        raise AgentError("Unbekanntes Image-Format")
    for f in meta.get("files", []):
        if not SAFE_FILE_RE.match(f.get("name", "")) or not (path / f["name"]).is_file():
            raise AgentError(f"Datei fehlt im Image: {f.get('name')}")
    return meta


def restore_steps(meta: dict) -> list[dict]:
    """Schritte für den Agent aus dem Sicherungsplan des Images."""
    sizes = {f["name"]: f["size"] for f in meta.get("files", [])}
    steps = []
    for s in meta.get("plan", []):
        if s.get("kind") == "skip":
            steps.append({"kind": "swap", "part": s["part"], "uuid": s.get("uuid", ""), "label": s.get("label", "")})
        elif s.get("kind") == "pipe":
            tool = s["cmds"][0][0]
            variant = tool.split(".", 1)[1] if tool.startswith("partclone.") else ""
            steps.append({"kind": "dd" if variant == "dd" else "pcl", "variant": variant, "part": s["part"],
                          "file": s["file"], "size": sizes.get(s["file"], 0),
                          "compressed": s["file"].endswith(".zst")})
    return steps


def verify_image(path: str | Path, meta: dict, progress: Progress, cancel: threading.Event) -> None:
    """Liest alle Dateien und vergleicht die SHA256 – bevor auf die Zieldisk geschrieben wird."""
    total = sum(f["size"] for f in meta["files"]) or 1
    done = 0
    last = 0.0
    for f in meta["files"]:
        h = hashlib.sha256()
        with open(Path(path) / f["name"], "rb") as fh:
            while chunk := fh.read(wire.CHUNK):
                if cancel.is_set():
                    raise AgentError("Abgebrochen")
                h.update(chunk)
                done += len(chunk)
                if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                    last = time.monotonic()
                    progress({"phase": "verify", "file": f["name"], "fraction": done / total})
        if h.hexdigest() != f["sha256"]:
            raise AgentError(f"Image beschädigt: Prüfsumme von {f['name']} stimmt nicht")


def _read_pieces(pieces: list[Path]):
    """Liest (gesplittete) Image-Dateien nacheinander als einen Datenstrom."""
    for piece in pieces:
        with open(piece, "rb") as fh:
            while chunk := fh.read(wire.CHUNK):
                yield chunk


def _agent_error(sock) -> str | None:
    """Nach einem Sendefehler: hat der Agent noch eine Fehlermeldung geschickt?"""
    try:
        sock.settimeout(5)
        while True:
            kind, msg = wire.recv_frame(sock)
            if kind == wire.FRAME_JSON and msg.get("type") == "error":
                return str(msg.get("message"))
    except (OSError, wire.ProtocolError, ssl.SSLError):
        return None


def _expect(sock, wanted: str) -> dict:
    msg = wire.recv_json(sock)
    if msg.get("type") == "error":
        raise AgentError(_hint(str(msg.get("message", "Fehler auf dem Agent"))))
    if msg.get("type") != wanted:
        raise wire.ProtocolError(f"{wanted} erwartet, {msg.get('type')} erhalten")
    return msg


def okula_source(image_path: Path) -> dict:
    meta = load_image(image_path)
    disk = meta.get("disk") or {}
    names = {f["name"] for f in meta["files"]}
    sfdisk_file = f"{disk.get('name')}.sfdisk"
    head_file = f"{disk.get('name')}-head.img"
    if head_file not in names:
        raise AgentError("Image ohne Kopfbereich – kann nicht zurückgespielt werden")
    steps = restore_steps(meta)
    for st in steps:
        if st.get("file"):
            st["pieces"] = [image_path / st["file"]]
    return {"source": disk, "steps": steps, "format": "okula", "demo": bool(meta.get("demo")),
            "sfdisk": (image_path / sfdisk_file).read_text() if sfdisk_file in names else "",
            "head": (image_path / head_file).read_bytes(),
            "verify": lambda progress, cancel: verify_image(image_path, meta, progress, cancel)}


def image_source(image_path: str | Path, disk: str | None = None) -> dict:
    """Quelle für restore_image: Okula-Image oder Clonezilla-Image (disk = welche Disk daraus)."""
    image_path = Path(image_path)
    if clonezilla.is_clonezilla(image_path):
        try:
            src = clonezilla.build(image_path, disk or clonezilla.disks(image_path)[0])
        except (clonezilla.ClonezillaError, IndexError) as e:
            raise AgentError(str(e) or "Clonezilla-Image ohne Disk") from None

        def verify(progress, cancel):
            try:
                clonezilla.verify(src, progress, cancel)
            except clonezilla.ClonezillaError as e:
                raise AgentError(str(e)) from None
        src["verify"] = verify
        return src
    return okula_source(image_path)


def restore_image(ip: str, key: bytes, image_path: str | Path, target_disk: str, progress: Progress,
                  cancel: threading.Event, port: int = wire.PORT, verify: bool = True,
                  source_disk: str | None = None) -> None:
    src = image_source(image_path, source_disk)
    if src.get("demo") and ip != DEMO_IP:
        raise AgentError("Das ist ein Demo-Image (Attrappe) – es lässt sich nur auf das Demo-Gerät zurückspielen")
    if verify:
        name = Path(image_path).name
        notifier = Notifier(ip, key, port, f"Image wird im Tool geprüft ({name}) – gleich wird zurückgespielt",
                            "Image prüfen")
        notifier.progress(0.0, force=True)

        def verify_progress(ev: dict) -> None:
            progress(ev)
            if ev.get("phase") == "verify":
                notifier.progress(ev.get("fraction", 0.0), "Prüfung")

        try:
            src["verify"](verify_progress, cancel)
        except AgentError as e:
            notifier.result(f"Image-Prüfung im Tool: {e}")
            raise
    steps = src["steps"]
    req = {"cmd": "restore", "disk": target_disk, "source": src["source"], "sfdisk": src["sfdisk"],
           "head": src["head"].hex(), "steps": [{k: v for k, v in st.items() if k != "pieces"} for st in steps]}

    total = sum(s.get("size", 0) for s in steps) or 1
    sent = 0
    started = time.monotonic()
    sock = _connect(ip, key, port)
    try:
        sock.settimeout(TIMEOUT_SEND)
        wire.send_json(sock, req)
        progress({"phase": "table"})
        _expect(sock, "ready")
        for s in steps:
            if s["kind"] == "swap":
                continue
            progress({"phase": "file", "file": s["file"], "part": s["part"]})
            h = hashlib.sha256()
            size = 0
            last = 0.0
            try:
                wire.send_json(sock, {"type": "file", "file": s["file"]})
                for chunk in _read_pieces(s["pieces"]):
                    if cancel.is_set():
                        raise AgentError("Abgebrochen – die Zieldisk ist jetzt unvollständig")
                    wire.send_data(sock, chunk)
                    h.update(chunk)
                    size += len(chunk)
                    sent += len(chunk)
                    if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                        last = time.monotonic()
                        progress({"phase": "data", "part": s["part"], "fraction": sent / total,
                                  "total_bytes": sent, "speed": sent / max(time.monotonic() - started, 0.001)})
                wire.send_json(sock, {"type": "file_end", "file": s["file"], "size": size, "sha256": h.hexdigest()})
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError) as e:
                raise AgentError(_hint(_agent_error(sock) or f"Verbindung zum Agent abgebrochen: {e}")) from None
            _expect(sock, "file_done")
        wire.send_json(sock, {"type": "end"})
        _expect(sock, "done")
        progress({"phase": "done", "total_bytes": sent})
    except wire.ProtocolError as e:
        raise AgentError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise AgentError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()


def install_windows(ip: str, key: bytes, iso_path: str | Path, plan, disk: str, progress: Progress,
                    cancel: threading.Event, port: int = wire.PORT) -> str:
    """Windows-Direktinstallation: Setup-Dateien aus der ISO (NAS) an den Agent schicken.

    plan: winsetup.Plan. Gibt die Boot-Nummer zurück; danach startet der Agent neu und Windows wird installiert.
    """
    from okula_recovery import udf  # nur hier gebraucht

    nas_files = list(getattr(plan, "nas_files", []) or [])   # Software vom NAS
    total = sum(e.size for _p, e in plan.files) + sum(s for _p, s, _src in nas_files) or 1
    sent = 0
    started = time.monotonic()
    sock = _connect(ip, key, port)

    def nas_chunks(src):
        with open(src, "rb") as fh:
            while chunk := fh.read(wire.CHUNK):
                yield chunk

    try:
        with udf.UdfImage.open(str(iso_path)) as img:
            sock.settimeout(TIMEOUT_ISO)
            wire.send_json(sock, plan.request(disk))
            progress({"phase": "prepare"})
            _expect(sock, "ready")
            sources = [(path, lambda e=entry: img.chunks(e, chunk=wire.CHUNK)) for path, entry in plan.files]
            sources += [(path, lambda s=src: nas_chunks(s)) for path, _size, src in nas_files]
            for path, chunks in sources:
                progress({"phase": "file", "file": path})
                h = hashlib.sha256()
                size, last = 0, 0.0
                try:
                    wire.send_json(sock, {"type": "file", "path": path})
                    for chunk in chunks():
                        if cancel.is_set():
                            raise AgentError("Abgebrochen – die Zieldisk ist jetzt leer bzw. unvollständig")
                        wire.send_data(sock, chunk)
                        h.update(chunk)
                        size += len(chunk)
                        sent += len(chunk)
                        if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                            last = time.monotonic()
                            progress({"phase": "data", "fraction": sent / total, "file": path,
                                      "speed": sent / max(time.monotonic() - started, 0.001)})
                    wire.send_json(sock, {"type": "file_end", "file": path, "size": size, "sha256": h.hexdigest()})
                except (BrokenPipeError, ConnectionResetError, ssl.SSLError) as e:
                    raise AgentError(_agent_error(sock) or f"Verbindung zum Agent abgebrochen: {e}") from None
                _expect(sock, "file_done")
            wire.send_json(sock, {"type": "end"})
            while True:  # Teilen der install.wim meldet Fortschritt, dann „done“
                msg = wire.recv_json(sock)
                if msg.get("type") == "progress":
                    progress({"phase": "split", "fraction": float(msg.get("fraction") or 0)})
                    continue
                if msg.get("type") == "error":
                    raise AgentError(str(msg.get("message", "Fehler auf dem Agent")))
                if msg.get("type") != "done":
                    raise wire.ProtocolError(f"done erwartet, {msg.get('type')} erhalten")
                progress({"phase": "done"})
                return str(msg.get("boot") or "")
    except wire.ProtocolError as e:
        raise AgentError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise AgentError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()


def bootprep(ip: str, key: bytes, plan, disk: str, progress: Progress, cancel: threading.Event,
             port: int = wire.PORT) -> str:
    """Linux-Direktinstallation: Partitionen anlegen lassen und Bootdateien/ISO übertragen (plan: linuxsetup.BootPlan)."""
    total = sum(size for _p, _path, size, _src in plan.files) or 1
    sent = 0
    started = time.monotonic()
    sock = _connect(ip, key, port)
    try:
        sock.settimeout(TIMEOUT_ISO)
        wire.send_json(sock, plan.request(disk))
        progress({"phase": "prepare"})
        _expect(sock, "ready")
        for part, path, _size, src in plan.files:
            progress({"phase": "file", "file": path})
            h = hashlib.sha256()
            size, last = 0, 0.0
            try:
                wire.send_json(sock, {"type": "file", "part": part, "path": path})
                with open(src, "rb") as fh:
                    while chunk := fh.read(wire.CHUNK):
                        if cancel.is_set():
                            raise AgentError("Abgebrochen – die Zieldisk ist jetzt leer bzw. unvollständig")
                        wire.send_data(sock, chunk)
                        h.update(chunk)
                        size += len(chunk)
                        sent += len(chunk)
                        if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                            last = time.monotonic()
                            progress({"phase": "data", "fraction": sent / total, "file": path,
                                      "speed": sent / max(time.monotonic() - started, 0.001)})
                wire.send_json(sock, {"type": "file_end", "file": path, "size": size, "sha256": h.hexdigest()})
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError) as e:
                raise AgentError(_agent_error(sock) or f"Verbindung zum Agent abgebrochen: {e}") from None
            _expect(sock, "file_done")
        wire.send_json(sock, {"type": "end"})
        msg = _expect(sock, "done")
        progress({"phase": "done"})
        return str(msg.get("boot") or "")
    except wire.ProtocolError as e:
        raise AgentError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise AgentError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()


# ---------- Anpassen, Ordner senden, Countdown (Automatisierung) ----------

def _old_agent(message: str) -> str:
    if "Unbekannter Befehl" in message:
        return "Agent zu alt – Agent-Stick bzw. Netzwerkstart mit dem aktuellen Tool neu erstellen"
    return message


def customize(ip: str, key: bytes, disk: str, unattend: str, hostname: str, port: int = wire.PORT,
              copy_profile: bool = False) -> list[dict]:
    """Systeme auf der Disk anpassen: Windows-Master (Sysprep) → unattend.xml, Linux → Hostname.
    Ergebnis je Partition: {part, system, action} mit action unattend | hostname | not_generalized | none | error.
    copy_profile: Taskleiste des Administrators ins Standardprofil – Ergebnis „taskbar“ bei „unattend“
    (fehlt bei einem älteren Agent)."""
    with _connect(ip, key, port) as sock:
        sock.settimeout(TIMEOUT_SCRIPT)
        req = {"cmd": "customize", "disk": disk, "unattend": unattend, "hostname": hostname}
        if copy_profile:
            req["copy_profile"] = True
        wire.send_json(sock, req)
        reply = wire.recv_json(sock)
    if reply.get("type") != "done":
        raise AgentError(_old_agent(str(reply.get("message", "Agent hat abgelehnt"))))
    return list(reply.get("results") or [])


def tweak(ip: str, key: bytes, disk: str, script: str, port: int = wire.PORT, offline: dict | None = None) -> dict:
    """Windows anpassen: Skript als einmaliges Startskript auf die Windows-Partition legen lassen.
    offline: Teil, den der Agent gleich in die ausgeschaltete Windows-Installation schreibt
    (wintweaks.offline_request). Antwort: {part, state (installed | generalized), replaced, gpo, version} und
    "offline" bzw. "offline_error" (fehlt beides trotz Auftrag: Agent ohne Offline-Teil)."""
    req = {"cmd": "tweak", "disk": disk, "script": script}
    if offline:
        req["offline"] = offline
    with _connect(ip, key, port) as sock:
        sock.settimeout(TIMEOUT_SCRIPT)
        wire.send_json(sock, req)
        reply = wire.recv_json(sock)
    if reply.get("type") != "done":
        raise AgentError(_old_agent(str(reply.get("message", "Agent hat abgelehnt"))))
    return reply


def deliver(ip: str, key: bytes, disk: str, items: list[str], files, total: int, progress: Progress,
            cancel: threading.Event, port: int = wire.PORT) -> dict:
    """Ordner auf den öffentlichen Desktop: files liefert (Typ "file"/"dir", Pfad, Grösse, mtime, Quelle).
    Ein Eintrag kann eine einzelne Datei sein – ein älterer Agent legt dafür einen Ordner an und scheitert."""
    try:
        return _send_files(ip, key, port, {"cmd": "deliver", "disk": disk, "items": items, "bytes": total}, files,
                           total, progress, cancel)
    except AgentError as e:
        if "Is a directory" in str(e) or "Errno 21" in str(e):
            raise AgentError(DELIVER_TOO_OLD) from None
        raise


DELIVER_TOO_OLD = ("Agent zu alt für einzelne Dateien aus Software – Agent-Stick bzw. Netzwerkstart mit dem "
                   "aktuellen Tool neu erstellen (Ordner lassen sich weiterhin senden)")


def software(ip: str, key: bytes, disk: str, items: list[str], files, total: int, script: str,
             progress: Progress, cancel: threading.Event, port: int = wire.PORT) -> dict:
    """Software installieren: Installer nach ProgramData\\Okula\\Software und Startskript ablegen lassen.
    Antwort: {part, state (installed | generalized), files, bytes, replaced, gpo, version}."""
    return _send_files(ip, key, port, {"cmd": "software", "disk": disk, "items": items, "bytes": total,
                                       "script": script}, files, total, progress, cancel)


def _send_files(ip: str, key: bytes, port: int, request: dict, files, total: int, progress: Progress,
                cancel: threading.Event) -> dict:
    sock = _connect(ip, key, port)
    try:
        sock.settimeout(TIMEOUT_SEND)
        wire.send_json(sock, request)
        msg = wire.recv_json(sock)
        if msg.get("type") != "ready":
            raise AgentError(_old_agent(str(msg.get("message", "Agent hat abgelehnt"))))
        sent, n, started, last = 0, 0, time.monotonic(), 0.0
        for kind, rel, size, mtime, source in files:
            if cancel.is_set():
                raise AgentError("Abgebrochen – auf dem Gerät bleibt der alte Stand")
            if kind == "dir":
                wire.send_json(sock, {"type": "dir", "path": rel})
                continue
            h = hashlib.sha256()
            got = 0
            try:
                wire.send_json(sock, {"type": "file", "path": rel, "size": size, "mtime": mtime})
                with open(source, "rb") as fh:
                    while chunk := fh.read(wire.CHUNK):
                        wire.send_data(sock, chunk)
                        h.update(chunk)
                        got += len(chunk)
                        sent += len(chunk)
                        if time.monotonic() - last >= wire.PROGRESS_INTERVAL:
                            last = time.monotonic()
                            progress({"phase": "data", "fraction": min(1.0, sent / (total or 1)), "file": rel,
                                      "files": n, "speed": sent / max(time.monotonic() - started, 0.001)})
                wire.send_json(sock, {"type": "file_end", "file": rel, "size": got, "sha256": h.hexdigest()})
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError) as e:
                raise AgentError(_agent_error(sock) or f"Verbindung zum Agent abgebrochen: {e}") from None
            n += 1
        wire.send_json(sock, {"type": "end"})
        result = _expect(sock, "done")
        progress({"phase": "done", "files": result.get("files", n)})
        return result
    except wire.ProtocolError as e:
        raise AgentError(f"Verbindung zum Agent gestört: {e}") from None
    except (TimeoutError, ConnectionError) as e:
        raise AgentError(f"Verbindung zum Agent abgebrochen: {e}") from None
    finally:
        sock.close()


def countdown(ip: str, key: bytes, seconds: int, title: str, cancel: threading.Event,
              tick: Callable[[int], None] = lambda left: None, port: int = wire.PORT) -> str:
    """Countdown am Gerät (Esc bricht ab) und im Tool (cancel). Ergebnis: start | esc | tool.
    Nur ein alter Agent ohne Countdown („Unbekannter Befehl“) lässt das Tool selbst herunterzählen.
    Ist das Gerät nicht erreichbar, bricht die Verbindung ab oder meldet es kein Ergebnis, gibt es einen
    AgentError („abgebrochen“) – nie „start“, denn ein Esc am Gerät könnte verloren gegangen sein."""
    lost = "Verbindung zum Gerät während des Countdowns abgebrochen – nicht gestartet"
    end = time.monotonic() + seconds
    sock = _connect(ip, key, port)
    try:
        try:
            wire.send_json(sock, {"cmd": "countdown", "seconds": seconds, "title": title})
        except OSError as e:
            raise AgentError(f"{lost} ({e})") from None
        while True:
            left = end - time.monotonic()
            tick(max(0, int(left + 0.999)))
            if cancel.is_set():
                return "tool"
            if sock is None:              # alter Agent: im Tool herunterzählen
                if left <= 0:
                    return "start"
                time.sleep(min(0.5, left))
                continue
            sock.settimeout(max(0.1, min(0.5, left + 5)))
            try:
                reply = wire.recv_json(sock)
            except TimeoutError:
                reply = None
            except ssl.SSLError as e:
                if "timed out" not in str(e):
                    raise AgentError(f"{lost} ({e})") from None
                reply = None
            except (OSError, wire.ProtocolError) as e:
                raise AgentError(f"{lost} ({e})") from None
            if reply is None:
                if left < -10:
                    raise AgentError("Gerät meldet das Ende des Countdowns nicht – nicht gestartet")
                continue
            if reply.get("type") == "countdown":
                result = reply.get("result")
                if result in ("start", "esc", "tool"):
                    return result
                raise AgentError(f"Unbekanntes Countdown-Ergebnis vom Gerät: {result!r} – nicht gestartet")
            message = str(reply.get("message") or reply.get("type") or "")
            if "Unbekannter Befehl" not in message:
                raise AgentError(f"Countdown am Gerät abgelehnt: {message} – nicht gestartet")
            sock.close()
            sock = None
    finally:
        if sock is not None:
            sock.close()


def banner(ip: str, key: bytes, lines: list[str], error: bool = False, port: int = wire.PORT) -> bool:
    """Gut sichtbare Meldung am Bildschirm des Geräts; False, wenn das nicht ging."""
    try:
        with _connect(ip, key, port) as sock:
            sock.settimeout(10)
            wire.send_json(sock, {"cmd": "banner", "lines": lines, "error": error})
            return wire.recv_json(sock).get("type") == "ok"
    except (AgentError, OSError, wire.ProtocolError):
        return False
