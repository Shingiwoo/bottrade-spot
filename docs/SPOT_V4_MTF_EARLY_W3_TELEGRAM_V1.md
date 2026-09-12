# Spot V4 MTF Early-W3 Telegram V1

Status: **ACTIVE OBSERVABILITY CANDIDATE / NO ENTRY AUTHORITY**

## Purpose

This observer turns the validated MTF Early-W3 research profile into an immediate Telegram `DETEKSI AWAL` pattern notification while forward evidence continues to accumulate.

The alert is intentionally allowed before the profile has promotion authority. Telegram observability and trading authority are separate concerns.

## Pattern progression

`15M early LL/LH -> LH reclaim -> W1 impulse -> 30M W2/Fib 0.383-0.5 -> 15M refinement -> W3 candidate`.

Eligible first-alert states are:

- `W1_IMPULSE_CONFIRMED`
- `W2_30M_FIB_ZONE_PROVISIONAL`
- `W2_30M_FIB_ZONE`
- `ENTRY_REFINEMENT_15M`
- `W3_ENTRY_CANDIDATE`

The first eligible stage can notify immediately after the one-time no-backfill bootstrap is complete. Later stage changes are retained in research state even when no second Telegram message is sent.

## Zero-delay architecture

The existing canonical `DETEKSI AWAL` notifier runs first in the active paper-owner wrapper. Only after that call returns, the wrapper launches the MTF observer as a detached child process with `subprocess.Popen`.

Therefore:

- canonical `DETEKSI AWAL` does not wait for MTF scanning;
- READY does not wait for MTF scanning;
- one slow MTF scan cannot block the owner cycle;
- the child uses a non-blocking file lock so scheduler cycles cannot accumulate duplicate workers.

The default scan batch is 60 symbols per cycle. With roughly 480 symbols this gives approximately one full round-robin pass every eight one-minute cycles, while active alerted setups are rechecked first.

## One-time no-backfill bootstrap

On first activation, the observer performs one bounded round-robin baseline of the current undiscovered universe. Eligible setup identities that already exist during this bootstrap are stored as `baseline_setup_keys` and are not sent to Telegram.

This prevents a deployment from flooding the topic with historical/in-flight patterns. The bootstrap is not a trading-pattern delay: it is a one-time deployment cutover guard. After the current universe has been seen once, `bootstrap_complete_at` is frozen and newly appearing setup identities are eligible to notify normally.

With the default 60-symbol batch and an approximately 480-symbol universe, baseline completion is expected after roughly eight scheduler cycles, subject to Binance/API latency and universe changes.

## Runtime layout

The Git repository keeps the profile under `research/mtf_early_w3_profile_v1.py`. In the active VPS layout the app and research roots are siblings:

- `<runtime>/app/scripts/spot_v4_mtf_early_w3_telegram_v1.py`
- `<runtime>/research/mtf_early_w3_profile_v1.py`

The loader accepts both repository layout and active runtime layout and fails closed if the profile cannot be loaded.

## Market-data semantics

The observer requests Binance Spot `GET /api/v3/klines` with `interval=15m`, `limit=96`, and `endTime=now-1ms`. Only candles whose `close_time < evaluation_time` are admitted.

30M context is derived locally from admitted 15M candles. A full closed 30M candle requires two closed 15M constituents. One constituent is represented only as provisional context.

The Telegram `Harga Candle` and `Waktu Candle` fields are sourced from the same last closed 15M candle. This explicitly prevents the historical price-time mismatch that previously affected early-detection messages.

## Universe

The source universe is the existing `forward_high_mover_v4.json` active tracker. The newest active checkpoint row per symbol is selected. New pre-discovery scanning prioritizes symbols whose `first_discovered_at` is still empty. Active already-alerted MTF setups are rechecked before the round-robin universe for stage progression and invalidation evidence.

No change is made to the canonical discovery denominator or candidate ranking.

## Telegram

The observer reuses the configured `🔎 DETEKSI AWAL` Telegram chat/thread. The presentation is distinct:

`🔎 DETEKSI AWAL — POLA MTF`

It includes candle-synchronized price/time, MTF stage, 30M Fib 0.383/0.500 when available, and research confluence score.

Every message ends with `⚠️ Belum signal entry.`

A setup identity is derived from symbol + 15M Elliott origin LL + target LH. Per-symbol cooldown defaults to six hours to limit alert spam.

## Forward evidence

Observer state:

`<runtime>/research/mtf_early_w3_telegram_v1.json`

Append-only event journal:

`<runtime>/research/mtf_early_w3_telegram_v1.jsonl`

For every notified setup the observer stores:

- first stage;
- candle-synchronized first price/time;
- stage progression;
- 30M Fib zone;
- FVG/demand overlap;
- 15M volume context;
- research confluence score;
- sampled MFE/MAE;
- first +4%, +8%, +12%, +20% timestamps;
- structure invalidation when observed;
- 24-hour maturity status.

Forward outcome collection uses the latest tracker market price and does not feed outcomes back into the classifier.

## BIGTIME fixture

BIGTIME remains the first positive reference fixture. Causal replay found:

- `ENTRY_REFINEMENT_15M` around 2026-09-12 01:14:59 WIB at approximately 0.00678;
- closed 30M W2/Fib confirmation around 01:29:59 WIB;
- `W3_ENTRY_CANDIDATE` around 03:14:59 WIB;
- legacy `DETEKSI AWAL` only at 05:17:39 WIB.

This is evidence that the MTF observer can expose useful structure materially earlier than the older discovery event. It is not evidence of win rate.

## Safety invariants

- `AUTHORITY=OBSERVABILITY_ONLY`
- `ENTRY_AUTHORITY=NO`
- `READY_MUTATION=NO`
- `STRATEGY_MUTATION=NO`
- `RISK_MUTATION=NO`
- `ROOM_MUTATION=NO`
- `CANONICAL_DISCOVERY_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`
- `CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY=NO`

Promotion into Entry Planner requires a separate versioned evaluation of accumulated forward evidence.

## 2026-09-12 — MTF Early-W3 Fast Cadence V1

- Reduced MTF pattern-observer revisit latency without adding work to canonical `DETEKSI AWAL` or READY.
- The existing five-minute paper-owner launch now starts a detached cadence runner that performs up to five target-60-second MTF cycles while holding the same non-blocking observer flock.
- Each cycle prefetches the exact V1-selected universe with a bounded thread pool (`6` workers default, hard cap `8`) and then executes the unchanged V1 state/dedupe/Telegram logic from the in-memory frame cache.
- Scan batch defaults to `100` symbols (current V1 hard cap). With the observed ~153 undiscovered symbols, a complete universe is covered within approximately two target one-minute cycles rather than 10–15 minutes under the old 60-symbol/five-minute schedule.
- Binance Spot klines cost 2 request weight each. A 100-symbol pass uses about 200 request weight, bounded well below the current 6000/minute Spot request-weight limit before other application traffic.
- One-time no-backfill bootstrap, setup identity, six-hour symbol cooldown, synchronized candle price/time, and forward evidence collection are unchanged.
- `CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY=NO`, `READY_DELAY_DEPENDENCY=NO`, `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`.

