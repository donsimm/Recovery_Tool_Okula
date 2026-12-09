# B-037 – Reiter Automatisierung: Software und Projekte im Hintergrund lesen

Status: freigegeben 09.12.2026 (Dominik: „ja, starte B-037“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag B-037 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "B-037"`).
Code über den Graphen (`graphify outline okula_recovery/automation_tab.py`, `graphify callers software_entries`,
`graphify callers projects`), dann gezielt lesen. Eigene Kopie, Branch `agent/B-037`; nicht pullen, nicht pushen.
Keine Unteragenten.

## Befund

`AutomationTab.reload()` (beim Öffnen des Gerätefensters) liest im Hauptthread vom NAS:
- `distribute.software_entries(root)` zweimal – über `self.install_software.load(...)` und `self.software.load(...)`
  (`automation_tab.py` ~320/322; `load` liest selbst, wenn `names is None`)
- `distribute.projects(root)` (~328)
Das ist `os.scandir` auf `/Verteilen/Software` und `/Verteilen/Content` – bei beschäftigtem NAS friert das Fenster ein.

## Ziel

Gerätefenster und Reiter Automatisierung erscheinen sofort; die Listen Software und Projekte füllen sich, sobald
das NAS antwortet.

## Anforderungen

1. Software-Einträge (einmal statt zweimal) und Projekte in **einem** `uikit.run_async` lesen; bis dahin die
   gespeicherten Einträge anzeigen (bestehende Logik „(fehlt auf dem NAS)“ erst nach dem Lesen anwenden, vorher ein
   kurzer grauer Hinweis „wird vom NAS gelesen …“ statt falscher „fehlt“-Markierung).
2. `load(..., names=...)` nutzen (das Muster gibt es schon für „Ordner senden“). Ergebnis nur übernehmen, wenn der Tab
   noch lebt und inzwischen kein neueres `reload` gestartet wurde (Zähler/Token), sonst verwerfen.
3. Während der Hintergrundliste darf `_changed()` die gespeicherten Einstellungen **nicht** überschreiben (z. B. durch
   das Neuaufbauen der Häkchen) – `_updating`-Mechanik beachten. Gespeicherte Auswahl bleibt erhalten.
4. Fehler beim Lesen (NAS weg): wie bisher behandeln (leere Liste bzw. Hinweis), kein Absturz.
5. Tests: kein Dateizugriff im Hauptthread beim `reload` (z. B. `distribute.software_entries`/`projects` per Mock
   zählen und prüfen, dass sie über `run_async` laufen), einmaliges Lesen der Software, veraltetes Ergebnis wird
   verworfen, gespeicherte Auswahl bleibt.

## Nicht Teil dieses Auftrags

- Keine anderen Reiter/Dialoge, keine Texte ausser dem Hinweis aus 1.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Hilfe (F1): nur anpassen, falls dort das Verhalten beschrieben ist

## Abschluss

1. Ein Commit `B-037: Automatisierung liest Software und Projekte im Hintergrund`, **nur lokal** auf `agent/B-037`.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderung, Commit, Testergebnis, Prüfschritt am Server, 3–6 Zeilen Protokolltext.
