"""Gerätefenster (Doppelklick in der Geräteliste): Kopf mit Zustand und „Aktionen ▾“, Hinweisbalken und sechs
Reiter nach device_layout (Übersicht, Aufträge & Verlauf, Images & Backups, Hardware & BIOS, Netzwerkstart,
Automatisierung)."""

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from okula_recovery import (archive, bitlocker_keys, bootkeys, demostore, device_layout, devices,  # noqa: E402
                            hwreport, imagecheck, fmt, inventory, inventory_export, jobs, nas, overview, pxelog, vm, warranty)
from okula_recovery.bios_tab import BiosTab  # noqa: E402
from okula_recovery.hw_tab import HwTab  # noqa: E402
from okula_recovery.automation_tab import AutomationTab  # noqa: E402
from okula_recovery.snapshot_tab import SnapshotTab  # noqa: E402
from okula_recovery.uikit import (ask_text, confirm, confirm_error, esc, numbered_section,  # noqa: E402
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


def card(title: str, child: Gtk.Widget) -> Gtk.Widget:
    """Karte im Reiter Übersicht: fetter Titel oben links, Inhalt darunter (Aussehen: CSS-Klasse card in ui.py)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.get_style_context().add_class("card")
    head = Gtk.Label(label=title, xalign=0)
    head.get_style_context().add_class("card-title")
    box.pack_start(head, False, False, 0)
    box.pack_start(child, True, True, 0)
    return box


def info_label(text: str, mono: bool = False) -> Gtk.Label:
    """Wert in einer Karte: bricht in der Spalte um, statt die Karte zu verbreitern."""
    label = Gtk.Label(label=text, xalign=0, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                      max_width_chars=40, hexpand=True)
    if mono:
        label.get_style_context().add_class("monospace")
    return label


def attach_row(grid: Gtk.Grid, row: int, title: str, value: Gtk.Widget) -> None:
    """Bezeichnung (grau) links, Wert rechts – so liest auch die Fernsteuerung (ui tree) die Felder."""
    key = Gtk.Label(label=title, xalign=0, yalign=0)
    key.get_style_context().add_class("status-idle")
    grid.attach(key, 0, row, 1, 1)
    grid.attach(value, 1, row, 1, 1)


def device_images(root, dev: devices.Device) -> list:
    """Disk-Images eines Geräts auf dem NAS (Metadaten source.device_id bzw. agent_id), neuestes zuerst.
    Für den Unterbereich Images und „VM mit dieser Hardware erstellen …“; läuft im Hintergrund (liest das NAS)."""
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
        self.set_default_size(1100, 720)
        self.main = main
        self.dev = dev
        self.connect("delete-event", self._on_close)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        root.pack_start(self._build_head(), False, False, 0)
        root.pack_start(self._build_notice(), False, False, 0)

        # Inhalte, die eigene Klassen sind; die übrigen baut _build_tabs
        self.snapshot_tab: SnapshotTab | None = SnapshotTab(main, dev) if dev.is_vm else None
        self.bios_tab = BiosTab(main, dev)
        self.hw_tab = HwTab(main, dev)
        self.automation_tab = AutomationTab(main, dev)
        root.pack_start(self._build_tabs(), True, True, 0)
        self._pxe_timer = GLib.timeout_add_seconds(PXE_TICK, self._pxe_tick)   # nur solange der Reiter offen ist
        self.add(root)

        self.refresh()
        self.refresh_jobs()
        self.load_images()
        self.load_snapshots()
        self.show_all()
        self.fit_overview()

    def _build_head(self) -> Gtk.Widget:
        """Kopf: LED, Name, Statusplakette und Stand; darunter Kurzdaten; rechts „Umbenennen …“ und „Aktionen ▾“."""
        head = Gtk.Box(spacing=10)
        self.led = Gtk.Image(valign=Gtk.Align.START)
        head.pack_start(self.led, False, False, 0)
        lines = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        top = Gtk.Box(spacing=10)
        self.name = Gtk.Label(xalign=0, selectable=True, ellipsize=Pango.EllipsizeMode.END)
        top.pack_start(self.name, False, False, 0)
        self.badge = Gtk.Label(xalign=0)
        top.pack_start(self.badge, False, False, 0)
        self.state = hint_label("")
        top.pack_start(self.state, False, False, 0)
        # Kennzeichen „Gastagent“ mit Antwort von guest-ping (im Hintergrund, alle GUEST_PING_EVERY s)
        self.guest_label: Gtk.Label | None = None
        self._guest_answer: bool | None = None
        self._guest_busy, self._guest_last, self._guest_timer = False, 0.0, 0
        if self.dev.is_vm:
            self.guest_label = Gtk.Label(xalign=0, no_show_all=True)
            self.guest_label.set_tooltip_text(vm.GUEST_AGENT_TIP)
            top.pack_start(self.guest_label, False, False, 0)
            self._guest_timer = GLib.timeout_add_seconds(GUEST_PING_EVERY, self._guest_tick)
            self.connect("destroy", lambda *_a: self._guest_stop())
        lines.pack_start(top, False, False, 0)
        self.summary = hint_label("")
        self.summary.set_selectable(True)
        lines.pack_start(self.summary, False, False, 0)
        head.pack_start(lines, True, True, 0)

        self.actions_menu = Gtk.Menu()     # Inhalt: _fill_actions bei jedem refresh_head
        actions = Gtk.MenuButton(label="Aktionen ▾", popup=self.actions_menu, use_popover=False,
                                 valign=Gtk.Align.START)
        actions.set_tooltip_text("Aufträge, Neustart und weitere Aktionen für dieses Gerät")
        head.pack_end(actions, False, False, 0)
        rename = Gtk.Button(label="Umbenennen …", valign=Gtk.Align.START)
        rename.set_tooltip_text("Bezeichnung des Geräts ändern")
        rename.connect("clicked", lambda _b: self._rename())
        head.pack_end(rename, False, False, 0)
        return head

    def _fill_actions(self) -> None:
        """„Aktionen ▾“: dasselbe Menü wie im Hauptfenster, darunter Vorlagen und VM bzw. Zwilling."""
        menu, main, dev = self.actions_menu, self.main, self.dev
        main.fill_device_menu(menu, dev)
        menu.append(Gtk.SeparatorMenuItem())
        menu.append(main.send_preset_item(dev))
        if dev.is_vm:
            menu.append(Gtk.SeparatorMenuItem())
            main.menu_heading(menu, "Virtuelle Maschine")
            main.append_vm_items(menu, dev, skip=frozenset({"shutdown", "reboot-windows", "reboot-agent"}))
        elif not demostore.is_demo_device(dev):        # digitaler Zwilling: nicht für VMs und das Demo-Gerät
            menu.append(Gtk.SeparatorMenuItem())
            why = main.twin_why(dev)
            item = Gtk.MenuItem(label="VM mit dieser Hardware erstellen …", sensitive=not why)
            item.set_tooltip_text(why or "Virtuelle Maschine mit Hersteller, Modell, BIOS, CPU, RAM, Disk und "
                                         "Firmware dieses Geräts anlegen – auf Wunsch mit dem letzten Image")
            item.connect("activate", lambda _i: main.vm_twin(self.dev))
            menu.append(item)
        menu.show_all()

    def _build_notice(self) -> Gtk.Widget:
        """Gelber Hinweisbalken, solange das Gerät nicht verbunden bzw. die VM aus ist (Inhalt: refresh_head)."""
        self.notice = Gtk.InfoBar(no_show_all=True)
        self.notice.set_message_type(Gtk.MessageType.WARNING)
        self.notice_text = Gtk.Label(xalign=0, wrap=True)
        area = self.notice.get_content_area()
        area.pack_start(self.notice_text, True, True, 0)
        self.notice_buttons: dict[str, Gtk.Button] = {}
        for key, label in (("wake", device_layout.WAKE_LABEL), ("wake-agent", device_layout.WAKE_AGENT_LABEL),
                           ("vm-start", device_layout.VM_START_LABEL)):
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda _b, k=key: self._on_notice(k))
            area.pack_start(b, False, False, 0)
            self.notice_buttons[key] = b
        # no_show_all hält den Balken beim show_all des Fensters verborgen – dafür den Inhalt hier selbst zeigen;
        # ein- und ausgeblendet wird der Balken in refresh_head mit show()/hide()
        area.show_all()
        return self.notice

    def _on_notice(self, key: str) -> None:
        if key == "vm-start":
            self._vm_action("start")
        else:
            self.main.wake_device(self.dev, with_agent=key == "wake-agent")

    def _build_tabs(self) -> Gtk.Widget:
        """Reiter und Unterbereiche nach device_layout; Laden beim Anzeigen über _on_page_shown."""
        builders = {"jobs": self._build_jobs, "history": self._build_history, "images": self._build_images,
                    "backups": self._build_backups, "snapshots": lambda: self.snapshot_tab,
                    "hwtest": lambda: self.hw_tab, "bios": lambda: self.bios_tab, "network": self._build_network,
                    "automation": lambda: self.automation_tab}
        self.tab_pages = device_layout.device_tabs(self.dev.is_vm)
        self.stacks: dict[int, Gtk.Stack] = {}
        self.tabs = Gtk.Notebook()
        for n, (tab, pages) in enumerate(self.tab_pages):
            if tab == device_layout.OVERVIEW_TAB:            # Karten in zwei Spalten, alles zusammen scrollbar
                page = Gtk.ScrolledWindow(hexpand=True, vexpand=True, propagate_natural_height=True,
                                          hscrollbar_policy=Gtk.PolicyType.NEVER)
                page.add(self._build_overview())
            elif len(pages) == 1:
                page = builders[pages[0][0]]()
            else:
                stack = Gtk.Stack()
                for key, title in pages:
                    stack.add_titled(builders[key](), key, title)
                stack.connect("notify::visible-child-name",
                              lambda s, _p: self._on_page_shown(s.get_visible_child_name()))
                page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                page.pack_start(Gtk.StackSwitcher(stack=stack, halign=Gtk.Align.CENTER, margin_top=6),
                                False, False, 0)
                page.pack_start(stack, True, True, 0)
                self.stacks[n] = stack
            self.tabs.append_page(page, Gtk.Label(label=tab))
        self.tabs.connect("switch-page", lambda _n, _p, num: self._on_page_shown(self._page_key(num)))
        return self.tabs

    def _page_key(self, num: int) -> str:
        """Schlüssel des sichtbaren Inhalts im Reiter num (bei Unterbereichen der gewählte)."""
        if num in self.stacks:
            return self.stacks[num].get_visible_child_name() or ""
        return self.tab_pages[num][1][0][0]

    def _on_page_shown(self, key: str) -> None:
        """Inhalte, die erst beim Anzeigen laden: Snapshots, BIOS (einmal von selbst lesen), Netzwerkstart-Protokoll."""
        if key == "snapshots":
            self.load_snapshots()
        elif key == "bios":
            self._bios_auto()
        elif key == "network":
            self.refresh_pxe_log()

    def show_page(self, key: str) -> None:
        """Reiter und Unterbereich eines Inhalts wählen (Schlüssel aus device_layout.DEVICE_TABS)."""
        n, key = device_layout.locate(key, self.dev.is_vm)
        if n in self.stacks:
            self.stacks[n].set_visible_child_name(key)
        self.tabs.set_current_page(n)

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
        self.no_jobs = Gtk.Label(label="Noch keine Aufträge in dieser Sitzung. Aufträge oben über „Aktionen ▾“ "
                                       "starten, z. B. „Disk-Image erstellen …“.", xalign=0, wrap=True,
                                 no_show_all=True)  # Sichtbarkeit steuert refresh_jobs, nicht show_all
        self.no_jobs.get_style_context().add_class("status-idle")
        box.pack_start(self.no_jobs, False, False, 0)
        return box

    def _build_overview(self) -> Gtk.Widget:
        """Karten wie im Entwurf: links Gerät, rechts Windows · Zustand · Netzwerk & Kennung; darunter Disks und
        Notizen, „Als PDF …“ unten rechts. Fenstergrösse richtet sich danach (fit_overview)."""
        self.overview_grid = Gtk.Grid(column_spacing=12, row_spacing=12, margin=6, column_homogeneous=True)
        self.card_grids = {name: Gtk.Grid(column_spacing=12, row_spacing=3)
                           for name in (overview.CARD_DEVICE, overview.CARD_WINDOWS, overview.CARD_STATE,
                                        overview.CARD_NETWORK)}
        self.overview_grid.attach(card(overview.CARD_DEVICE, self.card_grids[overview.CARD_DEVICE]), 0, 0, 1, 1)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for name in (overview.CARD_WINDOWS, overview.CARD_STATE, overview.CARD_NETWORK):
            right.pack_start(card(name, self.card_grids[name]), False, False, 0)
        self.overview_grid.attach(right, 1, 0, 1, 1)
        self.overview_grid.attach(card("Disks", self._build_disks()), 0, 1, 1, 1)
        self.overview_grid.attach(card("Notizen", self._build_notes()), 1, 1, 1, 1)
        pdf = Gtk.Button(label="Als PDF …", halign=Gtk.Align.END)
        pdf.connect("clicked", lambda _b: self.save_overview_pdf())
        if inventory_export.pdf_available():
            pdf.set_tooltip_text("Übersicht als PDF-Datenblatt speichern (A4, Windows-Schlüssel maskiert)")
        else:
            pdf.set_sensitive(False)
            pdf.set_tooltip_text("PDF braucht python3-reportlab – sudo ./install.sh ausführen")
        self.overview_grid.attach(pdf, 1, 2, 1, 1)
        return self.overview_grid

    def _build_disks(self) -> Gtk.Widget:
        # halbe Breite: Seriennummer, Partitionen und Temperatur nur im Tooltip (Spalte 6), Spalte 7 = Index im
        # Inventar (für Rechtsklick „Geschützt“)
        self.disk_view, self.disk_store = table(["🔒", "Disk", "Modell", "Grösse", "SMART", "Stunden"],
                                                (str,) * 7 + (int,), expand=2)
        self.disk_view.set_tooltip_column(6)
        self.disk_view.connect("button-press-event", self._on_disk_button)
        remember_columns(self.disk_view, "geraet_disks", {"Modell": 180})
        return self.disk_view            # ohne eigenes Scrollen: der Reiter Übersicht scrollt als Ganzes

    def _build_notes(self) -> Gtk.Widget:
        self.notes = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=6, right_margin=6, top_margin=4,
                                  bottom_margin=4)
        self.notes.set_size_request(-1, 60)
        self.notes.get_buffer().set_text(self.dev.notes)
        self.notes.connect("focus-out-event", lambda *_a: self._save_notes())
        frame = Gtk.Frame(shadow_type=Gtk.ShadowType.IN, vexpand=True)
        frame.add(self.notes)
        return frame

    def _build_history(self) -> Gtk.Widget:
        self.history_view, self.history_store = table(["Zeit", "Ereignis", "Ergebnis"], (str, str, str), expand=1)
        remember_columns(self.history_view, "geraet_verlauf", {"Ereignis": 420})
        return scrolled(self.history_view)

    def fit_overview(self) -> None:
        """Fenster so hoch öffnen, dass die ganze Übersicht ohne Scrollen sichtbar ist (höchstens Bildschirmhöhe)."""
        width, height = self.get_size()
        display = Gdk.Display.get_default()
        monitor = display.get_monitor_at_window(self.get_window()) if self.get_window() else \
            display.get_primary_monitor() or display.get_monitor(0)
        area = monitor.get_workarea() if monitor else None
        max_h = area.height - 60 if area else 1000     # Platz für Titelleiste/Panel
        max_w = area.width - 40 if area else 1400
        # Breite: Standard 1100, breiter nur wenn die Karten es brauchen; Höhe passend zu dieser Breite
        grid_w = self.overview_grid.get_preferred_width()[1] + 60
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
        """Nur Kopf, Hinweisbalken und „Aktionen ▾“ – günstig genug für jeden Beacon und Fortschritt."""
        dev, main = self.dev, self.main
        agent = main.online_agent(dev)
        running = dev.is_vm and main.vm_state(dev) == "running"
        self.set_title(f"Gerät – {dev.name}")
        self.led.set_from_icon_name("okula-led-on" if agent else "okula-led-off", Gtk.IconSize.LARGE_TOOLBAR)
        self.name.set_markup(f'<span size="x-large" weight="bold">{esc(dev.name)}</span>')
        text, color = device_layout.badge(agent is not None, dev.is_vm, running)
        self.badge.set_markup(f'<span foreground="{color}" weight="bold">{esc(text)}</span>')
        self.state.set_text(device_layout.state_text(agent.ip if agent else "",
                                                     main.device_status(dev) if agent else "", dev.last_seen,
                                                     dev.is_vm))
        self.summary.set_text(device_layout.summary(dev.inventory, dev.os_name, dev.hardware))
        if not self.actions_menu.get_visible():    # offenes Menü nicht unter der Maus umbauen
            self._fill_actions()
        why_wake, why_agent = main.wake_options(dev)   # gleiche Regel wie im Reiter Netzwerkstart
        start_why = next((e[3] for e in main.vm_actions(dev) if e and e[0] == "start"), "") if dev.is_vm else ""
        notice = device_layout.notice(agent is not None, dev.is_vm, running, demostore.is_demo_device(dev),
                                      why_wake, why_agent, start_why)
        if notice is None:
            self.notice.hide()
        else:
            self.notice_text.set_text(notice[0])
            self.notice.show()          # show_all() wirkt bei no_show_all nicht auf den Balken selbst
            shown = {key: (why, tip) for key, _label, why, tip in notice[1]}
            for key, b in self.notice_buttons.items():
                b.set_visible(key in shown)
                if key in shown:
                    b.set_sensitive(not shown[key][0])
                    b.set_tooltip_text(shown[key][0] or shown[key][1])
        if dev.is_vm:
            self._guest_show()
            if self.snapshot_tab is not None:
                self.snapshot_tab.refresh_buttons()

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
        """Alle Karten der Übersicht neu füllen (Zuordnung aus overview.overview_cards)."""
        inv, dev = self.dev.inventory, self.dev
        # Tooltips zu „Grafikkarte …“ / „Speicher-Controller …“ (Text kommt aus overview_rows)
        pci_tips = {k: tip for k, _v, tip in inventory.gpu_rows(inv) + inventory.storage_rows(inv) if tip}
        state = {k: (v, st) for k, v, st in overview.state_rows(dev)}
        guest_agent, original = self._overview_context()
        for name, rows in overview.overview_cards(dev, guest_agent, original.name if original else None):
            grid = self.card_grids[name]
            for child in grid.get_children():
                grid.remove(child)
            row = 0
            for k, v in rows:
                if k == "Windows-Schlüssel":
                    self._key_row(grid, row)
                    row += 1 + self._bitlocker_row(grid, row + 1)
                    continue
                if k == "Garantie bis":
                    self._warranty_row(grid, row)
                elif name == overview.CARD_STATE and k in state:
                    val = Gtk.Label(xalign=0, selectable=True, wrap=True, max_width_chars=40)
                    val.set_markup(f'<span foreground="{hwreport.COLOR[state[k][1]]}" weight="bold">{esc(v)}</span>')
                    attach_row(grid, row, k, val)
                elif k == "Zwilling von" and dev.is_vm and original is not None:     # anklickbar → Gerät öffnen
                    val = Gtk.Label(xalign=0)
                    val.set_markup(f'<a href="geraet">{GLib.markup_escape_text(original.name)}</a>')
                    val.set_tooltip_text("Gerätefenster des Originals öffnen")
                    val.connect("activate-link", lambda _l, _u, o=original: (self.main.open_device(o), True)[1])
                    attach_row(grid, row, k, val)
                else:
                    val = info_label(v or "–")
                    if k in pci_tips:
                        val.set_tooltip_text(pci_tips[k])
                    attach_row(grid, row, k, val)
                row += 1
            grid.show_all()

    def _overview_context(self) -> tuple[bool, devices.Device | None]:
        """(Gastagent aktiv, Originalgerät bei VM-Zwilling) – für Anzeige und PDF gleich."""
        if not self.dev.is_vm:
            return False, None
        return bool(self.main.vm_guest_agent(self.dev)), self.main.store.devices.get(self.dev.vm.get("twin_of", ""))

    def save_overview_pdf(self) -> None:
        dlg = Gtk.FileChooserDialog(title="Übersicht als PDF speichern", transient_for=self,
                                    action=Gtk.FileChooserAction.SAVE)
        dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Speichern", Gtk.ResponseType.OK)
        dlg.set_do_overwrite_confirmation(True)
        dlg.set_current_name(overview.file_name(self.dev))
        if dlg.run() == Gtk.ResponseType.OK:
            path = Path(dlg.get_filename())
            guest_agent, original = self._overview_context()
            try:
                overview.write_pdf(path, self.dev, overview.sheet_rows(self.dev, guest_agent,
                                                                       original.name if original else None))
                self.main.status(f"Übersicht gespeichert: {path}")
            except ImportError:
                confirm_error(self, "PDF braucht python3-reportlab – sudo ./install.sh ausführen")
            except OSError as e:
                confirm_error(self, f"Nicht gespeichert: {e}")
        dlg.destroy()

    # ---------- BitLocker-Schlüssel ----------

    def _bitlocker_row(self, grid: Gtk.Grid, row: int) -> bool:
        """„BitLocker-Schlüssel hinterlegt: ja/nein“ – nur bei BitLocker laut Inventar oder hinterlegtem Schlüssel
        (True = Zeile gezeigt). Der Schlüssel selbst wird nie angezeigt; der Stand kommt vom Root-Helfer."""
        state = getattr(self, "_bl_state", None)          # None = noch nicht gefragt, bool, str = Fehler
        if state is None and not getattr(self, "_bl_busy", False) and bitlocker_keys.available():
            self._bl_query()
        parts = bitlocker_keys.inventory_partitions(self.dev.inventory)
        if not parts and state is not True:
            return False
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        if not bitlocker_keys.available():
            text = "nein – Root-Helfer fehlt (install.sh erneut ausführen)"
        elif isinstance(state, str):
            text = f"unbekannt ({state})"
        else:
            text = {True: "ja", False: "nein", None: "wird gelesen …"}[state]
        column.pack_start(info_label(text), False, False, 0)
        box = Gtk.Box(spacing=6)
        column.pack_start(box, False, False, 0)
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
        attach_row(grid, row, "BitLocker-Schlüssel hinterlegt", column)
        return True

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
        gear.set_tooltip_text("Netzwerkstart einrichten, ein-/ausschalten (Medien →Netzwerkstart (PXE))")
        gear.connect("clicked", lambda _b: self.main.open_pxe_dialog())
        box.pack_end(gear, False, False, 0)
        self.update_netboot()
        return box

    def _build_network(self) -> Gtk.Widget:
        """Reiter „Netzwerkstart“: Netzwerkstart, Netzwerkkarten, Wake-on-LAN, Netzwerkstart zuerst."""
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
                "Einschalten, Ausschalten und Bildschirm über „Aktionen ▾“ oben (oder Rechtsklick in der Geräteliste). "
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
        """Unterbereich BIOS angezeigt: einmal von selbst lesen, wenn noch nichts gespeichert und das Gerät verbunden ist."""
        if not self.dev.bios and self.bios_tab.connected() is not None:
            self.bios_tab.read()
        return False

    def _pxe_tick(self) -> bool:
        if self.get_visible() and self._page_key(self.tabs.get_current_page()) == "network":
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

    def _key_row(self, grid: Gtk.Grid, row: int) -> None:
        """Windows-Produktschlüssel: maskiert, auf Wunsch anzeigen/kopieren, von Hand hinterlegen."""
        key, source = self.dev.windows_key
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)    # Knöpfe unter dem Text: halbe Breite
        text = info_label(overview.key_text(self.dev), mono=True)
        column.pack_start(text, False, False, 0)
        box = Gtk.Box(spacing=6)
        column.pack_start(box, False, False, 0)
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
        attach_row(grid, row, "Windows-Schlüssel", column)

    def _warranty_row(self, grid: Gtk.Grid, row: int) -> None:
        """Garantie: Datum (gelb ≤ 90 Tage, rot abgelaufen), Abfragen beim Hersteller, „Garantie bis“ von Hand."""
        w = self.dev.warranty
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
                                 + (" (Schlüssel in Datei →Einstellungen)" if vendor in warranty.KEY_VENDORS else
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
        attach_row(grid, row, "Garantie bis", box)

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
            tip = (f"Seriennummer: {disk.get('serial') or '–'}\nPartitionen: {parts or 'leer'}\n"
                   f"Temperatur: {str(sm['temperature']) + ' °C' if sm.get('temperature') else '–'}\n\n"
                   + (PROTECTED_TIP if locked else "Rechtsklick: Geschützt (nie als Ziel)"))
            self.disk_store.append(["🔒" if locked else "", disk.get("name", ""), disk.get("model", ""),
                                    fmt.size(disk.get("size")), health, str(sm.get("power_on_hours") or "–"),
                                    GLib.markup_escape_text(tip), i])

    def _on_disk_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if not hit:
            return False
        view.get_selection().select_path(hit[0])
        disks = self.dev.inventory.get("disks") or []
        index = self.disk_store[hit[0]][7]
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
        self.show_page("jobs")
        self.present()

    def show_automation(self) -> None:
        self.automation_tab.reload()
        self.show_page("automation")
        self.present()

    def refresh_automation(self, reload: bool = False) -> None:
        (self.automation_tab.reload if reload else self.automation_tab.refresh)()

    # ---------- Speichern ----------

    def _rename(self) -> None:
        name = (ask_text(self, "Gerät umbenennen", "Bezeichnung des Geräts:", self.dev.name) or "").strip()
        if name and name != self.dev.name:
            self.main.store.update(self.dev, name=name)
            self.main.refresh_devices()
            self.automation_tab.refresh()   # Gerätename = Computername bei Neuinstallation/Anpassen
            self.refresh_head()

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
        self._save_notes()
        self.main.device_windows.pop(self.dev.id, None)
        return False
