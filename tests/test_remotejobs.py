"""Test-Fernsteuerung: Aufträge starten (install, restore), Hilfs-Befehle, ctl --wait, Fehler ohne Dialog."""

import io
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import agentclient, archive, control, ctl, devices, jobs, remotejobs, winunattend
from tests.test_control import Dialogs, FakeWindow

GB = 1000**3
AGENT = SimpleNamespace(ip="10.0.0.9", control_port=8471)
DISK = {"name": "sda", "path": "/dev/sda", "size": 64 * GB, "partitions": [], "model": "QEMU"}


def win_iso(editions=({"index": 1, "name": "Windows 11 Home"}, {"index": 6, "name": "Windows 11 Pro"}),
            product="Windows 11"):
    return SimpleNamespace(path=Path("/nas/Betriebssysteme/Windows/Win11_24H2.iso"), family="windows",
                           title="Windows 11 24H2", size=6 * GB,
                           meta={"windows": {"product": product, "editions": list(editions), "arch": "amd64",
                                             "languages": ["de-DE"]}})


def ctx(dev=None, isos=(), root="/nas"):
    dev = dev or devices.Device(id="vm1", name="VM-Win11-clean", vm={"name": "okula-vm1"}, folder=devices.VM_FOLDER)
    return remotejobs.Context(dev, AGENT, b"k" * 32, root, list(isos), None)


def image(path="/nas/Archiv/Windows/clean-2026", master=False):
    return SimpleNamespace(path=Path(path), name=Path(path).name, kind="Disk-Image", size=20 * GB,
                           mtime=datetime(2026, 12, 9, 10, 0), master=master, check=None, demo=False)


class PlanTest(unittest.TestCase):
    def setUp(self):
        patches = [mock.patch.object(agentclient, "get_info", lambda *_a: {"disks": [dict(DISK)]}),
                   mock.patch("okula_recovery.oslib.installable", lambda meta: True),
                   mock.patch("okula_recovery.win11.check", lambda _inv: SimpleNamespace(status="ok", reasons=[]))]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def install(self, **params):
        return remotejobs.plan_install(ctx(isos=[win_iso()]), {"iso": "Windows/Win11_24H2.iso", "target": "sda",
                                                               **params})

    def test_missing_and_unknown_fields(self):
        for kind in ("install", "restore"):
            with self.assertRaises(remotejobs.ParamError) as e:
                remotejobs.check_fields(kind, {"farbe": "rot"})
            self.assertIn("Pflichtangaben fehlen", str(e.exception))
            self.assertIn("Unbekannte Felder: farbe", str(e.exception))
            self.assertIn("target (Pflicht)", str(e.exception))

    def test_install_windows(self):
        plan = self.install(edition="Windows 11 Pro", account="Kunde", password="geheim", tweak="Clean",
                            swiss="nein")
        self.assertEqual((plan["index"], plan["disk"]["path"], plan["snapshot"]), (6, "/dev/sda", True))
        opts = plan["opts"]
        self.assertIsInstance(opts, winunattend.WinOptions)
        self.assertEqual((opts.local_account, opts.password, opts.computer_name, opts.swiss_region),
                         ("Kunde", "geheim", "VM-Win11-clean", False))
        self.assertEqual(plan["tweak"]["template"], "Clean")

    def test_install_invalid(self):
        cases = [({}, "„edition“ fehlt – erlaubt: 1: Windows 11 Home, 6: Windows 11 Pro"),
                 ({"edition": "9"}, "nicht auf dem Medium"),
                 ({"edition": "6", "account": "Administrator"}, "Administrator"),
                 ({"edition": "6", "key": "ja"}, "Kein Windows-Schlüssel"),
                 ({"edition": "6", "audit": "ja", "tweak": "Clean"}, "Audit"),
                 ({"edition": "6", "tweak": "Bunt"}, "Vorlage „Bunt“ unbekannt"),
                 ({"edition": "6", "swiss": "vielleicht"}, "ja oder nein"),
                 ({"edition": "6", "target": "sdz"}, "vorhanden: sda (/dev/sda"),
                 ({"edition": "6", "iso": "gibtsnicht.iso"}, "ISO „gibtsnicht.iso“ nicht gefunden")]
        for params, text in cases:
            with self.subTest(params=params), self.assertRaises(remotejobs.ParamError) as e:
                self.install(**params)
            self.assertIn(text, str(e.exception))

    def test_install_win11_unsupported_and_small_disk(self):
        with mock.patch("okula_recovery.win11.check", lambda _inv: SimpleNamespace(status="no", reasons=["kein TPM"])):
            with self.assertRaises(remotejobs.ParamError) as e:
                self.install(edition="6")
            self.assertIn("kein TPM", str(e.exception))
            self.assertTrue(self.install(edition="6", unsupported="ja")["opts"].unsupported_hardware)
        with mock.patch.object(agentclient, "get_info", lambda *_a: {"disks": [{**DISK, "size": 30 * GB}]}):
            with self.assertRaises(remotejobs.ParamError) as e:
                self.install(edition="6")
            self.assertIn("Disk zu klein", str(e.exception))

    def test_install_linux_password(self):
        iso = SimpleNamespace(path=Path("/nas/Betriebssysteme/Linux/debian.iso"), family="linux", title="Debian",
                              size=1 * GB, meta={})
        with self.assertRaises(remotejobs.ParamError) as e:
            remotejobs.plan_install(ctx(isos=[iso]), {"iso": "debian.iso", "target": "sda", "password": "ab"})
        self.assertIn("mindestens 4 Zeichen", str(e.exception))
        plan = remotejobs.plan_install(ctx(isos=[iso]), {"iso": "debian.iso", "target": "sda", "password": "abcd",
                                                         "desktop_env": "xfce", "ssh": "ja"})
        self.assertEqual((plan["opts"].desktop_env, plan["opts"].ssh, plan["index"]), ("xfce", True, None))

    def restore(self, imgs, **params):
        tree = SimpleNamespace(all_images=lambda: imgs)
        with mock.patch.object(archive, "scan", lambda root: tree), \
                mock.patch.object(agentclient, "load_image",
                                  lambda p: {"machine": "PC-7", "disk": {"name": "nvme0n1", "size": 50 * GB}}):
            dev = devices.Device(id="r1", name="Laptop Kunde")
            return remotejobs.plan_restore(ctx(dev=dev), {"image": "Archiv/Windows/clean-2026", "target": "/dev/sda",
                                                          **params})

    def test_restore(self):
        plan = self.restore([image(master=True)], account="Okula", software="", verify="nein")
        self.assertEqual((plan["image"], plan["target"], plan["verify"], plan["snapshot"], plan["adapt"]),
                         ("/nas/Archiv/Windows/clean-2026", "/dev/sda", False, False, None))
        self.assertEqual(plan["label"], "PC-7 (nvme0n1)")
        self.assertEqual(plan["custom"]["account"], "Okula")           # Master-Image: Danach anpassen vorgewählt
        self.assertIsNone(self.restore([image()])["custom"])

    def test_restore_invalid(self):
        with self.assertRaises(remotejobs.ParamError) as e:
            self.restore([image("/nas/a/x"), image("/nas/b/x")], image="x")
        self.assertIn("mehrdeutig", str(e.exception))
        with self.assertRaises(remotejobs.ParamError) as e:
            self.restore([image()], account="Okula", customize="nein")
        self.assertIn("customize", str(e.exception))
        with mock.patch.object(agentclient, "get_info",
                               lambda *_a: {"disks": [{**DISK, "partitions": [{"name": "sda1", "mounted": True}]}]}):
            with self.assertRaises(remotejobs.ParamError) as e:
                self.restore([image()])
            self.assertIn("eingehängt", str(e.exception))

    def test_restore_smaller_disk_needs_adapt(self):
        small = {**DISK, "size": 40 * GB}
        with mock.patch.object(agentclient, "get_info", lambda *_a: {"disks": [small]}), \
                mock.patch.object(remotejobs, "_shrink_lines", lambda *_a: ["Partition 3 verkleinern"]):
            with self.assertRaises(remotejobs.ParamError) as e:
                self.restore([image()])
            self.assertIn("\"way\": \"adapt\"", str(e.exception))
            self.assertEqual(self.restore([image()], way="adapt")["adapt"], 40 * GB)

    def test_masked(self):
        self.assertEqual(remotejobs.masked({"password": "x", "account": "a", "root_password": ""}),
                         {"password": "***", "account": "a", "root_password": ""})


class StartWindow(FakeWindow):
    """Hauptfenster-Attrappe mit Agent und den Start-Funktionen der Dialoge."""

    def __init__(self):
        super().__init__()
        self.key = b"k" * 32
        self._isos = {}
        self.started = []

    def online_agent(self, dev):
        return AGENT

    def root_for(self, dev):
        return "/nas"

    def _parent_for(self, dev):
        return self

    def restore_starter(self, dev, agent, root, remote=False):
        def start(**plan):
            self.started.append(("restore", dev.id, remote, plan))
            return self.jobs.start(dev.id, "restore", plan["target"], "Zurückspielen", lambda _j, _m: "", remote=remote)
        return start

    def install_starter(self, dev, agent, _parent, root, remote=False):
        def start(**plan):
            if plan.get("snapshot"):
                raise RuntimeError("Snapshot vorher fehlgeschlagen")
            self.started.append(("install", dev.id, remote, plan))
            return self.jobs.start(dev.id, "install", "/dev/sda", "Windows-Installation", lambda _j, _m: "",
                                   remote=remote)
        return start


class ServerStartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.win = StartWindow()
        self.log = control.ToolLog(Path(self.tmp.name) / "protokoll.log")
        self.server = control.Server(self.win, path=Path(self.tmp.name) / "s.sock", log=self.log, dialogs=Dialogs,
                                     schedule=lambda fn: fn())

    def test_start_restore_uses_dialog_starter(self):
        plan = {"image": "/nas/x", "target": "/dev/sda", "label": "PC"}
        with mock.patch.dict(remotejobs.PLANS, {"restore": lambda _c, p: dict(plan)}):
            answer = self.server.dispatch({"cmd": "job", "action": "start", "kind": "restore", "device": "VM-Test",
                                           "params": {"image": "x", "target": "sda", "password": "geheim"}})
        self.assertTrue(answer["ok"], answer)
        self.assertEqual(self.win.started, [("restore", "vm1", True, plan)])
        job = self.win.jobs.jobs[0]
        self.assertTrue(job.remote)
        self.assertEqual(answer["data"]["id"], job.id)
        self.assertEqual(answer["data"]["params"]["password"], "***")
        self.assertIn(f"Auftrag {job.id} gestartet", self.win.vm.history[-1]["text"])
        self.assertNotIn("geheim", "\n".join(self.log.tail(10)))

    def test_real_device_locked(self):
        called = []
        with mock.patch.dict(remotejobs.PLANS, {"install": lambda _c, p: called.append(p) or {}}):
            answer = self.server.dispatch({"cmd": "job", "action": "start", "kind": "install",
                                           "device": "Laptop Kunde", "params": {}})
        self.assertFalse(answer["ok"])
        self.assertIn("echtes Gerät", answer["error"])
        self.assertEqual((called, self.win.started), ([], []))

    def test_param_and_start_errors_as_answer(self):
        answer = self.server.dispatch({"cmd": "job", "action": "start", "kind": "install", "device": "VM-Test",
                                       "params": {}})
        self.assertIn("Pflichtangaben fehlen: iso, target", answer["error"])
        with mock.patch.dict(remotejobs.PLANS, {"install": lambda _c, p: {"snapshot": True}}):
            answer = self.server.dispatch({"cmd": "job", "action": "start", "kind": "install", "device": "VM-Test",
                                           "params": {}})
        self.assertEqual(answer["error"], "Nicht gestartet: Snapshot vorher fehlgeschlagen")

    def test_lists(self):
        self.win._nas_root = lambda: "/nas"
        tree = SimpleNamespace(all_images=lambda: [image(), image("/nas/Linux/srv")])
        with mock.patch.object(archive, "scan", lambda root: tree):
            rows = self.server.dispatch({"cmd": "images", "folder": "Archiv"})["data"]
        self.assertEqual([r["path"] for r in rows], ["Archiv/Windows/clean-2026"])
        templates = self.server.dispatch({"cmd": "templates"})["data"]
        self.assertIn("Clean", templates["templates"])
        self.win._isos = {"a": win_iso()}
        isos = self.server.dispatch({"cmd": "isos"})["data"]
        self.assertEqual(isos[0]["editions"], ["1: Windows 11 Home", "6: Windows 11 Pro"])


class CtlStartTest(unittest.TestCase):
    def test_parse_fields_and_json(self):
        req = ctl.parse(["job", "start", "install", "VM-Win11-clean", "--iso", "Win11.iso", "--target", "sda",
                         "--json", '{"edition": "6"}', "--confirm"])
        self.assertEqual(req, {"cmd": "job", "action": "start", "kind": "install", "device": "VM-Win11-clean",
                               "confirm": True, "params": {"iso": "Win11.iso", "target": "sda", "edition": "6"}})
        self.assertEqual(ctl.parse(["job", "3", "--wait", "--timeout", "60"])["wait"], 60)
        for bad in (["status", "--iso", "x"], ["job", "start", "install"], ["job", "3", "--timeout", "5"],
                    ["job", "start", "install", "VM", "--iso"]):
            with self.subTest(bad=bad), self.assertRaises(ctl.UsageError):
                ctl.parse(bad)

    def run_wait(self, args, states, start=None):
        answers = ([start] if start else []) + [
            {"ok": True, "data": {"id": 5, "device": "VM", "device_id": "vm1", "label": "Zurückspielen",
                                  "progress": 50, "state": s, "result": "", "error": "Disk weg" if s == "fehlgeschlagen"
                                  else "", "phase": "", "detail": "", "log": ["Zeile 1", "Zeile 2"]}}
            for s in states]
        sent, out = [], io.StringIO()

        def send(req):
            sent.append(req)
            return answers[min(len(sent), len(answers)) - 1]
        code = ctl.main(args, send=send, out=out, sleep=lambda s: None)
        return code, out.getvalue(), sent

    def test_wait(self):
        code, text, sent = self.run_wait(["job", "5", "--wait"], ["läuft", "läuft", "fertig"])
        self.assertEqual((code, len(sent)), (0, 3))
        self.assertIn("Zeile 2", text)
        self.assertNotIn("wait", sent[0])
        code, text, _ = self.run_wait(["job", "5", "--wait"], ["fehlgeschlagen"])
        self.assertEqual(code, 1)
        self.assertIn("Fehler: Disk weg", text)
        code, text, _ = self.run_wait(["job", "5", "--wait", "--timeout", "0"], ["läuft"])
        self.assertEqual(code, 1)
        self.assertIn("Zeitüberschreitung", text)

    def test_start_and_wait(self):
        start = {"ok": True, "data": {"id": 5, "title": "Zurückspielen"}}
        code, text, sent = self.run_wait(["job", "start", "restore", "VM", "--image", "x", "--target", "sda",
                                          "--wait"], ["fertig"], start)
        self.assertEqual(code, 0)
        self.assertEqual([r.get("action") for r in sent], ["start", "show"])
        self.assertIn("Auftrag 5 gestartet", text)


def load_ui():
    try:
        from okula_recovery import ui
    except Exception:          # kein PyGObject/GTK installiert
        return None
    return ui


ui = load_ui()


@unittest.skipIf(ui is None, "GTK fehlt")
class UiStarterTest(unittest.TestCase):
    """Dieselbe Arbeitsfunktion wie der Dialog; Fehler ferngesteuerter Aufträge ohne Dialog."""

    def fake(self):
        fake = SimpleNamespace(key=b"k" * 32, jobs=jobs.JobManager(), device_windows={}, history=[], notes=[])
        fake.open_device = lambda dev: SimpleNamespace(show_jobs=lambda: None)
        fake.store = SimpleNamespace(add_history=lambda _dev, _kind, text, **_k: fake.history.append(text))
        fake.remote_note = lambda dev, text: fake.notes.append(text)
        fake.refresh_images = fake.refresh_nas_status = lambda: None
        fake.warn_guest_agent_master = lambda _parent, _dev: True
        return fake

    def test_restore_and_install_call_work_functions(self):
        fake = self.fake()
        dev = devices.Device(id="vm1", name="VM-Win11-clean", vm={"name": "x"}, folder=devices.VM_FOLDER)
        done = threading.Event()
        with mock.patch.object(jobs, "restore_work", return_value=lambda _j, _m: done.set()) as rw:
            job = ui.MainWindow.restore_starter(fake, dev, AGENT, "/nas", remote=True)(
                "/nas/x", None, "/dev/sda", True, False, "PC")
        self.assertTrue(done.wait(5))
        self.assertTrue(rw.called and job.remote)
        iso = win_iso()
        iso.path = Path("/nas/w.iso")
        with mock.patch.object(jobs, "install_work", return_value=lambda _j, _m: "") as iw:
            job = ui.MainWindow.install_starter(fake, dev, AGENT, None, "/nas", remote=False)(
                iso, DISK, 6, winunattend.WinOptions())
        self.assertTrue(iw.called)
        self.assertFalse(job.remote)

    def test_after_job_error_only_remote_in_log(self):
        fake = self.fake()
        dev = devices.Device(id="vm1", name="VM")
        fake.store.devices = {"vm1": dev}
        for remote in (False, True):
            job = jobs.Job(id=3, device_id="vm1", kind="restore", disk="/dev/sda", title="x", remote=remote)
            ui.MainWindow._after_job(fake, "vm1", job, "Zurückspielen", None, RuntimeError("Disk weg"), False)
        self.assertEqual(len(fake.history), 2)
        self.assertEqual(fake.notes, ["Auftrag 3: Zurückspielen fehlgeschlagen: Disk weg"])


if __name__ == "__main__":
    unittest.main()
