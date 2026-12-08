"""B-032: Absturz- und Hänger-Protokoll (okula_recovery.absturz) – ohne GTK."""

import faulthandler
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from okula_recovery import absturz

ROOT = Path(__file__).resolve().parent.parent


class FakeClock:
    def __init__(self, t: float = 0.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


class HookGuard:
    """sys.excepthook / threading.excepthook / faulthandler nach dem Test wiederherstellen; bisherige Hooks still."""

    def __enter__(self):
        self.sys_hook, self.thread_hook = sys.excepthook, threading.excepthook
        self.fault = faulthandler.is_enabled()
        self.calls = []
        sys.excepthook = lambda *a: self.calls.append(("sys", a[0]))
        threading.excepthook = lambda args: self.calls.append(("thread", args.exc_type))
        return self

    def __exit__(self, *_exc):
        sys.excepthook, threading.excepthook = self.sys_hook, self.thread_hook
        faulthandler.disable()
        if self.fault:
            faulthandler.enable()
        return False


class CrashLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state" / "okula-recovery" / absturz.LOG_NAME

    def tearDown(self):
        self.tmp.cleanup()

    def test_path_in_local_state(self):
        self.assertEqual(absturz.log_path(Path("/home/x")),
                         Path("/home/x/.local/state/okula-recovery/absturz.log"))

    def test_thread_exception_is_logged_and_old_hook_still_runs(self):
        log = absturz.CrashLog(self.path, "9.9")
        with HookGuard() as guard:
            log.install_hooks()

            def boom():
                raise ValueError("kaputt im Thread")

            t = threading.Thread(target=boom, name="Arbeiter-7")
            t.start()
            t.join()
        text = self.path.read_text()
        self.assertIn("Version 9.9", text)
        self.assertIn("Thread Arbeiter-7", text)
        self.assertIn("Traceback", text)
        self.assertIn("ValueError: kaputt im Thread", text)
        self.assertIn("in boom", text)
        self.assertEqual(guard.calls, [("thread", ValueError)])      # normales Verhalten bleibt

    def test_main_thread_exception_via_sys_excepthook(self):
        log = absturz.CrashLog(self.path, "1.2")
        with HookGuard() as guard:
            log.install_hooks()
            try:
                raise RuntimeError("Rückruf kaputt")
            except RuntimeError:
                sys.excepthook(*sys.exc_info())
        text = self.path.read_text()
        self.assertIn("Thread MainThread", text)
        self.assertIn("RuntimeError: Rückruf kaputt", text)
        self.assertRegex(text, r"=== \d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} · Version 1\.2")
        self.assertEqual(guard.calls, [("sys", RuntimeError)])

    def test_rotation_from_max_size(self):
        self.assertEqual(absturz.MAX_SIZE, 1_000_000)
        log = absturz.CrashLog(self.path, "1", max_size=200)
        log.write("erster", "x" * 300)
        log.write("zweiter")
        old = self.path.with_name("absturz.log.1")
        self.assertIn("erster", old.read_text())
        self.assertIn("zweiter", self.path.read_text())
        self.assertNotIn("erster", self.path.read_text())
        log.write("dritter", "y" * 300)
        log.write("vierter")
        self.assertIn("dritter", old.read_text())                    # nur eine Generation
        self.assertFalse(self.path.with_name("absturz.log.2").exists())

    def test_write_errors_never_escape(self):
        blocker = Path(self.tmp.name) / "datei"
        blocker.write_text("")
        log = absturz.CrashLog(blocker / "unter" / "absturz.log", "1")   # Ordner ist eine Datei
        self.assertFalse(log.write("geht nicht"))
        self.assertFalse(log.enable_faulthandler())
        with HookGuard() as guard:
            log.install_hooks()
            t = threading.Thread(target=lambda: 1 / 0)
            t.start()
            t.join()
        self.assertEqual(guard.calls, [("thread", ZeroDivisionError)])

    def test_install_never_raises(self):
        blocker = Path(self.tmp.name) / "datei"
        blocker.write_text("")
        with HookGuard():
            log = absturz.install("1", blocker / "x.log")
        self.assertIsNotNone(log)

    def test_hard_crash_lands_in_log(self):
        """faulthandler: Speicherzugriffsfehler in einem eigenen Prozess → Stacks im Protokoll."""
        code = ("import faulthandler, resource, sys; from pathlib import Path; "
                "resource.setrlimit(resource.RLIMIT_CORE, (0, 0)); "
                "from okula_recovery import absturz; absturz.install('7.7', Path(sys.argv[1])); "
                "faulthandler._sigsegv()")
        r = subprocess.run([sys.executable, "-c", code, str(self.path)], cwd=ROOT, capture_output=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        text = self.path.read_text()
        self.assertIn("Tool gestartet", text)
        self.assertIn("Fatal Python error", text)


class HangWatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / absturz.LOG_NAME
        self.log = absturz.CrashLog(self.path, "3.0")

    def tearDown(self):
        self.tmp.cleanup()

    def test_hang_reported_once_then_free(self):
        clock = FakeClock(100.0)
        watch = absturz.HangWatch(self.log, threshold=10, clock=clock, stacks=lambda: "STACKS-ALLER-THREADS")
        watch.beat()
        clock.t = 105
        self.assertEqual(watch.check(), "")
        clock.t = 112
        self.assertEqual(watch.check(), "haengt")
        clock.t = 125
        self.assertEqual(watch.check(), "")                 # einmal je Hänger
        watch.beat()                                         # Hauptschleife läuft wieder (bei 125)
        clock.t = 126
        self.assertEqual(watch.check(), "frei")
        self.assertEqual(watch.check(), "")
        self.assertEqual(watch.reported, [("haengt", 12), ("frei", 25)])
        text = self.path.read_text()
        self.assertIn("Hauptschleife hängt seit 12 s", text)
        self.assertIn("STACKS-ALLER-THREADS", text)
        self.assertIn("Hauptschleife wieder frei nach 25 s", text)
        self.assertEqual(text.count("hängt seit"), 1)

    def test_regular_beats_never_report(self):
        clock = FakeClock()
        watch = absturz.HangWatch(self.log, threshold=10, clock=clock)
        for t in range(0, 100):
            clock.t = t
            watch.beat()
            self.assertEqual(watch.check(), "")
        self.assertFalse(self.path.exists())

    def test_blocked_beat_thread_with_real_watcher(self):
        """Künstlich blockierter „Hauptschleifen“-Takt: echter Wächter-Thread, echte Stacks."""
        watch = absturz.HangWatch(self.log, threshold=0.3)
        stop = threading.Event()

        def main_loop():
            end = time.monotonic() + 0.3
            while time.monotonic() < end:
                watch.beat()
                time.sleep(0.02)
            blocked_in_slow_callback()
            for _ in range(10):
                watch.beat()
                time.sleep(0.02)
            stop.set()

        def blocked_in_slow_callback():
            time.sleep(1.0)

        watch.start(every=0.05)
        t = threading.Thread(target=main_loop, name="Hauptschleife-Test")
        t.start()
        t.join(10)
        stop.wait(10)
        time.sleep(0.2)
        watch.stop()
        kinds = [k for k, _ in watch.reported]
        self.assertEqual(kinds, ["haengt", "frei"])
        text = self.path.read_text()
        self.assertIn("Thread Wächter", text)
        self.assertIn("Hauptschleife-Test", text)
        self.assertIn("blocked_in_slow_callback", text)     # Stack zeigt, wo es hängt

    def test_thread_stacks_main_first(self):
        text = absturz.thread_stacks()
        self.assertTrue(text.startswith("--- Thread MainThread"))
        self.assertIn("test_thread_stacks_main_first", text)

    def test_check_never_raises(self):
        def broken():
            raise OSError("kaputt")
        watch = absturz.HangWatch(self.log, threshold=1, clock=FakeClock(0), stacks=broken)
        watch.clock = FakeClock(5)
        self.assertEqual(watch.check(), "")


if __name__ == "__main__":
    unittest.main()
