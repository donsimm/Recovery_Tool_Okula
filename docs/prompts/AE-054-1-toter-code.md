# Ä-054 Paket 1 – Toter Code entfernen

Status: umgesetzt (Commits 891fcea, a2af2c2, a81946f) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („alles wie empfohlen“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` (neu: Abschnitt „Sauberer Code“), `docs/PROJEKTLEITUNG.md`,
`docs/REVIEW-2026-12-08.md` (Paket 1, Entscheide unter „Fragen an Dominik“) und die Abschnitte „1. Toter Code“ der
drei Teilberichte in `docs/review-2026-12-08/`. Eigene Kopie, lokaler Branch `agent/AE-054-1`; nicht pullen, nicht pushen.

## Ziel

Ungenutzten Code entfernen – Verhalten des Tools bleibt genau gleich.

## Anforderungen

1. Werkzeuge laufen lassen: `pyflakes3 okula_recovery tests` und `vulture okula_recovery tests --min-confidence 60`.
   Jede Meldung selbst prüfen (grep im ganzen Repo inkl. `tests/`, `packaging/`, `install.sh`, erzeugte Skripte,
   `getattr`/Signale/GTK-Handler-Namen als Text). Nur wirklich ungenutztes entfernen.
2. Die Befunde aus den Teilberichten: A 1.1–1.3, B 1.1–1.14 (inkl. ungenutzte Parameter), C 1.1–1.8, 1.10 und die
   Kleinigkeiten B 3.4, B 5.7, C 1.10 (veraltete `noqa`-Kommentare).
3. **Entscheide Dominik 08.12.:** Agent-Sticks vor B-020 gibt es nicht mehr → Altlast-Zweige B 1.15
   (`wintweaks.py`, `deploy.py`) samt Tests entfernen. Demo-Speicher vor Ä-041 gibt es nicht mehr → C 1.9 entfernen.
4. Code, der nur noch von Tests benutzt wird (z. B. `network.py`-Scan, `folder_color` in `archive`/`oslib`,
   `vm_device`, `normalize_macs`, `software.detect_bytes`): entfernen und die Tests dazu entfernen bzw. auf die
   produktive Funktion umstellen (C T-7). Ausnahme: echte Testhilfen, die bewusst dafür da sind (im Docstring vermerkt).
5. `pyflakes3`-Meldungen beheben, soweit sie toten Code/ungenutzte Importe/f-Strings ohne Platzhalter betreffen.
   Reine Typ-Hinweise in Anführungszeichen (`"jobs.Job"` in `usbjobs.py`) mit `TYPE_CHECKING`-Import lösen.

## Nicht Teil dieses Auftrags

- Keine Kommentare umschreiben (Paket 2), keine Umbenennungen, keine Konstanten, keine Umbauten.
- `help_window.py` nicht anfassen (dort läuft parallel Paket 3).

## Hinweise

- Agent-Stick betroffen? Nur wenn Code entfernt wird, der auf den Stick kommt (`network.py`, `agent.py`, `deploy.py` …)
  – in der Abschlussmeldung sagen, ob ein neuer Stick nötig ist (Verhalten gleich → nicht zwingend).

## Abnahmekriterien

- [ ] `pyflakes3 okula_recovery tests` ohne Meldungen zu ungenutzten Namen/Importen; vulture-Liste vorher/nachher in
      der Abschlussmeldung (verbleibende Meldungen mit Begründung, warum nicht tot)
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`
- [ ] `docs/AENDERUNGEN.md`: Protokoll „Ä-054 Paket 1 – toter Code“ (Datum des Commits), Ä-054 bleibt offen;
      „Als Nächstes“ nicht anfassen. `docs/REVIEW-2026-12-08.md`: Paket 1 als erledigt markieren.

## Abschluss

1. Zwei bis drei Commits (`Ä-054: toter Code – Werkzeugbefunde`, `Ä-054: Altlast alte Agent-Sticks und Demo`,
   `Ä-054: Tests zu entferntem Code`), **nur lokal** auf `agent/AE-054-1`. Nur eigene Dateien committen.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: was entfernt wurde (Anzahl Zeilen), Commits, Tests, Agent-Stick ja/nein, offene Punkte.
