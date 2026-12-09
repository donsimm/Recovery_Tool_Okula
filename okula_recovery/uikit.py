"""Gemeinsame GTK-Hilfen für Hauptfenster und Dialoge."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango  # noqa: E402

from okula_recovery import colstate, folder_colors, neustart  # noqa: E402

LOGO_COLOR = b"#0b1213"  # Füllfarbe im Original-SVG


def svg_pixbuf(path: Path, height: int, color: str | None = None) -> GdkPixbuf.Pixbuf | None:
    """Rendert ein SVG auf die gewünschte Höhe, optional mit anderer Füllfarbe (dunkles Theme)."""
    try:
        data = path.read_bytes()
        if color:
            data = data.replace(LOGO_COLOR, color.encode())
        loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
        loader.connect("size-prepared", lambda ld, w, h: ld.set_size(max(1, round(w * height / h)), height))
        loader.write(data)
        loader.close()
        return loader.get_pixbuf()
    except (OSError, GLib.Error):
        return None  # ohne SVG-Loader (librsvg2-common) eben ohne Logo


def rgba_hex(c: Gdk.RGBA) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(round(v * 255) for v in (c.red, c.green, c.blue)))


def dark_theme(widget: Gtk.Widget) -> bool:
    """Dunkles Design? Erkennbar an heller Schrift."""
    c = widget.get_style_context().get_color(Gtk.StateFlags.NORMAL)
    return 0.299 * c.red + 0.587 * c.green + 0.114 * c.blue > 0.5


def color_dot_cell(cell: Gtk.CellRendererText, widget: Gtk.Widget, key: str | None) -> None:
    """Farbpunkt vor dem Ordnernamen; ohne Farbe unsichtbar (kein Platz reserviert)."""
    color = folder_colors.hex_for(key, dark_theme(widget))
    cell.set_property("visible", bool(color))
    cell.set_property("markup", f'<span foreground="{color}">●</span>' if color else "")


def folder_color_item(widget: Gtk.Widget, current: str | None, apply) -> Gtk.MenuItem:
    """Menüeintrag „Farbe …“ mit Untermenü: feste Farben und „Keine Farbe“; apply(Schlüssel | None)."""
    dark = dark_theme(widget)
    item = Gtk.MenuItem(label="Farbe …")
    sub = Gtk.Menu()
    for color in folder_colors.COLORS:
        entry = Gtk.CheckMenuItem(draw_as_radio=True, active=color.key == current)
        label = Gtk.Label(xalign=0)
        label.set_markup(f'<span foreground="{color.dark if dark else color.light}">●</span>  {color.name}')
        entry.add(label)
        entry.connect("activate", lambda _i, k=color.key: apply(k))
        sub.append(entry)
    sub.append(Gtk.SeparatorMenuItem())
    none = Gtk.MenuItem(label=folder_colors.NONE_LABEL, sensitive=current is not None)
    none.connect("activate", lambda _i: apply(None))
    sub.append(none)
    item.set_submenu(sub)
    return item


def confirm_error(parent: Gtk.Window, text: str, title: str = "Aktion fehlgeschlagen", red: bool = False) -> None:
    """Fehlermeldung mit Knopf „Schliessen“. red: Text rot (z. B. „Stick nicht fertig“)."""
    dlg = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.ERROR,
                            buttons=Gtk.ButtonsType.NONE, text=title)
    if red:
        dlg.format_secondary_markup(f'<span foreground="#c62828">{GLib.markup_escape_text(text)}</span>')
    else:
        dlg.format_secondary_text(text)
    dlg.add_button("Schliessen", Gtk.ResponseType.CLOSE)
    dlg.run()
    dlg.destroy()


def info(parent: Gtk.Window, title: str, text: str, ok_label: str = "OK") -> None:
    """Hinweis mit einem Knopf (z. B. „Agent-Stick fertig“)."""
    dlg = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.INFO,
                            buttons=Gtk.ButtonsType.NONE, text=title)
    dlg.format_secondary_text(text)
    dlg.add_button(ok_label, Gtk.ResponseType.OK)
    dlg.set_default_response(Gtk.ResponseType.OK)
    dlg.run()
    dlg.destroy()


def run_async(work, done):
    """Führt work() im Hintergrund aus und ruft done(result) im GTK-Thread auf."""
    def target():
        try:
            result = work()
        except Exception as e:  # Fehler sichtbar machen statt Thread still sterben lassen
            result = e
        GLib.idle_add(done, result)
    threading.Thread(target=target, daemon=True).start()


def make_tree(columns: list[tuple[str, int]], store: Gtk.ListStore, expand: int = 1) -> Gtk.TreeView:
    """columns: (Titel, Spaltenindex im Store); Spaltenindex -1 = Status-Icon aus Spalte 0.

    Nur die Spalte `expand` füllt die Breite und kürzt mit „…“, die übrigen bleiben vollständig.
    """
    view = Gtk.TreeView(model=store)
    view.set_headers_clickable(True)
    for title, idx in columns:
        if idx < 0:
            cell = Gtk.CellRendererPixbuf()
            col = Gtk.TreeViewColumn(title, cell, icon_name=0)
        else:
            cell = Gtk.CellRendererText()
            if idx == expand:
                cell.set_property("ellipsize", Pango.EllipsizeMode.END)
            col = Gtk.TreeViewColumn(title, cell, text=idx)
            col.set_resizable(True)
            col.set_expand(idx == expand)
            col.set_sort_column_id(idx)
        view.append_column(col)
    return view


def scrolled(child: Gtk.Widget) -> Gtk.ScrolledWindow:
    sw = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
    sw.set_shadow_type(Gtk.ShadowType.IN)
    sw.add(child)
    return sw


def confirm(parent: Gtk.Window, title: str, text: str, ok_label: str = "Löschen", red: bool = False,
            cancel_label: str = "Abbrechen") -> bool:
    """Rückfrage mit rotem Knopf, Abbrechen als Standard. red: Text rot (Zusammenfassung vor dem Löschen)."""
    dlg = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.WARNING,
                            buttons=Gtk.ButtonsType.NONE, text=title)
    if red:
        dlg.format_secondary_markup(f'<span foreground="#c62828">{GLib.markup_escape_text(text)}</span>')
    else:
        dlg.format_secondary_text(text)
    dlg.add_button(cancel_label, Gtk.ResponseType.CANCEL)
    btn = dlg.add_button(ok_label, Gtk.ResponseType.OK)
    btn.get_style_context().add_class("destructive-action")
    dlg.set_default_response(Gtk.ResponseType.CANCEL)
    ok = dlg.run() == Gtk.ResponseType.OK
    dlg.destroy()
    return ok


def ask_text(parent: Gtk.Window, title: str, label: str, initial: str = "") -> str | None:
    dlg = Gtk.Dialog(title=title, transient_for=parent, modal=True)
    dlg.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "OK", Gtk.ResponseType.OK)
    dlg.set_default_response(Gtk.ResponseType.OK)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=12)
    box.pack_start(Gtk.Label(label=label, xalign=0), False, False, 0)
    entry = Gtk.Entry(text=initial, activates_default=True, width_chars=40)
    box.pack_start(entry, False, False, 0)
    dlg.get_content_area().add(box)
    dlg.show_all()
    entry.grab_focus()
    text = entry.get_text() if dlg.run() == Gtk.ResponseType.OK else None
    dlg.destroy()
    return text


def pane_title(text: str) -> Gtk.Label:
    lbl = Gtk.Label(label=text, xalign=0)
    lbl.get_style_context().add_class("pane-title")
    return lbl


def numbered_section(container: Gtk.Box, number: str, title: str, note: str = "") -> Gtk.Box:
    """Abschnitt: Nummer im Kreis (nur bei Schritten, sonst number=""), fetter Titel, grauer Zusatz, Trennlinie
    davor; gibt die eingerückte Box für den Inhalt zurück."""
    if container.get_children():
        container.pack_start(Gtk.Separator(margin_top=6, margin_bottom=6), False, False, 0)
    head = Gtk.Box(spacing=10)
    if number:
        num = Gtk.Label(label=number, valign=Gtk.Align.CENTER)
        num.get_style_context().add_class("step-number")
        head.pack_start(num, False, False, 0)
    text = Gtk.Label(xalign=0)
    text.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>" + (
        f"   <span foreground='#757575'>{GLib.markup_escape_text(note)}</span>" if note else ""))
    head.pack_start(text, False, False, 0)
    container.pack_start(head, False, False, 0)
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=36 if number else 12, margin_top=4)
    container.pack_start(inner, False, False, 0)
    return inner


def open_url(parent: Gtk.Window, url: str) -> None:
    """Adresse im Browser öffnen – immer als normaler Benutzer (läuft das Tool unter sudo: als SUDO_USER)."""
    user = os.environ.get("SUDO_USER")
    if os.geteuid() == 0 and user:
        subprocess.Popen(["sudo", "-u", user, "xdg-open", url], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return
    try:
        Gtk.show_uri_on_window(parent, url, Gdk.CURRENT_TIME)
    except GLib.Error:
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# Neustart in Windows / in den Agent, Herunterfahren
POWER_ACTIONS = (("reboot-windows", "system-reboot-symbolic", "Neustart in Windows"),
                 ("reboot-agent", "system-reboot-symbolic", "Neustart in den Agent"),
                 ("poweroff", "system-shutdown-symbolic", "Herunterfahren"))


def menu_item(menu: Gtk.Menu, label: str, handler, sensitive: bool = True) -> Gtk.MenuItem:
    """Hängt einen Menüeintrag an, der bei „activate“ `handler()` ohne Argumente aufruft."""
    item = Gtk.MenuItem(label=label, sensitive=sensitive)
    item.connect("activate", lambda _i: handler())
    menu.append(item)
    return item


def hint(text: str, width: int = 0, markup: bool = False) -> Gtk.Label:
    """Grauer Hinweistext (Klasse „status-idle“); `width` > 0 begrenzt die Zeilenbreite in Zeichen."""
    lbl = Gtk.Label(xalign=0, wrap=True)
    if markup:
        lbl.set_markup(text)
    else:
        lbl.set_text(text)
    if width:
        lbl.set_max_width_chars(width)
    lbl.get_style_context().add_class("status-idle")
    return lbl


def esc(text: str | None) -> str:
    """Text für Pango-Markup maskieren; `None` wird zu leerem Text."""
    return GLib.markup_escape_text(text or "")


def append_log(view: Gtk.TextView, text: str, stamp: bool = True) -> bool:
    """Zeile an die Log-Ansicht hängen und ans Ende scrollen. Gibt `False` zurück (für `GLib.idle_add`)."""
    buf = view.get_buffer()
    buf.insert(buf.get_end_iter(), (time.strftime("%H:%M:%S ") if stamp else "") + text + "\n")
    view.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
    return False


def power_tip(action: str) -> str:
    if action == "poweroff":
        return "Herunterfahren (mit Rückfrage)"
    return f"{neustart.TIPS[action.split('-', 1)[1]]} (mit Rückfrage)"


def power_buttons(handler, sensitive: bool = False) -> dict[str, Gtk.Button]:
    """Knöpfe „Neustart in Windows“, „Neustart in den Agent“ und Symbol „Herunterfahren“ (Hauptfenster und
    Gerätefenster); handler(action) mit action reboot-windows | reboot-agent | poweroff."""
    out = {}
    for action, icon, label in POWER_ACTIONS:
        if action == "poweroff":
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
        else:
            b = Gtk.Button(label=label, image=Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.BUTTON),
                           always_show_image=True)
        b.set_tooltip_text(power_tip(action))
        b.set_sensitive(sensitive)
        b.connect("clicked", lambda _b, a=action: handler(a))
        out[action] = b
    return out


def remember_columns(view: Gtk.TreeView, key: str, defaults: dict[str, int] | None = None) -> None:
    """Alle Spalten mit der Maus verstellbar und gemerkt (colstate). Keine Spalte dehnt sich – sonst schiebt GTK
    die Breite beim Ziehen zurück; den Rest der Breite nimmt eine leere Spalte am Ende.
    Gespeichert werden nur Spalten, die mit der Maus verändert wurden (GTK setzt dabei „fixed-width“);
    die anderen passen sich weiter dem Inhalt an."""
    saved = dict(colstate.load().get(key, {}))
    defaults = defaults or {}
    pending = {"id": 0}

    def write() -> bool:
        pending["id"] = 0
        try:
            colstate.save(key, saved)
        except OSError:
            pass   # Breiten merken ist Komfort, kein Fehler fürs Tool
        return False

    def resized(col, _pspec, name: str) -> None:
        width = col.get_fixed_width()
        if width > 0 and saved.get(name) != width:
            saved[name] = width
            if not pending["id"]:
                pending["id"] = GLib.timeout_add(500, write)

    for i, col in enumerate(view.get_columns()):
        name = col.get_title() or f"#{i}"
        col.set_resizable(True)
        col.set_expand(False)
        col.set_min_width(colstate.MIN_WIDTH)        # frühere Mindestbreiten sperrten das Verkleinern
        width = saved.get(name) or defaults.get(name)
        if width:
            col.set_fixed_width(width)
        col.connect("notify::fixed-width", resized, name)
    filler = Gtk.TreeViewColumn("")
    filler.set_expand(True)
    view.append_column(filler)
