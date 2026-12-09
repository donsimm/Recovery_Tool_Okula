# B-036 – Fortschritt beim Image bleibt auf 0 % (partclone deutsch)

Status: freigegeben 09.12.2026 (Dominik: „ja, starte B-036“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag B-036 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "B-036"`).
Code über den Graphen (`graphify outline okula_recovery/imaging.py`, `graphify callers _run_pipe`), dann gezielt lesen.
Eigene Kopie, Branch `agent/B-036`; nicht pullen, nicht pushen. Keine Unteragenten. Parallel laufen B-035
(`demostore.py`, `ui.py`, `device_window.py`, `automation_tab.py`) und Paket 6b (Dialoge, `uikit.py`) – deren
Dateien nicht anfassen.

## Befund

Echte stderr von `partclone.dd` 0.3.36 unter deutscher Sprache (am Server nachgestellt, `\r` als Zeilenwechsel):

```
Abgelaufen: 00:00:01, Verbleibend: 00:01:39, Abgeschlossen:   1,00%,   0,00byte/min,
Current block:          0, Total block:    6291456, Complete:   0,00%\x1b[A
Verstrichen: 00:00:02, Verbleibend: 00:00:00, Abgeschlossen: 100.00%, Rate:  96,64GB/min,
Current block:    6291456, Total block:    6291456, Complete: 100.00%
Gesamtzeit: 00:00:02, Ave. Rate:  96,64GB/min, 100.00% completed!
```

`imaging.PROGRESS_RE = rb"Completed:\s*([\d.]+)%"` trifft hier nie (ausser ganz am Schluss nicht einmal das).
Der Agent-Stick startet mit `locales=de_CH.UTF-8`.

## Anforderungen

1. partclone (alle Aufrufe über `_run_pipe` in `imaging.py`, auch Zurückspielen und `shrink.py`, falls dort Fortschritt
   gelesen wird) mit `LC_ALL=C` starten – nur für diese Prozesse, nicht global; übrige Umgebung erhalten.
2. Zusätzlich `PROGRESS_RE` robust machen: englisch und deutsch, Punkt und Komma, `Complete:`/`Completed:`/
   `Abgeschlossen:` (für ältere Sticks und falls `LC_ALL` nicht greift). Wert als float mit Punkt.
3. Zeilen, die über zwei gelesene Blöcke (`read1(4096)`) verteilt sind, dürfen keinen falschen Wert liefern
   (z. B. Rest aus `self.tail` mitprüfen).
4. Tests mit genau der Ausgabe oben (englisch und deutsch) für `_Progress` und den Fortschritt beim Erstellen und
   Zurückspielen; Test, dass `_run_pipe` `LC_ALL=C` setzt.

## Nicht Teil dieses Auftrags

- Keine Änderung an der Gewichtung des Fortschritts, keine Texte, keine Stick-Sprache.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung

## Abschluss

1. Ein Commit `B-036: Fortschritt partclone unabhängig von der Sprache`, **nur lokal** auf `agent/B-036`.
   Nur eigene Dateien committen (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderung, Commit, Testergebnis, ob neuer Agent-Stick/Netzwerkstart nötig, 3–6 Zeilen
   Protokolltext für `AENDERUNGEN.md` und einen Prüfpunkt für `TESTS.md`.
