# Ä-055 / Ä-057 / Ä-058 – Hinweise: OneDrive im Datei-Backup, lokales Konto, gespeicherte Kennwörter

Status: umgesetzt (Commits cefdcc5 Ä-057, 4cabbac Ä-055/Ä-058) – freigegeben 10.12.2026 (Dominik: „Go für Ä-055/57/58 nach I-047/I-048“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, die Einträge Ä-055, Ä-057, Ä-058 in `docs/AENDERUNGEN.md` (nur gezielt:
`grep -n "Ä-05[578]"`, dann Read mit offset/limit – nie die ganze Datei). Code über den Graphen erschliessen
(`graphify outline/def/callers/tests`), erst dann gezielt lesen. Keine Unteragenten. Eigene Kopie, lokaler Branch
`agent/AE-055`; nicht pullen, nicht pushen.

Einstiegspunkte (gefunden mit grep): „Lokales Konto“ in `okula_recovery/os_dialogs.py`, `restore_dialog.py:123`,
`automation_tab.py:239`, Zusammenfassung in `winunattend.py:300`; OneDrive-Kategorie in `backups.py:47`
(`"onedrive": ("OneDrive (lokale Kopie)", …)`); Datei-Backup-Dialog über `graphify callers` auf die Kategorien finden.

## Ziel

Drei Stolpersteine vom HP ProBook (09./10.12.) sollen vor dem Start sichtbar werden: Datei-Backup verpasst Ordner,
die per OneDrive umgeleitet sind (Ä-055); „Lokales Konto“ wird mit Firmenkonto verwechselt (Ä-057); gespeicherte
Kennwörter (Remote Desktop, Netzlaufwerke, WLAN) gehen bei Neuinstallation verloren (Ä-058).

## Anforderungen

1. **Ä-057 – Lokales Konto:** Beschriftung überall gleich „Lokales Konto anlegen (kein Microsoft-/Firmenkonto)“
   (OS installieren, Image zurückspielen mit eigener Anpassung, Automatisierung). Darunter Hinweis (klein, grau):
   „Für ein Firmenkonto (Entra ID) bzw. Microsoft-Konto Häkchen aus – Windows fragt bei der Einrichtung nach dem
   Konto.“ Zusammenfassung vor dem Start: „Konto: lokal „<Name>““ bzw. „Konto: bei der Einrichtung wählen“.
   Logik von `winunattend` (HideOnlineAccountScreens usw.) nicht ändern.
2. **Ä-055 – OneDrive im Datei-Backup:** Sind Desktop/Dokumente/Bilder eines Benutzers umgeleitet (Ordner fehlt oder
   leer, daneben `OneDrive - *` vorhanden) und die Kategorie „OneDrive (lokale Kopie)“ ist nicht angehakt → deutlicher
   Hinweis im Dialog vor dem Start (⚠, mit Benutzername), am besten mit Knopf/Hinweis „OneDrive mitsichern“.
   Zusätzlich fester Hinweis bei der OneDrive-Kategorie: „Gesichert werden nur lokal vorhandene Dateien (nicht
   „nur online“) – OneDrive vorher auf „Alles aktuell“ bringen.“ Erkennung mit den Daten, die das Tool heute schon
   hat (Ordnerliste/Grössen des Datei-Backups); fehlen sie, nur der feste Hinweis.
3. **Ä-058 – Gespeicherte Kennwörter:** Fester Hinweis „Gespeicherte Kennwörter (Remote Desktop, Netzlaufwerke, WLAN)
   werden nicht übernommen – vorher notieren.“ im Datei-Backup-Dialog, vor Direktinstallation und vor Image
   zurückspielen (dort, wo heute die Lösch-Warnung steht), sowie eine Zeile im Abschluss-Hinweis nach dem
   Zurückspielen eines Datei-Backups. Erkennung (Dateien unter `Users\*\AppData\{Local,Roaming}\Microsoft\Credentials`
   bzw. `Vault`, `.rdp`-Dateien nennen) **nur**, wenn das mit vorhandenen Agent-Funktionen geht (z. B. der
   Dateiliste des Datei-Backups). Bräuchte es eine Änderung am Agenten (neuer Agent-Stick): nicht bauen, in der
   Abschlussmeldung als Vorschlag nennen.
4. Tests: Beschriftung/Zusammenfassung (lokal/bei Einrichtung), OneDrive-Erkennung (umgeleitet + nicht angehakt →
   Hinweis; angehakt → kein Hinweis; normale Ordner → kein Hinweis), Hinweistexte vorhanden.
5. Hilfe (F1, `okula_recovery/help_text.py`) bei OS installieren und Datei-Backup kurz ergänzen; `tests/test_help.py`
   grün. `docs/TESTS.md`: Prüfschritte unter „Offen“ (nur eigene Einträge).

## Nicht Teil dieses Auftrags

- Kein Sichern/Übernehmen von Kennwörtern, kein Ändern an `winunattend`-Logik, kein neuer Agent-Stick.
- Keine Disk-Schutz- oder Laufwerksbuchstaben-Themen (I-047/I-048 sind bereits eingebaut – nicht umbauen).
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Oberfläche und Texte

- Schreibstil laut `CLAUDE.md` (Handbuch-Stil ohne Anrede, Begriffe wie in der Oberfläche). Texte wie oben.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits (z. B. je Ä-Nummer einer)

## Abschluss

1. Commits `Ä-057: …`, `Ä-055: …`, `Ä-058: …`, **nur lokal** auf `agent/AE-055`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung je Ä-Nummer, Commits, Testergebnis, ob Erkennung für Ä-055/Ä-058 gebaut wurde oder nur
   Hinweise, Prüfschritte am Server, je Ä-Nummer 3–5 Zeilen Protokolltext.
