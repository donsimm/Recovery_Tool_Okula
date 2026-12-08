# B-032 – Fenster friert beim Netzwerkstart-Vorbereiten ein; Absturz- und Hänger-Protokoll

Status: umgesetzt (Commit bfa3c6b Teil A; Teil B im direkt folgenden Commit „B-032: Hauptthread beim Netzwerkstart frei halten“) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („zuerst alle jetzigen Funktionen stabil“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, den Eintrag B-032 in `docs/AENDERUNGEN.md`.
Gearbeitet wird in der eigenen Kopie, in der der Agent gestartet wurde (lokaler Branch `agent/B-032`); nicht pullen,
nicht pushen. Es gibt keinen Bildschirm: GTK-Fenster lassen sich nicht öffnen. Ursachen darum aus dem Code
herleiten und mit Tests ohne Fenster belegen.

## Ziel

Während *Extras → Netzwerkstart …* „Vorbereiten“ läuft (Debian-Live-ISO entpacken, initrd bauen – einige Minuten),
bleibt das Hauptfenster bedienbar. Dominik arbeitet mit zwei Laptops per VNC am selben Bildschirm (`:0`, dasselbe
Tool); heute friert das Fenster ein und das Tool wird neu gestartet. Künftig hinterlässt jeder Absturz und jeder
längere Hänger einen Eintrag in einer Protokolldatei, damit Fehler gemessen statt geraten werden.

## Entscheide

- Stabilität vor neuen Funktionen (Dominik 08.12.).
- Erst Teil A (Protokoll), dann Teil B (Ursache beheben) – Teil A hilft auch bei künftigen Hängern.

## Anforderungen

### Teil A – Absturz- und Hänger-Protokoll (eigener Commit)

1. Beim Start des Tools (`ui.main`): `faulthandler` auf eine Datei
   `~/.local/state/okula-recovery/absturz.log` (Ordner anlegen; bei sudo der Home von `SUDO_USER` wie in
   `projekt.user_home`, Besitz entsprechend). Ausserdem `sys.excepthook` und `threading.excepthook`: Traceback mit
   Zeitstempel, Version und Threadname in dieselbe Datei (Ausnahmen in GTK-Rückrufen landen bei `sys.excepthook`).
2. **Hänger-Wächter:** Die Hauptschleife meldet sich regelmässig (z. B. `GLib.timeout_add` 1 s). Ein
   Hintergrund-Thread prüft: ist sie länger als 10 s still, schreibt er einmal je Hänger die Stacks aller Threads
   (`faulthandler.dump_traceback(all_threads=True)` bzw. `sys._current_frames`) mit Zeitstempel und Dauer ins
   Protokoll; ein Eintrag „Hauptschleife wieder frei nach N s“, sobald sie weiterläuft.
3. Datei klein halten: ab 1 MB auf `absturz.log.1` umbenennen (eine Generation).
4. Keine Wirkung auf das normale Verhalten; Fehler beim Schreiben des Protokolls nie nach aussen tragen.
5. Hilfe (F1): kurzer Abschnitt im passenden Kapitel (z. B. Fehlersuche), wo die Datei liegt und dass Okuli sie
   bei Hängern braucht.

### Teil B – Einfrieren beim Netzwerkstart beheben (eigener Commit)

1. Ursache finden: alles, was während „Vorbereiten“ im GTK-Hauptthread läuft. Kandidaten (ungemessen, selbst prüfen):
   - `stick_dialog.run_helper`: pro Ausgabezeile des Root-Helfers ein `GLib.idle_add` (PROGRESS und Logzeilen) –
     bei vielen Zeilen (xorriso, cpio) wird die Hauptschleife geflutet. Lösung z. B.: Fortschritt höchstens ~10× pro
     Sekunde weitergeben (letzter Wert gewinnt), Logzeilen gesammelt in einem Rückruf.
   - `pxe_dialog.update` (`pxe.read_state`, `pxe.is_active` – Prozessaufrufe?) und `main.netboot_changed`.
   - Periodische Abfragen in `ui.py` im Hauptthread: `refresh_nas_status` (NAS über CIFS, kann bei hoher
     Plattenlast blockieren), `vm_poll` (virsh), `_expire_agents`. Was blockieren kann, in einen Thread verlegen
     und das Ergebnis per `GLib.idle_add` übernehmen; nie zwei gleiche Abfragen gleichzeitig.
   - `pxe.prepare` selbst läuft im Root-Helfer (eigener Prozess) – prüfen, ob irgendetwas davon doch im Tool läuft.
2. Die gefundenen Stellen so ändern, dass der Hauptthread nie länger als ~100 ms blockiert. Die Drosselung in
   `run_helper` kommt allen Aufrufern zugute (USB-Vorgänge, Agent-Stick) – deren Verhalten (DONE/ERROR, Abbrechen,
   `keep_stdin`) bleibt gleich.
3. In der Abschlussmeldung begründen, welche Stelle(n) die Ursache sind und welche nur vorsorglich geändert wurden.

## Nicht Teil dieses Auftrags

- Kein Webinterface/Mehrbenutzer-Betrieb (I-004); kein Umbau von `ui.py` (Ä-049); keine neuen Funktionen.
- `pxe.prepare` inhaltlich nicht ändern, ausser es ist nachweislich Teil der Ursache.

## Hinweise zum Code

- `okula_recovery/stick_dialog.py:96` `run_helper`, `okula_recovery/pxe_dialog.py` (`_run`, `prepare`, `update`),
  `okula_recovery/ui.py:205–220` (Timer), `ui.main`.
- Agent betroffen (neuer Agent-Stick nötig)? nein.

## Abnahmekriterien

- [ ] Teil A: Tests ohne GTK – Protokoll schreibt Traceback bei Ausnahme im Thread; Wächter meldet einen künstlich
      blockierten „Hauptschleifen“-Takt (Wächter-Logik ohne GTK testbar halten); Rotation ab 1 MB.
- [ ] Teil B: Test für die Drosselung in `run_helper` (z. B. 10 000 PROGRESS-Zeilen → wenige Rückrufe, letzter Wert
      kommt an, DONE/ERROR unverändert).
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`
- [ ] Hilfe (F1) angepasst, `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: B-032 ins „✅ Erledigt“-Protokoll (08.12.2026), aus der Bug-Tabelle entfernen,
      Kurzübersicht zählen; „Als Nächstes“ nicht anfassen
- [ ] `docs/TESTS.md`: Abschnitt „B-032“ unter „Offen“: mit zwei VNC-Sitzungen Netzwerkstart vorbereiten, Fenster
      bleibt bedienbar; `absturz.log` vorhanden; Hänger erzeugt Eintrag
- [ ] `docs/TECHNIK.md`: Abschnitt Absturz-/Hänger-Protokoll

## Abschluss

1. Zwei Commits `B-032: Absturz- und Hänger-Protokoll` und `B-032: Hauptthread beim Netzwerkstart frei halten`
   (Doku im passenden Commit), **nur lokal** auf `agent/B-032` – nicht pushen. **Nur eigene Dateien committen**
   (`git add <Pfade>`, nie `git add -A`/`.`).
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen.
3. Abschlussmeldung: Ursache mit Begründung, Änderungen, Commits, Testergebnis, Schritte für den Server
   (`git pull && sudo ./install.sh`, Tool neu starten), offene Punkte.
