# Capital Rotation V2 — C2 OI Reservoir Evidence

**Date:** 2026-10-08
**Scope:** Session 09 / PR C2 from PR #965
**Base main:** 629fc50e38eafd388d7ba15c27b9bba0be3b4340
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Reuse existing Major-Mover Context OI fields directly in Capital Rotation while
preserving the semantic separation between long-horizon OI reservoir and
short-horizon OI impulse.

No new Binance OI fetcher is allowed.

## Source audit

Major-Mover Context already exposes:

~~~text
oi_delta_1h_pct
oi_delta_8h_pct
oi_delta_24h_pct
oi_since_base_pct
open_interest_value
~~~

Observed current runtime legacy path:

~~~text
Major-Mover Context rows     = 6
derivatives AVAILABLE        = 5
derivatives UNAVAILABLE      = 1
Precursor OI rows            = 5
Capital Rotation OI scores   = 5
~~~

The prior Capital Rotation implementation read those values indirectly through
Major-Mover Precursor reservoir_flow. That lost direct derivatives availability
and admission provenance.

C2 therefore makes Major-Mover Context the direct source owner.

## Adapter

~~~text
SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1@1.0.0
~~~

The adapter performs no network request.

It carries:

~~~text
derivatives_availability
oi_delta_1h_pct
oi_delta_8h_pct
oi_delta_24h_pct
oi_since_base_pct
open_interest_value
admission_sources
source_model / schema / observed_at
~~~

## Reservoir versus impulse

The existing reservoir formula is preserved:

~~~text
oi_reservoir_raw =
  0.15 * oi_delta_1h_pct
+ 0.20 * oi_delta_8h_pct
+ 0.30 * oi_delta_24h_pct
+ 0.35 * oi_since_base_pct
~~~

Missing components are renormalized over available weights, matching the prior
Capital Rotation behavior.

OI impulse remains:

~~~text
oi_impulse_raw = oi_delta_1h_pct
~~~

Therefore:

~~~text
OI_RESERVOIR != OI_IMPULSE
~~~

Longer OI build can exist without current 1H acceleration and vice versa.

## Futures-unavailable symbols

~~~text
derivatives availability = UNAVAILABLE
→ source_status = UNAVAILABLE_FUTURES
→ OI scores = null
→ symbol remains eligible
~~~

C2 does not penalize or exclude spot-only symbols solely because derivatives are
unavailable.

## Freshness and owner boundary

~~~text
OI_SOURCE_MAX_AGE_SECONDS = 900
~~~

States:

~~~text
AVAILABLE
UNAVAILABLE_FUTURES
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

There is no fallback to Major-Mover Precursor OI once the C2 adapter is active.

## Bounded C1 cohort evidence

C1 bounded derivatives output used for C2:

~~~text
ARKUSDT
KSMUSDT
BIGTIMEUSDT
CFGUSDT
CVXUSDT
WUSDT
~~~

All 6 were derivatives AVAILABLE and C2 mapped all six OI reservoir and impulse
rows.

## Causal adapter A/B

The A/B loaded all inputs once in one process and changed only whether the OI
adapter was supplied.

~~~text
adapter OFF:
HYPER_ARMED       19
LAGGARD_WEAK      185
PRE_HYPER_WATCH   46
ROTATION_WATCH    120
SECOND_LEG_WATCH  20

adapter ON:
HYPER_ARMED       19
LAGGARD_WEAK      185
PRE_HYPER_WATCH   45
ROTATION_WATCH    121
SECOND_LEG_WATCH  20
~~~

Only KSMUSDT changed:

~~~text
PRE_HYPER_WATCH -> ROTATION_WATCH
oi_reservoir_raw = 0.5214126997
oi_impulse_raw   = 0.2822444695
downstream       = NO_DECISION
~~~

Downstream counts were identical:

~~~text
NO_DECISION    385
WAIT_RECLAIM     1
WAIT_RETEST      4
~~~

The adapter-off branch of this A/B intentionally disables OI entirely to isolate
the adapter effect. It is not a historical claim that B4 production had zero OI;
the separate runtime audit above records 5 legacy Precursor OI rows.

## Full integration dry-run

A temporary runtime root was assembled under /mnt/spot/ext/tmp using existing
runtime inputs plus the C1 bounded Major-Mover Context artifact.

Result:

~~~text
CANDIDATES              = 390
SECTORS                 = 20
TAXONOMY_COVERAGE_PCT   = 100.0
OI_ADAPTER_SYMBOLS      = 6
OI AVAILABLE            = 6
OI reservoir scores     = 6
OI impulse scores       = 6
DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
~~~

No production path was mutated.

## Binance verification

Official Binance USD-M Futures docs were rechecked on 2026-10-08.

For GET /futures/data/openInterestHist:

~~~text
IP weight               = 0
period includes         = 1h
limit max               = 500
latest history          = 1 month
rate limit note         = 1000 requests / 5 minutes
sumOpenInterestValue    = exposed
timestamp               = end time of period
~~~

C2 adds zero Binance requests because Major-Mover Context remains the fetch
owner.

## Validation

~~~text
Relevant regression = 145 PASS / 1 SKIP
C1 cohort OI mapping = 6/6 AVAILABLE
full integration     = PASS
git diff --check     = PASS
~~~

## Schema

~~~text
OI Adapter                   NEW 1.0.0
Capital Rotation Live Context 1.5.0 -> 1.6.0
Capital Rotation Scoring      1.3.0 unchanged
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

**C2 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **C3 — taker/funding persistence context.**
