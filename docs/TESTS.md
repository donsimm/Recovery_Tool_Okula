# Prüfliste – was geprüft ist und was am realen System noch offen ist

Stand: 25.11.2026 (Übersicht der offenen Prüfungen unten). Abhaken mit `[x]`, Probleme mit Datum und Fehlermeldung darunter notieren.
Sichtung 09.12.2026: bestätigte Punkte als „✔ belegt“ abgehakt, überholte und doppelte nach
[TESTS-archiv.md](TESTS-archiv.md) verschoben (mit Belegen).

Legende **Geprüft:** **A** = automatischer Test (Loop-Disks/QEMU, `python3 -m unittest`, 864 Tests am 25.11.) ·
**V** = Oberfläche in der Vorschau geprüft (virtuelle Anzeige, Screenshot) · **R** = von dir am realen System
bestätigt.

## Vorbereitung am neuen Server (einmal, vor allen Tests)

> **Ab Version 0.2.0 (I-024 und Ä-002): Agent-Stick neu erstellen und Netzwerkstart neu „Vorbereiten“** – der neue
> Agent erfasst TPM/Secure Boot.

- [x] Update: `cd ~/recovery_tool_okula && git pull && sudo ./install.sh`, Tool neu starten – ✔ 10.11.
- [x] Einstellungen vom alten Server importiert (NAS-Passwort und ggf. Garantie-Schlüssel Dell/HP einmal neu eingeben) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Agent-Stick neu erstellen** (neuer Agent mit Anpassen, Ordner senden, Countdown) – alte Sticks können das nicht – ✔ 10.11.
- [x] Netzwerkstart: Tools → Netzwerkstart (PXE) → **Vorbereiten**, dann Einschalten – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Firewall: `sudo nft list ruleset` – leer = nichts zu tun – ✔ 09.12. (Okuli: nicht leer, aber nur Tailscale/Docker-Regeln, alle Ketten `policy accept` – nichts zu tun)

## Bereits geprüft

| Funktion | Geprüft | Bemerkung |
|---|---|---|
| Agent-Stick erstellen, Gerät verbinden | A, R | |
| Disk-Image erstellen / zurückspielen (Okula, Clonezilla) | A, R | |
| Boot-Sticks aus ISO (alle OS) | A, R | „funktioniert mit allen OS“ |
| Windows-Direktinstallation | A, R | |
| Datei-Backup erstellen / zurückspielen, Notiz, Löschen | A, R | |
| Serverlast (CPU/RAM/LAN), CPU-Fix (84 % → 0,3 %) | A, R | |
| Netzwerkstart (PXE) – Agent ohne Stick, nur freigeschaltete Geräte | A, R | QEMU: UEFI Secure Boot und BIOS; fremde MAC bekommt keine Antwort |
| VM-Grundlage (I-001 1b): `Virsh.create/start/set_profile/poweroff/delete` für VM-Win11, VM-Legacy, VM-Klein am Server | A | 06.11., Bildschirm in einer Testkopie auf VNC (SPICE-Modul noch nicht installiert); Screenshots: UEFI TianoCore mit „UEFI QEMU NVMe Ctrl …“ bzw. „UEFI Okula SATA SSD 64GB …“, SeaBIOS mit iPXE auf Intel 82540EM und DHCP-Adresse aus dem LAN; danach keine VM, Pool leer |
| VMs im Tool (I-001 2), Prüfung durch den Agenten | A | 06.11., neue Version mit echter Geräteliste, NAS und Netzwerkstart (Dialoge im Skript bestätigt): VM-Klein angelegt (Eintrag im Ordner, MAC sofort in der Freigabeliste) → Einschalten und Agent starten → Agent nach 30 s verbunden, Inventar Okula VM-Klein, kein zweites Gerät → laufende VM auf Disk zuerst umgestellt → Disk-Image aufs NAS → Herunterfahren über den Agent → Einschalten startet von der Disk (Test-Disk mit grub) → Bildschirm öffnet, zweites Öffnen ersetzt das Fenster → Ausschalten → VM löschen: Pool leer, Freigabeliste wie vorher, Test-Image entfernt. Startart „lokal“: SeaBIOS startet von der Disk, OVMF zeigt das Setup-Menü (darum Disk → Netzwerk, siehe [VM.md](VM.md)). Von ISO starten (Debian-Netinst vom NAS) in VM-Win11 und VM-Legacy, ISO nicht umbesessen |
| VM-Grundlage nach `sudo ./install.sh` (I-001 1 + 1b) | R | 06.11.: Brücke `br0` mit gleicher IP 192.168.110.199, Internet ok, `virsh` ohne sudo, Pool `okula` aktiv, Standardnetz aus, SPICE-Paket installiert, PXE-Konfiguration `interface=br0`; mit dem echten Code alle drei Profile erstellt/gestartet/gelöscht; virt-viewer-Fenster VM-Win11: „Start PXE over IPv4“, Secure Boot **Enabled** (Dominik); VM-Legacy iPXE mit Intel 82540EM |
| Digitaler Zwilling (I-001 3), Prüfung durch den Agenten | A | 06.11., ohne Oberfläche mit dem echten Code: `profile_from_inventory` aus den Inventaren von CompactPlayer 2 (OEM SHARKBAY, MBR → BIOS/i440FX, SATA 121 GB KINGSTON, Realtek → e1000) und IOVERSAL-1 (GPT → UEFI/Q35, NVMe 1001 GB, 8 → 6 Kerne, RAM gekürzt) → `Virsh.create` + Start: läuft, SMBIOS OEM/SHARKBAY bzw. ASRock, Seriennummern `VM-…`, UUID `0c1a0000-…`, Disk-Seriennummer `VM…` im QEMU-Gerät, NVMe-Gerät vorhanden; `DeviceStore.match()` findet das Original nicht; danach gelöscht, nur VM-Klein und VM-Win11 übrig. Ablauf mit Image im Tool: offen (Abschnitt 10) |
| Snapshots der VMs (I-001 4), Prüfung durch den Agenten | A | 06.11., ohne Oberfläche mit dem echten Code an Probe-VMs (Profil VM-Legacy und VM-Win11, 1 GB): Inhalt per qcow2-Upload gesetzt und über die heruntergeladene Kette gelesen – Snapshot → ändern → Start mit Overlay-Kette (AppArmor) → automatischer Snapshot bei laufender VM → zurück zu A (alter Inhalt) → zurück zum späteren → RAM ändern geht, Disk vergrössern gesperrt → ältesten und letzten Snapshot löschen (Inhalt bleibt) → VM löschen: keine Datei, keine Hilfs-VM übrig. UEFI-Probe nach dem Zurückspringen: Secure Boot **Enabled** (UEFI-Menü). libvirts eigenes Löschen scheitert an AppArmor (siehe [VM.md](VM.md)) |
| install.sh auf neuem Debian 13 | R | |
| USB klonen / formatieren | A | |
| Einstellungen exportieren / importieren (inkl. Vorlagen) | A | |
| Kopieren aufs NAS (Drag & Drop), Abbrechen schliesst Fenster | A, V | |
| Debian-Direktinstallation: xorriso-Fehler behoben | A | mit nachgebauter Debian-ISO (schreibgeschützte Ordner) |
| Doppelte Geräte zusammenführen (automatisch und von Hand) | A, V | |
| Wake-on-LAN, „Netzwerkstart zuerst“, Agent beim nächsten Start | A | Logik und Pakete; keine echte Hardware |
| **Master-Image:** Markieren, Erkennen (Sysprep), unattend.xml mit Name/Key/Region/Konto | A, V | NTFS-Loop-Disk, echtes Image erstellt und zurückgespielt |
| **Ordner senden:** Software, Test Files, Content-Projekte, Ersetzen, Abbruch behält alten Stand | A, V | NTFS-Loop-Disk |
| **Automatisierung:** Countdown + Esc, Warteschlange (N), 5 Schritte, falsche Disk = nichts gelöscht, Fehler, Wiedereinschalten (jetzt 3 Tage) | A, V | ganzer Durchlauf über den echten Agent auf Loop-Disks |
| Computername = Gerätename (OS installieren, Anpassen) | A, V | |
| Grüne/rote Fortschrittsbalken | A, V | |
| Demo-Gerät: alle Aufträge, Fehler, Neustart, nur 127.0.0.1, Demo-Image gesperrt | A, V | echter Prozess |
| Inventar-Export: CSV (BOM, Semikolon), PDF je Ordner oder alle in einem (A4 quer, mehrseitig), Auswahl, Key maskiert/aus | A, V | |
| Unicode-Namen (NFC/NFD, Steuerzeichen, Umschrift), monotone Laufzeit, Win-11-Option nur von Hand | A, V | |
| Hilfe: Reihenfolge, Suche, Test auf Menüeinträge/Querverweise/Anrede/Ich-Form, Sichtprüfung hell/dunkel | A, V | 24 Kapitel als Screenshot |
| Bandbreite: ein Strom und 3 parallele ±10 % der Grenze, gerecht verteilt, Ändern im Lauf, Zeitfenster (Mitternacht, Wochenende), Export | A | Ende-zu-Ende über den Demo-Agent (24 Mbit/s); Sichtprüfung Einstellungen/Serverlast |
| Spaltenbreiten: vier Listen und sechs Tabellen im Gerätefenster mit der Maus verstellbar, nach Neustart gleich | A, V | xdotool-Ziehen unter Xvfb |
| Debian-Direktinstallation mit echter Debian-13.7.0-Netinst-ISO | R | 05.11.2026 (Dominik) |
| Doppelter HP-Eintrag verschwindet nach dem Update | R | 05.11.2026 (Dominik) |
| B-001: zwei baugleiche CompactPlayer gleichzeitig → zwei Einträge | R | 05.11.2026 (Dominik) |
| B-002: OS installieren mit steckendem Agent-Stick → startet nach 15 s von der Disk | R | 05.11.2026 (Dominik) |
| Wake-on-LAN: Gerät aus → „Einschalten“ → Windows startet | R | 05.11.2026 (Dominik, HP EliteBook 850 G1) |
| Demo-Gerät komplett: DEMO-PC, Disk-Image/Zurückspielen, Sperre für echte Geräte, Fehler-Demo, Automatisierung, Prozess beendet; Ä-027 ohne NAS, NAS unberührt, Demo-Daten zurücksetzen, alte Demo-Images | R | 05.11.2026 (Dominik) |
| Ä-014: NAS-Webseite öffnet DSM (https 5001 bzw. http 5000) | R | 05.11.2026 (Dominik) |
| Netzwerkstart-Protokoll: echte UEFI- (OVMF, shim/grub) und BIOS-Abläufe (iPXE, pxelinux), nicht freigeschaltet | A | Labor mit dnsmasq 2.91 und QEMU |
| BIOS-Reiter: Lesen/Setzen über nachgebautes firmware-attributes-sysfs (mit Passwort), Vergleich, CSV, Demo-Agent | A, V | echte HP-Hardware noch offen |
| Hardware-Test: Akku/Temperatur/SMART ATA+NVMe/Selbsttest-Ablauf/Oberfläche mit Lesefehler/RAM/CPU, Protokoll-PDF, Demo-Agent mit Abbrechen | A, V | echte Geräte noch offen |
| Image prüfen: ✔, ein Byte geändert → ✖ mit Datei, fehlende Datei, Abbrechen, Ordner mit Unterordnern, Clonezilla, Ergebnis nach Neustart | A, V | Loop-Disk und Clonezilla-Testimage |
| Demo ohne NAS: ganzer Vorführablauf (Image, Prüfen ✔/✖, Zurückspielen, Backup, Ordner senden, Automatisierung) ohne NAS; mit NAS bleibt das NAS unverändert; Sperren Demo ↔ echt; Zurücksetzen | A, V | echter Demo-Prozess, Snapshot des NAS-Ordners |
| Gerätefenster passt sich der Übersicht an (1920×1080 ganz sichtbar, 1366×768 begrenzt) | A, V | |
| Garantie-Abfrage: Dell/HP/Lenovo-Antworten, Farben grün/gelb/rot, Schlüssel 0600 nur beim Root-Helfer | A, V | gemockte Antworten – Hersteller-Server waren gesperrt |
| Ä-043 Installer-Erkennung: Typ, Parameter, Name/Version/Hersteller der 37 Installer in `Verteilen\Software` (nur gelesen) | A | 18.11.2026, Umsetzungs-Agent; Oberfläche (GTK) ohne Bildschirm nicht geprüft |

## Offen – am realen System testen

### Übersicht (Stand 25.11.2026)

Die Häkchen in den Abschnitten unten wurden nicht laufend nachgeführt – viele Punkte sind durch spätere Durchgänge
überholt. Massgeblich ist diese Übersicht; beim nächsten Testtag Abschnitt für Abschnitt mit Dominik abhaken oder
streichen.

**Am 24./25.11. an VM-Win11-clean bestätigt (R):** Ä-046 (neue Maschine in einem Durchgang: Direktinstallation mit
Software + Windows anpassen), B-020/B-021 (Startmenü, Widgets, Sperrbildschirm offline, Zeitstempel Ortszeit), B-022
(Startmenü über das Bereitstellungspaket des Tools, auch ohne ADK auf dem Gerät), Ä-042/I-039 Vorlage „Clean“ (Protokoll
ohne Fehler). Noch nicht geprüft daraus: Zurückspielen mit *Danach anpassen*, Automatisierung mit Vorlage, Windows Home.

**Am 09.12. am HP ProBook 4 G1i bestätigt (R, Dominik):** Datei-Backup erstellen (13:36, 85 Dateien, 23.4 GB) → Windows-Direktinstallation Win 11 Pro mit Software und Windows anpassen (13:46) → Datei-Backup zurückspielen (16:11 erfolgreich). Unterwegs: schwarzer Bildschirm / Gerät nicht im Netz während der Einrichtung (Gerät wacht aus dem Energiesparen nicht auf, bekannt beim Benutzer) – nach **BIOS-Update** keine Hänger mehr → Ä-056. Erster Versuch zurückspielen scheiterte mit „Read-only file system“ (Windows nicht ganz heruntergefahren, ntfs-3g weicht still auf nur lesend aus); nach `shutdown /s /f /t 0` ok. OneDrive-Ordner nicht im Backup → Ä-055; BitLocker → B-038.

**Neu 09.12. (nach `git pull && sudo ./install.sh`, Agent-Stick neu erstellen, Netzwerkstart neu vorbereiten):**
- [ ] **B-039:** Windows ohne vollständiges Herunterfahren verlassen → Datei-Backup zurückspielen → Meldung
      „Ruhezustand bzw. Schnellstart“ oder „nur lesend eingehängt“ statt `[Errno 30]`; nichts bleibt eingehängt.
- [ ] **B-038:** Datei-Backup an einem Gerät/VM mit BitLocker und Wiederherstellungsschlüssel → läuft durch, sonst
      zeigt die Meldung Signatur/Kopf, Grösse, blkid, mount (Meldung an Okuli).
- [x] **I-045:** `"remote_control": true` in `config.json`, Tool neu starten → `python3 -m okula_recovery.ctl status` zeigt
      Geräte und Aufträge; `ctl vm VM-Win11-clean snapshot list`; `ctl vm VM-Win11-clean start-agent` → VM startet mit
      Agent, Verlauf „… (Fernsteuerung)“; echtes Gerät ändern → abgelehnt; Tool ohne Einstellung → kein Socket. – ✔ 10.12. 10:45 (Okuli am Server: Socket 0600, `ctl status` 16 Geräte, `vm VM-Win11-clean snapshot list`, `device` mit Verlauf; `automation` an echtem Gerät abgelehnt, `ui windows` ohne `remote_ui` abgelehnt; `start-agent` noch nicht)
- [ ] **Ä-056:** Direktinstallation an VM-Win11-clean einmal ohne und einmal mit „Windows anpassen“ + „Bildschirm und
      Standby nie“: Bildschirm geht während der Einrichtung nicht aus; danach `powercfg /q SCHEME_CURRENT SUB_VIDEO
      VIDEOIDLE` bzw. `SUB_SLEEP STANDBYIDLE` = Werte von vorher bzw. 0; `okula-aufraeumen.log` mit „gemerkt“, „aus“,
      „zurückgesetzt“; `C:\ProgramData\Okula\okula-energie.*` weg.
- [x] **Ä-054 Paket 5:** Grössen im Tool dezimal mit einer Stelle (NAS frei, Reiter Images/Backups/Dateien, Software,
      Disk-Auswahl, USB) – nichts zeigt mehr KiB/GiB; Datumsanzeigen wie bisher; Hilfe-Suche mit „ß“ findet „ss“. – ✔ 09.12. 19:29 (Dominik: alle Grössen ok; Agent-Stick und Netzwerkstart neu)

**Als Nächstes prüfen (Priorität):**

| Was | Wo | Abschnitt |
|---|---|---|
| I-012 BitLocker mit Wiederherstellungsschlüssel sichern (neuer Agent-Stick) | VM oder Gerät mit BitLocker | „I-012“ |
| B-025 Automatisierung bricht bei BitLocker ab | VM oder Gerät mit BitLocker | „B-025“ |
| B-026 Image während des Zurückspielens gesperrt | Demo-Gerät | „B-026“ |
| B-027 Image nur vollständig fertig, Esc im Countdown | Demo-Gerät, VM mit Agent | „B-027“ |
| B-028 Fehler statt Erfolg (Anpassen, fehlender Installer) | VM | „B-028“ |
| Ä-048 Teil 1, B-023, B-024 Agent robuster, Hinweise im Protokoll Windows (neuer Agent-Stick) | VM, Gerät mit Agent | „Ä-048 Teil 1“ |
| Ä-048 Teil 3 Software-Bibliothek während Übertragung gesperrt, NAS im Hintergrund | Demo-Gerät, NAS-Kabel | „Ä-048 Teil 3“ |
| Ä-045 Neustart-Knöpfe | VM und echtes Gerät mit Agent-Stick | „Ä-045“ |
| Ä-047 Clean mit Sperrbildschirm aus, alte Clean-Auswahl | VM | „Ä-047“ |
| Automatisierung ganzer Ablauf | echtes Gerät | 5 |
| B-013 Setup-Partition bei OEM-Schlüssel | Gerät mit Schlüssel im BIOS | 18 |
| B-004 EliteBook UEFI ohne CSM | HP EliteBook 850 G1 | – ([AENDERUNGEN.md](AENDERUNGEN.md)) |
| Master-Image mit Audit-Modus und Admin-Einstellungen | VM | 3, 17, 22 |
| Software-Bibliothek und Software installieren | VM | 23, 25, 28 |
| Netzwerk-Reiter, Hardware-Test, BIOS an echter HP-Hardware | echtes Gerät | 2, 15 |

### Ä-061 – Hauptfenster mit Hauptreitern (29.12.2026)
- [ ] Hauptfenster: vier Reiter über die ganze Breite (Geräte · Images & OS · Backups · NAS-Dateien), Zähler grau
      im Reiter („Geräte 18 · 2 verbunden“, „Images & OS 29 · 14 ISOs“); Ctrl+1 … Ctrl+4 wechselt; nach Neustart
      des Tools ist der zuletzt gewählte Reiter offen; NAS-Dateien lädt beim Start auch, wenn es der letzte war.
- [ ] Titelleiste ohne „Agent-USB-Stick erstellen …“ (jetzt Medien → Agent-USB-Stick erstellen …).
- [ ] Reiter Geräte: „Gerät öffnen …“ (blau) und „Aktionen ▾“ links, „Gerät suchen …“ und Ordnerknöpfe rechts;
      keine Knopfzeile mehr unter der Liste, Hinweis „Gerät per Maus in Ordner ziehen“ bleibt.
- [ ] „Aktionen ▾“: vier Gruppen mit grauer Überschrift; ohne Auswahl, mit getrenntem, mit verbundenem Gerät,
      mit VM und mit dem Demo-Gerät prüfen: Freigabe stimmt, gesperrte Einträge nennen den Grund im Tooltip;
      jeder Eintrag startet dieselbe Funktion wie vorher.
- [ ] Rechtsklick auf ein Gerät: oben dieselben Gruppen, darunter „Ordner senden mit Vorlage“, Netzwerkstart,
      Umbenennen, Zusammenführen, Löschen, Inventar exportieren; bei VMs zusätzlich die VM-Einträge.
- [ ] Suche: nach Name, IP und Betriebssystem; Ordner mit Treffern aufgeklappt, ohne Treffer ausgeblendet; Feld
      leeren stellt das vorherige Auf-/Zuklappen wieder her.
- [ ] Statusleiste unten in allen Reitern: NAS-Zustand mit freiem Platz und Farben, Knöpfe NAS-Webseite und
      NAS-Verbindung, Meldungen, CPU/RAM/LAN als Text (rot bei hoher Last, LAN mit „begrenzt: …“), ganz rechts
      „Automatisierung pausieren“ (rot, solange pausiert); Leiste „USB-Vorgänge“ unverändert darüber.
- [ ] Menüs Datei · Gerät · Medien · Extras · Hilfe, Alt-Tasten je Menü eindeutig; Gerät enthält auch
      Neustart in Windows, Neustart in den Agent, Herunterfahren.
- [ ] `ctl ui tree Hauptfenster`: Reiter heissen „Geräte“, „Images & OS“, „Backups“, „NAS-Dateien“;
      `ctl ui tab`, `ctl ui menu` (Menü Gerät und Rechtsklick in der Geräteliste) und `ctl ui click` funktionieren.

### Ä-062 – Gerätefenster aufgeräumt (29.12.2026)
- [ ] Kopf: LED, Name gross (kein Eingabefeld mehr), Plakette „● verbunden“ (grün) / „● nicht verbunden“ (rot),
      bei VMs „● VM läuft“ (grün) / „● VM aus“ (grau); daneben grau die IP (und was läuft) bzw. „zuletzt verbunden …“;
      darunter Kurzdaten OS · Modell · CPU · RAM · Disks; bei VMs mit Gastagent das Kennzeichen „Gastagent: …“.
- [ ] „Umbenennen …“: Name ändern, Kopf, Fenstertitel und Geräteliste zeigen den neuen Namen; Abbrechen ändert nichts.
- [ ] Keine Knopfzeilen mehr (weder Aktionsknöpfe noch Neustart/Herunterfahren noch VM-Leiste).
- [ ] „Aktionen ▾“: gleiche Gruppen und Freigaben wie „Aktionen ▾“ im Hauptfenster (getrenntes, verbundenes Gerät,
      VM, Demo-Gerät); darunter „Ordner senden mit Vorlage“; bei VMs Gruppe „Virtuelle Maschine“ (Einschalten,
      Einschalten und Agent starten, Von ISO starten …, Bildschirm, Ausschalten …, Hardware ändern …, VM löschen …);
      bei echten Geräten „VM mit dieser Hardware erstellen …“ (ausgegraut mit Grund ohne Inventar); Freigaben ändern
      sich nach Verbinden/Trennen ohne Neuöffnen.
- [ ] Hinweisbalken gelb nur bei getrenntem Gerät: „Einschalten (Wake-on-LAN)“ weckt das Gerät, „Einschalten und
      Agent starten“ merkt den Agent vor; ohne Kabel-MAC beide ausgegraut mit Grund. VM aus: „VM ist ausgeschaltet.“
      mit „Einschalten“. Verbunden bzw. VM läuft: kein Balken. Demo-Gerät: nie ein Balken.
- [ ] Sechs Reiter Übersicht · Aufträge & Verlauf · Images & Backups · Hardware & BIOS · Netzwerkstart ·
      Automatisierung; beim Öffnen „Übersicht“ gewählt; Snapshots nur bei VMs (Images & Backups → Snapshots).
- [ ] Übersicht: Inventar und „Als PDF …“, darunter Karten „Disks“ (Rechtsklick „Geschützt (nie als Ziel)“,
      Spaltenbreiten bleiben gemerkt) und „Notizen“ (speichert beim Verlassen); alles zusammen scrollbar; Fenster
      öffnet so hoch wie nötig (höchstens Bildschirmhöhe).
- [ ] Ä-062c Übersicht als Karten (neben `docs/ui-entwurf/entwurf-geraete-und-geraetefenster.png`, Teil 2): zwei
      gleich breite Spalten – links „Gerät“, rechts „Windows“, „Zustand“, „Netzwerk & Kennung“; darunter „Disks“ |
      „Notizen“, „Als PDF …“ unten rechts. Karten hell mit Rand und runden Ecken, Titel fett. Keine Zeile fehlt
      gegenüber dem PDF. Schlüssel (Anzeigen/Kopieren/Ändern …), Garantie (abfragen/Von Hand …) und BitLocker
      (hinterlegen/Entfernen) funktionieren und die Karte wird danach nachgeführt. „Zustand“: Letzter Test in
      Statusfarbe bzw. „kein Test gespeichert“, Disk „✓ SMART OK · NN °C“ grün. Disks: Tooltip mit Seriennummer,
      Partitionen, Temperatur; Rechtsklick „Geschützt“. Gerät mit 2 Grafikkarten, 2 Controllern, 4 Netzwerkkarten,
      2 Disks bei 1080 Pixel ohne Scrollen; lange Werte brechen um. `ctl ui tree`: Felder mit Bezeichnung.
- [ ] Laden beim Anzeigen: Snapshots beim Wechsel auf den Unterbereich, BIOS liest beim ersten Anzeigen von selbst
      (verbundenes Gerät ohne gespeichertes BIOS), Netzwerkstart-Protokoll beim Anzeigen und alle 5 s, solange offen.
- [ ] Auftrag aus dem Hauptfenster starten: Gerätefenster springt auf „Aufträge & Verlauf“ → „Aufträge“;
      Automatisierung aus dem Hauptfenster öffnet den Reiter „Automatisierung“.
- [ ] `ctl ui tree <Gerät>`: Reiter und Unterbereiche heissen wie in der Oberfläche (z. B.
      „Reiter Hardware & BIOS/Reiter BIOS“); `ctl ui tab BIOS`, `ctl ui click`, `ctl ui menu` (Aktionen ▾) funktionieren.

### 1. Fixes von heute
- [x] **B-009** (Werkzeugsuche in `imaging.py`): Disk-Image erstellen und zurückspielen funktioniert wie bisher – – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
  mit bestehendem Agent-Stick und, falls neu erstellt, mit neuem Stick (enthält `systools.py`).

### 2. Netzwerk (Reiter „Netzwerk“ im Gerätefenster)
- [ ] Ä-034: `git pull && sudo ./install.sh` (HTTP-Dienst neu); EliteBook F9 → Netzwerk → im Gerätefenster → Netzwerk → „Netzwerkstart-Protokoll“: Anfrage (UEFI/BIOS), Antwort, Bootlader … bzw. roter Grund; ohne Netzwerkkabel → „keine Netzwerkstart-Anfrage“
- [x] Ä-033: Rechtsklick auf ein ausgeschaltetes Gerät → Netzwerkstart → Einschalten (Gerät startet); „Einschalten und Agent starten“ nur aktiv mit „Netzwerkstart zuerst“, sonst ausgegraut mit Grund im Tooltip; bei verbundenem Gerät beides ausgegraut – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] B-003: EliteBook 850 G1 im BIOS auf **UEFI Native (Without CSM)** stellen, Agent-Stick starten → Übersicht „UEFI“; Netzwerk-Reiter: Zahnrad sichtbar, Netzwerkkarten nur enp0s25 (+ feste MACs), Modem „Mobilfunk – nein“; danach die Punkte unten
- [ ] B-003: Gerät im BIOS-Modus (Legacy/CSM): Text nennt die BIOS-Taste; Schalter „Netzwerkstart zuerst“ ohne Fehlermeldung → „von Hand eingestellt“
- [ ] „Netzwerkstart zuerst“ einschalten → Gerät startet ohne Auftrag nach ~2 s normal von der Festplatte
- [x] „Beim nächsten Start den Agent laden“ → startet einmal den Agent, danach wieder Windows – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] „Einschalten und Agent starten“ (Wake-on-LAN + Agent) → Gerät erscheint im Tool – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] „Prüfen“ nach einem Windows-Update: Startreihenfolge noch richtig?

### 3. Master-Image (Anleitung: [MASTER-IMAGE.md](MASTER-IMAGE.md))
Geht ohne echte Geräte mit VMs (Plan 06.11.): **Referenz = VM-Win11** neu **von ISO** installieren (Netzwerk der VM vorher trennen: `virsh -c qemu:///system domif-setlink VM-Win11 <vnetX> down`, vor dem Agent wieder `up`), in der Region-Seite Ctrl+Shift+F3 → Audit-Modus; nach Sysprep **nur „Einschalten und Agent starten“**; **Zielgerät = zweite VM** mit Profil VM-Win11 (z. B. `VM-Win11-B`). Die heutige VM-Win11 (Direktinstallation) taugt nicht als Referenz – Ersteinrichtung schon durchlaufen, Konto angelegt.
- [x] Rechtsklick → „Als Master-Image markieren“ → ★ Master in der Liste – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 4. Ordner senden
- [x] NAS: `Verteilen/Software`, `Verteilen/Test Files`, `Verteilen/Content` sind da; Inhalte über Reiter Dateien hineinziehen – ✔ 09.12.
- [x] Rechtsklick → Ordner senden → **Software …** (Einträge anhaken, Ä-051) → Windows starten: Einträge unter `Desktop\Software` (auch bei einem zweiten Benutzer) – ✔ 09.12.
- [x] **Content …** → zwei Projekte → Desktop: `Content\Projekt …` – ✔ 09.12.
- [x] Erneut senden mit geändertem Inhalt → alter Ordnerinhalt ersetzt, andere Projekte bleiben – ✔ 09.12.
- [ ] Windows mit Schnellstart heruntergefahren → klare Meldung „Ruhezustand bzw. Schnellstart“
- [ ] Grosser Ordner (z. B. 5 GB) → Fortschritt, Dauer notieren: ______

### 5. Automatisierung (Plan: [AUTOMATISIERUNG.md](AUTOMATISIERUNG.md))
- [x] Reiter „Automatisierung“: Master-Image, Zieldisk, Ordner, Abschluss „Neustart“ einstellen, Schalter ein – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Gerät mit Agent-Stick starten → Liste „startet in 30 s“, am Gerät Countdown sichtbar
- [ ] Durchlauf ohne Eingriff: Schritt 1–5 in der Liste, Neustart, Windows richtet sich mit Name/Key ein, Ordner auf dem Desktop
- [x] Mit **Netzwerkstart** statt Stick (Gerät freigeschaltet, F12 → Netzwerk) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] **Zwei Geräte gleichzeitig** bei N = 1 → zweites „wartet (Platz 1)“, startet danach
- [x] **Andere Disk** im Gerät (oder Zieldisk absichtlich falsch) → Fehler rot, Meldung am Gerät, nichts gelöscht – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] **Backup vorher** an → Backup erscheint im Reiter Backups mit Notiz „Automatisierung – vor dem Zurückspielen“
- [ ] Hauptschalter: Stopp-Knopf ■ über der Geräteliste (wird rot) → Gerät startet keinen Countdown
- [x] Nach 3 Tagen: Häkchen wieder an (oder Option aus → bleibt aus) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] **Rückfrage (Ä-007), Gerät verbunden:** Häkchen *Auto* setzen → rote Zusammenfassung (Disk, Image, Gerätename,
      Backup, Abschluss, „in 3 Tagen wieder aktiv“) mit Knopf „Löschen und neu aufsetzen“; *Abbrechen* → Häkchen
      bleibt aus, kein Countdown, kein Verlaufseintrag; bestätigen → Countdown 30 s – teilweise ✔ 10.11. (Okuli, Probe-VM über den Schalter im Reiter: Zusammenfassung vollständig, „Löschen und neu aufsetzen“, Abbrechen vorgewählt → aus, kein Verlaufseintrag. Häkchen *Auto* in der Liste ✔ Dominik 10.11. an Probe-VM, nicht verbunden: Rückfrage mit „Einschalten“, Abbrechen → leer, kein Verlaufseintrag. Offen: „bestätigen → Countdown“)
- [x] **Rückfrage, Gerät nicht verbunden:** Knopf „Einschalten“ und Satz „Beim nächsten Verbinden wird die Disk gelöscht.“ – ✔ 10.11. (Okuli: Einschalten → Verlauf „Automatisierung eingeschaltet“, Ausschalten ohne Rückfrage)
- [x] **Rückfrage im Reiter:** Schalter *Automatisierung* ein → gleiche Rückfrage; *Abbrechen* → Schalter wieder aus;
      Ausschalten und andere Änderungen bei eingeschalteter Automatisierung ohne Rückfrage – ✔ 10.11. (Okuli; „andere Änderungen“ nicht einzeln geprüft)
- [x] **Unvollständig** (z. B. ohne Zieldisk): Häkchen bzw. Schalter → Meldung, was fehlt, keine Rückfrage, bleibt aus – ✔ 10.11. (Okuli, Schalter: „Kein Image gewählt · Keine Zieldisk gewählt“)
- [ ] Rückfrage bei einer VM mit Zeile „Snapshot vorher“ und beim DEMO-PC – VM ✔ 10.11. (Okuli: „Snapshot vorher: ja“), DEMO-PC offen

### 6. Demo-Gerät (Vorführung)
- (alle geprüft)

### 7. Allgemein
- [ ] I-023: Agent-Stick neu erstellen; Schnelltest auf beiden EliteBooks → Akku-Gesundheit plausibel (mit BIOS/HP-Diagnose vergleichen), SMART-Selbsttest „bestanden“, CPU-Temperatur unter Last, Netzwerk ≈ 900 Mbit/s bei 1 Gbit/s; Abbrechen während des Selbsttests; PDF-Protokoll öffnen
- [ ] I-023: Gründlich auf einem Gerät mit HDD bzw. älterer SSD → Dauer notieren: ______; Oberflächentest-Geschwindigkeit plausibel; währenddessen „Image zurückspielen“ auf dieselbe Disk → abgelehnt
- [ ] I-032/B-005: **Agent-Stick neu erstellen** (Stand mit B-005); beide HP EliteBook 850 G1 mit dem Agent starten (das nicht startende ggf. wieder im Hybrid-/Legacy-Modus) → Reiter BIOS: Schnittstelle „HP (hp-bioscfg)“ mit Einstellungen oder „nur Grundangaben“ (notieren!); beim zweiten „Vergleichen mit“ das erste → Unterschiede (z. B. PXE Internal IPV4 NIC boot)
- [ ] I-032: eine harmlose Einstellung ändern (z. B. „Fast Boot“ oder „Asset Tracking Number“) → nach dem Neustart im BIOS-Setup sichtbar, Verlauf-Eintrag; mit gesetztem BIOS-Passwort: ohne Passwort Meldung, mit falschem „abgelehnt“; CSV in Excel öffnen
- [ ] Ä-035: nach `sudo ./install.sh` und Neustart des Tools: Alt+Tab und Dock zeigen „Okula Recovery Tool“ mit Okula-Logo; Startmenü-Eintrag nur einmal vorhanden; Autostart funktioniert weiterhin
- [x] Ä-032: in Geräte, Images, Dateien, Backups und im Gerätefenster (Aufträge, Disks, Images, Backups, Netzwerk, Verlauf) je eine Spalte schmaler/breiter ziehen (auch „Status“ und „Auto“) → Tool neu starten → Breiten bleiben; nicht verstellte Spalten passen sich dem Inhalt an – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] I-030: Menü → Einstellungen … → Bandbreite **100 Mbit/s** → Disk-Image eines echten Geräts: Durchsatz in der Serverlast (LAN) und im Switch ≈ 100 Mbit/s (± 10 %), „begrenzt: 100 Mbit/s“ in der LAN-Kurve, Log-Zeile zu Beginn; während des Auftrags auf 300 Mbit/s ändern → Durchsatz steigt sofort, Restzeit rechnet neu – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] I-030: zwei Aufträge gleichzeitig (z. B. Disk-Image + Zurückspielen) → zusammen ≈ Grenze, je etwa die Hälfte; Zeitfenster so setzen, dass es gerade endet → danach unbegrenzt; Reiter Dateien (Kopieren aufs NAS) bleibt schnell – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] I-007: Rechtsklick auf ein **grosses Image** (z. B. 200 GB) → „Image prüfen …“ – **Dauer notieren** (Lesen vom NAS), Fortschritt/Restzeit plausibel, Tool bleibt bedienbar; Abbrechen beendet sofort, nichts gespeichert
- [x] I-007: Ordner prüfen (mehrere Images, ein Clonezilla-Image) → Zusammenfassung; Spalte „Geprüft“ ✔/✖ bleibt nach Neustart des Tools; während der Prüfung lässt sich das Image nicht löschen; Verlauf des Geräts zeigt die Prüfung – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Ä-025: F1 → Kapitelliste in der Reihenfolge des Ablaufs, „Demo-Gerät“ zuletzt; Suchfeld (Ctrl+F): „garantie“ zeigt nur passende Kapitel, Treffer gelb, Esc leert; Hilfe im dunklen Design: Farbfelder grün/gelb/rot lesbar – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Ä-025: Menüleiste unverändert (alle Einträge, Demo-Häkchen unter Extras), Hilfe → Tastenkürzel zeigt Ctrl+F – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Hilfe (F1):** alle Kapitel öffnen – Text vollständig, keine Formatierungsfehler, Menü- und Knopfnamen stimmen (Ä-024) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Fortschrittstexte in neuer Form („Stick wird geprüft …“) bei Agent-Stick erstellen und USB formatieren – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Ä-021: OS installieren → Windows-11-ISO auf einem nicht tauglichen Gerät (z. B. 4.–7. Gen. Intel) → Grund und Microsoft-Hinweise sichtbar, „Installieren“ erst mit Häkchen „Trotzdem installieren“; danach Gerätefenster → Übersicht → Windows 11 zeigt „⚠ Am … trotzdem installiert“, Verlauf-Eintrag, Inventar-Export Spalte Win-11 mit Vermerk; auf tauglichem Gerät erscheint nichts davon
- [ ] Ä-021: Boot-Stick aus Windows-11-ISO → „Auch für nicht unterstützte Hardware“ ist aus; Einschalten fragt nach; Stick auf altem Gerät: ohne Häkchen meldet Setup „Dieser PC erfüllt die Anforderungen nicht“, mit Häkchen läuft es durch
- [ ] Ä-018: Automatisierung durchlaufen lassen → Liste „wieder aktiv in 3 Tagen“, Verlauf „wird in 3 Tagen wieder eingeschaltet“
- [x] Ä-020: Ordner „Zürich“ auf dem NAS vom Mac aus anlegen, im Tool denselben Namen anlegen → „existiert bereits“; Gerät „Büro-PC“ → OS installieren zeigt „Buero-PC“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] I-013: `sudo ./install.sh` (installiert python3-reportlab); Menü → Inventar exportieren → alle Geräte, CSV + PDF → CSV in Excel öffnen: Umlaute richtig, Spalten getrennt; PDF mit Kopf (Ordnername, Datum), Tabelle lesbar, Seitenzahl – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] I-013: Rechtsklick auf einen Ordner → nur dessen Geräte (inkl. Unterordner); „Markierte Geräte“ mit 2 Häkchen → nur diese – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Ä-016: PDF „je Ordner eine Datei“ → pro Ordner (auch Unterordner) ein PDF mit dem Ordnernamen als Titel; „alle Geräte in einer Datei“ → ein PDF mit allen gewählten Geräten – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Ä-015: Gerät öffnen (Doppelklick) → Übersicht komplett sichtbar bis „Garantie bis“, ohne Scrollen (Full-HD-Bildschirm) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Ä-017: Geräteliste ohne Spalte „Win 11“; Gerätefenster → Übersicht zeigt „Windows 11“ weiterhin
- [x] I-013: „Windows-Key nicht exportieren“ an → kein Key in CSV/PDF; aus → nur `XXXXX-…-ABCDE`; letztes Image/Backup stimmt mit Gerätefenster überein (NAS verbunden) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] I-025: `sudo ./install.sh` erneut (neuer Root-Helfer `okula-warranty`, sudo-Regel); `ls -l /etc/okula-recovery/warranty.cred` nach dem Speichern eines Schlüssels → `-rw------- root root`; Schlüssel stehen **nicht** in `~/.config/okula-recovery/config.json` und nicht in einem Export (`grep` im Export)
- [ ] I-025 Lenovo (ohne Schlüssel): Gerätefenster → Übersicht → „Beim Hersteller abfragen“ → Datum stimmt mit pcsupport.lenovo.com überein; neues Lenovo-Gerät wird nach dem Erfassen einmal automatisch abgefragt
- [ ] I-025 Dell (sobald TechDirect-Schlüssel da): Menü → Einstellungen → Garantie-Abfrage → Client-ID/Secret speichern → „✔ gespeichert“; Abfrage → Datum wie auf dell.com/support
- [ ] I-025 HP (sobald HP-Schlüssel da): wie Dell; Datum wie auf support.hp.com
- [x] I-025: Farben – Datum > 90 Tage grün, ≤ 90 Tage gelb, abgelaufen rot (von Hand testen: „Von Hand …“ mit Datum in 30 Tagen bzw. gestern); ohne Internet → Meldung „keine Verbindung“, altes Datum bleibt – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Ä-002: Image einer grösseren Disk (z. B. 512 GB, Windows mit Recovery) auf eine kleinere SSD (256 GB): Dialog zeigt „lässt sich anpassen“ mit Zahlen → Häkchen → neues Image `…_für_256GB` im Reiter Images, Original unverändert → Windows startet (evtl. kurze Laufwerksprüfung), C: hat die neue Grösse, Recovery am Ende vorhanden
- [x] Ä-002: zu viele Daten für die kleine Disk → klare Meldung mit Zahlen, nichts gelöscht; Automatisierung mit kleinerer Disk (Option an) läuft durch – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] I-024: Agent-Stick neu erstellen, Gerät starten, Inventar neu einlesen → Gerätefenster → Übersicht: „Windows 11“ mit Grund und „TPM / Start“ stimmen (mit BIOS-Angaben vergleichen: TPM/PTT, Secure Boot); je ein altes (z. B. 7. Gen. Intel) und ein neues Gerät
- [ ] Ä-011: Gerätefenster → Übersicht → „Starttasten“ stimmt für eure Geräte (HP, Dell, Lenovo …); Tabelle im Stick-Dialog sichtbar
- [x] Gerätename mit Umlaut/Unterstrich (z. B. „Büro_PC_01“) bei OS installieren → Hinweis zeigt Name auf dem Gerät – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Export auf altem/neuem Server: Vorlagen und „höchstens gleichzeitig“ kommen mit – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 8. Virtuelle Maschinen – Grundlage (I-001 Aufträge 1 und 1b)
Installation, Brücke, libvirt und Probe-VMs am 06.11. geprüft (siehe „Bereits geprüft“). Noch offen:
- [x] NAS im Tool erreichbar und Geräte erscheinen (Beacons/Ping-Scan) – jetzt über `br0` – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Server neu starten → `br0` kommt wieder mit derselben IP (`ip -br a`), Tool und NAS laufen
- [x] Netzwerkstart eingeschaltet (Konfiguration zeigt schon `interface=br0`) → ein echtes Gerät (z. B. EliteBook 1)
      per Netzwerkstart → Agent startet wie vorher – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 9. Virtuelle Maschinen im Tool (I-001 Auftrag 2)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Netzwerkstart eingeschaltet.
- [ ] Geräteliste: Ordner „Virtuelle Maschinen“ erscheint; Rechtsklick darauf → nur „Neue virtuelle Maschine …“ und
      „Inventar exportieren …“; Ordner lässt sich nicht umbenennen, löschen oder verschieben, ein echtes Gerät lässt
      sich nicht hineinziehen
- [x] Extras → Neue virtuelle Maschine … → VM-Klein → Erstellen → Gerätefenster öffnet, Zustand „VM aus“ – ✔ 06.11. (VM-Klein und VM-Win11)
- [x] Einschalten und Agent starten → nach etwa 30 s grüner Punkt, Status „läuft – Agent verbunden“, Übersicht zeigt
      Okula VM-Klein, keine zweite Zeile in „Neu / nicht einsortiert“ – ✔ 06.11. (VM-Klein, „Neu / nicht einsortiert (0)“)
- [x] Disk-Image erstellen (leere Disk) bzw. nach einer Installation; danach Herunterfahren-Symbol → VM aus – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Einschalten → startet ohne Agent von der Disk (leere Disk: UEFI-Setup-Menü bzw. „kein Betriebssystem“) – ✔ 06.11.
      (VM-Win11 mit leerer Disk: UEFI-Setup-Menü – verständlicher machen: Ä-036)
- [x] Bildschirm → eigenes Fenster (✔ 06.11. erstes Öffnen); nochmals klicken → Fenster öffnet neu; Ctrl+Alt gibt Maus und Tastatur frei – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Hardware ändern … (VM aus): RAM 6 GB, Disk 80 GB → Verlauf zeigt die Änderung; Verkleinern nicht möglich – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Windows 11 in VM-Win11 per „OS installieren …“** (Direktinstallation über den Agent) – ✔ 06.11.: Installation
      ohne Key durchgelaufen, nach dem Neustart startet Windows von der Disk (nicht wieder der Agent), keine Meldung zu
      Secure Boot/TPM
- [ ] **Windows 11 in VM-Win11 von ISO:** Neue VM VM-Win11 → zuerst Bildschirm → Von ISO starten … → Windows-11-ISO → im Fenster
      schnell eine Taste („Press any key to boot from CD“) → Windows installieren (ohne Key, „nicht aktiviert“);
      Secure Boot und TPM erfüllt die VM (keine Meldung „PC erfüllt die Anforderungen nicht“)
- [x] Danach in Windows: Gerätefenster → Netzwerk → „Beim nächsten Start den Agent laden“ → Windows neu starten →
      Agent startet; nach dem Verbinden Agent-Symbol „Neu starten“ → Windows startet wieder (nicht der Agent) – ✔ 06.11. (VM-Win11)
- [ ] Automatisierung an der VM: Image zurückspielen mit Neustart danach → Windows startet von der Disk
- [x] VM löschen … (aus) → rote Rückfrage → VM und Eintrag weg; `virsh -c qemu:///system vol-list okula` leer – ✔ 10.11. (Okuli: Probe-VM: Rückfrage, VM, Dateien und Eintrag weg)
- [ ] Ä-036: neue VM ohne System → Einschalten → Rückfrage „Die Disk von … ist leer …“ mit *Einschalten und Agent
      starten*, *Von ISO starten …*, *Trotzdem einschalten*; nach einer Installation bzw. einem Zurückspielen keine
      Rückfrage mehr

### 10. Digitaler Zwilling (I-001 Auftrag 3)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Netzwerkstart eingeschaltet, NAS
verbunden. Am Server ohne Oberfläche geprüft: Zwillinge aus CompactPlayer 2 und IOVERSAL-1 angelegt, gestartet,
SMBIOS mit `VM-…`, kein Treffer auf das Original, gelöscht (06.11., Agent).
- [ ] Gerätefenster **CompactPlayer 1** (hat ein Image auf dem NAS: „CompactPlayer TEST – 2026-10-27_1217_sda“) →
      oben rechts *VM mit dieser Hardware erstellen …* → Vorschau: Hersteller/Modell OEM SHARKBAY ✔, Firmware
      BIOS bzw. UEFI je nach Partitionstabelle, Netzwerkkarte ~ Intel, Windows-Schlüssel ✖; Häkchen *Letztes Image des
      Geräts einspielen* an, neuestes Image gewählt → Erstellen
- [ ] Gerätefenster der VM öffnet, Reiter Aufträge: Agent starten (1/3) → Agent nach etwa 30 s verbunden → Image
      prüfen / Zurückspielen → VM fährt herunter; Verlauf der VM „Zwilling von CompactPlayer 1 (Image …)“, beim
      Original „Zwilling VM-CompactPlayer-1 erstellt“
- [ ] Danach *Einschalten* (keine Rückfrage „Disk leer“) und *Bildschirm* → Windows des Images startet
- [ ] Inventar der VM (nach dem nächsten Agent-Start): Hersteller/Modell wie das Original, Seriennummer `VM-…`, UUID
      `0c1a…`; Übersicht zeigt „Zwilling von CompactPlayer 1“ (Klick öffnet das Gerät); **Original unverändert, keine
      Zusammenführung**, keine neue Zeile unter „Neu / nicht einsortiert“
- [ ] Gerät ohne Image (z. B. CompactPlayer 2): Häkchen aus und ausgegraut, „Kein Image dieses Geräts auf dem NAS“
- [ ] Rechtsklick auf ein Gerät → *VM mit dieser Hardware erstellen …*; bei VMs und beim DEMO-PC nicht vorhanden
- [ ] Danach Zwilling löschen (*VM löschen …*); Images auf dem NAS bleiben

### 11. Snapshots der VMs (I-001 Auftrag 4)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Ohne Oberfläche am Server geprüft
(siehe „Bereits geprüft“). Am besten mit einer Test-VM (z. B. neue VM-Klein), nicht mit der Master-VM.
- [ ] Gerätefenster der VM → Reiter **Snapshots**: bei laufender VM alle Knöpfe ausgegraut, Tooltip „Nur bei
      ausgeschalteter VM …“; VM aus → *Snapshot erstellen …* → Titel „frisch“ → Liste: Titel, Datum, Automatisch
      „nein“, Grösse, „◀ aktueller Stand“; Verlauf „Snapshot ‚frisch‘ erstellt“
- [x] Einschalten, in der VM etwas ändern (Datei auf den Desktop), herunterfahren → *Zurück zu diesem Snapshot …* →
      Rückfrage „Alle Änderungen seit frisch …“ → Zurücksetzen → Einschalten: Datei weg; Verlauf „… zurückgesetzt“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Bei VM-Win11 (UEFI + Secure Boot + TPM): nach dem Zurückspringen startet Windows normal, in Windows
      `msinfo32` → Sicherer Startzustand **Ein**, TPM vorhanden; kein BitLocker-Wiederherstellungsschlüssel verlangt
- [x] *Image zurückspielen …* an der VM (mit Agent): Häkchen **Vorher Snapshot** sichtbar und an → Zurückspielen →
      im Reiter Snapshots „vor Zurückspielen TT.MM. HH:MM“, Automatisch „ja“; Verlauf „… erstellt (automatisch)“.
      Bei echten Geräten ist das Häkchen nicht da – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Dasselbe bei *OS installieren …* („vor OS-Installation …“) und in der **Automatisierung** der VM (Häkchen
      *Vorher Snapshot* unter „Nach 3 Tagen wieder einschalten“; „vor Automatisierung …“)
- (Abbruch, wenn der automatische Snapshot fehlschlägt: „Nicht gestartet: Snapshot vorher fehlgeschlagen …“, kein
  Auftrag – mit Tests geprüft, am Server kaum herbeizuführen; tritt es auf, Meldung notieren)
- [x] Nach dem Zurückspielen zurück zum automatischen Snapshot → wieder der Stand davor – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Leere VM: Snapshot „leer“ → OS installieren → zurück zu „leer“ → *Einschalten* fragt wieder „Die Disk von … ist
      leer“ (Ä-036)
- [x] *Löschen …* eines Snapshots: Rückfrage, Balken im Reiter, VM so lange gesperrt; danach aktueller Stand
      unverändert (VM startet wie vorher), Verlauf „… gelöscht“; Zeit für den ältesten Snapshot einer Windows-VM notieren – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] *Hardware ändern …* mit Snapshots: Disk ausgegraut mit Grund „zuerst Snapshots löschen“; RAM ändern geht – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Platzwarnung unter der Liste erscheint unter 50 GB frei (nur zur Kenntnis, schwer herbeizuführen)
- [x] *VM löschen …* einer VM mit Snapshots → `virsh -c qemu:///system vol-list okula` ohne Dateien dieser VM – ✔ 10.11. (Okuli: Probe-VM mit 1 Snapshot: keine Dateien übrig)

### 12. Projektübersicht (I-034)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] Extras → Projektübersicht … → Firefox öffnet „Projektübersicht – Okula Recovery Tool“; zweiter Aufruf öffnet
      dieselbe Adresse (gleicher Port) – ✔ 10.11. (Okuli: Menü per Bedienungshilfe, Firefox geöffnet, zweiter Aufruf gleicher Port 39995)
- [x] Alle offenen Tests (Vorbereitung, Abschnitte 2–12) sind da; ✔ ok / ✖ Fehler und Kommentar → „gespeichert“;
      nach „Neu laden“ und nach Neustart des Tools noch da; `ls -l ~/.local/share/okula-recovery/` → Datei `-rw-------` – ✔ 10.11. (Okuli: über die Schnittstelle: 14 Gruppen inkl. 13, ok+Kommentar gespeichert, nach Neuladen da, Datei 0600; Neustart des Tools nicht geprüft)
- [x] Bugs, Änderungen, Ideen mit ID, Prio, Text; Kommentar, Prio-Wunsch und Status-Wunsch speichern → „Prio 🟡 → Wunsch 🔴“ – ✔ 10.11. (Okuli: Prio- und Status-Wunsch gespeichert (Schnittstelle))
- [ ] Offene Punkte (Übergabe) und Prompts mit Status sichtbar und kommentierbar
- [x] Neue Notiz anlegen, ändern, löschen – ✔ 10.11. (Okuli: anlegen, ändern, löschen (Schnittstelle))
- [ ] Übersicht oben mit Zählern; Suche und alle Filter wirken; Filter bleiben nach Neuladen der Seite
- [ ] In einer Kopie von TESTS.md einen Testtext ändern (Projektordner in den Einstellungen auf die Kopie) →
      alte Rückmeldung unter „Rückmeldungen ohne Eintrag“
- [x] In der JSON-Datei bei einem Eintrag `"uebernommen": "2026-11-10"` setzen → „Neu laden“: grau, „übernommen 10.11.“;
      erneute Änderung → wieder neu – ✔ 10.11. (Okuli: übernommen sichtbar, erneute Änderung → wieder neu)
- [x] Adresse ohne Token (`http://127.0.0.1:<port>/`) → 403; von einem anderen Rechner `http://<server-ip>:<port>/…` → keine Verbindung – ✔ 10.11. (Okuli: 403 ohne Token, Server nur auf 127.0.0.1)
- [ ] Menü → Einstellungen … → Projektordner (Repo) auf einen nicht vorhandenen Ordner → Seite zeigt Hinweis statt Fehler; danach wieder leeren
- [ ] Dunkelmodus (B-008): Art der Notiz und Filter Priorität lesbar, auch aufgeklappt; Suchfeld, Textfelder,
      Platzhaltertext und Knöpfe dunkel mit heller Schrift; Hellmodus wie vorher

### 13. VM-Disk beim Zurückspielen vergrössern (Ä-037)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Zum Testen eine Probe-VM mit
128 GB (*Neue virtuelle Maschine …*, VM-Win11, Disk auf 128 GB stellen) und ein Image einer 256- oder 512-GB-Disk.
- [x] VM mit Agent, *Image zurückspielen …* mit dem grossen Image → unter dem Prüftext zwei Optionsfelder, „VM-Disk
      auf <N> GB vergrössern und zurückspielen“ vorgewählt (N = Quelldisk aufgerundet), Tooltip mit dem Ablauf;
      „Image an die kleinere Disk anpassen“ wählbar, wenn die Daten passen (sonst grau mit Grund) – ✔ 10.11. (Okuli: Probe-VM VM-Klein 64 GB + CompactPlayer 120 GB: beide Wege, Vergrössern auf 121 GB vorgewählt, Tooltip)
- [x] Vergrössern starten → ein Auftrag „VM-Disk vergrössern und zurückspielen …“ mit den Schritten „VM wird
      heruntergefahren (1/4)“, „Disk wird vergrössert (2/4)“, „Agent wird gestartet (3/4)“, „Zurückspielen (4/4)“;
      danach `virsh -c qemu:///system vol-info --pool okula <VM>.qcow2` → Kapazität N GB, Image zurückgespielt,
      Windows startet; Verlauf „VM-Disk von 128 GB auf N GB vergrössert“ – ✔ 10.11. (Okuli: Auftrag mit 4 Schritten in ~4 min, Disk 121 000 000 000 Byte, Verlauf „von 64 GB auf 121 GB“. Windows-Start nicht prüfbar: Image ist BIOS/MBR, VM-Klein UEFI)
- [x] „Vorher Snapshot“ angehakt → Snapshot im Reiter *Snapshots* entsteht **nach** dem Vergrössern (Log „Snapshot
      vorher wird erstellt (nach dem Vergrössern)“), Auftrag läuft durch – ✔ 10.11. (Okuli: Snapshot „vor Zurückspielen“ nach dem Vergrössern, Auftrag durch)
- [x] VM mit Snapshots → Vergrössern grau, Prüftext und Tooltip „Die VM hat Snapshots – zuerst im Reiter
      „Snapshots“ löschen …“; Anpassen weiter wählbar, wenn die Daten passen – ✔ 10.11. (Okuli: L15 512 GB: Vergrössern grau mit Grund, Anpassen vorgewählt)
- [ ] Zu wenig Platz im Pool (z. B. Image grösser als frei – sonst nur am Prüftext prüfbar) → Vergrössern grau mit
      Zahlen „frei … GB, nötig … GB“
- [ ] Beide Wege nicht möglich → *Zurückspielen* bleibt gesperrt, Prüftext „Zurückspielen nicht möglich.“
- [ ] Windows in der VM reagiert nicht auf das Herunterfahren (Agent ohne ACPI) → nach 60 s hart ausgeschaltet,
      Log „VM hat nicht reagiert – hart ausgeschaltet“
- [ ] Abbrechen während „Agent wird gestartet (3/4)“ → Auftrag abgebrochen, nichts zurückgespielt, Disk bleibt
      vergrössert (Log), Verlauf „… abgebrochen“
- [ ] Echtes Gerät mit kleinerer Zieldisk → Dialog wie bisher (Häkchen „Für diese Disk anpassen“, keine Optionsfelder)
- [x] B-007: 1-TB-Image `2026-10-29_1133_nvme0n1` auf VM mit 64 GB → Anpassen: nicht möglich (belegt ~397 GB) – ✔ 10.11. (Okuli: Probe-VM VM-Klein 64 GB, Prüftext „Anpassen: nicht möglich – … auf nvme0n1p4 sind 397.7 GB belegt, mit Reserve 437.4 GB nötig …“; Vergrössern auf 1001 GB möglich, nicht gestartet; Probe-VM gelöscht)
- [x] Neue VM mit Profil VM-Win11 → 256 GB, Modell „Okula NVMe SSD 256GB“; bestehende VMs unverändert – ✔ 10.11. (Okuli: Dialog zeigt NVMe-SSD 256 GB)

### 14. Stick fertig und Prüfung am Schluss (Ä-038)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick nötig).
- [x] *Menü → Agent-USB-Stick erstellen …* → während des Baus steht unter dem Balken fett „Stick erst abziehen, wenn
      „Stick fertig“ erscheint.“; im Log „Stick wird geprüft“ kurz vor dem Ende; danach Fenster „Agent-Stick fertig“,
      Text „Der Stick kann jetzt abgezogen werden.“, Knopf „OK“; Balken „Stick bereit“, Hinweis verschwunden;
      Stick startet am Gerät – teilweise ✔ 10.11. (Okuli: Hinweis fett während des Baus, Popup „Agent-Stick fertig“ mit OK, Balken 100 %, Hinweis danach weg; am Server nachgeprüft: okula-agent.squashfs 3,4 MB, gültiger Kopf. Log-Zeile „Stick wird geprüft“ und Start am Gerät ✔ Dominik 10.11.)
- [ ] *Restore-Stick aus Image …* → am Ende „Restore-Stick fertig“; Stick spielt das Image am Gerät zurück
- [ ] *Boot-Stick aus ISO …* → am Ende „Boot-Stick fertig“ (bzw. rot „Stick nicht fertig“ bei Fehler)
- [ ] Andere Fehlermeldungen „Aktion fehlgeschlagen“ (z. B. Wake-on-LAN bei einem Gerät ohne bekannte
      Kabel-Netzwerkkarte) → Knopf heisst jetzt „Schliessen“

### 15. Hardware-Test: Prozessor-Fehler seit dem Start (B-011)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **neuen Agent-Stick** erstellen.
- [x] SRV-002 mit neuem Stick starten, Reiter *Hardware-Test* → *Schnelltest* → „CPU unter Last“ mit Hinweis auf
      Hardware-Fehler (CPU 3, Bank 0, Anzahl), Details „Hardware-Fehler CPU 3, Bank 0 (korrigiert): … Mal seit dem
      Start“ mit Beispielzeilen; Protokoll-PDF zeigt dasselbe. **Gelb**, wenn während der Minute Last keine neuen
      Meldungen kamen; meldet CPU 3 wie auf dem Foto jede Sekunde einen Fehler, kommen während der Last neue dazu →
      **rot** („… während der Last gemeldet …“) – ✔ 11.11. (Dominik; Netzwerkstart, Schnelltest 10:51: gelb, CPU 3 Bank 0
      korrigiert 37 Mal + 2 ohne Zuordnung seit dem Start, keine neuen während der Last)
- [ ] Gerät ohne MCE (z. B. EliteBook) → „CPU unter Last“ weiterhin grün, Detail „Hardware-Fehler: keine seit dem Start“
- [x] Erscheint stattdessen „Hardware-Fehler nicht prüfbar (Kernel-Protokoll nicht lesbar)“: am Gerät
      `journalctl -k -b | tail` und `dmesg | tail` prüfen und an Okuli melden – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 16. Windows-Kontoname (B-012)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] CompactPlayer (bzw. VM-Zwilling „VM-CompactPlayer-1“): *OS installieren …* mit Windows-ISO, *Benutzername*
      vorbelegt mit „Okula“ → Installation läuft ohne Eingriff bis zum Anmeldebildschirm, Konto „Okula“ meldet sich
      einmal automatisch an und verlangt ein neues Passwort (keine Neustart-Schleife) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Im selben Dialog *Benutzername* „Benutzer“ (auch „ benutzer “) → unter der Disk erscheint die Meldung
      „Der Name ‚Benutzer‘ ist in Windows … vergeben …“, *Installieren* bleibt gesperrt; „Okula“ → wieder frei
- [ ] *Boot-Stick aus ISO …* (Windows), *Benutzername* „Administrator“ → *Stick erstellen* zeigt Fenster
      „Benutzername nicht möglich“, der Stick wird nicht gelöscht

### 17. Windows für Master-Image im Audit-Modus (I-038)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Am VM-Zwilling
(z. B. „VM-CompactPlayer-1“), danach am echten Gerät.
- [ ] *OS installieren …* mit Windows-ISO: Häkchen *Für Master-Image (Audit-Modus)* → Windows-Schlüssel, Lokales
      Konto, Benutzername, Passwort und Computername ausgegraut; Region, Datenschutz, BitLocker bleiben wählbar;
      unter der Disk steht „Startet im Audit-Modus für ein Master-Image …“. Bei einer Linux-ISO kein Häkchen
- [ ] Installation läuft ohne Eingriff und startet im **Audit-Modus** (Administrator angemeldet, Sysprep-Fenster
      erscheint); kein Konto „Okula“ angelegt
- [ ] Setup-Partition „OKULASETUP“ weg, C: über die ganze Disk (Datenträgerverwaltung);
      `C:\Windows\Temp\okula-aufraeumen.log` vorhanden
- [ ] Nach ca. 3 Minuten: `C:\Windows\Panther\unattend.xml` **fehlt** (`dir C:\Windows\Panther`)
- [ ] Tastatur Schweiz, Formate de-CH, Zeitzone Zürich gesetzt
- [ ] Neustart im Audit-Modus → startet wieder im Audit-Modus (kein OOBE)
- [ ] Log des Auftrags nennt die nächsten Schritte (Sysprep … /generalize /oobe /shutdown, Disk-Image, Master);
      Verlauf „Windows-Installation … für Master-Image (Audit-Modus) → …: vorbereitet …“
- [ ] VM: Snapshot „vor Sysprep“ → Sysprep → mit Agent *Disk-Image erstellen …* → als Master markieren
- [ ] Image mit *Danach anpassen* zurückspielen → startet **nicht** im Audit-Modus, sondern in die normale
      Einrichtung mit Gerätename und Windows-Schlüssel (und ggf. Konto)
- [x] Ohne Häkchen: Direktinstallation wie bisher (Konto, Computername, Schlüssel) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 18. Direktinstallation mit OEM-Schlüssel: Setup-Partition (B-013)
An einem Gerät mit Windows-Schlüssel im BIOS (OEM, z. B. HP/Lenovo-Notebook), Windows Pro/Home – nicht Enterprise.
- [ ] *OS installieren …* mit Schlüssel aus dem BIOS → nach der Einrichtung in der Datenträgerverwaltung prüfen: Setup-Partition „OKULASETUP“ **weg** und C: über die ganze Disk? (bleibt sie stehen: B-013 bestätigt)
- [ ] `C:\Windows\Temp\okula-aufraeumen.log` vorhanden?

### 19. Windows anpassen (I-039)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu erstellen** (neuer
Agent-Befehl). Je eine VM mit Windows 10 Pro 22H2 und Windows 11 Pro (installiert, mit lokalem Konto, z. B. „Okula“),
Windows ganz heruntergefahren, dann mit dem Agent starten.
- [ ] Rechtsklick auf das Gerät → *Windows anpassen …* (auch *Tools* und Knopf im Gerätefenster): Dialog mit allen
      Gruppen; Vorlage *Player* setzt alles ausser *Kamera* und *Druckwarteschlange*, „Vorlage: Player“;
      ein Häkchen ändern → „Vorlage: Player (geändert)“; *Senden* gesperrt, bis Benutzername und Passwort da sind
- [ ] Vorlage *Player* senden → Auftrag „Windows anpassen“ fertig, Log nennt die Auswahl (ohne Passwort), Verlauf
      „Windows anpassen (Vorlage Player: …): Startskript abgelegt …“
- [ ] Neustart in Windows → `C:\Windows\Temp\okula-windows-anpassen.log`: je Einstellung „ok“ (Fehler mit Grund),
      „Ende: … ok, … mit Fehler“; **kein Passwort** im Protokoll
- [ ] Store-Apps weg (Xbox, Bing-Wetter/News, Solitaire, Store …; Kamera noch da), auch für ein neu angelegtes Konto;
      `Get-AppxProvisionedPackage -Online` ohne die entfernten Apps
- [ ] Automatische Anmeldung als „Okula“ (spätestens beim zweiten Start); Energieplan Höchstleistung, Bildschirm/
      Standby „Nie“, kein Ruhezustand/Schnellstart, kein Sperrbildschirm; Dateiendungen und versteckte Dateien sichtbar,
      Explorer öffnet „Dieser PC“, Symbole auf dem Desktop; Dienste WSearch/SysMain/RemoteRegistry „Deaktiviert“
- [x] Danach weg: `C:\Windows\System32\GroupPolicy\Machine\Scripts\Startup\okula-windows-anpassen.*`, Eintrag in
      `scripts.ini`, `*.okula-nachher`; `gpt.ini` gelöscht (vorher keine) bzw. wie vorher mit höherer Version;
      unter `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Group Policy\Scripts\Startup` kein Okula-Eintrag – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Zweiter Neustart: **kein erneuter Lauf** (keine neuen Zeilen im Protokoll)
- [ ] Vorhandene lokale Gruppenrichtlinie (z. B. mit `gpedit.msc` eine Einstellung und ein eigenes Startskript
      setzen) → *Windows anpassen* senden → nach dem Lauf beides noch da und wirksam (`gpresult /r`)
- [ ] Vorlage *Laptop* an der zweiten VM: Updates unverändert, Kamera und Store bleiben, keine automatische Anmeldung
- [ ] Windows im Schnellstart (normal „Herunterfahren“) → Meldung „Windows ist im Ruhezustand bzw. Schnellstart …“,
      nichts abgelegt
- [ ] Gerät ohne Windows (z. B. Linux) → Meldung „kein Windows erkannt“, nichts gesendet
- [ ] Automatische Anmeldung mit einem Konto, das es nicht gibt → Protokoll „FEHLER Automatische Anmeldung: Konto … nicht
      vorhanden – nichts gesetzt“, die übrigen Einstellungen „ok“
- [ ] Dauer der App-Entfernung am echten Gerät (Startskripte haben eine Wartezeit von 10 min, danach bricht Windows sie
      ab – Protokoll muss „Ende“ zeigen)
- [ ] DEMO-PC: *Windows anpassen …* → Auftrag nach wenigen Sekunden „fertig“

### 20. Direktinstallation auf Disk mit altem Windows (B-014, Ä-039, B-015)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent geändert). Am CompactPlayer 1 (bzw. VM mit installiertem, hart ausgeschaltetem Windows).
- [ ] *OS installieren …* auf eine Disk, auf der schon ein Windows aus einer früheren Direktinstallation liegt →
      Log des Auftrags zeigt „Alte Daten auf den neuen Partitionen werden gelöscht …“ und „Windows-Partition wird
      geprüft …“; `install.cmd` findet die Windows-Partition, Installation läuft ohne Eingriff durch
- [ ] Zweiter Versuch direkt hintereinander (ohne Windows zu starten) → ebenfalls ohne Fehler
- [ ] `okula\install.log` (vor dem Aufräumen bzw. bei einem Fehler): Zeile „Windows-Partition C: - Markierung …“
- [ ] Fehlerfall-Diagnose sichtbar (absichtlich auslösen, z. B. am VM-Zwilling: nach „vorbereitet“ vor dem Neustart
      ausschalten, auf der Windows-Partition Bezeichnung auf „Windows“ ändern und Markierung löschen, dann von der
      Setup-Partition starten): Editor zeigt
      oben den Kasten „Nach dem Schliessen dieses Fensters schaltet sich das Geraet aus …“, darunter Laufwerksliste
      (`list volume`) und je Laufwerk Markierung ja/nein und Inhalt; das Laufwerk mit „Windows“ wird **nicht**
      formatiert
- [ ] Im selben Zustand Shift+F10 → öffnet sich eine Eingabeaufforderung? Sonst Weg über *Datei → Öffnen*,
      Dateityp „Alle Dateien“, `X:\Windows\System32\cmd.exe` mit Rechtsklick → Öffnen (Ergebnis melden, Hilfe ggf.
      anpassen); nach dem Schliessen des Editors schaltet sich das Gerät aus
- [ ] Nur Bezeichnung „OKULAWIN“ ohne Markierung (Markierungsdatei löschen) → Installation läuft trotzdem durch,
      `install.log`: „Markierung … fehlt, Laufwerke mit Bezeichnung OKULAWIN: 1“
- [ ] Meldung bei nicht übernommenem Schreiben: nicht künstlich auslösbar; falls sie am CompactPlayer erscheint
      („Schreiben auf die Disk wird nicht übernommen – Disk prüfen (Windows-Partition …)“), Auftrag bricht ab,
      Gerät startet **nicht** neu, kein Starteintrag „Okula Windows-Installation“ als BootNext → Meldung samt Klammertext
      notieren (Hinweis auf die SSD, B-014 in [TECHNIK.md](TECHNIK.md))
- [ ] Startet nach der Installation direkt Windows (CompactPlayer, B-015): nach `dism`/`bcdboot` startet das Gerät
      **nicht** erneut die Setup-Partition (kein zweiter Lauf von `install.cmd`), sondern das neue Windows. Falls
      möglich `okula\install.log` vor dem Aufräumen ansehen: „Windows Boot Manager an erste Stelle - Rueckgabe 0“ und
      `bcdedit /enum firmware` nachher mit `{bootmgr}` zuoberst in `displayorder` (dafür kein neuer Agent-Stick nötig)

### 21. Grafikkarte im Inventar (I-037)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent geändert, neu mit `pciutils`). Grösse des Agent-Teils vorher/nachher notieren (erwartet: weniger als 1 MB mehr).
- [x] ✔ 17.11. (Dominik: Grafikkarte wird gelesen) CompactPlayer (Master, NVIDIA GT 740): vom neuen Stick starten, *Inventar neu einlesen* → Übersicht zeigt
      „Grafikkarte 1“ (Intel-Onboard, falls im BIOS aktiv) und „Grafikkarte 2“ „NVIDIA GeForce GT 740 (GK107)
      (0000:01:00.0)“ bzw. bei nur einer Karte „Grafikkarte“; HDMI-Audio der Karte erscheint **nicht**; Tooltip
      zeigt PCI-Adresse, IDs `10de:0fc8`, Hersteller der Karte und Treiber (z. B. nouveau)
- [ ] Laptop mit Intel-Grafik: *Inventar neu einlesen* → eine Zeile „Grafikkarte“, z. B. „Intel … Graphics (…)“
- [ ] VM (Agent in der VM): *Inventar neu einlesen* → Grafik der VM (z. B. „Red Hat …“ bzw. „QEMU …“), kein Fehler
- [ ] Gerät mit altem Inventar (noch nicht neu eingelesen) → Übersicht ohne Zeile „Grafikkarte“, sonst unverändert
- [ ] *VM mit dieser Hardware erstellen …* vom CompactPlayer → Vorschau zeigt Zeile „Grafikkarte“ mit ✖ „Standard-Grafik
      der VM (nicht nachgebildet)“, die VM-Hardware ist wie bisher
- [ ] DEMO-PC → Übersicht „Grafikkarte“ „Intel Iris Xe Graphics (TigerLake-LP GT2)  (0000:00:02.0)“
- [ ] Video-Server mit mehreren GPUs (falls verfügbar): jede Karte einzeln, gleiche Modelle mit verschiedenen
      PCI-Adressen, Reihenfolge nach Adresse

### 22. Einstellungen aus dem Audit-Modus (Ä-040)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent geändert: neues Modul `winprofile.py`). Am besten an einer VM mit Windows 10 (Snapshot „vor Sysprep“).
- [ ] VM im Audit-Modus (I-038): Desktop-Symbole anordnen, **VLC** und **Explorer** an die Taskleiste heften (Edge
      lösen, Reihenfolge merken), Explorer-Ansicht ändern (z. B. Details, Dateiendungen ein), Hintergrund ändern;
      kein weiteres Konto anlegen → Sysprep `/generalize /oobe /shutdown` → *Disk-Image erstellen …* → als Master markieren
- [ ] *Image zurückspielen*: unter *Danach anpassen* steht **„Einstellungen des Administrators übernehmen (Master)“**,
      angehakt, Tooltip erklärt es; mit *Danach anpassen* aus ist das Häkchen ausgegraut
- [ ] Log des Auftrags: „Anpassen: Gerätename und Windows-Schlüssel, Einstellungen des Administrators (Master-Image)“
      und „Einstellungen des Administrators werden übernommen – Taskleiste: VLC media player, Explorer“ (Reihenfolge
      wie am Administrator)
- [ ] Erster Start, Konto anlegen bzw. lokales Konto aus dem Dialog → Benutzer hat Symbol-Anordnung, Explorer-Ansicht,
      Hintergrund und die Taskleiste (VLC, Explorer in dieser Reihenfolge, Edge nicht mehr)
- [ ] Zweiten neuen Benutzer anlegen und anmelden → gleiche Einstellungen und Taskleiste
- [ ] Am Gerät: `C:\Users\Default\AppData\Local\Microsoft\Windows\Shell\LayoutModification.xml` enthält die Pins;
      `C:\Windows\Panther\setupact.log` bzw. `UnattendGC\setupact.log`: CopyProfile ohne Fehler; ob Windows meldet
      „Eine App-Standardeinstellung wurde zurückgesetzt“ (Hinweis Microsoft, nicht umgesetzt) – notieren
- [ ] Gegenprobe Häkchen aus: neuer Benutzer hat Standard-Taskleiste und Standard-Desktop, keine
      `LayoutModification.xml` im Standardprofil
- [ ] Automatisierung: Schritt *Anpassen* zeigt das Häkchen (Standard an), Wert bleibt nach Tool-Neustart und in
      Vorlagen; Durchlauf → gleiche Logzeilen wie oben
- [ ] Programm ohne Eintrag im Startmenü (z. B. portable `.exe` angeheftet) → liegt nach dem Zurückspielen als
      Verknüpfung unter Startmenü → *Okula* und ist auf der Taskleiste
- [ ] **Windows 11** (VM): gleicher Ablauf – Windows startet normal, nichts kaputt; ob die Taskleiste übernommen
      wird, notieren (offen, [TECHNIK.md](TECHNIK.md) „Einstellungen des Administrators übernehmen“)
- [ ] DEMO-PC: *Image zurückspielen* mit Häkchen → Log nennt „Taskleiste: Explorer, Microsoft Edge, VLC media player“

### 23. Software installieren (I-020)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent geändert: neuer Befehl `software`). **Seit Ä-041** kommen die Programme aus der Software-Bibliothek
(*Extras → Software-Bibliothek …*, Prüfungen zum Laden und Bearbeiten in Abschnitt 25) – nicht mehr aus
`Verteilen\Software`. In die Bibliothek laden: z. B. `vlc-3.0.24-win64.exe` (NSIS), den Adobe Reader
(`AcroRdrDC….exe` bzw. `.msi`), ein Programm unbekannten Typs und einen Ordner mit mehreren Dateien.
- [x] **Direktinstallation (VM, Windows 10 oder 11)**: *OS installieren …* mit **VLC + Adobe Reader** → Log nennt die
      Programme; `okula\install.log` auf der Setup-Partition: „Software kopiert“, „Startskript Software eingerichtet“;
      nach dem ersten Start sind beide installiert, **ohne Klick**; `C:\Windows\Temp\okula-software.log` mit Start/ok
      je Programm und „Ende: 2 ok, 0 mit Fehler“; `C:\ProgramData\Okula` gelöscht; Aufgabenplanung ohne
      „Okula Software installieren“; `C:\Windows\System32\GroupPolicy` ohne `okula-software.*` – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Notieren, **wann** installiert wurde: vor der ersten Anmeldung (SetupComplete bzw. Startskript) oder erst danach;
      bei Rückgabewert 3010 genau **ein** Neustart nach dem letzten Programm – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Direktinstallation mit **OEM-Schlüssel** (Gerät mit Schlüssel im BIOS): Installation trotzdem (Startskript der
      Gruppenrichtlinie, B-013) – ggf. erst beim nächsten Start
- [ ] **Master im Audit-Modus**: *OS installieren …* mit *Für Master-Image (Audit-Modus)* und VLC → Programme sind im
      Audit-Modus installiert, `C:\Windows\Panther\unattend.xml` ist weg, Setup-Partition entfernt; danach Sysprep →
      Image → zurückspielen: VLC ist im Master
- [ ] **Zurückspielen mit *Danach anpassen*** (generalisiertes Master-Image): Liste *Software installieren* unter
      *Danach anpassen*, VLC ankreuzen → Log „Software … abgelegt“, Verlauf „Software: VLC … (wird beim ersten Start
      installiert)“; nach der Ersteinrichtung ist VLC installiert (notieren: schon vor der ersten Anmeldung oder erst
      beim nächsten Start); zusammen mit Ä-040 (Einstellungen des Administrators) und I-039 (Windows anpassen vor dem
      ersten Start senden) → beide Protokolle vollständig, lokale Gruppenrichtlinie danach wie vorher
- [ ] **Lange Installation** (z. B. grosses Paket > 10 min oder Testprogramm, das 12 min wartet): wird nicht abgebrochen,
      Protokoll „Installation läuft als geplante Aufgabe weiter“, danach „ok“
- [ ] Ordner als *Nur kopieren* (z. B. „System Tools“) → liegt danach auf dem Desktop unter `Software\system-tools`
      (Name des Eintrags in der Bibliothek)

### 24. Start ohne GRUB-Meldung (B-016)
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick neu erstellen** (GRUB-Konfiguration geändert).
- [ ] **Start ohne GRUB-Meldung**: CompactPlayer 1 vom neuen Agent-Stick starten → keine Meldung
      „error: file `/boot/grub/font.pf2' not found“, grafisches Menü mit Okula-Logo wie bisher, Agent startet normal
- [ ] Zweites Gerät (UEFI, z. B. Laptop oder VM) vom selben Stick → ebenfalls ohne Meldung, Menü mit Logo

### 25. Software-Bibliothek (Ä-041)
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick nötig).
- [ ] **Aufräumen:** Nach dem Start (NAS verbunden) Statuszeile „Verteilen/Software aufgeräumt: 21 alte
      Software-Beschreibung(en) …“; in `Verteilen\Software` sind die versteckten `.<Name>.okula.json` weg, alle übrigen
      Dateien und Ordner (OBS & plugin, Browser, ZIP, portable Tools …) unverändert; *Ordner senden → Software* wie bisher
- [ ] *Extras → Software-Bibliothek …* öffnet das Fenster; auf dem NAS gibt es den Ordner `Software-Bibliothek` neben
      `Verteilen`; Liste leer („Noch keine Programme …“)
- [ ] **Ins Tool laden …** mit `vlc-3.0.24-win64.exe` von einem USB-Datenträger → Balken, danach Zeile
      „VLC media player · 3.0.24 · NSIS · /S · 0, 3010 · bereit“; auf dem NAS `Software-Bibliothek/vlc-3.0.24/`
- [ ] Datei aus `Verteilen\Software` laden (Dateiwahl auf dem NAS) → Kopie in der Bibliothek, `Verteilen\Software`
      unverändert
- [ ] **Doppel:** dieselbe Datei nochmals laden (auch umbenannt) → Statuszeile „… ist schon in der Bibliothek …“,
      kein zweiter Eintrag
- [ ] **Ordner laden …** mit `YSUSB_V213_Win` (setup.exe und Treiberdateien) → ein Eintrag, Installer `setup.exe`;
      Ordner mit mehreren Installern (z. B. „Browser“ mit Chrome und Firefox) → Rückfrage *Installer wählen*
- [ ] Dateien/Ordner aus dem Dateimanager ins Fenster ziehen → werden nacheinander geladen
- [ ] **Abbrechen** während eine grosse Datei kopiert wird → Statuszeile „… abgebrochen – in der Bibliothek bleibt
      nichts Halbes zurück“; auf dem NAS kein Rest (`.…partial`) und kein Eintrag
- [ ] In der Liste Programm, Version, Parameter und Rückgabewerte direkt ändern (Zelle anklicken, Enter) → bleibt nach
      *Aktualisieren* bzw. neuem Öffnen; „Parameter fehlt“ wird nach Eintrag der Parameter „bereit“; ungültige
      Rückgabewerte → Meldung „Nicht gespeichert“
- [ ] *Bearbeiten …*: Art *Nur kopieren* für einen Werkzeug-Ordner, Installer im Ordner wechseln
- [ ] **Neue Version:** `vlc-3.0.23-win64.exe` laden, Parameter ändern, dann `vlc-3.0.24-win64.exe` laden → neue Zeile
      übernimmt die Parameter (Hinweis beim Mauszeiger „Parameter von „vlc-3.0.23“ übernommen“), alte Zeile bleibt
- [ ] **Löschen** (Knopf oder Entf) mit Rückfrage → Eintrag und Ordner auf dem NAS weg; Automatisierung mit der
      gelöschten alten Version nimmt die neue; ein ganz gelöschtes Programm steht in der Auswahl als „fehlt in der
      Bibliothek“ und im Log des Auftrags „… fehlt in der Software-Bibliothek – übersprungen“
- [ ] Auswahl *Software installieren* (OS installieren, *Danach anpassen*, Automatisierung) zeigt nur die Bibliothek;
      Reiter *Dateien* hat keinen Knopf *Software …* mehr

**Installer-Typen erkennen (Ä-043)** – nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer
Agent-Stick nötig).
- [ ] **Araneo, schon geladen:** Eintrag `AraneoInstaller` markieren → *Neu erkennen* (ohne Rückfrage, wenn nicht von Hand
      geändert) → Zeile „Araneo · 1.10.2 · Luminex Network Intelligence · Qt Installer Framework · `install --root
      "C:\Program Files\Araneo" --accept-licenses --accept-messages --default-answer --confirm-command` · 0 · bereit“
- [ ] **Araneo an der VM:** Windows-VM zurückspielen mit *Danach anpassen* und Software „Araneo“ → nach dem ersten Start
      `C:\Program Files\Araneo` vorhanden, Araneo im Startmenü; `C:\Windows\Temp\okula-software.log`: „ok Araneo 1.10.2:
      Rückgabewert 0“, kein Fenster blieb offen
- [ ] **Weiterer neuer Typ an der VM:** z. B. `Event Master Toolset Rev 10.2.0.4128 Installer.exe` (InstallBuilder,
      `--mode unattended --unattendedmodeui none`) oder `Kards-1.3.1-windows-x64.exe` (electron-builder, `/S /allusers` –
      danach für einen normalen Benutzer im Startmenü sichtbar) → im Protokoll „ok …“
- [ ] **Neu erkennen mit Änderung von Hand:** Parameter eines Eintrags ändern, dann *Neu erkennen* → Rückfrage
      „… neu erkennen?“; *Abbrechen* lässt die Parameter, *Überschreiben* setzt die erkannten
- [ ] Rechtsklick auf eine Zeile → Menü *Bearbeiten …*, *Neu erkennen*, *Löschen*
- [x] **Hersteller:** Spalte *Hersteller* gefüllt (z. B. MSI `RODECaster App (2.0.111).msi` → „RØDE Microphones“), in der
      Zelle änderbar – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Parameter fehlt mit Hinweis:** `epson665751eu.exe` laden → Typ „InstallShield (InstallScript)“, unter der Liste
      „Was tun: InstallScript braucht eine Antwortdatei …“; `Firefox Installer.exe` → „7-Zip-SFX (selbstentpackend)“
      mit Hinweis; unbekannter Installer (z. B. `OKULA-Monitor-Setup.exe`) → „unbekannt“ mit Hinweis Herstellerdoku/VM – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] **MSIX/MSU:** eine `.msix` bzw. `.msixbundle` (z. B. aus dem Microsoft Store für Unternehmen) und ein `.msu`
      (Windows-Update aus dem Microsoft-Update-Katalog) laden → „bereit“; an der VM installiert (App für einen neuen
      Benutzer vorhanden bzw. Update unter *Installierte Updates*), Protokoll „ok …“ (MSU schon installiert →
      Rückgabewert 2359302 gilt als ok)

### 26. Win11 clean (Ä-042)
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick nötig). VM mit **Windows 11 Pro**
(am besten 24H2 mit aktuellen Updates, Netzwerk an), ein lokales Konto angemeldet gewesen.
- [x] *Windows anpassen …* → Vorlage **„Clean“** → Häkchen wie in der Hilfe (Kamera und Microsoft Store aus, Startmenü
      und Nachlauf an), *Senden* ohne Benutzername/Passwort möglich; Mauszeiger auf „Wiederinstallation … sperren“ →
      Hinweis Enterprise/Education – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Windows 10 VM, Vorlage „Clean“ → Protokoll „Startmenü …: Windows 10 – ohne Wirkung“, sonst wie Abschnitt 19

**Windows-Programme (Ergänzung 18.11.)**
- [ ] Dialog: Gruppe *Windows-Programme* zwischen *Apps* und *Updates*, alle Häkchen aus; Vorlagen „Player“, „Laptop“,
      „Clean“ setzen dort **kein** Häkchen; Mauszeiger auf *Medien-Erweiterungen* → Warnung, auf *Internet Explorer 11*
      → Hinweis IE-Modus
- [x] Nach „Clean“ (oben): Rechner, Editor, Paint, Fotos, Snipping Tool, Terminal, Medienwiedergabe und die
      Medien-Erweiterungen (`Get-AppxPackage -AllUsers *Extension*`) sind noch da – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Win11-VM nur *Rechner*, *Paint*, *Medienwiedergabe*, *WordPad*, *Schrittaufzeichnung*, *Windows Media Player
      (klassisch)*, *Math-Eingabe* anhaken → senden → Neustart: Protokoll „ok Windows-Programm entfernen: Rechner
      (Microsoft.WindowsCalculator entfernt)“, Paint („… entfernt“, Windows-Funktion MSPaint „nicht vorhanden“),
      WordPad „Windows-Funktion nicht vorhanden“ (24H2) bzw. „entfernt“; `Get-WindowsCapability -Online | ? State -eq
      Installed` ohne StepsRecorder, WindowsMediaPlayer, MathRecognizer; Edge, Einstellungen, Suche und
      Windows-Sicherheit funktionieren; nach einem weiteren Neustart nichts zurück
- [ ] Win10-VM *Editor*, *Paint*, *Internet Explorer 11* → klassischer Editor bzw. Paint entfernt (Windows-Funktion),
      IE11 weg (`Get-WindowsCapability -Online -Name Browser.InternetExplorer*` → NotPresent)

**Korrektur B-017 (19.11.) – VM-Win11-test, Windows 11 Pro 24H2 (Build 26100.x)**
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick). Die VM kann die schon einmal
angepasste sein (der falsche Wert von Ä-042 wird ersetzt).
- [x] **Keine Wetteranzeige** („11°C …“) und kein Widgets-Knopf in der Taskleiste; `HKLM\SOFTWARE\Policies\Microsoft\Dsh`
      `AllowNewsAndInterests` = 0; Protokoll „ok Store-Apps entfernen: Widgets (Richtlinie „Widgets zulassen“ aus; …)“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Protokoll **ohne falsche FEHLER**: keine Zeile „(vorinstalliert): Das System kann die angegebene Datei … nicht
      finden“; jede App-Zeile nennt die entfernten Pakete („… entfernt“) bzw. „nicht vorhanden“; gibt es doch einen
      FEHLER, steht davor „…, … entfernt; Fehler: …“ – Text notieren – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Zum Vergleich (Rückmeldung an Okuli): Ist der Bereich **„Empfohlen“** („Erste Schritte“ u. a.) noch da?

**Korrektur B-018 (24.11.) – VM-Win11-clean, Windows 11 Pro 25H2, bestehendes Konto (z. B. „Okula-test“)**
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick). Das Konto hat vorher ein
eigenes Startmenü (mehrfach angemeldet), die Registry hat ggf. noch Reste früherer Läufe.

**Korrektur B-019 (24.11.) – VM-Win11-clean ab Snapshot „frisch“, Windows 11 Pro 25H2, Konto ohne Passwort**
*Abgelöst durch B-020 (Gesamttest 24.11.: SyncForegroundPolicy wirkt nicht, Windows meldet trotzdem vor dem Skript
an) – nicht mehr prüfen, stattdessen „Korrektur B-020“ unten.*
Nach `git pull && sudo ./install.sh` das Tool neu starten und **den Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent-Code geändert). Wie am 24.11.: *Windows anpassen* (alle Optionen bzw. Vorlage wie im Gesamttest) und
*Software installieren* (virtio-Gasttools) zusammen senden, dann **nur einmal** neu starten.

**Korrektur B-020 (24.11.) – VM-Win11-clean ab Snapshot „frisch“, Windows 11 Pro 25H2, Konto ohne Passwort**
Nach `git pull && sudo ./install.sh` das Tool neu starten und **den Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent-Code geändert). Wie im Gesamttest: *Windows anpassen* (Vorlage „Clean“ bzw. alle Optionen mit Startmenü und
Widgets) und *Software installieren* (virtio-Gasttools) zusammen senden, dann **nur einmal** neu starten und sich
anmelden, sobald die Anmeldung erscheint (auch wenn das Skript noch läuft).
- [x] Log des Auftrags *Windows anpassen*: „Vor dem Windows-Start gesetzt: Startmenü-Richtlinie (feste Kacheln),
      Startmenü von N Profil(en) zurückgesetzt …“ und „Vor dem Windows-Start gesetzt: Richtlinie „Widgets zulassen“
      aus …“, kein „Hinweis: …“; Agent-Log „… vor dem Windows-Start: Startmenü-Richtlinie gesetzt, …“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Vor dem Neustart (optional, z. B. mit dem Agent bzw. danach im Profil): `start2.bin.okula-<Datum-Zeit>` in jedem
      Profil mit Startmenü, `C:\ProgramData\Okula\StartPins.json` und `start-offline.ok` vorhanden – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Erste Anmeldung**, auch wenn sie vor dem Ende des Skripts kommt (Uhrzeit Anmeldung ____ / Start der
      Okula-Protokolle ____): Startmenü zeigt **nur die festen Kacheln** (kein WhatsApp, Adobe Express, LinkedIn …),
      **kein Wetter** in der Taskleiste – ohne weiteren Neustart – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Registrierung: `HKLM\SOFTWARE\Policies\Microsoft\Windows\Explorer` `ConfigureStartPins` = 1,
      `ConfigureStartPinsJSON` gesetzt; `HKLM\SOFTWARE\Policies\Microsoft\Dsh` `AllowNewsAndInterests` = 0;
      **kein** `SyncForegroundPolicy` unter `…\Policies\Microsoft\Windows NT\CurrentVersion\Winlogon` (Snapshot
      „frisch“) bzw. Wert wie vorher – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] `okula-windows-anpassen.log`: Startmenü-Zeile „ok … Startmenü schon beim Senden vor dem Windows-Start
      zurückgesetzt (Agent: …)“, **ohne** „beim Lauf angemeldet“; `start-offline.ok` danach weg, `StartPins.json` bleibt;
      Nachlauf-Aufgabe ohne `-StartSids` – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Beide Protokolle ohne FEHLER** (`okula-windows-anpassen.log` und `okula-software.log`): Zeile „Startskript und
      Gruppenrichtlinie aufräumen/aufgeräumt“ ok – bei einem der beiden ggf. mit Hinweis „Gruppenrichtlinie war schon
      zurückgelegt (anderes Okula-Startskript)“; kein „… `Startup\0\0` nicht vorhanden“, kein „SyncForegroundPolicy nicht
      zurückgesetzt“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Danach: `C:\Windows\System32\GroupPolicy` ohne `*.okula-nachher`, `scripts.ini` weg bzw. wie vorher, Registry
      unter `Group Policy\Scripts\Startup` und `State\Machine\Scripts\Startup` ohne `okula-*`-Einträge – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Nach 30 min: Nachlauf gelaufen (Protokoll „Nachlauf … Ende“), Aufgabe verschwunden; Startmenü bleibt
- [ ] Gegenprobe Fehlerfall: VM hart ausschalten (nicht herunterfahren), mit Agent starten, *Windows anpassen* senden →
      Log „Hinweis: Einstellungen vor dem Windows-Start nicht gesetzt (… nicht sauber geschlossen …)“ (Text seit
      B-021), Windows
      startet normal, das Startskript setzt es (Protokoll wie B-018/B-019); oder Meldung „Ruhezustand bzw.
      Schnellstart“ (dann ist dieser Teil nicht prüfbar)
- [ ] Optional VM mit Windows 11 vor 24H2 (Build < 26100): Log „Startmenü: Windows-Build … vor 24H2 – setzt nur das
      Startskript“, Widgets trotzdem offline

**Korrektur B-021 (24.11.) – VM-Win11-clean ab Snapshot „frisch“, Windows 11 Pro (Build 26200)**
Nach `git pull && sudo ./install.sh` das Tool neu starten und **den Agent-Stick bzw. Netzwerkstart neu erstellen**
(Agent-Code geändert: Offline-Werte, Uhr). *Windows anpassen* mit Vorlage „Clean“ **plus** *Sperrbildschirm aus*
senden (Clean enthält *Wiederinstallation von Werbe-Apps sperren* und das Startmenü), dann **nur einmal** neu starten.
- [x] Log des Auftrags: „Vor dem Windows-Start gesetzt: Richtlinie „Sperrbildschirm nicht anzeigen“ – kein
      Sperrbildschirm ab dem ersten Start“ und „… „Microsoft-Benutzererfahrungen deaktivieren“ – wirkt bei Windows
      Professional nicht (nur Enterprise/Education). Werbe-Platzhalter …“; Agent-Log „… Sperrbildschirm-Richtlinie
      gesetzt, Richtlinie Microsoft-Benutzererfahrungen gesetzt“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Erster Start: kein Sperrbildschirm** – Windows zeigt gleich die Anmeldung (bzw. meldet automatisch an) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Registrierung: `HKLM\SOFTWARE\Policies\Microsoft\Windows\Personalization` `NoLockScreen` = 1,
      `…\Windows\CloudContent` `DisableWindowsConsumerFeatures` = 1 – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Startmenü:** stehen WhatsApp, Adobe Express, LinkedIn wieder dabei, ist das bei Pro erwartet (laut Microsoft
      nur bei Enterprise/Education abschaltbar) – dann Protokoll-Zeile Startmenü mit „Hinweis: Windows Professional –
      Microsoft kann zusätzlich Werbe-Platzhalter anheften …“ und Zeile *Wiederinstallation …* mit „… bleiben evtl.,
      von Hand lösen“. Die drei Kacheln mit Rechtsklick → „Von Start lösen“ entfernen, abmelden, anmelden, nach dem
      Nachlauf (30 min) und nach einem Neustart: **bleiben weg** ____ (wenn nicht: als Bug melden) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Optional mit Windows 11 Enterprise oder Education (Probe-VM): Startmenü **ohne** WhatsApp, Adobe Express,
      LinkedIn bei der ersten Anmeldung; Log „… – keine Werbe-Apps und Werbe-Platzhalter ab der ersten Anmeldung“
- [x] **Zeitstempel in Ortszeit:** Uhrzeit beim Senden ____; Name `start2.bin.okula-<JJJJMMTT-hhmmss>` im Profil und
      `stamp=` in `start-offline.ok` (vor dem Start mit dem Agent bzw. danach im Profil) zeigen dieselbe Ortszeit
      (nicht 1 h vor); Agent-Journal „Uhr nach dem Server gestellt (ging 3600 s vor; Hardware-Uhr unverändert)“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Danach in Windows: Uhrzeit stimmt weiterhin (Hardware-Uhr nicht verändert), ohne Internet-Zeitabgleich prüfen
      (z. B. Netzwerk der VM kurz trennen) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### 27. Test-VMs mit Gastagent (I-041)
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick). Eine Test-VM mit Windows 11
(z. B. VM-Win11-test), am besten vorher Snapshot „vor Gastagent“. Gasttools aus Fedora virtio-win, stabile Version
(`virtio-win.iso`: `virtio-win-guest-tools.exe` bzw. `virtio-win-gt-x64.msi` + `guest-agent/qemu-ga-x86_64.msi`).
- [ ] *Extras → Neue virtuelle Maschine …*: Häkchen *Gastagent (nur Test-VMs)* ist **aus**, Mauszeiger darauf → Tooltip
      mit dem Grund (Standard-Hardware, Image auf echten Geräten)
- [x] **Option einschalten:** VM ausgeschaltet → *Hardware ändern …* → Häkchen *Gastagent (nur Test-VMs)* → Hinweis
      „Gastagent nur für Test-VMs …“ → *Übernehmen*; Verlauf „Hardware geändert: Gastagent aus → an“;
      `virsh -c qemu:///system dumpxml <VM>` zeigt `<controller type='virtio-serial' …>` und `<channel type='unix'>` mit
      `<target type='virtio' name='org.qemu.guest_agent.0' …/>` (Pfad von libvirt), sonst unverändert (Disk-Datei,
      Snapshots, MAC, UUID) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Geräteliste: Zustand „aus · Gastagent“; Gerätefenster: Zeile *Virtuelle Maschine* mit „Gastagent: VM nicht
      eingeschaltet“, Übersicht „… · Gastagent (nur Test-VMs)“
- [ ] **Start mit Overlay-Kette** (VM mit Snapshots): *Einschalten* bzw. *Einschalten und Agent starten* geht wie bisher
      (kein AppArmor-Fehler); bei Windows: Gerätefenster „Gastagent: keine Antwort“ (Gasttools fehlen noch)
- [x] **Gasttools installieren:** `virtio-win-guest-tools.exe` in *Extras → Software-Bibliothek …* laden → Typ
      „virtio-win-Gasttools (Burn)“, Parameter `/install /quiet /norestart`, Rückgabewerte 0, 1638, 1641, 3010, Status
      „bereit“ (alternativ die beiden MSI → „MSI (Windows Installer)“, `/qn /norestart`); an der VM über *OS installieren …*
      bzw. *Image zurückspielen …* → *Danach anpassen* wählen (oder von Hand in der VM) → `C:\Windows\Temp\okula-software.log`
      „ok …“; Dienst „QEMU Guest Agent“ läuft (`Get-Service QEMU-GA`) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **guest-ping antwortet:** am Server `virsh -c qemu:///system qemu-agent-command <VM> '{"execute":"guest-ping"}'` →
      `{"return":{}}`; Gerätefenster „Gastagent: antwortet“ (spätestens nach 30 s) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] **Befehl ausführen:** `virsh … qemu-agent-command <VM> '{"execute":"guest-exec","arguments":{"path":"powershell.exe",
      "arg":["-NoProfile","-Command","Get-ComputerInfo | Select OsName"],"capture-output":true}}'` → `pid`; danach
      `guest-exec-status` mit dieser `pid` → `out-data` (Base64) mit dem Windows-Namen – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] **Warnung beim Master:** Agent starten → *Disk-Image erstellen …* → Rückfrage „VM mit Gastagent – virtio-Treiber
      und qemu-ga sind im Image. Für Master-Images ohne Gastagent arbeiten.“; *Abbrechen* öffnet nichts, *Trotzdem
      fortfahren* öffnet den Dialog. Dasselbe bei *Als Master-Image markieren* eines Images dieser VM und bei
      *OS installieren …* mit *Für Master-Image (Audit-Modus)* (*Abbrechen* → Dialog bleibt offen, „Nicht gestartet: …“)
- [ ] Snapshot erstellen, zurück, löschen mit Gastagent wie bisher; automatischer Snapshot bei laufendem Agent geht
- [ ] **Option aus → Kanal weg:** VM aus → *Hardware ändern …* → Häkchen weg → `dumpxml` ohne `channel` und ohne
      `virtio-serial`; Liste ohne „Gastagent“; Windows startet weiter (Treiber bleiben bis zur Deinstallation)
- [ ] **Entfernen in Windows:** *Einstellungen → Apps* „Virtio-win-guest-tools“ deinstallieren (bzw. zurück zum Snapshot
      „vor Gastagent“) → Dienst „QEMU Guest Agent“ weg

### 28. Software installieren an einem Gerät mit Windows (Ä-044)
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer Agent-Stick). VM-Win11-clean (Windows läuft
schon, Option *Gastagent* an – Abschnitt 27), am besten vorher Snapshot „vor Software“. In der Software-Bibliothek
`virtio-win-guest-tools.exe` mit Status „bereit“ (Abschnitt 27).
- [ ] Windows ganz herunterfahren (Shift + „Herunterfahren“), *Einschalten und Agent starten*
- [ ] Rechtsklick auf die VM: **„Software installieren …“** direkt unter „Windows anpassen …“; ebenso *Tools →
      Software installieren …* und Knopf im Gerätefenster. Ohne Agent ausgegraut bzw. Meldung „… nicht verbunden“
- [ ] Dialog: nur „bereit“/„nur kopieren“ ankreuzbar, „Parameter fehlt“/„nur von Hand“ ausgegraut, Grund im Tooltip;
      *Senden* erst mit Auswahl; unten „werden beim nächsten Windows-Start still installiert“
- [ ] Gasttools wählen → *Senden*: Auftrag „Software installieren (…)“ im Reiter *Aufträge* mit Fortschritt; Log nennt
      Programm, Ablage auf der Windows-Partition, „Wird beim nächsten Windows-Start … installiert“
- [ ] Verlauf: „Software installieren (virtio-win … ) – wird beim nächsten Start installiert“
- [ ] VM neu starten (Agent-Stick bzw. Netzwerkstart weg) → Windows startet, `C:\Windows\Temp\okula-software.log`
      mit „ok …“ und „Ende: 1 ok, 0 mit Fehler“; `C:\Windows\System32\GroupPolicy\Machine\Scripts\scripts.ini` weg bzw.
      ohne `okula-software`
- [ ] Am Server: `virsh -c qemu:///system qemu-agent-command VM-Win11-clean '{"execute":"guest-ping"}'` →
      `{"return":{}}`; Gerätefenster „Gastagent: antwortet“
- [ ] **Zusammen mit Windows anpassen:** wieder Agent starten → erst *Windows anpassen …* (z. B. Vorlage „Clean“)
      senden, dann *Software installieren …* (anderes Programm, z. B. VLC) senden – Log „Ein weiteres
      Okula-Startskript (Windows anpassen) steht noch aus …“. Neustart: beide Protokolle (`okula-windows-anpassen.log`,
      `okula-software.log`) ok, danach `scripts.ini`/`gpt.ini` wie vorher (bzw. weg, wenn es vorher keine gab), keine
      Okula-Einträge mehr in `gpedit.msc` → *Computerkonfiguration → Windows-Einstellungen → Skripts → Starten*
- [ ] Umgekehrte Reihenfolge (erst Software, dann Windows anpassen) einmal wiederholen – Ergebnis gleich
- [ ] Gerät mit BitLocker bzw. ohne Windows: Meldung „kein Windows erkannt (oder … BitLocker) – nichts gesendet“
- [ ] Demo-Gerät: *Software installieren …* mit den Beispielen aus dem Demo-Speicher → Auftrag „fertig“, Verlauf

### Ä-045 Neustart-Knöpfe
Nach `git pull && sudo ./install.sh` das Tool neu starten; **neuer Agent-Stick nötig** bzw. Netzwerkstart neu
vorbereiten (neuer Agent-Befehl `bootnext`). Vorher `python3 -m unittest discover -s tests -t .` (Agent konnte die
Tests nicht ausführen).
- [ ] **Oberfläche:** unter der Geräteliste, im Gerätefenster (oben rechts) und im Rechtsklick-Menü je
      *Neustart in Windows* und *Neustart in den Agent*, kein „Neu starten“ mehr; Symbol *Herunterfahren* daneben.
      Gerätefenster: Knopfzeile nicht abgeschnitten (sonst melden)
- [ ] Echtes Gerät ohne Agent: beide Knöpfe ausgegraut, Tooltip „Gerät ist nicht mit dem Agent verbunden …“
- **VM-Win11-clean, beide Knöpfe** (Netzwerkstart eingeschaltet):
- [ ] Windows läuft, Agent nicht verbunden → *Neustart in Windows*: Rückfrage nennt „Disk zuerst“, VM startet Windows
      (auch wenn vorher im Reiter *Netzwerk* „Beim nächsten Start den Agent laden“ angehakt war – Haken danach weg)
- [ ] Windows läuft → *Neustart in den Agent*: VM startet über das Netzwerk den Agent, grüner Punkt
- [ ] Agent verbunden → *Windows anpassen …* senden → nach dem Auftrag sofort die Frage „Jetzt in Windows neu
      starten?“ mit *Neustart in Windows* / *Später*; *Neustart in Windows* → VM startet Windows, das Startskript läuft
- [ ] Wie oben mit *Software installieren …*, diesmal *Später* → nichts passiert; danach Knopf *Neustart in Windows*
- [ ] Agent verbunden → *Neustart in den Agent* → VM kommt wieder mit dem Agent
- [ ] Netzwerkstart aus (Tools → Netzwerkstart (PXE) …): *Neustart in den Agent* bei der VM ausgegraut mit Grund
- [ ] Verlauf je Neustart: „Neustart in Windows (vom Tool, VM: Disk zuerst)“ bzw. „… Netzwerk zuerst“
- **Ein echtes Gerät mit Agent-Stick (UEFI):**
- [ ] Mit Stick starten → *Neustart in Windows* (Stick bleibt stecken): Gerät startet Windows (BootNext),
      Agent-Bildschirm vorher „Nächster Start: Windows Boot Manager (Boot000x …)“; Verlauf „… einmalig über Windows Boot
      Manager“. Nächster Start ohne Zutun wieder wie vorher (Stick zuerst, BootOrder unverändert)
- [ ] Mit Stick starten → *Neustart in den Agent*: Gerät startet wieder den Agent vom Stick
- [ ] Gerät im BIOS-/Legacy-Modus (z. B. CompactPlayer): Rückfrage „Startziel nicht festgelegt“ mit Hinweis „Stick
      abziehen, sobald der Bildschirm dunkel wird“; *Trotzdem neu starten* → neu gestartet

### Ä-046 Neue Maschine in einem Durchgang
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer
Agent-Stick – Direktinstallation über die Setup-Partition, Zurückspielen und Automatisierung nutzen den Agent-Befehl
`tweak` von B-021). VM-Win11 (Windows 11 Pro 24H2/25H2-ISO), Option *Gastagent* an (Abschnitt 27), Snapshot vorher.
**Direktinstallation in einem Durchgang**
- [x] *OS installieren …*: unter *Windows-Anpassung* Software „virtio-win-Gasttools“ ankreuzen, Häkchen **Windows
      anpassen**, *Vorlage* „Clean“; Zeile darunter „Vorlage Clean: Apps (…), …“. *Einstellungen …* öffnet den Dialog
      *Windows anpassen* mit Knopf *Übernehmen*, *Automatische Anmeldung* ausgegraut (Tooltip); alle Häkchen setzen
      (ausser Anmeldung) → *Übernehmen* → Zeile „Vorlage Clean (geändert): …“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Häkchen *Für Master-Image (Audit-Modus)*: *Windows anpassen* ausgegraut, Grund darunter und im Tooltip; wieder aus – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Installieren: Log nennt „Windows anpassen (Vorlage …)“, die Optionen, „Setup-Umgebung vor dem ersten Start“,
      „Reihenfolge: zuerst die Software …“ und – mit Windows-Schlüssel – den Hinweis zum OEM-Schlüssel; Verlauf
      „Windows anpassen (…) – wird bei der Einrichtung vor der ersten Anmeldung umgesetzt“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Gerät installiert selbständig, **kein weiterer Durchgang**: bei der **ersten Anmeldung** Startmenü mit den
      festen Kacheln, **kein Wetter** in der Taskleiste, **kein Sperrbildschirm** beim ersten Start – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] `C:\Windows\Temp\okula-windows-anpassen.log`: erste Zeile „ok … Vor dem ersten Start gesetzt - Setup-Umgebung,
      Windows-Build …“, Startmenü-Zeile „schon bei der Installation vor dem ersten Start gesetzt …“, Ende ohne
      FEHLER; `okula-software.log` ohne FEHLER; Zeitstempel: Anpassen beginnt **nach** dem Ende der Software – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] `C:\Windows\Panther\UnattendGC\setupact.log`: SetupComplete.cmd gelaufen; erste Anmeldung erst danach
      (Ereignisanzeige: Anmeldung 4624 nach dem Ende des Protokolls) – belegt „vor der ersten Anmeldung“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Nachlauf: 30 min nach der Anmeldung läuft „Okula Windows anpassen Nachlauf“ (Protokoll „Nachlauf“), danach ist
      die Aufgabe weg – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] `scripts.ini`/`gpt.ini` unter `C:\Windows\System32\GroupPolicy` danach weg, Setup-Partition weg, C: gross – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Optional: Programm mit Rückgabewert 3010 (Neustart nötig) – Neustart erst nach *Windows anpassen*
      (Protokollzeile „Neustart 60 s nach Windows anpassen …“, seit B-022 vor den Zeilen des Skripts)
- [ ] Optional (B-013): Gerät mit OEM-Schlüssel im BIOS – Log-Hinweis; Richtlinien (Startmenü, Wetter,
      Sperrbildschirm) trotzdem ab dem ersten Start; übrige Einstellungen beim ersten Start über das Startskript
**Zurückspielen mit Danach anpassen**
- [ ] *Image zurückspielen* (Master-Image) → *Danach anpassen*: Häkchen *Windows anpassen*, Vorlage „Clean“; nur aktiv,
      wenn *Danach anpassen* an ist → Zurückspielen: Log „Windows anpassen (…)“, „Vor dem Windows-Start gesetzt: …“,
      bei Software „Ein weiteres Okula-Startskript … steht noch aus“; Verlauf mit der Auswahl
- [ ] Nach der Ersteinrichtung: bei der ersten Anmeldung Startmenü und kein Wetter; Protokoll ohne FEHLER
**Automatisierung**
- [ ] Reiter *Automatisierung*, Schritt *Anpassen*: *Windows anpassen* mit Vorlage „Clean“; *Als Vorlage speichern …*
      und bei einem anderen Gerät *Anwenden* → Auswahl übernommen; Tool neu starten → Auswahl noch da
- [ ] Einschalten: Rückfrage nennt „Windows anpassen: Vorlage Clean: …“; Durchlauf → Log und Verlauf „Windows
      anpassen (…) – wird beim ersten Windows-Start umgesetzt“, am Gerät wie oben

### B-022 Startmenü auf neu installiertem Windows, Protokoll der Direktinstallation
Nach `git pull && sudo ./install.sh` das Tool neu starten (**kein** neuer
Agent-Stick – nur Skript und Tool). VM-Win11-clean, Windows 11 Pro 25H2, Snapshot vorher. Hintergrund und Wege:
[TECHNIK.md](TECHNIK.md) „Startmenü auf neu installiertem Windows (B-022)“.
**Ohne Bereitstellungspaket (Stand nach dem Zusammenführen)**
**Protokoll der Direktinstallation einheitlich**
- [x] Im Protokoll beginnen **alle** Zeilen mit `JJJJ-MM-TT hh:mm:ss` – auch die erste aus der Setup-Umgebung
      („ok … Vor dem ersten Start gesetzt …“) und, mit Software, „Software wird noch installiert …“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] `Get-Content C:\Windows\Temp\okula-windows-anpassen.log` in **Windows PowerShell 5.1** und im Editor: Umlaute
      richtig („Startmenü“, nicht „StartmenÃ¼“); Datei beginnt mit BOM (`Format-Hex … | Select-Object -First 1`: EF BB BF) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Optional mit Programm, das 3010 meldet: Zeile „Neustart 60 s nach Windows anpassen …“ steht **vor** den Zeilen
      des Skripts, ebenfalls im einheitlichen Format; Nachlauf hängt danach ohne zweiten BOM an
**Bereitstellungspaket erzeugen und prüfen (Okuli, an einer Windows-VM)**
- [x] Windows Configuration Designer (Store-App) installieren; *Erweiterte Bereitstellung* bzw. Kommandozeile
      `icd.exe /Build-ProvisioningPackage /CustomizationXML:customizations.xml /PackagePath:StartPins.ppkg` mit
      `okula_recovery/assets/startpins/customizations.xml` (in der GUI: Laufzeiteinstellungen → Policies → Start →
      ConfigureStartPins = JSON aus `StartPins.json`, eine Zeile; Besitzer IT-Administrator, ohne Verschlüsselung
      und Signatur) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Von Hand an VM-Win11-clean (frisch installiert, Standard-Layout): `Install-ProvisioningPackage -PackagePath
      StartPins.ppkg -QuietInstall` als Administrator → abmelden, `start2.bin` umbenennen, anmelden → **feste
      Kacheln?** (entscheidet, ob das Paket den Befund löst) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Wenn ja: `StartPins.ppkg` und `StartPins.ppkg.json` (= Inhalt von `StartPins.json`) nach
      `okula_recovery/assets/startpins/` committen; Tests grün; Direktinstallation „Clean“ erneut → Protokoll
      „ok Startmenü … Bereitstellungspaket StartPins.ppkg installiert“, **kein** „Hinweis Startmenü“ im Log des
      Auftrags, Startmenü bei der ersten Anmeldung mit festen Kacheln; `Get-ProvisioningPackage -AllInstalledPackages`
      zeigt „Okula StartPins“; danach eigene Kachel anheften, ab-/anmelden → bleibt sie (`applyOnce` über die CSP)? – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### B-025 Automatisierung bricht bei BitLocker ohne Backup ab
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer
Agent-Stick – nur das Tool). VM mit BitLocker auf der Windows-Partition (Snapshot vorher) oder ein Gerät mit BitLocker.
- [ ] Automatisierung mit *Backup* „Benutzerdaten“ einschalten, Gerät mit dem Agent starten → Lauf bricht in
      Schritt 1/5 ab: Banner am Gerät und Verlauf „Automatisierung fehlgeschlagen – Schritt 1/5 Backup: Backup nicht
      möglich: <Partition> ist mit BitLocker verschlüsselt – nichts gelöscht …“; Automatisierung bleibt eingeschaltet
- [ ] Disk unverändert: Windows startet danach wie vorher (bzw. VM: Disk-Prüfsumme vor/nach gleich)
- [ ] Optional Windows mit Schnellstart heruntergefahren (ohne BitLocker): Abbruch mit „… lässt sich nicht lesen (…)
      – nichts gelöscht. Windows ganz herunterfahren …“ – nur wenn der Agent die Partition tatsächlich nicht einhängt
- [ ] Gegenprobe: dieselbe Disk mit *Backup* „ganze Disk“ → Lauf geht weiter (Disk-Image, dann Zurückspielen)
### B-026 Image während des Zurückspielens gesperrt
Demo-Gerät einschalten, *Image zurückspielen* mit einem Demo-Image starten
(läuft lange genug); bei einer echten VM ebenso mit einem Image im Archiv-Ordner.
- [ ] Während der Auftrag läuft: Rechtsklick auf das Image → *Löschen …* → Meldung „„…“ wird gerade von
      „Zurückspielen …“ verwendet – erst nach Ende löschen/verschieben.“, keine Rückfrage, nichts gelöscht
- [ ] Image mit der Maus in einen anderen Ordner bzw. *Nach „Nicht einsortiert“* → gleiche Meldung, bleibt liegen
- [ ] Ordner, in dem das Image liegt: mit der Maus verschieben, *Umbenennen …*, *Löschen (nur leer)* → Meldung
- [ ] Reiter „Dateien“: Image-Ordner bzw. übergeordneten Ordner löschen oder umbenennen → Meldung
- [ ] Anderes Image im selben Bereich lässt sich weiterhin verschieben
- [ ] Restore läuft durch („fertig“), danach lässt sich das Image wieder löschen/verschieben
- [ ] *Auf Gerät installieren …* mit einer ISO: während der Übertragung ISO löschen/verschieben → Meldung
- [ ] Optional: alte Demo-Images auf dem NAS, eines davon wird gerade zurückgespielt → *Alte Demo-Images vom NAS
      löschen …* nennt es nicht, Statuszeile „1 Demo-Image übersprungen …“

### B-027 Image nur vollständig fertig, Ordnername, Esc im Countdown
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer
Agent-Stick – nur das Tool).
- [ ] Demo-Gerät einschalten, *Disk-Image erstellen* → „fertig“, Ordner `images/DEMO-PC/<JJJJ-MM-TT_HHMM>_<disk>`
      ohne `.partial`, *Image zurückspielen* aufs Demo-Gerät klappt (Prüfung ok)
- [ ] Gleich danach (selbe Minute) ein zweites Disk-Image → Ordner `…-2`; beide Images im Archiv sichtbar
- [ ] Optional: von Hand einen leeren Ordner `<gleicher Name>-2.partial` anlegen, dann Image in derselben Minute →
      Ordner `…-3`, der `.partial`-Ordner bleibt unberührt (danach von Hand löschen)
- [x] Automatisierung am Gerät/VM mit Agent: im Countdown am Gerät **Esc** → Verlauf „am Gerät mit Esc abgebrochen“,
      nichts gelöscht – ✔ 09.12. 20:48 (Okuli, VM-Win11-clean: Esc per `virsh send-key` 8 s nach dem Einschalten → „Automatisierung am Gerät mit Esc abgebrochen“, Auto bleibt an)
- [x] Optional: im Countdown das Netzwerkkabel ziehen bzw. VM-Netz trennen → Verlauf „Automatisierung abgebrochen:
      Verbindung zum Gerät während des Countdowns abgebrochen – nicht gestartet“, nichts gelöscht – ✔ 09.12. 20:50 (Okuli, VM-Win11-clean: `domif-setlink down` 6 s nach Verbinden → nach ~40 s „Automatisierung abgebrochen: Gerät meldet das Ende des Countdowns nicht – nicht gestartet“; anderer Text, weil bei getrenntem Netz kein TCP-Fehler kommt, nur Zeitüberschreitung – gewollt laut `agentclient.countdown`; nichts gestartet)

### B-028 Fehler werden nicht mehr als ok/Erfolg gemeldet
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer
Agent-Stick – die Windows-Skripte erzeugt das Tool beim Senden).
- [ ] Automatisierung mit einem **nicht generalisierten** Master (Windows ohne Sysprep, z. B. Disk-Image eines
      eingerichteten Geräts als Master markiert) an einer VM (Snapshot vorher) → Lauf endet mit Fehler in Schritt 3/5:
      Verlauf „Automatisierung fehlgeschlagen – Schritt 3/5 Anpassen: Nicht angepasst – …: Windows ist nicht mit
      Sysprep vorbereitet …“, Banner am Gerät, **kein** Neustart, Häkchen *Auto* bleibt an, Liste rot
- [ ] Dasselbe Image von Hand mit *Image zurückspielen* → *Danach anpassen* → Log/Ergebnis „… zurückgespielt,
      Warnung beim Anpassen: …“ statt „und angepasst“
- [ ] Gegenprobe: Automatisierung mit dem richtigen Master (Sysprep) → „Automatisierung erfolgreich“ wie bisher
- [ ] Automatisierung läuft, Agent-Verbindung trennen (VM-Netz aus) und danach im Tool *Abbrechen* → Verlauf nennt
      die Ursache (z. B. Verbindungsfehler), nicht „im Tool abgebrochen“; echtes *Abbrechen* während des
      Zurückspielens → weiter „im Tool abgebrochen“
- [ ] Software installieren mit **fehlendem Installer** (z. B. an einer VM vor dem ersten Start den Ordner
      `C:\ProgramData\Okula\Software\<Programm>` löschen) → Protokoll `C:\Windows\Temp\okula-software.log`:
      „FEHLER  <Programm>: Dateien fehlen (…) – nicht installiert“, Endzeile „… 1 mit Fehler“
- [ ] Windows anpassen „Clean“ mit *Wiederinstallation von Werbe-Apps sperren* an Windows Pro → Protokoll
      `okula-windows-anpassen.log`: Zeile „Hinweis Wiederinstallation von Werbe-Apps sperren (…)“ statt „ok“;
      Endzeile zählt sie als Hinweis
- [ ] Optional Direktinstallation mit Software: läuft wie bisher bis „Okula: fertig“ (Kopien ohne Fehler,
      `install.log` ohne „FEHLER“)

### I-012 BitLocker entsperren (nur lesend, Datei-Backup)
Nach `git pull && sudo ./install.sh` das Tool neu starten. **Neuer Agent-Stick nötig** (dislocker, fuse3) und
Netzwerkstart neu vorbereiten (*Tools → Netzwerkstart (PXE) …*). VM mit BitLocker auf der Windows-Partition
(Snapshot vorher, Wiederherstellungsschlüssel notieren: `manage-bde -protectors -get C:`) oder ein Gerät mit BitLocker.
- [ ] Stick-Erstellung meldet keinen Fehler beim Mitliefern von dislocker; am Agent `dislocker` vorhanden
- [ ] *Backup erstellen …* → Rahmen *BitLocker* mit der Partition, Schlüssel einfügen (mit/ohne Bindestriche) →
      *Entsperren* → Benutzer erscheinen, Partition „BitLocker (entsperrt, nur lesend)“; Benutzerdaten sichern → Backup
      auf dem NAS, Dateien lesbar
- [ ] *Eigene Ordner* aufklappen und *Grösse berechnen* auf der entsperrten Partition funktionieren
- [ ] **Falscher Schlüssel** (gültiges Format, andere Ziffern – z. B. Schlüssel einer anderen VM) → „Wiederherstellungsschlüssel
      passt nicht zu <Partition>“, nichts gespeichert; Tippfehler in einem Block → Meldung „Block n … ungültig“
      (bestätigt die Blockprüfung durch 11 mit einem echten Schlüssel)
- [ ] Nach dem Backup: Windows startet normal, BitLocker unverändert (`manage-bde -status`), keine Wiederherstellungs-
      abfrage; am Agent nichts mehr eingehängt (`mount | grep okula-backup` leer, kein `dislocker`-Prozess)
- [ ] Häkchen *Für dieses Gerät speichern* → `sudo ls -la /etc/okula-recovery/bitlocker/`: Ordner `drwx------ root`,
      Datei `<Geräte-ID>.json` `-rw------- root`; Dialog erneut öffnen → Partition ohne Eingabe entsperrt
- [ ] Gerätefenster → *Übersicht*: „BitLocker-Schlüssel hinterlegt: ja“; *Entfernen* → „nein“, Datei weg;
      *Schlüssel hinterlegen …* → wieder „ja“; Verlauf nur „BitLocker-Schlüssel … hinterlegt/entfernt“ (ohne Ziffern)
- [ ] **Automatisierung** mit Backup „Benutzerdaten“ und gespeichertem Schlüssel → Backup in Schritt 1/5 (Log
      „BitLocker wird mit dem hinterlegten Schlüssel nur lesend geöffnet: …“), danach Zurückspielen
- [ ] Automatisierung ohne gespeicherten Schlüssel → Abbruch „… BitLocker-Schlüssel im Gerätefenster hinterlegen oder
      Backup „ganze Disk“ wählen.“, nichts gelöscht; mit falschem gespeichertem Schlüssel → Abbruch „… hinterlegte
      Wiederherstellungsschlüssel passt nicht …“, nichts gelöscht
- [ ] **Nichts verrät den Schlüssel:** Inventar-Export (CSV/PDF), *Einstellungen exportieren*, Geräte-JSON
      (`~/.local/share/okula-recovery/geraete/`), Auftrags-Log und Verlauf nach den Ziffern durchsuchen (`grep -r <6 Ziffern>`)
      → kein Treffer; ebenso das Agent-Log am Gerät
- [ ] Schreibend bleibt gesperrt: *Backup zurückspielen* bietet die BitLocker-Partition nicht als Ziel an; *Windows
      anpassen*/*Software installieren*/*Ordner senden* → „nichts gesendet“ bzw. „nicht beschreibbar“
- [ ] Gerät löschen → Schlüsseldatei unter `/etc/okula-recovery/bitlocker/` ist weg

### Ä-050 Software-Bibliothek: Info-Feld
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] *Extras → Software-Bibliothek …*: Spalte **Info** direkt nach *Programm*; Zeile markieren, in die Zelle *Info*
      klicken, „Lizenz im Tresor & Schlüssel“ eintragen, Enter → gespeichert, Tooltip der Zeile zeigt den Text
      (auch mit „&“ korrekt)
- [ ] *Bearbeiten …* → Reiter *Angaben* (wie bisher) und *Info*; im Reiter *Info* mehrere Zeilen eintragen,
      *Speichern* → Spalte zeigt die erste Zeile mit „…“, Tooltip den ganzen Text
- [ ] Doppelklick auf eine mehrzeilige Info → *Bearbeiten …* öffnet direkt auf dem Reiter *Info*
- [ ] Suchfeld findet ein Wort, das nur in der Info steht
- [ ] Über 2000 Zeichen im Reiter *Info* → Meldung „Info zu lang …“, nichts gespeichert
- [ ] Zweiter Tool-Rechner (bzw. Tool neu starten): Info ist da (liegt beim Eintrag auf dem NAS)
- [ ] Neue Version eines Programms mit Info laden → neue Version hat dieselbe Info; *Neu erkennen* lässt die Info
      stehen (und fragt nicht nach, wenn nur die Info geändert wurde)
- [ ] Rechtsklick auf ein Gerät → *Software installieren …*: Tooltip der Zeile enthält „Info: …“, keine neue Spalte
- [ ] Demo-Gerät: Beispiel *VLC media player* hat eine Info (nur bei neu angelegtem Demo-Speicher)

### I-042 Office (Microsoft 365 Apps) einzeln installieren
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Vorher unter Windows Office mit
dem ODT herunterladen (Hilfe F1 → *Software installieren* → Abschnitt „Office (Microsoft 365 Apps)“).
- [ ] *Extras → Software-Bibliothek …* → *Ordner laden …* mit dem ODT-Ordner (`setup.exe`, `download.xml`,
      `Office\Data\<Version>`) → Eintrag „Microsoft 365 Apps“, Typ „Office“, Version wie der Ordner unter
      `Office\Data`, Hersteller Microsoft, Status **bereit**; unter der Liste „Quelle: lokal, Version …, … GB“.
      **Wird er nicht als Office erkannt:** Versionsinfo des echten `setup.exe` melden (Eigenschaften → Details:
      Dateibeschreibung, Produktname, Copyright) – die Kennungen sind nicht belegt
- [ ] Neuere Office-Version laden → eigener Eintrag, alte bleibt; alte löschen → gespeicherte Auswahl
      (Automatisierung) nimmt die neue
- [ ] Rechtsklick auf ein Gerät → *Software installieren …* → Office anhaken: darunter Produkt, Häkchen je App
      (Word, Excel, PowerPoint, Outlook (klassisch), OneNote, OneDrive an; Access, Publisher aus), Hinweis
      „Aktivierung: Mieter meldet sich …“; zweiter Office-Eintrag nimmt das Häkchen des ersten weg
- [ ] Automatisierung bzw. Vorlage mit Office und geänderten Apps speichern, Tool neu starten → Produkt und Apps
      wieder wie gespeichert
- [ ] VM (Windows 11): nur **Word + Excel** wählen, senden, Neustart → `C:\Windows\Temp\okula-software.log` „ok …
      Rückgabewert 0“; im Startmenü nur Word und Excel (kein PowerPoint, OneNote, Outlook, **kein Teams, kein neues
      Outlook**), `okula-office.xml` war neben `setup.exe` (Log-Zeile), Ordner danach gelöscht
- [ ] Word starten → Anmeldung mit einem Microsoft-365-Konto möglich, kein Schlüssel abgefragt; Office →
      Konto: Updates aktiviert, Kanal „Aktueller Kanal“
- [ ] Danach erneut mit Word + Excel + PowerPoint senden → PowerPoint kommt dazu (neue App-Auswahl gilt)
- [ ] Quelle B: nur `setup.exe` mit *Ins Tool laden …* → unter der Liste „lädt beim Installieren aus dem Internet“;
      an VM **mit** Internet installieren → ok; **ohne** Internet (Netzwerk der VM getrennt) → im Protokoll
      „FEHLER … Office lädt aus dem Internet – Gerät war offline“ (bzw. „Verbindung prüfen“), nicht ok; dabei
      prüfen, wie schnell `setup.exe` ohne Internet aufgibt (Grenze 90 min)
- [ ] Windows-Direktinstallation (*OS installieren …*) mit Office (Quelle A): Setup-Partition gross genug (Log
      nennt Software in GB), Office nach dem ersten Start installiert; keine Datei über 4 GB in `Office\Data`

### Ä-051 Ordner senden: Software wie Content
Nach `git pull && sudo ./install.sh` das Tool neu starten. **Neuer Agent-Stick bzw. Netzwerkstart** nur für einzelne
Dateien aus `Verteilen/Software` nötig (Ordner gehen auch mit dem alten Agent).
- [x] Rechtsklick → *Ordner senden* → **Software …** → Dialog zeigt alle Unterordner (zuerst) und Dateien direkt in
      `Verteilen/Software` (z. B. „Browser“, „OBS & plugin“, `Reader_de_install.exe`), keine versteckten Dateien – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Zwei Ordner und `Reader_de_install.exe` anhaken, *Senden* → Windows: `Desktop\Software\<Ordner>` und
      `Desktop\Software\Reader_de_install.exe` (Datei, kein Ordner); Verlauf nennt „Software: …“ – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] Nur einen Ordner mit geändertem Inhalt erneut senden → dieser ersetzt, die anderen Einträge unter
      `Desktop\Software` (auch selbst abgelegte) bleiben – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Häkchen **Alle** → alle Einträge angehakt und gesperrt; Senden → alles da; Verlauf „Software: alle (Ordner ersetzt)“
- [ ] **Ä-053 „Alle“ ersetzt ganz:** vorher unter `Desktop\Software` eine eigene Datei ablegen und auf dem NAS einen
      Eintrag löschen; Häkchen *Alle – Ordner Software auf dem Gerät wird ganz ersetzt* → Senden → `Desktop\Software`
      enthält genau den Stand vom NAS (eigene Datei und gelöschter Eintrag weg); Log/Verlauf „Software: alle (Ordner
      ersetzt)“. Alle Einträge einzeln anhaken (ohne *Alle*) → Hinweis „gilt als ‚Alle‘“, Ergebnis gleich. Automatisierung
      mit alter Einstellung „Software“ → ebenfalls ganz ersetzt
- [ ] Gerätefenster → *Ordner senden …* → gleicher Dialog mit Software-Liste; *Test Files* sendet weiterhin den ganzen
      Ordner (auch Rechtsklick → *Test Files* ohne Dialog)
- [ ] Automatisierung: Gerät mit alter Einstellung „Software“ → Abschnitt 4 zeigt *Alle* angehakt; Einträge einzeln
      wählen, Tool neu starten → Auswahl wieder da; als Vorlage speichern und bei anderem Gerät anwenden → gleiche Auswahl
- [ ] Gewählten Eintrag auf dem NAS umbenennen → Reiter zeigt „… (fehlt auf dem NAS)“; Automatisierung läuft durch,
      Log „Fehlt auf dem NAS (übersprungen): Software/…“, restliche Einträge auf dem Desktop
- [ ] Demo-Gerät: Software-Liste zeigt „Browser“, „Treiber“, „Demo-Installer.txt“

### Ä-052 / B-029 USB-Vorgänge: Abbrechen, Datenträger getrennt, Seriennummer
Nach `git pull && sudo ./install.sh` das Tool neu starten (Root-Helfer geändert). Kein neuer Agent-Stick nötig.
- [ ] *Extras → USB klonen …*: Liste zeigt je Datenträger „SN …“; zwei gleiche Sticks sind unterscheidbar
- [ ] Klonen starten, *Abbrechen* → innert Sekunden „Abgebrochen“, Fenster wieder bedienbar
- [ ] Klonen starten, **Quelle oder Ziel abziehen** → „Datenträger getrennt – abgebrochen (Modell, SN …)“, Dialog hängt
      nicht, Tool bedienbar; danach *Abbrechen* drücken ist nicht nötig
- [ ] Hängt ein Stick (Abbrechen ohne Reaktion) → nach spätestens ca. 20 s „Abgebrochen – das Hilfsprogramm hat nicht
      reagiert …“
- [ ] **Zwei gleiche Sticks umstecken:** Dialog öffnen, beide Sticks abziehen und vertauscht wieder einstecken (Namen
      wechseln), ohne ⟳ *Klonen* → Meldung „… ist nicht mehr derselbe Datenträger … nichts geschrieben“; Inhalt beider
      Sticks unverändert
- [ ] *USB formatieren*, *Agent-USB-Stick erstellen*, *Boot-Stick aus ISO*: je *Abbrechen* während des Schreibens →
      „Abgebrochen“; Stick während des Schreibens abziehen → „Datenträger getrennt …“
- [ ] Boot-Stick Windows mit Windows-Anpassung → `autounattend.xml` auf dem Stick wie vorher (Konto, Region)
- [ ] **Im Hintergrund (Ä-052):** Klonen starten, im Hauptfenster weiterarbeiten (Gerät öffnen, Menüs) – geht; Fenster
      minimieren und verschieben geht
- [ ] Unten im Hauptfenster Liste *USB-Vorgänge*: Titel „USB klonen … → …“, Fortschritt in %; am Ende „Fertig: …“
- [ ] Klon-Fenster mit *Schliessen* bzw. Kreuz schliessen → Vorgang läuft weiter; *Anzeigen* in der Liste holt es zurück
- [ ] *Abbrechen* in der Liste → Rückfrage, dann „Abgebrochen“ in Liste und Fenster
- [ ] Während des Klonens *USB formatieren* bzw. *Agent-USB-Stick erstellen* öffnen → Quelle und Ziel ausgegraut
      „– wird gerade verwendet“, Start nicht möglich; ein dritter Stick lässt sich parallel formatieren
- [ ] Agent-Stick erstellen, Fenster schliessen, warten → Fenster „Agent-Stick fertig“ erscheint über dem Hauptfenster
- [ ] Während eines USB-Vorgangs *Menü → Beenden* → Rückfrage mit „USB: …“; *Trotzdem beenden* → Tool zu, Stick danach
      unvollständig (neu beschreiben)
### B-030 Umbenennen auf dem NAS nach dem Laden
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] *Extras → Software-Bibliothek …* → *Ordner laden …* mit dem Office-Ordner (3,9 GB) erneut → Eintrag
      `office-16.0.20625.20142` entsteht, keine „Keine Berechtigung“-Meldung; dauert es, steht unter dem Balken kurz
      „Ordner wird fertiggestellt …“
- [ ] B-031: Ein grosser Ordner (Office) darf beim Laden bis ~90 s „Ordner wird fertiggestellt (bis 90 s) …“ zeigen
      (CIFS `dir_cache_timeout` 30 s); danach entsteht der Eintrag ohne Fehlermeldung
- [ ] Scheitert es trotzdem: Meldung „Kopie fertig, aber das NAS lässt den Ordner nicht umbenennen – nochmals laden;
      der Netzwerkzugriff des Servers hält den Ordner noch kurz offen“ (kein `[Errno 13]`), kein `.….partial` in
      `Software-Bibliothek` zurückgeblieben; dann melden
- [x] Nebenbei: Disk-Image erstellen, Datei-Backup, *Ordner kopieren* aufs NAS, ISO hochladen laufen wie bisher durch – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)

### I-043 Ordner einfärben
- [ ] Geräteliste: Rechtsklick auf einen Ordner → *Farbe …* → z. B. Blau: Punkt ● vor dem Namen; *Keine Farbe* entfernt ihn
- [ ] Archiv und „Betriebssysteme“: dasselbe bei Ordnern
- [ ] Eingefärbten Ordner umbenennen und verschieben: Farbe bleibt; Tool neu starten: Farbe bleibt
- [ ] Helles und dunkles Design: Punkte gut lesbar
- [ ] Leeren eingefärbten Ordner löschen (*nur leer*): geht ohne Meldung „nicht leer“

### B-032 Absturz- und Hänger-Protokoll, Fenster beim Netzwerkstart-Vorbereiten
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] Nach dem Start gibt es `~/.local/state/okula-recovery/absturz.log` (Home des Benutzers, der das Tool startet;
      gehört diesem Benutzer, auch unter sudo) mit „Tool gestartet (PID …)“ und der Version – ✔ 08.12. (Okuli)
- [x] Hänger erzeugt einen Eintrag: z. B. `kill -STOP <PID>` für 15 s, dann `kill -CONT <PID>` → zuerst
      „Hauptschleife hängt seit … s“ mit Stacks, danach „Hauptschleife wieder frei nach … s“ – ✔ 08.12. (Okuli: 15 s angehalten, Eintrag mit Stacks, „wieder frei nach 17 s“)
- [x] Mit zwei VNC-Sitzungen: eine VM in der Geräteliste wählen (und ein Gerätefenster einer VM offen lassen), dann
      *Tools → Netzwerkstart (PXE) …* → *Vorbereiten*. Während der ganzen Vorbereitung (einige Minuten) bleibt das Fenster
      in beiden Sitzungen bedienbar (Menüs, Geräteliste, Gerätefenster); Balken und Log im PXE-Fenster laufen weiter;
      am Ende „Netzwerkstart vorbereitet“ und Status oben aktuell – ✔ 08.12. (Dominik)
- [x] Danach `absturz.log` ansehen: kein Eintrag „Hauptschleife hängt“. Steht doch einer drin → Datei an Okuli
      (der Stack des Hauptthreads zeigt die Stelle) – ✔ 08.12. (Okuli: kein Hänger-Eintrag)
- [x] *Einschalten* / *Ausschalten* im PXE-Fenster: Status oben und Schalter im Gerätefenster (Reiter *Netzwerk*)
      folgen innert weniger Sekunden; Netzwerkstart ausserhalb des Tools ändern (`sudo systemctl stop okula-pxe`) →
      Anzeige folgt innert ~5 s – ✔ 08.12. (Dominik)
- [x] Haken bei einem Gerät im PXE-Fenster setzen bzw. entfernen → Statuszeile „Netzwerkstart: … MAC-Adressen
      freigeschaltet“ wie bisher – ✔ 08.12. (Dominik: „B-032 ok“)
### Ä-048 Teil 1 Robustheit Agent und Windows-Skripte, B-023, B-024
Voraussetzung: neuer Agent-Stick bzw. Netzwerkstart neu vorbereiten (Agent geändert).
- [ ] Direktinstallation (VM, UEFI, grosse `install.wim` → wird aufgeteilt): während „install.wim wird aufgeteilt“ das
      Tool beenden bzw. den Auftrag abbrechen → am Gerät läuft kein `wimlib-imagex` mehr (`ps`), im Journal ggf.
      „Aushängen von … fehlgeschlagen“ nur, wenn wirklich etwas hängt; neuer Auftrag auf derselben Disk geht
- [x] Direktinstallation normal durch: Partitionen wie bisher (EFI 260 MiB ab 1 MiB, MSR, Windows, Setup am Ende) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Gerät mit Agent: *Herunterfahren* mit Verzögerung bzw. Direktinstallation mit Neustart, in der Wartezeit
      einen Auftrag auf einer anderen Disk starten → Gerät startet **nicht** neu, Bildschirm und Spalte Status
      melden „… nicht ausgeführt – auf einer Disk läuft ein Auftrag“
- [ ] Steuerdienst: von einem anderen Rechner `nc <Agent-IP> 47812` öffnen und nichts senden → nach rund 15 s
      geschlossen; Agent bleibt im Tool steuerbar
- [x] *Ordner senden* auf ein Gerät mit vorhandenem Desktop-Ordner: ersetzt wie bisher – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Software-Bibliothek: Rückgabewert „3221225477“ eintragen → wird als „-1073741819“ gespeichert/angezeigt
- [ ] Software installieren mit einem Installer, der hängt (z. B. Zeitlimit eines Eintrags kurz setzen): im Protokoll
      FEHLER „nach … min abgebrochen“, keine Kindprozesse mehr im Task-Manager, nächstes Programm startet normal
- [ ] Windows Pro, Vorlage Clean mit Bereitstellungspaket (Direktinstallation): Protokoll
      `C:\Windows\Temp\okula-windows-anpassen.log` – erste Zeile „Vor dem ersten Start gesetzt – Setup-Umgebung,
      Windows-Build …: Widgets aus, …, Startmenü-Richtlinie mit festen Kacheln“ (mit Umlauten, ohne Verweis),
      „Startmenü: Werbe-Kacheln entfernen“ und „Wiederinstallation von Werbe-Apps sperren“ als „ok“ ohne langen
      Pro-Hinweis (B-023)
- [ ] OneDrive entfernen (Pro): Zeile mit „OneDriveSetup /uninstall: <Code>“; bei Code ≠ 0 und OneDrive weg „ok …
      Rückgabewert ohne Folgen“, bei OneDrive noch installiert „Hinweis: OneDrive ist noch installiert“ (B-024)

### Ä-048 Teil 2 Robustheit Tool und Oberfläche
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] Start: NAS wird wie bisher eingehängt, rechts „● NAS verbunden“, Images und Reiter *Dateien* laden – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] NAS-Kabel ziehen (bzw. NAS-Port am Switch trennen): Fenster bleibt bedienbar (Menüs, Geräteliste, Images
      anklicken, Rechtsklick auf ein Image); spätestens nach gut 1–1,5 min „● NAS nicht verbunden – NAS antwortet
      nicht …“, Listen leer bzw. NAS-Knöpfe gesperrt; `absturz.log` ohne „Hauptschleife hängt“
- [ ] Kabel wieder einstecken: Anzeige wird von selbst wieder grün, Images erscheinen wieder
- [ ] Image löschen, sofort danach F5 mehrmals: das gelöschte Image taucht nicht wieder auf
- [ ] Reiter *Dateien*: schnell nacheinander in zwei Ordner doppelklicken – angezeigt wird der zuletzt gewählte
- [x] Rechtsklick auf ein Image → *Als Master-Image markieren* / *Master-Markierung entfernen*: ★ erscheint bzw.
      verschwindet; bei einem Image aus einer VM mit Gastagent kommt die Warnung (I-041) wie bisher – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [x] *Image prüfen …* bei einem Okula-Image: Eintrag „Image geprüft …“ im Verlauf des Geräts wie bisher – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] *Einschalten und Agent starten* (Wake-on-LAN) bei einem Gerät mit „Netzwerkstart zuerst“: startet in den Agent
      wie bisher
- [ ] Demo-Gerät einschalten, dann *Einstellungen importieren …*: nach dem Neustart des Tools läuft kein alter
      Demo-Prozess mehr (`pgrep -af demo_agent` zeigt höchstens einen)
- [ ] ISO aus dem Dateimanager auf „Betriebssysteme“ ziehen bzw. Dateien in den Reiter *Dateien* ziehen: wie bisher
- [ ] VM ohne Agent → *Herunterfahren*: Rückfrage „… herunterfahren?“, VM fährt herunter
- [ ] Kaputte Schlüsseldatei (nur mit Kopie!): `cp ~/.config/okula-recovery/agent.key /tmp/agent.key.bak`,
      `echo kaputt > ~/.config/okula-recovery/agent.key`, Tool starten → Meldung „Schlüssel für die Agent-Sticks nicht
      lesbar“, Tool endet; danach `cp /tmp/agent.key.bak ~/.config/okula-recovery/agent.key` → Tool startet normal
- [ ] Restore von Hand starten, Netzwerkkabel am Gerät ziehen, danach *Abbrechen*: Verlauf zeigt „fehlgeschlagen: …“
      mit Ursache, nicht „abgebrochen“
- [x] Bekanntes Gerät mit Agent-Stick: verbindet sich wie bisher. Neues Gerät: erscheint, sobald das Inventar
      gelesen ist (unter „Neu / nicht einsortiert“) – ✔ belegt (Sichtung 09.12., siehe TESTS-archiv.md)
- [ ] Agent-Stick eines anderen Tools (anderer Schlüssel): kein neues Gerät, Statuszeile „Agent an … nicht erfasst –
      Inventar nicht lesbar …“
- [ ] Automatisierung an einem Gerät, Agent-Stick mit anderem USB-Netzwerkadapter (MAC dem Gerät unbekannt): startet
      nicht, Verlauf „Automatisierung nicht gestartet – Netzwerkkarte … nicht bekannt … Nichts gelöscht“; Gerät neu
      anschliessen → läuft

### B-033 Baugleiche Geräte mit gleicher Werks-UUID
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Zwei baugleiche Geräte A und B
mit gleicher System-UUID ab Werk (im Gerätefenster *Inventar → System-UUID* vergleichen), je mit eigener Disk.
A ist erfasst, Automatisierung von A an (Testimage, Zieldisk von A).
- [ ] A aus, B mit Agent-Stick starten: **kein** Countdown; Statuszeile „Neues Gerät erfasst: … (2) … (gleiche Kennung
      ab Werk wie „A“, eigener Eintrag)“; Verlauf von B „Erfasst – gleiche Kennung ab Werk wie „A“, eigener Eintrag“,
      Verlauf von A „„… (2)“ hat die gleiche Kennung ab Werk – eigener Eintrag …“; im Gerätefenster von A (Reiter
      *Netzwerk*) keine MAC von B
- [ ] B aus, A starten: wird als A erkannt, Automatisierung von A startet (Countdown) – mit Esc abbrechen
- [ ] A aus, B wieder starten: wird als B erkannt, **keine** Automatisierung von A, kein Countdown
- [ ] A mit anderem USB-Netzwerkadapter (gleiche Disk): bleibt A, die neue Karte steht danach im Reiter *Netzwerk*
- [ ] Tool neu starten, dann B und A nacheinander anschliessen: jedes Gerät bleibt bei sich, kein „Zusammenführen“
      vorgeschlagen
### Ä-048 Teil 3 Software-Bibliothek während Übertragung, NAS-Zugriffe im Hintergrund
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Am einfachsten mit dem Demo-Gerät.
- [ ] *Software installieren …* an einem Gerät (oder Zurückspielen mit Software) starten; während der Übertragung in
      *Extras → Software-Bibliothek …* das gewählte Programm *Löschen*, *Neu erkennen* und Programmname/Parameter
      ändern: jedes Mal Meldung „„…“ wird gerade von „…“ auf „<Gerät>“ verwendet – erst nach Ende löschen oder
      ändern.“, nichts geändert; *Info* ändern geht
- [ ] Gleiches im Reiter *Dateien* (Ordner *Software-Bibliothek/<Eintrag>* löschen/umbenennen): Meldung mit Gerät
- [ ] Anderes, nicht gewähltes Programm lässt sich währenddessen löschen; nach Ende des Auftrags auch das gewählte
- [ ] Automatisierung mit Software: Programm ist ab Start des Auftrags gesperrt (auch während des Zurückspielens)
- [ ] Automatisierung einschalten, Gerät verbinden: kurz „Automatisierung: Image auf dem NAS wird geprüft …“, danach
      Countdown wie bisher
- [ ] Automatisierung mit fehlendem bzw. nicht mehr markiertem Master-Image: startet nicht, Liste „Einstellungen
      unvollständig“, Reiter *Automatisierung* „Noch nötig: Image …“
- [ ] NAS-Kabel ziehen, Gerät mit Automatisierung verbinden: Fenster bleibt bedienbar, Status „Image auf dem NAS wird
      geprüft …“ (bzw. danach „NAS nicht verbunden“); Kabel wieder einstecken → Automatisierung startet beim nächsten
      Verbinden
- [ ] *Ordner senden …*: Dialog öffnet sofort, kurz „wird gelesen …“, dann Einträge unter Software und Content wie
      bisher; *Senden* erst danach möglich
- [ ] *Ordner senden …* bei schreibgeschütztem NAS: Meldung „Ordner „Verteilen“ auf dem NAS nicht nutzbar …“, Dialog
      schliesst; *Ordner senden → Test Files* ebenso

### Ä-047 Sperrbildschirm aus in der Vorlage Clean
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] VM (Windows 11 Pro): *OS installieren* (Direktinstallation) mit *Windows anpassen*, Vorlage „Clean“: unter
      *Einstellungen …* ist *Sperrbildschirm aus* angehakt, Anzeige „Vorlage: Clean“; nach der Installation beim
      Start bzw. Sperren (Win+L) **kein** Sperrbildschirm mit Windows Spotlight (Bild, Werbung, Tipps); Protokoll
      `C:\Windows\Temp\okula-windows-anpassen.log` ohne Fehler
- [ ] Automatisierung bzw. Vorlage der Automatisierung, die **vor** dem Update mit „Clean“ gespeichert war: zeigt
      „Vorlage Clean: …“ (nicht „Clean (geändert)“), unter *Einstellungen …* ist *Sperrbildschirm aus* angehakt
- [ ] Vor dem Update geänderte Clean-Auswahl (z. B. zusätzlich *Dateiendungen anzeigen*): bleibt „Clean (geändert)“,
      ohne Sperrbildschirm
- [ ] Clean wählen, *Sperrbildschirm aus* abwählen, speichern, Tool neu starten: bleibt „Clean (geändert)“ ohne
      Sperrbildschirm
- [ ] Windows Home (falls zur Hand): Sperrbildschirm evtl. weiter sichtbar – Protokoll mit der bestehenden
      „Hinweis:“-Zeile (B-022/B-023), kein Fehler

### Ä-054 Paket 1 toter Code
Nach `git pull && sudo ./install.sh` das Tool neu starten (neuer Agent-Stick nicht nötig). Verhalten soll gleich sein;
kurzer Rundgang genügt.

### Ä-054 Paket 6b Hintergrundarbeit in Dialogen (Klicktest)
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick). Jeder Dialog darf nicht einfrieren;
mit ausgeschaltetem Agent erscheint eine Fehlermeldung statt eines Hängers.
- [x] Datei-Backup erstellen: Profile laden, Ordner aufklappen, „Grösse schätzen“ – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Datei-Backup zurückspielen: Zielgeräte und Profile erscheinen – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Betriebssysteme → ISO-Details → „Prüfsummen berechnen“: Balken läuft, Werte erscheinen, Knopf wieder aktiv – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Windows-Installation: Disk-Liste des Agents füllt sich (Agent aus: „Agent nicht erreichbar: …“) – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Disk-Image erstellen: Disks und Partitionen erscheinen – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Auf das NAS kopieren: Fortschritt, Ende, „Abbrechen“ – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [x] Netzwerkstart und Boot-Stick: ISO herunterladen → „ISO bereit: …“ (ohne Netz: „Download fehlgeschlagen: …“) – ✔ 09.12. (Dominik: Fenster öffnen normal)

### B-035 Gerätefenster ohne NAS-Hänger
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] Während ein Image aufs NAS geschrieben wird: Doppelklick auf ein Gerät öffnet das Gerätefenster sofort – ✔ 09.12. (Dominik: Fenster öffnen normal)
- [ ] Reiter Automatisierung: Demo-Gerät sieht nur Demo-Images, ein echtes Gerät keine
- [x] B-037: Reiter Automatisierung zeigt bei Software/Projekte kurz „wird vom NAS gelesen …“, danach die Listen mit
      unveränderten Häkchen; fehlende Einträge mit „(fehlt auf dem NAS)“ – ✔ 09.12. (Dominik: Fenster öffnen normal)

### B-036 Fortschritt beim Image
Nach `git pull && sudo ./install.sh` das Tool neu starten und **Agent-Stick bzw. Netzwerkstart neu vorbereiten**.
- [ ] Image eines Geräts erstellen (am besten mit grosser Partition, z. B. BitLocker): Prozent steigt laufend, nicht 0 % bis zum Ende
- [ ] Image zurückspielen: Prozent steigt laufend

### Ä-057 Lokales Konto deutlicher
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] OS installieren (Windows): Häkchen heisst „Lokales Konto anlegen (kein Microsoft-/Firmenkonto)“, darunter grauer
      Hinweis zum Firmenkonto (Entra ID); unten steht „Konto: lokal „Okula““, nach Häkchen aus „Konto: bei der
      Einrichtung wählen“; Einrichtung fragt dann am Gerät nach dem Konto
- [ ] Boot-Stick (Windows-Anpassung): gleiche Beschriftung und Hinweis; Protokoll nennt die Konto-Zeile
- [ ] Image zurückspielen mit „Danach anpassen“: Beschriftung, Hinweis „leer lassen“, daneben „Konto: …“ passend zum Feld
- [ ] Reiter Automatisierung: Beschriftung und Hinweis; Rückfrage beim Einschalten nennt „Konto: …“

### Ä-055 / Ä-058 Datei-Backup: OneDrive und gespeicherte Kennwörter
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] Backup erstellen an einem Gerät mit OneDrive-Umleitung (z. B. HP ProBook, „Daniel Jost“): kurz nach dem
      Einlesen rote Zeile „⚠ Daniel Jost: Desktop, Dokumente, Bilder liegen vermutlich in OneDrive …“ mit Knopf
      „OneDrive mitsichern“; Knopf hakt „OneDrive (lokale Kopie)“ an, die Zeile verschwindet
- [ ] Gerät ohne OneDrive-Umleitung: keine rote Zeile; fester grauer Hinweis „Gesichert werden nur lokal vorhandene …“
- [ ] Hinweis „Gespeicherte Kennwörter … vorher notieren.“ im Backup-Dialog, darunter je Benutzer gefundene
      Anmeldedaten bzw. .rdp-Dateien (Desktop, Dokumente)
- [ ] Gleicher Hinweis unter „Wird vollständig gelöscht“ (OS installieren) und „Wird vollständig überschrieben“
      (Image zurückspielen)
- [ ] Backup zurückspielen: Auftragsprotokoll endet mit „Hinweis: Gespeicherte Kennwörter … am Gerät neu eingeben.“
- [ ] Einlesen dauert mit der Prüfung nicht spürbar länger; Dialog bleibt bedienbar

### Ä-059 Automatisierung sichert OneDrive mit
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [ ] Reiter Automatisierung: Radio „Benutzerdaten aller Benutzer …“ nennt „inkl. OneDrive (lokale Kopie)“, Tooltip
      „Gesichert werden nur lokal vorhandene Dateien …“; Rückfrage beim Einschalten „Backup vorher: Benutzerdaten
      (inkl. OneDrive (lokale Kopie))“
- [ ] Automatisierung mit Backup „Benutzerdaten“ an einem Gerät mit OneDrive-Umleitung (z. B. HP ProBook, „Daniel
      Jost“): Backup auf dem NAS enthält den Ordner „OneDrive …“ mit Desktop, Dokumente, Bilder

### I-047 Disks schützen (nie als Ziel)
- [x] XI-M2 Master 1: RAID „Content“ und System-SSD gesperrt, Sperre wirkt – ✔ 15.12. (Dominik: „Raid und SSD sperren
      funktioniert“); XI-M2 damit abgeschlossen

### I-049 Gerätefenster: Übersicht als PDF
Nach `git pull && sudo ./install.sh` das Tool neu starten (kein neuer Agent-Stick).
- [x] Gerätefenster → Reiter Übersicht → „Als PDF …“ (unten rechts): Vorschlag `Übersicht_<Gerätename>_<Datum>.pdf`,
      Speichern, Statuszeile „Übersicht gespeichert: <Pfad>“; gleicher Name nochmals → Rückfrage Überschreiben – ✔ 15.12. (Dominik: „funktioniert“)
- [ ] PDF (A4 hoch): Kopf „Geräteübersicht – <Gerätename>“, Export-Zeit, Ordner; alle Zeilen wie im Reiter, lange
      Werte (System-UUID, Netzwerk) umbrochen; Disks mit Seriennummer und „geschützt“; Fusszeile „Seite n/m“
- [ ] Windows-Schlüssel im PDF nur maskiert (XXXXX-…), auch wenn im Fenster „Anzeigen“ gedrückt ist
- [ ] VM-Zwilling: Zeilen „Virtuelle Maschine“ und „Zwilling von“ im PDF
- [x] Ä-060: Gerät mit Notizen und Hardwaretests → PDF nach den Disks „Hardwaretests“ (alle Tests mit Datum, Testart,
      Ergebnis-Wort und Zähler; neuester im Detail, Hinweise/Fehler farbig, Details klein darunter), dann „Notizen“
      mit Zeilenumbrüchen; Kopf „· mit Hardwaretests · mit Notizen“; Gerät ohne beides → keine solchen Abschnitte;
      Prüfprotokoll-PDF im Reiter Hardwaretest sieht unverändert aus – ✔ 15.12. (Dominik: „funktioniert“)
