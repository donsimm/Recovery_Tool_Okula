"""Schreibend einhängen (Datei-Backup zurückspielen): ntfs-3g weicht bei unsauberem Windows still auf nur lesend aus."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from okula_recovery import filebackup, imaging

FALLBACK = ("The disk contains an unclean file system (0, 0).\n"
            "Metadata kept in Windows cache, refused to mount.\n"
            "Falling back to read-only mount because the NTFS partition is in an\nunsafe state. "
            "Please resume and shutdown Windows fully (no hibernation\nor fast restarting.)\n")


class MountRwTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name) / "sda3-x"
        self.target.mkdir()
        self.proc = Path(self.tmp.name) / "mounts"
        self.proc.write_text("proc /proc proc rw,nosuid 0 0\n")
        self.calls: list[list[str]] = []
        self.ntfs_out = ""
        self.ntfs_rc = 0
        self.patches = [mock.patch.object(filebackup, "PROC_MOUNTS", self.proc),
                        mock.patch("subprocess.run", self.fake_run)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def fake_run(self, cmd, **_kw):
        cmd = [str(c) for c in cmd]
        self.calls.append(cmd)
        if cmd[0] == "ntfs-3g":
            return subprocess.CompletedProcess(cmd, self.ntfs_rc, "", self.ntfs_out)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def mount(self) -> bool:
        return filebackup._mount_rw("/dev/sda3", "ntfs", self.target)

    def test_fallback_text_exit_0_is_fast_startup_and_unmounted(self):
        self.ntfs_out = FALLBACK
        with self.assertRaises(imaging.ImagingError) as cm:
            self.mount()
        self.assertIn("Schnellstart", str(cm.exception))
        self.assertIn(["umount", str(self.target)], self.calls)

    def test_ro_in_proc_mounts_general_message(self):
        self.proc.write_text(f"/dev/sda3 {self.target} fuseblk ro,relatime,user_id=0 0 0\n")
        with self.assertRaises(imaging.ImagingError) as cm:
            self.mount()
        self.assertIn("nur lesend eingehängt", str(cm.exception))
        self.assertIn("shutdown /s /f /t 0", str(cm.exception))
        self.assertIn(["umount", str(self.target)], self.calls)

    def test_normal_success_unchanged(self):
        self.proc.write_text(f"/dev/sda3 {self.target} fuseblk rw,relatime,user_id=0 0 0\n")
        self.assertTrue(self.mount())
        self.assertEqual([c[0] for c in self.calls], ["ntfs-3g"])

    def test_exit_not_0_as_before(self):
        self.ntfs_rc = 14
        self.ntfs_out = "Windows is hibernated, refused to mount."
        with self.assertRaisesRegex(imaging.ImagingError, "Schnellstart"):
            self.mount()
        self.ntfs_out = "anderer Fehler"
        self.assertFalse(self.mount())
        self.assertNotIn("umount", [c[0] for c in self.calls])


if __name__ == "__main__":
    unittest.main()
