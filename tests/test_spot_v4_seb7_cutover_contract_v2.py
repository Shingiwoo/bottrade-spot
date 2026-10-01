from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _early_fixture():
    return {
        "symbol": "HEMIUSDT",
        "episode_id": "EE-HEMI",
        "external_first_seen_at": "2026-10-01T10:35:09Z",
        "external_last_seen_at": "2026-10-01T11:01:15Z",
        "external_peak_at": "2026-10-01T11:01:15Z",
        "external_runtime_first_ingested_at": "2026-10-01T10:39:25Z",
        "external_runtime_last_ingested_at": "2026-10-01T11:09:32Z",
        "external_event_count": 3,
        "external_sources": ["COINSONAR_V2"],
        "external_event_types": ["MICRO_ACCELERATION"],
        "external_persistence": {
            "persistent": True,
            "multi_hit": True,
            "event_count": 3,
        },
        "external_current_state": {},
        "internal_current_state": {},
        "freshness_state": "FRESH",
        "current_opportunity_id": "UO-HEMI",
        "current_bs_present": True,
        "current_bs_join": {
            "status": "JOINED_CURRENT_OPPORTUNITY",
            "relation": "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY",
            "generation_binding_status": "NO_ACTIVE_GENERATION",
        },
        "current_bs_status": "WAIT_TARGET_EXIT_PLAN",
        "current_blocker": "PHASE5_NOT_ENTRYABLE",
        "current_blockers": ["PHASE5_NOT_ENTRYABLE"],
        "current_plan_available": False,
        "current_ready": False,
    }


def test_seb7_compact_early_row_has_authority_boundary_without_entry_now_field():
    from spot_v4_web.adapter import _early_evidence_compact_row

    row = _early_evidence_compact_row(_early_fixture())

    assert row["attention_only"] is True
    assert "entry_now" not in row
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
    assert row["automatic_promotion"] is False
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["telegram_mutation"] is False
    assert row["be_mutation"] is False
    assert row["live_order_change"] is False


def test_seb7_http_acceptance_allows_absent_entry_now_but_forbids_true():
    script = (
        ROOT / "deploy/seb7_early_evidence_bridge_v1/cutover.sh"
    ).read_text(encoding="utf-8")

    assert 'assert row.get("attention_only") is True' in script
    assert 'assert row.get("entry_now") is not True' in script
    assert 'assert row.get("entry_now") is False' not in script
    assert 'assert row.get("decision_authority") == "NONE"' in script
    assert 'assert row.get("execution_effect") == "NONE"' in script
    assert 'assert row.get("automatic_promotion") is False' in script
    assert 'assert row.get("ready_mutation") is False' in script
    assert 'assert row.get("paper_mutation") is False' in script
    assert 'assert row.get("telegram_mutation") is False' in script
    assert 'assert row.get("be_mutation") is False' in script
    assert 'assert row.get("live_order_change") is False' in script


def test_seb7_cutover_keeps_rollback_and_authority_guards():
    script = (
        ROOT / "deploy/seb7_early_evidence_bridge_v1/cutover.sh"
    ).read_text(encoding="utf-8")

    assert "CORE_RUNTIME_PARITY=" in script
    assert "EARLY_BRIDGE_RUNTIME_ACCEPTANCE=PASS" in script
    assert "FORWARD_ACTIVATION_WATERMARK=" in script
    assert "WEB_RELEASE_PARITY=" in script
    assert "AUTO ROLLBACK" in script
    assert "RESTORED_PRESENTATION=" in script
