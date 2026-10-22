"""No-network byte/behavior tests for existing Web Spot REST sender attribution."""
from contextlib import redirect_stdout
from email.message import Message
from io import StringIO
from urllib.error import HTTPError
from urllib.request import Request
import json
import pytest

from spot_v4_web.g1b_spot_rest_sender_telemetry_v1 import (
    MODEL, observed_public_urlopen,
)


class Response:
    def __init__(self, status=200, headers=None):
        self.status = status
        self.headers = headers or Message()
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False


def _events(s):
    return [json.loads(x.split(' ',1)[1]) for x in s.getvalue().splitlines() if x.startswith(MODEL+' ')]


def test_success_records_only_endpoint_class_and_numeric_headers(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','1')
    hdr=Message()
    hdr['X-MBX-USED-WEIGHT-1M']='121'
    hdr['X-MBX-USED-WEIGHT-10S']='7'
    hdr['X-Private-Trace']='USER_PRIVATE_VALUE'
    req=Request('https://api.binance.com/api/v3/klines?symbol=SECRETUSDT&interval=15m&limit=60')
    called=[]
    stdout=StringIO()
    def opener(value,*,timeout):
        called.append((value,timeout))
        return Response(200,hdr)
    with redirect_stdout(stdout):
        answer=observed_public_urlopen(req,timeout=5,opener=opener)
    assert isinstance(answer,Response) and len(called)==1
    assert called[0][0] is req and called[0][1]==5
    [e]=_events(stdout)
    assert e['endpoint_class']=='KLINES'
    assert e['http_status']==200
    assert e['used_weight_intervals']=={'1m':121,'10s':7}
    assert e['owner']=='WEB_PRESENTATION'
    assert e['decision_authority']=='NONE' and e['execution_effect']=='NONE'
    assert 'SECRETUSDT' not in stdout.getvalue()
    assert 'USER_PRIVATE_VALUE' not in stdout.getvalue()
    assert 'api.binance.com' not in stdout.getvalue()


def test_rate_limit_429_headers_preserved_and_original_raised(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','1')
    hdr=Message()
    hdr['X-MBX-USED-WEIGHT-1M']='3000'
    hdr['Retry-After']='17'
    req=Request('https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT')
    err=HTTPError(req.full_url,429,'limited',hdr,None)
    stdout=StringIO()
    seen=[]
    def opener(value,*,timeout):
        seen.append(1)
        raise err
    with redirect_stdout(stdout),pytest.raises(HTTPError) as excinfo:
        observed_public_urlopen(req,timeout=3,opener=opener)
    assert excinfo.value is err and seen==[1]
    [event]=_events(stdout)
    assert event['http_status']==429
    assert event['retry_after_seconds']==17
    assert event['used_weight_intervals']=={'1m':3000}
    assert 'BTCUSDT' not in stdout.getvalue()


@pytest.mark.parametrize('status',[403,418])
def test_waf_ban_with_unparseable_retry_after_is_not_fabricated(monkeypatch,status):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','1')
    hdr=Message()
    hdr['Retry-After']='not-a-number'
    req=Request('https://data-api.binance.vision/api/v3/exchangeInfo')
    stdout=StringIO()
    with redirect_stdout(stdout), pytest.raises(HTTPError):
        observed_public_urlopen(req,timeout=8,opener=lambda *_a,**_kw: (_ for _ in ()).throw(
            HTTPError(req.full_url,status,'denied',hdr,None)
        ))
    [event]=_events(stdout)
    assert event['http_status']==status
    assert event['retry_after_seconds'] is None
    assert event['retry_after_present_unparsed'] is True


def test_transport_failure_classified_without_exception_text(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','1')
    req=Request('https://api.binance.com/api/v3/klines?symbol=PRIVATEETHUSDT')
    stdout=StringIO()
    with redirect_stdout(stdout),pytest.raises(TimeoutError,match='PRIVATE_KEY'):
        observed_public_urlopen(req,timeout=3,opener=lambda *_a,**_kw: (_ for _ in ()).throw(
            TimeoutError('PRIVATE_KEY')
        ))
    [e]=_events(stdout)
    assert e['transport_error'] and e['http_status'] is None
    assert 'PRIVATE_KEY' not in stdout.getvalue()
    assert 'PRIVATEETHUSDT' not in stdout.getvalue()


@pytest.mark.parametrize('url',[
    'https://fapi.binance.com/fapi/v1/account',
    'https://api.binance.com/api/v3/account',
    'http://api.binance.com/api/v3/klines',
    'https://attacker.example/api/v3/klines',
    'https://api.binance.com:8443/api/v3/klines',
    'https://api.binance.com/api/v3/klines#fragment',
])
def test_unknown_or_private_public_route_denied_without_opener_call(url):
    calls=[]
    with pytest.raises(ValueError,match='WEB_G1B_PUBLIC_ROUTE_DENIED'):
        observed_public_urlopen(Request(url),timeout=5,opener=lambda *_a,**_kw: calls.append(1))
    assert calls==[]


def test_telemetry_disabled_does_not_change_fetch(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','0')
    stdout=StringIO()
    request=Request('https://api.binance.com/api/v3/klines')
    response=Response()
    with redirect_stdout(stdout):
        assert observed_public_urlopen(request,timeout=2,opener=lambda *_a,**_kw: response) is response
    assert stdout.getvalue()==''


def test_corrupt_weight_headers_discarded_not_written_raw(monkeypatch):
    monkeypatch.setenv('SPOT_V4_G1B_WEB_REST_TELEMETRY','1')
    h=Message();h['X-MBX-USED-WEIGHT-1M']='123abc_API_KEY'
    out=StringIO()
    with redirect_stdout(out):
        observed_public_urlopen(
            Request('https://api.binance.com/api/v3/klines'),
            timeout=1,opener=lambda *_a,**_kw: Response(200,h)
        )
    [ev]=_events(out)
    assert ev['used_weight_intervals']=={}
    assert 'API_KEY' not in out.getvalue()
