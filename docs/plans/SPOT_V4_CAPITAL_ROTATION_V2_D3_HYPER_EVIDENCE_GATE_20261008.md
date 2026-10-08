# Capital Rotation V2 — D3 HYPER_ARMED Evidence Gate

**Date:** 2026-10-08
**Scope:** Session 13 / PR D3 from PR #965
**Base main:** e3f9bf60b4e4dc81255f279f3f033f423d727135
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Prevent high-confidence HYPER_ARMED from being produced primarily by
rank/volume/price persistence when live evidence is too incomplete.

Roadmap reference:

~~~text
low ignition coverage
or live RS missing
→ cap HYPER_ARMED at PRE_HYPER_WATCH
~~~

## Source basis

D1 already provides:

~~~text
ignition_evidence_coverage
critical_evidence_flags
~~~

The evidence coverage value is weighted canonical component availability, not a
second field-count heuristic.

The project/SOP analysis reference explicitly identifies:

~~~text
IGNITION coverage < 60%
→ must not be HYPER_ARMED

Live RS unavailable
→ HYPER_ARMED must not be allowed
~~~

D3 reuses those existing fields.

## Threshold validation before promotion

Frozen D2 cohort:

~~~text
HYPER_ARMED baseline = 9
~~~

Sensitivity with Live RS mandatory:

~~~text
minimum ignition coverage 0.50
→ keep 4 / cap 5

minimum ignition coverage 0.60
→ keep 4 / cap 5

minimum ignition coverage 0.70
→ keep 0 / cap 9
~~~

The observed coverage values were discrete:

~~~text
0.45
0.60
0.70
~~~

0.60 therefore produces the same bounded discrimination as 0.50 in this cohort,
while matching the documented minimum-evidence reference. 0.70 is too
aggressive for the current evidence pipeline because it eliminates the entire
HYPER_ARMED cohort.

D3 promotes 0.60 as the research-state gate. This is not a calibration of the
underlying score weights or score thresholds.

## Gate

~~~text
HYPER_ARMED raw state
AND ignition_evidence_coverage >= 0.60
AND live RS available
→ keep HYPER_ARMED

otherwise
→ PRE_HYPER_WATCH
~~~

Live RS is mandatory independently of total coverage.

## Frozen same-input result

Input:

~~~text
/mnt/spot/ext/tmp/capital_rotation_c3_frozen_inputs_20261008
evaluated_at = 2026-10-08T00:57:00Z
~~~

D2 baseline:

~~~text
HYPER_ARMED       9
IGNITION_READY    1
LAGGARD_WEAK      188
PRE_HYPER_WATCH   57
ROTATION_WATCH    118
SECOND_LEG_WATCH  17
~~~

D3:

~~~text
HYPER_ARMED       4
IGNITION_READY    1
LAGGARD_WEAK      188
PRE_HYPER_WATCH   62
ROTATION_WATCH    118
SECOND_LEG_WATCH  17
~~~

Capped:

~~~text
AVAXUSDT  ignition coverage 0.45, Live RS missing
DOTUSDT   ignition coverage 0.45, Live RS missing
HBARUSDT  ignition coverage 0.45, Live RS missing
SUIUSDT   ignition coverage 0.45, Live RS missing
BERAUSDT  ignition coverage 0.70, Live RS missing
~~~

BERA proves Live RS is an independent gate rather than an artifact of the 60%
coverage minimum.

Remaining HYPER_ARMED:

~~~text
SANDUSDT  coverage 0.60, Live RS available
FLUXUSDT  coverage 0.60, Live RS available
MANAUSDT  coverage 0.60, Live RS available
FILUSDT   coverage 0.60, Live RS available
~~~

Invariant check:

~~~text
HYPER_ARMED with coverage <0.60 = 0
HYPER_ARMED with LIVE_RS_MISSING = 0
~~~

Downstream counts are unchanged:

~~~text
NO_DECISION    384
WAIT_RECLAIM     2
WAIT_RETEST      4
~~~

IGNITION_READY remains 1 and continues to be governed by the D2 exact-structure
gate.

## Binance verification

Official Binance Spot REST market-data documentation was rechecked on
2026-10-08.

D3 changes no Binance endpoint, request weight, API-key requirement, collector,
order API, or exchange execution contract. The gate consumes already-produced
Capital Rotation evidence only.

## Validation

~~~text
targeted scoring/shadow = 24 PASS
broad relevant suite    = 184 PASS / 1 SKIP
frozen same-input A/B   = PASS
threshold sensitivity   = PASS
git diff --check        = PASS
~~~

## Schema

~~~text
Capital Rotation Scoring 1.5.0 -> 1.6.0
Capital Rotation Shadow  1.2.0 -> 1.3.0
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SCORE_WEIGHT_CHANGE=NO
NUMERIC_SCORE_THRESHOLD_CHANGE=NO
HYPER_STATE_QUALITY_GATE=YES
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**D3 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **E1 — sector breadth 1H / 4H.**
