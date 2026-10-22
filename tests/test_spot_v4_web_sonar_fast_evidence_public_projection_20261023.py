"""Sanitized Sonar projection uses internal evidence data, never Web passwords."""
from __future__ import annotations
import spot_v4_web.app as web

def test_fast_projection_whitelists_only_public_display_fields(monkeypatch):
    registry = {"items": [
        {"evidence_id": "FAST_ONE", "label": "FAST", "purpose": "observe",
         "technical_health": "STALE", "maturity": "COLLECTING", "sample_count": 11,
         "decisive_count": 3, "mature_count": None, "review_ready": False,
         "promotion_ready": False, "next_action": "WAIT",
         "source_path": "/sensitive/internal/private.json",
         "detail": {"private": "do-not-expose"}, "password": "never"},
        {"evidence_id": "SWING_OTHER", "source_path": "/internal"},
        {"evidence_id": "FAST_TWO", "review_ready": True,
         "promotion_ready": False, "technical_health": "FRESH"},
    ]}
    monkeypatch.setattr(web, "_evidence_snapshot_cached", lambda: registry)
    output = web._sonar_fast_evidence_public_projection()
    assert output["status"] == "AVAILABLE"
    assert output["decision_authority"] == "NONE"
    assert output["counts"] == {"ready_for_review": 1, "total": 2, "stale": 1}
    assert [r["evidence_id"] for r in output["items"]] == ["FAST_ONE", "FAST_TWO"]
    assert not any(field in str(output) for field in ("/sensitive", "do-not-expose", "password"))
    assert output["items"][0]["technical_health"] == "STALE"
    assert output["items"][0]["review_ready"] is False

def test_fast_projection_failure_does_not_break_sonar(monkeypatch):
    def fail(): raise OSError("synthetic unreadable")
    monkeypatch.setattr(web, "_evidence_snapshot_cached", fail)
    result = web._sonar_fast_evidence_public_projection()
    assert result["status"] == "UNAVAILABLE"
    assert result["items"] == []
    assert result["decision_authority"] == "NONE"

def test_fast_projection_is_supplied_as_sonar_server_data(monkeypatch):
    monkeypatch.setattr(web, "_sonar_snapshot_cached",
                        lambda: ({"rows": [], "counts": {"total": 0},
                                  "evaluated_at": "2026-10-22T05:51:00+07:00",
                                  "schema_version": "1.0.0"}, {}, {}, {}))
    monkeypatch.setattr(web, "_sonar_fast_evidence_public_projection",
                        lambda: {"status": "AVAILABLE", "items": [], "counts": {}})
    result = web.sonar_latest()
    assert result["model"] == "SPOT_V4_WEB_SONAR_READ_MODEL_V1"
    assert result["fast_evidence"]["status"] == "AVAILABLE"
    assert result["ui"]["decision_authority"] == "NONE"

def test_research_api_stays_private():
    from spot_v4_web.web_access import private_path
    assert private_path("/api/v2/research/evidence") is True
    assert private_path("/api/v2/sonar") is False
