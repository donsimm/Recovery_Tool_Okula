# I-048 – Windows anpassen: Laufwerksbuchstaben nach Volume-Bezeichnung

Status: freigegeben 10.12.2026 (Dominik: „ja, beides gleich bauen“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Eintrag I-048 in `docs/AENDERUNGEN.md` (`grep -n "I-048"`). Code über den Graphen:
`graphify outline okula_recovery/wintweaks.py` (Option, OPTIONS, build_script, Vorlagen), `WindowsTweakDialog` in
`automation_tab.py`, wie Optionen mit Zusatzwerten gespeichert werden (Vorlagen, Automatisierung `tweak`). Eigene Kopie,
Branch `agent/I-048`; nicht pullen, nicht pushen. Keine Unteragenten. **Parallel arbeitet ein Agent an I-047
(Disk-Zielauswahl in Dialogen, `devices.py`, `automation.py`) – dort nur das Nötigste ändern.**

## Ziel

Neue Option in „Windows anpassen“: **Laufwerksbuchstaben zuordnen** mit einer Liste `Bezeichnung=Buchstabe`
(z. B. `Content=D`). Nach einem Image eines anderen Stands (alte Partition im Image) bekommt das Volume wieder den
richtigen Buchstaben.

## Anforderungen

1. Option im Bereich „Betrieb“ (o. ä.) mit Eingabefeld (eine oder mehrere Zeilen `Bezeichnung=Buchstabe`, Prüfung:
   Buchstabe D–Z, Bezeichnung nicht leer, keine doppelten Buchstaben). Gespeichert in Vorlage und Automatisierung wie
   die übrigen Optionen; alte Vorlagen ohne Wert → Option aus.
2. PowerShell-Schritt im Skript (läuft wie die anderen Optionen als SYSTEM): je Eintrag Volume mit genau dieser
   Bezeichnung suchen (`Get-Volume -FileSystemLabel`); keins oder mehrere → Hinweis im Protokoll, weiter. Hat es schon
   den Buchstaben → nichts tun. Ist der Buchstabe durch ein **vorhandenes** anderes Volume belegt (USB-Stick, DVD) →
   diesem den nächsten freien Buchstaben geben. Ist er nur durch einen **verwaisten** Eintrag in
   `HKLM\SYSTEM\MountedDevices` (`\DosDevices\D:` ohne vorhandenes Volume) reserviert → diesen Eintrag entfernen.
   Dann `Set-Partition -NewDriveLetter`. Jeder Schritt mit Zeile im bestehenden Protokoll (`Invoke-OkulaStep`).
3. Funktioniert bei Direktinstallation, Zurückspielen mit „Danach anpassen“, Automatisierung und „Windows anpassen“ von
   Hand (überall, wo das Skript läuft).
4. Tests: Eingabeprüfung, Speicherung/Laden (alte Vorlage), erzeugtes Skript enthält die Schritte mit korrekt
   maskierten Werten (Bezeichnung mit Leer- und Sonderzeichen, Anführungszeichen), kein Eintrag → kein Schritt.
5. Hilfe (F1) und `docs/TECHNIK.md` (Tabelle der Optionen): eine Zeile mit Beispiel `Content=D`.

## Grenzen

- Nur Buchstaben zuordnen – keine Formatierung, keine Partitionen anlegen. Kein neuer Agent-Stick.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits

## Abschluss

1. Commits `I-048: …`, **nur lokal** auf `agent/I-048`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am XI-M2 (`Content=D`), 3–6 Zeilen Protokolltext.
