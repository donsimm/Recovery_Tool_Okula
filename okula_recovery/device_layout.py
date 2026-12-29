"""Aufbau des Gerätefensters ohne GTK: Reiter und Unterbereiche, Kopfzeile (Plakette, Kurzdaten) und Hinweisbalken.

Das Gerätefenster (device_window.py) hängt seine Inhalte nach dieser Liste ein; so lässt sich prüfen, dass kein
Inhalt verloren geht oder doppelt vorkommt."""

from __future__ import annotations

from okula_recovery import fmt

# Reiter → Inhalte (Schlüssel, Titel des Unterbereichs). Im Reiter „Übersicht“ stehen die Inhalte als Karten
# untereinander, sonst als Unterbereiche mit Umschalter oben; ein einzelner Inhalt braucht keinen Titel.
OVERVIEW_TAB = "Übersicht"
DEVICE_TABS: list[tuple[str, list[tuple[str, str]]]] = [
    (OVERVIEW_TAB, [("overview", ""), ("disks", "Disks"), ("notes", "Notizen")]),
    ("Aufträge & Verlauf", [("jobs", "Aufträge"), ("history", "Verlauf")]),
    ("Images & Backups", [("images", "Images"), ("backups", "Backups"), ("snapshots", "Snapshots")]),
    ("Hardware & BIOS", [("hwtest", "Hardware-Test"), ("bios", "BIOS")]),
    ("Netzwerkstart", [("network", "")]),
    ("Automatisierung", [("automation", "")]),
]
VM_ONLY = {"snapshots"}


def device_tabs(is_vm: bool) -> list[tuple[str, list[tuple[str, str]]]]:
    """Reiter in Anzeige-Reihenfolge; Snapshots nur bei VMs."""
    return [(tab, [(key, title) for key, title in pages if is_vm or key not in VM_ONLY])
            for tab, pages in DEVICE_TABS]


def locate(key: str, is_vm: bool) -> tuple[int, str]:
    """(Nummer des Reiters, Schlüssel) eines Inhalts – zum Ansteuern aus dem Hauptfenster und den Dialogen."""
    for n, (_tab, pages) in enumerate(device_tabs(is_vm)):
        if any(k == key for k, _title in pages):
            return n, key
    raise KeyError(key)


def place(key: str) -> str:
    """Lage für Texte und Hilfe, z. B. „Gerätefenster → Hardware & BIOS → BIOS“."""
    for tab, pages in DEVICE_TABS:
        for k, title in pages:
            if k == key:
                parts = ["Gerätefenster", tab] + ([title] if title and tab != OVERVIEW_TAB else [])
                return " → ".join(parts)
    raise KeyError(key)


# ---------- Kopf ----------

GREEN, RED, GREY = "#2e7d32", "#c62828", "#757575"


def badge(connected: bool, is_vm: bool = False, vm_running: bool = False) -> tuple[str, str]:
    """(Text, Farbe) der Statusplakette neben dem Namen."""
    if is_vm:
        return ("● VM läuft", GREEN) if vm_running or connected else ("● VM aus", GREY)
    return ("● verbunden", GREEN) if connected else ("● nicht verbunden", RED)


def state_text(ip: str = "", busy: str = "", last_seen: str = "", is_vm: bool = False) -> str:
    """Graue Angabe neben der Plakette: verbunden die IP (und was läuft), sonst „zuletzt verbunden …“.
    ip leer = nicht verbunden."""
    if ip:
        return " · ".join(p for p in (ip, busy) if p)
    seen = f"zuletzt verbunden {fmt.short_time(last_seen) or '–'}"
    return f"Agent nicht verbunden · {seen}" if is_vm else seen


def summary(inv: dict | None, os_name: str = "", hardware: str = "") -> str:
    """Kurzdaten unter dem Namen: OS · Modell · CPU · RAM · Disks; fehlende Teile fallen weg."""
    inv = inv or {}
    cpu = (inv.get("cpu") or {}).get("model", "")
    ram = f"{inv['memory'] / 1024**3:.0f} GB RAM" if inv.get("memory") else ""
    sizes = [fmt.size(d.get("size")) for d in inv.get("disks") or [] if d.get("size")]
    disks = f"Disk{'s' if len(sizes) > 1 else ''} {' + '.join(sizes)}" if sizes else ""
    return " · ".join(" ".join(p.split()) for p in (os_name, hardware, cpu, ram, disks) if p)


# ---------- Hinweisbalken ----------

WAKE_LABEL = "Einschalten (Wake-on-LAN)"
WAKE_AGENT_LABEL = "Einschalten und Agent starten"
WAKE_TIP = "Gerät per Wake-on-LAN einschalten – es startet wie gewohnt (z. B. Windows)"
WAKE_AGENT_TIP = "Agent beim nächsten Start vormerken und Gerät einschalten – es verbindet sich danach mit dem Tool"
VM_START_LABEL = "Einschalten"


def notice(connected: bool, is_vm: bool = False, vm_running: bool = False, demo: bool = False,
           why_wake: str = "", why_agent: str = "", why_vm_start: str = "") -> tuple[str, list] | None:
    """Hinweisbalken unter dem Kopf: (Text, [(Schlüssel, Beschriftung, Grund falls gesperrt, Tooltip)]) oder None.
    Schlüssel: wake, wake-agent, vm-start. Das Demo-Gerät bekommt nie einen Balken (nichts Echtes auslösen)."""
    if demo or connected:
        return None
    if is_vm:
        if vm_running:
            return None
        return "VM ist ausgeschaltet.", [("vm-start", VM_START_LABEL, why_vm_start,
                                          "VM einschalten – ohne Auftrag startet sie von der Disk")]
    return "Gerät ist nicht verbunden. Aufträge brauchen den Agent.", [
        ("wake", WAKE_LABEL, why_wake, WAKE_TIP), ("wake-agent", WAKE_AGENT_LABEL, why_agent, WAKE_AGENT_TIP)]
