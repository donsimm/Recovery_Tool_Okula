"""Direktinstallation: Energiesparen während der Einrichtung aus, danach die Werte von vorher."""

import unittest
import xml.etree.ElementTree as ET

from okula_recovery import deploy, winsetup, wintweaks, winunattend

N = {"u": "urn:schemas-microsoft-com:unattend"}


def specialize_commands(xml: str) -> list[str]:
    root = ET.fromstring(xml)
    for settings in root.findall("u:settings", N):
        if settings.get("pass") != "specialize":
            continue
        return [p.text for p in settings.iter("{urn:schemas-microsoft-com:unattend}Path")]
    return []


class EnergyScriptTest(unittest.TestCase):
    def test_script_ascii_crlf_both_modes(self):
        text = winsetup.energy_cmd()
        self.assertTrue(text.isascii())
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.assertIn(deploy.ENERGY_FILE, text)
        merken = text.split(":merken")[1].split(":nichtgelesen")[0]
        # zuerst merken, dann alle vier auf nie
        self.assertLess(merken.index("SUB_VIDEO VIDEOIDLE"), merken.index('> "%OKE%" echo'))
        self.assertLess(merken.index('> "%OKE%" echo'), merken.index("monitor-timeout-ac 0"))
        for name in ("monitor-timeout-ac", "monitor-timeout-dc", "standby-timeout-ac", "standby-timeout-dc"):
            self.assertIn(f"powercfg /change {name} 0", merken)
        # schon gemerkt (specialize nochmals): Werte nicht überschreiben
        self.assertLess(merken.index('if exist "%OKE%" goto nie'), merken.index('> "%OKE%" echo'))
        back = text.split(":zurueck")[1]
        for cmd in ("/setacvalueindex SCHEME_CURRENT SUB_VIDEO VIDEOIDLE %%a",
                    "/setdcvalueindex SCHEME_CURRENT SUB_VIDEO VIDEOIDLE %%b",
                    "/setacvalueindex SCHEME_CURRENT SUB_SLEEP STANDBYIDLE %%c",
                    "/setdcvalueindex SCHEME_CURRENT SUB_SLEEP STANDBYIDLE %%d", "/setactive SCHEME_CURRENT"):
            self.assertIn("powercfg " + cmd, back)
        # fehlt die Datei: nichts zurücksetzen
        self.assertLess(back.index('if not exist "%OKE%" goto weg'), back.index("powercfg"))
        self.assertIn('del /f /q "%~f0" >nul 2>&1 & exit /b %OKF%', back)

    def test_install_cmd_copies_script(self):
        cmd = winsetup.install_cmd("ab12cd34", 1, "sources/install.wim", False, "de-DE")
        line = f'copy /y "%S%:\\okula\\{deploy.ENERGY_CMD}" "%W%:\\ProgramData\\Okula\\{deploy.ENERGY_CMD}"'
        self.assertIn(line, cmd)
        # Fehler beim Kopieren bricht nicht ab
        after = cmd.split(line)[1].split("\r\n")[1]
        self.assertNotIn("goto fehler", after)
        self.assertLess(cmd.index(line), cmd.index("wpeutil reboot"))


class EnergyUnattendTest(unittest.TestCase):
    def test_first_in_specialize(self):
        for audit in (False, True):
            opts = winunattend.WinOptions(audit_mode=audit)
            cmds = specialize_commands(winsetup.system_unattend(opts))
            self.assertEqual(cmds[0], winsetup.energy_save(), audit)
            self.assertIn(f"Okula\\{deploy.ENERGY_CMD}\" merken", cmds[0])

    def test_not_in_other_unattend(self):
        """Boot-Stick und Image zurückspielen: kein Abschalten (kein Zurücksetzen dort)."""
        xml = winunattend.build(winunattend.WinOptions())
        self.assertNotIn(deploy.ENERGY_CMD, xml)


class EnergyRestoreTest(unittest.TestCase):
    def test_setupcomplete_restore_before_tweak(self):
        restore = winsetup.energy_restore().strip()
        self.assertIn(f"{deploy.ENERGY_CMD}\" zurueck", restore)
        for software in (False, True):
            sc = winsetup.setupcomplete_cmd("abcd", software=software, tweak=True)
            first = sc.index(restore)
            self.assertLess(first, sc.index('cmd /c "%OKULA_TW%"'))
            if software:
                self.assertLess(sc.index("schtasks /query"), first)     # erst nach der Software
            self.assertLess(sc.index("delete partition override"), first)

    def test_setupcomplete_restore_without_tweak(self):
        for software in (False, True):
            sc = winsetup.setupcomplete_cmd("abcd", software=software)
            self.assertIn(winsetup.energy_restore().strip(), sc)
            self.assertNotIn("OKULA_TW", sc)

    def _restore_and_power(self, script: str) -> tuple[int, int]:
        restore = script.index("Energiesparen der Einrichtung zurückgesetzt")
        return restore, script.find("'monitor-timeout-ac'")

    def test_tweak_script_restores_before_options(self):
        """OEM-Schlüssel (kein SetupComplete): Skript „Windows anpassen“ setzt zurück – vor „nie“."""
        without = wintweaks.build_script({"cortana"})
        restore, power = self._restore_and_power(without)
        self.assertEqual(power, -1)
        self.assertIn(deploy.ENERGY_CMD, without)
        self.assertIn(deploy.ENERGY_FILE, without)
        self.assertNotIn("__ENERGY", without)
        restore, power = self._restore_and_power(wintweaks.build_script({"power_never", "cortana"}))
        self.assertGreater(power, restore)


if __name__ == "__main__":
    unittest.main()
