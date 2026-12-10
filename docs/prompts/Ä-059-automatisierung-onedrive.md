# Ä-059 – Automatisierung: OneDrive im Datei-Backup mitsichern

Status: umgesetzt 10.12.2026 (Commit „Ä-059: Automatisierung sichert OneDrive mit“, lokal auf agent/AE-059)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Eintrag Ä-059 in `docs/AENDERUNGEN.md` (`grep -n "Ä-059"`, nie die ganze Datei).
Code über den Graphen (`graphify outline/def/callers/tests`), dann gezielt lesen. Keine Unteragenten. Eigene Kopie,
lokaler Branch `agent/AE-059`; nicht pullen, nicht pushen.

## Ziel

Die Automatisierung sichert vor dem Zurückspielen Benutzerdaten mit `backups.DEFAULT_CATEGORIES` – ohne
„OneDrive (lokale Kopie)“. Bei per OneDrive umgeleiteten Ordnern (Known Folder Move) fehlen dann Desktop/Dokumente/
Bilder im Backup (HP ProBook Daniel, 09.12.). Neu sichert die Automatisierung OneDrive immer mit.

## Anforderungen

1. `okula_recovery/automation.py` (~Zeile 770, `profile_sources(..., list(backups.DEFAULT_CATEGORIES))`): Kategorie
   `onedrive` zusätzlich (eigene Konstante in `automation.py`, z. B. `BACKUP_CATEGORIES`; `DEFAULT_CATEGORIES` selbst
   nicht ändern – der Datei-Backup-Dialog bleibt wie er ist).
2. Beschriftung im Reiter Automatisierung (`automation_tab.py`, Radio „Benutzerdaten aller Benutzer …“) und
   `BACKUP_TEXT["files"]` / Zusammenfassung vor dem Start nennen „inkl. OneDrive (lokale Kopie)“; dazu der Hinweis
   `backups.ONEDRIVE_HINT` (nur lokal vorhandene Dateien) als Tooltip oder grauer Hinweis.
3. Hilfe (F1, `help_text.py`, Kapitel Automatisierung) kurz ergänzen.
4. Tests: Automatisierung übergibt `onedrive` in den Kategorien (bestehende Automatisierungstests erweitern),
   `DEFAULT_CATEGORIES` unverändert; `tests/test_help.py` grün.
5. `docs/TESTS.md`: ein Prüfschritt unter „Offen“ (nur eigener Eintrag).

## Grenzen

- Kein neuer Agent-Stick. `docs/AENDERUNGEN.md` **nicht** ändern. Nichts an Disk-Schutz (I-047) oder Ä-055-Dialog ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 2 Commits

## Abschluss

1. Commits `Ä-059: …`, **nur lokal** auf `agent/AE-059`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am Server, 3–5 Zeilen Protokolltext.
