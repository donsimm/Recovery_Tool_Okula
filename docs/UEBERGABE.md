# Übergabe – 15.12.2026

Sitzung „Okuli“ (Projektleitung). Nächste Sitzung: `CLAUDE.md` → `docs/PROJEKTLEITUNG.md` → diese Datei →
`docs/EINGANG.md` → Rückmeldungen der Projektübersicht übertragen (`~/.local/share/okula-recovery/projekt-rueckmeldungen.json`)
→ `~/okuli/UEBERGABE.md` → Dominik den Stand nennen.

## Stand (alles gepusht, Branch `claude/blissful-goldberg-mo3xda`, kein Agent läuft)

- **Installiert** (Dominik, zuletzt 15.12.): alles bis und mit **Ä-060**. Agent-Stick und Netzwerkstart neu seit I-046 (10.12.).
  `config.json`: `remote_control`, `remote_ui` = true.
- **Seit 10.12. abgenommen** (Okuli: Diff, ganze Suite mit `DISPLAY=:0`, zuletzt 1291 grün; alle ohne neuen Agent-Stick):
  - **I-046** Speicher-/RAID-Controller im Inventar (Stick neu).
  - **I-047** Disks schützen (nie als Ziel) – **am XI-M2 bestätigt** (RAID und SSD gesperrt, 15.12.).
  - **I-048** Windows anpassen: Laufwerksbuchstaben nach Volume-Bezeichnung (`Content=D`) – am Gerät ungeprüft.
  - **Ä-055 / Ä-057 / Ä-058** OneDrive-Warnung im Datei-Backup, „Lokales Konto anlegen (kein Microsoft-/Firmenkonto)“,
    Hinweis gespeicherte Kennwörter – am Gerät ungeprüft.
  - **Ä-059** Automatisierung sichert OneDrive immer mit – am Gerät ungeprüft.
  - **I-049** Gerätefenster → Übersicht → „Als PDF …“ – **bestätigt 15.12.**
  - **Ä-060** Übersicht-PDF mit Hardwaretests und Notizen – **bestätigt 15.12.**
- **Test-Fernsteuerung I-045** (Eintrag bleibt offen): Abschnitte 1, 1b, 2 fertig und am Server geprüft
  (`cd /opt/okula-recovery && python3 -m okula_recovery.ctl …`). Offen: `job start
  image|backup|filerestore`, `backups`, `ui …` am laufenden Tool, VM-Ä-056-Test per `job start install … --wait` an
  VM-Win11-clean (Snapshot vorher!).
- **XI-M2 Master 1:** abgeschlossen (15.12.): Hersteller-Image läuft, RAID „Content“ und System-SSD gesperrt.
- **HP ProBook (Daniel):** Totalhänger (WHEA 0x124, Intel Crash Log, Hitzedrosselung im Schnelltest) → **Garantiefall
  bei HP, erledigt** (15.12.). Diagnose-Skripte für ähnliche Fälle: `~/okuli/werkzeuge/freeze-diagnose/`.
  RDP-Problem mit Daniels AD-Konto lag beim Domain-Admin (kein Tool-Problem).

## Offen und als Nächstes

1. Klicktests: I-048, Ä-055/057/058 (Dialoge), Ä-059 (Rückfrage Automatisierung); I-049 Rest (Schlüssel bleibt
   maskiert trotz „Anzeigen“, VM-Zwilling im PDF).
2. **B-038** (🔴 BitLocker entsperren): Diagnose eingebaut, wartet auf Meldung beim nächsten BitLocker-Gerät.
3. Weitere offene Einträge (Kurzübersicht 15.12.: 3 Bugs, 8 Änderungen, 22 Ideen offen, 1 zurückgestellt): u. a. Ä-012,
   Ä-054 (weitere Pakete), I-045 Rest; I-044 Raspberry Pi zurückgestellt.
4. Am Gerät offen: B-036, B-004, B-013, Ä-048 Teil 1–3 u. a. (TESTS.md).
5. Möglicher Nachtrag I-049 (nur auf Wunsch): BitLocker-Zeile und PCI-Details (Tooltips) im PDF.

## Entscheide (10.–15.12.)
- Ä-055 + Ä-057 + Ä-058 als ein Paket – umgesetzt.
- Automatisierung sichert OneDrive mit → Ä-059 – umgesetzt.
- Prüfung im Backup-Dialog (bis 5 Agent-Aufrufe je Benutzer) stört nicht (Dominik).
- Übersicht als PDF = Reiter „Übersicht“ im Gerätefenster (I-049), dazu Notizen und Hardwaretests (Ä-060).

## Learnings
- Mergen erst, wenn der Testlauf im selben Befehl „OK“ meldet (Ergebnis in Variable, `grep -q "^OK"`), nie über `| tail`.
- Parallele Agenten mit Überschneidung: Prompt nennt die Stellen des anderen – Rebase ging ohne Konflikt.
- Kurznamen für Agenten ohne Umlaut: `AE-055` statt `Ä-055` (Branch `agent/AE-055`).
- Agenten dürfen GTK-Module nicht importieren – Okuli prüft `DISPLAY=:0 python3 -c "import okula_recovery.ui, …"`
  (`device_window` allein importiert scheitert an Gdk 3/4 – bekannt, kein Fehler).
- PDF-Änderungen: Muster aus einem echten Geräte-JSON (`~/.local/share/okula-recovery/geraete/<id>.json`) erzeugen und
  mit `pdftoppm` ansehen.
- Hänger: `absturz.log` zeigt den Python-Stack; **kein gdb/eu-stack am laufenden Tool** (hält es 6–10 s an).
- partclone folgt der Sprache (`LC_ALL=C`); Netzwerkstart-Agent in `/var/lib/okula-recovery/pxe/http/okula-agent.squashfs`.
