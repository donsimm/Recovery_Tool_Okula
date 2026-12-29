# Ä-061 – Aufgeräumte Oberfläche, Etappe 1: Hauptfenster

Status: abgenommen (Commits 27f182f, f1fcce4; Okuli 29.12.) · erstellt 29.12.2026 von der Projektleitung · Freigabe: Dominik 29.12.

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen:
- `CLAUDE.md`
- `docs/UI-UEBERARBEITUNG.md`, Abschnitte „Befund“, „Hauptfenster (Ä-061)“ und „Leitplanken“
- den Eintrag Ä-061 in `docs/AENDERUNGEN.md`: nur gezielt mit `grep -n "Ä-061"`, dann Read mit offset/limit, nie die
  ganze Datei.

Das Zielbild zeigt `docs/ui-entwurf/entwurf-geraete-und-geraetefenster.png`, obere Hälfte. Es ist eine Orientierung,
keine Pixelvorgabe.

Den Code erschliesst du über den Graphen (`graphify outline okula_recovery/ui.py`, `def`, `callers`, `tests`) und liest
erst dann gezielt. Keine Unteragenten. Arbeite in der eigenen Kopie auf dem lokalen Branch `agent/AE-061`, ohne zu
pullen oder zu pushen.

## Ziel

Das Hauptfenster soll aufgeräumter werden. Statt zweier schmaler Hälften gibt es Hauptreiter über die ganze Breite.
Bei den Geräten stehen nur noch zwei Knöpfe statt einer ganzen Knopfzeile. Die Auslastungsanzeigen und der NAS-Zustand
rücken in eine Statusleiste unten. Die Menüs sind klar gegliedert. **Es geht keine Funktion verloren, nur die Anordnung
ändert sich.**

## Entscheide aus dem Brainstorming

- Entwurf von Okuli angenommen (Dominik, 29.12.). Umsetzung in drei Etappen, das hier ist Etappe 1. Das Gerätefenster
  folgt in Ä-062, der Feinschliff in Ä-063.
- Der Hauptreiter „Backups“ bleibt in dieser Etappe, damit nichts verloren geht.
- Die Hinweiszeilen unter den Listen und die Legende der Image-Typen bleiben vorerst (Ä-063).

## Anforderungen

1. **Hauptreiter:** Das `Gtk.Paned` mit Gerätehälfte und Speicherhälfte (`MainWindow.__init__`, `_build_device_pane`,
   `_build_storage_pane`) wird zu einem `Gtk.Notebook` über die ganze Breite. Reiter in dieser Reihenfolge:
   - **„Geräte“**: Inhalt der bisherigen Gerätehälfte
   - **„Images & OS“**: bisheriger Reiter Images
   - **„Backups“**
   - **„NAS-Dateien“**: bisheriger Reiter Dateien

   Die Reiterbeschriftung zeigt einen kleinen Zähler in grauer Schrift. Er wird aus den vorhandenen Zählern gebildet,
   z. B. „Geräte 18 · 2 verbunden“ und „Images & OS 29 · 14 ISOs“. Für Backups und NAS-Dateien genügt der Name.
2. **Reiterwechsel per Tastatur:** Strg+1 … Strg+4. Den zuletzt gewählten Reiter in den bestehenden Einstellungen bzw.
   im Zustand speichern und beim Start wieder öffnen.
3. **Reiter Geräte, Kopfzeile:**
   - Links **„Gerät öffnen …“** (hervorgehoben, `suggested-action`) und **„Aktionen ▾“** (`Gtk.MenuButton`).
   - Rechts ein Suchfeld **„Gerät suchen …“**. Es filtert die Geräteliste nach Name, IP und Betriebssystem. Ordner mit
     Treffern bleiben sichtbar und aufgeklappt, Ordner ohne Treffer werden ausgeblendet.
   - Rechts aussen die bestehenden Ordnerknöpfe (Neuer Ordner, Umbenennen, Löschen) mit ihren Tooltips.
4. **„Aktionen ▾“** enthält die Geräteaktionen in vier Gruppen, jeweils mit einer grauen Überschrift oder Trennlinie:
   - *Sichern:* Disk-Image erstellen …, Backup erstellen …
   - *Wiederherstellen:* Image zurückspielen …, Backup zurückspielen …, OS installieren …
   - *Einrichten:* Windows anpassen …, Software installieren …, Ordner senden …
   - *Gerät:* Neustart in Windows, Neustart in den Agent, Herunterfahren, Inventar neu einlesen

   Die Einträge rufen dieselben Funktionen auf wie heute und sind aktiv bzw. inaktiv nach denselben Regeln wie die
   heutigen Knöpfe und Menüeinträge. Inaktive Einträge haben einen Tooltip mit dem Grund. **Dasselbe Menü erscheint
   per Rechtsklick auf ein Gerät.** Gibt es heute schon ein Rechtsklick-Menü (`_on_device_button`), zusammenführen:
   Einträge, die nur dort stehen (z. B. für Ordner oder VMs), bleiben erhalten.
5. **Die Knopfzeile unter der Geräteliste entfällt:** Gerät öffnen, Disk-Image erstellen, Image zurückspielen,
   Neustart in Windows, Neustart in den Agent, Herunterfahren. Der Hinweis „Gerät per Maus in Ordner ziehen“ bleibt
   als eine Zeile.
6. **Statusleiste unten**, in allen Reitern sichtbar, eine Zeile:
   - links der NAS-Zustand mit freiem Platz, Farben wie heute; daneben klein die Knöpfe NAS-Webseite und
     NAS-Verbindung,
   - dann die bisherigen Statusmeldungen (`self.statusbar`),
   - rechts CPU, RAM und LAN **als Text ohne Kurven**, bei hoher Last weiterhin rot,
   - ganz rechts der Schalter „Automatisierung pausieren“, der bisher bei den Geräten sitzt.

   Die Leiste „USB-Vorgänge“ bleibt, wo sie ist. Die Kurven-Widgets und ihr Code entfallen, sofern sie sonst nirgends
   gebraucht werden (mit `vulture` prüfen).
7. **Titelleiste:** Der Knopf „Agent-USB-Stick erstellen …“ entfällt dort. Logo und Titel bleiben.
8. **Menüs neu**, `MENU_LABELS` anpassen; die Tastenkürzel (Unterstriche) sinnvoll und eindeutig je Menü vergeben:
   - **Datei:** NAS-Verbindung …, Einstellungen …, — Inventar exportieren (CSV/PDF) …, — Einstellungen exportieren …,
     Einstellungen importieren …, — Beenden
   - **Gerät:** Gerät öffnen …, — die vier Gruppen wie „Aktionen ▾“, mit Trennlinien
   - **Medien:** ISO hinzufügen …, Boot-Stick aus ISO …, Restore-Stick aus Image …, — Agent-USB-Stick erstellen …,
     USB klonen …, USB formatieren …, — Netzwerkstart (PXE) …, Images aktualisieren
   - **Extras:** Neue virtuelle Maschine …, Software-Bibliothek …, Projektübersicht …, — Demo-Einträge wie heute
   - **Hilfe:** unverändert

   „Herunterfahren“ und die beiden Neustarts stehen neu auch im Menü Gerät.
9. **Test-Fernsteuerung:** `ctl ui tab|click|menu|select …` funktioniert weiter. Die Reiter heissen in `ui tree` wie
   in der Oberfläche. Läuft etwas in `control.py` oder `ctl.py` über alte Pfade (Knöpfe, „Tools/…“), wird es
   angepasst, und die Tests dazu werden nachgeführt.
10. **Hilfe (F1)** in `okula_recovery/help_text.py`: Kapitel zum Hauptfenster und zu allen Stellen, die alte Menünamen
    („Tools → …“, „Menü → …“) oder die entfallenen Knöpfe nennen, auf die neuen Namen umstellen. Mit `grep` alle
    Vorkommen in `okula_recovery/` suchen, auch in Tooltips und Meldungen wie „Menü → NAS-Verbindung …“.

## Nicht Teil dieses Auftrags

- das Gerätefenster (Ä-062), auch wenn dort dieselben Knöpfe stehen,
- Hinweiszeilen, Legende und Symbole (Ä-063), ein neuer Knopf „Auf Gerät zurückspielen …“ (Ä-063),
- `ui.py` aufteilen (Ä-049). Neue Teile dürfen aber gern als eigene kleine Funktion oder eigenes Modul entstehen, wenn
  es die Übersicht verbessert, z. B. `ui_statusbar.py`,
- Änderungen am Agent (kein neuer Agent-Stick).

## Hinweise zum Code

- Aufbau in `MainWindow.__init__` (ca. ab Zeile 190): `HeaderBar`, `Gtk.Paned`, `_build_device_pane` (ca. 2097),
  `_build_storage_pane` (ca. 606; darin CPU/RAM/LAN, NAS-Leiste und `self.nas_tabs`), `_build_menubar` (ca. 253).
- Menüaktionen werden über `MENU_LABELS` und eine Zuordnung in `_build_menubar` verdrahtet. Diese Zuordnung für
  „Aktionen ▾“ und den Rechtsklick wiederverwenden, nicht kopieren. Eine Liste der Geräteaktionen genügt als Quelle für
  Menü Gerät, „Aktionen ▾“ und Rechtsklick.
- Die Freigabe der Aktionen (verbunden, Auftrag läuft, VM …) steckt heute in der Aktualisierung der Knöpfe beim
  Auswählen eines Geräts. Dieselbe Logik muss die Menüeinträge steuern.
- GTK 3 (`Gtk.MenuButton` mit `Gtk.Menu` bzw. `popup`). `Gtk.SearchEntry` für die Suche; filtern über ein
  `Gtk.TreeModelFilter` oder das bestehende Auffüllen der Liste, je nachdem, was weniger eingreift.
- GTK-Module kannst du nicht importieren bzw. die Oberfläche nicht starten. Halte die Logik (Filter, Freigaberegeln,
  Gruppenliste) deshalb in testbaren Funktionen ohne GTK und schreibe dafür Unit-Tests. Okuli prüft die Oberfläche
  bei der Abnahme mit `DISPLAY=:0`.
- Agent betroffen (neuer Agent-Stick nötig)? **nein**

## Oberfläche und Texte

- Reiter: „Geräte“, „Images & OS“, „Backups“, „NAS-Dateien“. Knöpfe: „Gerät öffnen …“, „Aktionen ▾“. Suche:
  „Gerät suchen …“. Menüs: „Datei“, „Gerät“, „Medien“, „Extras“, „Hilfe“.
- Schreibstil laut `CLAUDE.md`: Handbuch-Stil ohne Anrede, Begriffe wie in der Oberfläche.

## Abnahmekriterien

- [ ] Hauptfenster mit vier Hauptreitern über die ganze Breite, Strg+1 … 4, letzter Reiter wird gemerkt
- [ ] Reiter Geräte: nur „Gerät öffnen …“ und „Aktionen ▾“, Suche filtert, Rechtsklick zeigt dasselbe Menü
- [ ] Keine Aktion verloren: jede bisherige Aktion ist über ein Menü, „Aktionen ▾“ oder einen Rechtsklick erreichbar.
      In der Abschlussmeldung eine Tabelle alt → neu liefern.
- [ ] Statusleiste unten mit NAS, Meldungen, CPU/RAM/LAN als Text und dem Schalter „Automatisierung pausieren“
- [ ] Menüs Datei · Gerät · Medien · Extras · Hilfe; Agent-USB-Stick nicht mehr in der Titelleiste
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; neue Tests für Gerätefilter, Aktionsgruppen und
      Freigaberegeln
- [ ] `pyflakes3 okula_recovery tests` ohne neue Meldungen, `vulture` ohne neuen toten Code
- [ ] Hilfe (F1) angepasst, `tests/test_help.py` grün, keine alten Menünamen mehr in Texten
- [ ] `docs/AENDERUNGEN.md` **nicht** ändern: Protokolltext (3–6 Zeilen) in der Abschlussmeldung liefern
- [ ] `docs/TESTS.md`: Prüfschritte für das reale System unter „Offen“ (Abschnitt „Ä-061“)
- [ ] Demo-Gerät: Aktionen ▾ lässt sich mit dem Demo-Gerät vorführen (nichts Neues nötig, nur prüfen, dass die
      Freigabe auch dafür stimmt)

## Abschluss

1. Zwei bis drei Commits, sinnvoll getrennt (z. B. 1. Reiter und Statusleiste, 2. Aktionen, Suche und Menüs, 3. Hilfe
   und Doku), Titel `Ä-061: …`, **nur lokal** auf `agent/AE-061`, **nicht pushen**. Nur eigene Dateien committen
   (`git add <Pfade>`, nie `git add -A`/`.`).
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen; ein eigener kleiner Commit danach ist ok.
3. Abschlussmeldung:
   - was geändert wurde und die Commits,
   - Tabelle alt → neu für alle Aktionen,
   - Testergebnis,
   - neuer Agent-Stick nötig: nein,
   - Prüfschritte für Dominik,
   - Protokolltext für `AENDERUNGEN.md`,
   - was offen oder unsicher ist (v. a. alles an der Oberfläche, das nicht getestet werden konnte).
