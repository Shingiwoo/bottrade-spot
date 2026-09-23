#!/usr/bin/env python3
from __future__ import annotations

"""MTF lifecycle Telegram V2 using only existing Spot Telegram topics.

User-facing lifecycle:
    DETEKSI AWAL -> PEMANTAUAN -> canonical SIAP ENTRY

This observer owns DETEKSI and PEMANTAUAN observability only. ENTRY_CANDIDATE
remains inside the existing PEMANTAUAN topic until the canonical READY pipeline
qualifies the setup; only canonical READY may use the existing SIAP ENTRY topic.
No Telegram topic is created by this module.

V2 writes separate state/journal files so V1 and V2 evidence are never silently
mixed. It also treats destructive stage regression after W1/W2 as a terminal
research invalidation for the same setup_id.
"""

from datetime import UTC, datetime
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

V1_PATH = ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_v1.py"
_spec = importlib.util.spec_from_file_location("spot_v4_mtf_early_w3_telegram_v1_base", V1_PATH)
if _spec is None or _spec.loader is None:
    raise RuntimeError(f"V1_LOAD_FAILED:{V1_PATH}")
V1 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = V1
_spec.loader.exec_module(V1)

PROFILE = V1.PROFILE
hm = V1.hm

MODEL = "SPOT_V4_MTF_LIFECYCLE_TELEGRAM_V2"
SCHEMA_VERSION = "2.1.0"
LEGACY_TELEGRAM_TOPICS_RETIRED = True
LIFECYCLE_VERSION = "MTF_LIFECYCLE_V2"
AUTHORITY = "OBSERVABILITY_ONLY"

PHASE_DETECTION = "DETECTION"
PHASE_MONITORING = "MONITORING"
PHASE_ENTRY_CANDIDATE = "ENTRY_CANDIDATE"
PHASE_INVALID = "INVALID"
PHASE_NONE = "NONE"

DETECTION_STAGES = {
    PROFILE.EARLY_STRUCTURE_DETECTED,
    PROFILE.LH_RECLAIM_PENDING,
}
MONITORING_STAGES = {
    PROFILE.W1_IMPULSE_CONFIRMED,
    PROFILE.W2_30M_PULLBACK,
    PROFILE.W2_30M_FIB_ZONE_PROVISIONAL,
    PROFILE.W2_30M_FIB_ZONE,
}
ENTRY_CANDIDATE_STAGES = {
    PROFILE.ENTRY_REFINEMENT_15M,
    PROFILE.W3_ENTRY_CANDIDATE,
}

STAGE_RANK = {
    PROFILE.EARLY_STRUCTURE_DETECTED: 10,
    PROFILE.LH_RECLAIM_PENDING: 20,
    PROFILE.W1_IMPULSE_CONFIRMED: 30,
    PROFILE.W2_30M_PULLBACK: 40,
    PROFILE.W2_30M_FIB_ZONE_PROVISIONAL: 45,
    PROFILE.W2_30M_FIB_ZONE: 50,
    PROFILE.ENTRY_REFINEMENT_15M: 60,
    PROFILE.W3_ENTRY_CANDIDATE: 70,
    PROFILE.INVALID: 100,
}


def _state_path(runtime_root: Path) -> Path:
    configured = os.environ.get("SPOT_V4_MTF_LIFECYCLE_V2_STATE")
    return Path(configured) if configured else runtime_root / "research" / "mtf_lifecycle_telegram_v2.json"


def _journal_path(runtime_root: Path) -> Path:
    configured = os.environ.get("SPOT_V4_MTF_LIFECYCLE_V2_JOURNAL")
    return Path(configured) if configured else runtime_root / "research" / "mtf_lifecycle_telegram_v2.jsonl"


def _lock_path(runtime_root: Path) -> Path:
    return runtime_root / "research" / "mtf_lifecycle_telegram_v2.lock"


def _phase_for_stage(stage: str) -> str:
    if stage == PROFILE.INVALID:
        return PHASE_INVALID
    if stage in DETECTION_STAGES:
        return PHASE_DETECTION
    if stage in MONITORING_STAGES:
        return PHASE_MONITORING
    if stage in ENTRY_CANDIDATE_STAGES:
        return PHASE_ENTRY_CANDIDATE
    return PHASE_NONE


def _rank(stage: str) -> int:
    return int(STAGE_RANK.get(stage, 0))


def _regression_invalid(prior_max_rank: int, current_stage: str) -> bool:
    """Detect same-setup structural loss instead of silently reverting stages.

    Examples intentionally caught:
      W2_* -> W1 (XVG-style loss of post-W1/W2 structure)
      W1   -> EARLY/LH_PENDING
      ENTRY_CANDIDATE -> W1/EARLY

    Small W2-family reshuffles are not terminal here.
    """
    current_rank = _rank(current_stage)
    if prior_max_rank >= 40 and current_rank <= 30:
        return True
    if prior_max_rank >= 30 and current_rank <= 20:
        return True
    return False


def _route_for_phase(runtime_root: Path, phase: str) -> tuple[str, str, Optional[int], str]:
    # Phase 9E.0 permanently retires the legacy DETEKSI AWAL / PEMANTAUAN AWAL
    # Telegram delivery surface. Keep the research classifier importable, but
    # fail closed before any token/chat/thread is resolved.
    if LEGACY_TELEGRAM_TOPICS_RETIRED:
        route = (
            "RETIRED_DETEKSI_AWAL"
            if phase == PHASE_DETECTION
            else "RETIRED_PEMANTAUAN_AWAL"
        )
        return "", "", None, route

    if phase == PHASE_DETECTION:
        token, chat, thread = V1._route(runtime_root)
        return token, chat, thread, "EXISTING_DETEKSI_AWAL"
    token, chat, thread = hm.route_for_family("HM_EARLY_WATCH")
    return token, chat, thread, "EXISTING_PEMANTAUAN_AWAL"


def _format(symbol: str, profile: Mapping[str, Any], frame: Any, phase: str, *, reason: str | None = None) -> str:
    last = frame.iloc[-1]
    price = float(last["close"])
    closed_at = last["close_time"].to_pydatetime()
    stage = str(profile.get("stage") or "-")
    fib = profile.get("fib_30m_zone") if isinstance(profile.get("fib_30m_zone"), Mapping) else {}
    lower = V1._fnum(fib.get("lower_0500"))
    upper = V1._fnum(fib.get("upper_0383"))
    score = profile.get("confluence_score_research")

    if phase == PHASE_DETECTION:
        title = "🔎 DETEKSI AWAL [MTF-V2]"
        status = "DETEKSI"
        footer = "⚠️ Belum signal entry."
    elif phase == PHASE_MONITORING:
        title = "🚀 PEMANTAUAN AWAL [MTF-V2]"
        status = "PEMANTAUAN"
        footer = "⚠️ Belum signal entry."
    elif phase == PHASE_ENTRY_CANDIDATE:
        title = "🟠 ENTRY CANDIDATE [MTF-V2]"
        status = "MENUNGGU CANONICAL ENTRY"
        footer = "⚠️ Belum SIAP ENTRY; topic SIAP ENTRY tetap canonical READY only."
    else:
        title = "❌ POLA INVALID [MTF-V2]"
        status = "INVALID"
        footer = "Setup dihentikan dari lifecycle MTF-V2."

    lines = [
        title,
        "",
        V1._display_symbol(symbol),
        "",
        f"Harga Candle : {V1._number(price)}",
        f"Waktu Candle : {V1._display_time(closed_at)}",
        "",
        "Lifecycle : MTF-V2",
        "TF        : 15M primary / 30M secondary",
        f"State     : {stage}",
        f"Status    : {status}",
    ]
    if lower is not None or upper is not None:
        lines.extend(["", f"Fib 0.383 : {V1._number(upper)}", f"Fib 0.500 : {V1._number(lower)}"])
    if score is not None:
        lines.append(f"Score Riset : {score}/100")
    if reason:
        lines.append(f"Reason : {reason}")
    lines.extend(["", footer])
    return "\n".join(lines)


def _send_phase(runtime_root: Path, symbol: str, profile: Mapping[str, Any], frame: Any, phase: str, *, reason: str | None = None) -> tuple[bool, str, Optional[int], Optional[int], str]:
    token, chat, thread, route_name = _route_for_phase(runtime_root, phase)
    if not token or not chat or thread is None:
        return False, "EXISTING_TOPIC_ROUTE_NOT_CONFIGURED", None, thread, route_name
    message = _format(symbol, profile, frame, phase, reason=reason)
    ok, detail, message_id = hm.send_message(token, chat, message, thread)
    return ok, detail, message_id, thread, route_name


def _bootstrap_status(state: dict[str, Any], universe: list[str], clock: datetime) -> bool:
    if state.get("bootstrap_complete_at"):
        return False
    state.setdefault("bootstrap_started_at", V1._iso(clock))
    state.setdefault("bootstrap_seen_symbols", [])
    if not universe:
        state["bootstrap_complete_at"] = V1._iso(clock)
        return False
    return True


def run_cycle(runtime_root: Optional[Path] = None, now: Optional[datetime] = None) -> dict[str, Any]:
    root = (runtime_root or V1._runtime_root()).absolute()
    clock = now or datetime.now(UTC)
    clock = clock.replace(tzinfo=UTC) if clock.tzinfo is None else clock.astimezone(UTC)
    enabled = V1._truthy("SPOT_V4_MTF_LIFECYCLE_V2_ENABLED", True)
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "lifecycle_version": LIFECYCLE_VERSION,
        "enabled": enabled,
        "authority": AUTHORITY,
        "signal_entry_topic_policy": "CANONICAL_READY_ONLY",
        "topic_creation": "NO",
        "ready_mutation": False,
        "live_order_change": False,
        "bootstrap": False,
        "scanned": 0,
        "classified": 0,
        "sent_detection": 0,
        "sent_monitoring": 0,
        "sent_entry_candidate": 0,
        "sent_invalid": 0,
        "deduplicated": 0,
        "failed": 0,
        "errors": [],
    }
    if not enabled:
        result["reason"] = "DISABLED"
        return result

    if LEGACY_TELEGRAM_TOPICS_RETIRED:
        result["enabled"] = False
        result["legacy_topics_retired"] = True
        result["reason"] = "PHASE9E0_LEGACY_TELEGRAM_TOPICS_RETIRED"
        result["telegram_delivery"] = "DISABLED_FAIL_CLOSED"
        return result

    tracker = V1._read_json(V1._tracker_path(root))
    latest = V1.latest_tracker_rows(tracker)
    state_path = _state_path(root)
    journal_path = _journal_path(root)
    state = V1._read_json(state_path)
    state.setdefault("lifecycle_version", LIFECYCLE_VERSION)
    state.setdefault("alerts", {})
    V1._update_forward_outcomes(state, latest, clock, journal_path)

    universe = V1._undiscovered_universe(latest)
    bootstrap = _bootstrap_status(state, universe, clock)
    result["bootstrap"] = bootstrap
    batch = max(1, min(100, int(os.environ.get("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", V1.DEFAULT_BATCH))))
    # Reuse V1 round-robin logic but against V2 state/cursor.
    symbols = V1._select_symbols(latest, state, batch)
    bootstrap_seen = set(str(item) for item in state.get("bootstrap_seen_symbols", []) if item)

    for symbol in symbols:
        result["scanned"] += 1
        try:
            frame = V1._fetch_frame(symbol, clock)
            if len(frame) < 8:
                if bootstrap and symbol in universe:
                    bootstrap_seen.add(symbol)
                continue
            profile = PROFILE.classify_mtf(frame)
            result["classified"] += 1
        except Exception as exc:
            result["failed"] += 1
            result["errors"].append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})
            continue

        if bootstrap and symbol in universe:
            bootstrap_seen.add(symbol)
        setup_id = V1._setup_id(symbol, profile)
        key = f"{symbol}|{setup_id}"
        stage = str(profile.get("stage") or "")
        phase = _phase_for_stage(stage)
        if phase == PHASE_NONE:
            continue

        candle = frame.iloc[-1]
        price = float(candle["close"])
        candle_at = candle["close_time"].to_pydatetime()
        prior = state["alerts"].get(key)

        if bootstrap:
            if not isinstance(prior, dict):
                state["alerts"][key] = {
                    "symbol": symbol,
                    "setup_id": setup_id,
                    "lifecycle_version": LIFECYCLE_VERSION,
                    "bootstrap_baseline": True,
                    "first_price": round(price, 12),
                    "first_candle_at": V1._iso(candle_at),
                    "latest_stage": stage,
                    "latest_phase": phase,
                    "max_stage_rank": _rank(stage),
                    "sent_phases": {},
                    "progression": [{"at": V1._iso(clock), "stage": stage, "phase": phase, "bootstrap": True}],
                    "mfe_pct": 0.0,
                    "mae_pct": 0.0,
                    "outcome_status": "FORWARD_COLLECTING",
                    "entry_authority": "NO",
                }
            continue

        if not isinstance(prior, dict):
            prior = {
                "symbol": symbol,
                "setup_id": setup_id,
                "lifecycle_version": LIFECYCLE_VERSION,
                "bootstrap_baseline": False,
                "first_price": round(price, 12),
                "first_candle_at": V1._iso(candle_at),
                "first_alerted_at": V1._iso(clock),
                "latest_stage": stage,
                "latest_phase": phase,
                "max_stage_rank": _rank(stage),
                "sent_phases": {},
                "progression": [],
                "fib_30m_zone": profile.get("fib_30m_zone"),
                "confluence_score_research": profile.get("confluence_score_research"),
                "fvg_overlaps_30m_fib": profile.get("fvg_overlaps_30m_fib"),
                "demand_overlaps_30m_fib": profile.get("demand_overlaps_30m_fib"),
                "volume_15m": profile.get("volume_15m"),
                "mfe_pct": 0.0,
                "mae_pct": 0.0,
                "outcome_status": "FORWARD_COLLECTING",
                "entry_authority": "NO",
            }
            state["alerts"][key] = prior

        # Bootstrap rows are historical baseline, not post-cutover alerts.
        # Suppress the same/lower stage that already existed at bootstrap;
        # allow only a genuinely higher post-cutover lifecycle stage.
        if prior.get("bootstrap_baseline") and not bootstrap:
            baseline_stage = str(prior.get("bootstrap_stage") or "")
            baseline_rank_raw = prior.get("bootstrap_stage_rank")
            if baseline_rank_raw is None:
                for event in prior.get("progression", []):
                    if isinstance(event, Mapping) and event.get("bootstrap"):
                        baseline_stage = str(event.get("stage") or "")
                        baseline_rank_raw = _rank(baseline_stage)
                        break
                prior["bootstrap_stage"] = baseline_stage
                prior["bootstrap_stage_rank"] = int(baseline_rank_raw or 0)
            baseline_rank = int(baseline_rank_raw or 0)
            if _rank(stage) <= baseline_rank and not prior.get("sent_phases"):
                prior["latest_stage"] = stage
                prior["latest_phase"] = phase
                prior["max_stage_rank"] = max(int(prior.get("max_stage_rank") or 0), _rank(stage))
                prior["bootstrap_backfill_suppressed_at"] = V1._iso(clock)
                result["deduplicated"] += 1
                continue

        if prior.get("terminal_status") == "INVALID":
            result["deduplicated"] += 1
            continue

        prior_max = int(prior.get("max_stage_rank") or 0)
        invalid_reason: str | None = None
        if stage == PROFILE.INVALID:
            invalid_reason = "CLASSIFIER_INVALID"
        elif _regression_invalid(prior_max, stage):
            invalid_reason = "POST_W1_W2_STRUCTURE_REGRESSION"

        effective_phase = PHASE_INVALID if invalid_reason else phase
        effective_stage = "INVALID_STAGE_REGRESSION" if invalid_reason == "POST_W1_W2_STRUCTURE_REGRESSION" else stage

        if prior.get("latest_stage") != effective_stage or prior.get("latest_phase") != effective_phase:
            prior["latest_stage"] = effective_stage
            prior["latest_phase"] = effective_phase
            prior["latest_stage_at"] = V1._iso(clock)
            prior.setdefault("progression", []).append({
                "at": V1._iso(clock),
                "stage": effective_stage,
                "phase": effective_phase,
                "reason": invalid_reason,
            })
        prior["max_stage_rank"] = max(prior_max, _rank(stage))
        prior["fib_30m_zone"] = profile.get("fib_30m_zone")
        prior["confluence_score_research"] = profile.get("confluence_score_research")
        prior["fvg_overlaps_30m_fib"] = profile.get("fvg_overlaps_30m_fib")
        prior["demand_overlaps_30m_fib"] = profile.get("demand_overlaps_30m_fib")
        prior["volume_15m"] = profile.get("volume_15m")

        sent_phases = prior.setdefault("sent_phases", {})
        if effective_phase == PHASE_INVALID and not sent_phases:
            # Do not emit a contextless INVALID for a bootstrap-only setup that
            # never produced a post-cutover notification.
            prior["terminal_status"] = "INVALID"
            prior["invalidated_at"] = V1._iso(clock)
            prior["invalidation_reason"] = invalid_reason
            continue
        if effective_phase in sent_phases:
            result["deduplicated"] += 1
            if effective_phase == PHASE_INVALID:
                prior["terminal_status"] = "INVALID"
            continue

        send_phase = effective_phase
        # ENTRY_CANDIDATE stays in existing PEMANTAUAN topic. Canonical READY
        # remains the sole producer for existing SIAP ENTRY.
        ok, detail, message_id, thread, route_name = _send_phase(
            root, symbol, profile, frame, send_phase, reason=invalid_reason
        )
        if not ok or message_id is None:
            result["failed"] += 1
            result["errors"].append({"symbol": symbol, "phase": send_phase, "error": detail})
            sent_phases[send_phase] = {
                "at": V1._iso(clock),
                "delivery_status": "FAILED_NO_AUTO_RETRY",
                "route": route_name,
                "thread_id": thread,
            }
            continue

        sent_phases[send_phase] = {
            "at": V1._iso(clock),
            "delivery_status": "SENT",
            "message_id": message_id,
            "route": route_name,
            "thread_id": thread,
            "stage": effective_stage,
        }
        V1._journal(journal_path, {
            "event": "LIFECYCLE_TELEGRAM_SENT",
            "at": V1._iso(clock),
            "lifecycle_version": LIFECYCLE_VERSION,
            "symbol": symbol,
            "setup_id": setup_id,
            "phase": send_phase,
            "stage": effective_stage,
            "route": route_name,
            "thread_id": thread,
            "message_id": message_id,
            "price": round(price, 12),
            "candle_at": V1._iso(candle_at),
            "reason": invalid_reason,
        })
        if send_phase == PHASE_DETECTION:
            result["sent_detection"] += 1
        elif send_phase == PHASE_MONITORING:
            result["sent_monitoring"] += 1
        elif send_phase == PHASE_ENTRY_CANDIDATE:
            result["sent_entry_candidate"] += 1
        elif send_phase == PHASE_INVALID:
            result["sent_invalid"] += 1
            prior["terminal_status"] = "INVALID"
            prior["invalidated_at"] = V1._iso(clock)
            prior["invalidation_reason"] = invalid_reason

    if bootstrap:
        state["bootstrap_seen_symbols"] = sorted(bootstrap_seen)
        universe_set = set(universe)
        if universe_set.issubset(bootstrap_seen):
            state["bootstrap_complete_at"] = V1._iso(clock)
            state["bootstrap_symbol_count"] = len(universe_set)
            result["bootstrap_complete"] = True
        else:
            result["bootstrap_complete"] = False
            result["bootstrap_seen"] = len(bootstrap_seen)
            result["bootstrap_total"] = len(universe_set)

    state["model"] = MODEL
    state["schema_version"] = SCHEMA_VERSION
    state["lifecycle_version"] = LIFECYCLE_VERSION
    state["topic_policy"] = {
        "detection": "EXISTING_DETEKSI_AWAL",
        "monitoring": "EXISTING_PEMANTAUAN_AWAL",
        "entry_candidate": "EXISTING_PEMANTAUAN_AWAL",
        "signal_entry": "EXISTING_SIAP_ENTRY_CANONICAL_READY_ONLY",
        "topic_creation": "NO",
    }
    state["last_cycle_at"] = V1._iso(clock)
    state["last_cycle_summary"] = result
    V1._write_json(state_path, state)
    return result


def main() -> int:
    root = V1._runtime_root()
    lock_path = _lock_path(root)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED"}, sort_keys=True))
            return 0
        result = run_cycle(root)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
