# SPOT V4 — Unified Market Context V1 Runtime Closeout

Status: **DEPLOYED / FORWARD VERIFIED / RESEARCH-ONLY**

Date: 2026-09-22  
Repository: `Shingiwoo/bottrade-spot`

## Result

Phase 2 is deployed downstream of the completed Phase-1
`SPOT_V4_UNIFIED_OPPORTUNITY_V1` contract.

```text
UNIFIED OPPORTUNITY
        ↓
UNIFIED MARKET CONTEXT
        ↓
future Phase 3 consumer
```

Phase 2 attaches point-in-time market observations to the existing
`opportunity_id`. It has no trading decision authority.

## Git provenance

Implementation:

- PR #198 — Unified Market Context V1
- merge SHA: `8c514bc370115e2c80222a775aad78314b7b6f25`

Concurrency closeout:

- PR #199 — serialize the Phase-2 state writer with an exclusive advisory lock
- final deployed source SHA:
  `c806168ce87fd4cd0668f04ebd0a0f7b63fd178f`

Runtime blobs at final source:

```text
screener_v33/spot_v4/unified_market_context_v1.py
834cb5de7f73d22edb290526974eea1ae9ab1a8c

scripts/spot_v4_unified_market_context_v1.py
09bbeb5875ea1ce750ee2d42b2d9fe737743bed8

scripts/spot_v4_strategy_matrix_shadow_v1.py
eba19af3f23277cd74d0a0dd0126b8f6ae9cdb66
```

Phase-1 runtime blobs were rechecked and remain unchanged:

```text
screener_v33/spot_v4/unified_opportunity_v1.py
c638a1734490f236c2bb46c3ca8ac318de8c23e2

scripts/spot_v4_unified_opportunity_v1.py
0f7a16b0419503a4118382706020f9e38fe10c4b
```

## Validation

Targeted staging regression after the runner-lock repair:

```text
18 passed
```

Covered:

- Phase-2 Unified Market Context V1;
- Phase-1 Unified Opportunity regression;
- existing source-neutral Causal Market Context V1 regression;
- causal/future-source boundary;
- upstream freshness and identity corruption;
- material-change event semantics;
- exclusive state-writer lock.

## Runtime verification

Current opportunity cohort at deployment:

```text
PURE_BS_ONLY        = 60
FRESH_ROTATION_ONLY = 10
BOTH                = 0
UNIFIED OPPORTUNITY = 70
```

Production Phase-2 manual verification after final runner lock:

```text
opportunities       = 70
context_complete    = 70
context_incomplete  = 0
errors              = 0
global_errors       = 0
runtime_seconds     = 8.736871
events_emitted      = 0
runner_lock         = EXCLUSIVE_FLOCK
```

First natural post-lock scheduler cycle:

```text
service start       = 2026-09-22 03:35:04Z
service exit        = 2026-09-22 03:35:20Z
Result              = success
ExecMainStatus      = 0

Phase 1 union        = 70
Phase 2 contexts    = 70
context_complete    = 70
context_incomplete  = 0
global_errors       = 0
runtime_seconds     = 14.84716
events_emitted      = 5
runner_lock         = EXCLUSIVE_FLOCK
```

The five events are material market-context state transitions observed on the
new 5-minute boundary, not execution/trading events.

Identity parity:

```text
Phase-1 opportunity_id set
=
Phase-2 opportunity_id set

70 / 70
```

## Natural scheduler ownership

No new timer or workload was created.

The existing timer remains the owner:

```text
spot-v4-strategy-matrix-shadow-v1.timer
enabled = YES
active  = YES
cadence = 5 minutes
```

Execution chain:

```text
Strategy Matrix research cycle
        ↓
Unified Opportunity sidecar
        ↓ only after same-cycle Phase-1 PASS
Unified Market Context sidecar
```

Both sidecars remain fail-open with respect to the existing research scheduler.

## Market-data contract verification

The implementation was checked against the current official Binance Spot API
documentation in the official `binance/binance-spot-api-docs` repository.

Relevant contract:

```text
GET /api/v3/klines
```

The official documentation defines:

- kline identity by open time;
- a close-time field in each returned bar;
- `endTime` in UTC;
- supported intervals including 5m, 15m, 1h and 4h;
- maximum `limit=1000`.

BOTTRADE-SPOT's existing `BinancePublicClient.get_klines()` passes an
as-of timestamp as `endTime`, and `klines_to_frame()` then rejects every
bar whose `close_time` is later than the as-of timestamp. Phase 2 reuses
that closed-candle boundary rather than introducing another market-data
interpretation.

Official source:
`binance/binance-spot-api-docs/rest-api.md#klinecandlestick-data`.

## Concurrency observation and repair

During deployment verification, one manual Phase-2 run overlapped the natural
5-minute timer. The underlying trading state was unaffected, but two writers
could read the same prior telemetry state and append redundant
`MARKET_CONTEXT_STATE_CHANGED` observations.

PR #199 closes this observability race by serializing the complete Phase-2
read/build/write sequence with:

```text
fcntl.flock(..., LOCK_EX)
```

The lock does not change market-context semantics or trading authority.

## Safety boundary

Final deployment preserves:

```text
OPPORTUNITY_MUTATION = NO
PROVENANCE_MUTATION  = NO
STRATEGY_MUTATION    = NO
READY_MUTATION       = NO
PAPER_MUTATION       = NO
TELEGRAM_MUTATION    = NO
BE_MUTATION          = NO
LIVE_ORDER_CHANGE    = NO

DECISION_AUTHORITY   = NONE
EXECUTION_EFFECT     = NONE
SHADOW_ONLY          = YES
```

Phase 2 therefore remains a context/evidence layer only. It must not be used
as a strategy, qualification or READY gate until a later phase explicitly
owns and validates that decision contract.

## Verdict

```text
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY
PHASE_2_STATUS=COMPLETE
```
