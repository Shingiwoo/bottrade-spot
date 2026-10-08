# Capital Rotation V2 — B4 Base / Re-accumulation Adapter

**Date:** 2026-10-08
**Scope:** Session 07 / PR B4 from PR #965
**Base main:** 2076d8a5dde45926ee28b83a336d6154ba062377
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## 1. Objective

Locate and reuse existing Major-Mover / Sonar / Fast Qualification base-reset
evidence before adding any new detector.

Required Capital Rotation output:

~~~text
base_type
base_timestamp
base_valid
reaccumulation_state
~~~

Insufficient history/evidence must remain explicit.

## 2. Source audit

Current Major-Mover base path is empty.

VPS evidence:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1 rows   = 6
base non-null                         = 0

SPOT_V4_MAJOR_MOVER_PRECURSOR_V1 rows = 322
base non-null                         = 0
~~~

Capital Rotation therefore received no usable base_structure_score from the
existing Major-Mover base field.

Existing causal evidence is already present elsewhere:

~~~text
Fast Qualification
  nearest_support.accepted_retest
  nearest_support.state
  nearest_support.mitigated_at
  nearest_support.last_touch_at
  15M acceptance
  micro higher-low 5M
  recovery_lane

Unified Sonar
  motion_lane REACCEL / SECOND_LEG
  activity_state REACCELERATION / SECOND_LEG
  leader_memory.reacceleration_context
~~~

B4 reuses those fields. No new candle pattern detector is introduced.

## 3. Adapter

New research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1@1.0.0
~~~

Output:

~~~text
base_type
base_timestamp
base_valid
reaccumulation_state
base_evidence
source_provenance
~~~

## 4. Base validity

B4 requires structural confirmation before declaring a valid base:

~~~text
accepted support retest
AND support is ACTIVE
AND support is not mitigated
AND 15M acceptance
AND micro higher-low 5M
→ base_valid = true
~~~

If an accepted retest exists but current structural confirmation is explicitly
false:

~~~text
base_valid = false
~~~

If no accepted retest exists:

~~~text
base_valid = null
~~~

This avoids treating absence of evidence as a failed base.

## 5. Base type and timestamp

base_type describes the existing support/retest evidence:

~~~text
ROLE_REVERSAL_RETEST
SUPPORT_RETEST
~~~

No accepted retest means base_type=null.

base_timestamp is conservative:

~~~text
base_timestamp = nearest_support.last_touch_at
~~~

only when accepted_retest=true.

support.origin_at and available_at remain provenance fields but are never
substituted for missing confirmation time.

## 6. Re-accumulation context

Existing reacceleration / second-leg evidence is reused only as context.

~~~text
valid base + recovery/reaccel/second-leg
→ REACCUMULATION_CONFIRMED

valid base without recovery context
→ STRUCTURAL_BASE_CONFIRMED

reaccel/second-leg without confirmed base
→ REACCUMULATION_WATCH_NO_CONFIRMED_BASE

explicit invalid base during recovery
→ RESET_INVALIDATED
~~~

Reacceleration context alone cannot create base_valid=true.

## 7. Breakout-origin boundary

B4 explicitly does not classify a breakout origin as a base.

Project research already found breakout-origin materially noisier than
preferred structural HL/retest evidence. This session therefore keeps
breakout-origin secondary rather than turning it into a new Capital Rotation
base owner.

## 8. Score wiring

Existing Rotation Potential weight is unchanged:

~~~text
base_structure_score weight = 10 percent
~~~

Score mapping:

~~~text
base_valid=true  -> 100
base_valid=false -> 0
base_valid=null  -> null
~~~

The previous generic value 50 for unknown validity is removed from the active
B4 source path. Unknown remains null.

## 9. Freshness

B4 reuses the existing stale-live boundary:

~~~text
BASE_SOURCE_MAX_AGE_SECONDS = 900
~~~

Source state:

~~~text
AVAILABLE
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

No fallback to the empty Major-Mover base field.

## 10. Frozen same-input VPS A/B

Frozen inputs:

~~~text
/mnt/spot/ext/tmp/capital_rotation_b4_frozen_inputs_20261008
evaluated_at = 2026-10-07T23:56:05Z
~~~

B3 baseline and B4 used exactly the same files.

Adapter:

~~~text
rows                  = 6
eligible matches      = 5

base_valid=true       = 3
base_valid=false      = 1
base_valid=null       = 2

REACCUMULATION_CONFIRMED                  = 1
REACCUMULATION_WATCH_NO_CONFIRMED_BASE    = 1
STRUCTURAL_BASE_CONFIRMED                 = 2
no reaccumulation state                   = 2
~~~

Score coverage:

~~~text
B3 baseline base_structure_score non-null = 0
B4 base_structure_score non-null          = 4 live rows
B4 eligible scored base rows              = 3
~~~

State comparison:

~~~text
B3:
HYPER_ARMED       14
LAGGARD_WEAK      184
PRE_HYPER_WATCH   59
ROTATION_WATCH    118
SECOND_LEG_WATCH  15

B4:
HYPER_ARMED       14
LAGGARD_WEAK      183
PRE_HYPER_WATCH   59
ROTATION_WATCH    119
SECOND_LEG_WATCH  15
~~~

Only TIAUSDT changed research state:

~~~text
LAGGARD_WEAK -> ROTATION_WATCH

base_type             = ROLE_REVERSAL_RETEST
base_timestamp        = 2026-10-07T23:29:59.999000+00:00
base_valid            = true
reaccumulation_state  = STRUCTURAL_BASE_CONFIRMED
downstream            = WAIT_RECLAIM
~~~

Downstream counts stayed identical:

~~~text
NO_DECISION    385
WAIT_RECLAIM     4
WAIT_RETEST      1
~~~

No entry authority was created.

## 11. Binance verification

Official Binance Spot REST documentation was rechecked on 2026-10-08.

Relevant existing market-data contract:

~~~text
GET /api/v3/klines
IP weight = 2
limit max = 1000
5m / 15m / 1h / 4h supported
klines identified by open time
~~~

B4 adds no Binance request and no new collector.

## 12. Validation

Targeted B4 / Capital Rotation suite:

~~~text
28 PASS
~~~

Broad suite before final documentation:

~~~text
154 PASS
1 SKIP
~~~

Existing NumPy/Pandas generic-timedelta warnings remain pre-existing test
fixture debt.

## 13. Schema changes

~~~text
Base Adapter                  NEW 1.0.0
Capital Rotation Live Context 1.4.0 -> 1.5.0
Capital Rotation Scoring      1.2.0 -> 1.3.0
~~~

## 14. Safety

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

## 15. Acceptance

- [x] Existing causal Spot evidence reused.
- [x] No new candle base detector.
- [x] Major-Mover empty base field is not used as fallback.
- [x] base_type emitted only from accepted support retest evidence.
- [x] base_timestamp is not fabricated.
- [x] base_valid is tri-state.
- [x] reacceleration context cannot manufacture a base.
- [x] breakout origin remains secondary/not a base.
- [x] Missing/stale/future remains null.
- [x] No score-weight change.
- [x] No state-threshold change.
- [x] Downstream counts unchanged in frozen A/B.
- [x] READY/PAPER/Telegram/BE/live-order authority unchanged.
- [x] Documentation updated.

**B4 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **C1 — reuse Major Mover derivatives admission.**
