from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path

from screener_v33.spot_v4.macro_automation_v1 import AutomationConfig, automation_tick
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline, publish_baseline
from screener_v33.spot_v4.macro_event_dispatcher_v1 import (
    JOB_TYPE,
    automation_event_tick,
    poll_official_actual,
    schedule_m2_event_jobs,
)

REPO = Path(__file__).resolve().parents[1]
WEEK = "2026-10-05/2026-10-11"
DUE = datetime(2026, 10, 6, 12, 30, tzinfo=UTC)


def _m9c_fixture():
    path = REPO / "tests" / "test_spot_v4_weekly_macro_m9c_reasoning_bridge_v1.py"
    spec = importlib.util.spec_from_file_location("m9c_fixture_m9e", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _bea_baseline():
    m = _m9c_fixture()
    row = deepcopy(m.baseline())
    row["baseline_id"] = "MW-M9E-TEST-v1"
    row["week_id"] = WEEK
    row["valid_from"] = "2026-10-05T00:00:00+07:00"
    row["valid_until"] = "2026-10-12T00:00:00+07:00"
    row["scheduled_events"] = [{
        "event_id": "BEA-TRADE-2026-10-06",
        "event_name": "U.S. International Trade in Goods and Services, August 2026",
        "event_category": "TRADE",
        "importance": "MEDIUM",
        "source_schedule": "https://www.bea.gov/news/schedule",
        "scheduled_at_utc": "2026-10-06T12:30:00+00:00",
        "release_time_wib": "2026-10-06T19:30:00+07:00",
        "verification_status": "VERIFIED",
        "consensus": None,
        "previous_original": None,
        "previous_revised": None,
    }]
    row["event_clusters"] = []
    row["main_high_risk_windows_wib"] = []
    return prepare_baseline(row)


def _state_root(tmp_path: Path) -> Path:
    root = tmp_path / "research" / "spot_v4_weekly_macro_context_v1"
    publish_baseline(_bea_baseline(), state_root=root, activated_at=datetime(2026,10,5,0,0,tzinfo=UTC))
    marker = {
        "schema": "SPOT_V4_MACRO_M9D_CANARY_VERIFIED_V1",
        "schema_version": "1.0.0",
        "broad_auto_publish_unlocked": True,
    }
    path = root / "automation" / "m9d_canary_verified.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(marker))
    return root


def _bea_released(url: str, timeout: float):
    assert "bea.gov/news/2026/us-international-trade-goods-and-services-august-2026" in url
    return {
        "status_code": 200,
        "final_url": url,
        "body": """
        <html><h1>U.S. International Trade in Goods and Services, August 2026</h1>
        <p>The U.S. goods and services trade deficit decreased in August to $62.4 billion
        as exports increased and imports decreased.</p></html>
        """,
    }


def _not_yet(url: str, timeout: float):
    return {"status_code": 404, "final_url": url, "body": "", "error": "HTTP_404"}


def test_schedule_m2_jobs_is_idempotent_and_t0_only(tmp_path: Path):
    root = _state_root(tmp_path)
    baseline = _bea_baseline()
    first = schedule_m2_event_jobs(state_root=root, baseline=baseline)
    second = schedule_m2_event_jobs(state_root=root, baseline=baseline)
    assert first["jobs_created"] == 1
    assert second["jobs_created"] == 0
    job = json.loads(next((root/"automation"/"due_jobs").glob("*.json")).read_text())
    assert job["job_type"] == JOB_TYPE
    assert job["checkpoint"] == "T0"
    assert job["event_id"] == "BEA-TRADE-2026-10-06"
    assert job["decision_authority"] == "NONE"


def test_before_t0_schedules_without_network(tmp_path: Path):
    root = _state_root(tmp_path)
    calls = []
    def forbidden(url, timeout):
        calls.append(url)
        raise AssertionError("network before T0")
    result = automation_event_tick(
        state_root=root,
        now=datetime(2026,10,6,12,0,tzinfo=UTC),
        event_auto_enabled=True,
        http_get=forbidden,
    )
    assert result["jobs_created"] == 1
    assert result["jobs_processed"] == 0
    assert result["network_call_count"] == 0
    assert calls == []


def test_t0_missing_actual_publishes_wait_official_and_retries(tmp_path: Path):
    root = _state_root(tmp_path)
    result = automation_event_tick(
        state_root=root,
        now=DUE,
        event_auto_enabled=True,
        http_get=_not_yet,
    )
    assert result["status"] == "WAIT_OFFICIAL"
    assert result["jobs_processed"] == 1
    assert result["network_call_count"] == 1
    latest = json.loads((root/"events"/"BEA-TRADE-2026-10-06"/"latest.json").read_text())
    assert latest["lifecycle"] == "WAIT_OFFICIAL"
    assert latest["actual_status"] == "WAIT_OFFICIAL"
    assert latest["actual_verified"] is False
    state = json.loads(next((root/"automation"/"job_states").glob("*.json")).read_text())
    assert state["status"] == "RETRY_SCHEDULED"


def test_verified_bea_actual_reuses_m2_and_marks_job_pass(tmp_path: Path):
    root = _state_root(tmp_path)
    result = automation_event_tick(
        state_root=root,
        now=DUE,
        event_auto_enabled=True,
        http_get=_bea_released,
    )
    assert result["status"] == "PASS"
    assert result["jobs_processed"] == 1
    assert result["pointer_mutation"] is True
    latest = json.loads((root/"events"/"BEA-TRADE-2026-10-06"/"latest.json").read_text())
    assert latest["lifecycle"] == "OFFICIAL_ACTUAL"
    assert latest["actual_status"] == "OFFICIAL_VERIFIED"
    assert latest["actual_verified"] is True
    assert latest["actual"] == -62.4
    assert latest["actual_source"]["publisher"] == "U.S. Bureau of Economic Analysis"
    assert latest["decision_authority"] == "NONE"
    state = json.loads(next((root/"automation"/"job_states").glob("*.json")).read_text())
    assert state["status"] == "PASS"


def test_wait_state_is_not_republished_each_retry(tmp_path: Path):
    root = _state_root(tmp_path)
    first = automation_event_tick(
        state_root=root, now=DUE, event_auto_enabled=True, http_get=_not_yet
    )
    event_dir = root/"events"/"BEA-TRADE-2026-10-06"
    before = sorted(p.name for p in event_dir.glob("MES-*.json"))
    second = automation_event_tick(
        state_root=root,
        now=datetime(2026,10,6,12,36,tzinfo=UTC),
        event_auto_enabled=True,
        http_get=_not_yet,
    )
    after = sorted(p.name for p in event_dir.glob("MES-*.json"))
    assert first["processed"][0]["event_state_id"]
    assert second["processed"][0]["event_state_id"] == first["processed"][0]["event_state_id"]
    assert before == after


def test_fomc_minutes_official_adapter_is_qualitative_and_verified():
    event = {
        "event_id": "FED-FOMC-MINUTES-2026-10-07",
        "event_name": "FOMC Minutes — Meeting of September 15-16, 2026",
        "source_schedule": "https://www.federalreserve.gov/newsevents/2026-october.htm",
        "scheduled_at_utc": "2026-10-07T18:00:00Z",
    }
    def released(url, timeout):
        assert url.endswith("/monetarypolicy/fomcminutes20260916.htm")
        return {
            "status_code": 200,
            "final_url": url,
            "body": "<h1>Minutes of the Federal Open Market Committee</h1><p>Federal Open Market Committee meeting</p>",
        }
    result = poll_official_actual(event, now=datetime(2026,10,7,18,0,tzinfo=UTC), http_get=released)
    assert result["status"] == "OFFICIAL_ACTUAL"
    assert result["official_actual"]["actual"] == "FOMC_MINUTES_RELEASED"
    assert result["official_actual"]["actual_verified"] is True


def test_unsupported_source_does_not_make_up_actual():
    event = {
        "event_id": "X",
        "event_name": "Unknown",
        "source_schedule": "https://example.com/calendar",
        "scheduled_at_utc": "2026-10-07T18:00:00Z",
    }
    result = poll_official_actual(event, now=datetime(2026,10,7,18,0,tzinfo=UTC))
    assert result["status"] == "UNSUPPORTED_OFFICIAL_SOURCE"
    assert result["network_call_count"] == 0
    assert "official_actual" not in result


def test_event_auto_requires_verified_m9d_canary(tmp_path: Path):
    root = tmp_path/"weekly"
    result = automation_event_tick(
        state_root=root,
        now=DUE,
        event_auto_enabled=True,
        http_get=_not_yet,
    )
    assert result["status"] == "WAIT_M9D_CANARY_VERIFIED"
    assert result["network_call_count"] == 0
    assert not (root/"events").exists()


def test_master_disabled_remains_side_effect_free_even_if_event_flag_true(tmp_path: Path):
    root = tmp_path/"weekly"
    cfg = AutomationConfig(enabled=False, event_auto=True)
    result = automation_tick(state_root=root, now=DUE, config=cfg)
    assert result["status"] == "DISABLED"
    assert result["network_call_count"] == 0
    assert result["external_work_executed"] is False
    assert not root.exists()


def test_orchestrator_event_auto_schedules_future_event_without_network(tmp_path: Path):
    root = _state_root(tmp_path)
    cfg = AutomationConfig(enabled=True, event_auto=True)
    result = automation_tick(
        state_root=root,
        now=datetime(2026,10,6,12,0,tzinfo=UTC),
        config=cfg,
    )
    assert result["event_work"]["jobs_created"] == 1
    assert result["event_work"]["jobs_processed"] == 0
    assert result["network_call_count"] == 0
    assert result["event_work"]["next_event_id"] == "BEA-TRADE-2026-10-06"


def test_invalid_official_payload_fails_closed_without_retry(tmp_path: Path):
    root = _state_root(tmp_path)

    def invalid_redirect(url, timeout):
        return {
            "status_code": 200,
            "final_url": "https://example.com/not-official",
            "body": "<h1>U.S. International Trade in Goods and Services, August 2026</h1>",
        }

    result = automation_event_tick(
        state_root=root,
        now=DUE,
        event_auto_enabled=True,
        http_get=invalid_redirect,
    )
    assert result["status"] == "FAIL_CLOSED"
    assert result["processed"][0]["status"] == "FAIL_CLOSED_INVALID_SOURCE_PAYLOAD"
    state = json.loads(next((root/"automation"/"job_states").glob("*.json")).read_text())
    assert state["status"] == "FAIL_CLOSED"
    assert state["error_class"] == "InvalidOfficialSourcePayload"
    assert state["not_before"] == "2026-10-06T12:30:00Z"
