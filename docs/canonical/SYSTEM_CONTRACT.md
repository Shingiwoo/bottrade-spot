# BOTTRADE-SPOT System Contract

Status: **CANONICAL_ACTIVE**
Version: **1.5.0**

## Boundary

```text
DISCOVERY
→ OPPORTUNITY
→ MARKET CONTEXT
→ LANE
→ STRATEGY FAMILY
→ PROFILE
→ CAUSAL STRUCTURE
→ ENTRY PLAN
→ FINAL QUALIFICATION
→ TARGET / EXIT PROFILE
→ CANONICAL READY
→ IMMUTABLE BS PLAN
→ BOTTRADE-EXECUTE
```

BS decides **what may be traded and the complete immutable trade plan**.
BE decides **how an already-approved BS plan is executed at the exchange**.

### Unified discovery ownership

Discovery is one BS-owned stage. Its internal candidate sources are currently:

- **Pure BS native discovery**;
- **Fresh Rotation Top-10 / pre-expansion discovery**.

These are internal discovery modules, not separate trading systems. They may run
different algorithms/cadences, but they feed the same
`SPOT_V4_UNIFIED_OPPORTUNITY_V1` registry and have no independent READY,
Paper, Telegram, BE, or live-order authority.

Operationally, Fresh Rotation refresh is invoked by the Unified BS scheduler.
Its scanner source is owned inside the `bottrade-spot` repository/runtime;
there is no runtime dependency on a separate Market Intelligence worktree.
The former standalone Fresh Rotation Top-10 timer is retired after cutover.

### Signal Dev paper consumer

Signal Dev is the PAPER representation of a post-activation immutable Canonical
BS READY plan. It has no independent decision authority and may not recompute
entry, invalidation, target, exit, strategy, lane, or profile.

The consumer is non-retroactive and Telegram delivery requires an explicit
Signal Dev forum topic/thread. Generic chat/General fallback is forbidden.

### Telegram public-surface ownership

Phase 9E.0 retires the legacy `Deteksi Awal` and `Pemantauan Awal`
Telegram topics and their sender routes. They remain historical research
evidence only and have no active public-delivery authority.

The only Spot V4 Signal Dev public route is the explicit canonical Signal Dev
topic consumed from post-activation Canonical READY. Topic cleanup/presentation
must not change BS decisions, Canonical READY, BE connectivity, or live-order
behavior.

## Dependency graph

```text
DISCOVERY
   ↓
OPPORTUNITY
   ├──────────────┐
   ↓              ↓
MARKET_CONTEXT  CAUSAL_STRUCTURE
   └──────┬───────┘
          ↓
         LANE
          ↓
       STRATEGY
          ↓
        PROFILE
          ↓
         ENTRY
          ↓
    QUALIFICATION
       ├────┴────┐
       ↓         ↓
     TARGET     EXIT
       └────┬────┘
            ↓
          READY
            ↓
        BS_PLAN
       ├────┴────┐
       ↓         ↓
   TELEGRAM    BE_HANDOFF
```

## Authority

One sector has one active decision authority. A module may implement more than one sector during migration, but two active modules may not make the same sector decision.

Research/shadow output is evidence, not authority.

## Promotion

A rule becomes canonical only after evidence, explicit promotion, contract update, replacement/supersession of the old rule, compatibility regression, reviewed exact SHA and—when runtime-affecting—runtime parity plus deployment receipt.

Software PASS is not evidence of trading profitability.


## Phase 10A blocker taxonomy / research continuation boundary

Blocked opportunities may remain visible for forward research without being
promoted to Canonical READY.

Blocker classes:

```text
HARD
  canonical_block       = true
  research_continuation = FIX_REQUIRED

RESEARCH
  canonical_block       = true
  research_continuation = CONTINUE

INFO
  canonical_block       = false
  research_continuation = NOT_APPLICABLE
```

The taxonomy is non-authoritative:

```text
decision_authority       = NONE
execution_effect         = NONE
canonical_gate_bypassed  = false
```

Canonical root-blocker selection uses actual gate propagation from P5 through
P8. P3/P4 may identify the origin of a P5 blocker, but a research-observer error
must not be treated as a canonical root blocker unless a canonical gate reason
references that evidence.

Propagation-only codes such as:

```text
PHASE5_NOT_ENTRYABLE
PHASE6_NOT_QUALIFIED
PHASE7_NOT_COMPLETE
```

must not replace an upstream root cause when one exists.

Unknown taxonomy codes fail closed as `HARD / FIX_REQUIRED`.

Phase 10A runs after Canonical READY as a fail-open research sidecar. Failure of
the observer may reduce explainability but may not mutate, revoke, create, or
promote Canonical READY, Signal Dev, BE, or live orders.
