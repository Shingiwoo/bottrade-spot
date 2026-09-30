# Spot V4 Web Project Progress Status V1

Status: **IMPLEMENTED / PRE-DEPLOY**

Date: 2026-09-30

## Purpose

Add a read-only project status/control-plane view to the existing Evidence Control
Center so an operator can see what is complete, active, waiting for evidence,
pending, retired, or intentionally deferred to the final analytical UI phase
without opening Git history or chat logs.

This is **not** the final analytical UI redesign.

## Status semantics

The server-side status contract is:

```text
DONE
  implementation + test + deploy + natural-cycle verify + docs complete

ACTIVE_COLLECTING
  live in runtime and collecting evidence

WAIT_SAMPLE
  mechanism works but sample is insufficient for a decision

WAIT_MORE
  operational/reviewed but more evidence or repair is required

PRECALIBRATION
  research exists but is not historically calibrated/final

PENDING
  not yet executed

RETIRED
  formally stopped

FINAL_UI
  final analytical UI work intentionally deferred until logic/evidence stabilizes
```

Browser JavaScript renders these server-provided states and does not infer
promotion readiness from counts.

## Runtime/evidence integration

Evidence Registry schema is extended from 1.0.0 to 1.1.0.

New registered producer:

```text
FAST_CONSUMED_PLAN_REQUALIFICATION
source =
spot_v4_fast_consumed_plan_requalification_shadow_v1/latest.json
```

The registry exposes current:

```text
registered
shadow_plan_frozen
waiting_current_qualification
superseded_before_requalification
open
TP1_FIRST
STOP_FIRST
decisive
```

and a server-side `project_progress` projection.

The current roadmap projection includes:

```text
R1 lifecycle accounting
R1.1 detached frozen state
deployment/docs closeout
consumed-plan requalification runtime
forward validation
requalified vs suppressed comparison
promotion/repair/retire decision
R4 forward evidence
R5 promotion cohort
A3.2 Expected Move
A4 Strategy/Profile integration
final analytical BS promotion
final analytical UI redesign
```

## Current live evidence used during implementation

At the implementation checkpoint the live consumed-plan artifact had already
advanced beyond the earlier chat snapshot:

```text
registered = 38
frozen     = 3
open       = 3
TP1_FIRST  = 0
STOP_FIRST = 0
decisive   = 0

validation = WAIT_SAMPLE
promotion  = NOT_ELIGIBLE_YET
```

These numbers are read from runtime evidence and are not hard-coded in the UI.

## UI scope

The existing `/research` page gains:

- project status counters;
- FAST consumed-plan runtime focus;
- validation and promotion status;
- a roadmap table with current state, next gate and source;
- visual status pills for DONE / ACTIVE / WAIT / PRECALIBRATION / PENDING /
  FINAL UI.

Existing Evidence Queue and A1/A2/A3 analytical sections remain intact.

## Safety boundary

```text
DECISION_AUTHORITY = NONE
AUTOMATIC_PROMOTION = false
MARKET_FETCH_BY_UI = false
TRADING_MUTATION = false

BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
NEW_SCHEDULER = NO
GATE_CHANGE = NO
```

## Validation before deployment

```text
evidence registry / web API / UI focused tests = 14/14 PASS
Python py_compile                            = PASS
research.js node --check                    = PASS
git diff --check                            = PASS
```

The production presentation deployment remains exact-SHA and immutable. Only
the presentation Web service may be restarted during cutover; Unified BS,
Signal Dev PAPER, BE and trading timers are outside this change.
