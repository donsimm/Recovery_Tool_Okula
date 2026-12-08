"""Ä-048 Teil 1, Abschnitt B (R-win 5, 6) – Software-Skript. R-win 1–4 sind mit B-028 erledigt
(Tests in test_wininstall.py, test_software.py, test_wintweaks.py)."""

import unittest
from pathlib import Path

from okula_recovery import software
from tests.test_software import NSIS, Library


class ExitCodeTest(unittest.TestCase):
    """R-win 5: Erfolgs-Rückgabewerte als Int32 (wie Process.ExitCode in PowerShell)."""

    def test_parse_normalizes(self):
        self.assertEqual(software.parse_exit_codes("0, 3221225477"), [0, -1073741819])
        self.assertEqual(software.parse_exit_codes("4294967295"), [-1])
        self.assertEqual(software.parse_exit_codes("2147483647, -2147483648"), [2147483647, -2147483648])
        self.assertEqual(software.parse_exit_codes("-1073741819 3221225477"), [-1073741819])   # gleich → einmal

    def test_old_entries_read_as_int32(self):
        e = software.Entry("x", False, Path("/nirgends"), 0, meta={"exit_codes": [0, 3221225477, -1073741819]})
        self.assertEqual(e.exit_codes, [0, -1073741819])
        self.assertEqual(software.Entry("y", False, Path("/nirgends"), 0, meta={}).exit_codes,
                         list(software.DEFAULT_EXIT_CODES))


class ScriptTest(unittest.TestCase):
    def setUp(self):
        self.l = Library()
        self.addCleanup(self.l.tmp.cleanup)
        self.l.load("vlc-3.0.24-win64.exe", NSIS)
        software.update(self.l.root, "vlc-3.0.24", exit_codes="0, 3221225477")
        entries = software.plan(self.l.root, ["vlc-3.0.24"]).entries
        self.script = software.build_script(entries, "PC-1", created=0)

    def test_int32_in_script(self):
        self.assertIn("Ok = @(0, -1073741819)", self.script)

    def test_timeout_kills_process_tree(self):
        """R-win 6: bei Zeitüberschreitung den ganzen Prozessbaum beenden (taskkill /T /F), dann erst Fehler."""
        s = self.script
        wait = s.index("if (-not $proc.WaitForExit($limit * 60000)) {")
        block = s[wait:s.index("throw (", wait)]
        self.assertIn("System32\\taskkill.exe", block)
        self.assertIn("& $kill /T /F /PID $proc.Id", block)
        self.assertLess(block.index("/T /F /PID"), block.index("$proc.Kill()"))   # Kill() nur noch als Rückfall


if __name__ == "__main__":
    unittest.main()
