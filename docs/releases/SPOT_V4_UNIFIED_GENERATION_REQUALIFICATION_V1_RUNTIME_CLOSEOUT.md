# SPOT V4 — Unified Generation / Requalification / Anti-Chase V1 Runtime Closeout

Status: **DEPLOYED / NATURAL FORWARD VERIFIED / RESEARCH-ONLY**

Date: 2026-09-22  
Repository: `Shingiwoo/bottrade-spot`

## Result

Phase 4 is deployed downstream of the completed Unified Opportunity, Market
Context, and Invalidation contracts:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
        ↓
SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
```

Phase 4 keeps one persistent opportunity identity while separating the lifecycle
of individual execution generations.

A 5m generation invalidation no longer means the research opportunity/thesis is
automatically dead. A 15m thesis invalidation is tracked independently.

Phase 4 has no canonical trading authority.

## Git provenance

Implementation:

- PR #203
- deployed source SHA: `0561bd87e3598c0ee3311ffd37e9c4a5f48d5ce5`

Runtime Git blobs:

```text
screener_v33/spot_v4/unified_generation_requalification_v1.py
b3ea4e1249971fccc7c51321a1b1ea5e7d41066a

scripts/spot_v4_unified_generation_requalification_v1.py
820ec5dfc3a7b266f97207a2ba17c3d1f3c764f2

scripts/spot_v4_strategy_matrix_shadow_v1.py
1d7776cd84ec521de02a6d6d30d7d0469526d0b1
```

Runtime Git-blob parity: **PASS 3/3**.

Runtime SHA256:

```text
module
e460ac6b8c30068b018b4a08422d9f7b543399fb985b364862e936e56072d3f6

runner
090263228f564011d915925677b6de59cc40b175905bd3b519720738a871de7e

strategy-matrix scheduler hook
c9a9feced7cd298e95b39718e82c0cd9caf85238863dbf712c2e2b9a638e6eaa
```

## Phase-4 contract

### Persistent opportunity vs generation

```text
opportunity_id
   ├─ Generation 1
   │    └─ 5m invalidation → generation terminal
   │
   ├─ WAIT_REQUALIFICATION
   │
   └─ fresh causal generation may open later
```

A terminal generation does not mutate or replace `opportunity_id`.

### Frozen invalidation anchors

At generation birth, Phase 4 freezes:

- generation origin reference;
- 5m generation anchor;
- 15m thesis anchor;
- generation sequence;
- parent generation identity.

Later Phase-3 snapshots do not widen or trail those frozen anchors.

```text
STOP_WIDENING=FORBIDDEN
```

### Fresh generation requalification

After a generation break, a new research generation requires fresh causal 5m
structure after the invalidation boundary:

```text
new confirmed 5m LOW
        ↓
later confirmed 5m HH
        ↓
fresh generation candidate
```

A price recovery alone is insufficient.

### Thesis reset

After a frozen 15m thesis anchor breaks, the current thesis remains invalid
until a fresh post-invalid 15m low→HH sequence appears.

The opportunity identity remains persistent so a future thesis reset can be
observed without pretending the old generation survived.

### Anti-chase

A re-entry premium of 3.0% relative to the previous generation origin is
recorded as **research telemetry only**, not as a canonical production
threshold.

If the premium is at least 3.0% and there is no new post-invalid 15m base:

```text
WAIT_REBASE_CANDIDATE
```

If a new 15m base is confirmed:

```text
REBASED_AFTER_EXPANSION
```

and a new research generation may proceed if other conditions pass.

## Validation

Targeted regression:

```text
Phase 1 + Phase 2 + Phase 3 = 20 / 20 PASS
Phase 4                    = 12 / 12 PASS
TOTAL                      = 32 / 32 PASS
```

Python compile: **PASS**.

Live staging:

```text
Phase-1 opportunities       = 70
Phase-3 opportunities       = 70
Phase-4 opportunities       = 70
opportunity identity parity = PASS

first staging state:
GENERATION_ACTIVE_RESEARCH = 29
WAIT_GEOMETRY              = 31
WAIT_RETEST_CANDIDATE      = 10

static second-cycle spurious events = 0
```

## Natural scheduler verification

No new timer or systemd workload was added.

Existing owner:

```text
spot-v4-strategy-matrix-shadow-v1.timer
enabled = YES
active  = YES
cadence = 5 minutes
```

Natural post-deploy cycle:

```text
start          = 2026-09-22T05:15:01Z
exit           = 2026-09-22T05:15:22Z
Result         = success
ExecMainStatus = 0
```

Natural Phase-4 state:

```text
opportunities                    = 70
generation active                = 31
generation inactive              = 39

GENERATION_ACTIVE_RESEARCH       = 31
THESIS_INVALIDATED_RESEARCH      = 2
WAIT_GEOMETRY                    = 19
WAIT_REQUALIFICATION             = 9
WAIT_RETEST_CANDIDATE            = 9

ANTI_CHASE CLEAR                 = 33
ANTI_CHASE NOT_EVALUATED         = 37

natural-cycle events emitted     = 12
runner lock                      = EXCLUSIVE_FLOCK
runtime seconds                  = 0.022643
```

Identity parity on the same natural boundary:

```text
Phase 1 IDs = 70
Phase 3 IDs = 70
Phase 4 IDs = 70

P1 == P3 = PASS
P3 == P4 = PASS
```

Current Phase-4 event ledger after initial materialization plus the natural
scheduled cycle:

```text
GENERATION_LIFECYCLE_INITIALIZED = 70
GENERATION_INVALIDATED           = 9
THESIS_INVALIDATED               = 2
GENERATION_LIFECYCLE_STATE_CHANGED = 1

FRESH_GENERATION_OPENED          = 0
ANTI_CHASE_WAIT_REBASE           = 0

UNKNOWN_EVENT                    = 0
EXECUTION_EFFECT_EVENT           = 0
```

The absence of a natural `FRESH_GENERATION_OPENED` or
`ANTI_CHASE_WAIT_REBASE` event in this first post-deploy cycle is not treated
as evidence that those branches have market edge. Their state-machine behavior
is covered by deterministic tests; natural forward evidence must accumulate
without changing this deployment cohort.

## Causal market-data contract

Phase 4 performs no new exchange fetch. It consumes the exact Phase-3 snapshot.

Phase 3 remains responsible for using only closed Binance Spot 5m/15m candles
at or before the frozen Phase-2 observation boundary and rejecting future bars.

The official Binance Spot REST `GET /api/v3/klines` contract was rechecked on
2026-09-22 before Phase-4 implementation; the intervals and close-time
semantics used by Phase 3 remain supported.

## Manual invocation note

A direct Phase-4 runner invocation from an arbitrary working directory initially
failed because `screener_v33` was not on `PYTHONPATH`.

This is not the scheduler runtime configuration.

The existing systemd owner explicitly uses:

```text
WorkingDirectory=/home/coin_screener_v4_0_0_rc1_1/app
PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app
```

The runner passed when invoked with that exact environment, and the later
natural scheduled full chain also completed successfully. No permission or
environment boundary was weakened.

## Evidence hashes

Natural Phase-4 evidence:

```text
latest.json
46182cb452fbd381fffc034f3f2eedb5c859d663838cfcbcdb63778ee306011c

latest_summary.json
007ff8317ed1d2185eb7ab56bc99d05af896e923a9c550914ad0c03c8764c40f

events.jsonl
ad1ae7b2c4797e3a4016313077afb9e9a636b54be961843d3f130bec7a9e3001
```

Pre-documentation-sync VPS receipt hashes:

```text
deploy.receipt.txt
60407c7e564a3ca7670090a04b6f6473265e221f7d12e1c64f95d317fa3edd5d

manifest.json
fbece877145b389ba55e4d05856f6397de7627b684b8cadbed341fc9ba00f00a
```

These receipt hashes are intentionally labeled pre-documentation-sync because
the receipt is updated once more after this closeout PR is merged.

## VPS receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1-20260922/
├── deploy.receipt.txt
└── manifest.json
```

## Safety boundary

```text
OPPORTUNITY_MUTATION    = NO
MARKET_CONTEXT_MUTATION = NO
STRATEGY_MUTATION       = NO
ENTRY_MUTATION          = NO
INVALIDATION_MUTATION   = NO
READY_MUTATION          = NO
PAPER_MUTATION          = NO
TELEGRAM_MUTATION       = NO
BE_MUTATION             = NO
LIVE_ORDER_CHANGE       = NO

DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
SHADOW_ONLY             = YES
STOP_WIDENING           = FORBIDDEN
```

## Verdict

```text
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY

PHASE_1_STATUS=COMPLETE
PHASE_2_STATUS=COMPLETE
PHASE_3_STATUS=COMPLETE
PHASE_4_STATUS=COMPLETE
```

Phase 4 is operationally closed. Its natural forward cohort must continue
without changing canonical READY or production trading policy.
