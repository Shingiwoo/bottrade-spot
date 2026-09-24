from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1"
SCHEMA_VERSION = "1.0.1"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

PHASE_ORDER = ("P5", "P6", "P7", "P8")

SUCCESS_STATUS = {
    "P5": {"ENTRYABLE_RESEARCH_CANDIDATE"},
    "P6": {"QUALIFIED_RESEARCH_CANDIDATE"},
    "P7": {"TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"},
    "P8": {"CANONICAL_READY"},
}

PROPAGATION_CODES = {
    "PHASE5_NOT_ENTRYABLE",
    "PHASE6_NOT_QUALIFIED",
    "PHASE7_NOT_COMPLETE",
}

# Research-class blockers remain hard blockers for Canonical READY, but the
# opportunity may continue to be observed/requalified in the research lane.
RESEARCH_RULES: dict[str, dict[str, str]] = {
    "GEOMETRY_NOT_ENTRYABLE": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Geometri entry belum layak",
    },
    "STRUCTURAL_RETEST_REQUIRED": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Menunggu structural retest",
    },
    "FRESH_5M_REQUALIFICATION_REQUIRED": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Menunggu requalification 5M baru",
    },
    "FRESH_15M_REBASE_REQUIRED": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Menunggu rebase 15M baru",
    },
    "THESIS_15M_INVALIDATED": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Thesis struktur 15M terinvalidasi",
    },
    "THESIS_NOT_ALIVE": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Thesis belum hidup kembali",
    },
    "PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY": {
        "origin_phase": "P5",
        "continuation": "CONTINUE",
        "label_id": "Generasi lama tidak boleh diaktifkan retroaktif",
    },
    "PHASE3_GEOMETRY_INCOMPLETE": {
        "origin_phase": "P3",
        "continuation": "CONTINUE",
        "label_id": "Geometri Phase 3 belum lengkap",
    },
    "PHASE3_RETEST_REQUIRED": {
        "origin_phase": "P3",
        "continuation": "CONTINUE",
        "label_id": "Phase 3 membutuhkan retest",
    },
    "MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP": {
        "origin_phase": "P3",
        "continuation": "CONTINUE",
        "label_id": "Micro invalidation belum layak menjadi stop final",
    },
    "PHASE3_ENTRY_GEOMETRY_NOT_ACCEPTED": {
        "origin_phase": "P3",
        "continuation": "CONTINUE",
        "label_id": "Geometri entry Phase 3 belum diterima",
    },
    "ANTI_CHASE_REBASE_REQUIRED": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Anti-chase membutuhkan rebase baru",
    },
    "FROZEN_ANCHOR_NOT_BELOW_ENTRY": {
        "origin_phase": "P4",
        "continuation": "CONTINUE",
        "label_id": "Anchor beku belum valid terhadap entry",
    },
    "PRE_PHASE6_CANDIDATE_NO_RETROACTIVE_QUALIFICATION": {
        "origin_phase": "P6",
        "continuation": "CONTINUE",
        "label_id": "Kandidat lama tidak di-qualify retroaktif",
    },
    "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE": {
        "origin_phase": "P6",
        "continuation": "CONTINUE",
        "label_id": "Lane canonical belum punya owner reviewable; menunggu requalification",
    },
    "PRE_PHASE7_QUALIFICATION_NO_RETROACTIVE_TARGET_PLAN": {
        "origin_phase": "P7",
        "continuation": "CONTINUE",
        "label_id": "Qualification lama tidak dibuatkan target retroaktif",
    },
    "TICK_NORMALIZATION_VIOLATED_MINIMUM_TP1": {
        "origin_phase": "P7",
        "continuation": "CONTINUE",
        "label_id": "Normalisasi tick belum memenuhi minimum TP1",
    },
    "PRE_PHASE8_COMPLETE_PLAN_NO_RETROACTIVE_CANONICALIZATION": {
        "origin_phase": "P8",
        "continuation": "CONTINUE",
        "label_id": "Plan lama tidak dicanonicalize retroaktif",
    },
}

# Hard blockers require integrity, safety, or exchange-executability repair.
HARD_RULES: dict[str, dict[str, str]] = {
    "UPSTREAM_INTEGRITY_WAIT": {
        "origin_phase": "P4",
        "continuation": "FIX_REQUIRED",
        "label_id": "Integritas upstream belum valid",
    },
    "ACTIVE_GENERATION_MISSING": {
        "origin_phase": "P4",
        "continuation": "FIX_REQUIRED",
        "label_id": "Generasi aktif hilang",
    },
    "GENERATION_START_TIME_INVALID": {
        "origin_phase": "P4",
        "continuation": "FIX_REQUIRED",
        "label_id": "Waktu mulai generasi tidak valid",
    },
    "FROZEN_GENERATION_GEOMETRY_MISSING": {
        "origin_phase": "P4",
        "continuation": "FIX_REQUIRED",
        "label_id": "Geometri generasi beku hilang",
    },
    "GENERATION_START_TIME_MISSING": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Waktu mulai generasi hilang",
    },
    "MARKET_CONTEXT_MISSING": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Market context hilang",
    },
    "MARKET_CONTEXT_ID_MISMATCH": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Identity market context tidak cocok",
    },
    "MARKET_CONTEXT_INCOMPLETE_OR_NONCAUSAL": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Market context belum lengkap/causal",
    },
    "CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Lane evidence gagal verifikasi integritas",
    },
    "CANONICAL_LANE_MISSING_OR_INVALID": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Nilai Lane canonical hilang atau invalid",
    },
    "GENERATION_RISK_INVALID": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Risk generasi tidak valid",
    },
    "ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Symbol sudah dimiliki plan canonical aktif",
    },
    "LIQUIDITY_SNAPSHOT_MISSING": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Snapshot likuiditas hilang",
    },
    "SPOT_SYMBOL_NOT_TRADING": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Symbol Spot tidak berstatus TRADING",
    },
    "BEST_BID_ASK_INVALID": {
        "origin_phase": "P6",
        "continuation": "FIX_REQUIRED",
        "label_id": "Best bid/ask tidak valid",
    },
    "PHASE6_EVALUATED_AT_MISSING": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Timestamp qualification hilang",
    },
    "ENTRY_OR_STRUCTURAL_INVALIDATION_INVALID": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Entry atau structural invalidation tidak valid",
    },
    "RISK_GEOMETRY_MISMATCH": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Geometri risk tidak konsisten",
    },
    "PRICE_FILTER_TICK_SIZE_MISSING": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Metadata Binance PRICE_FILTER/tickSize hilang",
    },
    "TP1_TICK_NORMALIZATION_FAILED": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Normalisasi tick TP1 gagal",
    },
    "EXIT_ALLOCATION_SUM_INVALID": {
        "origin_phase": "P7",
        "continuation": "FIX_REQUIRED",
        "label_id": "Jumlah alokasi exit tidak valid",
    },
    "EXACT_PHASE6_QUALIFICATION_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Exact Phase 6 qualification hilang",
    },
    "QUALIFICATION_ID_MISMATCH": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Identity qualification tidak cocok",
    },
    "EXACT_OPPORTUNITY_PROVENANCE_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Exact opportunity provenance hilang",
    },
    "OPPORTUNITY_SYMBOL_MISMATCH": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Symbol opportunity tidak cocok",
    },
    "OPPORTUNITY_SIDE_MISMATCH": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Side opportunity tidak cocok",
    },
    "EXACT_MARKET_CONTEXT_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Exact market context hilang",
    },
    "MARKET_CONTEXT_NOT_CAUSAL_COMPLETE": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Market context tidak causal-complete",
    },
    "TARGET_OR_EXIT_PLAN_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Target/exit plan hilang",
    },
    "ENTRY_INVALIDATION_GEOMETRY_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Geometri entry/invalidation hilang",
    },
    "ENTRY_INVALIDATION_GEOMETRY_MISMATCH": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Geometri entry/invalidation tidak cocok",
    },
    "ENTRY_INVALIDATION_GEOMETRY_INVALID": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Geometri entry/invalidation tidak valid",
    },
    "TARGET_LADDER_EMPTY": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Target ladder kosong",
    },
    "TARGET_LADDER_NOT_STRICTLY_ASCENDING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Target ladder tidak strictly ascending",
    },
    "TARGET_LEVEL_SEQUENCE_INVALID": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Urutan target tidak valid",
    },
    "STOP_WIDENING_GUARD_MISSING": {
        "origin_phase": "P8",
        "continuation": "FIX_REQUIRED",
        "label_id": "Stop-widening guard hilang",
    },
}

INFO_RULES: dict[str, dict[str, str]] = {
    "CANONICAL_READY": {
        "origin_phase": "P8",
        "continuation": "NOT_APPLICABLE",
        "label_id": "Plan sudah Canonical READY",
    },
}


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _codes(row: Mapping[str, Any]) -> list[str]:
    raw = row.get("reason_codes")
    if not isinstance(raw, list):
        return []
    return [str(value) for value in raw if value not in (None, "")]


def _status(row: Mapping[str, Any], phase: str) -> str:
    field = {
        "P5": "entry_policy_status",
        "P6": "qualification_status",
        "P7": "target_exit_status",
        "P8": "plan_status",
    }[phase]
    return str(row.get(field) or "")


def _classify(code: str, gate_phase: str) -> dict[str, Any]:
    if code in RESEARCH_RULES:
        rule = RESEARCH_RULES[code]
        return {
            "blocker_class": "RESEARCH",
            "canonical_block": True,
            "research_continuation": rule["continuation"],
            "origin_phase": rule["origin_phase"],
            "label_id": rule["label_id"],
            "taxonomy_known": True,
        }
    if code in HARD_RULES:
        rule = HARD_RULES[code]
        return {
            "blocker_class": "HARD",
            "canonical_block": True,
            "research_continuation": rule["continuation"],
            "origin_phase": rule["origin_phase"],
            "label_id": rule["label_id"],
            "taxonomy_known": True,
        }
    if code in INFO_RULES:
        rule = INFO_RULES[code]
        return {
            "blocker_class": "INFO",
            "canonical_block": False,
            "research_continuation": rule["continuation"],
            "origin_phase": rule["origin_phase"],
            "label_id": rule["label_id"],
            "taxonomy_known": True,
        }
    return {
        "blocker_class": "HARD",
        "canonical_block": True,
        "research_continuation": "FIX_REQUIRED",
        "origin_phase": gate_phase,
        "label_id": "Kode blocker belum terdaftar; fail-closed",
        "taxonomy_known": False,
    }


def classify_opportunity(
    *,
    opportunity_id: str,
    phase4: Mapping[str, Any] | None,
    phase5: Mapping[str, Any],
    phase6: Mapping[str, Any],
    phase7: Mapping[str, Any],
    phase8: Mapping[str, Any],
    evaluated_at: datetime,
) -> dict[str, Any]:
    rows = {"P5": phase5, "P6": phase6, "P7": phase7, "P8": phase8}
    p8_status = _status(phase8, "P8")

    propagation_chain = []
    for phase in PHASE_ORDER:
        row = rows[phase]
        codes = _codes(row)
        propagation_chain.append(
            {
                "phase": phase,
                "status": _status(row, phase),
                "reason_codes": codes,
                "propagation_only": bool(codes) and all(
                    code in PROPAGATION_CODES for code in codes
                ),
            }
        )

    if p8_status == "CANONICAL_READY":
        root_code = "CANONICAL_READY"
        gate_phase = "P8"
    else:
        root_code = ""
        gate_phase = ""
        for phase in PHASE_ORDER:
            status = _status(rows[phase], phase)
            if status in SUCCESS_STATUS[phase]:
                continue
            non_propagation = [
                code for code in _codes(rows[phase])
                if code not in PROPAGATION_CODES
            ]
            if non_propagation:
                root_code = non_propagation[0]
                gate_phase = phase
                break
        if not root_code:
            # A propagation-only chain without a resolvable upstream reason is
            # an integrity failure in explainability, never a bypass.
            for phase in PHASE_ORDER:
                codes = _codes(rows[phase])
                if codes:
                    root_code = codes[0]
                    gate_phase = phase
                    break
        if not root_code:
            root_code = "UNCLASSIFIED_BLOCKER_WITHOUT_REASON"
            gate_phase = "P8"

    classification = _classify(root_code, gate_phase)
    phase4_context = {
        "lifecycle_state": None,
        "generation_alive": None,
        "thesis_alive": None,
        "terminal_reason": None,
    }
    if isinstance(phase4, Mapping):
        terminal = phase4.get("last_terminal_generation")
        phase4_context = {
            "lifecycle_state": phase4.get("lifecycle_state"),
            "generation_alive": phase4.get("generation_alive"),
            "thesis_alive": phase4.get("thesis_alive"),
            "terminal_reason": (
                terminal.get("terminal_reason")
                if isinstance(terminal, Mapping)
                else None
            ),
        }

    canonical_block = bool(classification["canonical_block"])
    if p8_status == "CANONICAL_READY":
        canonical_block = False

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": opportunity_id,
        "symbol": phase8.get("symbol") or phase5.get("symbol"),
        "generation_id": phase8.get("generation_id") or phase5.get("generation_id"),
        "evaluated_at": _iso(evaluated_at),
        "plan_status": p8_status,
        "root_gate_phase": gate_phase,
        "root_origin_phase": classification["origin_phase"],
        "root_code": root_code,
        "root_label_id": classification["label_id"],
        "blocker_class": classification["blocker_class"],
        "canonical_block": canonical_block,
        "research_continuation": classification["research_continuation"],
        "research_observation_allowed": True,
        "taxonomy_known": bool(classification["taxonomy_known"]),
        "propagation_chain": propagation_chain,
        "phase4_context": phase4_context,
        "canonical_gate_bypassed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _index(rows: Any, *, name: str) -> dict[str, Mapping[str, Any]]:
    if not isinstance(rows, list):
        raise ValueError(f"{name}_ROWS_INVALID")
    result: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError(f"{name}_ROW_INVALID")
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError(f"{name}_OPPORTUNITY_ID_MISSING")
        if oid in result:
            raise ValueError(f"{name}_OPPORTUNITY_ID_DUPLICATE")
        result[oid] = row
    return result


def run(
    *,
    phase4_state: Mapping[str, Any],
    phase5_state: Mapping[str, Any],
    phase6_state: Mapping[str, Any],
    phase7_state: Mapping[str, Any],
    phase8_state: Mapping[str, Any],
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    p4 = _index(phase4_state.get("contexts"), name="PHASE4")
    p5 = _index(phase5_state.get("contexts"), name="PHASE5")
    p6 = _index(phase6_state.get("contexts"), name="PHASE6")
    p7 = _index(phase7_state.get("contexts"), name="PHASE7")
    p8 = _index(phase8_state.get("contexts"), name="PHASE8")

    ids = set(p5)
    if set(p6) != ids or set(p7) != ids or set(p8) != ids:
        raise ValueError("PHASE10A_CANONICAL_GATE_ID_PARITY_MISMATCH")
    # Phase 4 is diagnostic context. It must have exact parity as well when the
    # observer runs inside the same Unified BS cycle.
    if set(p4) != ids:
        raise ValueError("PHASE10A_PHASE4_ID_PARITY_MISMATCH")

    contexts = [
        classify_opportunity(
            opportunity_id=oid,
            phase4=p4.get(oid),
            phase5=p5[oid],
            phase6=p6[oid],
            phase7=p7[oid],
            phase8=p8[oid],
            evaluated_at=now,
        )
        for oid in sorted(ids)
    ]

    classes = Counter(row["blocker_class"] for row in contexts)
    reasons = Counter(row["root_code"] for row in contexts)
    phases = Counter(row["root_gate_phase"] for row in contexts)
    continuation = Counter(row["research_continuation"] for row in contexts)
    unknown = sum(not row["taxonomy_known"] for row in contexts)
    ready = sum(row["plan_status"] == "CANONICAL_READY" for row in contexts)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "opportunity_count": len(contexts),
        "canonical_ready_count": ready,
        "canonical_blocked_count": len(contexts) - ready,
        "blocker_class_counts": dict(sorted(classes.items())),
        "root_gate_phase_counts": dict(sorted(phases.items())),
        "root_reason_counts": dict(reasons.most_common()),
        "research_continuation_counts": dict(sorted(continuation.items())),
        "unknown_taxonomy_count": unknown,
        "canonical_gate_bypassed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "contexts": contexts,
    }
