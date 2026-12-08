"""Agent für den USB-Stick: meldet die Maschine beim Okula Recovery Tool im LAN an.

Start: python3 -m okula_recovery.agent   (auf dem Stick als systemd-Dienst)
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

from okula_recovery import (__version__, biosread, deploy, discovery, filebackup, hwtest, imaging, inventory,
                            network, wininstall, wire)


# So lange ohne IPv4, dann DHCP nachfassen bzw. Link-Local-Adresse setzen
LINK_LOCAL_AFTER = 25
DHCP_CLIENTS = (
    ["dhcpcd", "-1", "-4", "-t", "15"],
    ["dhclient", "-1", "-4"],
    ["udhcpc", "-n", "-q", "-t", "5", "-i"],
)


# Terminal der Zielmaschine für die wichtigsten Meldungen (ohne systemd-Präfix); leer = keins
console = ""


def log(msg: str, show: bool = False) -> None:
    """Protokoll ins Journal; show=True zusätzlich kurz und ohne Präfix auf den Bildschirm."""
    print(msg, flush=True)
    if show and console:
        try:
            with open(console, "a") as tty:
                tty.write(f"\n  » {msg}\n")
        except OSError:
            pass


def wired_interfaces(net_dir: Path = Path("/sys/class/net")) -> list[str]:
    result = []
    for iface in sorted(net_dir.iterdir()):
        if iface.name == "lo" or not (iface / "device").exists() or (iface / "wireless").exists():
            continue
        result.append(iface.name)
    return result


def link_local_address(mac: str) -> str:
    """Feste 169.254.x.y aus der MAC (RFC 3927: 169.254.1.0–169.254.254.255)."""
    b = [int(x, 16) for x in mac.split(":")]
    return f"169.254.{1 + b[4] % 254}.{b[5]}"


def _try(cmd: list[str], timeout: int = 40) -> None:
    try:
        subprocess.run(cmd, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        pass


def ensure_network(server: str | None) -> None:
    """Kein DHCP-Lease: Interfaces hochfahren, DHCP nachfassen, sonst Link-Local.

    Der Agent funktioniert damit in jedem Netz, auch ohne DHCP-Server; das Tool
    findet ihn über den Broadcast an 255.255.255.255, egal welche IP er hat.
    """
    ifaces = wired_interfaces()
    for name in ifaces:
        _try(["ip", "link", "set", name, "up"], timeout=5)
    time.sleep(3)
    for name in ifaces:
        try:
            carrier = Path(f"/sys/class/net/{name}/carrier").read_text().strip()
        except OSError:
            carrier = ""
        if carrier != "1":
            continue  # kein Kabel
        for cmd in DHCP_CLIENTS:
            if shutil.which(cmd[0]):
                log(f"Keine IP – DHCP-Anfrage mit {cmd[0]} auf {name} …")
                _try([*cmd, name])
                break
        if primary_ip(server):
            return
        addr = link_local_address(Path(f"/sys/class/net/{name}/address").read_text().strip())
        log(f"Kein DHCP im Netz – verwende Link-Local-Adresse {addr} auf {name}", show=True)
        _try(["ip", "addr", "add", f"{addr}/16", "dev", name], timeout=5)
        # Ohne Route ist der Broadcast an 255.255.255.255 nicht sendbar
        _try(["ip", "route", "add", "default", "dev", name, "metric", "9999"], timeout=5)
        return


# ---------- Fortschritt am Bildschirm ----------

def format_eta(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 1:
        return "< 1 min"
    if minutes < 60:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60:02d} min"


class ConsoleBar:
    """Einzeiliger Fortschrittsbalken auf dem Terminal der Zielmaschine (nur ASCII)."""

    WIDTH = 30

    def __init__(self, path: str, title: str):
        self.path = path
        self.started = time.monotonic()
        self.last = 0.0
        self._write(f"\n  {title}\n")

    @classmethod
    def render(cls, fraction: float, label: str, transferred: int, elapsed: float) -> str:
        f = max(0.0, min(1.0, fraction))
        filled = int(f * cls.WIDTH)
        bar = "=" * filled + (">" + " " * (cls.WIDTH - filled - 1) if filled < cls.WIDTH else "")
        rate = transferred / elapsed if elapsed > 0 else 0
        line = f"  [{bar}] {f * 100:3.0f} %  {label}"
        if transferred > 0:
            line += f"  {rate / 1e6:.0f} MB/s"
        if 0.02 < f < 1 and elapsed > 10:
            line += f"  noch ca. {format_eta(elapsed * (1 - f) / f)}"
        return line

    def __call__(self, fraction: float, label: str, transferred: int) -> None:
        now = time.monotonic()
        if now - self.last < 1.0:
            return
        self.last = now
        self._write("\r\033[K" + self.render(fraction, label, transferred, now - self.started))

    def finish(self, text: str) -> None:
        self._write(f"\r\033[K  {text}\n")

    def _write(self, text: str) -> None:
        try:
            with open(self.path, "a") as tty:
                tty.write(text)
        except OSError:
            pass


def power_action(action: str) -> None:
    subprocess.run(["systemctl", action], capture_output=True)


def planned_power(action: str) -> bool:
    """Geplanter Neustart/Herunterfahren (Timer): unmittelbar vorher nochmals prüfen, ob ein Auftrag läuft
    (Ä-048, R-agent 3). Läuft einer, nichts tun – Meldung am Bildschirm und in der Status-Spalte des Tools."""
    if disk_locks.busy():
        what = "Herunterfahren" if action == "poweroff" else "Neustart"
        text = f"{what} nicht ausgeführt – auf einer Disk läuft ein Auftrag"
        log(f"{text}. Danach von Hand {'herunterfahren' if action == 'poweroff' else 'neu starten'}.", show=True)
        job_state.set_notice(text, None)
        return False
    power_action(action)
    return True


# ---------- Steuerdienst (Tool → Agent) ----------

KEY_FILE = "/etc/okula-agent.key"
HANDSHAKE_TIMEOUT = 15      # s bis der TLS-Handshake steht (Ä-048, R-agent 2)
MAX_CONNECTIONS = 32        # gleichzeitige Verbindungen zum Steuerdienst; darüber wird sofort geschlossen
ACCEPT_RETRY = 0.5          # s Pause nach einem Fehler bei accept() (z. B. keine Dateideskriptoren frei)


def on_disk(part: str, disk: str) -> bool:
    """Gehört die Partition (bzw. Disk) part zur Disk disk? /dev/sda1 ja, /dev/sdaa1 nein (Ä-048)."""
    if not part or not disk or not part.startswith(disk):
        return False
    rest = part[len(disk):]
    return rest == "" or bool(re.fullmatch(r"p?\d+", rest))


class DiskLocks:
    """Pro Disk höchstens ein Auftrag; verschiedene Disks (und Geräte) laufen parallel."""

    def __init__(self):
        self._lock = threading.Lock()
        self._active: dict[str, str] = {}  # Disk → Auftragsart

    def acquire(self, disk: str, kind: str) -> bool:
        with self._lock:
            if disk in self._active:
                return False
            self._active[disk] = kind
            return True

    def release(self, disk: str) -> None:
        with self._lock:
            self._active.pop(disk, None)

    def active(self) -> dict[str, str]:
        with self._lock:
            return dict(self._active)

    def busy(self) -> bool:
        return bool(self.active())


disk_locks = DiskLocks()
inspect_lock = threading.Lock()  # Inventar hängt Partitionen kurz ein – Aufträge warten darauf


class Inventory:
    """Inventar des Geräts: einmal beim Start gesammelt, nach einem Restore und auf Wunsch neu."""

    def __init__(self):
        self.data: dict | None = None
        self.version = 0

    def collect(self) -> dict:
        with inspect_lock:
            data = inventory.collect(with_os=os.geteuid() == 0, skip=set(disk_locks.active()))
            self.data, self.version = data, self.version + 1
        log(f"Inventar gesammelt (Version {self.version})")
        return data

    def get(self, refresh: bool = False) -> dict:
        if not refresh and self.data is None:
            with inspect_lock:  # das Sammeln beim Start läuft evtl. noch – darauf warten statt doppelt
                pass
        return self.collect() if refresh or self.data is None else self.data


inventory_state = Inventory()


class JobState:
    """Was gerade läuft – für die Beacons (Status-Spalte im Tool) und den Bildschirm.

    Aufträge laufen hier (Image, Zurückspielen; mehrere parallel) oder werden im Tool
    vorbereitet (Image-Prüfung, per „notify“ gemeldet). Meldungen aus dem Tool verfallen
    nach NOTICE_TTL, damit ein abgestürztes Tool keinen ewigen Status hinterlässt.
    """

    NOTICE_TTL = 30

    def __init__(self):
        self.lock = threading.Lock()
        self.jobs: dict[int, tuple[str, float | None]] = {}
        self.notice_text = ""
        self.notice_fraction: float | None = None
        self.updated = 0.0
        self.bar: ConsoleBar | None = None
        self.bar_title = ""
        self.screen_lock = threading.RLock()   # Ä-048 (R-agent 8): notice/end_notice aus mehreren Verbindungen

    def update(self, job: int, kind: str, fraction: float | None) -> None:
        with self.lock:
            self.jobs[job] = (kind, fraction)

    def finish(self, job: int) -> None:
        with self.lock:
            self.jobs.pop(job, None)

    def set_notice(self, text: str, fraction: float | None) -> None:
        with self.lock:
            self.notice_text, self.notice_fraction, self.updated = text, fraction, time.monotonic()

    def clear_notice(self) -> None:
        with self.lock:
            self.notice_text, self.notice_fraction = "", None

    def beacon(self) -> dict:
        with self.lock:
            if len(self.jobs) == 1:
                kind, fraction = next(iter(self.jobs.values()))
                return {"job": kind, "progress": fraction}
            if self.jobs:
                return {"job": f"{len(self.jobs)} Aufträge", "progress": None}
            if self.notice_text and time.monotonic() - self.updated <= self.NOTICE_TTL:
                return {"job": self.notice_text, "progress": self.notice_fraction}
            return {"job": "", "progress": None}

    # Bildschirm für Meldungen aus dem Tool (eigene Aufträge haben ihren eigenen Balken)
    def notice(self, title: str, fraction: float | None, label: str, result: str = "") -> None:
        if not console:
            return
        with self.screen_lock:
            if self.bar is None or self.bar_title != title:
                self.end_notice("")
                self.bar = ConsoleBar(console, title)
                self.bar_title = title
            if result:
                self.end_notice(result)
            elif fraction is not None:
                self.bar(fraction, label, 0)

    def end_notice(self, result: str) -> None:
        with self.screen_lock:
            if self.bar is not None:
                self.bar.finish(f"» {result}" if result else "")
                self.bar = None
                self.bar_title = ""


job_state = JobState()
_job_ids = iter(range(1, 1 << 62))


def run_job(tls, addr, req: dict, kind: str) -> None:
    """Disk-Image („image“), Zurückspielen („restore“) oder Windows-Installation („install“) –
    parallel zu Aufträgen auf anderen Disks."""
    disk = str(req.get("disk") or "")
    label = {"image": "Disk-Image", "restore": "Zurückspielen", "install": "Windows-Installation",
             "bootprep": "Installation", "backup": "Backup", "filerestore": "Dateien zurückschreiben",
             "customize": "Anpassen", "deliver": "Ordner senden", "tweak": "Windows anpassen",
             "software": "Software installieren"}[kind]
    if not disk_locks.acquire(disk, kind):
        wire.send_json(tls, {"type": "error", "message": f"Auf {disk} läuft bereits ein Auftrag"})
        return
    job = next(_job_ids)
    ok = False
    bar = None
    try:
        with inspect_lock:
            pass  # läuft gerade das Inventar, erst danach beginnen
        alone = len(disk_locks.active()) == 1
        if kind == "restore":
            job_state.end_notice("Image im Tool geprüft – Zurückspielen startet")
            job_state.clear_notice()
        title = {"image": f"Disk-Image von {disk} läuft",
                 "restore": f"Image wird auf {disk} zurückgespielt",
                 "install": f"Windows-Installation wird auf {disk} vorbereitet",
                 "bootprep": f"Installation wird auf {disk} vorbereitet",
                 "backup": f"Backup von {disk} läuft",
                 "filerestore": f"Dateien werden auf {disk} zurückgeschrieben",
                 "customize": f"System auf {disk} wird angepasst (Name, Key)",
                 "deliver": f"Ordner werden auf den Desktop gelegt ({disk})",
                 "tweak": f"Windows-Einstellungen werden auf {disk} abgelegt",
                 "software": f"Software wird auf {disk} abgelegt"}[kind] + " – Maschine nicht ausschalten"
        # Mehrere parallele Aufträge: keine Balken (würden sich überschreiben), nur Meldungen
        bar = ConsoleBar(console, title) if console and alone else None
        job_state.update(job, label, 0.0)
        log(f"{label} auf {disk} für {addr[0]} gestartet", show=not bar)

        def report(fraction: float, part: str, transferred: int) -> None:
            job_state.update(job, label, fraction)
            if bar:
                bar(fraction, part, transferred)

        if kind == "image":
            imaging.stream_disk_image(tls, disk, log, report)
        elif kind == "backup":
            filebackup.backup(tls, req, log, report)
        elif kind == "filerestore":
            filebackup.restore_files(tls, req, log, report)
        elif kind == "customize":
            wire.send_json(tls, deploy.customize(req, log))
        elif kind == "deliver":
            deploy.deliver(tls, req, log, report)
        elif kind == "tweak":
            wire.send_json(tls, deploy.tweak(req, log))
        elif kind == "software":
            deploy.software(tls, req, log, report)
        elif kind in ("install", "bootprep"):
            entry = (wininstall.install if kind == "install" else wininstall.bootprep)(tls, req, log, report)
            wire.send_json(tls, {"type": "done", "boot": entry})
        else:
            imaging.restore_disk(tls, req, log, report)
        ok = True
        log(f"{label} auf {disk} fertig", show=not bar)
    except (imaging.ImagingError, OSError) as e:
        msg = filebackup.scrub(str(e), *filebackup.bitlocker_keys(req.get("bitlocker")).values())  # I-012
        log(f"{label} auf {disk} fehlgeschlagen: {msg}", show=not bar)
        wire.send_json(tls, {"type": "error", "message": msg})
    finally:
        if bar:
            # Der Agent läuft vom Stick: nie abziehen, solange er läuft (sonst klappt der Neustart nicht)
            done_text = {"image": "fertig",
                         "restore": "zurückgespielt – herunterfahren, dann Stick abziehen und einschalten",
                         "install": "vorbereitet – Neustart in 15 s, Stick stecken lassen "
                                    "(abziehen, sobald Windows installiert wird)",
                         "bootprep": "vorbereitet – Neustart in 15 s, Stick stecken lassen "
                                     "(abziehen, sobald die Installation läuft)",
                         "backup": "fertig", "filerestore": "fertig", "customize": "fertig",
                         "deliver": "fertig",
                         "tweak": "fertig – wird beim nächsten Windows-Start umgesetzt",
                         "software": "fertig – wird beim nächsten Windows-Start installiert"}[kind]
            result = done_text if ok else ("abgebrochen" if kind in ("image", "customize", "deliver", "tweak",
                                                                     "software")
                                           else "abgebrochen – Disk ist unvollständig")
            bar.finish(f"» {label} auf {disk}: {result}")
        job_state.finish(job)
        disk_locks.release(disk)
    if ok and kind in ("restore", "customize"):
        threading.Thread(target=inventory_state.collect, daemon=True).start()  # neues Betriebssystem erfassen
    if ok and kind in ("install", "bootprep") and req.get("reboot"):
        if disk_locks.busy():
            log("Kein Neustart – auf einer anderen Disk läuft noch ein Auftrag. Danach neu starten.", show=True)
        else:
            log("Neustart in 15 s – Agent-Stick stecken lassen: das Gerät startet einmalig von der Disk "
                "(BootNext). Stick abziehen, sobald die Installation läuft.", show=True)
            threading.Timer(15, planned_power, args=("reboot",)).start()


def run_hwtest(tls, addr, req: dict) -> None:
    """Hardware-Test (I-023): nur lesend; die gewählten Disks sind währenddessen für Aufträge gesperrt."""
    import select
    known = {d["path"]: d for d in imaging.list_disks()}
    disks = [known[p] for p in req.get("disks") or [] if p in known]
    locked = []
    for d in disks:
        if not disk_locks.acquire(d["path"], "hwtest"):
            for p in locked:
                disk_locks.release(p)
            wire.send_json(tls, {"type": "error", "message": f"Auf {d['path']} läuft bereits ein Auftrag"})
            return
        locked.append(d["path"])
    job = next(_job_ids)
    level = "Gründlich" if req.get("level") == "thorough" else "Schnelltest"
    state = {"cancel": False}

    def cancel() -> bool:
        """Tool hat abgebrochen (Meldung „cancel“ oder Verbindung zu)?"""
        if state["cancel"]:
            return True
        try:
            if tls.pending() or select.select([tls], [], [], 0)[0]:
                msg = wire.recv_json(tls)
                state["cancel"] = msg.get("type") == "cancel"
        except (OSError, wire.ProtocolError):
            state["cancel"] = True
        return state["cancel"]

    def emit(ev: dict) -> None:
        if ev.get("event") == "step_start":
            log(f"Hardware-Test: {ev['title']} …", show=True)
            job_state.update(job, "Hardware-Test", ev.get("index", 0) / max(1, ev.get("count", 1)))
        elif ev.get("event") == "step":
            r = ev["result"]
            log(f"  {hwtest.SYMBOL.get(r['status'], '?')} {r['title']}: {r['summary']}", show=True)
        wire.send_json(tls, {"type": "hw", **ev})

    def wait_ack() -> None:
        msg = wire.recv_json(tls)
        if msg.get("type") != "net_ack":
            state["cancel"] = True
            raise hwtest.Cancelled()

    try:
        job_state.update(job, "Hardware-Test", 0.0)
        log(f"Hardware-Test ({level}) für {addr[0]} gestartet – nur lesend, nichts wird verändert", show=True)
        report = hwtest.run(req, disks, emit, cancel, lambda b: wire.send_data(tls, b), wait_ack)
        report["agent_version"] = __version__
        wire.send_json(tls, {"type": "done", "report": report})
        log(f"Hardware-Test ({level}) fertig", show=True)
    except hwtest.Cancelled:
        log("Hardware-Test abgebrochen", show=True)
        try:
            wire.send_json(tls, {"type": "error", "message": "Hardware-Test abgebrochen"})
        except OSError:
            pass
    finally:
        job_state.finish(job)
        for p in locked:
            disk_locks.release(p)


# ---------- B-021: Uhr nach dem Server stellen ----------
#
# Befund 24.11.2026: Zeitstempel des Agents 1 h vor (start2.bin.okula-… 17:02 statt 16:02). Ursache: Windows führt
# die Hardware-Uhr (RTC) in Ortszeit, der Kernel des Live-Systems liest sie beim Start als UTC; die Zeitzone
# Europe/Zurich (Startparameter timezone=) rechnet dann nochmals +1 h (Winter) bzw. +2 h (Sommer) dazu. Einen
# Zeitserver hat der Agent nicht. Abhilfe: Jede Anfrage des Tools trägt die Uhrzeit des Servers („now“, wire.send_json);
# weicht die Uhr des Agents mehr als CLOCK_TOLERANCE ab, stellt er die Systemuhr (clock_settime). Die Hardware-Uhr
# bleibt unverändert – kein hwclock --systohc, und ohne NTP-Synchronisation schreibt der Kernel die RTC nicht zurück.
CLOCK_TOLERANCE = 5.0           # s – Laufzeit der Anfrage und kleine Gangunterschiede nicht korrigieren
CLOCK_MIN = 1_700_000_000       # 14.11.2023 – kleiner: keine gültige Server-Uhr
CLOCK_MAX = 4_102_444_800       # 1.1.2100
_clock_lock = threading.Lock()


def sync_clock(now, set_time=None) -> float | None:
    """Systemuhr nach der Server-Uhr stellen (now = Sekunden seit 1970, UTC). Gibt die Korrektur in Sekunden zurück
    (positiv = Agent ging nach) bzw. None (nichts zu tun, ungültig oder nicht möglich). Fehler nur ins Protokoll."""
    if isinstance(now, bool) or not isinstance(now, (int, float)) or not CLOCK_MIN < now < CLOCK_MAX:
        return None
    with _clock_lock:
        diff = float(now) - time.time()
        if abs(diff) <= CLOCK_TOLERANCE:
            return None
        try:
            (set_time or (lambda t: time.clock_settime(time.CLOCK_REALTIME, t)))(float(now))
        except (OSError, AttributeError) as e:          # kein root (Demo-Gerät) bzw. Plattform ohne clock_settime
            log(f"Uhr nicht gestellt ({e}) – Zeitstempel des Agents können abweichen")
            return None
    when = "vor" if diff < 0 else "nach"
    log(f"Uhr nach dem Server gestellt (ging {abs(diff):.0f} s {when}; Hardware-Uhr unverändert)")
    return diff


def load_key(path: str) -> bytes | None:
    try:
        key = bytes.fromhex(Path(path).read_text().strip())
    except (OSError, ValueError):
        return None
    return key if len(key) == wire.KEY_LEN else None


def handle_connection(ctx: ssl.SSLContext, conn: socket.socket, addr) -> None:
    tls = None
    try:
        conn.settimeout(HANDSHAKE_TIMEOUT)      # Ä-048 (R-agent 2): wer nichts sendet, hält keinen Thread fest
        with ctx.wrap_socket(conn, server_side=True) as tls:
            tls.settimeout(900)
            req = wire.recv_json(tls)
            sync_clock(req.get("now"))                 # B-021: vor dem Auftrag (Zeitstempel, Umbenennen, Marke)
            cmd = req.get("cmd")
            if cmd == "info":
                wire.send_json(tls, {"type": "info", "hostname": socket.gethostname(), "version": __version__,
                                     "disks": imaging.list_disks(), "tools": imaging.tool_status(),
                                     "busy": disk_locks.busy(), "active": disk_locks.active()})
            elif cmd in ("image", "restore", "install", "bootprep", "backup", "filerestore", "customize", "deliver",
                         "tweak", "software"):
                run_job(tls, addr, req, cmd)
            elif cmd in ("profiles", "browse", "estimate"):
                # kurze Abfragen fürs Backup; hängen Partitionen lesend ein – nicht auf Disks mit Auftrag
                busy = set(disk_locks.active())
                keys = filebackup.bitlocker_keys(req.get("bitlocker"))     # I-012: nur lesend, nie ins Log
                try:
                    with inspect_lock:
                        if cmd == "profiles":
                            reply = {"type": "profiles", "partitions": filebackup.profiles(busy, bitlocker=keys)}
                        else:
                            parts = [str(s.get("part") or "") for s in req.get("sources") or []] + \
                                [str(req.get("part") or "")]
                            if any(on_disk(p, b) for p in parts for b in busy):
                                raise imaging.ImagingError("Auf dieser Disk läuft gerade ein Auftrag")
                            reply = ({"type": "entries", "entries": filebackup.browse(
                                str(req.get("part")), str(req.get("path") or ""), bitlocker=keys)}
                                     if cmd == "browse" else filebackup.estimate(req.get("sources") or [],
                                                                                 bitlocker=keys))
                except (imaging.ImagingError, OSError) as e:
                    reply = {"type": "error", "message": filebackup.scrub(str(e), *keys.values())}
                wire.send_json(tls, reply)
            elif cmd == "inventory":
                if req.get("refresh") and disk_locks.busy():
                    wire.send_json(tls, {"type": "error", "message": "Während eines Auftrags nicht möglich"})
                else:
                    data = inventory_state.get(bool(req.get("refresh")))
                    wire.send_json(tls, {"type": "inventory", "data": data, "version": inventory_state.version})
            elif cmd == "notify":
                # Das Tool bereitet einen Auftrag vor (z. B. Image-Prüfung) – am Bildschirm zeigen
                title = str(req.get("title") or "Auftrag wird im Tool vorbereitet")[:120]
                job = str(req.get("job") or "")[:40]
                result = str(req.get("result") or "")[:200]
                try:
                    fraction = float(req["fraction"]) if req.get("fraction") is not None else None
                except (TypeError, ValueError):
                    fraction = None
                if result:
                    job_state.clear_notice()
                    log(result)
                else:
                    job_state.set_notice(job, fraction)
                job_state.notice(title, fraction, str(req.get("label") or "")[:40], result)
                wire.send_json(tls, {"type": "ok"})
            elif cmd == "countdown":
                # Automatisierung: am Gerät herunterzählen, Esc bricht ab
                job_state.set_notice("Automatisierung startet …", None)
                try:
                    result = deploy.countdown(tls, req, console, log)
                finally:
                    job_state.clear_notice()
                try:
                    wire.send_json(tls, {"type": "countdown", "result": result})
                except OSError:
                    pass
            elif cmd == "banner":
                lines = [str(x)[:200] for x in (req.get("lines") or [])][:10]
                deploy.banner(console, lines, bool(req.get("error")))
                log(" / ".join(lines))
                wire.send_json(tls, {"type": "ok"})
            elif cmd == "bootorder":
                # Netzwerkstart zuerst (Fernsteuerung) bzw. zurück – ändert nur die UEFI-Startreihenfolge
                action = req.get("action")
                try:
                    if action == "status":
                        reply = {"type": "bootorder", **wininstall.boot_status()}
                    elif action in ("netfirst", "normal"):
                        saved = [str(n)[:4] for n in req.get("saved") or []]
                        reply = {"type": "bootorder", **wininstall.set_netfirst(action == "netfirst", saved)}
                        log("Startreihenfolge: " + ("Netzwerk zuerst" if action == "netfirst" else "wie vorher")
                            + f" (Tool {addr[0]})", show=True)
                    else:
                        reply = {"type": "error", "message": f"Unbekannte Aktion: {action}"}
                except (imaging.ImagingError, OSError) as e:
                    reply = {"type": "error", "message": str(e)}
                wire.send_json(tls, reply)
            elif cmd == "bootnext":
                # Ä-045: Startziel nur für den nächsten Start (Windows bzw. wieder der Agent); startet nicht neu
                try:
                    reply = {"type": "bootnext", **wininstall.set_boot_next(str(req.get("target") or ""))}
                    if reply.get("set"):
                        log(f"Nächster Start: {reply.get('label')} (Boot{reply['set']}, Tool {addr[0]})", show=True)
                except (imaging.ImagingError, OSError) as e:
                    reply = {"type": "error", "message": str(e)}
                wire.send_json(tls, reply)
            elif cmd == "hwtest":
                run_hwtest(tls, addr, req)
            elif cmd == "bios":
                # BIOS-Einstellungen lesen (I-032) – nur lesen, ändert nichts
                try:
                    reply = {"type": "bios", "data": biosread.read()}
                except (biosread.BiosError, OSError) as e:
                    reply = {"type": "error", "message": str(e)}
                wire.send_json(tls, reply)
            elif cmd == "bios_set":
                # eine BIOS-Einstellung setzen; Passwort nur für diesen Aufruf, nie gespeichert oder protokolliert
                name, value = str(req.get("name") or "")[:200], str(req.get("value") or "")[:500]
                try:
                    reply = {"type": "bios_set", **biosread.write(name, value, str(req.get("password") or ""))}
                    log(f"BIOS: {name} = {value} (Tool {addr[0]}) – gilt nach dem Neustart", show=True)
                except (biosread.BiosError, OSError) as e:
                    reply = {"type": "error", "message": str(e)}
                wire.send_json(tls, reply)
            elif cmd == "power":
                action = req.get("action")
                if action not in ("poweroff", "reboot"):
                    wire.send_json(tls, {"type": "error", "message": f"Unbekannte Aktion: {action}"})
                elif disk_locks.busy():
                    wire.send_json(tls, {"type": "error", "message": "Agent ist beschäftigt – nicht herunterfahren"})
                else:
                    delay = max(0, min(60, int(req.get("delay") or 0)))
                    wire.send_json(tls, {"type": "ok"})
                    what = "heruntergefahren" if action == "poweroff" else "neu gestartet"
                    log(f"Maschine wird in {delay} s {what} (Tool {addr[0]})", show=True)
                    threading.Timer(delay, planned_power, args=(action,)).start()
            else:
                wire.send_json(tls, {"type": "error", "message": f"Unbekannter Befehl: {cmd}"})
    except ssl.SSLError:
        log(f"Verbindung von {addr[0]} abgelehnt (falscher Schlüssel – Stick von anderem Tool?)", show=True)
    except (OSError, wire.ProtocolError) as e:
        log(f"Verbindung zu {addr[0]} beendet: {e}")
    except Exception as e:     # Programmfehler: Grund ans Tool melden statt Verbindung kommentarlos schliessen
        import traceback
        log(f"Interner Fehler im Agent ({addr[0]}): {type(e).__name__}: {e}\n{traceback.format_exc()}")
        try:
            wire.send_json(tls, {"type": "error", "message": f"Interner Fehler im Agent: {type(e).__name__}: {e}"})
        except Exception:
            pass


def serve_control(key: bytes, port: int, host: str = "") -> None:
    ctx = wire.server_context(key)
    try:
        server = socket.create_server((host, port))
    except OSError as e:
        log(f"Steuerdienst kann TCP {port} nicht öffnen: {e}")
        return
    log(f"Steuerdienst bereit (TCP {port})")
    accept_loop(server, ctx)


def accept_loop(server: socket.socket, ctx: ssl.SSLContext, stop: threading.Event | None = None) -> None:
    """Verbindungen annehmen, je eine in eigenem Thread (Ä-048, R-agent 2): Fehler bei accept() beenden den
    Steuerdienst nicht, höchstens MAX_CONNECTIONS gleichzeitig – weitere werden sofort geschlossen."""
    slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
    full_logged = False

    def run(conn, addr) -> None:
        try:
            handle_connection(ctx, conn, addr)
        finally:
            try:
                conn.close()
            except OSError:
                pass
            slots.release()

    while not (stop and stop.is_set()):
        try:
            conn, addr = server.accept()
        except OSError as e:
            if stop and stop.is_set():
                return
            log(f"Steuerdienst: Verbindung nicht angenommen ({e})")
            time.sleep(ACCEPT_RETRY)
            continue
        if not slots.acquire(blocking=False):
            if not full_logged:
                log(f"Steuerdienst: mehr als {MAX_CONNECTIONS} Verbindungen gleichzeitig – weitere werden geschlossen")
                full_logged = True
            conn.close()
            continue
        full_logged = False
        try:
            threading.Thread(target=run, args=(conn, addr), daemon=True).start()
        except RuntimeError as e:          # kein Thread mehr möglich
            slots.release()
            conn.close()
            log(f"Steuerdienst: Verbindung von {addr[0]} geschlossen ({e})")


def broadcast_targets() -> list[str]:
    targets = {"255.255.255.255"}
    for iface in network.local_interfaces():
        targets.add(str(iface.network.broadcast_address))
    return sorted(targets)


def primary_ip(server: str | None = None) -> str:
    """Quell-IP der Route Richtung Server (bzw. ins LAN); es wird nichts gesendet."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect((server or "10.255.255.255", 9))
            ip = s.getsockname()[0]
        except OSError:
            ip = ""
    if ip and ip != "0.0.0.0":
        return ip
    ifaces = network.local_interfaces()
    return str(ifaces[0].ip) if ifaces else ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Okula Recovery Agent")
    ap.add_argument("--port", type=int, default=discovery.PORT)
    ap.add_argument("--interval", type=float, default=3.0, help="Sekunden zwischen Beacons")
    ap.add_argument("--server", help="IP des Tools, zusätzlich zum Broadcast (z. B. anderes Subnetz)")
    ap.add_argument("--no-broadcast", action="store_true", help="nur an --server senden")
    ap.add_argument("--key-file", default=KEY_FILE, help="Schlüssel für den Steuerdienst (hex)")
    ap.add_argument("--control-port", type=int, default=wire.PORT)
    ap.add_argument("--console", default="", help="Terminal für Statusmeldungen, z. B. /dev/tty1")
    args = ap.parse_args(argv)
    if args.server:
        ipaddress.IPv4Address(args.server)
    elif args.no_broadcast:
        ap.error("--no-broadcast braucht --server")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(args.interval)

    global console
    console = args.console
    key = load_key(args.key_file)
    if key:
        threading.Thread(target=serve_control, args=(key, args.control_port), daemon=True).start()
        threading.Thread(target=inventory_state.collect, daemon=True).start()  # Geräte-Erfassung
    else:
        log(f"Kein Schlüssel in {args.key_file} – nur Anmeldung, keine Images möglich", show=True)
    extra = lambda: {"control": args.control_port if key else 0,  # noqa: E731
                     "busy": disk_locks.busy(), "inv": inventory_state.version, **job_state.beacon()}

    server = None
    no_ip_since = time.monotonic()
    network_fixed = False
    waiting_shown = False
    log(f"Okula Recovery Agent {__version__} – Recovery-Tool wird im LAN gesucht …")
    while True:
        ip = primary_ip(args.server)
        if not ip:
            waited = time.monotonic() - no_ip_since
            if waited > LINK_LOCAL_AFTER and not network_fixed and os.geteuid() == 0:
                network_fixed = True
                ensure_network(args.server)
                continue
            log("Keine Netzwerkadresse, warte auf DHCP … (Netzwerkkabel eingesteckt?)", show=not waiting_shown)
            waiting_shown = True
            time.sleep(args.interval)
            continue
        no_ip_since = time.monotonic()
        beacon = json.dumps(discovery.build_beacon(ip, __version__, extra())).encode()
        targets = [] if args.no_broadcast else broadcast_targets()
        if args.server:
            targets.append(args.server)
        for target in targets:
            try:
                sock.sendto(beacon, (target, args.port))
            except OSError as e:
                print(f"Senden an {target} fehlgeschlagen: {e}", file=sys.stderr, flush=True)

        deadline = time.monotonic() + args.interval
        while (left := deadline - time.monotonic()) > 0:
            sock.settimeout(left)
            try:
                data, (sip, _p) = sock.recvfrom(discovery.MAX_PACKET)
            except (TimeoutError, OSError):
                break
            try:
                msg = json.loads(data)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(msg, dict) and msg.get("type") == discovery.ACK_TYPE:
                name = str(msg.get("name") or sip)
                if server != name:  # pro Server nur einmal melden (Ack kommt per Uni- und Broadcast)
                    server = name
                    log(f"Verbunden: {ip} ist im Tool sichtbar (Server {name} / {sip})", show=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(0)
