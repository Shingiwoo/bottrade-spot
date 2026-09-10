from datetime import UTC, datetime
from pathlib import Path
import importlib.util
import json

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_research_settlement_feed_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_research_settlement_feed_v1", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def frozen(signal_id="V4R1-test", snapshot_id="P4F-test", trigger_at="2026-09-10T02:34:59.999000+00:00"):
    return {
        "version": module.SOURCE_CONTRACT_VERSION,
        "execution_effect": "NONE",
        "snapshot_id": snapshot_id,
        "source_fingerprint": "abc123",
        "signal_id": signal_id,
        "generation_id": "SG-test",
        "symbol": "TESTUSDT",
        "trigger_at": trigger_at,
        "entry_reference": 100.0,
        "invalid_below": 98.0,
        "canonical_tp1": 104.0,
    }


def settlement(outcome="TP1_FIRST", snapshot_id="P4F-test"):
    return {
        "version": module.SOURCE_CONTRACT_VERSION,
        "schema_version": "1.0.0",
        "execution_effect": "NONE",
        "snapshot_id": snapshot_id,
        "frozen_source_fingerprint": "abc123",
        "finalized": True,
        "scored": True,
        "cohort_provenance": "FORWARD_PRE_ENTRY_FROZEN",
        "evaluated_at": "2026-09-10T22:05:01.734336+00:00",
        "horizon_hours": 168.0,
        "horizon_complete": False,
        "canonical_resolution": {
            "resolved": True,
            "filled": True,
            "fill_price_proxy": 100.1,
            "event_at": "2026-09-10T03:24:59.999000+00:00",
            "state": outcome,
        },
        "benchmark": {
            "canonical_outcome": outcome,
            "exit_price": 104.0 if outcome == "TP1_FIRST" else 98.0,
            "gross_return_pct": 4.0 if outcome == "TP1_FIRST" else -2.0,
            "net_return_pct": 3.8 if outcome == "TP1_FIRST" else -2.2,
            "scored": True,
        },
    }


def test_tp1_and_stop_mapping_are_deterministic():
    win = module._adapt_pair(frozen=frozen(), settlement=settlement("TP1_FIRST"), producer_git_sha="a" * 40)
    assert win["source_signal_id"] == "V4R1-test"
    assert win["outcome_class"] == "TP1_PLUS"
    assert win["tp1_hit"] is True
    assert win["direct_sl"] is False
    assert win["reference_r"] == 2.0

    loss = module._adapt_pair(frozen=frozen(), settlement=settlement("STOP_FIRST"), producer_git_sha="a" * 40)
    assert loss["outcome_class"] == "STOP_BEFORE_TP1"
    assert loss["tp1_hit"] is False
    assert loss["direct_sl"] is True
    assert loss["reference_r"] == -1.0


def test_build_feed_excludes_pre_cutover_and_unsettled(tmp_path):
    frozen_dir = tmp_path / "frozen"
    settlements_dir = tmp_path / "settlements"
    frozen_dir.mkdir(); settlements_dir.mkdir()

    (frozen_dir / "P4F-good.json").write_text(json.dumps(frozen("V4R1-good", "P4F-good")), encoding="utf-8")
    (settlements_dir / "P4F-good.json").write_text(json.dumps(settlement("TP1_FIRST", "P4F-good")), encoding="utf-8")

    old = frozen("V4R1-old", "P4F-old", "2026-09-08T02:34:59.999000+00:00")
    (frozen_dir / "P4F-old.json").write_text(json.dumps(old), encoding="utf-8")
    (settlements_dir / "P4F-old.json").write_text(json.dumps(settlement("STOP_FIRST", "P4F-old")), encoding="utf-8")

    pending = settlement("TP1_FIRST", "P4F-pending")
    pending["finalized"] = False
    (frozen_dir / "P4F-pending.json").write_text(json.dumps(frozen("V4R1-pending", "P4F-pending")), encoding="utf-8")
    (settlements_dir / "P4F-pending.json").write_text(json.dumps(pending), encoding="utf-8")

    report = module.build_feed(
        frozen_dir=frozen_dir,
        settlements_dir=settlements_dir,
        cutover_at=datetime(2026, 9, 9, 5, 52, 9, 803520, tzinfo=UTC),
        producer_git_sha="b" * 40,
        generated_at=datetime(2026, 9, 11, tzinfo=UTC),
    )
    assert report["settled_signal_count"] == 1
    assert report["historical_excluded_count"] == 1
    assert report["unresolved_excluded_count"] == 1
    assert report["rows"][0]["source_signal_id"] == "V4R1-good"
    assert report["rows"][0]["settlement_status"] == "FINALIZED"


def test_fingerprint_mismatch_fails_closed():
    s = settlement()
    s["frozen_source_fingerprint"] = "wrong"
    try:
        module._adapt_pair(frozen=frozen(), settlement=s, producer_git_sha="c" * 40)
    except RuntimeError as exc:
        assert str(exc) == "FROZEN_FINGERPRINT_MISMATCH"
    else:
        raise AssertionError("expected fail-closed fingerprint mismatch")
