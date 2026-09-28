# Spot V4 Unified Opportunity V1 — Phase 1

Status: **DEPLOYED SHADOW / NO DECISION AUTHORITY**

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



## Deployment closeout — 22 Sep 2026

Phase 1 is deployed as a fail-open sidecar behind the existing
`spot-v4-strategy-matrix-shadow-v1` five-minute research timer.

Final reviewed source:

```text
MAIN_SHA=962869aa689ead51ae088e58345eb272f0d9f8c8
```

Runtime Git-blob parity:

```text
screener_v33/spot_v4/unified_opportunity_v1.py
  c638a1734490f236c2bb46c3ca8ac318de8c23e2

scripts/spot_v4_unified_opportunity_v1.py
  0f7a16b0419503a4118382706020f9e38fe10c4b

scripts/spot_v4_strategy_matrix_shadow_v1.py
  4331e0927550acab57d9804a5a6a757c4395c714

PARITY=PASS
```

First verified natural post-deploy cycle:

```text
evaluated_at = 2026-09-22T02:50:07.916813+00:00
Pure BS selected = 60
Fresh Rotation Top-10 = 10
BOTH = 1
PURE_BS_ONLY = 59
FRESH_ROTATION_ONLY = 9
UNION = 69
events_emitted = 0
```

The overlap was deduplicated to one opportunity identity. All 69 opportunity
IDs were unique, all rows remained `decision_authority=NONE`, and all rows
remained `shadow_only=true`.

Safety verification:

```text
execution_effect = NONE
strategy_mutation = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
live_order_change = false
```

The existing Strategy Matrix service completed the natural cycle with
`Result=success` and `ExecMainStatus=0`.

The event ledger contained only `OPPORTUNITY_CREATED` events at the initial
registry creation. No unknown event type and no execution-effect event was
observed.

Dedicated Unified Opportunity systemd unit files were intentionally removed;
Phase 1 reuses the existing research cadence to avoid another privileged timer
and additional runtime load.

Phase 1 does not promote Fresh Rotation or Unified Opportunity into strategy,
entry, READY, paper execution, Telegram trade signals, BE handoff, or Binance
LIVE authority.


### Additional scheduled validation — 02:55 UTC

A later scheduled five-minute cycle changed Fresh Rotation membership while
Pure-BS selection remained bounded at 60. The registry moved from 69 to 70
opportunities and emitted exactly two allowed events:

```text
OPPORTUNITY_CREATED=1
SOURCE_PROVENANCE_CHANGED=1
```

TKOUSDT changed from `BOTH` to `PURE_BS_ONLY` while retaining
`UO-8fcbde46f417d503b817`. This is the forward proof that source membership may
change without creating a new identity for the same persistent opportunity.

Latest event ledger after that cycle:

```text
OPPORTUNITY_CREATED=70
SOURCE_PROVENANCE_CHANGED=1
UNKNOWN_EVENT=0
```

The service remained `Result=success`, exit status 0, with every authority and
execution mutation guard still false.


## FAST Strength ingress extension — 28 Sep 2026

Phase-1 source preservation is extended additively with
`SPOT_V4_FAST_STRENGTH_INGRESS_V1`. The original Pure-BS and Fresh-Rotation
contracts remain unchanged and fail-closed on their own freshness rules.
FAST-strength is optional/fail-open and cannot reduce or replace the existing
union.

An active FAST-strength row can create or rearm an opportunity identity when
its `episode_id` changes. This is specifically intended to prevent a current
Sonar leader from being trapped behind a days-old Canonical READY generation.

New source classes are additive:

```text
FAST_STRENGTH_ONLY
MULTI_SOURCE
```

The legacy exact Pure-BS + Fresh-Rotation overlap continues to emit `BOTH`
for compatibility.

FAST-strength source freshness is checked twice: original evidence freshness is
enforced by the ingress producer, and the resulting ingress snapshot must be no
older than 10 minutes when consumed by Unified Opportunity.

No direct strategy, entry, READY, Paper, Telegram, BE, or LIVE authority is
introduced.
