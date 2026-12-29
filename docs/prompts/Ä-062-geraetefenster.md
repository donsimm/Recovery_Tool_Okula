# Ä-062 – Aufgeräumte Oberfläche, Etappe 2: Gerätefenster

Status: abgenommen (Commits 27e6183, 109b683, 4a40f19; Okuli 29.12.) · erstellt 29.12.2026 von der Projektleitung · Freigabe: Dominik 29.12. („starte Ä-062“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen:
- `CLAUDE.md`
- `docs/UI-UEBERARBEITUNG.md`, Abschnitte „Befund“, „Gerätefenster (Ä-062)“ und „Leitplanken“
- den Eintrag Ä-062 in `docs/AENDERUNGEN.md`: nur gezielt mit `grep -n "Ä-062"`, dann Read mit offset/limit, nie die
  ganze Datei.
- `okula_recovery/menus.py` (ganz, kurz). Dort stehen seit Ä-061 die Geräteaktionen und ihre Freigaberegeln.

Das Zielbild zeigt `docs/ui-entwurf/entwurf-geraete-und-geraetefenster.png`, untere Hälfte. Es ist eine Orientierung,
keine Pixelvorgabe.

Den Code erschliesst du über den Graphen (`graphify outline okula_recovery/device_window.py`, `def`, `callers`,
`tests`) und liest erst dann gezielt. Keine Unteragenten. Arbeite in der eigenen Kopie auf dem lokalen Branch
`agent/AE-062`, ohne zu pullen oder zu pushen.

## Ziel

Das Gerätefenster soll so aufgeräumt werden wie in Ä-061 das Hauptfenster. Oben gibt es einen klaren Kopf mit dem
Zustand und „Aktionen ▾“ statt zweier Knopfzeilen. Statt 11 bis 12 Reitern gibt es 6. **Es geht keine Funktion verloren,
nur die Anordnung ändert sich.**

## Entscheide

- Konzept angenommen (Dominik, 29.12.). Das hier ist Etappe 2. Der Feinschliff (Hinweiszeilen, Legende, Werkzeugknöpfe)
  folgt in Ä-063.
- Ob der Hauptreiter „Backups“ im Hauptfenster wegfallen kann, entscheidet die Projektleitung **nach** dieser Etappe.
  Hier nichts am Hauptfenster ändern, ausser was für die gemeinsame Nutzung von „Aktionen ▾“ nötig ist.
- Zusammengelegte Reiter enthalten die bisherigen Inhalte als Unterbereiche (`Gtk.StackSwitcher` + `Gtk.Stack` oben
  im Reiter). Die bestehenden Widgets (`BiosTab`, `HwTab`, `SnapshotTab`, `AutomationTab`, Tabellen) werden nur
  umgehängt, nicht neu gebaut.

## Anforderungen

1. **Kopf** (heute `DeviceWindow.__init__`, ca. Zeile 76–96 und `refresh`, ca. 367):
   - Zeile 1: LED, Name in grosser Schrift (als Label, nicht mehr als Eingabefeld), **Statusplakette** „● verbunden“
     (grün), „● nicht verbunden“ (rot), bei VMs „● VM läuft“ / „● VM aus“ (grün/grau). Daneben grau „zuletzt verbunden
     …“ bzw. die IP, wie heute in `self.state`.
   - Zeile 2: Kurzdaten in grauer Schrift: OS · Modell · CPU · RAM · Disks (aus dem Inventar, fehlende Teile weglassen;
     heute `self.summary`).
   - Rechts: **„Umbenennen …“** (fragt den Namen mit `uikit.ask_text` ab und speichert wie heute `_save_name`) und
     **„Aktionen ▾“** (`Gtk.MenuButton`).
   - Bei VMs zusätzlich das Kennzeichen „Gastagent“ (`self.guest_label`) im Kopf, wie heute in der VM-Leiste.
2. **„Aktionen ▾“ im Gerätefenster** zeigt **dasselbe Menü wie im Hauptfenster**: Gruppen aus `menus.DEVICE_GROUPS`,
   Freigabe und Tooltip-Grund aus `MainWindow.device_reasons`, Ausführen über `MainWindow.device_action`. Den Aufbau
   aus `MainWindow._fill_device_menu` wiederverwenden (öffentlich machen oder in eine gemeinsame Funktion ziehen), nicht
   kopieren. Darunter, abgetrennt:
   - die Untermenü-Vorlagen „Ordner senden mit Vorlage“ wie im Rechtsklick des Hauptfensters (wiederverwenden),
   - bei VMs eine Gruppe **„Virtuelle Maschine“** mit allen Einträgen aus `MainWindow.vm_actions` (Einschalten,
     Bildschirm, Ausschalten, Löschen …; Freigabe und Tooltip wie dort, ohne die schon oben stehenden Strom-Einträge),
   - bei physischen Geräten (nicht Demo-Gerät) **„VM mit dieser Hardware erstellen …“** mit der heutigen Freigabe und
     dem Tooltip von `self.btn_twin`.

   Das Menü wird beim Öffnen bzw. bei jedem `refresh` neu gefüllt, damit die Freigaben stimmen.
3. **Die beiden Knopfzeilen entfallen:** die 8 Aktionsknöpfe (`self.buttons`), die Strom-Knöpfe (`self.power_buttons`)
   und die VM-Leiste mit ihren Knöpfen (`self.vm_buttons`). Ihr Code und die zugehörige Aktualisierung entfallen, sofern
   nichts anderes sie braucht (mit `vulture` prüfen). Die Tooltips von „Windows anpassen …“ und „Software installieren …“
   gehen in `menus.TIPS` über, falls sie dort noch fehlen.
4. **Hinweisbalken** (`Gtk.InfoBar`, gelb/`WARNING`) unter dem Kopf, nur sichtbar, wenn das Gerät nicht verbunden ist:
   - physisch: „Gerät ist nicht verbunden. Aufträge brauchen den Agent.“ mit den Knöpfen/Links **„Einschalten
     (Wake-on-LAN)“** (`main.wake_device(dev)`) und **„Einschalten und Agent starten“**
     (`main.wake_device(dev, with_agent=True)`); gesperrt mit Grund im Tooltip, wenn keine MAC bekannt ist (gleiche Regel
     wie die Knöpfe im heutigen Reiter Netzwerk),
   - VM aus: „VM ist ausgeschaltet.“ mit „Einschalten“ (gleiche Aktion wie in `vm_actions`),
   - Demo-Gerät: wie heute behandeln, nichts Echtes auslösen.
5. **6 Reiter** in dieser Reihenfolge, Beim Öffnen ist „Übersicht“ gewählt:
   1. **„Übersicht“**: oben die heutige Übersicht (`_build_overview`) samt „Als PDF …“, darunter als Karten
      (`Gtk.Frame` mit Titel): **Disks** (die heutige Disk-Tabelle inkl. Rechtsklick „Geschützt“, Spaltenbreiten bleiben
      gemerkt) und **Notizen** (heutiges TextView, speichert weiter beim Verlassen). Das Ganze scrollbar.
      Wo die Übersicht heute schon Gruppen hat (Gerät, Windows, Zustand), diese als Karten darstellen, wenn das ohne
      grossen Umbau geht; sonst so lassen und in der Rückmeldung nennen.
   2. **„Aufträge & Verlauf“**: Unterbereiche „Aufträge“ und „Verlauf“.
   3. **„Images & Backups“**: Unterbereiche „Images“, „Backups“ und bei VMs „Snapshots“ (das Laden der Snapshots beim
      Anzeigen wie heute beim Reiterwechsel).
   4. **„Hardware & BIOS“**: Unterbereiche „Hardware-Test“ und „BIOS“ (das automatische Lesen `_bios_auto` beim ersten
      Anzeigen des Unterbereichs BIOS wie heute beim Reiterwechsel).
   5. **„Netzwerkstart“**: der heutige Reiter Netzwerk, unverändert im Inhalt (Aktualisierung des PXE-Protokolls beim
      Anzeigen wie heute).
   6. **„Automatisierung“**: unverändert.

   Die Zuordnung Reiter/Unterbereich → Inhalt als kleine Liste ohne GTK (z. B. in `menus.py` oder einem neuen kleinen
   Modul) halten und mit einem Unit-Test absichern: jeder bisherige Inhalt kommt genau einmal vor, Snapshots nur bei VMs.
   Stellen im Code, die heute einen Reiter per Nummer ansteuern (`self.network_page`, `self.bios_page`,
   `self.automation_page`, `set_current_page` …, auch aus `ui.py`, `control.py` und den Dialogen), auf die neue Lage
   umstellen (Reiter + Unterbereich).
6. **Test-Fernsteuerung:** `ctl ui tab|click|menu|select …` funktioniert im Gerätefenster weiter. In `ui tree` heissen
   Reiter und Unterbereiche wie in der Oberfläche. Läuft in `control.py` oder `ctl.py` etwas über die alten Knöpfe oder
   Reiter des Gerätefensters, anpassen und die Tests nachführen. Wenn `ui tab` Unterbereiche eines `Gtk.Stack` nicht
   erreicht, das ergänzen (mit Test).
7. **Texte mit alten Reiternamen** nachführen, z. B. „Reiter „Netzwerk“ im Gerätefenster“, „Reiter „Images““ in
   Meldungen und Tooltips, Modul-Docstrings von `bios_tab.py`/`hw_tab.py`. Mit `grep` in `okula_recovery/` suchen.
   Achtung: „Reiter „Images““ meint oft den Hauptreiter, der seit Ä-061 „Images & OS“ heisst – auch das richtigstellen.
8. **Hilfe (F1)** in `okula_recovery/help_text.py`: Kapitel zum Gerätefenster und alle Stellen, die die entfallenen
   Knöpfe oder alten Reiternamen nennen, auf die neue Lage umstellen („Gerätefenster → Hardware & BIOS → BIOS“ usw.).

## Nicht Teil dieses Auftrags

- das Hauptfenster (Ä-061 ist abgenommen), ausser der gemeinsamen Menüfunktion aus Punkt 2,
- Hinweiszeilen, Legenden, Werkzeugknöpfe, „Auf Gerät zurückspielen …“ (Ä-063),
- den Hauptreiter „Backups“ entfernen,
- `ui.py` aufteilen (Ä-049),
- Änderungen am Agent (kein neuer Agent-Stick).

## Hinweise zum Code

- `okula_recovery/device_window.py` (`DeviceWindow`, ca. 1170 Zeilen). Aufbau im Konstruktor ab Zeile 68, Reiter ab
  Zeile 156, `refresh` ab 367 (dort Kopf, Zwilling-Knopf, `update_power_buttons`).
- Im Hauptfenster: `device_reasons`, `device_action`, `_fill_device_menu` (ca. 2409–2450), Rechtsklick
  `_on_device_button` (ca. 2462, dort „Ordner senden mit Vorlage“ und die VM-Einträge), `vm_actions` (ca. 2786),
  `wake_device` (ca. 430).
- GTK 3. `Gtk.InfoBar` mit `set_message_type(Gtk.MessageType.WARNING)`, `Gtk.StackSwitcher`/`Gtk.Stack` für die
  Unterbereiche, `Gtk.MenuButton` mit `set_popup(Gtk.Menu)`.
- GTK kannst du nicht importieren und die Oberfläche nicht starten. Logik (Reiterzuordnung, Kopfzeilentexte,
  Plakettentext und -farbe, Kurzdaten, Hinweisbalken-Text und -Freigabe) deshalb in Funktionen ohne GTK halten und
  dafür Unit-Tests schreiben. Okuli prüft die Oberfläche bei der Abnahme mit `DISPLAY=:0`.
- Agent betroffen (neuer Agent-Stick nötig)? **nein**

## Oberfläche und Texte

- Reiter: „Übersicht“, „Aufträge & Verlauf“, „Images & Backups“, „Hardware & BIOS“, „Netzwerkstart“,
  „Automatisierung“. Unterbereiche: „Aufträge“, „Verlauf“, „Images“, „Backups“, „Snapshots“, „Hardware-Test“, „BIOS“.
  Knöpfe: „Umbenennen …“, „Aktionen ▾“. Plakette: „● verbunden“, „● nicht verbunden“, „● VM läuft“, „● VM aus“.
- Schreibstil laut `CLAUDE.md`: Handbuch-Stil ohne Anrede, Begriffe wie in der Oberfläche.

## Abnahmekriterien

- [ ] Kopf mit Name, Plakette, Kurzdaten, „Umbenennen …“ und „Aktionen ▾“; keine Knopfzeilen mehr
- [ ] „Aktionen ▾“ im Gerätefenster = gleiche Einträge und Freigaben wie im Hauptfenster (gemeinsamer Code), dazu
      Vorlagen, VM-Gruppe bzw. „VM mit dieser Hardware erstellen …“
- [ ] Hinweisbalken nur bei nicht verbundenem Gerät bzw. ausgeschalteter VM, mit funktionierendem Einschalten
- [ ] 6 Reiter mit Unterbereichen; Snapshots nur bei VMs; Laden beim Anzeigen wie bisher
- [ ] Keine Aktion verloren: in der Abschlussmeldung eine Tabelle alt → neu für alle Knöpfe und Reiter des
      Gerätefensters liefern
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; neue Tests für Reiterzuordnung, Kopf/Plakette und
      Hinweisbalken
- [ ] `pyflakes3 okula_recovery tests` ohne neue Meldungen, `vulture okula_recovery tests` ohne neuen toten Code
- [ ] Hilfe (F1) angepasst, `tests/test_help.py` grün, keine alten Reiternamen des Gerätefensters mehr in Texten
- [ ] `docs/AENDERUNGEN.md` **nicht** ändern: Protokolltext (3–6 Zeilen) in der Abschlussmeldung liefern
- [ ] `docs/TESTS.md`: Prüfschritte für das reale System unter „Offen“ (Abschnitt „Ä-062“, nach dem Abschnitt Ä-061)
- [ ] Demo-Gerät: Gerätefenster lässt sich damit vorführen, Freigaben stimmen

## Abschluss

1. Zwei bis drei Commits, sinnvoll getrennt (z. B. 1. Kopf, Aktionen ▾ und Hinweisbalken, 2. Reiter und Unterbereiche,
   3. Hilfe, Texte und Doku), Titel `Ä-062: …`, **nur lokal** auf `agent/AE-062`, **nicht pushen**. Nur eigene
   Dateien committen (`git add <Pfade>`, nie `git add -A`/`.`). Jeder Commit soll für sich die Tests bestehen; geht das
   nicht, in der Rückmeldung sagen, welcher nicht.
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen; ein eigener kleiner Commit danach ist ok.
3. Abschlussmeldung:
   - was geändert wurde und die Commits,
   - Tabelle alt → neu für alle Knöpfe und Reiter,
   - Testergebnis,
   - neuer Agent-Stick nötig: nein,
   - Prüfschritte für Dominik,
   - Protokolltext für `AENDERUNGEN.md`,
   - was offen oder unsicher ist (v. a. alles an der Oberfläche, das nicht getestet werden konnte).
