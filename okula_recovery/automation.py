"""Automatisierung: erfasste Geräte mit eingeschalteter Automatisierung werden neu aufgesetzt, sobald sie im LAN
auftauchen (Agent-Stick oder Netzwerkstart).

Ablauf pro Gerät: 30 s Countdown (im Tool und am Gerät, Esc bricht ab) → Warteschlange (höchstens N gleichzeitig)
→ 1 Backup (Option) → 2 Image zurückspielen (Master oder eigenes) → 3 Anpassen (Name, Key; immer)
→ 4 Ordner senden (Option) → 5 Abschluss (Neustart / Herunterfahren / nichts).

Läuft einmal: nach Erfolg schaltet sich die Automatisierung aus und – falls „Nach 3 Tagen wieder einschalten“ an ist
(Standard) – 3 Tage später wieder ein. Bei einem Fehler wird abgebrochen; das Gerät bleibt im normalen
Agent-Betrieb, der Fehler steht überall (Übersicht, Gerätefenster, Verlauf, Bildschirm des Geräts).
Ein neuer Versuch erst, wenn das Gerät neu angeschlossen wird. Kein GTK hier.
"""

from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Callable

from okula_recovery import agentclient, backups, bitlocker_keys, config, devices, distribute, jobs, nas

COUNTDOWN = 30
REARM_HOURS = 72                 # 3 Tage
REARM_LABEL = "3 Tagen"          # für Texte: „nach 3 Tagen wieder einschalten“
STEPS = ("Backup", "Image zurückspielen", "Anpassen", "Ordner senden", "Abschluss")
FINISH = {"reboot": "Neustart", "poweroff": "Herunterfahren", "none": "nichts"}
# Gesamtfortschritt: Anteil der Schritte (Zurückspielen dauert am längsten)
WEIGHTS = (0.15, 0.65, 0.03, 0.14, 0.03)
# Anteile innerhalb des Schritts „Zurückspielen“
SHRINK_SHARE = 0.15       # Image an kleinere Zieldisk anpassen
VERIFY_SHARE = 0.3        # Image prüfen vor dem Schreiben
WRITE_SHARE = 0.7         # Schreiben


class AutomationError(Exception):
    pass


@dataclass
class Settings:
    enabled: bool = False
    rearm: bool = True               # nach erfolgreichem Durchlauf 3 Tage später wieder einschalten
    snapshot: bool = True            # nur VMs: vorher Snapshot der Disk
    backup: bool = False             # 1: vorher sichern
    backup_mode: str = "files"       #    files (Benutzerdaten) | image (ganze Disk als Disk-Image)
    image_mode: str = "master"       # 2: master | own
    image: str = ""                  #    Image-Pfad relativ zum NAS
    adapt_smaller: bool = True       #    Zieldisk kleiner: Image dafür anpassen
    source_disk: str = ""            #    Clonezilla: welche Disk aus dem Image (leer = erste)
    disk_key: str = ""               #    Zieldisk (Seriennummer, sonst Modell|Grösse)
    disk_label: str = ""             #    Anzeige, z. B. „Samsung SSD 256 GB (S6ABC123)“
    swiss: bool = True               # 3: Region Schweiz
    account: str = ""                #    lokales Konto (Passwort beim ersten Anmelden), leer = Windows fragt
    copy_profile: bool = True        #    Einstellungen des Administrators übernehmen (CopyProfile, Taskleiste)
    install_software: list[str] = field(default_factory=list)   # Software installieren: Einträge aus
    #                                    der Software-Bibliothek (über den key aufgelöst), beim ersten Start
    tweak: dict | None = None        #    Windows anpassen: {"template", "keys"} (wintweaks.choice), nach
    #                                    der Software beim ersten Start; ohne automatische Anmeldung
    software: bool = False           # 4: Ordner senden
    software_items: list[str] = field(default_factory=list)  # Einträge unter Software; leer = alle
    testfiles: bool = False
    projects: list[str] = field(default_factory=list)
    finish: str = "reboot"           # 5: reboot | poweroff | none
    template: str = ""               # zuletzt angewendete Vorlage (nur Anzeige)
    done_at: str = ""                # letzter erfolgreicher Durchlauf (ISO)
    last_error: str = ""

    @classmethod
    def from_dict(cls, data: dict | None) -> "Settings":
        names = {f.name for f in fields(cls)}
        s = cls(**{k: v for k, v in (data or {}).items() if k in names})
        s.projects = [str(p) for p in s.projects or [] if p]
        s.software_items = [str(p) for p in s.software_items or [] if p] \
            if isinstance(s.software_items, list) else []
        s.install_software = [str(p) for p in s.install_software or [] if p] \
            if isinstance(s.install_software, list) else []
        from okula_recovery import wintweaks
        s.tweak = wintweaks.clean_choice(s.tweak)          # unbekannte Optionen/Anmeldung fallen weg
        if s.image_mode not in ("master", "own"):
            s.image_mode = "master"
        if s.finish not in FINISH:
            s.finish = "reboot"
        if s.backup_mode not in ("files", "image"):
            s.backup_mode = "files"
        return s

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def items(self) -> list[str]:
        return distribute.items_for(self.software, self.testfiles, self.projects, self.software_items)


# Was eine Vorlage enthält (ohne gerätebezogene Werte wie Zieldisk und Zustand)
TEMPLATE_FIELDS = ("rearm", "backup", "backup_mode", "image_mode", "image", "adapt_smaller", "source_disk", "swiss",
                   "account", "copy_profile", "install_software", "tweak", "software", "software_items", "testfiles",
                   "projects", "finish")


def settings(dev) -> Settings:
    return Settings.from_dict(getattr(dev, "automation", None))


disk_key = devices.disk_key
disk_label = devices.disk_label


def find_disk(disks: list[dict], key: str) -> dict | None:
    return next((d for d in disks if key and disk_key(d) == key), None)


def matching_disks(disks: list[dict], key: str) -> list[dict]:
    """Alle Disks mit diesem Schlüssel. Ohne Seriennummer ist er nur „Modell|Grösse“ – zwei baugleiche Disks
    treffen dann beide: vor dem Löschen als Fehler werten, nie einfach die erste nehmen."""
    return [d for d in disks if key and disk_key(d) == key]


def mac_mismatch(dev, agent) -> str:
    """Passt die MAC des Agents (Beacon) zu den bekannten MACs des Geräts? "" = ja bzw. nicht
    prüfbar (keine MAC, Platzhalter, Gerät ohne bekannte MAC). Sonst der Grund – dann nichts löschen: Zwei Geräte
    mit derselben Kennung ab Werk werden über die Agent-ID sonst verwechselt."""
    mac = (getattr(agent, "mac", "") or "").lower()
    known = {m.lower() for m in getattr(dev, "macs", None) or []}
    if not devices.real_mac(mac) or not known or mac in known:
        return ""
    return (f"Netzwerkkarte {mac} ist von „{dev.name}“ nicht bekannt – evtl. ein anderes Gerät mit gleicher "
            "Kennung ab Werk. Nichts gelöscht. Ist es dasselbe Gerät (z. B. anderer USB-Netzwerkadapter): "
            "Gerät neu anschliessen, die Karte ist jetzt erfasst")


def image_path(nas_root: str | Path, rel: str) -> Path:
    p = PurePosixPath(rel)
    if not rel or p.is_absolute() or ".." in p.parts:
        raise AutomationError(f"Ungültiger Image-Pfad: {rel or '(keiner)'}")
    return Path(nas_root).joinpath(*p.parts)


def nas_problems(s: Settings, nas_root: str | Path | None) -> list[str]:
    """Teil von problems, der das NAS liest (Image vorhanden, Master-Markierung) – kann bei hängendem CIFS-Mount
    lange dauern, darum nie im GTK-Hauptthread (Engine.nas_check)."""
    if not s.image or not nas_root:
        return []
    try:
        path = image_path(nas_root, s.image)
    except AutomationError:
        return []                       # meldet problems selbst
    if not path.exists():
        return [f"Image nicht gefunden: {s.image}"]
    if s.image_mode == "master" and not nas.is_master(path):
        return [f"Image ist nicht (mehr) als Master markiert: {s.image}"]
    return []


def problems(s: Settings, nas_root: str | Path | None, found: list[str] | None = None, dev=None) -> list[str]:
    """Was fehlt, damit die Automatisierung laufen kann (leer = bereit). found: schon ermitteltes Ergebnis von
    nas_problems (z. B. zwischengespeichert) – dann liest problems nichts vom NAS; None = selbst lesen.
    dev: Gerät – prüft zusätzlich, ob die Zieldisk geschützt ist."""
    out = []
    if not s.image:
        out.append("Kein Image gewählt")
    elif nas_root:
        try:
            image_path(nas_root, s.image)
            out += nas_problems(s, nas_root) if found is None else found
        except AutomationError as e:
            out.append(str(e))
    if not nas_root:
        out.append("NAS nicht verbunden")
    if not s.disk_key:
        out.append("Keine Zieldisk gewählt")
    elif dev is not None and s.disk_key in devices.protected_keys(dev):
        out.append("Zieldisk ist geschützt – andere Zieldisk wählen")
    return out


# OneDrive immer mit: bei Known Folder Move liegen Desktop/Dokumente/Bilder im OneDrive-Ordner
BACKUP_CATEGORIES = backups.DEFAULT_CATEGORIES + ("onedrive",)
ONEDRIVE_TEXT = f"inkl. {backups.WINDOWS_CATEGORIES['onedrive'][0]}"
BACKUP_TEXT = {"files": f"Benutzerdaten ({ONEDRIVE_TEXT})", "image": "ganze Disk (Disk-Image)"}
CONFIRM_ONLINE = "Das Gerät ist verbunden – das Löschen beginnt nach 30 s Countdown."
CONFIRM_OFFLINE = "Beim nächsten Verbinden wird die Disk gelöscht."


def confirm_summary(dev, s: Settings, connected: bool, image_name: str = "") -> tuple[str, str, str]:
    """Rückfrage vor dem Einschalten von Hand: (Titel, Text, Knopfbeschriftung).

    image_name: Anzeigename des Images wie im Reiter (leer = Pfad aus den Einstellungen).
    """
    from okula_recovery import winunattend
    label = s.disk_label
    if not label:
        disk = find_disk((getattr(dev, "inventory", None) or {}).get("disks") or [], s.disk_key)
        label = disk_label(disk) if disk else s.disk_key or "(keine)"
    image = image_name or s.image or "(keines)"
    win = winunattend.computer_name(dev.name) or "(ungültig)"
    lines = [f"Disk, die gelöscht wird: {label}",
             f"Image: {'Master-Image' if s.image_mode == 'master' else 'Eigenes Image'} „{image}“",
             f"Gerätename danach: „{dev.name}“ (Windows: {win})",
             winunattend.account_summary(s.account.strip()),
             "Backup vorher: " + (BACKUP_TEXT[s.backup_mode] if s.backup else "nein")]
    if getattr(dev, "is_vm", False):
        lines.append("Snapshot vorher: " + ("ja" if s.snapshot else "nein"))
    if s.install_software:
        lines.append(f"Software installieren: {len(s.install_software)} Programm(e) beim ersten Start")
    if s.tweak:
        from okula_recovery import wintweaks
        lines.append(f"Windows anpassen: {wintweaks.choice_summary(s.tweak)} – beim ersten Start")
    lines.append(f"Abschluss: {FINISH[s.finish]}")
    if s.rearm:
        lines.append(f"Nach dem Durchlauf in {REARM_LABEL} wieder aktiv.")
    lines += ["", CONFIRM_ONLINE if connected else CONFIRM_OFFLINE]
    return (f"Automatisierung für {dev.name} einschalten?", "\n".join(lines),
            "Löschen und neu aufsetzen" if connected else "Einschalten")


def rearm_at(s: Settings) -> datetime | None:
    if s.enabled or not s.rearm or not s.done_at:
        return None
    try:
        return datetime.fromisoformat(s.done_at) + timedelta(hours=REARM_HOURS)
    except ValueError:
        return None


def rearm_text(s: Settings, now: datetime | None = None) -> str:
    """„wieder aktiv in 2 Tagen 5 h“ / „in 5 h“ / „in 30 min“ – leer, wenn nichts ansteht."""
    at = rearm_at(s)
    if at is None:
        return ""
    left = (at - (now or datetime.now())).total_seconds()
    if left <= 0:
        return "wird wieder eingeschaltet"
    if left < 3600:
        return f"wieder aktiv in {max(1, math.ceil(left / 60))} min"
    hours = math.ceil(left / 3600)
    days, hours = divmod(hours, 24)
    if not days:
        return f"wieder aktiv in {hours} h"
    return f"wieder aktiv in {days} Tag{'en' if days != 1 else ''}" + (f" {hours} h" if hours else "")


# ---------- Vorlagen ----------

def templates_path() -> Path:
    return config.config_path().parent / "automatisierung-vorlagen.json"


def load_templates() -> dict[str, dict]:
    try:
        data = json.loads(templates_path().read_text())
    except (OSError, ValueError):
        return {}
    return {str(k): {f: v[f] for f in TEMPLATE_FIELDS if f in v} for k, v in data.items() if isinstance(v, dict)}


def _save_templates(data: dict[str, dict]) -> None:
    path = templates_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(path)


def save_template(name: str, s: Settings) -> None:
    name = name.strip()
    if not name:
        raise AutomationError("Vorlage braucht einen Namen")
    data = load_templates()
    data[name] = {f: getattr(s, f) for f in TEMPLATE_FIELDS}
    _save_templates(data)


def delete_template(name: str) -> None:
    data = load_templates()
    data.pop(name, None)
    _save_templates(data)


def apply_template(s: Settings, name: str) -> Settings:
    tpl = load_templates().get(name)
    if tpl is None:
        raise AutomationError(f"Vorlage „{name}“ gibt es nicht")
    if "software" in tpl and "software_items" not in tpl:
        tpl = {**tpl, "software_items": []}     # ältere Vorlage ohne Auswahl: „Software“ = alle Einträge
    return Settings.from_dict({**s.to_dict(), **tpl, "template": name})


# ---------- Ablauf ----------

@dataclass
class Run:
    phase: str                     # checking | countdown | waiting | running | done | error | cancelled
    left: int = COUNTDOWN
    position: int = 0
    text: str = ""
    job: jobs.Job | None = None
    cancel: threading.Event = field(default_factory=threading.Event)

    @property
    def active(self) -> bool:
        return self.phase in ("checking", "countdown", "waiting", "running")


CHECKING_TEXT = "Automatisierung: Image auf dem NAS wird geprüft …"
CHECK_AGE = 30                   # s – so lange gilt das Ergebnis der NAS-Prüfung, danach neu im Hintergrund


@dataclass
class NasCheck:
    """Zwischengespeichertes Ergebnis von nas_problems für ein Gerät (gilt für key = Ablage, Image, Art)."""
    key: tuple
    found: list[str] | None = None    # None = noch kein Ergebnis
    at: float = 0.0                   # time.monotonic() des Ergebnisses
    running: bool = False             # Prüfung läuft im Hintergrund


def run_text(run: Run | None, s: Settings, paused: bool, ready: bool, now: datetime | None = None) -> str:
    """Kurzer Status für die Übersicht (leer = nichts zu zeigen)."""
    if run is not None:
        if run.phase == "checking":
            return CHECKING_TEXT
        if run.phase == "countdown":
            return f"Automatisierung startet in {run.left} s"
        if run.phase == "waiting":
            return f"Automatisierung wartet (Platz {run.position} in der Warteschlange)"
        if run.phase == "running":
            return ""   # Fortschritt kommt vom Auftrag („Schritt 2/5: Image zurückspielen 45 %“)
        if run.phase == "done":
            return "Automatisierung fertig"
        if run.phase == "error":
            return "Automatisierung: Fehler – Gerät neu anschliessen"
        if run.phase == "cancelled":
            return run.text or "Automatisierung abgebrochen"
    if s.enabled and paused:
        return "Automatisierung pausiert"
    if s.enabled and not ready:
        return "Automatisierung: Einstellungen unvollständig"
    if s.enabled:
        return "Automatisierung ein" + (" – letzter Versuch fehlgeschlagen" if s.last_error else "")
    return rearm_text(s, now)


class Engine:
    """Steuert alle Automatisierungen. on_change(device_id) wird aus Threads aufgerufen (UI: idle_add)."""

    def __init__(self, store, job_manager: jobs.JobManager, key: bytes, nas_root: Callable[[], str | None],
                 cfg: Callable[[], config.Config], on_change: Callable[[str], None] = lambda dev_id: None,
                 root_for: Callable[[object], str | None] | None = None,
                 snapshot: Callable[[object], None] | None = None):
        """snapshot(dev): Snapshot einer VM vor dem Auftrag (Einstellung „Vorher Snapshot“); Fehler → Abbruch."""
        self.store, self.jobs, self.key = store, job_manager, key
        self.snapshot = snapshot
        self.nas_root, self.cfg, self.on_change = nas_root, cfg, on_change
        self.root_for = root_for     # Ablage je Gerät (Demo-Gerät: lokaler Demo-Speicher statt NAS)
        self.runs: dict[str, Run] = {}
        self.queue: list[str] = []
        self.running = 0
        self.cond = threading.Condition()
        self.countdown_seconds = COUNTDOWN
        self.checks: dict[str, NasCheck] = {}      # NAS-Prüfung je Gerät (nie im Hauptthread)
        self._check_lock = threading.Lock()

    def _root(self, dev) -> str | None:
        return self.root_for(dev) if self.root_for is not None else self.nas_root()

    # --- NAS-Prüfung im Hintergrund ---

    @staticmethod
    def _check_key(s: Settings, root: str | None) -> tuple:
        return str(root or ""), s.image, s.image_mode

    def nas_check(self, dev, s: Settings | None = None, refresh: bool = True) -> list[str] | None:
        """Letztes Ergebnis von nas_problems für das Gerät – liest selbst nie vom NAS. Fehlt es oder ist es älter
        als CHECK_AGE, läuft (refresh) eine Prüfung im Hintergrund (danach on_change). None = noch kein Ergebnis."""
        s = s or settings(dev)
        root = self._root(dev)
        key = self._check_key(s, root)
        with self._check_lock:
            check = self.checks.get(dev.id)
            if check is None or check.key != key:
                check = self.checks[dev.id] = NasCheck(key)
            found = check.found
            if not refresh or check.running or (found is not None and time.monotonic() - check.at <= CHECK_AGE):
                return found
            check.running = True
        threading.Thread(target=self._check_now, args=(dev.id, s, root, check), daemon=True,
                         name=f"auto-nas-{dev.id}").start()
        return found

    def _check_now(self, dev_id: str, s: Settings, root: str | None, check: NasCheck | None = None) -> list[str]:
        """nas_problems ausführen (nur im Hintergrund) und als Ergebnis für das Gerät ablegen."""
        try:
            found = nas_problems(s, root)
        except Exception as e:  # z. B. OSError eines hängenden Mounts – nicht starten
            found = [f"Image auf dem NAS nicht lesbar: {e}"]
        key = self._check_key(s, root)
        with self._check_lock:
            current = self.checks.get(dev_id)
            if current is None or current.key != key:
                current = self.checks[dev_id] = NasCheck(key)
            changed = current.found != found
            current.found, current.at = found, time.monotonic()
            if check is not None:
                check.running = False
        if changed:
            self.on_change(dev_id)
        return found

    # --- Abfragen ---

    def run(self, dev_id: str) -> Run | None:
        return self.runs.get(dev_id)

    def problems(self, dev, s: Settings | None = None) -> list[str]:
        """Wie problems(), aber mit dem zwischengespeicherten NAS-Ergebnis – für die Oberfläche."""
        s = s or settings(dev)
        return problems(s, self._root(dev), self.nas_check(dev, s) or [], dev)

    def text(self, dev, now: datetime | None = None) -> str:
        s = settings(dev)
        ready = not problems(s, self._root(dev), [], dev) and not (self.nas_check(dev, s) if s.enabled else None)
        return run_text(self.runs.get(dev.id), s, self.cfg().automation_paused, ready, now)

    # --- Ereignisse ---

    def consider(self, dev, agent) -> bool:
        """Gerät ist (wieder) im LAN: Automatisierung starten, falls an und bereit. True = gestartet.
        Liest nichts vom NAS – ob das Image da und Master ist, prüft der Lauf im Hintergrund (Phase
        „checking“), bevor der Countdown beginnt; ein hängendes NAS verzögert so nur die Automatisierung."""
        s = settings(dev)
        if not s.enabled or self.cfg().automation_paused or not getattr(agent, "control_port", 0):
            return False
        if dev.id in self.runs or self.jobs.summary(dev.id) or problems(s, self._root(dev), [], dev):
            return False  # läuft schon, ist erledigt/abgebrochen (bis neu angeschlossen) oder unvollständig
        if self.nas_check(dev, s, refresh=False):
            self.nas_check(dev, s)  # ist das Ergebnis alt: im Hintergrund neu prüfen (nächster Aufruf startet)
            return False  # Image fehlt bzw. nicht Master (letzte Prüfung)
        mismatch = mac_mismatch(dev, agent)      # vor jedem Löschen
        if mismatch:
            run = Run("error", text=f"Automatisierung nicht gestartet – {mismatch}")
            self.runs[dev.id] = run              # erst nach dem Trennen wieder prüfen (offline)
            s.last_error = run.text
            self._save(dev, s)
            self.store.add_history(dev, "automatisierung", run.text, ok=False)
            self.on_change(dev.id)
            return False
        run = Run("checking", left=self.countdown_seconds)
        self.runs[dev.id] = run
        self.on_change(dev.id)
        threading.Thread(target=self._run, args=(dev, agent, run, s, self._root(dev)), daemon=True,
                         name=f"auto-{dev.id}").start()
        return True

    def offline(self, dev_id: str) -> None:
        """Gerät getrennt: abgeschlossene/abgebrochene Läufe vergessen – beim nächsten Anschliessen neu."""
        run = self.runs.get(dev_id)
        if run is not None and not run.active:
            del self.runs[dev_id]
            self.on_change(dev_id)

    def cancel(self, dev_id: str) -> None:
        run = self.runs.get(dev_id)
        if run is None or not run.active:
            return
        run.cancel.set()
        if run.job is not None:
            run.job.cancel.set()
        with self.cond:
            self.cond.notify_all()

    def tick(self, now: datetime | None = None) -> list:
        """Regelmässig aufrufen: nach 3 Tagen wieder einschalten. Gibt die wieder eingeschalteten Geräte zurück."""
        now = now or datetime.now()
        back = []
        for dev in list(self.store.devices.values()):
            s = settings(dev)
            at = rearm_at(s)
            if at is not None and at <= now:
                s.enabled = True
                self._save(dev, s)
                self.store.add_history(dev, "automatisierung", f"Automatisierung nach {REARM_LABEL} wieder eingeschaltet")
                self.runs.pop(dev.id, None)
                back.append(dev)
                self.on_change(dev.id)
        return back

    # --- Ablauf im Thread ---

    def _save(self, dev, s: Settings) -> None:
        dev.automation = s.to_dict()
        self.store.save(dev)

    def _run(self, dev, agent, run: Run, s: Settings | None = None, root: str | None = None) -> None:
        def tick(left: int) -> None:
            if left != run.left:
                run.left = left
                self.on_change(dev.id)

        if run.phase == "checking":         # NAS-Prüfung hier, nicht im Hauptthread
            found = self._check_now(dev.id, s or settings(dev), root)
            if run.cancel.is_set():
                run.phase, run.text = "cancelled", "Automatisierung im Tool abgebrochen"
                self.store.add_history(dev, "automatisierung", run.text, ok=None)
                self.on_change(dev.id)
                return
            if found:                       # Image fehlt bzw. nicht Master: nicht starten, wie vorher stumm
                if self.runs.get(dev.id) is run:
                    del self.runs[dev.id]
                self.on_change(dev.id)
                return
            run.phase = "countdown"
            self.on_change(dev.id)
        try:
            result = agentclient.countdown(agent.ip, self.key, self.countdown_seconds,
                                           f"Automatisierung für {dev.name}", run.cancel, tick, agent.control_port)
        except Exception as e:  # Countdown darf nie den Ablauf ohne Meldung beenden
            result = "tool"
            run.text = f"Automatisierung abgebrochen: {e}"
        if result != "start":
            run.phase = "cancelled"
            run.text = run.text or ("Automatisierung am Gerät mit Esc abgebrochen" if result == "esc"
                                    else "Automatisierung im Tool abgebrochen")
            self.store.add_history(dev, "automatisierung", run.text, ok=None)
            self.on_change(dev.id)
            return
        if not self._wait_slot(dev, run):
            run.phase, run.text = "cancelled", "Automatisierung im Tool abgebrochen (Warteschlange)"
            self.store.add_history(dev, "automatisierung", run.text, ok=None)
            self.on_change(dev.id)
            return
        try:
            self._execute(dev, agent, run)
        except Exception as e:  # der Lauf darf nie auf „läuft“ stehen bleiben
            self._internal_error(dev, run, e)
        finally:
            with self.cond:
                self.running -= 1
                self.cond.notify_all()
            self._update_positions()

    def _internal_error(self, dev, run: Run, e: Exception) -> None:
        """Ausnahme ausserhalb des Auftrags (Speichern, Verlauf, Anzeige): Lauf als Fehler beenden. Jeder
        Schritt einzeln geschützt – oft ist gerade Speichern oder Verlauf die Ursache."""
        run.text = f"Automatisierung fehlgeschlagen (Tool): {e}"
        try:
            s = settings(dev)
            s.last_error = run.text
            self._save(dev, s)
        except Exception:
            pass
        try:
            self.store.add_history(dev, "automatisierung", run.text, ok=False)
        except Exception:
            pass
        run.phase = "error"
        try:
            self.on_change(dev.id)
        except Exception:
            pass

    def _update_positions(self) -> None:
        with self.cond:
            for i, dev_id in enumerate(self.queue, 1):
                run = self.runs.get(dev_id)
                if run is not None and run.position != i:
                    run.position = i
                    self.on_change(dev_id)

    def _wait_slot(self, dev, run: Run) -> bool:
        with self.cond:
            self.queue.append(dev.id)
            run.phase = "waiting"
        self._update_positions()
        self.on_change(dev.id)
        with self.cond:
            while True:
                if run.cancel.is_set():
                    self.queue.remove(dev.id)
                    break
                limit = max(1, int(self.cfg().automation_max or 1))
                if self.queue[0] == dev.id and self.running < limit:
                    self.queue.pop(0)
                    self.running += 1
                    run.phase = "running"
                    break
                self.cond.wait(timeout=1.0)
        self._update_positions()
        self.on_change(dev.id)
        return run.phase == "running"

    def _execute(self, dev, agent, run: Run) -> None:
        s = settings(dev)
        error: dict = {}
        finished = threading.Event()
        work = automation_work(agent.ip, self.key, agent.control_port, dev, s, self._root(dev), error)

        def wrapped(job, jm):
            try:
                return work(job, jm)
            finally:
                finished.set()

        if s.snapshot and getattr(dev, "is_vm", False) and self.snapshot is not None:
            try:
                self.snapshot(dev)
            except Exception as e:  # Snapshot fehlgeschlagen: Auftrag nicht starten, nichts überschrieben
                error.update(step="Vorher Snapshot", message=str(e))
        if error:
            finished.set()
        else:
            try:
                run.job = self.jobs.start(dev.id, "auto", "automatisierung", f"Automatisierung ({dev.name})",
                                          wrapped)
                run.job.source = str(Path(self._root(dev) or "/", s.image)) if s.image else ""   # Image gesperrt
            except agentclient.AgentError as e:
                error["message"] = str(e)
                finished.set()
        self.on_change(dev.id)
        finished.wait()
        while run.job is not None and run.job.running:
            time.sleep(0.05)  # JobManager trägt den Endzustand gleich danach ein
        if run.job is not None and run.job.state == jobs.DONE:
            s = settings(dev)
            s.enabled, s.done_at, s.last_error = False, datetime.now().isoformat(timespec="seconds"), ""
            self._save(dev, s)
            run.phase = "done"
            self.store.add_history(dev, "automatisierung", "Automatisierung erfolgreich" +
                                   (f" – wird in {REARM_LABEL} wieder eingeschaltet" if s.rearm else ""), ok=True)
            if error.get("software"):
                self.store.add_history(dev, "automatisierung", error["software"], ok=True)
            if error.get("tweak"):
                self.store.add_history(dev, "automatisierung", error["tweak"], ok=True)
        else:
            message = error.get("message") or (run.job.log[-1].split(" ", 1)[-1] if run.job and run.job.log
                                               else "unbekannter Fehler")
            if run.cancel.is_set() and (run.job is None and not error.get("message")
                                        or run.job is not None and run.job.state == jobs.CANCELLED):
                message = "im Tool abgebrochen"     # nur der Abbruch selbst, sonst bleibt die Ursache
            s = settings(dev)
            s.last_error = f"{error.get('step', '')}: {message}".strip(": ")
            self._save(dev, s)
            run.phase, run.text = "error", s.last_error
            self.store.add_history(dev, "automatisierung", f"Automatisierung fehlgeschlagen – {s.last_error}",
                                   ok=False)
            shown = agentclient.banner(agent.ip, self.key, [f"Automatisierung fehlgeschlagen: {s.last_error}",
                                                            "Das Gerät bleibt im normalen Agent-Betrieb.",
                                                            "Für einen neuen Versuch: Gerät neu starten bzw. neu "
                                                            "anschliessen."], True, agent.control_port)
            if not shown:
                run.text += " (Meldung am Gerät nicht möglich)"
        self.on_change(dev.id)


def backup_blocker(profiles: list[dict], keys: dict | None = None) -> str:
    """Meldung, wenn eine Partition der Zieldisk nicht lesbar ist (Backup „Benutzerdaten“ unmöglich).
    keys: BitLocker-Partitionen, für die ein gespeicherter Schlüssel mitgeschickt wurde."""
    keys = keys or {}
    for p in profiles:
        if not p.get("error"):
            continue
        name = p.get("name") or p.get("part") or "Partition"
        if (p.get("fstype") or "").lower() == "bitlocker" or p.get("bitlocker"):
            if p.get("part") not in keys:
                return (f"Backup nicht möglich: {name} ist mit BitLocker verschlüsselt – nichts gelöscht. "
                        "BitLocker in Windows ausschalten, BitLocker-Schlüssel im Gerätefenster hinterlegen oder "
                        "Backup „ganze Disk“ wählen.")
            if "passt nicht" in str(p["error"]):
                return (f"Backup nicht möglich: Der hinterlegte Wiederherstellungsschlüssel passt nicht zu {name} "
                        "– nichts gelöscht. BitLocker-Schlüssel im Gerätefenster prüfen bzw. neu hinterlegen.")
            return f"Backup nicht möglich: {name} (BitLocker) lässt sich nicht öffnen ({p['error']}) – nichts gelöscht."
        return (f"Backup nicht möglich: {name} lässt sich nicht lesen ({p['error']}) – nichts gelöscht. "
                "Windows ganz herunterfahren (Schnellstart aus, kein Ruhezustand) oder Backup „ganze Disk“ wählen.")
    return ""


def automation_work(ip: str, key: bytes, port: int, dev, s: Settings, nas_root: str | None, error: dict):
    """Die fünf Schritte als Auftrag (läuft im Auftrags-Thread). error bekommt Schritt und Meldung."""
    from okula_recovery import linuxsetup, winunattend

    def work(job: jobs.Job, jm: jobs.JobManager) -> str:
        done_weight = 0.0

        def step(i: int, fraction: float, detail: str = "") -> None:
            jm.progress(job, done_weight + WEIGHTS[i] * fraction, detail, f"Schritt {i + 1}/5: {STEPS[i]}",
                        fraction)

        current = {"i": 0}

        def begin(i: int, text: str) -> None:
            nonlocal done_weight
            done_weight = sum(WEIGHTS[:i])
            current["i"] = i
            jm.log(job, f"Schritt {i + 1}/5 – {STEPS[i]}: {text}")
            step(i, 0.0)

        try:
            if not nas_root:
                raise AutomationError("NAS nicht verbunden")
            if s.install_software:                  # Programme ab Start gegen Löschen/Ändern gesperrt
                from okula_recovery import software
                jm.use(job, *software.entry_paths(nas_root, s.install_software))
            image = image_path(nas_root, s.image)
            if not image.exists():
                raise AutomationError(f"Image nicht gefunden: {s.image}")
            info = agentclient.get_info(ip, key, port)
            hits = matching_disks(info.get("disks") or [], s.disk_key)
            if not hits:
                raise AutomationError(f"Zieldisk {s.disk_label or s.disk_key} nicht im Gerät gefunden – "
                                      "nichts gelöscht")
            if len(hits) > 1:                    # baugleiche Disks ohne Seriennummer
                raise AutomationError(f"Zieldisk {s.disk_label or s.disk_key} nicht eindeutig – {len(hits)} gleiche "
                                      "Disks ohne Seriennummer im Gerät, nichts gelöscht. Von Hand zurückspielen")
            disk = hits[0]
            target = disk["path"]
            refused = devices.protected_check(dev, [disk], target)
            if refused:
                raise AutomationError(refused)
            jm.log(job, f"Zieldisk {disk_label(disk)} = {target}")

            # 1 Backup
            if s.backup and s.backup_mode == "image":
                begin(0, "ganze Disk sichern (Disk-Image aufs NAS)")
                sizes = {p["name"]: int(p.get("size") or 0) for p in disk.get("partitions") or []
                         if p.get("fstype") != "swap"}
                total = sum(sizes.values()) or 1
                state = {"part": "", "done": set()}

                def image_progress(ev: dict) -> None:
                    if ev.get("phase") == "file":
                        if state["part"] and state["part"] != ev.get("part"):
                            state["done"].add(state["part"])
                        state["part"] = ev.get("part", "")
                    elif ev.get("phase") == "data":
                        part, pct = ev.get("part") or state["part"], ev.get("pct")
                        done = sum(sizes.get(p, 0) for p in state["done"])
                        if part in sizes and pct is not None:
                            done += sizes[part] * pct / 100
                        step(0, done / total, f"{part or 'Partitionstabelle'} · {ev.get('speed', 0) / 1e6:.0f} MB/s")

                source = {"device_id": dev.id, "device_name": dev.name, "note": "Automatisierung – vor dem Zurückspielen"}
                path = agentclient.create_image(ip, key, target, nas_root, dev.name, image_progress, job.cancel, port,
                                                source)
                jm.log(job, f"  Disk-Image: {path}")
            elif s.backup:
                begin(0, "Benutzerdaten sichern")
                sources, users = [], []
                profiles = [p for p in backups.get_profiles(ip, key, port) if p.get("disk") == target]
                # BitLocker – nur mit im Gerätefenster gespeichertem Schlüssel (nur lesend), sonst Abbruch
                locked = [p["part"] for p in profiles if p.get("bitlocker") and p.get("error") and p.get("part")]
                bl_keys: dict[str, str] = {}
                if locked:
                    try:
                        bl_keys = bitlocker_keys.for_partitions(bitlocker_keys.stored(dev.id), locked)
                    except (bitlocker_keys.BitLockerKeyError, OSError) as e:
                        jm.log(job, f"  BitLocker-Schlüssel nicht lesbar: {e}")
                    if bl_keys:
                        jm.log(job, "  BitLocker wird mit dem hinterlegten Schlüssel nur lesend geöffnet: "
                                    + ", ".join(Path(p).name for p in sorted(bl_keys)))
                        profiles = [p for p in backups.get_profiles(ip, key, port, bitlocker=bl_keys)
                                    if p.get("disk") == target]
                unreadable = backup_blocker(profiles, bl_keys)
                if unreadable:      # nicht lesbare Partition → nicht ohne Backup löschen
                    raise AutomationError(unreadable)
                for p in profiles:
                    for u in p.get("users") or []:
                        sources += backups.profile_sources(p["part"], u["path"], p.get("kind", ""),
                                                           list(BACKUP_CATEGORIES))
                        users.append(u["name"])
                if sources:
                    description = backups.describe_selection("profiles", users, "files")
                    path = backups.run_backup(
                        ip, key, port, target, sources, nas_root, {"id": dev.id, "name": dev.name}, "profiles",
                        "files", description,
                        lambda ev: step(0, ev.get("fraction", 0)) if ev.get("phase") == "data" else None,
                        job.cancel, note="Automatisierung – vor dem Zurückspielen", bitlocker=bl_keys or None)
                    jm.log(job, f"  Backup: {path}")
                else:
                    jm.log(job, "  Keine Benutzerprofile auf der Zieldisk – nichts zu sichern")
            else:
                jm.log(job, "Schritt 1/5 – Backup: aus")

            # 2 Image zurückspielen (prüft zuerst die Prüfsummen, erst dann wird gelöscht)
            begin(1, f"{s.image} → {target}")
            from okula_recovery import imagecheck
            warning = imagecheck.warning(imagecheck.load(image))
            if warning:
                jm.log(job, "  " + warning)
            src = agentclient.image_source(image, s.source_disk or None)
            need = int((src.get("source") or {}).get("size") or 0)
            source_disk = s.source_disk or None
            if need and int(disk.get("size") or 0) and need > int(disk["size"]):
                if not s.adapt_smaller:
                    raise AutomationError(f"Image ({need / 1000**3:.0f} GB) passt nicht auf die Zieldisk "
                                          f"({int(disk['size']) / 1000**3:.0f} GB) – nichts gelöscht")
                from okula_recovery import shrink
                try:
                    shrink_plan = shrink.plan(image, int(disk["size"]), source_disk)
                except shrink.ShrinkError as e:
                    raise AutomationError(f"Image passt nicht auf die Zieldisk und lässt sich nicht anpassen: {e} "
                                          "– nichts gelöscht") from None
                jm.log(job, "  Zieldisk ist kleiner – Image wird angepasst (neues Image, Original bleibt):")
                for line in shrink_plan.lines():
                    jm.log(job, "    · " + line)
                image = shrink.create(shrink_plan, nas_root,
                                      lambda ev: step(1, SHRINK_SHARE * ev.get("fraction", 0), "Image anpassen"),
                                      job.cancel)
                source_disk = None
                jm.log(job, f"  Angepasstes Image: {image.name}")

            def restore_progress(ev: dict) -> None:
                if ev.get("phase") == "verify":
                    step(1, VERIFY_SHARE * ev.get("fraction", 0), "Image prüfen")
                elif ev.get("phase") == "data":
                    step(1, VERIFY_SHARE + WRITE_SHARE * ev.get("fraction", 0), f"{ev.get('part')} · "
                         f"{ev.get('speed', 0) / 1e6:.0f} MB/s")

            agentclient.restore_image(ip, key, image, target, restore_progress, job.cancel, port, True,
                                      source_disk)

            # 3 Anpassen (immer)
            begin(2, f"Name „{dev.name}“" + (", Windows-Schlüssel" if dev.windows_key[0] else "")
                  + (", Einstellungen des Administrators" if s.copy_profile else ""))
            xml = winunattend.master_unattend(dev.name, dev.windows_key[0], s.swiss, s.account, s.copy_profile)
            results = agentclient.customize(ip, key, target, xml, linuxsetup.hostname(dev.name), port,
                                            copy_profile=s.copy_profile)
            for r in results:
                action = r.get("action", "")
                what = {"unattend": f"Windows (Master): Name {winunattend.computer_name(dev.name)}"
                                    + (", Key gesetzt" if dev.windows_key[0] else "") + " – richtet sich beim "
                                    "ersten Start ein",
                        "hostname": f"Linux: Hostname {linuxsetup.hostname(dev.name)}",
                        "not_generalized": "Windows ist nicht mit Sysprep vorbereitet – Name und Key NICHT gesetzt "
                                           "(Master-Image mit Sysprep erstellen)",
                        "none": "nichts zu tun", "error": r.get("detail", "Fehler")}.get(action, action or "?")
                jm.log(job, f"  {r.get('part', '?')}: {what}")
                if s.copy_profile and action == "unattend":
                    jm.log(job, f"  {r.get('part', '?')}: {winunattend.taskbar_log(r)}")
            # nicht angepasst (Fehler, ohne Sysprep, kein Windows im Windows-Master) = Automatisierung
            # fehlgeschlagen – kein „erfolgreich“, kein Neustart, Automatisierung bleibt an
            problems = jobs.customize_problems(results, jobs.image_has_windows(src))
            if problems:
                raise AutomationError("Nicht angepasst – " + "; ".join(problems))
            # Software installieren: Installer und Startskript, installiert beim ersten Start
            if s.install_software:
                from okula_recovery import software
                plan, _result = jobs.send_software(ip, key, port, target, nas_root, s.install_software, dev.name,
                                                   lambda line: jm.log(job, line),
                                                   lambda f: step(2, f, "Software wird übertragen"), job.cancel,
                                                   use=lambda *p: jm.use(job, *p))
                error["software"] = software.history_text(plan.entries)
            # Windows anpassen: nach der Software, Startskript und Offline-Teil wie „Windows anpassen“
            if s.tweak:
                step(2, 0.9, "Windows anpassen wird übertragen")
                error["tweak"] = jobs.send_tweak_choice(ip, key, port, target, {**s.tweak, "device": dev.name},
                                                        lambda line: jm.log(job, "  " + line))

            # 4 Ordner senden
            if s.items:
                begin(3, distribute.describe(s.items))
                plan = distribute.plan(nas_root, s.items, strict=False)   # Fehlendes nur als Hinweis
                if plan.missing:
                    jm.log(job, f"  Fehlt auf dem NAS (übersprungen): {', '.join(plan.missing)}")
                if plan.items:
                    agentclient.deliver(ip, key, target, plan.items, plan.entries, plan.bytes,
                                        lambda ev: step(3, ev.get("fraction", 0)) if ev.get("phase") == "data"
                                        else None, job.cancel, port)
                    jm.log(job, f"  {distribute.describe(plan.requested)}: {plan.files} Dateien auf den Desktop "
                                "gelegt")
                else:
                    jm.log(job, "  Nichts zu senden – gewählte Einträge fehlen auf dem NAS")
            else:
                jm.log(job, "Schritt 4/5 – Ordner senden: aus")

            # 5 Abschluss
            begin(4, FINISH[s.finish])
            agentclient.banner(ip, key, [f"Automatisierung fertig ({dev.name})",
                                         {"reboot": "Neustart in 10 s – Stick erst abziehen, wenn der "
                                                    "Bildschirm dunkel wird (nicht vorher)",
                                          "poweroff": "Gerät wird in 10 s ausgeschaltet",
                                          "none": "Gerät bleibt eingeschaltet"}[s.finish]], False, port)
            if s.finish != "none":
                agentclient.power(ip, key, s.finish, port, delay=10)
            step(4, 1.0)
            return "Automatisierung fertig"
        except Exception as e:
            error["step"] = f"Schritt {current['i'] + 1}/5 {STEPS[current['i']]}" if job.phase else "Vorbereitung"
            error["message"] = str(e)
            raise

    return work
