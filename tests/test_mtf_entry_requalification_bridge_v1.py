from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "screener_v33" / "spot_v4" / "mtf_entry_requalification_bridge_v1.py"
spec = importlib.util.spec_from_file_location("bridge", PATH)
bridge = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(bridge)

NOW = datetime(2026, 9, 12, 21, 0, tzinfo=UTC)


def payload(*, phase="ENTRY_CANDIDATE", stage="W3_ENTRY_CANDIDATE", terminal=None, at=None):
    at = at or (NOW - timedelta(minutes=10)).isoformat()
    row = {
        "symbol": "TESTUSDT",
        "setup_id": "S1",
        "latest_phase": phase,
        "latest_stage": stage,
        "latest_stage_at": at,
        "sent_phases": {},
    }
    if terminal:
        row["terminal_status"] = terminal
    return {"lifecycle_version": "MTF_LIFECYCLE_V2", "alerts": {"k": row}}


def test_active_candidate():
    got = bridge.active_entry_candidates(payload(), now=NOW, max_age_minutes=90)
    assert list(got) == ["TESTUSDT"]
    assert got["TESTUSDT"]["stage"] == "W3_ENTRY_CANDIDATE"


def test_invalid_and_monitoring_excluded():
    assert not bridge.active_entry_candidates(payload(terminal="INVALID"), now=NOW)
    assert not bridge.active_entry_candidates(
        payload(phase="MONITORING", stage="W2_30M_FIB_ZONE"), now=NOW
    )


def test_stale_excluded():
    old = (NOW - timedelta(minutes=91)).isoformat()
    assert not bridge.active_entry_candidates(payload(at=old), now=NOW, max_age_minutes=90)


def test_requalify_changes_only_trigger():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    source = {
        "symbol": "TESTUSDT",
        "trigger_valid": False,
        "room_valid": False,
        "risk_valid": False,
        "smc_valid": False,
    }
    out, prov = bridge.requalify_trigger(source, candidate, decision_at=NOW)
    assert out["trigger_valid"] is True
    assert out["room_valid"] is False
    assert out["risk_valid"] is False
    assert out["smc_valid"] is False
    assert prov is not None
    assert prov["trigger_override_applied"] is True
    assert prov["room_policy_changed"] is False


def test_future_candidate_cannot_requalify():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    earlier = NOW - timedelta(minutes=20)
    out, prov = bridge.requalify_trigger(
        {"symbol": "TESTUSDT", "trigger_valid": False}, candidate, decision_at=earlier
    )
    assert prov is None
    assert out["trigger_valid"] is False


def test_merge_universe_prioritizes_mtf():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    base = [
        {
            "symbol": "OLDUSDT",
            "observation": {},
            "scan_anchor_at": NOW - timedelta(hours=1),
            "priority": (1, 0, 0, 0),
        }
    ]
    rows, added = bridge.merge_live_universe(
        base,
        {"TESTUSDT": candidate},
        cutover=NOW - timedelta(days=1),
        max_symbols=2,
    )
    assert added == 1
    assert rows[0]["symbol"] == "TESTUSDT"
    assert rows[0]["discovery_source"] == "MTF_ENTRY_CANDIDATE_V2"
