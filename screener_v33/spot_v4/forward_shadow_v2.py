from __future__ import annotations

"""P4 V2 settlement and ledger idempotency hotfix.

The immutable freeze contract remains P4 V1.  V2 changes two boundaries only:

* post-TP1 runner replay receives bars strictly after the canonical fill bar,
  so pre-fill lows cannot be interpreted as trade stops;
* repeated observations of the exact same READY generation are idempotent even
  when the attempted freeze timestamp differs.  Source/policy/geometry drift
  for an existing snapshot id still fails closed.
"""

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4 import forward_shadow as v1
from screener_v33.spot_v4.lifecycle_v2 import (
    POLICIES,
    full_tp1_or_stop_benchmark,
    normalized_net_return_pct,
    replay_as_dict as runner_replay_as_dict,
    replay_post_tp1_runner,
)

VERSION = "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V2"
EXECUTION_EFFECT = "NONE"
COHORT_PROVENANCE = v1.COHORT_PROVENANCE


def _dedupe_identity(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "snapshot_id": snapshot.get("snapshot_id"),
        "symbol": snapshot.get("symbol"),
        "generation_id": snapshot.get("generation_id"),
        "trigger_at": snapshot.get("trigger_at"),
        "entry_reference": snapshot.get("entry_reference"),
        "entry_zone": snapshot.get("entry_zone"),
        "invalid_below": snapshot.get("invalid_below"),
        "canonical_tp1": snapshot.get("canonical_tp1"),
        "source_fingerprint": snapshot.get("source_fingerprint"),
        "policy_hash": snapshot.get("policy_hash"),
        "p2_target_ladder_hash": v1._sha256(snapshot.get("p2_target_ladder")),
    }


def write_frozen_snapshot(state_dir: Path, snapshot: Mapping[str, Any]) -> tuple[Path, bool]:
    """Persist once; identical re-observation is a harmless duplicate."""

    if not bool(snapshot.get("valid")):
        raise ValueError(f"cannot persist invalid snapshot: {snapshot.get('reason')}")
    path = Path(state_dir) / "frozen" / f"{snapshot['snapshot_id']}.json"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if _dedupe_identity(existing) != _dedupe_identity(snapshot):
            raise RuntimeError(f"IMMUTABLE_SNAPSHOT_COLLISION:{path}")
        return path, False
    return v1.write_frozen_snapshot(state_dir, snapshot)


def settle_frozen_snapshot(
    snapshot: Mapping[str, Any],
    bars: Iterable[Mapping[str, Any]],
    *,
    as_of: Any,
    horizon_hours: float = 168.0,
) -> dict[str, Any]:
    asof = v1._ts(as_of) or datetime.now(UTC)
    trigger = v1._ts(snapshot.get("trigger_at"))
    rows = v1._sorted_bars(bars)
    canonical = v1.resolve_canonical_path(snapshot, rows)
    horizon_end = trigger + timedelta(hours=max(1.0, float(horizon_hours))) if trigger else None
    horizon_complete = bool(horizon_end and asof >= horizon_end)
    entry = v1._float(snapshot.get("entry_reference"))
    stop = v1._float(snapshot.get("invalid_below"))
    tp1 = v1._float(snapshot.get("canonical_tp1"))
    ladder = snapshot.get("p2_target_ladder") if isinstance(snapshot.get("p2_target_ladder"), Mapping) else {}
    targets = ladder.get("targets", []) if isinstance(ladder, Mapping) else []
    pack = snapshot.get("policy_pack") if isinstance(snapshot.get("policy_pack"), Mapping) else {}
    policies = [str(item) for item in pack.get("policies", POLICIES)]
    fraction = float(pack.get("tp1_fraction", 0.50))
    fee_rate = float(pack.get("fee_rate", 0.001))

    result: dict[str, Any] = {
        "schema_version": v1.SCHEMA_VERSION,
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "snapshot_id": snapshot.get("snapshot_id"),
        "cohort_provenance": COHORT_PROVENANCE,
        "evaluated_at": asof.isoformat(),
        "horizon_hours": float(horizon_hours),
        "horizon_complete": horizon_complete,
        "canonical_resolution": canonical,
        "policy_hash": snapshot.get("policy_hash"),
        "frozen_source_fingerprint": snapshot.get("source_fingerprint"),
        "policies": {},
        "finalized": False,
        "scored": False,
        "runner_bar_scope": "STRICTLY_AFTER_CANONICAL_FILL_BAR",
    }
    if not canonical.get("resolved"):
        result["state"] = canonical.get("state")
        return result
    if entry is None or stop is None or tp1 is None:
        result["state"] = "INVALID_FROZEN_GEOMETRY"
        return result

    outcome = str(canonical.get("state") or "")
    benchmark = full_tp1_or_stop_benchmark(
        entry=entry,
        stop=stop,
        tp1=tp1,
        canonical_outcome=outcome,
        fee_rate=fee_rate,
    )
    result["benchmark"] = benchmark

    if outcome == "STOP_FIRST":
        for policy in policies:
            score = normalized_net_return_pct(
                entry=entry,
                stop=stop,
                tp1=tp1,
                canonical_outcome=outcome,
                runner_exit=None,
                tp1_fraction=fraction,
                fee_rate=fee_rate,
            )
            result["policies"][policy] = {
                "state": "NOT_ACTIVATED_STOP_FIRST",
                "runner": None,
                "score": score,
                "finalized": True,
            }
        result["state"] = "FINAL_STOP_FIRST"
        result["finalized"] = True
        result["scored"] = True
        return result

    fill_index = canonical.get("fill_bar_index")
    if not isinstance(fill_index, int):
        result["state"] = "FILL_INDEX_REQUIRED_FOR_RUNNER"
        return result
    post_fill_rows = rows[fill_index + 1 :]

    all_final = True
    for policy in policies:
        replay = replay_post_tp1_runner(
            post_fill_rows,
            entry=entry,
            stop=stop,
            targets=[dict(item) for item in targets if isinstance(item, Mapping)],
            policy=policy,
        )
        replay_dict = runner_replay_as_dict(replay)
        terminal_runner = replay.state == "RUNNER_LOCK_EXIT" or (
            replay.state == "WINDOW_END" and horizon_complete
        )
        policy_score = None
        if terminal_runner and replay.runner_exit_price is not None:
            policy_score = normalized_net_return_pct(
                entry=entry,
                stop=stop,
                tp1=tp1,
                canonical_outcome=outcome,
                runner_exit=replay.runner_exit_price,
                tp1_fraction=fraction,
                fee_rate=fee_rate,
            )
        if not terminal_runner:
            all_final = False
        result["policies"][policy] = {
            "state": replay.state,
            "runner": replay_dict,
            "score": policy_score,
            "finalized": terminal_runner,
        }

    result["finalized"] = all_final
    result["scored"] = bool(
        all_final
        and benchmark.get("scored")
        and all(
            isinstance(item.get("score"), Mapping)
            and item["score"].get("scored")
            for item in result["policies"].values()
        )
    )
    result["state"] = "FINALIZED" if result["finalized"] else "RUNNER_OPEN"
    return result


# Re-export the immutable ledger and cohort helpers unchanged where V2 does not
# strengthen semantics.
freeze_ready_snapshot = v1.freeze_ready_snapshot
outcome_fields_present = v1.outcome_fields_present
load_frozen_snapshots = v1.load_frozen_snapshots
resolve_canonical_path = v1.resolve_canonical_path
write_settlement = v1.write_settlement
summarize_forward_settlements = v1.summarize_forward_settlements

__all__ = [
    "COHORT_PROVENANCE",
    "freeze_ready_snapshot",
    "outcome_fields_present",
    "write_frozen_snapshot",
    "load_frozen_snapshots",
    "resolve_canonical_path",
    "settle_frozen_snapshot",
    "write_settlement",
    "summarize_forward_settlements",
]
