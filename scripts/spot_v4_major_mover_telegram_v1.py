#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 major-mover Telegram research sidecar.

This sidecar ranks only candidates already present in Spot V4 WATCH / ARMED /
READY state.  It does not create candidates, READY, orders, targets, or trading
policy.  Technical context is read from the already-populated Spot V4 frame
cache.  The only market request is one Binance Spot 24h ticker snapshot per
cycle; there are no per-symbol kline requests.

The +50% and +100% values are heuristic ranking scores, NOT calibrated
probabilities.
"""

import argparse
import fcntl
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping, Optional
import urllib.parse
import urllib.request

from screener_v33 import high_mover_telegram as hm
from screener_v33.spot_v4.incremental_generation_frame_cache_v1 import _load_cache


MODEL = "SPOT_V4_MAJOR_MOVER_TELEGRAM_V1"
SCHEMA_VERSION = "1.0.0"
OBSERVABILITY_SCHEMA_VERSION = "1.0.0"
CLASSIFICATION = "RESEARCH_HEURISTIC_NOT_CALIBRATED_PROBABILITY"
TOPIC_TITLE = "🟣 POTENSI KENAIKAN BESAR"
BINANCE = "https://api.binance.com"

PRODUCTION_MUTATION = False
STRATEGY_MUTATION = "NO"
READY_MUTATION = "NO"
RANKING_MUTATION = "NO"
EXECUTION_EFFECT = "NONE"
MI_MUTATION = "NO"
CANONICAL_TELEGRAM_MUTATION = "NO"
PUBLIC_MARKET_FETCH = "ONE_24H_TICKER_PER_CYCLE"
KLINE_MARKET_FETCH = "NO"

STATE_PRIORITY = {
    "V4_SHADOW_READY": 100,
    "V4_READY_CANDIDATE_SHADOW": 95,
    "V4_ARMED": 88,
    "V4_ARMED_SHADOW": 86,
    "V4_WATCH_CONFIRMATION": 72,
    "V4_WATCH": 58,
    "V4_BLOCKED_CURRENT_GENERATION": 35,
    "V4_READY_STALE_NOT_FROZEN": 10,
}
ALLOWED_STATES = frozenset(STATE_PRIORITY)
ACTIVE_STATES = frozenset(
    {
        "V4_SHADOW_READY",
        "V4_READY_CANDIDATE_SHADOW",
        "V4_ARMED",
        "V4_ARMED_SHADOW",
        "V4_WATCH_CONFIRMATION",
        "V4_WATCH",
    }
)
BLOCKED_STATES = frozenset(
    {
        "V4_BLOCKED_CURRENT_GENERATION",
        "V4_READY_STALE_NOT_FROZEN",
    }
)
STATE_ALIASES = {
    "SHADOW_READY": "V4_SHADOW_READY",
    "READY_CANDIDATE": "V4_READY_CANDIDATE_SHADOW",
    "READY_CANDIDATE_SHADOW": "V4_READY_CANDIDATE_SHADOW",
    "ARMED": "V4_ARMED",
    "ARMED_SHADOW": "V4_ARMED_SHADOW",
    "WATCH_CONFIRMATION": "V4_WATCH_CONFIRMATION",
    "WATCH": "V4_WATCH",
    "BLOCKED": "V4_BLOCKED_CURRENT_GENERATION",
    "BLOCKED_CURRENT_GENERATION": "V4_BLOCKED_CURRENT_GENERATION",
    "READY_STALE": "V4_READY_STALE_NOT_FROZEN",
    "READY_STALE_NOT_FROZEN": "V4_READY_STALE_NOT_FROZEN",
}


def clamp(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.0
    return max(0.0, min(100.0, number))


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def parse_dt(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def normalize_symbol(value: Any) -> Optional[str]:
    if not value:
        return None
    symbol = str(value).upper().replace("/", "").replace("-", "")
    return symbol if symbol.endswith("USDT") else None


def display_symbol(symbol: Any) -> str:
    raw = str(symbol or "").upper()
    return f"{raw[:-4]}/USDT" if raw.endswith("USDT") else raw


def normalize_state(value: Any) -> Optional[str]:
    raw = str(value or "").upper().strip()
    if not raw:
        return None
    if raw in ALLOWED_STATES:
        return raw
    if raw.startswith("V4_"):
        return STATE_ALIASES.get(raw[3:])
    return STATE_ALIASES.get(raw)


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    os.fchmod(fd, 0o660)
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(dict(payload), handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass


def load_json_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(
            path.read_text(
                encoding="utf-8",
            )
        )
    except (
        OSError,
        json.JSONDecodeError,
    ):
        return {}

    if not isinstance(
        payload,
        Mapping,
    ):
        return {}

    return dict(payload)


def append_jsonl(
    path: Path,
    payload: Mapping[str, Any],
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    line = (
        json.dumps(
            dict(payload),
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )
        + "\n"
    ).encode("utf-8")

    fd = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_APPEND,
        0o640,
    )

    try:
        fcntl.flock(
            fd,
            fcntl.LOCK_EX,
        )

        view = memoryview(line)

        while view:
            written = os.write(
                fd,
                view,
            )

            if written <= 0:
                raise OSError(
                    "JSONL_APPEND_SHORT_WRITE"
                )

            view = view[
                written:
            ]

        os.fsync(fd)

    finally:
        try:
            fcntl.flock(
                fd,
                fcntl.LOCK_UN,
            )
        finally:
            os.close(fd)


def shortlist_identity(
    row: Mapping[str, Any],
) -> tuple[str, str]:
    return (
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        ),
        str(
            row.get("generation_id")
            or ""
        ),
    )


def history_projection(
    row: Mapping[str, Any],
) -> dict[str, Any]:
    tech = row.get("tech")

    if not isinstance(
        tech,
        Mapping,
    ):
        tech = {}

    t15 = tech.get("15m")

    if not isinstance(
        t15,
        Mapping,
    ):
        t15 = {}

    return {
        "symbol":
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol"),

        "generation_id":
            row.get("generation_id"),

        "state":
            row.get("state"),

        "source":
            row.get("source"),

        "when":
            row.get("when"),

        "age_min":
            row.get("age_min"),

        "trigger":
            row.get("trigger"),

        "freshness":
            row.get("freshness"),

        "change_24h_pct":
            row.get("change_24h_pct"),

        "last_price":
            row.get("last_price"),

        "quote_volume_24h":
            row.get("quote_volume_24h"),

        "p50_label":
            row.get("p50_label"),

        "p50_score":
            row.get("p50_score"),

        "p100_label":
            row.get("p100_label"),

        "p100_score":
            row.get("p100_score"),

        "major_mover_score":
            row.get("major_mover_score"),

        "flow":
            row.get("flow"),

        "flow_score":
            row.get("flow_score"),

        "chase":
            row.get("chase"),

        "chase_score":
            row.get("chase_score"),

        "move_consumed":
            row.get("move_consumed"),

        "remaining_edge":
            row.get("remaining_edge"),

        "action":
            row.get("action"),

        "rsi15":
            t15.get("rsi14"),

        "volume_accel_15m":
            t15.get(
                "volume_accel_ratio"
            ),
    }


def drop_reason_text(reason: str) -> str:
    mapping = {
        "GENERATION_REPLACED":
            "generation lama diganti lifecycle baru",

        "STATE_BLOCKED":
            "state berubah BLOCKED",

        "STATE_STALE":
            "state berubah STALE",

        "STATE_NOT_ACTIVE":
            "state tidak lagi aktif",

        "CANDIDATE_NOT_PRESENT":
            "candidate tidak lagi ada pada current lifecycle",

        "CACHE_MISSING":
            "frame cache lokal tidak tersedia",

        "CACHE_ERROR":
            "frame cache gagal dianalisis",

        "MARKET_TICKER_MISSING":
            "ticker market tidak tersedia",

        "MARKET_PRICE_INVALID":
            "harga market tidak valid",

        "MARKET_LIQUIDITY_BELOW_MIN":
            "likuiditas turun di bawah minimum",

        "RANK_DISPLACED_PREFILTER":
            "tergeser pada prefilter top-60",

        "FRESHNESS_EXPIRED":
            "freshness melewati batas shortlist",

        "CHASE_HIGH":
            "risiko kejar menjadi tinggi",

        "FLOW_BELOW_MIN":
            "flow turun di bawah minimum",

        "P50_BELOW_ELIGIBILITY":
            "skor +50% tidak lagi memenuhi filter",

        "P100_BELOW_ELIGIBILITY":
            "skor +100% tidak lagi memenuhi filter",

        "RANK_DISPLACED_TOP_N":
            "tergeser kandidat dengan ranking lebih tinggi",

        "NOT_ANALYZED":
            "candidate tidak mencapai technical evaluation",
    }

    return mapping.get(
        reason,
        reason,
    )


def drop_action(reason: str) -> str:
    if reason in {
        "STATE_BLOCKED",
        "STATE_STALE",
        "CHASE_HIGH",
    }:
        return "JANGAN KEJAR"

    if reason in {
        "GENERATION_REPLACED",
        "FRESHNESS_EXPIRED",
        "CANDIDATE_NOT_PRESENT",
        "STATE_NOT_ACTIVE",
    }:
        return (
            "TUNGGU STRUKTUR / GENERATION BARU"
        )

    if reason in {
        "CACHE_MISSING",
        "CACHE_ERROR",
        "MARKET_TICKER_MISSING",
        "MARKET_PRICE_INVALID",
    }:
        return "TUNGGU DATA VALID"

    if (
        reason
        == "MARKET_LIQUIDITY_BELOW_MIN"
    ):
        return (
            "BUKAN PRIORITAS — LIKUIDITAS RENDAH"
        )

    return (
        "PANTAU ULANG JIKA MASUK SHORTLIST"
    )


def classify_drop_reason(
    previous: Mapping[str, Any],
    current_candidate: Optional[
        Mapping[str, Any]
    ],
    *,
    cache_eligible_symbols: set[str],
    pre_symbols: set[str],
    results_by_symbol: Mapping[
        str,
        Mapping[str, Any],
    ],
    cache_error_by_symbol: Mapping[
        str,
        str,
    ],
    ticker: Optional[
        Mapping[
            str,
            Mapping[str, Any],
        ]
    ] = None,
) -> tuple[str, list[str]]:
    symbol = str(
        normalize_symbol(
            previous.get("symbol")
        )
        or previous.get("symbol")
        or ""
    )

    if not current_candidate:
        return (
            "CANDIDATE_NOT_PRESENT",
            [],
        )

    previous_generation = str(
        previous.get("generation_id")
        or ""
    )

    current_generation = str(
        current_candidate.get(
            "generation_id"
        )
        or ""
    )

    current_state = str(
        current_candidate.get("state")
        or ""
    )

    if (
        previous_generation
        and current_generation
        and previous_generation
        != current_generation
    ):
        secondary = []

        if (
            current_state
            == "V4_BLOCKED_CURRENT_GENERATION"
        ):
            secondary.append(
                "STATE_BLOCKED"
            )

        elif (
            current_state
            == "V4_READY_STALE_NOT_FROZEN"
        ):
            secondary.append(
                "STATE_STALE"
            )

        elif (
            current_state
            not in ACTIVE_STATES
        ):
            secondary.append(
                "STATE_NOT_ACTIVE"
            )

        return (
            "GENERATION_REPLACED",
            secondary,
        )

    if (
        current_state
        == "V4_BLOCKED_CURRENT_GENERATION"
    ):
        return (
            "STATE_BLOCKED",
            [],
        )

    if (
        current_state
        == "V4_READY_STALE_NOT_FROZEN"
    ):
        return (
            "STATE_STALE",
            [],
        )

    if current_state not in ACTIVE_STATES:
        return (
            "STATE_NOT_ACTIVE",
            [],
        )

    if symbol not in cache_eligible_symbols:
        return (
            "CACHE_MISSING",
            [],
        )

    if symbol not in pre_symbols:
        market = (
            ticker.get(symbol)
            if isinstance(
                ticker,
                Mapping,
            )
            else None
        )

        if not isinstance(
            market,
            Mapping,
        ):
            return (
                "MARKET_TICKER_MISSING",
                [],
            )

        last = safe_float(
            market.get("lastPrice")
        )

        quote_volume = safe_float(
            market.get("quoteVolume")
        )

        if last <= 0:
            return (
                "MARKET_PRICE_INVALID",
                [],
            )

        if quote_volume < 250_000:
            return (
                "MARKET_LIQUIDITY_BELOW_MIN",
                [],
            )

        # Same market predicates as market_prefilter() passed.
        # Therefore absence from `pre` means max_market_scan ranking
        # truncation, not invalid market data.
        return (
            "RANK_DISPLACED_PREFILTER",
            [],
        )

    if symbol in cache_error_by_symbol:
        return (
            "CACHE_ERROR",
            [
                cache_error_by_symbol[
                    symbol
                ]
            ],
        )

    evaluation = results_by_symbol.get(
        symbol
    )

    if not isinstance(
        evaluation,
        Mapping,
    ):
        return (
            "NOT_ANALYZED",
            [],
        )

    if (
        evaluation.get("freshness")
        not in {
            "SEGAR",
            "MASIH_LAYAK",
        }
    ):
        return (
            "FRESHNESS_EXPIRED",
            [],
        )

    if (
        evaluation.get("chase")
        in {
            "TINGGI",
            "SANGAT_TINGGI",
        }
    ):
        return (
            "CHASE_HIGH",
            [],
        )

    p50_label = evaluation.get(
        "p50_label"
    )

    p100_label = evaluation.get(
        "p100_label"
    )

    flow_score = safe_float(
        evaluation.get(
            "flow_score"
        )
    )

    eligible50 = (
        p50_label
        in {
            "TINGGI",
            "SEDANG-TINGGI",
        }
        and flow_score >= 58
    )

    eligible100 = (
        p100_label
        in {
            "TINGGI",
            "SEDANG",
        }
    )

    if not (
        eligible50
        or eligible100
    ):
        failed = []

        if (
            p50_label
            not in {
                "TINGGI",
                "SEDANG-TINGGI",
            }
        ):
            failed.append(
                "P50_BELOW_ELIGIBILITY"
            )

        if flow_score < 58:
            failed.append(
                "FLOW_BELOW_MIN"
            )

        if (
            p100_label
            not in {
                "TINGGI",
                "SEDANG",
            }
        ):
            failed.append(
                "P100_BELOW_ELIGIBILITY"
            )

        if (
            p50_label
            in {
                "TINGGI",
                "SEDANG-TINGGI",
            }
            and flow_score < 58
        ):
            primary = "FLOW_BELOW_MIN"

        elif (
            "P50_BELOW_ELIGIBILITY"
            in failed
        ):
            primary = (
                "P50_BELOW_ELIGIBILITY"
            )

        else:
            primary = (
                "P100_BELOW_ELIGIBILITY"
            )

        return (
            primary,
            failed,
        )

    return (
        "RANK_DISPLACED_TOP_N",
        [],
    )


def build_drop_events(
    previous_shortlist: Iterable[
        Mapping[str, Any]
    ],
    selected: Iterable[
        Mapping[str, Any]
    ],
    *,
    observed_at: datetime,
    previous_observed_at: Any,
    candidates: Iterable[
        Mapping[str, Any]
    ],
    cache_eligible: Iterable[
        Mapping[str, Any]
    ],
    pre: Iterable[
        Mapping[str, Any]
    ],
    results: Iterable[
        Mapping[str, Any]
    ],
    cache_errors: Iterable[
        Mapping[str, Any]
    ],
    ticker: Mapping[
        str,
        Mapping[str, Any],
    ],
) -> list[dict[str, Any]]:
    selected_identities = {
        shortlist_identity(row)
        for row in selected
    }

    candidate_by_symbol = {
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        ):
            dict(row)

        for row in candidates
    }

    cache_eligible_symbols = {
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        )
        for row in cache_eligible
    }

    pre_symbols = {
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        )
        for row in pre
    }

    results_by_symbol = {
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        ):
            dict(row)
        for row in results
    }

    cache_error_by_symbol = {
        str(
            normalize_symbol(
                row.get("symbol")
            )
            or row.get("symbol")
            or ""
        ):
            str(
                row.get("error")
                or ""
            )
        for row in cache_errors
    }

    events = []

    for raw in previous_shortlist:
        if not isinstance(
            raw,
            Mapping,
        ):
            continue

        previous = dict(raw)

        if (
            shortlist_identity(
                previous
            )
            in selected_identities
        ):
            continue

        symbol = str(
            normalize_symbol(
                previous.get("symbol")
            )
            or previous.get("symbol")
            or ""
        )

        current_candidate = (
            candidate_by_symbol.get(
                symbol
            )
        )

        reason, secondary = (
            classify_drop_reason(
                previous,
                current_candidate,
                cache_eligible_symbols=(
                    cache_eligible_symbols
                ),
                pre_symbols=pre_symbols,
                results_by_symbol=(
                    results_by_symbol
                ),
                cache_error_by_symbol=(
                    cache_error_by_symbol
                ),
                ticker=ticker,
            )
        )

        current_evaluation = (
            results_by_symbol.get(
                symbol
            )
        )

        current_generation = None

        if isinstance(
            current_candidate,
            Mapping,
        ):
            current_generation = (
                current_candidate.get(
                    "generation_id"
                )
            )

        identity = "|".join(
            (
                str(
                    previous_observed_at
                    or ""
                ),
                observed_at.isoformat(),
                symbol,
                str(
                    previous.get(
                        "generation_id"
                    )
                    or ""
                ),
                str(
                    current_generation
                    or ""
                ),
                reason,
            )
        )

        events.append(
            {
                "model":
                    MODEL,

                "schema_version":
                    OBSERVABILITY_SCHEMA_VERSION,

                "record_type":
                    "SHORTLIST_DROP",

                "drop_id":
                    hashlib.sha256(
                        identity.encode(
                            "utf-8"
                        )
                    ).hexdigest()[:24],

                "observed_at":
                    observed_at.isoformat(),

                "previous_observed_at":
                    previous_observed_at,

                "symbol":
                    symbol,

                "previous_generation_id":
                    previous.get(
                        "generation_id"
                    ),

                "current_generation_id":
                    current_generation,

                "reason":
                    reason,

                "reason_text":
                    drop_reason_text(
                        reason
                    ),

                "secondary_reasons":
                    secondary,

                "action":
                    drop_action(
                        reason
                    ),

                "previous":
                    history_projection(
                        previous
                    ),

                "current_candidate":
                    (
                        history_projection(
                            current_candidate
                        )
                        if isinstance(
                            current_candidate,
                            Mapping,
                        )
                        else None
                    ),

                "current_evaluation":
                    (
                        history_projection(
                            current_evaluation
                        )
                        if isinstance(
                            current_evaluation,
                            Mapping,
                        )
                        else None
                    ),
            }
        )

    return events


def _event_symbol(row: Mapping[str, Any]) -> Optional[str]:
    for node in (row, row.get("material"), row.get("projection"), row.get("latest_stage"), row.get("event")):
        if not isinstance(node, Mapping):
            continue
        for key in ("symbol", "display_symbol"):
            symbol = normalize_symbol(node.get(key))
            if symbol:
                return symbol
    return None


def _event_state(row: Mapping[str, Any]) -> Optional[str]:
    for node in (row, row.get("material"), row.get("projection"), row.get("latest_stage"), row.get("event")):
        if not isinstance(node, Mapping):
            continue
        for key in ("state", "kind", "projection_kind", "stage"):
            state = normalize_state(node.get(key))
            if state:
                return state
    return None


def _event_time(row: Mapping[str, Any]) -> Optional[datetime]:
    keys = ("observed_at", "trigger_at", "accepted_at", "created_at", "updated_at", "timestamp")
    for node in (row, row.get("material"), row.get("projection"), row.get("latest_stage"), row.get("event")):
        if not isinstance(node, Mapping):
            continue
        for key in keys:
            parsed = parse_dt(node.get(key))
            if parsed:
                return parsed
    return None


def _event_generation(row: Mapping[str, Any]) -> Optional[str]:
    for node in (row, row.get("material"), row.get("projection"), row.get("latest_stage"), row.get("event")):
        if not isinstance(node, Mapping):
            continue
        value = node.get("generation_id")
        if value:
            return str(value)
    return None


def read_current_candidates(runtime_root: Path, now: datetime, event_tail: int = 20000) -> list[dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    events = runtime_root / "paper" / "events.jsonl"
    if events.is_file():
        lines = events.read_text(encoding="utf-8", errors="ignore").splitlines()[-max(1, event_tail):]
        for line in lines:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, Mapping):
                continue
            symbol = _event_symbol(row)
            state = _event_state(row)
            when = _event_time(row)
            if not symbol or not state:
                continue
            old = latest.get(symbol)
            if old is None or (when is not None and (old.get("when") is None or when >= old["when"])):
                latest[symbol] = {
                    "symbol": symbol,
                    "state": state,
                    "when": when,
                    "generation_id": _event_generation(row),
                    "source": "events",
                }

    checkpoint_root = (
        runtime_root
        / "research"
        / "spot_v4_incremental_generation_paper_owner_canary_v1"
        / "checkpoints"
    )
    if checkpoint_root.is_dir():
        for path in checkpoint_root.glob("*.json"):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(payload, Mapping):
                continue
            stage = payload.get("latest_stage")
            if not isinstance(stage, Mapping):
                stage = {}
            symbol = normalize_symbol(stage.get("symbol")) or normalize_symbol(path.stem)
            state = _event_state(stage)
            when = _event_time(stage)
            if not symbol or not state:
                continue
            old = latest.get(symbol)
            if old is None or old.get("when") is None or (when is not None and when >= old["when"]):
                latest[symbol] = {
                    "symbol": symbol,
                    "state": state,
                    "when": when,
                    "generation_id": stage.get("generation_id"),
                    "pending_generation_id": payload.get("pending_tail_generation_id"),
                    "source": "checkpoint",
                }

    result: list[dict[str, Any]] = []
    for row in latest.values():
        if row["state"] not in ALLOWED_STATES:
            continue
        when = row.get("when")
        age_min = None
        if isinstance(when, datetime):
            age_min = max(0.0, (now - when).total_seconds() / 60.0)
        item = dict(row)
        item["age_min"] = age_min
        result.append(item)
    return result


def ema(values: Iterable[float], period: int) -> list[float]:
    rows = [float(value) for value in values]
    if not rows:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [rows[0]]
    for value in rows[1:]:
        out.append(alpha * value + (1.0 - alpha) * out[-1])
    return out


def rsi(values: Iterable[float], period: int = 14) -> Optional[float]:
    rows = [float(value) for value in values]
    if len(rows) <= period:
        return None
    gains: list[float] = []
    losses: list[float] = []
    for previous, current in zip(rows[:-1], rows[1:]):
        delta = current - previous
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    ratio = avg_gain / avg_loss
    return 100.0 - 100.0 / (1.0 + ratio)


def frame_features(frame: Any, observed_at: datetime) -> dict[str, Any]:
    import pandas as pd

    local = frame.copy().reset_index(drop=True)
    if "close_time" in local.columns:
        close_times = pd.to_datetime(local["close_time"], utc=True, errors="coerce")
        local = local[close_times <= observed_at]
    if len(local) < 40:
        raise RuntimeError("INSUFFICIENT_CLOSED_CACHE_ROWS")

    closes = [safe_float(value) for value in local["close"].tolist()]
    highs = [safe_float(value) for value in local["high"].tolist()]
    lows = [safe_float(value) for value in local["low"].tolist()]
    volumes = [safe_float(value) for value in local["volume"].tolist()]
    e13 = ema(closes, 13)
    e34 = ema(closes, 34)
    recent3 = sum(volumes[-3:]) / 3.0
    baseline12 = sum(volumes[-15:-3]) / 12.0
    volume_accel = recent3 / baseline12 if baseline12 > 0 else None

    ranges: list[float] = []
    for index in range(1, len(closes)):
        ranges.append(
            max(
                highs[index] - lows[index],
                abs(highs[index] - closes[index - 1]),
                abs(lows[index] - closes[index - 1]),
            )
        )
    current = closes[-1]
    atr = None
    if current > 0 and len(ranges) >= 14:
        atr = sum(ranges[-14:]) / 14.0 / current * 100.0

    return {
        "close": current,
        "ema13": e13[-1],
        "ema34": e34[-1],
        "above_ema13": current > e13[-1],
        "above_ema34": current > e34[-1],
        "ema13_rising": e13[-1] > e13[-4],
        "ema34_rising": e34[-1] > e34[-4],
        "rsi14": rsi(closes),
        "volume_accel_ratio": volume_accel,
        "atr_pct": atr,
    }


def cached_technical_features(runtime_root: Path, symbol: str, observed_at: datetime) -> dict[str, Any]:
    cache_root = (
        runtime_root
        / "research"
        / "spot_v4_incremental_generation_frame_cache_v1"
        / "frames"
    )
    path = cache_root / f"{symbol}.bin"
    if not path.is_file():
        raise FileNotFoundError(f"FRAME_CACHE_MISSING:{symbol}")
    _metadata, frames = _load_cache(path, symbol=symbol)
    return {
        "15m": frame_features(frames["15m"], observed_at),
        "1h": frame_features(frames["1h"], observed_at),
    }


def freshness_state(age: Optional[float]) -> tuple[str, float]:
    if age is None:
        return "TIDAK_DIKETAHUI", 10.0
    if age <= 20:
        return "SEGAR", 100.0
    if age <= 45:
        return "MASIH_LAYAK", 80.0
    if age <= 90:
        return "MENUA", 55.0
    if age <= 180:
        return "TUA", 25.0
    return "SANGAT_TUA", 0.0


def readiness_state(state: str) -> tuple[str, float]:
    if state in {"V4_SHADOW_READY", "V4_READY_CANDIDATE_SHADOW"}:
        return "READY", 100.0
    if state in {"V4_ARMED", "V4_ARMED_SHADOW"}:
        return "ARMED", 85.0
    if state == "V4_WATCH_CONFIRMATION":
        return "MENUNGGU_KONFIRMASI", 65.0
    if state == "V4_WATCH":
        return "WATCH", 45.0
    if state == "V4_BLOCKED_CURRENT_GENERATION":
        return "BLOCKED", 20.0
    return "STALE", 5.0


def move_state(change24: float, last: float, high24: float, low24: float) -> tuple[str, float, Optional[float]]:
    position = (last - low24) / (high24 - low24) if high24 > low24 else None
    if change24 > 50 or (position is not None and position > 0.97 and change24 > 30):
        return "SANGAT_TINGGI", 15.0, position
    if change24 > 30:
        return "TINGGI", 35.0, position
    if change24 > 18:
        return "SEDANG_TINGGI", 55.0, position
    if change24 > 8:
        return "SEDANG", 72.0, position
    return "RENDAH", 95.0, position


def flow_state(t15: Mapping[str, Any], t1h: Mapping[str, Any]) -> tuple[str, float]:
    score = 50.0
    volume_accel = t15.get("volume_accel_ratio")
    rsi15 = t15.get("rsi14")
    if volume_accel is not None:
        value = safe_float(volume_accel)
        if value >= 2.0:
            score += 25
        elif value >= 1.5:
            score += 18
        elif value >= 1.15:
            score += 8
        elif value < 0.75:
            score -= 20
        elif value < 0.95:
            score -= 8
    score += 7 if t15.get("above_ema13") else -10
    score += 8 if t15.get("ema13_rising") else -7
    score += 6 if t1h.get("above_ema13") else -8
    score += 8 if t1h.get("ema13_rising") else -7
    if rsi15 is not None:
        rsi_value = safe_float(rsi15)
        if 52 <= rsi_value <= 72:
            score += 8
        elif 72 < rsi_value <= 78:
            score += 1
        elif 78 < rsi_value <= 82:
            score -= 8
        elif rsi_value > 82:
            score -= 20
        elif rsi_value < 43:
            score -= 10
    score = clamp(score)
    if score >= 78:
        label = "SANGAT_KUAT"
    elif score >= 65:
        label = "KUAT"
    elif score >= 52:
        label = "NETRAL_POSITIF"
    elif score >= 38:
        label = "LEMAH"
    else:
        label = "SANGAT_LEMAH"
    return label, score


def chase_state(change24: float, position: Optional[float], rsi15: Any, volume_accel: Any) -> tuple[str, float]:
    risk = 20.0
    if change24 > 50:
        risk += 45
    elif change24 > 30:
        risk += 28
    elif change24 > 18:
        risk += 15
    if rsi15 is not None:
        value = safe_float(rsi15)
        if value >= 85:
            risk += 40
        elif value >= 80:
            risk += 28
        elif value >= 76:
            risk += 15
    if position is not None and position >= 0.96 and change24 > 15:
        risk += 18
    if volume_accel is not None and safe_float(volume_accel) < 0.75 and change24 > 8:
        risk += 12
    risk = clamp(risk)
    if risk >= 75:
        label = "SANGAT_TINGGI"
    elif risk >= 55:
        label = "TINGGI"
    elif risk >= 35:
        label = "SEDANG"
    else:
        label = "RENDAH"
    return label, risk


def evaluate(row: Mapping[str, Any], tech: Mapping[str, Any]) -> dict[str, Any]:
    state = str(row["state"])
    t15 = tech["15m"]
    t1h = tech["1h"]
    freshness, freshness_score = freshness_state(row.get("age_min"))
    trigger, readiness_score = readiness_state(state)
    move_consumed, remaining_score, position24 = move_state(
        safe_float(row.get("change_24h_pct")),
        safe_float(row.get("last_price")),
        safe_float(row.get("high_24h")),
        safe_float(row.get("low_24h")),
    )
    flow, flow_score = flow_state(t15, t1h)
    volume_accel = t15.get("volume_accel_ratio")
    rsi15 = t15.get("rsi14")
    chase, chase_score = chase_state(
        safe_float(row.get("change_24h_pct")),
        position24,
        rsi15,
        volume_accel,
    )

    quote_volume = safe_float(row.get("quote_volume_24h"))
    if quote_volume >= 20_000_000:
        liquidity_score = 100.0
    elif quote_volume >= 5_000_000:
        liquidity_score = 85.0
    elif quote_volume >= 1_000_000:
        liquidity_score = 65.0
    elif quote_volume >= 500_000:
        liquidity_score = 45.0
    else:
        liquidity_score = 25.0

    atr15 = t15.get("atr_pct")
    if atr15 is None:
        volatility_score = 40.0
    else:
        atr_value = safe_float(atr15)
        if 1.2 <= atr_value <= 4.0:
            volatility_score = 90.0
        elif 0.75 <= atr_value < 1.2:
            volatility_score = 72.0
        elif 0.45 <= atr_value < 0.75:
            volatility_score = 52.0
        elif atr_value < 0.45:
            volatility_score = 30.0
        else:
            volatility_score = 75.0

    p50 = (
        0.24 * flow_score
        + 0.20 * readiness_score
        + 0.17 * freshness_score
        + 0.17 * remaining_score
        + 0.10 * liquidity_score
        + 0.12 * volatility_score
        - 0.18 * chase_score
    )
    if state == "V4_BLOCKED_CURRENT_GENERATION":
        p50 -= 10
    if state == "V4_READY_STALE_NOT_FROZEN":
        p50 -= 20
    if freshness in {"TUA", "SANGAT_TUA", "TIDAK_DIKETAHUI"}:
        p50 -= 10
    p50 = clamp(p50)

    p100 = p50 - 8.0
    if rsi15 is not None:
        rsi_value = safe_float(rsi15)
        if rsi_value >= 80:
            p100 -= 15
        elif rsi_value >= 76:
            p100 -= 6
    if volume_accel is None:
        p100 -= 8
    elif safe_float(volume_accel) < 1.0:
        p100 -= 10
    elif safe_float(volume_accel) < 1.30:
        p100 -= 5
    elif safe_float(volume_accel) >= 1.50:
        p100 += 4
    if flow_score < 60:
        p100 -= 10
    if freshness not in {"SEGAR", "MASIH_LAYAK"}:
        p100 -= 15
    if state in BLOCKED_STATES:
        p100 -= 15
    if chase_score >= 55:
        p100 -= 12
    if safe_float(row.get("change_24h_pct")) > 20:
        p100 -= 8
    if safe_float(row.get("change_24h_pct")) > 35:
        p100 -= 12
    p100 = min(p50, clamp(p100))

    active = state in ACTIVE_STATES
    fresh_active = freshness in {"SEGAR", "MASIH_LAYAK"}
    if p50 >= 78 and flow_score >= 65 and fresh_active and active and chase_score < 55:
        label50 = "TINGGI"
    elif p50 >= 65 and flow_score >= 58 and fresh_active and active and chase_score < 65:
        label50 = "SEDANG-TINGGI"
    elif p50 >= 55:
        label50 = "SEDANG"
    elif p50 >= 42:
        label50 = "RENDAH-SEDANG"
    else:
        label50 = "RENDAH"

    high100 = (
        p100 >= 72
        and p50 >= 78
        and flow_score >= 75
        and volume_accel is not None
        and safe_float(volume_accel) >= 1.50
        and rsi15 is not None
        and safe_float(rsi15) < 78
        and fresh_active
        and active
        and chase_score < 45
        and safe_float(row.get("change_24h_pct")) <= 15
    )
    medium100 = (
        p100 >= 55
        and p50 >= 62
        and flow_score >= 65
        and volume_accel is not None
        and safe_float(volume_accel) >= 1.30
        and rsi15 is not None
        and safe_float(rsi15) < 80
        and fresh_active
        and active
        and chase_score < 55
        and safe_float(row.get("change_24h_pct")) <= 20
    )
    if high100:
        label100 = "TINGGI"
    elif medium100:
        label100 = "SEDANG"
    elif p100 >= 42:
        label100 = "RENDAH-SEDANG"
    else:
        label100 = "RENDAH"

    if remaining_score >= 80:
        remaining_label = "TINGGI"
    elif remaining_score >= 55:
        remaining_label = "SEDANG"
    else:
        remaining_label = "RENDAH"

    if chase_score >= 65:
        action = "JANGAN KEJAR HARGA"
    elif freshness == "SANGAT_TUA":
        action = "TUNGGU STRUKTUR BARU"
    elif state in BLOCKED_STATES:
        action = "RESEARCH WATCH — MASIH BLOCKED"
    elif trigger == "READY" and flow_score >= 65 and fresh_active:
        action = "LIHAT TOPIK SIAP ENTRY — IKUTI SIGNAL CANONICAL"
    elif trigger == "ARMED" and flow_score >= 65 and fresh_active:
        action = "PANTAU — MENUNGGU TRIGGER FINAL"
    elif p50 >= 65 and flow_score >= 60 and fresh_active:
        action = "PANTAU KETAT"
    elif p50 >= 50:
        action = "PANTAU"
    else:
        action = "BUKAN PRIORITAS"

    result = dict(row)
    result.update(
        {
            "tech": dict(tech),
            "p50_score": round(p50, 1),
            "p100_score": round(p100, 1),
            "p50_label": label50,
            "p100_label": label100,
            "major_mover_score": round(0.65 * p50 + 0.35 * p100, 1),
            "flow": flow,
            "flow_score": round(flow_score, 1),
            "move_consumed": move_consumed,
            "remaining_edge": remaining_label,
            "remaining_edge_score": remaining_score,
            "chase": chase,
            "chase_score": round(chase_score, 1),
            "trigger": trigger,
            "freshness": freshness,
            "freshness_score": freshness_score,
            "action": action,
        }
    )
    return result


def shortlist(rows: Iterable[Mapping[str, Any]], top_n: int = 5) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    for raw in rows:
        row = dict(raw)
        if row.get("state") not in ACTIVE_STATES:
            continue
        if row.get("freshness") not in {"SEGAR", "MASIH_LAYAK"}:
            continue
        if row.get("chase") in {"TINGGI", "SANGAT_TINGGI"}:
            continue
        eligible50 = row.get("p50_label") in {"TINGGI", "SEDANG-TINGGI"} and safe_float(row.get("flow_score")) >= 58
        eligible100 = row.get("p100_label") in {"TINGGI", "SEDANG"}
        if eligible50 or eligible100:
            selected.append(row)
    selected.sort(
        key=lambda row: (
            safe_float(row.get("major_mover_score")),
            safe_float(row.get("p100_score")),
            safe_float(row.get("p50_score")),
            safe_float(row.get("flow_score")),
        ),
        reverse=True,
    )
    return selected[: max(0, int(top_n))]


def stage_text(row: Mapping[str, Any]) -> str:
    trigger = str(row.get("trigger") or "")
    if trigger == "READY":
        return "SIAP ENTRY — lihat signal canonical"
    if trigger == "ARMED":
        return "ARMED — menunggu trigger final"
    if trigger == "MENUNGGU_KONFIRMASI":
        return "PEMANTAUAN — menunggu konfirmasi"
    return "PEMANTAUAN"


def build_message(
    rows: Iterable[Mapping[str, Any]],
    observed_at: datetime,
    drops: Optional[Iterable[Mapping[str, Any]]] = None,
) -> str:
    selected = list(rows)
    dropped = list(drops or [])
    wib = observed_at.astimezone(hm.ZoneInfo("Asia/Jakarta"))
    lines = [
        TOPIC_TITLE,
        "",
        "Ranking research kandidat Spot V4 — BUKAN sinyal beli.",
        "+50% / +100%+ adalah skor potensi relatif, bukan probabilitas terkalibrasi.",
        f"Update: {wib:%d-%m-%Y %H:%M} WIB",
        "",
    ]
    if not selected and not dropped:
        lines.extend(
            [
                "Belum ada kandidat aktif yang lolos filter major mover saat ini.",
                "",
                "Tindakan: tunggu kandidat WATCH / ARMED / READY yang lebih kuat.",
            ]
        )
        return "\n".join(lines)

    for index, row in enumerate(selected, 1):
        volume_accel = row.get("tech", {}).get("15m", {}).get("volume_accel_ratio")
        accel_text = "-" if volume_accel is None else f"{safe_float(volume_accel):.2f}x"
        lines.extend(
            [
                f"#{index} {display_symbol(row.get('symbol'))}",
                f"Tahap: {stage_text(row)}",
                f"Potensi +50%: {row.get('p50_label')} ({safe_float(row.get('p50_score')):.0f}/100)",
                f"Potensi +100%+: {row.get('p100_label')} ({safe_float(row.get('p100_score')):.0f}/100)",
                f"Skor Major Mover: {safe_float(row.get('major_mover_score')):.0f}/100",
                f"Pergerakan terpakai: {row.get('move_consumed')}",
                f"Sisa ruang kenaikan: {row.get('remaining_edge')}",
                f"Flow: {row.get('flow')} | Risiko kejar: {row.get('chase')}",
                f"24H: {safe_float(row.get('change_24h_pct')):+.2f}% | Volume accel 15M: {accel_text}",
                f"Tindakan: {row.get('action')}",
                "",
            ]
        )
    if not selected and dropped:
        lines.extend(
            [
                "Belum ada kandidat aktif yang lolos filter major mover saat ini.",
                "",
            ]
        )

    if dropped:
        lines.extend(
            [
                "BARU KELUAR DARI SHORTLIST",
                "",
            ]
        )

        for drop in dropped[:3]:
            previous = drop.get("previous")

            if not isinstance(
                previous,
                Mapping,
            ):
                previous = {}

            reason = str(
                drop.get("reason")
                or ""
            )

            lines.extend(
                [
                    (
                        f"{display_symbol(drop.get('symbol'))} "
                        f"— {drop_reason_text(reason)}"
                    ),
                    (
                        "Terakhir: "
                        f"+50% {previous.get('p50_label')} "
                        f"({safe_float(previous.get('p50_score')):.0f}/100) "
                        f"| 24H "
                        f"{safe_float(previous.get('change_24h_pct')):+.2f}%"
                    ),
                    (
                        f"Tindakan: "
                        f"{drop.get('action') or drop_action(reason)}"
                    ),
                    "",
                ]
            )

    lines.extend(
        [
            "Catatan: READY tetap hanya berasal dari engine Spot V4 canonical.",
            "Topic ini tidak membuat entry, SL, TP, atau order.",
        ]
    )
    text = "\n".join(lines).strip()
    if len(text) > 4000:
        text = text[:3950].rstrip() + "\n\n[ringkasan dipotong]"
    return text


def api_json(url: str, *, data: Optional[Mapping[str, Any]] = None, timeout: int = 15) -> Any:
    if data is None:
        request = urllib.request.Request(url, headers={"User-Agent": "spot-v4-major-mover-telegram-v1"})
    else:
        payload = urllib.parse.urlencode({key: str(value) for key, value in data.items()}).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "User-Agent": "spot-v4-major-mover-telegram-v1",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_24h_tickers() -> dict[str, dict[str, Any]]:
    payload = api_json(BINANCE + "/api/v3/ticker/24hr")
    if not isinstance(payload, list):
        raise RuntimeError("BINANCE_24H_TICKER_LIST_REQUIRED")
    result: dict[str, dict[str, Any]] = {}
    for row in payload:
        if not isinstance(row, Mapping):
            continue
        symbol = normalize_symbol(row.get("symbol"))
        if symbol:
            result[symbol] = dict(row)
    return result


def market_prefilter(candidates: Iterable[Mapping[str, Any]], ticker: Mapping[str, Mapping[str, Any]], max_market_scan: int) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for raw in candidates:
        row = dict(raw)
        market = ticker.get(str(row.get("symbol") or ""))
        if not isinstance(market, Mapping):
            continue
        last = safe_float(market.get("lastPrice"))
        quote_volume = safe_float(market.get("quoteVolume"))
        change24 = safe_float(market.get("priceChangePercent"))
        high24 = safe_float(market.get("highPrice"))
        low24 = safe_float(market.get("lowPrice"))
        if last <= 0 or quote_volume < 250_000:
            continue
        row.update(
            {
                "last_price": last,
                "quote_volume_24h": quote_volume,
                "change_24h_pct": change24,
                "high_24h": high24,
                "low_24h": low24,
            }
        )
        age = row.get("age_min")
        freshness_pre = 20 if age is not None and age <= 20 else 12 if age is not None and age <= 60 else 4 if age is not None and age <= 120 else -15
        if -8 <= change24 <= 8:
            move_pre = 15
        elif 8 < change24 <= 20:
            move_pre = 10
        elif 20 < change24 <= 35:
            move_pre = 3
        elif 35 < change24 <= 50:
            move_pre = -8
        else:
            move_pre = -20
        liquidity_pre = min(15.0, max(0.0, (math.log10(max(quote_volume, 1.0)) - 5.0) * 4.0))
        row["_pre_score"] = STATE_PRIORITY.get(str(row.get("state") or ""), 0) + freshness_pre + move_pre + liquidity_pre
        result.append(row)
    result.sort(key=lambda row: safe_float(row.get("_pre_score")), reverse=True)
    return result[: max(0, int(max_market_scan))]


def telegram_route() -> tuple[str, str, Optional[int]]:
    hm.load_env_file()
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("TELEGRAM_CHAT_MAJOR_MOVER")
        or os.environ.get("TELEGRAM_MAJOR_MOVER_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    raw_thread = (
        os.environ.get("TELEGRAM_THREAD_MAJOR_MOVER")
        or os.environ.get("TELEGRAM_MAJOR_MOVER_THREAD_ID")
        or ""
    ).strip()
    try:
        thread = int(raw_thread) if raw_thread else None
    except ValueError:
        thread = None
    return token, chat, thread


def load_telegram_state(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    payload.setdefault("model", MODEL)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault("message_id", None)
    payload.setdefault("last_fingerprint", None)
    return payload


def telegram_upsert(text: str, state_path: Path, *, dry_run: bool = False) -> dict[str, Any]:
    fingerprint = hashlib.sha256(text.encode("utf-8")).hexdigest()
    state = load_telegram_state(state_path)
    if state.get("last_fingerprint") == fingerprint:
        return {"action": "DEDUPLICATED", "message_id": state.get("message_id")}
    if dry_run:
        return {"action": "DRY_RUN", "message_id": state.get("message_id")}

    token, chat, thread = telegram_route()
    if not token or not chat:
        return {"action": "ERROR", "error": "TELEGRAM_TOKEN_OR_CHAT_MISSING"}
    if thread is None:
        return {"action": "ERROR", "error": "TELEGRAM_THREAD_MAJOR_MOVER_MISSING"}

    base = f"https://api.telegram.org/bot{token}"
    message_id = state.get("message_id")
    result: Any = None
    action = "SENT"
    if message_id:
        try:
            result = api_json(
                base + "/editMessageText",
                data={
                    "chat_id": chat,
                    "message_id": message_id,
                    "text": text,
                    "disable_web_page_preview": "true",
                },
            )
            action = "EDITED"
        except Exception:
            result = None

    if not isinstance(result, Mapping) or not result.get("ok"):
        try:
            result = api_json(
                base + "/sendMessage",
                data={
                    "chat_id": chat,
                    "message_thread_id": thread,
                    "text": text,
                    "disable_web_page_preview": "true",
                },
            )
            action = "SENT"
        except Exception as exc:
            return {"action": "ERROR", "error": f"TELEGRAM_REQUEST_FAILED:{type(exc).__name__}"}

    if not isinstance(result, Mapping) or not result.get("ok"):
        return {"action": "ERROR", "error": "TELEGRAM_API_NOT_OK"}
    message = result.get("result") if isinstance(result.get("result"), Mapping) else {}
    new_id = message.get("message_id") or message_id
    state.update(
        {
            "message_id": new_id,
            "thread_id": thread,
            "last_fingerprint": fingerprint,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
    atomic_json(state_path, state)
    return {"action": action, "message_id": new_id, "thread_id": thread}


def cache_eligible_candidates(
    runtime_root: Path,
    candidates: Iterable[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return only candidates backed by an existing local frame cache.

    Eligibility is resolved before max_market_scan truncation so symbols
    without cache data cannot consume technical-analysis slots.

    Filesystem existence checks only:
    no kline fetch,
    no delta-frame fetch,
    no cache mutation,
    no Spot candidate mutation.
    """

    cache_root = (
        runtime_root
        / "research"
        / "spot_v4_incremental_generation_frame_cache_v1"
        / "frames"
    )

    eligible: list[dict[str, Any]] = []
    missing: list[str] = []

    for raw in candidates:
        row = dict(raw)

        symbol = normalize_symbol(
            row.get("symbol")
        )

        if not symbol:
            continue

        path = cache_root / f"{symbol}.bin"

        if path.is_file():
            eligible.append(row)
        else:
            missing.append(symbol)

    return eligible, sorted(set(missing))


def run_once(runtime_root: Path, *, top_n: int = 5, max_market_scan: int = 60, dry_run: bool = False, telegram_enabled: bool = True) -> dict[str, Any]:
    observed_at = datetime.now(UTC)
    state_dir = runtime_root / "research" / "spot_v4_major_mover_telegram_v1"
    previous_summary = load_json_object(
        state_dir / "latest_summary.json"
    )
    previous_shortlist = previous_summary.get(
        "shortlist"
    ) or []
    if not isinstance(previous_shortlist, list):
        previous_shortlist = []
    candidates = read_current_candidates(runtime_root, observed_at)

    cache_eligible, cache_missing = cache_eligible_candidates(
        runtime_root,
        candidates,
    )

    ticker = fetch_24h_tickers()

    pre = market_prefilter(
        cache_eligible,
        ticker,
        max_market_scan,
    )

    results: list[dict[str, Any]] = []
    cache_errors: list[dict[str, str]] = []
    for row in pre:
        symbol = str(row["symbol"])
        try:
            tech = cached_technical_features(runtime_root, symbol, observed_at)
            results.append(evaluate(row, tech))
        except Exception as exc:
            cache_errors.append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    selected = shortlist(results, top_n=top_n)
    drops = build_drop_events(
        previous_shortlist,
        selected,
        observed_at=observed_at,
        previous_observed_at=previous_summary.get(
            "observed_at"
        ),
        candidates=candidates,
        cache_eligible=cache_eligible,
        pre=pre,
        results=results,
        cache_errors=cache_errors,
        ticker=ticker,
    )
    message = build_message(
        selected,
        observed_at,
        drops,
    )
    delivery = {"action": "DISABLED"}
    if telegram_enabled:
        delivery = telegram_upsert(message, state_dir / "telegram_state.json", dry_run=dry_run)

    previous_identities = {
        shortlist_identity(row)
        for row in previous_shortlist
        if isinstance(
            row,
            Mapping,
        )
    }

    entered = [
        history_projection(row)
        for row in selected
        if shortlist_identity(row)
        not in previous_identities
    ]

    shortlist_history_path = (
        state_dir
        / "shortlist_history.jsonl"
    )

    drop_history_path = (
        state_dir
        / "drop_history.jsonl"
    )

    history_error = None

    try:
        append_jsonl(
            shortlist_history_path,
            {
                "model":
                    MODEL,

                "schema_version":
                    OBSERVABILITY_SCHEMA_VERSION,

                "record_type":
                    "SHORTLIST_CYCLE",

                "observed_at":
                    observed_at.isoformat(),

                "previous_observed_at":
                    previous_summary.get(
                        "observed_at"
                    ),

                "top_n":
                    int(top_n),

                "max_market_scan":
                    int(max_market_scan),

                "current_candidate_count":
                    len(candidates),

                "cache_eligible_candidate_count":
                    len(cache_eligible),

                "market_prefilter_count":
                    len(pre),

                "analyzed_count":
                    len(results),

                "cache_error_count":
                    len(cache_errors),

                "shortlist_count":
                    len(selected),

                "entered_count":
                    len(entered),

                "drop_count":
                    len(drops),

                "entered":
                    entered,

                "shortlist":
                    [
                        history_projection(row)
                        for row in selected
                    ],
            },
        )

        for drop in drops:
            append_jsonl(
                drop_history_path,
                drop,
            )

    except Exception as exc:
        history_error = (
            f"{type(exc).__name__}:{exc}"
        )

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "classification": CLASSIFICATION,
        "observed_at": observed_at.isoformat(),
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "ranking_mutation": RANKING_MUTATION,
        "execution_effect": EXECUTION_EFFECT,
        "mi_mutation": MI_MUTATION,
        "canonical_telegram_mutation": CANONICAL_TELEGRAM_MUTATION,
        "public_market_fetch": PUBLIC_MARKET_FETCH,
        "kline_market_fetch": KLINE_MARKET_FETCH,
        "current_candidate_count": len(candidates),
        "cache_eligible_candidate_count": len(cache_eligible),
        "cache_missing_candidate_count": len(cache_missing),
        "cache_missing_candidates": cache_missing[:200],
        "market_prefilter_count": len(pre),
        "analyzed_count": len(results),
        "cache_error_count": len(cache_errors),
        "cache_errors": cache_errors,
        "shortlist_count": len(selected),
        "p100_le_p50": all(safe_float(row.get("p100_score")) <= safe_float(row.get("p50_score")) for row in results),
        "blocked_in_shortlist": any(row.get("state") in BLOCKED_STATES for row in selected),
        "stale_in_shortlist": any(row.get("freshness") not in {"SEGAR", "MASIH_LAYAK"} for row in selected),
        "shortlist": selected,
        "telegram": delivery,
        "message_preview": message,
        "observability_schema_version": OBSERVABILITY_SCHEMA_VERSION,
        "observability_history_ok": history_error is None,
        "observability_history_error": history_error,
        "shortlist_history_path": str(shortlist_history_path),
        "drop_history_path": str(drop_history_path),
        "entered_count": len(entered),
        "drop_count": len(drops),
        "drops": drops,
    }
    atomic_json(state_dir / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--runtime-root", default="/home/coin_screener_v4_0_0_rc1_1")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--max-market-scan", type=int, default=60)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-telegram", action="store_true")
    args = parser.parse_args()

    enabled = hm._truthy("SPOT_V4_MAJOR_MOVER_TELEGRAM_ENABLED", False) and not args.no_telegram
    try:
        summary = run_once(
            Path(args.runtime_root),
            top_n=max(1, min(5, args.top)),
            max_market_scan=max(1, min(60, args.max_market_scan)),
            dry_run=args.dry_run,
            telegram_enabled=enabled,
        )
    except Exception as exc:
        print(f"MAJOR_MOVER_RUN_ERROR={type(exc).__name__}:{exc}")
        return 30

    print(f"MODEL={MODEL}")
    print(f"CLASSIFICATION={CLASSIFICATION}")
    print(f"CURRENT_CANDIDATES={summary['current_candidate_count']}")
    print(f"CACHE_ELIGIBLE={summary['cache_eligible_candidate_count']}")
    print(f"CACHE_MISSING={summary['cache_missing_candidate_count']}")
    print(f"ANALYZED={summary['analyzed_count']}")
    print(f"SHORTLIST={summary['shortlist_count']}")
    print(f"CACHE_ERRORS={summary['cache_error_count']}")
    print(f"P100_LE_P50={summary['p100_le_p50']}")
    print(f"BLOCKED_IN_SHORTLIST={summary['blocked_in_shortlist']}")
    print(f"STALE_IN_SHORTLIST={summary['stale_in_shortlist']}")
    print(f"TELEGRAM_ACTION={summary['telegram'].get('action')}")
    print(f"OBSERVABILITY_HISTORY_OK={summary['observability_history_ok']}")
    print(f"SHORTLIST_ENTERS={summary['entered_count']}")
    print(f"SHORTLIST_DROPS={summary['drop_count']}")
    print("PRODUCTION_MUTATION=NO")
    print("READY_MUTATION=NO")
    print("RANKING_MUTATION=NO")
    print("MI_MUTATION=NO")
    if summary["blocked_in_shortlist"] or summary["stale_in_shortlist"] or not summary["p100_le_p50"]:
        return 31
    if enabled and summary["telegram"].get("action") == "ERROR":
        return 32
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
