# I-049 – Gerätefenster: Übersicht als PDF exportieren

Status: umgesetzt (Commit 7cedf29) – freigegeben 11.12.2026 (Dominik: „Übersicht als PDF exportieren können, bitte einbauen“ – Reiter „Übersicht“ im Gerätefenster)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Eintrag I-049 in `docs/AENDERUNGEN.md` (`grep -n "I-049"`, nie die ganze Datei).
Code über den Graphen (`graphify outline/def/callers/tests`), dann gezielt lesen. Keine Unteragenten. Eigene Kopie,
lokaler Branch `agent/I-049`; nicht pullen, nicht pushen.

Einstieg: `okula_recovery/device_window.py` – `_build_overview` (~269), `_fill_overview` (~466: baut `rows` für das
`info_grid`), Produktschlüssel-Zeile (~912, maskiert). Vorbild für PDF: `hwreport.write_pdf` (reportlab, A4 hoch,
Kopf, Tabelle, Fusszeile) und `hw_tab.save_pdf` (Dateidialog, ImportError → „PDF braucht python3-reportlab …“).
`inventory_export.pdf_available()` gibt es schon.

## Ziel

Im Gerätefenster lässt sich der Reiter „Übersicht“ als PDF-Datenblatt speichern – mit genau den Angaben, die dort
angezeigt werden (z. B. zum Ablegen beim Gerät oder für den Hersteller-Support).

## Anforderungen

1. **Eine Quelle für die Zeilen:** Die Zeilen der Übersicht in eine reine Funktion ohne GTK auslagern (z. B.
   `overview_rows(dev, …) -> list[tuple[Bezeichnung, Text]]`, eigenes kleines Modul oder in `inventory.py`), die
   `_fill_overview` und der PDF-Export beide nutzen. Anzeige im Fenster bleibt unverändert (Tooltips, Links,
   Knöpfe wie bisher; nur die Daten kommen aus der Funktion).
2. **Knopf** „Als PDF …“ im Reiter Übersicht (unten rechts oder bei den bestehenden Aktionen, unauffällig).
   Ausgegraut mit Tooltip, wenn reportlab fehlt (`pdf_available()`).
3. **Dateidialog** wie `hw_tab.save_pdf`; Vorschlag `Übersicht_<Gerätename>_<JJJJ-MM-TT>.pdf`, Überschreiben mit Rückfrage;
   Statuszeile „Übersicht gespeichert: <Pfad>“; Fehler als Meldung.
4. **PDF** (A4 hoch, Stil wie `hwreport`): Kopf „Geräteübersicht – <Gerätename>“, Datum/Zeit des Exports, Ordner im
   Tool; Tabelle Bezeichnung | Wert mit allen Zeilen der Übersicht (mehrzeilige Werte umbrechen, lange Werte
   umbrechen statt abschneiden); darunter Disks (Name, Modell, Grösse, Seriennummer, 🔒 geschützt als Text
   „geschützt“) und Speicher-Controller/Grafikkarten, soweit in der Übersicht vorhanden; Fusszeile „Okula Recovery
   Tool · Seite n/m“. **Produktschlüssel nur maskiert** wie in der Anzeige (nie im Klartext).
5. Tests: Zeilen-Funktion (normales Gerät, altes Inventar ohne Felder, VM-Zwilling falls vorhanden),
   PDF wird geschrieben und enthält Gerätename, eine Seriennummer, keinen Klartext-Schlüssel
   (Test überspringen, wenn reportlab fehlt).
6. Hilfe (F1, Kapitel Gerätefenster) ein Satz; `docs/TESTS.md` ein Prüfschritt unter „Offen“ (nur eigener Eintrag).

## Grenzen

- Kein neuer Agent-Stick. `docs/AENDERUNGEN.md` **nicht** ändern. Nichts an Disk-Schutz (I-047) ändern.
- Keine Fernsteuerung (`ctl`) und kein Sammel-Export für viele Geräte in diesem Auftrag.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 2 Commits

## Abschluss

1. Commits `I-049: …`, **nur lokal** auf `agent/I-049`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am Server, 3–5 Zeilen Protokolltext.
