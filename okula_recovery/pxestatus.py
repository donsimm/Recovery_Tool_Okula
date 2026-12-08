"""Zustand des Netzwerkstarts für die Oberfläche (B-032) – ohne GTK, gut testbar.

Früher las die Oberfläche ``pxe.read_state()`` (Datei) und ``pxe.is_active()`` (``systemctl is-active``, ein eigener
Prozess) direkt im GTK-Hauptthread – bei jeder Aktualisierung der Geräteliste (Beacons, Auftragsfortschritt, alle 5 s),
sobald eine VM gewählt war. Unter hoher Plattenlast (Netzwerkstart vorbereiten: ISO entpacken, initrd bauen) dauert
jeder solche Aufruf lange, und das Fenster friert ein.

``NetbootStatus`` hält den zuletzt gelesenen Zustand. ``refresh()`` liest im Hintergrund neu (nie zwei Abfragen
gleichzeitig; eine Anfrage während einer laufenden Abfrage löst danach genau eine weitere aus) und übernimmt das Ergebnis
per ``post`` (GLib.idle_add) im Hauptthread. ``then``-Rückrufe laufen danach mit dem frischen Zustand.
"""

from __future__ import annotations

import sys
import threading
from typing import Callable

from okula_recovery import pxe

POLL_SECONDS = 5     # regelmässig neu lesen (Dienst kann auch ausserhalb des Tools starten/stoppen)


def _thread(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, name="Netzwerkstart-Zustand", daemon=True).start()


class NetbootStatus:
    def __init__(self, post: Callable = lambda fn, *a: fn(*a), on_change: Callable[[], None] = lambda: None,
                 read_state: Callable[[], dict] = pxe.read_state, is_active: Callable[[], bool] = pxe.is_active,
                 start: Callable[[Callable[[], None]], None] = _thread):
        self.post, self.on_change = post, on_change
        self._read_state, self._is_active, self._start = read_state, is_active, start
        self.state: dict = {}
        self.active = False
        self.loaded = False
        self._busy = False
        self._again = False
        self._then: list[Callable[[], None]] = []
        self.queries = 0          # Anzahl Abfragen (für Tests)

    def _read(self) -> tuple[dict, bool]:
        self.queries += 1
        try:
            state = self._read_state() or {}
        except Exception:
            state = {}
        try:
            active = bool(self._is_active())
        except Exception:
            active = False
        return state, active

    def load_now(self) -> None:
        """Einmal direkt lesen (beim Start des Tools, bevor das Fenster erscheint)."""
        self.state, self.active = self._read()
        self.loaded = True

    def refresh(self, then: Callable[[], None] | None = None) -> None:
        """Im Hintergrund neu lesen; then() danach im Hauptthread. Im Hauptthread aufrufen."""
        if then is not None:
            self._then.append(then)
        if self._busy:
            self._again = True
            return
        self._busy = True

        def work() -> None:
            try:
                result = self._read()
            except Exception:  # nie ohne Ende
                result = (self.state, self.active)
            self.post(self._apply, *result)

        self._start(work)

    def poll(self) -> bool:
        """Für GLib.timeout_add_seconds: True = weiterlaufen."""
        self.refresh()
        return True

    def _apply(self, state: dict, active: bool) -> bool:
        changed = (state, active) != (self.state, self.active) or not self.loaded
        self.state, self.active, self.loaded = state, active, True
        self._busy = False
        if self._again:
            self._again = False
            self.refresh()        # Anfrage während der Abfrage: einmal nachlesen; then-Rückrufe warten darauf
            if changed:
                self._notify()
            return False
        thens, self._then = self._then, []
        if changed:
            self._notify()
        for fn in thens:
            try:
                fn()
            except Exception:
                sys.excepthook(*sys.exc_info())   # sichtbar im Absturz-Protokoll, die übrigen laufen weiter
        return False

    def _notify(self) -> None:
        try:
            self.on_change()
        except Exception:
            sys.excepthook(*sys.exc_info())

    # ---------- Auswertung (wie früher MainWindow.netboot_ready) ----------

    def ready(self) -> tuple[bool, str]:
        """Kann ein Gerät jetzt per Netzwerk starten? (bereit, Grund falls nicht)."""
        if not self.state:
            return False, "Netzwerkstart ist noch nicht eingerichtet – Zahnrad: Tools → Netzwerkstart (PXE)"
        if not self.active:
            return False, "Netzwerkstart ist ausgeschaltet – Zahnrad: Tools → Netzwerkstart (PXE)"
        return True, ""
