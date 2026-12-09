import unittest
from datetime import datetime

from okula_recovery import fmt, helpsearch


class SizeTest(unittest.TestCase):
    def test_none_and_zero(self):
        self.assertEqual(fmt.size(None), "0 B")
        self.assertEqual(fmt.size(0), "0 B")

    def test_units_decimal(self):
        self.assertEqual(fmt.size(512), "512 B")
        self.assertEqual(fmt.size(1500), "1.5 kB")
        self.assertEqual(fmt.size(12_300_000), "12.3 MB")
        self.assertEqual(fmt.size(12_340_000_000), "12.3 GB")
        self.assertEqual(fmt.size(3_200_000_000_000), "3.2 TB")

    def test_gb_tb_boundary(self):
        self.assertEqual(fmt.size(999 * 1000**3), "999.0 GB")
        self.assertEqual(fmt.size(1000 * 1000**3), "1.0 TB")
        # Würde auf „1000.0 GB“ runden – dann lieber schon TB
        self.assertEqual(fmt.size(999_960_000_000), "1.0 TB")
        self.assertEqual(fmt.size(1234 * 1000**4), "1234.0 TB")


class DateTest(unittest.TestCase):
    def test_date_time(self):
        dt = datetime(2026, 12, 9, 7, 5)
        self.assertEqual(fmt.date_time(dt), "09.12.2026 07:05")
        self.assertEqual(fmt.date(dt), "09.12.2026")
        self.assertEqual(fmt.date_time(None), "")
        self.assertEqual(fmt.date(None), "")

    def test_short_time_from_iso(self):
        self.assertEqual(fmt.short_time("2026-12-09T14:30:12"), "09.12.2026 14:30")
        self.assertEqual(fmt.short_date("2026-12-09"), "09.12.2026")
        for bad in ("", None, "gestern"):
            self.assertEqual(fmt.short_time(bad), "")
            self.assertEqual(fmt.short_date(bad), "")


class HelpSearchFoldTest(unittest.TestCase):
    def test_casefold(self):
        # casefold statt lower: „ß“ in der Suche findet „ss“ im Text
        self.assertEqual(helpsearch.find("Grösse STRAßE", [("Grösse", "Strasse"), ("Andere", "Text")]), ["Grösse"])


if __name__ == "__main__":
    unittest.main()
