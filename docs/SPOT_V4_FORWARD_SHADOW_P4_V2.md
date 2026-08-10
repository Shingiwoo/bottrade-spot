# SPOT V4 P4 forward pre-entry-frozen shadow V2

Status: research-only. Execution effect: `NONE`.

## Purpose

P0-P3 historical research established that:

- canonical READY/safety gates must remain unchanged;
- P1 numeric ranking is not proven and must not control execution or target depth;
- P2 preserves canonical TP1 while exposing meaningful post-TP1 continuation;
- P3 shows that staged runner policies deserve an unseen forward comparison,
  but the historical 15-generation cohort must not select a production winner.

P4 creates that unseen cohort. Every canonical READY generation is frozen
before outcome evidence is allowed to enter the record. Outcome settlement is
stored separately and can never rewrite the frozen source snapshot.

## Canonical source, cutover, and freshness

P4 reads the existing v3.3.35 shadow-acceptance files directly:

```text
shadow_acceptance_v3335/
  run_*/
    hasil_ready_signal_v3_3.json
```

The adapter is `scripts/spot_v4_ready_feed_adapter_p4_v1.py`.

An explicit UTC cutover is mandatory. A READY signal with `ready_at` before the
cutover is excluded even when its file is encountered after P4 deployment.
This prevents historical controls or already-observed outcomes from entering
the forward denominator.

Cutover alone is insufficient for a forward cohort: if P4 is down and restarts
hours later, a post-cutover READY may already have an outcome. Therefore the
operational adapter is also fail-closed on freshness:

```text
source READY file age <= 5 minutes by default
READY timestamp age    <= 10 minutes by default
```

A stale file is rejected as `STALE_READY_FILE_FOR_FORWARD_FREEZE`. A fresh file
that repeats an old READY is rejected as
`STALE_READY_SIGNAL_FOR_FORWARD_FREEZE`. P4 intentionally loses those samples
instead of backfilling potentially known outcomes. The recurring sidecar must
run more frequently than these windows.

For repeated appearances of one eligible signal id, the adapter emits only the
earliest canonical READY observation in that cycle. It whitelists pre-outcome
fields instead of copying the source wholesale.

P4 does not read `spot_paper_signal_research_v1` outcome state as its feed.

## Frozen snapshot

`freeze_ready_snapshot()` requires canonical `READY_SIGNAL` and complete:

- symbol and signal/generation identity;
- READY/trigger timestamp;
- entry reference and entry zone;
- structural invalidation;
- canonical TP1/targets;
- available point-in-time S/R, ATR, mode, impulse and leader evidence.

At freeze time it also builds the P2 V2 target ladder and stores the frozen P3
policy pack:

```text
TP1 fraction = 0.50
runner fraction = 0.50
fee assumption = 0.001 by default

PREVIOUS_MILESTONE_LOCK
HALF_REACHED_R_LOCK
QUARTER_REACHED_R_LOCK
```

The snapshot contains a source fingerprint and policy hash. Top-level outcome,
MFE/MAE, exit, runner-exit, settlement and PnL fields are rejected at freeze.
P1 ranking is not an input.

Frozen snapshots live under:

```text
<state-dir>/frozen/P4F-<snapshot-id>.json
```

They are create-once. Re-observing the exact same READY generation is an
idempotent duplicate even if the attempted `frozen_at` timestamp differs.
Source/policy/geometry drift for an existing snapshot id fails closed with
`IMMUTABLE_SNAPSHOT_COLLISION`.

## Settlement boundary

Use P4 V2 (`forward_shadow_v2.py` and
`spot_v4_forward_shadow_harness_p4_v2.py`), not the V1 settlement method.

V2 guarantees:

- pre-fill candles cannot create a trade stop;
- fill-bar high/low cannot resolve TP1/stop;
- a later bar touching TP1 and stop together is unresolved ambiguity;
- P3 runner replay sees only bars strictly after the canonical fill bar;
- an already-finalized/scored snapshot is never fetched or rewritten;
- each active snapshot fetch is bounded to its own
  `trigger -> min(now, trigger + horizon)` window;
- default 168h 5M fetch is bounded below 2500 rows.

Settlements are separate files:

```text
<state-dir>/settlements/P4F-<snapshot-id>.json
```

STOP_FIRST never activates a runner. TP1_FIRST activates each frozen P3 policy
under the same target ladder and policy parameters.

## Forward promotion metric

The policy summary is computed only from finalized/scored P4 settlements.
A policy-level research gate can become true only when all of the following are
met:

```text
forward trade count >= 50
net win rate >= 65%
profit factor >= 2.0
policy total net return > reference total net return
```

Passing that metric does **not** modify production. P4 always reports
`production_promotion_allowed=false`; executor integration requires a separate
review, paper-execution change set and acceptance cycle.

The full-exit-at-canonical-TP1-or-stop value remains a normalized reference for
this research comparison, not a claim about current production allocation.

## VPS validation 2026-08-10

Validated Git HEAD before recurring-collector work:

```text
9e9be592a775f776a0ea8f9d69693033a24d681e
```

Observed VPS result:

```text
P4 targeted regression = 28 passed in 0.95s
full repository         = 580 passed in 28.68s

FROZEN_SNAPSHOT_COUNT=0
SETTLEMENT_FILE_COUNT=0
FINALIZED_SCORED_SNAPSHOT_COUNT=0
FORWARD_DECISION=FORWARD_EVIDENCE_COLLECTION_CONTINUE
PRODUCTION_GATE_CHANGE=NO
```

Forward cutover was then fixed at:

```text
2026-08-10T14:00:17Z
```

First adapter observation correctly rejected the only pre-existing READY file:

```text
READY_FILE_COUNT=1
ELIGIBLE_READY_FILE_COUNT=0
CANONICAL_FORWARD_READY_COUNT=0
REJECTED_REASON_COUNTS={"STALE_READY_FILE_FOR_FORWARD_FREEZE":1}
```

The first harness cycle had zero freeze/settlement errors and zero historical
backfill. This is the expected clean start for the forward denominator.

## Recurring collector

The recurring orchestrator is:

```text
scripts/spot_v4_forward_shadow_collector_p4_v1.py
```

The cron-safe launcher is:

```text
scripts/run_spot_v4_forward_shadow_collector_p4_v1.sh
```

Operational cadence is intentionally split:

```text
collector/freeze cadence = every 2 minutes
READY file freshness     = 5 minutes
READY timestamp freshness= 10 minutes
settlement cadence        = every 15 minutes
new frozen snapshot       = immediate settlement attempt
```

Every collector cycle re-runs the canonical READY adapter and freeze path, so a
new READY is captured while still fresh. Market-data settlement is deferred
between its 15-minute intervals to avoid repeatedly downloading the whole
active 168h window every two minutes.

The collector uses a non-blocking `flock` so overlapping cron invocations are a
harmless `BUSY_SKIP`. It also creates:

```text
<state-dir>/CUTOVER_LOCK.json
<state-dir>/collector_status.json
<state-dir>/collector.log
```

`CUTOVER_LOCK.json` permanently binds the collector to the existing
`CUTOVER_AT`. Changing `CUTOVER_AT` later causes
`CUTOVER_IMMUTABILITY_VIOLATION` and a fail-closed cycle.

The launcher rotates `collector.log` at approximately 5 MiB and uses the
validated runtime virtualenv explicitly; it does not depend on interactive PATH
or shell working directory.

## Recurring collector validation

Validated activation Git HEAD:

```text
2185395f9a151d86baa2bb80576ae84c02a2b2ee
```

Observed VPS result:

```text
collector-specific tests = 7 passed
P4 regression            = 41 passed
full repository          = 593 passed
CRON_STATUS              = PASS
HEALTH                    = PASS
```

Managed cron block is installed exactly once:

```cron
# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR
*/2 * * * * /usr/bin/bash /home/bottrade-spot-sync/scripts/run_spot_v4_forward_shadow_collector_p4_v1.sh
# END SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR
```

Health evidence after activation:

```text
CYCLE_AT=2026-08-10T16:02:02.030864+00:00
CYCLE_AGE_MINUTES=0.01034
CUTOVER_AT=2026-08-10T14:00:17+00:00
FREEZE_REJECTED_COUNT=0
SETTLEMENT_ERROR_COUNT=0
FINALIZED_SCORED_SNAPSHOT_COUNT=0
VIOLATIONS=[]
PRODUCTION_GATE_CHANGE=NO
```

Recurring cadence was observed at approximately two minutes:

```text
15:58 UTC -> PASS
16:00 UTC -> PASS
16:02 UTC -> PASS
```

Settlement cadence remained independently throttled: after the settlement
attempt at 15:53 UTC, the 15:58/16:00/16:02 cycles correctly reported
`SETTLEMENT_INTERVAL_NOT_DUE`. A new frozen snapshot still forces immediate
settlement by contract.

As of this activation evidence, P4 status is:

```text
FORWARD_COLLECTION_ACTIVE=TRUE
FORWARD_COHORT_FINALIZED_COUNT=0
PRODUCTION_GATE_CHANGE=NO
```

No historical READY was admitted after cutover. The collector remains
research-only and is now in forward evidence accumulation mode.

## Operations

Health verifier:

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY="$TARGET/.venv/bin/python"

"$PY" "$GIT/scripts/check_spot_v4_forward_shadow_collector_health_p4_v1.py" \
  --state-dir "$TARGET/research/spot_v4_forward_shadow_p4_v2" \
  --max-cycle-age-minutes 6
```

Cron status:

```bash
bash "$GIT/scripts/install_spot_v4_forward_shadow_collector_cron_p4_v1.sh" check
```

Safe removal of only the managed P4 cron block:

```bash
bash "$GIT/scripts/install_spot_v4_forward_shadow_collector_cron_p4_v1.sh" remove
```

Do not reset `CUTOVER_AT`, delete `CUTOVER_LOCK.json`, or backfill stale READY
files. Evidence collection must continue from the locked cutover.

## Safety

P4 does not change canonical READY, risk cap, room, SMC, chase, Telegram,
production target construction, paper executor, live execution, or v3.3.35
acceptance state. Its writable scope is only the explicitly selected P4
research state directory.
