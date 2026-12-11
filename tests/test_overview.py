"""Reiter Übersicht: Zeilen ohne GTK und PDF-Datenblatt (Gerätename, Seriennummer, Schlüssel nur maskiert)."""

import importlib.util
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from okula_recovery import devices, overview

KEY = "ABCDE-FGHIJ-KLMNO-PQRST-VWXYZ"
DISK = {"name": "nvme0n1", "model": "Samsung SSD 980", "serial": "S64DNX0R123456", "size": 512 * 10**9}


def sample(**kw) -> devices.Device:
    inv = {"dmi": {"sys_vendor": "Dell Inc.", "product_name": "Latitude 5520", "product_serial": "7XK2LM3",
                   "product_uuid": "4c4c4544-0058-4b10-8032-b7c04f4c4d33", "chassis": "Notebook"},
           "cpu": {"model": "Intel Core i5-1145G7", "cores": 4, "threads": 8}, "memory": 16 * 1024**3,
           "systems": [{"name": "Windows 11 Pro", "disk": "nvme0n1", "partition": "nvme0n1p3",
                        "hostname": "PC-EMPFANG"}],
           "disks": [DISK, {"name": "sda", "model": "WD Blue", "serial": "WD-ABC987", "size": 10**12}],
           "network": [{"name": "eth0", "mac": "aa:bb:cc:dd:ee:ff"}], "oem_key": KEY}
    return devices.Device(id="d1", key="uuid:x", name=kw.pop("name", "Empfang Notebook"), inventory=inv, **kw)


class RowsTest(unittest.TestCase):
    def test_normal_device(self):
        rows = dict(overview.overview_rows(sample()))
        self.assertEqual(rows["Seriennummer"], "7XK2LM3")
        self.assertEqual(rows["Computername"], "PC-EMPFANG")
        self.assertEqual(rows["Arbeitsspeicher"], "16 GB")
        self.assertIn("4 Kerne / 8 Threads", rows["Prozessor"])
        self.assertIn("eth0: aa:bb:cc:dd:ee:ff", rows["Netzwerk"])
        self.assertNotIn("Virtuelle Maschine", rows)

    def test_old_inventory_without_fields(self):
        dev = devices.Device(id="d2", inventory={})
        rows = dict(overview.overview_rows(dev))
        self.assertEqual(rows["Betriebssystem"], "nicht erkannt")
        self.assertEqual(rows["Prozessor"], "")
        self.assertIn("unbekannt", rows["TPM / Start"])
        self.assertNotIn("Grafikkarte", rows)

    def test_vm_twin(self):
        dev = sample(vm={"name": "vm-empfang", "profile": "win11", "twin_of": "d0"})
        rows = overview.overview_rows(dev, guest_agent=True, twin_name="Original")
        self.assertEqual(rows[0][0], "Virtuelle Maschine")
        self.assertIn("(Profil win11)", rows[0][1])
        self.assertEqual(rows[1], ("Zwilling von", "Original"))
        self.assertEqual(dict(overview.overview_rows(dev))["Zwilling von"], overview.NO_TWIN)

    def test_sheet_rows_key_masked(self):
        rows = dict(overview.sheet_rows(sample()))
        self.assertNotIn(KEY, rows["Windows-Schlüssel"])
        self.assertIn("XXXXX-XXXXX-XXXXX-XXXXX-VWXYZ", rows["Windows-Schlüssel"])
        self.assertEqual(rows["Garantie bis"], "unbekannt")

    def test_disk_rows_protected(self):
        dev = sample(protected_disks=[{"key": devices.disk_key(DISK), "label": "System"}])
        self.assertEqual([r[4] for r in overview.disk_rows(dev)], ["geschützt", ""])

    def test_pdf_text_and_file_name(self):
        self.assertEqual(overview.pdf_text("⚠ kein Treiber"), "Achtung: kein Treiber")
        self.assertEqual(overview.file_name(sample(name="A/B"), datetime(2026, 12, 11)),
                         "Übersicht_A_B_2026-12-11.pdf")


@unittest.skipUnless(importlib.util.find_spec("reportlab"), "braucht python3-reportlab")
class PdfTest(unittest.TestCase):
    def test_pdf_written(self):
        from reportlab import rl_config
        old = rl_config.pageCompression
        rl_config.pageCompression = 0          # Text im PDF lesbar prüfen
        try:
            dev = sample()
            with tempfile.TemporaryDirectory() as tmp:
                path = overview.write_pdf(Path(tmp) / "x.pdf", dev, overview.sheet_rows(dev))
                data = path.read_bytes()
        finally:
            rl_config.pageCompression = old
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertIn(b"Empfang Notebook", data)
        self.assertIn(b"S64DNX0R123456", data)
        self.assertIn(b"7XK2LM3", data)
        self.assertIn(b"Seite 1/1", data)
        self.assertNotIn(KEY.encode(), data)
        self.assertNotIn(b"PQRST", data)


if __name__ == "__main__":
    unittest.main()
