# Ä-054 Review B – Agent, Windows, Gerät

Es wurde nichts geändert und nichts committet. Die Befunde stammen von vier Lese-Agenten, die ihre Dateigruppen vollständig gelesen haben. Ich habe sie nicht einzeln am Code nachgeprüft. Python und Shell waren gesperrt, die Belege „kein Treffer“ stammen deshalb aus Grep.

Die Tests habe ich nicht ausgeführt. `docs/REVIEW-2026-11-25.md` heisst im Repo anders oder liegt anderswo: Der Pfad `docs/REVIEW-2026-11-25.md` war für mich nicht lesbar, ich habe ihn über den Agenten-Lauf indirekt gelesen. Die dort bereits erledigten Befunde (Ä-048) sind nicht wiederholt.

Abkürzungen: **A** = Aufwand, **R** = Risiko für Verhalten.

---

## 1. Toter Code

| # | Stelle | Befund und Beleg | Vorschlag | A | R |
|---|---|---|---|---|---|
| 1.1 | `deploy.py:348` `SYNC_ABSENT` | Grep: nur die Definition | Löschen | klein | keins |
| 1.2 | `demo_agent.py:21` `import os` | Nur der String `"os": …` (Z. 263) | Import löschen | klein | keins |
| 1.3 | `deploy.py:335` `TWEAK_PS1` | Produktiv nur Definition, sonst nur `tests/` | Nutzen oder in die Tests verlegen | klein | keins |
| 1.4 | `wintweaks.py:1409` `app_patterns` | Grep im ganzen Repo: nur Definition | Löschen | klein | keins |
| 1.5 | `winunattend.py:125` `encode_password(kind=…)` | Kein Aufrufer übergibt `kind` | Parameter entfernen | klein | keins |
| 1.6 | `software.py:205` `_pe_sections` | Nur `tests/test_software.py:78` ruft sie auf. `installerinfo.pe_info` liefert die Namen schon | Funktion und Test löschen | klein | keins |
| 1.7 | `installerinfo.py:112` `PE.overlay_end`, `:456` `Cfb.names` | Grep: keine Aufrufer | Löschen | klein | keins |
| 1.8 | `software.py:73` `REBOOT_CODES` | Nur Definition. Das Skript hat `@(3010, 1641)` fest (Z. 1694) | Löschen oder per Platzhalter ins Skript einsetzen | klein | keins |
| 1.9 | `software.py:984`, `:1006` `office_versions` | Wird nur geschrieben, nie gelesen (Grep) | Feld weglassen | klein | keins |
| 1.10 | `biosread.py:19` `MODULES`, `:22` `VENDOR` | Grep: nur Definition. `load_drivers` hat die Namen eingebaut | Löschen | klein | keins |
| 1.11 | `usbguard.py:165` `guarded()`, `udf.py:92` `root_len` | `guarded()` hat keinen Aufrufer. `root_len` wird entpackt und nie gelesen | Löschen bzw. `_root_len` | klein | keins |
| 1.12 | `linuxsetup.py:270` `_grub_copies(part=…)`, `:487` `netboot(progress=…)` | Kein Aufrufer übergibt den Parameter (Z. 554, 584, 612 und 593) | Parameter und Fortschrittsschleife (Z. 511) entfernen | klein | keins |
| 1.13 | `stick.py:213` `UsbDisk.transport` | Wird nur gesetzt und in `tests/test_discovery.py:29` gelesen | Feld streichen oder bewusst behalten | klein | keins |
| 1.14 | `win11.py:77` `if tpm == "2.0": pass` | Leerer Zweig | Bedingung umkehren | klein | keins |
| 1.15 | Altlast-Zweige in erzeugten Skripten: `wintweaks.py:884-914`, `:545-598`, `:520-521`, Gegenstück `deploy.py:342-379` | Rund 90 Zeilen PowerShell für Agents mit B-019 und älter als B-020 | Erst klären, ob solche Agent-Sticks noch im Umlauf sind (Frage an Dominik). Wenn nein: entfernen samt Tests | klein bis mittel | gering bis mittel |

Nur von Tests benutzt, aber vertretbar:
- `software.detect_bytes` (Z. 442): 28 Testaufrufe, in Produktion keiner. In `tests/` verlegen.
- `imaging.parse_disks(types=, skip=)`: Testschalter im Produktionscode.
- `usbguard.reset`: im Docstring als Testhilfe vermerkt.

## 2. Zu lange Funktionen

| # | Stelle | Länge | Vorschlag | A | R |
|---|---|---|---|---|---|
| 2.1 | `agent.handle_connection` (`agent.py:517`) | 142 | Dispatch-Tabelle `{cmd: handler}`. Die Zweige `bootorder`, `bootnext`, `bios` und `bios_set` haben dasselbe try/reply/except-Muster | mittel | gering |
| 2.2 | `agent.run_job` (`agent.py:317`) | 94 | Die drei Tabellen `label`, `title`, `done_text` zu einer Konstante `JOB_TEXTS` zusammenführen, den Dispatch als Tabelle schreiben | mittel | gering |
| 2.3 | `wininstall.install` (`wininstall.py:355`) | 103 | Teilen in `_prepare_disk`, `_receive_setup_files`, `_finish_windows_partition` | mittel | gering |
| 2.4 | `linuxsetup.plan` (`linuxsetup.py:522`) | 100 | `_plan_ubuntu`, `_plan_fedora`, `_plan_debian` | mittel | gering |
| 2.5 | `shrink.create` (`shrink.py:385`) | 92 | `_copy_step`, `_write_image_meta`, `_plan_entry` | mittel | mittel |
| 2.6 | `winunattend.build` (`winunattend.py:194`) | ca. 100 | Je Durchgang eine Funktion (`_pass_pe`, `_pass_specialize`, `_pass_oobe`) | mittel | gering |
| 2.7 | `winsetup.install_cmd` (`winsetup.py:208`) | ca. 115, davon ca. 100 cmd-Text | `:fehler` und die Unterroutinen als Konstanten auslagern, wie `SOFTWARE_COPY` | mittel | gering |
| 2.8 | `winsetup.tweak_offline_cmd` (`:131`), `plan` (`:421`) | 75 und 60 | `_start_pins_cmd`; `plan` in `_software_files` und `_scan_iso` teilen | mittel | gering |
| 2.9 | PowerShell `Install-OkulaProgram` (`software.py:1557-1709`) | ca. 100, Tiefe 3 | `Install-OkulaMsix`, `Install-OkulaCopy`, `Invoke-OkulaProcess` | mittel | mittel |
| 2.10 | `usbtools.clone` (`:429`), `isostick.prepare` (`:383`), `isostick.copy_windows` (`:287`, Tiefe 6), `usbtools.format_disk` (`:518`) | 76, 70, 62, 64 | `_clone_raw` und `_clone_smart`, `_validate` und `_write_files`, `_split_wim`, `_check_format` | mittel | mittel |
| 2.11 | `software._detect_pe` (`:351`), `software.load` (`:1313`), `imaging.stream_disk_image` (`:224`), `shrink.plan` (`:216`) | 68, 65, 64, 71 | If-Kette als Tabelle; `_copy_into`; `_send_partition`; `_check_table` | mittel | gering |
| 2.12 | `hwtest.cpu` (`hwtest.py:445`), `hwtest.run` (`:554`), `deploy.set_hive_values` (`:676`), `deploy.tweak_offline` (`:834`) | 67, 40, 59 (tief), 60 (tief) | `_cpu_verdict`; Schritt-Tabelle; `_plan_changes` | klein bis mittel | gering |
| 2.13 | `winprofile.lnk_target` (`:212`, Tiefe 6), `collect_pins` (`:375`) | 45, 55 | `_linkinfo_path` und `_env_target`; `_pin_for_link` | mittel | gering |
| 2.14 | `filebackup.collect` (`:341`) | 34, Tiefe 6, beide Zweige beginnen mit `stack = [start]` | `stack, walk_dirs = [start], not start.is_file()`, Schleife als `_walk` | klein | keins |
| 2.15 | `stick._write_stick` (`stick.py:570`) | 12 Parameter | `@dataclass RestoreSpec` ersetzt vier Parameter | mittel | gering |

## 3. Kommentare und Docstrings

| # | Stelle | Befund | Vorschlag | A | R |
|---|---|---|---|---|---|
| 3.1 | `wintweaks.py` (ca. 60), `software.py` (54), sonst `agent.py`, `deploy.py`, `wininstall.py`, `stick.py`, `usbtools.py`, `isostick.py` | Verweise auf B-/Ä-/I-/R-agent-Nummern im Übermass, teils mehrere je Block, z. B. `deploy.py:760-775`, `wintweaks.py:475-564` | Nur das Warum behalten, höchstens eine ID je Block. Die Herkunft steht in `AENDERUNGEN.md` | mittel (viele Stellen) | keins |
| 3.2 | IDs in den erzeugten Skripten, z. B. `software.py:1595,1615,1678,1746` und Kommentare in `wintweaks.py`-Skripttexten | Landen als Text auf dem Gerät und nützen dort nichts | Streichen. Vorher Tests prüfen, die Skriptteile suchen | klein | gering |
| 3.3 | `agent.py:476-483` | Fehleranalyse mit Befunddatum und Uhrzeiten statt Kommentar | Zwei Sätze zum Warum, Rest nach `AENDERUNGEN.md` | klein | keins |
| 3.4 | `usbtools.py:38` | `# noqa: F401 (früher hier definiert)` stimmt nicht mehr, `Cancelled` wird in `main:702` benutzt | Kommentar und `noqa` entfernen | klein | keins |
| 3.5 | `wintweaks.py:68-79`, `:101-127`; `winsetup.py:106-118`; `winunattend.py:61-69`; `software.py:1-38`, `:90-92` | Lange Hintergrundblöcke (Quellen, Befunddatum), die in `docs/TECHNIK.md` gehören | Auf einen Satz plus Verweis kürzen | klein | keins |
| 3.6 | `winprofile.py:180` `_utf16_positions` | Name und Docstring („Byte-Position“) stimmen nicht, geliefert wird `(align, text)` | Umbenennen und Docstring berichtigen | klein | keins |

Auskommentierten Code haben die Agenten nicht gefunden.

## 4. Doppelungen

| # | Stellen | Befund | Vorschlag | A | R |
|---|---|---|---|---|---|
| 4.1 | `gb()` in `shrink.py:42`, `usbtools.py:591`, `standalone.py:41`, `device_window.py:31`, `os_dialogs.py:534`, `restore_dialog.py:19`, `software._size` (`:1470`), `nas.format_size` (`:432`), `inventory_export._size`. Dazu rund 35 Inline-Formate `x/1000**3:.1f GB` | Die Funktion gibt es in vielen Varianten | Eine Funktion (`nas.format_size` erweitert oder eigenes `fmt.py`), die Aufrufer umstellen. Einzelne Varianten runden anders (`.0f`, `.2f`, TB-Stufe, `None`-Fall) | mittel | gering (Anzeigetexte, Tests prüfen Strings) |
| 4.2 | `short_time` in `biosinfo.py:21`, `devices.py:661`, `hwreport.py:21`; verwandt `agent.format_eta` und `jobs.eta_text` | Von mir nicht belegt, ob die Körper gleich sind. Die Dateien liegen ausserhalb meiner Gruppen | Zuerst vergleichen, dann gemeinsam ins `fmt.py` aus 4.1. `agent.py` läuft auf dem Stick und darf nichts aus dem GTK-Teil importieren | klein | gering |
| 4.3 | `_run`/`progress`/`emit`/`main`-Rahmen in `stick.py`, `isostick.py`, `usbtools.py`. Dazu `umount`-Schleife (`stick.py:552`, `isostick.py:406`, `usbtools._unmount:192`) und Warteschleife `range(50)` × 0,2 s (`isostick._partition`, `stick._write_stick`, `usbtools._wait_for`) | Dreifach vorhanden | Ein Modul `helper_common.py` mit `run`, `make_progress`, `unmount_all`, `wait_for`, `run_helper(main_fn)`, `last_line`. `tests/test_usbguard.py` und `tests/test_stick.py` prüfen `stick._run` direkt und müssen mitgezogen werden | mittel | gering |
| 4.4 | Datei-Empfangsschleife in `wininstall.install` (`:395-416`) und `bootprep` (`:509-528`), dazu `deploy._receive_into` (`:245`), `demo_agent._receive_files` (`:227`) | Vier Varianten derselben Schleife | `_receive_file(...)` in `wininstall`, danach prüfen, ob `deploy` und `demo_agent` sie nutzen können | mittel | gering (Installationsweg, Tests `test_wininstall`, `test_ae048_agent`) |
| 4.5 | Terminal-Schreiben: `agent.py:44`, `:151`, `deploy.py:1058`, `:1094` | `open(console,"a")`, schreiben, `except OSError: pass` | `tty_write(path, text)`. `deploy` darf `agent` nicht importieren, daher in ein kleines Modul oder `deploy.py` | klein | keins |
| 4.6 | `deploy._windows_root` (`:217`) und `_windows_system` (`:896`); `software_dir` (`:963`) und `_mkdirs_ci` (`:792`) | Fast identische Suche bzw. Schleife | `_find_windows(m, disk, accept)`; `software_dir` = `_mkdirs_ci(root, SOFTWARE_REL)` | klein bis mittel | gering |
| 4.7 | `imaging._run_pipe`, `_pipe_into` (`:437-483`) und `shrink._pipe` (`:336`); Aufräumschleife zweimal (`imaging.py:277`, `:471`); `["zstd","-1","-T0","-q","-c"]` dreimal | Gleiche Popen-Kette und gleiches Aufräumen | `_cleanup_procs`, `ZSTD_COMPRESS`, `_Progress.last_message()`, gemeinsame Pipe-Hilfe in `imaging` | mittel | mittel (Abbruchverhalten) |
| 4.8 | `_safe(root, rel)` in `filebackup.py:307`, `wininstall.py:314`, `backups.py:88`, `transfer.py:198`; SHA-256 in `software.sha256`, `shrink._sha256` | Gleiche Pfadprüfung bzw. Hash | `safe_join(root, rel, allow_empty=False)` und `sha256_file(path)` in einem Hilfsmodul | klein bis mittel | gering |
| 4.9 | `software._folder_info` (`:926`) und `inspect` (`:1260`) | Gleiche `os.walk`-Schleife mit Symlink-Filter und Sortierung | `_walk_regular_files(root)` | klein | gering |
| 4.10 | `software._detect_pe` (`:362`) und `_version_strings` (`:466`) | Dieselben 4 Zeilen (Ressourcen, Parser, Fallback) | `installerinfo.version_strings(blob, pe, head)` | klein | keins |
| 4.11 | PowerShell in `wintweaks.py`: `$edition` dreimal (`:281`, `:404`, `:478`); Umbenennen von `start2.bin` doppelt (`:575`, `:1323`); Marke lesen doppelt (`:981`, `:527`); Rückgabe-Zusammenbau fünfmal in `START_CLEAN` | Gleiche Textbausteine | `Get-OkulaEdition`, `Reset-OkulaStartBin`, `Read-OkulaMark`, lokale `Done($text)` | mittel | mittel (Tests prüfen Skripttexte) |
| 4.12 | `stamp` und `safe_device` in `wintweaks.py:1417`, `:1475`, `software.py:1855` | Dieselben zwei Zeilen dreimal | `script_header_fields(device, created)` | klein | keins |
| 4.13 | `linuxsetup.py`: Locale (`:361`, `:442`, `:599`), Tastatur (`:376`, `:443`, `:605`), Zeitzone (`:391`, `:444`), EFI-Zeile (`:299`, `:363`), `online` per Textsuche in `plan:571,585` | Gleiche Ausdrücke mehrfach | Properties `locale`, `keymap`, `timezone` auf `LinuxOptions`; `kickstart` liefert `online` mit | klein | gering |
| 4.14 | Unplug-Erkennung: `stick.py:159-163` und `usbguard.py:39`, `:222`; Pipe-Leser `isostick._drain`, lokale `drain()` (`:358`), `badblocks_test.collect`, `usbtools._Child._read` | Gleiche Konstanten und gleiches Lesemuster | Nur in `usbguard` führen; eine Klasse `TailReader` | klein bis mittel | gering |
| 4.15 | Kleinere Doppelungen: Label-Formel in `wininstall.boot_status` (`:217`) und `_label` (`:266`); Filter kabelgebundener Netzwerkkarten in `agent.wired_interfaces` (`:50`) und `hwtest.network_info` (`:518`); `MemTotal`-Schleife in `hwtest.ram` (`:304`) und `mem_available` (`:269`); Meldung „keine angehefteten Symbole“ in `winprofile.py:353,550`, `winunattend.py:355` | Je 2–3 Stellen | `_label_text`, `wired_nics`, `_meminfo(key)`, `NO_PINS_REASON` | klein | keins |

## 5. Namen

| # | Stelle | Befund | Vorschlag | A | R |
|---|---|---|---|---|---|
| 5.1 | `wininstall.py:290` `set_boot_next` und `:302` `set_bootnext` | Unterscheiden sich nur durch den Unterstrich und tun Verschiedenes (Ziel wählen gegen Setup-Eintrag anlegen) | Z. B. `create_setup_entry` und `set_boot_next`. Aufrufer in `agent.py`, `demo_agent.py`, Tests mitziehen | klein | gering |
| 5.2 | `wininstall.py:174` `efibootmgr` | Alle anderen Wrapper dort haben ein Unterstrich-Präfix | `_efibootmgr`, vorher grepen, ob Tests den Namen patchen | klein | gering |
| 5.3 | `filebackup.py:170,194` `_mount_ro`, `:465` `_frames`; `demo_agent.py:174` `imaging._send_file` | Private Namen werden modulübergreifend benutzt | Öffentlich benennen oder in eine gemeinsame Datei verlegen | klein | gering |
| 5.4 | `winunattend.py:102` `pruefe_kontoname` | Einziger deutscher Funktionsname, Aufrufer in `os_dialogs.py:470,895,971` | `check_account_name` | klein | gering |
| 5.5 | `MIN_DISK` in `winsetup.py:31` (40 GB) und `win11.py:18` (64 GB) | Gleicher Name, verschiedene Werte | `MIN_DISK_INSTALL` und `WIN11_MIN_DISK` | klein | keins |
| 5.6 | `wintweaks.Option.sub` (`:177`), `APP_KEYS` (`:645`), `winsetup.software_copy` (`:218`) | `sub` ist eine Überschrift und wird nur als Wahrheitswert gelesen. `APP_KEYS` sind nur `apps_*`-Schlüssel, die Gruppe „Apps“ ist grösser. `software_copy` enthält auch Tweak und Start | `heading`, `STORE_APP_KEYS`, `copy_blocks` | klein | gering |
| 5.7 | Kleinigkeiten: `filebackup.py:40-41` doppeltes `Report`/`ImagingError`; `software.py:224` Alias `_has`; `:1531` `getattr(e,"is_office",False)`; `:1513` `_size_, _cand`; `:1844` doppeltes `import time`; `:1324` fehlendes Leerzeichen; `shrink.py:427` überflüssiger Lambda; `stick.py:373` `_dirs` wird gelesen; `linuxsetup.py:259` Variable `reason` verdeckt die Funktion `reason()`; `isostick.py:341` `"proc" in locals()` | Je eine Zeile | Berichtigen. `proc = None` vor dem `try` | klein | keins |

Die Mischung aus deutschen Meldungen und englischen Bezeichnern folgt einem durchgängigen System, dazu kein Befund.

## 6. Fehlerbehandlung

| # | Stelle | Befund | Vorschlag | A | R |
|---|---|---|---|---|---|
| 6.1 | `isostick.py:186`, `stick.py:386` | `.splitlines()[-1:]` ergibt eine Liste, die Meldung zeigt `['…']` (gleiches Bild wie `wininstall.py:58` im früheren Review, dort behoben). Richtig gelöst sind `isostick.py:339,372` und `usbtools.py:352` | `last_line(text, default)` in `helper_common` (zusammen mit 4.3) | klein | gering (sichtbarer Text) |
| 6.2 | `agent.py:657` | Inneres `except Exception: pass` beim Senden der Fehlermeldung verschluckt alles | `except OSError`. Ob `wire.send_json` nur `OSError` wirft, ist nicht belegt | klein | gering |
| 6.3 | Leere `catch { }` in Skripten: `wintweaks.py:983`, `529` (Marke lesen), `291` (`Get-ProvisioningPackage`) | Fehler wirkt wie „nicht vorhanden“ | Eine Protokollzeile. Die leeren `catch` beim Protokoll selbst (`:1043`, `:1049`) sind begründet | klein | gering |
| 6.4 | `winprofile.py:254` | Beschädigte Verknüpfungen werden als „Ziel unbekannt“ verborgen | Optional ein Zähler im Ergebnis | klein | gering |

Die übrigen breiten `except` in `hwtest.run`, `deploy.tweak_offline`, `installerinfo.py` und `software.py` sind mit Kommentar begründet. `except BaseException: … raise` räumt auf und wirft weiter. Dazu kein Befund.

## 7. Magische Zahlen und Modulgrösse

| # | Stelle | Befund | Vorschlag | A | R |
|---|---|---|---|---|---|
| 7.1 | `software.py` (1899 Zeilen) | Vier fast unabhängige Teile. Mehrere lokale Importe (`:745`, `:1243`, `:1803`, `:1845`, `:1884`, `:1898`) deuten auf Zyklen | `software_detect.py` (ca. 530 Z.), `software_office.py` (ca. 120), `software_script.py` (ca. 360, klarste Naht) und `software.py` (Entry, Bibliothek, Plan, ca. 700). `software.py` bleibt Fassade mit Re-Export | mittel | gering |
| 7.2 | `wintweaks.py` (1566 Zeilen: ca. 610 PowerShell, ca. 420 `OPTIONS`, ca. 400 Logik) | Drei Module in einem | `wintweaks_ps.py`, `wintweaks_options.py`, `wintweaks.py` mit Re-Export. `START_CLEAN` (`:471-622`, 150 Zeilen) als eigene Konstante | mittel | gering |
| 7.3 | `deploy.py` (1097 Zeilen, vier Themen) | Customize/Deliver, Gruppenrichtlinie und Startskript, Hive-Schreiben, Countdown | Nachrangig: `deploy_gpo.py` und `deploy_hive.py` | gross | gering |
| 7.4 | `stick.py`, `usbguard.py`, `usbtools.py`, `isostick.py` | Zyklus (`usbguard` importiert `StickError` aus `stick`) erzwingt Funktionsimporte (`stick.py:224,230,471,550,699`) | `stickerrors.py` mit `StickError`, `DiskGone`, `WrongDisk`, Re-Export aus `stick` | klein | gering |
| 7.5 | Zeiten und Grössen: `agent.py:522` `settimeout(900)`; `wininstall.py:410,524` und `isostick`/`stick`/`usbtools` (`64 * MIB`, `256 * 1024**2`); `34 * 512` in `usbtools.py:408,608` und `linuxsetup.py:219`; Fortschrittsanteile `0.85`/`0.97` (`wininstall.py:409,523`), `0.75/0.25` (`isostick.py:240,254`), `0.5/0.47` (`usbtools.py:459`), Dicts `isostick.py:411`, `usbtools.py:544` | Ohne Namen | Konstanten (`SYNC_EVERY`, `GPT_BACKUP_BYTES`, `CONTROL_IDLE_TIMEOUT`, …). `MIB` mehrfach definiert, `ALIGN` (`shrink.py:29`) und `HEAD_TAIL` (`imaging.py:29`) haben denselben Wert | klein | keins |
| 7.6 | `hwtest.py:113,200,494-495` (Temperaturgrenzen 95/80/100, `6*3600`, `15*60`); `imaging.py:196,243,359`, `shrink.py:313`; `wintweaks.py:704` (104, 256), `:1128` (`-lt 10`); `winunattend.py:73`, `winsetup.py` (`ping -n 121`) | Bewertungsgrenzen und Wartezeiten ohne Namen | Konstanten oben im Modul | klein | keins |
| 7.7 | `winprofile.py` (`0x4C`, `0x14`, `0x314`, `268`, `520`, `0xA0000001`, Flag-Bits, `16344`, `65536`, Hive-Offsets) | LNK- und Hive-Format als nackte Zahlen | Benannte Konstanten (`LNK_HEADER_SIZE`, `REGF_*`) | klein bis mittel | keins |

Die erzeugten Skripte (cmd, PowerShell, GRUB, Preseed, Kickstart) haben bis auf 1.15 und 4.11 keine toten Zeilen. Offen ist nur ein möglicherweise doppelter Hostname im Debian-Preseed (`linuxsetup.py:379-380` und Kernelzeile `:605`). Das müsste am echten Installer geprüft werden.

---

## Vorschlag für Aufräum-Pakete

Sortiert nach Nutzen/Aufwand. Jedes Paket umfasst 2–3 Commits, Verhalten bleibt unverändert.

1. **Toter Code und Kleinkram (1.1–1.14, 5.7, 3.4)**
   - Dateien: `deploy.py`, `demo_agent.py`, `wintweaks.py`, `winunattend.py`, `software.py`, `installerinfo.py`, `biosread.py`, `usbguard.py`, `udf.py`, `linuxsetup.py`, `win11.py`, kleine Tests.
   - Grösse: klein, ca. 3 Commits.
2. **Kommentare entschlacken (3.1–3.3, 3.5, 3.6)**
   - Dateien: alle Windows-, Agent- und Stick-Module.
   - Grösse: klein bis mittel, nur Text. Skript-Kommentare (3.2) in einem eigenen Commit mit Testlauf.
3. **Konstanten statt magischer Zahlen (7.5–7.7, 5.5)**
   - Dateien: `wininstall.py`, `isostick.py`, `usbtools.py`, `stick.py`, `hwtest.py`, `imaging.py`, `shrink.py`, `winprofile.py`, `winsetup.py`, `winunattend.py`.
   - Grösse: klein, 2 Commits.
4. **`helper_common.py` und `stickerrors.py` (4.3, 4.14, 6.1, 7.4)**
   - Dateien: `stick.py`, `isostick.py`, `usbtools.py`, `usbguard.py`, `tests/test_stick.py`, `tests/test_usbguard.py`.
   - Grösse: mittel, 3 Commits. Behebt nebenbei den falschen Fehlertext.
5. **Gemeinsame Formatierung (4.1, 4.2)**
   - Dateien: `fmt.py` neu, `nas.py`, `shrink.py`, `usbtools.py`, `software.py`, `biosinfo.py`, `devices.py`, `hwreport.py` und weitere.
   - Grösse: mittel, ein Teil ausserhalb dieses Reviews. Vorher die drei `short_time` vergleichen.
6. **Kleine Doppelungen (4.5, 4.6, 4.9, 4.10, 4.12, 4.13, 4.15)**
   - Dateien: `agent.py`, `deploy.py`, `software.py`, `linuxsetup.py`, `wininstall.py`, `hwtest.py`, `winprofile.py`.
   - Grösse: klein bis mittel, 3 Commits.
7. **Namen (5.1–5.6)**
   - Dateien: `wininstall.py`, `agent.py`, `demo_agent.py`, `filebackup.py`, `winunattend.py`, `os_dialogs.py`, `wintweaks.py`, `winsetup.py`, Tests.
   - Grösse: klein bis mittel, 2 Commits. Aufrufer mitziehen.
8. **`software.py` aufteilen (7.1, 2.9, 2.11, 4.9, 4.10)**
   - Dateien: `software.py` und drei neue Module.
   - Grösse: mittel, 3 Commits. Fassade mit Re-Export, Aufrufer und Tests unverändert.
9. **`wintweaks.py` aufteilen (7.2, 4.11, 4.12)**
   - Dateien: `wintweaks.py` und zwei neue Module.
   - Grösse: mittel, 3 Commits. Ändert Skripttexte im Test, daher mit Vorsicht.
10. **Lange Funktionen im Agenten (2.1–2.3, 4.4)**
    - Dateien: `agent.py`, `wininstall.py`, `deploy.py`, `hwtest.py`.
    - Grösse: mittel bis gross, 3 Commits. Disk-Schreibwege, daher Tests und Prüfung am realen System nötig.
11. **Lange Funktionen Windows und Stick (2.4–2.8, 2.10, 2.13–2.15)**
    - Dateien: `linuxsetup.py`, `winunattend.py`, `winsetup.py`, `winprofile.py`, `usbtools.py`, `isostick.py`, `stick.py`, `shrink.py`, `filebackup.py`.
    - Grösse: gross, besser in zwei Aufträge teilen.
12. **Pipe- und Prozessaufräumen (4.7, 4.8)**
    - Dateien: `imaging.py`, `shrink.py`, `filebackup.py`, `wininstall.py`.
    - Grösse: mittel, Risiko mittel (Abbruchverhalten). Zuletzt und mit Test am Gerät.
13. **`deploy.py` aufteilen (7.3)**
    - Grösse: gross, nachrangig.

## Offene Fragen
- **1.15:** Gibt es noch Agent-Sticks vor B-020? Davon hängt ab, ob die rund 90 Zeilen Altlast-PowerShell wegkönnen.
- **4.2:** Sind die drei `short_time`-Funktionen gleich? Ich habe sie nicht gelesen.
- **1.13:** Soll `UsbDisk.transport`, das nur von Tests gelesen wird, bleiben?

Geänderte Dateien: keine. Commits: keine.