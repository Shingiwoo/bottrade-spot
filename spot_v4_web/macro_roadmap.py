"""Presentation-only weekly Macro M1/M2/M7 read model for BOTTRADE-SPOT.

Original frozen baseline is the source of forecast. M2 official actual and M7
revisions are independent immutable evidence. Never reconstruct actual from a
calendar or apply old-week revision/actuals to this week's prediction.
No Google Drive, external network, orders, or writes.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping

MODEL = "SPOT_V4_MACRO_ROADMAP_PRESENTATION_V1"
AUTH = {"decision_authority": "NONE", "ready_effect": "NONE",
        "execution_effect": "NONE", "presentation_only": True}
IDENTITY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,120}$")
MAX_JSON_BYTES = 1_500_000


class MacroRoadmapUnavailable(ValueError):
    pass


def _stamp(raw: Any) -> datetime | None:
    try:
        point = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if point.utcoffset() is not None:
            return point.astimezone(timezone.utc)
    except (TypeError, ValueError):
        pass
    return None


def _canonical_digest(raw: Mapping[str, Any]) -> str:
    copy = dict(raw)
    copy.pop("content_hash", None)
    return hashlib.sha256(
        json.dumps(copy, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()


def _read(path: Path, *, root: Path) -> dict[str, Any] | None:
    if path.is_symlink() or not path.is_file():
        return None
    if not path.resolve().is_relative_to(root.resolve()):
        raise MacroRoadmapUnavailable("FOREIGN_MACRO_PATH")
    if path.stat().st_size > MAX_JSON_BYTES:
        raise MacroRoadmapUnavailable("MACRO_FILE_TOO_LARGE")
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except (OSError, ValueError, UnicodeError) as exc:
        raise MacroRoadmapUnavailable("MACRO_JSON_INVALID") from exc
    if not isinstance(value, dict):
        raise MacroRoadmapUnavailable("MACRO_OBJECT_REQUIRED")
    return value


def _none_authority(value: Mapping[str, Any]) -> bool:
    return all(value.get(key) == "NONE"
               for key in ("decision_authority", "ready_effect", "execution_effect"))


def _legacy_m2_identity(record: Mapping[str, Any], scheduled: Mapping[str, Any]) -> bool:
    """Validate original M2 writer's hash-addressed immutable event state.

    Original build_event_state() emits a MES event_state_id rather than
    content_hash. Some operator packets include optional content_hash. Both
    must be bounded by the same baseline source/event and immutable copy.
    """
    details = {
        "event_name": str(scheduled.get("event_name") or "").strip().upper(),
        "event_category": str(scheduled.get("event_category") or "").strip().upper(),
        "scheduled_at_utc": str(scheduled.get("scheduled_at_utc") or ""),
        "source_schedule": str(scheduled.get("source_schedule") or ""),
    }
    event_identity = "MEVT-" + hashlib.sha256(
        json.dumps(details, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                   default=str).encode("utf-8")
    ).hexdigest()[:24]
    if record.get("event_identity") != event_identity:
        return False
    official_source = record.get("actual_source") or {}
    if not isinstance(official_source, Mapping) or not official_source.get("source_id"):
        return False
    identity = {
        "baseline_id": record.get("baseline_id"),
        "event_identity": event_identity,
        "observed_at": record.get("observed_at"),
        "actual_status": record.get("actual_status"),
        "actual": record.get("actual"),
        "actual_source_id": official_source.get("source_id"),
    }
    state_id = "MES-" + hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                   default=str).encode("utf-8")
    ).hexdigest()[:24]
    return record.get("event_state_id") == state_id


def _event_actual(root: Path, base: Mapping[str, Any], event_id: str) -> dict[str, Any]:
    waiting = {"status": "WAIT_OFFICIAL", "actual": None,
               "actual_verified": False, "observed_at": None,
               "surprise_class": "UNAVAILABLE", "source": None}
    if not IDENTITY.fullmatch(event_id):
        return waiting
    record = _read(root / "events" / event_id / "latest.json", root=root)
    if not record:
        return waiting
    if (record.get("schema") != "SPOT_V4_MACRO_EVENT_STATE_V1"
            or record.get("event_id") != event_id
            or record.get("baseline_id") != base.get("baseline_id")
            or record.get("baseline_content_hash") != base.get("content_hash")
            or not _none_authority(record)):
        return waiting
    observed = _stamp(record.get("observed_at"))
    scheduled = next((row for row in base.get("scheduled_events", [])
                      if row.get("event_id") == event_id), None)
    if not observed or not scheduled:
        return waiting
    release_at = _stamp(scheduled.get("scheduled_at_utc"))
    if not release_at or observed < release_at:
        return waiting
    if (record.get("lifecycle") != "OFFICIAL_ACTUAL"
            or record.get("actual_status") != "OFFICIAL_VERIFIED"
            or not _legacy_m2_identity(record, scheduled)):
        return waiting
    state_id = record.get("event_state_id")
    if not isinstance(state_id, str) or not IDENTITY.fullmatch(state_id):
        return waiting
    # Canonical original M2 publisher writes immutable event_state_id.json
    # and latest.json with identical content. Reject overwritten or forged
    # latest pointers. A content_hash is optional in original native M2.
    immutable = _read(root / "events" / event_id / (state_id + ".json"), root=root)
    if immutable != record:
        return waiting
    digest = record.get("content_hash")
    if digest is not None and (
            not isinstance(digest, str) or digest != _canonical_digest(record)):
        return waiting
    source_date = _stamp((record.get("actual_source") or {}).get("retrieved_at"))
    if source_date is None or source_date > observed:
        return waiting
    actual = record.get("actual") if record.get("actual_verified") is True else None
    if actual is None:
        return {**waiting, "status": "WAIT_OFFICIAL",
                "observed_at": record.get("observed_at")}
    source = record.get("actual_source")
    if not isinstance(source, Mapping):
        return waiting
    if str(source.get("source_type") or "").upper() not in {
        "BLS", "BEA", "CENSUS", "FEDERAL_RESERVE", "US_TREASURY",
        "DEPARTMENT_OF_LABOR", "OFFICIAL_PUBLISHER",
    }:
        return waiting
    return {"status": "OFFICIAL_ACTUAL", "actual": actual,
            "actual_verified": True, "observed_at": record.get("observed_at"),
            "surprise_class": record.get("surprise_class") or "UNAVAILABLE",
            "source": {"publisher": str(source.get("publisher") or "")[:120],
                       "reference": str(source.get("reference") or "")[:500],
                       "retrieved_at": source.get("retrieved_at"),
                       "unit": source.get("actual_unit")}}


def _forecast_assessment(
    forecast: Mapping[str, Any],
    correction: Mapping[str, Any],
    *,
    event_t0: Any = None,
) -> dict[str, Any]:
    """Compare frozen pre-release direction and range independently with M2.

    No source timestamp, original forecast or official actual means no score.
    Never infer an expected direction from the range after the release.
    """
    pending = {
        "status": "WAIT_OFFICIAL", "range_status": "WAIT_OFFICIAL",
        "direction_status": "WAIT_OFFICIAL", "actual_direction": None,
        "miss_from_range": None, "point_forecast_error": None,
        "calculation_source": "FROZEN_M1_VS_VERIFIED_M2",
        "not_m7_revision": True,
    }
    if correction.get("actual_verified") is not True:
        return pending
    unassessable = {
        **pending, "status": "BELUM_BISA_DINILAI",
        "range_status": "BELUM_BISA_DINILAI",
        "direction_status": "BELUM_BISA_DINILAI",
    }
    # Missing event-specific immutable pre-T0 evidence cannot be scored,
    # including W44's empty forecast_actual_ranges (even if M2 is verified).
    forecast_at = _stamp(forecast.get("forecast_created_at_utc"))
    release_at = _stamp(event_t0)
    if not forecast or not forecast_at or not release_at or forecast_at >= release_at:
        return {**unassessable, "reason": "PRE_RELEASE_FORECAST_NOT_VERIFIED"}

    def numeric(value: Any) -> float | None:
        if isinstance(value, bool):
            return None
        try:
            result = float(value)
            return result if isfinite(result) else None
        except (ValueError, TypeError, OverflowError):
            return None

    actual = numeric(correction.get("actual"))
    low, high = numeric(forecast.get("low")), numeric(forecast.get("high"))
    predicted = numeric(forecast.get("point_forecast"))
    previous = numeric(forecast.get("previous"))
    official_unit = (correction.get("source") or {}).get("unit")
    predicted_unit = forecast.get("unit")
    units_match = bool(official_unit and predicted_unit and
                       str(official_unit).strip().upper() ==
                       str(predicted_unit).strip().upper())
    result = dict(unassessable)
    if not units_match or actual is None:
        return {**result, "reason": "ACTUAL_OR_UNIT_NOT_VERIFIED"}

    # Range and direction are separate scores. One cannot prove the other.
    if low is not None and high is not None and low <= high:
        if actual < low:
            range_status, miss = "FORECAST_BELOW_RANGE", actual - low
        elif actual > high:
            range_status, miss = "FORECAST_ABOVE_RANGE", actual - high
        else:
            range_status, miss = "FORECAST_WITHIN_RANGE", 0.0
        result.update(
            status=range_status, range_status=range_status,
            miss_from_range=round(miss, 6),
            point_forecast_error=(round(actual - predicted, 6)
                                  if predicted is not None else None),
        )

    expected = str(forecast.get("expected_direction") or "").upper()
    if expected not in {"UP", "DOWN", "FLAT"} or previous is None:
        return result
    if actual > previous:
        observed = "UP"
    elif actual < previous:
        observed = "DOWN"
    else:
        observed = "FLAT"
    result["actual_direction"] = observed
    if expected == "FLAT":
        # A stable forecast is meaningful only with a frozen neutral band.
        tolerance = numeric(forecast.get("stability_tolerance"))
        if tolerance is None or tolerance < 0:
            return result
        direction_matches = abs(actual - previous) <= tolerance
    else:
        direction_matches = observed == expected
    result["direction_status"] = ("DIRECTION_MATCH" if direction_matches
                                  else "DIRECTION_MISMATCH")
    return result


def _active_revision(root: Path, baseline: Mapping[str, Any]) -> dict[str, Any] | None:
    pointer = _read(root / "macro_revision_active.json", root=root)
    if not pointer:
        return None
    name = pointer.get("revision_id")
    if (not isinstance(name, str) or not IDENTITY.fullmatch(name)
            or pointer.get("week_id") != baseline.get("week_id")
            or pointer.get("baseline_id") != baseline.get("baseline_id")):
        return None
    revision = _read(root / "revisions" / (name + ".json"), root=root)
    if (not revision or revision.get("schema") != "SPOT_V4_MACRO_REVISION_V1"
            or revision.get("baseline_id") != baseline.get("baseline_id")
            or revision.get("week_id") != baseline.get("week_id")
            or revision.get("revision_id") != name
            or revision.get("content_hash") != _canonical_digest(revision)
            or not _none_authority(revision)):
        return None
    return {"revision_id": name, "revision_number": revision.get("revision_number"),
            "path_status": revision.get("path_status"),
            "reforecast_required": revision.get("reforecast_required"),
            "rebase_reason": revision.get("rebase_reason"),
            "reasoning_summary": revision.get("reasoning_summary"),
            "generated_at": revision.get("generated_at"),
            "overrides": {k: revision.get("overrides", {}).get(k)
                          for k in ("btc_base_path", "btc_bull_path", "btc_bear_path",
                                    "btc_bull_switch", "btc_bear_switch")
                          if isinstance(revision.get("overrides"), Mapping)
                          and k in revision.get("overrides", {})}}


def build_macro_roadmap(research_root: Path | str,
                        *, now: datetime | None = None) -> dict[str, Any]:
    """Read W43 or whichever original M1 baseline is active; no mutation."""
    moment = now or datetime.now(timezone.utc)
    if moment.utcoffset() is None:
        raise MacroRoadmapUnavailable("MACRO_TIMEZONE_REQUIRED")
    root = Path(research_root) / "spot_v4_weekly_macro_context_v1"
    safe_base = {"model": MODEL, "schema_version": "1.0.0",
                 "status": "UNAVAILABLE", "baseline": None, "events": [],
                 "daily_paths": [], "revision": None, "revision_status": "NONE",
                 **AUTH}
    if root.is_symlink() or not root.is_dir():
        return {**safe_base, "reason": "MACRO_STATE_ROOT_MISSING"}
    pointer = _read(root / "macro_baseline_active.json", root=root)
    if not pointer:
        return {**safe_base, "reason": "MACRO_ACTIVE_POINTER_MISSING"}
    baseline_id = pointer.get("baseline_id")
    if (not isinstance(baseline_id, str)
            or not IDENTITY.fullmatch(baseline_id)):
        return {**safe_base, "reason": "MACRO_POINTER_ID_INVALID"}
    baseline = _read(root / "baselines" / (baseline_id + ".json"), root=root)
    if (not baseline or baseline.get("schema") != "SPOT_V4_MACRO_BASELINE_V1"
            or baseline.get("baseline_id") != baseline_id
            or baseline.get("week_id") != pointer.get("week_id")
            or baseline.get("content_hash") != pointer.get("content_hash")
            or baseline.get("content_hash") != _canonical_digest(baseline)):
        return {**safe_base, "reason": "MACRO_BASELINE_POINTER_HASH_MISMATCH"}
    auth = baseline.get("authority") or {}
    if not isinstance(auth, Mapping) or not _none_authority(auth):
        return {**safe_base, "reason": "MACRO_BASELINE_AUTHORITY_INVALID"}
    valid_from = _stamp(baseline.get("valid_from"))
    valid_until = _stamp(baseline.get("valid_until"))
    asof = _stamp(baseline.get("generated_at"))
    if not valid_from or not valid_until or not asof or asof > moment.astimezone(timezone.utc):
        return {**safe_base, "reason": "MACRO_BASELINE_TIME_INVALID"}
    if not valid_from <= moment.astimezone(timezone.utc) < valid_until:
        return {**safe_base, "status": "STALE", "reason": "OUTSIDE_BASELINE_WEEK",
                "baseline_id": baseline_id, "week_id": baseline.get("week_id")}
    forecasts = {r.get("event_id"): r for r in baseline.get("forecast_actual_ranges", [])
                 if isinstance(r, Mapping) and r.get("event_id")}
    scenarios = {r.get("event_id"): r for r in baseline.get("surprise_scenarios", [])
                 if isinstance(r, Mapping) and r.get("event_id")}
    events = []
    for e in (baseline.get("scheduled_events") or [])[:50]:
        if not isinstance(e, Mapping) or not e.get("event_id"):
            continue
        eid = str(e["event_id"])
        fr = forecasts.get(eid) or {}
        actual = _event_actual(root, baseline, eid)
        # M2's own lifecycle distinguishes pre-T0 SCHEDULED from
        # post-T0 WAIT_OFFICIAL. A Web read must never claim an official
        # actual is delayed before its source release time.
        scheduled_at = _stamp(e.get("scheduled_at_utc"))
        if (actual.get("actual_verified") is not True
                and scheduled_at is not None
                and scheduled_at > moment.astimezone(timezone.utc)):
            actual["status"] = "SCHEDULED"
        actual["forecast_assessment"] = _forecast_assessment(
            fr, actual, event_t0=e.get("scheduled_at_utc"))
        events.append({
            "event_id": eid, "event_name": e.get("event_name"),
            "event_category": e.get("event_category"),
            "release_time_wib": e.get("release_time_wib"),
            "importance": e.get("importance"), "verification_status": e.get("verification_status"),
            "forecast": {"low": fr.get("low"), "high": fr.get("high"),
                         "point_forecast": fr.get("point_forecast"),
                         "previous": fr.get("previous"), "unit": fr.get("unit"),
                         "expected_direction": fr.get("expected_direction"),
                         "stability_tolerance": fr.get("stability_tolerance"),
                         "confidence": fr.get("confidence"),
                         "method": fr.get("method"),
                         "forecast_created_at_utc": fr.get("forecast_created_at_utc"),
                         "consensus_reference": fr.get("public_calendar_consensus"),
                         "consensus_source_url": fr.get("consensus_source_url"),
                         "consensus_reference_publication_date": fr.get(
                             "consensus_reference_publication_date"),
                         "exact_consensus_as_of_unverified": fr.get(
                             "exact_consensus_as_of_unverified", True)},
            "scenario": {"bull_btc_condition": scenarios.get(eid, {}).get(
                             "bull_btc_condition"),
                         "bear_btc_condition": scenarios.get(eid, {}).get(
                             "bear_btc_condition")},
            "correction": actual,
        })
    events.sort(key=lambda item: str(item.get("release_time_wib") or ""))
    labels = {"SUN_NIGHT_TO_MON": "Minggu → Senin", "MON_TO_TUE": "Senin → Selasa",
              "TUE_TO_WED": "Selasa → Rabu", "WED_TO_THU": "Rabu → Kamis",
              "THU_TO_FRI": "Kamis → Jumat", "FRI_TO_WEEKEND": "Jumat → Weekend"}
    daily = []
    daily_source = baseline.get("daily_paths") or {}
    for key, label in labels.items():
        raw_rows = daily_source.get(key, [])
        if isinstance(raw_rows, Mapping):
            # W45+ stores one day as an object, while legacy M1 stored a list.
            # Weekend may be a mapping of saturday/sunday objects.
            if any(field in raw_rows for field in ("base", "bull", "bear")):
                raw_rows = [raw_rows]
            else:
                raw_rows = [
                    value for value in raw_rows.values()
                    if isinstance(value, (Mapping, str))
                ]
        elif isinstance(raw_rows, str):
            raw_rows = [raw_rows]
        elif not isinstance(raw_rows, list):
            raw_rows = []
        for raw in raw_rows[:3]:
            if isinstance(raw, Mapping):
                daily.append({"day": raw.get("day") or label,
                              "base": raw.get("base"),
                              "bull": raw.get("bull"), "bear": raw.get("bear")})
            elif isinstance(raw, str):
                daily.append({"day": label, "base": raw, "bull": None, "bear": None})
    revision = _active_revision(root, baseline)
    b = baseline.get("btc_path") or {}
    # M1 confidence is about forecast uncertainty, NOT source completeness.
    # A frozen M1 snapshot cannot be called source-complete from confidence
    # or from a fresh /api GET. Require explicit source evidence at freeze.
    completeness = baseline.get("completeness")
    confirmed_complete = (
        isinstance(completeness, Mapping)
        and completeness.get("source_complete") is not False
        and completeness.get("source_gate") == "READY_FOR_REASONING"
        and completeness.get("calendar") == "CALENDAR_VERIFIED"
        and all(completeness.get(family) in {"VERIFIED", "COMPLETE", "AVAILABLE"}
                for family in ("consensus", "historical_macro_series",
                               "rates_dxy", "liquidity", "institutional_flow", "weekend"))
        and completeness.get("missing_evidence_hidden") is False
    )
    is_partial = baseline.get("macro_confidence") == "LOW" or not confirmed_complete
    response = {
        **safe_base, "status": "PARTIAL" if is_partial else "AVAILABLE",
        "reason": "BASELINE_SOURCE_INCOMPLETE_OR_UNATTESTED" if not confirmed_complete else None,
        "read_at_utc": moment.astimezone(
            timezone.utc).isoformat(),
        "baseline": {"baseline_id": baseline_id, "week_id": baseline.get("week_id"),
                     "generated_at_wib": baseline.get("generated_at_wib"),
                     "confidence": baseline.get("macro_confidence"),
                     "completeness": baseline.get("completeness"),
                     "weekly_regime": baseline.get("weekly_regime"),
                     "btc_snapshot": baseline.get("btc_current_state"),
                     "support": baseline.get("major_support"),
                     "resistance": baseline.get("major_resistance"),
                     "base_path": b.get("base"), "bull_path": b.get("bull"),
                     "base_direction": b.get("base_direction"),
                     "bear_path": b.get("bear"), "bull_switch": b.get("bull_switch"),
                     "bear_switch": b.get("bear_switch"),
                     "source_complete": confirmed_complete},
        "events": events, "daily_paths": daily, "revision": revision,
        "revision_status": "PUBLISHED" if revision else "NONE_FOR_CURRENT_WEEK",
        "actual_verified_count": sum(row["correction"]["actual_verified"] for row in events),
        "event_count": len(events),
    }
    # Separate immutable daily view. Never create data or modify M1/M2/M7 on GET.
    from .macro_daily import daily_today_view
    response["daily_today"] = daily_today_view(research_root, response, now=moment)
    # Independent BTC/US equities time-of-day research, NO trading authority.
    from .btc_wallstreet_session_v1 import read as read_wallstreet_session
    response["btc_wallstreet_session"] = read_wallstreet_session(research_root, now=moment)
    # Independent ETF evidence: never M1/M2 actual, M3 reaction or M7 authority.
    from .etf_flow_radar import read_flow
    response["institutional_flow"] = read_flow(research_root, now=moment)
    # BTC units from issuer-derived holdings, independent of Farside USD flow.
    from .etf_btc_holdings_v1 import read as read_btc_holdings
    response["etf_btc_holdings"] = read_btc_holdings(research_root, now=moment)
    # Research-only independent timing / BTC candle observation, never trading.
    from .etf_btc_reaction_v1 import read_reaction
    response["etf_btc_reaction"] = read_reaction(research_root, now=moment)
    # W43 review/W44 preview is time-bounded research only; never M1/M2/M3/M7.
    from .macro_weekend_update_v1 import read as read_weekend_update
    response["macro_weekend_update"] = read_weekend_update(research_root, now=moment)
    # A released PMI may be widely reported before the first-party S&P Global
    # document passes the M2 official source gate. Give the report its own
    # explicit presentation field. Do NOT set correction.actual or count it.
    _weekend=response["macro_weekend_update"]
    _snap=_weekend.get("snapshot") if _weekend.get("status") in ("AVAILABLE","STALE") else None
    _reported=(_snap or {}).get("w43_macro",{}).get("pmis",[])
    _exact={
       "SPGLOBAL-US-FLASH-MANUF-PMI-2026-10-23":("US Flash Manufacturing PMI",56.0,55.9),
       "SPGLOBAL-US-FLASH-SERVICES-PMI-2026-10-23":("US Flash Services PMI",57.9,58.8),
    }
    if isinstance(_reported,list) and len(_reported)>=2:
        for _event in response["events"]:
            _rule=_exact.get(_event.get("event_id"))
            if not _rule or (_event.get("correction") or {}).get("actual_verified") is True:
                continue
            _matched=next((r for r in _reported if isinstance(r,dict)
                           and r.get("name")==_rule[0]
                           and r.get("status")=="SECONDARY_REPORTED_NOT_OFFICIAL_M2"
                           and type(r.get("actual_reported")) in (int,float)
                           and r["actual_reported"]==_rule[1]
                           and r.get("previous")==_rule[2]),None)
            if _matched is None:continue
            _f=_event.get("forecast") or {}
            _within=(type(_f.get("low")) in (int,float)
                     and type(_f.get("high")) in (int,float)
                     and _f["low"]<=_matched["actual_reported"]<=_f["high"])
            _event["reported_actual"]={
                "value":_matched["actual_reported"],"unit":"INDEX",
                "status":"SECONDARY_REPORTED_NOT_OFFICIAL_M2",
                "as_of_release_date":"2026-10-23",
                "sources":[
                  "https://www.reuters.com/business/us-business-activity-cools-october-strong-demand-fueling-price-pressures-2026-10-23/",
                  "https://tradingeconomics.com/calendar?article=29376&g=top&importance=2&startdate=2026-10-23",
                ],
                "forecast_range_assessment":"WITHIN_FROZEN_M1_RANGE" if _within else "OUTSIDE_FROZEN_M1_RANGE",
                "actual_verified":False,
                "decision_authority":"NONE",
            }
    return response
