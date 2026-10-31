"""Read-only calendar-WIB activity reporting from canonical Signal Dev snapshot rows.

This is NOT a realized trading PnL or end-of-day lifecycle reconstruction.
Do not infer event dates from latest state when producer timestamps are absent.
"""
from datetime import datetime, timedelta, timezone
from math import ceil
from zoneinfo import ZoneInfo

MODEL = "SPOT_V4_WEB_PERFORMANCE_DAILY_ACTIVITY_V1"
WIB = ZoneInfo("Asia/Jakarta")
EVENT_TYPES = ("SIGNAL_ISSUED", "PAPER_FILLED", "TP1_QUALIFIED", "TP1_OBSERVED_UNQUALIFIED", "INVALIDATED")
LANES = ("FAST", "MEDIUM", "SWING", "UNCLASSIFIED")


class DailyDateError(ValueError):
    """Date parameter is not an exact ISO calendar day."""


def validate_wib_date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise DailyDateError("DATE_MUST_BE_YYYY_MM_DD")
    try:
        day = datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise DailyDateError("DATE_MUST_BE_YYYY_MM_DD") from exc
    if day.strftime("%Y-%m-%d") != value:
        raise DailyDateError("DATE_MUST_BE_YYYY_MM_DD")
    start_local = day.replace(tzinfo=WIB)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def _stamp(raw):
    if not isinstance(raw, str) or not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else None
    except ValueError:
        return None


def _utc(dt):
    return dt.isoformat().replace("+00:00", "Z")


def build_daily_report(source, date_wib, *, page=1, page_size=25):
    """Events by their own producer timestamps, with a distinct issued-day cohort."""
    start, end = validate_wib_date(date_wib)
    if not isinstance(source, dict) or not isinstance(source.get("signal_history"), list):
        raise TypeError("CANONICAL_SIGNAL_HISTORY_MISSING")
    rows = source["signal_history"]
    events = []
    issued = []
    missing = {
        "decision_at": 0,
        "fill_at": 0,
        "tp1_qualified_timestamp": 0,
        "invalid_at": 0,
    }
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("CANONICAL_SIGNAL_ROW_INVALID")
        lane = str(row.get("lane") or "").upper()
        lane = lane if lane in LANES[:3] else "UNCLASSIFIED"
        decision = _stamp(row.get("decision_at"))
        fill = _stamp(row.get("fill_at"))
        first_hit = row.get("first_hit_at") if isinstance(row.get("first_hit_at"), dict) else {}
        tp1 = _stamp(first_hit.get("TP1"))
        invalid = _stamp(row.get("invalid_at"))
        qualified_tp1 = row.get("execution_tp1_hit") is True

        if row.get("decision_at") and decision is None:
            missing["decision_at"] += 1
        if row.get("fill_at") and fill is None:
            missing["fill_at"] += 1
        if qualified_tp1 and tp1 is None:
            missing["tp1_qualified_timestamp"] += 1
        if row.get("invalid_at") and invalid is None:
            missing["invalid_at"] += 1

        if decision is not None and start <= decision < end:
            issued.append(row)
        for kind, stamp in (
            ("SIGNAL_ISSUED", decision),
            ("PAPER_FILLED", fill),
            ("TP1_QUALIFIED" if qualified_tp1 else "TP1_OBSERVED_UNQUALIFIED", tp1),
            ("INVALIDATED", invalid),
        ):
            if stamp is None or not (start <= stamp < end):
                continue
            events.append({
                "event_type": kind,
                "event_at_utc": _utc(stamp),
                "event_at_wib": stamp.astimezone(WIB).isoformat(),
                "symbol": row.get("symbol"),
                "lane": lane,
                "signal_id": row.get("signal_id"),
                "public_signal_id": row.get("public_signal_id"),
                "lifecycle_state_current": row.get("lifecycle_state"),
                "entry_reference": row.get("entry_reference"),
                "fill_price": row.get("fill_price"),
                "tp1_execution_qualified": qualified_tp1 if kind.startswith("TP1_") else None,
            })

    events.sort(key=lambda x: (
        x["event_at_utc"], str(x.get("signal_id") or ""),
        x["event_type"],
    ), reverse=True)
    counts = {name: 0 for name in EVENT_TYPES}
    per_lane = {lane: {event: 0 for event in EVENT_TYPES} for lane in LANES}
    for event in events:
        counts[event["event_type"]] += 1
        per_lane[event["lane"]][event["event_type"]] += 1
    n = len(events)
    size = min(100, max(10, int(page_size)))
    pages = max(1, ceil(n / size))
    current = min(pages, max(1, int(page)))
    offset = (current - 1) * size
    ui = dict(source.get("ui") or {})
    ui.update({
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
        "market_fetch": False,
        "automatic_promotion": False,
        "realized_pnl_available": False,
    })
    return {
        "model": MODEL,
        "schema_version": "1.0.0",
        "date_wib": date_wib,
        "period": {
            "mode": "SINGLE_CALENDAR_DAY_WIB",
            "timezone": "Asia/Jakarta",
            "start_wib": start.astimezone(WIB).isoformat(),
            "end_wib_exclusive": end.astimezone(WIB).isoformat(),
            "start_utc": _utc(start),
            "end_utc_exclusive": _utc(end),
            "event_time_basis": "EACH_PRODUCER_EVENT_TIMESTAMP",
        },
        "activation_watermark": source.get("activation_watermark"),
        "summary": {
            "scope": "POST_ACTIVATION_CANONICAL_SIGNAL_DEV_EVENTS_ON_SELECTED_DATE",
            "signal_issued": counts["SIGNAL_ISSUED"],
            "paper_filled": counts["PAPER_FILLED"],
            "tp1_qualified": counts["TP1_QUALIFIED"],
            "tp1_observed_unqualified": counts["TP1_OBSERVED_UNQUALIFIED"],
            "invalidated": counts["INVALIDATED"],
            "event_count": n,
            "unique_signals_with_activity": len({
                x["signal_id"] for x in events if x.get("signal_id")
            }),
            "by_lane": per_lane,
        },
        "issued_cohort_current": {
            "scope": "SIGNALS_ISSUED_ON_SELECTED_DAY_LATEST_SNAPSHOT_STATUS_NOT_END_OF_DAY",
            "issued_count": len(issued),
            "filled_as_of_snapshot": sum(row.get("fill_at") is not None for row in issued),
            "tp1_qualified_as_of_snapshot": sum(row.get("execution_tp1_hit") is True for row in issued),
            "currently_terminal": sum(row.get("terminal") is True for row in issued),
            "as_of_source_evaluated_at": ui.get("source_evaluated_at"),
        },
        "data_quality": {
            "missing_or_invalid_event_timestamps_in_source": missing,
            "tp1_qualified_without_timestamp_excluded_from_daily_events": missing["tp1_qualified_timestamp"],
            "raw_tp1_without_execution_qualification_reported_separately": True,
            "historical_end_of_day_status_available": False,
            "realized_pnl_available": False,
        },
        "rows": events[offset:offset + size],
        "pagination": {
            "page": current, "page_size": size, "total": n, "pages": pages,
            "from": offset + 1 if n else 0, "to": min(offset + size, n),
        },
        "ui": ui,
    }
