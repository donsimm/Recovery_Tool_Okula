"""Gemeinsame GTK-Hilfen (uikit): Menüeintrag, Hinweis, Maskierung, Log anhängen."""

import unittest

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    from okula_recovery import uikit
    HAVE_GTK = Gtk.init_check()[0]
except (ImportError, ValueError):
    HAVE_GTK = False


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


if __name__ == "__main__":
    unittest.main()
