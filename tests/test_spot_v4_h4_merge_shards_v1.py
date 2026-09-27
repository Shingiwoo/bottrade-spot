from __future__ import annotations
from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h4_merge_shards_v1.py"
spec=importlib.util.spec_from_file_location("h4merge",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


def test_forbidden_outcome_key_rejected():
    try:
        M.assert_no_forbidden({"entry":{"mae":1.2}})
    except ValueError as exc:
        assert "H4_MERGE_FORBIDDEN_OUTCOME_KEY" in str(exc)
    else:
        raise AssertionError("MAE must be rejected")


def test_cutoff_audit_accepts_equal_or_earlier():
    anchor={
        "decision_at":"2024-01-01T01:00:00Z",
        "market_context":{
            "market_data_as_of":"2024-01-01T01:00:00Z",
            "source_cutoffs":{"5m":"2024-01-01T00:59:59Z"},
            "btc":{"btc_closed_bar_cutoff_at":"2024-01-01T00:59:59Z"},
            "coin_context":{"closed_bar_cutoff_at":"2024-01-01T00:59:59Z"},
        },
        "structure":{"source_cutoffs":{"15m":"2024-01-01T00:59:59Z"}},
    }
    assert M.cutoff_violations(anchor)==0


def test_cutoff_audit_rejects_future():
    anchor={
        "decision_at":"2024-01-01T01:00:00Z",
        "market_context":{
            "market_data_as_of":"2024-01-01T01:00:01Z",
            "source_cutoffs":{},
        },
        "structure":{"source_cutoffs":{}},
    }
    assert M.cutoff_violations(anchor)==1


def test_models_are_phase_a_research_only():
    assert M.MODEL=="SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_V1"
    assert M.PHASE=="PHASE_A_TOP10"

def test_merger_supports_phase_b_constant():
    assert "PHASE_B_TOTAL40" in M.SUPPORTED_PHASES
    assert M.PHASE=="PHASE_A_TOP10"

