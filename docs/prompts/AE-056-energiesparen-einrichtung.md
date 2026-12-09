# Ä-056 – Direktinstallation: Energiesparen während der Einrichtung aus

Status: freigegeben 09.12.2026 (Dominik: „ja, starte beides“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag Ä-056 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "Ä-056"`).
Code über den Graphen (`graphify outline okula_recovery/deploy.py`, `graphify outline okula_recovery/wintweaks.py`,
`graphify callers <Name der unattend-Erzeugung>`), dann gezielt lesen; in `docs/TECHNIK.md` nur per Grep
(„specialize“, „SetupComplete“, „FirstLogon“, „power_never“). Eigene Kopie, Branch `agent/AE-056`; nicht pullen,
nicht pushen. Keine Unteragenten.

## Befund

HP ProBook 4 G1i 09.12.: Während der unbeaufsichtigten Windows-Direktinstallation ging der Bildschirm in den
Energiesparmodus, das Gerät wachte nicht mehr auf (schwarz, nicht im Netz). Nach einem BIOS-Update war es weg –
aber andere Geräte können denselben Fehler haben, und die Installation soll nie daran hängen bleiben.

## Ziel

Zwischen dem ersten Start nach dem Kopieren und dem Ende der Einrichtung schalten Bildschirm und Standby nie ab.
Danach gelten wieder die Werte von vorher – ausser die Vorlage setzt „Bildschirm und Standby nie“ (`power_never`).

## Anforderungen

1. So früh wie möglich in der Einrichtung (specialize-Befehl bzw. erster Befehl, den das Tool schon einsetzt –
   bestehenden Mechanismus nutzen, keinen neuen Pass erfinden): die aktuellen Werte von monitor- und standby-timeout
   (AC und DC) des aktiven Plans merken (Datei im bestehenden Okula-Arbeitsordner auf C:), dann alle vier auf 0.
2. Am Ende der Einrichtung (dort, wo das Tool heute aufräumt bzw. „Windows anpassen“ ausführt) die gemerkten Werte
   zurücksetzen – **vor** den Optionen von „Windows anpassen“, damit `power_never` oder ein anderer Energieplan
   danach gewinnt. Fehlt die Datei: nichts tun. Fehler dabei dürfen die Einrichtung nicht abbrechen (nur ins
   bestehende Okula-Protokoll schreiben).
3. Gilt überall, wo dieselbe Einrichtung läuft (Direktinstallation; falls „Danach anpassen“ nach Image-Restore
   denselben Weg nutzt, dort auch – in der Abschlussmeldung nennen, wo es greift).
4. Beachte B-013 (SetupComplete.cmd läuft bei OEM-Schlüssel nicht): Zurücksetzen nicht allein an SetupComplete hängen,
   wenn das Tool für das Aufräumen schon einen anderen Weg hat – den gleichen nehmen.
5. Tests: erzeugte unattend/Skripte enthalten Setzen auf 0 und Zurücksetzen in der richtigen Reihenfolge
   (Zurücksetzen vor den Tweaks), ohne `power_never` und mit; bestehende Tests der unattend-Erzeugung grün.
6. Hilfe (F1) bzw. `docs/TECHNIK.md`: je ein Satz, falls dort der Ablauf der Einrichtung beschrieben ist.

## Nicht Teil dieses Auftrags

- Keine anderen Energie-Einstellungen, kein Ändern von `power_never` selbst, keine Oberfläche.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] In der Meldung: Braucht es einen neuen Agent-Stick?

## Abschluss

1. Ein bis zwei Commits `Ä-056: …`, **nur lokal** auf `agent/AE-056`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderung, wo es greift, Commits, Testergebnis, Prüfschritt an der VM, 3–6 Zeilen Protokolltext.
