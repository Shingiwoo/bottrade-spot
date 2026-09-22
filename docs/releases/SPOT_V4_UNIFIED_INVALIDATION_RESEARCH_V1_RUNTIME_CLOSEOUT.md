# SPOT V4 — Unified Invalidation Research V1 Runtime Closeout

Status: **DEPLOYED / NATURAL FORWARD VERIFIED / RESEARCH-ONLY**

Date: 2026-09-22  
Repository: `Shingiwoo/bottrade-spot`

## Result

Phase 3 is deployed downstream of the completed Phase-1 and Phase-2 contracts:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
```

Phase 3 separates generation-level invalidation evidence from thesis-level
invalidation evidence. It has no canonical trading authority.

## Git provenance

Implementation:

- PR #201
- deployed source SHA: `c6946009d2a77ca32fdd47a90ef9d5901cc327aa`

Runtime Git blobs:

```text
screener_v33/spot_v4/unified_invalidation_research_v1.py
5219aecdecf93e8db8248a14e110310959888845

scripts/spot_v4_unified_invalidation_research_v1.py
188ebaf53afccfc9064c38825e596b85cf3707d8

scripts/spot_v4_strategy_matrix_shadow_v1.py
cbf703952910ebd54df3bd7673a8faf595869241
```

Runtime hash parity: **PASS 3/3**.

Phase 1 and Phase 2 runtime blobs were rechecked and remain unchanged.

## Phase-3 contract

```text
5M latest causal confirmed swing low
→ GENERATION_INVALIDATION evidence

15M latest causal confirmed swing low
→ THESIS_INVALIDATION evidence
```

Neither is a canonical SL.

Micro invalidation bands are research telemetry only:

```text
<=0.50%  CRITICAL_MICRO
<=0.75%  HIGH_MICRO
<=1.00%  ELEVATED_MICRO
<=1.25%  WATCH_MICRO
> 1.25%  CLEAR
```

The 3.0% thesis-risk ceiling is also research-only. It is used only to separate
deeper-anchor candidates from wait-retest candidates.

Stop widening is explicitly forbidden.

## Validation

Targeted Phase 1 + Phase 2 + Phase 3 regression:

```text
20 / 20 PASS
```

Python compile: PASS.

Live staging smoke before deployment:

```text
Phase-2 opportunities       = 70
Phase-3 rows                = 70
opportunity identity parity = PASS
market-fetch errors         = 0
geometry complete           = 56
geometry incomplete         = 14
runtime                     ≈ 8.82 s
```

The incomplete rows were safe structural states, not market-data fetch errors:
the current reference price was already at/below the latest candidate
structural-low anchor.

## Natural scheduler verification

No new systemd workload was added.

Existing owner:

```text
spot-v4-strategy-matrix-shadow-v1.timer
enabled = YES
active  = YES
cadence = 5 minutes
```

Natural post-deploy cycle:

```text
start               = 2026-09-22T04:25:03Z
exit                = 2026-09-22T04:25:23Z
Result              = success
ExecMainStatus      = 0

Phase-3 opportunities       = 70
geometry complete           = 53
geometry incomplete         = 17
errors                      = 0
events emitted              = 28
runner lock                 = EXCLUSIVE_FLOCK
runtime seconds             = 8.373246
```

Research disposition at that boundary:

```text
DEEPER_STRUCTURAL_ANCHOR_CANDIDATE     = 28
WAIT_RETEST_CANDIDATE                  = 13
GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE = 12
ANCHOR_NOT_BELOW_REFERENCE             = 17
```

Micro-guard telemetry:

```text
CRITICAL_MICRO = 15
HIGH_MICRO     = 6
ELEVATED_MICRO = 7
WATCH_MICRO    = 8
CLEAR          = 21
NOT_EVALUABLE  = 13
```

The event ledger contains only:

```text
INVALIDATION_GEOMETRY_INITIALIZED
INVALIDATION_GEOMETRY_STATE_CHANGED
```

No unknown event and no execution-effect event was observed.

## Binance market-data contract

Phase 3 was checked against the current official Binance Spot API contract for
`GET /api/v3/klines`.

The official contract continues to provide 5m/15m intervals, bar close time,
UTC `startTime/endTime`, and up to 1000 bars per request.

Phase 3 freezes its fetch at the immutable Phase-2 `observed_at` boundary and
explicitly rejects a frame whose latest close time is later than that boundary.

## Operational note

A direct non-privileged manual invocation of the complete Strategy Matrix chain
cannot append to the root-owned Phase-1 event ledger. This is expected for the
SentinelX user and was not repaired by weakening file permissions. The actual
systemd scheduler runs with its existing privilege and completed the natural
post-deploy chain successfully.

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

## VPS receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1-20260922/
├── deploy.receipt.txt
└── manifest.json
```

## Verdict

```text
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY
PHASE_1_STATUS=COMPLETE
PHASE_2_STATUS=COMPLETE
PHASE_3_STATUS=COMPLETE
```

Phase 4 has not been started by this closeout.
