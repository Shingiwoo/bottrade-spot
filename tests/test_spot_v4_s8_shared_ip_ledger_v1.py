"""S8 cross-process original-owner Spot admission, synthetic-only evidence."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import pytest

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_shared_ip_ledger_v1 import (
    SCOPE, SyntheticSharedIPLedger, validated_identity,
)

UIDS={9001:"ORIGINAL_UNIFIED_BS",9002:"SIGNAL_DEV_PAPER"}


def fresh(tmp_path, *, max_caps=(50,30), initial=100, minute=1200):
    root=tmp_path/"ledger"
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    obj=SyntheticSharedIPLedger(root,uid_to_owner=UIDS)
    obj.seed_synthetic(limit=1000,observed_weight=initial,observed_at=minute,
                       owner_caps=dict(zip(("ORIGINAL_UNIFIED_BS","SIGNAL_DEV_PAPER"),max_caps)))
    return obj


def attempt_worker(args):
    root,uid,number=args
    ledger=SyntheticSharedIPLedger(Path(root),uid_to_owner=UIDS)
    try:
        result=ledger.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},
                              peer_uid=uid,now=1201)
        return result
    except MarketOnlyRejected:
        return 0


def test_distinct_trusted_nonroot_uid_mandatory():
    assert validated_identity(UIDS)==UIDS
    for invalid in ({0:"ORIGINAL_UNIFIED_BS",9002:"SIGNAL_DEV_PAPER"},
                    {9001:"ORIGINAL_UNIFIED_BS",9002:"ORIGINAL_UNIFIED_BS"},
                    {9001:"ORIGINAL_UNIFIED_BS"},
                    {9001:"ORIGINAL_UNIFIED_BS",9001.0:"SIGNAL_DEV_PAPER"}):
        with pytest.raises(MarketOnlyRejected):validated_identity(invalid)


def test_synthetic_only_and_no_unknown_identity(tmp_path):
    root=tmp_path/"ledger";root.mkdir(mode=0o700);root.chmod(0o700)
    with pytest.raises(MarketOnlyRejected):
        SyntheticSharedIPLedger(root,scope="REAL_VPS_PUBLIC_IP",uid_to_owner=UIDS)
    g=SyntheticSharedIPLedger(root,uid_to_owner=UIDS)
    with pytest.raises(MarketOnlyRejected,match="explicitly seeded"):
        g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1201)


def test_atomic_multiprocess_reservation_owner_caps(tmp_path):
    g=fresh(tmp_path,max_caps=(50,30))
    jobs=[(str(g.root),9001 if i%2==0 else 9002,i) for i in range(120)]
    with ProcessPoolExecutor(max_workers=8,
                             mp_context=multiprocessing.get_context("fork")) as pool:
        result=list(pool.map(attempt_worker,jobs))
    assert result.count(2)==40
    assert result.count(0)==80
    with pytest.raises(MarketOnlyRejected):
        g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1202)
    data=json.loads((g.root/"quota.json").read_text())
    assert data["owner_reserved"]["ORIGINAL_UNIFIED_BS"]==50
    assert data["owner_reserved"]["SIGNAL_DEV_PAPER"]==30
    assert data["total_reserved"]==80
    assert data["live_request_authorized"] is False


def test_seed_cannot_reset_spend_and_invalid_bootstrap(tmp_path):
    g=fresh(tmp_path)
    with pytest.raises(MarketOnlyRejected):
        g.seed_synthetic(limit=1000,observed_weight=0,observed_at=1200,
            owner_caps={"ORIGINAL_UNIFIED_BS":200,"SIGNAL_DEV_PAPER":200})
    assert g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},
                     peer_uid=9001,now=1201)==2
    with pytest.raises(MarketOnlyRejected):
        g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=0,now=1201)


def test_window_staleness_and_no_auto_rollover(tmp_path):
    g=fresh(tmp_path)
    for clock in (1199,1212,1260):
        with pytest.raises(MarketOnlyRejected):
            g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=clock)


def test_poison_and_invalid_header_are_cross_process_persistent(tmp_path):
    g=fresh(tmp_path)
    g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1201)
    with pytest.raises(MarketOnlyRejected):
        g.observe(429,{"X-MBX-USED-WEIGHT-1M":"102"},now=1202)
    assert g.blocked
    other=SyntheticSharedIPLedger(g.root,uid_to_owner=UIDS)
    assert other.blocked
    with pytest.raises(MarketOnlyRejected):
        other.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9002,now=1203)


def test_trusted_header_reconciliation_preserves_cumulative_budget(tmp_path):
    g=fresh(tmp_path)
    g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1201)
    g.observe(200,{"X-MBX-USED-WEIGHT-1M":"110"},now=1202)
    assert not g.blocked
    state=json.loads((g.root/"quota.json").read_text())
    assert state["total_reserved"]==2 and state["last_header"]==110
    assert g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},
                     peer_uid=9002,now=1203)==2


def test_symlink_and_corrupt_state_rejected(tmp_path):
    g=fresh(tmp_path)
    p=g.root/"quota.json"
    p.write_text("{")
    with pytest.raises(MarketOnlyRejected):
        g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1201)
    p.unlink()
    p.symlink_to(tmp_path/"other")
    with pytest.raises(MarketOnlyRejected):
        g.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=9001,now=1201)


def test_synthetic_ledger_never_authorizes_real_requests(tmp_path,monkeypatch):
    import requests
    from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import handle_untrusted_payload
    g=fresh(tmp_path)
    touched=[]
    monkeypatch.setattr(requests.Session,"get",lambda *args,**kwargs:touched.append(1))
    packet=json.dumps({"method":"GET","path":"/api/v3/klines",
                       "params":{"symbol":"BTCUSDT"}}).encode()
    with requests.Session() as session:
        out=handle_untrusted_payload(packet,session,governor=g,peer_uid=9001)
    assert out=={"ok":False,"reason":"MARKET_ONLY_DENIED"}
    assert not touched
