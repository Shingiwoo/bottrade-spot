"""Offline regression: exact cgroup Web 9443 exception and bounded readiness."""
import io
import json
from pathlib import Path
import pytest
from scripts.ops.spot_v4_s8_g1b_web_cutover_readiness_v1 import readiness

ROOT=Path(__file__).parents[1]
FIREWALL=ROOT/"ops/nftables/spot_v4_s8_g1b_websocket_safe_rest_egress_v1.nft"
WEB=ROOT/"ops/systemd/g1b-maintenance/97-g1b-web-ws-safe-unified-rest-source-20261024.conf"


def test_web_cgroup_rest_denied_for_ipv4_and_ipv6_except_9443():
    txt=FIREWALL.read_text()
    assert 'type cgroupsv2' in txt
    assert txt.count('socket cgroupv2 level 2 @web_rest_service')==4
    assert txt.count('tcp dport != 9443')==2
    assert 'ip daddr != 127.0.0.0/8' in txt
    assert 'ip6 daddr != ::1' in txt
    assert txt.count('udp dport != 53')==2
    assert 'priority -23' in txt


def test_web_client_remains_exclusive_and_firewall_requires_kernel_cgroup():
    txt=WEB.read_text()
    for value in ('NFTSet=cgroup:inet:spot_v4_g1b_web_ws_safe_rest_v1:web_rest_service',
                  'SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds_unified',
                  'CapabilityBoundingSet=~CAP_NET_ADMIN CAP_NET_RAW CAP_BPF CAP_SYS_ADMIN',
                  'ProtectControlGroups=yes','NoNewPrivileges=yes'):
        assert value in txt
    assert 'ExecStart=' not in txt
    assert 'IPAddressDeny=any' not in txt
    source=(ROOT/'spot_v4_web/g1b_spot_rest_sender_telemetry_v1.py').read_text()
    assert 'uds_mode == "governed_uds_unified"' in source


class FakeResponse:
    def __init__(self,data=None,code=200):
        self.status=code
        self._data=data
    def read(self,*args):
        return json.dumps(self._data).encode()
    def __enter__(self):return self
    def __exit__(self,*args):return False


def test_bounded_web_http_startup_and_fresh_ws():
    attempts=[]
    def request(url,timeout):
        attempts.append(url)
        if len(attempts)==1:
            raise TimeoutError()
        if url.endswith('/health'):
            return FakeResponse()
        return FakeResponse({'ui':{'status':'FRESH'},
                             'market_movers':{'freshness':{'connected':True,'stale':False}}})
    pauses=[]
    result=readiness(request=request,pause=pauses.append,attempts=3)
    assert result=={'web_http':True,'websocket_fresh':True,'attempts':2}
    assert pauses==[1.0]


def test_stale_ws_never_passes_or_becomes_fake_fresh():
    def request(url,timeout):
        if url.endswith('/health'):return FakeResponse()
        return FakeResponse({'ui':{'status':'STALE_OR_BOOTSTRAP'},
                             'market_movers':{'freshness':{'connected':True,'stale':True}}})
    result=readiness(request=request,pause=lambda *_:None,attempts=2)
    assert result['web_http'] is True
    assert result['websocket_fresh'] is False
    assert result['attempts']==2


def test_reject_nonlocal_probe_and_unbounded_attempts_before_network():
    def network(*args,**kwargs):pytest.fail('untrusted fetch')
    with pytest.raises(ValueError):
        readiness(base="https://data-api.binance.vision",request=network)
    with pytest.raises(ValueError):
        readiness(attempts=1000,request=network)
