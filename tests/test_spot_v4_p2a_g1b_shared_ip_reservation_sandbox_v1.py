"""Adversarial multiprocess G1B *synthetic* reservation sandbox."""
from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import tempfile

from research.spot_v4_p2a_g1b_ip_weight_budget_v1 import OWNER_CATEGORIES
from research.spot_v4_p2a_g1b_shared_ip_reservation_sandbox_v1 import (
    SandboxLedger, SandboxScenario,
)


def temp_sandbox():
    return tempfile.TemporaryDirectory(prefix="p2a-g1b-sandbox-")


def scenario(**kwargs):
    s=SandboxScenario(
        ip_scope="SYNTHETIC_IP_SCOPE",limit=6000,
        minute_start=1792383000,used_weight_header=2000,
        observed_at=1792383002,evaluated_at=1792383005,
        owner_caps={
            "ORIGINAL_UNIFIED_BS":600,
            "SIGNAL_DEV_PAPER":300,
            "OTHER_SPOT_AND_SHARED_EGRESS":200,
            "P2A_OPTIONAL_RESEARCH":0,
        },
    )
    return replace(s,**kwargs)


def assert_no_live_permission(r):
    assert r["live_request_authorized"] is False
    assert r["production_enforcement_installed"] is False
    assert r["p2a_four_coin_pilot_authorized"] is False
    assert r["decision_authority"]=="NONE"
    assert not any(r[k] for k in ("ready_mutation","paper_mutation","be_mutation","live_order_change"))


def _reserve_worker(root, s, i, owner="ORIGINAL_UNIFIED_BS",weight=5):
    return SandboxLedger(Path(root)).reserve(scenario=s,owner=owner,weight=weight,
                                            request_id=f"sim-{i}")


def test_synthetic_quotas_never_grant_production_permission():
    with temp_sandbox() as path:
        r=_reserve_worker(path,scenario(),1)
        assert r["status"]=="SIMULATED_RESERVED"
        assert_no_live_permission(r)


def test_zero_optional_pilot_owner_remains_blocked():
    with temp_sandbox() as path:
        s=scenario()
        r=_reserve_worker(path,s,1,owner="P2A_OPTIONAL_RESEARCH")
        assert r["reason"]=="DENY_OWNER_ADDITIONAL_CAP_ZERO"
        assert_no_live_permission(r)


def test_duplicate_idempotent_but_identity_collision_blocks():
    with temp_sandbox() as path:
        x=_reserve_worker(path,scenario(),10)
        y=_reserve_worker(path,scenario(),10)
        z=SandboxLedger(Path(path)).reserve(scenario=scenario(),owner="SIGNAL_DEV_PAPER",
                                            weight=5,request_id="sim-10")
        assert x["status"]==y["status"]=="SIMULATED_RESERVED"
        assert x["synthetic_reserved_total"]==y["synthetic_reserved_total"]==5
        assert z["reason"]=="DENY_REQUEST_ID_COLLISION"
        for r in (x,y,z):assert_no_live_permission(r)


def test_concurrent_process_reservations_never_exceed_synthetic_cap():
    with temp_sandbox() as path:
        s=scenario(owner_caps={
            "ORIGINAL_UNIFIED_BS":100,
            "SIGNAL_DEV_PAPER":0,
            "OTHER_SPOT_AND_SHARED_EGRESS":0,
            "P2A_OPTIONAL_RESEARCH":0,
        })
        with ProcessPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(_reserve_worker,
                                  [path]*80,[s]*80,range(80),
                                  ["ORIGINAL_UNIFIED_BS"]*80,[5]*80))
        accepted=[r for r in results if r["status"]=="SIMULATED_RESERVED"]
        assert len(accepted)==20
        assert sum(r["requested_weight"] for r in accepted)==100
        assert all(r["reason"] in ("SIMULATION_ONLY_NOT_NETWORK_AUTHORITY","DENY_OWNER_CAP") for r in results)
        assert all(not r["live_request_authorized"] for r in results)
        saved=json.loads((Path(path)/"reservation.json").read_text())
        assert len(saved["reservations"])==20


def test_fail_closed_synthetic_header_invalid_and_stale():
    base=scenario()
    for changed in (
        dict(synthetic_only=False),
        dict(ip_scope="ACTUAL_PRODUCTION_IP"),
        dict(used_weight_header=-1),
        dict(limit=0),
        dict(minute_start=1792383001),
        dict(observed_at=1792382940),
        dict(evaluated_at=1792383060),
        dict(evaluated_at=1792383020),
        dict(evaluated_at=1792383001),
        dict(owner_caps={"P2A_OPTIONAL_RESEARCH":5}),
        dict(owner_caps={**base.owner_caps,"ORIGINAL_UNIFIED_BS":4201}),
        dict(owner_caps={**base.owner_caps,"SIGNAL_DEV_PAPER":True}),
    ):
        with temp_sandbox() as path:
            r=_reserve_worker(path,replace(base,**changed),1)
            assert r["status"]=="DENY",changed
            assert_no_live_permission(r)


def test_invalid_request_cost_owner_and_id_fail_closed():
    with temp_sandbox() as path:
        l=SandboxLedger(Path(path));s=scenario()
        bad=[
            ("BOGUS",1,"one"),
            ("ORIGINAL_UNIFIED_BS",0,"two"),
            ("ORIGINAL_UNIFIED_BS",True,"three"),
            ("ORIGINAL_UNIFIED_BS",-1,"four"),
            ("ORIGINAL_UNIFIED_BS",5,""),
            ("ORIGINAL_UNIFIED_BS",5,"x"*129),
        ]
        for own,weight,rid in bad:
            r=l.reserve(scenario=s,owner=own,weight=weight,request_id=rid)
            assert r["status"]=="DENY";assert_no_live_permission(r)


def test_synthetic_soft_hard_cutoffs_block():
    s=scenario(used_weight_header=4190)
    with temp_sandbox() as path:
        assert _reserve_worker(path,s,1,weight=10)["reason"]=="DENY_SOFT_IP_LIMIT"
    s=scenario(used_weight_header=4800)
    with temp_sandbox() as path:
        assert _reserve_worker(path,s,1)["reason"]=="DENY_HARD_IP_LIMIT"


def test_corrupt_state_symlink_and_rollover_hold():
    with temp_sandbox() as path:
        l=SandboxLedger(Path(path))
        l.state_path.write_text("broken-json")
        assert _reserve_worker(path,scenario(),1)["reason"]=="DENY_CORRUPT_LEDGER"
        l.state_path.unlink()
        l.state_path.symlink_to(Path(path)/"nonexistent")
        assert _reserve_worker(path,scenario(),1)["reason"]=="DENY_LEDGER_SYMLINK"
        l.state_path.unlink()
        assert _reserve_worker(path,scenario(),1)["status"]=="SIMULATED_RESERVED"
        shifted=scenario(minute_start=1792383060,observed_at=1792383061,evaluated_at=1792383062)
        assert _reserve_worker(path,shifted,2)["reason"]=="DENY_MINUTE_ROLLOVER_UNVERIFIED"
        assert _reserve_worker(path,scenario(limit=3000),2)["reason"]=="DENY_SCENARIO_DRIFT"


def test_sandbox_requires_explicit_temp_directory_and_never_network():
    with tempfile.TemporaryDirectory(prefix="not-p2a-") as path:
        try:
            SandboxLedger(Path(path))
        except ValueError:
            pass
        else:
            raise AssertionError("must reject unprefixed sandbox")
    import inspect
    import research.spot_v4_p2a_g1b_shared_ip_reservation_sandbox_v1 as m
    code=inspect.getsource(m)
    for forbidden in ("urllib.request","requests.get","http.client","socket.socket","systemctl",
                      "BinancePublicClient(", "create_order(", "open_url("):
        assert forbidden not in code
    assert set(OWNER_CATEGORIES)==set(scenario().owner_caps)


def test_file_lock_survives_independent_sequential_processes():
    with temp_sandbox() as path:
        s=scenario()
        with ProcessPoolExecutor(max_workers=2) as p:
            results=list(p.map(_reserve_worker,[path,path],[s,s],[1,2]))
        assert len([x for x in results if x["status"]=="SIMULATED_RESERVED"])==2
        x=_reserve_worker(path,s,3)
        assert x["synthetic_reserved_total"]==15
        assert_no_live_permission(x)


def test_corrupt_overallocated_ledger_is_quarantined():
    with temp_sandbox() as path:
        s=scenario()
        assert _reserve_worker(path,s,1)["status"]=="SIMULATED_RESERVED"
        p=Path(path)/"reservation.json"
        state=json.loads(p.read_text())
        state["reservations"]["fake-overcap"]={"owner":"ORIGINAL_UNIFIED_BS","weight":1200}
        p.write_text(json.dumps(state))
        x=_reserve_worker(path,s,2)
        assert x["reason"]=="DENY_CORRUPT_LEDGER_OWNER_OVER_CAP"
        assert_no_live_permission(x)
