"""Bounded tests of true multiple-inflight Binance IP-weight receipts.

No network; focus on the high-concurrency BS 1m counter safety invariant.
"""
import json
import pytest
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied
from test_spot_v4_s8_real_ip_governor_core_20261023 import (
    gov, example_policy, INFO, HEAD, PATH, T, params,
)


@pytest.fixture
def governor(tmp_path):
    root=tmp_path/"ledger";root.mkdir(mode=0o700)
    policy=tmp_path/"policy.json";policy.write_text(json.dumps(example_policy()));policy.chmod(0o644)
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    return g,root


def test_parallel_headers_may_arrive_out_of_order_without_deducting_quota(governor):
    g,root=governor
    assert g.reserve(PATH,params(),peer_uid=979,request_id="bs-parallel-001",now=T+1)==8
    assert g.reserve(PATH,params(),peer_uid=978,request_id="paper-parallel-002",now=T+1)==8
    g.observe("paper-parallel-002",200,{"X-MBX-USED-WEIGHT-1M":"56"},now=T+2)
    # Binance GET A may arrive later despite having an older used-weight
    # snapshot. It was reserved BEFORE B and neither owner gets new credit.
    g.observe("bs-parallel-001",200,{"X-MBX-USED-WEIGHT-1M":"48"},now=T+3)
    state=json.loads((root/"quota.json").read_text())
    assert state["used"]==56
    assert state["reserved_total"]==16
    assert state["inflight"]=={} and state["blocked"] is False


def test_unapproved_request_and_error_still_fail_closed(governor):
    g,root=governor
    g.reserve(PATH,params(),peer_uid=979,request_id="bs-parallel-003",now=T+1)
    with pytest.raises(GovernorDenied):
        g.observe("bs-parallel-003",429,{"Retry-After":"120"},now=T+2)
    state=json.loads((root/"quota.json").read_text())
    assert state["blocked"] is True and state["reserved_total"]==8
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=978,request_id="paper-parallel-004",now=T+3)
