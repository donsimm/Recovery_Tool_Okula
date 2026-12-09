"""Kleine Korrekturen der Oberfläche (Startdialog Schlüssel, Dateien ziehen, Verlauf bei Fehler) – ohne GTK.

Die Funktionen stehen in ui.py (braucht GTK); geprüft wird der Quelltext bzw. die Funktion allein, mit Attrappen."""

import ast
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from okula_recovery import agentclient, jobs

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "okula_recovery" / "ui.py"
SRC = UI.read_text(encoding="utf-8")


def ui_function(name: str) -> str:
    for node in ast.walk(ast.parse(SRC)):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(SRC, node)
    raise AssertionError(f"{name} fehlt in ui.py")


def load_function(name: str, **namespace):
    """Modul-Funktion aus ui.py allein ausführen (Abhängigkeiten als Attrappen im Namensraum)."""
    ns = dict(namespace)
    exec(compile("from __future__ import annotations\n" + ui_function(name), str(UI), "exec"), ns)
    return ns[name]


class KeyProblemTest(unittest.TestCase):
    def test_broken_key_file_gives_message_not_new_key(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agent.key"
            path.write_text("kaputt\n")
            key_problem = load_function("key_problem", agentclient=agentclient)
            with mock.patch.object(agentclient, "key_path", lambda: path):
                text = key_problem()
            self.assertIn("leer oder ungültig", text)
            self.assertEqual(path.read_text(), "kaputt\n")          # nicht still ersetzt

    def test_missing_key_is_created(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "agent.key"
            key_problem = load_function("key_problem", agentclient=agentclient)
            with mock.patch.object(agentclient, "key_path", lambda: path):
                self.assertEqual(key_problem(), "")
            self.assertTrue(path.exists())

    def test_oserror_gives_message(self):
        def fail():
            raise PermissionError(13, "Keine Berechtigung")
        key_problem = load_function("key_problem", agentclient=agentclient)
        self.assertIn("nicht anlegbar: Keine Berechtigung", key_problem(fail))

    def test_activate_shows_dialog_before_main_window(self):
        body = ui_function("do_activate")
        self.assertIn("key_problem()", body)
        self.assertLess(body.index("key_problem()"), body.index("MainWindow(self)"))
        self.assertIn("Gtk.MessageDialog", body)


class LocalFilesTest(unittest.TestCase):
    def test_bad_uri_skipped(self):
        class GLibError(Exception):
            pass

        def from_uri(uri):
            if uri.startswith("file://host/"):
                raise GLibError("nicht lokal")
            return uri[len("file://"):], None

        glib = types.SimpleNamespace(Error=GLibError, filename_from_uri=from_uri)
        local_files = load_function("local_files", GLib=glib)
        self.assertEqual(local_files(["file:///a.iso", "file://host/b.iso", "smb://x/c.iso", "file:///d"]),
                         ["/a.iso", "/d"])
        self.assertEqual(local_files(None), [])

    def test_drag_finish_always(self):
        body = ui_function("_on_files_dropped")
        self.assertIn("finally:", body)
        self.assertLess(body.index("finally:"), body.index("Gtk.drag_finish"))
        self.assertNotIn("GLib.filename_from_uri", ui_function("_drop_files"))


class SmallUiFixesTest(unittest.TestCase):
    def test_wake_sends_before_request(self):
        body = ui_function("wake_device")
        self.assertLess(body.index("wol.wake(macs)"), body.index("self.request_agent(dev, True)"))

    def test_restart_stops_demo_before_execve(self):
        body = ui_function("restart")
        self.assertLess(body.index("self.set_demo(False)"), body.index("os.execve"))

    def test_vm_power_reboot_branch_gone(self):
        self.assertNotIn("def vm_power(", SRC)
        body = ui_function("vm_shutdown")
        self.assertNotIn("virsh.reboot", body)
        self.assertIn('if action == "poweroff":\n                self.vm_shutdown(dev)', ui_function("power"))

    def test_no_passthrough_and_getattr(self):
        self.assertNotIn("def windows_disk", SRC)
        self.assertNotIn("self.windows_disk(", SRC)
        self.assertNotIn('getattr(self, "_image_tree"', SRC)

    def test_after_job_error_not_hidden_by_cancel(self):
        body = ui_function("_after_job")
        self.assertIn("job.cancel.is_set() and jobs.is_cancel_error(error)", body)
        # Logik dahinter: Fehler vor dem Abbruch bleibt Fehler
        self.assertFalse(jobs.is_cancel_error(agentclient.AgentError("Verbindung zum Agent unterbrochen")))
        self.assertTrue(jobs.is_cancel_error(agentclient.AgentError("abgebrochen")))


if __name__ == "__main__":
    unittest.main()
