"""Windows anpassen: Laufwerksbuchstaben nach Volume-Bezeichnung."""

import json
import unittest

from okula_recovery import remotejobs, wintweaks
from okula_recovery.wintweaks import DRIVE_LETTERS, TweakError


class ParseTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(wintweaks.parse_letters("Content=D\n\n  Daten = e: \n"), [("Content", "D"), ("Daten", "E")])

    def test_label_with_equals_sign(self):
        self.assertEqual(wintweaks.parse_letters("A=B=Z"), [("A=B", "Z")])

    def test_errors(self):
        for text in ("", "  \n", "Content", "=D", "Content=C", "Content=A", "Content=DE", "Content=1", "Content=",
                     "A=D\nB=D", "A=D\na=E", "x" * 33 + "=D", "A\tB=D"):
            with self.subTest(text=text), self.assertRaises(TweakError):
                wintweaks.parse_letters(text)

    def test_check(self):
        self.assertIsNone(wintweaks.check({DRIVE_LETTERS}, letters="Content=D"))
        self.assertIn("mehrfach", wintweaks.check({DRIVE_LETTERS}, letters="A=D\nB=D"))
        self.assertIn("mindestens eine Zeile", wintweaks.check({DRIVE_LETTERS}))
        self.assertIsNone(wintweaks.check({"hibernate_off"}, letters="Unsinn"))


class ChoiceTest(unittest.TestCase):
    def test_saved_and_loaded(self):
        c = wintweaks.choice("Clean", {DRIVE_LETTERS, "hibernate_off"}, " Content = d \n")
        self.assertEqual(c["letters"], "Content=D")
        loaded = wintweaks.clean_choice(json.loads(json.dumps(c)))
        self.assertEqual(loaded, c)
        self.assertIn(DRIVE_LETTERS, loaded["keys"])

    def test_old_choice_without_letters_is_off(self):
        old = {"template": "Clean", "keys": [DRIVE_LETTERS, "hibernate_off"], "stand": wintweaks.CHOICE_STAND}
        c = wintweaks.clean_choice(old)
        self.assertNotIn(DRIVE_LETTERS, c["keys"])
        self.assertNotIn("letters", c)
        self.assertIsNone(wintweaks.clean_choice({"template": "", "keys": [DRIVE_LETTERS], "letters": "Content=C"}))
        self.assertIsNone(wintweaks.clean_choice({"template": "", "keys": [DRIVE_LETTERS], "letters": 5}))

    def test_letters_without_option_are_dropped(self):
        self.assertNotIn("letters", wintweaks.choice(wintweaks.NO_TEMPLATE, {"hibernate_off"}, "Content=D"))

    def test_describe(self):
        lines = wintweaks.describe_lines({DRIVE_LETTERS}, letters="Content=D\nDaten=E")
        self.assertIn("Laufwerksbuchstaben zuordnen (Content=D, Daten=E)", lines[0])

    def test_remote(self):
        c = remotejobs.tweak_choice({"options": DRIVE_LETTERS, "letters": "Content=D, Daten=E"})
        self.assertEqual(c["letters"], "Content=D\nDaten=E")
        with self.assertRaises(remotejobs.ParamError):
            remotejobs.tweak_choice({"options": DRIVE_LETTERS})


class ScriptTest(unittest.TestCase):
    def test_steps_and_quoting(self):
        letters = "Content=D\nMein ‘Archiv’ & 'Daten' $x=E"
        script = wintweaks.build_script({DRIVE_LETTERS}, letters=letters, created=0)
        self.assertIn("function Set-OkulaDriveLetter", script)
        self.assertIn("Set-OkulaDriveLetter 'Content' 'D'", script)
        self.assertIn("Set-OkulaDriveLetter 'Mein ‘‘Archiv’’ & ''Daten'' $x' 'E'", script)
        self.assertIn("Invoke-OkulaStep 'Laufwerksbuchstaben zuordnen: Content → D:'", script)
        self.assertEqual(script.count("Set-OkulaDriveLetter '"), 2)
        self.assertIn("68..90", script)
        for part in ("Get-Volume", "MountedDevices", "Set-Partition -NewDriveLetter", "Win32_Volume",
                     "Remove-ItemProperty", "Hinweis: kein Volume"):
            self.assertIn(part, script)

    def test_choice_script(self):
        c = wintweaks.choice(wintweaks.NO_TEMPLATE, {DRIVE_LETTERS}, "Content=D")
        self.assertIn("Set-OkulaDriveLetter 'Content' 'D'", wintweaks.choice_script(c, created=0))

    def test_no_entry_no_step(self):
        script = wintweaks.build_script({"hibernate_off"}, letters="Content=D", created=0)
        self.assertNotIn("Set-OkulaDriveLetter", script)
        with self.assertRaises(TweakError):
            wintweaks.build_script({DRIVE_LETTERS}, created=0)


if __name__ == "__main__":
    unittest.main()
