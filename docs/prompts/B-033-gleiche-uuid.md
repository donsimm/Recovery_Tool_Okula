# B-033 – Baugleiche Geräte mit gleicher Werks-UUID nicht still zusammenführen

Status: umgesetzt (Commit bd7e948) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12.

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, die Einträge B-033 in `docs/AENDERUNGEN.md` sowie im
Protokoll B-001 und „Ä-048 Teil 2“ (08.12.2026, MAC-Abgleich `automation.mac_mismatch`).
Eigene Kopie, lokaler Branch `agent/B-033`; nicht pullen, nicht pushen. Kein Bildschirm – Logik ohne GTK testen.

## Ziel

Zwei baugleiche Geräte (Okulas Mietgeräte) können ab Werk dieselbe SMBIOS-UUID tragen. Schliesst man Gerät B an,
während A offline ist, darf das Tool B **nicht still** mit A zusammenführen – sonst steht Bs MAC bei A, und beim
nächsten Anschliessen läuft die Automatisierung von A (Disk löschen, Master von A) auf B. Kein Datenverlust durch
Verwechslung, auch nicht beim zweiten oder dritten Anschliessen.

## Anforderungen

1. Ursache in `devices.DeviceStore.match`/`register`/`identity` (inkl. `ambiguous`, `_split`) nachvollziehen und in der
   Abschlussmeldung beschreiben: wann gilt ein Beacon heute als „dasselbe Gerät“?
2. Gleiche UUID bzw. Agent-ID, aber **echte MAC und Disk-Seriennummern passen nicht** zum vorhandenen Gerät → nicht
   zusammenführen. Stattdessen ein eigener Eintrag (wie bei gleichzeitig verbundenen Geräten), Name z. B.
   „CompactPlayer 1 (2)“, Verlauf „Erfasst – gleiche Kennung ab Werk wie <A>, eigener Eintrag“; die UUID gilt danach
   als mehrdeutig (`ambiguous`), Zuordnung nur noch über MAC/Disk-Seriennummern.
3. Gleiche UUID, MAC unbekannt, aber Disk-Seriennummer passt (z. B. anderer USB-Netzwerkadapter) → dasselbe Gerät,
   MAC ergänzen (heutiges Verhalten). Keine Seriennummer und keine MAC passt → wie 2.
4. Automatisierung: `mac_mismatch` bleibt als zweite Sicherung. Prüfen, dass mit 2./3. beim wiederholten Anschliessen
   von B nie die Automatisierung von A startet (Test mit drei Anschlüssen B, A, B).
5. Bestehende Fehlzusammenführungen in vorhandenen Daten: nichts automatisch ändern; ein Gerät mit mehreren MACs
   verschiedener Hersteller-Bereiche **nicht** raten. Nur neue Fälle verhindern.
6. Oberfläche nur, wenn nötig (Hinweis in der Statuszeile genügt); keine neuen Dialoge ohne Not.

## Nicht Teil dieses Auftrags

- Andere Ä-048-Reste (läuft parallel als Agent AE-048c: Software-Bibliothek, `automation.problems`, „Ordner senden“).
  `automation.py` nur anfassen, wenn für 4. zwingend.
- Kein Umbau von `ui.py`.

## Hinweise zum Code

- `okula_recovery/devices.py` (`match`, `register`, `identity`, `_split`), Aufrufer in `ui.py` (Inventar-Abruf),
  `automation.py` (`mac_mismatch`). Tests: vorhandene B-001-Tests erweitern.
- Agent betroffen (neuer Agent-Stick nötig)? nein.

## Abnahmekriterien

- [ ] Tests: B mit gleicher UUID, andere MAC/Disks → eigener Eintrag; dasselbe Gerät mit neuem USB-Adapter und gleicher
      Disk → derselbe Eintrag; Folge B, A, B → nie Automatisierung von A auf B; VMs (`register_vm`) unverändert.
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`
- [ ] Hilfe (F1) bei sichtbarer Änderung (Kapitel zu Geräten), `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: B-033 ins Protokoll (08.12.2026), aus der Tabelle entfernen, Kurzübersicht zählen,
      „Als Nächstes“ nicht anfassen; `docs/TESTS.md` Abschnitt „B-033“; `docs/TECHNIK.md` Geräte-Zuordnung

## Abschluss

1. Commit `B-033: gleiche Werks-UUID nicht still zusammenführen`, **nur lokal** auf `agent/B-033`. Nur eigene Dateien
   committen (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Ursache, Änderungen, Commits, Tests, offene Punkte.
