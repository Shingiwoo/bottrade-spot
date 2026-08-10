from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json

import pytest

from screener_v33.spot_v4.forward_shadow_v2 import (
    freeze_ready_snapshot,
    resolve_canonical_path,
    settle_frozen_snapshot,
    summarize_forward_settlements,
    write_frozen_snapshot,
)


def ts(minutes: int = 0) -> str:
    return (datetime(2026, 8, 10, 10, 0, tzinfo=UTC) + timedelta(minutes=minutes)).isoformat()


def ready_record() -> dict:
    return {
        "symbol": "TUTUSDT",
        "signal_id": 9001,
        "generation_id": "GEN-P4-1",
        "canonical_ready": True,
        "status": "READY_SIGNAL",
        "trigger_at": ts(0),
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 98.0,
        "tp1": 104.0,
        "best_mode": "CONTINUATION_RECLAIM",
        "structure_valid": True,
        "trigger_valid": True,
        "atr_15m_pct": 1.0,
        "support_resistance": {
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "nearest_resistance": None,
            "by_timeframe": {},
        },
    }


def bar(i: int, *, open_: float, high: float, low: float, close: float) -> dict:
    return {
        "open_time": ts(i * 5),
        "close_time": ts((i + 1) * 5),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
    }


def frozen(**overrides) -> dict:
    record = ready_record()
    record.update(overrides)
    result = freeze_ready_snapshot(record, frozen_at=ts(1))
    assert result["valid"] is True
    return result


def test_freeze_accepts_canonical_ready_and_preserves_tp1_policy_pack() -> None:
    snap = frozen()
    assert snap["cohort_provenance"] == "FORWARD_PRE_ENTRY_FROZEN"
    assert snap["canonical_tp1"] == 104.0
    assert snap["p2_target_ladder"]["canonical_tp1_preserved"] is True
    assert snap["policy_pack"]["tp1_fraction"] == 0.5
    assert len(snap["policy_pack"]["policies"]) == 3
    assert snap["outcome_fields_present_at_freeze"] == []
    assert snap["p1_ranking_used"] is False


def test_freeze_rejects_any_outcome_evidence() -> None:
    record = ready_record()
    record["mfe_pct"] = 25.0
    result = freeze_ready_snapshot(record, frozen_at=ts(1))
    assert result["valid"] is False
    assert result["reason"] == "OUTCOME_EVIDENCE_PRESENT_AT_FREEZE"
    assert result["forbidden_outcome_fields"] == ["mfe_pct"]


def test_freeze_rejects_non_ready_record() -> None:
    record = ready_record()
    record["canonical_ready"] = False
    record["status"] = "WATCH"
    result = freeze_ready_snapshot(record, frozen_at=ts(1))
    assert result["valid"] is False
    assert result["reason"] == "CANONICAL_READY_REQUIRED"


def test_snapshot_identity_stable_when_same_ready_is_seen_later() -> None:
    first = freeze_ready_snapshot(ready_record(), frozen_at=ts(1))
    second = freeze_ready_snapshot(ready_record(), frozen_at=ts(10))
    assert first["snapshot_id"] == second["snapshot_id"]
    assert first["source_fingerprint"] == second["source_fingerprint"]
    assert first["frozen_at"] != second["frozen_at"]


def test_idempotent_writer_accepts_same_ready_across_cron_runs(tmp_path) -> None:
    first = freeze_ready_snapshot(ready_record(), frozen_at=ts(1))
    second = freeze_ready_snapshot(ready_record(), frozen_at=ts(10))
    path1, created1 = write_frozen_snapshot(tmp_path, first)
    path2, created2 = write_frozen_snapshot(tmp_path, second)
    assert created1 is True
    assert created2 is False
    assert path1 == path2
    persisted = json.loads(path1.read_text(encoding="utf-8"))
    assert persisted["frozen_at"] == first["frozen_at"]


def test_immutable_writer_rejects_source_drift_for_same_generation(tmp_path) -> None:
    first = freeze_ready_snapshot(ready_record(), frozen_at=ts(1))
    changed_record = ready_record()
    changed_record["atr_15m_pct"] = 3.0
    second = freeze_ready_snapshot(changed_record, frozen_at=ts(10))
    assert first["snapshot_id"] == second["snapshot_id"]
    assert first["source_fingerprint"] != second["source_fingerprint"]
    write_frozen_snapshot(tmp_path, first)
    with pytest.raises(RuntimeError, match="IMMUTABLE_SNAPSHOT_COLLISION"):
        write_frozen_snapshot(tmp_path, second)


def test_fill_bar_target_and_stop_are_excluded_from_canonical_resolution() -> None:
    snap = frozen()
    result = resolve_canonical_path(
        snap,
        [
            bar(0, open_=100.0, high=105.0, low=97.0, close=103.0),
            bar(1, open_=103.0, high=104.5, low=100.0, close=104.2),
        ],
    )
    assert result["state"] == "TP1_FIRST"
    assert result["fill_bar_index"] == 0


def test_same_bar_tp1_and_stop_after_fill_is_unresolved_ambiguity() -> None:
    snap = frozen()
    result = resolve_canonical_path(
        snap,
        [
            bar(0, open_=100.0, high=100.2, low=99.8, close=100.1),
            bar(1, open_=100.1, high=105.0, low=97.0, close=103.0),
        ],
    )
    assert result["resolved"] is False
    assert result["state"] == "AMBIGUOUS_TP1_STOP_SAME_BAR"


def test_p4_v2_runner_never_sees_prefill_low() -> None:
    snap = frozen()
    result = settle_frozen_snapshot(
        snap,
        [
            # Pre-fill low below stop: must be ignored because entry zone was not touched.
            bar(0, open_=97.5, high=98.5, low=97.0, close=98.0),
            bar(1, open_=100.0, high=100.2, low=99.8, close=100.1),
            bar(2, open_=100.1, high=104.5, low=100.0, close=104.2),
            bar(3, open_=104.2, high=109.0, low=100.5, close=108.5),
            bar(4, open_=108.5, high=108.8, low=103.5, close=104.0),
        ],
        as_of=ts(10080),
        horizon_hours=168,
    )
    assert result["canonical_resolution"]["state"] == "TP1_FIRST"
    assert result["runner_bar_scope"] == "STRICTLY_AFTER_CANONICAL_FILL_BAR"
    assert all(item["state"] != "STOP_BEFORE_TP1" for item in result["policies"].values())
    assert result["scored"] is True


def test_stop_first_finalizes_all_policies_without_runner() -> None:
    snap = frozen()
    result = settle_frozen_snapshot(
        snap,
        [
            bar(0, open_=100.0, high=100.2, low=99.8, close=100.1),
            bar(1, open_=100.1, high=101.0, low=97.5, close=98.0),
        ],
        as_of=ts(10),
    )
    assert result["state"] == "FINAL_STOP_FIRST"
    assert result["scored"] is True
    assert len(result["policies"]) == 3
    assert all(item["state"] == "NOT_ACTIVATED_STOP_FIRST" for item in result["policies"].values())


def settlement_fixture(*, policy_return: float, reference_return: float) -> dict:
    return {
        "snapshot_id": "X",
        "cohort_provenance": "FORWARD_PRE_ENTRY_FROZEN",
        "finalized": True,
        "scored": True,
        "benchmark": {"scored": True, "net_return_pct": reference_return},
        "policies": {
            "PREVIOUS_MILESTONE_LOCK": {
                "finalized": True,
                "score": {"scored": True, "net_return_pct": policy_return},
            }
        },
    }


def test_forward_gate_does_not_pass_with_49_trades() -> None:
    summary = summarize_forward_settlements(
        [settlement_fixture(policy_return=4.0, reference_return=3.0) for _ in range(49)]
    )
    policy = summary["policies"]["PREVIOUS_MILESTONE_LOCK"]
    assert policy["forward_trade_count"] == 49
    assert policy["promotion_gate_pass"] is False
    assert summary["production_promotion_allowed"] is False


def test_forward_gate_can_pass_at_50_only_with_required_metrics() -> None:
    summary = summarize_forward_settlements(
        [settlement_fixture(policy_return=4.0, reference_return=3.0) for _ in range(50)]
    )
    policy = summary["policies"]["PREVIOUS_MILESTONE_LOCK"]
    assert policy["forward_trade_count"] == 50
    assert policy["net_win_rate_pct"] == 100.0
    assert policy["profit_factor"] == "INF"
    assert policy["promotion_gate_pass"] is True
    # Even a passed research gate never promotes production automatically.
    assert summary["production_promotion_allowed"] is False


def test_forward_gate_fails_when_win_rate_below_65_percent() -> None:
    rows = [settlement_fixture(policy_return=4.0, reference_return=1.0) for _ in range(30)]
    rows += [settlement_fixture(policy_return=-1.0, reference_return=-2.0) for _ in range(20)]
    summary = summarize_forward_settlements(rows)
    policy = summary["policies"]["PREVIOUS_MILESTONE_LOCK"]
    assert policy["forward_trade_count"] == 50
    assert policy["net_win_rate_pct"] == 60.0
    assert policy["promotion_gate_pass"] is False
