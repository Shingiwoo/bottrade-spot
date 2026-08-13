# SPOT V4 Generation-Scoped Rearm V2

## Status

```text
DEV_VERSION=4.0.0-dev.2
MODEL=SPOT_V4_GENERATION_REARM_V2
EXECUTION_EFFECT=NONE
CANONICAL_V3335_CHANGED=NO
PRODUCTION_GATE_CHANGE=NO
```

This change is shadow/research architecture only.  It does not alter canonical
v3.3.35 READY ownership, paper execution, Telegram READY ownership, risk caps,
minimum room, SMC thresholds or anti-chase thresholds.

## Why V2 exists

The completed 168h v3.3.35 acceptance was operationally healthy, but the retained
forward high-mover journal exposed a recall bottleneck before canonical READY.
The audit source contained 34,496 observations.  Using a unique-symbol
denominator for observations that later reached at least +20% forward movement,
66 symbols qualified.  Only ACT reached READY in that denominator; 42 symbols
had at least one observation where ARMED occurred before the observation's first
+4% forward milestone but no READY occurred.

Those counts are not hard-coded into V4.  They are re-derived by
`scripts/spot_v4_false_negative_cohort_audit_v1.py` from the append-only journal.

The audit also proved that `latest_primary_blocker` is mutable.  It is therefore
unsafe to interpret that field as the blocker that existed at an earlier
DISCOVERY/WATCH/ARMED checkpoint.

## Failure mode being corrected

V3.3.35 can correctly reject an individual trade plan and still miss a later
continuation because the old blocker remains attached to the opportunity
lineage.  Common examples in the evidence include room/resistance, EMA13, CVD,
initial-candle and risk blockers.

V4 changes the semantic unit of failure:

```text
macro lineage
  generation 1
    -> blocked trade plan
    -> immutable blocker snapshot
    -> historical / superseded

  generation 2 after fresh structure
    -> recompute all gates from current evidence
    -> WATCH / ARMED / V4_READY_CANDIDATE_SHADOW
```

A blocked generation is not revived.  A new generation is created from new
structure and is evaluated independently.

## Generation-scoped blocker contract

Implemented in:

```text
screener_v33/spot_v4/generation_rearm_v2.py
```

`make_blocker_snapshot()` freezes blocker attribution using:

```text
generation_id
stage
observed_at
blockers
primary_blocker
blocker_groups
snapshot_id
```

`append_blocker_snapshot()` is append-only.  A later stage cannot rewrite an
earlier blocker snapshot.

Recommended stage snapshots are:

```text
DISCOVERY
WATCH
ARMED
READY_ATTEMPT
TERMINAL
```

This replaces the analytical mistake of using one mutable
`latest_primary_blocker` as historical attribution.

## Fresh generation qualification

`evaluate_fresh_generation_rearm(prior, current)` requires a different generation
ID and newer evidence than the prior blocked/terminal generation.

A fresh generation must independently revalidate:

- fresh structure / structural reset;
- fresh base, higher low, structural pullback or accepted retest;
- EMA13 hold >=4 closed bars on 5M or 15M;
- continuation acceptance proxy;
- current trigger confirmation;
- support and support maturity;
- risk geometry and stop safety;
- SMC direction;
- market guard and data freshness;
- anti-chase;
- fresh resistance/room geometry;
- current-generation CVD confirmation.

The qualified state is only:

```text
V4_READY_CANDIDATE_SHADOW
```

It never creates `READY_SIGNAL`.

## Fresh room recomputation

V2 does **not** lower the existing minimum room policy.

```text
MIN_ROOM_PCT=4.0
```

For every fresh generation the room evidence must be explicitly recomputed.  A
prior `NEAREST_RESISTANCE_ROOM_BELOW_MIN` is historical evidence only.  If that
resistance was later broken and a fresh base forms, the new generation receives
new resistance geometry.

The new generation still fails closed if:

```text
room not recomputed
room evidence belongs to another generation
room evidence predates the new trigger
current room is invalid
room percentage is missing
room percentage <4%
```

Thus V4 improves recovery without relaxing room safety.

## CVD policy

A prior CVD blocker does not poison a new generation forever.  However, a
current-generation bearish CVD divergence remains a confirmation blocker unless
one of these is present:

```text
explicit CVD recovery
OR
buy-volume acceleration + fresh price acceptance
```

This is not a global CVD relaxation.  It makes CVD generation-scoped and requires
fresh confirming evidence before clearing it.

## Shadow states

```text
V4_REARM_NOT_APPLICABLE
V4_WAIT_FRESH_GENERATION
V4_WATCH_CONFIRMATION
V4_ARMED_SHADOW
V4_BLOCKED_CURRENT_GENERATION
V4_READY_CANDIDATE_SHADOW
```

No state above is canonical READY.

## False-negative cohort auditor

Run against the retained acceptance evidence with standard-library Python only:

```bash
TARGET="/home/coin_screener_v3_3_35_package"
GIT="/home/bottrade-spot-sync"
PY="$TARGET/.venv/bin/python"
JOURNAL="/mnt/spot/backup/acceptance/v3335_168h_final_20260812/core/forward_high_mover_v3335.jsonl"
OUT="/mnt/spot/ext/replay/spot_v4_false_negative_cohort_v1.json"

mkdir -p /mnt/spot/ext/replay

"$PY" \
  "$GIT/scripts/spot_v4_false_negative_cohort_audit_v1.py" \
  --journal "$JOURNAL" \
  --json-out "$OUT" \
  --high-mover-pct 20
```

The auditor classifies each unique eventual high mover by its best pre-+4%
lifecycle progress:

```text
READY_BEFORE_4
ARMED_BEFORE_4_MISSED_READY
WATCH_BEFORE_4_NO_ARMED
DISCOVERY_BEFORE_4_NO_WATCH
LATE_OR_MISSED_DISCOVERY
```

It deliberately labels `latest_primary_blocker` as snapshot-only and never
claims it was the historical blocker at the earlier stage.

## Acceptance strategy for V4

The new architecture should be judged in two steps.

First, replay/diagnostic validation must show that fresh generations recover
legitimate TUT/DODO/HMSTR/BICO-style continuation opportunities without using
stale room/blocker state.  HEI/HFT-style already-extreme entries must remain
protected by anti-chase and current safety geometry.

Second, genuinely forward frozen V4 shadow candidates must satisfy the existing
promotion floor before any canonical integration:

```text
>=50 finalized/scored forward trades
net win rate >=65%
profit factor >=2.0
positive net comparison vs current/reference management
```

Coverage improvement alone is not sufficient.

## Non-goals

V2 does not:

- lower room below 4%;
- raise v3.3.35 risk caps;
- weaken SMC direction requirements;
- weaken anti-chase;
- turn persistent acceptance into READY;
- execute orders;
- alter current P4 canonical READY feed;
- change the v3.3.35 runtime or frozen acceptance evidence.

A separate integration/promotion commit is required after forward evidence
passes the quality gate.
