from __future__ import annotations

"""Research-only high-mover continuation carry-forward.

Purpose
-------
Keep an already-discovered Spot episode visible after the first expansion so
coins are not forgotten merely because rolling 24h change leaves the EARLY
range. This module does not create READY_SIGNAL and does not execute trades.

It reads the v3.3.35 forward high-mover tracker and latest completed shadow run,
then maintains one editable Telegram continuation message per coin/episode.
The origin snapshot is immutable and current/mutable scanner fields are kept
separate to avoid look-ahead contamination.
"""

import hashlib
import json
import math
import os
import re
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

import requests

MODEL = "SPOT_HM_EPISODE_CONTINUATION_V1_R2"
SCHEMA_VERSION = "1.1.0"
DELIVERY_POLICY = "CONTINUATION_ACTIONABLE_DELIVERY_V2"
DELETED_MESSAGE_RECOVERY_POLICY = "TELEGRAM_DELETED_MESSAGE_RECOVERY_V1"
RUN_JSON_FILES = (
    "hasil_screener_v3_3.json",
    "hasil_screener_risk_v3_3.json",
    "hasil_screener_blocked_v3_3.json",
    "hasil_gainer_diagnostic_v3_3.json",
    "hasil_leader_rotation_v3335.json",
    "hasil_pump_watch_v3_3.json",
    "hasil_pump_watch_risk_v3_3.json",
)


@dataclass(frozen=True)
class ContinuationDecision:
    eligible: bool
    score: float
    classification: str
    lifecycle_stage: str
    reasons: tuple[str, ...]

@dataclass(frozen=True)
class NotificationDecision:
    actionable: bool
    level: int
    label: str
    priority: float
    reasons: tuple[str, ...]


def _float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


def _timestamp(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    if text.endswith(" UTC"):
        text = text[:-4] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=False, default=str)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str) + "\n")


def _hash(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _number(value: Any, digits: int = 8) -> str:
    try:
        return f"{float(value):.{digits}g}"
    except (TypeError, ValueError):
        return "-"


def _pct(value: Any) -> str:
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "-"


def _display_symbol(symbol: str) -> str:
    text = str(symbol or "-").upper()
    base = text[:-4] if text.endswith("USDT") else text
    return f"${base}/USDT"


def _display_time(value: Any) -> str:
    parsed = _timestamp(value) or datetime.now(UTC)
    zone_name = os.environ.get("SCREENER_HM_DISPLAY_TIMEZONE", "Asia/Jakarta").strip() or "Asia/Jakarta"
    try:
        zone = ZoneInfo(zone_name)
    except Exception:
        zone = ZoneInfo("UTC")
    local = parsed.astimezone(zone)
    return local.strftime("%d-%m-%Y %H:%M %Z")


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def tracker_rows(path: Path) -> list[dict[str, Any]]:
    state = _read_json(path, {})
    if not isinstance(state, dict):
        return []
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()

    journal_raw = state.get("journal_path")
    journal = Path(str(journal_raw)) if journal_raw else path.with_suffix(".jsonl")
    if not journal.is_absolute():
        journal = path.parent / journal.name
    if journal.exists():
        try:
            with journal.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    try:
                        item = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(item, dict):
                        continue
                    obs_id = str(item.get("observation_id") or "")
                    fingerprint = obs_id or _hash(item)
                    if fingerprint in seen:
                        continue
                    seen.add(fingerprint)
                    rows.append(item)
        except OSError:
            pass

    active = state.get("active") if isinstance(state.get("active"), Mapping) else {}
    for item in active.values():
        if not isinstance(item, Mapping):
            continue
        row = dict(item)
        obs_id = str(row.get("observation_id") or "")
        fingerprint = obs_id or _hash(row)
        if fingerprint in seen:
            # Active state may contain a more recent mutable copy of the same
            # observation. Replace the prior row instead of double counting.
            if obs_id:
                for index, existing in enumerate(rows):
                    if str(existing.get("observation_id") or "") == obs_id:
                        rows[index] = row
                        break
            continue
        seen.add(fingerprint)
        rows.append(row)
    return rows


def _min_timestamp(items: Iterable[Mapping[str, Any]], key: str) -> Optional[str]:
    candidates: list[tuple[datetime, str]] = []
    for row in items:
        raw = row.get(key)
        parsed = _timestamp(raw)
        if parsed is not None:
            candidates.append((parsed, str(raw)))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0])
    return candidates[0][1]


def canonical_continuation_observations(rows: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Collapse checkpoint observations into a carry-forward episode per symbol.

    The immutable origin is the earliest checkpoint that later records a
    discovery timestamp. Mutable latest fields are merged separately.
    """
    grouped: dict[str, list[dict[str, Any]]] = {}
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if symbol:
            grouped.setdefault(symbol, []).append(dict(raw))

    output: dict[str, dict[str, Any]] = {}
    window_hours = max(24.0, _float(os.environ.get("SCREENER_HM_CONTINUATION_EPISODE_WINDOW_HOURS", "72"), 72.0))

    for symbol, items in grouped.items():
        items.sort(key=lambda row: str(row.get("checkpoint_at") or ""))

        # Identity origin must not depend on the rolling continuation-retention
        # window.  Keep the historical origin separately while preserving the
        # existing windowed fields below for ranking/current continuation
        # semantics.
        all_items = list(items)
        immutable_discovered = [
            row for row in all_items
            if row.get("first_discovered_at")
        ]
        if not immutable_discovered:
            continue
        immutable_origin = min(
            immutable_discovered,
            key=lambda row: (
                _timestamp(row.get("first_discovered_at"))
                or datetime.max.replace(tzinfo=UTC),
                _timestamp(row.get("checkpoint_at"))
                or datetime.max.replace(tzinfo=UTC),
            ),
        )

        latest_times = [_timestamp(row.get("last_observed_at") or row.get("checkpoint_at")) for row in items]
        valid_latest = [item for item in latest_times if item is not None]
        if valid_latest:
            newest = max(valid_latest)
            cutoff = newest.timestamp() - window_hours * 3600.0
            recent = [
                row for row in items
                if (_timestamp(row.get("checkpoint_at")) or newest).timestamp() >= cutoff
            ]
            if recent:
                items = recent

        discovered = [row for row in items if row.get("first_discovered_at")]
        if not discovered:
            continue
        origin = min(
            discovered,
            key=lambda row: (
                _timestamp(row.get("first_discovered_at")) or datetime.max.replace(tzinfo=UTC),
                _timestamp(row.get("checkpoint_at")) or datetime.max.replace(tzinfo=UTC),
            ),
        )
        merged = dict(origin)
        latest = max(
            items,
            key=lambda row: _timestamp(row.get("last_observed_at") or row.get("checkpoint_at")) or datetime.min.replace(tzinfo=UTC),
        )

        # Immutable origin fields are copied with explicit names.
        merged["origin_observation_id"] = origin.get("observation_id")
        merged["origin_checkpoint_at"] = origin.get("checkpoint_at")
        merged["origin_price"] = origin.get("checkpoint_price")
        merged["origin_change_24h_pct"] = origin.get("checkpoint_change_24h_pct")
        merged["origin_quote_volume_usdt"] = origin.get("checkpoint_quote_volume_usdt")
        merged["origin_stage"] = origin.get("checkpoint_stage")

        # New explicit immutable identity metadata.  Do not replace the
        # existing origin_* / first_discovered_at fields: they retain their
        # historical rolling-window behavior so admission/ranking and other
        # existing consumers are unchanged.
        merged["immutable_origin_observation_id"] = immutable_origin.get("observation_id")
        merged["immutable_origin_checkpoint_at"] = immutable_origin.get("checkpoint_at")
        merged["immutable_origin_first_discovered_at"] = _min_timestamp(
            all_items,
            "first_discovered_at",
        )

        merged["first_discovered_at"] = _min_timestamp(items, "first_discovered_at")
        merged["first_watch_at"] = _min_timestamp(items, "first_watch_at")
        merged["first_armed_at"] = _min_timestamp(items, "first_armed_at")
        merged["first_ready_at"] = _min_timestamp(items, "first_ready_at")

        for threshold in (4, 8, 12, 20, 50, 100):
            key = f"first_{threshold}pct_at"
            price_key = f"first_{threshold}pct_price"
            hit_rows = [row for row in items if row.get(key)]
            if hit_rows:
                first = min(hit_rows, key=lambda row: _timestamp(row.get(key)) or datetime.max.replace(tzinfo=UTC))
                merged[key] = first.get(key)
                merged[price_key] = first.get(price_key)

        merged["max_forward_return_pct"] = max(_float(row.get("max_forward_return_pct")) for row in items)
        merged["min_forward_return_pct"] = min(_float(row.get("min_forward_return_pct")) for row in items)
        merged["last_observed_at"] = latest.get("last_observed_at") or latest.get("checkpoint_at")
        merged["last_price"] = latest.get("last_price", latest.get("checkpoint_price"))
        merged["last_forward_return_pct"] = latest.get("last_forward_return_pct", 0.0)
        merged["latest_stage"] = latest.get("latest_stage")
        merged["latest_status"] = latest.get("latest_status")
        merged["latest_mode"] = latest.get("latest_mode")
        merged["latest_score"] = latest.get("latest_score")
        merged["latest_primary_blocker"] = latest.get("latest_primary_blocker")
        merged["gainer_diagnostic_member"] = any(bool(row.get("gainer_diagnostic_member")) for row in items)
        merged["checkpoint_observation_count"] = len(items)
        output[symbol] = merged
    return output


def _record_stage(record: Mapping[str, Any]) -> tuple[str, int]:
    status = str(record.get("status") or "DISCOVERY").upper()
    if status == "READY_SIGNAL":
        return "READY", 5
    if status in {"ARMED", "PRE_PUMP_ARMED"}:
        return "ARMED", 4
    if status in {
        "WAIT_TRIGGER", "WAIT_RETEST", "WAIT_RESISTANCE_BREAK_RETEST",
        "WAIT_ROOM_REVALIDATION", "PRE_PUMP_WATCH", "WATCH_SETUP",
        "READY_CANDIDATE", "WAIT_REARM_STRUCTURE", "WAIT_REARM_COOLDOWN",
    }:
        return "WATCH", 3
    if status in {
        "BLOCKED_RR", "BLOCKED_TRADE_PLAN", "INVALID_TRADE_PLAN",
        "WAIT_FRESH_BULLISH_STRUCTURE", "AVOID_CHASE", "POST_PUMP_RETRACE",
        "SHADOW_QUARANTINE", "NON_EXECUTABLE_MARKET", "STALE_MARKET_DATA",
        "FINAL_READY_INVARIANT_FAILED",
    }:
        return "BLOCKED", 2
    return "DISCOVERY", 1


def read_latest_completed_run(shadow_root: Path) -> tuple[Optional[Path], dict[str, dict[str, Any]]]:
    runs = shadow_root / "runs.jsonl"
    output_dir: Optional[Path] = None
    if runs.exists():
        try:
            with runs.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(row, dict) or _int(row.get("exit_code"), 1) != 0:
                        continue
                    raw = row.get("output_dir")
                    if raw:
                        candidate = Path(str(raw))
                        if not candidate.is_absolute():
                            candidate = shadow_root.parent / candidate
                        output_dir = candidate
        except OSError:
            output_dir = None
    if output_dir is None or not output_dir.exists():
        dirs = sorted((item for item in shadow_root.glob("run_*") if item.is_dir()), key=lambda item: item.stat().st_mtime)
        output_dir = dirs[-1] if dirs else None
    if output_dir is None or not output_dir.exists():
        return None, {}

    grouped: dict[str, list[dict[str, Any]]] = {}
    for filename in RUN_JSON_FILES:
        payload = _read_json(output_dir / filename, [])
        if not isinstance(payload, list):
            continue
        for item in payload:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol") or "").upper()
            if symbol:
                grouped.setdefault(symbol, []).append(item)

    records: dict[str, dict[str, Any]] = {}
    for symbol, candidates in grouped.items():
        best = max(
            candidates,
            key=lambda record: (
                _record_stage(record)[1],
                _float((record.get("smc_confluence") or {}).get("execution_readiness_score") if isinstance(record.get("smc_confluence"), Mapping) else 0),
                _float(record.get("score", record.get("core_score", 0))),
            ),
        )
        records[symbol] = dict(best)
    return output_dir, records


def continuation_classification(peak_return_pct: float, current_return_pct: float) -> str:
    peak = max(peak_return_pct, current_return_pct)
    if peak >= 60.0:
        base = "EXTREME_CONTINUATION"
    elif peak >= 20.0:
        base = "MATURE_CONTINUATION"
    elif peak >= 8.0:
        base = "EARLY_CONTINUATION"
    else:
        base = "EXPANSION_CONTINUATION"

    retrace = peak - current_return_pct
    if peak >= 8.0 and retrace >= max(4.0, peak * 0.35):
        return f"{base}_PULLBACK"
    return base


def _historical_stage(observation: Mapping[str, Any]) -> tuple[str, int]:
    if observation.get("first_ready_at"):
        return "READY_HISTORY", 5
    if observation.get("first_armed_at"):
        return "ARMED_HISTORY", 4
    if observation.get("first_watch_at"):
        return "WATCH_HISTORY", 3
    return "DISCOVERY_HISTORY", 1


def _fatal_current_record(record: Mapping[str, Any]) -> list[str]:
    tokens: list[str] = []
    for key in ("plan_blockers", "blockers", "risk_flags"):
        raw = record.get(key)
        if isinstance(raw, list):
            tokens.extend(str(item).upper() for item in raw)
    status = str(record.get("status") or "").upper()
    if status:
        tokens.append(status)
    fatal_terms = (
        "NON_EXECUTABLE_MARKET", "STALE_MARKET", "ZERO_LIVE_BOOK",
        "MARKET_NOT_TRADING", "INVALID_SYMBOL", "FINAL_READY_INVARIANT_FAILED",
    )
    return sorted({item for item in tokens if any(term in item for term in fatal_terms)})


def assess_continuation(observation: Mapping[str, Any], record: Optional[Mapping[str, Any]]) -> ContinuationDecision:
    reasons: list[str] = []
    first_discovered = _timestamp(observation.get("first_discovered_at"))
    if first_discovered is None:
        return ContinuationDecision(False, 0.0, "NOT_DISCOVERED", "NONE", ("NO_DISCOVERY_TIMESTAMP",))

    origin_change = _float(observation.get("origin_change_24h_pct"), _float(observation.get("checkpoint_change_24h_pct")))
    origin_min = _float(os.environ.get("SCREENER_HM_CONTINUATION_ORIGIN_MIN_CHANGE_24H_PCT", "-20"), -20.0)
    origin_max = _float(os.environ.get("SCREENER_HM_CONTINUATION_ORIGIN_MAX_CHANGE_24H_PCT", "20"), 20.0)
    if not (origin_min <= origin_change <= origin_max):
        return ContinuationDecision(False, 0.0, "LATE_ORIGIN", "NONE", ("ORIGIN_OUTSIDE_EARLY_RANGE",))

    first4 = _timestamp(observation.get("first_4pct_at"))
    if first4 is not None and first_discovered > first4:
        return ContinuationDecision(False, 0.0, "LATE_DISCOVERY", "NONE", ("DISCOVERY_AFTER_FIRST_4PCT",))

    peak = _float(observation.get("max_forward_return_pct"))
    current = _float(observation.get("last_forward_return_pct"))
    min_expansion = _float(os.environ.get("SCREENER_HM_CONTINUATION_MIN_EXPANSION_PCT", "4"), 4.0)
    if max(peak, current) + 1e-9 < min_expansion:
        return ContinuationDecision(False, 0.0, "NOT_EXPANDED", "NONE", ("EXPANSION_BELOW_MIN",))

    quote_volume = _float(observation.get("origin_quote_volume_usdt"), _float(observation.get("checkpoint_quote_volume_usdt")))
    min_volume = _float(os.environ.get("SCREENER_HM_CONTINUATION_MIN_QUOTE_VOLUME_USDT", "30000"), 30000.0)
    if quote_volume < min_volume:
        return ContinuationDecision(False, 0.0, "LOW_LIQUIDITY_ORIGIN", "NONE", ("ORIGIN_QUOTE_VOLUME_BELOW_MIN",))

    stage, stage_rank = _historical_stage(observation)
    classification = continuation_classification(peak, current)

    score = 20.0
    reasons.append("EARLY_ORIGIN_PRESERVED")
    if first4 is None or first_discovered <= first4:
        score += 20.0
        reasons.append("DISCOVERED_BEFORE_FIRST_4PCT")
    if stage_rank >= 4:
        score += 20.0
        reasons.append("HISTORICAL_ARMED_OR_READY")
    elif stage_rank >= 3:
        score += 12.0
        reasons.append("HISTORICAL_WATCH")
    else:
        score += 5.0
        reasons.append("DISCOVERY_ONLY_CARRY_FORWARD")

    if quote_volume >= 1_000_000:
        score += 12.0
        reasons.append("ORIGIN_QUOTE_VOLUME_GE_1M")
    elif quote_volume >= 100_000:
        score += 8.0
    else:
        score += 4.0

    if bool(observation.get("gainer_diagnostic_member")):
        score += 5.0
        reasons.append("GAINER_DIAGNOSTIC_PROVENANCE")

    if peak >= 20:
        score += 12.0
        reasons.append("HM20_CONFIRMED")
    elif peak >= 8:
        score += 8.0
        reasons.append("HM8_CONFIRMED")
    else:
        score += 4.0

    lifecycle = stage.replace("_HISTORY", "")
    if record:
        current_stage, current_rank = _record_stage(record)
        if current_rank >= 4:
            lifecycle = "CONTINUATION_ARMED"
            score += 8.0
            reasons.append("CURRENT_ARMED_OR_READY")
        elif current_rank >= 3:
            lifecycle = "CONTINUATION_WATCH"
            score += 4.0
            reasons.append("CURRENT_WATCH")
        else:
            lifecycle = f"CONTINUATION_{lifecycle}"
        fatal = _fatal_current_record(record)
        if fatal:
            lifecycle = "CONTINUATION_RISK"
            reasons.extend(f"CURRENT_FATAL:{item}" for item in fatal)
            score -= 25.0
    else:
        lifecycle = f"CONTINUATION_{lifecycle}"
        reasons.append("CURRENT_RECORD_MISSING_TRACKER_CARRY_FORWARD")

    # Severe chase and bearish divergence never remove the episode from tracking;
    # they downgrade actionability instead of causing a visibility miss.
    blocker = str(observation.get("latest_primary_blocker") or "").upper()
    if "SEVERE_CHASE" in blocker or "PRE_PUMP_CHASE_TOO_FAR" in blocker:
        lifecycle = "CONTINUATION_RISK"
        score -= 15.0
        reasons.append("CHASE_RISK_TRACK_ONLY")
    if "CVD_BEARISH_DIVERGENCE" in blocker:
        score -= 6.0
        reasons.append("CVD_DIVERGENCE_TRACK_ONLY")

    score = round(max(0.0, min(100.0, score)), 3)
    return ContinuationDecision(True, score, classification, lifecycle, tuple(reasons))


def assess_notification_actionability(
    observation: Mapping[str, Any],
    record: Optional[Mapping[str, Any]],
    decision: ContinuationDecision,
) -> NotificationDecision:
    """Gate Telegram delivery without removing internal continuation tracking.

    Only a *current* WATCH/ARMED record can create a Telegram event. Historical
    ARMED provenance alone is never enough. Risk/fatal/chase states remain in
    the internal continuation state but are track-only.
    """
    if not decision.eligible:
        return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, ("NOT_CONTINUATION_ELIGIBLE",))
    if decision.lifecycle_stage == "CONTINUATION_RISK":
        return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, ("CONTINUATION_RISK",))
    if record is None:
        return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, ("CURRENT_RECORD_MISSING",))

    current_stage, current_rank = _record_stage(record)
    blockers: list[str] = []
    for key in ("plan_blockers", "blockers", "risk_flags"):
        raw = record.get(key)
        if isinstance(raw, list):
            blockers.extend(str(item).upper() for item in raw)
    latest_blocker = str(observation.get("latest_primary_blocker") or "").upper()
    if latest_blocker:
        blockers.append(latest_blocker)
    hard_track_only = (
        "SEVERE_CHASE", "PRE_PUMP_CHASE_TOO_FAR", "NON_EXECUTABLE_MARKET",
        "STALE_MARKET", "ZERO_LIVE_BOOK", "MARKET_NOT_TRADING",
        "INVALID_SYMBOL", "FINAL_READY_INVARIANT_FAILED",
    )
    matched = sorted({item for item in blockers if any(token in item for token in hard_track_only)})
    if matched:
        return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, tuple(f"BLOCKER:{item}" for item in matched))

    peak = _float(observation.get("max_forward_return_pct"))
    current = _float(observation.get("last_forward_return_pct"))
    if current_rank >= 4:
        threshold = _float(os.environ.get("SCREENER_HM_CONTINUATION_ARMED_MIN_SCORE", "70"), 70.0)
        if decision.score + 1e-9 < threshold:
            return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, ("ARMED_SCORE_BELOW_MIN",))
        priority = 200.0 + decision.score + min(100.0, max(peak, current)) * 0.10
        return NotificationDecision(True, 2, "CONTINUATION_ARMED", round(priority, 3), ("CURRENT_ARMED_OR_READY",))

    if current_rank >= 3:
        threshold = _float(os.environ.get("SCREENER_HM_CONTINUATION_WATCH_MIN_SCORE", "82"), 82.0)
        if decision.score + 1e-9 < threshold:
            return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, ("WATCH_SCORE_BELOW_MIN",))
        priority = 100.0 + decision.score + min(100.0, max(peak, current)) * 0.05
        return NotificationDecision(True, 1, "CONTINUATION_WATCH", round(priority, 3), ("CURRENT_WATCH_HIGH_QUALITY",))

    return NotificationDecision(False, 0, "TRACK_ONLY", 0.0, (f"CURRENT_STAGE_{current_stage}_NOT_ACTIONABLE",))


def continuation_state_path() -> Path:
    return Path(os.environ.get(
        "SCREENER_HM_CONTINUATION_STATE",
        str(Path(".screener_state") / "telegram_high_mover_continuation_v1.json"),
    ))


def continuation_library_path() -> Path:
    return Path(os.environ.get(
        "SCREENER_HM_CONTINUATION_LIBRARY",
        str(Path(".screener_state") / "high_mover_continuation_library_v1.jsonl"),
    ))


def load_state(path: Path) -> dict[str, Any]:
    payload = _read_json(path, {})
    if not isinstance(payload, dict):
        payload = {}
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault("model", MODEL)
    payload.setdefault("created_at", datetime.now(UTC).isoformat())
    payload.setdefault("episodes", {})
    payload.setdefault("messages", {})
    payload.setdefault("history", [])
    payload.setdefault("stale_message_history", [])
    payload.setdefault("pending_notifications", {})
    payload.setdefault("delivery_policy", None)
    payload.setdefault("telegram_cooldown_until", None)
    return payload


def save_state(path: Path, state: Mapping[str, Any]) -> None:
    payload = dict(state)
    payload["schema_version"] = SCHEMA_VERSION
    payload["model"] = MODEL
    payload["updated_at"] = datetime.now(UTC).isoformat()
    _atomic_json(path, payload)


def _route() -> tuple[str, str, Optional[int]]:
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("TELEGRAM_CHAT_HM_CONTINUATION")
        or os.environ.get("TELEGRAM_CHAT_HM_EARLY_WATCH")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    thread_raw = (
        os.environ.get("TELEGRAM_THREAD_HM_CONTINUATION")
        or os.environ.get("TELEGRAM_THREAD_HM_EARLY_WATCH")
        or ""
    ).strip()
    try:
        thread = int(thread_raw) if thread_raw else None
    except ValueError:
        thread = None
    return token, chat, thread


def _retry_after_seconds(body: Mapping[str, Any], detail: str) -> int:
    parameters = body.get("parameters") if isinstance(body.get("parameters"), Mapping) else {}
    retry = _int(parameters.get("retry_after"), 0)
    if retry > 0:
        return retry
    match = re.search(r"retry\s+after\s+(\d+)", str(detail), flags=re.IGNORECASE)
    return int(match.group(1)) if match else 0


def _send(token: str, chat: str, thread: int, text: str) -> tuple[bool, str, Optional[int], int]:
    payload = {
        "chat_id": chat,
        "message_thread_id": thread,
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=10)
        try:
            body = response.json() if response.content else {}
        except ValueError:
            body = {}
        detail = str(body.get("description") or f"HTTP_{response.status_code}")
        retry_after = _retry_after_seconds(body, detail)
        if response.status_code == 429 or retry_after > 0:
            return False, "RATE_LIMITED", None, max(1, retry_after)
        if not response.ok or not body.get("ok", False):
            return False, detail, None, 0
        result = body.get("result") if isinstance(body.get("result"), Mapping) else {}
        message_id = _int(result.get("message_id"), 0)
        return (message_id > 0), "DELIVERED" if message_id > 0 else "MESSAGE_ID_MISSING", message_id or None, 0
    except requests.RequestException as exc:
        return False, f"{type(exc).__name__}:{exc}", None, 0


def _edit(token: str, chat: str, message_id: int, text: str) -> tuple[bool, str, int]:
    payload = {
        "chat_id": chat,
        "message_id": int(message_id),
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(f"https://api.telegram.org/bot{token}/editMessageText", json=payload, timeout=10)
        try:
            body = response.json() if response.content else {}
        except ValueError:
            body = {}
        detail = str(body.get("description") or f"HTTP_{response.status_code}")
        retry_after = _retry_after_seconds(body, detail)
        if response.status_code == 429 or retry_after > 0:
            return False, "RATE_LIMITED", max(1, retry_after)
        if not response.ok or not body.get("ok", False):
            if "message is not modified" in detail.lower():
                return True, "NOT_MODIFIED", 0
            return False, detail, 0
        return True, "EDITED", 0
    except requests.RequestException as exc:
        return False, f"{type(exc).__name__}:{exc}", 0


def _message_missing(detail: str) -> bool:
    value = str(detail or "").strip().lower()
    return any(token in value for token in (
        "message to edit not found",
        "message not found",
        "message_id_invalid",
    ))


def _archive_stale_message(
    state: dict[str, Any],
    *,
    episode_id: str,
    existing: Mapping[str, Any],
    now: datetime,
    reason: str,
) -> dict[str, Any]:
    stale = dict(existing)
    stale.update({
        "stale": True,
        "stale_at": now.isoformat(),
        "stale_reason": reason,
        "replacement_pending": True,
    })
    history = state.setdefault("stale_message_history", [])
    if isinstance(history, list):
        history.append(dict(stale))
        state["stale_message_history"] = history[-2000:]
    return stale


def _episode_id(symbol: str, observation: Mapping[str, Any]) -> str:
    first = _timestamp(observation.get("first_discovered_at")) or _timestamp(observation.get("origin_checkpoint_at")) or datetime.now(UTC)
    return f"{symbol}:{first.strftime('%Y%m%dT%H%MZ')}"


def _move_bucket(value: float) -> float:
    step = max(0.5, _float(os.environ.get("SCREENER_HM_CONTINUATION_MOVE_EDIT_STEP_PCT", "5"), 2.0))
    return round(math.floor(value / step) * step, 6)


def _current_blocker(record: Optional[Mapping[str, Any]], observation: Mapping[str, Any]) -> str:
    if record:
        for key in ("plan_blockers", "blockers", "risk_flags"):
            raw = record.get(key)
            if isinstance(raw, list) and raw:
                return str(raw[0])
    return str(observation.get("latest_primary_blocker") or "-")


def _format_message(
    symbol: str,
    observation: Mapping[str, Any],
    record: Optional[Mapping[str, Any]],
    decision: ContinuationDecision,
    revision: int,
) -> str:
    peak = _float(observation.get("max_forward_return_pct"))
    current = _float(observation.get("last_forward_return_pct"))
    historical, _ = _historical_stage(observation)
    current_stage = _record_stage(record)[0] if record else "NOT_IN_LATEST_RUN"
    return "\n".join([
        f"📈 HM CONTINUATION — UPDATE #{revision}",
        "",
        f"Symbol: {_display_symbol(symbol)}",
        f"Class: {decision.classification}",
        f"Stage: {decision.lifecycle_stage}",
        "",
        f"Deteksi awal: {_display_time(observation.get('first_discovered_at'))}",
        f"Harga deteksi: {_number(observation.get('origin_price'))}",
        f"24H saat deteksi: {_pct(observation.get('origin_change_24h_pct'))}",
        f"Move sekarang dari deteksi: {_pct(current)}",
        f"Peak move dari deteksi: {_pct(peak)}",
        f"Harga terkini: {_number(observation.get('last_price'))}",
        "",
        f"Stage tertinggi awal: {historical}",
        f"Current scanner stage: {current_stage}",
        f"Blocker terkini: {_current_blocker(record, observation)}",
        f"Continuation score: {decision.score:.1f}/100",
        "",
        "Status: TRACK / WATCH ONLY — continuation dipertahankan dari episode awal.",
        "READY hanya boleh berasal dari gate core; sidecar ini tidak membuat entry signal.",
    ])


def process_continuation_cycle(
    *,
    shadow_root: Path,
    tracker_path: Optional[Path] = None,
    state_path: Optional[Path] = None,
    library_path: Optional[Path] = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    tracker = tracker_path or shadow_root / "forward_high_mover_v3335.json"
    state_target = state_path or continuation_state_path()
    library_target = library_path or continuation_library_path()
    state = load_state(state_target)
    rows = tracker_rows(tracker)
    observations = canonical_continuation_observations(rows)
    run_dir, records = read_latest_completed_run(shadow_root)
    run_text = str(run_dir) if run_dir else ""
    telegram_enabled = _truthy("SCREENER_HM_CONTINUATION_TELEGRAM_ENABLED", False)

    result: dict[str, Any] = {
        "model": MODEL,
        "delivery_policy": DELIVERY_POLICY,
        "deleted_message_recovery_policy": DELETED_MESSAGE_RECOVERY_POLICY,
        "enabled": _truthy("SCREENER_HM_CONTINUATION_ENABLED", True),
        "telegram_enabled": telegram_enabled,
        "dry_run": dry_run,
        "run_dir": run_text or None,
        "tracker_rows": len(rows),
        "symbols": len(observations),
        "eligible": 0,
        "actionable": 0,
        "actionable_watch": 0,
        "actionable_armed": 0,
        "tracking_only": 0,
        "sent": 0,
        "edited": 0,
        "deduplicated": 0,
        "debounced": 0,
        "queued": 0,
        "queue_depth": 0,
        "bootstrap_suppressed": 0,
        "rate_limited": False,
        "retry_after_seconds": 0,
        "cooldown_remaining_seconds": 0,
        "stale_message_detected": 0,
        "stale_message_recovered": 0,
        "stale_message_pending_replacement": 0,
        "errors": [],
    }
    if not result["enabled"]:
        result["reason"] = "CONTINUATION_DISABLED"
        return result
    if run_dir is None:
        result["errors"].append("NO_COMPLETED_RUN")
        return result

    token, chat, thread = _route()
    if telegram_enabled and not dry_run and (not token or not chat or thread is None):
        result["errors"].append("CONTINUATION_ROUTE_NOT_CONFIGURED")
        return result

    now = datetime.now(UTC)
    episodes = state.setdefault("episodes", {})
    messages = state.setdefault("messages", {})
    pending = state.setdefault("pending_notifications", {})
    policy_migration = str(state.get("delivery_policy") or "") != DELIVERY_POLICY
    contexts: dict[str, dict[str, Any]] = {}
    eligible_episode_ids: set[str] = set()

    for symbol, observation in observations.items():
        record = records.get(symbol)
        decision = assess_continuation(observation, record)
        if not decision.eligible:
            continue
        result["eligible"] += 1
        episode_id = _episode_id(symbol, observation)
        eligible_episode_ids.add(episode_id)
        episode = episodes.get(episode_id) if isinstance(episodes.get(episode_id), Mapping) else None
        if episode is None:
            episode = {
                "episode_id": episode_id,
                "symbol": symbol,
                "origin_snapshot": {
                    "observation_id": observation.get("origin_observation_id"),
                    "checkpoint_at": observation.get("origin_checkpoint_at"),
                    "price": observation.get("origin_price"),
                    "change_24h_pct": observation.get("origin_change_24h_pct"),
                    "quote_volume_usdt": observation.get("origin_quote_volume_usdt"),
                    "first_discovered_at": observation.get("first_discovered_at"),
                    "first_watch_at": observation.get("first_watch_at"),
                    "first_armed_at": observation.get("first_armed_at"),
                    "first_ready_at": observation.get("first_ready_at"),
                },
                "created_at": now.isoformat(),
            }
            episodes[episode_id] = episode
            if not dry_run:
                _append_jsonl(library_target, {
                    "schema_version": SCHEMA_VERSION,
                    "model": MODEL,
                    "event": "CONTINUATION_ORIGIN_SNAPSHOT",
                    "episode_id": episode_id,
                    "captured_at": now.isoformat(),
                    "origin_snapshot": dict(episode["origin_snapshot"]),
                })
        else:
            episode = dict(episode)
            episodes[episode_id] = episode

        peak = _float(observation.get("max_forward_return_pct"))
        current = _float(observation.get("last_forward_return_pct"))
        action = assess_notification_actionability(observation, record, decision)
        if action.actionable:
            result["actionable"] += 1
            if action.level >= 2:
                result["actionable_armed"] += 1
            else:
                result["actionable_watch"] += 1
        else:
            result["tracking_only"] += 1

        episode["last_seen_at"] = now.isoformat()
        episode["last_seen_run"] = run_text
        episode["latest_continuation"] = {
            "classification": decision.classification,
            "lifecycle_stage": decision.lifecycle_stage,
            "score": decision.score,
            "peak_return_pct": peak,
            "current_return_pct": current,
            "actionable": action.actionable,
            "action_level": action.level,
            "action_label": action.label,
            "action_priority": action.priority,
            "blocker": _current_blocker(record, observation),
        }

        material = {
            "classification": decision.classification,
            "lifecycle_stage": decision.lifecycle_stage,
            "action_level": action.level,
            "action_label": action.label,
            "score_band": int(decision.score // 5 * 5),
            "current_move_bucket": _move_bucket(current),
            "peak_move_bucket": _move_bucket(peak),
            "current_record_stage": _record_stage(record)[0] if record else "MISSING",
            "blocker": _current_blocker(record, observation),
        }
        material_hash = _hash(material)
        existing = messages.get(episode_id) if isinstance(messages.get(episode_id), Mapping) else None
        if isinstance(existing, Mapping) and bool(existing.get("stale", False)):
            existing = None
        prior_level = _int(episode.get("delivery_baseline_action_level"), 0)
        prior_hash = str(episode.get("delivery_baseline_material_hash") or "")

        # Tracking-only mode is the safe bootstrap mechanism. It continuously
        # advances the baseline without creating Telegram backlog. Existing
        # message ids and delivery state are preserved untouched.
        if policy_migration or not telegram_enabled:
            episode["delivery_baseline_action_level"] = action.level
            episode["delivery_baseline_material_hash"] = material_hash
            episode["delivery_baseline_at"] = now.isoformat()
            episode["delivery_baseline_run"] = run_text
            episode["delivery_baseline_reason"] = "POLICY_MIGRATION" if policy_migration else "TELEGRAM_DISABLED_TRACKING"
            pending.pop(episode_id, None)
            result["bootstrap_suppressed"] += 1 if action.actionable else 0
            continue

        # Non-actionable state resets the baseline to zero. A later promotion
        # back to WATCH/ARMED is therefore a genuinely new notification event.
        if not action.actionable:
            episode["delivery_baseline_action_level"] = 0
            episode["delivery_baseline_material_hash"] = material_hash
            episode["delivery_baseline_at"] = now.isoformat()
            episode["delivery_baseline_run"] = run_text
            pending.pop(episode_id, None)
            continue

        kind: Optional[str] = None
        active_message = messages.get(episode_id) if isinstance(messages.get(episode_id), Mapping) else None
        stale_message = bool(isinstance(active_message, Mapping) and active_message.get("stale", False))
        if existing and existing.get("message_id"):
            if material_hash != prior_hash:
                kind = "EDIT"
        elif stale_message:
            # The Telegram message was deleted externally. Keep the historical
            # record, but create one replacement message for the still-actionable
            # episode. This prevents an endless edit-failure loop.
            kind = "SEND"
        else:
            if action.level > prior_level:
                kind = "SEND"

        if kind is None:
            if material_hash == prior_hash:
                result["deduplicated"] += 1
            continue

        queue_item = pending.get(episode_id) if isinstance(pending.get(episode_id), Mapping) else {}
        queue_item = dict(queue_item)
        queue_item.update({
            "episode_id": episode_id,
            "symbol": symbol,
            "kind": kind,
            "priority": action.priority,
            "action_level": action.level,
            "material_hash": material_hash,
            "last_queued_at": now.isoformat(),
            "last_queued_run": run_text,
        })
        queue_item.setdefault("first_queued_at", now.isoformat())
        pending[episode_id] = queue_item
        result["queued"] += 1
        contexts[episode_id] = {
            "symbol": symbol,
            "observation": observation,
            "record": record,
            "decision": decision,
            "action": action,
            "material": material,
            "material_hash": material_hash,
            "existing": existing,
        }

    # Drop queue entries that are no longer continuation-eligible. Queue state
    # remains persistent for valid episodes, but stale historical work is never
    # replayed blindly.
    for queued_episode_id in list(pending):
        if queued_episode_id not in eligible_episode_ids:
            pending.pop(queued_episode_id, None)

    # A policy migration never sends or edits in the same cycle. This is what
    # prevents 72h historical episodes from becoming a Telegram burst.
    if policy_migration:
        state["delivery_policy"] = DELIVERY_POLICY
        state["delivery_policy_bootstrap_at"] = now.isoformat()
        state["delivery_policy_bootstrap_run"] = run_text
        pending.clear()
        result["reason"] = "DELIVERY_POLICY_BOOTSTRAPPED_NO_SEND"
    elif telegram_enabled:
        cooldown_until = _timestamp(state.get("telegram_cooldown_until"))
        if cooldown_until is not None and cooldown_until > now:
            result["rate_limited"] = True
            result["cooldown_remaining_seconds"] = max(1, int((cooldown_until - now).total_seconds()))
        else:
            state["telegram_cooldown_until"] = None
            max_sends = max(0, _int(os.environ.get("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "3"), 3))
            max_edits = max(0, _int(os.environ.get("SCREENER_HM_CONTINUATION_MAX_EDIT_PER_CYCLE", "5"), 5))
            request_interval = max(0.0, _float(os.environ.get("SCREENER_HM_CONTINUATION_MIN_REQUEST_INTERVAL_SECONDS", "1.1"), 1.1))
            padding = max(0, _int(os.environ.get("SCREENER_HM_CONTINUATION_RATE_LIMIT_PADDING_SECONDS", "2"), 2))
            sent_used = 0
            edit_request_used = 0
            last_request_at = 0.0

            queue = sorted(
                (dict(item) for item in pending.values() if isinstance(item, Mapping)),
                key=lambda item: (
                    -_float(item.get("priority")),
                    str(item.get("first_queued_at") or ""),
                    str(item.get("symbol") or ""),
                ),
            )
            for item in queue:
                episode_id = str(item.get("episode_id") or "")
                kind = str(item.get("kind") or "")
                context = contexts.get(episode_id)
                if context is None:
                    # Queue is persistent, but stale items are never sent using
                    # old snapshots. They wait until the current cycle rebuilds
                    # an actionable context, or are dropped when no longer valid.
                    continue
                if kind == "SEND" and sent_used >= max_sends:
                    continue
                if kind == "EDIT" and edit_request_used >= max_edits:
                    continue

                elapsed = time.monotonic() - last_request_at if last_request_at else request_interval
                if elapsed < request_interval:
                    time.sleep(request_interval - elapsed)
                last_request_at = time.monotonic()

                symbol = str(context["symbol"])
                observation = context["observation"]
                record = context["record"]
                decision = context["decision"]
                material = context["material"]
                material_hash = str(context["material_hash"])
                existing = context["existing"]
                revision = _int(existing.get("revision"), 0) + 1 if isinstance(existing, Mapping) else 1
                text = _format_message(symbol, observation, record, decision, revision)

                if dry_run:
                    result["edited" if kind == "EDIT" else "sent"] += 1
                    pending.pop(episode_id, None)
                    continue

                if kind == "EDIT" and isinstance(existing, Mapping) and existing.get("message_id"):
                    edit_request_used += 1
                    ok, detail, retry_after = _edit(token, str(existing.get("chat_id") or chat), _int(existing.get("message_id")), text)
                    if not ok and retry_after > 0:
                        cooldown = now + timedelta(seconds=retry_after + padding)
                        state["telegram_cooldown_until"] = cooldown.isoformat()
                        result["rate_limited"] = True
                        result["retry_after_seconds"] = retry_after
                        result["errors"].append({"symbol": symbol, "action": "EDIT", "error": "RATE_LIMITED", "retry_after": retry_after})
                        break
                    if not ok and _message_missing(detail):
                        result["stale_message_detected"] += 1
                        stale = _archive_stale_message(
                            state,
                            episode_id=episode_id,
                            existing=existing,
                            now=now,
                            reason="TELEGRAM_MESSAGE_DELETED_OR_MISSING",
                        )
                        messages[episode_id] = stale
                        queued = dict(pending.get(episode_id) or {})
                        queued["kind"] = "SEND"
                        queued["replacement_for_message_id"] = _int(existing.get("message_id"), 0)
                        queued["last_queued_at"] = now.isoformat()
                        queued["last_queued_run"] = run_text
                        pending[episode_id] = queued
                        if sent_used >= max_sends:
                            result["stale_message_pending_replacement"] += 1
                            continue
                        elapsed = time.monotonic() - last_request_at if last_request_at else request_interval
                        if elapsed < request_interval:
                            time.sleep(request_interval - elapsed)
                        last_request_at = time.monotonic()
                        send_ok, send_detail, message_id, send_retry_after = _send(token, chat, int(thread), text)
                        if not send_ok and send_retry_after > 0:
                            cooldown = now + timedelta(seconds=send_retry_after + padding)
                            state["telegram_cooldown_until"] = cooldown.isoformat()
                            result["rate_limited"] = True
                            result["retry_after_seconds"] = send_retry_after
                            result["errors"].append({"symbol": symbol, "action": "REPLACE", "error": "RATE_LIMITED", "retry_after": send_retry_after})
                            break
                        if not send_ok or message_id is None:
                            result["stale_message_pending_replacement"] += 1
                            result["errors"].append({"symbol": symbol, "action": "REPLACE", "error": send_detail})
                            continue
                        messages[episode_id] = {
                            "episode_id": episode_id,
                            "symbol": symbol,
                            "chat_id": chat,
                            "thread_id": thread,
                            "message_id": message_id,
                            "revision": revision,
                            "material": material,
                            "material_hash": material_hash,
                            "message_text": text,
                            "first_sent_at": now.isoformat(),
                            "last_edited_at": now.isoformat(),
                            "last_seen_at": now.isoformat(),
                            "last_seen_run": run_text,
                            "replaces_message_id": _int(existing.get("message_id"), 0),
                            "recovered_from_deleted_message": True,
                        }
                        sent_used += 1
                        result["sent"] += 1
                        result["stale_message_recovered"] += 1
                        kind = "REPLACE"
                    elif not ok:
                        result["errors"].append({"symbol": symbol, "action": "EDIT", "error": detail})
                        continue
                    else:
                        updated = dict(existing)
                        updated.update({
                            "revision": revision,
                            "material": material,
                            "material_hash": material_hash,
                            "message_text": text,
                            "last_edited_at": now.isoformat(),
                            "last_seen_at": now.isoformat(),
                            "last_seen_run": run_text,
                        })
                        messages[episode_id] = updated
                        result["edited"] += 1
                else:
                    ok, detail, message_id, retry_after = _send(token, chat, int(thread), text)
                    if not ok and retry_after > 0:
                        cooldown = now + timedelta(seconds=retry_after + padding)
                        state["telegram_cooldown_until"] = cooldown.isoformat()
                        result["rate_limited"] = True
                        result["retry_after_seconds"] = retry_after
                        result["errors"].append({"symbol": symbol, "action": "SEND", "error": "RATE_LIMITED", "retry_after": retry_after})
                        break
                    if not ok or message_id is None:
                        result["errors"].append({"symbol": symbol, "action": "SEND", "error": detail})
                        continue
                    messages[episode_id] = {
                        "episode_id": episode_id,
                        "symbol": symbol,
                        "chat_id": chat,
                        "thread_id": thread,
                        "message_id": message_id,
                        "revision": revision,
                        "material": material,
                        "material_hash": material_hash,
                        "message_text": text,
                        "first_sent_at": now.isoformat(),
                        "last_edited_at": now.isoformat(),
                        "last_seen_at": now.isoformat(),
                        "last_seen_run": run_text,
                    }
                    sent_used += 1
                    result["sent"] += 1

                episode = dict(episodes.get(episode_id) or {})
                episode["delivery_baseline_action_level"] = _int(context["action"].level)
                episode["delivery_baseline_material_hash"] = material_hash
                episode["delivery_baseline_at"] = now.isoformat()
                episode["delivery_baseline_run"] = run_text
                episodes[episode_id] = episode
                pending.pop(episode_id, None)
                _append_jsonl(library_target, {
                    "schema_version": SCHEMA_VERSION,
                    "model": MODEL,
                    "event": (
                        "CONTINUATION_MESSAGE_UPDATE" if kind == "EDIT"
                        else "CONTINUATION_MESSAGE_REPLACED" if kind == "REPLACE"
                        else "CONTINUATION_FIRST_ALERT"
                    ),
                    "episode_id": episode_id,
                    "captured_at": now.isoformat(),
                    "material": material,
                    "decision": {
                        "score": decision.score,
                        "classification": decision.classification,
                        "lifecycle_stage": decision.lifecycle_stage,
                        "reasons": list(decision.reasons),
                        "notification": {
                            "level": context["action"].level,
                            "label": context["action"].label,
                            "priority": context["action"].priority,
                            "reasons": list(context["action"].reasons),
                        },
                    },
                })

    result["queue_depth"] = len(pending)
    state["last_processed_run"] = run_text
    state["last_cycle_at"] = datetime.now(UTC).isoformat()
    state["last_cycle_summary"] = dict(result)
    if not dry_run:
        save_state(state_target, state)
    return result


__all__ = [
    "ContinuationDecision",
    "NotificationDecision",
    "MODEL",
    "DELIVERY_POLICY",
    "assess_continuation",
    "assess_notification_actionability",
    "canonical_continuation_observations",
    "continuation_classification",
    "continuation_library_path",
    "continuation_state_path",
    "load_env_file",
    "process_continuation_cycle",
    "read_latest_completed_run",
    "tracker_rows",
]
