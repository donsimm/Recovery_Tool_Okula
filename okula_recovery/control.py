"""Test-Fernsteuerung: Das laufende Tool nimmt über einen Unix-Socket Befehle an (nur derselbe Benutzer).

Eine JSON-Zeile je Anfrage und Antwort. Angenommen wird in Hintergrund-Threads, ausgeführt im GTK-Hauptthread –
über dieselben Methoden wie die Oberfläche; Dialoge sind währenddessen durch Fehler bzw. Bestätigung ersetzt.
Schreibende Befehle nur für VMs und das Demo-Gerät (ausser config.json: remote_real_devices)."""

from __future__ import annotations

import json
import os
import socket
import struct
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from okula_recovery import __version__, automation, demostore, devices, remotejobs
from okula_recovery.projekt import user_home

ENV = "OKULA_STEUERUNG"
SOCKET_NAME = "steuerung.sock"
LOG_NAME = "protokoll.log"
MAIN_TIMEOUT = 30          # s: so lange wartet eine Anfrage auf den Hauptthread
LINE_MAX = 64 * 1024       # längste Anfrage (Bytes)
LOG_MAX = 2 * 1024 * 1024  # Protokoll grösser → nach protokoll.log.1, neu beginnen
HISTORY_N = 15
LOG_N = 40
TAG = " (Fernsteuerung)"


def state_dir(home: Path | None = None) -> Path:
    return (home or user_home()) / ".local" / "state" / "okula-recovery"


def socket_path(home: Path | None = None) -> Path:
    return state_dir(home) / SOCKET_NAME


def log_path(home: Path | None = None) -> Path:
    return state_dir(home) / LOG_NAME


def enabled(cfg, env=os.environ) -> bool:
    return env.get(ENV) == "1" or bool(getattr(cfg, "remote_control", False))


class ControlError(Exception):
    """Befehl abgelehnt oder fehlgeschlagen – Text geht als error an den Aufrufer."""


class ToolLog:
    """Tool-Protokoll: Statuszeilen der Oberfläche und Befehle der Fernsteuerung, mit Zeitstempel."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def write(self, text: str) -> None:
        line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n"
        with self.lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if self.path.exists() and self.path.stat().st_size > LOG_MAX:
                    self.path.replace(self.path.with_name(self.path.name + ".1"))
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line)
            except OSError:
                pass   # Protokoll ist Hilfsmittel – darf die Oberfläche nie stören

    def tail(self, n: int) -> list[str]:
        try:
            lines = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return []
        return lines[-n:] if n > 0 else []


def _idle_add(fn) -> None:
    from gi.repository import GLib
    GLib.idle_add(fn)


def _peer_uid(conn: socket.socket) -> int:
    creds = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return struct.unpack("3i", creds)[1]


def _int(req: dict, key: str, default: int) -> int:
    try:
        return max(0, int(req.get(key, default)))
    except (TypeError, ValueError):
        raise ControlError(f"„{key}“ muss eine Zahl sein") from None


def job_info(job, lines: int = 0, name: str = "") -> dict:
    data = {"id": job.id, "device_id": job.device_id, "device": name, "kind": job.kind, "label": job.label,
            "title": job.title, "state": job.state, "progress": round(job.shown_fraction * 100),
            "phase": job.phase, "detail": job.detail, "result": job.result, "error": job.error,
            "started": datetime.fromtimestamp(job.started).isoformat(timespec="seconds"),
            "duration": round(job.duration)}
    if lines:
        data["log"] = job.log[-lines:]
    return data


class Server:
    """Unix-Socket-Server; win ist das Hauptfenster (in Tests eine Attrappe ohne GTK).
    dialogs: Modul mit confirm, confirm_error, ask_text …, die während eines Befehls ersetzt werden."""

    def __init__(self, win, path: Path | None = None, log: ToolLog | None = None, dialogs=None,
                 schedule=None, timeout: float = MAIN_TIMEOUT):
        self.win = win
        self.path = Path(path or socket_path())
        self.log = log or ToolLog(log_path())
        self.dialogs = dialogs if dialogs is not None else sys.modules.get(type(win).__module__)
        self.schedule = schedule or _idle_add
        self.timeout = timeout
        self.sock: socket.socket | None = None
        # Befehl → Funktion(Anfrage) -> data; neue Befehle nur hier eintragen
        self.commands = {
            "status": self.cmd_status,
            "device": self.cmd_device,
            "jobs": self.cmd_jobs,
            "job": self.cmd_job,
            "automation": self.cmd_automation,
            "vm": self.cmd_vm,
            "log": self.cmd_log,
            "images": self.cmd_images,
            "isos": self.cmd_isos,
            "templates": lambda _req: remotejobs.template_rows(),
            "software": self.cmd_software,
            "ui": self.cmd_ui,
        }
        self.ui_remote = None

    # ---------- Socket ----------

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(self.path.parent, 0o700)
        if self.path.exists() or self.path.is_symlink():
            probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                probe.connect(str(self.path))
            except OSError:
                self.path.unlink()          # verwaist (Tool abgestürzt)
            else:
                raise ControlError(f"Fernsteuerung läuft bereits ({self.path})")
            finally:
                probe.close()
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.bind(str(self.path))
        os.chmod(self.path, 0o600)
        sock.listen(8)
        self.sock = sock
        threading.Thread(target=self._accept, args=(sock,), daemon=True, name="steuerung").start()
        self.log.write(f"Fernsteuerung bereit ({self.path})")

    def stop(self) -> None:
        sock, self.sock = self.sock, None
        if sock is None:
            return
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        sock.close()
        try:
            self.path.unlink()
        except OSError:
            pass

    def _accept(self, sock: socket.socket) -> None:
        while self.sock is sock:
            try:
                conn, _addr = sock.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True, name="steuerung-anfrage").start()

    def handle(self, conn: socket.socket) -> None:
        with conn:
            try:
                if _peer_uid(conn) != os.getuid():
                    self._send(conn, {"ok": False, "error": "Nur für denselben Benutzer"})
                    return
                raw = b""
                while b"\n" not in raw and len(raw) <= LINE_MAX:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    raw += chunk
                if len(raw) > LINE_MAX:
                    answer = {"ok": False, "error": "Anfrage zu lang"}
                else:
                    try:
                        req = json.loads(raw.split(b"\n", 1)[0] or b"null")
                    except ValueError:
                        req = None
                    answer = self.dispatch(req) if isinstance(req, dict) else \
                        {"ok": False, "error": "Erwartet: eine JSON-Zeile {\"cmd\": …}"}
                self._send(conn, answer)
            except OSError:
                pass

    @staticmethod
    def _send(conn: socket.socket, answer: dict) -> None:
        conn.sendall(json.dumps(answer, ensure_ascii=False).encode() + b"\n")

    def dispatch(self, req: dict) -> dict:
        cmd = req.get("cmd")
        func = self.commands.get(cmd) if isinstance(cmd, str) else None
        if func is None:
            return {"ok": False, "error": f"Unbekannter Befehl: {cmd!r} – bekannt: {', '.join(sorted(self.commands))}"}
        try:
            return {"ok": True, "data": func(req)}
        except ControlError as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:  # Fehler melden statt den Anfrage-Thread still sterben zu lassen
            self.log.write(f"Fernsteuerung: interner Fehler bei {cmd}: {e!r}")
            return {"ok": False, "error": f"Interner Fehler: {e}"}

    # ---------- Hauptthread, Dialoge ----------

    def main(self, fn):
        """fn() im GTK-Hauptthread ausführen und auf das Ergebnis warten."""
        done, box = threading.Event(), {}

        def run() -> bool:
            try:
                box["result"] = fn()
            except BaseException as e:
                box["error"] = e
            finally:
                done.set()
            return False

        self.schedule(run)
        if not done.wait(self.timeout):
            raise ControlError(f"Zeitüberschreitung: Hauptthread antwortet nicht innert {self.timeout:g} s "
                               "(offener Dialog?)")
        if "error" in box:
            raise box["error"]
        return box.get("result")

    @contextmanager
    def headless(self, confirmed: bool, text: str = ""):
        """Dialoge der Oberfläche ersetzen: Fehlermeldung → ControlError, Rückfrage → nur mit confirm,
        Texteingabe → text. Läuft nur im Hauptthread, darum ohne Sperre."""
        mod = self.dialogs

        def ask(title: str, body: str):
            if not confirmed:
                raise ControlError(f"Rückfrage „{title}“: {body}\nBestätigen mit \"confirm\": true (ctl: --confirm)")

        def confirm(_parent, title, body, *_a, **_k):
            ask(title, body)
            return True

        def confirm_error(_parent, body, *_a, **_k):
            raise ControlError(body)

        def ask_text(_parent, _title, _label, initial="", *_a, **_k):
            return text or initial

        def ask_blank_disk(_parent, name, *_a, **_k):
            ask("Disk leer", f"Auf „{name}“ ist noch kein System – trotzdem von der Disk starten?")
            return getattr(mod, "BLANK_ANYWAY", "anyway")

        fakes = {"confirm": confirm, "confirm_error": confirm_error, "ask_text": ask_text,
                 "ask_blank_disk": ask_blank_disk, "info": lambda *_a, **_k: None}
        saved = {k: getattr(mod, k) for k in fakes if mod is not None and hasattr(mod, k)}
        for k in saved:
            setattr(mod, k, fakes[k])
        try:
            yield
        finally:
            for k, v in saved.items():
                setattr(mod, k, v)

    def ui(self, req: dict, fn, text: str = ""):
        """Methode der Oberfläche im Hauptthread ohne Dialoge."""
        def run():
            with self.headless(req.get("confirm") is True, text):
                return fn()
        return self.main(run)

    # ---------- Geräte ----------

    def find(self, ref) -> devices.Device:
        """Gerät über ID oder Namen (Gross-/Kleinschreibung egal)."""
        if not isinstance(ref, str) or not ref.strip():
            raise ControlError("Gerät fehlt: \"device\": ID oder Name")
        all_devs = list(self.win.store.devices.values())
        dev = self.win.store.devices.get(ref) or next((d for d in all_devs if d.name.lower() == ref.lower()), None)
        if dev is None:
            hits = [d for d in all_devs if ref.lower() in d.name.lower()]
            if len(hits) == 1:
                return hits[0]
            names = ", ".join(sorted(d.name for d in (hits or all_devs))[:20])
            raise ControlError(f"Gerät „{ref}“ nicht gefunden – {'mehrdeutig' if hits else 'vorhanden'}: {names}")
        return dev

    def writable(self, dev: devices.Device) -> bool:
        return dev.is_vm or dev.folder == devices.VM_FOLDER or demostore.is_demo_device(dev) or \
            bool(getattr(self.win.cfg, "remote_real_devices", False))

    def check_writable(self, dev: devices.Device) -> None:
        if not self.writable(dev):
            raise ControlError(f"„{dev.name}“ ist ein echtes Gerät – Fernsteuerung dort nur lesend "
                               "(freigeben: \"remote_real_devices\": true in config.json)")

    def note(self, dev: devices.Device, text: str) -> None:
        """Schreibender Befehl: Verlauf des Geräts und Tool-Protokoll (im Hauptthread aufrufen)."""
        self.win.store.add_history(dev, "fernsteuerung", text + TAG)
        self.log.write(f"{dev.name}: {text}{TAG}")

    def _device_row(self, dev: devices.Device) -> dict:
        win = self.win
        agent = win.online_agent(dev)
        run = win.automation.run(dev.id)
        return {"id": dev.id, "name": dev.name, "folder": dev.folder, "vm": dev.is_vm,
                "demo": demostore.is_demo_device(dev), "writable": self.writable(dev),
                "connected": agent is not None, "ip": getattr(agent, "ip", "") if agent else "",
                "vm_state": win.vm_state_text(dev) if dev.is_vm else "",
                "automation": automation.settings(dev).enabled,
                "automation_phase": run.phase if run is not None else "",
                "automation_text": win.automation.text(dev),
                "job": win.jobs.summary(dev.id)}

    def _job_name(self, job) -> str:
        dev = self.win.store.devices.get(job.device_id)
        return dev.name if dev is not None else ""

    # ---------- Befehle ----------

    def cmd_status(self, _req: dict) -> dict:
        def read():
            win = self.win
            root = win._nas_root()
            return {"version": __version__,
                    "nas": {"connected": bool(root), "state": getattr(win, "nas_state", ""), "root": root or ""},
                    "automation_paused": bool(win.cfg.automation_paused),
                    "devices": [self._device_row(d) for d in sorted(win.store.devices.values(),
                                                                    key=lambda d: (d.folder, d.name.lower()))],
                    "jobs": [job_info(j, name=self._job_name(j)) for j in win.jobs.running()]}
        return self.main(read)

    def cmd_device(self, req: dict) -> dict:
        n = _int(req, "n", HISTORY_N)

        def read():
            dev = self.find(req.get("device"))
            inv = dev.inventory
            return {**self._device_row(dev),
                    "inventory": {"hardware": dev.hardware, "os": dev.os_name, "windows_edition": dev.windows_edition,
                                  "cpu": (inv.get("cpu") or {}).get("model", "") if isinstance(inv.get("cpu"), dict)
                                  else str(inv.get("cpu") or ""),
                                  "memory_gb": round(int(inv.get("memory") or 0) / 2**30, 1),
                                  "disks": [automation.disk_label(d) for d in inv.get("disks") or []
                                            if isinstance(d, dict)],
                                  "macs": list(dev.macs), "last_ip": dev.last_ip, "last_seen": dev.last_seen},
                    "automation_settings": automation.settings(dev).to_dict(),
                    "history": dev.history[-n:] if n else []}
        return self.main(read)

    def cmd_jobs(self, req: dict) -> list:
        n = _int(req, "n", 0)
        with self.win.jobs.lock:
            all_jobs = list(self.win.jobs.jobs)
        return self.main(lambda: [job_info(j, n, self._job_name(j)) for j in all_jobs])

    def cmd_job(self, req: dict) -> dict:
        action = req.get("action") or "show"
        if action == "start":
            return self._job_start(req)
        job_id = _int(req, "id", 0)
        with self.win.jobs.lock:
            job = next((j for j in self.win.jobs.jobs if j.id == job_id), None)
        if job is None:
            raise ControlError(f"Auftrag {job_id} nicht gefunden")
        if action == "show":
            return self.main(lambda: job_info(job, _int(req, "n", LOG_N), self._job_name(job)))
        if action == "cancel":
            def cancel():
                dev = self.win.store.devices.get(job.device_id)
                if dev is not None:
                    self.check_writable(dev)
                if not job.running:
                    raise ControlError(f"Auftrag {job.id} läuft nicht ({job.state})")
                job.cancel.set()                      # wie „Abbrechen“ im Gerätefenster
                self.win.jobs.log(job, "Abbruch angefordert …" + TAG)
                if dev is not None:
                    self.note(dev, f"Auftrag {job.id} ({job.label}) abgebrochen")
                return job_info(job)
            return self.main(cancel)
        raise ControlError(f"Unbekannte Aktion „{action}“ – erwartet: show, cancel")

    # ---------- Aufträge starten ----------

    def _context(self, req: dict, need_agent: bool = True) -> remotejobs.Context:
        """Im Hauptthread: Gerät, Agent und Ablage wie MainWindow._ready_agent/root_for – ohne Dialog."""
        win = self.win
        dev = self.find(req.get("device")) if need_agent or req.get("device") else None
        agent = None
        if need_agent:
            self.check_writable(dev)
            agent = win.online_agent(dev)
            if agent is None:
                raise ControlError(f"„{dev.name}“ ist nicht verbunden – Gerät mit dem Agent-Stick starten.")
            if not agent.control_port:
                raise ControlError("Der Agent-Stick dieses Geräts ist veraltet – Stick mit dem aktuellen Tool "
                                   "neu erstellen.")
        root = win.root_for(dev) if dev is not None else win._nas_root()
        if root is None:
            raise ControlError("NAS ist nicht verbunden – Menü → NAS-Verbindung …")
        return remotejobs.Context(dev, agent, win.key, root, list(getattr(win, "_isos", {}).values()),
                                  getattr(win, "virsh", None))

    def _job_start(self, req: dict) -> dict:
        kind, params = req.get("kind"), req.get("params") or {}
        if kind in remotejobs.OPEN_KINDS:
            raise ControlError(f"job start {kind} ist noch nicht umgesetzt – Auftrag in der Oberfläche starten")
        if kind not in remotejobs.PLANS:
            raise ControlError(f"Art fehlt oder unbekannt: {kind!r} – erwartet: {', '.join(remotejobs.PLANS)}")
        if not isinstance(params, dict):
            raise ControlError("\"params\" muss ein JSON-Objekt sein")
        ctx = self.main(lambda: self._context(req))
        try:
            plan = remotejobs.PLANS[kind](ctx, params)       # liest Agent und NAS: nicht im Hauptthread
        except remotejobs.ParamError as e:
            raise ControlError(str(e)) from None
        win, dev = self.win, ctx.dev

        def start():
            self.check_writable(dev)
            if kind == "restore":
                starter = win.restore_starter(dev, ctx.agent, ctx.root, remote=True)
            else:
                starter = win.install_starter(dev, ctx.agent, win._parent_for(dev), ctx.root, remote=True)
            try:
                job = starter(**plan)
            except ControlError:
                raise
            except Exception as e:       # z. B. Snapshot vorher, Disk belegt – als Antwort statt Dialog
                raise ControlError(f"Nicht gestartet: {e}") from None
            if job is None:              # VM-Disk vergrössern: Auftrag beginnt erst, wenn der Netzwerkstart gilt
                self.note(dev, "VM-Disk vergrössern und zurückspielen angefordert")
                return {"id": None, "device": dev.name, "kind": kind, "params": remotejobs.masked(params),
                        "hint": "Auftrag startet gleich – ID mit jobs bzw. status"}
            self.note(dev, f"Auftrag {job.id} gestartet: {job.title}")
            return {"id": job.id, "device": dev.name, "kind": kind, "title": job.title,
                    "params": remotejobs.masked(params)}
        return self.ui(req, start)

    def _lists(self, req: dict, fn):
        ctx = self.main(lambda: self._context(req, need_agent=False))
        try:
            return fn(ctx)                                     # liest das NAS: nicht im Hauptthread
        except remotejobs.ParamError as e:
            raise ControlError(str(e)) from None

    def cmd_images(self, req: dict) -> list:
        return self._lists(req, lambda ctx: remotejobs.image_rows(ctx, req.get("folder") or ""))

    def cmd_isos(self, req: dict) -> list:
        return self._lists(req, remotejobs.iso_rows)

    def cmd_software(self, req: dict) -> list:
        return self._lists(req, lambda ctx: remotejobs.software_rows(ctx.root))

    def cmd_automation(self, req: dict) -> dict:
        action = req.get("action")
        if action not in ("on", "off", "cancel"):
            raise ControlError("Aktion fehlt – erwartet: on, off, cancel")
        win = self.win

        def run():
            dev = self.find(req.get("device"))
            self.check_writable(dev)
            if action == "cancel":
                run_ = win.automation.run(dev.id)
                if run_ is None or not run_.active:
                    raise ControlError(f"Auf „{dev.name}“ läuft keine Automatisierung")
                win.automation.cancel(dev.id)          # wie „Abbrechen“ im Reiter Automatisierung
                self.note(dev, "Automatisierung abgebrochen")
            else:
                # wie das Häkchen „Auto“ (MainWindow._on_auto_toggled), Rückfragen über headless
                s = automation.settings(dev)
                s.enabled = action == "on"
                if s.enabled:
                    missing = win.automation.problems(dev, s)
                    if missing:
                        raise ControlError("Automatisierung noch nicht eingerichtet:\n· " + "\n· ".join(missing))
                    if not win.confirm_automation(dev, s, win):
                        raise ControlError("Einschalten nicht bestätigt")
                    s.done_at = ""
                win.save_automation(dev, s)
                self.note(dev, "Automatisierung " + ("eingeschaltet" if s.enabled else "ausgeschaltet"))
            return self._device_row(dev)
        return self.ui(req, run)

    VM_ACTIONS = {"start": ("Einschalten", lambda w, d: w.vm_start(d, "normal")),
                  "start-agent": ("Einschalten und Agent starten", lambda w, d: w.vm_start(d, "agent")),
                  "shutdown": ("Herunterfahren", lambda w, d: w.power(d, "poweroff")),
                  "poweroff": ("Ausschalten", lambda w, d: w.vm_poweroff(d))}

    def cmd_vm(self, req: dict):
        action = req.get("action")
        if action == "snapshot":
            return self._snapshot(req)
        if action not in self.VM_ACTIONS:
            raise ControlError(f"Aktion fehlt – erwartet: {', '.join(self.VM_ACTIONS)}, snapshot")
        label, call = self.VM_ACTIONS[action]

        def run():
            dev = self._vm(req)
            call(self.win, dev)
            self.note(dev, f"VM: {label}")
            return {"device": dev.name, "action": action,
                    "hint": "läuft im Hintergrund – Ergebnis mit status bzw. device"}
        return self.ui(req, run)

    def _vm(self, req: dict) -> devices.Device:
        dev = self.find(req.get("device"))
        if not dev.is_vm:
            raise ControlError(f"„{dev.name}“ ist keine VM des Tools")
        self.check_writable(dev)
        return dev

    def _snapshots(self, dev: devices.Device) -> list:
        """virsh direkt im Anfrage-Thread: hält den Hauptthread nicht auf."""
        try:
            return self.win.virsh.snapshots(dev.vm["name"])
        except Exception as e:
            raise ControlError(f"Snapshots nicht lesbar: {e}") from None

    def _snapshot(self, req: dict):
        sub, name = req.get("sub"), str(req.get("name") or "").strip()
        if sub not in ("list", "create", "revert"):
            raise ControlError("Snapshot-Aktion fehlt – erwartet: create <name>, revert <name>, list")
        dev = self.main(lambda: self._vm(req) if sub != "list" else self.find(req.get("device")))
        if not dev.is_vm:
            raise ControlError(f"„{dev.name}“ ist keine VM des Tools")
        if sub == "list":
            snaps = self._snapshots(dev)
            return [{"id": s.id, "title": s.title, "created": s.created, "auto": s.auto, "current": s.current}
                    for s in snaps]
        if not name:
            raise ControlError("Name des Snapshots fehlt: \"name\"")
        if sub == "create":
            def create():
                self.win.vm_snapshot_create(dev)
                self.note(dev, f"Snapshot „{name}“ angefordert")
                return {"device": dev.name, "snapshot": name}
            return self.ui(req, create, text=name)
        snaps = self._snapshots(dev)
        snap = next((s for s in snaps if s.title == name or str(s.id) == name), None)
        if snap is None:
            raise ControlError(f"Snapshot „{name}“ nicht gefunden – vorhanden: " + ", ".join(s.title for s in snaps))

        def revert():
            self.win.vm_snapshot_revert(dev, snap)
            self.note(dev, f"Zurück zu Snapshot „{snap.title}“ angefordert")
            return {"device": dev.name, "snapshot": snap.title}
        return self.ui(req, revert)

    def cmd_log(self, req: dict) -> list[str]:
        return self.log.tail(_int(req, "n", LOG_N))

    def cmd_ui(self, req: dict):
        """Fenster lesen und bedienen. Eigene Freigabe: ob ein Klick echte Geräte betrifft, ist nicht erkennbar,
        und die Fenster zeigen auch, was die übrigen Befehle bewusst weglassen."""
        if not getattr(self.win.cfg, "remote_ui", False):
            raise ControlError("Bedienen der Oberfläche ist gesperrt – freigeben: \"remote_ui\": true in "
                               "config.json und das Tool neu starten")
        if self.ui_remote is None:
            from okula_recovery import remote_ui     # braucht GTK – erst hier laden
            self.ui_remote = remote_ui.Remote(self)
        return self.ui_remote.dispatch(req)


# ---------- Client (für ctl und Tests) ----------

def request(req: dict, path: Path | None = None, timeout: float = MAIN_TIMEOUT + 10) -> dict:
    """Eine Anfrage senden. OSError, wenn das Tool nicht läuft bzw. die Fernsteuerung aus ist."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect(str(path or socket_path()))
        s.sendall(json.dumps(req, ensure_ascii=False).encode() + b"\n")
        raw = b""
        deadline = time.monotonic() + timeout
        while b"\n" not in raw and time.monotonic() < deadline:
            chunk = s.recv(65536)
            if not chunk:
                break
            raw += chunk
    return json.loads(raw.decode() or "null") or {"ok": False, "error": "Leere Antwort"}
