from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"scripts"/"spot_v4_h2_2_archive_autocollector_v1.py"
spec=importlib.util.spec_from_file_location("h22_auto_tested",P)
assert spec and spec.loader
MOD=importlib.util.module_from_spec(spec); sys.modules[spec.name]=MOD; spec.loader.exec_module(MOD)


def test_cohort_is_exact_top10_and_phase_b_is_40():
    x=json.loads((ROOT/"config"/"spot_v4_h2_2_anchor_cohort_v1.json").read_text())
    symbols=[r["symbol"] for r in x["symbols"]]
    assert symbols==[
        "BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","BNBUSDT",
        "DOGEUSDT","PEPEUSDT","ADAUSDT","TRXUSDT","AVAXUSDT",
    ]
    assert x["target_total_now"]==10
    assert x["target_total_later"]==40
    assert x["phase_b_40_status"]=="NOT_SELECTED_UNTIL_PHASE_A_ANALYSIS"


def test_receipt_seed_only_accepts_complete_target_end():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        (p/"good.receipt.txt").write_text(
            "SYMBOL=BTCUSDT\nRANGE_END=2026-09-24\nFINAL_STATUS=PASS_H2_2_BTCUSDT_ARCHIVE_COMPLETE\n"
        )
        (p/"wrong_end.receipt.txt").write_text(
            "SYMBOL=ETHUSDT\nRANGE_END=2026-09-23\nFINAL_STATUS=PASS_H2_2_ETHUSDT_ARCHIVE_COMPLETE\n"
        )
        (p/"bad.receipt.txt").write_text(
            "SYMBOL=SOLUSDT\nRANGE_END=2026-09-24\nFINAL_STATUS=FAIL\n"
        )
        x=MOD._seed_completed(
            p,
            cohort_symbols=["BTCUSDT","ETHUSDT","SOLUSDT"],
            target_end="2026-09-24",
        )
        assert set(x)=={"BTCUSDT"}


def test_symbol_hash_is_order_sensitive_and_stable():
    a=MOD._symbols_sha256(["BTCUSDT","ETHUSDT"])
    b=MOD._symbols_sha256(["BTCUSDT","ETHUSDT"])
    c=MOD._symbols_sha256(["ETHUSDT","BTCUSDT"])
    assert a==b
    assert a!=c
    assert len(a)==64


def test_resource_guard_accepts_large_thresholds_only_when_met():
    with tempfile.TemporaryDirectory() as td:
        ok,e=MOD._resource_guard(
            Path(td),
            min_free_gib=0.0,
            max_load1=9999.0,
            min_available_memory_gib=0.0,
        )
        assert ok is True
        assert e["reasons"]==[]


def test_critical_services_contract_is_exact():
    assert MOD.CRITICAL_SERVICES==(
        "spot-v4-a2-incremental-refresh-v1.service",
        "spot-v4-unified-bs-v1.service",
        "spot-v4-canonical-signal-dev-paper-v1.service",
    )


def test_phase_b_cohort_model_and_target_total_are_accepted():
    assert "SPOT_V4_PHASE_B_40_COHORT_V1" in MOD.ALLOWED_COHORT_MODELS
    assert MOD._cohort_target_total({"target_total": 40}) == 40
    assert MOD._cohort_target_total({"target_total_now": 10, "target_total": 40}) == 10

def test_bounded_downloader_progress_is_not_error():
    payload={
        "status":"PASS",
        "counts":{"DOWNLOADED":8,"SKIP_VALID":32,"ERROR":0},
        "planned_files":56,
        "visited_files":40,
        "work_attempted_files":8,
    }
    assert MOD._classify_downloader_result(0,payload)=="IN_PROGRESS_BOUNDED"


def test_downloader_complete_requires_all_planned_files_visited():
    payload={
        "status":"PASS",
        "counts":{"DOWNLOADED":0,"SKIP_VALID":56,"ERROR":0},
        "planned_files":56,
        "visited_files":56,
        "work_attempted_files":0,
    }
    assert MOD._classify_downloader_result(0,payload)=="COMPLETE"


def test_downloader_no_progress_remains_fail_closed():
    payload={
        "status":"PASS",
        "counts":{"DOWNLOADED":0,"SKIP_VALID":32,"ERROR":0},
        "planned_files":56,
        "visited_files":32,
        "work_attempted_files":0,
    }
    assert MOD._classify_downloader_result(0,payload)=="ERROR"


def test_downloader_reported_error_remains_error():
    payload={
        "status":"PARTIAL_ERROR",
        "counts":{"DOWNLOADED":7,"SKIP_VALID":32,"ERROR":1},
        "planned_files":56,
        "visited_files":40,
        "work_attempted_files":8,
    }
    assert MOD._classify_downloader_result(2,payload)=="ERROR"

