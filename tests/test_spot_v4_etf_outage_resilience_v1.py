"""Resilient Farside source: bounded retries, verifiable health and no fake flows."""
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError

import pytest

from spot_v4_web import etf_flow_radar as etf
from test_spot_v4_etf_ingestor_retry_diagnostics_v1 import ingestor

NOW = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)


def test_http_521_recovered_after_one_retry(tmp_path):
    calls, pauses = [], []
    def writer(root, *, now):
        calls.append(now)
        if len(calls) == 1:
            raise HTTPError(etf.SOURCE_URL, 521, "Origin is down", {}, None)
        return {"status": "ALREADY_PUBLISHED", "as_of_trade_date": "2026-10-20"}
    result, attempts = ingestor._ingest(tmp_path, now=NOW, writer=writer,
                                       sleep=lambda n: pauses.append(n))
    assert attempts == 2 and len(calls) == 2
    assert pauses == [ingestor.RETRY_DELAY_SECONDS]
    assert result["status"] == "ALREADY_PUBLISHED"
    assert ingestor._source_code(HTTPError(etf.SOURCE_URL,521,"ignore",{},None)) == "HTTP_521"


def test_two_521_errors_no_unbounded_retry(tmp_path):
    count = []
    def writer(root, *, now):
        count.append(1)
        raise HTTPError(etf.SOURCE_URL, 521, "Cloudflare", {}, None)
    with pytest.raises(HTTPError):
        ingestor._ingest(tmp_path, now=NOW, writer=writer, sleep=lambda n: None)
    assert len(count) == 2


def test_nontransient_source_error_not_retried(tmp_path):
    count=[]
    def writer(root, *, now):
        count.append(1)
        raise etf.SourceUnavailable("SOURCE_TOTAL_MISMATCH")
    with pytest.raises(etf.SourceUnavailable):
        ingestor._ingest(tmp_path, now=NOW, writer=writer, sleep=lambda n: None)
    assert len(count)==1


def test_health_failure_does_not_replace_immutable_snapshot(tmp_path):
    ingestor._poll_receipt(tmp_path, outcome="SOURCE_UNAVAILABLE", checked_at=NOW,
                           attempts=2, error_code="HTTP_521")
    view=etf.read_flow(tmp_path, now=NOW)
    assert view["status"]=="UNAVAILABLE"
    assert view["source_check"]["status"]=="DEGRADED"
    assert view["source_check"]["error_code"]=="HTTP_521"
    assert view["source_check"]["decision_authority"]=="NONE"
    assert not (tmp_path/"spot_v4_institutional_flow_radar_v1/latest.json").exists()
    assert not (tmp_path/"spot_v4_institutional_flow_radar_v1/evidence").exists()


def test_success_recovers_source_health(tmp_path):
    ingestor._poll_receipt(tmp_path, outcome="SOURCE_UNAVAILABLE", checked_at=NOW,
                           attempts=2, error_code="HTTP_521")
    ingestor._poll_receipt(tmp_path, outcome="SUCCESS", checked_at=NOW+timedelta(minutes=5),
                           attempts=1)
    x=etf.read_source_check(tmp_path,now=NOW+timedelta(minutes=6))
    assert x["status"]=="HEALTHY" and x["error_code"] is None


def test_unknown_if_health_outdated_or_corrupt(tmp_path):
    ingestor._poll_receipt(tmp_path,outcome="SOURCE_UNAVAILABLE",checked_at=NOW,
                           attempts=1,error_code="HTTP_521")
    assert etf.read_source_check(tmp_path,now=NOW+timedelta(days=3))["status"]=="UNKNOWN"
    p=tmp_path/"spot_v4_institutional_flow_radar_v1/last_poll.json"
    p.write_text('{"schema":"malformed"}')
    assert etf.read_source_check(tmp_path,now=NOW)["status"]=="UNKNOWN"


def test_no_symlink_health_write(tmp_path):
    root=tmp_path/"spot_v4_institutional_flow_radar_v1"
    root.mkdir()
    outside=tmp_path/"outside.txt"
    outside.write_text("safe")
    (root/"last_poll.json").symlink_to(outside)
    with pytest.raises(etf.SourceUnavailable):
        ingestor._poll_receipt(tmp_path,outcome="SUCCESS",checked_at=NOW,attempts=1)
    assert outside.read_text()=="safe"
