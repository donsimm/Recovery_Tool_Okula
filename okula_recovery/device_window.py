"""Gerätefenster (Doppelklick in der Geräteliste): alle Infos, Aufträge mit Log, Verlauf, Notizen, Aktionen."""

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from okula_recovery import (archive, bitlocker_keys, bootkeys, demostore, devices, imagecheck,  # noqa: E402
                            fmt, inventory, jobs, nas, pxelog, vm, warranty, win11)
from okula_recovery.bios_tab import BiosTab  # noqa: E402
from okula_recovery.hw_tab import HwTab  # noqa: E402
from okula_recovery.automation_tab import AutomationTab  # noqa: E402
from okula_recovery.snapshot_tab import SnapshotTab  # noqa: E402
from okula_recovery.uikit import (ask_text, confirm, confirm_error, esc, numbered_section, power_buttons,  # noqa: E402
                                  remember_columns, run_async, scrolled)
from okula_recovery.uikit import hint as hint_label  # noqa: E402

if TYPE_CHECKING:
    from okula_recovery.ui import MainWindow


GUEST_PING_EVERY = 30       # so oft fragt das Gerätefenster den Gastagent (Sekunden)
PXE_TICK = 5                # Sekunden zwischen den Netzwerkstart-Abfragen, solange der Reiter offen ist
PROTECT_LABEL = "Geschützt (nie als Ziel)"
PROTECTED_TIP = ("Geschützt: wird nie als Zieldisk angeboten (Zurückspielen, OS installieren, Automatisierung, "
                 "Fernsteuerung). Als Quelle (Disk-Image, Backup) bleibt sie wählbar.")


def table(columns: list[str], types: tuple, expand: int = 0) -> tuple[Gtk.TreeView, Gtk.ListStore]:
    store = Gtk.ListStore(*types)
    view = Gtk.TreeView(model=store)
    for i, title in enumerate(columns):
        cell = Gtk.CellRendererText()
        if i == expand:
            cell.set_property("ellipsize", Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(title, cell, text=i)
        col.set_resizable(True)
        col.set_expand(i == expand)
        view.append_column(col)
    return view, store



def platform_text(p: dict | None) -> str:
    """„TPM 2.0 · UEFI · Secure Boot an“ aus dem Inventar (älterer Agent: leer)."""
    if not isinstance(p, dict):
        return "unbekannt – Agent-Stick neu erstellen und Inventar neu einlesen"
    tpm = f"TPM {p['tpm']}" if p.get("tpm") else "kein TPM"
    boot = "UEFI" if p.get("uefi") else "BIOS-Modus (Legacy)"
    sb = {True: " · Secure Boot an", False: " · Secure Boot aus"}.get(p.get("secure_boot"), "")
    return f"{tpm} · {boot}{sb if p.get('uefi') else ''}"

def device_images(root, dev: devices.Device) -> list:
    """Disk-Images eines Geräts auf dem NAS (Metadaten source.device_id bzw. agent_id), neuestes zuerst.
    Für den Reiter Images und „VM mit dieser Hardware erstellen …“; läuft im Hintergrund (liest das NAS)."""
    mine = []
    for img in archive.scan(root).all_images():
        if img.kind != "Disk-Image":
            continue
        try:
            src = json.loads((img.path / nas.OKULA_META).read_text()).get("source") or {}
        except (OSError, ValueError):
            continue
        if src.get("device_id") == dev.id or (src.get("agent_id") and src["agent_id"] in dev.agent_ids):
            mine.append(img)
    return sorted(mine, key=lambda i: i.mtime, reverse=True)


class DeviceWindow(Gtk.Window):
    def __init__(self, main: "MainWindow", dev: devices.Device):
        super().__init__(title=f"Gerät – {dev.name}")
        self.set_transient_for(main)
        self.set_default_size(1000, 720)
        self.main = main
        self.dev = dev
        self.connect("delete-event", self._on_close)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        # Kopf: LED, Name (änderbar), Status
        head = Gtk.Box(spacing=10)
        self.led = Gtk.Image()
        head.pack_start(self.led, False, False, 0)
        self.name = Gtk.Entry(text=dev.name, width_chars=28)
        self.name.get_style_context().add_class("device-name")
        self.name.set_tooltip_text("Bezeichnung des Geräts – Enter speichert")
        self.name.connect("activate", lambda _e: self._save_name())
        self.name.connect("focus-out-event", lambda *_a: self._save_name())
        head.pack_start(self.name, False, False, 0)
        self.state = Gtk.Label(xalign=0)
        head.pack_start(self.state, True, True, 0)
        # Digitaler Zwilling: nicht für VMs und das Demo-Gerät
        self.btn_twin = None
        if not dev.is_vm and not demostore.is_demo_device(dev):
            self.btn_twin = Gtk.Button(label="VM mit dieser Hardware erstellen …")
            self.btn_twin.connect("clicked", lambda _b: main.vm_twin(self.dev))
            head.pack_end(self.btn_twin, False, False, 0)
        root.pack_start(head, False, False, 0)
        self.summary = Gtk.Label(xalign=0, selectable=True, wrap=True)
        root.pack_start(self.summary, False, False, 0)

        # Aktionen
        actions = Gtk.Box(spacing=6)
        self.buttons = {}
        for key, label, handler in (
                ("image", "Disk-Image erstellen …", lambda: main.start_image(self.dev)),
                ("restore", "Image zurückspielen …", lambda: main.start_restore(self.dev)),
                ("install", "OS installieren …", lambda: main.start_install(self.dev)),
                ("backup", "Backup erstellen …", lambda: main.start_backup(self.dev)),
                ("send", "Ordner senden …", lambda: main.on_send_folders(self.dev)),
                ("tweak", "Windows anpassen …", lambda: main.on_tweak_windows(self.dev)),
                ("software", "Software installieren …", lambda: main.on_install_software(self.dev)),
                ("inventory", "Inventar neu einlesen", lambda: main.refresh_inventory(self.dev))):
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda _b, h=handler: h())
            self.buttons[key] = b
        self.buttons["tweak"].set_tooltip_text("Einstellungen per Häkchen (Store-Apps, Updates, Energie, automatische "
                                               "Anmeldung …) – Windows setzt sie beim nächsten Start um")
        self.buttons["software"].set_tooltip_text("Programme aus der Software-Bibliothek – Windows installiert sie "
                                                  "beim nächsten Start still")
        for key in ("image", "restore", "install", "backup", "send", "tweak", "software", "inventory"):
            actions.pack_start(self.buttons[key], False, False, 0)
        # Neustart in Windows / in den Agent und Herunterfahren wie im Hauptfenster (rechts, abgesetzt)
        power = power_buttons(lambda action: main.power(self.dev, action), sensitive=True)
        self.power_buttons = power
        for b in reversed(power.values()):
            actions.pack_end(b, False, False, 0)
        root.pack_start(actions, False, False, 0)
        # Virtuelle Maschine: Einschalten, Bildschirm, Ausschalten … über libvirt (ersetzt Wake-on-LAN)
        self.vm_buttons: dict[str, Gtk.Button] = {}
        # Kennzeichen „Gastagent“ mit Antwort von guest-ping (im Hintergrund, alle GUEST_PING_EVERY s)
        self.guest_label: Gtk.Label | None = None
        self._guest_answer: bool | None = None
        self._guest_busy, self._guest_last, self._guest_timer = False, 0.0, 0
        if dev.is_vm:
            bar = Gtk.Box(spacing=6)
            title = Gtk.Label(xalign=0, margin_end=6)
            title.set_markup("<b>Virtuelle Maschine</b>")
            bar.pack_start(title, False, False, 0)
            self.guest_label = Gtk.Label(xalign=0, margin_end=6, no_show_all=True)
            self.guest_label.set_tooltip_text(vm.GUEST_AGENT_TIP)
            bar.pack_start(self.guest_label, False, False, 0)
            self._guest_timer = GLib.timeout_add_seconds(GUEST_PING_EVERY, self._guest_tick)
            self.connect("destroy", lambda *_a: self._guest_stop())
            for entry in main.vm_actions(dev):
                if entry is None or entry[0] in ("shutdown", "reboot-windows", "reboot-agent"):   # Knöpfe oben rechts
                    continue
                key, label = entry[0], entry[1]
                b = Gtk.Button(label=label)
                b.connect("clicked", lambda _b, k=key: self._vm_action(k))
                if key == "delete":
                    b.get_style_context().add_class("destructive-action")
                    bar.pack_end(b, False, False, 0)
                else:
                    bar.pack_start(b, False, False, 0)
                self.vm_buttons[key] = b
            root.pack_start(bar, False, False, 0)

        self.tabs = Gtk.Notebook()
        self.tabs.append_page(self._build_jobs(), Gtk.Label(label="Aufträge"))
        self.tabs.append_page(self._build_overview(), Gtk.Label(label="Übersicht"))
        # Spalten 9/10 unsichtbar: Tooltip und Index im Inventar (für Rechtsklick „Geschützt“)
        self.disk_view, self.disk_store = table(
            ["🔒", "Disk", "Modell", "Seriennummer", "Grösse", "Partitionen", "SMART", "Betriebsstunden",
             "Temperatur"], (str,) * 10 + (int,), expand=5)
        self.disk_view.set_tooltip_column(9)
        self.disk_view.connect("button-press-event", self._on_disk_button)
        remember_columns(self.disk_view, "geraet_disks", {"Partitionen": 220})
        self.tabs.append_page(scrolled(self.disk_view), Gtk.Label(label="Disks"))
        self.tabs.append_page(self._build_images(), Gtk.Label(label="Images"))
        self.tabs.append_page(self._build_backups(), Gtk.Label(label="Backups"))
        self.snapshot_tab: SnapshotTab | None = None
        if dev.is_vm:
            self.snapshot_tab = SnapshotTab(main, dev)
            snap_page = self.tabs.append_page(self.snapshot_tab, Gtk.Label(label="Snapshots"))
            self.tabs.connect("switch-page", lambda _n, _p, num: num == snap_page and self.load_snapshots())
        self.network_page = self.tabs.append_page(self._build_network(), Gtk.Label(label="Netzwerk"))
        self.bios_tab = BiosTab(main, dev)
        self.bios_page = self.tabs.append_page(self.bios_tab, Gtk.Label(label="BIOS"))
        self.hw_tab = HwTab(main, dev)
        self.tabs.append_page(self.hw_tab, Gtk.Label(label="Hardware-Test"))
        self.tabs.connect("switch-page", lambda _n, _p, num: num == self.network_page and self.refresh_pxe_log())
        self.tabs.connect("switch-page", lambda _n, _p, num: num == self.bios_page and self._bios_auto())
        self._pxe_timer = GLib.timeout_add_seconds(PXE_TICK, self._pxe_tick)   # nur solange der Reiter offen ist
        self.automation_tab = AutomationTab(main, dev)
        self.automation_page = self.tabs.append_page(self.automation_tab, Gtk.Label(label="Automatisierung"))
        self.history_view, self.history_store = table(["Zeit", "Ereignis", "Ergebnis"], (str, str, str), expand=1)
        remember_columns(self.history_view, "geraet_verlauf", {"Ereignis": 420})
        self.tabs.append_page(scrolled(self.history_view), Gtk.Label(label="Verlauf"))
        self.notes = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.notes.get_buffer().set_text(dev.notes)
        self.notes.connect("focus-out-event", lambda *_a: self._save_notes())
        self.tabs.append_page(scrolled(self.notes), Gtk.Label(label="Notizen"))
        root.pack_start(self.tabs, True, True, 0)
        self.add(root)

        self.refresh()
        self.refresh_jobs()
        self.load_images()
        self.load_snapshots()
        self.set_focus(self.tabs)  # Name nicht gleich markiert – Bearbeiten erst per Klick
        self.show_all()
        self.fit_overview()

    def load_snapshots(self) -> None:
        if self.snapshot_tab is not None:
            self.snapshot_tab.load()

    def _vm_action(self, key: str) -> None:
        for entry in self.main.vm_actions(self.dev):
            if entry is not None and entry[0] == key:
                entry[2]()
                return

    # ---------- Aufbau ----------

    def _build_jobs(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        # id, Auftrag, Status, Fortschritt (0–100), Detail, Start
        self.job_store = Gtk.ListStore(int, str, str, int, str, str, bool)   # …, Balken grün (False = rot)
        view = Gtk.TreeView(model=self.job_store)
        for i, title in ((1, "Auftrag"), (2, "Status")):
            col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=i)
            col.set_resizable(True)
            view.append_column(col)
        # Balken ohne Text (über der Farbgrenze schlecht lesbar), Prozent fett daneben
        col = Gtk.TreeViewColumn("Fortschritt")
        prog = Gtk.CellRendererProgress(text="")
        prog.set_fixed_size(120, -1)
        col.pack_start(prog, False)
        col.add_attribute(prog, "value", 3)
        col.add_attribute(prog, "sensitive", 6)   # nicht „sensitive“ = Fehler → roter Balken (CSS :disabled)
        info = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        col.pack_start(info, True)
        col.add_attribute(info, "markup", 4)
        col.set_expand(True)
        view.append_column(col)
        view.append_column(Gtk.TreeViewColumn("Start", Gtk.CellRendererText(), text=5))
        remember_columns(view, "geraet_auftraege", {"Fortschritt": 380})
        view.get_selection().connect("changed", lambda _s: self._show_log())
        self.job_view = view
        sw = scrolled(view)
        sw.set_min_content_height(120)
        sw.set_vexpand(False)
        box.pack_start(sw, False, False, 0)
        bar = Gtk.Box(spacing=6)
        bar.pack_start(Gtk.Label(label="Log des gewählten Auftrags", xalign=0), True, True, 0)
        self.btn_cancel = Gtk.Button(label="Auftrag abbrechen", sensitive=False)
        self.btn_cancel.get_style_context().add_class("destructive-action")
        self.btn_cancel.connect("clicked", self._cancel_job)
        bar.pack_end(self.btn_cancel, False, False, 0)
        box.pack_start(bar, False, False, 0)
        self.log = Gtk.TextView(editable=False, cursor_visible=False, monospace=True,
                                wrap_mode=Gtk.WrapMode.WORD_CHAR)
        box.pack_start(scrolled(self.log), True, True, 0)
        self.no_jobs = Gtk.Label(label="Noch keine Aufträge in dieser Sitzung. Aufträge oben über „Disk-Image erstellen“ "
                                       "oder „Image zurückspielen“ starten.", xalign=0, wrap=True,
                                 no_show_all=True)  # Sichtbarkeit steuert refresh_jobs, nicht show_all
        self.no_jobs.get_style_context().add_class("status-idle")
        box.pack_start(self.no_jobs, False, False, 0)
        return box

    def _build_overview(self) -> Gtk.Widget:
        self.info_grid = Gtk.Grid(column_spacing=16, row_spacing=4, margin=12)
        sw = scrolled(self.info_grid)
        # Fenstergrösse richtet sich nach der Übersicht (fit_overview); Scrollen nur auf kleinen Bildschirmen
        sw.set_propagate_natural_height(True)
        return sw

    def fit_overview(self) -> None:
        """Fenster so hoch öffnen, dass die ganze Übersicht ohne Scrollen sichtbar ist (höchstens Bildschirmhöhe)."""
        width, height = self.get_size()
        display = Gdk.Display.get_default()
        monitor = display.get_monitor_at_window(self.get_window()) if self.get_window() else \
            display.get_primary_monitor() or display.get_monitor(0)
        area = monitor.get_workarea() if monitor else None
        max_h = area.height - 60 if area else 1000     # Platz für Titelleiste/Panel
        max_w = area.width - 40 if area else 1400
        # Breite: Standard 1000, breiter nur wenn die Übersicht es braucht; Höhe passend zu dieser Breite
        grid_w = self.info_grid.get_preferred_width()[1] + 60
        target_w = min(max(width, grid_w), max_w)
        natural_h = self.get_preferred_height_for_width(target_w)[1]
        self.resize(target_w, min(max(height, natural_h), max_h))

    def _build_images(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        # Image, Datum, Grösse, Ablage, Pfad (versteckt), Geprüft (Markup), Tooltip
        self.image_view, self.image_store = table(["Image", "Datum", "Grösse", "Ablage"],
                                                  (str, str, str, str, str, str, str))
        cell = Gtk.CellRendererText()
        col = Gtk.TreeViewColumn("Geprüft", cell, markup=5)
        col.set_resizable(True)
        self.image_view.append_column(col)
        remember_columns(self.image_view, "geraet_images", {"Image": 260})
        self.image_view.set_tooltip_column(6)
        self.image_view.connect("row-activated", lambda *_a: self.main.start_restore(self.dev, self._sel_image()))
        self.image_view.connect("button-press-event", self._on_image_button)
        box.pack_start(scrolled(self.image_view), True, True, 0)
        hint = Gtk.Label(label="Doppelklick: dieses Image auf das Gerät zurückspielen · Rechtsklick: Image prüfen",
                         xalign=0)
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        return box

    def _build_backups(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        self.backup_view, self.backup_store = table(["Datum", "Notiz", "Inhalt", "Grösse", "Ablage"],
                                                    (str, str, str, str, str, str), expand=1)
        remember_columns(self.backup_view, "geraet_backups", {"Notiz": 220})
        self.backup_view.connect("row-activated", lambda *_a: self._restore_backup())
        box.pack_start(scrolled(self.backup_view), True, True, 0)
        bar = Gtk.Box(spacing=6)
        for label, handler in (("Zurückspielen / herunterladen …", self._restore_backup),
                               ("Notiz …", self._backup_note), ("Details …", self._backup_details)):
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda _b, h=handler: h())
            bar.pack_start(b, False, False, 0)
        delete = Gtk.Button(label="Löschen …")
        delete.connect("clicked", lambda _b: self._backup_delete())
        bar.pack_end(delete, False, False, 0)
        box.pack_start(bar, False, False, 0)
        return box

    def load_backups(self) -> None:
        self.backup_store.clear()
        mine = [b for b in self.main.all_backups().values()
                if b.manifest.get("device_id") == self.dev.id or b.device == self.dev.name]
        for b in sorted(mine, key=lambda b: b.created, reverse=True):
            self.backup_store.append([fmt.date_time(b.created)," ".join(b.note.split()), b.summary,
                                      fmt.size(b.size), "Dateien" if b.storage == "files" else "tar.zst",
                                      str(b.path)])

    def _sel_backup(self):
        model, it = self.backup_view.get_selection().get_selected()
        return self.main.all_backups().get(model[it][5]) if it is not None else None

    def _restore_backup(self) -> None:
        b = self._sel_backup()
        if b is not None:
            self.main.start_file_restore(b, self.dev)

    def _backup_note(self) -> None:
        b = self._sel_backup()
        if b is not None:
            self.main.edit_backup_note(b, self)

    def _backup_delete(self) -> None:
        b = self._sel_backup()
        if b is not None:
            self.main.delete_backup(b, self)

    def _backup_details(self) -> None:
        from okula_recovery.backup_dialogs import BackupDetailsDialog
        b = self._sel_backup()
        if b is not None:
            BackupDetailsDialog(self, b)

    # ---------- Inhalte ----------

    def refresh(self) -> None:
        """Kopf, Aktionen, Übersicht, Disks und Verlauf aus dem gespeicherten Gerät neu füllen."""
        self.refresh_head()
        self.update_netboot()
        if hasattr(self, "automation_tab"):
            self.automation_tab.refresh()
        if hasattr(self, "bios_tab"):
            self.bios_tab.refresh()
        if hasattr(self, "hw_tab"):
            self.hw_tab.refresh()
        self._fill_overview()
        self._fill_disks()
        self.history_store.clear()
        for h in reversed(self.dev.history):
            ok = "" if h.get("ok") is None else ("✓ ok" if h["ok"] else "✗ Fehler")
            self.history_store.append([fmt.short_time(h.get("time", "")), h.get("text", ""), ok])

    def refresh_head(self) -> None:
        """Nur LED, Status und Aktionen – günstig genug für jeden Beacon und Fortschritt."""
        dev = self.dev
        agent = self.main.online_agent(dev)
        self.set_title(f"Gerät – {dev.name}")
        self.led.set_from_icon_name("okula-led-on" if agent else "okula-led-off", Gtk.IconSize.LARGE_TOOLBAR)
        if agent:
            busy = self.main.device_status(dev)
            self.state.set_markup(f"<b>verbunden</b>  {GLib.markup_escape_text(agent.ip)}"
                                  + (f"  ·  {GLib.markup_escape_text(busy)}" if busy else ""))
        elif dev.is_vm:
            self.state.set_markup(f"<b>VM {GLib.markup_escape_text(self.main.vm_state_text(dev))}</b>  ·  Agent "
                                  f"nicht verbunden  ·  zuletzt verbunden {fmt.short_time(dev.last_seen) or '–'}")
        else:
            self.state.set_markup(f"<b>nicht verbunden</b>  ·  zuletzt verbunden "
                                  f"{fmt.short_time(dev.last_seen) or '–'}")
        self.summary.set_text(" · ".join(p for p in (dev.os_name or "Betriebssystem unbekannt", dev.hardware) if p))
        online = agent is not None and agent.control_port > 0
        for b in self.buttons.values():
            b.set_sensitive(online)
        if self.btn_twin is not None:
            why = self.main.twin_why(dev)
            self.btn_twin.set_sensitive(not why)
            self.btn_twin.set_tooltip_text(why or "Virtuelle Maschine mit Hersteller, Modell, BIOS, CPU, RAM, Disk und "
                                                  "Firmware dieses Geräts anlegen – auf Wunsch mit dem letzten Image")
        if dev.is_vm:
            self._guest_show()
            for entry in self.main.vm_actions(dev):
                if entry is None:
                    continue
                key, _label, _h, why, tip = entry
                button = self.vm_buttons.get(key)
                if button is not None:
                    button.set_sensitive(not why)
                    button.set_tooltip_text(why or tip)
            if self.snapshot_tab is not None:
                self.snapshot_tab.refresh_buttons()
        # Neustart-Knöpfe und Herunterfahren nur, wenn sie gehen – sonst ausgegraut mit Grund
        self.main.update_power_buttons(self.power_buttons, dev)

    # ---------- Gastagent ----------

    def _guest_show(self) -> None:
        """Kennzeichen „Gastagent: …“ zeigen bzw. ausblenden; bei laufender VM höchstens alle 10 s neu fragen."""
        if self.guest_label is None:
            return
        on = self.main.vm_guest_agent(self.dev)
        self.guest_label.set_visible(on)
        if not on:
            return
        state = self.main.vm_state(self.dev)
        if state != "running":
            self._guest_answer = None
        elif GLib.get_monotonic_time() / 1e6 - self._guest_last > 10:
            self._guest_ping()
        self.guest_label.set_text(vm.guest_agent_text(self._guest_answer, state))

    def _guest_stop(self) -> None:
        if getattr(self, "_guest_timer", 0):
            GLib.source_remove(self._guest_timer)
            self._guest_timer = 0

    def _guest_tick(self) -> bool:
        if self.guest_label is not None and self.get_visible():
            self._guest_last = 0.0
            self._guest_show()
        return True

    def _guest_ping(self) -> None:
        """guest-ping im Hintergrund (mit Timeout, nicht im GTK-Thread)."""
        if self._guest_busy:
            return
        self._guest_busy, self._guest_last = True, GLib.get_monotonic_time() / 1e6
        name = self.dev.vm.get("name", "")

        def done(result) -> None:
            self._guest_busy = False
            self._guest_answer = result is True
            if self.guest_label is not None and self.main.vm_guest_agent(self.dev):
                self.guest_label.set_text(vm.guest_agent_text(self._guest_answer, self.main.vm_state(self.dev)))

        run_async(lambda: self.main.virsh.guest_ping(name), done)

    def _fill_overview(self) -> None:
        for child in self.info_grid.get_children():
            self.info_grid.remove(child)
        inv, dev = self.dev.inventory, self.dev
        d, cpu = inv.get("dmi") or {}, inv.get("cpu") or {}
        systems = inv.get("systems") or []
        original = None             # VM als Zwilling: Originalgerät (Zeile „Zwilling von“)
        # „Grafikkarte“ bzw. „Grafikkarte 1“ …, dann „Speicher-Controller“ …
        pci_rows = inventory.gpu_rows(inv) + inventory.storage_rows(inv)
        pci_tips = {k: tip for k, _v, tip in pci_rows if tip}
        rows = [("Betriebssystem", "\n".join(f"{s['name']}  ({s.get('disk', '')}/{s.get('partition', '')})"
                                              for s in systems) or "nicht erkannt"),
                ("Computername", ", ".join(s["hostname"] for s in systems if s.get("hostname")) or "–"),
                ("Hersteller", d.get("sys_vendor", "")), ("Modell", " ".join(
                    p for p in (d.get("product_name"), d.get("product_version")) if p)),
                ("Seriennummer", d.get("product_serial", "")), ("System-UUID", d.get("product_uuid", "")),
                ("Gehäuse", d.get("chassis", "")),
                ("Starttasten", bootkeys.short(bootkeys.lookup(d)) or "Hersteller unbekannt – meist F12, F11, F8 "
                                                                       "oder Esc"),
                ("Mainboard", " ".join(p for p in (d.get("board_vendor"), d.get("board_name")) if p)),
                ("BIOS", " ".join(p for p in (d.get("bios_vendor"), d.get("bios_version"), d.get("bios_date")) if p)),
                ("Prozessor", f"{cpu.get('model', '')}  ({cpu.get('cores', '?')} Kerne / {cpu.get('threads', '?')} "
                              "Threads)" if cpu else ""),
                ("Arbeitsspeicher", f"{inv['memory'] / 1024**3:.0f} GB" if inv.get("memory") else ""),
                *[(k, v) for k, v, _tip in pci_rows],
                ("Windows 11", win11.check(inv).text() + win11.unsupported_note(dev.win11_unsupported)),
                ("TPM / Start", platform_text(inv.get("platform")))]
        for b in inv.get("batteries") or []:
            rows.append((f"Akku {b.get('name', '')}", f"{b.get('manufacturer', '')} {b.get('model', '')} – Zustand "
                         f"{b['health_percent']} %" if b.get("health_percent") is not None else b.get("model", "")))
        rows += [("Netzwerk", "\n".join(f"{n['name']}: {n['mac']}" + (" (WLAN)" if n.get("wireless") else "")
                                        for n in inv.get("network") or [])),
                 ("Erstmals erfasst", fmt.short_time(dev.first_seen)),
                 ("Zuletzt verbunden", fmt.short_time(dev.last_seen)),
                 ("Letzte IP", dev.last_ip), ("Inventar vom", fmt.short_time(inv.get("collected", ""))),
                 ("Geräte-ID", f"{dev.id}  ({dev.key})")]
        if dev.is_vm:
            note = " · Inventar vorläufig aus dem Profil – das echte meldet der Agent beim ersten Start" \
                if inv.get("provisional") else ""
            profile = dev.vm.get("profile")
            guest = f" · {vm.GUEST_AGENT_LABEL}" if self.main.vm_guest_agent(dev) else ""
            rows.insert(0, ("Virtuelle Maschine", f"{dev.vm.get('name', '')}" + (f" (Profil {profile})" if profile
                                                                                else "") + guest + note))
            original = self.main.store.devices.get(dev.vm.get("twin_of", ""))
            if dev.vm.get("twin_of"):
                rows.insert(1, ("Zwilling von", original.name if original else "Gerät gelöscht"))
        for i, (k, v) in enumerate(rows):
            key = Gtk.Label(label=k, xalign=0, yalign=0)
            key.get_style_context().add_class("status-idle")
            val = Gtk.Label(label=v or "–", xalign=0, selectable=True, wrap=True)
            if k in pci_tips:
                val.set_tooltip_text(pci_tips[k])
            if k == "Zwilling von" and dev.is_vm and original is not None:     # anklickbar → Gerät öffnen
                val = Gtk.Label(xalign=0)
                val.set_markup(f'<a href="geraet">{GLib.markup_escape_text(original.name)}</a>')
                val.set_tooltip_text("Gerätefenster des Originals öffnen")
                val.connect("activate-link", lambda _l, _u, o=original: (self.main.open_device(o), True)[1])
            self.info_grid.attach(key, 0, i, 1, 1)
            self.info_grid.attach(val, 1, i, 1, 1)
        self._key_row(len(rows))
        self._warranty_row(len(rows) + 1)
        self._bitlocker_row(len(rows) + 2)
        self.info_grid.show_all()

    # ---------- BitLocker-Schlüssel ----------

    def _bitlocker_row(self, row: int) -> None:
        """„BitLocker-Schlüssel hinterlegt: ja/nein“ – nur bei BitLocker laut Inventar oder hinterlegtem Schlüssel.
        Der Schlüssel selbst wird nie angezeigt; der Stand kommt vom Root-Helfer (im Hintergrund)."""
        state = getattr(self, "_bl_state", None)          # None = noch nicht gefragt, bool, str = Fehler
        if state is None and not getattr(self, "_bl_busy", False) and bitlocker_keys.available():
            self._bl_query()
        parts = bitlocker_keys.inventory_partitions(self.dev.inventory)
        if not parts and state is not True:
            return
        label = Gtk.Label(label="BitLocker-Schlüssel hinterlegt", xalign=0, yalign=0.5)
        label.get_style_context().add_class("status-idle")
        self.info_grid.attach(label, 0, row, 1, 1)
        box = Gtk.Box(spacing=6)
        if not bitlocker_keys.available():
            text = "nein – Root-Helfer fehlt (install.sh erneut ausführen)"
        elif isinstance(state, str):
            text = f"unbekannt ({state})"
        else:
            text = {True: "ja", False: "nein", None: "wird gelesen …"}[state]
        box.pack_start(Gtk.Label(label=text, xalign=0, selectable=True), False, False, 0)
        add = Gtk.Button(label="Schlüssel hinterlegen …")
        add.set_tooltip_text("Wiederherstellungsschlüssel (48 Ziffern) für eine BitLocker-Partition speichern – nur "
                             "root-lesbar auf dem Server, nie in Export, Inventar oder Verlauf. Damit sichern "
                             "Backup und Automatisierung Benutzerdaten (nur lesend).")
        add.set_sensitive(bitlocker_keys.available())
        add.connect("clicked", lambda _b: self._bl_add(parts))
        box.pack_start(add, False, False, 0)
        remove = Gtk.Button(label="Entfernen")
        remove.set_tooltip_text("Alle hinterlegten BitLocker-Schlüssel dieses Geräts löschen")
        remove.set_sensitive(state is True)
        remove.connect("clicked", lambda _b: self._bl_remove())
        box.pack_start(remove, False, False, 0)
        self.info_grid.attach(box, 1, row, 1, 1)

    def _bl_query(self) -> None:
        self._bl_busy = True

        def done(result) -> None:
            self._bl_busy = False
            self._bl_state = str(result) if isinstance(result, Exception) else bool(result)
            self._fill_overview()

        run_async(lambda: bitlocker_keys.has(self.dev.id), done)

    def _bl_add(self, parts: list[str]) -> None:
        dlg = Gtk.Dialog(title="BitLocker-Schlüssel hinterlegen", transient_for=self, modal=True)
        dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Speichern", Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, margin=12)
        grid.attach(Gtk.Label(label="Partition", xalign=0), 0, 0, 1, 1)
        combo = Gtk.ComboBoxText.new_with_entry()
        for p in parts:
            combo.append(p, p)
        if parts:
            combo.set_active(0)
        combo.set_tooltip_text("BitLocker-Partition laut Inventar, z. B. /dev/nvme0n1p3")
        grid.attach(combo, 1, 0, 1, 1)
        grid.attach(Gtk.Label(label="Wiederherstellungsschlüssel", xalign=0), 0, 1, 1, 1)
        entry = Gtk.Entry(visibility=False, activates_default=True, width_chars=58, max_length=70,
                          placeholder_text="48 Ziffern (8 Blöcke à 6), Einfügen möglich")
        grid.attach(entry, 1, 1, 1, 1)
        show = Gtk.CheckButton(label="Anzeigen")
        show.connect("toggled", lambda b: entry.set_visibility(b.get_active()))
        grid.attach(show, 1, 2, 1, 1)
        hint = hint_label("Nur root-lesbar auf dem Server gespeichert. Ob der Schlüssel passt, zeigt sich beim "
                          "nächsten Backup (die Partition wird nur lesend geöffnet).")
        grid.attach(hint, 0, 3, 2, 1)
        dlg.get_content_area().add(grid)
        dlg.show_all()
        while True:
            if dlg.run() != Gtk.ResponseType.OK:
                dlg.destroy()
                return
            part = (combo.get_active_id() or combo.get_child().get_text()).strip()
            try:
                key = bitlocker_keys.normalize(entry.get_text())
                bitlocker_keys._part(part)
            except bitlocker_keys.BitLockerKeyError as e:
                confirm_error(dlg, str(e))
                continue
            break
        dlg.destroy()

        def done(result) -> None:
            if isinstance(result, Exception):
                confirm_error(self, f"BitLocker-Schlüssel nicht gespeichert: {result}")
                return
            self.main.store.add_history(self.dev, "notiz", f"BitLocker-Schlüssel für {Path(part).name} hinterlegt")
            self._bl_state = True
            self.refresh()

        run_async(lambda: bitlocker_keys.save(self.dev.id, part, key), done)

    def _bl_remove(self) -> None:
        if not confirm(self, "BitLocker-Schlüssel entfernen?",
                       f"Alle hinterlegten BitLocker-Schlüssel von „{self.dev.name}“ werden gelöscht. Die "
                       "Automatisierung kann danach keine Benutzerdaten von BitLocker-Partitionen mehr sichern.",
                       ok_label="Entfernen"):
            return

        def done(result) -> None:
            if isinstance(result, Exception):
                confirm_error(self, f"BitLocker-Schlüssel nicht entfernt: {result}")
                return
            self.main.store.add_history(self.dev, "notiz", "BitLocker-Schlüssel entfernt")
            self._bl_state = False
            self.refresh()

        run_async(lambda: bitlocker_keys.delete(self.dev.id), done)

    def _build_netboot(self) -> Gtk.Widget:
        """Netzwerkstart (PXE) für dieses Gerät ein/aus; Zahnrad öffnet die PXE-Einstellungen.
        Ausgegraut, solange der Netzwerkstart nicht eingerichtet/eingeschaltet ist oder keine Kabel-Netzwerkkarte
        bekannt ist – ohne Freigabe bekommt das Gerät vom Tool nie eine Antwort."""
        box = Gtk.Box(spacing=8)
        self.netboot_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.netboot_switch.connect("notify::active", self._on_netboot_switch)
        box.pack_start(self.netboot_switch, False, False, 0)
        self.netboot_text = Gtk.Label(xalign=0, wrap=True)
        box.pack_start(self.netboot_text, False, False, 0)
        gear = Gtk.Button.new_from_icon_name("okula-settings-symbolic", Gtk.IconSize.BUTTON)
        gear.set_relief(Gtk.ReliefStyle.NONE)
        gear.set_tooltip_text("Netzwerkstart einrichten, ein-/ausschalten (Tools → Netzwerkstart (PXE))")
        gear.connect("clicked", lambda _b: self.main.open_pxe_dialog())
        box.pack_end(gear, False, False, 0)
        self.update_netboot()
        return box

    def _build_network(self) -> Gtk.Widget:
        """Reiter „Netzwerk“: Netzwerkstart, Netzwerkkarten, Wake-on-LAN, Netzwerkstart zuerst."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=12)
        numbered_section(box, "", "Netzwerkstart", "Agent ohne Stick starten (PXE)").pack_start(
            self._build_netboot(), False, False, 0)

        # Netzwerkkarten: Name, MAC, Art, für Netzwerkstart/WoL
        self.nic_view, self.nic_store = table(["Netzwerkkarte", "MAC-Adresse", "Art", "Netzwerkstart / Wake-on-LAN"],
                                              (str, str, str, str), expand=3)
        remember_columns(self.nic_view, "geraet_netzwerk")
        sw = scrolled(self.nic_view)
        sw.set_vexpand(False)                 # nur so hoch wie nötig – kein Leerraum zwischen den Abschnitten
        sw.set_propagate_natural_height(True)
        sw.set_max_content_height(160)
        numbered_section(box, "", "Netzwerkkarten").pack_start(sw, False, False, 0)

        # Wake-on-LAN und „Netzwerkstart zuerst“: bei VMs ausgeblendet (libvirt, Reihenfolge fest)
        self.remote_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, no_show_all=self.dev.is_vm)
        box.pack_start(self.remote_box, False, False, 0)
        wake = numbered_section(self.remote_box, "", "Aus der Ferne einschalten", "Wake-on-LAN")
        sep = Gtk.Separator(margin_top=6, margin_bottom=6)
        self.remote_box.pack_start(sep, False, False, 0)
        self.remote_box.reorder_child(sep, 0)
        row = Gtk.Box(spacing=6)
        self.btn_wake = Gtk.Button(label="Einschalten")
        self.btn_wake.set_tooltip_text("Gerät per Wake-on-LAN einschalten – es startet wie gewohnt (z. B. Windows)")
        self.btn_wake.connect("clicked", lambda _b: self.main.wake_device(self.dev))
        self.btn_wake_agent = Gtk.Button(label="Einschalten und Agent starten")
        self.btn_wake_agent.set_tooltip_text("Agent beim nächsten Start vormerken und Gerät einschalten – es "
                                             "verbindet sich danach mit dem Tool (braucht „Netzwerkstart zuerst“)")
        self.btn_wake_agent.connect("clicked", lambda _b: self.main.wake_device(self.dev, with_agent=True))
        row.pack_start(self.btn_wake, False, False, 0)
        row.pack_start(self.btn_wake_agent, False, False, 0)
        wake.pack_start(row, False, False, 0)
        self.wake_text = hint_label("Am Gerät muss Wake-on-LAN im BIOS/UEFI aktiv sein und das Netzwerkkabel stecken. "
                                    "Das Gerät muss im selben Netz wie der Server sein.")
        wake.pack_start(self.wake_text, False, False, 0)

        first = numbered_section(self.remote_box, "", "Netzwerkstart zuerst", "Startreihenfolge im Gerät")
        row = Gtk.Box(spacing=8)
        self.netfirst_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.netfirst_switch.connect("notify::active", self._on_netfirst_switch)
        row.pack_start(self.netfirst_switch, False, False, 0)
        self.netfirst_text = Gtk.Label(xalign=0, wrap=True)
        row.pack_start(self.netfirst_text, True, True, 0)
        self.btn_bootcheck = Gtk.Button(label="Prüfen")
        self.btn_bootcheck.set_tooltip_text("Startreihenfolge vom Gerät lesen (Windows-Updates können sie zurücksetzen)")
        self.btn_bootcheck.connect("clicked", lambda _b: self.main.check_bootorder(self.dev))
        row.pack_end(self.btn_bootcheck, False, False, 0)
        first.pack_start(row, False, False, 0)
        self.request_check = Gtk.CheckButton(label="Beim nächsten Start den Agent laden (danach wieder normal)")
        self.request_check.connect("toggled", self._on_request_toggled)
        first.pack_start(self.request_check, False, False, 0)
        first.pack_start(hint_label(
            "Das Gerät fragt bei jedem Start zuerst das Tool. Ohne Auftrag startet es nach etwa 2 Sekunden normal von "
            "der Festplatte; ist ein Agent angefordert, startet der Agent. Ändern nur, während das Gerät mit dem "
            "Agent verbunden ist (UEFI). Ist der Server aus, dauert der Start etwas länger (Netzwerk-Wartezeit)."),
            False, False, 0)

        if self.dev.is_vm:
            section = numbered_section(box, "", "Virtuelle Maschine", "Einschalten über libvirt statt Wake-on-LAN")
            section.pack_start(hint_label(
                "Einschalten, Ausschalten und Bildschirm über die Knöpfe oben (oder Rechtsklick in der Geräteliste). "
                "Die Startreihenfolge stellt das Tool selbst ein: normal von der Disk, nach „Einschalten und Agent "
                "starten“ einmal über das Netzwerk (Agent). Bei laufender VM gilt das Häkchen unten für den nächsten "
                "Neustart."),
                False, False, 0)
            self.vm_request = Gtk.CheckButton(label="Beim nächsten Start den Agent laden (danach wieder normal)")
            self.vm_request.connect("toggled", self._on_request_toggled)
            section.pack_start(self.vm_request, False, False, 0)
        log = numbered_section(box, "", "Netzwerkstart-Protokoll", "was der Server gesehen hat (letzte 6 Stunden)")
        row = Gtk.Box(spacing=8)
        self.pxe_summary = Gtk.Label(xalign=0, wrap=True)
        row.pack_start(self.pxe_summary, True, True, 0)
        refresh = Gtk.Button(label="Aktualisieren")
        refresh.set_tooltip_text("Protokoll neu lesen (läuft auch alle 5 s von selbst, solange dieser Reiter offen ist)")
        refresh.connect("clicked", lambda _b: self.refresh_pxe_log())
        row.pack_end(refresh, False, False, 0)
        log.pack_start(row, False, False, 0)
        self.pxe_store = Gtk.ListStore(str, str)          # Zeit, Meldung (Markup, grün/rot)
        self.pxe_view = Gtk.TreeView(model=self.pxe_store)
        for i, title in enumerate(("Zeit", "Schritt")):
            cell = Gtk.CellRendererText()
            self.pxe_view.append_column(Gtk.TreeViewColumn(title, cell, **({"text": i} if i == 0 else {"markup": i})))
        remember_columns(self.pxe_view, "geraet_pxe_protokoll", {"Zeit": 130})
        sw = scrolled(self.pxe_view)
        sw.set_vexpand(False)
        sw.set_propagate_natural_height(True)
        sw.set_max_content_height(180)
        log.pack_start(sw, False, False, 0)
        self._pxe_busy = False
        self.update_netboot()
        return box

    def _bios_auto(self) -> bool:
        """Reiter BIOS geöffnet: einmal von selbst lesen, wenn noch nichts gespeichert ist und das Gerät verbunden ist."""
        if not self.dev.bios and self.bios_tab.connected() is not None:
            self.bios_tab.read()
        return False

    def _pxe_tick(self) -> bool:
        if self.get_visible() and self.tabs.get_current_page() == self.network_page:
            self.refresh_pxe_log()
        return True

    def refresh_pxe_log(self) -> None:
        """Protokoll der Netzwerkstart-Dienste lesen (Root-Helfer) und die Schritte dieses Geräts zeigen."""
        if self._pxe_busy:
            return
        self._pxe_busy = True
        dev = self.dev
        macs = sorted({m.lower() for m in dev.macs} |
                      {n["mac"].lower() for n in dev.inventory.get("network") or [] if n.get("mac")})
        wired = devices.netboot_macs([devices.Device(id="x", netboot=True, macs=dev.macs, inventory=dev.inventory)])
        hints = {dev.last_ip: wired[0]} if dev.last_ip and wired else {}

        def work():
            states, rows, modes = pxelog.fetch()
            events = pxelog.parse(rows, pxelog.arp_table(), hints, modes)
            mine = pxelog.for_device(events, macs, [dev.last_ip] if dev.last_ip else [])
            return states, mine

        run_async(work, self._show_pxe_log)

    def _show_pxe_log(self, result) -> bool:
        self._pxe_busy = False
        if isinstance(result, Exception):
            self.pxe_summary.set_text(f"Protokoll nicht lesbar: {result}")
            return False
        states, events = result
        text, ok = pxelog.summary(events, states)
        color = {True: "#2e7d32", False: "#c62828"}.get(ok)
        safe = esc(text)
        self.pxe_summary.set_markup(f'<span foreground="{color}">{safe}</span>' if color else safe)
        self.pxe_store.clear()
        for e in reversed(events[-60:]):                 # neueste zuoberst
            safe = esc(e.text)
            c = {True: "#2e7d32", False: "#c62828"}.get(e.ok)
            self.pxe_store.append([e.clock, f'<span foreground="{c}">{safe}</span>' if c else safe])
        return False

    def _on_netfirst_switch(self, switch, _param) -> None:
        if getattr(self, "_netboot_updating", False):
            return
        on = switch.get_active()
        if on != self.dev.netfirst:
            self.main.set_netfirst(self.dev, on)

    def _on_request_toggled(self, check) -> None:
        if getattr(self, "_netboot_updating", False):
            return
        self.main.request_agent(self.dev, check.get_active())

    def update_netboot(self) -> None:
        """Alle Netzwerk-Schalter auf den aktuellen Stand bringen (auch nach Änderungen anderswo)."""
        switch = getattr(self, "netboot_switch", None)
        if switch is None:
            return
        wired = devices.netboot_macs([devices.Device(id="x", netboot=True, macs=self.dev.macs,
                                                     inventory=self.dev.inventory)])
        ready, reason = self.main.netboot_ready()
        if not wired:
            reason = "Keine Kabel-Netzwerkkarte bekannt – Gerät einmal mit dem Agent-Stick starten"
        self._netboot_updating = True
        switch.set_active(self.dev.netboot)
        self._netboot_updating = False
        switch.set_sensitive(ready and bool(wired))
        if reason:
            text = reason.split(" – ")[0]
        elif self.dev.netboot:
            keys = bootkeys.lookup(self.dev.inventory.get("dmi"))
            text = f"Ein – Gerät startet den Agent ohne Stick: {keys.boot if keys else 'Boot-Menü'} → Netzwerk"
        else:
            text = "Aus"
        self.netboot_text.set_text(text)
        tip = reason or ("Nur freigeschaltete, registrierte Geräte bekommen beim Netzwerkstart eine Antwort. "
                         f"Kabel-Netzwerkkarten: {', '.join(wired)}")
        for w in (switch, self.netboot_text):
            w.set_tooltip_text(tip)
        if getattr(self, "nic_store", None) is None:
            return
        # Netzwerkkarten
        self.nic_store.clear()
        nics = self.dev.inventory.get("network") or []
        known = {n.get("mac", "").lower() for n in nics}
        # früher gesehene Karten nur mit fester MAC (zufällige MACs von Windows/Tethering sind nicht nutzbar)
        extra = [{"name": "– (früher gesehen)", "mac": m} for m in self.dev.macs
                 if m.lower() not in known and devices.real_mac(m)]
        for n in nics + extra:
            mac = (n.get("mac") or "").lower()
            kind = devices.nic_kind(n)
            if mac in wired:
                use = "ja"
            elif kind == "WLAN":
                use = "nein (WLAN kann kein PXE/Wake-on-LAN)"
            elif kind == "Mobilfunk":
                use = "nein (Mobilfunk-Modem)"
            elif not devices.real_mac(mac):
                use = "nein (zufällige MAC)"
            else:
                use = "–"
            self.nic_store.append([n.get("name", ""), mac, kind, use])
        # Wake-on-LAN
        connected = self.main.online_agent(self.dev) is not None
        usable = ready and bool(wired) and self.dev.netboot
        why_wake, why_agent = self.main.wake_options(self.dev)   # gleich wie Rechtsklick → Netzwerkstart
        self.btn_wake.set_sensitive(not why_wake)
        self.btn_wake_agent.set_sensitive(not why_agent)
        self.btn_wake.set_tooltip_text(why_wake or "Gerät per Wake-on-LAN einschalten – es startet wie gewohnt "
                                                   "(z. B. Windows)")
        self.btn_wake_agent.set_tooltip_text(why_agent or "Agent beim nächsten Start vormerken und Gerät einschalten "
                                                          "– es verbindet sich danach mit dem Tool")
        # Netzwerkstart zuerst
        st = self.dev.boot_status or {}
        self._netboot_updating = True
        self.netfirst_switch.set_active(self.dev.netfirst)
        self.request_check.set_active(self.dev.boot_request)
        if getattr(self, "vm_request", None) is not None:
            self.vm_request.set_active(self.dev.boot_request)
            self.vm_request.set_sensitive(usable)
        self._netboot_updating = False
        bios = devices.bios_mode(self.dev)
        self.netfirst_switch.set_sensitive(usable and (connected or bios))
        self.request_check.set_sensitive(usable and self.dev.netfirst)
        self.btn_bootcheck.set_sensitive(connected)
        keys = bootkeys.lookup(self.dev.inventory.get("dmi"))
        if not usable:
            text = "Erst den Netzwerkstart oben einschalten" if not reason else reason.split(" – ")[0]
        elif bios and self.dev.netfirst:
            text = ("Ein – im BIOS-Setup von Hand eingestellt (BIOS-Modus: das Tool kann die Reihenfolge nicht "
                    "prüfen)") + (" · Agent beim nächsten Start angefordert" if self.dev.boot_request else "")
        elif bios:
            text = (f"BIOS-Modus: im BIOS-Setup ({keys.bios if keys else 'Taste je Hersteller'}) „Netzwerk“ bzw. "
                    "„PXE“ an die erste Stelle der Startreihenfolge setzen, danach hier einschalten")
        elif self.dev.netfirst:
            ok = st.get("netfirst")
            checked = fmt.short_time(st.get("checked", "")) if st.get("checked") else ""
            text = ("Ein – Netzwerk steht an erster Stelle" if ok else
                    "Ein – aber Netzwerk steht NICHT mehr an erster Stelle (z. B. nach Windows-Update): aus- und "
                    "wieder einschalten") + (f" (geprüft {checked})" if checked else "")
            if self.dev.boot_request:
                text += " · Agent beim nächsten Start angefordert"
        else:
            text = "Aus" + ("" if connected else " – zum Ändern das Gerät verbinden (Agent)")
        self.netfirst_text.set_text(text)

    def _on_netboot_switch(self, switch, _param) -> None:
        if getattr(self, "_netboot_updating", False):
            return
        self.main.set_netboot(self.dev, switch.get_active(), self)

    def _key_row(self, row: int) -> None:
        """Windows-Produktschlüssel: maskiert, auf Wunsch anzeigen/kopieren, von Hand hinterlegen."""
        key, source = self.dev.windows_key
        label = Gtk.Label(label="Windows-Schlüssel", xalign=0, yalign=0.5)
        label.get_style_context().add_class("status-idle")
        self.info_grid.attach(label, 0, row, 1, 1)
        box = Gtk.Box(spacing=6)
        text = Gtk.Label(label=f"{devices.mask_key(key)}  ({source})" if key else "keiner bekannt", xalign=0,
                         selectable=True)
        text.get_style_context().add_class("monospace")
        box.pack_start(text, False, False, 0)
        if key:
            show = Gtk.ToggleButton(label="Anzeigen")
            show.connect("toggled", lambda b: text.set_text(
                f"{key if b.get_active() else devices.mask_key(key)}  ({source})"))
            box.pack_start(show, False, False, 0)
            copy = Gtk.Button(label="Kopieren")
            copy.connect("clicked", lambda _b: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(key, -1))
            box.pack_start(copy, False, False, 0)
        change = Gtk.Button(label="Ändern …" if self.dev.product_key else "Hinterlegen …")
        change.set_tooltip_text("Retail-/Volumenschlüssel von Hand hinterlegen (hat Vorrang vor dem OEM-Schlüssel "
                                "aus dem BIOS); leer lassen = löschen")
        change.connect("clicked", lambda _b: self._edit_key())
        box.pack_start(change, False, False, 0)
        self.info_grid.attach(box, 1, row, 1, 1)

    def _warranty_row(self, row: int) -> None:
        """Garantie: Datum (gelb ≤ 90 Tage, rot abgelaufen), Abfragen beim Hersteller, „Garantie bis“ von Hand."""
        w = self.dev.warranty
        label = Gtk.Label(label="Garantie bis", xalign=0, yalign=0)
        label.get_style_context().add_class("status-idle")
        self.info_grid.attach(label, 0, row, 1, 1)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        level, text = warranty.status(w)
        line = Gtk.Box(spacing=8)
        state = Gtk.Label(label=text, xalign=0, selectable=True)
        if level != "unknown":
            state.get_style_context().add_class(f"warranty-{level}")
        line.pack_start(state, False, False, 0)
        details = warranty.describe(w)
        details = details[len(text):].strip(" ") if details.startswith(text) else ""
        if details:
            extra = Gtk.Label(label=details, xalign=0, selectable=True, wrap=True)
            extra.get_style_context().add_class("status-idle")
            line.pack_start(extra, False, False, 0)
        box.pack_start(line, False, False, 0)
        buttons = Gtk.Box(spacing=6)
        inv = self.dev.inventory
        ask = Gtk.Button(label="Beim Hersteller abfragen")
        vendor = warranty.vendor_of(inv)
        if warranty.supported(inv):
            ask.set_tooltip_text(f"{warranty.NAMES[vendor]}: Garantie per Seriennummer abfragen"
                                 + (" (Schlüssel in Menü → Einstellungen)" if vendor in warranty.KEY_VENDORS else
                                    " (öffentliche Abfrage, ohne Schlüssel)"))
        else:
            ask.set_sensitive(False)
            ask.set_tooltip_text("Nur für Dell, HP und Lenovo mit gültiger Seriennummer – „Garantie bis“ von Hand "
                                 "eintragen")
        ask.connect("clicked", lambda b: self.main.query_warranty(self.dev, b))
        buttons.pack_start(ask, False, False, 0)
        hand = Gtk.Button(label="Von Hand …")
        hand.set_tooltip_text("„Garantie bis“ selbst eintragen (z. B. ohne Schlüssel oder ohne Internet)")
        hand.connect("clicked", lambda _b: self._edit_warranty())
        buttons.pack_start(hand, False, False, 0)
        box.pack_start(buttons, False, False, 0)
        self.info_grid.attach(box, 1, row, 1, 1)

    def _edit_warranty(self) -> None:
        w = self.dev.warranty
        current = warranty.parse_date(w.get("until")) if w else None
        new = ask_text(self, "Garantie bis", "Garantie bis (TT.MM.JJJJ), leer = löschen:",
                       fmt.date(current))
        if new is None:
            return
        try:
            self.dev.warranty = warranty.manual(new)
        except warranty.WarrantyError as e:
            confirm_error(self, str(e))
            return
        self.main.store.save(self.dev)
        self.main.store.add_history(self.dev, "notiz", "Garantie bis " + (
            warranty.status(self.dev.warranty)[1] + " von Hand eingetragen" if self.dev.warranty else "gelöscht"))
        self.refresh()

    def _edit_key(self) -> None:
        new = ask_text(self, "Windows-Schlüssel", "Schlüssel (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX), leer = löschen:",
                       self.dev.product_key)
        if new is None:
            return
        try:
            self.main.store.update(self.dev, product_key=new)
        except devices.DeviceError as e:
            confirm_error(self, str(e))
            return
        self.main.store.add_history(self.dev, "notiz", "Windows-Schlüssel " +
                                    ("hinterlegt" if self.dev.product_key else "gelöscht"))
        self.refresh()

    def _fill_disks(self) -> None:
        self.disk_store.clear()
        for i, disk in enumerate(self.dev.inventory.get("disks") or []):
            sm = disk.get("smart") or {}
            health = {True: "OK", False: "FEHLER"}.get(sm.get("passed"), "–")
            parts = ", ".join(f"{p['name']} {p.get('fstype') or '?'} {fmt.size(p.get('size'))}"
                              for p in disk.get("partitions", []))
            locked = devices.is_protected(self.dev, disk)
            self.disk_store.append(["🔒" if locked else "", disk.get("name", ""), disk.get("model", ""),
                                    disk.get("serial", ""), fmt.size(disk.get("size")), parts or "leer", health,
                                    str(sm.get("power_on_hours") or "–"),
                                    f"{sm['temperature']} °C" if sm.get("temperature") else "–",
                                    PROTECTED_TIP if locked else "Rechtsklick: Geschützt (nie als Ziel)", i])

    def _on_disk_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if not hit:
            return False
        view.get_selection().select_path(hit[0])
        disks = self.dev.inventory.get("disks") or []
        index = self.disk_store[hit[0]][10]
        if index >= len(disks):
            return True
        disk = disks[index]
        menu = Gtk.Menu()
        item = Gtk.CheckMenuItem(label=PROTECT_LABEL, active=devices.is_protected(self.dev, disk))
        item.connect("toggled", lambda i: self.set_protected(disk, i.get_active()))
        menu.append(item)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    def set_protected(self, disk: dict, on: bool) -> None:
        """Schützen ohne Rückfrage; Aufheben nur nach Rückfrage – danach kann die Disk wieder gelöscht werden."""
        if on == devices.is_protected(self.dev, disk):
            return
        if not on and not confirm(self, "Schutz aufheben?",
                                  f"{devices.disk_label(disk)} lässt sich danach wieder als Ziel wählen und "
                                  "wird dabei gelöscht.", ok_label="Schutz aufheben"):
            return
        self.main.store.set_protected(self.dev, disk, on)
        self.refresh()
        self.refresh_automation(reload=True)

    def load_images(self) -> None:
        self.load_backups()
        root = self.main.root_for(self.dev)     # Demo-Gerät: Demo-Speicher
        if root is None:
            return
        dev = self.dev

        def work():
            return device_images(root, dev), root

        run_async(work, self._on_images)

    def _on_images(self, result) -> None:
        if isinstance(result, Exception):
            return
        images, root = result
        self.image_store.clear()
        for img in images:
            rel = str(img.path.parent.relative_to(root)) if img.path.is_relative_to(root) else ""
            self.image_store.append([img.name, fmt.date_time(img.mtime), fmt.size(img.size),
                                     rel, str(img.path), imagecheck.cell(img.check), imagecheck.tooltip(img.check)])

    def _on_image_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if not hit:
            return False
        view.get_selection().select_path(hit[0])
        path = self._sel_image()
        menu = Gtk.Menu()
        for label, handler, sensitive in (
                ("Zurückspielen …", lambda: self.main.start_restore(self.dev, path), True),
                ("Image prüfen …", lambda: self.main.check_images([path], Path(path).name),
                 path not in self.main.checking)):
            item = Gtk.MenuItem(label=label, sensitive=sensitive)
            item.connect("activate", lambda _i, h=handler: h())
            menu.append(item)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    def _sel_image(self) -> str | None:
        model, it = self.image_view.get_selection().get_selected()
        return model[it][4] if it is not None else None

    # ---------- Aufträge ----------

    def refresh_jobs(self, changed: jobs.Job | None = None) -> None:
        all_jobs = self.main.jobs.for_device(self.dev.id)
        rows = {row[0]: row for row in self.job_store}
        for job in all_jobs:
            f = job.shown_fraction if job.running else job.fraction
            rest = " · ".join(p for p in (job.phase if job.running else "", jobs.eta_text(job.remaining),
                                          job.detail if job.running else "") if p)
            text = f"<b>{f * 100:.0f} %</b>  {GLib.markup_escape_text(rest)}"
            values = [job.id, job.title, job.state, 100 if job.state == jobs.FAILED else int(f * 100), text,
                      datetime.fromtimestamp(job.started).strftime("%H:%M:%S"), job.state != jobs.FAILED]
            if job.id in rows:
                for i, v in enumerate(values):
                    rows[job.id][i] = v
            else:
                it = self.job_store.prepend(values)
                self.job_view.get_selection().select_iter(it)  # neuester Auftrag gleich sichtbar
        self.no_jobs.set_visible(not all_jobs)
        if changed is None or self._selected_job_id() == changed.id:
            self._show_log()
        if changed is not None and not changed.running:
            self.refresh()  # Ergebnis steht jetzt im Verlauf
        else:
            self.refresh_head()

    def _selected_job_id(self) -> int | None:
        model, it = self.job_view.get_selection().get_selected()
        return model[it][0] if it is not None else None

    def _show_log(self) -> None:
        job_id = self._selected_job_id()
        job = next((j for j in self.main.jobs.for_device(self.dev.id) if j.id == job_id), None)
        self.btn_cancel.set_sensitive(bool(job and job.running))
        buf = self.log.get_buffer()
        text = "\n".join(job.log) if job else ""
        if buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False) != text:
            buf.set_text(text)
            self.log.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)

    def _cancel_job(self, _btn) -> None:
        job_id = self._selected_job_id()
        for job in self.main.jobs.for_device(self.dev.id):
            if job.id == job_id and job.running:
                job.cancel.set()
                self.main.jobs.log(job, "Abbruch angefordert …")

    def show_jobs(self) -> None:
        self.tabs.set_current_page(0)
        self.present()

    def show_automation(self) -> None:
        self.automation_tab.reload()
        self.tabs.set_current_page(self.automation_page)
        self.present()

    def refresh_automation(self, reload: bool = False) -> None:
        (self.automation_tab.reload if reload else self.automation_tab.refresh)()

    # ---------- Speichern ----------

    def _save_name(self) -> bool:
        name = self.name.get_text().strip()
        if name and name != self.dev.name:
            self.main.store.update(self.dev, name=name)
            self.main.refresh_devices()
            self.automation_tab.refresh()   # Gerätename = Computername bei Neuinstallation/Anpassen
        return False

    def _save_notes(self) -> bool:
        buf = self.notes.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
        if text != self.dev.notes:
            self.main.store.update(self.dev, notes=text)
        return False

    def _on_close(self, *_a) -> bool:
        if getattr(self, "_pxe_timer", 0):
            GLib.source_remove(self._pxe_timer)
            self._pxe_timer = 0
        self._guest_stop()
        self._save_name()
        self._save_notes()
        self.main.device_windows.pop(self.dev.id, None)
        return False
