#!/usr/bin/env python3
from __future__ import annotations

"""Automatic research acceptance evaluator for Persistent Opportunity V1.2.

The evaluator only reads the forward-shadow cohort and writes research
summaries. It never changes canonical READY, strategy ownership, paper state,
Telegram routing, or live orders. A passing result is intentionally named
PROMOTION_CANDIDATE: it is evidence for human/review-gated promotion work, not
an automatic production action.

Primary outcome contract consumed from the V1.2 forward shadow:
    TARGET4_FIRST vs STOP_FIRST, using closed 1m bars, bounded to 24h.
AMBIGUOUS_TARGET_STOP_SAME_1M and HORIZON_24H are retained as separate terminal
states and are never silently converted to wins or losses.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import math
import os
from pathlib import Path
import statistics
import tempfile
from typing import Any, Iterable, Mapping, Sequence

MODEL = "SPOT_V4_PERSISTENT_OPPORTUNITY_FORWARD_ACCEPTANCE_V1"
SCHEMA_VERSION = "1.0.0"
RESEARCH_ONLY = True
AUTOMATIC_PROMOTION = False

WAIT_MIN_TERMINAL = 10
WAIT_MIN_DECISIVE = 8
WAIT_MIN_UNIQUE_SYMBOLS = 8
PROMOTION_MIN_TERMINAL = 30
PROMOTION_MIN_DECISIVE = 20
PROMOTION_MIN_UNIQUE_SYMBOLS = 15
MIN_TARGET4_FIRST_RATE_DECISIVE = 0.65
MAX_STOP_FIRST_RATE_TERMINAL = 0.25
MAX_HORIZON_24H_RATE_TERMINAL = 0.25
MAX_AMBIGUOUS_RATE_TERMINAL = 0.10

TARGET = "TARGET4_FIRST"
STOP = "STOP_FIRST"
AMBIGUOUS = "AMBIGUOUS_TARGET_STOP_SAME_1M"
HORIZON = "HORIZON_24H"
OPEN = "OPEN"
TERMINAL_STATES = {TARGET, STOP, AMBIGUOUS, HORIZON}

MUTATION_CONTRACT = {
    "ready_mutation": False,
    "strategy_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str:
    stamp = value if isinstance(value, datetime) else _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _rate(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def _summary(values: Iterable[Any]) -> dict[str, Any]:
    clean = sorted(x for raw in values if (x := _float(raw)) is not None)
    if not clean:
        return {"n": 0, "median": None, "mean": None, "p90": None}
    if len(clean) == 1:
        p90 = clean[0]
    else:
        position = (len(clean) - 1) * 0.90
        lo = int(math.floor(position))
        hi = int(math.ceil(position))
        if lo == hi:
            p90 = clean[lo]
        else:
            fraction = position - lo
            p90 = clean[lo] * (1.0 - fraction) + clean[hi] * fraction
    return {
        "n": len(clean),
        "median": round(float(statistics.median(clean)), 6),
        "mean": round(float(statistics.fmean(clean)), 6),
        "p90": round(float(p90), 6),
    }


def _atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _load(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _candidate_rows(root: Path) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    malformed: list[str] = []
    directory = root / "candidates"
    if not directory.exists():
        return rows, malformed
    for path in sorted(directory.glob("*.json")):
        row = _load(path)
        if not row:
            malformed.append(path.name)
            continue
        row = dict(row)
        row["_source_file"] = path.name
        rows.append(row)
    return rows, malformed


def _candidate_integrity_errors(
    candidate: Mapping[str, Any], *, watermark: datetime, expected_git_sha: str | None
) -> list[str]:
    errors: list[str] = []
    name = str(candidate.get("_source_file") or candidate.get("opportunity_id") or "UNKNOWN")

    entry_at = _ts(candidate.get("entry_at"))
    if entry_at is None:
        errors.append(f"{name}:ENTRY_AT_MISSING")
    elif entry_at < watermark:
        errors.append(f"{name}:ENTRY_BEFORE_ACTIVATION_WATERMARK")

    if candidate.get("forward_only") is not True:
        errors.append(f"{name}:FORWARD_ONLY_NOT_TRUE")
    if candidate.get("historical_backfill") is not False:
        errors.append(f"{name}:HISTORICAL_BACKFILL_NOT_FALSE")
    if candidate.get("selection_uses_outcome") is not False:
        errors.append(f"{name}:SELECTION_USES_OUTCOME_NOT_FALSE")

    for key, expected in MUTATION_CONTRACT.items():
        if candidate.get(key) is not expected:
            errors.append(f"{name}:{key.upper()}_CONTRACT_VIOLATION")

    if expected_git_sha and str(candidate.get("source_git_sha") or "") != expected_git_sha:
        errors.append(f"{name}:SOURCE_GIT_SHA_MISMATCH")

    entry = _float(candidate.get("entry_price"))
    invalid = _float(candidate.get("structural_invalid"))
    target = _float(candidate.get("target4_price"))
    risk = _float(candidate.get("risk_pct"))
    cap = _float(candidate.get("risk_cap_pct"))
    if entry is None or entry <= 0:
        errors.append(f"{name}:ENTRY_PRICE_INVALID")
    if invalid is None or entry is None or invalid <= 0 or invalid >= entry:
        errors.append(f"{name}:STRUCTURAL_INVALID_INVALID")
    if target is None or entry is None or target <= entry:
        errors.append(f"{name}:TARGET4_INVALID")
    if risk is None or cap is None or risk < 0 or risk > cap + 1e-9:
        errors.append(f"{name}:RISK_CAP_INTEGRITY_FAIL")

    outcome = candidate.get("outcome") if isinstance(candidate.get("outcome"), Mapping) else {}
    if outcome.get("selection_uses_outcome") not in (None, False):
        errors.append(f"{name}:OUTCOME_SELECTION_LEAK")
    state = str(outcome.get("state") or OPEN)
    terminal = bool(outcome.get("terminal"))
    if terminal and state not in TERMINAL_STATES:
        errors.append(f"{name}:UNKNOWN_TERMINAL_STATE:{state}")
    if not terminal and state not in {OPEN}:
        errors.append(f"{name}:NONTERMINAL_STATE_INVALID:{state}")
    return errors


def evaluate(shadow_root: Path, *, observed_at: datetime | None = None) -> dict[str, Any]:
    now = (observed_at or datetime.now(UTC)).astimezone(UTC)
    activation = _load(shadow_root / "activation.json")
    watermark = _ts(activation.get("activation_watermark_at"))
    integrity_errors: list[str] = []

    if watermark is None:
        integrity_errors.append("ACTIVATION_WATERMARK_MISSING")
        watermark = now
    if activation.get("forward_only") is not True:
        integrity_errors.append("ACTIVATION_FORWARD_ONLY_NOT_TRUE")
    if activation.get("historical_backfill") is not False:
        integrity_errors.append("ACTIVATION_HISTORICAL_BACKFILL_NOT_FALSE")
    if activation.get("selection_uses_outcome") is not False:
        integrity_errors.append("ACTIVATION_SELECTION_USES_OUTCOME_NOT_FALSE")
    for key, expected in MUTATION_CONTRACT.items():
        if activation.get(key) is not expected:
            integrity_errors.append(f"ACTIVATION_{key.upper()}_CONTRACT_VIOLATION")

    expected_git_sha = str(activation.get("source_git_sha") or "") or None
    candidates, malformed = _candidate_rows(shadow_root)
    integrity_errors.extend(f"MALFORMED_CANDIDATE:{name}" for name in malformed)
    for candidate in candidates:
        integrity_errors.extend(
            _candidate_integrity_errors(
                candidate, watermark=watermark, expected_git_sha=expected_git_sha
            )
        )

    states: Counter[str] = Counter()
    room_states: Counter[str] = Counter()
    symbols: set[str] = set()
    terminal_rows: list[dict[str, Any]] = []
    target_rows: list[dict[str, Any]] = []
    stop_rows: list[dict[str, Any]] = []
    decision_latency_min: list[float] = []

    for row in candidates:
        symbol = str(row.get("symbol") or "").upper()
        if symbol:
            symbols.add(symbol)
        room_states[str(row.get("room_state") or "UNKNOWN")] += 1
        outcome = row.get("outcome") if isinstance(row.get("outcome"), Mapping) else {}
        state = str(outcome.get("state") or OPEN)
        terminal = bool(outcome.get("terminal"))
        states[state] += 1
        if terminal:
            terminal_rows.append(row)
        if state == TARGET:
            target_rows.append(row)
        elif state == STOP:
            stop_rows.append(row)
        entry_at = _ts(row.get("entry_at"))
        event_at = _ts(outcome.get("event_at"))
        if entry_at is not None and event_at is not None and event_at >= entry_at:
            decision_latency_min.append((event_at - entry_at).total_seconds() / 60.0)

    target_count = states[TARGET]
    stop_count = states[STOP]
    ambiguous_count = states[AMBIGUOUS]
    horizon_count = states[HORIZON]
    open_count = states[OPEN]
    terminal_count = len(terminal_rows)
    decisive_count = target_count + stop_count
    unique_symbols = len(symbols)

    quality = {
        "target4_first_rate_decisive": _rate(target_count, decisive_count),
        "stop_first_rate_terminal": _rate(stop_count, terminal_count),
        "ambiguous_rate_terminal": _rate(ambiguous_count, terminal_count),
        "horizon_24h_rate_terminal": _rate(horizon_count, terminal_count),
    }

    gate_checks = {
        "forward_integrity": not integrity_errors,
        "terminal_minimum": terminal_count >= PROMOTION_MIN_TERMINAL,
        "decisive_minimum": decisive_count >= PROMOTION_MIN_DECISIVE,
        "unique_symbol_minimum": unique_symbols >= PROMOTION_MIN_UNIQUE_SYMBOLS,
        "target4_first_rate": (
            quality["target4_first_rate_decisive"] is not None
            and quality["target4_first_rate_decisive"] >= MIN_TARGET4_FIRST_RATE_DECISIVE
        ),
        "stop_first_rate": (
            quality["stop_first_rate_terminal"] is not None
            and quality["stop_first_rate_terminal"] <= MAX_STOP_FIRST_RATE_TERMINAL
        ),
        "horizon_rate": (
            quality["horizon_24h_rate_terminal"] is not None
            and quality["horizon_24h_rate_terminal"] <= MAX_HORIZON_24H_RATE_TERMINAL
        ),
        "ambiguous_rate": (
            quality["ambiguous_rate_terminal"] is not None
            and quality["ambiguous_rate_terminal"] <= MAX_AMBIGUOUS_RATE_TERMINAL
        ),
    }

    if integrity_errors:
        decision = "INTEGRITY_FAIL"
    elif (
        terminal_count < WAIT_MIN_TERMINAL
        or decisive_count < WAIT_MIN_DECISIVE
        or unique_symbols < WAIT_MIN_UNIQUE_SYMBOLS
    ):
        decision = "WAIT_SAMPLE"
    elif all(gate_checks.values()):
        decision = "PROMOTION_CANDIDATE"
    else:
        decision = "REVIEW"

    room_blocked_targets = sum(
        str(row.get("room_state") or "").upper() == "BLOCKED" for row in target_rows
    )
    room_blocked_stops = sum(
        str(row.get("room_state") or "").upper() == "BLOCKED" for row in stop_rows
    )

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "research_only": RESEARCH_ONLY,
        "automatic_promotion": AUTOMATIC_PROMOTION,
        "human_review_required": True,
        "decision": decision,
        "observed_at": _iso(now),
        "shadow_model": activation.get("model"),
        "shadow_schema_version": activation.get("schema_version"),
        "activation_watermark_at": activation.get("activation_watermark_at"),
        "source_git_sha": expected_git_sha,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
        "counts": {
            "candidate_total": len(candidates),
            "unique_symbols": unique_symbols,
            "terminal_total": terminal_count,
            "decisive_total": decisive_count,
            "target4_first": target_count,
            "stop_first": stop_count,
            "ambiguous_target_stop_same_1m": ambiguous_count,
            "horizon_24h": horizon_count,
            "open": open_count,
            "malformed_candidate_files": len(malformed),
        },
        "outcome_state_counts": dict(sorted(states.items())),
        "room_state_counts": dict(sorted(room_states.items())),
        "quality": quality,
        "distributions": {
            "risk_pct_all_candidates": _summary(row.get("risk_pct") for row in candidates),
            "mfe_pct_terminal": _summary(
                (row.get("outcome") or {}).get("mfe_pct") for row in terminal_rows
            ),
            "mae_pct_terminal": _summary(
                (row.get("outcome") or {}).get("mae_pct") for row in terminal_rows
            ),
            "decision_latency_min_terminal": _summary(decision_latency_min),
        },
        "room_soft_context_forensic": {
            "room_blocked_target4_first": room_blocked_targets,
            "room_blocked_stop_first": room_blocked_stops,
            "note": "DESCRIPTIVE_ONLY_NOT_AN_ACCEPTANCE_GATE",
        },
        "acceptance_contract": {
            "wait_min_terminal": WAIT_MIN_TERMINAL,
            "wait_min_decisive": WAIT_MIN_DECISIVE,
            "wait_min_unique_symbols": WAIT_MIN_UNIQUE_SYMBOLS,
            "promotion_min_terminal": PROMOTION_MIN_TERMINAL,
            "promotion_min_decisive": PROMOTION_MIN_DECISIVE,
            "promotion_min_unique_symbols": PROMOTION_MIN_UNIQUE_SYMBOLS,
            "min_target4_first_rate_decisive": MIN_TARGET4_FIRST_RATE_DECISIVE,
            "max_stop_first_rate_terminal": MAX_STOP_FIRST_RATE_TERMINAL,
            "max_horizon_24h_rate_terminal": MAX_HORIZON_24H_RATE_TERMINAL,
            "max_ambiguous_rate_terminal": MAX_AMBIGUOUS_RATE_TERMINAL,
            "target4_definition": "+4PCT_FROM_SHADOW_ENTRY_NOT_CANONICAL_TP1",
            "stop_definition": "FROZEN_STRUCTURAL_INVALIDATION_MEDIUM_MOMENTUM_V1_1",
            "automatic_promotion": False,
        },
        "gate_checks": gate_checks,
        "integrity": {
            "status": "PASS" if not integrity_errors else "FAIL",
            "error_count": len(integrity_errors),
            "errors": integrity_errors[:100],
        },
    }
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--shadow-root",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/research/"
            "spot_v4_persistent_opportunity_entry_forward_shadow_v1_2"
        ),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/research/"
            "spot_v4_persistent_opportunity_forward_acceptance_v1"
        ),
    )
    args = parser.parse_args(argv)
    summary = evaluate(args.shadow_root)
    args.output_root.mkdir(parents=True, exist_ok=True)
    _atomic_json(args.output_root / "latest_summary.json", summary)
    stamp = str(summary["observed_at"]).replace(":", "").replace("-", "")
    _atomic_json(args.output_root / "history" / f"{stamp}.json", summary)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 2 if summary["decision"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
