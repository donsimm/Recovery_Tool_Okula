"""Aufträge im Hintergrund: Disk-Images und Zurückspielen, mehrere parallel.

Pro Gerät und Disk höchstens ein Auftrag. Jeder Auftrag hat Fortschritt, Log und Abbrechen;
das Ergebnis landet im Verlauf des Geräts. Kein GTK hier – die Oberfläche hängt sich über
on_change ein (wird aus dem Auftrags-Thread aufgerufen).
"""

from __future__ import annotations

import itertools
import os
import threading
import time
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Callable

from okula_recovery import agentclient, devices, fmt

RUNNING, DONE, FAILED, CANCELLED = "läuft", "fertig", "fehlgeschlagen", "abgebrochen"


@dataclass
class Job:
    id: int
    device_id: str
    kind: str              # "image" | "restore"
    disk: str
    title: str
    state: str = RUNNING
    fraction: float = 0.0
    detail: str = ""
    log: list[str] = field(default_factory=list)
    started: float = field(default_factory=time.time)        # Uhrzeit (Anzeige, Sortierung)
    t0: float = field(default_factory=time.monotonic)        # für Laufzeit/Restzeit: springt nicht bei Uhr-Korrektur
    t_end: float | None = None
    result: str = ""
    cancel: threading.Event = field(default_factory=threading.Event)
    phase: str = ""                # Schritt bei mehrstufigen Aufträgen, z. B. „Image prüfen (1/2)“
    phase_fraction: float = 0.0    # Fortschritt innerhalb des Schritts
    phase_started: float = 0.0     # time.monotonic() beim Start des Schritts
    source: str = ""               # gelesenes Image/ISO/Backup auf dem NAS – währenddessen gesperrt
    uses: list[str] = field(default_factory=list)   # weitere gelesene Pfade, z. B. Programme der Software-Bibliothek
    rebased: tuple[float, float] | None = None  # (Zeit, Fortschritt) bei geänderter Bandbreite: Restzeit ab da
    remote: bool = False           # von der Test-Fernsteuerung gestartet: Fehler ohne Dialog melden
    error: str = ""                # Fehlertext, wenn fehlgeschlagen (Auftragsergebnis für die Fernsteuerung)

    @property
    def running(self) -> bool:
        return self.state == RUNNING

    @property
    def label(self) -> str:
        return self.phase or {"image": "Disk-Image", "install": "Windows-Installation", "linux": "Linux-Installation",
                              "backup": "Backup", "filerestore": "Dateien zurückspielen",
                              "download": "Backup herunterladen", "auto": "Automatisierung",
                              "deliver": "Ordner senden", "hwtest": "Hardware-Test",
                              "tweak": "Windows anpassen", "usb": "USB-Vorgang",
                              "software": "Software installieren"}.get(self.kind, "Zurückspielen")

    @property
    def shown_fraction(self) -> float:
        """Was der Balken zeigt: bei Schritten der Fortschritt des aktuellen Schritts (wie am Agent)."""
        return self.phase_fraction if self.phase else self.fraction

    @property
    def duration(self) -> float:
        """Laufzeit in Sekunden (monoton – NTP-Korrektur oder Zeitumstellung verfälschen sie nicht)."""
        return (self.t_end if self.t_end is not None else time.monotonic()) - self.t0

    @property
    def remaining(self) -> float | None:
        """Geschätzte Restzeit (des aktuellen Schritts) in Sekunden, None = noch unklar."""
        fraction = self.shown_fraction
        if not self.running or fraction < 0.02:
            return None
        start, base = (self.phase_started if self.phase else self.t0), 0.0
        if self.rebased is not None and self.rebased[0] >= start:
            start, base = self.rebased      # Grenze geändert: nur der Fortschritt seither zählt
        elapsed = time.monotonic() - start
        if elapsed < 10 or fraction <= base:
            return None
        return elapsed * (1 - fraction) / (fraction - base)


# Aufträge mit Datenstrom Tool ↔ Agent (Bandbreite gilt); „download“ liest nur vom NAS
# Anteile am Gesamtfortschritt
VERIFY_SHARE = 0.3        # Image prüfen vor dem Zurückspielen
SEND_SHARE = 0.8          # Dateien senden vor dem Teilen von install.wim
SPLIT_SHARE = 0.2         # Teilen von install.wim

NETWORK_KINDS = {"image", "restore", "install", "linux", "backup", "filerestore", "auto", "deliver",
                 "software"}
WRITE_KINDS = {"restore", "install", "linux"}    # löschen die Zieldisk – vor dem Start gegen „geschützt“ prüfen


def protected_reason(dev, agent, disk: str) -> str:
    """Ist die Zieldisk geschützt? Disks laut Beacon des Agents (aktuell, sda kann wechseln), sonst laut Inventar."""
    disks = [asdict(d) if is_dataclass(d) else d for d in getattr(agent, "disks", None) or []] \
        or (getattr(dev, "inventory", None) or {}).get("disks") or []
    return devices.protected_check(dev, disks, disk)


def _norm(path: str | Path) -> str:
    return os.path.normpath(os.path.abspath(str(path)))


def _inside(path: str, folder: str) -> bool:
    """path ist folder selbst oder liegt darin (beide normalisiert)."""
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def is_cancel_error(e: BaseException) -> bool:
    """Ist die Ausnahme selbst der Abbruch (AgentError(„Abgebrochen …“), Cancelled …)? Ein anderer Fehler
    bleibt ein Fehler, auch wenn danach noch Abbrechen gedrückt wurde."""
    return type(e).__name__ == "Cancelled" or str(e).lstrip().lower().startswith("abgebrochen")


def image_has_windows(src: dict) -> bool:
    """Enthält die Quelle eines Images (agentclient.image_source) eine NTFS-Partition (Windows erwartet)?"""
    parts = (src.get("source") or {}).get("partitions") or []
    return (any((p.get("fstype") or "").lower() == "ntfs" for p in parts)
            or any((st.get("variant") or "").lower() == "ntfs" for st in src.get("steps") or []))


def customize_problems(results: list[dict], windows: bool = False) -> list[str]:
    """Ergebnisse von agentclient.customize, die kein Erfolg sind – „error“, „not_generalized“ und, wenn ein
    Windows-Image zurückgespielt wurde, kein Windows in der Ergebnisliste. Leer = alles angepasst."""
    out = []
    for r in results:
        part, action = r.get("part", "?"), r.get("action")
        if action == "error":
            out.append(f"{part}: Anpassen fehlgeschlagen ({r.get('detail') or 'unbekannter Fehler'})")
        elif action == "not_generalized":
            out.append(f"{part}: Windows ist nicht mit Sysprep vorbereitet – Name und Key NICHT gesetzt")
    if windows and not out and not any(r.get("system") == "windows" for r in results):
        out.append("Kein Windows auf der Zieldisk gefunden – Name und Key NICHT gesetzt")
    return out


def busy_message(what: str, job: Job, device: str = "", action: str = "löschen/verschieben") -> str:
    """Meldung, wenn Löschen/Verschieben gesperrt ist; device: Name des Geräts des Auftrags."""
    where = f" auf „{device}“" if device else ""
    return f"{what} wird gerade von „{job.title}“{where} verwendet – erst nach Ende {action}."


def busy_check(jm: "JobManager", device_name: Callable[[str], str] = lambda _id: "",
               action: str = "löschen oder ändern") -> Callable[[str | Path, str], str]:
    """Prüfung für die Software-Bibliothek (software.Busy): Meldung „… wird gerade von „<Auftrag>“ auf
    „<Gerät>“ verwendet …“, wenn ein laufender Auftrag den Pfad liest, sonst „“."""
    def check(path: str | Path, what: str) -> str:
        job = jm.in_use(path)
        return busy_message(what, job, device_name(job.device_id), action) if job is not None else ""
    return check


def eta_text(seconds: float | None) -> str:
    if seconds is None:
        return ""
    if seconds < 60:
        return "noch < 1 min"
    if seconds < 3600:
        return f"noch {seconds / 60:.0f} min"
    return f"noch {int(seconds // 3600)} h {int(seconds % 3600 // 60):02d} min"


class JobManager:
    def __init__(self, on_change: Callable[[Job], None] = lambda job: None):
        self.on_change = on_change
        self.start_note: Callable[[], str] | None = None   # z. B. „Bandbreite begrenzt auf …“
        self.guard: Callable[[str, str], str] | None = None  # (Gerät, Zieldisk) → Grund, warum nicht schreiben
        self.jobs: list[Job] = []
        self.lock = threading.Lock()
        self._ids = itertools.count(1)

    def for_device(self, device_id: str) -> list[Job]:
        with self.lock:
            return [j for j in self.jobs if j.device_id == device_id]

    def running(self) -> list[Job]:
        with self.lock:
            return [j for j in self.jobs if j.running]

    def last_failed(self, device_id: str) -> Job | None:
        """Letzter Auftrag des Geräts, falls er fehlgeschlagen ist und seither keiner läuft (roter Balken)."""
        with self.lock:
            mine = [j for j in self.jobs if j.device_id == device_id]
        if not mine or any(j.running for j in mine):
            return None
        last = max(mine, key=lambda j: j.started)
        return last if last.state == FAILED else None

    def summary(self, device_id: str) -> str:
        """Kurzstatus für die Geräteliste, z. B. „Disk-Image 45 % · noch 6 min“."""
        return self.status(device_id)[0]

    def status(self, device_id: str) -> tuple[str, float | None]:
        """(Text, Fortschritt 0..1) der laufenden Aufträge eines Geräts."""
        what, fraction, eta = self.parts(device_id)
        if fraction is None:
            return "", None
        return " · ".join(p for p in (f"{what} {fraction * 100:.0f} %", eta) if p), fraction

    def parts(self, device_id: str) -> tuple[str, float | None, str]:
        """(was läuft, Fortschritt, Restzeit); mehrere Aufträge: Mittelwert und längste Restzeit."""
        active = [j for j in self.running() if j.device_id == device_id]
        if not active:
            return "", None, ""
        rests = [j.remaining for j in active]
        if len(active) == 1:
            return active[0].label, active[0].shown_fraction, eta_text(rests[0])
        return (f"{len(active)} Aufträge", sum(j.fraction for j in active) / len(active),
                eta_text(None if None in rests else max(rests)))

    def busy_paths(self) -> list[tuple[str, Job]]:
        """(gelesener Pfad, Auftrag) aller laufenden Aufträge, die eine Datei/einen Ordner vom NAS lesen."""
        with self.lock:
            return [(_norm(p), j) for j in self.jobs if j.running for p in ([j.source] if j.source else []) + j.uses]

    def use(self, job: Job, *paths: str | Path) -> None:
        """Der Auftrag liest zusätzlich diese Pfade (Programme der Software-Bibliothek) – gesperrt bis zum
        Ende des Auftrags wie job.source."""
        with self.lock:
            job.uses.extend(str(p) for p in paths if p and str(p) not in job.uses)

    def in_use(self, *paths: str | Path) -> Job | None:
        """Laufender Auftrag, der einen der Pfade liest – auch eine Datei *in* einem der Ordner bzw. der
        Ordner, in dem einer der Pfade liegt (Image-Ordner). None = frei zum Löschen/Verschieben."""
        wanted = [_norm(p) for p in paths if p]
        for source, job in self.busy_paths():
            if any(_inside(source, p) or _inside(p, source) for p in wanted):
                return job
        return None

    def start(self, device_id: str, kind: str, disk: str, title: str,
              work: Callable[["Job", "JobManager"], str], source: str | Path = "", remote: bool = False) -> Job:
        """source: gelesenes Image/ISO/Backup auf dem NAS – Löschen/Verschieben gesperrt, solange es läuft."""
        refused = self.guard(device_id, disk) if kind in WRITE_KINDS and self.guard else ""
        if refused:
            raise agentclient.AgentError(refused)
        with self.lock:
            if any(j.running and j.device_id == device_id and j.disk == disk for j in self.jobs):
                raise agentclient.AgentError(f"Auf {disk} läuft bereits ein Auftrag")
            job = Job(next(self._ids), device_id, kind, disk, title, source=str(source) if source else "",
                      remote=remote)
            self.jobs.append(job)
        self.log(job, f"{title} gestartet")
        if kind in NETWORK_KINDS and self.start_note:
            note = self.start_note()
            if note:
                self.log(job, note)

        def run() -> None:
            try:
                job.result = work(job, self) or ""
                job.state, job.fraction = DONE, 1.0
                self.log(job, f"Fertig{': ' + job.result if job.result else ''}")
            except Exception as e:  # jeder Fehler gehört ins Log des Auftrags
                # nur der Abbruch selbst zählt als abgebrochen – ein Fehler davor behält seine Ursache
                cancelled = job.cancel.is_set() and is_cancel_error(e)
                job.state = CANCELLED if cancelled else FAILED
                job.error = str(e)
                self.log(job, f"{'Abgebrochen' if cancelled else 'Fehler'}: {e}")
            finally:
                job.t_end = time.monotonic()
                self.on_change(job)

        threading.Thread(target=run, daemon=True, name=f"job-{job.id}").start()
        return job

    def rebase(self) -> None:
        """Bandbreite geändert (Einstellung oder Zeitfenster): Restzeiten ab jetzt neu schätzen."""
        now = time.monotonic()
        for job in self.running():
            job.rebased = (now, job.shown_fraction)

    def log(self, job: Job, line: str) -> None:
        job.log.append(time.strftime("%H:%M:%S ") + line)
        self.on_change(job)

    def progress(self, job: Job, fraction: float, detail: str, phase: str = "",
                 phase_fraction: float = 0.0) -> None:
        """fraction = Gesamtfortschritt; phase/phase_fraction = aktueller Schritt (Anzeige und Restzeit)."""
        if phase != job.phase:
            job.phase, job.phase_started = phase, time.monotonic()
        job.fraction, job.detail = max(0.0, min(1.0, fraction)), detail
        job.phase_fraction = max(0.0, min(1.0, phase_fraction))
        self.on_change(job)


# ---------- Arbeitsfunktionen (laufen im Auftrags-Thread) ----------

def hwtest_work(ip: str, key: bytes, port: int, level: str, disks: list[str],
                after: Callable[[Job, dict | None, Exception | None], None]):
    """Hardware-Test: Fortschritt je Bereich, Ergebnis je Bereich ins Log; after(job, bericht, fehler)."""
    from okula_recovery import hwreport

    def work(job: Job, jm: JobManager) -> str:
        state = {"index": 0, "count": 1, "title": ""}

        def progress(ev: dict) -> None:
            if ev.get("event") == "step_start":
                state.update(index=ev.get("index", 0), count=max(1, ev.get("count", 1)), title=ev.get("title", ""))
                jm.log(job, f"{state['title']} …")
                jm.progress(job, state["index"] / state["count"], "", state["title"], 0.0)
            elif ev.get("event") == "progress":
                f = float(ev.get("fraction") or 0)
                jm.progress(job, (state["index"] + f) / state["count"], ev.get("detail", ""), state["title"], f)
            elif ev.get("event") == "step":
                r = ev.get("result") or {}
                jm.log(job, f"  {hwreport.SYMBOL.get(r.get('status'), '?')} {r.get('title')}: {r.get('summary')}")

        try:
            report = agentclient.hwtest(ip, key, level, disks, progress, job.cancel, port)
        except Exception as e:
            after(job, None, e)
            raise
        after(job, report, None)
        return hwreport.headline(report)

    return work


def image_work(ip: str, key: bytes, port: int, disk: dict, nas_root: str, machine: str, source: dict,
               after: Callable[[Job, str | None, Exception | None], None]):
    """Disk-Image erstellen; after(job, pfad, fehler) trägt das Ergebnis ein (Verlauf, Herunterfahren)."""
    sizes = {p["name"]: p["size"] for p in disk["partitions"] if p.get("fstype") != "swap"}
    total = sum(sizes.values()) or 1

    def work(job: Job, jm: JobManager) -> str:
        done_parts: set[str] = set()
        state = {"part": ""}

        def progress(ev: dict) -> None:
            phase = ev.get("phase")
            if phase == "note":
                jm.log(job, ev.get("message", ""))
            elif phase == "file":
                if state["part"] and state["part"] != ev.get("part"):
                    done_parts.add(state["part"])
                state["part"] = ev.get("part", "")
                jm.log(job, f"{ev.get('file')} wird übertragen")
            elif phase == "data":
                part, pct = ev.get("part") or state["part"], ev.get("pct")
                done = sum(sizes.get(p, 0) for p in done_parts)
                if part in sizes and pct is not None:
                    done += sizes[part] * pct / 100
                jm.progress(job, done / total, f"{part or 'Partitionstabelle'} · "
                            f"{fmt.size(ev.get('total_bytes', 0))} · {ev.get('speed', 0) / 1e6:.0f} MB/s")

        try:
            path = agentclient.create_image(ip, key, disk["path"], nas_root, machine, progress, job.cancel,
                                            port, source)
        except Exception as e:
            after(job, None, e)
            raise
        after(job, str(path), None)
        return str(path)

    return work


SOFTWARE_LATER = ("Wird beim ersten Windows-Start als SYSTEM still installiert (bei einem Master-Image nach der "
                  "Ersteinrichtung). Protokoll am Gerät: C:\\Windows\\Temp\\okula-software.log")


def software_plan(nas_root: str, names: list[str], log: Callable[[str], None],
                  use: Callable[..., None] | None = None):
    """Gewählte Programme → software.Plan; Zeilen fürs Log. Nichts installierbar → Fehler.
    use: erhält die Ordner der übertragenen Programme (JobManager.use – gesperrt bis zum Auftragsende)."""
    from okula_recovery import software
    plan = software.plan(nas_root, names)
    if use is not None:
        use(*(e.path for e in plan.entries))
    log(f"Software ({len(plan.entries)} Programm(e), {fmt.size(plan.bytes)}):")
    for line in plan.lines():
        log("  · " + line)
    if not plan.entries:
        raise agentclient.AgentError("Keine der gewählten Programme ist installierbar – Extras → "
                                     "Software-Bibliothek …")
    return plan


SOFTWARE_NEXT = ("Wird beim nächsten Windows-Start als SYSTEM still installiert (vor der Anmeldung, lange "
                 "Installationen laufen danach weiter). Protokoll am Gerät: C:\\Windows\\Temp\\okula-software.log")


OFFLINE_LATE = ("das Startskript setzt es beim Start; Startmenü, Wetter bzw. Sperrbildschirm greifen evtl. erst nach "
                "einem weiteren Neustart (Windows wartet bei der Anmeldung nicht auf das Startskript)")
# Editionen, für die Microsoft Learn die Richtlinien gegen Werbe-Platzhalter aufführt
# (Policy CSP Experience/AllowWindowsConsumerFeatures, DisableCloudOptimizedContent)
ADS_EDITIONS = ("Enterprise", "Education")
ADS_HINT = ("Werbe-Platzhalter im Startmenü (z. B. WhatsApp, LinkedIn, Adobe Express) kann Microsoft trotzdem dazu "
            "anheften – abschalten lässt sich das laut Microsoft nur bei Enterprise/Education; sonst von Hand lösen")


def _home(edition: str) -> bool:
    return edition.startswith("Core")                       # Home: Core, CoreN, CoreSingleLanguage …


def _ads_allowed(edition: str) -> bool:
    return not any(e in edition for e in ADS_EDITIONS)


def offline_lines(requested: dict | None, result: dict) -> list[str]:
    """Logzeilen zum Teil, den der Agent vor dem Windows-Start offline schreibt (Antwort des Agents)."""
    if not requested:
        return []
    if result.get("offline_error"):
        return [f"Hinweis: Einstellungen vor dem Windows-Start nicht gesetzt ({result['offline_error']}) – "
                + OFFLINE_LATE]
    off = result.get("offline")
    if not isinstance(off, dict):
        return ["Hinweis: Agent zu alt für die Einstellungen vor dem Windows-Start (Agent-Stick bzw. Netzwerkstart "
                "neu erstellen) – " + OFFLINE_LATE]
    edition = str(off.get("edition") or "")
    name = f"Windows {edition}" if edition else "dieser Edition"
    lines = []
    if (requested.get("lock_screen_off") and not off.get("lock_screen_off")) or \
            (requested.get("consumer_off") and not off.get("consumer_off")):
        # älterer Agent: kennt diese Werte nicht (setzt nur Startmenü/Widgets)
        lines.append("Hinweis: Agent zu alt für Sperrbildschirm bzw. Werbe-Richtlinie vor dem Windows-Start "
                     "(Agent-Stick bzw. Netzwerkstart neu erstellen) – " + OFFLINE_LATE)
    if off.get("start") == "set":
        lines.append(f"Vor dem Windows-Start gesetzt: Startmenü-Richtlinie (feste Kacheln), Startmenü von "
                     f"{off.get('profiles', 0)} Profil(en) zurückgesetzt (start2.bin gesichert als "
                     f"start2.bin.okula-{off.get('stamp', '…')}) – gilt ab der ersten Anmeldung, sofern Windows die "
                     "Richtlinie annimmt")
        if off.get("hints"):
            lines.append("Hinweis: " + "; ".join(map(str, off["hints"])) + " – das Startskript versucht es nochmals")
        from okula_recovery import wintweaks
        if not wintweaks.start_pins_ppkg():                    # gesetzt heisst nicht, dass es wirkt
            lines.append("Hinweis Startmenü: " + wintweaks.START_GPO_HINT)
    elif off.get("start") == "old":
        lines.append(f"Startmenü: Windows-Build {off.get('build')} vor 24H2 – setzt nur das Startskript "
                     "(Geräteverwaltung)")
    if off.get("widgets"):
        lines.append("Vor dem Windows-Start gesetzt: Richtlinie „Widgets zulassen“ aus (kein Wetter in der "
                     "Taskleiste)")
    if off.get("lock_screen_off"):
        if _home(edition):
            lines.append(f"Vor dem Windows-Start gesetzt: Richtlinie „Sperrbildschirm nicht anzeigen“ – Hinweis: "
                         f"{name} laut Microsoft nicht unterstützt, wirkt evtl. nicht")
        else:
            lines.append("Vor dem Windows-Start gesetzt: Richtlinie „Sperrbildschirm nicht anzeigen“ – kein "
                         "Sperrbildschirm ab dem ersten Start")
    ads_hint = bool(requested.get("start_pins")) and _ads_allowed(edition)
    if off.get("consumer_off"):
        if _ads_allowed(edition):
            lines.append(f"Vor dem Windows-Start gesetzt: Richtlinie „Microsoft-Benutzererfahrungen deaktivieren“ – "
                         f"wirkt bei {name} nicht (nur Enterprise/Education). {ADS_HINT}")
            ads_hint = False
        else:
            lines.append("Vor dem Windows-Start gesetzt: Richtlinie „Microsoft-Benutzererfahrungen deaktivieren“ – "
                         "keine Werbe-Apps und Werbe-Platzhalter ab der ersten Anmeldung")
    if ads_hint:
        lines.append((f"Hinweis ({name}): " if edition else "Hinweis: ") + ADS_HINT)
    return lines


def send_software(ip: str, key: bytes, port: int, disk: str, nas_root: str, names: list[str], device: str,
                  log: Callable[[str], None], progress: Callable[[float], None], cancel: threading.Event,
                  later: str = SOFTWARE_LATER, use: Callable[..., None] | None = None):
    """Software installieren nach dem Zurückspielen, in der Automatisierung bzw. an einem Gerät mit
    Windows: Installer und Skript ans Gerät; gibt (Plan, Antwort des Agents) zurück. use: siehe software_plan."""
    from okula_recovery import software
    plan = software_plan(nas_root, names, log, use)
    script = software.build_script(plan.entries, device)
    result = agentclient.software(ip, key, disk, plan.names, plan.files, plan.bytes, script,
                                  lambda ev: progress(ev.get("fraction", 0)) if ev.get("phase") == "data" else None,
                                  cancel, port)
    log(f"  Software auf {result.get('part', disk)} abgelegt ({result.get('files', 0)} Dateien)"
        + (" – noch nicht installierte Auswahl von vorher ersetzt" if result.get("replaced") else ""))
    log("  " + later)
    return plan, result


def software_history(what: str) -> str:
    """Verlauf: „Software installieren (VLC media player 3.0.24, …) – wird beim nächsten Start installiert“."""
    return f"{what} – wird beim nächsten Start installiert"


def software_work(ip: str, key: bytes, port: int, disk: str, nas_root: str, names: list[str], device: str,
                  after: Callable[[Job, str | None, Exception | None], None]):
    """Software installieren an einem Gerät mit Windows: wie nach dem Zurückspielen (send_software), aber
    auf ein schon eingerichtetes Windows; after(job, Kurzform der Programme, fehler) trägt den Verlauf ein."""
    from okula_recovery import software

    def work(job: Job, jm: JobManager) -> str:
        jm.use(job, *software.entry_paths(nas_root, names))        # ab Start gesperrt
        try:
            jm.progress(job, 0.0, "Software wird übertragen")
            plan, result = send_software(ip, key, port, disk, nas_root, list(names), device,
                                         lambda line: jm.log(job, line),
                                         lambda f: jm.progress(job, f, "Software wird übertragen"), job.cancel,
                                         SOFTWARE_NEXT, lambda *p: jm.use(job, *p))
            if result.get("shared"):
                jm.log(job, "  Ein weiteres Okula-Startskript (Windows anpassen) steht noch aus – beide laufen beim "
                            "nächsten Start, das letzte stellt die Gruppenrichtlinie wieder her")
            if result.get("state") == "generalized":
                jm.log(job, "  Windows ist generalisiert (Sysprep): installiert wird nach der Ersteinrichtung")
        except Exception as e:
            after(job, None, e)
            raise
        text = software.summary(plan.entries)
        after(job, text, None)
        return "wird beim nächsten Windows-Start installiert"

    return work


def _has_windows(image: str | Path, source_disk: str | None) -> bool:
    """Windows im Image erwartet? Lässt sich die Quelle nicht lesen, gilt: nein (keine Zusatzwarnung)."""
    try:
        return image_has_windows(agentclient.image_source(image, source_disk))
    except Exception:  # nur für die Warnung – das Zurückspielen ist schon gelungen
        return False


def restore_work(ip: str, key: bytes, port: int, image: str, target: str, source_disk: str | None, verify: bool,
                 after: Callable[[Job, str | None, Exception | None], None], customize: dict | None = None,
                 adapt: dict | None = None, software: dict | None = None, tweak: dict | None = None):
    """customize: {"unattend", "hostname", "copy_profile"} – danach Master-Image anpassen (Name, Key,
    Einstellungen des Administrators, Taskleiste).
    adapt: {"target_size", "nas_root"} – Image zuerst für die kleinere Zieldisk anpassen (neues Image).
    software: {"nas_root", "names", "device"} – danach Software installieren (beim ersten Start).
    tweak: {"template", "keys", "device"} – danach Windows anpassen (Startskript nach der Software,
    Offline-Teil wie „Windows anpassen“)."""
    def work(job: Job, jm: JobManager) -> str:
        def progress(ev: dict) -> None:
            phase = ev.get("phase")
            if phase == "note":
                jm.log(job, ev.get("message", ""))
            elif phase == "verify":
                f = ev.get("fraction", 0)
                if ev.get("file") and ev["file"] != state["file"]:
                    state["file"] = ev["file"]
                    jm.log(job, f"{ev['file']} wird geprüft")
                jm.progress(job, f * VERIFY_SHARE, ev.get("file", ""), "Image prüfen (1/2)", f)
            elif phase == "table":
                jm.log(job, ("Image geprüft. Schritt 2/2: " if verify else "") + "Partitionstabelle und Bootcode werden geschrieben")
                jm.progress(job, VERIFY_SHARE if verify else 0.0, "Partitionstabelle", "Zurückspielen (2/2)" if verify else "", 0)
            elif phase == "file":
                jm.log(job, f"{ev.get('part')} wird geschrieben ({ev.get('file')})")
            elif phase == "data":
                # Gesamt: Prüfung = erste 30 %, Schreiben = Rest; angezeigt wird der Schritt
                base = VERIFY_SHARE if verify else 0.0
                f = ev.get("fraction", 0)
                jm.progress(job, base + (1 - base) * f, f"{ev.get('part')} · {ev.get('speed', 0) / 1e6:.0f} MB/s",
                            "Zurückspielen (2/2)" if verify else "", f)

        state = {"file": ""}
        if verify:
            jm.log(job, "Schritt 1/2: Image auf dem NAS prüfen (Prüfsummen) – danach wird zurückgespielt")

        current = {"path": image, "disk": source_disk}
        problems: list[str] = []
        if software and software.get("names"):          # Programme ab Start gesperrt
            from okula_recovery import software as softlib
            jm.use(job, *softlib.entry_paths(software["nas_root"], software["names"]))
        try:
            if adapt:
                from okula_recovery import shrink
                jm.log(job, "Zieldisk ist kleiner als das Image – Image wird angepasst (neues Image, Original bleibt)")
                for line in shrink.plan(image, adapt["target_size"], source_disk).lines():
                    jm.log(job, "  · " + line)
                derived = shrink.ensure(image, adapt["target_size"], adapt.get("nas_root"), source_disk,
                                        lambda ev: jm.progress(job, 0.0, ev.get("detail", ""), "Image anpassen",
                                                               ev.get("fraction", 0)), job.cancel)
                jm.log(job, f"Angepasstes Image: {derived}")
                current.update(path=str(derived), disk=None)
            agentclient.restore_image(ip, key, current["path"], target, progress, job.cancel, port, verify,
                                      current["disk"])
            if customize:
                from okula_recovery import winunattend
                copy_profile = bool(customize.get("copy_profile"))
                jm.log(job, "Anpassen: Gerätename und Windows-Schlüssel"
                       + (", Einstellungen des Administrators" if copy_profile else "") + " (Master-Image)")
                results = agentclient.customize(ip, key, target, customize["unattend"], customize["hostname"], port,
                                                copy_profile=copy_profile)
                for r in results:
                    action = r.get("action", "")
                    jm.log(job, f"  {r.get('part', '?')}: " + {
                        "unattend": "Windows (Master) – Name/Key gesetzt, richtet sich beim ersten Start ein",
                        "hostname": f"Linux – Hostname {customize['hostname']}",
                        "not_generalized": "Windows ist nicht mit Sysprep vorbereitet – Name und Key NICHT gesetzt",
                        "none": "nichts zu tun"}.get(action, r.get("detail") or action or "unbekanntes Ergebnis"))
                    if copy_profile and action == "unattend":
                        jm.log(job, f"  {r.get('part', '?')}: {winunattend.taskbar_log(r)}")
                # Fehler beim Anpassen nicht als „angepasst“ melden – Warnung im Ergebnis
                problems = customize_problems(results, _has_windows(current["path"], current["disk"]))
                for p in problems:
                    jm.log(job, f"  Warnung: {p}")
            if software and software.get("names"):
                try:
                    send_software(ip, key, port, target, software["nas_root"], list(software["names"]),
                                  software.get("device", ""), lambda line: jm.log(job, line),
                                  lambda f: jm.progress(job, 1.0, "Software wird übertragen", "Software", f),
                                  job.cancel, use=lambda *p: jm.use(job, *p))
                except Exception as e:
                    raise agentclient.AgentError(f"Zurückgespielt, aber Software nicht übertragen: {e}") from None
            if tweak:                       # nach der Software (scripts.ini: Software zuerst)
                jm.progress(job, 1.0, "Windows anpassen wird übertragen", "Windows anpassen", 0.5)
                send_tweak_choice(ip, key, port, target, tweak, lambda line: jm.log(job, line))
        except Exception as e:
            after(job, None, e)
            raise
        after(job, image, None)
        if problems:
            adapted = f", Warnung beim Anpassen: {'; '.join(problems)}"
        else:
            adapted = " und angepasst" if customize else ""
        return f"{target} zurückgespielt" + adapted \
            + (", Software wird beim ersten Start installiert" if software and software.get("names") else "") \
            + (", Windows anpassen beim ersten Start" if tweak else "")

    return work


class _StepProgress:
    """Fortschritt eines eingebetteten Auftrags als ein Schritt des äusseren („Zurückspielen (4/4) · …“)."""

    def __init__(self, jm: "JobManager", step: str):
        self.jm, self.step = jm, step

    def log(self, job: Job, line: str) -> None:
        self.jm.log(job, line)

    def use(self, job: Job, *paths: str | Path) -> None:
        self.jm.use(job, *paths)

    def progress(self, job: Job, fraction: float, detail: str, phase: str = "", phase_fraction: float = 0.0) -> None:
        self.jm.progress(job, fraction, detail, self.step + (f" · {phase}" if phase else ""), phase_fraction)


def grow_restore_work(virsh, name: str, grow_gb: int, target: str,
                      find_agent: Callable[[], "object | None"],
                      get_disks: Callable[[object], list[dict]],
                      restore: Callable[[object], Callable[[Job, "JobManager"], str]],
                      snapshot: Callable[[], None] | None = None,
                      grown: Callable[[int, int], None] = lambda old, new: None,
                      failed: Callable[[str, bool], None] = lambda message, cancelled: None,
                      agent_timeout: float = 300, clock: Callable[[], float] = time.monotonic,
                      sleep: Callable[[float], None] = time.sleep):
    """„VM-Disk vergrössern und zurückspielen“ in einem Auftrag:
    1. VM herunterfahren (sauber, nach vm.SHUTDOWN_TIMEOUT hart) – 2. Disk auf grow_gb vergrössern (grow_disk) –
    3. einschalten mit Agent (Netzwerkstart), auf einen *neuen* Agent warten (last_seen nach dem Einschalten),
       prüfen, dass die Zieldisk jetzt gross genug ist – „Vorher Snapshot“ erst jetzt (sonst sperrt er das
       Vergrössern) – 4. restore(agent) = restore_work mit dem neuen Agent.
    Fehler in 1–3 → failed(Grund, abgebrochen), nichts zurückgespielt; eine vergrösserte Disk bleibt so."""
    from okula_recovery import vm

    steps = vm.GROW_STEPS

    def work(job: Job, jm: JobManager) -> str:
        restoring = False
        sizes = (0, 0)

        def check_cancel() -> None:
            if job.cancel.is_set():
                raise agentclient.AgentError("abgebrochen")

        try:
            jm.log(job, f"Schritt 1/4: VM wird heruntergefahren (sauber, nach {vm.SHUTDOWN_TIMEOUT} s hart)")
            jm.progress(job, 0.0, "VM wird heruntergefahren", steps[0], 0.0)
            how = virsh.power_down(name, cancelled=job.cancel.is_set)
            jm.log(job, {"off": "VM war bereits ausgeschaltet", "clean": "VM ist heruntergefahren",
                         "hard": "VM hat nicht reagiert – hart ausgeschaltet"}.get(how, how))
            check_cancel()

            jm.log(job, f"Schritt 2/4: Disk wird auf {grow_gb} GB vergrössert")
            jm.progress(job, 0.0, f"Disk → {grow_gb} GB", steps[1], 0.0)
            sizes = virsh.grow_disk(name, grow_gb)
            if sizes[1] > sizes[0]:
                jm.log(job, vm.grow_history(*sizes) + " (Daten unverändert)")
                grown(*sizes)
            else:
                jm.log(job, f"Disk ist schon {sizes[0]} GB gross – nichts zu vergrössern")
            check_cancel()

            jm.log(job, "Schritt 3/4: VM wird eingeschaltet, der Agent startet per Netzwerkstart")
            jm.progress(job, 0.0, "VM wird eingeschaltet", steps[2], 0.0)
            t0 = clock()
            virsh.start(name, "agent")
            while True:
                agent = find_agent()
                if agent is not None and getattr(agent, "control_port", 0) and \
                        getattr(agent, "last_seen", 0.0) >= t0:
                    break
                check_cancel()
                waited = clock() - t0
                if waited > agent_timeout:
                    raise agentclient.AgentError(
                        f"Der Agent hat sich nach {agent_timeout / 60:.0f} min nicht gemeldet – Bildschirm der VM "
                        "ansehen und Netzwerkstart prüfen (Tools → Netzwerkstart (PXE) …)")
                jm.progress(job, 0.0, f"Agent wird erwartet … {waited:.0f} s", steps[2], waited / agent_timeout)
                sleep(2)
            disk = next((d for d in get_disks(agent) if d.get("path") == target), None)
            if disk is None:
                raise agentclient.AgentError(f"Zieldisk {target} in der VM nicht gefunden")
            size = int(disk.get("size") or 0)
            if size < grow_gb * 10**9:
                raise agentclient.AgentError(f"Zieldisk {target} ist nach dem Vergrössern {size / 1e9:.1f} GB "
                                             f"gross – nötig {grow_gb} GB")
            jm.log(job, f"Agent verbunden ({getattr(agent, 'ip', '?')}), Zieldisk {target}: {size / 1e9:.1f} GB")
            check_cancel()
            if snapshot is not None:
                jm.log(job, "Snapshot vorher wird erstellt (nach dem Vergrössern)")
                snapshot()

            jm.log(job, "Schritt 4/4: Image wird zurückgespielt")
            restoring = True
            return restore(agent)(job, _StepProgress(jm, steps[3]))
        except Exception as e:
            if not restoring:
                if sizes[1] > sizes[0]:
                    jm.log(job, f"Nichts zurückgespielt. Die VM-Disk bleibt vergrössert ({sizes[1]} GB, Daten "
                                "unverändert).")
                else:
                    jm.log(job, "Nichts zurückgespielt.")
                failed(str(e), job.cancel.is_set() and is_cancel_error(e))    # Fehler bleibt Fehler
            raise

    return work


TWEAK_SETUP_LATER = ("Startmenü, Widgets, Sperrbildschirm und Microsoft-Benutzererfahrungen setzt die Setup-Umgebung "
                     "vor dem ersten Start; die übrigen Einstellungen setzt Windows am Ende der Einrichtung vor der "
                     "ersten Anmeldung (als SYSTEM). Protokoll am Gerät: C:\\Windows\\Temp\\okula-windows-anpassen.log")
TWEAK_SETUP_SOFTWARE = ("Reihenfolge: zuerst die Software, danach Windows anpassen (wartet höchstens {min} min auf die "
                        "Installation)")
# Microsoft Learn „Add a Custom Script to Windows Setup“ – SetupComplete.cmd ist mit OEM-Schlüssel abgeschaltet
TWEAK_SETUP_OEM = ("Hinweis: Ist der Windows-Schlüssel ein OEM-Schlüssel (z. B. aus dem BIOS), startet Windows "
                   "SetupComplete laut Microsoft nicht (ausser Enterprise) – dann setzt das Startskript die übrigen "
                   "Einstellungen beim ersten Start, evtl. erst während der ersten Anmeldung (Store-Apps spätestens im "
                   "Nachlauf nach 30 min). Die Richtlinien vor dem ersten Start wirken trotzdem.")


def install_work(ip: str, key: bytes, port: int, iso: str, index: int, opts, disk: str,
                 after: Callable[[Job, str | None, Exception | None], None], software: dict | None = None,
                 tweak: dict | None = None):
    """Windows-Direktinstallation: Übertragen (1/2), Teilen der install.wim (2/2, falls nötig).
    software: {"nas_root", "names", "device"} – Programme kommen mit auf die Setup-Partition.
    tweak: {"template", "keys", "device"} – Windows anpassen beim Aufsetzen (wintweaks.choice)."""
    from okula_recovery import winsetup, wintweaks, winunattend

    def work(job: Job, jm: JobManager) -> str:
        state = {"files": 0}
        try:
            soft = None
            if software and software.get("names"):
                from okula_recovery import software as softlib
                jm.use(job, *softlib.entry_paths(software["nas_root"], software["names"]))
                soft = software_plan(software["nas_root"], list(software["names"]), lambda line: jm.log(job, line),
                                     lambda *p: jm.use(job, *p))
            jm.log(job, "Windows-Medium auf dem NAS wird gelesen")
            device = (software or {}).get("device", "") or (tweak or {}).get("device", "")
            plan = winsetup.plan(iso, index, opts, soft, device, tweak)
        except Exception as e:
            after(job, None, e)
            raise
        for line in winsetup.describe(plan) + winunattend.summary(opts):
            jm.log(job, "  · " + line)
        phase_send = "Übertragen (1/2)" if plan.split else "Übertragen"

        def progress(ev: dict) -> None:
            phase = ev.get("phase")
            if phase == "prepare":
                jm.log(job, f"Agent partitioniert {disk}: EFI · MSR · Windows · Setup-Partition")
            elif phase == "file":
                state["files"] += 1
                if state["files"] == 1:
                    jm.log(job, "Setup-Dateien aus der ISO werden übertragen")
                if ev.get("file", "").lower().startswith("sources/install."):
                    jm.log(job, f"{ev['file']} wird übertragen")
            elif phase == "data":
                f = ev.get("fraction", 0)
                jm.progress(job, f * (SEND_SHARE if plan.split else 1.0),
                            f"{state['files']}/{len(plan.files) + len(plan.nas_files)} Dateien · "
                            f"{ev.get('speed', 0) / 1e6:.0f} MB/s", phase_send, f)
            elif phase == "split":
                f = ev.get("fraction", 0)
                if job.phase != "Teilen (2/2)":
                    jm.log(job, "Agent teilt install.wim in install.swm-Teile (FAT32: max. 4 GB je Datei)")
                jm.progress(job, SEND_SHARE + SPLIT_SHARE * f, "install.swm", "Teilen (2/2)", f)
            elif phase == "done":
                jm.log(job, "Setup-Partition bereit – das Gerät startet in 15 s neu und installiert Windows "
                            "selbständig. Agent-Stick stecken lassen, abziehen sobald Windows installiert wird")

        try:
            boot = agentclient.install_windows(ip, key, iso, plan, disk, progress, job.cancel, port)
        except Exception as e:
            after(job, None, e)
            raise
        if plan.software:
            jm.log(job, "Software: " + ", ".join(e.label for e in plan.software) + " – " + (
                "wird beim ersten Start im Audit-Modus installiert und landet so im Master-Image"
                if getattr(opts, "audit_mode", False) else SOFTWARE_LATER))
        if plan.tweak:
            jm.log(job, f"Windows anpassen ({wintweaks.choice_summary(plan.tweak)}):")
            for line in wintweaks.describe_lines(plan.tweak["keys"], letters=plan.tweak.get("letters", "")):
                jm.log(job, line)
            jm.log(job, TWEAK_SETUP_LATER)
            if plan.software:
                jm.log(job, TWEAK_SETUP_SOFTWARE.format(min=winsetup.SOFTWARE_WAIT_MIN))
            if getattr(opts, "product_key", ""):
                jm.log(job, TWEAK_SETUP_OEM)
        if getattr(opts, "audit_mode", False):  # was am Gerät als Nächstes zu tun ist
            jm.log(job, winunattend.AUDIT_NEXT_STEPS)
        after(job, boot, None)
        return f"Windows-Installation auf {disk} gestartet (Boot{boot})"

    return work


def linux_install_work(ip: str, key: bytes, port: int, iso: str, meta: dict, disk: str, disk_size: int, opts,
                       after: Callable[[Job, str | None, Exception | None], None]):
    """Linux-Direktinstallation: Bootdateien (und bei Ubuntu die ISO) übertragen, dann Neustart."""
    from okula_recovery import linuxsetup

    def work(job: Job, jm: JobManager) -> str:
        try:
            jm.log(job, "Bootdateien werden vorbereitet (aus der ISO" +
                   (", Debian-Netzwerk-Installer von deb.debian.org)" if linuxsetup.kind(meta) == "debian" else ")"))
            plan = linuxsetup.plan(iso, meta, disk, disk_size, opts)
        except Exception as e:
            after(job, None, e)
            raise
        try:
            for line in plan.lines:
                jm.log(job, "  · " + line)
            state = {"files": 0}

            def progress(ev: dict) -> None:
                phase = ev.get("phase")
                if phase == "prepare":
                    jm.log(job, f"Agent partitioniert {disk}: EFI vorne, Platz für das System"
                           + (", Setup-Partitionen am Ende" if len(plan.parts) > 1 else ""))
                elif phase == "file":
                    state["files"] += 1
                    if ev.get("file", "").endswith(".iso"):
                        jm.log(job, f"{ev['file']} wird übertragen")
                elif phase == "data":
                    jm.progress(job, ev.get("fraction", 0),
                                f"{state['files']}/{len(plan.files)} Dateien · {ev.get('speed', 0) / 1e6:.0f} MB/s")
                elif phase == "done":
                    jm.log(job, "Vorbereitet – das Gerät startet in 15 s neu und installiert selbständig. "
                                "Agent-Stick stecken lassen, abziehen sobald die Installation läuft")

            boot = agentclient.bootprep(ip, key, plan, disk, progress, job.cancel, port)
        except Exception as e:
            after(job, None, e)
            raise
        finally:
            plan.cleanup()
        after(job, boot, None)
        return f"Linux-Installation auf {disk} gestartet (Boot{boot})"

    return work


def _transfer_progress(jm: JobManager, job: Job, what: str):
    def progress(ev: dict) -> None:
        phase = ev.get("phase")
        if phase == "plan":
            jm.log(job, f"{ev.get('files', 0)} Dateien, {fmt.size(ev.get('bytes', 0))}")
        elif phase == "data":
            jm.progress(job, ev.get("fraction", 0), f"{ev.get('files', '')} Dateien · "
                        f"{ev.get('speed', 0) / 1e6:.0f} MB/s" if ev.get("speed") else ev.get("file", ""))
        elif phase == "done":
            parts = [f"{ev.get('files', 0)} Dateien"]
            if ev.get("skipped"):
                parts.append(f"{ev['skipped']} übersprungen (Details im Backup)")
            if ev.get("renamed"):
                parts.append(f"{ev['renamed']} mit Zusatz „wiederhergestellt“ (Datei war schon da)")
            jm.log(job, f"{what}: " + ", ".join(parts))
    return progress


def backup_work(ip: str, key: bytes, port: int, disk: str, sources: list[dict], root: str, device: dict,
                mode: str, storage: str, description: list[str],
                after: Callable[[Job, str | None, Exception | None], None], note: str = "",
                bitlocker: dict | None = None):
    from okula_recovery import backups

    def work(job: Job, jm: JobManager) -> str:
        if note:
            jm.log(job, "  Notiz: " + note)
        for line in description:
            jm.log(job, "  · " + line)
        if bitlocker:       # nur die Partitionen, nie den Schlüssel
            jm.log(job, "  · BitLocker nur lesend entsperrt: " + ", ".join(Path(p).name for p in sorted(bitlocker)))
        try:
            path = backups.run_backup(ip, key, port, disk, sources, root, device, mode, storage, description,
                                      _transfer_progress(jm, job, "Gesichert"), job.cancel, note,
                                      bitlocker=bitlocker)
        except Exception as e:
            after(job, None, e)
            raise
        after(job, str(path), None)
        return str(path)

    return work


def filerestore_work(ip: str, key: bytes, port: int, disk: str, backup: str, plan,
                     after: Callable[[Job, str | None, Exception | None], None]):
    from okula_recovery import backups

    def work(job: Job, jm: JobManager) -> str:
        for src, dst in plan.mapping:
            jm.log(job, f"  · {src or 'alles'} → {plan.part}: /{dst}")
        try:
            result = backups.run_restore(ip, key, port, disk, Path(backup), plan,
                                         _transfer_progress(jm, job, "Zurückgeschrieben"), job.cancel)
        except Exception as e:
            after(job, None, e)
            raise
        jm.log(job, backups.CREDENTIALS_RESTORE_NOTE)
        after(job, backup, None)
        return f"{result.get('files', 0)} Dateien zurückgeschrieben"

    return work


def download_work(backup: str, target: str, prefixes: list[str] | None,
                  after: Callable[[Job, str | None, Exception | None], None]):
    from okula_recovery import backups

    def work(job: Job, jm: JobManager) -> str:
        try:
            n = backups.download(Path(backup), Path(target), prefixes, _transfer_progress(jm, job, "Kopiert"),
                                 job.cancel)
        except Exception as e:
            after(job, None, e)
            raise
        after(job, target, None)
        return f"{n} Dateien nach {target}"

    return work


def deliver_work(ip: str, key: bytes, port: int, disk: str, nas_root: str, items: list[str],
                 after: Callable[[Job, str | None, Exception | None], None]):
    """Ordner (Software-Einträge, Test Files, Content-Projekte) vom NAS auf den öffentlichen Desktop des Geräts."""
    from okula_recovery import distribute

    def work(job: Job, jm: JobManager) -> str:
        try:
            plan = distribute.plan(nas_root, items)
            if plan.missing:
                jm.log(job, f"Fehlt auf dem NAS (übersprungen): {', '.join(plan.missing)}")
            if plan.skipped:
                jm.log(job, f"{len(plan.skipped)} Links/Sonderdateien übersprungen")
            jm.log(job, f"{distribute.describe(plan.requested)}: {plan.files} Dateien, "
                        f"{fmt.size(plan.bytes)} → Öffentlicher Desktop (alle Benutzer); vorhandene Einträge "
                        "gleichen Namens werden ersetzt")
            result = agentclient.deliver(ip, key, disk, plan.items, plan.entries, plan.bytes,
                                         _transfer_progress(jm, job, "Auf den Desktop gelegt"), job.cancel, port)
        except Exception as e:
            after(job, None, e)
            raise
        after(job, distribute.describe(plan.requested), None)
        return f"{result.get('files', 0)} Dateien auf den Desktop gelegt"

    return work


TWEAK_GENERALIZED = ("Windows ist generalisiert (Sysprep, Ersteinrichtung steht noch aus): Die Einstellungen werden "
                     "erst nach der Ersteinrichtung bei einem Windows-Start umgesetzt.")


def tweak_work(ip: str, key: bytes, port: int, disk: str, script: str, lines: list[str],
               after: Callable[[Job, str | None, Exception | None], None], offline: dict | None = None):
    """Windows anpassen: Skript (im Tool erzeugt, wintweaks.build_script) als einmaliges Startskript ablegen.
    lines = gewählte Optionen fürs Log – das Skript selbst (ggf. mit Passwort) kommt nie ins Log. offline:
    Teil, den der Agent vor dem Windows-Start schreibt (wintweaks.offline_request)."""
    def work(job: Job, jm: JobManager) -> str:
        try:
            jm.log(job, "Gewählte Einstellungen:")
            for line in lines:
                jm.log(job, line)
            jm.log(job, "Einstellungen werden übertragen …")
            jm.progress(job, 0.3, "Einstellungen werden übertragen …")
            send_tweak(ip, key, port, disk, script, offline, lambda line: jm.log(job, line))
        except Exception as e:
            after(job, None, e)
            raise
        after(job, "", None)
        return "wird beim nächsten Windows-Start umgesetzt"

    return work


def send_tweak(ip: str, key: bytes, port: int, disk: str, script: str, offline: dict | None,
               log: Callable[[str], None]) -> dict:
    """Windows anpassen ans Gerät (auch nach dem Zurückspielen und in der Automatisierung):
    Startskript ablegen und den Teil vor der ersten Anmeldung offline schreiben; Antwort des Agents."""
    result = agentclient.tweak(ip, key, disk, script, port, **({"offline": offline} if offline else {}))
    how = "ersetzt (noch nicht umgesetzte Einstellungen von vorher verworfen)" if result.get("replaced") \
        else "abgelegt"
    log(f"Startskript auf {result.get('part', disk)} {how}"
        + (" – vorhandene lokale Gruppenrichtlinie bleibt erhalten" if result.get("gpo") else ""))
    if result.get("shared"):
        log("Ein weiteres Okula-Startskript (Software installieren) steht noch aus – beide laufen beim nächsten "
            "Start, das letzte stellt die Gruppenrichtlinie wieder her")
    if result.get("state") == "generalized":
        log(TWEAK_GENERALIZED)
    log("Wird beim nächsten Windows-Start umgesetzt (als SYSTEM). "
        "Protokoll am Gerät: C:\\Windows\\Temp\\okula-windows-anpassen.log")
    for line in offline_lines(offline, result):
        log(line)
    return result


def send_tweak_choice(ip: str, key: bytes, port: int, disk: str, tweak: dict, log: Callable[[str], None]) -> str:
    """Auswahl {"template", "keys", "device"} nach dem Zurückspielen bzw. in der Automatisierung senden.
    Rückgabe: Kurzform für den Verlauf. Fehler als AgentError („Zurückgespielt, aber …“)."""
    from okula_recovery import wintweaks
    choice = wintweaks.clean_choice(tweak)
    if choice is None:
        return ""
    log(f"Windows anpassen ({wintweaks.choice_summary(choice)}):")
    for line in wintweaks.describe_lines(choice["keys"], letters=choice.get("letters", "")):
        log(line)
    try:
        script = wintweaks.choice_script(choice, str(tweak.get("device") or ""))
        send_tweak(ip, key, port, disk, script, wintweaks.choice_offline(choice), lambda line: log("  " + line))
    except Exception as e:
        raise agentclient.AgentError(f"Zurückgespielt, aber Windows anpassen nicht übertragen: {e}") from None
    return wintweaks.choice_history(choice)

