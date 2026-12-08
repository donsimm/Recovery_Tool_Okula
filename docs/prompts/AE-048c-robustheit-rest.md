# Ä-048 (Teil 3) – Rest: Software-Bibliothek während Übertragung, NAS-Zugriffe im Hauptthread

Status: umgesetzt (Commits db2f183 und Folgecommit „Ä-048: NAS-Zugriffe Automatisierung und Ordner senden im
Hintergrund“) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12.

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, Eintrag Ä-048 in `docs/AENDERUNGEN.md`, im Protokoll
B-026 und „Ä-048 Teil 2“ (Muster `okula_recovery/hintergrund.py`). Eigene Kopie, lokaler Branch `agent/AE-048c`;
nicht pullen, nicht pushen. Kein Bildschirm – Logik ohne GTK testen.

## Ziel

Letzte offene Punkte von Ä-048, danach ist der Sammelpunkt erledigt.

## Anforderungen

1. **Software-Bibliothek:** Ein Programm (Eintrag der Software-Bibliothek, auch Office aus I-042), das ein laufender
   Auftrag gerade überträgt oder installiert, lässt sich nicht löschen, umbenennen oder ersetzen. Gleiches Muster wie
   B-026 bei Images (`Job.source` o. ä.): Meldung „Wird gerade von <Auftrag> auf <Gerät> verwendet“. Gilt für alle
   Wege (Kontextmenü, Ziehen, Laden/Ersetzen).
2. **`automation.problems()` in `Engine.consider`:** NAS-Zugriffe (Image vorhanden, Master-Markierung) nicht im
   GTK-Hauptthread – im Hintergrund prüfen oder aus dem zwischengespeicherten Scan lesen; ein hängendes NAS verzögert
   die Automatisierung, blockiert aber nie das Fenster.
3. **Dialog „Ordner senden“:** Auflisten der Ordner auf dem NAS im Hintergrund (`run_async`/`hintergrund.py`),
   Anzeige „wird gelesen …“, Fehler als Meldung.

## Nicht Teil dieses Auftrags

- Geräte-Zuordnung `devices.py` (läuft parallel als B-033). Kein Umbau von `ui.py`, keine neuen Funktionen.

## Hinweise zum Code

- `okula_recovery/software.py`, `software_ui.py`, `jobs.py`, `automation.py`, `automation_tab.py`/`ui.py`
  (Ordner senden), `hintergrund.py`. Agent-Stick: nein.

## Abnahmekriterien

- [ ] Tests ohne GTK: Löschen/Umbenennen/Ersetzen eines verwendeten Programms abgelehnt, nach Auftragsende erlaubt;
      `consider` ruft keine NAS-Funktion im aufrufenden Thread (Ersatzobjekt); Auflisten im Hintergrund.
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`; Hilfe (F1) bei sichtbarer Änderung, `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: Protokoll „Ä-048 Teil 3“ (08.12.2026); ist damit alles erledigt, Ä-048 aus der Tabelle
      entfernen und Kurzübersicht zählen; „Als Nächstes“ nicht anfassen. `docs/TESTS.md` Abschnitt „Ä-048 Teil 3“.

## Abschluss

1. Commits `Ä-048: Software-Bibliothek während Übertragung schützen`, `Ä-048: NAS-Zugriffe Automatisierung und
   Ordner senden im Hintergrund`, **nur lokal** auf `agent/AE-048c`. Nur eigene Dateien committen.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: je Punkt erledigt/abweichend, Commits, Tests, offene Punkte.
