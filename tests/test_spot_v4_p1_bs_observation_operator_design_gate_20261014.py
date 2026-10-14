"""G1 review-only BS observation plan checks; never touch actual services."""
from copy import deepcopy

import pytest

from scripts.ops.spot_v4_p1_bs_observation_operator_design_gate_20261014 import (
    ObservationDesignRejected, proposed_plan_for_review,
    review_observational_operator_design,
)

SHA = "a" * 40


def test_isolated_bs_only_manifest_is_review_only():
    result = review_observational_operator_design(proposed_plan_for_review(SHA))
    assert result["status"] == "BS_OBSERVATION_DESIGN_CONSISTENT_REVIEW_ONLY"
    assert result["release_immutability_verified"] is False
    assert result["g1_independent_review_approved"] is False
    assert result["market_issuer_authenticated"] is False
    assert result["g27_new_owner_contract_reviewed"] is False
    assert result["root_broker_committed_receipt"] is False
    assert result["p1_runtime_accepted"] is False
    assert result["execution_effect"] == "NONE"


@pytest.mark.parametrize("key,value", [
    ("service_user", "spotv4bs"),
    ("service_user", "root"),
    ("service_group", "spotv4bs"),
    ("state_root", "/var/lib/bottrade-spot-s8/bs"),
    ("state_root", "/home/coin_screener_v4_0_0_rc1_1"),
    ("market_uds", "/run/bottrade-spot-public-market/bs/market.sock"),
    ("root_stage_uds", "/run/bottrade-spot-public-market/bs/market.sock"),
    ("approval_marker", "/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER"),
    ("paper_marker_required", True),
    ("paper_execution_enabled", True),
    ("telegram_enabled", True),
    ("be_enabled", True),
    ("ready_mutation_enabled", True),
    ("live_orders_enabled", True),
    ("market_http_direct", True),
    ("mode", "PAPER"),
    ("workload", "BS_AND_PAPER"),
    ("operator_script", "/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"),
    ("executable", "/usr/bin/python3"),
])
def test_never_share_existing_s8_paper_state_or_authority(key, value):
    plan = proposed_plan_for_review(SHA)
    plan[key] = value
    with pytest.raises(ObservationDesignRejected, match="ISOLATION_DRIFT"):
        review_observational_operator_design(plan)


@pytest.mark.parametrize("mutate", [
    lambda p: p["unit_policy"].update({"PrivateNetwork": "no"}),
    lambda p: p["unit_policy"].update({"RestrictAddressFamilies": "AF_INET AF_UNIX"}),
    lambda p: p["unit_policy"].update({"ReadWritePaths": "/var/lib/bottrade-spot-s8/bs"}),
    lambda p: p["unit_policy"].update({"NoNewPrivileges": "no"}),
    lambda p: p["unit_policy"].update({"ProtectSystem": "off"}),
    lambda p: p["unit_policy"].update({"User": "root"}),
    lambda p: p["unit_policy"].update({"TimeoutStartSec": "infinity"}),
    lambda p: p["unit_policy"].update({"KillMode": "process"}),
    lambda p: p["unit_policy"].update({"Restart": "always"}),
    lambda p: p["unit_policy"].pop("PrivateNetwork"),
])
def test_network_fisolation_and_write_path_cannot_expand(mutate):
    plan = proposed_plan_for_review(SHA)
    mutate(plan)
    with pytest.raises(ObservationDesignRejected, match="SANDBOX_POLICY_DRIFT"):
        review_observational_operator_design(plan)


@pytest.mark.parametrize("release", [
    "draft", "", "A" * 40, "b" * 39, "b" * 41,
    "../../unsafe" + "a" * 30, "1234;true", None,
])
def test_release_sha_format_required_not_alone_approval(release):
    plan = proposed_plan_for_review(release if release is not None else "")
    plan["release_sha"] = release
    with pytest.raises(ObservationDesignRejected, match="IMMUTABLE_SHA_REQUIRED"):
        review_observational_operator_design(plan)


def test_caller_cannot_insert_extra_root_or_paper_override_fields():
    plan = proposed_plan_for_review(SHA)
    plan["sudo"] = True
    with pytest.raises(ObservationDesignRejected, match="PLAN_SCHEMA"):
        review_observational_operator_design(plan)


def test_bool_zero_cannot_impersonate_false():
    plan = proposed_plan_for_review(SHA)
    plan["paper_execution_enabled"] = 0
    with pytest.raises(ObservationDesignRejected, match="ISOLATION_DRIFT"):
        review_observational_operator_design(plan)
