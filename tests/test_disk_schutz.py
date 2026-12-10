"""Geschützte Disks: nie als Ziel, harte Prüfung vor jedem schreibenden Auftrag, Quelle bleibt erlaubt."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import agentclient, automation, devices, discovery, jobs, remotejobs

RAID = {"name": "sdb", "path": "/dev/sdb", "model": "MR9361-8i", "serial": "RAID24", "size": 24e12, "partitions": []}
SYSTEM = {"name": "sda", "path": "/dev/sda", "model": "Micron 5300", "serial": "MIC480", "size": 480e9,
          "partitions": []}


def wait_for(cond, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return cond()


def protected_device():
    return devices.Device(id="d1", name="XI-M2", protected_disks=[{"key": "RAID24", "label": "RAID"}])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_and_load(self):
        store = devices.DeviceStore(self.base)
        dev = devices.Device(id="d1", name="Server")
        store.devices[dev.id] = dev
        store.set_protected(dev, RAID, True)
        store.set_protected(dev, RAID, True)                       # doppelt schützen: ein Eintrag
        data = json.loads((self.base / "d1.json").read_text())
        self.assertEqual(data["protected_disks"], [{"key": "RAID24", "label": "MR9361-8i 24000 GB (RAID24)"}])
        self.assertIn("geschützt (nie als Ziel)", dev.history[-1]["text"])
        loaded = devices.DeviceStore(self.base).devices["d1"]
        self.assertTrue(devices.is_protected(loaded, RAID))
        self.assertFalse(devices.is_protected(loaded, SYSTEM))
        store.set_protected(dev, RAID, False)
        self.assertFalse(devices.DeviceStore(self.base).devices["d1"].protected_disks)

    def test_old_device_without_field(self):
        (self.base / "alt.json").write_text(json.dumps({"id": "alt", "name": "Alt"}))
        dev = devices.DeviceStore(self.base).devices["alt"]
        self.assertEqual(dev.protected_disks, [])
        self.assertEqual(devices.target_disks(dev, [RAID, SYSTEM]), ([RAID, SYSTEM], []))
        self.assertEqual(devices.protected_check(dev, [], "/dev/sdx"), "")
        self.assertEqual(devices.protected_check(SimpleNamespace(), [RAID], "/dev/sdb"), "")

    def test_merge_keeps_protection(self):
        store = devices.DeviceStore(self.base)
        keep, other = devices.Device(id="a"), protected_device()
        store.devices.update({"a": keep, "d1": other})
        store.merge(keep, other)
        self.assertTrue(devices.is_protected(keep, RAID))


class KeyTest(unittest.TestCase):
    def test_key(self):
        self.assertEqual(devices.disk_key(RAID), "RAID24")
        self.assertEqual(devices.disk_key({"model": "SSD", "size": 256e9}), "SSD|256000000000")
        self.assertIs(automation.disk_key, devices.disk_key)

    def test_filter_and_check(self):
        dev = protected_device()
        self.assertEqual(devices.target_disks(dev, [SYSTEM, RAID]), ([SYSTEM], [RAID]))
        for ref in ("/dev/sdb", "sdb"):
            self.assertEqual(devices.protected_check(dev, [SYSTEM, RAID], ref), devices.PROTECTED_ERROR)
        self.assertEqual(devices.protected_check(dev, [SYSTEM, RAID], "/dev/sda"), "")
        self.assertIn("nicht erkannt", devices.protected_check(dev, [SYSTEM], "/dev/sdc"))


class JobGuardTest(unittest.TestCase):
    def test_write_kinds_refused_source_allowed(self):
        dev = protected_device()
        agent = SimpleNamespace(disks=[discovery.Disk("sda", int(480e9), "Micron 5300", "MIC480"),
                                       discovery.Disk("sdb", int(24e12), "MR9361-8i", "RAID24")])
        jm = jobs.JobManager()
        jm.guard = lambda _id, disk: jobs.protected_reason(dev, agent, disk)
        ran = []
        for kind in ("restore", "install", "linux"):
            with self.assertRaises(agentclient.AgentError) as e:
                jm.start("d1", kind, "/dev/sdb", "Ziel", lambda job, m: ran.append(1))
            self.assertIn("geschützt – nichts gelöscht", str(e.exception))
        job = jm.start("d1", "image", "/dev/sdb", "Disk-Image vom RAID", lambda job, m: ran.append(1) or "")
        self.assertTrue(wait_for(lambda: not job.running))
        job = jm.start("d1", "restore", "/dev/sda", "Zurückspielen", lambda job, m: ran.append(1) or "")
        self.assertTrue(wait_for(lambda: not job.running))
        self.assertEqual(ran, [1, 1])

    def test_inventory_when_agent_unknown(self):
        dev = protected_device()
        dev.inventory = {"disks": [SYSTEM, RAID]}
        self.assertEqual(jobs.protected_reason(dev, None, "/dev/sdb"), devices.PROTECTED_ERROR)
        self.assertEqual(jobs.protected_reason(dev, None, "/dev/sda"), "")


class FakeCombo:
    def __init__(self):
        self.items = []

    def append(self, key, _text):
        self.items.append(key)

    def set_active(self, _i):
        pass


class DialogTest(unittest.TestCase):
    """Zielauswahl der Dialoge ohne Fenster: nur die Füll-Methoden mit Attrappen."""

    def fake(self, dev):
        return SimpleNamespace(device=dev, disks={}, disk_combo=FakeCombo(),
                               append_log=lambda t: None, status=SimpleNamespace(set_text=lambda t: None))

    def test_restore_and_install_hide_protected(self):
        from okula_recovery import os_dialogs, restore_dialog
        for dev, expected in ((protected_device(), ["/dev/sda"]), (devices.Device(id="alt"), ["/dev/sda", "/dev/sdb"])):
            fake = self.fake(dev)
            restore_dialog.RestoreDialog._fill_targets(fake, [SYSTEM, RAID])
            self.assertEqual(fake.disk_combo.items, expected)
            fake = self.fake(dev)
            os_dialogs.InstallDialog._on_disks(fake, {"disks": [SYSTEM, RAID]})
            self.assertEqual(fake.disk_combo.items, expected)
            self.assertEqual(list(fake.disks), expected)


class RemoteTest(unittest.TestCase):
    def test_job_start_refused(self):
        dev = protected_device()
        with self.assertRaises(remotejobs.ParamError) as e:
            remotejobs.find_disk([SYSTEM, RAID], "sdb", dev)
        self.assertIn("geschützt", str(e.exception))
        self.assertEqual(remotejobs.find_disk([SYSTEM, RAID], "sda", dev), SYSTEM)
        self.assertEqual(remotejobs.find_disk([SYSTEM, RAID], "sdb"), RAID)    # ohne Gerät: wie bisher


class AutomationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nas = Path(self.tmp.name)
        (self.nas / "images/Master").mkdir(parents=True)
        self.restored = []
        self.patches = [
            mock.patch.object(agentclient, "get_info", lambda ip, key, port: {"disks": [SYSTEM, RAID]}),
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

    def test_problem_listed(self):
        s = automation.Settings(enabled=True, image="images/Master", disk_key="RAID24")
        self.assertIn("Zieldisk ist geschützt – andere Zieldisk wählen",
                      automation.problems(s, str(self.nas), [], protected_device()))
        self.assertEqual(automation.problems(s, str(self.nas), [], devices.Device(id="alt")), [])

    def test_saved_protected_target_refused(self):
        s = automation.Settings(enabled=True, image="images/Master", disk_key="RAID24", finish="none")
        dev = protected_device()
        error = {}
        jm = jobs.JobManager()
        job = jm.start("d1", "auto", "automatisierung", "Automatisierung",
                       automation.automation_work("10.0.0.1", b"k" * 32, 1, dev, s, str(self.nas), error))
        self.assertTrue(wait_for(lambda: not job.running))
        self.assertEqual(self.restored, [])                     # nichts gelöscht
        self.assertIn(devices.PROTECTED_ERROR, error["message"])


if __name__ == "__main__":
    unittest.main()
