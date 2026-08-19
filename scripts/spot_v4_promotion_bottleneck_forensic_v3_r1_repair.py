from __future__ import annotations

"""Pre-+4 report repair for Promotion Bottleneck Forensic V3 R1."""

from typing import Any, Mapping


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def pre4_lane(lane: Mapping[str, Any], first_4, ts) -> dict[str, Any]:
    out = dict(lane)
    accepted_at = ts(out.get("accepted_at"))
    if first_4 is not None and out.get("acceptance_found") and (accepted_at is None or accepted_at > first_4):
        out.update({
            "acceptance_found": False,
            "accepted_at": None,
            "strategy_ready_executable_shadow": False,
            "generation_rearm_qualified": False,
            "counterfactual_ready": False,
            "trigger_attribution": None,
            "blockers": ["POST_FIRST_4_ACCEPTANCE_EXCLUDED_R1"],
            "ordered_tp1_replay": None,
        })
    return out


def component_fail(generations: list[Mapping[str, Any]], component: str) -> int:
    return sum(
        amap(amap(amap(row.get("current")).get("trigger_attribution")).get(component)).get("pass") is False
        for row in generations
    )


def pure_trigger(generations: list[Mapping[str, Any]]) -> int:
    return sum(
        set(alist(amap(row.get("current")).get("blockers"))) == {"TRIGGER_CONFIRMATION_REQUIRED"}
        for row in generations
    )


def repair_report(raw, *, base, episode, model: str, schema_version: str, integrity_version: str):
    repaired_symbols = []
    for source in alist(raw.get("symbols")):
        if not isinstance(source, Mapping):
            continue
        row = dict(source)
        symbol = str(row.get("symbol") or "")
        if row.get("error"):
            repaired_symbols.append(row)
            continue
        first_4 = episode.ts(row.get("first_4pct_at"))
        pre4 = []
        for generation in alist(row.get("generations")):
            if not isinstance(generation, Mapping):
                continue
            trigger_at = episode.ts(generation.get("original_trigger_at"))
            if first_4 is not None and (trigger_at is None or trigger_at > first_4):
                continue
            fixed = dict(generation)
            fixed["current"] = pre4_lane(amap(generation.get("current")), first_4, episode.ts)
            fixed["dynamic_hl"] = pre4_lane(amap(generation.get("dynamic_hl")), first_4, episode.ts)
            fixed["before_or_at_first_4pct"] = base.candidate_before_first_4(trigger_at, first_4)
            pre4.append(fixed)

        current_accepts = [g for g in pre4 if amap(g.get("current")).get("acceptance_found")]
        dynamic_accepts = [g for g in pre4 if amap(g.get("dynamic_hl")).get("acceptance_found")]
        rescued = [g for g in pre4 if not amap(g.get("current")).get("acceptance_found") and amap(g.get("dynamic_hl")).get("acceptance_found")]
        current_ready = [g for g in pre4 if amap(g.get("current")).get("counterfactual_ready")]
        dynamic_ready = [g for g in pre4 if amap(g.get("dynamic_hl")).get("counterfactual_ready")]

        frozen = episode.FROZEN.get(symbol)
        expected = int(frozen["pre4_generations"]) if frozen else None
        selection = amap(row.get("selection"))
        method = str(selection.get("method") or "")
        identity_ok = None
        identity_source = None
        if frozen:
            if method in {"EXPLICIT_OBSERVATION_ID", "FROZEN_PRIMARY_OBSERVATION_ID"}:
                identity_ok = bool(selection.get("identity_match"))
                identity_source = method
            else:
                delta = episode.fnum(selection.get("delta"))
                tolerance = episode.fnum(selection.get("tolerance"))
                identity_ok = bool(
                    selection.get("identity_match")
                    and delta is not None
                    and tolerance is not None
                    and delta <= tolerance + 1e-12
                )
                identity_source = "HISTORICAL_OUTCOME_FINGERPRINT"
        generation_ok = (len(pre4) == expected) if expected is not None else None
        integrity = bool(
            row.get("episode_fields_from_single_observation")
            and row.get("observation_id")
            and (symbol not in episode.PRIMARY or (first_4 is not None and identity_ok is True and generation_ok is True))
        )
        row.update({
            "cohort_integrity": {
                "version": integrity_version,
                "coherent_single_observation": bool(row.get("episode_fields_from_single_observation")),
                "first_4pct_present": first_4 is not None,
                "expected_generation_before_4": expected,
                "actual_generation_before_4": len(pre4),
                "generation_count_match": generation_ok,
                "identity_match": identity_ok,
                "identity_source": identity_source,
                "passed": integrity,
            },
            "generation_before_4_count": len(pre4),
            "current_acceptance_before_4_count": len(current_accepts),
            "dynamic_hl_acceptance_before_4_count": len(dynamic_accepts),
            "dynamic_hl_acceptance_rescue_before_4_count": len(rescued),
            "current_ready_before_4_count": len(current_ready),
            "dynamic_hl_ready_before_4_count": len(dynamic_ready),
            "pure_trigger_generation_before_4_count": pure_trigger(pre4),
            "volume_fail_before_4_count": component_fail(pre4, "volume_accel"),
            "chase_fail_before_4_count": component_fail(pre4, "chase"),
            "hl_fail_before_4_count": component_fail(pre4, "higher_low"),
            "current_trigger_attribution_before_4": base._component_counts(pre4, "current"),
            "dynamic_hl_trigger_attribution_before_4": base._component_counts(pre4, "dynamic_hl"),
            "generations": pre4,
        })
        repaired_symbols.append(row)

    by_symbol = {str(row.get("symbol") or ""): row for row in repaired_symbols}
    integrity_pass = all(
        bool(amap(amap(by_symbol.get(symbol)).get("cohort_integrity")).get("passed"))
        for symbol in episode.PRIMARY
    )
    tut = amap(by_symbol.get("TUTUSDT"))
    return {
        "model": model,
        "schema_version": schema_version,
        "read_only": True,
        "execution_effect": "NONE",
        "production_gate_change": "NO",
        "threshold_change": "NO",
        "cohort_reset": "NO",
        "methodology": {
            "base_model": raw.get("model"),
            "episode_integrity_version": integrity_version,
            "episode_fields_from_one_observation_id": True,
            "exact_observation_id_preferred": True,
            "historical_outcome_fingerprint_identity_only": True,
            "causal_scope": "TRIGGER_AND_EARLIEST_ACCEPTANCE_AT_OR_BEFORE_FIRST_4PCT",
            "h1_h2_logic_changed": False,
            "room_minimum_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
        },
        "scope": {"primary": list(episode.PRIMARY), "controls": list(episode.CONTROLS), "frozen": episode.FROZEN},
        "summary": {
            "requested_symbol_count": len(repaired_symbols),
            "resolved_symbol_count": sum("error" not in row for row in repaired_symbols),
            "primary_cohort_integrity_pass": integrity_pass,
            "dynamic_hl_acceptance_rescue_before_4_count": sum(int(row.get("dynamic_hl_acceptance_rescue_before_4_count") or 0) for row in repaired_symbols),
            "dynamic_hl_ready_before_4_generation_count": sum(int(row.get("dynamic_hl_ready_before_4_count") or 0) for row in repaired_symbols),
            "tut_current_trigger_attribution_before_4": tut.get("current_trigger_attribution_before_4"),
        },
        "symbols": repaired_symbols,
        "frame_errors": list(alist(raw.get("frame_errors"))),
    }
