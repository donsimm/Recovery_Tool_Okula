# Aufgeräumte Oberfläche – Konzept

Stand 29.12.2026 · Entwurf Okuli, angenommen von Dominik (29.12.) · Umsetzung: Ä-061 → Ä-062 → Ä-063

Bilder: `docs/ui-entwurf/entwurf-geraete-und-geraetefenster.png` (Ziel) und `entwurf-reiter-hauptfenster.png`
(erste Skizze der Hauptreiter). Die Bilder sind Entwürfe, keine Pixelvorgabe. Massgebend ist dieser Text.

## Befund (Bildschirmfotos vom 29.12.)

1. **Die Knöpfe für Aufträge gibt es dreifach:** im Hauptfenster unter der Geräteliste (6), im Gerätefenster oben (12)
   und im Menü Tools. Ist das Gerät nicht verbunden, sind alle grau, nehmen aber trotzdem Platz ein.
2. **Das Gerätefenster hat 11 Reiter**, mehrere fast leer (Disks mit einer Zeile, Notizen, Images).
3. **Backups gibt es doppelt:** als Reiter im Hauptfenster und im Gerätefenster.
4. **CPU-, RAM- und LAN-Kurven** belegen oben rechts den besten Platz. Der Knopf „Agent-USB-Stick erstellen …“ sitzt
   in der Titelleiste, obwohl man ihn selten braucht.
5. **Die Menüs „Menü“, „Tools“ und „Extras“** sind nicht klar getrennt.
6. **Viele Hinweiszeilen, eine Legende und Knöpfe nur mit Symbol,** die je Liste an anderer Stelle stehen.

## Ziel

### Hauptfenster (Ä-061)

- **Hauptreiter** über die ganze Fensterbreite statt der heutigen zwei Hälften: **Geräte** · **Images & OS** ·
  **Backups** · **NAS-Dateien**. Die Reiterbeschriftung zeigt Zähler, z. B. „Geräte 18 · 2 verbunden“. Wechsel mit
  Strg+1 … Strg+4. Beim Start öffnet sich der zuletzt benutzte Reiter.
- **Reiter Geräte:** oben nur **„Gerät öffnen …“** und **„Aktionen ▾“**, rechts davon die Suche und die
  Ordnerknöpfe. „Aktionen ▾“ ist gruppiert:
  - *Sichern:* Disk-Image erstellen, Backup erstellen
  - *Wiederherstellen:* Image zurückspielen, Backup zurückspielen, OS installieren
  - *Einrichten:* Windows anpassen, Software installieren, Ordner senden
  - *Gerät:* Neustart in Windows, Neustart in den Agent, Herunterfahren, Inventar neu einlesen

  Dasselbe Menü erscheint per Rechtsklick auf ein Gerät. Die Knopfzeile unter der Liste entfällt.
- **Statusleiste unten**, in allen Reitern sichtbar: NAS-Zustand mit freiem Platz (Knöpfe NAS-Webseite und
  NAS-Verbindung klein daneben), CPU/RAM/LAN als Text ohne Kurven, Schalter „Automatisierung pausieren“, dazu die
  bisherigen Statusmeldungen.
- **Menüs:** Datei · Gerät · Medien · Extras · Hilfe. „Agent-USB-Stick erstellen …“ steht nur noch im Menü Medien.
- **Backups** bleibt in Etappe 1 als eigener Hauptreiter. Ob er wegfallen kann, entscheidet sich nach Etappe 2.

### Gerätefenster (Ä-062)

- **Kopf:** Name, Statusplakette („● verbunden“ grün / „● nicht verbunden“ rot), zuletzt verbunden und IP, darunter
  eine Zeile Kurzdaten (OS · Modell · CPU · RAM · Disks). Rechts „Umbenennen“ und „Aktionen ▾“ (gleiches Menü wie im
  Hauptfenster, dazu „VM mit dieser Hardware erstellen …“).
- **Nicht verbunden:** ein gelber Hinweisbalken mit Link „Einschalten (Wake-on-LAN)“ statt 12 grauer Knöpfe.
- **6 Reiter:**
  - **Übersicht:** Karten Gerät, Windows, Zustand, Disks, Notizen; „Als PDF …“
  - **Aufträge & Verlauf**
  - **Images & Backups**
  - **Hardware & BIOS**
  - **Netzwerkstart**
  - **Automatisierung**

### Feinschliff (Ä-063)

- Hinweiszeilen unter den Listen wandern in Tooltips und die Hilfe (F1). Die Legende der Image-Typen wird ein Tooltip.
- Werkzeugknöpfe überall gleich: gleicher Ort, gleiche Reihenfolge, Tooltip.
- Im Reiter Images & OS kommt „Auf Gerät zurückspielen …“ dazu.

## Leitplanken

- **Nur Anordnung, keine Funktion geht verloren.** Jede heutige Aktion bleibt erreichbar (Menü, Aktionen ▾ oder
  Rechtsklick).
- Test-Fernsteuerung (`ctl ui …`), Tastenkürzel und Ziehen-und-Ablegen funktionieren weiter.
- Hilfe (F1) und `MENU_LABELS` werden im selben Commit nachgeführt.
