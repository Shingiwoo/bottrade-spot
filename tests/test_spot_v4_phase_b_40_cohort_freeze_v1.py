from __future__ import annotations

import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_phase_b_40_cohort_freeze_v1.py"
SPEC = importlib.util.spec_from_file_location("phase_b_40", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def test_phase_b_audit_window_is_frozen_998_days():
    assert MOD.START.isoformat() == "2024-01-01"
    assert MOD.END.isoformat() == "2026-09-24"
    assert MOD.EXPECTED_DAYS == 998


def test_phase_a_membership_remains_exactly_frozen():
    assert list(MOD.PHASE_A) == [
        "BTCUSDT",
        "ETHUSDT",
        "SOLUSDT",
        "XRPUSDT",
        "BNBUSDT",
        "DOGEUSDT",
        "PEPEUSDT",
        "ADAUSDT",
        "TRXUSDT",
        "AVAXUSDT",
    ]


def test_asset_type_filter_is_deterministic():
    assert MOD.symbol_allowed("BTCUSDT") is True
    assert MOD.symbol_allowed("ETHUSDT") is True
    assert MOD.symbol_allowed("USDCUSDT") is False
    assert MOD.symbol_allowed("EURUSDT") is False
    assert MOD.symbol_allowed("BTCUPUSDT") is False
    assert MOD.symbol_allowed("ETHDOWNUSDT") is False


def test_timestamp_normalization_matches_binance_archive_boundary_units():
    assert MOD.normalize_epoch_ms(1704067200000) == 1704067200000
    assert MOD.normalize_epoch_ms(1735689600000000) == 1735689600000


def test_required_periods_cover_full_window_boundary():
    assert MOD.REQ_MONTHS[0] == "2024-01"
    assert MOD.REQ_MONTHS[-1] == "2026-08"
    assert len(MOD.REQ_MONTHS) == 32
    assert MOD.REQ_DAYS[0] == "2026-09-01"
    assert MOD.REQ_DAYS[-1] == "2026-09-24"
    assert len(MOD.REQ_DAYS) == 24


def test_digest_is_order_sensitive_and_reproducible():
    a = MOD.symbols_digest(["BTCUSDT", "ETHUSDT"])
    b = MOD.symbols_digest(["BTCUSDT", "ETHUSDT"])
    c = MOD.symbols_digest(["ETHUSDT", "BTCUSDT"])
    assert a == b
    assert a != c
