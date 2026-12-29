"""Gerätefenster ohne GTK: Reiterzuordnung, Kopf (Plakette, Stand, Kurzdaten) und Hinweisbalken."""

import unittest

from okula_recovery import device_layout as dl

# Inhalte des Gerätefensters vor Ä-062 (12 Reiter) – keiner darf verloren gehen
OLD_CONTENTS = {"jobs", "overview", "disks", "images", "backups", "snapshots", "network", "bios", "hwtest",
                "automation", "history", "notes"}


class TabsTest(unittest.TestCase):
    def keys(self, is_vm):
        return [key for _tab, pages in dl.device_tabs(is_vm) for key, _title in pages]

    def test_six_tabs_in_order(self):
        self.assertEqual([tab for tab, _p in dl.device_tabs(False)],
                         ["Übersicht", "Aufträge & Verlauf", "Images & Backups", "Hardware & BIOS", "Netzwerkstart",
                          "Automatisierung"])

    def test_every_old_content_exactly_once(self):
        vm = self.keys(True)
        self.assertEqual(sorted(vm), sorted(OLD_CONTENTS))
        self.assertEqual(len(vm), len(set(vm)))
        self.assertEqual(sorted(self.keys(False)), sorted(OLD_CONTENTS - {"snapshots"}))

    def test_sub_titles(self):
        tabs = dict(dl.device_tabs(True))
        self.assertEqual([t for _k, t in tabs["Aufträge & Verlauf"]], ["Aufträge", "Verlauf"])
        self.assertEqual([t for _k, t in tabs["Images & Backups"]], ["Images", "Backups", "Snapshots"])
        self.assertEqual([t for _k, t in tabs["Hardware & BIOS"]], ["Hardware-Test", "BIOS"])
        self.assertEqual([t for _k, t in dict(dl.device_tabs(False))["Images & Backups"]], ["Images", "Backups"])

    def test_locate_and_place(self):
        self.assertEqual(dl.locate("jobs", False), (1, "jobs"))
        self.assertEqual(dl.locate("automation", True), (5, "automation"))
        self.assertEqual(dl.locate("bios", False), (3, "bios"))
        with self.assertRaises(KeyError):
            dl.locate("snapshots", False)
        self.assertEqual(dl.place("bios"), "Gerätefenster → Hardware & BIOS → BIOS")
        self.assertEqual(dl.place("network"), "Gerätefenster → Netzwerkstart")
        self.assertEqual(dl.place("disks"), "Gerätefenster → Übersicht")


class HeadTest(unittest.TestCase):
    def test_badge(self):
        self.assertEqual(dl.badge(True), ("● verbunden", dl.GREEN))
        self.assertEqual(dl.badge(False), ("● nicht verbunden", dl.RED))
        self.assertEqual(dl.badge(False, is_vm=True, vm_running=True), ("● VM läuft", dl.GREEN))
        self.assertEqual(dl.badge(False, is_vm=True), ("● VM aus", dl.GREY))
        self.assertEqual(dl.badge(True, is_vm=True), ("● VM läuft", dl.GREEN))

    def test_state_text(self):
        self.assertEqual(dl.state_text("10.0.0.5", "Disk-Image 40 %"), "10.0.0.5 · Disk-Image 40 %")
        self.assertEqual(dl.state_text("10.0.0.5"), "10.0.0.5")
        self.assertEqual(dl.state_text(last_seen=""), "zuletzt verbunden –")
        self.assertTrue(dl.state_text(last_seen="", is_vm=True).startswith("Agent nicht verbunden · "))

    def test_summary_skips_missing_parts(self):
        inv = {"cpu": {"model": "Intel  Core i5-8250U"}, "memory": 16 * 1024**3,
               "disks": [{"size": 512 * 10**9}, {"size": 0}, {"size": 10**12}]}
        text = dl.summary(inv, "Windows 11 Pro", "HP EliteBook")
        parts = text.split(" · ")
        self.assertEqual(parts[:4], ["Windows 11 Pro", "HP EliteBook", "Intel Core i5-8250U", "16 GB RAM"])
        self.assertTrue(parts[4].startswith("Disks "))
        self.assertIn(" + ", parts[4])
        self.assertEqual(dl.summary({}, "", ""), "")
        self.assertEqual(dl.summary({"disks": [{"size": 10**9}]}).split()[0], "Disk")
        self.assertEqual(dl.summary(None, "Linux"), "Linux")


class NoticeTest(unittest.TestCase):
    def test_hidden_when_connected_running_or_demo(self):
        self.assertIsNone(dl.notice(True))
        self.assertIsNone(dl.notice(False, is_vm=True, vm_running=True))
        self.assertIsNone(dl.notice(False, demo=True))

    def test_physical_with_wake_reasons(self):
        text, buttons = dl.notice(False, why_wake="Keine Kabel-Netzwerkkarte bekannt", why_agent="Braucht x")
        self.assertEqual(text, "Gerät ist nicht verbunden. Aufträge brauchen den Agent.")
        self.assertEqual([(k, label, why) for k, label, why, _tip in buttons],
                         [("wake", "Einschalten (Wake-on-LAN)", "Keine Kabel-Netzwerkkarte bekannt"),
                          ("wake-agent", "Einschalten und Agent starten", "Braucht x")])
        _text, buttons = dl.notice(False)
        self.assertTrue(all(not why and tip for _k, _l, why, tip in buttons))

    def test_vm_off(self):
        text, buttons = dl.notice(False, is_vm=True, why_vm_start="libvirt fehlt")
        self.assertEqual(text, "VM ist ausgeschaltet.")
        self.assertEqual([(k, label, why) for k, label, why, _tip in buttons], [("vm-start", "Einschalten", "libvirt fehlt")])


if __name__ == "__main__":
    unittest.main()
