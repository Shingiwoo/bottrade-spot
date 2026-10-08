from __future__ import annotations

from datetime import UTC, datetime, timedelta
from copy import deepcopy
import importlib.util
from pathlib import Path
import pytest

from screener_v33.spot_v4.macro_m9f_provider_approval_v1 import (
    MODEL,assess_m9f_provider_approval,evaluate_m9f_authorized_checkpoint_dryrun
)
from screener_v33.spot_v4.macro_reaction_evidence_v1 import INSTRUMENTS

NOW=datetime(2026,10,8,6,5,40,tzinfo=UTC)


def _fixture():
    path=Path(__file__).parent/"test_spot_v4_macro_m9f_checkpoint_dryrun_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_source_entitlement_fixture",path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    event=m._event("T+5M")
    btc=m._btc()
    cross=m._cross()
    for key,obs in cross.items():
        obs["source"]="EXAMPLE_CONTRACT_PROVIDER_"+key
    registry={
        "approved_sources":{
            key:{
                "schema":MODEL,"instrument":INSTRUMENTS[key][0],
                "unit":INSTRUMENTS[key][1],
                "provider_id":"EXAMPLE_CONTRACT_PROVIDER_"+key,
                "license_record_id":"SYNTHETIC_TEST_CONTRACT_"+key,
                "approved_by":"TEST_OPERATOR",
                "approved_at":(NOW-timedelta(days=2)).isoformat(),
                "expires_at":(NOW+timedelta(days=1)).isoformat(),
                "approval_status":"ACTIVE",
                "authorized_use":"AUTOMATED_INTRADAY_INTERNAL",
                "live_market_data":True,
                "max_provider_delay_seconds":90,
            } for key in INSTRUMENTS
        },
    }
    return event,btc,cross,registry


def test_no_registered_providers_never_approve_four_quotes():
    _,_,cross,_=_fixture()
    result=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=None)
    assert result["status"]=="WAIT_PROVIDER_APPROVAL"
    assert result["approved_count"]==0
    assert len(result["reasons"])==4


def test_controlled_entitlement_fixture_passes_input_gate_only():
    _,_,cross,registry=_fixture()
    result=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert result["status"]=="PROVIDER_APPROVED_FOR_DRYRUN"
    assert result["approved_count"]==4
    assert result["m3_snapshot_published"] is False


def test_hypothetical_approved_fixture_allows_only_dryrun():
    event,btc,cross,registry=_fixture()
    d=evaluate_m9f_authorized_checkpoint_dryrun(event,checkpoint="T+5M",as_of=NOW,
        btc_5m_source=btc,cross_observations=cross,provider_registry=registry)
    assert d["status"]=="DRYRUN_M3_BUILT_NOT_PUBLISHED"
    assert d["provider_approval_verified"] is True
    assert d["canonical_pointer_mutation"] is False
    assert d["m3_snapshot_published"] is False
    assert len(d["dryrun_m3_snapshot"]["source_manifest"])==8


def test_no_provider_policy_never_builds_m3():
    event,btc,cross,_=_fixture()
    d=evaluate_m9f_authorized_checkpoint_dryrun(event,checkpoint="T+5M",as_of=NOW,
        btc_5m_source=btc,cross_observations=cross,provider_registry=None)
    assert d["status"]=="WAIT_PROVIDER_APPROVAL"
    assert d["dryrun_m3_snapshot"] is None


@pytest.mark.parametrize("bad_field,bad_value,reason",[
    ("approval_status","EXPIRED","APPROVAL_INACTIVE"),
    ("authorized_use","PERSONAL_DISPLAY","AUTOMATION_USE_NOT_AUTHORIZED"),
    ("live_market_data",False,"INTRADAY_LIVE_ENTITLEMENT_NOT_VERIFIED"),
    ("license_record_id","","SOURCE_ENTITLEMENT_NOT_RECORDED"),
    ("max_provider_delay_seconds",900,"PROVIDER_DELAY_UNSUITABLE"),
    ("approved_by",None,"SOURCE_ENTITLEMENT_NOT_RECORDED"),
])
def test_expired_wrong_use_missing_entitlement_fails_closed(bad_field,bad_value,reason):
    _,_,cross,registry=_fixture()
    registry["approved_sources"]["us2y"][bad_field]=bad_value
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert d["status"]=="WAIT_PROVIDER_APPROVAL"
    assert any(reason in x for x in d["reasons"])


def test_wrong_instrument_is_not_swap_for_us2y():
    _,_,cross,registry=_fixture()
    registry["approved_sources"]["us2y"]["instrument"]="US_2Y_TREASURY_FUTURES_PRICE"
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert "US2Y_APPROVED_INSTRUMENT_MISMATCH" in d["reasons"]


def test_yahoo_source_blocked_even_with_manually_forged_approval():
    _,_,cross,registry=_fixture()
    cross["dxy"]["source"]="YAHOO_FINANCE_QUERY"
    registry["approved_sources"]["dxy"]["provider_id"]="YAHOO_FINANCE_QUERY"
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert "DXY_RESEARCH_OR_UNVERIFIED_PROVIDER_BLOCKED" in d["reasons"]


def test_market_lookahead_invalidates_approval():
    _,_,cross,registry=_fixture()
    cross["oil"]["retrieved_at"]=(NOW+timedelta(seconds=1)).isoformat()
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert "OIL_PROVIDER_DATA_DELAY_OR_LOOKAHEAD" in d["reasons"]


def test_old_market_data_invalidates_approval():
    _,_,cross,registry=_fixture()
    cross["us10y"]["source_observed_at"]=(NOW-timedelta(minutes=6)).isoformat()
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert "US10Y_PROVIDER_DATA_DELAY_OR_LOOKAHEAD" in d["reasons"]


def test_approval_expiration_at_checkpoint_is_expired():
    _,_,cross,registry=_fixture()
    registry["approved_sources"]["us2y"]["expires_at"]=NOW.isoformat()
    d=assess_m9f_provider_approval(at=NOW,cross_observations=cross,provider_registry=registry)
    assert "US2Y_PROVIDER_APPROVAL_EXPIRED_OR_FUTURE" in d["reasons"]


def test_btc_missing_still_blocks_after_hypothetical_approvals():
    event,_,cross,registry=_fixture()
    d=evaluate_m9f_authorized_checkpoint_dryrun(event,checkpoint="T+5M",as_of=NOW,
        btc_5m_source=None,cross_observations=cross,provider_registry=registry)
    assert d["status"]=="WAIT_SOURCE"
    assert d["dryrun_m3_snapshot"] is None



def test_provider_readonly_cli_fails_closed_no_policy(tmp_path,monkeypatch,capsys):
    import json,sys
    script=Path(__file__).parents[1]/"scripts/spot_v4_macro_m9f_provider_approval_probe_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_policy_probe_cli",script)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(sys,"argv",["source_audit","--as-of",NOW.isoformat()])
    assert mod.main()==0
    output=json.loads(capsys.readouterr().out)
    assert output["status"]=="WAIT_PROVIDER_APPROVAL"
    assert output["approved_count"]==0
    assert output["file_mutation"] is False
    assert output["network_call_count"]==0
    assert list(tmp_path.iterdir())==[]


def test_policy_sha_present_only_when_controlled_source_admitted():
    event,btc,cross,registry=_fixture()
    d=evaluate_m9f_authorized_checkpoint_dryrun(
        event,checkpoint="T+5M",as_of=NOW,btc_5m_source=btc,
        cross_observations=cross,provider_registry=registry,
    )
    assert len(d["provider_registry_sha256"])==64
    registry["approved_sources"]["us2y"]["license_record_id"]="ALTERED_TEST_DOCUMENT"
    d2=evaluate_m9f_authorized_checkpoint_dryrun(
        event,checkpoint="T+5M",as_of=NOW,btc_5m_source=btc,
        cross_observations=cross,provider_registry=registry,
    )
    assert d2["provider_registry_sha256"] != d["provider_registry_sha256"]