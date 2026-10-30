from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


def _load_runner():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_canonical_bs_plan_ready_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_canonical_bs_plan_ready_v1_runner", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _fixture_states(tmp_path: Path):
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    opportunity = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": now,
        "opportunities": [{
            "opportunity_id": "UO-X",
            "symbol": "BTCUSDT",
            "side": "LONG",
            "first_seen_at": now,
            "source_class": "PURE_BS_ONLY",
            "sources": ["PURE_BS"],
            "source_count": 1,
        }],
    }
    market = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": now,
        "contexts": [{
            "opportunity_id": "UO-X",
            "market_context_id": "MC-X",
            "symbol": "BTCUSDT",
            "context_complete": True,
            "causal_boundary_verified": True,
            "market_data_as_of": now,
            "observed_at": now,
            "macro_regime": "MIXED",
            "btc": {},
            "usdt_d": {},
            "relative_strength": {},
            "coin_context": {},
            "source_cutoffs": {},
        }],
    }
    qualification = {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": now,
        "contexts": [{
            "qualification_id": "FQ-X",
            "opportunity_id": "UO-X",
            "generation_id": "UG-X",
            "generation_seq": 1,
            "entry_policy_id": "EP-X",
            "market_context_id": "MC-X",
            "symbol": "BTCUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
            "candidate_entry_reference": 100000.0,
            "candidate_invalidation": {"anchor": {"price": 98000.0, "timeframe": "5m"}},
            "generation_risk_pct": 2.0,
            "anti_chase": {"state": "CLEAR"},
            "room_evidence": {"room_pct": 10.0},
            "risk_policy": {"risk_max_pct": 3.0},
            "owner_conflict": {"conflict": False},
            "liquidity": {},
            "reason_codes": ["PASS"],
        }],
    }
    target = {
        "model": "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": now,
        "contexts": [{
            "target_exit_plan_id": "TE-X",
            "qualification_id": "FQ-X",
            "opportunity_id": "UO-X",
            "generation_id": "UG-X",
            "generation_seq": 1,
            "symbol": "BTCUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
            "target_exit_complete": True,
            "target_plan": {
                "entry_reference": 100000.0,
                "structural_invalidation": 98000.0,
                "targets": [
                    {"level": 1, "price": 104000.0},
                    {"level": 2, "price": 108000.0},
                ],
            },
            "exit_plan": {
                "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
                "policy_source": "P5B_CANONICAL_PROMOTION_EXISTING_REFERENCE_POLICY",
                "policy_complete": True,
                "allocations": [
                    {"target_level": 1, "fraction": 0.60},
                    {"target_level": 2, "fraction": 0.20},
                ],
                "target_allocation_sum": 0.80,
                "runner_fraction": 0.20,
                "allocation_sum": 1.0,
                "runner_allowed": True,
                "runner_activation_after_target_level": 2,
                "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
                "trailing_allowed": False,
                "break_even_auto_move_allowed": False,
                "forbidden_auto_stop_widening": True,
            },
        }],
    }
    return (
        _write(tmp_path / "opp.json", opportunity),
        _write(tmp_path / "market.json", market),
        _write(tmp_path / "qualification.json", qualification),
        _write(tmp_path / "target.json", target),
    )


def test_runner_writes_pending_state_without_ready_effect(tmp_path):
    runner = _load_runner()
    opp, market, qualification, target = _fixture_states(tmp_path)
    root = tmp_path / "state"
    args = SimpleNamespace(
        target_exit_state=target,
        qualification_state=qualification,
        market_context_state=market,
        opportunity_state=opp,
        parent_state=tmp_path / "missing-parent.json",
        timing_state=tmp_path / "missing-timing.json",
        state_root=root,
        authority_state=tmp_path / "authority.json",
        consumer_state=tmp_path / "consumer.json",
        upstream_max_age_min=15.0,
        dependency_max_age_min=15.0,
    )

    assert runner._run_once(args) == 0
    first = json.loads((root / "latest.json").read_text())
    assert first["contexts"][0]["plan_status"] == "OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN"

    # Explicitly simulate an already-activated empty state so the same causal
    # fixture can exercise the post-activation pending-plan assembly path.
    first["pre_activation_complete_keys"] = []
    first["contexts"] = []
    (root / "latest.json").write_text(json.dumps(first), encoding="utf-8")

    assert runner._run_once(args) == 0
    summary = json.loads((root / "latest_summary.json").read_text())
    latest = json.loads((root / "latest.json").read_text())

    assert summary["authority_mode"] == "CANONICAL_PENDING"
    assert summary["ready_mutation"] is False
    assert summary["paper_mutation"] is False
    assert summary["telegram_mutation"] is False
    assert summary["be_mutation"] is False
    assert summary["live_order_change"] is False
    assert latest["contexts"][0]["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert latest["contexts"][0]["canonical_ready"] is False
    ready_feed = json.loads((root / "ready_feed.json").read_text())
    assert ready_feed["signal_count"] == 0
    assert ready_feed["paper_consumer_connected"] is False


def test_scheduler_hook_chains_phase8_after_phase7():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
    text = path.read_text(encoding="utf-8")
    assert 'spot_v4_canonical_bs_plan_ready_v1.py' in text
    assert 'state_root = app_root / "research" / "spot_v4_canonical_bs_plan_ready_v1"' in text
    assert 'upstream_status=str(target_exit_sidecar.get("status") or "")' in text
    assert 'CANONICAL_BS_PLAN_READY_SIDECAR=' in text
