# Ä-054 Paket 6b – Hintergrundarbeit über `run_async`

Status: freigegeben 09.12.2026 (Dominik: „ja, starte so“ – 6b mit opus nach Abnahme 6a)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`. Dann **nur** die Befunde **4.6 und 6.2** in `docs/review-2026-12-08/A-oberflaeche.md`
(Grep nach `^| 4.6 |`, `^| 6.2 |`; nie die ganze Datei). Code über den Graphen erschliessen (`graphify outline`,
`graphify callers run_async`), dann gezielt lesen. Eigene Kopie, Branch `agent/AE-054-6b`; nicht pullen, nicht pushen.
Keine Unteragenten.

## Ziel

Die rund zehn handgeschriebenen Kopien von „Thread starten, `try/except Exception as e: result = e`, `GLib.idle_add`“
in den Dialogen nutzen `uikit.run_async`; `backup_dialogs._bg` entfällt. Hintergrund: Das Tool fror früher ein
(B-032) – diese Stellen sind heikel. **Verhalten muss exakt gleich bleiben**, lieber eine Stelle auslassen als ändern.

## Anforderungen

1. Stellen laut Befund 4.6: `backup_dialogs._bg`, `os_dialogs.py` (~121, ~223, ~763), `image_dialog.py` (~131),
   `restore_dialog.py` (~236, ~335, ~356), `copy_dialog.py` (~71), `pxe_dialog.py` (~233), `stick_dialog.py` (~432).
   Zeilen haben sich seit dem Review verschoben – per Grep suchen.
2. Je Stelle vor dem Umstellen prüfen und nur umstellen, wenn alles gleich bleibt:
   - Rückgabewert von `done`: `GLib.idle_add` wiederholt den Aufruf, wenn `done` etwas Wahres zurückgibt – `done`
     muss danach weiterhin `None`/`False` liefern (bestehender Test `test_gtk_callbacks` beachten).
   - Mehrere Ergebnisse (`restore_dialog` mit `images, info, problems`) als Tupel übergeben und in `done` entpacken.
   - Fortschritt aus dem Thread (`idle_add` während der Arbeit), Abbruch-Flags, Thread-Namen, `daemon` – nichts verlieren.
     Falls Thread-Namen gesetzt sind (Absturzprotokoll zeigt sie), `run_async` um einen optionalen Parameter
     `name: str | None = None` erweitern statt den Namen wegzulassen.
   - Welche Ausnahmen gefangen werden: Fängt eine Stelle bewusst nur bestimmte Fehler, nicht auf `run_async` umstellen.
3. 6.2: Der Kommentar, warum alle Fehler gefangen werden, steht dann nur noch in `run_async`.
4. Tests: bestehende grün; für `run_async` (inkl. `name`, falls ergänzt) einen Test in `tests/test_uikit.py`.

## Nicht Teil dieses Auftrags

- Keine anderen Befunde, keine Texte, keine Logik in `work`/`done` ändern. `jobs.py`, `automation.py`, `ui.py`
  (Hauptfenster) nicht anfassen.
- `docs/AENDERUNGEN.md` und `docs/REVIEW-2026-12-08.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Je Stelle in der Rückmeldung: umgestellt oder ausgelassen (mit Grund), und was der Klicktest prüfen soll

## Abschluss

1. Ein Commit `Ä-054 Paket 6b: Hintergrundarbeit über run_async`, **nur lokal** auf `agent/AE-054-6b`.
   Nur eigene Dateien committen (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Stellen-Liste, Commit, Testergebnis, Klicktest-Schritte für Dominik (welcher Dialog, welcher
   Knopf), 3–6 Zeilen Protokolltext für `AENDERUNGEN.md`.
