"""Reiter „Übersicht“ im Gerätefenster: Zeilen (eine Quelle für Anzeige und PDF) und PDF-Datenblatt. Kein GTK hier."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from okula_recovery import bootkeys, devices, fmt, hwreport, inventory, vm, warranty, win11

NO_TWIN = "Gerät gelöscht"
# Helvetica kennt nur Latin-1/WinAnsi: Symbole aus der Anzeige als Wort, sonst fehlt im PDF Text
PDF_SYMBOLS = {"⚠": "Achtung:", "✔": "OK", "✓": "OK", "✖": "Fehler", "✗": "nein", "🔒": "geschützt"}


def platform_text(p: dict | None) -> str:
    """„TPM 2.0 · UEFI · Secure Boot an“ aus dem Inventar (älterer Agent: leer)."""
    if not isinstance(p, dict):
        return "unbekannt – Agent-Stick neu erstellen und Inventar neu einlesen"
    tpm = f"TPM {p['tpm']}" if p.get("tpm") else "kein TPM"
    boot = "UEFI" if p.get("uefi") else "BIOS-Modus (Legacy)"
    sb = {True: " · Secure Boot an", False: " · Secure Boot aus"}.get(p.get("secure_boot"), "")
    return f"{tpm} · {boot}{sb if p.get('uefi') else ''}"


def overview_rows(dev: devices.Device, guest_agent: bool = False,
                  twin_name: str | None = None) -> list[tuple[str, str]]:
    """(Bezeichnung, Text) wie im Reiter Übersicht angezeigt, ohne Schlüssel/Garantie/BitLocker (eigene Zeilen).
    twin_name: Name des Originals bei einem VM-Zwilling (None = Original nicht mehr vorhanden)."""
    inv = dev.inventory or {}
    d, cpu = inv.get("dmi") or {}, inv.get("cpu") or {}
    systems = inv.get("systems") or []
    pci_rows = inventory.gpu_rows(inv) + inventory.storage_rows(inv)
    rows = [("Betriebssystem", "\n".join(f"{s['name']}  ({s.get('disk', '')}/{s.get('partition', '')})"
                                          for s in systems) or "nicht erkannt"),
            ("Computername", ", ".join(s["hostname"] for s in systems if s.get("hostname")) or "–"),
            ("Hersteller", d.get("sys_vendor", "")), ("Modell", " ".join(
                p for p in (d.get("product_name"), d.get("product_version")) if p)),
            ("Seriennummer", d.get("product_serial", "")), ("System-UUID", d.get("product_uuid", "")),
            ("Gehäuse", d.get("chassis", "")),
            ("Starttasten", bootkeys.short(bootkeys.lookup(d)) or "Hersteller unbekannt – meist F12, F11, F8 "
                                                                   "oder Esc"),
            ("Mainboard", " ".join(p for p in (d.get("board_vendor"), d.get("board_name")) if p)),
            ("BIOS", " ".join(p for p in (d.get("bios_vendor"), d.get("bios_version"), d.get("bios_date")) if p)),
            ("Prozessor", f"{cpu.get('model', '')}  ({cpu.get('cores', '?')} Kerne / {cpu.get('threads', '?')} "
                          "Threads)" if cpu else ""),
            ("Arbeitsspeicher", f"{inv['memory'] / 1024**3:.0f} GB" if inv.get("memory") else ""),
            *[(k, v) for k, v, _tip in pci_rows],
            ("Windows 11", win11.check(inv).text() + win11.unsupported_note(dev.win11_unsupported)),
            ("TPM / Start", platform_text(inv.get("platform")))]
    for b in inv.get("batteries") or []:
        rows.append((f"Akku {b.get('name', '')}", f"{b.get('manufacturer', '')} {b.get('model', '')} – Zustand "
                     f"{b['health_percent']} %" if b.get("health_percent") is not None else b.get("model", "")))
    rows += [("Netzwerk", "\n".join(f"{n['name']}: {n['mac']}" + (" (WLAN)" if n.get("wireless") else "")
                                    for n in inv.get("network") or [])),
             ("Erstmals erfasst", fmt.short_time(dev.first_seen)),
             ("Zuletzt verbunden", fmt.short_time(dev.last_seen)),
             ("Letzte IP", dev.last_ip), ("Inventar vom", fmt.short_time(inv.get("collected", ""))),
             ("Geräte-ID", f"{dev.id}  ({dev.key})")]
    if dev.is_vm:
        note = " · Inventar vorläufig aus dem Profil – das echte meldet der Agent beim ersten Start" \
            if inv.get("provisional") else ""
        profile = dev.vm.get("profile")
        guest = f" · {vm.GUEST_AGENT_LABEL}" if guest_agent else ""
        rows.insert(0, ("Virtuelle Maschine", f"{dev.vm.get('name', '')}" + (f" (Profil {profile})" if profile
                                                                            else "") + guest + note))
        if dev.vm.get("twin_of"):
            rows.insert(1, ("Zwilling von", twin_name or NO_TWIN))
    return rows


def key_text(dev: devices.Device) -> str:
    """Windows-Schlüssel wie in der Anzeige: immer maskiert."""
    key, source = dev.windows_key
    return f"{devices.mask_key(key)}  ({source})" if key else "keiner bekannt"


def sheet_rows(dev: devices.Device, guest_agent: bool = False, twin_name: str | None = None) -> list[tuple[str, str]]:
    """Alle Zeilen fürs PDF: Übersicht plus Windows-Schlüssel (maskiert) und Garantie."""
    return overview_rows(dev, guest_agent, twin_name) + [("Windows-Schlüssel", key_text(dev)),
                                                         ("Garantie bis", warranty.describe(dev.warranty))]


CARD_DEVICE, CARD_WINDOWS, CARD_STATE, CARD_NETWORK = "Gerät", "Windows", "Zustand", "Netzwerk & Kennung"
# Reihenfolge innerhalb der Karten; „Grafikkarte“, „Speicher-Controller“, „Akku“ gelten auch mit Nummer/Name dahinter
CARD_LABELS = {
    CARD_DEVICE: ("Virtuelle Maschine", "Zwilling von", "Hersteller", "Modell", "Seriennummer", "Gehäuse", "Mainboard",
                  "BIOS", "Prozessor", "Arbeitsspeicher", "Grafikkarte", "Speicher-Controller", "Akku", "Starttasten"),
    CARD_WINDOWS: ("Betriebssystem", "Computername", "Windows-Schlüssel", "Windows 11", "TPM / Start"),
    CARD_NETWORK: ("Netzwerk", "Letzte IP", "Zuletzt verbunden", "Erstmals erfasst", "Inventar vom", "System-UUID",
                   "Geräte-ID"),
}
DISK_TEMP_WARN, DISK_TEMP_FAIL = 55, 65        # °C einer Disk: Warnung bzw. Fehler in der Karte Zustand
STATE_SYMBOL = {hwreport.OK: "✓", hwreport.WARN: "⚠", hwreport.FAIL: "✖", hwreport.SKIP: "–"}


def _card_place(label: str) -> tuple[str, int]:
    """(Karte, Stelle) einer Bezeichnung; Unbekanntes ans Ende der Karte Gerät, damit nichts verschwindet."""
    for card, labels in CARD_LABELS.items():
        for i, known in enumerate(labels):
            if label == known or label.startswith(known + " "):
                return card, i
    return CARD_DEVICE, len(CARD_LABELS[CARD_DEVICE])


def last_test(dev: devices.Device) -> tuple[str, str]:
    """(Text, Status) des neuesten gespeicherten Hardwaretests, z. B. „✖ Fehler – CPU unter Last (13.04.2026)“."""
    reports = dev.hwtests or []
    if not reports:
        return "kein Test gespeichert", hwreport.SKIP
    latest = reports[0]
    st = hwreport.overall(latest)
    worst = next((r.get("title", "") for r in latest.get("results") or []
                  if st in (hwreport.FAIL, hwreport.WARN) and hwreport.result_status(r) == st), "")
    when = fmt.short_date(hwreport.report_time(latest))
    return (f"{STATE_SYMBOL[st]} {hwreport.OVERALL_LABEL[st]}" + (f" – {worst}" if worst else "")
            + (f" ({when})" if when else "")), st


def smart_summary(inv: dict | None) -> tuple[str, str]:
    """(Text, Status) über alle Disks laut Inventar, schlechtester Wert zuerst, z. B. „✓ SMART OK · 24 °C“."""
    disks = (inv or {}).get("disks") or []
    smart = [(d.get("name", ""), d.get("smart") or {}) for d in disks]
    failed = [name for name, sm in smart if sm.get("passed") is False]
    temps = [(sm["temperature"], name) for name, sm in smart if isinstance(sm.get("temperature"), (int, float))]
    hottest = max(temps) if temps else None
    temp = f" · {hottest[0]:.0f} °C" if hottest else ""
    if failed:
        return f"✖ SMART-Fehler: {', '.join(failed)}{temp}", hwreport.FAIL
    if hottest and hottest[0] >= DISK_TEMP_FAIL:
        return f"✖ zu heiss: {hottest[1]}{temp}", hwreport.FAIL
    if not any(sm.get("passed") for _name, sm in smart):
        return ("keine Disk im Inventar" if not disks else "SMART unbekannt") + temp, hwreport.SKIP
    if hottest and hottest[0] >= DISK_TEMP_WARN:
        return f"⚠ SMART OK · warm: {hottest[1]}{temp}", hwreport.WARN
    return f"✓ SMART OK{temp}", hwreport.OK


def state_rows(dev: devices.Device) -> list[tuple[str, str, str]]:
    """Karte Zustand: (Bezeichnung, Text, Status) – Status als hwreport.OK/WARN/FAIL/SKIP für die Farbe."""
    return [("Letzter Test", *last_test(dev)), ("Disk", *smart_summary(dev.inventory))]


def overview_cards(dev: devices.Device, guest_agent: bool = False,
                   twin_name: str | None = None) -> list[tuple[str, list[tuple[str, str]]]]:
    """Reiter Übersicht als Karten: [(Karte, [(Bezeichnung, Text)])] aus overview_rows plus Windows-Schlüssel,
    Garantie (letzte Zeile der Karte Gerät) und Zustand. BitLocker fügt die Oberfläche nach dem Schlüssel ein."""
    placed: dict[str, list[tuple[int, int, tuple[str, str]]]] = {card: [] for card in CARD_LABELS}
    rows = overview_rows(dev, guest_agent, twin_name) + [("Windows-Schlüssel", key_text(dev))]
    for n, (label, text) in enumerate(rows):
        card, place = _card_place(label)
        placed[card].append((place, n, (label, text)))
    cards = {card: [row for _p, _n, row in sorted(items)] for card, items in placed.items()}
    cards[CARD_DEVICE].append(("Garantie bis", warranty.describe(dev.warranty)))
    state = [(label, text) for label, text, _st in state_rows(dev)]
    return [(CARD_DEVICE, cards[CARD_DEVICE]), (CARD_WINDOWS, cards[CARD_WINDOWS]), (CARD_STATE, state),
            (CARD_NETWORK, cards[CARD_NETWORK])]


def disk_rows(dev: devices.Device) -> list[tuple[str, str, str, str, str]]:
    """(Disk, Modell, Grösse, Seriennummer, Schutz) – wie in der Karte Disks der Übersicht."""
    return [(disk.get("name", ""), disk.get("model", ""), fmt.size(disk.get("size")), disk.get("serial", ""),
             "geschützt" if devices.is_protected(dev, disk) else "")
            for disk in (dev.inventory or {}).get("disks") or []]


def pdf_text(text: str) -> str:
    for symbol, word in PDF_SYMBOLS.items():
        text = text.replace(symbol, word)
    return text.encode("cp1252", "ignore").decode("cp1252")


def file_name(dev: devices.Device, day: datetime | None = None) -> str:
    name = "".join(c if c not in '/\\:*?"<>|' else "_" for c in dev.name).strip() or dev.id
    return f"Übersicht_{name}_{(day or datetime.now()).strftime('%Y-%m-%d')}.pdf"


def hwtest_flowables(reports: list[dict], para, cell, bold, grid) -> list:
    """Kurztabelle aller gespeicherten Tests, darunter der neueste im Detail (Farben wie im Prüfprotokoll)."""
    from xml.sax.saxutils import escape

    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

    def markup(text: str) -> str:
        return escape(pdf_text(hwreport.without_symbols(text)))

    head_bg = ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee"))
    rows = [[para(h, bold) for h in ("Datum / Zeit", "Testart", "Ergebnis")]]
    for r in reports:
        st = hwreport.overall(r)
        rows.append([para(fmt.short_time(hwreport.report_time(r))), para(hwreport.LEVEL.get(r.get("level"), "Test")),
                     Paragraph(f"{hwreport.status_markup(st, hwreport.OVERALL_LABEL[st])} · "
                               f"{markup(hwreport.count_text(r))}", cell)])
    summary = Table(rows, colWidths=[35 * mm, 30 * mm, None], repeatRows=1)
    summary.setStyle(TableStyle([grid, head_bg, ("VALIGN", (0, 0), (-1, -1), "TOP")]))

    latest = reports[0]
    detail = [[para(h, bold) for h in ("Bereich", "Ergebnis", "Zusammenfassung")]]
    for r in latest.get("results") or []:
        text = markup(r.get("summary", "") or "–")
        if r.get("details"):
            text += f'<br/><font size="7" color="#555555">{markup(" · ".join(r["details"]))}</font>'
        detail.append([para(r.get("title", "")), Paragraph(hwreport.status_markup(hwreport.result_status(r)), bold),
                       Paragraph(text, cell)])
    table = Table(detail, colWidths=[42 * mm, 24 * mm, None], repeatRows=1)
    table.setStyle(TableStyle([grid, head_bg, ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    st = hwreport.overall(latest)
    when = f"{hwreport.LEVEL.get(latest.get('level'), 'Test')} {fmt.short_time(hwreport.report_time(latest))}"
    title = (f"Neuester Test ({markup(when)}): "
             f"{hwreport.status_markup(st, pdf_text(hwreport.verdict(latest)))}")
    return [summary, Spacer(1, 4 * mm), Paragraph(title, bold), Spacer(1, 2 * mm), table]


def write_pdf(path: Path, dev: devices.Device, rows: list[tuple[str, str]], now: datetime | None = None) -> Path:
    """A4 hoch: Kopf, Tabelle Bezeichnung | Wert, Disks, Hardwaretests, Notizen, Fusszeile „Seite n/m“."""
    from xml.sax.saxutils import escape

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    now = now or datetime.now()
    h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=16, leading=20)
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, leading=14)
    meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#555555"))
    cell = ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, leading=10.5, wordWrap="CJK")
    bold = ParagraphStyle("bold", parent=cell, fontName="Helvetica-Bold")
    title = pdf_text(f"Geräteübersicht – {dev.name}")

    def para(text, style=cell):
        # wordWrap CJK: lange Werte ohne Leerzeichen (UUID, Pfade) umbrechen statt über den Rand laufen
        return Paragraph(escape(pdf_text(text or "–")).replace("\n", "<br/>"), style)

    grid = ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb"))
    info = Table([[para(k, bold), para(v)] for k, v in rows], colWidths=[42 * mm, None])
    info.setStyle(TableStyle([grid, ("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f2f2f2"))]))
    story = [Paragraph(escape(title), h1),
             para(" · ".join(p for p in (f"Export {now.strftime('%d.%m.%Y %H:%M')}",
                                         f"Ordner: {dev.folder}" if dev.folder else "Ordner: nicht einsortiert",
                                         "Windows-Schlüssel maskiert",
                                         "mit Hardwaretests" if dev.hwtests else "",
                                         "mit Notizen" if dev.notes.strip() else "") if p), meta),
             Spacer(1, 4 * mm), info]
    disks = disk_rows(dev)
    if disks:
        head = ["Disk", "Modell", "Grösse", "Seriennummer", "Schutz"]
        table = Table([[para(h, bold) for h in head]] + [[para(v) for v in r] for r in disks],
                      colWidths=[22 * mm, None, 22 * mm, 45 * mm, 20 * mm], repeatRows=1)
        table.setStyle(TableStyle([grid, ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee"))]))
        story += [Spacer(1, 5 * mm), Paragraph("Disks", h2), Spacer(1, 2 * mm), table]
    if dev.hwtests:
        story += [Spacer(1, 5 * mm), Paragraph("Hardwaretests", h2), Spacer(1, 2 * mm)]
        story += hwtest_flowables(dev.hwtests, para, cell, bold, grid)
    if dev.notes.strip():
        # normaler Umbruch an Wortgrenzen; ein Paragraph darf über Seiten laufen
        notes = ParagraphStyle("notes", fontName="Helvetica", fontSize=9, leading=12)
        story += [Spacer(1, 5 * mm), Paragraph("Notizen", h2), Spacer(1, 2 * mm), para(dev.notes.strip(), notes)]

    class NumberedCanvas(Canvas):
        """Fusszeile erst am Schluss zeichnen – „Seite n/m“ braucht die Gesamtzahl."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._pages = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._pages)
            for state in self._pages:
                self.__dict__.update(state)
                self.saveState()
                self.setFont("Helvetica", 7)
                self.setFillColor(colors.HexColor("#777777"))
                self.drawString(15 * mm, 8 * mm, pdf_text(f"Okula Recovery Tool · Seite {self._pageNumber}/{total}"))
                self.restoreState()
                super().showPage()
            super().save()

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm,
                            bottomMargin=15 * mm, title=title, author="Okula Recovery Tool")
    doc.build(story, canvasmaker=NumberedCanvas)
    return path
