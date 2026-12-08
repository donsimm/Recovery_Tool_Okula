"""B-032: Ausgabe des Root-Helfers gedrosselt an die Oberfläche (okula_recovery.helperlauf) – ohne GTK."""

import sys
import threading
import time
import unittest

from okula_recovery import helperlauf


class Recorder:
    """Rückrufe der Oberfläche mitschreiben."""

    def __init__(self):
        self.events = []
        self.done = threading.Event()

    def progress(self, frac, msg):
        self.events.append(("progress", frac, msg))
        return False

    def line(self, text):
        self.events.append(("line", text))
        return False

    def finished(self, ok, error):
        self.events.append(("done", ok, error))
        self.done.set()
        return False

    def kinds(self, kind):
        return [e for e in self.events if e[0] == kind]


class Queue:
    """post/later wie GLib, aber erst beim drain() ausgeführt (die Hauptschleife ist beschäftigt)."""

    def __init__(self):
        self.items = []

    def post(self, fn, *args):
        self.items.append((fn, args))

    def later(self, _ms, fn):
        self.items.append((fn, ()))

    def drain(self):
        n = 0
        while self.items:
            fn, args = self.items.pop(0)
            self.assert_false(fn(*args))
            n += 1
        return n

    @staticmethod
    def assert_false(result):
        if result:
            raise AssertionError("Rückruf gibt True zurück – GLib würde ihn wiederholen")


def python(code: str) -> list[str]:
    return [sys.executable, "-c", code]


class RunTest(unittest.TestCase):
    def run_helper(self, code, stdin_text="", **kw):
        rec, q = Recorder(), Queue()
        helperlauf.run(python(code), stdin_text, rec.progress, rec.line, rec.finished, post=q.post, later=q.later, **kw)
        posted = len(q.items)
        q.drain()
        return rec, posted

    def test_10000_progress_lines_few_callbacks_last_value_arrives(self):
        code = ("import sys\n"
                "for i in range(10000):\n"
                "    print(f'PROGRESS {i / 10000:.4f} Schritt {i}')\n"
                "print('INFO Bootlader geholt')\n"
                "print('DONE Netzwerkstart vorbereitet')\n")
        rec, posted = self.run_helper(code)
        self.assertLessEqual(posted, 3)                       # früher: 10 002 einzelne idle_add
        progress = rec.kinds("progress")
        self.assertLessEqual(len(progress), 2)
        self.assertEqual(progress[-1], ("progress", 0.9999, "Schritt 9999"))   # letzter Wert kommt an
        self.assertEqual(rec.kinds("line"), [("line", "INFO Bootlader geholt"),
                                             ("line", "DONE Netzwerkstart vorbereitet")])
        self.assertEqual(rec.events[-1], ("done", True, ""))
        self.assertEqual(len(rec.kinds("done")), 1)

    def test_error_unchanged(self):
        rec, _ = self.run_helper("print('PROGRESS 0.5 halb'); print('ERROR ISO kaputt'); raise SystemExit(1)")
        self.assertEqual(rec.events[-1], ("done", False, "ISO kaputt"))
        self.assertIn(("line", "ERROR ISO kaputt"), rec.events)
        self.assertIn(("progress", 0.5, "halb"), rec.events)

    def test_exit_code_without_error_line(self):
        rec, _ = self.run_helper("raise SystemExit(3)")
        self.assertEqual(rec.events, [("done", False,
                                       "Hilfsprogramm beendet mit Code 3 (sudo-Regel vorhanden? install.sh)")])

    def test_done_but_bad_exit_code_is_not_ok(self):
        rec, _ = self.run_helper("print('DONE fertig'); raise SystemExit(1)")
        self.assertEqual(rec.events[-1][:2], ("done", False))

    def test_bad_progress_value_ignored(self):
        rec, _ = self.run_helper("print('PROGRESS abc kaputt'); print('PROGRESS 0.25 ok'); print('DONE x')")
        self.assertEqual(rec.kinds("progress"), [("progress", 0.25, "ok")])

    def test_stdin_closed_without_keep_stdin(self):
        rec, _ = self.run_helper("import sys; print('INFO ' + ','.join(sys.stdin.read().split())); print('DONE x')",
                                 "a\nb\n")
        self.assertIn(("line", "INFO a,b"), rec.events)                  # EOF kam: stdin wurde geschlossen
        self.assertEqual(rec.events[-1], ("done", True, ""))

    def test_popen_error(self):
        rec, q = Recorder(), Queue()
        helperlauf.run(["/nicht/vorhanden/okula-helfer"], "", rec.progress, rec.line, rec.finished,
                       post=q.post, later=q.later)
        q.drain()
        self.assertEqual(len(rec.events), 1)
        self.assertEqual(rec.events[0][:2], ("done", False))
        self.assertIn("okula-helfer", rec.events[0][2])

    def test_keep_stdin_and_cancel(self):
        code = ("import sys\n"
                "key = sys.stdin.readline().strip()\n"
                "print('INFO Schlüssel ' + key, flush=True)\n"
                "for line in sys.stdin:\n"
                "    if line.strip() == 'CANCEL':\n"
                "        print('ERROR Abgebrochen', flush=True)\n"
                "        raise SystemExit(1)\n")
        rec, handle = Recorder(), helperlauf.HelperRun()
        lock = threading.Lock()
        pending = []

        def post(fn, *args):
            with lock:
                pending.append((fn, args))

        t = threading.Thread(target=helperlauf.run, args=(python(code), "abc\n", rec.progress, rec.line, rec.finished),
                             kwargs={"post": post, "later": lambda _ms, fn: post(fn), "keep_stdin": True,
                                     "handle": handle})
        t.start()
        for _ in range(200):
            if handle.proc is not None:
                break
            time.sleep(0.02)
        time.sleep(0.2)
        handle.cancel()
        t.join(20)
        self.assertFalse(t.is_alive())
        for fn, args in pending:
            fn(*args)
        self.assertIn(("line", "INFO Schlüssel abc"), rec.events)
        self.assertEqual(rec.events[-1], ("done", False, "Abgebrochen"))


class SimLoop:
    """Hauptschleife, die sofort reagiert: post läuft gleich, later nach Ablauf der (simulierten) Zeit."""

    def __init__(self):
        self.t = 0.0
        self.timers = []
        self.dispatched = 0

    def clock(self):
        return self.t

    def post(self, fn, *args):
        self.dispatched += 1
        assert fn(*args) is False

    def later(self, ms, fn):
        self.timers.append((self.t + ms / 1000, fn))

    def advance(self, dt):
        self.t += dt
        due = [x for x in self.timers if x[0] <= self.t]
        self.timers = [x for x in self.timers if x[0] > self.t]
        for _, fn in due:
            self.dispatched += 1
            assert fn() is False


class ThrottleTest(unittest.TestCase):
    def test_at_most_ten_per_second_and_lines_in_order(self):
        loop, rec = SimLoop(), Recorder()
        th = helperlauf.Throttle(loop.post, loop.later, rec.progress, rec.line, interval=0.1, clock=loop.clock)
        for i in range(10000):              # 10 000 Zeilen in 10 s (simuliert)
            th.progress(i / 10000, f"Schritt {i}")
            if i % 1000 == 0:
                th.line(f"INFO {i}")
            loop.advance(0.001)
        th.finish(rec.finished, True, "")
        self.assertLessEqual(loop.dispatched, 10 / 0.1 + 3)
        self.assertGreaterEqual(len(rec.kinds("progress")), 50)     # Balken bleibt lebendig
        self.assertEqual(rec.kinds("progress")[-1], ("progress", 0.9999, "Schritt 9999"))
        self.assertEqual([e[1] for e in rec.kinds("line")], [f"INFO {i}" for i in range(0, 10000, 1000)])
        self.assertEqual(rec.events[-1], ("done", True, ""))

    def test_quiet_phase_still_delivers_last_value(self):
        """Nach einem Schub Zeilen kommt minutenlang nichts: der letzte Wert erscheint trotzdem (Timer)."""
        loop, rec = SimLoop(), Recorder()
        th = helperlauf.Throttle(loop.post, loop.later, rec.progress, rec.line, interval=0.1, clock=loop.clock)
        th.progress(0.1, "a")
        th.progress(0.2, "b")
        th.progress(0.45, "Agent-Teil wird gebaut")
        self.assertEqual(rec.kinds("progress"), [("progress", 0.1, "a")])
        loop.advance(0.2)
        self.assertEqual(rec.kinds("progress")[-1], ("progress", 0.45, "Agent-Teil wird gebaut"))
        self.assertEqual(len(rec.kinds("progress")), 2)

    def test_finish_flushes_before_done(self):
        q, rec = Queue(), Recorder()
        th = helperlauf.Throttle(q.post, q.later, rec.progress, rec.line, interval=0.1)
        th.line("INFO eins")
        th.progress(1.0, "Fertig")
        th.line("DONE fertig")
        th.finish(rec.finished, True, "")
        q.drain()
        self.assertEqual(rec.events, [("line", "INFO eins"), ("line", "DONE fertig"), ("progress", 1.0, "Fertig"),
                                      ("done", True, "")])


if __name__ == "__main__":
    unittest.main()
