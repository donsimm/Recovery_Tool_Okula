# B-034 – Wackeltest `test_b_without_real_beacon_mac`

Status: umgesetzt (Commit 885091d) · erstellt 09.12.2026 von der Projektleitung · Freigabe: Okuli (Testfehler, Verhalten unverändert)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“). Vor dem Start lesen:
`CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, im Protokoll von `docs/AENDERUNGEN.md` B-033 und „Ä-048 Teil 3“ (Phase
„checking“ vor dem Countdown). Eigene Kopie, Branch `agent/B-034`; nicht pullen, nicht pushen.

## Ziel

`tests/test_erkennung.py` `SameFactoryIdSequenceTest.test_b_without_real_beacon_mac` schlägt im vollen Testlauf
gelegentlich fehl (`cancelled == [True]` nie erfüllt), einzeln läuft er durch. Vermutung Okuli: Seit Ä-048 Teil 3
prüft die Automatisierung zuerst im Hintergrund das NAS (Phase „checking“); wird die vorläufige Zuordnung schon in
dieser Phase zurückgenommen, startet der Countdown nie – richtiges Verhalten, aber der Test erwartet den Countdown.

## Anforderungen

1. Ursache bestätigen (Ablauf lesen, Test unter Last mehrfach laufen lassen, z. B. 20× in Schleife via
   `python3 -m unittest tests.test_erkennung` parallel zu einem zweiten Testlauf).
2. Test so ändern, dass er das **Sicherheitsziel** prüft, nicht die Zeitfolge: Gerät B bekommt einen eigenen
   Eintrag, die Automatisierung von A startet nie (kein Lauf über „countdown“ hinaus, Countdown – falls angelaufen –
   abgebrochen, Lauf von A am Ende `cancelled` oder nicht vorhanden). Keine festen Wartezeiten.
3. Ist die Ursache doch ein Fehler im Code (nicht nur im Test), **nicht** selbst beheben, sondern in der
   Abschlussmeldung genau beschreiben.
4. Andere Tests in `test_erkennung.py`/`test_automation_nas.py` auf dasselbe Muster prüfen und gleich behandeln.

## Abnahmekriterien

- [ ] Test 30× hintereinander grün, auch unter Last; ganze Suite grün: `python3 -m unittest discover -s tests -t .`
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] `docs/AENDERUNGEN.md`: B-034 ins Protokoll (09.12.2026)

## Abschluss

1. Commit `B-034: Wackeltest Erkennung robust`, **nur lokal** auf `agent/B-034`. Nur eigene Dateien committen.
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Ursache, Änderung, Testläufe, offene Punkte.
