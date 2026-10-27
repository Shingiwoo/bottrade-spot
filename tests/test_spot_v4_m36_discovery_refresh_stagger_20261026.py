from pathlib import Path
from types import SimpleNamespace

import scripts.spot_v4_strategy_matrix_shadow_v1 as mod


def _write_pure_summary(root: Path, **overrides):
    p = root / "research" / "spot_v4_bs_pure_discovery_refresh_v1" / "latest_summary.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "status": "PASS",
        "refreshed": False,
        "tracker_age_minutes_after": 10.5,
    }
    payload.update(overrides)
    import json
    p.write_text(json.dumps(payload), encoding="utf-8")


def test_legacy_runtime_keeps_default_fresh_age(monkeypatch, tmp_path):
    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", None)
    _write_pure_summary(tmp_path, tracker_age_minutes_after=11.5)
    assert (
        mod._s8_fresh_rotation_stagger_max_age(tmp_path)
        == mod.S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    )


def test_s8_proactively_tightens_fresh_age_when_pure_is_near_stale(monkeypatch, tmp_path):
    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", Path("/release/app"))
    for age in (5.5, 6.983728, 7.198568, 10.5, 11.999):
        _write_pure_summary(tmp_path, tracker_age_minutes_after=age)
        assert (
            mod._s8_fresh_rotation_stagger_max_age(tmp_path)
            == mod.S8_FRESH_ROTATION_PROACTIVE_MAX_AGE_MINUTES
        )


def test_s8_does_not_stagger_after_pure_refresh_or_outside_window(monkeypatch, tmp_path):
    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", Path("/release/app"))

    _write_pure_summary(tmp_path, refreshed=True, tracker_age_minutes_after=0.0)
    assert mod._s8_fresh_rotation_stagger_max_age(tmp_path) == 12.0

    _write_pure_summary(tmp_path, refreshed=False, tracker_age_minutes_after=5.49)
    assert mod._s8_fresh_rotation_stagger_max_age(tmp_path) == 12.0

    _write_pure_summary(tmp_path, refreshed=False, tracker_age_minutes_after=12.01)
    assert mod._s8_fresh_rotation_stagger_max_age(tmp_path) == 12.0

    _write_pure_summary(tmp_path, status="FAIL_CLOSED", tracker_age_minutes_after=10.0)
    assert mod._s8_fresh_rotation_stagger_max_age(tmp_path) == 12.0


def test_s8_fresh_dispatch_adds_only_conservative_age_override(monkeypatch, tmp_path):
    release = tmp_path / "release" / "app"
    script = release / "scripts" / "spot_v4_bs_fresh_rotation_refresh_v1.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("# test", encoding="utf-8")

    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", release)
    monkeypatch.setattr(mod, "_s8_unified_code_app", lambda _root: release)
    monkeypatch.setattr(mod, "_s8_fresh_rotation_stagger_max_age", lambda _root: 3.0)

    calls = []

    def fake_run(command, **kwargs):
        calls.append((list(command), dict(kwargs)))
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)

    result = mod._run_bs_fresh_rotation_sidecar(tmp_path, max_age_minutes=3.0)

    assert result["status"] == "PASS"
    assert result["proactive_refresh_requested"] is True
    assert result["requested_max_age_minutes"] == 3.0
    command = calls[0][0]
    assert command[command.index("--max-age-minutes") + 1] == "3.0"
    assert "--state-root" in command


def test_stagger_policy_never_relaxes_existing_12_minute_freshness():
    assert mod.S8_FRESH_ROTATION_PROACTIVE_MAX_AGE_MINUTES < (
        mod.S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    )
    assert mod.S8_FRESH_ROTATION_STAGGER_TRIGGER_MINUTES < (
        mod.S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    )
