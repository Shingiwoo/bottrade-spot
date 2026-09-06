from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.prod_ready_fact_extractor_v31 import FactExtractionError, build_prod_ready_facts
from scripts.spot_v4_rise_profile_noise_overlay_v31 import run


def _row(open_ms: int, close: float, high: float | None = None, low: float | None = None, step_ms: int = 300_000):
    return [open_ms, str(close), str(high if high is not None else close), str(low if low is not None else close), str(close), "1", open_ms + step_ms - 1]


def _market_rows(base: float, count: int = 80, step_ms: int = 300_000):
    return [_row(i * step_ms, base * (1.0 + i * 0.001), step_ms=step_ms) for i in range(count)]


def _snapshot(**overrides):
    row = {
        "snapshot_id": "P4F-TEST",
        "signal_id": "V4R1-TEST",
        "generation_id": "SG-TEST",
        "symbol": "TESTUSDT",
        "trigger_at": "1970-01-01T20:00:00+00:00",
        "entry_reference": 110.0,
        "invalid_below": 100.0,
        "valid": True,
    }
    row.update(overrides)
    return row


def _fetch_fixture():
    coin_5m = _market_rows(100.0, step_ms=300_000)
    coin_15m = _market_rows(100.0, step_ms=900_000)
    btc_5m = _market_rows(1000.0, step_ms=300_000)
    trigger_ms = 72_000_000
    coin_5m.append([trigger_ms, "999", "999", "999", "999", "1", trigger_ms + 299_999])
    coin_15m.append([trigger_ms, "999", "999", "999", "999", "1", trigger_ms + 899_999])

    def fetch(symbol, interval, end_ms, limit):
        assert end_ms == trigger_ms
        if symbol == "BTCUSDT":
            assert interval == "5m"
            return btc_5m
        return coin_15m if interval == "15m" else coin_5m

    return fetch


def test_extractor_is_p4f_authoritative_and_strictly_causal():
    facts, provenance = build_prod_ready_facts(_snapshot(), fetch_klines=_fetch_fixture())
    assert facts["ema5_hold"] > 0
    assert facts["ema15_hold"] > 0
    assert facts["higher_low_5m"] is True
    assert facts["above_ema13_5m"] is True
    assert facts["coin_ret_1h_pct"] < 10.0
    assert provenance["generation_identity_source"] == "P4F_IMMUTABLE_GENERATION_ID"
    assert provenance["mutable_checkpoint_dependency"] is False
    assert provenance["bar_cutoff_contract"] == "CLOSE_TIME_STRICTLY_LT_TRIGGER_AT"
    assert provenance["market_fetch_count"] == 3
    assert provenance["higher_low_source"] == "STRICT_PRE_TRIGGER_BINANCE_5M_LAST_TWO_LOWS"
    assert provenance["outcome_read"] is False


def test_missing_generation_identity_is_evidence_error():
    with pytest.raises(FactExtractionError, match="SNAPSHOT_IDENTITY_INCOMPLETE"):
        build_prod_ready_facts(_snapshot(generation_id=None), fetch_klines=_fetch_fixture())


def test_forward_observer_cutover_skips_preexisting_rows(tmp_path: Path):
    frozen = tmp_path / "frozen"
    output = tmp_path / "output"
    frozen.mkdir()
    (frozen / "P4F-OLD.json").write_text(json.dumps(_snapshot(snapshot_id="P4F-OLD", trigger_at="2026-09-06T00:00:00+00:00")), encoding="utf-8")
    summary = run(frozen_root=frozen, output_root=output, observed_at=datetime(2026, 9, 6, 1, 0, tzinfo=UTC))
    assert summary["source_counts"]["pre_cutover_skipped"] == 1
    assert summary["source_counts"]["new_frozen_this_cycle"] == 0


def test_fact_error_freezes_fail_open_forward_row_without_checkpoint(tmp_path: Path):
    frozen = tmp_path / "frozen"
    output = tmp_path / "output"
    frozen.mkdir()
    now = datetime(2026, 9, 6, 1, 0, tzinfo=UTC)
    run(frozen_root=frozen, output_root=output, observed_at=now)
    (frozen / "P4F-NEW.json").write_text(json.dumps(_snapshot(snapshot_id="P4F-NEW", trigger_at="2026-09-06T01:05:00+00:00")), encoding="utf-8")

    def failing_builder(snapshot):
        raise FactExtractionError("MARKET_FETCH_FAILED:TESTUSDT:5m:TimeoutError")

    summary = run(
        frozen_root=frozen,
        output_root=output,
        observed_at=datetime(2026, 9, 6, 1, 6, tzinfo=UTC),
        fact_builder=failing_builder,
    )
    registration = json.loads((output / "registrations" / "P4F-NEW.json").read_text(encoding="utf-8"))
    decision = registration["decision"]
    assert registration["source_status"] == "INSUFFICIENT_EVIDENCE_FAIL_OPEN"
    assert decision["noise_overlay_state"] == "INSUFFICIENT_EVIDENCE"
    assert decision["hard_reject"] is False
    assert registration["hard_reject"] is False
    assert summary["source_counts"]["new_frozen_this_cycle"] == 1
