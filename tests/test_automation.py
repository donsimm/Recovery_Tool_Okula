"""Automatisierung: Einstellungen, Vorlagen, 24 h, Warteschlange, Fehler – und ein ganzer Durchlauf auf Loop-Disks."""

import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from okula_recovery import (agent, agentclient, automation, backups, config, deploy, devices, distribute, filebackup,
                            inventory, jobs, nas, wire)
from tests.test_restore import can_run, loop_disks, sh


def wait_for(cond, timeout=20.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self.tmp.name})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_roundtrip_and_items(self):
        s = automation.Settings.from_dict({"enabled": True, "image_mode": "kaputt", "finish": "x",
                                           "projects": ["Projekt A", ""], "unbekannt": 1})
        self.assertEqual((s.image_mode, s.finish, s.projects), ("master", "reboot", ["Projekt A"]))
        s.software = True
        self.assertEqual(s.items, ["Software", "Content/Projekt A"])
        self.assertEqual(automation.Settings.from_dict(s.to_dict()), s)

    def test_templates(self):
        s = automation.Settings(enabled=True, backup=True, image="images/Master", disk_key="S1", software=True,
                                finish="poweroff")
        automation.save_template("Schulungs-PC", s)
        other = automation.Settings(disk_key="S2", enabled=False)
        merged = automation.apply_template(other, "Schulungs-PC")
        self.assertEqual((merged.backup, merged.image, merged.finish, merged.template), (True, "images/Master",
                                                                                          "poweroff", "Schulungs-PC"))
        self.assertEqual((merged.disk_key, merged.enabled), ("S2", False))   # gerätebezogen bleibt
        self.assertEqual(list(automation.load_templates()), ["Schulungs-PC"])
        automation.delete_template("Schulungs-PC")
        self.assertEqual(automation.load_templates(), {})
        with self.assertRaises(automation.AutomationError):
            automation.apply_template(other, "fehlt")

    def test_problems_and_rearm(self):
        with tempfile.TemporaryDirectory() as nasdir:
            img = Path(nasdir) / "images/Master"
            img.mkdir(parents=True)
            s = automation.Settings(image="images/Master", disk_key="S1")
            self.assertEqual(automation.problems(s, nasdir), ["Image ist nicht (mehr) als Master markiert: "
                                                              "images/Master"])
            nas.set_master(img, True)
            self.assertEqual(automation.problems(s, nasdir), [])
            self.assertEqual(automation.problems(automation.Settings(image="../x"), nasdir),
                             ["Ungültiger Image-Pfad: ../x", "Keine Zieldisk gewählt"])
            self.assertIn("NAS nicht verbunden", automation.problems(s, None))
        now = datetime(2026, 10, 30, 12, 0)
        s = automation.Settings(enabled=False, rearm=True, done_at="2026-10-30T07:00:00")
        self.assertEqual(automation.REARM_HOURS, 72)                                      # 3 Tage
        self.assertEqual(automation.rearm_text(s, now), "wieder aktiv in 2 Tagen 19 h")
        self.assertEqual(automation.rearm_text(s, now + timedelta(hours=48)), "wieder aktiv in 19 h")
        self.assertEqual(automation.rearm_text(s, now + timedelta(hours=43)), "wieder aktiv in 1 Tag")
        self.assertEqual(automation.rearm_text(s, now + timedelta(hours=66, minutes=30)), "wieder aktiv in 30 min")
        s.rearm = False
        self.assertEqual(automation.rearm_text(s, now), "")

    def test_disk_key(self):
        self.assertEqual(automation.disk_key({"serial": " S6ABC ", "model": "X", "size": 1}), "S6ABC")
        self.assertEqual(automation.disk_key({"serial": "", "model": "VBOX", "size": 5}), "VBOX|5")
        self.assertEqual(automation.disk_label({"model": "Samsung SSD", "size": 256e9, "serial": "S6"}),
                         "Samsung SSD 256 GB (S6)")


class ConfirmSummaryTest(unittest.TestCase):
    """Rückfrage beim Einschalten von Hand."""

    def dev(self, is_vm=False):
        return SimpleNamespace(name="HP-PC-07", is_vm=is_vm, inventory={"disks": [
            {"model": "Samsung SSD", "size": 256e9, "serial": "S6"}]})

    def settings(self, **kw):
        return automation.Settings(image="images/win11", disk_key="S6", **kw)

    def test_connected(self):
        title, text, ok = automation.confirm_summary(self.dev(), self.settings(rearm=False), True, "Win11 Büro")
        self.assertEqual(title, "Automatisierung für HP-PC-07 einschalten?")
        self.assertEqual(ok, "Löschen und neu aufsetzen")
        self.assertIn("Disk, die gelöscht wird: Samsung SSD 256 GB (S6)", text)   # aus dem Inventar
        self.assertIn("Image: Master-Image „Win11 Büro“", text)
        self.assertIn("Gerätename danach: „HP-PC-07“ (Windows: HP-PC-07)", text)
        self.assertIn("Backup vorher: nein", text)
        self.assertIn("Abschluss: Neustart", text)
        self.assertIn(automation.CONFIRM_ONLINE, text)
        self.assertNotIn(automation.CONFIRM_OFFLINE, text)
        self.assertNotIn("Snapshot", text)
        self.assertNotIn("wieder aktiv", text)

    def test_not_connected(self):
        s = self.settings(disk_label="Gespeichert 1 TB", image_mode="own", finish="poweroff")
        _title, text, ok = automation.confirm_summary(self.dev(), s, False)
        self.assertEqual(ok, "Einschalten")
        self.assertIn(automation.CONFIRM_OFFLINE, text)
        self.assertNotIn(automation.CONFIRM_ONLINE, text)
        self.assertIn("Disk, die gelöscht wird: Gespeichert 1 TB", text)
        self.assertIn("Image: Eigenes Image „images/win11“", text)
        self.assertIn("Abschluss: Herunterfahren", text)

    def test_backup_modes(self):
        for mode, expected in (("files", "Benutzerdaten (inkl. OneDrive (lokale Kopie))"),
                               ("image", "ganze Disk (Disk-Image)")):
            _t, text, _o = automation.confirm_summary(self.dev(), self.settings(backup=True, backup_mode=mode), True)
            self.assertIn(f"Backup vorher: {expected}", text)

    def test_vm_snapshot_and_rearm(self):
        _t, text, _o = automation.confirm_summary(self.dev(True), self.settings(), True)
        self.assertIn("Snapshot vorher: ja", text)
        self.assertIn("Nach dem Durchlauf in 3 Tagen wieder aktiv.", text)
        _t, text, _o = automation.confirm_summary(self.dev(True), self.settings(snapshot=False), True)
        self.assertIn("Snapshot vorher: nein", text)


class EngineTest(unittest.TestCase):
    """Ablauf mit Attrappen statt Agent: Countdown, Warteschlange (N), Erfolg, Fehler, 24 h."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nas = Path(self.tmp.name) / "nas"
        img = self.nas / "images/Master"
        img.mkdir(parents=True)
        nas.set_master(img, True)
        self.store = devices.DeviceStore(Path(self.tmp.name) / "geraete")
        self.jm = jobs.JobManager()
        self.cfg = config.Config(automation_max=1)
        self.changes = []
        self.engine = automation.Engine(self.store, self.jm, b"k" * 32, lambda: str(self.nas), lambda: self.cfg,
                                        self.changes.append)
        self.release = {}
        self.countdown_result = "start"
        self.banners = []

        def countdown(ip, key, seconds, title, cancel, tick, port):
            tick(seconds)
            return self.countdown_result

        def fake_work(ip, key, port, dev, s, nas_root, error):
            def work(job, jm):
                ev = self.release.setdefault(dev.id, threading.Event())
                ev.wait(10)
                if dev.name == "Kaputt":
                    error.update(step="Schritt 2/5 Image zurückspielen", message="Image beschädigt")
                    raise RuntimeError("Image beschädigt")
                if dev.name in ("Spät", "Abbruch"):          # Abbrechen gedrückt, bevor der Fehler ankommt
                    wait_for(lambda: self.engine.run(dev.id).job is not None)
                    self.engine.cancel(dev.id)
                    message = "Verbindung zum Agent verloren" if dev.name == "Spät" else "Abgebrochen – Zieldisk leer"
                    error.update(step="Schritt 2/5 Image zurückspielen", message=message)
                    raise agentclient.AgentError(message)
                return "ok"
            return work

        self.patches = [mock.patch.object(agentclient, "countdown", countdown),
                        mock.patch.object(agentclient, "banner",
                                          lambda ip, key, lines, error=False, port=0:
                                          self.banners.append((lines, error)) or True),
                        mock.patch.object(automation, "automation_work", fake_work)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for ev in self.release.values():
            ev.set()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def device(self, name, enabled=True):
        dev, _ = self.store.register(f"agent-{name}", "10.0.0.1", "", {"dmi": {"product_uuid": f"uuid-{name}"}},
                                     name)
        dev.name = name
        dev.automation = automation.Settings(enabled=enabled, image="images/Master", disk_key="S1").to_dict()
        self.store.save(dev)
        return dev

    def agent(self):
        return SimpleNamespace(ip="10.0.0.1", control_port=47812)

    def test_queue_success_and_rearm(self):
        a, b = self.device("A"), self.device("B")
        off = self.device("Aus", enabled=False)
        self.assertFalse(self.engine.consider(off, self.agent()))
        self.assertTrue(self.engine.consider(a, self.agent()))
        self.assertTrue(wait_for(lambda: self.engine.run(a.id).phase == "running"))
        self.assertTrue(self.engine.consider(b, self.agent()))
        self.assertTrue(wait_for(lambda: self.engine.run(b.id).phase == "waiting"))
        self.assertEqual(self.engine.text(b), "Automatisierung wartet (Platz 1 in der Warteschlange)")
        self.assertFalse(self.engine.consider(a, self.agent()))        # läuft schon
        self.release.setdefault(a.id, threading.Event()).set()
        self.assertTrue(wait_for(lambda: self.engine.run(a.id).phase == "done"))
        self.assertTrue(wait_for(lambda: self.engine.run(b.id).phase == "running"))   # rückt nach
        sa = automation.settings(a)
        self.assertFalse(sa.enabled)
        self.assertTrue(sa.done_at)
        self.assertEqual(self.engine.text(a), "Automatisierung fertig")
        self.assertIn("Automatisierung erfolgreich – wird in 3 Tagen wieder eingeschaltet",
                      [h["text"] for h in a.history])
        # erledigt bleibt erledigt, bis das Gerät getrennt war; dann 3-Tage-Anzeige
        self.assertFalse(self.engine.consider(a, self.agent()))
        self.engine.offline(a.id)
        self.assertEqual(self.engine.text(a), "wieder aktiv in 3 Tagen")
        self.assertEqual(self.engine.tick(datetime.now() + timedelta(hours=71)), [])
        self.assertEqual([d.id for d in self.engine.tick(datetime.now() + timedelta(hours=72, minutes=1))], [a.id])
        self.assertTrue(automation.settings(a).enabled)
        self.release.setdefault(b.id, threading.Event()).set()
        self.assertTrue(wait_for(lambda: self.engine.run(b.id).phase == "done"))

    def test_snapshot_before_vm_job(self):
        """VM mit „Vorher Snapshot“ – Snapshot direkt vor dem Auftrag, bei Fehler kein Auftrag."""
        taken = []

        def snapshot(dev):
            if dev.name == "VM-Voll":
                raise RuntimeError("Snapshot vorher fehlgeschlagen – Auftrag nicht gestartet: kein Platz")
            taken.append((dev.name, self.jm.summary(dev.id)))

        self.engine.snapshot = snapshot
        vm_ok, vm_full, real = self.device("VM-Ok"), self.device("VM-Voll"), self.device("Echt")
        for d in (vm_ok, vm_full):
            d.vm = {"name": d.name}
        off = self.device("VM-Ohne")
        off.vm = {"name": "VM-Ohne"}
        s = automation.settings(off)
        s.snapshot = False
        off.automation = s.to_dict()
        self.assertTrue(automation.Settings().snapshot)                 # Standard an
        self.cfg.automation_max = 4
        for d in (vm_ok, vm_full, real, off):
            self.release.setdefault(d.id, threading.Event()).set()
            self.engine.consider(d, self.agent())
        self.assertTrue(wait_for(lambda: self.engine.run(vm_ok.id).phase == "done"))
        self.assertTrue(wait_for(lambda: self.engine.run(vm_full.id).phase == "error"))
        self.assertTrue(wait_for(lambda: self.engine.run(real.id).phase == "done"))
        self.assertTrue(wait_for(lambda: self.engine.run(off.id).phase == "done"))
        self.assertEqual(taken, [("VM-Ok", "")])                         # vor dem Auftrag, nur VM mit Häkchen
        self.assertIsNone(self.engine.run(vm_full.id).job)               # Auftrag nicht gestartet
        self.assertTrue(automation.settings(vm_full).last_error.startswith("Vorher Snapshot: Snapshot vorher"))
        self.assertTrue(any(h["text"].startswith("Automatisierung fehlgeschlagen – Vorher Snapshot")
                            for h in vm_full.history))

    def test_error_cancel_paused(self):
        bad = self.device("Kaputt")
        self.release[bad.id] = threading.Event()
        self.release[bad.id].set()
        self.engine.consider(bad, self.agent())
        self.assertTrue(wait_for(lambda: self.engine.run(bad.id).phase == "error"))
        s = automation.settings(bad)
        self.assertTrue(s.enabled)                        # bleibt an: neuer Versuch nach neuem Anschliessen
        self.assertEqual(s.last_error, "Schritt 2/5 Image zurückspielen: Image beschädigt")
        self.assertEqual(self.engine.text(bad), "Automatisierung: Fehler – Gerät neu anschliessen")
        self.assertTrue(self.banners[-1][1])
        self.assertIn("Automatisierung fehlgeschlagen: Schritt 2/5", self.banners[-1][0][0])
        self.assertFalse(self.engine.consider(bad, self.agent()))   # nicht sofort wieder
        self.engine.offline(bad.id)
        # Esc am Gerät
        self.countdown_result = "esc"
        self.engine.consider(bad, self.agent())
        self.assertTrue(wait_for(lambda: self.engine.run(bad.id).phase == "cancelled"))
        self.assertEqual(self.engine.text(bad), "Automatisierung am Gerät mit Esc abgebrochen")
        self.engine.offline(bad.id)
        self.assertEqual(self.engine.text(bad), "Automatisierung ein – letzter Versuch fehlgeschlagen")
        # Hauptschalter
        self.cfg.automation_paused = True
        self.assertFalse(self.engine.consider(bad, self.agent()))
        self.assertEqual(self.engine.text(bad), "Automatisierung pausiert")
        self.cfg.automation_paused = False
        # unvollständig
        bad.automation = automation.Settings(enabled=True).to_dict()
        self.assertFalse(self.engine.consider(bad, self.agent()))
        self.assertEqual(self.engine.text(bad), "Automatisierung: Einstellungen unvollständig")


    def test_error_then_cancel_keeps_cause(self):
        """Fehler und danach Abbrechen → Ursache bleibt in Verlauf, Banner und Auftrag."""
        late, real = self.device("Spät"), self.device("Abbruch")
        for d in (late, real):
            self.release.setdefault(d.id, threading.Event()).set()
        self.cfg.automation_max = 2
        self.engine.consider(late, self.agent())
        self.engine.consider(real, self.agent())
        self.assertTrue(wait_for(lambda: self.engine.run(late.id).phase == "error"))
        self.assertTrue(wait_for(lambda: self.engine.run(real.id).phase == "error"))
        self.assertEqual(self.engine.run(late.id).job.state, jobs.FAILED)
        self.assertEqual(automation.settings(late).last_error,
                         "Schritt 2/5 Image zurückspielen: Verbindung zum Agent verloren")
        self.assertTrue(any("Verbindung zum Agent verloren" in lines[0] for lines, _e in self.banners))
        self.assertIn("Fehler: Verbindung zum Agent verloren", self.engine.run(late.id).job.log[-1])
        self.assertEqual(self.engine.run(real.id).job.state, jobs.CANCELLED)          # echter Abbruch
        self.assertEqual(automation.settings(real).last_error, "Schritt 2/5 Image zurückspielen: im Tool abgebrochen")

    def test_exception_in_execute_not_stuck(self):
        """Ausnahme ausserhalb des Auftrags → Fehler statt „läuft“, Platz wird frei."""
        broken, nxt = self.device("Defekt"), self.device("Danach")
        for d in (broken, nxt):
            self.release.setdefault(d.id, threading.Event()).set()
        real_start = self.jm.start

        def start(device_id, *a, **k):
            if device_id == broken.id:
                raise OSError("Kein Platz auf dem Gerät")
            return real_start(device_id, *a, **k)

        with mock.patch.object(self.jm, "start", start):
            self.engine.consider(broken, self.agent())
            self.assertTrue(wait_for(lambda: self.engine.run(broken.id).phase == "error"))
            run = self.engine.run(broken.id)
            self.assertIn("Kein Platz auf dem Gerät", run.text)
            self.assertTrue(any("Kein Platz auf dem Gerät" in h["text"] and h.get("ok") is False
                                for h in broken.history))
            self.assertTrue(automation.settings(broken).enabled)          # bleibt an
            self.engine.consider(nxt, self.agent())                        # Platz (automation_max=1) frei
            self.assertTrue(wait_for(lambda: self.engine.run(nxt.id).phase == "done"))


class BackupBlockerTest(unittest.TestCase):
    """Backup „Benutzerdaten“ und eine nicht lesbare Partition auf der Zieldisk → abbrechen, nichts löschen."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nas = Path(self.tmp.name)
        (self.nas / "images/Master").mkdir(parents=True)
        self.restored, self.backed_up = [], []
        self.profiles = []
        self.unlocked = None            # BitLocker: Profile, wenn der Schlüssel mitgeschickt wurde
        self.asked_keys, self.backup_keys = [], []
        self.stored_keys = {}
        disk = {"path": "/dev/nvme0n1", "serial": "S1", "model": "SSD", "size": 512e9, "partitions": []}

        def profiles(ip, key, port, bitlocker=None):
            self.asked_keys.append(bitlocker)
            return self.unlocked if bitlocker and self.unlocked is not None else self.profiles

        def run_backup(*a, **k):
            self.backed_up.append(a[4])
            self.backup_keys.append(k.get("bitlocker"))
            return "b"

        self.patches = [
            mock.patch.object(agentclient, "get_info", lambda ip, key, port: {"disks": [disk]}),
            mock.patch.object(agentclient, "image_source", lambda image, source=None: {"source": {}}),
            mock.patch.object(agentclient, "restore_image",
                              lambda *a, **k: self.restored.append(a[3]) or (_ for _ in ()).throw(
                                  RuntimeError("Attrappe: hier wäre gelöscht worden"))),
            mock.patch("okula_recovery.backups.get_profiles", profiles),
            mock.patch("okula_recovery.backups.run_backup", run_backup),
            mock.patch("okula_recovery.bitlocker_keys.stored", lambda dev_id: dict(self.stored_keys))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_work(self):
        s = automation.Settings(enabled=True, image="images/Master", disk_key="S1", backup=True,
                                backup_mode="files", finish="none")
        dev = SimpleNamespace(id="d1", name="HP-ZBook", windows_key=("", ""))
        error = {}
        jm = jobs.JobManager()
        job = jm.start("d1", "auto", "automatisierung", "Automatisierung",
                       automation.automation_work("10.0.0.1", b"k" * 32, 1, dev, s, str(self.nas), error))
        self.assertTrue(wait_for(lambda: not job.running))
        return error, "\n".join(job.log)

    def part(self, name, **kw):
        return {"part": f"/dev/{name}", "name": name, "disk": "/dev/nvme0n1", "fstype": "ntfs", "size": 1,
                "label": "", "os": "", "kind": "", "users": [], **kw}

    def test_bitlocker_aborts(self):
        self.profiles = [self.part("nvme0n1p1", fstype="vfat"),
                         self.part("nvme0n1p3", fstype="BitLocker", error="BitLocker – nicht lesbar")]
        error, _log = self.run_work()
        self.assertEqual(self.restored, [])                       # kein Löschauftrag an den Agent
        self.assertEqual(self.backed_up, [])
        self.assertEqual(error["step"], "Schritt 1/5 Backup")
        self.assertEqual(error["message"], "Backup nicht möglich: nvme0n1p3 ist mit BitLocker verschlüsselt – "
                                           "nichts gelöscht. BitLocker in Windows ausschalten, BitLocker-Schlüssel "
                                           "im Gerätefenster hinterlegen oder Backup „ganze Disk“ wählen.")

    # ---------- gespeicherter BitLocker-Schlüssel ----------

    KEY = "111111-222222-333333-444444-555555-666666-111111-222222"   # offensichtlicher Testwert

    def locked(self):
        return [self.part("nvme0n1p3", fstype="BitLocker", bitlocker=True, error="BitLocker – nicht lesbar")]

    def test_bitlocker_without_stored_key_aborts(self):
        self.profiles = self.locked()
        error, _log = self.run_work()
        self.assertEqual((self.restored, self.backed_up), ([], []))
        self.assertIn("BitLocker-Schlüssel im Gerätefenster hinterlegen", error["message"])
        self.assertEqual(self.asked_keys, [None])                 # ohne Schlüssel nicht nochmals gefragt

    def test_bitlocker_with_stored_key_backs_up(self):
        self.profiles = self.locked()
        self.stored_keys = {"/dev/nvme0n1p3": self.KEY}
        self.unlocked = [self.part("nvme0n1p3", fstype="BitLocker", bitlocker=True, unlocked=True, kind="windows",
                                   users=[{"name": "Test", "path": "Users/Test"}])]
        _error, log = self.run_work()
        self.assertEqual(self.asked_keys, [None, {"/dev/nvme0n1p3": self.KEY}])
        self.assertEqual(self.backup_keys, [{"/dev/nvme0n1p3": self.KEY}])
        self.assertTrue(self.backed_up and self.backed_up[0])
        self.assertEqual(self.restored, ["/dev/nvme0n1"])       # erst nach dem Backup zurückgespielt
        self.assertIn("nur lesend geöffnet: nvme0n1p3", log)
        self.assertNotIn(self.KEY, log)
        self.assertNotIn(self.KEY.replace("-", ""), log)

    def test_backup_includes_onedrive(self):
        self.profiles = [self.part("nvme0n1p3", kind="windows", users=[{"name": "Anna", "path": "Users/Anna"}])]
        with mock.patch("okula_recovery.backups.profile_sources", wraps=backups.profile_sources) as sources:
            self.run_work()
        categories = sources.call_args.args[3]
        self.assertIn("onedrive", categories)
        self.assertTrue(set(backups.DEFAULT_CATEGORIES) <= set(categories))
        self.assertTrue(any("OneDrive" in s["path"] for s in self.backed_up[0]))
        self.assertNotIn("onedrive", backups.DEFAULT_CATEGORIES)   # Datei-Backup-Dialog bleibt wie er ist

    def test_bitlocker_wrong_stored_key_aborts(self):
        self.profiles = self.locked()
        self.stored_keys = {"/dev/nvme0n1p3": self.KEY}
        self.unlocked = [self.part("nvme0n1p3", fstype="BitLocker", bitlocker=True,
                                   error="Wiederherstellungsschlüssel passt nicht zu nvme0n1p3")]
        error, log = self.run_work()
        self.assertEqual((self.restored, self.backed_up), ([], []))
        self.assertIn("hinterlegte Wiederherstellungsschlüssel passt nicht zu nvme0n1p3 – nichts gelöscht",
                      error["message"])
        self.assertNotIn(self.KEY, log + error["message"])

    def test_unreadable_aborts(self):
        self.profiles = [self.part("nvme0n1p3", error="Windows ist im Ruhezustand"),
                         self.part("nvme0n1p4", users=[{"name": "Anna", "path": "Users/Anna"}], kind="windows")]
        error, _log = self.run_work()
        self.assertEqual((self.restored, self.backed_up), ([], []))
        self.assertIn("nvme0n1p3 lässt sich nicht lesen (Windows ist im Ruhezustand) – nichts gelöscht",
                      error["message"])
        self.assertIn("Schnellstart", error["message"])

    def test_no_profiles_without_error_continues(self):
        other = dict(self.part("sda1", error="BitLocker – nicht lesbar", fstype="BitLocker"), disk="/dev/sda")
        self.profiles = [self.part("nvme0n1p1", fstype="ext4"), other]   # Fehler nur auf einer anderen Disk
        error, log = self.run_work()
        self.assertIn("Keine Benutzerprofile auf der Zieldisk – nichts zu sichern", log)
        self.assertEqual(self.restored, ["/dev/nvme0n1"])          # läuft weiter bis zum Zurückspielen
        self.assertEqual(error["step"], "Schritt 2/5 Image zurückspielen")


class CustomizeResultTest(unittest.TestCase):
    """Anpassen nicht gelungen (error, not_generalized, kein Windows im Windows-Master) → Fehler, kein Abschluss."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.nas = Path(self.tmp.name)
        (self.nas / "images/Master").mkdir(parents=True)
        self.results = []
        self.windows = True
        self.finished = []
        disk = {"path": "/dev/nvme0n1", "serial": "S1", "model": "SSD", "size": 512e9, "partitions": []}

        def image_source(image, source=None):
            fs = "ntfs" if self.windows else "ext4"
            return {"source": {"partitions": [{"name": "sda1", "fstype": "vfat"}, {"name": "sda2", "fstype": fs}]},
                    "steps": [{"kind": "pcl", "variant": fs, "part": "sda2"}]}

        self.patches = [
            mock.patch.object(agentclient, "get_info", lambda ip, key, port: {"disks": [disk]}),
            mock.patch.object(agentclient, "image_source", image_source),
            mock.patch.object(agentclient, "restore_image", lambda *a, **k: None),
            mock.patch.object(agentclient, "customize", lambda *a, **k: self.results),
            mock.patch.object(agentclient, "banner", lambda *a, **k: self.finished.append(a[2]) or True),
            mock.patch.object(agentclient, "power", lambda *a, **k: self.finished.append("power"))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_work(self):
        s = automation.Settings(enabled=True, image="images/Master", disk_key="S1", finish="reboot")
        dev = SimpleNamespace(id="d1", name="HP-ZBook", windows_key=("", ""))
        error = {}
        jm = jobs.JobManager()
        job = jm.start("d1", "auto", "automatisierung", "Automatisierung",
                       automation.automation_work("10.0.0.1", b"k" * 32, 1, dev, s, str(self.nas), error))
        self.assertTrue(wait_for(lambda: not job.running))
        return job, error, "\n".join(job.log)

    def assert_failed(self, expected):
        job, error, log = self.run_work()
        self.assertEqual(job.state, jobs.FAILED, log)
        self.assertEqual(error["step"], "Schritt 3/5 Anpassen")
        self.assertIn(expected, error["message"])
        self.assertEqual(self.finished, [])                # kein „fertig“-Banner, kein Neustart
        return log

    def test_error_without_part(self):
        self.results = [{"action": "error", "detail": "ntfs-3g: Fehler beim Einhängen"}]   # früher KeyError
        log = self.assert_failed("?: Anpassen fehlgeschlagen (ntfs-3g: Fehler beim Einhängen)")
        self.assertIn("  ?: ntfs-3g: Fehler beim Einhängen", log)

    def test_not_generalized(self):
        self.results = [{"part": "/dev/nvme0n1p3", "system": "windows", "action": "not_generalized"}]
        self.assert_failed("/dev/nvme0n1p3: Windows ist nicht mit Sysprep vorbereitet")

    def test_empty_with_windows(self):
        self.assert_failed("Kein Windows auf der Zieldisk gefunden")

    def test_empty_without_windows_ok(self):
        self.windows = False                               # z. B. Linux-Image ohne erkanntes System
        job, _error, log = self.run_work()
        self.assertEqual(job.state, jobs.DONE, log)
        self.assertIn("power", self.finished)

    def test_unattend_ok(self):
        self.results = [{"part": "/dev/nvme0n1p3", "system": "windows", "action": "unattend"}]
        job, _error, log = self.run_work()
        self.assertEqual(job.state, jobs.DONE, log)
        self.assertIn("power", self.finished)


class RestoreCustomizeWarningTest(unittest.TestCase):
    """Image zurückspielen mit Anpassen – nicht angepasst = Warnung im Ergebnis statt „und angepasst“."""

    def restore(self, results, windows=True):
        lines = []
        src = {"source": {"partitions": [{"name": "sda3", "fstype": "ntfs" if windows else "ext4"}]}}
        with mock.patch.object(agentclient, "restore_image", lambda *a, **k: None), \
                mock.patch.object(agentclient, "image_source", lambda image, disk=None: src), \
                mock.patch.object(agentclient, "customize", lambda *a, **k: results):
            work = jobs.restore_work("127.0.0.1", b"k", 1, "/nas/x", "/dev/sda", None, False, lambda j, p, e: None,
                                     {"unattend": "<xml/>", "hostname": "pc"})
            text = work(SimpleNamespace(cancel=threading.Event(), phase=""),
                        SimpleNamespace(log=lambda _j, line: lines.append(line), progress=lambda *a, **k: None))
        return text, "\n".join(lines)

    def test_warnings(self):
        text, log = self.restore([{"action": "error", "detail": "kaputt"}])          # ohne part: kein KeyError
        self.assertEqual(text, "/dev/sda zurückgespielt, Warnung beim Anpassen: ?: Anpassen fehlgeschlagen (kaputt)")
        self.assertIn("Warnung: ?: Anpassen fehlgeschlagen (kaputt)", log)
        text, _log = self.restore([{"part": "/dev/sda3", "system": "windows", "action": "not_generalized"}])
        self.assertIn("Warnung beim Anpassen: /dev/sda3: Windows ist nicht mit Sysprep vorbereitet", text)
        text, _log = self.restore([])
        self.assertIn("Kein Windows auf der Zieldisk gefunden", text)
        self.assertNotIn("angepasst", text)

    def test_ok(self):
        text, _log = self.restore([{"part": "/dev/sda3", "system": "windows", "action": "unattend"}])
        self.assertEqual(text, "/dev/sda zurückgespielt und angepasst")
        text, _log = self.restore([], windows=False)
        self.assertEqual(text, "/dev/sda zurückgespielt und angepasst")


class CustomizeProblemsTest(unittest.TestCase):
    def test_problems(self):
        self.assertEqual(jobs.customize_problems([{"part": "a", "system": "linux", "action": "hostname"}], False), [])
        self.assertEqual(jobs.customize_problems([], True),
                         ["Kein Windows auf der Zieldisk gefunden – Name und Key NICHT gesetzt"])
        self.assertEqual(jobs.customize_problems([{"part": "a", "system": "windows", "action": "unattend"}], True), [])
        self.assertTrue(jobs.image_has_windows({"source": {"partitions": [{"fstype": "ntfs"}]}}))
        self.assertTrue(jobs.image_has_windows({"steps": [{"variant": "ntfs"}]}))
        self.assertFalse(jobs.image_has_windows({"source": {}, "steps": [{"variant": "extfs"}]}))

    def test_is_cancel_error(self):
        self.assertTrue(jobs.is_cancel_error(agentclient.AgentError("Abgebrochen – die Zieldisk ist jetzt leer")))
        self.assertTrue(jobs.is_cancel_error(agentclient.AgentError("abgebrochen")))
        self.assertFalse(jobs.is_cancel_error(agentclient.AgentError("Verbindung zum Agent verloren")))
        self.assertFalse(jobs.is_cancel_error(OSError("Broken pipe")))


@unittest.skipUnless(can_run() and all(map(shutil.which, ("mkfs.ntfs", "ntfs-3g", "partclone.ntfs"))),
                     "braucht root, Loop-Devices, ntfs-3g und partclone")
class AutomationE2ETest(unittest.TestCase):
    """Master-Image (Windows nach Sysprep, NTFS) → Automatisierung auf einer zweiten Disk: Zurückspielen,
    Anpassen, Ordner senden – über den echten Agent (TLS)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.loops = []
        src = self.loop("src.img", 160)
        sh("sfdisk", "-q", src, input="label: gpt\nstart=2048, size=8M\nstart=, size=140M\n")
        sh("partx", "-u", src)
        agent.imaging._wait_for([f"{src}p1", f"{src}p2"])
        sh("mkfs.vfat", f"{src}p1")
        sh("mkfs.ntfs", "-Q", "-F", f"{src}p2")
        mnt = self.d / "m"
        mnt.mkdir()
        sh("ntfs-3g", f"{src}p2", str(mnt))
        try:
            for rel, data in {"Windows/System32/config/SYSTEM": b"regf",
                              "Windows/Setup/State/State.ini":
                                  b"[State]\r\nImageState=IMAGE_STATE_GENERALIZE_RESEAL_TO_OOBE\r\n",
                              "Users/Public/Desktop/desktop.ini": b"x",
                              "Users/Admin/Documents/a.txt": b"aus dem Master"}.items():
                (mnt / rel).parent.mkdir(parents=True, exist_ok=True)
                (mnt / rel).write_bytes(data)
        finally:
            sh("umount", str(mnt))
        self.src = src
        self.dst = self.loop("dst.img", 200)
        self.key = bytes(range(32))
        self.nas = self.d / "nas"
        base = distribute.ensure(self.nas)
        (base / "Software/setup.exe").write_bytes(b"MZ" * 1000)
        (base / "Content/Projekt A").mkdir()
        (base / "Content/Projekt A/info.txt").write_text("Projekt A")
        self.tty = self.d / "tty1"
        self.tty.touch()
        self.patches = [mock.patch.object(agent, "log", lambda *a, **k: None),
                        mock.patch.object(agent, "console", str(self.tty)),
                        mock.patch.object(agent, "power_action", lambda action: None),
                        mock.patch.object(filebackup, "WORK", self.d / "work"),
                        mock.patch.object(inventory, "MIN_OS_PARTITION", 50 * 1024 * 1024),
                        mock.patch.object(deploy, "open_keyboards", lambda: []),
                        mock.patch.object(agent.imaging, "list_disks", lambda: loop_disks(self.src, self.dst))]
        for p in self.patches:
            p.start()
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        ctx = wire.server_context(self.key)

        def serve():
            while True:
                try:
                    conn, addr = self.server.accept()
                except OSError:
                    return
                threading.Thread(target=agent.handle_connection, args=(ctx, conn, addr), daemon=True).start()

        threading.Thread(target=serve, daemon=True).start()

    def tearDown(self):
        self.server.close()
        for p in self.patches:
            p.stop()
        subprocess.run(["umount", str(self.d / "m")], capture_output=True)
        for dev in self.loops:
            subprocess.run(["losetup", "-d", dev], capture_output=True)
        self.tmp.cleanup()

    def loop(self, name, size_mb):
        path = self.d / name
        with open(path, "wb") as f:
            f.truncate(size_mb * 1024 * 1024)
        dev = sh("losetup", "-fP", "--show", str(path)).strip()
        self.loops.append(dev)
        return dev

    def test_full_run(self):
        image = agentclient.create_image("127.0.0.1", self.key, self.src, self.nas, "Master-Win11",
                                         lambda e: None, threading.Event(), port=self.port)
        nas.set_master(image, True)
        self.assertTrue(nas.image_at(image, self.nas).master)
        dst_disk = next(d for d in loop_disks(self.dst))
        store = devices.DeviceStore(self.d / "geraete")
        dev, _ = store.register("a1", "127.0.0.1", "", {"dmi": {"product_uuid": "u1"}}, "x")
        dev.name, dev.product_key = "DoNs_EliteBook_1", "AAAAA-BBBBB-CCCCC-DDDDD-EEEEE"
        dev.automation = automation.Settings(
            enabled=True, image=str(image.relative_to(self.nas)), disk_key=automation.disk_key(dst_disk),
            disk_label=automation.disk_label(dst_disk), account="Benutzer", software=True, backup=True,
            backup_mode="image",
            projects=["Projekt A"], finish="reboot").to_dict()
        store.save(dev)
        jm = jobs.JobManager()
        cfg = config.Config()
        engine = automation.Engine(store, jm, self.key, lambda: str(self.nas), lambda: cfg)
        engine.countdown_seconds = 1
        self.assertTrue(engine.consider(dev, SimpleNamespace(ip="127.0.0.1", control_port=self.port)))
        self.assertTrue(wait_for(lambda: engine.run(dev.id).phase in ("done", "error"), 120),
                        engine.run(dev.id))
        job = engine.run(dev.id).job
        self.assertEqual(engine.run(dev.id).phase, "done", "\n".join(job.log if job else []))
        log = "\n".join(job.log)
        self.assertIn("Schritt 2/5 – Image zurückspielen", log)
        self.assertIn("Schritt 1/5 – Backup: ganze Disk sichern", log)
        backup = Path(log.split("Disk-Image: ", 1)[1].splitlines()[0])
        self.assertTrue((backup / agentclient.IMAGE_META).is_file())   # Disk vor dem Zurückspielen gesichert
        self.assertEqual(backup.parent.name, "DoNs_EliteBook_1")
        self.assertIn("Windows (Master): Name DoNs-EliteBook, Key gesetzt", log)
        self.assertIn("Schritt 4/5 – Ordner senden: Software, Content: Projekt A", log)
        self.assertFalse(automation.settings(dev).enabled)

        mnt = self.d / "m"
        sh("ntfs-3g", f"{self.dst}p2", str(mnt))
        try:
            xml = (mnt / "Windows/Panther/unattend.xml").read_text()
            self.assertIn("<ComputerName>DoNs-EliteBook</ComputerName>", xml)
            self.assertIn("AAAAA-BBBBB-CCCCC-DDDDD-EEEEE", xml)
            self.assertEqual((mnt / "Users/Admin/Documents/a.txt").read_bytes(), b"aus dem Master")
            self.assertEqual((mnt / "Users/Public/Desktop/Software/setup.exe").read_bytes(), b"MZ" * 1000)
            self.assertEqual((mnt / "Users/Public/Desktop/Content/Projekt A/info.txt").read_text(), "Projekt A")
        finally:
            sh("umount", str(mnt))
        screen = self.tty.read_text()
        self.assertIn("Esc zum Abbrechen", screen)
        self.assertIn("Automatisierung fertig (DoNs_EliteBook_1)", screen)

    def test_wrong_disk_deletes_nothing(self):
        image = agentclient.create_image("127.0.0.1", self.key, self.src, self.nas, "Master",
                                         lambda e: None, threading.Event(), port=self.port)
        nas.set_master(image, True)
        store = devices.DeviceStore(self.d / "geraete")
        dev, _ = store.register("a1", "127.0.0.1", "", {"dmi": {"product_uuid": "u1"}}, "PC")
        dev.automation = automation.Settings(enabled=True, image=str(image.relative_to(self.nas)),
                                             disk_key="ANDERE-SERIENNUMMER", finish="none").to_dict()
        store.save(dev)
        before = subprocess.run(["sha256sum", self.dst], capture_output=True, text=True).stdout.split()[0]
        engine = automation.Engine(store, jobs.JobManager(), self.key, lambda: str(self.nas), config.Config)
        engine.countdown_seconds = 1
        engine.consider(dev, SimpleNamespace(ip="127.0.0.1", control_port=self.port))
        self.assertTrue(wait_for(lambda: engine.run(dev.id).phase == "error", 60))
        self.assertIn("Zieldisk ANDERE-SERIENNUMMER nicht im Gerät gefunden – nichts gelöscht",
                      automation.settings(dev).last_error)
        self.assertEqual(subprocess.run(["sha256sum", self.dst], capture_output=True, text=True).stdout.split()[0],
                         before)
        self.assertIn("Automatisierung fehlgeschlagen", self.tty.read_text())


if __name__ == "__main__":
    unittest.main()
