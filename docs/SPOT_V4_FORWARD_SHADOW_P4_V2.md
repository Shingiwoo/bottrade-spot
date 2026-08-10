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

## Initial validation

After checking out the exact P4 commit, run:

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY="$TARGET/.venv/bin/python"

cd "$GIT"

"$PY" -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_v4_forward_shadow_p4_v2.py \
  tests/test_spot_v4_forward_shadow_harness_p4_v2.py \
  tests/test_spot_v4_ready_feed_adapter_p4_v1.py
```

Then run the full repository regression before activating a forward cutover.

## Empty-state smoke

This touches only the P4 research directory:

```bash
"$PY" "$GIT/scripts/spot_v4_forward_shadow_harness_p4_v2.py" \
  --action summary \
  --target "$TARGET" \
  --state-dir "$TARGET/research/spot_v4_forward_shadow_p4_v2"
```

Expected before activation:

```text
FROZEN_SNAPSHOT_COUNT=0
SETTLEMENT_FILE_COUNT=0
FINALIZED_SCORED_SNAPSHOT_COUNT=0
PRODUCTION_GATE_CHANGE=NO
```

## First forward cycle

Choose one fixed UTC cutover **after** validation. Never move it backwards and
never backfill older READY signals.

```bash
CUTOVER="<UTC timestamp chosen after validation>"
STATE="$TARGET/research/spot_v4_forward_shadow_p4_v2"
FEED="$STATE/ready_feed.json"

mkdir -p "$STATE"

"$PY" "$GIT/scripts/spot_v4_ready_feed_adapter_p4_v1.py" \
  --shadow-root "$TARGET/shadow_acceptance_v3335" \
  --cutover-at "$CUTOVER" \
  --max-ready-file-age-minutes 5 \
  --max-ready-age-minutes 10 \
  --output "$FEED" \
  --summary-out "$STATE/adapter_summary.json"

"$PY" "$GIT/scripts/spot_v4_forward_shadow_harness_p4_v2.py" \
  --action run-once \
  --target "$TARGET" \
  --state-dir "$STATE" \
  --ready-feed "$FEED" \
  --horizon-hours 168 \
  --tp1-fraction 0.50 \
  --fee-rate 0.001 \
  --extension-cap-pct 150 \
  --json-out "$STATE/latest_summary.json"
```

The first cycle may legitimately freeze zero signals if no new canonical READY
appears after the cutover. Do not schedule the recurring cycle until this first
adapter/freeze/settlement run has been inspected for immutable snapshot
integrity and zero settlement errors. A later recurring interval must remain
well inside the 5-minute file freshness window.

## Safety

P4 does not change canonical READY, risk cap, room, SMC, chase, Telegram,
production target construction, paper executor, live execution, or v3.3.35
acceptance state. Its writable scope is only the explicitly selected P4
research state directory.
