"""Presentation-only Candidate Reconciliation read model.

K1 for the four-candidate funnel. This module MUST NOT create trading
authority, mutate canonical READY, or select the future Primary-4 shortlist.
It only makes every currently protected candidate visible with explicit
provenance and a current presentation disposition.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from .comparative_selection import compare_current_candidates
from .comparative_market_rs import (verified_opportunity_market_rs, verified_source_flow_liquidity, verified_p6_previous_cycle_pending, verified_source_p6_entry_context, verified_p7_rr_room_proxy)
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_CANDIDATE_RECONCILIATION_READ_MODEL_V1"
SCHEMA_VERSION = "1.5.0"

DISPOSITIONS = {
    "PRIORITY_NOW",
    "NEAR_ENTRY",
    "REENTRY_WATCH",
    "WATCH_BUILDING",
    "CAPTURED_BUT_EXTENDED",
    "CURRENTLY_INVALID",
    "STALE_OR_SUPERSEDED",
    "HISTORY_ONLY",
}


def _utc(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)



# Existing M37 read-model helper; exact-current observation only, no READY authority.
_CONDITIONAL_TF_SOURCES = {
    "1w": ("SWING", "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1"),
    "1m": ("FAST", "SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1"),
}


def _conditional_utc(value: Any) -> datetime | None:
    try:
        if isinstance(value, datetime):
            stamp = value
        else:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            return None
        return stamp.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _project_conditional_tf(
    *,
    timeframe: str,
    packet: Mapping[str, Any] | None,
    row: Mapping[str, Any],
    current_qualification: Mapping[str, Any],
    current_structure: Mapping[str, Any],
    evaluated_at: Any,
) -> dict[str, Any] | None:
    if timeframe not in _CONDITIONAL_TF_SOURCES:
        return None
    expected_lane, expected_model = _CONDITIONAL_TF_SOURCES[timeframe]
    state = packet if isinstance(packet, Mapping) else {}
    qual = current_qualification if isinstance(current_qualification, Mapping) else {}
    struct = current_structure if isinstance(current_structure, Mapping) else {}
    q_at = _conditional_utc(qual.get("evaluated_at"))
    at = _conditional_utc(evaluated_at)
    observed = _conditional_utc(state.get("evaluated_at"))
    source_at = _conditional_utc(state.get("source_qualification_evaluated_at"))
    if not (q_at and at and observed and source_at):
        return None
    if (
        state.get("model") != expected_model
        or state.get("status") != "PASS_OBSERVATION_ONLY"
        or state.get("decision_authority") != "NONE"
        or state.get("execution_effect") != "NONE"
        or state.get("ready_mutation") is not False
        or state.get("paper_mutation") is not False
        or state.get("telegram_mutation") is not False
        or state.get("be_mutation") is not False
        or state.get("live_order_change") is not False
        or qual.get("status") != "EXACT_CURRENT_M19_QUALIFICATION"
        or struct.get("status") != "EXACT_CURRENT_M10_STRUCTURE"
        or str(qual.get("lane") or "").upper() != expected_lane
        or q_at != source_at
        or observed != source_at
        or observed > at
        or (at-observed).total_seconds() > 600
    ):
        return None
    oid = str(row.get("opportunity_id") or "")
    gid = str(qual.get("generation_id") or "")
    mcid = str(qual.get("market_context_id") or "")
    symbol = str(row.get("symbol") or "").upper()
    if not all((oid, gid, mcid, symbol)):
        return None
    if row.get("generation_id") and str(row.get("generation_id")) != gid:
        return None
    if (str(struct.get("market_context_id") or "") != mcid
            or str(qual.get("opportunity_id") or "") != oid):
        return None
    contexts = state.get("contexts") if isinstance(state.get("contexts"), list) else []
    matches = [r for r in contexts if isinstance(r, Mapping)
               and str(r.get("opportunity_id") or "") == oid]
    if len(matches) != 1:
        return None
    evidence = matches[0]
    if (
        str(evidence.get("symbol") or "").upper() != symbol
        or str(evidence.get("generation_id") or "") != gid
        or str(evidence.get("market_context_id") or "") != mcid
        or evidence.get("generation_seq") != qual.get("generation_seq")
        or not qual.get("entry_policy_id")
        or evidence.get("entry_policy_id") != qual.get("entry_policy_id")
        or not qual.get("qualification_id")
        or evidence.get("qualification_id") != qual.get("qualification_id")
        or evidence.get("qualification_status") != qual.get("qualification_status")
        or evidence.get("qualification_pass") is not (qual.get("qualification_pass") is True)
        or str(evidence.get("lane") or "").upper() != expected_lane
        or evidence.get("timeframe") != timeframe
        or evidence.get("causal_boundary_verified") is not True
        or evidence.get("decision_authority") != "NONE"
        or evidence.get("execution_effect") != "NONE"
        or evidence.get("ready_mutation") is not False
        or evidence.get("live_order_change") is not False
        or not evidence.get("event_id")
    ):
        return None
    closed = _conditional_utc(evidence.get("closed_bar_cutoff"))
    if not closed or closed > observed or closed > at:
        return None
    limit = 120 if timeframe == "1m" else 14*86400
    if (at-closed).total_seconds() > limit:
        return None

    if timeframe == "1m":
        if (evidence.get("status") not in
                {"CLOSED_1M_BREAKOUT_OBSERVED", "WAIT_1M_MICRO_BREAKOUT"}):
            return None
        structure = evidence.get("structure") if isinstance(evidence.get("structure"), Mapping) else {}
        return {
            "status": "EXACT_CURRENT_OBSERVATIONAL",
            "availability": "AVAILABLE",
            "source": expected_model, "timeframe": "1m",
            "closed_bar_cutoff": evidence.get("closed_bar_cutoff"),
            "causal_boundary_verified": True,
            "latest_high_label": structure.get("latest_high_label"),
            "latest_low_label": structure.get("latest_low_label"),
            "bias": structure.get("bias"),
            "last_event_kind": evidence.get("last_1m_event_kind"),
            "last_event_direction": evidence.get("last_1m_event_direction"),
            "micro_breakout_observed": evidence.get("trigger_observed") is True,
            "observation_only": True, "ready_authority": False,
            "decision_authority": "NONE", "execution_effect": "NONE",
        }

    if evidence.get("status") != "EXACT_1W_OBSERVATION" or evidence.get("available") is not True:
        return None
    structure = evidence.get("structure") if isinstance(evidence.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    snr = evidence.get("support_resistance") if isinstance(evidence.get("support_resistance"), Mapping) else {}
    return {
        "status": "EXACT_CURRENT_OBSERVATIONAL",
        "availability": "AVAILABLE", "source": expected_model,
        "timeframe": "1w",
        "closed_bar_cutoff": evidence.get("closed_bar_cutoff"),
        "causal_boundary_verified": True,
        "latest_high_label": structure.get("latest_high_label"),
        "latest_low_label": structure.get("latest_low_label"),
        "bias": structure.get("bias"),
        "last_event_kind": event.get("kind"),
        "last_event_direction": event.get("direction"),
        "last_event_level": event.get("level"),
        "support_resistance": {
            "available": snr.get("available"),
            "nearest_support": snr.get("nearest_support"),
            "nearest_resistance": snr.get("nearest_resistance"),
            "causal_boundary_verified": snr.get("causal_boundary_verified"),
        },
        "observation_only": True, "ready_authority": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
    }


def _symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _codes(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, (list, tuple, set)):
        return [str(v) for v in value if v not in (None, "")]
    return [str(value)]


def _base_row(symbol: str, opportunity_id: Any = None) -> dict:
    return {
        "symbol": _symbol(symbol),
        "opportunity_id": opportunity_id,
        "generation_id": None,
        "generation_instance_id": None,
        "first_seen_at": None,
        "first_seen_scope": "UNAVAILABLE",
        "source_first_seen": {},
        "sonar_context": {
            "status": "UNAVAILABLE",
            "freshness": "UNAVAILABLE",
            "internal": None,
            "external": None,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        "_canonical_lane": None,
        "_canonical_lane_generation_id": None,
        "_canonical_lane_opportunity_id": None,
        "source_membership": set(),
        "protected_reason": set(),
        "source_freshness": {},
        "current_blocker": None,
        "current_blockers": [],
        "plan_status": None,
        "canonical_ready": False,
        "current_plan_available": False,
        "fast_strength_state": None,
        "extension_flag": None,
        "market_rank": None,
        "pure_bs_rank": None,
        "pure_bs_current_move_pct": None,
        "pure_bs_peak_move_pct": None,
        "pure_bs_move_as_of": None,
        "fresh_rotation_rank": None,
        "identity_quality": "EXACT_OPPORTUNITY" if opportunity_id else "SYMBOL_ONLY",
        "_flags": {
            "reclaim": False,
            "near": False,
            "invalid": False,
            "extended": False,
            "stale": False,
            "history_only": False,
        },
    }


def _row_key(opportunity_id: Any, symbol: str, suffix: str = "") -> tuple[str, str]:
    if opportunity_id:
        return ("OPPORTUNITY", str(opportunity_id))
    return ("SYMBOL", f"{_symbol(symbol)}{suffix}")


def _ensure(rows: dict, symbol: str, opportunity_id: Any = None, suffix: str = "") -> dict:
    key = _row_key(opportunity_id, symbol, suffix)
    if key not in rows:
        rows[key] = _base_row(symbol, opportunity_id)
    return rows[key]


def _mark_source(row: dict, source: str, reason: str | None = None, freshness: Any = None):
    row["source_membership"].add(source)
    if reason:
        row["protected_reason"].add(reason)
    if freshness not in (None, ""):
        row["source_freshness"][source] = freshness


def _set_blockers(row: dict, blockers: Iterable[Any]):
    merged = []
    for code in list(row.get("current_blockers") or []) + _codes(blockers):
        if code and code not in merged:
            merged.append(code)
    row["current_blockers"] = merged[:12]
    row["current_blocker"] = merged[0] if merged else row.get("current_blocker")


def _flag_from_text(row: dict, *values: Any):
    text = " ".join(str(v or "").upper() for v in values)
    flags = row["_flags"]
    if "INVALID" in text or "HARD_BLOCK" in text:
        flags["invalid"] = True
    if "RECLAIM" in text:
        flags["reclaim"] = True
    if any(token in text for token in ("RETEST", "SECOND_LEG", "EARLY_ARMED", "REACCELERATION")):
        flags["near"] = True
    if any(token in text for token in ("VERTICAL", "PARABOLIC", "HIGH_24H_EXTENSION", "EXTENDED", "CHASE")):
        flags["extended"] = True



_SOURCE_LABELS = {
    "PURE_BS": "Pure BS",
    "FRESH_ROTATION": "Fresh Rotation",
    "FAST_STRENGTH": "Fast Strength",
    "EARLY_EVIDENCE": "Early Evidence",
    "COINSONAR_V2": "external Sonar",
    "CURRENT_CANONICAL_PLAN": "current Canonical Plan",
    "CURRENT_CANONICAL_READY": "current Canonical READY",
    "RECENT_CANONICAL_READY": "recent Canonical READY",
    "MARKET_MOVER": "Market Mover",
}

_BLOCKER_RULES = (
    (
        ("HIGH_24H_EXTENSION", "PARABOLIC", "VERTICAL", "EXTENDED", "CHASE"),
        "CHASE_EXTENDED",
        "Lokasi sudah extended / berisiko chase.",
        "Tunggu structural reset atau retest sehat, lalu revalidasi opportunity.",
        "STRUCTURAL_RESET_OR_HEALTHY_RETEST",
    ),
    (
        ("WAIT_RECLAIM", "RECLAIM_REQUIRED", "RECLAIM"),
        "WAIT_RECLAIM",
        "Reclaim level belum terkonfirmasi.",
        "Tunggu reclaim level lalu hold/acceptance sebelum evaluasi entry ulang.",
        "RECLAIM_AND_HOLD",
    ),
    (
        ("WAIT_RETEST", "RETEST_REQUIRED", "RETEST"),
        "WAIT_RETEST",
        "Retest belum terkonfirmasi.",
        "Tunggu retest sehat bertahan dan acceptance sesuai struktur.",
        "HEALTHY_RETEST_ACCEPTANCE",
    ),
    (
        ("FRESH_5M_REQUALIFICATION_REQUIRED", "WAIT_REQUALIFICATION", "REQUALIFICATION"),
        "WAIT_REQUALIFICATION",
        "Requalification fresh belum lengkap.",
        "Tunggu requalification fresh pada struktur trigger lalu evaluasi ulang.",
        "FRESH_REQUALIFICATION",
    ),
    (
        ("WAIT_BOS", "BOS_REQUIRED", "BREAKOUT_CONFIRMATION"),
        "WAIT_BOS",
        "Break of Structure belum terkonfirmasi.",
        "Tunggu BOS valid dan acceptance setelah break sebelum entry.",
        "BOS_CONFIRMATION",
    ),
    (
        ("WAIT_15M_HL", "15M_HL_REQUIRED"),
        "WAIT_15M_HL",
        "Higher Low 15M belum terkonfirmasi.",
        "Tunggu HL 15M terbentuk dan bertahan sebelum re-evaluasi.",
        "HL_15M_CONFIRMATION",
    ),
    (
        ("NO_ROOM", "WAIT_ROOM", "ROOM_INSUFFICIENT"),
        "NO_ROOM",
        "Room menuju resistance/target belum memadai.",
        "Tunggu resistance terlewati atau room kembali terbuka.",
        "ROOM_REOPENED",
    ),
    (
        ("FLOW_WEAK", "WAIT_FLOW", "FLOW_NOT_CONFIRMED"),
        "FLOW_WEAK",
        "Flow belum cukup mendukung entry.",
        "Tunggu flow kembali positif/terkonfirmasi pada evidence current.",
        "FLOW_RECOVERY",
    ),
    (
        ("RS_WEAK", "WAIT_RS", "RELATIVE_STRENGTH_WEAK"),
        "RS_WEAK",
        "Relative strength belum cukup mendukung.",
        "Tunggu relative strength pulih dan kembali terkonfirmasi.",
        "RS_RECOVERY",
    ),
    (
        ("WAIT_GEOMETRY", "GEOMETRY_NOT_READY", "INVALID_GEOMETRY"),
        "WAIT_GEOMETRY",
        "Entry / invalidation / target geometry belum lengkap.",
        "Tunggu geometry plan valid sebelum opportunity dianggap entryable.",
        "VALID_PLAN_GEOMETRY",
    ),
    (
        ("STALE", "SOURCE_STALE"),
        "STALE_EVIDENCE",
        "Evidence current sudah stale.",
        "Tunggu refresh BS/evidence fresh sebelum mengambil keputusan baru.",
        "FRESH_EVIDENCE",
    ),
    (
        ("INVALID", "HARD_BLOCK"),
        "CURRENT_INVALID",
        "State current invalid atau hard-blocked.",
        "Tunggu opportunity baru atau requalification yang membentuk state valid baru.",
        "NEW_VALID_STATE",
    ),
)

_GENERIC_PROPAGATION_CODES = {
    "PHASE5_NOT_ENTRYABLE",
    "PHASE6_NOT_QUALIFIED",
    "PHASE7_NOT_COMPLETE",
    "PHASE8_NOT_READY",
    "WAIT_ENTRY_POLICY",
    "WAIT_FINAL_QUALIFICATION",
    "WAIT_TARGET_EXIT_PLAN",
}


def _source_summary(row: dict) -> tuple[list[str], str]:
    sources = [
        _SOURCE_LABELS.get(str(source), str(source).replace("_", " ").title())
        for source in sorted(row.get("source_membership") or [])
    ]
    compact = " + ".join(sources[:4])
    if len(sources) > 4:
        compact += f" +{len(sources) - 4}"
    return sources, compact or "current reconciliation evidence"


def _specific_blocker(row: dict) -> dict:
    raw = [str(code) for code in row.get("current_blockers") or [] if code]
    if row.get("current_blocker") and str(row["current_blocker"]) not in raw:
        raw.insert(0, str(row["current_blocker"]))
    if row.get("extension_flag"):
        raw.insert(0, str(row["extension_flag"]))

    upper = [code.upper() for code in raw]
    combined = " ".join(upper)
    for tokens, normalized, blocker_text, next_text, next_condition in _BLOCKER_RULES:
        if any(token in combined for token in tokens):
            matched = next(
                (raw[index] for index, code in enumerate(upper) if any(token in code for token in tokens)),
                normalized,
            )
            return {
                "code": matched,
                "normalized_code": normalized,
                "text": blocker_text,
                "next_text": next_text,
                "next_condition": next_condition,
                "specific": True,
            }

    specific_raw = [
        code for code in raw
        if code.upper() not in _GENERIC_PROPAGATION_CODES
        and not code.upper().startswith("EXACT_PHASE")
        and not code.upper().startswith("CANONICAL_")
        and not code.upper().startswith("STRATEGY_PROFILE_")
        and not code.upper().startswith("PAPER_TELEGRAM_")
        and not code.upper().startswith("POST_CUTOVER")
        and not code.upper().endswith("_COMPLETE")
        and "READY_AUTHORITY_ACTIVE" not in code.upper()
        and "_IMMUTABLE" not in code.upper()
        and "_PROMOTED_" not in code.upper()
        and not code.upper().endswith("_EXPLICIT_NULL")
    ]
    if specific_raw:
        code = specific_raw[0]
        return {
            "code": code,
            "normalized_code": code.upper(),
            "text": str(code).replace("_", " ").capitalize() + ".",
            "next_text": "Tunggu kondisi blocker current berubah berdasarkan evidence BS berikutnya.",
            "next_condition": "CURRENT_BLOCKER_TRANSITION",
            "specific": True,
        }

    propagation_raw = [
        code for code in raw
        if code.upper() in _GENERIC_PROPAGATION_CODES
        or "_NOT_" in code.upper()
        or code.upper().startswith("WAIT_")
    ]
    if propagation_raw:
        return {
            "code": propagation_raw[0],
            "normalized_code": "CANONICAL_PLAN_INCOMPLETE",
            "text": "Canonical plan belum mencapai fase entryable.",
            "next_text": "Tunggu fase BS berikutnya lengkap; jangan bypass gate canonical.",
            "next_condition": "CANONICAL_PLAN_ADVANCE",
            "specific": False,
        }

    return {
        "code": None,
        "normalized_code": "NO_SPECIFIC_BLOCKER_EXPOSED",
        "text": "Blocker entry spesifik belum diekspos oleh evidence current.",
        "next_text": "Pantau state BS berikutnya atau buka Candidate Workspace; jangan infer blocker yang tidak tersedia.",
        "next_condition": "WAIT_FOR_SPECIFIC_CURRENT_BLOCKER",
        "specific": False,
    }


def _operational_explanation(row: dict, disposition: str, *, exact_ready_identity: bool = False) -> dict:
    source_labels, source_summary = _source_summary(row)
    state = str(row.get("fast_strength_state") or "").strip()
    blocker = _specific_blocker(row)

    if disposition == "PRIORITY_NOW" and not exact_ready_identity:
        why = "Prioritas discovery BS; exact Canonical READY pada generation current belum terverifikasi."
        blocker = {
            "code": "CURRENT_READY_IDENTITY_UNVERIFIED",
            "normalized_code": "CURRENT_READY_IDENTITY_UNVERIFIED",
            "text": "Belum ada plan READY canonical dengan identitas opportunity, generation, dan hash yang terverifikasi.",
            "next_text": "Tunggu exact current READY plan dan verifikasi ulang entry, risk, serta admission.",
            "next_condition": "WAIT_EXACT_CURRENT_READY",
            "specific": True,
        }
    elif disposition == "PRIORITY_NOW":
        why = "Canonical READY aktif pada opportunity current."
        blocker = {
            "code": None,
            "normalized_code": "NO_CANONICAL_ENTRY_BLOCKER",
            "text": "Tidak ada blocker entry canonical aktif.",
            "next_text": "Gunakan plan READY canonical; execution authority tetap di luar read-model ini.",
            "next_condition": "FOLLOW_CURRENT_READY_PLAN",
            "specific": True,
        }
    elif disposition == "NEAR_ENTRY":
        why = "Opportunity current sudah berada di jalur retest / requalification dekat entry."
    elif disposition == "REENTRY_WATCH":
        why = "Opportunity current masih valid untuk dipantau pada jalur reclaim / re-entry."
    elif disposition == "CAPTURED_BUT_EXTENDED":
        why = "Pergerakan terdeteksi, tetapi lokasi current sudah extended sehingga anti-chase berlaku."
    elif disposition == "CURRENTLY_INVALID":
        why = "Opportunity terdeteksi tetapi state BS current invalid atau hard-blocked."
    elif disposition == "STALE_OR_SUPERSEDED":
        why = "Evidence terlindungi ada, tetapi freshness/identity tidak cukup untuk dianggap current."
    elif disposition == "HISTORY_ONLY":
        why = "Ada riwayat READY, tetapi tidak terikat ke opportunity current."
    else:
        why = "Opportunity current tetap protected sambil evidence entry membangun."

    evidence_bits = []
    if state:
        evidence_bits.append(f"state {state}")
    if source_summary:
        evidence_bits.append(source_summary)
    if evidence_bits:
        why += " Evidence: " + " · ".join(evidence_bits) + "."

    return {
        "why": {
            "text": why,
            "basis": source_labels,
        },
        "blocker": {
            "code": blocker["code"],
            "normalized_code": blocker["normalized_code"],
            "text": blocker["text"],
            "specific": blocker["specific"],
        },
        "next": {
            "condition": blocker["next_condition"],
            "text": blocker["next_text"],
        },
        "source": "CURRENT_RECONCILIATION_AND_BS_EVIDENCE",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def _final_disposition(row: dict) -> tuple[str, str]:
    flags = row["_flags"]
    if row.get("canonical_ready"):
        return "PRIORITY_NOW", "CURRENT_CANONICAL_READY"
    if flags["invalid"]:
        return "CURRENTLY_INVALID", "CURRENT_STATE_INVALID_OR_HARD_BLOCKED"
    if flags["reclaim"]:
        return "REENTRY_WATCH", "CURRENT_RECLAIM_REQUALIFICATION"
    if flags["extended"]:
        return "CAPTURED_BUT_EXTENDED", "CURRENT_EXTENSION_OR_ANTI_CHASE_CONTEXT"
    if flags["near"]:
        return "NEAR_ENTRY", "CURRENT_RETEST_SECOND_LEG_OR_EARLY_ARMED"
    if flags["stale"] and not row.get("opportunity_id"):
        return "STALE_OR_SUPERSEDED", "SOURCE_STALE_WITHOUT_CURRENT_BS_IDENTITY"
    if flags["history_only"] and not row.get("opportunity_id"):
        return "HISTORY_ONLY", "RECENT_READY_NOT_BOUND_TO_CURRENT_OPPORTUNITY"
    return "WATCH_BUILDING", "CURRENT_PROTECTED_CANDIDATE_NOT_YET_ACTIONABLE"


def _opportunity_rows(unified_opportunities: list[dict], rows: dict, now: datetime) -> dict[str, list[dict]]:
    by_symbol = defaultdict(list)
    for raw in unified_opportunities:
        if not isinstance(raw, dict):
            continue
        symbol = _symbol(raw.get("symbol"))
        opportunity_id = raw.get("opportunity_id")
        if not symbol or not opportunity_id:
            continue
        row = _ensure(rows, symbol, opportunity_id)
        episode = raw.get("episode_index")
        if type(episode) is int and episode >= 1:
            row["episode_index"] = episode
        # Copy M08's exact current-opportunity episode anchor verbatim when it
        # is valid. Older packets did not publish first_seen_scope, so preserve
        # the legacy label only as a compatibility fallback.
        first_seen = _utc(raw.get("first_seen_at"))
        if first_seen is not None and first_seen <= now:
            row["first_seen_at"] = first_seen.isoformat().replace("+00:00", "Z")
            published_scope = str(raw.get("first_seen_scope") or "").upper()
            row["first_seen_scope"] = (
                published_scope
                if published_scope in {"CURRENT_OPPORTUNITY_EPISODE", "UNIFIED_BS_OBSERVED_WINDOW"}
                else "UNIFIED_BS_OBSERVED_WINDOW"
            )
        for source, field in (
            ("PURE_BS", "pure_bs_first_seen_at"),
            ("FRESH_ROTATION", "fresh_rotation_first_seen_at"),
            ("FAST_STRENGTH", "fast_strength_first_seen_at"),
        ):
            stamp = _utc(raw.get(field))
            if stamp is not None and stamp <= now:
                row["source_first_seen"][source] = stamp.isoformat().replace("+00:00", "Z")
        by_symbol[symbol].append(row)
        sources = {
            str(v).upper()
            for v in _as_list(raw.get("sources"))
            if v not in (None, "")
        }
        for prov in _as_list(raw.get("source_provenance")):
            if not isinstance(prov, dict):
                continue
            source = str(prov.get("source") or "").upper()
            if source:
                sources.add(source)
                _mark_source(row, source, freshness=prov.get("observed_at"))
                if source == "PURE_BS":
                    payload = _as_dict(prov.get("payload"))
                    current_move = payload.get("current_move_pct")
                    peak_move = payload.get("peak_move_pct")
                    if type(current_move) in (int, float):
                        row["pure_bs_current_move_pct"] = float(current_move)
                    if type(peak_move) in (int, float):
                        row["pure_bs_peak_move_pct"] = float(peak_move)
                    if row.get("pure_bs_current_move_pct") is not None or row.get("pure_bs_peak_move_pct") is not None:
                        row["pure_bs_move_as_of"] = prov.get("observed_at")
        if raw.get("pure_bs_selected") is True:
            sources.add("PURE_BS")
            row["pure_bs_rank"] = raw.get("pure_bs_rank")
            row["protected_reason"].add("PURE_BS_SELECTED")
        if raw.get("fresh_rotation_top10") is True:
            sources.add("FRESH_ROTATION")
            row["fresh_rotation_rank"] = raw.get("fresh_rotation_rank")
            row["protected_reason"].add("FRESH_ROTATION_TOP10")
        if raw.get("fast_strength_active") is True:
            sources.add("FAST_STRENGTH")
            row["protected_reason"].add("FAST_STRENGTH_ACTIVE")
        for source in sources:
            _mark_source(row, source)
        evidence = _as_dict(raw.get("fast_strength_evidence"))
        state = (
            evidence.get("qualification_status")
            or evidence.get("state")
            or raw.get("early_spot_expansion_state")
        )
        row["fast_strength_state"] = state
        _flag_from_text(
            row,
            state,
            raw.get("confirmation_path"),
            raw.get("early_spot_expansion_state"),
        )
    return by_symbol



def _unique_contexts(state: Any, model: str) -> dict[str, dict]:
    packet = _as_dict(state)
    if packet.get("model") != model or packet.get("execution_effect") != "NONE":
        return {}
    rows = _as_list(packet.get("contexts"))
    counts = Counter(
        str(item.get("opportunity_id"))
        for item in rows if isinstance(item, dict) and item.get("opportunity_id")
    )
    return {
        str(item["opportunity_id"]): item
        for item in rows
        if isinstance(item, dict)
        and item.get("opportunity_id")
        and counts[str(item["opportunity_id"])] == 1
    }


def _current_structure_projection(
    row: dict,
    market_contexts: dict[str, dict],
    structure_contexts: dict[str, dict],
) -> dict:
    expected_timeframes = ("1w", "1d", "4h", "1h", "15m", "5m", "1m")

    def unavailable_projection(reason: str) -> dict:
        return {
            "status": "UNAVAILABLE_EXACT_CURRENT_M10",
            "source": "M10_UNIFIED_INVALIDATION_RESEARCH",
            "reason": reason,
            "timeframes": {
                tf: {
                    "status": "UNAVAILABLE",
                    "availability": "UNAVAILABLE",
                    "reason": reason,
                }
                for tf in expected_timeframes
            },
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    oid = str(row.get("opportunity_id") or "")
    current = market_contexts.get(oid)
    source = structure_contexts.get(oid)
    if not oid or not isinstance(current, dict) or not isinstance(source, dict):
        return unavailable_projection("EXACT_OPPORTUNITY_CONTEXT_MISSING")
    if (
        _symbol(current.get("symbol")) != row.get("symbol")
        or _symbol(source.get("symbol")) != row.get("symbol")
        or source.get("market_context_id") != current.get("market_context_id")
        or source.get("market_data_as_of") != current.get("market_data_as_of")
        or current.get("causal_boundary_verified") is not True
        or source.get("causal_boundary_verified") is not True
        or source.get("retrospective_join") is not False
        or source.get("future_source_read") is not False
        or source.get("outcome_source_read") is not False
    ):
        return unavailable_projection("EXACT_CURRENT_M10_IDENTITY_OR_CAUSALITY_FAILED")

    readiness = _as_dict(source.get("execution_readiness"))
    geometry = _as_dict(source.get("support_resistance_geometry"))
    resistance_gate = _as_dict(geometry.get("resistance_entry_gate"))
    momentum_flow = _as_dict(source.get("momentum_flow_guard"))
    mtf_packet = _as_dict(source.get("multi_timeframe_structure"))
    mtf_timeframes = _as_dict(mtf_packet.get("timeframes"))

    def tf_projection(tf: str) -> dict:
        published = _as_dict(mtf_timeframes.get(tf))
        availability = str(published.get("availability") or "").upper()
        if (
            availability == "AVAILABLE"
            and published.get("causal_boundary_verified") is True
        ):
            return {
                "status": "EXACT_CURRENT",
                "availability": "AVAILABLE",
                "source": published.get("source"),
                "closed_bar_cutoff": published.get("closed_bar_cutoff"),
                "latest_high_label": published.get("latest_high_label"),
                "latest_low_label": published.get("latest_low_label"),
                "bias": published.get("bias"),
                "last_event_kind": published.get("last_event_kind"),
                "last_event_direction": published.get("last_event_direction"),
                "last_event_level": published.get("last_event_level"),
                "support_resistance": dict(
                    _as_dict(published.get("support_resistance"))
                ),
            }
        if availability == "STALE":
            return {
                "status": "STALE_M10_STRUCTURE",
                "availability": "STALE",
                "reason": published.get("reason") or "M10_TIMEFRAME_STALE",
                "source": published.get("source"),
                "closed_bar_cutoff": published.get("closed_bar_cutoff"),
            }
        if published:
            return {
                "status": "UNAVAILABLE_NOT_PUBLISHED_BY_M10",
                "availability": "UNAVAILABLE",
                "reason": published.get("reason") or "M10_TIMEFRAME_UNAVAILABLE",
                "source": published.get("source"),
                "closed_bar_cutoff": published.get("closed_bar_cutoff"),
            }

        # Backward compatibility for a pre-Sesi-3 M10 producer during rolling
        # deploy: 15M/5M remain exact from existing execution_readiness.
        if tf == "15m":
            return {
                "status": "EXACT_CURRENT",
                "availability": "AVAILABLE",
                "source": "M10_UNIFIED_INVALIDATION_RESEARCH",
                "closed_bar_cutoff": _as_dict(source.get("source_cutoffs")).get(
                    "15m_closed_bar_cutoff_at"
                ),
                "latest_high_label": readiness.get("latest_15m_high_label"),
                "latest_low_label": readiness.get("latest_15m_low_label"),
                "last_event_direction": readiness.get("last_15m_event_direction"),
            }
        if tf == "5m":
            return {
                "status": "EXACT_CURRENT",
                "availability": "AVAILABLE",
                "source": "M10_UNIFIED_INVALIDATION_RESEARCH",
                "closed_bar_cutoff": _as_dict(source.get("source_cutoffs")).get(
                    "5m_closed_bar_cutoff_at"
                ),
                "latest_high_label": readiness.get("latest_5m_high_label"),
                "latest_low_label": readiness.get("latest_5m_low_label"),
                "last_event_direction": readiness.get("last_5m_event_direction"),
            }
        return {
            "status": "UNAVAILABLE_NOT_PUBLISHED_BY_M10",
            "availability": "UNAVAILABLE",
            "reason": f"M10_TIMEFRAME_{tf.upper()}_NOT_PUBLISHED",
        }

    return {
        "status": "EXACT_CURRENT_M10_STRUCTURE",
        "source": "M10_UNIFIED_INVALIDATION_RESEARCH",
        "opportunity_id": oid,
        "market_context_id": source.get("market_context_id"),
        "market_data_as_of": source.get("market_data_as_of"),
        "timeframes": {tf: tf_projection(tf) for tf in expected_timeframes},
        "execution_readiness": {
            "state": readiness.get("state"),
            "gate_pass": readiness.get("gate_pass"),
            "entry_structure_timeframe": readiness.get("entry_structure_timeframe"),
            "execution_timeframe": readiness.get("execution_timeframe"),
            "resistance_breakout_accepted": readiness.get("resistance_breakout_accepted"),
        },
        "support_resistance": {
            "inside_active_resistance": geometry.get("inside_active_resistance"),
            "nearest_resistance_room_pct": geometry.get("nearest_resistance_room_pct"),
            "room_gate_pass": geometry.get("room_gate_pass"),
            "resistance_gate_state": resistance_gate.get("state"),
            "resistance_gate_pass": resistance_gate.get("gate_pass"),
        },
        "momentum_flow_state": momentum_flow.get("state"),
        "momentum_flow_gate_pass": momentum_flow.get("gate_pass"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def _current_qualification_projection(
    row: dict,
    market_contexts: dict[str, dict],
    generation_contexts: dict[str, dict],
    qualification_contexts: dict[str, dict],
) -> dict:
    unavailable = {
        "status": "UNAVAILABLE_EXACT_CURRENT_M19",
        "source": "M19_FINAL_QUALIFICATION",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    oid = str(row.get("opportunity_id") or "")
    current = market_contexts.get(oid)
    generation = generation_contexts.get(oid)
    qualification = qualification_contexts.get(oid)
    if not oid or not all(isinstance(x, dict) for x in (current, generation, qualification)):
        return dict(unavailable, reason="EXACT_OPPORTUNITY_CONTEXT_MISSING")

    exact_common = (
        _symbol(current.get("symbol")) == row.get("symbol")
        and _symbol(generation.get("symbol")) == row.get("symbol")
        and _symbol(qualification.get("symbol")) == row.get("symbol")
        and generation.get("market_context_id") == current.get("market_context_id")
        and qualification.get("market_context_id") == current.get("market_context_id")
        and current.get("causal_boundary_verified") is True
        and generation.get("retrospective_join") is False
        # M14 older trusted packets predate these explicit flags. If present
        # they must be False; absence preserves the pre-Sesi-8 accepted contract.
        and generation.get("future_source_read") in (None, False)
        and generation.get("outcome_source_read") in (None, False)
        and qualification.get("retrospective_join") is False
        and qualification.get("symbol_only_strategy_join") is False
        and qualification.get("future_source_read") is False
        and qualification.get("outcome_source_read") is False
    )
    if not exact_common:
        return dict(unavailable, reason="EXACT_CURRENT_M14_M19_IDENTITY_OR_CAUSALITY_FAILED")

    readiness = _as_dict(qualification.get("entry_execution_readiness"))
    anti_chase = _as_dict(qualification.get("anti_chase"))
    geometry = _as_dict(qualification.get("support_resistance_geometry"))
    generation_state = _as_dict(generation.get("generation"))
    generation_id = generation_state.get("generation_id")
    qualification_generation_id = qualification.get("generation_id")

    # A current Phase-5 WAIT legitimately has no active Generation. M19 still
    # publishes an exact Opportunity+Market-Context decision. Surface that
    # current WAIT explicitly rather than mislabelling it as unavailable, but
    # keep it distinct from the generation-bound M19 status used by Primary-4.
    no_active_generation_wait = (
        generation.get("generation_alive") is False
        and not generation_id
        and not qualification_generation_id
        and qualification.get("qualification_pass") is False
        and str(qualification.get("qualification_status") or "") == "WAIT_ENTRY_POLICY"
        and str(qualification.get("entry_policy_status") or "")
            != "ENTRYABLE_RESEARCH_CANDIDATE"
    )
    if no_active_generation_wait:
        return {
            "status": "EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION",
            "source": "M19_FINAL_QUALIFICATION",
            "opportunity_id": oid,
            "generation_id": None,
            "generation_seq": generation.get("generation_seq"),
            "no_active_generation": True,
            "market_context_id": qualification.get("market_context_id"),
            "evaluated_at": qualification.get("evaluated_at"),
            "lane": None,
            "qualification_status": qualification.get("qualification_status"),
            "qualification_pass": False,
            "entry_policy_status": qualification.get("entry_policy_status"),
            "entry_execution_readiness": {
                "state": readiness.get("state"),
                "gate_pass": readiness.get("gate_pass"),
                "latest_15m_high_label": readiness.get("latest_15m_high_label"),
                "latest_15m_low_label": readiness.get("latest_15m_low_label"),
                "latest_5m_high_label": readiness.get("latest_5m_high_label"),
                "latest_5m_low_label": readiness.get("latest_5m_low_label"),
                "last_15m_event_direction": readiness.get("last_15m_event_direction"),
                "last_5m_event_direction": readiness.get("last_5m_event_direction"),
            },
            "nearest_resistance_room_pct": geometry.get("nearest_resistance_room_pct"),
            "inside_active_resistance": geometry.get("inside_active_resistance"),
            "anti_chase_state": anti_chase.get("state"),
            "reason_codes": _codes(qualification.get("reason_codes")),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "primary4_eligible": False,
        }

    if (
        not generation_id
        or generation.get("generation_alive") is not True
        or qualification_generation_id != generation_id
    ):
        return dict(unavailable, reason="EXACT_CURRENT_M14_M19_IDENTITY_OR_CAUSALITY_FAILED")

    return {
        "status": "EXACT_CURRENT_M19_QUALIFICATION",
        "source": "M19_FINAL_QUALIFICATION",
        "opportunity_id": oid,
        "generation_id": generation_id,
        "generation_seq": generation.get("generation_seq"),
        "entry_policy_id": qualification.get("entry_policy_id"),
        "qualification_id": qualification.get("qualification_id"),
        "no_active_generation": False,
        "market_context_id": qualification.get("market_context_id"),
        "evaluated_at": qualification.get("evaluated_at"),
        "lane": qualification.get("lane"),
        "qualification_status": qualification.get("qualification_status"),
        "qualification_pass": qualification.get("qualification_pass"),
        "entry_policy_status": qualification.get("entry_policy_status"),
        "entry_execution_readiness": {
            "state": readiness.get("state"),
            "gate_pass": readiness.get("gate_pass"),
            "latest_15m_high_label": readiness.get("latest_15m_high_label"),
            "latest_15m_low_label": readiness.get("latest_15m_low_label"),
            "latest_5m_high_label": readiness.get("latest_5m_high_label"),
            "latest_5m_low_label": readiness.get("latest_5m_low_label"),
            "last_15m_event_direction": readiness.get("last_15m_event_direction"),
            "last_5m_event_direction": readiness.get("last_5m_event_direction"),
        },
        "nearest_resistance_room_pct": geometry.get("nearest_resistance_room_pct"),
        "inside_active_resistance": geometry.get("inside_active_resistance"),
        "anti_chase_state": anti_chase.get("state"),
        "reason_codes": _codes(qualification.get("reason_codes")),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def _mtf_presentation(market_evidence: Any) -> dict:
    """Return-only observation. Never classify structure, continuation or entry."""
    evidence = _as_dict(_as_dict(market_evidence).get("coin_momentum"))
    returns = _as_dict(evidence.get("returns_pct"))
    expected = ("24h", "4h", "1h", "15m", "5m")
    if (
        evidence.get("source") != "ORIGINAL_BS_VERIFIED_CLOSED_CANDLE_RETURNS"
        or evidence.get("structural_trend_verified") is not False
        or any(type(returns.get(tf)) not in (float, int) for tf in expected)
    ):
        return {
            "status": "UNAVAILABLE",
            "reason": "Verified closed-candle returns unavailable.",
            "structural_trend_verified": False,
            "ready_authority": False,
        }
    values = {tf: float(returns[tf]) for tf in expected}
    return {
        "status": "VERIFIED_RETURNS_ONLY",
        "returns_pct": {tf: round(v, 3) for tf, v in values.items()},
        "as_of": evidence.get("as_of"),
        "reason": "Momentum returns only; exact structure is projected from M10.",
        "structural_trend_verified": False,
        "ready_authority": False,
    }


PRIMARY4_DISCOVERY_SOURCES = {
    "PURE_BS",
    "FRESH_ROTATION",
    "FAST_STRENGTH",
    "EARLY_EVIDENCE",
    "CURRENT_CANONICAL_READY",
}

PRIMARY4_ELIGIBLE_TRADEABILITY = {"READY", "NEAR_ENTRY", "REENTRY"}
PRIMARY4_NEAR_RECLAIM_STATES = {"WAIT_5M_RECLAIM_OR_HL", "WAIT_15M_RECLAIM"}
PRIMARY4_NOT_NOW_QUALIFICATION = {
    "WAIT_ACTIVE_RESISTANCE",
    "WAIT_BETTER_ENTRY",
    "WAIT_RISK_POLICY",
    "WAIT_INVALIDATION_AUTHORITY",
    "WAIT_SUPPORT_SAFE_INVALIDATION",
    "WAIT_THESIS_INVALIDATION",
    "WAIT_THESIS_RESET",
    "WAIT_LIQUIDITY",
    "WAIT_OWNER_CONFLICT",
    "REJECT_RESEARCH_CANDIDATE",
}


def _primary4_tradeability(row: dict) -> dict:
    """Read-only trade-review proximity from exact existing BS/M19 evidence.

    This does not create READY, BUY, risk or entry authority. It only decides
    whether an already-protected candidate deserves one of four operator
    review slots. Generic discovery/WATCH evidence is intentionally
    insufficient.
    """
    disposition = str(row.get("current_disposition") or "")
    identity_quality = str(row.get("identity_quality") or "")

    def result(state: str, reason: str, exclusion: str | None) -> dict:
        return {
            "state": state,
            "reason": reason,
            "eligible": state in PRIMARY4_ELIGIBLE_TRADEABILITY,
            "exclusion_reason": exclusion,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    if identity_quality == "AMBIGUOUS_SYMBOL_MULTIPLE_CURRENT_OPPORTUNITIES":
        return result("NOT_NOW", "EXACT_OPPORTUNITY_IDENTITY_AMBIGUOUS",
                      "EXCLUDED_IDENTITY_AMBIGUOUS")

    if row.get("canonical_ready") is True:
        return result("READY", "CURRENT_CANONICAL_READY", None)

    if disposition == "CAPTURED_BUT_EXTENDED" or row.get("extension_flag"):
        return result("CAPTURED", "CURRENT_EXTENSION_OR_ANTI_CHASE_CONTEXT",
                      "EXCLUDED_PRIMARY4_CAPTURED_EXTENDED")
    if disposition in {"CURRENTLY_INVALID", "STALE_OR_SUPERSEDED", "HISTORY_ONLY"}:
        return result("NOT_NOW", f"CURRENT_DISPOSITION_{disposition}",
                      f"EXCLUDED_DISPOSITION_{disposition}")
    if not row.get("opportunity_id"):
        return result("WATCH", "CURRENT_EXACT_OPPORTUNITY_REQUIRED",
                      "EXCLUDED_WATCH_NO_CURRENT_OPPORTUNITY")

    qualification = _as_dict(row.get("current_qualification"))
    if qualification.get("status") != "EXACT_CURRENT_M19_QUALIFICATION":
        return result("WATCH", "EXACT_CURRENT_M19_QUALIFICATION_REQUIRED",
                      "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE")

    anti_chase = str(qualification.get("anti_chase_state") or "")
    if anti_chase == "CHASE_PREMIUM_WITHOUT_REBASE":
        return result("CAPTURED", "M19_ANTI_CHASE_REBASE_REQUIRED",
                      "EXCLUDED_PRIMARY4_ANTI_CHASE")

    qualification_status = str(qualification.get("qualification_status") or "")
    entry_policy_status = str(qualification.get("entry_policy_status") or "")
    lane = str(qualification.get("lane") or "").upper()
    readiness = _as_dict(qualification.get("entry_execution_readiness"))
    execution_state = str(readiness.get("state") or "")
    execution_gate = readiness.get("gate_pass")
    reason_codes = set(_codes(qualification.get("reason_codes")))

    if (
        qualification_status == "QUALIFIED_RESEARCH_CANDIDATE"
        and qualification.get("qualification_pass") is True
        and entry_policy_status == "ENTRYABLE_RESEARCH_CANDIDATE"
        and lane in {"FAST", "MEDIUM", "SWING"}
    ):
        return result("NEAR_ENTRY", "M19_QUALIFIED_RESEARCH_CANDIDATE", None)

    if qualification_status == "WAIT_EXECUTION_READINESS":
        if entry_policy_status != "ENTRYABLE_RESEARCH_CANDIDATE" or lane not in {"FAST", "MEDIUM", "SWING"}:
            return result("NOT_NOW", "M19_EXECUTION_WAIT_WITHOUT_ENTRYABLE_LANE",
                          "EXCLUDED_PRIMARY4_EXECUTION_IDENTITY_INCOMPLETE")
        if qualification.get("inside_active_resistance") is True:
            return result("NOT_NOW", "M19_ACTIVE_RESISTANCE_CONFLICT",
                          "EXCLUDED_PRIMARY4_ACTIVE_RESISTANCE")
        if (
            execution_gate is False
            and execution_state in PRIMARY4_NEAR_RECLAIM_STATES
            and execution_state in reason_codes
        ):
            return result("REENTRY", f"M19_{execution_state}", None)
        if execution_state == "WAIT_15M_STRUCTURE_RESET":
            return result("NOT_NOW", "M19_WAIT_15M_STRUCTURE_RESET",
                          "EXCLUDED_PRIMARY4_STRUCTURAL_RESET")
        if execution_state == "WAIT_5M_BEARISH_STRUCTURE":
            return result("NOT_NOW", "M19_WAIT_5M_BEARISH_STRUCTURE",
                          "EXCLUDED_PRIMARY4_BEARISH_STRUCTURE")
        return result("WATCH", f"M19_{execution_state or 'EXECUTION_NOT_READY'}",
                      "EXCLUDED_PRIMARY4_EXECUTION_NOT_NEAR_TRIGGER")

    if qualification_status == "WAIT_ACTIVE_RESISTANCE":
        return result("NOT_NOW", "M19_WAIT_ACTIVE_RESISTANCE",
                      "EXCLUDED_PRIMARY4_ACTIVE_RESISTANCE")
    if qualification_status in PRIMARY4_NOT_NOW_QUALIFICATION:
        return result("NOT_NOW", f"M19_{qualification_status}",
                      f"EXCLUDED_PRIMARY4_{qualification_status}")
    if qualification_status == "WAIT_ENTRY_POLICY":
        return result("WATCH", f"M19_WAIT_ENTRY_POLICY_{entry_policy_status or 'UNKNOWN'}",
                      "EXCLUDED_PRIMARY4_ENTRY_POLICY_NOT_ENTRYABLE")
    if qualification_status == "WAIT_LANE_EVIDENCE":
        return result("WATCH", "M19_WAIT_LANE_EVIDENCE",
                      "EXCLUDED_PRIMARY4_LANE_EVIDENCE_UNAVAILABLE")

    return result("WATCH", f"M19_{qualification_status or 'QUALIFICATION_WAIT'}",
                  "EXCLUDED_PRIMARY4_NOT_TRADE_REVIEWABLE")


def _rank_or_inf(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 10**9


def _primary4_eligibility(row: dict) -> tuple[bool, str | None]:
    tradeability = _primary4_tradeability(row)
    if tradeability["eligible"]:
        return True, None
    return False, str(tradeability.get("exclusion_reason") or "EXCLUDED_PRIMARY4_NOT_TRADE_REVIEWABLE")


def _primary4_sort_key(row: dict) -> tuple:
    """Exact-current M19 tradeability first; discovery rank is tie-break only."""

    tradeability_order = {"READY": 0, "NEAR_ENTRY": 1, "REENTRY": 2}
    reclaim_order = {"WAIT_5M_RECLAIM_OR_HL": 0, "WAIT_15M_RECLAIM": 1}
    qualification = _as_dict(row.get("current_qualification"))
    readiness = _as_dict(qualification.get("entry_execution_readiness"))
    sources = set(row.get("source_membership") or [])
    return (
        tradeability_order.get(str(row.get("primary4_tradeability_state") or ""), 99),
        reclaim_order.get(str(readiness.get("state") or ""), 99),
        0 if "FAST_STRENGTH" in sources else 1,
        0 if "FRESH_ROTATION" in sources else 1,
        0 if "PURE_BS" in sources else 1,
        0 if "EARLY_EVIDENCE" in sources else 1,
        _rank_or_inf(row.get("fresh_rotation_rank")),
        _rank_or_inf(row.get("pure_bs_rank")),
        _rank_or_inf(row.get("market_rank")),
        str(row.get("symbol") or ""),
        str(row.get("opportunity_id") or ""),
    )


def _apply_primary4_selection(rows: list[dict], target_slots: int = 4) -> dict:
    eligible = []
    for row in rows:
        tradeability = _primary4_tradeability(row)
        row["primary4_tradeability_state"] = tradeability["state"]
        row["primary4_tradeability_reason"] = tradeability["reason"]
        row["primary4_tradeability_authority"] = "M37_READ_ONLY_FROM_EXACT_M19"
        ok, exclusion = _primary4_eligibility(row)
        row["primary4_slot"] = None
        if ok:
            eligible.append(row)
            row["included_in_primary_4"] = False
            row["exclusion_reason"] = "EXCLUDED_PRIMARY4_CAPACITY"
            row["primary4_selection_state"] = "QUALIFIED_NOT_SELECTED"
        else:
            row["included_in_primary_4"] = False
            row["exclusion_reason"] = exclusion
            row["primary4_selection_state"] = "EXCLUDED"

    eligible.sort(key=_primary4_sort_key)
    selected = eligible[:target_slots]
    for slot, row in enumerate(selected, start=1):
        row["included_in_primary_4"] = True
        row["exclusion_reason"] = None
        row["primary4_selection_state"] = "SELECTED_PRIMARY_4"
        row["primary4_slot"] = slot

    slots = []
    for slot in range(1, target_slots + 1):
        if slot <= len(selected):
            row = selected[slot - 1]
            slots.append({
                "slot": slot,
                "state": "SELECTED",
                "symbol": row.get("symbol"),
                "opportunity_id": row.get("opportunity_id"),
                "current_disposition": row.get("current_disposition"),
                "tradeability_state": row.get("primary4_tradeability_state"),
                "tradeability_reason": row.get("primary4_tradeability_reason"),
            })
        else:
            slots.append({
                "slot": slot,
                "state": "EMPTY",
                "symbol": None,
                "opportunity_id": None,
                "current_disposition": None,
                "reason": "NO_QUALIFIED_CURRENT_CANDIDATE",
            })

    omitted_without_reason = [
        row for row in rows
        if row.get("included_in_primary_4") is False
        and not row.get("exclusion_reason")
    ]
    if omitted_without_reason:
        raise ValueError("PRIMARY4_OMISSION_GUARD_FAILED")

    return {
        "selected": selected,
        "slots": slots,
        "eligible_count": len(eligible),
        "omitted_without_reason_count": 0,
    }


def _native_watch_forward_quality_coverage(rows: list[dict]) -> dict:
    """Read-only evidence denominator; never infer Stage or entry from WATCH.

    A signed Native WATCH receipt is an observation, not a Stage transition,
    a V2.2 timing RECHECK, or a canonical entry. Frame confirmation counts
    may overlap across lanes and repeated receipt times; these are NOT trades.
    """
    observed = [r for r in rows if isinstance(r.get("native_pattern_lane_watch"), dict)]
    unique_generations = {
        (r.get("symbol"), r.get("opportunity_id"),
         r["native_pattern_lane_watch"].get("generation_id"))
        for r in observed
    }
    by_tf = {}
    for row in observed:
        watch = row["native_pattern_lane_watch"]
        for tf, counts in _as_dict(watch.get("confirmation_timing_by_timeframe")).items():
            if tf not in ("15m", "1h", "4h", "1d") or not isinstance(counts, dict):
                continue
            bucket = by_tf.setdefault(tf, {
                "recent_bullish": 0, "recent_bearish": 0,
                "historical_bullish": 0, "historical_bearish": 0,
            })
            for name in bucket:
                v = counts.get(name)
                if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                    bucket[name] += v

    # There is currently NO accepted current Stage transition producer nor
    # exact-generation V2.2 RECHECK source in this Web read-model contract.
    # A WATCH lane PASS_OBSERVATIONAL cannot silently establish those facts.
    return {
        "status": ("HOLD_NO_CAUSAL_STAGE_OR_ENTRY_TIMING"
                   if observed else "NO_CURRENT_NATIVE_WATCH_OBSERVATIONS"),
        "native_watch_observation_count": len(observed),
        "distinct_exact_generation_count": len(unique_generations),
        "signed_pattern_confirmation_by_timeframe": dict(sorted(by_tf.items())),
        "current_movement_stage_attestation": "NOT_PUBLISHED_IN_CURRENT_MODEL",
        "entry_timing_recheck_attestation": "NOT_JOINED_IN_CURRENT_MODEL",
        "forward_entry_outcome_sample_count": 0,
        "forward_entry_performance_claim_allowed": False,
        "count_semantics": "PATTERN_OBSERVATIONS_NOT_INDEPENDENT_TRADES",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_candidate_reconciliation(
    *,
    unified_opportunities: list[dict],
    canonical_contexts: list[dict],
    ready_pending_positions: list[dict],
    early_evidence_candidates: list[dict],
    signal_history: list[dict],
    market_movers: dict,
    evaluated_at: Any,
    recent_ready_seconds: int = 86400,
    enable_primary4: bool = False,
    stage_history: list[dict] | None = None,
    stage_current_enabled: bool = False,
    stage_source_evaluated_at: str | None = None,
    native_watch_data: list[dict] | None = None,
    market_context_state: dict | None = None,
    structure_state: dict | None = None,
    generation_state: dict | None = None,
    opportunity_source_state: dict | None = None,
    market_context_as_of: str | None = None,
    final_qualification_state: dict | None = None,
    target_exit_state: dict | None = None,
) -> dict:
    """Build candidate reconciliation; K2 selector is opt-in for runtime cutover."""

    now = _utc(evaluated_at) or datetime.now(timezone.utc)
    # WATCH history is never a current Stage/Pattern or trade authority.
    history_index = defaultdict(list)
    for item in _as_list(stage_history):
        if not isinstance(item, dict) or item.get("history_scope") != "SIGNED_UNIFIED_BS_WATCH_HISTORY_ONLY":
            continue
        if type(item.get("episode_index")) is not int:
            continue
        key = (_symbol(item.get("symbol")), str(item.get("opportunity_id") or ""), item["episode_index"])
        history_index[key].append(item)
    watch_index = {}
    for item in _as_list(native_watch_data):
        if (not isinstance(item,dict) or
            item.get("native_watch_scope") != "EXACT_CURRENT_NATIVE_BS_WATCH_NOT_READY" or
            item.get("canonical_ready") is not False or
            type(item.get("episode_index")) is not int):
            continue
        key = (_symbol(item.get("symbol")),str(item.get("opportunity_id") or ""),
               item["episode_index"])
        if key not in watch_index or str(item.get("evaluated_at")) > str(watch_index[key].get("evaluated_at")):
            watch_index[key] = item
    rows: dict[tuple[str, str], dict] = {}
    by_symbol = _opportunity_rows(_as_list(unified_opportunities), rows, now)
    active_opportunity_ids = {
        str(raw.get("opportunity_id"))
        for raw in _as_list(unified_opportunities)
        if isinstance(raw, dict) and raw.get("opportunity_id")
    }

    context_identity_counts = Counter(
        str(raw.get("opportunity_id"))
        for raw in _as_list(canonical_contexts)
        if isinstance(raw, dict) and raw.get("opportunity_id")
    )
    contexts = {
        str(raw.get("opportunity_id")): raw
        for raw in _as_list(canonical_contexts)
        if isinstance(raw, dict) and raw.get("opportunity_id")
    }
    for opportunity_id, context in contexts.items():
        symbol = _symbol(context.get("symbol"))
        if not symbol:
            matching = [
                row for row in rows.values()
                if str(row.get("opportunity_id") or "") == opportunity_id
            ]
            symbol = matching[0]["symbol"] if matching else ""
        if not symbol:
            continue
        row = _ensure(rows, symbol, opportunity_id)
        _mark_source(row, "CURRENT_CANONICAL_PLAN", "CURRENT_CANONICAL_CONTEXT")
        row["plan_status"] = context.get("plan_status")
        row["current_plan_available"] = bool(context.get("entry_reference") or context.get("entry"))
        # Projection only: exact current BS context, opportunity AND generation.
        # Never infer Lane from a symbol, price velocity, research or HOLD urgency.
        source_generation = str(context.get("generation_id") or "")
        lane = str(context.get("lane") or "").upper()
        lane_authorized = (
            lane in {"FAST", "MEDIUM", "SWING"}
            and bool(source_generation)
            and opportunity_id in active_opportunity_ids
            and str(row.get("opportunity_id") or "") == opportunity_id
            and row.get("symbol") == symbol
            and context.get("authority_mode") == "CANONICAL_ACTIVE"
            and context.get("decision_authority") == "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
            and context.get("shadow_only") is False
            and context.get("symbol_only_join") is False
            and context.get("retrospective_join") is False
        )
        if lane_authorized and str(row.get("generation_id") or "") in {"", source_generation}:
            row["generation_id"] = source_generation
            row["_canonical_lane"] = lane
            row["_canonical_lane_generation_id"] = source_generation
            row["_canonical_lane_opportunity_id"] = opportunity_id
        blockers = context.get("reason_codes") or context.get("failures")
        _set_blockers(row, blockers)
        _flag_from_text(row, context.get("plan_status"), blockers)

    for plan in _as_list(ready_pending_positions):
        if not isinstance(plan, dict):
            continue
        symbol = _symbol(plan.get("symbol"))
        opportunity_id = plan.get("opportunity_id")
        if not symbol:
            continue
        row = _ensure(rows, symbol, opportunity_id, suffix=":READY")
        _mark_source(row, "CURRENT_CANONICAL_READY", "CURRENT_READY_PENDING")
        row["canonical_ready"] = str(plan.get("position_state") or "").upper() == "READY"
        row["current_plan_available"] = True
        row["generation_id"] = plan.get("generation_id") or row.get("generation_id")
        row["generation_instance_id"] = (
            plan.get("generation_instance_id") or row.get("generation_instance_id")
        )
        row["plan_status"] = "CANONICAL_READY" if row["canonical_ready"] else row.get("plan_status")

    for evidence in _as_list(early_evidence_candidates):
        if not isinstance(evidence, dict):
            continue
        symbol = _symbol(evidence.get("symbol"))
        opportunity_id = evidence.get("current_opportunity_id")
        if not symbol:
            continue
        row = _ensure(rows, symbol, opportunity_id, suffix=":EARLY")
        _mark_source(row, "EARLY_EVIDENCE", "EARLY_EVIDENCE_MUST_REVIEW", evidence.get("freshness_state"))
        for source in _as_list(evidence.get("external_sources")):
            if source:
                _mark_source(row, str(source).upper())
        row["generation_id"] = evidence.get("current_generation_id") or row.get("generation_id")
        row["generation_instance_id"] = (
            evidence.get("current_generation_instance_id") or row.get("generation_instance_id")
        )
        row["current_plan_available"] = (
            bool(evidence.get("current_plan_available")) or row.get("current_plan_available")
        )
        row["canonical_ready"] = bool(evidence.get("current_ready")) or row.get("canonical_ready")
        row["plan_status"] = evidence.get("current_bs_status") or row.get("plan_status")
        _set_blockers(row, evidence.get("current_blockers") or evidence.get("current_blocker"))
        internal = _as_dict(evidence.get("internal_current_state"))
        row["extension_flag"] = internal.get("extension_flag") or row.get("extension_flag")
        state = internal.get("activity_state") or internal.get("sonar_state")
        peak_state = evidence.get("internal_peak_state")
        if state or peak_state:
            row["fast_strength_state"] = peak_state or state
        freshness = str(evidence.get("freshness_state") or "").upper()
        external = _as_dict(evidence.get("external_current_state"))
        exact_early_identity = bool(
            opportunity_id
            and str(row.get("opportunity_id") or "") == str(opportunity_id)
            and evidence.get("current_bs_present") is True
            and evidence.get("current_bs_joined") is True
            and str(evidence.get("join_relation") or "") in {
                "JOINED_CURRENT_OPPORTUNITY",
                "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE",
            }
        )
        row["sonar_context"] = {
            "status": (
                "STALE_EXACT_CURRENT_OPPORTUNITY_EVIDENCE"
                if exact_early_identity and freshness == "STALE"
                else "EXACT_CURRENT_OPPORTUNITY_EVIDENCE"
                if exact_early_identity
                else "UNVERIFIED_OR_SYMBOL_ONLY_EVIDENCE"
            ),
            "freshness": freshness or "UNAVAILABLE",
            "opportunity_id": opportunity_id if exact_early_identity else None,
            "generation_binding_status": evidence.get("generation_binding_status"),
            "internal": {
                "state": state,
                "activity_state": internal.get("activity_state"),
                "sonar_state": internal.get("sonar_state"),
                "micro_state": internal.get("micro_state"),
                "attention_score": internal.get("attention_score"),
                "detected_now": evidence.get("internal_detected_now"),
                "first_seen_at": evidence.get("internal_first_seen_at"),
                "bridge_first_seen_at": evidence.get("internal_bridge_first_seen_at"),
                "peak_state": peak_state,
                "peak_at": evidence.get("internal_peak_at"),
            },
            "external": {
                "sources": list(evidence.get("external_sources") or []),
                "state": dict(external),
                "event_count": evidence.get("external_event_count"),
                "event_types": list(evidence.get("external_event_types") or []),
                "first_seen_at": evidence.get("external_first_seen_at"),
                "last_seen_at": evidence.get("external_last_seen_at"),
                "persistent": _as_dict(evidence.get("external_persistence")).get("persistent"),
            },
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_authority": False,
        }
        if freshness == "STALE":
            row["_flags"]["stale"] = True
        _flag_from_text(
            row,
            evidence.get("current_bs_status"),
            row.get("current_blockers"),
            state,
            peak_state,
            row.get("extension_flag"),
        )

    current_ids = {
        str(row.get("opportunity_id"))
        for row in rows.values()
        if row.get("opportunity_id")
    }
    recent_signal_history = defaultdict(list)
    for signal in _as_list(signal_history):
        if not isinstance(signal, dict):
            continue
        decision_at = _utc(signal.get("decision_at") or signal.get("created_at"))
        if decision_at is None or (now - decision_at).total_seconds() > recent_ready_seconds:
            continue
        symbol = _symbol(signal.get("symbol"))
        opportunity_id = signal.get("opportunity_id")
        if not symbol:
            continue
        recent_signal_history[symbol].append(signal)
        same_current = opportunity_id and str(opportunity_id) in current_ids
        row = _ensure(
            rows,
            symbol,
            opportunity_id if same_current else None,
            suffix=":RECENT_READY_HISTORY",
        )
        _mark_source(row, "RECENT_CANONICAL_READY", (
            "RECENT_READY_SAME_OPPORTUNITY" if same_current else "RECENT_READY_HISTORY"
        ), signal.get("decision_at"))
        if same_current:
            row["generation_id"] = signal.get("generation_id") or row.get("generation_id")
        else:
            row["_flags"]["history_only"] = True

    movers = _as_dict(market_movers)
    mover_freshness = movers.get("captured_at_utc") or movers.get("evaluated_at")
    symbol_rows = defaultdict(list)
    for row in rows.values():
        symbol_rows[row["symbol"]].append(row)
    for mover in _as_list(movers.get("gainers")):
        if not isinstance(mover, dict):
            continue
        symbol = _symbol(mover.get("symbol"))
        if not symbol:
            continue
        exact_current = [r for r in symbol_rows.get(symbol, []) if r.get("opportunity_id")]
        if len(exact_current) == 1:
            row = exact_current[0]
        else:
            row = _ensure(rows, symbol, None, suffix=":MARKET_MOVER")
            if len(exact_current) > 1:
                row["identity_quality"] = "AMBIGUOUS_SYMBOL_MULTIPLE_CURRENT_OPPORTUNITIES"
        _mark_source(row, "MARKET_MOVER", "MARKET_WIDE_GAINER", mover_freshness)
        row["market_rank"] = mover.get("rank") or mover.get("market_rank")
        _flag_from_text(row, mover.get("stage"), mover.get("extension_flag"))

    market_context_index = _unique_contexts(
        market_context_state, "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
    )
    structure_context_index = _unique_contexts(
        structure_state, "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
    )
    generation_context_index = _unique_contexts(
        generation_state, "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
    )
    qualification_context_index = _unique_contexts(
        final_qualification_state, "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
    )
    conditional_timeframe_packets = _as_dict(
        _as_dict(final_qualification_state).get("conditional_timeframe_observations")
    )

    # P3 read-only exact plan identity projection. A PAPER READY is NOT enough
    # by itself: cross-verify its immutable signal/plan identity against the
    # current authoritative BS context and a current Unified opportunity.
    # Never backfill an identity from a symbol-only or historical/early row.
    ready_by_symbol = defaultdict(list)
    for ready in _as_list(ready_pending_positions):
        if isinstance(ready, dict) and str(ready.get("position_state") or "").upper() == "READY":
            ready_by_symbol[_symbol(ready.get("symbol"))].append(ready)

    rendered = []
    for row in rows.values():
        if not row["source_membership"]:
            continue
        disposition, reason = _final_disposition(row)
        lane_verified = bool(
            row.get("_canonical_lane") in {"FAST", "MEDIUM", "SWING"}
            and row.get("_canonical_lane_opportunity_id")
            and str(row.get("_canonical_lane_opportunity_id")) == str(row.get("opportunity_id"))
            and row.get("_canonical_lane_generation_id")
            and str(row.get("_canonical_lane_generation_id")) == str(row.get("generation_id"))
        )
        if disposition not in DISPOSITIONS:
            raise ValueError(f"INVALID_RECONCILIATION_DISPOSITION:{disposition}")
        context = contexts.get(str(row.get("opportunity_id") or "")) or {}
        ready_matches = ready_by_symbol.get(row["symbol"], [])
        ready = ready_matches[0] if len(ready_matches) == 1 else {}
        exact_ready_identity = bool(
            lane_verified
            and context_identity_counts.get(str(row.get("opportunity_id") or ""), 0) == 1
            and context.get("plan_status") == "CANONICAL_READY"
            and context.get("canonical_ready") is True
            and context.get("authority_mode") == "CANONICAL_ACTIVE"
            and context.get("decision_authority") == "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
            and context.get("shadow_only") is False
            and context.get("symbol_only_join") is False
            and context.get("retrospective_join") is False
            and str(row.get("opportunity_id") or "") in active_opportunity_ids
            and row.get("canonical_ready") is True
            and row.get("current_plan_available") is True
            and ready.get("opportunity_id") and ready.get("generation_id")
            and ready.get("signal_id") and ready.get("plan_hash")
            and str(ready.get("opportunity_id")) == str(row.get("opportunity_id"))
            and str(ready.get("generation_id")) == str(row.get("generation_id"))
            and str(context.get("generation_id")) == str(ready.get("generation_id"))
            and str(context.get("signal_id") or "") == str(ready.get("signal_id"))
            and str(context.get("plan_hash") or "") == str(ready.get("plan_hash"))
        )
        # Do not assert a live READY plan from an unverified discovery hint.
        operational_explanation = _operational_explanation(
            row, disposition, exact_ready_identity=exact_ready_identity)
        native_watch = watch_index.get(
            (row["symbol"],str(row.get("opportunity_id") or ""),row.get("episode_index"))
        )
        if (native_watch is not None and row.get("generation_id") not in
                (None,native_watch.get("generation_id"))):
            native_watch = None
        row_stage_history = history_index.get(
            (row["symbol"], str(row.get("opportunity_id") or ""), row.get("episode_index")),
            [],
        )
        latest_signed_stage = row_stage_history[-1] if row_stage_history else None
        current_stage = (
            latest_signed_stage
            if (
                stage_current_enabled
                and latest_signed_stage is not None
                and latest_signed_stage.get("current_lifecycle_eligible") is True
            )
            else None
        )
        stale_stage = (
            latest_signed_stage
            if (
                stage_current_enabled
                and latest_signed_stage is not None
                and latest_signed_stage.get("current_lifecycle_eligible") is False
            )
            else None
        )
        current_structure = _current_structure_projection(
            row, market_context_index, structure_context_index
        )
        current_qualification = _current_qualification_projection(
            row, market_context_index, generation_context_index, qualification_context_index
        )
        observed_timeframes = {}
        for tf, packet_name in (("1w", "swing_1w"), ("1m", "fast_1m")):
            observed_tf = _project_conditional_tf(
                timeframe=tf,
                packet=_as_dict(conditional_timeframe_packets.get(packet_name)),
                row=row,
                current_qualification=current_qualification,
                current_structure=current_structure,
                evaluated_at=now,
            )
            if observed_tf:
                observed_timeframes[tf] = observed_tf
        if observed_timeframes:
            current_structure = dict(current_structure)
            current_structure["timeframes"] = dict(current_structure.get("timeframes") or {})
            current_structure["timeframes"].update(observed_timeframes)
            current_structure["conditional_timeframes_observation_only"] = sorted(observed_timeframes)
        rendered.append({
            "symbol": row["symbol"],
            "opportunity_id": row.get("opportunity_id"),
            # Original Unified BS same-episode identity; source-only metadata,
            # never a new join or signal/READY assertion.
            "episode_index": row.get("episode_index"),
            "generation_id": row.get("generation_id"),
            "generation_instance_id": row.get("generation_instance_id"),
            "signal_id": ready.get("signal_id") if exact_ready_identity else None,
            "plan_hash": ready.get("plan_hash") if exact_ready_identity else None,
            "current_ready_identity_source": "EXACT_ACTIVE_BS_AND_PAPER_READY" if exact_ready_identity else None,
            "canonical_lane": row.get("_canonical_lane") if lane_verified else None,
            "canonical_lane_source": "CURRENT_BS_EXACT_GENERATION" if lane_verified else None,
            "first_seen_at": row.get("first_seen_at"),
            "first_seen_scope": row.get("first_seen_scope"),
            "source_first_seen": dict(row.get("source_first_seen") or {}),
            "sonar_context": dict(row.get("sonar_context") or {}),
            # Current Stage is event-sourced only from the latest signed M11
            # receipt bound to this exact active Opportunity + episode. It is
            # never inferred from returns, Market Mover or discovery rank.
            "movement_stage_current": current_stage.get("stage") if current_stage else None,
            "movement_stage_previous": current_stage.get("previous_stage") if current_stage else None,
            "movement_stage_as_of": current_stage.get("observed_at") if current_stage else None,
            "movement_stage_source_close_time": current_stage.get("source_close_time") if current_stage else None,
            "movement_stage_status": (
                "EXACT_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11"
                if current_stage else
                "STALE_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11"
                if stale_stage else
                "UNAVAILABLE_NO_SIGNED_M11_STAGE_CURRENT_EPISODE"
                if stage_current_enabled and row.get("opportunity_id") else
                "UNAVAILABLE_NO_CURRENT_OPPORTUNITY"
                if stage_current_enabled else
                "UNAVAILABLE_SOURCE_NOT_PUBLISHED"
            ),
            "movement_stage_reason": (
                None
                if current_stage else
                stale_stage.get("current_lifecycle_reason")
                if stale_stage else
                "NO_SIGNED_STAGE_RECEIPT_FOR_CURRENT_OPPORTUNITY_EPISODE"
                if stage_current_enabled and row.get("opportunity_id") else
                "NO_CURRENT_OPPORTUNITY_ID"
                if stage_current_enabled else
                "M11_STAGE_SOURCE_NOT_CURRENT_PASS"
            ),
            "movement_stage_source_evaluated_at": stage_source_evaluated_at if current_stage else None,
            "movement_stage_latest_signed_at": (
                latest_signed_stage.get("observed_at") if latest_signed_stage else None
            ),
            "movement_stage_latest_signed_status": (
                latest_signed_stage.get("current_lifecycle_status")
                if latest_signed_stage else None
            ),
            "movement_stage_history": row_stage_history[-6:],
            "movement_stage_history_scope": (
                "SIGNED_M11_STAGE_LIFECYCLE"
                if stage_current_enabled else
                "SIGNED_UNIFIED_BS_WATCH_HISTORY_ONLY"
            ),
            "current_structure": current_structure,
            "current_qualification": current_qualification,
            "history_timeline": (
                [
                    {
                        "kind": "STAGE",
                        "historical_only": True,
                        "opportunity_id": row.get("opportunity_id"),
                        "episode_index": row.get("episode_index"),
                        "observed_at": event.get("observed_at"),
                        "label": event.get("stage"),
                        "previous": event.get("previous_stage"),
                    }
                    for event in row_stage_history[-4:]
                ]
                + [
                    {
                        "kind": "CANONICAL_READY_HISTORY",
                        "historical_only": True,
                        "opportunity_id": event.get("opportunity_id"),
                        "generation_id": event.get("generation_id"),
                        "observed_at": event.get("decision_at") or event.get("created_at"),
                        "label": "CANONICAL_READY",
                        "same_current_opportunity": bool(
                            event.get("opportunity_id")
                            and str(event.get("opportunity_id"))
                                == str(row.get("opportunity_id") or "")
                        ),
                    }
                    for event in recent_signal_history.get(row["symbol"], [])[-4:]
                ]
            )[-8:],
            "lifecycle_freshness": {
                "status": (
                    "HISTORY_ONLY"
                    if row["_flags"]["history_only"]
                    else "CURRENT_RECONCILIATION_SNAPSHOT"
                    if row.get("opportunity_id")
                    else "SYMBOL_ONLY_OBSERVATION"
                ),
                "reconciliation_as_of": now.isoformat().replace("+00:00", "Z"),
                "structure_as_of": current_structure.get("market_data_as_of"),
                "qualification_as_of": current_qualification.get("evaluated_at"),
                "source_freshness": dict(row.get("source_freshness") or {}),
            },
            "patterns": [],
            "patterns_status": "UNAVAILABLE_SOURCE_NOT_PUBLISHED",
            "native_pattern_lane_watch": native_watch,
            "native_watch_status": ("EXACT_CURRENT_OWNER_WATCH_ONLY"
                                    if native_watch else "UNAVAILABLE_SOURCE_NOT_PUBLISHED"),
            "source_membership": sorted(row["source_membership"]),
            "protected_reason": sorted(row["protected_reason"]),
            "current_disposition": disposition,
            "disposition_reason": reason,
            "operational_explanation": operational_explanation,
            "included_in_primary_4": None,
            "exclusion_reason": "PRIMARY4_SELECTOR_NOT_ACTIVE_K1",
            "primary4_selection_state": "NOT_EVALUATED_K1",
            "source_freshness": dict(row.get("source_freshness") or {}),
            "current_blocker": row.get("current_blocker"),
            "current_blockers": list(row.get("current_blockers") or []),
            "plan_status": row.get("plan_status"),
            "canonical_ready": bool(row.get("canonical_ready")),
            "current_plan_available": bool(row.get("current_plan_available")),
            "fast_strength_state": row.get("fast_strength_state"),
            "extension_flag": row.get("extension_flag"),
            "pure_bs_rank": row.get("pure_bs_rank"),
            "pure_bs_current_move_pct": row.get("pure_bs_current_move_pct"),
            "pure_bs_peak_move_pct": row.get("pure_bs_peak_move_pct"),
            "pure_bs_move_as_of": row.get("pure_bs_move_as_of"),
            "fresh_rotation_rank": row.get("fresh_rotation_rank"),
            "market_rank": row.get("market_rank"),
            "identity_quality": row.get("identity_quality"),
            "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        })

    # Optional market RS is correlated only to an exact original BS source
    # snapshot and opportunity; that producer has no Generation/episode.
    # These values are never accepted as canonical-ready or trade ranking.
    observational_rs = verified_opportunity_market_rs(
        market_state=market_context_state,
        opportunity_state=opportunity_source_state,
        evaluated_at=market_context_as_of or now.isoformat(),
        current_rows=rendered,
    )

    # Display-only MTF annotation from the already verified exact-opportunity
    # P2-A market snapshot. Missing data stays explicit UNAVAILABLE; never
    # graft a symbol-only Market Mover or a historical Native WATCH packet.
    for row in rendered:
        projection = observational_rs.get(str(row.get('opportunity_id') or ''))
        row['mtf_presentation'] = _mtf_presentation(projection)
        if isinstance(projection, dict):
            row['relative_strength_vs_btc'] = {
                'status': 'EXACT_OPPORTUNITY_OBSERVATIONAL',
                'source': projection.get('source'),
                'opportunity_id': projection.get('opportunity_id'),
                'market_context_id': projection.get('market_context_id'),
                'observed_at': projection.get('observed_at'),
                'coin_closed_bar_cutoff_at': projection.get('coin_closed_bar_cutoff_at'),
                'rs_1h_pp': projection.get('rs_vs_btc_1h_pp'),
                'rs_4h_pp': projection.get('rs_vs_btc_4h_pp'),
                'rs_24h_pp': projection.get('rs_vs_btc_24h_pp'),
                'rs_slope_1h_pp': projection.get('forward_rs_slope_1h_pp'),
                'generation_bound': False,
                'episode_bound': False,
                'ready_authority': False,
                'decision_authority': 'NONE',
                'execution_effect': 'NONE',
            }
        else:
            row['relative_strength_vs_btc'] = {
                'status': 'UNAVAILABLE',
                'reason': 'EXACT_OPPORTUNITY_MARKET_CONTEXT_RS_UNAVAILABLE',
                'ready_authority': False,
                'decision_authority': 'NONE',
                'execution_effect': 'NONE',
            }

    observational_flow_liquidity = verified_source_flow_liquidity(
        final_state=final_qualification_state,
        market_state=market_context_state,
        evaluated_at=market_context_as_of or now.isoformat(),
        verified_rs=observational_rs,
    )

    observational_p6_entry_context = verified_source_p6_entry_context(
        final_state=final_qualification_state,
        market_state=market_context_state,
        evaluated_at=market_context_as_of or now.isoformat(),
        verified_rs=observational_rs,
        current_rows=rendered,
    )

    observational_p7_rr_room = verified_p7_rr_room_proxy(
        target_state=target_exit_state,
        p6_state=final_qualification_state,
        evaluated_at=market_context_as_of or now.isoformat(),
        original_p6_entry=observational_p6_entry_context,
    )

    p6_previous_cycle_pending = verified_p6_previous_cycle_pending(
        final_state=final_qualification_state,
        market_state=market_context_state,
        evaluated_at=market_context_as_of or now.isoformat(),
        verified_rs=observational_rs,
    )

    primary4_result = None
    if enable_primary4:
        primary4_result = _apply_primary4_selection(rendered, target_slots=4)

    disposition_counts = Counter(row["current_disposition"] for row in rendered)
    source_counts = Counter(
        source
        for row in rendered
        for source in row.get("source_membership", [])
    )
    rendered.sort(key=lambda row: (
        {
            "PRIORITY_NOW": 0,
            "REENTRY_WATCH": 1,
            "NEAR_ENTRY": 2,
            "WATCH_BUILDING": 3,
            "CAPTURED_BUT_EXTENDED": 4,
            "CURRENTLY_INVALID": 5,
            "STALE_OR_SUPERSEDED": 6,
            "HISTORY_ONLY": 7,
        }[row["current_disposition"]],
        row["symbol"],
        str(row.get("opportunity_id") or ""),
    ))

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "rows": rendered,
        "historical_stage_events": _as_list(stage_history)[-32:],
        "historical_stage_authority": "WATCH_HISTORY_ONLY_NOT_CURRENT_STAGE_OR_READY",
        "native_watch_authority": "EXACT_CURRENT_BS_WATCH_ONLY_NOT_READY",
        "native_watch_observations": sum(bool(x["native_pattern_lane_watch"]) for x in rendered),
        "native_watch_forward_quality_coverage": _native_watch_forward_quality_coverage(rendered),
        "counts": {
            "protected_candidate_count": len(rendered),
            "by_disposition": dict(sorted(disposition_counts.items())),
            "by_source": dict(sorted(source_counts.items())),
            "primary4_selected_count": (
                len(primary4_result["selected"]) if primary4_result else 0
            ),
        },
        "comparative_selection": compare_current_candidates(
            rendered, evaluated_at=now.isoformat().replace("+00:00", "Z"),
            primary4_selection=primary4_result,
            observational_market_rs=observational_rs,
            observational_flow_liquidity=observational_flow_liquidity,
            observational_p6_entry_context=observational_p6_entry_context,
            observational_p7_rr_room=observational_p7_rr_room,
            p6_previous_cycle_pending=p6_previous_cycle_pending,
        ),
        "selection": (
            {
                "phase": "M37_PRIMARY4_TRADEABILITY_V1",
                "primary4_active": True,
                "target_slots": 4,
                "selected_count": len(primary4_result["selected"]),
                "eligible_count": primary4_result["eligible_count"],
                "empty_slot_count": 4 - len(primary4_result["selected"]),
                "omitted_without_reason_count": primary4_result["omitted_without_reason_count"],
                "slots": primary4_result["slots"],
                "selection_method": "EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE",
                "padding_weak_candidates": False,
                "omission_guard_active": True,
            }
            if primary4_result
            else {
                "phase": "K1_READ_MODEL_ONLY",
                "primary4_active": False,
                "target_slots": 4,
                "padding_weak_candidates": False,
            }
        ),
        "safety": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    }
