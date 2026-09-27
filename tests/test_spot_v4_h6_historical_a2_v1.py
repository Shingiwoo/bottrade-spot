from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h6_historical_a2_v1.py"
spec=importlib.util.spec_from_file_location("h6",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


class A2Stub:
    MODEL="SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"
    @staticmethod
    def _ceil_minute(v):
        floor=v.replace(second=0,microsecond=0)
        from datetime import timedelta
        return floor if v==floor else floor+timedelta(minutes=1)


def anchor():
    return {
        "model":"HISTORICAL_CAUSAL_ANCHOR",
        "anchor_id":"HCA-1",
        "anchor_sha256":"abc",
        "decision_at":"2024-01-01T00:59:59.999000Z",
        "identity":{
            "opportunity_id":"UO-1","generation_id":"UG-1",
            "symbol":"AAAUSDT","side":"LONG",
        },
        "freeze":{
            "immutable":True,
            "future_source_read":False,
            "outcome_source_read":False,
        },
        "entry_plan":{"candidate_entry_reference":100.0},
        "lane_strategy_profile_research":{
            "lane":"FAST","strategy_id":"BREAKOUT","profile_id":"FAST_EXPLOSIVE",
        },
    }


def test_h4_anchor_maps_to_forward_a2_shape_without_outcome_input():
    x=M._anchor_to_a2(anchor(),A2Stub())
    assert x["entry_reference"]==100.0
    assert x["ready_at"]=="2024-01-01T00:59:59.999000Z"
    assert x["first_full_bar_at"]=="2024-01-01T01:00:00Z"
    assert x["lane"]=="FAST"
    assert x["strategy"]=="BREAKOUT"
    assert x["profile"]=="FAST_EXPLOSIVE"
    assert x["anchor_policy"]=="HISTORICAL_CAUSAL_ENTRY_REFERENCE"


def test_source_anchor_with_prior_future_read_fails_closed():
    a=anchor(); a["freeze"]["future_source_read"]=True
    try:
        M._anchor_to_a2(a,A2Stub())
    except ValueError as exc:
        assert "H6_H4_FUTURE_SOURCE_ALREADY_READ" in str(exc)
    else:
        raise AssertionError("prior future read must fail")


def test_month_keys_cross_year():
    got=M._month_keys(
        datetime(2024,12,31,tzinfo=UTC),
        datetime(2025,1,2,tzinfo=UTC),
    )
    assert got==["2024-12","2025-01"]


def test_h6_has_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"


def test_dataset_append_remains_inside_anchor_loop():
    import ast
    source=P.read_text(encoding="utf-8")
    tree=ast.parse(source)
    parents={}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child]=node
    appends=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Call):
            continue
        f=node.func
        if isinstance(f,ast.Attribute) and f.attr=="append" and isinstance(f.value,ast.Name) and f.value.id=="dataset":
            appends.append(node)
    assert len(appends)==1
    cur=appends[0]
    inside_anchor_loop=False
    while cur in parents:
        cur=parents[cur]
        if isinstance(cur,ast.For) and isinstance(cur.target,ast.Name) and cur.target.id=="anchor":
            inside_anchor_loop=True
            break
    assert inside_anchor_loop is True

def test_supported_phases_include_phase_b():
    assert M.PHASE=="PHASE_A_TOP10"
    assert M.PHASE_B=="PHASE_B_TOTAL40"
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}


def test_phase_b_contract_accepts_real_h4_h5_if_present():
    h4=Path("/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final")
    h5=Path("/mnt/spot/ext/research/spot_v4_h5_phase_b_40_v1")
    if not (h4/"manifest.json").exists() or not (h5/"H5_PHASE_B_CLOSEOUT.json").exists():
        return
    c=M._load_phase_contract(
        phase=M.PHASE_B,
        h4_anchors_path=h4/"historical_causal_anchors.jsonl",
        h4_manifest_path=h4/"manifest.json",
        h5_closeout_path=h5/"H5_PHASE_B_CLOSEOUT.json",
    )
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert c["h4_anchor_count"]==2140
    assert c["h5_audit_count"]==7
    assert c["h5_covered_combo_count"]==9
    assert c["h4_manifest_sha256"]=="3447e4c4994a6b24acdf845c575a0c15a57b488d398937fc129e5f7708503795"
    assert c["h5_closeout_sha256"]=="a12315b43b07a7e28c982e302ae7513f31af81ab68016c3bc0c03c6638aa6020"


def test_phase_b_contract_requires_h5_pass():
    import tempfile,json
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        anchors=root/"historical_causal_anchors.jsonl"
        anchors.write_text("{}\n")
        h4=root/"manifest.json"
        h4.write_text(json.dumps({
            "status":"PASS","phase":"PHASE_B_TOTAL40",
            "historical_causal_anchor_count":1,
            "future_cutoff_violations":0,
            "exact_duplicate_decision_rows":0,
            "checkpoint_chain_verified":True,
            "h5_ready":True,
        }))
        h5=root/"h5.json"
        h5.write_text(json.dumps({
            "status":"LOOKAHEAD_FAIL","phase":"PHASE_B_TOTAL40",
            "h6_gate":"BLOCKED",
        }))
        try:
            M._load_phase_contract(
                phase=M.PHASE_B,
                h4_anchors_path=anchors,
                h4_manifest_path=h4,
                h5_closeout_path=h5,
            )
        except ValueError as exc:
            assert "H6_PHASE_B_H5_CONTRACT_INVALID" in str(exc)
        else:
            raise AssertionError("H6 must fail closed until H5 passes")

def test_historical_provider_month_cache_is_bounded():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p=M.HistoricalOneMinuteProvider(Path(td),max_cache_months=2)
        assert p._load_month("AAAUSDT","2024-01") is None
        assert p._load_month("AAAUSDT","2024-02") is None
        assert p._load_month("AAAUSDT","2024-03") is None
        assert len(p.cache)==2
        assert ("AAAUSDT","2024-01") not in p.cache


def test_historical_provider_rejects_invalid_cache_limit():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        try:
            M.HistoricalOneMinuteProvider(Path(td),max_cache_months=0)
        except ValueError as exc:
            assert "H6_CACHE_LIMIT_INVALID" in str(exc)
        else:
            raise AssertionError("invalid cache limit must fail closed")

def test_manifest_phase_is_dynamic_not_legacy_constant():
    source=P.read_text(encoding="utf-8")
    assert '"phase": phase' in source
    assert source.count('"phase": PHASE,')==0

