# Ä-054 Paket 2 – Kommentare entschlacken

Status: umgesetzt (Commit a9a7ee7) · erstellt 09.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („alles wie vorgeschlagen“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` (Abschnitte „Sauberer Code“ und „graphify“), `docs/PROJEKTLEITUNG.md`,
`docs/REVIEW-2026-12-08.md` (Paket 2, Entscheid 5) und die Abschnitte „3. Kommentare und Docstrings“ sowie C T-5 in
`docs/review-2026-12-08/`. Eigene Kopie, lokaler Branch `agent/AE-054-2`; nicht pullen, nicht pushen.

## Ziel

Kommentare und Docstrings sagen kurz, **warum** der Code so ist – ohne Auftragsnummern und ohne Geschichte.
Nur Kommentare/Docstrings ändern, **kein ausführbarer Code** (Ausnahme: Kommentarzeilen in erzeugten Skripttexten,
siehe 3.). Verhalten bleibt genau gleich.

## Anforderungen

1. Auftragsnummern (`B-`, `Ä-`, `I-`, `R-ui n`, `R-agent n` …) aus Kommentaren und Docstrings in `okula_recovery/`
   entfernen. Den Grund in höchstens einem Satz behalten, wenn er nicht offensichtlich ist; sonst ganz streichen.
   Ausnahme laut Entscheid: Die Nummer bleibt nur, wo sie die einzige Erklärung eines unüblichen Verhaltens ist (dann
   „siehe AENDERUNGEN.md B-0xx“), höchstens eine pro Block.
2. Lange Hintergrundblöcke (Quellen, Befunddaten, „Früher …“) auf einen Satz kürzen; wichtige Fakten, die sonst
   verloren gingen, nach `docs/TECHNIK.md` übernehmen. Veraltete Kommentare berichtigen (A 3.x, B 3.3–3.6, C 3.2–3.5,
   3.7), Kommentare, die nur den Code wiederholen, streichen.
3. Kommentare **in erzeugten Skripten** (PowerShell/cmd-Text in `wintweaks.py`, `software.py`, `winsetup.py` …):
   IDs streichen (B 3.2) – eigener Commit; vorher prüfen, dass kein Test genau diese Textteile sucht (sonst Test
   anpassen, Inhalt der Prüfung gleich lassen).
4. `tests/`: IDs in Kommentaren und Docstrings durch Sachbeschreibung ersetzen (C T-5). Testnamen nicht umbenennen
   (Paket 9).
5. Benutzer-sichtbare Texte (Meldungen, Oberfläche, Hilfe `help_text.py`) **nicht** anfassen.

## Prüfung, dass nur Kommentare geändert wurden

Für `okula_recovery/` vor und nach dem Commit den AST ohne Docstrings vergleichen (kleines Prüfskript in `/tmp`,
`ast.dump` nach Entfernen der Docstrings) – identisch, ausser bei den Skripttexten aus 3. In der Abschlussmeldung
nennen. Danach `graphify update .` nicht nötig.

## Abnahmekriterien

- [ ] `grep -rnE "\b(B|Ä|I)-0[0-9]{2}\b|R-(ui|agent|client|win) ?[0-9]" okula_recovery` – Restliste mit Begründung
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] `docs/AENDERUNGEN.md`: Protokoll „Ä-054 Paket 2 – Kommentare“ (09.12.2026); `docs/REVIEW-2026-12-08.md` Paket 2 erledigt

## Abschluss

1. Commits je Bereich (z. B. Oberfläche, Agent/Windows, Tool-Logik, Skripttexte, Tests), **nur lokal** auf
   `agent/AE-054-2`. Nur eigene Dateien committen.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Anzahl entfernter IDs, Restliste, AST-Vergleich, Commits, Tests.
