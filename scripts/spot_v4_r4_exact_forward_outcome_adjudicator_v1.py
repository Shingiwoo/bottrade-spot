#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R3 = APP_ROOT / "research/spot_v4_r3_strategy_owner_v2/forward_owners.jsonl"
DEFAULT_R2 = APP_ROOT / "research/spot_v4_r2_exact_lineage_bridge_v1/lineage.jsonl"
DEFAULT_READY = APP_ROOT / "research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_r4_exact_forward_outcome_adjudicator_v1"

BINANCE = "https://api.binance.com"
KLINE_INTERVAL = "1m"
KLINE_INTERVAL_MS = 60_000
KLINE_LIMIT = 1000
REQUEST_TIMEOUT_SECONDS = 8.0
MAX_CANDIDATES_PER_CYCLE = 4
EPS = 1e-12

OUTCOME_STATES = {"TP1_FIRST", "STOP_FIRST", "AMBIGUOUS", "WAIT_MATURITY"}
R3_RESOLVED_OWNER_STATUSES = {
    "OWNER_RESOLVED_RESEARCH_ONLY",
    "OWNER_RESOLVED_MOMENTUM_SEMANTICS_BLOCKED",
}
R3_WAIT_OWNER_STATUSES = {
    "WAIT_CANONICAL_LANE",
    "WAIT_EXACT_LANE_ORIGIN",
    "WAIT_COMPLETE_ORIGIN_EVIDENCE",
}

MUTATION_CONTRACT = {
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "outcome_feedback_to_strategy": False,
}


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def iso(value: Any) -> str | None:
    dt = parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def fnum(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, Mapping):
            out.append(dict(value))
    return out


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(dict(payload), handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(dict(payload), indent=2, sort_keys=True) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = load_json(path)
        if digest(existing) != digest(dict(payload)):
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def first_full_minute_open_ms(decision_at: datetime) -> int:
    ms = int(decision_at.timestamp() * 1000)
    return ((ms // KLINE_INTERVAL_MS) + 1) * KLINE_INTERVAL_MS


def last_closed_minute_end_ms(now: datetime) -> int:
    ms = int(now.timestamp() * 1000)
    return (ms // KLINE_INTERVAL_MS) * KLINE_INTERVAL_MS - 1


def http_klines(
    *,
    symbol: str,
    start_ms: int,
    end_ms: int,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> list[Any]:
    params = {
        "symbol": symbol,
        "interval": KLINE_INTERVAL,
        "startTime": start_ms,
        "endTime": end_ms,
        "timeZone": "0",
        "limit": KLINE_LIMIT,
    }
    req = Request(
        BINANCE + "/api/v3/klines?" + urlencode(params),
        headers={"User-Agent": MODEL},
    )
    with urlopen(req, timeout=timeout) as response:
        payload = json.loads(response.read().decode())
    if not isinstance(payload, list):
        raise RuntimeError("BINANCE_KLINE_PAYLOAD_NOT_LIST")
    return payload


def parse_closed_1m(rows: list[Any], *, start_ms: int, end_ms: int) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, (list, tuple)) or len(raw) < 7:
            raise RuntimeError("KLINE_ROW_INVALID")
        try:
            open_ms = int(raw[0])
            close_ms = int(raw[6])
            op = float(raw[1])
            high = float(raw[2])
            low = float(raw[3])
            close = float(raw[4])
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError("KLINE_ROW_PARSE_FAILED") from exc
        if open_ms < start_ms or close_ms > end_ms:
            continue
        parsed.append({
            "open_ms": open_ms,
            "close_ms": close_ms,
            "open": op,
            "high": high,
            "low": low,
            "close": close,
        })
    parsed.sort(key=lambda x: x["open_ms"])
    if not parsed:
        return []
    if parsed[0]["open_ms"] != start_ms:
        raise RuntimeError("KLINE_START_GAP")
    prev = parsed[0]["open_ms"]
    for row in parsed[1:]:
        if row["open_ms"] - prev != KLINE_INTERVAL_MS:
            raise RuntimeError("KLINE_SEQUENCE_GAP")
        prev = row["open_ms"]
    return parsed


R2_EXACT_IDENTITY_FIELDS = (
    "signal_id",
    "opportunity_id",
    "generation_id",
    "generation_instance_id",
    "market_context_id",
    "entry_plan_id",
    "plan_hash",
)

R3_OWNER_IDENTITY_FIELDS = (
    "signal_id",
    "opportunity_id",
    "generation_id",
    "generation_instance_id",
    "market_context_id",
    "entry_plan_id",
)

R3_OWNER_SEMANTIC_FIELDS = (
    "origin_primary_strategy",
    "owner_cell",
    "owner_lane",
    "canonical_lane",
    "promotion_semantics_eligible",
)


def _signature(row: Mapping[str, Any], fields: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(str(row.get(field) if row.get(field) is not None else "") for field in fields)


def _owner_sort_key(row: Mapping[str, Any]) -> tuple[str, str]:
    return (
        iso(row.get("owner_first_seen_at")) or "9999-12-31T23:59:59Z",
        str(row.get("origin_event_id") or ""),
    )


def r2_rows_by_signal(rows: list[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for raw in rows:
        if raw.get("status") != "READY_EXACT_LINEAGE":
            continue
        signal = str(raw.get("signal_id") or "")
        if not signal:
            continue
        out.setdefault(signal, []).append(dict(raw))
    return out


def select_exact_source_pair(
    *,
    signal: str,
    owners: list[Mapping[str, Any]],
    r2_rows: list[Mapping[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    if not r2_rows:
        raise RuntimeError("EXACT_SOURCE_CHAIN_MISSING")

    r2_identity = {_signature(row, R2_EXACT_IDENTITY_FIELDS) for row in r2_rows}
    if len(r2_identity) != 1:
        raise RuntimeError(f"R2_CONFLICTING_EXACT_SIGNAL:{signal}")

    resolved = [
        dict(owner)
        for owner in owners
        if owner.get("status") in R3_RESOLVED_OWNER_STATUSES
    ]
    if not resolved:
        raise RuntimeError("R3_OWNER_NOT_RESOLVED")

    owner_identity = {_signature(row, R3_OWNER_IDENTITY_FIELDS) for row in resolved}
    if len(owner_identity) != 1:
        raise RuntimeError(f"R3_CONFLICTING_EXACT_SIGNAL_IDENTITY:{signal}")

    owner_semantics = {_signature(row, R3_OWNER_SEMANTIC_FIELDS) for row in resolved}
    if len(owner_semantics) != 1:
        raise RuntimeError(f"R3_CONFLICTING_OWNER_FOR_SIGNAL:{signal}")

    r2_by_origin: dict[str, dict[str, Any]] = {}
    for row in r2_rows:
        origin = str(row.get("origin_event_id") or "")
        if not origin:
            raise RuntimeError(f"R2_ORIGIN_EVENT_MISSING:{signal}")
        if origin in r2_by_origin:
            raise RuntimeError(f"R2_DUPLICATE_ORIGIN_EVENT:{signal}:{origin}")
        r2_by_origin[origin] = dict(row)

    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    seen_owner_origins: set[str] = set()
    for owner in resolved:
        origin = str(owner.get("origin_event_id") or "")
        if not origin:
            raise RuntimeError(f"R3_ORIGIN_EVENT_MISSING:{signal}")
        if origin in seen_owner_origins:
            raise RuntimeError(f"R3_DUPLICATE_OWNER_ORIGIN:{signal}:{origin}")
        seen_owner_origins.add(origin)
        r2 = r2_by_origin.get(origin)
        if r2 is not None:
            pairs.append((owner, r2))

    if not pairs:
        raise RuntimeError(f"R3_R2_ORIGIN_PAIR_MISSING:{signal}")

    pairs.sort(key=lambda pair: _owner_sort_key(pair[0]))
    owner, r2 = pairs[0]

    owner_identity_value = _signature(owner, R3_OWNER_IDENTITY_FIELDS)
    r2_identity_value = _signature(r2, R2_EXACT_IDENTITY_FIELDS[:-1])
    if owner_identity_value != r2_identity_value:
        raise RuntimeError(f"R3_R2_EXACT_IDENTITY_MISMATCH:{signal}")

    return owner, r2


def ready_by_signal(feed: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out = {}
    for raw in feed.get("signals") or []:
        if not isinstance(raw, Mapping):
            continue
        signal = str(raw.get("signal_id") or "")
        if signal:
            out[signal] = dict(raw)
    return out


def freeze_registration(
    *,
    owner: Mapping[str, Any],
    r2: Mapping[str, Any],
    ready: Mapping[str, Any],
    activation_at: datetime,
    registered_at: datetime,
) -> dict[str, Any]:
    signal_id = str(owner.get("signal_id") or "")
    if not signal_id or signal_id != str(r2.get("signal_id") or "") or signal_id != str(ready.get("signal_id") or ""):
        raise RuntimeError("SIGNAL_ID_EXACT_MISMATCH")
    if owner.get("status") not in R3_RESOLVED_OWNER_STATUSES:
        raise RuntimeError("R3_OWNER_NOT_RESOLVED")
    if r2.get("status") != "READY_EXACT_LINEAGE":
        raise RuntimeError("R2_LINEAGE_NOT_EXACT_READY")
    if ready.get("canonical_ready") is not True or ready.get("immutable") is not True:
        raise RuntimeError("READY_NOT_IMMUTABLE_CANONICAL")

    plan = ready.get("plan")
    if not isinstance(plan, Mapping):
        raise RuntimeError("READY_PLAN_MISSING")
    plan_hash = str(ready.get("plan_hash") or "")
    if not plan_hash or digest(plan) != plan_hash:
        raise RuntimeError("READY_PLAN_HASH_MISMATCH")
    if str(r2.get("plan_hash") or "") != plan_hash:
        raise RuntimeError("R2_READY_PLAN_HASH_MISMATCH")

    owner_origin = str(owner.get("origin_event_id") or "")
    r2_origin = str(r2.get("origin_event_id") or "")
    if not owner_origin or owner_origin != r2_origin:
        raise RuntimeError("R3_R2_ORIGIN_EVENT_MISMATCH")

    owner_generation_instance = str(owner.get("generation_instance_id") or "")
    r2_generation_instance = str(r2.get("generation_instance_id") or "")
    if not owner_generation_instance or owner_generation_instance != r2_generation_instance:
        raise RuntimeError("R3_R2_GENERATION_INSTANCE_MISMATCH")

    identity_pairs = (
        ("opportunity_id", owner.get("opportunity_id"), r2.get("opportunity_id"), plan.get("opportunity_id")),
        ("generation_id", owner.get("generation_id"), r2.get("generation_id"), plan.get("generation_id")),
        ("market_context_id", owner.get("market_context_id"), r2.get("market_context_id"), (plan.get("market_context") or {}).get("market_context_id")),
        ("entry_plan_id", owner.get("entry_plan_id"), r2.get("entry_plan_id"), (plan.get("entry_plan") or {}).get("entry_policy_id")),
    )
    identity: dict[str, Any] = {}
    for name, a, b, c in identity_pairs:
        values = [str(x or "") for x in (a, b, c)]
        if not values[0] or len(set(values)) != 1:
            raise RuntimeError(f"EXACT_IDENTITY_MISMATCH:{name}")
        identity[name] = values[0]

    decision = parse_dt(ready.get("decision_at") or plan.get("decision_at"))
    if decision is None:
        raise RuntimeError("DECISION_AT_MISSING")
    if iso(plan.get("decision_at")) != iso(decision):
        raise RuntimeError("PLAN_DECISION_AT_MISMATCH")

    side = str(plan.get("side") or ready.get("side") or "").upper()
    if side != "LONG":
        raise RuntimeError("R4_LONG_SPOT_ONLY")

    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    invalidation = plan.get("invalidation") if isinstance(plan.get("invalidation"), Mapping) else {}
    targets = [x for x in plan.get("targets") or [] if isinstance(x, Mapping)]
    tp1_rows = [x for x in targets if int(x.get("level") or 0) == 1]
    entry = fnum(entry_plan.get("entry_reference"))
    stop = fnum(invalidation.get("structural_price"))
    tp1 = fnum(tp1_rows[0].get("price")) if len(tp1_rows) == 1 else None
    if entry is None or stop is None or tp1 is None:
        raise RuntimeError("PLAN_GEOMETRY_MISSING")
    if not (0 < stop < entry < tp1):
        raise RuntimeError("PLAN_GEOMETRY_INVALID")

    if str(owner.get("canonical_lane") or "").upper() != str(plan.get("lane") or "").upper():
        raise RuntimeError("OWNER_LANE_READY_LANE_MISMATCH")

    promotion_eligible = decision >= activation_at
    registration = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "EXACT_PLAN_FROZEN",
        "registered_at": iso(registered_at),
        "activation_at": iso(activation_at),
        "promotion_cohort_eligible": promotion_eligible,
        "promotion_cohort_reason": (
            "POST_R4_ACTIVATION_EXACT_PLAN"
            if promotion_eligible
            else "PRE_R4_ACTIVATION_VALIDATION_ONLY"
        ),
        "signal_id": signal_id,
        "origin_event_id": owner.get("origin_event_id"),
        "origin_primary_strategy": owner.get("origin_primary_strategy"),
        "owner_cell": owner.get("owner_cell"),
        "owner_lane": owner.get("owner_lane"),
        "promotion_semantics_eligible": owner.get("promotion_semantics_eligible"),
        "opportunity_id": identity["opportunity_id"],
        "generation_id": identity["generation_id"],
        "generation_instance_id": owner.get("generation_instance_id"),
        "market_context_id": identity["market_context_id"],
        "entry_plan_id": identity["entry_plan_id"],
        "signal_plan_hash": plan_hash,
        "signal_plan_fingerprint_verified": True,
        "symbol": str(plan.get("symbol") or ready.get("symbol") or "").upper(),
        "side": side,
        "canonical_lane": str(plan.get("lane") or "").upper(),
        "decision_at": iso(decision),
        "entry_reference": entry,
        "structural_stop": stop,
        "tp1": tp1,
        "first_eligible_candle_open_at": iso(datetime.fromtimestamp(first_full_minute_open_ms(decision) / 1000, UTC)),
        "decision_candle_evidence_excluded": True,
        "price_path_resolution": "1M_CLOSED_CANDLE",
        "same_candle_policy": "AMBIGUOUS",
        "forced_maturity_horizon": None,
        "legacy_paper_outcome_read": False,
        "invalid_relabelled_as_stop_first": False,
        "outcome_feedback_to_strategy": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    registration["registration_sha256"] = digest(registration)
    return registration


def adjudicate_bars(
    registration: Mapping[str, Any],
    bars: list[Mapping[str, Any]],
    *,
    prior_max_high: float | None = None,
    prior_min_low: float | None = None,
) -> dict[str, Any]:
    entry = float(registration["entry_reference"])
    stop = float(registration["structural_stop"])
    tp1 = float(registration["tp1"])
    max_high = max(entry, float(prior_max_high)) if prior_max_high is not None else entry
    min_low = min(entry, float(prior_min_low)) if prior_min_low is not None else entry

    for row in bars:
        high = float(row["high"])
        low = float(row["low"])
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        hit_tp = high + EPS >= tp1
        hit_stop = low <= stop + EPS
        event_at = iso(datetime.fromtimestamp(int(row["close_ms"]) / 1000, UTC))
        if hit_tp and hit_stop:
            return {
                "outcome_state": "AMBIGUOUS",
                "decisive": False,
                "event_at": event_at,
                "event_reason": "TP1_AND_STOP_TOUCH_SAME_CLOSED_1M_ORDER_UNKNOWN",
                "same_candle_ambiguous": True,
                "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
                "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
                "path_max_high": max_high,
                "path_min_low": min_low,
            }
        if hit_tp:
            return {
                "outcome_state": "TP1_FIRST",
                "decisive": True,
                "event_at": event_at,
                "event_reason": "TP1_TOUCH_FIRST_CLOSED_1M",
                "same_candle_ambiguous": False,
                "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
                "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
                "path_max_high": max_high,
                "path_min_low": min_low,
            }
        if hit_stop:
            return {
                "outcome_state": "STOP_FIRST",
                "decisive": True,
                "event_at": event_at,
                "event_reason": "STRUCTURAL_STOP_TOUCH_FIRST_CLOSED_1M",
                "same_candle_ambiguous": False,
                "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
                "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
                "path_max_high": max_high,
                "path_min_low": min_low,
            }

    return {
        "outcome_state": "WAIT_MATURITY",
        "decisive": False,
        "event_at": None,
        "event_reason": "NO_TP1_OR_STOP_FIRST_TOUCH_IN_PROCESSED_CLOSED_1M_PATH",
        "same_candle_ambiguous": False,
        "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
        "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
        "path_max_high": max_high,
        "path_min_low": min_low,
    }


def registration_path(root: Path, signal_id: str) -> Path:
    return root / "registrations" / f"{signal_id}.json"


def current_path(root: Path, signal_id: str) -> Path:
    return root / "current" / f"{signal_id}.json"


def terminal_path(root: Path, signal_id: str) -> Path:
    return root / "terminal" / f"{signal_id}.json"


def ensure_registrations(
    *,
    owners: list[Mapping[str, Any]],
    r2_rows: list[Mapping[str, Any]],
    ready_feed: Mapping[str, Any],
    root: Path,
    activation_at: datetime,
    now: datetime,
) -> tuple[int, list[dict[str, Any]], dict[str, int]]:
    r2_index = r2_rows_by_signal(r2_rows)
    ready_index = ready_by_signal(ready_feed)
    owner_groups: dict[str, list[dict[str, Any]]] = {}
    for raw in owners:
        signal = str(raw.get("signal_id") or "")
        if signal:
            owner_groups.setdefault(signal, []).append(dict(raw))

    created = 0
    errors: list[dict[str, Any]] = []
    waiting_owner_statuses: Counter[str] = Counter()

    for signal in sorted(owner_groups):
        path = registration_path(root, signal)
        if path.is_file():
            continue

        signal_owners = owner_groups[signal]
        for owner in signal_owners:
            owner_status = str(owner.get("status") or "")
            if owner_status in R3_WAIT_OWNER_STATUSES:
                waiting_owner_statuses[owner_status] += 1

        unknown_statuses = sorted({
            str(owner.get("status") or "")
            for owner in signal_owners
            if owner.get("status") not in R3_RESOLVED_OWNER_STATUSES
            and owner.get("status") not in R3_WAIT_OWNER_STATUSES
        })
        if unknown_statuses:
            errors.append({
                "signal_id": signal,
                "error": "R3_OWNER_NOT_RESOLVED",
            })
            continue

        resolved = [
            owner
            for owner in signal_owners
            if owner.get("status") in R3_RESOLVED_OWNER_STATUSES
        ]
        if not resolved:
            continue

        ready = ready_index.get(signal)
        if ready is None:
            errors.append({"signal_id": signal, "error": "EXACT_SOURCE_CHAIN_MISSING"})
            continue

        try:
            owner, r2 = select_exact_source_pair(
                signal=signal,
                owners=resolved,
                r2_rows=r2_index.get(signal) or [],
            )
            registration = freeze_registration(
                owner=owner,
                r2=r2,
                ready=ready,
                activation_at=activation_at,
                registered_at=now,
            )
            if immutable_json(path, registration):
                created += 1
        except RuntimeError as exc:
            errors.append({"signal_id": signal, "error": str(exc)})

    return created, errors, dict(sorted(waiting_owner_statuses.items()))


def select_pending(root: Path, max_candidates: int) -> list[dict[str, Any]]:
    rows = []
    for path in sorted((root / "registrations").glob("BSP-*.json")):
        reg = load_json(path)
        signal = str(reg.get("signal_id") or "")
        if not signal or terminal_path(root, signal).is_file():
            continue
        current = load_json(current_path(root, signal))
        last = str(current.get("evaluated_through") or "")
        rows.append((last, str(reg.get("decision_at") or ""), signal, reg))
    rows.sort(key=lambda x: (x[0], x[1], x[2]))
    return [x[3] for x in rows[: max(1, min(20, max_candidates))]]


def observe_registration(
    registration: Mapping[str, Any],
    *,
    now: datetime,
    prior_current: Mapping[str, Any] | None = None,
    fetcher: Callable[..., list[Any]] = http_klines,
) -> dict[str, Any]:
    signal = str(registration["signal_id"])
    decision = parse_dt(registration["decision_at"])
    if decision is None:
        raise RuntimeError("REGISTRATION_DECISION_INVALID")

    first_start = first_full_minute_open_ms(decision)
    prior = dict(prior_current or {})
    prior_last_close = prior.get("last_processed_close_ms")
    start_ms = (
        int(prior_last_close) + 1
        if prior_last_close is not None
        else first_start
    )
    # Convert close+1 to next candle open exactly.
    if start_ms % KLINE_INTERVAL_MS != 0:
        raise RuntimeError("PRIOR_PATH_CURSOR_INVALID")
    end_ms = last_closed_minute_end_ms(now)

    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "signal_id": signal,
        "registration_sha256": registration["registration_sha256"],
        "promotion_cohort_eligible": registration.get("promotion_cohort_eligible"),
        "origin_event_id": registration.get("origin_event_id"),
        "origin_primary_strategy": registration.get("origin_primary_strategy"),
        "owner_cell": registration.get("owner_cell"),
        "canonical_lane": registration.get("canonical_lane"),
        "opportunity_id": registration.get("opportunity_id"),
        "generation_id": registration.get("generation_id"),
        "generation_instance_id": registration.get("generation_instance_id"),
        "market_context_id": registration.get("market_context_id"),
        "entry_plan_id": registration.get("entry_plan_id"),
        "signal_plan_hash": registration.get("signal_plan_hash"),
        "decision_at": registration.get("decision_at"),
        "entry_reference": registration.get("entry_reference"),
        "structural_stop": registration.get("structural_stop"),
        "tp1": registration.get("tp1"),
        "observed_at": iso(now),
        "outcome_state": "WAIT_MATURITY",
        "decisive": False,
        "observation_status": "PASS",
        "event_at": None,
        "event_reason": "WAITING_FOR_FIRST_FULL_CLOSED_1M_AFTER_DECISION",
        "same_candle_ambiguous": False,
        "decision_candle_evidence_excluded": True,
        "legacy_paper_outcome_read": False,
        "invalid_relabelled_as_stop_first": False,
        "forced_maturity_horizon": None,
        "price_path_resolution": "1M_CLOSED_CANDLE",
        "same_candle_policy": "AMBIGUOUS",
        "market_source": "BINANCE_SPOT_PUBLIC_KLINES_1M",
        "outcome_feedback_to_strategy": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }

    if end_ms < start_ms + KLINE_INTERVAL_MS - 1:
        return {
            **base,
            "last_processed_close_ms": prior_last_close,
            "evaluated_through": prior.get("evaluated_through"),
            "processed_bar_count_total": int(prior.get("processed_bar_count_total") or 0),
            "market_evidence_page_sha256": None,
        }

    raw = fetcher(
        symbol=str(registration["symbol"]),
        start_ms=start_ms,
        end_ms=end_ms,
    )
    bars = parse_closed_1m(raw, start_ms=start_ms, end_ms=end_ms)
    if not bars:
        return {
            **base,
            "observation_status": "WAIT_CLOSED_1M_DATA",
            "last_processed_close_ms": prior_last_close,
            "evaluated_through": prior.get("evaluated_through"),
            "processed_bar_count_total": int(prior.get("processed_bar_count_total") or 0),
            "market_evidence_page_sha256": digest([]),
        }

    outcome = adjudicate_bars(
        registration,
        bars,
        prior_max_high=fnum(prior.get("path_max_high")),
        prior_min_low=fnum(prior.get("path_min_low")),
    )
    last = bars[-1]
    return {
        **base,
        **outcome,
        "last_processed_close_ms": int(last["close_ms"]),
        "evaluated_through": iso(datetime.fromtimestamp(int(last["close_ms"]) / 1000, UTC)),
        "processed_bar_count_total": int(prior.get("processed_bar_count_total") or 0) + len(bars),
        "market_evidence_page_sha256": digest(bars),
        "page_first_open_ms": int(bars[0]["open_ms"]),
        "page_last_close_ms": int(last["close_ms"]),
        "page_bar_count": len(bars),
    }


def run_once(
    *,
    r3_path: Path,
    r2_path: Path,
    ready_path: Path,
    root: Path,
    now: datetime | None = None,
    max_candidates: int = MAX_CANDIDATES_PER_CYCLE,
    fetcher: Callable[..., list[Any]] = http_klines,
) -> dict[str, Any]:
    observed = (now or datetime.now(UTC)).astimezone(UTC)
    state_path = root / "state.json"
    state = load_json(state_path)
    if not state:
        state = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": iso(observed),
            "activation_policy": "FIRST_RUNTIME_START_IMMUTABLE_COHORT_BOUNDARY",
        }
        atomic_json(state_path, state)
    activation = parse_dt(state.get("activated_at"))
    if activation is None:
        raise RuntimeError("R4_ACTIVATION_STATE_INVALID")

    created, source_errors, waiting_owner_statuses = ensure_registrations(
        owners=load_jsonl(r3_path),
        r2_rows=load_jsonl(r2_path),
        ready_feed=load_json(ready_path),
        root=root,
        activation_at=activation,
        now=observed,
    )

    selected = select_pending(root, max_candidates)
    cycle_errors: list[dict[str, Any]] = list(source_errors)
    for registration in selected:
        signal = str(registration["signal_id"])
        prior = load_json(current_path(root, signal))
        try:
            current = observe_registration(
                registration,
                now=observed,
                prior_current=prior,
                fetcher=fetcher,
            )
        except Exception as exc:
            current = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "signal_id": signal,
                "registration_sha256": registration.get("registration_sha256"),
                "observed_at": iso(observed),
                "outcome_state": "WAIT_MATURITY",
                "decisive": False,
                "observation_status": "ERROR_FAIL_CLOSED",
                "error": f"{type(exc).__name__}:{exc}",
                "legacy_paper_outcome_read": False,
                "invalid_relabelled_as_stop_first": False,
                "outcome_feedback_to_strategy": False,
                **MUTATION_CONTRACT,
            }
            cycle_errors.append({"signal_id": signal, "error": current["error"]})
        atomic_json(current_path(root, signal), current)
        if current.get("outcome_state") in {"TP1_FIRST", "STOP_FIRST", "AMBIGUOUS"}:
            terminal = dict(current)
            terminal.pop("observed_at", None)
            terminal["terminal_immutable"] = True
            immutable_json(terminal_path(root, signal), terminal)

    registrations = [load_json(p) for p in sorted((root / "registrations").glob("BSP-*.json"))]
    terminals = [load_json(p) for p in sorted((root / "terminal").glob("BSP-*.json"))]
    terminal_counts = Counter(str(x.get("outcome_state") or "") for x in terminals)
    current_rows = [load_json(p) for p in sorted((root / "current").glob("BSP-*.json"))]
    current_counts = Counter(str(x.get("outcome_state") or "") for x in current_rows)
    decisive = terminal_counts["TP1_FIRST"] + terminal_counts["STOP_FIRST"]

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_R4_FORWARD_OUTCOME" if not cycle_errors else "R4_FORWARD_OUTCOME_WITH_FAIL_CLOSED_ERRORS",
        "observed_at": iso(observed),
        "activated_at": state.get("activated_at"),
        "registration_count": len(registrations),
        "new_registration_count": created,
        "r3_waiting_owner_count": sum(waiting_owner_statuses.values()),
        "r3_waiting_owner_status_counts": waiting_owner_statuses,
        "r3_waiting_owner_is_error": False,
        "promotion_cohort_eligible_registration_count": sum(x.get("promotion_cohort_eligible") is True for x in registrations),
        "pre_activation_validation_registration_count": sum(x.get("promotion_cohort_eligible") is False for x in registrations),
        "selected_this_cycle": len(selected),
        "terminal_count": len(terminals),
        "terminal_state_counts": dict(sorted(terminal_counts.items())),
        "current_state_counts": dict(sorted(current_counts.items())),
        "decisive_count": decisive,
        "tp1_first_count": terminal_counts["TP1_FIRST"],
        "stop_first_count": terminal_counts["STOP_FIRST"],
        "ambiguous_count": terminal_counts["AMBIGUOUS"],
        "decisive_tp1_rate_pct": round(100.0 * terminal_counts["TP1_FIRST"] / decisive, 6) if decisive else None,
        "price_path_resolution": "1M_CLOSED_CANDLE",
        "decision_candle_evidence_excluded": True,
        "same_candle_policy": "AMBIGUOUS",
        "forced_maturity_horizon": None,
        "market_source": "BINANCE_SPOT_PUBLIC_KLINES_1M",
        "max_candidates_per_cycle": max_candidates,
        "legacy_paper_outcome_read": False,
        "invalid_relabelled_as_stop_first": False,
        "historical_rows_count_as_forward_promotion_evidence": False,
        "outcome_feedback_to_strategy": False,
        "cycle_error_count": len(cycle_errors),
        "cycle_errors": cycle_errors,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    atomic_json(root / "latest.json", summary)
    return summary


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--r3", type=Path, default=DEFAULT_R3)
    p.add_argument("--r2", type=Path, default=DEFAULT_R2)
    p.add_argument("--ready", type=Path, default=DEFAULT_READY)
    p.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    p.add_argument("--max-candidates", type=int, default=MAX_CANDIDATES_PER_CYCLE)
    args = p.parse_args()
    summary = run_once(
        r3_path=args.r3,
        r2_path=args.r2,
        ready_path=args.ready,
        root=args.state_root,
        max_candidates=args.max_candidates,
    )
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
