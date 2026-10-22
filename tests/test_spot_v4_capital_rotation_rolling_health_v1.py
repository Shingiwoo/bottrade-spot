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
        assert item["catch_up_preview"]["windows"][0]["bars"] == 2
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
