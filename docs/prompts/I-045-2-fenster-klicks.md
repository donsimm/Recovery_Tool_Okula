# I-045 Abschnitt 2 – Test-Fernsteuerung: Fenster und Dialoge lesen, Knöpfe auslösen

Status: umgesetzt (Commits 53e1703, Prompt-Status) – GTK-Tests am Bildschirm noch durch Okuli auszuführen

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`, Eintrag I-045 in `docs/AENDERUNGEN.md` (`grep -n "I-045"`), Kapitel
Test-Fernsteuerung in `docs/TECHNIK.md` (per Grep). Code: `okula_recovery/control.py`, `ctl.py` ganz; `uikit.py`
und Dialog-Helfer (`confirm`, `confirm_error`, `ask_text` …) über den Graphen. Eigene Kopie, Branch `agent/I-045-2`;
nicht pullen, nicht pushen. Keine Unteragenten.

## Ziel

Okuli kann Klicktests ohne Bildschirm-Zugriff machen: sehen, welche Fenster/Dialoge offen sind und was darin steht,
Knöpfe, Menüeinträge, Häkchen, Eingabefelder, Reiter und Listenzeilen bedienen – über GTK selbst, nicht über
Bildschirmkoordinaten. Grundlage für die geplante Überarbeitung der Oberfläche.

## Anforderungen

1. `ui windows` – alle sichtbaren Toplevel-Fenster und Dialoge: ID (stabil solange offen), Typ, Titel, modal ja/nein.
2. `ui tree <fenster> [--tiefe N]` – Widget-Baum kompakt: Typ, Beschriftung/Text, Tooltip, sichtbar, aktiv
   (sensitive), Zustand (Häkchen, Auswahl, Feldinhalt; Passwortfelder als „***“), Pfad zum Ansprechen
   (z. B. `Reiter Automatisierung/Rahmen Backup/Häkchen Vorher Snapshot`); Listen/Bäume (`TreeView`) mit sichtbaren
   Zeilen (höchstens N).
3. Bedienen: `ui click <fenster> <ziel>` (Knopf, Menüeintrag, Link), `ui toggle <fenster> <ziel> on|off`,
   `ui set <fenster> <ziel> <text>` (Entry, SpinButton, ComboBox nach Text), `ui select <fenster> <liste> <zeilentext>`
   (Zeile wählen; optional `--doppelklick`), `ui tab <fenster> <reitername>`, `ui menu <fenster> <pfad>` (Menüleiste
   bzw. Kontextmenü einer gewählten Zeile: „Rechtsklick“). Ziel per Pfad oder eindeutiger Beschriftung; mehrdeutig →
   Fehler mit Kandidaten.
4. `ui wait <titel-text> [--timeout s]` – wartet, bis ein Fenster/Dialog mit diesem Titel bzw. Text erscheint
   (für Rückfragen nach einem Klick).
5. Alle Befehle laufen im GTK-Hauptthread; nach einer Aktion die Ereignisschleife kurz laufen lassen, damit Dialoge
   erscheinen. Modale Dialoge (`run()`) dürfen die Fernsteuerung nicht blockieren: prüfen, wie Dialoge im Tool laufen,
   und Antworten auch dann ausliefern (z. B. Dialoge über verschachtelte Hauptschleife – Befehle aus dem Socket-Thread
   per `idle_add` auch während `dialog.run()` ausführen; testen).
6. Sicherheit wie Abschnitt 1: nur derselbe Benutzer, Fernsteuerung muss an sein; Klicks, die echte Geräte betreffen
   würden, sind **nicht** zuverlässig erkennbar – darum eine eigene Freigabe `remote_ui: true` in `config.json`
   (Standard aus) und jeder `ui`-Befehl, der etwas auslöst, ins Tool-Protokoll („(Fernsteuerung) Klick …“).
7. Tests: mit echten GTK-Widgets in einem Testfenster (übersprungen ohne Bildschirm wie die vorhandenen GTK-Tests):
   Baum, Pfad-Auflösung, mehrdeutige Ziele, click/toggle/set/select/tab, Passwort-Maskierung, modaler Dialog
   blockiert nicht, Freigabe `remote_ui` aus → abgelehnt.
8. Doku: TECHNIK.md und Hilfe-Kapitel ergänzen (Beispiel: Gerätefenster öffnen, Reiter Automatisierung, Häkchen
   setzen, Rückfrage bestätigen).

## Grenzen

- Kein Bildschirmfoto, keine Maus-/Tastatur-Simulation über X11; nur GTK-Objekte.
- Bestehendes Verhalten unverändert. Kein neuer Agent-Stick. `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Höchstens 3 Commits; zu gross → zuerst `windows`, `tree`, `click`, `toggle`, `tab`, `wait`, Rest als „offen“.

## Abschluss

1. Commits `I-045 Abschnitt 2: …`, **nur lokal** auf `agent/I-045-2`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commits …)`.
3. Abschlussmeldung: Befehle (umgesetzt/offen), Commits, Testergebnis, ein Beispielablauf für einen Klicktest
   (B-026: Rechtsklick auf Image → Löschen → Meldung lesen), 3–6 Zeilen Protokolltext.
