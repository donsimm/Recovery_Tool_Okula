# Ä-047 – „Sperrbildschirm aus“ in die Vorlage Clean

Status: umgesetzt (Commit edbb0b6) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („mach“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, Eintrag Ä-047 in `docs/AENDERUNGEN.md`.
Eigene Kopie, lokaler Branch `agent/AE-047`; nicht pullen, nicht pushen.

## Ziel

Die Vorlage „Clean“ (Windows ohne Werbung) schaltet auch den Sperrbildschirm aus (Windows Spotlight zeigt dort
Werbung und Tipps). Heute fehlt `lockscreen_off` (`wintweaks.LOCKSCREEN`) in `TEMPLATES["Clean"]`.

## Anforderungen

1. `LOCKSCREEN` in `TEMPLATES["Clean"]` (`okula_recovery/wintweaks.py:659`) aufnehmen.
2. Gespeicherte Auswahlen: Wer bisher „Clean“ unverändert gewählt hatte, soll nach dem Update nicht plötzlich
   „Clean (geändert)“ sehen. Prüfen, wie die Erkennung „Clean (geändert)“ arbeitet (Vorlage gespeichert als
   `{"template": "Clean", "keys": [...]}`), und so lösen, dass eine unveränderte alte Clean-Auswahl als „Clean“ gilt
   und künftig `lockscreen_off` enthält. Bewusst geänderte Auswahlen bleiben, wie sie sind. Vorgehen begründen.
3. Hinweis aus B-022/B-023 beachten: Bei Windows Home wirkt der Sperrbildschirm-Baustein evtl. nicht – vorhandene
   „Hinweis: “-Zeile genügt, nichts Neues.

## Nicht Teil dieses Auftrags

- Keine anderen Bausteine oder Vorlagen ändern. Keine Oberfläche ausser Beschriftungen, falls eine Vorlagenbeschreibung
  die Bausteine aufzählt.

## Hinweise zum Code

- `okula_recovery/wintweaks.py` (`TEMPLATES`, `EMBED_DEFAULT`, Erkennung der Vorlage), Aufrufer in
  `automation_tab.py`/`os_dialogs.py`; Tests zu Vorlagen. Agent-Stick: nein.

## Abnahmekriterien

- [ ] Tests: Clean enthält `lockscreen_off`; alte unveränderte Clean-Auswahl gilt als „Clean“; geänderte bleibt „geändert“.
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; Hilfe (F1) „Windows anpassen“ nennt den
      Sperrbildschirm bei Clean, `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: Ä-047 ins Protokoll (08.12.2026), aus der Tabelle entfernen, Kurzübersicht zählen,
      „Als Nächstes“ nicht anfassen; `docs/TESTS.md` Abschnitt „Ä-047“ (VM: Direktinstallation mit Clean → kein
      Spotlight auf dem Sperrbildschirm)

## Abschluss

1. Commit `Ä-047: Sperrbildschirm aus in der Vorlage Clean`, **nur lokal** auf `agent/AE-047`. Nur eigene Dateien
   committen (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderungen, Commits, Tests, offene Punkte.
