# Übergabe – 30.12.2026

Sitzung „Okuli“ (Projektleitung). Nächste Sitzung: `CLAUDE.md` → `docs/PROJEKTLEITUNG.md` → diese Datei →
`docs/EINGANG.md` → Rückmeldungen der Projektübersicht übertragen (`~/.local/share/okula-recovery/projekt-rueckmeldungen.json`)
→ `~/okuli/UEBERGABE.md` → Dominik den Stand nennen.

## Stand (alles gepusht, Branch `claude/blissful-goldberg-mo3xda`, kein Agent läuft)

- **Installiert** (Dominik, 29.12.): alles bis und mit **Ä-062c**. Kein neuer Agent-Stick seit I-046.
- **Aufgeräumte Oberfläche** ([UI-UEBERARBEITUNG.md](UI-UEBERARBEITUNG.md), Bilder `docs/ui-entwurf/`):
  - **Ä-061** Hauptfenster (Hauptreiter, Aktionen ▾, Suche, Statusleiste, Menüs) – abgenommen, installiert.
  - **Ä-062** Gerätefenster (Kopf mit Plakette, Aktionen ▾ gemeinsam mit dem Hauptfenster, Hinweisbalken, 6 Reiter mit
    Unterbereichen, `device_layout.py`) – abgenommen inkl. Nachbesserung Hinweisbalken (4a40f19), installiert.
  - **Ä-062c** Übersicht als Karten nach dem Entwurf (Dominik: „sieht nicht nach deinem Vorschlag aus“) –
    abgenommen neben dem Entwurfsbild, installiert. Disk-Temperatur gelb ab 55 °C, rot ab 65 °C (Entscheid).
  - Dominik achtet im Alltag auf Ungereimtheiten (29.12.). Ungeprüft am Bildschirm: Gerätefenster einer **VM**, eines
    **verbundenen** Geräts, eines Geräts mit gespeichertem **Hardwaretest**; Knöpfe Schlüssel/Garantie/BitLocker in den Karten.

## Offen und als Nächstes

1. **Ä-063 Feinschliff** erst nach ein paar Tagen Alltag mit Ä-062 (Empfehlung Okuli, Dominik einverstanden 29.12.).
   Davor entscheiden: Hauptreiter **„Backups“** behalten oder streichen (Backups jetzt auch im Gerätefenster → Images &
   Backups). Kandidaten für Ä-063 aus der Abnahme: „Als PDF …“ sitzt bei 1080 px am unteren Rand; Gruppenüberschriften
   in „Aktionen ▾“ erscheinen in `ctl ui tree` als rohes Markup (nur Fernsteuerung).
2. Klicktests von früher: I-048, Ä-055/057/058, Ä-059; I-049 Rest. **B-038** (BitLocker) wartet auf ein Gerät.
3. Weitere offene Einträge siehe Kurzübersicht in `AENDERUNGEN.md` (3 Bugs, 9 Änderungen, 22 Ideen).

## Entscheide dieser Sitzung

- Ä-062: Snapshots (nur VMs) als Unterbereich in „Images & Backups“, VM-Aktionen als Gruppe in „Aktionen ▾“ (Okuli).
- Disk-Temperaturgrenzen 55/65 °C (Dominik 29.12., in „📌 Entscheidungen“ eingetragen).

## Learnings

- **UI-Abnahme gegen das Entwurfsbild:** Bildschirmfoto der Probe-Instanz direkt neben den Entwurf legen; weicht ein
  sichtbarer Hauptteil ab, ist das ein Mangel. Im Prompt keine Schlupflöcher („wenn ohne grossen Umbau“) für Kernteile.
- **Probe-Instanz** (eigene Konfig/Daten, kein Listener/PXE, eigene Fernsteuerung): `~/okuli/werkzeuge/ui-pruefung/
  recovery-probe.sh <code> <arbeitsordner>`, dann `<arbeitsordner>/ctl.sh ui …`, Foto mit `shot.py`. Das Fenster
  erscheint auf Dominiks Bildschirm (:0) – kurz halten, danach beenden.
- GTK 3: `Gtk.InfoBar(no_show_all=True)` + `show_all()` bleibt unsichtbar → `show()` (Fehler in Ä-062, 4a40f19).
- Fortgesetzte Agenten-Sitzung (4. Argument) meldet in `auftraege.md` vermutlich die Kosten der ganzen Sitzung.
