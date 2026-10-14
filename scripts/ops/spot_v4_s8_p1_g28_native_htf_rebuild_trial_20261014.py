"""G2.8 actual 1H/4H/1D native HTF reconstruction; TEST ONLY, NEVER root."""
from datetime import datetime,timezone
import os,re
from typing import Any
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure,HTF_SPECS,MODEL
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest

class RebuildRejected(ValueError): pass

def _at(x:Any):
    if not isinstance(x,str):raise RebuildRejected("TIME_MISSING")
    try: t=datetime.fromisoformat(x.replace("Z","+00:00"))
    except ValueError as e: raise RebuildRejected("TIME_INVALID") from e
    if t.tzinfo is None:raise RebuildRejected("TIME_NAIVE")
    return t.astimezone(timezone.utc)

def rebuild_test_only(*,test_market_client,canonical_market_as_of:str,
                      native_evaluated_at:str,expected_symbol:str,
                      expected_close_1h:str,expected_native_sha256:str,
                      synthetic_test_source:bool=False)->dict:
    if synthetic_test_source is not True or os.geteuid()==0:
        raise RebuildRejected("INDEPENDENT_MARKET_ISSUER_UNAVAILABLE")
    if (not isinstance(expected_symbol,str) or not re.fullmatch(r"[A-Z0-9]{3,20}",expected_symbol)
        or not isinstance(expected_native_sha256,str)
        or not re.fullmatch("[0-9a-f]{64}",expected_native_sha256)):
        raise RebuildRejected("NATIVE_IDENTITY_INVALID")
    asof=_at(canonical_market_as_of)
    evaluated=_at(native_evaluated_at)
    close=_at(expected_close_1h)
    if (not close<=asof<=evaluated or (evaluated-asof).total_seconds()>900
        or (evaluated-close).total_seconds()>7200):
        raise RebuildRejected("NATIVE_CANDLE_NOT_CAUSAL")
    if not callable(getattr(test_market_client,"get_klines",None)):
        raise RebuildRejected("TEST_MARKET_CLIENT_UNAVAILABLE")
    native=build_native_htf_structure(client=test_market_client,
                symbol=expected_symbol,as_of=canonical_market_as_of)
    if (native.get("model")!=MODEL or native.get("status")!="PASS"
        or native.get("complete") is not True
        or native.get("causal_boundary_verified") is not True
        or native.get("decision_authority")!="NONE"
        or native.get("execution_effect")!="NONE"
        or native.get("ready_mutation") is not False
        or native.get("be_mutation") is not False
        or native.get("live_order_change") is not False
        or set(native.get("timeframes",{}))!=set(HTF_SPECS)):
        raise RebuildRejected("NATIVE_HTF_RECONSTRUCTION_NOT_CAUSAL")
    cutoffs=native.get("closed_bar_cutoffs") or {}
    if set(cutoffs)!=set(HTF_SPECS) or _at(cutoffs["1h"])!=close:
        raise RebuildRejected("NATIVE_1H_CLOSE_MISMATCH")
    for tf in HTF_SPECS:
        row=native["timeframes"][tf]
        if (_at(row.get("closed_bar_cutoff"))!=_at(cutoffs[tf])
            or _at(cutoffs[tf])>asof or row.get("status")!="PASS"
            or row.get("causal_boundary_verified") is not True):
            raise RebuildRejected("NATIVE_FRAME_TIMING_MISMATCH")
    if _digest(native)!=expected_native_sha256:
        raise RebuildRejected("NATIVE_PAYLOAD_DIGEST_MISMATCH")
    return {
        "status":"NATIVE_HTF_RECOMPUTED_FROM_SEPARATE_TEST_CLIENT_ONLY",
        "frames":3,"native_sha256":expected_native_sha256,
        "native_1h_close":expected_close_1h,
        "market_issuer_authenticated":False,
        "independent_stage_fact_authenticated":False,
        "root_writer_authorized":False,
        "root_signer_authorized":False,
        "runtime_acceptance_authorized":False,
        "decision_authority":"NONE","execution_effect":"NONE",
    }
