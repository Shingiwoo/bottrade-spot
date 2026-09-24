from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_market_mover_forward_evidence_v1.py"
SPEC = importlib.util.spec_from_file_location("market_mover_forward_evidence_tested", SCRIPT)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _opportunity(
    *,
    opportunity_id: str = "UO-1",
    symbol: str = "AAAUSDT",
    observed_at: str = "2026-09-24T00:05:00Z",
    payload: dict | None = None,
) -> dict:
    mover = {
        "market_mover_observational_only": True,
        "market_mover_model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
        "change_1h_pct": 3.5,
        "change_4h_pct": 4.2,
        "change_24h_pct": 6.0,
        "gainer_rank_1h": 8,
        "gainer_rank_4h": 18,
        "gainer_rank_24h": 30,
        "gainer_rank_delta_1h": 14,
        "gainer_rank_delta_4h": 4,
        "gainer_rank_delta_24h": 2,
        "gainer_state_1h": "GAINER_ACCELERATING",
        "gainer_state_4h": "GAINER_STABLE",
        "gainer_state_24h": "GAINER_STABLE",
        "loser_rank_1h": 270,
        "loser_rank_4h": 260,
        "loser_rank_24h": 250,
        "loser_rank_delta_1h": -10,
        "loser_rank_delta_4h": -5,
        "loser_rank_delta_24h": -2,
        "loser_state_1h": "LOSER_OUTSIDE_TOP_N",
        "loser_state_4h": "LOSER_OUTSIDE_TOP_N",
        "loser_state_24h": "LOSER_OUTSIDE_TOP_N",
        "window_alignment": "UP_1H_4H_24H",
    }
    mover.update(payload or {})
    return {
        "opportunity_id": opportunity_id,
        "symbol": symbol,
        "source_provenance": [
            {
                "source": "FRESH_ROTATION",
                "observed_at": observed_at,
                "payload": mover,
            }
        ],
    }


def _opp_state(rows: list[dict]) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.2.0",
        "opportunities": rows,
    }


def _ready(
    signal_id: str,
    *,
    opportunity_id: str = "UO-1",
    generation_id: str = "UG-1",
    ready_at: str = "2026-09-24T00:06:00Z",
    symbol: str = "AAAUSDT",
) -> dict:
    return {
        "signal_id": signal_id,
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "ready_at": ready_at,
        "symbol": symbol,
        "plan_hash": "plan-sha",
    }


def test_classification_is_preoutcome_and_nonexclusive():
    tags = MOD.classify_mover(
        {
            "change_1h_pct": 4.0,
            "change_24h_pct": 7.0,
            "gainer_rank_1h": 4,
            "gainer_state_1h": "NEW_GAINER",
            "gainer_rank_24h": 7,
            "gainer_state_24h": "GAINER_STABLE",
            "window_alignment": "UP_1H_4H_24H",
        }
    )
    assert tags == [
        "EARLY_RANK_ACCELERATION",
        "MATURE_GAINER",
        "WINDOW_ALIGNED_UP",
    ]


def test_loser_recovery_requires_weakening_loser_rank_and_positive_1h():
    tags = MOD.classify_mover(
        {
            "change_1h_pct": 2.0,
            "change_24h_pct": -8.0,
            "loser_rank_24h": 12,
            "loser_rank_delta_24h": -15,
            "window_alignment": "MIXED_1H_4H_24H",
        }
    )
    assert "LOSER_RECOVERY" in tags
    assert "WINDOW_MIXED" in tags


def test_freeze_ignores_non_v2_or_non_observational_sources():
    state = _opp_state(
        [
            _opportunity(),
            {
                "opportunity_id": "UO-2",
                "symbol": "BBBUSDT",
                "source_provenance": [
                    {
                        "source": "FRESH_ROTATION",
                        "observed_at": "2026-09-24T00:05:00Z",
                        "payload": {
                            "market_mover_observational_only": False,
                            "market_mover_model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
                        },
                    }
                ],
            },
        ]
    )
    rows = MOD.freeze_observations(
        state,
        activation_at=datetime(2026, 9, 24, 0, 0, tzinfo=UTC),
    )
    assert [row["opportunity_id"] for row in rows] == ["UO-1"]
    assert rows[0]["classification_frozen_pre_outcome"] is True
    assert rows[0]["selection_uses_outcome"] is False


def test_forward_only_exact_identity_registration_and_outcome(tmp_path: Path):
    state_root = tmp_path / "state"
    signal_dir = tmp_path / "signals"
    signal_dir.mkdir()

    baseline_ready = {"ready_registry": [_ready("BSP-BASE", ready_at="2026-09-23T23:59:00Z")]}

    first = MOD.run(
        opportunity_state=_opp_state([]),
        ready_feed=baseline_ready,
        signal_dir=signal_dir,
        state_root=state_root,
        now=datetime(2026, 9, 24, 0, 0, tzinfo=UTC),
    )
    assert first["registered_ready_count"] == 0

    future_ready = {
        "ready_registry": [
            *_ready_rows(baseline_ready),
            _ready("BSP-FUTURE"),
            _ready(
                "BSP-WRONG-OPP",
                opportunity_id="UO-OTHER",
                generation_id="UG-OTHER",
                symbol="AAAUSDT",
            ),
        ]
    }

    signal = {
        "signal_id": "BSP-FUTURE",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "state": "TARGETS_REACHED",
        "highest_tp_hit": 2,
        "mfe_pct": 8.5,
        "mae_pct": -1.2,
        "fill_at": "2026-09-24T00:07:00Z",
        "first_hit_at": {"TP1": "2026-09-24T00:17:00Z"},
        "invalid_at": None,
    }
    (signal_dir / "BSP-FUTURE.json").write_text(json.dumps(signal), encoding="utf-8")

    result = MOD.run(
        opportunity_state=_opp_state([_opportunity()]),
        ready_feed=future_ready,
        signal_dir=signal_dir,
        state_root=state_root,
        now=datetime(2026, 9, 24, 0, 20, tzinfo=UTC),
    )
    assert result["registered_ready_count"] == 1
    assert result["paper_signal_joined_count"] == 1
    assert result["decisive_count"] == 1
    assert result["category_summary"]["EARLY_RANK_ACCELERATION"]["tp1_first"] == 1
    assert result["category_summary"]["EARLY_RANK_ACCELERATION"]["median_mfe_pct"] == 8.5
    assert result["category_summary"]["EARLY_RANK_ACCELERATION"]["median_time_to_tp1_min"] == 10.0

    registry = json.loads((state_root / "registrations.json").read_text())
    row = registry["registrations"]["BSP-FUTURE"]
    assert row["opportunity_id"] == "UO-1"
    assert row["generation_id"] == "UG-1"
    assert row["symbol_only_join"] is False
    assert row["selection_uses_outcome"] is False
    assert row["outcome"]["outcome"] == "TP1_FIRST"
    assert "BSP-WRONG-OPP" not in registry["registrations"]


def _ready_rows(feed: dict) -> list[dict]:
    return list(feed["ready_registry"])


def test_outcome_invalid_before_tp1_is_sl_first():
    outcome = MOD.outcome_from_signal(
        {
            "highest_tp_hit": 0,
            "invalid_at": "2026-09-24T01:00:00Z",
            "mfe_pct": 0.8,
            "mae_pct": -2.2,
            "first_hit_at": {},
        }
    )
    assert outcome["outcome"] == "SL_FIRST"
    assert outcome["decisive"] is True
