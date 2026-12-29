"""Texte der Hilfe (F1) als reine Daten – ohne GTK, damit Tests und Suche sie direkt laden können."""

from __future__ import annotations

# (Kapitel, Text in Pango-Markup). Handbuch-Stil: keine Anrede (weder „du“ noch „Sie“), Schritte im Infinitiv,
# kurze Sätze, Fachwörter in „Wichtige Begriffe“ erklärt. Begriffe wie in der Oberfläche: Disk, Zieldisk,
# Datenträger (USB), Windows-Schlüssel, Agent-Stick. Schritte nummeriert, Hinweise mit •, Folgezeilen 4 Leerzeichen.
# Farbwörter als Farbfeld mit fester Schriftfarbe (lesbar im hellen und im dunklen Design).
CHAPTERS: list[tuple[str, str]] = [
    ("Überblick", """<big><b>Was macht das Tool?</b></big>

Das Okula Recovery Tool sichert Computer und stellt sie wieder her.
Alles läuft über das Netzwerk. Die Sicherungen liegen auf dem <b>NAS</b>.

<b>Funktionen:</b>
•  Eine ganze Disk sichern (<b>Disk-Image</b>) und später zurückspielen – auch auf eine kleinere Disk.
•  Nur Dateien sichern (<b>Datei-Backup</b>), zum Beispiel Dokumente und Bilder.
•  Ein <b>Master-Image</b> auf viele Geräte verteilen – jedes Gerät bekommt seinen eigenen Namen.
•  Geräte <b>automatisch</b> neu aufsetzen, sobald sie starten (<b>Automatisierung</b>).
•  Windows oder Linux direkt auf ein Gerät installieren.
•  Ordner wie <i>Software</i> oder Projekte auf den Desktop eines Geräts senden.
•  Programme still installieren lassen – aus der <b>Software-Bibliothek</b> des Tools.
•  Geräte ohne Stick starten (<b>Netzwerkstart</b>) und aus der Ferne einschalten (<b>Wake-on-LAN</b>).
•  <b>Inventar</b> jedes Geräts: Hardware, Disks mit Zustand, Windows-11-Tauglichkeit, Garantie.
    Export als Liste (CSV) oder PDF.
•  USB-Sticks erstellen (Agent-, Boot- und Restore-Stick), USB-Datenträger klonen und formatieren.
•  <b>Virtuelle Maschinen</b> auf dem Server: Master-Image bauen und Images testen ohne echtes Gerät.
•  Ein <b>Demo-Gerät</b> zum Vorführen.
•  Eine <b>Projektübersicht</b> im Browser: offene Tests, Bugs, Änderungen und Ideen mit Rückmeldungen.

<b>Aufbau des Fensters:</b>
•  <b>Oben</b> ist die Menüleiste: <i>Datei</i>, <i>Gerät</i>, <i>Medien</i>, <i>Extras</i> und <i>Hilfe</i>.
•  Darunter vier <b>Hauptreiter</b> über die ganze Breite: <i>Geräte</i>, <i>Images &amp; OS</i>,
    <i>Backups</i> und <i>NAS-Dateien</i>. Wechsel auch mit <b>Ctrl+1</b> … <b>Ctrl+4</b>; beim Start öffnet sich
    der zuletzt gewählte Reiter. Neben dem Namen steht klein ein Zähler, z. B. „Geräte 18 · 2 verbunden“.
•  Im Reiter <i>Geräte</i> stehen alle Geräte (Computer). Ein grüner Punkt bedeutet: verbunden.
    Das Häkchen <i>Auto</i> schaltet die Automatisierung für ein Gerät ein (mit Rückfrage) oder aus.
    Oben die Knöpfe <i>Gerät öffnen …</i> und <i>Aktionen ▾</i>, rechts das Feld <i>Gerät suchen …</i>
    (filtert nach Name, IP und Betriebssystem) und die Ordnerknöpfe.
•  <b>Unten</b> die Statusleiste: NAS-Zustand mit freiem Platz (daneben die Knöpfe NAS-Webseite und
    NAS-Verbindung), die letzte Meldung, die Auslastung des Servers (CPU, RAM, LAN; rot bei hoher Last) und
    ganz rechts der Schalter <i>Automatisierung pausieren</i>.

Wichtig: Auf den Geräten wird <b>nichts installiert</b>.
Die Geräte starten nur kurz vom <b>Agent-Stick</b> oder über das Netzwerk (Netzwerkstart).

<b>In dieser Anleitung suchen:</b> Wort oben links ins Suchfeld eingeben (oder <b>Ctrl+F</b>).
Die Liste zeigt dann nur Kapitel mit diesem Wort, die Treffer sind gelb markiert."""),

    ("Wichtige Begriffe", """<big><b>Wichtige Begriffe einfach erklärt</b></big>

<b>Server</b>
Der Computer, auf dem dieses Tool läuft (der RecoveryPC).

<b>NAS</b>
Ein Netzwerk-Speicher. Dort liegen alle Sicherungen und ISO-Dateien.

<b>Einhängen</b>
Das NAS mit dem Server verbinden, damit das Tool darauf lesen und schreiben kann.

<b>Gerät</b>
Ein Computer, der gesichert, wiederhergestellt oder neu aufgesetzt wird.

<b>Agent und Agent-Stick</b>
Der Agent ist ein kleines Programm. Es startet vom Agent-Stick (USB) oder über das Netzwerk.
Dann kann das Tool mit dem Gerät reden. Der Agent läuft nur im Arbeitsspeicher und ändert nichts am Gerät.

<b>Disk und Zieldisk</b>
Disk ist die Festplatte oder SSD im Gerät. Die Zieldisk ist die Disk, auf die geschrieben wird.
Alles auf der Zieldisk wird dabei überschrieben.

<b>Datenträger</b>
USB-Stick oder externe Festplatte, die am Server steckt.

<b>Partition</b>
Ein Bereich auf einer Disk. Eine Disk kann mehrere Partitionen haben.

<b>Disk-Image</b>
Eine Kopie der ganzen Disk, mit Windows, Programmen und Dateien.
Damit lässt sich ein Gerät genau so wiederherstellen, wie es war.

<b>Datei-Backup</b>
Eine Kopie von ausgewählten Dateien und Ordnern, zum Beispiel „Dokumente“.

<b>Master-Image</b>
Ein vorbereitetes Windows für viele Geräte (mit Sysprep). Beim Zurückspielen bekommt jedes Gerät
seinen eigenen Namen und seinen Windows-Schlüssel. In der Liste hat es einen Stern ★.

<b>Sysprep</b>
Ein Werkzeug von Windows. Es macht ein eingerichtetes Windows „neutral“ (ohne Namen und Kennung),
damit es auf viele Geräte passt. Siehe Kapitel <i>Master-Image</i>.

<b>Automatisierung</b>
Das Tool setzt ein Gerät selbst neu auf, sobald es mit dem Agent startet – ohne Klick.

<b>Gerätename</b>
Der Name im Tool. Er wird auch der Computername bei einer Neuinstallation.

<b>Windows-Schlüssel</b>
Der Produktschlüssel (Lizenz) von Windows. Viele Geräte haben ihn im BIOS gespeichert.

<b>ISO</b>
Eine Datei mit einem Betriebssystem, zum Beispiel Windows 11 oder Ubuntu.

<b>BIOS / UEFI</b>
Die Grundeinstellungen des Geräts, noch vor Windows. UEFI ist die moderne Form.
Dort werden zum Beispiel die Startreihenfolge und Wake-on-LAN eingestellt.

<b>Boot-Menü</b>
Eine Auswahl beim Einschalten: von welchem Datenträger das Gerät startet (Disk, USB-Stick, Netzwerk).

<b>Netzwerkstart (PXE)</b>
Das Gerät startet den Agent über das Netzwerkkabel statt vom USB-Stick.

<b>Wake-on-LAN</b>
Ein ausgeschaltetes Gerät über das Netzwerk einschalten.

<b>Virtuelle Maschine (VM)</b>
Ein nachgebildeter Computer, der auf dem Server läuft – mit eigener Disk (eine Datei auf dem Server),
Netzwerkkarte und Bildschirm im eigenen Fenster. Im Tool ist sie ein Gerät wie jedes andere.
Siehe Kapitel <i>Virtuelle Maschinen</i>.

<b>TPM und Secure Boot</b>
Sicherheitsfunktionen im Gerät. Windows 11 verlangt TPM 2.0 und Secure Boot.

<b>SMART</b>
Der Selbsttest einer Disk. Er zeigt, ob die Disk gesund ist.

<b>Inventar</b>
Alle Angaben zu einem Gerät: Hersteller, Modell, Seriennummer, Prozessor, Arbeitsspeicher, Grafikkarte,
Speicher-Controller, Disks.

<b>CSV</b>
Eine einfache Tabellendatei, lässt sich mit Excel öffnen.

<b>Formatieren</b>
Einen Datenträger leer machen und für ein bestimmtes System vorbereiten. Dabei gehen alle Daten verloren.

<b>Klonen</b>
Einen Datenträger 1:1 auf einen anderen kopieren.

<b>Firewall und Port</b>
Eine Firewall lässt nur erlaubte Verbindungen durch. Ein Port ist die „Türnummer“ einer Verbindung."""),

    ("Erste Schritte", """<big><b>Erste Schritte (nur einmal nötig)</b></big>

<b>1. NAS verbinden</b>
1.  <i>Datei →NAS-Verbindung …</i> öffnen (oder Ctrl+N).
2.  Adresse des NAS, Benutzer und Passwort eingeben.
3.  Auf <i>Freigaben suchen</i> klicken und die Freigabe wählen.
4.  Auf <i>Einhängen</i> klicken.
Rechts steht dann „● NAS verbunden“ in Grün.
•  <i>NAS-Webseite öffnen</i> (oder das kleine Symbol neben dem Zahnrad) öffnet die Seite des NAS im Browser,
    zum Beispiel um dort Speicher oder Benutzer zu prüfen.

<b>2. Agent-Stick erstellen</b>
1.  Einen leeren USB-Stick einstecken (mindestens 4 GB).
2.  <i>Medien → Agent-USB-Stick erstellen …</i> öffnen.
3.  Den Stick wählen. Fehlt die Debian-Live-ISO, auf <i>Herunterladen</i> klicken.
4.  Auf <i>Stick vorbereiten</i> klicken. Achtung: Der Stick wird gelöscht.
5.  Warten, bis das Fenster <i>Agent-Stick fertig</i> erscheint („Der Stick kann jetzt abgezogen werden.“),
    dann auf <i>OK</i> klicken und den Stick abziehen. <b>Stick erst abziehen, wenn „Stick fertig“ erscheint.</b>
    Währenddessen lässt sich im Hauptfenster weiterarbeiten; der Fortschritt steht auch unten in der Liste
    <i>USB-Vorgänge</i> (Kapitel <i>Sticks erstellen</i>).
Zum Schluss prüft das Tool die Dateien auf dem Stick (Agent-Teil vorhanden und gültig, Live-System vollständig,
Kernel und initrd vorhanden). Wurde der Stick zu früh abgezogen oder fehlt etwas, erscheint rot
<i>Stick nicht fertig</i> mit dem Grund (z. B. „Stick wurde während des Schreibens abgezogen – Stick neu
erstellen.“). Diesen Stick nicht verwenden, sondern neu erstellen.
Nach einem Update des Tools muss der Agent-Stick manchmal neu erstellt werden.
Das steht dann in den Hinweisen zum Update.

<b>3. Firewall</b>
Nur nötig, wenn auf dem Server eine Firewall läuft. Prüfen mit <tt>sudo nft list ruleset</tt>:
leer bedeutet, dass nichts zu tun ist. Sonst diese Ports für eingehende Verbindungen freigeben:
•  <b>Immer:</b> UDP 47811 – sonst findet das Tool die Geräte nicht.
•  <b>Nur für den Netzwerkstart:</b> UDP 67, UDP 69, UDP 4011 und TCP 47813.

<b>4. Bandbreite begrenzen (bei Bedarf)</b>
Aufträge nutzen sonst das Netzwerk voll aus. Damit das Netz tagsüber nicht ausgelastet ist:
1.  <i>Datei →Einstellungen …</i> öffnen. Ganz oben steht der Rahmen <i>Bandbreite</i>.
2.  <i>Bandbreite begrenzen</i> anhaken und den Höchstwert in Mbit/s wählen (daneben umgerechnet in MB/s).
3.  Auf Wunsch <i>Nur in diesem Zeitfenster</i> anhaken, von/bis und die Tage wählen (Standard Mo–Fr
    07:00–18:00). Helle Tage sind begrenzt, dunkle unbegrenzt. Ausserhalb gilt keine Grenze,
    ohne Zeitfenster gilt sie immer.
4.  <i>Speichern</i>. Die Grenze wirkt sofort, auch auf laufende Aufträge.
•  Die Grenze gilt für alle Aufträge zusammen und wird gerecht verteilt: Disk-Image, Zurückspielen,
    Datei-Backup, Ordner senden, OS installieren, Image anpassen auf dem Gerät – auch für das Demo-Gerät.
•  Zugriffe des Servers auf das NAS (Reiter <i>NAS-Dateien</i>, <i>Image prüfen …</i>) bleiben unbegrenzt.
•  Im Log jedes Auftrags steht zu Beginn „Bandbreite begrenzt auf … Mbit/s“."""),

    ("Typischer Ablauf", """<big><b>Typischer Ablauf von A bis Z</b></big>

Ein neues Gerät erfassen, sichern und später automatisch neu aufsetzen.

<b>1. Gerät erfassen</b>
Gerät mit dem Agent-Stick starten (Kapitel <i>Gerät verbinden</i>).
Es erscheint im Reiter <i>Geräte</i> unter „Neu / nicht einsortiert“.
Rechtsklick → <i>Umbenennen …</i>: Der Name wird später der Computername.
Danach das Gerät in einen Ordner ziehen, zum Beispiel nach Standort oder Abteilung.

<b>2. Zustand sichern</b>
<i>Disk-Image erstellen …</i> – so lässt sich der alte Zustand jederzeit wiederherstellen.

<b>3. Master-Image bereitstellen</b>
Ein vorbereitetes Windows (Kapitel <i>Master-Image</i>) im Reiter <i>Images &amp; OS</i> mit ★ markieren.

<b>4. Automatisierung einrichten</b>
Gerät öffnen → Reiter <i>Automatisierung</i>: Master-Image und Zieldisk wählen,
vorher Backup ja oder nein, am Ende Neustart. Schalter einschalten.
Achtung: Ist das Gerät gerade verbunden, beginnt der Countdown sofort (30 Sekunden).

<b>5. Gerät neu aufsetzen</b>
Gerät mit dem Agent-Stick oder per Netzwerkstart starten. Der Rest läuft von selbst.
Den Stick nie abziehen, solange der Agent läuft – erst wenn das Gerät aus ist bzw. beim Neustart
der Bildschirm dunkel wird.

<b>6. Inventar festhalten</b>
<i>Datei →Inventar exportieren (CSV/PDF) …</i> – zum Beispiel als Liste für die Übergabe."""),

    ("Gerät verbinden", """<big><b>Ein Gerät verbinden</b></big>

<b>Ablauf:</b>
1.  Agent-Stick in das Gerät stecken.
2.  Gerät starten und das Boot-Menü öffnen: gleich nach dem Einschalten die Taste mehrmals antippen.
    <b>Boot-Menü-Taste je Hersteller</b> (BIOS-Taste in Klammern):
    HP <b>F9</b> (F10) · Dell <b>F12</b> (F2) · Lenovo ThinkPad <b>F12</b> (F1) · Lenovo IdeaPad <b>F12</b> (F2)
    Asus Notebook <b>Esc</b> (F2) · Asus Desktop <b>F8</b> (Entf) · Acer <b>F12</b> (F2) · MSI <b>F11</b> (Entf)
    Gigabyte <b>F12</b> (Entf) · Fujitsu <b>F12</b> (F2) · Medion <b>F10</b> (F2) · Toshiba/Dynabook <b>F12</b> (F2)
    Surface: <b>Lautstärke leiser</b> halten + Ein-Knopf · Mac (Intel): <b>Option/Alt</b> halten
    •  Acer: Das F12-Menü muss zuerst im BIOS eingeschaltet werden.
    •  Lenovo IdeaPad: Klappt keine Taste, hilft der kleine Novo-Knopf (Büroklammer).
    •  Ist das Gerät schon im Tool, steht seine Taste im Gerätefenster unter <i>Übersicht → Starttasten</i>.
3.  Den USB-Stick wählen.
4.  Nach etwa einer Minute erscheint das Gerät im Reiter <i>Geräte</i>, mit grünem Punkt.

Neue Geräte stehen zuerst unter <i>„Neu / nicht einsortiert“</i>.
Einsortieren und umbenennen: Kapitel <i>Geräte verwalten</i>.

<b>Die Punkte bedeuten:</b>
•  <span foreground="#2e7d32">●</span> grün: Gerät ist verbunden und bereit.
•  <span foreground="#c62828">●</span> rot: Gerät ist nicht verbunden (ausgeschaltet oder ohne Agent).

<b>Gerätefenster</b>
Doppelklick auf ein Gerät öffnet sein Fenster.
•  Kopf: Name, Plakette <i>● verbunden</i> (grün) bzw. <i>● nicht verbunden</i> (rot), bei VMs <i>● VM läuft</i>
    bzw. <i>● VM aus</i>; daneben die IP oder „zuletzt verbunden …“, darunter die Kurzdaten (Betriebssystem,
    Modell, Prozessor, RAM, Disks).
•  <i>Umbenennen …</i> ändert die Bezeichnung des Geräts.
•  <i>Aktionen ▾</i>: dasselbe Menü wie <i>Aktionen ▾</i> im Hauptfenster – Disk-Image erstellen, Backup
    erstellen, Image zurückspielen, Backup zurückspielen, OS installieren, Windows anpassen (Kapitel
    <i>Windows anpassen</i>), Software installieren (Kapitel <i>Software installieren</i>), Ordner senden,
    <i>Neustart in Windows</i>, <i>Neustart in den Agent</i>, Herunterfahren und Inventar neu einlesen.
    Darunter <i>Ordner senden mit Vorlage</i>, bei VMs die Gruppe <i>Virtuelle Maschine</i> (Einschalten,
    Bildschirm, Ausschalten, Hardware ändern, VM löschen …) und bei echten Geräten
    <i>VM mit dieser Hardware erstellen …</i> (Kapitel <i>Virtuelle Maschinen</i>, Abschnitt „Digitaler Zwilling“).
    Gesperrte Einträge sind ausgegraut, der Tooltip nennt den Grund.
•  Gelber Hinweisbalken, solange das Gerät nicht verbunden ist: <i>Einschalten (Wake-on-LAN)</i> und
    <i>Einschalten und Agent starten</i> (ausgegraut mit Grund, wenn z. B. keine Kabel-Netzwerkkarte bekannt ist);
    bei einer ausgeschalteten VM <i>Einschalten</i>.

Sechs Reiter; Reiter mit mehreren Teilen haben oben einen Umschalter für die Unterbereiche:
•  <i>Übersicht</i>: Karten in zwei Spalten, alles Wichtige auf einen Blick (bei viel Inhalt scrollt der Reiter als
    Ganzes):
    –  <b>Gerät</b> (links): Hersteller, Modell, Seriennummer, Gehäuse, Mainboard, BIOS, Prozessor,
        Arbeitsspeicher, Grafikkarte, Speicher-Controller, Akkus, Starttasten und <i>Garantie bis</i> mit
        <i>Beim Hersteller abfragen</i> und <i>Von Hand …</i>; bei einer VM zuerst <i>Virtuelle Maschine</i>.
    –  <b>Windows</b>: Betriebssystem, Computername, Windows-Schlüssel (<i>Anzeigen</i>, <i>Kopieren</i>,
        <i>Ändern …</i>), bei BitLocker <i>BitLocker-Schlüssel hinterlegt</i> (Kapitel <i>Datei-Backup</i>),
        Windows 11, TPM / Start.
    –  <b>Zustand</b>: <i>Letzter Test</i> – Urteil und Datum des neuesten gespeicherten Hardwaretests (grün in
        Ordnung, gelb Hinweise, rot Fehler; sonst „kein Test gespeichert“); <i>Disk</i> – SMART aller Disks, der
        schlechteste Wert zuerst, mit der höchsten Temperatur (gelb ab 55 °C, rot ab 65 °C oder bei SMART-Fehler).
    –  <b>Netzwerk &amp; Kennung</b>: Netzwerkkarten, Letzte IP, Zuletzt verbunden, Erstmals erfasst, Inventar vom,
        System-UUID, Geräte-ID.
    –  <b>Disks</b> (unten links): 🔒, Disk, Modell, Grösse, SMART, Stunden; Seriennummer, Partitionen und
        Temperatur im Tooltip der Zeile. Rechtsklick → <i>Geschützt (nie als Ziel)</i>.
    –  <b>Notizen</b> (unten rechts): freier Text, wird beim Verlassen des Felds gespeichert.
    <i>Als PDF …</i> (unten rechts) speichert die Übersicht samt Disks als PDF-Datenblatt (A4) – z. B. zum Ablegen
    beim Gerät oder für den Hersteller-Support; der Windows-Schlüssel steht darin nur maskiert. Das Datenblatt enthält
    auch die Notizen und – falls vorhanden – die Hardwaretests (alle gespeicherten kurz, den neuesten im Detail).
    <i>Grafikkarte</i>: Hersteller und Modell, z. B. „NVIDIA GeForce GT 740 (GK107)“, dahinter die PCI-Adresse.
    Bei mehreren Karten (z. B. Video-Server) steht jede einzeln als <i>Grafikkarte 1</i>, <i>Grafikkarte 2</i> …
    nach PCI-Adresse – so lassen sich gleiche Modelle unterscheiden. Der Tooltip zeigt IDs, Hersteller der Karte
    und Treiber. Fehlt die Zeile, stammt das Inventar von einem älteren Agent-Stick: Stick neu erstellen und
    <i>Inventar neu einlesen</i>.
    <i>Speicher-Controller</i>: SATA/AHCI, Intel RST/VROC, RAID-Karten (z. B. MegaRAID), SAS und NVMe – mit
    PCI-Adresse, Treiber und den angeschlossenen Laufwerken, mehrere als <i>Speicher-Controller 1</i> …
    So ist sofort sichtbar, ob Linux einen RAID-Controller erkennt. <i>kein Treiber geladen</i> heisst: Linux
    kennt den Controller nicht. <i>keine Laufwerke erkannt</i> bei RAID oder SAS heisst meist: kein Laufwerk
    eingerichtet – Konfiguration im Controller-BIOS prüfen (z. B. Ctrl+R beim Start). Nur lesend, am Controller
    wird nichts geändert.
    Darunter die Karten <i>Disks</i> und <i>Notizen</i>; der ganze Reiter scrollt.
    Karte <i>Disks</i>: die Disks und ihr Zustand (SMART). Rechtsklick auf eine Disk → <i>Geschützt (nie als Ziel)</i>,
    z. B. für das Daten-RAID eines Servers: Die Disk erscheint mit 🔒 und wird nie als Zieldisk angeboten –
    weder bei <i>Zurückspielen</i>, <i>OS installieren</i>, in der <i>Automatisierung</i> noch über die
    Fernsteuerung. Ein Auftrag darauf bricht ab: „Zieldisk ist geschützt – nichts gelöscht“. Als Quelle
    (Disk-Image, Backup) bleibt sie wählbar. Erkannt wird die Disk an ihrer Seriennummer (sonst Modell und
    Grösse). Schützen geht ohne Rückfrage, Aufheben erst nach Rückfrage.
    Karte <i>Notizen</i>: freier Text zum Gerät, gespeichert beim Verlassen des Feldes.
•  <i>Aufträge &amp; Verlauf</i>: Unterbereich <i>Aufträge</i> (was gerade läuft, mit Fortschritt und Log) und
    <i>Verlauf</i> (alle Ereignisse des Geräts).
•  <i>Images &amp; Backups</i>: Unterbereiche <i>Images</i> und <i>Backups</i> mit allen Sicherungen dieses Geräts,
    bei VMs zusätzlich <i>Snapshots</i>.
•  <i>Hardware &amp; BIOS</i>: Unterbereiche <i>Hardware-Test</i> und <i>BIOS</i> (Kapitel <i>Hardware-Test</i>
    und <i>BIOS</i>).
•  <i>Netzwerkstart</i>: Netzwerkstart, Netzwerkkarten, Einschalten aus der Ferne (Wake-on-LAN),
    Netzwerkstart-Protokoll.
•  <i>Automatisierung</i>: das Gerät automatisch neu aufsetzen.

Das Tool erkennt ein Gerät beim nächsten Mal wieder, auch nach Monaten.

<b>Uhrzeit des Agents:</b> Windows führt die Hardware-Uhr des Geräts in Ortszeit, der Agent liest sie beim Start
als Weltzeit – ohne Abgleich ginge seine Uhr im Winter 1 h, im Sommer 2 h vor. Darum stellt der Agent seine Uhr
bei jeder Verbindung nach dem Server (Zeitzone Europe/Zurich); Zeitstempel wie
<tt>start2.bin.okula-&lt;Datum&gt;</tt> zeigen so die Ortszeit. Die Hardware-Uhr selbst bleibt unverändert –
Windows zeigt danach weiter die richtige Zeit. Nötig ist dafür ein neuer Agent-Stick bzw. Netzwerkstart."""),

    ("Netzwerkstart", """<big><b>Gerät ohne Stick verbinden (Netzwerkstart)</b></big>

Ein Gerät, das schon einmal mit dem Agent-Stick lief, kann den Agent auch <b>über das Netzwerk</b> starten.
Der Stick ist dann nicht mehr nötig.

<b>Einmal einrichten:</b>
1.  <i>Medien →Netzwerkstart (PXE) …</i> öffnen.
2.  Server-IP prüfen und die Debian-Live-ISO wählen. Fehlt sie, auf <i>Herunterladen</i> klicken.
3.  Auf <i>Vorbereiten</i> klicken. Das dauert einige Minuten. Das Tool bleibt währenddessen bedienbar.
    Ob der Netzwerkstart ein- oder ausgeschaltet ist, prüft das Tool alle 5 Sekunden im Hintergrund.
4.  Geräte freischalten: Haken setzen. Oder im Gerätefenster unter <i>Netzwerkstart</i> den Schalter
    „Netzwerkstart“ einschalten. Das Zahnrad daneben öffnet die Einstellungen.
5.  Auf <i>Einschalten</i> klicken.
Läuft auf dem Server eine Firewall: Ports im Kapitel <i>Erste Schritte</i> freigeben.

<b>Am Gerät:</b>
1.  Netzwerkkabel einstecken.
2.  Beim Start das Boot-Menü öffnen (Taste je Hersteller: Kapitel <i>Gerät verbinden</i>)
    und „Netzwerk“, „LAN“ oder „PXE“ wählen.
3.  Das Gerät erscheint im Tool mit grünem Punkt – wie mit dem Stick.

<b>Sicher für die anderen Rechner:</b>
•  Nur freigeschaltete Geräte bekommen eine Antwort. Alle anderen Rechner merken nichts.
•  Das Tool verteilt keine IP-Adressen. Das macht weiterhin der Router bzw. DHCP-Server.
•  Neue Geräte sind nie automatisch freigeschaltet.

<b>Ganz aus der Ferne (Reiter „Netzwerkstart“ im Gerätefenster, bei nicht verbundenem Gerät auch im gelben
Hinweisbalken):</b>
•  <i>Einschalten</i>: schaltet ein ausgeschaltetes Gerät über das Netzwerk ein (Wake-on-LAN).
    Im BIOS des Geräts muss Wake-on-LAN eingeschaltet sein.
•  <i>Netzwerkstart zuerst</i>: Das Gerät fragt bei jedem Start zuerst das Tool.
    Ohne Auftrag startet es nach 1–2 Sekunden ganz normal (z. B. Windows).
    Einschalten geht, während das Gerät mit dem Agent verbunden ist.
•  <i>Beim nächsten Start den Agent laden</i>: Beim nächsten Start kommt der Agent statt Windows. Nur einmal.
•  <i>Einschalten und Agent starten</i>: beides zusammen. Das Gerät erscheint danach im Tool,
    ohne dass jemand vor Ort sein muss.
•  Nach Windows-Updates kann die Startreihenfolge zurückgesetzt sein. <i>Prüfen</i> zeigt es an.
•  <i>Netzwerkstart-Protokoll</i> (unten im Reiter <i>Netzwerkstart</i> des Gerätefensters): was der Server in den letzten 6 Stunden
    von diesem Gerät gesehen hat – Anfrage (BIOS oder UEFI), Antwort, Bootlader, Kernel, Live-System,
    Agent. Grün = geklappt, rot = Fehler mit Grund. Aktualisiert sich alle 5 Sekunden, solange der
    Reiter offen ist.
•  <b>Gerät im BIOS-Modus (Legacy)</b>: Das Tool kann die Startreihenfolge nicht ändern. Im BIOS-Setup
    (Taste je Hersteller, z. B. HP: F10) „Netzwerk“ bzw. „PXE“ an die erste Stelle setzen, danach den
    Schalter <i>Netzwerkstart zuerst</i> einschalten – das Tool vermerkt es nur. <i>Beim nächsten Start den
    Agent laden</i> und <i>Einschalten und Agent starten</i> gehen dann wie bei UEFI.
•  In der Liste <i>Netzwerkkarten</i> taugen nur Kabel-Karten mit fester MAC für Netzwerkstart und
    Wake-on-LAN – nicht WLAN, Mobilfunk-Modems und zufällige MACs."""),

    ("Geräte verwalten", """<big><b>Geräte verwalten</b></big>

Alle Aktionen über Rechtsklick auf ein Gerät oder einen Ordner in der Geräteliste.
Die Aufträge für das gewählte Gerät stehen zusätzlich im Knopf <i>Aktionen ▾</i> und im Menü <i>Gerät</i>,
gleich gegliedert:
•  <i>Sichern</i>: Disk-Image erstellen …, Backup erstellen …
•  <i>Wiederherstellen</i>: Image zurückspielen …, Backup zurückspielen …, OS installieren …
•  <i>Einrichten</i>: Windows anpassen …, Software installieren …, Ordner senden …
•  <i>Gerät</i>: Neustart in Windows, Neustart in den Agent, Herunterfahren, Inventar neu einlesen
Ausgegraute Einträge nennen den Grund im Tooltip (z. B. Gerät nicht verbunden). Im Rechtsklick-Menü stehen
darunter zusätzlich <i>Ordner senden mit Vorlage</i> (Software, Test Files, Content), Netzwerkstart, Umbenennen,
Zusammenführen und Löschen.

<b>Suchen:</b> Ins Feld <i>Gerät suchen …</i> einen Teil von Name, IP oder Betriebssystem eingeben. Ordner mit
Treffern bleiben aufgeklappt, Ordner ohne Treffer werden ausgeblendet. Feld leeren zeigt wieder alles.

<b>Gerät</b>
•  <i>Umbenennen …</i>: Der Gerätename wird bei Neuinstallation, Master-Image und Automatisierung
    der Computername. Windows erlaubt höchstens 15 Zeichen ohne Sonderzeichen.
•  <i>Nach „Neu / nicht einsortiert“</i>: Gerät aus seinem Ordner zurücknehmen.
•  <i>Zusammenführen mit …</i>: Steht ein Gerät doppelt in der Liste, die zwei Einträge vereinen.
•  Baugleiche Geräte (gleiche Kennung ab Werk, z. B. leere oder gleiche Board-UUID) bleiben getrennt:
    Sind zwei gleichzeitig verbunden, führt das Tool sie als zwei Geräte, das zweite mit „(2)“ im Namen.
    Meldet sich ein Gerät mit der Kennung eines erfassten Geräts, aber mit anderer Netzwerkkarte und anderer
    Disk, entsteht ebenfalls ein eigener Eintrag (Hinweis in der Statuszeile und im Verlauf beider Geräte).
    Danach ordnet das Tool diese Geräte nur noch über Netzwerkkarte und Disk-Seriennummer zu.
    Anderer USB-Netzwerkadapter bei gleicher Disk: bleibt dasselbe Gerät, die neue Karte wird ergänzt.
    Wurden sie früher vereint, trennt das Tool sie, sobald beide zugleich verbunden sind.
•  <i>Aus der Liste löschen …</i>: nur möglich, wenn das Gerät nicht verbunden ist.
    Images und Backups auf dem NAS bleiben.
•  <i>Inventar neu einlesen</i>: Angaben zum Gerät neu holen (zum Beispiel nach einem Disk-Tausch).
•  <i>Netzwerkstart → Einschalten</i> bzw. <i>Einschalten und Agent starten</i>: Gerät aus der Ferne
    einschalten (Wake-on-LAN, wie im Reiter <i>Netzwerkstart</i> des Gerätefensters). Ausgegraut, wenn es nicht geht – der Grund
    steht im Tooltip (z. B. schon verbunden, keine Kabel-Netzwerkkarte, „Netzwerkstart zuerst“ fehlt).
•  <i>Neustart in Windows</i> und <i>Neustart in den Agent</i>: im Knopf <i>Aktionen ▾</i>, im Menü
    <i>Gerät</i>, im Gerätefenster und im Rechtsklick-Menü, mit Rückfrage; nur wenn das Gerät verbunden ist und kein Auftrag
    läuft. Ausgegraut, wenn es nicht geht – der Grund steht im Tooltip.
    <i>Neustart in Windows</i> startet von der Disk; abgelegte Aufträge (<i>Windows anpassen</i>,
    <i>Software installieren</i>) laufen dort. <i>Neustart in den Agent</i> startet wieder den Agent
    (Netzwerkstart bzw. Agent-Stick). Bei UEFI-Geräten legt der Agent das Ziel einmalig fest (BootNext auf den
    Windows Boot Manager bzw. auf den Stick oder den Netzwerkstart); beim Netzwerkstart wird zusätzlich der Agent
    angefordert bzw. abbestellt. Geht das nicht (BIOS-Modus, alter Agent-Stick, kein Windows-Starteintrag), nennt
    eine Rückfrage den Grund und was zu tun ist – z. B. „Stick abziehen, sobald der Bildschirm dunkel wird – dann
    startet Windows“. Virtuelle Maschinen: auch ohne Agent, die Startreihenfolge stellt das Tool je Knopf ein
    (Kapitel <i>Virtuelle Maschinen</i>).
•  <i>Herunterfahren</i>: an denselben Stellen wie die Neustarts, mit Rückfrage.
    Der Agent prüft unmittelbar vor dem Ausführen nochmals, ob ein Auftrag läuft: Startet in der Wartezeit ein
    Auftrag, unterbleiben Neustart und Herunterfahren; die Spalte Status nennt kurz den Grund.
•  <i>Inventar exportieren …</i>: Liste zu diesem Gerät (Kapitel <i>Inventar, Garantie, Windows 11</i>).

<b>Ordner</b>
•  <i>Neuer Ordner …</i>, <i>Ordner umbenennen …</i>, <i>Ordner löschen (nur leer)</i>.
•  <i>Farbe …</i>: Ordner einfärben, damit er auf einen Blick auffällt – Rot, Orange, Gelb, Grün, Türkis, Blau,
    Violett oder Grau; <i>Keine Farbe</i> entfernt sie. Vor dem Namen steht dann ein farbiger Punkt ●.
    Die Farbe bleibt beim Umbenennen und Verschieben erhalten (auch für <i>Virtuelle Maschinen</i>).
•  Höchstens 3 Ordnerebenen, zum Beispiel <i>Firma → Standort → Abteilung</i>.
•  Geräte und Ordner lassen sich mit der Maus verschieben (ziehen und loslassen).
•  Der Ordner <i>Virtuelle Maschinen</i> ist fest: keine Unterordner, nicht umbenennbar, VMs bleiben darin
    und echte Geräte kommen nicht hinein."""),

    ("Disk-Image", """<big><b>Ganze Disk sichern (Disk-Image)</b></big>

Ein Disk-Image ist eine komplette Kopie der Disk.
Sinnvoll zum Beispiel vor einer Reparatur oder vor einem Disk-Tausch.

<b>Ablauf:</b>
1.  Gerät mit dem Agent starten (grüner Punkt).
2.  Gerät wählen und auf <i>Disk-Image erstellen …</i> klicken.
3.  Die <b>Disk</b> wählen und unter <i>Name im Archiv</i> einen Namen eingeben.
    <i>Ziel</i> zeigt, wo das Image auf dem NAS gespeichert wird.
4.  Auf Wunsch: <i>Maschine danach herunterfahren</i> anhaken.
5.  Auf <i>Image erstellen</i> klicken.

Der Fortschritt steht in der Geräteliste und im Gerätefenster.
In der Zwischenzeit lässt sich mit anderen Geräten weiterarbeiten.

<b>Wichtig bei Windows:</b>
Windows vorher <b>ganz</b> herunterfahren: Shift-Taste gedrückt halten und auf „Herunterfahren“ klicken.
Sonst ist die Disk im Zustand „Schnellstart“ und lässt sich nicht sauber sichern.

Das fertige Image steht im Reiter <i>Images &amp; OS</i> unter „Nicht einsortiert“.
Einsortieren: Kapitel <i>Images verwalten</i>."""),

    ("Image zurückspielen", """<big><b>Disk wiederherstellen (Image zurückspielen)</b></big>

Damit kommt ein Gerät auf den Stand des Images zurück.
<b>Achtung:</b> Alles auf der Zieldisk wird überschrieben.

<b>Ablauf:</b>
1.  Gerät mit dem Agent starten.
2.  Auf <i>Image zurückspielen …</i> klicken.
3.  Image wählen. Darunter steht, von welchem Gerät es ist.
4.  Zieldisk wählen.
5.  Optionen prüfen:
    •  <i>Image vor dem Schreiben vollständig prüfen</i> (empfohlen, Standard an).
    •  <i>Maschine danach herunterfahren</i>: danach den Stick abziehen und das Gerät einschalten.
    •  Nur bei VMs: <i>Vorher Snapshot</i> (Standard an) – direkt vor dem Zurückspielen entsteht ein Snapshot
        der Disk, damit lässt sich der Stand davor in Sekunden zurückholen (Kapitel <i>Virtuelle Maschinen</i>).
        Schlägt der Snapshot fehl, startet das Zurückspielen nicht. Wird die VM-Disk vorher vergrössert,
        entsteht der Snapshot erst danach (Abschnitt „Disk der VM zu klein“ unten).
6.  Zur Bestätigung den Namen der Zieldisk eintippen (zum Beispiel „sda“ oder „nvme0n1“).
7.  Auf <i>Zurückspielen</i> klicken.

Am Ende das Gerät herunterfahren (Symbol <i>Herunterfahren</i> oder Häkchen oben), dann den Stick abziehen
und das Gerät einschalten. Den Stick nie abziehen, solange der Agent läuft: Er läuft vom Stick.

<b>Zieldisk kleiner als das Image</b>
Zum Beispiel 256 statt 512 GB: Das Tool prüft, ob die Daten passen.
Dann <i>Für diese Disk anpassen</i> anhaken: Das Tool erstellt daraus ein neues, kleineres Image.
Das Original bleibt unverändert. Das dauert etwas länger.
Nicht möglich bei verschlüsselten Disks (BitLocker) – dort fehlt die Option.

<b>Disk der VM zu klein</b>
Bei einer virtuellen Maschine gibt es zwei Wege, als Optionsfelder unter dem Prüftext:
•  <i>VM-Disk auf … GB vergrössern und zurückspielen</i> (vorgewählt): Die Disk der VM wird auf die Grösse der
    Quelldisk des Images gebracht (auf ganze GB aufgerundet), das Image danach unverändert zurückgespielt.
    Alles läuft als ein Auftrag im Reiter <i>Aufträge</i>: VM wird heruntergefahren (1/4), Disk wird vergrössert
    (2/4), Agent wird gestartet (3/4), Zurückspielen (4/4). <i>Vorher Snapshot</i> entsteht dabei erst nach dem
    Vergrössern. Im Verlauf steht z. B. „VM-Disk von 128 GB auf 512 GB vergrössert“.
•  <i>Image an die kleinere Disk anpassen</i>: wie oben bei <b>Zieldisk kleiner als das Image</b> – nur wählbar,
    wenn die Daten passen.
Ausgegraut ist ein Weg mit Grund im Prüftext und im Tooltip. Vergrössern geht nicht, solange die VM
Snapshots hat (zuerst im Gerätefenster unter <i>Images &amp; Backups</i> → <i>Snapshots</i> löschen) oder wenn auf dem Server zu wenig Platz frei ist
(belegte Daten des Images plus 10 % Reserve, mindestens 10 GB). Die Disk-Datei der VM ist dünn: Vergrössern
belegt erst Platz, wenn geschrieben wird. Bricht der Auftrag vor dem Zurückspielen ab, bleibt die Disk
vergrössert, die Daten darauf sind unverändert. Gehen beide Wege nicht, bleibt <i>Zurückspielen</i> gesperrt.

<b>Gut zu wissen:</b>
•  Zeigte die letzte Prüfung „beschädigt“, steht im Dialog ein roter Hinweis. Zurückspielen geht trotzdem.
•  Auch Images von Clonezilla funktionieren.
•  Nach einem Abbruch ist die Zieldisk unvollständig.
•  Bei einem Master-Image passt das Tool Windows danach an (Name, Schlüssel, auf Wunsch Einstellungen des
    Administrators): Kapitel <i>Master-Image</i>.
•  Unter <i>Danach anpassen</i> steht die Liste <i>Software installieren</i>: Die gewählten Programme werden beim
    ersten Start nach der Ersteinrichtung still installiert (Kapitel <i>Software installieren</i>).
•  Darunter <i>Windows anpassen</i> mit <i>Vorlage</i> und <i>Einstellungen …</i>: dieselben Einstellungen wie
    <i>Windows anpassen …</i> am Gerät, ohne automatische Anmeldung. Nach dem Zurückspielen legt der Agent das
    Startskript ab (nach der Software) und setzt Startmenü, Widgets, Sperrbildschirm und Richtlinie
    „Microsoft-Benutzererfahrungen deaktivieren“ gleich in das ausgeschaltete Windows – das Gerät ist mit einem
    Neustart fertig (Kapitel <i>Windows anpassen</i>)."""),

    ("Datei-Backup", """<big><b>Nur Dateien sichern (Datei-Backup)</b></big>

Ein Datei-Backup sichert nur das Ausgewählte. Es ist kleiner und schneller als ein Image.
Ideal vor einer Neuinstallation: Dateien sichern, neu installieren, Dateien zurückspielen.

<b>Backup erstellen:</b>
1.  Gerät mit dem Agent starten.
2.  Auf <i>Backup erstellen …</i> klicken.
3.  Wählen, was gesichert wird:
    •  <i>Benutzerdaten</i>: Desktop, Dokumente, Bilder, Lesezeichen … pro Benutzer.
    •  <i>Ganze Partitionen</i>: alles auf einem Laufwerk.
    •  <i>Eigene Ordner</i>: Ordner selbst auswählen.
4.  <i>Ablage</i> wählen: <i>Normale Dateien</i> (im Reiter „Dateien“ durchsuchbar)
    oder <i>Archiv tar.zst</i> (kompakt, schneller).
5.  Auf Wunsch eine Notiz eingeben (zum Beispiel „vor Neuinstallation“).
6.  Auf <i>Backup erstellen</i> klicken.

<b>OneDrive:</b> Leitet OneDrive Desktop, Dokumente oder Bilder in den Ordner „OneDrive - …“ um, fehlen diese
Dateien ohne die Kategorie <i>OneDrive (lokale Kopie)</i>. Der Dialog prüft die Windows-Benutzer nach dem
Einlesen: Ordner fehlt oder leer und ein OneDrive-Ordner vorhanden → rote Zeile ⚠ mit dem Benutzernamen und
der Knopf <i>OneDrive mitsichern</i> (hakt die Kategorie an). Gesichert werden nur lokal vorhandene Dateien
(nicht „nur online“) – OneDrive vorher auf „Alles aktuell“ bringen.

<b>Gespeicherte Kennwörter</b> (Remote Desktop, Netzlaufwerke, WLAN) sind pro Benutzer und Gerät verschlüsselt
und werden nicht übernommen – vorher notieren. Der Dialog nennt je Benutzer, ob in der
Anmeldeinformationsverwaltung Einträge liegen, und Remote-Desktop-Dateien (.rdp) auf Desktop und in Dokumente.
Nach dem Zurückspielen eines Backups steht der Hinweis auch im Auftragsprotokoll.

<b>Zurückspielen oder herunterladen:</b>
1.  Im Reiter <i>Backups</i> (oder im Gerätefenster unter <i>Images &amp; Backups</i> → <i>Backups</i>) das Backup
    doppelklicken
    oder Rechtsklick → <i>Zurückspielen / herunterladen …</i>
    Für das gewählte Gerät auch: <i>Gerät → Backup zurückspielen …</i>
2.  Ziel wählen:
    •  <i>Ins installierte System</i>: Dateien zurück auf das Gerät. Alte Benutzer lassen sich neuen zuordnen.
    •  <i>Herunterladen in einen Ordner</i>: Dateien auf den Server oder einen USB-Stick kopieren.
3.  <i>Vorhandene Dateien überschreiben</i>: Ist das Häkchen aus (Standard), bleibt die vorhandene Datei.
    Die gesicherte Datei heisst dann „Name (wiederhergestellt)“.

Windows vor dem Zurückspielen <b>ganz</b> herunterfahren (Shift-Taste gedrückt halten + „Herunterfahren“
oder in der Eingabeaufforderung <tt>shutdown /s /f /t 0</tt>). Sonst steht „Ruhezustand bzw. Schnellstart“
bzw. „nur lesend eingehängt“, und es wird nichts geschrieben.

Mit <i>Notiz …</i> lässt sich die Notiz ändern. <i>Löschen …</i> entfernt ein Backup vom NAS.

<b>BitLocker: Benutzerdaten mit dem Wiederherstellungsschlüssel sichern</b>
Eine mit BitLocker verschlüsselte Partition lässt sich mit dem <b>Wiederherstellungsschlüssel</b> (48 Ziffern in
8 Blöcken à 6) öffnen – <b>nur lesend</b>, BitLocker und Windows bleiben am Gerät unverändert. Der Schlüssel steht
im Microsoft-Konto des Kunden (aka.ms/myrecoverykey), im Ausdruck oder bei der Firma (Entra ID/Active Directory).
Ein Benutzerpasswort bzw. die PIN reicht nicht.
1.  <i>Backup erstellen …</i> öffnen. Oben steht der Rahmen <i>BitLocker</i> mit der gesperrten Partition.
2.  Den Schlüssel ins Feld <i>Wiederherstellungsschlüssel</i> tippen oder einfügen (verdeckt, <i>Anzeigen</i>
    zeigt ihn). Bindestriche sind nicht nötig.
3.  Auf Wunsch <i>Für dieses Gerät speichern</i> anhaken – dann braucht es den Schlüssel beim nächsten Mal nicht
    mehr, und die Automatisierung kann Benutzerdaten sichern.
4.  Auf <i>Entsperren</i> klicken: Die Benutzer der Partition erscheinen wie bei einem normalen Windows.
    Ein gespeicherter Schlüssel wird beim Öffnen des Dialogs von selbst verwendet.
Passt der Schlüssel nicht, steht „Wiederherstellungsschlüssel passt nicht zu …“ – gespeichert wird nur ein
passender Schlüssel. Das geht für <i>Benutzerdaten</i>, <i>Ganze Partitionen</i> und <i>Eigene Ordner</i>.
Ein <b>Disk-Image</b> bleibt eine 1:1-Kopie der verschlüsselten Daten; zurückschreiben (Backup zurückspielen,
Windows anpassen, Software, Ordner senden) geht auf BitLocker nie.
Gespeicherte Schlüssel liegen nur für root lesbar auf dem Server – nie im Inventar, im Export, im Verlauf oder im
Log. Im Gerätefenster unter <i>Übersicht → BitLocker-Schlüssel hinterlegt</i> stehen <i>ja</i>/<i>nein</i> und die
Knöpfe <i>Schlüssel hinterlegen …</i> (Partition wählen, Schlüssel eingeben) und <i>Entfernen</i>. Wird das Gerät
gelöscht, werden auch seine Schlüssel gelöscht.
Meldung „Agent-Stick zu alt für BitLocker“: Agent-Stick bzw. Netzwerkstart neu erstellen."""),

    ("Master-Image", """<big><b>Master-Image: ein Windows für viele Geräte</b></big>

Ein Master-Image ist ein vorbereitetes Windows. Beim Zurückspielen bekommt jedes Gerät
seinen eigenen Namen, seinen Windows-Schlüssel und auf Wunsch Region Schweiz und ein lokales Konto.

<b>Master-Image vorbereiten (am Referenzgerät):</b>
1.  Windows frisch installieren, sodass es im <b>Audit-Modus</b> startet (eingebauter Administrator,
    kein Benutzer):
    •  Am einfachsten: Agent starten → <i>OS installieren …</i> mit Häkchen
        <i>Für Master-Image (Audit-Modus)</i> (Kapitel <i>Windows / Linux installieren</i>). Kein Konto,
        kein Computername, kein Schlüssel – das kommt beim Zurückspielen dazu.
    •  Oder von Hand (Boot-Stick): beim ersten Einrichtungsbildschirm <b>Ctrl+Shift+F3</b> drücken.
2.  Updates, Treiber und Programme installieren. Kein Microsoft-Konto, keine Domäne.
    Bei einer VM vorher einen Snapshot erstellen (Gerätefenster → <i>Images &amp; Backups</i> → <i>Snapshots</i> → <i>Snapshot erstellen …</i>,
    z. B. „vor Sysprep“) – so lässt sich der Stand vor Sysprep jederzeit zurückholen.
    Desktop-Symbole anordnen, Programme an die Taskleiste heften, Explorer-Ansicht und Hintergrund einstellen –
    einfach am Administrator im Audit-Modus, ohne Skripte. Das Tool übernimmt das beim Zurückspielen für alle
    Benutzer (Häkchen <i>Einstellungen des Administrators übernehmen (Master)</i>). Kein weiteres Konto anlegen.
3.  BitLocker ausschalten.
4.  Sysprep starten (als Administrator):
    <tt>C:\\Windows\\System32\\Sysprep\\sysprep.exe /generalize /oobe /shutdown</tt>
5.  Windows <b>nicht mehr starten</b>. Direkt mit dem Agent-Stick starten.
6.  <i>Disk-Image erstellen …</i>, Name zum Beispiel „Master-Win11-2026-10“.
Die ausführliche Anleitung steht im Projekt in <tt>docs/MASTER-IMAGE.md</tt>.
Ohne Referenzgerät geht das auch in einer virtuellen Maschine (Profil <i>VM-Win11</i>,
Kapitel <i>Virtuelle Maschinen</i>).

<b>Im Tool:</b>
1.  Im Reiter <i>Images &amp; OS</i>: Rechtsklick auf das Image → <i>Als Master-Image markieren</i>.
    Es bekommt einen Stern ★.
2.  Beim Zurückspielen ist dann <i>Danach anpassen</i> eingeschaltet:
    Das Gerät bekommt seinen Namen aus dem Tool und den Windows-Schlüssel.
    Darunter <i>Einstellungen des Administrators übernehmen (Master)</i> (Standard an): Was im Audit-Modus am
    Administrator eingerichtet wurde, wird Standard für jeden neuen Benutzer.
3.  Beim ersten Start richtet sich Windows damit selbst ein.

<b>Einstellungen des Administrators übernehmen</b>
•  Windows kopiert beim ersten Start das Profil des Administrators ins Standardprofil (<tt>CopyProfile</tt>):
    Anordnung der Desktop-Symbole, Explorer-Ansicht, Hintergrund und weitere Benutzereinstellungen.
•  Die an die Taskleiste angehefteten Programme kopiert Windows dabei nicht. Das Tool liest sie aus dem Profil
    des Administrators (gleiche Reihenfolge) und legt sie als Vorgabe für neue Benutzer ab. Das Log nennt sie:
    „Einstellungen des Administrators werden übernommen – Taskleiste: VLC media player, Explorer …“.
•  Gilt für jeden neuen Benutzer, also auch für ein zweites Konto. Ein normales Image (ohne Sysprep) bleibt
    unverändert.
•  Nicht übernommen: Kacheln im Startmenü und die Standard-Apps (welches Programm welche Dateien öffnet).
    Unter Windows 11 die Taskleiste am Gerät prüfen.
•  Für die Taskleiste ist ein aktueller Agent-Stick nötig; ein alter meldet im Log „Agent zu alt“.

<b>Gut zu wissen:</b>
•  Den Windows-Schlüssel liest das Tool aus dem BIOS. Ein eigener Schlüssel lässt sich im Gerätefenster
    unter <i>Übersicht → Windows-Schlüssel</i> hinterlegen.
•  Ein Image eines UEFI-Geräts läuft nur auf UEFI-Geräten.
•  Ein normales Image (ohne Sysprep) wird nicht angepasst. Das Log sagt es."""),

    ("Virtuelle Maschinen", """<big><b>Virtuelle Maschinen (VM) auf dem Server</b></big>

Eine virtuelle Maschine ist ein nachgebildeter Computer, der auf dem Server läuft. Die VM ist im LAN sichtbar wie
ein echter PC und startet den Agent über den Netzwerkstart – ohne Stick. Wozu:
•  <b>Master-Image bauen</b> ohne Referenzgerät: ISO installieren → einrichten → Sysprep → Disk-Image
    (Kapitel <i>Master-Image</i>).
•  <b>Images testen</b>, bevor sie auf echte Geräte gehen: zurückspielen, starten, prüfen.
•  <b>Ausprobieren</b> von Agent, Netzwerkstart und Automatisierung, bevor ein echtes Gerät dran ist.

<b>Drei Profile (Vorlagen)</b>
•  <b>VM-Win11</b>: moderner Business-Laptop – UEFI mit Secure Boot und TPM 2.0, NVMe 256 GB, Intel e1000e,
    4 Kerne, 8 GB RAM. Für Master-Image, Windows 11, Automatisierung. (VMs, die vor dieser Version mit
    128 GB angelegt wurden, behalten ihre Grösse.)
•  <b>VM-Legacy</b>: älteres Gerät – BIOS (Legacy), SATA-HDD 80 GB, Intel e1000, 2 Kerne, 4 GB RAM.
    Für BIOS-Netzwerkstart, Windows 10, alte Hardware.
•  <b>VM-Klein</b>: Gerät mit kleiner Disk – UEFI ohne Secure Boot, SATA-SSD 64 GB, Intel e1000e, 2 Kerne,
    4 GB RAM. Für Zurückspielen auf eine kleinere Disk und Linux.

<b>Anlegen</b>
1.  <i>Extras → Neue virtuelle Maschine …</i> oder Rechtsklick auf den Ordner <i>Virtuelle Maschinen</i>.
2.  Profil wählen. Der Name ist vorgeschlagen und lässt sich ändern.
3.  Unten steht, wie viel Platz und Arbeitsspeicher auf dem Server frei sind. Rot = geht nicht.
4.  <i>Erstellen</i>. Die VM steht danach im Ordner <i>Virtuelle Maschinen</i>, ist für den Netzwerkstart
    freigeschaltet und hat ein vorläufiges Inventar aus dem Profil. Beim ersten Start mit Agent kommt das echte.
Die Disk ist eine Datei auf der SSD des Servers und wächst mit dem belegten Platz.

<b>Starten und Bedienen</b> – Rechtsklick auf die VM oder im Gerätefenster <i>Aktionen ▾</i> → Gruppe
<i>Virtuelle Maschine</i>:
•  <i>Einschalten</i>: Die VM startet von ihrer Disk (z. B. Windows). Hatte die Disk noch nie ein System
    (keine Partitionen, im Verlauf keine Installation und kein Zurückspielen), kommt zuerst eine Rückfrage:
    ohne System startet die VM ins UEFI-Menü bzw. meldet „kein Betriebssystem“. Die Knöpfe:
    <i>Einschalten und Agent starten</i> (Image zurückspielen oder OS installieren), <i>Von ISO starten …</i>
    oder <i>Trotzdem einschalten</i>. Das UEFI-Menü bei leerer Disk ist normal und kein Fehler: VM mit
    <i>Ausschalten …</i> ausschalten und mit Agent oder von ISO neu starten.
•  <i>Einschalten und Agent starten</i>: Agent vormerken und einschalten. Die VM startet den Agent über den
    Netzwerkstart und erscheint mit grünem Punkt. Danach geht alles wie bei echten Geräten: Disk-Image,
    Image zurückspielen, Backup, Automatisierung. Dafür muss der Netzwerkstart eingeschaltet sein
    (<i>Medien →Netzwerkstart (PXE) …</i>, Kapitel <i>Netzwerkstart</i>).
•  <i>Von ISO starten …</i>: einmal von einer ISO aus der ISO-Bibliothek auf dem NAS starten, zum Beispiel
    um Windows 11 zu installieren. Nach dem Ausschalten startet die VM wieder normal.
    Tipp: zuerst <i>Bildschirm</i> öffnen (das Fenster wartet auf die VM) – Windows-ISOs verlangen beim Start
    innert weniger Sekunden einen Tastendruck („Press any key to boot from CD“).
•  <i>Bildschirm</i>: zeigt den Bildschirm der VM in einem eigenen Fenster; es wartet, bis die VM läuft.
    Nochmals klicken öffnet das Fenster neu. Maus und Tastatur gehen in die VM, Ctrl+Alt gibt sie wieder frei.
•  <i>Herunterfahren</i>: mit Agent über den Agent, sonst bekommt das Betriebssystem in der VM das Signal wie
    beim kurzen Druck auf den Einschaltknopf.
•  <i>Neustart in Windows</i>: stellt die VM auf Disk zuerst (Agent abbestellt) und startet neu – mit Agent über
    den Agent, sonst über das Signal an das Betriebssystem.
•  <i>Neustart in den Agent</i>: stellt die VM auf Netzwerk zuerst, fordert den Agent an und startet neu. Dafür
    muss der Netzwerkstart eingeschaltet sein, sonst ist der Knopf ausgegraut.
•  <i>Ausschalten …</i>: hart ausschalten wie Stecker ziehen, mit Rückfrage.
•  <i>Hardware ändern …</i> (nur ausgeschaltet): Arbeitsspeicher, Kerne, Disk vergrössern (nie verkleinern),
    Netzwerkkarte, <i>Gastagent (nur Test-VMs)</i> (Abschnitt unten). Firmware und Disk-Anschluss nur mit Warnung – ein installiertes System startet danach
    evtl. nicht mehr. Hat die VM Snapshots, ist <i>Disk</i> gesperrt: zuerst die Snapshots löschen.
    Ist die Disk für ein Image zu klein, vergrössert <i>Image zurückspielen …</i> sie auf Wunsch selbst
    (Kapitel <i>Image zurückspielen</i>, Abschnitt „Disk der VM zu klein“).
•  <i>VM löschen …</i> (nur ausgeschaltet): VM, Disk, alle Snapshots und Geräteeintrag werden gelöscht;
    Images und Backups auf dem NAS bleiben.
In der Geräteliste steht der Zustand: <i>aus</i>, <i>läuft</i> oder <i>läuft – Agent verbunden</i>
(alle 5 Sekunden neu). Die Startreihenfolge stellt das Tool selbst ein: normal startet die VM von der Disk,
nach <i>Einschalten und Agent starten</i> einmal über das Netzwerk. Sobald der Agent verbunden ist, gilt wieder
die Disk. Wohin ein Neustart geht, bestimmt der Knopf: <i>Neustart in Windows</i> bzw. <i>Neustart in den
Agent</i> – nicht, was vorher vorgemerkt war. Im Gerätefenster,
Reiter <i>Netzwerkstart</i>, lässt sich der Agent auch für den nächsten Neustart einer laufenden VM vormerken.
Wake-on-LAN und „Netzwerkstart zuerst“ gibt es bei VMs nicht.

<b>Snapshots – Stand der Disk einfrieren und zurückholen</b>
Wozu: einen Stand festhalten, z. B. „frisch installiert“ oder „vor Sysprep“, und in Sekunden dorthin
zurückkehren. So lassen sich Master-Bau und Tests beliebig wiederholen, ohne neu zu installieren.
Gerätefenster der VM → <i>Images &amp; Backups</i> → <i>Snapshots</i>: Liste mit Titel, Datum, <i>Automatisch</i> ja/nein und Grösse;
<i>◀ aktueller Stand</i> markiert den Snapshot, auf dem der jetzige Stand aufbaut.
•  <i>Snapshot erstellen …</i> (nur ausgeschaltet): Titel eingeben (Vorgabe „Snapshot TT.MM. HH:MM“).
    Gesichert wird nur die Disk, ohne Arbeitsspeicher; das dauert Sekunden.
•  <i>Zurück zu diesem Snapshot …</i> (nur ausgeschaltet, auch per Doppelklick): Die Disk ist danach wieder
    so wie beim Snapshot. <b>Alle Änderungen seit diesem Snapshot gehen verloren.</b> Die anderen Snapshots
    bleiben – auch spätere, zu denen sich wieder zurückspringen lässt. Das Inventar im Tool gilt wieder wie
    zum Zeitpunkt des Snapshots (eine damals leere Disk gilt wieder als leer).
•  <i>Löschen …</i> (nur ausgeschaltet): Der aktuelle Stand und die anderen Snapshots bleiben. Die Daten des
    Snapshots werden dafür in die folgende Datei übernommen – je nach Grösse dauert das bis zu einigen
    Minuten (Balken im Reiter); so lange bleibt die VM gesperrt.
•  <b>Automatisch vor Aktionen:</b> Bei <i>Image zurückspielen …</i>, <i>OS installieren …</i> und in der
    Automatisierung gibt es bei VMs das Häkchen <i>Vorher Snapshot</i> (Standard an). Der Snapshot entsteht direkt
    vor dem Auftrag, bei laufendem Agent (die Disk ist dann unbenutzt), Titel z. B. „vor Zurückspielen 06.11. 14:05“.
    Schlägt er fehl, startet der Auftrag nicht. Bei laufendem Windows gibt es nie einen Snapshot.
•  <b>Platz:</b> Snapshots sind unbegrenzt möglich. Jeder belegt so viel, wie sich seither auf der Disk geändert
    hat; der erste enthält die ganze bisherige Disk. Unter 50 GB frei auf der Server-SSD erscheint unter der
    Liste eine Warnung – dann nicht mehr benötigte Snapshots löschen.
•  Zurückgesetzt wird nur die Disk: Hardware (RAM, Kerne …), UEFI-Einstellungen mit Secure Boot und der
    TPM-Zustand bleiben wie sie sind. Im Verlauf stehen „Snapshot ‚…‘ erstellt / zurückgesetzt / gelöscht“.
Beispiel Master-Image: Windows in der VM installieren und einrichten → VM herunterfahren → Snapshot
„vor Sysprep“ → Sysprep → Disk-Image. Für die nächste Version zurück zu „vor Sysprep“, ändern, wieder Sysprep.

<b>Digitaler Zwilling – VM mit der Hardware eines Geräts</b>
Wozu: ein Image auf „derselben“ Hardware testen, ohne das echte Gerät anzufassen.
1.  Gerätefenster eines echten Geräts → <i>Aktionen ▾</i> → <i>VM mit dieser Hardware erstellen …</i>, oder
    Rechtsklick auf das Gerät. Ausgegraut, solange das Gerät noch kein Inventar hat (einmal mit dem Agent
    verbinden). Nicht für VMs und das Demo-Gerät.
2.  Die Vorschau zeigt <i>Gerät → VM</i>: <b>✔</b> genau übernommen, <b>~</b> angepasst, <b>✖</b> nicht
    übernommen, darunter jede Abweichung als Hinweis. Der Name (<i>VM-</i> + Gerätename) lässt sich ändern.
3.  <i>Letztes Image des Geräts einspielen</i> ist angehakt, das neueste Image vorgewählt (Master-Images
    mit ★). Gibt es keins: „Kein Image dieses Geräts auf dem NAS“. Dafür muss der Netzwerkstart laufen.
4.  <i>Erstellen</i>. Die VM steht im Ordner <i>Virtuelle Maschinen</i>. Mit Image läuft im Gerätefenster der
    VM ein Auftrag (Reiter <i>Aufträge</i>): einschalten und Agent starten (höchstens 5 Minuten warten),
    Image zurückspielen (vorher geprüft, ohne Anpassen), danach herunterfahren. Danach startet
    <i>Einschalten</i> das System des Images. Bei einem Fehler bleibt die VM bestehen.
Übernommen werden Hersteller, Modell, Version, SKU, Familie, Mainboard, BIOS (Hersteller, Version, Datum),
Prozessor-Name und Anzahl Kerne, Arbeitsspeicher, Disk (Grösse, Anschluss SATA/NVMe, Modellname bei SATA),
Firmware (Partitionstabelle GPT → UEFI, MBR → BIOS), Secure Boot und TPM. Angepasst: Kerne höchstens
Server-Kerne − 2, Arbeitsspeicher höchstens freier RAM des Servers − 4 GB, Netzwerkkarte immer Intel (Treiber
in Windows), Gehäusetyp nur im Profil, NVMe-Modellname bleibt „QEMU NVMe Ctrl“. Die Leistung ist die der
Server-CPU. Nicht übernommen: Windows-Schlüssel (Windows bleibt „nicht aktiviert“), Akku, WLAN, Grafik, Sound,
SMART und Einstellungen des Hersteller-BIOS. Die Grafikkarte des Geräts steht nur als Hinweis in der Vorschau;
die VM behält ihre Standard-Grafik.
<b>Abgewandelte Identität:</b> Seriennummern bekommen <i>VM-</i> vorne (z. B. VM-5CG1234XYZ), die System-UUID
beginnt mit <i>0c1a</i>, die Disk-Seriennummer mit <i>VM</i>, die MAC ist eigene. So hält das Tool Zwilling und
Gerät auseinander und führt sie nie zusammen. In der Übersicht der VM steht <i>Zwilling von</i> mit dem Gerät
(anklickbar); im Verlauf beider steht der Eintrag. Ein neues Image aktualisiert den Zwilling nicht von selbst.

<b>Gastagent – Befehle in Windows ausführen (nur Test-VMs)</b>
Wozu: in einer Test-VM unter Windows Befehle ausführen und die Ausgabe lesen – ohne Netzwerk, ohne Passwort und
ohne Bildschirm, z. B. um <i>Windows anpassen</i> zu prüfen. Das geschieht am Server mit virsh, nicht im Tool:
<tt>virsh qemu-agent-command &lt;VM&gt; '{"execute":"guest-ping"}'</tt> prüft die Verbindung, <tt>guest-exec</tt>
mit <tt>powershell.exe</tt> und <tt>"capture-output":true</tt> führt einen Befehl aus.
1.  Häkchen <i>Gastagent (nur Test-VMs)</i> bei <i>Extras → Neue virtuelle Maschine …</i> oder bei
    <i>Hardware ändern …</i> (VM ausgeschaltet). Standard ist aus. Die VM bekommt einen Kanal für den
    QEMU-Gastagent (virtio-serial); sonst ändert sich nichts – Disk, Snapshots und Identität bleiben.
2.  Gasttools in Windows über die Software-Bibliothek (Kapitel <i>Software installieren</i>): Quelle ist Fedora
    virtio-win, stabile Version (<tt>virtio-win.iso</tt>). Daraus <tt>virtio-win-guest-tools.exe</tt> laden –
    oder die beiden Pakete <tt>virtio-win-gt-x64.msi</tt> (Treiber) und <tt>qemu-ga-x86_64.msi</tt> (Ordner
    <tt>guest-agent</tt>). Typ und Parameter erkennt das Tool (Burn: <tt>/install /quiet /norestart</tt>,
    MSI: <tt>/qn /norestart</tt>). Danach bei <i>OS installieren …</i> bzw. <i>Image zurückspielen …</i>
    (<i>Danach anpassen</i>) ankreuzen oder in der VM von Hand ausführen.
    Installiert werden die virtio-Treiber (darunter VirtIO-Serial für den Kanal) und der Windows-Dienst
    „QEMU Guest Agent“ (qemu-ga); die Gasttools bringen je nach Version weitere Werkzeuge mit.
3.  Kennzeichen: in der Geräteliste <i>Gastagent</i> neben dem Zustand, im Gerätefenster im Kopf neben der
    Plakette <i>Gastagent: antwortet</i> bzw. <i>keine Antwort</i> (alle 30 Sekunden mit
    <tt>guest-ping</tt> geprüft) und in der Übersicht.
<b>Entfernen:</b> in Windows unter <i>Einstellungen → Apps</i> „Virtio-win-guest-tools“ (bzw. die Treiber und
„QEMU guest agent“) deinstallieren – oder zurück zu einem Snapshot von vorher. Danach das Häkchen bei
<i>Hardware ändern …</i> entfernen: Kanal und Controller sind dann weg.
<b>Nicht für Master-Images:</b> Mit Gastagent landen virtio-Treiber und qemu-ga im Image. Bei
<i>Disk-Image erstellen …</i>, <i>Als Master-Image markieren</i> (Image aus einer solchen VM) und
<i>OS installieren …</i> mit <i>Für Master-Image (Audit-Modus)</i> erscheint darum die Warnung
„VM mit Gastagent – virtio-Treiber und qemu-ga sind im Image. Für Master-Images ohne Gastagent arbeiten.“
<i>Trotzdem fortfahren</i> ist möglich. Master-Images in einer VM ohne Gastagent bauen.

<b>Grenzen</b>
•  Kein echtes Hersteller-BIOS: Eigenheiten echter Geräte (z. B. Einstellungen im HP- oder Lenovo-BIOS)
    lassen sich nicht nachbilden. Der Reiter <i>BIOS</i> zeigt nur das einfache BIOS der VM.
•  Windows in der VM bleibt „nicht aktiviert“. Der Windows-Schlüssel eines Geräts wird nie übernommen.
•  Ein Image aus der VM läuft auf echten Geräten nur mit Sysprep (Kapitel <i>Master-Image</i>).
    Die VM nutzt dafür nur Standard-Hardware (SATA/NVMe, Intel-Netzwerkkarte) – ausser mit <i>Gastagent</i>.
•  Die VMs laufen auf dem Server weiter, auch wenn das Tool geschlossen ist."""),

    ("Automatisierung", """<big><b>Geräte automatisch neu aufsetzen</b></big>

Mit der Automatisierung setzt das Tool ein Gerät selbst neu auf, sobald es mit dem Agent startet.

<b>Einrichten (einmal pro Gerät):</b>
1.  Gerät öffnen → Reiter <i>Automatisierung</i>.
2.  <b>Backup</b> (Option): vorher sichern – nur Benutzerdaten (schnell) oder die ganze Disk als Disk-Image.
    <i>Benutzerdaten</i> sichert immer auch <i>OneDrive (lokale Kopie)</i> mit, weil OneDrive Desktop, Dokumente
    und Bilder oft in den OneDrive-Ordner umleitet. Gesichert werden nur lokal vorhandene Dateien (nicht
    „nur online“) – OneDrive vorher auf „Alles aktuell“ bringen.
    Ist mit <i>Benutzerdaten</i> eine Partition der Zieldisk nicht lesbar (BitLocker, Windows im Ruhezustand
    oder mit Schnellstart heruntergefahren), bricht die Automatisierung ab und löscht nichts.
    BitLocker: Ist im Gerätefenster ein BitLocker-Schlüssel hinterlegt (<i>Übersicht → BitLocker-Schlüssel
    hinterlegt</i>), öffnet die Automatisierung die Partition damit nur lesend und sichert die Benutzerdaten.
    Ohne hinterlegten oder mit falschem Schlüssel: Abbruch, nichts gelöscht (Kapitel <i>Datei-Backup</i>).
3.  <b>Image zurückspielen</b>: Master-Image oder ein eigenes Image wählen, dazu die Zieldisk.
    Ist die Zieldisk kleiner: <i>Image dafür anpassen</i> anhaken (Kapitel <i>Image zurückspielen</i>).
4.  <b>Anpassen</b> (läuft immer, nur bei Master-Images): Gerätename und Windows-Schlüssel,
    auf Wunsch <i>Region Schweiz</i> und <i>Lokales Konto anlegen (kein Microsoft-/Firmenkonto)</i> (Passwort beim
    ersten Anmelden setzen). Für ein Firmenkonto (Entra ID) bzw. Microsoft-Konto das Feld leer lassen – Windows
    fragt bei der Einrichtung nach dem Konto. Die Rückfrage beim Einschalten nennt „Konto: lokal …“ bzw.
    „Konto: bei der Einrichtung wählen“.
    <i>Einstellungen des Administrators übernehmen (Master)</i> (Standard an): Desktop, Explorer-Ansicht und
    Taskleiste aus dem Audit-Modus für alle Benutzer (Kapitel <i>Master-Image</i>).
    Liste <i>Software installieren</i>: angekreuzte Programme werden beim ersten Start still installiert
    (Kapitel <i>Software installieren</i>).
    <i>Windows anpassen</i> (Häkchen) mit <i>Vorlage</i> und <i>Einstellungen …</i>: dieselben Einstellungen wie
    <i>Windows anpassen …</i> am Gerät (ohne automatische Anmeldung), nach der Software beim ersten Start; die
    Auswahl steht auch in den Vorlagen der Automatisierung (Kapitel <i>Windows anpassen</i>).
5.  <b>Ordner senden</b> (Option): unter <i>Software</i> die Einträge anhaken oder
    <i>Alle – Ordner Software auf dem Gerät wird ganz ersetzt</i> (ganzer Ordner, auch später hinzugekommene
    Einträge; der Ordner auf dem Gerät wird ganz ersetzt), <i>Test Files</i> (ganzer Ordner), Content-Projekte
    (Kapitel <i>Ordner senden</i>). Einzeln angehakte Einträge ersetzen nur sich selbst; sind alle angehakt, gilt
    das als <i>Alle</i>. Fehlt ein gewählter Eintrag auf dem NAS, steht ein Hinweis im Log; der Rest wird gesendet.
6.  <b>Abschluss</b>: Neustart, Herunterfahren oder nichts.
    Nur bei VMs: <i>Vorher Snapshot</i> (oben, Standard an) – direkt vor dem Start entsteht ein Snapshot der Disk
    (Kapitel <i>Virtuelle Maschinen</i>). Schlägt er fehl, startet die Automatisierung nicht.
7.  Schalter <i>Automatisierung</i> einschalten – oder in der Liste das Häkchen <i>Auto</i> setzen.
8.  Rückfrage prüfen: Rot steht dort, was passiert – Disk, die gelöscht wird, Image, Gerätename danach,
    Backup, bei VMs Snapshot, Software, Windows anpassen, Abschluss und ob sie sich nach 3 Tagen wieder einschaltet.
    Mit <i>Einschalten</i> bzw. <i>Löschen und neu aufsetzen</i> bestätigen. <i>Abbrechen</i> lässt alles aus.
    Fehlt noch etwas (Image, Zieldisk, NAS), erscheint statt der Rückfrage eine Meldung, was fehlt.

<b>Achtung:</b> Ist das Gerät beim Einschalten verbunden, heisst der Knopf <i>Löschen und neu aufsetzen</i>:
Nach der Bestätigung beginnt der Countdown sofort, nach 30 Sekunden wird die Zieldisk überschrieben.
Ist es nicht verbunden, heisst er <i>Einschalten</i> – gelöscht wird beim nächsten Verbinden.
Ausschalten, das Wieder-Einschalten nach 3 Tagen und der Stopp-Knopf ■ fragen nicht nach.

<b>Vorlagen</b>
•  <i>Als Vorlage speichern …</i>: Einstellungen unter einem Namen speichern (z. B. „Schulungs-PC“).
•  <i>Anwenden</i>: Vorlage bei einem anderen Gerät übernehmen. Die Zieldisk dort neu wählen.
•  <i>Löschen</i>: Geräte, die die Vorlage verwendet haben, behalten ihre Einstellungen.

<b>Ablauf am Gerät:</b>
1.  Das Gerät startet mit dem Agent (Stick oder Netzwerkstart). Zuerst wird im Hintergrund geprüft, ob das Image
    auf dem NAS liegt und (bei Master) markiert ist – in der Liste steht kurz <i>Image auf dem NAS wird geprüft …</i>.
    Antwortet das NAS nicht, wartet die Automatisierung; das Fenster bleibt bedienbar.
2.  30 Sekunden Countdown – am Gerät bricht <b>Esc</b> ab, im Tool <i>Abbrechen</i>.
    Reisst die Verbindung zum Gerät im Countdown ab, startet nichts (gilt als abgebrochen).
3.  Backup (wenn gewählt), Image zurückspielen, anpassen, Ordner senden.
4.  Abschluss. Bei Neustart den Agent-Stick erst abziehen, wenn der Bildschirm dunkel wird – sonst
    startet wieder der Agent. Mit Stick einfacher: Abschluss <i>Herunterfahren</i>, dann Stick abziehen.
5.  Danach schaltet sich die Automatisierung aus und nach 3 Tagen wieder ein.
    Das lässt sich mit dem Häkchen <i>Nach 3 Tagen wieder einschalten</i> abschalten.

<b>Gut zu wissen:</b>
•  Steckt eine andere Disk im Gerät, bricht das Tool ab. Es wird nichts gelöscht.
•  Bei einem Fehler steht das in der Liste (rot), im Gerätefenster und am Bildschirm des Geräts.
    Für einen neuen Versuch das Gerät neu starten.
•  Als Fehler gilt auch, wenn das Anpassen nicht gelingt: Master-Image ohne Sysprep, kein Windows gefunden
    oder Fehler beim Schreiben von Name und Windows-Schlüssel. Dann gibt es keinen Abschluss (kein Neustart),
    und die Automatisierung bleibt eingeschaltet.
•  Wird nach einem Fehler noch <i>Abbrechen</i> geklickt, bleibt die eigentliche Ursache im Verlauf stehen.
•  Es laufen höchstens 2 Geräte gleichzeitig (ändern: <i>Datei →Einstellungen …</i>). Die anderen warten.
•  Alles anhalten: oben über der Geräteliste der Stopp-Knopf ■. Pausiert ist er rot. Nochmals klicken = weiter."""),

    ("Ordner senden", """<big><b>Ordner an ein Gerät senden</b></big>

Legt Ordner vom NAS auf den Desktop eines Geräts – für alle Benutzer.

<b>Wo die Ordner liegen:</b> auf dem NAS im Ordner <i>Verteilen</i>:
•  <i>Software</i>: jeder Unterordner und jede einzelne Datei darin ist ein eigener Eintrag zum Anhaken
    (Ordner zuerst, alphabetisch). Ziel auf dem Desktop: <i>Software\\&lt;Eintrag&gt;</i>.
•  <i>Test Files</i>: wird immer ganz gesendet.
•  <i>Content</i>: darin liegen Projekte. Gesendet werden nur die gewählten Projekte.
Die Inhalte lassen sich im Reiter <i>NAS-Dateien</i> ändern. <i>Verteilen\\Software</i> ist ein Werkzeug-Ordner
für Geräte unterwegs – Programme zum stillen Installieren kommen aus der Software-Bibliothek
(Kapitel <i>Software installieren</i>).

<b>Ablauf:</b>
1.  Gerät mit dem Agent starten.
2.  Rechtsklick auf das Gerät → <i>Ordner senden</i> → <i>Software …</i>, <i>Test Files</i> oder <i>Content …</i>
    (im Gerätefenster <i>Aktionen ▾</i> → <i>Ordner senden …</i> bzw. <i>Ordner senden mit Vorlage</i>).
3.  Bei Software und Content die Einträge anhaken und auf <i>Senden</i> klicken. Die Einträge werden im
    Hintergrund vom NAS gelesen (bis dahin „wird gelesen …“); ist der Ordner <i>Verteilen</i> nicht nutzbar
    (NAS weg oder schreibgeschützt), erscheint eine Meldung. Das Häkchen
    <i>Alle – Ordner Software auf dem Gerät wird ganz ersetzt</i> sendet den ganzen Ordner <i>Software</i>.
    <i>Test Files</i> wird ohne Auswahl gleich gesendet.

<b>Software: Alle oder einzelne Einträge</b>
•  <i>Alle</i>: Der Ordner <i>Software</i> auf dem Desktop wird <b>ganz ersetzt</b> – alter Inhalt weg, danach
    genau der Stand vom NAS. Was auf dem NAS gelöscht wurde, verschwindet auch auf dem Gerät. Im Log und Verlauf
    steht „Software: alle (Ordner ersetzt)“.
•  Einzelne Einträge: Nur diese werden ersetzt, andere Inhalte unter <i>Software</i> auf dem Desktop bleiben.
    Im Log und Verlauf stehen die Namen der Einträge.
•  Sind alle Einträge einzeln angehakt, gilt das als <i>Alle</i> (ein Hinweis unter dem Häkchen nennt das).
•  Dasselbe gilt in der Automatisierung (Kapitel <i>Automatisierung</i>); alte Einstellungen und Vorlagen mit
    „Software“ gelten als <i>Alle</i>.

<b>Gut zu wissen:</b>
•  Gibt es einen gewählten Eintrag schon auf dem Desktop, wird er ersetzt. Andere Einträge unter
    <i>Content</i> bleiben, unter <i>Software</i> ebenso – ausser bei <i>Alle</i>.
•  Bricht etwas ab, bleibt der alte Stand.
•  Einzelne Dateien aus <i>Software</i> brauchen einen aktuellen Agent-Stick bzw. Netzwerkstart; ein älterer
    meldet „Agent zu alt“. Ordner lassen sich auch mit einem älteren senden.
•  Windows muss ganz heruntergefahren sein (Shift-Taste gedrückt halten + „Herunterfahren“)."""),

    ("Windows anpassen", """<big><b>Windows anpassen</b></big>

Stellt an einem Gerät mit Windows per Häkchen Einstellungen um – zum Beispiel Store-Apps entfernen,
Windows Update aus, Energie für Dauerbetrieb, automatische Anmeldung. Windows setzt die Einstellungen
beim <b>nächsten Start selbst</b> um. Geht nach einer Installation oder jederzeit.

<b>Ablauf:</b>
1.  Gerät mit dem Agent starten (Agent-Stick oder Netzwerkstart). Windows muss ganz heruntergefahren sein.
2.  Rechtsklick auf das Gerät → <i>Windows anpassen …</i> (auch <i>Gerät → Windows anpassen …</i> oder
    im Gerätefenster <i>Aktionen ▾</i> → <i>Windows anpassen …</i>).
3.  Oben eine <b>Vorlage</b> wählen oder die Häkchen einzeln setzen.
4.  Auf <i>Senden</i> klicken. Der Auftrag steht in der Auftragsliste, der Verlauf des Geräts nennt die Auswahl.
5.  Ist der Auftrag fertig, fragt das Tool „Jetzt in Windows neu starten?“: <i>Neustart in Windows</i> oder
    <i>Später</i> (später über den Knopf <i>Neustart in Windows</i>). Beim Start von Windows werden die
    Einstellungen umgesetzt.

<b>Vorlagen</b> (setzen die Häkchen; danach lässt sich jedes Häkchen ändern – dann steht
„Vorlage: Player (geändert)“):
•  <b>Player</b>: alles an ausser <i>Kamera</i>, <i>Druckwarteschlange</i> und der Gruppe <i>Windows-Programme</i>,
    mit automatischer Anmeldung.
•  <b>Laptop</b>: Store-Apps ausser <i>Kamera</i> und <i>Microsoft Store</i> (auch Kurznotizen, Audiorecorder,
    Schnellhilfe), Nachlauf, Wiederinstallation sperren, Cortana aus; Updates bleiben; Betrieb nur Schnellstart,
    Tipps und Einrastfunktion aus; Datenschutz und Explorer alles (mit Startmenü); Dienste nur Xbox-Dienste und
    Remote-Registrierung; keine automatische Anmeldung.
•  <b>Clean</b>: Windows 11 ohne Werbung – alle Häkchen unter <i>Apps</i> ausser <i>Kamera</i> und
    <i>Microsoft Store</i> (beide bleiben installiert, lassen sich aber dazu wählen), <i>Startmenü: Werbe-Kacheln
    entfernen</i>, Tipps aus, <i>Sperrbildschirm aus</i> (dort zeigt Windows Spotlight Werbung und Tipps),
    Telemetrie minimal, Werbe-ID, Fehlerberichte und Bing-Suche aus. Updates, Energie,
    Explorer-Ansicht, Dienste, Anmeldung und die <i>Windows-Programme</i> bleiben, wie sie sind.
    Eine vor diesem Update gespeicherte, unveränderte Clean-Auswahl gilt weiter als „Clean“ und schaltet
    den Sperrbildschirm ebenfalls aus.
•  <b>Keine</b>: alle Häkchen weg.

<b>Die Einstellungen:</b>
•  <b>Apps</b>: Store-Apps entfernen (Xbox, Bing (Wetter, News, Bing Search …), Filme &amp; TV, Solitaire,
    Kontakte, Smartphone-Link, Kamera, Office/Office-Hub, 3D-Viewer/Paint 3D/Mixed Reality, Feedback-Hub/Tipps/Hilfe,
    Microsoft Store, Outlook (neu)/Mail und Kalender, Teams, Clipchamp, Audiorecorder, Kurznotizen, To Do, Journal,
    Karten, Uhr (Wecker), Family, Schnellhilfe, Power Automate, Dev Home, Copilot, Widgets, Werbe-Apps (WhatsApp,
    LinkedIn, Spotify …)) – für alle Benutzer und auch für später angelegte Konten. Rechner, Editor, Paint, Fotos,
    Snipping Tool, Terminal, Medienwiedergabe und Codecs bleiben hier immer (nur die Gruppe <i>Windows-Programme</i>
    entfernt sie). Dazu: Später nachgeladene Apps nochmals entfernen (nach der Anmeldung), Wiederinstallation von
    Werbe-Apps sperren, OneDrive entfernen, Cortana aus.
•  <b>Windows-Programme</b> (Standard aus, in <b>keiner</b> Vorlage – nur gezielt anhaken): Rechner, Editor, Paint,
    Fotos, Snipping Tool, Terminal, Medienwiedergabe (Groove-Musik), Medien-Erweiterungen (HEVC, HEIF, WebP, VP9,
    AV1, RAW … – Achtung: andere Programme brauchen sie u. U., danach lassen sich z. B. HEIC-Fotos nicht mehr
    öffnen), WordPad, Schrittaufzeichnung, Windows Media Player (klassisch), Internet Explorer 11 (danach geht auch
    der IE-Modus in Edge nicht mehr), Math-Eingabe (Math Recognizer). Die letzten fünf sind Windows-Funktionen; gibt
    es eine nicht (z. B. WordPad ab Windows 11 24H2), steht „nicht vorhanden“ im Protokoll. Manche wirken erst nach
    einem Neustart. <b>Nie entfernt</b> werden Edge, Einstellungen, Suche, Windows-Sicherheit, App-Installer,
    Treiber-Apps (NVIDIA, Realtek, Intel, AMD, Dolby …) und Bausteine, die andere Apps brauchen.
•  <b>Updates</b>: Windows Update aus, keine Treiber über Windows Update, keine automatischen App-Updates.
•  <b>Betrieb</b>: Energieplan Höchstleistung, Bildschirm und Standby nie ausschalten, Ruhezustand aus,
    Schnellstart aus, Sperrbildschirm aus, Tipps, Vorschläge und Benachrichtigungen aus, Einrastfunktion und
    Anschlagverzögerung aus. <i>Sperrbildschirm aus</i> setzt die Richtlinie „Sperrbildschirm nicht anzeigen“
    schon beim Senden (wirkt ab dem ersten Start); laut Microsoft bei Pro, Enterprise und Education, nicht bei
    Home (dann Hinweis im Log des Auftrags und im Protokoll).
    <i>Laufwerksbuchstaben zuordnen</i>: im Feld darunter je Zeile Bezeichnung=Buchstabe, z. B. Content=D
    (Buchstaben D–Z, jeder nur einmal). Das Volume mit genau dieser Bezeichnung erhält den Buchstaben – nützlich
    nach einem Image mit älterer Partitionierung. Belegt ein anderes Volume (USB-Stick, DVD) den Buchstaben, erhält
    es den nächsten freien; eine verwaiste Reservierung in der Registrierung wird entfernt. Kein oder mehrere
    Volumes mit der Bezeichnung → Hinweis im Protokoll, nichts geändert.
•  <b>Datenschutz</b>: Telemetrie minimal (bei Windows Pro wirkt das wie „Erforderliche Diagnosedaten“),
    Werbe-ID aus, Standort aus, Fehlerberichte aus, Bing-Suche im Startmenü aus.
•  <b>Explorer und Desktop</b>: Dateiendungen anzeigen, versteckte Dateien anzeigen, Explorer öffnet
    „Dieser PC“, Symbole „Dieser PC“ und „Netzwerk“ auf dem Desktop, Suchfeld und Taskansicht aus der Taskleiste,
    Startmenü: Werbe-Kacheln entfernen (Windows 11).
•  <b>Dienste</b>: Windows Search, Xbox-Dienste, SysMain, Remote-Registrierung, Druckwarteschlange – je Häkchen
    gestoppt und auf „Deaktiviert“ gestellt.
•  <b>Anmeldung</b>: <i>Automatische Anmeldung</i> mit Benutzername und Passwort. Ohne beide Angaben lässt sich
    nicht senden. Das Konto muss auf dem Gerät schon vorhanden sein, sonst wird nichts gesetzt (Eintrag im
    Protokoll).
Einstellungen für Benutzer gelten für alle vorhandenen Konten und für neue Konten.

<b>Startmenü von Windows 11 – warum Werbe-Kacheln trotz entfernter Apps:</b> WhatsApp, LinkedIn, Clipchamp,
Adobe Express, Spotify &amp; Co. sind im Startmenü oft nur <b>Platzhalter</b>: Die App ist noch gar nicht
installiert, Windows lädt sie erst beim Klick oder später im Hintergrund. Darum hilft Entfernen allein nicht.
•  <i>Startmenü: Werbe-Kacheln entfernen (Windows 11)</i> ersetzt die angehefteten Kacheln durch Edge, Explorer,
    Einstellungen, Rechner, Editor, Fotos, Paint, Snipping Tool und Terminal (fehlt eine davon, erscheint ihre
    Kachel erst nach der Installation). Wirkt bei der nächsten Anmeldung, auch bei Windows Pro. Ab Windows 11 24H2
    (mit dem Update KB5062660) über die Gruppenrichtlinie „Configure Start Pins“; die Liste liegt in
    <tt>C:\\ProgramData\\Okula\\StartPins.json</tt> und muss dort bleiben. Windows setzt sie nur einmal, danach
    lässt sich wieder selbst anheften. Gilt für neue Konten und – einmalig zurückgesetzt – für bestehende; eigene
    Anheftungen der Benutzer gehen dabei verloren: Bei bestehenden Konten hat die gespeicherte Startmenü-Datei
    <tt>start2.bin</tt> Vorrang, darum wird sie je Konto in <tt>start2.bin.okula-&lt;Datum&gt;</tt> umbenannt
    (Sicherung, nicht gelöscht). Das erledigt der Agent schon <b>beim Senden</b>, solange Windows aus ist –
    zusammen mit der Richtlinie und der Liste; so stimmt das Startmenü schon bei der ersten Anmeldung. Das Log des
    Auftrags nennt die Anzahl der Konten („Vor dem Windows-Start gesetzt: …“), das Protokoll am Gerät „Startmenü
    schon beim Senden vor dem Windows-Start zurückgesetzt“. Klappt das beim Senden nicht (Hinweis im Log des
    Auftrags), setzt das Startskript Richtlinie und Startmenü beim Start wie früher; ein dann schon angemeldetes
    Konto behält sein Startmenü (Hinweis im Protokoll) – der Nachlauf holt es einmalig nach, wenn der Benutzer dann
    abgemeldet ist, sonst greift es erst nach einem erneuten Lauf. Ältere Windows 11 nehmen die Liste nur über eine
    Geräteverwaltung an – klappt das nicht, steht „Windows 11 vor 24H2: Startmenü nur mit Geräteverwaltung“ als
    FEHLER im Protokoll. Windows 10: ohne Wirkung.
    <b>Greift evtl. nicht auf frisch installierten Geräten:</b> Microsoft schaltet die Gruppenrichtlinie
    „Configure Start Pins“ stufenweise frei (Update KB5062660). Auf einem neu installierten Windows 11 Pro blieb
    trotz gesetzter Richtlinie das Standard-Startmenü (Outlook, Store, Xbox …), auf einem länger betriebenen
    Gerät wirkte sie. Darum steht die Zeile im Protokoll als „Hinweis“ statt „ok“ („Wirkung nicht sicher“), und
    das Log des Auftrags nennt es ebenso – dann die Kacheln von Hand lösen bzw. anheften. Sicher wirkt laut
    Microsoft ein <b>Bereitstellungspaket</b> (<tt>StartPins.ppkg</tt>, Einstellung
    Policies/Start/ConfigureStartPins): Liegt es dem Tool bei, installiert das Skript es zusätzlich (Protokoll
    „Bereitstellungspaket StartPins.ppkg installiert“, dann „ok“). Erzeugen lässt es sich nur unter Windows mit
    Windows Configuration Designer; die Vorlage liegt im Tool unter <tt>assets/startpins/customizations.xml</tt>.
    <b>Werbe-Platzhalter trotz Richtlinie:</b> Microsoft heftet zusätzlich Apps an, die es selbst auswählt und
    nachliefert (z. B. WhatsApp, LinkedIn, Adobe Express). Abschalten lässt sich das laut Microsoft nur bei
    Windows Enterprise und Education (Richtlinie „Microsoft-Benutzererfahrungen deaktivieren“ über
    <i>Wiederinstallation von Werbe-Apps sperren</i>). Bei Pro und Home gibt es dafür keinen belegten Weg – die
    Kacheln von Hand entfernen (Rechtsklick auf die Kachel → „Von Start lösen“); die Richtlinie setzt die Liste
    nur einmal und überschreibt das danach nicht. Log des Auftrags und Protokoll nennen das mit der Edition –
    im Protokoll nur, solange das Bereitstellungspaket nicht gewirkt hat (mit Paket blieben im Test nur die
    Okula-Kacheln).
•  <i>Widgets</i> entfernt die App und setzt zusätzlich die Richtlinie „Widgets zulassen“ auf aus – damit
    verschwindet auch das Wetter aus der Taskleiste, selbst wenn Windows das Paket behält. Die Richtlinie setzt
    der Agent schon beim Senden (kein Wetter bei der ersten Anmeldung), das Startskript nochmals.
•  <i>Später nachgeladene Apps nochmals entfernen (nach der Anmeldung)</i> legt eine geplante Aufgabe an: 30 min
    nach der ersten Anmeldung werden die gewählten Store-Apps ein zweites Mal entfernt, danach löscht sich die
    Aufgabe selbst (Protokoll wie unten, Abschnitt „Nachlauf“). Ist beim Anlegen schon jemand angemeldet, läuft
    sie zusätzlich einmalig 30 min später.
•  <i>Wiederinstallation von Werbe-Apps sperren</i>: Die Richtlinie „Microsoft-Benutzererfahrungen
    deaktivieren“ setzt der Agent schon beim Senden; sie wirkt laut Microsoft nur bei Windows Enterprise und
    Education – dort bleiben ab der ersten Anmeldung auch die Werbe-Platzhalter im Startmenü weg. Bei Pro und Home
    wirken nur die Werte für die stille App-Installation (alle Benutzer) und der Nachlauf; die Platzhalter bleiben
    evtl. (siehe oben). Log des Auftrags und Protokoll nennen die Edition; bei Pro und Home steht die Zeile im
    Protokoll darum als „Hinweis“ statt „ok“ – ebenso <i>Sperrbildschirm aus</i> bei Windows Home. Ausnahme: Ist
    auch <i>Startmenü: Werbe-Kacheln entfernen (Windows 11)</i> gewählt und das Bereitstellungspaket dabei (oder
    schon installiert), steht „ok“ – ob das Paket wirkt, meldet die Zeile zum Startmenü.
•  <i>OneDrive entfernen</i>: Meldet die Deinstallation einen Rückgabewert ungleich 0, prüft das Skript, ob
    OneDrive noch installiert ist. Ist es weg, bleibt die Zeile „ok“ (Rückgabewert ohne Folgen); ist es noch
    da, steht „Hinweis: OneDrive ist noch installiert …“ – dann in den Einstellungen unter Apps von Hand
    deinstallieren.

<b>Passwort:</b> Das Passwort der automatischen Anmeldung liegt danach – wie bei Windows üblich – im
<b>Klartext in der Registrierung</b> (Winlogon). Bis zum nächsten Start steht es im Startskript auf der Disk;
das Skript löscht sich beim Start als Erstes. Im Protokoll, im Log des Auftrags und im Verlauf steht es nie.

<b>Protokoll am Gerät:</b> <tt>C:\\Windows\\Temp\\okula-windows-anpassen.log</tt> – je Einstellung „ok“,
„Hinweis“ (gelaufen, Wirkung aber nicht sicher) oder „FEHLER“ mit Grund; die letzte Zeile zählt alle drei. Ein
Fehler hält die übrigen Einstellungen nicht auf. Lässt sich ein Benutzerprofil nach dem Ändern nicht mehr
entladen, steht das als FEHLER bei der betreffenden Einstellung. Bei der Direktinstallation beginnt die Datei mit Zeilen der
Setup-Umgebung; beim ersten Start gleicht das Skript deren Datum an („2026-11-25 08:28:45“) und speichert die
Datei als UTF-8 mit BOM – so zeigen auch Windows PowerShell und ältere Editoren die Umlaute richtig. Beim Entfernen von Apps stehen die
entfernten Pakete immer in der Zeile, auch wenn es daneben einen Fehler gibt („…, … entfernt; Fehler: …“).
Vorinstallierte Pakete, die Windows schon mit der App entfernt hat, gelten nicht als Fehler. Ein leerer Ordner
des Startskripts, den Windows gerade verwendet, bleibt stehen (Hinweis, kein Fehler). Beim Aufräumen werden auch
Einträge früherer Okula-Startskripte aus der Registrierung entfernt, deren Skript nicht mehr vorhanden ist
(gilt ebenso für <i>Software installieren</i>); klappt das nicht, steht ein Hinweis im Protokoll.

<b>Vor dem Windows-Start:</b> Windows wartet bei der Anmeldung nicht auf das Startskript – die Anmeldung kann
schon erscheinen, während das Skript noch läuft. Was beim ersten Start bzw. bei der ersten Anmeldung schon
stimmen muss (Startmenü, Widgets-Richtlinie, Sperrbildschirm, Richtlinie „Microsoft-Benutzererfahrungen
deaktivieren“), schreibt der Agent darum gleich beim Senden in das ausgeschaltete Windows; das Log des
Auftrags nennt es („Vor dem Windows-Start gesetzt: …“). Klappt das nicht (z. B. Windows nicht ganz
heruntergefahren, Agent zu alt), steht dort ein Hinweis – das Startskript setzt es dann beim Start, und Startmenü,
Wetter und Sperrbildschirm greifen evtl. erst nach einem weiteren Neustart. Die übrigen Einstellungen gelten,
sobald das Skript gelaufen ist, sicher ab dem nächsten Start.
Laufen <i>Windows anpassen</i> und <i>Software installieren</i> beim selben Start gleichzeitig, räumen sie
nacheinander auf (Sperre); was das andere Skript schon aufgeräumt hat, gilt nicht als Fehler.

<b>Beim Aufsetzen mitgeben:</b> Dieselbe Auswahl gibt es als Häkchen <i>Windows anpassen</i> mit
<i>Vorlage</i> und <i>Einstellungen …</i> (öffnet diesen Dialog, Knopf <i>Übernehmen</i>) in
<i>OS installieren …</i> (Kapitel <i>Windows / Linux installieren</i>), in <i>Image zurückspielen</i> unter
<i>Danach anpassen</i> (Kapitel <i>Image zurückspielen</i>) und im Reiter <i>Automatisierung</i>, auch in deren
Vorlagen (Kapitel <i>Automatisierung</i>). So ist eine neue Maschine in einem Durchgang fertig, ohne das Gerät
danach nochmals in den Agent zu starten.
•  Ohne automatische Anmeldung: Das Passwort wird beim Aufsetzen weder mitgegeben noch gespeichert – dafür
    danach <i>Windows anpassen …</i> am Gerät.
•  Reihenfolge immer: zuerst die Software, dann <i>Windows anpassen</i>.
•  Nicht bei <i>Für Master-Image (Audit-Modus)</i> – beim Ausrollen des Masters mitgeben.
•  Der Verlauf des Geräts nennt die Auswahl („Windows anpassen (Vorlage Clean: …) – wird … umgesetzt“).

<b>Gut zu wissen:</b>
•  Das Startskript läuft genau einmal und entfernt sich danach vollständig. Eine vorhandene lokale
    Gruppenrichtlinie bleibt erhalten.
•  Erneut senden vor dem nächsten Start ersetzt die noch nicht umgesetzte Auswahl.
•  Programme dazu: <i>Software installieren …</i> am selben Gerät (Kapitel <i>Software installieren</i>) –
    beide Startskripte laufen beim nächsten Start.
•  Meldung „Ruhezustand bzw. Schnellstart“: Windows starten und mit Shift + „Herunterfahren“ ganz
    herunterfahren, dann erneut senden.
•  Kein Windows auf der Disk (oder BitLocker): Es wird nichts gesendet.
•  Frisch zurückgespieltes Master-Image (Ersteinrichtung steht noch aus): Die Einstellungen greifen erst nach
    der Ersteinrichtung bei einem Windows-Start.
•  Die automatische Anmeldung kann erst beim zweiten Start greifen, wenn sich Windows beim ersten Start schon
    vor dem Ende des Skripts anmeldet (siehe „Vor dem Windows-Start“).
•  Rückgängig macht das Tool nichts: Apps lassen sich aus dem Microsoft Store neu installieren, Einstellungen
    in Windows zurückstellen.
•  Neuer Agent nötig: Agent-Stick bzw. Netzwerkstart nach dem Update neu erstellen (sonst „Agent zu alt“)."""),

    ("Software installieren", """<big><b>Software installieren</b></big>

Programme aus der <b>Software-Bibliothek</b> des Tools werden auf dem Gerät <b>still und ohne Klicks</b>
installiert – beim ersten bzw. nächsten Windows-Start, als SYSTEM. Die Liste <i>Software installieren</i> (Häkchen,
Suchfeld, Spalten Programm, Version, Grösse, Status, darunter die Gesamtgrösse) zeigt nur die Bibliothek und steht
an vier Stellen:
•  <b>An einem Gerät mit Windows</b>: Rechtsklick auf das Gerät → <i>Software installieren …</i> (auch
    <i>Gerät → Software installieren …</i> oder im Gerätefenster <i>Aktionen ▾</i> → <i>Software installieren …</i>) –
    für ein Windows, das schon läuft (Abschnitt <i>An einem Gerät mit Windows</i>).
•  <i>OS installieren …</i> (Windows) – auch mit <i>Für Master-Image (Audit-Modus)</i>: dann wird im Audit-Modus
    installiert, die Programme landen im Master-Image (Kapitel <i>Windows / Linux installieren</i>).
•  <i>Image zurückspielen …</i> unter <i>Danach anpassen</i> (Kapitel <i>Image zurückspielen</i>).
•  Reiter <i>Automatisierung</i>, Schritt <b>Anpassen</b> – die Auswahl wird mit den übrigen Einstellungen und in
    Vorlagen gespeichert (Kapitel <i>Automatisierung</i>).

<b>An einem Gerät mit Windows</b>
Gleich aufgebaut wie <i>Windows anpassen</i>: Windows ist schon eingerichtet, die Programme kommen dazu.
1.  Gerät mit dem Agent starten (Agent-Stick oder Netzwerkstart). Windows muss ganz heruntergefahren sein.
2.  Rechtsklick auf das Gerät → <i>Software installieren …</i>
3.  Programme ankreuzen. Wählbar ist nur, was <b>bereit</b> oder <b>nur kopieren</b> ist; „Parameter fehlt“
    und „nur von Hand“ sind ausgegraut, der Grund steht in der Liste (Maus über der Zeile).
4.  Auf <i>Senden</i> klicken. Der Agent legt die Installer und das Startskript ab; der Auftrag steht in der
    Auftragsliste, der Verlauf des Geräts z. B. „Software installieren (VLC media player 3.0.24, …) – wird beim
    nächsten Start installiert“.
5.  Ist der Auftrag fertig, fragt das Tool „Jetzt in Windows neu starten?“: <i>Neustart in Windows</i> oder
    <i>Später</i>. Beim Start von Windows wird installiert, Protokoll wie unten.
Kein Windows auf der Disk (oder BitLocker): Es wird nichts gesendet. Steht noch ein <i>Windows anpassen</i>
aus, bleibt es: Beim nächsten Start laufen beide, das zuletzt laufende Startskript räumt auf.

<b>Die Software-Bibliothek</b> (<i>Extras → Software-Bibliothek …</i>)
Oben wird geladen, darunter steht direkt die Liste mit Programm, Info, Version, Hersteller, Typ, Parameter,
Rückgabewerte, Status und Grösse (Suchfeld oben rechts – sucht auch im Text der Info). Unter der Liste stehen Typ,
Hersteller, Installer und Status des markierten Eintrags, bei „Parameter fehlt“ zusätzlich <b>Was tun</b>.
•  <b>Info</b>: freier Text für die Techniker, z. B. „Lizenz im Tresor“, „nur für Lenovo-Modelle“ oder „vor Office
    installieren“ (höchstens 2000 Zeichen). Die Spalte zeigt die erste Zeile („…“ = es folgen weitere), der ganze
    Text steht im Tooltip der Zeile (Maus über der Zeile). Die Info liegt beim Eintrag auf dem NAS und gilt damit
    für alle Tool-Rechner; <i>Neu erkennen</i> lässt sie stehen, eine neue Version des Programms übernimmt sie.
    In <i>Software installieren</i> steht die Info im Tooltip der Zeile.
•  <i>Ins Tool laden …</i>: einen Installer wählen (<tt>.exe</tt>, <tt>.msi</tt>, <tt>.msp</tt>, <tt>.msu</tt>,
    <tt>.msix</tt>, <tt>.appx</tt>, <tt>.msixbundle</tt>, <tt>.appxbundle</tt>) – von der Server-Disk, einem
    USB-Datenträger oder dem NAS (auch aus <i>Verteilen\\Software</i>). Er wird in die Bibliothek kopiert.
•  <i>Ordner laden …</i>: für Installer, die ihre Dateien daneben brauchen (z. B. <tt>YSUSB_V213_Win</tt> mit
    <tt>setup.exe</tt>). Der ganze Ordner wird kopiert und kommt mit aufs Gerät. Liegen mehrere Installer im
    Ordner, fragt das Tool, welcher es ist. So kommt auch Office in die Bibliothek (Abschnitt
    <i>Office (Microsoft 365 Apps)</i>).
•  Oder Dateien und Ordner aus dem Dateimanager ins Fenster ziehen.
•  Ein Balken zeigt das Kopieren; <i>Abbrechen</i> lässt nichts Halbes in der Bibliothek zurück.
•  Danach erkennt das Tool den Installer-Typ und trägt Parameter, Rückgabewerte, Programmname, Version und
    Hersteller ein (Abschnitt <i>Erkannte Installer-Typen</i>). Liegt derselbe Inhalt schon in der Bibliothek
    (gleiche SHA-256-Prüfsumme), wird nichts doppelt abgelegt – die Meldung nennt den Eintrag.
•  Sammelordner mit vielen kleinen Werkzeugen (z. B. „System Tools“): als Ordner laden, Art <i>Nur kopieren</i> –
    der Ordner landet auf dem Desktop für alle Benutzer unter <i>Software</i>, installiert wird nichts.
•  <i>Neu erkennen</i> (Knopf unter der Liste oder Rechtsklick auf die Zeile): Erkennung erneut auf den Installer
    anwenden – z. B. für Einträge, die vor einer neueren Version des Tools geladen wurden. Wurden Angaben von Hand
    geändert, fragt das Tool vorher, ob sie überschrieben werden sollen.
•  <i>Löschen</i> (oder Taste Entf): Eintrag mit allen Dateien nach Rückfrage entfernen.
•  Während ein Auftrag ein Programm überträgt (Software installieren, Image zurückspielen oder OS installieren mit
    Software, Automatisierung), lässt es sich nicht löschen, neu erkennen oder ändern (Name, Version, Parameter,
    Installer) – auch nicht im Reiter <i>NAS-Dateien</i>. Es erscheint die Meldung „… wird gerade von ‚Auftrag‘ auf
    ‚Gerät‘ verwendet – erst nach Ende löschen oder ändern“. Die <i>Info</i> lässt sich trotzdem ändern.
Läuft das Demo-Gerät, zeigt das Fenster die Bibliothek im Demo-Speicher (Kapitel <i>Demo-Gerät</i>).

<b>Status</b>
•  <b>bereit</b>: Installer-Typ erkannt bzw. Parameter hinterlegt – lässt sich ankreuzen.
•  <b>Parameter fehlt</b>: Typ unbekannt oder ohne sicheren stillen Weg (oder bei einem Ordner kein Installer
    gewählt) – nicht wählbar. Unter der Liste steht, was zu tun ist.
•  <b>nur von Hand</b>: lässt sich nicht still installieren (z. B. Programme, die nur für den angemeldeten Benutzer
    installieren) – nicht wählbar.
•  <b>nur kopieren</b>: Ordner auf den Desktop (siehe oben).

<b>Erkannte Installer-Typen</b> (ohne die Datei auszuführen – das Tool liest nur)
•  MSI: <tt>msiexec /i … /qn /norestart</tt>, Name, Version und Hersteller aus der MSI-Datei
•  MSP (Patch): <tt>msiexec /p … /qn /norestart</tt> · MSU (Windows-Update): <tt>wusa.exe … /quiet
    /norestart</tt>, Rückgabewert 2359302 = schon installiert
•  MSIX/APPX und Bündel: für alle Benutzer bereitgestellt (<tt>Add-AppxProvisionedPackage -SkipLicense</tt>);
    nötige Frameworks (z. B. VCLibs) als eigene Einträge davor wählen
•  NSIS: <tt>/S</tt> · electron-builder (NSIS): <tt>/S /allusers</tt> – für alle Benutzer statt nur für SYSTEM
•  Inno Setup: <tt>/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-</tt>
•  InstallShield (MSI): <tt>/s /v"/qn /norestart"</tt>
•  WiX Burn: <tt>/quiet /norestart</tt> · Microsoft-Bootstrapper (VC++ Redistributable, .NET-Runtime):
    <tt>/install /quiet /norestart</tt>, Rückgabewert 1638 = neuere Version schon da
•  virtio-win-Gasttools (<tt>virtio-win-guest-tools.exe</tt>, Burn-Paket von Red Hat, nur für Test-VMs mit
    Gastagent – Kapitel <i>Virtuelle Maschinen</i>): <tt>/install /quiet /norestart</tt>
•  Qt Installer Framework ab 4.0 (z. B. Luminex Araneo): <tt>install --root "&lt;Zielordner&gt;"
    --accept-licenses --accept-messages --default-answer --confirm-command</tt>, Zielordner aus dem Installer
    (<tt>C:\\Program Files\\…</tt>)
•  Advanced Installer: <tt>/exenoui /qn /norestart</tt> · InstallAware: <tt>/s</tt> · Wise: <tt>/s</tt>
•  InstallBuilder (BitRock/VMware, z. B. Barco Event Master Toolset): <tt>--mode unattended
    --unattendedmodeui none</tt>
•  Nur erkannt, Parameter fehlt (mit Hinweis): InstallShield mit InstallScript (Antwortdatei nötig), Qt Installer
    Framework vor 4.0, Setup Factory, Clickteam Install Creator, Smart Install Maker, Actual Installer,
    CreateInstall, Ghost Installer, selbstentpackende Archive (IExpress, 7-Zip-SFX, WinRAR-SFX)
•  Squirrel: nur von Hand
•  Office (Microsoft 365 Apps): <tt>setup.exe</tt> des Office Deployment Tool – Typ „Office“, sofort bereit,
    Parameter erzeugt das Tool je Auftrag (Abschnitt <i>Office (Microsoft 365 Apps)</i>)
Name, Version und Hersteller kommen aus der Versionsinfo des Installers, aus der MSI-Datei, aus den Angaben des
Qt Installer Framework bzw. des App-Pakets, sonst aus dem Dateinamen (ohne „Setup“, „Installer“).

<b>Parameter fehlt – was tun</b>
1.  Eintrag markieren: unter der Liste stehen der erkannte Typ und <i>Was tun</i>.
2.  Bei einem bekannten Typ den genannten Parameter prüfen, sonst in der Herstellerdoku nach „silent install“
    bzw. „unattended“ suchen.
3.  An einer VM testen (Installer mit den Parametern in einer Eingabeaufforderung als Administrator starten – es
    darf kein Fenster erscheinen), dann die Parameter in der Liste eintragen.
4.  Selbstentpackende Archive mit 7-Zip öffnen: liegt darin ein bekannter Installer, den entpackten Ordner mit
    <i>Ordner laden …</i> laden.

<b>Parameter hinterlegen</b>
1.  <i>Extras → Software-Bibliothek …</i> öffnen.
2.  Zeile markieren und in die Zelle <i>Programm</i>, <i>Info</i>, <i>Version</i>, <i>Hersteller</i>,
    <i>Parameter</i> oder <i>Rückgabewerte</i> klicken, Wert eintragen, Enter – gespeichert wird sofort.
    <i>Parameter</i> sind die Angaben für die stille Installation (z. B. <tt>/S</tt>), <i>Rückgabewerte</i> die Werte
    für „erfolgreich“ (Standard „0, 3010“; 3010 = Neustart nötig). Grosse Werte wie 3221225477 (0xC0000005) werden
    so gespeichert, wie Windows sie meldet (-1073741819). Eine mehrzeilige <i>Info</i> lässt sich in der
    Zeile nicht bearbeiten: Doppelklick auf die Zelle öffnet <i>Bearbeiten …</i> auf dem Reiter <i>Info</i>.
3.  <i>Bearbeiten …</i> hat zwei Reiter: <i>Angaben</i> mit Programm, Version, Hersteller, <i>Art</i> (still
    installieren, nur kopieren, nur von Hand), bei Ordnern dem <i>Installer</i>, Parameter und Rückgabewerten;
    <i>Info</i> mit dem mehrzeiligen Text der Info. Zeile markieren, <i>Bearbeiten …</i>, <i>Speichern</i>.
Bei MSI ergänzt das Tool <tt>msiexec /i</tt> und den Dateinamen. <tt>{ordner}</tt> steht für den Ordner des
Installers, z. B. für eine Antwortdatei.

<b>Neue Version</b>
Gleicher Programmname, andere Version (z. B. <tt>vlc-3.0.24-win64.exe</tt> nach <tt>vlc-3.0.23-win64.exe</tt>):
Die neu geladene Version übernimmt Parameter, Art, Rückgabewerte und Info der vorigen; der Hinweis steht in der Liste
(Maus über der Zeile). Die alte Version bleibt in der Bibliothek, bis sie gelöscht wird. Eine gespeicherte Auswahl
(Automatisierung, Vorlagen) nimmt nach dem Löschen der alten Version die neueste; gibt es das Programm gar nicht
mehr, steht es in der Liste als „fehlt in der Bibliothek“ und wird beim Auftrag übersprungen (Eintrag im Log).

<b>Office (Microsoft 365 Apps)</b>
Office lässt sich wie jedes andere Programm still installieren – mit einzeln wählbaren Apps. Aktiviert wird nie im
Tool: Der Mieter meldet sich in Office mit seinem eigenen Microsoft-365-Konto an (kein Schlüssel, kein Okula-Konto).
Office einmal unter Windows herunterladen (Quelle A, Standard):
1.  Auf einem Windows-PC mit Internet das <b>Office Deployment Tool</b> von Microsoft laden (Download Center,
    ID 49117) und in einen leeren Ordner entpacken, z. B. <tt>C:\\Office</tt>. Gebraucht wird nur
    <tt>setup.exe</tt>.
2.  PowerShell öffnen und in den Ordner wechseln: <tt>cd C:\\Office</tt>
3.  Die Datei <tt>download.xml</tt> mit PowerShell schreiben – <b>nicht</b> mit Word oder WordPad (die speichern
    kein reines XML); Zeilenumbrüche innerhalb der Anführungszeichen stören nicht:
    <tt>Set-Content -Path .\\download.xml -Encoding UTF8 -Value '&lt;Configuration&gt;&lt;Add
    SourcePath="C:\\Office" OfficeClientEdition="64" Channel="Current"&gt;&lt;Product
    ID="O365BusinessRetail"&gt;&lt;Language ID="de-de" /&gt;&lt;/Product&gt;&lt;Product
    ID="O365ProPlusRetail"&gt;&lt;Language ID="de-de" /&gt;&lt;/Product&gt;&lt;/Add&gt;&lt;/Configuration&gt;'</tt>
4.  Herunterladen: <tt>.\\setup.exe /download .\\download.xml</tt> – dauert je nach Leitung; danach liegt der Ordner
    <tt>Office\\Data\\&lt;Version&gt;</tt> neben <tt>setup.exe</tt>. Ein erneuter Aufruf ergänzt fehlende Dateien.
5.  Den ganzen Ordner (<tt>setup.exe</tt>, <tt>download.xml</tt>, <tt>Office</tt>) auf einen USB-Datenträger oder
    das NAS kopieren.
6.  <i>Extras → Software-Bibliothek …</i> → <i>Ordner laden …</i> → diesen Ordner wählen. Der Eintrag heisst
    „Microsoft 365 Apps“, Typ „Office“, Version aus <tt>Office\\Data</tt> (z. B. 16.0.19328.20000), Status
    <b>bereit</b>. Unter der Liste steht „Quelle: lokal, Version …, … GB“ – installiert wird ohne Internet.
Auswahl im Auftrag: Ist in <i>Software installieren</i> ein Office-Eintrag angehakt, stehen darunter
•  <b>Produkt</b>: Microsoft 365 Apps for business (Standard) oder for enterprise – passend zum Abo des Mieters.
•  Häkchen je App: Word, Excel, PowerPoint, Outlook (klassisch), OneNote und OneDrive sind vorausgewählt, Access und
    Publisher wählbar. <b>Teams</b>, das neue Outlook und Skype for Business werden nie über Office installiert
    (Teams bei Bedarf als eigener Eintrag der Bibliothek).
•  Der Hinweis „Aktivierung: Mieter meldet sich mit seinem Microsoft-365-Konto an“.
Es lässt sich nur ein Office-Eintrag anhaken. Produkt und Apps werden mit der Auswahl gespeichert (Automatisierung,
Vorlagen); eine ältere Auswahl ohne diese Angaben nimmt die Vorauswahl. Ohne angehakte App wird Office übersprungen.
Am Gerät schreibt das Skript die Konfiguration <tt>okula-office.xml</tt> neben <tt>setup.exe</tt> (64 Bit, Kanal
Current, Deutsch, Updates eingeschaltet – Office aktualisiert sich danach selbst) und startet
<tt>setup.exe /configure</tt>; Rückgabewert 0 = ok. Wegen der Datenmenge (mehrere GB) gilt für Office eine Grenze
von 90 Minuten. Wird Office an ein Gerät mit Office erneut mit anderen Apps gesendet, gilt danach die neue
App-Auswahl.
<b>Quelle B</b> (Rückfall): Nur <tt>setup.exe</tt> geladen (<i>Ins Tool laden …</i> bzw. ein Ordner ohne
<tt>Office\\Data</tt>) – dann lädt das Gerät Office beim Installieren aus dem Internet. Unter der Liste steht
„Quelle: lädt beim Installieren aus dem Internet“. Ohne Internet am Gerät steht im Protokoll „FEHLER … Office lädt
aus dem Internet – Gerät war offline“.

<b>Ablage</b>
Auf dem NAS im Ordner <i>Software-Bibliothek</i> neben <i>Verteilen</i> – gilt für alle Tool-Rechner gleich.
Je Programm ein Unterordner (z. B. <tt>vlc-3.0.24</tt>) mit dem Installer bzw. dem geladenen Ordner und einer
versteckten Beschreibung. Dort nichts von Hand ändern – laden und löschen nur über das Fenster.
Der Ordner <i>Verteilen\\Software</i> gehört nur zu <i>Ordner senden</i> und wird für <i>Software installieren</i>
weder gelesen noch beschrieben. Die versteckten Beschreibungen <tt>.…okula.json</tt>, die frühere Versionen dort
angelegt hatten, entfernt das Tool beim Verbinden mit dem NAS (Meldung in der Statuszeile); sonst bleibt dort alles,
wie es ist.

<b>Ablauf am Gerät</b>
1.  Die gewählten Programme kommen mit auf die Disk (<tt>C:\\ProgramData\\Okula\\Software</tt>), dazu ein
    einmaliges Startskript wie bei <i>Windows anpassen</i>.
2.  Beim ersten Windows-Start (bei einem Master-Image nach der Ersteinrichtung; an einem Gerät mit Windows beim
    nächsten Start) legt das Startskript eine
    einmalige geplante Aufgabe an. Diese installiert die Programme nacheinander still als SYSTEM – auch lange
    Installationen werden nicht abgebrochen. Das Startskript wartet höchstens 9 Minuten auf das Ende (steht danach
    noch <i>Windows anpassen</i> aus: 3 Minuten, Windows lässt allen Startskripten zusammen 10 Minuten), danach
    installiert die Aufgabe weiter. Windows wartet bei der Anmeldung nicht auf Startskripte – die Anmeldung kann
    also schon vorher erscheinen (Kapitel <i>Windows anpassen</i>, Abschnitt „Vor dem Windows-Start“).
3.  Danach werden die Installer gelöscht. Meldet ein Programm „Neustart nötig“ (3010), startet das Gerät nach
    dem letzten Programm <b>einmal</b> neu.
Ein Fehler bei einem Programm hält die übrigen nicht auf.

<b>Protokoll am Gerät:</b> <tt>C:\\Windows\\Temp\\okula-software.log</tt> – je Programm Start, Ende,
Rückgabewert und „ok“ oder „FEHLER“. Fehlen die Dateien eines Programms, steht „FEHLER … Dateien fehlen“; nur
wenn das Programm weiter oben im Protokoll schon „ok“ hat (zweiter Aufruf), steht „schon installiert“.
Im Tool nennt das Log des Auftrags die gewählten Programme, der Verlauf des
Geräts z. B. „Software: VLC media player 3.0.24, … (wird beim ersten Start installiert)“. Ob die Installation am
Gerät geklappt hat, zeigt nur das Protokoll am Gerät.

<b>Gut zu wissen:</b>
•  Ein Installer, der trotz Parametern auf eine Eingabe wartet, wird nach 60 Minuten samt seinen Unterprozessen
    beendet (Office: 90 Minuten; Eintrag im Protokoll) – Parameter prüfen.
•  Erneut zurückspielen bzw. senden vor dem ersten Start ersetzt die noch nicht installierte Auswahl.
•  Direktinstallation: Dateien über 4 GB gehen nicht (Setup-Partition FAT32). Scheitert in der Setup-Umgebung
    das Kopieren der Installer oder der Startskripte (bzw. von Antwortdatei und SetupComplete), bricht die
    Installation mit Fehlerprotokoll ab, statt ohne Software neu zu starten.
•  Meldung „Ruhezustand bzw. Schnellstart“: Windows starten und mit Shift + „Herunterfahren“ ganz
    herunterfahren, dann erneut senden.
•  Neuer Agent nötig: Agent-Stick bzw. Netzwerkstart nach dem Update neu erstellen (sonst „Agent zu alt“)."""),

    ("Inventar, Garantie, Windows 11", """<big><b>Inventar, Garantie und Windows 11</b></big>

Das Tool liest bei jedem Verbinden die Angaben des Geräts (Inventar).
Die Angaben stehen im Gerätefenster unter <i>Übersicht</i> (samt Karte <i>Disks</i>).
<i>Inventar neu einlesen</i> holt sie neu, zum Beispiel nach einem Disk-Tausch.

<b>Windows 11</b> (<i>Übersicht → Windows 11</i>)
•  ✔ Das Gerät erfüllt die Anforderungen von Windows 11.
•  ✖ Nicht tauglich, zum Beispiel wegen TPM 1.2 oder einem zu alten Prozessor. Der Grund steht daneben.
•  ? Noch unbekannt: Agent-Stick neu erstellen und <i>Inventar neu einlesen</i>.

<b>Garantie</b> (<i>Übersicht → Garantie bis</i>)
•  <span background="#2e7d32" foreground="#ffffff"> grün </span>: Die Garantie läuft noch.
•  <span background="#fff3b0" foreground="#6d5200"> gelb </span>: Die Garantie läuft in den nächsten 90 Tagen ab.
•  <span background="#c62828" foreground="#ffffff"> rot </span>: Die Garantie ist abgelaufen.
<i>Beim Hersteller abfragen</i> holt das Datum über die Seriennummer. Das geht bei Dell, HP und Lenovo.
Für Dell und HP braucht es einen Schlüssel vom Hersteller: <i>Datei →Einstellungen … → Garantie-Abfrage</i>.
Ohne Schlüssel, ohne Internet oder bei einem anderen Hersteller: mit <i>Von Hand …</i> das Datum eintragen.

<b>BitLocker</b> (<i>Übersicht → BitLocker-Schlüssel hinterlegt</i>)
Die Zeile erscheint, wenn das Inventar eine BitLocker-Partition zeigt oder ein Schlüssel hinterlegt ist:
<i>ja</i>/<i>nein</i>, dazu <i>Schlüssel hinterlegen …</i> und <i>Entfernen</i>. Der Schlüssel selbst wird nie
angezeigt und nie exportiert (Kapitel <i>Datei-Backup</i>).

<b>Inventar exportieren</b>
<i>Datei →Inventar exportieren (CSV/PDF) …</i> oder Rechtsklick auf einen Ordner bzw. ein Gerät
→ <i>Inventar exportieren …</i>
1.  Umfang wählen: alle Geräte, einen Ordner (mit Unterordnern) oder einzelne Geräte (Häkchen setzen).
2.  Format wählen: CSV (für Excel) und/oder PDF.
    Beim PDF: <i>je Ordner eine Datei</i> oder <i>alle Geräte in einer Datei</i>.
3.  Speicherort wählen und auf <i>Exportieren</i> klicken.
Der Windows-Schlüssel kommt standardmässig nicht mit. Auf Wunsch nur verdeckt (XXXXX-…-ABCDE)."""),

    ("BIOS", """<big><b>BIOS-Einstellungen lesen, vergleichen und ändern</b></big>

Gerätefenster → <i>Hardware &amp; BIOS</i> → <i>BIOS</i>. Das Gerät muss mit dem Agent verbunden sein (neuer Agent-Stick bzw.
Netzwerkstart mit dem aktuellen Tool).

<b>Lesen</b>
1.  Gerätefenster öffnen, Reiter <i>Hardware &amp; BIOS</i>, Unterbereich <i>BIOS</i> wählen. Beim ersten Mal liest das Tool von selbst.
2.  Später: <i>BIOS lesen</i>. Der Stand wird beim Gerät gespeichert und bleibt sichtbar, auch wenn das
    Gerät aus ist.
•  <b>Grundangaben</b> gibt es bei jedem Gerät: BIOS-Version, Boot-Modus (UEFI oder BIOS-Modus), Secure Boot,
    TPM, BIOS-Passwort gesetzt ja/nein, UEFI-Startreihenfolge.
•  <b>Einstellungen</b> (z. B. „PXE Internal IPV4 NIC boot“, „Fast Boot“, „Wake On LAN“) gibt es nur bei
    Modellen, die sie an Linux melden: HP, Dell und Lenovo Business-Geräte. Sonst steht „nur Grundangaben“.
•  Ältere Modelle (z. B. HP EliteBook 850 G1) melden die Schnittstelle zwar, liefern aber unlesbare
    Einträge. Diese blendet das Tool aus; unter <i>Schnittstelle</i> steht dann „liefert unlesbare Daten“.
    Die Grundangaben (z. B. BIOS-Version) lassen sich trotzdem vergleichen.

<b>Vergleichen</b> – zum Beispiel ein Gerät, das funktioniert, mit einem, das nicht funktioniert
1.  Bei beiden Geräten einmal <i>BIOS lesen</i>.
2.  Beim zweiten Gerät unter <i>Vergleichen mit</i> das erste wählen.
3.  <i>Nur Unterschiede</i> zeigt nur, was verschieden ist – rot. Wichtige Einstellungen für Start,
    Netzwerk und Secure Boot stehen oben und fett.
•  <i>Einstellung suchen</i> filtert nach Namen und Werten.
•  <i>Als CSV speichern …</i> speichert die Liste für Excel (bzw. den Vergleich).

<b>Ändern</b>
1.  Einstellung doppelklicken (oder wählen und <i>Ändern …</i>).
2.  Neuen Wert wählen, falls im BIOS ein Passwort gesetzt ist, das BIOS-Admin-Passwort eingeben.
3.  <i>Setzen</i>. Die Änderung gilt nach dem nächsten Neustart; die Grundangaben zeigen „warten auf Neustart“.
•  Das Passwort geht verschlüsselt an den Agent und wird nie gespeichert.
•  Vorsicht beim Boot-Modus: Ein Windows im BIOS-Modus startet im UEFI-Modus nicht mehr (und umgekehrt).
    Secure Boot verlangt bei HP beim nächsten Start eine Bestätigung am Gerät.
•  Jede Änderung steht im Verlauf des Geräts."""),

    ("Hardware-Test", """<big><b>Hardware prüfen (Hardware-Test)</b></big>

Gerätefenster → <i>Hardware &amp; BIOS</i> → <i>Hardware-Test</i>. Das Gerät muss mit dem Agent verbunden sein (neuer Agent-Stick bzw.
Netzwerkstart mit dem aktuellen Tool). Geprüft wird nur lesend: Daten, Windows und BIOS bleiben unverändert.

<b>Test starten</b>
1.  Unter <i>Disks</i> die zu prüfenden Disks anhaken (alle internen sind vorgewählt, USB-Sticks nicht).
2.  <i>Schnelltest (≈ 5 min)</i>: Akku, Temperaturen, SMART-Selbsttest kurz, Arbeitsspeicher (Teil),
    1 Minute CPU-Last, Netzwerk-Durchsatz zum Server.
3.  <i>Gründlich (≈ 1–3 h)</i>: zusätzlich SMART-Selbsttest lang, jeden Sektor der Disk lesen,
    15 Minuten CPU-Last, grösserer Arbeitsspeicher-Test.
4.  Der Fortschritt steht im Reiter <i>Aufträge</i> und am Bildschirm des Geräts. Abbrechen geht dort jederzeit.
•  Während des Tests sind die gewählten Disks für andere Aufträge gesperrt.

<b>Ergebnis</b>
•  Je Bereich <span foreground="#2e7d32">✔ in Ordnung</span>, <span foreground="#b26a00">⚠ Achtung</span>,
    <span foreground="#c62828">✖ Fehler</span> oder – nicht geprüft (z. B. kein Akku, Disk ohne Selbsttest).
•  Pfeil bzw. Doppelklick zeigt die Einzelheiten (z. B. Betriebsstunden, Abnutzung, Temperatur, Takt).
•  <i>Test vom</i> wählt einen früheren Test (die letzten 10 bleiben gespeichert). Jeder Test steht im Verlauf.
•  <i>Protokoll als PDF …</i>: Prüfprotokoll mit Gerät, Seriennummer, Ergebnissen und Unterschriftsfeld,
    zum Beispiel für die Übergabe oder den Verkauf eines Geräts.

<b>Was die Bereiche bedeuten</b>
•  <i>Akku</i>: heutige Kapazität im Vergleich zu neu – unter 80 % Achtung, unter 60 % Fehler.
•  <i>Disk</i>: Selbsttest der Disk und wichtige Werte (umgeschriebene oder unlesbare Sektoren, Abnutzung).
•  <i>Oberfläche</i>: Jeder Sektor wird gelesen; Lesefehler bedeuten: Disk ersetzen.
•  <i>Arbeitsspeicher</i>: Teilprüfung im laufenden System. Ein Test ohne Befund schliesst Defekte nicht ganz aus.
•  <i>CPU unter Last</i>: Temperatur, Takt und Drosselung – drosselt das Gerät, Lüfter und Wärmeleitpaste prüfen.
    Dazu Hardware-Fehler des Prozessors (Machine Check) aus dem Kernel-Protokoll, zusammengefasst nach CPU und Bank:
    gelb, wenn seit dem Start des Geräts Hardware-Fehler gemeldet wurden; rot, wenn während der Last neue dazukommen
    oder ein Fehler nicht korrigiert wurde. Abhilfe: BIOS-Update, sonst Prozessor bzw. Mainboard prüfen.
•  <i>Netzwerk</i>: tatsächlicher Durchsatz zum Server (ohne Bandbreitengrenze) und Verbindungsgeschwindigkeit."""),

    ("Windows / Linux installieren", """<big><b>Betriebssystem installieren</b></big>

<b>1. ISO-Datei hinzufügen (einmal pro Version)</b>
•  <i>Medien →ISO hinzufügen …</i> oder die Datei in den Reiter <i>Images &amp; OS</i> ziehen.
•  Das Tool erkennt, was in der ISO steckt, und sortiert sie unter <i>Betriebssysteme</i> ein.

<b>2. Direkt auf ein Gerät installieren</b>
1.  Gerät mit dem Agent starten.
2.  Auf <i>OS installieren …</i> klicken.
3.  ISO und Zieldisk wählen. Unter der Lösch-Warnung steht: Gespeicherte Kennwörter (Remote Desktop,
    Netzlaufwerke, WLAN) werden nicht übernommen – vorher notieren (Kapitel <i>Datei-Backup</i>).
4.  Einstellungen wählen: Benutzer, Passwort, bei Windows die Edition.
    Bei Linux auch die Software: zum Beispiel Desktop, SSH-Server (Fernzugriff) oder weitere Pakete.
    Bei Debian gibt es die ganze Auswahl wie im Debian-Installer.
    Bei Windows unter <i>Windows-Anpassung</i> die Liste <i>Software installieren</i>: Programme aus der
    Software-Bibliothek ankreuzen – sie werden beim ersten Start still installiert, mit
    <i>Für Master-Image (Audit-Modus)</i> im Audit-Modus, damit sie im Master-Image landen
    (Kapitel <i>Software installieren</i>).
    Darunter <i>Windows anpassen</i> mit <i>Vorlage</i> (z. B. Clean) und <i>Einstellungen …</i>: Die neue
    Maschine ist so in einem Durchgang fertig – siehe unten „Windows anpassen beim Installieren“.
5.  Starten. Das Gerät startet danach neu und installiert selbständig.
    Am Gerät wird nichts gefragt. Was nicht ausgewählt ist, wird nicht installiert.
    Bei Windows schalten Bildschirm und Standby während der Einrichtung nie ab; am Ende gelten wieder die
    Werte von vorher bzw. die Einstellung aus <i>Windows anpassen</i>.
    Nur bei VMs: <i>Vorher Snapshot</i> (Standard an) – direkt vor der Installation entsteht ein Snapshot der
    Disk (Kapitel <i>Virtuelle Maschinen</i>). Schlägt er fehl, startet die Installation nicht.

Der <b>Computername</b> ist immer der Gerätename im Tool. Für einen anderen Namen das Gerät umbenennen.
Windows erlaubt nur 15 Zeichen ohne Sonderzeichen. Der Dialog zeigt, wie der Name ankommt.

<b>Windows-Konto</b> (<i>Lokales Konto anlegen (kein Microsoft-/Firmenkonto)</i>, Feld <i>Benutzername</i>,
vorbelegt mit „Okula“)
•  Das Häkchen legt ein lokales Konto an und blendet die Konto-Seiten der Einrichtung aus. Für ein Firmenkonto
    (Entra ID) bzw. Microsoft-Konto Häkchen aus – Windows fragt bei der Einrichtung nach dem Konto.
•  Vor dem Start steht im Dialog „Konto: lokal „Name““ bzw. „Konto: bei der Einrichtung wählen“.
•  Namen, die Windows schon für Gruppen oder eingebaute Konten verwendet, gehen nicht – zum Beispiel
    „Benutzer“, „Administrator“, „Gast“, „Jeder“, „Users“ oder „System“. Das Tool zeigt dann eine Meldung
    und startet nicht. Ebenso: mehr als 20 Zeichen, Punkt am Ende, Zeichen wie / \\ [ ] : ; | = , + * ? &lt; &gt; "
•  Benutzername leer: Windows fragt beim ersten Start selbst nach einem Konto (die Einrichtung hält dort an).
•  Gilt auch für den Boot-Stick (Kapitel <i>Sticks erstellen</i>).

<b>Für Master-Image (Audit-Modus)</b> (Häkchen, nur bei Windows, Standard aus)
•  Windows wird genauso ohne Eingriff installiert, startet danach aber im <b>Audit-Modus</b>
    (eingebauter Administrator). Kein Konto, kein Computername, kein Windows-Schlüssel – diese Felder sind
    ausgegraut. Region Schweiz, Datenschutz-Fragen und BitLocker wirken weiterhin.
•  Beim ersten Start im Audit-Modus entfernt Windows die Setup-Partition, vergrössert C: und löscht die
    Antwortdatei des Tools (<tt>C:\\Windows\\Panther\\unattend.xml</tt>), damit sie nicht ins Image kommt.
•  Danach: einrichten (Updates, Treiber, Programme), dann Sysprep:
    <tt>C:\\Windows\\System32\\Sysprep\\sysprep.exe /generalize /oobe /shutdown</tt>
    Windows nicht mehr starten, mit dem Agent-Stick <i>Disk-Image erstellen …</i> und das Image als Master
    markieren (Kapitel <i>Master-Image</i>). Das Log des Auftrags nennt diese Schritte ebenfalls.
•  Bei einer VM vor Sysprep im Gerätefenster unter <i>Images &amp; Backups</i> → <i>Snapshots</i> einen Snapshot erstellen (<i>Snapshot erstellen …</i>).
•  <i>Windows anpassen</i> ist dabei ausgegraut: Die Einstellungen landeten sonst im Master (nur teilweise
    entfernte Store-Apps lassen Sysprep scheitern, Startskript und Nachlauf liefen erst beim Ausrollen). Beim
    Ausrollen mitgeben: <i>Image zurückspielen</i> → <i>Danach anpassen</i> oder Automatisierung.

<b>Windows anpassen beim Installieren</b> (Häkchen <i>Windows anpassen</i>, Standard aus)
•  Gleiche Einstellungen wie <i>Windows anpassen …</i> am Gerät (Kapitel <i>Windows anpassen</i>), ohne
    automatische Anmeldung – das Passwort wird beim Aufsetzen nicht mitgegeben.
•  Startmenü, Widgets, Sperrbildschirm und „Microsoft-Benutzererfahrungen deaktivieren“ setzt die
    Setup-Umgebung gleich nach dem Aufspielen in das neue Windows – sie gelten ab dem ersten Start.
•  Die übrigen Einstellungen setzt Windows am Ende der Einrichtung vor der ersten Anmeldung (als SYSTEM),
    <b>nach der Software</b>: Das Skript wartet, bis die Software installiert ist (höchstens 30 min), damit
    abgeschaltete Dienste oder entfernte Apps keine Installation stören. Meldet ein Programm „Neustart nötig“,
    startet das Gerät erst nach <i>Windows anpassen</i> neu.
•  Mit einem <b>OEM-Schlüssel</b> (z. B. aus dem BIOS) lässt Windows diesen Schritt laut Microsoft aus (ausser
    Enterprise). Dann setzt das Startskript die übrigen Einstellungen beim ersten Start, evtl. erst während der
    ersten Anmeldung; Store-Apps entfernt spätestens der Nachlauf nach 30 min. Das Log des Auftrags nennt das.
•  Protokoll am Gerät wie bei <i>Windows anpassen …</i>: <tt>C:\\Windows\\Temp\\okula-windows-anpassen.log</tt>
    (erste Zeile „Vor dem ersten Start gesetzt – Setup-Umgebung …“ mit den gesetzten Richtlinien; ob die
    Startmenü-Richtlinie wirkt, steht in der Zeile „Startmenü: Werbe-Kacheln entfernen (Windows 11)“).

<b>Fehler am Gerät</b> (Windows)
•  Vor dem Neustart löscht der Agent alte Daten auf den neuen Partitionen (Anfang und Ende) und prüft die
    Windows-Partition direkt auf der Disk. Kommt das Geschriebene dort nicht an, bricht der Auftrag ab mit
    „Schreiben auf die Disk wird nicht übernommen – Disk prüfen“. Das Gerät startet dann nicht neu.
•  Die Setup-Umgebung sucht die Windows-Partition über eine Markierungsdatei, sonst über die Bezeichnung
    „OKULAWIN“ (nur wenn genau ein Laufwerk sie trägt). Ein Laufwerk mit einem alten Windows wird nie formatiert.
•  Wird keine gefunden, öffnet sich der Editor mit dem Protokoll <tt>okula\\install.log</tt> auf der Setup-Partition
    „OKULASETUP“: oben ein Hinweis, darunter der Ablauf, die Laufwerksliste (<tt>diskpart</tt>) und je Laufwerk
    Bezeichnung, Inhalt und ob eine Markierung <tt>okula-….target</tt> darauf liegt.
•  Editor nicht gleich schliessen: Danach schaltet sich das Gerät aus. Für eine Eingabeaufforderung vorher
    Shift+F10 drücken; ohne Wirkung im Editor <i>Datei → Öffnen</i>, Dateityp „Alle Dateien“,
    <tt>X:\\Windows\\System32\\cmd.exe</tt> mit der rechten Maustaste öffnen.
•  Für die Fehlersuche das Protokoll fotografieren oder später von der Setup-Partition kopieren.

Direkt installieren geht mit Windows 10/11, Ubuntu Desktop ab 24.04, Debian und Fedora/Rocky/Alma.
Bei anderen Systemen zeigt das Tool den Grund. Dann hilft ein Boot-Stick (Kapitel <i>Sticks erstellen</i>).

<b>Windows-Schlüssel</b>
•  Viele Geräte haben den Schlüssel im BIOS. Das Tool liest ihn automatisch.
•  Ein eigener Schlüssel lässt sich im Gerätefenster unter <i>Übersicht → Windows-Schlüssel</i> hinterlegen.
•  Bei der Installation wird dieser Schlüssel verwendet."""),

    ("Sticks erstellen", """<big><b>USB-Sticks erstellen</b></big>

<b>Boot-Stick aus ISO</b> (wie das Programm „Rufus“)
•  Rechts eine ISO wählen und auf <i>Boot-Stick aus ISO …</i> klicken.
•  Mit dem Stick lässt sich Windows oder Linux an jedem Computer installieren.
•  Bei Windows gibt es Einstellungen: lokales Konto statt Microsoft-Konto, Region Schweiz.
    Für den <i>Benutzernamen</i> gelten dieselben Regeln wie beim Installieren
    (Kapitel <i>Windows / Linux installieren</i>, „Benutzer“ oder „Administrator“ gehen nicht).
•  Altes Gerät, das Windows 11 nicht erfüllt? Microsoft rät ab (keine Updates garantiert).
    Wer es trotzdem will: Häkchen <i>Trotzdem installieren</i> bzw. beim Stick
    <i>Auch für nicht unterstützte Hardware</i>. Das Gerät bekommt dann einen Vermerk.
•  Das Tool kann den Stick vorher testen. So fallen gefälschte Sticks auf.

<b>Restore-Stick aus Image</b>
Der Stick enthält ein Image und stellt ein Gerät auch <b>ohne Netzwerk</b> wieder her.
1.  Rechts ein Image wählen und auf <i>Restore-Stick aus Image …</i> klicken.
2.  Am Gerät vom Stick starten (Boot-Menü, Kapitel <i>Gerät verbinden</i>).
3.  Auf dem Bildschirm die Zieldisk wählen und zur Bestätigung ihren Namen eintippen.
4.  Der Stick prüft das Image, spielt es zurück und fragt am Ende: neu starten oder herunterfahren.
    Den Stick erst abziehen, wenn das Gerät aus ist (bzw. beim Neustart der Bildschirm dunkel).

<b>Agent-Stick</b>
•  <i>Medien → Agent-USB-Stick erstellen …</i> (Kapitel <i>Erste Schritte</i>).

Bei allen Sticks gilt: Der Stick wird dabei gelöscht.
<b>Stick erst abziehen, wenn „Stick fertig“ erscheint.</b> Am Ende erscheint ein Fenster
<i>Agent-Stick fertig</i>, <i>Restore-Stick fertig</i> bzw. <i>Boot-Stick fertig</i> („Der Stick kann jetzt
abgezogen werden.“). Agent- und Restore-Stick werden vorher geprüft, beim Restore-Stick auch das Image auf der
Datenpartition. Ging etwas schief (z. B. Stick zu früh abgezogen), erscheint rot <i>Stick nicht fertig</i> mit
dem Grund: Stick nicht verwenden – neu erstellen.

<b>Im Hintergrund: Liste „USB-Vorgänge“</b>
Gilt für <i>Agent-USB-Stick erstellen</i>, <i>Boot-Stick aus ISO</i>, <i>USB klonen</i> und <i>USB formatieren</i>.
•  Die Fenster sperren das Hauptfenster nicht und lassen sich verschieben und minimieren; im Hauptfenster lässt
    sich weiterarbeiten.
•  Jeder laufende Vorgang steht zusätzlich unten im Hauptfenster in der Liste <i>USB-Vorgänge</i>: Titel (z. B.
    „USB klonen SanDisk … → SanDisk …“), Fortschritt in %, am Ende Ergebnis oder Fehler. <i>Abbrechen</i> dort wirkt
    wie im Fenster, <i>Anzeigen</i> holt das Fenster wieder hervor, <i>Ausblenden</i> nimmt eine fertige Zeile weg.
•  <i>Schliessen</i> (oder das Fenster-Kreuz) während eines Vorgangs blendet das Fenster nur aus – der Vorgang läuft
    weiter. Ist das Fenster am Ende ausgeblendet, steht das Ergebnis in der Liste; bei Sticks erscheint zusätzlich
    das Fenster „… fertig“ bzw. „Stick nicht fertig“.
•  Ein Datenträger, der gerade gelesen oder beschrieben wird, ist in allen diesen Fenstern ausgegraut
    („wird gerade verwendet“). Mehrere Vorgänge auf verschiedenen Datenträgern laufen gleichzeitig.
•  <i>Datei →Beenden</i> während eines USB-Vorgangs fragt nach. Wird trotzdem beendet, bricht der Vorgang ab und
    das Ziel bleibt unvollständig.

<b>Abbrechen, Datenträger getrennt, Seriennummer</b>
Gilt für dieselben vier Vorgänge.
•  <i>Abbrechen</i> im Fenster stoppt den Vorgang. Reagiert das Hilfsprogramm nicht innerhalb von 15 Sekunden
    (z. B. weil ein Stick hängt), beendet das Tool es. Das Fenster bleibt nie bei „Wird abgebrochen …“ stehen.
•  Wird ein Datenträger während des Vorgangs getrennt (abgezogen, Wackelkontakt, Hub), bricht der Vorgang ab:
    „Datenträger getrennt – abgebrochen (Modell, Seriennummer)“. Das Ziel ist dann unvollständig und muss neu
    beschrieben werden.
•  Die Auswahlliste zeigt zu jedem Datenträger die Seriennummer (Kurzform „SN …“), damit gleiche Modelle
    unterscheidbar sind. Beim Start merkt sich das Tool die Seriennummer. Steckt unter dem Gerätenamen
    (z. B. /dev/sdb) inzwischen ein anderer Datenträger – nach dem Umstecken bekommen Sticks oft neue Namen –,
    wird nichts geschrieben. Dann die Liste mit ⟳ neu laden und neu starten."""),

    ("USB klonen", """<big><b>USB-Stick oder externe Festplatte klonen</b></big>

Klonen bedeutet: Ein Datenträger wird komplett auf einen anderen kopiert.
Mit allen Partitionen, Dateien und – falls vorhanden – mit der Startfähigkeit.

<b>Ablauf:</b>
1.  Beide Datenträger am Server einstecken.
2.  <i>Extras → USB klonen …</i> öffnen.
3.  <b>Quelle</b> wählen: Von hier wird kopiert. Die Quelle wird nur gelesen.
4.  <b>Ziel</b> wählen: Hierhin wird kopiert. <b>Alles auf dem Ziel wird gelöscht.</b>
5.  Art wählen:
    •  <i>Nur belegte Bereiche</i>: schneller. Empfohlen.
        Das Ziel darf sogar kleiner sein, wenn alle Partitionen darauf Platz haben.
    •  <i>Alles 1:1</i>: kopiert jeden Sektor. Für verschlüsselte oder unbekannte Datenträger.
        Danach ist auch ein Vergleich möglich.
6.  Auf <i>Klonen</i> klicken und bestätigen.

Das Tool zeigt, ob das Ziel gross genug ist, wie schnell es kopiert und wie lange es noch dauert.
<i>Abbrechen</i> stoppt den Vorgang. Das Ziel ist dann aber unvollständig.
Wird Quelle oder Ziel während des Klonens getrennt, bricht das Klonen mit „Datenträger getrennt“ ab
(Kapitel <i>Sticks erstellen</i>, „Abbrechen, Datenträger getrennt, Seriennummer“).
Das Klonen läuft im Hintergrund: Das Fenster lässt sich schliessen bzw. minimieren, der Fortschritt steht unten im
Hauptfenster in der Liste <i>USB-Vorgänge</i> (Kapitel <i>Sticks erstellen</i>, „Im Hintergrund“). Quelle und
Ziel sind währenddessen in allen USB- und Stick-Fenstern gesperrt.

<b>Gut zu wissen:</b>
•  Nach dem Klonen haben beide Datenträger dieselben Kennungen.
    Nicht gleichzeitig am selben Windows-PC anschliessen.
•  Ist das Ziel grösser, bleibt der Rest frei und lässt sich später nutzen."""),

    ("USB formatieren", """<big><b>USB-Stick oder externe Festplatte formatieren</b></big>

<b>Ablauf:</b>
1.  Datenträger am Server einstecken.
2.  <i>Extras → USB formatieren …</i> öffnen.
3.  Datenträger wählen. Darunter steht, was jetzt darauf ist.
4.  Dateisystem wählen (siehe unten). Das Tool schlägt eines vor.
5.  Auf Wunsch einen Namen eingeben.
6.  Auf <i>Formatieren</i> klicken und bestätigen. <b>Alle Daten gehen verloren.</b>
<i>Abbrechen</i> stoppt das Formatieren; der Datenträger muss danach neu formatiert werden. Das Formatieren läuft
im Hintergrund und steht unten im Hauptfenster in der Liste <i>USB-Vorgänge</i>. Dazu, zu „Datenträger getrennt“
und zur Seriennummer in der Liste: Kapitel <i>Sticks erstellen</i>.

<b>Welches Dateisystem wofür?</b>
•  <b>FAT32</b>: läuft fast überall (Windows, Mac, Linux, TV, Auto). Dateien höchstens 4 GB.
•  <b>exFAT</b>: für grosse Dateien. Windows, Mac, Linux und viele TVs. Gut zum Austauschen.
•  <b>NTFS</b>: Windows-Standard. Der Mac kann nur lesen.
•  <b>ext4</b>, <b>Btrfs</b>, <b>XFS</b>, <b>F2FS</b>, <b>ext3</b>, <b>ext2</b>: für Linux.
•  <b>HFS+</b>: für ältere Macs.
•  <b>UDF</b>: für grosse Dateien, Windows, Mac und Linux.
•  <b>FAT16</b>: für sehr alte Geräte, nur bis 4 GB.
•  <b>Kein Dateisystem</b>: macht den Datenträger nur leer.

Im Zweifel: bis 32 GB <b>FAT32</b>, darüber <b>exFAT</b>.

<b>Partitionsschema</b>
•  <b>MBR</b>: passt überall. Für Datenträger bis 2 TB.
•  <b>GPT</b>: für Datenträger über 2 TB und moderne Computer.

<b>Vorher</b> (Option)
•  <i>Schnelltest</i>: erkennt gefälschte Sticks, die mehr Platz vortäuschen.
•  <i>Mit Nullen überschreiben</i>: alte Daten sind danach sicher weg. Dauert lange.
•  <i>Vollständiger Test</i>: prüft jeden Block. Dauert sehr lange."""),

    ("Images verwalten", """<big><b>Images und ISOs verwalten (Reiter „Images &amp; OS“)</b></big>

Neue Disk-Images landen unter „Nicht einsortiert“. ISOs stehen unter „Betriebssysteme“.
Alle Aktionen über Rechtsklick.

<b>Ordner</b>
•  <i>Neuer Ordner …</i>, <i>Umbenennen …</i>, <i>Löschen (nur leer)</i>. Höchstens 3 Ebenen.
•  <i>Farbe …</i>: Ordner einfärben (Rot, Orange, Gelb, Grün, Türkis, Blau, Violett, Grau), auch Ordner unter
    „Betriebssysteme“. Vor dem Namen steht dann ein farbiger Punkt ●; <i>Keine Farbe</i> entfernt ihn.
    Die Farbe liegt im Ordner auf dem NAS und bleibt beim Umbenennen und Verschieben erhalten.
•  Images mit der Maus in einen Ordner ziehen. <i>Nach „Nicht einsortiert“</i> nimmt sie zurück.

<b>Disk-Image</b>
•  <i>Image prüfen …</i>: liest das Image auf dem NAS und vergleicht die Prüfsummen. Nichts wird verändert,
    kein Gerät nötig. Ordner: <i>Alle Images im Ordner prüfen …</i> (mit Unterordnern, auch „Nicht einsortiert“).
    Fortschritt und Restzeit stehen in einem eigenen Fenster, <i>Abbrechen</i> beendet die Prüfung.
    Spalte <i>Geprüft</i>: <span background="#2e7d32" foreground="#ffffff"> ✔ Datum </span> in Ordnung,
    <span background="#c62828" foreground="#ffffff"> ✖ beschädigt </span> (Maus darüber: welche Datei), leer = nie geprüft.
    Ein beschädigtes Image lässt sich trotzdem zurückspielen; vorher wird nochmals geprüft.
•  <i>Als Master-Image markieren</i> bzw. <i>Master-Markierung entfernen</i> (Stern ★).
•  <i>Restore-Stick aus Image …</i>: Kapitel <i>Sticks erstellen</i>.
•  <i>Umbenennen …</i> und <i>Löschen …</i> Gelöschte Images sind endgültig weg (kein Papierkorb).

<b>ISO</b>
•  <i>Details und Prüfsummen …</i>: Version, Edition und Prüfsummen der ISO.
•  <i>Boot-Stick erstellen …</i> und <i>Auf Gerät installieren …</i>
•  <i>ISO hinzufügen …</i>: neue ISO aufnehmen.

<b>Während eines Auftrags gesperrt</b>
Liest ein laufender Auftrag ein Image oder eine ISO (Zurückspielen, Zwilling, Installation, Automatisierung)
oder ein Backup, lässt es sich nicht löschen, umbenennen oder verschieben – auch nicht der Ordner, in dem es liegt.
Es erscheint die Meldung „… wird gerade von ‚Auftrag‘ auf ‚Gerät‘ verwendet – erst nach Ende löschen/verschieben“.
<i>Alte Demo-Images vom NAS löschen …</i> überspringt solche Images.

<b>Aktualisieren</b>
<i>Medien →Images aktualisieren</i> (F5) liest die Liste neu vom NAS,
zum Beispiel nachdem Dateien direkt auf das NAS kopiert wurden."""),

    ("Anzeigen im Fenster", """<big><b>Was die Anzeigen bedeuten</b></big>

<b>Oben rechts: Serverlast</b>
•  <b>CPU</b>: wie stark der Prozessor arbeitet.
•  <b>RAM</b>: wie viel Arbeitsspeicher belegt ist.
•  <b>LAN</b>: wie viel über das Netzwerk geht. ↓ empfangen, ↑ gesendet.
    Steht in der LAN-Kurve „begrenzt: 300 Mbit/s“, ist die Bandbreite gerade begrenzt
    (Kapitel <i>Erste Schritte</i>, Abschnitt 4). Die Restzeit der Aufträge richtet sich danach.
•  Die Kurve zeigt die letzte Minute. Über 90 % wird die Zahl rot.
•  Mit der Maus darüberfahren zeigt mehr Details.

<b>Spalten in den Listen</b>
•  In <i>Geräte</i>, <i>Images</i>, <i>Dateien</i>, <i>Backups</i> und in den Tabellen des Gerätefensters
    (Aufträge, Disks, Images, Backups, Netzwerk, Verlauf) lässt sich jede Spalte am rechten Rand ihres Titels
    mit der Maus breiter oder schmaler ziehen.
•  Das Tool merkt sich die Breiten je Liste, auch nach einem Neustart. Nicht verstellte Spalten passen sich
    dem Inhalt an.

<b>NAS-Zeile</b>
•  <span foreground="#2e7d32">●</span> grün: NAS ist verbunden. Daneben steht der freie Speicher.
•  <span foreground="#c62828">●</span> rot: NAS ist nicht verbunden. Auf das Zahnrad klicken.

<b>Reiter rechts</b>
•  <i>Images</i>: alle Disk-Images und ISO-Dateien, in Ordnern sortiert (Kapitel <i>Images verwalten</i>).
•  <i>Dateien</i>: die Dateien auf dem NAS, wie in einem Datei-Manager.
    Dateien und Ordner lassen sich aus dem Datei-Manager hineinziehen. Dann werden sie auf das NAS kopiert.
    So kommen zum Beispiel Clonezilla-Images von einer externen Festplatte auf das NAS.
•  <i>Backups</i>: alle Datei-Backups, nach Gerät sortiert, mit Suche.

<b>Fortschritt</b>
In der Geräteliste steht bei jedem Gerät ein Balken mit Prozent und Restzeit.
•  <span background="#2e7d32" foreground="#ffffff"> grün </span>: Der Auftrag läuft.
•  <span background="#c62828" foreground="#ffffff"> rot </span>: Der Auftrag ist fehlgeschlagen. Daneben steht, bei wie viel Prozent.
    Den Grund zeigt das Gerätefenster unter <i>Aufträge &amp; Verlauf</i> → <i>Aufträge</i>. Der rote Balken bleibt, bis der nächste Auftrag startet.

<b>Spalte „Auto“ und Status der Automatisierung</b>
•  Häkchen gesetzt: Die Automatisierung ist eingeschaltet. Beim Setzen erscheint zuerst eine Rückfrage
    mit allem, was gelöscht und aufgesetzt wird (Kapitel <i>Automatisierung</i>).
•  Häkchen grau: Alles ist pausiert (Stopp-Knopf ■ ist rot).
•  <i>startet in 25 s</i>: Countdown läuft. Am Gerät bricht Esc ab.
•  <i>wartet (Platz 2)</i>: Es laufen schon so viele Geräte wie erlaubt. Das Gerät kommt gleich dran.
•  <i>Schritt 2/5: Image zurückspielen</i>: Die Automatisierung arbeitet.
•  <i>wieder aktiv in 2 Tagen 5 h</i>: Die Automatisierung ist fertig und schaltet sich nach 3 Tagen wieder ein.
•  <span background="#c62828" foreground="#ffffff"> rot </span>: Es gab einen Fehler. Details im Gerätefenster.

<b>Stern ★ bei Images</b>
Das Image ist als Master-Image markiert.

<b>Ordner „Virtuelle Maschinen“ in der Geräteliste</b>
Die VMs auf dem Server. Statt „nicht verbunden“ steht der Zustand der VM: <i>aus</i>, <i>läuft</i> oder
<i>läuft – Agent verbunden</i> (Kapitel <i>Virtuelle Maschinen</i>).

<b>Bereich „Demo (lokal, nicht auf dem NAS)“</b>
Erscheint nur bei eingeschaltetem Demo-Gerät: Images des DEMO-PC im Demo-Speicher (Kapitel <i>Demo-Gerät</i>).

<b>Spalte „Geprüft“ bei Images</b>
•  ✔ mit Datum: Bei der letzten Prüfung war das Image in Ordnung.
•  ✖ beschädigt: Eine Datei stimmt nicht. Die Maus über der Zeile zeigt, welche.
•  leer: noch nie geprüft. Rechtsklick → <i>Image prüfen …</i> (Kapitel <i>Images verwalten</i>).

<b>Windows 11 und Garantie</b>
Kapitel <i>Inventar, Garantie, Windows 11</i>."""),

    ("Neuer Rechner", """<big><b>Das Tool auf einen neuen Rechner umziehen</b></big>

Alles, was das Tool weiss, lässt sich in <b>eine Datei</b> speichern.
So muss auf einem neuen Rechner nichts von vorne eingerichtet werden.

<b>Auf dem alten Rechner:</b>
1.  <i>Datei →Einstellungen exportieren …</i> öffnen.
2.  Auswählen, was mitkommen soll. Empfohlen: alles.
    •  NAS-Verbindung und Einstellungen
    •  Geräte mit Ordnern, Verlauf, Notizen und Windows-Schlüsseln
    •  Agent-Schlüssel: Dann funktionieren alle bisherigen Agent- und Restore-Sticks weiter.
    Die Vorlagen der Automatisierung kommen mit den Einstellungen mit.
3.  Auf <i>Exportieren …</i> klicken und die Datei speichern, zum Beispiel auf einem USB-Stick.

<b>Auf dem neuen Rechner:</b>
1.  Das Tool installieren (<tt>sudo ./install.sh</tt>).
2.  <i>Datei →Einstellungen importieren …</i> öffnen und die Datei wählen.
3.  Prüfen, was übernommen wird, und auf <i>Importieren</i> klicken. Das Tool startet neu.
4.  <i>Datei →NAS-Verbindung …</i>: einmal das <b>Passwort</b> eingeben und auf <i>Einhängen</i> klicken.
5.  Für die Garantie-Abfrage die Schlüssel neu eingeben (<i>Datei →Einstellungen …</i>).

<b>Gut zu wissen:</b>
•  NAS-Passwort und Garantie-Schlüssel sind aus Sicherheitsgründen nicht in der Datei.
•  Images, Backups und ISOs liegen auf dem NAS und sind sofort wieder da.
•  Die Datei sicher aufbewahren wie ein Passwort, denn sie enthält Schlüssel.
•  Vorhandene Daten auf dem neuen Rechner werden vor dem Import gesichert.

<b>Nur die NAS-Verbindung</b>
Im NAS-Fenster gibt es <i>Exportieren …</i> und <i>Importieren …</i>
Damit kommen nur die NAS-Einstellungen mit (ohne Passwort)."""),

    ("Probleme lösen", """<big><b>Wenn etwas nicht klappt</b></big>

<b>Das Gerät erscheint nicht im Tool</b>
•  Ist das Gerät am Netzwerkkabel? WLAN geht nicht.
•  Sind Gerät und Server im selben Netzwerk?
•  Firewall auf dem Server: Ports freigeben (Kapitel <i>Erste Schritte</i>).
•  Startet das Gerät wirklich vom Stick? Im Boot-Menü den USB-Stick wählen.
•  Unten steht „Agent an … nicht erfasst“ oder „ohne Steuerdienst“: Ein neues Gerät erscheint erst, wenn sein
    Inventar mit dem Schlüssel des Tools gelesen ist. Passt der Schlüssel nicht oder ist der Stick zu alt,
    den Agent-Stick neu erstellen bzw. den Netzwerkstart neu vorbereiten.

<b>Aufträge sind langsam</b>
•  Bandbreite in <i>Datei →Einstellungen …</i> prüfen: Ist <i>Bandbreite begrenzen</i> angehakt, teilen sich
    alle laufenden Aufträge diesen Wert. Zeigt die LAN-Kurve „begrenzt: …“, gilt die Grenze gerade.
•  Mehrere Aufträge gleichzeitig teilen sich auch ohne Grenze das Netzwerk und das NAS.

<b>Netzwerkstart klappt nicht</b>
•  Gerätefenster → <i>Netzwerkstart</i> → <i>Netzwerkstart-Protokoll</i> zeigt, bis wohin der Start kam.
•  „keine Netzwerkstart-Anfrage“: im BIOS den Netzwerkstart (PXE) einschalten, Kabel prüfen, beim Start
    „Netzwerk“ wählen.
•  „nicht freigeschaltet“: oben im Reiter den Schalter <i>Netzwerkstart</i> einschalten.
•  „Übertragung abgebrochen“: oft lehnt Secure Boot die Datei ab – Netzwerkstart neu vorbereiten
    (<i>Medien →Netzwerkstart (PXE) …</i>), sonst Secure Boot im BIOS prüfen.

<b>Das NAS ist rot</b>
•  Ist das NAS eingeschaltet?
•  Stimmen Benutzer und Passwort? <i>Datei →NAS-Verbindung … → Verbindung testen</i>.
•  „NAS antwortet nicht“: Das NAS ist eingehängt, reagiert aber seit über einer Minute nicht (Kabel, Switch,
    NAS hängt). Das Fenster bleibt bedienbar, Listen und Knöpfe für das NAS sind leer bzw. gesperrt. Antwortet
    das NAS wieder, wird die Anzeige von selbst wieder grün.

<b>Windows lässt sich nicht sichern oder zurückspielen</b>
•  Meldung „Ruhezustand bzw. Schnellstart“ oder „nur lesend eingehängt“: Windows starten und ganz
    herunterfahren (Shift-Taste gedrückt halten + „Herunterfahren“ oder <tt>shutdown /s /f /t 0</tt>).
•  Mit BitLocker verschlüsselte Disks: Ein Disk-Image ist immer eine 1:1-Kopie. Dateien (Benutzerdaten,
    Partitionen, eigene Ordner) lassen sich mit dem Wiederherstellungsschlüssel nur lesend sichern
    (Kapitel <i>Datei-Backup</i>). Schreiben auf BitLocker (Backup zurückspielen, Windows anpassen, Software,
    Ordner senden) geht nicht – dafür BitLocker in Windows ausschalten.
•  „Wiederherstellungsschlüssel passt nicht zu …“: Schlüssel prüfen (zu dieser Partition, nicht von einem anderen
    Laufwerk) und im Gerätefenster neu hinterlegen.
•  „Agent-Stick zu alt für BitLocker“: Agent-Stick bzw. Netzwerkstart neu erstellen.

<b>Zieldisk zu klein</b>
•  Beim Zurückspielen <i>Für diese Disk anpassen</i> anhaken (Kapitel <i>Image zurückspielen</i>).
•  Passen die Daten nicht, nennt das Tool die Zahlen. Dann ist eine grössere Disk nötig.

<b>Nach dem Zurückspielen startet wieder der Agent statt Windows</b>
•  Der Agent-Stick steckt noch. Gerät herunterfahren, Stick abziehen, einschalten.

<b>Wake-on-LAN schaltet das Gerät nicht ein</b>
•  Im BIOS Wake-on-LAN einschalten. Bei Notebooks muss das Netzteil angeschlossen sein.
•  Das Netzwerkkabel muss stecken. Nach einem Stromausfall klappt es oft erst nach einmal Einschalten von Hand.

<b>Windows 11 zeigt „?“</b>
•  Agent-Stick neu erstellen und <i>Inventar neu einlesen</i>.

<b>Garantie-Abfrage klappt nicht</b>
•  Dell und HP: Ist der Schlüssel unter <i>Datei →Einstellungen … → Garantie-Abfrage</i> eingetragen?
•  Hat der Server Internet?
•  Meldung zum Hilfsprogramm: einmal <tt>sudo ./install.sh</tt> ausführen.
•  Sonst das Datum mit <i>Von Hand …</i> eintragen.

<b>Ein USB-Stick wird nicht angezeigt</b>
•  Neu einstecken und auf ⟳ (neu suchen) klicken.
•  Die Disk des Servers wird nie angezeigt. Das ist ein Schutz.

<b>Ein Stick ist plötzlich zu klein oder macht Fehler</b>
•  Beim Formatieren den <i>Schnelltest</i> wählen. Er erkennt gefälschte Sticks.

<b>Die Automatisierung startet nicht</b>
•  Steht in der Liste <i>Einstellungen unvollständig</i>? Im Reiter <i>Automatisierung</i> steht, was fehlt.
•  Steht lange <i>Image auf dem NAS wird geprüft …</i>? Das NAS antwortet nicht – Verbindung prüfen
    (<i>Datei →NAS-Verbindung …</i>). Die Automatisierung startet, sobald das NAS wieder antwortet.
•  Steht <i>pausiert</i>? Oben über der Geräteliste auf den roten Stopp-Knopf ■ klicken.
•  Steht <i>wieder aktiv in …</i>? Die Automatisierung lief schon. Häkchen <i>Auto</i> neu setzen, wenn sie sofort laufen soll.
•  Nach einem Fehler oder Esc: Gerät neu starten, dann startet sie neu.
•  Meldung „Agent zu alt“: Agent-Stick neu erstellen bzw. Netzwerkstart neu vorbereiten.
•  Meldung „Netzwerkkarte … ist von … nicht bekannt“: Der Agent meldet eine Netzwerkkarte, die zu diesem Gerät
    nicht erfasst ist – evtl. ein baugleiches Gerät mit gleicher Kennung ab Werk. Zum Schutz wird nichts gelöscht.
    Ist es dasselbe Gerät (z. B. anderer USB-Netzwerkadapter), das Gerät neu anschliessen.
•  Meldung „Zieldisk … nicht eindeutig“: Im Gerät stecken baugleiche Disks ohne Seriennummer. Zum Schutz wird
    nichts gelöscht – das Image von Hand zurückspielen.
•  Meldung „Zieldisk ist geschützt – nichts gelöscht“: Die Disk ist im Gerätefenster unter <i>Übersicht</i> → <i>Disks</i> als
    geschützt markiert. Andere Zieldisk wählen oder dort den Schutz aufheben.

<b>Name oder Windows-Schlüssel wurden nicht gesetzt</b>
•  Das geht nur bei einem Master-Image, das mit Sysprep vorbereitet wurde. Das Log sagt es.
•  Beim Zurückspielen von Hand steht dann im Ergebnis <i>Warnung beim Anpassen</i> statt <i>angepasst</i>.
    Die Automatisierung meldet in diesem Fall einen Fehler und startet das Gerät nicht neu.

<b>Beim Start: „Schlüssel für die Agent-Sticks nicht lesbar“</b>
•  Die Schlüsseldatei ist leer oder beschädigt. Das Tool ersetzt sie nicht von selbst, sonst lehnen alle
    Agent-Sticks ab.
•  Besser: Die genannte Datei aus einer Sicherung zurückholen (z. B. aus einem früheren Export der Einstellungen).
•  Sonst die Datei löschen und das Tool neu starten: Es erzeugt einen neuen Schlüssel. Danach alle Agent-Sticks
    neu erstellen und den Netzwerkstart neu vorbereiten (<i>Medien →Netzwerkstart (PXE) …</i>).

<b>Fehlermeldung „Hilfsprogramm … sudo-Regel“</b>
•  Auf dem Server einmal <tt>sudo ./install.sh</tt> im Tool-Ordner ausführen.

<b>Das Fenster reagiert nicht mehr oder das Tool stürzt ab</b>
•  Das Tool führt ein Absturz- und Hänger-Protokoll: <tt>~/.local/state/okula-recovery/absturz.log</tt>
    im Home des Benutzers, der das Tool gestartet hat (ältere Einträge in <tt>absturz.log.1</tt>).
•  Darin stehen Abstürze und Fehler mit Uhrzeit und Version. Reagiert das Fenster länger als 10 Sekunden nicht,
    steht dort, woran das Tool gerade hing, und danach, nach wie vielen Sekunden es wieder frei war.
•  Bei Hängern und Abstürzen die Uhrzeit notieren und die Datei der Projektleitung (Okuli) geben – damit lässt sich
    die Ursache finden, ohne zu raten."""),

    ("Projektübersicht", """<big><b>Projektstand ansehen und Rückmeldungen geben (Projektübersicht)</b></big>

Die Projektübersicht zeigt den ganzen Stand der Weiterentwicklung an einem Ort:
offene Tests am realen System, Bugs, Änderungen, Ideen, die offenen Punkte der letzten Übergabe
und die Aufträge (Prompts) mit ihrem Status. Zu jedem Eintrag lässt sich direkt eine Rückmeldung geben.

<b>Öffnen:</b>
1.  <i>Extras → Projektübersicht …</i> wählen.
2.  Der Browser (Firefox) öffnet die Seite <i>Projektübersicht – Okula Recovery Tool</i>.
    Ein weiterer Aufruf öffnet dieselbe Seite erneut.

<b>Was die Seite zeigt:</b>
•  <b>Oben</b> eine Übersicht mit Zählern: offene Tests je Abschnitt (offen, ✔ ok, ✖ Fehler),
    offene Bugs, Änderungen und Ideen, neue Rückmeldungen, „Als Nächstes“ und die Prompts mit Status.
•  Die Bereiche <i>Tests am realen System</i>, <i>Bugs</i>, <i>Änderungen</i>, <i>Ideen</i>,
    <i>Offene Punkte (Übergabe)</i>, <i>Prompts</i>, <i>Meine neuen Notizen</i> und
    <i>Rückmeldungen ohne Eintrag</i>. Jeder Bereich lässt sich einklappen.
•  Suchfeld und Filter (Art, Priorität, nur mit eigener Rückmeldung, nur neue, erledigte Tests ausblenden).

<b>Rückmeldungen geben</b> (werden sofort gespeichert, kurz erscheint „gespeichert“):
•  Tests: <i>✔ ok</i> oder <i>✖ Fehler</i> anklicken (nochmals klicken = leer) und einen Kommentar schreiben.
•  Bugs, Änderungen, Ideen: Kommentar, Wunsch-Priorität (🔴 🟡 ⚪) und Wunsch-Status
    (<i>als Nächstes</i>, <i>zurückstellen</i>, <i>streichen</i>, <i>erledigt</i>).
    Neben dem Eintrag steht der Wunsch zum Ist-Stand, zum Beispiel „Prio 🟡 → Wunsch 🔴“.
•  Offene Punkte und Prompts: Kommentar.
•  <i>Neue Notiz</i>: Art (Bug, Änderung, Idee, Frage) wählen, Text eingeben, auf <i>Neue Notiz</i> klicken.
    Notizen lassen sich ändern und löschen, solange sie nicht übernommen sind.

<b>Woher die Daten kommen:</b>
Die Seite liest bei jedem Laden die Doku im Projektordner (Repo), Ordner <tt>docs</tt>:
<tt>TESTS.md</tt>, <tt>AENDERUNGEN.md</tt>, <tt>UEBERGABE.md</tt> und <tt>prompts</tt>.
Standard ist <tt>~/recovery_tool_okula</tt>; ändern unter <i>Datei →Einstellungen … → Projektordner (Repo)</i>.
Nach <tt>git pull</tt> genügt auf der Seite der Knopf <i>Neu laden</i> – ohne Neustart des Tools.
Fehlt der Ordner, steht oben auf der Seite ein Hinweis.

<b>Wo die Rückmeldungen liegen:</b>
In <tt>~/.local/share/okula-recovery/projekt-rueckmeldungen.json</tt> (nicht im Repo, nur für den Benutzer lesbar).
Die Seite ändert <b>nie</b> die Doku. Erst die Projektleitung überträgt die Rückmeldungen in die Doku und
markiert sie als übernommen; sie erscheinen dann grau mit „übernommen TT.MM.“.
Eine neue Änderung daran macht sie wieder neu.
Ändert sich der Text eines Eintrags in der Doku, steht die alte Rückmeldung unter
<i>Rückmeldungen ohne Eintrag</i> – es geht nichts verloren.

<b>Sicherheit:</b>
Die Seite ist <b>nur auf diesem Rechner</b> erreichbar (127.0.0.1), nicht aus dem LAN.
Die Adresse enthält einen zufälligen Schlüssel, der bei jedem Start des Tools neu ist.
Nach einem Neustart des Tools die Seite daher über <i>Extras → Projektübersicht …</i> neu öffnen."""),

    ("Test-Fernsteuerung", """<big><b>Test-Fernsteuerung (für automatische Tests)</b></big>

Für Tests über Nacht lässt sich das laufende Tool ohne Klicks steuern – an VMs und am DEMO-PC.
Die Fernsteuerung löst dieselben Abläufe aus wie die Knöpfe; Rückfragen gelten nur als bestätigt,
wenn der Befehl das ausdrücklich sagt (<tt>--confirm</tt>).

<b>Einschalten</b> (Standard: aus):
•  Tool mit <tt>OKULA_STEUERUNG=1</tt> starten, oder
•  in <tt>~/.config/okula-recovery/config.json</tt> <tt>"remote_control": true</tt> eintragen und das Tool neu starten.

<b>Befehle</b> (im Terminal am Server, als derselbe Benutzer):
•  <tt>python3 -m okula_recovery.ctl status</tt> – Geräte, NAS, laufende Aufträge
•  <tt>… ctl device VM-Test</tt> – Inventar, Automatisierung, Verlauf
•  <tt>… ctl automation VM-Test on --confirm</tt> bzw. <tt>off</tt>, <tt>cancel</tt>
•  <tt>… ctl vm VM-Test start-agent</tt>, <tt>start</tt>, <tt>shutdown --confirm</tt>, <tt>poweroff --confirm</tt>
•  <tt>… ctl vm VM-Test snapshot create "vor Test"</tt>, <tt>revert "vor Test" --confirm</tt>, <tt>list</tt>
•  <tt>… ctl jobs</tt>, <tt>job 3</tt>, <tt>job 3 --wait --timeout 7200</tt>, <tt>job cancel 3</tt>, <tt>log tail 50</tt>
•  Werte nachschlagen: <tt>… ctl images Archiv</tt>, <tt>isos</tt>, <tt>templates</tt>, <tt>software</tt>

<b>Aufträge starten</b> (dieselben Prüfungen wie im Dialog; ohne Felder zeigt der Befehl alle Felder):
•  Installieren: <tt>… ctl job start install VM-Test --iso Windows/Win11_24H2.iso --target sda
    --edition "Windows 11 Pro" --account Okula --tweak Clean --software "VLC" --wait</tt>
•  Zurückspielen: <tt>… ctl job start restore VM-Test --image Archiv/Windows/clean-2026 --target sda
    --verify nein --wait</tt> (Danach anpassen: <tt>--customize ja --account …</tt>; Disk der VM zu klein:
    <tt>--way grow</tt> oder <tt>--way adapt</tt>)
•  Felder auch als JSON: <tt>--json '{"edition": "6", "swiss": "ja"}'</tt>. <tt>--wait</tt> wartet bis zum Ende
    und zeigt Ergebnis und Protokoll-Ende.
•  Meldet ein ferngesteuerter Auftrag später einen Fehler, erscheint kein Dialog: der Fehler steht im Verlauf
    des Geräts, im Tool-Protokoll und im Ergebnis des Auftrags.

<b>Oberfläche bedienen (Klicktests)</b> – nur mit <tt>"remote_ui": true</tt> in <tt>config.json</tt> (Standard aus;
danach das Tool neu starten). Bedient werden die Fenster selbst, nicht Maus oder Tastatur:
•  <tt>… ctl ui windows</tt> – offene Fenster und Dialoge mit Nummer; <tt>… ctl ui tree 1 --tiefe 3</tt> – Inhalt mit
    Pfad, z. B. <tt>Reiter Automatisierung/Häkchen Vorher Snapshot</tt>; Passwortfelder erscheinen als ***.
•  Fenster: Nummer, Teil des Titels oder <tt>zuletzt</tt>. Ziel: Pfad oder eindeutige Beschriftung; ist sie
    mehrdeutig, nennt die Meldung alle passenden Pfade.
•  <tt>ui click</tt>, <tt>ui toggle … on|off</tt>, <tt>ui set … Text</tt>, <tt>ui select … Zeile [--doppelklick]</tt>,
    <tt>ui tab</tt>, <tt>ui menu … "Datei/Beenden"</tt> bzw. Rechtsklick auf die gewählte Zeile, <tt>ui wait Text</tt>.
•  Beispiel: <tt>… ctl ui select 1 Geräte VM-Test --doppelklick</tt>, <tt>ui wait "Gerät – VM-Test"</tt>,
    <tt>ui tab "Gerät – VM-Test" Automatisierung</tt>, <tt>ui toggle "Gerät – VM-Test" "Vorher Snapshot" on</tt>;
    erscheint eine Rückfrage: <tt>ui tree zuletzt</tt> lesen, dann <tt>ui click zuletzt OK</tt>.
•  Öffnet ein Klick eine Rückfrage, antwortet der Befehl trotzdem sofort und zeigt die offenen Fenster.
•  Ob ein Klick ein echtes Gerät betrifft, ist hier nicht erkennbar – darum die eigene Freigabe. Jede Aktion steht
    im Tool-Protokoll („(Fernsteuerung) Klick …“).

<b>Gut zu wissen:</b>
•  Ändern lassen sich nur VMs (Ordner <i>Virtuelle Maschinen</i>) und der DEMO-PC. Echte Geräte nur lesen –
    ausser <tt>"remote_real_devices": true</tt> in <tt>config.json</tt>.
•  Jeder ändernde Befehl steht im Verlauf des Geräts mit dem Zusatz „(Fernsteuerung)“.
•  Die Verbindung läuft nur lokal über eine Datei im Benutzerordner, nicht über das Netzwerk.
    Schlüssel und Passwörter geben die Befehle nie aus; <tt>ui tree</tt> zeigt, was im Fenster steht
    (ausser Passwortfeldern).
•  Disk-Image erstellen, Backup und Backup zurückspielen lassen sich noch nicht über die
    Fernsteuerung starten, nur ansehen und abbrechen."""),
    ("Tastenkürzel", """<big><b>Tastenkürzel</b></big>

<tt>F1        </tt>  Diese Anleitung
<tt>Ctrl+F    </tt>  In der Anleitung suchen
<tt>Esc       </tt>  Suche leeren, sonst Anleitung bzw. Dialog schliessen
<tt>Ctrl+N    </tt>  NAS-Verbindung
<tt>Ctrl+O    </tt>  Gewähltes Gerät öffnen
<tt>Ctrl+1…4  </tt>  Hauptreiter Geräte · Images &amp; OS · Backups · NAS-Dateien
<tt>F5        </tt>  Images aktualisieren
<tt>F11       </tt>  Vollbild ein / aus
<tt>Ctrl+Q    </tt>  Beenden

<b>Im Reiter „Dateien“</b>
<tt>Doppelklick</tt>  Ordner öffnen
<tt>Backspace </tt>  Eine Ebene zurück
<tt>F2        </tt>  Umbenennen
<tt>Entf      </tt>  Löschen"""),

    ("Demo-Gerät", """<big><b>Das Tool vorführen (Demo-Gerät)</b></big>

Zum Vorführen gibt es ein Gerät, das es gar nicht gibt: den <b>DEMO-PC</b>.
Die Vorführung braucht <b>kein NAS</b>. Alle Demo-Daten liegen lokal auf dem Server im
<b>Demo-Speicher</b> – das NAS wird weder gelesen noch beschrieben, auch wenn es verbunden ist.

<b>Ablauf:</b>
1.  <i>Extras → Demo-Gerät (Vorführung)</i> anhaken.
2.  Nach ein paar Sekunden steht im Reiter <i>Geräte</i> <i>DEMO-PC</i> mit grünem Punkt.
    Im Reiter <i>Images &amp; OS</i> erscheint der Bereich <i>Demo (lokal, nicht auf dem NAS)</i> –
    auch wenn „NAS nicht verbunden“ steht. Das ist bei der Vorführung normal.
3.  Jetzt lässt sich alles zeigen: Disk-Image erstellen, Image prüfen, zurückspielen, Automatisierung,
    Backup erstellen und zurückspielen, Ordner senden, Windows anpassen, Software installieren (Beispiele aus der
    Bibliothek im Demo-Speicher), Inventar exportieren.
    Ein Auftrag dauert knapp eine Minute (<i>Windows anpassen</i> nur ein paar Sekunden; am DEMO-PC wird
    nichts abgelegt).

<b>Fertige Demo-Images</b> (im Bereich <i>Demo</i>):
•  <i>DEMO-Master-Win11</i>: als Master-Image markiert (★). <i>Image prüfen …</i> ergibt ✔.
    Damit lassen sich Zurückspielen und die Automatisierung vorführen.
•  <i>DEMO-Image-beschaedigt</i>: absichtlich beschädigt. <i>Image prüfen …</i> ergibt ✖ und nennt die Datei.
•  Rechtsklick auf <i>Demo (lokal, nicht auf dem NAS)</i> → <i>Alle Images im Ordner prüfen …</i>
    zeigt die Zusammenfassung, zum Beispiel „3 Images geprüft: 2 ✔, 1 ✖“.
•  Für <i>Ordner senden</i> gibt es Beispiele: unter Software zwei Ordner und eine Datei, Test Files und drei
    Projekte unter Content.
•  Für <i>Software installieren</i> liegen drei erfundene Beispiel-Installer in der Software-Bibliothek des
    Demo-Speichers (zwei „bereit“, einer „Parameter fehlt“). <i>Extras → Software-Bibliothek …</i> zeigt bei
    laufendem Demo-Gerät diese Bibliothek – laden, bearbeiten und löschen verändern das NAS nicht. Auswahl und
    Auftrag lassen sich zeigen; am DEMO-PC wird nichts installiert, der Auftrag meldet „fertig“.

<b>Einen Fehler zeigen:</b>
<i>Extras → Demo: nächster Auftrag mit Fehler</i>. Der nächste Auftrag bricht ab, der Balken wird rot.

<b>Demo-Daten zurücksetzen</b>
<i>Extras → Demo-Daten zurücksetzen …</i> löscht den Demo-Speicher (nach Rückfrage).
Beim nächsten Einschalten entsteht der Ausgangszustand mit den zwei fertigen Demo-Images neu.

<b>Gut zu wissen:</b>
•  Der DEMO-PC fasst nichts an. Es gibt keine echte Disk dahinter.
•  Andere Geräte im Netzwerk merken nichts davon.
•  Demo-Images lassen sich nur auf den DEMO-PC zurückspielen, echte Images nie auf den DEMO-PC.
    Ebenso bei den Backups.
•  Zum Beenden das Häkchen wieder entfernen. Der Bereich <i>Demo</i> verschwindet,
    die Demo-Daten bleiben für die nächste Vorführung.
•  Liegen noch alte Demo-Images auf dem NAS (von früher), sind sie ausgeblendet.
    Rechtsklick auf den Hinweis → <i>Alte Demo-Images vom NAS löschen …</i>"""),
]
