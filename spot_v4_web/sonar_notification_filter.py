"""Read-only Sonar notification filter (presentation only, no authority).

Applies the filter stack from report 8.10.7 to current Sonar rows:
1. First pulse per opportunity (sonar_pulse_count == 1).
2. State IGNITION or attention_score >= 45.
3. Cross confirmation: SOURCE_OVERLAP or WINDOW_ALIGNED_UP.
4. VOLUME_ACCELERATION / TAKER_BUY_DOMINANT lowers priority (tier B).
5. Max 3 coins per WIB day, sorted by score, rank #1 first.

This module never fetches the market and never gives BUY/SELL/READY.
decision_authority=NONE, execution_effect=NONE.
"""

from datetime import datetime, timezone, timedelta

FILTER_MODEL = "SPOT_V4_WEB_SONAR_NOTIFICATION_FILTER_V1"
CONFIRM_FLAGS = ("SOURCE_OVERLAP", "WINDOW_ALIGNED_UP")
PENALTY_FLAGS = ("VOLUME_ACCELERATION", "TAKER_BUY_DOMINANT")
MAX_CANDIDATES_PER_DAY = 3
MIN_SCORE_OR_IGNITION = 45
PREFERRED_HOUR_FROM_WIB = 8
PREFERRED_HOUR_TO_WIB = 19
WIB = timezone(timedelta(hours=7))

RULES = [
    "Pulse pertama per opportunity (sonar_pulse_count == 1).",
    "State IGNITION atau skor >= 45.",
    "Konfirmasi silang: SOURCE_OVERLAP atau WINDOW_ALIGNED_UP.",
    "Priority A tanpa VOLUME_ACCELERATION/TAKER_BUY_DOMINANT; Priority B dengan penanda itu.",
    "Maksimal 3 coin per hari WIB, urut skor tertinggi.",
]


def _flags(row):
    return {str(f).upper() for f in (row.get("evidence_flags") or []) if f}


def _wib_date(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(WIB).date().isoformat()


def evaluate_row(row):
    """Evaluate one Sonar row. Returns dict with pass flag, reasons, tier, flags."""
    flags = _flags(row)
    state = str(row.get("sonar_state") or "").upper()
    try:
        score = int(row.get("attention_score") or 0)
    except (TypeError, ValueError):
        score = 0
    try:
        pulse_count = int(row.get("sonar_pulse_count") or 0)
    except (TypeError, ValueError):
        pulse_count = 0
    reasons = []
    if pulse_count != 1:
        reasons.append("BUKAN_PULSE_PERTAMA")
    if state != "IGNITION" and score < MIN_SCORE_OR_IGNITION:
        reasons.append("STATE_BUKAN_IGNITION_DAN_SKOR_LT_45")
    confirmation = sorted(flags & set(CONFIRM_FLAGS))
    if not confirmation:
        reasons.append("TANPA_SOURCE_OVERLAP_ATAU_WINDOW_ALIGNED_UP")
    penalty = sorted(flags & set(PENALTY_FLAGS))
    passed = not reasons
    tier = None
    if passed:
        tier = "A" if not penalty else "B"
    return {
        "passed": passed,
        "reasons": reasons,
        "tier": tier,
        "score": score,
        "pulse_count": pulse_count,
        "confirmation_flags": confirmation,
        "penalty_flags": penalty,
        "flags": sorted(flags),
    }


def _candidate(row, evaluation, rank):
    features = row.get("features") or {}
    return {
        "rank": rank,
        "symbol": row.get("symbol"),
        "opportunity_id": row.get("opportunity_id"),
        "attention_score": row.get("attention_score"),
        "sonar_state": row.get("sonar_state"),
        "sonar_pulse_label": row.get("sonar_pulse_label"),
        "tier": evaluation["tier"],
        "confirmation_flags": evaluation["confirmation_flags"],
        "penalty_flags": evaluation["penalty_flags"],
        "flags": evaluation["flags"],
        "motion_lane": row.get("motion_lane"),
        "source_class": row.get("source_class"),
        "change_1h_pct": features.get("change_1h_pct"),
        "change_24h_pct": features.get("change_24h_pct"),
        "last_seen_at": row.get("last_seen_at"),
    }


def build_notification_filter(source, *, now_utc=None):
    """Build the read-only notification filter payload from a Sonar snapshot."""
    source = source or {}
    rows = list(source.get("rows") or [])
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    wib_now = now.astimezone(WIB)
    fallback_date = _wib_date(source.get("evaluated_at")) or wib_now.date().isoformat()

    rejected = {}
    eligible = []
    for row in rows:
        evaluation = evaluate_row(row)
        if not evaluation["passed"]:
            for reason in evaluation["reasons"]:
                rejected[reason] = rejected.get(reason, 0) + 1
            continue
        day = _wib_date(row.get("last_seen_at")) or fallback_date
        eligible.append((day, row, evaluation))

    eligible.sort(
        key=lambda item: (
            item[0],
            0 if item[2]["tier"] == "A" else 1,
            -item[2]["score"],
            str(item[1].get("symbol") or ""),
        )
    )

    per_day = {}
    candidates = []
    capped = 0
    for day, row, evaluation in eligible:
        count = per_day.get(day, 0)
        if count >= MAX_CANDIDATES_PER_DAY:
            capped += 1
            continue
        per_day[day] = count + 1
        candidates.append(_candidate(row, evaluation, count + 1))

    out_of_window = wib_now.hour < PREFERRED_HOUR_FROM_WIB or wib_now.hour >= PREFERRED_HOUR_TO_WIB
    return {
        "model": FILTER_MODEL,
        "schema_version": "1.0.0",
        "source_evaluated_at": source.get("evaluated_at"),
        "evaluated_at_utc": now.isoformat(),
        "evaluated_hour_wib": wib_now.hour,
        "preferred_window": {
            "from_hour_wib": PREFERRED_HOUR_FROM_WIB,
            "to_hour_wib": PREFERRED_HOUR_TO_WIB,
        },
        "in_preferred_window": not out_of_window,
        "rules": list(RULES),
        "counts": {
            "scanned": len(rows),
            "eligible": len(eligible),
            "returned": len(candidates),
            "capped_per_day": capped,
            "rejected": rejected,
        },
        "candidates": candidates,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
        "market_fetch": False,
    }
