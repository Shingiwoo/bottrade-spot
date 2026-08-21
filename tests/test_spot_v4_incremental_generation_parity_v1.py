from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd

from screener_v33.spot_v4 import incremental_generation_state as state

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_incremental_generation_parity_v1.py"

spec = importlib.util.spec_from_file_location("spot_v4_incremental_generation_parity_v1_test_dep", SCRIPT)
assert spec is not None and spec.loader is not None
parity = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = parity
spec.loader.exec_module(parity)

BASE = datetime(2026, 8, 21, 6, 0, tzinfo=UTC)


def test_select_causal_symbols_uses_first_discovery_only_and_respects_earlier_cut():
    observations = {
        "AUSDT": {"first_discovered_at": (BASE - timedelta(minutes=20)).isoformat(), "max_forward_return_pct": 99},
        "BUSDT": {"first_discovered_at": (BASE - timedelta(minutes=10)).isoformat(), "max_forward_return_pct": -1},
        "CUSDT": {"first_discovered_at": (BASE + timedelta(minutes=1)).isoformat(), "max_forward_return_pct": 500},
        "DUSDT": {"first_discovered_at": (BASE - timedelta(hours=10)).isoformat(), "max_forward_return_pct": 500},
    }
    rows = parity.select_causal_symbols(
        observations,
        cutover=BASE - timedelta(hours=12),
        earlier_at=BASE,
        lookback_hours=8,
        max_symbols=10,
    )
    assert [row["symbol"] for row in rows] == ["BUSDT", "AUSDT"]


def test_slice_frames_excludes_rows_after_causal_cut():
    frame = pd.DataFrame(
        {
            "close_time": pd.to_datetime(
                [
                    BASE - timedelta(minutes=10),
                    BASE,
                    BASE + timedelta(minutes=5),
                ],
                utc=True,
            ),
            "close": [1.0, 1.1, 1.2],
        }
    )
    out = parity.slice_frames({"5m": frame}, BASE)
    assert len(out["5m"]) == 2
    assert float(out["5m"].iloc[-1]["close"]) == 1.1


def test_baseline_prior_is_deterministic():
    class Live:
        @staticmethod
        def stable_id(prefix, *parts):
            return prefix + "|" + "|".join(str(item) for item in parts)

    first = parity.baseline_prior("TUTUSDT", BASE, Live)
    second = parity.baseline_prior("TUTUSDT", BASE, Live)
    assert first == second
    assert first["state"] == "BLOCKED_BASELINE_FOR_FRESH_GENERATION"


def test_replay_sequence_restores_terminal_projection_when_no_new_work(tmp_path):
    terminal = {
        "latest_stage": {
            "symbol": "TUTUSDT",
            "state": "V4_BLOCKED_CURRENT_GENERATION",
            "generation_id": "G2",
            "blockers": ["X"],
        },
        "latest_feed": None,
        "prior_after": {
            "generation_id": "G2",
            "state": "V4_BLOCKED_CURRENT_GENERATION",
            "observed_at": BASE.isoformat(),
            "blockers": ["X"],
        },
        "strategy_ready": False,
        "qualified": False,
        "rearm_state": "V4_BLOCKED_CURRENT_GENERATION",
        "accepted_at": BASE.isoformat(),
        "generation_id": "G2",
        "plan_snapshot_id": "PLAN-G2",
    }

    class V1:
        @staticmethod
        def _load_v4_contracts(_target):
            return (object(),)

    class Replay:
        v1 = V1()

    class Live:
        REPLAY = Replay()

    replayed = parity.replay_sequence(
        live=Live(),
        symbol="TUTUSDT",
        observation={},
        lineage_id="L1",
        detections=[],
        frames={},
        config={},
        client=None,
        start_index=0,
        prior=terminal["prior_after"],
        result_seed=terminal,
        target_root=tmp_path,
        acceptance_window_minutes=180,
        horizon_hours=168,
        skipped_count=2,
        pending_rechecked=0,
        new_count=0,
    )
    assert state.compare_parity(terminal, replayed["result"])["parity"] is True
    assert replayed["counters"]["finalized_generation_skipped"] == 2
    assert replayed["counters"]["evaluated_generation_count"] == 0
    assert replayed["counters"]["persistent_acceptance_call_count"] == 0


def test_replay_sequence_treats_qualified_seed_as_terminal(tmp_path):
    terminal = {
        "latest_stage": {"state": "V4_SHADOW_READY", "generation_id": "G2"},
        "latest_feed": {"generation_id": "G2"},
        "prior_after": {"generation_id": "G2", "state": "V4_READY_CANDIDATE_SHADOW", "blockers": []},
        "strategy_ready": True,
        "qualified": True,
        "rearm_state": "V4_READY_CANDIDATE_SHADOW",
        "accepted_at": BASE.isoformat(),
        "generation_id": "G2",
        "plan_snapshot_id": "PLAN-G2",
    }

    class V1:
        @staticmethod
        def _load_v4_contracts(_target):
            return (object(),)

    class Replay:
        v1 = V1()

    class Live:
        REPLAY = Replay()

    replayed = parity.replay_sequence(
        live=Live(),
        symbol="TUTUSDT",
        observation={},
        lineage_id="L1",
        detections=[{"trigger_at": BASE + timedelta(minutes=5)}],
        frames={},
        config={},
        client=None,
        start_index=0,
        prior=terminal["prior_after"],
        result_seed=terminal,
        target_root=tmp_path,
        acceptance_window_minutes=180,
        horizon_hours=168,
        skipped_count=2,
        new_count=1,
    )
    assert state.compare_parity(terminal, replayed["result"])["parity"] is True
    assert replayed["counters"]["evaluated_generation_count"] == 0


def test_phase_b_constants_are_research_only():
    assert parity.MODEL == "SPOT_V4_INCREMENTAL_GENERATION_PARITY_V1"
    assert parity.EXECUTION_EFFECT == "RESEARCH_SHADOW_ONLY"
    assert parity.PARITY_TARGET == 1.0
    assert parity.DEFAULT_MAX_GENERATIONS == 12
