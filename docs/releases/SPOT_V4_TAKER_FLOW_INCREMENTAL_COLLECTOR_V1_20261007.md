# Spot V4 — Taker Flow Incremental Collector V1

Status: **SOURCE + RUNTIME BACKFILL VALIDATED / CONTINUOUS CYCLE PENDING**

Date: **2026-10-07**

## 1. Incident

The taker-flow forward cohort was activated on:

```text
2026-10-05T13:16:30.476482790Z
```

By 2026-10-07 the Canonical READY feed contained:

```text
total READY rows = 2438
post-watermark READY rows = 208
```

but the taker-flow causal state still contained only:

```text
Causal Snapshot V1.1 rows = 2
forward evaluator joined rows = 2
```

Therefore the low cohort count was not caused by lack of market opportunities.
It was a collection-gap defect.

## 2. Root cause

The existing runner:

```text
scripts/spot_v4_causal_feature_snapshot_v1.py
```

was a bounded rebuild tool.

Each invocation:

```text
select newest --max-signals rows
-> rebuild snapshots
-> overwrite feature_snapshots.jsonl
```

It had no incremental preservation contract and no persistent post-watermark
missing-identity selection.

The two activation smoke rows therefore remained the only cohort rows after the
manual activation workflow stopped.

## 3. Repair

Add opt-in incremental collection:

```text
--incremental
--activation-at <ISO8601>
--selection-order oldest|newest
--max-signals N
--runtime-max-sec N
```

Incremental semantics:

```text
existing validated exact snapshots
        +
Canonical READY feed
        ↓
exclude decision_at < activation_at
        ↓
exclude exact identities already collected
        ↓
fail closed on same-signal identity drift
        ↓
fetch only missing anchors
        ↓
append successful immutable snapshots
        ↓
atomic dataset replacement
```

The snapshot schema remains:

```text
SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0
```

Collector metadata is:

```text
SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_COLLECTOR_V1@1.0.0
```

## 4. Exact identity

A collected snapshot is keyed by:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
decision_at
```

The collector rejects:

```text
same signal_id + different exact identity
duplicate existing exact identity
duplicate merged exact identity
existing invalid snapshot
pre-activation READY anchor
```

This prevents silent replacement of one generation by another.

## 5. Causality

The repair does not change the causal feature model.

For every missing READY row the runner still reconstructs Binance Spot bars
using the row's immutable historical:

```text
decision_at
```

and only bars with:

```text
close_time <= decision_at
```

may enter the feature snapshot.

No current-price substitution is introduced.

## 6. Binance contract

The latest official Binance Spot API documentation was rechecked on 2026-10-07.

The existing source remains:

```text
GET /api/v3/klines
```

with:

```text
symbol
interval
startTime
endTime
limit <= 1000
```

and the response continues to expose quote asset volume and taker-buy quote
asset volume used by the existing taker-flow evidence model.

No new endpoint or data owner is introduced.

## 7. SOP boundary

The canonical Library SOP remains:

```text
SOP-ANALISIS-CRYPTO-v2.1.md
```

and keeps the hierarchy:

```text
Technical = direction
Flow = fuel/evidence
Market regime = filter
```

Therefore this collector only repairs evidence capture. It does not promote
flow into canonical BUY/READY authority.

## 8. Safety

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = NO

new scheduler = NO
new market-data endpoint = NO

Discovery mutation = NO
Lane mutation = NO
Strategy/Profile mutation = NO
Entry mutation = NO
Qualification mutation = NO
Target/Exit mutation = NO

READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO
```

## 9. Validation

Exact branch collector-specific deterministic tests:

```text
incremental missing identity = PASS
already-collected preservation = PASS
activation cutoff = PASS
identity drift fail-closed = PASS
existing signal collision fail-closed = PASS
merge ordering = PASS
duplicate exact merge fail-closed = PASS

collector-specific tests = 6 / 6 PASS
py_compile = PASS
```

The VPS system Python does not contain pytest/pandas, so the complete
flow/causal/evaluator regression is delegated to the repository targeted CI,
which installs those dependencies.

## 10. Runtime acceptance plan

After source merge:

```text
deploy exact merged SHA
backup current 2-row forward cohort
run incremental collection:
  activation_at = 2026-10-05T13:16:30.476482790Z
  selection_order = oldest
  existing rows preserved
  missing rows only
  bounded runtime
repeat if required until remaining_missing_count = 0
refresh A2 NEW_ANCHORS_ONLY if exact outcomes are missing
rerun Taker Flow Forward Evaluator V1
verify:
  joined rows materially > 2
  exact identity exclusions understood
  mature-complete 6H cohort counted
```

No threshold tuning or promotion is allowed during this backfill.


## 11. Runtime backfill closeout

Exact merged/deployed SHA:

```text
1854c20d152039eb09d0406dfc5f1092b2371ff2
```

Backfill result:

```text
initial causal rows = 2

batch 1:
new = 102
published total = 104
errors = 0
runtime budget exhausted = true

batch 2:
new = 107
published total = 211
remaining missing = 0
errors = 0
runtime budget exhausted = false
```

A2 exact coverage was refreshed for the newest missing identities using the
existing bounded `NEW_ANCHORS_ONLY` mode.

Final evaluator:

```text
joined = 211
exclusions = {}
6H mature = 181

TURNING_BUY 6H mature = 5 / 30
CONTROL 6H mature = 176
promotion authorized = false
```

The historical collection gap is closed.

Continuous collection is handled separately by
`SPOT_V4_TAKER_FLOW_FORWARD_CYCLE_V1`.
