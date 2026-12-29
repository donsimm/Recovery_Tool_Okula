"""GTK-3-Oberfläche: Menüleiste, Hauptreiter Geräte · Images & OS · Backups · NAS-Dateien, Statusleiste unten."""

from __future__ import annotations

import atexit
import json
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, GObject, Gtk, Pango  # noqa: E402

from okula_recovery import (__version__, agentclient, archive, automation, backups, bandwidth,  # noqa: E402
                            bitlocker_keys, clonezilla, config, control, demostore, device_layout, devices, discovery, distribute, fmt, hintergrund,
                            imagecheck, jobs, menus, nas, nasfiles, oslib, projekt, pxestatus, usbjobs, vm, warranty, wintweaks, wire, wol)
from okula_recovery.automation_tab import SendFoldersDialog, SettingsDialog, WindowsTweakDialog  # noqa: E402
from okula_recovery.inventory_dialog import InventoryExportDialog  # noqa: E402
from okula_recovery.imagecheck_dialog import CheckWindow  # noqa: E402
from okula_recovery.backup_dialogs import (BackupDetailsDialog, BackupDialog, RestoreFilesDialog,  # noqa: E402
                                           edit_note)
from okula_recovery.device_window import DeviceWindow, device_images  # noqa: E402
from okula_recovery.copy_dialog import CopyDialog  # noqa: E402
from okula_recovery.help_window import HelpWindow  # noqa: E402
from okula_recovery.settings_dialogs import ExportDialog, import_settings  # noqa: E402
from okula_recovery.pxe_dialog import PxeDialog  # noqa: E402
from okula_recovery.stick_dialog import helper_subcommand, run_helper  # noqa: E402
from okula_recovery.loadbar import LoadBar  # noqa: E402
from okula_recovery.usb_dialogs import CloneDialog, FormatDialog, UsbJobsBar  # noqa: E402
from okula_recovery.vm_dialogs import (BLANK_AGENT, BLANK_ANYWAY, BLANK_ISO, HardwareDialog, IsoDialog,  # noqa: E402
                                       NewVmDialog, TwinDialog, ask_blank_disk)
from okula_recovery.image_dialog import ImageDialog  # noqa: E402
from okula_recovery.nas_dialog import NasDialog  # noqa: E402
from okula_recovery.os_dialogs import (BootStickDialog, InstallDialog, IsoDetailsDialog, UploadDialog,  # noqa: E402
                                       choose_isos)
from okula_recovery.restore_dialog import RestoreDialog  # noqa: E402
from okula_recovery.stick_dialog import StickDialog  # noqa: E402
from okula_recovery.uikit import (ask_text, color_dot_cell, confirm, confirm_error, folder_color_item,  # noqa: E402
                                  esc, make_tree, menu_item, open_url, power_tip, remember_columns,
                                  rgba_hex, run_async, scrolled, svg_pixbuf)
from okula_recovery import folder_colors  # noqa: E402
from okula_recovery import neustart  # noqa: E402

ASSETS = Path(__file__).resolve().parent / "assets"
NAS_POLL = 30  # Sekunden zwischen den NAS-Statusabfragen

# Icons im Image-Baum je nach Herkunft (eigene SVGs in assets/icons, siehe App.do_activate)
IMAGE_ICONS = {"Disk-Image": "okula-image", "Clonezilla": "okula-image-clonezilla"}
FILE_IMAGE_ICON = "text-x-generic-symbolic"
OS_ICONS = {"windows": "okula-os-windows", "linux": "okula-os-linux", "other": "okula-os-other"}

# Gerät gilt als getrennt, wenn so lange kein Beacon seines Agents kam
AGENT_TIMEOUT = 15
INV_RETRY = 30             # Inventar nicht lesbar und Gerät unbekannt: so lange bis zum nächsten Versuch (s)
TWIN_AGENT_TIMEOUT = 300   # Zwilling bestücken: so lange auf den Agent in der VM warten (s)
VM_POLL = 5  # Sekunden zwischen den Zustandsabfragen der VMs (ein virsh-Aufruf für alle)
AUTOMATION_TICK = 60       # Sekunden: Automatisierung nach 3 Tagen wieder einschalten
EXPIRE_AGENTS_EVERY = 5    # Sekunden zwischen den Prüfungen auf getrennte Agents
DEMO_CHECK_MS = 2000       # Millisekunden bis zur Prüfung des Demo-Geräts
BOOTORDER_CHECK_DELAY = 3  # Sekunden bis zur Prüfung der Boot-Reihenfolge
REBOOT_ASK_MS = 500        # Millisekunden zwischen den Prüfungen vor der Neustart-Frage
VM_OFF = ("shut off", "crashed")
VM_ON = ("running", "paused", "in shutdown", "idle", "blocked", "pmsuspended")

# Menüleiste und Geräteaktionen stehen in menus.py (ohne GTK, auch für tests/test_help.py)
DEMO_LABEL, MENU_LABELS = menus.DEMO_LABEL, menus.MENU_LABELS
TAB_DEVICES, TAB_IMAGES, TAB_FILES = 0, 1, 3   # Stelle in menus.MAIN_TABS

CSS = b"""
.status-ok { color: #2e7d32; font-weight: bold; }
.status-fail { color: #c62828; font-weight: bold; }
.status-idle { color: #757575; }
.warranty-ok { color: #2e7d32; }
.warranty-warn { background-color: #fff3b0; color: #6d5200; font-weight: bold; padding: 1px 4px; }
.warranty-expired { background-color: #c62828; color: #ffffff; font-weight: bold; padding: 1px 4px; }
.nas-bar { padding: 4px 8px; border-radius: 4px; background-color: alpha(currentColor, 0.06); }
.device-name { font-weight: bold; font-size: 120%; }
/* Karten im Reiter Uebersicht des Geraetefensters */
.card { background-color: @theme_base_color; border: 1px solid alpha(currentColor, 0.18); border-radius: 6px;
    padding: 10px 12px; }
.card-title { font-weight: bold; }
.load-name { color: #757575; font-size: 90%; }
.load-value { font-weight: bold; font-size: 90%; font-feature-settings: "tnum"; }
.load-high { color: #c62828; }
/* Fortschritt gruen: Balken in Listen (Geraete, Auftraege; auch markierte Zeile) und in Dialogen */
treeview.view.progressbar, treeview.view .progressbar,
treeview.view.progressbar:selected, treeview.view .progressbar:selected,
treeview.view.progressbar:selected:focus, treeview.view .progressbar:selected:focus {
    background-color: #2e7d32; background-image: none; border-color: #1b5e20; color: #ffffff; }
treeview.view.trough, treeview.view .trough, treeview.view.trough:selected, treeview.view .trough:selected,
treeview.view.trough:selected:focus, treeview.view .trough:selected:focus {
    background-color: #e0e0e0; background-image: none; border-color: #bdbdbd; }
progressbar progress { background-color: #2e7d32; background-image: none; border-color: #1b5e20; }
/* Fehler: roter Balken (Zelle nicht sensitive) */
treeview.view.progressbar:disabled, treeview.view .progressbar:disabled,
treeview.view.progressbar:disabled:selected, treeview.view .progressbar:disabled:selected {
    background-color: #c62828; background-image: none; border-color: #8e0000; color: #ffffff; }
progressbar.error progress { background-color: #c62828; border-color: #8e0000; }
/* Schritt-Nummer im Kreis (Reiter Automatisierung) */
.step-number { background-color: #455a64; color: #ffffff; font-weight: bold; border-radius: 12px;
    min-width: 24px; min-height: 24px; padding: 0 2px; }
/* Bandbreite: Tage im Zeitfenster hell (begrenzt), uebrige dunkel (unbegrenzt) */
.bw-day { background-image: none; background-color: #9e9e9e; color: #3a3a3a; box-shadow: none; }
.bw-day:hover { background-color: #b0b0b0; }
.bw-day:checked { background-color: #fafafa; color: #1a1a1a; font-weight: bold; }
.bw-day:checked:hover { background-color: #ffffff; }
.bw-day:disabled { opacity: 0.45; }
/* Automatisierung pausiert: Haekchen in der Geraeteliste ausgegraut */
treeview.view check:disabled, treeview.view check:checked:disabled, treeview.view check:disabled:selected {
    background-image: none; background-color: #d6d6d6; border-color: #b0b0b0; color: #8a8a8a; box-shadow: none; }
"""


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application):
        super().__init__(application=app, title="Okula Recovery Tool")
        self.set_default_size(1280, 760)
        self.maximize()  # Arbeitsplatz-Tool: ganzer Bildschirm, F11 = Vollbild ohne Titelleiste
        self._fullscreen = False
        self.connect("key-press-event", self._on_key)
        self.connect("window-state-event", self._on_window_state)
        self.connect("delete-event", self._on_delete)
        self.cfg = config.load()
        self.key = agentclient.load_or_create_key()
        self.store = devices.DeviceStore()          # erfasste Geräte, lokal auf dem Server
        self.control: control.Server | None = None  # Test-Fernsteuerung, nur wenn eingeschaltet
        self.jobs = jobs.JobManager(on_change=lambda job: GLib.idle_add(self._on_job_change, job))
        # Bandbreite: ein Limiter für alle Datenströme zu den Agents; Grenze wird bei jeder Portion
        # aus self.cfg gelesen – Änderungen und Zeitfenster wirken sofort, auch auf laufende Aufträge
        self.jobs.start_note = lambda: bandwidth.describe(self.cfg.bandwidth)
        self.jobs.guard = self._protected_guard
        wire.set_limiter(bandwidth.Limiter(self.bandwidth_rate, lambda _rate: self.jobs.rebase()))
        self.automation = automation.Engine(self.store, self.jobs, self.key, self._nas_root, lambda: self.cfg,
                                            lambda dev_id: GLib.idle_add(self._on_automation_change, dev_id),
                                            root_for=self.root_for,
                                            snapshot=lambda dev: self.vm_auto_snapshot(dev, "Automatisierung"))
        self._demo_backups: dict[str, backups.BackupInfo] = {}   # Backups des Demo-Geräts (Demo-Speicher)
        self._image_tree: archive.Tree | None = None   # zuletzt gelesene Images (für die Automatisierung)
        self.demo_proc: subprocess.Popen | None = None  # Demo-Gerät (simulierter Agent auf diesem Server)
        self.connect("destroy", lambda *_a: self.set_demo(False))
        atexit.register(lambda: self.demo_proc is not None and self.demo_proc.poll() is None
                        and self.demo_proc.terminate())
        self.agents: dict[str, discovery.AgentInfo] = {}  # Agent-ID → letzter Beacon (nur verbundene)
        self.device_of_agent: dict[str, str] = {}   # Agent-ID → Geräte-ID
        self.online: dict[str, str] = {}            # Geräte-ID → Agent-ID der verbundenen Geräte
        self.inv_seen: dict[str, int] = {}          # Agent-ID → zuletzt geholte Inventar-Version
        self.inv_pending: set[str] = set()
        self.inv_retry: dict[str, float] = {}       # Agent-ID → frühester neuer Inventar-Versuch
        self.unknown_noted: set[str] = set()        # Agents ohne Steuerdienst, schon gemeldet
        self.device_windows: dict[str, DeviceWindow] = {}
        self._win_state: dict[str, tuple] = {}
        self._devices_loaded = False
        self._dev_expand_after: str | None = None
        self.nas_state = ""          # letzter NAS-Zustand, um Wechsel zu erkennen
        # eingehängt? nur im Hintergrund ermittelt (CIFS kann hängen), _nas_root() liest den Zwischenspeicher
        self.nas_mount = hintergrund.NasMount()
        self._images_run = hintergrund.Laufnummer()     # ältere Ergebnisse verwerfen
        self._folder_run = hintergrund.Laufnummer()
        self.nas_dialog: NasDialog | None = None
        self.copies: set = set()     # laufende Kopien aufs NAS (Fenster)
        self.pxe_dialog = None
        # Zustand des Netzwerkstarts im Hintergrund lesen (systemctl nie im GTK-Hauptthread)
        self.netboot = pxestatus.NetbootStatus(post=GLib.idle_add, on_change=self._on_netboot_status)
        self.netboot.load_now()
        self.project_server = None   # Projektübersicht: Webserver erst beim ersten Aufruf
        self.virsh = vm.Virsh()
        self.vm_states: dict[str, str] = {}        # libvirt-Name → Zustand (alle VM_POLL s)
        self.vm_loaded = False                     # Zustände mindestens einmal gelesen
        self.vm_error = ""
        self._vm_polling = False
        self.vm_viewers: dict[str, subprocess.Popen] = {}   # Bildschirm-Fenster (virt-viewer) je VM
        self.vm_snap_busy: set[str] = set()        # VMs mit laufendem Snapshot-Vorgang (Löschen dauert)

        header = Gtk.HeaderBar(title="Recovery Tool", subtitle=f"Version {__version__}",
                               show_close_button=True)
        self.logo = Gtk.Image(margin_start=6, margin_end=6)
        header.pack_start(self.logo)
        header.connect("style-updated", self._update_logo)
        icon = svg_pixbuf(ASSETS / "okula-emblem.svg", 128)
        if icon:
            self.set_icon(icon)
            Gtk.Window.set_default_icon(icon)
        self.set_titlebar(header)

        self.statusbar = Gtk.Statusbar()
        status_row = self._build_status_row()      # vor den Reitern: Pause-Knopf und NAS-Anzeige gibt es dann schon
        self.main_tabs = self._build_main_tabs()
        self.usb_jobs = UsbJobsBar(self, self.jobs)   # Auftragsliste „USB-Vorgänge“ (nur wenn welche da)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.pack_start(self._build_menubar(), False, False, 0)
        root.pack_start(self.main_tabs, True, True, 0)
        root.pack_start(self.usb_jobs, False, False, 0)
        root.pack_start(status_row, False, False, 0)
        self.add(root)

        merged = self.store.merge_duplicates()   # doppelt erfasst (z. B. nach einem Import): zusammenführen
        self.refresh_devices()
        if merged:
            self.status(f"Doppelt erfasste Geräte zusammengeführt: {', '.join(merged)}")
        self._start_listener()
        # beim Start einmal mit gespeicherten Zugangsdaten einhängen. Nicht refresh_nas_status direkt übergeben:
        # es gibt True zurück (für den 30-s-Timer), und idle_add würde es dann pausenlos wiederholen.
        GLib.idle_add(lambda: (self.refresh_nas_status(auto_mount=True), False)[1])
        GLib.timeout_add_seconds(NAS_POLL, self.refresh_nas_status)
        GLib.idle_add(lambda: (self.sync_netboot(), False)[1])  # Freigabeliste nach Geräteänderungen nachführen
        GLib.timeout_add_seconds(pxestatus.POLL_SECONDS, self.netboot.poll)   # liest im Hintergrund
        GLib.timeout_add_seconds(AUTOMATION_TICK, self._automation_tick)    # Automatisierung nach 3 Tagen wieder einschalten
        GLib.idle_add(lambda: (self.vm_poll(), False)[1])
        GLib.timeout_add_seconds(VM_POLL, lambda: (self.vm_poll(), True)[1])
        self._start_control()

    def _start_control(self) -> None:
        """Test-Fernsteuerung (Unix-Socket), nur wenn eingeschaltet; ein Fehler stört den Start nicht."""
        if not control.enabled(self.cfg):
            return
        server = control.Server(self)
        try:
            server.start()
        except (OSError, control.ControlError) as e:
            self.status(f"Fernsteuerung nicht gestartet: {e}")
            return
        self.control = server
        self.connect("destroy", lambda *_a: server.stop())
        atexit.register(server.stop)

    # ---------- Menüleiste ----------

    def _build_menubar(self) -> Gtk.MenuBar:
        accel = Gtk.AccelGroup()
        self.add_accel_group(accel)
        self.menu_items: dict[str, Gtk.MenuItem] = {}
        self.help_window: HelpWindow | None = None

        def menu(title: str, entries) -> Gtk.MenuItem:
            top = Gtk.MenuItem.new_with_mnemonic(title)
            sub = Gtk.Menu()
            for entry in entries:
                if entry is None:
                    sub.append(Gtk.SeparatorMenuItem())
                    continue
                label, handler, shortcut = entry
                item = Gtk.MenuItem.new_with_mnemonic(label)
                item.connect("activate", lambda _i, h=handler: h())
                if shortcut:
                    key, mods = Gtk.accelerator_parse(shortcut)
                    item.add_accelerator("activate", accel, key, mods, Gtk.AccelFlags.VISIBLE)
                self.menu_items[label.replace("_", "")] = item
                sub.append(item)
            top.set_submenu(sub)
            return top

        bar = Gtk.MenuBar()
        # Beschriftungen und Reihenfolge stehen in MENU_LABELS (auch für tests/test_help.py), hier nur die Aktionen
        actions = {
            "_NAS-Verbindung …": (self.open_nas_dialog, "<Control>n"),
            "_Einstellungen …": (self.open_settings, None),
            "_Agent-USB-Stick erstellen …": (lambda: StickDialog(self), None),
            "Inven_tar exportieren (CSV/PDF) …": (lambda: self.export_inventory(), None),
            "Einstellungen e_xportieren …": (lambda: ExportDialog(self).run_export(), None),
            "Einstellungen _importieren …": (self.on_import_settings, None),
            "_Beenden": (self.close, "<Control>q"),
            menus.OPEN_LABEL: (self.on_open_device, "<Control>o"),
            "_Restore-Stick aus Image …": (lambda: self.on_restore_stick(None), None),
            "IS_O hinzufügen …": (self.on_add_iso, None),
            "_Boot-Stick aus ISO …": (self.on_boot_stick, None),
            "_Netzwerkstart (PXE) …": (self.open_pxe_dialog, None),
            "_Images aktualisieren": (self.refresh_images, "F5"),
            "_USB klonen …": (lambda: CloneDialog(self), None),
            "USB _formatieren …": (lambda: FormatDialog(self), None),
            "Neue _virtuelle Maschine …": (self.vm_new, None),
            "_Software-Bibliothek …": (self.open_software_library, None),
            "Projektü_bersicht …": (self.open_project_overview, None),
            "Demo: nächster Auftrag mit _Fehler": (self.demo_fail_next, None),
            "Demo-Daten _zurücksetzen …": (self.reset_demo_data, None),
            "_So funktioniert das Tool": (self.show_help, "F1"),
            "_Tastenkürzel": (self.show_shortcuts, None),
            "Ü_ber Okula Recovery Tool": (self.show_about, None),
        }
        for label, key in menus.action_keys().items():
            actions[label] = (lambda k=key: self._with_device(lambda d: self.device_action(k, d)), None)
        for title, labels in MENU_LABELS.items():
            entries = [None if label is None else (label, *actions[label]) for label in labels
                       if label != DEMO_LABEL]
            bar.append(menu(title, entries))
        # Strg+1 … Strg+4: Hauptreiter wechseln
        for n in range(len(menus.MAIN_TABS)):
            key, mods = Gtk.accelerator_parse(f"<Control>{n + 1}")
            accel.connect(key, mods, Gtk.AccelFlags.VISIBLE,
                          lambda *_a, page=n: (self.main_tabs.set_current_page(page), True)[1])
        extras = bar.get_children()[list(MENU_LABELS).index("E_xtras")].get_submenu()
        self.demo_item = Gtk.CheckMenuItem.new_with_mnemonic(DEMO_LABEL)
        self.demo_item.set_tooltip_text("Simuliertes Gerät „DEMO-PC“ zum Vorführen – fasst keine echte Disk an")
        self.demo_item.connect("toggled", lambda i: self.set_demo(i.get_active()))
        extras.insert(self.demo_item, MENU_LABELS["E_xtras"].index(DEMO_LABEL))
        self.menu_items["Demo: nächster Auftrag mit Fehler"].set_sensitive(False)
        return bar

    def show_about(self) -> None:
        dlg = Gtk.AboutDialog(transient_for=self, modal=True, program_name="Okula Recovery Tool",
                              version=__version__, website="https://www.okula.ch", website_label="okula.ch",
                              comments="Disk-Images und Wiederherstellung von Maschinen im LAN – "
                                       "mit Agent-Stick, Restore-Stick und NAS.")
        logo = svg_pixbuf(ASSETS / "okula-logo.svg", 64)
        if logo:
            dlg.set_logo(logo)
        dlg.run()
        dlg.destroy()

    def open_project_overview(self) -> None:
        """Extras → Projektübersicht …: lokaler Webserver (127.0.0.1 + Token), Seite im Browser."""
        if self.project_server is None:
            from okula_recovery.projekt_server import ProjectServer
            server = ProjectServer(lambda: projekt.project_dir(config.load().project_dir))
            try:
                server.start()
            except OSError as e:
                confirm_error(self, f"Projektübersicht nicht gestartet: {e.strerror or e}")
                return
            self.project_server = server
        open_url(self, self.project_server.url)
        self.status("Projektübersicht im Browser geöffnet – Daten aus "
                    f"{projekt.project_dir(config.load().project_dir)}/docs")

    # ---------- Netzwerkstart (PXE) ----------

    def open_pxe_dialog(self) -> None:
        if self.pxe_dialog is not None:
            self.pxe_dialog.present()
            return
        self.pxe_dialog = PxeDialog(self)
        self.pxe_dialog.connect("destroy", lambda _d: setattr(self, "pxe_dialog", None))

    def netboot_ready(self) -> tuple[bool, str]:
        """Kann ein Gerät jetzt per Netzwerk starten? (bereit, Grund falls nicht). Läuft bei jeder Aktualisierung
        der Geräteliste, darum der zuletzt im Hintergrund gelesene Zustand statt systemctl."""
        return self.netboot.ready()

    def _on_netboot_status(self) -> None:
        """Zustand des Netzwerkstarts hat sich geändert (Hintergrund-Abfrage): Anzeigen nachführen."""
        self.netboot_changed()
        self.update_device_rows()
        if self.pxe_dialog is not None:
            self.pxe_dialog.update()

    def netboot_changed(self) -> None:
        """Netzwerkstart ein-/ausgeschaltet oder Freigaben geändert: offene Gerätefenster nachführen."""
        for win in self.device_windows.values():
            win.update_netboot()

    def set_netboot(self, dev: devices.Device, on: bool, parent: Gtk.Window | None = None) -> None:
        """Gerät für den Netzwerkstart freischalten bzw. sperren; Freigabeliste des Dienstes nachführen."""
        if dev.netboot == on:
            return
        if not on and dev.netfirst and not confirm(
                parent or self._parent_for(dev), "Netzwerkstart trotzdem sperren?",
                (f"„{dev.name}“ ist eine virtuelle Maschine und fragt bei jedem Start zuerst das Netzwerk. Ohne "
                 "Freigabe wartet sie jedes Mal kurz und startet dann von der Disk; „Einschalten und Agent starten“ "
                 "geht erst wieder mit Freigabe." if dev.is_vm else
                 f"„{dev.name}“ fragt bei jedem Start zuerst das Netzwerk (Netzwerkstart zuerst). Ohne Freigabe "
                 "wartet es jedes Mal vergeblich und startet erst danach von der Festplatte.\n\nBesser: Gerät "
                 "verbinden und im Gerätefenster, Reiter „Netzwerkstart“, zuerst „Netzwerkstart zuerst“ "
                 "ausschalten."),
                ok_label="Trotzdem sperren"):
            self.netboot_changed()   # Schalter zurückstellen
            return
        self.store.update(dev, netboot=on)
        self.store.add_history(dev, "notiz", "Netzwerkstart " + ("erlaubt" if on else "gesperrt"))
        self.sync_netboot()
        if self.pxe_dialog is not None:
            self.pxe_dialog.fill_devices()
            self.pxe_dialog.update()
        self.netboot_changed()

    def sync_netboot(self, after=None) -> None:
        """Läuft der Netzwerkstart, die MAC-Freigabeliste des Dienstes auf den Stand der Geräte bringen.
        after() danach (auch ohne Netzwerkstart) – z. B. eine VM erst einschalten, wenn die Startart gilt.
        Ob der Dienst läuft, wird im Hintergrund frisch gelesen; danach geht es im Hauptthread weiter."""
        self.netboot.refresh(then=lambda: self._sync_netboot(after))

    def _sync_netboot(self, after=None) -> None:
        if not self.netboot.active:
            if after:
                after()
            return
        modes = devices.netboot_modes(self.store.devices.values())
        macs = list(modes)
        try:
            cmd = helper_subcommand("pxe", ["allow"])
        except FileNotFoundError as e:
            self.status(str(e))
            if after:
                after()
            return

        def done(ok: bool, error: str) -> bool:
            self.status(f"Netzwerkstart: {len(macs)} MAC-Adresse{'n' if len(macs) != 1 else ''} freigeschaltet" if ok
                        else f"Netzwerkstart: Freigabeliste nicht aktualisiert – {error}")
            if after:
                after()
            return False

        run_helper(cmd, "".join(f"{m} {mode}\n" for m, mode in modes.items()), lambda *_a: False, lambda *_a: False,
                   done)

    # ---------- Fernsteuerung: Wake-on-LAN, Netzwerkstart zuerst, Agent beim nächsten Start ----------

    def wake_options(self, dev: devices.Device) -> tuple[str, str]:
        """Warum „Einschalten“ bzw. „Einschalten und Agent starten“ gerade nicht geht ("" = möglich).
        Gemeinsam für Rechtsklick → Netzwerkstart, den Reiter Netzwerkstart und den Hinweisbalken im Gerätefenster."""
        wired = devices.netboot_macs([devices.Device(id="x", netboot=True, macs=dev.macs, inventory=dev.inventory)])
        if self.online_agent(dev) is not None:
            return ("Gerät ist schon eingeschaltet und verbunden",) * 2
        if dev.is_vm:          # VMs: Einschalten über libvirt statt Wake-on-LAN
            why = self.vm_why(dev, "start")
            return why, why
        if not wired:
            return ("Keine Kabel-Netzwerkkarte bekannt – Gerät einmal mit dem Agent-Stick starten",) * 2
        ready, reason = self.netboot_ready()
        if not ready:
            agent = reason.split(" – ")[0] if reason else "Netzwerkstart ist nicht eingerichtet"
        elif not dev.netboot:
            agent = f"Netzwerkstart für dieses Gerät ist aus ({device_layout.place('network')})"
        elif not dev.netfirst:
            agent = f"Braucht „Netzwerkstart zuerst“ ({device_layout.place('network')})"
        else:
            agent = ""
        return "", agent

    def wake_device(self, dev: devices.Device, with_agent: bool = False) -> None:
        """Gerät per Wake-on-LAN einschalten; mit Agent: danach „Agent beim nächsten Start“ vormerken.
        VMs schaltet libvirt ein (kein Wake-on-LAN)."""
        if dev.is_vm:
            self.vm_start(dev, "agent" if with_agent else "normal")
            return
        parent = self._parent_for(dev)
        macs = devices.netboot_macs([devices.Device(id="x", netboot=True, macs=dev.macs, inventory=dev.inventory)])
        if not macs:
            confirm_error(parent, "Keine Kabel-Netzwerkkarte bekannt – Gerät einmal mit dem Agent-Stick starten.")
            return
        try:
            sent = wol.wake(macs)
        except (OSError, ValueError) as e:
            confirm_error(parent, f"Wake-on-LAN nicht gesendet: {e}")
            return
        if with_agent:      # erst nach dem Senden vormerken – sonst bliebe sie bei Fehler stehen
            self.request_agent(dev, True)
        what = "Einschalten + Agent" if with_agent else "Einschalten"
        self.store.add_history(dev, "notiz", f"{what} per Wake-on-LAN gesendet ({', '.join(macs)})")
        self.status(f"Wake-on-LAN an {dev.name} gesendet ({sent} Pakete) – das Gerät startet in einigen Sekunden, "
                    "falls Wake-on-LAN im BIOS aktiv ist")
        self.netboot_changed()

    def request_agent(self, dev: devices.Device, on: bool) -> None:
        """Beim nächsten Start einmal den Agent laden (nur mit „Netzwerkstart zuerst“)."""
        if dev.boot_request == on:
            return
        dev.boot_request = on
        self.store.save(dev)
        self.store.add_history(dev, "notiz", "Agent beim nächsten Start " + ("angefordert" if on else "abbestellt"))
        self.sync_netboot()
        self.vm_boot_order(dev, on)       # laufende VM: beim nächsten Neustart Netzwerk bzw. Disk zuerst
        self.netboot_changed()

    def set_netfirst(self, dev: devices.Device, on: bool) -> None:
        """UEFI-Startreihenfolge des Geräts ändern (über den Agent) und die Startart beim Tool nachführen.
        BIOS-Modus: Die Reihenfolge stellt man im BIOS-Setup von Hand ein – hier wird sie nur vermerkt."""
        parent = self._parent_for(dev)
        if devices.bios_mode(dev):
            dev.netfirst, dev.boot_request = on, False
            self.store.save(dev)
            self.store.add_history(dev, "notiz", "Netzwerkstart zuerst " + (
                "eingeschaltet (im BIOS-Setup von Hand eingestellt, BIOS-Modus)" if on else
                "ausgeschaltet – im BIOS-Setup die Reihenfolge wieder zurückstellen"))
            self.sync_netboot()
            self.status(f"{dev.name}: " + ("Netzwerkstart zuerst vermerkt (im BIOS von Hand eingestellt)" if on else
                                           "Netzwerkstart zuerst aus – im BIOS-Setup die Reihenfolge zurückstellen"))
            self.netboot_changed()
            return
        agent = self._ready_agent(dev, parent)
        if agent is None:
            self.netboot_changed()   # Schalter zurückstellen
            return
        key, saved = self.key, list(dev.boot_saved)

        def done(result) -> None:
            if isinstance(result, Exception):
                confirm_error(parent, f"Startreihenfolge nicht geändert: {result}")
            else:
                dev.netfirst = on
                dev.boot_request = False
                if on:
                    dev.boot_saved = list(result.get("previous") or [])
                dev.boot_status = {k: result.get(k) for k in ("uefi", "netfirst", "network", "order", "labels")}
                dev.boot_status["checked"] = devices.now()
                self.store.save(dev)
                self.store.add_history(dev, "notiz", "Netzwerkstart zuerst " + ("eingeschaltet" if on else
                                                                                "ausgeschaltet (Reihenfolge wie vorher)"))
                self.sync_netboot()
                self.status(f"{dev.name}: Startreihenfolge geändert")
            self.netboot_changed()

        run_async(lambda: agentclient.bootorder(agent.ip, key, "netfirst" if on else "normal", saved,
                                                agent.control_port), done)

    def check_bootorder(self, dev: devices.Device, quiet: bool = False) -> None:
        """Startreihenfolge vom Agent lesen (z. B. nach Windows-Updates, die sie zurücksetzen können)."""
        agent = self.online_agent(dev)
        if agent is None or not agent.control_port:
            if not quiet:
                confirm_error(self._parent_for(dev), f"„{dev.name}“ ist nicht verbunden.")
            return
        key = self.key

        def done(result) -> None:
            if isinstance(result, Exception):
                if not quiet:
                    confirm_error(self._parent_for(dev), f"Startreihenfolge nicht lesbar: {result}")
                return
            dev.boot_status = {k: result.get(k) for k in ("uefi", "netfirst", "network", "order", "labels",
                                                          "message")}
            dev.boot_status["checked"] = devices.now()
            self.store.save(dev)
            if dev.netfirst and result.get("uefi") is not False and not result.get("netfirst"):
                self.status(f"Achtung {dev.name}: Netzwerkstart steht nicht mehr an erster Stelle (z. B. nach einem "
                            "Windows-Update) – im Gerätefenster, Reiter „Netzwerkstart“, neu einschalten")
            self.netboot_changed()

        run_async(lambda: agentclient.bootorder(agent.ip, key, "status", None, agent.control_port), done)

    def on_import_settings(self) -> None:
        if import_settings(self, busy=bool(self.jobs.running())):
            self.restart()

    def restart(self) -> None:
        """Neu starten (nach dem Import: Einstellungen, Schlüssel und Geräte frisch laden)."""
        # execve überspringt destroy und atexit – das Demo-Gerät liefe sonst verwaist mit dem
        # alten Schlüssel weiter
        self.set_demo(False)
        env = dict(os.environ)
        package_root = str(Path(__file__).resolve().parent.parent)
        env["PYTHONPATH"] = package_root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        os.execve(sys.executable, [sys.executable, "-m", "okula_recovery"], env)

    def show_help(self) -> None:
        if self.help_window is not None:
            self.help_window.present()
            return
        self.help_window = HelpWindow(self)
        self.help_window.connect("destroy", lambda _w: setattr(self, "help_window", None))

    def show_shortcuts(self) -> None:
        text = ("F1\tSo funktioniert das Tool\n"
                "Ctrl+F\tIn der Anleitung suchen\n"
                "Esc\tSuche leeren bzw. Anleitung oder Dialog schliessen\n"
                "Ctrl+N\tNAS-Verbindung\n"
                "Ctrl+O\tGewähltes Gerät öffnen\n"
                "Ctrl+1 … 4\tHauptreiter wechseln\n"
                "F5\tImages aktualisieren\n"
                "F11\tVollbild ein/aus\n"
                "Ctrl+Q\tBeenden\n\n"
                "Im Reiter „Dateien“:\n"
                "Doppelklick\tOrdner öffnen\n"
                "Backspace\tEine Ebene zurück\n"
                "F2\tUmbenennen\n"
                "Entf\tLöschen")
        dlg = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.INFO,
                                buttons=Gtk.ButtonsType.CLOSE, text="Tastenkürzel")
        dlg.format_secondary_text(text)
        dlg.run()
        dlg.destroy()

    def _update_logo(self, header: Gtk.HeaderBar) -> None:
        """Logo in der Textfarbe der Titelleiste, damit es auch im dunklen Theme lesbar ist."""
        color = rgba_hex(header.get_style_context().get_color(Gtk.StateFlags.NORMAL))
        if color != getattr(self, "_logo_color", None):
            self._logo_color = color
            self.logo.set_from_pixbuf(svg_pixbuf(ASSETS / "okula-logo.svg", 22, color))

    # ---------- Hauptreiter und Statusleiste ----------

    def _build_main_tabs(self) -> Gtk.Notebook:
        tabs = Gtk.Notebook()
        self.tab_labels: dict[int, Gtk.Label] = {}
        for page, (name, build) in enumerate(zip(menus.MAIN_TABS, (
                self._build_device_pane, self._build_images_tab, self._build_backups_tab, self._build_files_tab))):
            label = Gtk.Label()
            label.set_markup(menus.tab_markup(name))
            child = build()
            tabs.append_page(child, label)
            tabs.set_menu_label_text(child, name)    # ohne Zähler: so heisst der Reiter auch in „ctl ui tree“
            self.tab_labels[page] = label
        tabs.show_all()
        tabs.set_current_page(self.cfg.main_tab)
        tabs.connect("switch-page", lambda _n, _p, num: self._on_main_tab(num))
        if self.cfg.main_tab == TAB_FILES:    # beim Start kein Reiterwechsel, Dateien darum hier laden
            GLib.idle_add(lambda: (self.refresh_files(), False)[1])
        return tabs

    def _on_main_tab(self, page: int) -> None:
        if page == TAB_FILES:
            self.refresh_files()
        if self.cfg.main_tab != page:
            self.cfg.main_tab = page
            config.save(self.cfg)

    def set_tab_counter(self, page: int, counter: str) -> None:
        label = self.tab_labels.get(page)     # fehlt noch, solange die Reiter aufgebaut werden
        if label is not None:
            label.set_markup(menus.tab_markup(menus.MAIN_TABS[page], counter))

    def _build_status_row(self) -> Gtk.Widget:
        """Eine Zeile unten: NAS-Zustand mit Knöpfen, Statusmeldungen, CPU/RAM/LAN, Automatisierung pausieren."""
        row = Gtk.Box(spacing=12, margin_start=8, margin_end=8, margin_top=2, margin_bottom=2)
        nas_box = Gtk.Box(spacing=8)
        nas_box.get_style_context().add_class("nas-bar")
        self.nas_status = Gtk.Label(label="● NAS wird geprüft …", xalign=0, ellipsize=Pango.EllipsizeMode.END,
                                    max_width_chars=40)
        self.nas_status.get_style_context().add_class("status-idle")
        nas_box.pack_start(self.nas_status, False, False, 0)
        self.nas_space = Gtk.Label(label="", xalign=0)
        nas_box.pack_start(self.nas_space, False, False, 0)
        self.btn_nas_web = Gtk.Button.new_from_icon_name("web-browser-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
        self.btn_nas_web.set_relief(Gtk.ReliefStyle.NONE)
        self.btn_nas_web.connect("clicked", lambda _b: open_url(self, nas.web_url(self.cfg.nas)))
        btn_settings = Gtk.Button.new_from_icon_name("okula-settings-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
        btn_settings.set_relief(Gtk.ReliefStyle.NONE)
        btn_settings.set_tooltip_text("NAS-Verbindung einrichten (Datei → NAS-Verbindung …)")
        btn_settings.connect("clicked", lambda _b: self.open_nas_dialog())
        nas_box.pack_start(self.btn_nas_web, False, False, 0)
        nas_box.pack_start(btn_settings, False, False, 0)
        self._update_nas_web()
        row.pack_start(nas_box, False, False, 0)
        row.pack_start(self.statusbar, True, True, 0)
        self.loadbar = LoadBar(limit_text=self.bandwidth_text)
        row.pack_start(self.loadbar, False, False, 0)
        # Hauptschalter der Automatisierung: rot nur solange pausiert
        self.pause_button = Gtk.ToggleButton()
        self.pause_button.set_image(Gtk.Image.new_from_icon_name("media-playback-stop-symbolic",
                                                                 Gtk.IconSize.SMALL_TOOLBAR))
        self.pause_button.connect("toggled", lambda b: self.set_automation_paused(b.get_active()))
        row.pack_start(self.pause_button, False, False, 0)
        self._update_pause_button()
        return row

    # Spalten des Image-Baums
    # Art: unsorted/folder/image (Images), osroot/osfolder/iso (Betriebssysteme, Bereich „os“)
    C_ICON, C_NAME, C_TYPE, C_SIZE, C_DATE, C_BYTES, C_PATH, C_KIND, C_REL, C_AREA, C_TIP = range(11)
    DND_TARGET = "okula/archive-row"
    URI_TARGET = "text/uri-list"   # ISO-Dateien aus dem Dateimanager

    def _build_images_tab(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        head = Gtk.Box(spacing=6)
        self.img_count = Gtk.Label(label="", xalign=0, ellipsize=Pango.EllipsizeMode.END)
        head.pack_start(self.img_count, True, True, 0)
        self.img_buttons = {}
        for key, icon, tip, handler in (
                ("iso", "media-optical-symbolic", "ISO hinzufügen … (Betriebssysteme)", lambda _b: self.on_add_iso()),
                ("folder", "folder-new-symbolic", "Neuer Ordner (im gewählten Ordner, max. 3 Ebenen)",
                 self.on_new_archive_folder),
                ("rename", "document-edit-symbolic", "Umbenennen (Ordner bzw. ISO)", self.on_rename_archive_folder),
                ("delete", "user-trash-symbolic", "Löschen (Image, ISO bzw. leerer Ordner)", self.on_delete_image)):
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.connect("clicked", handler)
            head.pack_start(b, False, False, 0)
            self.img_buttons[key] = b
        btn_refresh = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        btn_refresh.set_tooltip_text("Image-Liste neu laden")
        btn_refresh.connect("clicked", lambda _b: self.refresh_images())
        head.pack_start(btn_refresh, False, False, 0)
        box.pack_start(head, False, False, 0)

        # icon, Name, Typ, Grösse, Datum, Bytes, Pfad (Image/ISO), Art, Ordner-rel, Bereich, Tooltip
        self.image_store = Gtk.TreeStore(str, str, str, str, str, GObject.TYPE_INT64, str, str, str, str, str)
        view = Gtk.TreeView(model=self.image_store)
        col = Gtk.TreeViewColumn("Name")
        icon = Gtk.CellRendererPixbuf()
        col.pack_start(icon, False)
        col.add_attribute(icon, "icon-name", self.C_ICON)
        self._img_colors: dict[tuple[str, str], str] = {}   # (Bereich, Ordner-rel) → Farbe
        dot = Gtk.CellRendererText()
        col.pack_start(dot, False)
        col.set_cell_data_func(dot, lambda _c, cell, model, it, _d=None: color_dot_cell(
            cell, self.image_view, self._img_colors.get((model[it][self.C_AREA], model[it][self.C_REL]))
            if model[it][self.C_KIND] in ("folder", "osfolder") else None))
        text = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        col.pack_start(text, True)
        col.add_attribute(text, "text", self.C_NAME)
        col.set_expand(True)
        col.set_resizable(True)
        view.append_column(col)
        col.set_min_width(150)
        for title, idx in (("Typ", self.C_TYPE), ("Grösse", self.C_SIZE), ("Datum", self.C_DATE)):
            cell = Gtk.CellRendererText()
            if idx == self.C_TYPE:  # „Windows-ISO · 2 Editionen“ darf gekürzt werden, der Name nicht
                cell.set_property("ellipsize", Pango.EllipsizeMode.END)
                cell.set_property("width-chars", 12)
            c = Gtk.TreeViewColumn(title, cell, text=idx)
            c.set_resizable(True)
            view.append_column(c)
        # Geprüft: ✔ Datum (grün) / ✖ beschädigt (rot) / leer – aus dem Prüfergebnis des Images
        cell = Gtk.CellRendererText()
        c = Gtk.TreeViewColumn("Geprüft", cell)
        c.set_cell_data_func(cell, self._check_cell)
        c.set_resizable(True)
        c.set_min_width(115)
        view.append_column(c)
        self._image_checks: dict[str, dict | None] = {}   # Image-Pfad → letztes Prüfergebnis
        self._image_info: dict[str, nas.ImageInfo] = {}   # Image-Pfad → Angaben aus dem letzten Scan
        self._demo_tree: archive.Tree | None = None       # Images im Demo-Speicher
        self._old_demo_images: list[nas.ImageInfo] = []   # frühere Demo-Images auf dem NAS (ausgeblendet)
        self.checking: set[str] = set()                    # werden gerade geprüft (Löschen gesperrt)
        remember_columns(view, "images", {"Name": 260})
        view.set_enable_tree_lines(True)
        view.set_tooltip_column(self.C_TIP)
        view.get_selection().connect("changed", self._on_image_selected)
        view.connect("row-activated", self._on_image_activated)
        view.connect("button-press-event", self._on_image_button)
        # Ziehen mit der Maus: Images und Ordner in Ordner bzw. nach „Nicht einsortiert“, ISOs zwischen
        # OS-Ordnern; ISO-Dateien aus dem Dateimanager werden hochgeladen
        target = [Gtk.TargetEntry.new(self.DND_TARGET, Gtk.TargetFlags.SAME_WIDGET, 0)]
        view.enable_model_drag_source(Gdk.ModifierType.BUTTON1_MASK, target, Gdk.DragAction.MOVE)
        view.enable_model_drag_dest(target + [Gtk.TargetEntry.new(self.URI_TARGET, Gtk.TargetFlags.OTHER_APP, 1)],
                                    Gdk.DragAction.MOVE | Gdk.DragAction.COPY)
        view.connect("drag-data-get", self._on_drag_get)
        view.connect("drag-data-received", self._on_drag_received)
        self.image_view = view
        self._images_loaded = False
        self._expand_after_refresh: str | None = None
        self._expand_after_os: str | None = None
        self._isos: dict[str, oslib.IsoInfo] = {}
        box.pack_start(scrolled(view), True, True, 0)

        # Unter dem Baum: Legende der Icons, dann Sticks (Restore-Stick aus Image, Boot-Stick aus ISO)
        legend = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=12, max_children_per_line=6)
        for icon, label in (("okula-image", "Okula-Image"), ("okula-image-clonezilla", "Clonezilla"),
                            (FILE_IMAGE_ICON, "Sonstiges Image"), ("okula-os-windows", "Windows-ISO"),
                            ("okula-os-linux", "Linux-ISO"), ("okula-os-other", "Sonstige ISO")):
            item = Gtk.Box(spacing=4)
            item.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU), False, False, 0)
            lbl = Gtk.Label(label=label)
            lbl.get_style_context().add_class("status-idle")
            item.pack_start(lbl, False, False, 0)
            legend.add(item)
        box.pack_start(legend, False, False, 0)
        bottom = Gtk.Box(spacing=6)
        self.btn_add_iso = Gtk.Button(label="ISO hinzufügen …")
        self.btn_add_iso.set_tooltip_text("ISO-Dateien aufs NAS hochladen (Betriebssysteme) – auch per Ziehen aus "
                                          "dem Dateimanager")
        self.btn_add_iso.connect("clicked", lambda _b: self.on_add_iso())
        bottom.pack_start(self.btn_add_iso, False, False, 0)
        self.btn_img_stick = Gtk.Button(label="Restore-Stick aus Image …", sensitive=False)
        self.btn_img_stick.set_tooltip_text("Bootfähigen USB-Stick mit dem gewählten Image erstellen – spielt es "
                                            "nach Rückfrage ohne Netzwerk zurück")
        self.btn_img_stick.connect("clicked", self.on_restore_stick)
        bottom.pack_end(self.btn_img_stick, False, False, 0)
        self.btn_boot_stick = Gtk.Button(label="Boot-Stick aus ISO …", sensitive=False)
        self.btn_boot_stick.set_tooltip_text("Installations- bzw. Live-Stick aus der gewählten ISO erstellen")
        self.btn_boot_stick.connect("clicked", lambda _b: self.on_boot_stick())
        bottom.pack_end(self.btn_boot_stick, False, False, 0)
        box.pack_start(bottom, False, False, 0)
        hint = Gtk.Label(xalign=0, wrap=True)
        hint.set_markup("<small>Image und ISO per Maus in Ordner ziehen · Rechtsklick für weitere Aktionen</small>")
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        self._on_image_selected(view.get_selection())
        return box

    # ---------- Image-Archiv (Baum) ----------

    def _selected_image_row(self):
        model, it = self.image_view.get_selection().get_selected()
        return model, it

    def _target_folder(self) -> str:
        """Ordner für „Neuer Ordner“: gewählter Ordner, Ordner des gewählten Images, sonst oberste Ebene."""
        model, it = self._selected_image_row()
        if it is None:
            return ""
        kind, area, rel = model[it][self.C_KIND], model[it][self.C_AREA], model[it][self.C_REL]
        if kind == "folder" or (kind == "image" and area == "archive"):
            return rel
        return ""

    def _on_image_selected(self, sel: Gtk.TreeSelection) -> None:
        model, it = sel.get_selected()
        kind = model[it][self.C_KIND] if it is not None else ""
        rel = model[it][self.C_REL] if it is not None else ""
        root_ok = self._nas_root() is not None
        own_osfolder = kind == "osfolder" and "/" in rel   # Kategorien bleiben fest
        self.img_buttons["iso"].set_sensitive(root_ok)
        self.btn_add_iso.set_sensitive(root_ok)
        self.img_buttons["folder"].set_sensitive(root_ok and kind != "osroot")
        self.img_buttons["rename"].set_sensitive(root_ok and (kind in ("folder", "iso") or own_osfolder))
        self.img_buttons["delete"].set_sensitive(root_ok and (kind in ("folder", "image", "iso") or own_osfolder))
        self.btn_img_stick.set_sensitive(kind == "image" and model[it][self.C_TYPE] in ("Disk-Image", "Clonezilla"))
        iso = self._selected_iso()
        self.btn_boot_stick.set_sensitive(iso is not None and bool(oslib.stick_modes(iso.meta)))

    def _selected_iso(self) -> oslib.IsoInfo | None:
        model, it = self._selected_image_row()
        if it is None or model[it][self.C_KIND] != "iso":
            return None
        return self._isos.get(model[it][self.C_PATH])

    def _on_image_activated(self, view, path, _col) -> None:
        if self.image_store[path][self.C_KIND] == "iso":
            iso = self._selected_iso()
            if iso:
                IsoDetailsDialog(self, iso)
            return
        if view.row_expanded(path):
            view.collapse_row(path)
        else:
            view.expand_row(path, False)

    def _on_image_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if hit:
            view.get_selection().select_path(hit[0])
        model, it = self._selected_image_row()
        kind = model[it][self.C_KIND] if it is not None else ""
        menu = Gtk.Menu()

        def add(label, handler, sensitive=True):
            # Die Handler dieses Menüs erwarten ein Argument (None).
            menu_item(menu, label, lambda: handler(None), sensitive)

        if model[it][self.C_AREA] == "os" if it is not None else False:
            self._os_menu(menu, model[it][self.C_KIND], model[it][self.C_REL])
            menu.show_all()
            menu.popup_at_pointer(event)
            return True
        area = model[it][self.C_AREA] if it is not None else ""
        if area in ("demo", "olddemo"):
            self._demo_menu(menu, kind, model[it][self.C_PATH])
            menu.show_all()
            menu.popup_at_pointer(event)
            return True
        add("Neuer Ordner …", self.on_new_archive_folder)
        if kind == "folder":
            add("Umbenennen …", self.on_rename_archive_folder)
            rel = model[it][self.C_REL]
            menu.append(folder_color_item(self, self._img_colors.get(("archive", rel)),
                                          lambda key, r=rel: self.set_archive_folder_color("archive", r, key)))
            add("Löschen (nur leer)", self.on_delete_image)
        if kind in ("folder", "unsorted"):
            rel = model[it][self.C_REL] if kind == "folder" else None
            add("Alle Images im Ordner prüfen …", lambda _x: self.check_folder(rel))
        if kind == "image":
            checkable = model[it][self.C_TYPE] in ("Disk-Image", "Clonezilla")
            path = model[it][self.C_PATH]
            add("Image prüfen …", lambda _x: self.check_images([path], Path(path).name),
                checkable and path not in self.checking)
            if model[it][self.C_AREA] == "archive":
                add("Nach „Nicht einsortiert“", self.on_unsort_image)
            add("Restore-Stick aus Image …", self.on_restore_stick,
                model[it][self.C_TYPE] in ("Disk-Image", "Clonezilla"))
            if model[it][self.C_TYPE] in ("Disk-Image", "Clonezilla"):
                path = model[it][self.C_PATH]
                master = self._is_master(path)
                add("Master-Markierung entfernen" if master else "Als Master-Image markieren",
                    lambda _x: self.set_master_image(path, not master))
            add("Löschen …", self.on_delete_image)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    def _is_master(self, path: str) -> bool:
        """Master-Markierung laut letztem Scan (kein Dateizugriff im Hauptthread beim Rechtsklick)."""
        info = self._image_info.get(path)
        return info is not None and info.master

    def _demo_menu(self, menu: Gtk.Menu, kind: str, path: str) -> None:
        """Rechtsklick im Bereich „Demo (lokal …)“ bzw. auf den Hinweis zu alten Demo-Images auf dem NAS."""
        def add(label, handler, sensitive=True):
            menu_item(menu, label, handler, sensitive)

        if kind == "olddemo":
            add("Alte Demo-Images vom NAS löschen …", self.delete_old_demo_images)
            return
        if kind == "demo":
            images = self._demo_tree.all_images() if self._demo_tree else []
            add("Alle Images im Ordner prüfen …",
                lambda: self.check_images([str(i.path) for i in images], demostore.TITLE), bool(images))
            add("Demo-Daten zurücksetzen …", self.reset_demo_data)
            return
        if kind == "image":
            master = self._is_master(path)
            add("Image prüfen …", lambda: self.check_images([path], Path(path).name), path not in self.checking)
            add("Master-Markierung entfernen" if master else "Als Master-Image markieren",
                lambda: self.set_master_image(path, not master))
            add("Löschen …", lambda: self.on_delete_image(None), path not in self.checking)

    def delete_old_demo_images(self) -> None:
        root = self._nas_root()
        old = list(self._old_demo_images)
        if root is None or not old:
            return
        busy = [i for i in old if self.jobs.in_use(i.path)]      # wird gerade zurückgespielt → bleibt
        old = [i for i in old if i not in busy]
        if busy:
            self.status(f"{len(busy)} Demo-Image{'s' if len(busy) != 1 else ''} übersprungen – wird gerade "
                        "verwendet, erst nach Ende löschen")
        if not old:
            return
        if not confirm(self, f"{len(old)} alte Demo-Image{'s' if len(old) != 1 else ''} vom NAS löschen?",
                       "Diese Images stammen vom Demo-Gerät (Attrappen) und sind auf dem NAS überflüssig:\n"
                       + "\n".join(f"· {i.path.relative_to(root)}" for i in old[:10])
                       + ("\n· …" if len(old) > 10 else "")):
            return

        def work():
            for img in old:
                if self.jobs.in_use(img.path):       # seit der Rückfrage gestartet
                    continue
                rel = os.path.relpath(img.path, root)
                nasfiles.delete(root, nasfiles.parent(rel), [os.path.basename(rel)])
        self._archive_op(work, f"{len(old)} alte Demo-Images vom NAS gelöscht")

    def reset_demo_data(self) -> None:
        if any(self.jobs.summary(d.id) for d in self.store.devices.values() if demostore.is_demo_device(d)):
            confirm_error(self, "Beim Demo-Gerät läuft noch ein Auftrag – erst danach zurücksetzen.")
            return
        if not confirm(self, "Demo-Daten zurücksetzen?",
                       f"Alle Demo-Images, Demo-Backups und Demo-Ordner in {demostore.base()} werden gelöscht. "
                       "Beim nächsten Einschalten des Demo-Geräts entsteht der Ausgangszustand neu "
                       "(DEMO-Master-Win11, DEMO-Image-beschaedigt). Das NAS bleibt unberührt.",
                       ok_label="Zurücksetzen"):
            return
        demostore.reset()
        if self.demo_running():
            demostore.ensure()
        self.status("Demo-Daten zurückgesetzt")
        self.refresh_images()

    def _os_menu(self, menu: Gtk.Menu, kind: str, rel: str) -> None:
        def add(label, handler, sensitive=True):
            menu_item(menu, label, handler, sensitive)

        if kind == "iso":
            iso = self._selected_iso()
            add("Details und Prüfsummen …", lambda: iso and IsoDetailsDialog(self, iso), iso is not None)
            add("Boot-Stick erstellen …", self.on_boot_stick, iso is not None and bool(oslib.stick_modes(iso.meta)))
            add("Auf Gerät installieren …", lambda: self.install_iso_on_device(iso),
                iso is not None and oslib.installable(iso.meta))
            menu.append(Gtk.SeparatorMenuItem())
            add("Umbenennen …", lambda: self.on_rename_archive_folder(None))
            add("Löschen …", lambda: self.on_delete_image(None))
            return
        add("ISO hinzufügen …", lambda: self.on_add_iso(rel if kind == "osfolder" else None))
        if kind == "osfolder":
            add("Neuer Ordner …", lambda: self.on_new_archive_folder(None), len(rel.split("/")) < oslib.MAX_DEPTH)
            if "/" in rel:
                add("Umbenennen …", lambda: self.on_rename_archive_folder(None))
            menu.append(folder_color_item(self, self._img_colors.get(("os", rel)),
                                          lambda key: self.set_archive_folder_color("os", rel, key)))
            if "/" in rel:
                add("Löschen (nur leer)", lambda: self.on_delete_image(None))

    def set_archive_folder_color(self, area: str, rel: str, key: str | None) -> None:
        """Farbe eines Archiv- bzw. OS-Ordners setzen oder entfernen."""
        root = self._nas_root()
        if root is None:
            return
        setter = archive.set_folder_color if area == "archive" else oslib.set_folder_color
        name = rel.rsplit("/", 1)[-1]
        self._archive_op(lambda: setter(root, rel, key),
                         f"Ordner „{name}“: Farbe {folder_colors.BY_KEY[key].name}" if key
                         else f"Ordner „{name}“: Farbe entfernt")

    # ---------- Betriebssysteme (ISOs) ----------

    def on_add_iso(self, dest_rel: str | None = None) -> None:
        root = self._nas_root()
        if root is None:
            confirm_error(self, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        if dest_rel is None:
            model, it = self._selected_image_row()
            if it is not None and model[it][self.C_KIND] in ("osfolder", "iso"):
                dest_rel = model[it][self.C_REL]
        files = choose_isos(self)
        if files:
            self.upload_isos(files, dest_rel)

    def upload_isos(self, files: list[str], dest_rel: str | None) -> None:
        root = self._nas_root()
        if root is None:
            return
        self._expand_after_os = dest_rel or ""

        def done() -> None:
            self.refresh_images()
            self.refresh_nas_status()

        UploadDialog(self, root, files, dest_rel, done)

    def on_boot_stick(self) -> None:
        iso = self._selected_iso()
        if iso is None:
            self.status("Zuerst rechts unter „Betriebssysteme“ eine ISO wählen")
            return
        BootStickDialog(self, iso)

    def on_restore_stick(self, _btn) -> None:
        model, it = self._selected_image_row()
        if it is None or model[it][self.C_KIND] != "image" or \
                model[it][self.C_TYPE] not in ("Disk-Image", "Clonezilla"):
            self.status("Zuerst im Reiter „Images & OS“ ein Disk- oder Clonezilla-Image wählen")
            return
        path = model[it][self.C_PATH]
        info = self._image_info.get(path)      # aus dem letzten Scan statt Datei lesen
        if model[it][self.C_AREA] == "demo" or (info is not None and info.demo):
            confirm_error(self, "Das ist ein Demo-Image (Attrappe vom Demo-Gerät) – daraus lässt sich kein "
                                "Restore-Stick erstellen.")
            return
        disks = clonezilla.disks(Path(path)) if model[it][self.C_TYPE] == "Clonezilla" else None
        StickDialog(self, image=path, source_disks=disks)

    def _archive_op(self, op, done_msg: str) -> None:
        def finished(result) -> None:
            if isinstance(result, Exception):
                self.status(f"Fehler: {result}")
                confirm_error(self, str(result))
            else:
                self.status(done_msg)
            self.refresh_images()
            self.refresh_files()
        run_async(op, finished)

    def _in_use(self, what: str, *paths: str | Path, parent: Gtk.Window | None = None) -> bool:
        """Liest ein laufender Auftrag einen der Pfade (bzw. etwas darin)? Dann Meldung, True = nichts tun."""
        job = self.jobs.in_use(*paths)
        if job is None:
            return False
        dev = self.store.devices.get(job.device_id)
        confirm_error(parent or self, jobs.busy_message(what, job, dev.name if dev is not None else ""))
        return True

    def on_new_archive_folder(self, _btn) -> None:
        root = self._nas_root()
        if root is None:
            return
        model, it = self._selected_image_row()
        if it is not None and model[it][self.C_AREA] == "os":
            parent = model[it][self.C_REL]
            if not parent:
                confirm_error(self, "Eigene Ordner bitte in Windows, Linux oder Sonstige anlegen.")
                return
            if len(parent.split("/")) >= oslib.MAX_DEPTH:
                confirm_error(self, f"„{parent}“ liegt schon auf Ebene {oslib.MAX_DEPTH}.")
                return
            name = ask_text(self, "Neuer Ordner", f"Name des neuen Ordners in „{parent}“:")
            if name:
                self._expand_after_os = parent
                self._archive_op(lambda: oslib.make_folder(root, parent, name), f"Ordner „{name.strip()}“ angelegt")
            return
        parent = self._target_folder()
        if parent and len(parent.split("/")) >= archive.MAX_DEPTH:
            confirm_error(self, f"„{parent}“ liegt schon auf Ebene {archive.MAX_DEPTH} – "
                                "dort sind keine weiteren Unterordner möglich.")
            return
        where = f" in „{parent}“" if parent else " (oberste Ebene)"
        name = ask_text(self, "Neuer Ordner", f"Name des neuen Ordners{where}:")
        if name:
            self._expand_after_refresh = parent
            self._archive_op(lambda: archive.make_folder(root, parent, name), f"Ordner „{name.strip()}“ angelegt")

    def on_rename_archive_folder(self, _btn) -> None:
        root = self._nas_root()
        model, it = self._selected_image_row()
        if root is None or it is None:
            return
        kind, rel = model[it][self.C_KIND], model[it][self.C_REL]
        if kind == "iso":
            path = model[it][self.C_PATH]
            old = os.path.basename(path)
            if self._in_use(f"„{old}“", path):
                return
            new = ask_text(self, "ISO umbenennen", f"Neuer Name für „{old}“:", old)
            if new and new.strip() != old:
                self._archive_op(lambda: oslib.rename_iso(root, path, new), f"Umbenannt in „{new.strip()}“")
            return
        if kind == "osfolder" and "/" in rel:
            old = rel.rsplit("/", 1)[-1]
            if self._in_use(f"Ordner „{rel}“", os.path.join(root, oslib.OS_DIR, rel)):
                return
            new = ask_text(self, "Ordner umbenennen", f"Neuer Name für „{old}“:", old)
            if new and new.strip() != old:
                self._expand_after_os = rel.rsplit("/", 1)[0]
                self._archive_op(lambda: oslib.rename_folder(root, rel, new), f"Umbenannt in „{new.strip()}“")
            return
        if kind != "folder":
            return
        rel = model[it][self.C_REL]
        old = rel.rsplit("/", 1)[-1]
        if self._in_use(f"Ordner „{rel}“", os.path.join(root, archive.ARCHIVE_DIR, rel)):
            return
        new = ask_text(self, "Ordner umbenennen", f"Neuer Name für „{old}“:", old)
        if new and new.strip() != old:
            self._archive_op(lambda: archive.rename_folder(root, rel, new), f"Umbenannt in „{new.strip()}“")

    def on_unsort_image(self, _btn) -> None:
        root = self._nas_root()
        model, it = self._selected_image_row()
        if root and it is not None and model[it][self.C_KIND] == "image":
            path = model[it][self.C_PATH]
            if self._in_use(f"„{os.path.basename(path)}“", path):
                return
            self._archive_op(lambda: archive.move_image(root, path, None), "Nach „Nicht einsortiert“ verschoben")

    def _on_drag_get(self, view, _context, selection, _info, _time) -> None:
        model, it = view.get_selection().get_selected()
        if it is not None:
            selection.set(selection.get_target(), 8, model.get_string_from_iter(it).encode())

    def _on_drag_received(self, view, context, x, y, selection, _info, time) -> None:
        # Der Store soll die Zeilen nicht selbst umhängen – das NAS ist die Wahrheit
        view.stop_emission_by_name("drag-data-received")
        Gtk.drag_finish(context, True, False, time)
        root = self._nas_root()
        if root is not None and selection.get_target().name() == self.URI_TARGET:
            self._drop_files(view, x, y, selection.get_uris())
            return
        data = selection.get_data()
        if root is None or not data:
            return
        model = self.image_store
        try:
            src = model.get_iter_from_string(data.decode())
        except (ValueError, TypeError):
            return
        hit = view.get_dest_row_at_pos(x, y)
        if hit is None:
            dest_area, dest_rel = "archive", ""  # leere Fläche: oberste Ebene (nur für Ordner)
        else:
            row = model[hit[0]]
            dest_area = row[self.C_AREA]
            dest_rel = row[self.C_REL] if row[self.C_KIND] in ("folder", "image", "osfolder", "iso") else ""
        if "demo" in (model[src][self.C_AREA], dest_area) or "olddemo" in (model[src][self.C_AREA], dest_area):
            self.status("Demo-Images bleiben im Demo-Speicher – nicht mit dem NAS mischen")
            return
        self.drop(model[src][self.C_KIND], model[src][self.C_AREA], model[src][self.C_REL],
                  model[src][self.C_PATH], model[src][self.C_NAME], dest_area, dest_rel)

    def _drop_files(self, view, x: int, y: int, uris: list[str]) -> None:
        """Dateien aus dem Dateimanager: ISOs hochladen (in den OS-Ordner unter der Maus, sonst automatisch)."""
        files = local_files(uris)
        isos = [f for f in files if oslib.is_iso_name(os.path.basename(f)) and os.path.isfile(f)]
        if not isos:
            self.status("Nur ISO- und IMG-Dateien können hier hochgeladen werden")
            return
        hit = view.get_dest_row_at_pos(x, y)
        dest_rel = None
        if hit is not None:
            row = self.image_store[hit[0]]
            if row[self.C_KIND] in ("osfolder", "iso"):
                dest_rel = row[self.C_REL]
        self.upload_isos(isos, dest_rel)

    def drop(self, kind: str, area: str, rel: str, path: str, name: str, dest_area: str, dest_rel: str) -> None:
        """Ziel einer Maus-Verschiebung auswerten (auch für Tests ohne echte Maus)."""
        root = self._nas_root()
        if root is None:
            return
        # liest ein laufender Auftrag das Image/die ISO bzw. etwas im Ordner → nicht verschieben
        busy = (lambda: self._in_use(f"Ordner „{rel}“", os.path.join(root, archive.ARCHIVE_DIR, rel))) \
            if kind == "folder" else (lambda: self._in_use(f"„{os.path.basename(path)}“", path))
        if kind == "iso":
            if dest_area != "os" or not dest_rel:
                self.status("ISOs bitte in einen Ordner unter „Betriebssysteme“ ziehen")
            elif dest_rel != rel and not busy():
                self._expand_after_os = dest_rel
                self._archive_op(lambda: oslib.move_iso(root, path, dest_rel), f"Verschoben nach „{dest_rel}“")
            return
        if area == "os" or dest_area == "os":
            self.status("Images und Betriebssysteme sind getrennt – nur innerhalb des Bereichs verschieben")
            return
        if kind == "image":
            if dest_area == "unsorted":
                if area != "unsorted" and not busy():
                    self._archive_op(lambda: archive.move_image(root, path, None),
                                     "Nach „Nicht einsortiert“ verschoben")
            elif dest_rel:
                if not (area == "archive" and rel == dest_rel) and not busy():
                    self._expand_after_refresh = dest_rel
                    self._archive_op(lambda: archive.move_image(root, path, dest_rel),
                                     f"Verschoben nach „{dest_rel}“")
            else:
                self.status("Images bitte in einen Ordner ziehen")
        elif kind == "folder":
            current_parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
            if dest_area == "unsorted":
                self.status("Ordner können nicht nach „Nicht einsortiert“ verschoben werden")
            elif dest_rel != current_parent and dest_rel != rel and not busy():
                self._expand_after_refresh = dest_rel
                folder = rel.rsplit("/", 1)[-1]
                self._archive_op(lambda: archive.move_folder(root, rel, dest_rel), f"Ordner „{folder}“ verschoben")

    def _expanded_keys(self) -> set[str]:
        keys = set()

        def walk(it):
            while it is not None:
                if self.image_view.row_expanded(self.image_store.get_path(it)):
                    keys.add(self.image_store[it][self.C_KIND] + ":" + self.image_store[it][self.C_REL])
                walk(self.image_store.iter_children(it))
                it = self.image_store.iter_next(it)
        walk(self.image_store.get_iter_first())
        return keys

    def _restore_expanded(self, keys: set[str]) -> None:
        def walk(it):
            while it is not None:
                row = self.image_store[it]
                if row[self.C_KIND] + ":" + row[self.C_REL] in keys:
                    self.image_view.expand_row(self.image_store.get_path(it), False)
                walk(self.image_store.iter_children(it))
                it = self.image_store.iter_next(it)
        walk(self.image_store.get_iter_first())

    def _build_files_tab(self) -> Gtk.Widget:
        self.files_rel = ""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        bar = Gtk.Box(spacing=6)
        self.btn_up = Gtk.Button.new_from_icon_name("go-up-symbolic", Gtk.IconSize.BUTTON)
        self.btn_up.set_tooltip_text("Übergeordneter Ordner")
        self.btn_up.connect("clicked", lambda _b: self.open_folder(nasfiles.parent(self.files_rel)))
        bar.pack_start(self.btn_up, False, False, 0)
        self.files_path = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.START, selectable=True)
        bar.pack_start(self.files_path, True, True, 0)
        buttons = (("folder-new-symbolic", "Neuer Ordner", self.on_new_folder),
                   ("document-edit-symbolic", "Umbenennen", self.on_rename),
                   ("user-trash-symbolic", "Löschen", self.on_delete_files),
                   ("view-refresh-symbolic", "Aktualisieren", lambda _b: self.refresh_files()))
        self.file_buttons = {}
        for icon, tip, handler in buttons:
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.connect("clicked", handler)
            bar.pack_start(b, False, False, 0)
            self.file_buttons[tip] = b
        # Hochladen: Dateien oder ganze Ordner (z. B. Clonezilla-Images) vom Server in den offenen Ordner
        upload_menu = Gtk.Menu()
        for label, folders in (("Dateien hochladen …", False), ("Ordner hochladen … (z. B. Clonezilla-Image)", True)):
            item = Gtk.MenuItem(label=label)
            item.connect("activate", lambda _i, f=folders: self.on_upload_files(f))
            upload_menu.append(item)
        upload_menu.show_all()
        upload = Gtk.MenuButton(popup=upload_menu)
        upload.add(Gtk.Image.new_from_icon_name("document-send-symbolic", Gtk.IconSize.BUTTON))
        upload.set_tooltip_text("Dateien oder Ordner vom Server auf das NAS kopieren – oder einfach aus dem "
                                "Dateimanager hierher ziehen")
        bar.pack_start(upload, False, False, 0)
        self.file_buttons["Hochladen"] = upload
        box.pack_start(bar, False, False, 0)

        # icon, Name, Grösse (Text), Geändert, Ordner?, Grösse (Byte)
        self.file_store = Gtk.ListStore(str, str, str, str, bool, GObject.TYPE_INT64)
        self.file_view = make_tree([("", -1), ("Name", 1), ("Grösse", 2), ("Geändert", 3)], self.file_store)
        self.file_view.get_column(2).set_sort_column_id(5)
        remember_columns(self.file_view, "dateien", {"Name": 320})
        self.file_view.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
        self.file_view.get_selection().connect("changed", lambda _s: self._update_file_buttons())
        self.file_view.connect("row-activated", self._on_file_activated)
        self.file_view.connect("key-press-event", self._on_file_key)
        # Aus dem Dateimanager hineinziehen: auf einen Ordner = dorthin, sonst in den offenen Ordner
        self.file_view.enable_model_drag_dest([Gtk.TargetEntry.new(self.URI_TARGET, Gtk.TargetFlags.OTHER_APP, 0)],
                                              Gdk.DragAction.COPY)
        self.file_view.connect("drag-data-received", self._on_files_dropped)
        box.pack_start(scrolled(self.file_view), True, True, 0)
        hint = Gtk.Label(xalign=0, wrap=True)
        hint.set_markup("<small>Dateien und Ordner (z. B. Clonezilla-Images) aus dem Dateimanager hierher ziehen = "
                        "auf das NAS kopieren</small>")
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        self._update_file_buttons()
        return box

    def _on_files_dropped(self, view, ctx, x, y, selection, _info, time_) -> None:
        paths: list[str] = []
        try:
            paths = local_files(selection.get_uris() or [])
        finally:
            Gtk.drag_finish(ctx, bool(paths), False, time_)     # immer, sonst hängt der Drag
        rel = self.files_rel
        hit = view.get_dest_row_at_pos(x, y)
        if hit is not None:
            row = self.file_store[hit[0]]
            if row[4] and hit[1] in (Gtk.TreeViewDropPosition.INTO_OR_BEFORE, Gtk.TreeViewDropPosition.INTO_OR_AFTER):
                rel = nasfiles.join(self.files_rel, row[1])
        if paths:
            self.copy_to_nas(paths, rel)

    def on_upload_files(self, folders: bool) -> None:
        if self._nas_root() is None:
            return
        dlg = Gtk.FileChooserDialog(title="Ordner auf das NAS kopieren" if folders else "Dateien auf das NAS kopieren",
                                    transient_for=self,
                                    action=Gtk.FileChooserAction.SELECT_FOLDER if folders else Gtk.FileChooserAction.OPEN)
        dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Kopieren", Gtk.ResponseType.OK)
        dlg.set_select_multiple(True)
        dlg.set_current_folder(str(Path.home()))
        paths = dlg.get_filenames() if dlg.run() == Gtk.ResponseType.OK else []
        dlg.destroy()
        if paths:
            self.copy_to_nas(paths, self.files_rel)

    def open_software_library(self) -> None:
        """Extras → „Software-Bibliothek …“. Läuft das Demo-Gerät, zeigt das Fenster die Bibliothek im
        Demo-Speicher (das NAS bleibt unberührt), sonst die auf dem NAS."""
        from okula_recovery import software
        from okula_recovery.software_ui import SoftwareLibraryWindow
        if self.demo_running():
            root, where = str(demostore.ensure()), demostore.TITLE
        else:
            root, where = self._nas_root(), "NAS"
        if root is None:
            confirm_error(self, "Die Software-Bibliothek liegt auf dem NAS – zuerst über Datei →NAS-Verbindung … "
                                "verbinden.", "NAS nicht verbunden")
            return
        win = getattr(self, "software_window", None)
        if win is not None and win.get_visible() and not win.closing and win.root == root:
            win.present()
            return
        try:
            software.ensure_library(root)
        except OSError as e:
            confirm_error(self, f"Ordner {software.LIBRARY_DIR} nicht angelegt: {e.strerror or e}")
            return
        self.software_window = SoftwareLibraryWindow(self, root, where)

    def cleanup_software_folder(self, root: str) -> None:
        """Alte Beschreibungen (vor der Bibliothek) in Verteilen/Software entfernen (nur diese) und Reste
        abgebrochener Ladevorgänge der Bibliothek – im Hintergrund, Ergebnis in die Statuszeile und auf stderr (Log)."""
        from okula_recovery import software

        def work():
            return software.cleanup_distribute(root), software.cleanup_partial(root)

        def done(result) -> None:
            if isinstance(result, Exception):
                print(f"Software-Bibliothek: Aufräumen in {root} fehlgeschlagen: {result}", file=sys.stderr)
                return
            removed, partial = result
            if removed:
                text = (f"Verteilen/Software aufgeräumt: {len(removed)} alte Software-Beschreibung(en) (.okula.json) "
                        "gelöscht – Software kommt jetzt aus Extras → Software-Bibliothek …")
                print(text + ": " + ", ".join(removed), file=sys.stderr)
                self.status(text)
            if partial:
                print(f"Software-Bibliothek: {partial} Rest(e) abgebrochener Ladevorgänge entfernt", file=sys.stderr)
        run_async(work, done)

    def copy_to_nas(self, paths: list[str], rel: str) -> None:
        """Dateien/Ordner vom Server in den NAS-Ordner rel kopieren (Fortschritt im eigenen Fenster)."""
        root = self._nas_root()
        if root is None:
            self.status("NAS nicht eingehängt")
            return
        mount = os.path.realpath(root)
        if any(os.path.realpath(p) == mount or os.path.realpath(p).startswith(mount + os.sep) for p in paths):
            confirm_error(self, "Diese Dateien liegen schon auf dem NAS – zum Verschieben im Reiter „Images & OS“ bzw. "
                                "hier Umbenennen verwenden.")
            return

        def planned(plan) -> None:
            if isinstance(plan, Exception):
                confirm_error(self, f"Kopieren nicht möglich: {plan}")
                return

            def done(names) -> None:
                self.copies.discard(dlg)
                if names:
                    self.status(f"{len(names)} {'Eintrag' if len(names) == 1 else 'Einträge'} auf das NAS kopiert")
                self.refresh_files()
                self.refresh_images()
                self.refresh_nas_status()

            dlg = CopyDialog(self, root, rel, plan, done)
            self.copies.add(dlg)

        self.status("Umfang wird ermittelt …")
        run_async(lambda: nasfiles.plan_copy(paths), planned)

    # ---------- Fenster ----------

    def _on_window_state(self, _w, event) -> None:
        self._fullscreen = bool(event.new_window_state & Gdk.WindowState.FULLSCREEN)

    def _on_key(self, _w, event) -> bool:
        if event.keyval == Gdk.KEY_F11:
            self.unfullscreen() if self._fullscreen else self.fullscreen()
            return True
        return False

    # ---------- Dateiverwaltung NAS ----------

    def _nas_root(self) -> str | None:
        """Einhängepunkt des NAS, wenn verbunden. Nur der Zwischenspeicher der letzten
        Hintergrund-Abfrage (refresh_nas_status) – eine Mount-Prüfung hängt bei totem CIFS den Hauptthread."""
        return self.nas_mount.root

    def root_for(self, dev: devices.Device | None) -> str | None:
        """Ablage für Aufträge eines Geräts: beim Demo-Gerät immer der lokale Demo-Speicher (nie das NAS)."""
        return demostore.root_for(dev, self._nas_root())

    def root_of(self, path: str | Path) -> str | None:
        """Ablage, in der ein Image bzw. Backup liegt (Demo-Speicher oder NAS)."""
        demo = demostore.base()
        if Path(path).is_relative_to(demo):
            return str(demo)
        return self._nas_root()

    def _selected_files(self) -> list[str]:
        model, paths = self.file_view.get_selection().get_selected_rows()
        return [model[p][1] for p in paths]

    def _update_file_buttons(self) -> None:
        n = len(self._selected_files()) if hasattr(self, "file_view") else 0
        root_ok = self._nas_root() is not None
        self.file_buttons["Neuer Ordner"].set_sensitive(root_ok)
        self.file_buttons["Umbenennen"].set_sensitive(root_ok and n == 1)
        self.file_buttons["Löschen"].set_sensitive(root_ok and n > 0)
        self.file_buttons["Hochladen"].set_sensitive(root_ok)
        self.btn_up.set_sensitive(bool(self.files_rel))

    def refresh_files(self) -> None:
        self.open_folder(self.files_rel)

    def open_folder(self, rel: str) -> None:
        root = self._nas_root()
        # neuer Lauf – ein langsameres Ergebnis eines früheren Ordners wird verworfen
        done = self._folder_run.guard(lambda r: self._on_folder(root, rel, r))
        self.file_store.clear()
        if root is None:
            self.files_path.set_text("NAS nicht eingehängt")
            self._update_file_buttons()
            return
        run_async(lambda: nasfiles.list_dir(root, rel), done)

    def _on_folder(self, root: str, rel: str, result) -> None:
        if isinstance(result, Exception):
            self.status(f"Ordner nicht lesbar: {result}")
            if rel:
                self.open_folder(nasfiles.parent(rel))
            return
        self.files_rel = rel
        self.files_path.set_text(f"NAS: /{rel}")
        self.files_path.set_tooltip_text(f"{root}/{rel}" if rel else root)
        self.file_store.clear()
        for e in result:
            icon = "folder-symbolic" if e.is_dir else "emblem-symbolic-link-symbolic" if e.is_link \
                else "text-x-generic-symbolic"
            self.file_store.append([icon, e.name, "" if e.is_dir else fmt.size(e.size),
                                    fmt.date_time(e.mtime), e.is_dir, e.size])
        self._update_file_buttons()

    def _on_file_activated(self, view, path, _col) -> None:
        row = view.get_model()[path]
        if row[4]:
            self.open_folder(nasfiles.join(self.files_rel, row[1]))

    def _on_file_key(self, _view, event) -> bool:
        if event.keyval == Gdk.KEY_Delete:
            self.on_delete_files(None)
            return True
        if event.keyval == Gdk.KEY_F2:
            self.on_rename(None)
            return True
        if event.keyval == Gdk.KEY_BackSpace and self.files_rel:
            self.open_folder(nasfiles.parent(self.files_rel))
            return True
        return False

    def _file_op(self, op, done_msg: str) -> None:
        def finished(result) -> None:
            if isinstance(result, Exception):
                self.status(f"Fehler: {result}")
                confirm_error(self, str(result))
            else:
                self.status(done_msg)
            self.refresh_files()
            self.refresh_images()
            self.refresh_nas_status()
        run_async(op, finished)

    def on_new_folder(self, _btn) -> None:
        root = self._nas_root()
        name = root and ask_text(self, "Neuer Ordner", "Name des neuen Ordners:")
        if name:
            rel = self.files_rel
            self._file_op(lambda: nasfiles.make_dir(root, rel, name), f"Ordner „{name.strip()}“ angelegt")

    def on_rename(self, _btn) -> None:
        root, names = self._nas_root(), self._selected_files()
        if not root or len(names) != 1:
            return
        if self._in_use(f"„{names[0]}“", os.path.join(root, self.files_rel, names[0])):
            return
        new = ask_text(self, "Umbenennen", f"Neuer Name für „{names[0]}“:", names[0])
        if new and new != names[0]:
            rel = self.files_rel
            self._file_op(lambda: nasfiles.rename(root, rel, names[0], new), f"Umbenannt in „{new.strip()}“")

    def on_delete_files(self, _btn) -> None:
        root, names = self._nas_root(), self._selected_files()
        if root and names:
            self._confirm_delete(root, self.files_rel, names)

    def on_delete_image(self, _btn) -> None:
        root = self._nas_root()
        model, it = self.image_view.get_selection().get_selected()
        if it is not None and model[it][self.C_AREA] == "demo":
            root = str(demostore.base())     # Demo-Images liegen lokal, nie auf dem NAS
        if not root or it is None:
            return
        if model[it][self.C_KIND] == "folder":
            rel = model[it][self.C_REL]
            if not self._in_use(f"Ordner „{rel}“", os.path.join(root, archive.ARCHIVE_DIR, rel)):
                self._archive_op(lambda: archive.delete_folder(root, rel), f"Ordner „{rel}“ gelöscht")
            return
        if model[it][self.C_KIND] == "osfolder" and "/" in model[it][self.C_REL]:
            rel = model[it][self.C_REL]
            if not self._in_use(f"Ordner „{rel}“", os.path.join(root, oslib.OS_DIR, rel)):
                self._archive_op(lambda: oslib.delete_folder(root, rel), f"Ordner „{rel}“ gelöscht")
            return
        if model[it][self.C_KIND] == "iso":
            path = model[it][self.C_PATH]
            if self._in_use(f"„{os.path.basename(path)}“", path):
                return
            if confirm(self, f"„{os.path.basename(path)}“ endgültig löschen?",
                       f"{model[it][self.C_NAME]} · {model[it][self.C_SIZE]}\n\n"
                       "Das NAS hat keinen Papierkorb für das Tool – gelöschte Daten sind weg."):
                self._archive_op(lambda: oslib.delete_iso(root, path), f"„{os.path.basename(path)}“ gelöscht")
            return
        if model[it][self.C_KIND] != "image":
            return
        if model[it][self.C_PATH] in self.checking:
            confirm_error(self, "Dieses Image wird gerade geprüft – Löschen ist erst danach möglich.")
            return
        try:
            rel_path = os.path.relpath(model[it][self.C_PATH], root)
        except ValueError:
            return
        if rel_path.startswith(".."):
            return
        self._confirm_delete(root, nasfiles.parent(rel_path), [os.path.basename(rel_path)])

    def _confirm_delete(self, root: str, rel: str, names: list[str], parent: Gtk.Window | None = None,
                        extra: str = "") -> None:
        """Erst Umfang zählen (kann bei Images dauern), dann nachfragen, dann löschen.
        Liest ein laufender Auftrag einen der Einträge (bzw. etwas darin) → Meldung, nichts löschen."""
        paths = [os.path.join(root, rel, n) for n in names]
        what = f"„{names[0]}“" if len(names) == 1 else f"{len(names)} Einträge"
        if self._in_use(what, *paths, parent=parent):
            return
        self.status("Umfang wird ermittelt …")

        def ask(result) -> None:
            if isinstance(result, Exception):
                self.status(f"Fehler: {result}")
                return
            files, size = result
            if not confirm(parent or self, f"{what} endgültig löschen?",
                           extra + f"{files} Datei(en), {fmt.size(size)} in NAS: /{rel}\n\n"
                           "Das NAS hat keinen Papierkorb für das Tool – gelöschte Daten sind weg."):
                self.status("Löschen abgebrochen")
                return
            if self._in_use(what, *paths, parent=parent):        # seit der Rückfrage gestartet
                return
            self.status(f"Wird gelöscht: {what} …")
            self._file_op(lambda: nasfiles.delete(root, rel, names), f"{what} gelöscht")

        run_async(lambda: nasfiles.measure(root, rel, names), ask)

    # ---------- NAS-Status ----------

    def open_nas_dialog(self) -> None:
        if self.nas_dialog is not None:
            self.nas_dialog.present()
            return
        self.nas_dialog = NasDialog(self, self.cfg, self._on_nas_changed)
        self.nas_dialog.connect("destroy", lambda _d: setattr(self, "nas_dialog", None))

    def _on_nas_changed(self, _cfg: config.NasConfig) -> None:
        self._update_nas_web()
        self.refresh_nas_status()

    def _update_nas_web(self) -> None:
        url = nas.web_url(self.cfg.nas)
        self.btn_nas_web.set_sensitive(bool(url))
        self.btn_nas_web.set_tooltip_text(f"NAS-Webseite öffnen ({url})" if url
                                          else "NAS-Webseite: zuerst unter Datei →NAS-Verbindung den Host eintragen")

    def refresh_nas_status(self, auto_mount: bool = False) -> bool:
        """Kurzstatus im Hintergrund abfragen (Timer: True = weiterlaufen). Läuft schon eine Abfrage, nicht doppelt;
        hängt sie zu lange (CIFS antwortet nicht), gilt das NAS als nicht verbunden."""
        if self.nas_mount.begin():
            cfg = self.cfg.nas
            run_async(lambda: nas.quick_status(cfg, auto_mount), lambda st: self._on_nas_status(st, cfg.mount_point))
        elif self.nas_mount.give_up():
            self._show_nas_status(nas.Status("fail", "NAS antwortet nicht – Kabel und NAS prüfen"))
        return True

    def _on_nas_status(self, st, mount_point: str) -> None:
        if isinstance(st, Exception):
            st = nas.Status("fail", str(st))
        again = self.nas_mount.apply(st.state, mount_point)
        self._show_nas_status(st)
        if again:
            self.refresh_nas_status()

    def _show_nas_status(self, st: nas.Status) -> None:
        cfg = self.cfg.nas
        where = f"{cfg.host}/{cfg.share.strip('/')}" if cfg.host else ""
        if st.state == "ok":
            text, state = f"● NAS verbunden  ({where})", "ok"
        elif st.state == "unconfigured":
            text, state = "● NAS nicht eingerichtet – Datei →NAS-Verbindung …", "fail"
        else:
            text, state = f"● NAS nicht verbunden – {st.reason}", "fail"
        self._set_style(self.nas_status, state)
        self.nas_status.set_text(text)
        self.nas_status.set_tooltip_text(f"{text}\n{where} → {cfg.mount_point}" if where else text)
        if st.state == "ok":
            low = st.low_space
            self.nas_space.set_text(f"Frei: {fmt.size(st.free)} von {fmt.size(st.total)}"
                                    + (" – wenig Platz" if low else ""))
            self.nas_space.set_tooltip_text("Unter 100 GB frei – Images vor dem nächsten Sichern aufräumen"
                                            if low else "Genügend freier Speicher (mehr als 100 GB)")
            self._set_style(self.nas_space, "fail" if low else "ok")
        else:
            self.nas_space.set_text("Frei: –")
            self.nas_space.set_tooltip_text(None)
            self._set_style(self.nas_space, "idle")
        if st.state != self.nas_state:
            self.nas_state = st.state
            if st.state == "ok" and self._nas_root():
                self.cleanup_software_folder(self._nas_root())     # einmal je Verbindung
            # Wechsel verbunden ↔ getrennt: Listen neu laden bzw. leeren
            self.refresh_images()
            self.refresh_files()
            self._update_file_buttons()

    @staticmethod
    def _set_style(label: Gtk.Label, state: str) -> None:
        ctx = label.get_style_context()
        for c in ("status-ok", "status-fail", "status-idle"):
            ctx.remove_class(c)
        ctx.add_class(f"status-{state}")

    def refresh_images(self) -> None:
        mp = self._nas_root()
        demo = self.demo_running()

        def work():
            demo_tree = demo_saved = None
            if demo:   # Demo-Speicher: lokal, unabhängig vom NAS
                try:
                    root = demostore.ensure()
                    demo_tree, demo_saved = archive.scan(root), backups.list_backups(root)
                except OSError as e:
                    demo_tree = e
            if mp is None:
                return None, None, None, demo_tree, demo_saved
            tree = archive.scan(mp)
            try:
                distribute.ensure(mp)  # Verteilen/Software, Verteilen/Test Files, Verteilen/Content
            except OSError:
                pass
            try:
                oslib.ensure_layout(mp)  # OS/Windows, OS/Linux, OS/Sonstige anlegen
                systems = oslib.scan(mp)
            except (OSError, oslib.OsLibError, nasfiles.FileError) as e:
                systems = e
            try:
                saved = backups.list_backups(mp)
            except OSError as e:
                saved = e
            return tree, systems, saved, demo_tree, demo_saved

        # mehrere Läufe kurz nacheinander (Auftragsende, Löschen, Timer) – nur der zuletzt
        # gestartete zählt, sonst zeigt ein langsamer alter Scan z. B. ein gelöschtes Image wieder
        run_async(work, self._images_run.guard(self._on_images))

    def _image_row(self, img: nas.ImageInfo, rel: str, area: str) -> list:
        self._image_checks[str(img.path)] = img.check
        self._image_info[str(img.path)] = img     # Master/Demo fürs Kontextmenü ohne NAS-Zugriff
        tip = str(img.path) + ("\n" + imagecheck.tooltip(img.check) if imagecheck.checkable(img) else "")
        return [IMAGE_ICONS.get(img.kind, FILE_IMAGE_ICON), ("★ Master · " if img.master else "") + img.name,
                img.kind, fmt.size(img.size),
                fmt.date_time(img.mtime), img.size, str(img.path), "image", rel, area, tip]

    def _check_cell(self, _col, cell, model, it, _data=None) -> None:
        if model[it][self.C_KIND] != "image":
            cell.set_property("markup", "")
            return
        path = model[it][self.C_PATH]
        if path in self.checking:
            cell.set_property("markup", '<span foreground="#757575">wird geprüft …</span>')
        else:
            cell.set_property("markup", imagecheck.cell(self._image_checks.get(path)))

    # ---------- Image prüfen ----------

    def check_folder(self, rel: str | None) -> None:
        """Alle Images eines Ordners (mit Unterordnern) prüfen; rel=None = „Nicht einsortiert“."""
        tree = self._image_tree
        if tree is None:
            return
        if rel is None:
            images, title = list(tree.unsorted), "Nicht einsortiert"
        else:
            def find(folders):
                for f in folders:
                    if f.rel == rel:
                        return f
                    hit = find(f.folders)
                    if hit:
                        return hit
                return None
            folder = find(tree.folders)
            images, title = (archive.Tree([], [folder]).all_images() if folder else []), f"Ordner „{rel}“"
        paths = [str(i.path) for i in images if imagecheck.checkable(i)]
        if not paths:
            self.status(f"{title}: keine prüfbaren Images (nur Okula- und Clonezilla-Images)")
            return
        self.check_images(paths, title)

    def check_images(self, paths: list[str], title: str) -> None:
        paths = [p for p in paths if p not in self.checking]
        if not paths:
            self.status("Diese Images werden schon geprüft")
            return
        self.checking.update(paths)
        self.image_view.queue_draw()
        self.status(f"{title}: Image wird geprüft …" if len(paths) == 1
                    else f"{title}: {len(paths)} Images werden geprüft …")

        def result(path: str, res: dict) -> None:
            self.checking.discard(path)
            self._image_checks[path] = res
            self.image_view.queue_draw()
            self._check_history(path, res)

        def finished(results: list, cancelled: bool) -> None:
            self.checking.difference_update(paths)
            self.status(imagecheck.summary(results, cancelled))
            self.refresh_images()
            for win in self.device_windows.values():
                win.load_images()

        CheckWindow(self, paths, title, result, finished)

    def _check_history(self, path: str, res: dict) -> None:
        """Eintrag im Verlauf des Geräts, zu dem das Image gehört (Okula-Images: Herkunft aus okula-image.json).
        Die Herkunft wird im Hintergrund gelesen (NAS), der Eintrag danach im Hauptthread geschrieben."""
        run_async(lambda: hintergrund.image_source(path),
                  lambda src: self._check_history_done(path, res, src))

    def _source_device(self, src) -> devices.Device | None:
        """Gerät zur Herkunft eines Images (source.device_id bzw. agent_id), sonst None."""
        if not isinstance(src, dict) or not src:
            return None
        return self.store.devices.get(src.get("device_id") or "") or next(
            (d for d in self.store.devices.values() if src.get("agent_id") and src["agent_id"] in d.agent_ids), None)

    def _check_history_done(self, path: str, res: dict, src) -> None:
        dev = self._source_device(src)
        if dev is None:
            return
        status = res.get("status")
        text = f"Image geprüft: {imagecheck.SYMBOL.get(status, '')} {imagecheck.LABEL.get(status, '')} – " \
               f"{Path(path).name}" + (f" ({res['file']})" if res.get("file") and status != imagecheck.OK else "")
        self.store.add_history(dev, "image", text, ok=status == imagecheck.OK if status != imagecheck.UNCHECKABLE
                               else None)

    def _iso_row(self, iso: oslib.IsoInfo) -> list:
        sha = iso.meta.get("sha256", "")
        tip = f"{iso.name}\n{iso.title} · {oslib.describe(iso.meta)}" + (f"\nSHA-256 {sha}" if sha else "")
        return [OS_ICONS.get(iso.family, "okula-os-other"), iso.display, oslib.describe(iso.meta),
                fmt.size(iso.size), fmt.date_time(iso.mtime), iso.size, str(iso.path), "iso",
                iso.rel, "os", tip]

    def _add_os_tree(self, systems, keys: set[str]) -> int:
        store = self.image_store
        self._isos = {}
        if isinstance(systems, Exception):
            store.append(None, ["dialog-warning-symbolic", "Betriebssysteme: nicht lesbar", "", "", "", 0, "",
                                "osroot", "", "os", str(systems)])
            return 0
        isos = [i for f in systems for i in f.all_isos()]
        self._isos = {str(i.path): i for i in isos}
        total = sum(i.size for i in isos)
        root = store.append(None, ["media-optical-symbolic", f"Betriebssysteme ({len(isos)})", "",
                                   fmt.size(total) if total else "", "", total, "", "osroot", "", "os",
                                   f"ISO-Dateien in NAS: /{oslib.OS_DIR} – „ISO hinzufügen …“ oder Dateien "
                                   "hierher ziehen"])

        def add(parent, folder: oslib.OsFolder) -> None:
            if folder.color:
                self._img_colors[("os", folder.rel)] = folder.color
            size = folder.size()
            it = store.append(parent, ["folder-symbolic", f"{folder.name} ({folder.count()})", "Ordner",
                                       fmt.size(size) if size else "", "", size, "", "osfolder",
                                       folder.rel, "os", f"NAS: /{oslib.OS_DIR}/{folder.rel}"])
            for sub in folder.folders:
                add(it, sub)
            for iso in folder.isos:
                store.append(it, self._iso_row(iso))

        for folder in systems:
            add(root, folder)
        if self._expand_after_os is not None:
            parts = self._expand_after_os.split("/") if self._expand_after_os else []
            keys |= {"osroot:"} | {"osfolder:" + "/".join(parts[:i]) for i in range(1, len(parts) + 1)}
            self._expand_after_os = None
        return len(isos)

    # ---------- Reiter Backups (Datei-Backups aller Geräte) ----------

    # Spalten: Icon, Gerät bzw. Datum, Notiz, Inhalt, Grösse, Bytes, Pfad (nur Backups), Art (device/backup), Tooltip
    B_ICON, B_NAME, B_NOTE, B_SUMMARY, B_SIZE, B_BYTES, B_PATH, B_KIND, B_TIP = range(9)

    def _build_backups_tab(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=6)
        head = Gtk.Box(spacing=6)
        self.bk_count = Gtk.Label(label="", xalign=0, ellipsize=Pango.EllipsizeMode.END)
        head.pack_start(self.bk_count, True, True, 0)
        self.bk_filter = Gtk.SearchEntry(placeholder_text="Gerät oder Notiz suchen", width_chars=22)
        self.bk_filter.connect("search-changed", lambda _e: self._fill_backups())
        head.pack_start(self.bk_filter, False, False, 0)
        btn_refresh = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        btn_refresh.set_tooltip_text("Backup-Liste neu laden")
        btn_refresh.connect("clicked", lambda _b: self.refresh_images())
        head.pack_start(btn_refresh, False, False, 0)
        box.pack_start(head, False, False, 0)

        self.backup_store = Gtk.TreeStore(str, str, str, str, str, GObject.TYPE_INT64, str, str, str)
        view = Gtk.TreeView(model=self.backup_store)
        col = Gtk.TreeViewColumn("Gerät / Datum")
        icon = Gtk.CellRendererPixbuf()
        col.pack_start(icon, False)
        col.add_attribute(icon, "icon-name", self.B_ICON)
        text = Gtk.CellRendererText()
        col.pack_start(text, True)
        col.add_attribute(text, "text", self.B_NAME)
        col.set_resizable(True)
        view.append_column(col)
        for title, idx in (("Notiz", self.B_NOTE), ("Inhalt", self.B_SUMMARY), ("Grösse", self.B_SIZE)):
            cell = Gtk.CellRendererText()
            if idx in (self.B_NOTE, self.B_SUMMARY):
                cell.set_property("ellipsize", Pango.EllipsizeMode.END)
                cell.set_property("width-chars", 14)
            c = Gtk.TreeViewColumn(title, cell, text=idx)
            c.set_resizable(True)
            c.set_expand(idx == self.B_NOTE)
            view.append_column(c)
        remember_columns(view, "backups", {"Gerät / Datum": 240, "Notiz": 200})
        view.set_tooltip_column(self.B_TIP)
        view.get_selection().connect("changed", lambda _s: self._on_backup_selected())
        view.connect("row-activated", self._on_backup_activated)
        view.connect("button-press-event", self._on_backup_button)
        self.backup_view = view
        self._backups: dict[str, backups.BackupInfo] = {}
        box.pack_start(scrolled(view), True, True, 0)

        bar = Gtk.Box(spacing=6)
        self.bk_buttons: dict[str, Gtk.Button] = {}
        for key, label, handler in (("restore", "Zurückspielen / herunterladen …", self.start_file_restore),
                                    ("note", "Notiz …", self.edit_backup_note),
                                    ("details", "Details …", lambda b: BackupDetailsDialog(self, b)),
                                    ("delete", "Löschen …", self.delete_backup)):
            b = Gtk.Button(label=label, sensitive=False)
            b.connect("clicked", lambda _b, h=handler: (bk := self._selected_backup()) and h(bk))
            (bar.pack_end if key == "delete" else bar.pack_start)(b, False, False, 0)
            self.bk_buttons[key] = b
        box.pack_start(bar, False, False, 0)
        hint = Gtk.Label(xalign=0, wrap=True)
        hint.set_markup(f"<small>Datei-Backups in NAS: /{backups.BACKUP_DIR} · neues Backup: Gerät öffnen → "
                        "„Backup erstellen …“ · Doppelklick = zurückspielen bzw. herunterladen · Rechtsklick für "
                        "weitere Aktionen</small>")
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        return box

    def _set_backups(self, saved) -> None:
        if isinstance(saved, Exception):
            self._backups = {}
            self._fill_backups(f"Backups nicht lesbar: {saved}")
        else:
            self._backups = {str(b.path): b for b in saved}
            self._fill_backups()
        for win in self.device_windows.values():
            win.load_backups()

    def _fill_backups(self, error: str = "") -> None:
        selected = (b := self._selected_backup()) and str(b.path)
        needle = self.bk_filter.get_text().strip().lower()
        everything = self.all_backups()
        shown = [b for b in everything.values() if not needle or needle in b.device.lower()
                 or needle in b.note.lower() or needle in b.summary.lower()]
        store = self.backup_store
        store.clear()
        by_device: dict[str, list] = {}
        for b in shown:
            demo = str(b.path) in self._demo_backups
            by_device.setdefault(f"{b.device} – {demostore.TITLE}" if demo else b.device, []).append(b)
        for device, items in sorted(by_device.items(), key=lambda kv: kv[0].lower()):
            size = sum(b.size for b in items)
            it = store.append(None, ["computer-symbolic", f"{device} ({len(items)})", "", "",
                                     fmt.size(size), size, "", "device", ""])
            for b in sorted(items, key=lambda b: b.created, reverse=True):
                tip = (f"Notiz: {b.note}\n\n" if b.note else "") + "\n".join(b.manifest.get("description", []))
                store.append(it, ["package-x-generic-symbolic" if b.storage == "tar" else "folder-documents-symbolic",
                                  fmt.date_time(b.created)," ".join(b.note.split()), b.summary,
                                  fmt.size(b.size), b.size, str(b.path), "backup",
                                  esc(tip)])
        self.backup_view.expand_all()
        if selected:
            store.foreach(lambda m, p, i: m[i][self.B_PATH] == selected
                          and (self.backup_view.get_selection().select_iter(i), True)[1])
        total = sum(b.size for b in everything.values())
        n_dev = len({b.device for b in everything.values()})
        text = error or (f"{len(everything)} Backup{'s' if len(everything) != 1 else ''} · {n_dev} "
                         f"Gerät{'e' if n_dev != 1 else ''} · {fmt.size(total)}")
        if needle and not error:
            text += f" · {len(shown)} gefunden"
        self.bk_count.set_text(text)
        self._on_backup_selected()

    def _on_backup_selected(self) -> None:
        ok = self._selected_backup() is not None
        for b in self.bk_buttons.values():
            b.set_sensitive(ok)

    def _on_backup_activated(self, view, path, _col) -> None:
        b = self._selected_backup()
        if b is not None:
            self.start_file_restore(b)
        elif view.row_expanded(path):
            view.collapse_row(path)
        else:
            view.expand_row(path, False)

    def _on_backup_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if hit:
            view.get_selection().select_path(hit[0])
        b = self._selected_backup()
        if b is None:
            return True
        menu = Gtk.Menu()
        for label, handler in (("Zurückspielen / herunterladen …", self.start_file_restore),
                               ("Notiz …", self.edit_backup_note),
                               ("Details …", lambda bk: BackupDetailsDialog(self, bk)), (None, None),
                               ("Löschen …", self.delete_backup)):
            if label is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            item = Gtk.MenuItem(label=label)
            item.connect("activate", lambda _i, h=handler: h(b))
            menu.append(item)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    def edit_backup_note(self, b: backups.BackupInfo, parent: Gtk.Window | None = None) -> None:
        text = edit_note(parent or self, b)
        if text is not None and text.strip() != b.note:
            path = b.path
            self._archive_op(lambda: backups.set_note(path, text), "Notiz gespeichert")

    def delete_backup(self, b: backups.BackupInfo, parent: Gtk.Window | None = None) -> None:
        root = self.root_of(b.path)
        if root is None:
            confirm_error(parent or self, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        rel_path = os.path.relpath(b.path, root)
        if rel_path.startswith(".."):
            return
        if self._in_use("Dieses Backup", b.path, parent=parent):
            return
        extra = f"{b.device} · {fmt.date_time(b.created)} · {b.summary}\n" + (f"Notiz: {b.note}\n" if b.note else "")
        self._confirm_delete(root, nasfiles.parent(rel_path), [os.path.basename(rel_path)], parent, extra + "\n")

    def _selected_backup(self) -> backups.BackupInfo | None:
        model, it = self.backup_view.get_selection().get_selected()
        if it is None or model[it][self.B_KIND] != "backup":
            return None
        return self.all_backups().get(model[it][self.B_PATH])

    def all_backups(self) -> dict[str, backups.BackupInfo]:
        """NAS-Backups und – bei eingeschaltetem Demo-Gerät – die Demo-Backups (lokal)."""
        return {**self._backups, **(self._demo_backups if self.demo_running() else {})}

    def _on_images(self, result) -> None:
        if isinstance(result, Exception):
            self.status(f"Images konnten nicht gelesen werden: {result}")
            return
        tree, systems, saved, demo_tree, demo_saved = result
        self._demo_tree = demo_tree if isinstance(demo_tree, archive.Tree) else None
        self._demo_backups = {str(b.path): b for b in demo_saved or []}
        old_demo: list[nas.ImageInfo] = []
        if tree is not None:
            # Demo-Images, die früher auf dem NAS entstanden sind: ausblenden (Hinweis zum Löschen)
            old_demo = demostore.nas_demo_images(tree.all_images())
            tree.unsorted = [i for i in tree.unsorted if not i.demo]

            def strip(folders: list[archive.Folder]) -> None:
                for f in folders:
                    f.images = [i for i in f.images if not i.demo]
                    strip(f.folders)
            strip(tree.folders)
        self._image_tree = tree
        self._old_demo_images = old_demo
        keys = self._expanded_keys() if self._images_loaded else {"unsorted:", "osroot:"}
        keys.add("demo:")   # Bereich „Demo (lokal …)“ immer aufgeklappt
        if self._expand_after_refresh is not None:
            parts = self._expand_after_refresh.split("/") if self._expand_after_refresh else []
            keys |= {"folder:" + "/".join(parts[:i]) for i in range(1, len(parts) + 1)}
            self._expand_after_refresh = None
        store = self.image_store
        store.clear()
        self._image_checks = {}
        self._image_info = {}
        self._img_colors = {}
        if self.demo_running():
            images = self._demo_tree.all_images() if self._demo_tree else []
            demo_root = store.append(None, ["applications-games-symbolic", f"{demostore.TITLE} ({len(images)})",
                                            "", fmt.size(sum(i.size for i in images)), "", 0, "", "demo", "",
                                            "demo", f"Demo-Speicher {demostore.base()} – nur für das Demo-Gerät, "
                                            "das NAS wird nie benutzt"])
            if isinstance(demo_tree, Exception):
                store.append(demo_root, ["dialog-warning-symbolic", f"Demo-Speicher nicht lesbar: {demo_tree}", "",
                                         "", "", 0, "", "info", "", "demo", ""])
            for img in sorted(images, key=lambda i: (not i.master, i.path.name.lower())):
                img.name = img.path.name           # kurz: „DEMO-Master-Win11“ statt „DEMO-PC – …“
                store.append(demo_root, self._image_row(img, "", "demo"))
        if tree is None:
            self.img_count.set_text("NAS nicht verbunden" + (" · Demo lokal" if self.demo_running() else ""))
            self.set_tab_counter(TAB_IMAGES, "")
            self._isos = {}
            self._set_backups([])
            self._restore_expanded(keys)
            self._images_loaded = True
            self._on_image_selected(self.image_view.get_selection())
            return
        if old_demo:
            store.append(None, ["dialog-information-symbolic",
                                f"{len(old_demo)} alte Demo-Image{'s' if len(old_demo) != 1 else ''} auf dem NAS "
                                "(ausgeblendet)", "", fmt.size(sum(i.size for i in old_demo)), "", 0, "",
                                "olddemo", "", "olddemo",
                                "Früher auf dem NAS entstandene Demo-Images – Rechtsklick → „Alte Demo-Images vom "
                                "NAS löschen …“. Demo-Daten liegen heute nur noch lokal."])
        unsorted = store.append(None, ["folder-download-symbolic", f"Nicht einsortiert ({len(tree.unsorted)})", "",
                                       fmt.size(sum(i.size for i in tree.unsorted)), "", 0, "", "unsorted",
                                       "", "unsorted", ""])
        for img in tree.unsorted:  # neueste zuerst
            store.append(unsorted, self._image_row(img, "", "unsorted"))

        def add(parent, folder: archive.Folder) -> None:
            if folder.color:
                self._img_colors[("archive", folder.rel)] = folder.color
            total = folder.size()  # inklusive Unterordner
            it = store.append(parent, ["folder-symbolic", f"{folder.name} ({folder.count()})", "Ordner",
                                       fmt.size(total) if total else "", "", total, "", "folder",
                                       folder.rel, "archive", ""])
            for sub in folder.folders:
                add(it, sub)
            for img in folder.images:
                store.append(it, self._image_row(img, folder.rel, "archive"))

        for folder in tree.folders:
            add(None, folder)
        n_isos = self._add_os_tree(systems, keys)
        self._set_backups(saved)
        self._restore_expanded(keys)
        self._images_loaded = True
        self.img_count.set_text(f"{len(tree.all_images())} Images · {len(tree.unsorted)} nicht einsortiert · "
                                f"{n_isos} ISOs")
        self.set_tab_counter(TAB_IMAGES, f"{len(tree.all_images())} · {n_isos} ISOs")
        self._on_image_selected(self.image_view.get_selection())

    # ---------- Reiter Geräte ----------

    # Spalten des Gerätebaums: LED bzw. Ordner-Icon, Name, Status, Betriebssystem, zuletzt verbunden, IP,
    # Geräte-ID, Art (unsorted/folder/device), Ordner-rel, Fortschritt 0–100, Balken-Text (leer), Balken zeigen
    D_ICON, D_NAME, D_STATUS, D_OS, D_SEEN, D_IP, D_ID, D_KIND, D_REL, D_PROG, D_PCT, D_BAR, D_AUTO, D_AUTOVIS, \
        D_BAROK, D_AUTOACT = range(16)
    NO_PROGRESS = [0, "", False, False, False, True, False]
    DEV_DND_TARGET = "okula/device-row"

    def _build_device_pane(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        head = Gtk.Box(spacing=6)
        self.btn_open = Gtk.Button(label="Gerät öffnen …", sensitive=False)
        self.btn_open.get_style_context().add_class("suggested-action")
        self.btn_open.set_tooltip_text("Alle Infos, Aufträge mit Log, Verlauf und Notizen (auch Doppelklick)")
        self.btn_open.connect("clicked", lambda _b: self.on_open_device())
        head.pack_start(self.btn_open, False, False, 0)
        self.actions_menu = Gtk.Menu()   # Inhalt: fill_device_menu bei jeder Auswahl bzw. Zustandsänderung
        actions = Gtk.MenuButton(label="Aktionen ▾", popup=self.actions_menu, use_popover=False)
        actions.set_tooltip_text("Aufträge und Neustart für das gewählte Gerät (auch Rechtsklick)")
        head.pack_start(actions, False, False, 0)
        self.dev_search = Gtk.SearchEntry(placeholder_text="Gerät suchen …", width_chars=24)
        self.dev_search.set_tooltip_text("Nach Name, IP oder Betriebssystem filtern")
        self.dev_search.connect("search-changed", lambda _e: self.refresh_devices())
        self._dev_keys_before_search: set[str] | None = None
        self.dev_buttons = {}
        for key, icon, tip, handler in (
                ("folder", "folder-new-symbolic", "Neuer Ordner (im gewählten Ordner, max. 3 Ebenen)",
                 self.on_new_device_folder),
                ("rename", "document-edit-symbolic", "Umbenennen (Ordner oder Gerät)", self.on_rename_device_entry),
                ("delete", "user-trash-symbolic", "Löschen (leerer Ordner bzw. nicht verbundenes Gerät)",
                 self.on_delete_device_entry)):
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.connect("clicked", handler)
            self.dev_buttons[key] = b
        for b in reversed(list(self.dev_buttons.values())):   # rechts aussen, Reihenfolge wie bisher
            head.pack_end(b, False, False, 0)
        head.pack_end(self.dev_search, False, False, 6)
        box.pack_start(head, False, False, 0)

        self.device_store = Gtk.TreeStore(str, str, str, str, str, str, str, str, str, int, str, bool, bool, bool,
                                          bool, bool)
        view = Gtk.TreeView(model=self.device_store)
        col = Gtk.TreeViewColumn("Gerät")
        icon = Gtk.CellRendererPixbuf()
        col.pack_start(icon, False)
        col.add_attribute(icon, "icon-name", self.D_ICON)
        self._dev_colors: dict[str, str] = {}   # Ordner-rel → Farbe
        dot = Gtk.CellRendererText()
        col.pack_start(dot, False)
        col.set_cell_data_func(dot, lambda _c, cell, model, it, _d=None: color_dot_cell(
            cell, self.device_view, self._dev_colors.get(model[it][self.D_REL])
            if model[it][self.D_KIND] in ("folder", "vmfolder") else None))
        text = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        col.pack_start(text, True)
        col.add_attribute(text, "text", self.D_NAME)
        col.set_expand(True)
        col.set_resizable(True)
        col.set_min_width(200)
        view.append_column(col)
        # Automatisierung ein/aus (nur Gerätezeilen)
        toggle = Gtk.CellRendererToggle()
        toggle.connect("toggled", self._on_auto_toggled)
        # pausiert (roter Stopp-Knopf): Häkchen ausgegraut und nicht klickbar
        col = Gtk.TreeViewColumn("Auto", toggle, active=self.D_AUTO, visible=self.D_AUTOVIS,
                                 sensitive=self.D_AUTOACT, activatable=self.D_AUTOACT)
        view.append_column(col)
        # Status: solange etwas läuft, Fortschrittsbalken mit Prozent, daneben Auftrag und Restzeit
        col = Gtk.TreeViewColumn("Status")
        bar = Gtk.CellRendererProgress()
        bar.set_fixed_size(90, -1)
        col.pack_start(bar, False)
        # „sensitive“ aus = Auftrag fehlgeschlagen → roter Balken (CSS :disabled)
        for attr, idx in (("value", self.D_PROG), ("text", self.D_PCT), ("visible", self.D_BAR),
                          ("sensitive", self.D_BAROK)):
            col.add_attribute(bar, attr, idx)
        text = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        col.pack_start(text, True)
        col.add_attribute(text, "markup", self.D_STATUS)
        col.set_min_width(340)
        col.set_resizable(True)
        view.append_column(col)
        for title, idx, chars in (("Betriebssystem", self.D_OS, 18),
                                  ("Zuletzt verbunden", self.D_SEEN, 16), ("IP", self.D_IP, 14)):
            cell = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END, width_chars=chars)
            c = Gtk.TreeViewColumn(title, cell, text=idx)
            c.set_resizable(True)
            view.append_column(c)
        remember_columns(view, "geraete", {"Gerät": 260, "Status": 340})
        view.set_enable_tree_lines(True)
        view.get_selection().connect("changed", lambda _s: self._on_device_selected())
        view.connect("row-activated", self._on_device_activated)
        view.connect("button-press-event", self._on_device_button)
        target = [Gtk.TargetEntry.new(self.DEV_DND_TARGET, Gtk.TargetFlags.SAME_WIDGET, 0)]
        view.enable_model_drag_source(Gdk.ModifierType.BUTTON1_MASK, target, Gdk.DragAction.MOVE)
        view.enable_model_drag_dest(target, Gdk.DragAction.MOVE)
        view.connect("drag-data-get", self._on_drag_get)
        view.connect("drag-data-received", self._on_device_drag_received)
        self.device_view = view
        box.pack_start(scrolled(view), True, True, 0)

        hint = Gtk.Label(xalign=0, wrap=True)
        hint.set_markup("<small>Gerät per Maus in Ordner ziehen</small>")
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        return box

    # ---------- Geräte: Anzeige ----------

    def _protected_guard(self, device_id: str, disk: str) -> str:
        """Harte Prüfung vor jedem schreibenden Auftrag (JobManager.guard): Disks laut letztem Beacon des Agents."""
        dev = self.store.devices.get(device_id)
        if dev is None:
            return ""
        agent = self.online_agent(dev)
        return jobs.protected_reason(dev, agent, disk)

    def online_agent(self, dev: devices.Device) -> discovery.AgentInfo | None:
        aid = self.online.get(dev.id)
        return self.agents.get(aid) if aid else None

    def device_status(self, dev: devices.Device) -> str:
        what, fraction, eta = self.device_progress(dev)
        pct = f" {fraction * 100:.0f} %" if fraction is not None else ""
        return " · ".join(p for p in (what + pct, eta) if p)

    def device_progress(self, dev: devices.Device) -> tuple[str, float | None, str]:
        """(was läuft, Fortschritt 0..1, Restzeit) – Aufträge des Tools zuerst, dann die Meldung des Agents."""
        what, fraction, eta = self.jobs.parts(dev.id)
        agent = self.online_agent(dev)
        auto = self.automation.text(dev)
        if what:
            return what, fraction, eta
        tag = vm.GUEST_AGENT_TAG if self.vm_guest_agent(dev) else ""     # Kennzeichen in der Liste
        if agent is None:
            return " · ".join(p for p in (self.vm_state_text(dev) if dev.is_vm else "nicht verbunden", tag, auto)
                              if p), None, ""
        if auto:
            return auto, None, ""
        if agent.agent_id in self.inv_pending:
            return "Inventar wird gelesen …", None, ""
        if not agent.control_port:
            return "Agent-Stick veraltet", None, ""
        if agent.job:  # z. B. Image-Prüfung, die das Tool dem Agent meldet
            return agent.job, agent.progress, ""
        if dev.is_vm:
            return " · ".join(p for p in ("läuft – Agent verbunden", tag, agent.status) if p), None, ""
        return agent.status, None, ""

    def _device_values(self, dev: devices.Device) -> list:
        agent = self.online_agent(dev)
        what, fraction, eta = self.device_progress(dev)
        failed = self.jobs.last_failed(dev.id) if fraction is None else None
        if failed is not None:   # letzter Auftrag fehlgeschlagen: roter Balken, bis der nächste startet
            what, fraction, eta = f"{failed.label} fehlgeschlagen" + (f" · {what}" if what else ""), \
                failed.fraction, ""
        bar = fraction is not None
        status = esc(" · ".join(p for p in (what, eta) if p))
        if bar:
            status = f"<b>{'bei ' if failed else ''}{fraction * 100:.0f} %</b>  {status}"
        if "Automatisierung: Fehler" in what or "fehlgeschlagen" in what:
            status = f'<span foreground="#c62828">{status}</span>'
        return ["okula-led-on" if agent else "okula-led-off", dev.name, status,
                dev.os_name or "–", "jetzt" if agent else fmt.short_time(dev.last_seen) or "–",
                agent.ip if agent else dev.last_ip, dev.id, "device", dev.folder,
                100 if failed else int(fraction * 100) if bar else 0, "", bar, automation.settings(dev).enabled, True,
                failed is None, not self.cfg.automation_paused]

    def refresh_devices(self) -> None:
        """Baum neu aufbauen (neue Geräte, Ordner, Umbenennen) – Auf- und Zuklappen bleibt erhalten."""
        view, store = self.device_view, self.device_store
        query = self.dev_search.get_text().strip()
        keys = self._dev_expanded() if self._devices_loaded else {"unsorted:"}
        if query and self._dev_keys_before_search is None:     # Suche beginnt: Aufklappen von vorher merken
            self._dev_keys_before_search = keys
        elif not query and self._dev_keys_before_search is not None:
            keys, self._dev_keys_before_search = self._dev_keys_before_search, None

        def hit(dev: devices.Device) -> bool:
            agent = self.online_agent(dev)
            return menus.device_matches(query, dev.name, dev.last_ip, agent.ip if agent else "", dev.os_name)

        hits = menus.folders_with_hits(d.folder for d in self.store.devices.values() if hit(d))
        if query:   # Treffer zeigen: Ordner mit Treffern aufgeklappt
            keys = {"unsorted:"} | {f"folder:{rel}" for rel in hits} | {f"vmfolder:{rel}" for rel in hits}
        if self._dev_expand_after is not None:
            parts = self._dev_expand_after.split("/") if self._dev_expand_after else []
            keys |= {"folder:" + "/".join(parts[:i]) for i in range(1, len(parts) + 1)}
            self._dev_expand_after = None
        keys |= {"vmfolder:" + k[7:] for k in keys if k.startswith("folder:")}
        model, it = view.get_selection().get_selected()
        selected = (model[it][self.D_KIND], model[it][self.D_ID] or model[it][self.D_REL]) if it else None
        store.clear()
        self._dev_colors = {rel: c for rel in self.store.folders if (c := self.store.folder_color(rel))}
        new = sorted(self.store.in_folder(""), key=lambda d: d.first_seen, reverse=True)  # neueste zuerst
        if not query or "" in hits:
            unsorted = store.append(None, ["folder-download-symbolic", f"Neu / nicht einsortiert ({len(new)})",
                                           "", "", "", "", "", "unsorted", ""] + self.NO_PROGRESS)
            for dev in new:
                if hit(dev):
                    store.append(unsorted, self._device_values(dev))
        vms = self.store.in_folder(devices.VM_FOLDER)
        if (vms or vm.available()) and (not query or devices.VM_FOLDER in hits):   # fester Ordner, ohne Unterordner
            folder = store.append(None, ["computer-symbolic", f"{devices.VM_FOLDER} ({len(vms)})", "", "", "", "",
                                         "", "vmfolder", devices.VM_FOLDER] + self.NO_PROGRESS)
            for dev in vms:
                if hit(dev):
                    store.append(folder, self._device_values(dev))

        def count(rel: str) -> int:
            return sum(1 for d in self.store.devices.values() if d.folder == rel or d.folder.startswith(rel + "/"))

        def add(parent, rel: str) -> None:
            it = store.append(parent, ["folder-symbolic", f"{rel.rsplit('/', 1)[-1]} ({count(rel)})", "", "", "",
                                       "", "", "folder", rel] + self.NO_PROGRESS)
            for sub in self.store.folders:
                if sub.rsplit("/", 1)[0] == rel and "/" in sub and (not query or sub in hits):
                    add(it, sub)
            for dev in self.store.in_folder(rel):
                if hit(dev):
                    store.append(it, self._device_values(dev))

        for rel in self.store.folders:
            if "/" not in rel and rel != devices.VM_FOLDER and (not query or rel in hits):
                add(None, rel)

        def walk(it):
            while it is not None:
                row = store[it]
                if row[self.D_KIND] + ":" + row[self.D_REL] in keys and row[self.D_KIND] != "device":
                    view.expand_row(store.get_path(it), False)
                if selected and (row[self.D_KIND], row[self.D_ID] or row[self.D_REL]) == selected:
                    view.expand_to_path(store.get_path(it))
                    view.get_selection().select_iter(it)
                walk(store.iter_children(it))
                it = store.iter_next(it)
        walk(store.get_iter_first())
        self._devices_loaded = True
        self.update_device_rows()

    def update_device_rows(self) -> None:
        """LED, Status und IP der Zeilen nachführen (bei jedem Beacon und Auftrags-Fortschritt)."""
        store = self.device_store

        def walk(it):
            while it is not None:
                row = store[it]
                dev = self.store.devices.get(row[self.D_ID]) if row[self.D_KIND] == "device" else None
                if dev is not None:
                    for i, v in enumerate(self._device_values(dev)):
                        if row[i] != v:
                            row[i] = v
                walk(store.iter_children(it))
                it = store.iter_next(it)
        walk(store.get_iter_first())
        total, online = len(self.store.devices), len(self.online)
        self.set_tab_counter(TAB_DEVICES, f"{total} · {online} verbunden")
        for dev_id, win in list(self.device_windows.items()):
            dev = self.store.devices.get(dev_id)
            if dev is not None:
                state = (dev.id in self.online, self.device_status(dev))
                if self._win_state.get(dev_id) != state:
                    self._win_state[dev_id] = state
                    win.refresh_head()
        self._on_device_selected()

    def _dev_expanded(self) -> set[str]:
        keys = set()

        def walk(it):
            while it is not None:
                row = self.device_store[it]
                if self.device_view.row_expanded(self.device_store.get_path(it)):
                    keys.add(row[self.D_KIND] + ":" + row[self.D_REL])
                walk(self.device_store.iter_children(it))
                it = self.device_store.iter_next(it)
        walk(self.device_store.get_iter_first())
        return keys

    def _selected_device_row(self):
        return self.device_view.get_selection().get_selected()

    def _selected_device(self) -> devices.Device | None:
        model, it = self._selected_device_row()
        if it is None or model[it][self.D_KIND] != "device":
            return None
        return self.store.devices.get(model[it][self.D_ID])

    def _with_device(self, action) -> None:
        dev = self._selected_device()
        if dev is None:
            self.status("Zuerst ein Gerät wählen")
            return
        action(dev)

    def _on_device_selected(self) -> None:
        model, it = self._selected_device_row()
        kind = model[it][self.D_KIND] if it is not None else ""
        dev = self._selected_device()
        agent = self.online_agent(dev) if dev else None
        self.btn_open.set_sensitive(dev is not None)
        self.dev_buttons["rename"].set_sensitive(kind in ("folder", "device"))
        self.dev_buttons["delete"].set_sensitive(kind == "folder" or (dev is not None and agent is None and (
            not dev.is_vm or not self.vm_why(dev, "delete"))))
        if not self.actions_menu.get_visible():    # offenes Menü nicht unter der Maus umbauen
            self.fill_device_menu(self.actions_menu, dev)
        # Menü Gerät: dieselben Regeln wie „Aktionen ▾“ und Rechtsklick
        items = getattr(self, "menu_items", {})
        reasons = self.device_reasons(dev)
        for label, key in [(menus.OPEN_LABEL, "open"), *menus.action_keys().items()]:
            item = items.get(menus.clean(label))
            if item is not None:
                item.set_sensitive(not reasons[key])
                item.set_tooltip_text(reasons[key] or None)

    def device_reasons(self, dev: devices.Device | None) -> dict[str, str]:
        """Aktion → Grund, warum sie für das Gerät gesperrt ist ("" = frei); siehe menus.action_reasons."""
        if dev is None:
            return menus.action_reasons(False)
        agent = self.online_agent(dev)
        return menus.action_reasons(
            True, agent is not None, agent is not None and agent.control_port > 0,
            vm_stop_ok=dev.is_vm and not self.vm_why(dev, "stop"),
            reboot_why={f"reboot-{t}": self.reboot_why(dev, t) for t in (neustart.WINDOWS, neustart.AGENT)})

    def device_action(self, key: str, dev: devices.Device) -> None:
        """Geräteaktion aus menus.DEVICE_GROUPS ausführen (Menü Gerät, „Aktionen ▾“, Rechtsklick)."""
        handlers = {
            "image": self.start_image, "backup": self.start_backup, "restore": self.start_restore,
            "file_restore": lambda d: self.start_file_restore(None, d), "install": self.start_install,
            "tweak": self.on_tweak_windows, "software": self.on_install_software, "send": self.on_send_folders,
            "reboot-windows": lambda d: self.reboot_to(d, neustart.WINDOWS),
            "reboot-agent": lambda d: self.reboot_to(d, neustart.AGENT),
            "poweroff": lambda d: self.power(d, "poweroff"), "inventory": self.refresh_inventory,
        }
        handlers[key](dev)

    @staticmethod
    def menu_heading(menu: Gtk.Menu, group: str) -> None:
        """Graue, nicht wählbare Gruppenüberschrift im Menü."""
        head = Gtk.MenuItem(sensitive=False)
        title = Gtk.Label(xalign=0)
        title.set_markup(f'<small><span foreground="#757575">{esc(group)}</span></small>')
        head.add(title)
        menu.append(head)

    def fill_device_menu(self, menu: Gtk.Menu, dev: devices.Device | None) -> None:
        """„Aktionen ▾“ (Haupt- und Gerätefenster) und oberer Teil des Rechtsklicks: Gruppen mit grauer
        Überschrift, Grund im Tooltip."""
        for child in menu.get_children():
            menu.remove(child)
        reasons = self.device_reasons(dev)
        for n, (group, entries) in enumerate(menus.DEVICE_GROUPS):
            if n:
                menu.append(Gtk.SeparatorMenuItem())
            self.menu_heading(menu, group)
            for key, label in entries:
                item = Gtk.MenuItem.new_with_mnemonic(label)
                item.set_sensitive(not reasons[key])
                item.set_tooltip_text(reasons[key] or menus.TIPS.get(key) or power_tip(key))
                item.connect("activate", lambda _i, k=key: dev is not None and self.device_action(k, dev))
                menu.append(item)
        for child in menu.get_children():
            child.show_all()

    def send_preset_item(self, dev: devices.Device) -> Gtk.MenuItem:
        """Untermenü „Ordner senden mit Vorlage“ (Rechtsklick und „Aktionen ▾“ im Gerätefenster)."""
        agent = self.online_agent(dev)
        send = Gtk.MenuItem(label="Ordner senden mit Vorlage", sensitive=agent is not None and agent.control_port > 0)
        sub = Gtk.Menu()
        for label, preset in (("Software …", "software"), ("Test Files", "testfiles"), ("Content …", "content")):
            item = Gtk.MenuItem(label=label)
            item.connect("activate", lambda _i, p=preset: self.on_send_folders(dev, p))
            sub.append(item)
        send.set_submenu(sub)
        return send

    def append_vm_items(self, menu: Gtk.Menu, dev: devices.Device, skip: frozenset = frozenset()) -> None:
        """Einträge aus vm_actions (ohne die Schlüssel in skip), Grund bzw. Tooltip wie in der Geräteliste."""
        last_separator = True
        for entry in self.vm_actions(dev):
            if entry is None:
                if not last_separator:
                    menu.append(Gtk.SeparatorMenuItem())
                last_separator = True
                continue
            key, label, handler, why, tip = entry
            if key in skip:
                continue
            item = Gtk.MenuItem(label=label, sensitive=not why)
            item.set_tooltip_text(why or tip)
            item.connect("activate", lambda _i, h=handler: h())
            menu.append(item)
            last_separator = False

    def _on_device_activated(self, view, path, _col) -> None:
        row = self.device_store[path]
        if row[self.D_KIND] == "device":
            self.on_open_device()
        elif view.row_expanded(path):
            view.collapse_row(path)
        else:
            view.expand_row(path, False)

    def _on_device_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if hit:
            view.get_selection().select_path(hit[0])
        model, it = self._selected_device_row()
        kind = model[it][self.D_KIND] if it is not None else ""
        dev = self._selected_device()
        agent = self.online_agent(dev) if dev else None
        menu = Gtk.Menu()

        def add(label, handler, sensitive=True):
            menu_item(menu, label, handler, sensitive)

        if dev is not None:
            # oben dasselbe wie „Aktionen ▾“, darunter nur hier: Vorlagen für Ordner senden, Strom, Ordner …
            add("Gerät öffnen …", self.on_open_device)
            menu.append(Gtk.SeparatorMenuItem())
            self.fill_device_menu(menu, dev)
            menu.append(Gtk.SeparatorMenuItem())
            menu.append(self.send_preset_item(dev))
            menu.append(Gtk.SeparatorMenuItem())
        if dev is not None and dev.is_vm:
            # VM: Einschalten, Bildschirm, Ausschalten … über libvirt statt Wake-on-LAN
            self.append_vm_items(menu, dev)
            menu.append(Gtk.SeparatorMenuItem())
            add("Umbenennen …", lambda: self.on_rename_device_entry(None))
            menu.append(Gtk.SeparatorMenuItem())
            add("Inventar exportieren …", lambda: self.export_inventory(marked={dev.id}))
            menu.show_all()
            menu.popup_at_pointer(event)
            return True
        if kind == "vmfolder":
            add("Neue virtuelle Maschine …", self.vm_new)
            menu.append(Gtk.SeparatorMenuItem())
            menu.append(self._device_color_item(devices.VM_FOLDER))
            add("Inventar exportieren …", lambda: self.export_inventory(folder=devices.VM_FOLDER))
            menu.show_all()
            menu.popup_at_pointer(event)
            return True
        if dev is not None:
            # Netzwerkstart: aus der Ferne einschalten (Wake-on-LAN), nicht mögliches ausgegraut mit Grund
            why_wake, why_agent = self.wake_options(dev)
            net = Gtk.MenuItem(label="Netzwerkstart", sensitive=not (why_wake and why_agent))
            sub = Gtk.Menu()
            for label, why, agent_too in (("Einschalten", why_wake, False),
                                          ("Einschalten und Agent starten", why_agent, True)):
                item = Gtk.MenuItem(label=label, sensitive=not why)
                item.set_tooltip_text(why or ("Gerät per Wake-on-LAN einschalten – es startet wie gewohnt" if not
                                              agent_too else "Agent beim nächsten Start vormerken und einschalten – "
                                              "das Gerät verbindet sich danach mit dem Tool"))
                item.connect("activate", lambda _i, a=agent_too: self.wake_device(dev, with_agent=a))
                sub.append(item)
            net.set_submenu(sub)
            if why_wake and why_agent:
                net.set_tooltip_text(why_wake if why_wake == why_agent else f"{why_wake} · {why_agent}")
            menu.append(net)
            menu.append(Gtk.SeparatorMenuItem())
            add("Umbenennen …", lambda: self.on_rename_device_entry(None))
            if dev.folder:
                add("Nach „Neu / nicht einsortiert“", lambda: self._device_op(
                    lambda: self.store.move_device(dev, ""), "Nach „Neu / nicht einsortiert“ verschoben"))
            add("Zusammenführen mit …", lambda: self.on_merge_device(dev), len(self.store.devices) > 1)
            if not demostore.is_demo_device(dev):
                why = self.twin_why(dev)
                item = Gtk.MenuItem(label="VM mit dieser Hardware erstellen …", sensitive=not why)
                item.set_tooltip_text(why or "Virtuelle Maschine mit der Hardware dieses Geräts (digitaler Zwilling)")
                item.connect("activate", lambda _i: self.vm_twin(dev))
                menu.append(item)
            add("Aus der Liste löschen …", lambda: self.on_delete_device_entry(None), agent is None)
            menu.append(Gtk.SeparatorMenuItem())
        add("Neuer Ordner …", lambda: self.on_new_device_folder(None))
        if kind == "folder":
            add("Ordner umbenennen …", lambda: self.on_rename_device_entry(None))
            menu.append(self._device_color_item(model[it][self.D_REL]))
            add("Ordner löschen (nur leer)", lambda: self.on_delete_device_entry(None))
        if kind in ("folder", "unsorted"):
            rel = model[it][self.D_REL] if kind == "folder" else ""
            menu.append(Gtk.SeparatorMenuItem())
            add("Inventar exportieren …", lambda: self.export_inventory(folder=rel))
        elif dev is not None:
            add("Inventar exportieren …", lambda: self.export_inventory(marked={dev.id}))
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    # ---------- Geräte: Ordner, Umbenennen, Löschen, Ziehen ----------

    def _device_op(self, op, done_msg: str) -> bool:
        try:
            op()
        except (devices.DeviceError, nasfiles.FileError, OSError) as e:
            self.status(f"Fehler: {e}")
            confirm_error(self, str(e))
            return False
        self.status(done_msg)
        self.refresh_devices()
        return True

    def _device_color_item(self, rel: str) -> Gtk.MenuItem:
        """„Farbe …“ für einen Ordner der Geräteliste."""
        def op(key: str | None) -> None:
            if rel == devices.VM_FOLDER:
                self.store.ensure_vm_folder()      # Ordner gibt es erst mit der ersten VM
            self.store.set_folder_color(rel, key)

        def apply(key: str | None) -> None:
            name = rel.rsplit("/", 1)[-1]
            self._device_op(lambda: op(key),
                            f"Ordner „{name}“: Farbe {folder_colors.BY_KEY[key].name}" if key
                            else f"Ordner „{name}“: Farbe entfernt")
        return folder_color_item(self, self._dev_colors.get(rel), apply)

    def _device_target_folder(self) -> str:
        model, it = self._selected_device_row()
        if it is None:
            return ""
        return model[it][self.D_REL] if model[it][self.D_KIND] in ("folder", "device") else ""

    def on_new_device_folder(self, _btn) -> None:
        parent = self._device_target_folder()
        if parent and len(parent.split("/")) >= devices.MAX_DEPTH:
            confirm_error(self, f"„{parent}“ liegt schon auf Ebene {devices.MAX_DEPTH} – "
                                "dort sind keine weiteren Unterordner möglich.")
            return
        where = f" in „{parent}“" if parent else " (oberste Ebene)"
        name = ask_text(self, "Neuer Ordner", f"Name des neuen Ordners{where}:")
        if name:
            self._dev_expand_after = parent
            self._device_op(lambda: self.store.make_folder(parent, name), f"Ordner „{name.strip()}“ angelegt")

    def on_rename_device_entry(self, _btn) -> None:
        model, it = self._selected_device_row()
        if it is None:
            return
        dev = self._selected_device()
        if dev is not None:
            new = ask_text(self, "Gerät umbenennen", f"Neuer Name für „{dev.name}“:", dev.name)
            if new and new.strip() != dev.name:
                self._device_op(lambda: self.store.update(dev, name=new), f"Umbenannt in „{new.strip()}“")
                win = self.device_windows.get(dev.id)
                if win:
                    win.refresh_head()        # setzt auch den Namen im Kopf
            return
        if model[it][self.D_KIND] != "folder":
            return
        rel = model[it][self.D_REL]
        old = rel.rsplit("/", 1)[-1]
        new = ask_text(self, "Ordner umbenennen", f"Neuer Name für „{old}“:", old)
        if new and new.strip() != old:
            self._dev_expand_after = rel.rsplit("/", 1)[0] if "/" in rel else ""
            self._device_op(lambda: self.store.rename_folder(rel, new), f"Umbenannt in „{new.strip()}“")

    def on_delete_device_entry(self, _btn) -> None:
        model, it = self._selected_device_row()
        if it is None:
            return
        if model[it][self.D_KIND] == "folder":
            rel = model[it][self.D_REL]
            self._device_op(lambda: self.store.delete_folder(rel), f"Ordner „{rel}“ gelöscht")
            return
        dev = self._selected_device()
        if dev is None:
            return
        if dev.is_vm:
            self.vm_delete(dev)
            return
        if self.online_agent(dev) is not None or self.jobs.summary(dev.id):
            self.status("Verbundene Geräte und Geräte mit laufenden Aufträgen können nicht gelöscht werden")
            return
        if confirm(self, f"„{dev.name}“ aus der Geräteliste löschen?",
                   "Inventar, Verlauf und Notizen dieses Geräts gehen verloren. Images auf dem NAS bleiben.\n"
                   "Beim nächsten Start mit dem Agent-Stick wird das Gerät neu erfasst.", ok_label="Löschen"):
            win = self.device_windows.pop(dev.id, None)
            if win:
                win.destroy()
            self._device_op(lambda: self.store.delete(dev), f"„{dev.name}“ gelöscht")
            self.forget_bitlocker(dev)

    def forget_bitlocker(self, dev: devices.Device) -> None:
        """Gerät gelöscht → hinterlegte BitLocker-Schlüssel mit löschen (Root-Helfer, im Hintergrund)."""
        def done(result) -> None:
            if isinstance(result, Exception):
                self.status(f"BitLocker-Schlüssel von „{dev.name}“ nicht entfernt: {result}")
        if bitlocker_keys.available():         # ohne Root-Helfer kann auch nichts gespeichert sein
            run_async(lambda: bitlocker_keys.delete(dev.id), done)

    def on_merge_device(self, dev: devices.Device) -> None:
        """Doppelten Eintrag in ein anderes Gerät übernehmen (Name und Ordner des gewählten Geräts bleiben)."""
        others = sorted((d for d in self.store.devices.values() if d.id != dev.id),
                        key=lambda d: (d.folder.lower(), d.name.lower()))
        if not others:
            return
        dlg = Gtk.Dialog(title="Geräte zusammenführen", transient_for=self, modal=True)
        dlg.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        dlg.add_button("Zusammenführen", Gtk.ResponseType.OK).get_style_context().add_class("destructive-action")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        intro = Gtk.Label(xalign=0, wrap=True, max_width_chars=60)
        intro.set_markup(f"<b>{esc(dev.name)}</b> ist dasselbe Gerät wie:")
        box.pack_start(intro, False, False, 0)
        combo = Gtk.ComboBoxText()
        for d in others:
            where = d.folder or "Neu / nicht einsortiert"
            combo.append(d.id, f"{d.name} – {where}" + (f" – {d.hardware}" if d.hardware else ""))
        same = next((d for d in others if dev.hardware and d.hardware == dev.hardware), others[0])
        combo.set_active_id(same.id)
        box.pack_start(combo, False, False, 0)
        hint = Gtk.Label(xalign=0, wrap=True, max_width_chars=60)
        hint.set_text("Das gewählte Gerät behält Name und Ordner. Verlauf, Netzwerkkarten, Disks und Notizen "
                      "werden übernommen, das Inventar kommt vom zuletzt verbundenen Eintrag. "
                      f"„{dev.name}“ verschwindet danach aus der Liste.")
        hint.get_style_context().add_class("status-idle")
        box.pack_start(hint, False, False, 0)
        dlg.get_content_area().add(box)
        dlg.show_all()
        ok = dlg.run() == Gtk.ResponseType.OK
        keep = self.store.devices.get(combo.get_active_id() or "")
        dlg.destroy()
        if ok and keep is not None:
            self.merge_devices(keep, dev)

    def merge_devices(self, keep: devices.Device, other: devices.Device) -> bool:
        if self.jobs.summary(keep.id) or self.jobs.summary(other.id):
            self.status("Während Aufträge laufen, lassen sich die Geräte nicht zusammenführen")
            return False
        win = self.device_windows.pop(other.id, None)
        if win:
            win.destroy()
        aid = self.online.pop(other.id, None)
        if not self._device_op(lambda: self.store.merge(keep, other),
                               f"„{other.name}“ mit „{keep.name}“ zusammengeführt"):
            return False
        for a, dev_id in list(self.device_of_agent.items()):
            if dev_id == other.id:
                self.device_of_agent[a] = keep.id
        if aid and keep.id not in self.online:
            self.online[keep.id] = aid
        self.update_device_rows()
        self.sync_netboot()
        win = self.device_windows.get(keep.id)
        if win:
            win.refresh()
        return True

    # ---------- Virtuelle Maschinen ----------

    def vm_poll(self) -> None:
        """Zustand aller VMs lesen (ein virsh-Aufruf, im Hintergrund) und die Anzeige nachführen."""
        if self._vm_polling or not (self.store.vm_devices() or self.vm_states):
            return
        if not vm.available():
            self.vm_states, self.vm_error, self.vm_loaded = {}, "libvirt fehlt – sudo ./install.sh", True
            return
        self._vm_polling = True

        def done(result) -> None:
            self._vm_polling = False
            err, states = (str(result), {}) if isinstance(result, Exception) else ("", result)
            changed = (states, err) != (self.vm_states, self.vm_error) or not self.vm_loaded
            self.vm_states, self.vm_error, self.vm_loaded = states, err, True
            if changed:
                self.update_device_rows()
                for win in self.device_windows.values():
                    if win.dev.is_vm:
                        win.refresh_head()

        run_async(self.virsh.states, done)

    def vm_state(self, dev: devices.Device) -> str:
        return self.vm_states.get(dev.vm.get("name", ""), "")

    def vm_state_text(self, dev: devices.Device) -> str:
        """„aus“, „läuft“ … für die Geräteliste und das Gerätefenster."""
        if self.vm_error:
            return "VM-Zustand nicht lesbar"
        if not self.vm_loaded:
            return "Zustand wird gelesen …"
        if dev.vm.get("name") not in self.vm_states:
            return "VM fehlt in libvirt"
        return vm.state_text(self.vm_state(dev))

    def vm_why(self, dev: devices.Device, what: str) -> str:
        """Warum eine VM-Aktion gerade nicht geht ("" = möglich).
        what: start | stop | screen | hardware | delete | snapshot (erstellen, zurück, löschen)."""
        if not vm.available():
            return "libvirt fehlt – sudo ./install.sh am Server ausführen"
        if self.vm_error:
            return f"VM-Zustand nicht lesbar: {self.vm_error}"
        if not self.vm_loaded:
            return "Zustand der VM wird gelesen …"
        state, exists = self.vm_state(dev), dev.vm.get("name") in self.vm_states
        if not exists:
            return "" if what == "delete" else \
                "VM gibt es in libvirt nicht (mehr) – Eintrag mit „VM löschen …“ entfernen"
        if what == "screen":
            return ""
        if dev.vm.get("name") in self.vm_snap_busy:
            return "Ein Snapshot-Vorgang läuft – bitte warten"
        if what == "stop":
            return "" if state in VM_ON else "VM ist ausgeschaltet"
        if state not in VM_OFF:
            return "VM läuft bereits" if what == "start" else "Nur bei ausgeschalteter VM – zuerst herunterfahren"
        if what in ("hardware", "delete", "snapshot") and self.jobs.summary(dev.id):
            return "Auf der VM läuft ein Auftrag"
        return ""

    def vm_actions(self, dev: devices.Device) -> list:
        """Aktionen einer VM: (Schlüssel, Beschriftung, Aktion, Grund falls nicht möglich, Tooltip) bzw. None als
        Trennlinie. Gemeinsam für Rechtsklick in der Geräteliste und das Gerätefenster."""
        start, stop = self.vm_why(dev, "start"), self.vm_why(dev, "stop")
        return [
            ("start", "Einschalten", lambda: self.vm_start(dev, "normal"), start,
             "VM einschalten – ohne Auftrag startet sie von der Disk"),
            ("agent", "Einschalten und Agent starten", lambda: self.vm_start(dev, "agent"), start,
             "Agent beim nächsten Start vormerken und VM einschalten – sie verbindet sich danach mit dem Tool"),
            ("iso", "Von ISO starten …", lambda: self.vm_start(dev, "iso"), start,
             "Einmal von einer ISO aus der ISO-Bibliothek starten (z. B. Windows installieren)"),
            ("screen", "Bildschirm", lambda: self.vm_screen(dev), self.vm_why(dev, "screen"),
             "Bildschirm der VM im eigenen Fenster (wartet, bis die VM läuft)"),
            None,
            ("shutdown", "Herunterfahren", lambda: self.power(dev, "poweroff"), stop,
             "Geordnet herunterfahren (mit Agent über den Agent, sonst Signal an das Betriebssystem)"),
            ("reboot-windows", neustart.LABELS[neustart.WINDOWS], lambda: self.reboot_to(dev, neustart.WINDOWS),
             self.reboot_why(dev, neustart.WINDOWS), "VM von der Disk neu starten (Disk zuerst)"),
            ("reboot-agent", neustart.LABELS[neustart.AGENT], lambda: self.reboot_to(dev, neustart.AGENT),
             self.reboot_why(dev, neustart.AGENT), "VM über den Netzwerkstart in den Agent neu starten "
                                                   "(Netzwerk zuerst, Agent angefordert)"),
            ("poweroff", "Ausschalten …", lambda: self.vm_poweroff(dev), stop,
             "Hart ausschalten wie Stecker ziehen (mit Rückfrage)"),
            None,
            ("hardware", "Hardware ändern …", lambda: self.vm_hardware(dev), self.vm_why(dev, "hardware"),
             "RAM, Kerne, Disk-Grösse, Netzwerkkarte, Gastagent (nur bei ausgeschalteter VM)"),
            ("delete", "VM löschen …", lambda: self.vm_delete(dev), self.vm_why(dev, "delete"),
             "VM, Disk, Snapshots und Geräteeintrag löschen (nur bei ausgeschalteter VM)"),
        ]

    def _vm_task(self, work, done_text: str = "", dev: devices.Device | None = None, after=None,
                 parent: Gtk.Window | None = None, failed=None) -> None:
        """virsh im Hintergrund; Fehler als Meldung (nie Traceback), Erfolg im Verlauf und in der Statuszeile.
        failed() läuft nach einem Fehler (z. B. Anzeige zurücksetzen)."""
        parent = parent or (self._parent_for(dev) if dev is not None else self)

        def done(result) -> None:
            if isinstance(result, Exception):
                msg = str(result) if isinstance(result, vm.VmError) else f"Unerwarteter Fehler: {result}"
                self.status(f"{dev.name}: {msg}" if dev is not None else msg)
                if failed is not None:
                    failed()
                confirm_error(parent, msg)
            else:
                if done_text and dev is not None:
                    self.store.add_history(dev, "vm", done_text)
                    self.status(f"{dev.name}: {done_text}")
                if after is not None:
                    try:
                        after(result)
                    except (devices.DeviceError, OSError, vm.VmError) as e:
                        confirm_error(parent, str(e))
                if dev is not None and dev.id in self.device_windows:
                    self.device_windows[dev.id].refresh()
            self.vm_poll()

        run_async(work, done)

    def vm_new(self) -> None:
        """Extras → Neue virtuelle Maschine … bzw. Rechtsklick auf den Ordner „Virtuelle Maschinen“."""
        if not vm.available():
            confirm_error(self, "libvirt ist nicht installiert – sudo ./install.sh am Server ausführen.")
            return

        def work():
            taken = self.virsh.names()
            existing = [v["profile"] for v in self.virsh.list()]
            return taken, existing, vm.free_disk(), vm.ram_mb()

        def ask(result) -> None:
            taken, existing, free, ram = result
            taken = taken + [d.name for d in self.store.devices.values()]
            dlg = NewVmDialog(self, taken, existing, free, ram)
            ok = dlg.run() == Gtk.ResponseType.OK
            profile_name, name = dlg.values()
            p = vm.profile(profile_name)
            p.guest_agent = dlg.guest_agent()
            dlg.destroy()
            if not ok:
                return
            self.status(f"VM „{name}“ wird angelegt …")
            self._vm_task(lambda: self.virsh.create(p, name), after=lambda full: self._vm_created(full, profile_name))

        self._vm_task(work, after=ask)

    def _vm_created(self, p: vm.VmProfile, profile_name: str) -> None:
        dev = self.store.register_vm(p.name, vm.pre_inventory(p, devices.now()), profile_name)
        self._vm_guest_flag(dev, p)
        self.sync_netboot()               # VM-MAC sofort freischalten
        self._dev_expand_after = devices.VM_FOLDER
        self.refresh_devices()
        self.status(f"VM „{p.name}“ angelegt ({vm.describe(p)}) – Einschalten über Rechtsklick oder im "
                    "Gerätefenster")
        self.open_device(dev)

    # ---------- Digitaler Zwilling ----------

    def twin_why(self, dev: devices.Device) -> str:
        """Warum „VM mit dieser Hardware erstellen …“ nicht geht ("" = möglich)."""
        if dev.is_vm:
            return "Nicht für virtuelle Maschinen"
        if demostore.is_demo_device(dev):
            return "Nicht für das Demo-Gerät"
        if not (dev.inventory.get("disks") and dev.inventory.get("dmi")):
            return "Kein Inventar mit Disks – Gerät einmal mit dem Agent verbinden (bzw. „Inventar neu einlesen“)"
        if not vm.available():
            return "libvirt fehlt – sudo ./install.sh am Server ausführen"
        return ""

    def vm_twin(self, src: devices.Device) -> None:
        """Gerätefenster bzw. Rechtsklick → „VM mit dieser Hardware erstellen …“: Vorschau, dann anlegen und auf
        Wunsch das letzte Image einspielen."""
        parent = self._parent_for(src)
        why = self.twin_why(src)
        if why:
            confirm_error(parent, why)
            return
        root = self.root_for(src)
        known_uuids = tuple(d.key[5:] for d in self.store.devices.values() if d.key.startswith("uuid:"))
        ready, reason = self.netboot_ready()

        def work():
            taken = self.virsh.names()
            existing = [v["profile"] for v in self.virsh.list()]
            images = []
            for img in device_images(root, src) if root is not None else []:
                try:
                    meta = agentclient.load_image(img.path)
                except agentclient.AgentError:
                    continue
                images.append({"path": str(img.path), "name": img.name, "mtime": img.mtime, "master": img.master,
                               "size": int((meta.get("disk") or {}).get("size") or 0)})
            uuids = known_uuids + tuple(p.smbios.uuid.lower() for p in existing)
            return taken, existing, vm.free_disk(), vm.ram_mb(), images, uuids

        def ask(result) -> None:
            taken, existing, free, ram, images, uuids = result
            taken = taken + [d.name for d in self.store.devices.values()]
            server = vm.ServerInfo(cores=os.cpu_count() or 8, ram_free_mb=ram[1], taken_names=tuple(taken),
                                   taken_uuids=uuids)
            try:
                p, notes = vm.profile_from_inventory(src.inventory, server, src.name)
            except vm.VmError as e:
                confirm_error(parent, f"Aus dem Inventar von „{src.name}“ lässt sich keine VM bilden: {e}")
                return
            no_image = "" if images else ("NAS ist nicht verbunden – kein Image einspielbar" if root is None
                                          else "Kein Image dieses Geräts auf dem NAS")
            if images and not ready:
                no_image = f"Image einspielen braucht den Netzwerkstart: {reason}"
            dlg = TwinDialog(parent, src.name, src.inventory, p, notes, taken, existing, free, ram, images, no_image)
            ok = dlg.run() == Gtk.ResponseType.OK
            p, image = dlg.values()
            dlg.destroy()
            if not ok:
                return
            self.status(f"Zwilling „{p.name}“ von {src.name} wird angelegt …")
            self._vm_task(lambda: self.virsh.create(p), after=lambda full: self._twin_created(full, src, image),
                          parent=parent)

        self._vm_task(work, after=ask, parent=parent)

    def _twin_created(self, p: vm.VmProfile, src: devices.Device, image: dict | None) -> None:
        dev = self.store.register_vm(p.name, vm.pre_inventory(p, devices.now()), twin_of=src.id)
        self.store.add_history(dev, "vm", f"Zwilling von {src.name}" + (f" (Image {image['name']})" if image
                                                                         else " (ohne Image)"))
        self.store.add_history(src, "vm", f"Zwilling {p.name} erstellt")
        self.sync_netboot()               # VM-MAC sofort freischalten
        self._dev_expand_after = devices.VM_FOLDER
        self.refresh_devices()
        if src.id in self.device_windows:
            self.device_windows[src.id].refresh()
        self.status(f"Zwilling „{p.name}“ angelegt ({vm.describe(p)})")
        win = self.open_device(dev)
        if image:
            self._twin_restore(dev, p, image)
            win.show_jobs()

    def _twin_restore(self, dev: devices.Device, p: vm.VmProfile, image: dict) -> None:
        """Zwilling bestücken: Einschalten und Agent starten → auf den Agent warten (höchstens 5 min) →
        Image zurückspielen (Prüfung vorher, ohne Anpassen) → herunterfahren. Ein Auftrag im Reiter Aufträge;
        bei einem Fehler bleibt die VM bestehen."""
        name, key, expected = dev.vm["name"], self.key, f"/dev/{vm.disk_name(p)}"
        what = f"Zurückspielen {image['name']} → {expected}"
        dev.boot_request = True
        self.store.save(dev)
        self.store.add_history(dev, "notiz", "Agent beim nächsten Start angefordert")
        self.netboot_changed()

        def work(job: jobs.Job, jm: jobs.JobManager) -> str:
            restoring = False           # ab dem Zurückspielen schreibt _after_job den Verlauf
            try:
                jm.log(job, "Schritt 1/3: VM wird eingeschaltet, der Agent startet per Netzwerkstart")
                jm.progress(job, 0.0, "VM wird eingeschaltet", "Agent starten (1/3)", 0.0)
                self.virsh.start(name, "agent")
                t0 = time.monotonic()
                while True:
                    agent = self.online_agent(dev)
                    if agent is not None and agent.control_port:
                        break
                    if job.cancel.is_set():
                        raise agentclient.AgentError("abgebrochen")
                    waited = time.monotonic() - t0
                    if waited > TWIN_AGENT_TIMEOUT:
                        raise agentclient.AgentError(
                            f"Der Agent hat sich nach {TWIN_AGENT_TIMEOUT // 60} min nicht gemeldet – Bildschirm der "
                            "VM ansehen und Netzwerkstart prüfen (Medien →Netzwerkstart (PXE) …)")
                    jm.progress(job, 0.05 * waited / TWIN_AGENT_TIMEOUT, f"Agent wird erwartet … {waited:.0f} s",
                                "Agent starten (1/3)", waited / TWIN_AGENT_TIMEOUT)
                    time.sleep(2)
                jm.log(job, f"Agent verbunden ({agent.ip}). Schritt 2/3: Image wird zurückgespielt")
                disks = agentclient.get_info(agent.ip, key, agent.control_port).get("disks") or []
                target = next((d["path"] for d in disks if d.get("path") == expected), "") or \
                    (disks[0]["path"] if len(disks) == 1 else "")
                if not target:
                    raise agentclient.AgentError(f"Disk {expected} der VM nicht gefunden")

                def after(job_, path, error) -> None:
                    if error is None:
                        jm.log(job_, "Schritt 3/3: VM wird heruntergefahren")
                    GLib.idle_add(self._after_job, dev.id, job_, f"Zurückspielen {image['name']} → {target}", path,
                                  error, True)

                restoring = True
                jobs.restore_work(agent.ip, key, agent.control_port, image["path"], target, None, True, after)(job, jm)
            except Exception as e:
                # Jeder Fehler muss die Meldung im Hauptfenster auslösen und den Auftrag als fehlgeschlagen beenden.
                GLib.idle_add(self._twin_failed, dev, str(e), job.cancel.is_set(), not restoring)
                raise
            return f"Zwilling bestückt – Image {image['name']} auf {target}, VM wird heruntergefahren"

        def begin() -> None:
            try:
                self.jobs.start(dev.id, "restore", expected, f"Zwilling: {what}", work, source=image["path"])
            except agentclient.AgentError as e:
                confirm_error(self._parent_for(dev), str(e))

        self.sync_netboot(after=begin)      # erst einschalten, wenn „einmal Agent“ beim Netzwerkstart gilt

    def _twin_failed(self, dev: devices.Device, message: str, cancelled: bool, history: bool) -> bool:
        self.vm_poll()
        if cancelled:
            return False
        if history:
            self.store.add_history(dev, "vm", f"Zwilling: Image nicht eingespielt – {message}", ok=False)
        self.status(f"{dev.name}: Image nicht eingespielt – {message}")
        confirm_error(self._parent_for(dev), f"Zwilling „{dev.name}“: Image nicht eingespielt.\n\n{message}\n\n"
                                             "Die VM bleibt bestehen. Das Image lässt sich später mit „Einschalten und "
                                             "Agent starten“ und „Image zurückspielen …“ einspielen.")
        win = self.device_windows.get(dev.id)
        if win:
            win.refresh()
        return False

    def vm_start(self, dev: devices.Device, mode: str) -> None:
        """mode: normal (ohne Auftrag von der Disk), agent (einmal den Agent per Netzwerkstart), iso."""
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "start")
        if why:
            confirm_error(parent, why)
            return
        name = dev.vm["name"]
        if mode == "normal" and vm.blank_disk(dev.inventory, dev.history):     # noch nie ein System
            answer = ask_blank_disk(parent, dev.name)
            if not answer:
                return
            mode = {BLANK_AGENT: "agent", BLANK_ISO: "iso", BLANK_ANYWAY: "normal"}[answer]
        need = int(dev.inventory.get("memory") or 0) // 2**20
        _total, free = vm.ram_mb()
        if need and free and need > free - vm.RAM_RESERVE_MB and not confirm(
                parent, "Wenig freier Arbeitsspeicher",
                f"Die VM braucht {need / 1024:.0f} GB, frei sind {free / 1024:.1f} GB. Andere VMs vorher "
                "herunterfahren – sonst wird der Server langsam.", ok_label="Trotzdem einschalten"):
            return
        if mode == "iso":
            isos = [i for i in self._isos.values() if i.path.suffix.lower() == ".iso"]
            if not isos:
                confirm_error(parent, "Keine ISO in der ISO-Bibliothek – NAS verbinden (Datei →NAS-Verbindung …) "
                                      "bzw. ISO hinzufügen (Medien →ISO hinzufügen …).")
                return
            dlg = IsoDialog(parent, name, isos)
            ok = dlg.run() == Gtk.ResponseType.OK
            path = dlg.path()
            dlg.destroy()
            if ok and path:
                self._vm_task(lambda: self.virsh.start(name, "iso", path),
                              f"VM von ISO gestartet ({os.path.basename(path)})", dev)
            return
        if mode == "agent":
            ready, reason = self.netboot_ready()
            if not ready and not confirm(
                    parent, "Netzwerkstart ist nicht bereit",
                    f"{reason.split(' – ')[0]}. Ohne Netzwerkstart startet die VM nach kurzer Wartezeit ohne Agent "
                    "von der Disk.\n\nEinschalten: Medien →Netzwerkstart (PXE) …", ok_label="Trotzdem einschalten"):
                return
            if not dev.netboot:
                self.store.update(dev, netboot=True)
                self.store.add_history(dev, "notiz", "Netzwerkstart erlaubt")
            if not dev.boot_request:
                dev.boot_request = True
                self.store.save(dev)
                self.store.add_history(dev, "notiz", "Agent beim nächsten Start angefordert")
            self.netboot_changed()
            # erst einschalten, wenn die Startart „einmal Agent“ beim Netzwerkstart gilt
            self.sync_netboot(after=lambda: self._vm_task(lambda: self.virsh.start(name, "agent"),
                                                          "VM eingeschaltet – Agent angefordert", dev))
            return
        if dev.boot_request:          # „Einschalten“ = ohne Agent: Vormerkung aufheben
            dev.boot_request = False
            self.store.save(dev)
            self.store.add_history(dev, "notiz", "Agent beim nächsten Start abbestellt")
            self.sync_netboot()
            self.netboot_changed()
        self._vm_task(lambda: self.virsh.start(name), "VM eingeschaltet", dev)

    def vm_boot_order(self, dev: devices.Device, network_first: bool) -> None:
        """Laufende VM für den nächsten Neustart umstellen: Netzwerk zuerst (Agent angefordert) bzw. Disk zuerst
        (Agent verbunden – ein Neustart danach, z. B. nach dem Zurückspielen, startet das System auf der Disk)."""
        if not dev.is_vm or not vm.available():
            return
        name = dev.vm["name"]

        def done(result) -> None:
            if isinstance(result, Exception):
                self.status(f"{dev.name}: Startreihenfolge der VM nicht umgestellt – {result}")

        run_async(lambda: self.virsh.set_boot_runtime(name, network_first), done)

    def vm_screen(self, dev: devices.Device) -> None:
        """Bildschirm im eigenen Fenster (virt-viewer). Unter Wayland lässt sich ein fremdes Fenster nicht nach
        vorne holen – ein offenes Fenster derselben VM wird darum geschlossen und neu geöffnet."""
        name = dev.vm["name"]
        old = self.vm_viewers.get(name)
        if old is not None and old.poll() is None:
            old.terminate()
        try:
            self.vm_viewers[name] = subprocess.Popen(vm.viewer_command(name), stdout=subprocess.DEVNULL,
                                                     stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            confirm_error(self._parent_for(dev), "virt-viewer fehlt – sudo ./install.sh am Server ausführen.")
            return
        self.status(f"{dev.name}: Bildschirm wird geöffnet …")

    def vm_shutdown(self, dev: devices.Device) -> None:
        """Herunterfahren ohne Agent: Signal an das Betriebssystem der VM (ACPI). Neustarts laufen über
        reboot_to, darum hier nur Herunterfahren."""
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "stop")
        if why:
            confirm_error(parent, why)
            return
        name = dev.vm["name"]
        if not confirm(parent, f"„{dev.name}“ herunterfahren?",
                       "Die VM bekommt das Signal wie beim kurzen Druck auf den Einschaltknopf; das Betriebssystem "
                       "soll geordnet herunterfahren. Reagiert die VM nicht (z. B. ohne Betriebssystem), "
                       "„Ausschalten …“ verwenden.", ok_label="Herunterfahren"):
            return
        self._vm_task(lambda: self.virsh.shutdown(name), "Herunterfahren gesendet (ACPI)", dev)

    def vm_poweroff(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "stop")
        if why:
            confirm_error(parent, why)
            return
        busy = "\n\nAuf der VM läuft ein Auftrag – er bricht ab." if self.jobs.summary(dev.id) else ""
        if not confirm(parent, f"„{dev.name}“ hart ausschalten?",
                       "Wie Stecker ziehen: Das Betriebssystem in der VM wird nicht heruntergefahren, nicht "
                       f"gespeicherte Daten gehen verloren.{busy}", ok_label="Ausschalten"):
            return
        name = dev.vm["name"]
        self._vm_task(lambda: self.virsh.poweroff(name), "VM hart ausgeschaltet", dev)

    def vm_hardware(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "hardware")
        if why:
            confirm_error(parent, why)
            return
        name = dev.vm["name"]

        def edit(result) -> None:
            p, snapshots = result
            dlg = HardwareDialog(parent, name, p, vm.ram_mb()[0], os.cpu_count() or 8, snapshots)
            ok = dlg.run() == Gtk.ResponseType.OK
            new, changes = dlg.profile(), dlg.changes()
            dlg.destroy()
            if ok and changes:
                self._vm_task(lambda: self.virsh.set_profile(name, new), "Hardware geändert: " + ", ".join(changes),
                              dev, after=lambda full: self._vm_guest_flag(dev, full))

        self._vm_task(lambda: (self.virsh.get_profile(name), len(self.virsh.snapshots(name))), dev=dev, after=edit)

    def _vm_guest_flag(self, dev: devices.Device, p: vm.VmProfile) -> None:
        """Gastagent laut Profil im Geräteeintrag vermerken (Kennzeichen in Liste und Gerätefenster,
        Warnung beim Master) – ohne virsh-Aufruf beim Zeichnen der Liste."""
        if bool(dev.vm.get("guest_agent")) == p.guest_agent:
            return
        if p.guest_agent:
            dev.vm["guest_agent"] = True
        else:
            dev.vm.pop("guest_agent", None)
        self.store.save(dev)
        self.update_device_rows()

    @staticmethod
    def vm_guest_agent(dev: devices.Device) -> bool:
        return dev.is_vm and bool(dev.vm.get("guest_agent"))

    def warn_guest_agent_master(self, parent: Gtk.Window, dev: devices.Device | None) -> bool:
        """Master bzw. Image aus einer VM mit Gastagent → Warnung (nicht sperren). True = weiter."""
        if dev is None or not self.vm_guest_agent(dev):
            return True
        return confirm(parent, f"„{dev.name}“ ist eine VM mit Gastagent", vm.GUEST_AGENT_MASTER_WARNING,
                       ok_label="Trotzdem fortfahren")

    def vm_delete(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "delete")
        if why:
            confirm_error(parent, why)
            return
        name = dev.vm["name"]
        if not confirm(parent, f"VM „{name}“ löschen?",
                       "VM, Disk, alle Snapshots und Geräteeintrag werden gelöscht; Images und Backups auf dem NAS "
                       "bleiben.\n\nDie Disk der VM lässt sich danach nicht wiederherstellen.", ok_label="VM löschen"):
            return

        def work() -> bool:
            if name in self.virsh.names():
                self.virsh.delete(name)
                return True
            return False             # schon weg: nur den Eintrag entfernen

        def after(_existed) -> None:
            win = self.device_windows.pop(dev.id, None)
            if win:
                win.destroy()
            viewer = self.vm_viewers.pop(name, None)
            if viewer is not None and viewer.poll() is None:
                viewer.terminate()
            self.store.delete(dev)
            self.forget_bitlocker(dev)
            self.sync_netboot()
            self.refresh_devices()
            self.status(f"VM „{name}“ gelöscht – Images und Backups auf dem NAS bleiben")

        self._vm_task(work, dev=dev, after=after)

    # ---------- Snapshots ----------

    def _snapshot_info(self, dev: devices.Device) -> dict:
        """Stand des Geräteeintrags zum Snapshot: Disks und Systeme aus dem Inventar, Disk leer.
        Beim Zurücksetzen gilt wieder dieser Stand."""
        inv = dev.inventory
        return {"disks": json.loads(json.dumps(inv.get("disks") or [])),
                "systems": json.loads(json.dumps(inv.get("systems") or [])),
                "blank": vm.blank_disk(inv, dev.history)}

    def _snapshots_changed(self, dev_id: str) -> bool:
        win = self.device_windows.get(dev_id)
        if win is not None:
            win.refresh()
            win.load_snapshots()
        return False

    def vm_auto_snapshot(self, dev: devices.Device, action: str) -> None:
        """Häkchen „Vorher Snapshot“: Snapshot direkt vor dem Auftrag. In der VM läuft der Agent, Windows/Linux
        nicht – die Disk ist unbenutzt, darum auch bei laufender VM. Fehler als VmError → Auftrag nicht starten.
        Läuft im UI-Thread (Dialog) oder im Thread der Automatisierung."""
        try:
            snap = self.virsh.snapshot_create(dev.vm["name"], vm.auto_title(action), auto=True,
                                              info=self._snapshot_info(dev), running_ok=True)
        except vm.VmError as e:
            raise vm.VmError(f"Snapshot vorher fehlgeschlagen – Auftrag nicht gestartet: {e}") from None
        self.store.add_history(dev, "vm", vm.history_text("erstellt", snap.title) + " (automatisch)")
        GLib.idle_add(self._snapshots_changed, dev.id)

    def vm_snapshot_create(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "snapshot")
        if why:
            confirm_error(parent, why)
            return
        low = vm.low_space_text(vm.free_disk())
        if low and not confirm(parent, "Wenig Platz auf dem Server", low, ok_label="Trotzdem erstellen"):
            return
        title = ask_text(parent, "Snapshot erstellen",
                         "Titel des Snapshots (z. B. „frisch installiert“ oder „vor Sysprep“).\n"
                         "Gesichert wird die Disk der ausgeschalteten VM, in Sekunden:", vm.snapshot_title())
        if title is None:
            return
        name, info = dev.vm["name"], self._snapshot_info(dev)

        def after(snap: vm.Snapshot) -> None:
            self.store.add_history(dev, "vm", vm.history_text("erstellt", snap.title))
            self.status(f"{dev.name}: {vm.history_text('erstellt', snap.title)}")
            self._snapshots_changed(dev.id)

        self._vm_task(lambda: self.virsh.snapshot_create(name, title, info=info), dev=dev, after=after,
                      failed=lambda: self._snapshots_changed(dev.id))

    def vm_snapshot_revert(self, dev: devices.Device, snap: vm.Snapshot) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "snapshot")
        if why:
            confirm_error(parent, why)
            return
        if not confirm(parent, f"Zurück zu ‚{snap.title}‘?",
                       f"Alle Änderungen seit {snap.title} ({snap.when}) gehen verloren. Die Disk der VM ist danach "
                       "wieder so wie beim Snapshot; die anderen Snapshots bleiben.", ok_label="Zurücksetzen"):
            return
        name = dev.vm["name"]

        def after(item: vm.Snapshot) -> None:
            info = item.info or {}
            for key in ("disks", "systems"):           # Vor-Inventar wie zum Zeitpunkt des Snapshots
                if key in info:
                    dev.inventory[key] = info[key]
            self.store.save(dev)
            extra = {"snapshot_blank": bool(info["blank"])} if "blank" in info else {}
            self.store.add_history(dev, "vm", vm.history_text("zurückgesetzt", item.title), **extra)
            self.status(f"{dev.name}: {vm.history_text('zurückgesetzt', item.title)}")
            self.update_device_rows()
            self._snapshots_changed(dev.id)

        self._vm_task(lambda: self.virsh.snapshot_revert(name, snap.id), dev=dev, after=after,
                      failed=lambda: self._snapshots_changed(dev.id))

    def vm_snapshot_delete(self, dev: devices.Device, snap: vm.Snapshot) -> None:
        parent = self._parent_for(dev)
        why = self.vm_why(dev, "snapshot")
        if why:
            confirm_error(parent, why)
            return
        if not confirm(parent, f"Snapshot ‚{snap.title}‘ löschen?",
                       "Zu diesem Stand lässt sich danach nicht mehr zurückkehren. Der aktuelle Stand und die anderen "
                       "Snapshots bleiben. Die Daten des Snapshots werden dafür in die folgende Datei übernommen – je "
                       "nach Grösse dauert das bis zu einigen Minuten; die VM bleibt so lange gesperrt.",
                       ok_label="Löschen"):
            return
        name = dev.vm["name"]
        self.vm_snap_busy.add(name)
        self._snapshots_changed(dev.id)

        def progress(fraction: float, text: str) -> None:
            GLib.idle_add(self._snapshot_progress, dev.id, fraction, text)

        def work():
            try:
                return self.virsh.snapshot_delete(name, snap.id, progress)
            finally:
                self.vm_snap_busy.discard(name)

        def after(item: vm.Snapshot) -> None:
            self.store.add_history(dev, "vm", vm.history_text("gelöscht", item.title))
            self.status(f"{dev.name}: {vm.history_text('gelöscht', item.title)}")
            self._snapshots_changed(dev.id)

        self.status(f"{dev.name}: Snapshot ‚{snap.title}‘ wird gelöscht …")
        self._vm_task(work, dev=dev, after=after, failed=lambda: self._snapshots_changed(dev.id))

    def _snapshot_progress(self, dev_id: str, fraction: float, text: str) -> bool:
        win = self.device_windows.get(dev_id)
        if win is not None and win.snapshot_tab is not None:
            win.snapshot_tab.progress(fraction, text)
        return False

    # ---------- Demo-Gerät ----------

    def demo_running(self) -> bool:
        return self.demo_proc is not None and self.demo_proc.poll() is None

    def set_demo(self, on: bool) -> None:
        """Demo-Gerät starten/beenden: simulierter Agent nur für dieses Tool (127.0.0.1)."""
        if on != self.demo_running():
            base = config.config_path().parent
            if on:
                (base / "demo-fehler").unlink(missing_ok=True)
                base.mkdir(parents=True, exist_ok=True)
                with open(base / "demo-geraet.log", "w") as log:
                    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parent.parent)}
                    self.demo_proc = subprocess.Popen(
                        [sys.executable, "-m", "okula_recovery.demo_agent", "--key-file", str(agentclient.key_path()),
                         "--fail-flag", str(base / "demo-fehler")], stdout=log, stderr=subprocess.STDOUT, env=env)
                self.status("Demo-Gerät gestartet – erscheint in wenigen Sekunden als „DEMO-PC“ in der Liste · "
                            "Demo-Daten liegen lokal, das NAS wird nicht benutzt")
                GLib.timeout_add(DEMO_CHECK_MS, self._demo_check)
            else:
                self.demo_proc.terminate()
                try:
                    self.demo_proc.wait(5)
                except subprocess.TimeoutExpired:
                    self.demo_proc.kill()
                self.status("Demo-Gerät beendet")
        if self.demo_item.get_active() != self.demo_running():
            self.demo_item.set_active(self.demo_running())
        if "Demo: nächster Auftrag mit Fehler" in getattr(self, "menu_items", {}):
            self.menu_items["Demo: nächster Auftrag mit Fehler"].set_sensitive(self.demo_running())
        self.refresh_images()   # Bereich „Demo (lokal …)“ ein- bzw. ausblenden (legt den Demo-Speicher an)

    def _demo_check(self) -> bool:
        if self.demo_proc is not None and self.demo_proc.poll() is not None:
            try:
                tail = (config.config_path().parent / "demo-geraet.log").read_text().strip().splitlines()[-1:]
            except OSError:
                tail = []
            self.set_demo(False)
            confirm_error(self, "Demo-Gerät konnte nicht starten" + (f":\n{tail[0]}" if tail else ""))
        return False

    def demo_fail_next(self) -> None:
        if self.demo_running():
            (config.config_path().parent / "demo-fehler").touch()
            self.status("Demo: der nächste Auftrag auf dem DEMO-PC bricht bei etwa 40 % mit einem Fehler ab")

    # ---------- Automatisierung, Ordner senden, Master-Images ----------

    def restorable_images(self, dev: devices.Device | None = None) -> list[nas.ImageInfo]:
        """Images, die sich zurückspielen lassen (Okula, Clonezilla) – Master zuerst, dann neueste.
        Demo-Gerät: nur die Demo-Images aus dem Demo-Speicher; alle anderen Geräte: nie Demo-Images."""
        if dev is not None and demostore.is_demo_device(dev):
            try:
                tree = archive.scan(demostore.ensure())
            except OSError:
                tree = None
        else:
            tree = self._image_tree
        images = [i for i in (tree.all_images() if tree else []) if i.kind in ("Disk-Image", "Clonezilla")]
        images = demostore.allowed_images(images, dev) if dev is not None else [i for i in images if not i.demo]
        return sorted(images, key=lambda i: (not i.master, -i.mtime.timestamp()))

    def save_automation(self, dev: devices.Device, s: automation.Settings) -> None:
        was = automation.settings(dev)
        dev.automation = s.to_dict()
        self.store.save(dev)
        if was.enabled != s.enabled:
            self.store.add_history(dev, "automatisierung", "Automatisierung " + ("eingeschaltet" if s.enabled
                                                                                 else "ausgeschaltet"))
            if not s.enabled:
                self.automation.cancel(dev.id)
        agent = self.online_agent(dev)
        if s.enabled and agent is not None and self.automation.consider(dev, agent):
            self.status(f"Automatisierung für {dev.name} startet in {automation.COUNTDOWN} s – im Tool oder am "
                        "Gerät mit Esc abbrechen")
        self._on_automation_change(dev.id)

    def _on_auto_toggled(self, _cell, path) -> None:
        row = self.device_store[path]
        dev = self.store.devices.get(row[self.D_ID]) if row[self.D_KIND] == "device" else None
        if dev is None:
            return
        s = automation.settings(dev)
        s.enabled = not s.enabled
        missing = self.automation.problems(dev, s)       # NAS-Teil aus dem Hintergrund (zwischengespeichert)
        if s.enabled and missing:
            win = self.open_device(dev)
            win.show_automation()
            confirm_error(win, "Automatisierung noch nicht eingerichtet:\n· " + "\n· ".join(missing))
            return
        if s.enabled:
            if not self.confirm_automation(dev, s, self):
                self.update_device_rows()   # Häkchen bleibt aus, nichts gespeichert
                return
            s.done_at = ""
        self.save_automation(dev, s)

    def confirm_automation(self, dev: devices.Device, s: automation.Settings, parent: Gtk.Window) -> bool:
        """Rückfrage beim Einschalten von Hand (Häkchen Auto und Schalter im Reiter). True = einschalten."""
        root = self.root_for(dev)
        chosen = next((i for i in self.restorable_images(dev)
                       if root and s.image and str(i.path) == str(Path(root) / s.image)), None)
        title, text, ok_label = automation.confirm_summary(dev, s, self.online_agent(dev) is not None,
                                                           chosen.name if chosen else "")
        return confirm(parent, title, text, ok_label=ok_label, red=True)

    def _on_automation_change(self, dev_id: str) -> bool:
        self.update_device_rows()
        win = self.device_windows.get(dev_id)
        if win is not None:
            win.refresh_automation()
        return False

    def _automation_tick(self) -> bool:
        for dev in self.automation.tick():
            self.status(f"Automatisierung für {dev.name} nach 3 Tagen wieder eingeschaltet")
            win = self.device_windows.get(dev.id)
            if win is not None:
                win.refresh_automation(reload=True)
        self.update_device_rows()
        return True

    def set_automation_paused(self, paused: bool) -> None:
        if self.cfg.automation_paused == paused:
            return
        cfg = config.load()
        cfg.automation_paused = self.cfg.automation_paused = paused
        config.save(cfg)
        self.status("Alle Automatisierungen pausiert" if paused else "Automatisierungen wieder aktiv")
        self._update_pause_button()
        self.update_device_rows()
        for win in self.device_windows.values():
            win.refresh_automation()

    def _update_pause_button(self) -> None:
        button = getattr(self, "pause_button", None)
        if button is None:
            return
        paused = self.cfg.automation_paused
        ctx = button.get_style_context()
        (ctx.add_class if paused else ctx.remove_class)("destructive-action")
        button.set_tooltip_text("Automatisierung pausiert – klicken zum Fortsetzen" if paused else
                                "Automatisierung pausieren (alle Geräte, z. B. bei Wartung am NAS)")
        if button.get_active() != paused:
            button.set_active(paused)

    def bandwidth_rate(self) -> float | None:
        """Geltende Grenze in Bit/s (None = unbegrenzt)."""
        mbit = bandwidth.active_mbit(self.cfg.bandwidth)
        return mbit * 1_000_000 if mbit else None

    def bandwidth_text(self) -> str:
        """Für die Serverlast: „begrenzt: 300 Mbit/s“ bzw. leer."""
        mbit = bandwidth.active_mbit(self.cfg.bandwidth)
        return f"begrenzt: {bandwidth.fmt_mbit(mbit)}" if mbit else ""

    def open_settings(self) -> None:
        dlg = SettingsDialog(self, self.cfg)
        if dlg.run() == Gtk.ResponseType.OK:
            limit, paused = dlg.values()
            cfg = config.load()
            cfg.automation_max = self.cfg.automation_max = limit
            cfg.bandwidth = self.cfg.bandwidth = dlg.bandwidth_settings()
            cfg.project_dir = self.cfg.project_dir = dlg.project_dir()
            config.save(cfg)
            self.set_automation_paused(paused)
            bw = bandwidth.describe(cfg.bandwidth).split(" – ")[0] or "Bandbreite unbegrenzt"
            self.status(f"Einstellungen gespeichert – höchstens {limit} Automatisierung"
                        f"{'en' if limit != 1 else ''} gleichzeitig · {bw}")
            self.loadbar.tick()
            changes = dlg.key_changes()
            if changes:
                def work():
                    return [warranty.save_key(*c) for c in changes]

                def done(results) -> None:
                    if isinstance(results, Exception):
                        confirm_error(self, f"Garantie-Schlüssel nicht gespeichert: {results}")
                        return
                    failed = [msg for ok, msg in results if not ok]
                    if failed:
                        confirm_error(self, "Garantie-Schlüssel nicht gespeichert: " + "; ".join(failed))
                    else:
                        self.status(" · ".join(msg for _ok, msg in results))
                run_async(work, done)
        dlg.destroy()

    def export_inventory(self, folder: str | None = None, marked: set[str] | None = None) -> None:
        if not self.store.devices:
            self.status("Noch keine Geräte erfasst")
            return
        InventoryExportDialog(self, folder, marked).run_export()

    def query_warranty(self, dev: devices.Device, button: Gtk.Button | None = None, auto: bool = False) -> None:
        """Garantie beim Hersteller abfragen (Knopfdruck oder einmal nach dem Erfassen) – im Hintergrund."""
        if button is not None:
            button.set_sensitive(False)
            button.set_label("Wird abgefragt …")
        inv = dict(dev.inventory)

        def work():
            try:
                return warranty.lookup(inv), ""
            except warranty.WarrantyError as e:
                return None, str(e)

        def done(res) -> None:
            new, error = (None, str(res)) if isinstance(res, Exception) else res
            dev.warranty = warranty.merge(dev.warranty, new, error)
            self.store.save(dev)
            if error:
                self.status(f"Garantie {dev.name}: {error}")
            else:
                text = warranty.status(dev.warranty)[1]
                self.store.add_history(dev, "garantie", f"Garantie bis {text} ({warranty.NAMES[new['source']]})")
                self.status(f"Garantie {dev.name}: bis {text}")
            win = self.device_windows.get(dev.id)
            if win is not None:
                win.refresh()
        run_async(work, done)

    def set_master_image(self, path: str, on: bool) -> None:
        """Master-Markierung setzen/entfernen. Herkunft lesen und Markierung schreiben im Hintergrund (NAS)."""
        def write() -> None:
            def done(result) -> None:
                if isinstance(result, Exception):
                    confirm_error(self, f"Nicht geändert: {result}")
                    return
                self.status(f"{Path(path).name}: " + ("als Master-Image markiert" if on
                                                       else "Master-Markierung entfernt"))
                self.refresh_images()
            run_async(lambda: nas.set_master(path, on), done)

        if not on:
            write()
            return

        def checked(src) -> None:
            if self.warn_guest_agent_master(self, self._source_device(src)):
                write()
        run_async(lambda: hintergrund.image_source(path), checked)

    def on_send_folders(self, dev: devices.Device, preset: str = "") -> None:
        """Ordner senden: Test Files direkt, Software und Content (oder ohne Vorgabe) über die Auswahl."""
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        root = self.root_for(dev)
        if agent is None:
            return
        if root is None:
            confirm_error(parent, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        disk = devices.windows_disk(dev)
        if disk is None:
            confirm_error(parent, f"Auf „{dev.name}“ wurde kein Windows erkannt (oder es ist mit BitLocker "
                                  "verschlüsselt) – Inventar neu einlesen.")
            return
        if preset == "testfiles":
            # Ordner „Verteilen“ im Hintergrund anlegen (NAS schreibgeschützt/weg → Meldung)
            def ensured(result) -> None:
                if isinstance(result, Exception):
                    confirm_error(parent, "Ordner „Verteilen“ auf dem NAS nicht nutzbar: "
                                          f"{getattr(result, 'strerror', None) or result}")
                    return
                self._send_folders(dev, agent, disk, root, distribute.items_for(False, True, []), parent)
            run_async(lambda: distribute.ensure(root), ensured)
            return
        dlg = SendFoldersDialog(parent, root, dev.name)    # liest und legt im Hintergrund an
        ok = dlg.run() == Gtk.ResponseType.OK
        items = dlg.items()
        dlg.destroy()
        if ok and items:
            self._send_folders(dev, agent, disk, root, items, parent)

    def _send_folders(self, dev: devices.Device, agent, disk: str, root: str, items: list[str],
                      parent: Gtk.Window) -> None:
        what = f"Ordner senden ({distribute.describe(items)})"

        def after(job, path, error) -> None:
            GLib.idle_add(self._after_job, dev.id, job, what, path, error, False)

        try:
            self.jobs.start(dev.id, "deliver", disk, what,
                            jobs.deliver_work(agent.ip, self.key, agent.control_port, disk, root, items, after))
        except agentclient.AgentError as e:
            confirm_error(parent, str(e))
            return
        self.open_device(dev).show_jobs()

    def on_tweak_windows(self, dev: devices.Device) -> None:
        """Windows anpassen: Dialog, Skript im Tool erzeugen, Agent legt es als Startskript ab."""
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        disk = devices.windows_disk(dev)
        if disk is None:
            confirm_error(parent, f"Auf „{dev.name}“ wurde kein Windows erkannt (oder es ist mit BitLocker "
                                  "verschlüsselt) – nichts gesendet. Inventar neu einlesen.")
            return
        dlg = WindowsTweakDialog(parent, dev.name)
        ok = dlg.run() == Gtk.ResponseType.OK
        selected, template = dlg.selected(), dlg.template
        user, password = dlg.credentials()
        letters = dlg.letters()
        dlg.destroy()
        if not ok:
            return
        try:
            script = wintweaks.build_script(selected, user, password, dev.name, template, letters=letters)
        except wintweaks.TweakError as e:
            confirm_error(parent, str(e))
            return
        what = f"Windows anpassen ({wintweaks.summary(selected, template, user)})"

        def after(job, path, error) -> None:
            GLib.idle_add(self._after_job, dev.id, job, what, path, error, False)

        try:
            self.jobs.start(dev.id, "tweak", disk, what,
                            jobs.tweak_work(agent.ip, self.key, agent.control_port, disk, script,
                                            wintweaks.describe_lines(selected, user, letters), after,
                                            wintweaks.offline_request(selected)))
        except agentclient.AgentError as e:
            confirm_error(parent, str(e))
            return
        self.open_device(dev).show_jobs()

    def on_install_software(self, dev: devices.Device) -> None:
        """Software installieren an einem Gerät mit Windows: gleiche Bereitschaft wie Windows anpassen,
        Auswahl aus der Software-Bibliothek, der Agent legt Installer und Startskript ab (wie Danach anpassen)."""
        from okula_recovery.software_ui import SoftwareInstallDialog
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        disk = devices.windows_disk(dev)
        if disk is None:
            confirm_error(parent, f"Auf „{dev.name}“ wurde kein Windows erkannt (oder es ist mit BitLocker "
                                  "verschlüsselt) – nichts gesendet. Inventar neu einlesen.")
            return
        root = self.root_for(dev)             # Demo-Gerät: Bibliothek im Demo-Speicher
        if root is None:
            confirm_error(parent, "Die Software-Bibliothek liegt auf dem NAS – zuerst über Datei →NAS-Verbindung … "
                                  "verbinden.")
            return
        dlg = SoftwareInstallDialog(parent, dev.name, root)
        ok = dlg.run() == Gtk.ResponseType.OK
        names, summary = dlg.selected(), dlg.summary()
        dlg.destroy()
        if not ok or not names:
            return
        what = f"Software installieren ({summary})"

        def after(job, chosen, error) -> None:
            GLib.idle_add(self._after_job, dev.id, job, f"Software installieren ({chosen})" if chosen else what,
                          None, error, False)

        try:
            self.jobs.start(dev.id, "software", disk, what,
                            jobs.software_work(agent.ip, self.key, agent.control_port, disk, root, names, dev.name,
                                               after))
        except agentclient.AgentError as e:
            confirm_error(parent, str(e))
            return
        self.open_device(dev).show_jobs()

    def _on_device_drag_received(self, view, context, x, y, selection, _info, time_) -> None:
        view.stop_emission_by_name("drag-data-received")
        Gtk.drag_finish(context, True, False, time_)
        data = selection.get_data()
        if not data:
            return
        model = self.device_store
        try:
            src = model.get_iter_from_string(data.decode())
        except (ValueError, TypeError):
            return
        hit = view.get_dest_row_at_pos(x, y)
        if hit is None:
            dest_kind, dest_rel = "folder", ""  # leere Fläche: oberste Ebene
        else:
            row = model[hit[0]]
            dest_kind, dest_rel = row[self.D_KIND], row[self.D_REL]
            if dest_kind == "device" and not dest_rel:
                dest_kind = "unsorted"
        self.drop_device(model[src][self.D_KIND], model[src][self.D_ID], model[src][self.D_REL], dest_kind, dest_rel)

    def drop_device(self, kind: str, dev_id: str, rel: str, dest_kind: str, dest_rel: str) -> None:
        """Ziel einer Maus-Verschiebung im Gerätebaum (auch für Tests ohne echte Maus)."""
        if kind == "device":
            dev = self.store.devices.get(dev_id)
            target = "" if dest_kind == "unsorted" else dest_rel
            if dev is None or dev.folder == target:
                return
            self._dev_expand_after = target
            self._device_op(lambda: self.store.move_device(dev, target),
                            f"Verschoben nach „{target or 'Neu / nicht einsortiert'}“")
        elif kind == "vmfolder":
            self.status(f"Der Ordner „{devices.VM_FOLDER}“ bleibt fest an seinem Platz")
        elif kind == "folder":
            parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
            if dest_kind == "unsorted":
                self.status("Ordner können nicht nach „Neu / nicht einsortiert“ verschoben werden")
            elif dest_rel not in (parent, rel):
                self._dev_expand_after = dest_rel
                self._device_op(lambda: self.store.move_folder(rel, dest_rel),
                                f"Ordner „{rel.rsplit('/', 1)[-1]}“ verschoben")

    # ---------- USB-Agent: Erkennen und Erfassen ----------

    def _start_listener(self) -> None:
        self.listener = discovery.Listener(lambda info: GLib.idle_add(self._on_agent, info))
        try:
            self.listener.start()
        except OSError as e:
            self.status(f"USB-Agent-Erkennung nicht aktiv (UDP {discovery.PORT}): {e}")
            return
        GLib.timeout_add_seconds(EXPIRE_AGENTS_EVERY, self._expire_agents)

    def _device_for_agent(self, info: discovery.AgentInfo) -> devices.Device | None:
        dev_id = self.device_of_agent.get(info.agent_id, "")
        if dev_id and info.agent_id not in self.inv_seen and self.store.agent_ambiguous(info.agent_id):
            dev_id = ""   # Kennung ab Werk an mehreren Geräten – erst nach dem Inventar (MAC/Disk) zuordnen
        dev = self.store.devices.get(dev_id)
        if dev is None:
            # Ohne Inventar nur über die Agent-ID (Board-UUID) – eine MAC kann von einem geteilten
            # USB-Netzwerkadapter stammen. Alte Sticks liefern kein Inventar: dort auch über die MAC.
            dev = self.store.match(agent_id=info.agent_id, mac="" if info.control_port else info.mac,
                                   online=self.online)
            if dev is not None:
                self.device_of_agent[info.agent_id] = dev.id
        return dev

    def _agent_key(self, info: discovery.AgentInfo) -> str:
        """Agent-ID im Tool. Melden sich zwei Geräte mit derselben ID (gleiche Board-UUID ab Werk), aber
        verschiedener MAC, bekommt das zweite „ID@MAC“ – ein Gerät sendet immer dieselbe MAC."""
        aid, mac = info.agent_id, (info.mac or "").lower()
        alias = f"{aid}@{mac}"
        if alias in self.agents or alias in self.device_of_agent or \
                any(alias in d.agent_ids for d in self.store.devices.values()):
            return alias
        known = self.agents.get(aid)
        if known is not None and mac and (known.mac or "").lower() not in ("", mac):
            return alias
        return aid

    def _on_agent(self, info: discovery.AgentInfo) -> bool:
        info.agent_id = aid = self._agent_key(info)
        if not discovery.room_for(self.agents, aid):      # Obergrenze verbundener Agents
            return False
        self.agents[aid] = info
        dev = self._device_for_agent(info)
        if dev is not None and self.online.get(dev.id) != aid:
            self._set_online(dev, aid)
        if info.control_port and aid not in self.inv_pending and self.inv_seen.get(aid) != info.inventory_version \
                and time.monotonic() >= self.inv_retry.get(aid, 0.0):
            self.fetch_inventory(info)
        elif not info.control_port and dev is None and aid not in self.unknown_noted:
            # ohne Steuerdienst (alter Stick, Stick ohne Schlüssel) kein neues Gerät aus dem
            # Beacon – erfasst wird nur nach erfolgreichem Inventar-Abruf mit dem Schlüssel
            self.unknown_noted.add(aid)
            self.status(f"Agent an {info.ip} ohne Steuerdienst (Stick zu alt oder ohne Schlüssel) – nicht erfasst. "
                        "Agent-Stick neu erstellen")
        self.update_device_rows()
        return False

    def fetch_inventory(self, info: discovery.AgentInfo, refresh: bool = False) -> None:
        aid, version, key = info.agent_id, info.inventory_version, self.key
        self.inv_pending.add(aid)
        self.update_device_rows()

        def done(result) -> None:
            self.inv_pending.discard(aid)
            current = self.agents.get(aid, info)
            if isinstance(result, Exception):
                if self._device_for_agent(current) is not None:
                    self.inv_seen[aid] = version
                    self.status(f"Inventar von {current.ip} nicht lesbar: {result}")
                    self.update_device_rows()
                    return
                # kein Gerät aus dem Beacon anlegen – nur nach erfolgreichem Abruf mit dem
                # Schlüssel. Später noch einmal versuchen (Agent startet evtl. noch).
                self.inv_retry[aid] = time.monotonic() + INV_RETRY
                self.status(f"Agent an {current.ip} nicht erfasst – Inventar nicht lesbar: {result}")
                self.update_device_rows()
                return
            self.inv_seen[aid] = version
            self.inv_retry.pop(aid, None)
            inv = result
            dev, new = self.store.register(aid, current.ip, current.mac, inv, current.hardware or current.ip,
                                           online=self.online)
            self._after_split()
            for dev_id, a in list(self.online.items()):
                if a == aid and dev_id != dev.id:  # vorläufige Zuordnung war falsch
                    del self.online[dev_id]
                    self.automation.cancel(dev_id)    # nie die Automatisierung des falschen Geräts
                    self.automation.offline(dev_id)
            self.device_of_agent[aid] = dev.id
            if aid in self.agents and self.online.get(dev.id) != aid:
                self._set_online(dev, aid)
            if new:
                self._dev_expand_after = ""
                twin = self.store.lookalikes.pop(dev.id, "")
                self.status(f"Neues Gerät erfasst: {dev.name} ({current.ip}) – unter „Neu / nicht einsortiert“"
                            + (f" (gleiche Kennung ab Werk wie „{twin}“, eigener Eintrag)" if twin else ""))
                if warranty.supported(dev.inventory) and not dev.warranty:
                    self.query_warranty(dev, auto=True)   # einmal nach dem Erfassen, danach nur auf Knopfdruck
            elif refresh:
                self.status(f"Inventar von {dev.name} neu eingelesen")
            self.refresh_devices()
            win = self.device_windows.get(dev.id)
            if win:
                win.refresh()

        run_async(lambda: agentclient.get_inventory(info.ip, key, info.control_port, refresh), done)

    def _after_split(self) -> None:
        """Wurde ein zweites Gerät von einem Eintrag abgetrennt, dessen Inventar neu holen."""
        while self.store.splits:
            dev_id = self.store.splits.pop()
            aid = self.online.get(dev_id)
            if aid:
                self.inv_seen.pop(aid, None)     # nächster Beacon holt das Inventar des ersten Geräts neu
            dev = self.store.devices.get(dev_id)
            if dev is not None:
                self.status(f"Baugleiche Geräte erkannt: „{dev.name}“ ist jetzt getrennt von einem zweiten Gerät "
                            "(gleiche Kennung ab Werk)")

    def _set_online(self, dev: devices.Device, aid: str) -> None:
        self.online[dev.id] = aid
        info = self.agents[aid]
        self.store.touch(dev, info.ip, True)
        if dev.boot_request:   # „Agent beim nächsten Start“ ist erfüllt
            dev.boot_request = False
            self.store.save(dev)
            self.sync_netboot()
        self.vm_boot_order(dev, False)   # VM: nächster Neustart von der Disk (nicht wieder der Agent)
        if dev.netfirst and info.control_port and not dev.is_vm:   # VM: Reihenfolge fest in libvirt
            GLib.timeout_add_seconds(BOOTORDER_CHECK_DELAY, lambda: (self.check_bootorder(dev, quiet=True), False)[1])
        if self.automation.consider(dev, info):
            self.status(f"Automatisierung für {dev.name} startet in {automation.COUNTDOWN} s – im Tool oder am "
                        "Gerät mit Esc abbrechen")
        note = " – Link-Local, im Netz gibt es kein DHCP" if info.ip.startswith("169.254.") else ""
        self.status(f"Gerät verbunden: {dev.name} ({info.ip}){note}")
        win = self.device_windows.get(dev.id)
        if win:
            win.refresh()

    def _expire_agents(self) -> bool:
        """Agents ohne Beacon gelten nach AGENT_TIMEOUT als getrennt – das Gerät bleibt in der Liste."""
        limit = time.monotonic() - AGENT_TIMEOUT
        for aid, info in list(self.agents.items()):
            if info.last_seen >= limit:
                continue
            del self.agents[aid]
            self.inv_seen.pop(aid, None)  # beim nächsten Start Inventar neu holen
            self.inv_retry.pop(aid, None)
            self.unknown_noted.discard(aid)
            for dev_id, a in list(self.online.items()):
                if a != aid:
                    continue
                del self.online[dev_id]
                self.automation.offline(dev_id)
                dev = self.store.devices.get(dev_id)
                if dev is not None:
                    self.store.touch(dev, "", False)
                    self.status(f"{dev.name} getrennt – seit {AGENT_TIMEOUT} s keine Meldung")
                    win = self.device_windows.get(dev_id)
                    if win:
                        win.refresh()
        # eingeschaltete Automatisierung bei schon verbundenen Geräten (Häkchen gesetzt, nach 3 Tagen wieder an)
        for dev_id, aid in list(self.online.items()):
            dev, info = self.store.devices.get(dev_id), self.agents.get(aid)
            if dev is not None and info is not None and self.automation.consider(dev, info):
                self.status(f"Automatisierung für {dev.name} startet in {automation.COUNTDOWN} s")
        self.update_device_rows()
        return True

    # ---------- Geräte: Aktionen (auch aus dem Gerätefenster) ----------

    def on_open_device(self) -> None:
        dev = self._selected_device()
        if dev is not None:
            self.open_device(dev)

    def open_device(self, dev: devices.Device) -> DeviceWindow:
        win = self.device_windows.get(dev.id)
        if win is None:
            win = DeviceWindow(self, dev)
            self.device_windows[dev.id] = win
        win.present()
        return win

    def _ready_agent(self, dev: devices.Device, parent: Gtk.Window) -> discovery.AgentInfo | None:
        agent = self.online_agent(dev)
        if agent is None:
            confirm_error(parent, f"„{dev.name}“ ist nicht verbunden – Gerät mit dem Agent-Stick starten.")
        elif not agent.control_port:
            confirm_error(parent, "Der Agent-Stick dieses Geräts ist veraltet – Stick mit dem aktuellen Tool "
                                  "neu erstellen.")
        else:
            return agent
        return None

    def _parent_for(self, dev: devices.Device) -> Gtk.Window:
        return self.device_windows.get(dev.id) or self

    def start_image(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        root = self.root_for(dev)
        if root is None:
            confirm_error(parent, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        if not self.warn_guest_agent_master(parent, dev):       # Image aus einer VM mit Gastagent
            return
        ImageDialog(parent, agent, root, name=dev.name,
                    start_job=lambda disk, name, shutdown: self._start_image_job(dev, agent, root, disk, name,
                                                                                  shutdown))

    def _start_image_job(self, dev, agent, root, disk: dict, name: str, shutdown: bool) -> None:
        source = {"hostname": agent.hostname, "mac": agent.mac, "vendor": agent.vendor, "product": agent.product,
                  "agent_id": agent.agent_id, "device_id": dev.id, "device_name": dev.name}

        def after(job, path, error) -> None:
            GLib.idle_add(self._after_job, dev.id, job, f"Disk-Image {disk['name']}", path, error, shutdown)

        work = jobs.image_work(agent.ip, self.key, agent.control_port, disk, root, name, source, after)
        self.jobs.start(dev.id, "image", disk["path"], f"Disk-Image {disk['name']} → {name}", work)
        self.open_device(dev).show_jobs()

    def start_restore(self, dev: devices.Device, preselect: str | None = None) -> None:
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        root = self.root_for(dev)
        if root is None:
            confirm_error(parent, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        if preselect is None:
            model, it = self.image_view.get_selection().get_selected()
            if it is not None and model[it][self.C_KIND] == "image":
                preselect = model[it][self.C_PATH]
        vm_info = None
        if dev.is_vm:
            name = dev.vm["name"]
            vm_info = lambda: {"snapshots": self.virsh.snapshot_count(name),   # noqa: E731
                               "pool_free": self.virsh.pool_free()}
        RestoreDialog(parent, agent, root, start_job=self.restore_starter(dev, agent, root), preselect=preselect,
                      device_name=dev.name, device=dev, vm_info=vm_info)

    def restore_starter(self, dev: devices.Device, agent, root: str, remote: bool = False):
        """Start-Funktion des Dialogs „Image zurückspielen“ – auch für die Fernsteuerung (remote: Fehler ohne
        Dialog). Gibt den Auftrag zurück; None, wenn er erst nach dem Vergrössern der VM-Disk beginnt."""
        def start(image, source_disk, target, verify, shutdown, label, custom=None, adapt=None,
                  snapshot=False, grow_gb=None) -> jobs.Job | None:
            customize = None
            if custom is not None:
                from okula_recovery import linuxsetup, winunattend
                copy_profile = bool(custom.get("copy_profile"))
                customize = {"unattend": winunattend.master_unattend(dev.name, dev.windows_key[0], custom["swiss"],
                                                                     custom["account"], copy_profile),
                             "hostname": linuxsetup.hostname(dev.name), "copy_profile": copy_profile}
            soft = {"nas_root": root, "names": list(custom["software"]), "device": dev.name} \
                if custom is not None and custom.get("software") else None
            tw = {**custom["tweak"], "device": dev.name} \
                if custom is not None and custom.get("tweak") else None
            if grow_gb and dev.is_vm:           # Snapshot erst nach dem Vergrössern (im Auftrag)
                self._grow_restore(dev, image, source_disk, target, verify, shutdown, label, customize, grow_gb,
                                   snapshot, soft, tw, remote)
                return None
            if snapshot and dev.is_vm:           # Häkchen „Vorher Snapshot“; Fehler → Dialog meldet, kein Auftrag
                self.vm_auto_snapshot(dev, "Zurückspielen")

            def after(job, path, error) -> None:
                GLib.idle_add(self._after_job, dev.id, job, f"Zurückspielen {label} → {target}", path, error,
                              shutdown)
                if error is None and soft:
                    GLib.idle_add(self._software_history, dev.id, soft)
                if error is None and tw:
                    GLib.idle_add(self._tweak_history, dev.id, tw, "wird beim ersten Windows-Start umgesetzt")

            work = jobs.restore_work(agent.ip, self.key, agent.control_port, image, target, source_disk, verify,
                                     after, customize,
                                     {"target_size": adapt, "nas_root": root} if adapt else None, soft, tw)
            job = self.jobs.start(dev.id, "restore", target, f"Zurückspielen {label} → {target}", work,
                                  source=image, remote=remote)
            self.open_device(dev).show_jobs()
            return job
        return start

    def remote_note(self, dev: devices.Device, text: str) -> None:
        """Ferngesteuerter Auftrag: Meldung als Zeile im Tool-Protokoll statt als Dialog."""
        server = getattr(self, "control", None)
        if server is not None:
            server.log.write(f"{dev.name}: {text}{control.TAG}")

    def _grow_restore(self, dev: devices.Device, image: str, source_disk: str | None, target: str, verify: bool,
                      shutdown: bool, label: str, customize: dict | None, grow_gb: int, snapshot: bool,
                      soft: dict | None = None, tw: dict | None = None, remote: bool = False) -> None:
        """Ein Auftrag „VM-Disk vergrössern und zurückspielen“ – VM herunterfahren → Disk vergrössern →
        Einschalten und Agent starten → ggf. Snapshot → Zurückspielen (Ablauf in jobs.grow_restore_work)."""
        name, key = dev.vm["name"], self.key
        what = f"VM-Disk vergrössern und zurückspielen {label} → {target}"
        if not dev.netboot:
            self.store.update(dev, netboot=True)
            self.store.add_history(dev, "notiz", "Netzwerkstart erlaubt")
        dev.boot_request = True
        self.store.save(dev)
        self.store.add_history(dev, "notiz", "Agent beim nächsten Start angefordert")
        self.netboot_changed()

        def restore(agent):
            def after(job_, path, error) -> None:
                GLib.idle_add(self._after_job, dev.id, job_, f"Zurückspielen {label} → {target}", path, error,
                              shutdown)
                if error is None and soft:
                    GLib.idle_add(self._software_history, dev.id, soft)
                if error is None and tw:
                    GLib.idle_add(self._tweak_history, dev.id, tw, "wird beim ersten Windows-Start umgesetzt")
            return jobs.restore_work(agent.ip, key, agent.control_port, image, target, source_disk, verify, after,
                                     customize, None, soft, tw)

        def grown(old: int, new: int) -> None:
            GLib.idle_add(self._vm_disk_grown, dev, old, new)

        def failed(message: str, cancelled: bool) -> None:
            GLib.idle_add(self._grow_failed, dev, what, message, cancelled)
            if remote and not cancelled:
                GLib.idle_add(self.remote_note, dev, f"{what} fehlgeschlagen: {message}")

        work = jobs.grow_restore_work(
            self.virsh, name, grow_gb, target, find_agent=lambda: self.online_agent(dev),
            get_disks=lambda a: agentclient.get_info(a.ip, key, a.control_port).get("disks") or [],
            restore=restore, snapshot=(lambda: self.vm_auto_snapshot(dev, "Zurückspielen")) if snapshot else None,
            grown=grown, failed=failed, agent_timeout=TWIN_AGENT_TIMEOUT)

        def begin() -> None:
            try:
                self.jobs.start(dev.id, "restore", target, what, work, source=image, remote=remote)
            except agentclient.AgentError as e:
                if remote:
                    self.store.add_history(dev, "restore", f"{what} nicht gestartet: {e}", ok=False)
                    self.remote_note(dev, f"{what} nicht gestartet: {e}")
                else:
                    confirm_error(self._parent_for(dev), str(e))
                return
            self.open_device(dev).show_jobs()

        self.sync_netboot(after=begin)      # erst einschalten, wenn „einmal Agent“ beim Netzwerkstart gilt

    def _vm_disk_grown(self, dev: devices.Device, old: int, new: int) -> bool:
        self.store.add_history(dev, "vm", vm.grow_history(old, new))
        self.status(f"{dev.name}: {vm.grow_history(old, new)}")
        self.vm_poll()
        win = self.device_windows.get(dev.id)
        if win:
            win.refresh()
        return False

    def _grow_failed(self, dev: devices.Device, what: str, message: str, cancelled: bool) -> bool:
        self.vm_poll()
        self.store.add_history(dev, "restore", f"{what} " + ("abgebrochen" if cancelled
                                                              else f"fehlgeschlagen: {message} – nichts zurückgespielt"),
                               ok=False)
        if not cancelled:
            self.status(f"{dev.name}: nichts zurückgespielt – {message}")
        win = self.device_windows.get(dev.id)
        if win:
            win.refresh()
        return False

    def start_install(self, dev: devices.Device, preselect: str | None = None) -> None:
        """Betriebssystem direkt aufs Gerät installieren (Medium aus „Betriebssysteme“ auf dem NAS)."""
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        if self._nas_root() is None:
            confirm_error(parent, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return
        isos = list(self._isos.values())  # alle – nicht installierbare mit Grund („nur Boot-Stick“)
        if not isos:
            confirm_error(parent, "Keine ISO unter „Betriebssysteme“ – zuerst rechts „ISO hinzufügen …“.")
            return
        if preselect is None:
            iso = self._selected_iso()
            preselect = str(iso.path) if iso else None

        soft_root = self.root_for(dev)        # Demo-Gerät: Beispiel-Installer im Demo-Speicher
        InstallDialog(parent, agent, isos, dev, self.install_starter(dev, agent, parent, soft_root), preselect,
                      nas_root=soft_root)

    def install_starter(self, dev: devices.Device, agent, parent, soft_root: str | None, remote: bool = False):
        """Start-Funktion des Dialogs „OS installieren“ – auch für die Fernsteuerung (remote: Fehler ohne Dialog)."""
        def start(iso: oslib.IsoInfo, disk: dict, index: int | None, opts, snapshot: bool = False,
                  software: list[str] | None = None, tweak: dict | None = None) -> jobs.Job:
            if getattr(opts, "audit_mode", False) and not self.warn_guest_agent_master(parent, dev):
                raise ValueError("abgebrochen (VM mit Gastagent)")       # Dialog bleibt offen, Text im Status
            if snapshot and dev.is_vm:           # Häkchen „Vorher Snapshot“; Fehler → Dialog meldet, kein Auftrag
                self.vm_auto_snapshot(dev, "OS-Installation")
            if iso.family == "windows":
                edition = next((e["name"] for e in iso.meta["windows"]["editions"] if e["index"] == index), "")
                audit = " für Master-Image (Audit-Modus)" if getattr(opts, "audit_mode", False) else ""
                what = f"Windows-Installation {edition}{audit} → {disk['path']}"
                kind = "install"
            else:
                what = f"Linux-Installation {iso.title} → {disk['path']}"
                kind = "linux"

            soft = {"nas_root": soft_root, "names": list(software), "device": dev.name} \
                if software and soft_root and kind == "install" else None
            tw = {**tweak, "device": dev.name} if tweak and kind == "install" else None

            def after(job, boot, error) -> None:
                if error is None and getattr(opts, "unsupported_hardware", False):
                    GLib.idle_add(self._mark_win11_unsupported, dev)
                GLib.idle_add(self._after_job, dev.id, job, what, boot, error, False)
                if error is None and soft:
                    GLib.idle_add(self._software_history, dev.id, soft)
                if error is None and tw:
                    GLib.idle_add(self._tweak_history, dev.id, tw, "wird bei der Einrichtung vor der ersten "
                                                                   "Anmeldung umgesetzt")

            if kind == "install":
                work = jobs.install_work(agent.ip, self.key, agent.control_port, str(iso.path), index, opts,
                                         disk["path"], after, soft, tw)
            else:
                work = jobs.linux_install_work(agent.ip, self.key, agent.control_port, str(iso.path), iso.meta,
                                               disk["path"], int(disk["size"]), opts, after)
            job = self.jobs.start(dev.id, kind, disk["path"], what, work, source=iso.path, remote=remote)
            self.open_device(dev).show_jobs()
            return job
        return start

    def _software_history(self, dev_id: str, soft: dict) -> bool:
        """Verlauf „Software: VLC, … (wird beim ersten Start installiert)“."""
        from okula_recovery import software
        dev = self.store.devices.get(dev_id)
        if dev is not None:
            try:
                chosen = software.resolve(software.scan(soft["nas_root"], write=False), soft["names"])[0]
            except OSError:
                chosen = []
            text = software.history_text(chosen) if chosen else \
                f"Software: {', '.join(soft['names'])} (wird beim ersten Start installiert)"
            self.store.add_history(dev, "software", text, ok=True)
            win = self.device_windows.get(dev_id)
            if win:
                win.refresh()
        return False

    def _tweak_history(self, dev_id: str, tweak: dict, when: str) -> bool:
        """Verlauf „Windows anpassen (Vorlage Clean: …) – wird … umgesetzt“."""
        dev = self.store.devices.get(dev_id)
        if dev is not None and wintweaks.clean_choice(tweak):
            self.store.add_history(dev, "tweak", wintweaks.choice_history(tweak, when), ok=True)
            win = self.device_windows.get(dev_id)
            if win:
                win.refresh()
        return False

    def _mark_win11_unsupported(self, dev: devices.Device) -> bool:
        """Windows 11 trotz „nicht tauglich“ installiert: am Gerät vermerken (Gerätefenster, Export, Verlauf)."""
        dev.win11_unsupported = date.today().isoformat()
        self.store.save(dev)
        self.store.add_history(dev, "install", "Windows 11 auf nicht unterstützter Hardware installiert (auf Wunsch) – "
                                               "Updates nicht garantiert")
        return False

    def start_hwtest(self, dev: devices.Device, level: str, disks: list[str]) -> None:
        """Hardware-Test: läuft als Auftrag, Ergebnis beim Gerät und im Verlauf."""
        from okula_recovery import hwreport
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        what = f"Hardware-Test ({hwreport.LEVEL.get(level, level)})"

        def after(job, report, error) -> None:
            GLib.idle_add(self._after_hwtest, dev.id, what, report, error)

        work = jobs.hwtest_work(agent.ip, self.key, agent.control_port, level, disks, after)
        try:
            self.jobs.start(dev.id, "hwtest", "hwtest", what, work)
        except agentclient.AgentError as e:
            confirm_error(parent, f"{e} – erst danach einen weiteren Hardware-Test starten.")
            return
        self.open_device(dev).show_jobs()

    def _after_hwtest(self, dev_id: str, what: str, report: dict | None, error: Exception | None) -> bool:
        from okula_recovery import hwreport
        dev = self.store.devices.get(dev_id)
        if dev is None:
            return False
        if report is not None:
            hwreport.store(dev, report)
            self.store.save(dev)
            status = hwreport.overall(report)
            self.store.add_history(dev, "hwtest", hwreport.headline(report), ok=status != hwreport.FAIL)
            self.status(f"{dev.name}: {hwreport.headline(report)} – {hwreport.verdict(report)}")
        else:
            self.store.add_history(dev, "hwtest", f"{what}: {error}", ok=False)
        win = self.device_windows.get(dev_id)
        if win:
            win.refresh()
        return False

    def start_backup(self, dev: devices.Device) -> None:
        parent = self._parent_for(dev)
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        root = self.root_for(dev)
        if root is None:
            confirm_error(parent, "NAS ist nicht verbunden – Datei →NAS-Verbindung …")
            return

        def start(disk: str, sources: list[dict], mode: str, storage: str, description: list[str],
                  note: str = "", bitlocker: dict | None = None) -> None:
            what = f"Backup ({description[0].split(':')[0]})"

            def after(job, path, error) -> None:
                GLib.idle_add(self._after_job, dev.id, job, what, path, error, False)

            work = jobs.backup_work(agent.ip, self.key, agent.control_port, disk, sources, root,
                                    {"id": dev.id, "name": dev.name}, mode, storage, description, after, note,
                                    bitlocker=bitlocker)
            self.jobs.start(dev.id, "backup", disk, what, work)
            self.open_device(dev).show_jobs()

        BackupDialog(parent, agent, dev, root, start)

    def start_file_restore(self, backup: backups.BackupInfo | None, dev: devices.Device | None = None) -> None:
        """Backup zurückspielen (ins System des Geräts) oder herunterladen."""
        demo_dev = dev is not None and demostore.is_demo_device(dev)
        if backup is None and dev is not None:
            # Demo-Gerät nur Demo-Backups, echte Geräte nie Demo-Backups
            pool = self._demo_backups if demo_dev else self._backups
            mine = [b for b in pool.values()
                    if b.manifest.get("device_id") == dev.id or b.device == dev.name]
            if not mine:
                confirm_error(self._parent_for(dev), f"Für „{dev.name}“ gibt es noch kein Backup.")
                return
            backup = max(mine, key=lambda b: b.created) if len(mine) == 1 else self._choose_backup(dev, mine)
            if backup is None:
                return
        is_demo_backup = str(backup.path) in self._demo_backups
        if dev is not None and is_demo_backup != demostore.is_demo_device(dev):
            confirm_error(self._parent_for(dev), "Demo-Backups gehören nur zum Demo-Gerät, echte Backups nie zum "
                                                 "Demo-Gerät.")
            return
        if dev is None:  # vom Backup aus: verbundenes Gerät wählen (oder nur herunterladen)
            online = [self.store.devices[d] for d in self.online if d in self.store.devices
                      and demostore.is_demo_device(self.store.devices[d]) == is_demo_backup]
            own = next((d for d in online if d.id == backup.manifest.get("device_id")), None)
            dev = own or (online[0] if len(online) == 1 else None)
            if dev is None and len(online) > 1:
                dev = self._choose_device(online)
        agent = self.online_agent(dev) if dev else None
        if agent is not None and not agent.control_port:
            agent = None
        parent = self._parent_for(dev) if dev else self

        def restore(disk: str, plan) -> None:
            what = f"Backup {fmt.date_time(backup.created)} zurückspielen"

            def after(job, _path, error) -> None:
                GLib.idle_add(self._after_job, dev.id, job, what, None, error, False)

            work = jobs.filerestore_work(agent.ip, self.key, agent.control_port, disk, str(backup.path), plan, after)
            self.jobs.start(dev.id, "filerestore", disk, what, work).source = str(backup.path)
            self.open_device(dev).show_jobs()

        def download(target: str, prefixes: list[str]) -> None:
            owner = dev.id if dev else (backup.manifest.get("device_id") or "")
            what = f"Backup {fmt.date_time(backup.created)} herunterladen"

            def after(job, path, error) -> None:
                GLib.idle_add(self._after_job, owner, job, what, None, error, False)
                if error is None:
                    GLib.idle_add(self.status, f"Backup heruntergeladen nach {path}")

            self.jobs.start(owner, "download", f"download:{target}", what,
                            jobs.download_work(str(backup.path), target, prefixes, after)).source = str(backup.path)
            if owner in self.store.devices:
                self.open_device(self.store.devices[owner]).show_jobs()
            else:
                self.status(f"Herunterladen nach {target} läuft …")

        RestoreFilesDialog(parent, backup, agent, dev.name if dev else "", restore, download)

    def _choose_device(self, online: list[devices.Device]) -> devices.Device | None:
        dlg = Gtk.Dialog(title="Zielgerät wählen", transient_for=self, modal=True)
        dlg.add_buttons("Nur herunterladen", Gtk.ResponseType.CANCEL, "Weiter", Gtk.ResponseType.OK)
        combo = Gtk.ComboBoxText(margin=12)
        for d in online:
            agent = self.online_agent(d)
            combo.append(d.id, f"{d.name}  ({agent.ip if agent else ''})")
        combo.set_active(0)
        dlg.get_content_area().add(combo)
        dlg.show_all()
        answer, chosen = dlg.run(), combo.get_active_id()
        dlg.destroy()
        return self.store.devices.get(chosen) if answer == Gtk.ResponseType.OK else None

    def _choose_backup(self, dev: devices.Device, items: list) -> backups.BackupInfo | None:
        dlg = Gtk.Dialog(title=f"Backup von {dev.name} wählen", transient_for=self._parent_for(dev), modal=True)
        dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Weiter", Gtk.ResponseType.OK)
        combo = Gtk.ComboBoxText(margin=12)
        for b in sorted(items, key=lambda b: b.created, reverse=True):
            combo.append(str(b.path), f"{fmt.date_time(b.created)} – {b.summary} ({fmt.size(b.size)})")
        combo.set_active(0)
        dlg.get_content_area().add(combo)
        dlg.show_all()
        answer, chosen = dlg.run(), combo.get_active_id()
        dlg.destroy()
        return self.all_backups().get(chosen) if answer == Gtk.ResponseType.OK else None

    def install_iso_on_device(self, iso: oslib.IsoInfo | None) -> None:
        """Rechtsklick auf eine ISO: auf welches verbundene Gerät?"""
        if iso is None:
            return
        online = [self.store.devices[d] for d in self.online if d in self.store.devices]
        if not online:
            confirm_error(self, "Kein Gerät verbunden – Zielgerät mit dem Agent-Stick starten.")
            return
        dev = online[0]
        if len(online) > 1:
            dlg = Gtk.Dialog(title="Zielgerät wählen", transient_for=self, modal=True)
            dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Weiter", Gtk.ResponseType.OK)
            combo = Gtk.ComboBoxText(margin=12)
            for d in online:
                agent = self.online_agent(d)
                combo.append(d.id, f"{d.name}  ({agent.ip if agent else ''})")
            combo.set_active(0)
            dlg.get_content_area().add(combo)
            dlg.show_all()
            answer = dlg.run()
            chosen = combo.get_active_id()
            dlg.destroy()
            if answer != Gtk.ResponseType.OK:
                return
            dev = self.store.devices[chosen]
        self.start_install(dev, str(iso.path))

    def _after_job(self, dev_id: str, job: jobs.Job, what: str, path: str | None, error: Exception | None,
                   shutdown: bool) -> bool:
        """Ergebnis eines Auftrags: Verlauf, Image-Liste, freier Speicher, evtl. herunterfahren."""
        dev = self.store.devices.get(dev_id)
        if dev is not None:
            if error is None and job.kind in ("install", "linux"):
                self.store.add_history(dev, job.kind, f"{what}: vorbereitet, Gerät startet neu und installiert "
                                                      "selbständig", ok=True)
            elif error is None and job.kind == "tweak":
                self.store.add_history(dev, job.kind, f"{what}: Startskript abgelegt, wird beim nächsten "
                                                      "Windows-Start umgesetzt", ok=True)
            elif error is None and job.kind == "software":
                self.store.add_history(dev, job.kind, jobs.software_history(what), ok=True)
            elif error is None:
                where = ""
                if job.kind in ("image", "backup") and path and Path(path).is_relative_to(demostore.base()):
                    where = f" → Demo-Speicher: {os.path.relpath(path, demostore.base())}"
                elif job.kind in ("image", "backup") and path and self._nas_root():
                    where = f" → NAS: /{os.path.relpath(path, self._nas_root())}"
                self.store.add_history(dev, job.kind, f"{what} erfolgreich{where}", ok=True)
            else:
                # nur der Abbruch selbst zählt als abgebrochen – ein Fehler davor (Verbindung
                # weg, danach noch Abbrechen gedrückt) behält seine Ursache im Verlauf
                cancelled = job.cancel.is_set() and jobs.is_cancel_error(error)
                state = "abgebrochen" if cancelled else f"fehlgeschlagen: {error}"
                self.store.add_history(dev, job.kind, f"{what} {state}", ok=False)
                if job.remote:
                    self.remote_note(dev, f"Auftrag {job.id}: {what} {state}")
        self.refresh_images()
        self.refresh_nas_status()  # freier Speicher hat sich geändert
        win = self.device_windows.get(dev_id)
        if win:
            win.load_images()
        if error is None and shutdown and dev is not None:
            self._power_after(dev, job)
        elif error is None and dev is not None and job.kind in neustart.AFTER_SEND_KINDS and not job.remote:
            self.ask_reboot_after_send(dev, job)     # direkt fragen statt Umweg über ein Menü
        return False

    def _power_after(self, dev: devices.Device, job: jobs.Job) -> None:
        """Nach dem Auftrag herunterfahren – aber nicht, solange noch ein anderer Auftrag läuft."""
        others = [j for j in self.jobs.running() if j.device_id == dev.id and j is not job]
        agent = self.online_agent(dev)
        if others or agent is None:
            self.jobs.log(job, "Nicht heruntergefahren – " + ("weitere Aufträge laufen" if others
                                                               else "Gerät nicht mehr verbunden"))
            return
        key = self.key

        def work():
            for _ in range(10):  # der Agent gibt die Disk erst kurz nach dem letzten Block frei
                try:
                    agentclient.power(agent.ip, key, "poweroff", agent.control_port)
                    return "Gerät wird heruntergefahren"
                except agentclient.AgentError as e:
                    if "beschäftigt" not in str(e):
                        raise
                    time.sleep(2)
            raise agentclient.AgentError("Agent ist noch beschäftigt")

        def done(result) -> None:
            ok = not isinstance(result, Exception)
            self.jobs.log(job, result if ok else f"Herunterfahren fehlgeschlagen: {result}")
            self.store.add_history(dev, "power", "Nach dem Auftrag heruntergefahren" if ok
                                   else f"Herunterfahren fehlgeschlagen: {result}", ok=ok)
            win = self.device_windows.get(dev.id)
            if win:
                win.refresh()

        run_async(work, done)

    def refresh_inventory(self, dev: devices.Device) -> None:
        agent = self._ready_agent(dev, self._parent_for(dev))
        if agent is None:
            return
        if self.jobs.summary(dev.id) or agent.busy:
            confirm_error(self._parent_for(dev), "Während ein Auftrag läuft, kann das Inventar nicht neu "
                                                 "eingelesen werden (Partitionen werden dafür eingehängt).")
            return
        if agent.agent_id not in self.inv_pending:
            self.fetch_inventory(agent, refresh=True)

    # ---------- Neustart in Windows / Neustart in den Agent ----------

    def reboot_why(self, dev: devices.Device | None, target: str) -> str:
        """Warum „Neustart in Windows“ bzw. „Neustart in den Agent“ gerade nicht geht ("" = möglich)."""
        if dev is None:
            return neustart.why_not(target, selected=False)
        agent = self.online_agent(dev)
        online = agent is not None and agent.control_port > 0
        vm_stop = self.vm_why(dev, "stop") if dev.is_vm else ""
        netboot_why = ""
        if dev.is_vm and target == neustart.AGENT:
            ready, reason = self.netboot_ready()
            if not ready:
                netboot_why = reason.split(" – ")[0] if reason else "Netzwerkstart ist nicht eingerichtet"
        return neustart.why_not(target, is_vm=dev.is_vm, online=online, vm_stop_why=vm_stop, netboot_why=netboot_why)

    def reboot_to(self, dev: devices.Device, target: str, ask: bool = True) -> None:
        """Neustart mit eindeutigem Ziel: Windows (Disk) oder Agent (Netzwerk/Stick). ask=False: schon bestätigt
        (Abfrage nach dem Senden)."""
        parent = self._parent_for(dev)
        why = self.reboot_why(dev, target)
        if why:
            confirm_error(parent, why)
            return
        agent = self.online_agent(dev)
        if agent is not None and (self.jobs.summary(dev.id) or (agent.busy and ask)):   # Beacon kann nachhinken
            confirm_error(parent, f"Auf „{dev.name}“ läuft ein Auftrag – erst danach neu starten.")
            return
        if ask:
            title, body, ok_label = neustart.confirm_text(
                target, dev.name, (dev.hardware or (agent.hardware if agent else "")) +
                (f" ({agent.ip})" if agent else ""), dev.is_vm, dev.netboot and dev.netfirst)
            if not confirm(parent, title, body, ok_label=ok_label):
                return
        # Netzwerkstart: „Agent beim nächsten Start“ passend setzen bzw. abbestellen (gilt auch für VMs)
        want_agent = target == neustart.AGENT
        if dev.is_vm and want_agent and not dev.netboot:
            self.store.update(dev, netboot=True)
            self.store.add_history(dev, "notiz", "Netzwerkstart erlaubt")
        if dev.boot_request != want_agent and (dev.netboot or not want_agent):
            dev.boot_request = want_agent
            self.store.save(dev)
            self.store.add_history(dev, "notiz", "Agent beim nächsten Start " + ("angefordert" if want_agent
                                                                                else "abbestellt"))
            self.netboot_changed()
        self.sync_netboot(after=lambda: self._reboot_go(dev, target))

    def _reboot_go(self, dev: devices.Device, target: str) -> None:
        parent = self._parent_for(dev)
        agent = self.online_agent(dev)
        key = self.key
        if dev.is_vm:
            name, network_first = dev.vm["name"], neustart.vm_network_first(target)

            def work():
                self.virsh.set_boot_runtime(name, network_first)       # eindeutig je Knopf, nicht vom Zustand
                if agent is not None and agent.control_port:
                    agentclient.power(agent.ip, key, "reboot", agent.control_port)
                else:
                    self.virsh.reboot(name)                            # ohne Agent: ACPI an das Betriebssystem
                return {"vm": True}
            run_async(work, lambda result: self._reboot_done(dev, target, result))
            return
        if agent is None or not agent.control_port:
            confirm_error(parent, f"„{dev.name}“ ist nicht mehr verbunden.")
            return

        def chosen(result) -> None:
            if isinstance(result, Exception):
                result = {"set": "", "message": str(result)}
            if not result.get("set") and not confirm(
                    parent, "Startziel nicht festgelegt",
                    neustart.fallback_text(target, str(result.get("message") or "unbekannt"),
                                           dev.netboot and dev.netfirst),
                    ok_label="Trotzdem neu starten"):
                return
            run_async(lambda: (agentclient.power(agent.ip, key, "reboot", agent.control_port), result)[1],
                      lambda r: self._reboot_done(dev, target, r))

        run_async(lambda: agentclient.bootnext(agent.ip, key, target, agent.control_port), chosen)

    def _reboot_done(self, dev: devices.Device, target: str, result) -> None:
        if isinstance(result, Exception):
            msg = str(result) if isinstance(result, (agentclient.AgentError, vm.VmError)) else \
                f"Unerwarteter Fehler: {result}"
            self.status(f"{dev.name}: {neustart.LABELS[target]} fehlgeschlagen – {msg}")
            confirm_error(self._parent_for(dev), msg)
            return
        text = neustart.done_text(target, result)
        self.store.add_history(dev, "power", text, ok=True)
        self.status(f"{dev.name}: {text}")
        win = self.device_windows.get(dev.id)
        if win:
            win.refresh()

    def ask_reboot_after_send(self, dev: devices.Device, job: jobs.Job | None = None, waited: int = 0) -> bool:
        """Nach Windows anpassen / Software installieren: direkt fragen, ob jetzt in Windows neu gestartet wird.
        Erst wenn der Auftrag ganz fertig ist (after() läuft noch im Auftrag); höchstens 30 s warten."""
        if job is not None and job.running and waited < 60:
            GLib.timeout_add(REBOOT_ASK_MS, self.ask_reboot_after_send, dev, job, waited + 1)
            return False
        if self.reboot_why(dev, neustart.WINDOWS) or self.jobs.summary(dev.id):
            return False      # nicht mehr verbunden oder weiterer Auftrag: kein Neustart anbieten
        if confirm(self._parent_for(dev), neustart.AFTER_SEND_TITLE,
                   f"„{dev.name}“: Die Aufträge laufen beim nächsten Windows-Start. Das Gerät startet von der Disk.",
                   ok_label=neustart.LABELS[neustart.WINDOWS], cancel_label=neustart.LATER):
            self.reboot_to(dev, neustart.WINDOWS, ask=False)
        return False

    def power(self, dev: devices.Device, action: str) -> None:
        if action.startswith("reboot-"):            # Neustart in Windows / in den Agent
            self.reboot_to(dev, action.split("-", 1)[1])
            return
        parent = self._parent_for(dev)
        if dev.is_vm and self.online_agent(dev) is None:     # VM ohne Agent: über libvirt (ACPI)
            if action == "poweroff":
                self.vm_shutdown(dev)
            return
        agent = self._ready_agent(dev, parent)
        if agent is None:
            return
        what = "herunterfahren" if action == "poweroff" else "neu starten"
        if self.jobs.summary(dev.id) or agent.busy:
            confirm_error(parent, f"Auf „{dev.name}“ läuft ein Auftrag – erst danach {what}.")
            return
        if not confirm(parent, f"„{dev.name}“ {what}?",
                       f"{dev.hardware or agent.hardware} ({agent.ip})"
                       + ("\n\nDanach kann der Stick abgezogen werden." if action == "poweroff" else ""),
                       ok_label=what.capitalize()):
            return
        key = self.key

        def done(result) -> None:
            if isinstance(result, Exception):
                self.status(f"{what.capitalize()} fehlgeschlagen: {result}")
                confirm_error(parent, str(result))
                return
            text = "Heruntergefahren" if action == "poweroff" else "Neu gestartet"
            self.store.add_history(dev, "power", f"{text} (vom Tool)", ok=True)
            self.status(f"{dev.name}: {text.lower()}")
            win = self.device_windows.get(dev.id)
            if win:
                win.refresh()

        run_async(lambda: agentclient.power(agent.ip, key, action, agent.control_port), done)

    def _on_job_change(self, job: jobs.Job) -> bool:
        if job.kind == usbjobs.KIND:      # USB-Vorgänge (kein Gerät)
            self.usb_jobs.refresh(job)
            return False
        self.update_device_rows()
        win = self.device_windows.get(job.device_id)
        if win:
            win.refresh_jobs(job)
        return False

    def _on_delete(self, *_a) -> bool:
        """Beim Beenden warnen, wenn noch Aufträge laufen (sie würden abbrechen)."""
        running = self.jobs.running()
        copies = [c for c in self.copies if c.running]
        if copies and not running:
            if confirm(self, "Es wird noch auf das NAS kopiert – trotzdem beenden?",
                       "Die laufende Kopie wird abgebrochen; auf dem NAS bleibt nichts Halbes zurück.",
                       ok_label="Trotzdem beenden"):
                for c in copies:
                    c.cancel.set()
                return False
            return True
        if not running:
            return False
        def owner(j: jobs.Job) -> str:
            if j.kind == usbjobs.KIND:
                return "USB"
            return self.store.devices[j.device_id].name if j.device_id in self.store.devices else "?"

        names = "\n".join(f"• {owner(j)}: {j.title} ({j.fraction * 100:.0f} %)" for j in running)
        what = "1 Auftrag läuft" if len(running) == 1 else f"{len(running)} Aufträge laufen"
        usb = " Laufende USB-Vorgänge brechen ab, das Ziel bleibt unvollständig." \
            if any(j.kind == usbjobs.KIND for j in running) else ""
        if confirm(self, f"{what} noch – trotzdem beenden?",
                   f"{names}\n\nLaufende Images und Restores werden abgebrochen. Ein abgebrochenes Restore "
                   "hinterlässt eine unbrauchbare Zieldisk." + usb, ok_label="Trotzdem beenden"):
            for j in running:
                j.cancel.set()
            for c in copies:
                c.cancel.set()
            return False
        return True

    def status(self, text: str) -> None:
        self.statusbar.pop(0)
        self.statusbar.push(0, text)
        if self.control is not None:   # Tool-Protokoll für „log tail“ der Fernsteuerung
            self.control.log.write(text)


def local_files(uris) -> list[str]:
    """Lokale Pfade aus Drag-and-Drop-URIs. URIs, die GLib nicht umwandeln kann (z. B.
    file://host/pfad aus einem Netzwerk-Dateimanager), werden übersprungen statt den Handler abzubrechen."""
    paths = []
    for uri in uris or []:
        if not uri.startswith("file://"):
            continue
        try:
            paths.append(GLib.filename_from_uri(uri)[0])
        except GLib.Error:
            continue
    return paths


def key_problem(load=None) -> str:
    """Lässt sich der Schlüssel Tool ↔ Agent-Sticks laden bzw. (erstes Mal) anlegen? "" = ja, sonst der Grund.
    Eine vorhandene, aber kaputte Schlüsseldatei wird nie still ersetzt – das Tool meldet es beim Start."""
    try:
        (load or agentclient.load_or_create_key)()
    except agentclient.AgentError as e:
        return str(e)
    except OSError as e:
        return f"Schlüsseldatei {agentclient.key_path()} nicht anlegbar: {e.strerror or e}"
    return ""


APP_ID = "ch.okula.RecoveryTool"    # = Name der .desktop-Datei (packaging/), WM_CLASS unter X11


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        Gtk.IconTheme.get_default().append_search_path(str(ASSETS / "icons"))
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = self.get_active_window()
        if win is None:
            problem = key_problem()
            if problem:            # verständliche Meldung statt Absturz beim Start
                dlg = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                                        text="Schlüssel für die Agent-Sticks nicht lesbar")
                dlg.format_secondary_text(f"{problem}\n\nDas Tool wird beendet.")
                dlg.set_title("Okula Recovery Tool")
                dlg.run()
                dlg.destroy()
                return
            win = MainWindow(self)
        win.show_all()
        win.present()


def main() -> int:
    # Absturz- und Hänger-Protokoll (~/.local/state/okula-recovery/absturz.log)
    from okula_recovery import absturz
    crash_log = absturz.install(__version__)
    watch = absturz.HangWatch(crash_log)
    GLib.timeout_add(absturz.BEAT_MS, watch.beat)
    watch.start()
    # Name für Alt+Tab, Dock und Fensterverwaltung: WM_CLASS (X11) = APP_ID = Name der .desktop-Datei,
    # sonst steht dort „__main__.py“ mit einem Standard-Symbol
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("Okula Recovery Tool")
    Gdk.set_program_class(APP_ID)          # WM_CLASS-Klasse (sonst aus dem Startbefehl, z. B. „__main__.py“)
    return App().run(None)
