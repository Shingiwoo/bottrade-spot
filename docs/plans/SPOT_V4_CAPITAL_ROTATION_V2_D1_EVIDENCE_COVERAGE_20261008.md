# Capital Rotation V2 — D1 Evidence Coverage State Contract

**Date:** 2026-10-08
**Scope:** Session 11 / PR D1 from PR #965
**Base main:** 01f519c1c6c1560dec39ca62477191afb1d1aaa0
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Separate score magnitude from evidence completeness.

Add:

~~~text
rotation_evidence_coverage
ignition_evidence_coverage
critical_evidence_flags
~~~

Do not change state thresholds in D1.

## Existing source reused

The scoring engine already computes:

~~~text
component_coverage
available_weight
missing_components
calculation_mode
~~~

for both Rotation Potential and Ignition Now.

D1 promotes that existing component_coverage into an explicit state-quality
contract. It does not calculate coverage a second way.

## Coverage semantics

~~~text
coverage = available canonical weight / total canonical weight
range    = 0.0 .. 1.0
~~~

This preserves the same weight semantics used by the score formula.

It is intentionally different from generic confidence_score, which measures
history availability, sector-member count and live freshness.

## Critical evidence flags

D1 records:

~~~text
ROTATION_EVIDENCE_INCOMPLETE
IGNITION_EVIDENCE_INCOMPLETE

LIVE_RS_MISSING
STRUCTURE_TRIGGER_MISSING
STRUCTURE_TRIGGER_NOT_ACCEPTED
TRIGGER_ACCEPTANCE_UNKNOWN

OI_RESERVOIR_MISSING
OI_IMPULSE_MISSING
IMMEDIATE_BUY_FLOW_MISSING

ROOM_MISSING
BASE_STRUCTURE_MISSING
~~~

Missing and explicit rejection remain separate.

## State boundary

~~~text
evidence_coverage_contract.state_gate_applied = false
~~~

No classification call receives coverage as an input.

Therefore:

~~~text
weights unchanged
thresholds unchanged
penalty rules unchanged
state counts unchanged on same input
~~~

D2 and D3 are the planned sessions that may consume this contract as a gate.

## Frozen same-input VPS measurement

Input:

~~~text
/mnt/spot/ext/tmp/capital_rotation_c3_frozen_inputs_20261008
evaluated_at = 2026-10-08T00:57:00Z
~~~

D1 compared against the saved C3 result built from the same frozen input.

~~~text
Candidates = 390

rotation median coverage = 0.60
ignition median coverage = 0.45

rotation coverage < 0.60 = 3 / 390
ignition coverage < 0.50 = 320 / 390

rotation full coverage = 0
ignition full coverage = 0
~~~

Critical flag counts:

~~~text
ROTATION_EVIDENCE_INCOMPLETE = 390
IGNITION_EVIDENCE_INCOMPLETE = 390

STRUCTURE_TRIGGER_MISSING = 389
BASE_STRUCTURE_MISSING    = 384
ROOM_MISSING              = 384

OI_RESERVOIR_MISSING       = 385
OI_IMPULSE_MISSING         = 385
IMMEDIATE_BUY_FLOW_MISSING = 385

LIVE_RS_MISSING = 320

TRIGGER_ACCEPTANCE_UNKNOWN      = 385
STRUCTURE_TRIGGER_NOT_ACCEPTED  = 4
~~~

Exact same-input behavioral parity:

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

The frozen evidence also exposes current high-state/low-evidence examples.
Those are observations for D2/D3, not D1 promotions or demotions.

## Binance verification

Official Binance Spot and USD-M market-data documentation was rechecked on
2026-10-08.

D1 changes no endpoint, request weight, authentication path, market-data
collector, order path, or exchange execution contract. This session is strictly
an internal evidence-observability contract.

## Validation

~~~text
targeted scoring/shadow/UI = 25 PASS / 1 SKIP
broad relevant regression = 177 PASS / 1 SKIP
frozen same-input parity   = PASS
git diff --check           = PASS
~~~

## Schema

~~~text
Capital Rotation Scoring 1.3.0 -> 1.4.0
Capital Rotation Shadow  1.0.0 -> 1.1.0
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
STATE_THRESHOLD_CHANGE=NO
STATE_GATE_APPLIED=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**D1 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **D2 — IGNITION_READY hard gate.**
