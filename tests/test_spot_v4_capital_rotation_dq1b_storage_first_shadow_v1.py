from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/spot_v4_capital_rotation_dq1b_storage_first_shadow_v1.py"
SPEC=importlib.util.spec_from_file_location("dq1b_storage_shadow",SCRIPT)
assert SPEC is not None and SPEC.loader is not None
M=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


def snapshot(*, load=3.45, psi_cpu=17.0, psi_io=0.6, busy=35.0,
             disk_free=200*1024**3, inodes=45000000, readonly=False):
    return {
        "load1":load, "allowed_cpus":6, "cpu_busy_pct":busy,
        "cpu_psi_avg60_pct":psi_cpu, "io_psi_avg60_pct":psi_io,
        "mem_available_bytes":7*1024**3,
        "storage":{
            "available":True, "free_bytes":disk_free,"total_bytes":400*1024**3,
            "free_inodes":inodes,"total_inodes":50000000,
            "readonly":readonly, "same_device_as_root":True,
            "existing_min_free_gib":120,
            "original_disk_floor_pass":disk_free>=120*1024**3,
            "filesystem_has_free_inodes":inodes>0,
        },
    }


class DQ1BStorageFirstTests(unittest.TestCase):
    def test_storage_healthy_does_not_override_original_load(self):
        result=M.compare(snapshot())
        self.assertTrue(result["storage_evidence_conditions"]["storage_free_and_writable"])
        self.assertFalse(result["original_load_gate_pass"])
        self.assertEqual(result["experimental_profile"],"RESEARCH_CANDIDATE_PASS")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["resource_policy_changed"])
        self.assertFalse(result["quiet_window_authorized"])

    def test_shadow_fails_closed_on_storage_pressure_missing_and_io(self):
        cases=[
            snapshot(disk_free=100*1024**3),
            snapshot(inodes=0),
            snapshot(readonly=True),
            snapshot(psi_io=7.0),
            snapshot(psi_cpu=29.0),
            snapshot(busy=70.0),
            snapshot(load=5.4),
        ]
        for data in cases:
            with self.subTest(data=data):
                outcome=M.compare(data)
                self.assertEqual(outcome["experimental_profile"], "RESEARCH_INCOMPLETE_OR_BLOCKED")
                self.assertFalse(outcome["execution_authorized"])

        data=snapshot()
        data["storage"]["available"]=False
        data["storage"]["free_bytes"]=None
        self.assertFalse(M.compare(data)["experimental_evidence_complete"])
        data=snapshot()
        data["cpu_psi_avg60_pct"]=None
        self.assertFalse(M.compare(data)["experimental_evidence_complete"])

    def test_statvfs_inode_and_disk_and_root_device(self):
        fs=SimpleNamespace(f_bavail=200*1024**3//4096, f_frsize=4096,
                           f_blocks=400*1024**3//4096,f_favail=47000000,
                           f_files=50000000,f_flag=0)
        with mock.patch.object(M.os,"statvfs",return_value=fs), (
            mock.patch.object(M.os,"stat",side_effect=[
                SimpleNamespace(st_dev=123),SimpleNamespace(st_dev=123)
            ])
        ):
            result=M.storage_snapshot(Path("/mnt/bottrade-data"))
        self.assertTrue(result["original_disk_floor_pass"])
        self.assertTrue(result["same_device_as_root"])
        self.assertEqual(result["free_inodes"],47000000)
        self.assertFalse(result["readonly"])

    def test_unavailable_filesystem_does_not_claim_safe(self):
        with mock.patch.object(M.os,"statvfs",side_effect=OSError("denied")):
            result=M.storage_snapshot(Path("/mnt/bottrade-data"))
        self.assertFalse(result["available"])
        self.assertFalse(result["original_disk_floor_pass"])
        self.assertIsNone(result["free_inodes"])

    def test_psi_and_busy_math(self):
        self.assertEqual(M.psi_avg60("some avg10=30.3 avg60=18.96 avg300=21.2 total=50"),
                         18.96)
        self.assertIsNone(M.psi_avg60("some avg10=30.3 avg60=nan"))
        self.assertIsNone(M.psi_avg60(None))
        self.assertEqual(M.interval_busy((1000,400,20),(1200,510,30)),40)
        self.assertIsNone(M.interval_busy((100,10,5),(100,10,5)))

    def test_replay_2026_oct_8_storage_safe_load_blocked(self):
        data=snapshot(load=3.4575,psi_cpu=18.96,psi_io=0.61,busy=36.86,
                      disk_free=200*1024**3,inodes=47334629)
        result=M.compare(data)
        self.assertFalse(result["original_load_gate_pass"])
        self.assertEqual(result["experimental_profile"],"RESEARCH_CANDIDATE_PASS")
        self.assertFalse(result["execution_authorized"])

    def test_duration_fail_closed(self):
        for invalid in (-1,4):
            with self.assertRaises(ValueError):
                M.sample(duration=invalid)


if __name__=="__main__":
    unittest.main()
