"""Adversarial read-only shared-IP owner-budget contract: never a pilot permit."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from research.spot_v4_p2a_g1b_ip_weight_budget_v1 import (
    MODEL, OWNER_CATEGORIES, optional_research_abort_reason, parse_bounded_receipt,
    proposed_budget,
)


def sample_receipt():
    base = datetime(2026, 10, 19, 4, 10, 0, tzinfo=timezone.utc)
    stamps = [base + timedelta(seconds=12*i) for i in range(36)]
    vals = [100+i for i in range(36)]
    minute = {}
    for t, val in zip(stamps, vals):
        minute.setdefault(t.strftime("%Y-%m-%dT%H:%M"), []).append(val)
    return {
        "started_at": base.isoformat(),
        "ended_at": (base+timedelta(seconds=432)).isoformat(),
        "actual_duration_seconds": 432.0,
        "exchange_info": {"http_status": 200, "rate_limits": [
            {"rateLimitType": "REQUEST_WEIGHT", "interval": "MINUTE",
             "intervalNum": 1, "limit": 6000}]},
        "time_probes": [
            {"at":t.isoformat(),"status":200,
             "weight":{"x-mbx-used-weight-1m":str(val)}}
            for t,val in zip(stamps,vals)],
        "observed_minute_weight_ranges": {
            minute: {
                "observed_min":min(v),"observed_max":max(v),
                "sample_count":len(v),"observed_delta_including_audit":max(v)-min(v),
            }
            for minute,v in minute.items()
        },
        "observed_peak_used_weight_1m":max(vals),
        "observed_publish_counts":{
            "market_context":2,"p6_final_qualification":2,
        },
        "abort_reason":None,
        "errors":[],
    }


def assert_never_trading(r):
    assert r["model"] == MODEL
    assert r["production_enforcement_installed"] is False
    assert r["g1b_shared_ip_budget_approved"] is False
    assert r["p2a_four_coin_pilot_authorized"] is False
    assert r["decision_authority"]=="NONE"
    assert r["execution_effect"]=="NONE"
    assert r["canonical_ready_mutation"] is False
    assert r["paper_mutation"] is False
    assert r["be_mutation"] is False
    assert r["live_order_change"] is False
    owners=r["owner_budget_draft"]
    assert [row["owner"] for row in owners]==list(OWNER_CATEGORIES)
    assert [row["additional_weight_per_minute"] for row in owners]==[None,None,None,0]


def test_valid_natural_snapshot_never_allocates_observed_capacity():
    x=proposed_budget(sample_receipt())
    assert_never_trading(x)
    assert x["status"]=="HOLD_G1B_UNATTRIBUTED_IP_USAGE"
    e=x["evidence"]
    assert e["exchange_limit_per_minute"]==6000
    assert e["highest_sampled_ip_weight"]==135
    assert e["arithmetic_spare_at_sample"]==5865
    assert e["proposed_soft_stop_weight"]==4200
    assert e["proposed_hard_stop_weight"]==4800
    assert e["proposed_reserved_weight_for_retry"]==600
    assert e["proposed_reserved_weight_for_unseen_burst"]==600
    assert e["proposed_reserved_weight_total"]==1200
    assert e["policy_threshold_status"]=="OFFLINE_HYPOTHESIS_NOT_INSTALLED"


def test_bad_source_rejected_fail_closed():
    original=sample_receipt()
    variants=[]
    for mutation in (
        lambda z:z.update(exchange_info=None),
        lambda z:z["exchange_info"].update(http_status=429),
        lambda z:z["exchange_info"].update(rate_limits=[]),
        lambda z:z["exchange_info"]["rate_limits"][0].update(limit=0),
        lambda z:z.update(actual_duration_seconds=4),
        lambda z:z.update(ended_at=z["started_at"]),
        lambda z:z.update(time_probes=z["time_probes"][:1]),
        lambda z:z["time_probes"][0].update(status=429),
        lambda z:z["time_probes"][0]["weight"].pop("x-mbx-used-weight-1m"),
        lambda z:z["time_probes"][0]["weight"].update({"x-mbx-used-weight-1m":"not-num"}),
        lambda z:z["time_probes"][0]["weight"].update({"x-mbx-used-weight-1m":"6500"}),
        lambda z:z["time_probes"][0].update(at=z["time_probes"][1]["at"]),
        lambda z:z["observed_minute_weight_ranges"]["2026-10-19T04:10"].update(observed_max=555),
        lambda z:z.update(observed_peak_used_weight_1m=999),
        lambda z:z["observed_publish_counts"].update(market_context=1),
        lambda z:z.update(abort_reason="HTTP_429"),
        lambda z:z.update(errors=[{"error_type":"Timeout"}]),
    ):
        v=deepcopy(original); mutation(v); variants.append(v)
    for v in variants:
        r=proposed_budget(v)
        assert_never_trading(r)
        assert r["status"]=="HOLD_G1B_INVALID_MEASUREMENT",r


def test_actual_minute_limit_required_no_inferred_six_thousand():
    a=sample_receipt()
    a["exchange_info"]["rate_limits"][0]["limit"]=3000
    result=proposed_budget(a)
    assert_never_trading(result)
    assert result["evidence"]["exchange_limit_per_minute"]==3000
    assert result["evidence"]["proposed_soft_stop_weight"]==2100
    assert result["evidence"]["proposed_hard_stop_weight"]==2400
    assert result["evidence"]["proposed_reserved_weight_total"]==600


def test_false_claim_two_publications_are_two_full_cycles_rejected_by_contract():
    r=proposed_budget(sample_receipt())
    assert r["evidence"]["natural_packet_count_note"]=="INITIAL_BASELINE_PLUS_AT_LEAST_ONE_NEW_MC_AND_P6"
    assert r["p2a_four_coin_pilot_authorized"] is False


def abort(**overrides):
    kwargs=dict(owner="P2A_OPTIONAL_RESEARCH",used_weight=1200,
                projected_additional_weight=24,header_age_seconds=1,
                exchange_limit=6000,status_code=200)
    kwargs.update(overrides)
    return optional_research_abort_reason(**kwargs)


def test_nominal_safe_reading_is_still_no_pilot_authority():
    assert abort()=="HOLD_P2A_OWNER_ADDITIONAL_BUDGET_ZERO_NO_PILOT_AUTHORITY"
    assert abort(projected_additional_weight=0)=="HOLD_P2A_OWNER_ADDITIONAL_BUDGET_ZERO_NO_PILOT_AUTHORITY"


def test_retries_and_exchange_bans_fail_closed():
    assert abort(status_code=429,retry_after_seconds=60)=="ABORT_RATE_LIMIT_HONOR_RETRY_AFTER"
    assert abort(status_code=418,retry_after_seconds=3600)=="ABORT_IP_BANNED_HONOR_RETRY_AFTER"
    assert abort(status_code=403)=="ABORT_POSSIBLE_WAF"
    assert abort(status_code=503)=="ABORT_HTTP_STATUS_UNKNOWN"


def test_fail_on_stale_or_invalid_header():
    assert abort(header_age_seconds=16)=="ABORT_WEIGHT_HEADER_STALE"
    assert abort(header_age_seconds=-1)=="ABORT_WEIGHT_HEADER_STALE"
    assert abort(header_age_seconds=None)=="ABORT_WEIGHT_HEADER_STALE"
    assert abort(used_weight=None)=="ABORT_WEIGHT_HEADER_MISSING_OR_INVALID"
    assert abort(used_weight=-2)=="ABORT_WEIGHT_HEADER_MISSING_OR_INVALID"
    assert abort(used_weight=True)=="ABORT_WEIGHT_HEADER_MISSING_OR_INVALID"


def test_fail_if_projected_cost_unverified():
    assert abort(projected_additional_weight=None)=="ABORT_REQUEST_WEIGHT_PROJECTION_MISSING"
    assert abort(projected_additional_weight=-1)=="ABORT_REQUEST_WEIGHT_PROJECTION_MISSING"
    assert abort(exchange_limit=None)=="ABORT_RATE_LIMIT_UNVERIFIED"
    assert abort(exchange_limit=0)=="ABORT_RATE_LIMIT_UNVERIFIED"


def test_proposed_soft_and_hard_abort_do_not_authorize_actions():
    assert abort(used_weight=4200)=="ABORT_SOFT_THRESHOLD_PROPOSED"
    assert abort(used_weight=4100,projected_additional_weight=101)=="ABORT_SOFT_THRESHOLD_PROPOSED"
    assert abort(used_weight=4799)=="ABORT_SOFT_THRESHOLD_PROPOSED"
    assert abort(used_weight=4800)=="ABORT_GLOBAL_HARD_THRESHOLD_PROPOSED"
    assert abort(used_weight=6000)=="ABORT_GLOBAL_HARD_THRESHOLD_PROPOSED"


def test_unknown_or_unmetered_owner_is_not_granted_allocation():
    assert abort(owner="RANDOM_NEW_SCANNER")=="ABORT_UNKNOWN_OWNER"
    for owner in OWNER_CATEGORIES[:-1]:
        assert abort(owner=owner)=="HOLD_ORIGINAL_OWNER_UNMETERED_NOT_ADVISORY_CONTROL"


def test_no_network_or_runtime_side_effects_from_module(capsys):
    import inspect
    import research.spot_v4_p2a_g1b_ip_weight_budget_v1 as module
    source=inspect.getsource(module)
    assert "urllib.request" not in source
    assert "requests.get" not in source
    assert "subprocess" not in source
    assert "systemctl" not in source
    r=module.proposed_budget(sample_receipt())
    assert_never_trading(r)
    assert capsys.readouterr().out==""
