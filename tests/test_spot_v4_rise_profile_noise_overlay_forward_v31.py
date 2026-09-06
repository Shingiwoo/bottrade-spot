from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.prod_ready_fact_extractor_v31 import FactExtractionError, build_prod_ready_facts
from scripts.spot_v4_rise_profile_noise_overlay_v31 import run


def _row(open_ms: int, close: float, high: float | None = None, low: float | None = None, step_ms: int = 300_000):
    return [
        open_ms,
        str(close),
        str(high if high is not None else close),
        str(low if low is not None else close),
        str(close),
        "1",
        open_ms + step_ms - 1,
    ]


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


def _checkpoint(**overrides):
    # support_source is deliberately absent: it is lineage provenance only and
    # must not control the market-derived higher-low fact.
    row = {
        "latest_stage": {"generation_id": "SG-TEST"},
        "terminal_projection": {
            "generation_id": "SG-TEST",
            "latest_feed": {"generation_id": "SG-TEST", "ex_ante_features": {}},
        },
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
        if interval == "15m":
            return coin_15m
        assert interval == "5m"
        return coin_5m

    return fetch


def test_extractor_matches_producer_structure_semantics_and_strict_cutoff():
    facts, provenance = build_prod_ready_facts(_snapshot(), _checkpoint(), fetch_klines=_fetch_fixture())
    assert facts["ema5_hold"] > 0
    assert facts["ema15_hold"] > 0
    assert facts["higher_low_5m"] is True
    assert facts["above_ema13_5m"] is True
    assert facts["coin_ret_1h_pct"] < 10.0
    assert provenance["bar_cutoff_contract"] == "CLOSE_TIME_STRICTLY_LT_TRIGGER_AT"
    assert provenance["market_fetch_count"] == 3
    assert provenance["ema5_persistence_source"] == "STRICT_PRE_TRIGGER_BINANCE_5M_PRODUCER_PARITY"
    assert provenance["ema15_persistence_source"] == "STRICT_PRE_TRIGGER_BINANCE_15M_PRODUCER_PARITY"
    assert provenance["higher_low_source"] == "STRICT_PRE_TRIGGER_BINANCE_5M_LAST_TWO_LOWS"
    assert provenance["checkpoint_support_source"] is None
    assert provenance["outcome_read"] is False


def test_higher_low_is_market_derived_not_checkpoint_support_label():
    checkpoint = _checkpoint()
    checkpoint["terminal_projection"]["latest_feed"]["ex_ante_features"] = {
        "support_source": "SOME_OTHER_SUPPORT"
    }
    facts, _ = build_prod_ready_facts(_snapshot(), checkpoint, fetch_klines=_fetch_fixture())
    assert facts["higher_low_5m"] is True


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
    run(frozen_root=frozen, checkpoint_root=checkpoints, output_root=output, observed_at=now)
    (frozen / "P4F-NEW.json").write_text(
        json.dumps(_snapshot(snapshot_id="P4F-NEW", trigger_at="2026-09-06T01:05:00+00:00")),
        encoding="utf-8",
    )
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
