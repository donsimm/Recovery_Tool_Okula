"""Reiter Automatisierung: Software und Projekte werden im Hintergrund vom NAS gelesen, nicht im Hauptthread."""

import unittest
from unittest import mock

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    from okula_recovery import automation_tab
    HAVE_IMPORT, HAVE_GTK = True, Gtk.init_check()[0]
except (ImportError, ValueError):
    HAVE_IMPORT = HAVE_GTK = False


def _settings(**kw):
    s = mock.MagicMock()
    s.software, s.software_items, s.projects = kw.get("software", False), kw.get("items", []), kw.get("projects", [])
    return s


@unittest.skipUnless(HAVE_IMPORT, "braucht PyGObject (GTK 3)")
class ReloadBackgroundTest(unittest.TestCase):
    def setUp(self):
        self.tab = mock.MagicMock()
        self.tab._reload_token = 0
        self.tab._destroyed = False
        self.tab._nas_read = lambda *a: automation_tab.AutomationTab._nas_read(self.tab, *a)
        self.tab.main.root_for.return_value = "/nas"
        self.settings = _settings(items=["A"], projects=["P"])
        patches = [mock.patch.object(automation_tab.automation, "settings", return_value=self.settings),
                   mock.patch.object(automation_tab.automation, "load_templates", return_value={}),
                   mock.patch.object(automation_tab.distribute, "software_entries", return_value=["A", "B"]),
                   mock.patch.object(automation_tab.distribute, "projects", return_value=["P", "Q"]),
                   mock.patch.object(automation_tab, "run_async")]
        self.entries_mock, self.projects_mock, self.run_async = [p.start() for p in patches][2:]
        for p in patches:
            self.addCleanup(p.stop)

    def test_reload_reads_nothing_in_main_thread(self):
        automation_tab.AutomationTab.reload(self.tab)
        self.entries_mock.assert_not_called()
        self.projects_mock.assert_not_called()
        self.run_async.assert_called_once()
        self.tab.software.load.assert_called_once()
        self.assertTrue(self.tab.software.load.call_args.kwargs["reading"])
        self.tab._fill_projects.assert_called_once_with(["P"], None)

    def test_software_read_once(self):
        automation_tab.AutomationTab.reload(self.tab)
        work = self.run_async.call_args.args[0]
        self.assertEqual(work(), (["A", "B"], ["P", "Q"]))
        self.entries_mock.assert_called_once_with("/nas")
        self.projects_mock.assert_called_once_with("/nas")

    def test_result_applied_with_saved_selection(self):
        automation_tab.AutomationTab.reload(self.tab)
        done = self.run_async.call_args.args[1]
        self.tab.software.load.reset_mock()
        done((["A", "B"], ["P", "Q"]))
        self.tab.software.load.assert_called_once_with("/nas", False, ["A"], names=["A", "B"])
        self.tab._fill_projects.assert_called_with(["P"], ["P", "Q"])

    def test_stale_result_discarded(self):
        automation_tab.AutomationTab.reload(self.tab)
        done = self.run_async.call_args.args[1]
        automation_tab.AutomationTab.reload(self.tab)       # neueres Laden
        self.tab.software.load.reset_mock()
        done((["A"], ["P"]))
        self.tab.software.load.assert_not_called()

    def test_destroyed_tab_discards_result(self):
        automation_tab.AutomationTab.reload(self.tab)
        done = self.run_async.call_args.args[1]
        self.tab._destroyed = True
        self.tab.software.load.reset_mock()
        done((["A"], ["P"]))
        self.tab.software.load.assert_not_called()

    def test_read_error_gives_empty_lists(self):
        automation_tab.AutomationTab.reload(self.tab)
        done = self.run_async.call_args.args[1]
        done(OSError("NAS weg"))
        self.tab.software.load.assert_called_with("/nas", False, ["A"], names=[])
        self.tab._fill_projects.assert_called_with(["P"], [])


@unittest.skipUnless(HAVE_GTK, "braucht PyGObject (GTK 3) und einen Bildschirm")
class EntryChooserReadingTest(unittest.TestCase):
    def test_reading_keeps_saved_selection_without_missing_mark(self):
        changes = []
        chooser = automation_tab.SoftwareEntryChooser(on_change=lambda: changes.append(1))
        chooser.load("/nas", False, ["A", "B"], reading=True)
        self.assertEqual(sorted(c.get_label() for c in chooser.checks.values()), ["A", "B"])
        self.assertEqual(chooser.selection(), (True, ["A", "B"]))
        self.assertEqual(changes, [])

    def test_loaded_marks_missing(self):
        chooser = automation_tab.SoftwareEntryChooser(on_change=lambda: None)
        chooser.load("/nas", False, ["A", "Z"], names=["A", "B"])
        self.assertEqual(chooser.checks["Z"].get_label(), "Z (fehlt auf dem NAS)")
        self.assertEqual(chooser.selection(), (True, ["A", "Z"]))


if __name__ == "__main__":
    unittest.main()
