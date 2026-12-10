# I-046 – Speicher- und RAID-Controller im Inventar

Status: freigegeben 10.12.2026 (Dominik: „ja, baue es direkt ein“)

## Rolle und Einstieg

Du bist ein Umsetzungs-Agent für das Okula Recovery Tool. Chat auf Deutsch (Schweiz, „ss“).
Vor dem Start lesen: `CLAUDE.md` und den Eintrag I-046 in `docs/AENDERUNGEN.md` (`grep -n "I-046"`). Code über den
Graphen: `graphify outline okula_recovery/inventory.py`, `graphify callers gpus`, `graphify callers gpu_rows`, dann gezielt
lesen (`inventory.parse_lspci`, `gpus`, `gpu_rows`, `device_window.py` um `gpu_rows`, `demo_agent.py`,
`inventory_export.py`). Eigene Kopie, Branch `agent/I-046`; nicht pullen, nicht pushen. Keine Unteragenten.

## Ziel

Das Inventar zeigt die Speicher-Controller eines Geräts (onboard SATA/AHCI, Intel VROC/RST, RAID-Karten wie
AVAGO/LSI MegaRAID, SAS-HBAs, NVMe), mit Treiber. Damit ist sofort sichtbar, ob Linux einen RAID-Controller erkennt
und ob daran Laufwerke hängen.

## Anforderungen

1. Agent: aus derselben `lspci -vmm -nn -D -k`-Ausgabe (bzw. dem Rückfall über `/sys` + `pci.ids`) zusätzlich alle
   Geräte der PCI-Klasse **01xx** als `storage` ins Inventar: slot, class, vendor/device (IDs und Namen), subsystem,
   driver (leer = kein Treiber geladen). Gleiche Struktur wie `gpus`, gemeinsamen Code nutzen statt kopieren.
2. Zuordnung Laufwerk → Controller: für jede Disk den PCI-Steckplatz aus `/sys/block/<disk>/device` (Pfad auflösen,
   letzte PCI-Adresse) als `controller` in die Disk; NVMe entsprechend. Fehler beim Lesen → Feld leer, kein Abbruch.
3. Gerätefenster (wo heute „Grafikkarte“ steht): Zeilen „Speicher-Controller“ bzw. „Speicher-Controller 1 …“ mit Name
   und Treiber; Hinweis in einer Zeile, wenn ein Controller der Unterklasse RAID (0104) oder SAS (0107) **ohne
   Laufwerke** ist („keine Laufwerke erkannt – Konfiguration im Controller prüfen (z. B. Ctrl+R)“) bzw. **ohne Treiber**
   („kein Treiber geladen“). Gleiche Darstellung wie die Grafikkarten.
4. Inventar-Export (CSV/PDF): Spalte bzw. Zeile Speicher-Controller, wenn der Export Grafikkarten enthält, analog.
5. Demo-Gerät: ein Beispiel-Controller in `demo_agent.py`.
6. Alte Agents ohne `storage`: nichts anzeigen, kein Fehler.
7. Tests: Parser mit Beispielausgabe (AHCI, MegaRAID 0104 mit Treiber `megaraid_sas`, NVMe, Gerät ohne Treiber),
   Rückfall über `/sys`, Zuordnung Disk → Controller mit gefälschtem `/sys`, Hinweistexte, Export.
8. Hilfe (F1): Satz im Kapitel zum Inventar bzw. Gerätefenster.

## Grenzen

- Keine neuen Pakete auf dem Stick (`pciutils` ist schon da). Kein storcli/megacli.
- Nur lesen – nichts am Controller ändern.
- `docs/AENDERUNGEN.md` **nicht** ändern.

## Abnahmekriterien

- [ ] Alle Tests grün: `python3 -m unittest discover -s tests -t .` (genau so, ohne cd/Pipe/2>&1)
- [ ] `pyflakes3 okula_recovery tests` ohne Meldung
- [ ] Meldung: neuer Agent-Stick nötig? (vermutlich ja – `inventory.py` läuft auf dem Agent)

## Abschluss

1. Ein bis zwei Commits `I-046: …`, **nur lokal** auf `agent/I-046`. Nur eigene Dateien (`git add <Pfade>`).
2. Status oben auf `umgesetzt (Commit …)`.
3. Abschlussmeldung: Änderung, Commits, Testergebnis, Prüfschritt am Gerät (XI-M2 Master 1), 3–6 Zeilen Protokolltext.
