# Ä-054 Paket 3 – Hilfetexte in eine eigene Datei

Status: umgesetzt (Commit 13b7979) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („alles wie empfohlen“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, `docs/REVIEW-2026-12-08.md` (Paket 3) und
`docs/review-2026-12-08/A-oberflaeche.md` Befund 7.5 und 3.6. Eigene Kopie, lokaler Branch `agent/AE-054-3`;
nicht pullen, nicht pushen.

## Ziel

`help_window.py` (1942 Zeilen, davon ~1850 Hilfetext) trennen: Texte als reine Daten in `okula_recovery/help_text.py`
(`CHAPTERS`), das Fenster in `help_window.py` (~80 Zeilen). Inhalt und Verhalten der Hilfe bleiben genau gleich.

## Anforderungen

1. `CHAPTERS` unverändert (Zeichen für Zeichen) nach `help_text.py` verschieben. `help_window.py` importiert es;
   `from okula_recovery.help_window import CHAPTERS` funktioniert weiter (Re-Export), damit `tests/test_help.py`,
   `helpsearch.py` und andere Aufrufer unverändert laufen. Danach Aufrufer, wo sinnvoll, direkt auf `help_text` umstellen.
2. Befund A 3.6 (doppeltes `set_line_wrap`) mitnehmen.
3. `CLAUDE.md`, Abschnitt „Hilfe mitführen“: Pfad auf `okula_recovery/help_text.py` anpassen; ebenso Verweise in
   `docs/PROJEKTLEITUNG.md` und `docs/prompts/VORLAGE.md` (nur den Pfad).
4. Prüfen, ob `install.sh`/`packaging/` Dateien einzeln aufzählen – dann `help_text.py` ergänzen.

## Nicht Teil dieses Auftrags

- Keine Hilfetexte umschreiben. Keine anderen Dateien ausser den genannten (parallel läuft Paket 1 „toter Code“).

## Abnahmekriterien

- [ ] Test, dass der Inhalt gleich bleibt (z. B. Anzahl Kapitel und Prüfsumme der Texte gegen den Stand vorher im Test
      festhalten ist nicht nötig – es genügt `tests/test_help.py` grün und ein `git diff --stat`, das reine Verschiebung zeigt)
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; `pyflakes3 okula_recovery/help_window.py okula_recovery/help_text.py` ohne Meldung
- [ ] `docs/AENDERUNGEN.md`: Protokoll „Ä-054 Paket 3 – Hilfetexte“; `docs/REVIEW-2026-12-08.md` Paket 3 erledigt

## Abschluss

1. Ein Commit `Ä-054: Hilfetexte nach help_text.py`, **nur lokal** auf `agent/AE-054-3`. Nur eigene Dateien committen.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderungen, Commit, Tests, offene Punkte.
