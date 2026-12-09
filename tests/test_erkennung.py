"""Geräte-Erkennung absichern und richtiges Gerät bzw. richtige Disk vor dem Löschen."""

import ast
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import agentclient, automation, config, devices, discovery, jobs, nas
from tests.test_automation_nas import FakeNas

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "okula_recovery" / "ui.py"
SRC = UI.read_text(encoding="utf-8")


def ui_function(name: str) -> str:
    for node in ast.walk(ast.parse(SRC)):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(SRC, node)
    raise AssertionError(f"{name} fehlt in ui.py")


def wait_for(cond, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def beacon(**over) -> bytes:
    msg = {"type": discovery.BEACON_TYPE, "proto": discovery.PROTOCOL_VERSION, "id": "uuid-1", "mac": "",
           "control": 47812}
    msg.update(over)
    return json.dumps(msg).encode()


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


# ---------- Geräte-Erkennung absichern ----------

class PortRangeTest(unittest.TestCase):
    def test_control_port_only_1024_to_65535(self):
        for value, port in ((47812, 47812), (1024, 1024), (65535, 65535), (1023, 0), (22, 0), (445, 0),
                            (0, 0), (70000, 65535), ("x", 0), (None, 0), (-5, 0)):
            info = discovery.parse_beacon(beacon(control=value), "10.0.0.9")
            self.assertEqual(info.control_port, port, value)


class BeaconLimitTest(unittest.TestCase):
    def test_per_ip_and_window(self):
        clock = Clock()
        limit = discovery.BeaconLimit(clock)
        ok = [limit.allow("10.0.0.1") for _ in range(limit.PER_IP + 5)]
        self.assertEqual(ok.count(True), limit.PER_IP)
        self.assertFalse(ok[-1])
        self.assertTrue(limit.allow("10.0.0.2"))              # andere IP unabhängig
        clock.t += limit.WINDOW + 0.1
        self.assertTrue(limit.allow("10.0.0.1"))               # Fenster vorbei → wieder erlaubt

    def test_normal_agent_never_limited(self):
        clock = Clock()
        limit = discovery.BeaconLimit(clock)
        for _ in range(200):                                    # alle 3 s ein Beacon, 10 min lang
            self.assertTrue(limit.allow("10.0.0.1"))
            clock.t += 3

    def test_max_ips(self):
        clock = Clock()
        limit = discovery.BeaconLimit(clock)
        limit.MAX_IPS = 3
        self.assertTrue(all(limit.allow(f"10.0.0.{i}") for i in range(3)))
        self.assertFalse(limit.allow("10.0.0.99"))             # Liste voll
        self.assertTrue(limit.allow("10.0.0.1"))               # bekannte weiter
        clock.t += limit.WINDOW + 1
        self.assertTrue(limit.allow("10.0.0.99"))              # alte abgelaufen → Platz
        self.assertLessEqual(len(limit._hits), 3)

    def test_room_for_agents(self):
        agents = {f"id-{i}": None for i in range(discovery.MAX_AGENTS)}
        self.assertFalse(discovery.room_for(agents, "neu"))
        self.assertTrue(discovery.room_for(agents, "id-5"))     # bekannte immer
        del agents["id-5"]
        self.assertTrue(discovery.room_for(agents, "neu"))


class ListenerFloodTest(unittest.TestCase):
    def test_flood_from_one_ip_dropped_without_ack(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        got = []
        listener = discovery.Listener(got.append, port=port, server_name="srv")
        listener.limit.PER_IP = 3
        listener.start()
        acks = 0
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                sender.settimeout(0.5)
                for i in range(8):
                    sender.sendto(beacon(id=f"fake-{i}"), ("127.0.0.1", port))
                try:
                    while True:
                        sender.recvfrom(1024)
                        acks += 1
                except (TimeoutError, socket.timeout):
                    pass
            self.assertTrue(wait_for(lambda: len(got) >= 3, 2))
            time.sleep(0.2)
        finally:
            listener.stop()
        self.assertEqual(len(got), 3)
        self.assertEqual(acks, 3)                               # kein Reflektor für die Flut


class UiNoDeviceFromBeaconTest(unittest.TestCase):
    """Quelltext-Prüfung (ui.py braucht GTK): Geräte entstehen nur aus einem erfolgreichen Inventar-Abruf."""

    def test_beacon_fallback_gone(self):
        self.assertNotIn("beacon_inventory", SRC)
        self.assertNotIn("self.store.register(", ui_function("_on_agent"))

    def test_register_only_after_successful_inventory(self):
        body = ui_function("fetch_inventory")
        error_branch = body[body.index("if isinstance(result, Exception):"):body.index("inv = result")]
        self.assertNotIn("register", error_branch)
        self.assertIn("return", error_branch)
        self.assertIn("self.inv_retry[aid]", error_branch)      # später noch einmal versuchen
        self.assertLess(body.index("inv = result"), body.index("self.store.register("))

    def test_agents_bounded(self):
        body = ui_function("_on_agent")
        self.assertLess(body.index("discovery.room_for(self.agents, aid)"), body.index("self.agents[aid] = info"))


# ---------- richtiges Gerät und richtige Disk vor dem Löschen ----------

class MacCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        nas_dir = Path(self.tmp.name) / "nas"
        img = nas_dir / "images/Master"
        img.mkdir(parents=True)
        nas.set_master(img, True)
        self.store = devices.DeviceStore(Path(self.tmp.name) / "geraete")
        self.engine = automation.Engine(self.store, jobs.JobManager(), b"k" * 32, lambda: str(nas_dir),
                                        lambda: config.Config(automation_max=1))
        self.counted = []

        def countdown(ip, key, seconds, title, cancel, tick, port):
            self.counted.append(ip)
            return "tool"                                       # nie löschen – nur, ob gestartet wurde

        self.patch = mock.patch.object(agentclient, "countdown", countdown)
        self.patch.start()
        inv = {"dmi": {"product_uuid": "11111111-2222-3333-4444-555555555555"},
               "network": [{"name": "enp1s0", "mac": "3c:52:82:00:00:0a"}]}
        self.dev, _ = self.store.register("11111111-2222-3333-4444-555555555555", "10.0.0.5", "3c:52:82:00:00:0a",
                                          inv, "Gerät A")
        self.dev.name = "Gerät A"
        self.dev.automation = automation.Settings(enabled=True, image="images/Master", disk_key="S1").to_dict()
        self.store.save(self.dev)

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def agent(self, mac):
        return SimpleNamespace(ip="10.0.0.6", control_port=47812, mac=mac)

    def test_same_board_uuid_other_mac_not_deleted(self):
        """Baugleiches Gerät B mit gleicher Board-UUID meldet sich, Gerät A ist offline."""
        self.assertFalse(self.engine.consider(self.dev, self.agent("3C:52:82:00:00:0B")))
        run = self.engine.run(self.dev.id)
        self.assertEqual(run.phase, "error")
        self.assertIn("3c:52:82:00:00:0b ist von „Gerät A“ nicht bekannt", run.text)
        self.assertIn("Nichts gelöscht", automation.settings(self.dev).last_error)
        self.assertEqual(self.dev.history[-1]["ok"], False)
        self.assertEqual(self.counted, [])                      # kein Countdown, kein Auftrag
        self.assertFalse(self.engine.consider(self.dev, self.agent("3c:52:82:00:00:0b")))   # bis getrennt
        self.engine.offline(self.dev.id)
        self.assertNotIn(self.dev.id, self.engine.runs)

    def test_known_mac_starts(self):
        self.assertTrue(self.engine.consider(self.dev, self.agent("3C:52:82:00:00:0A")))
        self.assertTrue(wait_for(lambda: self.engine.run(self.dev.id).phase == "cancelled"))
        self.assertEqual(self.counted, ["10.0.0.6"])

    def test_not_checkable_starts(self):
        """Keine bzw. lokal vergebene MAC (VM, Tethering) oder Gerät ohne bekannte MAC: kein Abgleich möglich."""
        self.assertEqual(automation.mac_mismatch(self.dev, self.agent("")), "")
        self.assertEqual(automation.mac_mismatch(self.dev, self.agent("52:54:00:12:34:56")), "")
        self.assertEqual(automation.mac_mismatch(SimpleNamespace(name="x", macs=[]), self.agent("3c:52:82:0:0:b")), "")
        self.assertEqual(automation.mac_mismatch(self.dev, SimpleNamespace(ip="1", control_port=1)), "")


class SameFactoryIdSequenceTest(unittest.TestCase):
    """Gerät B mit gleicher Werks-UUID wie A, Folge B, A, B – nie die Automatisierung von A auf B.
    Nachgebildet wie in ui.py: Beacon → vorläufige Zuordnung (match ohne Inventar) → consider, danach Inventar →
    register; war die vorläufige Zuordnung falsch, wird sie samt Automatisierung zurückgenommen."""

    U = "5a5b5c5d-1111-2222-3333-444455556666"
    A = ("10.0.0.5", "24:1c:04:a0:a1:df", "S6DISKA01")
    B = ("10.0.0.6", "00:e0:6f:2c:73:2b", "S6DISKB02")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        nas_dir = Path(self.tmp.name) / "nas"
        img = nas_dir / "images/Master"
        img.mkdir(parents=True)
        nas.set_master(img, True)
        self.store = devices.DeviceStore(Path(self.tmp.name) / "geraete")
        self.engine = automation.Engine(self.store, jobs.JobManager(), b"k" * 32, lambda: str(nas_dir),
                                        lambda: config.Config(automation_max=1))
        self.counted = []

        def countdown(ip, key, seconds, title, cancel, tick, port):
            self.counted.append((ip, title))
            return "tool"                                       # nie löschen – nur, ob gestartet wurde

        self.patch = mock.patch.object(agentclient, "countdown", countdown)
        self.patch.start()
        self.a, _ = self.store.register(self.U, self.A[0], self.A[1], self.inv(self.A), "Gerät A")
        self.a.name = "Gerät A"
        self.a.automation = automation.Settings(enabled=True, image="images/Master", disk_key="S6DISKA01").to_dict()
        self.store.save(self.a)

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def inv(self, hw):
        return {"dmi": {"product_uuid": self.U},
                "network": [{"name": "enp1s0", "mac": hw[1]}], "disks": [{"name": "sda", "serial": hw[2]}]}

    def connect(self, hw, beacon_mac=None):
        agent = SimpleNamespace(ip=hw[0], control_port=47812, mac=hw[1] if beacon_mac is None else beacon_mac)
        pre = self.store.match(agent_id=self.U, online={})        # Beacon: Agent mit Steuerdienst, ohne MAC
        if pre is not None:
            self.engine.consider(pre, agent)
        dev, _ = self.store.register(self.U, hw[0], agent.mac, self.inv(hw), online={})
        if pre is not None and pre is not dev:                     # wie fetch_inventory in ui.py
            self.engine.cancel(pre.id)
            self.engine.offline(pre.id)
        if dev is not pre:
            self.engine.consider(dev, agent)
        return dev

    def disconnect(self, dev):
        run = self.engine.run(dev.id)
        self.assertTrue(wait_for(lambda: run is None or not run.active))
        self.engine.offline(dev.id)

    def test_b_a_b(self):
        b = self.connect(self.B)                                   # 1. B: A ist nicht verbunden
        self.assertNotEqual(b.id, self.a.id)
        self.assertEqual(self.counted, [])                          # mac_mismatch bremst die vorläufige Zuordnung
        self.assertNotIn(self.B[1], self.a.macs)
        self.assertNotIn(self.a.id, self.engine.runs)               # Fehler-Lauf von A zurückgenommen
        self.disconnect(b)
        a = self.connect(self.A)                                    # 2. A
        self.assertEqual(a.id, self.a.id)
        self.assertTrue(wait_for(lambda: self.engine.run(a.id).phase == "cancelled"))
        self.assertEqual(self.counted, [(self.A[0], "Automatisierung für Gerät A")])
        self.disconnect(a)
        again = self.connect(self.B)                                # 3. B wieder
        self.assertEqual(again.id, b.id)
        self.assertEqual(self.counted, [(self.A[0], "Automatisierung für Gerät A")])
        self.assertNotIn(self.B[1], self.a.macs)
        self.assertNotEqual(automation.mac_mismatch(self.a, SimpleNamespace(mac=self.B[1])), "")   # 2. Sicherung
        self.assertEqual(len(self.store.devices), 2)

    def b_without_real_beacon_mac(self, before_cancel=None, after_cancel=None) -> list:
        """Beacon ohne prüfbare MAC: vorläufig A, nach dem Inventar zurückgenommen. Ob der Lauf von A dann noch das
        NAS prüft (Phase „checking“) oder schon im Countdown ist, hängt vom Zeitablauf ab – geprüft wird darum das
        Sicherheitsziel, nicht die Reihenfolge. Gibt die angelaufenen Countdowns zurück."""
        cancelled = []
        self.countdown_started = threading.Event()
        self.patch.stop()

        def countdown(ip, key, seconds, title, cancel, tick, port):
            self.counted.append((ip, title))
            self.countdown_started.set()
            cancelled.append(cancel.wait(5))                        # wartet wie der echte Countdown
            return "tool"

        self.patch = mock.patch.object(agentclient, "countdown", countdown)
        self.patch.start()
        cancel = self.engine.cancel

        def hooked_cancel(dev_id):
            if before_cancel is not None:
                before_cancel()
            cancel(dev_id)
            if after_cancel is not None:
                after_cancel()

        self.engine.cancel = hooked_cancel
        b = self.connect(self.B, beacon_mac="")
        self.assertNotEqual(b.id, self.a.id)                          # B: eigener Eintrag
        # Abbruch steht erst im Verlauf, wenn der Lauf von A beendet ist
        self.assertTrue(wait_for(lambda: "Automatisierung im Tool abgebrochen"
                                 in [h["text"] for h in self.a.history if h["kind"] == "automatisierung"]))
        run = self.engine.run(self.a.id)
        self.assertTrue(run is None or run.phase == "cancelled", run)
        self.assertLessEqual(len(self.counted), 1)
        self.assertEqual(cancelled, [True] * len(self.counted))      # Countdown – falls angelaufen – abgebrochen
        self.assertEqual(self.engine.jobs.for_device(self.a.id), [])  # nie über den Countdown hinaus
        self.disconnect(b)
        counted = list(self.counted)
        again = self.connect(self.B, beacon_mac="")                  # jetzt mehrdeutig: keine vorläufige Zuordnung
        self.assertEqual(again.id, b.id)
        self.assertEqual(self.counted, counted)
        return counted

    def test_b_without_real_beacon_mac(self):
        self.b_without_real_beacon_mac()

    def test_b_without_real_beacon_mac_while_checking(self):
        """Zurückgenommen, solange der Lauf von A noch das NAS prüft: kein Countdown."""
        fake = FakeNas()
        with mock.patch.object(automation, "nas_problems", fake):
            counted = self.b_without_real_beacon_mac(after_cancel=fake.release.set)
        self.assertEqual(counted, [])

    def test_b_without_real_beacon_mac_during_countdown(self):
        """Zurückgenommen, während der Countdown von A (auf Gerät B) läuft: Countdown abgebrochen."""
        counted = self.b_without_real_beacon_mac(before_cancel=lambda: self.countdown_started.wait(5))
        self.assertEqual(counted, [(self.B[0], "Automatisierung für Gerät A")])


class UiSameFactoryIdTest(unittest.TestCase):
    """Quelltext-Prüfung ui.py: gleiche Werks-UUID, vorläufige Zuordnung."""

    def test_no_cached_device_for_ambiguous_agent_before_inventory(self):
        body = ui_function("_device_for_agent")
        self.assertIn("self.store.agent_ambiguous(info.agent_id)", body)
        self.assertIn("not in self.inv_seen", body)

    def test_wrong_preliminary_device_loses_automation(self):
        body = ui_function("fetch_inventory")
        branch = body[body.index("vorläufige Zuordnung war falsch"):body.index("self.device_of_agent[aid] = dev.id")]
        self.assertIn("self.automation.cancel(dev_id)", branch)
        self.assertIn("self.automation.offline(dev_id)", branch)


class AmbiguousDiskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nas = Path(self.tmp.name)
        (self.nas / "images/Master").mkdir(parents=True)
        self.restored = []
        self.disks = []
        self.patches = [
            mock.patch.object(agentclient, "get_info", lambda ip, key, port: {"disks": self.disks}),
            mock.patch.object(agentclient, "image_source", lambda image, source=None: {"source": {}}),
            mock.patch.object(agentclient, "restore_image",
                              lambda *a, **k: self.restored.append(a[3]) or (_ for _ in ()).throw(
                                  RuntimeError("Attrappe: hier wäre gelöscht worden")))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_work(self, key):
        s = automation.Settings(enabled=True, image="images/Master", disk_key=key, finish="none")
        dev = SimpleNamespace(id="d1", name="PC", windows_key=("", ""))
        error = {}
        jm = jobs.JobManager()
        job = jm.start("d1", "auto", "automatisierung", "Automatisierung",
                       automation.automation_work("10.0.0.1", b"k" * 32, 1, dev, s, str(self.nas), error))
        self.assertTrue(wait_for(lambda: not job.running))
        return error

    def test_two_identical_disks_without_serial(self):
        disk = {"serial": "", "model": "SSD", "size": 256e9, "partitions": []}
        self.disks = [{**disk, "path": "/dev/sda"}, {**disk, "path": "/dev/sdb"}]
        key = automation.disk_key(self.disks[0])
        self.assertEqual(len(automation.matching_disks(self.disks, key)), 2)
        error = self.run_work(key)
        self.assertEqual(self.restored, [])                     # nichts gelöscht
        self.assertIn("nicht eindeutig – 2 gleiche Disks ohne Seriennummer", error["message"])

    def test_unique_disk_used(self):
        self.disks = [{"serial": "S1", "model": "SSD", "size": 256e9, "partitions": [], "path": "/dev/sda"},
                      {"serial": "S2", "model": "SSD", "size": 256e9, "partitions": [], "path": "/dev/sdb"}]
        self.run_work("S2")
        self.assertEqual(self.restored, ["/dev/sdb"])


if __name__ == "__main__":
    unittest.main()
