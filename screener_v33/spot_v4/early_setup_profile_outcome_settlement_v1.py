from __future__ import annotations

"""Independent outcome settlement for Spot V4 Early Setup/Profile Forward V1.1.

The source ESP registration is immutable and outcome-free.  This module reads
that frozen source, fetches closed 5m Spot klines, and writes outcome evidence
into a separate research plane.

It never feeds outcome data back into candidate selection and has no READY,
Strategy, Profile, Telegram, BE, or live-order authority.
"""

from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping

import requests

MODEL = "SPOT_V4_EARLY_SETUP_PROFILE_OUTCOME_SETTLEMENT_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1"
SUPPORTED_SOURCE_SCHEMAS = {"1.1.1"}
SOURCE_OUTPUT_DIRNAME = "spot_v4_early_setup_profile_forward_v1_1"
OUTPUT_DIRNAME = "spot_v4_early_setup_profile_outcome_settlement_v1"
KLINE_URL = "https://api.binance.com/api/v3/klines"

HORIZON_HOURS = 24.0
FIRST_TOUCH_RESOLUTION = "5M_CLOSED_CANDLE"
SAME_CANDLE_POLICY = "AMBIGUOUS"
DEFAULT_MAX_CANDIDATES_PER_CYCLE = 4
MAX_CONFIGURED_CANDIDATES_PER_CYCLE = 12
KLINE_INTERVAL_MS = 5 * 60 * 1000
KLINE_LIMIT = 300
REQUEST_TIMEOUT_SECONDS = 8.0
ARTIFACT_FILE_MODE = 0o644
CONTINUATION_THRESHOLDS_PCT = (4.0, 8.0, 12.0, 20.0)

MUTATION_CONTRACT = {
    "ready_mutation": False,
    "strategy_mutation": False,
    "profile_authority_mutation": False,
    "target_authority_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "outcome_selection_feedback": False,
}


def _canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(dict(payload), handle, indent=2, sort_keys=True, ensure_ascii=False, default=str)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        os.chmod(path, ARTIFACT_FILE_MODE)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)
        + "\n"
    )
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, ARTIFACT_FILE_MODE)
    except FileExistsError:
        existing = _load_json(path)
        if _digest(existing) != _digest(dict(payload)):
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, ARTIFACT_FILE_MODE)
    return True


def _registration_geometry(registration: Mapping[str, Any]) -> dict[str, Any]:
    if str(registration.get("model") or "") != SOURCE_MODEL:
        raise RuntimeError("SOURCE_MODEL_MISMATCH")
    if str(registration.get("schema_version") or "") not in SUPPORTED_SOURCE_SCHEMAS:
        raise RuntimeError("SOURCE_SCHEMA_UNSUPPORTED")
    if str(registration.get("status") or "") != "CANDIDATE_FROZEN":
        raise RuntimeError("SOURCE_NOT_FROZEN")
    if registration.get("selection_uses_outcome") is not False:
        raise RuntimeError("SOURCE_OUTCOME_LEAKAGE_UNSAFE")

    candidate_id = str(registration.get("candidate_id") or "").strip()
    symbol = str(registration.get("symbol") or "").strip().upper()
    entry_at = _ts(registration.get("entry_at"))
    plan = registration.get("research_plan")
    if not isinstance(plan, Mapping):
        raise RuntimeError("SOURCE_PLAN_REQUIRED")

    entry = _fnum(plan.get("entry_reference"))
    stop = _fnum(plan.get("structural_invalid"))
    tp1 = _fnum(plan.get("tp1"))
    risk_pct = _fnum(plan.get("risk_pct"))
    tp1_distance_pct = _fnum(plan.get("tp1_distance_pct"))

    if not candidate_id or not symbol or entry_at is None:
        raise RuntimeError("SOURCE_IDENTITY_INCOMPLETE")
    if entry is None or stop is None or tp1 is None:
        raise RuntimeError("SOURCE_GEOMETRY_INCOMPLETE")
    if not (0 < stop < entry < tp1):
        raise RuntimeError("SOURCE_GEOMETRY_INVALID")

    return {
        "candidate_id": candidate_id,
        "symbol": symbol,
        "entry_at": entry_at,
        "entry_reference": entry,
        "structural_invalid": stop,
        "tp1": tp1,
        "risk_pct": risk_pct,
        "tp1_distance_pct": tp1_distance_pct,
        "research_risk_cap_pass": bool(plan.get("research_risk_cap_pass")),
        "source_registration_fingerprint": _digest(dict(registration)),
    }


def _read_registrations(runtime_root: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    root = runtime_root / "research" / SOURCE_OUTPUT_DIRNAME / "registrations"
    rows: list[dict[str, Any]] = []
    rejected: Counter[str] = Counter()
    if not root.is_dir():
        return rows, {}
    for path in sorted(root.glob("ESP-*.json")):
        raw = _load_json(path)
        if not raw:
            rejected["SOURCE_READ_FAILED"] += 1
            continue
        try:
            geometry = _registration_geometry(raw)
        except RuntimeError as exc:
            rejected[str(exc)] += 1
            continue
        rows.append({"registration": raw, "geometry": geometry, "path": path})
    return rows, dict(sorted(rejected.items()))


def _last_closed_5m_end_ms(now: datetime) -> int:
    now_ms = int(now.timestamp() * 1000)
    return (now_ms // KLINE_INTERVAL_MS) * KLINE_INTERVAL_MS - 1


def _fetch_klines(
    *,
    symbol: str,
    start_ms: int,
    end_ms: int,
    request_get: Callable[..., Any],
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> list[Any]:
    response = request_get(
        KLINE_URL,
        params={
            "symbol": symbol,
            "interval": "5m",
            "startTime": start_ms,
            "endTime": end_ms,
            "timeZone": "0",
            "limit": KLINE_LIMIT,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise RuntimeError("KLINE_PAYLOAD_NOT_LIST")
    return payload


def _validate_closed_5m(rows: list[Any], *, start_ms: int, end_ms: int) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, (list, tuple)) or len(raw) < 12:
            raise RuntimeError("KLINE_ROW_INVALID")
        try:
            open_ms = int(raw[0])
            close_ms = int(raw[6])
            high = float(raw[2])
            low = float(raw[3])
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError("KLINE_ROW_PARSE_FAILED") from exc
        if close_ms > end_ms:
            continue
        if open_ms < start_ms:
            continue
        parsed.append(
            {
                "open_ms": open_ms,
                "close_ms": close_ms,
                "high": high,
                "low": low,
            }
        )

    parsed.sort(key=lambda row: row["open_ms"])
    if not parsed:
        return []

    if parsed[0]["open_ms"] != start_ms:
        raise RuntimeError("KLINE_START_GAP")
    previous = parsed[0]["open_ms"]
    for row in parsed[1:]:
        if row["open_ms"] - previous != KLINE_INTERVAL_MS:
            raise RuntimeError("KLINE_SEQUENCE_GAP")
        previous = row["open_ms"]
    return parsed


def _event_payload(state: str, row: Mapping[str, Any], *, entry_ms: int) -> dict[str, Any]:
    open_at = datetime.fromtimestamp(int(row["open_ms"]) / 1000.0, tz=UTC)
    close_at = datetime.fromtimestamp(int(row["close_ms"]) / 1000.0, tz=UTC)
    return {
        "state": state,
        "event_candle_open_at": _iso(open_at),
        "event_candle_close_at": _iso(close_at),
        "time_bucket_start_min": round((int(row["open_ms"]) - entry_ms) / 60000.0, 3),
        "resolution": FIRST_TOUCH_RESOLUTION,
        "same_candle_policy": SAME_CANDLE_POLICY,
    }


def _threshold_key(value: float) -> str:
    return f"hit_{int(value)}pct"


def evaluate_registration(
    registration: Mapping[str, Any],
    *,
    observed_at: datetime,
    request_get: Callable[..., Any] = requests.get,
) -> dict[str, Any]:
    geometry = _registration_geometry(registration)
    entry_at = geometry["entry_at"]
    entry_ms = int(entry_at.timestamp() * 1000)
    horizon_end = entry_at + timedelta(hours=HORIZON_HOURS)
    horizon_end_ms = int(horizon_end.timestamp() * 1000)
    last_closed_end_ms = _last_closed_5m_end_ms(observed_at)
    effective_end_ms = min(last_closed_end_ms, horizon_end_ms - 1)

    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": SOURCE_MODEL,
        "source_schema_version": str(registration.get("schema_version")),
        "candidate_id": geometry["candidate_id"],
        "symbol": geometry["symbol"],
        "source_registration_fingerprint": geometry["source_registration_fingerprint"],
        "entry_at": _iso(entry_at),
        "entry_reference": geometry["entry_reference"],
        "structural_invalid": geometry["structural_invalid"],
        "tp1": geometry["tp1"],
        "risk_pct": geometry["risk_pct"],
        "tp1_distance_pct": geometry["tp1_distance_pct"],
        "research_risk_cap_pass": geometry["research_risk_cap_pass"],
        "horizon_hours": HORIZON_HOURS,
        "horizon_end": _iso(horizon_end),
        "first_touch_resolution": FIRST_TOUCH_RESOLUTION,
        "same_candle_policy": SAME_CANDLE_POLICY,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
    }

    # Do not inspect a mutable current candle.
    if effective_end_ms < entry_ms + KLINE_INTERVAL_MS - 1:
        return {
            **base,
            "observed_at": _iso(observed_at),
            "lifecycle_state": "WAITING_FOR_FIRST_CLOSED_5M",
            "horizon_complete": False,
            "eligible_full_candle_count": 0,
            "terminal_event": None,
            "mfe_pct": None,
            "mae_pct": None,
            "threshold_hits": {},
        }

    raw = _fetch_klines(
        symbol=geometry["symbol"],
        start_ms=entry_ms,
        end_ms=effective_end_ms,
        request_get=request_get,
    )
    bars = _validate_closed_5m(raw, start_ms=entry_ms, end_ms=effective_end_ms)
    if not bars:
        return {
            **base,
            "observed_at": _iso(observed_at),
            "lifecycle_state": "WAITING_FOR_CLOSED_5M_DATA",
            "horizon_complete": False,
            "eligible_full_candle_count": 0,
            "terminal_event": None,
            "mfe_pct": None,
            "mae_pct": None,
            "threshold_hits": {},
        }

    entry = float(geometry["entry_reference"])
    stop = float(geometry["structural_invalid"])
    tp1 = float(geometry["tp1"])
    max_high = entry
    min_low = entry
    terminal: dict[str, Any] | None = None
    threshold_hits: dict[str, Any] = {
        _threshold_key(value): {"hit": False, "first_candle_open_at": None}
        for value in CONTINUATION_THRESHOLDS_PCT
    }
    tp1_hit_anytime = False
    stop_hit_anytime = False

    for row in bars:
        high = float(row["high"])
        low = float(row["low"])
        max_high = max(max_high, high)
        min_low = min(min_low, low)

        for threshold in CONTINUATION_THRESHOLDS_PCT:
            key = _threshold_key(threshold)
            if not threshold_hits[key]["hit"] and high >= entry * (1.0 + threshold / 100.0):
                threshold_hits[key] = {
                    "hit": True,
                    "first_candle_open_at": _iso(
                        datetime.fromtimestamp(int(row["open_ms"]) / 1000.0, tz=UTC)
                    ),
                }

        hit_tp = high >= tp1
        hit_stop = low <= stop
        tp1_hit_anytime = tp1_hit_anytime or hit_tp
        stop_hit_anytime = stop_hit_anytime or hit_stop

        if terminal is None and (hit_tp or hit_stop):
            if hit_tp and hit_stop:
                state = "AMBIGUOUS_TP1_STOP_SAME_5M"
            elif hit_tp:
                state = "TP1_FIRST"
            else:
                state = "STOP_FIRST"
            terminal = _event_payload(state, row, entry_ms=entry_ms)

    expected_horizon_last_close_ms = horizon_end_ms - 1
    horizon_complete = bool(
        observed_at >= horizon_end
        and bars[-1]["close_ms"] >= expected_horizon_last_close_ms
    )

    return {
        **base,
        "observed_at": _iso(observed_at),
        "evaluated_through": _iso(
            datetime.fromtimestamp(int(bars[-1]["close_ms"]) / 1000.0, tz=UTC)
        ),
        "lifecycle_state": "HORIZON_COMPLETE" if horizon_complete else "COLLECTING",
        "horizon_complete": horizon_complete,
        "eligible_full_candle_count": len(bars),
        "terminal_event": terminal,
        "tp1_hit_anytime": tp1_hit_anytime,
        "stop_hit_anytime": stop_hit_anytime,
        "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
        "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
        "window_high": round(max_high, 12),
        "window_low": round(min_low, 12),
        "threshold_hits": threshold_hits,
    }


def _stable_terminal_payload(outcome: Mapping[str, Any]) -> dict[str, Any]:
    terminal = outcome.get("terminal_event")
    if not isinstance(terminal, Mapping):
        raise RuntimeError("TERMINAL_EVENT_REQUIRED")
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "candidate_id": outcome["candidate_id"],
        "symbol": outcome["symbol"],
        "source_model": outcome["source_model"],
        "source_schema_version": outcome["source_schema_version"],
        "source_registration_fingerprint": outcome["source_registration_fingerprint"],
        "entry_at": outcome["entry_at"],
        "entry_reference": outcome["entry_reference"],
        "structural_invalid": outcome["structural_invalid"],
        "tp1": outcome["tp1"],
        "risk_pct": outcome.get("risk_pct"),
        "research_risk_cap_pass": outcome.get("research_risk_cap_pass"),
        "terminal_event": dict(terminal),
        "first_touch_resolution": FIRST_TOUCH_RESOLUTION,
        "same_candle_policy": SAME_CANDLE_POLICY,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
    }


def _stable_final_payload(outcome: Mapping[str, Any]) -> dict[str, Any]:
    if outcome.get("horizon_complete") is not True:
        raise RuntimeError("HORIZON_NOT_COMPLETE")
    stable = dict(outcome)
    stable.pop("observed_at", None)
    stable["evaluated_through"] = stable["horizon_end"]
    stable["finalized"] = True
    return stable


def _current_path(output_root: Path, candidate_id: str) -> Path:
    return output_root / "current" / f"{candidate_id}.json"


def _terminal_path(output_root: Path, candidate_id: str) -> Path:
    return output_root / "terminal_events" / f"{candidate_id}.json"


def _finalized_path(output_root: Path, candidate_id: str) -> Path:
    return output_root / "finalized" / f"{candidate_id}.json"


def _bounded_budget(explicit: int | None) -> int:
    if explicit is not None:
        return max(1, min(100, int(explicit)))
    try:
        value = int(
            os.environ.get(
                "SPOT_V4_EARLY_SETUP_SETTLEMENT_MAX_CANDIDATES_PER_CYCLE",
                DEFAULT_MAX_CANDIDATES_PER_CYCLE,
            )
        )
    except (TypeError, ValueError):
        value = DEFAULT_MAX_CANDIDATES_PER_CYCLE
    return max(1, min(MAX_CONFIGURED_CANDIDATES_PER_CYCLE, value))


def _summary(
    *,
    output_root: Path,
    registrations: list[dict[str, Any]],
    observed_at: datetime,
    selected_count: int,
    errors_this_cycle: list[dict[str, Any]],
    rejected_sources: Mapping[str, int],
) -> dict[str, Any]:
    by_id = {
        row["geometry"]["candidate_id"]: row["geometry"]
        for row in registrations
    }

    terminal_states: Counter[str] = Counter()
    decisive_ids: list[str] = []
    risk_pass_decisive_ids: list[str] = []
    for path in sorted((output_root / "terminal_events").glob("ESP-*.json")):
        row = _load_json(path)
        event = row.get("terminal_event")
        state = str(event.get("state") if isinstance(event, Mapping) else "")
        if not state:
            continue
        terminal_states[state] += 1
        cid = str(row.get("candidate_id") or "")
        if state in {"TP1_FIRST", "STOP_FIRST"}:
            decisive_ids.append(cid)
            if by_id.get(cid, {}).get("research_risk_cap_pass"):
                risk_pass_decisive_ids.append(cid)

    tp1_first = terminal_states["TP1_FIRST"]
    stop_first = terminal_states["STOP_FIRST"]
    decisive = tp1_first + stop_first

    risk_tp1 = 0
    risk_stop = 0
    for cid in risk_pass_decisive_ids:
        row = _load_json(_terminal_path(output_root, cid))
        event = row.get("terminal_event") or {}
        if event.get("state") == "TP1_FIRST":
            risk_tp1 += 1
        elif event.get("state") == "STOP_FIRST":
            risk_stop += 1
    risk_decisive = risk_tp1 + risk_stop

    finalized = list((output_root / "finalized").glob("ESP-*.json"))
    current = list((output_root / "current").glob("ESP-*.json"))

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_OUTCOME_SETTLEMENT" if not errors_this_cycle else "OUTCOME_SETTLEMENT_WITH_ERRORS",
        "observed_at": _iso(observed_at),
        "source_model": SOURCE_MODEL,
        "source_registration_count": len(registrations),
        "selected_this_cycle": selected_count,
        "current_snapshot_count": len(current),
        "terminal_event_count": sum(terminal_states.values()),
        "terminal_state_counts": dict(sorted(terminal_states.items())),
        "decisive_count": decisive,
        "tp1_first_count": tp1_first,
        "stop_first_count": stop_first,
        "decisive_tp1_rate_pct": round(100.0 * tp1_first / decisive, 2) if decisive else None,
        "risk_cap_pass_decisive_count": risk_decisive,
        "risk_cap_pass_tp1_first_count": risk_tp1,
        "risk_cap_pass_stop_first_count": risk_stop,
        "risk_cap_pass_tp1_rate_pct": round(100.0 * risk_tp1 / risk_decisive, 2) if risk_decisive else None,
        "finalized_24h_count": len(finalized),
        "error_count_this_cycle": len(errors_this_cycle),
        "errors_this_cycle": errors_this_cycle,
        "rejected_source_reason_counts": dict(rejected_sources),
        "market_source": "BINANCE_SPOT_PUBLIC_KLINES_5M",
        "first_touch_resolution": FIRST_TOUCH_RESOLUTION,
        "same_candle_policy": SAME_CANDLE_POLICY,
        "horizon_hours": HORIZON_HOURS,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
    }


def run_once(
    *,
    runtime_root: Path,
    now: datetime | None = None,
    max_candidates: int | None = None,
    request_get: Callable[..., Any] = requests.get,
) -> dict[str, Any]:
    observed_at = (now or datetime.now(UTC)).astimezone(UTC)
    output_root = runtime_root / "research" / OUTPUT_DIRNAME
    state_path = output_root / "state.json"
    summary_path = output_root / "latest_summary.json"

    registrations, rejected_sources = _read_registrations(runtime_root)
    state = _load_json(state_path)
    if not state:
        state = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": _iso(observed_at),
            "source_model": SOURCE_MODEL,
            "source_registration_backfill": "ALLOWED_EXISTING_IMMUTABLE_ESP_ONLY",
            "historical_candidate_backfill": False,
            "last_observed_at_by_candidate": {},
            "selection_uses_outcome": False,
            **MUTATION_CONTRACT,
        }

    last_seen = state.get("last_observed_at_by_candidate")
    if not isinstance(last_seen, Mapping):
        last_seen = {}

    pending: list[dict[str, Any]] = []
    for row in registrations:
        cid = row["geometry"]["candidate_id"]
        if _finalized_path(output_root, cid).is_file():
            continue
        pending.append(row)

    def select_key(row: Mapping[str, Any]) -> tuple[int, str, str]:
        cid = row["geometry"]["candidate_id"]
        seen = str(last_seen.get(cid) or "")
        return (0 if not seen else 1, seen, cid)

    pending.sort(key=select_key)
    budget = _bounded_budget(max_candidates)
    selected = pending[:budget]
    errors: list[dict[str, Any]] = []

    for row in selected:
        registration = row["registration"]
        cid = row["geometry"]["candidate_id"]
        try:
            outcome = evaluate_registration(
                registration,
                observed_at=observed_at,
                request_get=request_get,
            )
            _atomic_json(_current_path(output_root, cid), outcome)

            if isinstance(outcome.get("terminal_event"), Mapping):
                _immutable_json(
                    _terminal_path(output_root, cid),
                    _stable_terminal_payload(outcome),
                )

            if outcome.get("horizon_complete") is True:
                _immutable_json(
                    _finalized_path(output_root, cid),
                    _stable_final_payload(outcome),
                )

        except Exception as exc:
            errors.append(
                {
                    "candidate_id": cid,
                    "symbol": row["geometry"]["symbol"],
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
            _atomic_json(
                _current_path(output_root, cid),
                {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "candidate_id": cid,
                    "symbol": row["geometry"]["symbol"],
                    "observed_at": _iso(observed_at),
                    "lifecycle_state": "SETTLEMENT_ERROR",
                    "error": f"{type(exc).__name__}:{exc}",
                    "source_registration_fingerprint": row["geometry"][
                        "source_registration_fingerprint"
                    ],
                    "selection_uses_outcome": False,
                    **MUTATION_CONTRACT,
                },
            )

        last_seen = dict(last_seen)
        last_seen[cid] = _iso(observed_at)

    state["last_observed_at_by_candidate"] = dict(last_seen)
    state["last_cycle_at"] = _iso(observed_at)
    state["last_cycle_error_count"] = len(errors)
    state["source_registration_count"] = len(registrations)
    _atomic_json(state_path, state)

    summary = _summary(
        output_root=output_root,
        registrations=registrations,
        observed_at=observed_at,
        selected_count=len(selected),
        errors_this_cycle=errors,
        rejected_sources=rejected_sources,
    )
    summary["scheduler"] = {
        "policy": "UNSEEN_THEN_LEAST_RECENTLY_OBSERVED_NON_FINALIZED",
        "configured_budget": budget,
        "pending_non_finalized_count": len(pending),
    }
    _atomic_json(summary_path, summary)
    return summary


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "SOURCE_MODEL",
    "OUTPUT_DIRNAME",
    "HORIZON_HOURS",
    "FIRST_TOUCH_RESOLUTION",
    "SAME_CANDLE_POLICY",
    "evaluate_registration",
    "run_once",
]
