"""Auslastung des Servers als Text in der Statusleiste: CPU, RAM und LAN, Einzelheiten im Tooltip."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from okula_recovery import sysload  # noqa: E402

INTERVAL = 1     # Sekunden zwischen Messungen
HIGH = 0.9       # ab hier Wert rot

# Stil: .load-name, .load-value, .load-high in ui.CSS


class Meter(Gtk.Box):
    """„CPU 12 %“ – Name grau, Wert fett, bei hoher Last rot."""

    def __init__(self, name: str):
        super().__init__(spacing=4)
        label = Gtk.Label(label=name)
        label.get_style_context().add_class("load-name")
        self.pack_start(label, False, False, 0)
        self.value = Gtk.Label(label="–")
        self.value.get_style_context().add_class("load-value")
        self.pack_start(self.value, False, False, 0)

    def update(self, fraction: float, text: str, tip: str) -> None:
        self.value.set_text(text)
        ctx = self.value.get_style_context()
        (ctx.add_class if fraction >= HIGH else ctx.remove_class)("load-high")
        self.set_tooltip_text(tip)


class LoadBar(Gtk.Box):
    """CPU · RAM · LAN nebeneinander; misst selbst jede Sekunde, solange die Leiste sichtbar ist."""

    def __init__(self, sampler: sysload.Sampler | None = None, limit_text: Callable[[], str] | None = None):
        super().__init__(spacing=12)
        self.sampler = sampler or sysload.Sampler()
        self.limit_text = limit_text or (lambda: "")   # „begrenzt: 300 Mbit/s“ (Bandbreite)
        self.cpu = Meter("CPU")
        self.ram = Meter("RAM")
        self.lan = Meter("LAN")
        for m in (self.cpu, self.ram, self.lan):
            self.pack_start(m, False, False, 0)
        self._peak = 1e6  # Massstab der LAN-Last ohne bekannte Geschwindigkeit (Bytes/s)
        self.tick()
        self._timer = GLib.timeout_add_seconds(INTERVAL, self.tick)
        self.connect("destroy", lambda _w: GLib.source_remove(self._timer))

    def tick(self) -> bool:
        if not self.get_mapped() and self.cpu.value.get_text() != "–":
            return True  # verdeckt: nicht messen, aber weiterlaufen
        load = self.sampler.sample()
        self.show_load(load)
        return True

    def show_load(self, load: sysload.Load) -> None:
        self.cpu.update(load.cpu, f"{load.cpu * 100:.0f} %",
                        f"CPU: {load.cpu * 100:.0f} % über {load.cores} Kerne\nLast (1/5/15 min): {load.loadavg}")
        self.ram.update(load.mem, f"{sysload.gib(load.mem_used)} / {sysload.gib(load.mem_total)} GiB",
                        f"RAM belegt: {sysload.gib(load.mem_used)} von {sysload.gib(load.mem_total)} GiB "
                        f"({load.mem * 100:.0f} %, ohne Cache)\nSwap belegt: {sysload.gib(load.swap_used)} GiB")
        if load.link:
            fraction = load.lan
        else:
            self._peak = max(self._peak * 0.98, load.rx, load.tx, 1e6)
            fraction = max(load.rx, load.tx) / self._peak
        speed = f"{load.link / 1000:g} Gbit/s" if load.link >= 1000 else (f"{load.link} Mbit/s" if load.link else "unbekannt")
        limit = self.limit_text()
        self.lan.update(fraction, sysload.rates(load.rx, load.tx) + (f" · {limit}" if limit else ""),
                        f"Netzwerk {load.iface or '–'} · Verbindung {speed}\n"
                        f"Empfangen: {sysload.mbit(load.rx)}\nGesendet: {sysload.mbit(load.tx)}"
                        + (f"\nAuslastung: {load.lan * 100:.0f} %" if load.link else "")
                        + (f"\nAufträge zu den Geräten {limit} (Datei → Einstellungen …)" if limit else ""))
