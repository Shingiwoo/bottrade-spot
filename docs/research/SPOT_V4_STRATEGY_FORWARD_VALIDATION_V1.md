# Spot V4 — Strategy Forward Validation V1

**Status:** IMPLEMENTATION / RESEARCH-ONLY FORWARD VALIDATION
**Date:** 2026-09-24

## Objective

Run the frozen Strategy Promotion Audit V3 gate continuously inside the existing
Unified BS cadence without promoting Strategy authority.

The observer freezes exact-generation Strategy identity from Canonical READY
research annotations and settles first-touch outcome from the existing Signal
Dev PAPER lifecycle.

## Authority

```text
Lane     = CANONICAL_ACTIVE
Strategy = UNPROMOTED / null
Profile  = UNPROMOTED / null

Decision authority = NONE
Execution effect   = NONE
Automatic promotion = false
```

The observer cannot write Canonical READY, Paper state, Telegram, BE, or live
orders. It performs no market fetch.

## Registration

Bootstrap is limited to the nine outcome-free identities frozen by Strategy
Promotion Audit V3.

After activation, new registrations require:

```text
new Canonical READY after activation
+ exact generation_id
+ immutable Canonical READY plan_hash
+ canonical Lane authority ACTIVE
+ research Strategy annotation AVAILABLE_EXACT_IDENTITY
+ research Lane == canonical Lane
+ research annotation used_for_decision == false
```

All exact Strategy annotations are retained, including non-candidate controls.
There is no outcome-dependent pruning.

## Outcome

Outcome source is the existing Signal Dev PAPER lifecycle only.

```text
TP1 first     -> TP1_FIRST
Invalid first -> STOP_FIRST
same 1m bar TP1 + stop -> AMBIGUOUS_TP1_STOP_SAME_BAR
                          non-decisive, reported
```

This matches the existing PAPER evaluator's conservative same-bar handling.
The validation observer does not request Binance market data itself.

## Frozen review gate

From Strategy Promotion Audit V3:

```text
review cells:
  FAST_BREAKOUT
  FAST_MOMENTUM
  MEDIUM_MOMENTUM
  SWING_MOMENTUM

minimum decisive exact-plan outcomes / cell = 30
minimum TP1_FIRST rate                       = 65%
automatic promotion                          = false
```

Passing the gate only makes a cell eligible for a separate canonical promotion
review.

## Scheduler

No new timer or service is introduced. The existing Unified BS runner invokes
the observer fail-open after its normal pipeline.

## Safety

```text
STRATEGY_MUTATION = NO
PROFILE_MUTATION  = NO
READY_MUTATION    = NO
PAPER_MUTATION    = NO
TELEGRAM_MUTATION = NO
BE_MUTATION       = NO
LIVE_ORDER_CHANGE = NO
NEW_TIMER         = NO
NEW_SHADOW        = NO
```


## Predeploy real-data dry-run

Executed against current VPS Canonical READY + Signal Dev PAPER state using a
temporary output root; production state was not mutated.

```text
BOOTSTRAP_REGISTERED = 9
DECISIVE             = 3
INTEGRITY_ERRORS     = 0

FAST_BREAKOUT   = 1 TP1 / 0 STOP / 0 waiting
FAST_PULLBACK   = 1 TP1 / 0 STOP / 5 waiting   (control)
MEDIUM_PULLBACK = 0 TP1 / 1 STOP               (control)
SWING_MOMENTUM  = 0 decisive / 1 waiting

CELLS_PASSING_GATE = 0
AUTOMATIC_PROMOTION = false
STRATEGY_MUTATION   = false
READY_MUTATION      = false
LIVE_ORDER_CHANGE   = false
```

This is the first outcome join after the Audit V3 identities were frozen
outcome-free. It is not sufficient for promotion.
