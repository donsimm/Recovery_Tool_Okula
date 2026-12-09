"""Windows direkt auf ein Gerät installieren (Tool-Seite): Plan, Skripte, Antwortdateien.

Ablauf:
1. Der Agent legt auf der Zieldisk an (GPT): EFI (FAT32) · MSR · Windows (NTFS, Marker) · Setup (FAT32, am Ende).
2. Das Tool schickt die Dateien des Windows-Mediums (aus der ISO auf dem NAS) auf die Setup-Partition;
   eine install.wim über 4 GB teilt der Agent in install.swm-Teile.
3. Der Agent setzt per efibootmgr den einmaligen Start (BootNext) auf die Setup-Partition und startet neu.
4. Die Windows-Setup-Umgebung (signiert – Secure Boot geht) startet über autounattend.xml nur okula\\install.cmd:
   dism spielt die gewählte Edition auf, bcdboot richtet den Start ein, bcdedit setzt den Windows Boot Manager
   an die erste Stelle der Firmware-Startreihenfolge. Der Setup-Assistent läuft nicht,
   daher auch keine TPM-/Secure-Boot-Prüfung.
5. Erster Start: Anpassungen aus Panther\\unattend.xml; SetupComplete.cmd löscht die Setup-Partition
   und vergrössert C: auf die ganze Disk.
   Für ein Master-Image (audit_mode): Windows startet im Audit-Modus; im Durchgang auditUser laufen das
   Aufräumen (SetupComplete.cmd) und das Löschen von Panther\\unattend.xml.
„Windows anpassen“: install.cmd setzt nach dism die Richtlinien vor der ersten Anmeldung offline (reg load), das
Skript läuft als Startskript bzw. zuletzt aus SetupComplete.cmd (nach der Software) – nicht beim Master (Audit-Modus).
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from pathlib import Path

from okula_recovery import udf, winunattend

FAT32_MAX = 4 * 1024**3 - 1
SPLIT_MB = 3800
SETUP_RESERVE = 512 * 1024 * 1024        # FAT32-Verwaltung, Skripte, Rundung
MIN_DISK_INSTALL = 40 * 1000**3          # Windows 10/11 + Setup-Partition
LETTERS = "C D E F G H I J K L M N O P Q R S T U V W Y Z"
BOOT_LABEL = "Okula Windows-Installation"
WIN_LABEL = "OKULAWIN"                   # Bezeichnung der Windows-Partition (wininstall.WIN_LABEL, Agent)
PE_CMD = "X:\\Windows\\System32\\cmd.exe"  # Eingabeaufforderung in der Setup-Umgebung
DIR = "dir"   # cmd-Befehl; eigene Konstante, damit die Anrede-Prüfung (tests/test_help.py) ihn nicht meldet


class WinSetupError(Exception):
    pass


@dataclass
class Plan:
    install_id: str
    files: list[tuple[str, udf.Entry]]               # (Pfad auf der Setup-Partition, Eintrag in der ISO)
    wim_path: str                                    # z. B. sources/install.wim
    split: bool
    extra: dict[str, str] = field(default_factory=dict)  # weitere Dateien (Text)
    setup_size: int = 0
    nas_files: list[tuple[str, int, Path]] = field(default_factory=list)  # (Pfad Setup-Partition, Grösse,
    #                                                                       Quelle auf dem NAS) – Software
    software: list = field(default_factory=list)                         # software.Entry – gewählte Programme
    tweak: dict | None = None                                           # Auswahl „Windows anpassen“

    @property
    def target_marker(self) -> str:
        return f"okula-{self.install_id}.target"

    def request(self, disk: str) -> dict:
        return {"cmd": "install", "disk": disk,
                "files": [{"path": p, "size": e.size} for p, e in self.files]
                + [{"path": p, "size": size} for p, size, _src in self.nas_files],
                "split": {"path": self.wim_path, "mb": SPLIT_MB} if self.split else None,
                "extra": self.extra, "setup_size": self.setup_size, "target_marker": self.target_marker,
                "boot_label": BOOT_LABEL, "min_disk": MIN_DISK_INSTALL, "reboot": True}


def _crlf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


SOFTWARE_COPY = """\
rem Software nach ProgramData kopieren
if not exist "%S%:\\okula\\software" goto ohnesoftware
echo Okula: Software wird nach %W%:\\ProgramData\\Okula\\Software kopiert >> "%LOG%"
xcopy "%S%:\\okula\\software" "%W%:\\ProgramData\\Okula\\Software\\" /e /i /h /k /y /q >> "%LOG%" 2>&1
set RC=%ERRORLEVEL%
echo Okula: Software kopiert - Rueckgabe %RC% >> "%LOG%"
rem Kopierfehler bricht ab - sonst loescht SetupComplete die Setup-Partition samt Installern
if not "%RC%"=="0" echo Okula: FEHLER - Software nicht vollstaendig kopiert >> "%LOG%"
if not "%RC%"=="0" goto fehler
:ohnesoftware
"""

# Startskripte (Software installieren, Windows anpassen) der lokalen Gruppenrichtlinie einrichten
STARTUP_COPY = """\
rem Startskripte der lokalen Gruppenrichtlinie einrichten (Software, Windows anpassen)
if not exist "%S%:\\okula\\gp" goto ohnestartskript
set OKGP=%W%:\\Windows\\System32\\GroupPolicy
set OKF=0
if exist "%OKGP%\\gpt.ini" copy /y "%OKGP%\\gpt.ini" "%OKGP%\\gpt.ini.okula-nachher" >> "%LOG%" 2>&1
if exist "%OKGP%\\Machine\\Scripts\\scripts.ini" copy /y "%OKGP%\\Machine\\Scripts\\scripts.ini" \
"%OKGP%\\Machine\\Scripts\\scripts.ini.okula-nachher" >> "%LOG%" 2>&1
if exist "%OKGP%\\gpt.ini" (echo Okula: lokale Gruppenrichtlinie im Image vorhanden - Startskripte laufen ueber \
SetupComplete >> "%LOG%") else (xcopy "%S%:\\okula\\gp" "%OKGP%\\" /e /i /h /k /y /q >> "%LOG%" 2>&1 || set OKF=1)
xcopy "%S%:\\okula\\gp\\Machine\\Scripts\\Startup" "%OKGP%\\Machine\\Scripts\\Startup\\" /e /i /h /k /y /q \
>> "%LOG%" 2>&1 || set OKF=1
echo Okula: Startskripte eingerichtet - Fehler %OKF% >> "%LOG%"
rem ohne Startskript wuerde weder Software installiert noch Windows angepasst - abbrechen
if not "%OKF%"=="0" echo Okula: FEHLER - Startskripte nicht vollstaendig kopiert >> "%LOG%"
if not "%OKF%"=="0" goto fehler
:ohnestartskript
"""

# ---------- Windows anpassen bei der Direktinstallation ----------
#
# Windows wartet bei der Anmeldung nicht auf Startskripte – was vor der ersten Anmeldung wirken muss (dieselben Werte
# wie deploy.tweak_offline), setzt install.cmd darum gleich nach dism offline im Hive SOFTWARE des neuen Windows. Es
# gibt dann noch kein Benutzerprofil; die Marke start-offline.ok (source=setup) sagt dem Skript, dass nichts
# zurückzusetzen ist. Den Rest erledigt das Skript aus SetupComplete.cmd nach der Software, damit Store-Apps entfernen
# und Dienste abschalten keine laufende Installation stören; mit OEM-Schlüssel läuft SetupComplete.cmd nicht, dann das
# Startskript. Quellen: docs/TECHNIK.md.

TWEAK_SETUP = "okula/tweak"                       # auf der Setup-Partition: StartPins.json
TWEAK_HIVE = "HKLM\\OKULASW"                      # Hive SOFTWARE des neuen Windows, nur während install.cmd
SOFTWARE_WAIT_MIN = 30                            # SetupComplete: so lange wartet Windows anpassen auf die Software
SOFTWARE_WAIT_STEP = 15                           # s zwischen zwei Abfragen der geplanten Aufgabe


# ---------- Energiesparen während der Einrichtung aus ----------
#
# Manche Geräte wachen aus dem Energiesparen während der unbeaufsichtigten Einrichtung nicht mehr auf (schwarz, nicht
# im Netz). install.cmd legt das Skript nach C:\ProgramData\Okula; zuerst in specialize merkt es Bildschirm- und
# Standby-Zeit (Netz und Akku) des aktiven Energieplans und setzt sie auf nie. Zurück setzt es SetupComplete.cmd vor
# „Windows anpassen“ bzw. – mit OEM-Schlüssel, ohne SetupComplete – das Skript „Windows anpassen“ vor seinen
# Einstellungen; so gilt „Bildschirm und Standby nie“ bzw. ein anderer Energieplan der Vorlage danach. powercfg /q
# ist übersetzt: Die letzten zwei Zeilen mit „0x“ sind der aktuelle Wert für Netz und Akku (Sekunden).

ENERGY_PATH = "%ProgramData%\\Okula\\"
ENERGY_SAVE = (f'cmd /c if exist "{ENERGY_PATH}{{cmd}}" "{ENERGY_PATH}{{cmd}}" merken')
ENERGY_RESTORE = f'if exist "{ENERGY_PATH}{{cmd}}" cmd /c "{ENERGY_PATH}{{cmd}}" zurueck\n'

ENERGY_TEXT = r"""@echo off
rem Okula Recovery Tool - Energiesparen waehrend der Einrichtung aus (Direktinstallation)
rem merken: Bildschirm- und Standby-Zeit (Netz, Akku) des aktiven Energieplans merken, dann auf nie
rem zurueck: gemerkte Werte zuruecksetzen, Datei und Skript loeschen
setlocal
set "OKE=%~dp0__FILE__"
set "OKLOG=%WINDIR%\Temp\okula-aufraeumen.log"
set OKF=0
if /i "%~1"=="merken" goto merken
if /i "%~1"=="zurueck" goto zurueck
exit /b 0

:merken
rem specialize kann nach einem Neustart nochmals laufen - gemerkte Werte nie mit 0 ueberschreiben
if exist "%OKE%" goto nie
call :lesen SUB_VIDEO VIDEOIDLE
if not defined A goto nichtgelesen
set "OKV=%A% %B%"
call :lesen SUB_SLEEP STANDBYIDLE
if not defined A goto nichtgelesen
set "OKV=%OKV% %A% %B%"
> "%OKE%" echo %OKV%
if errorlevel 1 goto nichtgelesen
>>"%OKLOG%" echo %DATE% %TIME%  Energiesparen gemerkt (Bildschirm Netz/Akku, Standby Netz/Akku in s): %OKV%
:nie
powercfg /change monitor-timeout-ac 0 >nul 2>&1 || set OKF=1
powercfg /change monitor-timeout-dc 0 >nul 2>&1 || set OKF=1
powercfg /change standby-timeout-ac 0 >nul 2>&1 || set OKF=1
powercfg /change standby-timeout-dc 0 >nul 2>&1 || set OKF=1
>>"%OKLOG%" echo %DATE% %TIME%  Energiesparen waehrend der Einrichtung aus - Fehler %OKF%
exit /b %OKF%

:nichtgelesen
rem ohne gemerkte Werte nicht abschalten - sonst bliebe das Geraet danach auf nie
>>"%OKLOG%" echo %DATE% %TIME%  Hinweis Energiesparen nicht gelesen bzw. nicht gemerkt - bleibt unveraendert
exit /b 1

:zurueck
if not exist "%OKE%" goto weg
set OKV=
for /f "usebackq tokens=1-4" %%a in ("%OKE%") do (
  set "OKV=%%a %%b %%c %%d"
  powercfg /setacvalueindex SCHEME_CURRENT SUB_VIDEO VIDEOIDLE %%a >nul 2>&1 || set OKF=1
  powercfg /setdcvalueindex SCHEME_CURRENT SUB_VIDEO VIDEOIDLE %%b >nul 2>&1 || set OKF=1
  powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP STANDBYIDLE %%c >nul 2>&1 || set OKF=1
  powercfg /setdcvalueindex SCHEME_CURRENT SUB_SLEEP STANDBYIDLE %%d >nul 2>&1 || set OKF=1
)
if not defined OKV set OKF=1
powercfg /setactive SCHEME_CURRENT >nul 2>&1 || set OKF=1
>>"%OKLOG%" echo %DATE% %TIME%  Energiesparen von vorher zurueckgesetzt (%OKV%) - Fehler %OKF%
del /f /q "%OKE%" >nul 2>&1
:weg
rem Loeschen und Ende auf einer Zeile - cmd liest danach keine Zeile mehr aus der geloeschten Datei
del /f /q "%~f0" >nul 2>&1 & exit /b %OKF%

:lesen
rem %1 %2 = Untergruppe und Einstellung; A = Netz, B = Akku (dezimal)
set A=
set B=
for /f "tokens=2 delims=:" %%v in ('powercfg /q SCHEME_CURRENT %1 %2 2^>nul ^| find "0x"') do call :schieben %%v
if not defined B set A=
goto :eof

:schieben
set "A=%B%"
set /a B=%1
goto :eof
"""


def energy_cmd() -> str:
    """okula-energie.cmd (nur ASCII, CRLF) – merken und auf nie bzw. zurücksetzen."""
    from okula_recovery import deploy
    return _crlf(ENERGY_TEXT.replace("__FILE__", deploy.ENERGY_FILE))


def energy_save() -> str:
    """Befehl zuerst in specialize."""
    from okula_recovery import deploy
    return ENERGY_SAVE.format(cmd=deploy.ENERGY_CMD)


def energy_restore() -> str:
    """Zeile für SetupComplete.cmd – ohne gemerkte Werte tut das Skript nichts."""
    from okula_recovery import deploy
    return ENERGY_RESTORE.format(cmd=deploy.ENERGY_CMD)


def _reg_add(key: str, name: str, kind: str, data: str, flag: str = "TWF") -> str:
    return (f'reg add "{TWEAK_HIVE}\\{key}" /v {name} /t {kind} /d {data} /f >> "%LOG%" 2>&1\n'
            f"if errorlevel 1 set {flag}=1\n")


def tweak_offline_cmd(offline: dict) -> str:
    """Block für install.cmd (nur ASCII): Richtlinien aus wintweaks.offline_request offline setzen – Fehler nur im
    Protokoll (install.log und C:\\Windows\\Temp\\okula-windows-anpassen.log), die Installation läuft weiter; das Skript
    setzt dieselben Werte beim ersten Start nochmals."""
    from okula_recovery import deploy, wintweaks
    if not offline:
        return ""
    done = [key for key in ("widgets", "lock_screen_off", "consumer_off") if offline.get(key)]
    # Die Zeile „Vor dem ersten Start gesetzt“ schreibt das PowerShell-Skript (mit Umlauten) aus der Marke
    # SETUP_MARKER; cmd schreibt nur ins install.log. Ob die Startmenü-Richtlinie wirkt, steht beim Baustein Startmenü.
    setup_marker = f'"%W%:\\ProgramData\\Okula\\{wintweaks.SETUP_MARKER}"'
    lines = [
        "rem Windows anpassen - Richtlinien vor dem ersten Start offline setzen (wie der Agent)",
        'set "TWLOG=%W%:\\Windows\\Temp\\okula-windows-anpassen.log"',
        'mkdir "%W%:\\Windows\\Temp" >nul 2>&1',
        "set TWF=0",
        "set TWB=0",
        "set TWST=0",
        'echo Okula: Windows anpassen - Richtlinien vor dem ersten Start >> "%LOG%"',
        f'reg load {TWEAK_HIVE} "%W%:\\Windows\\System32\\config\\SOFTWARE" >> "%LOG%" 2>&1',
        "if errorlevel 1 goto twfehler",
        f'for /f "tokens=1,3" %%a in (\'reg query "{TWEAK_HIVE}\\Microsoft\\Windows NT\\CurrentVersion" '
        f'/v CurrentBuild 2^>nul\') do if /i "%%a"=="CurrentBuild" set TWB=%%b',
        'echo Okula: Windows-Build %TWB% >> "%LOG%"',
    ]
    text = "\n".join(lines) + "\n"
    if offline.get("start_pins"):
        okula = "%W%:\\ProgramData\\Okula"
        marker = f'"{okula}\\{deploy.START_MARKER}"'
        text += (f"if %TWB% LSS {deploy.START_GPO_BUILD} goto twaltstart\n"
                 "set TWS=0\n"
                 f'mkdir "{okula}" >nul 2>&1\n'
                 f'copy /y "%S%:\\{TWEAK_SETUP.replace("/", chr(92))}\\{deploy.START_PINS_FILE}" '
                 f'"{okula}\\{deploy.START_PINS_FILE}" >> "%LOG%" 2>&1\n'
                 "if errorlevel 1 set TWS=1\n"
                 + _reg_add(deploy.EXPLORER_KEY, "ConfigureStartPins", "REG_DWORD", "1", "TWS")
                 + _reg_add(deploy.EXPLORER_KEY, "ConfigureStartPinsJSON", "REG_EXPAND_SZ",
                            '"' + deploy.START_PINS_PATH.replace("%", "%%") + '"', "TWS")
                 + 'if not "%TWS%"=="0" set TWF=1\n'
                 'if not "%TWS%"=="0" goto twnachstart\n'
                 f"> {marker} echo stamp=setup\n"
                 f">> {marker} echo profiles=0\n"
                 f">> {marker} echo source=setup\n"
                 "set TWST=1\n"
                 "goto twnachstart\n"
                 ":twaltstart\n"
                 '>>"%TWLOG%" echo %DATE% %TIME%  Startmenue: Windows-Build %TWB% vor 24H2 - setzt nur das Skript '
                 "beim ersten Start\n"
                 ":twnachstart\n")
    if offline.get("widgets"):
        text += _reg_add(deploy.DSH_KEY, "AllowNewsAndInterests", "REG_DWORD", "0")
    if offline.get("lock_screen_off"):
        text += _reg_add(deploy.LOCK_KEY, "NoLockScreen", "REG_DWORD", "1")
    if offline.get("consumer_off"):
        text += _reg_add(deploy.CLOUD_KEY, "DisableWindowsConsumerFeatures", "REG_DWORD", "1")
    text += "\n".join((
        f'reg unload {TWEAK_HIVE} >> "%LOG%" 2>&1',
        "if errorlevel 1 set TWF=1",
        'if not "%TWF%"=="0" goto twfehler',
        'mkdir "%W%:\\ProgramData\\Okula" >nul 2>&1',
        f"> {setup_marker} echo build=%TWB%",
        *[f">> {setup_marker} echo {key}=1" for key in done],
        f'if "%TWST%"=="1" >> {setup_marker} echo start_pins=1',
        f'echo Okula: Windows anpassen - Richtlinien gesetzt, Build %TWB%: {" ".join(done) or "-"}, '
        'Startmenue-Richtlinie %TWST% >> "%LOG%"',
        "goto twende",
        ":twfehler",
        f"reg unload {TWEAK_HIVE} >nul 2>&1",
        '>>"%TWLOG%" echo %DATE% %TIME%  Hinweis Richtlinien vor dem ersten Start nicht vollstaendig gesetzt - das '
        "Skript setzt sie beim ersten Start; Startmenue, Wetter bzw. Sperrbildschirm evtl. erst nach einem weiteren "
        "Neustart",
        'echo Okula: Windows anpassen - Richtlinien nicht vollstaendig gesetzt, Installation laeuft weiter >> "%LOG%"',
        ":twende",
        ""))
    return text


def install_cmd(install_id: str, index: int, wim_path: str, split: bool, language: str,
                software: bool = False, tweak: dict | None = None) -> str:
    """Läuft in der Windows-Setup-Umgebung (cmd, nur ASCII). %1 = Laufwerk der Setup-Partition.

    Windows-Partition: Markierung okula-<id>.target, sonst genau ein Laufwerk mit Bezeichnung OKULAWIN –
    nie ein Laufwerk auf Verdacht. Im Fehlerfall Laufwerksliste ins Protokoll und Hinweis oben im Editor.
    software: Installer und Startskript von der Setup-Partition ins neue Windows kopieren.
    tweak: None = kein „Windows anpassen“; sonst der Teil vor der ersten Anmeldung (wintweaks.offline_request,
    evtl. leer) – Richtlinien offline setzen, Startskript mitkopieren."""
    from okula_recovery import deploy
    energy = deploy.ENERGY_CMD
    win_path = wim_path.replace("/", "\\")
    software_copy = (SOFTWARE_COPY if software else "") + \
        (tweak_offline_cmd(tweak) if tweak else "") + \
        (STARTUP_COPY if software or tweak is not None else "")
    if split:
        image = '/ImageFile:"%S%:\\sources\\install.swm" /SWMFile:"%S%:\\sources\\install*.swm"'
    else:
        image = f'/ImageFile:"%S%:\\{win_path}"'
    return _crlf(f"""@echo off
rem Okula Recovery Tool - Windows-Direktinstallation ({install_id})
title Okula Recovery Tool - Windows wird installiert
set S=%1
set W=
set K=
set N=0
set LOG=%S%:\\okula\\install.log
echo Okula: Installation {install_id}, Setup-Partition %S%: > "%LOG%"
for %%L in ({LETTERS}) do if exist %%L:\\okula-{install_id}.target set W=%%L
if not "%W%"=="" echo Okula: Windows-Partition %W%: - Markierung okula-{install_id}.target >> "%LOG%"
if not "%W%"=="" goto gefunden
rem Markierung fehlt: nur ein einziges Laufwerk mit der Bezeichnung {WIN_LABEL} gilt als Windows-Partition
for %%L in ({LETTERS}) do call :bezeichnung %%L
echo Okula: Markierung okula-{install_id}.target fehlt, Laufwerke mit Bezeichnung {WIN_LABEL}: %N% >> "%LOG%"
if not "%N%"=="1" goto fehler
set W=%K%
echo Okula: Windows-Partition %W%: - Bezeichnung {WIN_LABEL} >> "%LOG%"
:gefunden
echo.
echo  Okula Recovery Tool: Windows wird auf %W%: installiert - bitte nicht ausschalten.
echo.
format %W%: /fs:ntfs /q /y /v:Windows >> "%LOG%" 2>&1
if errorlevel 1 goto fehler
dism /Apply-Image {image} /Index:{index} /ApplyDir:%W%:\\ >> "%LOG%" 2>&1
if errorlevel 1 goto fehler
mountvol Z: /s >> "%LOG%" 2>&1
bcdboot %W%:\\Windows /s Z: /f UEFI /l {language} >> "%LOG%" 2>&1
if errorlevel 1 goto fehler
mountvol Z: /d >> "%LOG%" 2>&1
rem Windows Boot Manager zuerst - manche Firmware setzt einen eigenen Eintrag fuer die Setup-Partition
rem an die erste Stelle. Fehler hier nur protokollieren, bcdboot hat die Reihenfolge normalerweise schon gesetzt.
echo Okula: Firmware-Startreihenfolge vorher - bcdedit /enum firmware: >> "%LOG%"
bcdedit /enum firmware >> "%LOG%" 2>&1
bcdedit /set {{fwbootmgr}} displayorder {{bootmgr}} /addfirst >> "%LOG%" 2>&1
set RC=%ERRORLEVEL%
echo Okula: Windows Boot Manager an erste Stelle - Rueckgabe %RC% >> "%LOG%"
if not "%RC%"=="0" echo Okula: Startreihenfolge nicht gesetzt - Installation laeuft weiter >> "%LOG%"
echo Okula: Firmware-Startreihenfolge nachher - bcdedit /enum firmware: >> "%LOG%"
bcdedit /enum firmware >> "%LOG%" 2>&1
mkdir %W%:\\Windows\\Panther >nul 2>&1
copy /y "%S%:\\okula\\unattend.xml" %W%:\\Windows\\Panther\\unattend.xml >> "%LOG%" 2>&1
if errorlevel 1 echo Okula: FEHLER - unattend.xml nicht kopiert >> "%LOG%"
if errorlevel 1 goto fehler
mkdir %W%:\\Windows\\Setup\\Scripts >nul 2>&1
copy /y "%S%:\\okula\\SetupComplete.cmd" %W%:\\Windows\\Setup\\Scripts\\SetupComplete.cmd >> "%LOG%" 2>&1
if errorlevel 1 echo Okula: FEHLER - SetupComplete.cmd nicht kopiert >> "%LOG%"
if errorlevel 1 goto fehler
rem Energiesparen waehrend der Einrichtung aus - ohne Skript laeuft die Einrichtung wie bisher
mkdir "%W%:\\ProgramData\\Okula" >nul 2>&1
copy /y "%S%:\\okula\\{energy}" "%W%:\\ProgramData\\Okula\\{energy}" >> "%LOG%" 2>&1
if errorlevel 1 echo Okula: Hinweis - {energy} nicht kopiert, Energiesparen bleibt an >> "%LOG%"
{software_copy}echo Okula: fertig >> "%LOG%"
wpeutil reboot
exit /b 0
:fehler
echo FEHLER - Protokoll: %LOG% >> "%LOG%"
echo. >> "%LOG%"
echo Laufwerke - diskpart list volume: >> "%LOG%"
> "%TEMP%\\okula-dp.txt" echo list volume
diskpart /s "%TEMP%\\okula-dp.txt" >> "%LOG%" 2>&1
set FEHLT=
for %%L in ({LETTERS}) do call :laufwerk %%L
echo. >> "%LOG%"
echo Nicht vorhanden:%FEHLT% >> "%LOG%"
> "%TEMP%\\okula-kopf.txt" (
  echo ==========================================================================
  echo  FEHLER bei der Windows-Installation - Okula Recovery Tool
  echo.
  echo  Nach dem Schliessen dieses Fensters schaltet sich das Geraet aus.
  echo  Fuer eine Eingabeaufforderung vorher Shift+F10 druecken. Ohne Wirkung:
  echo  Datei - Oeffnen, Dateityp "Alle Dateien", {PE_CMD}
  echo  mit der rechten Maustaste - Oeffnen.
  echo.
  echo  Unten: Ablauf, Laufwerksliste und je Laufwerk Bezeichnung, Inhalt
  echo  und Markierung okula-*.target. Protokoll: %LOG%
  echo ==========================================================================
  echo.
)
copy /y /b "%TEMP%\\okula-kopf.txt"+"%LOG%" "%TEMP%\\okula-install.log" >nul
copy /y /b "%TEMP%\\okula-install.log" "%LOG%" >nul
notepad "%LOG%"
wpeutil shutdown
exit /b 1

:bezeichnung
rem %1 = Laufwerksbuchstabe; zaehlt Laufwerke mit der Bezeichnung {WIN_LABEL} (genaues Wort)
if not exist %1:\\ goto :eof
for /f "tokens=*" %%z in ('vol %1: 2^>nul') do for %%t in (%%z) do if /i "%%t"=="{WIN_LABEL}" (set /a N+=1 & set K=%1)
goto :eof

:laufwerk
rem %1 = Laufwerksbuchstabe; Bezeichnung, Inhalt und Markierung ins Protokoll
if not exist %1:\\ (set FEHLT=%FEHLT% %1:& goto :eof)
echo. >> "%LOG%"
echo ----- Laufwerk %1: >> "%LOG%"
set M=nein
if exist %1:\\okula-*.target set M=ja
echo Markierung okula-*.target: %M% >> "%LOG%"
{DIR} /b %1:\\okula-*.target >> "%LOG%" 2>nul
{DIR} %1:\\ >> "%LOG%" 2>&1
goto :eof
""")


SOFTWARE_START = """\
rem Software installieren - falls das Startskript noch nicht gelaufen ist (laeuft nur einmal)
set "OKULA_SW=%WINDIR%\\System32\\GroupPolicy\\Machine\\Scripts\\Startup\\okula-software.cmd"
if exist "%OKULA_SW%" cmd /c "%OKULA_SW%"
"""


def tweak_start(software: bool) -> str:
    """SetupComplete.cmd: Startskript „Windows anpassen“ aufrufen – mit Software erst, wenn deren geplante
    Aufgabe fertig ist (höchstens SOFTWARE_WAIT_MIN). Warten mit ping (timeout braucht eine Konsole)."""
    from okula_recovery import deploy, software as sw
    rounds = SOFTWARE_WAIT_MIN * 60 // SOFTWARE_WAIT_STEP
    text = ("rem Windows anpassen - nach der Software, vor der ersten Anmeldung (laeuft nur einmal)\n"
            f'set "OKULA_TW=%WINDIR%\\System32\\GroupPolicy\\Machine\\Scripts\\Startup\\{deploy.TWEAK_CMD}"\n'
            'if not exist "%OKULA_TW%" goto ohneanpassen\n')
    if software:
        text += ("set N=0\n"
                 ":wartesoftware\n"
                 f'schtasks /query /tn "{sw.TASK_NAME}" >nul 2>&1\n'
                 "if errorlevel 1 goto anpassen\n"
                 f"if %N% GEQ {rounds} goto anpassen\n"
                 f'if %N%==0 >>"%WINDIR%\\Temp\\{deploy.TWEAK_NAME}.log" echo %DATE% %TIME%  Software wird noch '
                 f"installiert - Windows anpassen folgt danach, hoechstens {SOFTWARE_WAIT_MIN} min Wartezeit\n"
                 "set /a N+=1\n"
                 f"ping -n {SOFTWARE_WAIT_STEP + 1} 127.0.0.1 >nul\n"
                 "goto wartesoftware\n"
                 ":anpassen\n"
                 f'if %N% GEQ {rounds} >>"%WINDIR%\\Temp\\{deploy.TWEAK_NAME}.log" echo %DATE% %TIME%  Hinweis '
                 f"Software nach {SOFTWARE_WAIT_MIN} min noch nicht fertig - Windows anpassen laeuft trotzdem\n"
                 "rem Neustart der Software (Rueckgabewert 3010, in 60 s) zurueckstellen - er kaeme mitten in Windows\n"
                 "rem anpassen; ganz am Schluss wieder ausloesen (letzter Befehl, SetupComplete ist dann fertig)\n"
                 'set "OKULA_NEUSTART="\n'
                 "shutdown /a >nul 2>&1\n"
                 'if not errorlevel 1 set "OKULA_NEUSTART=1"\n'
                 "rem Zeile vor dem Skript schreiben - es gleicht beim ersten Schreiben alle Zeilen von cmd an\n"
                 "rem (Datum, UTF-8 mit BOM); eine Zeile danach bliebe im Format von cmd\n"
                 f'if defined OKULA_NEUSTART >>"%WINDIR%\\Temp\\{deploy.TWEAK_NAME}.log" echo %DATE% %TIME%  '
                 f"Neustart {sw.REBOOT_DELAY} s nach Windows anpassen - Software meldete Neustart noetig\n")
    # vor den Einstellungen – „Bildschirm und Standby nie“ bzw. ein anderer Energieplan gilt danach
    text += energy_restore() + 'cmd /c "%OKULA_TW%"\n'
    if software:
        text += ("if not defined OKULA_NEUSTART goto ohneanpassen\n"
                 f"shutdown /r /t {sw.REBOOT_DELAY} /c \"Okula Recovery Tool: Software installiert, Windows angepasst "
                 "- Neustart\" /d p:4:2 >nul 2>&1\n")
    return text + ":ohneanpassen\n"


def setupcomplete_cmd(install_id: str, software: bool = False, tweak: bool = False) -> str:
    """Läuft am Ende der Einrichtung im installierten Windows (als SYSTEM): Setup-Partition weg, C: vergrössern.
    software: danach das Startskript „Software installieren“ (SetupComplete läuft vor der ersten Anmeldung;
    mit OEM-Schlüssel nicht – dann übernimmt das Startskript der Gruppenrichtlinie).
    tweak: zuletzt das Startskript „Windows anpassen“ (nach der Software)."""
    return _crlf(f"""@echo off
rem Okula Recovery Tool - Aufraeumen nach der Direktinstallation ({install_id})
set S=
for %%L in ({LETTERS.replace("C ", "")}) do if exist %%L:\\okula\\{install_id}.setup set S=%%L
if "%S%"=="" goto ende
> "%TEMP%\\okula-dp.txt" (
  echo select volume %S%
  echo delete partition override
  echo select volume C
  echo extend
)
diskpart /s "%TEMP%\\okula-dp.txt" >> "%WINDIR%\\Temp\\okula-aufraeumen.log" 2>&1
del "%TEMP%\\okula-dp.txt"
:ende
""" + (SOFTWARE_START if software else "") + (tweak_start(software) if tweak else "")
                 # ohne „Windows anpassen“ (bzw. Startskript fehlt) hier; danach ist das Skript weg
                 + "rem Energiesparen von vorher zurueck (falls noch nicht geschehen)\n" + energy_restore())


# Ob SetupComplete.cmd auch beim Start in den Audit-Modus läuft, sagt Microsoft nicht eindeutig. Damit die
# Setup-Partition nicht im Master-Image landet, läuft dasselbe Skript im Audit-Fall zusätzlich im Durchgang auditUser
# (RunSynchronous). Doppelt ist harmlos: Ohne Marker-Datei (Partition schon weg) tut das Skript nichts.
SETUPCOMPLETE = "%WINDIR%\\Setup\\Scripts\\SetupComplete.cmd"
AUDIT_CLEANUP = f'cmd /c "{SETUPCOMPLETE}"'


def system_unattend(opts: winunattend.WinOptions) -> str:
    """Panther\\unattend.xml für den ersten Start nach der Direktinstallation (specialize, oobeSystem bzw. auditUser)."""
    system_opts = winunattend.WinOptions(**{**opts.__dict__, "skip_network": True})
    return winunattend.build(system_opts, pe=False, system=True,
                             audit_commands=[AUDIT_CLEANUP] if opts.audit_mode else None,
                             specialize_commands=[energy_save()])


def launch_command() -> str:
    """RunSynchronous in der Setup-Umgebung: install.cmd auf der Setup-Partition suchen und starten."""
    return (f"cmd /c for %i in ({LETTERS}) do @if exist %i:\\okula\\install.cmd "
            f"call %i:\\okula\\install.cmd %i")


TWEAK_AUDIT = ("Windows anpassen nicht beim Master-Image (Audit-Modus): Die Einstellungen landeten im Master (Store-Apps "
               "nur teilweise entfernt lassen Sysprep scheitern, Nachlauf und Startskript liefen erst beim Ausrollen). "
               "Beim Ausrollen über Image zurückspielen → Danach anpassen bzw. die Automatisierung mitgeben.")


def plan(iso_path: str | Path, index: int, opts: winunattend.WinOptions, software_plan=None,
         device: str = "", tweak: dict | None = None) -> Plan:
    """Was auf die Setup-Partition kommt – Dateien aus der ISO plus Skripte und Antwortdateien.
    software_plan (software.Plan): gewählte Programme vom NAS unter okula/software, Startskript unter okula/gp.
    tweak: Auswahl „Windows anpassen“ (wintweaks.choice) – Startskript unter okula/gp (nach der Software),
    Richtlinien vor dem ersten Start in install.cmd, Aufruf in SetupComplete.cmd."""
    from okula_recovery import deploy, software, wintweaks
    install_id = secrets.token_hex(4)
    nas_files: list[tuple[str, int, Path]] = []
    chosen = list(software_plan.entries) if software_plan is not None else []
    choice = wintweaks.clean_choice(tweak)
    if choice and opts.audit_mode:
        raise WinSetupError(TWEAK_AUDIT)
    soft_extra: dict[str, str] = {}
    startup: list[tuple[str, str, str]] = []
    if chosen:
        for kind, rel, size, _mtime, src in software_plan.files:
            if kind != "file":
                continue
            if size > FAT32_MAX:
                raise WinSetupError(f"Software-Datei grösser als 4 GB (Setup-Partition FAT32): {rel}")
            nas_files.append((f"{software.SETUP_SOFTWARE}/{rel}", size, Path(src)))
        startup.append((deploy.SOFTWARE_NAME, deploy.SOFTWARE_CMD_TEXT, software.build_script(chosen, device)))
    offline = None
    if choice:
        offline = wintweaks.choice_offline(choice)
        startup.append((deploy.TWEAK_NAME, deploy.TWEAK_CMD_TEXT, wintweaks.choice_script(choice, device)))
        if offline.get("start_pins"):
            soft_extra[f"{TWEAK_SETUP}/{deploy.START_PINS_FILE}"] = offline["start_pins"]
    if startup:
        soft_extra.update(software.startup_files(startup))
    with udf.UdfImage.open(str(iso_path)) as img:
        entries = [(p, e) for p, e in img.walk() if not e.is_dir]
    wim = next(((p, e) for p, e in entries if p.lower() in ("sources/install.wim", "sources/install.esd")), None)
    if wim is None:
        raise WinSetupError("Keine install.wim/esd im Medium – ist es eine Windows-Installations-ISO?")
    too_big = [p for p, e in entries if e.size > FAT32_MAX and e is not wim[1]]
    if too_big:
        raise WinSetupError(f"Datei grösser als 4 GB: {too_big[0]}")
    split = wim[1].size > FAT32_MAX
    if split and wim[0].lower().endswith(".esd"):
        raise WinSetupError("install.esd über 4 GB kann nicht geteilt werden")
    # eigene Antwortdatei statt einer evtl. mitgelieferten
    files = [(p, e) for p, e in entries if p.lower() not in ("autounattend.xml", "sources/autounattend.xml")]
    language = opts.ui_language or "de-DE"
    launcher = winunattend.build(opts, pe=True, system=False, launch=launch_command())
    extra = {
        # Setup sucht auf festen Disks in \sources des Mediums, auf Wechselmedien im Wurzelverzeichnis
        "sources/autounattend.xml": launcher,
        "autounattend.xml": launcher,
        "okula/install.cmd": install_cmd(install_id, index, wim[0], split, language, software=bool(chosen),
                                         tweak=offline),
        "okula/unattend.xml": system_unattend(opts),
        "okula/SetupComplete.cmd": setupcomplete_cmd(install_id, software=bool(chosen), tweak=choice is not None),
        f"okula/{deploy.ENERGY_CMD}": energy_cmd(),
        f"okula/{install_id}.setup": install_id,
        **soft_extra,
    }
    size = sum(e.size for _p, e in files) + sum(len(t.encode()) for t in extra.values()) + SETUP_RESERVE \
        + sum(s for _p, s, _src in nas_files)
    return Plan(install_id, files, wim[0], split, extra, size, nas_files, chosen, choice)


def describe(plan: Plan) -> list[str]:
    total = sum(e.size for _p, e in plan.files)
    lines = [f"{len(plan.files)} Dateien, {total / 1000**3:.1f} GB auf die Setup-Partition "
             f"({plan.setup_size / 1000**3:.1f} GB)"]
    if plan.split:
        lines.append("install.wim über 4 GB – der Agent teilt sie in install.swm-Teile")
    if plan.software:
        soft = sum(s for _p, s, _src in plan.nas_files)
        lines.append(f"Software ({len(plan.nas_files)} Dateien, {soft / 1000**3:.2f} GB): "
                     + ", ".join(e.label for e in plan.software)
                     + " – wird beim ersten Start installiert")
    if plan.tweak:
        from okula_recovery import wintweaks
        lines.append(f"Windows anpassen ({wintweaks.choice_summary(plan.tweak)}) – vor der ersten Anmeldung"
                     + (", nach der Software" if plan.software else ""))
        if wintweaks.START_CLEAN in plan.tweak.get("keys", ()) and not wintweaks.start_pins_ppkg():
            lines.append("Hinweis Startmenü: " + wintweaks.START_GPO_HINT)
    return lines
