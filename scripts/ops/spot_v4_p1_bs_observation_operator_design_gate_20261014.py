"""P1 BS-only OBSERVATION operator *design* gate. Pure source, never a service.

This module validates a proposed immutable service manifest for G1 reviewers.
It does NOT execute commands, create users/directories/units/approvals, read
the private root ledger, attest market issuer, send to BE, or promote P1.
All accepted results are DESIGN_CONSISTENT_REVIEW_ONLY (not operational PASS).
"""
from __future__ import annotations

import re
from typing import Any, Mapping

MODEL = "SPOT_V4_P1_BS_OBSERVATION_OPERATOR_DESIGN_V1"
STATE = "/var/lib/bottrade-spot-s8/bs-observation-v1"
MARKET = "/run/bottrade-spot-p1-bs-observation/market/market.sock"
ROOT_BROKER = "/run/bottrade-spot-p1-bs-observation/root/stage.sock"
APPROVAL = "/etc/bottrade-spot-s8/APPROVED_P1_BS_OBSERVATION_ONCE_V1.json"
PAPER_STATE = "/var/lib/bottrade-spot-s8/bs"
PAPER_MARKER = "/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER"
UNIT = "spot-p1-bs-observation-v1.service"
SHA = re.compile(r"[0-9a-f]{40}\Z")

REQUIRED_POLICY = {
    "Type": "oneshot",
    "PrivateNetwork": "yes",
    "RestrictAddressFamilies": "AF_UNIX",
    "IPAddressDeny": "any",
    "NoNewPrivileges": "yes",
    "CapabilityBoundingSet": "",
    "AmbientCapabilities": "",
    "ProtectSystem": "strict",
    "ProtectHome": "yes",
    "PrivateTmp": "yes",
    "PrivateDevices": "yes",
    "RestrictNamespaces": "yes",
    "RestrictSUIDSGID": "yes",
    "ProtectControlGroups": "yes",
    "ProtectKernelTunables": "yes",
    "ProtectKernelModules": "yes",
    "LockPersonality": "yes",
    "UMask": "0077",
    "Restart": "no",
    "TimeoutStartSec": "600s",
    "TimeoutStopSec": "20s",
    "KillMode": "control-group",
    "SendSIGKILL": "yes",
    "ReadWritePaths": STATE,
}
KEYS = frozenset({
    "model", "unit_name", "mode", "workload", "release_sha", "executable",
    "operator_script", "service_user", "service_group", "state_root",
    "market_uds", "root_stage_uds", "approval_marker", "paper_marker_required",
    "paper_execution_enabled", "telegram_enabled", "be_enabled",
    "live_orders_enabled", "ready_mutation_enabled", "market_http_direct",
    "unit_policy",
})


class ObservationDesignRejected(ValueError):
    """The BS-only proposal violates a non-negotiable isolation invariant."""


def review_observational_operator_design(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Check *structure only*. No branch/release or signature is trusted."""
    if not isinstance(plan, Mapping) or frozenset(plan) != KEYS:
        raise ObservationDesignRejected("BS_OBSERVATION_PLAN_SCHEMA")
    release = plan["release_sha"]
    if not isinstance(release, str) or not SHA.fullmatch(release):
        raise ObservationDesignRejected("BS_OBSERVATION_IMMUTABLE_SHA_REQUIRED")
    root = "/opt/bottrade-spot/releases/" + release
    fixed = {
        "model": MODEL,
        "unit_name": UNIT,
        "mode": "OBSERVATION_ONLY",
        "workload": "BS_ONLY",
        "service_user": "spotv4observe",
        "service_group": "spotv4observe",
        "state_root": STATE,
        "market_uds": MARKET,
        "root_stage_uds": ROOT_BROKER,
        "approval_marker": APPROVAL,
        "paper_marker_required": False,
        "paper_execution_enabled": False,
        "telegram_enabled": False,
        "be_enabled": False,
        "live_orders_enabled": False,
        "ready_mutation_enabled": False,
        "market_http_direct": False,
        "executable": root + "/venv/bin/python",
        "operator_script": root + "/app/scripts/ops/spot_v4_p1_bs_observation_once_approved_v1.py",
    }
    for key, expected in fixed.items():
        actual = plan[key]
        # Avoid 0 == False coercion; booleans require exact bool identities.
        if actual != expected or type(actual) is not type(expected):
            raise ObservationDesignRejected("BS_OBSERVATION_ISOLATION_DRIFT:" + key)
    supplied = plan["unit_policy"]
    if (not isinstance(supplied, dict)
            or supplied != REQUIRED_POLICY
            or any(type(k) is not str or type(v) is not str
                   for k, v in supplied.items())):
        raise ObservationDesignRejected("BS_OBSERVATION_SANDBOX_POLICY_DRIFT")
    # There is deliberately no knob to share the existing S8/PAPER state or
    # bypass review by importing a root broker from the old trial.
    assert plan["state_root"] != PAPER_STATE
    assert plan["approval_marker"] != PAPER_MARKER
    return {
        "model": MODEL,
        "status": "BS_OBSERVATION_DESIGN_CONSISTENT_REVIEW_ONLY",
        "release_sha_format_checked": True,
        "release_immutability_verified": False,
        "g1_independent_review_approved": False,
        "new_service_uid_provisioned": False,
        "market_issuer_authenticated": False,
        "g27_new_owner_contract_reviewed": False,
        "root_broker_committed_receipt": False,
        "p1_runtime_accepted": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def proposed_plan_for_review(release_sha: str) -> dict[str, Any]:
    """Supply human-readable design fields; not authority or deployment."""
    root = "/opt/bottrade-spot/releases/" + release_sha
    return {
        "model": MODEL,
        "unit_name": UNIT,
        "mode": "OBSERVATION_ONLY",
        "workload": "BS_ONLY",
        "release_sha": release_sha,
        "executable": root + "/venv/bin/python",
        "operator_script": root + "/app/scripts/ops/spot_v4_p1_bs_observation_once_approved_v1.py",
        "service_user": "spotv4observe",
        "service_group": "spotv4observe",
        "state_root": STATE,
        "market_uds": MARKET,
        "root_stage_uds": ROOT_BROKER,
        "approval_marker": APPROVAL,
        "paper_marker_required": False,
        "paper_execution_enabled": False,
        "telegram_enabled": False,
        "be_enabled": False,
        "live_orders_enabled": False,
        "ready_mutation_enabled": False,
        "market_http_direct": False,
        "unit_policy": dict(REQUIRED_POLICY),
    }
