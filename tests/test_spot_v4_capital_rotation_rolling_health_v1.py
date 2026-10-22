"""Read-only rolling health: deterministic synthetic tests, zero network/write side effects."""
from __future__ import annotations

import csv
from datetime import UTC, datetime, timedelta
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


FILE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_rolling_health_v1.py"
spec = importlib.util.spec_from_file_location("capital_rotation_rolling_health_test", FILE)
assert spec and spec.loader
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)
NOW = datetime(2026, 10, 22, 6, 0, tzinfo=UTC)


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "market/binance/spot/capital_rotation_v1"
    (root / "normalized").mkdir(parents=True)
    (root / "manifests").mkdir()
    return root


def _put_manifest(root: Path, symbol: str, interval: str, last: int, *, failures=()):
    folder = root / "manifests" / interval
    folder.mkdir(exist_ok=True)
    (folder / f"{symbol}.json").write_text(json.dumps({
        "symbol": symbol,
        "interval": interval,
        "last_open_time_ms": last,
        "source_failures": list(failures),
    }))


def _put_candles(root: Path, symbol: str, interval: str, day_count: int, *, now=NOW, skip=frozenset()):
    step = health.INTERVAL_SECONDS[interval] * 1000
    end = health.last_closed_open_ms(now, interval)
    start = end - (day_count * 86400 * 1000 - step)
    monthrows = {}
    for t in range(start, end + 1, step):
        if t in skip:
            continue
        month = datetime.fromtimestamp(t / 1000, UTC).strftime("%Y-%m")
        monthrows.setdefault(month, []).append({"open_time_ms": str(t), "close_time_ms": str(t + step - 1)})
    for month, rows in monthrows.items():
        folder = root / "normalized" / interval / symbol
        folder.mkdir(parents=True, exist_ok=True)
        with gzip.open(folder / f"{symbol}-{interval}-{month}.csv.gz", "wt", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["open_time_ms", "close_time_ms"])
            writer.writeheader()
            writer.writerows(rows)


def test_closed_utc_boundaries_are_not_partial_candles():
    now = datetime(2026, 10, 22, 0, 0, tzinfo=UTC)
    assert health.iso_ms(health.last_closed_open_ms(now, "1d")) == "2026-10-21T00:00:00Z"
    assert health.iso_ms(health.last_closed_open_ms(now, "1h")) == "2026-10-21T23:00:00Z"
    assert health.iso_ms(health.last_closed_open_ms(NOW, "1h")) == "2026-10-22T05:00:00Z"


def test_missing_8_days_produces_two_4day_windows():
    now = datetime(2026, 10, 22, 0, tzinfo=UTC)
    end = health.last_closed_open_ms(now, "1d")
    prior = int(datetime(2026, 10, 13, tzinfo=UTC).timestamp() * 1000)
    result = health.plan_windows(prior, end, "1d")
    assert [w["bars"] for w in result["windows"]] == [4, 4]
    assert [w["from_utc"][:10] for w in result["windows"]] == ["2026-10-14", "2026-10-18"]
    assert [w["through_utc"][:10] for w in result["windows"]] == ["2026-10-17", "2026-10-21"]
    assert result["remaining_bars"] == 0


def test_many_missing_bars_are_bounded_without_hiding_remainder():
    end = health.last_closed_open_ms(NOW, "1h")
    prior = end - 35 * 86400 * 1000
    result = health.plan_windows(prior, end, "1h", max_windows=3)
    assert len(result["windows"]) == 3
    assert [w["bars"] for w in result["windows"]] == [96, 96, 96]
    assert result["remaining_bars"] == 840 - 288
    assert health.plan_windows(None, end, "1h")["reason"] == "NO_CHECKPOINT_NEEDS_SOURCE_REVIEW"


def test_complete_120d_anchors_fresh_and_no_file_mutation(tmp_path):
    root = _root(tmp_path)
    for symbol in ("BTCUSDT", "ETHUSDT"):
        for interval in ("1h", "1d"):
            _put_candles(root, symbol, interval, 120)
            _put_manifest(root, symbol, interval, health.last_closed_open_ms(NOW, interval))
    before = [(str(f), f.stat().st_size, f.stat().st_mtime_ns) for f in sorted(root.rglob("*")) if f.is_file()]
    output = health.build_report(tmp_path, NOW)
    after = [(str(f), f.stat().st_size, f.stat().st_mtime_ns) for f in sorted(root.rglob("*")) if f.is_file()]
    assert output["health"] == "FRESH"
    assert output["mode"] == "READ_ONLY_MONITOR_NO_MARKET_WRITES"
    assert before == after
    assert output["storage"]["prune_mode"] == "DISABLED_NO_UNVERIFIED_DELETIONS"
    for s in ("BTCUSDT", "ETHUSDT"):
        for t in ("1h", "1d"):
            item = output["anchors"][s][t]
            assert item["rolling_coverage"]["coverage_pct"] == 100
            assert item["catch_up_preview"]["windows"] == []


def test_stale_1h_and_1d_detected_even_with_120d_history(tmp_path):
    root = _root(tmp_path)
    for interval in ("1h", "1d"):
        step = health.INTERVAL_SECONDS[interval] * 1000
        last = health.last_closed_open_ms(NOW, interval) - 2 * step
        _put_manifest(root, "BTCUSDT", interval, last, failures=[{"status": "NOT_AVAILABLE"}])
        _put_candles(root, "BTCUSDT", interval, 120, skip={last + step, last + 2 * step})
    report = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))
    assert report["health"] == "STALE"
    for interval in ("1h", "1d"):
        item = report["anchors"]["BTCUSDT"][interval]
        assert item["missing_since_checkpoint"] == 2
        assert item["rolling_coverage"]["missing_bars"] == 2
        assert item["source_failures"] == 1
        assert item["recovery_status"] == "HOLD_SOURCE_FAILURES"
        assert item["catch_up_preview"]["windows"] == []
    assert report["readings"]["1h"]["counts"]["source_failures"] == 1


def test_bad_retention_value_rejected(tmp_path):
    _root(tmp_path)
    try:
        health.build_report(tmp_path, NOW, days=119)
        assert False
    except ValueError as e:
        assert "AT_LEAST_120" in str(e)


def test_no_write_or_network_code_paths():
    source = FILE.read_text()
    for snippet in ("urllib", "urlopen(", ".unlink(", "subprocess.run(", "backfill_symbol_interval(",
                    "write_partition_atomic(", "os.replace(", "shutil.rmtree("):
        assert snippet not in source
    assert "print(json.dumps(report" in source


def test_active_events_jsonl_is_inventoried_but_never_rotated(tmp_path):
    _root(tmp_path)
    runtime = tmp_path / "runtime"
    active = runtime / "research/spot_v4_capital_rotation_v1/events.jsonl"
    active.parent.mkdir(parents=True)
    active.write_text('{"event":"fixture"}\n', encoding="utf-8")
    original = (active.read_bytes(), active.stat().st_mtime_ns)
    storage = health.storage_snapshot(tmp_path, runtime_root=runtime)
    assert storage["active_events_jsonl_bytes"] == len(original[0])
    assert storage["active_events_large"] is False
    assert storage["active_event_retention"].startswith("PRESERVE_")
    assert (active.read_bytes(), active.stat().st_mtime_ns) == original


def test_missing_runtime_event_log_is_unknown_not_zero(tmp_path):
    _root(tmp_path)
    result = health.storage_snapshot(tmp_path, runtime_root=tmp_path / "does-not-exist")
    assert result["active_events_jsonl_bytes"] is None
    assert result["active_events_large"] is None


def test_internal_120d_hole_with_current_manifest_is_explicit_hold(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    _put_candles(root, "BTCUSDT", "1h", 120, skip={target - 80 * 3_600_000})
    _put_manifest(root, "BTCUSDT", "1h", target)
    coverage = health.rolling_coverage(tmp_path, "BTCUSDT", "1h", NOW, 120)
    gate = health.anchor_recovery_gate(target, coverage, target, "1h")
    assert coverage["missing_bars"] == 1
    assert coverage["latest_normalized_open_utc"] == health.iso_ms(target)
    assert coverage["first_missing_open_utc"] == health.iso_ms(target - 80 * 3_600_000)
    assert gate["status"] == "HOLD_INTERNAL_GAPS"
    assert gate["windows"] == []


def test_manifest_ahead_of_real_candles_must_not_propose_recovery(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1d")
    step = 86_400_000
    _put_candles(root, "BTCUSDT", "1d", 120, skip={target, target-step})
    _put_manifest(root, "BTCUSDT", "1d", target)
    report = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))
    item = report["anchors"]["BTCUSDT"]["1d"]
    assert item["recovery_status"] == "HOLD_MANIFEST_ARCHIVE_MISMATCH"
    assert item["catch_up_preview"]["windows"] == []
    assert report["health"] == "STALE"


def test_future_checkpoint_is_hold_even_with_complete_archive(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    _put_candles(root, "BTCUSDT", "1h", 120)
    _put_manifest(root, "BTCUSDT", "1h", target + 3_600_000)
    report = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))
    assert report["anchors"]["BTCUSDT"]["1h"]["recovery_status"] == "HOLD_OPEN_OR_FUTURE_CHECKPOINT"
    assert report["health"] == "STALE"


def test_invalid_or_duplicate_normalized_bars_block_recovery_plan():
    target = health.last_closed_open_ms(NOW, "1h")
    observed = {
        "latest_normalized_open_utc": health.iso_ms(target-3_600_000),
        "duplicate_bars": 1, "invalid_partitions_or_bars": 0,
        "missing_bars": 1,
    }
    gate = health.anchor_recovery_gate(target-3_600_000, observed, target, "1h")
    assert gate["status"] == "HOLD_NORMALIZED_DATA_QUALITY"
    assert gate["windows"] == []


def test_valid_stale_manifest_matches_archive_and_proposes_bounded_tail():
    target = health.last_closed_open_ms(NOW, "1d")
    last = target - 9*86_400_000
    observed = {
        "latest_normalized_open_utc": health.iso_ms(last),
        "duplicate_bars": 0, "invalid_partitions_or_bars": 0,
        "missing_bars": 9,
        "first_missing_open_utc": health.iso_ms(last + 86_400_000),
    }
    gate = health.anchor_recovery_gate(last, observed, target, "1d")
    assert gate["status"] == "TAIL_GAP_PREVIEW"
    assert [w["bars"] for w in gate["windows"]] == [4, 4, 1]
    assert gate["remaining_bars"] == 0


def test_internal_hole_behind_stale_checkpoint_must_hold_tail_recovery(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    step = 3_600_000
    last = target - 5 * step
    internal = last - 12 * step
    _put_candles(root, "BTCUSDT", "1h", 120,
                 skip={internal, *(target - i * step for i in range(5))})
    _put_manifest(root, "BTCUSDT", "1h", last)
    item = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))["anchors"]["BTCUSDT"]["1h"]
    assert item["rolling_coverage"]["latest_normalized_open_utc"] == health.iso_ms(last)
    assert item["rolling_coverage"]["first_missing_open_utc"] == health.iso_ms(internal)
    assert item["recovery_status"] == "HOLD_INTERNAL_GAPS"
    assert item["catch_up_preview"]["windows"] == []


def test_clean_tail_recovery_remains_allowed_without_earlier_hole(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    step = 3_600_000
    last = target - 5 * step
    _put_candles(root, "BTCUSDT", "1h", 120,
                 skip={target - i * step for i in range(5)})
    _put_manifest(root, "BTCUSDT", "1h", last)
    item = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))["anchors"]["BTCUSDT"]["1h"]
    assert item["recovery_status"] == "TAIL_GAP_PREVIEW"
    assert item["catch_up_preview"]["windows"][0]["bars"] == 5


def test_historical_daily_zip_404_only_advisory_when_normalized_pre_tail_complete(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    step = 3_600_000
    last = target - 5 * step
    _put_candles(root, "BTCUSDT", "1h", 120,
                 skip={target - i * step for i in range(5)})
    _put_manifest(root, "BTCUSDT", "1h", last, failures=[{
        "source_key": "daily:2026-10-05", "status": "NOT_AVAILABLE",
        "http_status": 404,
    }])
    item = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))["anchors"]["BTCUSDT"]["1h"]
    assert item["source_failures"] == 1
    assert item["source_failure_review"] == {"covered": 1, "unresolved": 0}
    assert item["recovery_status"] == "TAIL_GAP_PREVIEW"
    assert item["catch_up_preview"]["windows"][0]["bars"] == 5


def test_historical_404_cannot_mask_internal_hole(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    step = 3_600_000
    last = target - 5 * step
    hole = last - 18 * step
    _put_candles(root, "BTCUSDT", "1h", 120,
                 skip={hole, *(target - i * step for i in range(5))})
    _put_manifest(root, "BTCUSDT", "1h", last, failures=[{
        "source_key": "daily:2026-10-05", "status": "NOT_AVAILABLE",
        "http_status": 404,
    }])
    item = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))["anchors"]["BTCUSDT"]["1h"]
    assert item["recovery_status"] != "TAIL_GAP_PREVIEW"
    assert item["catch_up_preview"]["windows"] == []
    assert item["source_failure_review"]["unresolved"] == 1


def test_recent_or_unknown_source_failure_is_never_demoted():
    target = health.last_closed_open_ms(NOW, "1h")
    checkpoint = target - 5 * 3_600_000
    coverage = {
        "latest_normalized_open_utc": health.iso_ms(checkpoint),
        "first_missing_open_utc": health.iso_ms(checkpoint + 3_600_000),
        "missing_bars": 5, "duplicate_bars": 0,
        "invalid_partitions_or_bars": 0,
    }
    for failure in (
        {"source_key": "daily:2026-10-22", "status": "NOT_AVAILABLE", "http_status": 404},
        {"source_key": "daily:2026-10-05", "status": "NOT_AVAILABLE", "http_status": 500},
        {"source_key": "monthly:2026-10", "status": "NOT_AVAILABLE", "http_status": 404},
        {"source_key": "daily:2026-10-05", "status": "RETRY", "http_status": 404},
        {"source_key": "daily:2026-10-05", "status": "NOT_AVAILABLE", "http_status": "404"},
        {"source_key": "daily:INVALID", "status": "NOT_AVAILABLE", "http_status": 404},
    ):
        result = health.source_failure_review([failure], checkpoint, coverage, "1h")
        assert result == {"covered": 0, "unresolved": 1}, failure
    assert health.source_failure_review(
        [{"source_key": "daily:2026-10-05", "status": "NOT_AVAILABLE", "http_status": 404}],
        checkpoint, coverage, "1d"
    )["unresolved"] == 1


def test_malformed_close_time_does_not_count_as_valid_closed_hour(tmp_path):
    root = _root(tmp_path)
    target = health.last_closed_open_ms(NOW, "1h")
    _put_candles(root, "BTCUSDT", "1h", 120)
    _put_manifest(root, "BTCUSDT", "1h", target)
    file = root / "normalized/1h/BTCUSDT/BTCUSDT-1h-2026-10.csv.gz"
    with gzip.open(file, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)
    assert fieldnames and rows
    assert rows[-1]["open_time_ms"] == str(target)
    rows[-1]["close_time_ms"] = str(target + 3_600_000 + 1)
    with gzip.open(file, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    result = health.build_report(tmp_path, NOW, anchors=("BTCUSDT",))
    entry = result["anchors"]["BTCUSDT"]["1h"]
    assert entry["rolling_coverage"]["invalid_partitions_or_bars"] == 1
    assert entry["rolling_coverage"]["missing_bars"] == 1
    assert entry["recovery_status"] == "HOLD_MANIFEST_ARCHIVE_MISMATCH"
    assert entry["catch_up_preview"]["windows"] == []
    assert result["health"] == "STALE"


def test_historical_archive_404_outside_verified_120d_window_must_hold():
    target = health.last_closed_open_ms(NOW, "1h")
    checkpoint = target - 5 * 3_600_000
    coverage = {
        "window_start_utc": "2026-09-01T00:00:00Z",
        "latest_normalized_open_utc": health.iso_ms(checkpoint),
        "first_missing_open_utc": health.iso_ms(checkpoint + 3_600_000),
        "missing_bars": 5, "duplicate_bars": 0,
        "invalid_partitions_or_bars": 0,
    }
    result = health.source_failure_review([{
        "source_key": "daily:2026-08-01",
        "status": "NOT_AVAILABLE", "http_status": 404,
    }], checkpoint, coverage, "1h")
    assert result == {"covered": 0, "unresolved": 1}
    coverage["window_start_utc"] = "invalid"
    assert health.source_failure_review([{
        "source_key": "daily:2026-10-05",
        "status": "NOT_AVAILABLE", "http_status": 404,
    }], checkpoint, coverage, "1h")["unresolved"] == 1
