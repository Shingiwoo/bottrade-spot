from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import pytest
from screener_v33.spot_v4.macro_m9f_checkpoint_dryrun_v1 import evaluate_m9f_checkpoint_dryrun
from screener_v33.spot_v4.macro_reaction_evidence_v1 import OBSERVATION_SCHEMA
from screener_v33.spot_v4.macro_reaction_scheduler_v1 import CHECKPOINT_OFFSETS_SECONDS,MAX_CHECKPOINT_DELAY_SECONDS

NOW=datetime(2026,10,8,6,5,40,tzinfo=UTC)

def _btc():
    path=Path(__file__).parent/"test_spot_v4_macro_m9f_binance_btc_5m_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_btc_source_fixture",path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sample=m.evaluate(m._live_oi_fallback_raw())
    assert sample["status"]=="SOURCE_READY"
    return sample

def _event(checkpoint):
    release=NOW-timedelta(seconds=CHECKPOINT_OFFSETS_SECONDS[checkpoint]+10)
    # actual observed after release, never in future
    return {
        "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
        "event_state_id":"MES-M9F-CANARY",
        "baseline_id":"MW-CANARY",
        "event_id":"M9F-CANARY",
        "scheduled_at_utc":release.isoformat(),
        "observed_at":(release+timedelta(seconds=2)).isoformat(),
        "actual_status":"OFFICIAL_VERIFIED",
        "lifecycle":"OFFICIAL_ACTUAL",
        "actual_verified":True,
        "actual_source":{"reference":"OFFICIAL_CANARY_FIXTURE"},
    }

def _cross():
    ids={
        "us2y":("US_2Y_TREASURY_YIELD","PERCENT_APY",4.1),
        "us10y":("US_10Y_TREASURY_YIELD","PERCENT_APY",4.4),
        "dxy":("US_DOLLAR_INDEX","INDEX_POINTS",100.5),
        "oil":("WTI_CRUDE_OIL","USD_PER_BARREL",80.5),
    }
    return {k:{
        "schema":OBSERVATION_SCHEMA,"instrument":symbol,
        "unit":unit,"value":val,
        "source":"EXPLICITLY_APPROVED_INTRADAY_TEST_FIXTURE",
        "source_record_id":"REC-"+k,
        "observation_method":"INTRADAY_TICK",
        "source_observed_at":(NOW-timedelta(seconds=28)).isoformat(),
        "retrieved_at":(NOW-timedelta(seconds=15)).isoformat(),
    } for k,(symbol,unit,val) in ids.items()}

def _run(cp="T+5M",**updates):
    kwargs={"checkpoint":cp,"as_of":NOW,
            "btc_5m_source":_btc(),"cross_observations":_cross()}
    kwargs.update(updates)
    return evaluate_m9f_checkpoint_dryrun(_event(cp),**kwargs)


@pytest.mark.parametrize("cp",["T0","T+5M","T+15M","T+1H","T+4H"])
def test_five_checkpoint_causal_canaries_build_only_in_memory(cp):
    d=_run(cp)
    assert d["status"]=="DRYRUN_M3_BUILT_NOT_PUBLISHED",d["blockers"]
    assert d["m3_snapshot_published"] is False
    assert d["pointer_mutation"] is False and d["network_call_count"]==0
    assert d["decision_authority"]==d["ready_effect"]==d["execution_effect"]=="NONE"
    s=d["dryrun_m3_snapshot"]
    assert s["checkpoint"]==cp
    assert s["event_id"]=="M9F-CANARY"
    assert s["btc"]["price"]>0
    assert len(s["source_manifest"])==8
    assert all(s["cross_market"][k]["status"]=="AVAILABLE" for k in ("us2y","us10y","dxy","oil"))


def test_unverified_official_actual_cannot_build():
    event=_event("T+5M")
    event["actual_verified"]=False
    d=evaluate_m9f_checkpoint_dryrun(event,checkpoint="T+5M",as_of=NOW,
                                     btc_5m_source=_btc(),cross_observations=_cross())
    assert d["status"]=="WAIT_OFFICIAL_ACTUAL"
    assert d["dryrun_m3_snapshot"] is None


def test_missing_two_year_yield_blocks_even_with_three_good_sources():
    c=_cross();c.pop("us2y")
    d=_run(cross_observations=c)
    assert d["status"]=="WAIT_SOURCE"
    assert "US2Y_MISSING" in d["blockers"]
    assert d["dryrun_m3_snapshot"] is None


def test_2year_futures_price_cannot_masquerade_as_2year_yield():
    c=_cross();c["us2y"]["instrument"]="US_2Y_TREASURY_FUTURES"
    d=_run(cross_observations=c)
    assert d["status"]=="WAIT_SOURCE"
    assert any("US2Y_INSTRUMENT_OR_UNIT_MISMATCH" in s for s in d["blockers"])


def test_timestamp_older_than_checkpoint_window_is_rejected():
    c=_cross();c["dxy"]["source_observed_at"]=(NOW-timedelta(minutes=25)).isoformat()
    d=_run(cross_observations=c)
    assert d["status"]=="WAIT_SOURCE"
    assert "DXY_MARKET_OBSERVATION_STALE" in d["blockers"]


def test_no_past_checkpoint_price_backfill():
    late=NOW+timedelta(seconds=MAX_CHECKPOINT_DELAY_SECONDS["T+5M"]+20)
    d=_run(as_of=late)
    assert d["status"]=="MISSED_NO_CAUSAL_SNAPSHOT"
    assert d["dryrun_m3_snapshot"] is None


def test_not_due_returns_no_m3():
    event=_event("T+5M")
    event["scheduled_at_utc"]=(NOW+timedelta(minutes=2)).isoformat()
    event["observed_at"]=(NOW-timedelta(seconds=20)).isoformat()
    d=evaluate_m9f_checkpoint_dryrun(event,checkpoint="T+5M",as_of=NOW,
                                     btc_5m_source=_btc(),cross_observations=_cross())
    assert d["status"]=="NOT_DUE"
    assert d["dryrun_m3_snapshot"] is None


def test_btc_quote_from_future_and_btc_forged_source_are_blocked():
    a=_btc();a["symbol"]="ETHUSDT"
    d=_run(btc_5m_source=a)
    assert d["status"]=="WAIT_SOURCE"
    assert d["dryrun_m3_snapshot"] is None


def test_btc_captured_after_checkpoint_is_blocked():
    a=_btc();a["as_of"]=(NOW+timedelta(seconds=2)).isoformat()
    d=_run(btc_5m_source=a)
    assert d["status"]=="WAIT_SOURCE"
    assert d["dryrun_m3_snapshot"] is None


def test_2year_provider_from_future_is_blocked():
    c=_cross();c["us2y"]["source_observed_at"]=(NOW+timedelta(seconds=3)).isoformat()
    d=_run(cross_observations=c)
    assert d["status"]=="WAIT_SOURCE"
    assert d["dryrun_m3_snapshot"] is None


def test_read_only_cli_sanitizes_vendor_prices(tmp_path,monkeypatch,capsys):
    import importlib.util,json,sys
    script=Path(__file__).parents[1]/"scripts/spot_v4_macro_m9f_checkpoint_dryrun_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_dryrun_cli_test",script)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    bundle={
        "event_state":_event("T+5M"),"checkpoint":"T+5M",
        "as_of":NOW.isoformat(),
        "btc_5m_source":_btc(),
        "cross_observations":_cross(),
    }
    path=tmp_path/"read_only_input.json"
    path.write_text(json.dumps(bundle))
    monkeypatch.setattr(sys,"argv",["m9f_dryrun_cli","--input",str(path)])
    assert module.main()==0
    report=json.loads(capsys.readouterr().out)
    assert report["status"]=="DRYRUN_M3_BUILT_NOT_PUBLISHED"
    assert report["dryrun_source_manifest_count"]==8
    assert report["m3_snapshot_published"] is False
    assert report["network_call_count"]==0
    assert "btc_price" not in report and "cross_market" not in report