#!/usr/bin/env python3
from __future__ import annotations

"""A2 Multi-Horizon Outcome Dataset V1.

Research-only builder for raw market-path outcomes after an immutable Canonical
READY decision. The builder intentionally ignores PAPER fill/exit/lifecycle
fields and recomputes price-path outcomes from Binance Spot closed 1m klines.

It has no trading decision authority.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import tempfile
import time
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_READY_FEED = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_canonical_bs_plan_ready_v1"
    / "ready_feed.json"
)
DEFAULT_STATE_ROOT = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_multi_horizon_outcome_dataset_v1"
)
HORIZONS: tuple[tuple[str, int], ...] = (
    ("1h", 1),
    ("3h", 3),
    ("6h", 6),
    ("12h", 12),
    ("24h", 24),
    ("48h", 48),
    ("72h", 72),
    ("5d", 120),
    ("7d", 168),
)
THRESHOLDS_PCT: tuple[int, ...] = (4, 10, 20, 30, 50, 80, 100, 150, 300, 500)
LANES = {"FAST", "MEDIUM", "SWING"}
BAR_INTERVAL_MS = 60_000
# Bounded, research-only healing of verified internal 1m cache holes. The shared
# per-provider budget limits extra Binance Kline requests across all symbols in
# one A2 incremental-refresh cycle.
MAX_INTERIOR_GAP_REQUESTS_PER_PROVIDER = 8
MAX_INTERIOR_GAP_BARS_PER_REQUEST = 1000

MUTATION_CONTRACT = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _ceil_minute(value: datetime) -> datetime:
    value = value.astimezone(UTC)
    floor = value.replace(second=0, microsecond=0)
    return floor if value == floor else floor + timedelta(minutes=1)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return _sha256_bytes(payload)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(dict(payload), handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
        tmp = Path(handle.name)
    os.replace(tmp, path)
    path.chmod(0o644)


def _atomic_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")
        tmp = Path(handle.name)
    os.replace(tmp, path)
    path.chmod(0o644)


def ready_rows(feed: Mapping[str, Any]) -> list[dict[str, Any]]:
    if str(feed.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        raise ValueError("READY_OWNER_MISMATCH")
    if str(feed.get("authority_mode") or "") != "CANONICAL_ACTIVE":
        raise ValueError("READY_AUTHORITY_NOT_CANONICAL_ACTIVE")
    raw = feed.get("signals")
    if not isinstance(raw, list):
        raise ValueError("READY_SIGNALS_MISSING")
    return [dict(row) for row in raw if isinstance(row, Mapping)]


def extract_anchor(row: Mapping[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    plan = row.get("plan") if isinstance(row.get("plan"), Mapping) else {}
    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}

    signal_id = str(row.get("signal_id") or "")
    opportunity_id = str(row.get("opportunity_id") or "")
    generation_id = str(row.get("generation_id") or "")
    symbol = str(row.get("symbol") or plan.get("symbol") or "").upper()
    side = str(row.get("side") or plan.get("side") or "").upper()
    lane = str(plan.get("lane") or "").upper()
    ready_at = _parse_dt(row.get("ready_at"))
    entry = _float(entry_plan.get("entry_reference"))

    if not signal_id.startswith("BSP-"):
        return None, "SIGNAL_ID_INVALID"
    if not opportunity_id:
        return None, "OPPORTUNITY_ID_MISSING"
    if not generation_id:
        return None, "GENERATION_ID_MISSING"
    if not symbol.endswith("USDT"):
        return None, "SYMBOL_INVALID"
    if side != "LONG":
        return None, "SIDE_UNSUPPORTED"
    if lane not in LANES:
        return None, "LANE_INVALID"
    if ready_at is None:
        return None, "READY_AT_INVALID"
    if entry is None or entry <= 0:
        return None, "ENTRY_REFERENCE_INVALID"
    if row.get("canonical_ready") is not True or plan.get("canonical_ready") is not True:
        return None, "NOT_CANONICAL_READY"
    if row.get("immutable") is not True or plan.get("immutable") is not True:
        return None, "PLAN_NOT_IMMUTABLE"
    if str(row.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        return None, "ROW_READY_OWNER_MISMATCH"
    if str(plan.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        return None, "PLAN_READY_OWNER_MISMATCH"

    return {
        "signal_id": signal_id,
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "plan_hash": row.get("plan_hash"),
        "symbol": symbol,
        "side": side,
        "lane": lane,
        "strategy": plan.get("strategy"),
        "profile": plan.get("profile"),
        "ready_at": _iso(ready_at),
        "decision_at": _iso(ready_at),
        "entry_reference": entry,
        "anchor_policy": "CANONICAL_READY_ENTRY_REFERENCE",
        "first_full_bar_at": _iso(_ceil_minute(ready_at)),
    }, None


def _bar_from_kline(raw: list[Any]) -> dict[str, Any] | None:
    if not isinstance(raw, list) or len(raw) < 7:
        return None
    try:
        open_ms = int(raw[0])
        high = float(raw[2])
        low = float(raw[3])
        close = float(raw[4])
        close_ms = int(raw[6])
    except (TypeError, ValueError):
        return None
    if min(high, low, close) <= 0:
        return None
    return {
        "open_ms": open_ms,
        "close_ms": close_ms,
        "high": high,
        "low": low,
        "close": close,
    }


def fetch_binance_1m(
    symbol: str,
    start_at: datetime,
    end_at: datetime,
    *,
    api_base: str = "https://api.binance.com",
    timeout: float = 15.0,
    sleep_seconds: float = 0.02,
) -> list[dict[str, Any]]:
    """Fetch closed 1m Spot klines in [start_at, end_at)."""
    cursor_ms = int(start_at.timestamp() * 1000)
    end_ms = int(end_at.timestamp() * 1000)
    rows: list[dict[str, Any]] = []

    while cursor_ms < end_ms:
        params = urlencode(
            {
                "symbol": symbol,
                "interval": "1m",
                "startTime": cursor_ms,
                "endTime": end_ms - 1,
                "limit": 1000,
            }
        )
        request = Request(
            f"{api_base.rstrip('/')}/api/v3/klines?{params}",
            headers={"User-Agent": "bottrade-spot-a2-research/1.0"},
        )
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise RuntimeError(f"BINANCE_KLINES_NON_LIST:{symbol}")

        parsed = [bar for raw in payload if (bar := _bar_from_kline(raw)) is not None]
        if not parsed:
            break
        rows.extend(parsed)
        next_cursor = parsed[-1]["open_ms"] + BAR_INTERVAL_MS
        if next_cursor <= cursor_ms:
            raise RuntimeError(f"BINANCE_KLINES_CURSOR_STALLED:{symbol}")
        cursor_ms = next_cursor
        if len(payload) < 1000:
            break
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    # Binance may return duplicate boundary rows under retries; normalize.
    unique = {int(row["open_ms"]): row for row in rows}
    return [unique[key] for key in sorted(unique)]


def _window_bars(
    bars: Iterable[Mapping[str, Any]],
    *,
    start_at: datetime,
    end_at: datetime,
) -> list[dict[str, Any]]:
    start_ms = int(start_at.timestamp() * 1000)
    end_ms = int(end_at.timestamp() * 1000)
    result = [
        dict(row)
        for row in bars
        if int(row.get("open_ms") or -1) >= start_ms
        and int(row.get("close_ms") or 10**30) < end_ms
    ]
    result.sort(key=lambda row: int(row["open_ms"]))
    return result


def _coverage(
    rows: list[Mapping[str, Any]],
    *,
    start_at: datetime,
    end_at: datetime,
) -> dict[str, Any]:
    expected = max(0, int((end_at - start_at).total_seconds() // 60))
    observed = len({int(row["open_ms"]) for row in rows})
    ratio = (observed / expected) if expected else 1.0
    return {
        "expected_closed_bars": expected,
        "observed_closed_bars": observed,
        "coverage_ratio": round(ratio, 6),
        "complete": expected > 0 and observed == expected,
    }


def _path_metrics(rows: list[Mapping[str, Any]], entry: float) -> dict[str, Any]:
    if not rows:
        return {
            "mfe_pct": None,
            "mae_pct": None,
            "close_return_pct": None,
            "max_high": None,
            "min_low": None,
            "last_close": None,
        }
    max_high = max(float(row["high"]) for row in rows)
    min_low = min(float(row["low"]) for row in rows)
    last_close = float(rows[-1]["close"])
    return {
        "mfe_pct": round((max_high / entry - 1.0) * 100.0, 8),
        "mae_pct": round((min_low / entry - 1.0) * 100.0, 8),
        "close_return_pct": round((last_close / entry - 1.0) * 100.0, 8),
        "max_high": max_high,
        "min_low": min_low,
        "last_close": last_close,
    }


def compute_outcome_row(
    anchor: Mapping[str, Any],
    bars: list[Mapping[str, Any]],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    ready_at = _parse_dt(anchor.get("ready_at"))
    first_full = _parse_dt(anchor.get("first_full_bar_at"))
    entry = _float(anchor.get("entry_reference"))
    if ready_at is None or first_full is None or entry is None or entry <= 0:
        raise ValueError("ANCHOR_INVALID")

    max_end = ready_at + timedelta(hours=168)
    available_end = min(evaluated_at, max_end)
    available_rows = _window_bars(bars, start_at=first_full, end_at=available_end)
    last_available_close_at = (
        datetime.fromtimestamp(int(available_rows[-1]["close_ms"]) / 1000.0, tz=UTC)
        if available_rows
        else None
    )

    horizons: dict[str, Any] = {}
    for label, hours in HORIZONS:
        horizon_end = ready_at + timedelta(hours=hours)
        measurement_end = min(evaluated_at, horizon_end)
        rows = _window_bars(bars, start_at=first_full, end_at=measurement_end)
        mature = evaluated_at >= horizon_end
        coverage = _coverage(rows, start_at=first_full, end_at=measurement_end)
        complete = bool(mature and coverage["complete"])
        if mature:
            state = "MATURE_COMPLETE" if complete else "MATURE_INCOMPLETE"
        else:
            state = "PARTIAL"
        horizons[label] = {
            "hours": hours,
            "end_at": _iso(horizon_end),
            "state": state,
            "mature": mature,
            "data_complete": complete,
            **coverage,
            **_path_metrics(rows, entry),
        }

    threshold_hits: dict[str, Any] = {}
    seven_day_complete = bool(horizons["7d"]["data_complete"])
    for pct in THRESHOLDS_PCT:
        level = entry * (1.0 + pct / 100.0)
        hit = next((row for row in available_rows if float(row["high"]) >= level), None)
        if hit is not None:
            hit_close = datetime.fromtimestamp(int(hit["close_ms"]) / 1000.0, tz=UTC)
            elapsed = max(0.0, (hit_close - ready_at).total_seconds() / 60.0)
            status = "HIT"
            hit_at = _iso(hit_close)
            elapsed_value = round(elapsed, 6)
        elif evaluated_at >= max_end and seven_day_complete:
            status = "NOT_HIT_7D"
            hit_at = None
            elapsed_value = None
        elif evaluated_at >= max_end:
            status = "UNRESOLVED_DATA_INCOMPLETE"
            hit_at = None
            elapsed_value = None
        else:
            status = "PENDING_7D"
            hit_at = None
            elapsed_value = None
        threshold_hits[f"plus_{pct}pct"] = {
            "threshold_pct": pct,
            "price": round(level, 12),
            "status": status,
            "first_hit_bar_close_at": hit_at,
            "time_to_hit_bar_close_min": elapsed_value,
        }

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "identity": {
            "signal_id": anchor.get("signal_id"),
            "opportunity_id": anchor.get("opportunity_id"),
            "generation_id": anchor.get("generation_id"),
            "plan_hash": anchor.get("plan_hash"),
            "symbol": anchor.get("symbol"),
        },
        "decision": {
            "side": anchor.get("side"),
            "lane": anchor.get("lane"),
            "strategy": anchor.get("strategy"),
            "profile": anchor.get("profile"),
            "ready_at": anchor.get("ready_at"),
            "entry_reference": entry,
            "anchor_policy": anchor.get("anchor_policy"),
            "first_full_bar_at": anchor.get("first_full_bar_at"),
        },
        "outcome_source": {
            "provider": "BINANCE_SPOT_PUBLIC",
            "instrument": str(anchor.get("symbol")),
            "interval": "1m",
            "closed_bar_only": True,
            "first_partial_minute_excluded": True,
            "exit_policy_independent": True,
            "paper_fill_read": False,
            "paper_lifecycle_read": False,
        },
        "evaluated_at": _iso(evaluated_at),
        "available_age_hours": round(
            max(0.0, (evaluated_at - ready_at).total_seconds() / 3600.0), 6
        ),
        "last_available_bar_close_at": _iso(last_available_close_at)
        if last_available_close_at
        else None,
        "horizons": horizons,
        "thresholds": threshold_hits,
    }
    result["row_sha256"] = _sha256_json(result)
    return result


def _read_bar_cache(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and value.get("open_ms") is not None:
            rows.append(dict(value))
    unique = {int(row["open_ms"]): row for row in rows}
    return [unique[key] for key in sorted(unique)]


def _write_bar_cache(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    unique = {int(row["open_ms"]): dict(row) for row in rows}
    _atomic_jsonl(path, [unique[key] for key in sorted(unique)])


def cached_binance_1m_provider(
    cache_root: Path,
    *,
    api_base: str = "https://api.binance.com",
    timeout: float = 15.0,
    sleep_seconds: float = 0.02,
    fetcher: Callable[..., list[dict[str, Any]]] | None = None,
) -> Callable[[str, datetime, datetime], list[dict[str, Any]]]:
    """Return a resumable provider backed by a local per-symbol 1m cache.

    Incremental policy:
    - cold cache: fetch the requested window;
    - warm cache: fetch only missing left/right tails;
    - never re-download the already covered middle range.

    Internal historical gaps are intentionally not fabricated. Coverage checks
    remain responsible for classifying an incomplete mature horizon.
    """
    cache_root.mkdir(parents=True, exist_ok=True)
    effective_fetcher = fetcher or fetch_binance_1m
    interior_gap_requests = 0

    def provider(symbol: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        nonlocal interior_gap_requests
        if end <= start:
            return []
        cache_path = cache_root / f"{symbol.upper()}.jsonl"
        cached = _read_bar_cache(cache_path)
        start_ms = int(start.timestamp() * 1000)
        end_ms = int(end.timestamp() * 1000)
        fetched_any = False

        if not cached:
            fetched = effective_fetcher(
                symbol,
                start,
                end,
                api_base=api_base,
                timeout=timeout,
                sleep_seconds=sleep_seconds,
            )
            cached = [*fetched]
            fetched_any = bool(fetched)
        else:
            first_open_ms = int(cached[0]["open_ms"])
            last_open_ms = int(cached[-1]["open_ms"])
            last_close_ms = int(cached[-1]["close_ms"])

            if first_open_ms > start_ms:
                left_end_ms = min(first_open_ms, end_ms)
                if left_end_ms > start_ms:
                    fetched = effective_fetcher(
                        symbol,
                        start,
                        datetime.fromtimestamp(left_end_ms / 1000.0, tz=UTC),
                        api_base=api_base,
                        timeout=timeout,
                        sleep_seconds=sleep_seconds,
                    )
                    cached = [*fetched, *cached]
                    fetched_any = fetched_any or bool(fetched)

            if last_close_ms < end_ms - 1:
                right_start_ms = max(start_ms, last_open_ms + BAR_INTERVAL_MS)
                if right_start_ms < end_ms:
                    fetched = effective_fetcher(
                        symbol,
                        datetime.fromtimestamp(right_start_ms / 1000.0, tz=UTC),
                        end,
                        api_base=api_base,
                        timeout=timeout,
                        sleep_seconds=sleep_seconds,
                    )
                    cached = [*cached, *fetched]
                    fetched_any = fetched_any or bool(fetched)

        # A warm cache may contain an interior hole even when both tails are
        # current. Heal at most one missing span per symbol, with a shared,
        # bounded request budget for the entire provider lifetime. Any absent
        # candles remain absent and fail the existing completeness gate.
        if cached and interior_gap_requests < MAX_INTERIOR_GAP_REQUESTS_PER_PROVIDER:
            # Sort in place; avoid a second full cache list near the 512MiB cap.
            cached.sort(key=lambda row: int(row["open_ms"]))
            for idx in range(1, len(cached)):
                left, right = cached[idx - 1], cached[idx]
                gap_start_ms = max(start_ms, int(left["open_ms"]) + BAR_INTERVAL_MS)
                gap_stop_ms = min(
                    end_ms,
                    int(right["open_ms"]),
                    gap_start_ms + MAX_INTERIOR_GAP_BARS_PER_REQUEST * BAR_INTERVAL_MS,
                )
                if gap_stop_ms <= gap_start_ms:
                    continue
                interior_gap_requests += 1
                fetched_gap = effective_fetcher(
                    symbol,
                    datetime.fromtimestamp(gap_start_ms / 1000.0, tz=UTC),
                    datetime.fromtimestamp(gap_stop_ms / 1000.0, tz=UTC),
                    api_base=api_base,
                    timeout=timeout,
                    sleep_seconds=sleep_seconds,
                )
                # Never fabricate candles or accept returned bars outside the
                # requested closed-minute window.
                valid_gap = [
                    dict(row) for row in fetched_gap
                    if gap_start_ms <= int(row["open_ms"]) < gap_stop_ms
                    and int(row["close_ms"]) < gap_stop_ms
                ]
                if valid_gap:
                    cached.extend(valid_gap)
                    fetched_any = True
                break

        if fetched_any:
            _write_bar_cache(cache_path, cached)
            cached = _read_bar_cache(cache_path)

        return _window_bars(cached, start_at=start, end_at=end)

    return provider


BarProvider = Callable[[str, datetime, datetime], list[dict[str, Any]]]


def build_dataset(
    feed: Mapping[str, Any],
    *,
    evaluated_at: datetime,
    bar_provider: BarProvider,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_rows = ready_rows(feed)
    anchors: list[dict[str, Any]] = []
    exclusions: Counter[str] = Counter()
    for raw in raw_rows:
        anchor, reason = extract_anchor(raw)
        if anchor is None:
            exclusions[str(reason or "UNKNOWN")] += 1
        else:
            anchors.append(anchor)

    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for anchor in anchors:
        by_symbol[str(anchor["symbol"])].append(anchor)

    dataset: list[dict[str, Any]] = []
    fetch_errors: dict[str, str] = {}
    for symbol in sorted(by_symbol):
        symbol_rows = by_symbol[symbol]
        start_at = min(_parse_dt(row["first_full_bar_at"]) for row in symbol_rows)
        end_at = min(
            evaluated_at,
            max(_parse_dt(row["ready_at"]) + timedelta(hours=168) for row in symbol_rows),
        )
        if start_at is None or end_at <= start_at:
            fetch_errors[symbol] = "INVALID_FETCH_WINDOW"
            continue
        try:
            bars = bar_provider(symbol, start_at, end_at)
        except Exception as exc:  # Research dataset must report, never fabricate.
            fetch_errors[symbol] = f"{type(exc).__name__}:{exc}"
            continue
        for anchor in symbol_rows:
            dataset.append(
                compute_outcome_row(anchor, bars, evaluated_at=evaluated_at)
            )

    dataset.sort(
        key=lambda row: (
            str(row["decision"]["ready_at"]),
            str(row["identity"]["signal_id"]),
        )
    )

    lane_counts = Counter(str(row["decision"]["lane"]) for row in dataset)
    horizon_summary: dict[str, Any] = {}
    for label, _hours in HORIZONS:
        complete_rows = [
            row for row in dataset if row["horizons"][label]["data_complete"] is True
        ]
        mfes = [
            float(row["horizons"][label]["mfe_pct"])
            for row in complete_rows
            if row["horizons"][label]["mfe_pct"] is not None
        ]
        maes = [
            float(row["horizons"][label]["mae_pct"])
            for row in complete_rows
            if row["horizons"][label]["mae_pct"] is not None
        ]
        horizon_summary[label] = {
            "mature_complete": len(complete_rows),
            "mature_incomplete": sum(
                row["horizons"][label]["state"] == "MATURE_INCOMPLETE"
                for row in dataset
            ),
            "partial": sum(row["horizons"][label]["state"] == "PARTIAL" for row in dataset),
            "median_mfe_pct": round(statistics.median(mfes), 8) if mfes else None,
            "median_mae_pct": round(statistics.median(maes), 8) if maes else None,
        }

    threshold_summary: dict[str, Any] = {}
    for pct in THRESHOLDS_PCT:
        key = f"plus_{pct}pct"
        states = Counter(str(row["thresholds"][key]["status"]) for row in dataset)
        hit_times = [
            float(row["thresholds"][key]["time_to_hit_bar_close_min"])
            for row in dataset
            if row["thresholds"][key]["time_to_hit_bar_close_min"] is not None
        ]
        threshold_summary[key] = {
            "hit": states["HIT"],
            "not_hit_7d": states["NOT_HIT_7D"],
            "pending_7d": states["PENDING_7D"],
            "unresolved_data_incomplete": states["UNRESOLVED_DATA_INCOMPLETE"],
            "median_time_to_hit_bar_close_min": (
                round(statistics.median(hit_times), 6) if hit_times else None
            ),
        }

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(evaluated_at),
        "source_ready_owner": feed.get("ready_owner"),
        "source_signal_count": len(raw_rows),
        "eligible_anchor_count": len(anchors),
        "dataset_row_count": len(dataset),
        "unique_symbol_count": len({row["identity"]["symbol"] for row in dataset}),
        "excluded_count": sum(exclusions.values()),
        "exclusions": dict(sorted(exclusions.items())),
        "fetch_error_symbol_count": len(fetch_errors),
        "fetch_errors": fetch_errors,
        "lane_counts": dict(sorted(lane_counts.items())),
        "horizons": horizon_summary,
        "thresholds": threshold_summary,
        "research_only": True,
        "outcome_independent_of_exit_policy": True,
        **MUTATION_CONTRACT,
    }
    return dataset, summary


def run(
    *,
    ready_feed_path: Path,
    state_root: Path,
    evaluated_at: datetime,
    source_git_sha: str | None,
    api_base: str,
    timeout: float,
    sleep_seconds: float,
    cache_root: Path | None = None,
) -> dict[str, Any]:
    raw_bytes = ready_feed_path.read_bytes()
    feed = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(feed, dict):
        raise ValueError("READY_FEED_OBJECT_REQUIRED")

    effective_cache_root = cache_root or (state_root / "cache" / "binance_spot_1m")
    provider = cached_binance_1m_provider(
        effective_cache_root,
        api_base=api_base,
        timeout=timeout,
        sleep_seconds=sleep_seconds,
    )

    dataset, summary = build_dataset(
        feed,
        evaluated_at=evaluated_at,
        bar_provider=provider,
    )
    summary["source_ready_feed"] = str(ready_feed_path)
    summary["source_ready_feed_sha256"] = _sha256_bytes(raw_bytes)
    summary["source_git_sha"] = source_git_sha
    summary["dataset_sha256"] = _sha256_json(dataset)
    summary["bar_cache_root"] = str(effective_cache_root)
    summary["bar_cache_policy"] = "RESUMABLE_LOCAL_PER_SYMBOL_JSONL"
    summary["horizon_contract"] = {
        "FAST": {"capture_horizon": "0-6h", "research_objective_pct": "20-50"},
        "MEDIUM": {"capture_horizon": "~1-2d", "research_objective_pct": "80-150"},
        "SWING": {"capture_horizon": "<=7d", "research_objective_pct": "300-500"},
        "objective_bands_are_hard_gates": False,
    }

    _atomic_jsonl(state_root / "dataset.jsonl", dataset)
    _atomic_json(state_root / "latest_summary.json", summary)
    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso(evaluated_at),
        "dataset_path": str(state_root / "dataset.jsonl"),
        "summary_path": str(state_root / "latest_summary.json"),
        "dataset_row_count": len(dataset),
        "dataset_sha256": summary["dataset_sha256"],
        "source_ready_feed_sha256": summary["source_ready_feed_sha256"],
        "source_git_sha": source_git_sha,
        **MUTATION_CONTRACT,
    }
    _atomic_json(state_root / "manifest.json", manifest)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ready-feed", type=Path, default=DEFAULT_READY_FEED)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--evaluated-at", default=None)
    parser.add_argument("--source-git-sha", default=None)
    parser.add_argument("--api-base", default="https://api.binance.com")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--sleep-seconds", type=float, default=0.02)
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=None,
        help="Optional persistent 1m bar cache root; defaults under state-root.",
    )
    args = parser.parse_args()

    evaluated_at = _parse_dt(args.evaluated_at) if args.evaluated_at else datetime.now(UTC)
    if evaluated_at is None:
        raise SystemExit("EVALUATED_AT_INVALID")

    summary = run(
        ready_feed_path=args.ready_feed,
        state_root=args.state_root,
        evaluated_at=evaluated_at,
        source_git_sha=args.source_git_sha,
        api_base=args.api_base,
        timeout=args.timeout,
        sleep_seconds=max(0.0, args.sleep_seconds),
        cache_root=args.cache_root,
    )
    print(
        "A2_MULTI_HORIZON_OUTCOME_DATASET="
        + json.dumps(summary, ensure_ascii=False, sort_keys=True)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
