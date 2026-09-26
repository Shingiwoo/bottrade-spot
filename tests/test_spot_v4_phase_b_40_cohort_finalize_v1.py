from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_phase_b_40_cohort_finalize_v1.py"
spec = importlib.util.spec_from_file_location("phase_b_finalize_tested", P)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def make_payload():
    rows = []
    for i, symbol in enumerate(MOD.PHASE_A, 1):
        rows.append({
            "phase_b_rank": i,
            "membership": "PHASE_A_FROZEN",
            "symbol": symbol,
            "status": "PASS",
            "observed_days": 998,
            "median_daily_quote_volume_usdt": 1000.0 - i,
        })
    for j in range(30):
        i = 11 + j
        rows.append({
            "phase_b_rank": i,
            "membership": "PHASE_B_ADDITION",
            "full_audit_liquidity_rank": i,
            "symbol": f"T{j:02d}USDT",
            "status": "PASS",
            "observed_days": 998,
            "median_daily_quote_volume_usdt": 500.0 - j,
        })
    symbols = [r["symbol"] for r in rows]
    return {
        "model": "SPOT_V4_PHASE_B_40_COHORT_FREEZE_V1",
        "status": "PASS_PHASE_B_40_COHORT_FROZEN",
        "created_at": "2026-09-26T00:00:00Z",
        "source_policy": "BINANCE_PUBLIC_ARCHIVE_ONLY",
        "current_pairlist_used": False,
        "current_exchangeinfo_used": False,
        "selection_policy": "TEST",
        "prefilter_policy": {"limit": 120},
        "full_audit_policy": {"start": "2024-01-01", "end": "2026-09-24", "days": 998},
        "phase_a_count": 10,
        "phase_b_addition_count": 30,
        "symbols": rows,
        "symbol_digest_sha256": MOD.digest(symbols),
    }


def test_validate_freeze_accepts_exact_contract():
    rows = MOD.validate_freeze(make_payload())
    assert len(rows) == 40


def test_validate_freeze_rejects_current_pairlist():
    p = make_payload()
    p["current_pairlist_used"] = True
    try:
        MOD.validate_freeze(p)
    except RuntimeError as exc:
        assert str(exc) == "CURRENT_PAIRLIST_MUST_BE_FALSE"
    else:
        raise AssertionError("expected RuntimeError")


def test_validate_freeze_rejects_phase_a_mutation():
    p = make_payload()
    p["symbols"][0]["symbol"] = "NOTBTCUSDT"
    p["symbol_digest_sha256"] = MOD.digest([r["symbol"] for r in p["symbols"]])
    try:
        MOD.validate_freeze(p)
    except RuntimeError as exc:
        assert str(exc) == "PHASE_A_PREFIX_INVALID"
    else:
        raise AssertionError("expected RuntimeError")


def test_finalize_writes_total_40_contract():
    out = MOD.finalize(make_payload(), source_git_sha="abc123")
    assert out["model"] == "SPOT_V4_PHASE_B_40_COHORT_V1"
    assert out["status"] == "FROZEN"
    assert out["target_total"] == 40
    assert out["phase_a_frozen_count"] == 10
    assert out["phase_b_addition_count"] == 30
    assert out["current_pairlist_used"] is False
    assert len(out["symbols"]) == 40
