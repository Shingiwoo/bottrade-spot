"""Read persisted producer outputs only. No market fetch, admission or lifecycle."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
PAPER = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"
TERMINAL = {"INVALID", "TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}
MAX_AGE_SECONDS = 1200  # UI freshness; never a trading policy.


class Unavailable(ValueError):
    pass


def stamp(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError()
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise Unavailable("TIMESTAMP_INVALID") from None


def read(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Unavailable("SOURCE_UNAVAILABLE") from None
    if not isinstance(value, dict):
        raise Unavailable("SOURCE_INVALID")
    return value


def fresh(value, now, key="evaluated_at"):
    age = (now - stamp(value.get(key))).total_seconds()
    if age < -60 or age > MAX_AGE_SECONDS:
        raise Unavailable("SOURCE_STALE")


def require(condition, reason):
    if not condition:
        raise Unavailable(reason)


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def identity(row):
    return tuple(row.get(k) for k in
                 ("signal_id", "opportunity_id", "generation_id", "plan_hash"))


PHASE_LABELS = {
    "P3": "Invalidation / geometry evidence",
    "P4": "Generation / requalification",
    "P5": "Final entry policy",
    "P6": "Final qualification",
    "P7": "Target / exit plan",
    "P8": "Canonical READY",
}


def phase_evidence(path, now):
    """Optional presentation evidence; never changes canonical decisions."""
    try:
        value = read(path)
        fresh(value, now)
        rows = value.get("contexts")
        if not isinstance(rows, list):
            raise Unavailable("PHASE_ROWS_INVALID")
        return {row.get("opportunity_id"): row for row in rows if row.get("opportunity_id")}, None
    except Unavailable as exc:
        return {}, str(exc)


def _codes(value):
    if isinstance(value, list):
        return [str(item) for item in value if item not in (None, "")]
    if value in (None, ""):
        return []
    return [str(value)]


def blocker_explainability(opportunity_id, canonical_context, phase_maps, phase_errors):
    p3 = phase_maps["P3"].get(opportunity_id, {})
    p4 = phase_maps["P4"].get(opportunity_id, {})
    p5 = phase_maps["P5"].get(opportunity_id, {})
    p6 = phase_maps["P6"].get(opportunity_id, {})
    p7 = phase_maps["P7"].get(opportunity_id, {})
    p8 = canonical_context or {}

    p3_codes = []
    if p3:
        if p3.get("context_complete") is False or p3.get("geometry_complete") is False:
            p3_codes = _codes(p3.get("error_code") or "PHASE3_GEOMETRY_INCOMPLETE")

    p4_codes = []
    if p4:
        terminal = p4.get("last_terminal_generation")
        if isinstance(terminal, dict) and terminal.get("terminal_reason"):
            p4_codes.append(str(terminal["terminal_reason"]))
        lifecycle = str(p4.get("lifecycle_state") or "")
        if lifecycle and lifecycle not in {"ENTRYABLE", "ARMED", "READY", "ACTIVE"}:
            if lifecycle not in p4_codes:
                p4_codes.append(lifecycle)

    chain = [
        {"phase": "P3", "label": PHASE_LABELS["P3"],
         "status": p3.get("research_disposition"), "codes": p3_codes},
        {"phase": "P4", "label": PHASE_LABELS["P4"],
         "status": p4.get("lifecycle_state"), "codes": p4_codes},
        {"phase": "P5", "label": PHASE_LABELS["P5"],
         "status": p5.get("entry_policy_status"), "codes": _codes(p5.get("reason_codes"))},
        {"phase": "P6", "label": PHASE_LABELS["P6"],
         "status": p6.get("qualification_status"), "codes": _codes(p6.get("reason_codes"))},
        {"phase": "P7", "label": PHASE_LABELS["P7"],
         "status": p7.get("target_exit_status"), "codes": _codes(p7.get("reason_codes"))},
        {"phase": "P8", "label": PHASE_LABELS["P8"],
         "status": p8.get("plan_status"), "codes": _codes(p8.get("reason_codes"))},
    ]

    root = None
    for item in chain:
        if item["codes"]:
            root = {"phase": item["phase"], "code": item["codes"][0],
                    "status": item.get("status"), "label": item["label"]}
            break

    missing = [phase for phase, error in phase_errors.items() if error]
    plan_status = str(p8.get("plan_status") or "")
    return {
        "root_blocker": root,
        "blocker_chain": chain,
        "evidence_complete": not missing,
        "missing_evidence_phases": missing,
        "research_tracking": (
            "CANONICAL_READY"
            if plan_status == "CANONICAL_READY"
            else "OBSERVE_ONLY_DOES_NOT_BYPASS_READY"
        ),
        "research_marker": None if plan_status == "CANONICAL_READY" else "*R",
        "canonical_gate_bypassed": False,
    }


def project_signal(signal, ready, activation, public_ids):
    require(identity(signal) == identity(ready) and all(identity(signal)),
            "SIGNAL_IDENTITY_MISMATCH")
    plan = ready.get("plan")
    require(isinstance(plan, dict) and digest(plan) == ready["plan_hash"],
            "PLAN_HASH_MISMATCH")
    require(signal.get("canonical_plan") == plan, "PAPER_PLAN_MISMATCH")
    require(signal.get("model") == PAPER and signal.get("decision_owner") == OWNER,
            "PAPER_OWNER_MISMATCH")
    require(signal.get("canonical_ready") is True
            and signal.get("immutable_plan") is True
            and signal.get("retroactive_admission") is False
            and signal.get("execution_effect") == "PAPER_ONLY"
            and signal.get("live_order_change") is False, "PAPER_BOUNDARY_INVALID")
    require(ready.get("ready_owner") == OWNER and ready.get("canonical_ready") is True
            and ready.get("immutable") is True, "READY_BOUNDARY_INVALID")
    require(stamp(signal.get("ready_at")) > stamp(activation.get("activated_at")),
            "PRE_ACTIVATION_SIGNAL")
    require(signal["signal_id"] not in activation.get("baseline_signals", {}),
            "BASELINE_SIGNAL")
    require(signal.get("symbol") == ready.get("symbol") == plan.get("symbol"),
            "SYMBOL_MISMATCH")
    require(signal.get("entry_reference") == plan.get("entry_plan", {}).get("entry_reference")
            and signal.get("invalid_below") == plan.get("invalidation", {}).get("structural_price")
            and signal.get("exit_profile") == plan.get("exit_profile")
            and signal.get("exit_plan") == plan.get("exit_plan"), "FROZEN_FIELDS_MISMATCH")
    targets = signal.get("targets")
    require(isinstance(targets, list) and digest(targets) == signal.get("targets_sha256"),
            "TARGET_HASH_MISMATCH")
    expected_targets = [dict(t, label="TP" + str(t["level"])) for t in plan.get("targets", [])]
    require(targets == expected_targets, "TARGET_PLAN_MISMATCH")
    highest = signal.get("highest_tp_hit")
    require(isinstance(highest, int) and not isinstance(highest, bool)
            and 0 <= highest <= len(targets), "TP_INDEX_INVALID")
    state = signal.get("state")
    require(isinstance(state, str) and bool(state), "LIFECYCLE_MISSING")
    row = {k: deepcopy(signal.get(k)) for k in (
        "signal_id", "symbol", "decision_at", "observed_at", "entry_reference",
        "fill_price", "fill_at", "invalid_below", "invalid_at", "window_completed_at",
        "highest_tp_hit", "mfe_pct", "mae_pct", "targets", "first_hit_at",
        "plan_hash", "opportunity_id", "generation_id", "exit_profile",
        "strategy_id", "lane", "profile_id",
    )}
    assignment = public_ids.get(signal["signal_id"], {})
    row["public_signal_id"] = (
        assignment.get("public_signal_id")
        if assignment.get("plan_hash") == signal["plan_hash"] else None
    )
    row.update(lifecycle_state=state, terminal=state in TERMINAL,
               ui_status=("SIGNAL_READY" if state in {"READY", "OPEN_PENDING_FILL"}
                          else state if state in TERMINAL else "SIGNAL_ACTIVE"),
               target_count=len(targets),
               next_target=deepcopy(targets[highest]) if highest < len(targets) else None,
               macro_regime=plan.get("market_context", {}).get("macro_regime"))
    return row


def snapshot(research_root: Path, discovery_path: Path, *, now=None):
    now = now or datetime.now(timezone.utc)
    ready_root = research_root / "spot_v4_canonical_bs_plan_ready_v1"
    paper_root = research_root / "spot_v4_signal_dev_paper_v1"
    opportunity = read(research_root / "spot_v4_unified_opportunity_v1/latest.json")
    canonical = read(ready_root / "latest.json")
    feed = read(ready_root / "ready_feed.json")
    status = read(paper_root / "latest_status.json")
    refresh = read(research_root / "spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json")
    discovery = read(discovery_path)

    phase_paths = {
        "P3": research_root / "spot_v4_unified_invalidation_research_v1/latest.json",
        "P4": research_root / "spot_v4_unified_generation_requalification_v1/latest.json",
        "P5": research_root / "spot_v4_final_entry_policy_v1/latest.json",
        "P6": research_root / "spot_v4_unified_final_qualification_v1/latest.json",
        "P7": research_root / "spot_v4_final_target_exit_plan_v1/latest.json",
    }
    phase_maps = {}
    phase_errors = {}
    for phase, path in phase_paths.items():
        phase_maps[phase], phase_errors[phase] = phase_evidence(path, now)
    for source in (opportunity, canonical, feed, status, refresh):
        fresh(source, now)
    fresh(discovery.get("metadata", {}), now, "captured_at_utc")
    require(opportunity.get("model") == "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "DISCOVERY_OWNER_INVALID")
    require(canonical.get("active_ready_owner") == OWNER
            and feed.get("ready_owner") == OWNER
            and feed.get("authority_mode") == "CANONICAL_ACTIVE", "READY_OWNER_INVALID")
    require(feed.get("be_consumer_connected") is False
            and feed.get("live_order_change") is False, "BE_BOUNDARY_INVALID")
    require(status.get("model") == PAPER and status.get("decision_owner") == OWNER
            and status.get("execution_effect") == "PAPER_ONLY"
            and status.get("live_order_change") is False, "CONSUMER_OWNER_INVALID")
    require(status.get("status") in {"PASS", "PASS_WITH_BLOCKED_ROWS"}, "CONSUMER_UNAVAILABLE")
    require(refresh.get("source_ownership") == "BOTTRADE_SPOT_INTERNAL"
            and refresh.get("status") == "PASS"
            and refresh.get("external_market_intelligence_runtime_dependency") is False,
            "DISCOVERY_PROVENANCE_INVALID")
    require(str(discovery_path) == refresh.get("snapshot_path"), "DISCOVERY_PATH_MISMATCH")
    require(isinstance(feed.get("signals"), list)
            and isinstance(opportunity.get("opportunities"), list)
            and isinstance(canonical.get("contexts"), list)
            and isinstance(discovery.get("candidates"), list), "SOURCE_ROWS_INVALID")
    activation = read(paper_root / "activation.json")
    require(status.get("activation_watermark") == activation.get("activated_at"),
            "ACTIVATION_MISMATCH")
    assignments_path = paper_root / "telegram/public_signal_ids_v1.json"
    assignments = read(assignments_path).get("assignments", {}) if assignments_path.exists() else {}
    ready_by_id = {r["signal_id"]: r for r in feed["signals"]}
    require(len(ready_by_id) == len(feed["signals"]), "DUPLICATE_READY_ID")
    signals = []
    # Persisted signals are the producer-owned full history; never legacy/static.
    for path in sorted((paper_root / "signals").glob("BSP-*.json")):
        signal = read(path)
        ready = ready_by_id.get(signal.get("signal_id"))
        require(ready is not None, "SIGNAL_NOT_IN_CANONICAL_FEED")
        signals.append(project_signal(signal, ready, activation, assignments))
    require(len(signals) == status.get("signal_count"), "CONSUMER_SNAPSHOT_IN_PROGRESS")
    require(len({s["signal_id"] for s in signals}) == len(signals), "DUPLICATE_PAPER_ID")
    signals.sort(key=lambda row: row["decision_at"], reverse=True)
    active = [s for s in signals if not s["terminal"]]
    require(len(active) == status.get("active_signal_count"), "CONSUMER_SNAPSHOT_IN_PROGRESS")

    # Discovery enrichment is not a READY join. BS context joins by opportunity ID.
    contexts = {r["opportunity_id"]: r for r in canonical["contexts"]}
    candidates = []
    by_symbol = {r["symbol"]: r for r in discovery["candidates"]}
    opps = sorted((o for o in opportunity["opportunities"] if o.get("fresh_rotation_top10")),
                  key=lambda o: o["fresh_rotation_rank"])
    for opp in opps:
        provenance = next((s for s in opp["source_provenance"] if s.get("source") == "FRESH_ROTATION"), {})
        row = deepcopy(provenance.get("payload", {}))
        # Only enrich from the exact snapshot consumed by Unified Opportunity.
        if stamp(provenance.get("observed_at")) == stamp(discovery["metadata"]["captured_at_utc"]):
            row.update(deepcopy(by_symbol.get(opp["symbol"], {})))
        context = contexts.get(opp["opportunity_id"], {})
        synced = stamp(canonical["evaluated_at"]) >= stamp(opportunity["evaluated_at"])
        row.update(symbol=opp["symbol"], rotation_rank=opp["fresh_rotation_rank"],
                   opportunity_id=opp["opportunity_id"])
        explainability = blocker_explainability(
            opp["opportunity_id"],
            context if synced else {},
            phase_maps,
            phase_errors,
        )
        row["bs_dev"] = {
            "bs_dev_state": context.get("plan_status") if synced else "WAIT_SOURCE_SYNC",
            "bs_plan_state": context.get("plan_status") if synced else None,
            "failures": context.get("reason_codes", []) if synced else [],
            "root_blocker": explainability["root_blocker"],
            "blocker_chain": explainability["blocker_chain"],
            "explainability_complete": explainability["evidence_complete"],
            "missing_evidence_phases": explainability["missing_evidence_phases"],
            "research_tracking": explainability["research_tracking"],
            "research_marker": explainability["research_marker"],
            "canonical_gate_bypassed": explainability["canonical_gate_bypassed"],
        }
        candidates.append(row)
    degraded = bool(status.get("lifecycle_error_count") or status.get("rejected_count"))
    return {
        "metadata": deepcopy(discovery["metadata"]),
        "candidates": candidates, "rotation_candidates": candidates,
        "active_signals": active, "signal_history": signals,
        "unified_counts": deepcopy(opportunity.get("counts", {})),
        "canonical_ready_count": len(feed["signals"]),
        "activation_watermark": activation["activated_at"],
        "baseline_signal_count": activation.get("baseline_signal_count"),
        "ui": {
            "model": "SPOT_V4_CANONICAL_PRESENTATION_V1",
            "status": "DEGRADED" if degraded else "FRESH",
            "served_at_utc": now.isoformat(),
            "source_evaluated_at": status["evaluated_at"],
            "message": ("Sebagian lifecycle tertunda; periksa waktu pengamatan setiap sinyal."
                        if degraded else "Sumber canonical aktif. Kandidat discovery bukan instruksi entry."),
            "decision_authority": "NONE", "execution_effect": "NONE",
            "be_connected": False, "legacy_fallback": False,
        },
    }
