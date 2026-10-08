# Capital Rotation V2 — C1 Major-Mover Derivatives Admission

**Date:** 2026-10-08
**Scope:** Session 08 / PR C1 from PR #965
**Base main:** 0e964f822a0e43780b243b5b06d51778a0139f5d
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Reuse the existing Major-Mover selection/admission path so a bounded set of
Capital Rotation promoted candidates can receive derivatives context. Do not
create a second full-universe derivatives scanner.

## Existing collector

SPOT_V4_MAJOR_MOVER_CONTEXT_V1 already requests per selected symbol:

~~~text
/fapi/v1/premiumIndex
/futures/data/openInterestHist
/futures/data/globalLongShortAccountRatio
/futures/data/topLongShortAccountRatio
/futures/data/topLongShortPositionRatio
/futures/data/takerlongshortRatio
~~~

Existing MAX_SYMBOLS remains 6.

## Admission gap

Before C1 the six derivatives slots were selected only from Unified Sonar /
Micro Sonar. VPS audit found 83 Capital Rotation promoted-state candidates with
only 4 overlapping the six current Major-Mover selections.

## Scheduler boundary

~~~text
Major-Mover Context
→ Major-Mover Precursor
→ Fast Qualification
→ Entry Decision
→ Capital Rotation
~~~

C1 therefore consumes Capital Rotation latest.json from the previous completed
cycle. It does not create a same-cycle circular dependency.

## Source gate and bounded merge

~~~text
Capital Rotation max age = 900 seconds
future/stale/missing      = native selector only

eligible states:
IGNITION_READY
HYPER_ARMED
SECOND_LEG_WATCH
PRE_HYPER_WATCH

MAX_SYMBOLS                = 6
Capital Rotation slots     = at most half, cap 3
remaining slots            = native Sonar/Micro
full-universe scan         = false
~~~

Candidate ordering is inherited from the existing Capital Rotation candidate
array; no new ranking formula is added.

## VPS bounded dry-run

Output path:

~~~text
/mnt/spot/ext/tmp/capital_rotation_c1_derivatives_admission_20261008
~~~

Selected:

~~~text
Capital Rotation: ARKUSDT, KSMUSDT, BIGTIMEUSDT
Native:           CFGUSDT, CVXUSDT, WUSDT

selected symbols       = 6
derivatives AVAILABLE  = 6
fetch errors           = 0
production mutation    = none
~~~

## Binance verification

Official Binance USD-M Futures REST documentation checked on 2026-10-08:

~~~text
/fapi/v1/premiumIndex
  IP weight 1 with symbol

/futures/data/openInterestHist
  IP weight 0
  max limit 500
  latest one month available

/futures/data/globalLongShortAccountRatio
  IP weight 0

/futures/data/takerlongshortRatio
  IP weight 0
  max limit 500
  latest 30 days available
~~~

Current official docs also mark topLongShortAccountRatio and
topLongShortPositionRatio as MARKET_DATA endpoints requiring X-MBX-APIKEY.
Authentication handling is intentionally not changed in this admission-only PR;
the current bounded VPS dry-run completed with zero errors.

## Validation

~~~text
Major-Mover Context targeted tests = 8 PASS
Broad relevant regression          = 154 PASS / 1 SKIP
bounded live dry-run                = PASS
~~~

## Schema

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1 1.0.0 -> 1.1.0
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**C1 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **C2 — wire existing OI reservoir evidence into Capital Rotation.**
