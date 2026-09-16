#!/usr/bin/env python3
from __future__ import annotations

"""Exact P3-bound timing refresh for the Spot V4 P4 shadow intake.

This module does not detect structure or fetch market data. It exact-joins an
eligible P3 route to the current native signal-union record, delegates timing
semantics to the already-pinned Entry Timing Paired Shadow collector, and
writes only to a dedicated refresh root. Existing timing cohorts are untouched.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_P3_P4_TIMING_REFRESH_V1"
SCHEMA_VERSION = "1.0.0"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P3_PASS_STATE = "PROVENANCE_GATE_PASS_SHADOW"
TIMING_MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1"
STRUCTURE_MODEL = "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"
ELIGIBLE_LANES = frozenset({"FAST", "MEDIUM"})
EXECUTION_EFFECT = "NONE"
SAFETY_FLAGS = (
    "production_mutation",
    "strategy_mutation",
    "ready_mutation",
    "paper_execution_mutation",
    "telegram_mutation",
    "live_order_change",
)
DEFAULT_RUNTIME_COLLECTOR = Path(
    "/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_entry_timing_paired_shadow_v1.py"
)
DEFAULT_RUNTIME_COLLECTOR_SHA256 = (
    "4a633ec3ce1ab9f130b742d95d347086d49ae49a5777afb570e93866ad7ae4e4"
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


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(payload) if isinstance(payload, Mapping) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(path)


def _immutable_write(path: Path, payload: Mapping[str, Any]) -> bool:
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        if path.read_text(encoding="utf-8") != body:
            raise RuntimeError(f"IMMUTABLE_TIMING_REFRESH_COLLISION:{path.name}")
        return False
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(path)
    return True


def validate_p3(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != P3_MODEL:
        errors.append("P3_MODEL_MISMATCH")
    if payload.get("source_integrity") != "PASS":
        errors.append("P3_SOURCE_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE":
        errors.append("P3_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("P3_READY_ALLOWED_UNSAFE")
    if payload.get("p4_shadow_only") is not True:
        errors.append("P3_P4_SHADOW_ONLY_REQUIRED")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("P3_OUTCOME_SELECTION_UNSAFE")
    if payload.get("historical_structure_reconstruction") is not False:
        errors.append("P3_HISTORICAL_RECONSTRUCTION_UNSAFE")
    for key in SAFETY_FLAGS:
        if payload.get(key) is not False:
            errors.append(f"P3_{key.upper()}_UNSAFE")
    if not isinstance(payload.get("routes"), list):
        errors.append("P3_ROUTES_INVALID")
    return sorted(set(errors))


def _eligible_route_errors(route: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if route.get("state") != P3_PASS_STATE:
        errors.append("P3_ROUTE_STATE_NOT_PASS")
    if route.get("p4_shadow_eligible") is not True:
        errors.append("P3_ROUTE_NOT_P4_ELIGIBLE")
    if route.get("p2_promotable") is not True:
        errors.append("P3_ROUTE_P2_PROMOTABLE_REQUIRED")
    if route.get("ready_allowed") is not False:
        errors.append("P3_ROUTE_READY_ALLOWED_UNSAFE")
    if route.get("execution_effect") != "NONE":
        errors.append("P3_ROUTE_EXECUTION_EFFECT_UNSAFE")
    lane = str(route.get("primary_lane") or "").upper()
    if lane not in ELIGIBLE_LANES:
        errors.append("P3_ROUTE_TIMING_LANE_UNSUPPORTED")
    for name, value in (
        ("SYMBOL", route.get("symbol")),
        ("DETECTION_ID", route.get("detection_id")),
        ("SIGNAL_ID", route.get("signal_id")),
        ("PRIMARY_CELL", route.get("primary_cell")),
        ("PRIMARY_STRATEGY", route.get("primary_strategy")),
        ("PROVENANCE_SHA256", route.get("provenance_sha256")),
    ):
        if not str(value or "").strip():
            errors.append(f"P3_ROUTE_{name}_MISSING")
    return sorted(set(errors))


def _signal_identity_errors(route: Mapping[str, Any], signal: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    provenance = signal.get("structure_provenance")
    if not isinstance(provenance, Mapping):
        return ["SIGNAL_NATIVE_STRUCTURE_PROVENANCE_MISSING"]
    if provenance.get("model") != STRUCTURE_MODEL:
        errors.append("SIGNAL_STRUCTURE_PROVENANCE_MODEL_MISMATCH")
    p_identity = provenance.get("identity") if isinstance(provenance.get("identity"), Mapping) else {}

    route_symbol = str(route.get("symbol") or "").upper()
    route_detection = str(route.get("detection_id") or "")
    route_signal = str(route.get("signal_id") or "")
    route_lane = str(route.get("primary_lane") or "").upper()
    route_cell = str(route.get("primary_cell") or "").upper()
    route_strategy = str(route.get("primary_strategy") or "").upper()
    route_provenance = str(route.get("provenance_sha256") or "")

    if str(signal.get("signal_id") or "") != route_signal:
        errors.append("SIGNAL_IDENTITY_SIGNAL_ID_MISMATCH")
    if str(signal.get("symbol") or "").upper() != route_symbol:
        errors.append("SIGNAL_IDENTITY_SYMBOL_MISMATCH")
    signal_detection = str(signal.get("detection_id") or p_identity.get("detection_id") or "")
    if signal_detection != route_detection:
        errors.append("SIGNAL_IDENTITY_DETECTION_ID_MISMATCH")
    signal_lane = str(signal.get("lane") or signal.get("mode") or p_identity.get("lane") or "").upper()
    if signal_lane != route_lane:
        errors.append("SIGNAL_IDENTITY_LANE_MISMATCH")
    if str(p_identity.get("matrix_cell") or p_identity.get("strategy_cell") or "").upper() != route_cell:
        errors.append("SIGNAL_IDENTITY_CELL_MISMATCH")
    signal_strategy = str(signal.get("strategy_id") or p_identity.get("strategy_id") or "").upper()
    if signal_strategy != route_strategy:
        errors.append("SIGNAL_IDENTITY_STRATEGY_MISMATCH")
    if str(provenance.get("provenance_sha256") or "") != route_provenance:
        errors.append("SIGNAL_PROVENANCE_SHA256_MISMATCH")
    decision_at = _ts(signal.get("decision_at") or provenance.get("decision_at"))
    provenance_at = _ts(provenance.get("decision_at"))
    if decision_at is None or provenance_at is None:
        errors.append("SIGNAL_DECISION_TIMESTAMP_INVALID")
    elif provenance_at > decision_at:
        errors.append("SIGNAL_PROVENANCE_AFTER_DECISION")
    return sorted(set(errors))


def _pair_errors(route: Mapping[str, Any], pair: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if pair.get("model") != TIMING_MODEL:
        errors.append("TIMING_MODEL_MISMATCH")
    if pair.get("execution_effect") != "NONE":
        errors.append("TIMING_EXECUTION_EFFECT_UNSAFE")
    if pair.get("selection_uses_outcome") is not False:
        errors.append("TIMING_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FLAGS:
        if pair.get(key) is not False:
            errors.append(f"TIMING_{key.upper()}_UNSAFE_OR_MISSING")
    identity = pair.get("identity") if isinstance(pair.get("identity"), Mapping) else {}
    if str(identity.get("signal_id") or "") != str(route.get("signal_id") or ""):
        errors.append("TIMING_SIGNAL_IDENTITY_MISMATCH")
    if str(identity.get("detection_id") or "") != str(route.get("detection_id") or ""):
        errors.append("TIMING_DETECTION_IDENTITY_MISMATCH")
    if str(identity.get("symbol") or "").upper() != str(route.get("symbol") or "").upper():
        errors.append("TIMING_SYMBOL_IDENTITY_MISMATCH")
    if str(pair.get("lane") or "").upper() != str(route.get("primary_lane") or "").upper():
        errors.append("TIMING_LANE_IDENTITY_MISMATCH")
    if str(identity.get("matrix_cell") or "").upper() != str(route.get("primary_cell") or "").upper():
        errors.append("TIMING_CELL_IDENTITY_MISMATCH")
    if str(pair.get("provenance_sha256") or "") != str(route.get("provenance_sha256") or ""):
        errors.append("TIMING_PROVENANCE_SHA256_MISMATCH")
    alternative = pair.get("alternative")
    if not isinstance(alternative, Mapping):
        errors.append("TIMING_ALTERNATIVE_INVALID")
    return sorted(set(errors))


def _load_runtime_build_one(path: Path, expected_sha256: str | None) -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    if not path.is_file():
        raise RuntimeError(f"RUNTIME_TIMING_COLLECTOR_MISSING:{path}")
    actual = _file_sha256(path)
    if expected_sha256 and actual != expected_sha256:
        raise RuntimeError(f"RUNTIME_TIMING_COLLECTOR_SHA256_MISMATCH:{actual}")
    spec = importlib.util.spec_from_file_location("spot_v4_entry_timing_paired_shadow_collector_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"RUNTIME_TIMING_COLLECTOR_IMPORT_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    build_one = getattr(module, "build_one", None)
    if not callable(build_one):
        raise RuntimeError("RUNTIME_TIMING_BUILD_ONE_MISSING")
    return build_one


def run_refresh(
    p3_payload: Mapping[str, Any],
    *,
    signal_root: Path,
    output_root: Path,
    build_one: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    observed_at: Any | None = None,
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    p3_errors = validate_p3(p3_payload)
    routes: list[dict[str, Any]] = []
    if not p3_errors:
        for raw in p3_payload.get("routes", []):
            if not isinstance(raw, Mapping):
                routes.append({
                    "state": "TIMING_REFRESH_REJECTED_P3_ROUTE_INVALID",
                    "errors": ["P3_ROUTE_INVALID"],
                    "execution_effect": "NONE",
                })
                continue
            if raw.get("p4_shadow_eligible") is not True:
                routes.append({
                    "symbol": str(raw.get("symbol") or "").upper(),
                    "detection_id": str(raw.get("detection_id") or ""),
                    "signal_id": str(raw.get("signal_id") or ""),
                    "state": "UPSTREAM_BLOCKED",
                    "errors": [],
                    "execution_effect": "NONE",
                })
                continue

            base = {
                "symbol": str(raw.get("symbol") or "").upper(),
                "detection_id": str(raw.get("detection_id") or ""),
                "signal_id": str(raw.get("signal_id") or ""),
                "primary_cell": str(raw.get("primary_cell") or "").upper(),
                "primary_lane": str(raw.get("primary_lane") or "").upper(),
                "primary_strategy": str(raw.get("primary_strategy") or "").upper(),
                "provenance_sha256": str(raw.get("provenance_sha256") or ""),
                "execution_effect": "NONE",
                "errors": [],
            }
            route_errors = _eligible_route_errors(raw)
            if route_errors:
                base["state"] = "TIMING_REFRESH_REJECTED_P3_CONTRACT"
                base["errors"] = route_errors
                routes.append(base)
                continue

            signal_path = signal_root / "signals" / f"{base['signal_id']}.json"
            base["source_signal_path"] = str(signal_path)
            signal = _load(signal_path)
            if signal is None:
                base["state"] = "TIMING_REFRESH_WAIT_NATIVE_SIGNAL"
                base["errors"] = ["NATIVE_SIGNAL_MISSING_OR_INVALID"]
                routes.append(base)
                continue

            identity_errors = _signal_identity_errors(raw, signal)
            if identity_errors:
                base["state"] = "TIMING_REFRESH_REJECTED_SIGNAL_IDENTITY"
                base["errors"] = identity_errors
                routes.append(base)
                continue

            try:
                pair = dict(build_one(signal))
            except Exception as exc:
                base["state"] = "TIMING_REFRESH_REJECTED_BUILD_ERROR"
                base["errors"] = [f"{type(exc).__name__}:{exc}"]
                routes.append(base)
                continue

            pair_errors = _pair_errors(raw, pair)
            if pair_errors:
                base["state"] = "TIMING_REFRESH_REJECTED_PAIR_CONTRACT"
                base["errors"] = pair_errors
                routes.append(base)
                continue

            alternative = pair.get("alternative") if isinstance(pair.get("alternative"), Mapping) else {}
            state = str(alternative.get("state") or "")
            provenance_sha = base["provenance_sha256"]
            attempt_name = f"{base['detection_id']}__{base['signal_id']}__{provenance_sha}.json"
            attempt_path = output_root / "pair_attempts" / attempt_name
            latest_pair_path = output_root / "pairs" / f"{base['signal_id']}.json"
            created = _immutable_write(attempt_path, pair)
            _atomic_write(latest_pair_path, pair)
            base.update({
                "state": "TIMING_REFRESH_ENTRY_WINDOW_OPEN" if state == "ENTRY_WINDOW_OPEN" else "TIMING_REFRESH_WAIT_EVIDENCE",
                "alternative_state": state,
                "candidate_entry_at": alternative.get("candidate_entry_at"),
                "candidate_entry_price": alternative.get("candidate_entry_price"),
                "candidate_entry_source": alternative.get("candidate_entry_source"),
                "attempt_created": created,
                "attempt_path": str(attempt_path),
                "pair_path": str(latest_pair_path),
                "pair_shadow_sha256": pair.get("shadow_sha256"),
            })
            routes.append(base)

    state_counts = Counter(str(row.get("state") or "UNKNOWN") for row in routes)
    rejects = [row for row in routes if "REJECTED" in str(row.get("state") or "")]
    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "integrity": "PASS" if not p3_errors and not rejects else "FAIL",
        "integrity_errors": p3_errors,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_structure_reconstruction": False,
        "market_fetch": False,
        "existing_timing_cohort_mutation": False,
        "source_p3_model": p3_payload.get("model"),
        "source_p3_observed_at": p3_payload.get("observed_at"),
        "source_p3_gate_sha256": p3_payload.get("gate_sha256"),
        "source_p3_route_count": p3_payload.get("route_count"),
        "source_p3_p4_shadow_eligible_count": p3_payload.get("p4_shadow_eligible_count"),
        "signal_root": str(signal_root),
        "output_root": str(output_root),
        "route_count": len(routes),
        "route_state_counts": dict(sorted(state_counts.items())),
        "timing_refresh_open_count": sum(1 for r in routes if r.get("state") == "TIMING_REFRESH_ENTRY_WINDOW_OPEN"),
        "timing_refresh_wait_count": sum(1 for r in routes if r.get("state") == "TIMING_REFRESH_WAIT_EVIDENCE"),
        "routes": routes,
        "contract": {
            "source": "P3_P4_ELIGIBLE_ROUTE_TO_NATIVE_SIGNAL_UNION_EXACT_JOIN",
            "identity_join": "signal_id + detection_id + symbol + lane + matrix_cell + strategy + provenance_sha256",
            "timing_policy_owner": "PINNED_SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1",
            "fast_contract": "15M_STRUCTURE_OWNER__5M_EXECUTION_REFINEMENT__1H_CONTEXT_NON_BLOCKING",
            "existing_timing_root_mutation": False,
            "canonical_ready_eligible": False,
        },
    }
    result["refresh_sha256"] = _sha(result)
    _atomic_write(output_root / "latest.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Exact P3-bound timing refresh for P4 shadow intake")
    parser.add_argument("--p3-latest", required=True, type=Path)
    parser.add_argument("--signal-root", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--runtime-collector", type=Path, default=DEFAULT_RUNTIME_COLLECTOR)
    parser.add_argument("--runtime-collector-sha256", default=DEFAULT_RUNTIME_COLLECTOR_SHA256)
    args = parser.parse_args()

    p3 = _load(args.p3_latest)
    if p3 is None:
        raise SystemExit("P3_LATEST_JSON_INVALID")
    build_one = _load_runtime_build_one(args.runtime_collector, args.runtime_collector_sha256 or None)
    result = run_refresh(
        p3,
        signal_root=args.signal_root,
        output_root=args.output_root,
        build_one=build_one,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
