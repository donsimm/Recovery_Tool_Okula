# Ä-060 – Übersicht-PDF: Notizen und Hardwaretests ergänzen

Status: freigegeben 11.12.2026 (Dominik: „kannst du auch noch die Notizen hinzufügen und wenn vorhanden auch die Hardwaretests“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Einträge Ä-060 und (im Protokoll) I-049 in `docs/AENDERUNGEN.md` (nur `grep -n`).
Code über den Graphen, dann gezielt lesen. Keine Unteragenten. Eigene Kopie, lokaler Branch `agent/AE-060`;
nicht pullen, nicht pushen.

Einstieg: `okula_recovery/overview.py` (`write_pdf`, `sheet_rows`, `disk_rows`, `pdf_text`), `okula_recovery/hwreport.py`
(`LEVEL`, `counts`, `overall`, `headline`, `verdict`, Statuswerte OK/WARN/FAIL/SKIP; Bericht-Felder `level`, `started`,
`finished`, `results[]` mit `title`, `status`, `summary`, `details`), `devices.Device.notes` (Freitext, Reiter
„Notizen“), `devices.Device.hwtests` (neuester zuerst, höchstens 10).

## Ziel

Das PDF „Geräteübersicht“ aus I-049 enthält zusätzlich die Notizen des Geräts und – falls vorhanden – die
Hardwaretests, damit das Datenblatt alles Wichtige zum Gerät auf Papier hat.

## Anforderungen

1. **Abschnitt „Notizen“** nach den Disks: Text aus `dev.notes` mit Zeilenumbrüchen, lange Zeilen umbrechen,
   Seitenumbruch erlaubt. Leer → Abschnitt weglassen.
2. **Abschnitt „Hardwaretests“** nur wenn `dev.hwtests` nicht leer:
   - kurze Tabelle aller gespeicherten Tests (Datum/Zeit, Testart über `hwreport.LEVEL`, Ergebnis als Wort
     „in Ordnung“ / „Hinweise“ / „Fehler“ / „nicht geprüft“ plus Zähler wie in `headline`, ohne ✔⚠✖-Symbole –
     Helvetica kann sie nicht, vgl. `pdf_text`);
   - darunter der **neueste Test im Detail**: Gesamturteil (`verdict`), dann je Bereich Titel | Ergebnis (Wort) |
     Zusammenfassung; `details` als kleine zweite Zeile in derselben Zelle. Fehler/Hinweise farblich wie in
     `hwreport.write_pdf` (gleiche Farben wiederverwenden, keine neuen erfinden).
   - Gemeinsame Bausteine mit `hwreport` nutzen statt kopieren (Statuswort/-farbe ggf. dort als kleine Funktion
     bereitstellen und in beiden PDFs verwenden).
3. Reihenfolge im PDF: Kopf → Übersicht → Disks → Hardwaretests → Notizen. Kopfzeile ergänzt „· mit Notizen“ bzw.
   „· mit Hardwaretests“ nur wenn enthalten (optional, kurz halten).
4. Tests (`tests/test_overview.py` erweitern): Gerät mit Notizen und zwei Hardwaretests → PDF-Text enthält
   Notiztext, beide Testdaten, Bereichstitel des neuesten; Gerät ohne beides → keine Abschnitte; Symbole ersetzt.
5. Hilfe-Satz zu I-049 im Kapitel Gerätefenster ergänzen („mit Notizen und Hardwaretests“); `docs/TESTS.md`
   Prüfschritt I-049 um einen Punkt ergänzen (nur eigener Eintrag).

## Grenzen

- Kein neuer Agent-Stick. `docs/AENDERUNGEN.md` **nicht** ändern. Prüfprotokoll-PDF des Reiters Hardwaretest
  (`hwreport.write_pdf`) darf nur durch das gemeinsame Auslagern geändert werden – Aussehen bleibt gleich.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 2 Commits

## Abschluss

1. Commits `Ä-060: …`, **nur lokal** auf `agent/AE-060`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt, 3–5 Zeilen Protokolltext.
