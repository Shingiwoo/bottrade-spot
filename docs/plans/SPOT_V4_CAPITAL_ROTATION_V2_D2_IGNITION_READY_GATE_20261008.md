# Capital Rotation V2 — D2 IGNITION_READY Hard Gate

**Date:** 2026-10-08
**Scope:** Session 12 / PR D2 from PR #965
**Base main:** d1825af8645d5b648ea0e464d467ddb88da3d19d
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Enforce:

~~~text
IGNITION_READY requires accepted structure.
~~~

Reference from roadmap:

~~~text
trigger_accepted = FALSE
→ cannot IGNITION_READY

failed breakout/reclaim
→ WAIT_RECLAIM / ROTATION_WATCH
~~~

## Audit result

The existing classifier already contained both intended behaviors:

~~~text
rotation >= 60
and ignition >= 75
and trigger_accepted
→ IGNITION_READY
~~~

and:

~~~text
FAILED_BREAKOUT / FAILED_RECLAIM
→ ROTATION_WATCH
→ WAIT_RECLAIM
~~~

Therefore D2 does not add a duplicate classifier.

The remaining weakness was contract precision: generic truthiness was accepted
inside classify_rotation_state even though the live-context normally normalizes
trigger_accepted to bool/None.

D2 hardens this to exact boolean acceptance.

## Hard gate

~~~text
trigger_accepted is True
→ PASS

trigger_accepted is False
→ FAIL: STRUCTURE_TRIGGER_NOT_ACCEPTED

trigger_accepted is None
→ FAIL: STRUCTURE_TRIGGER_UNKNOWN

non-boolean truthy value
→ FAIL: STRUCTURE_TRIGGER_UNKNOWN
~~~

Failed structure has higher priority:

~~~text
FAILED_RECLAIM
→ FAIL: FAILED_RECLAIM

FAILED_BREAKOUT
→ FAIL: FAILED_BREAKOUT
~~~

## Output contract

Each candidate now exposes:

~~~text
ignition_ready_gate:
  passed
  reason
  required_trigger_accepted
~~~

## Frozen same-input VPS validation

Input:

~~~text
/mnt/spot/ext/tmp/capital_rotation_c3_frozen_inputs_20261008
evaluated_at = 2026-10-08T00:57:00Z
~~~

Compared against saved D1 output.

Gate distribution:

~~~text
STRUCTURE_ACCEPTED              = 1
STRUCTURE_TRIGGER_NOT_ACCEPTED  = 4
STRUCTURE_TRIGGER_UNKNOWN       = 385
~~~

State result:

~~~text
IGNITION_READY = 1
IGNITION_READY without exact trigger_accepted=true = 0
~~~

The single IGNITION_READY row:

~~~text
WUSDT
trigger_accepted = true
ignition_ready_gate.passed = true
ignition_ready_gate.reason = STRUCTURE_ACCEPTED
downstream = WAIT_RETEST
~~~

D1 vs D2 same-input parity:

~~~text
STATE_EQUAL      = true
DOWNSTREAM_EQUAL = true
~~~

State counts remained:

~~~text
HYPER_ARMED       9
IGNITION_READY    1
LAGGARD_WEAK      188
PRE_HYPER_WATCH   57
ROTATION_WATCH    118
SECOND_LEG_WATCH  17
~~~

Downstream remained:

~~~text
NO_DECISION    384
WAIT_RECLAIM     2
WAIT_RETEST      4
~~~

## Binance verification

Official Binance Spot market-data documentation was rechecked on 2026-10-08.

D2 changes no Binance endpoint, request weight, API-key requirement, data
collector, order API, or execution behavior. The hard gate operates only on
existing internal structure evidence.

## Validation

~~~text
targeted scoring/shadow = 21 PASS
broad relevant suite    = 181 PASS / 1 SKIP
frozen same-input       = PASS
git diff --check        = PASS
~~~

## Schema

~~~text
Capital Rotation Scoring 1.4.0 -> 1.5.0
Capital Rotation Shadow  1.1.0 -> 1.2.0
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SCORE_WEIGHT_CHANGE=NO
STATE_THRESHOLD_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**D2 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **D3 — HYPER_ARMED evidence gate.**
