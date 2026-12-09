# B-038/B-039 – BitLocker-Diagnose und NTFS nur-lesend-Fallback erkennen

Status: umgesetzt (Commit 02013c5 B-038; B-039 im Folgecommit auf agent/B-038)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und die Einträge B-038 und B-039 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "B-03[89]"`).
Code über den Graphen (`graphify outline okula_recovery/filebackup.py`, `graphify callers probe_fstype`,
`graphify callers _mount_ro`, `graphify callers _mount_rw`), dann gezielt lesen. Eigene Kopie, Branch `agent/B-038`; nicht pullen, nicht pushen.
Keine Unteragenten.

## Befund

HP ProBook 4 G1i (Windows Build 26300, nur „Numerisches Kennwort“): `dislocker -r` mit richtigem Schlüssel
klappt, `fuse_dir/dislocker-file` existiert. Danach liefert `inventory.probe_fstype` (blkid) nichts →
`filebackup.Mounts._get_bitlocker` meldet „nvme0n1p3 (BitLocker, entsperrt: unbekannt) lässt sich nicht einhängen“.
Die Ursache ist unbekannt, weil die Meldung nichts darüber sagt, was im entsperrten Volume steht. Drei Möglichkeiten:
- (a) Das Volume ist richtig entschlüsselt (Bootsektor „NTFS    “ an Byte 3), nur blkid erkennt es auf der FUSE-Datei nicht.
- (b) Der Kopf ist noch verschlüsselt bzw. BitLocker-Metadaten („-FVE-FS-“ an Byte 3).
- (c) Zufällige Bytes: dislocker entschlüsselt diese BitLocker-Variante falsch (Verfahren/Version).

## Ziel

1. Beim nächsten Fehlschlag sagt die Meldung, welcher der drei Fälle vorliegt.
2. Fall (a) wird gleich behoben: Das Backup läuft.

## Anforderungen

1. In `_get_bitlocker`: Ist `probe_fstype` leer, die ersten 512 Bytes von `dislocker-file` lesen (nur lesen, Timeout
   bzw. Fehler abfangen). Steht an Byte 3 `b"NTFS    "` → `fs = "ntfs"` und normal weiter einhängen (Fall a).
2. Scheitert das Einhängen trotzdem oder ist es nicht NTFS, die Fehlermeldung ergänzen mit einer kurzen Diagnose,
   **ohne Schlüssel und ohne Inhalt**: Signatur an Byte 3 (8 Bytes, nur druckbare Zeichen, sonst Hex der ersten
   16 Bytes), Grösse von `dislocker-file`, Exit-Code und letzte Zeile von blkid und des letzten `mount`-Versuchs.
   Dafür darf `_mount_ro` zusätzlich den letzten Fehlertext liefern (z. B. neue Hilfsfunktion oder optionaler
   Rückgabewert) – bestehende Aufrufer unverändert lassen. Die Meldung bleibt in einer Zeile, höchstens ~300 Zeichen.
3. Für Fall (b)/(c) zusätzlich die Ausgabe von `dislocker` (stderr, mit `scrub` geschwärzt, letzte Zeilen) ins
   Protokoll des Auftrags (`log`), nicht in die Kurzmeldung.
4. Der Schlüssel wird weiterhin nur nach Erfolg gespeichert (unverändert).
5. Tests (ohne echtes BitLocker, Dateien in `tempfile`): NTFS-Signatur ohne blkid-Ergebnis → wird als ntfs eingehängt
   (Mount gemockt); „-FVE-FS-“ und Zufallsbytes → Meldung enthält Signatur/Hex, aber nie den Schlüssel; Lesefehler der
   Datei → keine Ausnahme ausser der bisherigen ImagingError.

## Teil 2: B-039 – ntfs-3g weicht still auf nur lesend aus

Befund: HP 09.12., Datei-Backup zurückspielen → `[Errno 30] Read-only file system`. Windows war nicht ganz
heruntergefahren. `ntfs-3g -o rw` meldet dann „… Falling back to read-only mount because the NTFS partition is in an
unsafe state …“ und endet mit **Exit 0** – `filebackup._mount_rw` prüft hibernat/unclean nur bei Exit ≠ 0.

6. `_mount_rw` (ntfs): Auch bei Exit 0 prüfen, ob schreibend eingehängt wurde – Ausgabe enthält „read-only“ bzw.
   „falling back“, oder der Eintrag in `/proc/mounts` für `target` hat `ro`. Dann sofort wieder aushängen (wie im
   Modul üblich) und die bestehende Meldung „Windows ist im Ruhezustand bzw. Schnellstart – …“ als ImagingError.
   Kann der Grund nicht erkannt werden, aber das Volume ist `ro`: allgemeine Meldung „… nur lesend eingehängt –
   Windows vollständig herunterfahren (`shutdown /s /f /t 0`)“.
7. Tests: Exit 0 mit Fallback-Text → Meldung Schnellstart, ausgehängt; Exit 0 ohne Text, aber `ro` in einer
   gefälschten `/proc/mounts` → allgemeine Meldung; normaler Erfolg → unverändert. Hilfe (F1): Falls dort Datei-Backup
   zurückspielen und Schnellstart beschrieben sind, den Befehl `shutdown /s /f /t 0` ergänzen, sonst nichts.

## Nicht Teil dieses Auftrags

- Kein Fix für Fall (b)/(c) (kommt nach der Diagnose am Gerät), kein Umbau von dislocker-Aufruf oder Stick-Paketen.
- Nicht schreibend auf die BitLocker-Partition, keine anderen Dateisysteme.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] In der Abschlussmeldung: Braucht die Änderung einen **neuen Agent-Stick** oder holt der Agent den Code vom Server?

## Abschluss

1. Zwei Commits, **nur lokal** auf `agent/B-038`: `B-038: BitLocker – NTFS-Signatur prüfen, Diagnose in der Meldung` und
   `B-039: Nur-lesend-Fallback von ntfs-3g erkennen`. Nur eigene Dateien committen (`git add <Pfade>`, nie `-A`/`.`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am Gerät, 3–6 Zeilen Protokolltext.
