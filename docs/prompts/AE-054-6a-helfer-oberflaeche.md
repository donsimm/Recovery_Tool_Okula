# Ä-054 Paket 6a – Helfer Oberfläche (ohne Hintergrundarbeit)

Status: freigegeben 09.12.2026 (Dominik: „ja, starte so“ – 6a sonnet, 6b Hintergrundarbeit danach mit opus)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md`. Dann **nur diese Befunde** in `docs/review-2026-12-08/A-oberflaeche.md`, gezielt
(Grep nach `^| 4.1 |` usw., nie die ganze Datei): **4.1, 4.3, 4.4, 4.5, 4.10, 6.1, 6.3**.
Code über den Graphen erschliessen (`graphify outline <datei>`, `graphify def NAME`, `graphify callers NAME`),
dann gezielt lesen. Eigene Kopie, lokaler Branch `agent/AE-054-6a`; nicht pullen, nicht pushen. Keine Unteragenten.

## Ziel

Mehrfach kopierte Oberflächen-Bausteine durch je eine Hilfsfunktion in `okula_recovery/uikit.py` ersetzen.
Aussehen und Verhalten bleiben gleich.

## Anforderungen

1. 4.1: `uikit.menu_item(menu, label, handler, sensitive=True)`; die vier `add(...)` in `ui.py` darauf umstellen.
   Die Stelle mit `handler(None)` so umstellen, dass der Handler weiterhin genau so aufgerufen wird.
2. 4.3: `uikit.hint(text, width=0, markup=False)`; `_hint`, `_hint_wrapped`, `_info` und die Methode in
   `device_window.py` darauf umstellen. Breiten je Aufrufer beibehalten.
3. 4.4: `uikit.esc(text)`; `_esc` in `hw_tab.py`/`bios_tab.py` und gleiche Direktaufrufe ersetzen.
4. 4.5: `uikit.append_log(view, text, stamp=True)`: hängt an, scrollt ans Ende, gibt `False` zurück (für `idle_add`).
   Die sieben Varianten umstellen; wo bisher **ohne** Zeitstempel, `stamp=False` – angezeigter Text bleibt gleich.
5. 4.10: Wiederholte `connect(..., lambda _c: self._changed())` in `automation_tab.py` über eine kleine Schleife/Hilfe.
6. 6.1 und 6.3: Je einen Satz Kommentar, warum alle Fehler gefangen werden. Bei „Nicht gestartet: {e}“ zusätzlich den
   Fehler mit Stack ins Log schreiben (`logging.getLogger(__name__).exception(...)` oder das im Modul übliche Logging).
7. Tests für die neuen `uikit`-Funktionen ergänzen (dort, wo bestehende `uikit`-Tests liegen; ohne Bildschirm prüfbar
   oder wie die vorhandenen GTK-Tests übersprungen).

## Nicht Teil dieses Auftrags

- **Hintergrundarbeit (4.6, 6.2) nicht anfassen** – das ist Paket 6b. Keine anderen Befunde, keine Texte ändern.
- `docs/AENDERUNGEN.md` und `docs/REVIEW-2026-12-08.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Hilfe (F1) nicht betroffen (keine sichtbaren Änderungen)

## Abschluss

1. Ein Commit `Ä-054 Paket 6a: Helfer Oberfläche`, **nur lokal** auf `agent/AE-054-6a`. Nur eigene Dateien
   committen (`git add <Pfade>`, nie `-A`/`.`).
2. Status oben auf `umgesetzt (Commit <hash>)` (kleiner Commit danach ok).
3. Abschlussmeldung: umgesetzte/ausgelassene Befunde (je eine Zeile), Commit, Testergebnis, Stellen mit leicht
   abweichendem Verhalten (falls unvermeidbar), 3–6 Zeilen Protokolltext für `AENDERUNGEN.md`.
