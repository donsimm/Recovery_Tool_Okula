"""Test-Fernsteuerung der Oberfläche: offene Fenster und Dialoge lesen, Knöpfe, Häkchen, Felder, Reiter, Listen
und Menüs über die GTK-Objekte bedienen (kein Bildschirmfoto, keine Maus- oder Tastatur-Simulation).

Lesen und Auflösen laufen im Hauptthread über Server.main. Die Aktion selbst wird getrennt eingeplant und nicht
abgewartet: öffnet sie einen modalen Dialog (dialog.run()), läuft dessen verschachtelte Hauptschleife weiter und
nimmt die nächsten Befehle an – so lässt sich die Rückfrage lesen und beantworten."""

from __future__ import annotations

import re
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from okula_recovery.control import ControlError, _int  # noqa: E402

SETTLE = 0.5         # s: so lange darf eine Aktion laufen, bevor die Antwort die offenen Fenster zeigt
WAIT_POLL = 0.2
WAIT_DEFAULT = 30
ROWS_DEFAULT = 20
TEXT_MAX = 300
SEGMENT_MAX = 60
NEWEST = "zuletzt"   # Fenster-Angabe: das zuletzt geöffnete Fenster

# Reihenfolge wichtig: Unterklassen vor ihren Basisklassen
KINDS = [(Gtk.LinkButton, "Link"), (Gtk.RadioButton, "Option"), (Gtk.CheckButton, "Häkchen"),
         (Gtk.MenuButton, "Menüknopf"), (Gtk.ToggleButton, "Umschalter"), (Gtk.Button, "Knopf"),
         (Gtk.Switch, "Schalter"), (Gtk.SpinButton, "Zahl"), (Gtk.Entry, "Feld"), (Gtk.ComboBox, "Auswahl"),
         (Gtk.TreeView, "Liste"), (Gtk.TextView, "Textfeld"), (Gtk.SeparatorMenuItem, ""), (Gtk.MenuItem, "Menü"), (Gtk.Frame, "Rahmen"),
         (Gtk.Expander, "Aufklappbereich"), (Gtk.ProgressBar, "Fortschritt"), (Gtk.Scale, "Regler"),
         (Gtk.Label, "Text")]
TAB = "Reiter"
# Diese Arten bekommen einen Namen aus dem Text davor (Beschriftung links bzw. darüber)
NEIGHBOR_NAMED = {"Zahl", "Feld", "Auswahl", "Liste", "Textfeld", "Schalter", "Fortschritt", "Regler"}
# Nur diese Arten erscheinen als Stufe im Pfad
PATH_KINDS = {TAB, "Rahmen", "Aufklappbereich", "Menü", "Menüknopf"}
HREF = re.compile(r'href="([^"]*)"')


def _kind(w) -> str:
    return next((name for cls, name in KINDS if isinstance(w, cls)), "")


def _clean(text) -> str:
    return " ".join(str(text or "").replace("_", "").split())


def _short(text: str, n: int = SEGMENT_MAX) -> str:
    return text if len(text) <= n else text[:n - 1] + "…"


def _labels_text(w) -> str:
    """Alle Beschriftungen unter w (Knopf mit Symbol und Text, Reiterbeschriftung mit Schliessknopf …)."""
    if isinstance(w, Gtk.Label):
        return _clean(w.get_text())
    if isinstance(w, Gtk.Container):
        return " ".join(t for t in (_labels_text(c) for c in w.get_children()) if t)
    return ""


def _own_text(w, kind: str) -> str:
    if kind in ("Häkchen", "Option", "Umschalter", "Knopf", "Link", "Menüknopf", "Menü"):
        return _clean(w.get_label()) or _labels_text(w)
    if kind in ("Rahmen", "Aufklappbereich"):
        return _clean(w.get_label()) or (_labels_text(w.get_label_widget()) if w.get_label_widget() else "")
    if kind == "Text":
        return _clean(w.get_text())
    return ""


def _password(w) -> bool:
    return isinstance(w, Gtk.Entry) and not isinstance(w, Gtk.SpinButton) and not w.get_visibility()


def _combo_rows(combo) -> list[tuple]:
    """(Iter, Texte) je Zeile – Texte aus allen Text-Spalten des Modells."""
    model, rows = combo.get_model(), []
    if model is None:
        return rows
    cols = [i for i in range(model.get_n_columns()) if model.get_column_type(i).name == "gchararray"]
    it = model.get_iter_first()
    while it is not None:
        rows.append((it, [str(model[it][i]) for i in cols if model[it][i] is not None]))
        it = model.iter_next(it)
    return rows


def _state(w, kind: str) -> str:
    if kind in ("Häkchen", "Option", "Umschalter", "Schalter"):
        if getattr(w, "get_inconsistent", None) and w.get_inconsistent():
            return "teils"
        return "an" if w.get_active() else "aus"
    if isinstance(w, Gtk.CheckMenuItem):
        return "an" if w.get_active() else "aus"
    if kind == "Feld":
        return "***" if _password(w) and w.get_text() else w.get_text()
    if kind == "Zahl":
        return w.get_text()
    if kind == "Auswahl":
        if w.get_has_entry():
            return w.get_child().get_text()
        if isinstance(w, Gtk.ComboBoxText):
            return w.get_active_text() or ""
        active = w.get_active()
        rows = _combo_rows(w)
        return " ".join(rows[active][1]) if 0 <= active < len(rows) else ""
    if kind == "Textfeld":
        buf = w.get_buffer()
        return _short(buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False), TEXT_MAX)
    if kind == "Fortschritt":
        return f"{round(w.get_fraction() * 100)} %" + (f" {w.get_text()}" if w.get_show_text() and w.get_text()
                                                        else "")
    if kind == "Regler":
        return f"{w.get_value():g}"
    if kind == "Aufklappbereich":
        return "offen" if w.get_expanded() else "zu"
    return ""


def _neighbor_label(w) -> str:
    """Beschriftung vor dem Widget: Mnemonic-Ziel, links in einem Grid bzw. davor in einer Box – auch für
    Hüllen wie ScrolledWindow (Liste in einem Rollbereich unter einer Überschrift)."""
    child = w
    while child is not None:
        parent = child.get_parent()
        if parent is None:
            return ""
        if isinstance(parent, Gtk.Grid):
            left = parent.child_get_property(child, "left-attach")
            top = parent.child_get_property(child, "top-attach")
            cell = parent.get_child_at(left - 1, top) if left > 0 else None
            if cell is None and top > 0:
                cell = parent.get_child_at(left, top - 1)
            if isinstance(cell, Gtk.Label) and cell.get_text().strip():
                return _clean(cell.get_text()).rstrip(":")
            return ""
        if isinstance(parent, Gtk.Box):
            kids = parent.get_children()
            idx = kids.index(child)
            for prev in reversed(kids[:idx]):
                if isinstance(prev, Gtk.Label) and prev.get_text().strip():
                    return _clean(prev.get_text()).rstrip(":")
                if prev.get_visible():
                    break
            return ""
        if not isinstance(parent, (Gtk.ScrolledWindow, Gtk.Viewport, Gtk.Bin)):
            return ""
        child = parent
    return ""


def _name(w, kind: str) -> str:
    text = _own_text(w, kind)
    if text:
        return text
    if kind in NEIGHBOR_NAMED:
        text = _neighbor_label(w)
        if text:
            return text
    if kind in ("Feld", "Zahl") and w.get_placeholder_text():
        return _clean(w.get_placeholder_text())
    if kind == "Liste":
        titles = [c.get_title() for c in w.get_columns() if c.get_visible() and c.get_title()]
        if titles:
            return _clean(", ".join(titles[:3]))
    if w.get_tooltip_text():
        return _clean(w.get_tooltip_text())
    name = w.get_name()
    return "" if not name or name.startswith("Gtk") else name


def right_click(x: float, y: float):
    """Ereignis „rechte Maustaste gedrückt“ an x/y (Koordinaten im Zeilenbereich der Liste)."""
    event = Gdk.Event.new(Gdk.EventType.BUTTON_PRESS)
    fields = event.button            # Union-Mitglied EventButton, teilt den Speicher mit event
    fields.button = 3
    fields.x, fields.y = float(x), float(y)
    return event


# ---------- Listen (TreeView) ----------

def _row_text(view, model, it) -> list[str]:
    """Texte einer Zeile so, wie die Spalten sie zeigen (inkl. Zellfunktionen)."""
    texts = []
    for col in view.get_columns():
        if not col.get_visible():
            continue
        col.cell_set_cell_data(model, it, model.iter_has_child(it), False)
        for cell in col.get_cells():
            if isinstance(cell, Gtk.CellRendererToggle):
                texts.append("[x]" if cell.get_property("active") else "[ ]")
            elif isinstance(cell, Gtk.CellRendererText):
                t = cell.get_property("text")
                if t:
                    texts.append(_clean(t))
    return texts


def _all_rows(view) -> list[tuple]:
    """(TreePath, Texte, Ebene, sichtbar) aller Zeilen; sichtbar = auf oberster Ebene bzw. Eltern aufgeklappt."""
    model, out = view.get_model(), []
    if model is None:
        return out

    def walk(it, level, shown):
        while it is not None:
            path = model.get_path(it)
            out.append((path, _row_text(view, model, it), level, shown))
            if model.iter_has_child(it):
                walk(model.iter_children(it), level + 1, shown and view.row_expanded(path))
            it = model.iter_next(it)
    walk(model.get_iter_first(), 0, True)
    return out


def _rows(view, limit: int) -> list[dict]:
    sel = view.get_selection()
    rows = []
    for path, texts, level, shown in _all_rows(view):
        if not shown:
            continue
        if len(rows) >= limit:
            rows.append({"text": "…", "more": True})
            break
        rows.append({"text": " | ".join(texts), "level": level, "selected": sel.path_is_selected(path),
                     "row": path.to_string()})
    return rows


def _match(items: list, text: str, key) -> list:
    """Genau gleich (ohne Gross-/Kleinschreibung) vor „enthält“."""
    want = _clean(text).lower()
    exact = [i for i in items if key(i).lower() == want]
    return exact or [i for i in items if want and want in key(i).lower()]


# ---------- Baum eines Fensters ----------

class Node:
    def __init__(self, widget, kind: str, segment: str, path: str, depth: int, visible: bool, page=None):
        self.widget, self.kind, self.segment, self.path = widget, kind, segment, path
        # page: (Notebook, Nummer) bei Reitern, (Stack, Name) bei Unterbereichen
        self.depth, self.visible, self.page = depth, visible, page


def _page_selected(page) -> bool:
    holder, key = page
    if isinstance(holder, Gtk.Stack):
        return holder.get_visible_child_name() == key
    return holder.get_current_page() == key


def _page_select(page) -> None:
    holder, key = page
    if isinstance(holder, Gtk.Stack):
        holder.set_visible_child_name(key)
    else:
        holder.set_current_page(key)


def collect(window) -> list[Node]:
    """Alle ansprechbaren Widgets eines Fensters mit eindeutigem Pfad, in Anzeige-Reihenfolge."""
    nodes: list[Node] = []
    used: dict[str, int] = {}

    def add(widget, kind, name, prefix, depth, visible, page=None) -> Node:
        segment = f"{kind} {_short(name)}" if name else kind
        path = f"{prefix}/{segment}" if prefix else segment
        used[path] = used.get(path, 0) + 1
        if used[path] > 1:
            segment, path = f"{segment}[{used[path]}]", f"{path}[{used[path]}]"
        node = Node(widget, kind, segment, path, depth, visible, page)
        nodes.append(node)
        return node

    def walk(w, prefix: str, depth: int, visible: bool) -> None:
        visible = visible and w.get_visible() and w.get_child_visible()
        kind = _kind(w)
        if kind == "Text" and not _clean(w.get_text()):
            kind = ""
        parent = w.get_parent()
        if kind == "Text" and (isinstance(parent, (Gtk.Button, Gtk.MenuItem)) or
                               isinstance(parent, (Gtk.Frame, Gtk.Expander)) and parent.get_label_widget() is w):
            kind = ""                    # Beschriftung steht schon beim Knopf bzw. Rahmen
        if kind:
            node = add(w, kind, _name(w, kind), prefix, depth, visible)
            if kind not in PATH_KINDS:
                return                   # Knöpfe, Felder, Listen: Inhalt gehört zum Widget
            prefix, depth = node.path, depth + 1
        if not visible:
            return
        if isinstance(w, Gtk.MenuItem) and w.get_submenu() is not None:
            for c in w.get_submenu().get_children():
                walk(c, prefix, depth, visible)
            return
        if isinstance(w, Gtk.MenuButton):
            if w.get_popup() is not None:
                for c in w.get_popup().get_children():
                    walk(c, prefix, depth, visible)
            return
        if isinstance(w, Gtk.Notebook):
            current = w.get_current_page()
            for n in range(w.get_n_pages()):
                child = w.get_nth_page(n)
                label = w.get_menu_label_text(child) or w.get_tab_label_text(child) or \
                    _labels_text(w.get_tab_label(child)) or str(n + 1)
                page = add(child, TAB, _clean(label), prefix, depth,
                           visible and child.get_visible(), (w, n))
                page_visible = page.visible and n == current
                if page_visible:
                    walk(child, page.path, depth + 1, True)
            return
        if isinstance(w, Gtk.StackSwitcher):
            return                       # Unterbereiche erscheinen als Reiter beim Stack, nicht doppelt als Option
        if isinstance(w, Gtk.Stack):
            current = w.get_visible_child()
            for child in w.get_children():
                name = w.child_get_property(child, "name")
                title = w.child_get_property(child, "title") or name or ""
                page = add(child, TAB, _clean(title), prefix, depth, visible and child.get_visible(), (w, name))
                if page.visible and child is current:
                    walk(child, page.path, depth + 1, True)
            return
        if isinstance(w, Gtk.Container):
            for c in w.get_children():
                walk(c, prefix, depth, visible)

    walk(window, "", 0, True)
    return nodes


def node_info(node: Node, rows: int) -> dict:
    w = node.widget
    info = {"path": node.path, "segment": node.segment, "depth": node.depth, "type": node.kind,
            "visible": node.visible, "sensitive": bool(w.is_sensitive())}
    if node.page is not None:
        info["selected"] = _page_selected(node.page)
        info["sensitive"] = bool(node.page[0].is_sensitive())
    else:
        text = _own_text(w, node.kind)
        if text:
            info["text"] = _short(text, TEXT_MAX)
        state = _state(w, node.kind)
        if state:
            info["state"] = state
        tip = w.get_tooltip_text()
        if tip:
            info["tooltip"] = _short(_clean(tip), TEXT_MAX)
        if node.kind == "Liste":
            info["rows"] = _rows(w, rows)
        if node.kind == "Text" and HREF.search(w.get_label() or ""):
            info["link"] = True
    return info


# ---------- Fenster ----------

class Remote:
    """Befehl „ui“ der Fernsteuerung; server: control.Server (main, schedule, log)."""

    def __init__(self, server, settle: float = SETTLE):
        self.server = server
        self.settle = settle
        self.ids: dict[int, Gtk.Window] = {}     # nur im Hauptthread benutzt
        self.next_id = 1
        self.actions = {"click": self.click, "toggle": self.toggle, "set": self.set_value, "select": self.select,
                        "tab": self.tab, "menu": self.menu}

    def dispatch(self, req: dict):
        action = req.get("action")
        if action == "windows":
            return self.server.main(lambda: [self.window_info(w) for w in self.windows()])
        if action == "tree":
            return self.server.main(lambda: self.tree(req))
        if action == "wait":
            return self.wait(req)
        if action in self.actions:
            return self.act(req, self.actions[action])
        raise ControlError("Aktion fehlt – erwartet: windows, tree, click, toggle, set, select, tab, menu, wait")

    def windows(self) -> list:
        """Sichtbare Fenster und Dialoge (ohne Menüs und Tooltips), nach ID; IDs bleiben, solange offen."""
        shown = [w for w in Gtk.Window.list_toplevels()
                 if w.get_window_type() == Gtk.WindowType.TOPLEVEL and w.get_visible()]
        for wid in [i for i, w in self.ids.items() if not any(w is s for s in shown)]:
            del self.ids[wid]
        for w in shown:
            if not any(w is k for k in self.ids.values()):
                self.ids[self.next_id] = w
                self.next_id += 1
        return [w for _i, w in sorted(self.ids.items())]

    def wid(self, window) -> int:
        return next(i for i, w in self.ids.items() if w is window)

    @staticmethod
    def title(window) -> str:
        title = window.get_title() or ""
        if not title and isinstance(window, Gtk.MessageDialog):
            title = window.get_property("text") or ""
        return _clean(title)

    def window_info(self, window) -> dict:
        info = {"id": self.wid(window), "type": type(window).__name__, "title": self.title(window),
                "modal": bool(window.get_modal())}
        if isinstance(window, Gtk.MessageDialog):
            info["text"] = _short(_clean(" ".join(t for t in (window.get_property("text"),
                                                                   window.get_property("secondary-text")) if t)),
                                  TEXT_MAX)
        parent = window.get_transient_for()
        if parent is not None and any(parent is w for w in self.ids.values()):
            info["parent"] = self.wid(parent)
        return info

    def find_window(self, ref) -> Gtk.Window:
        """Fenster über ID, „zuletzt“ oder Teil des Titels."""
        wins = self.windows()
        if not wins:
            raise ControlError("Kein Fenster offen")
        ref = str(ref if ref is not None else "").strip()
        if not ref:
            raise ControlError("Fenster fehlt: ID, Titel oder „zuletzt“")
        if ref.isdigit():
            if int(ref) in self.ids:
                return self.ids[int(ref)]
            raise ControlError(f"Fenster {ref} ist nicht offen – offen: {self._window_list(wins)}")
        if ref.lower() == NEWEST:
            return wins[-1]
        hits = _match(wins, ref, self.title)
        if len(hits) == 1:
            return hits[0]
        what = "mehrdeutig" if hits else "nicht gefunden"
        raise ControlError(f"Fenster „{ref}“ {what} – offen: {self._window_list(hits or wins)}")

    def _window_list(self, wins) -> str:
        return ", ".join(f"{self.wid(w)} „{self.title(w)}“" for w in wins)

    def tree(self, req: dict) -> dict:
        window = self.find_window(req.get("window"))
        depth = _int(req, "depth", 0)
        rows = _int(req, "rows", ROWS_DEFAULT) or ROWS_DEFAULT
        nodes = [n for n in collect(window) if not depth or n.depth < depth]
        return {**self.window_info(window), "widgets": [node_info(n, rows) for n in nodes]}

    # ---------- Ziele ----------

    def find_node(self, window, target, kinds=None) -> Node:
        """Ziel über Pfad, letzte Pfadstufe oder eindeutige Beschriftung; mehrdeutig → Fehler mit Kandidaten."""
        target = str(target or "").strip().strip("/")
        if not target:
            raise ControlError("Ziel fehlt: Pfad oder Beschriftung (siehe ui tree)")
        nodes = [n for n in collect(window) if kinds is None or n.kind in kinds]
        low = target.lower()
        for test in (lambda n: n.path.lower() == low,
                     lambda n: n.segment.lower() == low or n.path.lower().endswith("/" + low),
                     lambda n: _clean(_name(n.widget, n.kind) if n.page is None else
                                      n.segment[len(TAB) + 1:]).lower() == low,
                     lambda n: low in n.path.lower()):
            hits = [n for n in nodes if test(n)]
            if len(hits) > 1:
                shown = [n for n in hits if n.visible]
                if len(shown) == 1:
                    return shown[0]
                raise ControlError(f"Ziel „{target}“ mehrdeutig – Kandidaten:\n· " +
                                   "\n· ".join(n.path for n in hits[:20]))
            if hits:
                return hits[0]
        raise ControlError(f"Ziel „{target}“ nicht gefunden" + (f" (erlaubt: {', '.join(sorted(kinds))})"
                                                                 if kinds else "") + " – siehe ui tree")

    @staticmethod
    def usable(node: Node) -> None:
        if not node.visible:
            raise ControlError(f"„{node.path}“ ist nicht sichtbar")
        widget = node.page[0] if node.page is not None else node.widget
        if not widget.is_sensitive():
            raise ControlError(f"„{node.path}“ ist nicht aktiv (ausgegraut)")

    # ---------- Aktionen ----------

    def act(self, req: dict, prepare) -> dict:
        """prepare(req, window) im Hauptthread → (Beschreibung, Aktion). Die Aktion läuft getrennt, damit ein
        modaler Dialog die Antwort nicht aufhält; die Antwort zeigt danach die offenen Fenster."""
        def resolve():
            window = self.find_window(req.get("window"))
            text, run = prepare(req, window)
            self.server.log.write(f"(Fernsteuerung) {text} – Fenster „{self.title(window)}“")
            return text, run

        text, run = self.server.main(resolve)
        done, box = threading.Event(), {}

        def fire() -> bool:
            try:
                run()
            except Exception as e:      # Fehler der Aktion in der Antwort statt still im Hauptthread
                box["error"] = str(e)
            finally:
                done.set()
            return False

        self.server.schedule(fire)
        finished = done.wait(self.settle)
        if finished:
            time.sleep(min(0.1, self.settle))   # Folge-Dialoge, die per idle_add erscheinen
        answer = {"done": text, "finished": finished,
                  "windows": self.server.main(lambda: [self.window_info(w) for w in self.windows()])}
        if "error" in box:
            answer["error"] = box["error"]
        if not finished:
            answer["hint"] = "Aktion läuft noch (z. B. Rückfrage offen) – siehe windows"
        return answer

    def click(self, req: dict, window):
        node = self.find_node(window, req.get("target"))
        self.usable(node)
        w = node.widget
        if node.page is not None:
            return f"Klick {node.path}", lambda: _page_select(node.page)
        if isinstance(w, Gtk.MenuItem):
            return f"Klick {node.path}", w.activate
        if isinstance(w, Gtk.Button):
            return f"Klick {node.path}", w.clicked
        if isinstance(w, Gtk.Expander):
            return f"Klick {node.path}", lambda: w.set_expanded(not w.get_expanded())
        if isinstance(w, Gtk.Label) and HREF.search(w.get_label() or ""):
            uri = HREF.search(w.get_label()).group(1)
            return f"Klick Link {uri}", lambda: w.emit("activate-link", uri)
        raise ControlError(f"„{node.path}“ ({node.kind}) lässt sich nicht anklicken")

    def toggle(self, req: dict, window):
        value = str(req.get("value") or "").lower()
        if value not in ("on", "off"):
            raise ControlError("Zustand fehlt – erwartet: on, off")
        node = self.find_node(window, req.get("target"), {"Häkchen", "Option", "Umschalter", "Schalter", "Menü"})
        self.usable(node)
        w = node.widget
        if node.kind == "Menü" and not isinstance(w, Gtk.CheckMenuItem):
            raise ControlError(f"„{node.path}“ ist kein Häkchen")
        on = value == "on"
        if node.kind == "Option" and not on:
            raise ControlError("Option lässt sich nur wählen (on) – andere Option der Gruppe wählen")
        text = f"Häkchen {node.path} {'an' if on else 'aus'}"
        return text, lambda: w.set_active(on)

    def set_value(self, req: dict, window):
        node = self.find_node(window, req.get("target"), {"Feld", "Zahl", "Auswahl", "Textfeld", "Regler"})
        self.usable(node)
        w, value = node.widget, str(req.get("value") if req.get("value") is not None else "")
        shown = "***" if _password(w) else f"„{value}“"
        text = f"Eingabe {node.path} = {shown}"
        if node.kind in ("Zahl", "Regler"):
            try:
                number = float(value.replace(",", "."))
            except ValueError:
                raise ControlError(f"„{value}“ ist keine Zahl") from None
            adj = w.get_adjustment()
            if not adj.get_lower() <= number <= adj.get_upper():
                raise ControlError(f"{number:g} liegt ausserhalb {adj.get_lower():g} … {adj.get_upper():g}")
            return text, lambda: w.set_value(number)
        if node.kind == "Feld":
            if not w.get_editable():
                raise ControlError(f"„{node.path}“ ist schreibgeschützt")
            return text, lambda: w.set_text(value)
        if node.kind == "Textfeld":
            return text, lambda: w.get_buffer().set_text(value)
        rows = _combo_rows(w)
        hits = _match(rows, value, lambda r: next((t for t in r[1] if _clean(t).lower() == _clean(value).lower()),
                                                  " ".join(r[1])))
        if len(hits) != 1:
            raise ControlError(f"Eintrag „{value}“ {'mehrdeutig' if hits else 'nicht gefunden'} – vorhanden: " +
                               ", ".join(" ".join(r[1]) for r in (hits or rows)[:30]))
        it = hits[0][0]
        return text, lambda: w.set_active_iter(it)

    def select(self, req: dict, window):
        node = self.find_node(window, req.get("target"), {"Liste"})
        self.usable(node)
        view, value = node.widget, str(req.get("value") or "")
        if not value:
            raise ControlError("Zeilentext fehlt")
        rows = _all_rows(view)
        want = _clean(value).lower()
        hits = [r for r in rows if any(t.lower() == want for t in r[1])] or \
            [r for r in rows if want in " | ".join(r[1]).lower()]
        if len(hits) != 1:
            raise ControlError(f"Zeile „{value}“ {'mehrdeutig' if hits else 'nicht gefunden'} – Zeilen:\n· " +
                               "\n· ".join(" | ".join(r[1]) for r in (hits or rows)[:30]))
        path = hits[0][0]
        double = req.get("double") is True

        def run():
            if path.get_depth() > 1:
                view.expand_to_path(path)
            view.set_cursor(path, None, False)
            view.scroll_to_cell(path, None, False, 0, 0)
            if double:
                view.row_activated(path, view.get_column(0))
        verb = "Doppelklick" if double else "Zeile wählen"
        return f"{verb} {node.path}: {' | '.join(hits[0][1])}", run

    def tab(self, req: dict, window):
        node = self.find_node(window, req.get("target"), {TAB})
        self.usable(node)
        return f"Reiter {node.path}", lambda: _page_select(node.page)

    def menu(self, req: dict, window):
        parts = [p for p in str(req.get("target") or "").split("/") if p.strip()]
        if not parts:
            raise ControlError("Menüpfad fehlt, z. B. „Datei/Beenden“ bzw. „Löschen …“ (Kontextmenü)")
        for bar in self._menubars(window):
            if _match(self._items(bar), parts[0], lambda i: _clean(i.get_label())):
                item = self._walk_menu(bar, parts)
                return f"Menü {' → '.join(parts)}", item.activate
        menu, where = self._context_menu(window, req.get("list"))
        item = self._walk_menu(menu, parts)

        def run():
            # GtkMenu macht sich nach dem Einhängen in sein Popup-Fenster wieder „floating“: ohne popup hält nur
            # die Python-Hülle das Menü. Endet sie (Ende dieser Methode), wird das Menü zerstört, die Einträge
            # verlieren ihre Handler und activate() tut nichts. run() hält das Menü darum bis nach dem Auslösen
            # und räumt es danach ab wie ein geschlossenes Kontextmenü.
            try:
                item.activate()
            finally:
                menu.destroy()
        return f"Rechtsklick {where} → {' → '.join(parts)}", run

    @staticmethod
    def _menubars(window) -> list:
        found = []

        def walk(w):
            if isinstance(w, Gtk.MenuBar):
                found.append(w)
            elif isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c)
        walk(window)
        return found

    @staticmethod
    def _items(menu) -> list:
        return [i for i in menu.get_children() if isinstance(i, Gtk.MenuItem)
                and not isinstance(i, Gtk.SeparatorMenuItem) and i.get_visible()]

    def _walk_menu(self, menu, parts: list[str]):
        item = None
        for depth, part in enumerate(parts):
            if menu is None:
                raise ControlError(f"„{parts[depth - 1]}“ hat kein Untermenü")
            items = self._items(menu)
            hits = _match(items, part, lambda i: _clean(i.get_label()))
            if len(hits) != 1:
                raise ControlError(f"Menüeintrag „{part}“ {'mehrdeutig' if hits else 'nicht gefunden'} – "
                                   "vorhanden: " + ", ".join(_clean(i.get_label()) for i in items))
            item = hits[0]
            if not item.is_sensitive():
                raise ControlError(f"Menüeintrag „{_clean(item.get_label())}“ ist nicht aktiv (ausgegraut)")
            menu = item.get_submenu()
        if menu is not None:
            raise ControlError(f"„{parts[-1]}“ öffnet ein Untermenü – vorhanden: " +
                               ", ".join(_clean(i.get_label()) for i in self._items(menu)))
        return item

    def _context_menu(self, window, list_ref):
        """Rechtsklick auf die gewählte Zeile: dieselbe Ereignis-Behandlung wie mit der Maus; das Menü wird
        abgefangen statt angezeigt."""
        if list_ref:
            view = self.find_node(window, list_ref, {"Liste"}).widget
        else:
            views = [n.widget for n in collect(window) if n.kind == "Liste" and n.visible
                     and n.widget.get_selection().count_selected_rows() > 0]
            focus = window.get_focus()
            view = focus if focus in views else (views[0] if len(views) == 1 else None)
            if view is None:
                raise ControlError("Keine bzw. mehrere Listen mit gewählter Zeile – Liste angeben (--liste) "
                                   "oder zuerst ui select")
        model, paths = view.get_selection().get_selected_rows()
        if not paths:
            raise ControlError("In der Liste ist keine Zeile gewählt – zuerst ui select")
        if view.get_bin_window() is None:
            raise ControlError("Liste ist nicht angezeigt")
        area = view.get_cell_area(paths[0], view.get_column(0))
        event = right_click(area.x + 2, area.y + max(1, area.height // 2))
        caught = []
        names = ("popup_at_pointer", "popup_at_widget", "popup_at_rect", "popup")
        saved = {name: Gtk.Menu.__dict__.get(name) for name in names}
        for name in names:
            setattr(Gtk.Menu, name, lambda menu, *_a, **_k: caught.append(menu))
        try:
            view.emit("button-press-event", event)
        finally:
            for name, fn in saved.items():
                if fn is None:
                    delattr(Gtk.Menu, name)
                else:
                    setattr(Gtk.Menu, name, fn)
        if not caught:
            raise ControlError("Die Liste hat für diese Zeile kein Kontextmenü")
        return caught[-1], _clean(" | ".join(_row_text(view, model, model.get_iter(paths[0]))))

    # ---------- Warten ----------

    def wait(self, req: dict) -> dict:
        text = _clean(req.get("text")).lower()
        if not text:
            raise ControlError("Text fehlt: Titel oder Text des erwarteten Fensters")
        timeout = _int(req, "timeout", WAIT_DEFAULT)

        def look():
            for w in reversed(self.windows()):
                words = [self.title(w)] + [_clean(n.widget.get_text()) for n in collect(w)
                                           if n.kind == "Text" and n.visible]
                if any(text in t.lower() for t in words):
                    return self.window_info(w)
            return None

        deadline = time.monotonic() + timeout
        while True:
            found = self.server.main(look)
            if found is not None:
                return found
            if time.monotonic() >= deadline:
                raise ControlError(f"Kein Fenster mit „{req.get('text')}“ innert {timeout} s")
            time.sleep(WAIT_POLL)
