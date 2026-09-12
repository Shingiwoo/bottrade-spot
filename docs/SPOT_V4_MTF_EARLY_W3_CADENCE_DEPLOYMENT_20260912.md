# Spot V4 MTF Early-W3 Cadence Deployment — 2026-09-12

## Scope

This document records the production deployment evidence for the fast MTF Early-W3 Telegram observer cadence introduced by PR #46.

The change is observability/research only. It does not grant entry authority and does not mutate READY, strategy qualification, risk, room, SMC, or live-order behavior.

## Git provenance

- Source PR: #46 — `perf(spot-v4): accelerate MTF early-W3 Telegram cadence`
- Merge SHA: `ee13285a6268eee0ac097c9f589bd7b93aa2ac1c`
- Runtime root: `/home/coin_screener_v4_0_0_rc1_1`

### Exact runtime blob parity

`app/scripts/spot_v4_mtf_early_w3_telegram_cadence_v1.py`

- Git blob: `e6a9fec184b10094e74a348a1917955e587dd8c9`
- Runtime blob: `e6a9fec184b10094e74a348a1917955e587dd8c9`
- Result: `PASS`

`app/scripts/spot_v4_paper_rearm_rc1_1_canary_v1.py`

- Git blob: `b7d921d54bbaebcd8c2cb3a428119d9235b13738`
- Runtime blob: `b7d921d54bbaebcd8c2cb3a428119d9235b13738`
- Result: `PASS`

## Activation evidence

The MTF observer bootstrap completed before cadence promotion:

- `bootstrap_complete_at = 2026-09-12T03:40:08.032394Z`
- baseline historical setups were suppressed from Telegram backfill.

After the cadence deployment, production observer state was seen advancing between the normal five-minute paper-owner launches:

- observed cycle A: `2026-09-12T04:26:07.102269Z`
- observed cycle B: `2026-09-12T04:28:10.054396Z`

The second observed cycle reported:

- `scanned = 98`
- `classified = 98`
- `errors = []`
- `failed = 0`
- `authority = OBSERVABILITY_ONLY`
- `entry_authority = NO`
- `ready_mutation = false`
- `live_order_change = false`

This is operational evidence that the detached cadence is running between the five-minute owner launches. It is not a claim that every symbol is revisited in exactly 60 seconds; actual revisit time remains bounded by universe size, network latency, and the configured batch/concurrency limits.

## First prospective forward alerts observed

At verification time the forward state contained five naturally emitted MTF alerts:

- `MANAUSDT` — first stage `W1_IMPULSE_CONFIRMED`, first candle `2026-09-12T03:59:59.999Z`, first alert `2026-09-12T04:00:07.439558Z`.
- `MSFTBUSDT` — first stage `W1_IMPULSE_CONFIRMED`, later progressed to `INVALID`.
- `MUUBUSDT` — first stage `W1_IMPULSE_CONFIRMED`.
- `VANAUSDT` — first stage `W1_IMPULSE_CONFIRMED`.
- `XVGUSDT` — first stage `W2_30M_FIB_ZONE_PROVISIONAL`, later returned to `W1_IMPULSE_CONFIRMED`.

These are forward evidence records only and must not be interpreted as win rate or entry-quality conclusions.

## Cadence design

The five-minute paper-owner wrapper still performs canonical `DETEKSI AWAL` first. Only after that call returns does it launch the detached cadence runner.

The cadence runner:

- performs up to five bounded cycles per owner launch;
- targets a 60-second interval;
- prefetches the exact V1-selected symbols;
- defaults to six workers with a hard cap of eight;
- defaults to a batch of 100 symbols;
- reuses the unchanged V1 state/dedupe/Telegram logic through an in-memory frame cache;
- holds the existing MTF observer flock so overlapping workers do not accumulate.

The MTF observer therefore has no dependency in the canonical `DETEKSI AWAL` or READY critical path.

## Safety invariants

```text
CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY = NO
ENTRY_AUTHORITY                         = NO
READY_MUTATION                          = NO
STRATEGY_CHANGE                         = NO
RISK_CHANGE                             = NO
ROOM_CHANGE                             = NO
SMC_DEFINITION_CHANGE                   = NO
LIVE_ORDER_CHANGE                       = NO
```

## VPS receipt

Deployment receipt:

`/mnt/spot/ext/tmp/spot_v4_mtf_early_w3_cadence_ee13285.deploy.receipt.txt`
