"""Agent-Seite: Disks erkennen und ein Disk-Image an das Tool streamen.

Ein Image besteht aus mehreren Dateien (werden vom Tool in einen Ordner geschrieben):
    <disk>.sfdisk          Partitionstabelle (sfdisk -d)
    <disk>-head.img        erstes MiB (MBR/GPT, Bootloader-Lücke)
    <disk>-tail.img        letztes MiB (GPT-Backup)
    <part>.<fs>.pcl[.zst]  partclone, nur belegte Blöcke
    <part>.dd.img[.zst]    unbekanntes/verschlüsseltes Dateisystem: alle Blöcke
Swap wird nicht gesichert, nur seine UUID/Label notiert.
Nur stdlib + externe Werkzeuge (lsblk, sfdisk, partclone, optional zstd).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import threading
import time
from typing import Callable, Iterator

from okula_recovery import wire
from okula_recovery.systools import find_tool, resolve

LIVE_MEDIUM = "/run/live/medium"
STICK_DATA = "/run/okula-data"  # Datenpartition des Restore-Sticks
HEAD_TAIL = 1024 * 1024
STEP_COMMAND_TIMEOUT = 60       # s für einen Befehlsschritt der Abbild-Sicherung
CHECKED_COMMAND_TIMEOUT = 120   # s für einen geprüften Befehl

# lsblk-FSTYPE → partclone-Variante
PARTCLONE = {
    "ext2": "extfs", "ext3": "extfs", "ext4": "extfs",
    "ntfs": "ntfs", "vfat": "fat", "exfat": "exfat",
    "btrfs": "btrfs", "xfs": "xfs", "hfsplus": "hfsp", "f2fs": "f2fs",
}
# Englisch und Deutsch, Punkt oder Komma (partclone folgt der Sprache des Sticks).
# Bewusst nicht "Complete:": das ist die Blockzeile und würde den Zeitwert überstimmen.
PROGRESS_RE = re.compile(rb"(?:Completed|Abgeschlossen):\s*(\d+(?:[.,]\d+)?)%")


def _c_env() -> dict:
    """Umgebung mit LC_ALL=C, damit partclone englisch ausgibt (nur für diese Prozesse)."""
    return {**os.environ, "LC_ALL": "C"}


# Fortschritt für die Anzeige am Agent-Bildschirm: (Anteil 0..1, Partition, übertragene Bytes)
Report = Callable[[float, str, int], None]


class ImagingError(Exception):
    pass


def _flatten_mounts(dev: dict) -> list[str]:
    result = [m for m in dev.get("mountpoints") or [] if m]
    for child in dev.get("children") or []:
        result += _flatten_mounts(child)
    return result


def _partition(d: dict) -> dict:
    return {
        "name": d["name"], "path": d.get("path") or f"/dev/{d['name']}", "size": int(d.get("size") or 0),
        "fstype": d.get("fstype") or "", "label": d.get("label") or "", "uuid": d.get("uuid") or "",
        "parttype": d.get("parttype") or "", "mounted": bool([m for m in d.get("mountpoints") or [] if m]),
    }


def parse_disks(output: str, types: tuple[str, ...] = ("disk",),
                skip: tuple[str, ...] = ("loop", "zram", "ram", "sr")) -> list[dict]:
    """Disks mit Partitionen aus `lsblk -J -b -o …`; der Boot-Stick selbst fällt weg.

    types/skip nur für Tests mit Loop-Devices ändern.
    """
    try:
        devices = json.loads(output).get("blockdevices", [])
    except (json.JSONDecodeError, AttributeError):
        return []
    disks = []
    for d in devices:
        if d.get("type") not in types or d["name"].startswith(skip):
            continue
        if any(m.startswith((LIVE_MEDIUM, STICK_DATA)) for m in _flatten_mounts(d)):
            continue  # davon läuft das Live-System bzw. das ist der Restore-Stick
        parts = [_partition(c) for c in d.get("children") or [] if c.get("type") == "part"]
        disks.append({
            "name": d["name"], "path": d.get("path") or f"/dev/{d['name']}", "size": int(d.get("size") or 0),
            "model": (d.get("model") or "").strip(), "serial": (d.get("serial") or "").strip(),
            "transport": d.get("tran") or "", "pttype": d.get("pttype") or "",
            "fstype": d.get("fstype") or "", "partitions": parts,
        })
    return disks


LSBLK_COLUMNS = "NAME,PATH,SIZE,TYPE,FSTYPE,LABEL,UUID,PARTTYPE,MODEL,SERIAL,TRAN,PTTYPE,MOUNTPOINTS"


def fill_fstypes(disks: list[dict]) -> list[dict]:
    """Fehlt lsblk das Dateisystem (udev hat die Partition noch nicht gesehen), direkt per blkid nachfragen –
    sonst würde eine NTFS-/ext4-Partition als Rohkopie gesichert und liesse sich nicht verkleinern."""
    for d in disks:
        for part in d["partitions"]:
            if part["fstype"]:
                continue
            try:
                r = subprocess.run(resolve(["blkid", "-p", "-o", "export", part["path"]]), capture_output=True, text=True,
                                   timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                continue
            found = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line) if r.returncode == 0 \
                else {}
            part["fstype"] = found.get("TYPE", "")
            part["uuid"] = part.get("uuid") or found.get("UUID", "")      # Swap: gleiche UUID wieder anlegen
            part["label"] = part.get("label") or found.get("LABEL", "")
    return disks


def list_disks() -> list[dict]:
    out = subprocess.run(resolve(["lsblk", "-J", "-b", "-o", LSBLK_COLUMNS]),
                         capture_output=True, text=True, timeout=15).stdout
    return fill_fstypes(parse_disks(out))


def tool_status() -> dict:
    return {"partclone": bool(find_tool("partclone.dd")), "zstd": bool(find_tool("zstd")),
            "sfdisk": bool(find_tool("sfdisk"))}


def partition_command(part: dict) -> tuple[str, list[str]] | None:
    """(Dateiendung, Befehl) für eine Partition; None = nicht sichern (Swap)."""
    fs = part["fstype"]
    if fs == "swap":
        return None
    variant = PARTCLONE.get(fs)
    if variant and find_tool(f"partclone.{variant}"):
        # Programmname ohne Pfad: das Tool liest daraus die Variante; voller Pfad erst beim Start (_run_pipe)
        return f"{fs}.pcl", [f"partclone.{variant}", "-c", "-s", part["path"], "-o", "-"]
    # unbekannt, verschlüsselt (BitLocker/LUKS), LVM …: Rohkopie aller Blöcke
    return "dd.img", ["partclone.dd", "-s", part["path"], "-o", "-"]


def make_plan(disk: dict, compress: bool) -> list[dict]:
    if not find_tool("partclone.dd"):
        raise ImagingError("partclone fehlt auf dem Agent-Stick – Stick mit aktuellem Tool neu erstellen")
    mounted = [p["path"] for p in disk["partitions"] if p["mounted"]]
    if mounted:
        raise ImagingError(f"Partition ist eingehängt: {', '.join(mounted)}")
    name, path = disk["name"], disk["path"]
    plan: list[dict] = [
        {"file": f"{name}.sfdisk", "kind": "command", "cmd": ["sfdisk", "-d", path], "optional": True},
        {"file": f"{name}-head.img", "kind": "range", "path": path, "offset": 0, "length": HEAD_TAIL},
        {"file": f"{name}-tail.img", "kind": "range", "path": path,
         "offset": max(0, disk["size"] - HEAD_TAIL), "length": HEAD_TAIL},
    ]
    parts = disk["partitions"] or ([{**disk, "label": "", "uuid": "", "parttype": "", "mounted": False}]
                                   if disk["fstype"] else [])
    for p in parts:
        cmd = partition_command(p)
        if cmd is None:
            plan.append({"file": None, "kind": "skip", "part": p["name"], "reason": "swap",
                         "uuid": p.get("uuid", ""), "label": p.get("label", "")})
            continue
        ext, argv = cmd
        suffix = ".zst" if compress else ""
        plan.append({"file": f"{p['name']}.{ext}{suffix}", "kind": "pipe", "part": p["name"],
                     "size": p["size"], "fstype": p["fstype"], "cmds": [argv] +
                     ([["zstd", "-1", "-T0", "-q", "-c"]] if compress else [])})
    return plan


class _Progress:
    """Liest stderr von partclone mit und merkt sich den letzten Prozentwert."""

    def __init__(self, stream):
        self.pct: float | None = None
        self.tail = b""
        self._line = b""  # angefangene Zeile aus dem vorigen Block
        self._thread = threading.Thread(target=self._read, args=(stream,), daemon=True)
        self._thread.start()

    def _read(self, stream) -> None:
        while chunk := stream.read1(4096) if hasattr(stream, "read1") else stream.read(4096):
            self.tail = (self.tail + chunk)[-4096:]
            data = self._line + chunk
            matches = PROGRESS_RE.findall(data)
            if matches:
                self.pct = float(matches[-1].replace(b",", b"."))
            self._line = re.split(rb"[\r\n]", data)[-1][-512:]

    def join(self) -> None:
        self._thread.join(timeout=5)


def _send_file(sock, name: str, chunks, info: dict, on_tick: Callable[[int], dict],
               check: Callable[[], None] | None = None) -> int:
    """Sendet eine Datei, gibt die Grösse zurück; check() läuft vor file_end (Exit-Codes prüfen)."""
    wire.send_json(sock, {"type": "file", "file": name, **info})
    h = hashlib.sha256()
    size = 0
    last = time.monotonic()
    for chunk in chunks:
        h.update(chunk)
        size += len(chunk)
        wire.send_data(sock, chunk)
        if time.monotonic() - last >= 1.0:
            last = time.monotonic()
            wire.send_json(sock, {"type": "progress", "file": name, "bytes": size, **on_tick(size)})
    if check:
        check()
    wire.send_json(sock, {"type": "file_end", "file": name, "size": size, "sha256": h.hexdigest()})
    return size


def _read_range(path: str, offset: int, length: int):
    with open(path, "rb") as f:
        f.seek(offset)
        yield f.read(length)


def _run_pipe(cmds: list[list[str]]):
    procs = []
    stdin = None
    for i, argv in enumerate(cmds):
        p = subprocess.Popen(resolve(argv), stdin=stdin, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE if i == 0 else subprocess.DEVNULL, env=_c_env())
        if stdin is not None:
            stdin.close()  # nur der nächste Prozess hält die Pipe
        stdin = p.stdout
        procs.append(p)
    return procs


def stream_disk_image(sock, disk_path: str, log: Callable[[str], None] = print,
                      report: Report | None = None) -> None:
    disk = {d["path"]: d for d in list_disks()}.get(disk_path)
    if disk is None:
        raise ImagingError(f"Disk {disk_path} nicht gefunden")
    compress = bool(find_tool("zstd"))
    plan = make_plan(disk, compress)
    wire.send_json(sock, {"type": "begin", "disk": disk, "plan": plan, "compression": "zstd" if compress else ""})
    total = sum(s["size"] for s in plan if s["kind"] == "pipe") or 1
    done = 0          # Grösse der fertigen Partitionen
    sent_before = 0   # übertragene Bytes der fertigen Partitionen

    for step in plan:
        if step["kind"] == "skip":
            continue
        name = step["file"]
        if step["kind"] == "range":
            _send_file(sock, name, _read_range(step["path"], step["offset"], step["length"]), {}, lambda n: {})
        elif step["kind"] == "command":
            r = subprocess.run(resolve(step["cmd"]), capture_output=True, timeout=STEP_COMMAND_TIMEOUT)
            if r.returncode != 0:
                if step.get("optional"):
                    continue
                raise ImagingError(r.stderr.decode(errors="replace").strip())
            _send_file(sock, name, [r.stdout], {}, lambda n: {})
        else:
            log(f"{step['part']} wird gesichert ({step['fstype'] or 'unbekannt'}) …")
            procs = _run_pipe(step["cmds"])
            progress = _Progress(procs[0].stderr)
            out = procs[-1].stdout

            def chunks():
                while chunk := out.read(wire.CHUNK):
                    yield chunk

            def check():
                codes = [p.wait() for p in procs]
                progress.join()
                if any(codes):
                    msg = progress.tail.decode(errors="replace").replace("\r", "\n").strip().splitlines()
                    raise ImagingError(f"{step['cmds'][0][0]} für {step['part']} fehlgeschlagen: "
                                       f"{msg[-1] if msg else codes}")

            def tick(n: int) -> dict:
                if report:
                    pct = progress.pct or 0.0
                    report((done + step["size"] * pct / 100) / total, step["part"], sent_before + n)
                return {"part": step["part"], "pct": progress.pct}

            try:
                sent_before += _send_file(sock, name, chunks(), {"part": step["part"], "total": step["size"]},
                                          tick, check)
                done += step["size"]
            finally:
                for p in procs:
                    if p.poll() is None:
                        p.kill()
                    p.wait()
                progress.join()
                for p in procs:
                    for stream in (p.stdout, p.stderr):
                        if stream:
                            stream.close()
    wire.send_json(sock, {"type": "end"})


# ---------- Zurückspielen ----------

MBR_BOOTCODE = 440  # Bytes 0–439; danach Disk-Signatur und Tabelle (schreibt sfdisk)
GPT_END = 34 * 512  # Schutz-MBR + GPT-Header + Einträge (512-Byte-Sektoren)


def partition_number(disk_name: str, part_name: str) -> int:
    rest = part_name[len(disk_name):] if part_name.startswith(disk_name) else part_name
    m = re.search(r"(\d+)$", rest)
    if not m:
        raise ImagingError(f"Partitionsnummer von {part_name} unbekannt")
    return int(m.group(1))


def partition_device(disk_path: str, number: int) -> str:
    return f"{disk_path}p{number}" if disk_path[-1].isdigit() else f"{disk_path}{number}"


def prepare_sfdisk(dump: str, enlarge: bool) -> str:
    """Dump für die Zieldisk: Gerätename weg, bei grösserer Disk auch last-lba (GPT-Ende neu)."""
    lines = []
    for line in dump.splitlines():
        if line.startswith("device:") or (enlarge and line.startswith("last-lba:")):
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def sfdisk_starts(dump: str) -> list[int]:
    return [int(m) for m in re.findall(r"start=\s*(\d+)", dump)]


def sfdisk_sector_size(dump: str) -> int | None:
    m = re.search(r"^sector-size:\s*(\d+)", dump, re.M)
    return int(m.group(1)) if m else None


DECOMPRESS = {"zstd": ["zstd", "-d", "-q", "-c"], "gzip": ["gzip", "-d", "-c"], "bzip2": ["bzip2", "-d", "-c"],
              "xz": ["xz", "-d", "-c"], "lz4": ["lz4", "-d", "-c"], "lzop": ["lzop", "-d", "-c"]}


def decompressor(step: dict) -> list[str] | None:
    """Entpacker für einen Schritt; Okula-Images: „compressed“ = zstd, Clonezilla: „compression“."""
    comp = step.get("compression")
    if comp is None:
        comp = "zstd" if step.get("compressed") else ""
    if not comp:
        return None
    if comp not in DECOMPRESS:
        raise ImagingError(f"Unbekannte Kompression: {comp}")
    if comp == "gzip" and find_tool("pigz"):
        return ["pigz", "-d", "-c"]  # parallel, deutlich schneller
    return DECOMPRESS[comp]


def restore_command(step: dict, device: str) -> list[list[str]]:
    """Pipeline zum Zurückschreiben einer Partition (ohne die Daten-Quelle)."""
    dec = decompressor(step)
    cmds = [dec] if dec else []
    if step["kind"] == "pcl":
        if not re.fullmatch(r"[a-z0-9+]+", step.get("variant", "")):
            raise ImagingError(f"Ungültiges Dateisystem: {step.get('variant')}")
        cmds.append([f"partclone.{step['variant']}", "-r", "-s", "-", "-o", device])
    else:
        cmds.append(["dd", f"of={device}", "bs=4M", "conv=fsync", "status=none"])
    return cmds


def _run_checked(cmd: list[str], input: str | None = None) -> None:
    r = subprocess.run(resolve(cmd), input=input, capture_output=True, text=True, timeout=CHECKED_COMMAND_TIMEOUT)
    if r.returncode != 0:
        raise ImagingError(f"{' '.join(cmd)}: {(r.stderr or r.stdout).strip()}")


def _wait_for(paths: list[str], timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if all(os.path.exists(p) for p in paths):
            return
        time.sleep(0.2)
    missing = [p for p in paths if not os.path.exists(p)]
    raise ImagingError(f"Partitionen erscheinen nicht: {', '.join(missing)}")


def check_restore(target: dict, source: dict, steps: list[dict]) -> None:
    mounted = [p["path"] for p in target["partitions"] if p["mounted"]]
    if mounted:
        raise ImagingError(f"Partition der Zieldisk ist eingehängt: {', '.join(mounted)}")
    if target["size"] < int(source.get("size") or 0):
        raise ImagingError(f"Zieldisk zu klein: {target['size'] / 1000**3:.1f} GB < "
                           f"{int(source['size']) / 1000**3:.1f} GB")
    needed = {c[0] for s in steps if s["kind"] in ("pcl", "dd") for c in restore_command(s, "/dev/null")}
    missing = sorted(t for t in needed if not find_tool(t))
    if missing:
        raise ImagingError(f"Werkzeuge fehlen auf dem Agent-Stick: {', '.join(missing)}")


def write_partition_table(target: dict, source: dict, dump: str, head: bytes) -> None:
    disk = target["path"]
    for p in target["partitions"]:
        subprocess.run(resolve(["wipefs", "-a", "-q", p["path"]]), capture_output=True)
    _run_checked(["wipefs", "-a", "-q", disk])
    if not dump:
        return  # Dateisystem direkt auf der Disk, keine Tabelle
    enlarge = target["size"] > int(source.get("size") or 0)
    _run_checked(["sfdisk", "-q", "--wipe", "always", disk], input=prepare_sfdisk(dump, enlarge))
    # Bootcode und Bootloader-Lücke vor der ersten Partition aus dem Image zurückschreiben
    starts = sfdisk_starts(dump)
    first = min(starts) * (sfdisk_sector_size(dump) or 512) if starts else len(head)
    gap_from = GPT_END if source.get("pttype") == "gpt" else 512
    with open(disk, "r+b") as f:
        f.write(head[:MBR_BOOTCODE])
        if first > gap_from:
            f.seek(gap_from)
            f.write(head[gap_from:min(first, len(head))])
        f.flush()
        os.fsync(f.fileno())
    subprocess.run(resolve(["partx", "-u", disk]), capture_output=True)
    subprocess.run(resolve(["udevadm", "settle"]), capture_output=True)


def _frames(sock, expected: dict):
    """Daten-Frames einer Datei bis file_end; prüft dabei SHA256 und Grösse der Übertragung."""
    h = hashlib.sha256()
    size = 0
    while True:
        kind, payload = wire.recv_frame(sock)
        if kind == wire.FRAME_DATA:
            h.update(payload)
            size += len(payload)
            yield payload
            continue
        if payload.get("type") != "file_end":
            raise ImagingError(f"Unerwartete Nachricht: {payload.get('type')}")
        if payload.get("sha256") != h.hexdigest() or payload.get("size") != size:
            raise ImagingError(f"Prüfsumme von {expected['file']} stimmt nicht – Übertragung fehlerhaft")
        return


def read_pieces(pieces: list) -> Iterator[bytes]:
    """(Gesplittete) Image-Dateien als ein Datenstrom (Restore-Stick)."""
    for piece in pieces:
        with open(piece, "rb") as fh:
            while chunk := fh.read(wire.CHUNK):
                yield chunk


def _pipe_into(cmds: list[list[str]], chunks, expected: dict,
               on_bytes: Callable[[int], None] | None = None) -> None:
    """Schreibt einen Datenstrom in die Restore-Pipeline und prüft die Exit-Codes."""
    procs = []
    stdin = subprocess.PIPE
    for i, argv in enumerate(cmds):
        last = i == len(cmds) - 1
        p = subprocess.Popen(resolve(argv), stdin=stdin, stdout=subprocess.DEVNULL if last else subprocess.PIPE,
                             stderr=subprocess.PIPE if last else subprocess.DEVNULL, env=_c_env())
        if i > 0:
            procs[-1].stdout.close()
        procs.append(p)
        stdin = p.stdout
    progress = _Progress(procs[-1].stderr)
    sink = procs[0].stdin
    size = 0
    try:
        for payload in chunks:
            size += len(payload)
            if on_bytes:
                on_bytes(size)
            try:
                sink.write(payload)
            except BrokenPipeError:
                break  # Prozess ist ausgestiegen, Exit-Code unten
        try:
            sink.close()
        except BrokenPipeError:
            pass
        codes = [p.wait() for p in procs]
        progress.join()
        if any(codes):
            msg = progress.tail.decode(errors="replace").replace("\r", "\n").strip().splitlines()
            raise ImagingError(f"Zurückschreiben von {expected['part']} fehlgeschlagen: {msg[-1] if msg else codes}")
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait()
        progress.join()
        for p in procs:
            for stream in (p.stdin, p.stdout, p.stderr):
                if stream:
                    try:
                        stream.close()
                    except BrokenPipeError:
                        pass


def prepare_target(target: dict, source: dict, steps: list[dict], sfdisk: str, head: bytes,
                   log: Callable[[str], None] = print) -> dict[str, str]:
    """Prüft die Zieldisk, schreibt Tabelle + Bootcode und liefert Partition → Gerät."""
    check_restore(target, source, steps)
    if len(head) < MBR_BOOTCODE:
        raise ImagingError("Image ohne Kopfbereich (head.img)")
    log(f"Partitionstabelle wird auf {target['path']} geschrieben …")
    write_partition_table(target, source, sfdisk, head)
    devices = {}
    for s in steps:
        if source.get("partitions"):
            devices[s["part"]] = partition_device(target["path"], partition_number(source["name"], s["part"]))
        else:
            devices[s["part"]] = target["path"]
    _wait_for(sorted(set(devices.values())))
    return devices


def finish_target(steps: list[dict], devices: dict[str, str]) -> None:
    for s in steps:
        if s["kind"] == "swap":
            cmd = ["mkswap", "-q"]
            if s.get("uuid"):
                cmd += ["-U", s["uuid"]]
            if s.get("label"):
                cmd += ["-L", s["label"]]
            subprocess.run(resolve(cmd + [devices[s["part"]]]), capture_output=True)
    subprocess.run(["sync"])


def _find_target(path: str) -> dict:
    target = {d["path"]: d for d in list_disks()}.get(path)
    if target is None:
        raise ImagingError(f"Zieldisk {path} nicht gefunden")
    return target


def restore_disk(sock, req: dict, log: Callable[[str], None] = print, report: Report | None = None) -> None:
    """Zurückspielen mit Daten vom Tool (Steuerverbindung)."""
    target = _find_target(str(req.get("disk") or ""))
    source = req.get("source") or {}
    steps = req.get("steps") or []
    devices = prepare_target(target, source, steps, req.get("sfdisk") or "", bytes.fromhex(req.get("head") or ""), log)
    wire.send_json(sock, {"type": "ready", "devices": devices})

    by_file = {s["file"]: s for s in steps if s.get("file")}
    total = sum(int(s.get("size") or 0) for s in by_file.values()) or 1
    received = 0  # Bytes der fertigen Dateien
    while True:
        msg = wire.recv_json(sock)
        if msg.get("type") == "end":
            break
        if msg.get("type") != "file" or msg.get("file") not in by_file:
            raise ImagingError(f"Unerwartete Datei: {msg.get('file')}")
        step = by_file[msg["file"]]
        log(f"{step['part']} wird geschrieben → {devices[step['part']]} …")
        before = received
        _pipe_into(restore_command(step, devices[step["part"]]), _frames(sock, step), step,
                   (lambda n, p=step["part"], b=before: report((b + n) / total, p, b + n)) if report else None)
        received += int(step.get("size") or 0)
        wire.send_json(sock, {"type": "file_done", "file": step["file"]})
    finish_target(steps, devices)
    wire.send_json(sock, {"type": "done"})


def restore_local(target_path: str, src: dict, log: Callable[[str], None] = print,
                  report: Report | None = None) -> None:
    """Zurückspielen aus lokalen Dateien (Restore-Stick); src wie agentclient.image_source()."""
    target = _find_target(target_path)
    steps = src["steps"]
    devices = prepare_target(target, src["source"], steps, src["sfdisk"], src["head"], log)
    files = [s for s in steps if s.get("pieces")]
    total = sum(int(s.get("size") or 0) for s in files) or 1
    done = 0
    for step in files:
        log(f"{step['part']} wird geschrieben → {devices[step['part']]} …")
        before = done
        _pipe_into(restore_command(step, devices[step["part"]]), read_pieces(step["pieces"]), step,
                   (lambda n, p=step["part"], b=before: report((b + n) / total, p, b + n)) if report else None)
        done += int(step.get("size") or 0)
    finish_target(steps, devices)
