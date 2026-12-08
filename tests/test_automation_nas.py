"""Ä-048 Teil 3: NAS-Zugriffe der Automatisierung (Image vorhanden, Master) und das Auflisten im Dialog
„Ordner senden“ laufen im Hintergrund – nie im aufrufenden (GTK-)Thread. Ohne GTK."""

import ast
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import agentclient, automation, config, devices, distribute, jobs, nas
from tests.test_automation import wait_for

ROOT = Path(__file__).resolve().parent.parent


def function_source(module: str, name: str) -> str:
    path = ROOT / "okula_recovery" / module
    src = path.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name:
            return ast.get_source_segment(src, node)
    raise AssertionError(f"{name} fehlt in {module}")


class FakeNas:
    """Ersatz für automation.nas_problems: merkt sich den Thread jedes Aufrufs, hängt bis release."""

    def __init__(self, found=None):
        self.threads = []
        self.release = threading.Event()
        self.found = found or []

    def __call__(self, s, root):
        self.threads.append(threading.current_thread())
        self.release.wait(10)
        return list(self.found)


class EngineNasTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.nas = Path(self.tmp.name) / "nas"
        img = self.nas / "images/Master"
        img.mkdir(parents=True)
        nas.set_master(img, True)
        self.store = devices.DeviceStore(Path(self.tmp.name) / "geraete")
        self.jm = jobs.JobManager()
        self.cfg = config.Config(automation_max=1)
        self.changes = []
        self.engine = automation.Engine(self.store, self.jm, b"k" * 32, lambda: str(self.nas), lambda: self.cfg,
                                        self.changes.append)
        self.started = threading.Event()
        self.counted = []

        def countdown(ip, key, seconds, title, cancel, tick, port):
            self.counted.append(title)
            return "esc"                               # nach dem Countdown nichts weiter ausführen

        for p in (mock.patch.object(agentclient, "countdown", countdown),
                  mock.patch.object(agentclient, "banner", lambda *a, **k: True)):
            p.start()
            self.addCleanup(p.stop)

    def device(self, name="PC-1"):
        dev, _ = self.store.register(f"agent-{name}", "10.0.0.1", "", {"dmi": {"product_uuid": f"uuid-{name}"}},
                                     name)
        dev.automation = automation.Settings(enabled=True, image="images/Master", disk_key="S1").to_dict()
        self.store.save(dev)
        return dev

    def agent(self):
        return SimpleNamespace(ip="10.0.0.1", control_port=47812, mac="")

    def test_consider_never_reads_nas_in_calling_thread(self):
        dev = self.device()
        fake = FakeNas()
        with mock.patch.object(automation, "nas_problems", fake):
            self.assertTrue(self.engine.consider(dev, self.agent()))       # kehrt sofort zurück, NAS „hängt“
            self.assertEqual(self.engine.run(dev.id).phase, "checking")
            self.assertEqual(self.engine.text(dev), automation.CHECKING_TEXT)
            self.assertFalse(self.engine.consider(dev, self.agent()))      # läuft schon – kein zweiter Lauf
            self.assertTrue(wait_for(lambda: fake.threads))
            self.assertNotIn(threading.current_thread(), fake.threads)
            self.assertEqual(self.counted, [])                             # Countdown erst nach der Prüfung
            fake.release.set()
            self.assertTrue(wait_for(lambda: self.counted))
            self.assertTrue(wait_for(lambda: self.engine.run(dev.id).phase == "cancelled"))
        self.assertNotIn(threading.current_thread(), fake.threads)

    def test_missing_image_does_not_start(self):
        dev = self.device()
        fake = FakeNas(["Image nicht gefunden: images/Master"])
        fake.release.set()
        with mock.patch.object(automation, "nas_problems", fake):
            self.assertTrue(self.engine.consider(dev, self.agent()))       # Prüfung läuft im Hintergrund
            self.assertTrue(wait_for(lambda: self.engine.run(dev.id) is None))   # stumm verworfen, wie früher
            self.assertEqual(self.counted, [])
            # Ergebnis zwischengespeichert: kein neuer Lauf, Anzeige „unvollständig“
            self.assertFalse(self.engine.consider(dev, self.agent()))
            self.assertEqual(self.engine.text(dev), "Automatisierung: Einstellungen unvollständig")
            self.assertEqual(self.engine.problems(dev), ["Image nicht gefunden: images/Master"])
        self.assertNotIn(threading.current_thread(), fake.threads)
        self.assertIn(dev.id, self.changes)                                # Anzeige wird aufgefrischt

    def test_text_and_problems_use_cache_only(self):
        dev = self.device()
        fake = FakeNas()
        with mock.patch.object(automation, "nas_problems", fake):
            self.assertEqual(self.engine.text(dev), "Automatisierung ein")      # noch kein Ergebnis: bereit
            self.assertEqual(self.engine.problems(dev), [])
            self.assertTrue(wait_for(lambda: fake.threads))
            self.engine.text(dev)
            self.engine.problems(dev)
            self.assertEqual(len(fake.threads), 1)                         # eine Prüfung zur Zeit
            fake.release.set()
        self.assertNotIn(threading.current_thread(), fake.threads)

    def test_stale_result_rechecked_in_background(self):
        dev = self.device()
        fake = FakeNas(["Image ist nicht (mehr) als Master markiert: images/Master"])
        fake.release.set()
        with mock.patch.object(automation, "nas_problems", fake):
            self.engine.problems(dev)
            self.assertTrue(wait_for(lambda: self.engine.problems(dev)))
            fake.found = []
            self.engine.checks[dev.id].at -= automation.CHECK_AGE + 1      # Ergebnis veraltet
            self.assertFalse(self.engine.consider(dev, self.agent()))      # altes Ergebnis gilt, neue Prüfung läuft
            self.assertTrue(wait_for(lambda: self.engine.problems(dev) == []))
            self.assertTrue(self.engine.consider(dev, self.agent()))
            self.assertTrue(wait_for(lambda: self.counted))
        self.assertNotIn(threading.current_thread(), fake.threads)

    def test_cancel_while_checking(self):
        dev = self.device()
        fake = FakeNas()
        with mock.patch.object(automation, "nas_problems", fake):
            self.assertTrue(self.engine.consider(dev, self.agent()))
            self.engine.cancel(dev.id)
            fake.release.set()
            self.assertTrue(wait_for(lambda: self.engine.run(dev.id).phase == "cancelled"))
        self.assertEqual(self.counted, [])
        self.assertEqual(self.engine.run(dev.id).text, "Automatisierung im Tool abgebrochen")

    def test_unreadable_nas_does_not_start(self):
        dev = self.device()

        def broken(s, root):
            raise OSError(112, "Host is down")

        with mock.patch.object(automation, "nas_problems", broken):
            self.assertTrue(self.engine.consider(dev, self.agent()))
            self.assertTrue(wait_for(lambda: self.engine.run(dev.id) is None))
            self.assertTrue(self.engine.problems(dev)[0].startswith("Image auf dem NAS nicht lesbar"))

    def test_real_check_and_problems_split(self):
        s = automation.Settings(image="images/Master", disk_key="S1")
        self.assertEqual(automation.nas_problems(s, str(self.nas)), [])
        self.assertEqual(automation.nas_problems(automation.Settings(image="images/Weg"), str(self.nas)),
                         ["Image nicht gefunden: images/Weg"])
        # found: kein Zugriff aufs NAS, das übergebene Ergebnis gilt
        with mock.patch.object(automation, "nas_problems", side_effect=AssertionError("NAS gelesen")):
            self.assertEqual(automation.problems(automation.Settings(image="images/Weg", disk_key="S1"),
                                                 str(self.nas), []), [])
            self.assertEqual(automation.problems(automation.Settings(image="../x"), str(self.nas), []),
                             ["Ungültiger Image-Pfad: ../x", "Keine Zieldisk gewählt"])


class ListingTest(unittest.TestCase):
    def test_listing_creates_and_reads(self):
        with tempfile.TemporaryDirectory() as d:
            base = distribute.ensure(d)
            (base / "Software" / "Browser").mkdir()
            (base / "Software" / "readme.txt").write_text("x")
            (base / "Content" / "Projekt B").mkdir()
            (base / "Content" / "projekt a").mkdir()
            got = distribute.listing(d)
            self.assertEqual(got.software, ["Browser", "readme.txt"])
            self.assertEqual(got.projects, ["projekt a", "Projekt B"])
        with tempfile.TemporaryDirectory() as d:
            got = distribute.listing(d)                       # legt die Ordner an
            self.assertEqual((got.software, got.projects), ([], []))
            self.assertTrue((Path(d) / distribute.DIST_DIR / distribute.TESTFILES).is_dir())

    def test_listing_error_goes_to_caller(self):
        with tempfile.TemporaryDirectory() as d:
            blocker = Path(d) / "datei"
            blocker.write_text("kein Ordner")
            with self.assertRaises(OSError):
                distribute.listing(blocker)


class SourceTest(unittest.TestCase):
    """Oberfläche (GTK fehlt im Test): Auflisten im Hintergrund, keine NAS-Funktion im Hauptthread."""

    def test_send_folders_dialog_lists_in_background(self):
        body = function_source("automation_tab.py", "SendFoldersDialog")
        self.assertIn("run_async(lambda: distribute.listing(nas_root), self._listed)", body)
        self.assertNotIn("distribute.projects(", body)
        self.assertNotIn("distribute.software_entries(", body)
        self.assertIn("READING", body)
        self.assertIn("confirm_error(self", body)

    def test_send_folders_no_ensure_in_main_thread(self):
        body = function_source("ui.py", "on_send_folders")
        self.assertIn("run_async(lambda: distribute.ensure(root), ensured)", body)
        self.assertEqual(body.count("distribute.ensure("), 1)

    def test_ui_uses_engine_problems(self):
        for module, name in (("automation_tab.py", "refresh"), ("automation_tab.py", "_changed"),
                             ("ui.py", "_on_auto_toggled")):
            body = function_source(module, name)
            self.assertNotIn("automation.problems(", body.replace("self.main.automation.problems(", "")
                             .replace("self.automation.problems(", ""), f"{module}:{name}")


if __name__ == "__main__":
    unittest.main()
