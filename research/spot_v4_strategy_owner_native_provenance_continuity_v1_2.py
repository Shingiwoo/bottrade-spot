#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only owner continuity policy layered on native provenance V1.

The original structure detector/provenance producer remains unchanged. This
module changes only owner lifecycle semantics after an immutable P2 owner has
been registered. A frozen registration may continue after a transient latest-P2
snapshot disappears, but only for registrations created under an explicit new
activation watermark and stamped with this exact policy. Older registrations
are never revived.
"""

from collections import Counter
from datetime import datetime
import importlib.util
from pathlib import Path
from typing import Any, Callable, Mapping

OWNER_PERSISTENCE_POLICY = "FROZEN_REGISTRATION_POST_ACTIVATION_V1"
MODEL = "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2"


def _load_base():
    source = Path(__file__).with_name("spot_v4_strategy_owner_native_provenance_v1.py")
    if not source.is_file():
        source = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_owner_native_provenance_v1/observer.py")
    spec = importlib.util.spec_from_file_location("spot_v4_strategy_owner_native_provenance_v1_base_for_continuity", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("OWNER_PROVENANCE_V1_BASE_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()
SAFETY = BASE.SAFETY
_ts = BASE._ts
_iso = BASE._iso
_atomic_json = BASE._atomic_json
validate_arbitrator = BASE.validate_arbitrator


def register_current_routes(
    arbitrator: Mapping[str, Any],
    *,
    root: Path,
    observed_at: datetime,
    forward_not_before: datetime,
    owner_persistence_not_before: datetime,
) -> Counter[str]:
    stats: Counter[str] = Counter()
    for route in BASE._route_map(arbitrator).values():
        if route.get("promotable") is not True or route.get("ready_allowed") is not False or route.get("execution_effect") != "NONE":
            continue
        symbol = str(route.get("symbol") or "").upper()
        if BASE.is_excluded_spot_symbol(symbol):
            stats["excluded_asset_skipped"] += 1
            continue
        detected = BASE._ts(route.get("detection_at"))
        if detected is None or detected < forward_not_before:
            stats["skipped_pre_forward"] += 1
            continue
        det = str(route.get("detection_id") or "")
        path = root / "registrations" / f"{det}.json"
        if path.exists():
            stats["registration_reused"] += 1
            continue
        eligible = observed_at >= owner_persistence_not_before
        registration = {
            "model": BASE.MODEL,
            "schema_version": BASE.SCHEMA_VERSION,
            "detection_id": det,
            "symbol": str(route.get("symbol") or "").upper(),
            "primary_cell": route.get("primary_cell"),
            "primary_lane": route.get("primary_lane"),
            "primary_strategy": route.get("primary_strategy"),
            "detection_at": BASE._iso(detected),
            "registered_at": BASE._iso(observed_at),
            "forward_not_before": BASE._iso(forward_not_before),
            "source_p2_observed_at": arbitrator.get("observed_at"),
            "source_p2_route_sha256": BASE._sha(route),
            "owner_persistence_policy": OWNER_PERSISTENCE_POLICY if eligible else None,
            "owner_persistence_not_before": BASE._iso(owner_persistence_not_before),
            "owner_persistence_eligible": eligible,
            **BASE.SAFETY,
        }
        BASE._atomic_json(path, registration, immutable=True)
        stats["registered"] += 1
    return stats


def resolve_owner_route(
    current: Mapping[str, Mapping[str, Any]],
    registration: Mapping[str, Any],
    *,
    owner_persistence_not_before: datetime,
) -> tuple[str, dict[str, Any] | None]:
    det = str(registration.get("detection_id") or "")
    live = current.get(det)
    expected = {
        "symbol": str(registration.get("symbol") or "").upper(),
        "primary_cell": str(registration.get("primary_cell") or ""),
        "primary_lane": str(registration.get("primary_lane") or ""),
        "primary_strategy": str(registration.get("primary_strategy") or ""),
    }
    if BASE.is_excluded_spot_symbol(expected["symbol"]):
        return "EXCLUDED_ASSET", None
    if isinstance(live, Mapping):
        route = dict(live)
        if BASE.is_excluded_spot_symbol(str(route.get("symbol") or "").upper()):
            return "EXCLUDED_ASSET", None
        mismatch = (
            route.get("promotable") is not True
            or route.get("ready_allowed") is not False
            or route.get("execution_effect") != "NONE"
            or str(route.get("symbol") or "").upper() != expected["symbol"]
            or str(route.get("primary_cell") or "") != expected["primary_cell"]
            or str(route.get("primary_lane") or "") != expected["primary_lane"]
            or str(route.get("primary_strategy") or "") != expected["primary_strategy"]
        )
        if mismatch:
            return "WAIT_P2_OWNER_IDENTITY_MISMATCH", None
        route["owner_binding_source"] = "CURRENT_P2_ROUTE"
        route["owner_persistence_policy"] = OWNER_PERSISTENCE_POLICY
        return "CURRENT_P2_ROUTE", route

    registered = BASE._ts(registration.get("registered_at"))
    if registered is None or registered < owner_persistence_not_before:
        return "WAIT_P2_OWNER_RECONFIRMATION", None
    if registration.get("owner_persistence_policy") != OWNER_PERSISTENCE_POLICY or registration.get("owner_persistence_eligible") is not True:
        return "WAIT_P2_OWNER_RECONFIRMATION", None
    if BASE._ts(registration.get("owner_persistence_not_before")) != owner_persistence_not_before:
        return "WAIT_FROZEN_OWNER_POLICY_MISMATCH", None
    if not det or not all(expected.values()):
        return "WAIT_FROZEN_OWNER_REGISTRATION_INCOMPLETE", None
    if registration.get("ready_allowed") is not False or registration.get("execution_effect") != "NONE":
        return "WAIT_FROZEN_OWNER_REGISTRATION_UNSAFE", None
    return "FROZEN_REGISTRATION", {
        "detection_id": det,
        "symbol": expected["symbol"],
        "primary_cell": expected["primary_cell"],
        "primary_lane": expected["primary_lane"],
        "primary_strategy": expected["primary_strategy"],
        "detection_at": registration.get("detection_at"),
        "promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
        "owner_binding_source": "FROZEN_REGISTRATION",
        "owner_persistence_policy": OWNER_PERSISTENCE_POLICY,
    }


def run_cycle(
    *,
    arbitrator_path: Path,
    output_root: Path,
    union_root: Path,
    legacy_signal_dir: Path,
    forward_not_before: datetime,
    owner_persistence_not_before: datetime,
    observed_at: datetime | None = None,
    fetcher: Callable[[str, str, datetime, int], list[list[Any]]] = BASE.fetch_closed_klines,
) -> dict[str, Any]:
    now = observed_at or datetime.now(BASE.UTC)
    arbitrator = BASE._read_json(arbitrator_path)
    errors = validate_arbitrator(arbitrator)
    if errors:
        raise RuntimeError("UNSAFE_ARBITRATOR:" + ",".join(errors))
    registration_stats = register_current_routes(
        arbitrator,
        root=output_root,
        observed_at=now,
        forward_not_before=forward_not_before,
        owner_persistence_not_before=owner_persistence_not_before,
    )
    current = BASE._route_map(arbitrator)
    states: Counter[str] = Counter()
    samples: list[dict[str, Any]] = []
    signals_dir = output_root / "signals"
    signals_dir.mkdir(parents=True, exist_ok=True)
    fetch_errors: list[dict[str, str]] = []

    registrations = output_root / "registrations"
    for path in sorted(registrations.glob("*.json")) if registrations.is_dir() else []:
        registration = BASE._read_json(path)
        det = str(registration.get("detection_id") or "")
        registration_symbol = str(registration.get("symbol") or "").upper()
        if BASE.is_excluded_spot_symbol(registration_symbol):
            states["EXCLUDED_ASSET_SKIPPED"] += 1
            continue
        existing = BASE._signal_for_detection(signals_dir, det)
        if existing is not None:
            states["NATIVE_PROVENANCE_FROZEN"] += 1
            continue
        owner_state, route = resolve_owner_route(
            current,
            registration,
            owner_persistence_not_before=owner_persistence_not_before,
        )
        if route is None:
            states[owner_state] += 1
            continue
        if owner_state == "FROZEN_REGISTRATION":
            states["FROZEN_OWNER_CONTINUATION"] += 1
        symbol = str(route.get("symbol") or "").upper()
        try:
            k5 = fetcher(symbol, "5m", now, 300)
            k15 = fetcher(symbol, "15m", now, 300)
            s5 = BASE.smc.structure_events(BASE.frame_from_klines(k5), left=2, right=2)
            s15 = BASE.smc.structure_events(BASE.frame_from_klines(k15), left=3, right=2)
            state, signal = BASE.build_signal_from_events(
                route,
                registration,
                structure_5m=s5,
                structure_15m=s15,
                observed_at=now,
            )
            states[state] += 1
            if signal is not None:
                signal["owner_binding_source"] = route.get("owner_binding_source")
                signal["owner_persistence_policy"] = route.get("owner_persistence_policy")
                signal["signal_sha256"] = BASE._sha({k: v for k, v in signal.items() if k != "signal_sha256"})
                BASE._atomic_json(signals_dir / f"{signal['signal_id']}.json", signal, immutable=True)
            if len(samples) < 12:
                samples.append({
                    "detection_id": det,
                    "symbol": symbol,
                    "primary_cell": route.get("primary_cell"),
                    "owner_binding_source": route.get("owner_binding_source"),
                    "state": state,
                    "signal_id": signal.get("signal_id") if signal else None,
                })
        except Exception as exc:
            states["OBSERVATION_ERROR"] += 1
            fetch_errors.append({"detection_id": det, "symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    union = BASE.refresh_union(union_root=union_root, source_dirs=[legacy_signal_dir, signals_dir])
    summary = {
        "model": MODEL,
        "schema_version": "1.2.0",
        "observed_at": BASE._iso(now),
        "forward_not_before": BASE._iso(forward_not_before),
        "source_arbitrator_observed_at": arbitrator.get("observed_at"),
        "registration_counts": dict(registration_stats),
        "state_counts": dict(sorted(states.items())),
        "signal_count": len(list(signals_dir.glob("MSP-SO-*.json"))),
        "fetch_error_count": len(fetch_errors),
        "errors": fetch_errors[:20],
        "samples": samples,
        "union_signal_count": union.get("signal_count"),
        "union_excluded_signal_files_skipped": union.get("excluded_signal_files_skipped", 0),
        "crypto_only_policy": "CANONICAL_IS_EXCLUDED_SPOT_SYMBOL",
        "market_fetch": True,
        "market_fetch_scope": "CLOSED_5M_15M_CONTEXT_WITH_POST_REGISTRATION_EVENT_ADMISSION_ONLY",
        "native_event_admission": "EVENT_AT_STRICTLY_AFTER_REGISTRATION",
        "owner_persistence_policy": OWNER_PERSISTENCE_POLICY,
        "owner_persistence_not_before": BASE._iso(owner_persistence_not_before),
        "pre_policy_registrations_revived": False,
        **BASE.SAFETY,
    }
    BASE._atomic_json(output_root / "latest.json", summary)
    return summary
