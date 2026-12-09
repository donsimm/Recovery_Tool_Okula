# Ä-054 Paket 4 – Konstanten statt magischer Zahlen

Status: freigegeben 09.12.2026 (Dominik: „starte Paket 4 mit sonnet“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`. Dann **nur die Befunde** dieses Pakets, gezielt (Grep nach der Nummer, dann Read mit
offset/limit – nie die ganzen Dateien):
- `docs/review-2026-12-08/A-oberflaeche.md` Abschnitt „7.“: Befunde 7.1–7.2
- `docs/review-2026-12-08/B-agent-windows.md` Abschnitt „7.“: Befunde 7.5–7.7, dazu 5.5 (`MIN_DISK` doppelt)
- `docs/review-2026-12-08/C-logik-tests.md` Abschnitt „7.“: Befunde 7.1–7.6
Code über den Graphen erschliessen (`graphify outline <datei>`, `graphify def NAME`, `graphify callers NAME`),
dann gezielt lesen. Eigene Kopie, lokaler Branch `agent/AE-054-4`; nicht pullen, nicht pushen. Keine Unteragenten.

## Ziel

Magische Zahlen aus diesen Befunden durch benannte Konstanten ersetzen (z. B. `PROGRESS_INTERVAL`, `TIMEOUT_*`,
`GB`/`MIB`, Fortschrittsanteile, Bereichsarten in `ui.py`). **Verhalten bleibt genau gleich** – gleiche Werte, gleiche Texte.

## Anforderungen

1. Jede Konstante im Modul, das sie nutzt, oben definieren (Englisch, GROSSBUCHSTABEN). Nur wo dieselbe Zahl in
   mehreren Modulen dieselbe Bedeutung hat, eine gemeinsame Stelle wählen (bestehendes Modul, kein neues `fmt.py` –
   das ist Paket 5).
2. B 5.5: `MIN_DISK` in `winsetup.py` und `win11.py` umbenennen (`MIN_DISK_INSTALL`, `WIN11_MIN_DISK`), alle Aufrufer mit.
3. Werte nicht ändern. Erzeugte Skripttexte (PowerShell/Batch/Shell) nur anfassen, wenn der erzeugte Text danach
   Zeichen für Zeichen gleich bleibt.
4. Befunde, die sich als unsinnig oder riskant erweisen, auslassen und in der Rückmeldung begründen.

## Nicht Teil dieses Auftrags

- Keine Formatfunktionen zusammenführen (Paket 5), keine Helfer (Pakete 6/7), keine Umbenennungen ausser B 5.5.
- `docs/AENDERUNGEN.md` und `docs/REVIEW-2026-12-08.md` **nicht** ändern (macht die Projektleitung).

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne neue Meldung
- [ ] `git diff` zeigt nur Konstanten-Einführung und deren Verwendung

## Abschluss

1. Ein Commit `Ä-054 Paket 4: Konstanten statt magischer Zahlen`, **nur lokal** auf `agent/AE-054-4`.
   Nur eigene Dateien committen (`git add <Pfade>`, nie `-A`/`.`).
2. Status oben auf `umgesetzt (Commit <hash>)` (kleiner Commit danach ok).
3. Abschlussmeldung: umgesetzte und ausgelassene Befunde (je eine Zeile), Commit, Testergebnis, und 3–6 Zeilen
   Protokolltext für `AENDERUNGEN.md`.
