# Spot V4 Forward Latency Fast-Path V1

Date: 2026-09-13
Status: RESEARCH / SHADOW ONLY
Model: `SPOT_V4_FORWARD_LATENCY_FASTPATH_V1`
Execution effect: `NONE`

## Problem verified from natural post-watermark evidence

The P2/P3 repair activated at `2026-09-12T09:03:28Z` and produced two first natural owner registrations: QTUMUSDT and C98USDT. Direct Binance Spot candle inspection plus runtime provenance showed that P3 was not the source of the delay. In both cases the bullish impulse was already mature before owner registration, so `WAIT_15M_CHOCH` correctly refused to reconstruct pre-registration structure.

Observed timeline:

| Symbol | first_discovered_at | first scheduler-ledger publication | early observer registration | P2 observation | owner registration |
| --- | --- | --- | --- | --- | --- |
| QTUMUSDT | 2026-09-12T16:02:34.524Z | 2026-09-12T16:05:13.117833Z | 2026-09-12T16:09:00.012958Z | 2026-09-12T16:10:56.209620Z | 2026-09-12T16:11:01.616682Z |
| C98USDT | 2026-09-12T18:17:34.437411Z | 2026-09-12T18:25:35.769869Z | 2026-09-12T18:25:47.620710Z | 2026-09-12T18:30:57.007551Z | 2026-09-12T18:31:02.364488Z |

This separates latency into two layers:

1. **Producer publication lag**: the immutable discovery timestamp can predate its next scheduler-ledger snapshot. Measured examples were about 159 seconds for QTUM and 481 seconds for C98.
2. **Downstream phase stacking**: Early Entry, Macro Context, Strategy Matrix, P2, owner-native provenance and P3 are scheduled independently, mostly on five-minute cadences. A fresh ledger publication can therefore wait for several independent phase boundaries.

P2 -> owner itself is not slow: both natural routes were registered by the owner roughly five seconds after their P2 snapshot.

## Repair scope

V1 addresses only layer 2. It does **not** claim to fix the producer publication lag.

The coordinator polls the existing scheduler ledger every minute. It acts only when the latest producer snapshot exposes a previously unprocessed detection whose `first_discovered_at` is at or after the coordinator activation watermark. It then runs the already-existing research chain sequentially:

```text
scheduler_selection_v1.jsonl
        ↓
Early Entry register_new only
        ↓
Macro Context Shadow V1
        ↓
Strategy Matrix Shadow V1
        ↓
P2 Arbitrator V2
        ↓
Owner Native Provenance V1.1
        ↓
P3 Causal Provenance Gate V1.1
```

The existing five-minute services/crons remain installed and are the fallback path. V1 does not replace an existing authority.

## Forward-only rules

- The coordinator creates its own immutable `ACTIVATION_WATERMARK` on first activation.
- Detections before that watermark are ignored and never replayed.
- A detection is attempted at most once per producer snapshot; a later scheduler snapshot can retry a detection that failed the fast registration step.
- Successfully processed detections are recorded and are not selected again by the fast path.
- The native owner continues to use the existing P2/P3 watermark `2026-09-12T09:03:28Z`; the coordinator does not reset it.
- No historical CHoCH/BOS reconstruction is introduced.

## Safety contract

The coordinator asserts the existing research outputs remain fail-closed. A fast-path cycle aborts if a checked stage reports READY eligibility, a non-`NONE` execution effect, production/strategy/paper/Telegram mutation, or live-order change.

```text
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
EXECUTION_EFFECT=NONE
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PROMOTION_REGISTRY_CHANGE=NO
P3_CAUSAL_RULE_CHANGE=NO
P4_COHORT_RESET=NO
P4_WATERMARK_RESET=NO
```

No strategy thresholds, promotion registry entries, room/risk rules, 15M CHoCH/BOS semantics, or 5M refinement rules are changed.

## Source-publication observability

For every newly selected detection, the fast-path snapshot records:

- `first_discovered_at`;
- producer `source_observed_at`;
- `source_publication_lag_seconds`.

This explicitly preserves the residual upstream latency so the next forward cohort can determine whether publication lag itself needs a separate producer-side repair.

## Validation

The source-only self-test covers seven invariants:

1. detection identity matches the existing Early Entry contract;
2. pre-watermark detections are excluded;
3. new post-watermark detections are admitted;
4. source publication lag is measured causally;
5. one producer snapshot cannot repeatedly trigger the same detection;
6. already processed detections are not selected again;
7. READY/live mutation assertions and the existing native-owner watermark are preserved.

Runtime deployment must use an exact merged Git SHA, copy the coordinator to `research/spot_v4_forward_latency_fastpath_v1/runner.py`, verify SHA-256 parity, install the versioned systemd service/timer, and retain a deployment receipt.

## Acceptance for this repair

Do not judge this repair by signal count alone. On new natural detections, compare:

```text
ledger publication → fast-path early registration
ledger publication → P2 snapshot
ledger publication → owner registration
ledger publication → P3 state
```

The fast path is considered operationally successful when those post-publication handoffs no longer inherit independent five-minute phase delays. Strategy quality remains a separate forward-evidence decision.
