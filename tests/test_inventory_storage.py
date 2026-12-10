"""Speicher-Controller im Inventar (lspci bzw. /sys + pci.ids), Zuordnung Disk → Controller, Anzeige, Demo."""

import os
import tempfile
import unittest
from pathlib import Path

from okula_recovery import demo_agent, inventory
from tests.test_inventory_gpu import sys_tree

SERVER = """Slot:\t0000:00:02.0
Class:\tVGA compatible controller [0300]
Vendor:\tIntel Corporation [8086]
Device:\tHD Graphics P630 [591d]
Driver:\ti915

Slot:\t0000:00:17.0
Class:\tSATA controller [0106]
Vendor:\tIntel Corporation [8086]
Device:\t200 Series PCH SATA controller [AHCI mode] [a282]
SVendor:\tFujitsu Technology Solutions [1734]
SDevice:\tDevice [1234]
Driver:\tahci
Module:\tahci

Slot:\t0000:01:00.0
Class:\tRAID bus controller [0104]
Vendor:\tBroadcom / LSI [1000]
Device:\tMegaRAID SAS-3 3108 [Invader] [005d]
SVendor:\tFujitsu Technology Solutions [1734]
SDevice:\tDevice [1211]
Driver:\tmegaraid_sas
Module:\tmegaraid_sas

Slot:\t0000:02:00.0
Class:\tNon-Volatile memory controller [0108]
Vendor:\tSamsung Electronics Co Ltd [144d]
Device:\tNVMe SSD Controller PM9A1/PM9A3/980PRO [a80a]
Driver:\tnvme

Slot:\t0000:03:00.0
Class:\tSerial Attached SCSI controller [0107]
Vendor:\tBroadcom / LSI [1000]
Device:\tSAS3008 PCI-Express Fusion-MPT SAS-3 [0097]
Module:\tmpt3sas
"""

PCI_IDS = """1000  Broadcom / LSI
\t005d  MegaRAID SAS-3 3108 [Invader]
\t\t1734 1211  PRAID EP420i
8086  Intel Corporation
\ta282  200 Series PCH SATA controller [AHCI mode]
C 01  Mass storage controller
"""

RAID_SYS = {"0000:00:02.0": ("0x030000", "0x8086", "0x591d", "0x1734", "0x1234", "i915"),
            "0000:00:17.0": ("0x010601", "0x8086", "0xa282", "0x1734", "0x1234", "ahci"),
            "0000:01:00.0": ("0x010400", "0x1000", "0x005d", "0x1734", "0x1211", "megaraid_sas")}


def storage(text):
    with tempfile.TemporaryDirectory() as d:
        return inventory.storage(text, Path(d), ())


class LspciTest(unittest.TestCase):
    def test_storage_classes_only_sorted(self):
        found = storage(SERVER)
        self.assertEqual([c["slot"] for c in found], ["0000:00:17.0", "0000:01:00.0", "0000:02:00.0",
                                                      "0000:03:00.0"])
        self.assertEqual([c["class"] for c in found], ["0106", "0104", "0108", "0107"])

    def test_megaraid_fields(self):
        raid = storage(SERVER)[1]
        self.assertEqual((raid["vendor"], raid["device"], raid["driver"]), ("1000", "005d", "megaraid_sas"))
        self.assertEqual(raid["device_name"], "MegaRAID SAS-3 3108 [Invader]")
        self.assertEqual(raid["subsystem_vendor_name"], "Fujitsu Technology Solutions")
        self.assertEqual(inventory.storage_text(raid), "Broadcom / LSI MegaRAID SAS-3 3108 [Invader]")

    def test_without_driver_and_nvme(self):
        found = storage(SERVER)
        self.assertEqual(found[2]["driver"], "nvme")
        self.assertEqual(found[3]["driver"], "")

    def test_gpus_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual([g["slot"] for g in inventory.gpus(SERVER, Path(d), ())], ["0000:00:02.0"])


class SysfsTest(unittest.TestCase):
    def test_fallback_with_pci_ids(self):
        with tempfile.TemporaryDirectory() as d:
            base = sys_tree(Path(d), RAID_SYS)
            ids = Path(d, "pci.ids")
            ids.write_text(PCI_IDS)
            sata, raid = inventory.storage("", base, (ids,))
        self.assertEqual((sata["class"], sata["driver"]), ("0106", "ahci"))
        self.assertEqual((raid["class"], raid["driver"]), ("0104", "megaraid_sas"))
        self.assertEqual(raid["subsystem_name"], "PRAID EP420i")
        self.assertEqual(raid["vendor_name"], "Broadcom / LSI")

    def test_no_sys_no_error(self):
        self.assertEqual(inventory.storage("", Path("/gibt/es/nicht"), ()), [])


class DiskControllerTest(unittest.TestCase):
    def test_last_pci_address_of_resolved_path(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            devs = {"sda": "pci0000:00/0000:00:01.0/0000:01:00.0/host0/target0:2:0/0:2:0:0",
                    "nvme0n1": "pci0000:00/0000:00:1d.0/0000:02:00.0/nvme/nvme0",
                    "sdb": "pci0000:00/0000:00:14.0/usb2/2-1/2-1:1.0/host6/target6:0:0/6:0:0:0"}
            for name, rel in devs.items():
                (root / "devices" / rel).mkdir(parents=True)
                (root / "block" / name).mkdir(parents=True)
                os.symlink(root / "devices" / rel, root / "block" / name / "device")
            block = root / "block"
            self.assertEqual(inventory.disk_controller("sda", block), "0000:01:00.0")
            self.assertEqual(inventory.disk_controller("nvme0n1", block), "0000:02:00.0")
            self.assertEqual(inventory.disk_controller("sdb", block), "0000:00:14.0")
            self.assertEqual(inventory.disk_controller("fehlt", block), "")
            self.assertEqual(inventory.disk_controller("", block), "")


class OverviewTest(unittest.TestCase):
    def inv(self, disks):
        return {"storage": storage(SERVER), "disks": disks}

    def test_rows_driver_disks_and_hints(self):
        rows = inventory.storage_rows(self.inv([{"name": "sda", "controller": "0000:00:17.0"},
                                                {"name": "nvme0n1", "controller": "0000:02:00.0"}]))
        labels = [r[0] for r in rows]
        self.assertEqual(labels, [f"Speicher-Controller {i}" for i in range(1, 5)])
        sata, raid, nvme, sas = (r[1] for r in rows)
        self.assertIn("Treiber ahci", sata)
        self.assertIn("Laufwerke sda", sata)
        self.assertNotIn("⚠", sata)
        self.assertIn("Treiber megaraid_sas", raid)
        self.assertIn(inventory.STORAGE_NO_DISKS, raid)
        self.assertIn("Laufwerke nvme0n1", nvme)
        self.assertIn(inventory.STORAGE_NO_DRIVER, sas)
        self.assertIn("PCI-Adresse 0000:01:00.0", rows[1][2])
        self.assertIn("Karte von Fujitsu Technology Solutions", rows[1][2])

    def test_raid_with_disk_no_hint(self):
        raid = storage(SERVER)[1]
        self.assertEqual(inventory.storage_hint(raid, [{"name": "sda", "controller": "0000:01:00.0"}]), "")
        self.assertEqual(inventory.storage_hint(raid, []), inventory.STORAGE_NO_DISKS)

    def test_ahci_without_disks_no_hint(self):
        self.assertEqual(inventory.storage_hint(storage(SERVER)[0], []), "")

    def test_single_controller_and_old_inventory(self):
        rows = inventory.storage_rows({"storage": storage(SERVER)[:1], "disks": []})
        self.assertEqual(rows[0][0], "Speicher-Controller")
        self.assertEqual(inventory.storage_rows({"gpus": []}), [])
        self.assertEqual(inventory.storage_rows({}), [])
        self.assertEqual(inventory.storage_rows(None), [])
        self.assertEqual(inventory.storage_rows({"storage": []}), [("Speicher-Controller", "", "")])


class DemoTest(unittest.TestCase):
    def test_demo_inventory_has_controller_with_disk(self):
        (label, text, _tip), = inventory.storage_rows(demo_agent.INVENTORY)
        self.assertEqual(label, "Speicher-Controller")
        self.assertIn("Treiber nvme", text)
        self.assertIn("Laufwerke demo-nvme0n1", text)


if __name__ == "__main__":
    unittest.main()
