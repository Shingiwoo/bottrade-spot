#!/usr/bin/env python3
from __future__ import annotations

"""Fail-closed Owner Continuity -> P3 route-source adapter.

This module does not qualify trades and does not alter P3 causal provenance
rules. It only supplements a current P2 snapshot with immutable post-activation
owner registrations when the exact detection_id is absent from current P2.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

for _root in (Path(__file__).resolve().parents[1], Path("/home/coin_screener_v4_0_0_rc1_1/app")):
    if (_root / "screener_v33" / "config.py").is_file():
        if str(_root) not in sys.path:
            sys.path.insert(0, str(_root))
        break
from screener_v33.config import is_excluded_spot_symbol

MODEL = "SPOT_V4_P3_OWNER_ROUTE_CONTINUITY_V1"
SCHEMA_VERSION = "1.0.0"
OWNER_MODEL = "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1"
OWNER_POLICY = "FROZEN_REGISTRATION_POST_ACTIVATION_V1"
OWNER_PRODUCER = "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1"

_REQUIRED_OWNER_FIELDS = (
    "detection_id",
    "symbol",
    "primary_cell",
    "primary_lane",
    "primary_strategy",
    "registered_at",
)
_FALSE_SAFETY_FIELDS = (
    "canonical_ready_eligible",
    "historical_backfill",
    "historical_structure_reconstruction",
    "live_order_change",
    "paper_execution_mutation",
    "production_mutation",
    "ready_allowed",
    "ready_mutation",
    "selection_uses_outcome",
    "strategy_mutation",
    "telegram_mutation",
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _identity(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("detection_id") or ""),
        str(row.get("symbol") or "").upper(),
        str(row.get("primary_cell") or ""),
        str(row.get("primary_lane") or ""),
        str(row.get("primary_strategy") or ""),
    )


def validate_registration(registration: Mapping[str, Any], *, watermark: Any) -> list[str]:
    errors: list[str] = []
    watermark_ts = _ts(watermark)
    if watermark_ts is None:
        return ["OWNER_PERSISTENCE_WATERMARK_INVALID"]
    if registration.get("model") != OWNER_MODEL:
        errors.append("OWNER_REGISTRATION_MODEL_MISMATCH")
    if is_excluded_spot_symbol(str(registration.get("symbol") or "").upper()):
        errors.append("OWNER_SYMBOL_EXCLUDED_ASSET")
    if registration.get("owner_persistence_policy") != OWNER_POLICY:
        errors.append("OWNER_PERSISTENCE_POLICY_MISMATCH")
    if registration.get("owner_persistence_eligible") is not True:
        errors.append("OWNER_PERSISTENCE_NOT_ELIGIBLE")
    if _iso(registration.get("owner_persistence_not_before")) != _iso(watermark_ts):
        errors.append("OWNER_PERSISTENCE_WATERMARK_MISMATCH")
    if registration.get("execution_effect") != "NONE":
        errors.append("OWNER_EXECUTION_EFFECT_UNSAFE")
    for key in _FALSE_SAFETY_FIELDS:
        if registration.get(key) is not False:
            errors.append(f"OWNER_{key.upper()}_UNSAFE")
    for key in _REQUIRED_OWNER_FIELDS:
        if registration.get(key) in (None, ""):
            errors.append(f"OWNER_{key.upper()}_MISSING")
    registered_at = _ts(registration.get("registered_at"))
    if registered_at is None:
        errors.append("OWNER_REGISTERED_AT_INVALID")
    elif registered_at < watermark_ts:
        errors.append("OWNER_REGISTRATION_PRE_POLICY")
    return sorted(set(errors))


def load_owner_source(registration_dir: Path, watermark_file: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    audit: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "enabled": False,
        "registration_dir": str(registration_dir),
        "watermark_file": str(watermark_file),
        "watermark": None,
        "registration_file_count": 0,
        "valid_registration_count": 0,
        "invalid_registration_count": 0,
        "invalid_state_counts": {},
        "excluded_registration_count": 0,
        "excluded_registration_symbols": [],
        "source_errors": [],
        "crypto_only_policy": "CANONICAL_IS_EXCLUDED_SPOT_SYMBOL",
    }
    if not registration_dir.is_dir():
        audit["source_errors"].append("OWNER_REGISTRATION_DIR_MISSING")
        return {}, audit
    if not watermark_file.is_file():
        audit["source_errors"].append("OWNER_PERSISTENCE_WATERMARK_FILE_MISSING")
        return {}, audit
    watermark = watermark_file.read_text(encoding="utf-8").strip()
    if _ts(watermark) is None:
        audit["source_errors"].append("OWNER_PERSISTENCE_WATERMARK_INVALID")
        return {}, audit
    audit["watermark"] = _iso(watermark)

    valid: dict[str, dict[str, Any]] = {}
    invalid_counts: Counter[str] = Counter()
    for path in sorted(registration_dir.glob("*.json")):
        audit["registration_file_count"] += 1
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("JSON_OBJECT_REQUIRED")
        except Exception as exc:
            invalid_counts[f"INVALID_JSON:{type(exc).__name__}"] += 1
            continue
        errors = validate_registration(raw, watermark=watermark)
        if "OWNER_SYMBOL_EXCLUDED_ASSET" in errors:
            audit["excluded_registration_count"] += 1
            audit["excluded_registration_symbols"].append(str(raw.get("symbol") or "").upper())
        if errors:
            audit["invalid_registration_count"] += 1
            for error in errors:
                invalid_counts[error] += 1
            continue
        detection_id = str(raw.get("detection_id"))
        if detection_id in valid:
            audit["invalid_registration_count"] += 1
            invalid_counts["OWNER_DETECTION_ID_DUPLICATE"] += 1
            valid.pop(detection_id, None)
            continue
        valid[detection_id] = deepcopy(raw)

    audit["valid_registration_count"] = len(valid)
    audit["excluded_registration_symbols"] = sorted(set(audit["excluded_registration_symbols"]))
    audit["invalid_state_counts"] = dict(sorted(invalid_counts.items()))
    audit["enabled"] = True
    return valid, audit


def augment_arbitrator(
    arbitrator: Mapping[str, Any],
    *,
    registration_dir: Path,
    watermark_file: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]], list[str]]:
    """Return P2 routes plus eligible frozen-owner fallback routes.

    Current P2 always wins. A matching frozen registration is used only to
    verify exact identity of the current route, never to replace it.
    """
    effective = deepcopy(dict(arbitrator))
    source_routes = list(effective.get("routes") or [])
    routes = [
        route for route in source_routes
        if not (isinstance(route, Mapping) and is_excluded_spot_symbol(str(route.get("symbol") or "").upper()))
    ]
    excluded_current_routes = [
        route for route in source_routes
        if isinstance(route, Mapping) and is_excluded_spot_symbol(str(route.get("symbol") or "").upper())
    ]
    valid_regs, audit = load_owner_source(registration_dir, watermark_file)
    audit["current_p2_excluded_route_count"] = len(excluded_current_routes)
    audit["current_p2_excluded_symbols"] = sorted({str(route.get("symbol") or "").upper() for route in excluded_current_routes})
    fatal_errors: list[str] = []
    fallback_by_detection: dict[str, dict[str, Any]] = {}

    current_ids: set[str] = set()
    current_counts: Counter[str] = Counter()
    for route in routes:
        if not isinstance(route, Mapping):
            continue
        detection_id = str(route.get("detection_id") or "")
        if not detection_id:
            continue
        current_counts[detection_id] += 1
        current_ids.add(detection_id)
        registration = valid_regs.get(detection_id)
        if registration is not None and _identity(route) != _identity(registration):
            fatal_errors.append(f"P2_OWNER_IDENTITY_MISMATCH:{detection_id}")
    for detection_id, count in current_counts.items():
        if count > 1:
            fatal_errors.append(f"P2_DETECTION_ID_DUPLICATE:{detection_id}:{count}")

    fallback_routes: list[dict[str, Any]] = []
    if audit.get("enabled") is True:
        for detection_id, registration in sorted(valid_regs.items()):
            if detection_id in current_ids:
                continue
            fallback = {
                "detection_id": detection_id,
                "symbol": str(registration.get("symbol") or "").upper(),
                "primary_cell": registration.get("primary_cell"),
                "primary_lane": registration.get("primary_lane"),
                "primary_strategy": registration.get("primary_strategy"),
                "promotable": True,
                "ready_allowed": False,
                "execution_effect": "NONE",
                "conflict_state": "FROZEN_OWNER_CONTINUATION",
                "arbitration_reason": "OWNER_CONTINUITY_FALLBACK_AFTER_CURRENT_P2_ABSENCE",
                "p3_route_source": "FROZEN_OWNER_REGISTRATION",
                "owner_binding_source": "FROZEN_REGISTRATION",
                "owner_persistence_policy": OWNER_POLICY,
                "owner_registered_at": registration.get("registered_at"),
                "owner_persistence_not_before": registration.get("owner_persistence_not_before"),
            }
            fallback_routes.append(fallback)
            fallback_by_detection[detection_id] = registration

    effective["routes"] = routes + fallback_routes
    audit["current_p2_source_route_count"] = len(source_routes)
    audit["current_p2_route_count"] = len(routes)
    audit["fallback_route_count"] = len(fallback_routes)
    audit["effective_route_count"] = len(effective["routes"])
    audit["current_p2_precedence"] = True
    audit["fatal_errors"] = sorted(set(fatal_errors))
    return effective, audit, fallback_by_detection, sorted(set(fatal_errors))


def validate_fallback_provenance(registration: Mapping[str, Any], provenance: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if is_excluded_spot_symbol(str(registration.get("symbol") or "").upper()):
        return ["FROZEN_OWNER_SYMBOL_EXCLUDED_ASSET"]
    identity = provenance.get("identity")
    if not isinstance(identity, Mapping):
        return ["FROZEN_OWNER_PROVENANCE_IDENTITY_MISSING"]
    expected = {
        "detection_id": str(registration.get("detection_id") or ""),
        "symbol": str(registration.get("symbol") or "").upper(),
        "matrix_cell": str(registration.get("primary_cell") or ""),
        "lane": str(registration.get("primary_lane") or ""),
        "strategy_id": str(registration.get("primary_strategy") or ""),
        "producer": OWNER_PRODUCER,
    }
    actual = {
        "detection_id": str(identity.get("detection_id") or ""),
        "symbol": str(identity.get("symbol") or "").upper(),
        "matrix_cell": str(identity.get("matrix_cell") or ""),
        "lane": str(identity.get("lane") or ""),
        "strategy_id": str(identity.get("strategy_id") or ""),
        "producer": str(identity.get("producer") or ""),
    }
    for key, expected_value in expected.items():
        if actual[key] != expected_value:
            errors.append(f"FROZEN_OWNER_PROVENANCE_{key.upper()}_MISMATCH")

    registered_at = _ts(registration.get("registered_at"))
    choch_at = _ts(provenance.get("first_choch_at"))
    if registered_at is None:
        errors.append("FROZEN_OWNER_REGISTERED_AT_INVALID")
    if choch_at is None:
        errors.append("FROZEN_OWNER_CHOCH_AT_INVALID")
    elif registered_at is not None and not registered_at < choch_at:
        errors.append("FROZEN_OWNER_PROVENANCE_NOT_POST_REGISTRATION")
    return sorted(set(errors))