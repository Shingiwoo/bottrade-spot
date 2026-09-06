# Spot V4 Rise Profile Shadow V3

## Scope

`SPOT_V4_RISE_PROFILE_SHADOW_V3` is a research-only companion to Rise Profile V1/V2.
It does not mutate Strategy Matrix, READY, paper positions, Telegram, targets, execution,
or live Binance orders.

V1 and V2 remain active controls and their forward cohorts are not reset or backfilled.

## Forensic reason for V3

Two separate findings motivated V3.

### 1. Context-lag race, not a missing rise profile

Several forward V2 detections were frozen as `DATA_INCOMPLETE` because relative-strength
and macro fields were missing when V2 ran. The exact Macro Context rows later arrived only
seconds after V2 froze the detections.

Observed examples included NMR, IOST, GMX and RSR. Once their exact point-in-time macro rows
were available, they mapped into existing profiles such as `MAJOR_MOVER_CANDIDATE`,
`SWING_EXPANSION` and `CONTINUATION_TREND`. Therefore V3 must not invent a new profile merely
because Macro Context was late.

V3 introduces a bounded `CONTEXT_PENDING` state in the runner. A detection with complete
local facts but only macro/RS fields missing may wait up to 12 minutes for an exact
`detection_id` Macro Context row. The delayed row may be used only when its underlying source
timestamps are at or before the original detection time. Registration time itself may be
later. This is event-time recovery, not outcome backfill.

If the context does not arrive within the bounded window, the detection is frozen as
`DATA_INCOMPLETE`/timeout. Frozen forward registrations remain immutable.

### 2. New candidate profile: EARLY_BASE_IGNITION

After complete Macro Context was applied, a small residual false-negative cluster remained.
TKO, RSR and HOT shared the following point-in-time pattern:

- local EMA persistence had not started (`ema5_hold <= 1`, `ema15_hold <= 1`);
- price was not yet above EMA13 on the closed 5m state;
- move consumed from checkpoint was still approximately -1% to +2%;
- price remained about 1% to 5% below the previous 1H high;
- 1H return was weak/resetting (-3% to 0%);
- 4H relative strength versus BTC was non-negative but still weak (0 to +1pp).

Historical forensic seed:

- N = 3 terminal detections;
- +4 hit = 3/3;
- +8 hit = 0/3.

This is an in-sample research seed only. It is not proof of production edge.

V3 names the candidate profile:

`EARLY_BASE_IGNITION`

Entry model:

`PERSISTENT_BASE_WATCH_MICRO_RECLAIM_BOS_RETEST`

Detection itself is never executable. The candidate must remain under persistent watch and
requires future causal reclaim/BOS/retest geometry before any future entry system may use it.

The intended movement class is currently small/early expansion (+4 to <8) unless forward
evidence proves otherwise.

## Classifier precedence

V3 preserves every V2 decision except V2 `NO_EDGE_UNCLASSIFIED`.

```text
V2 valid profile
  -> preserve

V2 DATA_INCOMPLETE
  -> preserve in classifier
  -> runner may hold CONTEXT_PENDING before freeze when only macro/RS is missing

V2 NO_EDGE
  -> evaluate EARLY_BASE_IGNITION
  -> otherwise remain NO_EDGE
```

## Context-lag contract

A late Macro Context row is eligible only when:

- exact `detection_id` join;
- `context_complete=true`;
- relative-strength context complete;
- BTC context complete;
- coin closed-bar cutoff <= detection time;
- BTC closed-bar cutoff <= detection time;
- USDT.D sample time, when present, <= detection time.

Outcome/MFE/MAE never participate in the decision.

## Safety contract

```text
EXECUTION_EFFECT=NONE
V1_SHADOW_MUTATION=NO
V2_SHADOW_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PROFILE_ASSIGNMENT_USES_OUTCOME=NO
HISTORICAL_BACKFILL=NO
MARKET_FETCH=NO
```

## Acceptance

V3 must remain shadow-only until forward evidence exists.

`EARLY_BASE_IGNITION` starts with `WAIT_SAMPLE` because N=3 is insufficient for promotion.
No threshold or production policy may be changed from this historical seed alone.
