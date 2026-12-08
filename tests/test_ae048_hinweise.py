"""Ä-048 Teil 1, Abschnitt C: B-023 (Startmenü-Hinweis nur ohne wirksames Bereitstellungspaket, Zeile „Vor dem ersten
Start gesetzt“ aus dem PowerShell-Skript) und B-024 (OneDrive: Rückgabewert ≠ 0 prüfen). Nur Skripttext."""

import unittest
from unittest import mock

from okula_recovery import winsetup, wintweaks


def balanced(text: str) -> bool:
    return text.count("{") == text.count("}") and text.count("(") == text.count(")")


class OneDriveTest(unittest.TestCase):
    """B-024: Rückgabewert ≠ 0 → prüfen, ob OneDrive noch installiert ist; ja → Hinweis, nein → ok."""

    def setUp(self):
        self.body = wintweaks.BY_KEY["onedrive"].body

    def test_exit_code_collected(self):
        self.assertIn("if ($p.ExitCode -ne 0) { $codes += $p.ExitCode }", self.body)
        self.assertIn('$notes += "OneDriveSetup /uninstall: $($p.ExitCode)"', self.body)   # Rückgabewert bleibt sichtbar
        self.assertTrue(balanced(self.body))

    def test_still_installed_check(self):
        b = self.body
        check = b[b.index("if ($codes) {"):]
        self.assertIn("HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\OneDriveSetup.exe", check)
        self.assertIn("HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\OneDriveSetup.exe",
                      check)
        self.assertIn("Microsoft OneDrive\\OneDrive.exe", check)
        # je Benutzer (Hive geladen): Uninstall-Eintrag der Installation pro Benutzer
        self.assertIn('"$Root\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\OneDriveSetup.exe"', b)
        self.assertLess(b.index("Invoke-OkulaAllUsers"), b.index("if ($codes) {"))
        # noch da → Hinweis (beginnt mit „Hinweis: “, sonst zählt der Baustein als ok)
        self.assertIn("return ('Hinweis: OneDrive ist noch installiert", check)
        # weg → ok mit Erklärung
        self.assertIn("OneDrive ist danach nicht mehr installiert, Rückgabewert ohne Folgen", check)
        self.assertTrue(b.rstrip().endswith("$text"))

    def test_in_script(self):
        script = wintweaks.build_script({"onedrive"})
        self.assertIn("Invoke-OkulaStep 'OneDrive entfernen'", script)
        self.assertIn("${env:ProgramFiles(x86)}", script)


class StartHintTest(unittest.TestCase):
    """B-023: langer Pro/Home-Hinweis nur, wenn das Bereitstellungspaket nicht gewirkt hat."""

    def test_start_clean_drops_ads_note_with_package(self):
        body = wintweaks.start_clean_body(b"PKG")
        line = "if ($ppkgOk) { $adsNote = '' }"
        self.assertIn(line, body)
        self.assertLess(body.index("$ppkgOk = $true"), body.index(line))
        self.assertLess(body.index(line), body.index("return ("))     # vor allen Rückgaben
        self.assertTrue(balanced(body))

    def test_no_reinstall_knows_package(self):
        planned = wintweaks.no_reinstall_body(True)
        self.assertIn("$ppkgPlanned = $true", planned)
        self.assertNotIn(wintweaks.PPKG_PLANNED_LINE, planned)
        plain = wintweaks.no_reinstall_body(False)
        self.assertIn(wintweaks.PPKG_PLANNED_LINE, plain)
        self.assertIn("Get-ProvisioningPackage -AllInstalledPackages", plain)
        self.assertIn(f"-eq '{wintweaks.START_PPKG_ID.strip('{}')}'", plain)
        # mit Paket kein „Hinweis: “, ohne Paket weiter der Hinweis
        with_pkg = plain[plain.index("elseif ($ppkgThere)"):plain.index("else {")]
        self.assertNotIn("Hinweis", with_pkg)
        self.assertIn("Hinweis: stille Installation aus", plain[plain.index("else {"):])
        self.assertTrue(balanced(plain))

    def test_build_script_passes_package(self):
        keys = {wintweaks.START_CLEAN, wintweaks.NO_REINSTALL}
        with mock.patch.object(wintweaks, "start_pins_ppkg", lambda: b"PKG"):
            script = wintweaks.build_script(keys)
        self.assertIn("$ppkgPlanned = $true", script)
        self.assertIn("$ppkg = 'UEtH'", script)                                    # Base64 von b"PKG"
        with mock.patch.object(wintweaks, "start_pins_ppkg", lambda: None):
            script = wintweaks.build_script(keys)
        self.assertIn("$ppkgPlanned = $false", script)
        self.assertIn(wintweaks.PPKG_LINE, script)
        # ohne Startmenü-Baustein: nie „geplant“
        with mock.patch.object(wintweaks, "start_pins_ppkg", lambda: b"PKG"):
            self.assertIn("$ppkgPlanned = $false", wintweaks.build_script({wintweaks.NO_REINSTALL}))


class SetupLineTest(unittest.TestCase):
    """B-023: Zeile „Vor dem ersten Start gesetzt“ mit Umlauten aus dem PowerShell-Skript, kein toter Verweis."""

    OFFLINE = {"start_pins": wintweaks.start_pins_json(), "widgets": True, "lock_screen_off": True,
               "consumer_off": True}

    def test_cmd_writes_marker_not_log_line(self):
        cmd = winsetup.tweak_offline_cmd(self.OFFLINE)
        self.assertTrue(cmd.isascii())
        self.assertNotIn("Vor dem ersten Start gesetzt", cmd)
        self.assertNotIn("siehe Zeile", cmd)
        marker = f'"%W%:\\ProgramData\\Okula\\{wintweaks.SETUP_MARKER}"'
        lines = cmd.splitlines()
        first = lines.index(f"> {marker} echo build=%TWB%")
        self.assertLess(lines.index('if not "%TWF%"=="0" goto twfehler'), first)   # nur bei Erfolg
        for key in ("widgets", "lock_screen_off", "consumer_off"):
            self.assertIn(f">> {marker} echo {key}=1", lines)
        self.assertIn(f'if "%TWST%"=="1" >> {marker} echo start_pins=1', lines)
        self.assertIn("set TWST=1", lines)
        self.assertLess(lines.index("set TWST=0"), lines.index("set TWST=1"))
        # nur Widgets: keine Zeilen für nicht gewählte Richtlinien
        only = winsetup.tweak_offline_cmd({"widgets": True})
        self.assertIn(f">> {marker} echo widgets=1", only)
        self.assertNotIn("echo consumer_off=1", only)

    def test_script_writes_line_with_umlauts(self):
        script = wintweaks.build_script({"show_ext"})
        head = script[:script.index("----- Windows anpassen (Okula Recovery Tool): Start")]
        reader = head[head.index("$setupMark ="):]
        self.assertIn(f"Join-Path $env:ProgramData 'Okula\\{wintweaks.SETUP_MARKER}'", reader)
        self.assertIn("ConvertFrom-StringData", reader)
        self.assertIn("Remove-Item -LiteralPath $setupMark", reader)
        self.assertIn("'ok      Vor dem ersten Start gesetzt – Setup-Umgebung, Windows-Build {0}: {1}'", reader)
        for key, text in (("widgets", "Widgets aus"), ("lock_screen_off", "kein Sperrbildschirm"),
                          ("consumer_off", "Microsoft-Benutzererfahrungen aus"),
                          ("start_pins", "Startmenü-Richtlinie mit festen Kacheln")):
            self.assertIn(f"if ($set['{key}']) {{ $what += '{text}' }}", reader)
        self.assertNotIn("siehe Zeile", reader)
        self.assertTrue(balanced(reader))
        self.assertNotIn("__SETUPMARK__", script)


if __name__ == "__main__":
    unittest.main()
