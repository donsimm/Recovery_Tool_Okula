"""Test-Fernsteuerung der Oberfläche (ui …) mit echten GTK-Widgets in einem Testfenster."""

import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from okula_recovery import control, ctl

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    from okula_recovery import remote_ui, uikit
    HAVE_GI = True
    HAVE_GTK = Gtk.init_check()[0]
except (ImportError, ValueError):
    HAVE_GI = HAVE_GTK = False


@unittest.skipUnless(HAVE_GI, "braucht PyGObject (GTK 3)")
class RightClickEventTest(unittest.TestCase):
    def test_fields_reach_the_event(self):
        event = remote_ui.right_click(12, 7.5)
        self.assertEqual(event.get_button(), (True, 3))
        self.assertEqual(event.get_coords(), (True, 12.0, 7.5))


def _labeled(grid: "Gtk.Grid", row: int, text: str, widget) -> None:
    grid.attach(Gtk.Label(label=text, xalign=0), 0, row, 1, 1)
    grid.attach(widget, 1, row, 1, 1)


@unittest.skipUnless(HAVE_GTK, "braucht PyGObject (GTK 3) und einen Bildschirm")
class RemoteUiTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = control.ToolLog(Path(tmp.name) / "protokoll.log")
        self.cfg = SimpleNamespace(remote_ui=True)
        self.server = control.Server(SimpleNamespace(cfg=self.cfg), path=Path(tmp.name) / "s.sock", log=self.log,
                                     dialogs=SimpleNamespace(), timeout=5)
        self.server.ui_remote = remote_ui.Remote(self.server, settle=0.2)
        self.events = []
        self.win = self._window()
        self.addCleanup(self.win.destroy)
        self.pump(0.2)

    def _window(self):
        win = Gtk.Window(title="Testfenster Fernsteuerung")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        win.add(box)
        bar, file_menu = Gtk.MenuBar(), Gtk.Menu()
        top = Gtk.MenuItem.new_with_mnemonic("_Datei")
        top.set_submenu(file_menu)
        uikit.menu_item(file_menu, "Neu …", lambda: self.events.append("neu"))
        uikit.menu_item(file_menu, "Beenden", lambda: self.events.append("beenden"))
        file_menu.show_all()
        bar.append(top)
        box.pack_start(bar, False, False, 0)
        nb = Gtk.Notebook()
        box.pack_start(nb, True, True, 0)

        grid = Gtk.Grid()
        self.name = Gtk.Entry()
        self.password = Gtk.Entry(visibility=False, text="geheim")
        self.count = Gtk.SpinButton.new_with_range(1, 10, 1)
        self.color = Gtk.ComboBoxText()
        for c in ("rot", "grün", "blau"):
            self.color.append_text(c)
        self.color.set_active(0)
        for row, (text, widget) in enumerate((("Name:", self.name), ("Passwort:", self.password),
                                              ("Anzahl:", self.count), ("Farbe:", self.color))):
            _labeled(grid, row, text, widget)
        save = Gtk.Button(label="Speichern", tooltip_text="Werte sichern")
        save.connect("clicked", lambda _b: self.events.append("gespeichert"))
        grid.attach(save, 0, 4, 1, 1)
        delete = Gtk.Button(label="Alles löschen")
        delete.connect("clicked", lambda _b: self.events.append(
            ("bestätigt", uikit.confirm(win, "Wirklich alles löschen?", "Test-Rückfrage"))))
        grid.attach(delete, 1, 4, 1, 1)
        grid.attach(Gtk.Button(label="Gesperrt", sensitive=False), 0, 5, 1, 1)
        nb.append_page(grid, Gtk.Label(label="Allgemein"))

        auto = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.checks = {}
        for name in ("Backup", "Restore"):
            frame = Gtk.Frame(label=name)
            check = Gtk.CheckButton(label="Vorher Snapshot")
            frame.add(check)
            auto.pack_start(frame, False, False, 0)
            self.checks[name] = check
        nb.append_page(auto, Gtk.Label(label="Automatisierung"))

        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        page.pack_start(Gtk.Label(label="Images"), False, False, 0)
        store = Gtk.ListStore(str, str)
        for row in (("alpha.img", "1 GB"), ("beta.img", "2 GB"), ("gamma.img", "3 GB")):
            store.append(row)
        self.view = uikit.make_tree([("Name", 0), ("Grösse", 1)], store)
        self.view.connect("row-activated", lambda v, p, _c: self.events.append(("doppelklick", store[p][0])))
        self.view.connect("button-press-event", self._on_button)
        page.pack_start(uikit.scrolled(self.view), True, True, 0)
        nb.append_page(page, Gtk.Label(label="Images"))

        # Reiter mit Unterbereichen (Gtk.Stack) wie im Gerätefenster
        sub = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.stack = Gtk.Stack()
        for name, title, label in (("hw", "Hardware-Test", "Test starten"), ("bios", "BIOS", "BIOS lesen")):
            button = Gtk.Button(label=label)
            button.connect("clicked", lambda _b, t=label: self.events.append(t))
            self.stack.add_titled(button, name, title)
        sub.pack_start(Gtk.StackSwitcher(stack=self.stack), False, False, 0)
        sub.pack_start(self.stack, True, True, 0)
        nb.append_page(sub, Gtk.Label(label="Hardware & BIOS"))
        self.nb = nb
        win.set_default_size(500, 400)
        win.show_all()
        return win

    def _on_button(self, view, event) -> bool:
        if event.button != 3:
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if hit:
            view.get_selection().select_path(hit[0])
        model, it = view.get_selection().get_selected()
        menu = Gtk.Menu()
        uikit.menu_item(menu, "Löschen …", lambda: self.events.append(("gelöscht", model[it][0])))
        uikit.menu_item(menu, "Gesperrt", lambda: None, sensitive=False)
        menu.show_all()
        menu.popup_at_pointer(event)
        return True

    # ---------- Hilfen ----------

    def pump(self, seconds: float = 0.0) -> None:
        end = time.monotonic() + seconds
        while True:
            while Gtk.events_pending():
                Gtk.main_iteration_do(False)
            if time.monotonic() >= end:
                return
            time.sleep(0.01)

    def run_requests(self, *reqs) -> list:
        """Anfragen nacheinander aus einem Hintergrund-Thread (wie der Socket), Hauptschleife hier."""
        answers = []
        worker = threading.Thread(target=lambda: answers.extend(self.server.dispatch(r) for r in reqs), daemon=True)
        worker.start()
        deadline = time.monotonic() + 20
        while worker.is_alive() and time.monotonic() < deadline:
            Gtk.main_iteration_do(False)
            time.sleep(0.005)
        self.assertFalse(worker.is_alive(), "Fernsteuerung hängt")
        self.pump(0.05)
        return answers

    def ui(self, action, **kw) -> dict:
        answer = self.run_requests({"cmd": "ui", "action": action, **kw})[0]
        return answer

    def ok(self, action, **kw):
        answer = self.ui(action, **kw)
        self.assertTrue(answer["ok"], answer)
        return answer["data"]

    def wid(self) -> int:
        return next(w["id"] for w in self.ok("windows") if w["title"] == "Testfenster Fernsteuerung")

    def paths(self, **kw) -> dict:
        return {n["path"]: n for n in self.ok("tree", window=str(self.wid()), **kw)["widgets"]}

    # ---------- Tests ----------

    def test_windows_lists_window_with_stable_id(self):
        wins = self.ok("windows")
        mine = [w for w in wins if w["title"] == "Testfenster Fernsteuerung"]
        self.assertEqual(len(mine), 1)
        self.assertFalse(mine[0]["modal"])
        self.assertEqual(mine[0]["type"], "Window")
        self.assertEqual(self.wid(), mine[0]["id"])

    def test_tree_paths_states_and_password_mask(self):
        nodes = self.paths()
        self.assertTrue(nodes["Reiter Allgemein"]["selected"])
        self.assertEqual(nodes["Reiter Allgemein/Feld Passwort"]["state"], "***")
        self.assertNotIn("geheim", str(nodes))
        self.assertEqual(nodes["Reiter Allgemein/Auswahl Farbe"]["state"], "rot")
        self.assertEqual(nodes["Reiter Allgemein/Knopf Speichern"]["tooltip"], "Werte sichern")
        self.assertFalse(nodes["Reiter Allgemein/Knopf Gesperrt"]["sensitive"])
        self.assertIn("Menü Datei/Menü Neu …", nodes)
        self.assertNotIn("Reiter Automatisierung/Rahmen Backup/Häkchen Vorher Snapshot", nodes)  # Reiter nicht gewählt
        flat = self.paths(depth=1)
        self.assertNotIn("Reiter Allgemein/Feld Name", flat)
        self.assertIn("Reiter Allgemein", flat)

    def test_tab_toggle_and_ambiguous_target(self):
        win = str(self.wid())
        self.ok("tab", window=win, target="Automatisierung")
        self.assertEqual(self.nb.get_current_page(), 1)
        answer = self.ui("toggle", window=win, target="Vorher Snapshot", value="on")
        self.assertFalse(answer["ok"])
        self.assertIn("mehrdeutig", answer["error"])
        self.assertIn("Reiter Automatisierung/Rahmen Restore/Häkchen Vorher Snapshot", answer["error"])
        self.ok("toggle", window=win, target="Reiter Automatisierung/Rahmen Backup/Häkchen Vorher Snapshot",
                value="on")
        self.assertTrue(self.checks["Backup"].get_active())
        self.assertFalse(self.checks["Restore"].get_active())
        self.assertEqual(self.paths()["Reiter Automatisierung/Rahmen Backup/Häkchen Vorher Snapshot"]["state"], "an")
        self.ok("toggle", window=win, target="Rahmen Backup/Häkchen Vorher Snapshot", value="off")
        self.assertFalse(self.checks["Backup"].get_active())

    def test_stack_pages_as_tabs(self):
        win = str(self.wid())
        self.ok("tab", window=win, target="Hardware & BIOS")
        nodes = self.paths()
        self.assertTrue(nodes["Reiter Hardware & BIOS/Reiter Hardware-Test"]["selected"])
        self.assertFalse(nodes["Reiter Hardware & BIOS/Reiter BIOS"]["selected"])
        self.assertIn("Reiter Hardware & BIOS/Reiter Hardware-Test/Knopf Test starten", nodes)
        self.assertNotIn("Reiter Hardware & BIOS/Reiter BIOS/Knopf BIOS lesen", nodes)   # Unterbereich nicht gewählt
        self.assertFalse(any("Option" in p for p in nodes))                             # Umschalter nicht doppelt
        self.ok("tab", window=win, target="BIOS")
        self.assertEqual(self.stack.get_visible_child_name(), "bios")
        self.ok("click", window=win, target="BIOS lesen")
        self.assertEqual(self.events, ["BIOS lesen"])

    def test_click_set_and_errors(self):
        win = "Testfenster"
        data = self.ok("click", window=win, target="Speichern")
        self.assertTrue(data["finished"])
        self.assertEqual(self.events, ["gespeichert"])
        self.ok("set", window=win, target="Name", value="Okula")
        self.assertEqual(self.name.get_text(), "Okula")
        self.ok("set", window=win, target="Anzahl", value="5")
        self.assertEqual(self.count.get_value_as_int(), 5)
        self.ok("set", window=win, target="Farbe", value="Grün")
        self.assertEqual(self.color.get_active_text(), "grün")
        self.ok("set", window=win, target="Passwort", value="Xq7-neu")
        self.assertEqual(self.password.get_text(), "Xq7-neu")
        self.assertNotIn("Xq7", "".join(self.log.tail(20)))
        for target, value, text in (("Farbe", "lila", "nicht gefunden"), ("Anzahl", "99", "ausserhalb"),
                                    ("Speichern", "x", "nicht gefunden")):
            answer = self.ui("set", window=win, target=target, value=value)
            self.assertIn(text, answer.get("error", ""), answer)
        self.assertIn("ausgegraut", self.ui("click", window=win, target="Gesperrt")["error"])
        self.assertIn("nicht gefunden", self.ui("click", window=win, target="Gibtsnicht")["error"])
        self.assertIn("nicht gefunden", self.ui("click", window="Kein solches", target="x")["error"])
        self.assertIn("(Fernsteuerung) Klick Reiter Allgemein/Knopf Speichern", "\n".join(self.log.tail(20)))

    def test_select_double_click_and_context_menu(self):
        win = str(self.wid())
        self.ok("tab", window=win, target="Images")
        self.ok("select", window=win, target="Liste Images", value="beta.img")
        _model, it = self.view.get_selection().get_selected()
        self.assertEqual(self.view.get_model()[it][0], "beta.img")
        rows = self.paths()["Reiter Images/Liste Images"]["rows"]
        self.assertEqual([r["selected"] for r in rows], [False, True, False])
        self.assertEqual(rows[1]["text"], "beta.img | 2 GB")
        self.ok("select", window=win, target="Images", value="gamma", double=True)
        self.assertIn(("doppelklick", "gamma.img"), self.events)
        self.assertIn("mehrdeutig", self.ui("select", window=win, target="Images", value=".img")["error"])
        data = self.ok("menu", window=win, target="Löschen")
        self.assertIn("Rechtsklick", data["done"])
        self.assertIn(("gelöscht", "gamma.img"), self.events)
        self.assertIn("ausgegraut", self.ui("menu", window=win, target="Gesperrt")["error"])
        self.assertIn("vorhanden: Löschen …, Gesperrt", self.ui("menu", window=win, target="Umbenennen")["error"])

    def test_menubar(self):
        self.ok("menu", window=str(self.wid()), target="Datei/Neu")
        self.assertEqual(self.events, ["neu"])
        answer = self.ui("menu", window=str(self.wid()), target="Datei")
        self.assertIn("Untermenü", answer["error"])

    def test_modal_dialog_does_not_block(self):
        win = str(self.wid())
        click, waited, wins, answer = self.run_requests(
            {"cmd": "ui", "action": "click", "window": win, "target": "Alles löschen"},
            {"cmd": "ui", "action": "wait", "text": "Test-Rückfrage", "timeout": 5},
            {"cmd": "ui", "action": "tree", "window": "zuletzt"},
            {"cmd": "ui", "action": "click", "window": "zuletzt", "target": "Löschen"})
        self.assertTrue(click["ok"], click)
        self.assertFalse(click["data"]["finished"])
        dialog = [w for w in click["data"]["windows"] if w["type"] == "MessageDialog"]
        self.assertEqual(len(dialog), 1)
        self.assertTrue(dialog[0]["modal"])
        self.assertIn("Wirklich alles löschen?", dialog[0]["text"])
        self.assertEqual(waited["data"]["id"], dialog[0]["id"])
        self.assertIn("Knopf Abbrechen", str([n["path"] for n in wins["data"]["widgets"]]))
        self.assertTrue(answer["ok"], answer)
        self.assertEqual(self.events, [("bestätigt", True)])
        self.assertNotIn("MessageDialog", str(self.ok("windows")))

    def test_wait_timeout(self):
        answer = self.ui("wait", text="Erscheint nie", timeout=0)
        self.assertIn("Kein Fenster", answer["error"])

    def test_locked_without_remote_ui(self):
        self.cfg.remote_ui = False
        answer = self.ui("windows")
        self.assertFalse(answer["ok"])
        self.assertIn("remote_ui", answer["error"])


class CtlUiTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(ctl.parse(["ui", "windows"]), {"cmd": "ui", "action": "windows"})
        self.assertEqual(ctl.parse(["ui", "tree", "3", "--tiefe", "2"]),
                         {"cmd": "ui", "action": "tree", "window": "3", "depth": 2})
        self.assertEqual(ctl.parse(["ui", "toggle", "Gerät", "Rahmen Backup/Häkchen Vorher Snapshot", "on"]),
                         {"cmd": "ui", "action": "toggle", "window": "Gerät",
                          "target": "Rahmen Backup/Häkchen Vorher Snapshot", "value": "on"})
        self.assertEqual(ctl.parse(["ui", "select", "1", "Liste", "beta", "--doppelklick"])["double"], True)
        self.assertEqual(ctl.parse(["ui", "menu", "1", "Löschen …", "--liste", "Images"])["list"], "Images")
        self.assertEqual(ctl.parse(["ui", "wait", "Rückfrage", "--timeout", "9"]),
                         {"cmd": "ui", "action": "wait", "text": "Rückfrage", "timeout": 9})
        for bad in (["ui"], ["ui", "click", "1"], ["ui", "tree", "1", "--liste", "x"],
                    ["ui", "click", "1", "x", "--doppelklick"], ["status", "--doppelklick"]):
            with self.assertRaises(ctl.UsageError, msg=bad):
                ctl.parse(bad)

    def test_render(self):
        win = {"id": 4, "type": "MessageDialog", "title": "Löschen?", "modal": True, "text": "Image löschen?"}
        text = ctl.render({"cmd": "ui", "action": "click"},
                          {"done": "Klick Knopf OK", "finished": False, "hint": "Aktion läuft noch", "windows": [win]})
        self.assertIn("Ausgelöst: Klick Knopf OK", text)
        self.assertIn("#4  MessageDialog  „Löschen?“  modal", text)
        tree = {**win, "widgets": [{"path": "Liste A", "segment": "Liste A", "depth": 0, "type": "Liste",
                                    "visible": True, "sensitive": False,
                                    "rows": [{"text": "x | 1", "level": 0, "selected": True, "row": "0"}]}]}
        text = ctl.render({"cmd": "ui", "action": "tree"}, tree)
        self.assertIn("  Liste A  [inaktiv]", text)
        self.assertIn("» x | 1", text)

    def test_wait_timeout_for_answer(self):
        self.assertEqual(ctl._answer_timeout({"cmd": "ui", "action": "wait", "timeout": 60}),
                         60 + control.MAIN_TIMEOUT + 10)
