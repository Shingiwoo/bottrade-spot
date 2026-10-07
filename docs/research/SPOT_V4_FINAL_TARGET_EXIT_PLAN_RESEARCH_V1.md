# SPOT V4 — Final Target / Exit Plan Research V1 (Phase 7)

Status: **PHASE 7 IMPLEMENTATION / RESEARCH-ONLY**

## Objective

Phase 7 consumes the exact-generation Phase-6 Final Qualification result and constructs the target and exit-management portion of the BS plan.

Pipeline:

```text
Phase 1 — Unified Opportunity
        ↓
Phase 2 — Unified Market Context
        ↓
Phase 3 — Unified Invalidation
        ↓
Phase 4 — Generation / Requalification
        ↓
Phase 5 — Final Entry Policy
        ↓
Phase 6 — Final Qualification
        ↓
Phase 7 — FINAL TARGET / EXIT PLAN
        ↓
Phase 8 — Canonical BS Plan / READY
```

Phase 7 does **not** create canonical READY, Paper signals, Telegram messages, BE intents, or exchange orders.

## Input contract

Upstream must be `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1`. Only `QUALIFIED_RESEARCH_CANDIDATE` may proceed. Other opportunities remain `WAIT_FINAL_QUALIFICATION`.

Phase 7 preserves exact `opportunity_id`, `generation_id`, `qualification_id`, entry reference, generation structural invalidation, lane, strategy, profile, and room evidence. Symbol-only joins are forbidden.

## No-retroactive planning

On first activation, every exact `opportunity_id + generation_id` already Phase-6-qualified is frozen in `pre_activation_qualified_keys`. Those rows remain `OBSERVE_PRE_ACTIVATION_QUALIFIED_CANDIDATE` even though later Phase-6 cycles update their evaluation timestamp.

Only a qualification first appearing naturally after Phase-7 activation can become a Phase-7 target/exit research candidate.

## Target geometry

For LONG:

```text
risk_pct = (entry - structural_invalidation) / entry * 100

minimum_tp1_pct =
max(
    4%,
    2 × risk_pct
)
```

This preserves:

```text
TP1_DISTANCE_PCT >= max(4%, 2R)
```

The 4% concept remains a minimum tradable edge, not a universal fixed target.

If qualified room is less than the minimum TP1 distance:

```text
WAIT_TARGET_GEOMETRY
reason = ROOM_BELOW_MINIMUM_TP1_DISTANCE
```

Phase 7 does not shrink or widen the structural stop.

## Binance price-grid normalization

Price-grid metadata is read from public Binance Spot `exchangeInfo`.

For LONG:

```text
TP1
→ ceil to PRICE_FILTER.tickSize
→ minimum lower bound must remain satisfied

later structural target
→ floor to PRICE_FILTER.tickSize
```

Missing `tickSize` is fail-closed as `WAIT_TARGET_EXECUTABILITY_METADATA`.

Quantity, step-size, notional sizing, partial fill, and order construction remain BE/execution responsibilities.

## Dynamic target ladder

```text
MIN_TARGETS = 1
MAX_TARGETS = 10

FAST   max 3
MEDIUM max 5
SWING  max 10
```

TP1 always comes from qualified entry + structural risk. Later targets are accepted only from optional exact-generation causal target evidence model `SPOT_V4_FINAL_TARGET_EXIT_EVIDENCE_V1`, joined by `opportunity_id + generation_id`.

Structural levels are ordered, de-duplicated, and must remain at least 1% beyond the previous target after Binance tick normalization.

Phase 7 V1 intentionally does **not** synthesize arbitrary 4/8/12 percentage ladders when structural target evidence is absent. A valid Phase-7 plan may therefore contain only TP1.

## Exit policy

Existing research established that target ladder and exit management are different concerns. It also established that current Rise Profile labels are not sufficiently reliable as a hard router between normal 5M runner management and 1H major-mover breathing.

Phase 7 V1 therefore fails closed.

Default:

```text
FULL_TP1_V1
TP1 = 100%
runner = NO
trailing = NO
```

Optional exact-generation causal evidence may select:

```text
PARTIAL_NO_RUNNER_V1
STANDARD_60_20_20_REFERENCE_V1
```

but neither enables unsupported HTF runner routing.

Explicitly deferred:

```text
RUNNER_BIASED
MAJOR_MOVER_1H_STRUCTURAL_RUNNER
NORMAL_CONTINUATION_5M_TRAIL

→ DEFERRED_POST_TP2_RUNNER_HORIZON_SELECTOR
```

## States

```text
WAIT_FINAL_QUALIFICATION
OBSERVE_PRE_ACTIVATION_QUALIFIED_CANDIDATE
WAIT_INTEGRITY
WAIT_TARGET_GEOMETRY
WAIT_TARGET_EXECUTABILITY_METADATA
WAIT_EXIT_POLICY
TARGET_EXIT_PLAN_RESEARCH_CANDIDATE
```

A completed candidate contains target identity, entry, structural invalidation, risk, minimum TP1 distance, room, tick size, `targets[]`, exit-policy ID, allocations, runner/trailing intent, and stop-management policy.

## Scheduler

No new timer. The existing owner chain becomes:

```text
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6 → Phase 7
```

Phase 7 runs only after same-cycle Phase 6 returns PASS. Failure remains fail-open relative to the existing Strategy Matrix research scheduler.

## Events

Only:

```text
FINAL_TARGET_EXIT_INITIALIZED
FINAL_TARGET_EXIT_STATE_CHANGED
```

Stable identical state emits no repeated event. All events are non-executing.

## Safety

```text
DECISION_AUTHORITY=RESEARCH_ONLY
EXECUTION_EFFECT=NONE
SHADOW_ONLY=YES

OPPORTUNITY_MUTATION=NO
MARKET_CONTEXT_MUTATION=NO
STRATEGY_MUTATION=NO
ENTRY_MUTATION=NO
INVALIDATION_MUTATION=NO
TARGET_MUTATION=NO

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO

BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

STOP_WIDENING=FORBIDDEN
CANONICAL_READY=DEFER_PHASE8
```

## Acceptance

Phase 7 closes only after Phase 1–7 targeted regression passes, Python compile passes, runtime/Git blob parity passes, the existing scheduler remains healthy, a natural cycle reaches Phase 7, activation state stays immutable, stable repeat cycles emit zero spurious events, no execution-effect event exists, frozen acceptance is stored in the VPS receipt, Git closeout is merged, and temporary staging is cleaned.

Phase 8 remains the only phase allowed to assemble/promote a canonical BS READY plan.

## Research-sector dependency policy — 2026-09-22

Phase 7 does not use unpromoted research target/exit evidence to change the
trade plan.

Until explicit promotion:

```text
research structural targets → annotation only
research exit profile       → annotation only
research room/resistance    → annotation only
research lane routing       → not required
```

The core fail-closed plan is:

```text
entry = Phase-6 qualified entry
invalid = structural generation invalidation
TP1 distance >= max(4%, 2R)
TP1 normalized to Binance PRICE_FILTER.tickSize
exit = FULL_TP1_V1
runner = false
trailing = false
stop widening = forbidden
```

Phase 7 schema is 1.1.0. Research room may be recorded as `room_pct`, but
`room_used_for_decision=false`.

A research sector can affect target/exit behavior only after explicit
canonical promotion with evidence, regression and change-control.


## Session 6 continuity audit — 2026-10-07

Current Phase-7 implementation is schema 1.4.0. The audit confirms that unpromoted Target/Exit research is not a canonical dependency.

Canonical/core construction remains:

```text
Phase6 QUALIFIED
+ canonical Lane
+ qualified entry
+ structural invalidation
+ Binance PRICE_FILTER.tickSize
-> TP1 >= max(4%, 2R), rounded upward to tick
-> deterministic Lane-capacity default ladder
-> FULL_TP1_V1 fail-closed exit
```

Research structural targets, room/resistance and research exit-profile evidence remain annotation-only. The regression fixtures now compare plans with and without research evidence rather than asserting the obsolete pre-ladder target_count=1.

Explicit positive control: `strategy_id=null` and `profile_id=null` with a valid FAST Lane still produces a complete target/exit plan using the default FAST ladder and FULL_TP1_V1.

No Phase-7 production-source behavior or numeric threshold changed in Session 6.
