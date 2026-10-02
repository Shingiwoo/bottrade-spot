# Spot V4 R4 Exact Forward Outcome Adjudicator V1

Date: 2026-09-28

Status: **ACTIVE_FORWARD_SHADOW · R1 WAIT-OWNER BOUNDARY FIX PRODUCTION ACTIVE / NATURAL CYCLE PASS**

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


## R1 — R3 waiting-owner boundary repair — 2026-09-30

### Runtime defect

R4 was repeatedly reporting two fail-closed cycle errors:

```text
R4_FORWARD_OUTCOME_WITH_FAIL_CLOSED_ERRORS
cycle_error_count = 2
error = R3_OWNER_NOT_RESOLVED
```

The affected signals were not corrupted exact owners. Current R3 forward state
showed 13 rows:

```text
OWNER_RESOLVED_RESEARCH_ONLY = 11
WAIT_EXACT_LANE_ORIGIN       = 2
```

The two waiting rows had:

```text
owner_cell                  = null
origin_primary_strategy     = null
promotion_semantics_eligible = false
```

This is a valid R3 waiting state: the canonical FAST lane had no exact-lane
origin candidate even though a MEDIUM_PULLBACK origin match existed. R3 must
not fall back across lanes merely to force an owner.

### Root cause

`ensure_registrations()` sent every R3 row without an existing registration
into `freeze_registration()`. The latter correctly rejects non-resolved owners,
but R4 then misclassified a normal upstream WAIT state as a producer error on
every five-minute cycle.

### Repair

R4 now distinguishes the R3 contract states before exact registration:

```text
RESOLVED:
  OWNER_RESOLVED_RESEARCH_ONLY
  OWNER_RESOLVED_MOMENTUM_SEMANTICS_BLOCKED

WAIT / not yet registration-eligible:
  WAIT_CANONICAL_LANE
  WAIT_EXACT_LANE_ORIGIN
  WAIT_COMPLETE_ORIGIN_EVIDENCE
```

Known R3 WAIT rows are skipped before registration and surfaced as:

```text
r3_waiting_owner_count
r3_waiting_owner_status_counts
r3_waiting_owner_is_error = false
```

Unknown or malformed R3 owner statuses are **not** skipped; they still enter
the fail-closed validation path and produce `R3_OWNER_NOT_RESOLVED`.

Exact identity, plan-hash, canonical READY, geometry, lane, first-touch,
decision-candle exclusion, and promotion-eligibility gates are unchanged.

### Live-source boundary replay before deployment

Using the current persisted R3/R2/Canonical READY sources in an isolated temp
state root:

```text
resolved registrations frozen = 11
known waiting owners skipped  = 2
source-chain errors           = 0
waiting statuses              = {WAIT_EXACT_LANE_ORIGIN: 2}
```

Targeted/downstream validation:

```text
R4 direct tests                         = 19/19 PASS
R4 + R4.1 + R5 + Evidence Registry     = 52 zero-arg tests PASS
live-source boundary replay             = PASS
py_compile                              = PASS
git diff --check                        = PASS
```

### Binance compatibility recheck

Binance's current Spot REST documentation is now organized under
`/en/docs/products/spot/rest-api`. It still lists `https://api.binance.com`
as a valid Spot REST base endpoint and recommends
`https://data-api.binance.vision` for public-market-data-only usage.

R1 does not change the R4 endpoint, request budget, kline interval, candle
boundary, or network behavior. Any base-endpoint migration is a separate
change-control item.

### Authority boundary

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
R3_OWNER_POLICY_CHANGE=NO
R4_OUTCOME_SEMANTICS_CHANGE=NO
PROMOTION_GATE_CHANGE=NO
NEW_BINANCE_REQUEST=NO
PRODUCTION_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Production deployment completed successfully from the exact merged SHA. Runtime closeout is documented below.

## R1 production closeout

Exact merged/deployed Git SHA:

```text
7807dd40c809bedf2c2a9b2d1e1898f70a987533
```

Runtime blob parity:

```text
expected SHA256 = ad484f1b1b3dc87395b866eea9177e0d4e63b617c4ee5177376755965231bae3
runtime SHA256  = ad484f1b1b3dc87395b866eea9177e0d4e63b617c4ee5177376755965231bae3
parity          = PASS
```

Deployment used the existing R4 cron flock and performed an atomic script
replacement. No service or timer restart was required.

First natural scheduler cycle after deployment:

```text
observed_at                    = 2026-09-30T04:50:01.916489Z
status                         = PASS_R4_FORWARD_OUTCOME
registration_count             = 11
new_registration_count         = 0
r3_waiting_owner_count         = 2
r3_waiting_owner_status_counts = {WAIT_EXACT_LANE_ORIGIN: 2}
r3_waiting_owner_is_error      = false
selected_this_cycle            = 2
terminal_count                 = 9
decisive_count                 = 9
TP1_FIRST                      = 2
STOP_FIRST                     = 7
cycle_error_count              = 0
cycle_errors                   = []
```

Evidence Registry immediately reclassified R4 from BROKEN to:

```text
technical_health = FRESH
maturity         = COLLECTING
governance_state = ACTIVE_COLLECTING
sample_count     = 11
decisive_count   = 9
review_ready     = false
promotion_ready  = false
next_action      = CONTINUE_FORWARD_COLLECTION
```

Registry aggregate after the repair:

```text
total=13
fresh=11
stale=2
broken=0
ready_for_review=4
wait_dependency=1
```

Existing downstream artifacts remained healthy at closeout:

```text
R4.1 status             = PASS_R4_1_UNIFIED_EVALUATION
R4.1 cycle_error_count  = 0
R4.1 parity_fail_count  = 0
R5 status               = PASS_R5_COHORT
R5 cycle_error_count    = 0
R5 automatic_promotion  = false
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_R4_WAIT_OWNER_FIX-7807dd40-20260930T044849Z/deploy.receipt.txt
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_R4_WAIT_OWNER_FIX-7807dd40-20260930T044849Z/rollback.sh
```

Final authority boundary remains unchanged: R4 is research-only and does not
alter BS, canonical READY, PAPER admission, Telegram, BE, or live orders.


## Multi-origin exact-lineage repair — 2026-10-02

R4 later encountered a valid topology where one immutable canonical signal had
two causal R2/R3 origin rows with identical plan identity and identical
FAST_PULLBACK owner semantics. The former signal-only uniqueness assertion
caused repeated `R2_DUPLICATE_EXACT_SIGNAL` crashes and made R4 STALE.

Production repair is active from exact SHA
`589e00996e219c1ee83f399169e31fc9a9d44acb`. Equivalent multi-origin evidence
may now collapse only after immutable identity, owner semantics, exact
origin-event pairing, generation-instance parity, and R2-vs-READY plan-hash
parity pass. Conflicts remain fail-closed.

First natural post-deploy cycle:
`PASS_R4_FORWARD_OUTCOME`, `cycle_error_count=0`, one new BICO registration,
and Evidence Registry returned to 14 FRESH / 0 STALE / 0 BROKEN.

Detailed repair contract:
`docs/releases/SPOT_V4_R4_MULTI_ORIGIN_EXACT_LINEAGE_REPAIR_V1.md`.
