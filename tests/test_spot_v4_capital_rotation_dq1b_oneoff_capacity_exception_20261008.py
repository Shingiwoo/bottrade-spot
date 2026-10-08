from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import importlib.util
from pathlib import Path
from unittest import mock
import json
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py"
SPEC=importlib.util.spec_from_file_location("dq1b_temp_exception", SOURCE)
assert SPEC is not None and SPEC.loader is not None
M=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)
TODAY=datetime(2026,10,8,8,20,tzinfo=UTC)

def capacity(**kwargs):
    fields={
        "resource":{"passed":False,"reasons":["LOAD1_ABOVE_1_5"],
                    "load1":2.4, "available_memory_bytes":7*1024**3,
                    "data_free_bytes":200*1024**3},
        "now":TODAY,"symbols":["BTCUSDT"],"allowed_cpus":6,
        "cpu_busy_pct":35.0,"cpu_psi_avg60_pct":20.0,
        "io_psi_avg60_pct":0.4,"free_inodes":47000000,
        "filesystem_writable":True,"protected_timer_ok":True,
    }
    fields.update(kwargs)
    return M.assess_temporary_capacity(**fields)


class TemporaryCapacityExceptionTests(unittest.TestCase):
    def test_original_load_above_1_5_can_pass_only_as_temporary(self):
        value=capacity()
        self.assertTrue(value["passed"],value["reasons"])
        self.assertFalse(value["original_load_limit_changed"])
        self.assertFalse(value["auto_execute"])
        self.assertEqual(value["expiry_date_utc"],"2026-10-08")
        self.assertEqual(value["load_per_allowed_cpu"],0.4)
        self.assertEqual(M.MAX_LOAD1,1.5)

    def test_nonload_original_resource_errors_are_never_bypassed(self):
        for reason in ("MEM_AVAILABLE_BELOW_3_GIB","DISK_FREE_BELOW_120_GIB",
                       "MEM_AVAILABLE_UNKNOWN","DATA_ROOT_DISK_UNAVAILABLE",
                       "LOAD1_UNAVAILABLE"):
            obj=capacity(resource={"reasons":["LOAD1_ABOVE_1_5",reason],"load1":2.4})
            self.assertFalse(obj["passed"],reason)
            self.assertIn("ORIGINAL_NONLOAD_RESOURCE_BLOCKED",obj["reasons"])

    def test_temporary_scope_expires_and_requires_one_preapproved_symbol(self):
        for args in (
            {"now":datetime(2026,10,9,0,0,tzinfo=UTC)},
            {"symbols":["BTCUSDT","ETHUSDT"]},
            {"symbols":["FAKEUSDT"]},
            {"symbols":[]},
        ):
            with self.subTest(args=args):
                self.assertFalse(capacity(**args)["passed"])

    def test_pressure_busy_load_storage_and_timer_each_veto(self):
        for args in (
            {"resource":{"reasons":["LOAD1_ABOVE_1_5"],"load1":5.0}},
            {"cpu_busy_pct":65.1},{"cpu_psi_avg60_pct":25.1},
            {"io_psi_avg60_pct":5.1},{"free_inodes":0},
            {"filesystem_writable":False},{"protected_timer_ok":False},
        ):
            with self.subTest(args=args):
                self.assertFalse(capacity(**args)["passed"])

    def test_unknown_metrics_fail_closed(self):
        for key in ("allowed_cpus","cpu_busy_pct","cpu_psi_avg60_pct",
                    "io_psi_avg60_pct","free_inodes"):
            with self.subTest(key=key):
                self.assertFalse(capacity(**{key:None})["passed"])

    def test_psi_avg60_reads_realistic_linux_some_line(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"psi"
            p.write_text("some avg10=39.35 avg60=20.12 avg300=23.05 total=5000\n"
                         "full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n")
            self.assertEqual(M._temporary_psi_some_avg60(str(p)),20.12)
            p.write_text("some avg10=1.00 avg60=bad avg300=2.00 total=8\n")
            self.assertIsNone(M._temporary_psi_some_avg60(str(p)))

    def test_readonly_timer_requires_fixed_allowlist(self):
        service_ok="ActiveState=inactive\nResult=success\nExecMainStatus=0\n"
        def systemd(argv,**kw):
            if argv[1]=="cat":
                return subprocess.CompletedProcess(argv,0,
                    stdout="OnCalendar=*-*-* *:00/5:00\nRandomizedDelaySec=10\n")
            if argv[2].endswith(".timer"):
                return subprocess.CompletedProcess(argv,0,stdout="ActiveState=active\n")
            return subprocess.CompletedProcess(argv,0,stdout=service_ok)
        with mock.patch.object(M.subprocess,"run",side_effect=systemd):
            passed,why=M._protected_unified_bs_timer_ok(datetime(2026,10,8,8,22,tzinfo=UTC))
            self.assertTrue(passed,why)
            denied,_=M._protected_unified_bs_timer_ok(datetime(2026,10,8,8,20,tzinfo=UTC))
            self.assertFalse(denied)

    def test_explicit_execute_ack_required_not_just_flag(self):
        import csv,gzip
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            p=root/"market/binance/spot/capital_rotation_v1/normalized/1d/BTCUSDT/BTCUSDT-1d-2026-10.csv.gz"
            p.parent.mkdir(parents=True)
            with gzip.open(p,"wt",newline="") as file:
                writer=csv.writer(file)
                writer.writerow(("close_time_ms","close"))
                for i in range(1,6):
                    day=date(2026,10,i)
                    close=int(datetime(day.year,day.month,day.day,tzinfo=UTC).timestamp()*1000)+86400000-1
                    writer.writerow((close,1.2))
            q=[sys.executable,str(SOURCE),"--data-root",str(root),
               "--symbols","BTCUSDT","--expected-last-date","2026-10-05",
               "--execute","--temporary-load-exception"]
            result=subprocess.run(q,capture_output=True,text=True,timeout=5)
            self.assertNotEqual(result.returncode,0)
            self.assertIn("EXECUTION_REFUSED_TEMP_EXPLICIT_ROOT_ONE_DAY_SCOPE",result.stderr)
            self.assertEqual(list(root.rglob("universe.json")),[])


if __name__=="__main__":
    unittest.main()
