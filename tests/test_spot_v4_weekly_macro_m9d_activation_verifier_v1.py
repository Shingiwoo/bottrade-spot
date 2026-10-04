from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context_from_state_root,
)
from screener_v33.spot_v4.macro_activation_verifier_v1 import (
    MacroActivationError,
    MacroActivationValidationError,
    authorize_canary,
    automation_activation_tick,
    fetch_local_live_root,
    publish_candidate,
    rollback_activation,
    validate_baseline_candidate,
    verify_activation,
)
from screener_v33.spot_v4.macro_automation_v1 import AutomationConfig, automation_tick
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline, publish_baseline
from screener_v33.spot_v4.macro_reasoning_bridge_v1 import (
    extract_weekly_baseline_candidate,
    payload_hash,
    persist_baseline_candidate,
)

REPO = Path(__file__).resolve().parents[1]
W41 = "2026-10-05/2026-10-11"
PUBLISH_AT = datetime(2026, 10, 4, 12, 30, tzinfo=UTC)
VALID_AT = datetime(2026, 10, 4, 17, 5, tzinfo=UTC)


def m9c_fixture():
    path = REPO / "tests" / "test_spot_v4_weekly_macro_m9c_reasoning_bridge_v1.py"
    spec = importlib.util.spec_from_file_location("m9c_fixture_m9d", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def candidate():
    m = m9c_fixture()
    packet = m.source_packet()
    req = m.request(packet)
    res = m.result(req=req, packet=packet)
    return extract_weekly_baseline_candidate(
        request=req,
        source_packet=packet,
        result=res,
    )


def root(tmp_path: Path) -> Path:
    return tmp_path / "research" / "spot_v4_weekly_macro_context_v1"


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def current_macro(root_path: Path, when: datetime):
    return build_current_macro_context_from_state_root(root_path, as_of=when)


def umc_for(root_path: Path, when: datetime, *, macro_override=None):
    macro = macro_override or current_macro(root_path, when)
    row = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.5.0",
        "observed_at": when.isoformat(),
        "current_macro_context": macro,
        "macro_context_policy": {
            "role": "ADDITIVE_CONTEXT_ONLY",
            "core_context_gate": False,
            "stale_or_unavailable_behavior": "DEGRADE_MACRO_ONLY",
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        },
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    write_json(root_path.parent / "spot_v4_unified_market_context_v1" / "latest.json", row)
    return row


def live_root_for(macro):
    return {
        "ui": {
            "presentation_only": True,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        "current_macro_context": {
            **dict(macro),
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
        },
    }


def authorized_published(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026, 10, 4, 12, 20, tzinfo=UTC),
        operator_reference="test-canary",
    )
    result = publish_candidate(
        cand,
        state_root=state,
        now=PUBLISH_AT,
        auto_publish_enabled=True,
    )
    receipt = json.loads(Path(result["activation_receipt_path"]).read_text())
    return state, cand, result, receipt


def clone_candidate_for_next_week(base):
    row = deepcopy(base)
    baseline = deepcopy(row["baseline"])
    baseline.update({
        "baseline_id": "MW-2026-W42-v1",
        "week_id": "2026-10-12/2026-10-18",
        "generated_at": "2026-10-11T12:09:00+00:00",
        "generated_at_wib": "2026-10-11T19:09:00+07:00",
        "valid_from": "2026-10-12T00:00:00+07:00",
        "valid_until": "2026-10-19T00:00:00+07:00",
    })
    if baseline["scheduled_events"]:
        ev = baseline["scheduled_events"][0]
        ev["event_id"] = "EV-CPI-W42"
        ev["scheduled_at_utc"] = "2026-10-15T12:30:00+00:00"
        ev["release_time_wib"] = "2026-10-15T19:30:00+07:00"
        ev["consensus_as_of"] = "2026-10-11T10:00:00+00:00"
    prepared = prepare_baseline(baseline)
    row["candidate_id"] = "MBC-W42-TEST"
    row["week_id"] = prepared["week_id"]
    row["baseline"] = prepared
    row["baseline_content_hash"] = prepared["content_hash"]
    row["content_hash"] = payload_hash({k: v for k, v in row.items() if k != "content_hash"})
    return row


def test_candidate_validation_accepts_m9c_candidate():
    row = validate_baseline_candidate(candidate())
    assert row["publish_status"] == "NOT_PUBLISHED"
    assert row["m1_validation"] == "PASS"


def test_candidate_hash_mutation_rejected():
    row = candidate()
    row["week_id"] = "2026-10-12/2026-10-18"
    with pytest.raises(MacroActivationValidationError, match="content_hash:MISMATCH"):
        validate_baseline_candidate(row)


def test_auto_publish_disabled_is_side_effect_free(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    result = publish_candidate(
        cand, state_root=state, now=PUBLISH_AT, auto_publish_enabled=False
    )
    assert result["status"] == "AUTO_PUBLISH_DISABLED"
    assert result["pointer_mutation"] is False
    assert not (state / "macro_baseline_active.json").exists()


def test_first_publish_requires_exact_canary_authorization(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    result = publish_candidate(
        cand, state_root=state, now=PUBLISH_AT, auto_publish_enabled=True
    )
    assert result["status"] == "WAIT_CANARY_AUTHORIZATION"
    assert not (state / "macro_baseline_active.json").exists()


def test_canary_authorization_is_immutable_per_candidate(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    first = authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026,10,4,12,20,tzinfo=UTC),
        operator_reference="operator-1",
    )
    second = authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026,10,4,12,20,tzinfo=UTC),
        operator_reference="operator-1",
    )
    assert first["idempotent"] is False
    assert second["idempotent"] is True
    assert cand["candidate_id"] in first["authorization_path"]


def test_canary_publish_creates_exact_id_hash_receipt(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    active = json.loads((state / "macro_baseline_active.json").read_text())
    assert result["status"] == "PUBLISHED_WAIT_NATURAL_CYCLE"
    assert receipt["activation_mode"] == "CANARY"
    assert receipt["baseline_id"] == cand["baseline"]["baseline_id"] == active["baseline_id"]
    assert receipt["baseline_content_hash"] == cand["baseline_content_hash"] == active["content_hash"]
    assert receipt["verification_status"] == "PENDING_NATURAL_CYCLE"
    assert receipt["decision_authority"] == "NONE"


def test_republish_same_candidate_does_not_mutate_pointer_again(tmp_path: Path):
    state, cand, first, receipt = authorized_published(tmp_path)
    active_before = (state / "macro_baseline_active.json").read_text()
    second = publish_candidate(
        cand, state_root=state, now=PUBLISH_AT, auto_publish_enabled=True
    )
    assert second["status"] == "ALREADY_PUBLISHED_WAIT_VERIFY"
    assert second["pointer_mutation"] is False
    assert (state / "macro_baseline_active.json").read_text() == active_before


def test_verify_waits_until_baseline_valid_from(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=datetime(2026,10,4,16,59,tzinfo=UTC),
    )
    assert check["status"] == "WAIT_BASELINE_VALID_FROM"


def test_verify_waits_for_natural_umc_cycle(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
    )
    assert check["status"] == "WAIT_NATURAL_CYCLE"


def test_verify_waits_when_umc_predates_activation(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    macro = current_macro(state, VALID_AT)
    umc_for(state, datetime(2026,10,4,12,0,tzinfo=UTC), macro_override=macro)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
    )
    assert check["status"] == "WAIT_NATURAL_CYCLE"


def test_m4_current_context_resolves_published_baseline_after_valid_from(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    macro = current_macro(state, VALID_AT)
    assert macro["status"] == "AVAILABLE"
    assert macro["baseline_id"] == cand["baseline"]["baseline_id"]
    assert macro["decision_authority"] == "NONE"
    assert macro["ready_effect"] == "NONE"
    assert macro["execution_effect"] == "NONE"


def test_full_m4_umc_m5_verification_passes_and_persists_canary(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    umc_for(state, observed, macro_override=macro)
    live = live_root_for(macro)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
        live_root=live,
        persist=True,
    )
    assert check["status"] == "PASS_ACTIVATION_VERIFIED"
    assert check["natural_cycle_verified"] is True
    assert check["m5_presentation_verified"] is True
    marker = json.loads((state / "automation" / "m9d_canary_verified.json").read_text())
    assert marker["broad_auto_publish_unlocked"] is True
    assert marker["baseline_id"] == cand["baseline"]["baseline_id"]


def test_m5_presentation_authority_escalation_fails_closed(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    umc_for(state, observed, macro_override=macro)
    live = live_root_for(macro)
    live["current_macro_context"]["ready_effect"] = "RANK"
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
        live_root=live,
    )
    assert check["status"] == "FAIL_CLOSED_M5_AUTHORITY_READY_EFFECT"


def test_umc_authority_escalation_fails_closed(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    row = umc_for(state, observed, macro_override=macro)
    row["ready_mutation"] = True
    write_json(state.parent / "spot_v4_unified_market_context_v1" / "latest.json", row)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
        live_root=live_root_for(macro),
    )
    assert check["status"] == "FAIL_CLOSED_UMC_READY_MUTATION_VIOLATION"


def test_wrong_m4_baseline_fails_closed(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    macro["baseline_id"] = "WRONG"
    umc_for(state, observed, macro_override=macro)
    check = verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
        live_root=live_root_for(macro),
    )
    assert check["status"] == "FAIL_CLOSED_M4_BASELINE_ID_MISMATCH"


def test_rollback_without_previous_pointer_removes_active_pointer_but_keeps_baseline(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    baseline_path = Path(receipt["baseline_path"])
    rolled = rollback_activation(
        state_root=state,
        activation_receipt=receipt,
        reason="TEST_HARD_FAILURE",
        now=VALID_AT,
    )
    assert rolled["pointer_mutation"] is True
    assert not (state / "macro_baseline_active.json").exists()
    assert baseline_path.exists()
    assert rolled["immutable_baseline_retained_for_audit"] is True


def test_hard_failure_in_automation_tick_auto_rolls_back(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    persist_baseline_candidate(cand, state_root=state)
    authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026,10,4,12,20,tzinfo=UTC),
        operator_reference="auto-canary",
    )
    first = automation_activation_tick(
        state_root=state,
        expected_week_id=W41,
        now=PUBLISH_AT,
        auto_publish_enabled=True,
        allow_loopback_fetch=False,
    )
    assert first["status"] == "PUBLISHED_WAIT_NATURAL_CYCLE"
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    macro["baseline_id"] = "WRONG"
    umc_for(state, observed, macro_override=macro)
    second = automation_activation_tick(
        state_root=state,
        expected_week_id=W41,
        now=VALID_AT,
        auto_publish_enabled=True,
        allow_loopback_fetch=False,
    )
    assert second["status"].endswith("_ROLLED_BACK")
    assert second["pointer_mutation"] is True
    assert not (state / "macro_baseline_active.json").exists()


def test_multiple_candidates_same_week_fail_closed(tmp_path: Path):
    state = root(tmp_path)
    first = candidate()
    second = deepcopy(first)
    second["candidate_id"] = "MBC-SECOND"
    second["content_hash"] = payload_hash({k:v for k,v in second.items() if k != "content_hash"})
    persist_baseline_candidate(first, state_root=state)
    persist_baseline_candidate(second, state_root=state)
    result = automation_activation_tick(
        state_root=state,
        expected_week_id=W41,
        now=PUBLISH_AT,
        auto_publish_enabled=True,
    )
    assert result["status"] == "FAIL_CLOSED_MULTIPLE_BASELINE_CANDIDATES"


def test_no_candidate_is_noop(tmp_path: Path):
    result = automation_activation_tick(
        state_root=root(tmp_path),
        expected_week_id=W41,
        now=PUBLISH_AT,
        auto_publish_enabled=True,
    )
    assert result["status"] == "NOOP_NO_BASELINE_CANDIDATE"
    assert result["pointer_mutation"] is False


def test_loopback_fetch_rejects_nonlocal_url():
    with pytest.raises(MacroActivationError, match="MUST_BE_LOCALHOST"):
        fetch_local_live_root("https://example.com/api/v3/live-root")


def test_canary_verification_unlocks_broad_next_week_without_second_authorization(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    umc_for(state, observed, macro_override=macro)
    verify_activation(
        state_root=state,
        activation_receipt=receipt,
        now=VALID_AT,
        live_root=live_root_for(macro),
        persist=True,
    )
    next_cand = clone_candidate_for_next_week(cand)
    persist_baseline_candidate(next_cand, state_root=state)
    broad = automation_activation_tick(
        state_root=state,
        expected_week_id="2026-10-12/2026-10-18",
        now=datetime(2026,10,11,12,30,tzinfo=UTC),
        auto_publish_enabled=True,
        allow_loopback_fetch=False,
    )
    assert broad["status"] == "PUBLISHED_WAIT_NATURAL_CYCLE"
    assert broad["activation_mode"] == "BROAD_AUTO"
    assert broad["baseline_id"] == "MW-2026-W42-v1"


def test_m9a_auto_publish_flag_off_does_not_call_activation(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    persist_baseline_candidate(cand, state_root=state)
    result = automation_tick(
        state_root=state,
        now=PUBLISH_AT,
        config=AutomationConfig(enabled=True, weekly_auto=True, auto_publish=False),
    )
    assert result["activation_work"]["status"] == "AUTO_PUBLISH_DISABLED"
    assert result["pointer_mutation"] is False
    assert not (state / "macro_baseline_active.json").exists()


def test_m9a_auto_publish_waits_for_canary_authorization(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    persist_baseline_candidate(cand, state_root=state)
    result = automation_tick(
        state_root=state,
        now=PUBLISH_AT,
        config=AutomationConfig(enabled=True, weekly_auto=True, auto_publish=True),
    )
    assert result["activation_work"]["status"] == "WAIT_CANARY_AUTHORIZATION"
    assert result["pointer_mutation"] is False
    assert not (state / "macro_baseline_active.json").exists()


def test_m9a_auto_publish_canary_publishes_only_after_authorization(tmp_path: Path):
    state = root(tmp_path)
    cand = candidate()
    persist_baseline_candidate(cand, state_root=state)
    authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026,10,4,12,20,tzinfo=UTC),
        operator_reference="m9a-canary",
    )
    result = automation_tick(
        state_root=state,
        now=PUBLISH_AT,
        config=AutomationConfig(enabled=True, weekly_auto=True, auto_publish=True),
    )
    assert result["activation_work"]["status"] == "PUBLISHED_WAIT_NATURAL_CYCLE"
    assert result["pointer_mutation"] is True
    assert result["external_work_executed"] is True
    assert (state / "macro_baseline_active.json").exists()


def test_m9a_next_tick_verifies_canary_with_one_loopback_call(tmp_path: Path, monkeypatch):
    from screener_v33.spot_v4 import macro_activation_verifier_v1 as activation

    state = root(tmp_path)
    cand = candidate()
    persist_baseline_candidate(cand, state_root=state)
    authorize_canary(
        cand,
        state_root=state,
        authorized_at=datetime(2026,10,4,12,20,tzinfo=UTC),
        operator_reference="m9a-canary",
    )
    first = automation_tick(
        state_root=state,
        now=PUBLISH_AT,
        config=AutomationConfig(enabled=True, weekly_auto=True, auto_publish=True),
    )
    assert first["pointer_mutation"] is True

    observed = datetime(2026,10,4,17,4,tzinfo=UTC)
    macro = current_macro(state, observed)
    umc_for(state, observed, macro_override=macro)
    monkeypatch.setattr(activation, "fetch_local_live_root", lambda *a, **k: live_root_for(macro))

    second = automation_tick(
        state_root=state,
        now=VALID_AT,
        config=AutomationConfig(enabled=True, weekly_auto=True, auto_publish=True),
    )
    assert second["activation_work"]["status"] == "PASS_ACTIVATION_VERIFIED"
    assert second["network_call_count"] == 1
    assert (state / "automation" / "m9d_canary_verified.json").exists()


def test_authority_boundary_is_none_in_activation_result(tmp_path: Path):
    state, cand, result, receipt = authorized_published(tmp_path)
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        assert result[key] == "NONE"
        assert receipt[key] == "NONE"


def test_legacy_namespace_rejected(tmp_path: Path):
    with pytest.raises(MacroActivationError, match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"):
        publish_candidate(
            candidate(),
            state_root=tmp_path / "spot_v4_macro_context_v1",
            now=PUBLISH_AT,
            auto_publish_enabled=False,
        )


def test_activation_module_only_uses_localhost_for_presentation_network():
    src = (REPO / "screener_v33/spot_v4/macro_activation_verifier_v1.py").read_text()
    assert "api.binance.com" not in src
    assert "fapi.binance.com" not in src
    assert "api.openai.com" not in src
    assert "127.0.0.1:8877/api/v3/live-root" in src


def test_cli_disabled_publish_smoke(tmp_path: Path):
    state = root(tmp_path)
    cand_path = tmp_path / "candidate.json"
    cand_path.write_text(json.dumps(candidate()))
    cp = subprocess.run(
        [
            sys.executable,
            str(REPO / "scripts/spot_v4_macro_activation_verify_v1.py"),
            "publish-candidate",
            "--candidate", str(cand_path),
            "--state-root", str(state),
            "--now", PUBLISH_AT.isoformat(),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert cp.returncode == 0, cp.stdout + cp.stderr
    result = json.loads(cp.stdout)
    assert result["status"] == "AUTO_PUBLISH_DISABLED"
    assert not (state / "macro_baseline_active.json").exists()


def test_cli_canary_authorize_then_publish_smoke(tmp_path: Path):
    state = root(tmp_path)
    cand_path = tmp_path / "candidate.json"
    cand_path.write_text(json.dumps(candidate()))
    auth = subprocess.run(
        [
            sys.executable,
            str(REPO / "scripts/spot_v4_macro_activation_verify_v1.py"),
            "authorize-canary",
            "--candidate", str(cand_path),
            "--state-root", str(state),
            "--authorized-at", "2026-10-04T12:20:00Z",
            "--operator-reference", "cli-test",
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert auth.returncode == 0, auth.stdout + auth.stderr
    pub = subprocess.run(
        [
            sys.executable,
            str(REPO / "scripts/spot_v4_macro_activation_verify_v1.py"),
            "publish-candidate",
            "--candidate", str(cand_path),
            "--state-root", str(state),
            "--now", PUBLISH_AT.isoformat(),
            "--auto-publish",
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert pub.returncode == 0, pub.stdout + pub.stderr
    assert json.loads(pub.stdout)["status"] == "PUBLISHED_WAIT_NATURAL_CYCLE"
