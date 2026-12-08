"""B-032: Zustand des Netzwerkstarts im Hintergrund lesen (okula_recovery.pxestatus) – ohne GTK."""

import ast
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from okula_recovery import pxe, pxestatus

PACKAGE = Path(__file__).resolve().parent.parent / "okula_recovery"


class Fake:
    def __init__(self):
        self.state, self.active = {}, False
        self.started = []          # wartende Hintergrund-Abfragen
        self.changes = 0

    def make(self):
        return pxestatus.NetbootStatus(on_change=self.on_change, read_state=lambda: self.state,
                                       is_active=lambda: self.active, start=self.started.append)

    def on_change(self):
        self.changes += 1

    def run_next(self):
        self.started.pop(0)()


class NetbootStatusTest(unittest.TestCase):
    def test_ready_texts_as_before(self):
        f = Fake()
        st = f.make()
        st.load_now()
        self.assertEqual(st.ready(), (False, "Netzwerkstart ist noch nicht eingerichtet – Zahnrad: Tools → "
                                             "Netzwerkstart (PXE)"))
        f.state = {"server": "10.0.0.1"}
        st.load_now()
        self.assertEqual(st.ready(), (False, "Netzwerkstart ist ausgeschaltet – Zahnrad: Tools → Netzwerkstart (PXE)"))
        f.active = True
        st.load_now()
        self.assertEqual(st.ready(), (True, ""))

    def test_never_two_queries_at_once(self):
        f = Fake()
        st = f.make()
        st.load_now()
        done = []
        st.refresh(then=lambda: done.append(st.active))
        st.refresh()
        st.refresh(then=lambda: done.append("zwei"))
        self.assertEqual(len(f.started), 1)            # nur eine Abfrage läuft
        f.active = True                                # Dienst wurde inzwischen gestartet
        f.run_next()                                   # erste Abfrage fertig → genau eine weitere
        self.assertEqual(len(f.started), 1)
        self.assertEqual(done, [])                     # then wartet auf den frischen Stand
        f.run_next()
        self.assertEqual(f.started, [])
        self.assertEqual(done, [True, "zwei"])
        self.assertEqual(st.queries, 3)                # load_now + 2 (nicht 4)

    def test_on_change_only_when_changed(self):
        f = Fake()
        st = f.make()
        st.load_now()
        st.refresh()
        f.run_next()
        self.assertEqual(f.changes, 0)
        f.state = {"server": "10.0.0.1"}
        st.refresh()
        f.run_next()
        self.assertEqual(f.changes, 1)
        self.assertEqual(st.state, {"server": "10.0.0.1"})

    def test_read_errors_mean_not_ready(self):
        def broken():
            raise OSError("weg")
        st = pxestatus.NetbootStatus(read_state=broken, is_active=broken, start=lambda fn: fn())
        st.load_now()
        self.assertEqual((st.state, st.active, st.loaded), ({}, False, True))
        st.refresh()
        self.assertFalse(st.ready()[0])

    def test_poll_keeps_timer(self):
        st = pxestatus.NetbootStatus(read_state=dict, is_active=lambda: False, start=lambda fn: fn())
        self.assertTrue(st.poll())

    def test_failing_then_does_not_stop_others(self):
        st = pxestatus.NetbootStatus(read_state=dict, is_active=lambda: False, start=lambda fn: fn())
        seen = []

        def bad():
            raise RuntimeError("kaputt")

        with mock.patch("sys.excepthook") as hook:
            st._then = [bad, lambda: seen.append(1)]
            st.refresh()
        self.assertEqual(seen, [1])
        hook.assert_called_once()


class IsActiveTest(unittest.TestCase):
    def test_timeout_means_inactive(self):
        with mock.patch.object(pxe.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired(["systemctl"], 10)) as run:
            self.assertFalse(pxe.is_active())
        self.assertEqual(run.call_args.kwargs.get("timeout"), 10)

    def test_missing_systemctl_means_inactive(self):
        with mock.patch.object(pxe.subprocess, "run", side_effect=FileNotFoundError("systemctl")):
            self.assertFalse(pxe.is_active())


class MainThreadTest(unittest.TestCase):
    def test_gui_modules_do_not_query_pxe_directly(self):
        """Oberfläche fragt den Netzwerkstart nur über NetbootStatus ab (kein systemctl im GTK-Hauptthread)."""
        problems = []
        for name in ("ui.py", "pxe_dialog.py", "device_window.py", "vm_dialogs.py", "automation_tab.py"):
            path = PACKAGE / name
            if not path.exists():
                continue
            for node in ast.walk(ast.parse(path.read_text())):
                if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "pxe"
                        and node.attr in ("is_active", "read_state")):
                    problems.append(f"{name}:{node.lineno} pxe.{node.attr}")
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
