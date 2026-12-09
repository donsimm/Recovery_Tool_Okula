# B-035 – Gerätefenster friert ein: NAS-Zugriffe im Hauptthread

Status: freigegeben 09.12.2026 (Dominik: „ja, starte B-035“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag B-035 in `docs/AENDERUNGEN.md` (gezielt: `grep -n "B-035"`).
Code über den Graphen erschliessen (`graphify callers is_demo_path`, `graphify callers restorable_images`,
`graphify outline okula_recovery/demostore.py`), dann gezielt lesen. Eigene Kopie, Branch `agent/B-035`;
nicht pullen, nicht pushen. Keine Unteragenten. Parallel läuft Paket 6b (Dialoge, `uikit.run_async`) – dessen
Dateien (`*_dialog*.py`, `uikit.py`) nicht anfassen.

## Befund (Absturzprotokoll 09.12. 11:11, 38 s Hänger, während ein Image aufs NAS geschrieben wurde)

Hauptthread: `ui._on_device_activated` → `open_device` → `DeviceWindow.__init__` (device_window.py ~199) → `refresh`
(~367) → `AutomationTab.refresh` (~379) → `MainWindow.restorable_images` (ui.py ~3347) → `demostore.allowed_images`
→ `allowed` → `is_demo_path`: `Path(path).resolve()` macht je Image mehrere `lstat` auf dem SMB-Mount. Kernel-Wartegrund
des Hauptthreads: `compound_send_recv` / `wait_for_response` (CIFS).

## Ziel

Doppelklick auf ein Gerät öffnet das Fenster sofort, auch wenn das NAS langsam ist.

## Anforderungen

1. `demostore.is_demo_path` ohne Dateisystem-Zugriff auf den geprüften Pfad: Pfad nur textuell normalisieren
   (`os.path.abspath`/`normpath`), mit dem Demo-Speicher vergleichen. Den Demo-Speicher (lokal) einmal auflösen und
   sowohl aufgelöst als auch unaufgelöst vergleichen, damit ein Symlink im Demo-Pfad weiter erkannt wird.
   Sicherheitsziel bleibt: Demo-Daten nie für echte Geräte, echte Daten nie fürs Demo-Gerät – mit Tests belegen
   (u. a. `..` im Pfad, Pfad, der nur mit demselben Präfix beginnt wie `demo`, z. B. `demo2`).
2. Den restlichen Weg beim Öffnen des Gerätefensters (`DeviceWindow.__init__`/`refresh`, `AutomationTab.refresh`,
   `restorable_images`, `root_for`) auf weitere **synchrone** Dateisystem-Zugriffe auf das NAS im Hauptthread prüfen
   (`resolve`, `exists`, `is_file`, `stat`, `iterdir`, `open`). Kleine, sichere Fälle beheben (aus dem Cache des
   Image-Baums lesen statt neu abfragen); grössere nur in der Rückmeldung auflisten, nicht umbauen.
3. Test, der belegt, dass `restorable_images`/`allowed_images` für eine Liste von Images **keinen** Dateisystem-Zugriff
   macht (z. B. `Path.resolve`/`os.stat` per `mock.patch` mit Fehler belegen).

## Nicht Teil dieses Auftrags

- Kein Umbau auf Hintergrundthreads im Gerätefenster, keine anderen Fenster, keine Texte.
- `docs/AENDERUNGEN.md` **nicht** ändern (macht die Projektleitung).

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Hilfe (F1) nicht betroffen

## Abschluss

1. Ein Commit `B-035: Gerätefenster ohne NAS-Zugriff im Hauptthread`, **nur lokal** auf `agent/B-035`.
   Nur eigene Dateien committen (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit <hash>)`.
3. Abschlussmeldung: Ursache/Änderung, weitere gefundene Stellen (behoben/nur gemeldet), Commit, Testergebnis,
   Prüfschritt am Server, 3–6 Zeilen Protokolltext für `AENDERUNGEN.md` und einen Prüfpunkt für `TESTS.md`.
