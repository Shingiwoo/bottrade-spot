import json
from pathlib import Path

from scripts.spot_v4_entry_timing_paired_shadow_v1 import run


def _signal(signal_id: str, *, lane="FAST", provenance=True, decision_at="2026-09-08T10:30:00Z"):
    structure = None
    if provenance:
        structure = {
            "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1",
            "decision_at": decision_at,
            "entry_trigger_tf": "5m",
            "entry_trigger_type": "CLOSED_5M_BREAKOUT",
            "secondary_configured_tf": "15m",
            "secondary_confirmation_tf": "15m",
            "secondary_confirmation_at": "2026-09-08T10:25:00Z",
            "secondary_confirmation_price": 103.0,
            "provenance_sha256": "fixture",
            "identity": {"lane": lane, "generation_id": "GEN-1"},
            "channels": [
                {
                    "timeframe": "15m",
                    "bullish_choch": {"event_id": "15c", "event_at": "2026-09-08T10:00:00Z", "price": 100.0, "kind": "CHOCH"},
                    "bullish_bos_after_choch": {"event_id": "15b", "event_at": "2026-09-08T10:15:00Z", "price": 101.0, "kind": "BOS"},
                },
                {
                    "timeframe": "5m",
                    "bullish_choch": {"event_id": "5c", "event_at": "2026-09-08T10:16:00Z", "price": 101.2, "kind": "CHOCH"},
                    "bullish_bos_after_choch": {"event_id": "5b", "event_at": "2026-09-08T10:20:00Z", "price": 102.0, "kind": "BOS"},
                },
            ],
        }
    return {
        "signal_id": signal_id,
        "symbol": "TESTUSDT",
        "strategy_id": "CONTINUATION_V4",
        "strategy_version": "fixture",
        "generation_id": "GEN-1",
        "decision_at": decision_at,
        "entry_reference": 104.0,
        "fill_at": "2026-09-08T10:31:00Z",
        "fill_price": 104.2,
        "lane": lane,
        "structure_provenance": structure,
    }


def _write(root: Path, payload: dict):
    path = root / "signals" / f"{payload['signal_id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_collector_creates_immutable_pair_and_reuses_it(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "out"
    _write(source, _signal("MSP-1"))
    first = run(signal_root=source, output_root=output)
    assert first["created"] == 1
    assert first["reused"] == 0
    pair = json.loads((output / "pairs" / "MSP-1.json").read_text())
    assert pair["alternative"]["state"] == "ENTRY_WINDOW_OPEN"
    assert pair["alternative"]["context_1h"]["blocking"] is False
    assert pair["source_signal_state_is_read_only"] is True
    second = run(signal_root=source, output_root=output)
    assert second["created"] == 0
    assert second["reused"] == 1


def test_collector_fails_closed_for_missing_native_provenance(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "out"
    _write(source, _signal("MSP-2", provenance=False))
    summary = run(signal_root=source, output_root=output)
    assert summary["created"] == 0
    assert summary["skipped_missing_native_provenance"] == 1
    assert not (output / "pairs" / "MSP-2.json").exists()


def test_collector_excludes_swing(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "out"
    _write(source, _signal("MSP-3", lane="SWING"))
    summary = run(signal_root=source, output_root=output)
    assert summary["created"] == 0
    assert summary["skipped_lane_out_of_scope"] == 1


def test_collector_respects_forward_watermark(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "out"
    _write(source, _signal("MSP-4", decision_at="2026-09-08T10:30:00Z"))
    summary = run(
        signal_root=source,
        output_root=output,
        forward_not_before="2026-09-08T11:00:00Z",
    )
    assert summary["created"] == 0
    assert summary["skipped_pre_forward_start"] == 1


def test_collector_safety_contract(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "out"
    _write(source, _signal("MSP-5"))
    summary = run(signal_root=source, output_root=output)
    safety = summary["safety"]
    assert safety == {
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "historical_structure_reconstruction": False,
    }
