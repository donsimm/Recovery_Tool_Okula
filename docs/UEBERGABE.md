# Übergabe – 10.12.2026, ca. 12:00

Sitzung „Okuli“ (Projektleitung). Nächste Sitzung: `CLAUDE.md` → `docs/PROJEKTLEITUNG.md` → diese Datei →
`docs/EINGANG.md` → Rückmeldungen der Projektübersicht übertragen (`~/.local/share/okula-recovery/projekt-rueckmeldungen.json`)
→ `~/okuli/UEBERGABE.md` → Dominik den Stand nennen.

## Stand (alles gepusht bis `ef439f40a`, Branch `claude/blissful-goldberg-mo3xda`, kein Agent läuft)

- **Installiert** (Dominik 10.12. ~12:00): bis Ä-059 (alles unten), **Agent-Stick und Netzwerkstart neu** (I-046). `config.json`: `remote_control`, `remote_ui` = true.
- **Heute abgenommen, installiert, am Gerät noch ungeprüft** (alle ohne neuen Agent-Stick; Okuli: Diff, ganze
  Suite mit `DISPLAY=:0`, zuletzt 1282 grün; am Gerät alles ungeprüft, Prüfschritte in TESTS.md):
  - **I-047** Disks schützen (nie als Ziel) – Gerätefenster, Reiter Disks, Rechtsklick; harte Prüfung im `JobManager`.
  - **I-048** Windows anpassen: Laufwerksbuchstaben nach Volume-Bezeichnung (`Content=D`).
  - **Ä-057** „Lokales Konto anlegen (kein Microsoft-/Firmenkonto)“ + Konto-Zeile in der Zusammenfassung.
  - **Ä-055** Datei-Backup warnt bei OneDrive-Umleitung (Knopf „OneDrive mitsichern“).
  - **Ä-058** Hinweis gespeicherte Kennwörter; Backup-Dialog nennt Credentials/.rdp je Benutzer.
  - **Ä-059** Automatisierung sichert OneDrive immer mit (Rückfrage zu Ä-055, Dominik „ja mitsichern“).
- **I-046** (Speicher-Controller im Inventar) installiert, Stick und Netzwerkstart neu.
- **Test-Fernsteuerung I-045** fertig (`cd /opt/okula-recovery && python3 -m okula_recovery.ctl …`). Offen: `job start
  image|backup|filerestore`, `backups`, `ui …` am laufenden Tool, VM-Ä-056-Test per `job start install … --wait` an
  VM-Win11-clean (Snapshot vorher!).
- **XI-M2 Master 1** (Videoserver, Gerät 528b9ba789a2): RAID 5 „Content“ 24.4 TB (AVAGO MegaRAID) neu angelegt, D: Content.
  Hersteller-Image zurückgespielt, läuft einwandfrei (Dominik 10.12.). Als Nächstes: RAID mit I-047
  schützen, D: per I-048 (`Content=D`) setzen bzw. prüfen, dann neues Disk-Image als Master „Hersteller + RAID D:“.
  Prüfschritt I-046: Agent zeigt MegaRAID mit `megaraid_sas` + Disk `sdb`.
- **HP ProBook (Daniel):** fertig. Totalhänger (WHEA 0x124, Intel Crash Log) → **Garantiefall bei HP, erledigt** (Dominik 15.12.); Diagnose-Skripte `~/okuli/werkzeuge/freeze-diagnose/`. RDP auf `SRV-021-RDS` scheitert für Daniels AD-Konto → Domain-Admin angeschrieben
  (kein Tool-Problem). Lokales Konto „Daniel Jost“ (→ Ä-057). Guter Testkandidat für Ä-055/Ä-058/Ä-059.

## Offen und als Nächstes

1. Klicktests (alles installiert): I-047 (RAID am XI-M2
   schützen, Zielauswahl), I-048, Ä-055/057/058 (Dialoge), Ä-059 (Rückfrage Automatisierung).
2. Offene Einträge u. a.: **B-038** (🔴 BitLocker entsperren, Diagnose liegt vor, wartet auf Meldung an BitLocker-Gerät),
   Ä-012, Ä-054 (weitere Pakete), I-044 Raspberry Pi (zurückgestellt).
3. Am Gerät offen: B-036, B-004, B-013, Ä-048 Teil 1–3 u. a. (TESTS.md).

## Entscheide dieser Sitzung (10.12.)
- Ä-055 + Ä-057 + Ä-058 als ein Paket (Dominik „Go … nach I-047/I-048“) – umgesetzt.
- Automatisierung sichert OneDrive mit (Dominik) → Ä-059, umgesetzt.
- Prüfung im Backup-Dialog (bis 5 Agent-Aufrufe je Benutzer) stört nicht (Dominik: „nichts bemerkt“).

## Learnings
- Mergen erst, wenn der Testlauf im selben Befehl „OK“ meldet (Ergebnis in Variable, `grep -q "^OK"`), nie über `| tail`.
- Zwei parallele Agenten (I-047/I-048) mit Überschneidung in `jobs.py`/`remotejobs.py`/`ui.py`: Rebase ging ohne
  Konflikt, weil jeder nur seine Stellen änderte (Prompt nannte die Stellen des anderen).
- Kurznamen für Agenten ohne Umlaut: `AE-055` statt `Ä-055` (Branch `agent/AE-055`).
- Agenten dürfen GTK-Module nicht importieren (Rechteprüfung) – Okuli prüft `DISPLAY=:0 python3 -c "import …"` selbst.
- Hänger: `absturz.log` zeigt den Python-Stack; **kein gdb/eu-stack am laufenden Tool** (hält es 6–10 s an).
- partclone folgt der Sprache (`LC_ALL=C`); Netzwerkstart-Agent in `/var/lib/okula-recovery/pxe/http/okula-agent.squashfs`.
