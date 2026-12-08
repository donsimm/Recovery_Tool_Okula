"""Ä-048 Teil 1, Abschnitt A (R-agent 1–9): Agent reagiert sauber auf Abbruch, Verbindungsverlust und Fehler.

Ohne Gerät: Fake-Prozesse, Sockets auf localhost, Probe-Ordner."""

import os
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from okula_recovery import agent, deploy, wininstall, wire
from tests.test_offline_tweak import OfflineBase, PINS, START_VALUES, make_hive


class SplitTest(unittest.TestCase):
    """R-agent 1: wimlib-imagex wird bei Abbruch beendet, Sendefehler führen zu einer klaren Meldung."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.bin = self.d / "bin"
        self.bin.mkdir()
        self.procs = []
        real = subprocess.Popen

        def popen(*a, **k):
            p = real(*a, **k)
            self.procs.append(p)
            return p

        patches = [mock.patch.object(wininstall.subprocess, "Popen", popen),
                   mock.patch.dict(os.environ, {"PATH": f"{self.bin}:{os.environ['PATH']}"})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
                p.wait()
        self.tmp.cleanup()

    def fake_wimlib(self, body: str) -> None:
        fake = self.bin / "wimlib-imagex"
        fake.write_text("#!/bin/sh\n" + body)
        fake.chmod(0o755)

    def test_send_error_kills_wimlib(self):
        self.fake_wimlib("exec sleep 30\n")

        def progress(_f):
            raise BrokenPipeError(32, "Broken pipe")

        started = time.monotonic()
        with self.assertRaisesRegex(wininstall.ImagingError, "Verbindung zum Tool unterbrochen"):
            wininstall._split(self.d / "install.wim", self.d / "out/install.swm", 1, 100, progress)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual(len(self.procs), 1)
        self.assertIsNotNone(self.procs[0].returncode, "wimlib-imagex läuft nach dem Abbruch weiter")

    def test_other_error_also_kills(self):
        self.fake_wimlib("exec sleep 30\n")

        def progress(_f):
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            wininstall._split(self.d / "install.wim", self.d / "out/install.swm", 1, 100, progress)
        self.assertIsNotNone(self.procs[0].returncode)

    def test_success_and_error_text(self):
        self.fake_wimlib('echo teil > "$3"\n')
        seen = []
        wininstall._split(self.d / "install.wim", self.d / "out/install.swm", 1, 100, seen.append)
        self.assertEqual(self.procs[0].returncode, 0)
        self.fake_wimlib('echo "ERROR: kein Platz"\nexit 3\n')
        with self.assertRaisesRegex(wininstall.ImagingError, "wimlib-imagex split: ERROR: kein Platz"):
            wininstall._split(self.d / "install.wim", self.d / "out/install.swm", 1, 100, seen.append)


class UmountAndRunTest(unittest.TestCase):
    """R-agent 1 (_umount meldet Fehler) und R-agent 7 (Fehlertext ohne Listenklammern)."""

    def test_umount_failure_logged(self):
        logs = []
        r = subprocess.CompletedProcess(["umount"], 32, "", "umount: /run/x: target is busy.")
        with mock.patch.object(wininstall.subprocess, "run", lambda *a, **k: r):
            self.assertFalse(wininstall._umount(Path("/run/x"), logs.append))
        self.assertEqual(len(logs), 1)
        self.assertIn("Aushängen von /run/x fehlgeschlagen", logs[0])
        self.assertIn("target is busy", logs[0])
        ok = subprocess.CompletedProcess(["umount"], 0, "", "")
        with mock.patch.object(wininstall.subprocess, "run", lambda *a, **k: ok):
            self.assertTrue(wininstall._umount(Path("/run/x"), logs.append))
        self.assertEqual(len(logs), 1)

    def test_run_error_text(self):
        cases = [("zeile 1\nmkfs.vfat: Gerät fehlt\n", "mkfs.vfat: mkfs.vfat: Gerät fehlt"),
                 ("", "mkfs.vfat: fehlgeschlagen")]
        for stderr, expected in cases:
            with self.subTest(stderr=stderr):
                r = subprocess.CompletedProcess(["mkfs.vfat"], 1, "", stderr)
                with mock.patch.object(wininstall.subprocess, "run", lambda *a, **k: r):
                    with self.assertRaises(wininstall.ImagingError) as cm:
                        wininstall._run(["mkfs.vfat", "-F", "32", "/dev/sdz1"])
                self.assertEqual(str(cm.exception), expected)
                self.assertNotIn("[", str(cm.exception))


class LayoutTest(unittest.TestCase):
    """R-agent 9: Start der ersten Partition in MiB (4Kn-Disks), Setup-Partition behält ihre Grösse."""

    def test_start_in_mib(self):
        t = wininstall.layout(256 * 1000**3, 7 * 1024**3, 40 * 1000**3)
        self.assertTrue(t.splitlines()[1].startswith("start=1MiB, size=260MiB"))
        self.assertNotIn("start=2048", t)


class TargetMarkerTest(unittest.TestCase):
    """R-agent 6: target_marker läuft über _safe – kein Schreiben ausserhalb der Windows-Partition."""

    def test_absolute_marker_rejected(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        (d / "efi").mkdir()
        outside = d / "ausserhalb.target"
        written = []
        patches = [
            mock.patch.object(wininstall.imaging, "_find_target",
                              lambda p: {"path": "/dev/sdz", "size": 256 * 1000**3, "partitions": []}),
            mock.patch.object(wininstall.imaging, "_wait_for", lambda parts: None),
            mock.patch.object(wininstall, "EFI_DIR", d / "efi"),
            mock.patch.object(wininstall, "WORK", d / "work"),
            mock.patch.object(wininstall, "subprocess", mock.Mock()),
            mock.patch.object(wininstall, "_run", lambda cmd, input=None: ""),
            mock.patch.object(wininstall, "_wipe", lambda part: None),
            mock.patch.object(wininstall, "_mkfat", lambda part, label: None),
            mock.patch.object(wininstall, "_mkntfs", lambda part, label: written.append("mkntfs")),
            mock.patch.object(wininstall, "_mount", lambda part, where, ntfs=False, ro=False:
                              where.mkdir(parents=True, exist_ok=True)),
            mock.patch.object(wininstall, "_umount", lambda where, log=None: True),
            mock.patch.object(wininstall.wire, "send_json", lambda sock, msg: None),
            mock.patch.object(wininstall.wire, "recv_json", lambda sock: {"type": "end"}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        for marker in (str(outside), "../ausserhalb.target"):
            with self.subTest(marker=marker):
                req = {"disk": "/dev/sdz", "setup_size": 6 * 1024**3, "target_marker": marker, "files": []}
                with self.assertRaisesRegex(wininstall.ImagingError, "Ungültiger Pfad"):
                    wininstall.install(None, req, log=lambda m: None)
                self.assertFalse(outside.exists())
        self.assertEqual(written, [])        # Abbruch vor dem Formatieren der Windows-Partition


class ControlServiceTest(unittest.TestCase):
    """R-agent 2: Handshake-Timeout, Obergrenze gleichzeitiger Verbindungen, accept()-Fehler beenden nichts."""

    def setUp(self):
        self.logs = []
        p = mock.patch.object(agent, "log", lambda msg, show=False: self.logs.append(msg))
        p.start()
        self.addCleanup(p.stop)
        self.clients = []

    def tearDown(self):
        for c in self.clients:
            c.close()

    def start(self, **limits):
        for name, value in limits.items():
            p = mock.patch.object(agent, name, value)
            p.start()
            self.addCleanup(p.stop)
        server = socket.create_server(("127.0.0.1", 0))
        stop = threading.Event()
        t = threading.Thread(target=agent.accept_loop, args=(server, wire.server_context(bytes(32)), stop),
                             daemon=True)
        t.start()

        def shutdown():
            stop.set()
            server.close()
            try:      # accept() aufwecken
                socket.create_connection(server.getsockname(), timeout=1).close()
            except OSError:
                pass
            t.join(5)

        self.addCleanup(shutdown)
        return server.getsockname()

    def idle_client(self, addr) -> socket.socket:
        c = socket.create_connection(addr, timeout=5)
        self.clients.append(c)
        return c

    @staticmethod
    def closed_within(c: socket.socket, seconds: float) -> bool:
        c.settimeout(seconds)
        try:
            return c.recv(1) == b""
        except (TimeoutError, socket.timeout):
            return False
        except ConnectionResetError:
            return True

    def test_silent_client_dropped_after_handshake_timeout(self):
        addr = self.start(HANDSHAKE_TIMEOUT=0.3)
        c = self.idle_client(addr)
        self.assertTrue(self.closed_within(c, 5), "Verbindung ohne Handshake bleibt offen")

    def test_connection_limit(self):
        addr = self.start(HANDSHAKE_TIMEOUT=30, MAX_CONNECTIONS=2)
        first = [self.idle_client(addr) for _ in range(2)]
        time.sleep(0.3)
        extra = self.idle_client(addr)
        self.assertTrue(self.closed_within(extra, 3), "Verbindung über der Obergrenze nicht geschlossen")
        for c in first:
            self.assertFalse(self.closed_within(c, 0.2))
        self.assertTrue(any("mehr als 2 Verbindungen" in m for m in self.logs))
        # Platz wird wieder frei, sobald eine Verbindung endet
        first[0].close()
        time.sleep(0.3)
        again = self.idle_client(addr)
        self.assertFalse(self.closed_within(again, 0.3))

    def test_accept_error_does_not_end_service(self):
        stop = threading.Event()
        calls = []

        def accept():
            calls.append(1)
            if len(calls) >= 3:
                stop.set()
            raise OSError(24, "Too many open files")

        server = mock.Mock(accept=accept)
        with mock.patch.object(agent, "ACCEPT_RETRY", 0):
            agent.accept_loop(server, mock.Mock(), stop)
        self.assertEqual(len(calls), 3)
        self.assertTrue(any("Too many open files" in m for m in self.logs))


class PowerTest(unittest.TestCase):
    """R-agent 3: Neustart/Herunterfahren prüft unmittelbar vorher, ob ein Auftrag läuft."""

    def setUp(self):
        p = mock.patch.object(agent, "log", lambda *a, **k: None)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(agent.job_state.clear_notice)

    def test_busy_disk_blocks_power(self):
        calls = []
        with mock.patch.object(agent, "power_action", calls.append):
            self.assertTrue(agent.disk_locks.acquire("/dev/sdy", "restore"))
            try:
                self.assertFalse(agent.planned_power("reboot"))
                self.assertIn("Neustart nicht ausgeführt", agent.job_state.beacon()["job"])
            finally:
                agent.disk_locks.release("/dev/sdy")
            self.assertEqual(calls, [])
            self.assertTrue(agent.planned_power("poweroff"))
        self.assertEqual(calls, ["poweroff"])

    def test_timers_use_check(self):
        timers = []
        with mock.patch.object(agent.threading, "Timer", lambda *a, **k: timers.append(a) or mock.Mock()), \
                mock.patch.object(agent.wininstall, "install", lambda *a: "0007"), \
                mock.patch.object(agent.wire, "send_json", lambda sock, msg: None):
            agent.run_job(None, ("127.0.0.1", 0), {"disk": "/dev/sdz", "reboot": True}, "install")
        self.assertEqual(timers, [(15, agent.planned_power)])


class DiskPrefixTest(unittest.TestCase):
    """Hinweis ohne Befund: /dev/sda darf /dev/sdaa1 nicht sperren."""

    def test_on_disk(self):
        self.assertTrue(agent.on_disk("/dev/sda1", "/dev/sda"))
        self.assertTrue(agent.on_disk("/dev/sda", "/dev/sda"))
        self.assertTrue(agent.on_disk("/dev/nvme0n1p3", "/dev/nvme0n1"))
        self.assertFalse(agent.on_disk("/dev/sdaa1", "/dev/sda"))
        self.assertFalse(agent.on_disk("/dev/nvme0n10p1", "/dev/nvme0n1"))
        self.assertFalse(agent.on_disk("", "/dev/sda"))


class NoticeThreadTest(unittest.TestCase):
    """R-agent 8: notice/end_notice gleichzeitig aus mehreren Verbindungen ohne Absturz."""

    def test_parallel_notices(self):
        st = agent.JobState()
        errors = []
        with tempfile.NamedTemporaryFile("w") as tty, mock.patch.object(agent, "console", tty.name):
            def worker(n):
                try:
                    for i in range(300):
                        if (i + n) % 3 == 0:
                            st.notice("Image wird geprüft", None, "", result="fertig")
                        else:
                            st.notice("Image wird geprüft", i / 300, "sda1")
                except Exception as e:       # TypeError ohne Sperre
                    errors.append(e)

            threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(errors, [])


class DeliverRollbackTest(unittest.TestCase):
    """R-agent 4: scheitert das Ersetzen eines Desktop-Ordners, bleibt der alte Stand."""

    def test_old_folder_restored(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        desktop = Path(tmp.name) / "Desktop"
        (desktop / "Kunde").mkdir(parents=True)
        (desktop / "Kunde/alt.txt").write_text("alter Stand")

        class Mounts:
            def __init__(self, write=False):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return None

        def receive(sock, stage, items, total, report):
            (stage / "Kunde").mkdir()
            (stage / "Kunde/neu.txt").write_text("neuer Stand")
            return 1, 11

        real_rename = Path.rename

        def rename(self, target):
            if self.name == "Kunde" and self.parent.name.startswith(deploy.STAGE_PREFIX):
                raise OSError(28, "Kein Platz")
            return real_rename(self, target)

        with mock.patch.object(deploy.filebackup, "Mounts", Mounts), \
                mock.patch.object(deploy, "_windows_root", lambda m, disk: Path(tmp.name)), \
                mock.patch.object(deploy, "public_desktop", lambda root: desktop), \
                mock.patch.object(deploy, "_receive_into", receive), \
                mock.patch.object(deploy.wire, "send_json", lambda sock, msg: None), \
                mock.patch.object(Path, "rename", rename):
            with self.assertRaisesRegex(OSError, "Kein Platz"):
                deploy.deliver(None, {"disk": "/dev/sdz", "items": ["Kunde"], "bytes": 11})
        self.assertEqual((desktop / "Kunde/alt.txt").read_text(), "alter Stand")
        self.assertEqual([p.name for p in desktop.iterdir()], ["Kunde"])   # Zwischenordner weg


class TweakOfflineRestTest(OfflineBase):
    """R-agent 5: Fehler beim Umbenennen der Startmenü-Dateien bzw. bei der Marke → offline_error statt Abbruch."""

    def test_error_after_hive_reported(self):
        self.hive.write_bytes(make_hive({deploy.EXPLORER_KEY: START_VALUES}))
        self.profile("Okula-test", "start2.bin")
        with mock.patch.object(deploy, "reset_start_layouts", side_effect=OSError(28, "Kein Platz auf dem Gerät")):
            res = deploy.tweak_offline(self.root, {"start_pins": PINS}, run=self.fake(None))
        self.assertIn("Kein Platz", res["offline_error"])
        self.assertFalse((self.okula / deploy.START_MARKER).exists())   # keine Marke: Startskript holt es nach


if __name__ == "__main__":
    unittest.main()
