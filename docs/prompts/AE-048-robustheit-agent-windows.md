# Ä-048 (Teil 1) – Robustheit Agent und Windows-Skripte, dazu B-023 und B-024

Status: umgesetzt (Commit 219e00f, 49c8484, 8e1ca41) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („starte parallel auch Ä-048“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, die Einträge Ä-048, B-023, B-024 in
`docs/AENDERUNGEN.md` und in `docs/REVIEW-2026-11-25.md` die Abschnitte **R-agent** und **R-win** (Befunde mit
Fundstellen und Vorschlägen). Gearbeitet wird in der eigenen Kopie (lokaler Branch `agent/AE-048`); nicht pullen,
nicht pushen. Zeilennummern im Review stammen vom 25.11. und können sich verschoben haben.

## Ziel

Stabilität vor neuen Funktionen (Entscheid Dominik 08.12.). Der Agent auf dem Gerät und die erzeugten
Windows-Skripte sollen bei Abbruch, Verbindungsverlust und Fehlern sauber reagieren und Fehler ehrlich melden statt
„ok“. Dies ist **Teil 1** von Ä-048; Teil 2 (Tool/Oberfläche: R-client, R-ui, Software-Bibliothek) folgt später.

## Anforderungen

### Abschnitt A – Agent (Commit 1): R-agent 1–9
1. R-agent 1: `wininstall._split` – `wimlib-imagex` bei Abbruch/Sendefehler beenden (`kill` + `wait`), Fehler beim
   Senden des Fortschritts abfangen; `_umount` Rückgabewert auswerten (mindestens loggen).
2. R-agent 2: Timeout vor dem TLS-Handshake (z. B. 15 s), `accept()` mit `try/except OSError` + kurzer Pause, Zahl
   gleichzeitiger Verbindungen begrenzen (z. B. 32; darüber sofort schliessen).
3. R-agent 3: Unmittelbar vor `power_action` erneut `disk_locks.busy()` prüfen; ist eine Disk belegt, Neustart/
   Herunterfahren nicht ausführen und dem Tool melden (bestehendes Meldungsmuster verwenden).
4. R-agent 4–9 laut Review (alter Stand in `deploy.py` zurückverschieben, Rest von `tweak_offline` ins `try`,
   `target_marker` über `_safe`, Fehlertexte `[-1:]`, `JobState.notice`/`end_notice` thread-sicher, Partition-Start
   in MiB statt Sektoren). Dazu der Randfall Disk-Lock-Präfix (`/dev/sda` gegen `/dev/sdaa1`) aus „Hinweise ohne
   Befund“.

### Abschnitt B – Windows-Skripte (Commit 2): R-win 1–6
5. R-win 1: `copy`/`xcopy` in `winsetup.py` auf `errorlevel` prüfen → Fehlerpfad statt „fertig“.
6. R-win 2: fehlende Installer beim ersten Lauf als FEHLER zählen (Marke pro Programm oder ok-Eintrag im Log).
7. R-win 3, 4: `reg unload` gescheitert → Fehler/Hinweis; „wirkt evtl. nicht“-Zweige mit „Hinweis: “ beginnen.
8. R-win 5: Erfolgs-Exitcodes beim Speichern auf Int32 normalisieren (bestehende Einträge beim Lesen ebenfalls).
9. R-win 6: bei Zeitüberschreitung Prozessbaum beenden (`taskkill /T /F /PID`).

### Abschnitt C – B-023 und B-024 (Commit 3): R-win 7–9
10. B-024: OneDrive-ExitCode ≠ 0 → prüfen, ob OneDrive noch installiert ist; wenn ja „Hinweis: …“, sonst ok.
11. B-023: Startmenü-Hinweis nur, wenn das Bereitstellungspaket nicht gewirkt hat; die cmd-Zeile „Vor dem ersten
    Start gesetzt“ samt totem Verweis entfernen, Satz mit Umlauten aus dem PowerShell-Skript schreiben.

## Nicht Teil dieses Auftrags

- **Nicht anfassen:** `ui.py`, `stick_dialog.py`, `pxe_dialog.py` und andere Oberflächen-Dateien – dort arbeitet
  parallel der Agent B-032. Auch R-client, R-ui und Software-Bibliothek (Teil 2) nicht.
- Keine neuen Funktionen, keine Umbauten über die Befunde hinaus.

## Hinweise zum Code

- `okula_recovery/agent.py`, `deploy.py`, `wininstall.py`, `wire.py`, `wintweaks.py`, `winsetup.py`, `software.py`.
- Agent betroffen (neuer Agent-Stick nötig)? **ja** (Abschnitt A; Netzwerkstart neu vorbereiten).
- Erzeugte PowerShell/cmd-Skripte: bestehende Tests der Skript-Erzeugung erweitern (Textprüfung).

## Abnahmekriterien

- [ ] Je Befund ein Test, wo ohne Gerät möglich (Fake-Prozesse, Sockets auf localhost, Skripttext).
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`
- [ ] Hilfe (F1) nur anpassen, wo sich sichtbares Verhalten ändert; `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: Protokoll-Eintrag „Ä-048 Teil 1, B-023, B-024“ (08.12.2026); B-023/B-024 aus der
      Bug-Tabelle entfernen; in der Ä-048-Zeile die erledigten Punkte (R-agent, R-win) streichen, Rest bleibt offen;
      Kurzübersicht zählen; „Als Nächstes“ nicht anfassen
- [ ] `docs/TESTS.md`: Abschnitt „Ä-048 Teil 1“ unter „Offen“ (Prüfungen an VM/Gerät)
- [ ] `docs/REVIEW-2026-11-25.md`: erledigte Befunde mit „✔ 08.12. Ä-048“ markieren

## Abschluss

1. Drei Commits `Ä-048: Agent robuster (R-agent)`, `Ä-048: Windows-Skripte melden Fehler (R-win)`,
   `B-023, B-024: Hinweise im Protokoll Windows anpassen`, **nur lokal** auf `agent/AE-048` – nicht pushen.
   **Nur eigene Dateien committen** (`git add <Pfade>`, nie `git add -A`/`.`).
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen.
3. Abschlussmeldung: je Befund erledigt/abweichend, Commits, Testergebnis, neuer Agent-Stick ja, Schritte für den
   Server, offene Punkte.
