#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only SPOT V4 live generation-rearm shadow stream.

This is the challenger stream.  v3.3.35 remains the production/control scanner,
but its canonical READY decision is *not* an input to V4 qualification.  The
v3.3.35 forward high-mover journal and active MTF Lifecycle V2 ENTRY_CANDIDATE
setups are bounded symbol-discovery inputs only. After an immutable cutover, every
V4 decision is rebuilt from closed-candle market data with the already-validated
V4 continuation/rearm contracts. MTF may requalify only trigger confirmation;
all existing safety gates remain authoritative.

The stream is intentionally non-executing:

* no canonical READY mutation;
* no production/paper order creation;
* no production Telegram mutation;
* room >=4%, risk caps, SMC and anti-chase remain unchanged;
* qualifying V4 candidates are frozen pre-outcome into a separate ledger;
* settlements are written separately and may be used for forward evaluation.

A 5-minute cadence is expected.  Stale qualified candidates are never backfilled
into the forward denominator.
"""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional

import requests

MODEL = "SPOT_V4_LIVE_REARM_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
DISCOVERY_SOURCE_POLICY = "V3335_OR_MTF_ENTRY_CANDIDATE_DISCOVERY_V4_DECISION_INDEPENDENT"
DEFAULT_ACTIVE_HOURS = 8.0
DEFAULT_MAX_SYMBOLS = 60
DEFAULT_MAX_CANDIDATE_AGE_MINUTES = 12.0
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_SETTLEMENT_INTERVAL_MINUTES = 15.0
DEFAULT_MTF_BRIDGE_MAX_AGE_MINUTES = 90.0
DEFAULT_MTF_BRIDGE_MAX_LEAD_MINUTES = 360.0
DEFAULT_MTF_BRIDGE_LOOKBACK_MINUTES = 360.0

GIT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Repair the mixed runtime/Git package path before importing V4 modules.
BOOT = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1_r1.py",
    "spot_v4_live_rearm_bootstrap_dep_v1",
)
BOOT.bootstrap_checkout_package(GIT_ROOT)
REPLAY = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1.py",
    "spot_v4_live_rearm_replay_dep_v1",
)
FEATURES = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1_r2.py",
    "spot_v4_live_rearm_feature_dep_v1",
)
HARNESS = _load(
    SCRIPTS / "spot_v4_forward_shadow_harness_p4_v1.py",
    "spot_v4_live_rearm_harness_dep_v1",
)

from screener_v33.high_mover_continuation import (  # noqa: E402
    canonical_continuation_observations,
    tracker_rows,
)
from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # noqa: E402
from screener_v33.smc import extract_smc_confluence  # noqa: E402
from screener_v33.spot_v4.contracts import (  # noqa: E402
    stable_generation_id,
    stable_lineage_id,
    stable_plan_snapshot_id,
)
from screener_v33.spot_v4.structure_provenance_observability_v1 import (  # noqa: E402
    build_structure_provenance,
)
from screener_v33.spot_v4 import mtf_entry_requalification_bridge_v1 as MTF_BRIDGE  # noqa: E402
from screener_v33.spot_v4.generation_rearm_v2 import (  # noqa: E402
    V4_ARMED_SHADOW,
    V4_READY_CANDIDATE_SHADOW,
    evaluate_fresh_generation_rearm,
)
from screener_v33.support_resistance import extract_support_resistance  # noqa: E402


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


def stable_id(prefix: str, *parts: Any, size: int = 20) -> str:
    raw = "|".join(str(part) for part in parts).encode("utf-8")
    return f"{prefix}-{hashlib.sha256(raw).hexdigest()[:size]}"


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _mtf_bridge_state_path() -> Path:
    configured = os.environ.get("SPOT_V4_MTF_ENTRY_BRIDGE_STATE")
    if configured:
        return Path(configured)
    return GIT_ROOT.parent / "research" / "mtf_lifecycle_telegram_v2.json"


def _mtf_bridge_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return float(default)


def read_cutover(path: Path) -> datetime:
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(f"CUTOVER_FILE_REQUIRED:{path}") from exc
    stamp = ts(raw)
    if stamp is None:
        raise RuntimeError(f"CUTOVER_FILE_INVALID:{path}")
    return stamp


def lock_cutover(state_dir: Path, cutover: datetime, now: datetime) -> None:
    path = state_dir / "CUTOVER_LOCK.json"
    existing = load_json(path, None)
    if existing is None:
        atomic_json(path, {
            "model": MODEL,
            "cutover_at": cutover.isoformat(),
            "locked_at": now.isoformat(),
            "immutable": True,
        })
        return
    locked = ts(amap(existing).get("cutover_at"))
    if locked != cutover:
        raise RuntimeError(
            "CUTOVER_IMMUTABILITY_VIOLATION:"
            f"locked={locked.isoformat() if locked else None}:requested={cutover.isoformat()}"
        )


def candidate_is_fresh(candidate_at: Any, now: datetime, max_age_minutes: float) -> bool:
    stamp = ts(candidate_at)
    if stamp is None:
        return False
    age = (now - stamp).total_seconds() / 60.0
    return -1.0 <= age <= max(1.0, float(max_age_minutes))


def discovery_anchor(observation: Mapping[str, Any], cutover: datetime) -> datetime:
    discovered = ts(observation.get("first_discovered_at"))
    if discovered is None or discovered < cutover:
        return cutover
    return discovered


def _stage_rank(observation: Mapping[str, Any]) -> int:
    if observation.get("first_armed_at"):
        return 4
    if observation.get("first_watch_at"):
        return 3
    return 2


def build_live_universe(
    observations: Mapping[str, Mapping[str, Any]],
    *,
    cutover: datetime,
    now: datetime,
    active_hours: float,
    max_symbols: int,
) -> list[dict[str, Any]]:
    """Select current discovery lineages without inheriting v3 READY decisions.

    WATCH/ARMED history is only a resource-priority hint.  The V4 decision scan
    always starts at max(cutover, first_discovered_at), never at v3 READY.
    """
    cutoff = now - timedelta(hours=max(1.0, float(active_hours)))
    rows: list[dict[str, Any]] = []
    for symbol, raw in observations.items():
        if not isinstance(raw, Mapping):
            continue
        observation = dict(raw)
        discovered = ts(observation.get("first_discovered_at"))
        if discovered is None:
            continue
        last_seen = ts(observation.get("last_observed_at") or observation.get("checkpoint_at"))
        if last_seen is not None and last_seen < cutoff:
            continue
        # A symbol is eligible if v3 found enough evidence to WATCH/ARMED it, or
        # if the discovery already moved materially.  This affects API budget
        # only; no v3 blocker/READY is imported into V4 qualification.
        current_move = fnum(observation.get("last_forward_return_pct")) or 0.0
        peak_move = fnum(observation.get("max_forward_return_pct")) or 0.0
        prioritized = bool(
            observation.get("first_watch_at")
            or observation.get("first_armed_at")
            or current_move >= 2.0
            or peak_move >= 4.0
        )
        if not prioritized:
            continue
        rows.append({
            "symbol": str(symbol).upper(),
            "observation": observation,
            "scan_anchor_at": discovery_anchor(observation, cutover),
            "priority": (
                _stage_rank(observation),
                max(current_move, 0.0),
                max(peak_move, 0.0),
                last_seen.timestamp() if last_seen else 0.0,
            ),
        })
    rows.sort(key=lambda row: row["priority"], reverse=True)
    return rows[: max(1, int(max_symbols))]


def _settlement_map(state_dir: Path) -> dict[str, dict[str, Any]]:
    return {
        str(row.get("snapshot_id") or ""): dict(row)
        for row in HARNESS.load_settlements(state_dir)
        if isinstance(row, Mapping) and row.get("snapshot_id")
    }


def active_snapshot_for_symbol(state_dir: Path, symbol: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    frozen = [
        row for row in HARNESS.load_frozen_snapshots(state_dir)
        if str(row.get("symbol") or "").upper() == symbol.upper()
    ]
    if not frozen:
        return None, None
    frozen.sort(key=lambda row: str(row.get("trigger_at") or ""))
    latest = dict(frozen[-1])
    settlement = _settlement_map(state_dir).get(str(latest.get("snapshot_id") or ""))
    if settlement and bool(settlement.get("finalized")):
        return None, settlement
    return latest, settlement


def terminal_at(settlement: Mapping[str, Any] | None) -> Optional[datetime]:
    if not settlement or not bool(settlement.get("finalized")):
        return None
    canonical = amap(settlement.get("canonical_resolution"))
    return ts(canonical.get("event_at") or settlement.get("evaluated_at"))


def _generation_feed_record(
    *,
    symbol: str,
    generation_id: str,
    plan_snapshot_id: str,
    accepted_at: Any,
    evaluated: Mapping[str, Any],
    decision: Mapping[str, Any],
    observation: Mapping[str, Any],
) -> dict[str, Any]:
    plan = amap(evaluated.get("research_plan"))
    selected = amap(amap(evaluated.get("execution_support")).get("selected"))
    tp1 = fnum(plan.get("tp1"))
    smc = amap(evaluated.get("smc"))
    secondary = amap(evaluated.get("ema13_15m_acceptance"))
    structure_provenance = build_structure_provenance(
        smc_confluence=smc,
        decision_at=accepted_at,
        execution_tf="5m",
        setup_tf="15m",
        entry_trigger_tf="5m",
        entry_trigger_type="CLOSED_5M_BREAKOUT",
        secondary_configured_tf="15m",
        secondary_confirmation_confirmed=bool(secondary.get("accepted")),
        secondary_confirmation_type="EMA13_15M_ACCEPTANCE",
        secondary_confirmation_at=secondary.get("observed_at"),
        secondary_confirmation_price=secondary.get("price"),
        waited_for_secondary_confirmation=True,
        identity={
            "generation_id": generation_id,
            "symbol": symbol,
            "strategy_id": "CONTINUATION_V4",
            "lane": "FAST",
            "lane_source": "LEGACY_CONTINUATION_TF_CONTRACT_BRIDGE_V1",
        },
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "V4_SHADOW_READY",
        "strategy_ready_executable_shadow": True,
        "canonical_ready": False,
        "symbol": symbol,
        "signal_id": None,
        "generation_id": generation_id,
        "rearm_generation_id": generation_id,
        "plan_snapshot_id": plan_snapshot_id,
        "lane": "FAST",
        "lane_source": "LEGACY_CONTINUATION_TF_CONTRACT_BRIDGE_V1",
        "lane_native": False,
        "entry_type": "CURRENT_PRICE",
        "entry_type_source": "LEGACY_CONTINUATION_ACCEPTANCE_BRIDGE_V1",
        "entry_type_native": False,
        "structure_provenance": structure_provenance,
        "trigger_at": accepted_at,
        "ready_at": accepted_at,
        "entry_reference": plan.get("entry_reference") or evaluated.get("entry_reference"),
        "entry_zone": plan.get("entry_zone"),
        "invalid_below": plan.get("invalid_below") or selected.get("invalid_below"),
        "tp1": tp1,
        "targets": [{"price": tp1, "source": "V4_SHADOW_CANONICAL_TP1"}] if tp1 is not None else [],
        "research_plan": dict(plan),
        "support_resistance": dict(amap(evaluated.get("support_resistance"))),
        # TARGET_INTELLIGENCE_V2_FEATURE_NAMESPACE_PROPAGATION_V6_1
        "target_intelligence_v2_features": dict(
            amap(
                evaluated.get(
                    "target_intelligence_v2_features"
                )
            )
        ),
        "mode": "PRE_PUMP_STRUCTURE_ARMED",
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "structure_valid": bool(evaluated.get("structure_valid")),
        "trigger_valid": bool(evaluated.get("trigger_valid")),
        "trigger_source": (
            amap(evaluated.get("mtf_entry_requalification")).get("trigger_source")
            or "CANONICAL_CONTINUATION_TRIGGER"
        ),
        "mtf_entry_requalification": dict(amap(evaluated.get("mtf_entry_requalification"))),
        "generation_rearm": dict(decision),
        "ex_ante_features": FEATURES.ex_ante_features(evaluated, decision),
        "discovery_source_policy": DISCOVERY_SOURCE_POLICY,
        "control_v3335_first_discovered_at": observation.get("first_discovered_at"),
        "control_v3335_first_watch_at": observation.get("first_watch_at"),
        "control_v3335_first_armed_at": observation.get("first_armed_at"),
        "control_v3335_first_ready_at": observation.get("first_ready_at"),
        "outcome_used_for_selection": False,
        "full_live_book_executability_exact": False,
    }


def _state_fingerprint(row: Mapping[str, Any]) -> str:
    payload = {
        "symbol": row.get("symbol"),
        "state": row.get("state"),
        "generation_id": row.get("generation_id"),
        "blockers": row.get("blockers"),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def merge_stage_events(
    previous: Mapping[str, Mapping[str, Any]],
    current: Iterable[Mapping[str, Any]],
    *,
    observed_at: datetime,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    latest: dict[str, dict[str, Any]] = {}
    events: list[dict[str, Any]] = []
    for raw in current:
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        row["fingerprint"] = _state_fingerprint(row)
        row["observed_at"] = observed_at.isoformat()
        latest[symbol] = row
        old = previous.get(symbol) if isinstance(previous.get(symbol), Mapping) else None
        if old is None or str(old.get("fingerprint") or "") != row["fingerprint"]:
            events.append({
                "model": MODEL,
                "event": "V4_STAGE_CHANGE",
                "observed_at": observed_at.isoformat(),
                **row,
            })
    return latest, events


def _telegram_route() -> tuple[str, str, Optional[int]]:
    token = (
        os.environ.get("SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("SPOT_V4_SHADOW_TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_HM_CONTINUATION")
        or os.environ.get("TELEGRAM_CHAT_HM_EARLY_WATCH")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    thread_raw = (
        os.environ.get("SPOT_V4_SHADOW_TELEGRAM_THREAD_ID")
        or os.environ.get("TELEGRAM_THREAD_V4_SHADOW")
        or os.environ.get("TELEGRAM_THREAD_HM_CONTINUATION")
        or os.environ.get("TELEGRAM_THREAD_HM_EARLY_WATCH")
        or ""
    ).strip()
    try:
        thread = int(thread_raw) if thread_raw else None
    except ValueError:
        thread = None
    return token, chat, thread


def _format_alert(event: Mapping[str, Any]) -> str:
    state = str(event.get("state") or "V4_WATCH")
    icon = {
        "V4_WATCH": "🧪",
        "V4_ARMED": "🟡",
        "V4_SHADOW_READY": "🟢",
    }.get(state, "🧪")
    label = state.replace("V4_", "V4 ").replace("_", " ")
    lines = [
        f"{icon} {label}",
        f"Symbol: ${str(event.get('symbol') or '').replace('USDT', '')}/USDT",
        f"Generation: {event.get('generation_id') or '-'}",
    ]
    if event.get("entry_reference") is not None:
        lines.append(f"Entry ref: {event.get('entry_reference')}")
    if event.get("invalid_below") is not None:
        lines.append(f"Invalid: {event.get('invalid_below')}")
    if event.get("tp1") is not None:
        lines.append(f"TP1: {event.get('tp1')}")
    blockers = alist(event.get("blockers"))
    if blockers and state != "V4_SHADOW_READY":
        lines.append("Waiting: " + ", ".join(str(item) for item in blockers[:3]))
    lines.extend([
        "",
        "V4 shadow only — tidak membuka order otomatis.",
        "v3.3.35 tetap production/control.",
    ])
    return "\n".join(lines)


def send_stage_events(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    enabled = truthy("SPOT_V4_SHADOW_TELEGRAM_ENABLED", True)
    token, chat, thread = _telegram_route()
    result = {"enabled": enabled, "sent": 0, "failed": 0, "errors": []}
    if not enabled:
        return result
    if not token or not chat:
        result["errors"].append("V4_SHADOW_TELEGRAM_ROUTE_NOT_CONFIGURED")
        return result
    max_sends = max(0, int(os.environ.get("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")))
    actionable = [
        event for event in events
        if str(event.get("state") or "") in {"V4_WATCH", "V4_ARMED", "V4_SHADOW_READY"}
    ][:max_sends]
    for event in actionable:
        payload: dict[str, Any] = {
            "chat_id": chat,
            "text": _format_alert(event)[:4096],
            "disable_web_page_preview": True,
        }
        if thread is not None:
            payload["message_thread_id"] = thread
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json=payload,
                timeout=10,
            )
            body = response.json() if response.content else {}
            if response.ok and bool(amap(body).get("ok")):
                result["sent"] += 1
            else:
                result["failed"] += 1
                result["errors"].append(str(amap(body).get("description") or f"HTTP_{response.status_code}"))
        except (requests.RequestException, ValueError) as exc:
            result["failed"] += 1
            result["errors"].append(f"{type(exc).__name__}:{exc}")
    return result


def _settlement_due(previous_status: Mapping[str, Any], now: datetime, newly_frozen: int, interval_minutes: float) -> bool:
    if newly_frozen > 0:
        return True
    prior = ts(previous_status.get("last_settlement_at"))
    if prior is None:
        return True
    return now >= prior + timedelta(minutes=max(1.0, float(interval_minutes)))


def run_cycle(
    *,
    target: Path,
    tracker: Path,
    state_dir: Path,
    cutover_file: Path,
    observed_at: datetime | None = None,
    active_hours: float = DEFAULT_ACTIVE_HOURS,
    max_symbols: int = DEFAULT_MAX_SYMBOLS,
    max_candidate_age_minutes: float = DEFAULT_MAX_CANDIDATE_AGE_MINUTES,
    acceptance_window_minutes: int = DEFAULT_ACCEPTANCE_WINDOW_MINUTES,
    settlement_interval_minutes: float = DEFAULT_SETTLEMENT_INTERVAL_MINUTES,
    horizon_hours: float = 168.0,
) -> tuple[int, dict[str, Any]]:
    now = observed_at or datetime.now(UTC)
    state_dir.mkdir(parents=True, exist_ok=True)
    cutover = read_cutover(cutover_file)
    lock_cutover(state_dir, cutover, now)
    if not tracker.is_file():
        raise RuntimeError(f"TRACKER_NOT_FOUND:{tracker}")
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")

    raw_rows = tracker_rows(tracker)
    observations = canonical_continuation_observations(raw_rows)
    base_universe = build_live_universe(
        observations,
        cutover=cutover,
        now=now,
        active_hours=active_hours,
        max_symbols=max_symbols,
    )
    mtf_state_path = _mtf_bridge_state_path()
    mtf_payload = load_json(mtf_state_path, {})
    mtf_candidates = MTF_BRIDGE.active_entry_candidates(
        mtf_payload if isinstance(mtf_payload, Mapping) else {},
        now=now,
        max_age_minutes=max(1.0, _mtf_bridge_float(
            "SPOT_V4_MTF_ENTRY_BRIDGE_MAX_AGE_MINUTES",
            DEFAULT_MTF_BRIDGE_MAX_AGE_MINUTES,
        )),
    )
    universe, mtf_universe_added = MTF_BRIDGE.merge_live_universe(
        base_universe,
        mtf_candidates,
        cutover=cutover,
        max_symbols=max_symbols,
        bridge_lookback_minutes=max(30.0, _mtf_bridge_float(
            "SPOT_V4_MTF_ENTRY_BRIDGE_LOOKBACK_MINUTES",
            DEFAULT_MTF_BRIDGE_LOOKBACK_MINUTES,
        )),
    )

    core = REPLAY.v6.v5.v4._load_core(target)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    feed_rows: list[dict[str, Any]] = []
    stage_rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    stale_qualified = 0
    mtf_trigger_requalified = 0
    mtf_ready_qualified = 0

    for item in universe:
        symbol = str(item["symbol"])
        observation = amap(item["observation"])
        active_snapshot, latest_settlement = active_snapshot_for_symbol(state_dir, symbol)
        if active_snapshot is not None:
            stage_rows.append({
                "symbol": symbol,
                "state": "V4_POSITION_ACTIVE_SHADOW",
                "generation_id": active_snapshot.get("generation_id"),
                "snapshot_id": active_snapshot.get("snapshot_id"),
                "blockers": [],
            })
            continue

        start_at = item["scan_anchor_at"]
        previous_terminal = terminal_at(latest_settlement)
        if previous_terminal is not None and previous_terminal > start_at:
            start_at = previous_terminal
        if start_at >= now:
            continue

        try:
            full_frames, frame_errors = REPLAY.v6._fetch_frames(client, symbol, start_at, now)
            errors.extend(frame_errors)
            detections = REPLAY.r2.detect_generation_triggers_full_horizon(
                full_frames.get("5m"),
                full_frames.get("15m"),
                start_at=start_at,
                config=config,
                max_generations=12,
            )
            lineage_id = stable_lineage_id(
                symbol=symbol,
                origin_id=observation.get("origin_observation_id") or symbol,
                origin_at=observation.get("first_discovered_at") or start_at,
            )
            prior: dict[str, Any] = {
                "generation_id": stable_id("V4-LIVE-BASE", symbol, start_at.isoformat()),
                "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
                "blocked_at": start_at.isoformat(),
                "blockers": [],
            }
            latest_stage: dict[str, Any] | None = None

            for index, original in enumerate(detections):
                trigger_at = ts(original.get("trigger_at"))
                if trigger_at is None or trigger_at < cutover:
                    continue
                next_at = ts(detections[index + 1].get("trigger_at")) if index + 1 < len(detections) else None
                raw_generation_id = stable_generation_id(
                    lineage_id=lineage_id,
                    trigger_at=trigger_at,
                    event="STRUCTURE_TRIGGER",
                    breakout_level=original.get("breakout_level"),
                    structural_pivot=amap(original.get("higher_low")).get("price"),
                )
                acceptance = REPLAY.v1.find_persistent_acceptance(
                    full_frames.get("5m"),
                    full_frames.get("15m"),
                    trigger_at=trigger_at,
                    next_generation_at=next_at,
                    higher_low_evidence=amap(original.get("higher_low")),
                    acceptance_window_minutes=max(20, int(acceptance_window_minutes)),
                    continuation_acceptance_proxy=REPLAY.v1._load_v4_contracts(target)[0],
                )
                if acceptance is None:
                    latest_stage = {
                        "symbol": symbol,
                        "state": "V4_WATCH",
                        "generation_id": raw_generation_id,
                        "trigger_at": trigger_at.isoformat(),
                        "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
                    }
                    prior = {
                        "generation_id": raw_generation_id,
                        "state": "WAIT_ACCEPTANCE",
                        "observed_at": trigger_at.isoformat(),
                        "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
                    }
                    continue

                accepted_generation = REPLAY.v1._generation_at_acceptance(
                    original,
                    acceptance,
                    full_frames.get("5m"),
                    full_frames.get("15m"),
                    config=config,
                )
                accepted_generation["generation_number"] = index + 1
                evaluated = REPLAY.r4.evaluate_generation(
                    baseline={"symbol": symbol},
                    generation=accepted_generation,
                    full_frames=full_frames,
                    client=client,
                    config=config,
                    calc_atr=calc_atr,
                    calc_ema_stack=calc_ema_stack,
                    detect_hhll=detect_hhll,
                    extract_smc_confluence=extract_smc_confluence,
                    extract_support_resistance=extract_support_resistance,
                    replay_horizon_hours=max(1.0, float(horizon_hours)),
                )
                accepted_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
                candidate = amap(item.get("mtf_entry_candidate")) or amap(mtf_candidates.get(symbol))
                evaluated, mtf_provenance = MTF_BRIDGE.requalify_trigger(
                    evaluated,
                    candidate if candidate else None,
                    decision_at=accepted_at,
                    max_lead_minutes=max(1.0, _mtf_bridge_float(
                        "SPOT_V4_MTF_ENTRY_BRIDGE_MAX_LEAD_MINUTES",
                        DEFAULT_MTF_BRIDGE_MAX_LEAD_MINUTES,
                    )),
                )
                if mtf_provenance and bool(mtf_provenance.get("trigger_override_applied")):
                    mtf_trigger_requalified += 1

                generation_id = stable_generation_id(
                    lineage_id=lineage_id,
                    trigger_at=evaluated.get("trigger_at"),
                    event="CONTINUATION_ACCEPTANCE",
                    breakout_level=evaluated.get("breakout_level"),
                    structural_pivot=amap(evaluated.get("higher_low")).get("price"),
                )
                current = REPLAY.build_rearm_current(
                    evaluated,
                    generation_id=generation_id,
                    acceptance=acceptance,
                )
                decision_obj = evaluate_fresh_generation_rearm(prior, current)
                decision = decision_obj.as_dict()
                plan = amap(evaluated.get("research_plan"))
                bridge_plan_ready = bool(
                    mtf_provenance
                    and mtf_provenance.get("trigger_override_applied")
                    and str(plan.get("state") or "") == "COUNTERFACTUAL_READY"
                )
                strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow")) or bridge_plan_ready
                qualified = bool(strategy_ready and decision_obj.qualified)
                if qualified and bridge_plan_ready:
                    mtf_ready_qualified += 1
                selected = amap(amap(evaluated.get("execution_support")).get("selected"))
                plan_id = stable_plan_snapshot_id(
                    generation_id=generation_id,
                    entry=evaluated.get("entry_reference"),
                    invalid=plan.get("invalid_below") or selected.get("invalid_below"),
                    tp1=plan.get("tp1"),
                    support_source=selected.get("source"),
                )

                if qualified:
                    feed = _generation_feed_record(
                        symbol=symbol,
                        generation_id=generation_id,
                        plan_snapshot_id=plan_id,
                        accepted_at=accepted_at,
                        evaluated=evaluated,
                        decision=decision,
                        observation=observation,
                    )
                    if candidate_is_fresh(accepted_at, now, max_candidate_age_minutes):
                        feed_rows.append(feed)
                        latest_stage = {
                            "symbol": symbol,
                            "state": "V4_SHADOW_READY",
                            "generation_id": generation_id,
                            "trigger_at": accepted_at,
                            "entry_reference": feed.get("entry_reference"),
                            "invalid_below": feed.get("invalid_below"),
                            "tp1": feed.get("tp1"),
                            "trigger_source": feed.get("trigger_source"),
                            "blockers": [],
                        }
                        break
                    stale_qualified += 1
                    latest_stage = {
                        "symbol": symbol,
                        "state": "V4_READY_STALE_NOT_FROZEN",
                        "generation_id": generation_id,
                        "trigger_at": accepted_at,
                        "blockers": ["FORWARD_FREEZE_FRESHNESS_EXCEEDED"],
                    }
                elif decision_obj.state == V4_ARMED_SHADOW:
                    latest_stage = {
                        "symbol": symbol,
                        "state": "V4_ARMED",
                        "generation_id": generation_id,
                        "trigger_at": accepted_at,
                        "blockers": list(decision_obj.blockers),
                    }
                else:
                    latest_stage = {
                        "symbol": symbol,
                        "state": "V4_BLOCKED_CURRENT_GENERATION",
                        "generation_id": generation_id,
                        "trigger_at": accepted_at,
                        "blockers": list(decision_obj.blockers),
                    }
                prior = {
                    "generation_id": generation_id,
                    "state": decision_obj.state,
                    "observed_at": accepted_at,
                    "blockers": list(decision_obj.blockers),
                }

            if latest_stage is not None:
                stage_rows.append(latest_stage)
            full_frames.clear()
            REPLAY.v6.v5._clear_client_kline_cache(client)
        except Exception as exc:
            errors.append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    feed_path = state_dir / "ready_feed.json"
    atomic_json(feed_path, feed_rows)
    freeze_result = HARNESS.freeze_feed(
        feed_path=feed_path,
        state_dir=state_dir,
        tp1_fraction=0.50,
        fee_rate=0.001,
        extension_cap_pct=150.0,
    )
    newly_frozen = int(freeze_result.get("frozen_created_count") or 0)

    previous_status = load_json(state_dir / "stream_status.json", {})
    if not isinstance(previous_status, Mapping):
        previous_status = {}
    due = _settlement_due(previous_status, now, newly_frozen, settlement_interval_minutes)
    if due:
        settle_result = HARNESS.settle_all(
            target=target,
            state_dir=state_dir,
            as_of=now,
            horizon_hours=max(1.0, float(horizon_hours)),
        )
        last_settlement_at = now.isoformat()
    else:
        settle_result = {
            "settlement_deferred": True,
            "settlement_written_count": 0,
            "settlement_error_count": 0,
            "errors": [],
        }
        last_settlement_at = previous_status.get("last_settlement_at")

    prior_stages = load_json(state_dir / "latest_states.json", {})
    if not isinstance(prior_stages, Mapping):
        prior_stages = {}
    latest_stages, events = merge_stage_events(prior_stages, stage_rows, observed_at=now)
    atomic_json(state_dir / "latest_states.json", latest_stages)
    for event in events:
        append_jsonl(state_dir / "events.jsonl", event)
    telegram_result = send_stage_events(events)

    cohort = HARNESS.compact_summary(
        state_dir=state_dir,
        freeze_result=freeze_result,
        settle_result=settle_result,
    )
    stage_counts: dict[str, int] = {}
    for row in latest_stages.values():
        state = str(row.get("state") or "UNKNOWN")
        stage_counts[state] = stage_counts.get(state, 0) + 1

    status = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": "NO",
        "observed_at": now.isoformat(),
        "cutover_at": cutover.isoformat(),
        "discovery_source_policy": DISCOVERY_SOURCE_POLICY,
        "tracker": str(tracker),
        "tracker_row_count": len(raw_rows),
        "discovery_symbol_count": len(observations),
        "live_universe_count": len(universe),
        "max_symbols": int(max_symbols),
        "mtf_entry_bridge": {
            "model": MTF_BRIDGE.MODEL,
            "schema_version": MTF_BRIDGE.SCHEMA_VERSION,
            "state_path": str(mtf_state_path),
            "active_entry_candidate_count": len(mtf_candidates),
            "universe_added_count": mtf_universe_added,
            "trigger_requalified_count": mtf_trigger_requalified,
            "ready_qualified_count": mtf_ready_qualified,
            "authority": "TRIGGER_REQUALIFICATION_ONLY",
        },
        "stage_counts": dict(sorted(stage_counts.items())),
        "fresh_ready_feed_count": len(feed_rows),
        "stale_qualified_not_frozen_count": stale_qualified,
        "new_stage_event_count": len(events),
        "freeze": freeze_result,
        "settle": settle_result,
        "last_settlement_at": last_settlement_at,
        "telegram": telegram_result,
        "frame_or_symbol_error_count": len(errors),
        "errors": errors,
        "forward_summary": cohort,
        "safety": {
            "v3335_canonical_ready_used_for_v4_qualification": False,
            "v3335_blocker_used_for_v4_qualification": False,
            "v3335_used_as_symbol_discovery_only": True,
            "mtf_entry_candidate_used_as_bounded_symbol_discovery": True,
            "mtf_bridge_can_change_trigger_confirmation_only": True,
            "mtf_bridge_can_bypass_room": False,
            "mtf_bridge_can_bypass_support": False,
            "mtf_bridge_can_bypass_risk": False,
            "mtf_bridge_can_bypass_smc": False,
            "mtf_bridge_can_bypass_anti_chase": False,
            "mtf_bridge_can_bypass_persistent_acceptance": False,
            "v4_generation_rearm_enabled": True,
            "v4_forward_freeze_enabled": True,
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "risk_policy_changed": False,
            "room_minimum_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "stale_candidate_backfill_allowed": False,
        },
    }
    atomic_json(state_dir / "stream_status.json", status)
    atomic_json(state_dir / "latest_summary.json", cohort)

    rc = 0 if not errors and int(freeze_result.get("freeze_rejected_count") or 0) == 0 and int(settle_result.get("settlement_error_count") or 0) == 0 else 2
    return rc, status


def print_compact(status: Mapping[str, Any]) -> None:
    freeze = amap(status.get("freeze"))
    settle = amap(status.get("settle"))
    telegram = amap(status.get("telegram"))
    forward = amap(status.get("forward_summary"))
    cohort = amap(forward.get("cohort"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"CUTOVER_AT={status.get('cutover_at')}")
    print(f"DISCOVERY_SOURCE_POLICY={DISCOVERY_SOURCE_POLICY}")
    print(f"LIVE_UNIVERSE_COUNT={status.get('live_universe_count', 0)}")
    mtf_bridge = amap(status.get("mtf_entry_bridge"))
    print(f"MTF_ENTRY_CANDIDATE_COUNT={mtf_bridge.get('active_entry_candidate_count', 0)}")
    print(f"MTF_UNIVERSE_ADDED_COUNT={mtf_bridge.get('universe_added_count', 0)}")
    print(f"MTF_TRIGGER_REQUALIFIED_COUNT={mtf_bridge.get('trigger_requalified_count', 0)}")
    print(f"MTF_READY_QUALIFIED_COUNT={mtf_bridge.get('ready_qualified_count', 0)}")
    print("STAGE_COUNTS=" + json.dumps(status.get("stage_counts") or {}, sort_keys=True))
    print(f"FRESH_READY_FEED_COUNT={status.get('fresh_ready_feed_count', 0)}")
    print(f"FROZEN_CREATED_COUNT={freeze.get('frozen_created_count', 0)}")
    print(f"FROZEN_DUPLICATE_COUNT={freeze.get('frozen_duplicate_count', 0)}")
    print(f"FROZEN_REJECTED_COUNT={freeze.get('freeze_rejected_count', 0)}")
    print(f"STALE_QUALIFIED_NOT_FROZEN_COUNT={status.get('stale_qualified_not_frozen_count', 0)}")
    print(f"SETTLEMENT_WRITTEN_COUNT={settle.get('settlement_written_count', 0)}")
    print(f"SETTLEMENT_ERROR_COUNT={settle.get('settlement_error_count', 0)}")
    print(f"FINALIZED_SCORED_COUNT={cohort.get('finalized_scored_snapshot_count', 0)}")
    print(f"NEW_STAGE_EVENT_COUNT={status.get('new_stage_event_count', 0)}")
    print(f"TELEGRAM_SENT_COUNT={telegram.get('sent', 0)}")
    print(f"TELEGRAM_FAILED_COUNT={telegram.get('failed', 0)}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={status.get('frame_or_symbol_error_count', 0)}")
    print("V3335_CANONICAL_READY_USED_FOR_V4_QUALIFICATION=FALSE")
    print("V4_GENERATION_REARM_ENABLED=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one SPOT V4 live generation-rearm shadow cycle")
    parser.add_argument("--target", type=Path, default=Path("/home/coin_screener_v3_3_35_package"))
    parser.add_argument("--tracker", type=Path, default=Path("/home/coin_screener_v3_3_35_package/forward_runtime_v3335/forward_high_mover_v3335.json"))
    parser.add_argument("--state-dir", type=Path, default=Path("/home/coin_screener_v3_3_35_package/research/spot_v4_live_rearm_shadow_v1"))
    parser.add_argument("--cutover-file", type=Path, default=None)
    parser.add_argument("--active-hours", type=float, default=DEFAULT_ACTIVE_HOURS)
    parser.add_argument("--max-symbols", type=int, default=DEFAULT_MAX_SYMBOLS)
    parser.add_argument("--max-candidate-age-minutes", type=float, default=DEFAULT_MAX_CANDIDATE_AGE_MINUTES)
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--settlement-interval-minutes", type=float, default=DEFAULT_SETTLEMENT_INTERVAL_MINUTES)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    args = parser.parse_args()

    state_dir = args.state_dir.resolve()
    cutover_file = (args.cutover_file or (state_dir / "CUTOVER_AT")).resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    lock_path = state_dir / ".cycle.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(MODEL)
            print("CYCLE_SKIPPED=LOCK_HELD")
            return 0
        rc, status = run_cycle(
            target=args.target.resolve(),
            tracker=args.tracker.resolve(),
            state_dir=state_dir,
            cutover_file=cutover_file,
            active_hours=max(1.0, args.active_hours),
            max_symbols=max(1, args.max_symbols),
            max_candidate_age_minutes=max(1.0, args.max_candidate_age_minutes),
            acceptance_window_minutes=max(20, args.acceptance_window_minutes),
            settlement_interval_minutes=max(1.0, args.settlement_interval_minutes),
            horizon_hours=max(1.0, args.horizon_hours),
        )
    print_compact(status)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
