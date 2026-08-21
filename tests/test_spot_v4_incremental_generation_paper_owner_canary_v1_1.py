from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from screener_v33.spot_v4 import canonical_generation_full_replay_v1_1 as canonical
from screener_v33.spot_v4 import incremental_generation_paper_owner_canary_v1_1 as canary
from screener_v33.spot_v4 import incremental_generation_state as state


def _result(tag: str) -> dict:
    return {
        "latest_stage": {"symbol": "TESTUSDT", "state": tag},
        "latest_feed": None,
        "prior_after": {
            "generation_id": tag,
            "state": tag,
            "observed_at": "2026-08-21T11:00:00+00:00",
            "blockers": [],
        },
        "strategy_ready": False,
        "qualified": False,
        "rearm_state": tag,
        "accepted_at": None,
        "generation_id": tag,
        "plan_snapshot_id": None,
    }


def _record(generation_id: str, *, finalizable: bool) -> dict:
    prior = {
        "generation_id": generation_id,
        "state": "WAIT_ACCEPTANCE",
        "observed_at": "2026-08-21T11:00:00+00:00",
        "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
    }
    return {
        "generation_id": generation_id,
        "prior_before": {
            "generation_id": "BASE",
            "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
            "blocked_at": "2026-08-21T10:00:00+00:00",
            "blockers": [],
        },
        "prior_after": prior,
        "latest_stage": {"symbol": "TESTUSDT", "state": "V4_WATCH"},
        "result_after": _result(generation_id),
        "finalizable": finalizable,
    }


def test_non_tail_unresolved_record_is_promoted_to_finalized():
    rows = canonical.normalize_checkpoint_records(
        [
            _record("D1", finalizable=False),
            _record("D2", finalizable=True),
        ]
    )
    assert rows[0]["finalizable"] is True
    assert rows[1]["finalizable"] is True


def test_only_newest_unresolved_record_remains_pending():
    rows = canonical.normalize_checkpoint_records(
        [
            _record("D1", finalizable=False),
            _record("D2", finalizable=False),
        ]
    )
    assert rows[0]["finalizable"] is True
    assert rows[1]["finalizable"] is False


def test_normalized_records_are_accepted_by_checkpoint_contract():
    rows = canonical.normalize_checkpoint_records(
        [
            _record("D1", finalizable=False),
            _record("D2", finalizable=False),
        ]
    )
    identity = state.make_identity(
        symbol="TESTUSDT",
        lineage_id="L1",
        scan_anchor_at="2026-08-21T10:00:00+00:00",
        cutover_at="2026-08-20T00:00:00+00:00",
        previous_terminal_at=None,
    )
    checkpoint = state.checkpoint_from_records(
        identity=identity,
        records=rows,
        baseline_prior={
            "generation_id": "BASE",
            "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
            "blocked_at": "2026-08-21T10:00:00+00:00",
            "blockers": [],
        },
        observed_at="2026-08-21T11:30:00+00:00",
    )
    assert checkpoint["finalized_generation_ids"] == ["D1"]
    assert checkpoint["pending_tail_generation_id"] == "D2"


def test_normalizer_fails_closed_if_historical_record_lacks_projection():
    broken = _record("D1", finalizable=False)
    broken.pop("result_after")
    with pytest.raises(ValueError, match="HISTORICAL_NONFINALIZABLE_RESULT_AFTER_REQUIRED"):
        canonical.normalize_checkpoint_records(
            [broken, _record("D2", finalizable=True)]
        )


def test_v1_1_canary_remains_source_only_and_bounded():
    status = canary.status_payload()
    assert status["production_installed"] is False
    assert status["live_owner"] is False
    assert status["canary_enabled"] is False
    assert status["default_max_canary_symbols"] == 3
    assert status["independent_canonical_fallback_model"] == canonical.MODEL

    selection = canary.make_selection(["BOMEUSDT", "ONGUSDT", "PEOPLEUSDT"])
    assert selection.enabled_symbols == ("BOMEUSDT", "ONGUSDT", "PEOPLEUSDT")

    with pytest.raises(ValueError, match="CANARY_ALLOWLIST_EXCEEDS_LIMIT"):
        canary.make_selection(["AUSDT", "BUSDT", "CUSDT", "DUSDT"])


def test_v1_1_canary_uses_checkpoint_safe_canonical_fallback(monkeypatch):
    calls = []

    def fake_canonical(**kwargs):
        calls.append(kwargs["symbol"])
        return {
            "result": _result("FULL"),
            "records": [_record("D1", finalizable=True)],
            "counters": {},
        }

    def fake_owner(**kwargs):
        full = kwargs["full_replay"]()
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
    monkeypatch.setattr(canary.OWNER, "execute_symbol", fake_owner)

    selection = canary.make_selection(["BOMEUSDT"])
    result = canary.execute_symbol(
        selection=selection,
        live=SimpleNamespace(),
        target_root=Path("/tmp/source"),
        observed_at="2026-08-21T11:30:00+00:00",
        cutover="2026-08-20T00:00:00+00:00",
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=object(),
        config={},
        symbol="BOMEUSDT",
        observation={},
        lineage_id="L1",
        detections=[],
        frames={},
        identity={},
        baseline_prior={
            "generation_id": "BASE",
            "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
            "blocked_at": "2026-08-21T10:00:00+00:00",
            "blockers": [],
        },
        checkpoint=None,
    )

    assert calls == ["BOMEUSDT"]
    assert result["mode"] == "FULL_REPLAY_FALLBACK"
    assert result["fallback_reason"] == "CHECKPOINT_MISSING"
    assert result["canonical_fallback_model"] == canonical.MODEL


def test_v1_1_source_remains_side_effect_free():
    root = Path(__file__).resolve().parents[1] / "screener_v33" / "spot_v4"
    source = (
        (root / "canonical_generation_full_replay_v1_1.py").read_text(encoding="utf-8")
        + "\n"
        + (root / "incremental_generation_paper_owner_canary_v1_1.py").read_text(encoding="utf-8")
    )
    for forbidden in (
        "HARNESS.freeze_feed(",
        "HARNESS.settle_all(",
        "send_stage_events(",
        "create_order(",
        "place_order(",
    ):
        assert forbidden not in source
