from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from screener_v33.spot_v4 import canonical_generation_full_replay as canonical
from screener_v33.spot_v4 import incremental_generation_paper_owner_canary as canary


def test_status_is_source_only_bounded_and_policy_neutral():
    status = canary.status_payload()
    assert status["model"] == canary.MODEL
    assert status["production_installed"] is False
    assert status["live_owner"] is False
    assert status["canary_enabled"] is False
    assert status["default_max_canary_symbols"] == 3
    assert status["independent_canonical_fallback_model"] == canonical.MODEL
    assert status["full_replay_fallback_required"] is True
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "max_symbols_changed",
        "telegram_changed",
        "live_order_changed",
    ):
        assert status[key] is False


def test_allowlist_is_explicit_deduplicated_and_hard_capped():
    selection = canary.make_selection(
        ["bomeusdt", "ONGUSDT", "BOMEUSDT", "peopleusdt"],
        max_symbols=3,
    )
    assert selection.enabled_symbols == ("BOMEUSDT", "ONGUSDT", "PEOPLEUSDT")
    assert selection.contains("ongusdt") is True
    assert selection.contains("BTCUSDT") is False

    with pytest.raises(ValueError, match="CANARY_ALLOWLIST_EXCEEDS_LIMIT"):
        canary.make_selection(
            ["AUSDT", "BUSDT", "CUSDT", "DUSDT"],
            max_symbols=3,
        )


def _kwargs(symbol: str = "BOMEUSDT"):
    return {
        "live": SimpleNamespace(),
        "target_root": Path("/tmp/source"),
        "observed_at": "2026-08-21T11:33:41+00:00",
        "cutover": "2026-08-18T00:00:00+00:00",
        "max_candidate_age_minutes": 12.0,
        "acceptance_window_minutes": 180,
        "horizon_hours": 168.0,
        "client": object(),
        "config": {},
        "symbol": symbol,
        "observation": {},
        "lineage_id": "LINEAGE-1",
        "detections": [],
        "frames": {},
        "identity": {},
        "baseline_prior": {
            "generation_id": "BASE",
            "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
            "blocked_at": "2026-08-18T00:00:00+00:00",
            "blockers": [],
        },
        "checkpoint": None,
    }


def test_non_canary_symbol_is_always_independent_canonical_control(monkeypatch):
    called = []

    def fake_canonical(**kwargs):
        called.append(kwargs["symbol"])
        return {
            "result": {"generation_id": "G-CANONICAL"},
            "records": [{"generation_id": "D1"}],
            "counters": {"evaluated_generation_count": 4},
        }

    monkeypatch.setattr(canary.CANONICAL, "replay_symbol", fake_canonical)
    selection = canary.make_selection(["ONGUSDT"])
    result = canary.execute_symbol(selection=selection, **_kwargs("BOMEUSDT"))

    assert called == ["BOMEUSDT"]
    assert result["canary"] is False
    assert result["mode"] == "CANONICAL_FULL_REPLAY_CONTROL"
    assert result["result"]["generation_id"] == "G-CANONICAL"


def test_canary_incremental_fallback_callback_is_independent_canonical(monkeypatch):
    canonical_calls = []

    def fake_canonical(**kwargs):
        canonical_calls.append(kwargs["symbol"])
        return {
            "result": {"generation_id": "G-FULL"},
            "records": [{"generation_id": "D1"}],
            "counters": {},
        }

    def fake_owner_execute_symbol(**kwargs):
        full = kwargs["full_replay"]()
        assert full["result"]["generation_id"] == "G-FULL"
        return SimpleNamespace(
            as_dict=lambda: {
                "mode": "FULL_REPLAY_FALLBACK",
                "fallback_reason": "CHECKPOINT_MISSING",
                "result": full["result"],
                "checkpoint": {},
                "counters": {},
            }
        )

    monkeypatch.setattr(canary.CANONICAL, "replay_symbol", fake_canonical)
    monkeypatch.setattr(canary.OWNER, "execute_symbol", fake_owner_execute_symbol)

    selection = canary.make_selection(["BOMEUSDT"])
    result = canary.execute_symbol(selection=selection, **_kwargs("BOMEUSDT"))

    assert canonical_calls == ["BOMEUSDT"]
    assert result["canary"] is True
    assert result["mode"] == "FULL_REPLAY_FALLBACK"
    assert result["canonical_fallback_model"] == canonical.MODEL


def test_canonical_fallback_source_is_independent_from_phase_d_replay_core():
    source = (
        Path(__file__).resolve().parents[1]
        / "screener_v33"
        / "spot_v4"
        / "canonical_generation_full_replay.py"
    ).read_text(encoding="utf-8")

    assert "incremental_generation_replay" not in source
    assert "replay_incremental_tail" not in source
    assert "find_persistent_acceptance(" in source
    assert "evaluate_generation(" in source
    assert "candidate_is_fresh(" in source
    assert 'event="STRUCTURE_TRIGGER"' in source
    assert 'event="CONTINUATION_ACCEPTANCE"' in source


def test_canary_source_has_no_output_side_effect_calls():
    root = Path(__file__).resolve().parents[1] / "screener_v33" / "spot_v4"
    source = (
        (root / "incremental_generation_paper_owner_canary.py").read_text(encoding="utf-8")
        + "\n"
        + (root / "canonical_generation_full_replay.py").read_text(encoding="utf-8")
    )
    for forbidden in (
        "HARNESS.freeze_feed(",
        "HARNESS.settle_all(",
        "send_stage_events(",
        "create_order(",
        "place_order(",
    ):
        assert forbidden not in source
