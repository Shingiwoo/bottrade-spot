#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.independent_leader_cycle_shadow_v2 import (
    cycle as independent_leader_cycle,
)

from screener_v33.spot_v4.unified_attention_sonar_v1 import (
    MODEL,
    build_snapshot,
    extract_fresh_rotation_market_prices,
    extract_micro_sonar_market_prices,
    summarize_legacy_monitoring,
    summarize_mover_registrations,
    update_forward_tracker,
    update_forward_tracker_v2,
)


def load_json(path: Path | None) -> Mapping[str, Any]:
    if path is None or not path.is_file():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, Mapping) else {}


def load_fresh_json(
    path: Path | None,
    *,
    max_age_minutes: float = 3.0,
    now: datetime | None = None,
) -> Mapping[str, Any]:
    value = load_json(path)
    if not value:
        return {}
    raw = value.get("evaluated_at")
    try:
        stamp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return {}
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    ref = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    age_min = (ref - stamp.astimezone(timezone.utc)).total_seconds() / 60.0
    if age_min < 0 or age_min > max_age_minutes:
        return {}
    return value


def load_jsonl(path: Path | None) -> Iterable[Mapping[str, Any]]:
    if path is None or not path.is_file():
        return []
    rows: list[Mapping[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, Mapping):
                rows.append(value)
    return rows


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    """Atomically replace a JSON snapshot; clean only this attempt's temp on error.

    SIGKILL or power loss can still strand a temp file. Historical orphan
    recovery is a separate operation, never performed by this writer.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    temp: Path | None = None
    try:
        # Same directory/filesystem as destination for os.replace() atomicity.
        # NamedTemporaryFile provides exclusive, unique names even among threads.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp = Path(handle.name)
            handle.write(serialized)
        os.replace(temp, path)
    except BaseException:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                # Keep the original write/replace error as the failure cause.
                # The separate recovery workflow handles residual temp files.
                pass
        raise


def append_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
            count += 1
    return count


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--unified-latest", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--latest", type=Path, required=True)
    p.add_argument("--events", type=Path, required=True)
    p.add_argument("--pulse-events", type=Path)
    p.add_argument("--forward-state", type=Path)
    p.add_argument("--forward-latest", type=Path)
    p.add_argument("--forward-v2-state", type=Path)
    p.add_argument("--forward-v2-latest", type=Path)
    p.add_argument("--legacy-events", type=Path)
    p.add_argument("--mover-registrations", type=Path)
    p.add_argument("--fresh-rotation-latest", type=Path)
    p.add_argument("--micro-sonar-latest", type=Path)
    p.add_argument("--audit-output", type=Path)
    p.add_argument("--independent-leader-shadow-root", type=Path)
    p.add_argument("--unified-market-context-latest", type=Path)
    p.add_argument("--disable-independent-leader-shadow", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    unified = load_json(args.unified_latest)
    if not unified:
        print("ERROR=UNIFIED_OPPORTUNITY_UNAVAILABLE")
        return 2

    state_root = args.state.parent
    pulse_events_path = args.pulse_events or (state_root / "pulse_events.jsonl")
    forward_state_path = args.forward_state or (state_root / "forward_state.json")
    forward_latest_path = args.forward_latest or (state_root / "forward_latest.json")
    forward_v2_state_path = args.forward_v2_state or (state_root / "forward_v2_state.json")
    forward_v2_latest_path = args.forward_v2_latest or (state_root / "forward_v2_latest.json")

    fresh_rotation = load_json(args.fresh_rotation_latest)
    micro_sonar = load_fresh_json(args.micro_sonar_latest)
    prior_state = load_json(args.state)
    snapshot, state, raw_events, pulse_events = build_snapshot(
        unified,
        prior_state=prior_state or None,
        market_mover_payload=fresh_rotation or None,
        micro_sonar_payload=micro_sonar or None,
    )

    # Same cycle, no additional process, API request, timer, READY or BE mutation.
    # Isolated failure cannot interrupt existing Unified Sonar output publishing.
    if not args.disable_independent_leader_shadow:
        shadow_root = args.independent_leader_shadow_root or (
            state_root.parent / "spot_v4_independent_leader_cycle_shadow_v2"
        )
        market_context_path = args.unified_market_context_latest or (
            state_root.parent / "spot_v4_unified_market_context_v1" / "latest.json"
        )
        try:
            independent_snapshot, independent_state = independent_leader_cycle(
                fresh_rotation,
                load_json(market_context_path),
                sonar=snapshot,
                state=load_json(shadow_root / "forward_state.json"),
            )
            atomic_json(shadow_root / "latest.json", independent_snapshot)
            atomic_json(shadow_root / "forward_state.json", independent_state)
            print(
                "INDEPENDENT_LEADER_SHADOW="
                + str(independent_snapshot["registered_this_cycle"])
                + ":"
                + independent_snapshot["btc_alignment"]["status"]
            )
        except Exception as exc:
            # Optional shadow is fault-isolated: do not break canonical Sonar publishing.
            print("INDEPENDENT_LEADER_SHADOW_DEGRADED=" + type(exc).__name__)


    market_prices, market_price_observed_at = extract_fresh_rotation_market_prices(
        fresh_rotation
    ) if fresh_rotation else ({}, None)
    micro_prices, micro_price_observed_at = extract_micro_sonar_market_prices(
        micro_sonar
    ) if micro_sonar else ({}, None)

    prior_forward_state = load_json(forward_state_path)
    forward_snapshot, forward_state = update_forward_tracker(
        snapshot,
        pulse_events,
        prior_state=prior_forward_state or None,
        owned_prior_state=True,  # exclusively owned JSON from load_json()
        market_prices=market_prices,
        market_price_observed_at=market_price_observed_at,
    )
    prior_forward_v2_state = load_json(forward_v2_state_path)
    forward_v2_snapshot, forward_v2_state = update_forward_tracker_v2(
        snapshot,
        pulse_events,
        prior_state=prior_forward_v2_state or None,
        owned_prior_state=True,  # exclusively owned JSON from load_json()
        micro_prices=micro_prices,
        micro_price_observed_at=micro_price_observed_at,
        market_prices=market_prices,
        market_price_observed_at=market_price_observed_at,
        activation_git_sha=(
            os.environ.get("SPOT_V4_DEPLOY_SHA")
            or os.environ.get("GIT_SHA")
        ),
    )

    atomic_json(args.latest, snapshot)
    atomic_json(args.state, state)
    atomic_json(forward_latest_path, forward_snapshot)
    atomic_json(forward_state_path, forward_state)
    atomic_json(forward_v2_latest_path, forward_v2_snapshot)
    atomic_json(forward_v2_state_path, forward_v2_state)
    raw_event_count = append_jsonl(args.events, raw_events)
    pulse_event_count = append_jsonl(pulse_events_path, pulse_events)

    audit = {
        "model": f"{MODEL}_EVIDENCE_AUDIT",
        "schema_version": snapshot.get("schema_version"),
        "evaluated_at": snapshot["evaluated_at"],
        "legacy_monitoring": (
            summarize_legacy_monitoring(load_jsonl(args.legacy_events))
            if args.legacy_events
            else {"status": "NOT_PROVIDED"}
        ),
        "market_mover_forward": (
            summarize_mover_registrations(load_json(args.mover_registrations))
            if args.mover_registrations
            else {"status": "NOT_PROVIDED"}
        ),
        "sonar_forward_outcome": {
            "legacy_v1_counts": forward_snapshot.get("counts"),
            "causal_v2_counts": forward_v2_snapshot.get("counts"),
            "counts": forward_v2_snapshot.get("counts"),
            "milestone_counts": forward_snapshot.get("milestone_counts"),
            "market_price_rows": len(market_prices),
            "market_price_observed_at": market_price_observed_at,
            "selection_uses_outcome": False,
            "new_binance_request": False,
            "micro_sonar_source_available": bool(micro_sonar),
            "micro_sonar_source_model": micro_sonar.get("model") if micro_sonar else None,
        },
        "limitations": [
            "LEGACY_STAGE_EVENTS_HAVE_NO_FORWARD_10PCT_20PCT_MAGNITUDE_FIELDS",
            "RESEARCH_V0_WEIGHTS_ARE_NOT_PROMOTION_AUTHORITY",
            "FORWARD_PRICE_USES_EXISTING_FRESH_ROTATION_MARKET_MOVER_BOARD_WITHOUT_NEW_FETCH",
            "NO_CANONICAL_READY_OR_ADMISSION_MUTATION",
        ],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    if args.audit_output:
        atomic_json(args.audit_output, audit)

    print(f"MODEL={MODEL}")
    print(f"ROWS={snapshot['counts']['total']}")
    print(f"WATCH={snapshot['counts']['watch']}")
    print(f"BUILDING={snapshot['counts']['building']}")
    print(f"ARMED={snapshot['counts']['armed']}")
    print(f"IGNITION={snapshot['counts']['ignition']}")
    print(f"PULSE_QUALIFIED={snapshot['counts']['pulse_qualified']}")
    print(f"NEW_EVIDENCE_TRANSITIONS={raw_event_count}")
    print(f"NEW_PULSE_EVENTS={pulse_event_count}")
    print(f"FORWARD_REGISTRATIONS={forward_snapshot['counts']['registrations']}")
    print(f"FORWARD_HIT_5PCT={forward_snapshot['counts']['hit_5pct']}")
    print(f"FORWARD_HIT_10PCT={forward_snapshot['counts']['hit_10pct']}")
    print(f"FORWARD_HIT_20PCT={forward_snapshot['counts']['hit_20pct']}")
    print("FORWARD_MILESTONES=" + json.dumps(forward_snapshot.get("milestone_counts") or {}, sort_keys=True))
    print(f"FORWARD_MARKET_PRICE_ROWS={len(market_prices)}")
    print(f"FORWARD_V2_REGISTRATIONS={forward_v2_snapshot['counts']['pulse_registrations']}")
    print(f"FORWARD_V2_WAIT_SOURCE={forward_v2_snapshot['counts']['wait_source_current']}")
    print(f"FORWARD_V2_RESOLVED_180M={forward_v2_snapshot['counts']['resolved_180m']}")
    print(f"LATEST={args.latest}")
    print(f"STATE={args.state}")
    print(f"FORWARD_LATEST={forward_latest_path}")
    print(f"FORWARD_V2_LATEST={forward_v2_latest_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
