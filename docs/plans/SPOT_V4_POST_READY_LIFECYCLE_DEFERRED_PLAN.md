# Spot V4 — Deferred Post-READY Lifecycle Plan

**Status:** DEFERRED  
**Priority:** AFTER_NEW_CANONICAL_READY_RETURNS  
**Date:** 2026-09-23

## Current focus

Do **not** implement post-READY lifecycle yet.

The active engineering priority is to restore forward production of new
Canonical READY plans without weakening READY standards:

```text
Discovery
  -> Opportunity
  -> Lane / Strategy / Profile
  -> Generation / Requalification
  -> Entry Geometry / Entry Policy
  -> Final Qualification
  -> Target / Exit Plan
  -> NEW CANONICAL READY
```

Current bottleneck observed before this defer decision:

```text
Unified opportunities       = 70
Generation active research  = 10
Entryable research          = 0
Qualified research          = 0
Target/Exit research        = 0
New Canonical READY         = 0

Entry policy:
WAIT_GEOMETRY               = 61
WAIT_THESIS_RESET           = 7
OBSERVE_PRE_ACTIVATION      = 2
```

Therefore engineering work should stay on the pre-READY path until forward
READY signals reappear.

## Deferred work

After new Canonical READY signals are again being produced consistently, resume
the following work:

### 1. Post-READY plan authority lifecycle

Distinguish immutable plan content from revocable execution authority.

Proposed lifecycle:

```text
PLAN_CREATED
  -> VALIDATED
  -> CANONICAL_READY
  -> HANDED_OFF
       -> CANCELLED
       -> INVALIDATED
       -> SUPERSEDED
       -> EXPIRED
       -> EXECUTION_ACCEPTED
            -> ORDER_SUBMITTED
            -> PARTIAL / FILLED / REJECTED
```

### 2. Revocation semantics

BS may not mutate the frozen payload after READY, but BS may later emit a new
authority event such as:

```text
BS_PLAN_CANCELLED
BS_PLAN_INVALIDATED
BS_PLAN_SUPERSEDED
```

Each event must reference at least:

```text
plan_id / plan_hash
opportunity_id
generation_id
reason
event_at
```

### 3. BS / BE boundary

Before order submission:

```text
BS may revoke execution authority.
BE must not rewrite the BS plan.
```

After order submission/fill:

```text
execution state belongs to BE.
BS cannot pretend an exchange order never existed.
```

### 4. Forward evidence trigger

Resume this plan only after new READY production is restored and enough forward
examples exist to validate READY -> superseded/invalidated/cancelled behavior.

The RLCUSDT episode rollover observed on 2026-09-23 should be retained as one
reference case:

```text
old READY opportunity = UO-5a9e4faa17229234ff89
new opportunity       = UO-76f8d774454b48ee507a
new episode index     = 2
reason                = PURE_NATIVE_EPISODE_CHANGED
old READY             = preserved historically
```

This case demonstrates why post-READY authority semantics are required, but it
does **not** justify interrupting the current READY-generation recovery work.

## Explicitly out of scope now

```text
BE enablement
live orders
post-READY cancellation engine
post-READY invalidation engine
post-READY supersede engine
execution replay/live promotion
```

These remain deferred until the user explicitly resumes them after new READY
signals return.
