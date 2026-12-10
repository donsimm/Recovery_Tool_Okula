"""Windows anpassen:Optionen, Vorlagen, Skript-Erzeugung, Startmechanismus auf Probe-Daten, Auftrag."""

import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from okula_recovery import agentclient, deploy, jobs, software, wintweaks

TWEAK_PS1 = deploy.TWEAK_NAME + ".ps1"
PASSWORD = "Geh'eim‘Pass„1“"   # mit Anführungszeichen, die PowerShell als Stringende liest

# je Option: was im Skript stehen muss
EXPECTED = {
    "apps_xbox": ["'Microsoft.Xbox*'", "'Microsoft.GamingApp'"],
    "apps_bing": ["'Microsoft.Bing*'"],
    "apps_zune": ["'Microsoft.ZuneVideo'"],
    "apps_solitaire": ["'Microsoft.MicrosoftSolitaireCollection'"],
    "apps_people": ["'Microsoft.People'"],
    "apps_phone": ["'Microsoft.YourPhone'"],
    "apps_camera": ["'Microsoft.WindowsCamera'"],
    "apps_office": ["'Microsoft.MicrosoftOfficeHub'"],
    "apps_3d": ["'Microsoft.Microsoft3DViewer'", "'Microsoft.MSPaint'", "'Microsoft.MixedReality.Portal'"],
    "apps_help": ["'Microsoft.WindowsFeedbackHub'", "'Microsoft.Getstarted'", "'Microsoft.GetHelp'"],
    "apps_store": ["'Microsoft.WindowsStore'"],
    # weitere Microsoft-Apps
    "apps_outlook": ["'Microsoft.OutlookForWindows'", "'microsoft.windowscommunicationsapps'"],
    "apps_teams": ["'MSTeams'", "'MicrosoftTeams'"],
    "apps_clipchamp": ["'Clipchamp.Clipchamp'"],
    "apps_recorder": ["'Microsoft.WindowsSoundRecorder'"],
    "apps_notes": ["'Microsoft.MicrosoftStickyNotes'"],
    "apps_todo": ["'Microsoft.Todos'"],
    "apps_journal": ["'Microsoft.MicrosoftJournal'"],
    "apps_maps": ["'Microsoft.WindowsMaps'"],
    "apps_alarms": ["'Microsoft.WindowsAlarms'"],
    "apps_family": ["'MicrosoftCorporationII.MicrosoftFamily'"],
    "apps_quickassist": ["'MicrosoftCorporationII.QuickAssist'"],
    "apps_powerautomate": ["'Microsoft.PowerAutomateDesktop'"],
    "apps_devhome": ["'Microsoft.Windows.DevHome'"],
    "apps_copilot": ["'Microsoft.Copilot'", "'Microsoft.Windows.Ai.Copilot.Provider'"],
    "apps_widgets": ["'MicrosoftWindows.Client.WebExperience'", "Microsoft\\Dsh' 'AllowNewsAndInterests' 0"],
    "apps_ads": ["'5319275A.WhatsAppDesktop'", "'7EE7776C.LinkedInforWindows'", "'SpotifyAB.SpotifyMusic'",
                 "'BytedancePte.Ltd.TikTok'", "'king.com.*'"],
    # Windows-Programme (ausdrücklich, -Explicit)
    "win_calc": ["Remove-OkulaApps @('Microsoft.WindowsCalculator') -Explicit"],
    "win_notepad": ["@('Microsoft.WindowsNotepad') -Explicit", "'Microsoft.Windows.Notepad~~~~*'",
                    "'Microsoft.Windows.Notepad.System~~~~*'"],
    "win_paint": ["@('Microsoft.Paint') -Explicit", "'Microsoft.Windows.MSPaint~~~~*'"],
    "win_photos": ["@('Microsoft.Windows.Photos') -Explicit"],
    "win_snip": ["@('Microsoft.ScreenSketch') -Explicit", "'Microsoft.Windows.SnippingTool~~~~*'"],
    "win_terminal": ["@('Microsoft.WindowsTerminal') -Explicit"],
    "win_media": ["@('Microsoft.ZuneMusic') -Explicit"],
    "win_codecs": ["'Microsoft.*VideoExtension*'", "'Microsoft.*ImageExtension'", "'Microsoft.WebMediaExtensions'",
                   "-Explicit"],
    "win_wordpad": ["Remove-OkulaCapabilities @('Microsoft.Windows.WordPad~~~~*')"],
    "win_steps": ["Remove-OkulaCapabilities @('App.StepsRecorder~~~~*')"],
    "win_wmp": ["Remove-OkulaCapabilities @('Media.WindowsMediaPlayer~~~~*')"],
    "win_ie": ["Remove-OkulaCapabilities @('Browser.InternetExplorer~~~~*')"],
    "win_math": ["Remove-OkulaCapabilities @('MathRecognizer~~~~*')"],
    "later_cleanup": ["Register-ScheduledTask -TaskName 'Okula Windows anpassen Nachlauf'", "-AtLogOn",
                      "$trigger.Delay = 'PT30M'", "FromBase64String"],
    "start_clean": ["MDM_Policy_Config01_Start02", "ConfigureStartPins = $json", "Build -lt 22000",
                    "Windows 10 – ohne Wirkung", "Set-OkulaReg $key 'ConfigureStartPins' 1",
                    "Set-OkulaReg $key 'ConfigureStartPinsJSON' $file 'ExpandString'"],
    "no_reinstall": ["CloudContent' 'DisableWindowsConsumerFeatures' 1", "'SilentInstalledAppsEnabled'",
                     "'PreInstalledAppsEnabled'", "'OemPreInstalledAppsEnabled'", "Invoke-OkulaAllUsers",
                     "nur Enterprise/Education"],
    "onedrive": ["OneDriveSetup.exe", "'/uninstall'", "'DisableFileSyncNGSC' 1", "'OneDriveSetup'"],
    "cortana": ["'AllowCortana' 0"],
    "wu_off": ["WindowsUpdate\\AU' 'NoAutoUpdate' 1"],
    "wu_drivers": ["'ExcludeWUDriversInQualityUpdate' 1", "DriverSearching' 'SearchOrderConfig' 0"],
    "store_updates": ["WindowsStore' 'AutoDownload' 2"],
    "power_high": ["8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", "'/setactive'", "'/duplicatescheme'"],
    "power_never": ["'monitor-timeout-ac'", "'monitor-timeout-dc'", "'standby-timeout-ac'", "'standby-timeout-dc'"],
    "hibernate_off": ["@('/hibernate', 'off')"],
    "fastboot_off": ["'HiberbootEnabled' 0"],
    "lockscreen_off": ["Personalization' 'NoLockScreen' 1"],
    "tips_off": ["'SubscribedContent-338388Enabled'", "'SystemPaneSuggestionsEnabled' 0", "'SoftLandingEnabled' 0",
                 "PushNotifications\" 'ToastEnabled' 0"],
    "sticky_off": ["StickyKeys\" 'Flags' '506' 'String'", "Keyboard Response\" 'Flags' '122' 'String'"],
    "drive_letters": ["Set-OkulaDriveLetter 'Content' 'D'"],
    "telemetry": ["'AllowTelemetry' 0", "'DiagTrack'"],
    "adid_off": ["'DisabledByGroupPolicy' 1"],
    "location_off": ["'DisableLocation' 1"],
    "wer_off": ["Windows Error Reporting' 'Disabled' 1"],
    "bing_search_off": ["'DisableWebSearch' 1", "'ConnectedSearchUseWeb' 0", "'BingSearchEnabled' 0"],
    "show_ext": ["'HideFileExt' 0"],
    "show_hidden": ["'Hidden' 1"],
    "explorer_thispc": ["'LaunchTo' 1"],
    "desktop_icons": ["NewStartPanel", "'{20D04FE0-3AEA-1069-A2D8-08002B30309D}' 0",
                      "'{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}' 0"],
    "taskbar_clean": ["'SearchboxTaskbarMode' 0", "'ShowTaskViewButton' 0"],
    "svc_search": ["'WSearch'"],
    "svc_xbox": ["'XblAuthManager'", "'XblGameSave'", "'XboxNetApiSvc'"],
    "svc_sysmain": ["'SysMain'"],
    "svc_remotereg": ["'RemoteRegistry'"],
    "svc_spooler": ["'Spooler'"],
    "autologon": ["'AutoAdminLogon' '1' 'String'", "'DefaultUserName'", "'DefaultPassword'", "'DefaultDomainName'",
                  "Get-LocalUser"],
}


def steps(script: str) -> dict[str, str]:
    """Bausteine des Skripts: Beschriftung → Inhalt."""
    out = {}
    for m in re.finditer(r"^Invoke-OkulaStep '((?:[^']|'')*)' \{\n(.*?)\n\}$", script, re.MULTILINE | re.DOTALL):
        out[m.group(1).replace("''", "'")] = m.group(2)
    return out


class OptionsTemplatesTest(unittest.TestCase):
    def test_every_option_has_a_test_and_groups(self):
        self.assertEqual(set(EXPECTED), set(wintweaks.KEYS))
        self.assertEqual(list(wintweaks.by_group()), list(wintweaks.GROUPS))
        self.assertEqual(len(wintweaks.APP_KEYS), 27)
        self.assertEqual([o.label for o in wintweaks.by_group()["Dienste"]],
                         ["Windows Search", "Xbox-Dienste", "SysMain", "Remote-Registrierung", "Druckwarteschlange"])

    def test_templates(self):
        player = wintweaks.template_keys("Player")
        self.assertEqual(set(wintweaks.KEYS) - player,
                         {"apps_camera", "svc_spooler", wintweaks.DRIVE_LETTERS} | set(wintweaks.WIN_KEYS))
        self.assertIn(wintweaks.AUTOLOGON, player)
        laptop = wintweaks.template_keys("Laptop")
        self.assertEqual({k for k in laptop if k.startswith("apps_")}, set(wintweaks.APP_KEYS) - {"apps_camera",
                                                                                                    "apps_store"})
        self.assertTrue({"no_reinstall", "cortana"} <= laptop)
        self.assertNotIn("onedrive", laptop)
        self.assertFalse(laptop & {"wu_off", "wu_drivers", "store_updates"})                       # Updates nicht
        self.assertEqual({o.key for o in wintweaks.by_group(laptop)["Betrieb"]},
                         {"fastboot_off", "tips_off", "sticky_off"})
        for group in ("Datenschutz", "Explorer und Desktop"):                                       # alles
            self.assertEqual(wintweaks.by_group(laptop)[group], wintweaks.by_group()[group])
        self.assertEqual({o.key for o in wintweaks.by_group(laptop)["Dienste"]}, {"svc_xbox", "svc_remotereg"})
        self.assertNotIn(wintweaks.AUTOLOGON, laptop)
        self.assertTrue({"start_clean", "later_cleanup", "apps_notes", "apps_recorder"} <= laptop)
        self.assertTrue({"start_clean", "later_cleanup", "apps_ads", "apps_outlook"} <= player)
        self.assertEqual(wintweaks.template_keys("Keine"), frozenset())
        self.assertEqual(wintweaks.TEMPLATE_NAMES, ("Player", "Laptop", "Clean", "Keine"))

    def test_template_clean(self):
        clean = wintweaks.template_keys("Clean")
        apps = {o.key for o in wintweaks.by_group()["Apps"]}
        self.assertEqual(apps - clean, {"apps_camera", "apps_store"})               # Store und Kamera bleiben
        self.assertTrue({"start_clean", "later_cleanup", "no_reinstall", "tips_off", "telemetry",
                         "bing_search_off", "adid_off"} <= clean)
        self.assertIn(wintweaks.LOCKSCREEN, clean)                                    # kein Spotlight
        self.assertEqual(wintweaks.LOCKSCREEN, "lockscreen_off")
        self.assertFalse(clean & {"wu_off", "wu_drivers", "store_updates", "power_high", "power_never",
                                  "autologon", "show_ext", "show_hidden"})
        self.assertFalse({o.key for o in wintweaks.by_group(clean)["Dienste"]})
        self.assertIsNone(wintweaks.check(clean))                                     # ohne Anmeldedaten sendbar

    def test_protected_apps_never_removed(self):
        import fnmatch

        def hits(name, patterns):
            return [p for p in patterns if fnmatch.fnmatchcase(name.lower(), p.lower())]

        # nie – auch nicht über die Gruppe „Windows-Programme“
        always = ["Microsoft.MicrosoftEdge.Stable", "Microsoft.MicrosoftEdge", "Microsoft.SecHealthUI",
                  "windows.immersivecontrolpanel", "Microsoft.Windows.Search", "Microsoft.Windows.Cortana",
                  "Microsoft.DesktopAppInstaller", "Microsoft.VCLibs.140.00.UWPDesktop", "Microsoft.UI.Xaml.2.8",
                  "Microsoft.WindowsAppRuntime.1.5", "Microsoft.NET.Native.Framework.2.2",
                  "Microsoft.NET.Native.Runtime.2.2", "RealtekSemiconductorCorp.RealtekAudioControl",
                  "NVIDIACorp.NVIDIAControlPanel", "AppUp.IntelGraphicsExperience", "DolbyLaboratories.DolbyAccess",
                  "Microsoft.DolbyAudioExtensions", "MicrosoftWindows.Client.CBS",
                  "Microsoft.Windows.StartMenuExperienceHost"]
        # nur über das eigene Häkchen der Gruppe „Windows-Programme“
        windows = {"Microsoft.WindowsCalculator": "win_calc", "Microsoft.WindowsNotepad": "win_notepad",
                   "Microsoft.Paint": "win_paint", "Microsoft.Windows.Photos": "win_photos",
                   "Microsoft.ScreenSketch": "win_snip", "Microsoft.WindowsTerminal": "win_terminal",
                   "Microsoft.ZuneMusic": "win_media", "Microsoft.HEVCVideoExtension": "win_codecs",
                   "Microsoft.HEIFImageExtension": "win_codecs", "Microsoft.WebpImageExtension": "win_codecs",
                   "Microsoft.VP9VideoExtensions": "win_codecs", "Microsoft.AV1VideoExtension": "win_codecs",
                   "Microsoft.RawImageExtension": "win_codecs", "Microsoft.WebMediaExtensions": "win_codecs"}
        all_patterns = [p for o in wintweaks.OPTIONS for p in o.patterns]
        other = [p for o in wintweaks.OPTIONS if o.group != wintweaks.WIN_GROUP for p in o.patterns]
        self.assertGreater(len(other), 40)
        for name in always:
            self.assertEqual(hits(name, all_patterns), [], f"{name} würde entfernt")
            self.assertTrue(hits(name, wintweaks.PROTECTED_ALWAYS), f"{name} fehlt auf der Schutzliste")
        for name, key in windows.items():
            self.assertEqual(hits(name, other), [], f"{name} würde von einer anderen Option entfernt")
            owners = [o.key for o in wintweaks.OPTIONS if hits(name, o.patterns)]
            self.assertEqual(owners, [key], name)
            self.assertTrue(hits(name, wintweaks.PROTECTED), f"{name} fehlt auf der Schutzliste")
            self.assertFalse(hits(name, wintweaks.PROTECTED_ALWAYS), f"{name} wäre gar nicht entfernbar")
        # ausdrücklich nur mit -Explicit (dann gilt nur $OkulaKeepAlways)
        for o in wintweaks.OPTIONS:
            if o.patterns:
                self.assertEqual("-Explicit" in o.body, o.group == wintweaks.WIN_GROUP, o.key)
        # Windows-Programme: Standard aus, in keiner Vorlage
        self.assertEqual(len(wintweaks.WIN_KEYS), 13)
        for name in wintweaks.TEMPLATES:
            self.assertFalse(wintweaks.template_keys(name) & set(wintweaks.WIN_KEYS), name)
        # Store nur über das eigene Häkchen; neue Pakete (Bing Search, Widgets) über ihre Gruppe
        store = [o.key for o in wintweaks.OPTIONS if any(fnmatch.fnmatchcase("microsoft.windowsstore", p.lower())
                                                       for p in o.patterns)]
        self.assertEqual(store, ["apps_store"])
        for name, key in (("Microsoft.BingSearch", "apps_bing"), ("MicrosoftWindows.Client.WebExperience",
                                                                  "apps_widgets"),
                          ("Facebook.InstagramBeta", "apps_ads"), ("king.com.CandyCrushSaga", "apps_ads"),
                          ("AdobeSystemsIncorporated.AdobeCreativeCloudExpress", "apps_ads")):
            self.assertTrue(any(fnmatch.fnmatchcase(name.lower(), p.lower()) for p in wintweaks.BY_KEY[key].patterns),
                            name)
            self.assertFalse([k for k in wintweaks.PROTECTED if fnmatch.fnmatchcase(name.lower(), k.lower())], name)
        # Schutzliste steht im Skript
        script = wintweaks.build_script({"apps_ads"})
        for keep in wintweaks.PROTECTED:
            self.assertIn(f"'{keep}'", script)

    def test_start_pins_json(self):
        data = json.loads(wintweaks.start_pins_json())
        self.assertIs(data["applyOnce"], True)
        ids = [next(iter(p.values())) for p in data["pinnedList"]]
        self.assertEqual(len(ids), 9)
        self.assertTrue(ids[0].endswith("Microsoft Edge.lnk"))
        self.assertIn("Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", ids)
        self.assertIn("Microsoft.WindowsTerminal_8wekyb3d8bbwe!App", ids)
        self.assertIn("windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel", ids)
        for bad in ("WhatsApp", "LinkedIn", "Clipchamp", "Outlook", "Teams", "Spotify"):
            self.assertNotIn(bad.lower(), wintweaks.start_pins_json().lower())
        self.assertNotIn("'", wintweaks.start_pins_json())                       # passt in '…' von PowerShell
        self.assertNotIn("\n", wintweaks.start_pins_json())
        self.assertTrue(wintweaks.start_pins_json().isascii())                   # Datei UTF-8 ohne BOM
        body = steps(wintweaks.build_script({"start_clean"}))["Startmenü: Werbe-Kacheln entfernen (Windows 11)"]
        self.assertIn(f"$json = '{wintweaks.start_pins_json()}'", body)
        # Windows 10 zuerst abgefangen, dann ab 24H2 (Build 26100) die Gruppenrichtlinie, sonst die MDM-Bridge
        self.assertLess(body.index("Build -lt 22000"), body.index("Build -ge 26100"))
        self.assertLess(body.index("Build -ge 26100"), body.index("MDM_Policy_Config01_Start02"))

    def test_start_pins_policy_like_admx(self):
        """Wie StartMenu.admx – ConfigureStartPins = 1 (DWORD), ConfigureStartPinsJSON = Pfad (REG_EXPAND_SZ)."""
        body = steps(wintweaks.build_script({"start_clean"}))["Startmenü: Werbe-Kacheln entfernen (Windows 11)"]
        gpo = body[body.index("Build -ge 26100"):body.index("MDM_Policy_Config01_Start02")]
        self.assertIn("$key = 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Explorer'", gpo)
        self.assertIn("$folder = Join-Path $env:ProgramData 'Okula'", gpo)
        self.assertIn(f"$file = Join-Path $folder '{wintweaks.START_PINS_FILE}'", gpo)
        self.assertEqual(wintweaks.START_PINS_FILE, "StartPins.json")
        self.assertIn("[IO.File]::WriteAllText($file, $json, (New-Object Text.UTF8Encoding $false))", gpo)  # ohne BOM
        # alter REG_SZ-Wert (JSON-Text) zuerst weg, dann DWORD 1 und Pfad
        remove = gpo.index("Remove-ItemProperty -LiteralPath $key -Name 'ConfigureStartPins'")
        self.assertLess(remove, gpo.index("Set-OkulaReg $key 'ConfigureStartPins' 1"))
        self.assertIn("Set-OkulaReg $key 'ConfigureStartPinsJSON' $file 'ExpandString'", gpo)
        self.assertNotIn("$json 'String'", body)                                   # kein JSON-Text mehr
        self.assertNotIn("'ConfigureStartPins' $json", body)
        # 24H2-Zweig endet mit return (mit Hinweis zu Werbe-Platzhaltern, Hinweis zur Wirkung und Ergebnis des
        # Bereitstellungspakets) – Paket bzw. MDM-Bridge danach laufen nur vor 24H2
        self.assertRegex(gpo, r"\n\s*return \$pinHint \+ \$text \+ \$pinNote \+ \$adsNote\n\s*\}\n"
                              r"\s*if \(\$ppkgOk\) \{\n")
        self.assertLess(body.index("über Bereitstellungspaket gesetzt"), body.index("$ns = 'root"))
        # vor 24H2: MDM-Bridge, sonst ehrlich als Fehler
        mdm = body[body.index("MDM_Policy_Config01_Start02"):]
        self.assertIn("throw ('Windows 11 vor 24H2: Startmenü nur mit Geräteverwaltung", mdm)
        # Datei bleibt: Nachlauf löscht den Ordner nur, wenn er leer ist
        later = wintweaks.build_later_script({"apps_ads"})
        self.assertIn("-and -not @(Get-ChildItem -LiteralPath $folder -Force)", later)

    def test_start_layout_reset_existing_profiles(self):
        """Ab Build 26100 start2.bin (und start.bin) bestehender Profile umbenennen – nur bei START_CLEAN, nicht
        vor 24H2; im Nachlauf nur für beim Startskript angemeldete Profile (eigener Test); gesperrt = Hinweis,
        kein Fehler; Protokoll mit Anzahl."""
        body = steps(wintweaks.build_script({"start_clean"}))["Startmenü: Werbe-Kacheln entfernen (Windows 11)"]
        gpo = body[body.index("Build -ge 26100"):body.index("MDM_Policy_Config01_Start02")]
        self.assertIn(f"$sub = '{wintweaks.START_LAYOUT_DIR}'", gpo)
        self.assertEqual(wintweaks.START_LAYOUT_DIR, "AppData\\Local\\Packages\\"
                         "Microsoft.Windows.StartMenuExperienceHost_cw5n1h2txyewy\\LocalState")
        self.assertIn("Get-CimInstance -ClassName Win32_UserProfile", gpo)
        self.assertIn("-not $_.Special -and $_.LocalPath -like \"$usersRoot\\*\"", gpo)
        self.assertIn("foreach ($name in 'start2.bin', 'start.bin')", gpo)
        self.assertIn("Rename-Item -LiteralPath $bin -NewName ('{0}.okula-{1}' -f $name, $stamp)", gpo)
        self.assertNotIn("Remove-Item -LiteralPath $bin", body)                    # umbenennen, nicht löschen
        # Policy zuerst, dann umbenennen; gesperrte Datei nur als Hinweis
        self.assertLess(gpo.index("'ConfigureStartPinsJSON' $file"), gpo.index("Rename-Item -LiteralPath $bin"))
        rename = gpo[gpo.index("Rename-Item -LiteralPath $bin"):]
        self.assertIn("$hints += ('{0} von {1} nicht umbenannt (Profil geladen?)", rename)
        self.assertNotIn("throw", gpo)
        self.assertIn("Startmenü von {1} Profil(en) zurückgesetzt", gpo)
        self.assertIn("gilt für neue Konten und – einmalig ' +", gpo)
        self.assertIn("'zurückgesetzt – für bestehende: Startmenü von", gpo)
        self.assertNotIn("auch für bestehende Benutzer') -f $file", gpo)          # alter, falscher Text
        self.assertIn("eigene Anheftungen der Benutzer gehen dabei verloren", wintweaks.BY_KEY["start_clean"].tooltip)
        # vor 24H2 (MDM-Bridge) unverändert, ohne Umbenennen
        self.assertNotIn("start2.bin", body[body.index("MDM_Policy_Config01_Start02"):])
        # nur bei START_CLEAN; im Nachlauf nur mit -StartSids
        self.assertNotIn("start2.bin", wintweaks.build_script(set(wintweaks.KEYS) - {"start_clean", "autologon"},
                                                              letters="Content=D"))
        self.assertNotIn("start2.bin", wintweaks.build_later_script(set(wintweaks.KEYS) - {"start_clean"}))
        later = wintweaks.build_later_script(set(wintweaks.KEYS))
        self.assertLess(later.index("if ($StartSids) {"), later.index("start2.bin"))
        self.assertNotIn("start2.bin", wintweaks.RESTORE_START)

    def test_widgets_policy(self):
        """Richtlinie „Widgets zulassen“ aus (Policy CSP NewsAndInterests), auch wenn das Paket bleibt."""
        body = steps(wintweaks.build_script({"apps_widgets"}))["Store-Apps entfernen: Widgets"]
        policy = body.index("Set-OkulaReg 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Dsh' 'AllowNewsAndInterests' 0")
        self.assertLess(policy, body.index("Remove-OkulaApps @('MicrosoftWindows.Client.WebExperience')"))
        self.assertIn("catch { throw ('Richtlinie „Widgets zulassen“ aus; ' + $_.Exception.Message) }", body)
        self.assertEqual(wintweaks.BY_KEY["apps_widgets"].patterns, ("MicrosoftWindows.Client.WebExperience",))
        self.assertIn("AllowNewsAndInterests", wintweaks.build_later_script({"apps_widgets"}))

    def test_template_label_changed(self):
        player = set(wintweaks.template_keys("Player"))
        self.assertEqual(wintweaks.template_label("Player", player), "Player")
        self.assertEqual(wintweaks.template_label("Player", player - {"cortana"}), "Player (geändert)")
        self.assertEqual(wintweaks.template_label("Laptop", player), "Laptop (geändert)")
        self.assertEqual(wintweaks.template_label("Keine", {"cortana"}), "keine")

    def test_check_autologon_needs_fields(self):
        self.assertEqual(wintweaks.check(set()), "Keine Einstellung gewählt.")
        self.assertIsNone(wintweaks.check({"cortana"}))
        player = wintweaks.template_keys("Player")
        self.assertIn("Benutzername und Passwort", wintweaks.check(player))
        self.assertIn("Benutzername und Passwort", wintweaks.check(player, "Okula", ""))
        self.assertIn("Benutzername und Passwort", wintweaks.check(player, "  ", "x"))
        self.assertIsNone(wintweaks.check(player, "Okula", "x"))
        self.assertIn("Steuerzeichen", wintweaks.check(player, "Okula", "a\nb"))
        self.assertIn("Unbekannte", wintweaks.check({"utilman"}))
        with self.assertRaises(wintweaks.TweakError):
            wintweaks.build_script(player, "Okula", "")

    def test_summary_and_log_lines_without_password(self):
        sel = set(wintweaks.template_keys("Player")) - {"cortana"}
        text = wintweaks.summary(sel, "Player", "Okula")
        self.assertTrue(text.startswith("Vorlage Player (geändert): Apps (29), Updates (3), Betrieb (7)"), text)
        self.assertIn("Dienste (4), automatische Anmeldung (Okula)", text)
        lines = wintweaks.describe_lines(sel, "Okula")
        self.assertTrue(any(line.startswith("  Apps: Store-Apps entfernen: Xbox, ") for line in lines), lines)
        self.assertTrue(any("abschalten: Windows Search, Xbox-Dienste" in line for line in lines), lines)
        self.assertNotIn(PASSWORD, " ".join(lines) + text)


class ScriptTest(unittest.TestCase):
    def setUp(self):
        self.all = set(wintweaks.KEYS)
        self.script = wintweaks.build_script(self.all, "Okula", PASSWORD, "PC-1 „Test“", "Player", created=0,
                                             letters="Content=D")
        self.steps = steps(self.script)

    def test_each_option_its_own_step(self):
        self.assertEqual(len(self.steps), len(wintweaks.KEYS) + 1)        # + Aufräumen
        for key, needles in EXPECTED.items():
            name = wintweaks.BY_KEY[key].label           # Laufwerksbuchstaben: „<Option>: <Eintrag>“
            label = next(lbl for lbl in self.steps if lbl.endswith(name) or lbl.startswith(name + ": "))
            for needle in needles:
                self.assertIn(needle, self.steps[label], f"{key}: {needle}")
        # einzeln: nur der gewählte Baustein
        one = wintweaks.build_script({"cortana"})
        self.assertEqual(list(steps(one)), ["Startskript und Gruppenrichtlinie aufräumen", "Cortana aus"])
        self.assertNotIn("NoAutoUpdate", one)

    def test_errors_do_not_stop_the_rest(self):
        # jeder Baustein läuft in Invoke-OkulaStep (try/catch, Fehler ins Protokoll), Store-Apps zuletzt
        self.assertIn("function Invoke-OkulaStep", self.script)
        self.assertRegex(self.script, r"catch \{\n\s+\$script:OkulaFailed\+\+\n\s+Write-OkulaLog \"FEHLER")
        labels = list(self.steps)
        first_app = next(i for i, lbl in enumerate(labels) if lbl.startswith("Store-Apps entfernen"))
        first_win = next(i for i, lbl in enumerate(labels) if lbl.startswith("Windows-Programm entfernen"))
        self.assertTrue(all(lbl.startswith("Store-Apps entfernen") for lbl in labels[first_app:first_win]))
        self.assertTrue(all(lbl.startswith("Windows-Programm entfernen") for lbl in labels[first_win:-1]))
        self.assertEqual(labels[-1], wintweaks.BY_KEY["later_cleanup"].label)             # Nachlauf ganz am Schluss
        # Paketlisten nur einmal lesen (10-Minuten-Grenze der Startskripte)
        self.assertEqual(self.script.count("Get-AppxProvisionedPackage -Online"), 1)
        self.assertEqual(self.script.count("Get-AppxPackage -AllUsers"), 1)
        self.assertTrue(self.script.rstrip().endswith("-f $script:OkulaOk, $script:OkulaHint,\n"
                                                      "               $script:OkulaFailed)"))
        # Frameworks und Treiber-Apps nie, vorinstallierte Pakete mit
        for keep in ("*VCLibs*", "*NET.Native*", "*UI.Xaml*", "*NVIDIA*", "*Realtek*", "*Intel*", "*WindowsAppRuntime*",
                     "Microsoft.WindowsCalculator", "Microsoft.Paint", "Microsoft.MicrosoftEdge*"):
            self.assertIn(f"'{keep}'", self.script)
        self.assertIn("$p.NonRemovable", self.script)
        always = ", ".join(f"'{k}'" for k in wintweaks.PROTECTED_ALWAYS)
        self.assertIn(f"$OkulaKeepAlways = @({always})", self.script)
        self.assertIn("$list = if ($Explicit) { $OkulaKeepAlways } else { $OkulaKeep }", self.script)
        self.assertIn("Test-OkulaKeep $p.Name $Explicit.IsPresent", self.script)
        self.assertIn("Remove-WindowsCapability -Online -Name $c.Name", self.script)
        self.assertEqual(self.script.count("Get-WindowsCapability -Online"), 1)         # einmal gelesen
        self.assertIn("[string]$_.State -eq 'Installed'", self.script)
        self.assertIn("Remove-AppxPackage -Package $p.PackageFullName -AllUsers", self.script)
        self.assertIn("Remove-AppxProvisionedPackage -Online", self.script)

    def test_provisioned_already_gone_is_no_error(self):
        """Nach Remove-AppxPackage -AllUsers die Bereitstellungsliste neu lesen; 0x80070002/0x80070003 beim
        Entfernen der Bereitstellung = schon entfernt; entfernte Pakete stehen immer im Protokoll."""
        s = self.script
        fn = s[s.index("function Remove-OkulaApps"):s.index("function Remove-OkulaCapabilities")]
        installed = fn.index("Remove-AppxPackage -Package $p.PackageFullName -AllUsers")
        reread = fn.index("$script:OkulaPkgs.Remove('Provisioned')")
        self.assertLess(installed, reread)
        self.assertLess(reread, fn.index("Get-OkulaPackages 'Provisioned'"))
        catch = fn[fn.index("Remove-AppxProvisionedPackage"):]
        self.assertLess(catch.index("if (Test-OkulaNotFound $_)"), catch.index("(vorinstalliert)"))
        self.assertIn("return (Get-OkulaResult $removed $errors ' entfernt' 'nicht vorhanden')", fn)
        self.assertNotIn("if ($errors) { throw", fn)                              # nicht mehr ohne die Namen
        helper = s[s.index("function Test-OkulaNotFound"):s.index("function Get-OkulaResult")]
        self.assertIn("-2147024894", helper)                                       # 0x80070002
        self.assertIn("-2147024893", helper)                                       # 0x80070003
        self.assertEqual(0x80070002 - (1 << 32), -2147024894)
        self.assertEqual(0x80070003 - (1 << 32), -2147024893)
        self.assertIn("'0x8007000[23]'", helper)
        result = s[s.index("function Get-OkulaResult"):s.index("function Remove-OkulaApps")]
        self.assertIn("throw ('{0}; Fehler: {1}' -f $text, ($Errors -join '; '))", result)
        # gleiche Funktionen im Nachlauf
        later = wintweaks.build_later_script({"apps_teams"})
        for needle in ("function Test-OkulaNotFound", "$script:OkulaPkgs.Remove('Provisioned')",
                       "if (Test-OkulaNotFound $_)", "function Get-OkulaResult"):
            self.assertIn(needle, later)
        caps = s[s.index("function Remove-OkulaCapabilities"):]
        self.assertIn("Get-OkulaResult $removed $errors $suffix 'nicht vorhanden'", caps)

    def test_cleanup_folder_in_use_is_no_error(self):
        """Leerer Ordner Scripts\\Startup „wird verwendet“ → Hinweis; Fehler nur, wenn scripts.ini bleibt."""
        fn = wintweaks.RESTORE_START
        self.assertIn("try { Remove-Item -LiteralPath $folder -Force -ErrorAction Stop }", fn)
        self.assertIn("catch { $notes += ('leerer Ordner {0} bleibt (wird gerade verwendet, ohne Wirkung)'", fn)
        self.assertIn("throw ('scripts.ini nennt das Startskript noch: {0}' -f $ini)", fn)
        self.assertLess(fn.index("scripts.ini nennt"), fn.index("leerer Ordner"))
        # Registrierung des Startskripts wird auch dann noch aufgeräumt
        self.assertLess(fn.index("leerer Ordner"), fn.index("State\\Machine\\Scripts\\Startup"))
        self.assertTrue(fn.rstrip().endswith("if ($notes) { return ($notes -join '; ') }\n}"))

    def test_cleanup_registry_reads_script_value_only(self):
        """Wert „Script“ einzeln lesen (ExecTime als 16-Byte-QWORD → InvalidCastException bei
        Get-ItemProperty), eigene Einträge und Altlasten (okula-*.cmd nicht mehr im Startup-Ordner) entfernen,
        nachnummerieren, Fehler nur als Hinweis – in beiden Startskripten."""
        fn = wintweaks.RESTORE_START
        reg = fn[fn.index("$base = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Group Policy'"):]
        self.assertIn("$s = [string]$entry.GetValue('Script')", reg)
        self.assertNotIn("Get-ItemProperty", reg)
        self.assertNotIn(").Script", fn)
        # eigener Name oder Altlast: okula-*.cmd, das nicht mehr im Startup-Ordner liegt (als Funktion, auch
        # für die Nachkontrolle nach einem Fehler)
        own = fn[fn.index("function Test-OkulaGpScript"):fn.index("function Get-OkulaGpLeft")]
        self.assertIn("$leaf = ($Script -split '[\\\\/]')[-1]", own)
        self.assertIn("$stale = ($leaf -like 'okula-*.cmd') -and -not (Test-Path -LiteralPath "
                      "(Join-Path $OkulaStartup $leaf))", own)
        self.assertIn("return (($Script -like \"*$OkulaName*\") -or $stale)", own)
        self.assertIn("if (Test-OkulaGpScript $s) {", reg)
        # leere GPO-Liste löschen, sonst nachnummerieren; danach die Liste der GPOs
        self.assertIn("Remove-Item -LiteralPath $gpo.PSPath -Recurse -Force -ErrorAction Stop", reg)
        self.assertIn("Update-OkulaGpNumbers $gpo.PSPath", reg)
        self.assertIn("if ($changed) { Update-OkulaGpNumbers $list }", reg)
        helper = fn[fn.index("function Update-OkulaGpNumbers"):fn.index("function Restore-OkulaStart")]
        self.assertIn("Sort-Object { [int]$_.PSChildName }", helper)
        self.assertIn("Rename-Item -LiteralPath $keys[$i].PSPath -NewName ([string]$i)", helper)
        # Fehler in der Registrierung: Hinweis, kein Abbruch
        self.assertNotIn("throw", reg)
        catch = reg[reg.index("} catch {"):]
        self.assertIn("$notes += ('Registrierung {0} nicht ganz aufgeräumt (ohne Wirkung)", catch)
        self.assertIn("Eintrag/Einträge von Okula-Startskripten in der Registrierung entfernt", reg)
        # gleich in „Windows anpassen“ und „Software installieren“
        self.assertIn("__RESTORE__", software.SCRIPT)
        for script in (wintweaks.build_script({"cortana"}), software.SCRIPT.replace("__RESTORE__", fn)):
            self.assertIn("function Update-OkulaGpNumbers", script)
            self.assertIn("$s = [string]$entry.GetValue('Script')", script)
            self.assertIn("$stale = ($leaf -like 'okula-*.cmd')", script)

    def test_password_never_in_log_or_plain(self):
        self.assertNotIn(PASSWORD, self.script)
        self.assertIn(base64.b64encode(PASSWORD.encode()).decode(), self.script)
        log_lines = [line for line in self.script.splitlines() if "Write-OkulaLog" in line or "throw" in line]
        self.assertTrue(log_lines)
        for line in log_lines:
            self.assertNotIn("$secret", line)
            self.assertNotIn("DefaultPassword", line)
        logon = next(body for lbl, body in self.steps.items() if lbl == "Automatische Anmeldung")
        self.assertIn("$secret = $null", logon)
        self.assertTrue(logon.rstrip().endswith("'Konto ' + $user"))            # Rückgabe ohne Passwort
        self.assertIn("nicht vorhanden – nichts gesetzt", logon)

    def test_self_cleanup_first(self):
        s = self.script
        first_step = s.index("Invoke-OkulaStep 'Startskript und Gruppenrichtlinie aufräumen'")
        delete = s.index('Remove-Item -LiteralPath (Join-Path $OkulaStartup "$OkulaName.ps1")')
        self.assertLess(delete, s.index("function Restore-OkulaStart"))
        self.assertLess(first_step, s.index("Invoke-OkulaStep 'Windows Update aus'"))
        self.assertIn(f"$OkulaName = '{deploy.TWEAK_NAME}'", s)
        self.assertIn(f"$saved = $file + '{deploy.TWEAK_AFTER}'", s)
        self.assertIn("Group Policy", s)
        self.assertIn("State\\Machine\\Scripts\\Startup", s)
        self.assertIn(r"C:\Windows\Temp\okula-windows-anpassen.log", s)

    def test_quoting_and_balance(self):
        self.assertEqual(wintweaks.ps_quote("a'b‘c"), "'a''b‘‘c'")
        self.assertIn("Explorer öffnet „Dieser PC“", self.script)
        self.assertEqual(self.script.count("{"), self.script.count("}"))
        self.assertEqual(self.script.count("("), self.script.count(")"))
        self.assertNotIn("„Test“", self.script)                     # Gerätename gefiltert (nur im Kommentar)
        self.assertIn("Gerät: PC-1 Test", self.script)

    @unittest.skipUnless(shutil.which("pwsh"), "braucht PowerShell (pwsh)")
    def test_powershell_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.ps1"
            path.write_text(self.script, encoding="utf-8-sig")
            cmd = ("$e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile("
                   f"'{path}', [ref]$null, [ref]$e); $e | ForEach-Object {{ $_.ToString() }}")
            out = subprocess.run(["pwsh", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.stdout.strip(), "")


class LaterCleanupTest(unittest.TestCase):
    """Nachlauf: geplante Aufgabe nach der ersten Anmeldung, entfernt die Apps nochmals und sich selbst."""

    def setUp(self):
        self.sel = {"later_cleanup", "apps_ads", "apps_bing", "cortana"}
        self.script = wintweaks.build_script(self.sel, device="PC-1", created=0)
        body = steps(self.script)[wintweaks.BY_KEY["later_cleanup"].label]
        self.body = body
        self.later = base64.b64decode(re.search(r"FromBase64String\('([A-Za-z0-9+/=]+)'\)", body).group(1)).decode()

    def test_task_registered_once_after_logon(self):
        b = self.body
        self.assertIn("New-ScheduledTaskTrigger -AtLogOn", b)
        self.assertIn(f"$trigger.Delay = 'PT{wintweaks.LATER_DELAY_MIN}M'", b)
        self.assertIn(".AddDays(30)", b)                                          # läuft er nie: Windows löscht ihn
        self.assertIn("-DeleteExpiredTaskAfter", b)
        self.assertIn("New-ScheduledTaskPrincipal -UserId 'S-1-5-18'", b)
        self.assertIn(f"Join-Path $folder '{wintweaks.LATER_FILE}'", b)
        self.assertIn("Text.UTF8Encoding $true", b)                               # mit BOM für PowerShell 5.1
        self.assertEqual(self.later, wintweaks.build_later_script(self.sel, "PC-1", created=0))

    def test_later_script_removes_apps_and_itself(self):
        s = self.later
        self.assertIn("Remove-OkulaApps @('Microsoft.Bing*')", s)
        self.assertIn("'5319275A.WhatsAppDesktop'", s)
        self.assertNotIn("AllowCortana", s)                                       # nur Store-Apps
        self.assertNotIn("Restore-OkulaStart", s)                                 # kein Startskript
        self.assertNotIn("Register-ScheduledTask", s)
        fin = s.rindex("\n} finally {")
        self.assertLess(s.index("Remove-OkulaApps @('Microsoft.Bing*')"), fin)
        self.assertGreater(s.index("Unregister-ScheduledTask -TaskName $OkulaTask"), fin)
        self.assertGreater(s.index("Remove-Item -LiteralPath $PSCommandPath"), fin)
        self.assertIn(f"$OkulaTask = '{wintweaks.LATER_TASK}'", s)
        self.assertIn(f"$OkulaName = '{deploy.TWEAK_NAME}'", s)                   # gleiches Protokoll
        for keep in wintweaks.PROTECTED:
            self.assertIn(f"'{keep}'", s)
        self.assertEqual(s.count("{"), s.count("}"))
        self.assertEqual(s.count("("), s.count(")"))

    def test_ascii_where_windows_starts_it(self):
        for text in (wintweaks.LATER_TASK, wintweaks.LATER_FILE):
            self.assertTrue(text.isascii(), text)
        arg_line = next(line for line in self.body.splitlines() if "New-ScheduledTaskAction" in line)
        self.assertTrue(arg_line.isascii(), arg_line)

    def test_without_apps_nothing_to_do(self):
        body = steps(wintweaks.build_script({"later_cleanup", "cortana"}))[wintweaks.BY_KEY["later_cleanup"].label]
        self.assertNotIn("Register-ScheduledTask", body)
        self.assertIn("kein Nachlauf", body)

    def test_no_password_in_later_script(self):
        script = wintweaks.build_script(wintweaks.template_keys("Player"), "Okula", PASSWORD)
        body = steps(script)[wintweaks.BY_KEY["later_cleanup"].label]
        later = base64.b64decode(re.search(r"FromBase64String\('([A-Za-z0-9+/=]+)'\)", body).group(1)).decode()
        self.assertNotIn(base64.b64encode(PASSWORD.encode()).decode(), later)
        self.assertNotIn("DefaultPassword", later)

    @unittest.skipUnless(shutil.which("pwsh"), "braucht PowerShell (pwsh)")
    def test_powershell_parses(self):
        for text in (self.script, self.later):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "s.ps1"
                path.write_text(text, encoding="utf-8-sig")
                cmd = ("$e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile("
                       f"'{path}', [ref]$null, [ref]$e); $e | ForEach-Object {{ $_.ToString() }}")
                out = subprocess.run(["pwsh", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                                     timeout=60)
                self.assertEqual(out.stdout.strip(), "")


class StartMechanismTest(unittest.TestCase):
    """Startskript der lokalen Gruppenrichtlinie auf einer Probe-Windows-Partition (Verzeichnis)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "Windows/System32/config").mkdir(parents=True)
        (self.root / "Windows/System32/config/SYSTEM").write_bytes(b"regf")
        self.gp = self.root / "Windows/System32/GroupPolicy"

    def tearDown(self):
        self.tmp.cleanup()

    def test_fresh_windows(self):
        res = deploy.install_startup_script(self.root, "Write-Host 1\n")
        self.assertEqual(res, {"replaced": False, "gpo": False, "version": 1})
        gpt = (self.gp / "gpt.ini").read_bytes().decode()
        self.assertIn("[General]\r\n", gpt)
        self.assertIn(f"gPCMachineExtensionNames=[{deploy.SCRIPTS_CSE}{deploy.SCRIPTS_TOOL}]\r\n", gpt)
        self.assertIn("Version=1\r\n", gpt)
        raw = (self.gp / "Machine/Scripts/scripts.ini").read_bytes()
        self.assertTrue(raw.startswith(b"\xff\xfe"))                                   # UTF-16 wie gpedit
        self.assertEqual(raw[2:].decode("utf-16-le"), "[Startup]\r\n0CmdLine=okula-windows-anpassen.cmd\r\n"
                                                      "0Parameters=\r\n")
        startup = self.gp / "Machine/Scripts/Startup"
        self.assertEqual((startup / TWEAK_PS1).read_bytes(), b"\xef\xbb\xbfWrite-Host 1\r\n")
        cmd = (startup / deploy.TWEAK_CMD).read_bytes()
        self.assertTrue(cmd.isascii())
        self.assertIn(b'-ExecutionPolicy Bypass -File "%~dp0okula-windows-anpassen.ps1"', cmd)
        self.assertIn(b'del /f /q "%~f0"', cmd)                                           # Notfall: räumt auf
        self.assertIn(b"FEHLER", cmd)
        # nichts von vorher → nach dem Lauf löschen (keine „nachher“-Dateien)
        self.assertFalse((self.gp / ("gpt.ini" + deploy.TWEAK_AFTER)).exists())
        self.assertFalse((self.gp / ("Machine/Scripts/scripts.ini" + deploy.TWEAK_AFTER)).exists())

    def test_existing_policy_kept_and_restored(self):
        (self.gp / "Machine/Scripts").mkdir(parents=True)
        (self.gp / "Machine/Registry.pol").write_bytes(b"PReg\x01\x00\x00\x00")
        orig_gpt = ("[General]\r\ngPCFunctionalityVersion=2\r\ngPCMachineExtensionNames=[{35378EAC-683F-11D2-A89A-"
                    "00C04FBBCFA2}{D02B1F72-3407-48AE-BA88-E8213C6761F1}]\r\ngPCUserExtensionNames=[{X}]\r\n"
                    "Version=131074\r\n").encode()
        (self.gp / "gpt.ini").write_bytes(orig_gpt)
        orig_ini = "\r\n[Startup]\r\n0CmdLine=firma.cmd\r\n0Parameters=/q\r\n[Shutdown]\r\n0CmdLine=aus.cmd\r\n" \
                   "0Parameters=\r\n"
        orig_ini_bytes = b"\xff\xfe" + orig_ini.encode("utf-16-le")
        (self.gp / "Machine/Scripts/scripts.ini").write_bytes(orig_ini_bytes)
        res = deploy.install_startup_script(self.root, "A")
        self.assertEqual(res, {"replaced": False, "gpo": True, "version": 131075})       # Computer-Teil +1
        gpt = (self.gp / "gpt.ini").read_text()
        self.assertIn("gPCMachineExtensionNames=[{35378EAC-683F-11D2-A89A-00C04FBBCFA2}{D02B1F72-3407-48AE-BA88-"
                      f"E8213C6761F1}}][{deploy.SCRIPTS_CSE}{deploy.SCRIPTS_TOOL}]", gpt)
        self.assertIn("gPCUserExtensionNames=[{X}]", gpt)
        self.assertIn("Version=131075", gpt)
        ini = (self.gp / "Machine/Scripts/scripts.ini").read_bytes()[2:].decode("utf-16-le")
        self.assertIn("0CmdLine=firma.cmd\r\n0Parameters=/q\r\n1CmdLine=okula-windows-anpassen.cmd\r\n"
                      "1Parameters=\r\n[Shutdown]\r\n0CmdLine=aus.cmd", ini)
        # Stand nach dem Lauf: Originale, gpt.ini mit Version +2 (Windows verarbeitet die Richtlinie neu)
        self.assertEqual((self.gp / ("Machine/Scripts/scripts.ini" + deploy.TWEAK_AFTER)).read_bytes(),
                         orig_ini_bytes)
        after = (self.gp / ("gpt.ini" + deploy.TWEAK_AFTER)).read_bytes()
        self.assertEqual(after, orig_gpt.replace(b"Version=131074", b"Version=131076"))
        self.assertEqual((self.gp / "Machine/Registry.pol").read_bytes(), b"PReg\x01\x00\x00\x00")
        # erneut senden: nur das Skript wird ersetzt, kein zweiter Eintrag, Originale bleiben
        res = deploy.install_startup_script(self.root, "B")
        self.assertEqual(res, {"replaced": True, "gpo": True, "version": 131075})
        ini2 = (self.gp / "Machine/Scripts/scripts.ini").read_bytes()[2:].decode("utf-16-le")
        self.assertEqual(ini2, ini)
        self.assertEqual((self.gp / ("gpt.ini" + deploy.TWEAK_AFTER)).read_bytes(), after)
        self.assertEqual((self.gp / "Machine/Scripts/Startup" / TWEAK_PS1).read_bytes(), b"\xef\xbb\xbfB")

    def test_existing_ansi_scripts_ini_and_case(self):
        (self.gp / "MACHINE/scripts").mkdir(parents=True)
        (self.gp / "GPT.INI").write_bytes(b"[General]\r\nVersion=65535\r\n")
        (self.gp / "MACHINE/scripts/Scripts.ini").write_bytes(b"[Shutdown]\r\n0CmdLine=x.cmd\r\n0Parameters=\r\n")
        res = deploy.install_startup_script(self.root, "A")
        self.assertEqual(res["version"], 1)                                     # Überlauf: Computer-Teil neu
        self.assertEqual(sorted(p.name for p in self.gp.iterdir()), ["GPT.INI", "GPT.INI" + deploy.TWEAK_AFTER,
                                                                     "MACHINE"])
        ini = (self.gp / "MACHINE/scripts/Scripts.ini").read_bytes()
        self.assertEqual(ini, b"[Shutdown]\r\n0CmdLine=x.cmd\r\n0Parameters=\r\n[Startup]\r\n"
                              b"0CmdLine=okula-windows-anpassen.cmd\r\n0Parameters=\r\n")
        self.assertTrue((self.gp / "MACHINE/scripts/Startup" / TWEAK_PS1).is_file())

    def test_helpers(self):
        self.assertEqual(deploy.merge_extensions(""), f"[{deploy.SCRIPTS_CSE}{deploy.SCRIPTS_TOOL}]")
        merged = deploy.merge_extensions(f"[{deploy.SCRIPTS_CSE}{{AAAAAAAA-0000-0000-0000-000000000000}}]")
        self.assertEqual(merged, f"[{deploy.SCRIPTS_CSE}{deploy.SCRIPTS_TOOL}{{AAAAAAAA-0000-0000-0000-"
                                 "000000000000}]")
        self.assertEqual(deploy.merge_extensions(merged), merged)
        self.assertEqual(deploy.bump_version(0x00020005, 2), 0x00020007)
        self.assertEqual(deploy.bump_version(0x0002FFFF, 1), 0x00020001)
        self.assertFalse(deploy.scripts_ini_has("[Shutdown]\r\n0CmdLine=okula-windows-anpassen.cmd\r\n"))
        self.assertTrue(deploy.scripts_ini_has("[startup]\r\n3cmdline=C:\\x\\okula-windows-anpassen.cmd\r\n"))

    def test_link_refused(self):
        (self.root / "anderswo").mkdir()
        (self.gp).symlink_to(self.root / "anderswo")
        with self.assertRaises(deploy.ImagingError):
            deploy.install_startup_script(self.root, "A")


class FakeMounts:
    def __init__(self, roots, error=None):
        self.roots, self.error = roots, error

    def __call__(self, write=False):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return None

    def get(self, dev):
        if self.error:
            raise deploy.ImagingError(self.error)
        return self.roots[dev]


class TweakAgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.parts = [{"path": "/dev/sda3", "fstype": "ntfs", "size": 1 << 35}]

    def tearDown(self):
        self.tmp.cleanup()

    def run_tweak(self, mounts):
        with mock.patch.object(deploy, "_candidates", lambda disk: self.parts), \
                mock.patch.object(deploy.filebackup, "Mounts", mounts), \
                mock.patch.object(deploy.subprocess, "run"):
            return deploy.tweak({"disk": "/dev/sda", "script": "Write-Host 1"}, log=lambda *_a: None)

    def test_no_windows_refused(self):
        with self.assertRaisesRegex(deploy.ImagingError, "Kein Windows auf /dev/sda gefunden"):
            self.run_tweak(FakeMounts({"/dev/sda3": self.root}))
        self.assertEqual(list(self.root.iterdir()), [])                         # nichts angelegt

    def test_fast_startup_message(self):
        msg = "Windows ist im Ruhezustand bzw. Schnellstart – Windows starten und vollständig herunterfahren"
        with self.assertRaisesRegex(deploy.ImagingError, "Ruhezustand bzw. Schnellstart"):
            self.run_tweak(FakeMounts({}, msg))

    def test_windows_gets_script(self):
        (self.root / "Windows/System32/config").mkdir(parents=True)
        (self.root / "Windows/System32/config/SYSTEM").write_bytes(b"regf")
        res = self.run_tweak(FakeMounts({"/dev/sda3": self.root}))
        self.assertEqual((res["type"], res["part"], res["state"], res["replaced"]), ("done", "/dev/sda3", "installed",
                                                                                    False))
        self.assertTrue((self.root / "Windows/System32/GroupPolicy/Machine/Scripts/Startup" /
                         TWEAK_PS1).is_file())
        with self.assertRaisesRegex(deploy.ImagingError, "Keine Einstellungen"):
            deploy.tweak({"disk": "/dev/sda", "script": " "})


class TweakJobTest(unittest.TestCase):
    def test_job_log_without_password(self):
        script = wintweaks.build_script(wintweaks.template_keys("Player"), "Okula", PASSWORD)
        sent = {}

        def fake(ip, key, disk, s, port):
            sent["script"] = s
            return {"type": "done", "part": "/dev/sda3", "state": "generalized", "replaced": False, "gpo": True}

        results = []
        jm = jobs.JobManager()
        with mock.patch.object(agentclient, "tweak", fake):
            job = jm.start("dev", "tweak", "/dev/sda", "Windows anpassen (Vorlage Player)",
                           jobs.tweak_work("127.0.0.1", b"k", 1, "/dev/sda", script,
                                           wintweaks.describe_lines(wintweaks.template_keys("Player"), "Okula"),
                                           lambda j, p, e: results.append(e)))
            for _ in range(100):
                if not job.running:
                    break
                time.sleep(0.05)
        self.assertEqual(job.state, jobs.DONE)
        self.assertEqual(results, [None])
        self.assertEqual(sent["script"], script)
        log = "\n".join(job.log)
        self.assertEqual(job.label, "Windows anpassen")
        self.assertIn("Einstellungen werden übertragen …", log)
        self.assertIn("vorhandene lokale Gruppenrichtlinie bleibt erhalten", log)
        self.assertIn("generalisiert", log)
        self.assertIn("automatisch als „Okula“", log)
        self.assertNotIn(PASSWORD, log)
        self.assertNotIn(base64.b64encode(PASSWORD.encode()).decode(), log)

    def test_old_agent(self):
        class Sock:
            def __enter__(self):
                return self

            def __exit__(self, *_a):
                return None

            def settimeout(self, _t):
                pass

        with mock.patch.object(agentclient, "_connect", lambda *a: Sock()), \
                mock.patch.object(agentclient.wire, "send_json", lambda *a: None), \
                mock.patch.object(agentclient.wire, "recv_json",
                                  lambda *a: {"type": "error", "message": "Unbekannter Befehl: tweak"}):
            with self.assertRaisesRegex(agentclient.AgentError, "Agent zu alt"):
                agentclient.tweak("127.0.0.1", b"k", "/dev/sda", "x", 1)


def gtk_available() -> bool:
    """GTK mit Bildschirm? Erst in einem eigenen Prozess prüfen (ohne Meldungen auf stderr)."""
    probe = ("import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk; "
             "raise SystemExit(0 if Gtk.init_check(None)[0] else 1)")
    try:
        if subprocess.run([sys.executable, "-c", probe], capture_output=True, timeout=30).returncode != 0:
            return False
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk
        return bool(Gtk.init_check(None)[0])
    except (ImportError, ValueError, TypeError, OSError, subprocess.TimeoutExpired):
        return False


@unittest.skipUnless(gtk_available(), "braucht GTK mit Bildschirm")
class DialogTest(unittest.TestCase):
    def test_templates_set_checks_and_autologon_blocks_send(self):
        from okula_recovery.automation_tab import WindowsTweakDialog
        dlg = WindowsTweakDialog(None, "PC-1")
        try:
            self.assertEqual(set(dlg.checks), set(wintweaks.KEYS))
            self.assertFalse(dlg.btn.get_sensitive())                     # nichts gewählt
            dlg.combo.set_active_id("Player")
            self.assertEqual(dlg.selected(), set(wintweaks.template_keys("Player")))
            self.assertEqual(dlg.state.get_text(), "Vorlage: Player")
            self.assertFalse(dlg.btn.get_sensitive())                     # automatische Anmeldung ohne Felder
            dlg.user.set_text("Okula")
            dlg.password.set_text("x")
            self.assertTrue(dlg.btn.get_sensitive())
            self.assertEqual(dlg.credentials(), ("Okula", "x"))
            dlg.checks["cortana"].set_active(False)
            self.assertEqual(dlg.state.get_text(), "Vorlage: Player (geändert)")
            dlg.combo.set_active_id("Laptop")
            self.assertEqual(dlg.selected(), set(wintweaks.template_keys("Laptop")))
            self.assertFalse(dlg.user.get_sensitive())
            dlg.combo.set_active_id("Clean")
            self.assertEqual(dlg.selected(), set(wintweaks.template_keys("Clean")))
            self.assertTrue(dlg.btn.get_sensitive())
            self.assertIn("Enterprise", dlg.checks["no_reinstall"].get_tooltip_text())
            self.assertFalse(dlg.checks["win_calc"].get_active())                     # Windows-Programme aus
            self.assertIn("Achtung", dlg.checks["win_codecs"].get_tooltip_text())
            dlg.combo.set_active_id("Keine")
            self.assertEqual(dlg.selected(), set())
            self.assertFalse(dlg.btn.get_sensitive())
        finally:
            dlg.destroy()


if __name__ == "__main__":
    unittest.main()
