"""Four focused tests: same-response Binance evidence without new HTTP requests."""
import json
from scripts.ops import spot_v4_s8_g1b_real_quota_evidence_v1 as evidence
from scripts.ops import spot_v4_s8_public_market_bs_singleflight_v1 as bs

INFO = {"rateLimits":[
    {"rateLimitType":"REQUEST_WEIGHT","interval":"MINUTE",
     "intervalNum":1,"limit":6000},
    {"rateLimitType":"ORDERS","interval":"SECOND","intervalNum":10,"limit":50},
], "symbols":[{"symbol":"BTCUSDT","status":"TRADING"}]}
HDR = {"X-MBX-USED-WEIGHT-1M":"64","Content-Type":"application/json"}
PKT = b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'


def test_sanitized_same_response_metadata_only():
    event=evidence.compact_evidence(INFO,HDR,200,now=1792740000.0)
    assert event["dynamic_limit_1m"]==6000
    assert event["real_used_weight_1m"]==64
    assert event["same_response_verified"] is True
    assert event["new_market_requests"]==0
    assert event["global_ip_enforcement_live"] is False
    serialized=json.dumps(event)
    assert "BTCUSDT" not in serialized and "symbols" not in serialized


def test_missing_mismatched_or_error_sources_emit_no_observation(capsys):
    for body,header,status in (
        ({},HDR,200),
        (INFO,{},200),
        (INFO,{"X-MBX-USED-WEIGHT-1M":"7000"},200),
        (INFO,HDR,429),
    ):
        assert evidence.compact_evidence(body,header,status) is None
        evidence.emit_passive_evidence(body,header,status)
    lines=capsys.readouterr().err.splitlines()
    assert len(lines)==4
    assert all('"status":"HOLD_REAL_IP_QUOTA_EVIDENCE_UNTRUSTED"' in l for l in lines)
    assert '"reason":"MISSING_RATE_LIMITS"' in lines[0]
    assert '"reason":"USED_WEIGHT_HEADER_INVALID"' in lines[1]
    assert '"reason":"USED_WEIGHT_EXCEEDS_RATE_LIMIT"' in lines[2]
    assert '"reason":"UPSTREAM_NOT_HTTP200"' in lines[3]


def test_real_bs_exchangeinfo_same_packet_with_no_extra_fetch(monkeypatch,capsys):
    requests=[]
    def fake_fetch(req,session,*,on_response):
        requests.append(req["path"])
        on_response(200,HDR)
        return INFO
    class FakeSession:
        def close(self):pass
    monkeypatch.setattr(bs,"fetch_public_json",fake_fetch)
    monkeypatch.setattr(bs,"observe_sender_response",lambda *args:None)
    output=bs.handle_packet(PKT,bs.ExchangeInfoSingleflight(),
                            session_factory=lambda:FakeSession())
    assert output=={"ok":True,"data":INFO}
    assert requests==["/api/v3/exchangeInfo"]
    lines=capsys.readouterr().err
    assert evidence.MODEL in lines
    e=json.loads(lines.split(evidence.MODEL+" ",1)[1])
    assert e["real_used_weight_1m"]==64 and e["dynamic_limit_1m"]==6000


def test_ordinary_klines_does_not_emit_exchangeinfo_evidence(monkeypatch,capsys):
    seen=[]
    def fake_fetch(req,session,*,on_response):
        seen.append(1)
        on_response(200,HDR)
        return [[123,"1","2"]]
    class FakeSession:
        def close(self):pass
    monkeypatch.setattr(bs,"fetch_public_json",fake_fetch)
    monkeypatch.setattr(bs,"observe_sender_response",lambda *args:None)
    p=b'{"method":"GET","path":"/api/v3/klines","params":{"symbol":"BTCUSDT","interval":"15m","limit":"100"}}'
    out=bs.handle_packet(p,bs.ExchangeInfoSingleflight(),
                         session_factory=lambda:FakeSession())
    assert out["ok"] is True and len(seen)==1
    assert evidence.MODEL not in capsys.readouterr().err
