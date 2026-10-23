"""Five focused offline next-minute probe controls. No actual Binance GET."""
import json
import pytest
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied
from test_spot_v4_s8_real_ip_governor_core_20261023 import (
    gov, example_policy, T, INFO, HEAD, PATH, params,
)


@pytest.fixture
def g(tmp_path):
    root=tmp_path/"ledger"
    root.mkdir(mode=0o700)
    policy=tmp_path/"policy"
    policy.write_text(json.dumps(example_policy()))
    policy.chmod(0o644)
    governor=gov(root,policy)
    governor.bootstrap(INFO,HEAD,now=T)
    return governor,root


def test_next_minute_stays_held_until_actual_same_probe_body_and_header(g):
    gov,root=g
    with pytest.raises(GovernorDenied):
        gov.reserve(PATH,params(),peer_uid=979,request_id="bs-regular-001",now=T+61)
    gov.begin_minute_probe(peer_uid=979,request_id="minute-probe-001",now=T+61)
    with pytest.raises(GovernorDenied):
        gov.reserve(PATH,params(),peer_uid=979,request_id="bs-regular-002",now=T+62)
    gov.complete_minute_probe("minute-probe-001",INFO,
                              {"X-MBX-USED-WEIGHT-1M":"25"},
                              status=200,now=T+62)
    state=json.loads((root/"quota.json").read_text())
    assert state["bootstrap_used"]==25 and state["reserved_total"]==20
    assert state["owner_reserved"]["BS"]==20
    assert state["seen_ids"]==["minute-probe-001"]
    assert gov.reserve(PATH,params(),peer_uid=979,
                       request_id="bs-regular-003",now=T+63)==8


def test_duplicate_probe_persists_across_process_restart(g):
    g1,root=g
    g1.begin_minute_probe(peer_uid=979,request_id="minute-probe-002",now=T+61)
    g2=gov(root,g1.attestation)
    with pytest.raises(GovernorDenied):
        g2.begin_minute_probe(peer_uid=979,request_id="minute-probe-003",now=T+61)
    with pytest.raises(GovernorDenied):
        g2.bootstrap(INFO,HEAD,now=T+61)
    assert json.loads((root/"quota.json").read_text())["rollover_probe"]["request_id"]=="minute-probe-002"


def test_wrong_peer_or_pending_normal_request_not_allowed(g):
    governor,root=g
    for peer in (0,977,978,980,True,"979"):
        with pytest.raises(GovernorDenied):
            governor.begin_minute_probe(peer_uid=peer,request_id="minute-probe-004",now=T+61)
    governor.reserve(PATH,params(),peer_uid=979,request_id="bs-still-inflight",now=T+1)
    with pytest.raises(GovernorDenied):
        governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-005",now=T+61)
    assert "rollover_probe" not in json.loads((root/"quota.json").read_text())


def test_invalid_real_response_permanently_poisoned(g):
    governor,root=g
    governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-006",now=T+61)
    with pytest.raises(Exception):
        governor.complete_minute_probe("minute-probe-006",INFO,{},status=200,now=T+62)
    assert json.loads((root/"quota.json").read_text())["blocked"] is True
    with pytest.raises(GovernorDenied):
        governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-007",now=T+63)


def test_probe_only_current_next_minute_and_rejected_unreconciled_gap(g):
    governor,root=g
    with pytest.raises(GovernorDenied):
        governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-008",now=T+1)
    with pytest.raises(GovernorDenied):
        governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-008",now=T+181)
    governor.begin_minute_probe(peer_uid=979,request_id="minute-probe-008",now=T+61)
    with pytest.raises(GovernorDenied):
        governor.complete_minute_probe("minute-probe-008",INFO,HEAD,status=200,now=T+124)
    assert json.loads((root/"quota.json").read_text())["blocked"] is True
