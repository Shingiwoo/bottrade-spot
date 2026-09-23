from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile


def _sha(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _plan():
    plan = {
        "signal_id": "BSP-test",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "opportunity_id": "UO-test",
        "generation_id": "UG-test",
        "canonical_ready": True,
        "immutable": True,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "lane": None,
        "strategy": None,
        "profile": None,
        "entry_plan": {
            "entry_policy_id": "EP-test",
            "entry_reference": 1.0,
        },
        "invalidation": {
            "structural_price": 0.97,
            "stop_widening": "FORBIDDEN",
        },
        "targets": [
            {
                "level": 1,
                "price": 1.05,
                "return_pct": 5.0,
                "rr": 1.67,
            }
        ],
        "exit_profile": "FULL_TP1_V1",
        "exit_plan": {
            "exit_policy_id": "FULL_TP1_V1",
            "allocations": [{"fraction": 1.0, "target_level": 1}],
            "allocation_sum": 1.0,
            "runner_allowed": False,
            "trailing_allowed": False,
            "forbidden_auto_stop_widening": True,
        },
        "market_context": {
            "context_complete": True,
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {"btc_stress_state": "NEUTRAL"},
            "relative_strength": {
                "relative_strength_1h_state": "OUTPERFORMING",
            },
        },
        "source_provenance": {
            "source_class": "FRESH_ROTATION_ONLY",
            "sources": ["FRESH_ROTATION"],
        },
        "sector_authority": {},
    }
    return plan


def _row(signal_id="BSP-test", ready_at="2026-09-23T00:01:00Z"):
    plan = _plan()
    plan["signal_id"] = signal_id
    return {
        "signal_id": signal_id,
        "symbol": "AAAUSDT",
        "side": "LONG",
        "opportunity_id": "UO-test",
        "generation_id": "UG-test",
        "ready_at": ready_at,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "canonical_ready": True,
        "immutable": True,
        "plan": plan,
        "plan_hash": _sha(plan),
    }


def _feed(rows):
    return {
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode": "CANONICAL_ACTIVE",
        "paper_consumer_connected": False,
        "signals": rows,
    }


def test_baseline_blocks_retroactive(mod):
    now = datetime(2026, 9, 23, 0, 10, tzinfo=UTC)
    old = _row("BSP-old", "2026-09-23T00:00:00Z")
    activation = mod.baseline_activation(_feed([old]), activated_at=now)
    rows = mod.post_activation_rows(
        _feed([old]), activation, already_admitted=set()
    )
    assert rows == []
    assert activation["retroactive_admission"] is False


def test_post_activation_new_ready_only(mod):
    now = datetime(2026, 9, 23, 0, 10, tzinfo=UTC)
    old = _row("BSP-old", "2026-09-23T00:00:00Z")
    new = _row("BSP-new", "2026-09-23T00:11:00Z")
    activation = mod.baseline_activation(_feed([old]), activated_at=now)
    rows = mod.post_activation_rows(
        _feed([old, new]), activation, already_admitted=set()
    )
    assert [row["signal_id"] for row in rows] == ["BSP-new"]


def test_plan_hash_fail_closed(mod):
    row = _row()
    row["plan"]["entry_plan"]["entry_reference"] = 2.0
    ok, failures = mod.validate_ready_row(row)
    assert not ok
    assert "PLAN_HASH_MISMATCH" in failures


def test_paper_signal_uses_canonical_geometry(mod):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    assert signal["entry_reference"] == 1.0
    assert signal["invalid_below"] == 0.97
    assert signal["targets"][0]["price"] == 1.05
    assert signal["targets"][0]["label"] == "TP1"
    assert signal["strategy_id"] is None
    assert signal["lane"] is None
    assert signal["plan_hash"] == row["plan_hash"]


def test_conservative_same_bar_invalid_first(mod):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    fill_bar = {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0,
        "high": 1.01,
        "low": 0.99,
        "close": 1.0,
    }
    signal = mod.apply_bar(signal, fill_bar)
    both_bar = {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0,
        "high": 1.06,
        "low": 0.96,
        "close": 1.02,
    }
    signal = mod.apply_bar(signal, both_bar)
    assert signal["state"] == "INVALID"
    assert signal["highest_tp_hit"] == 0
    assert signal["same_bar_ambiguity"]["resolution"] == "CONSERVATIVE_INVALID_FIRST"
    assert signal["current_price"] == 1.02
    assert round(signal["current_move_pct"], 8) == 2.0


def test_existing_telegram_surface_and_no_generic_route(mod, runner_mod, tmp_path):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    text = runner_mod._dev_text(signal, "BS#900000123")
    assert "🧪 <b>SINYAL DEV BS#900000123</b>" in text
    assert "Entry: <code>1</code>" in text
    assert "Invalid / SL: <code>0.97</code>" in text
    assert "TP1: <code>1.05</code>" in text
    assert "23-09-26 | 07:01 WIB" in text
    assert "Sumber: Unified BS Canonical Plan" in text

    old_legacy = runner_mod.LEGACY_SIGNAL_DEV_ROOT
    try:
        runner_mod.LEGACY_SIGNAL_DEV_ROOT = tmp_path / "no-legacy"
        assert runner_mod._explicit_route(tmp_path / "state") == {}
    finally:
        runner_mod.LEGACY_SIGNAL_DEV_ROOT = old_legacy


def run_all(repo_root: Path):
    module_path = repo_root / "screener_v33" / "spot_v4" / "canonical_signal_dev_paper_v1.py"
    runner_path = repo_root / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"

    spec = importlib.util.spec_from_file_location("canonical_signal_dev_paper_v1_tested", module_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    spec2 = importlib.util.spec_from_file_location("canonical_signal_dev_runner_tested", runner_path)
    assert spec2 and spec2.loader
    runner_mod = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(runner_mod)

    test_baseline_blocks_retroactive(mod)
    test_post_activation_new_ready_only(mod)
    test_plan_hash_fail_closed(mod)
    test_paper_signal_uses_canonical_geometry(mod)
    test_conservative_same_bar_invalid_first(mod)
    with tempfile.TemporaryDirectory() as d:
        test_existing_telegram_surface_and_no_generic_route(mod, runner_mod, Path(d))


if __name__ == "__main__":
    run_all(Path(__file__).resolve().parents[1])
    print("PHASE9_SIGNAL_DEV_TARGETED_TESTS=6/6 PASS")
