# Tests – Archiv

Aus [TESTS.md](TESTS.md) verschoben bei der Sichtung am 09.12.2026 (Lese-Agent, geprüft von Okuli, Freigabe Dominik).
„überholt“ = Funktion später ersetzt/entfernt; „doppelt“ = derselbe Schritt steht in einem späteren Abschnitt
von TESTS.md. Zeilennummern = Stand TESTS.md vor der Sichtung (Commit ca21d02).

## Belege der Sichtung (E = in TESTS.md als „✔ belegt“ abgehakt, Ü = überholt, D = doppelt → spätere Zeile)

Pfeile bei D: Der spätere Abschnitt zählt.

- **Vorbereitung:** E 15, 17. NAS und Netzwerkstart laufen produktiv (✔ 09.12. Z. 129–132, ✔ 08.12. Z. 1140–1149).
- **1:** E 104. Z. 25: Disk-Image erstellen und zurückspielen sind A,R.
- **2:** E 109, 113, 114. Z. 58 (WoL R 05.11.), Z. 226 (✔ 06.11.), Z. 32.
- **3:** E 121 (Z. 43). Ü 119: Audit-Modus kommt jetzt über I-038 (Abschnitt 17). D 120→377, 122/123/125→378, 126→975.
- **5:** E 137, 142, 144, 149 (Z. 30, 45, 152–157). D 139→963, 141→180, 146→940, 148→890.
- **7:**
  - E 168–170, 173–177, 181–185, 187, 192, 194, 197, 198. Belege: Z. 38, 46, 49–53, 64–67, 331; B-007 ✔ Z. 323.
  - Ü 171: Ä-045 ersetzt „Neu starten“.
- **8:** E 202, 204. Z. 33 R und Z. 30.
- **9:** E 215, 218, 219. Z. 32 und Z. 35.
- **11:** E 259, 263, 270, 273, 275 (Z. 35, 306–312). D 278→377.
- **14:** D 332→1102. Gleicher Schritt „Stick abziehen“.
- **15:** E 349. Der Befund trat nicht auf (✔ 11.11. Z. 346).
- **16:** E 354. Direktinstallation ist bestätigt (Z. 78–81).
- **17:** E 380. Direktinstallation ohne Audit-Häkchen ist bestätigt.
- **19:**
  - E 391, 394, 396, 398, 403. Vorlage Clean, Protokoll ohne Fehler (Z. 80).
  - Ü 417: alter Stick.
- **22:** Ü 484 (alter Stick). D 483→975.
- **23:**
  - E 501, 506. Direktinstallation mit Software (Z. 78).
  - Ü 525 (alter Stick).
  - D 499→811, 520→1164, 521→892, 526→1089.
- **25:**
  - E 585, 587 (Z. 68, Ä-043 A).
  - Ü 564. Vor-Ä-041-Auswahl; Entscheid Z. 97.
  - D 566→813/816, 568→828.
- **26:**
  - E:
    - 600, 625, 647, 649 (Clean/Startmenü/Widgets, bestätigt Z. 78–81).
    - 715, 718, 720, 723, 727, 730, 734, 736 (B-020).
    - 749, 753, 754, 756, 763, 766 (B-021).
  - Ü:
    - Ä-042 alt: 598, 603, 605, 608, 611, 616, 618.
    - B-017: 639, 645.
    - B-018: 661, 663, 666, 668, 671, 677.
    - B-019: 686, 688, 690, 691, 694, 696, 699, 700, 703, 706.
    - Z. 681–682 sagt „abgelöst durch B-020, nicht mehr prüfen“.
    - B-017 und B-018 sind durch B-020 und B-022 ersetzt.
  - D: 612→736, 642→723, 652→730, 655→675→736.
- **27:** E 775, 784, 789, 791. Okuli nutzt den Gastagent an VM-Win11-clean bereits.
- **Ä-045:** Ü 855 (alter Stick; Entscheid Z. 97).
- **Ä-046:** E 862, 866, 867, 870, 872, 875, 877, 879. Z. 78–79 bestätigt „Direktinstallation mit Software + Anpassen“; noch offen: Zurückspielen und Automatisierung (Z. 81).
- **B-022:** E 910, 912, 917, 922, 925 (Bereitstellungspaket existiert, Z. 80). Ü 900, 903, 905, 907 (Stand „ohne Bereitstellungspaket“).
- **I-012:** Ü 995 (alter Stick).
- **Ä-051:** E 1069, 1071, 1073 (✔ 09.12. Z. 130–132). Ü 1083 (alter Stick).
- **B-030:** E 1125. Images, Backup und ISO laufen im Alltag (B-036 am 09.12. von Dominik gemeldet).
- **Ä-048 Teil 1:** E 1156, 1162 (Z. 78, 132). Ü 1171: der Pfad „ohne Bereitstellungspaket“ ist überholt.
- **Ä-048 Teil 2:** E 1177, 1184, 1186, 1200 (Alltag, Z. 43, 64). D 1187→1239.
- **Ä-054 Paket 1:** Ü 1260, 1261, 1264, 1265. Verhalten unverändert, durch 1168 Tests und spätere Abschnitte abgedeckt (Vorgabe im Auftrag).


## 3. Master-Image (Anleitung: [MASTER-IMAGE.md](MASTER-IMAGE.md))

<!-- Z. 119, überholt -->
- [ ] Referenzgerät: Audit-Modus (Ctrl+Shift+F3), Programme, BitLocker aus, `sysprep /generalize /oobe /shutdown`
<!-- Z. 120, doppelt -->
- [ ] Ohne Windows zu starten mit dem Agent-Stick „Disk-Image erstellen“
<!-- Z. 122, doppelt -->
- [ ] Auf ein **anderes** Gerät zurückspielen, „Danach anpassen“ an → Log: „Windows (Master) – Name/Key gesetzt“
<!-- Z. 123, doppelt -->
- [ ] Erster Start: keine Fragen (bzw. nur Konto, falls leer), **Computername** = Gerätename (max. 15 Zeichen),
      **Region** de-CH / Tastatur Schweiz / Zeitzone Zürich, **Aktivierung** mit Key bzw. BIOS-Key
<!-- Z. 125, doppelt -->
- [ ] Lokales Konto: Anmelden ohne Passwort → Windows verlangt neues Passwort
<!-- Z. 126, doppelt -->
- [ ] Gegenprobe: normales (nicht generalisiertes) Image mit „Danach anpassen“ → Log „nicht mit Sysprep vorbereitet“, Windows unverändert

## 7. Allgemein

<!-- Z. 171, überholt -->
- [ ] Ä-028: Symbole Neu starten / Herunterfahren unter der Geräteliste und im Gerätefenster – Tooltip, Rückfrage, nur aktiv bei verbundenem Gerät; Menü Tools ohne „Gerät herunterfahren“; Symbole auch im dunklen Design sichtbar

## 19. Windows anpassen (I-039)

<!-- Z. 417, überholt -->
- [ ] Alter Agent (Stick vor I-039) → Meldung „Agent zu alt …“

## 22. Einstellungen aus dem Audit-Modus (Ä-040)

<!-- Z. 484, überholt -->
- [ ] Gegenprobe alter Agent-Stick: Log „… Taskleiste nicht übernommen: Agent zu alt“, Name/Key trotzdem gesetzt
<!-- Z. 483, doppelt -->
- [ ] Gegenprobe normales Image (ohne Sysprep): Log „nicht mit Sysprep vorbereitet“, Windows unverändert

## 23. Software installieren (I-020)

<!-- Z. 525, überholt -->
- [ ] Alter Agent-Stick: Zurückspielen mit Software → „Zurückgespielt, aber Software nicht übertragen: Agent zu alt …“
<!-- Z. 499, doppelt -->
- [ ] Programm mit „Parameter fehlt“: in *OS installieren …* nicht ankreuzbar (ausgegraut); in der Software-Bibliothek
      Parameter eintragen → danach „bereit“ und wählbar; *Nur von Hand* → nicht wählbar
<!-- Z. 520, doppelt -->
- [ ] Programm mit falschen Parametern (wartet auf Eingabe) → nach 60 min „FEHLER … abgebrochen“, die übrigen laufen
<!-- Z. 521, doppelt -->
- [ ] **Automatisierung**: Schritt *Anpassen* mit Software → Auswahl bleibt nach Tool-Neustart und in Vorlagen;
      Durchlauf → Log nennt die Programme, Verlauf mit „Software: …“
<!-- Z. 526, doppelt -->
- [ ] DEMO-PC: Liste zeigt drei Beispiel-Installer (zwei bereit, einer „Parameter fehlt“), Zurückspielen mit
      Software → Auftrag „fertig“

## 25. Software-Bibliothek (Ä-041)

<!-- Z. 564, überholt -->
- [ ] Gespeicherte Auswahl aus der Zeit vor Ä-041 (Automatisierung/Vorlage mit z. B. `vlc-3.0.24-win64.exe`) →
      nach dem Laden von VLC in die Bibliothek wird sie zu `vlc-3.0.24` aufgelöst
<!-- Z. 566, doppelt -->
- [ ] Ein Auftrag mit Software (z. B. Zurückspielen mit *Danach anpassen*) → am Gerät
      `C:\ProgramData\Okula\Software\vlc-3.0.24\…`, Installation wie in Abschnitt 23
<!-- Z. 568, doppelt -->
- [ ] **Demo:** Demo-Gerät an, *Extras → Software-Bibliothek …* → Text oben nennt „Ablage: Demo (lokal, nicht auf dem NAS)“, drei
      Beispiel-Einträge; laden/löschen dort ändert das NAS nicht

## 26. Win11 clean (Ä-042)

<!-- Z. 598, überholt -->
- [ ] Vor dem Senden in Windows (PowerShell als Administrator) `Get-AppxPackage -AllUsers | Select Name | Sort Name`
      festhalten; Startmenü fotografieren (Platzhalter WhatsApp, LinkedIn, Clipchamp …)
<!-- Z. 603, überholt -->
- [ ] Neustart, anmelden → **Startmenü** zeigt nur Edge, Explorer, Einstellungen und die vorhandenen Rechner, Editor,
      Fotos, Paint, Snipping Tool, Terminal – keine Werbe-Kacheln (WhatsApp, LinkedIn, Adobe Express, Clipchamp …)
<!-- Z. 605, überholt -->
- [ ] `C:\Windows\Temp\okula-windows-anpassen.log`: „ok Startmenü: Werbe-Kacheln entfernen (Windows 11) (Richtlinie
      ConfigureStartPins gesetzt (Policy CSP) …)“ – steht dort „Gruppenrichtlinie … gesetzt“ oder FEHLER, Text notieren;
      „Wiederinstallation …“ nennt die Edition („wirkt bei Professional nicht“); Ende „N ok, M mit Fehler“
<!-- Z. 608, überholt -->
- [ ] **Bing Search:** Zeile „Store-Apps entfernen: Bing (Wetter, News, Bing Search …)“ – steht dort
      `Microsoft.BingSearch … entfernt`, „nicht vorhanden“ oder ein FEHLER? (klärt, ob die App später nachgeladen wurde
      oder die Entfernung scheiterte)
<!-- Z. 611, überholt -->
- [ ] Aufgabenplanung: Aufgabe „Okula Windows anpassen Nachlauf“ vorhanden, `C:\ProgramData\Okula\okula-windows-anpassen-nachlauf.ps1` vorhanden
<!-- Z. 616, überholt -->
- [ ] **Neustart** und erneut anmelden → Startmenü unverändert sauber, keine neuen Werbe-Apps; selbst eine App anheften,
      abmelden, anmelden → bleibt angeheftet (nur ab 24H2 mit KB5062660; sonst setzt Windows die Liste neu – notieren)
<!-- Z. 618, überholt -->
- [ ] **Neuer Benutzer** anlegen und anmelden → gleiches Startmenü, keine Werbe-Apps
<!-- Z. 639, überholt -->
- [ ] Vorlage **„Clean“** (Widgets und Startmenü an) → senden → Neustart, anmelden → **Startmenü** zeigt nur die festen
      Kacheln (Edge, Explorer, Einstellungen und die vorhandenen Rechner, Editor, Fotos, Paint, Snipping Tool, Terminal) –
      kein WhatsApp, Adobe Express, LinkedIn
<!-- Z. 645, überholt -->
- [ ] Protokoll „ok Startmenü: Werbe-Kacheln entfernen (Windows 11) (Gruppenrichtlinie ConfigureStartPins gesetzt
      (Datei C:\ProgramData\Okula\StartPins.json) …)“
<!-- Z. 661, überholt -->
- [ ] Vorher (Gastagent oder Regedit): unter `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Group Policy\Scripts\Startup`
      und `…\Group Policy\State\Machine\Scripts\Startup` Einträge mit `Script = okula-software.cmd` notieren
<!-- Z. 663, überholt -->
- [ ] *Startmenü: Werbe-Kacheln entfernen (Windows 11)* senden → Neustart → mit dem **bestehenden** Konto anmelden →
      Startmenü zeigt die festen Kacheln (Edge, Explorer, Einstellungen, Rechner, Editor, Fotos, Paint, Snipping Tool,
      Terminal)
<!-- Z. 666, überholt -->
- [ ] Im Profil `C:\Users\<Konto>\AppData\Local\Packages\Microsoft.Windows.StartMenuExperienceHost_cw5n1h2txyewy\LocalState`
      liegt `start2.bin.okula-<Datum-Zeit>` (Sicherung) und eine neue `start2.bin`
<!-- Z. 668, überholt -->
- [ ] Protokoll „ok Startmenü: Werbe-Kacheln entfernen (Windows 11) (… gilt für neue Konten und – einmalig
      zurückgesetzt – für bestehende: Startmenü von N Profil(en) zurückgesetzt …)“ – N = Anzahl Konten mit Startmenü;
      kein FEHLER
<!-- Z. 671, überholt -->
- [ ] Protokoll „ok Startskript und Gruppenrichtlinie aufräumen“ **ohne** InvalidCastException, mit Hinweis
      „… Eintrag/Einträge von Okula-Startskripten in der Registrierung entfernt“; danach unter beiden Schlüsseln oben
      **keine** Einträge mit `okula-*` mehr (auch nicht `okula-software.cmd` von früher); übrige Einträge (falls
      vorhanden) lückenlos 0, 1, …
<!-- Z. 677, überholt -->
- [ ] Danach *Software installieren …* (z. B. Gasttools) → Neustart → Protokoll `okula-software.log` Zeile „ok
      Startskript und Gruppenrichtlinie aufgeräumt“, Registry wieder ohne `okula-*`-Einträge
<!-- Z. 686, überholt -->
- [ ] Vorher (Regedit oder Gastagent): `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\CurrentVersion\Winlogon` –
      `SyncForegroundPolicy` vorhanden? Wert notieren: ______ (Snapshot „frisch“: vermutlich nicht vorhanden)
<!-- Z. 688, überholt -->
- [ ] Log beider Aufträge im Tool: „Die Anmeldung wartet beim nächsten Start, bis das Startskript fertig ist …“, kein
      „Hinweis: Die Anmeldung wartet nicht …“; im Agent-Bildschirm/-Log „SyncForegroundPolicy gesetzt“
<!-- Z. 690, überholt -->
- [ ] Beim Start „Bitte warten“, bis die Skripte fertig sind; erst dann erscheint die Anmeldung. Dauer notieren: ______
<!-- Z. 691, überholt -->
- [ ] Ereignisanzeige (System, Quelle GroupPolicy bzw. Sicherheit): Ereignis **5016** (Scripts-Erweiterung) bzw. Ende
      der Okula-Protokolle **vor** der interaktiven Anmeldung **4624** (Typ 2); `okula-windows-anpassen.log` und
      `okula-software.log` beginnen vor der Anmeldung
<!-- Z. 694, überholt -->
- [ ] Ohne weiteren Neustart: Startmenü zeigt die festen Kacheln (kein WhatsApp, Adobe Express, LinkedIn …), **kein
      Wetter** in der Taskleiste, **kein Sperrbildschirm**
<!-- Z. 696, überholt -->
- [ ] Protokoll Startmenü-Zeile ohne „beim Lauf angemeldet“; geplante Aufgabe „Okula Windows anpassen Nachlauf“ mit
      Auslöser *Bei Anmeldung* (30 min Verzögerung) – Protokollzeile „30 min nach der ersten Anmeldung“ (ohne „einmalig
      um …“, weil niemand angemeldet war)
<!-- Z. 699, überholt -->
- [ ] Nach 30 min: Nachlauf gelaufen (Protokoll „Nachlauf … Ende“), Aufgabe verschwunden
<!-- Z. 700, überholt -->
- [ ] Danach `SyncForegroundPolicy` wie vorher (nicht vorhanden bzw. alter Wert); Protokoll „Startskript und
      Gruppenrichtlinie aufräumen (… SyncForegroundPolicy entfernt wie vorher …)“; `C:\Windows\System32\GroupPolicy`
      ohne `SyncForegroundPolicy.okula-nachher`; nächster Neustart ohne „Bitte warten“
<!-- Z. 703, überholt -->
- [ ] Gegenprobe Fehlerfall: VM hart ausschalten (nicht herunterfahren), mit Agent starten, *Windows anpassen* senden →
      Log „Hinweis: Die Anmeldung wartet nicht auf das Startskript (… nicht sauber geschlossen …)“, Windows startet
      normal; oder Meldung „Ruhezustand bzw. Schnellstart“ (dann ist dieser Teil nicht prüfbar)
<!-- Z. 706, überholt -->
- [ ] Optional angemeldet (nur wenn die Anmeldung doch vorher erscheint): Protokoll nennt „<Konto> beim Lauf angemeldet
      – Startmenü dort nicht zurückgesetzt …“ und beim Nachlauf „einmalig um HH:MM“; nach Abmelden und Nachlauf
      „Startmenü von 1 Profil(en) einmalig zurückgesetzt“
<!-- Z. 612, doppelt -->
- [ ] **Nach 1 h** (angemeldet bleiben): Protokoll „Windows anpassen – Nachlauf nach der Anmeldung: Start … Nachlauf
      Ende“; Aufgabe und Datei weg; `Get-AppxPackage -AllUsers` ohne WhatsApp, LinkedIn, Outlook (neu), Teams,
      Clipchamp, Dev Home, Bing Search, Widgets …; Rechner, Editor, Paint, Fotos, Snipping Tool, Terminal, Edge, Store,
      Kamera unverändert
<!-- Z. 642, doppelt -->
- [ ] Registrierung `HKLM\SOFTWARE\Policies\Microsoft\Windows\Explorer`: `ConfigureStartPins` = 1 (REG_DWORD),
      `ConfigureStartPinsJSON` = `C:\ProgramData\Okula\StartPins.json` (REG_EXPAND_SZ); Datei vorhanden, lesbares JSON,
      bleibt auch nach dem Nachlauf (nach 1 h) erhalten
<!-- Z. 652, doppelt -->
- [ ] Erste Zeile „Startskript und Gruppenrichtlinie aufräumen“ ist **ok** (ggf. mit Hinweis „leerer Ordner
      Machine\Scripts\Startup bleibt …“), kein FEHLER „wird gerade verwendet“; `C:\Windows\System32\GroupPolicy\Machine\Scripts\scripts.ini`
      weg bzw. ohne `okula-windows-anpassen`
<!-- Z. 655, doppelt -->
- [ ] Selbst eine App anheften, abmelden, anmelden → bleibt angeheftet (`applyOnce`)
<!-- Z. 675, doppelt -->
- [ ] Selbst eine App anheften, abmelden, nach dem Nachlauf (1 h) bzw. Neustart wieder anmelden → bleibt angeheftet
      (Nachlauf setzt nichts zurück)

## Ä-045 Neustart-Knöpfe

<!-- Z. 855, überholt -->
- [ ] Mit altem Agent-Stick: Rückfrage nennt „Agent zu alt …“

## B-022 Startmenü auf neu installiertem Windows, Protokoll der Direktinstallation

<!-- Z. 900, überholt -->
- [ ] Direktinstallation mit *Windows anpassen* „Clean“: Vorschau bzw. Log des Auftrags mit „Hinweis Startmenü:
      Microsoft schaltet die Gruppenrichtlinie … stufenweise frei …“; Tooltip *Startmenü: Werbe-Kacheln entfernen*
      nennt dasselbe
<!-- Z. 903, überholt -->
- [ ] Protokoll `okula-windows-anpassen.log`: Startmenü-Zeile mit Status **„Hinweis“** (nicht „ok“), „Wirkung nicht
      sicher – …“; letzte Zeile „Ende: N ok, 1 mit Hinweis, 0 mit Fehler“
<!-- Z. 905, überholt -->
- [ ] Erste Anmeldung: Startmenü notieren (feste Kacheln oder Standard-Layout) – beides ist mit dem Hinweis ehrlich
      gemeldet; bei Standard-Layout gilt der Befund von B-022 weiter
<!-- Z. 907, überholt -->
- [ ] *Image zurückspielen* → *Danach anpassen* bzw. *Windows anpassen …* am Gerät: Log „Vor dem Windows-Start
      gesetzt: Startmenü-Richtlinie …, sofern Windows die Richtlinie annimmt“, danach „Hinweis Startmenü: …“

## I-012 BitLocker entsperren (nur lesend, Datei-Backup)

<!-- Z. 995, überholt -->
- [ ] Mit **altem** Stick: *Backup erstellen …* → Schlüssel eingeben → „Agent-Stick zu alt für BitLocker – neuen
      Stick erstellen“

## Ä-051 Ordner senden: Software wie Content

<!-- Z. 1083, überholt -->
- [ ] Alter Agent-Stick (vor Ä-051) mit einer einzelnen Datei → Meldung „Agent zu alt für einzelne Dateien aus
      Software …“, Desktop unverändert; nur Ordner → geht

## Ä-048 Teil 1 Robustheit Agent und Windows-Skripte, B-023, B-024

<!-- Z. 1171, überholt -->
- [ ] Dasselbe ohne Bereitstellungspaket: beide Zeilen weiter „Hinweis“ mit Pro-Text

## Ä-054 Paket 1 toter Code

<!-- Z. 1260, überholt -->
- [ ] Tool startet, Geräte, Images und OS-Ordner erscheinen; Ordnerfarben (Archiv, OS, Geräte) wie vorher
<!-- Z. 1261, überholt -->
- [ ] *Windows anpassen* und *Software installieren* zusammen an ein Gerät senden: beide laufen, Protokoll
      `C:\Windows\Temp\okula-windows-anpassen.log` ohne Fehler, Gruppenrichtlinie danach aufgeräumt (keine
      `okula-*.cmd` mehr im Startup-Ordner)
<!-- Z. 1264, überholt -->
- [ ] Demo-Gerät einschalten: Bereich „Demo (lokal …)“ mit Software-Bibliothek wie bisher; *Demo-Daten zurücksetzen*
<!-- Z. 1265, überholt -->
- [ ] *Extras → Software-Bibliothek*: Installer hinzufügen, Typ wird erkannt wie bisher

## 5. Automatisierung (Plan: [AUTOMATISIERUNG.md](AUTOMATISIERUNG.md))

<!-- Z. 139, doppelt -->
- [ ] **Esc am Gerät** → abgebrochen, Gerät bleibt im Agent; erst nach Neustart wieder Countdown
<!-- Z. 141, doppelt -->
- [ ] Danach: Häkchen aus, Liste „wieder aktiv in 3 Tagen“; Verlauf mit allen Schritten
<!-- Z. 146, doppelt -->
- [ ] **Backup vorher – ganze Disk** → Disk-Image der alten Disk im Reiter Images, erst danach wird zurückgespielt
<!-- Z. 148, doppelt -->
- [ ] Vorlage speichern („Schulungs-PC“), bei zweitem Gerät anwenden, Zieldisk dort wählen

## 11. Snapshots der VMs (I-001 Auftrag 4)

<!-- Z. 278, doppelt -->
- [ ] **Master-Ablauf** ([MASTER-IMAGE.md](MASTER-IMAGE.md)): Windows in der VM einrichten → herunterfahren →
      Snapshot **„vor Sysprep“** → Sysprep → Einschalten und Agent starten → Disk-Image → zurück zu „vor Sysprep“ →
      Windows startet wieder im eingerichteten Zustand (nicht in der Ersteinrichtung)

## 14. Stick fertig und Prüfung am Schluss (Ä-038)

<!-- Z. 332, doppelt -->
- [ ] Stick während des Baus abziehen (z. B. bei „Live-System wird kopiert“) → rotes Fenster „Stick nicht fertig“
      mit „Stick wurde während des Schreibens abgezogen – Stick neu erstellen.“ und „Stick nicht verwenden – neu
      erstellen.“, Knopf „Schliessen“; Balken „Fehlgeschlagen“, Log bleibt

## Ä-048 Teil 2 Robustheit Tool und Oberfläche

<!-- Z. 1187, doppelt -->
- [ ] *Ordner senden …* bei schreibgeschütztem NAS: Meldung „Ordner „Verteilen“ auf dem NAS nicht nutzbar …“ statt
      nichts
