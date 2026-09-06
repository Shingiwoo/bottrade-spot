from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.prod_ready_fact_extractor_v31 import (
    FactExtractionError,
    build_prod_ready_facts,
)
from scripts.spot_v4_rise_profile_noise_overlay_v31 import run


def _row(open_ms: int, close: float, high: float | None = None):
    return [open_ms, str(close), str(high if high is not None else close), str(close), str(close), "1", open_ms + 299_999]


def _market_rows(base: float, count: int = 80):
    return [_row(i * 300_000, base * (1.0 + i * 0.001)) for i in range(count)]


def _snapshot(**overrides):
    row = {
        "snapshot_id": "P4F-TEST",
        "signal_id": "V4R1-TEST",
        "generation_id": "SG-TEST",
        "symbol": "TESTUSDT",
        "trigger_at": "1970-01-01T06:40:00+00:00",
        "entry_reference": 110.0,
        "invalid_below": 100.0,
        "valid": True,
    }
    row.update(overrides)
    return row


def _checkpoint(**overrides):
    row = {
        "latest_stage": {"generation_id": "SG-TEST"},
        "terminal_projection": {
            "generation_id": "SG-TEST",
            "latest_feed": {
                "generation_id": "SG-TEST",
                "ex_ante_features": {
                    "ema13_hold_5m": 3,
                    "ema13_hold_15m": 8,
                    "support_source": "CONFIRMED_HIGHER_LOW_5M",
                },
            },
        },
    }
    row.update(overrides)
    return row


def test_extractor_uses_only_rows_closed_strictly_before_trigger():
    coin = _market_rows(100.0)
    btc = _market_rows(1000.0)
    trigger_ms = 24_000_000
    # This future/same-trigger row would materially distort the result if used.
    coin.append([trigger_ms, "999", "999", "999", "999", "1", trigger_ms + 299_999])

    def fetch(symbol, interval, end_ms, limit):
        assert interval == "5m"
        assert end_ms == trigger_ms
        return coin if symbol == "TESTUSDT" else btc

    facts, provenance = build_prod_ready_facts(_snapshot(), _checkpoint(), fetch_klines=fetch)
    assert facts["ema5_hold"] == 3
    assert facts["ema15_hold"] == 8
    assert facts["higher_low_5m"] is True
    assert facts["coin_ret_1h_pct"] < 10.0
    assert provenance["bar_cutoff_contract"] == "CLOSE_TIME_STRICTLY_LT_TRIGGER_AT"
    assert provenance["outcome_read"] is False


def test_generation_mismatch_is_rejected_as_evidence_not_as_trade():
    with pytest.raises(FactExtractionError, match="GENERATION_CHECKPOINT_MISMATCH"):
        build_prod_ready_facts(
            _snapshot(),
            _checkpoint(latest_stage={"generation_id": "OTHER"}, terminal_projection={}),
            fetch_klines=lambda *args: [],
        )


def test_forward_observer_cutover_skips_preexisting_rows(tmp_path: Path):
    frozen = tmp_path / "frozen"
    checkpoints = tmp_path / "checkpoints"
    output = tmp_path / "output"
    frozen.mkdir()
    checkpoints.mkdir()
    (frozen / "P4F-OLD.json").write_text(
        json.dumps(_snapshot(snapshot_id="P4F-OLD", trigger_at="2026-09-06T00:00:00+00:00")),
        encoding="utf-8",
    )
    summary = run(
        frozen_root=frozen,
        checkpoint_root=checkpoints,
        output_root=output,
        observed_at=datetime(2026, 9, 6, 1, 0, tzinfo=UTC),
    )
    assert summary["source_counts"]["pre_cutover_skipped"] == 1
    assert summary["source_counts"]["new_frozen_this_cycle"] == 0
    assert not list((output / "registrations").glob("*.json")) if (output / "registrations").exists() else True


def test_missing_checkpoint_freezes_fail_open_forward_row(tmp_path: Path):
    frozen = tmp_path / "frozen"
    checkpoints = tmp_path / "checkpoints"
    output = tmp_path / "output"
    frozen.mkdir()
    checkpoints.mkdir()
    now = datetime(2026, 9, 6, 1, 0, tzinfo=UTC)

    # First run creates cutover.
    run(frozen_root=frozen, checkpoint_root=checkpoints, output_root=output, observed_at=now)
    row = _snapshot(snapshot_id="P4F-NEW", trigger_at="2026-09-06T01:05:00+00:00")
    (frozen / "P4F-NEW.json").write_text(json.dumps(row), encoding="utf-8")

    summary = run(
        frozen_root=frozen,
        checkpoint_root=checkpoints,
        output_root=output,
        observed_at=datetime(2026, 9, 6, 1, 6, tzinfo=UTC),
    )
    registration = json.loads((output / "registrations" / "P4F-NEW.json").read_text(encoding="utf-8"))
    decision = registration["decision"]
    assert registration["source_status"] == "INSUFFICIENT_EVIDENCE_FAIL_OPEN"
    assert decision["noise_overlay_state"] == "INSUFFICIENT_EVIDENCE"
    assert decision["hard_reject"] is False
    assert registration["hard_reject"] is False
    assert summary["source_counts"]["new_frozen_this_cycle"] == 1
