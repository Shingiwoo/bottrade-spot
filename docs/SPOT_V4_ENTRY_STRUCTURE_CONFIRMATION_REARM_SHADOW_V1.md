# Spot V4 Entry Structure Confirmation + Post-Invalid Rearm Shadow V1

## Status

`RESEARCH_ONLY / SHADOW_ONLY / FORWARD_ONLY`

This patch does **not** change Strategy Matrix V1, Entry Planner V1, canonical
READY, canonical STOP_FIRST, Telegram, paper execution, targets, risk, or live
orders.

## Why this exists

Forensic comparison of canonical forward `STOP_FIRST` cases found:

- 33 `STOP_FIRST` cases later recovered to +4% within 24h;
- 36 `STOP_FIRST` controls did not recover to +4% within 24h;
- proximity to 4H/6H/8H/1D/1W support was **not** a useful selector by itself;
- post-anchor structural reaction separated the cohorts more clearly.

Exploratory in-sample observations included:

- 15m BOS within 120m: 14 recovery vs 2 control;
- 15m reclaim of prior Entry within 240m: 18 vs 5;
- 15m EMA13 hold >=4 closed candles within 240m: 28 vs 17;
- 15m BOS + EMA13 hold4: 14 vs 1.

These values are **hypothesis generators only**. They are not production
accuracy claims and are not promoted as hard trading gates in V1.

## Core model

```text
HTF support / demand
        = location/context

5m reclaim / micro structure
        = early recovery observation

15m BOS + EMA13 acceptance
        = primary structural confirmation hypothesis

1H BOS
        = optional high-confidence confirmation
```

The architecture is deliberately reusable:

```text
INITIAL SETUP
    -> ENTRY_STRUCTURE_CONFIRMATION_V1
    -> Entry Planner shadow handoff

STOP_FIRST
    -> canonical position remains CLOSED
    -> POST_INVALID_WATCH
    -> ENTRY_STRUCTURE_CONFIRMATION_V1
    -> fresh-structure handoff
    -> NEW geometry required
    -> NEW execution invalidation required
```

## STOP_FIRST semantics

V1 explicitly forbids:

```text
STOP_FIRST -> BUY
```

Instead:

```text
STOP_FIRST
    -> CLOSED_STOP_FIRST
    -> POST_INVALID_WATCH
    -> wait for fresh structure
    -> handoff only after structural confirmation
```

The old stop is an anchor/context level only. It is not automatically reused
as the next stop, and the old Entry is not automatically reused as a direct
entry.

## Causal feature contract

The shared engine uses closed bars only and derives:

### 5m

- reclaim old stop;
- reclaim old Entry;
- micro BOS;
- EMA13 hold4/hold6;
- volume ratio at structural events.

### 15m

- reclaim old Entry;
- BOS;
- EMA13 hold4/hold6;
- event latency from the causal anchor;
- volume ratio at BOS / acceptance.

### 1H

- BOS as higher-level confirmation.

The first shadow hypothesis is:

```text
CORE_CONFIRMED_SHADOW
= 15m BOS <=120m
  AND
  15m EMA13 hold4 <=240m
```

Additional labels:

```text
CORE_RECLAIM_CONFIRMED_SHADOW
= CORE + 15m reclaim Entry <=240m

HIGH_CONFIDENCE_SHADOW
= CORE + 1H BOS
```

Again, these labels are forward-research annotations, not READY states.

## HTF support contract

4H/6H/8H/1D/1W support remains useful as **location/context**, but the forensic
control showed that support proximity alone cannot be a re-entry selector.
Therefore V1 does not implement:

```text
near HTF support -> READY
```

Existing causal geometry/S&R data may be carried into the record as context.

## Sources

### Initial entry

Only Entry Planner candidates whose `setup_detected_at` is after this shadow's
activation watermark are admitted. Existing historical plan attempts are not
backfilled.

### Post-invalid

Only canonical frozen paper snapshots with a natural `STOP_FIRST.event_at`
after the activation watermark are admitted. Existing historical STOP_FIRST
rows are not backfilled into the V1 shadow cohort.

## Handoff semantics

When a shadow candidate reaches core confirmation, the output is only:

```text
HANDOFF_PENDING_GEOMETRY_SHADOW
```

The consumer must still rebuild:

- current causal geometry;
- a new execution invalidation;
- room / target ladder;
- anti-chase / remaining-edge evidence;
- strategy/lane-specific Entry Plan.

No direct entry is produced by this module.

## Mutation contract

```text
EXECUTION_EFFECT=NONE
STRATEGY_MUTATION=NO
READY_MUTATION=NO
TELEGRAM_MUTATION=NO
PAPER_MUTATION=NO
LIVE_ORDER_CHANGE=NO
CANONICAL_STOP_FIRST_PRESERVED=YES
STOP_FIRST_IS_DIRECT_BUY=NO
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
```

## Acceptance

Before any promotion, forward unseen evidence must compare at minimum:

- initial Entry Planner candidate confirmation vs baseline outcome;
- post-invalid confirmation vs no-confirmation control;
- confirmation-before-+4 timing;
- direct-stop rate after a newly rebuilt plan;
- TP1 / +8 / +12 continuation;
- MFE / MAE;
- time from anchor -> confirmation -> new executable Entry.

No production threshold is justified by the 33/36 forensic cohort alone.
