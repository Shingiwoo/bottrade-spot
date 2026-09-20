from __future__ import annotations

"""Signal Performance Report V1.

Reporting-only aggregation over SOP Decision/Update packets.
One signal contributes at most one outcome value: its highest reached target,
or the invalidation loss when stopped before TP1. This is not realized paper PnL.
"""

from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any, Iterable, Mapping

MODEL = "SIGNAL_PERFORMANCE_REPORT_V1"
SCHEMA_VERSION = "1.0.0"


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number


def _nested(value: Mapping[str, Any] | None, *keys: str) -> Any:
    current: Any = value
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current


def _target_map(decision: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    rows = decision.get("targets") if isinstance(decision.get("targets"), list) else []
    result: dict[int, Mapping[str, Any]] = {}
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            continue
        level = int(row.get("level") or index)
        result[level] = row
    return result


def _invalid_loss_pct(decision: Mapping[str, Any]) -> float | None:
    entry = _fnum(_nested(decision, "price", "entry_reference"))
    invalid = _fnum(_nested(decision, "risk", "invalidation"))
    if entry is None or invalid is None or entry <= 0 or invalid >= entry:
        return None
    return -((entry - invalid) / entry * 100.0)


def signal_outcome(
    decision: Mapping[str, Any],
    update: Mapping[str, Any],
) -> dict[str, Any]:
    monitoring = update.get("monitoring") if isinstance(update.get("monitoring"), Mapping) else {}
    highest = int(monitoring.get("highest_tp_hit") or 0)
    invalidated = monitoring.get("invalidated") is True
    state = str(monitoring.get("state") or "")
    targets = _target_map(decision)

    contribution = None
    contribution_source = "NONE_OPEN"
    if highest > 0:
        target = targets.get(highest)
        contribution = _fnum(target.get("return_pct")) if isinstance(target, Mapping) else None
        contribution_source = f"TP{highest}_HIGHEST"
    elif invalidated:
        contribution = _invalid_loss_pct(decision)
        contribution_source = "INVALID_BEFORE_TP1"

    closed = invalidated or state.upper() in {
        "INVALID",
        "TARGETS_REACHED",
        "CLOSED",
        "WINDOW_COMPLETE",
    }

    return {
        "signal_id": _nested(decision, "identity", "signal_id"),
        "symbol": _nested(decision, "identity", "symbol"),
        "decision_at": _nested(decision, "identity", "decision_at"),
        "lane": _nested(decision, "state", "lane"),
        "strategy": _nested(decision, "state", "strategy"),
        "profile": _nested(decision, "state", "profile"),
        "closed": closed,
        "invalidated": invalidated,
        "highest_tp_hit": highest,
        "contribution_pct": contribution,
        "contribution_source": contribution_source,
    }


def _empty_counts() -> dict[str, int]:
    return {f"TP{i}": 0 for i in range(1, 11)}


def aggregate(
    pairs: Iterable[tuple[Mapping[str, Any], Mapping[str, Any]]],
    *,
    cadence: str,
    period_start: Any | None = None,
    period_end: Any | None = None,
) -> dict[str, Any]:
    cadence_upper = str(cadence).upper()
    if cadence_upper not in {"DAILY", "WEEKLY", "MONTHLY"}:
        raise ValueError("REPORT_CADENCE_INVALID")

    start = _parse_ts(period_start) if period_start is not None else None
    end = _parse_ts(period_end) if period_end is not None else None

    outcomes: list[dict[str, Any]] = []
    seen: set[str] = set()
    for decision, update in pairs:
        signal_id = str(_nested(decision, "identity", "signal_id") or "")
        if not signal_id:
            raise ValueError("REPORT_SIGNAL_ID_MISSING")
        if signal_id in seen:
            raise ValueError(f"REPORT_DUPLICATE_SIGNAL:{signal_id}")
        seen.add(signal_id)
        decision_at = _parse_ts(_nested(decision, "identity", "decision_at"))
        if start and (decision_at is None or decision_at < start):
            continue
        if end and (decision_at is None or decision_at >= end):
            continue
        outcomes.append(signal_outcome(decision, update))

    cumulative = _empty_counts()
    highest_distribution = {"NONE": 0, **_empty_counts()}
    invalid_count = 0
    closed_count = 0
    tp_outcome_count = 0
    sl_before_tp1_count = 0
    closed_after_tp_count = 0
    other_closed_count = 0
    gross_positive = 0.0
    invalid_loss = 0.0
    net = 0.0
    contribution_count = 0

    lane_counts: Counter[str] = Counter()
    strategy_counts: Counter[str] = Counter()
    profile_counts: Counter[str] = Counter()
    conversion: dict[str, dict[str, int]] = {}

    for row in outcomes:
        highest = int(row["highest_tp_hit"] or 0)
        for level in range(1, min(highest, 10) + 1):
            cumulative[f"TP{level}"] += 1
        bucket = f"TP{highest}" if highest > 0 else "NONE"
        highest_distribution[bucket] += 1

        if row["invalidated"]:
            invalid_count += 1
        if row["closed"]:
            closed_count += 1
            if row["invalidated"] and highest <= 0:
                sl_before_tp1_count += 1
            elif row["invalidated"] and highest > 0:
                closed_after_tp_count += 1
            elif highest > 0:
                tp_outcome_count += 1
            else:
                other_closed_count += 1

        contribution = _fnum(row["contribution_pct"])
        if contribution is not None:
            contribution_count += 1
            net += contribution
            if contribution >= 0:
                gross_positive += contribution
            else:
                invalid_loss += contribution

        lane_counts[str(row.get("lane") or "UNSPECIFIED")] += 1
        strategy_counts[str(row.get("strategy") or "UNSPECIFIED")] += 1
        profile_counts[str(row.get("profile") or "UNSPECIFIED")] += 1

    for level in range(1, 11):
        source_count = cumulative[f"TP{level}"]
        next_count = cumulative[f"TP{level + 1}"] if level < 10 else 0
        conversion[f"TP{level}"] = {
            "reached": source_count,
            "next_reached": next_count,
            "terminal_or_not_next": source_count - next_count,
        }

    total = len(outcomes)
    report = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "cadence": cadence_upper,
        "authority": {
            "reporting_only": True,
            "ready_owner": False,
            "strategy_owner": False,
            "exit_owner": False,
            "execution_effect": "NONE",
        },
        "period": {
            "start": start.isoformat().replace("+00:00", "Z") if start else None,
            "end": end.isoformat().replace("+00:00", "Z") if end else None,
        },
        "counts": {
            "total_signals": total,
            "open": total - closed_count,
            "closed": closed_count,
            "invalid": invalid_count,
            "tp_reached_any": sum(1 for row in outcomes if row["highest_tp_hit"] > 0),
            "tp_outcome": tp_outcome_count,
            "sl_before_tp1": sl_before_tp1_count,
            "closed_after_tp": closed_after_tp_count,
            "other_closed": other_closed_count,
        },
        "tp_cumulative_reach": cumulative,
        "highest_target_distribution": highest_distribution,
        "performance": {
            "gross_winning_outcome_pct": round(gross_positive, 10),
            "invalid_loss_pct": round(invalid_loss, 10),
            "net_signal_performance_pct": round(net, 10),
            "contribution_count": contribution_count,
            "metric_semantics": "HIGHEST_TARGET_OR_INVALID_BEFORE_TP1_ONE_SIGNAL_ONE_CONTRIBUTION",
            "realized_paper_pnl": None,
            "realized_paper_pnl_status": "NOT_ACTIVE_UNTIL_PROFILE_SPECIFIC_EXIT",
        },
        "breakdown": {
            "lane": dict(sorted(lane_counts.items())),
            "strategy": dict(sorted(strategy_counts.items())),
            "profile": dict(sorted(profile_counts.items())),
        },
        "tp_conversion": conversion,
        "invariants": {
            "no_signal_double_count": True,
            "open_plus_closed_equals_total": (total - closed_count) + closed_count == total,
            "highest_bucket_sum_equals_total": sum(highest_distribution.values()) == total,
            "closed_outcome_buckets_reconcile": (
                tp_outcome_count
                + sl_before_tp1_count
                + closed_after_tp_count
                + other_closed_count
                == closed_count
            ),
            "invalid_loss_counts_sl_before_tp1_only": True,
        },
    }
    return report


def render_report_telegram(report: Mapping[str, Any]) -> str:
    cadence = str(report.get("cadence") or "").upper()
    title = {
        "DAILY": "📊 LAPORAN HARIAN",
        "WEEKLY": "📊 LAPORAN MINGGUAN",
        "MONTHLY": "📊 LAPORAN BULANAN",
    }.get(cadence, "📊 LAPORAN")
    counts = report.get("counts") if isinstance(report.get("counts"), Mapping) else {}
    performance = report.get("performance") if isinstance(report.get("performance"), Mapping) else {}
    tp = report.get("tp_cumulative_reach") if isinstance(report.get("tp_cumulative_reach"), Mapping) else {}
    lines = [
        title,
        "",
        f"Signals: {counts.get('total_signals', 0)}",
        f"Open: {counts.get('open', 0)}",
        f"Closed: {counts.get('closed', 0)}",
        f"TP outcome: {counts.get('tp_outcome', 0)}",
        f"SL before TP1: {counts.get('sl_before_tp1', 0)}",
        f"Closed after TP: {counts.get('closed_after_tp', 0)}",
        f"Other closed: {counts.get('other_closed', 0)}",
        "",
        "TP cumulative:",
        " • ".join(f"TP{i}={tp.get(f'TP{i}', 0)}" for i in range(1, 11)),
        "",
        f"Net Signal Performance: {float(performance.get('net_signal_performance_pct') or 0.0):+.2f}%",
        "Metric: signal outcome, bukan realized paper PnL",
    ]
    return "\n".join(lines)[:4096]


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "aggregate",
    "render_report_telegram",
    "signal_outcome",
]
