# Spot V4 R4 Exact Forward Outcome Adjudicator V1

Date: 2026-09-28

Status: **ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS**

## Purpose

R4 creates the promotion-compatible outcome plane for corrected Strategy identity. It observes only exact immutable Canonical READY plans whose Strategy origin and owner are proven by R1-R3.

## Accepted implementation

```text
PR #461
deploy SHA = 10d8a54cf407e7d4bd29dfba45ed3773a87fb5de
script SHA256 = b9479942a8950881b99cf817c155969fa0ad78d83b71c2d47b55a4d1226ace68
runtime hash parity = PASS
focused tests = 39 / 39 PASS
broader suite = 85 / 85 PASS
```

Runtime:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_r4_exact_forward_outcome_adjudicator_v1.py
```

State:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r4_exact_forward_outcome_adjudicator_v1
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r4_exact_forward_outcome_adjudicator_v1/R4_DEPLOYMENT_RECEIPT.txt
```

## Exact-plan registration gate

A registration is created only when all three planes agree:

```text
R3 exact Strategy owner
R2 READY_EXACT_LINEAGE
Canonical READY immutable signal
```

R4 verifies:

```text
signal_id
opportunity_id
generation_id
generation_instance_id
market_context_id
entry_plan_id
canonical lane
canonical plan_hash
canonical READY immutable=true
```

The complete Canonical READY plan is re-hashed before settlement. Any mismatch fails closed and cannot create a decisive outcome.

## Frozen geometry

Only immutable Canonical READY geometry is used:

```text
decision_at
entry_reference
structural_stop
TP1
```

R4 does not reconstruct targets from later market data and does not consume PAPER execution outcomes.

## Outcome schema

The only adjudication states are:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
WAIT_MATURITY
```

Rules for LONG Spot plans:

```text
high >= TP1 and low > SL -> TP1_FIRST
low <= SL and high < TP1 -> STOP_FIRST
high >= TP1 and low <= SL in same eligible closed 1m -> AMBIGUOUS
no first touch -> WAIT_MATURITY
```

Only `TP1_FIRST` and `STOP_FIRST` are decisive.

Legacy PAPER `TP1 / INVALID / WAIT` is never read. In particular:

```text
INVALID != STOP_FIRST
```

## Decision-time causal boundary

The candle containing `decision_at` is excluded because part of its high/low may precede the decision.

The first eligible market evidence is the first full closed `1m` candle after the decision candle.

This mirrors the existing exact-plan policy of excluding the fill/decision bar from terminal evidence rather than inventing intrabar ordering.

## No invented maturity horizon

The R4 canonical handoff defines `WAIT_MATURITY` but does not specify a fixed terminal horizon. R4 therefore does not invent 24h, 48h, or another timeout.

```text
forced_maturity_horizon = null
```

A non-terminal exact plan remains `WAIT_MATURITY` until first-touch evidence becomes terminal.

## Binance evidence contract

Official Binance Spot documentation was rechecked on 2026-09-28.

R4 uses:

```text
GET /api/v3/klines
interval = 1m
limit <= 1000
timeZone = 0
only fully closed candles
```

The official contract identifies klines by open time and returns explicit close time. Current documented request weight is 2 and maximum limit is 1000.

R4 requires contiguous 1m bars. A missing first bar, internal sequence gap, parse error, API error, or exact identity error fails closed and cannot create a decisive terminal result.

## Request budget

```text
max candidates / cycle = 4
request weight / kline call = 2
max added request weight / cycle = 8
cron = every 5 minutes with flock
```

A pending path longer than one API page advances incrementally using the persisted exact closed-candle cursor. Terminal artifacts are immutable.

## R4 activation boundary

```text
activated_at = 2026-09-28T03:04:39.708076Z
```

Promotion eligibility is determined before outcome observation:

```text
decision_at >= R4 activated_at -> promotion_cohort_eligible=true
decision_at <  R4 activated_at -> PRE_R4_ACTIVATION_VALIDATION_ONLY
```

Outcome cannot change this eligibility flag.

## First exact validation row

The existing ACMUSDT exact plan predates R4 activation and is validation-only:

```text
signal_id = BSP-763f4dfd54688048ab485ede
owner = FAST_PULLBACK
origin_primary_strategy = PULLBACK
entry = 0.290
SL = 0.284
TP1 = 0.302
promotion_cohort_eligible = false
outcome_state = WAIT_MATURITY
processed closed 1m bars at first runtime = 119
MFE = +3.10344828%
MAE = -1.37931034%
cycle errors = 0
```

This signal is useful only to validate R4 plumbing and must remain excluded from R5 promotion evidence.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
LEGACY_PAPER_OUTCOME_READ=false
INVALID_RELABELLED_AS_STOP_FIRST=false
OUTCOME_FEEDBACK_TO_STRATEGY=false
HISTORICAL_ROWS_COUNT_AS_FORWARD_PROMOTION_EVIDENCE=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

## Next exact task

```text
R5_REBUILD_FORWARD_PROMOTION_COHORT_V1
INITIALIZE_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1_POST_R4_CUTOVER
```

R5 starts fresh. It may count only post-R4 activation exact plans carrying corrected R1 origin, R2 exact lineage, R3 deterministic owner, and R4 exact-plan terminal state. The 2,140 historical anchors and every pre-R4 validation registration remain excluded from forward promotion evidence.

## Natural scheduler verification

The first natural cron cycle after activation completed successfully:

```text
observed_at = 2026-09-28T03:05:01.891836Z
status = PASS_R4_FORWARD_OUTCOME
new_registration_count = 0
cycle_error_count = 0
registration_count = 1
promotion_cohort_eligible = 0
pre_activation_validation = 1
current outcome = WAIT_MATURITY
```

This confirms that the scheduled path respects the immutable R4 activation boundary and does not duplicate already-frozen registrations.

