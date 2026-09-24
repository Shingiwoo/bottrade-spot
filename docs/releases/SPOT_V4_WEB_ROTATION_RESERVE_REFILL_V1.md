# Spot V4 Web Rotation Reserve Refill V1

Status: **IMPLEMENTATION CANDIDATE**
Date: 2026-09-24

## Problem

The Fresh Rotation producer remained healthy and current, but the Web UI could
shrink below ten Rotation Candidates.

Observed production state before the fix:

```text
Fresh Rotation candidate_pool = 21
Fresh Rotation visible top_n   = 10
reserve_pool                   = 11

Web Rotation Candidates        = 4
ready/signaled exact opportunities excluded = 6
```

The existing presentation rule correctly hid an exact `opportunity_id` after
it became Canonical READY or produced Signal Dev. The defect was that the UI
did not refill those vacant presentation slots from the already-produced Fresh
Rotation reserve pool.

This was not a scanner outage.

## Contract

Rotation Candidates remains presentation-only.

Canonical rows:

```text
Fresh Rotation Top-10
  -> Unified Opportunity
  -> exact opportunity_id
  -> canonical pre-signal presentation
```

When exact canonical rows are hidden because they are READY/signaled, the UI
may refill the vacant display slots using later rows from the exact same Fresh
Rotation `candidate_pool`.

Reserve rows are explicitly marked:

```text
presentation_scope           = FRESH_ROTATION_RESERVE
reserve_discovery            = true
canonical_identity_available = false
opportunity_id               = null

bs_dev_state                 = RESERVE_DISCOVERY
bs_plan_state                = null
research_tracking            = RESERVE_NOT_YET_UNIFIED
canonical_gate_bypassed      = false
```

A reserve row is therefore discovery visibility only. It is not fabricated as
Unified Opportunity, Canonical READY, Signal Dev, or a trading instruction.

The source Fresh Rotation rank remains available as `source_rotation_rank`.
The Web UI adds `presentation_rank` 1..N for the currently visible list.

## Refill rule

```text
presentation_target = discovery.metadata.top_n

1. Build canonical pre-signal rows from exact Unified Opportunity identities.
2. Exclude exact opportunities already READY or already Signal Dev.
3. If visible rows < presentation_target:
   consume candidate_pool rows after the producer's current visible candidates.
4. Add only as FRESH_ROTATION_RESERVE rows.
5. Stop when the presentation target is reached or reserve rows are exhausted.
```

No symbol-only row is converted into a canonical opportunity.

## Current scanner cadence

The Unified BS scheduler runs every five minutes, but the Fresh Rotation refresh
owner may reuse a still-fresh snapshot according to its freshness threshold.
This release does not change scanner cadence or add Binance requests. It only
uses the reserve pool already present in the producer output.

Latest Binance Spot documentation was reviewed before implementation. No REST
endpoint, order behavior, quantity/price filter, account operation, or request
weight is added by this presentation change.

## Validation

Branch validation:

```text
JavaScript syntax                 = PASS
Python compile                    = PASS
synthetic exact-identity refill   = PASS
production read-only replay       = PASS
```

Production read-only replay during implementation produced:

```text
ROTATION_COUNT = 10
TARGET         = 10
RESERVE backfill = 4

canonical / Unified Opportunity rows = 6
reserve discovery rows               = 4
```

Example reserve rows in that replay:

```text
ROBOUSDT
RLUSDUSDT
BANANAS31USDT
TWTUSDT
```

Every reserve row had `opportunity_id=null`,
`canonical_identity_available=false`, and
`canonical_gate_bypassed=false`.

## Safety boundary

```text
Fresh Rotation producer mutation = NO
Unified Opportunity mutation      = NO
Canonical READY mutation          = NO
Signal Dev mutation               = NO
PAPER lifecycle mutation          = NO
BE mutation                       = NO
LIVE order change                 = NO
new Binance request               = NO
frontend canonical inference      = NO
```

Deployment closeout must record exact Git SHA, runtime parity, HTTP acceptance,
visible candidate count, reserve backfill count, receipt, and rollback.
