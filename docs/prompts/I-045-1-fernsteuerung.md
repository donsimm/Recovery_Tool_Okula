# I-045 Abschnitt 1 – Test-Fernsteuerung (Kern: Socket, Status, Automatisierung, VM, Aufträge)

Status: umgesetzt (Commit 68add5f; `job start` offen) – freigegeben 09.12.2026 (Dominik: „lass auch die Test-Fernbedienung machen“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag I-045 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "I-045"`).
Code über den Graphen erschliessen (`graphify outline okula_recovery/ui.py`, `graphify outline okula_recovery/jobs.py`,
`graphify outline okula_recovery/automation.py`, `graphify outline okula_recovery/vm.py`, `graphify callers <Name>`),
dann gezielt lesen – nie ganze grosse Dateien. Eigene Kopie, Branch `agent/I-045-1`; nicht pullen, nicht pushen.
Keine Unteragenten.

## Ziel

Okuli (Projektleiter, Claude) soll Abläufe im **laufenden** Tool ohne Klicks auslösen und das Ergebnis lesen können –
an VMs und am Demo-Gerät, z. B. über Nacht. Die Fernsteuerung ruft **dieselben Methoden** auf wie die Oberfläche
(keine zweite Logik), nur ohne Dialoge; Rückfragen gelten als bestätigt, wenn der Befehl das ausdrücklich sagt.

## Anforderungen

1. **Kanal:** Unix-Socket `~/.local/state/okula-recovery/steuerung.sock` (Ordner 0700, Socket 0600), eine JSON-Zeile je
   Anfrage und Antwort (`{"cmd": "...", ...}` → `{"ok": true, "data": ...}` bzw. `{"ok": false, "error": "..."}`).
   Annahme in einem Hintergrund-Thread, Ausführung im GTK-Hauptthread (`GLib.idle_add` + Warten auf das Ergebnis mit
   Timeout), damit nichts am UI-Thread vorbei passiert. Beim Beenden Socket entfernen; verwaister Socket beim Start
   wird ersetzt. Nur Verbindungen desselben Benutzers (`SO_PEERCRED` prüfen).
2. **Ein/aus:** Einstellung `remote_control` in `config.json`, Standard **aus**; einschalten per Umgebungsvariable
   `OKULA_STEUERUNG=1` beim Start oder Einstellung. Keine Oberfläche nötig ausser einer Zeile in den Einstellungen,
   falls einfach; sonst nur Konfiguration + Hilfe.
3. **Sperre echte Geräte:** Schreibende Befehle nur für VMs (Ordner „Virtuelle Maschinen“) und das Demo-Gerät.
   Echte Geräte nur lesen, ausser `config.json` hat `remote_real_devices: true` (Standard false).
4. **Befehle (Abschnitt 1):**
   - `status` – Version, NAS-Zustand, Geräte (ID, Name, Ordner, verbunden/IP, Automatisierung ein/aus, Phase des
     Countdowns/Laufs), laufende Aufträge (ID, Gerät, Art, Fortschritt, Zustand).
   - `device <id|name>` – Inventar-Kurzform, Automatisierungs-Einstellungen, letzte N Verlaufseinträge.
   - `job <id>` / `jobs` – Zustand, Log-Ende (N Zeilen), Ergebnis.
   - `automation <dev> on|off` (wie das Häkchen „Auto“ inkl. sofortigem Countdown bei verbundenem Gerät, Rückfrage gilt
     als bestätigt nur mit `"confirm": true`), `automation <dev> cancel` (wie Abbrechen im Tool).
   - `vm <dev> start-agent|start|shutdown|poweroff`, `vm <dev> snapshot create <name>|revert <name>|list` – über die
     bestehenden VM-Methoden des Tools.
   - `job start` für: Disk-Image erstellen, Image zurückspielen (mit/ohne „Danach anpassen“), OS installieren
     (Direktinstallation mit Optionen wie im Dialog: ISO, Index, Vorlage „Windows anpassen“, Software), Datei-Backup,
     Backup zurückspielen; `job cancel <id>`. Parameter wie die Dialoge sie heute sammeln; fehlende Pflichtangaben →
     Fehlermeldung mit Liste der erwarteten Felder.
   - `log tail [N]` – Ende des Tool-Protokolls.
5. **Nachvollziehbar:** Jeder schreibende Befehl erscheint im Verlauf des Geräts mit Zusatz „(Fernsteuerung)“ und im
   Tool-Protokoll.
6. **Befehlszeile:** `python3 -m okula_recovery.ctl <cmd> [args] [--json]` – menschenlesbare Ausgabe auf Deutsch,
   `--json` roh; Exit-Code 0/1; Meldung, wenn das Tool nicht läuft oder die Fernsteuerung aus ist.
7. **Tests:** Socket-Server mit gefälschtem Hauptfenster (kein GTK nötig): Rechte, fremder Benutzer abgelehnt (Peercred
   gemockt), Sperre echte Geräte, unbekannter Befehl, Timeout im Hauptthread, `automation on` ohne `confirm` abgelehnt,
   Verlaufseintrag „(Fernsteuerung)“. CLI: Ausgabe und Exit-Codes.
8. **Doku:** Kapitel in `docs/TECHNIK.md` (Protokoll, Befehle, Sicherheit) und kurzer Abschnitt in der Hilfe (F1).

## Grenzen

- Abschnitt 2 (Fenster/Dialoge lesen, Knöpfe auslösen) **nicht** in diesem Auftrag – aber den Server so bauen, dass
  weitere Befehle einfach dazukommen (Tabelle Befehl → Funktion).
- Kein Netzwerkzugriff (nur Unix-Socket), keine Passwörter/Schlüssel in Antworten (BitLocker-Schlüssel, NAS-Passwort,
  Agent-Schlüssel nie ausgeben).
- Bestehendes Verhalten der Oberfläche unverändert. Kein neuer Agent-Stick.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits; ist der Umfang grösser, nach dem Kern (Socket, status, device, automation, vm) aufhören und
      den Rest in der Meldung als „offen“ auflisten.

## Abschluss

1. Commits `I-045 Abschnitt 1: …`, **nur lokal** auf `agent/I-045-1`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Befehle (umgesetzt/offen), Commits, Testergebnis, wie Okuli es am Server einschaltet und ein
   Beispiel je Befehl, 3–6 Zeilen Protokolltext.
