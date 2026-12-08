"""Ä-048 Teil 3: Programme der Software-Bibliothek, die ein laufender Auftrag überträgt, lassen sich nicht löschen,
umbenennen oder ersetzen (wie B-026 bei Images) – ohne GTK."""

import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import agentclient, automation, jobs, software
from tests.test_software import NSIS, Library

DEVICE = "PC-Meier"


def wait_done(job: jobs.Job) -> None:
    for _ in range(500):
        if not job.running:
            return
        threading.Event().wait(0.01)
    raise AssertionError("Auftrag endet nicht")


def wait_until(cond) -> None:
    for _ in range(500):
        if cond():
            return
        threading.Event().wait(0.01)
    raise AssertionError("Bedingung nicht erreicht")


class SoftwareLockTest(unittest.TestCase):
    def setUp(self):
        self.l = Library()
        self.addCleanup(self.l.tmp.cleanup)
        self.root = str(self.l.root)
        self.entry = self.l.load("vlc-3.0.24-win64.exe", NSIS)
        self.other = self.l.load("tool-1.0.exe", NSIS + b"anders")
        self.jm = jobs.JobManager()
        self.busy = jobs.busy_check(self.jm, lambda dev_id: DEVICE if dev_id == "dev1" else "")
        self.release = threading.Event()
        self.sent = []

        def fake_software(ip, key, disk, names, files, size, script, progress, cancel, port):
            self.sent.append(list(names))
            self.release.wait(5)
            return {"part": "C:", "files": len(files)}

        patcher = mock.patch.object(agentclient, "software", fake_software)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.release.set)

    def start_software(self, names=None) -> jobs.Job:
        """Software installieren (Ä-044) – überträgt, bis release gesetzt wird."""
        work = jobs.software_work("10.0.0.1", b"k" * 32, 47812, "/dev/sda", self.root,
                                  names or [self.entry.name], DEVICE, lambda job, text, error: None)
        job = self.jm.start("dev1", "software", "/dev/sda", f"Software installieren ({DEVICE})", work)
        wait_until(lambda: self.sent)
        return job

    def test_blocked_while_transferring_then_free(self):
        job = self.start_software()
        path = self.l.lib / self.entry.name
        self.assertIs(self.jm.in_use(path), job)
        self.assertIs(self.jm.in_use(path / "vlc-3.0.24-win64.exe"), job)      # Datei im Eintrag (Reiter Dateien)
        self.assertIs(self.jm.in_use(self.l.lib), job)                          # Ordner Software-Bibliothek
        self.assertIsNone(self.jm.in_use(self.l.lib / self.other.name))         # anderes Programm frei

        with self.assertRaises(software.BusyError) as ctx:
            software.delete(self.root, self.entry.name, self.busy, self.entry.label)
        self.assertEqual(str(ctx.exception),
                         f"„{self.entry.label}“ wird gerade von „Software installieren ({DEVICE})“ auf „{DEVICE}“ "
                         "verwendet – erst nach Ende löschen oder ändern.")
        self.assertTrue(path.is_dir())                                          # nichts gelöscht
        with self.assertRaises(software.BusyError):                             # umbenennen
            software.update(self.root, self.entry.name, program="VLC neu", busy=self.busy)
        with self.assertRaises(software.BusyError):                             # Installer/Parameter ersetzen
            software.update(self.root, self.entry.name, args="/S /x", busy=self.busy)
        with self.assertRaises(software.BusyError):
            software.redetect(self.root, self.entry.name, overwrite_edited=True, busy=self.busy)
        self.assertEqual(software.find(software.scan(self.root), self.entry.name).program, self.entry.program)
        # Info ändert nichts an der Übertragung – bleibt möglich
        self.assertEqual(software.update(self.root, self.entry.name, info="Lizenz im Tresor", busy=self.busy).info,
                         "Lizenz im Tresor")
        software.delete(self.root, self.other.name, self.busy)                  # anderes Programm: erlaubt

        self.release.set()
        wait_done(job)
        self.assertEqual(job.state, jobs.DONE, job.log)
        self.assertIsNone(self.jm.in_use(path))
        software.update(self.root, self.entry.name, program="VLC neu", busy=self.busy)
        software.delete(self.root, self.entry.name, self.busy)
        self.assertFalse(path.exists())

    def test_without_busy_check_unchanged(self):
        job = self.start_software()
        try:
            software.update(self.root, self.entry.name, args="/S", busy=None)    # z. B. Tests, Skripte
        finally:
            self.release.set()
        wait_done(job)

    def test_message_without_device(self):
        job = jobs.Job(1, "weg", "software", "/dev/sda", "Software installieren")
        self.assertEqual(jobs.busy_message("„VLC“", job, "", "löschen oder ändern"),
                         "„VLC“ wird gerade von „Software installieren“ verwendet – erst nach Ende löschen oder ändern.")

    def test_entry_paths(self):
        lib = software.library_dir(self.root)
        self.assertEqual(software.entry_paths(self.root, ["vlc-3.0.24", "office-16|O365BusinessRetail:Word",
                                                          "", "../x", ".partial", "a/b"]),
                         [lib / "vlc-3.0.24", lib / "office-16"])

    def test_renamed_version_locked_too(self):
        """Gespeicherte Auswahl mit alter Version → neue Version wird übertragen und ist gesperrt."""
        job = self.start_software(["vlc-3.0.23"])
        try:
            self.assertEqual(self.sent, [[self.entry.name]])
            self.assertIs(self.jm.in_use(self.l.lib / self.entry.name), job)
        finally:
            self.release.set()
        wait_done(job)


class RegisteredAtStartTest(unittest.TestCase):
    """Programme sind ab Start des Auftrags gesperrt – auch während vorher noch zurückgespielt wird."""

    def setUp(self):
        self.jm = jobs.JobManager()
        self.release = threading.Event()
        self.addCleanup(self.release.set)

    def test_restore_with_software(self):
        restoring = threading.Event()

        def restore_image(*_a, **_k):
            restoring.set()
            self.release.wait(5)
            raise agentclient.AgentError("Zieldisk weg")

        with mock.patch.object(agentclient, "restore_image", restore_image):
            work = jobs.restore_work("10.0.0.1", b"k" * 32, 47812, "/nas/Archiv/Img", "/dev/sda", None, False,
                                     lambda job, path, error: None,
                                     software={"nas_root": "/nas", "names": ["vlc-3.0.24"], "device": DEVICE})
            job = self.jm.start("dev1", "restore", "/dev/sda", "Zurückspielen", work, source="/nas/Archiv/Img")
            restoring.wait(5)
            self.assertIs(self.jm.in_use(software.library_dir("/nas") / "vlc-3.0.24"), job)
            self.assertIs(self.jm.in_use("/nas/Archiv/Img"), job)                # B-026 unverändert
            self.release.set()
            wait_done(job)
        self.assertEqual(self.jm.busy_paths(), [])

    def test_step_progress_passes_use(self):
        used = []
        step = jobs._StepProgress(SimpleNamespace(use=lambda job, *p: used.append(p)), "Zurückspielen (4/4)")
        step.use("job", "/a", "/b")
        self.assertEqual(used, [("/a", "/b")])

    def test_automation_registers_software(self):
        used = []
        jm = SimpleNamespace(use=lambda job, *p: used.extend(p), log=lambda *a: None, progress=lambda *a, **k: None)
        s = automation.Settings(image="images/fehlt", disk_key="S1", install_software=["vlc-3.0.24"])
        dev = SimpleNamespace(id="dev1", name=DEVICE)
        work = automation.automation_work("10.0.0.1", b"k" * 32, 47812, dev, s, "/nas-gibts-nicht", {})
        with self.assertRaises(automation.AutomationError):
            work(SimpleNamespace(cancel=threading.Event(), phase=""), jm)          # Image fehlt → Abbruch
        self.assertEqual(used, [Path("/nas-gibts-nicht") / software.LIBRARY_DIR / "vlc-3.0.24"])


class LibraryWindowSourceTest(unittest.TestCase):
    """Fenster Software-Bibliothek (GTK fehlt im Test): jeder Weg prüft vor und beim Ändern."""

    def test_all_paths_checked(self):
        import ast
        src = (Path(__file__).resolve().parent.parent / "okula_recovery" / "software_ui.py").read_text("utf-8")
        tree = ast.parse(src)
        funcs = {n.name: ast.get_source_segment(src, n) for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self.assertIn("self._blocked(entry)", funcs["on_delete"])
        self.assertIn("software.delete(self.root, entry.name, self.busy", funcs["on_delete"])
        self.assertIn("self._blocked(entry)", funcs["on_redetect"])
        self.assertIn("busy=self.busy", funcs["on_redetect"])
        self.assertIn("busy=self.busy", funcs["on_edit"])
        self.assertIn("busy=self.busy", funcs["_save"])
        self.assertIn("jobs.busy_check(jm, device_name)", funcs["library_busy"])


if __name__ == "__main__":
    unittest.main()
