from __future__ import annotations

"""MACRO-M4 point-in-time Current Macro Context.

Builds one shared, observational macro context for a Unified BS cycle from the
active frozen baseline plus the newest causally-valid M2/M3 evidence. Missing or
stale macro evidence degrades only the macro plane; it never fails core market
context.
"""

from datetime import UTC, datetime
import math
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .macro_baseline_v1 import validate_baseline
from .macro_calendar_overlay_v1 import load_active_overlay, validate_overlay
from .macro_schedule_addendum_v1 import load_addendum, validate_addendum
from .macro_revision_v1 import (
    ACTIVE_POINTER_MODEL as REVISION_POINTER_MODEL,
    evaluate_reforecast_requirement,
    validate_revision,
)

MODEL = "SPOT_V4_CURRENT_MACRO_CONTEXT_V1"
SCHEMA_VERSION = "1.1.0"
WIB = ZoneInfo("Asia/Jakarta")
DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"


class CurrentMacroContextError(ValueError):
    pass


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _hash(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return "CMC-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        raise CurrentMacroContextError(f"MACRO_STATE_JSON_INVALID:{path}:{exc}") from exc
    if not isinstance(value, Mapping):
        raise CurrentMacroContextError(f"MACRO_STATE_JSON_NOT_OBJECT:{path}")
    return dict(value)


def _unavailable(as_of: datetime, reason: str, degraded: Sequence[str] = ()) -> dict[str, Any]:
    row = {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "macro_context_id": None,
        "status": "UNAVAILABLE",
        "generated_at": _iso(as_of),
        "as_of_timestamp": _iso(as_of),
        "as_of_wib": as_of.astimezone(WIB).isoformat(),
        "baseline_id": None,
        "active_revision_id": None,
        "week_id": None,
        "sop_version": None,
        "event_state_id": None,
        "reaction_snapshot_id": None,
        "reaction_source_status": "NO_SNAPSHOT",
        "reaction_source_complete": False,
        "reaction_missing_sources": [],
        "reaction_expected_event_id": None,
        "reaction_latest_historical_event_id": None,
        "macro_path_review_status": "UNAVAILABLE",
        "macro_path_review_required": False,
        "last_event_name": None,
        "last_event_observed_at_wib": None,
        "weekly_regime": None,
        "macro_cluster_state": {},
        "macro_consistency": None,
        "financial_conditions": None,
        "liquidity_regime": None,
        "macro_confidence": None,
        "btc_base_path": [],
        "btc_bull_path": [],
        "btc_bear_path": [],
        "btc_bull_switch": None,
        "btc_bear_switch": None,
        "btc_path_state": "UNAVAILABLE",
        "major_support": [],
        "major_resistance": [],
        "next_event_id": None,
        "next_event_name": None,
        "next_event_at_wib": None,
        "minutes_to_event": None,
        "event_cluster_id": None,
        "event_risk": None,
        "previous_original": None,
        "previous_revised": None,
        "consensus": None,
        "actual": None,
        "actual_verified": False,
        "surprise": None,
        "surprise_class": None,
        "pre_priced_state": "UNAVAILABLE",
        "reaction_timing": "UNAVAILABLE",
        "catalyst_state": "UNAVAILABLE",
        "transmission_conflict_state": "UNAVAILABLE",
        "US2Y": None,
        "US10Y": None,
        "DXY": None,
        "VIX": None,
        "oil": None,
        "equity_risk": None,
        "ETF_or_institutional_state": None,
        "btc_price": None,
        "btc_technical_acceptance": None,
        "btc_OI": None,
        "btc_funding": None,
        "btc_taker": None,
        "btc_spot_flow": None,
        "path_status": "UNAVAILABLE",
        "reforecast_required": False,
        "rebase_reason": None,
        "macro_alignment": "UNAVAILABLE",
        "macro_risk": "UNAVAILABLE",
        "source_freshness": [],
        "source_complete": False,
        "degraded_sources": [reason, *list(degraded)],
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }
    return row


def _choose_causal(rows: Sequence[Mapping[str, Any]], *, as_of: datetime, schema: str) -> dict[str, Any] | None:
    eligible: list[tuple[datetime, dict[str, Any]]] = []
    for raw in rows:
        if raw.get("schema") != schema:
            continue
        stamp = _parse_dt(raw.get("observed_at"))
        if stamp is None or stamp > as_of:
            continue
        eligible.append((stamp, dict(raw)))
    if not eligible:
        return None
    eligible.sort(key=lambda pair: pair[0])
    return eligible[-1][1]


def _calendar_events(
    baseline: Mapping[str, Any],
    revision: Mapping[str, Any] | None = None,
    overlay: Mapping[str, Any] | None = None,
    schedule_addendum: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Return the active calendar without mutating the frozen baseline.

    A revision may add/replace scheduled events discovered after the baseline
    was frozen. Rows are merged by event_id; revision rows win. This keeps
    baseline immutability while allowing CURRENT_MACRO_CONTEXT to present the
    next verified event instead of going blank after the original calendar is
    exhausted.
    """
    merged: dict[str, dict[str, Any]] = {}
    anonymous: list[dict[str, Any]] = []
    for source in (
        baseline.get("scheduled_events") or [],
        (revision or {}).get("scheduled_events") or [],
        (overlay or {}).get("scheduled_events") or [],
        (schedule_addendum or {}).get("scheduled_events") or [],
    ):
        for raw in source:
            if not isinstance(raw, Mapping):
                continue
            row = dict(raw)
            event_id = str(row.get("event_id") or "").strip()
            if event_id:
                merged[event_id] = row
            else:
                anonymous.append(row)
    return [*merged.values(), *anonymous]


def _next_event(
    baseline: Mapping[str, Any],
    as_of: datetime,
    revision: Mapping[str, Any] | None = None,
    overlay: Mapping[str, Any] | None = None,
    schedule_addendum: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    for raw in _calendar_events(baseline, revision, overlay, schedule_addendum):
        stamp = _parse_dt(raw.get("scheduled_at_utc"))
        if stamp is None or stamp < as_of:
            continue
        candidates.append((stamp, dict(raw)))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0])
    return candidates[0][1]


def build_current_macro_context(
    *,
    baseline: Mapping[str, Any] | None,
    as_of: Any,
    event_states: Sequence[Mapping[str, Any]] = (),
    reaction_snapshots: Sequence[Mapping[str, Any]] = (),
    active_revision: Mapping[str, Any] | None = None,
    active_calendar_overlay: Mapping[str, Any] | None = None,
    active_schedule_addendum: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    point = _parse_dt(as_of)
    if point is None:
        raise CurrentMacroContextError("MACRO_CONTEXT_AS_OF_INVALID")
    if not baseline:
        return _unavailable(point, "ACTIVE_BASELINE_MISSING")

    try:
        base = validate_baseline(baseline, require_content_hash=("content_hash" in baseline))
    except Exception as exc:
        return _unavailable(point, f"ACTIVE_BASELINE_INVALID:{type(exc).__name__}")

    generated = _parse_dt(base.get("generated_at"))
    valid_from = _parse_dt(base.get("valid_from"))
    valid_until = _parse_dt(base.get("valid_until"))
    degraded: list[str] = []
    # The M1 contract is valid even if calendar or consensus coverage is
    # incomplete. Explicitly degrade data quality instead of green AVAILABLE.
    coverage = base.get("completeness") or {}
    if coverage.get("calendar") != "CALENDAR_VERIFIED":
        degraded.append("MACRO_CALENDAR_PARTIAL")
    if coverage.get("consensus") in {"UNVERIFIED_PENDING", "UNAVAILABLE"}:
        degraded.append("MACRO_CONSENSUS_UNVERIFIED")
    if generated is None or generated > point:
        return _unavailable(point, "ACTIVE_BASELINE_FUTURE_OR_INVALID")
    if valid_from is not None and point < valid_from:
        return _unavailable(point, "ACTIVE_BASELINE_NOT_YET_VALID")
    status = "AVAILABLE"
    if valid_until is not None and point >= valid_until:
        status = "STALE"
        degraded.append("ACTIVE_BASELINE_EXPIRED")

    event = _choose_causal(
        event_states, as_of=point, schema="SPOT_V4_MACRO_EVENT_STATE_V1"
    )
    # M3 is event-scoped. An FOMC reaction from yesterday is not a "mismatch"
    # with today's Michigan actual: it is a valid historic event with no
    # matching Michigan reaction yet. Never reattach a previous event's flow.
    candidates = [
        row for row in reaction_snapshots
        if event is not None
        and row.get("event_id") == event.get("event_id")
        and row.get("event_state_id") == event.get("event_state_id")
        and row.get("baseline_id") == base.get("baseline_id")
    ]
    reaction = _choose_causal(
        candidates, as_of=point, schema="SPOT_V4_MACRO_REACTION_SNAPSHOT_V1"
    )
    event_lifecycle = str(event.get("lifecycle") or "") if event else ""
    reaction_pending = event_lifecycle in {
        "OFFICIAL_ACTUAL", "TRANSMISSION_PENDING", "REACTION_PENDING"
    } and reaction is None
    if reaction_pending:
        degraded.append("REACTION_PENDING_FOR_EVENT")

    revision = dict(active_revision) if isinstance(active_revision, Mapping) else {}
    revision_at = _parse_dt(revision.get("activated_at") or revision.get("observed_at"))
    if revision and (revision_at is None or revision_at > point):
        degraded.append("ACTIVE_REVISION_FUTURE_OR_INVALID")
        revision = {}
    if revision:
        try:
            validate_revision(
                revision,
                baseline=base,
                require_content_hash=("content_hash" in revision),
            )
        except Exception as exc:
            degraded.append(f"ACTIVE_REVISION_INVALID:{type(exc).__name__}")
            revision = {}
            revision_at = None

    overlay = dict(active_calendar_overlay) if isinstance(active_calendar_overlay, Mapping) else {}
    if overlay:
        try:
            if not revision:
                raise ValueError("REVISION_REQUIRED_FOR_CALENDAR_OVERLAY")
            overlay = validate_overlay(overlay, baseline=base, revision=revision)
            if (_parse_dt(overlay.get("published_at")) or point) > point:
                overlay = {}
        except Exception as exc:
            degraded.append(f"ACTIVE_CALENDAR_OVERLAY_INVALID:{type(exc).__name__}")
            overlay = {}

    schedule_addendum = {}
    if active_schedule_addendum:
        try:
            schedule_addendum = validate_addendum(active_schedule_addendum, baseline=base)
            if (_parse_dt(schedule_addendum.get("published_at")) or point) > point:
                schedule_addendum = {}
        except Exception as exc:
            return _unavailable(point, f"ACTIVE_SCHEDULE_ADDENDUM_INVALID:{type(exc).__name__}")
    path = _mapping(base.get("btc_path"))
    next_event = _next_event(base, point, revision, overlay, schedule_addendum)
    next_at = _parse_dt(next_event.get("scheduled_at_utc")) if next_event else None
    minutes_to_event = (
        round((next_at - point).total_seconds() / 60.0, 3)
        if next_at is not None else None
    )

    cross = _mapping(reaction.get("cross_market")) if reaction else {}
    flow = _mapping(reaction.get("flow")) if reaction else {}
    futures = _mapping(flow.get("futures"))
    spot = _mapping(flow.get("spot"))
    technical = _mapping(reaction.get("technical")) if reaction else {}

    if revision:
        path_status = str(revision.get("path_status") or "MINOR_REVISE")
    elif event_lifecycle in {"OFFICIAL_ACTUAL", "TRANSMISSION_PENDING", "REACTION_PENDING"} and not reaction:
        path_status = "UNRESOLVED"
    else:
        path_status = "KEEP"

    event_id = event.get("event_id") if event else None
    event_cluster_id = event.get("event_cluster_id") if event else (
        next_event.get("event_cluster_id") if next_event else None
    )
    current_event = event if event else next_event or {}
    identity = {
        "baseline_id": base.get("baseline_id"),
        "active_revision_id": revision.get("revision_id"),
        "calendar_overlay_content_hash": overlay.get("content_hash"),
        "schedule_addendum_content_hash": schedule_addendum.get("content_hash"),
        "event_state_id": event.get("event_state_id") if event else None,
        "reaction_snapshot_id": reaction.get("reaction_snapshot_id") if reaction else None,
        "as_of": _iso(point),
    }

    freshness = [{
        "source": "MACRO_BASELINE",
        "source_id": base.get("baseline_id"),
        "observed_at": base.get("generated_at"),
        "age_seconds": max(0.0, (point - generated).total_seconds()) if generated else None,
    }]
    if event:
        event_at = _parse_dt(event.get("observed_at"))
        freshness.append({
            "source": "MACRO_EVENT_STATE",
            "source_id": event.get("event_state_id"),
            "observed_at": event.get("observed_at"),
            "age_seconds": max(0.0, (point-event_at).total_seconds()) if event_at else None,
        })
    if reaction:
        reaction_at = _parse_dt(reaction.get("observed_at"))
        freshness.append({
            "source": "MACRO_REACTION_SNAPSHOT",
            "source_id": reaction.get("reaction_snapshot_id"),
            "observed_at": reaction.get("observed_at"),
            "age_seconds": max(0.0, (point-reaction_at).total_seconds()) if reaction_at else None,
        })
    if revision:
        freshness.append({
            "source": "MACRO_REVISION",
            "source_id": revision.get("revision_id"),
            "observed_at": _iso(revision_at) if revision_at else revision.get("generated_at"),
            "age_seconds": max(0.0, (point-revision_at).total_seconds()) if revision_at else None,
        })

    if overlay:
        freshness.append({
            "source": "MACRO_CALENDAR_OVERLAY",
            "source_id": overlay.get("content_hash"),
            "observed_at": overlay.get("published_at"),
            "age_seconds": max(0.0, (point-_parse_dt(overlay["published_at"])).total_seconds()),
        })

    if schedule_addendum:
        ad_time = _parse_dt(schedule_addendum.get("published_at"))
        freshness.append({
            "source": "MACRO_SCHEDULE_ADDENDUM",
            "source_id": schedule_addendum.get("content_hash"),
            "observed_at": schedule_addendum.get("published_at"),
            "age_seconds": max(0.0, (point-ad_time).total_seconds()) if ad_time else None,
        })

    # A complete weekly M1/M7 macro context does not mean M3 market reaction
    # has complete cross-market evidence. Keep independent status families.
    reaction_missing: list[str] = []
    if reaction:
        reaction_at = _parse_dt(reaction.get("observed_at"))
        for instrument in ("us2y", "us10y", "dxy", "oil"):
            row = _mapping(cross.get(instrument))
            value = row.get("value")
            source_at = _parse_dt(row.get("observed_at"))
            source_causal = (
                reaction_at is not None and source_at is not None
                and 0 <= (reaction_at - source_at).total_seconds() <= 600
            )
            try:
                value_ok = not isinstance(value, bool) and math.isfinite(float(value))
            except (TypeError, ValueError):
                value_ok = False
            if (str(row.get("status") or "") != "AVAILABLE"
                    or not value_ok or not row.get("source")
                    or not source_causal):
                reaction_missing.append("M3_" + instrument.upper() + "_MISSING")
        for value, label in (
            (spot.get("volume_1h_quote"), "M3_BTC_SPOT_VOLUME_MISSING"),
            (spot.get("taker_buy_ratio_1h"), "M3_BTC_SPOT_TAKER_MISSING"),
            (_mapping(futures.get("open_interest")).get("current_value"), "M3_BTC_OI_MISSING"),
            (futures.get("funding_rate_pct"), "M3_BTC_FUNDING_MISSING"),
            (futures.get("taker_buy_sell_ratio"), "M3_BTC_FUTURES_TAKER_MISSING"),
        ):
            try:
                good = not isinstance(value, bool) and math.isfinite(float(value))
            except (TypeError, ValueError):
                good = False
            if not good:
                reaction_missing.append(label)
    reaction_source_status = (
        "PENDING_EVENT_REACTION" if reaction_pending else
        "NO_SNAPSHOT" if not reaction else
        "PARTIAL" if reaction_missing else "COMPLETE"
    )
    # A post-release official actual newer than the active revision requires a
    # fresh operator review. Preserve the frozen baseline and old R1 forecast.
    revision_event_id = revision.get("source_event_state_id") if revision else None
    path_review_required = bool(
        event_lifecycle == "OFFICIAL_ACTUAL"
        and event.get("event_state_id")
        and revision_event_id != event.get("event_state_id")
        and (
            not revision
            or (
                _parse_dt(event.get("observed_at")) is not None
                and revision_at is not None
                and _parse_dt(event.get("observed_at")) > revision_at
            )
        )
    )
    path_review_status = "REVIEW_REQUIRED_NEW_OFFICIAL_ACTUAL" if path_review_required else (
        "NO_ACTIVE_REVISION" if not revision else "REVIEWED_OR_UNCHANGED"
    )
    if reaction and reaction_missing and event_lifecycle == "OFFICIAL_ACTUAL":
        degraded.append("REACTION_SOURCES_PARTIAL")
    reforecast = evaluate_reforecast_requirement(
        event,
        reaction,
        active_revision=revision,
    )
    source_complete = status == "AVAILABLE" and not degraded
    return {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "macro_context_id": _hash(identity),
        "status": status,
        "generated_at": _iso(point),
        "as_of_timestamp": _iso(point),
        "as_of_wib": point.astimezone(WIB).isoformat(),
        "baseline_id": base.get("baseline_id"),
        "active_revision_id": revision.get("revision_id"),
        "week_id": base.get("week_id"),
        "sop_version": base.get("sop_version"),
        "event_state_id": event.get("event_state_id") if event else None,
        "reaction_snapshot_id": reaction.get("reaction_snapshot_id") if reaction else None,
        "reaction_source_status": reaction_source_status,
        "reaction_source_complete": reaction_source_status == "COMPLETE",
        "reaction_missing_sources": reaction_missing,
        "reaction_expected_event_id": event.get("event_id") if event else None,
        "reaction_latest_historical_event_id": (
            max(
                (row for row in reaction_snapshots
                 if row.get("schema") == "SPOT_V4_MACRO_REACTION_SNAPSHOT_V1"
                 and (_parse_dt(row.get("observed_at")) or point) <= point),
                key=lambda row: _parse_dt(row.get("observed_at")) or datetime.min.replace(tzinfo=UTC),
                default={},
            ).get("event_id")
        ),
        "macro_path_review_status": path_review_status,
        "macro_path_review_required": path_review_required,
        "last_event_name": event.get("event_name") if event else None,
        "last_event_observed_at_wib": event.get("observed_at_wib") if event else None,
        "weekly_regime": revision.get("weekly_regime", base.get("weekly_regime")),
        "macro_cluster_state": revision.get("macro_cluster_state", base.get("macro_cluster_state")),
        "macro_consistency": revision.get("macro_consistency", base.get("macro_consistency")),
        "financial_conditions": revision.get("financial_conditions", base.get("financial_conditions")),
        "liquidity_regime": revision.get("liquidity_regime", base.get("liquidity_regime")),
        "macro_confidence": revision.get("macro_confidence", base.get("macro_confidence")),
        "btc_base_path": revision.get("btc_base_path", path.get("base") or []),
        "btc_bull_path": revision.get("btc_bull_path", path.get("bull") or []),
        "btc_bear_path": revision.get("btc_bear_path", path.get("bear") or []),
        "btc_bull_switch": revision.get("btc_bull_switch", path.get("bull_switch")),
        "btc_bear_switch": revision.get("btc_bear_switch", path.get("bear_switch")),
        "btc_path_state": revision.get("btc_path_state", path_status),
        "major_support": revision.get("major_support", base.get("major_support") or []),
        "major_resistance": revision.get("major_resistance", base.get("major_resistance") or []),
        "next_event_id": next_event.get("event_id") if next_event else None,
        "next_event_name": next_event.get("event_name") if next_event else None,
        "next_event_at_wib": next_event.get("release_time_wib") if next_event else None,
        "minutes_to_event": minutes_to_event,
        "event_cluster_id": event_cluster_id,
        "event_risk": current_event.get("event_risk") or current_event.get("importance"),
        "previous_original": event.get("previous_original") if event else current_event.get("previous_original"),
        "previous_revised": event.get("previous_revised") if event else current_event.get("previous_revised"),
        "consensus": event.get("consensus") if event else current_event.get("consensus"),
        "actual": event.get("actual") if event else None,
        "actual_verified": bool(event.get("actual_verified")) if event else False,
        "surprise": event.get("surprise_value") if event else None,
        "surprise_class": event.get("surprise_class") if event else None,
        "pre_priced_state": reaction.get("pre_priced_state", "UNRESOLVED") if reaction else "UNRESOLVED",
        "reaction_timing": reaction.get("reaction_timing", "UNRESOLVED") if reaction else "UNRESOLVED",
        "catalyst_state": reaction.get("catalyst_state", "UNRESOLVED") if reaction else "UNRESOLVED",
        "transmission_conflict_state": reaction.get("transmission_conflict_state", "UNRESOLVED") if reaction else "UNRESOLVED",
        "US2Y": _mapping(cross.get("us2y")).get("value"),
        "US10Y": _mapping(cross.get("us10y")).get("value"),
        "DXY": _mapping(cross.get("dxy")).get("value"),
        "VIX": _mapping(cross.get("vix")).get("value"),
        "oil": _mapping(cross.get("oil")).get("value"),
        "equity_risk": _mapping(cross.get("equity_risk")).get("value"),
        "ETF_or_institutional_state": reaction.get("ETF_or_institutional_state") if reaction else None,
        "btc_price": _mapping(reaction.get("btc")).get("price") if reaction else None,
        "btc_technical_acceptance": technical.get("acceptance"),
        "btc_OI": _mapping(futures.get("open_interest")).get("current_value"),
        "btc_funding": futures.get("funding_rate_pct"),
        "btc_taker": futures.get("taker_buy_sell_ratio"),
        "btc_spot_flow": {
            "volume_1h_quote": spot.get("volume_1h_quote"),
            "rvol_1h_vs_prior3h": spot.get("rvol_1h_vs_prior3h"),
            "taker_buy_ratio_1h": spot.get("taker_buy_ratio_1h"),
        } if reaction else None,
        "path_status": path_status,
        "reforecast_required": bool(reforecast.get("reforecast_required")),
        "rebase_reason": (
            reforecast.get("rebase_reason")
            if reforecast.get("reforecast_required")
            else revision.get("rebase_reason")
        ),
        "reforecast_trigger_source": reforecast.get("trigger_source"),
        "reforecast_trigger_event_state_id": reforecast.get("trigger_event_state_id"),
        "reforecast_trigger_reaction_snapshot_id": reforecast.get("trigger_reaction_snapshot_id"),
        "macro_alignment": revision.get("macro_alignment", "UNRESOLVED"),
        "macro_risk": revision.get("macro_risk", "UNRESOLVED"),
        "schedule_addendum_content_hash": schedule_addendum.get("content_hash"),
        "source_freshness": freshness,
        "source_complete": source_complete,
        "degraded_sources": degraded,
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


def _collect_state_rows(root: Path, subdir: str) -> list[dict[str, Any]]:
    base = root / subdir
    if not base.exists():
        return []
    out: list[dict[str, Any]] = []
    for path in base.rglob("*.json"):
        if path.name == "latest.json":
            continue
        try:
            row = _read_json(path)
        except CurrentMacroContextError:
            continue
        if row:
            out.append(row)
    return out


def build_current_macro_context_from_state_root(
    state_root: Path | str,
    *,
    as_of: Any,
) -> dict[str, Any]:
    root = Path(state_root)
    point = _parse_dt(as_of)
    if point is None:
        raise CurrentMacroContextError("MACRO_CONTEXT_AS_OF_INVALID")

    pointer = _read_json(root / "macro_baseline_active.json")
    baseline: dict[str, Any] | None = None
    if pointer:
        activated = _parse_dt(pointer.get("activated_at"))
        if activated is None or activated > point:
            return _unavailable(point, "ACTIVE_BASELINE_POINTER_FUTURE_OR_INVALID")
        baseline_path = Path(str(pointer.get("baseline_path") or ""))
        candidates = []
        if str(baseline_path):
            candidates.append(baseline_path if baseline_path.is_absolute() else root / baseline_path)
        if pointer.get("baseline_id"):
            candidates.append(root / "baselines" / f"{pointer['baseline_id']}.json")
        candidates.append(root / "latest_baseline.json")
        for path in candidates:
            try:
                baseline = _read_json(path)
            except CurrentMacroContextError:
                continue
            if baseline:
                break

    # Rollover must not accidentally inherit M7 revision from previous week.
    # The historical pointer is immutable audit evidence; ignore it for W42.
    active_week_id = baseline.get("week_id") if baseline else None
    active_baseline_id = baseline.get("baseline_id") if baseline else None
    revision_pointer = _read_json(root / "macro_revision_active.json")
    if revision_pointer and (
        revision_pointer.get("week_id") != active_week_id
        or revision_pointer.get("baseline_id") != active_baseline_id
    ):
        revision_pointer = None
    revision = revision_pointer
    if revision_pointer and revision_pointer.get("schema") == REVISION_POINTER_MODEL:
        revision = None
        revision_id = revision_pointer.get("revision_id")
        revision_path = Path(str(revision_pointer.get("revision_path") or ""))
        revision_candidates: list[Path] = []
        if str(revision_path):
            revision_candidates.append(
                revision_path if revision_path.is_absolute() else root / revision_path
            )
        if revision_id:
            revision_candidates.append(root / "revisions" / f"{revision_id}.json")
        for candidate in revision_candidates:
            try:
                revision = _read_json(candidate)
            except CurrentMacroContextError:
                continue
            if revision:
                revision["activated_at"] = revision_pointer.get("activated_at")
                break
    overlay = None
    overlay_pointer = _read_json(root / "macro_calendar_overlay_active.json")
    # Keep immutable historical overlays but do not treat a W41 pointer as
    # an active W42 overlay. Same-baseline broken pointers still fail closed.
    if overlay_pointer and overlay_pointer.get("baseline_id") == active_baseline_id:
        if not baseline or not revision:
            return _unavailable(point, "ACTIVE_CALENDAR_OVERLAY_MISSING_BASELINE_OR_REVISION")
        try:
            overlay = load_active_overlay(
                root, baseline=baseline, revision=revision, as_of=point,
            )
        except Exception as exc:
            return _unavailable(point, f"ACTIVE_CALENDAR_OVERLAY_INVALID:{type(exc).__name__}")
    schedule_addendum = None
    try:
        if baseline:
            schedule_addendum = load_addendum(state_root=root, baseline=baseline, as_of=point)
    except Exception as exc:
        return _unavailable(point, f"ACTIVE_SCHEDULE_ADDENDUM_INVALID:{type(exc).__name__}")
    # Event and reaction evidence is scoped to the active frozen baseline.
    # Prevent last week's Michigan actual from becoming first event of W42.
    events = [
        x for x in _collect_state_rows(root, "events")
        if x.get("baseline_id") == active_baseline_id
    ]
    reactions = [
        x for x in _collect_state_rows(root, "reaction_snapshots")
        if x.get("baseline_id") == active_baseline_id
    ]
    return build_current_macro_context(
        baseline=baseline,
        as_of=point,
        event_states=events,
        reaction_snapshots=reactions,
        active_revision=revision,
        active_calendar_overlay=overlay,
        active_schedule_addendum=schedule_addendum,
    )


def macro_context_ref(context: Mapping[str, Any], *, observed_at: Any) -> dict[str, Any]:
    point = _parse_dt(observed_at)
    as_of = _parse_dt(context.get("as_of_timestamp"))
    if point is None:
        raise CurrentMacroContextError("MARKET_CONTEXT_OBSERVED_AT_INVALID")
    if as_of is not None and as_of > point:
        raise CurrentMacroContextError("MACRO_CONTEXT_FROM_FUTURE")
    return {
        "status": context.get("status") or "UNAVAILABLE",
        "macro_context_id": context.get("macro_context_id"),
        "macro_context_as_of": context.get("as_of_timestamp"),
        "baseline_id": context.get("baseline_id"),
        "active_revision_id": context.get("active_revision_id"),
        "event_state_id": context.get("event_state_id"),
        "reaction_snapshot_id": context.get("reaction_snapshot_id"),
        "reaction_source_status": context.get("reaction_source_status", "NO_SNAPSHOT"),
        "reaction_source_complete": bool(context.get("reaction_source_complete")),
        "reaction_missing_sources": list(context.get("reaction_missing_sources") or []),
        "source_complete": bool(context.get("source_complete")),
        "degraded_sources": list(context.get("degraded_sources") or []),
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


__all__ = [
    "MODEL", "SCHEMA_VERSION", "build_current_macro_context",
    "build_current_macro_context_from_state_root", "macro_context_ref",
    "CurrentMacroContextError",
]