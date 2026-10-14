"""Small source-safety test. Separately run REAL Binance HTTPS research probe on VPS."""
from datetime import datetime as RealDatetime, timezone
import hashlib
import json
import os
import pytest

from test_spot_v4_stage_v2_g211_closed_binance_kline_integrity_20261014 import (
    raw_pages, ASOF,
)
from test_spot_v4_stage_v2_g211_canonical_plus_two_response_20261014 import (
    exchange_responses,
)
import scripts.ops.spot_v4_s8_p1_g211_market_http_body_observer_20261014 as observer


class _Clock(RealDatetime):
    @classmethod
    def now(cls, tz=None):
        return RealDatetime(2026, 10, 14, 12, 5, 40, tzinfo=timezone.utc)


class _Response:
    status_code=200
    headers={"Content-Type":"application/json; charset=UTF-8"}
    def __init__(self, body):
        self.body=body
        self.closed=False
    def iter_content(self, chunk_size):
        yield self.body[:41]
        yield self.body[41:]
    def close(self):
        self.closed=True


class _Session:
    trust_env=False
    auth=None
    proxies={}
    cookies={}
    cert=None
    headers={"Accept":"application/json"}
    def __init__(self,pages):
        self.pages=pages
        self.requests=[]
        self.responses=[]
    def get(self,url,**options):
        self.requests.append((url,options))
        tf=options["params"]["interval"]
        response=_Response(json.dumps(
            self.pages[tf], separators=(",",":"),
            ensure_ascii=True,allow_nan=False,
        ).encode("ascii"))
        self.responses.append(response)
        return response


def test_live_issuer_evidence_shape_uses_existing_egress_and_native(raw_pages,monkeypatch):
    monkeypatch.setattr(observer,"datetime",_Clock)
    fake=_Session(exchange_responses(raw_pages))
    result=observer.observe_market_body_research_once(
        symbol="TESTUSDT",market_data_as_of=ASOF,session=fake,
    )
    assert result["native_htf_complete"] is True
    assert result["market_issuer_authenticated"] is False
    assert result["protected_prior_ledger_authenticated"] is False
    assert result["root_commit_signed"] is False
    assert result["runtime_acceptance_authorized"] is False
    assert result["decision_authority"]=="NONE"
    assert len(fake.requests)==3
    assert all(response.closed for response in fake.responses)
    for i,tf in enumerate(("1h","4h","1d")):
        request=fake.requests[i][1]
        metadata=result["body_request_evidence"][tf]
        assert request["verify"] is True
        assert request["allow_redirects"] is False
        assert request["stream"] is True
        assert request["params"]["symbol"]=="TESTUSDT"
        assert metadata["decoded_http_body_sha256"]==hashlib.sha256(
            fake.responses[i].body
        ).hexdigest()
        assert metadata["decoded_http_body_bytes"]==len(fake.responses[i].body)
        assert metadata["http_status"]==200
        assert metadata["decoded_http_body_sha256"]==result[
            "parsed_raw_response_descriptors"
        ][tf]["raw_response_sha256"]
    copy=dict(result)
    digest=copy.pop("observation_commitment_sha256")
    assert len(digest)==64
    assert digest==hashlib.sha256(json.dumps(
        copy,sort_keys=True,separators=(",",":"),ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")).hexdigest()


def test_cli_default_refuses_live_request_before_session_creation():
    with pytest.raises(observer.MarketBodyObservationRejected,match="NOT_EXPLICITLY_OPTED_IN"):
        observer.main([])
    assert os.geteuid()!=0


def test_research_observer_refuses_root(monkeypatch):
    monkeypatch.setattr(observer.os,"geteuid",lambda:0)
    with pytest.raises(observer.MarketBodyObservationRejected,match="RESEARCH_OBSERVER_REFUSES_ROOT"):
        observer.observe_market_body_research_once(
            symbol="TESTUSDT",market_data_as_of=ASOF,session=None,
        )


def test_live_observer_rejects_invalid_symbol_without_network(monkeypatch):
    monkeypatch.setattr(observer,"datetime",_Clock)
    with pytest.raises(observer.MarketBodyObservationRejected,match="RESEARCH_SYMBOL_INVALID"):
        observer.observe_market_body_research_once(
            symbol="BTCUSDT;POST",market_data_as_of=ASOF,session=None,
        )
