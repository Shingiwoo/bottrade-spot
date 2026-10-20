from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_macro_m9a_readiness_audit_v1.py"
spec = importlib.util.spec_from_file_location("macro_readiness_audit", MODULE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
NOW = datetime(2026, 10, 20, 14, tzinfo=UTC)


def prep(tmp_path):
    (tmp_path / "automation").mkdir()
    (tmp_path / "automation/latest_weekly_run.json").write_text(json.dumps({
        "run_id": "MAR-TEST", "completed_at": "2026-10-20T13:50:00Z",
        "event_work": {"status": "NOOP_NOT_DUE", "source_adapter_coverage": "PARTIAL_UNSUPPORTED_EVENTS",
                       "unsupported_event_ids": list(module.W43_PMI_UNSUPPORTED)},
        "feature_flags": {"SPOT_V4_MACRO_AUTOMATION_ENABLED": True, "SPOT_V4_MACRO_EVENT_AUTO": True}
    }))
    (tmp_path / "automation/latest_automation_state.json").write_text(json.dumps({
        "week_id": "2026-10-19/2026-10-25",
        "next_event_id": "DOL-INITIAL-CLAIMS-2026-10-22",
        "next_due_job_at": "2026-10-22T12:30:00Z"
    }))
    (tmp_path / "macro_baseline_active.json").write_text(json.dumps({
        "baseline_id": "MW-W43", "week_id": "2026-10-19/2026-10-25"
    }))


def launcher(**extra):
    args = {
        "timer_text": "[Timer]\nUnit=spot-v4-unified-bs-v1.service\nOnCalendar=*-*-* *:00/5:00\n",
        "service_text": "ExecStart=/opt/python spot_v4_strategy_matrix_shadow_v1.py --app-root /home/coin_screener_v4_0_0_rc1_1",
        "launcher_text": ("def _run_macro_automation_sidecar(\n"
                          'state_root=app_root / "research" / "spot_v4_weekly_macro_context_v1"\n'
                          "macro_automation_sidecar = _run_macro_automation_sidecar(args.app_root)\n"),
        "timer_active": True, "timer_enabled": True, "duplicate_timer_active": False,
    }
    args.update(extra)
    return module.inspect_launcher(**args)


def test_fresh_record_not_per_run_provenance(tmp_path):
    prep(tmp_path)
    r = module.evaluate(tmp_path, now=NOW)
    assert r["status"] == "HEALTHY_RECORD"
    assert len(r["pmis_oct23_need_official_adapter"]) == 2
    assert r["scheduler_origin"] == "NOT_VERIFIED_BY_THIS_REPORT"


def test_empty_state_fail_closed(tmp_path):
    assert module.evaluate(tmp_path, now=NOW)["status"] != "HEALTHY_RECORD"


def test_stale_state(tmp_path):
    prep(tmp_path)
    assert module.evaluate(tmp_path, now=NOW + timedelta(hours=1))["status"] == "STALE_OR_MISSING_RECORD"


def test_future_timestamp_not_accepted(tmp_path):
    prep(tmp_path)
    assert module.evaluate(tmp_path, now=NOW - timedelta(hours=1))["status"] == "FUTURE_RECORD_INVALID"


def test_event_gate_off(tmp_path):
    prep(tmp_path)
    p = tmp_path / "automation/latest_weekly_run.json"
    d = json.loads(p.read_text())
    d["feature_flags"]["SPOT_V4_MACRO_EVENT_AUTO"] = False
    p.write_text(json.dumps(d))
    assert module.evaluate(tmp_path, now=NOW)["status"] == "EVENT_AUTO_NOT_ENABLED"


def test_error_is_not_healthy(tmp_path):
    prep(tmp_path)
    p = tmp_path / "automation/latest_weekly_run.json"
    d = json.loads(p.read_text())
    d["error_class"] = "SourceProblem"
    p.write_text(json.dumps(d))
    assert module.evaluate(tmp_path, now=NOW)["status"] == "ERROR_REPORTED"


def test_does_not_mutate_source(tmp_path):
    prep(tmp_path)
    first = {str(f): f.read_bytes() for f in tmp_path.rglob("*.json")}
    module.evaluate(tmp_path, now=NOW)
    assert first == {str(f): f.read_bytes() for f in tmp_path.rglob("*.json")}


def test_launcher_verified(tmp_path):
    prep(tmp_path)
    x = launcher()
    assert x["status"] == "CONFIG_VERIFIED_TIMER_ACTIVE"
    assert x["run_id_process_provenance_verified"] is False
    y = module.evaluate(tmp_path, now=NOW, launcher=x)
    assert y["scheduler_origin"] == "UNIFIED_BS_TIMER_SIDE_CAR"
    assert y["status"] == "HEALTHY_RECORD"


def test_duplicate_timer_alert():
    assert launcher(duplicate_timer_active=True)["status"] == "DUPLICATE_TIMER_RISK"


def test_canonical_timer_inactive_alert():
    assert launcher(timer_active=False)["status"] == "CONFIG_VERIFIED_TIMER_INACTIVE"


def test_bad_launcher_source_rejected():
    assert launcher(launcher_text="this has no sidecar")["status"] == "LAUNCHER_NOT_VERIFIED"


def test_wrong_timer_service_rejected():
    assert launcher(timer_text="Unit=webanalisa-macro-automation.service")["candidate"] == "UNVERIFIED"


def test_scheduler_warning_not_hidden(tmp_path):
    prep(tmp_path)
    x = module.evaluate(tmp_path, now=NOW, launcher=launcher(duplicate_timer_active=True))
    assert x["status"] == "HEALTHY_RECORD"
    assert x["scheduler"]["status"] == "DUPLICATE_TIMER_RISK"
