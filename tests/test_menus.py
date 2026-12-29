"""Menüs des Hauptfensters: Aktionsgruppen, Freigaberegeln, Gerätesuche, Reiter – ohne GTK."""

import unittest
from collections import Counter

from okula_recovery import menus

# Alle Aktionen, die früher als Knopf unter der Geräteliste oder im Menü „Tools“ standen
OLD_DEVICE_ACTIONS = ["Disk-Image erstellen …", "Image zurückspielen …", "OS installieren …", "Backup erstellen …",
                      "Backup zurückspielen …", "Ordner senden …", "Windows anpassen …", "Software installieren …",
                      "Inventar neu einlesen", "Neustart in Windows", "Neustart in den Agent", "Herunterfahren"]
OLD_OTHER = ["NAS-Verbindung …", "Einstellungen …", "Agent-USB-Stick erstellen …",
             "Inventar exportieren (CSV/PDF) …", "Einstellungen exportieren …", "Einstellungen importieren …",
             "Beenden", "Gerät öffnen …", "Restore-Stick aus Image …", "ISO hinzufügen …", "Boot-Stick aus ISO …",
             "Netzwerkstart (PXE) …", "Images aktualisieren", "USB klonen …", "USB formatieren …",
             "Neue virtuelle Maschine …", "Software-Bibliothek …", "Projektübersicht …", "Demo-Gerät (Vorführung)",
             "Demo: nächster Auftrag mit Fehler", "Demo-Daten zurücksetzen …", "So funktioniert das Tool",
             "Tastenkürzel", "Über Okula Recovery Tool"]


class GroupsTest(unittest.TestCase):
    def test_groups_in_order(self):
        self.assertEqual([g for g, _ in menus.DEVICE_GROUPS], ["Sichern", "Wiederherstellen", "Einrichten", "Gerät"])
        labels = [[menus.clean(label) for _k, label in entries] for _g, entries in menus.DEVICE_GROUPS]
        self.assertEqual(labels, [
            ["Disk-Image erstellen …", "Backup erstellen …"],
            ["Image zurückspielen …", "Backup zurückspielen …", "OS installieren …"],
            ["Windows anpassen …", "Software installieren …", "Ordner senden …"],
            ["Neustart in Windows", "Neustart in den Agent", "Herunterfahren", "Inventar neu einlesen"]])

    def test_menu_device_is_open_plus_groups(self):
        device = menus.MENU_LABELS["_Gerät"]
        self.assertEqual(device[0], menus.OPEN_LABEL)
        self.assertEqual(device.count(None), len(menus.DEVICE_GROUPS))
        self.assertEqual([x for x in device[1:] if x], list(menus.action_keys()))

    def test_no_action_lost(self):
        everything = [menus.clean(x) for labels in menus.MENU_LABELS.values() for x in labels if x]
        for label in OLD_DEVICE_ACTIONS + OLD_OTHER:
            self.assertIn(label, everything)
        self.assertEqual(list(menus.MENU_LABELS), ["_Datei", "_Gerät", "_Medien", "E_xtras", "_Hilfe"])
        self.assertIn("_Agent-USB-Stick erstellen …", menus.MENU_LABELS["_Medien"])

    def test_mnemonics_unique_per_menu(self):
        def key(label: str) -> str:
            return label[label.index("_") + 1].casefold()
        self.assertEqual(len({key(t) for t in menus.MENU_LABELS}), len(menus.MENU_LABELS))
        for title, labels in menus.MENU_LABELS.items():
            keys = Counter(key(x) for x in labels if x)
            self.assertEqual([k for k, n in keys.items() if n > 1], [], title)
            self.assertTrue(all("_" in x for x in labels if x), title)


class ReasonsTest(unittest.TestCase):
    KEYS = {"open", *menus.action_keys().values()}

    def test_nothing_selected(self):
        reasons = menus.action_reasons(False)
        self.assertEqual(set(reasons), self.KEYS)
        self.assertTrue(all(r == menus.NO_DEVICE for r in reasons.values()))

    def test_not_connected(self):
        reasons = menus.action_reasons(True, reboot_why={"reboot-windows": "nicht verbunden",
                                                         "reboot-agent": "nicht verbunden"})
        self.assertEqual(reasons["open"], "")
        for key in ("image", "backup", "restore", "file_restore", "install", "tweak", "software", "send",
                    "inventory"):
            self.assertEqual(reasons[key], menus.NOT_CONNECTED, key)
        self.assertIn(menus.NOT_CONNECTED, reasons["poweroff"])
        self.assertEqual(reasons["reboot-windows"], "nicht verbunden")

    def test_old_stick(self):
        reasons = menus.action_reasons(True, connected=True, controllable=False)
        self.assertEqual(reasons["image"], menus.OLD_STICK)
        self.assertTrue(reasons["poweroff"])

    def test_ready(self):
        reasons = menus.action_reasons(True, connected=True, controllable=True, reboot_why={})
        self.assertEqual(set(reasons.values()), {""})

    def test_vm_poweroff_without_agent(self):
        """VM: Herunterfahren auch ohne Agent über libvirt (wie früher der Knopf)."""
        reasons = menus.action_reasons(True, vm_stop_ok=True)
        self.assertEqual(reasons["poweroff"], "")
        self.assertEqual(reasons["image"], menus.NOT_CONNECTED)

    def test_every_job_has_tip(self):
        for key in menus.action_keys().values():
            if not key.startswith("reboot-") and key != "poweroff":
                self.assertIn(key, menus.TIPS)


class SearchTest(unittest.TestCase):
    def test_matches(self):
        m = menus.device_matches
        self.assertTrue(m("", "PC-1", None, ""))
        self.assertTrue(m("pc-1", "PC-1", "10.0.0.5", "Windows 11"))
        self.assertTrue(m("10.0.0", "PC-1", "10.0.0.5", "Windows 11"))
        self.assertTrue(m("windows 11", "PC-1", "10.0.0.5", "Windows 11 Pro"))
        self.assertTrue(m("WIN pc", "PC-1", "", "Windows 11"))      # alle Wörter, Gross/Klein egal
        self.assertFalse(m("linux", "PC-1", "10.0.0.5", "Windows 11"))
        self.assertFalse(m("pc-2", "PC-1", None, None))

    def test_folders_with_hits(self):
        self.assertEqual(menus.folders_with_hits(["A/B/C", "D", ""]), {"A", "A/B", "A/B/C", "D", ""})
        self.assertEqual(menus.folders_with_hits([]), set())


class TabsTest(unittest.TestCase):
    def test_tabs(self):
        self.assertEqual(menus.MAIN_TABS, ["Geräte", "Images & OS", "Backups", "NAS-Dateien"])
        self.assertEqual(menus.tab_markup("Images & OS"), "Images &amp; OS")
        markup = menus.tab_markup("Geräte", "18 · 2 verbunden")
        self.assertTrue(markup.startswith("Geräte  <small>"))
        self.assertIn("18 · 2 verbunden", markup)

    def test_last_tab_saved(self):
        import json
        import tempfile
        from pathlib import Path
        from okula_recovery import config
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            self.assertEqual(config.load(path).main_tab, 0)
            cfg = config.Config(main_tab=3)
            config.save(cfg, path)
            self.assertEqual(config.load(path).main_tab, 3)
            for bad in (7, -1, "2", None):
                path.write_text(json.dumps({"main_tab": bad}))
                self.assertEqual(config.load(path).main_tab, 0, bad)


if __name__ == "__main__":
    unittest.main()
