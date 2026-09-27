from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts"/"spot_v4_phase_b_h2_3_guarded_daemon_v1.py"
spec=importlib.util.spec_from_file_location("h23d",SCRIPT)
assert spec and spec.loader
MOD=importlib.util.module_from_spec(spec); spec.loader.exec_module(MOD)


def valid_manifest(symbol: str) -> dict:
    intervals={
        k:{
            "complete_rows":v,
            "incomplete_buckets_skipped":1 if k=="W1" else 0,
        }
        for k,v in MOD.EXPECTED_INTERVAL_ROWS.items()
    }
    return {
        "model":"SPOT_V4_H2_3_NORMALIZE_DERIVE_V1",
        "status":"PASS",
        "symbol":symbol,
        "source_checksum_verified":True,
        "row_count":MOD.EXPECTED_ROWS_1M,
        "first_open_time":MOD.EXPECTED_FIRST_OPEN_MS,
        "last_open_time":MOD.EXPECTED_LAST_OPEN_MS,
        "derived_stats":{"missing_1m_bars":0,"intervals":intervals},
        "normalized_files":[{} for _ in range(33)],
        "derived_files":[{} for _ in range(33*len(MOD.EXPECTED_INTERVAL_ROWS))],
        "ready_mutation":False,
        "paper_mutation":False,
        "telegram_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
    }


def test_daemon_lock_is_exclusive():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"daemon.lock"
        a=MOD.acquire_lock(p)
        assert a is not None
        try:
            assert MOD.acquire_lock(p) is None
        finally:
            a.close()


def test_valid_manifest_contract_passes():
    assert MOD.manifest_reasons(valid_manifest("SUIUSDT"),symbol="SUIUSDT")==[]


def test_manifest_missing_bars_fails_closed():
    x=valid_manifest("SUIUSDT")
    x["derived_stats"]["missing_1m_bars"]=1
    assert "MISSING_1M" in MOD.manifest_reasons(x,symbol="SUIUSDT")


def test_manifest_wrong_week_partial_fails_closed():
    x=valid_manifest("SUIUSDT")
    x["derived_stats"]["intervals"]["W1"]["incomplete_buckets_skipped"]=0
    assert "W1_PARTIAL" in MOD.manifest_reasons(x,symbol="SUIUSDT")


def test_read_valid_manifests_separates_invalid():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        base=root/"market/binance/spot/manifests/h2_3_normalize_derive_v1"
        base.mkdir(parents=True)
        (base/"SUIUSDT.json").write_text(json.dumps(valid_manifest("SUIUSDT")))
        bad=valid_manifest("LINKUSDT"); bad["row_count"]=1
        (base/"LINKUSDT.json").write_text(json.dumps(bad))
        valid,invalid=MOD.read_valid_manifests(root,["SUIUSDT","LINKUSDT","NEARUSDT"])
        assert valid==["SUIUSDT"]
        assert "LINKUSDT" in invalid
        assert "NEARUSDT" not in invalid


def test_phase_b_cohort_digest_contract():
    cohort=json.loads((ROOT/"config"/"spot_v4_phase_b_40_cohort_v1.json").read_text())
    symbols=[x["symbol"] for x in cohort["symbols"]]
    assert len(symbols)==40
    assert MOD.symbols_digest(symbols)==MOD.EXPECTED_COHORT_DIGEST
