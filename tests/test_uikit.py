"""Gemeinsame GTK-Hilfen (uikit): Menüeintrag, Hinweis, Maskierung, Log anhängen, Hintergrundarbeit."""

import threading
import unittest
from unittest import mock

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    from okula_recovery import uikit
    HAVE_UIKIT = True
    HAVE_GTK = Gtk.init_check()[0]
except (ImportError, ValueError):
    HAVE_UIKIT = HAVE_GTK = False


@unittest.skipUnless(HAVE_GTK, "braucht PyGObject (GTK 3) und einen Bildschirm")
class UikitHelpersTest(unittest.TestCase):
    def test_esc(self):
        self.assertEqual(uikit.esc("a<b>&"), "a&lt;b&gt;&amp;")
        self.assertEqual(uikit.esc(None), "")
        self.assertEqual(uikit.esc(""), "")

    def test_menu_item_calls_handler_without_arguments(self):
        menu, calls = Gtk.Menu(), []
        item = uikit.menu_item(menu, "Test", lambda: calls.append(1), sensitive=False)
        self.assertEqual(item.get_label(), "Test")
        self.assertFalse(item.get_sensitive())
        self.assertEqual(menu.get_children(), [item])
        item.emit("activate")
        self.assertEqual(calls, [1])

    def test_hint(self):
        lbl = uikit.hint("Text <b>", 70)
        self.assertEqual(lbl.get_text(), "Text <b>")
        self.assertEqual(lbl.get_max_width_chars(), 70)
        self.assertTrue(lbl.get_style_context().has_class("status-idle"))
        self.assertEqual(uikit.hint("x").get_max_width_chars(), -1)

    def test_hint_markup(self):
        lbl = uikit.hint("Text <b>fett</b>", markup=True)
        self.assertEqual(lbl.get_text(), "Text fett")

    def test_append_log(self):
        view = Gtk.TextView()
        self.assertFalse(uikit.append_log(view, "eins", stamp=False))
        self.assertFalse(uikit.append_log(view, "zwei"))
        buf = view.get_buffer()
        lines = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).splitlines()
        self.assertEqual(lines[0], "eins")
        self.assertRegex(lines[1], r"^\d\d:\d\d:\d\d zwei$")


@unittest.skipUnless(HAVE_UIKIT, "braucht PyGObject (GTK 3)")
class RunAsyncTest(unittest.TestCase):
    def run_async_result(self, work):
        """Rückgabe an done – idle_add ersetzt, damit ohne GTK-Hauptschleife geprüft werden kann."""
        got, ready = [], threading.Event()

        def idle_add(func, *args):
            got.append((func, args))
            ready.set()

        with mock.patch.object(uikit, "GLib", mock.Mock(idle_add=idle_add)):
            uikit.run_async(work, "done")
            self.assertTrue(ready.wait(5))
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0][0], "done")
        return got[0][1][0]

    def test_run_async_result(self):
        self.assertEqual(self.run_async_result(lambda: ("a", 1)), ("a", 1))

    def test_run_async_error_goes_to_done(self):
        result = self.run_async_result(lambda: 1 / 0)
        self.assertIsInstance(result, ZeroDivisionError)


if __name__ == "__main__":
    unittest.main()
