#!/usr/bin/env python3
from __future__ import annotations

"""One lightweight Spot V4 multi-strategy paper/lifecycle cycle.

The producer consumes existing Continuation READY, Early Entry, and Macro
Context evidence.  It performs an exact detection_id join, freezes causal
geometry before outcome, tracks every admitted signal in one common 1M paper
lifecycle, and edits the original Telegram message.  Live exchange orders are
not implemented by this program.
"""

import argparse
from datetime import UTC, datetime
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping

import requests

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.dynamic_target_ladder import build_dynamic_target_ladder  # noqa: E402
from screener_v33.config import is_excluded_spot_symbol  # noqa: E402
from screener_v33.client import BinancePublicClient  # noqa: E402
from screener_v33.spot_v4.causal_market_context_v1 import (  # noqa: E402
    build_causal_market_context,
)
from screener_v33.spot_v4.multi_strategy_paper import (  # noqa: E402
    EXECUTION_EFFECT,
    MACRO_SCALP_REGIME,
    MODEL,
    STRATEGY_EXECUTION_POLICIES,
    SignalStore,
    TelegramMessageStore,
    TERMINAL_STATES,
    adapt_continuation_ready,
    adapt_macro_scalp,
    apply_1m_bar,
    build_continuation_decision_context,
    build_macro_decision_context,
    build_macro_scalp_execution_plan,
    canonical_json,
    current_observer_price,
    parse_timestamp,
    telegram_send_or_edit,
    utc_iso,
)


DEFAULT_APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
DEFAULT_EARLY_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_early_entry_shadow_v1"
)
DEFAULT_MACRO_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_macro_context_v1"
)
DEFAULT_CONTINUATION_FEEDS = (
    Path("/home/coin_screener_v4_0_0_rc1_1/paper/ready_feed.json"),
    Path("/home/coin_screener_v4_0_0_rc1/paper/ready_feed.json"),
)
MAX_OBSERVER_PRICE_AGE_SECONDS = 300
MAX_1M_CATCHUP_BARS = 1000


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _walk_records(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, Mapping):
        yield dict(value)
        for child in value.values():
            if isinstance(child, (Mapping, list)):
                yield from _walk_records(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_records(child)


def load_records(path: Path) -> list[dict[str, Any]]:
    paths = [path] if path.is_file() else sorted(path.rglob("*.json")) if path.is_dir() else []
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source in paths:
        payload = _json(source)
        for row in _walk_records(payload):
            fingerprint = canonical_json(row)
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            rows.append(row)
    return rows


def _records_by_detection_id(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in load_records(path):
        detection_id = str(row.get("detection_id") or "")
        if not detection_id:
            continue
        old = result.get(detection_id)
        old_at = parse_timestamp((old or {}).get("observed_at"))
        new_at = parse_timestamp(
            row.get("observed_at")
            or row.get("updated_at")
            or row.get("registered_at")
            or row.get("first_discovered_at")
        )
        if old is None or (new_at is not None and (old_at is None or new_at >= old_at)):
            result[detection_id] = row
    return result


def _locked_cutover(state_root: Path, now: datetime) -> datetime:
    path = state_root / "activation_manifest.json"
    existing = _json(path, {})
    if isinstance(existing, Mapping) and existing.get("cutover_at"):
        parsed = parse_timestamp(existing.get("cutover_at"))
        if parsed is None:
            raise RuntimeError("CUTOVER_MANIFEST_INVALID")
        return parsed
    payload = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "cutover_at": utc_iso(now),
        "historical_backfill": False,
        "live_order_change": False,
    }
    _atomic_json(path, payload)
    return now


def _event_at(row: Mapping[str, Any]) -> datetime | None:
    for field in (
        "ready_at",
        "decision_at",
        "observed_at",
        "registered_at",
        "first_discovered_at",
        "detection_executable_fill_at",
    ):
        stamp = parse_timestamp(row.get(field))
        if stamp is not None:
            return stamp
    return None


def _current_observer_price(row: Mapping[str, Any], now: datetime) -> float:
    return current_observer_price(
        row,
        now=now,
        max_age_seconds=MAX_OBSERVER_PRICE_AGE_SECONDS,
    )


def _spot_price_tick_size(client: Any, symbol: str) -> str:
    info = client.get_spot_exchange_info().get(str(symbol).upper())
    if not isinstance(info, Mapping):
        raise ValueError("SPOT_EXCHANGE_INFO_SYMBOL_MISSING")
    for item in info.get("filters") or []:
        if isinstance(item, Mapping) and str(item.get("filterType") or "").upper() == "PRICE_FILTER":
            tick_size = str(item.get("tickSize") or "").strip()
            if tick_size:
                return tick_size
    raise ValueError("SPOT_PRICE_FILTER_TICK_SIZE_MISSING")


class CausalGeometry:
    def __init__(self, app_root: Path):
        module = _load_module(
            app_root / "scripts" / "spot_continuation_rearm_research_v4.py",
            "spot_v4_multi_strategy_geometry_v1",
        )
        self.module = module
        self.core = module._load_core(app_root)
        self.client = self.core["BinancePublicClient"]()

    def build(
        self,
        *,
        symbol: str,
        price: float,
        decision_at: datetime,
        early: Mapping[str, Any],
    ) -> dict[str, Any]:
        geometry = self.module.build_trigger_time_geometry(
            client=self.client,
            symbol=symbol,
            trigger={
                "trigger_at": utc_iso(decision_at),
                "trigger_price": price,
                "contract": {},
            },
            trigger_interval="5m",
            mode="PRE_PUMP_STRUCTURE_ARMED",
            source="MAIN",
            original_record=early,
            candidate_snapshot={"market_guard_pass": True},
            core=self.core,
        )
        source_geometry_state = geometry.get("state")
        source_plan = geometry.get("plan")

        geometry[
            "source_continuation_geometry_state"
        ] = source_geometry_state

        geometry[
            "source_continuation_plan"
        ] = (
            dict(source_plan)
            if isinstance(source_plan, Mapping)
            else source_plan
        )

        strategy_plan = (
            build_macro_scalp_execution_plan(
                geometry
            )
        )

        geometry["plan"] = strategy_plan
        geometry["state"] = strategy_plan["state"]

        geometry[
            "strategy_policy_id"
        ] = strategy_plan["policy_id"]

        geometry[
            "model"
        ] = (
            "SPOT_V4_MACRO_SCALP_"
            "CAUSAL_GEOMETRY_V2"
        )

        geometry["decision_at"] = utc_iso(
            decision_at
        )

        geometry["no_future_bars"] = True

        return geometry

    def clear_cache(self) -> None:
        try:
            self.module.v3.v2.v1.clear_client_kline_cache(self.client)
        except (AttributeError, TypeError):
            pass


def _continuation_feed(explicit: Path | None) -> Path | None:
    if explicit is not None:
        return explicit if explicit.is_file() else None
    return next((path for path in DEFAULT_CONTINUATION_FEEDS if path.is_file()), None)


def _telegram_route() -> tuple[bool, str, str, int | None]:
    enabled = str(os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_ENABLED", "1")).lower() not in {
        "0", "false", "no", "off"
    }
    token = (
        os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_HM_CONTINUATION")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or ""
    ).strip()
    thread_raw = (
        os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_THREAD_ID")
        or os.environ.get("TELEGRAM_THREAD_HM_CONTINUATION")
        or ""
    ).strip()
    try:
        thread = int(thread_raw) if thread_raw else None
    except ValueError:
        thread = None
    return enabled, token, chat, thread


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramMessageStore,
    now: datetime,
) -> dict[str, Any]:
    symbol = str(signal.get("symbol") or "").upper()
    if is_excluded_spot_symbol(symbol):
        return {
            "status": "PASS",
            "action": "NOOP_EXCLUDED_ASSET",
            "symbol": symbol,
        }
    enabled, token, chat, thread = _telegram_route()
    if not enabled:
        return {"status": "DISABLED"}
    if not token or not chat:
        return {"status": "ROUTE_NOT_CONFIGURED"}
    return {
        "status": "PASS",
        **telegram_send_or_edit(
            signal=signal,
            mapping_store=mapping,
            token=token,
            chat_id=chat,
            thread_id=thread,
            post=requests.post,
            rendered_at=now,
        ),
    }


def _frame_rows(frame: Any) -> list[dict[str, Any]]:
    if frame is None or getattr(frame, "empty", True):
        return []
    return [dict(row) for row in frame.to_dict(orient="records")]


def _lifecycle_signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    hits = row.get("first_hit_at") if isinstance(row.get("first_hit_at"), Mapping) else {}
    return (
        row.get("state"),
        row.get("fill_at"),
        row.get("highest_tp_hit"),
        tuple(sorted(hits.items())),
        row.get("invalid_at"),
    )


def settle_common_lifecycle(
    *,
    store: SignalStore,
    client: Any,
    now: datetime,
    telegram_mapping: TelegramMessageStore,
) -> tuple[int, list[dict[str, Any]]]:
    updated_count = 0
    errors: list[dict[str, Any]] = []
    for signal in store.all():
        if str(signal.get("state")) in TERMINAL_STATES:
            continue
        symbol = str(signal.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            continue
        anchor = parse_timestamp(signal.get("observed_at") or signal.get("decision_at"))
        if anchor is None:
            errors.append({"signal_id": signal.get("signal_id"), "error": "LIFECYCLE_ANCHOR_MISSING"})
            continue
        gap_minutes = max(2, int((now - anchor).total_seconds() // 60) + 3)
        if gap_minutes > MAX_1M_CATCHUP_BARS:
            errors.append({
                "signal_id": signal.get("signal_id"),
                "error": "LIFECYCLE_GAP_EXCEEDS_SAFE_CATCHUP",
                "gap_minutes": gap_minutes,
            })
            continue
        try:
            import pandas as pd

            frame = client.get_klines(
                symbol,
                "1m",
                gap_minutes,
                as_of=pd.Timestamp(now),
            )
            current = signal
            before_signature = _lifecycle_signature(current)
            for bar in _frame_rows(frame):
                current = apply_1m_bar(current, bar)
            store.save_lifecycle(current)
            if canonical_json(current) != canonical_json(signal):
                updated_count += 1
            if _lifecycle_signature(current) != before_signature:
                _notify(current, mapping=telegram_mapping, now=now)
        except Exception as exc:
            errors.append({
                "signal_id": signal.get("signal_id"),
                "symbol": symbol,
                "error": f"{type(exc).__name__}:{exc}",
            })
    return updated_count, errors


def run_cycle(
    *,
    app_root: Path,
    state_root: Path,
    early_root: Path,
    macro_root: Path,
    continuation_feed: Path | None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    state_root.mkdir(parents=True, exist_ok=True)
    cutover = _locked_cutover(state_root, now)
    store = SignalStore(state_root)
    telegram_mapping = TelegramMessageStore(state_root / "telegram_messages.json")
    errors: list[dict[str, Any]] = []
    created = {"CONTINUATION_V4": 0, "MACRO_SCALP_V1": 0}
    decision_snapshot_created = 0
    decision_snapshot_errors = 0
    continuation_market_client: BinancePublicClient | None = None
    continuation_market_context = {
        "capture_attempted": 0,
        "captured": 0,
        "complete": 0,
        "partial": 0,
        "capture_errors": 0,
        "retrospective_join": 0,
        "post_decision_context_read": 0,
    }
    macro_pipeline = {
        "registrations_total": 0,
        "after_cutover": 0,
        "exact_join_complete": 0,
        "regime_eligible": 0,

        "observer_skipped_terminal": 0,
        "active_regime_eligible": 0,
        "observer_rejected_stale": 0,
        "observer_rejected_timestamp_missing": 0,
        "observer_rejected_price_missing": 0,

        "fresh_observer_price": 0,
        "geometry_build_complete": 0,

        "source_continuation_policy_ready": 0,
        "source_continuation_policy_blocked": 0,

        "strategy_policy_ready": 0,
        "strategy_policy_blocked": 0,

        "tp_leader_ready": 0,
        "excluded_asset_skipped": 0,
        "created": 0,
        "dedup_existing": 0,
    }
    macro_plan_failures: dict[str, int] = {}
    macro_plan_samples: list[dict[str, Any]] = []

    feed = _continuation_feed(continuation_feed)
    if feed is not None:
        for row in load_records(feed):
            symbol = str(row.get("symbol") or "").upper()
            if is_excluded_spot_symbol(symbol):
                continue
            state = str(row.get("state") or row.get("status") or "").upper()
            event_at = _event_at(row)
            if state not in {"V4_SHADOW_READY", "READY_SIGNAL", "PAPER_READY"}:
                continue
            if event_at is None or event_at < cutover:
                continue
            try:
                frozen, was_created = store.freeze(adapt_continuation_ready(row))
                if was_created:
                    created["CONTINUATION_V4"] += 1
                    market_context = None
                    market_context_error = None
                    continuation_market_context["capture_attempted"] += 1
                    try:
                        if continuation_market_client is None:
                            continuation_market_client = BinancePublicClient()
                        market_context = build_causal_market_context(
                            client=continuation_market_client,
                            symbol=str(frozen.get("symbol") or ""),
                            source_identity_type=str(
                                frozen.get("source_identity_type") or ""
                            ),
                            source_identity=str(frozen.get("source_identity") or ""),
                            decision_at=frozen.get("decision_at"),
                            usdt_history_path=macro_root / "usdt_d_history.jsonl",
                            captured_at=now,
                        )
                        continuation_market_context["captured"] += 1
                        if market_context.get("context_complete") is True:
                            continuation_market_context["complete"] += 1
                        else:
                            continuation_market_context["partial"] += 1
                    except Exception as market_exc:
                        continuation_market_context["capture_errors"] += 1
                        market_context_error = (
                            f"{type(market_exc).__name__}:{market_exc}"
                        )
                    try:
                        _, snapshot_created = store.freeze_decision_snapshot(
                            frozen,
                            decision_context=build_continuation_decision_context(
                                row,
                                market_context=market_context,
                                market_context_error=market_context_error,
                            ),
                        )
                        if snapshot_created:
                            decision_snapshot_created += 1
                    except Exception as snapshot_exc:
                        decision_snapshot_errors += 1
                        errors.append({
                            "strategy_id": "CONTINUATION_V4",
                            "signal_id": frozen.get("signal_id"),
                            "stage": "DECISION_SNAPSHOT",
                            "error": f"{type(snapshot_exc).__name__}:{snapshot_exc}",
                        })
                    _notify(frozen, mapping=telegram_mapping, now=now)
            except Exception as exc:
                errors.append({"strategy_id": "CONTINUATION_V4", "error": f"{type(exc).__name__}:{exc}"})

    early_registrations = _records_by_detection_id(early_root / "registrations")
    early_current = _records_by_detection_id(early_root / "current")
    macro_contexts = _records_by_detection_id(macro_root)
    geometry_builder: CausalGeometry | None = None
    macro_pipeline["registrations_total"] = len(early_registrations)
    for detection_id, early_frozen in early_registrations.items():
        symbol = str(early_frozen.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            macro_pipeline["excluded_asset_skipped"] += 1
            continue
        event_at = _event_at(early_frozen)
        if event_at is None or event_at < cutover:
            continue
        macro_pipeline["after_cutover"] += 1
        macro = macro_contexts.get(detection_id)
        current = early_current.get(detection_id)
        if macro is None or current is None:
            continue
        macro_pipeline["exact_join_complete"] += 1
        regime = str(
            macro.get("macro_regime")
            or macro.get("regime")
            or macro.get("combined_regime")
            or ""
        ).upper()
        if regime != MACRO_SCALP_REGIME:
            continue
        macro_pipeline["regime_eligible"] += 1
        if bool(current.get("terminal")):
            macro_pipeline["observer_skipped_terminal"] += 1
            continue
        macro_pipeline["active_regime_eligible"] += 1

        try:
            try:
                price = _current_observer_price(
                    current,
                    now,
                )
            except ValueError as exc:
                observer_reason = str(exc)

                expected_observer_rejections = {
                    "CURRENT_OBSERVER_PRICE_STALE":
                        "observer_rejected_stale",

                    "CURRENT_OBSERVER_PRICE_TIMESTAMP_MISSING":
                        "observer_rejected_timestamp_missing",

                    "CURRENT_OBSERVER_PRICE_MISSING":
                        "observer_rejected_price_missing",
                }

                counter = (
                    expected_observer_rejections.get(
                        observer_reason
                    )
                )

                if counter is not None:
                    macro_pipeline[counter] += 1
                    continue

                raise

            macro_pipeline[
                "fresh_observer_price"
            ] += 1

            if geometry_builder is None:
                geometry_builder = CausalGeometry(app_root)
            geometry = geometry_builder.build(
                symbol=str(early_frozen.get("symbol") or current.get("symbol") or ""),
                price=price,
                decision_at=now,
                early={**early_frozen, **current},
            )
            macro_pipeline["geometry_build_complete"] += 1

            source_plan = geometry.get(
                "source_continuation_plan"
            )

            source_plan = (
                source_plan
                if isinstance(source_plan, Mapping)
                else {}
            )

            source_state = str(
                source_plan.get("state")
                or "UNKNOWN"
            ).upper()

            if source_state in {
                "COUNTERFACTUAL_READY",
                "TRIGGER_TIME_GEOMETRY_READY",
                "GEOMETRY_READY",
                "READY",
            }:
                macro_pipeline[
                    "source_continuation_policy_ready"
                ] += 1
            else:
                macro_pipeline[
                    "source_continuation_policy_blocked"
                ] += 1

            plan = geometry.get("plan")

            if not isinstance(plan, Mapping):
                plan = geometry

            plan_state = str(
                plan.get("state")
                or geometry.get("state")
                or ""
            ).upper()

            if (
                plan_state
                != "MACRO_SCALP_POLICY_READY"
            ):
                macro_pipeline[
                    "strategy_policy_blocked"
                ] += 1

                raw_failures = plan.get(
                    "failures"
                )

                if isinstance(
                    raw_failures,
                    (list, tuple, set),
                ):
                    failures = [
                        str(item)
                        for item in raw_failures
                        if str(item).strip()
                    ]

                elif raw_failures not in (
                    None,
                    "",
                ):
                    failures = [
                        str(raw_failures)
                    ]

                else:
                    failures = [
                        "STATE:"
                        + (
                            plan_state
                            or "UNKNOWN"
                        )
                    ]

                for failure in failures:
                    macro_plan_failures[
                        failure
                    ] = (
                        macro_plan_failures.get(
                            failure,
                            0,
                        )
                        + 1
                    )

                if len(
                    macro_plan_samples
                ) < 20:

                    source_failures = (
                        source_plan.get(
                            "failures"
                        )
                    )

                    if not isinstance(
                        source_failures,
                        list,
                    ):
                        source_failures = []

                    macro_plan_samples.append(
                        {
                            "detection_id":
                                detection_id,

                            "symbol": str(
                                early_frozen.get(
                                    "symbol"
                                )
                                or current.get(
                                    "symbol"
                                )
                                or ""
                            ),

                            "state":
                                plan_state,

                            "failures":
                                failures,

                            "policy_id":
                                plan.get(
                                    "policy_id"
                                ),

                            "risk_pct":
                                plan.get(
                                    "risk_pct"
                                ),

                            "max_risk_pct":
                                plan.get(
                                    "max_risk_pct"
                                ),

                            "required_tp1_edge_pct":
                                plan.get(
                                    "required_tp1_edge_pct"
                                ),

                            "tp1":
                                plan.get("tp1"),

                            "rr_tp1":
                                plan.get(
                                    "rr_tp1"
                                ),

                            "room_available_pct":
                                plan.get(
                                    "room_available_pct"
                                ),

                            "room_required_pct":
                                plan.get(
                                    "room_required_pct"
                                ),

                            "room_pass":
                                plan.get(
                                    "room_pass"
                                ),

                            "inside_active_resistance":
                                plan.get(
                                    "inside_active_resistance"
                                ),

                            "local_chase_pct_at_trigger":
                                plan.get(
                                    "local_chase_pct_at_trigger"
                                ),

                            "local_chase_limit_pct":
                                plan.get(
                                    "local_chase_limit_pct"
                                ),

                            "smc_direction_pass":
                                plan.get(
                                    "smc_direction_pass"
                                ),

                            "smc_role":
                                plan.get(
                                    "smc_role"
                                ),

                            "market_freshness_pass":
                                plan.get(
                                    "market_freshness_pass"
                                ),

                            "market_guard_pass":
                                plan.get(
                                    "market_guard_pass"
                                ),

                            "source_continuation_plan_state":
                                source_state,

                            "source_continuation_failures":
                                source_failures,
                        }
                    )

                continue

            macro_pipeline[
                "strategy_policy_ready"
            ] += 1

            candidate_signal = adapt_macro_scalp(
                early_registration={
                    **early_frozen,
                    **current,
                    "detection_id": detection_id,
                },
                macro_context=macro,
                geometry=geometry,
                decision_at=now,
                target_builder=build_dynamic_target_ladder,
                price_tick_size=_spot_price_tick_size(
                    geometry_builder.client,
                    str(current.get("symbol") or early_frozen.get("symbol") or ""),
                ),
            )
            macro_pipeline["tp_leader_ready"] += 1

            frozen, was_created = store.freeze(candidate_signal)
            if was_created:
                created["MACRO_SCALP_V1"] += 1
                macro_pipeline["created"] += 1
                try:
                    _, snapshot_created = store.freeze_decision_snapshot(
                        frozen,
                        decision_context=build_macro_decision_context(
                            early_registration=early_frozen,
                            macro_context=macro,
                            geometry=geometry,
                            observer_price=price,
                            observer_at=now,
                        ),
                    )
                    if snapshot_created:
                        decision_snapshot_created += 1
                except Exception as snapshot_exc:
                    decision_snapshot_errors += 1
                    errors.append({
                        "strategy_id": "MACRO_SCALP_V1",
                        "detection_id": detection_id,
                        "signal_id": frozen.get("signal_id"),
                        "stage": "DECISION_SNAPSHOT",
                        "error": f"{type(snapshot_exc).__name__}:{snapshot_exc}",
                    })
                _notify(frozen, mapping=telegram_mapping, now=now)
            else:
                macro_pipeline["dedup_existing"] += 1
        except Exception as exc:
            errors.append({
                "strategy_id": "MACRO_SCALP_V1",
                "detection_id": detection_id,
                "error": f"{type(exc).__name__}:{exc}",
            })
        finally:
            if geometry_builder is not None:
                geometry_builder.clear_cache()

    lifecycle_updated = 0
    lifecycle_errors: list[dict[str, Any]] = []
    if geometry_builder is None:
        try:
            geometry_builder = CausalGeometry(app_root)
        except Exception as exc:
            if any(str(row.get("state")) not in TERMINAL_STATES for row in store.all()):
                lifecycle_errors.append({"error": f"LIFECYCLE_CLIENT_INIT:{type(exc).__name__}:{exc}"})
    if geometry_builder is not None:
        lifecycle_updated, lifecycle_errors = settle_common_lifecycle(
            store=store,
            client=geometry_builder.client,
            now=now,
            telegram_mapping=telegram_mapping,
        )

    signals = store.all()
    summary = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": utc_iso(now),
        "cutover_at": utc_iso(cutover),
        "historical_backfill": False,
        "live_order_change": False,
        "continuation_v4_behavior_change": False,
        "macro_scalp_regime": MACRO_SCALP_REGIME,
        "exact_macro_join": "detection_id",
        "strategy_aware_dedup": True,
        "symbol_only_dedup": False,
        "tp_leader_reused": True,
        "same_bar_resolution": "CONSERVATIVE_INVALID_FIRST",
        "telegram_same_message_edit": True,
        "created": created,
        "decision_snapshot_model": "SPOT_V4_MULTI_STRATEGY_DECISION_SNAPSHOT_V1",
        "decision_snapshot_created_count": decision_snapshot_created,
        "decision_snapshot_error_count": decision_snapshot_errors,
        "decision_snapshot_backfill": False,
        "causal_market_context_model": "SPOT_V4_CAUSAL_MARKET_CONTEXT_V1",
        "causal_market_context_source_neutral": True,
        "continuation_market_context": continuation_market_context,
        "macro_pipeline": macro_pipeline,
        "macro_observer_candidate_policy": {
            "terminal_true": "TERMINAL_NOT_ACTIVE_CANDIDATE",
            "active_candidate_freshness_max_seconds": MAX_OBSERVER_PRICE_AGE_SECONDS,
            "freshness_threshold_changed": False,
        },
        "observer_rejection_policy": {
            "CURRENT_OBSERVER_PRICE_STALE":
                "EXPECTED_CANDIDATE_REJECTION",

            "CURRENT_OBSERVER_PRICE_TIMESTAMP_MISSING":
                "EXPECTED_CANDIDATE_REJECTION",

            "CURRENT_OBSERVER_PRICE_MISSING":
                "EXPECTED_CANDIDATE_REJECTION",

            "operational_error": False,
        },

        "macro_scalp_execution_policy": dict(
            STRATEGY_EXECUTION_POLICIES[
                "MACRO_SCALP_V1"
            ]
        ),

        "macro_policy_failures": dict(
            sorted(
                macro_plan_failures.items(),
                key=lambda item: (
                    -item[1],
                    item[0],
                ),
            )
        ),

        # Temporary compatibility alias.
        "macro_plan_failures": dict(
            sorted(
                macro_plan_failures.items(),
                key=lambda item: (
                    -item[1],
                    item[0],
                ),
            )
        ),

        "macro_plan_failures_compat_alias":
            True,

        "macro_plan_samples":
            macro_plan_samples,
        "signal_count": len(signals),
        "open_signal_count": sum(str(row.get("state")) not in TERMINAL_STATES for row in signals),
        "lifecycle_updated_count": lifecycle_updated,
        "error_count": len(errors) + len(lifecycle_errors),
        "errors": (errors + lifecycle_errors)[:100],
    }
    _atomic_json(state_root / "latest_summary.json", summary)
    return summary


def print_compact(summary: Mapping[str, Any]) -> None:
    print(MODEL)
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")
    print(f"CUTOVER_AT={summary.get('cutover_at')}")
    print("CREATED=" + json.dumps(summary.get("created") or {}, sort_keys=True))
    print(f"SIGNAL_COUNT={summary.get('signal_count', 0)}")
    print(f"OPEN_SIGNAL_COUNT={summary.get('open_signal_count', 0)}")
    print(f"LIFECYCLE_UPDATED_COUNT={summary.get('lifecycle_updated_count', 0)}")
    print(f"DECISION_SNAPSHOT_CREATED_COUNT={summary.get('decision_snapshot_created_count', 0)}")
    print(f"DECISION_SNAPSHOT_ERROR_COUNT={summary.get('decision_snapshot_error_count', 0)}")
    market = summary.get("continuation_market_context") or {}
    print(f"CONTINUATION_MARKET_CONTEXT_CAPTURED={market.get('captured', 0)}")
    print(f"CONTINUATION_MARKET_CONTEXT_COMPLETE={market.get('complete', 0)}")
    print(f"CONTINUATION_MARKET_CONTEXT_CAPTURE_ERRORS={market.get('capture_errors', 0)}")
    print("RETROSPECTIVE_MARKET_JOIN=NO")
    print("POST_DECISION_CONTEXT_READ=NO")
    print(f"ERROR_COUNT={summary.get('error_count', 0)}")
    print("CONTINUATION_V4_BEHAVIOR_CHANGE=NO")
    print("STRATEGY_AWARE_DEDUP=YES")
    print("TP_LEADER_REUSED=YES")
    print("TELEGRAM_EDIT_SAME_MESSAGE=YES")
    print("HISTORICAL_BACKFILL=NO")
    print("LIVE_ORDER_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one Spot V4 multi-strategy paper cycle")
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP_ROOT)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--early-root", type=Path, default=DEFAULT_EARLY_ROOT)
    parser.add_argument("--macro-root", type=Path, default=DEFAULT_MACRO_ROOT)
    parser.add_argument("--continuation-feed", type=Path)
    args = parser.parse_args()

    args.state_root.mkdir(parents=True, exist_ok=True)
    with (args.state_root / ".cycle.lock").open("a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(MODEL)
            print("CYCLE_SKIPPED=LOCK_HELD")
            return 0
        try:
            summary = run_cycle(
                app_root=args.app_root.resolve(),
                state_root=args.state_root.resolve(),
                early_root=args.early_root.resolve(),
                macro_root=args.macro_root.resolve(),
                continuation_feed=args.continuation_feed.resolve() if args.continuation_feed else None,
            )
        except Exception as exc:
            print(MODEL)
            print("CYCLE_STATUS=FATAL")
            print(f"ERROR={type(exc).__name__}:{exc}")
            print("LIVE_ORDER_CHANGE=NO")
            return 2
    print_compact(summary)
    return 0 if int(summary.get("error_count") or 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
