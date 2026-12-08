# Ä-048 (Teil 2) – Robustheit Tool und Oberfläche

Status: umgesetzt (Commits f09657d, 92403c9, 1489880) · erstellt 08.12.2026 von der Projektleitung · Freigabe: Dominik 08.12. („starte parallel auch Ä-048“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, `docs/PROJEKTLEITUNG.md`, den Eintrag Ä-048 in `docs/AENDERUNGEN.md`, den
Protokoll-Eintrag B-032 (08.12.2026) und in `docs/REVIEW-2026-11-25.md` die Abschnitte **R-ui** und **R-client**.
Gearbeitet wird in der eigenen Kopie (lokaler Branch `agent/AE-048b`); nicht pullen, nicht pushen. Zeilennummern im
Review stammen vom 25.11. und haben sich verschoben. Es gibt keinen Bildschirm – GTK-Fenster nicht öffnen, Logik
ohne GTK testbar halten.

## Ziel

Stabilität vor neuen Funktionen (Entscheid Dominik 08.12.). Das Tool friert nicht ein, wenn das NAS hängt, zeigt
keine veralteten Listen und lässt sich von fremden Geräten im LAN nicht stören. Teil 1 (Agent und Windows-Skripte)
läuft parallel in einem anderen Agenten.

## Anforderungen

### Abschnitt A – Hauptthread und NAS (Commit 1)
1. **R-ui 2:** Mount-Zustand des NAS einmal pro `refresh_nas_status` im Hintergrund ermitteln und zwischenspeichern;
   `_nas_root()` liest nur noch diesen Wert (kein `os.path.ismount` im Hauptthread). Die übrigen Dateizugriffe aus dem
   Befund (`nas.is_master`, `is_demo_image`, `_check_history`, `image_source_device`) mit `run_async` auslagern oder
   aus Zwischenspeichern lesen. Muster wie `pxestatus.NetbootStatus` (B-032) wiederverwenden, wo es passt.
2. **R-ui 4:** `refresh_images`, `open_folder`, `_on_folder`: Laufnummer mitgeben, ältere Ergebnisse verwerfen.
3. **R-ui 3:** `distribute.ensure` in „Ordner senden“ mit Fehlerschutz (`OSError` → `confirm_error`).

### Abschnitt B – Kleines in der Oberfläche (Commit 2)
4. **R-ui 5** (`wake_device`: erst senden, dann vormerken), **R-ui 6** (vor `execve` Demo-Gerät beenden),
   **R-ui 7** (`GLib.filename_from_uri` mit `try/except GLib.Error`, `Gtk.drag_finish` immer aufrufen),
   **R-ui 8** (toten Reboot-Zweig in `vm_power` entfernen, Durchreicher `windows_disk`, `getattr(self, "_image_tree")`).
5. Startdialog bei kaputter Schlüsseldatei (früher `ui.py:135`): verständliche Meldung statt Absturz/stiller neuer
   Schlüssel; Verlauf von Hand gestarteter Aufträge (früher `ui.py:4202`): Fehler nicht als „abgebrochen“ überdecken
   (wie B-028 / R-client 10 für die Automatisierung).

### Abschnitt C – Geräte-Erkennung (Commit 3)
6. **R-client 6:** Neue Geräte nur nach erfolgreichem Inventar-Abruf per PSK anlegen, nicht aus dem Beacon-Fallback;
   Obergrenze für Beacons je IP und Zeit und für `agents`; `control`-Port nur 1024–65535.
7. **R-client 3:** Vor dem Löschen in der Automatisierung die MAC des Agents mit der des Geräts abgleichen; mehrere
   gleiche Treffer in `find_disk` als Fehler werten. Zuerst prüfen, ob das heute schon abgefangen ist (B-001-Fall);
   wenn ja, nur Test ergänzen und in der Abschlussmeldung belegen.

## Nicht Teil dieses Auftrags

- **Nicht anfassen:** `agent.py`, `deploy.py`, `wininstall.py`, `wire.py`, `wintweaks.py`, `winsetup.py`,
  `software.py`, `software_ui.py` – dort arbeitet parallel Teil 1. Der Punkt „Software-Bibliothek: Programme löschbar,
  während ein Auftrag sie überträgt“ bleibt offen (folgt nach Teil 1).
- Kein Umbau/Aufteilen von `ui.py` (Ä-049, kommt mit Ä-054); keine neuen Funktionen.

## Hinweise zum Code

- `okula_recovery/ui.py`, `discovery.py`, `automation.py`, `agentclient.py` (nur falls für R-client 3/6 nötig),
  `pxestatus.py` als Muster.
- Agent betroffen (neuer Agent-Stick nötig)? nein.

## Abnahmekriterien

- [ ] Tests ohne GTK: Zwischenspeicher NAS-Zustand, Laufnummer verwirft altes Ergebnis, Beacon-Fallback legt kein
      Gerät an, Obergrenzen, Port-Bereich, MAC-Abgleich.
- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .`
- [ ] Hilfe (F1) nur bei sichtbarer Änderung; `tests/test_help.py` grün
- [ ] `docs/AENDERUNGEN.md`: Protokoll-Eintrag „Ä-048 Teil 2“ unter 08.12.2026; in der Ä-048-Zeile die erledigten
      Punkte streichen (Rest bleibt offen); Kurzübersicht nur bei Änderung der Zahlen; „Als Nächstes“ nicht anfassen
- [ ] `docs/TESTS.md`: Abschnitt „Ä-048 Teil 2“ unter „Offen“ (z. B. NAS-Kabel ziehen → Fenster bleibt bedienbar)
- [ ] `docs/REVIEW-2026-11-25.md`: erledigte Befunde mit „✔ 08.12. Ä-048“ markieren

## Abschluss

1. Drei Commits `Ä-048: NAS-Zugriffe aus dem Hauptthread (R-ui)`, `Ä-048: Kleines in der Oberfläche`,
   `Ä-048: Geräte-Erkennung absichern (R-client)`, **nur lokal** auf `agent/AE-048b` – nicht pushen.
   **Nur eigene Dateien committen** (`git add <Pfade>`, nie `git add -A`/`.`).
2. In dieser Datei oben `Status: umgesetzt (Commit <hash>)` setzen.
3. Abschlussmeldung: je Punkt erledigt/abweichend (mit Begründung), Commits, Testergebnis, Schritte für den Server,
   offene Punkte.
