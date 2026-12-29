"""Reiter „Automatisierung“ im Gerätefenster, Fenster „Ordner senden“, „Windows anpassen“ und „Einstellungen“."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from okula_recovery import (automation, backups, bandwidth, config, devices, distribute, fmt, imagecheck, linuxsetup,  # noqa: E402
                            projekt, warranty, wintweaks, winunattend)
from okula_recovery.uikit import ask_text, confirm, confirm_error, numbered_section, run_async, scrolled  # noqa: E402
from okula_recovery.uikit import hint as _hint  # noqa: E402

if TYPE_CHECKING:
    from okula_recovery.ui import MainWindow

HINT = ("Die Automatisierung läuft einmal und schaltet sich nach erfolgreichem Durchlauf selbst aus. Nach 3 Tagen "
        "schaltet sie sich wieder ein (abschaltbar). Die Automatisierung startet 30 Sekunden, nachdem das Gerät im LAN auftaucht "
        "(Agent-Stick oder Netzwerkstart) – am Gerät bricht Esc ab.")


def _hint_wrapped(text: str, width: int = 95) -> Gtk.Label:
    return _hint(text, width)


def computer_name_text(name: str) -> str:
    """Wie der Gerätename auf dem Gerät ankommt (Windows: max. 15 Zeichen, nur A–Z, 0–9, -)."""
    win = winunattend.computer_name(name) or "(ungültig)"
    return f"Windows: {win}" + ("" if win == name else " (gekürzt/angepasst)")


ALL_LABEL = "Alle – Ordner Software auf dem Gerät wird ganz ersetzt"
ALL_HINT = "Alle Einträge angehakt – gilt als „Alle“: Ordner Software auf dem Gerät wird ganz ersetzt."
READING_HINT = "wird vom NAS gelesen …"
PROJECTS_EMPTY = "keine – Projektordner unter NAS: /Verteilen/Content anlegen"
SOFTWARE_EMPTY ="keine – Unterordner oder Dateien unter NAS: /Verteilen/Software ablegen (Reiter Dateien)"


class SoftwareEntryChooser(Gtk.Box):
    """Einträge unter Verteilen/Software zum Anhaken (Ordner und einzelne Dateien) mit Häkchen „Alle“.

    „Alle“ = der ganze Ordner, auch später hinzugekommene Einträge (gespeichert als software=True ohne Liste – so
    verhält sich auch die alte Einstellung „Software“); das Gerät ersetzt dann Desktop\\Software ganz. Sind
    alle Einträge einzeln angehakt, gilt das ebenfalls als „Alle“. Gespeicherte Einträge, die auf dem NAS fehlen,
    bleiben sichtbar."""

    def __init__(self, on_change, flow: bool = False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.on_change = on_change
        self._updating = False
        self.names: list[str] = []
        self.all = Gtk.CheckButton(label=ALL_LABEL)
        self.all.set_tooltip_text("Ganzen Ordner Software senden, auch später hinzugekommene Einträge; der Ordner "
                                  "auf dem Gerät wird ganz ersetzt (Einträge, die es auf dem NAS nicht mehr gibt, "
                                  "verschwinden). Einzelne Einträge ersetzen nur sich selbst.")
        self.all.connect("toggled", lambda _c: self._all_toggled())
        self.pack_start(self.all, False, False, 0)
        self.hint = _hint(ALL_HINT)
        self.hint.set_no_show_all(True)
        self.pack_start(self.hint, False, False, 0)
        if flow:
            self.list = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4)
        else:
            self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.list.set_margin_start(16)
        self.pack_start(self.list, False, False, 0)
        self.checks: dict[str, Gtk.CheckButton] = {}

    def load(self, nas_root, software: bool = False, items: list[str] | None = None,
             names: list[str] | None = None, reading: bool = False) -> None:
        """names: schon gelesene Einträge (Ordner senden liest im Hintergrund); None = selbst lesen.
        reading: NAS wird noch gelesen – nur die gespeicherten Einträge zeigen, ohne „fehlt“-Markierung."""
        self._updating = True
        try:
            for child in self.list.get_children():
                self.list.remove(child)
            if reading:
                names = []
            elif names is None:
                names = distribute.software_entries(nas_root) if nas_root else []
            self.names = names
            saved = [i for i in items or [] if i not in names]
            self.checks = {}
            for name in names + saved:
                missing = name not in names and not reading
                check = Gtk.CheckButton(label=f"{name} (fehlt auf dem NAS)" if missing else name,
                                        active=name in (items or []))
                check.connect("toggled", lambda _c: self._entry_toggled())
                self.checks[name] = check
                self.list.add(check)
            if reading:
                self.list.add(_hint(READING_HINT))
            elif not self.checks:
                self.list.add(_hint(SOFTWARE_EMPTY))
            self.all.set_active(software and not items)
            self._sync()
            self.list.show_all()
        finally:
            self._updating = False

    def _sync(self) -> None:
        on = self.all.get_active()
        for check in self.checks.values():
            if on:
                check.set_active(True)
            check.set_sensitive(not on)
        self._sync_hint()

    def _sync_hint(self) -> None:
        """Alle Einträge einzeln angehakt (ohne „Alle“) – Hinweis, dass das wie „Alle“ wirkt."""
        self.hint.set_visible(not self.all.get_active() and self.selection() == (True, []))

    def _all_toggled(self) -> None:
        if self._updating:
            return
        self._updating = True
        try:
            self._sync()
            if not self.all.get_active():
                for check in self.checks.values():
                    check.set_active(False)
            self._sync_hint()
        finally:
            self._updating = False
        self.on_change()

    def _entry_toggled(self) -> None:
        if not self._updating:
            self._sync_hint()
            self.on_change()

    def selection(self) -> tuple[bool, list[str]]:
        """(software, software_items) wie in den Einstellungen: (True, []) = alle (ganzer Ordner) – auch wenn
        alle Einträge einzeln angehakt sind."""
        chosen = [n for n, c in self.checks.items() if c.get_active()]
        return distribute.software_choice(self.names, self.all.get_active(), chosen)


class AutomationTab(Gtk.Box):
    def __init__(self, main: "MainWindow", dev: devices.Device):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=8)
        self.main, self.dev = main, dev
        self._updating = False
        self._reload_token = 0      # nur das Ergebnis des jüngsten Lesens vom NAS zählt
        self._destroyed = False
        self.connect("destroy", lambda _w: setattr(self, "_destroyed", True))

        top = Gtk.Box(spacing=10)
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.connect("notify::active", lambda *_a: self._changed())
        top.pack_start(self.switch, False, False, 0)
        lbl = Gtk.Label(xalign=0)
        lbl.set_markup("<b>Automatisierung</b>")
        top.pack_start(lbl, False, False, 0)
        self.state = Gtk.Label(xalign=0, wrap=True)
        top.pack_start(self.state, True, True, 0)
        self.btn_cancel = Gtk.Button(label="Abbrechen")
        self.btn_cancel.get_style_context().add_class("destructive-action")
        self.btn_cancel.connect("clicked", lambda _b: self.main.automation.cancel(self.dev.id))
        top.pack_end(self.btn_cancel, False, False, 0)
        self.pack_start(top, False, False, 0)
        self.pack_start(_hint(HINT), False, False, 0)
        self.rearm = Gtk.CheckButton(label="Nach 3 Tagen wieder einschalten")
        self._wire("toggled", self.rearm)
        self.pack_start(self.rearm, False, False, 0)
        # nur VMs: Snapshot der Disk direkt vor dem Auftrag
        self.snapshot = Gtk.CheckButton(label="Vorher Snapshot", no_show_all=not dev.is_vm)
        self.snapshot.set_tooltip_text("Direkt vor dem Start einen Snapshot der Disk der VM erstellen (Reiter "
                                       "„Snapshots“) – damit lässt sich der Stand davor in Sekunden zurückholen. "
                                       "Schlägt der Snapshot fehl, startet die Automatisierung nicht.")
        self._wire("toggled", self.snapshot)
        self.pack_start(self.snapshot, False, False, 0)

        # Vorlagen
        row = Gtk.Box(spacing=6)
        row.pack_start(Gtk.Label(label="Vorlage", xalign=0), False, False, 0)
        self.template = Gtk.ComboBoxText()
        row.pack_start(self.template, True, True, 0)
        for label, handler in (("Anwenden", self._apply_template), ("Als Vorlage speichern …", self._save_template),
                               ("Löschen", self._delete_template)):
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda _b, h=handler: h())
            row.pack_start(b, False, False, 0)
        self.pack_start(row, False, False, 0)

        grid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=12)
        s1 = numbered_section(grid, "1", "Backup", "Option")
        self.backup = Gtk.CheckButton(label="Vorher sichern, bevor das Image zurückgespielt wird")
        self._wire("toggled", self.backup)
        s1.pack_start(self.backup, False, False, 0)
        self.backup_files = Gtk.RadioButton(label="Benutzerdaten aller Benutzer auf der Zieldisk (Desktop, Dokumente, "
                                                  "Bilder … wie „Backup erstellen“, "
                                                  f"{automation.ONEDRIVE_TEXT}) – schnell, klein")
        self.backup_files.set_tooltip_text(backups.ONEDRIVE_HINT)
        self.backup_image = Gtk.RadioButton(label="Ganze Disk als Disk-Image aufs NAS (wie „Disk-Image erstellen“) – "
                                                  "alles, dauert länger", group=self.backup_files)
        self.backup_choice = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin_start=24)
        for b in (self.backup_files, self.backup_image):
            b.connect("toggled", lambda b: b.get_active() and self._changed())
            self.backup_choice.pack_start(b, False, False, 0)
        s1.pack_start(self.backup_choice, False, False, 0)

        s2 = numbered_section(grid, "2", "Image zurückspielen")
        r = Gtk.Box(spacing=8)
        self.mode_master = Gtk.RadioButton(label="Master-Image")
        self.mode_own = Gtk.RadioButton(label="Eigenes Image", group=self.mode_master)
        for b in (self.mode_master, self.mode_own):
            b.connect("toggled", lambda b: b.get_active() and self._mode_changed())
            r.pack_start(b, False, False, 0)
        s2.pack_start(r, False, False, 0)
        self.image = Gtk.ComboBoxText()
        self._wire("changed", self.image)
        s2.pack_start(self.image, False, False, 0)
        self.image_warning = Gtk.Label(xalign=0, wrap=True, no_show_all=True)   # letzte Prüfung: beschädigt
        s2.pack_start(self.image_warning, False, False, 0)
        self.adapt = Gtk.CheckButton(label="Ist die Zieldisk kleiner als das Image: Image dafür anpassen "
                                           "(neues Image, Original bleibt – dauert länger)")
        self._wire("toggled", self.adapt)
        s2.pack_start(self.adapt, False, False, 0)
        r = Gtk.Box(spacing=8)
        r.pack_start(Gtk.Label(label="Zieldisk", xalign=0), False, False, 0)
        self.disk = Gtk.ComboBoxText(hexpand=True)
        self._wire("changed", self.disk)
        r.pack_start(self.disk, True, True, 0)
        s2.pack_start(r, False, False, 0)
        s2.pack_start(_hint("Die Zieldisk wird über ihre Seriennummer erkannt. Steckt eine andere Disk im Gerät, "
                            "bricht die Automatisierung ab – es wird nichts gelöscht. Das Image wird vor dem "
                            "Schreiben vollständig geprüft."), False, False, 0)

        s3 = numbered_section(grid, "3", "Anpassen", "läuft immer")
        self.custom_text = Gtk.Label(xalign=0, wrap=True, selectable=True)
        s3.pack_start(self.custom_text, False, False, 0)
        self.swiss = Gtk.CheckButton(label="Region Schweiz: Formate de-CH, Tastatur Schweiz, Zeitzone Zürich")
        self._wire("toggled", self.swiss)
        s3.pack_start(self.swiss, False, False, 0)
        r = Gtk.Box(spacing=8)
        r.pack_start(Gtk.Label(label=winunattend.LOCAL_ACCOUNT_LABEL, xalign=0), False, False, 0)
        self.account = Gtk.Entry(placeholder_text="leer = Windows fragt beim ersten Start", width_chars=30)
        self._wire("changed", self.account)
        r.pack_start(self.account, False, False, 0)
        r.pack_start(_hint("Passwort beim ersten Anmelden setzen (wird nirgends gespeichert)"), False, False, 0)
        s3.pack_start(r, False, False, 0)
        s3.pack_start(_hint_wrapped(winunattend.LOCAL_ACCOUNT_HINT_EMPTY), False, False, 0)
        self.copy_profile = Gtk.CheckButton(label=winunattend.COPY_PROFILE_LABEL)
        self.copy_profile.set_tooltip_text(winunattend.COPY_PROFILE_TOOLTIP)
        self._wire("toggled", self.copy_profile)
        s3.pack_start(self.copy_profile, False, False, 0)
        # Software installieren – beim ersten Start nach der Ersteinrichtung (gleiche Liste wie im Dialog)
        from okula_recovery.software_ui import SoftwareChooser
        self.install_software = SoftwareChooser(on_change=self._changed, height=110)
        s3.pack_start(self.install_software, False, False, 0)
        # Windows anpassen – nach der Software beim ersten Start (wie „Windows anpassen …“)
        self.tweak = TweakChooser(on_change=self._changed, device_name=dev.name)
        s3.pack_start(self.tweak, False, False, 0)

        s4 = numbered_section(grid, "4", "Ordner senden", "Option – auf den Desktop für alle Benutzer, ersetzt "
                                                         "vorhandene Einträge gleichen Namens")
        s4.pack_start(Gtk.Label(label=f"{distribute.SOFTWARE}:", xalign=0), False, False, 0)
        self.software = SoftwareEntryChooser(on_change=self._changed, flow=True)
        s4.pack_start(self.software, False, False, 0)
        self.testfiles = Gtk.CheckButton(label=distribute.TESTFILES)
        self._wire("toggled", self.testfiles)
        s4.pack_start(self.testfiles, False, False, 0)
        s4.pack_start(Gtk.Label(label="Content-Projekte:", xalign=0), False, False, 0)
        self.projects_box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4)
        s4.pack_start(self.projects_box, False, False, 0)
        self.project_checks: dict[str, Gtk.CheckButton] = {}

        s5 = numbered_section(grid, "5", "Abschluss")
        self.finish = Gtk.ComboBoxText()
        for key, label in (("reboot", "Neustart (startet danach Windows)"), ("poweroff", "Herunterfahren"),
                           ("none", "Nichts – Gerät bleibt im Agent")):
            self.finish.append(key, label)
        self._wire("changed", self.finish)
        s5.pack_start(self.finish, False, False, 0)

        self.problems = Gtk.Label(xalign=0, wrap=True)
        self.problems.get_style_context().add_class("status-fail")
        grid.pack_start(self.problems, False, False, 0)
        self.error = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.error.get_style_context().add_class("status-fail")
        grid.pack_start(self.error, False, False, 0)
        self.pack_start(scrolled(grid), True, True, 0)
        self.reload()

    # ---------- Füllen ----------

    def _images(self, master: bool) -> list:
        return [i for i in self.main.restorable_images(self.dev) if i.master or not master]

    def _fill_images(self, s: automation.Settings) -> None:
        self.image.remove_all()
        root = self.main.root_for(self.dev)
        for img in self._images(s.image_mode == "master"):
            rel = str(img.path.relative_to(root)) if root else str(img.path)
            broken = (img.check or {}).get("status") == imagecheck.BROKEN
            self.image.append(rel, f"{'★ ' if img.master else ''}{img.name} – {img.kind} – "
                                   + fmt.date(img.mtime) + (" – ✖ beschädigt" if broken else ""))
        if s.image and not self.image.set_active_id(s.image):
            self.image.append(s.image, f"{s.image} (nicht gefunden)")
            self.image.set_active_id(s.image)

    def reload(self) -> None:
        """Alles aus den gespeicherten Einstellungen neu aufbauen."""
        self._updating = True
        try:
            s = automation.settings(self.dev)
            self.switch.set_active(s.enabled)
            self.rearm.set_active(s.rearm)
            self.snapshot.set_active(s.snapshot)
            self.template.remove_all()
            for name in sorted(automation.load_templates(), key=str.lower):
                self.template.append(name, name)
            if s.template:
                self.template.set_active_id(s.template)
            self.backup.set_active(s.backup)
            (self.backup_image if s.backup_mode == "image" else self.backup_files).set_active(True)
            (self.mode_master if s.image_mode == "master" else self.mode_own).set_active(True)
            self._fill_images(s)
            self.adapt.set_active(s.adapt_smaller)
            self.disk.remove_all()
            allowed, locked = devices.target_disks(self.dev, self.dev.inventory.get("disks") or [])
            for d in allowed:
                self.disk.append(automation.disk_key(d), automation.disk_label(d))
            if s.disk_key and any(automation.disk_key(d) == s.disk_key for d in locked):
                self.disk.append(s.disk_key, f"🔒 {s.disk_label or s.disk_key} (geschützt – andere wählen)")
                self.disk.set_active_id(s.disk_key)
            elif s.disk_key and not self.disk.set_active_id(s.disk_key):
                self.disk.append(s.disk_key, f"{s.disk_label or s.disk_key} (zuletzt nicht gemeldet)")
                self.disk.set_active_id(s.disk_key)
            self.swiss.set_active(s.swiss)
            self.account.set_text(s.account)
            self.copy_profile.set_active(s.copy_profile)
            self.install_software.load(self.main.root_for(self.dev), s.install_software)
            self.tweak.load(s.tweak)
            self.testfiles.set_active(s.testfiles)
            self.finish.set_active_id(s.finish)
            # Software und Projekte liegen auf dem NAS: erst die gespeicherte Auswahl zeigen, dann im Hintergrund lesen
            root = self.main.root_for(self.dev)
            self.software.load(root, s.software, s.software_items, reading=bool(root))
            self._fill_projects(s.projects, None if root else [])
        finally:
            self._updating = False
        if root:
            self._reload_token += 1
            token = self._reload_token
            run_async(lambda: (distribute.software_entries(root), distribute.projects(root)),
                      lambda result: self._nas_read(token, result))
        self.refresh()

    def _fill_projects(self, saved: list[str], names: list[str] | None) -> None:
        """names None: NAS wird noch gelesen – nur gespeicherte Projekte, ohne „fehlt“-Markierung."""
        for child in self.projects_box.get_children():
            self.projects_box.remove(child)
        self.project_checks = {}
        found = names or []
        for name in sorted(set(found) | set(saved), key=str.lower):
            missing = names is not None and name not in found
            check = Gtk.CheckButton(label=f"{name} (fehlt auf dem NAS)" if missing else name, active=name in saved)
            check.connect("toggled", lambda _c: self._changed())
            self.project_checks[name] = check
            self.projects_box.add(check)
        if names is None:
            self.projects_box.add(_hint(READING_HINT))
        elif not self.project_checks:
            self.projects_box.add(_hint(PROJECTS_EMPTY))
        self.projects_box.show_all()

    def _nas_read(self, token: int, result) -> None:
        """Gelesene Software und Projekte übernehmen – verworfen, wenn der Reiter weg ist oder neu geladen wurde.
        Gilt die aktuell gespeicherte Auswahl, damit Änderungen während des Lesens nicht verloren gehen."""
        if token != self._reload_token or self._destroyed:
            return
        if isinstance(result, Exception):
            result = ([], [])
        entries, projects = result
        s = automation.settings(self.dev)
        self._updating = True
        try:
            self.software.load(self.main.root_for(self.dev), s.software, s.software_items, names=entries)
            self._fill_projects(s.projects, projects)
        finally:
            self._updating = False
        self.refresh()

    def refresh(self) -> None:
        """Status, Hinweise und Knöpfe (bei jedem Ereignis der Automatisierung)."""
        s = automation.settings(self.dev)
        run = self.main.automation.run(self.dev.id)
        text = self.main.automation.text(self.dev) or ("ein – wartet, bis das Gerät im LAN auftaucht" if s.enabled
                                                       else "aus")
        if run is not None and run.phase == "running" and run.job is not None:
            text = f"läuft – {run.job.label} {run.job.shown_fraction * 100:.0f} %"
        self.state.set_text(text)
        self.btn_cancel.set_visible(run is not None and run.active)
        self.backup_choice.set_sensitive(s.backup)
        paused = self.main.cfg.automation_paused   # roter Stopp-Knopf: Schalter ausgegraut
        self.switch.set_sensitive(not paused)
        self.switch.set_tooltip_text("Automatisierung ist pausiert (roter Stopp-Knopf in der Geräteliste)"
                                     if paused else None)
        if self.switch.get_active() != s.enabled:
            self._updating = True
            self.switch.set_active(s.enabled)
            self._updating = False
        key, origin = self.dev.windows_key
        key_text = f"{devices.mask_key(key)} ({origin})" if key else "keiner – Windows aktiviert sich über die " \
                                                                    "digitale Lizenz"
        self.custom_text.set_text(
            f"Gerätename „{self.dev.name}“ → {computer_name_text(self.dev.name)} · Linux: "
            f"{linuxsetup.hostname(self.dev.name)}\nWindows-Schlüssel: {key_text}\n"
            "Nur bei Master-Images (mit Sysprep). Name ändern: Gerät oben umbenennen.")
        missing = self.main.automation.problems(self.dev, s)     # NAS-Teil aus dem Hintergrund
        self.problems.set_text(("Noch nötig: " + " · ".join(missing)) if missing else "")
        root = self.main.root_for(self.dev)
        chosen = next((i for i in self.main.restorable_images(self.dev)
                       if root and s.image and str(i.path) == str(Path(root) / s.image)), None)
        warning = imagecheck.warning(chosen.check) if chosen else ""
        self.image_warning.set_markup(f'<span foreground="#c62828"><b>{GLib.markup_escape_text(warning)}</b></span>'
                                      if warning else "")
        self.image_warning.set_visible(bool(warning))
        self.error.set_text(f"Letzter Fehler: {s.last_error}" if s.last_error else "")

    # ---------- Ändern ----------

    def _mode_changed(self) -> None:
        if self._updating:
            return
        s = self._collect()
        self._updating = True
        try:
            self._fill_images(s)
        finally:
            self._updating = False
        self._changed()

    def _collect(self) -> automation.Settings:
        s = automation.settings(self.dev)
        s.enabled = self.switch.get_active()
        s.rearm = self.rearm.get_active()
        s.snapshot = self.snapshot.get_active()
        s.backup = self.backup.get_active()
        s.backup_mode = "image" if self.backup_image.get_active() else "files"
        s.image_mode = "master" if self.mode_master.get_active() else "own"
        s.image = self.image.get_active_id() or ""
        s.adapt_smaller = self.adapt.get_active()
        key = self.disk.get_active_id() or ""
        if key != s.disk_key:
            disk = automation.find_disk(self.dev.inventory.get("disks") or [], key)
            s.disk_key, s.disk_label = key, automation.disk_label(disk) if disk else s.disk_label
        s.swiss = self.swiss.get_active()
        s.account = self.account.get_text().strip()
        s.copy_profile = self.copy_profile.get_active()
        if self.install_software.loaded:          # sonst gespeicherte Auswahl behalten (Ordner wird noch gelesen)
            s.install_software = self.install_software.selected()
        s.tweak = self.tweak.selection()
        s.software, s.software_items = self.software.selection()
        s.testfiles = self.testfiles.get_active()
        s.projects = [n for n, c in self.project_checks.items() if c.get_active()]
        s.finish = self.finish.get_active_id() or "reboot"
        return s

    def _wire(self, signal: str, *widgets) -> None:
        """Jede Änderung der Widgets meldet sich bei `_changed`."""
        for w in widgets:
            w.connect(signal, lambda *_a: self._changed())

    def _changed(self) -> None:
        if self._updating:
            return
        s = self._collect()
        if s.enabled and not automation.settings(self.dev).enabled:
            # von Hand eingeschaltet: erst vollständig, dann Rückfrage – sonst bleibt alles aus
            missing = self.main.automation.problems(self.dev, s)     # NAS-Teil aus dem Hintergrund
            if missing:
                confirm_error(self.get_toplevel(), "Automatisierung noch nicht eingerichtet:\n· " + "\n· ".join(missing))
            if missing or not self.main.confirm_automation(self.dev, s, self.get_toplevel()):
                self._updating = True
                self.switch.set_active(False)
                self._updating = False
                self.refresh()
                return
            s.done_at = ""  # von Hand eingeschaltet: Wartezeit bis zum Wieder-Einschalten vergessen
        self.main.save_automation(self.dev, s)
        self.refresh()

    def _apply_template(self) -> None:
        name = self.template.get_active_id()
        if not name:
            return
        try:
            s = automation.apply_template(self._collect(), name)
        except automation.AutomationError as e:
            confirm_error(self.get_toplevel(), str(e))
            return
        self.main.save_automation(self.dev, s)
        self.reload()

    def _save_template(self) -> None:
        name = ask_text(self.get_toplevel(), "Als Vorlage speichern", "Name der Vorlage (z. B. Schulungs-PC):",
                        self.template.get_active_id() or "")
        if not name:
            return
        try:
            automation.save_template(name, self._collect())
        except automation.AutomationError as e:
            confirm_error(self.get_toplevel(), str(e))
            return
        s = self._collect()
        s.template = name.strip()
        self.main.save_automation(self.dev, s)
        self.reload()

    def _delete_template(self) -> None:
        name = self.template.get_active_id()
        if name and confirm(self.get_toplevel(), f"Vorlage „{name}“ löschen?",
                            "Geräte, die sie verwendet haben, behalten ihre Einstellungen.", ok_label="Löschen"):
            automation.delete_template(name)
            self.reload()


READING = "wird gelesen …"
NO_PROJECTS = "Keine Projekte – Ordner unter NAS: /Verteilen/Content anlegen (Reiter Dateien)"


class SendFoldersDialog(Gtk.Dialog):
    """Ordner senden: Software-Einträge, Test Files und Content-Projekte auf den öffentlichen Desktop des Geräts.

    Die Auswahl liest der Dialog im Hintergrund (distribute.listing, legt fehlende Ordner an); bis dahin steht
    „wird gelesen …“, Senden ist gesperrt. Ist das NAS nicht nutzbar: Meldung, Dialog schliesst (Abbrechen)."""

    def __init__(self, parent: Gtk.Window, nas_root: str, device_name: str, preset: str = ""):
        super().__init__(title="Ordner senden", transient_for=parent, modal=True)
        self.set_default_size(520, -1)
        self.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.btn = self.add_button("Senden", Gtk.ResponseType.OK)
        self.btn.get_style_context().add_class("suggested-action")
        self.btn.set_sensitive(False)
        self.loaded = False
        self.closed = False
        self.connect("destroy", lambda _w: setattr(self, "closed", True))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        head = Gtk.Label(xalign=0, wrap=True)
        head.set_markup(f"Auf den Desktop von <b>{GLib.markup_escape_text(device_name)}</b> (für alle Benutzer). "
                        "Vorhandene Einträge gleichen Namens werden ersetzt, andere bleiben – bei Software "
                        "<i>Alle</i> wird der ganze Ordner Software ersetzt.")
        box.pack_start(head, False, False, 0)
        # Software wie Content – Ordner und Dateien einzeln, „Alle“ hakt alles an
        box.pack_start(Gtk.Label(label=f"{distribute.SOFTWARE} – Einträge wählen:", xalign=0), False, False, 0)
        self.software = SoftwareEntryChooser(on_change=self._update)
        self.software.all.set_sensitive(False)
        self.software.list.add(_hint(READING))
        self.sw_scroll = scrolled(self.software)
        self.sw_scroll.set_min_content_height(56)
        box.pack_start(self.sw_scroll, True, True, 0)
        self.testfiles = Gtk.CheckButton(label=distribute.TESTFILES, active=preset == "testfiles")
        self.testfiles.connect("toggled", lambda _c: self._update())
        box.pack_start(self.testfiles, False, False, 0)
        box.pack_start(Gtk.Label(label="Content – Projekte wählen:", xalign=0), False, False, 0)
        self.checks: dict[str, Gtk.CheckButton] = {}
        self.inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_start=16)
        self.inner.pack_start(_hint(READING), False, False, 0)
        self.projects_scroll = scrolled(self.inner)
        self.projects_scroll.set_min_content_height(28)
        box.pack_start(self.projects_scroll, True, True, 0)
        box.pack_start(_hint("Das Gerät muss mit dem Agent laufen; Windows vollständig heruntergefahren "
                             "(kein Schnellstart/Ruhezustand)."), False, False, 0)
        self.get_content_area().add(box)
        self.show_all()
        self._update()
        run_async(lambda: distribute.listing(nas_root), self._listed)

    def _listed(self, result) -> None:
        if self.closed:
            return
        if isinstance(result, Exception):
            detail = getattr(result, "strerror", None) or result
            confirm_error(self, f"Ordner „{distribute.DIST_DIR}“ auf dem NAS nicht nutzbar: {detail}")
            self.response(Gtk.ResponseType.CANCEL)
            return
        self.software.all.set_sensitive(True)
        self.software.load(None, names=result.software)
        self.sw_scroll.set_min_content_height(min(220, 28 * (1 + max(1, len(self.software.checks)))))
        for child in self.inner.get_children():
            self.inner.remove(child)
        for name in result.projects:
            c = Gtk.CheckButton(label=name)
            c.connect("toggled", lambda _c: self._update())
            self.checks[name] = c
            self.inner.pack_start(c, False, False, 0)
        if not result.projects:
            self.inner.pack_start(_hint(NO_PROJECTS), False, False, 0)
        self.inner.show_all()
        self.projects_scroll.set_min_content_height(min(260, 28 * max(1, len(result.projects))))
        self.loaded = True
        self._update()

    def items(self) -> list[str]:
        software, entries = self.software.selection()
        return distribute.items_for(software, self.testfiles.get_active(),
                                    [n for n, c in self.checks.items() if c.get_active()], entries)

    def _update(self) -> None:
        if hasattr(self, "inner"):
            self.btn.set_sensitive(getattr(self, "loaded", False) and bool(self.items()))


class WindowsTweakDialog(Gtk.Dialog):
    """Windows anpassen: Vorlage, Häkchen je Gruppe, automatische Anmeldung – Senden legt ein Startskript ab.
    choose: nur auswählen („Übernehmen“) für OS installieren, Danach anpassen und Automatisierung – ohne
    automatische Anmeldung (kein Passwort beim Aufsetzen)."""

    def __init__(self, parent: Gtk.Window, device_name: str, choose: bool = False, selected=None,
                 template: str = wintweaks.NO_TEMPLATE, letters: str = ""):
        super().__init__(title="Windows anpassen", transient_for=parent, modal=True)
        self.choose = choose
        self.set_default_size(700, 760)
        self.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.btn = self.add_button("Übernehmen" if choose else "Senden", Gtk.ResponseType.OK)
        self.btn.get_style_context().add_class("suggested-action")
        self.template = wintweaks.NO_TEMPLATE
        self._applying = False
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        head = Gtk.Label(xalign=0, wrap=True)
        if choose:
            head.set_markup(f"Auswahl für <b>{GLib.markup_escape_text(device_name)}</b> – wird beim Aufsetzen "
                            "mitgegeben und vor der ersten Anmeldung umgesetzt (als SYSTEM). Automatische Anmeldung "
                            "nur über „Windows anpassen …“ am Gerät.")
        else:
            head.set_markup(f"Einstellungen für <b>{GLib.markup_escape_text(device_name)}</b> – Windows setzt sie beim "
                            "nächsten Start selbst um (als SYSTEM); Startmenü, Widgets und Sperrbildschirm setzt der "
                            "Agent schon beim Senden.")
        box.pack_start(head, False, False, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(Gtk.Label(label="Vorlage", xalign=0), False, False, 0)
        self.combo = Gtk.ComboBoxText()
        for name in wintweaks.TEMPLATE_NAMES:
            self.combo.append(name, name)
        self.combo.set_active_id(wintweaks.NO_TEMPLATE)
        self.combo.set_tooltip_text("Setzt die Häkchen; danach lassen sich einzelne Häkchen ändern")
        self.combo.connect("changed", lambda c: self._apply_template(c.get_active_id()))
        row.pack_start(self.combo, False, False, 0)
        self.state = Gtk.Label(xalign=0)
        row.pack_start(self.state, False, False, 0)
        box.pack_start(row, False, False, 0)

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.checks: dict[str, Gtk.CheckButton] = {}
        for group, opts in wintweaks.by_group().items():
            frame = Gtk.Frame(label=group)
            fbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin=8)
            subs = [o for o in opts if o.sub]
            if subs:
                fbox.pack_start(Gtk.Label(label=subs[0].sub, xalign=0), False, False, 0)
                grid = Gtk.Grid(column_spacing=18, row_spacing=2, margin_start=16)
                for i, o in enumerate(subs):
                    grid.attach(self._check(o), i % 2, i // 2, 1, 1)
                fbox.pack_start(grid, False, False, 0)
            for o in opts:
                if not o.sub:
                    fbox.pack_start(self._check(o), False, False, 0)
            if group == "Anmeldung":
                fbox.pack_start(self._build_logon(), False, False, 0)
            if any(o.key == wintweaks.DRIVE_LETTERS for o in opts):
                fbox.pack_start(self._build_letters(letters), False, False, 0)
            frame.add(fbox)
            inner.pack_start(frame, False, False, 0)
        sw = scrolled(inner)
        sw.set_min_content_height(420)
        box.pack_start(sw, True, True, 0)
        self.why = Gtk.Label(xalign=0, wrap=True)
        self.why.get_style_context().add_class("status-fail")
        box.pack_start(self.why, False, False, 0)
        if choose:
            box.pack_start(_hint_wrapped("Wird mit dem Auftrag gesendet (OS installieren, Image zurückspielen, "
                                         f"Automatisierung). Protokoll am Gerät: {wintweaks.LOG_PATH}", 80),
                           False, False, 0)
        else:
            box.pack_start(_hint_wrapped(f"Wird beim nächsten Windows-Start umgesetzt. Protokoll: {wintweaks.LOG_PATH}",
                                         80), False, False, 0)
            box.pack_start(_hint_wrapped("Das Gerät muss mit dem Agent laufen; Windows vollständig heruntergefahren "
                                         "(kein Schnellstart/Ruhezustand). Erneut senden ersetzt Einstellungen, die "
                                         "noch nicht umgesetzt sind.", 80), False, False, 0)
        self.get_content_area().add(box)
        self.show_all()
        if choose:                         # beim Aufsetzen gibt es kein Passwort für die Anmeldung
            logon = self.checks[wintweaks.AUTOLOGON]
            logon.set_active(False)
            logon.set_sensitive(False)
            logon.set_tooltip_text(wintweaks.EMBED_AUTOLOGON_HINT)
            if template in wintweaks.TEMPLATES:
                self.combo.set_active_id(template)          # setzt die Häkchen der Vorlage …
            self.template = template if template in wintweaks.TEMPLATES else wintweaks.NO_TEMPLATE
            if selected is not None:                        # … danach die gespeicherte Auswahl
                self._applying = True
                for key, c in self.checks.items():
                    c.set_active(key in set(selected) and key not in wintweaks.EMBED_EXCLUDED)
                self._applying = False
        self._update()

    def _check(self, o: "wintweaks.Option") -> Gtk.CheckButton:
        c = Gtk.CheckButton(label=o.label)
        if o.tooltip:
            c.set_tooltip_text(o.tooltip)
        c.connect("toggled", lambda _c: self._update())
        self.checks[o.key] = c
        return c

    def _build_logon(self) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=8, row_spacing=4, margin_start=24)
        self.user = Gtk.Entry(width_chars=24, placeholder_text="z. B. Okula")
        self.password = Gtk.Entry(width_chars=24, visibility=False, input_purpose=Gtk.InputPurpose.PASSWORD)
        for i, (label, entry) in enumerate((("Benutzername", self.user), ("Passwort", self.password))):
            grid.attach(Gtk.Label(label=label, xalign=0), 0, i, 1, 1)
            grid.attach(entry, 1, i, 1, 1)
            entry.connect("changed", lambda _e: self._update())
        grid.attach(_hint_wrapped("Das Konto muss auf dem Gerät vorhanden sein. " + wintweaks.PASSWORD_HINT, 70),
                    0, 2, 2, 1)
        return grid

    def _build_letters(self, letters: str) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_start=24)
        self.letters_view = Gtk.TextView(accepts_tab=False, monospace=True)
        self.letters_view.set_tooltip_text("Je Zeile Bezeichnung=Buchstabe, z. B. Content=D (Buchstaben D–Z)")
        self.letters_view.get_buffer().set_text(letters)
        self.letters_view.get_buffer().connect("changed", lambda _b: self._update())
        frame = Gtk.Frame()
        frame.add(self.letters_view)
        frame.set_size_request(-1, 60)
        box.pack_start(frame, False, False, 0)
        box.pack_start(_hint_wrapped("Je Zeile Bezeichnung=Buchstabe (z. B. Content=D). Das Volume mit genau dieser "
                                     "Bezeichnung erhält den Buchstaben; belegt ihn ein anderes Volume (USB-Stick, "
                                     "DVD), erhält dieses den nächsten freien Buchstaben.", 70), False, False, 0)
        return box

    def letters(self) -> str:
        buf = self.letters_view.get_buffer()
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)

    def _apply_template(self, name: str | None) -> None:
        self.template = name or wintweaks.NO_TEMPLATE
        keys = wintweaks.embed_template_keys(self.template) if self.choose else wintweaks.template_keys(self.template)
        self._applying = True
        for key, c in self.checks.items():
            c.set_active(key in keys)
        self._applying = False
        self._update()

    def selected(self) -> set[str]:
        return {k for k, c in self.checks.items() if c.get_active()}

    def credentials(self) -> tuple[str, str]:
        return self.user.get_text().strip(), self.password.get_text()

    def _update(self) -> None:
        if self._applying:
            return
        sel = self.selected()
        label = wintweaks.choice_label(wintweaks.choice(self.template, sel, self.letters())) or "keine" \
            if self.choose else wintweaks.template_label(self.template, sel)
        self.state.set_text(f"Vorlage: {label}")
        on = wintweaks.AUTOLOGON in sel
        self.user.set_sensitive(on)
        self.password.set_sensitive(on)
        self.letters_view.set_sensitive(wintweaks.DRIVE_LETTERS in sel)
        problem = wintweaks.check(sel, *self.credentials(), self.letters())
        self.btn.set_sensitive(problem is None)
        self.why.set_text(problem if problem and sel else "")
        self.why.set_visible(bool(problem and sel))


class TweakChooser(Gtk.Box):
    """„Windows anpassen“ beim Aufsetzen mitgeben (OS installieren, Danach anpassen, Automatisierung) –
    Häkchen, Vorlage und „Einstellungen …“ (Dialog „Windows anpassen“ im Auswahlmodus, gleiche Optionen und Tooltips).
    selection() = wintweaks.choice ({"template", "keys"}) oder None."""

    TOOLTIP = ("Einstellungen wie „Windows anpassen …“ (Vorlage, danach einzeln änderbar unter „Einstellungen …“) "
               "– werden vor der ersten Anmeldung umgesetzt (als SYSTEM, nach der Software). Startmenü, Widgets, "
               "Sperrbildschirm und Microsoft-Benutzererfahrungen gelten schon ab dem ersten Start. Ohne automatische "
               "Anmeldung (kein Passwort beim Aufsetzen).")

    def __init__(self, on_change=None, device_name: str = ""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.on_change = on_change
        self.device_name = device_name
        self.keys: list[str] = []
        self.letters = ""
        self._loading = False
        row = Gtk.Box(spacing=8)
        self.check = Gtk.CheckButton(label="Windows anpassen")
        self.check.set_tooltip_text(self.TOOLTIP)
        self.check.connect("toggled", lambda _c: self._toggled())
        row.pack_start(self.check, False, False, 0)
        row.pack_start(Gtk.Label(label="Vorlage", xalign=0), False, False, 0)
        self.combo = Gtk.ComboBoxText()
        for name in wintweaks.TEMPLATES:
            self.combo.append(name, name)
        self.combo.append(wintweaks.NO_TEMPLATE, "eigene Auswahl")
        self.combo.set_active_id(wintweaks.EMBED_DEFAULT)
        self.combo.set_tooltip_text("Setzt die Häkchen der Vorlage; einzeln ändern unter „Einstellungen …“")
        self.combo.connect("changed", lambda _c: self._template_changed())
        row.pack_start(self.combo, False, False, 0)
        self.button = Gtk.Button(label="Einstellungen …")
        self.button.set_tooltip_text("Häkchen einzeln wählen (gleicher Dialog wie „Windows anpassen …“)")
        self.button.connect("clicked", lambda _b: self._edit())
        row.pack_start(self.button, False, False, 0)
        self.pack_start(row, False, False, 0)
        self.summary = _hint("")
        self.summary.set_margin_start(24)
        self.summary.set_no_show_all(True)          # leer = ausgeblendet (auch nach show_all des Fensters)
        self.pack_start(self.summary, False, False, 0)
        self.blocked = ""
        self._refresh()

    # ---------- Zustand ----------

    def load(self, data) -> None:
        """Gespeicherte Auswahl anzeigen (None/leer = aus)."""
        c = wintweaks.clean_choice(data)
        self._loading = True
        try:
            self.check.set_active(c is not None)
            self.keys = list(c["keys"]) if c else []
            self.letters = c.get("letters", "") if c else ""
            self.combo.set_active_id(c["template"] if c else wintweaks.EMBED_DEFAULT)
        finally:
            self._loading = False
        self._refresh()

    def selection(self) -> dict | None:
        if not self.check.get_active() or self.blocked:
            return None
        return wintweaks.choice(self.combo.get_active_id() or wintweaks.NO_TEMPLATE, self.keys, self.letters)

    def set_blocked(self, why: str) -> None:
        """Nicht wählbar (z. B. Master-Image im Audit-Modus) – Grund als Tooltip und Hinweis."""
        self.blocked = why or ""
        self._refresh()

    # ---------- Ändern ----------

    def _template_changed(self) -> None:
        if self._loading:
            return
        name = self.combo.get_active_id() or wintweaks.NO_TEMPLATE
        if name in wintweaks.TEMPLATES:
            self.keys = sorted(wintweaks.embed_template_keys(name), key=wintweaks.KEYS.index)
        self._changed()

    def _toggled(self) -> None:
        if self._loading:
            return
        if self.check.get_active() and not self.keys:
            self._template_changed()
            return
        self._changed()

    def _edit(self) -> None:
        dlg = WindowsTweakDialog(self.get_toplevel(), self.device_name or "das Gerät", choose=True,
                                 selected=self.keys, template=self.combo.get_active_id() or wintweaks.NO_TEMPLATE,
                                 letters=self.letters)
        ok = dlg.run() == Gtk.ResponseType.OK
        c = wintweaks.choice(dlg.template, dlg.selected(), dlg.letters())
        dlg.destroy()
        if not ok or c is None:
            return
        self._loading = True
        try:
            self.keys = list(c["keys"])
            self.letters = c.get("letters", "")
            self.combo.set_active_id(c["template"])
            self.check.set_active(True)
        finally:
            self._loading = False
        self._changed()

    def _changed(self) -> None:
        self._refresh()
        if self.on_change is not None:
            self.on_change()

    def _refresh(self) -> None:
        on = self.check.get_active() and not self.blocked
        self.check.set_sensitive(not self.blocked)
        self.check.set_tooltip_text(self.blocked or self.TOOLTIP)
        self.combo.set_sensitive(on)
        self.button.set_sensitive(on)
        if self.blocked:
            self.summary.set_text(self.blocked)
        elif on:
            self.summary.set_text(wintweaks.choice_summary(self.selection()) or "Keine Einstellung gewählt.")
        else:
            self.summary.set_text("")
        self.summary.set_visible(bool(self.summary.get_text()))


class SettingsDialog(Gtk.Dialog):
    """Datei → Einstellungen: Bandbreite, Automatisierung (gleichzeitig, Hauptschalter), Garantie-Abfrage."""

    def __init__(self, parent: Gtk.Window, cfg: config.Config):
        super().__init__(title="Einstellungen", transient_for=parent, modal=True)
        self.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.add_button("Speichern", Gtk.ResponseType.OK).get_style_context().add_class("suggested-action")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=14)
        box.pack_start(self._build_bandwidth(cfg.bandwidth), False, False, 0)
        frame = Gtk.Frame(label="Automatisierung")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=10)
        row = Gtk.Box(spacing=8)
        row.pack_start(Gtk.Label(label="Höchstens gleichzeitig", xalign=0), False, False, 0)
        self.max = Gtk.SpinButton.new_with_range(1, 10, 1)
        self.max.set_value(cfg.automation_max)
        row.pack_start(self.max, False, False, 0)
        row.pack_start(_hint("weitere Geräte warten in der Warteschlange (schont Netz und NAS)"), False, False, 0)
        inner.pack_start(row, False, False, 0)
        self.paused = Gtk.CheckButton(label="Alle Automatisierungen pausieren (Hauptschalter, z. B. bei Wartung "
                                            "am NAS)", active=cfg.automation_paused)
        inner.pack_start(self.paused, False, False, 0)
        frame.add(inner)
        box.pack_start(frame, False, False, 0)
        box.pack_start(self._build_warranty(), False, False, 0)
        box.pack_start(self._build_project(cfg.project_dir), False, False, 0)
        self.get_content_area().add(box)
        self.show_all()
        run_async(warranty.configured, self._show_keys)

    def _build_bandwidth(self, bw: bandwidth.Settings) -> Gtk.Widget:
        """Bandbreite: Grenze für alle Aufträge zusammen, optional nur im Zeitfenster."""
        frame = Gtk.Frame(label="Bandbreite")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=10)
        self.bw_on = Gtk.CheckButton(label="Bandbreite begrenzen", active=bw.enabled)
        inner.pack_start(self.bw_on, False, False, 0)
        self.bw_rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_start=24)
        row = Gtk.Box(spacing=8)
        row.pack_start(Gtk.Label(label="Höchstens", xalign=0), False, False, 0)
        self.bw_mbit = Gtk.SpinButton.new_with_range(bandwidth.MIN_MBIT, bandwidth.MAX_MBIT, 10)
        self.bw_mbit.set_value(bw.mbit)
        row.pack_start(self.bw_mbit, False, False, 0)
        row.pack_start(Gtk.Label(label="Mbit/s"), False, False, 0)
        self.bw_mbyte = _hint("")
        row.pack_start(self.bw_mbyte, False, False, 0)
        self.bw_rows.pack_start(row, False, False, 0)
        self.bw_window = Gtk.CheckButton(label="Nur in diesem Zeitfenster (ausserhalb unbegrenzt)", active=bw.window)
        self.bw_rows.pack_start(self.bw_window, False, False, 0)
        self.bw_times = Gtk.Box(spacing=8, margin_start=24)
        times = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)]
        self.bw_from, self.bw_to = Gtk.ComboBoxText(), Gtk.ComboBoxText()
        for combo, value in ((self.bw_from, bw.start), (self.bw_to, bw.end)):
            for t in sorted(set(times) | {value}):
                combo.append(t, t)
            combo.set_active_id(value)
        self.bw_times.pack_start(Gtk.Label(label="von"), False, False, 0)
        self.bw_times.pack_start(self.bw_from, False, False, 0)
        self.bw_times.pack_start(Gtk.Label(label="bis"), False, False, 0)
        self.bw_times.pack_start(self.bw_to, False, False, 0)
        days = Gtk.Box(margin_start=12)
        days.get_style_context().add_class("linked")
        self.bw_days = []
        for i, name in enumerate(bandwidth.DAY_NAMES):
            b = Gtk.ToggleButton(label=name, active=i in bw.days)
            b.get_style_context().add_class("bw-day")      # hell = begrenzt, dunkel = unbegrenzt (CSS in ui.py)
            b.set_tooltip_text("Hell: an diesem Tag begrenzt · dunkel: unbegrenzt")
            days.pack_start(b, False, False, 0)
            self.bw_days.append(b)
        self.bw_times.pack_start(days, False, False, 0)
        self.bw_rows.pack_start(self.bw_times, False, False, 0)
        self.bw_rows.pack_start(_hint_wrapped(
            "Ohne Zeitfenster gilt die Grenze immer. Bis = von heisst ganzer Tag; über Mitternacht "
            "(z. B. 22:00–06:00) zählt der Morgen zum Vortag."), False, False, 0)
        inner.pack_start(self.bw_rows, False, False, 0)
        inner.pack_start(_hint_wrapped(
            "Gilt für alle Aufträge zusammen (gerecht verteilt): Disk-Image, Zurückspielen, Datei-Backup, "
            "Ordner senden, OS installieren, Image anpassen auf dem Gerät – auch für das Demo-Gerät. "
            "Zugriffe des Servers auf das NAS (Reiter Dateien, Image prüfen) bleiben unbegrenzt. "
            "Änderungen wirken sofort, auch auf laufende Aufträge."), False, False, 0)
        frame.add(inner)
        self.bw_on.connect("toggled", lambda _b: self._bw_sensitive())
        self.bw_window.connect("toggled", lambda _b: self._bw_sensitive())
        self.bw_mbit.connect("value-changed", lambda _b: self._bw_mbyte())
        self._bw_sensitive()
        self._bw_mbyte()
        return frame

    def _bw_sensitive(self) -> None:
        self.bw_rows.set_sensitive(self.bw_on.get_active())
        self.bw_times.set_sensitive(self.bw_window.get_active())

    def _bw_mbyte(self) -> None:
        self.bw_mbyte.set_text("= " + bandwidth.fmt_mbyte(int(self.bw_mbit.get_value())))

    def bandwidth_settings(self) -> bandwidth.Settings:
        return bandwidth.clean({
            "enabled": self.bw_on.get_active(), "mbit": int(self.bw_mbit.get_value()),
            "window": self.bw_window.get_active(), "start": self.bw_from.get_active_id(),
            "end": self.bw_to.get_active_id(), "days": [i for i, b in enumerate(self.bw_days) if b.get_active()]})

    def _build_project(self, current: str) -> Gtk.Widget:
        """Projektübersicht: Ordner des Repos, aus dessen docs/ die Seite liest."""
        frame = Gtk.Frame(label="Projektübersicht")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=10)
        row = Gtk.Box(spacing=8)
        row.pack_start(Gtk.Label(label="Projektordner (Repo)", xalign=0), False, False, 0)
        self.project_entry = Gtk.Entry(text=current, width_chars=40,
                                       placeholder_text=str(projekt.default_project_dir()))
        row.pack_start(self.project_entry, True, True, 0)
        choose = Gtk.Button(label="Wählen …")
        choose.connect("clicked", lambda _b: self._choose_project())
        row.pack_start(choose, False, False, 0)
        inner.pack_start(row, False, False, 0)
        inner.pack_start(_hint_wrapped("Extras → Projektübersicht … liest die Doku aus dem Ordner docs dieses Repos "
                                       "(nach git pull sofort aktuell). Leer = Standard "
                                       f"{projekt.default_project_dir()}."), False, False, 0)
        frame.add(inner)
        return frame

    def _choose_project(self) -> None:
        dlg = Gtk.FileChooserDialog(title="Projektordner (Repo) wählen", transient_for=self,
                                    action=Gtk.FileChooserAction.SELECT_FOLDER)
        dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Wählen", Gtk.ResponseType.OK)
        start = projekt.project_dir(self.project_entry.get_text())
        if start.is_dir():
            dlg.set_current_folder(str(start))
        if dlg.run() == Gtk.ResponseType.OK and dlg.get_filename():
            self.project_entry.set_text(dlg.get_filename())
        dlg.destroy()

    def project_dir(self) -> str:
        """Leer bzw. Standardordner = "" (Standard folgt dem Benutzer)."""
        text = self.project_entry.get_text().strip()
        return "" if not text or projekt.project_dir(text) == projekt.default_project_dir() else text

    def _build_warranty(self) -> Gtk.Widget:
        """Schlüssel für Dell/HP: werden nur an den Root-Helfer gegeben (root-lesbar), nie angezeigt."""
        frame = Gtk.Frame(label="Garantie-Abfrage")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=10)
        inner.pack_start(_hint_wrapped("Fragt die Garantie per Seriennummer beim Hersteller ab (Gerätefenster → Übersicht). "
                               "Schlüssel liegen nur für root lesbar in /etc/okula-recovery/warranty.cred – nie in "
                               "der Konfiguration oder im Export. Gespeicherte Schlüssel werden nicht angezeigt; "
                               "leer lassen = unverändert."), False, False, 0)
        grid = Gtk.Grid(column_spacing=8, row_spacing=6)
        self.key_entries: dict[str, tuple[Gtk.Entry, Gtk.Entry]] = {}
        self.key_state: dict[str, Gtk.Label] = {}
        self.key_delete: dict[str, Gtk.CheckButton] = {}
        labels = {"dell": ("Dell TechDirect", "Client-ID", "Client-Secret"),
                  "hp": ("HP Warranty API", "API-Key", "API-Secret")}
        for row, vendor in enumerate(warranty.KEY_VENDORS):
            title, id_label, secret_label = labels[vendor]
            grid.attach(Gtk.Label(label=title, xalign=0), 0, row, 1, 1)
            key_id = Gtk.Entry(placeholder_text=id_label, width_chars=22)
            secret = Gtk.Entry(placeholder_text=secret_label, width_chars=22, visibility=False)
            secret.set_input_purpose(Gtk.InputPurpose.PASSWORD)
            grid.attach(key_id, 1, row, 1, 1)
            grid.attach(secret, 2, row, 1, 1)
            state = Gtk.Label(label="wird geprüft …", xalign=0)
            state.get_style_context().add_class("status-idle")
            grid.attach(state, 3, row, 1, 1)
            delete = Gtk.CheckButton(label="löschen", no_show_all=True)
            grid.attach(delete, 4, row, 1, 1)
            self.key_entries[vendor], self.key_state[vendor], self.key_delete[vendor] = (key_id, secret), state, delete
        row = len(warranty.KEY_VENDORS)
        grid.attach(Gtk.Label(label="Lenovo", xalign=0), 0, row, 1, 1)
        grid.attach(_hint("öffentliche Abfrage, kein Schlüssel nötig"), 1, row, 3, 1)
        inner.pack_start(grid, False, False, 0)
        inner.pack_start(_hint_wrapped("Ohne Schlüssel oder ohne Internet: „Garantie bis“ im Gerätefenster von Hand "
                               "eintragen. Zugang: Dell über TechDirect (APIs → Warranty), HP über "
                               "developers.hp.com (HP Warranty API)."), False, False, 0)
        frame.add(inner)
        return frame

    def _show_keys(self, res) -> None:
        if isinstance(res, Exception):
            res = (set(), str(res))
        have, error = res
        for vendor, label in self.key_state.items():
            if error:
                label.set_text("unbekannt")
                label.set_tooltip_text(error)
            elif vendor in have:
                label.set_text("✔ gespeichert")
                self.key_delete[vendor].show()
            else:
                label.set_text("kein Schlüssel")
        return False

    def key_changes(self) -> list[tuple[str, str, str]]:
        """(Hersteller, ID, Secret) zum Speichern; ("…", "", "") = löschen. Unvollständige Eingaben zählen nicht."""
        changes = []
        for vendor, (key_id, secret) in self.key_entries.items():
            kid, sec = key_id.get_text().strip(), secret.get_text().strip()
            if kid and sec:
                changes.append((vendor, kid, sec))
            elif self.key_delete[vendor].get_active():
                changes.append((vendor, "", ""))
        return changes

    def values(self) -> tuple[int, bool]:
        return int(self.max.get_value()), self.paused.get_active()
