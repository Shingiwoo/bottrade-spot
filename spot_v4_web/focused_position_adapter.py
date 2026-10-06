from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from .chart_data import ChartDataError, SPOT_KLINE_CACHE
from .focused_position_truth import build_position_truth
from .focused_position_state import evaluate_shadow_state
from .focused_position_watch_state import evaluate_watch_state

MODEL = "SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1"
SCHEMA_VERSION = "1.1.0"
DEMAND_MODEL = "SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
FUEL_MODEL = "SPOT_V4_FOCUSED_POSITION_FUEL_HISTORY_V1"

SOURCE_FRESHNESS_SECONDS = {
    "MARKET_PRICE": 30,
    "BS_OPPORTUNITY": 600,
    "BS_MARKET_CONTEXT": 600,
    "BS_QUALIFICATION": 600,
    "BS_INTERNAL_SONAR": 600,
    "EXTERNAL_INTELLIGENCE": 900,
    "MI_LIVE": 15,
    "BS_POSITIONING": 600,
    "CANDLES": 60,
}
CANDLE_INTERVALS = ("5m", "15m", "1h")
CANDLE_LIMIT = 180
MAX_FUEL_ROWS_PER_POSITION = 2048

SOURCE_PRIORITY_CONTRACT = {
    "hard_position_truth": ["FOCUSED_POSITION_REGISTRY"],
    "structure_thesis": [
        "BS_UNIFIED_MARKET_CONTEXT",
        "BS_UNIFIED_FINAL_QUALIFICATION",
        "BS_UNIFIED_OPPORTUNITY",
    ],
    "immediate_flow": [
        "BINANCE_SPOT_KLINE_CACHE",
        "MI_LIVE_PROVIDER_WHEN_AVAILABLE",
    ],
    "internal_sonar": ["BS_UNIFIED_ATTENTION_SONAR"],
    "market_context": ["BS_UNIFIED_MARKET_CONTEXT"],
    "external_amplifier": ["EXTERNAL_INTELLIGENCE_COINSONAR_V2"],
    "reservoir_flow": [
        "MI_LIVE_PROVIDER_WHEN_AVAILABLE",
        "BS_MAJOR_MOVER_POSITIONING",
        "BF_HISTORICAL_REFERENCE",
    ],
}

RUNTIME_ARTIFACTS = {
    "opportunity": (
        "research/spot_v4_unified_opportunity_v1/latest.json",
        "BS_UNIFIED_OPPORTUNITY",
        "BS",
        "opportunities",
        "BS_OPPORTUNITY",
    ),
    "market_context": (
        "research/spot_v4_unified_market_context_v1/latest.json",
        "BS_UNIFIED_MARKET_CONTEXT",
        "BS",
        "contexts",
        "BS_MARKET_CONTEXT",
    ),
    "qualification": (
        "research/spot_v4_unified_final_qualification_v1/latest.json",
        "BS_UNIFIED_FINAL_QUALIFICATION",
        "BS",
        "contexts",
        "BS_QUALIFICATION",
    ),
    "sonar": (
        "research/spot_v4_unified_attention_sonar_v1/latest.json",
        "BS_UNIFIED_ATTENTION_SONAR",
        "BS",
        "rows",
        "BS_INTERNAL_SONAR",
    ),
    "external": (
        "research/spot_v4_external_intelligence_shadow_v1/latest.json",
        "EXTERNAL_INTELLIGENCE_COINSONAR_V2",
        "EXTERNAL",
        "symbol_rollup",
        "EXTERNAL_INTELLIGENCE",
    ),
    "positioning": (
        "research/spot_v4_major_mover_context_v1/latest.json",
        "BS_MAJOR_MOVER_POSITIONING",
        "BS",
        "rows",
        "BS_POSITIONING",
    ),
}


class FocusedPositionEvidenceError(ValueError):
    pass


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_time(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return None
        if number > 10_000_000_000:
            number /= 1000.0
        try:
            return datetime.fromtimestamp(number, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    raw = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _positive_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def _age_seconds(now: datetime, stamp: datetime | None) -> float | None:
    if stamp is None:
        return None
    return round((now - stamp).total_seconds(), 3)


def _snapshot_stamp(payload: Mapping[str, Any]) -> datetime | None:
    for key in (
        "evaluated_at",
        "observed_at",
        "captured_at_utc",
        "captured_at",
        "updated_at",
        "published_at_ms",
    ):
        parsed = _parse_time(payload.get(key))
        if parsed is not None:
            return parsed
    return None


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, "SOURCE_MISSING"
    except (OSError, json.JSONDecodeError):
        return None, "SOURCE_UNREADABLE"
    if not isinstance(value, dict):
        return None, "SOURCE_INVALID"
    return value, None


def _find_symbol(rows: Any, symbol: str) -> dict[str, Any] | None:
    if isinstance(rows, Mapping):
        direct = rows.get(symbol)
        if isinstance(direct, Mapping):
            return deepcopy(dict(direct))
        iterable = rows.values()
    elif isinstance(rows, list):
        iterable = rows
    else:
        return None
    matches = [
        item for item in iterable
        if isinstance(item, Mapping)
        and str(item.get("symbol") or "").strip().upper() == symbol
    ]
    if not matches:
        return None

    def stamp(item: Mapping[str, Any]) -> float:
        parsed = _snapshot_stamp(item)
        return parsed.timestamp() if parsed else -1.0

    return deepcopy(dict(max(matches, key=stamp)))


def _envelope(
    *,
    source_id: str,
    provider_family: str,
    now: datetime,
    payload: Mapping[str, Any] | None = None,
    data: Any = None,
    observed_at: datetime | None = None,
    max_age_seconds: int | None = None,
    reason: str | None = None,
    source_path: str | None = None,
    model: str | None = None,
    schema_version: str | None = None,
    force_status: str | None = None,
) -> dict[str, Any]:
    if observed_at is None and isinstance(payload, Mapping):
        observed_at = _snapshot_stamp(payload)
    age = _age_seconds(now, observed_at)

    if force_status is not None:
        status = force_status
    elif reason is not None or data is None:
        status = "UNAVAILABLE"
    elif max_age_seconds is not None and (age is None or age < -60 or age > max_age_seconds):
        status = "STALE"
    else:
        status = "FRESH"

    return {
        "source_id": source_id,
        "provider_family": provider_family,
        "status": status,
        "reason": reason,
        "model": model or (payload.get("model") if isinstance(payload, Mapping) else None),
        "schema_version": schema_version or (
            payload.get("schema_version") if isinstance(payload, Mapping) else None
        ),
        "source_path": source_path,
        "observed_at": _iso(observed_at) if observed_at else None,
        "age_seconds": age,
        "freshness_threshold_seconds": max_age_seconds,
        "data": deepcopy(data) if data is not None else None,
    }


def _position_projection(position: Mapping[str, Any]) -> dict[str, Any]:
    symbol = str(position.get("symbol") or "").strip().upper()
    focused_id = str(position.get("focused_position_id") or "").strip()
    position_type = str(position.get("position_type") or "").strip().upper()
    status = str(position.get("status") or "").strip().upper()
    if not focused_id or not symbol.endswith("USDT"):
        raise FocusedPositionEvidenceError("FOCUSED_POSITION_IDENTITY_INVALID")
    if position_type not in {"WATCH_ONLY", "ACTIVE_MANUAL_POSITION"}:
        raise FocusedPositionEvidenceError("FOCUSED_POSITION_TYPE_INVALID")
    if status != "ACTIVE":
        raise FocusedPositionEvidenceError("FOCUSED_POSITION_NOT_ACTIVE")

    actual_entry = position.get("actual_entry")
    if position_type == "ACTIVE_MANUAL_POSITION":
        actual_entry = _positive_float(actual_entry)
        if actual_entry is None:
            raise FocusedPositionEvidenceError("ACTUAL_ENTRY_INVALID")
    else:
        actual_entry = None

    invalidation = _positive_float(position.get("initial_invalidation"))
    targets = []
    for item in position.get("targets") or []:
        value = _positive_float(item)
        if value is not None:
            targets.append(value)

    return {
        "focused_position_id": focused_id,
        "position_type": position_type,
        "symbol": symbol,
        "actual_entry": actual_entry,
        "entry_at": position.get("entry_at"),
        "mode": position.get("mode"),
        "quantity": position.get("quantity"),
        "user_invalidation": invalidation,
        "user_targets": targets,
        "user_sl_state": "SET" if invalidation is not None else "UNSET",
        "user_targets_state": "SET" if targets else "UNSET",
        "linked_opportunity_id": position.get("linked_opportunity_id"),
        "linked_generation_id": position.get("linked_generation_id"),
        "linked_signal_id": position.get("linked_signal_id"),
        "linked_plan_hash": position.get("linked_plan_hash"),
        "registry_updated_at": position.get("updated_at"),
        "authority": "USER_MANUAL_POSITION_ADVISORY",
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
    }


def build_focused_demand(
    positions: list[Mapping[str, Any]],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or _utc_now()
    rows = []
    seen = set()
    for raw in positions:
        try:
            position = _position_projection(raw)
        except FocusedPositionEvidenceError:
            continue
        symbol = position["symbol"]
        if symbol in seen:
            continue
        seen.add(symbol)
        rows.append({
            "symbol": symbol,
            "focused_position_id": position["focused_position_id"],
            "position_type": position["position_type"],
            "observed_at": _iso(now),
            "priority_class": "CURRENT_MONITORED",
            "priority_hint": 20,
            "source_name": "SPOT_FOCUSED_POSITIONS",
        })
    return {
        "model": DEMAND_MODEL,
        "schema_version": "1.0.0",
        "observed_at": _iso(now),
        "rows": rows,
        "symbols": [row["symbol"] for row in rows],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _source_for_symbol(
    runtime_root: Path,
    *,
    key: str,
    symbol: str,
    now: datetime,
) -> dict[str, Any]:
    rel_path, source_id, provider_family, rows_key, freshness_key = RUNTIME_ARTIFACTS[key]
    path = runtime_root / rel_path
    payload, error = _read_json(path)
    threshold = SOURCE_FRESHNESS_SECONDS[freshness_key]
    if payload is None:
        return _envelope(
            source_id=source_id,
            provider_family=provider_family,
            now=now,
            reason=error,
            max_age_seconds=threshold,
            source_path=str(path),
        )

    row = _find_symbol(payload.get(rows_key), symbol)
    if row is None:
        return _envelope(
            source_id=source_id,
            provider_family=provider_family,
            now=now,
            payload=payload,
            reason="SYMBOL_NOT_PRESENT",
            max_age_seconds=threshold,
            source_path=str(path),
        )

    return _envelope(
        source_id=source_id,
        provider_family=provider_family,
        now=now,
        payload=payload,
        data=row,
        max_age_seconds=threshold,
        source_path=str(path),
    )


def _mi_live_source(
    mi_live_path: Path,
    *,
    symbol: str,
    now: datetime,
) -> dict[str, Any]:
    payload, error = _read_json(mi_live_path)
    threshold = SOURCE_FRESHNESS_SECONDS["MI_LIVE"]
    if payload is None:
        return _envelope(
            source_id="MI_LIVE_PROVIDER",
            provider_family="MI",
            now=now,
            reason=error,
            max_age_seconds=threshold,
            source_path=str(mi_live_path),
        )

    if (
        payload.get("schema_version") != "MARKET_INTELLIGENCE_LIVE_PROVIDER_V1"
        or payload.get("execution_effect") != "NONE"
        or payload.get("advisory_only") is not True
    ):
        return _envelope(
            source_id="MI_LIVE_PROVIDER",
            provider_family="MI",
            now=now,
            payload=payload,
            reason="MI_LIVE_CONTRACT_INVALID",
            max_age_seconds=threshold,
            source_path=str(mi_live_path),
        )

    assets = payload.get("assets")
    row = None
    if isinstance(assets, Mapping):
        direct = assets.get(symbol)
        if isinstance(direct, Mapping):
            row = deepcopy(dict(direct))
        if row is None:
            row = _find_symbol(assets, symbol)

    if row is None:
        return _envelope(
            source_id="MI_LIVE_PROVIDER",
            provider_family="MI",
            now=now,
            payload=payload,
            reason="SYMBOL_NOT_PRESENT",
            max_age_seconds=threshold,
            source_path=str(mi_live_path),
        )

    observed = _parse_time(row.get("evidence_timestamp_ms"))
    data = {
        "canonical_asset_id": row.get("canonical_asset_id"),
        "symbol": row.get("symbol"),
        "score_profile": row.get("score_profile"),
        "evidence_coverage_pct": row.get("evidence_coverage_pct"),
        "evidence_quality": row.get("evidence_quality"),
        "early_pump_score": row.get("early_pump_score"),
        "continuation_score": row.get("continuation_score"),
        "exhaustion_score": row.get("exhaustion_score"),
        "flow_state": row.get("flow_state"),
        "direction_hint": row.get("direction_hint"),
        "exhaustion_state": row.get("exhaustion_state"),
        "components": deepcopy(row.get("components") or []),
        "missing_components": deepcopy(row.get("missing_components") or []),
        "reason_codes": deepcopy(row.get("reason_codes") or []),
        "raw_derivatives_frame_exposed": False,
        "raw_cross_venue_frame_exposed": False,
    }
    return _envelope(
        source_id="MI_LIVE_PROVIDER",
        provider_family="MI",
        now=now,
        payload=payload,
        data=data,
        observed_at=observed,
        max_age_seconds=threshold,
        source_path=str(mi_live_path),
        model="MARKET_INTELLIGENCE_LIVE_PROVIDER_V1",
        schema_version=str(payload.get("schema_version")),
    )


def _market_price_source(
    *,
    symbol: str,
    market_price_snapshot: Mapping[str, Any] | None,
    sonar: Mapping[str, Any],
    now: datetime,
) -> dict[str, Any]:
    threshold = SOURCE_FRESHNESS_SECONDS["MARKET_PRICE"]
    if isinstance(market_price_snapshot, Mapping):
        source_symbol = str(market_price_snapshot.get("symbol") or symbol).strip().upper()
        price = _positive_float(market_price_snapshot.get("price"))
        observed = _parse_time(
            market_price_snapshot.get("observed_at")
            or market_price_snapshot.get("captured_at")
            or market_price_snapshot.get("updated_at")
        )
        if source_symbol == symbol and price is not None and observed is not None:
            return _envelope(
                source_id=str(market_price_snapshot.get("source") or "BS_MARKET_STREAM"),
                provider_family="BS",
                now=now,
                data={"symbol": symbol, "price": price},
                observed_at=observed,
                max_age_seconds=threshold,
            )

    sonar_data = sonar.get("data") if isinstance(sonar, Mapping) else None
    if sonar.get("status") == "FRESH" and isinstance(sonar_data, Mapping):
        price = _positive_float(sonar_data.get("current_price"))
        observed = _parse_time(
            sonar_data.get("last_seen_at")
            or sonar.get("observed_at")
        )
        if price is not None and observed is not None:
            return _envelope(
                source_id="BS_UNIFIED_ATTENTION_SONAR_CURRENT_PRICE",
                provider_family="BS",
                now=now,
                data={"symbol": symbol, "price": price},
                observed_at=observed,
                max_age_seconds=threshold,
            )

    return _envelope(
        source_id="CURRENT_MARKET_PRICE",
        provider_family="BS",
        now=now,
        reason="CURRENT_PRICE_UNAVAILABLE",
        max_age_seconds=threshold,
    )


def _market_reference(
    market_context: Mapping[str, Any],
    *,
    now: datetime,
) -> dict[str, Any]:
    data = market_context.get("data") if isinstance(market_context, Mapping) else None
    if not isinstance(data, Mapping):
        return _envelope(
            source_id="BS_BTC_USDTD_CONTEXT",
            provider_family="BS",
            now=now,
            reason="MARKET_CONTEXT_UNAVAILABLE",
            max_age_seconds=SOURCE_FRESHNESS_SECONDS["BS_MARKET_CONTEXT"],
        )

    btc = data.get("btc") if isinstance(data.get("btc"), Mapping) else {}
    usdt = data.get("usdt_d") if isinstance(data.get("usdt_d"), Mapping) else {}
    rs = data.get("relative_strength") if isinstance(data.get("relative_strength"), Mapping) else {}
    projected = {
        "market_context_id": data.get("market_context_id"),
        "macro_regime": data.get("macro_regime"),
        "btc": {
            "stress_state": btc.get("btc_stress_state"),
            "ret_5m_pct": btc.get("btc_ret_5m_pct"),
            "ret_15m_pct": btc.get("btc_ret_15m_pct"),
            "ret_1h_pct": btc.get("btc_ret_1h_pct"),
            "ret_4h_pct": btc.get("btc_ret_4h_pct"),
        },
        "usdt_d": {
            "available": usdt.get("usdt_d_available"),
            "pct": usdt.get("usdt_d_pct"),
            "freshness": usdt.get("usdt_d_freshness"),
            "sample_at": usdt.get("usdt_d_sample_at"),
            "transition_state": usdt.get("usdt_d_transition_state"),
            "frames": deepcopy(usdt.get("usdt_d_frames") or {}),
        },
        "relative_strength": {
            "state_5m": rs.get("relative_strength_5m_state"),
            "state_15m": rs.get("relative_strength_15m_state"),
            "state_1h": rs.get("relative_strength_1h_state"),
            "coin_vs_btc_5m_pp": rs.get("coin_vs_btc_5m_pct_points"),
            "coin_vs_btc_15m_pp": rs.get("coin_vs_btc_15m_pct_points"),
            "coin_vs_btc_1h_pp": rs.get("coin_vs_btc_1h_pct_points"),
        },
    }
    status = market_context.get("status")
    return _envelope(
        source_id="BS_BTC_USDTD_CONTEXT",
        provider_family="BS",
        now=now,
        data=projected,
        observed_at=_parse_time(market_context.get("observed_at")),
        max_age_seconds=SOURCE_FRESHNESS_SECONDS["BS_MARKET_CONTEXT"],
        force_status=status if status in {"FRESH", "STALE"} else None,
    )


def _bf_reference(
    bf_cache_root: Path | None,
    *,
    symbol: str,
    now: datetime,
) -> dict[str, Any]:
    if bf_cache_root is None:
        return _envelope(
            source_id="BF_HISTORICAL_REFERENCE",
            provider_family="BF",
            now=now,
            reason="BF_CACHE_ROOT_NOT_CONFIGURED",
        )
    availability = {
        name: (bf_cache_root / name / symbol).is_dir()
        for name in ("funding", "mark", "klines")
    }
    if not any(availability.values()):
        return _envelope(
            source_id="BF_HISTORICAL_REFERENCE",
            provider_family="BF",
            now=now,
            reason="SYMBOL_CACHE_NOT_PRESENT",
            source_path=str(bf_cache_root),
        )
    return _envelope(
        source_id="BF_HISTORICAL_REFERENCE",
        provider_family="BF",
        now=now,
        data={
            "symbol": symbol,
            "availability": availability,
            "usage": "REPLAY_REFERENCE_ONLY",
            "live_decision_source": False,
        },
        source_path=str(bf_cache_root),
        force_status="AVAILABLE_REFERENCE",
    )


def _candle_sources(
    *,
    symbol: str,
    now: datetime,
    kline_cache: Any,
) -> dict[str, Any]:
    out = {}
    for interval in CANDLE_INTERVALS:
        try:
            payload = kline_cache.snapshot(
                symbol,
                interval=interval,
                limit=CANDLE_LIMIT,
            )
        except (ChartDataError, OSError, ValueError, RuntimeError) as exc:
            out[interval] = _envelope(
                source_id=f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
                provider_family="BINANCE_SPOT",
                now=now,
                reason=f"{type(exc).__name__}:{exc}",
                max_age_seconds=SOURCE_FRESHNESS_SECONDS["CANDLES"],
            )
            continue

        candles = payload.get("candles")
        data = {
            "symbol": symbol,
            "interval": interval,
            "candle_count": payload.get("candle_count"),
            "limit": payload.get("limit"),
            "candles": deepcopy(candles if isinstance(candles, list) else []),
            "presentation_overlays_excluded_from_bs_authority": True,
        }
        out[interval] = _envelope(
            source_id=f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
            provider_family="BINANCE_SPOT",
            now=now,
            payload=payload,
            data=data,
            observed_at=_parse_time(payload.get("captured_at_utc")),
            max_age_seconds=SOURCE_FRESHNESS_SECONDS["CANDLES"],
            model=payload.get("model"),
            schema_version=payload.get("schema_version"),
        )
    return out


def _data_quality(
    sources: list[Mapping[str, Any]],
    *,
    market_price: Mapping[str, Any],
    candles: Mapping[str, Mapping[str, Any]],
) -> str:
    if market_price.get("status") != "FRESH":
        return "DATA_STALE"
    if any(source.get("status") == "STALE" for source in candles.values()):
        return "DATA_STALE"
    if any(source.get("status") != "FRESH" for source in sources):
        return "DATA_PARTIAL"
    return "DATA_FRESH"


def _watch_evidence_projection(
    *,
    position_type: str,
    market_price: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    market_context: Mapping[str, Any],
    qualification: Mapping[str, Any],
    sonar: Mapping[str, Any],
    candles: Mapping[str, Mapping[str, Any]],
    data_quality: str,
) -> dict[str, Any] | None:
    if position_type != "WATCH_ONLY":
        return None

    price_data = market_price.get("data") if isinstance(market_price, Mapping) else None
    price_data = price_data if isinstance(price_data, Mapping) else {}
    sonar_data = sonar.get("data") if isinstance(sonar, Mapping) else None
    sonar_data = sonar_data if isinstance(sonar_data, Mapping) else {}

    timeframes = {}
    for interval in CANDLE_INTERVALS:
        source = candles.get(interval) if isinstance(candles, Mapping) else None
        source = source if isinstance(source, Mapping) else {}
        data = source.get("data")
        data = data if isinstance(data, Mapping) else {}
        timeframes[interval] = {
            "status": source.get("status"),
            "source_id": source.get("source_id"),
            "observed_at": source.get("observed_at"),
            "age_seconds": source.get("age_seconds"),
            "candle_count": data.get("candle_count"),
        }

    return {
        "model": "SPOT_V4_FOCUSED_POSITION_WATCH_EVIDENCE_V1",
        "schema_version": "1.0.0",
        "position_type": "WATCH_ONLY",
        "data_quality": data_quality,
        "market_price": {
            "status": market_price.get("status"),
            "source_id": market_price.get("source_id"),
            "observed_at": market_price.get("observed_at"),
            "age_seconds": market_price.get("age_seconds"),
            "price": price_data.get("price"),
        },
        "timeframes": timeframes,
        "bs_context": {
            "opportunity_status": opportunity.get("status"),
            "market_context_status": market_context.get("status"),
            "qualification_status": qualification.get("status"),
        },
        "sonar": {
            "status": sonar.get("status"),
            "observed_at": sonar.get("observed_at"),
            "state": sonar_data.get("sonar_state") or sonar_data.get("current_state"),
            "attention_score": sonar_data.get("attention_score") or sonar_data.get("sonar_score"),
            "pulse_count": sonar_data.get("sonar_pulse_count") or sonar_data.get("pulse_count"),
        },
        "holder_position_truth_applicable": False,
        "holder_pnl_metrics_applicable": False,
        "mfe_mae_applicable": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
    }


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
            temp = Path(handle.name)
        os.replace(temp, path)
        temp = None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def write_focused_demand(
    path: Path | str,
    positions: list[Mapping[str, Any]],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    payload = build_focused_demand(positions, now=now)
    target = Path(path)
    _atomic_write_text(
        target,
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
    )
    return deepcopy(payload)


class FocusedFuelHistoryStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.lock_path = self.path.with_name(".fuel_history.lock")

    def _read(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            rows = []
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                value = json.loads(line)
                if isinstance(value, dict):
                    rows.append(value)
            return rows
        except (OSError, json.JSONDecodeError):
            raise FocusedPositionEvidenceError("FUEL_HISTORY_UNAVAILABLE") from None

    def record(self, packet: Mapping[str, Any]) -> dict[str, Any]:
        focused_id = str(packet.get("focused_position_id") or "")
        symbol = str(packet.get("symbol") or "")
        captured_at = str(packet.get("built_at") or "")
        if not focused_id or not symbol or not captured_at:
            raise FocusedPositionEvidenceError("FUEL_PACKET_IDENTITY_INVALID")

        row = {
            "model": FUEL_MODEL,
            "schema_version": "1.0.0",
            "focused_position_id": focused_id,
            "symbol": symbol,
            "observed_at": captured_at,
            "market_price": deepcopy((packet.get("market_price") or {}).get("data")),
            "market_price_observed_at": (packet.get("market_price") or {}).get("observed_at"),
            "market_price_source_id": (packet.get("market_price") or {}).get("source_id"),
            "position_truth": deepcopy(packet.get("position_truth")),
            "state_shadow": deepcopy(packet.get("state_shadow")),
            "mi_live": deepcopy((packet.get("mi_live") or {}).get("data")),
            "bs_positioning": deepcopy((packet.get("bs_positioning") or {}).get("data")),
            "sonar": deepcopy((packet.get("sonar") or {}).get("data")),
            "market_reference": deepcopy((packet.get("market_reference") or {}).get("data")),
            "source_status": {
                "market_price": (packet.get("market_price") or {}).get("status"),
                "mi_live": (packet.get("mi_live") or {}).get("status"),
                "bs_positioning": (packet.get("bs_positioning") or {}).get("status"),
                "sonar": (packet.get("sonar") or {}).get("status"),
                "market_reference": (packet.get("market_reference") or {}).get("status"),
            },
            "raw_tick_persistence": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.lock_path.open("a+", encoding="utf-8")
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            rows = self._read()
            if any(
                item.get("focused_position_id") == focused_id
                and item.get("observed_at") == captured_at
                for item in rows
            ):
                return row
            rows.append(row)

            by_position = {}
            for item in rows:
                key = str(item.get("focused_position_id") or "")
                by_position.setdefault(key, []).append(item)
            compact = []
            for key in sorted(by_position):
                compact.extend(by_position[key][-MAX_FUEL_ROWS_PER_POSITION:])

            text = "".join(
                json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                for item in compact
            )
            _atomic_write_text(self.path, text)
            return deepcopy(row)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            lock.close()

    def since(
        self,
        focused_position_id: str,
        *,
        entry_at: Any,
        limit: int = 512,
    ) -> list[dict[str, Any]]:
        entry = _parse_time(entry_at)
        limit = max(1, min(int(limit), MAX_FUEL_ROWS_PER_POSITION))
        rows = []
        for item in self._read():
            if item.get("focused_position_id") != focused_position_id:
                continue
            observed = _parse_time(item.get("observed_at"))
            if entry is not None and (observed is None or observed < entry):
                continue
            rows.append(item)
        return deepcopy(rows[-limit:])


class FocusedPositionEvidenceAdapter:
    def __init__(
        self,
        runtime_root: Path | str,
        *,
        mi_live_path: Path | str = "/run/market-intelligence/latest.json",
        bf_cache_root: Path | str | None = None,
        state_root: Path | str | None = None,
        kline_cache: Any = None,
    ) -> None:
        self.runtime_root = Path(runtime_root)
        self.mi_live_path = Path(mi_live_path)
        self.bf_cache_root = Path(bf_cache_root) if bf_cache_root is not None else None
        self.state_root = (
            Path(state_root)
            if state_root is not None
            else self.runtime_root / "research/spot_v4_focused_position_intelligence_v1"
        )
        self.kline_cache = kline_cache or SPOT_KLINE_CACHE
        self.fuel_history = FocusedFuelHistoryStore(self.state_root / "fuel_history.jsonl")

    def build(
        self,
        position: Mapping[str, Any],
        *,
        market_price_snapshot: Mapping[str, Any] | None = None,
        now: datetime | None = None,
        include_candles: bool = True,
    ) -> dict[str, Any]:
        now = now or _utc_now()
        if now.tzinfo is None:
            raise FocusedPositionEvidenceError("NOW_TIMEZONE_REQUIRED")
        now = now.astimezone(timezone.utc)

        position_truth = _position_projection(position)
        symbol = position_truth["symbol"]

        opportunity = _source_for_symbol(
            self.runtime_root, key="opportunity", symbol=symbol, now=now
        )
        market_context = _source_for_symbol(
            self.runtime_root, key="market_context", symbol=symbol, now=now
        )
        qualification = _source_for_symbol(
            self.runtime_root, key="qualification", symbol=symbol, now=now
        )
        sonar = _source_for_symbol(
            self.runtime_root, key="sonar", symbol=symbol, now=now
        )
        external = _source_for_symbol(
            self.runtime_root, key="external", symbol=symbol, now=now
        )
        positioning = _source_for_symbol(
            self.runtime_root, key="positioning", symbol=symbol, now=now
        )
        mi_live = _mi_live_source(
            self.mi_live_path, symbol=symbol, now=now
        )
        market_price = _market_price_source(
            symbol=symbol,
            market_price_snapshot=market_price_snapshot,
            sonar=sonar,
            now=now,
        )
        market_reference = _market_reference(market_context, now=now)
        bf_reference = _bf_reference(
            self.bf_cache_root, symbol=symbol, now=now
        )
        candles = (
            _candle_sources(symbol=symbol, now=now, kline_cache=self.kline_cache)
            if include_candles
            else {
                interval: _envelope(
                    source_id=f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
                    provider_family="BINANCE_SPOT",
                    now=now,
                    reason="CANDLES_NOT_REQUESTED",
                    max_age_seconds=SOURCE_FRESHNESS_SECONDS["CANDLES"],
                )
                for interval in CANDLE_INTERVALS
            }
        )

        historical_rows = self.fuel_history.since(
            position_truth["focused_position_id"],
            entry_at=position_truth.get("entry_at"),
        )
        historical_fuel = _envelope(
            source_id="FPI_COMPACT_FUEL_HISTORY",
            provider_family="FPI",
            now=now,
            data=historical_rows if historical_rows else None,
            observed_at=_parse_time(historical_rows[-1].get("observed_at")) if historical_rows else None,
            reason=None if historical_rows else "NO_HISTORY_YET",
            source_path=str(self.fuel_history.path),
            force_status="FRESH" if historical_rows else None,
        )

        position_truth = build_position_truth(
            position_truth,
            market_price=market_price,
            candles=candles,
            historical_fuel=historical_fuel,
            now=now,
        )

        sources = [
            market_price,
            opportunity,
            market_context,
            qualification,
            sonar,
            external,
            mi_live,
            positioning,
            market_reference,
            bf_reference,
            *candles.values(),
            historical_fuel,
        ]
        data_quality = _data_quality(
            sources,
            market_price=market_price,
            candles=candles,
        )
        watch_evidence = _watch_evidence_projection(
            position_type=position_truth["position_type"],
            market_price=market_price,
            opportunity=opportunity,
            market_context=market_context,
            qualification=qualification,
            sonar=sonar,
            candles=candles,
            data_quality=data_quality,
        )
        if position_truth["position_type"] == "WATCH_ONLY":
            state_shadow = evaluate_watch_state(
                position_truth=position_truth,
                data_quality=data_quality,
                candles=candles,
                sonar=sonar,
                market_reference=market_reference,
                historical_fuel=historical_fuel,
                positioning=positioning,
                external_intelligence=external,
                now=now,
            )
        else:
            state_shadow = evaluate_shadow_state(
                position_truth=position_truth,
                data_quality=data_quality,
                candles=candles,
                sonar=sonar,
                market_reference=market_reference,
                historical_fuel=historical_fuel,
                positioning=positioning,
                external_intelligence=external,
                now=now,
            )
        source_summary = [
            {
                "source_id": source.get("source_id"),
                "provider_family": source.get("provider_family"),
                "status": source.get("status"),
                "reason": source.get("reason"),
                "observed_at": source.get("observed_at"),
                "age_seconds": source.get("age_seconds"),
            }
            for source in sources
        ]

        packet = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "built_at": _iso(now),
            "focused_position_id": position_truth["focused_position_id"],
            "symbol": symbol,
            "position_type": position_truth["position_type"],
            "position_truth": position_truth,
            "market_price": market_price,
            "bs_context": {
                "opportunity": opportunity,
                "market_context": market_context,
                "qualification": qualification,
            },
            "sonar": sonar,
            "external_intelligence": external,
            "mi_live": mi_live,
            "bs_positioning": positioning,
            "market_reference": market_reference,
            "bf_historical_reference": bf_reference,
            "candles": candles,
            "historical_fuel": historical_fuel,
            "observation_demand": {
                "active": True,
                "source_name": "SPOT_FOCUSED_POSITIONS",
                "priority_class": "CURRENT_MONITORED",
                "priority_hint": 20,
                "symbol": symbol,
                "independent_of_discovery_ranking": True,
            },
            "source_priority_contract": deepcopy(SOURCE_PRIORITY_CONTRACT),
            "source_summary": source_summary,
            "data_quality": data_quality,
            "watch_evidence": watch_evidence,
            "state_shadow": state_shadow,
            "recommendation": None,
            "state_engine_applied": position_truth["position_type"] != "WATCH_ONLY",
            "watch_intelligence_applied": position_truth["position_type"] == "WATCH_ONLY",
            "state_engine_shadow_only": True,
            "synthetic_evidence": False,
            "duplicate_derivatives_collector": False,
            "browser_binance_connections": 0,
            "authority": "USER_MANUAL_POSITION_ADVISORY",
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "canonical_telegram_signal_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        return packet

    def record_current_fuel(self, packet: Mapping[str, Any]) -> dict[str, Any]:
        if packet.get("model") != MODEL:
            raise FocusedPositionEvidenceError("EVIDENCE_PACKET_MODEL_INVALID")
        return self.fuel_history.record(packet)


__all__ = [
    "CANDLE_INTERVALS",
    "CANDLE_LIMIT",
    "DEMAND_MODEL",
    "FUEL_MODEL",
    "FocusedFuelHistoryStore",
    "FocusedPositionEvidenceAdapter",
    "FocusedPositionEvidenceError",
    "MODEL",
    "SCHEMA_VERSION",
    "SOURCE_PRIORITY_CONTRACT",
    "build_focused_demand",
    "write_focused_demand",
]
