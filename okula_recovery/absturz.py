"""Absturz- und Hänger-Protokoll des Tools – ohne GTK, gut testbar.

Datei ``~/.local/state/okula-recovery/absturz.log`` (unter sudo im Home von SUDO_USER, Besitz SUDO_USER).
Darin landen:

- harte Abstürze (Speicherzugriffsfehler o. ä.) über ``faulthandler`` – Stacks aller Threads,
- nicht abgefangene Ausnahmen im Hauptthread (``sys.excepthook``, auch Ausnahmen in GTK-Rückrufen) und in
  Hintergrund-Threads (``threading.excepthook``) – mit Zeitstempel, Version und Threadname,
- Hänger der Hauptschleife: Der Hauptthread meldet sich jede Sekunde (``HangWatch.beat`` per GLib-Timer). Ist er
  länger als HANG_AFTER Sekunden still, schreibt der Wächter-Thread einmal die Stacks aller Threads ins Protokoll
  und, sobald die Hauptschleife weiterläuft, „Hauptschleife wieder frei nach N s“.

Ab MAX_SIZE wird die Datei in ``absturz.log.1`` umbenannt (eine Generation). Fehler beim Schreiben des Protokolls
werden nie nach aussen getragen; die zuvor gesetzten Hooks laufen danach unverändert weiter.
"""

from __future__ import annotations

import faulthandler
import os
import pwd
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Callable

from okula_recovery.projekt import user_home

LOG_NAME = "absturz.log"
MAX_SIZE = 1_000_000      # Bytes; darüber → absturz.log.1
HANG_AFTER = 10.0         # s ohne Lebenszeichen der Hauptschleife = Hänger
BEAT_MS = 1000            # Takt der Hauptschleife (GLib.timeout_add)
CHECK_EVERY = 1.0         # s zwischen zwei Prüfungen des Wächters


def log_path(home: Path | None = None) -> Path:
    return (home or user_home()) / ".local" / "state" / "okula-recovery" / LOG_NAME


def _sudo_owner() -> tuple[int, int] | None:
    user = os.environ.get("SUDO_USER")
    if os.geteuid() != 0 or not user:
        return None
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return None
    return pw.pw_uid, pw.pw_gid


def stamp(now: float | None = None) -> str:
    t = time.time() if now is None else now
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d}"


def thread_stacks(frames: dict | None = None, threads: list | None = None) -> str:
    """Stacks aller Threads als Text, Hauptthread zuerst."""
    frames = sys._current_frames() if frames is None else frames
    threads = threading.enumerate() if threads is None else threads
    names = {t.ident: t.name for t in threads}
    main = threading.main_thread().ident
    out = []
    for ident in sorted(frames, key=lambda i: (i != main, names.get(i, ""), i)):
        out.append(f"--- Thread {names.get(ident, '?')} ({ident}) ---")
        out.append("".join(traceback.format_stack(frames[ident])).rstrip("\n"))
    return "\n".join(out)


class CrashLog:
    """Protokolldatei. write() wirft nie; Rotation ab max_size auf <Datei>.1."""

    def __init__(self, path: Path, version: str = "", max_size: int = MAX_SIZE,
                 clock: Callable[[], float] = time.time):
        self.path, self.version, self.max_size, self.clock = Path(path), version, max_size, clock
        self._lock = threading.Lock()
        self._fault_file = None
        self._owner = _sudo_owner()

    # ---------- Datei ----------

    def _prepare_dir(self) -> None:
        missing = [p for p in (self.path.parent, *self.path.parent.parents) if not p.exists()]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self._owner:
            for p in missing:
                try:
                    os.chown(p, *self._owner)
                except OSError:
                    pass

    def _own(self, path: Path) -> None:
        if self._owner:
            try:
                os.chown(path, *self._owner)
            except OSError:
                pass

    def _rotate_if_big(self) -> bool:
        try:
            if self.path.stat().st_size < self.max_size:
                return False
        except OSError:
            return False
        os.replace(self.path, self.path.with_name(self.path.name + ".1"))
        return True

    def write(self, title: str, body: str = "", thread: str | None = None) -> bool:
        """Eintrag anhängen: Kopfzeile mit Zeitstempel, Version und Thread, darunter body. False = nicht geschrieben."""
        try:
            name = thread if thread is not None else threading.current_thread().name
            head = f"=== {stamp(self.clock())} · Version {self.version or '?'} · Thread {name} · {title}"
            text = head + "\n" + (body.rstrip("\n") + "\n" if body else "")
            with self._lock:
                self._prepare_dir()
                rotated = self._rotate_if_big()
                new = not self.path.exists()
                with open(self.path, "a", encoding="utf-8", errors="replace") as f:
                    f.write(text)
                    f.flush()
                if new:
                    self._own(self.path)
                if rotated and self._fault_file is not None:
                    self._enable_faulthandler()
            return True
        except Exception:  # Protokoll darf das Tool nie stören
            return False

    # ---------- harte Abstürze ----------

    def _enable_faulthandler(self) -> None:
        old = self._fault_file
        f = open(self.path, "a", encoding="utf-8")
        faulthandler.enable(file=f, all_threads=True)
        self._fault_file = f
        if old is not None:
            try:
                old.close()
            except OSError:
                pass

    def enable_faulthandler(self) -> bool:
        try:
            with self._lock:
                self._prepare_dir()
                self._rotate_if_big()
                new = not self.path.exists()
                self._enable_faulthandler()
                if new:
                    self._own(self.path)
            return True
        except Exception:
            return False

    # ---------- Ausnahmen ----------

    def exception(self, exc_type, exc, tb, thread: str | None = None, where: str = "Ausnahme") -> None:
        try:
            body = "".join(traceback.format_exception(exc_type, exc, tb))
        except Exception:
            body = f"{exc_type!r}: {exc!r}"
        self.write(f"{where}: {getattr(exc_type, '__name__', exc_type)}", body, thread)

    def install_hooks(self) -> None:
        """sys.excepthook und threading.excepthook: zuerst ins Protokoll, dann der zuvor gesetzte Hook."""
        prev_sys, prev_thread = sys.excepthook, threading.excepthook

        def sys_hook(exc_type, exc, tb):
            if not issubclass(exc_type, KeyboardInterrupt):
                self.exception(exc_type, exc, tb, where="Nicht abgefangene Ausnahme")
            prev_sys(exc_type, exc, tb)

        def thread_hook(args):
            if args.exc_type is not SystemExit:
                name = args.thread.name if args.thread is not None else "?"
                self.exception(args.exc_type, args.exc_value, args.exc_traceback, thread=name,
                               where="Nicht abgefangene Ausnahme im Thread")
            prev_thread(args)

        sys.excepthook = sys_hook
        threading.excepthook = thread_hook


class HangWatch:
    """Wächter der Hauptschleife. beat() im Hauptthread (Timer), check() im Wächter-Thread.

    Ohne GTK testbar: clock und report lassen sich ersetzen, check() direkt aufrufen."""

    def __init__(self, log: CrashLog | None, threshold: float = HANG_AFTER,
                 clock: Callable[[], float] = time.monotonic, stacks: Callable[[], str] = thread_stacks):
        self.log, self.threshold, self.clock, self.stacks = log, threshold, clock, stacks
        self.last = clock()
        self.hang_since: float | None = None   # letzter Takt vor dem laufenden Hänger
        self.reported: list[tuple[str, float]] = []   # („haengt“|„frei“, Sekunden) – für Tests und Übersicht
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def beat(self) -> bool:
        """Lebenszeichen der Hauptschleife (GLib.timeout_add: True = weiterlaufen)."""
        self.last = self.clock()
        return True

    def check(self) -> str:
        """Einmal prüfen. Rückgabe: „haengt“ (eben erkannt), „frei“ (Hänger vorbei) oder ""."""
        try:
            now, last = self.clock(), self.last
            if self.hang_since is None:
                if now - last <= self.threshold:
                    return ""
                self.hang_since = last
                seconds = now - last
                self.reported.append(("haengt", seconds))
                if self.log is not None:
                    self.log.write(f"Hauptschleife hängt seit {seconds:.0f} s", self.stacks(), thread="Wächter")
                return "haengt"
            if last > self.hang_since:
                seconds = last - self.hang_since
                self.hang_since = None
                self.reported.append(("frei", seconds))
                if self.log is not None:
                    self.log.write(f"Hauptschleife wieder frei nach {seconds:.0f} s", thread="Wächter")
                return "frei"
            return ""
        except Exception:  # Wächter darf nie sterben oder stören
            return ""

    def _run(self, every: float) -> None:
        while not self._stop.wait(every):
            self.check()

    def start(self, every: float = CHECK_EVERY) -> None:
        if self._thread is None:
            self.last = self.clock()
            self._thread = threading.Thread(target=self._run, args=(every,), name="Hänger-Wächter", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        """Testhilfe: im Tool läuft der Wächter bis zum Programmende."""
        self._stop.set()


def install(version: str, path: Path | None = None) -> CrashLog | None:
    """Beim Start des Tools: Protokoll, faulthandler und Hooks einrichten. Nie eine Ausnahme nach aussen."""
    try:
        log = CrashLog(path or log_path(), version)
        log.enable_faulthandler()
        log.install_hooks()
        log.write(f"Tool gestartet (PID {os.getpid()})")
        return log
    except Exception:
        return None
