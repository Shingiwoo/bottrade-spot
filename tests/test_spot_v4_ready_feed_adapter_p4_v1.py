from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_ready_feed_adapter_p4_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_ready_feed_adapter_p4_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

CUTOVER = datetime(2026, 8, 10, 12, 0, tzinfo=UTC)


def canonical(*, signal_id: str = "SIG-1", ready_at: str = "2026-08-10T12:05:00+00:00") -> dict:
    return {
        "signal_id": signal_id,
        "event_type": "READY_SIGNAL",
        "symbol": "TUTUSDT",
        "lane": "CONTINUATION_RECLAIM",
        "best_mode": "CONTINUATION_RECLAIM",
        "ready_at": ready_at,
        "entry_reference": 1.0,
        "entry_zone": [0.995, 1.005],
        "invalid_below": 0.95,
        "targets": [
            {"price": 1.05, "source": "CORE_TP1"},
            {"price": 1.12, "source": "CORE_TP2"},
        ],
        "recent_impulse_phase": {"phase": "ACTIVE_CONTINUATION"},
        "support_resistance": {"room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE", "by_timeframe": {}},
        "plan_generation_id": "PLAN-GEN-1",
    }


def record(**kwargs) -> dict:
    source = canonical(**kwargs)
    return {"status": "READY_SIGNAL", "symbol": source["symbol"], "canonical_signal": source}


def write_ready(root: Path, run_name: str, rows: list[dict]) -> Path:
    run = root / run_name
    run.mkdir(parents=True, exist_ok=True)
    path = run / "hasil_ready_signal_v3_3.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_adapt_emits_only_canonical_ready_geometry() -> None:
    adapted, reason = MOD.adapt_ready_record(record(), cutover_at=CUTOVER)
    assert reason is None
    assert adapted is not None
    assert adapted["canonical_ready"] is True
    assert adapted["generation_id"] == "PLAN-GEN-1"
    assert adapted["entry_reference"] == 1.0
    assert adapted["invalid_below"] == 0.95
    assert adapted["targets"][0]["price"] == 1.05
    assert adapted["structure_valid"] is True
    assert adapted["trigger_valid"] is True


def test_adapter_rejects_pre_cutover_ready() -> None:
    adapted, reason = MOD.adapt_ready_record(
        record(ready_at="2026-08-10T11:59:59+00:00"),
        cutover_at=CUTOVER,
    )
    assert adapted is None
    assert reason == "BEFORE_CUTOVER"


def test_adapter_rejects_non_ready_record() -> None:
    raw = record()
    raw["status"] = "WATCH"
    raw["canonical_signal"]["event_type"] = "HM_EARLY_WATCH"
    adapted, reason = MOD.adapt_ready_record(raw, cutover_at=CUTOVER)
    assert adapted is None
    assert reason == "NOT_CANONICAL_READY"


def test_adapter_rejects_incomplete_geometry() -> None:
    raw = record()
    raw["canonical_signal"]["targets"] = []
    adapted, reason = MOD.adapt_ready_record(raw, cutover_at=CUTOVER)
    assert adapted is None
    assert reason == "CANONICAL_GEOMETRY_INCOMPLETE"


def test_adapter_whitelist_does_not_copy_outcome_fields() -> None:
    raw = record()
    raw["canonical_signal"]["mfe_pct"] = 500.0
    raw["canonical_signal"]["outcome"] = {"status": "TERMINAL"}
    adapted, reason = MOD.adapt_ready_record(raw, cutover_at=CUTOVER)
    assert reason is None
    assert adapted is not None
    assert "mfe_pct" not in adapted
    assert "outcome" not in adapted
    assert "canonical_signal" not in adapted


def test_build_feed_keeps_earliest_post_cutover_observation_per_signal(tmp_path) -> None:
    shadow = tmp_path / "shadow"
    first = record(signal_id="SIG-1", ready_at="2026-08-10T12:05:00+00:00")
    second = record(signal_id="SIG-1", ready_at="2026-08-10T12:05:00+00:00")
    second["canonical_signal"]["support_resistance"] = {"room_state": "PASS", "by_timeframe": {}}
    p1 = write_ready(shadow, "run_20260810T120500Z", [first])
    write_ready(shadow, "run_20260810T121000Z", [second])
    report = MOD.build_feed(shadow_root=shadow, cutover_at=CUTOVER)
    assert report["canonical_forward_ready_count"] == 1
    row = report["rows"][0]
    assert row["source_ready_file"] == str(p1)
    assert row["support_resistance"]["room_state"] == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"


def test_build_feed_reports_cutover_rejections_and_multiple_new_signals(tmp_path) -> None:
    shadow = tmp_path / "shadow"
    old = record(signal_id="OLD", ready_at="2026-08-10T11:00:00+00:00")
    one = record(signal_id="NEW-1", ready_at="2026-08-10T12:05:00+00:00")
    two = record(signal_id="NEW-2", ready_at="2026-08-10T12:10:00+00:00")
    write_ready(shadow, "run_20260810T121000Z", [old, one, two])
    report = MOD.build_feed(shadow_root=shadow, cutover_at=CUTOVER)
    assert report["scanned_record_count"] == 3
    assert report["canonical_forward_ready_count"] == 2
    assert report["rejected_reason_counts"]["BEFORE_CUTOVER"] == 1
    assert [row["signal_id"] for row in report["rows"]] == ["NEW-1", "NEW-2"]
