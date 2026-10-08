from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from scripts.spot_v4_sonar_bridge_s8_readonly_acceptance_v1 import validate_snapshot

NOW = datetime(2026, 10, 9, 0, 0, tzinfo=UTC)
def iso(t):
    return t.isoformat().replace("+00:00", "Z")

READY = {
    "model": "SPOT_V4_CANONICAL_READY_FEED_V1",
    "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
    "authority_mode": "CANONICAL_ACTIVE",
    "live_order_change": False,
    "signals": [
        {"symbol": "AAAUSDT", "signal_id": "BSP1", "generation_id": "UG1",
         "opportunity_id": "UO1", "ready_at": iso(NOW - timedelta(seconds=50)),
         "plan": {"lane": "FAST"}},
    ],
}
PAPER = {
    "model": "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1",
    "execution_effect": "PAPER_ONLY", "live_order_change": False,
    "active_signals": [], "terminal_signals": [],
}
DECISION = {
    "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1_FRESH_REGISTRY",
    "evaluated_at": iso(NOW - timedelta(seconds=10)), "rows": [],
}
STRENGTH = {
    "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
    "evaluated_at": iso(NOW - timedelta(seconds=10)),
    "rows": [{"symbol": "AAAUSDT", "active": True, "episode_id": "FSI1"}],
}
REQUEST = {"model": "SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1",
           "counts": {"generation_requests_ready": 1},
           "rows": [{"request_ready": True, "request_id": "SGR1"}]}
GENERATION = {"model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
              "counts": {"sonar_generation_requests_consumed": 1},
              "contexts": [{"sonar_generation_request": {
                  "request_id": "SGR1",
                  "consumption_state": "GENERATION_REQUEST_CONSUMED"}}]}
CONFIG = SimpleNamespace(mode="PAPER_ENFORCE", require_sonar_actionable=True,
                         fail_closed_on_decision_missing=True)

def gate(_row, _decision, **_kwargs):
    return {"decision_id": "SD1", "gate_admitted": False,
            "reason_codes": ["SONAR_NOT_ACTIONABLE"]}

def run(**overrides):
    args = dict(ready=READY, paper=PAPER, decision=DECISION,
                strength=STRENGTH, request=REQUEST,
                generation=GENERATION, gate=gate, config=CONFIG, now=NOW)
    args.update(overrides)
    return validate_snapshot(**args)


def test_success_is_observation_not_paper_admission():
    before = repr((READY, PAPER, DECISION, STRENGTH))
    res = run()
    assert res["status"] == "PASS_READ_ONLY_EVIDENCE"
    assert res["active_ready_denominator"] == 1
    assert res["active_decision_covered"] == 1
    assert res["candidates"][0]["gate_admitted"] is False
    assert res["paper_mutation"] is False
    assert repr((READY, PAPER, DECISION, STRENGTH)) == before


def test_missing_decision_is_wait_not_fabricated_admission():
    def no_decision(*_a, **_kw):
        return {"decision_id": None, "reason_codes": ["SONAR_DECISION_MISSING"],
                "gate_admitted": False}
    res = run(gate=no_decision)
    assert res["status"] == "WAIT_CURRENT_DECISION_COVERAGE"
    assert res["active_decision_missing"] == 1


def test_missing_request_bridge_remains_blocked_before_deploy():
    assert run(request=None)["status"] == "WAIT_BRIDGE_NOT_DEPLOYED"


def test_request_requires_observed_generation_consumption():
    gen = {**GENERATION, "counts": {"sonar_generation_requests_consumed": 0}}
    assert run(generation=gen)["status"] == "WAIT_NATURAL_GENERATION_CONSUMPTION"


def test_stale_inputs_not_counted_as_quality_pass():
    stale = {**STRENGTH, "evaluated_at": iso(NOW - timedelta(minutes=7))}
    res = run(strength=stale)
    assert res["status"] == "WAIT_FRESH_SONAR_STRENGTH_SNAPSHOT"
    assert res["active_ready_denominator"] == 0


def test_empty_cohort_never_claims_success():
    strength = {**STRENGTH, "rows": []}
    request = {**REQUEST, "counts": {"generation_requests_ready": 0}}
    assert run(strength=strength, request=request)["status"] == "WAIT_NATURAL_ACTIONABLE_EVIDENCE"


def test_fail_closed_config_must_not_use_default_off():
    bad = SimpleNamespace(mode="OFF", require_sonar_actionable=True,
                          fail_closed_on_decision_missing=True)
    assert run(config=bad)["status"] == "FAIL_CONTRACT"


def test_duplicate_identity_fails_closed():
    ready = {**READY, "signals": READY["signals"] + READY["signals"]}
    assert run(ready=ready)["status"] == "FAIL_CONTRACT"


def test_existing_paper_signal_not_counted_as_new_admission():
    paper = {**PAPER, "terminal_signals": [{"signal_id": "BSP1"}]}
    request = {**REQUEST, "counts": {"generation_requests_ready": 0}}
    assert run(paper=paper, request=request)["status"] == "WAIT_NATURAL_ACTIONABLE_EVIDENCE"


def test_live_order_claim_fails_closed():
    paper = {**PAPER, "live_order_change": True}
    assert run(paper=paper)["status"] == "FAIL_CONTRACT"

def test_unrelated_generation_consumption_does_not_prove_exact_bridge():
    gen = {**GENERATION, "contexts": [{"sonar_generation_request": {
        "request_id": "SGR-OLD",
        "consumption_state": "GENERATION_REQUEST_CONSUMED"}}]}
    res = run(generation=gen)
    assert res["status"] == "WAIT_NATURAL_GENERATION_CONSUMPTION"
    assert res["exact_consumed_request_ids"] == []
