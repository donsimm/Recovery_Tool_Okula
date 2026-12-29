"""Menüs des Hauptfensters, Geräteaktionen mit Freigaberegeln und Gerätesuche – ohne GTK, gut testbar.

Eine Liste der Geräteaktionen (DEVICE_GROUPS) speist das Menü Gerät, den Knopf „Aktionen ▾“ und den Rechtsklick
auf ein Gerät, damit die drei nie auseinanderlaufen."""

from __future__ import annotations

from html import escape
from typing import Iterable

# Geräteaktionen: (Gruppe, [(Schlüssel, Beschriftung mit „_“ für die Alt-Taste)]). Die Schlüssel der Strom-Aktionen
# sind dieselben wie bei uikit.power_tip.
DEVICE_GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Sichern", [("image", "_Disk-Image erstellen …"), ("backup", "_Backup erstellen …")]),
    ("Wiederherstellen", [("restore", "Image _zurückspielen …"), ("file_restore", "Backup zur_ückspielen …"),
                          ("install", "_OS installieren …")]),
    ("Einrichten", [("tweak", "Windows _anpassen …"), ("software", "Soft_ware installieren …"),
                    ("send", "Ordner _senden …")]),
    ("Gerät", [("reboot-windows", "Neus_tart in Windows"), ("reboot-agent", "Neustart in den A_gent"),
               ("poweroff", "_Herunterfahren"), ("inventory", "_Inventar neu einlesen")]),
]
OPEN_LABEL = "Gerät ö_ffnen …"

# Kurzer Tooltip für freigegebene Einträge (gesperrte zeigen den Grund)
TIPS = {
    "image": "Ganze Disk des gewählten Geräts aufs NAS sichern (läuft im Hintergrund)",
    "backup": "Benutzerdaten des gewählten Geräts aufs NAS sichern",
    "restore": "Disk-Image vom NAS auf eine Disk des gewählten Geräts schreiben",
    "file_restore": "Gesicherte Benutzerdaten auf das gewählte Gerät zurückspielen",
    "install": "Betriebssystem aus der ISO-Bibliothek auf das gewählte Gerät installieren",
    "tweak": "Einstellungen per Häkchen (Store-Apps, Updates, Energie, automatische Anmeldung …) – Windows setzt "
             "sie beim nächsten Start um",
    "software": "Programme aus der Software-Bibliothek – Windows installiert sie beim nächsten Start still",
    "send": "Ordner vom NAS auf das gewählte Gerät kopieren",
    "inventory": "Hardware und Disks des gewählten Geräts neu lesen",
}

NO_DEVICE = "Zuerst ein Gerät wählen"
NOT_CONNECTED = "Gerät ist nicht mit dem Agent verbunden"
OLD_STICK = "Agent-Stick veraltet – neu erstellen"


def clean(label: str) -> str:
    return label.replace("_", "")


def device_labels() -> list[str | None]:
    """Menü Gerät: „Gerät öffnen …“, dann die Gruppen mit Trennlinien (None)."""
    out: list[str | None] = [OPEN_LABEL]
    for _group, entries in DEVICE_GROUPS:
        out.append(None)
        out += [label for _key, label in entries]
    return out


def action_keys() -> dict[str, str]:
    """Beschriftung (mit „_“) → Schlüssel."""
    return {label: key for _group, entries in DEVICE_GROUPS for key, label in entries}


def action_reasons(selected: bool, connected: bool = False, controllable: bool = False, vm_stop_ok: bool = False,
                   reboot_why: dict[str, str] | None = None) -> dict[str, str]:
    """Schlüssel → Grund, warum die Aktion gesperrt ist ("" = frei). Gleiche Regeln wie früher die Knöpfe:
    Aufträge brauchen einen verbundenen Agent mit Steuerdienst; Herunterfahren geht bei VMs auch über libvirt;
    die Neustarts prüft neustart.why_not (Gründe in reboot_why)."""
    reasons = {"open": "" if selected else NO_DEVICE}
    job_why = NO_DEVICE if not selected else NOT_CONNECTED if not connected else OLD_STICK if not controllable else ""
    for _group, entries in DEVICE_GROUPS:
        for key, _label in entries:
            if key.startswith("reboot-"):
                reasons[key] = (reboot_why or {}).get(key, "") if selected else NO_DEVICE
            elif key == "poweroff":
                reasons[key] = "" if selected and (controllable or vm_stop_ok) else \
                    NO_DEVICE if not selected else f"Herunterfahren – {NOT_CONNECTED}"
            else:
                reasons[key] = job_why
    return reasons


# Menüleiste: Titel → Einträge (None = Trennlinie). „_“ markiert die Alt-Taste, eindeutig je Menü. Die Hilfe (F1)
# muss jeden Eintrag von Datei, Gerät, Medien und Extras nennen – geprüft in tests/test_help.py.
DEMO_LABEL = "_Demo-Gerät (Vorführung)"
MENU_LABELS: dict[str, list[str | None]] = {
    "_Datei": ["_NAS-Verbindung …", "_Einstellungen …", None, "Inven_tar exportieren (CSV/PDF) …", None,
               "Einstellungen e_xportieren …", "Einstellungen _importieren …", None, "_Beenden"],
    "_Gerät": device_labels(),
    "_Medien": ["IS_O hinzufügen …", "_Boot-Stick aus ISO …", "_Restore-Stick aus Image …", None,
                "_Agent-USB-Stick erstellen …", "_USB klonen …", "USB _formatieren …", None,
                "_Netzwerkstart (PXE) …", "_Images aktualisieren"],
    "E_xtras": ["Neue _virtuelle Maschine …", "_Software-Bibliothek …", "Projektü_bersicht …", None, DEMO_LABEL,
                "Demo: nächster Auftrag mit _Fehler", "Demo-Daten _zurücksetzen …"],
    "_Hilfe": ["_So funktioniert das Tool", "_Tastenkürzel", "Ü_ber Okula Recovery Tool"],
}

# Hauptreiter in dieser Reihenfolge (Strg+1 … Strg+4)
MAIN_TABS = ["Geräte", "Images & OS", "Backups", "NAS-Dateien"]


def tab_markup(name: str, counter: str = "") -> str:
    """Reiterbeschriftung mit kleinem grauem Zähler, z. B. „Geräte 18 · 2 verbunden“ (Pango-Markup)."""
    if not counter:
        return escape(name, quote=False)
    return f'{escape(name, quote=False)}  <small><span foreground="#757575">{escape(counter, quote=False)}</span></small>'


# ---------- Gerätesuche ----------

def device_matches(query: str, *fields: str | None) -> bool:
    """Alle Wörter der Suche kommen in Name, IP oder Betriebssystem vor (Gross/Klein egal); leer = alle."""
    words = query.casefold().split()
    text = " ".join(f for f in fields if f).casefold()
    return all(w in text for w in words)


def folders_with_hits(hit_folders: Iterable[str]) -> set[str]:
    """Ordner (rel, mit „/“ verschachtelt), die selbst oder darunter einen Treffer haben – sie bleiben sichtbar."""
    out: set[str] = set()
    for rel in hit_folders:
        parts = rel.split("/") if rel else []
        out |= {"/".join(parts[:i]) for i in range(1, len(parts) + 1)}
        out.add(rel)
    return out
