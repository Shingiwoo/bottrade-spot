"""Regression contract for password-gated mutations launched from public Web UI."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web" / "static"


def _text(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def test_shared_private_action_auth_prompts_without_persisting_password():
    source = _text("private-action-auth.js")
    assert 'AUTH_URL = "/private/login"' in source
    assert 'type="password"' in source
    assert 'autocomplete="current-password"' in source
    assert 'credentials: "same-origin"' in source
    assert "response.status !== 401" in source
    assert "window.bsPrivateFetch = bsPrivateFetch" in source
    assert "localStorage.setItem" not in source
    assert "localStorage.getItem" not in source
    assert "sessionStorage.setItem" not in source
    assert "sessionStorage.getItem" not in source
    assert 'password.value = ""' in source


def test_root_loads_auth_helper_before_mutating_app_bundle():
    html = _text("index.html")
    helper = '/static/private-action-auth.js?v=20261027-v1'
    app = '/static/app.js?v=m37-s4-observational-20261027-auth1'
    assert helper in html
    assert app in html
    assert html.index(helper) < html.index(app)


def test_candidate_workspace_loads_auth_helper_before_mutating_bundle():
    html = _text("candidate.html")
    helper = '/static/private-action-auth.js?v=20261027-v1'
    workspace = '/static/candidate-workspace.js?v=m37-lifecycle-projection-20261024-r1-s4-obs-20261027-auth1'
    assert helper in html
    assert workspace in html
    assert html.index(helper) < html.index(workspace)


def test_all_public_root_mutations_use_private_fetch_retry():
    source = _text("app.js")
    assert 'bsPrivateFetch("/api/v2/custom-signal/manual-event"' in source
    assert 'bsPrivateFetch("/api/v2/custom-signal/focused-link"' in source
    assert 'bsPrivateFetch("/api/v2/focused-positions", {' in source
    edit_start = source.index("async function submitFocusedPositionEdit")
    stop_start = source.index("async function submitFocusedPositionStop")
    add_start = source.index("async function submitFocusedPosition(event)")
    assert "await bsPrivateFetch(" in source[edit_start:stop_start]
    assert "await bsPrivateFetch(" in source[stop_start:add_start]


def test_candidate_manual_alert_mutations_use_private_fetch_retry():
    source = _text("candidate-workspace.js")
    start = source.index("async function syncManualAlertServer")
    end = source.index("\n}\n", start)
    block = source[start:end]
    assert 'bsPrivateFetch("/api/v2/custom-signal/manual-event"' in block
