# Ä-062c – Gerätefenster: Übersicht als Karten (Nachbesserung zu Ä-062)

Status: abgenommen (Commit 1b50ba1; Okuli 29.12.) · erstellt 29.12.2026 von der Projektleitung · Freigabe: Dominik 29.12. („starte Ä-062c“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen:
- `CLAUDE.md`
- `docs/UI-UEBERARBEITUNG.md`, Abschnitt „Gerätefenster (Ä-062)“
- **das Entwurfsbild `docs/ui-entwurf/entwurf-geraete-und-geraetefenster.png`, untere Hälfte (Teil 2).** Diesmal ist
  das Bild die Vorgabe für die Anordnung des Reiters Übersicht.

Den Code erschliesst du über den Graphen (`graphify outline okula_recovery/device_window.py`, `def`, `callers`,
`tests`) und liest erst dann gezielt. Keine Unteragenten. Arbeite in der eigenen Kopie auf dem lokalen Branch
`agent/AE-062c`, ohne zu pullen oder zu pushen.

## Warum

Ä-062 ist eingebaut. Der Reiter „Übersicht“ ist aber noch die alte lange Liste (`overview_rows` in `overview.py`,
angezeigt in `self.info_grid`), und darunter hängen die Karten Disks und Notizen, sichtbar erst nach dem Scrollen.
Dominik: „das sieht nicht nach deinem Vorschlag aus“. Der Reiter Übersicht ist das Erste, was man beim Öffnen sieht.
Er soll aussehen wie im Entwurf: Karten in zwei Spalten, alles Wichtige auf einen Blick.

## Anforderungen

1. **Anordnung wie im Entwurf**, zwei gleich breite Spalten:
   - Zeile 1 links: Karte **Gerät**. Zeile 1 rechts untereinander: Karten **Windows** und **Zustand**, darunter
     **Netzwerk & Kennung**.
   - Zeile 2 links: Karte **Disks**, rechts: Karte **Notizen**.
   - Unten rechts: **„Als PDF …“** (wie heute, mit Tooltip bzw. Sperre ohne reportlab).

   Karten: heller Hintergrund, dünner Rand, abgerundete Ecken, fetter Titel oben links (Bezeichnungen grau, Werte
   normal, wie im Bild). Dafür eine CSS-Klasse (z. B. `card`) beim bestehenden CSS des Tools ergänzen (suche, wo
   `Gtk.CssProvider` geladen wird, z. B. `uikit`/`ui.py`), nicht pro Karte eigenes CSS.
2. **Zuordnung der Zeilen zu den Karten** (alle heutigen Zeilen bleiben, keine geht verloren):
   - **Gerät:** Virtuelle Maschine und Zwilling von (nur VMs), Hersteller, Modell, Seriennummer, Gehäuse, Mainboard,
     BIOS, Prozessor, Arbeitsspeicher, Grafikkarten, Speicher-Controller, Akkus, Starttasten, **Garantie bis** (mit
     den heutigen Knöpfen „Beim Hersteller abfragen“ / „Von Hand …“).
   - **Windows:** Betriebssystem, Computername, **Windows-Schlüssel** (mit „Anzeigen“, „Kopieren“, „Ändern …“ wie
     heute), BitLocker-Zeilen (falls vorhanden), Windows 11, TPM / Start.
   - **Zustand:** **Letzter Test** (neuester gespeicherter Hardwaretest mit Gesamturteil und Datum in Statusfarbe, wie im
     PDF seit Ä-060; ohne Test: „kein Test gespeichert“) und **Disk** (SMART-Zusammenfassung aller Disks, schlechtester
     Wert zuerst, mit Temperatur, z. B. „✓ SMART OK · 24 °C“ grün, Warnung/Fehler gelb/rot). Werte aus vorhandenen
     Funktionen holen (hwtest-Ergebnisse, Inventar der Disks), nichts neu messen.
   - **Netzwerk & Kennung:** Netzwerk (Netzwerkkarten), Letzte IP, Zuletzt verbunden, Erstmals erfasst, Inventar vom,
     System-UUID, Geräte-ID.

   Die Zuordnung (Bezeichnung → Karte) als Funktion ohne GTK in `overview.py` (z. B. `overview_cards(dev, …)` →
   `[(Karte, [(Bezeichnung, Text)])]`, aufbauend auf `overview_rows`) mit Unit-Test: jede Zeile aus `overview_rows`
   landet in genau einer Karte; unbekannte neue Bezeichnungen fallen in „Gerät“, damit nichts verschwindet. Das PDF
   (`save_overview_pdf`) bleibt unverändert.
3. **Karte Disks** in halber Breite: Spalten 🔒, Disk, Modell, Grösse, SMART, Stunden. Seriennummer, Partitionen und
   Temperatur stehen im Tooltip der Zeile (bestehende Tooltip-Spalte ergänzen). Rechtsklick „Geschützt“ und gemerkte
   Spaltenbreiten bleiben.
4. **Karte Notizen:** das heutige Textfeld mit Rahmen, speichert weiter beim Verlassen.
5. **Fenstergrösse:** `fit_overview` so anpassen, dass bei einem Gerät mit typischem Inventar (z. B. 2 Grafikkarten,
   2 Controller, 4 Netzwerkkarten, 2 Disks) auf einem Bildschirm mit 1080 Pixel Höhe die ganze Übersicht **ohne
   Scrollen** sichtbar ist; bei mehr Inhalt scrollt der Reiter als Ganzes. Lange Werte (Netzwerk, Betriebssystem mit
   mehreren Systemen) umbrechen in der Spalte statt die Karte zu verbreitern.
6. Aktualisierung (`refresh`, Inventar neu, Schlüssel geändert, Garantie, BitLocker) muss alle Karten nachführen wie
   heute das `info_grid`. Die Fernsteuerung (`ui tree`) zeigt die Felder weiter mit Bezeichnung.
7. **Hilfe (F1):** Kapitel Gerätefenster, Abschnitt Übersicht, auf die Karten umstellen.

## Nicht Teil dieses Auftrags

- übrige Reiter, Kopf, Hinweisbalken, „Aktionen ▾“ (bleiben wie in Ä-062),
- das PDF,
- Ä-063 (Feinschliff), kein neuer Agent-Stick.

## Hinweise zum Code

- `device_window.py`: `_build_overview` (ca. Zeile 302, `self.info_grid`), `_build_disks`, `_build_notes`,
  `_build_tabs` (Reiter Übersicht ca. Zeile 190–200), `fit_overview` (ca. 339), dazu die Stelle, die `info_grid` füllt
  (über `graphify callers` suchen) samt Schlüssel-, Garantie- und BitLocker-Zeilen.
- `overview.py`: `overview_rows`, `key_text`, PDF-Teil mit den Hardwaretests (Ä-060) als Quelle für „Letzter Test“.
- GTK kannst du nicht starten. Zuordnung und Texte der Karte Zustand (Urteil, Farbe, SMART-Zusammenfassung) deshalb ohne
  GTK und mit Unit-Tests. Okuli prüft die Oberfläche bei der Abnahme mit `DISPLAY=:0` neben dem Entwurfsbild.

## Abnahmekriterien

- [ ] Übersicht wie im Entwurfsbild: zwei Spalten, Karten Gerät · Windows · Zustand · Netzwerk & Kennung · Disks ·
      Notizen, „Als PDF …“ unten rechts
- [ ] keine Zeile verloren (Test), Schlüssel-, Garantie- und BitLocker-Knöpfe funktionieren in ihren Karten
- [ ] Karte Zustand mit letztem Test und SMART-Zusammenfassung in Statusfarbe
- [ ] typisches Gerät bei 1080 Pixel ohne Scrollen
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; `pyflakes3 okula_recovery tests` und
      `vulture okula_recovery tests` ohne neue Meldungen
- [ ] Hilfe angepasst, `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md` **nicht** ändern; `docs/TESTS.md`: im Abschnitt „Ä-062“ einen Prüfpunkt für die Karten
      ergänzen

## Abschluss

1. Ein bis zwei Commits, Titel `Ä-062c: …`, **nur lokal** auf `agent/AE-062c`, **nicht pushen**. Nur eigene Dateien
   committen (`git add <Pfade>`).
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen.
3. Abschlussmeldung: was geändert wurde, Commits, Testergebnis, Prüfschritte, Protokolltext (2–4 Zeilen) für
   `AENDERUNGEN.md`, was offen oder unsicher ist.
