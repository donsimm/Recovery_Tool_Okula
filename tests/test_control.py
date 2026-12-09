"""Test-Fernsteuerung: Socket-Server mit gefälschtem Hauptfenster (ohne GTK) und Befehlszeile."""

import io
import os
import socket
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import automation, control, ctl, demo_agent, devices, jobs


class Dialogs:
    """Steht für ui.py: die Fernsteuerung ersetzt diese Funktionen während eines Befehls."""
    BLANK_ANYWAY = "anyway"

    @staticmethod
    def confirm(*_a, **_k):
        raise AssertionError("Dialog in der Oberfläche gezeigt")

    @staticmethod
    def confirm_error(*_a, **_k):
        raise AssertionError("Fehlerdialog in der Oberfläche gezeigt")

    @staticmethod
    def ask_text(*_a, **_k):
        raise AssertionError("Eingabedialog in der Oberfläche gezeigt")


class FakeStore:
    def __init__(self, devs):
        self.devices = {d.id: d for d in devs}

    def add_history(self, dev, kind, text, ok=None, **_extra):
        dev.history.append({"time": "2026-12-09T20:00:00", "kind": kind, "text": text, "ok": ok})


class FakeAutomation:
    def __init__(self):
        self.runs, self.cancelled, self.missing = {}, [], []

    def run(self, dev_id):
        return self.runs.get(dev_id)

    def text(self, dev):
        return "Automatisierung ein" if automation.settings(dev).enabled else ""

    def problems(self, dev, s=None):
        return list(self.missing)

    def cancel(self, dev_id):
        self.cancelled.append(dev_id)


class FakeWindow:
    def __init__(self):
        self.vm = devices.Device(id="vm1", name="VM-Test", vm={"name": "okula-vm1"}, folder=devices.VM_FOLDER)
        self.real = devices.Device(id="r1", name="Laptop Kunde", folder="Kunden")
        self.demo = devices.Device(id="d1", name="DEMO-PC", key="uuid:" + demo_agent.DEMO_ID.lower())
        self.store = FakeStore([self.vm, self.real, self.demo])
        self.jobs = jobs.JobManager()
        self.automation = FakeAutomation()
        self.cfg = SimpleNamespace(automation_paused=False, remote_real_devices=False)
        self.calls = []
        self.virsh = SimpleNamespace(snapshots=lambda name: [SimpleNamespace(
            id=1, title="frisch", created="2026-12-09T10:00:00", auto=False, current=True)])

    def _nas_root(self):
        return None

    def online_agent(self, dev):
        return None

    def vm_state_text(self, dev):
        return "aus"

    def confirm_automation(self, dev, s, parent):
        return Dialogs.confirm(parent, "Automatisierung einschalten?", "Disk wird gelöscht")

    def save_automation(self, dev, s):
        dev.automation = s.to_dict()
        self.store.add_history(dev, "automatisierung", "Automatisierung " + ("eingeschaltet" if s.enabled
                                                                             else "ausgeschaltet"))

    def vm_start(self, dev, mode):
        self.calls.append(("start", dev.id, mode))

    def vm_poweroff(self, dev):
        if Dialogs.confirm(self, "hart ausschalten?", "Wie Stecker ziehen"):
            self.calls.append(("poweroff", dev.id))

    def power(self, dev, action):
        self.calls.append(("power", dev.id, action))

    def vm_snapshot_create(self, dev):
        self.calls.append(("snapshot", dev.id, Dialogs.ask_text(self, "Snapshot", "Titel", "Vorgabe")))

    def vm_snapshot_revert(self, dev, snap):
        Dialogs.confirm_error(self, "Ein Snapshot-Vorgang läuft – bitte warten")


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "state"
        self.win = FakeWindow()
        self.log = control.ToolLog(self.dir / "protokoll.log")
        self.server = control.Server(self.win, path=self.dir / "steuerung.sock", log=self.log, dialogs=Dialogs,
                                     schedule=lambda fn: fn())

    def tearDown(self):
        self.server.stop()
        self.tmp.cleanup()

    def ask(self, **req):
        return self.server.dispatch(req)

    def test_socket_rights_and_roundtrip(self):
        self.server.start()
        self.assertEqual(stat.S_IMODE(os.stat(self.dir).st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(os.stat(self.server.path).st_mode), 0o600)
        answer = control.request({"cmd": "status"}, path=self.server.path, timeout=5)
        self.assertTrue(answer["ok"])
        self.assertEqual({d["name"] for d in answer["data"]["devices"]}, {"VM-Test", "Laptop Kunde", "DEMO-PC"})
        self.server.stop()
        self.assertFalse(self.server.path.exists())

    def test_orphan_socket_replaced(self):
        self.dir.mkdir()
        old = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old.bind(str(self.server.path))
        old.close()                                  # Datei bleibt, niemand hört zu
        self.server.start()
        self.assertTrue(control.request({"cmd": "status"}, path=self.server.path, timeout=5)["ok"])

    def test_foreign_user_rejected(self):
        self.server.start()
        with mock.patch.object(control, "_peer_uid", return_value=os.getuid() + 1):
            answer = control.request({"cmd": "status"}, path=self.server.path, timeout=5)
        self.assertFalse(answer["ok"])
        self.assertIn("Benutzer", answer["error"])

    def test_unknown_command_and_bad_json(self):
        answer = self.ask(cmd="formatieren")
        self.assertFalse(answer["ok"])
        self.assertIn("status", answer["error"])
        self.server.start()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.connect(str(self.server.path))
            s.sendall(b"kein json\n")
            self.assertIn(b'"ok": false', s.recv(4096))

    def test_main_thread_timeout(self):
        server = control.Server(self.win, path=self.dir / "x.sock", log=self.log, dialogs=Dialogs,
                                schedule=lambda fn: None, timeout=0.05)
        answer = server.dispatch({"cmd": "status"})
        self.assertFalse(answer["ok"])
        self.assertIn("Zeitüberschreitung", answer["error"])

    def test_real_device_read_only(self):
        answer = self.ask(cmd="automation", device="Laptop Kunde", action="off")
        self.assertFalse(answer["ok"])
        self.assertIn("echtes Gerät", answer["error"])
        self.assertTrue(self.ask(cmd="device", device="r1")["ok"])          # lesen geht
        self.win.cfg.remote_real_devices = True
        self.assertTrue(self.ask(cmd="automation", device="Laptop Kunde", action="off")["ok"])

    def test_automation_on_needs_confirm(self):
        answer = self.ask(cmd="automation", device="DEMO-PC", action="on")
        self.assertFalse(answer["ok"])
        self.assertIn("confirm", answer["error"])
        self.assertFalse(automation.settings(self.win.demo).enabled)
        with self.assertRaises(AssertionError):                               # Dialoge wiederhergestellt
            Dialogs.confirm(None, "t", "x")
        answer = self.ask(cmd="automation", device="DEMO-PC", action="on", confirm=True)
        self.assertTrue(answer["ok"], answer)
        self.assertTrue(automation.settings(self.win.demo).enabled)
        self.assertEqual(self.win.demo.history[-1]["text"], "Automatisierung eingeschaltet (Fernsteuerung)")
        self.assertIn("Automatisierung eingeschaltet (Fernsteuerung)", self.log.tail(5)[-1])

    def test_automation_missing_settings(self):
        self.win.automation.missing = ["Zieldisk fehlt"]
        answer = self.ask(cmd="automation", device="vm1", action="on", confirm=True)
        self.assertFalse(answer["ok"])
        self.assertIn("Zieldisk fehlt", answer["error"])

    def test_automation_cancel(self):
        self.assertFalse(self.ask(cmd="automation", device="vm1", action="cancel")["ok"])   # läuft nichts
        self.win.automation.runs["vm1"] = automation.Run("countdown")
        self.assertTrue(self.ask(cmd="automation", device="vm1", action="cancel")["ok"])
        self.assertEqual(self.win.automation.cancelled, ["vm1"])

    def test_vm_commands(self):
        self.assertTrue(self.ask(cmd="vm", device="VM-Test", action="start-agent")["ok"])
        self.assertEqual(self.win.calls[-1], ("start", "vm1", "agent"))
        self.assertEqual(self.win.vm.history[-1]["text"], "VM: Einschalten und Agent starten (Fernsteuerung)")
        self.assertFalse(self.ask(cmd="vm", device="VM-Test", action="poweroff")["ok"])      # Rückfrage
        self.assertTrue(self.ask(cmd="vm", device="VM-Test", action="poweroff", confirm=True)["ok"])
        self.assertEqual(self.win.calls[-1], ("poweroff", "vm1"))
        self.assertFalse(self.ask(cmd="vm", device="DEMO-PC", action="start")["ok"])         # keine VM

    def test_vm_snapshots(self):
        listed = self.ask(cmd="vm", device="vm1", action="snapshot", sub="list")
        self.assertEqual(listed["data"][0]["title"], "frisch")
        self.assertTrue(self.ask(cmd="vm", device="vm1", action="snapshot", sub="create", name="vor Test")["ok"])
        self.assertEqual(self.win.calls[-1], ("snapshot", "vm1", "vor Test"))
        answer = self.ask(cmd="vm", device="vm1", action="snapshot", sub="revert", name="frisch")
        self.assertEqual(answer, {"ok": False, "error": "Ein Snapshot-Vorgang läuft – bitte warten"})
        self.assertIn("nicht gefunden", self.ask(cmd="vm", device="vm1", action="snapshot", sub="revert",
                                                 name="gibts nicht")["error"])

    def test_jobs_and_cancel(self):
        job = jobs.Job(id=7, device_id="vm1", kind="image", disk="sda", title="Disk-Image", log=["a", "b", "c"])
        self.win.jobs.jobs.append(job)
        self.assertEqual(self.ask(cmd="status")["data"]["jobs"][0]["id"], 7)
        shown = self.ask(cmd="job", id=7, n=2)["data"]
        self.assertEqual(shown["log"], ["b", "c"])
        self.assertTrue(self.ask(cmd="job", action="cancel", id=7)["ok"])
        self.assertTrue(job.cancel.is_set())
        self.assertIn("(Fernsteuerung)", self.win.vm.history[-1]["text"])
        self.assertFalse(self.ask(cmd="job", id=99)["ok"])
        self.assertIn("erwartet: restore, install", self.ask(cmd="job", action="start")["error"])
        self.assertIn("nicht umgesetzt", self.ask(cmd="job", action="start", kind="backup")["error"])

    def test_log_tail_and_no_secrets(self):
        self.win.real.product_key = "ABCDE-FGHIJ-KLMNO-PQRST-UVWXY"
        self.log.write("eins")
        self.log.write("zwei")
        self.assertEqual([line.split("  ", 1)[1] for line in self.ask(cmd="log", n=1)["data"]], ["zwei"])
        self.assertNotIn("ABCDE", str(self.ask(cmd="device", device="r1")))
        self.assertNotIn("ABCDE", str(self.ask(cmd="status")))

    def test_enabled(self):
        self.assertFalse(control.enabled(SimpleNamespace(remote_control=False), env={}))
        self.assertTrue(control.enabled(SimpleNamespace(remote_control=False), env={"OKULA_STEUERUNG": "1"}))
        self.assertTrue(control.enabled(SimpleNamespace(remote_control=True), env={}))


class CtlTest(unittest.TestCase):
    def run_ctl(self, args, answer=None, error=None):
        out = io.StringIO()
        sent = []

        def send(req):
            sent.append(req)
            if error:
                raise error
            return answer

        code = ctl.main(args, send=send, out=out)
        return code, out.getvalue(), sent

    def test_parse(self):
        self.assertEqual(ctl.parse(["vm", "VM-Test", "snapshot", "create", "vor Test", "--confirm"]),
                         {"cmd": "vm", "device": "VM-Test", "action": "snapshot", "sub": "create",
                          "name": "vor Test", "confirm": True})
        self.assertEqual(ctl.parse(["job", "cancel", "3"]), {"cmd": "job", "action": "cancel", "id": 3})
        self.assertEqual(ctl.parse(["log", "tail", "5"]), {"cmd": "log", "action": "tail", "n": 5})
        with self.assertRaises(ctl.UsageError):
            ctl.parse(["job", "x"])

    def test_not_running(self):
        code, text, _ = self.run_ctl(["status"], error=FileNotFoundError())
        self.assertEqual(code, 1)
        self.assertIn("OKULA_STEUERUNG=1", text)

    def test_error_and_json(self):
        code, text, _ = self.run_ctl(["automation", "x", "on"], {"ok": False, "error": "Rückfrage"})
        self.assertEqual((code, text.strip()), (1, "Fehler: Rückfrage"))
        code, text, _ = self.run_ctl(["log", "tail", "--json"], {"ok": True, "data": ["a"]})
        self.assertEqual(code, 0)
        self.assertIn('"ok": true', text)

    def test_status_text(self):
        server = control.Server(FakeWindow(), path=Path("/nicht/da"), log=control.ToolLog(Path("/nicht/da/l")),
                                dialogs=Dialogs, schedule=lambda fn: fn())
        code, text, _ = self.run_ctl(["status"], server.dispatch({"cmd": "status"}))
        self.assertEqual(code, 0)
        self.assertIn("NAS: nicht verbunden", text)
        self.assertIn("Virtuelle Maschinen/VM-Test  [vm1]  aus  · Auto aus", text)
        self.assertIn("Laptop Kunde", text)
        self.assertIn("nur lesen", text)

    def test_usage(self):
        code, text, sent = self.run_ctl(["gibtsnicht"])
        self.assertEqual((code, sent), (1, []))
        self.assertIn("Aufruf:", text)


if __name__ == "__main__":
    unittest.main()
