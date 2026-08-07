# Coin Screener v3.3.28 — Continuation Lifecycle, Exact Ranking, and Shadow Acceptance

## Scope

v3.3.28 addresses the remaining v3.3.27 acceptance gaps without relaxing the quality gates that produced a 2/2 positive and 6/6 negative historical cohort.

### 1. Immutable plan generations

Every eligible Main or Pump plan receives:

- `episode_id`
- `plan_generation_id`
- `plan_generation_number`
- `parent_plan_generation_id`
- `plan_lifecycle`

The identifier is deterministic from symbol, mode, episode, checkpoint, entry, invalidation, and trigger source.

### 2. Continuation re-arm after invalid-before-fill

A terminal `INVALID_BEFORE_READY` may create a new continuation plan generation only when:

- the old plan never reached READY or fill;
- the current checkpoint is later than the invalidation;
- the current mode is `CONTINUATION_RECLAIM`;
- the impulse episode remains active and is not post-pump retrace;
- EMA13 hold, EMA13 rising, and a new higher low are rebuilt;
- the new trade plan is complete;
- a new local base, invalidation, episode, or trigger reference is proven;
- generation count remains within the configured cap.

A `STOP_FIRST`, filled plan, or prior READY can never be resurrected.

### 3. Exact rolling-ranking reconstruction

Missed-mover evidence now uses:

- stated local screenshot time `10:33 +07:00` as an auditable input;
- cross-sectional timestamp inference within a bounded time window;
- last aggregate trade at or before the selected screenshot time;
- first aggregate trade at or after the minute-aligned 24h rolling-window open;
- one-minute OHLC only as a fail-closed fallback.

Strategy replay remains skipped when exact ranking parity is not proven.

### 4. Real-market positive control registry

The registry requires actual `TARGET_FIRST` evidence for:

- `FAST_RELOAD`
- `PULLBACK`
- `CONTINUATION_RECLAIM`
- `PUMP_SQUEEZE`
- `INITIAL_IMPULSE_15M`

MIRA and MITO continue to provide the first two controls. Missing modes remain `PENDING`, never synthetic PASS.

### 5. Shadow acceptance

The shadow collector can run once or for 24–48 hours and records:

- candidate counts by group, mode, and status;
- candidate-to-READY conversion by mode;
- re-armed candidate count;
- every READY plan generation;
- ordered aggregate-trade outcome (`TARGET_FIRST`, `STOP_FIRST`, or pending);
- real-market positive-control candidates.

## Regression contract

v3.3.28 must preserve:

- MIRA `TARGET_FIRST`;
- MITO `TARGET_FIRST`;
- ADA, OP, LINK, CTSI, EDU, and CELR with no READY;
- Pump phase freshness;
- post-detection candle boundary;
- local continuation invalidation;
- Pullback choppy/decreasing-volume risk gate;
- revalidation accounting invariant.

## Local verification

```text
VERSION=3.3.28
UNIT_TEST_SUITE=232_PASS
PYTHON_COMPILE=PASS
EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS
V3328_SOURCE_CONTRACT_GUARD=PASS
CONTINUATION_REARM_CONTRACT=PASS
EXACT_RANKING_RECONSTRUCTION_CONTRACT=PASS
SHADOW_ACCEPTANCE_CONTRACT=PASS
REAL_MARKET_POSITIVE_CONTROL_REGISTRY=PASS
BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS
```

Network/domain acceptance remains a VPS task.
