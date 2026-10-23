"""Offline PAPER real-sender-only observation with untouched market-only contract."""
from email.message import Message
from io import StringIO
import json
from unittest.mock import patch
import pytest

from scripts.ops import spot_v4_s8_paper_public_sender_receipts_v1 as receipts


def test_sanitized_event_from_actual_known_public_sender():
    h=Message()
    h['X-MBX-USED-WEIGHT-1M']='188'
    h['X-MBX-USED-WEIGHT-10S']='4'
    h['X-APIKEY']='PRIVATE'
    url="https://data-api.binance.vision/api/v3/klines?symbol=PRIVATEUSDT&interval=1m"
    e=receipts.compact_event(url,200,h)
    assert e['owner']=='S8_PAPER_MARKET_BROKER'
    assert e['endpoint_class']=='KLINES'
    assert e['used_weight_intervals']=={'1m':188,'10s':4}
    assert e['shared_ip_quota_governor'] is False
    assert 'PRIVATEUSDT' not in json.dumps(e)
    assert 'PRIVATE' not in json.dumps(e)
    assert 'binance.vision' not in json.dumps(e)


def test_rate_limit_headers_not_enforced_or_fabricated():
    h=Message()
    h['X-MBX-USED-WEIGHT-1M']='5201'
    h['Retry-After']='28'
    e=receipts.compact_event("https://data-api.binance.vision/api/v3/ticker/24hr",429,h)
    assert e['http_status']==429 and e['retry_after_seconds']==28
    assert e['used_weight_intervals']=={'1m':5201}
    h.replace_header('Retry-After','secret')
    e=receipts.compact_event("https://data-api.binance.vision/api/v3/ticker/24hr",418,h)
    assert e['retry_after_seconds'] is None
    assert 'secret' not in json.dumps(e)


@pytest.mark.parametrize("url",[
    "https://api.binance.com/api/v3/klines",
    "https://data-api.binance.vision/api/v3/account",
    "http://data-api.binance.vision/api/v3/klines",
    "https://attacker.example/api/v3/klines",
    "https://data-api.binance.vision:444/api/v3/klines",
])
def test_unknown_sources_not_classified(url):
    assert receipts.compact_event(url,200,Message()) is None


def test_existing_public_broker_fetch_response_identity_one_call(monkeypatch):
    session=type('FakeSession',(),{})()
    session.trust_env=False
    session.headers={}
    session.headers.update({'Accept':'application/json'})
    session.auth=None
    session.cert=None
    session.proxies={}
    session.cookies={}
    class Response:
        status_code=200
        headers={'Content-Type':'application/json','X-MBX-USED-WEIGHT-1M':'120'}
        def iter_content(self,chunk_size):
            yield b'{"ok":true}'
        def close(self): pass
    called=[]
    r=Response()
    def get(url,**kwargs):
        called.append((url,kwargs))
        return r
    session.get=get
    err=StringIO()
    with patch.object(receipts.sys,'stderr',err):
        wrapper=receipts.instrument_session(session)
        packet=json.dumps({'method':'GET','path':'/api/v3/klines','params':{'symbol':'BTCUSDT','interval':'1m'}}).encode()
        result=receipts.frozen.handle_untrusted_payload(packet,wrapper)
    assert result=={'ok':True,'data':{'ok':True}}
    assert len(called)==1 and called[0][0]=='https://data-api.binance.vision/api/v3/klines'
    assert called[0][1]['timeout']==(3,8)
    assert called[0][1]['allow_redirects'] is False
    assert called[0][1]['verify'] is True
    e=json.loads(err.getvalue().split(receipts.MODEL+' ',1)[1])
    assert e['used_weight_intervals']=={'1m':120}


def test_429_returns_same_original_market_denial_without_extra_fetch():
    s=type('FakeSession',(),{})()
    s.trust_env=False
    s.headers={}
    s.headers.update({'Accept':'application/json'})
    s.auth=None
    s.cert=None
    s.proxies={}
    s.cookies={}
    called=[]
    class R:
        status_code=429
        headers={'Content-Type':'application/json','Retry-After':'9'}
        def close(self):pass
    response=R()
    def get(url,**kwargs):
        called.append(1)
        return response
    s.get=get
    stderr=StringIO()
    with patch.object(receipts.sys,'stderr',stderr):
        result=receipts.frozen.handle_untrusted_payload(
            json.dumps({'method':'GET','path':'/api/v3/ticker/24hr','params':{}}).encode(),
            receipts.instrument_session(s),
        )
    assert result=={'ok':False,'reason':'MARKET_ONLY_DENIED'}
    assert called==[1]
    assert json.loads(stderr.getvalue().split(receipts.MODEL+' ',1)[1])['http_status']==429


def test_private_or_invalid_market_request_does_not_reach_sender():
    s=type('FakeSession',(),{})()
    s.trust_env=False
    s.headers={}
    s.headers.update({'Accept':'application/json'})
    s.auth=None
    s.cert=None
    s.proxies={}
    s.cookies={}
    called=[]
    s.get=lambda *_a,**_k:called.append(1)
    packet=json.dumps({'method':'POST','path':'/api/v3/order','params':{'signature':'PRIVATE'}}).encode()
    assert receipts.frozen.handle_untrusted_payload(packet,receipts.instrument_session(s))=={'ok':False,'reason':'MARKET_ONLY_DENIED'}
    assert not called


def test_orig_broker_verification_does_not_pass_with_current_main(tmp_path,monkeypatch):
    # Version pin guard proves Git-main synthetic governor cannot be substituted.
    monkeypatch.setattr(receipts.frozen,'__file__',__file__)
    with pytest.raises(RuntimeError,match='PAPER_FROZEN_BROKER_SHA_MISMATCH'):
        receipts.verify_frozen_sources()


def test_emission_can_be_disabled_without_request_change(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_PAPER_SENDER_TELEMETRY','0')
    output=StringIO()
    class R:
        status_code=200
        headers={'X-MBX-USED-WEIGHT-1M':'2'}
    with patch.object(receipts.sys,'stderr',output):
        receipts.observe('https://data-api.binance.vision/api/v3/klines',R())
    assert output.getvalue()==''
