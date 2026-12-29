"""Reiter Übersicht: Zeilen ohne GTK und PDF-Datenblatt (Gerätename, Seriennummer, Schlüssel nur maskiert)."""

import importlib.util
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from okula_recovery import devices, hwreport, overview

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


class CardsTest(unittest.TestCase):
    def labels(self, dev, **kw):
        cards = overview.overview_cards(dev, **kw)
        return cards, [(card, label) for card, rows in cards for label, _text in rows]

    def test_every_row_in_exactly_one_card(self):
        dev = sample(vm={"name": "vm", "twin_of": "d0"})
        dev.inventory["batteries"] = [{"name": "BAT0", "model": "DELL 1", "health_percent": 91}]
        cards, placed = self.labels(dev, twin_name="Original")
        self.assertEqual([c for c, _r in cards], [overview.CARD_DEVICE, overview.CARD_WINDOWS,
                                                   overview.CARD_STATE, overview.CARD_NETWORK])
        names = [label for _c, label in placed]
        for label, _text in overview.overview_rows(dev, twin_name="Original"):
            self.assertEqual(names.count(label), 1, label)
        where = dict((label, card) for card, label in placed)
        self.assertEqual(where["Akku BAT0"], overview.CARD_DEVICE)
        self.assertEqual(where["Windows-Schlüssel"], overview.CARD_WINDOWS)
        self.assertEqual(where["TPM / Start"], overview.CARD_WINDOWS)
        self.assertEqual(where["Geräte-ID"], overview.CARD_NETWORK)
        self.assertEqual(where["Letzter Test"], overview.CARD_STATE)

    def test_order_inside_cards(self):
        cards = dict(overview.overview_cards(sample()))
        self.assertEqual([k for k, _v in cards[overview.CARD_WINDOWS]],
                         ["Betriebssystem", "Computername", "Windows-Schlüssel", "Windows 11", "TPM / Start"])
        self.assertEqual(cards[overview.CARD_DEVICE][0][0], "Hersteller")
        self.assertEqual(cards[overview.CARD_DEVICE][-1][0], "Garantie bis")
        self.assertEqual(cards[overview.CARD_NETWORK][0][0], "Netzwerk")
        self.assertNotIn(KEY, dict(cards[overview.CARD_WINDOWS])["Windows-Schlüssel"])

    def test_unknown_label_lands_in_device_card(self):
        rows = overview.overview_rows(sample()) + [("Neues Feld", "x")]
        with mock.patch.object(overview, "overview_rows", return_value=rows):
            cards = dict(overview.overview_cards(sample()))
        self.assertIn(("Neues Feld", "x"), cards[overview.CARD_DEVICE])

    def test_last_test(self):
        dev = sample()
        self.assertEqual(overview.last_test(dev), ("kein Test gespeichert", hwreport.SKIP))
        dev.hwtests = [{"finished": "2026-04-13T10:00:00", "results": [
            {"title": "Arbeitsspeicher", "status": "ok"}, {"title": "CPU unter Last", "status": "fail"}]},
            {"finished": "2026-01-01T10:00:00", "results": [{"title": "Akku", "status": "ok"}]}]
        self.assertEqual(overview.last_test(dev), ("✖ Fehler – CPU unter Last (13.04.2026)", hwreport.FAIL))
        dev.hwtests = dev.hwtests[1:]
        self.assertEqual(overview.last_test(dev), ("✓ in Ordnung (01.01.2026)", hwreport.OK))

    def test_smart_summary_worst_first(self):
        def inv(*disks):
            return {"disks": [{"name": n, "smart": sm} for n, sm in disks]}
        self.assertEqual(overview.smart_summary(inv(("a", {"passed": True, "temperature": 24}))),
                         ("✓ SMART OK · 24 °C", hwreport.OK))
        text, st = overview.smart_summary(inv(("a", {"passed": True, "temperature": 30}),
                                              ("b", {"passed": False, "temperature": 41})))
        self.assertEqual((text, st), ("✖ SMART-Fehler: b · 41 °C", hwreport.FAIL))
        self.assertEqual(overview.smart_summary(inv(("a", {"passed": True, "temperature": 58})))[1], hwreport.WARN)
        self.assertEqual(overview.smart_summary(inv(("a", {"passed": True, "temperature": 70})))[1], hwreport.FAIL)
        self.assertEqual(overview.smart_summary(inv(("a", {}))), ("SMART unbekannt", hwreport.SKIP))
        self.assertEqual(overview.smart_summary({}), ("keine Disk im Inventar", hwreport.SKIP))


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
    def pdf(self, dev) -> bytes:
        from reportlab import rl_config
        old = rl_config.pageCompression
        rl_config.pageCompression = 0          # Text im PDF lesbar prüfen
        try:
            with tempfile.TemporaryDirectory() as tmp:
                return overview.write_pdf(Path(tmp) / "x.pdf", dev, overview.sheet_rows(dev)).read_bytes()
        finally:
            rl_config.pageCompression = old

    def test_notes_and_hwtests(self):
        new = {"level": "quick", "started": "2026-12-10T09:00:00", "finished": "2026-12-10T09:05:00",
               "results": [{"title": "Akku", "status": "warn", "summary": "Zustand 61 %",
                            "details": ["Kapazitaet 30 Wh"]},
                           {"title": "SMART Disk", "status": "ok", "summary": "bestanden"}]}
        old = {"level": "thorough", "started": "2026-11-03T14:00:00", "finished": "2026-11-03T15:30:00",
               "results": [{"title": "Arbeitsspeicher", "status": "fail", "summary": "Fehler gefunden"}]}
        dev = sample(notes="Kunde Muster\nNetzteil fehlt", hwtests=[new, old])
        data = self.pdf(dev)
        for text in (b"Notizen", b"Kunde Muster", b"Netzteil fehlt", b"Hardwaretests", b"10.12.2026",
                     b"03.11.2026", b"Akku", b"SMART Disk", b"Kapazitaet 30 Wh", b"Hinweise",
                     b"mit Hardwaretests", b"mit Notizen", b"1 OK, 1 Achtung, 0 Fehler"):
            self.assertIn(text, data)
        self.assertNotIn(b"Fehler gefunden", data)          # nur der neueste Test im Detail
        self.assertLess(data.index(b"Hardwaretests"), data.index(b"Kunde Muster"))
        for symbol in ("✔", "⚠", "✖"):
            self.assertNotIn(symbol.encode(), data)

    def test_without_notes_and_hwtests(self):
        data = self.pdf(sample())
        for text in (b"Notizen", b"Hardwaretests", b"Neuester Test"):
            self.assertNotIn(text, data)

    def test_pdf_written(self):
        data = self.pdf(sample())
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertIn(b"Empfang Notebook", data)
        self.assertIn(b"S64DNX0R123456", data)
        self.assertIn(b"7XK2LM3", data)
        self.assertIn(b"Seite 1/1", data)
        self.assertNotIn(KEY.encode(), data)
        self.assertNotIn(b"PQRST", data)


if __name__ == "__main__":
    unittest.main()
