f\n\nLEGACY_EARLY_WATCH_TOPIC_RETIRED = Truerom __future__ import annotations

"""Research-only Telegram sidecar for high-mover Spot candidates.

V2 compacts Telegram output to one editable message per coin, topic, and
canonical episode. Internal scanner and shadow data remain append-only.

This module intentionally does not change the v3.3.35 scanner, lifecycle, READY
state, or executor. It reads completed shadow artifacts and the forward high-
mover tracker, then routes only three trading event families plus SYSTEM:

- HM_EARLY_WATCH
- HM_SMC_CONFIRMED
- HM_OUTCOME
- SYSTEM

Delivery state and the immutable pattern library are separate from the existing
v3.3.35 Telegram delivery store.
"""

import hashlib
import json
import math
import os
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

import requests

from screener_v33.config import is_excluded_spot_symbol

MODEL = "HIGH_MOVER_TELEGRAM_SIDECAR_V2"
SCHEMA_VERSION = "2.0.0"
EVENT_FAMILIES = {
    "HM_EARLY_WATCH",
    "HM_SMC_CONFIRMED",
    "HM_OUTCOME",
    "SYSTEM",
}
MILESTONES = (20, 50, 100)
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
class CandidateDecision:
    eligible: bool
    score: float
    classification: str
    reasons: tuple[str, ...]


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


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


def _display_symbol(value: Any) -> str:
    symbol = str(value or "-").upper()
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    return f"${base}/USDT"


def _read_json(path: Path, default: Any) -> Any:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    return payload


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=False)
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


def load_env_file(path: Optional[Path] = None) -> None:
    env_path = path or Path(os.environ.get("SCREENER_ENV_FILE", ".env"))
    if not env_path.exists():
        return
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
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


def _integer(raw: Any) -> Optional[int]:
    try:
        text = str(raw).strip()
        return int(text) if text else None
    except (TypeError, ValueError):
        return None


def route_for_family(family: str) -> tuple[str, str, Optional[int]]:
    load_env_file()
    family = family.upper()
    if family not in EVENT_FAMILIES:
        family = "SYSTEM"
    if family == "HM_EARLY_WATCH" and LEGACY_EARLY_WATCH_TOPIC_RETIRED:
        return "", "", None
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    generic_chat = (
        os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    chat = (
        os.environ.get(f"TELEGRAM_CHAT_{family}")
        or os.environ.get(f"TELEGRAM_{family}_CHAT_ID")
        or generic_chat
        or ""
    ).strip()
    thread = _integer(
        os.environ.get(f"TELEGRAM_THREAD_{family}", "")
        or os.environ.get(f"TELEGRAM_{family}_THREAD_ID", "")
    )
    return token, chat, thread


def state_path() -> Path:
    return Path(
        os.environ.get(
            "SCREENER_HM_TELEGRAM_STATE",
            str(Path(".screener_state") / "telegram_high_mover_delivery_v1.json"),
        )
    )


def pattern_library_path() -> Path:
    return Path(
        os.environ.get(
            "SCREENER_HM_PATTERN_LIBRARY",
            str(Path(".screener_state") / "high_mover_pattern_library_v1.jsonl"),
        )
    )


def load_state(path: Optional[Path] = None) -> dict[str, Any]:
    target = path or state_path()
    payload = _read_json(target, {})
    if not isinstance(payload, dict):
        payload = {}
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault("model", MODEL)
    payload.setdefault("created_at", datetime.now(UTC).isoformat())
    payload.setdefault("delivered", {})
    payload.setdefault("episodes", {})
    payload.setdefault("active_messages", {})
    payload.setdefault("message_history", [])
    payload.setdefault("last_processed_run", None)
    payload.setdefault("last_cycle_at", None)
    # V1 state had delivery fingerprints but no Telegram message_id. Preserve
    # all of it. V2 creates one new canonical message only when a currently
    # eligible episode is first observed after upgrade; all later changes edit
    # that message in place.
    payload.setdefault("migrated_from_v1", bool(payload.get("delivered") and not payload.get("active_messages")))
    return payload


def save_state(payload: Mapping[str, Any], path: Optional[Path] = None) -> None:
    target = path or state_path()
    updated = dict(payload)
    updated["schema_version"] = SCHEMA_VERSION
    updated["model"] = MODEL
    updated["updated_at"] = datetime.now(UTC).isoformat()
    _atomic_json(target, updated)


def _hash(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _leader_rotation(record: Mapping[str, Any], observation: Mapping[str, Any]) -> dict[str, Any]:
    candidate = record.get("leader_rotation")
    if not isinstance(candidate, Mapping):
        candidate = observation.get("leader_rotation")
    return dict(candidate) if isinstance(candidate, Mapping) else {}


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


def _record_score(record: Mapping[str, Any]) -> float:
    return _float(record.get("score", record.get("core_score", 0.0)))


def _best_record(records: Iterable[Mapping[str, Any]]) -> Optional[dict[str, Any]]:
    best: Optional[dict[str, Any]] = None
    best_key: tuple[int, float, float] = (-1, -1.0, -1.0)
    for raw in records:
        if not isinstance(raw, Mapping):
            continue
        record = dict(raw)
        stage, rank = _record_stage(record)
        smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
        execution = _float(smc.get("execution_readiness_score", smc.get("score", 0.0)))
        key = (rank, execution, _record_score(record))
        if key > best_key:
            record["_hm_stage"] = stage
            best = record
            best_key = key
    return best


def read_latest_completed_run(shadow_root: Path) -> tuple[Optional[Path], dict[str, dict[str, Any]]]:
    runs_path = shadow_root / "runs.jsonl"
    output_dir: Optional[Path] = None
    if runs_path.exists():
        try:
            with runs_path.open("r", encoding="utf-8", errors="replace") as handle:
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
        directories = sorted(
            (item for item in shadow_root.glob("run_*") if item.is_dir()),
            key=lambda item: item.stat().st_mtime,
        )
        output_dir = directories[-1] if directories else None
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
            if not symbol or is_excluded_spot_symbol(symbol):
                continue
            grouped.setdefault(symbol, []).append(item)
    result: dict[str, dict[str, Any]] = {}
    for symbol, rows in grouped.items():
        best = _best_record(rows)
        if best is not None:
            result[symbol] = best
    return output_dir, result


def read_forward_rows(path: Path) -> list[dict[str, Any]]:
    state = _read_json(path, {})
    if not isinstance(state, dict):
        return []
    rows: list[dict[str, Any]] = []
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
                    if isinstance(item, dict):
                        rows.append(item)
        except OSError:
            pass
    active = state.get("active") if isinstance(state.get("active"), Mapping) else {}
    rows.extend(dict(item) for item in active.values() if isinstance(item, Mapping))
    return rows


def canonical_observations(rows: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Choose one earliest useful checkpoint per symbol for current episode.

    Checkpoint rows are denominator observations, not independent episodes. The
    earliest checkpoint that eventually records discovery is preferred. A later
    checkpoint may replace it only when the earlier one has no discovery state.
    """
    grouped: dict[str, list[dict[str, Any]]] = {}
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if symbol and not is_excluded_spot_symbol(symbol):
            grouped.setdefault(symbol, []).append(dict(raw))
    result: dict[str, dict[str, Any]] = {}
    for symbol, items in grouped.items():
        items.sort(key=lambda row: str(row.get("checkpoint_at") or ""))
        checkpoint_times = [_timestamp(row.get("checkpoint_at")) for row in items]
        valid_times = [item for item in checkpoint_times if item is not None]
        if valid_times:
            newest_checkpoint = max(valid_times)
            window_hours = max(6.0, _float(os.environ.get("SCREENER_HM_EPISODE_WINDOW_HOURS", "24"), 24.0))
            window_start = newest_checkpoint.timestamp() - window_hours * 3600.0
            recent_items = [
                row for row in items
                if (_timestamp(row.get("checkpoint_at")) or newest_checkpoint).timestamp() >= window_start
            ]
            if recent_items:
                items = recent_items
        discovered = [row for row in items if row.get("first_discovered_at")]
        chosen = discovered[0] if discovered else items[-1]
        # Preserve immutable checkpoint features from the earliest discovered
        # observation, but merge sampled outcomes across all checkpoint rows.
        newest = max(items, key=lambda row: str(row.get("last_observed_at") or ""))
        for key in ("last_observed_at", "last_price", "last_forward_return_pct"):
            if newest.get(key) is not None:
                chosen[key] = newest.get(key)
        chosen["max_forward_return_pct"] = max(
            _float(row.get("max_forward_return_pct")) for row in items
        )
        chosen["min_forward_return_pct"] = min(
            _float(row.get("min_forward_return_pct")) for row in items
        )
        for threshold in (4, 8, 12, 20):
            at_key = f"first_{threshold}pct_at"
            price_key = f"first_{threshold}pct_price"
            hit_rows = [row for row in items if row.get(at_key)]
            if hit_rows:
                first_hit = min(hit_rows, key=lambda row: str(row.get(at_key)))
                chosen[at_key] = first_hit.get(at_key)
                chosen[price_key] = first_hit.get(price_key)
        chosen["_checkpoint_observation_count"] = len(items)
        result[symbol] = chosen
    return result


def _hard_blockers(record: Mapping[str, Any], observation: Mapping[str, Any]) -> set[str]:
    values: list[str] = []
    for key in ("plan_blockers", "blockers", "risk_flags"):
        raw = record.get(key)
        if isinstance(raw, list):
            values.extend(str(item).upper() for item in raw)
    latest = observation.get("latest_primary_blocker")
    if latest:
        values.append(str(latest).upper())
    pre = record.get("pre_pump_structure") if isinstance(record.get("pre_pump_structure"), Mapping) else {}
    raw_pre = pre.get("blockers")
    if isinstance(raw_pre, list):
        values.extend(str(item).upper() for item in raw_pre)
    return set(values)


def _source_names(rotation: Mapping[str, Any]) -> list[str]:
    raw = rotation.get("sources")
    if isinstance(raw, list):
        return [str(item).upper() for item in raw]
    primary = rotation.get("primary_source")
    return [str(primary).upper()] if primary else []


def classify_mover(change_24h_pct: float) -> str:
    if change_24h_pct <= 8.0:
        return "PRE_PUMP_HIGH_MOVER"
    if change_24h_pct <= 20.0:
        return "EARLY_CONTINUATION"
    if change_24h_pct <= 60.0:
        return "MATURE_CONTINUATION"
    return "EXTREME_CONTINUATION"


def assess_early_watch(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
) -> CandidateDecision:
    reasons: list[str] = []
    if not observation.get("first_discovered_at"):
        return CandidateDecision(False, 0.0, "NOT_DISCOVERED", ("NO_DISCOVERY_TIMESTAMP",))
    max_return = _float(observation.get("max_forward_return_pct"))
    first4 = observation.get("first_4pct_at")
    if first4 is not None or max_return + 1e-9 >= 4.0:
        return CandidateDecision(False, 0.0, "ALREADY_EXPANDED", ("FIRST_4PCT_ALREADY_RECORDED",))

    change24 = _float(observation.get("checkpoint_change_24h_pct"))
    min_change = _float(os.environ.get("SCREENER_HM_EARLY_MIN_CHANGE_24H_PCT", "-15"), -15.0)
    max_change = _float(os.environ.get("SCREENER_HM_EARLY_MAX_CHANGE_24H_PCT", "20"), 20.0)
    if not (min_change <= change24 <= max_change):
        return CandidateDecision(False, 0.0, classify_mover(change24), ("CHANGE_24H_OUTSIDE_EARLY_RANGE",))

    quote_volume = _float(observation.get("checkpoint_quote_volume_usdt"))
    min_volume = _float(os.environ.get("SCREENER_HM_EARLY_MIN_QUOTE_VOLUME_USDT", "30000"), 30000.0)
    if quote_volume < min_volume:
        return CandidateDecision(False, 0.0, classify_mover(change24), ("QUOTE_VOLUME_BELOW_HM_MIN",))

    blockers = _hard_blockers(record, observation)
    fatal_tokens = (
        "NON_EXECUTABLE_MARKET", "STALE_MARKET", "ZERO_LIVE_BOOK",
        "MARKET_NOT_TRADING", "INVALID_SYMBOL", "FINAL_READY_INVARIANT_FAILED",
        "SEVERE_CHASE", "PRE_PUMP_CHASE_TOO_FAR", "ABS_CHANGE_24H_ABOVE_60",
    )
    fatal = sorted(item for item in blockers if any(token in item for token in fatal_tokens))
    if fatal:
        return CandidateDecision(False, 0.0, classify_mover(change24), tuple(fatal))

    rotation = _leader_rotation(record, observation)
    sources = _source_names(rotation)
    stage, rank = _record_stage(record)
    score = 0.0
    if min_change <= change24 <= 8.0:
        score += 18.0
        reasons.append("PRE_PUMP_CHANGE_PROFILE")
    elif change24 <= 20.0:
        score += 10.0
        reasons.append("EARLY_CONTINUATION_PROFILE")
    if quote_volume >= 1_000_000:
        score += 12.0
        reasons.append("QUOTE_VOLUME_GE_1M")
    elif quote_volume >= 100_000:
        score += 8.0
        reasons.append("QUOTE_VOLUME_GE_100K")
    else:
        score += 4.0

    preferred_sources = {"SCAN_ACCELERATION", "EARLY_MOMENTUM", "VOLUME_ROTATION", "TOP_GAINER"}
    source_hits = len(preferred_sources.intersection(sources))
    score += min(24.0, source_hits * 8.0)
    if source_hits:
        reasons.append("LEADER_ROTATION_SOURCE")
    leader_score = _float(rotation.get("leader_score"))
    score += min(18.0, max(0.0, leader_score) / 5.0)
    persistence = rotation.get("persistence") if isinstance(rotation.get("persistence"), Mapping) else {}
    if _int(persistence.get("consecutive_scans")) >= 2:
        score += 6.0
        reasons.append("PERSISTENCE_CONFIRMED")
    if _float(persistence.get("change_acceleration_pp")) > 0:
        score += 5.0
        reasons.append("RANK_OR_CHANGE_ACCELERATION")
    if rank >= 3:
        score += 12.0
        reasons.append(f"STAGE_{stage}")
    elif rank == 2:
        score += 7.0
        reasons.append("BLOCKED_BUT_TRACKED")
    else:
        score += 3.0
    if bool(observation.get("gainer_diagnostic_member")) or bool(record.get("gainer_diagnostic_member")):
        score += 5.0
        reasons.append("GAINER_DIAGNOSTIC_MEMBER")

    penalty_tokens = {
        "CVD_BEARISH_DIVERGENCE": 8.0,
        "EMA_4H_FULL_BEAR": 8.0,
        "HTF_CHOPPY": 5.0,
        "INITIAL_CANDLE_NOT_BULLISH": 5.0,
        "EMA13_NOT_RISING": 6.0,
    }
    for token, penalty in penalty_tokens.items():
        if any(token in item for item in blockers):
            score -= penalty
            reasons.append(f"PENALTY_{token}")

    threshold = _float(os.environ.get("SCREENER_HM_EARLY_MIN_SCORE", "55"), 55.0)
    score = round(max(0.0, min(100.0, score)), 3)
    return CandidateDecision(score >= threshold, score, classify_mover(change24), tuple(reasons))


def assess_smc_confirmed(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    *,
    early_profile_score: float,
) -> CandidateDecision:
    reasons: list[str] = []
    if early_profile_score < _float(os.environ.get("SCREENER_HM_SMC_MIN_EARLY_SCORE", "55"), 55.0):
        return CandidateDecision(False, early_profile_score, "SMC_NOT_ELIGIBLE", ("EARLY_PROFILE_SCORE_LOW",))
    stage, _rank = _record_stage(record)
    if stage not in {"ARMED", "READY"}:
        return CandidateDecision(False, early_profile_score, "SMC_NOT_CONFIRMED", ("STAGE_NOT_ARMED_OR_READY",))
    smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
    structure = _int(smc.get("structure_score", smc.get("score", 0)))
    execution = _int(smc.get("execution_readiness_score", smc.get("score", 0)))
    structure_min = _int(os.environ.get("SCREENER_HM_SMC_STRUCTURE_MIN", "4"), 4)
    execution_min = _int(os.environ.get("SCREENER_HM_SMC_EXECUTION_MIN", "4"), 4)
    if structure < structure_min:
        reasons.append("SMC_STRUCTURE_BELOW_MIN")
    if execution < execution_min:
        reasons.append("SMC_EXECUTION_BELOW_MIN")
    direction = smc.get("ready_direction_gate") if isinstance(smc.get("ready_direction_gate"), Mapping) else {}
    if not bool(direction.get("passed", False)):
        reasons.append("SMC_DIRECTION_GATE_FAILED")
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    if not bool(sr.get("support_maturity_gate_pass", False)):
        reasons.append("SUPPORT_NOT_MATURE")
    room = sr.get("nearest_resistance_room_pct")
    min_room = _float(os.environ.get("SCREENER_HM_SMC_MIN_ROOM_PCT", "4"), 4.0)
    if room is None or not bool(sr.get("room_gate_pass", False)) or _float(room) + 1e-9 < min_room:
        reasons.append("ROOM_GATE_NOT_CONFIRMED")
    pre = record.get("pre_pump_structure") if isinstance(record.get("pre_pump_structure"), Mapping) else {}
    if _float(pre.get("chase_distance_pct")) > _float(pre.get("max_chase_distance_pct"), 2.5):
        reasons.append("CHASE_DISTANCE_EXCEEDED")
    if reasons:
        return CandidateDecision(False, early_profile_score, "SMC_NOT_CONFIRMED", tuple(reasons))
    score = min(100.0, early_profile_score + 10.0 + structure * 2.0 + execution * 2.0)
    return CandidateDecision(True, round(score, 3), "HM_SMC_CONFIRMED", ("ALL_SMC_HARD_GATES_PASSED",))


def _episode_id(symbol: str, observation: Mapping[str, Any]) -> str:
    first = _timestamp(observation.get("first_discovered_at")) or _timestamp(observation.get("checkpoint_at")) or datetime.now(UTC)
    return f"{symbol}:{first.strftime('%Y%m%dT%H%MZ')}"


def _display_time(value: Any = None) -> str:
    parsed = _timestamp(value) or datetime.now(UTC)
    zone_name = os.environ.get("SCREENER_HM_DISPLAY_TIMEZONE", "Asia/Jakarta").strip() or "Asia/Jakarta"
    try:
        zone = ZoneInfo(zone_name)
    except Exception:
        zone = ZoneInfo("UTC")
    localized = parsed.astimezone(zone)
    label = localized.tzname() or zone_name
    return localized.strftime(f"%d-%m-%Y %H:%M {label}")


def _move_bucket(value: Any) -> float:
    step = max(0.25, _float(os.environ.get("SCREENER_HM_MOVE_EDIT_STEP_PCT", "1"), 1.0))
    number = _float(value)
    scaled = number / step
    bucket = math.floor(scaled) if scaled >= 0 else math.ceil(scaled)
    return round(bucket * step, 6)


def _score_bucket(value: Any) -> int:
    step = max(1, _int(os.environ.get("SCREENER_HM_SCORE_EDIT_STEP", "5"), 5))
    return int(_float(value) // step * step)


def _room_bucket(value: Any) -> Optional[float]:
    if value is None:
        return None
    step = max(0.25, _float(os.environ.get("SCREENER_HM_ROOM_EDIT_STEP_PCT", "0.5"), 0.5))
    number = _float(value)
    return round(math.floor(number / step) * step, 6)


def _primary_blocker(record: Mapping[str, Any], observation: Mapping[str, Any]) -> Optional[str]:
    latest = observation.get("latest_primary_blocker")
    if latest:
        return str(latest)
    for key in ("plan_blockers", "blockers", "risk_flags"):
        raw = record.get(key)
        if isinstance(raw, list) and raw:
            return str(raw[0])
    pre = record.get("pre_pump_structure") if isinstance(record.get("pre_pump_structure"), Mapping) else {}
    raw_pre = pre.get("blockers")
    if isinstance(raw_pre, list) and raw_pre:
        return str(raw_pre[0])
    return None


def _message_slot_key(family: str, symbol: str, episode_id: str) -> str:
    return f"{family.upper()}|{symbol.upper()}|{episode_id}"


def _material_payload(
    kind: str,
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    score: float,
    *,
    episode_id: Optional[str] = None,
    milestone: Optional[int] = None,
) -> dict[str, Any]:
    smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    pre = record.get("pre_pump_structure") if isinstance(record.get("pre_pump_structure"), Mapping) else {}
    rotation = _leader_rotation(record, observation)
    change24 = _float(observation.get("checkpoint_change_24h_pct"))
    material = {
        "kind": kind,
        "episode_id": episode_id,
        "symbol": observation.get("symbol"),
        "classification": classify_mover(change24),
        "stage": _record_stage(record)[0],
        "status": record.get("status"),
        "mode": record.get("best_mode") or record.get("watch_lane"),
        "blocker": _primary_blocker(record, observation),
        # Exact prices and every small score fluctuation are deliberately not
        # part of material identity. Telegram updates only on meaningful bands.
        "move_bucket_pct": _move_bucket(observation.get("last_forward_return_pct")),
        "hm_score_bucket": _score_bucket(score),
        "leader_sources": sorted(set(_source_names(rotation))),
        "smc_structure": _int(smc.get("structure_score", smc.get("score", 0))),
        "smc_execution": _int(smc.get("execution_readiness_score", smc.get("score", 0))),
        "room_bucket_pct": _room_bucket(sr.get("nearest_resistance_room_pct")),
        "room_gate_pass": bool(sr.get("room_gate_pass", False)),
        "support_mature": bool(sr.get("support_maturity_gate_pass", False)),
        "trigger_reference": _number(pre.get("trigger_reference")),
        "retest_required": bool(pre.get("retest_required", False)),
    }
    if milestone is not None:
        material["milestone"] = int(milestone)
    return material


def format_early_watch(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
    promoted_to_smc: bool = False,
) -> str:
    rotation = _leader_rotation(record, observation)
    sources = _source_names(rotation)
    blocker = _primary_blocker(record, observation)
    stage = _record_stage(record)[0]
    status_line = (
        "PROMOTED — cek topic HM SMC CONFIRMED."
        if promoted_to_smc
        else "WATCH ONLY — belum ada konfirmasi entry."
    )
    return "\n".join([
        f"🚀 HM EARLY WATCH — UPDATE #{revision}",
        "",
        f"Symbol: {_display_symbol(observation.get('symbol'))}",
        f"Class: {decision.classification}",
        f"Stage: {stage}",
        f"Harga deteksi: {_number(observation.get('checkpoint_price'))}",
        f"Harga terkini: {_number(observation.get('last_price'))}",
        f"Perubahan 24H saat deteksi: {_pct(observation.get('checkpoint_change_24h_pct'))}",
        f"Move sejak checkpoint: {_pct(observation.get('last_forward_return_pct'))}",
        f"HM score: {decision.score:.1f}/100",
        f"Discovery: {', '.join(sources[:4]) if sources else 'INTERNAL_DISCOVERY'}",
        f"Status scanner: {record.get('status', '-')}",
        f"Blocker utama: {blocker or '-'}",
        f"Diperbarui: {_display_time(observation.get('last_observed_at'))}",
        "",
        f"Status: {status_line}",
    ])


def format_smc_confirmed(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
) -> str:
    smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    pre = record.get("pre_pump_structure") if isinstance(record.get("pre_pump_structure"), Mapping) else {}
    signal = record.get("canonical_signal") if isinstance(record.get("canonical_signal"), Mapping) else {}
    entry = signal.get("entry_zone") if isinstance(signal.get("entry_zone"), list) else []
    return "\n".join([
        f"🔥 HM SMC CONFIRMED — UPDATE #{revision}",
        "",
        f"Symbol: {_display_symbol(observation.get('symbol'))}",
        f"Stage: {_record_stage(record)[0]}",
        f"Harga terkini: {_number(observation.get('last_price'))}",
        f"Move sejak checkpoint: {_pct(observation.get('last_forward_return_pct'))}",
        f"HM score: {decision.score:.1f}/100",
        f"SMC structure: {_int(smc.get('structure_score', smc.get('score', 0)))}/5",
        f"Execution readiness: {_int(smc.get('execution_readiness_score', smc.get('score', 0)))}/5",
        f"Room: {_pct(sr.get('nearest_resistance_room_pct'))}",
        f"Support mature: {bool(sr.get('support_maturity_gate_pass', False))}",
        f"Retest required: {bool(pre.get('retest_required', False))}",
        f"Trigger: {_number(pre.get('trigger_reference'))}",
        f"Entry zone: {_number(entry[0]) if len(entry) > 0 else '-'} – {_number(entry[1]) if len(entry) > 1 else '-'}",
        f"Invalidation: {_number(signal.get('invalid_below'))}",
        f"Status scanner: {record.get('status', '-')}",
        f"Diperbarui: {_display_time(observation.get('last_observed_at'))}",
        "",
        "Status: struktur terkonfirmasi; tetap tunggu trigger/plan final.",
    ])


def format_outcome(
    observation: Mapping[str, Any],
    milestone: int,
    episode: Mapping[str, Any],
    *,
    revision: int = 1,
) -> str:
    return "\n".join([
        f"📈 HM OUTCOME — UPDATE #{revision}",
        "",
        f"Symbol: {_display_symbol(observation.get('symbol'))}",
        f"Outcome tertinggi: +{milestone}% HIT",
        f"Harga deteksi: {_number(observation.get('checkpoint_price'))}",
        f"Harga terakhir: {_number(observation.get('last_price'))}",
        f"Maximum move: {_pct(observation.get('max_forward_return_pct'))}",
        f"Early Watch sent: {'YES' if episode.get('early_sent') else 'NO'}",
        f"SMC Confirmed sent: {'YES' if episode.get('smc_sent') else 'NO'}",
        f"Diperbarui: {_display_time(observation.get('last_observed_at'))}",
        "",
        "Status: hasil penelitian, bukan sinyal entry baru.",
    ])


def format_closed_message(active: Mapping[str, Any], *, revision: int, reason: str) -> str:
    family = str(active.get("family") or "HM_EARLY_WATCH")
    title = {
        "HM_EARLY_WATCH": "⚪ HM EARLY WATCH — CLOSED",
        "HM_SMC_CONFIRMED": "⚪ HM SMC CONFIRMED — CLOSED",
    }.get(family, "⚪ HM MESSAGE — CLOSED")
    return "\n".join([
        f"{title} — UPDATE #{revision}",
        "",
        f"Symbol: {_display_symbol(active.get('symbol'))}",
        f"Episode: {active.get('episode_id', '-')}",
        f"Status terakhir: {active.get('material', {}).get('status', '-')}",
        f"Move bucket terakhir: {_pct(active.get('material', {}).get('move_bucket_pct'))}",
        f"Alasan: {reason}",
        f"Ditutup: {_display_time()}",
        "",
        "Pesan dipertahankan sebagai riwayat; episode baru akan membuat pesan baru.",
    ])


def send_message(
    token: str,
    chat_id: str,
    text: str,
    thread_id: Optional[int],
) -> tuple[bool, str, Optional[int]]:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    if thread_id is not None:
        payload["message_thread_id"] = thread_id
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json=payload,
            timeout=10,
        )
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not response.ok or not body.get("ok", False):
            detail = body.get("description") or f"HTTP_{response.status_code}"
            return False, str(detail), None
        result = body.get("result") if isinstance(body.get("result"), Mapping) else {}
        message_id = _integer(result.get("message_id"))
        if message_id is None:
            return False, "TELEGRAM_MESSAGE_ID_MISSING", None
        return True, "DELIVERED", message_id
    except requests.RequestException as exc:
        return False, f"{type(exc).__name__}:{exc}", None


def send_text(token: str, chat_id: str, text: str, thread_id: Optional[int]) -> tuple[bool, str]:
    """Backward-compatible wrapper used by SYSTEM and older callers."""
    ok, detail, _message_id = send_message(token, chat_id, text, thread_id)
    return ok, detail


def edit_message_text(
    token: str,
    chat_id: str,
    message_id: int,
    text: str,
) -> tuple[bool, str]:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": int(message_id),
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/editMessageText",
            json=payload,
            timeout=10,
        )
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not response.ok or not body.get("ok", False):
            detail = str(body.get("description") or f"HTTP_{response.status_code}")
            if "message is not modified" in detail.lower():
                return True, "NOT_MODIFIED"
            return False, detail
        return True, "EDITED"
    except requests.RequestException as exc:
        return False, f"{type(exc).__name__}:{exc}"


def edit_forum_topic(token: str, chat_id: str, thread_id: int, name: str) -> tuple[bool, str]:
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/editForumTopic",
            json={"chat_id": chat_id, "message_thread_id": thread_id, "name": name},
            timeout=10,
        )
        response.raise_for_status()
        body = response.json()
        if not body.get("ok", False):
            return False, str(body.get("description", "TELEGRAM_NOT_OK"))
        return True, "RENAMED"
    except (requests.RequestException, ValueError) as exc:
        return False, f"{type(exc).__name__}:{exc}"


def rename_topics() -> dict[str, Any]:
    names = {
        "HM_EARLY_WATCH": "🚀 HM EARLY WATCH",
        "HM_SMC_CONFIRMED": "🔥 HM SMC CONFIRMED",
        "HM_OUTCOME": "📈 HM OUTCOME",
        "SYSTEM": "⚙️ SYSTEM",
    }
    result: dict[str, Any] = {"attempted": 0, "renamed": 0, "errors": []}
    for family, name in names.items():
        token, chat, thread = route_for_family(family)
        if not token or not chat or thread is None:
            result["errors"].append({"family": family, "error": "ROUTE_NOT_CONFIGURED"})
            continue
        result["attempted"] += 1
        ok, detail = edit_forum_topic(token, chat, thread, name)
        if ok:
            result["renamed"] += 1
        else:
            result["errors"].append({"family": family, "error": detail})
    return result


def _fallback_resend_allowed(detail: str) -> bool:
    lowered = detail.lower()
    return any(token in lowered for token in (
        "message to edit not found",
        "message can't be edited",
        "message can not be edited",
        "message_id_invalid",
        "message identifier is not specified",
    ))


def _record_delivery_event(
    state: dict[str, Any],
    *,
    slot_key: str,
    family: str,
    kind: str,
    action: str,
    material: Mapping[str, Any],
    message_id: Optional[int],
    thread_id: Optional[int],
) -> None:
    fingerprint = _hash({
        "slot_key": slot_key,
        "action": action,
        "material": dict(material),
        "message_id": message_id,
    })
    state.setdefault("delivered", {})[fingerprint] = {
        "family": family,
        "kind": kind,
        "action": action,
        "delivered_at": datetime.now(UTC).isoformat(),
        "message_id": message_id,
        "message_thread_id": thread_id,
        "material": dict(material),
    }


def _upsert_message(
    *,
    family: str,
    kind: str,
    symbol: str,
    episode_id: str,
    material: Mapping[str, Any],
    message_factory: Callable[[int], str],
    state: dict[str, Any],
    run_dir: str,
    dry_run: bool,
) -> tuple[str, str, str]:
    slot_key = _message_slot_key(family, symbol, episode_id)
    active_messages = state.setdefault("active_messages", {})
    raw_existing = active_messages.get(slot_key)
    existing = dict(raw_existing) if isinstance(raw_existing, Mapping) else None
    material_hash = _hash(dict(material))

    if existing and existing.get("material_hash") == material_hash and not existing.get("closed", False):
        existing["last_seen_run"] = run_dir
        existing["missed_runs"] = 0
        existing["last_seen_at"] = datetime.now(UTC).isoformat()
        active_messages[slot_key] = existing
        return "DEDUPLICATED", "MATERIAL_UNCHANGED", slot_key

    revision = _int(existing.get("revision"), 0) + 1 if existing else 1
    message = message_factory(revision)
    if dry_run:
        return ("DRY_RUN_EDIT" if existing else "DRY_RUN_SEND"), "DRY_RUN", slot_key

    token, chat_id, thread_id = route_for_family(family)
    if not token or not chat_id or thread_id is None:
        return "ERROR", "ROUTE_NOT_CONFIGURED", slot_key

    now = datetime.now(UTC)
    if existing and existing.get("message_id"):
        min_interval = max(0, _int(os.environ.get("SCREENER_HM_EDIT_MIN_INTERVAL_SECONDS", "180"), 180))
        last_edit = _timestamp(existing.get("last_edited_at") or existing.get("first_sent_at"))
        if last_edit is not None and (now - last_edit).total_seconds() < min_interval:
            existing["pending_material"] = dict(material)
            existing["pending_material_hash"] = material_hash
            existing["pending_message"] = message
            existing["last_seen_run"] = run_dir
            existing["missed_runs"] = 0
            active_messages[slot_key] = existing
            return "DEBOUNCED", "EDIT_MIN_INTERVAL", slot_key

        ok, detail = edit_message_text(
            token,
            str(existing.get("chat_id") or chat_id),
            _int(existing.get("message_id")),
            message,
        )
        if ok:
            existing.update({
                "schema_version": SCHEMA_VERSION,
                "model": MODEL,
                "family": family,
                "kind": kind,
                "symbol": symbol,
                "episode_id": episode_id,
                "revision": revision,
                "material": dict(material),
                "material_hash": material_hash,
                "message_text": message,
                "last_edited_at": now.isoformat(),
                "last_seen_at": now.isoformat(),
                "last_seen_run": run_dir,
                "missed_runs": 0,
                "closed": False,
            })
            existing.pop("pending_material", None)
            existing.pop("pending_material_hash", None)
            existing.pop("pending_message", None)
            active_messages[slot_key] = existing
            _record_delivery_event(
                state,
                slot_key=slot_key,
                family=family,
                kind=kind,
                action="EDITED",
                material=material,
                message_id=_int(existing.get("message_id")),
                thread_id=_integer(existing.get("thread_id")),
            )
            return "EDITED", detail, slot_key

        if not _fallback_resend_allowed(detail):
            return "ERROR", detail, slot_key

        history = state.setdefault("message_history", [])
        archived = dict(existing)
        archived["archived_at"] = now.isoformat()
        archived["archive_reason"] = f"EDIT_FALLBACK:{detail}"
        history.append(archived)
        state["message_history"] = history[-1000:]

    ok, detail, message_id = send_message(token, chat_id, message, thread_id)
    if not ok or message_id is None:
        return "ERROR", detail, slot_key

    first_sent_at = existing.get("first_sent_at") if existing else None
    active_messages[slot_key] = {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "family": family,
        "kind": kind,
        "symbol": symbol,
        "episode_id": episode_id,
        "chat_id": chat_id,
        "thread_id": thread_id,
        "message_id": message_id,
        "revision": revision,
        "material": dict(material),
        "material_hash": material_hash,
        "message_text": message,
        "first_sent_at": first_sent_at or now.isoformat(),
        "last_edited_at": now.isoformat(),
        "last_seen_at": now.isoformat(),
        "last_seen_run": run_dir,
        "missed_runs": 0,
        "closed": False,
    }
    _record_delivery_event(
        state,
        slot_key=slot_key,
        family=family,
        kind=kind,
        action="SENT",
        material=material,
        message_id=message_id,
        thread_id=thread_id,
    )
    return "SENT", detail, slot_key


def _close_missing_messages(
    *,
    state: dict[str, Any],
    selected_slots: set[str],
    run_dir: str,
    dry_run: bool,
) -> list[dict[str, Any]]:
    outcomes: list[dict[str, Any]] = []
    threshold = max(1, _int(os.environ.get("SCREENER_HM_CLOSE_AFTER_MISSED_RUNS", "2"), 2))
    active_messages = state.setdefault("active_messages", {})
    for slot_key, raw in list(active_messages.items()):
        if not isinstance(raw, Mapping):
            continue
        active = dict(raw)
        family = str(active.get("family") or "")
        if family not in {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED"}:
            continue
        if active.get("closed", False) or slot_key in selected_slots:
            continue
        if str(active.get("last_seen_run") or "") == run_dir:
            continue
        missed = _int(active.get("missed_runs"), 0) + 1
        active["missed_runs"] = missed
        active["last_missed_run"] = run_dir
        active_messages[slot_key] = active
        if missed < threshold:
            continue

        revision = _int(active.get("revision"), 0) + 1
        message = format_closed_message(active, revision=revision, reason="Tidak lolos filter pada beberapa run terbaru")
        if dry_run:
            outcomes.append({"slot": slot_key, "action": "DRY_RUN_CLOSE"})
            continue
        token, chat_id, thread_id = route_for_family(family)
        if not token or not chat_id or not active.get("message_id"):
            outcomes.append({"slot": slot_key, "action": "ERROR", "detail": "CLOSE_ROUTE_OR_MESSAGE_MISSING"})
            continue
        ok, detail = edit_message_text(
            token,
            str(active.get("chat_id") or chat_id),
            _int(active.get("message_id")),
            message,
        )
        if not ok:
            outcomes.append({"slot": slot_key, "action": "ERROR", "detail": detail})
            continue
        active.update({
            "revision": revision,
            "message_text": message,
            "last_edited_at": datetime.now(UTC).isoformat(),
            "closed": True,
            "closed_at": datetime.now(UTC).isoformat(),
            "close_reason": "MISSED_FILTER_RUNS",
        })
        active_messages[slot_key] = active
        _record_delivery_event(
            state,
            slot_key=slot_key,
            family=family,
            kind=str(active.get("kind") or family),
            action="CLOSED",
            material={"status": "CLOSED", "missed_runs": missed},
            message_id=_int(active.get("message_id")),
            thread_id=_integer(active.get("thread_id") or thread_id),
        )
        outcomes.append({"slot": slot_key, "action": "CLOSED", "detail": detail})
    return outcomes


def process_cycle(
    *,
    shadow_root: Path,
    tracker_path: Optional[Path] = None,
    delivery_path: Optional[Path] = None,
    library_path: Optional[Path] = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    delivery_target = delivery_path or state_path()
    library_target = library_path or pattern_library_path()
    forward_path = tracker_path or shadow_root / "forward_high_mover_v3335.json"
    state = load_state(delivery_target)
    rows = read_forward_rows(forward_path)
    observations = canonical_observations(rows)
    run_dir, records = read_latest_completed_run(shadow_root)
    run_text = str(run_dir) if run_dir else ""
    previous_run = str(state.get("last_processed_run") or "")
    is_new_run = bool(run_text and run_text != previous_run)
    result: dict[str, Any] = {
        "model": MODEL,
        "enabled": _truthy("SCREENER_HM_TELEGRAM_ENABLED", True),
        "dry_run": dry_run,
        "run_dir": run_text or None,
        "forward_rows": len(rows),
        "symbols": len(observations),
        "early_candidates": 0,
        "smc_candidates": 0,
        "outcome_candidates": 0,
        "sent": 0,
        "edited": 0,
        "closed": 0,
        "delivered": 0,
        "deduplicated": 0,
        "debounced": 0,
        "active_message_count": len(state.get("active_messages", {})),
        "errors": [],
    }
    if not result["enabled"]:
        result["reason"] = "HM_TELEGRAM_DISABLED"
        return result
    if run_dir is None:
        result["errors"].append("NO_COMPLETED_RUN")
        return result

    def account(action: str, detail: str, family: str, symbol: str) -> None:
        if action in {"SENT", "DRY_RUN_SEND"}:
            result["sent"] += 1
            result["delivered"] += 1
        elif action in {"EDITED", "DRY_RUN_EDIT"}:
            result["edited"] += 1
            result["delivered"] += 1
        elif action == "DEDUPLICATED":
            result["deduplicated"] += 1
        elif action == "DEBOUNCED":
            result["debounced"] += 1
        elif action == "ERROR":
            result["errors"].append({"family": family, "symbol": symbol, "error": detail})

    top_early = max(1, _int(os.environ.get("SCREENER_HM_EARLY_TOP_N", "5"), 5))
    top_smc = max(1, _int(os.environ.get("SCREENER_HM_SMC_TOP_N", "3"), 3))
    early_rows: list[tuple[float, str, dict[str, Any], dict[str, Any], CandidateDecision]] = []
    smc_rows: list[tuple[float, str, dict[str, Any], dict[str, Any], CandidateDecision]] = []

    for symbol, observation in observations.items():
        record = records.get(symbol)
        if not record:
            continue
        episode_id = _episode_id(symbol, observation)
        episodes = state.setdefault("episodes", {})
        prior_episode = episodes.get(symbol) if isinstance(episodes.get(symbol), Mapping) else None
        same_observation = bool(
            prior_episode is not None
            and str(prior_episode.get("observation_id") or "")
            == str(observation.get("observation_id") or "")
        )
        if prior_episode is None or (str(prior_episode.get("episode_id")) != episode_id and not same_observation):
            if prior_episode is not None:
                state.setdefault("episode_history", []).append(dict(prior_episode))
                state["episode_history"] = state["episode_history"][-500:]
            episodes[symbol] = {
                "episode_id": episode_id,
                "symbol": symbol,
                "first_seen_at": observation.get("first_discovered_at") or observation.get("checkpoint_at"),
                "observation_id": observation.get("observation_id"),
                "early_sent": False,
                "smc_sent": False,
                "outcomes_sent": [],
            }
        early = assess_early_watch(observation, record)
        if early.eligible:
            early_rows.append((early.score, symbol, observation, record, early))
        smc = assess_smc_confirmed(observation, record, early_profile_score=early.score)
        if smc.eligible:
            smc_rows.append((smc.score, symbol, observation, record, smc))

    selected_early = sorted(early_rows, reverse=True)[:top_early]
    selected_smc = sorted(smc_rows, reverse=True)[:top_smc]
    selected_smc_symbols = {symbol for _score, symbol, _obs, _record, _decision in selected_smc}
    selected_slots: set[str] = set()

    for score, symbol, observation, record, decision in selected_early:
        result["early_candidates"] += 1
        episode = state["episodes"][symbol]
        episode_id = str(episode["episode_id"])
        material = _material_payload(
            "HM_EARLY_WATCH",
            observation,
            record,
            score,
            episode_id=episode_id,
        )
        slot_key = _message_slot_key("HM_EARLY_WATCH", symbol, episode_id)
        selected_slots.add(slot_key)
        action, detail, slot_key = _upsert_message(
            family="HM_EARLY_WATCH",
            kind="HM_EARLY_WATCH",
            symbol=symbol,
            episode_id=episode_id,
            material=material,
            message_factory=lambda revision, o=observation, r=record, d=decision, promoted=symbol in selected_smc_symbols: format_early_watch(
                o, r, d, revision=revision, promoted_to_smc=promoted
            ),
            state=state,
            run_dir=run_text,
            dry_run=dry_run,
        )
        account(action, detail, "HM_EARLY_WATCH", symbol)
        if action in {"SENT", "EDITED", "DRY_RUN_SEND", "DRY_RUN_EDIT"}:
            if not dry_run:
                episode["early_sent"] = True
                episode["early_message_slot"] = slot_key
                episode["early_last_action"] = action
                episode["early_last_update_at"] = datetime.now(UTC).isoformat()
                _append_jsonl(library_target, {
                    "schema_version": SCHEMA_VERSION,
                    "model": MODEL,
                    "event": "DISCOVERY_SNAPSHOT" if action == "SENT" else "EARLY_MESSAGE_UPDATE",
                    "episode_id": episode_id,
                    "captured_at": datetime.now(UTC).isoformat(),
                    "observation": dict(observation),
                    "record_snapshot": dict(record) if action == "SENT" else None,
                    "material": dict(material),
                    "decision": {
                        "score": decision.score,
                        "classification": decision.classification,
                        "reasons": list(decision.reasons),
                    },
                })

    for score, symbol, observation, record, decision in selected_smc:
        result["smc_candidates"] += 1
        episode = state["episodes"][symbol]
        episode_id = str(episode["episode_id"])
        material = _material_payload(
            "HM_SMC_CONFIRMED",
            observation,
            record,
            score,
            episode_id=episode_id,
        )
        slot_key = _message_slot_key("HM_SMC_CONFIRMED", symbol, episode_id)
        selected_slots.add(slot_key)
        action, detail, slot_key = _upsert_message(
            family="HM_SMC_CONFIRMED",
            kind="HM_SMC_CONFIRMED",
            symbol=symbol,
            episode_id=episode_id,
            material=material,
            message_factory=lambda revision, o=observation, r=record, d=decision: format_smc_confirmed(
                o, r, d, revision=revision
            ),
            state=state,
            run_dir=run_text,
            dry_run=dry_run,
        )
        account(action, detail, "HM_SMC_CONFIRMED", symbol)
        if action in {"SENT", "EDITED", "DRY_RUN_SEND", "DRY_RUN_EDIT"}:
            if not dry_run:
                episode["smc_sent"] = True
                episode["smc_message_slot"] = slot_key
                episode["smc_last_action"] = action
                episode["smc_last_update_at"] = datetime.now(UTC).isoformat()
                _append_jsonl(library_target, {
                    "schema_version": SCHEMA_VERSION,
                    "model": MODEL,
                    "event": "SMC_CONFIRMED_SNAPSHOT" if action == "SENT" else "SMC_MESSAGE_UPDATE",
                    "episode_id": episode_id,
                    "captured_at": datetime.now(UTC).isoformat(),
                    "observation": dict(observation),
                    "record_snapshot": dict(record) if action == "SENT" else None,
                    "material": dict(material),
                    "decision": {
                        "score": decision.score,
                        "classification": decision.classification,
                        "reasons": list(decision.reasons),
                    },
                })

    # One outcome message per coin and episode. +50% and +100% edit the same
    # +20% message instead of creating additional messages.
    for symbol, episode in list(state.get("episodes", {}).items()):
        if not isinstance(episode, Mapping) or not (episode.get("early_sent") or episode.get("smc_sent")):
            continue
        observation = observations.get(symbol)
        if not observation:
            continue
        max_return = _float(observation.get("max_forward_return_pct"))
        sent = {int(item) for item in episode.get("outcomes_sent", [])}
        reached = [milestone for milestone in MILESTONES if max_return + 1e-9 >= float(milestone)]
        newly_reached = [milestone for milestone in reached if milestone not in sent]
        if not newly_reached:
            continue
        milestone = max(reached)
        result["outcome_candidates"] += 1
        episode_id = str(episode.get("episode_id") or _episode_id(symbol, observation))
        material = {
            "kind": "HM_OUTCOME",
            "episode_id": episode_id,
            "symbol": symbol,
            "milestone": milestone,
            "max_return_bucket": milestone,
        }
        slot_key = _message_slot_key("HM_OUTCOME", symbol, episode_id)
        selected_slots.add(slot_key)
        action, detail, slot_key = _upsert_message(
            family="HM_OUTCOME",
            kind="HM_OUTCOME",
            symbol=symbol,
            episode_id=episode_id,
            material=material,
            message_factory=lambda revision, o=observation, m=milestone, e=episode: format_outcome(
                o, m, e, revision=revision
            ),
            state=state,
            run_dir=run_text,
            dry_run=dry_run,
        )
        account(action, detail, "HM_OUTCOME", symbol)
        if action in {"SENT", "EDITED", "DRY_RUN_SEND", "DRY_RUN_EDIT", "INTERNAL_ONLY"} and not dry_run:
            episode.setdefault("outcomes_sent", [])
            episode["outcomes_sent"] = sorted(set(int(item) for item in episode["outcomes_sent"]).union(reached))
            episode["outcome_message_slot"] = slot_key
            episode["outcome_last_action"] = action
            episode["outcome_last_update_at"] = datetime.now(UTC).isoformat()
            _append_jsonl(library_target, {
                "schema_version": SCHEMA_VERSION,
                "model": MODEL,
                "event": "OUTCOME_INTERNAL_UPDATE",
                "episode_id": episode_id,
                "captured_at": datetime.now(UTC).isoformat(),
                "milestones_reached": reached,
                "highest_milestone_pct": milestone,
                "observation": dict(observation),
            })

    if is_new_run:
        close_results = _close_missing_messages(
            state=state,
            selected_slots=selected_slots,
            run_dir=run_text,
            dry_run=dry_run,
        )
        for item in close_results:
            action = item.get("action")
            if action in {"CLOSED", "DRY_RUN_CLOSE"}:
                result["closed"] += 1
                result["delivered"] += 1
            elif action == "ERROR":
                result["errors"].append({"family": "MESSAGE_CLOSE", **item})

    state["last_processed_run"] = run_text
    state["last_cycle_at"] = datetime.now(UTC).isoformat()
    result["active_message_count"] = len(state.get("active_messages", {}))
    state["last_cycle_summary"] = dict(result)
    if not dry_run:
        save_state(state, delivery_target)
    return result


def send_system_test() -> dict[str, Any]:
    token, chat, thread = route_for_family("SYSTEM")
    if not token or not chat or thread is None:
        return {"ok": False, "detail": "SYSTEM_ROUTE_NOT_CONFIGURED"}
    ok, detail = send_text(
        token, chat,
        "\n".join([
            "⚙️ SYSTEM",
            "High-Mover Telegram Sidecar V2 aktif: satu pesan per coin/topic/episode.",
            "Trading topics: HM EARLY WATCH / HM SMC CONFIRMED / HM OUTCOME.",
            "Core v3.3.35 dan executor tidak diubah.",
        ]),
        thread,
    )
    return {"ok": ok, "detail": detail, "message_thread_id": thread}


__all__ = [
    "CandidateDecision",
    "EVENT_FAMILIES",
    "MODEL",
    "assess_early_watch",
    "assess_smc_confirmed",
    "canonical_observations",
    "classify_mover",
    "edit_forum_topic",
    "edit_message_text",
    "format_early_watch",
    "format_outcome",
    "format_smc_confirmed",
    "load_env_file",
    "load_state",
    "pattern_library_path",
    "process_cycle",
    "read_forward_rows",
    "read_latest_completed_run",
    "rename_topics",
    "route_for_family",
    "save_state",
    "send_message",
    "send_system_test",
    "send_text",
    "state_path",
]

# === HM_TELEGRAM_SIMPLE_READY_ONLY_V3_BEGIN ===
# Sidecar-only semantic contract:
# - HM EARLY WATCH = every eligible pre-READY high-mover candidate, simple UI.
# - HM SMC CONFIRMED = core READY_SIGNAL only, with complete execution geometry.
# - SYSTEM = operational/system routing only.
# - HM outcomes remain research state/library only; no fourth Telegram topic.
# This block must not create READY or modify scanner/lifecycle/executor decisions.

MODEL = "HIGH_MOVER_TELEGRAM_SIMPLE_READY_ONLY_V3"
SCHEMA_VERSION = "3.0.0"
EVENT_FAMILIES = {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED", "SYSTEM"}


def _hm_v3_immutable_profile_score(observation: Mapping[str, Any]) -> tuple[float, tuple[str, ...]]:
    """Score only point-in-time discovery fields; never future outcome fields.

    first_4pct_at/max_forward_return_pct are deliberately excluded so a coin
    does not lose its discovery quality merely because it later expands.
    """
    reasons: list[str] = []
    change24 = _float(observation.get("checkpoint_change_24h_pct"))
    quote_volume = _float(observation.get("checkpoint_quote_volume_usdt"))
    rotation = _leader_rotation({}, observation)
    sources = _source_names(rotation)

    score = 0.0
    if -15.0 <= change24 <= 8.0:
        score += 18.0
        reasons.append("PRE_PUMP_CHANGE_PROFILE")
    elif change24 <= 20.0:
        score += 10.0
        reasons.append("EARLY_CONTINUATION_PROFILE")

    if quote_volume >= 1_000_000:
        score += 12.0
        reasons.append("QUOTE_VOLUME_GE_1M")
    elif quote_volume >= 100_000:
        score += 8.0
        reasons.append("QUOTE_VOLUME_GE_100K")
    elif quote_volume >= 30_000:
        score += 4.0
        reasons.append("QUOTE_VOLUME_GE_30K")

    preferred_sources = {"SCAN_ACCELERATION", "EARLY_MOMENTUM", "VOLUME_ROTATION", "TOP_GAINER"}
    source_hits = len(preferred_sources.intersection(sources))
    score += min(24.0, source_hits * 8.0)
    if source_hits:
        reasons.append("LEADER_ROTATION_SOURCE")

    leader_score = _float(rotation.get("leader_score"))
    score += min(18.0, max(0.0, leader_score) / 5.0)
    persistence = rotation.get("persistence") if isinstance(rotation.get("persistence"), Mapping) else {}
    if _int(persistence.get("consecutive_scans")) >= 2:
        score += 6.0
        reasons.append("PERSISTENCE_CONFIRMED")
    if _float(persistence.get("change_acceleration_pp")) > 0:
        score += 5.0
        reasons.append("RANK_OR_CHANGE_ACCELERATION")
    if bool(observation.get("gainer_diagnostic_member")):
        score += 5.0
        reasons.append("GAINER_DIAGNOSTIC_MEMBER")
    return round(max(0.0, min(100.0, score)), 3), tuple(reasons)


def assess_early_watch(observation: Mapping[str, Any], record: Mapping[str, Any]) -> CandidateDecision:
    if not observation.get("first_discovered_at"):
        return CandidateDecision(False, 0.0, "NOT_DISCOVERED", ("NO_DISCOVERY_TIMESTAMP",))

    change24 = _float(observation.get("checkpoint_change_24h_pct"))
    min_change = _float(os.environ.get("SCREENER_HM_EARLY_MIN_CHANGE_24H_PCT", "-15"), -15.0)
    max_change = _float(os.environ.get("SCREENER_HM_EARLY_MAX_CHANGE_24H_PCT", "20"), 20.0)
    score, score_reasons = _hm_v3_immutable_profile_score(observation)
    if not (min_change <= change24 <= max_change):
        return CandidateDecision(False, score, classify_mover(change24), ("CHANGE_24H_OUTSIDE_EARLY_RANGE",))

    quote_volume = _float(observation.get("checkpoint_quote_volume_usdt"))
    min_volume = _float(os.environ.get("SCREENER_HM_EARLY_MIN_QUOTE_VOLUME_USDT", "30000"), 30000.0)
    if quote_volume < min_volume:
        return CandidateDecision(False, score, classify_mover(change24), ("QUOTE_VOLUME_BELOW_HM_MIN",))

    blockers = _hard_blockers(record, observation)
    fatal_tokens = (
        "NON_EXECUTABLE_MARKET", "STALE_MARKET", "ZERO_LIVE_BOOK",
        "MARKET_NOT_TRADING", "INVALID_SYMBOL", "FINAL_READY_INVARIANT_FAILED",
        "SEVERE_CHASE", "PRE_PUMP_CHASE_TOO_FAR", "ABS_CHANGE_24H_ABOVE_60",
    )
    fatal = sorted(item for item in blockers if any(token in item for token in fatal_tokens))
    if fatal:
        return CandidateDecision(False, score, classify_mover(change24), tuple(fatal))

    threshold = _float(os.environ.get("SCREENER_HM_EARLY_MIN_SCORE", "55"), 55.0)
    reasons = list(score_reasons)
    if observation.get("first_4pct_at") is not None or _float(observation.get("max_forward_return_pct")) + 1e-9 >= 4.0:
        reasons.append("MOVE_EXPANDED_PROFILE_PRESERVED")
    status = str(record.get("status") or "").upper()
    if status == "WAIT_TRIGGER":
        reasons.append("WAITING_FINAL_TRIGGER")
    if status == "READY_SIGNAL":
        reasons.append("PROMOTED_TO_READY")
    return CandidateDecision(score >= threshold, score, classify_mover(change24), tuple(reasons))


def _hm_v3_target_prices(signal: Mapping[str, Any]) -> list[float]:
    prices: list[float] = []
    raw = signal.get("targets")
    if isinstance(raw, list):
        for item in raw:
            value = item.get("price") if isinstance(item, Mapping) else item
            price = _float(value)
            if price > 0:
                prices.append(price)
    if not prices:
        tp1 = _float(signal.get("tp1"))
        if tp1 > 0:
            prices.append(tp1)
    return prices[:10]


def _hm_v3_ready_contract(record: Mapping[str, Any]) -> tuple[bool, tuple[str, ...], dict[str, Any]]:
    reasons: list[str] = []
    if str(record.get("status") or "").upper() != "READY_SIGNAL":
        return False, ("CORE_READY_SIGNAL_REQUIRED",), {}
    signal = record.get("canonical_signal") if isinstance(record.get("canonical_signal"), Mapping) else {}
    if not signal:
        return False, ("CANONICAL_SIGNAL_MISSING",), {}

    zone = signal.get("entry_zone")
    if not isinstance(zone, (list, tuple)) or len(zone) < 2:
        reasons.append("ENTRY_ZONE_MISSING")
        entry_low = entry_high = 0.0
    else:
        entry_low, entry_high = _float(zone[0]), _float(zone[1])
        if entry_low <= 0 or entry_high <= 0 or entry_high < entry_low:
            reasons.append("ENTRY_ZONE_INVALID")

    invalid = _float(signal.get("invalid_below"))
    if invalid <= 0:
        reasons.append("INVALIDATION_MISSING")
    elif entry_low > 0 and invalid >= entry_low:
        reasons.append("INVALIDATION_NOT_BELOW_ENTRY")

    targets = _hm_v3_target_prices(signal)
    if not targets:
        reasons.append("TARGETS_MISSING")
    elif entry_high > 0 and targets[0] <= entry_high:
        reasons.append("TP1_NOT_ABOVE_ENTRY")

    trigger_closed_at = signal.get("trigger_closed_at") or signal.get("trigger_time")
    if not trigger_closed_at:
        reasons.append("CLOSED_TRIGGER_MISSING")

    midpoint = (entry_low + entry_high) / 2.0 if entry_low > 0 and entry_high > 0 else 0.0
    risk = midpoint - invalid if midpoint > 0 and invalid > 0 else 0.0
    rr = _float(signal.get("planned_rr", signal.get("rr", 0.0)))
    if rr <= 0 and risk > 0 and targets:
        rr = (targets[0] - midpoint) / risk
    if rr <= 0:
        reasons.append("RR_INVALID")

    geometry = {
        "signal": dict(signal),
        "entry_low": entry_low,
        "entry_high": entry_high,
        "entry_mid": midpoint,
        "invalid": invalid,
        "targets": targets,
        "rr": rr,
        "risk_pct": ((midpoint - invalid) / midpoint * 100.0) if midpoint > 0 and invalid > 0 else None,
    }
    return not reasons, tuple(reasons), geometry


def assess_smc_confirmed(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    *,
    early_profile_score: float,
) -> CandidateDecision:
    ok, reasons, _geometry = _hm_v3_ready_contract(record)
    if not ok:
        return CandidateDecision(False, early_profile_score, "READY_NOT_EXECUTABLE", reasons)
    score = round(max(0.0, min(100.0, early_profile_score)), 3)
    return CandidateDecision(True, score, "HM_READY_EXECUTABLE", ("CORE_READY_EXECUTION_CONTRACT_VALID",))


def _hm_v3_watch_label(record: Mapping[str, Any], promoted: bool) -> str:
    if promoted or str(record.get("status") or "").upper() == "READY_SIGNAL":
        return "✅ READY — detail ada di HM SMC CONFIRMED"
    status = str(record.get("status") or "").upper()
    if status == "WAIT_TRIGGER":
        return "🔵 MENUNGGU TRIGGER"
    if status in {"ARMED", "PRE_PUMP_ARMED", "WAIT_RETEST", "WAIT_RESISTANCE_BREAK_RETEST", "WAIT_ROOM_REVALIDATION"}:
        return "🟠 MULAI MATANG"
    return "🟡 DIPANTAU"


def _hm_v3_blocker_text(blocker: Any) -> str:
    raw = str(blocker or "").upper()
    mapping = {
        "NEAREST_RESISTANCE_ROOM_BELOW_MIN": "Room menuju resistance belum cukup",
        "CLOSED_QUOTE_VOLUME_BELOW_ADMISSION": "Volume belum memenuhi minimum",
        "SEVERE_CHASE": "Harga sudah terlalu jauh dari area ideal",
        "PRE_PUMP_CHASE_TOO_FAR": "Harga sudah terlalu jauh dari trigger",
        "WAIT_RESISTANCE_BREAK_RETEST": "Menunggu breakout dan retest",
        "ROLE_REVERSAL_SUPPORT_NOT_MATURE": "Support baru belum matang",
        "EMA13_NOT_RISING": "Momentum EMA13 belum menguat",
        "CVD_BEARISH_DIVERGENCE": "Tekanan beli belum cukup mendukung",
        "STALE_MARKET_DATA": "Data market belum fresh",
    }
    return mapping.get(raw, str(blocker or ""))


def format_early_watch(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
    promoted_to_smc: bool = False,
) -> str:
    smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    structure = _int(smc.get("structure_score", smc.get("score", 0)))
    execution = _int(smc.get("execution_readiness_score", smc.get("score", 0)))
    if structure >= 4 and execution >= 4:
        structure_text = "KUAT"
    elif structure >= 3 or execution >= 3:
        structure_text = "MENGUAT"
    else:
        structure_text = "BELUM MATANG"
    room = sr.get("nearest_resistance_room_pct")
    support = bool(sr.get("support_maturity_gate_pass", False))
    blocker = _primary_blocker(record, observation)
    lines = [
        f"🚀 HM EARLY WATCH — UPDATE #{revision}",
        "",
        _display_symbol(observation.get("symbol")),
        f"Status: {_hm_v3_watch_label(record, promoted_to_smc)}",
        f"Harga deteksi: {_number(observation.get('checkpoint_price'))}",
        f"Harga sekarang: {_number(observation.get('last_price'))}",
        f"Move saat ini: {_pct(observation.get('last_forward_return_pct'))}",
        f"HM score awal: {decision.score:.1f}/100",
        f"Struktur: {structure_text}",
        f"Room: {_pct(room)}" if room is not None else "Room: belum tersedia",
        f"Support: {'VALID' if support else 'BELUM VALID'}",
    ]
    if blocker:
        lines.append(f"Catatan: {_hm_v3_blocker_text(blocker)}")
    lines.extend([
        "",
        "Signal entry: BELUM" if not promoted_to_smc else "Signal entry: READY — lihat HM SMC CONFIRMED",
        f"Update: {_display_time(observation.get('last_observed_at'))}",
    ])
    return "\n".join(lines)


def format_smc_confirmed(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
) -> str:
    ok, reasons, geometry = _hm_v3_ready_contract(record)
    signal = geometry.get("signal", {})
    if not ok:
        return "\n".join([
            f"🔥 HM SMC CONFIRMED — UPDATE #{revision}",
            "",
            _display_symbol(observation.get("symbol")),
            "Status: DITAHAN — detail eksekusi belum lengkap",
            f"Alasan: {', '.join(reasons)}",
        ])

    targets = geometry["targets"]
    entry_mid = geometry["entry_mid"]
    signal_id = signal.get("signal_id") or record.get("signal_id") or record.get("plan_generation_id") or "-"
    setup = signal.get("setup") or signal.get("lane") or record.get("best_mode") or record.get("watch_lane") or "SPOT_LONG"
    lines = [
        f"🔥 HM SMC CONFIRMED #{signal_id} — UPDATE #{revision}",
        "",
        _display_symbol(observation.get("symbol")),
        "LONG — SPOT",
        "",
        f"Setup: {setup}",
        f"Entry: {_number(geometry['entry_low'])} – {_number(geometry['entry_high'])}",
        f"Invalid / SL: {_number(geometry['invalid'])}",
    ]
    for index, price in enumerate(targets[:5], start=1):
        pct = ((price / entry_mid) - 1.0) * 100.0 if entry_mid > 0 else 0.0
        lines.append(f"TP{index}: {_number(price)} ({pct:+.2f}%)")
    if len(targets) > 5:
        lines.append(f"Extended targets: TP6–TP{len(targets)} tersedia")
    lines.extend([
        "",
        f"Risk: {geometry['risk_pct']:.2f}%" if geometry.get("risk_pct") is not None else "Risk: -",
        f"R:R TP1: 1:{geometry['rr']:.2f}",
        f"Trigger TF: {signal.get('trigger_tf') or (record.get('revalidation') or {}).get('trigger_timeframe') or '-'}",
        f"Trigger: {signal.get('trigger_source') or (record.get('revalidation') or {}).get('trigger_source') or '-'}",
        f"Trigger closed: {signal.get('trigger_closed_at') or signal.get('trigger_time') or '-'}",
        "",
        "Status: ✅ READY",
        "Mode: PAPER TRADE",
        f"Update: {_display_time(observation.get('last_observed_at'))}",
    ])
    return "\n".join(lines)


_HM_V3_ORIGINAL_UPSERT_MESSAGE = _upsert_message


def _upsert_message(*, family: str, kind: str, symbol: str, episode_id: str,
                    material: Mapping[str, Any], message_factory: Callable[[int], str],
                    state: dict[str, Any], run_dir: str, dry_run: bool) -> tuple[str, str, str]:
    if family == "HM_OUTCOME":
        # Keep outcome milestone bookkeeping/pattern-library writes but never
        # consume a Telegram topic. SYSTEM remains operational-only.
        return "INTERNAL_ONLY", "OUTCOME_RECORDED_INTERNAL", _message_slot_key(family, symbol, episode_id)
    return _HM_V3_ORIGINAL_UPSERT_MESSAGE(
        family=family,
        kind=kind,
        symbol=symbol,
        episode_id=episode_id,
        material=material,
        message_factory=message_factory,
        state=state,
        run_dir=run_dir,
        dry_run=dry_run,
    )


def rename_topics() -> dict[str, Any]:
    names = {
        "HM_EARLY_WATCH": "🚀 HM EARLY WATCH",
        "HM_SMC_CONFIRMED": "🔥 HM SMC CONFIRMED",
        "SYSTEM": "⚙️ SYSTEM",
    }
    result: dict[str, Any] = {"attempted": 0, "renamed": 0, "errors": []}
    for family, name in names.items():
        token, chat, thread = route_for_family(family)
        if not token or not chat or thread is None:
            result["errors"].append({"family": family, "error": "ROUTE_NOT_CONFIGURED"})
            continue
        result["attempted"] += 1
        ok, detail = edit_forum_topic(token, chat, thread, name)
        if ok:
            result["renamed"] += 1
        else:
            result["errors"].append({"family": family, "error": detail})
    return result


_HM_V3_ORIGINAL_PROCESS_CYCLE = process_cycle


def process_cycle(*, shadow_root: Path, tracker_path: Optional[Path] = None,
                  delivery_path: Optional[Path] = None, library_path: Optional[Path] = None,
                  dry_run: bool = False) -> dict[str, Any]:
    result = _HM_V3_ORIGINAL_PROCESS_CYCLE(
        shadow_root=shadow_root,
        tracker_path=tracker_path,
        delivery_path=delivery_path,
        library_path=library_path,
        dry_run=dry_run,
    )
    _run, records = read_latest_completed_run(shadow_root)
    status_counts: dict[str, int] = {}
    ready_valid = 0
    ready_invalid = 0
    ready_invalid_reasons: dict[str, int] = {}
    for record in records.values():
        status = str(record.get("status") or "DISCOVERY").upper()
        status_counts[status] = status_counts.get(status, 0) + 1
        if status == "READY_SIGNAL":
            ok, reasons, _geometry = _hm_v3_ready_contract(record)
            if ok:
                ready_valid += 1
            else:
                ready_invalid += 1
                for reason in reasons:
                    ready_invalid_reasons[reason] = ready_invalid_reasons.get(reason, 0) + 1
    result["telegram_contract"] = "EARLY_PRE_READY__SMC_READY_ONLY__SYSTEM"
    result["telegram_topics"] = ["HM_EARLY_WATCH", "HM_SMC_CONFIRMED", "SYSTEM"]
    result["status_counts"] = status_counts
    result["wait_trigger_count"] = status_counts.get("WAIT_TRIGGER", 0)
    result["core_ready_count"] = status_counts.get("READY_SIGNAL", 0)
    result["ready_execution_contract_valid"] = ready_valid
    result["ready_execution_contract_invalid"] = ready_invalid
    result["ready_execution_contract_invalid_reasons"] = ready_invalid_reasons
    result["outcome_telegram_enabled"] = False

    # Persist point-in-time HM score once per episode and persist the enriched
    # cycle summary. The score excludes future outcome fields, so +4/+20 does
    # not rewrite discovery quality.
    if not dry_run:
        delivery_target = delivery_path or state_path()
        forward_path = tracker_path or shadow_root / "forward_high_mover_v3335.json"
        state = load_state(delivery_target)
        observations = canonical_observations(read_forward_rows(forward_path))
        frozen_count = 0
        for symbol, episode in list(state.get("episodes", {}).items()):
            if not isinstance(episode, Mapping):
                continue
            obs = observations.get(symbol)
            if not obs:
                continue
            if episode.get("early_profile_score") is None:
                frozen_score, frozen_reasons = _hm_v3_immutable_profile_score(obs)
                episode["early_profile_score"] = frozen_score
                episode["early_profile_score_reasons"] = list(frozen_reasons)
                episode["early_profile_score_frozen_at"] = datetime.now(UTC).isoformat()
            frozen_count += 1
        result["immutable_early_score_episode_count"] = frozen_count
        state["last_cycle_summary"] = dict(result)
        save_state(state, delivery_target)
    return result


def send_system_test() -> dict[str, Any]:
    token, chat, thread = route_for_family("SYSTEM")
    if not token or not chat or thread is None:
        return {"ok": False, "detail": "SYSTEM_ROUTE_NOT_CONFIGURED"}
    ok, detail = send_text(
        token, chat,
        "\n".join([
            "⚙️ SYSTEM",
            "High-Mover Telegram V3 aktif.",
            "HM EARLY WATCH = pantau / belum entry.",
            "HM SMC CONFIRMED = core READY + detail eksekusi lengkap.",
            "Outcome disimpan internal; tidak memakai topic Telegram terpisah.",
            "Core v3.3.35 dan executor tidak diubah.",
        ]),
        thread,
    )
    return {"ok": ok, "detail": detail, "message_thread_id": thread}

# === HM_TELEGRAM_SIMPLE_READY_ONLY_V3_END ===

# === HM_TELEGRAM_INDONESIAN_SIMPLE_PRESENTATION_V4_BEGIN ===
# Presentation-only contract. Internal family names and all core READY logic
# remain unchanged. Detailed research/diagnostic data stays in state/audits.
HM_TELEGRAM_PRESENTATION_VERSION = "HM_TELEGRAM_INDONESIAN_SIMPLE_V4"
MODEL = "HIGH_MOVER_TELEGRAM_SIMPLE_READY_ONLY_V4"

_HM_V4_ORIGINAL_MATERIAL_PAYLOAD = _material_payload


def _material_payload(
    kind: str,
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    score: float,
    *,
    episode_id: Optional[str] = None,
    milestone: Optional[int] = None,
) -> dict[str, Any]:
    material = _HM_V4_ORIGINAL_MATERIAL_PAYLOAD(
        kind,
        observation,
        record,
        score,
        episode_id=episode_id,
        milestone=milestone,
    )
    if kind in {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED"}:
        # This is intentionally part of material identity. A presentation
        # upgrade must edit an existing canonical Telegram message once even
        # when market fields are otherwise unchanged.
        material["presentation_version"] = HM_TELEGRAM_PRESENTATION_VERSION
    return material


def _hm_v4_watch_label(record: Mapping[str, Any], promoted: bool) -> str:
    status = str(record.get("status") or "").upper()
    if promoted or status == "READY_SIGNAL":
        return "✅ READY"
    if status == "WAIT_TRIGGER":
        return "🔵 MENUNGGU TRIGGER"
    if status in {
        "ARMED", "PRE_PUMP_ARMED", "WAIT_RETEST",
        "WAIT_RESISTANCE_BREAK_RETEST", "WAIT_ROOM_REVALIDATION",
        "PRE_PUMP_WATCH", "WATCH_SETUP", "READY_CANDIDATE",
    }:
        return "🟠 MENUNGGU KONFIRMASI"
    return "🟡 DIPANTAU"


def _hm_v4_structure_text(record: Mapping[str, Any]) -> str:
    smc = record.get("smc_confluence") if isinstance(record.get("smc_confluence"), Mapping) else {}
    structure = _int(smc.get("structure_score", smc.get("score", 0)))
    execution = _int(smc.get("execution_readiness_score", smc.get("score", 0)))
    if structure >= 4 and execution >= 4:
        return "KUAT"
    if structure >= 3 or execution >= 3:
        return "MENGUAT"
    return "BELUM MATANG"


def format_early_watch(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
    promoted_to_smc: bool = False,
) -> str:
    # revision remains internal in delivery state; it is intentionally hidden
    # from the user-facing compact message.
    del revision
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    room = sr.get("nearest_resistance_room_pct")
    support = bool(sr.get("support_maturity_gate_pass", False))
    promoted = bool(promoted_to_smc or str(record.get("status") or "").upper() == "READY_SIGNAL")
    signal_entry = "SIAP — lihat 🔥 SIAP ENTRY" if promoted else "BELUM"
    return "\n".join([
        "🚀 PEMANTAUAN AWAL",
        "",
        _display_symbol(observation.get("symbol")),
        f"Status: {_hm_v4_watch_label(record, promoted)}",
        "",
        f"Harga deteksi : {_number(observation.get('checkpoint_price'))}",
        f"Harga sekarang: {_number(observation.get('last_price'))}",
        f"Move saat ini : {_pct(observation.get('last_forward_return_pct'))}",
        f"HM score awal : {decision.score:.1f}/100",
        f"Struktur      : {_hm_v4_structure_text(record)}",
        f"Room          : {_pct(room) if room is not None else 'BELUM TERSEDIA'}",
        f"Support       : {'VALID' if support else 'BELUM VALID'}",
        "",
        f"Signal entry: {signal_entry}",
    ])


def format_smc_confirmed(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
) -> str:
    # Eligibility is decided by assess_smc_confirmed/_hm_v3_ready_contract.
    # This formatter stays fail-closed when called directly with bad geometry.
    del decision, revision
    ok, reasons, geometry = _hm_v3_ready_contract(record)
    signal = geometry.get("signal", {}) if isinstance(geometry, Mapping) else {}
    if not ok:
        return "\n".join([
            "🔥 SIAP ENTRY — DITAHAN",
            "",
            _display_symbol(observation.get("symbol")),
            "Status: detail eksekusi belum lengkap",
            f"Alasan internal: {', '.join(reasons)}",
        ])

    targets = list(geometry.get("targets") or [])[:10]
    signal_id = signal.get("signal_id") or record.get("signal_id") or record.get("plan_generation_id") or "-"
    risk_pct = _float(signal.get("risk_pct"), -1.0)
    if risk_pct < 0:
        fallback_risk = geometry.get("risk_pct")
        risk_pct = _float(fallback_risk, -1.0) if fallback_risk is not None else -1.0
    rr = _float(signal.get("planned_rr", signal.get("rr", geometry.get("rr", 0.0))))
    trigger_tf = (
        signal.get("trigger_timeframe")
        or signal.get("trigger_tf")
        or (record.get("revalidation") or {}).get("trigger_timeframe")
        or "-"
    )
    trigger_source = (
        signal.get("trigger_source")
        or (record.get("revalidation") or {}).get("trigger_source")
        or "-"
    )
    trigger_closed = signal.get("trigger_closed_at") or signal.get("trigger_time") or "-"

    lines = [
        f"🔥 SIAP ENTRY #{signal_id}",
        "",
        _display_symbol(observation.get("symbol")),
        "LONG — SPOT",
        "",
        f"Entry: {_number(geometry['entry_low'])} – {_number(geometry['entry_high'])}",
        f"Invalid / SL: {_number(geometry['invalid'])}",
        "",
    ]
    for index, price in enumerate(targets[:5], start=1):
        lines.append(f"TP{index}: {_number(price)}")
    if len(targets) > 5:
        if len(targets) == 6:
            lines.append("Extended targets: TP6 tersedia")
        else:
            lines.append(f"Extended targets: TP6–TP{len(targets)} tersedia")
    lines.extend([
        "",
        f"Risk: {risk_pct:.2f}%" if risk_pct >= 0 else "Risk: -",
        f"R:R TP1: 1:{rr:.2f}" if rr > 0 else "R:R TP1: -",
        "",
        f"Trigger TF: {trigger_tf}",
        f"Trigger: {trigger_source}",
        f"Trigger closed: {trigger_closed}",
        "",
        "Status: ✅ READY",
        "Mode: PAPER TRADE",
    ])
    return "\n".join(lines)


def rename_topics() -> dict[str, Any]:
    names = {
        "HM_EARLY_WATCH": "🚀 PEMANTAUAN AWAL",
        "HM_SMC_CONFIRMED": "🔥 SIAP ENTRY",
        "SYSTEM": "⚙️ SISTEM",
    }
    result: dict[str, Any] = {"attempted": 0, "renamed": 0, "errors": []}
    for family, name in names.items():
        token, chat, thread = route_for_family(family)
        if not token or not chat or thread is None:
            result["errors"].append({"family": family, "error": "ROUTE_NOT_CONFIGURED"})
            continue
        result["attempted"] += 1
        ok, detail = edit_forum_topic(token, chat, thread, name)
        if ok:
            result["renamed"] += 1
        else:
            result["errors"].append({"family": family, "error": detail})
    return result


_HM_V4_ORIGINAL_PROCESS_CYCLE = process_cycle


def process_cycle(
    *,
    shadow_root: Path,
    tracker_path: Optional[Path] = None,
    delivery_path: Optional[Path] = None,
    library_path: Optional[Path] = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    result = _HM_V4_ORIGINAL_PROCESS_CYCLE(
        shadow_root=shadow_root,
        tracker_path=tracker_path,
        delivery_path=delivery_path,
        library_path=library_path,
        dry_run=dry_run,
    )
    result["presentation_contract"] = "INDONESIAN_SIMPLE_V4"
    result["presentation_version"] = HM_TELEGRAM_PRESENTATION_VERSION
    result["telegram_topic_labels"] = ["PEMANTAUAN AWAL", "SIAP ENTRY", "SISTEM"]
    result["ready_candidates"] = _int(result.get("smc_candidates"), 0)
    result["active_message_refresh_policy"] = "PRESENTATION_VERSION_IN_MATERIAL_HASH"
    if not dry_run:
        delivery_target = delivery_path or state_path()
        state = load_state(delivery_target)
        state["last_cycle_summary"] = dict(result)
        state["presentation_version"] = HM_TELEGRAM_PRESENTATION_VERSION
        save_state(state, delivery_target)
    return result


def send_system_test() -> dict[str, Any]:
    token, chat, thread = route_for_family("SYSTEM")
    if not token or not chat or thread is None:
        return {"ok": False, "detail": "SYSTEM_ROUTE_NOT_CONFIGURED"}
    ok, detail = send_text(
        token,
        chat,
        "\n".join([
            "⚙️ SISTEM",
            "HM Telegram presentation V4 aktif.",
            "PEMANTAUAN AWAL = kandidat sebelum READY.",
            "SIAP ENTRY = hanya core READY_SIGNAL dengan detail eksekusi lengkap.",
            "Detail teknis tetap tersedia di state/audit; pesan trading dibuat ringkas.",
        ]),
        thread,
    )
    return {"ok": ok, "detail": detail, "message_thread_id": thread}

# === HM_TELEGRAM_INDONESIAN_SIMPLE_PRESENTATION_V4_END ===

# === HM_TELEGRAM_STRICT_SIMPLE_PRESENTATION_V5_BEGIN ===
# Strict presentation firewall:
# - every pre-READY user message is compact Indonesian PEMANTAUAN AWAL;
# - legacy verbose continuation/watch text is normalized before Telegram API;
# - SIAP ENTRY remains core READY_SIGNAL only;
# - detailed diagnostics remain in state/log/audit, never user trading topic.
# Keep the V4 presentation_version/material identity unchanged.  V5 is an
# additive outbound firewall, not a new canonical presentation generation.
HM_TELEGRAM_STRICT_FIREWALL_VERSION = "HM_TELEGRAM_STRICT_SIMPLE_V5_R1"

# Local import is intentional: the hotfix block may be appended to a module
# that did not previously import re.
import re as _hm_v5_re


def _hm_v5_watch_label(record: Mapping[str, Any], promoted: bool = False) -> str:
    status = str(record.get("status") or "").upper()
    if promoted or status == "READY_SIGNAL":
        return "✅ READY"
    if status == "WAIT_TRIGGER":
        return "🔵 MENUNGGU TRIGGER"
    if status in {
        "ARMED", "PRE_PUMP_ARMED", "WAIT_RETEST",
        "WAIT_RESISTANCE_BREAK_RETEST", "WAIT_ROOM_REVALIDATION",
        "PRE_PUMP_WATCH", "WATCH_SETUP", "READY_CANDIDATE",
    }:
        return "🟠 MENUNGGU KONFIRMASI"
    return "🟡 DIPANTAU"


def format_early_watch(
    observation: Mapping[str, Any],
    record: Mapping[str, Any],
    decision: CandidateDecision,
    *,
    revision: int = 1,
    promoted_to_smc: bool = False,
) -> str:
    del revision
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    room = sr.get("nearest_resistance_room_pct")
    support = bool(sr.get("support_maturity_gate_pass", False))
    promoted = bool(promoted_to_smc or str(record.get("status") or "").upper() == "READY_SIGNAL")
    return "\n".join([
        "🚀 PEMANTAUAN AWAL",
        "",
        _display_symbol(observation.get("symbol")),
        f"Status: {_hm_v5_watch_label(record, promoted)}",
        "",
        f"Harga deteksi : {_number(observation.get('checkpoint_price'))}",
        f"Harga sekarang: {_number(observation.get('last_price'))}",
        f"Move saat ini : {_pct(observation.get('last_forward_return_pct'))}",
        f"HM score awal : {decision.score:.1f}/100",
        f"Struktur      : {_hm_v4_structure_text(record)}",
        f"Room          : {_pct(room) if room is not None else 'BELUM TERSEDIA'}",
        f"Support       : {'VALID' if support else 'BELUM VALID'}",
        "",
        "Signal entry: SIAP — lihat 🔥 SIAP ENTRY" if promoted else "Signal entry: BELUM",
    ])


_HM_V5_LEGACY_MARKERS = (
    "HM CONTINUATION",
    "HM EARLY WATCH — UPDATE",
    "HM EARLY WATCH - UPDATE",
    "HIGH MOVER EARLY WATCH",
    "TRACK / WATCH ONLY",
    "CONTINUATION_ARMED",
)


def _hm_v5_is_legacy_early_text(text: Any) -> bool:
    value = str(text or "")
    if value.startswith("🚀 PEMANTAUAN AWAL"):
        return False
    upper = value.upper()
    return any(marker.upper() in upper for marker in _HM_V5_LEGACY_MARKERS)


def _hm_v5_line_value(text: str, labels: tuple[str, ...]) -> Optional[str]:
    for label in labels:
        pattern = _hm_v5_re.compile(
            rf"(?im)^\s*{_hm_v5_re.escape(label)}\s*:?\s*(.+?)\s*$"
        )
        match = pattern.search(text)
        if match:
            value = match.group(1).strip()
            if value:
                return value
    return None


def _hm_v5_legacy_symbol(text: str) -> str:
    value = _hm_v5_line_value(text, ("Symbol", "Pair"))
    if value:
        cleaned = _hm_v5_re.sub(r"[^A-Za-z0-9/]", "", value.upper())
        if cleaned.endswith("/USDT"):
            return "$" + cleaned
        if cleaned.endswith("USDT"):
            return "$" + cleaned[:-4] + "/USDT"
    match = _hm_v5_re.search(r"\$?([A-Z0-9]{2,})/USDT\b", text.upper())
    if match:
        return f"${match.group(1)}/USDT"
    match = _hm_v5_re.search(r"\b([A-Z0-9]{2,})USDT\b", text.upper())
    return f"${match.group(1)}/USDT" if match else "$COIN/USDT"


def _hm_v5_clean_numeric_text(value: Optional[str], default: str = "-") -> str:
    if not value:
        return default
    value = value.strip()
    # Drop trailing descriptive clauses while preserving sign, decimal and %.
    match = _hm_v5_re.search(r"[-+]?\d+(?:[.,]\d+)?%?", value)
    return match.group(0).replace(",", ".") if match else value[:32]


def _hm_v5_legacy_status(text: str) -> str:
    upper = text.upper()
    if "READY_SIGNAL" in upper or "STATUS: ✅ READY" in upper:
        return "✅ READY"
    if any(token in upper for token in ("WAIT_RETEST", "RETEST", "WAIT_RESISTANCE")):
        return "🟠 MENUNGGU KONFIRMASI"
    if "WAIT_TRIGGER" in upper:
        return "🔵 MENUNGGU TRIGGER"
    if any(token in upper for token in (
        "CONTINUATION_ARMED", "CURRENT SCANNER STAGE ARMED", "STAGE: ARMED",
        "PRE_PUMP_ARMED", "WAIT_RETEST", "WAIT_RESISTANCE",
    )):
        return "🟠 MENUNGGU KONFIRMASI"
    return "🟡 DIPANTAU"


def _hm_v5_legacy_structure(text: str) -> str:
    upper = text.upper()
    if any(token in upper for token in ("STRUCTURE: KUAT", "STRUCTURE: STRONG", "SMC 5/5")):
        return "KUAT"
    if any(token in upper for token in ("ARMED", "CONTINUATION", "RECLAIM", "CHOCH", "BOS", "EMA13")):
        return "MENGUAT"
    return "BELUM MATANG"


def _hm_v5_legacy_support(text: str) -> str:
    explicit = _hm_v5_line_value(text, ("Support", "Support status"))
    if explicit:
        upper = explicit.upper()
        if any(token in upper for token in ("VALID", "MATURE", "PASS")):
            return "VALID"
        if any(token in upper for token in ("INVALID", "NOT MATURE", "FAIL", "BELUM")):
            return "BELUM VALID"
    upper = text.upper()
    if "SUPPORT_MATURE" in upper or "SUPPORT MATURE" in upper:
        return "VALID"
    return "-"


def _hm_v5_normalize_legacy_early_text(text: Any) -> str:
    value = str(text or "")
    if not _hm_v5_is_legacy_early_text(value):
        return value

    detected = _hm_v5_line_value(value, ("Harga deteksi", "Detection price"))
    current = _hm_v5_line_value(
        value,
        ("Harga sekarang", "Harga terkini", "Harga terakhir", "Current price"),
    )
    move = _hm_v5_line_value(
        value,
        (
            "Move saat ini", "Move sekarang dari deteksi", "Move sejak deteksi",
            "Move sejak checkpoint", "Current move",
        ),
    )
    score = _hm_v5_line_value(
        value,
        ("HM score awal", "HM score", "Continuation score", "Score"),
    )
    room = _hm_v5_line_value(
        value,
        ("Room", "Current room", "Room saat ini", "Nearest resistance room"),
    )

    score_text = score.strip() if score else "-"
    if score_text != "-" and "/100" not in score_text:
        numeric = _hm_v5_clean_numeric_text(score_text)
        score_text = f"{numeric}/100" if numeric != "-" else "-"

    room_text = _hm_v5_clean_numeric_text(room)
    if room_text != "-" and "%" not in room_text:
        room_text += "%"

    return "\n".join([
        "🚀 PEMANTAUAN AWAL",
        "",
        _hm_v5_legacy_symbol(value),
        f"Status: {_hm_v5_legacy_status(value)}",
        "",
        f"Harga deteksi : {_hm_v5_clean_numeric_text(detected)}",
        f"Harga sekarang: {_hm_v5_clean_numeric_text(current)}",
        f"Move saat ini : {_hm_v5_clean_numeric_text(move)}",
        f"HM score awal : {score_text}",
        f"Struktur      : {_hm_v5_legacy_structure(value)}",
        f"Room          : {room_text}",
        f"Support       : {_hm_v5_legacy_support(value)}",
        "",
        "Signal entry: BELUM",
    ])


# Network-level presentation firewall for this sidecar process. This catches
# legacy formatter paths even when they retained an older function reference.
# It only rewrites clearly identified HM legacy watch/continuation text and does
# not touch SYSTEM or READY messages.
if not globals().get("_HM_V5_REQUESTS_FIREWALL_INSTALLED", False):
    _HM_V5_REQUESTS_FIREWALL_INSTALLED = True
    _HM_V5_ORIGINAL_REQUESTS_POST = requests.post
    _HM_V5_LEGACY_NORMALIZED_COUNT = 0

    def _hm_v5_requests_post(url: str, *args: Any, **kwargs: Any):
        global _HM_V5_LEGACY_NORMALIZED_COUNT
        payload = kwargs.get("json")
        if isinstance(payload, dict) and "text" in payload:
            original_text = payload.get("text")
            if _hm_v5_is_legacy_early_text(original_text):
                payload = dict(payload)
                payload["text"] = _hm_v5_normalize_legacy_early_text(original_text)
                kwargs["json"] = payload
                _HM_V5_LEGACY_NORMALIZED_COUNT += 1
        return _HM_V5_ORIGINAL_REQUESTS_POST(url, *args, **kwargs)

    requests.post = _hm_v5_requests_post


_HM_V5_ORIGINAL_PROCESS_CYCLE = process_cycle


def process_cycle(
    *,
    shadow_root: Path,
    tracker_path: Optional[Path] = None,
    delivery_path: Optional[Path] = None,
    library_path: Optional[Path] = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    result = _HM_V5_ORIGINAL_PROCESS_CYCLE(
        shadow_root=shadow_root,
        tracker_path=tracker_path,
        delivery_path=delivery_path,
        library_path=library_path,
        dry_run=dry_run,
    )
    result["presentation_contract"] = "INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1"
    result["presentation_version"] = HM_TELEGRAM_PRESENTATION_VERSION
    result["strict_simple_firewall_version"] = HM_TELEGRAM_STRICT_FIREWALL_VERSION
    result["legacy_early_outbound_normalized"] = _int(
        globals().get("_HM_V5_LEGACY_NORMALIZED_COUNT", 0), 0
    )
    result["user_topic_detail_policy"] = "SIMPLE_ONLY__DETAIL_IN_SYSTEM_AND_AUDIT"
    if not dry_run:
        delivery_target = delivery_path or state_path()
        state = load_state(delivery_target)
        state["last_cycle_summary"] = dict(result)
        state["presentation_version"] = HM_TELEGRAM_PRESENTATION_VERSION
        state["strict_simple_firewall_version"] = HM_TELEGRAM_STRICT_FIREWALL_VERSION
        save_state(state, delivery_target)
    return result

# === HM_TELEGRAM_STRICT_SIMPLE_PRESENTATION_V5_END ===
