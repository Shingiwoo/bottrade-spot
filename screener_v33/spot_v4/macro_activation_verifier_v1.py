from __future__ import annotations

"""Weekly Macro M9D guarded auto-publish and activation verifier.

M9D is the only M9 layer allowed to call M1 publish_baseline(). The first
production publication is canary-gated. Broad auto-publish remains blocked
until a real canary has completed M4/UMC + M5 presentation verification.
"""

from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .macro_baseline_v1 import (
    MacroBaselinePublishError,
    validate_baseline,
    publish_baseline,
)
from .macro_reasoning_bridge_v1 import CANDIDATE_MODEL, payload_hash

ACTIVATION_RECEIPT_MODEL = "SPOT_V4_MACRO_ACTIVATION_RECEIPT_V1"
ACTIVATION_VERIFICATION_MODEL = "SPOT_V4_MACRO_ACTIVATION_VERIFICATION_V1"
CANARY_AUTH_MODEL = "SPOT_V4_MACRO_M9D_CANARY_AUTHORIZATION_V1"
CANARY_VERIFIED_MODEL = "SPOT_V4_MACRO_M9D_CANARY_VERIFIED_V1"
ROLLBACK_RECEIPT_MODEL = "SPOT_V4_MACRO_ACTIVATION_ROLLBACK_V1"
SCHEMA_VERSION = "1.0.0"

DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"

DEFAULT_LIVE_ROOT_URL = "http://127.0.0.1:8877/api/v3/live-root"

TRANSIENT_VERIFY_STATUSES = {
    "WAIT_BASELINE_VALID_FROM",
    "WAIT_NATURAL_CYCLE",
    "WAIT_M4_UMC",
    "WAIT_M5_PRESENTATION",
}
HARD_FAIL_PREFIX = "FAIL_CLOSED_"


class MacroActivationError(RuntimeError):
    pass


class MacroActivationValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _hash(prefix: str, value: Any, size: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()[:size]


def _parse_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        stamp = value
    elif isinstance(value, str) and value.strip():
        try:
            stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        return None
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise MacroActivationValidationError(("TIMEZONE_REQUIRED",))
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _authority() -> dict[str, Any]:
    return {
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
        "changes_bs_decision": False,
        "changes_canonical_ready": False,
        "changes_paper_execution": False,
        "changes_canonical_telegram": False,
        "changes_be": False,
        "changes_live_order": False,
    }


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except Exception as exc:
        raise MacroActivationError(f"JSON_READ_FAILED:{path}") from exc
    if not isinstance(value, Mapping):
        raise MacroActivationError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = _read_json(path)
        if _canonical(existing or {}) != _canonical(dict(payload)):
            raise MacroActivationError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def _state_root(value: Path | str) -> Path:
    root = Path(value)
    if root.name == "spot_v4_macro_context_v1":
        raise MacroActivationError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    return root


def _candidate_expected_hash(candidate: Mapping[str, Any]) -> str:
    body = dict(candidate)
    body.pop("content_hash", None)
    return payload_hash(body)


def validate_baseline_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(candidate, Mapping):
        raise MacroActivationValidationError(("candidate:MAPPING_REQUIRED",))
    row = dict(candidate)
    errors: list[str] = []
    if row.get("schema") != CANDIDATE_MODEL:
        errors.append(f"candidate.schema:MUST_EQUAL_{CANDIDATE_MODEL}")
    if row.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"candidate.schema_version:MUST_EQUAL_{SCHEMA_VERSION}")
    if row.get("m1_validation") != "PASS":
        errors.append("candidate.m1_validation:MUST_BE_PASS")
    if row.get("publish_status") != "NOT_PUBLISHED":
        errors.append("candidate.publish_status:MUST_BE_NOT_PUBLISHED")
    if row.get("requires_m9d_publication") is not True:
        errors.append("candidate.requires_m9d_publication:MUST_BE_TRUE")
    if row.get("auto_publish_enabled") is not False:
        errors.append("candidate.auto_publish_enabled:MUST_BE_FALSE")
    if row.get("publication_authority") != "NONE":
        errors.append("candidate.publication_authority:MUST_BE_NONE")
    if row.get("decision_authority") != "NONE":
        errors.append("candidate.decision_authority:MUST_BE_NONE")
    if row.get("ready_effect") != "NONE":
        errors.append("candidate.ready_effect:MUST_BE_NONE")
    if row.get("execution_effect") != "NONE":
        errors.append("candidate.execution_effect:MUST_BE_NONE")
    if not row.get("candidate_id"):
        errors.append("candidate.candidate_id:REQUIRED")
    if row.get("content_hash") != _candidate_expected_hash(row):
        errors.append("candidate.content_hash:MISMATCH")

    baseline = row.get("baseline")
    if not isinstance(baseline, Mapping):
        errors.append("candidate.baseline:MAPPING_REQUIRED")
    else:
        try:
            base = validate_baseline(baseline, require_content_hash=True)
        except Exception as exc:
            errors.append(f"candidate.baseline:INVALID:{type(exc).__name__}:{exc}")
        else:
            if row.get("baseline_content_hash") != base.get("content_hash"):
                errors.append("candidate.baseline_content_hash:MISMATCH")
            if row.get("week_id") != base.get("week_id"):
                errors.append("candidate.week_id:BASELINE_MISMATCH")
    if errors:
        raise MacroActivationValidationError(errors)
    return row


def _activation_id(candidate: Mapping[str, Any]) -> str:
    return _hash(
        "MAV-",
        {
            "candidate_id": candidate["candidate_id"],
            "baseline_id": candidate["baseline"]["baseline_id"],
            "baseline_hash": candidate["baseline_content_hash"],
        },
    )


def _receipt_path(root: Path, candidate: Mapping[str, Any]) -> Path:
    return root / "automation" / "activation_receipts" / f"{_activation_id(candidate)}.json"


def _verification_path(root: Path, activation_id: str) -> Path:
    return root / "automation" / "activation_verifications" / f"{activation_id}.json"


def authorize_canary(
    candidate: Mapping[str, Any],
    *,
    state_root: Path | str,
    authorized_at: datetime,
    operator_reference: str,
) -> dict[str, Any]:
    row = validate_baseline_candidate(candidate)
    root = _state_root(state_root)
    if authorized_at.tzinfo is None or authorized_at.utcoffset() is None:
        raise MacroActivationValidationError(("authorized_at:TIMEZONE_REQUIRED",))
    if not str(operator_reference or "").strip():
        raise MacroActivationValidationError(("operator_reference:REQUIRED",))
    auth = {
        "schema": CANARY_AUTH_MODEL,
        "schema_version": SCHEMA_VERSION,
        "candidate_id": row["candidate_id"],
        "week_id": row["week_id"],
        "baseline_id": row["baseline"]["baseline_id"],
        "baseline_content_hash": row["baseline_content_hash"],
        "authorized_at": _iso(authorized_at),
        "operator_reference": str(operator_reference),
        "one_time_canary": True,
        "broad_enablement": False,
        **_authority(),
    }
    path = root / "automation" / "canary_authorizations" / f"{row['candidate_id']}.json"
    created = _immutable_json(path, auth)
    return {
        "status": "CANARY_AUTHORIZED",
        "authorization_path": str(path),
        "idempotent": not created,
        **auth,
    }


def _canary_verified(root: Path) -> dict[str, Any] | None:
    row = _read_json(root / "automation" / "m9d_canary_verified.json")
    if not row:
        return None
    if row.get("schema") != CANARY_VERIFIED_MODEL:
        raise MacroActivationError("CANARY_VERIFIED_SCHEMA_INVALID")
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        if row.get(key) != "NONE":
            raise MacroActivationError(f"CANARY_VERIFIED_AUTHORITY_INVALID:{key}")
    return row


def _canary_authorized(root: Path, candidate: Mapping[str, Any]) -> bool:
    candidate_id = str(candidate.get("candidate_id") or "")
    row = _read_json(
        root / "automation" / "canary_authorizations" / f"{candidate_id}.json"
    )
    if not row:
        return False
    return (
        row.get("schema") == CANARY_AUTH_MODEL
        and row.get("candidate_id") == candidate.get("candidate_id")
        and row.get("baseline_id") == candidate.get("baseline", {}).get("baseline_id")
        and row.get("baseline_content_hash") == candidate.get("baseline_content_hash")
        and row.get("one_time_canary") is True
        and row.get("broad_enablement") is False
    )


def publish_candidate(
    candidate: Mapping[str, Any],
    *,
    state_root: Path | str,
    now: datetime,
    auto_publish_enabled: bool,
) -> dict[str, Any]:
    row = validate_baseline_candidate(candidate)
    root = _state_root(state_root)
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroActivationValidationError(("now:TIMEZONE_REQUIRED",))
    point = now.astimezone(UTC)

    if not auto_publish_enabled:
        return {
            "status": "AUTO_PUBLISH_DISABLED",
            "candidate_id": row["candidate_id"],
            "baseline_id": row["baseline"]["baseline_id"],
            "baseline_content_hash": row["baseline_content_hash"],
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }

    receipt_path = _receipt_path(root, row)
    existing_receipt = _read_json(receipt_path)
    if existing_receipt:
        return {
            "status": "ALREADY_PUBLISHED_WAIT_VERIFY",
            "candidate_id": row["candidate_id"],
            "baseline_id": existing_receipt.get("baseline_id"),
            "baseline_content_hash": existing_receipt.get("baseline_content_hash"),
            "activation_id": existing_receipt.get("activation_id"),
            "activation_receipt_path": str(receipt_path),
            "activation_mode": existing_receipt.get("activation_mode"),
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }

    canary_verified = _canary_verified(root)
    if canary_verified:
        activation_mode = "BROAD_AUTO"
    else:
        if not _canary_authorized(root, row):
            return {
                "status": "WAIT_CANARY_AUTHORIZATION",
                "candidate_id": row["candidate_id"],
                "baseline_id": row["baseline"]["baseline_id"],
                "baseline_content_hash": row["baseline_content_hash"],
                "pointer_mutation": False,
                "external_work_executed": False,
                "network_call_count": 0,
                **_authority(),
            }
        activation_mode = "CANARY"

    previous_pointer = _read_json(root / "macro_baseline_active.json")
    result = publish_baseline(row["baseline"], state_root=root, activated_at=point)
    active = _read_json(root / "macro_baseline_active.json")
    if not active:
        raise MacroActivationError("ACTIVE_POINTER_MISSING_AFTER_PUBLISH")
    if active.get("baseline_id") != result.baseline_id or active.get("content_hash") != result.content_hash:
        raise MacroActivationError("ACTIVE_POINTER_MISMATCH_AFTER_PUBLISH")

    activation_id = _activation_id(row)
    receipt = {
        "schema": ACTIVATION_RECEIPT_MODEL,
        "schema_version": SCHEMA_VERSION,
        "activation_id": activation_id,
        "activation_mode": activation_mode,
        "candidate_id": row["candidate_id"],
        "week_id": row["week_id"],
        "baseline_id": result.baseline_id,
        "baseline_content_hash": result.content_hash,
        "candidate_content_hash": row["content_hash"],
        "activated_at": active.get("activated_at"),
        "baseline_path": result.baseline_path,
        "active_pointer_path": result.active_pointer_path,
        "m1_publish_status": result.status,
        "m1_publish_idempotent": bool(result.idempotent),
        "verification_status": "PENDING_NATURAL_CYCLE",
        "previous_active_pointer": previous_pointer,
        "auto_publish_enabled": True,
        "broad_enablement_allowed_before_canary_verify": False,
        **_authority(),
    }
    _immutable_json(receipt_path, receipt)
    return {
        "status": "PUBLISHED_WAIT_NATURAL_CYCLE",
        "activation_receipt_path": str(receipt_path),
        "pointer_mutation": True,
        "external_work_executed": True,
        "network_call_count": 0,
        **receipt,
    }


def _hard_fail(
    reason: str,
    *,
    receipt: Mapping[str, Any],
    network_call_count: int = 0,
    details: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "status": HARD_FAIL_PREFIX + str(reason),
        "activation_id": receipt.get("activation_id"),
        "baseline_id": receipt.get("baseline_id"),
        "baseline_content_hash": receipt.get("baseline_content_hash"),
        "pointer_mutation": False,
        "external_work_executed": False,
        "network_call_count": int(network_call_count),
        "details": dict(details or {}),
        **_authority(),
    }


def _wait(
    status: str,
    *,
    receipt: Mapping[str, Any],
    network_call_count: int = 0,
    details: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if status not in TRANSIENT_VERIFY_STATUSES:
        raise MacroActivationError(f"UNKNOWN_WAIT_STATUS:{status}")
    return {
        "status": status,
        "activation_id": receipt.get("activation_id"),
        "baseline_id": receipt.get("baseline_id"),
        "baseline_content_hash": receipt.get("baseline_content_hash"),
        "pointer_mutation": False,
        "external_work_executed": False,
        "network_call_count": int(network_call_count),
        "details": dict(details or {}),
        **_authority(),
    }


def fetch_local_live_root(
    url: str = DEFAULT_LIVE_ROOT_URL,
    *,
    timeout_seconds: float = 3.0,
) -> dict[str, Any]:
    parsed = urlparse(str(url))
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise MacroActivationError("LIVE_ROOT_URL_MUST_BE_LOCALHOST_HTTP")
    request = Request(url, headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=float(timeout_seconds)) as response:
            if int(response.status) != 200:
                raise MacroActivationError(f"LIVE_ROOT_HTTP_{response.status}")
            payload = json.loads(response.read().decode("utf-8"))
    except MacroActivationError:
        raise
    except Exception as exc:
        raise MacroActivationError(f"LIVE_ROOT_FETCH_FAILED:{type(exc).__name__}") from exc
    if not isinstance(payload, Mapping):
        raise MacroActivationError("LIVE_ROOT_JSON_OBJECT_REQUIRED")
    return dict(payload)


def verify_activation(
    *,
    state_root: Path | str,
    activation_receipt: Mapping[str, Any],
    now: datetime,
    live_root: Mapping[str, Any] | None = None,
    umc_state_path: Path | str | None = None,
    allow_loopback_fetch: bool = False,
    persist: bool = False,
) -> dict[str, Any]:
    root = _state_root(state_root)
    receipt = dict(activation_receipt)
    if receipt.get("schema") != ACTIVATION_RECEIPT_MODEL:
        raise MacroActivationValidationError(("activation_receipt:INVALID_SCHEMA",))
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroActivationValidationError(("now:TIMEZONE_REQUIRED",))
    point = now.astimezone(UTC)
    activated = _parse_ts(receipt.get("activated_at"))
    if activated is None:
        return _hard_fail("ACTIVATED_AT_INVALID", receipt=receipt)

    pointer = _read_json(root / "macro_baseline_active.json")
    if not pointer:
        return _hard_fail("ACTIVE_POINTER_MISSING", receipt=receipt)
    if pointer.get("baseline_id") != receipt.get("baseline_id"):
        return _hard_fail("ACTIVE_BASELINE_ID_MISMATCH", receipt=receipt)
    if pointer.get("content_hash") != receipt.get("baseline_content_hash"):
        return _hard_fail("ACTIVE_BASELINE_HASH_MISMATCH", receipt=receipt)
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        if pointer.get(key) != "NONE":
            return _hard_fail(f"ACTIVE_POINTER_AUTHORITY_{key.upper()}", receipt=receipt)

    baseline_path = Path(str(pointer.get("baseline_path") or ""))
    if not baseline_path.is_absolute():
        baseline_path = root / baseline_path
    baseline = _read_json(baseline_path)
    if not baseline:
        return _hard_fail("BASELINE_FILE_MISSING", receipt=receipt)
    try:
        validated = validate_baseline(baseline, require_content_hash=True)
    except Exception as exc:
        return _hard_fail(
            "BASELINE_FILE_INVALID",
            receipt=receipt,
            details={"error": f"{type(exc).__name__}:{exc}"},
        )
    if validated.get("content_hash") != receipt.get("baseline_content_hash"):
        return _hard_fail("BASELINE_FILE_HASH_MISMATCH", receipt=receipt)

    valid_from = _parse_ts(validated.get("valid_from"))
    if valid_from is not None and point < valid_from:
        return _wait(
            "WAIT_BASELINE_VALID_FROM",
            receipt=receipt,
            details={"valid_from": _iso(valid_from), "now": _iso(point)},
        )

    umc_path = (
        Path(umc_state_path)
        if umc_state_path is not None
        else root.parent / "spot_v4_unified_market_context_v1" / "latest.json"
    )
    if not umc_path.is_absolute():
        raise MacroActivationValidationError(("umc_state_path:ABSOLUTE_REQUIRED",))
    umc = _read_json(umc_path)
    if not umc:
        return _wait("WAIT_NATURAL_CYCLE", receipt=receipt, details={"umc_path": str(umc_path)})
    observed = _parse_ts(umc.get("observed_at"))
    if observed is None or observed <= activated:
        return _wait(
            "WAIT_NATURAL_CYCLE",
            receipt=receipt,
            details={"umc_observed_at": umc.get("observed_at"), "activated_at": receipt.get("activated_at")},
        )

    macro = umc.get("current_macro_context")
    if not isinstance(macro, Mapping):
        return _wait("WAIT_M4_UMC", receipt=receipt, details={"reason": "CURRENT_MACRO_CONTEXT_MISSING"})
    if macro.get("baseline_id") != receipt.get("baseline_id"):
        return _hard_fail(
            "M4_BASELINE_ID_MISMATCH",
            receipt=receipt,
            details={"m4_baseline_id": macro.get("baseline_id")},
        )
    if macro.get("status") not in {"AVAILABLE", "STALE"}:
        return _hard_fail(
            "M4_STATUS_INVALID_AFTER_VALID_FROM",
            receipt=receipt,
            details={"m4_status": macro.get("status"), "degraded_sources": macro.get("degraded_sources")},
        )
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        if macro.get(key) != "NONE":
            return _hard_fail(f"M4_AUTHORITY_{key.upper()}", receipt=receipt)

    policy = umc.get("macro_context_policy")
    if not isinstance(policy, Mapping):
        return _hard_fail("UMC_MACRO_POLICY_MISSING", receipt=receipt)
    if policy.get("role") != "ADDITIVE_CONTEXT_ONLY" or policy.get("core_context_gate") is not False:
        return _hard_fail("UMC_MACRO_POLICY_ESCALATION", receipt=receipt)
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        if policy.get(key) != "NONE":
            return _hard_fail(f"UMC_POLICY_AUTHORITY_{key.upper()}", receipt=receipt)
    for key in (
        "strategy_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        if umc.get(key) is not False:
            return _hard_fail(f"UMC_{key.upper()}_VIOLATION", receipt=receipt)

    network_calls = 0
    presentation = dict(live_root) if isinstance(live_root, Mapping) else None
    if presentation is None and allow_loopback_fetch:
        try:
            presentation = fetch_local_live_root()
            network_calls = 1
        except MacroActivationError as exc:
            return _wait(
                "WAIT_M5_PRESENTATION",
                receipt=receipt,
                network_call_count=1,
                details={"error": str(exc)},
            )
    if presentation is None:
        return _wait("WAIT_M5_PRESENTATION", receipt=receipt)

    p_macro = presentation.get("current_macro_context")
    if not isinstance(p_macro, Mapping):
        return _hard_fail(
            "M5_CURRENT_MACRO_CONTEXT_MISSING",
            receipt=receipt,
            network_call_count=network_calls,
        )
    if p_macro.get("baseline_id") != receipt.get("baseline_id"):
        return _hard_fail(
            "M5_BASELINE_ID_MISMATCH",
            receipt=receipt,
            network_call_count=network_calls,
            details={"m5_baseline_id": p_macro.get("baseline_id")},
        )
    if p_macro.get("presentation_only") is not True:
        return _hard_fail("M5_PRESENTATION_ONLY_FALSE", receipt=receipt, network_call_count=network_calls)
    for key in ("decision_authority", "ready_effect", "execution_effect"):
        if p_macro.get(key) != "NONE":
            return _hard_fail(f"M5_AUTHORITY_{key.upper()}", receipt=receipt, network_call_count=network_calls)
    ui = presentation.get("ui")
    if not isinstance(ui, Mapping):
        return _hard_fail("M5_UI_MISSING", receipt=receipt, network_call_count=network_calls)
    if ui.get("presentation_only") is not True:
        return _hard_fail("M5_UI_PRESENTATION_ONLY_FALSE", receipt=receipt, network_call_count=network_calls)
    if ui.get("decision_authority") != "NONE" or ui.get("execution_effect") != "NONE":
        return _hard_fail("M5_UI_AUTHORITY_ESCALATION", receipt=receipt, network_call_count=network_calls)

    verification = {
        "schema": ACTIVATION_VERIFICATION_MODEL,
        "schema_version": SCHEMA_VERSION,
        "verification_id": _hash(
            "MAVR-",
            {
                "activation_id": receipt["activation_id"],
                "umc_observed_at": umc.get("observed_at"),
                "macro_context_id": macro.get("macro_context_id"),
                "baseline_hash": receipt["baseline_content_hash"],
            },
        ),
        "activation_id": receipt["activation_id"],
        "activation_mode": receipt.get("activation_mode"),
        "candidate_id": receipt.get("candidate_id"),
        "week_id": receipt.get("week_id"),
        "baseline_id": receipt["baseline_id"],
        "baseline_content_hash": receipt["baseline_content_hash"],
        "activated_at": receipt["activated_at"],
        "verified_at": _iso(point),
        "umc_observed_at": umc.get("observed_at"),
        "macro_context_id": macro.get("macro_context_id"),
        "m4_status": macro.get("status"),
        "m4_source_complete": macro.get("source_complete"),
        "m5_presentation_verified": True,
        "natural_cycle_verified": True,
        "authority_boundary_verified": True,
        "status": "PASS_ACTIVATION_VERIFIED",
        "network_call_count": network_calls,
        **_authority(),
    }

    verification_path = _verification_path(root, receipt["activation_id"])
    if persist:
        _immutable_json(verification_path, verification)
        if receipt.get("activation_mode") == "CANARY":
            canary = {
                "schema": CANARY_VERIFIED_MODEL,
                "schema_version": SCHEMA_VERSION,
                "activation_id": receipt["activation_id"],
                "verification_id": verification["verification_id"],
                "candidate_id": receipt.get("candidate_id"),
                "week_id": receipt.get("week_id"),
                "baseline_id": receipt["baseline_id"],
                "baseline_content_hash": receipt["baseline_content_hash"],
                "verified_at": _iso(point),
                "broad_auto_publish_unlocked": True,
                **_authority(),
            }
            _immutable_json(root / "automation" / "m9d_canary_verified.json", canary)

    return {
        **verification,
        "verification_path": str(verification_path),
        "pointer_mutation": False,
        "external_work_executed": False,
    }


def rollback_activation(
    *,
    state_root: Path | str,
    activation_receipt: Mapping[str, Any],
    reason: str,
    now: datetime,
) -> dict[str, Any]:
    root = _state_root(state_root)
    receipt = dict(activation_receipt)
    if receipt.get("schema") != ACTIVATION_RECEIPT_MODEL:
        raise MacroActivationValidationError(("activation_receipt:INVALID_SCHEMA",))
    if now.tzinfo is None or now.utcoffset() is None:
        raise MacroActivationValidationError(("now:TIMEZONE_REQUIRED",))
    active_path = root / "macro_baseline_active.json"
    current = _read_json(active_path)
    if current and (
        current.get("baseline_id") != receipt.get("baseline_id")
        or current.get("content_hash") != receipt.get("baseline_content_hash")
    ):
        raise MacroActivationError("ROLLBACK_ACTIVE_POINTER_NO_LONGER_OWNS_TARGET")

    previous = receipt.get("previous_active_pointer")
    restored_baseline = None
    if isinstance(previous, Mapping) and previous:
        _atomic_json(active_path, previous)
        prev_path = Path(str(previous.get("baseline_path") or ""))
        if not prev_path.is_absolute():
            prev_path = root / prev_path
        restored_baseline = _read_json(prev_path)
        if restored_baseline:
            _atomic_json(root / "latest_baseline.json", restored_baseline)
    else:
        try:
            active_path.unlink()
        except FileNotFoundError:
            pass
        try:
            (root / "latest_baseline.json").unlink()
        except FileNotFoundError:
            pass

    rollback = {
        "schema": ROLLBACK_RECEIPT_MODEL,
        "schema_version": SCHEMA_VERSION,
        "rollback_id": _hash(
            "MARB-",
            {"activation_id": receipt["activation_id"], "reason": str(reason)},
        ),
        "activation_id": receipt["activation_id"],
        "rolled_back_baseline_id": receipt.get("baseline_id"),
        "rolled_back_baseline_hash": receipt.get("baseline_content_hash"),
        "restored_baseline_id": previous.get("baseline_id") if isinstance(previous, Mapping) else None,
        "restored_baseline_hash": previous.get("content_hash") if isinstance(previous, Mapping) else None,
        "rolled_back_at": _iso(now),
        "reason": str(reason),
        "immutable_baseline_retained_for_audit": True,
        "pointer_mutation": True,
        **_authority(),
    }
    path = root / "automation" / "activation_rollbacks" / f"{rollback['rollback_id']}.json"
    _immutable_json(path, rollback)
    _atomic_json(
        root / "latest_summary.json",
        {
            "schema": ROLLBACK_RECEIPT_MODEL,
            "status": "ROLLED_BACK",
            "rollback_id": rollback["rollback_id"],
            "activation_id": receipt["activation_id"],
            "baseline_id": rollback["restored_baseline_id"],
            "content_hash": rollback["restored_baseline_hash"],
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        },
    )
    return {**rollback, "rollback_path": str(path)}


def _load_candidates(root: Path, expected_week_id: str) -> list[dict[str, Any]]:
    base = root / "automation" / "baseline_candidates"
    if not base.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(base.glob("*.json")):
        raw = _read_json(path)
        if not raw:
            continue
        try:
            row = validate_baseline_candidate(raw)
        except MacroActivationValidationError:
            continue
        if row.get("week_id") == expected_week_id:
            rows.append(row)
    return rows


def automation_activation_tick(
    *,
    state_root: Path | str,
    expected_week_id: str,
    now: datetime,
    auto_publish_enabled: bool,
    allow_loopback_fetch: bool = True,
    auto_rollback_hard_failure: bool = True,
) -> dict[str, Any]:
    root = _state_root(state_root)
    if not auto_publish_enabled:
        return {
            "status": "AUTO_PUBLISH_DISABLED",
            "week_id": expected_week_id,
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }

    candidates = _load_candidates(root, expected_week_id)
    if not candidates:
        return {
            "status": "NOOP_NO_BASELINE_CANDIDATE",
            "week_id": expected_week_id,
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }
    if len(candidates) != 1:
        return {
            "status": "FAIL_CLOSED_MULTIPLE_BASELINE_CANDIDATES",
            "week_id": expected_week_id,
            "candidate_ids": [x["candidate_id"] for x in candidates],
            "pointer_mutation": False,
            "external_work_executed": False,
            "network_call_count": 0,
            **_authority(),
        }

    candidate = candidates[0]
    receipt = _read_json(_receipt_path(root, candidate))
    if not receipt:
        return publish_candidate(
            candidate,
            state_root=root,
            now=now,
            auto_publish_enabled=True,
        )

    verification = verify_activation(
        state_root=root,
        activation_receipt=receipt,
        now=now,
        allow_loopback_fetch=allow_loopback_fetch,
        persist=True,
    )
    if (
        auto_rollback_hard_failure
        and str(verification.get("status") or "").startswith(HARD_FAIL_PREFIX)
    ):
        rollback = rollback_activation(
            state_root=root,
            activation_receipt=receipt,
            reason=str(verification["status"]),
            now=now,
        )
        return {
            **verification,
            "status": verification["status"] + "_ROLLED_BACK",
            "pointer_mutation": True,
            "external_work_executed": True,
            "rollback": rollback,
        }
    return verification


__all__ = [
    "ACTIVATION_RECEIPT_MODEL",
    "ACTIVATION_VERIFICATION_MODEL",
    "CANARY_AUTH_MODEL",
    "CANARY_VERIFIED_MODEL",
    "ROLLBACK_RECEIPT_MODEL",
    "SCHEMA_VERSION",
    "MacroActivationError",
    "MacroActivationValidationError",
    "validate_baseline_candidate",
    "authorize_canary",
    "publish_candidate",
    "verify_activation",
    "rollback_activation",
    "fetch_local_live_root",
    "automation_activation_tick",
]
