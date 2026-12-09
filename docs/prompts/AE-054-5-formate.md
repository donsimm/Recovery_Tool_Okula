# Ä-054 Paket 5 – Gemeinsame Formate (Grösse, Datum, Zeit)

Status: freigegeben 09.12.2026 (Dominik: „fang mit den nächsten Punkten an“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`. Dann **nur diese Befunde**, gezielt (Grep nach `^| 4.2 |` usw., nie ganze Dateien):
`docs/review-2026-12-08/A-oberflaeche.md` **4.2, 4.7** · `B-agent-windows.md` **4.1, 4.2** · `C-logik-tests.md` **4.1, 4.2, 4.15**.
Code über den Graphen (`graphify outline <datei>`, `graphify def NAME`, `graphify callers NAME`), dann gezielt lesen.
Eigene Kopie, lokaler Branch `agent/AE-054-5`; nicht pullen, nicht pushen. Keine Unteragenten.

## Entscheid Dominik (08.12.)

Grössen überall **dezimal**: „12.3 GB“, ab 1000 GB „1.2 TB“ (eine Nachkommastelle). Einzelne Anzeigen ändern sich
dadurch leicht – das ist gewollt.

## Ziel

Ein Modul `okula_recovery/fmt.py` ohne GTK-Abhängigkeit (läuft auch auf dem Stick, `agent.py` darf es importieren):
- `size(n)` – Bytes → „0 B“ … „12.3 GB“ / „1.2 TB“ (None/0 sicher), optional `gb(n)` für reine GB-Angaben, wo der
  Aufrufer heute bewusst nur GB zeigt.
- `date_time(dt)` → „%d.%m.%Y %H:%M“, `date(dt)` → „%d.%m.%Y“, `short_time(...)` (heutige drei Kopien vergleichen;
  Unterschiede in der Abschlussmeldung nennen, das Verhalten der Mehrheit nehmen).
Alle Kopien aus den Befunden darauf umstellen (alte Namen ersatzlos ersetzen, keine Re-Exporte, ausser ein Name wird
von Tests oder anderen Modulen breit genutzt – dann dünner Alias mit einem Satz Kommentar).
4.15: `helpsearch._norm` auf `textnorm.nfc` umstellen (casefold vs. lower: für die Suche casefold, Tests anpassen).

## Grenzen

- `filebackup.py` und `inventory.py` **nicht** ändern (dort arbeitet parallel ein anderer Agent).
- `sysload.gib` (Serverlast, binär) und Fortschritts-/ETA-Texte (`agent.format_eta`, `jobs.eta_text`) nicht
  vereinheitlichen – nur in der Meldung erwähnen, falls auffällig.
- Keine anderen Befunde; Dateinamen auf dem NAS unverändert.
- `docs/AENDERUNGEN.md` und `docs/REVIEW-2026-12-08.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Tests für `fmt.py` (Grenzen 999/1000 GB, None, 0, Datum)
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Hilfe (F1): nur anpassen, falls dort ein Format beschrieben ist

## Abschluss

1. Zwei bis drei Commits `Ä-054 Paket 5: …`, **nur lokal** auf `agent/AE-054-5`. Nur eigene Dateien committen
   (`git add <Pfade>`, nie `-A`/`.`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: umgesetzte/ausgelassene Befunde (je eine Zeile), Commits, Testergebnis, Liste der Anzeigen, die
   sich sichtbar ändern (vorher → nachher), 3–6 Zeilen Protokolltext für `AENDERUNGEN.md`.
