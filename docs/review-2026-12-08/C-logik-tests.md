# Ä-054 Review C – Tool-Logik und Tests

Es wurde nichts geändert und nichts committiert. Python und Bash waren verweigert, daher kein pyflakes oder vulture und keine Testläufe. Fünf Lese-Agenten haben die Dateien gelesen und per Grep über `okula_recovery/` und `tests/` belegt. Ich habe die Einzelbefunde nicht noch einmal selbst am Code nachgeprüft.

**Lücken in der Abdeckung:**
- `inventory.py`, `projekt.py`, `projekt_server.py`, `discovery.py` und `nasmount.py` wurden nur per Signatur-Grep geprüft. `wire.py` wurde nur ab Zeile 60 gelesen, `warranty.py` ab Zeile 320. Dort können noch toter Code und lange Funktionen stecken.
- Die Testprüfung ist grob, Inhalte wurden kaum gelesen. Eine Ausnahme von Befund T-7 gilt unten ausdrücklich.
- Befunde, die der Bericht als Vermutung kennzeichnet, stehen so im Text.

## 1. Toter Code

| # | Stelle | Befund und Beleg | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 1.1 | `network.py:14–105` | `Machine`, `default_scan_network`, `parse_ip_neigh`, `neighbours`, `ping`, `resolve_name`, `scan` haben Treffer nur in `tests/test_network.py:26–50`. Produktiv genutzt werden nur `local_interfaces` und `parse_ip_addr` (`agent.py:714,729`, `wol.py:30`, `pxe_dialog.py:45`, `stick_dialog.py:329`). `stick.py:36` kopiert das Modul in den Agent-Stick, der tote Teil wandert also mit. | Auf die zwei genutzten Funktionen kürzen und den Scan-Test streichen. | klein | keins |
| 1.2 | `archive.py:154` `folder_color`; `oslib.py:488` `folder_color` | Treffer ausser der Definition nur in `tests/test_folder_colors.py` (154–158, 187–189). Beide Befunde stammen aus verschiedenen Gruppen und stimmen überein. | Löschen, Tests auf die produktiven Varianten umstellen. | klein | keins |
| 1.3 | `archive.py:36–38` `Folder.depth` | Kein Treffer auf `.depth` im Repo ausser der Definition. | Löschen. | klein | keins |
| 1.4 | `devices.py:380` `DeviceStore.vm_device`; `pxe.py:160` `normalize_macs` | Treffer nur in `tests/test_vm_devices.py:82` bzw. `tests/test_pxe.py:24,28`. Produktiv wird `vm_devices` bzw. `parse_allow` benutzt. | Löschen, Tests anpassen. | klein | keins |
| 1.5 | `jobs.py:35` `Job.ended` | Wird nur geschrieben (`jobs.py:245`), `\.ended\b` hat keine Lesestelle. | Feld und Zuweisung entfernen. | klein | keins |
| 1.6 | `usbjobs.py:346` `running()`; `absturz.py:238` `HangWatch.stop()` und `:195` `.reported` | Treffer nur in `tests/test_usbjobs.py:62` bzw. `tests/test_absturz.py`. | Entfernen oder als Testhilfe kennzeichnen. | klein | keins |
| 1.7 | `backups.py:372,414` und `automation.py:287–288` | `count, total = selection_size(...)`, `count` wird nirgends gelesen. `merged = …; return merged` ist eine überflüssige Zwischenvariable. | `_, total = …` bzw. direkt zurückgeben. | klein | keins |
| 1.8 | `pxestatus.py:71` | Der `except Exception` um `self._read()` ist praktisch unerreichbar, `_read` fängt selbst schon alles ab (`:46`, `:50`). | Zweig entfernen. | klein | keins |
| 1.9 | `demostore.py:83–91` | Einmalige Altlast-Migration, löscht Demo-Installer aus der Zeit vor Ä-041. | Dominik klären, ob es solche Speicher noch gibt, sonst Block entfernen. | klein | gering |
| 1.10 | `stick_dialog.py:16` | `# noqa: E402,F401 (früher hier definiert)` ist veraltet: `HelperRun` wird in derselben Datei benutzt (`:80`, `:88`). | Kommentar bereinigen. | klein | keins |

`Limiter.total` (`bandwidth.py:140`) und `Throttle.flushes` (`helperlauf.py:55`) wirken nur für Tests oder Anzeige, wurden aber nicht gegrept.

## 2. Zu lange Funktionen

| # | Stelle | Länge | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 2.1 | `automation.py:679–890` `automation_work` | 212 Zeilen, bis 6 Ebenen | Die Kommentare „# 1 Backup“ bis „# 5 Abschluss“ geben die Schnitte vor: `_step_backup_image`, `_step_backup_files`, `_step_restore`, `_step_customize`, `_step_deliver`, `_step_finish`. | gross | mittel |
| 2.2 | `vm.py:271–404` `domain_xml` | 134 | Aufteilen in `_sysinfo_xml`, `_os_xml`, `_disk_xml`, `_cdrom_xml`, `_nic_xml`, `_devices_xml`, `_qemu_ns_xml`. Die zweifache Prüfung `extra_args` (385–391) vereinfachen. | mittel | gering (XML-Tests in `test_vm*.py`) |
| 2.3 | `vm.py:800–917` `profile_from_inventory` | 118 | Je Kommentarblock (Disk/CPU/RAM/NIC/SMBIOS) eine Funktion. `twin_rows` (920–981, 62) gleichartig. | mittel | gering |
| 2.4 | `pxelog.py:157–270` `parse` | 114, 5 Ebenen | `_parse_dhcp`, `_parse_tftp`, `_parse_http`. Der doppelte pxelinux-Regex (43 und 222) und das dreifache `fm.group(fm.lastindex or 1)` in eine Hilfsfunktion. | mittel | gering |
| 2.5 | `usbjobs.py:102–207` `HelperProcess.run` | 106 | In `_start`, `_reader`, `_supervise`, `_finish` teilen. Zusammen mit 4.5 (Parsen gemeinsam mit `helperlauf`). | mittel | mittel (Abbruch- und Kill-Timing) |
| 2.6 | `agentclient.py:323–425` `create_image` | 103 | Ein `_ImageReceiver` mit je einer Methode pro Frame-Typ. | mittel | gering |
| 2.7 | `jobs.py:510–596` `restore_work.work` (87), `:636–703` `grow_restore_work.work` (68) | | Customize-Block nach `_customize_log`, Warteschleife nach `_wait_for_agent`. | mittel | gering |
| 2.8 | `backups.py:259–333` `run_backup` (75), `transfer.py:206–275` `read_export` (70), `:309–388` `import_all` (80) | | Je Abschnitt (config, key, devices, Manifest) eine Funktion. | mittel | gering |
| 2.9 | `inventory_export.py:213–278` `write_pdf` (66), `hwreport.py:75–133` `write_pdf` (59) | | Farben, Spaltenbreiten und Layout-Masse als Modulkonstanten, Stile und Fusszeile auslagern. | mittel | gering |
| 2.10 | `clonezilla.py:168–229` `verify` (62, 4 Ebenen), `bridge.py:139–202` `Bridge.setup` (64), `pxe.py:366–432` `prepare` (67), `devices.py:236–299` `match` (64, vier Closures), `nasfiles.py:237–298` `copy_in` (62) | | `verify` → `_spawn_pipeline`, `_feed`, `_collect_failure`. `setup` → `_plan`, `_create_connections`, `_wait_for_ip`. `prepare` → `_extract_live`, `_write_boot_files`, `_swap_in`. Bei `match` die Closures zu privaten Methoden. `copy_in` → `_copy_tree`. | mittel | mittel bei `verify`, `setup` und `match`, sonst gering |
| 2.11 | `jobs.py:385–438` `offline_lines` (54, 7 Zweige), `agentclient.py:844–895` `countdown` (52, 4 Ebenen), `biosinfo.py:119–149` `compare` | | Nur Hinweis. In `compare` steht `b is not None` sechsmal und lässt sich mit `b = b or {}` vereinfachen. | klein | gering |

Nicht geprüft: lange Funktionen in `projekt.py` (`collect`, `parse_changes`, `parse_tests`) und `inventory.operating_systems`.

## 3. Kommentare und Docstrings

| # | Stelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 3.1 | `jobs.py` (rund 25 Stellen, z. B. 43, 100, 106, 113, 128, 201, 212), `automation.py` (rund 20, z. B. 44–61, 164, 286, 313, 617, 632–641), `distribute.py` (14, z. B. 55, 74, 80, 89, 103, 154, 179, 198), `devices.py` (16), `vm.py` (17), `demostore.py` (8), `nas.py:268,295–298` | Docstrings beginnen mit „B-028:“ oder „Ä-048:“, bevor sie sagen, was die Funktion tut. Das ist der Übermass-Fall. | IDs aus Docstrings streichen, Verhalten in einem Satz. IDs nur dort lassen, wo sie eine nicht offensichtliche Randbedingung begründen. Die Historie steht in `AENDERUNGEN.md` und in git. | klein | keins |
| 3.2 | `pxestatus.py:1–11`, `helperlauf.py:3–7`, `absturz.py:14`, `vm.py:1–25` und `:66–69`, `hintergrund.py:1` | Erzählen Geschichte („Früher las die Oberfläche …“, „wirken wie bisher“, „Auftrag 3/4“, „am Server geprüft (06.11.2026)“). „R-ui 2 und 4“ in `hintergrund.py:1` ist nicht auflösbar. | Nur den Ist-Zustand beschreiben, Verlauf nach `docs/VM.md` bzw. Änderungsprotokoll. | klein | keins |
| 3.3 | `distribute.py:22` und `:154–157` | Veraltet: „Software seit Ä-051 mit Auswahl“ und „wie vor Ä-051“, obwohl FIXED beides gleich behandelt. | Neu formulieren. | klein | keins |
| 3.4 | `devices.py:36–37` | Der Kommentar zu `AMBIGUOUS_FILE` steht hinter `VM_FOLDER`, also an der falschen Zeile. | Verschieben. | klein | keins |
| 3.5 | `jobs.py:627`, `bridge.py:5` | Feste Zahl im Docstring („nach 60 s hart“, „45 s“), der Code nutzt `vm.SHUTDOWN_TIMEOUT` bzw. `WAIT_SECONDS`. Veraltet, sobald sich ein Wert ändert. | Zahl aus dem Docstring nehmen oder ableiten. | klein | keins |
| 3.6 | Verzögerte Importe in `jobs.py` (276, 351, 411, 447, 468, 556, 681 …) und `automation.py` (78, 208) | Nur der Kommentar bei `jobs.py:370` begründet den Import (nas.py nicht auf dem Restore-Stick). Ob die anderen Zyklen vermeiden, ist nicht geprüft. | Je Fall einen Satz Begründung, oder nach oben ziehen, wo kein Zyklus besteht (mit Zyklus-Test). | klein | gering |
| 3.7 | `jobs.py:34–37` | Kommentare wiederholen den Feldnamen. | Streichen. | klein | keins |

Auskommentierter Code wurde in keiner der geprüften Dateien gefunden.

## 4. Doppelungen

| # | Stellen | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 4.1 | `devices.py:661`, `biosinfo.py:21`, `hwreport.py:21` (`short_time`); `devices.py:Snapshot.when` (`vm.py:441–446`); `imagecheck.py:145` (`short_date`) | `short_time` steht dreimal fast wörtlich, `inventory_export.py:90` nutzt schon `devices.short_time`. `Snapshot.when` liefert im Fehlerfall `created` statt `""`. Dazu inline `strftime("%d.%m.%Y %H:%M")` bzw. f-String-Variante in `ui.py` (1442, 1679, 1769, 1903, 1973, 4238, 4249, 4284), `backup_dialogs.py` (474, 650, 667), `device_window.py` (331, 1042), `vm_dialogs.py:365`. | Eine gemeinsame Stelle (z. B. `formate.py` mit `short_time`, `short_date`). Die zwei Zwillinge in `biosinfo` und `hwreport` zuerst umstellen, den Rest danach. | klein bis mittel | gering (Fehlerfall-Abweichung) |
| 4.2 | `nas.py:159` `format_gb`, `nas.py:432` `format_size`, `inventory_export.py:63` `_size`, `software.py:1470` `_size`, `usbtools.py:592` `gb`, `shrink.py:42`, `standalone.py:41`, `device_window.py:31`, `restore_dialog.py:19` `_gb`, `os_dialogs.py:534` `_gb`, `vm.py:795` `_gb_text`, `sysload.py:51` `gib` | Mehr als zehn Grössenformate mit abweichender Stellenzahl (TB `.1f` oder `.2f`, GB `.0f` oder `.1f`). Dezimal (`1e9`) und binär (`2**30`, `1024**3`) ohne erkennbare Regel gemischt. Inline-GB-Rechnungen in `jobs.py:329,530,684,686,761`, `automation.py:112,738,793,794,815`, `hwreport.py:64,71`, `hw_tab.py:100`. Aufrunden doppelt in `vm.py:631` und `:825`. | Ein `size_text(n, binary=…)`. Vorher entscheiden, ob die Abweichungen Absicht sind, da sich Anzeigetexte ändern können. | mittel | gering bis mittel (sichtbarer Text) |
| 4.3 | `nas.py:193–211`, `warranty.py:377–394`, `bitlocker_keys.py:170–187` | `_helper` und `call_helper` bis auf Helferpfad, Modulname und Timeout (90/90/30) wortgleich. `PROJECT_DIR` ebenfalls dreimal (`nas.py:25`, `warranty.py:39`, `bitlocker_keys.py:32`). Die Fehlertext-Behandlung weicht in `bitlocker_keys.py:187` ab (nur `stderr[:200]`), vermutlich Absicht wegen Schlüsseltext. Der `sudo -n`-Aufruf steht zusätzlich in `stick_dialog.py:62,71` und `pxelog.py:110`. | Ein Modul `rootcall.py` mit `call_helper(helper, module, args, stdin, timeout, expose_stdout)`. Die bisherigen Namen bleiben als dünne Hüllen, die Tests patchen sie. | mittel | gering |
| 4.4 | atomares Schreiben (tmp, dann `replace`) | Mindestens 15 Stellen: `nas.py:330`, `config.py:62`, `warranty.py:338`, `projekt.py:449`, `imagecheck.py:112`, `devices.py:230`, `automation.py:261`, `folder_colors.py:68`, `colstate.py:45`, `software.py:623`, `backups.py:240`, `oslib.py:371`, `pxe.py:455`, `transfer.py:43,377`, `bitlocker_keys.py:114`, `agentclient.py:79`, `deploy.py:137,521`, `linuxsetup.py:515`, `winprofile.py:532`, `filebackup.py:469`. Die Muster sind uneinheitlich (`with_suffix`, `with_name`, `.{name}.tmp`, Zufalls- oder PID-Suffix). | Ein `fsutil.write_atomic(path, data, mode=None)`, dann datei- weise umstellen. | gross gesamt, klein je Datei | gering |
| 4.5 | `usbjobs.py:102–207` und `helperlauf.py:129–152` | Beide parsen `PROGRESS`/`DONE`/`ERROR`. Die Meldung „Hilfsprogramm beendet mit Code … (sudo-Regel vorhanden? install.sh)“ steht gleichlautend in `usbjobs.py:205` und `helperlauf.py:151`. Beide Läufer sind produktiv (`pxe_dialog.py:207`, `ui.py:406`, USB-Dialoge). | Gemeinsames `parse_helper_line(line)`, siehe 2.5. | mittel | mittel |
| 4.4b | `agentclient.py:581–604`, `643–662`, `696–716`, `808–830`, `backups.py:422–440` | Sende-Schleife fünfmal kopiert (sha256, `chunk`-Schleife, Fortschritt alle 0.5 s, `file_end`, `except (BrokenPipeError, ConnectionResetError, ssl.SSLError)` mit `_agent_error(sock)`). Fortschrittsberechnung sechsmal, Fehler-Mapping fünfmal fast gleich (`agentclient.py:608–611, 676–679, 722–725, 836–839`, `backups.py:321–324, 451–454`). | Ein Helfer `_send_file(...)` plus Kontextmanager für das Fehler-Mapping. Die Cancel-Texte unterscheiden sich. | mittel | gering |
| 4.6 | `agentclient.py:175, 189, 201, 246, 734` | Meldung „Agent zu alt – Agent-Stick bzw. Netzwerkstart …“ fünffach, `_old_agent` (734) wird nur in 752, 769, 806 benutzt. | `_old_agent` vorziehen und überall nutzen, Text als eine Konstante. | klein | keins |
| 4.7 | `jobs.py:307–329` und `automation.py:723–738`; `jobs.py:562–570` und `automation.py:826–837` | Disk-Fortschritt (`sizes`/`total`/`done_parts`) wird doppelt gerechnet. Customize-Ergebniszeilen fast gleich. | `jobs.ImageProgress(disk)` mit `fraction(ev)` und `jobs.customize_lines(...)`. | mittel | gering |
| 4.8 | `jobs.py` mehrfach (293–298, 331–336, 740–742, 771–774) | Achtmal dasselbe Muster `except Exception as e: after(job, None, e); raise`. | Dekorator oder Kontextmanager `_report_failure(after, job)`. | klein | keins |
| 4.9 | `pxe.py:257–267` `mac_of` und `pxelog.py:133–143` `arp_table`; `UNITS` (`pxe.py:41`, `pxelog.py:25`); `HTTP_FILES` (`pxe.py:42`, `pxelog.py:47`); `pxe.is_active` (`pxe.py:444`) und `pxelog.unit_states` (`pxelog.py:90`) | ARP-Parsing, Konstanten und `systemctl is-active` doppelt. `unit_states` hat keinen Timeout, `is_active` hat 10 s. | `mac_of(ip)` als `arp_table().get(ip)`, gemeinsame Konstanten, Timeout übernehmen. | klein | gering |
| 4.10 | `devices.py:140, 247, 331, 391`, `register_vm` (367–368), `_unique_disks` (183), `Device.hardware` (127), `default_name` (154) | `{n["mac"].lower() for n in inv.network if n.get("mac")}` an vier Stellen, Disk-Seriennummern dreimal, Hardware-String zweimal. | `_inv_macs(inv)`, `_inv_disk_serials(inv)` und eine DMI-Hilfsfunktion. | klein | keins |
| 4.11 | `devices.py:546–636`, `oslib.py:454–500`, `archive.py:118–162` | Ordnerverwaltung (`make_folder`, `rename_folder`, `delete_folder`, `folder_color`, `set_folder_color`, `move_folder`) dreimal nachgebaut. `MAX_DEPTH = 3` dreimal (`devices.py:23`, `oslib.py:35`, `archive.py:21`). | Gemeinsame Pfad- und Tiefenprüfung samt Farb-Wrapper. Modulspezifische Regeln bleiben vor Ort. | mittel bis gross | gering bis mittel |
| 4.12 | `free_name`: `nasfiles.py:224`, `archive.py:179`, `oslib.py:503` | Drei Varianten mit anderem Verhalten bei Endungen (`stem (2).ext` gegen `sda (2).img.zst`). | Zusammenführen, falls der Unterschied nicht gewollt ist. | klein bis mittel | mittel (Dateinamen auf dem NAS ändern sich) |
| 4.13 | `nas._dir_size` (`nas.py:361`), `nasfiles.measure` (`nasfiles.py:137–143`), `plan_copy` (`nasfiles.py:207–220`) | Verzeichnisgrösse per `os.walk` plus `lstat` dreimal. | Ein `tree_size(path)`. `imagecheck.py:204` ruft die private `nas._dir_size`, daher zu `nas.dir_size` machen. | klein | keins |
| 4.14 | `imagecheck.py:25–28`, `hwreport.py:12–15` und Hex-Werte `#2e7d32`, `#c62828`, `#757575` in `bios_tab.py:20`, `vm_dialogs.py:14,305`, `ui.py:87–111`, `device_window.py:787,793`, `uikit.py:79,145`, `restore_dialog.py:292`, `automation_tab.py:386`, `folder_colors.py:27,30` | Status-Tabellen `OK/SYMBOL/LABEL/COLOR` und Farbliterale vielfach. | `farben.py` mit `GREEN`, `RED`, `GREY`, `AMBER`. | klein bis mittel | keins |
| 4.15 | `helpsearch.py:16` und `:53` `_norm` | Macht dasselbe wie `textnorm.nfc` (`:27`), nutzt aber `lower` statt `casefold`. Der Name `_norm` kommt auch in `jobs.py:90` und `winprofile.py:258` vor, mit anderer Bedeutung. | `helpsearch` auf `textnorm.nfc` umstellen. Beim Vereinheitlichen `lower` gegen `casefold` abwägen. | klein | gering |
| 4.16 | `archive.py:40–44` `Folder.count/size`, `oslib.py:345–348` | Baumklassen mit denselben Methoden ohne gemeinsame Basis. `backups.py:88` `_safe_rel` und `transfer.py:198` prüfen ähnlich, mit anderem Rückgabetyp. | Gemeinsame Basis bzw. Hilfsfunktion, nur wenn 4.11 ohnehin angefasst wird. | mittel | gering |

## 5. Namen

| # | Stelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 5.1 | `automation.py:596` `error: dict` | Enthält auch `error["software"]` und `error["tweak"]` (`:850, 854`, gelesen `:632–635`), ist also kein reiner Fehler. | `outcome` oder `result` mit Feldern `step`, `message`, `software`, `tweak`. | klein bis mittel | gering |
| 5.2 | `jobs.py:503` Parameter `software` | Überdeckt den Modulnamen und erzwingt `from okula_recovery import software as softlib` (`:540, 733`). `jobs.software_history` (`:459`) klingt wie `software.history_text` (`software.py:1535`), tut aber Verschiedenes. | `software_opts` bzw. `pending_history`. | klein | gering |
| 5.3 | `vm.py:1159` `Virsh.list`, `:1131` `Virsh.virsh`; `pxelog.MAC` (`pxelog.py:28`), `pxe.MAC_RE` (`pxe.py:43`), `vm.MAC_RE` (`vm.py:58`); `oslib.inspect` (`oslib.py:240`) | Überdeckt das Builtin bzw. den Klassennamen. Gleicher Name für Regex-Quelltext und kompiliertes Muster. Name wie stdlib-Modul. | `list_vms`, `_call`, `MAC_PATTERN` bzw. `VM_MAC_RE`. | klein bis mittel | keins |
| 5.4 | `devices.py:717` `bios_mode` | Liefert `bool`, während `boot_mode` (`:677`) einen String liefert. | `is_legacy_bios`. | klein | gering |
| 5.5 | `hwreport.store` (`:53`), `biosinfo.risky` (`:176`) | `store` speichert nichts, es setzt `dev.hwtests`. `risky` liefert einen Warntext, kein bool. | `remember` bzw. `risk_warning`. | klein | keins |
| 5.6 | `usbjobs.py:212–213` | `USB_DEVICE = "usb"` und `KIND = "usb"` haben denselben Wert bei verschiedener Rolle. `distribute.Plan.entries: list[tuple]` hat fünf positionsabhängige Felder (`distribute.py:133`). | Eigene Namen bzw. `NamedTuple`. | klein | keins |
| 5.7 | `hintergrund.Laufnummer`, `absturz.py:216,223` | Englische Methoden `next`, `current`, `guard`. `HangWatch.check` liefert die Strings `"haengt"` und `"frei"` als lose Werte. | Konstanten. Für neue Module eine Namensregel in `CLAUDE.md` festhalten (Modulnamen mischen Deutsch und Englisch). Eine Umbenennung bestehender Module lohnt kaum. | klein | keins |
| 5.8 | `projekt.py` (`ARTEN`, `NOTIZ_ARTEN`, `HAKEN`, `PRIOS`, `bezug`) | Deutsche Konstanten neben englischen Funktionen, vermutlich Absicht (Werte stehen so in den Daten), aber nirgends erklärt. | Ein Satz im Modul-Docstring. | klein | keins |

## 6. Fehlerbehandlung

| # | Stelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 6.1 | `usbjobs.py:331` | Der Kommentar sagt „AgentError“, gefangen wird alles. Ein Programmfehler in `jm.start` erscheint als „Busy“ und der Nutzer liest „wird gerade verwendet“. | Auf `agentclient.AgentError` einengen. | klein | gering |
| 6.2 | `bandwidth.py:154` | `except Exception: pass` um `on_rate_change` ohne Begründung. | Kommentar oder auf `OSError`/`ValueError` einengen. | klein | gering |
| 6.3 | `projekt.py:365,381` | `except Exception as e`, die Seite wird trotzdem gezeigt, der Fehler aber nicht an den Nutzer gemeldet. | Mindestens loggen. | klein | gering |
| 6.4 | `nas.py:118–119`, `oslib.py:623–624`, `pxelog.py:141–142` | `except OSError: pass` ohne Begründung. In `nas.py` fehlt dadurch der Schritt „Speicher“ stillschweigend in der Liste. | Ein Satz Begründung. | klein | keins |
| 6.5 | `pxestatus.py:98,105` | Derselbe Block `sys.excepthook(*sys.exc_info())` zweimal. `automation.py:552–562` hat drei `try/except Exception: pass` mit Docstring-Begründung. `wire.py:70` fängt `Exception` und löst neu aus. | Helfer `_safe(fn)` bzw. `try/finally`. | klein | keins |

## 7. Magische Zahlen und Modulgrösse

| # | Stelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 7.1 | `agentclient.py:354, 473, 597, 656, 710, 824`, `backups.py:303, 384, 441`, `clonezilla.py:210`, `nasfiles.py:259` | `0.5` als Fortschrittsintervall an rund 10 Stellen, dazu `Notifier.interval = 2.0` (`agentclient.py:257`). | `PROGRESS_INTERVAL`. | klein | keins |
| 7.2 | `agentclient.py:149, 221, 336, 575, 637, 692, 745, 765`, `backups.py:274, 417, 461, 485`; `nas.py:203, 244`; `wire.py:66` | Socket- und Prozess-Timeouts 15, 20, 90, 180, 300, 900, 1800 als Literale. | `TIMEOUT_*`-Konstanten. Der Text „bis 90 s“ in `nas.py:273` sollte aus `RENAME_ATTEMPTS`/`RENAME_PAUSE` abgeleitet werden. | klein | keins |
| 7.3 | `backups.py:141, 381`, `oslib.py:576, 584, 610, 86`, `vm.py:554, 825, 1033, 1217, 1329, 505–507, 857, 960–961`, `isofetch.py:36, 64`, `clonezilla.py:205`, `jobs.py:329` | Byte-Grössen (`4 * 1024 * 1024`, `8 * 1024 * 1024`, `10**9`, `2**30`) als Literale. `GB = 10**9` steht in `vm.py:620`, wird aber vorher und nachher inline wiederholt. | `CHUNK` und `GB` zentral pro Modul bzw. gemeinsam. | klein | keins |
| 7.4 | `jobs.py:520, 528, 760`, `automation.py:805, 812, 814`, `isofetch.py:68–69` | Fortschrittsanteile `0.3`, `0.8`/`0.2`, `0.15`/`0.3`/`0.7`, `0.95`/`0.96` als Literale. | Benannte Konstanten. | klein | keins |
| 7.5 | `sysload.py:39, 47` | `mbit()` schaltet bei `1e6`, `rates()` bei `1e5`, uneinheitlich. | Begründen oder benannte Schwellen vereinheitlichen. | klein | gering |
| 7.6 | `devices.py:478`, `pxelog.py:26, 171, 258, 285`, `vm.py:759, 1360`, `config.py:52`, `warranty.py:321, 466` | `[:10]` parallel zu `MAX_HISTORY` ohne Konstante, `SINCE = "-6h"` nicht an den Text „letzten 6 Stunden“ gekoppelt, `[:44]` hängt am 48-Zeichen-Limit von `NAME_RE`, `max(1, min(10, …))`, zwei handgeschriebene Regex neben `SERIAL_RE` (`warranty.py:54`). | Je eine benannte Konstante, `PRODUCT_RE`. | klein | keins |
| 7.7 | `vm.py` (1560 Zeilen) | Klar getrennte Abschnitte: Profil und Identität 98–247, XML 250–420 und 1084–1098, Snapshot-Typen 422–533, Grow/RestoreWays 618–703, Zwilling 706–981, `Virsh` 1101–1560. | `vm_twin.py` (ca. 275), `vm_virsh.py` (ca. 460), `vm_xml.py`, ggf. `vm_grow.py`. Re-Exports in `vm.py`, weil `ui.py`, `vm_dialogs.py`, `jobs.py` und Tests über `vm.X` zugreifen. | mittel | gering (reines Verschieben) |
| 7.8 | `jobs.py` (1012) | `Job`/`JobManager` (1–270) vermischt mit zehn `*_work`-Fabriken und verstreuten Textkonstanten (`SOFTWARE_LATER`/`SOFTWARE_NEXT` mit `software_plan` dazwischen, `OFFLINE_LATE`, `ADS_*`, `TWEAK_*`). | `jobs.py` (Kern), `jobworks.py`, Texte zusammenziehen. Re-Exports nötig, Tests greifen über `jobs.`. | gross | mittel |
| 7.9 | `agentclient.py` (906), `automation.py` (890), `inventory.py` (439), `projekt.py` (581), `nas.py` (438), `usbjobs.py` (347) | Mehrere Themen pro Modul: Image-Übertragung (285–613) neben Windows-Installation, Countdown, Notifier. Settings und Vorlagen (1–290) neben `Engine`. `inventory.py` mit GPU, OS-Erkennung, SMART. `projekt.py` mit Markdown-Parser, Git-Status, `FeedbackStore`. `nas.py` mit Verbindung/Mount und Image-Erkennung. `usbjobs.py` 46–207 Prozessläufer, 210–347 Auftragsliste. | `imageio.py`, `automation_settings.py`, `inventory_gpu.py` und `inventory_os.py`, `projekt_markdown.py` und `projekt_feedback.py`, `nas_images.py`, `usbhelper.py`. | gross | mittel (viele Importe in `ui.py` und Tests) |

## Tests (grob)

Es wurden keine Importe nicht mehr vorhandener Module gefunden (geprüft auf Modulebene, nicht auf Funktionsebene).

| # | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|
| T-1 | Hilfsklassen und Fixtures liegen in Testdateien und werden quer importiert. `test_restore.py` liefert `can_run`, `sh`, `loop_disks`, `sha`, `SWAP_UUID` an sieben Dateien. `test_standalone` und `test_clonezilla` importieren ganze Testmodule. Weiter: `test_software` (`NSIS`, `INNO`, `Library`, `FakeMounts`), `test_wintweaks` (`FakeMounts`, `steps`), `test_offline_tweak` (`OfflineBase`, `PINS`, `make_hive`), `test_copyprofile.HiveWriter`, `test_vm.FakeVirsh`, `test_transfer.Machine`, `test_vm_twin.SERVER`, `test_automation.wait_for`, `test_help.CHAPTERS`. Wer eine Datei umbenennt, bricht andere. | Gemeinsame Module nach dem Muster `tests/isofixtures.py`: `loopfixtures.py`, `hivefixtures.py`, `fakes.py`. | mittel | gering |
| T-2 | `FakeMounts` dreifach (`test_wintweaks.py:674`, `test_software.py:601`, `test_distribute_software.py:140`), `FakeVirsh` doppelt (`test_vm.py:199`, `test_neustart.py:180`). | Nach `tests/fakes.py`, vorher Unterschiede prüfen. | klein bis mittel | gering |
| T-3 | Weitere Fakes mit vermutlich ähnlicher Rolle: `FakeRun`/`FakeRunner`, `FakeAgent`/`FakeTweakAgent`, `FakeStore`, `FakeJM`, `FakeNas`, `FakeNet`. Nur nach Namen vermutet, nicht gelesen. | Vergleichen, nur bei echter Überlappung zusammenführen. | mittel | mittel |
| T-4 | Grosse Testdateien: `test_software.py` 833, `test_wintweaks.py` 831, `test_automation.py` 737, `test_installerinfo.py` 671, `test_imaging.py` 542, `test_wininstall.py` 505, `test_copyprofile.py` 481, `test_vm.py` 452. | Erst nach T-1/T-2 nach Unterthema teilen (`software`, `wintweaks`). | mittel | gering |
| T-5 | 174 Treffer auf ID-Muster in 49 Testdateien (teils Testdaten unter `tests/data/projekt/docs/`, getrennt nicht gezählt). Spitzenreiter: `test_wintweaks.py` 15, `test_projekt.py` 14, `test_rest_vor_anmeldung.py` 10, `test_wininstall.py` 9, `test_software.py` 9. | IDs in Kommentaren und Testnamen durch Sachbeschreibung ersetzen. | klein bis mittel | keins |
| T-6 | Tests, die nur Texte oder Konstanten spiegeln, sind nur nach Namen vermutet: `test_ae048_hinweise.py` (`StartHintTest`, `SetupLineTest`, `OneDriveTest`), `test_ui_klein.py`, `test_rest_vor_anmeldung.py` (`ScriptTextTest`, Zeile 159). Nicht belegt. | Prüfen, dann streichen oder auf Verhalten umstellen. | klein | gering |
| T-7 | Tests zu Code, der nach 1.1 bis 1.4 und 1.6 gelöscht würde: `test_network.py:26–50`, `test_folder_colors.py:154–158, 187–189`, `test_pxe.py:24,28`, `test_vm_devices.py:82`, `test_usbjobs.py:62`, `test_absturz.py`. | Gleichzeitig mit dem Code entfernen. | klein | keins |

**Testdateien nach Auftrags-ID, Vorschlag nach Thema:**

| Datei | Inhalt (nach Klassennamen, Inhalt nicht gelesen) | Vorschlag |
|---|---|---|
| `test_ae048_agent.py` (377 Z.) | `SplitTest`, `UmountAndRunTest`, `LayoutTest`, `TargetMarkerTest`, `ControlServiceTest`, `PowerTest`, `DiskPrefixTest`, `NoticeThreadTest`, `DeliverRollbackTest`, `TweakOfflineRestTest` | Aufteilen. Neue Datei `test_agent_steuerung.py` für die ersten acht, `DeliverRollbackTest` nach `test_deploy.py`, `TweakOfflineRestTest` (nutzt `OfflineBase`) nach `test_offline_tweak.py`. |
| `test_ae048_hinweise.py` (130 Z.) | `OneDriveTest`, `StartHintTest`, `SetupLineTest` | `SetupLineTest` nach `test_winsetup.py`, die anderen nach `test_wintweaks.py`. Zuerst T-6 prüfen. |
| `test_ae048_win.py` (50 Z.) | `ExitCodeTest`, `ScriptTest`, importiert `NSIS` und `Library` aus `test_software` | In `test_software.py`, oder `test_software_installer.py`, falls zu gross. |
| `test_inuse.py` (193 Z.) | `InUseTest`, `UiInUseTest` | `test_jobs_belegt.py`, oder `InUseTest` nach `test_jobs.py` und `UiInUseTest` nach `test_ui_klein.py`. |
| `test_rest_vor_anmeldung.py` (294 Z.) | `LockAndConsumerOfflineTest`, `ToolLogTest`, `ScriptTextTest`, `ClockTest` | `test_offline_restlauf.py`, oder `LockAndConsumerOfflineTest` nach `test_offline_tweak.py`. |
| `test_erkennung.py` (370 Z.) | nicht gelesen | Prüfen, ob es zu `devices.py` oder `discovery.py` gehört. |

Module ohne eigene Testdatei, nach Dateinamen: `filebackup`, `isofetch`, `loadbar`, `uikit`, `ui`, `wol`, `systools`, `udf`, `config`, `projekt_server`, `helpsearch`, `hwreport` und mehrere Dialogmodule. Die Abdeckung kann indirekt bestehen.

## Vorschlag Aufräum-Pakete (nach Nutzen/Aufwand)

Jedes Paket sollte nach jedem Commit `python3 -m unittest discover -s tests -t .` durchlaufen.

| Paket | Dateien | Inhalt | Grösse |
|---|---|---|---|
| **P1 Toter Code** | `network.py`, `archive.py`, `oslib.py`, `devices.py`, `pxe.py`, `jobs.py`, `usbjobs.py`, `absturz.py`, `backups.py`, `automation.py`, `pxestatus.py`, `stick_dialog.py` und zugehörige Tests | 1.1 bis 1.8, 1.10, T-7. 1.9 und `Limiter.total` / `Throttle.flushes` zuerst klären. | 2 Commits, klein |
| **P2 Kommentare entschlacken** | `jobs.py`, `automation.py`, `distribute.py`, `devices.py`, `vm.py`, `demostore.py`, `nas.py`, `pxestatus.py`, `helperlauf.py`, `absturz.py`, `hintergrund.py`, `bridge.py` | 3.1 bis 3.5, 3.7, ID-Verweise in Docstrings streichen, veraltete Texte, `devices.py:36–37` | 3 Commits, klein, ohne Risiko |
| **P3 Konstanten** | `agentclient.py`, `backups.py`, `nas.py`, `vm.py`, `oslib.py`, `jobs.py`, `automation.py`, `isofetch.py`, `clonezilla.py`, `pxelog.py`, `sysload.py` u. a. | 7.1 bis 7.6, `PROGRESS_INTERVAL`, `TIMEOUT_*`, `GB`, `CHUNK`, Fortschrittsanteile | 2 bis 3 Commits, klein |
| **P4 Format-Zwillinge** | `devices.py`, `biosinfo.py`, `hwreport.py`, `helpsearch.py`, `imagecheck.py`, später die Grössenfunktionen | 4.1, 4.15, danach 4.2. Gemeinsames `formate.py`, Anzeigetexte vorher entscheiden. | 2 bis 3 Commits, klein bis mittel |
| **P5 Kleine Doppelungen** | `agentclient.py`, `jobs.py`, `pxe.py`, `pxelog.py`, `devices.py`, `nas.py`, `nasfiles.py`, `imagecheck.py`, `pxestatus.py` | 4.6, 4.8, 4.9, 4.10, 4.13, 6.2 bis 6.5 | 3 Commits, klein |
| **P6 Namen** | `jobs.py`, `vm.py`, `devices.py`, `hwreport.py`, `biosinfo.py`, `usbjobs.py`, `distribute.py`, `automation.py` | 5.1 bis 5.6 mit Anpassung der Aufrufer in `ui.py` und Tests | 2 bis 3 Commits, klein bis mittel |
| **P7 Test-Fixtures** | `tests/test_restore.py` u. a., neue `tests/loopfixtures.py`, `hivefixtures.py`, `fakes.py` | T-1, T-2, danach T-3 | 3 Commits, mittel |
| **P8 Test-Umbenennungen** | `test_ae048_*.py`, `test_inuse.py`, `test_rest_vor_anmeldung.py` | Tabelle oben, ein Schritt je Commit, danach T-5 und T-6 | 3 Commits, mittel |
| **P9 Root-Helfer und Schreibhelfer** | neu `rootcall.py`, `fsutil.py`; `nas.py`, `warranty.py`, `bitlocker_keys.py`, dann die 15+ Schreibstellen | 4.3 zuerst (3 Dateien), 4.4 danach dateiweise | 3 Commits (4.3), 4.4 über mehrere Pakete |
| **P10 Sende-Schleife** | `agentclient.py`, `backups.py` | 4.4b mit `_send_file` und Fehler-Mapping, dazu `PROGRESS_INTERVAL` | 2 bis 3 Commits, mittel |
| **P11 Lange Funktionen, risikoarm** | `vm.py` (2.2, 2.3), `pxelog.py` (2.4), `inventory_export.py`, `hwreport.py` (2.9) | Gute Testabdeckung, Verhalten unverändert | 3 Commits, mittel |
| **P12 `vm.py` aufteilen** | `vm.py` → `vm_twin.py`, `vm_virsh.py`, `vm_xml.py` | 7.7, reines Verschieben mit Re-Exports | 3 Commits, mittel |
| **P13 Lange Funktionen, heikel** | `automation.py` (2.1), `usbjobs.py` und `helperlauf.py` (2.5, 4.5), `clonezilla.py`, `bridge.py`, `devices.match` (2.10), `agentclient.create_image` (2.6) | Je Funktion ein Commit, bei `verify`, `setup` und `match` vorsichtig | je 2 bis 3 Commits, gross, mittleres Risiko |
| **P14 Grosse Modulaufteilung** | `jobs.py`, `agentclient.py`, `automation.py`, `inventory.py`, `projekt.py`, `nas.py` | 7.8, 7.9, nach P2 und P3, mit Re-Exports | gross, mittleres Risiko |
| **P15 Ordnerverwaltung und Farben** | `devices.py`, `oslib.py`, `archive.py`, UI-Module für Farben | 4.11, 4.12, 4.14. 4.12 zuerst mit Dominik klären (Verhalten bei Namen). | gross, gering bis mittleres Risiko |

## Offene Fragen an Dominik

1. **4.2 und 4.12:** Sind die unterschiedlichen Stellenzahlen bzw. Namensformen (`stem (2).ext` gegen `sda (2).img.zst`) Absicht? Davon hängt ab, ob das Zusammenführen das Verhalten ändert.
2. **1.9:** Gibt es noch Demo-Speicher aus der Zeit vor Ä-041?
3. **Neue Module:** Soll `CLAUDE.md` eine Namensregel für neue Module bekommen (Deutsch oder Englisch)?