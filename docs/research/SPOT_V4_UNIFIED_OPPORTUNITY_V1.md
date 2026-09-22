# Spot V4 Unified Opportunity V1 — Phase 1

Status: **RESEARCH / SHADOW ONLY**

## Objective

Merge two independent discovery/admission views into one persistent opportunity
registry without changing strategy or READY authority:

```text
PURE BS selected scheduler set
+
Fresh Rotation Top-10
        ↓
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
persistent opportunity_id + source provenance
```

The registry does **not** qualify trades.

## Source contracts

### Pure BS

Source:

```text
paper/scheduler_selection_v1.jsonl
model = SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1
```

Only rows with `selected=true` are admitted as `PURE_BS`. This preserves the
actual bounded scheduler set rather than treating every raw eligible symbol as
an actively evaluated BS opportunity.

### Fresh Rotation

Source:

```text
/home/market-intelligence-research/fresh_rotation_top10_latest.json
model prefix = FRESH_ROTATION_TOP10_
```

Only the current `candidates` Top-10 array is admitted as
`FRESH_ROTATION`. The reserve/candidate pool is retained by its source but does
not enter Unified Opportunity V1.

## Identity

One symbol/side is one active Phase-1 opportunity. The registry creates a
persistent `opportunity_id` on first observation and keeps it stable if the
same symbol later gains another source.

A source transition such as:

```text
FRESH_ROTATION_ONLY → BOTH
```

must not create a second trade or a second opportunity identity.

## Output

Runtime state root:

```text
research/spot_v4_unified_opportunity_v1/
├── latest.json
├── latest_summary.json
└── events.jsonl
```

Every row carries source provenance and hard mutation guards:

```text
decision_authority = NONE
strategy_mutation = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
live_order_change = false
```

## Freshness

V1 fails closed if either source snapshot is stale:

- Pure BS scheduler snapshot: max 20 minutes.
- Fresh Rotation Top-10 snapshot: max 30 minutes.

A stale upstream source must not silently create a partial registry.

## Pre-deploy live smoke — 22 Sep 2026

Observed source state:

```text
Pure BS eligible raw = 357
Pure BS selected      = 60
Fresh Rotation pool   = 21
Fresh Rotation Top-10 = 10
```

All 21 Fresh Rotation pool symbols were already present in the raw Pure-BS
eligible universe, but **0/21 were inside the selected Pure-BS 60** at the
snapshot. Likewise **0/10 Fresh Rotation Top-10** were inside the Pure-BS
selected 60.

Therefore Phase 1 addresses **selection/admission blindness**, not raw discovery
blindness.

Unified smoke result:

```text
PURE_BS_ONLY       = 60
FRESH_ROTATION_ONLY= 10
BOTH               = 0
UNION              = 70
```

## Safety boundary

Unified Opportunity V1 is not connected to:

- Strategy Matrix authority
- Entry Planner
- invalidation / SL
- target generation
- canonical READY
- Telegram
- paper execution
- Bottrade-execute
- Binance LIVE

Phase 2 may consume this registry as research evidence only after Phase 1
runtime integrity is verified.

## Runtime scheduling

The dedicated systemd unit proposed during the first implementation pass is
not used. Phase 1 runs as a fail-open sidecar after the existing
`spot-v4-strategy-matrix-shadow-v1` research cycle, which already runs every
five minutes.

This avoids adding another root-owned timer and keeps the Unified Opportunity
registry outside every canonical critical path. A sidecar failure is logged but
cannot change the Strategy Matrix service result.

The scheduler ledger reader uses bounded EOF tail I/O and skips an incomplete
concurrent append. Live smoke on the current ~1.2 GB scheduler ledger completed
in about 0.54 seconds.

## Acceptance for Phase 1

Phase 1 is complete when:

1. deterministic unit/contract tests pass, including concurrent partial-tail
   handling;
2. live source smoke succeeds;
3. the reviewed Unified Opportunity source and scheduler hook are deployed from
   one exact Git SHA;
4. the existing Strategy Matrix 5-minute timer remains active and invokes the
   sidecar successfully;
5. latest state is generated with all mutation guards false;
6. opportunity identity is stable across cycles and overlap is deduplicated;
7. events only describe creation/source-provenance changes;
8. exact deployed source hashes and deployment receipt are recorded;
9. Git documentation is updated after deployment.

