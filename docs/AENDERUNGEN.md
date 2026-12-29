# Änderungen, Bugs, Ideen und Entscheidungen

Zentrale Übersicht zum Okula Recovery Tool. Details zu jeder Funktion stehen in [TECHNIK.md](TECHNIK.md),
der genaue Verlauf in `git log`, Prüfungen in [TESTS.md](TESTS.md).

**Ablauf:** Spontane Notizen kommen nach [EINGANG.md](EINGANG.md). Gestrichene Punkte liegen im [PAPIERKORB.md](PAPIERKORB.md). Claude sortiert sie hier in die passende
Kategorie ein (mit ID), leert den Eingang und hält die Kurzübersicht aktuell.

**Von:** Dominik = eigene Idee/Meldung · Claude = Vorschlag aus Analyse · früher = aus früheren Sitzungen.

**IDs:** `B-` Bug · `Ä-` Änderung/Verbesserung · `I-` Idee · Status: **offen**, **in Arbeit**, **erledigt**
(→ ins Protokoll verschieben), **zurückgestellt**. Priorität: 🔴 hoch · 🟡 mittel · ⚪ tief.

## Kurzübersicht

| Kategorie | Offen | In Arbeit | Zurückgestellt |
|---|---|---|---|
| 🐞 Bugs | 3 | 0 | 0 |
| 🔧 Änderungen | 11 | 0 | 0 |
| 💡 Ideen | 22 | 0 | 1 |
| 🧪 Tests am realen System | siehe [TESTS.md](TESTS.md) | | |

**Stand 25.11.2026 – Version 0.2.0 (Tag `v0.2.0`):** letzter VM-Durchgang grün (VM-Win11-clean: Direktinstallation
mit Windows anpassen „Clean“, Startmenü über das Bereitstellungspaket des Tools – auch ohne ADK, kein Sperrbildschirm,
Protokoll ohne Fehler). Code-Review [REVIEW-2026-11-25.md](REVIEW-2026-11-25.md); B-025 bis B-028 daraus erledigt.
Frühere Stände: Protokoll unten und `git log`.

**Als Nächstes** (Reihenfolge Dominik 08.12.: **zuerst alle bestehenden Funktionen stabil**, neue Funktionen später):
1. ~~B-032~~ erledigt und am Gerät geprüft 08.12. ( [TESTS.md](TESTS.md) „B-032“): Absturz-/Hänger-Protokoll, Netzwerkstart-Zustand im Hintergrund.
2. Stabilität: ~~Ä-048~~, ~~B-023~~, ~~B-024~~, ~~B-033~~ erledigt 08.12. (am Gerät ungeprüft), ~~Ä-047~~ erledigt 08.12.; offene Prüfungen
   am realen System ([TESTS.md](TESTS.md) „Übersicht“) – Dominik meldet sie über *Extras → Projektübersicht* (✔/✖),
   Okuli überträgt sie zu Beginn jeder Sitzung. Klein: Ausführungsrecht `packaging/okula-bitlocker`, BitLocker-Schlüssel
   beim Zusammenführen.
3. **Ä-054** Prüfung auf sauberen Code: Bericht [REVIEW-2026-12-08.md](REVIEW-2026-12-08.md) (08.12.), Aufräumen in Paketen offen
   (Paket 1 toter Code und Paket 3 Hilfetexte erledigt 08.12., Paket 2 Kommentare 09.12.); **Ä-049** (`ui.py` aufteilen) dort einordnen.
4. Am realen Gerät: **B-013** (OEM-Schlüssel), **B-004** (EliteBook UEFI).
5. Danach neue Funktionen: **I-044** Raspberry Pi (zurückgestellt 08.12.), Datensicherheit (**I-016**, **I-006**,
   **Ä-003**), **I-017** Rescue, **I-011** Multicast.
Erledigt bis 26.11.: B-027–B-031, I-012, I-042, I-043, Ä-050–Ä-053 (am Gerät ungeprüft, je Abschnitt in TESTS.md).

**Am Server nach jedem Update:** `git pull && sudo ./install.sh`, Tool neu starten; ob ein neuer Agent-Stick nötig ist,
steht im jeweiligen Protokoll-Eintrag.

## 🐞 Bugs

| ID | Prio | Status | Von | Beschreibung | Gemeldet |
|---|---|---|---|---|---|
| B-038 | 🔴 | offen | Dominik | **BitLocker: Entsperren klappt, Dateisystem wird nicht erkannt – Datei-Backup unmöglich.** HP ProBook 4 G1i (Windows Build 26300, Schutz nur „Numerisches Kennwort“, kein TPM-Eintrag), 09.12.: `dislocker -r` mit richtigem Schlüssel erfolgreich, danach `blkid` auf `dislocker-file` leer → Meldung „nvme0n1p3 (BitLocker, entsperrt: unbekannt) lässt sich nicht einhängen“ (`filebackup._get_bitlocker`). Folge: Schlüssel wird nicht gespeichert (nur bei Erfolg). Ursache offen (dislocker und diese BitLocker-Variante? Erkennung auf FUSE-Datei?). Erster Schritt: Agent meldet nach dem Entsperren Signatur der ersten Bytes, blkid- und mount-Fehlertext (Schlüssel geschwärzt); danach Fix. Umgehung: in Windows `manage-bde -off C:`. **09.12. Diagnose eingebaut** (Commit 02013c5ef): Meldung nennt Signatur/Hex-Kopf, Grösse, blkid, mount; bei NTFS-Signatur wird direkt eingehängt – nächster Versuch an einem BitLocker-Gerät zeigt die Ursache (neuer Agent-Stick nötig). | 09.12.2026 |
| B-013 | 🟡 | offen | Okuli | **Windows-Direktinstallation mit OEM-Schlüssel: Setup-Partition bleibt evtl. stehen.** Laut Microsoft Learn („Add a Custom Script to Windows Setup“) läuft `%WINDIR%\Setup\Scripts\SetupComplete.cmd` nicht, wenn Windows mit einem OEM-Schlüssel installiert wird (ausser Enterprise). Die Direktinstallation setzt den Schlüssel (hinterlegt oder aus dem BIOS, MSDM) in specialize als `ProductKey`; ist es ein OEM-Schlüssel, würde das Aufräumen (Setup-Partition „OKULASETUP“ löschen, C: vergrössern) ausbleiben. Hinweis des Agenten bei I-038 (12.11.), am realen System ungeprüft. Prüfen an einem Gerät mit Schlüssel im BIOS; falls bestätigt: Aufräumen zusätzlich anders auslösen (z. B. wie bei I-038 als RunSynchronous bzw. FirstLogonCommand) | 12.11. |
| B-004 | 🔴 | offen | Dominik | **HP EliteBook 850 G1 in „UEFI Native (Without CSM)“: Agent-Stick wird nicht angezeigt, Netzwerkstart (UEFI IPv4) scheitert – im Tool kein Hinweis.** Stick: MBR + FAT32 (Typ 0x0c) mit Debian-shim; PXE: Proxy-DHCP mit `pxe-prompt`/`pxe-service` BC_EFI/X86-64_EFI. Befund 05.11. (BIOS-Fotos): Secure Boot aus, Fast Boot aus, USB device boot an; **„PXE Internal IPV4 NIC boot“ aus** (nur „PXE Internal NIC boot“ = Legacy an) → im UEFI-Modus gibt es keinen Netzwerkstart; F9 zeigt nur „Boot From EFI File“ – auch der Stick fehlt. Nächster Test: IPV4 NIC boot an; Stick über „Boot From EFI File“ → EFI/boot/bootx64.efi starten (liest die Firmware die FAT-Partition?). BIOS-Vergleich 05.11.: einziger lesbarer Unterschied die **BIOS-Version** – EliteBook 2 (geht nicht) L71 **01.49** (2020), EliteBook 1 (geht) L71 **01.11** (2014); Einstellungen über Linux nicht lesbar (B-006) | 05.11. |

## 🔧 Änderungen / Verbesserungen

| ID | Prio | Status | Von | Beschreibung | Gemeldet |
|---|---|---|---|---|---|
| Ä-061 | 🟡 | offen | Dominik | **Aufgeräumte Oberfläche, Etappe 1 – Hauptfenster** (Konzept [UI-UEBERARBEITUNG.md](UI-UEBERARBEITUNG.md)): Hauptreiter statt geteiltem Fenster (Geräte · Images & OS · Backups · NAS-Dateien), bei Geräten nur „Gerät öffnen“ + „Aktionen ▾“ (gruppiert, auch Rechtsklick) und Suche, Statusleiste unten (NAS, CPU/RAM/LAN als Text, Automatisierung pausieren), Menüs neu (Datei · Gerät · Medien · Extras · Hilfe), Knopf Agent-USB-Stick aus der Titelleiste ins Menü. Prompt [Ä-061](prompts/Ä-061-hauptfenster-reiter.md) | 29.12.2026 |
| Ä-062 | 🟡 | offen | Dominik | **Aufgeräumte Oberfläche, Etappe 2 – Gerätefenster:** 6 statt 11 Reiter (Übersicht mit Disks und Notizen als Karten · Aufträge & Verlauf · Images & Backups · Hardware & BIOS · Netzwerkstart · Automatisierung), Kopf mit Statusplakette und Hinweisbalken statt 12 grauer Knöpfe, „Aktionen ▾“ wie im Hauptfenster; danach entscheiden, ob der Hauptreiter Backups wegfallen kann. Nach Abnahme Ä-061 | 29.12.2026 |
| Ä-063 | ⚪ | offen | Dominik | **Aufgeräumte Oberfläche, Etappe 3 – Feinschliff:** Hinweiszeilen unter Listen in Tooltips/Hilfe, Legende der Image-Typen als Tooltip, Werkzeugknöpfe überall gleich (Ort, Reihenfolge, Tooltip), „Auf Gerät zurückspielen …“ im Reiter Images & OS falls nicht schon in Ä-061. Nach Ä-062 | 29.12.2026 |
| Ä-049 | ⚪ | offen | Okuli (Review) | **`ui.py` (4457 Zeilen) aufteilen** – erster Schritt als Mixins (`ui_const`, `ui_storage`, `ui_devices`, `ui_vm`, `ui_actions`), `win.xxx` bleibt stabil; Vorschlag [REVIEW-2026-11-25.md](REVIEW-2026-11-25.md) R-ui. Teil von Ä-005 (dort Version 0.1.0 überholt: steht auf 0.2.0, Tag v0.2.0 gesetzt 25.11.) | 25.11. |
| Ä-003 | 🟡 | offen | Claude | **Images und Backups auf dem NAS verschlüsseln:** Sie enthalten Personendaten (revDSG Art. 8, Datensicherheit). Minimum: SMB3-Verschlüsselung (`mount.cifs … seal`). Besser: Verschlüsselung im Datenstrom (z. B. `age` nach `zstd`), Schlüssel root-lesbar und zusätzlich auf Papier | 31.10. (Analyse) |
| Ä-004 | 🟡 | offen | Claude | **Zentrales Protokoll:** `/var/log/okula-recovery/` mit logrotate. Festhalten, wer wann was auf welches Gerät gespielt hat. Dazu Menü → „Diagnosepaket exportieren“ (Logs, Version, Konfiguration ohne Geheimnisse), um Fehler an Claude Code zu melden | 31.10. (Analyse) |
| Ä-005 | 🟡 | offen | Claude | **Entwicklung absichern:** GitHub Actions, die alle Tests (über 320) bei jedem Push ausführen. Versionsnummer pflegen und Releases taggen, damit der Server einen geprüften Stand zieht statt den Branch-Kopf (25.11.: Version 0.2.0, erstes Tag `v0.2.0` – Rest offen: CI, Server zieht Tags). `ui.py` aufteilen → Ä-049 | 31.10. (Analyse) |
| Ä-006 | 🔴 | offen | Claude | **Assistent „Neues Gerät einrichten“:** Sobald ein unbekanntes Gerät auftaucht, fragt ein Hinweis: „Neues Gerät gefunden: HP EliteBook 840 – jetzt einrichten?“. Danach Schritt für Schritt: Name → Ordner/Kunde → Vorlage oder Master-Image → „Sind noch Daten drauf?“ (Ja = Backup) → Zusammenfassung → Start. Heute muss man selbst wissen: Gerät suchen, Doppelklick, Reiter, 5 Abschnitte, Schalter | 31.10. (Laien-Test) |
| Ä-010 | 🟡 | offen | Claude | **Vorabprüfung mit Ampel statt Fehler mitten im Lauf:** Image passt auf die Disk, UEFI/BIOS-Modus passt zum Master, BitLocker auf der Zieldisk (dann ist kein Datei-Backup möglich), Agent-Stick aktuell, Windows-Edition des Masters passt zum Key (Pro/Home). Befund 10.11.: BIOS/MBR-Image (CompactPlayer) liess sich ohne Warnung auf eine UEFI-VM spielen und startet dort nicht. Anzeige: „✔ Bereit“ bzw. „⚠ Achtung: …“. Befund 25.11. (HP ZBook Fury G1i): Agent-Stick „Selected boot image did not authenticate“ bei Secure Boot → Hinweis aufnehmen: BIOS F10 → Security → Secure Boot Configuration → „Enable MS UEFI CA key“ = Yes (hat geholfen); auch in Hilfe (F1) | 31.10. (Laien-Test) |
| Ä-012 | 🟡 | offen | Claude | **Einfache Sprache im Reiter Automatisierung:** „Zieldisk“ → „Festplatte, die gelöscht wird“; Sysprep, Master und Content-Projekte mit einem „?“ pro Abschnitt erklären. Gerätenamen wie „DESKTOP-8F3K2LQ“ markieren und zum Umbenennen auffordern; optional Namensschema pro Vorlage (z. B. `KUNDE-001` fortlaufend) | 31.10. (Laien-Test) |
| Ä-054 | 🟡 | offen | Dominik | **Prüfung auf sauberen Code** (Dominik 08.12.), nach der Stabilisierung: toter Code (ungenutzte Funktionen, Importe, Konstanten, Zweige), zu lange Funktionen und Module, unnötige oder zu lange Kommentare/Docstrings, Doppelungen, unklare Namen, zu breite `except`, Magische Zahlen, Testlücken. Ergebnis als Bericht `docs/REVIEW-<Datum>.md` mit Fundstellen und Vorschlägen; Aufräumen danach in kleinen Abschnitten (je 2–3 Commits), Verhalten unverändert, Tests grün. Ä-049 (`ui.py` aufteilen) ist ein Teil davon. Paket 1 (toter Code) erledigt 08.12. (Protokoll) | 08.12.2026 |

## 💡 Ideen

| ID | Prio | Status | Von | Beschreibung |
|---|---|---|---|---|
| I-045 | 🟡 | offen | Dominik | **Test-Fernsteuerung für Okuli** (Abschnitt 1 und 1b erledigt 09.12., offen: `job start image|backup|filerestore`, `backups`; Abschnitt 2 erledigt 09.12.): Das laufende Tool nimmt lokal Befehle an (Unix-Socket nur für den Benutzer, Befehlszeile `python3 -m okula_recovery.ctl`), damit Okuli Tests an VMs und am Demo-Gerät ohne Klicks prüfen kann – auch über Nacht und für die geplante Überarbeitung der Oberfläche. Abschnitt 1: Status, Verlauf, Automatisierung ein/aus, VM einschalten mit Agent/ausschalten/Snapshot, Aufträge starten/abbrechen über dieselben Wege wie die Oberfläche; echte Geräte standardmässig gesperrt. Abschnitt 2: offene Fenster/Dialoge lesen und Knöpfe auslösen (Klicktests). Prompt [I-045-1](prompts/I-045-1-fernsteuerung.md). | 09.12.2026 |
| I-003 | ⚪ | offen | früher | **Nicht generalisierte 1:1-Images anpassen:** Gerätename per Registry (Offline-Hive `SYSTEM`: ComputerName/Hostname), Windows-Key per Skript beim ersten Start (`slmgr /ipk`). Achtung: gleiche SID und Gerätekennung auf mehreren Geräten → nur für Einzelplätze ohne Domäne geeignet. Wieder aufgenommen 31.10.2026 |
| I-004 | 🟡 | offen | Dominik | **Webinterface für den Fernzugriff:** Geräteübersicht und Gerätereiter im Browser (HTTPS, Anmeldung, über VPN); pro Gerät „Im Webinterface sichtbar“ (Reiter Netzwerk). Offen: nur anschauen oder auch Aktionen, Benutzer/Rechte, LAN oder VPN. Details: [WEBINTERFACE.md](WEBINTERFACE.md) |
| I-005 | 🔴 | offen | Claude | **Aufbewahrungsregeln:** Pro Gerät die letzten N Images bzw. Backups behalten, ältere automatisch löschen; Master-Images sind geschützt. Vor jedem Auftrag den Platz prüfen (belegte Blöcke + Reserve), sonst gar nicht erst starten |
| I-006 | 🔴 | offen | Claude | **Zweite Kopie (3-2-1-Regel):** Das NAS ist heute die einzige Kopie. Images und Backups zusätzlich auf eine USB-Disk, ein zweites NAS oder extern spiegeln (rsync bzw. Synology Hyper Backup). Dazu die Tool-Konfiguration (Geräte, Vorlagen, Einstellungen) täglich automatisch aufs NAS exportieren |
| I-008 | 🟡 | offen | Claude | **Benachrichtigungen:** E-Mail (SMTP) oder Push (ntfy/Teams) bei Fehlern, beim Ende einer Automatisierung, bei knappem NAS-Speicher, bei SMART-Warnungen und bei fehlgeschlagener Image-Prüfung |
| I-009 | 🟡 | offen | Claude | **Disk sicher löschen (Ausmusterung, Leasing-Rückgabe):** NVMe Sanitize/Format, ATA Secure Erase oder `blkdiscard`, sonst Überschreiben. Danach ein Löschprotokoll als PDF mit Seriennummer, Methode, Datum und Prüfung (Nachweis nach revDSG) |
| I-011 | 🟡 | offen | Claude/Dominik | **Multicast – ein Image gleichzeitig auf viele Geräte (von Hand, Variante B):** eigener Menüpunkt **Extras → Multicast …** mit eigenem Fenster, ähnlich wie Netzwerkstart (PXE): Image wählen (Master zuerst), Geräteliste mit Haken (Status verbunden/nicht verbunden, Zieldisk je Gerät), Knopf zum Einschalten und Agent starten, „Starten“ wartet, bis alle gewählten Geräte bereit sind, dann ein Datenstrom für alle (udpcast `udp-sender`/`udp-receiver`). Fortschritt je Gerät; fällt eines aus, laufen die anderen weiter. Danach je Gerät Anpassen (Name, Windows-Schlüssel) bei Master-Images. Nicht in die Automatisierung eingebaut (Entscheid Dominik 31.10.). Voraussetzungen: gleiches Netz/VLAN, Kabel, Firewall-Ports für udpcast; neuer Agent-Stick nötig. Heute läuft jeder Restore einzeln |
| I-014 | ⚪ | offen | Claude | **Treiber für Master-Images:** Treiberordner pro Modell auf dem NAS; nach dem Restore nach `Windows\Drivers\Okula` kopieren und in `unattend.xml` per `DriverPaths` (offlineServicing) einbinden. Damit passt ein Master auf verschiedene Hardware |
| I-015 | ⚪ | offen | Claude | **Firmware/BIOS über den Agent:** `fwupd`/LVFS, wo der Hersteller es unterstützt (Dell, Lenovo, teilweise HP). Die BIOS-Version steht schon im Inventar; Hinweis anzeigen, wenn sie veraltet ist |
| I-016 | 🔴 | offen | Claude | **Schutz vor Ransomware und Fehllöschung:** Das Tool-Konto hat heute volles Schreib- und Löschrecht auf dem NAS; wer den Server übernimmt, kann alle Backups löschen. Lösung: unveränderliche NAS-Snapshots (Synology Snapshot Replication mit Immutable), auf die das Tool-Konto keinen Zugriff hat, und ein Papierkorb im Tool (heute: „keinen Papierkorb – gelöschte Daten sind weg“). Das NCSC/BACS empfiehlt Offline- oder WORM-Medien und mindestens zwei Generationen |
| I-017 | 🔴 | offen | Claude/Dominik | **Extras → Rescue … (Daten retten und Windows reparieren, zusammengeführt mit I-028):** eigenes Fenster wie Netzwerkstart/Multicast. 1. Gerät wählen (nur mit Agent verbunden), 2. Disk/Partition wählen (mit SMART-Zustand), 3. Werkzeug: **Daten retten** – Defekte Disk sichern (`ddrescue` mit Fehlerkarte, mehrere Durchgänge, Image aufs NAS), Gelöschte Dateien retten (PhotoRec, nicht interaktiv), Partitionen wiederherstellen (TestDisk: Suchen/Anzeigen im Tool, schwierige Fälle interaktiv am Bildschirm des Geräts); **Windows reparieren** – Start reparieren (UEFI-Booteinträge, BCD), NTFS reparieren (`ntfsfix`), lokales Passwort zurücksetzen (`chntpw`, im Verlauf protokolliert). Regeln: auf eine defekte Disk nie schreiben; Ergebnisse nach `Rescue/<Gerät>/<Datum>` auf dem NAS; schreibende Reparaturen nur mit Bestätigung und Empfehlung „vorher Disk-Image“; BitLocker: nur „Defekte Disk sichern“. Fortschritt, Log, Verlauf. Neuer Agent-Stick (gddrescue, testdisk, chntpw). Vorführbar am DEMO-PC (ohne NAS, Demo-Speicher). Heute bricht partclone bei Lesefehlern ab |
| I-018 | 🟡 | offen | Claude | **Einzelne Dateien aus einem Disk-Image holen:** Disk-Image auf dem Server einhängen (partclone → Loop, ntfs-3g read-only), darin suchen und einzelne Dateien oder Ordner aufs NAS oder ans Gerät senden. Heute gibt es Einzeldateien nur aus Datei-Backups (Rescuezilla: Image Explorer, Macrium: Durchsuchen) |
| I-021 | 🟡 | offen | Claude | **Firmen-Anmeldung:** Domänenbeitritt (`UnattendedJoin` in unattend.xml) bzw. Entra ID. Dazu den Autopilot-Hardware-Hash erfassen (beim ersten Start per `Get-WindowsAutopilotInfo`) und als CSV aufs NAS legen, für den Import in Intune |
| I-022 | 🟡 | offen | Claude | **Geräte vorab erfassen (CSV-Import):** Liste mit Seriennummer oder MAC, Name, Ordner/Kunde und Vorlage, z. B. vom Lieferschein. Startet das Gerät zum ersten Mal mit dem Agent, ist alles schon zugeordnet und die Automatisierung läuft (Acronis Snap Deploy: Einstellungen pro MAC). Passt zu Ä-006 |
| I-033 | 🟡 | offen | Dominik/Claude | **Hardware-Test Teil 2:** vollständiger RAM-Test mit memtest86+ als eigener Starteintrag (Agent-Stick und Netzwerkstart; nicht für Secure Boot signiert → dafür Secure Boot kurz aus) mit Ergebnis im Tool; Tests mit Person am Gerät (Tastatur, Lautsprecher, Bildschirm-Testbilder, Kamera); optional Schnelltest als Schritt der Automatisierung | 05.11. |
| I-026 | ⚪ | offen | Claude | **Hardware-Änderungen erkennen:** RAM, Disk oder Seriennummer anders als beim letzten Mal → Hinweis im Verlauf (Diebstahl, Tausch, Defekt) |
| I-027 | ⚪ | offen | Claude | **Neu aufsetzen direkt am Gerät:** Auf dem Agent-Bildschirm ein Menü „Mit Master neu aufsetzen“, geschützt mit PIN, damit Techniker vor Ort das Tool nicht brauchen (Acronis: user-initiated deployment) |
| I-029 | ⚪ | offen | Claude | **Intel vPro/AMT:** Gerät ein- und ausschalten, ins BIOS starten und den Bildschirm sehen, auch ohne Agent und bei abgestürztem OS (MeshCentral) |
| I-035 | ⚪ | offen | Okuli | **Hinweis bei VM-Disk grösser als freier Platz:** Ä-037 bietet „VM-Disk auf 1001 GB vergrössern“ an, obwohl der Server nur 889 GB frei hat (Befund 10.11., Probe-VM). Zum Zurückspielen reicht es (qcow2 wächst nur mit den belegten Daten), füllt sich die VM später, läuft der Server voll. Vorschlag: Hinweis „⚠ Disk grösser als der freie Platz auf dem Server (… GB)“ im Prüftext, ohne zu sperren |
| I-044 | 🟡 | zurückgestellt | Dominik | **Raspberry Pi** (Extras → „Raspberry Pi …“): SD-Karten sichern und bespielen, Modelle 3B bis 5, Images speichern/wiederverwenden, Pi-OS-Abbilder in der OS-Bibliothek, beim Schreiben alle Anpassungen wie Raspberry Pi Imager (cloud-init ab Trixie, ältere: `userconf.txt`/`ssh`). Netzwerkstart = Schritt 2. Details in `docs/UEBERGABE.md` vom 26.11. (git log). Zurückgestellt 08.12. (Dominik: zuerst Stabilität) |
| I-036 | ⚪ | offen | Okuli | **Hardware-Fehler (MCE/WHEA) anzeigen:** Der Agent liest Kernel-Meldungen `mce: [Hardware Error]` (bzw. `rasdaemon`) und meldet sie im Tool (Gerätefenster, Verlauf, Hinweis in der Liste). Anlass B-010 (CPU 3 meldet laufend Fehler). Passt zu I-033 Hardware-Test |
| I-040 | ⚪ | offen | Okuli/Dominik | **Windows-Aktivierung im Blick:** Der Agent liest den OEM-Key aus der Firmware (ACPI-Tabelle MSDM, unter Windows `(Get-CimInstance SoftwareLicensingService).OA3xOriginalProductKey`) und, wenn Windows läuft, den Aktivierungsstatus; das Tool zeigt beides im Gerätefenster bzw. Inventar. Beim Aufsetzen wird der passende allgemeine Setup-Key (RTM-Key) der Edition gesetzt, damit sich ein Gerät mit digitaler Lizenz oder Firmware-Key online von selbst aktiviert. Nur lizenzkonforme Wege (kein KMS-Emulator o. ä.); bei VMs gilt weiter „OEM-Key nie übernehmen“ (I-001). Anlass: Frage Dominik 19.11. zu GVLK/RTM-Keys |

Umgesetzte Ideen: Windows-Master-Image mit Sysprep ([MASTER-IMAGE.md](MASTER-IMAGE.md)), Ordner an Geräte senden
([ORDNER-SENDEN.md](ORDNER-SENDEN.md)), Automatisierung ([AUTOMATISIERUNG.md](AUTOMATISIERUNG.md)),
Gerätename = Name im Tool.

## 📌 Entscheidungen

- **Oberfläche aufräumen (Dominik 29.12.2026):** Entwurf von Okuli angenommen ([UI-UEBERARBEITUNG.md](UI-UEBERARBEITUNG.md), Bilder in `docs/ui-entwurf/`); Umsetzung in drei Etappen Ä-061 → Ä-062 → Ä-063, jede einzeln abnehmen und installieren, weil das Tool täglich läuft.
- **Tokens sparen (Dominik 09.12.2026, Limit war nach 1–2 Aufträgen voll):** Agenten ohne Unteragenten, Deckel je Lauf
  (`AGENT_BUDGET`, Standard $6), graphify zuerst; ein Paket = ein Agent, mechanische Arbeit mit sonnet. Agenten ändern
  `AENDERUNGEN.md` nicht (Protokolltext in der Rückmeldung). Erledigt-Protokoll nur zwei Arbeitstage, Rest in
  `AENDERUNGEN-archiv.md`; `TESTS.md` gesichtet (100 abgehakt, 67 überholt/doppelt nach `TESTS-archiv.md`).
- **Aufräumen Ä-054 (Dominik 08.12.2026, alles wie von Okuli empfohlen):** Agent-Sticks vor B-020 und Demo-Speicher vor Ä-041 gibt es nicht mehr → Altlast-Code entfernen; Grössen überall dezimal „12.3 GB“, ab 1000 GB „1.2 TB“; doppelte Dateinamen auf dem NAS bleiben wie sie sind; Auftragsnummern (B-/Ä-/I-/R-…) raus aus Kommentaren im Code, ausser wo sie die einzige Erklärung eines unüblichen Verhaltens sind; Code-Bezeichner Englisch, Texte Deutsch (`CLAUDE.md`); `pyflakes3` und `vulture` am Server installiert. Reihenfolge der Pakete laut [REVIEW-2026-12-08.md](REVIEW-2026-12-08.md).
- **Vorlage geändert – alte gespeicherte Auswahlen (Ä-047, Umsetzungs-Agent 08.12.2026):** Auswahlen tragen ein
  Stand-Merkmal (`"stand"`); nur Auswahlen ohne Merkmal, die genau einer früheren Fassung der Vorlage entsprechen
  (`wintweaks.TEMPLATES_BEFORE`), werden auf die heutige Vorlage gehoben. Bewusst **nicht**: jede Auswahl gleich
  früherer Fassung bei jedem Laden anheben (eine bewusst abgewählte Option käme immer wieder) oder alte Clean-Auswahl
  als „Clean (geändert)“ stehen lassen. Bei künftigen Vorlagen-Änderungen: alte Fassung in `TEMPLATES_BEFORE`
  ergänzen und `CHOICE_STAND` erhöhen (dann nur Auswahlen mit kleinerem Stand anheben).

- **Stabilität vor neuen Funktionen (Dominik 08.12.2026):** zuerst alle bestehenden Funktionen stabil zum Laufen bringen (Bugs, Robustheit, Prüfungen am realen System), danach eine Prüfung auf sauberen Code (Ä-054); neue Funktionen wie I-044 Raspberry Pi erst danach.
- **Office einzeln installieren (I-042, Dominik 26.11.2026):** Produkte Microsoft 365 Apps for business
  (`O365BusinessRetail`) und for enterprise (`O365ProPlusRetail`), je Auftrag wählbar (Kauf-Office 2024 vorerst
  nicht). Sprache Deutsch (weitere später), Updatekanal Current, klassisches Outlook als eigenes Häkchen, Vorauswahl
  Word/Excel/PowerPoint/Outlook/OneNote/OneDrive, Access/Publisher wählbar aus, Teams nicht (eigener
  Bibliothekseintrag). Aktivierung durch den Mieter mit seinem Konto, kein Schlüssel im Tool. Geräte sind Okulas
  Mietgeräte.
- **BitLocker entsperren (I-012, Dominik 25.11.2026):** nur **lesend** (`dislocker -r`) und nur für Datei-Backups
  (Benutzerdaten, Ordner/Partitionen, Durchsuchen). Bewusst **nicht**: Disk-Image aus belegten Blöcken (Kundendaten lägen
  unverschlüsselt auf dem NAS – erst mit Ä-003), Schreiben auf BitLocker (Software, Anpassen, Restore). Schlüssel:
  Standard beim Auftrag eingeben, Häkchen „Für dieses Gerät speichern“ → nur root-lesbar unter
  `/etc/okula-recovery/bitlocker/`, nie in Inventar, Export oder Webinterface; Automatisierung sichert nur mit
  gespeichertem Schlüssel. Nur Wiederherstellungsschlüssel, kein Benutzerpasswort. Prompt
  [I-012](prompts/I-012-bitlocker-entsperren.md).
- **Startmenü auf neu installiertem Windows (B-022, Umsetzungs-Agent 25.11.2026):** Gruppenrichtlinie „Configure
  Start Pins“ bleibt (offline und im Skript, wirkt, wo freigeschaltet), aber **kein „ok“ ohne Wirkung**: Status
  „Hinweis“ im Protokoll und Hinweis im Log, solange kein Bereitstellungspaket wirkt. Sicherer Weg laut Learn ist das
  **Bereitstellungspaket** (Policy CSP ohne Geräteverwaltung) – Installation über das Skript
  (`Install-ProvisioningPackage -QuietInstall`), gleich für alle Wege. Das Paket lässt sich nur unter Windows mit
  Windows Configuration Designer erzeugen (Format nicht dokumentiert) – einmal erzeugen und im Repo ablegen, nur
  verwendet, wenn es zur aktuellen Liste passt. Bewusst **nicht**: Paket nach `C:\Recovery\Customizations` (nur bei
  OOBE, gehört zu „Reset this PC“), `LayoutModification.json` (nur Zusatz-Kacheln), Wirkung über `start2.bin` erkennen
  (nicht dokumentiert), Zeit in cmd zerlegen (`%DATE%` sprachabhängig) – stattdessen gleicht das Skript das
  Protokoll an. Belege Microsoft Learn und support.microsoft.com (abgerufen 25.11.2026) in TECHNIK.md.
- **Neustart-Knöpfe (Ä-045, Umsetzungs-Agent 24.11.2026):** Startziel bei echten Geräten über **BootNext** (einmalig,
  BootOrder unverändert) statt die Startreihenfolge umzustellen; „Agent“ = BootCurrent (der Eintrag, von dem der Agent
  lief), Rückfall Netzwerk-Eintrag. Mehrere Windows-Boot-Manager: aktiv vor inaktiv, dann wie in BootOrder (welche Disk,
  prüft das Tool nicht). Geht es nicht, wird nicht still neu gestartet, sondern mit Hinweis nachgefragt. VMs ohne BootNext
  (libvirt-Reihenfolge genügt). Frage nach dem Senden nur bei *Windows anpassen* und *Software installieren*, erst wenn
  der Auftrag fertig ist. Bewusst **nicht** geändert: Abschluss „Neustart“ der Automatisierung (`automation.py`,
  `automation_tab.py` – parallel Ä-046) und der Neustart nach der Direktinstallation (BootNext auf die Setup-Partition).
  Belege: UEFI-Spezifikation 3.1.2 (BootNext/BootCurrent), Microsoft Learn „BCDBoot Command-Line Options“ (Eintrag
  „Windows Boot Manager“ in NVRAM), abgerufen 24.11.2026.

- **Windows anpassen beim Aufsetzen (Ä-046, Umsetzungs-Agent 25.11.2026):** Direktinstallation in zwei Teilen –
  Richtlinien vor der ersten Anmeldung setzt `install.cmd` in der Setup-Umgebung offline (`reg load` des neuen Hives,
  noch kein Profil → kein Umbenennen von `start2.bin`; wirkt auch mit OEM-Schlüssel), das Skript läuft zuletzt aus
  `SetupComplete.cmd` bzw. als Startskript. Reihenfolge **erst Software, dann Anpassen** (Dienste/Store-Apps stören
  keine Installation; SetupComplete wartet höchstens 30 min, Neustart der Software kommt danach). OEM-Schlüssel (B-013):
  übrige Einstellungen über das Startskript beim ersten Start, nur ehrlicher Hinweis. Bewusst **nicht**: automatische
  Anmeldung beim Aufsetzen (Passwort würde gespeichert), Anpassen beim Master im Audit-Modus (landet im Master,
  Sysprep-Risiko), `FirstLogonCommands`/specialize als OEM-Ausweichweg. Belege Microsoft Learn (abgerufen 24.11.2026)
  in TECHNIK.md – die Seite zu SetupComplete widerspricht sich („before the logon screen“ vs. „after the user sees the
  desktop“), am Gerät prüfen.
- **Win11 clean (Ä-042, Umsetzungs-Agent 18.11.2026):** Startmenü über die Richtlinie **ConfigureStartPins** (Policy
  CSP, laut Microsoft Learn Pro ab Windows 11 21H2) per MDM-Bridge statt `LayoutModification.json` im Standardprofil
  (die OEM-Datei ergänzt nur bis zu 4+4 Kacheln, ersetzt die Microsoft-Platzhalter nicht und gilt nur für neue
  Benutzer) und statt `start2.bin` (binär, nicht dokumentiert). Bewusst **nicht**: Bereich „Empfohlen“ ausblenden
  (`HideRecommendedSection` – nimmt auch die zuletzt geöffneten Dateien), Rechner/Editor/Paint/Fotos/Snipping
  Tool/Terminal/Edge über Apps-Häkchen oder Vorlagen entfernen (Ergänzung 18.11., Entscheid Dominik: nur über die Gruppe
  *Windows-Programme*, Standard aus, in keiner Vorlage; Edge, Einstellungen, Suche, Sicherheit nie), Store-Apps
  nachinstallieren. Nachlauf als einmalige geplante Aufgabe 30 min nach der
  ersten Anmeldung (läuft einmal, nicht dauerhaft). Laptop entfernt Kurznotizen, Audiorecorder und Schnellhilfe wie
  die übrigen Apps (Prompt: „wie die übrigen Apps behandeln“). Ä-040 (`LayoutModification.xml` der Taskleiste)
  bleibt unberührt – die Richtlinie betrifft nur die Startmenü-Kacheln.
  **Korrektur B-017 (19.11.):** Ab Windows 11 24H2 die Gruppenrichtlinie mit Pfad zur JSON-Datei
  (`ConfigureStartPinsJSON`, Datei `%ProgramData%\Okula\StartPins.json`), MDM-Bridge nur davor; Widgets zusätzlich per
  Richtlinie `AllowNewsAndInterests` = 0. Bewusst nicht geprüft: ob KB5062660 installiert ist.
- **Rest vor der ersten Anmeldung (B-021, Umsetzungs-Agent 24.11.2026):** Offline zusätzlich nur `NoLockScreen`
  (*Sperrbildschirm aus*) und `DisableWindowsConsumerFeatures` (*Wiederinstallation sperren*) – beide wirken vor bzw. bei
  der ersten Anmeldung und sind reine Maschinen-Richtlinien (Belege Policy CSP, TECHNIK.md). Werbe-Platzhalter bei
  Pro/Home: **kein** Registry-Weg ohne Quelle (weder `ContentDeliveryManager`-Werte noch Standardprofil
  `NTUSER.DAT`), nur ehrlicher Hinweis und „Von Start lösen“ von Hand; `DisableCloudOptimizedContent` bewusst nicht
  gesetzt (nicht Pro, Wirkung aufs Startmenü nicht ausdrücklich belegt). Agent-Uhr nach dem **Server** (Anfrage trägt
  `now`) statt `hwclock --localtime` bzw. `utc=no` (Geräte mit Linux führen die RTC in UTC; RTC wird nie geschrieben).
  Weitere Maschinen-Werte (Cortana, Bing, Telemetrie, Updates, OneDrive, automatische Anmeldung) bewusst nicht offline
  – Begründung in TECHNIK.md. Belege von Microsoft Learn (abgerufen 24.11.2026).
- **Offline statt Wettlauf (B-020, Umsetzungs-Agent 24.11.2026):** Windows wartet bei der Anmeldung nicht auf
  Startskripte (auch nicht mit `SyncForegroundPolicy`). Was vor der ersten Anmeldung wirken muss (Startmenü-Richtlinie,
  JSON, `start2.bin` umbenennen, Widgets-Richtlinie), schreibt der Agent offline; das Startskript setzt die Werte trotzdem
  (doppelt). Umbenannt und markiert wird nur, wenn die Richtlinie offline gesetzt ist. `ConfigureStartPinsJSON` offline
  als `%ProgramData%\Okula\StartPins.json` (REG_EXPAND_SZ, Laufwerk unbekannt), das Startskript schreibt danach den
  absoluten Pfad. Sperre: Mutex mit 120 s Wartezeit, danach ohne Sperre weiter (Hinweis). Bewusst **nicht**:
  Registrierungs-Reste nach dem Aufräumen als FEHLER (bleiben Hinweis wie B-018, ohne Wirkung); Sperre im Notfall-`.cmd`;
  Offline-Teil für *Software installieren* (nichts muss dort vor der Anmeldung wirken); Direktinstallation (Ä-046).
  Belege aus dem Befund, Quellen aus dem Gedächtnis (kein Internet im Auftrag).
- **Startskripte vor der Anmeldung (B-019, Umsetzungs-Agent 24.11.2026; abgelöst durch B-020 – SyncForegroundPolicy
  wird nicht mehr gesetzt, nur noch als Altlast wiederhergestellt):** Richtlinie `SyncForegroundPolicy` nur
  während ein Okula-Startskript aussteht, offline per `hivexsh` (das einzige Hive-Schreiben des Agents) mit Prüfung
  vor dem Zurückschreiben. Klappt das Setzen nicht, wird trotzdem gesendet (Hinweis statt Abbruch – das Skript läuft
  dann wie vorher nach der Anmeldung). Ein unsauber geschlossener Hive (Sequenznummern ungleich) wird bewusst
  **nicht** beschrieben. Leer angelegte Richtlinien-Schlüssel bleiben nach dem Rückbau stehen (ohne Wirkung).
  Bewusst **nicht**: `MaxGPOScriptWait` erhöhen, Direktinstallation (dort kein Hive vor dem Setup). Angemeldete
  Profile: kein Umbenennen von `start2.bin` (die Shell schriebe sie neu), Nachholen nur im Nachlauf und nur
  abgemeldet. Belege aus dem Gedächtnis (kein Internet im Auftrag) – Prüfung am Gerät über Ereignis 5016 vs. 4624.
- **Test-VMs mit Gastagent (I-041, Umsetzungs-Agent 19.11.2026):** einzige Ausnahme vom Grundsatz „keine
  virtio-Geräte“, nur als Option *Gastagent (nur Test-VMs)*, Standard aus; Häkchen auch beim Anlegen einer VM.
  Warnung beim Master als Rückfrage (*Trotzdem fortfahren*), nicht gesperrt. Gasttools mit eigenem Typ
  „virtio-win-Gasttools (Burn)“ (`/install /quiet /norestart`); andere Burn-Pakete bleiben bei `/quiet /norestart`.
  Bewusst **nicht**: Befehle aus dem Tool heraus in der VM, eigener Download der Gasttools, Gastagent bei Zwillingen.
- **Installer-Erkennung (Ä-043, Umsetzungs-Agent 18.11.2026):** Parameter nur vorbelegen, wo sie sicher sind; bei
  Setup Factory, Clickteam, Smart Install Maker, Actual Installer, CreateInstall, Ghost Installer, InstallScript,
  Qt IFW vor 4.0 und SFX-Archiven bewusst „Parameter fehlt“ mit dem vermuteten Parameter im Hinweis (ein falscher
  Parameter liesse den Installer am Gerät 60 min auf eine Eingabe warten). Quellen der Parameter aus dem Gedächtnis,
  nicht abgerufen (kein Internet im Auftrag) – Liste in [TECHNIK.md](TECHNIK.md). MSI ohne `msiinfo`/`msidump` mit
  eigenem Leser. *Neu erkennen* behält Ordnername und Schlüssel (gespeicherte Auswahlen bleiben gültig). MSIX:
  Abhängigkeiten (VCLibs …) nicht automatisch, sondern als eigene Einträge. Bewusst **nicht**: Installer ausführen,
  Antwortdateien aufzeichnen, SFX-Archive entpacken, Name von NSIS-Installern ohne Versionsinfo aus dem Skript raten
  (nur feste Registry-Werte).
- **Startreihenfolge nach der Direktinstallation (B-015, Umsetzungs-Agent 17.11.2026):** `install.cmd` setzt nur
  `{bootmgr}` an die erste Stelle; Firmware-Einträge der Setup-Partition werden bewusst **nicht** aus `{fwbootmgr}`
  entfernt (`bcdedit`-Ausgabe sprachabhängig und mehrzeilig, Agent-Stick mit gleichem Pfad, Eintrag evtl. von der
  Firmware neu angelegt). Keine zusätzliche `bcdboot`-Option. Details [TECHNIK.md](TECHNIK.md).
- **Software automatisch installieren (I-020, Entscheid Dominik 17.11.2026):** aus dem Ordner `Verteilen\Software` mit festen,
  getesteten Versionen statt winget (winget: neueste Version, Internet nötig, Spezialsoftware fehlt, unter Windows 10 ohne Store
  kaum nutzbar); in *OS installieren*, *Image zurückspielen* und Automatisierung. winget höchstens später als Ergänzung.
  Umsetzung (Umsetzungs-Agent 17.11.): Unterordner = ein Programm; Sammelordner werden nicht einzeln aufgeteilt,
  sondern lassen sich als **„nur kopieren“** markieren (Ordner auf den öffentlichen Desktop unter `Software\`).
  Startmechanismus wie I-039 (Startskript der lokalen Gruppenrichtlinie), installiert wird in einer **einmaligen
  geplanten Aufgabe als SYSTEM**, die das Startskript anlegt (10-Minuten-Grenze der Startskripte); bei der
  Direktinstallation zusätzlich Aufruf aus `SetupComplete.cmd` (auch Audit-Modus). Squirrel-Installer gelten als „nur
  von Hand“ (installieren nur für den angemeldeten Benutzer). Bewusst **nicht**: Ergebnis zurücklesen, winget,
  Deinstallieren. Details [TECHNIK.md](TECHNIK.md), „Software installieren“.
  **Abgelöst durch Ä-041 (Entscheid Dominik 18.11.2026):** Quelle ist nicht mehr `Verteilen\Software`, sondern die
  eigene **Software-Bibliothek** des Tools (NAS `Software-Bibliothek/` neben `Verteilen`, Extras → „Software-Bibliothek …“);
  `Verteilen\Software` bleibt Werkzeug-Ordner für *Ordner senden*. Umsetzung (Umsetzungs-Agent 18.11.): je Eintrag ein
  Ordner `<key>-<version>` mit Installer bzw. geladenem Ordner und Beschreibung `.okula.json`; Doppel = gleiche
  SHA-256 des ganzen Inhalts (gleicher Name, anderer Inhalt → `-2`); Aufräumen der I-020-Beschreibungen bei jedem
  Verbinden mit dem NAS (nur Dateien mit `"format": "okula-software"` direkt in `Verteilen\Software`); bei laufendem
  Demo-Gerät zeigt das Fenster die Bibliothek im Demo-Speicher. Bewusst **nicht**: automatisch übernehmen, ZIP entpacken,
  portable Tools erkennen.
- **Master-Einstellungen ohne Skripte (Ä-040, Entscheid Dominik 17.11.2026):** CopyProfile und Taskleiste übernimmt das Tool;
  am Master wird nur im Audit-Modus von Hand eingerichtet. Umsetzung (Umsetzungs-Agent 17.11.): Reihenfolge der Pins aus
  `NTUSER.DAT` mit eigenem, nur lesendem Registry-Leser (kein Hive-Schreiben, kein `LayoutXMLPath`);
  `LayoutModification.xml` ins Standardprofil **und** ins Administrator-Profil (CopyProfile ersetzt das Standardprofil);
  Programme ohne Startmenü-Eintrag als Verknüpfung unter Startmenü → *Okula*. Bewusst **nicht**: Startmenü-Kacheln
  (aus dem Profil nicht zuverlässig ableitbar), Bereinigen der Standard-App-Zuordnungen nach CopyProfile, Windows 11
  besonders behandeln (erst am Gerät prüfen). Details [TECHNIK.md](TECHNIK.md).
- **Windows anpassen (I-039, Entscheid Dominik 17.11.2026):** eigene Funktion wie *Ordner senden* (später als Häkchen
  in *Danach anpassen*, Direktinstallation und Automatisierung); Umsetzung über ein einmaliges Startskript beim nächsten
  Windows-Start; Vorlagen „Player“ und „Laptop“ fest vorgegeben; automatische Anmeldung gehört dazu. Bewusst **nicht**
  aus dem TuningPack: Utilman durch CMD ersetzen, Sicherheitscenter/Defender aus, Microsoft-Server sperren,
  Zeitsynchronisation aus, Admin-Freigaben aus, Gaming-/TCP-Tweaks, Entwicklermodus, Core Parking.
  Startmechanismus (Umsetzungs-Agent 17.11., Prompt liess die Wahl offen): **Startskript der lokalen
  Gruppenrichtlinie** (`System32\GroupPolicy`, nur Dateien, kein Hive-Schreiben); vorhandene Richtlinie wird ergänzt
  und nach dem Lauf wiederhergestellt. Begründung und verworfene Varianten: [TECHNIK.md](TECHNIK.md), „Windows anpassen“.
- **Software installieren an einem Gerät mit Windows (Ä-044, Umsetzungs-Agent 19.11.2026, Prompt liess „Neustart
  anbieten bzw. gleiches Verhalten wie Windows anpassen“ offen):** gleiches Verhalten wie *Windows anpassen* – das
  Tool startet nicht neu, Dialog und Hilfe nennen „Gerät neu starten (Agent-Stick abziehen)“. Kein eigener Agent-Befehl,
  der bestehende `software` (I-020) wird wiederverwendet.

- **Rückfrage beim Einschalten der Automatisierung (Ä-007, Entscheid Dominik 10.11.2026, Variante B):** bei jedem
  Einschalten von Hand (Häkchen *Auto*, Schalter im Reiter), egal ob verbunden. Keine Rückfrage beim Wieder-Einschalten
  nach 3 Tagen und beim Aufheben des Stopps ■; kein Eintippen des Gerätenamens (Variante C verworfen); Countdown
  30 s mit Esc bleibt. Schalter im Reiter lässt sich unvollständig nicht mehr einschalten (Umsetzungs-Agent: sonst
  startete eine später vervollständigte Einstellung ohne Rückfrage).
- **Projektübersicht (I-034) im Tool, nicht auf claude.ai** (Entscheid Dominik 10.11.2026): Daten live aus dem Repo (`~/recovery_tool_okula/docs`), Anzeige in Firefox über einen Webserver nur auf 127.0.0.1, Rückmeldungen in einer Datei ausserhalb von Git; die Projektleitung trägt sie auf Zuruf („neue Daten“) in TESTS.md/AENDERUNGEN.md ein und markiert sie als übernommen.
- **„Nach 3 Tagen wieder einschalten“ bleibt standardmässig an** (Automatisierung; Entscheid Dominik 31.10.2026).
- **Netzwerkstart nur für freigeschaltete Geräte:** Nur Geräte, die schon mit dem Agent-Stick liefen und
  freigeschaltet sind, bekommen eine PXE-Antwort. Andere Rechner im Netz bleiben unberührt, IP-Adressen vergibt
  weiterhin der bestehende DHCP-Server.
- **NAS-Passwort nie im Repo oder Export:** liegt nur root-lesbar in `/etc/okula-recovery/nas.cred`.
  Exporte mit Agent-Schlüssel haben Rechte 0600.
- **Nur Boot-Stick (keine Direktinstallation):** Nobara (Calamares), Zorin OS (ohne Autoinstall), Windows 32-Bit.
  Bewusst so belassen; Idee I-002 (Nobara/Zorin direkt installieren) am 31.10.2026 gestrichen ([PAPIERKORB.md](PAPIERKORB.md)).
- **Auf Zielgeräten wird nichts installiert:** Agent läuft im RAM (Stick oder Netzwerkstart).
- **Automatisches Zusammenführen nur bei sicherer Identität** (gleiche Board-UUID/Seriennummer); eine gleiche MAC
  allein reicht nie (geteilter USB-Netzwerkadapter).
- **Gerätename im Tool = Computername** bei Neuinstallation, Anpassen und Automatisierung; ändern = Gerät umbenennen.
- **Windows anpassen nur bei Master-Images (Sysprep)**; ein nicht generalisiertes Windows wird nicht verändert. (Wird mit I-003 neu geprüft.) Gilt für *Danach anpassen* (Name, Key); die Funktion „Windows anpassen …“ (I-039) ändert bewusst auch ein installiertes Windows.
- **Passwörter werden nicht gespeichert:** lokales Konto ohne Passwort, Windows verlangt es beim ersten Anmelden.
- **Kleinere Disk (Ä-002):** Anpassen auf dem Server als neues Image (Original bleibt); Zwischenspeicher zuerst
  Server-SSD, sonst NAS (Entscheid Dominik 31.10.). Nicht bei BitLocker/Rohkopie, Btrfs/XFS, LVM, logischen Partitionen.
- **Garantie (I-025):** Felder für Dell/HP vorbereitet (Entscheid Dominik 31.10.), Abfrage aktiv, sobald ein Schlüssel
  eingetragen ist; Lenovo öffentlich (inoffiziell, kann sich ändern), sonst „Garantie bis“ von Hand. Schlüssel nur beim
  Root-Helfer, der auch abfragt – das Tool sieht sie nie. Kein Dauer-Polling: Knopfdruck + einmal nach dem Erfassen.
- **Inventar-Export (I-013, angepasst Ä-016):** keine „Kunden“ – PDF je Ordner (Name wie in der Geräteliste, jeder
  Unterordner eigene Datei) oder auf Wunsch alle Geräte in einem PDF; CSV immer eine Datei. Windows-Key nie vollständig.
- **Win 11 nicht in der Geräteliste (Ä-017):** nur im Gerätefenster (Übersicht) und im Inventar-Export.
- **Windows 11 auf nicht unterstützter Hardware (Ä-021):** technisch möglich, Microsoft rät ab (kein Support,
  keine Update-Garantie, keine Herstellergarantie bei Schäden). Daher nur von Hand mit Warnung und Vermerk, nicht
  in der Automatisierung. Empfehlung: Gerät ersetzen, Windows 10 mit ESU oder Linux.
- **Keine Kunden (Entscheid Dominik 31.10.):** alle Geräte gehören Okula – Texte und Beispiele ohne „Kunde“
  (Ordner z. B. nach Standort/Abteilung).
- **Automatisierung wieder einschalten nach 3 Tagen** (Entscheid Dominik 31.10., vorher 24 h).
- **Demo nutzt nie das NAS (Entscheid Dominik 31.10., Ä-027):** alle Daten des DEMO-PC liegen im lokalen
  Demo-Speicher (`~/.config/okula-recovery/demo/`), auch wenn das NAS verbunden ist. Demo-Images nie auf echte
  Geräte, echte Images und Backups nie auf den DEMO-PC. Alte Demo-Images auf dem NAS werden nur ausgeblendet
  und zum Löschen angeboten, nicht automatisch gelöscht.
- **Bandbreite nur im Tool begrenzt (I-030):** Der Agent bleibt unverändert (kein neuer Stick); eine Grenze für
  alle Aufträge zusammen statt je Auftrag. NAS-Zugriffe des Servers werden nicht begrenzt.
- **VMs (I-001, Entscheid Dominik 06.11.2026):** im LAN sichtbar (Brücke `br0`, von `install.sh` angelegt – am Server
  installieren), Bildschirm im eigenen Fenster, Windows „nicht aktiviert“, OEM-Key nie übernehmen. Zwillings-VM:
  Seriennummer/UUID abgewandelt mit Kennzeichen, eigene MAC, letztes Image einspielen (Standard an). Details [VM.md](VM.md).
- **VM-Legacy mit Intel e1000 statt Realtek rtl8139** (I-001 Auftrag 1b, 06.11.2026): rtl8139 hat in Windows 10/11
  keinen mitgelieferten Treiber; rtl8139 bleibt nur für Linux wählbar.
- **Umsetzungsreihenfolge:** zuerst Agent (Fundament, ein neuer Stick reicht), dann Tool-Logik, zuletzt Oberfläche.
- **VM-Startreihenfolge Disk → Netzwerk mit Umstellung zur Laufzeit** (I-001 Auftrag 2, 06.11.2026, Umsetzungs-Agent
  nach Prüfung am Server; ersetzt den Prompt-Entscheid „fest Netzwerk → Disk“): OVMF startet nach grub-`exit`
  (Startart „lokal“) nicht von der Disk. Das Tool stellt die laufende VM nach dem Verbinden des Agents auf Disk
  zuerst um. Details [VM.md](VM.md).
- **Digitaler Zwilling: Netzwerkkarte immer Intel** (Projektleitung, 06.11.2026, I-001 Auftrag 3): Q35 → e1000e,
  i440FX → e1000, auch wenn das Gerät eine Realtek-Karte hat; die echte Karte steht in der Vorschau. Zweiter Zwilling
  desselben Geräts bekommt UUID `0c1a0001-…` usw. (Umsetzungs-Agent).

- **VM-Snapshots als externe Overlays, vom Tool verwaltet** (I-001 Auftrag 4, 06.11.2026, Umsetzungs-Agent nach
  Prüfung am Server): libvirt 11.3 legt externe Snapshots an und setzt sie zurück, das Löschen (block-commit) scheitert
  aber an AppArmor (`deny … w` für Backing-Dateien). Darum eigene Liste in den VM-Metadaten, Löschen per block-stream in
  einer angehaltenen Hilfs-VM. NVRAM und TPM-Zustand werden bewusst nicht mitkopiert (Secure Boot bleibt, BitLocker in
  Master-VMs aus). Löschen nur bei ausgeschalteter VM. Details [VM.md](VM.md).

## ✅ Erledigt – Änderungsprotokoll

Neueste zuoberst.

### 11.12.2026
- **Ä-060 – Übersicht-PDF mit Notizen und Hardwaretests** (Von: Dominik; Prompt
  [Ä-060](prompts/Ä-060-pdf-notizen-hwtests.md); Agent opus, $0.76). PDF „Geräteübersicht“: nach den Disks Abschnitt
  „Hardwaretests“ (Liste aller gespeicherten Tests, neuester im Detail mit Gesamturteil und Bereichen in Statusfarbe),
  dann „Notizen“; leere Abschnitte entfallen. Gemeinsame Bausteine in `hwreport.py`, Prüfprotokoll-PDF unverändert.
  Okuli: Diff, 1291 Tests mit Bildschirm, Muster-PDF HP ProBook angesehen.
- **I-049 – Gerätefenster: Übersicht als PDF** (Von: Dominik; Prompt [I-049](prompts/I-049-uebersicht-pdf.md); Agent
  opus, $1.42). Knopf „Als PDF …“ im Reiter Übersicht speichert ein A4-Datenblatt (Kopf mit Gerätename, Zeit, Ordner;
  alle Zeilen der Übersicht; Disks mit Seriennummer/„geschützt“; Fusszeile Seite n/m). Windows-Schlüssel nur maskiert.
  Zeilen aus einer gemeinsamen Funktion (`overview.overview_rows`) für Anzeige und PDF; ohne reportlab Knopf
  ausgegraut. Nicht im PDF: BitLocker-Schlüssel-Zeile, Tooltip-Details der PCI-Geräte. Okuli: Diff, 1289 Tests mit
  Bildschirm, Muster-PDF vom HP ProBook angesehen. Im Tool ungeprüft.

### 10.12.2026
- **Ä-059 – Automatisierung sichert OneDrive mit** (Von: Dominik, Rückfrage zu Ä-055; Prompt
  [Ä-059](prompts/Ä-059-automatisierung-onedrive.md); Agent opus, $0.65). Backup „Benutzerdaten“ der Automatisierung
  immer inkl. „OneDrive (lokale Kopie)“ (`automation.BACKUP_CATEGORIES`), damit bei Known Folder Move Desktop/Dokumente/
  Bilder nicht fehlen; Datei-Backup-Dialog (`DEFAULT_CATEGORIES`) unverändert. Beschriftung, Tooltip, Rückfrage, Hilfe,
  Test. Okuli: Diff, 1282 Tests mit Bildschirm. Am Gerät ungeprüft.
- **Ä-055 / Ä-057 / Ä-058 – Hinweise OneDrive, lokales Konto, gespeicherte Kennwörter** (Von: Dominik, HP ProBook
  Daniel; Prompt [Ä-055-057-058](prompts/Ä-055-057-058-hinweise-konto-backup.md); Agent opus, $3.43).
  **Ä-057:** „Lokales Konto anlegen (kein Microsoft-/Firmenkonto)“ in OS installieren, Boot-Stick, Image zurückspielen
  (Anpassen) und Automatisierung, grauer Hinweis Firmenkonto (Entra ID); Zusammenfassung „Konto: lokal „Name““ bzw.
  „Konto: bei der Einrichtung wählen“; `winunattend`-Logik unverändert. **Ä-055:** Datei-Backup prüft Windows-Benutzer
  (vorhandene Agent-Befehle `browse`/`estimate`): Desktop/Dokumente/Bilder fehlt oder leer und `OneDrive - *` vorhanden,
  „OneDrive (lokale Kopie)“ nicht angehakt → rote ⚠-Zeile mit Knopf „OneDrive mitsichern“; fester Hinweis „nur lokal
  vorhandene Dateien“. **Ä-058:** Hinweis „Gespeicherte Kennwörter … werden nicht übernommen – vorher notieren“ im
  Datei-Backup, bei OS installieren und Image zurückspielen, Zeile im Protokoll nach dem Zurückspielen eines
  Datei-Backups; Backup-Dialog nennt je Benutzer Dateien unter `Credentials` und `.rdp`-Dateien (Desktop/Dokumente).
  Kein neuer Agent-Stick. Okuli: Diff, 1281 Tests mit Bildschirm, GTK-Import. Am Gerät ungeprüft.
- **I-047 – Disks schützen (nie als Ziel)** (Von: Dominik, XI-M2 Master 1 mit Video-RAID; Prompt
  [I-047](prompts/I-047-disks-schuetzen.md); Agent opus, $2.71). Gerätefenster, Reiter Disks: Rechtsklick „Geschützt
  (nie als Ziel)“, Spalte 🔒; Aufheben mit Rückfrage, beides im Verlauf. Gespeichert als `protected_disks` (Kennung wie
  `disk_key`: Serie, sonst Modell|Grösse). Image zurückspielen/OS installieren blenden geschützte Disks aus,
  Automatisierung meldet „Zieldisk ist geschützt“, Fernsteuerung lehnt ab. Harte Prüfung im `JobManager` vor jedem
  schreibenden Auftrag (restore/install/linux) und in der Automatisierung. Kein neuer Agent-Stick. Okuli: Diff, 1262 Tests
  mit Bildschirm. Am Gerät ungeprüft.
- **I-048 – Windows anpassen: Laufwerksbuchstaben nach Volume-Bezeichnung** (Von: Dominik, XI-M2 „Content“ = D:; Prompt
  [I-048](prompts/I-048-laufwerksbuchstaben.md); Agent opus, $2.09). Neue Option „Laufwerksbuchstaben zuordnen“ (Betrieb)
  mit Zeilen `Bezeichnung=Buchstabe` (D–Z, geprüft); belegt ein anderes Volume den Buchstaben, weicht es auf den nächsten
  freien aus. In keiner Vorlage; auch in Automatisierung und Fernsteuerung (`letters`). Okuli: Rebase auf I-047, 1274
  Tests mit Bildschirm. Am echten Windows ungeprüft.
- **I-046 – Speicher-/RAID-Controller im Inventar** (Von: Dominik, XI-M2 Master 1 mit AVAGO MegaRAID; Prompt
  [I-046](prompts/I-046-speichercontroller.md); Agent opus, $1.13). Agent erfasst PCI-Klasse 01xx (SATA/AHCI, RST/VROC,
  RAID, SAS, NVMe) mit Treiber (gleicher Code wie Grafikkarten), jede Disk erhält ihren Controller aus
  `/sys/block/<disk>/device`. Gerätefenster: „Speicher-Controller (1 …)“ mit Treiber und Laufwerken, Hinweis bei RAID/SAS
  ohne Laufwerke („Ctrl+R“) bzw. ohne Treiber. Export unverändert (enthält auch keine Grafikkarten). **Neuer
  Agent-Stick nötig.** Okuli: Diff, 1251 Tests mit Bildschirm. Am Gerät ungeprüft.

### 09.12.2026
- **I-045 Abschnitt 2 – Fernsteuerung bedient die Oberfläche** (Prompt [I-045-2](prompts/I-045-2-fenster-klicks.md);
  Agent opus high, $3.46 + Nachbesserung $4.01). `ctl ui windows|tree|click|toggle|set|select|tab|menu|wait` über
  GTK-Objekte (`remote_ui.py`), Rechtsklick-Menüs abgefangen und ausgelöst, modale Dialoge blockieren nicht. Eigene
  Freigabe `"remote_ui": true` (Standard aus, auch fürs Lesen), Passwortfelder `***`, jede Aktion im Tool-Protokoll.
  Nachbesserung: abgefangenes Kontextmenü wurde vor dem Auslösen zerstört (floating reference). Okuli: GTK-Tests am
  Bildschirm 13/13 (8 Läufe), volle Tests 1239 grün in 3 von 4 Läufen – ein Lauf mit 1 Fehler, nicht wiederholbar
  (wackliger GTK-Test, beobachten). Am laufenden Tool ungeprüft.
- **I-045 Abschnitt 1b – Fernsteuerung startet Aufträge** (Prompt [I-045-1b](prompts/I-045-1b-auftraege-starten.md);
  Agent opus, $3.90). `job start install|restore <Gerät>` mit den Werten der Dialoge (`--feld wert`, `--json`), gleiche
  Prüfungen und Start-Funktionen wie die Dialoge (`restore_starter`, `install_starter`, neu `remotejobs.py`);
  `ctl job <ID> --wait` (Exit 0 nur bei Erfolg); Hilfs-Befehle `images`, `isos`, `templates`, `software`. Fehler
  ferngesteuerter Aufträge ohne Dialog (Verlauf, Tool-Protokoll, Ergebnis). Offen: `job start image|backup|filerestore`,
  `backups`; VM-Disk vergrössern liefert keine Auftrags-ID. Okuli: Diff, 1226 Tests mit Bildschirm. Am Server ungeprüft.
- **I-045 Abschnitt 1 – Test-Fernsteuerung (Kern)** (Von: Dominik, 09.12.; Prompt [I-045-1](prompts/I-045-1-fernsteuerung.md);
  Agent opus high, $3.24). Unix-Socket `~/.local/state/okula-recovery/steuerung.sock` (0700/0600, nur derselbe Benutzer
  per SO_PEERCRED), Standard aus; ein mit `OKULA_STEUERUNG=1` oder `"remote_control": true` in `config.json`. Befehle
  laufen im GTK-Hauptthread über dieselben Methoden wie die Oberfläche, Rückfragen nur mit `--confirm`; ändern nur an
  VMs und DEMO-PC (`remote_real_devices`). Befehle: status, device, jobs/job, job cancel, automation on/off/cancel,
  vm start/start-agent/shutdown/poweroff, vm snapshot list/create/revert, log tail; CLI `python3 -m okula_recovery.ctl`.
  Verlauf „(Fernsteuerung)“, neues Tool-Protokoll `protokoll.log`. Offen: `job start` (1b), Abschnitt 2 (Dialoge/Klicks).
  Kein neuer Agent-Stick. Okuli: Diff, 1208 Tests mit Bildschirm. Am Server ungeprüft (TESTS.md „I-045“).
- **Ä-056 – Energiesparen während der Einrichtung aus** (Von: Dominik, HP ProBook 09.12.; Prompt
  [AE-056](prompts/AE-056-energiesparen-einrichtung.md); Agent opus, $2.28). Direktinstallation: `okula-energie.cmd`
  (`C:\ProgramData\Okula`) merkt zuerst in specialize Bildschirm- und Standby-Zeit (Netz/Akku) des aktiven Plans und
  setzt sie auf 0; `SetupComplete.cmd` bzw. bei OEM-Schlüssel das Skript „Windows anpassen“ setzt sie vor den
  Einstellungen zurück (`power_never` gilt danach); Protokoll `C:\Windows\Temp\okula-aufraeumen.log`. Nicht beim
  Zurückspielen/Boot-Stick. Lücke: OEM-Schlüssel ohne „Windows anpassen“ setzt nicht zurück (wie B-013). Kein neuer
  Agent-Stick. Okuli: Diff, 1189 Tests mit Bildschirm. An der VM ungeprüft (TESTS.md „Ä-056“).
- **Ä-054 Paket 5 – Gemeinsame Formate** (Von: Okuli, 09.12.; Prompt [AE-054-5](prompts/AE-054-5-formate.md); Agent opus,
  $2.37). Neues Modul `fmt.py` (ohne GTK, auch auf dem Stick: `AGENT_MODULES`, Dominik einverstanden 09.12.) für Grössen und Zeitpunkte. Grössen
  überall dezimal mit einer Nachkommastelle („12.3 GB“, ab 1000 GB „1.2 TB“; vorher teils binär „KiB/GiB“).
  `nas.format_size`/`format_gb`, sechs `gb`/`_gb`-Kopien, `software._size`, `inventory_export._size` entfernt; drei
  `short_time`-Kopien und 15 Datumsformate über `fmt`. Hilfesuche: `textnorm.nfc` + `casefold`. Offen (Folgepaket):
  ~35 eingebaute GB-Rechnungen in Meldungen. Okuli: Diff, 1182 Tests mit Bildschirm. Klicktest TESTS.md „Ä-054 Paket 5“.
- **B-039 – Nur-lesend-Fallback von ntfs-3g erkannt** (Von: Dominik, HP ProBook 09.12.; Prompt
  [B-038/039](prompts/B-038-039-bitlocker-ntfs.md); Agent opus). `_mount_rw` erkennt den stillen Fallback (Ausgabe bzw.
  `ro` in `/proc/mounts`), hängt aus und meldet „Ruhezustand bzw. Schnellstart“ bzw. „nur lesend eingehängt –
  shutdown /s /f /t 0“; Hilfe ergänzt. Gleicher Auftrag: Diagnose B-038. **Neuer Agent-Stick und Netzwerkstart neu
  vorbereiten.** Okuli: Diff, 1177 Tests mit Bildschirm. Am Gerät ungeprüft (TESTS.md „B-039“).
- **B-037 – Reiter Automatisierung liest Software und Projekte im Hintergrund** (Von: Okuli, 09.12., Rest aus B-035;
  Prompt [B-037](prompts/B-037-automation-nas-hintergrund.md); Agent sonnet, $0.55). `AutomationTab.reload` liest nichts
  mehr im Hauptthread: ein `run_async` holt Software-Einträge und Projekte; bis dahin gespeicherte Auswahl mit Hinweis
  „wird vom NAS gelesen …“, „fehlt auf dem NAS“ erst danach. Veraltete Ergebnisse (neues `reload`, Reiter zu) werden
  verworfen. Okuli: Diff (Auswahl kippt während des Lesens nicht auf „Alle“), 1168 Tests mit Bildschirm.
  Prüfung [TESTS.md](TESTS.md) „B-035“.
- **B-036 – Image-Fortschritt blieb lange auf 0 %** (Von: Dominik, 09.12.; Prompt
  [B-036](prompts/B-036-partclone-fortschritt.md); Agent sonnet, $0.26 + $0.33 Nachbesserung). Agent-Stick läuft mit
  `de_CH`, partclone schrieb `Abgeschlossen:   1,00%`, `PROGRESS_RE` erwartete `Completed: 1.00%`. partclone startet in
  `imaging.py` (Erstellen und Zurückspielen) jetzt mit `LC_ALL=C`; Muster liest zusätzlich `Abgeschlossen:` und
  Dezimalkomma (alte Sticks), nie die Blockzeile `Complete:`; Zeilen über zwei Lesebläcke korrekt. Okuli: mit echter
  partclone-0.3.36-Ausgabe (deutsch) geprüft, 1160 Tests mit Bildschirm. **Neuer Agent-Stick bzw. Netzwerkstart neu
  vorbereiten nötig.** Prüfung [TESTS.md](TESTS.md) „B-036“.
- **B-035 – Gerätefenster fror beim Öffnen ein (bis 38 s), wenn das NAS beschäftigt war** (Von: Dominik, 09.12.;
  Prompt [B-035](prompts/B-035-nas-im-hauptthread.md); Agent opus, $0.91). Ursache: `demostore.is_demo_path` löste
  jeden Image-Pfad per `resolve()` auf dem CIFS-Mount im Hauptthread auf. Jetzt nur textuell normalisiert und mit dem
  einmal aufgelösten Demo-Speicher verglichen (Symlink im Demo-Pfad weiter erkannt); Sperren Demo ↔ echt unverändert,
  Tests für `..`, `demo2`, Symlink und „kein Dateizugriff“ (21 Images). Rest: B-037. Okuli: Diff, 1152 Tests mit
  Bildschirm. Prüfung [TESTS.md](TESTS.md) „B-035“.
- **Ä-054 Paket 6b – Hintergrundarbeit über `run_async`** (Prompt [AE-054-6b](prompts/AE-054-6b-hintergrundarbeit.md);
  Agent opus, $1.27). Backup-Dialoge (`_bg` entfällt), ISO-Prüfsummen, Disks laden (Installation, Image), NAS-Kopie,
  ISO-Download (PXE, Stick) nutzen `uikit.run_async`. Ausgelassen, weil sonst Verhalten abweicht: ISO-Upload (Fehler
  je Datei), `restore_dialog` (Images laden, Anpassen/Vergrössern prüfen). `test_gtk_callbacks` prüft auch `done` von
  `run_async`. Okuli: Diff, 1149 Tests mit Bildschirm. Klicktest [TESTS.md](TESTS.md) „Ä-054 Paket 6b“.
- **Ä-054 Paket 6a – Helfer Oberfläche** (Von: Okuli, 09.12.; Prompt [AE-054-6a](prompts/AE-054-6a-helfer-oberflaeche.md);
  Agent sonnet, $0.87). Neue Helfer in `uikit.py`: `menu_item`, `hint`, `esc`, `append_log`; vier Menü-`add` in `ui.py`,
  fünf Hinweis-Varianten, zwei `_esc` und sieben Log-Varianten umgestellt, `automation_tab` verdrahtet über `_wire`.
  „Nicht gestartet“ (5 Stellen) schreibt den Fehler zusätzlich mit Stack ins Log; Begründungs-Kommentare (A 6.1, 6.3).
  `settings_dialogs._info` bewusst unverändert (nicht grau). Neu `tests/test_uikit.py`. Okuli: Diff je Stelle,
  1147 Tests mit Bildschirm grün, pyflakes3 ohne Meldung. *Offen:* Hintergrundarbeit (A 4.6, 6.2) = Paket 6b.
- **Ä-054 Paket 4 – Konstanten statt magischer Zahlen** (Von: Okuli, 09.12.; Prompt
  [AE-054-4](prompts/AE-054-4-konstanten.md); Agent sonnet, $1.20). Fortschrittsintervall (`wire.PROGRESS_INTERVAL`),
  Socket- und Prozess-Timeouts (`TIMEOUT_*`), Byte-Grössen (`GB`, `GIB`, `MIB`, Chunk-Grössen), Fortschrittsanteile,
  UI-Timer und Temperaturgrenzen (`hwtest`) benannt; `MIN_DISK` → `MIN_DISK_INSTALL` (`winsetup`) bzw. `WIN11_MIN_DISK`
  (`win11`). Werte und Texte unverändert (Okuli: Diff Zeile für Zeile, 1142 Tests, pyflakes3 ohne Meldung).
  *Offen für ein Folgepaket:* Bereichsarten in `ui.py` (A 7.2, vor der Aufteilung von `ui.py`), LNK-/Hive-Offsets in
  `winprofile.py` (B 7.7), C 7.6, Reste von B 7.5/7.6 (mehrfache `MIB` → Paket 5).
- **B-034 – Wackeltest `test_b_without_real_beacon_mac`** (Von: Okuli, 09.12.; Prompt
  [B-034](prompts/B-034-wackeltest-erkennung.md)). *Ursache (Test, nicht Code):* Seit Ä-048 Teil 3 prüft der Lauf
  zuerst im Hintergrund das NAS (Phase „checking“). Nimmt das Inventar die vorläufige Zuordnung zu A zurück, bevor der
  Lauf-Thread diese Prüfung beendet hat, endet der Lauf von A ohne Countdown als `cancelled` – richtig, aber der Test
  wartete fest auf einen abgebrochenen Countdown (`cancelled == [True]`). Bestätigt mit verzögerter NAS-Prüfung
  (schlägt dann immer fehl); 20 Läufe unter Last ohne Verzögerung waren hier alle grün, die Lücke ist also eng.
  *Neu:* `SameFactoryIdSequenceTest.b_without_real_beacon_mac` prüft das Sicherheitsziel: B eigener Eintrag, Verlauf
  von A „Automatisierung im Tool abgebrochen“, Lauf von A `cancelled` oder nicht vorhanden, höchstens ein Countdown
  und dieser abgebrochen, kein Auftrag für A, B danach ohne vorläufige Zuordnung. Dazu zwei feste Abläufe ohne
  Wartezeiten: Abbruch während der NAS-Prüfung (`FakeNas` aus `test_automation_nas`, kein Countdown) und während des
  Countdowns (Countdown auf der IP von B abgebrochen). Übrige Tests in `test_erkennung.py`/`test_automation_nas.py`
  ohne dieses Muster (dort kein Abbruch von aussen bzw. NAS-Prüfung per Event festgehalten). Klasse 30× hintereinander
  unter Last (zwei parallele Suite-Läufe) grün, ganze Suite grün. Nur Tests geändert, kein neuer Agent-Stick.
- **Ä-054 Paket 2 – Kommentare** (Von: Dominik/Okuli, 08.12.; Prompt [Ä-054 Paket 2](prompts/AE-054-2-kommentare.md),
  Befunde [REVIEW-2026-12-08.md](REVIEW-2026-12-08.md) A 3.x, B 3.x, C 3.x, T-5). Ä-054 bleibt offen (weitere Pakete).
  Nur Kommentare und Docstrings, Verhalten unverändert. *Code:* Auftragsnummern (B-/Ä-/I-, „Ae-“, R-ui/agent/client/win
  n) aus Kommentaren und Docstrings in `okula_recovery/` entfernt – vorher rund 880 Nennungen auf rund 600 Zeilen,
  übrig 1 (Text der `--help`-Ausgabe in `bitlocker_keys.py`, Programmtext, nicht angefasst). Grund in einem Satz
  behalten, wo er nicht offensichtlich ist; Geschichte („Früher …“, Befunddaten, Uhrzeiten, Quellen) auf den Ist-Zustand
  gekürzt – die Fakten standen schon in `TECHNIK.md`/`VM.md` (geprüft, nichts nachgetragen). Berichtigt: `distribute.py`
  (Software „seit/wie vor Ä-051“), Kommentar zu `AMBIGUOUS_FILE` an die richtige Zeile, Spalten-Kommentar in
  `bios_tab.py` zum `ListStore`, feste Zahlen in Docstrings durch Konstantennamen (`vm.SHUTDOWN_TIMEOUT`,
  `WAIT_SECONDS`, `GUEST_PING_EVERY`, `RENAME_ATTEMPTS × RENAME_PAUSE`), Docstring `winprofile._utf16_positions`
  (liefert Versatz, nicht Byte-Position; Umbenennen → Paket 8). Kein „siehe AENDERUNGEN.md“ nötig geworden.
  *Skripttexte (eigener Commit):* IDs aus den Kommentaren der erzeugten PowerShell-/cmd-Texte in `wintweaks.py`,
  `software.py`, `winsetup.py` gestrichen (48 Zeilen); keine Meldungs- oder Log-Texte geändert;
  `test_offline_tweak` prüft den neuen Kommentartext. *Tests:* IDs in Kommentaren/Docstrings von ~60 Testdateien durch
  Sachbeschreibung ersetzt; Testnamen unverändert (Paket 9); übrig nur Testdaten/erwartete Werte (`test_projekt.py`,
  `test_startmenue_neuinstallation.py` prüft „B-022“ in den Docs). *Nicht gemacht:* verzögerte Importe begründen (C 3.6,
  Grund nicht belegt). *Prüfung:* 1140 Tests grün, `pyflakes3` ohne Meldung; AST-Vergleich per Skript in dieser
  Umgebung nicht ausführbar (Ad-hoc-Python gesperrt) – ersetzt durch Durchsicht von `git diff -U0` (nur Kommentar- und
  Docstring-Zeilen, an Code-Zeilen nur angehängte Kommentare). Agent-Stick: nur Kommentare geändert, neuer Stick nicht nötig.

### 08.12.2026
- **Ä-054 Paket 1 – toter Code** (Von: Dominik/Okuli, 08.12.; Prompt [Ä-054 Paket 1](prompts/AE-054-1-toter-code.md),
  Befunde [REVIEW-2026-12-08.md](REVIEW-2026-12-08.md)). Ä-054 bleibt offen (weitere Pakete). Verhalten unverändert;
  `okula_recovery/` 300 Zeilen entfernt, 55 neu (Tests: 170 entfernt, 89 neu), Tests 1144 → 1140. *Werkzeuge:* `pyflakes3 okula_recovery tests`
  ohne Meldung (vorher 16: ungenutzte Importe, f-String ohne Platzhalter in `pxelog`, Typ-Hinweis `"jobs.Job"` in
  `usbjobs` → `TYPE_CHECKING`, `reportlab`-Probe → `importlib.util.find_spec`); `vulture --min-confidence 60` ohne
  echten toten Code mehr – übrig sind Framework-Hooks (`do_GET`/`do_POST`/`do_HEAD`, `log_message`, `server_version`,
  `daemon_threads`, `do_activate`, SSL-Attribute in `wire.py`), Spaltenindizes in `range()`-Zuweisungen (`C_SHOW`,
  `B_BYTES`) und in Tests bewusst abgeschaltete geerbte Tests (`test_x = None`). *Entfernt:* ungenutzte Konstanten,
  Felder und Funktionen (u. a. `SYNC_ABSENT`, `REBOOT_CODES`, `RECOVERY_KEY_RE`, `biosread.MODULES/VENDOR`,
  `app_patterns`, `Option.capabilities`, `PE.overlay_end`, `Cfb.names`, `usbguard.guarded`, `Job.ended`,
  `Folder.depth`, `UsbDisk.transport`, `office_versions`, `Throttle.flushes`), ungenutzte Parameter
  (`encode_password(kind)`, `_grub_copies(part)`, `netboot(progress)`, `_demo_menu(img_type)`), leerer Zweig in
  `win11.check`, unerreichbares `except` in `pxestatus`, Wrapper `section()` in `automation_tab`, lokale Importe in
  `uikit` nach oben, `getattr/hasattr` auf `store`/`demo_item`/`image_store` in `ui.py`, veraltete `noqa`.
  *Nur von Tests benutzt:* `network.py` auf `local_interfaces`/`parse_ip_addr` gekürzt (Scan weg), `folder_color` in
  `archive`/`oslib`, `vm_device`, `normalize_macs`, `usbjobs.running`, `_pe_sections`, `deploy.TWEAK_PS1`;
  `software.detect_bytes` als Testhilfe nach `tests/test_installerinfo.py`; Tests auf die produktiven Funktionen
  umgestellt. *Bewusst behalten:* `HangWatch.stop/.reported` und `PxeStatus.queries` (Testhilfen, im Code vermerkt),
  `imaging.parse_disks(types=, skip=)`, `software._has`, `filebackup.Report/ImagingError` (Aliase, Paket 8).
  *Altlast (Entscheid Dominik 08.12.):* Wiederherstellen von SyncForegroundPolicy (Agents mit B-019) im Startskript
  und im Notfall-`.cmd` entfernt (B 1.15); der Startmenü-Zweig „ohne Marke“ in `START_CLEAN` bleibt, weil er auch bei
  `offline_error` läuft, ebenso das Entfernen des alten REG_SZ-Werts `ConfigureStartPins` (betrifft Windows-
  Installationen, nicht Sticks). Migration alter Demo-Installer (vor Ä-041) in `demostore` entfernt (C 1.9).
  *Agent-Stick:* `network.py` und `deploy.py` liegen auf dem Stick, Verhalten gleich – neuer Stick nicht zwingend.
- **Ä-054 Paket 3 – Hilfetexte** (Von: Okuli aus [REVIEW-2026-12-08.md](REVIEW-2026-12-08.md) A 7.5 und A 3.6; Prompt
  [Ä-054-3](prompts/AE-054-3-hilfetexte.md)). *Neu:* Die Hilfetexte `CHAPTERS` stehen unverändert (Zeichen für Zeichen)
  als reine Daten in `okula_recovery/help_text.py` (ohne GTK); `help_window.py` enthält nur noch das Fenster (~90
  Zeilen) und importiert `CHAPTERS` von dort – `from okula_recovery.help_window import CHAPTERS` geht weiter.
  Doppeltes `set_line_wrap(True)` entfernt (`wrap=True` steht schon im Konstruktor). `tests/test_help.py` importiert
  `CHAPTERS` direkt aus `help_text` statt per `ast`; `test_neustart` und `test_startmenue_neuinstallation` lesen den
  Hilfetext aus `help_text.py`. Pfad in `CLAUDE.md`, `PROJEKTLEITUNG.md` und `prompts/VORLAGE.md` angepasst.
  `install.sh` kopiert das ganze Paket, nichts zu ergänzen. Verhalten unverändert, kein neuer Agent-Stick nötig.
- **Ä-047 – „Sperrbildschirm aus“ in der Vorlage Clean** (Von: Dominik/Okuli, 25.11.; Prompt
  [Ä-047](prompts/AE-047-clean-sperrbildschirm.md)). *Neu:* `TEMPLATES["Clean"]` enthält `lockscreen_off`
  (Windows Spotlight zeigt auf dem Sperrbildschirm Werbung und Tipps). *Gespeicherte Auswahlen:* `wintweaks.choice`
  schreibt zusätzlich `"stand": 2` (`CHOICE_STAND`). Eine Auswahl ohne `stand` (vor dem Update gespeichert, z. B. in
  den Einstellungen oder Vorlagen der Automatisierung), deren Häkchen genau der früheren Clean-Fassung entsprechen
  (`TEMPLATES_BEFORE`), hebt `clean_choice` auf die heutige Vorlage – sie gilt als „Clean“ und enthält den
  Sperrbildschirm. *Begründung:* Ohne Stand-Merkmal wäre eine künftig bewusst abgewählte Sperrbildschirm-Option nicht
  von einer alten, unveränderten Auswahl zu unterscheiden und würde bei jedem Laden wieder dazukommen; mit `stand`
  bleiben neu gespeicherte und alte geänderte Auswahlen, wie sie sind. Bei Windows Home wirkt der Baustein evtl. nicht
  (bestehende „Hinweis:“-Zeile, B-022/B-023). Hilfe (F1) *Windows anpassen* und TECHNIK.md ergänzt. Tests:
  `test_wintweaks` (Clean-Inhalt), `test_anpassen_aufsetzen` (alte Auswahl → „Clean“, geänderte bleibt „geändert“,
  Einstellungen der Automatisierung). Kein neuer Agent-Stick nötig. Prüfung: [TESTS.md](TESTS.md) „Ä-047“.
- **B-033 – Baugleiche Geräte mit gleicher Werks-UUID nicht still zusammenführen** (Von: Okuli aus Ä-048, 08.12.;
  Prompt [B-033](prompts/B-033-gleiche-uuid.md)). *Ursache:* `DeviceStore.match` nahm einen Eintrag schon bei
  gleichem Schlüssel (UUID bzw. Hersteller+Seriennummer) oder gleicher Agent-ID (= Board-UUID); mehrdeutig wurden
  Kennungen nur, wenn der Eintrag gerade über einen anderen Agent verbunden war (B-001). War A offline, landete B bei A,
  `register` hängte Bs MACs/Disks an A – beim nächsten Anschliessen kannte `mac_mismatch` die MAC, die Automatisierung
  von A hätte auf B laufen können. Dazu ordnete `ui._device_for_agent` per Cache `device_of_agent` jeden Beacon der
  Agent-ID dem zuletzt erkannten Gerät zu.
  *Neu:* Treffer nur über Schlüssel oder Agent-ID gelten nicht, wenn Eintrag und Inventar echte MACs bzw. eindeutige
  Disk-Seriennummern kennen und keine übereinstimmt → eigener Eintrag („Name (2)“, Verlauf „Erfasst – gleiche Kennung
  ab Werk wie „…“, eigener Eintrag“, Hinweis in der Statuszeile und im Verlauf von A), UUID/Seriennummer und
  `agent:<ID>` in `mehrdeutig.ids`, Schlüssel von A wechselt (meist auf die MAC), MACs/Disks/Inventar von A bleiben.
  Passende Disk (anderer USB-Adapter) oder passende MAC (Disk getauscht) → dasselbe Gerät wie bisher; nicht prüfbar →
  wie bisher. Mehrdeutige bzw. Platzhalter-Agent-IDs ordnen nie allein zu (`DeviceStore.agent_ambiguous`): beim
  Beacon keine vorläufige Zuordnung bis zum Inventar, kein Countdown. Falsche vorläufige Zuordnung beim ersten
  Anschliessen: `fetch_inventory` bricht die Automatisierung des falschen Geräts ab (`cancel`/`offline`);
  `mac_mismatch` bleibt zweite Sicherung. VMs des Tools unverändert. Bestehende Fehlzusammenführungen bleiben (keine
  Vermutung über MAC-Hersteller). Hilfe *Geräte verwalten*, [TECHNIK.md](TECHNIK.md) „Geräte“. Tests
  `test_devices.SameFactoryIdTest`, `test_erkennung.SameFactoryIdSequenceTest` (Folge B, A, B),
  `UiSameFactoryIdTest`. Kein neuer Agent-Stick. Prüfung [TESTS.md](TESTS.md) „B-033“.
- **Ä-048 Teil 3 – Software-Bibliothek während Übertragung, NAS-Zugriffe im Hintergrund** (Von: Okuli/Review 25.11.;
  Prompt [AE-048c](prompts/AE-048c-robustheit-rest.md)). Damit ist **Ä-048 erledigt**.
  *Software-Bibliothek (Rest aus B-026):* `Job.uses` und `JobManager.use` – ein Auftrag meldet weitere gelesene Pfade
  an, `in_use`/`busy_paths` prüfen sie wie `Job.source`. Software installieren (Ä-044), Zurückspielen mit Software
  (auch „VM-Disk vergrössern und zurückspielen“ über `_StepProgress.use`), OS installieren mit Software und
  Automatisierung sperren die gewählten Programme ab Start (`software.entry_paths`, Office-Auswahl „<Eintrag>|…“
  ohne Optionen) und nach dem Auflösen zusätzlich die tatsächlich übertragenen Einträge (neue Version statt
  gespeicherter). `software.delete`/`update`/`redetect` mit `busy` → `software.BusyError`; nur die Info bleibt
  änderbar. Fenster Software-Bibliothek: Löschen und Neu erkennen prüfen vor der Rückfrage und nochmals beim Ausführen,
  Bearbeiten und Zellen beim Speichern (`software_ui.library_busy` → `jobs.busy_check`). Meldung „„…“ wird gerade von
  „<Auftrag>“ auf „<Gerät>“ verwendet – erst nach Ende löschen oder ändern.“; die Meldung von B-026 (Reiter Dateien,
  Images) nennt jetzt ebenfalls das Gerät. Laden (auch Ziehen) legt immer einen neuen Eintrag an bzw. erkennt Doppel –
  ersetzt nie einen bestehenden, dort ist keine Sperre nötig.
  *Automatisierung (R-ui):* `automation.nas_problems` (Image vorhanden, Master) getrennt von `problems`; `problems(…,
  found)` liest mit übergebenem Ergebnis nichts vom NAS. `Engine.consider` liest nie vom NAS: neuer Lauf beginnt in der
  Phase „checking“ („Automatisierung: Image auf dem NAS wird geprüft …“), der Lauf-Thread prüft und startet erst dann
  den Countdown; fehlt das Image, wird der Lauf stumm verworfen wie bisher. Ergebnis je Gerät zwischengespeichert
  (`Engine.nas_check`, 30 s, eine Prüfung zur Zeit, danach `on_change`); `Engine.text`, Reiter *Automatisierung*
  („Noch nötig“, Einschalten) und Häkchen *Auto* lesen nur diesen Zwischenspeicher (`Engine.problems`).
  *Ordner senden:* Dialog liest Einträge und Projekte im Hintergrund (`distribute.listing`, legt fehlende Ordner an),
  bis dahin „wird gelesen …“ und *Senden* gesperrt; Fehler → Meldung, Dialog schliesst. *Test Files* direkt:
  `distribute.ensure` per `run_async`. Hilfe (F1) *Software installieren*, *Automatisierung*, *Ordner senden*,
  *Images verwalten* und *Probleme lösen* ergänzt. Tests `tests/test_software_sperre.py`,
  `tests/test_automation_nas.py`. Kein neuer Agent-Stick. Prüfung [TESTS.md](TESTS.md) „Ä-048 Teil 3“.
  Nicht geändert: Reiter *Automatisierung* liest beim Öffnen die Einträge unter Software und Content weiterhin direkt
  (nicht Teil des Auftrags).
- **Ä-048 Teil 2 – Robustheit Tool und Oberfläche** (Von: Okuli/Review 25.11.; Prompt
  [AE-048b](prompts/AE-048b-robustheit-tool.md)). Ä-048 bleibt offen (Teil 1 Agent/Windows, Software-Bibliothek).
  *NAS im Hintergrund (R-ui 2):* neues Modul `hintergrund.py` – `NasMount` hält den Zustand der letzten
  `refresh_nas_status`-Abfrage, `_nas_root()` liest nur noch diesen Wert (kein `os.path.ismount` im Hauptthread);
  hängt eine Abfrage über 60 s, gilt das NAS als nicht verbunden („NAS antwortet nicht“), eine Anfrage während einer
  laufenden Abfrage löst danach genau eine weitere aus. Master/Demo im Kontextmenü aus dem letzten Scan
  (`_image_info`), Herkunft des Images (Image prüfen → Verlauf, Master markieren → I-041-Warnung) und das Schreiben der
  Master-Markierung per `run_async`; `is_demo_image` und `image_source_device` entfallen.
  *Laufnummer (R-ui 4):* `refresh_images` und `open_folder` verwerfen Ergebnisse älterer Läufe
  (`hintergrund.Laufnummer`). *R-ui 3:* „Ordner senden“ – `distribute.ensure` mit `OSError` → Meldung.
  *Kleines:* Wake-on-LAN erst senden, dann „Agent beim nächsten Start“ vormerken (R-ui 5); vor `execve` nach dem
  Import Demo-Gerät beenden (R-ui 6); Drag-and-Drop überspringt nicht umwandelbare URIs, `Gtk.drag_finish` immer
  (R-ui 7); `vm_power` → `vm_shutdown` ohne toten Reboot-Zweig, Durchreicher `windows_disk` und
  `getattr(self, "_image_tree")` weg (R-ui 8). Kaputte Schlüsseldatei: beim Start Meldung „Schlüssel für die
  Agent-Sticks nicht lesbar“, Tool endet (früher Absturz in `MainWindow.__init__`). Verlauf von Hand gestarteter
  Aufträge und „VM-Disk vergrössern“: Fehler nicht mehr als „abgebrochen“ überdeckt (wie B-028).
  *Geräte-Erkennung (R-client 6):* neue Geräte nur nach erfolgreichem Inventar-Abruf mit dem Schlüssel – kein Eintrag
  mehr aus dem Beacon (auch nicht für Sticks ohne Steuerdienst; Hinweis in der Statuszeile, neuer Versuch nach 30 s);
  `discovery.BeaconLimit` höchstens 20 Beacons je IP in 10 s (mehr: kein Ack, nicht ausgewertet), höchstens 1024
  verfolgte IPs; höchstens 256 verbundene Agents (`discovery.room_for`); Steuer-Port nur 1024–65535.
  *Falsches Gerät (R-client 3):* geprüft – der B-001-Fall war **nicht** abgefangen (Gerät A offline → `store.match`
  trifft A über die Agent-ID, Countdown startet sofort). Neu: `automation.mac_mismatch` – meldet der Agent eine echte
  MAC, die das Gerät nicht kennt, startet die Automatisierung nicht (Verlauf, letzter Fehler, nichts gelöscht);
  mehrere gleiche Treffer der Zieldisk (`matching_disks`, baugleiche Disks ohne Seriennummer) → Fehler, nichts
  gelöscht. Hilfe *Probleme lösen* ergänzt. Tests `tests/test_hintergrund.py`, `tests/test_ui_klein.py`,
  `tests/test_erkennung.py`. Kein neuer Agent-Stick. Prüfung [TESTS.md](TESTS.md) „Ä-048 Teil 2“.
- **B-032 – Fenster friert beim Netzwerkstart-Vorbereiten ein; Absturz- und Hänger-Protokoll** (Von: Dominik,
  08.12.; Prompt [B-032](prompts/B-032-einfrieren-netzwerkstart.md)).
  *Protokoll:* neues Modul `absturz.py` – `~/.local/state/okula-recovery/absturz.log` (unter sudo im Home von
  `SUDO_USER`), `faulthandler`, `sys.excepthook`/`threading.excepthook` mit Zeitstempel, Version und Thread,
  Hänger-Wächter (Hauptschleife > 10 s still → Stacks aller Threads, danach „wieder frei nach N s“), Rotation ab 1 MB
  auf `absturz.log.1`; Hilfe *Probleme lösen*.
  *Ursache (aus dem Code, ungemessen):* `MainWindow.netboot_ready` rief `pxe.read_state()` und `pxe.is_active()`
  (`systemctl`-Prozess, ohne Timeout) direkt im GTK-Hauptthread auf – über `update_device_rows` →
  `update_power_buttons` → `reboot_why` bei jedem Beacon, jedem Auftragsfortschritt und alle 5 s, sobald eine VM gewählt
  bzw. ein VM-Gerätefenster offen ist; dazu `sync_netboot`, `pxe_dialog.update`, Gerätefenster. Während „Vorbereiten“
  (ISO entpacken, initrd bauen) ist die Platte voll ausgelastet, jeder Prozessstart dauert lange → Hauptschleife dauernd
  belegt. Neu: `pxestatus.NetbootStatus` liest im Hintergrund (nie zwei Abfragen gleichzeitig), die Oberfläche nur den
  letzten Stand; `pxe.is_active` mit 10 s Timeout. *Vorsorglich:* `run_helper` drosselt die Ausgabe des Root-Helfers
  (`helperlauf.Throttle`, höchstens ~10 Rückrufe/s, Logzeilen gesammelt) – beim Vorbereiten selbst kommen nur ~10
  Zeilen (xorriso/mksquashfs/apt laufen mit `capture_output`), das war also nicht die Ursache. NAS-Status und VM-Abfrage
  liefen schon im Hintergrund. Tests `tests/test_absturz.py`, `tests/test_helperlauf.py`, `tests/test_pxestatus.py`.
  Kein neuer Agent-Stick. Prüfung [TESTS.md](TESTS.md) „B-032“; bleibt das Fenster trotzdem hängen, zeigt
  `absturz.log` die Stelle.
- **Ä-048 Teil 1, B-023, B-024 – Robustheit Agent und Windows-Skripte, Hinweise im Protokoll Windows** (Von: Okuli
  (Review), 25.11.; Prompt [Ä-048](prompts/AE-048-robustheit-agent-windows.md); [REVIEW-2026-11-25.md](REVIEW-2026-11-25.md)
  R-agent 1–9, R-win 5–9). **Agent:** `wininstall._split` beendet `wimlib-imagex` bei Abbruch oder Sendefehler
  (`kill` + `wait`, Meldung „Verbindung zum Tool unterbrochen – Aufteilen abgebrochen“); `_umount` prüft den
  Rückgabewert und protokolliert Fehler. Steuerdienst: Handshake-Timeout 15 s, `accept()`-Fehler beenden den Dienst
  nicht mehr (`accept_loop`), höchstens 32 Verbindungen gleichzeitig. Neustart/Herunterfahren prüft unmittelbar vor
  `systemctl` erneut die Disk-Locks (`planned_power`; sonst Meldung am Bildschirm und in der Spalte Status).
  `deploy.deliver` legt den alten Desktop-Ordner zurück, wenn das Ersetzen scheitert; `tweak_offline` meldet Fehler
  beim Umbenennen bzw. bei der Marke als `offline_error`. `target_marker` über `_safe`, Fehlertexte ohne
  Listenklammern, Bildschirm-Meldungen (`JobState.notice`) thread-sicher, erste Partition ab `1MiB` (4Kn-Disks),
  Disk-Präfix `/dev/sda` trifft nicht mehr `/dev/sdaa1` (`agent.on_disk`). **Windows-Skripte:** Erfolgs-Rückgabewerte
  als Int32 gespeichert und gelesen (3221225477 → -1073741819); Zeitüberschreitung beendet den Prozessbaum
  (`taskkill /T /F /PID`). R-win 1–4 waren mit B-028 erledigt. **B-024:** OneDrive-Rückgabewert ≠ 0 → Prüfung, ob
  OneDrive noch installiert ist (Uninstall-Einträge HKLM und je Benutzer, `Microsoft OneDrive\OneDrive.exe`); ja →
  „Hinweis: OneDrive ist noch installiert …“, nein → ok „Rückgabewert ohne Folgen“. **B-023:** Startmenü-Baustein
  ohne langen Pro/Home-Hinweis, wenn das Bereitstellungspaket installiert wurde; *Wiederinstallation von Werbe-Apps
  sperren* ohne Hinweis, wenn derselbe Lauf das Paket installiert oder es schon installiert ist
  (`Get-ProvisioningPackage`). Die Zeile „Vor dem ersten Start gesetzt“ schreibt nicht mehr `install.cmd` (ASCII,
  toter Verweis), sondern das PowerShell-Skript mit Umlauten aus der Marke `ProgramData\Okula\setup-offline.ok`.
  Hilfe (F1) „Geräte verwalten“ (Herunterfahren), „Software installieren“ (Rückgabewerte, Zeitüberschreitung),
  „Windows anpassen“ (Startmenü-Hinweis, OneDrive), „Windows / Linux installieren“ (erste Protokollzeile). Tests `tests/test_ae048_agent.py`, `tests/test_ae048_win.py`,
  `tests/test_ae048_hinweise.py`. **Neuer Agent-Stick und Netzwerkstart neu vorbereiten nötig.** Prüfung
  [TESTS.md](TESTS.md) „Ä-048 Teil 1“.

Ältere Einträge (bis 26.11.2026) im [Archiv](AENDERUNGEN-archiv.md). Hier bleiben nur die letzten zwei Arbeitstage;
ältere Tage verschiebt die Projektleitung bei der Abnahme ins Archiv (neueste zuoberst).
