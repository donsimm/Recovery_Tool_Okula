# Übergabe – 09.12.2026, ca. 20:00

Sitzung „Okuli“ (Projektleitung). Nächste Sitzung: `CLAUDE.md` → `docs/PROJEKTLEITUNG.md` → diese Datei →
`docs/EINGANG.md` → Rückmeldungen der Projektübersicht übertragen (`~/.local/share/okula-recovery/projekt-rueckmeldungen.json`)
→ `~/okuli/UEBERGABE.md` → Dominik den Stand nennen.

## Nachtrag 09.12. Nachmittag/Abend (alles gepusht)

- **HP ProBook 4 G1i fertig:** Direktinstallation lief erst nach BIOS-Update durch (vorher schwarzer Bildschirm,
  Gerät wachte nicht auf – auch Fehlerbild des Benutzers), dann Treiber (HP Image Assistant), Windows Updates,
  Datei-Backup `2026-12-09_1332` zurückgespielt (16:11 ok, erster Versuch „Read-only file system“ → B-039).
  Fehlende Programme installiert Dominik selbst (Acrobat, Christie Twist/Conductor, TeamViewer, Brother, Xerox).
- **Abgenommen und gepusht:** B-039 (ntfs-3g nur-lesend-Fallback), B-038 Diagnose (B-038 bleibt offen bis Meldung
  an BitLocker-Gerät), Ä-054 Paket 5 (`fmt.py`, Klicktest ok), Ä-056 (Energiesparen während Einrichtung aus).
  Installiert bis einschliesslich Paket 5, Agent-Stick und Netzwerkstart neu (19:26). **Ä-056 noch nicht installiert.**
- **Tests über Nacht nicht gelaufen:** VM-Win11-clean ist kein Gerät mit Automatisierung im Tool; ohne Einrichtung in
  der Oberfläche nicht verlässlich. Plan: morgen mit Dominik (~30 Min.) Automatisierung an der VM einrichten, dann
  Okuli: B-027 Esc/Netz im Countdown, B-028, Ä-056 (TESTS.md „Neu 09.12.“). Viele „O“-Punkte der Sichtung sind
  eigentlich Klicktests (M). Vorschlag offen: Idee „Test-Fernsteuerung für Okuli“.
- Offen aus Ä-056: OEM-Schlüssel ohne „Windows anpassen“ setzt Energiesparen nicht zurück (Empfehlung: mit B-013 lösen).

## Stand vom Mittag (überholt, wo oben anders)
 (alles gepusht, Branch `claude/blissful-goldberg-mo3xda`)

- **Tokens sparen** (Entscheid in AENDERUNGEN „📌“): `agent.sh` sperrt Unteragenten/Warten, Budget-Deckel, baut den
  graphify-Graphen in der Agentenkopie; Agenten-Läufe seither $0.3–1.3 statt bis $18. `AENDERUNGEN.md` 168 → 62 KB.
- **Erledigt und abgenommen 09.12.** (Okuli: Diff, alle Tests mit `DISPLAY=:0`, zuletzt 1168 grün):
  Ä-054 Paket 4 (Konstanten), Paket 6a/6b (Helfer Oberfläche, `run_async`), **B-035** (Gerätefenster fror bis 38 s
  ein: `resolve()` auf NAS im Hauptthread), **B-036** (Image-Fortschritt 0 %: partclone deutsch → `LC_ALL=C`),
  **B-037** (Automatisierung liest NAS im Hintergrund). Dominik hat installiert; **Klicktest ok** (Fenster normal).
- **TESTS.md gesichtet:** 309 offen (vorher 476), Archiv `TESTS-archiv.md`. Einteilung des Lese-Agenten (wer was
  prüfen kann, „O“ = Okuli allein, 191 Punkte): `~/.cache/okuli-auftraege/tests-sichten-ergebnis-2026-12-09.md`
  (Zeilennummern = Stand vor der Sichtung).
- **HP ProBook 4 G1i** (Gerät `08792922910c`, BitLocker): Entsperren im Tool scheiterte → **B-038** (🔴, offen).
  Dominik hat BitLocker in Windows ausgeschaltet, Datei-Backup `/Backups/HP_ProBook_4_G1i_16_inch_Notebook_AI_PC/2026-12-09_1332`
  (85 Dateien, 23.4 GB, inkl. Downloads mit Christie-Installern; **ohne `OneDrive - Okula AG`**, Benutzer „Okula“
  nicht gesichert) → daraus **Ä-055** (Warnung bei OneDrive-Umleitung). Installierte Programme stehen im Chat
  (Office C2R, Acrobat DC, Christie Twist/Conductor, Chrome, Firefox, TeamViewer, Brother, Xerox).
  **13:46 Neuinstallation** (Win 11 Pro + Software + Anpassen) gestartet; um 14:15 schwarzer Bildschirm,
  Gerät nicht im Netz – Dominik wartet bis 14:45.

## Offen und als Nächstes

1. **HP:** Hat die Installation geendet? Falls weiter schwarz: per Agent-Stick Protokolle nur lesend ansehen
   (`Windows/Panther/*.log`, `Windows/Temp/okula-*.log`, Ordneransicht über `backups.browse`). Danach Backup
   `2026-12-09_1332` zurückspielen und prüfen; Ergebnisse in TESTS.md (Direktinstallation, Datei-Backup).
2. **Termin 20:00 mit Dominik** (Cron dieser Sitzung verfällt mit ihr): HP-Ergebnisse eintragen, **Prompt B-038**
   besprechen (erst Diagnose: Agent meldet nach `dislocker` Signatur der ersten Bytes, blkid-/mount-Text), Plan für
   die Nacht: ~30 riskanteste „O“-Tests an VM-Win11-clean/Probe-VMs/Demo-Gerät (B-026, B-027, B-028, B-033 mit
   2 VMs, B-025, Esc/Netz im Countdown, Demo-Gerät sieht nur Demo-Images) – **erst nach Dominiks Go**.
3. Ä-054 weiter: **Paket 5** (Formate) nach dem Klicktest, dann 7 → 8 → 9 …; Restfälle 6b (`restore_dialog`) und
   A 7.2/B 7.7/C 7.6 als Folgepaket (in AENDERUNGEN).
4. Am Gerät offen: B-036 (Fortschritt mit neuem Stick), B-004, B-013, Ä-048 Teil 1–3 u. a. (TESTS.md).

## Entscheide dieser Sitzung
- Tokens sparen, Archiv AENDERUNGEN/TESTS (Dominik 09.12.) – in AENDERUNGEN „📌“ eingetragen: ja.
- Ä-055 OneDrive-Warnung gewünscht (Dominik 09.12.) – als Eintrag erfasst.

## Learnings
- Hänger: `absturz.log` zeigt den Python-Stack; steht der Hauptthread „nur in GTK“, per `/proc/<pid>/task/*/wchan`
  schauen (CIFS: `compound_send_recv`). **Kein gdb/eu-stack am laufenden Tool** – hält es 6–10 s an (verlängert Hänger).
- Agent direkt abfragen (nur lesend): `discovery.Listener` + `backups.get_profiles/browse` mit `agentclient.load_or_create_key()`;
  während eines Auftrags meldet der Agent „Auf dieser Disk läuft gerade ein Auftrag“.
- partclone folgt der Sprache (`de_CH` auf dem Stick); Netzwerkstart-Agent liegt in `/var/lib/okula-recovery/pxe/http/okula-agent.squashfs` (root).
- Agenten-Ergebnisse vor dem Merge auf den aktuellen Branch rebasen und die **ganze** Suite mit Bildschirm laufen lassen
  (Agenten überspringen GTK-Tests, einer liess nach einer Korrektur nur einen Teil laufen).
