"""Dialog „Image zurückspielen“: Image vom NAS auf eine Disk der Zielmaschine schreiben."""

from __future__ import annotations

import logging
import os
import threading
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from okula_recovery import (agentclient, archive, backups, clonezilla, demostore, devices, discovery, imagecheck,  # noqa: E402
                            fmt, vm, winunattend)
from okula_recovery.uikit import append_log, hint  # noqa: E402


class RestoreDialog(Gtk.Dialog):
    def __init__(self, parent: Gtk.Window, agent: discovery.AgentInfo, nas_root: str,
                 start_job: Callable[..., None], preselect: str | None = None,
                 device_name: str = "", device: devices.Device | None = None,
                 vm_info: Callable[[], dict] | None = None):
        """start_job(image, quelldisk, zieldisk, prüfen, herunterfahren, bezeichnung, anpassen, adapt,
        snapshot=…, grow_gb=…) startet den Auftrag (snapshot: nur VMs, Häkchen „Vorher Snapshot“;
        grow_gb: nur VMs, Disk der VM vorher auf so viele GB vergrössern);
        anpassen = {"swiss", "account", "copy_profile", "software", "tweak"} oder None (software: gewählte Programme;
        tweak: Auswahl „Windows anpassen“ – wintweaks.choice oder None).
        vm_info (nur VMs): {"snapshots", "pool_free"} – läuft im Hintergrund."""
        super().__init__(title="Image zurückspielen", transient_for=parent, modal=True)
        self.start_job = start_job
        self.vm_info = vm_info if device is not None and device.is_vm else None
        self.set_default_size(820, 640)
        self.agent = agent
        self.nas_root = nas_root
        self.preselect = preselect
        self.key = agentclient.load_or_create_key()
        # Auswahl-ID („Pfad<TAB>Disk“) → {"path", "disk", "machine", "completed", "disk_info", "format"}
        self.images: dict[str, dict] = {}
        self.disks: dict[str, dict] = {}
        self.btn_close = self.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.btn_start = self.add_button("Zurückspielen", Gtk.ResponseType.APPLY)
        self.btn_start.get_style_context().add_class("destructive-action")
        self.btn_start.set_sensitive(False)
        self.connect("response", self.on_response)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8, margin=12)
        row = 0
        grid.attach(Gtk.Label(label="Image", xalign=0), 0, row, 1, 1)
        self.image_combo = Gtk.ComboBoxText(hexpand=True)
        self.image_combo.connect("changed", lambda _c: self._update())
        grid.attach(self.image_combo, 1, row, 1, 1)
        row += 1
        self.source_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        grid.attach(self.source_info, 1, row, 1, 1)
        row += 1
        self.check_warning = Gtk.Label(xalign=0, wrap=True, no_show_all=True)
        grid.attach(self.check_warning, 1, row, 1, 1)

        row += 1
        title = Gtk.Label(xalign=0)
        title.set_markup(f"Zielgerät: <b>{GLib.markup_escape_text(device_name or agent.hostname or agent.ip)}</b> "
                         f"({agent.ip}) {GLib.markup_escape_text(agent.hardware)}")
        grid.attach(title, 0, row, 2, 1)
        row += 1
        grid.attach(Gtk.Label(label="Zieldisk", xalign=0), 0, row, 1, 1)
        self.disk_combo = Gtk.ComboBoxText(hexpand=True)
        self.disk_combo.connect("changed", lambda _c: self._update())
        grid.attach(self.disk_combo, 1, row, 1, 1)

        row += 1
        warn = Gtk.Label(xalign=0)
        warn.set_markup("<b>Wird vollständig überschrieben:</b>")
        warn.get_style_context().add_class("status-fail")
        grid.attach(warn, 0, row, 2, 1)
        row += 1
        grid.attach(hint(backups.CREDENTIALS_HINT), 0, row, 2, 1)
        row += 1
        self.target_store = Gtk.ListStore(str, str, str, str)
        view = Gtk.TreeView(model=self.target_store)
        for i, t in enumerate(("Partition", "Dateisystem", "Grösse", "Label")):
            col = Gtk.TreeViewColumn(t, Gtk.CellRendererText(), text=i)
            col.set_expand(i == 3)
            view.append_column(col)
        view.get_selection().set_mode(Gtk.SelectionMode.NONE)
        sw = Gtk.ScrolledWindow(hexpand=True)
        sw.set_shadow_type(Gtk.ShadowType.IN)
        sw.set_min_content_height(110)
        sw.add(view)
        grid.attach(sw, 0, row, 2, 1)

        row += 1
        self.check = Gtk.Label(xalign=0, wrap=True)
        grid.attach(self.check, 0, row, 2, 1)
        row += 1
        self.verify = Gtk.CheckButton(label="Image vor dem Schreiben vollständig prüfen (empfohlen)", active=True)
        grid.attach(self.verify, 0, row, 2, 1)
        row += 1
        self.shutdown = Gtk.CheckButton(label="Maschine danach herunterfahren (Stick dann abziehen und einschalten)")
        grid.attach(self.shutdown, 0, row, 2, 1)
        row += 1
        # nur VMs: Snapshot der Disk direkt vor dem Zurückspielen
        is_vm = device is not None and device.is_vm
        self.snapshot = Gtk.CheckButton(label="Vorher Snapshot", active=is_vm, no_show_all=not is_vm)
        self.snapshot.set_tooltip_text("Direkt vor dem Start einen Snapshot der Disk der VM erstellen (Reiter "
                                       "„Snapshots“) – damit lässt sich der Stand davor in Sekunden zurückholen. "
                                       "Schlägt der Snapshot fehl, startet der Auftrag nicht. Wird die VM-Disk "
                                       "vorher vergrössert, entsteht der Snapshot erst danach.")
        grid.attach(self.snapshot, 0, row, 2, 1)
        row += 1
        # Master-Image: danach Gerätename, Windows-Schlüssel (und Region/Konto) setzen
        self.device = device
        name = device.name if device else device_name
        key = device.windows_key[0] if device else ""
        self.custom = Gtk.CheckButton(label=f"Danach anpassen: Gerätename „{name}“ "
                                            f"(Windows: {winunattend.computer_name(name) or '–'})"
                                            + (", Windows-Schlüssel" if key else "") + " – nur Master-Image mit Sysprep")
        self.custom.connect("toggled", lambda _c: self._update())
        grid.attach(self.custom, 0, row, 2, 1)
        row += 1
        custom_box = Gtk.Box(spacing=8, margin_start=24)
        self.custom_swiss = Gtk.CheckButton(label="Region Schweiz", active=True)
        custom_box.pack_start(self.custom_swiss, False, False, 0)
        custom_box.pack_start(Gtk.Label(label=winunattend.LOCAL_ACCOUNT_LABEL), False, False, 0)
        self.custom_account = Gtk.Entry(placeholder_text="leer = Windows fragt", width_chars=18)
        custom_box.pack_start(self.custom_account, False, False, 0)
        self.custom_account_summary = Gtk.Label(xalign=0)
        custom_box.pack_start(self.custom_account_summary, False, False, 0)
        self.custom_account.connect("changed", lambda _e: self._update())
        self.custom_box = custom_box
        grid.attach(custom_box, 0, row, 2, 1)
        row += 1
        self.custom_account_hint = hint(winunattend.LOCAL_ACCOUNT_HINT_EMPTY, 90)
        self.custom_account_hint.set_margin_start(24)
        grid.attach(self.custom_account_hint, 0, row, 2, 1)
        row += 1
        # Einstellungen des Administrators aus dem Audit-Modus (CopyProfile, Taskleiste) – Standard an
        self.custom_copy = Gtk.CheckButton(label=winunattend.COPY_PROFILE_LABEL, active=True, margin_start=24)
        self.custom_copy.set_tooltip_text(winunattend.COPY_PROFILE_TOOLTIP)
        grid.attach(self.custom_copy, 0, row, 2, 1)
        row += 1
        # Software aus der Software-Bibliothek – installiert beim ersten Start nach der Ersteinrichtung
        from okula_recovery.software_ui import SoftwareChooser
        self.custom_software = SoftwareChooser(height=90)
        self.custom_software.set_margin_start(24)
        grid.attach(self.custom_software, 0, row, 2, 1)
        self.custom_software.load(nas_root)
        row += 1
        # Windows anpassen (wie „Windows anpassen …“) – nach der Software, beim ersten Start
        from okula_recovery.automation_tab import TweakChooser
        self.custom_tweak = TweakChooser(device_name=name)
        self.custom_tweak.set_margin_start(24)
        grid.attach(self.custom_tweak, 0, row, 2, 1)
        row += 1
        # Zieldisk kleiner → Image dafür anpassen (neues Image, Original bleibt)
        self.adapt = Gtk.CheckButton(label="Für diese Disk anpassen (neues Image wird erstellt, Original bleibt)",
                                     no_show_all=True)
        self.adapt.connect("toggled", lambda _c: self._update())
        grid.attach(self.adapt, 0, row, 2, 1)
        self._shrink_checked: dict = {}   # (Image, Disk-Grösse) → Plan-Zeilen oder Fehlertext
        row += 1
        # Disk einer VM zu klein → VM-Disk vergrössern (Standard) oder Image anpassen
        self.way_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, no_show_all=True)
        self.way_grow = Gtk.RadioButton(label="VM-Disk vergrössern und zurückspielen")
        self.way_adapt = Gtk.RadioButton.new_with_label_from_widget(self.way_grow,
                                                                    "Image an die kleinere Disk anpassen")
        for button in (self.way_grow, self.way_adapt):
            button.connect("toggled", lambda b: b.get_active() and self._update())
            self.way_box.pack_start(button, False, False, 0)
            button.show()
        grid.attach(self.way_box, 0, row, 2, 1)
        self._grow_checked: dict = {}     # (Image, Disk-Grösse) → {"snapshots", "pool_free", "image_used"} / Text
        self._ways: vm.RestoreWays | None = None
        self._ways_for = None             # für welche Auswahl der Standardweg gesetzt ist
        row += 1
        self.confirm_label = Gtk.Label(xalign=0)
        grid.attach(self.confirm_label, 0, row, 1, 1)
        self.confirm = Gtk.Entry(placeholder_text="Disk-Namen eintippen")
        self.confirm.connect("changed", lambda _e: self._update())
        grid.attach(self.confirm, 1, row, 1, 1)

        row += 1
        self.progress = Gtk.ProgressBar(show_text=True)
        self.progress.set_text("Images und Disks werden geladen …")
        grid.attach(self.progress, 0, row, 2, 1)
        row += 1
        self.log = Gtk.TextView(editable=False, cursor_visible=False, monospace=True,
                                wrap_mode=Gtk.WrapMode.WORD_CHAR)
        sw = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
        sw.set_shadow_type(Gtk.ShadowType.IN)
        sw.add(self.log)
        grid.attach(sw, 0, row, 2, 1)

        self.get_content_area().add(grid)
        self.show_all()
        self._load()

    def append_log(self, text: str) -> bool:
        append_log(self.log, text)
        return False

    # ---------- Laden ----------

    def _load(self) -> None:
        root, agent, key = self.nas_root, self.agent, self.key

        def work():
            images, problems = {}, []
            demo_target = self.device is not None and demostore.is_demo_device(self.device)
            for img in archive.scan(root).all_images():  # auch Images in Archiv-Ordnern
                if self.device is not None and not demostore.allowed(self.device, img.path, img.demo):
                    continue      # Demo-Images nur für das Demo-Gerät, echte Images nie für das Demo-Gerät
                if self.device is None and img.demo != demo_target:
                    continue
                if img.kind == "Disk-Image":
                    try:
                        meta = agentclient.load_image(img.path)
                    except agentclient.AgentError:
                        continue
                    disk = meta.get("disk", {})
                    images[f"{img.path}\t{disk.get('name', '')}"] = {
                        "path": str(img.path), "disk": None, "machine": meta.get("machine", "?"),
                        "completed": meta.get("completed", ""), "disk_info": disk, "format": "Okula",
                        "product": meta.get("source", {}).get("product", ""), "master": img.master,
                        "check": img.check}
                elif img.kind == "Clonezilla":
                    for d in clonezilla.disks(img.path):
                        try:
                            src = clonezilla.build(img.path, d)
                        except (clonezilla.ClonezillaError, OSError) as e:
                            problems.append(f"{img.name} ({d}): {e}")
                            continue
                        images[f"{img.path}\t{d}"] = {
                            "path": str(img.path), "disk": d, "machine": img.path.name,
                            "completed": img.mtime.isoformat(timespec="minutes"), "disk_info": src["source"],
                            "format": "Clonezilla", "product": "", "master": img.master, "check": img.check}
            try:
                info = agentclient.get_info(agent.ip, key, agent.control_port)
            except Exception as e:
                info = e
            GLib.idle_add(self._on_loaded, images, info, problems)

        threading.Thread(target=work, daemon=True).start()

    def _on_loaded(self, images: dict, info, problems: list[str]) -> bool:
        self.images = images
        for key, meta in sorted(images.items(), key=lambda kv: kv[1].get("completed", ""), reverse=True):
            d = meta["disk_info"]
            when = meta.get("completed", "")[:16].replace("T", " ")
            self.image_combo.append(key, f"{'★ Master ' if meta.get('master') else ''}"
                                         f"[{meta['format']}] {meta['machine']} – {d.get('name', '?')} "
                                         f"{d.get('model', '')} ({fmt.size(int(d.get('size') or 0))}) – {when}")
        for msg in problems:
            self.append_log(f"Nicht zurückspielbar: {msg}")
        match = [k for k in images if k.split("\t")[0] == self.preselect]
        if match:
            self.image_combo.set_active_id(match[0])
        elif images:
            self.image_combo.set_active(0)
        else:
            self.append_log("Keine Okula-Disk-Images auf dem NAS gefunden.")
        if isinstance(info, Exception):
            self.append_log(f"Agent nicht erreichbar: {info}")
        else:
            self._fill_targets(info.get("disks", []))
        self.progress.set_text("Bereit")
        self._update()
        return False

    def _fill_targets(self, disks: list[dict]) -> None:
        allowed, locked = devices.target_disks(self.device, disks)
        for d in locked:
            self.append_log(f"🔒 {d['name']} ({devices.disk_label(d)}) ist geschützt – nicht als Ziel wählbar.")
        self.disks = {d["path"]: d for d in allowed}
        for path, d in self.disks.items():
            self.disk_combo.append(path, f"{d['name']} – {d['model'] or 'Disk'} ({fmt.size(d['size'])})")
        if self.disks:
            self.disk_combo.set_active(0)

    # ---------- Prüfen ----------

    def _update(self) -> None:
        meta = self.images.get(self.image_combo.get_active_id() or "")
        image_id = self.image_combo.get_active_id() or ""
        if meta and image_id != getattr(self, "_custom_for", None):  # Master-Image: Anpassen vorschlagen
            self._custom_for = image_id
            self.custom.set_active(bool(meta.get("master")))
        self.custom_box.set_sensitive(self.custom.get_active())
        self.custom_account_hint.set_sensitive(self.custom.get_active())
        self.custom_account_summary.set_text(winunattend.account_summary(self.custom_account.get_text().strip()))
        self.custom_copy.set_sensitive(self.custom.get_active())
        self.custom_software.set_sensitive(self.custom.get_active())
        self.custom_tweak.set_sensitive(self.custom.get_active())
        disk = self.disks.get(self.disk_combo.get_active_id() or "")
        if meta:
            d = meta["disk_info"]
            parts = ", ".join(f"{p['name']} {p.get('fstype') or 'roh'}" for p in d.get("partitions", []))
            self.source_info.set_text(f"Quelle ({meta['format']}): {meta['product'] or meta['machine']} · "
                                      f"{d.get('model', '')} {fmt.size(int(d.get('size') or 0))} · "
                                      f"{d.get('pttype', '')} · {parts}")
        # Letzte Prüfung „beschädigt“: deutlicher Hinweis, Zurückspielen bleibt möglich
        warning = imagecheck.warning(meta.get("check")) if meta else ""
        self.check_warning.set_markup(f'<span foreground="#c62828"><b>{GLib.markup_escape_text(warning)}</b></span>'
                                      if warning else "")
        self.check_warning.set_visible(bool(warning))
        self.target_store.clear()
        if disk:
            for p in disk["partitions"] or [{"name": disk["name"], "fstype": disk["fstype"], "size": disk["size"],
                                             "label": ""}]:
                self.target_store.append([p["name"], p["fstype"] or "leer/unbekannt", fmt.size(p["size"]),
                                          p.get("label", "")])
            self.confirm_label.set_markup(f"Bestätigung: <b>{GLib.markup_escape_text(disk['name'])}</b> eintippen")
        ok = False
        self.adapt.set_visible(False)
        self.way_box.set_visible(False)
        self._ways = None
        if meta and disk:
            need = int(meta["disk_info"].get("size") or 0)
            if disk["size"] < need and self.vm_info is not None:
                ok = self._vm_smaller(meta, disk, need)
            elif disk["size"] < need:
                ok = self._smaller_disk(meta, disk, need)
            elif any(p["mounted"] for p in disk["partitions"]):
                self.check.set_markup("<b>Eine Partition der Zieldisk ist eingehängt.</b>")
            else:
                extra = " (grösser – der Rest bleibt frei)" if disk["size"] > need else ""
                self.check.set_text(f"Grösse passt: {fmt.size(disk['size'])}{extra}")
                ok = True
        typed = disk is not None and self.confirm.get_text().strip() == disk["name"]
        self.btn_start.set_sensitive(ok and typed)

    def _shrink_state(self, meta: dict, disk: dict):
        """Prüfung „lässt sich anpassen“ (im Hintergrund): None = gestartet, "…" = läuft,
        Text = geht nicht (Grund), Liste = Plan-Zeilen."""
        key = (meta["path"], meta.get("disk"), disk["size"])
        result = self._shrink_checked.get(key)
        if result is None:
            self._shrink_checked[key] = "…"

            def work():
                from okula_recovery import shrink
                try:
                    res = shrink.plan(meta["path"], disk["size"], meta.get("disk")).lines()
                except shrink.ShrinkError as e:
                    res = str(e)
                except Exception as e:  # z. B. NAS nicht erreichbar
                    res = f"Prüfung fehlgeschlagen: {e}"
                GLib.idle_add(self._shrink_result, key, res)

            threading.Thread(target=work, daemon=True).start()
        return result

    def _grow_state(self, meta: dict, disk: dict):
        """Snapshots der VM, Platz im Pool, belegte Daten des Images (im Hintergrund). None = gestartet,
        "…" = läuft, Text = Prüfung fehlgeschlagen, dict = Werte für vm.restore_ways."""
        key = (meta["path"], meta.get("disk"), disk["size"])
        result = self._grow_checked.get(key)
        if result is None:
            self._grow_checked[key] = "…"
            info = self.vm_info

            def work():
                from okula_recovery import shrink
                try:
                    res = dict(info())
                    res["image_used"] = shrink.used_bytes(meta["path"], meta.get("disk"))
                except Exception as e:  # libvirt oder NAS nicht erreichbar
                    res = f"Prüfung fehlgeschlagen: {e}"
                GLib.idle_add(self._grow_result, key, res)

            threading.Thread(target=work, daemon=True).start()
        return result

    def _grow_result(self, key, result) -> bool:
        self._grow_checked[key] = result
        self._update()
        return False

    def _vm_smaller(self, meta: dict, disk: dict, need: int) -> bool:
        """Disk der VM kleiner als die Quelldisk – Wahl „VM-Disk vergrössern“ (Standard) oder
        „Image anpassen“; ausgegraute Wege mit Grund im Tooltip und im Prüftext."""
        adapt = self._shrink_state(meta, disk)
        grow = self._grow_state(meta, disk)
        ways = vm.restore_ways(need, None if grow in (None, "…") else grow,
                               None if adapt in (None, "…") else adapt)
        self._ways = ways
        n = ways.grow_gb
        self.way_grow.set_label(f"VM-Disk auf {n} GB vergrössern und zurückspielen")
        self.way_grow.set_sensitive(ways.grow_ok)
        self.way_grow.set_tooltip_text(
            f"Die VM wird heruntergefahren, die Disk auf {n} GB vergrössert, die VM mit dem Agent neu gestartet und "
            "das Image danach unverändert (1:1) zurückgespielt – alles in einem Auftrag." if ways.grow_ok
            else "Wird geprüft …" if ways.grow_why == ways.PENDING else ways.grow_why)
        self.way_adapt.set_sensitive(ways.adapt_ok)
        self.way_adapt.set_tooltip_text(
            "Ein neues, an die kleinere Disk angepasstes Image wird erstellt (Original bleibt) und zurückgespielt."
            if ways.adapt_ok else "Wird geprüft …" if ways.adapt_why == ways.PENDING else ways.adapt_why)
        key = (meta["path"], meta.get("disk"), disk["size"])
        if not ways.pending and self._ways_for != key:
            self._ways_for = key
            if ways.default() == "adapt":
                self.way_adapt.set_active(True)
            elif ways.default() == "grow":
                self.way_grow.set_active(True)

        def state(why: str, ok_text: str) -> str:
            if why == ways.PENDING:
                return "wird geprüft …"
            return ok_text if not why else "nicht möglich – " + GLib.markup_escape_text(why)

        lines = [f"<b>Disk der VM kleiner als das Image:</b> {fmt.size(disk['size'])} &lt; {fmt.size(need)}.",
                 "• Vergrössern: " + state(ways.grow_why, f"möglich – Disk wird auf {n} GB vergrössert, das Image "
                                                          "unverändert zurückgespielt"),
                 "• Anpassen: " + state(ways.adapt_why, "möglich:")]
        lines += ["   – " + GLib.markup_escape_text(x) for x in ways.adapt_lines]
        if not ways.pending and not ways.grow_ok and not ways.adapt_ok:
            lines.append("<b>Zurückspielen nicht möglich.</b>")
        self.check.set_markup("\n".join(lines))
        self.way_box.set_visible(True)
        return ways.allowed("grow" if self.way_grow.get_active() else "adapt")

    def _smaller_disk(self, meta: dict, disk: dict, need: int) -> bool:
        """Zieldisk kleiner: prüfen (im Hintergrund), ob sich das Image anpassen lässt, und das anbieten."""
        result = self._shrink_state(meta, disk)
        intro = f"<b>Zieldisk kleiner als das Image:</b> {fmt.size(disk['size'])} &lt; {fmt.size(need)}. "
        if result is None or result == "…":
            self.check.set_markup(intro + "Wird geprüft, ob sich das Image anpassen lässt …")
            return False
        if isinstance(result, str):
            self.check.set_markup(intro + "Anpassen geht nicht: " + GLib.markup_escape_text(result))
            return False
        self.check.set_markup(intro + "Das Image lässt sich anpassen:\n" +
                              "\n".join("• " + GLib.markup_escape_text(x) for x in result))
        self.adapt.set_visible(True)
        return self.adapt.get_active()

    def _shrink_result(self, key, result) -> bool:
        self._shrink_checked[key] = result
        self._update()
        return False

    # ---------- Zurückspielen ----------

    def on_response(self, _dlg, response: int) -> None:
        if response != Gtk.ResponseType.APPLY:
            self.destroy()
            return
        if not os.path.ismount(self.nas_root):
            self.append_log("NAS ist nicht eingehängt.")
            return
        chosen = self.images[self.image_combo.get_active_id()]
        target = self.disk_combo.get_active_id()
        label = f"{chosen['machine']} ({chosen['disk_info'].get('name', '?')})"
        try:
            custom = {"swiss": self.custom_swiss.get_active(), "account": self.custom_account.get_text().strip(),
                      "copy_profile": self.custom_copy.get_active(),
                      "software": self.custom_software.selected(),
                      "tweak": self.custom_tweak.selection()} if self.custom.get_active() else None
            adapt = self.disks[target]["size"] if self.adapt.get_visible() and self.adapt.get_active() else None
            grow = None
            if self.way_box.get_visible() and self._ways is not None:     # Disk der VM zu klein
                if self.way_grow.get_active():
                    grow = self._ways.grow_gb
                else:
                    adapt = self.disks[target]["size"]
            kwargs = {"grow_gb": grow} if grow else {}
            self.start_job(chosen["path"], chosen["disk"], target, self.verify.get_active(),
                           self.shutdown.get_active(), label, custom, adapt,
                           snapshot=self.snapshot.get_visible() and self.snapshot.get_active(), **kwargs)
        except Exception as e:
            # Jeder Fehler beim Vorbereiten gehört als Meldung in den Dialog, statt ihn unbemerkt zu schliessen.
            logging.getLogger(__name__).exception("Auftrag nicht gestartet")
            self.append_log(f"Nicht gestartet: {e}")
            return
        self.destroy()
