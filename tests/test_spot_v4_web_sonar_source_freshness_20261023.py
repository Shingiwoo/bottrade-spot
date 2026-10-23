"""The Sonar API must not call a day-old screenshot fresh."""
from datetime import datetime, timezone, timedelta

import spot_v4_web.app as web

NOW = datetime(2026, 10, 23, 0, 0, tzinfo=timezone.utc)

def test_recent_source_is_fresh():
    result = web._sonar_source_freshness("2026-10-22T23:58:00Z", now=NOW)
    assert result == {"status": "FRESH", "source_age_seconds": 120}

def test_old_source_is_stale():
    result = web._sonar_source_freshness("2026-10-21T22:51:38Z", now=NOW)
    assert result["status"] == "STALE"
    assert result["source_age_seconds"] > 1800

def test_untrusted_timestamp_does_not_claim_fresh():
    for value in (None, "not-a-date", "2026-10-22T23:50:00"):
        assert web._sonar_source_freshness(value, now=NOW)["status"] == "SOURCE_TIME_INVALID"

def test_future_timestamp_is_rejected():
    assert web._sonar_source_freshness(
        "2026-10-23T00:03:00Z", now=NOW)["status"] == "SOURCE_TIME_INVALID"

def test_boundary_ttl_and_small_clock_skew():
    assert web._sonar_source_freshness(
        "2026-10-22T23:30:00Z", now=NOW)["status"] == "FRESH"
    assert web._sonar_source_freshness(
        "2026-10-23T00:01:00Z", now=NOW)["status"] == "FRESH"
    assert web._sonar_source_freshness(
        "2026-10-22T23:29:59Z", now=NOW)["status"] == "STALE"

def test_api_uses_source_clock(monkeypatch):
    monkeypatch.setattr(web, "_sonar_snapshot_cached", lambda: (
        {"rows": [], "counts": {"total": 0}, "schema_version": "1.0",
         "evaluated_at": "2026-10-21T22:51:38Z"}, {}, {}, {}))
    monkeypatch.setattr(web, "_sonar_fast_evidence_public_projection", lambda: {
        "status": "AVAILABLE", "counts": {}, "items": []})
    out = web.sonar_latest()
    assert out["ui"]["status"] == "STALE"
    assert out["ui"]["source_age_seconds"] > 1800
    assert out["ui"]["market_fetch"] is False
