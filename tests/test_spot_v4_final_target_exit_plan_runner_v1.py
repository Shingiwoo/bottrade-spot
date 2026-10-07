from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


def _load_runner():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_final_target_exit_plan_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_final_target_exit_plan_v1_runner", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _qualification_state() -> dict:
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.3.0",
        "evaluated_at": now,
        "contexts": [{
            "qualification_id": "FQ-TEST",
            "opportunity_id": "UO-TEST",
            "generation_id": "UG-TEST",
            "generation_seq": 1,
            "symbol": "BTCUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "evaluated_at": now,
            "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
            "qualification_pass": True,
            "candidate_entry_reference": 100.0,
            "candidate_invalidation": {
                "scope": "GENERATION",
                "anchor": {"price": 98.0, "timeframe": "5m"},
            },
            "generation_risk_pct": 2.0,
            "selected_structural_risk_pct": 2.0,
            "invalidation_selection": {
                "policy_id": "LANE_AWARE_STRUCTURAL_INVALIDATION_V1",
                "selected_timeframe": "5m",
            },
            "room_evidence": {"room_pct": 12.0},
        }],
    }


def test_exchange_info_failure_degrades_to_wait_not_runner_failure(tmp_path):
    runner = _load_runner()

    class FailingClient:
        def get_spot_exchange_info(self):
            raise RuntimeError("synthetic exchangeInfo outage")

    runner.BinancePublicClient = FailingClient

    qualification_path = tmp_path / "qualification.json"
    qualification_path.write_text(json.dumps(_qualification_state()), encoding="utf-8")

    state_root = tmp_path / "state"
    state_root.mkdir(parents=True, exist_ok=True)
    activation = (datetime.now(UTC) - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    (state_root / "latest.json").write_text(
        json.dumps({
            "activation_watermark": activation,
            "pre_activation_qualified_keys": [],
            "contexts": [],
        }),
        encoding="utf-8",
    )

    args = SimpleNamespace(
        qualification_state=qualification_path,
        evidence_state=tmp_path / "missing-evidence.json",
        parent_state=tmp_path / "missing-parent.json",
        timing_state=tmp_path / "missing-timing.json",
        state_root=state_root,
        upstream_max_age_min=15.0,
        evidence_max_age_min=15.0,
        dependency_max_age_min=15.0,
    )

    assert runner._run_once(args) == 0

    summary = json.loads((args.state_root / "latest_summary.json").read_text())
    latest = json.loads((args.state_root / "latest.json").read_text())

    assert summary["exchange_info_status"] == "DEGRADED_FAIL_CLOSED"
    assert summary["exchange_info_error_type"] == "RuntimeError"
    assert latest["contexts"][0]["target_exit_status"] == "WAIT_TARGET_EXECUTABILITY_METADATA"
    assert latest["contexts"][0]["target_exit_complete"] is False
    assert latest["ready_mutation"] is False
    assert latest["paper_mutation"] is False
    assert latest["telegram_mutation"] is False
    assert latest["be_mutation"] is False
    assert latest["live_order_change"] is False
