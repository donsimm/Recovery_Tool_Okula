# I-045 Abschnitt 1b – Test-Fernsteuerung: Aufträge starten, Fehler ohne Dialog

Status: umgesetzt (Commits 0ea47d2 und Status-Commit) – teilweise: install, restore, Hilfs-Befehle, --wait,
Fehler ohne Dialog; offen: job start image, backup, filerestore und Befehl backups

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, den Eintrag I-045 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "I-045"`) und das
Kapitel Test-Fernsteuerung in `docs/TECHNIK.md` (per Grep). Code: `okula_recovery/control.py` und `ctl.py` ganz,
sonst über den Graphen (`graphify outline okula_recovery/ui.py`, `graphify callers restore_work`, `install_work`,
`image_work`, `backup_work`, `filerestore_work`), dann gezielt lesen. Eigene Kopie, Branch `agent/I-045-1b`; nicht
pullen, nicht pushen. Keine Unteragenten.

## Ziel

Okuli kann über die Fernsteuerung Aufträge an VMs und am Demo-Gerät **starten** und über Nacht ohne offene Dialoge
arbeiten.

## Anforderungen

1. `job start <art> <gerät> [Parameter]` für:
   - `image` – Disk-Image erstellen (Disk, Ziel-Ordner im Archiv, Notiz optional)
   - `restore` – Image zurückspielen (Image-Pfad wie im Reiter, Zieldisk, Prüfen ja/nein, „Danach anpassen“ mit den
     Feldern des Dialogs, „Snapshot vorher“ bei VMs, VM-Disk vergrössern falls nötig wie Ä-037)
   - `install` – OS installieren / Direktinstallation (ISO-Pfad, Index bzw. Edition, Zieldisk, Optionen wie im Dialog:
     Konto, Schlüssel, Schweiz, Vorlage „Windows anpassen“ bzw. Optionsschlüssel, Software-Liste, Audit-Modus)
   - `backup` – Datei-Backup (Quellen/Kategorien wie im Dialog, Notiz)
   - `filerestore` – Backup zurückspielen (Backup-Pfad, Ziel, Überschreiben ja/nein)
   Jeweils über **dieselben Methoden/Arbeitsfunktionen** wie die Dialoge (Werte, die der Dialog sammelt, als Parameter
   statt Eingabe). Fehlende Pflichtangaben → Fehler mit Liste der Felder und erlaubten Werten. Rückgabe: Auftrags-ID.
   Prüfungen der Dialoge (Platz, Sperren B-026, BitLocker, Zieldisk passt) gelten unverändert.
2. `ctl`: `job start …` mit Parametern als `--feld wert` bzw. `--json '{...}'`; `ctl job <ID> --wait [--timeout s]`
   wartet bis Ende und gibt Ergebnis und Log-Ende aus (Exit 0 nur bei Erfolg).
3. Hilfs-Befehle zum Finden der Werte: `images [ordner]` (wie Reiter Images), `isos`, `backups <gerät>`,
   `templates` (Vorlagen „Windows anpassen“ und Optionsschlüssel), `software` (Namen der Bibliothek).
4. **Fehler ohne Dialog:** Wird ein Auftrag bzw. eine Aktion von der Fernsteuerung ausgelöst und meldet später einen
   Fehler (heute Dialog), dann statt Dialog: Eintrag im Verlauf des Geräts, Zeile im Tool-Protokoll, Auftragsergebnis.
   Von Hand ausgelöste Aktionen verhalten sich wie bisher.
5. Tests: je Art Parameterprüfung (Pflichtfelder, ungültige Werte), Start ruft dieselbe Arbeitsfunktion wie der
   Dialog auf (gemockt), Sperre echte Geräte, `--wait`-Logik, Fehler-ohne-Dialog nur bei Fernsteuerung.
6. Doku: TECHNIK.md und Hilfe-Kapitel ergänzen (Beispiel je Art).

## Grenzen

- Abschnitt 2 (Fenster/Dialoge lesen, Knöpfe) nicht in diesem Auftrag.
- Keine Änderung am Verhalten der Oberfläche ausser der Fehlerausgabe aus 4 bei Fernsteuerung. Kein neuer Agent-Stick.
- Keine Geheimnisse in Antworten (Schlüssel, Passwörter: in Antworten durch „***“ ersetzen).
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits; zu gross → zuerst `install` und `restore` (für Tests an VM nötig), Rest als „offen“ melden.

## Abschluss

1. Commits `I-045 Abschnitt 1b: …`, **nur lokal** auf `agent/I-045-1b`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Befehle (umgesetzt/offen), Commits, Testergebnis, ein vollständiges Beispiel für eine
   Direktinstallation an `VM-Win11-clean` und ein Zurückspielen mit `--wait`, 3–6 Zeilen Protokolltext.
