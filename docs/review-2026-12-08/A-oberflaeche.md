# Ä-054 Review A – Oberfläche (nur gelesen, nichts geändert, nichts committet)

**Grenzen der Prüfung:**
- Bash war für Python (`-c`, `-m pyflakes`) gesperrt. Ich konnte deshalb weder ein AST-Skript noch pyflakes laufen lassen und habe nur mit Grep und Read gearbeitet.
- Funktionslängen sind aus den Abständen der `def`-Zeilen berechnet, auf etwa ±3 Zeilen genau.
- Ungenutzte Importe habe ich nur in `ui.py` gegengeprüft (alle genutzt).
- Toten Code habe ich stichprobenartig geprüft, nicht flächendeckend. Vor Paket 1 sollte pyflakes oder vulture über alle 24 Dateien laufen, auf einem Rechner mit Python-Zugriff.
- Befunde aus `REVIEW-2026-11-25.md` stehen nicht nochmals hier. Die sauberkeitsrelevanten sind erledigt: `vm_power`, `windows_disk` und `getattr(self,"_image_tree")` sind weg, `tests/test_ui_klein.py:97-106` prüft das.

Eine Kleinigkeit vorab: Der Kommentar-/ID-Befund (3.1) ist der auffälligste Punkt, toter Code und auskommentierter Code sind dagegen kaum vorhanden.

## 1. Toter Code
Die Dateien sind in diesem Punkt sauber. Gefunden habe ich nur Folgendes:

| # | Fundstelle | Befund / Beleg | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 1.1 | `uikit.py:179` `numbered_section(..., number, ...)` | Der Parameter `number` ist bei 11 von 13 Aufrufen `""` (`hw_tab.py:35,55`, `bios_tab.py:46,50`, `device_window.py:658-726`). Nur `automation_tab.py:188` übergibt Zahlen, dort über einen reinen Wrapper `section()` (Z. 188-189). | Zwei Funktionen `section(...)` und `step_section(number, ...)`. Den Wrapper in `automation_tab.py` entfernen. | klein | keins |
| 1.2 | `uikit.py:218-222` `power_tip` und `uikit.py:219,247` | Lokale Importe (`from okula_recovery import neustart`, `colstate`) ohne erkennbaren Grund. Beide Module importieren `uikit` nicht (nicht geprüft, ob `neustart` es tut). | Wenn kein Zyklus besteht, nach oben ziehen. Sonst Kommentar mit Grund. | klein | gering |
| 1.3 | `ui.py:1021`, `ui.py:3315-3319` | `getattr(self, "store", None)` und `hasattr(self, "demo_item" / "image_store")` prüfen Attribute, die im Konstruktor ohnehin gesetzt werden. Sie sind Reste der Aufbaureihenfolge. | Im Konstruktor vor dem ersten Aufruf initialisieren, Abfragen streichen. | klein | gering |
| 1.4 | `device_window.py:366-370, 437, 530-531, 804-817, 841, 879, 909, 1146`, `stick_dialog.py:181-212, 397`, `automation_tab.py:566-567`, `usb_dialogs.py:383`, `pxe_dialog.py:163`, `restore_dialog.py:276` | Rund 25 `getattr/hasattr(self, "…")` auf eigene Attribute. Das ist kein toter Code, aber die Zweige „Attribut fehlt“ sind überflüssig, wenn die Attribute in `__init__` stehen. Die Dialoge haben dafür keine Initialisierung. Der Grund ist die Reihenfolge: Signale feuern, bevor alles gebaut ist. | Attribute vorab in `__init__` auf Standardwerte setzen. Beispiele sind `self._netboot_updating = False`, `self.busy = False` und `self._guest_timer = 0`. | mittel | gering |
| 1.3a | `stick_dialog.py:183` | `log = getattr(self, "_log", None) or getattr(self, "append_log", None)`. Die Mixin-Methode rät, wie das Log in der Host-Klasse heisst (siehe 5.2). | Einheitlich `append_log` (siehe 4.3). | klein | gering |

Folgende Funktionen sind nur über Tests oder Importe in anderen Modulen sichtbar, aber nicht tot: `stick_result_texts` (`stick_dialog.py:23`, intern von `show_stick_result` genutzt, zusätzlich in `tests/test_stick.py`), `result_status` und `BLANK_ANYWAY` (in `ui.py:2986` benutzt). Von mir geprüft und als genutzt befunden: `platform_text`, `dark_theme`, `rgba_hex`, `power_tip`, `show_shortcuts`, `local_files`, `key_problem`, `_hint_wrapped`, `disks_get`, `usb_manager`, `sync_netboot`, `netboot_changed`.

## 2. Zu lange Funktionen (Richtwert > 60 Zeilen)
Die meisten sind Konstruktoren, die ein ganzes Fenster aufbauen. Gliederung nach Widgetgruppen ist risikoarm, weil nur Methoden ausgelagert werden.

| # | Fundstelle | Länge | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 2.1 | `os_dialogs.py:545` `InstallDialog.__init__` | ca. 204 | `_build_target`, `_build_options`, `_build_windows_opts`, `_build_linux_opts`. `_update` (Z. 846, ca. 84) in `_update_windows` und `_update_linux` teilen. | mittel | gering |
| 2.2 | `restore_dialog.py:24` `RestoreDialog.__init__` | ca. 169 | `_build_source`, `_build_target`, `_build_options`, `_build_log`. | mittel | gering |
| 2.3 | `automation_tab.py:143` `AutomationTab.__init__` | ca. 146 | Pro Abschnitt eine Methode `_build_backup`, `_build_restore`, `_build_adapt`, `_build_send`, `_build_finish`. Die Zeilen 188-284 sind schon fünf Blöcke. | mittel | gering |
| 2.4 | `software_ui.py:304` `SoftwareLibraryWindow.__init__` | ca. 140 | Toolbar, Liste und Drop-Ziel als `_build_toolbar`, `_build_list`. | mittel | gering |
| 2.5 | `device_window.py:76` `DeviceWindow.__init__` | ca. 131 | Pro Reiter eine Methode. Teils gibt es sie schon (`_build_jobs`, `_build_images`), die übrigen Reiter wie Disks, Verlauf und Notizen sind inline. | mittel | gering |
| 2.6 | `os_dialogs.py:269` `BootStickDialog.__init__` | ca. 123 | `_build_mode`, `_build_windows_opts`, `_build_log`. | mittel | gering |
| 2.7 | `ui.py:627` `_build_images_tab` | ca. 121 | Toolbar, Baum und Drag-Verdrahtung trennen. Die Spaltendefinition (Z. 670-700) wird zu `_image_columns()`. | mittel | gering |
| 2.8 | `ui.py:2385` `_on_device_button` | ca. 118 | Kontextmenü als `_device_menu(dev)` mit je einer Methode pro Gruppe (VM, Netzwerk, Aufträge). Der Hilfsbau `add()` kommt aus 4.1. | mittel | gering |
| 2.9 | `ui.py:2081` `_build_device_pane` | ca. 115 | Tabelle, Spalten und Knopfleiste trennen. | mittel | gering |
| 2.10 | `nas_dialog.py:19` `NasDialog.__init__` | ca. 107 | `_build_form`, `_build_buttons`, `_build_shares`. | klein | gering |
| 2.11 | `ui.py:128` `MainWindow.__init__` | ca. 103 | Zustand, Timer und Aufbau gliedern (`_init_state`, `_start_timers`). Die Kommentare Z. 140-176 zeigen schon die Blöcke. | klein | gering |
| 2.12 | `stick_dialog.py:268` `StickDialog.__init__` | ca. 100 | wie 2.10. | klein | gering |
| 2.13 | `ui.py:1986` `_on_images` | ca. 95 (mit verschachtelten `strip`/`add`) | Baumaufbau `_fill_image_tree` getrennt vom Zwischenspeichern. | mittel | gering |
| 2.14 | `device_window.py:655` `_build_network` (ca. 95), `:815` `update_netboot` (ca. 93) | je ca. 93 | Die Abschnitte Wake-on-LAN, Netzwerkstart zuerst, VM und Protokoll stehen schon als `numbered_section`-Blöcke. Je Block eine Methode. | mittel | gering |
| 2.15 | `pxe_dialog.py:23` (89), `inventory_dialog.py:35` (86), `image_dialog.py:34` (85), `automation_tab.py:575` `WindowsTweakDialog.__init__` (86), `os_dialogs.py:846` `_update` (84), `backup_dialogs.py:458` (80), `vm_dialogs.py:312/157` (78/77), `software_ui.py:783` (79) | 77-89 | Gleiches Muster, niedrigere Priorität. | klein je Stück | gering |
| 2.16 | `ui.py:231` `_build_menubar` | ca. 72 | Menüaufbau aus `MENU_LABELS` und Handlerzuordnung trennen. Ob eine Tabelle Titel → Handler die Zuordnung vereinfacht, ist ungeprüft. | klein | gering |
| 2.17 | Knapp über oder bei 60: `ui.py:2974` `vm_start` (61), `:2899` `_twin_restore` (60, mit tief verschachteltem `work`/`after`), `:1812` `_build_backups_tab` (62), `:4049` `start_install` (59), `:4206` `start_file_restore` (59), `backup_dialogs.py:186-244` (59) | 59-62 | Nur bei Gelegenheit. | klein | gering |

Tiefe Verschachtelung mit Rückrufen `work()` → `done()` → `after()` steht auf `ui.py:2910-2951`, `:3995-4028` und `:4068-4104`. Das ist lesbar, aber mit lokalem Zustand überladen. Eine Hilfsklasse pro Vorgang (Zwilling, Restore-mit-Vergrössern) wäre ein eigener, grösserer Auftrag.

## 3. Kommentare und Docstrings

| # | Fundstelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 3.1 | 206 ID-Verweise in 18 Dateien: `ui.py` 101, `automation_tab.py` 21, `software_ui.py` 18, `os_dialogs.py` 15, `restore_dialog.py` 14, `device_window.py` 11 | Beispiele aus `ui.py`: `1064/1072/1083/1485/1506/1511 # B-026` stehen an sechs Stellen mit gleichem Aufruf `_in_use(...)`. Weitere: `159/160/449/540/997/1021/1271/1386/1419/1584/1626/1669/1675/1744 # Ä-048 (R-ui 2/4/5/6/7)`. Sie verweisen auf Review-Befunde im Prompt und nützen dem Leser nach der Umsetzung nichts. `:1017` und `:1539` beginnen Docstrings mit „B-026:“. | Die ID gehört in AENDERUNGEN.md und die Commit-Meldung. Im Code den Grund in einem Satz behalten (z. B. „NAS nicht im GTK-Thread lesen“), die ID und „(R-ui n)“ streichen. Ausnahme: ein ID-Verweis bleibt, wo er die einzige Erklärung eines unüblichen Verhaltens ist. | mittel (reine Kommentare, viele Stellen) | keins |
| 3.2 | `ui.py:315, 339, 381`, `uikit.py:212` | Docstrings mit mehreren Sätzen und ID, z. B. `339-340` („B-032: aus dem zuletzt im …“). | Auf einen Satz kürzen. | klein | keins |
| 3.3 | `uikit.py:212` | Der Kommentar „Ä-045: zwei eindeutige Neustart-Knöpfe … statt eines Symbols ‚Neu starten‘“ beschreibt die Geschichte, nicht den Code. | Streichen oder auf „Neustart in Windows / Agent, Herunterfahren“ kürzen. | klein | keins |
| 3.4 | `hw_tab.py:21`, `bios_tab.py:23` | Zeile `_esc` ohne Docstring, Name sagt nichts (siehe 4.2). | – | – | – |
| 3.5 | `bios_tab.py:28` | Der Kommentar „Spalten: Einstellung (Markup), hier (Markup), …“ steht **über** `def __init__` statt im Docstring und gehört zur Spaltenliste im Konstruktor. | Zur Spaltendefinition verschieben. | klein | keins |
| 3.6 | `help_window.py:1872` Docstring und `:1885` | `label.set_line_wrap(True)` wiederholt `wrap=True` aus Z. 1882. | Zeile 1885 streichen. | klein | keins |

Ein Kommentar widerspricht nicht dem Code: Auf eine „veraltete“ Fundstelle bin ich nicht gestossen, deshalb gibt es dazu keinen Befund. Auskommentierten Code gibt es nicht. Ein Grep nach auskommentierten Anweisungen in allen 24 Dateien blieb ohne Treffer.

## 4. Doppelungen

| # | Fundstelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 4.1 | `ui.py:804, 856, 920, 2398`, dazu `Gtk.Menu()`/`MenuItem(label` 24-mal in `ui.py`, `software_ui.py`, `device_window.py` | Die geschachtelte Funktion `add(label, handler, sensitive=True)` steht viermal wortgleich in `ui.py`. Die Zeile 806 ruft `handler(None)`, die anderen drei `handler()`. | `uikit.menu_item(menu, label, handler, sensitive=True)`. | klein | gering (Z. 806: Handler mit `None` prüfen) |
| 4.2 | `gb`/`_gb`: `device_window.py:31`, `os_dialogs.py:534`, `restore_dialog.py:19`. Ausserhalb des Umfangs: `standalone.py:41`, `usbtools.py:591`, `shrink.py:42`, `nas.py:159`/`432` `format_gb`/`format_size`, `software.py:1470`, `inventory_export.py:63` | Mindestens sechs Kopien von „n / 1000**3 → GB“, dazu `nas.format_size`. `device_window.gb` rechnet mit `(n or 0)`, die anderen nicht, `usbtools.gb` kennt TB. | Eine Funktion in `nas.py` oder neuem `fmt.py`. Unterschied `None`/TB bewusst entscheiden. | klein | gering |
| 4.3 | `_hint`: `automation_tab.py:25`, `vm_dialogs.py:18`, `inventory_dialog.py:21`, `device_window.py:798` (Methode), dazu `_hint_wrapped` (`automation_tab.py:31`) und `settings_dialogs._info:43` | Vier fast gleiche Funktionen, die ein graues Label mit Klasse `status-idle` bauen. Unterschied nur in `max_width_chars` (0 / 70 / 80 / 95). `_info` ist dasselbe mit Markup. | `uikit.hint(text, width=0, markup=False)`. | klein | keins |
| 4.4 | `_esc`: `hw_tab.py:21`, `bios_tab.py:23` | Gleiche Hülle um `GLib.markup_escape_text(text or "")`. In `ui.py` und `inventory_dialog.py:123` steht dieselbe Zeile als Direktaufruf. | `uikit.esc`. | klein | keins |
| 4.5 | Log mit Zeitstempel: `os_dialogs.py:85` und `:392`, `restore_dialog.py:193`, `image_dialog.py:119`, `pxe_dialog.py:167`, `usb_dialogs.py:112`, `stick_dialog.py:390` | Sieben Varianten von „Zeile ans `TextView` anhängen und scrollen“. Vier mit `time.strftime("%H:%M:%S ")`, drei ohne. `append_log` und `_log` heissen verschieden. Zwei geben `False` zurück (für `idle_add`), `stick_dialog.py:390` nicht. | `uikit.append_log(textview, text, stamp=True)` plus dünne Methoden. Rückgabewert `False` vereinheitlichen. | klein | gering |
| 4.6 | Hintergrundarbeit: `backup_dialogs.py:23` `_bg` ist ein 8-Zeilen-Klon von `uikit.run_async` (Z. 98-106). Die Muster „Thread, `try/except Exception as e: result = e`, `idle_add`“ stehen zusätzlich handgeschrieben in `os_dialogs.py:223, 763`, `image_dialog.py:131`, `restore_dialog.py:236, 335, 356`, `copy_dialog.py:71`, `pxe_dialog.py:233`, `stick_dialog.py:432`, `os_dialogs.py:121` | Rund zehn Kopien derselben Mechanik. | `run_async` überall verwenden, `_bg` entfernen. Wo `done` mehrere Argumente bekommt (`restore_dialog.py:236` mit `images, info, problems`), die Mehrfachwerte in ein Tupel packen. | mittel | gering |
| 4.7 | Datum/Uhrzeit: `"%d.%m.%Y %H:%M"` steht 14-mal (`ui.py:1442, 1679, 1769, 1903, 1973, 4238, 4249, 4284`, `device_window.py:331, 1042`, `backup_dialogs.py:474, 650, 667`, `vm_dialogs.py:365`), `"%d.%m.%Y"` zweimal (`automation_tab.py:299`, `device_window.py:984`). Ausserhalb des Umfangs gibt es `short_time` in `biosinfo.py:21`, `devices.py:661` und `hwreport.py:21`, dazu `imagecheck.short_date` | Das genannte „mehrere short_time-Funktionen“ ist bestätigt: drei Stück in drei Modulen. | `fmt.datum(dt)` / `fmt.datum_zeit(dt)`, die drei `short_time` auf eine Funktion zurückführen (Inhalt der drei vorher vergleichen). | klein–mittel | gering (Formatwerte vorher vergleichen) |
| 4.8 | Tabellenbau: `device_window.table` (Z. 35) neben `uikit.make_tree` (Z. 109) | Zwei Wege, eine `TreeView` mit Spalten und Ellipsis zu bauen. | `table` auf `make_tree` zurückführen, wenn die Signaturen vereinbar sind. | mittel | gering |
| 4.9 | USB-Dialoge: `usb_dialogs._UsbDialog` (UsbJobMixin + Dialog) und `stick_dialog.StickDialog(UsbJobMixin, Gtk.Dialog)`, `os_dialogs.BootStickDialog(UsbJobMixin, Gtk.Dialog)` | `_log`, `_progress`, `_done`, `_set_busy`, `refresh_disks` und `_on_response` kehren in allen drei wieder, mit leicht anderem Inhalt. | Die Gemeinsamkeiten in `UsbJobMixin` oder eine Basisklasse heben. Das ist aufwendiger als die obigen Punkte. | gross | mittel |
| 4.10 | `lambda _c: self._changed()` und Varianten | In `automation_tab.py:150-263` mehr als 12 Mal verbunden (`toggled`/`changed` → `_changed()`). | Einmal `_wire(widget, signal)` oder Schleife über Widgetlisten. | klein | keins |
| 4.11 | `ui.py:1126` | `"demo" in (…) or "olddemo" in (…)`, ähnlich wie der Bereichsbezeichner an anderen Stellen. | Siehe 7.2. | klein | keins |

## 5. Namen

| # | Fundstelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 5.1 | `automation_tab.py:833` `SettingsDialog`, `:488` `SendFoldersDialog`, `:570` `WindowsTweakDialog`, `:712` `TweakChooser` | Die Datei heisst nach dem Reiter „Automatisierung“, enthält aber das Einstellungsfenster („Extras → Einstellungen“) und zwei Aufgaben-Dialoge. Daneben gibt es `settings_dialogs.py` mit Export/Import. Wer „Einstellungen“ sucht, findet zwei Dateien. | `SettingsDialog` nach `settings_dialogs.py`. `SendFoldersDialog`, `WindowsTweakDialog`, `TweakChooser` nach `tweak_dialogs.py` oder `send_dialogs.py`. | mittel (Importe in `ui.py:23` und Tests) | gering |
| 5.2 | `on_response` (`restore_dialog.py:433`, `image_dialog.py:173`, `stick_dialog.py:455`) gegen `_on_response` (`usb_dialogs.py:166`, `backup_dialogs.py:439, 625`, `os_dialogs.py:457, 963`) | Zwei Schreibweisen für denselben Zweck. | Einheitlich `_on_response`. Aufrufer in Tests vorher prüfen. | klein | gering |
| 5.3 | `append_log` / `_log`, `_on_delete` / `_on_close`, `refresh` / `reload` / `load` / `fill`, `_sel_image` / `_selected_image_row` / `_selected_files` / `_selected_device` / `selected` | Verschiedene Namen für gleiche Rollen, auch innerhalb einer Datei. Beispiele: `device_window.py:335 _sel_backup` und `:1065 _sel_image` gegen `ui.py:748 _selected_image_row`. | Konvention festlegen (`_selected_*`, `_on_*`, `append_log`) und beim Aufräumen anwenden. | klein | gering |
| 5.4 | `ui.py:1103, 3657, 1266` | Parameter heisst einmal `time`, einmal `time_`. `time` verschattet das Modul `time`, das `ui.py` importiert (Z. 10). Es wird dort nicht gebraucht, aber das ist eine Falle. | Überall `time_` oder `_time` / `ctx`/`context` vereinheitlichen. | klein | keins |
| 5.5 | `device_window.py:210 _vm_action`, `ui.py: 2662 vm_poll … vm_twin, twin_why, _twin_restore`, `os_dialogs.py: UploadDialog._work/_finished` | Mischung Deutsch/Englisch bei fachlichen Wörtern: „Zwilling“ in der Oberfläche, `twin` im Code (konsistent, aber nicht dokumentiert). `restore`/`Wiederherstellen`, `Master` im Code und Handbuch, `snapshot`. Diese Mischung hat System (Code Englisch, Oberfläche Deutsch). Ich melde sie nur, weil sie in `CLAUDE.md` nicht festgehalten ist. | Eine Zeile in `CLAUDE.md`: „Code Englisch, Texte Deutsch.“ | klein | keins |
| 5.6 | `ui.py:2196 online_agent`, `:2200 device_status`, `:3710 _device_for_agent`, `:3724 _agent_key`, `:3819 _set_online` | `_agent_key` liefert eine ID/einen Alias, der Name klingt nach Schlüssel. | `_agent_id_for` o. ä. (Name erst nach Lesen der Funktion festlegen). | klein | keins |
| 5.7 | `stick_dialog.py:371` `disks_get` | Der Name sagt „get“ von `disks`, liefert aber `stick.UsbDisk` aus einem Pfad. | `disk_for(path)`. | klein | keins |

## 6. Fehlerbehandlung

| # | Fundstelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 6.1 | `os_dialogs.py:984`, `image_dialog.py:183`, `restore_dialog.py:459`, `backup_dialogs.py:447, 637` | Fünf Mal `except Exception as e: "Nicht gestartet: {e}"` um das Starten eines Auftrags. Der Grund fehlt im Kommentar. Gefangen wird auch ein Programmierfehler, dessen Text dem Benutzer als „Nicht gestartet“ erscheint, ohne Spur im Log. | Einen Satz Begründung als Kommentar, oder auf die erwarteten Fehler (`agentclient.AgentError`, `OSError`, `ValueError`) eingrenzen. | klein | gering |
| 6.2 | Rund zehn `except Exception` im Hintergrundthread (Liste unter 4.6) | Sinnvoll, weil sonst der Thread still stirbt. Nur `run_async` und `backup_dialogs._bg` tragen den Kommentar dazu. | Über 4.6 auf `run_async` bündeln, dann steht der Grund an einer Stelle. | klein | keins |
| 6.3 | `ui.py:2946` | `except Exception as e: … raise`. Sinnvoll, aber ohne Kommentar. | Einzeiler zum Grund. | klein | keins |
| 6.4 | `settings_dialogs.py:136-137` `except (OSError, ValueError): pass` | Fehler stumm verschluckt, ohne Hinweis, was dabei übersprungen wird. | Kommentar mit Grund, oder `status`-Text. | klein | keins |
| 6.5 | `uikit.py:256-257` | Dasselbe, aber mit Kommentar („Komfort, kein Fehler fürs Tool“). In Ordnung, nur als Referenz für 6.4. | – | – | – |
| 6.6 | `restore_dialog.py:215-216` `except agentclient.AgentError: continue` | Stumm übersprungen, ohne Kommentar. | Kommentar. | klein | keins |

## 7. Magische Zahlen und zu grosse Module

| # | Fundstelle | Befund | Vorschlag | Aufwand | Risiko |
|---|---|---|---|---|---|
| 7.1 | `ui.py:225`, `:3307`, `:3708`, `:3829`, `:4513`, `os_dialogs.py:399`, `stick_dialog.py:398`, `device_window.py:186`, `imagecheck_dialog.py:121` | Zeitwerte und Grössen ohne Namen: `timeout_add_seconds(60, self._automation_tick)`, `timeout_add(2000, self._demo_check)`, `timeout_add_seconds(5, self._expire_agents)`, `timeout_add_seconds(3, …check_bootorder…)`, `timeout_add(500, self.ask_reboot_after_send, …)`, `64 * 1024 * 1024`, `1_600_000_000` (ISO-Grösse geschätzt), `timeout_add_seconds(5, self._pxe_tick)`, `timeout_add(200, self._close_when_done)`. Gut gelöst sind dagegen `NAS_POLL`, `VM_POLL`, `AGENT_TIMEOUT`. | Namen im Kopf der Datei, wie bei den bestehenden Konstanten. | klein | keins |
| 7.2 | `ui.py` 26 Stellen mit `"osfolder"`, `"olddemo"`, `"unsorted"` und weitere (`"archive"`, `"os"`, `"demo"`, `"folder"`, `"image"`, `"iso"`) | Bereichs- und Zeilenarten als Zeichenketten im ganzen Modul, Tippfehler fielen erst zur Laufzeit auf (`ui.py:1108-1181`, `:1126`). | Modulkonstanten oder ein `Enum` (`AREA_ARCHIVE`, `KIND_IMAGE` …) in `ui_const.py`. | mittel | gering |
| 7.3 | `ui.py:2189…` `vm.state`-Listen `VM_OFF`/`VM_ON` (Z. 63-64) | gut, als Muster. Dagegen sind Spaltenindizes in `device_window.py:1042-1080`, `ui.py:1679, 1769, 1903` listenweise nummeriert (`row[self.C_AREA]` ist gelöst, die `append([...])`-Listen nicht). | Wo Spaltenfolge und `C_*`-Konstanten auseinanderlaufen können, die Liste aus den Konstanten bauen. | mittel | gering |
| 7.4 | `ui.py` 4675 Zeilen, ca. 270 Methoden, eine Klasse `MainWindow` (Z. 127-4605) | siehe Aufteilung unten (Ä-049). | – | gross | mittel |
| 7.5 | `help_window.py` 1942 Zeilen | Davon rund 1850 Zeilen die Liste `CHAPTERS` mit Hilfetexten (Z. 18-1868) und nur ca. 70 Zeilen Code (`HelpWindow`, Z. 1871-1942). | Die Texte in `help_text.py` (reine Daten) oder in Markup-Dateien unter `assets/help/` auslagern. `help_window.py` bleibt dann bei ca. 80 Zeilen. `tests/test_help.py` liest `CHAPTERS`, der Import bleibt über `from .help_window import CHAPTERS` kompatibel. | klein | keins |
| 7.6 | Weitere grosse Dateien: `device_window.py` 1153, `automation_tab.py` 1032 (vier Klassen, 5.1), `os_dialogs.py` 987 (Upload-, Details-, Boot-Stick-, Install-Dialog in einer Datei), `software_ui.py` 907 | Gemischte Zuständigkeiten, aber nicht so ungleich wie `ui.py`. | `os_dialogs.py`: `BootStickDialog` und `UploadDialog` je in eigene Datei. Rest siehe 5.1. | mittel | gering |

## Aufteilung ui.py (Ä-049) – Altvorschlag geprüft und aktualisiert

**Stand:** Die Datei ist von 4457 auf 4675 Zeilen gewachsen. Die Zeilenbereiche im alten Review (`:561-1950` usw.) stimmen nicht mehr. Der Grundgedanke trägt weiter: Mixins zuerst, damit `win.xxx` für Dialoge und Tests stabil bleibt. Neu zu beachten:
- **Tests lesen `ui.py` als Quelltext.** Unter anderem `tests/test_ui_klein.py:97-106` (`SRC`, Prüfung auf `def vm_power(` usw.), `tests/test_erkennung.py` (7 Treffer), `test_neustart.py`, `test_hintergrund.py`, `test_automation_nas.py`, `test_warranty.py`, `test_inuse.py`, `test_vm_grow.py`, `test_software_device.py`, `test_software_sperre.py`. Nach einer Aufteilung finden diese Tests ihren Text nicht mehr. Vor dem ersten Schnitt eine Hilfsfunktion `read_ui_sources()` schreiben, die alle `ui_*.py` zusammenliest, und die Tests darauf umstellen. Das wird ein eigener erster Commit.
- **`MENU_LABELS`** (Z. 69) liest `tests/test_help.py`. Der Name muss über `ui.py` weiter erreichbar bleiben (Re-Export).
- **Neue Zuordnung nach heutigem Stand** (Zeilen grob):
  - `ui_const.py`: `CSS`, `MENU_LABELS`, `DEMO_LABEL`, Konstanten und Icons (Z. 50-124). Dazu die Bereichs-Konstanten aus 7.2.
  - `ui_storage.py` (`StorageMixin`): Image-Baum und Dateien (Z. 584-1810), Backups-Tab (Z. 1812-1985), `_on_images` (Z. 1986-2080). Das ist mit rund 1500 Zeilen weiter der grösste Block.
  - `ui_devices.py` (`DevicesMixin`): Gerätebaum, Kontextmenü, Ordner, Zusammenführen (Z. 2081-2660) und Agent-Erkennung (Z. 3701-3870).
  - `ui_vm.py` (`VmMixin`): `vm_*`, Zwilling, Snapshots (Z. 2662-3290), `restorable_images`/Demo (Z. 3290-3350). Steht am meisten für sich und ist der beste erste Schnitt.
  - `ui_actions.py` (`ActionsMixin`): `start_*`, `_after_job`, `power`, `reboot_*` (Z. 3898-4560), dazu Ordner senden, Windows anpassen, Software installieren (Z. 3533-3660).
  - `ui.py` behält `MainWindow` (Konstruktor, Timer, Menü, Netzwerkstart, Demo, Automatisierung, Einstellungen), `App`, `main`, `local_files`, `key_problem`.
- **Reihenfolge:** Erst die Test-Hilfe, dann `ui_const`, dann `ui_vm`, dann `ui_actions`, zuletzt `ui_storage`/`ui_devices`. Jeder Schritt ein Commit mit grünen Tests.
- **Vorarbeit, die den Schnitt vereinfacht:** 1.3 (Attribute im Konstruktor setzen), 4.1 (`menu_item`), 7.2 (Konstanten für Bereichs-/Zeilenarten), 3.1 (IDs aus Kommentaren), sonst werden die Mixins mit Altlasten gefüllt.
- **Risiko:** gering bis mittel. Python-Namensauflösung über Mixins ist unkritisch, aber geteilter Zustand im Konstruktor und Attributabfragen mit `getattr` (1.3, 1.4) machen den Schnitt anfällig. Grösse: 5-7 Commits.

## Vorschlag Aufräum-Pakete (nach Nutzen/Aufwand)

| Paket | Dateien | Inhalt | Grösse |
|---|---|---|---|
| **A** Kommentare und ID-Verweise | alle 24, vor allem `ui.py`, `automation_tab.py`, `software_ui.py`, `os_dialogs.py`, `restore_dialog.py`, `device_window.py` | 3.1-3.6. Reine Kommentare, Grund in einem Satz, ID raus. | 2 Commits, klein, Risiko keins |
| **B** Gemeinsame Helfer | `uikit.py` (+ neu `fmt.py`), `ui.py`, `os_dialogs.py`, `restore_dialog.py`, `image_dialog.py`, `device_window.py`, `inventory_dialog.py`, `automation_tab.py`, `vm_dialogs.py`, `hw_tab.py`, `bios_tab.py`, `backup_dialogs.py` | 4.1 (`menu_item`), 4.2 (`gb`), 4.3 (`hint`), 4.4 (`esc`), 4.5 (`append_log`), 4.7 (Datum). `short_time`-Varianten in `biosinfo/devices/hwreport` mitzunehmen, falls ein Folgeauftrag Review B die Module prüft. | 3 Commits, klein–mittel, Risiko gering |
| **C** Hintergrundarbeit vereinheitlichen | `backup_dialogs.py`, `os_dialogs.py`, `image_dialog.py`, `restore_dialog.py`, `copy_dialog.py`, `pxe_dialog.py`, `stick_dialog.py` | 4.6 und 6.1-6.3. `_bg` entfernen, `run_async` nutzen. | 2 Commits, mittel, Risiko gering |
| **D** Konstanten und Namen | `ui.py`, `os_dialogs.py`, `stick_dialog.py`, `device_window.py`, `imagecheck_dialog.py` | 7.1, 7.2, 5.2, 5.4, 5.7. Gleichzeitig `tests/` auf umbenannte Methoden prüfen (`on_response`). | 2-3 Commits, klein–mittel, Risiko gering |
| **E** Hilfetexte auslagern | `help_window.py` (+ neu `help_text.py`) | 7.5. Reine Verschiebung von Daten. | 1 Commit, klein, Risiko keins |
| **F** Attribute vorbelegen, Abfragen streichen | `device_window.py`, `stick_dialog.py`, `automation_tab.py`, `usb_dialogs.py`, `pxe_dialog.py`, `restore_dialog.py`, `ui.py` | 1.1-1.4. Danach lassen sich die Mixins leichter schneiden. | 2 Commits, mittel, Risiko gering |
| **G** Dateien nach Zuständigkeit ordnen | `automation_tab.py`, `settings_dialogs.py`, `os_dialogs.py` (+ neue Dateien) | 5.1, 7.6. Importe in `ui.py` und Tests nachziehen. | 2-3 Commits, mittel, Risiko gering |
| **H** Lange Konstruktoren gliedern | `os_dialogs.py`, `restore_dialog.py`, `automation_tab.py`, `software_ui.py`, `device_window.py`, `ui.py` (`_build_*`, `_on_device_button`) | Abschnitt 2. Pro Datei ein Commit. | je Datei 1 Commit, mittel, Risiko gering |
| **I** `ui.py` aufteilen (Ä-049) | `ui.py`, neu `ui_const.py`, `ui_vm.py`, `ui_actions.py`, `ui_storage.py`, `ui_devices.py`, `tests/` | Abschnitt Aufteilung. Voraussetzungen: A, B, D, F. | 5-7 Commits, gross, Risiko mittel |
| **J** USB-Dialoge zusammenführen | `usb_dialogs.py`, `stick_dialog.py`, `os_dialogs.py` | 4.9. Nur nach den Paketen B und C. | 2-3 Commits, gross, Risiko mittel |

Reihenfolge: A, E, B, C, D, F, G, H, I, J. Davon A und E sind am billigsten und ohne Risiko. B und C liefern das meiste weniger Code. I und J erst, wenn die Vorarbeiten stehen.

**Geänderte Dateien:** keine. **Commits:** keine.

**Offene Fragen:**
- (1) Darf ein Lauf von pyflakes oder vulture vor Paket A/F freigegeben werden? Ohne Werkzeuglauf bleibt „toter Code“ eine Stichprobe.
- (2) Soll die Konvention „Code Englisch, Texte Deutsch“ in `CLAUDE.md` stehen (5.5)?
- (3) Sollen die ID-Verweise (3.1) komplett raus oder nur die mit „(R-ui n)“?