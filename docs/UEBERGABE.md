# Übergabe – 09.12.2026 (nachgeführt nach Paket 2 und B-034)

Sitzung „Okuli“ (Projektleitung). Nächste Sitzung: `CLAUDE.md` → `docs/PROJEKTLEITUNG.md` → diese Datei →
`docs/EINGANG.md` → Rückmeldungen der Projektübersicht übertragen (`~/.local/share/okula-recovery/projekt-rueckmeldungen.json`)
→ `~/okuli/UEBERGABE.md` → Dominik den Stand nennen.

## Stand (alles gepusht, Branch `claude/blissful-goldberg-mo3xda`)

Entscheid Dominik 08.12.: **zuerst Stabilität, dann sauberer Code, neue Funktionen später** (I-044 Raspberry Pi zurückgestellt).
Erledigt und abgenommen 08./09.12. (Okuli: Diff, alle Tests, Fenster-Tests mit `DISPLAY=:0`):
- **B-032** Einfrieren beim Netzwerkstart + Absturz-/Hänger-Protokoll `~/.local/state/okula-recovery/absturz.log`
  – **am realen System geprüft** (Dominik: zwei Laptops per VNC, Netzwerkstart vorbereitet, Fenster bedienbar;
  Okuli: Hänger-Test mit `kill -STOP`).
- **Ä-048** Teil 1–3 (Agent, Windows-Skripte, Oberfläche/NAS im Hintergrund, Geräte-Erkennung, Software-Bibliothek
  gesperrt während Übertragung), **B-023**, **B-024**, **B-033** (gleiche Werks-UUID nicht still zusammenführen),
  **Ä-047** (Clean mit Sperrbildschirm aus) – am Gerät **ungeprüft**, Abschnitte in TESTS.md. Dominik hat am 08.12.
  installiert (Stand bis Ä-048 Teil 2); neuer Agent-Stick wegen Ä-048 Teil 1 nötig.
- **Ä-054 Prüfung auf sauberen Code:** Bericht `docs/REVIEW-2026-12-08.md` + Teilberichte `docs/review-2026-12-08/`,
  15 Pakete. **Paket 1** (toter Code, −300 Zeilen) und **Paket 3** (Hilfetexte nach `help_text.py`) erledigt 09.12.
  Entscheide Dominik in AENDERUNGEN „📌 Entscheidungen“ (08.12.), Regel „Sauberer Code“ in `CLAUDE.md`.
- **Werkzeuge** (08.12., auf Wunsch Dominik): `pyflakes3`, `vulture` (apt), **graphify** (pipx, für dominik und
  systemweit `/usr/local/bin/graphify` für die Agenten). Projekt-Skill/Hooks/Regel in `.claude/` und `CLAUDE.md`;
  Graph `graphify-out/` lokal, **nicht in git** (`graphify update .`, ~10 s).
- Agenten-Zusatz-Tools jetzt: `"Bash(python3 -m unittest:*),Bash(pyflakes3:*),Bash(vulture:*),Bash(graphify:*)"`.

## Läuft / als Nächstes

1. **Erledigt seit der ersten Fassung:** Ä-054 **Paket 2** (Kommentare ohne Auftragsnummern, 134 Dateien; Okuli
   AST-Vergleich: nur Docstrings/Kommentare und Skript-Kommentarzeilen) und **B-034** (Wackeltest
   `test_b_without_real_beacon_mac`, Ursache Phase „checking“ aus Ä-048 Teil 3, nur Test). Suite 1142 Tests grün.
   Merke: Merge nur, wenn der Testlauf im selben Befehl „OK“ meldet (einmal trotz Fehlschlag übernommen).
2. **Paket 4 (Konstanten) erledigt 09.12.**; als Nächstes der Reihe nach (je ein Agent, nie zwei Pakete über dieselben Dateien parallel):
   4 Konstanten → 6 Helfer Oberfläche → 5 Formate (Entscheid: dezimal „12.3 GB“, ab 1000 GB „1.2 TB“) → 7 Helfer
   Tool/Stick → 8 Namen → 9 Tests ordnen → 10 Attribute vorbelegen → 11 `ui.py` aufteilen → 12/13 → 14 nur mit Gerätetest.
   Limit beachten: Dominik wollte am 08.12. wegen 5-h-Limit erst um 23:35 starten – grosse Pakete mit frischem Limit.
3. Am Gerät offen: Ä-048 Teil 1–3, B-033, Ä-047 (TESTS.md), B-013, B-004.

## Entscheide dieser Sitzung (alle in AENDERUNGEN „📌 Entscheidungen“)
- Stabilität vor neuen Funktionen; I-044 zurückgestellt (08.12.).
- Ä-054: alte Sticks vor B-020 und Demo vor Ä-041 gibt es nicht mehr; Grössen dezimal einheitlich; NAS-Dateinamen
  bleiben; keine Auftragsnummern in Code-Kommentaren; Code Englisch/Texte Deutsch; pyflakes3/vulture (08.12.).
- Projektübersicht: Okuli überträgt die Rückmeldungen zu Beginn jeder Sitzung (PROJEKTLEITUNG.md).

## Learnings
- Abstürze waren Einfrieren (Hauptthread): `absturz.log` zeigt bei Hängern den Stack – zuerst dort nachsehen.
- Agenten-Limit: vier gleichzeitig verbrauchen das 5-h-Limit schnell; unterbrochene Agenten mit der `session_id`
  als 4. Argument fortsetzen (`agent.sh … <session-id> …`), die Kopie bleibt erhalten.
- Geplanter Start: `systemd-run --user --on-calendar=… agent.sh …` funktioniert (Auftragsdateien in
  `~/.cache/okuli-auftraege/`); Ende mit Hintergrund-Warteschleife auf `systemctl --user is-active` abwarten.
- Nach `git rebase` mit Doku-Konflikten immer `git checkout claude/blissful-goldberg-mo3xda` vor dem Merge (einmal
  auf dem Agent-Branch committet).
