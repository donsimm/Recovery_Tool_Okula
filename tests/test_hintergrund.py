"""Ä-048 (R-ui 2 und 4): NAS-Zustand im Zwischenspeicher, Laufnummer verwirft ältere Ergebnisse – ohne GTK."""

import ast
import json
import tempfile
import unittest
from pathlib import Path

from okula_recovery import hintergrund, nas

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "okula_recovery" / "ui.py"


def ui_function(name: str) -> str:
    src = UI.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise AssertionError(f"{name} fehlt in ui.py")


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


class NasMountTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.m = hintergrund.NasMount(self.clock)

    def test_root_only_after_ok(self):
        self.assertIsNone(self.m.root)                      # vor der ersten Abfrage: nicht verbunden
        self.assertTrue(self.m.begin())
        self.assertFalse(self.m.apply("ok", "/mnt/nas"))
        self.assertEqual(self.m.root, "/mnt/nas")
        for state in ("fail", "unconfigured"):
            self.assertTrue(self.m.begin())
            self.m.apply(state, "/mnt/nas")
            self.assertIsNone(self.m.root)

    def test_no_second_query_while_running_but_one_afterwards(self):
        self.assertTrue(self.m.begin())
        self.assertFalse(self.m.begin())                    # läuft schon
        self.assertFalse(self.m.begin())
        self.assertTrue(self.m.apply("ok", "/mnt/nas"))     # Anfrage dazwischen → genau einmal nachfragen
        self.assertTrue(self.m.begin())
        self.assertFalse(self.m.apply("ok", "/mnt/nas"))

    def test_hanging_query_gives_up(self):
        self.m.begin()
        self.m.apply("ok", "/mnt/nas")
        self.m.begin()                                       # CIFS hängt: Abfrage kommt nicht zurück
        self.clock.t += 10
        self.assertFalse(self.m.hanging)
        self.assertFalse(self.m.give_up())
        self.assertEqual(self.m.root, "/mnt/nas")
        self.clock.t += hintergrund.HANG_SECONDS
        self.assertTrue(self.m.hanging)
        self.assertTrue(self.m.give_up())                    # Wechsel → Anzeige „nicht verbunden“
        self.assertIsNone(self.m.root)
        self.assertFalse(self.m.give_up())                   # nur einmal melden
        self.assertFalse(self.m.begin())                     # keine zweite hängende Abfrage
        self.m.apply("ok", "/mnt/nas")                       # Abfrage kommt doch noch zurück
        self.assertEqual(self.m.root, "/mnt/nas")
        self.assertFalse(self.m.hanging)


class LaufnummerTest(unittest.TestCase):
    def test_older_result_discarded(self):
        lauf = hintergrund.Laufnummer()
        got = []
        first = lauf.guard(got.append)
        second = lauf.guard(got.append)
        second("neu")                 # neuerer Lauf kommt zuerst an
        first("alt")                  # langsamer alter Scan kommt danach – verworfen
        self.assertEqual(got, ["neu"])

    def test_latest_result_used_even_if_older_arrives_first(self):
        lauf = hintergrund.Laufnummer()
        got = []
        first = lauf.guard(got.append)
        second = lauf.guard(got.append)
        first("alt")
        second("neu")
        self.assertEqual(got, ["neu"])

    def test_current(self):
        lauf = hintergrund.Laufnummer()
        n = lauf.next()
        self.assertTrue(lauf.current(n))
        lauf.next()
        self.assertFalse(lauf.current(n))


class ImageSourceTest(unittest.TestCase):
    def test_reads_source_or_empty(self):
        with tempfile.TemporaryDirectory() as d:
            img = Path(d)
            self.assertEqual(hintergrund.image_source(img), {})              # keine Metadaten
            (img / nas.OKULA_META).write_text("kaputt")
            self.assertEqual(hintergrund.image_source(img), {})
            (img / nas.OKULA_META).write_text(json.dumps({"source": "x"}))
            self.assertEqual(hintergrund.image_source(img), {})
            (img / nas.OKULA_META).write_text(json.dumps({"source": {"device_id": "d1"}}))
            self.assertEqual(hintergrund.image_source(img), {"device_id": "d1"})


class UiUsesCacheTest(unittest.TestCase):
    """Die Oberfläche greift im Hauptthread nicht mehr direkt aufs NAS zu (Quelltext-Prüfung, GTK fehlt)."""

    def test_nas_root_reads_cache(self):
        body = ui_function("_nas_root")
        self.assertIn("self.nas_mount.root", body)
        self.assertNotIn("ismount", body)
        self.assertNotIn("os.path.ismount", UI.read_text(encoding="utf-8"))

    def test_no_file_reads_in_main_thread(self):
        src = UI.read_text(encoding="utf-8")
        self.assertNotIn("nas.is_master(", src)
        self.assertNotIn("is_demo_image", src)
        self.assertNotIn("image_source_device", src)
        self.assertIn("run_async(lambda: hintergrund.image_source(path)", ui_function("_check_history"))
        master = ui_function("set_master_image")
        self.assertIn("run_async(lambda: nas.set_master(path, on), done)", master)
        self.assertIn("run_async(lambda: hintergrund.image_source(path), checked)", master)

    def test_refreshes_use_run_numbers(self):
        self.assertIn("self._images_run.guard(self._on_images)", ui_function("refresh_images"))
        self.assertIn("self._folder_run.guard(", ui_function("open_folder"))

    def test_send_folders_catches_oserror(self):
        """Ä-048 Teil 3: ensure im Hintergrund, Fehler (OSError) als Meldung."""
        body = ui_function("on_send_folders")
        start = body.index("def ensured")
        self.assertIn("isinstance(result, Exception)", body[start:start + 200])
        self.assertIn("confirm_error(parent", body[start:start + 300])
        self.assertIn("run_async(lambda: distribute.ensure(root), ensured)", body)


if __name__ == "__main__":
    unittest.main()
