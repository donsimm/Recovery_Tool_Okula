# I-047 – Disks schützen (nie als Ziel)

Status: umgesetzt (Commit „I-047: Disks schützen (nie als Ziel)“, Branch agent/I-047)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Eintrag I-047 in `docs/AENDERUNGEN.md` (`grep -n "I-047"`). Code über den Graphen:
wo Zieldisks gewählt bzw. geprüft werden (`graphify callers` auf die Disk-Auswahl in `restore_dialog.py`,
`os_dialogs.py`, `automation_tab.py`, `automation.py`, `usb_dialogs.py`/Wipe, `remotejobs.py`), wie Disks eines Geräts
identifiziert werden (`disk_key` in der Automatisierung, `devices.py`). Eigene Kopie, Branch `agent/I-047`; nicht
pullen, nicht pushen. Keine Unteragenten. **Parallel arbeitet ein Agent an I-048 (`wintweaks.py`, WindowsTweakDialog)
– diese Stellen nicht anfassen.**

## Ziel

Pro Gerät lassen sich Disks als **geschützt** markieren (z. B. das Video-RAID eines Servers). Das Tool bietet sie nie
als Ziel an und lehnt Aufträge darauf ab. Lesen bleibt erlaubt.

## Anforderungen

1. Speicherung im Gerät (`devices.Device`, JSON): Liste geschützter Disks mit stabiler Kennung wie `disk_key` (Serie,
   sonst Modell+Grösse); Anzeige-Text dazu. Alte Geräte ohne Feld → nichts geschützt.
2. Gerätefenster, Reiter mit der Disk-Liste (Übersicht/Inventar): pro Disk Rechtsklick bzw. Häkchen „Geschützt (nie als
   Ziel)“; geschützte Disks mit Schloss-Symbol 🔒 und Tooltip. Ändern ohne Rückfrage beim Schützen, mit Rückfrage beim
   Aufheben.
3. Zielauswahl ausblenden oder ausgrauen (mit Grund „geschützt“) in: Image zurückspielen, OS installieren
   (Direktinstallation), Automatisierung (Zieldisk), Wipe/Löschen, Fernsteuerung `job start` (Fehler „geschützt“).
   Als Quelle (Disk-Image erstellen, Datei-Backup) bleibt sie wählbar.
4. Zusätzlich harte Prüfung direkt vor dem Start jedes schreibenden Auftrags (gemeinsame Funktion), damit kein Weg
   vorbei führt – auch Automatisierung mit gespeicherter Zieldisk: Abbruch „Zieldisk ist geschützt – nichts gelöscht“.
5. Tests: Speicherung/Laden, Kennung, jede Zielauswahl filtert, harte Prüfung (Automatisierung, Restore, Install,
   Fernsteuerung), Quelle bleibt erlaubt, altes Gerät ohne Feld.
6. Hilfe (F1) und `docs/TECHNIK.md`: kurz.

## Grenzen

- Kein neuer Agent-Stick nötig sein (nur Tool-Seite). Falls doch nötig: melden statt bauen.
- `wintweaks.py` und den WindowsTweakDialog nicht ändern. `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits

## Abschluss

1. Commits `I-047: …`, **nur lokal** auf `agent/I-047`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am XI-M2 (RAID schützen, Zielauswahl prüfen),
   3–6 Zeilen Protokolltext.
