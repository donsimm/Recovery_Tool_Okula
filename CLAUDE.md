# Hinweise für Claude Code – Okula Recovery Tool

Arbeitsbranch: `claude/blissful-goldberg-mo3xda` (einziger Branch). Sprache in Chat, Doku und Oberfläche: Deutsch (Schweiz, „ss“ statt „ß“).

## Sitzungsstart – immer zuerst

1. **`docs/PROJEKTLEITUNG.md` lesen:** Rollen (Projektleitung oder Umsetzungs-Agent), Ablauf Brainstorming → Prompt,
   Prompts in `docs/prompts/`. Projektleitung: danach `docs/UEBERGABE.md` lesen (falls vorhanden) und dort weitermachen.
2. **Projektleitung ändert keinen Code des Tools** (`okula_recovery/`, `tests/`, `install.sh`, `packaging/`) – auch nicht
   auf Zuruf; Code ändert nur ein Umsetzungs-Agent mit Prompt aus `docs/prompts/`. Im Zweifel nachfragen.
3. Gearbeitet wird nur über GitHub; Dominik installiert von Hand auf dem Server. Statuszeile (`.claude/`) nie entfernen.

## Schreibstil (Oberfläche, Hilfe F1, Meldungen)

- **Handbuch-Stil ohne Anrede:** weder „du“ noch „Sie“. Schritte im Infinitiv („Agent-Stick einstecken.“),
  Beschreibungen sachlich („Links stehen alle Geräte.“, „… lässt sich … verschieben“).
- Fortschritt und Log als Vorgang, nicht in Ich-Form: „Stick wird geprüft …“ statt „Prüfe Stick …“.
- Begriffe wie in der Oberfläche: Disk (Festplatte/SSD im Gerät), Zieldisk, Datenträger (USB/extern),
  Windows-Schlüssel, Agent-Stick.
- **Hilfe mitführen:** Jede neue oder geänderte Funktion → passendes Kapitel in `okula_recovery/help_text.py`
  im selben Commit anpassen (Menü- und Knopfnamen exakt wie in der Oberfläche).
  `tests/test_help.py` prüft das: Markup gültig, jeder Eintrag aus `MENU_LABELS` (ui.py) in der Hilfe,
  Querverweise „Kapitel <i>…</i>“ gültig, keine Anrede in Hilfe und Oberflächentexten.

## Sauberer Code (Dominik 08.12.2026)

- Bezeichner (Funktionen, Variablen, neue Module) Englisch; Texte, Meldungen, Hilfe und Kommentare Deutsch.
- Kommentare sagen kurz **warum**, nicht was; keine Auftragsnummern (B-/Ä-/I-…) im Code – die Geschichte steht in
  `docs/AENDERUNGEN.md` und git. Ausnahme: die Nummer ist die einzige Erklärung eines unüblichen Verhaltens.
- Vor dem Commit: `pyflakes3 okula_recovery tests` ohne neue Meldungen; toter Code mit `vulture okula_recovery tests`
  prüfen. Wiederverwenden statt kopieren (`uikit`, `run_async`, gemeinsame Helfer).

## Notizen, Bugs, Ideen – Ablauf

1. **Zu Beginn jeder Sitzung** `docs/EINGANG.md` lesen. Stehen dort neue Einträge, diese einsortieren, bevor andere Arbeit beginnt.
2. **Einsortieren** in `docs/AENDERUNGEN.md`:
   - Bug → Tabelle „🐞 Bugs“ (`B-NNN`), Änderung/Verbesserung → „🔧 Änderungen“ (`Ä-NNN`), Idee → „💡 Ideen“ (`I-NNN`).
   - IDs fortlaufend je Kategorie, nie wiederverwenden. Kurz, technisch, mit Datum der Meldung.
   - Priorität (🔴/🟡/⚪) vorschlagen; Unklares als Frage an den Nutzer zurückmelden.
   - Testbedarf am realen System zusätzlich in `docs/TESTS.md` unter „Offen“ eintragen.
   - Danach die Einträge aus `EINGANG.md` entfernen (Kopfteil und Kommentar bleiben).
3. **Kurzübersicht** (Zähler + „Als Nächstes“) in `AENDERUNGEN.md` bei jeder Änderung aktualisieren.
4. **Erledigt:** Eintrag aus der Tabelle entfernen und mit Datum und ID ins „✅ Erledigt – Änderungsprotokoll“ übernehmen; Prüfung in `TESTS.md` ergänzen.
   Im Protokoll bleiben nur die letzten zwei Arbeitstage, ältere Tage nach `docs/AENDERUNGEN-archiv.md` verschieben (Dominik 09.12.: Tokens sparen).
   Umsetzungs-Agenten ändern `AENDERUNGEN.md` nicht – sie liefern den Protokolltext in der Abschlussmeldung, die Projektleitung trägt ihn bei der Abnahme ein.
5. Entscheidungen (bewusst so gelöst / bewusst nicht gemacht) unter „📌 Entscheidungen“ festhalten.
6. **Gestrichen:** Zeile aus der Tabelle in `docs/PAPIERKORB.md` verschieben (Datum, Grund). Punkte im Papierkorb
   nicht wieder vorschlagen; neue Vorschläge vorher gegen Papierkorb und Tabellen auf Doppel prüfen.

## Tests

`python3 -m unittest discover -s tests -t .`

## graphify (Wissensgraph des Codes, eingerichtet von Okuli 08.12.2026 auf Wunsch Dominik)

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- graphify-out/ is not in git (.gitignore, ~27 MB): build it locally with `graphify update .` (AST only, ~10 s, no API cost) when it is missing or stale. Agents use `/usr/local/bin/graphify` (installed system-wide 08.12.2026).
