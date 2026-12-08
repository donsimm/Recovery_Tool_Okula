"""Hilfen für Abfragen im Hintergrund (Ä-048, R-ui 2 und 4) – ohne GTK, gut testbar.

``NasMount`` hält den zuletzt im Hintergrund ermittelten Zustand des NAS. Die Oberfläche fragt ``root`` ab, statt im
GTK-Hauptthread ``os.path.ismount`` aufzurufen – das hängt, wenn der CIFS-Mount nicht mehr antwortet (Kabel, Switch).
Hängt die Abfrage selbst länger als ``HANG_SECONDS``, gilt das NAS als nicht verbunden.

``Laufnummer`` verwirft Ergebnisse älterer Läufe: Wer zuletzt gestartet hat, gewinnt – nicht, wer zuletzt ankommt.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

from okula_recovery import nas

HANG_SECONDS = 60      # so lange darf eine NAS-Abfrage dauern, danach gilt das NAS als nicht verbunden


class NasMount:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self.root: str | None = None     # Einhängepunkt, wenn das NAS verbunden ist, sonst None
        self._since: float | None = None  # Beginn der laufenden Abfrage
        self._again = False               # Anfrage während einer laufenden Abfrage → danach noch einmal

    def begin(self) -> bool:
        """Vor einer Abfrage im Hauptthread: True = jetzt abfragen; False = es läuft schon eine (apply meldet
        dann, dass einmal nachgefragt werden soll – z. B. nach dem Einhängen im Dialog NAS-Verbindung)."""
        if self._since is not None:
            self._again = True
            return False
        self._since = self._clock()
        return True

    @property
    def hanging(self) -> bool:
        """Läuft die Abfrage schon zu lange (CIFS hängt)?"""
        return self._since is not None and self._clock() - self._since > HANG_SECONDS

    def give_up(self) -> bool:
        """Hängt die Abfrage: NAS als nicht verbunden führen. True = Zustand hat dadurch gewechselt."""
        if not self.hanging or self.root is None:
            return False
        self.root = None
        return True

    def apply(self, state: str, mount_point: str) -> bool:
        """Ergebnis der Abfrage (nas.Status.state) übernehmen; nur „ok“ heisst eingehängt und lesbar.
        True = während der Abfrage kam eine weitere Anfrage – jetzt noch einmal abfragen."""
        self._since = None
        self.root = mount_point if state == "ok" else None
        again, self._again = self._again, False
        return again


class Laufnummer:
    def __init__(self):
        self.n = 0

    def next(self) -> int:
        self.n += 1
        return self.n

    def current(self, n: int) -> bool:
        return n == self.n

    def guard(self, fn: Callable) -> Callable:
        """Neuen Lauf beginnen; der zurückgegebene Rückruf ruft fn nur, solange kein neuerer Lauf begonnen hat."""
        n = self.next()

        def call(*args):
            if self.current(n):
                return fn(*args)
            return None
        return call


def image_source(path: str | Path) -> dict:
    """Herkunft eines Okula-Images (okula-image.json → source: device_id, agent_id …); {} wenn unbekannt.
    Liest vom NAS – nur im Hintergrund aufrufen."""
    try:
        src = json.loads((Path(path) / nas.OKULA_META).read_text()).get("source") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    return src if isinstance(src, dict) else {}
