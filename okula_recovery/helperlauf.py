"""Root-Helfer ausführen und seine Ausgabe gedrosselt an die Oberfläche geben (B-032) – ohne GTK, gut testbar.

Der Helfer meldet sich zeilenweise: ``PROGRESS <anteil> <text>``, ``INFO``/``WARN``, ``DONE``, ``ERROR``. Früher ging
jede Zeile mit einem eigenen ``GLib.idle_add`` in den GTK-Hauptthread. Jetzt sammelt ``Throttle`` die Ausgabe und gibt
sie höchstens alle INTERVAL Sekunden in einem einzigen Rückruf weiter: Logzeilen in Reihenfolge, vom Fortschritt nur
der letzte Wert. DONE/ERROR, Abbrechen (``HelperRun.cancel``) und ``keep_stdin`` wirken wie bisher; vor ``on_done``
wird immer alles Ausstehende abgegeben.

stick_dialog.run_helper startet ``run`` in einem Thread mit ``post=GLib.idle_add`` und ``later=GLib.timeout_add``.
"""

from __future__ import annotations

import subprocess
import threading
import time
from typing import Callable

INTERVAL = 0.1     # s – höchstens ~10 Rückrufe pro Sekunde in den Hauptthread


class HelperRun:
    """Laufender Root-Helfer. cancel() schickt „CANCEL“ über stdin – beenden darf der Benutzer ihn nicht."""

    def __init__(self):
        self.proc: subprocess.Popen | None = None

    def cancel(self) -> None:
        proc = self.proc
        if proc is None or proc.poll() is not None or proc.stdin is None or proc.stdin.closed:
            return
        try:
            proc.stdin.write("CANCEL\n")
            proc.stdin.flush()
        except (OSError, ValueError):
            pass


class Throttle:
    """Ausgabe aus einem Hintergrund-Thread gesammelt an den Hauptthread geben.

    post(fn, *args): fn bald im Hauptthread ausführen (GLib.idle_add). later(ms, fn): fn nach ms Millisekunden im
    Hauptthread ausführen (GLib.timeout_add). Die Rückrufe geben immer False zurück (nicht wiederholen)."""

    def __init__(self, post: Callable, later: Callable, on_progress: Callable, on_line: Callable,
                 interval: float = INTERVAL, clock: Callable[[], float] = time.monotonic):
        self.post, self.later = post, later
        self.on_progress, self.on_line = on_progress, on_line
        self.interval, self.clock = interval, clock
        self._lock = threading.Lock()
        self._progress: tuple[float, str] | None = None
        self._lines: list[str] = []
        self._scheduled = False
        self._last = float("-inf")     # Zeitpunkt der letzten Abgabe
        self.flushes = 0               # Rückrufe mit Inhalt (für Tests)

    def progress(self, frac: float, msg: str) -> None:
        with self._lock:
            self._progress = (frac, msg)
        self._schedule()

    def line(self, text: str) -> None:
        with self._lock:
            self._lines.append(text)
        self._schedule()

    def _schedule(self) -> None:
        with self._lock:
            if self._scheduled:
                return
            self._scheduled = True
            wait = self._last + self.interval - self.clock()
        if wait <= 0:
            self.post(self._flush)
        else:
            self.later(max(1, int(wait * 1000)), self._flush)

    def _take(self):
        with self._lock:
            progress, lines = self._progress, self._lines
            self._progress, self._lines = None, []
            self._scheduled = False
            self._last = self.clock()
        return progress, lines

    def _deliver(self, progress, lines) -> None:
        if progress is None and not lines:
            return
        self.flushes += 1
        for text in lines:
            self.on_line(text)
        if progress is not None:
            self.on_progress(*progress)

    def _flush(self, *_a) -> bool:
        """Im Hauptthread: Ausstehendes abgeben."""
        self._deliver(*self._take())
        return False

    def finish(self, on_done: Callable, ok: bool, error: str) -> None:
        """Aus dem Hintergrund-Thread: zuerst alles Ausstehende, dann on_done(ok, error) – im selben Rückruf."""

        def done() -> bool:
            self._deliver(*self._take())
            on_done(ok, error)
            return False

        self.post(done)


def run(cmd: list[str], stdin_text: str, on_progress, on_line, on_done, *, post: Callable, later: Callable,
        keep_stdin: bool = False, cwd: str | None = None, handle: HelperRun | None = None,
        popen=subprocess.Popen, interval: float = INTERVAL, clock: Callable[[], float] = time.monotonic) -> None:
    """Helfer ausführen (blockiert bis zum Ende; im Hintergrund-Thread aufrufen). Rückrufe über post/later."""
    handle = handle or HelperRun()
    out = Throttle(post, later, on_progress, on_line, interval, clock)
    try:
        proc = popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=cwd)
        handle.proc = proc
        proc.stdin.write(stdin_text)
        if keep_stdin:
            proc.stdin.flush()
        else:
            proc.stdin.close()
    except OSError as e:
        out.finish(on_done, False, str(e))
        return
    ok, last_error = False, ""
    for line in proc.stdout:
        kind, _, text = line.rstrip("\n").partition(" ")
        if kind == "PROGRESS":
            frac, _, msg = text.partition(" ")
            try:
                value = float(frac)
            except ValueError:
                continue
            out.progress(value, msg)
            continue
        if kind == "DONE":
            ok = True
        elif kind == "ERROR":
            last_error = text
        out.line(line.rstrip("\n"))
    rc = proc.wait()
    for stream in (proc.stdin, proc.stdout):
        try:
            stream.close()
        except (OSError, ValueError, AttributeError):
            pass
    if rc != 0 and not last_error:
        last_error = f"Hilfsprogramm beendet mit Code {rc} (sudo-Regel vorhanden? install.sh)"
    out.finish(on_done, ok and rc == 0, last_error)
