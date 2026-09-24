#!/usr/bin/env python3
from __future__ import annotations

"""Prospective Market Mover V2 -> Canonical BS outcome evidence.

Research-only observer. It freezes causal Market Mover V2 observations from the
Unified Opportunity registry, binds only future Canonical READY generations to
the latest exact-opportunity observation at-or-before ready_at, then reads Signal
Dev lifecycle outcomes. It never changes Discovery, READY, PAPER execution,
Telegram, BE, or live orders.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import statistics
import tempfile
from typing import Any, Mapping

MODEL = "SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1"
SCHEMA_VERSION = "1.0.0"
MOVER_MODEL = "SPOT_V4_MARKET_MOVER_ROTATION_V2"
MIN_DECISIVE_SAMPLE = 30

MUTATION_CONTRACT = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "changes_admission": False,
    "changes_score": False,
    "ranking_hint_applied": False,
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(dict(payload), handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
        tmp = Path(handle.name)
    os.replace(tmp, path)
    path.chmod(0o644)


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        os.write(
            fd,
            (json.dumps(dict(payload), ensure_ascii=False, sort_keys=True) + "\n").encode(
                "utf-8"
            ),
        )
    finally:
        os.close(fd)
    path.chmod(0o644)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    return rows


def _ready_rows(feed: Mapping[str, Any]) -> list[dict[str, Any]]:
    for key in ("ready_registry", "signals", "ready"):
        raw = feed.get(key)
        if isinstance(raw, list):
            return [dict(row) for row in raw if isinstance(row, Mapping)]
    return []


def _fresh_source(opportunity: Mapping[str, Any]) -> Mapping[str, Any] | None:
    for source in opportunity.get("source_provenance") or []:
        if not isinstance(source, Mapping):
            continue
        if str(source.get("source") or "") != "FRESH_ROTATION":
            continue
        payload = source.get("payload")
        if not isinstance(payload, Mapping):
            continue
        if payload.get("market_mover_observational_only") is not True:
            continue
        if str(payload.get("market_mover_model") or "") != MOVER_MODEL:
            continue
        return source
    return None


def classify_mover(payload: Mapping[str, Any]) -> list[str]:
    """Pre-register non-exclusive causal tags; outcome is never read here."""
    tags: list[str] = []

    g1_rank = _int(payload.get("gainer_rank_1h"))
    g1_state = str(payload.get("gainer_state_1h") or "")
    c1 = _float(payload.get("change_1h_pct"))
    if (
        g1_rank is not None
        and g1_rank <= 20
        and g1_state in {"NEW_GAINER", "GAINER_ACCELERATING"}
        and c1 is not None
        and c1 > 0
    ):
        tags.append("EARLY_RANK_ACCELERATION")

    g24_rank = _int(payload.get("gainer_rank_24h"))
    g24_state = str(payload.get("gainer_state_24h") or payload.get("gainer_state") or "")
    if g24_rank is not None and g24_rank <= 20 and g24_state == "GAINER_STABLE":
        tags.append("MATURE_GAINER")

    c24 = _float(payload.get("change_24h_pct"))
    l24_rank = _int(payload.get("loser_rank_24h"))
    l24_delta = _int(payload.get("loser_rank_delta_24h"))
    if (
        c24 is not None
        and c24 < 0
        and c1 is not None
        and c1 > 0
        and l24_rank is not None
        and l24_rank <= 50
        and l24_delta is not None
        and l24_delta < 0
    ):
        tags.append("LOSER_RECOVERY")

    alignment = str(payload.get("window_alignment") or "")
    if alignment == "UP_1H_4H_24H":
        tags.append("WINDOW_ALIGNED_UP")
    elif alignment == "DOWN_1H_4H_24H":
        tags.append("WINDOW_ALIGNED_DOWN")
    elif alignment == "MIXED_1H_4H_24H":
        tags.append("WINDOW_MIXED")
    elif alignment:
        tags.append("WINDOW_PARTIAL")

    if not tags:
        tags.append("NO_PRIMARY_MOVER_TAG")
    return tags


def freeze_observations(
    opportunity_state: Mapping[str, Any],
    *,
    activation_at: datetime,
) -> list[dict[str, Any]]:
    if str(opportunity_state.get("model") or "") != "SPOT_V4_UNIFIED_OPPORTUNITY_V1":
        raise ValueError("MOVER_EVIDENCE_OPPORTUNITY_MODEL_MISMATCH")

    rows: list[dict[str, Any]] = []
    for opportunity in opportunity_state.get("opportunities") or []:
        if not isinstance(opportunity, Mapping):
            continue
        source = _fresh_source(opportunity)
        if source is None:
            continue
        observed_at = _parse_dt(source.get("observed_at"))
        if observed_at is None or observed_at < activation_at:
            continue
        payload = source.get("payload")
        assert isinstance(payload, Mapping)
        oid = str(opportunity.get("opportunity_id") or "")
        symbol = str(opportunity.get("symbol") or "").upper()
        if not oid or not symbol:
            continue
        raw_id = f"{oid}|{_iso(observed_at)}|{MOVER_MODEL}".encode("utf-8")
        rows.append(
            {
                "observation_id": "MMO-" + hashlib.sha256(raw_id).hexdigest()[:20],
                "opportunity_id": oid,
                "symbol": symbol,
                "observed_at": _iso(observed_at),
                "mover_model": MOVER_MODEL,
                "classification_frozen_pre_outcome": True,
                "selection_uses_outcome": False,
                "category_tags": classify_mover(payload),
                "features": {
                    key: payload.get(key)
                    for key in (
                        "change_1h_pct",
                        "change_4h_pct",
                        "change_24h_pct",
                        "gainer_rank_1h",
                        "gainer_rank_4h",
                        "gainer_rank_24h",
                        "loser_rank_1h",
                        "loser_rank_4h",
                        "loser_rank_24h",
                        "prior_gainer_rank_1h",
                        "prior_gainer_rank_4h",
                        "prior_gainer_rank_24h",
                        "prior_loser_rank_1h",
                        "prior_loser_rank_4h",
                        "prior_loser_rank_24h",
                        "gainer_rank_delta_1h",
                        "gainer_rank_delta_4h",
                        "gainer_rank_delta_24h",
                        "loser_rank_delta_1h",
                        "loser_rank_delta_4h",
                        "loser_rank_delta_24h",
                        "gainer_state_1h",
                        "gainer_state_4h",
                        "gainer_state_24h",
                        "loser_state_1h",
                        "loser_state_4h",
                        "loser_state_24h",
                        "window_alignment",
                    )
                },
                **MUTATION_CONTRACT,
            }
        )
    return rows


def bind_ready_generations(
    ready_feed: Mapping[str, Any],
    observations: list[Mapping[str, Any]],
    *,
    activation_at: datetime,
    baseline_signal_ids: set[str],
) -> list[dict[str, Any]]:
    by_opportunity: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in observations:
        oid = str(row.get("opportunity_id") or "")
        if oid:
            by_opportunity[oid].append(row)
    for group in by_opportunity.values():
        group.sort(key=lambda row: str(row.get("observed_at") or ""))

    result: list[dict[str, Any]] = []
    for ready in _ready_rows(ready_feed):
        signal_id = str(ready.get("signal_id") or "")
        oid = str(ready.get("opportunity_id") or "")
        gid = str(ready.get("generation_id") or "")
        ready_at = _parse_dt(ready.get("ready_at") or ready.get("decision_at"))
        if (
            not signal_id
            or signal_id in baseline_signal_ids
            or not oid
            or not gid
            or ready_at is None
            or ready_at <= activation_at
        ):
            continue

        eligible = []
        for obs in by_opportunity.get(oid, []):
            observed_at = _parse_dt(obs.get("observed_at"))
            if observed_at is not None and observed_at <= ready_at:
                eligible.append(obs)
        if not eligible:
            continue
        frozen = dict(eligible[-1])
        result.append(
            {
                "signal_id": signal_id,
                "opportunity_id": oid,
                "generation_id": gid,
                "symbol": str(ready.get("symbol") or "").upper(),
                "ready_at": _iso(ready_at),
                "plan_hash": ready.get("plan_hash"),
                "mover_observation_id": frozen.get("observation_id"),
                "mover_observed_at": frozen.get("observed_at"),
                "category_tags": list(frozen.get("category_tags") or []),
                "features": dict(frozen.get("features") or {}),
                "join_policy": "EXACT_OPPORTUNITY_THEN_EXACT_SIGNAL_GENERATION",
                "symbol_only_join": False,
                "selection_uses_outcome": False,
                **MUTATION_CONTRACT,
            }
        )
    return result


def outcome_from_signal(signal: Mapping[str, Any]) -> dict[str, Any]:
    highest = int(signal.get("highest_tp_hit") or 0)
    invalid_at = signal.get("invalid_at")
    if highest >= 1:
        outcome = "TP1_FIRST"
    elif invalid_at:
        outcome = "SL_FIRST"
    else:
        outcome = "WAIT"

    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    fill_at = _parse_dt(signal.get("fill_at"))
    tp1_at = _parse_dt(first_hit.get("TP1"))
    time_to_tp1_min = None
    if fill_at is not None and tp1_at is not None and tp1_at >= fill_at:
        time_to_tp1_min = round((tp1_at - fill_at).total_seconds() / 60.0, 4)

    return {
        "outcome": outcome,
        "decisive": outcome in {"TP1_FIRST", "SL_FIRST"},
        "state": signal.get("state"),
        "observation_state": signal.get("observation_state"),
        "highest_tp_hit": highest,
        "mfe_pct": _float(signal.get("mfe_pct")),
        "mae_pct": _float(signal.get("mae_pct")),
        "fill_at": signal.get("fill_at"),
        "tp1_at": first_hit.get("TP1"),
        "invalid_at": invalid_at,
        "time_to_tp1_min": time_to_tp1_min,
    }


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 6) if values else None


def summarize(registrations: list[Mapping[str, Any]]) -> dict[str, Any]:
    groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in registrations:
        groups["ALL_CAUSAL_MOVER_READY"].append(row)
        for tag in row.get("category_tags") or []:
            groups[str(tag)].append(row)

    summary: dict[str, Any] = {}
    for tag, rows in sorted(groups.items()):
        joined = [row for row in rows if isinstance(row.get("outcome"), Mapping)]
        decisive = [row for row in joined if bool(row["outcome"].get("decisive"))]
        tp1 = sum(row["outcome"].get("outcome") == "TP1_FIRST" for row in decisive)
        sl = sum(row["outcome"].get("outcome") == "SL_FIRST" for row in decisive)
        mfes = [
            float(row["outcome"]["mfe_pct"])
            for row in decisive
            if row["outcome"].get("mfe_pct") is not None
        ]
        maes = [
            float(row["outcome"]["mae_pct"])
            for row in decisive
            if row["outcome"].get("mae_pct") is not None
        ]
        ttp = [
            float(row["outcome"]["time_to_tp1_min"])
            for row in decisive
            if row["outcome"].get("time_to_tp1_min") is not None
        ]
        summary[tag] = {
            "registered_ready": len(rows),
            "paper_signal_joined": len(joined),
            "decisive": len(decisive),
            "tp1_first": tp1,
            "sl_first": sl,
            "tp1_first_rate_pct": round(tp1 / len(decisive) * 100.0, 4)
            if decisive
            else None,
            "sl_first_rate_pct": round(sl / len(decisive) * 100.0, 4)
            if decisive
            else None,
            "median_mfe_pct": _median(mfes),
            "median_mae_pct": _median(maes),
            "median_time_to_tp1_min": _median(ttp),
            "minimum_decisive_sample": MIN_DECISIVE_SAMPLE,
            "review_eligible": len(decisive) >= MIN_DECISIVE_SAMPLE,
        }

    baseline = summary.get("ALL_CAUSAL_MOVER_READY") or {}
    baseline_tp1 = baseline.get("tp1_first_rate_pct")
    baseline_sl = baseline.get("sl_first_rate_pct")
    for values in summary.values():
        tp1_rate = values.get("tp1_first_rate_pct")
        sl_rate = values.get("sl_first_rate_pct")
        values["tp1_first_uplift_vs_all_pp"] = (
            round(float(tp1_rate) - float(baseline_tp1), 4)
            if tp1_rate is not None and baseline_tp1 is not None
            else None
        )
        values["sl_first_delta_vs_all_pp"] = (
            round(float(sl_rate) - float(baseline_sl), 4)
            if sl_rate is not None and baseline_sl is not None
            else None
        )
    return summary


def run(
    *,
    opportunity_state: Mapping[str, Any],
    ready_feed: Mapping[str, Any],
    signal_dir: Path,
    state_root: Path,
    now: datetime,
) -> dict[str, Any]:
    now = now.astimezone(UTC)
    state_root.mkdir(parents=True, exist_ok=True)
    activation_path = state_root / "activation.json"
    observations_path = state_root / "observations.jsonl"
    registrations_path = state_root / "registrations.json"

    activation = _read_json(activation_path)
    if not activation:
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": _iso(now),
            "baseline_signal_ids": sorted(
                str(row.get("signal_id"))
                for row in _ready_rows(ready_feed)
                if row.get("signal_id")
            ),
            "no_backfill_forward": True,
            "classification_before_outcome": True,
        }
        _atomic_json(activation_path, activation)

    activation_at = _parse_dt(activation.get("activated_at")) or now
    baseline = set(str(value) for value in activation.get("baseline_signal_ids") or [])

    prior_observations = _read_jsonl(observations_path)
    existing_observation_ids = {
        str(row.get("observation_id") or "") for row in prior_observations
    }
    new_observations = freeze_observations(
        opportunity_state,
        activation_at=activation_at,
    )
    appended_observation_count = 0
    for row in new_observations:
        if str(row.get("observation_id") or "") in existing_observation_ids:
            continue
        _append_jsonl(observations_path, row)
        prior_observations.append(row)
        existing_observation_ids.add(str(row.get("observation_id") or ""))
        appended_observation_count += 1

    prior_reg = _read_json(registrations_path)
    registration_map = {
        str(key): dict(value)
        for key, value in (prior_reg.get("registrations") or {}).items()
        if isinstance(value, Mapping)
    }

    for row in bind_ready_generations(
        ready_feed,
        prior_observations,
        activation_at=activation_at,
        baseline_signal_ids=baseline,
    ):
        registration_map.setdefault(str(row["signal_id"]), row)

    for signal_id, row in registration_map.items():
        signal_path = signal_dir / f"{signal_id}.json"
        signal = _read_json(signal_path)
        if not signal:
            continue
        if (
            str(signal.get("opportunity_id") or "") != str(row.get("opportunity_id") or "")
            or str(signal.get("generation_id") or "") != str(row.get("generation_id") or "")
        ):
            row["integrity_error"] = "SIGNAL_IDENTITY_MISMATCH"
            continue
        row["outcome"] = outcome_from_signal(signal)
        row["outcome_joined_at"] = _iso(now)

    registrations = sorted(
        registration_map.values(),
        key=lambda row: (str(row.get("ready_at") or ""), str(row.get("signal_id") or "")),
    )
    registry_payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "updated_at": _iso(now),
        "registrations": {
            str(row["signal_id"]): row
            for row in registrations
            if row.get("signal_id")
        },
    }
    _atomic_json(registrations_path, registry_payload)

    category_summary = summarize(registrations)
    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "activation_at": _iso(activation_at),
        "cohort": "FORWARD_ONLY_POST_ACTIVATION_CANONICAL_READY_WITH_CAUSAL_MOVER_V2",
        "observation_count": len(prior_observations),
        "new_observation_count": appended_observation_count,
        "registered_ready_count": len(registrations),
        "paper_signal_joined_count": sum(
            isinstance(row.get("outcome"), Mapping) for row in registrations
        ),
        "decisive_count": sum(
            bool((row.get("outcome") or {}).get("decisive")) for row in registrations
        ),
        "category_summary": category_summary,
        "classification_policy": {
            "EARLY_RANK_ACCELERATION": (
                "gainer_rank_1h<=20 AND gainer_state_1h in "
                "{NEW_GAINER,GAINER_ACCELERATING} AND change_1h_pct>0"
            ),
            "MATURE_GAINER": "gainer_rank_24h<=20 AND gainer_state_24h=GAINER_STABLE",
            "LOSER_RECOVERY": (
                "change_24h_pct<0 AND change_1h_pct>0 AND loser_rank_24h<=50 "
                "AND loser_rank_delta_24h<0"
            ),
            "WINDOW_ALIGNMENT": (
                "UP_1H_4H_24H / DOWN_1H_4H_24H / MIXED_1H_4H_24H / PARTIAL"
            ),
        },
        "forward_evaluation_policy": {
            "minimum_decisive_sample_for_first_review": MIN_DECISIVE_SAMPLE,
            "historical_backfill": False,
            "outcome_feedback_into_classification": "FORBIDDEN",
            "join_policy": "EXACT_OPPORTUNITY_THEN_EXACT_SIGNAL_GENERATION",
            "symbol_only_join": False,
            "promotion_decision": "NOT_PERFORMED",
        },
        **MUTATION_CONTRACT,
    }
    _atomic_json(state_root / "latest.json", result)
    _append_jsonl(state_root / "summary_history.jsonl", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--app-root",
        type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1"),
    )
    parser.add_argument("--state-root", type=Path)
    args = parser.parse_args()

    research = args.app_root / "research"
    state_root = args.state_root or research / "spot_v4_market_mover_forward_evidence_v1"
    opportunity_path = research / "spot_v4_unified_opportunity_v1" / "latest.json"
    ready_path = research / "spot_v4_canonical_bs_plan_ready_v1" / "ready_feed.json"
    signal_dir = research / "spot_v4_signal_dev_paper_v1" / "signals"

    if not opportunity_path.is_file():
        raise RuntimeError("MOVER_EVIDENCE_OPPORTUNITY_SOURCE_MISSING")
    if not ready_path.is_file():
        raise RuntimeError("MOVER_EVIDENCE_READY_SOURCE_MISSING")
    if not signal_dir.is_dir():
        raise RuntimeError("MOVER_EVIDENCE_SIGNAL_DIR_MISSING")

    result = run(
        opportunity_state=_read_json(opportunity_path),
        ready_feed=_read_json(ready_path),
        signal_dir=signal_dir,
        state_root=state_root,
        now=datetime.now(UTC),
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
