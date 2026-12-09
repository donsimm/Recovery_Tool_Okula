"""Gemeinsame Anzeigeformate für Grössen und Zeitpunkte – ohne GTK, läuft auch auf dem Stick (agent.py).

Grössen dezimal wie auf Disks und NAS (1 GB = 1000³ Bytes), eine Nachkommastelle ab kB.
"""
from __future__ import annotations

from datetime import datetime

UNITS = ("kB", "MB", "GB", "TB")


def size(n: int | float | None) -> str:
    """Bytes → „512 B“, „1.5 kB“, „12.3 GB“, „1.2 TB“; None gilt als 0."""
    value = float(n or 0)
    if abs(value) < 1000:
        return f"{value:.0f} B"
    for unit in UNITS:
        value /= 1000
        # Gerundet vergleichen, sonst entsteht „1000.0 GB“ statt „1.0 TB“
        if round(abs(value), 1) < 1000 or unit == UNITS[-1]:
            return f"{value:.1f} {unit}"
    return ""  # nicht erreichbar, beruhigt Typprüfer


def date_time(dt: datetime | None) -> str:
    return dt.strftime("%d.%m.%Y %H:%M") if dt else ""


def date(dt: datetime | None) -> str:
    return dt.strftime("%d.%m.%Y") if dt else ""


def _parse(iso: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(iso or "")
    except (TypeError, ValueError):
        return None


def short_time(iso: str | None) -> str:
    """ISO-Zeitstempel → „09.12.2026 14:30“, unlesbar oder leer → ""."""
    return date_time(_parse(iso))


def short_date(iso: str | None) -> str:
    """ISO-Datum → „09.12.2026“, unlesbar oder leer → ""."""
    return date(_parse(iso))
