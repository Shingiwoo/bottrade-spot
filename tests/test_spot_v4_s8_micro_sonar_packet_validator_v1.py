"""Synthetic S8R-4O packet negative fixtures: no network, no live spool."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_micro_sonar_packet_validator_v1.py"
spec = importlib.util.spec_from_file_location("micro_sonar_packet_s8r4o", SRC)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)
NOW = datetime(2026, 10, 8, 10, 35, tzinfo=timezone.utc)


def fixture():
    row = {
        "symbol": "ONEUSDT", "micro_state": "MICRO_WATCH",
        "observed_at": NOW.isoformat(), "decision_authority": "NONE",
        "execution_effect": "NONE", "be_mutation": False,
        "changes_admission": False, "changes_score": False,
        "live_order_change": False, "paper_mutation": False,
        "ready_mutation": False, "telegram_mutation": False,
        "price": 0.00125, "volume_ratio_vs_prior_median": 1.2,
        "evidence_flags": [], "persistence_5m": {},
        "buy_sell_imbalance": None, "buy_sell_imbalance_status": "UNAVAILABLE",
        "change_1m_pct": 0.1, "history_sample_count": 10,
        "prior_rank_1m": 12, "quote_volume_1m": 1000.0,
        "rank_1m": 11, "rank_cutoff": 250, "rank_delta_1m": 1,
        "volume_median_prior_samples": 900.0,
    }
    return {
        "counts": {"normal": 0, "micro_watch": 1, "building": 0,
                   "early_armed": 0, "total": 1},
        "decision_authority": "NONE",
        "evaluated_at": NOW.isoformat(),
        "execution_effect": "NONE",
        "fetch_telemetry": {"decision_authority": "NONE",
                            "execution_effect": "NONE"},
        "model": audit.MODEL,
        "policy": {"automatic_promotion": False, "profile": "RESEARCH_V0"},
        "rows": [row], "schema_version": "1.0.0",
    }


def encode(obj):
    return json.dumps(obj, allow_nan=True).encode()


class SyntheticPacketTests(unittest.TestCase):
    def setUp(self):
        self.obj = fixture()
        self.tmp = tempfile.TemporaryDirectory(prefix="s8r4o_fixture_", dir="/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)

    def reject(self, code, obj=None, raw=None):
        with self.assertRaises(audit.RejectedPacket) as ctx:
            audit.validate_bytes(raw if raw is not None else encode(obj or self.obj), now=NOW)
        self.assertEqual(ctx.exception.code, code)

    def test_001_good_shape_only_never_authorizes(self):
        data = audit.validate_bytes(encode(self.obj), now=NOW)
        self.assertEqual(data["status"], "CANDIDATE_JSON_SHAPE_OK_UNTRUSTED")
        self.assertEqual(data["rows"], 1)
        for f in ("producer_identity_attested", "root_code_trust_attested",
                  "canonical_ready_authorized", "paper_mutation_authorized",
                  "exchange_order_authorized", "deployment_authorized"):
            self.assertFalse(data[f])

    def test_002_valid_fixture_dir_read(self):
        (self.path / "latest.json").write_bytes(encode(self.obj))
        d = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(d["status"], "CANDIDATE_JSON_SHAPE_OK_UNTRUSTED")
        self.assertFalse(d["deployment_authorized"])

    def test_003_freshness_stale(self):
        self.obj["evaluated_at"] = (NOW - timedelta(seconds=121)).isoformat()
        self.reject("PACKET_STALE")

    def test_004_future_clock(self):
        self.obj["evaluated_at"] = (NOW + timedelta(seconds=11)).isoformat()
        self.reject("PACKET_FUTURE_CLOCK")

    def test_005_naive_timestamp(self):
        self.obj["evaluated_at"] = NOW.replace(tzinfo=None).isoformat()
        self.reject("TIMESTAMP_NOT_UTC")

    def test_006_timezone_not_utc(self):
        self.obj["evaluated_at"] = "2026-10-08T17:35:00+07:00"
        self.reject("TIMESTAMP_NOT_UTC")

    def test_007_bad_json(self):
        self.reject("INVALID_JSON", raw=b'{"oops":')

    def test_008_duplicate_json_key(self):
        self.reject("DUPLICATE_JSON_KEY", raw=b'{"x":1,"x":2}')

    def test_009_nan_number(self):
        self.obj["rows"][0]["price"] = float("nan")
        self.reject("JSON_NONFINITE_NUMBER")

    def test_010_nested_infinity(self):
        self.obj["rows"][0]["persistence_5m"] = {"x": float("inf")}
        self.reject("JSON_NONFINITE_NUMBER")

    def test_011_oversize_buffer(self):
        self.reject("PACKET_OVERSIZE", raw=b" " * (audit.MAX_BYTES + 1))

    def test_012_wrong_model(self):
        self.obj["model"] = "UNKNOWN"
        self.reject("MODEL_OR_VERSION_MISMATCH")

    def test_013_wrong_version(self):
        self.obj["schema_version"] = "2.0.0"
        self.reject("MODEL_OR_VERSION_MISMATCH")

    def test_014_root_authority(self):
        self.obj["execution_effect"] = "TRADE"
        self.reject("ROOT_AUTHORITY_INVALID")

    def test_015_row_authority(self):
        self.obj["rows"][0]["decision_authority"] = "READY"
        self.reject("ROW_AUTHORITY_INVALID")

    def test_016_paper_mutation(self):
        self.obj["rows"][0]["paper_mutation"] = True
        self.reject("ROW_MUTATION_FORBIDDEN")

    def test_017_live_order_mutation(self):
        self.obj["rows"][0]["live_order_change"] = True
        self.reject("ROW_MUTATION_FORBIDDEN")

    def test_018_ready_mutation(self):
        self.obj["rows"][0]["ready_mutation"] = True
        self.reject("ROW_MUTATION_FORBIDDEN")

    def test_019_auto_promotion(self):
        self.obj["policy"]["automatic_promotion"] = True
        self.reject("AUTOMATIC_PROMOTION_FORBIDDEN")

    def test_020_fetch_authority(self):
        self.obj["fetch_telemetry"]["execution_effect"] = "ORDER"
        self.reject("FETCH_AUTHORITY_INVALID")

    def test_021_duplicate_symbol(self):
        self.obj["rows"].append(deepcopy(self.obj["rows"][0]))
        self.obj["counts"]["total"] = 2
        self.obj["counts"]["micro_watch"] = 2
        self.reject("DUPLICATE_SYMBOL")

    def test_022_bad_symbol(self):
        self.obj["rows"][0]["symbol"] = "../BTCUSDT"
        self.reject("INVALID_SYMBOL")

    def test_023_wrong_counts(self):
        self.obj["counts"]["total"] = 999
        self.reject("COUNTS_TOTAL_MISMATCH")

    def test_024_state_count_conflict(self):
        self.obj["counts"]["micro_watch"] = 0
        self.obj["counts"]["normal"] = 1
        self.reject("STATE_COUNT_MISMATCH")

    def test_025_row_timestamp_old(self):
        self.obj["rows"][0]["observed_at"] = (NOW - timedelta(seconds=121)).isoformat()
        self.reject("ROW_TIMESTAMP_INCONSISTENT")

    def test_026_root_schema_extra_field(self):
        self.obj["command"] = "execute"
        self.reject("ROOT_SCHEMA_MISMATCH")

    def test_027_not_list(self):
        self.obj["rows"] = {}
        self.reject("ROWS_NOT_LIST")

    def test_028_rows_limit(self):
        self.obj["rows"] = [self.obj["rows"][0]] * (audit.MAX_ROWS + 1)
        self.reject("ROW_LIMIT_EXCEEDED")

    def test_029_symlink_file_rejected(self):
        target = self.path / "target"
        target.write_bytes(encode(self.obj))
        (self.path / "latest.json").symlink_to(target)
        result = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(result["status"], "REJECTED_SYNTHETIC_PACKET")
        self.assertEqual(result["reason"], "PACKET_OPEN_UNSAFE")

    def test_030_symlink_ancestor_rejected(self):
        link = self.path.parent / (self.path.name + "_ln")
        link.symlink_to(self.path, target_is_directory=True)
        self.addCleanup(lambda: link.unlink(missing_ok=True))
        result = audit.inspect_fixture(link, now=NOW)
        self.assertEqual(result["status"], "REJECTED_SYNTHETIC_PACKET")
        self.assertEqual(result["reason"], "FIXTURE_PATH_UNSAFE")

    def test_031_production_path_refused(self):
        result = audit.inspect_fixture(
            Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1"),
            now=NOW)
        self.assertEqual(result["reason"], "FIXTURE_ROOT_ONLY")

    def test_032_fifo_not_opened_as_packet(self):
        os.mkfifo(self.path / "latest.json")
        result = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(result["reason"], "PACKET_NOT_EXCLUSIVE_REGULAR_FILE")

    def test_033_hardlink_rejected(self):
        other = self.path / "other.json"
        other.write_bytes(encode(self.obj))
        os.link(other, self.path / "latest.json")
        result = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(result["reason"], "PACKET_NOT_EXCLUSIVE_REGULAR_FILE")

    def test_034_replaced_entry_during_read_rejected(self):
        target = self.path / "latest.json"
        target.write_bytes(encode(self.obj))
        original_read = audit.os.read
        changed = [False]
        def replace_then_read(fd, n):
            if not changed[0]:
                changed[0] = True
                newer = self.path / "replacement.tmp"
                newer.write_bytes(encode(self.obj))
                os.replace(newer, target)
            return original_read(fd, n)
        with patch.object(audit.os, "read", side_effect=replace_then_read):
            result = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(result["reason"], "PACKET_CHANGED_DURING_READ")

    def test_035_truncated_in_place_read_rejected(self):
        target = self.path / "latest.json"
        target.write_bytes(encode(self.obj))
        original_read = audit.os.read
        called = [False]
        def truncate_then_read(fd, n):
            if not called[0]:
                called[0] = True
                target.write_bytes(b"")
            return original_read(fd, n)
        with patch.object(audit.os, "read", side_effect=truncate_then_read):
            result = audit.inspect_fixture(self.path, now=NOW)
        self.assertEqual(result["reason"], "PACKET_CHANGED_DURING_READ")

    def test_036_no_file(self):
        self.assertEqual(
            audit.inspect_fixture(self.path, now=NOW)["reason"], "PACKET_OPEN_UNSAFE")

    def test_037_type_bool_count_rejected(self):
        self.obj["counts"]["total"] = True
        self.reject("COUNTS_INVALID_TYPE")

    def test_038_missing_mutation_flag_rejected(self):
        del self.obj["rows"][0]["telegram_mutation"]
        self.reject("ROW_SCHEMA_MISMATCH")

    def test_040_unexpected_row_order_key_rejected(self):
        self.obj["rows"][0]["submit_order"] = True
        self.reject("ROW_SCHEMA_MISMATCH")

    def test_039_source_module_has_no_live_import(self):
        source = SRC.read_text(encoding="utf-8")
        for phrase in ("import screener_v33", "from screener_v33",
                       "subprocess.Popen", "requests.", "binance.",
                       "exec(", "eval(", "pickle.loads"):
            self.assertNotIn(phrase, source)
        self.assertIn("FIXTURE_ROOT_ONLY", source)


if __name__ == "__main__":
    unittest.main()
