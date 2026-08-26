# SPOT V4 Major Mover Telegram V1

## Purpose

`SPOT_V4_MAJOR_MOVER_TELEGRAM_V1` is a research-only Telegram sidecar that ranks
**existing Spot V4 candidates** by relative potential to continue into a large
move from the current price.

It does not discover a new trading universe and does not create a trade signal.
The canonical Spot V4 engine remains the sole owner of WATCH / ARMED / READY and
paper signal semantics.

User-facing topic:

```text
🟣 POTENSI KENAIKAN BESAR
```

The topic is intentionally separate from `SIAP ENTRY`.

```text
🟣 POTENSI KENAIKAN BESAR
= relative major-mover ranking
= NOT an entry instruction

🔥 SIAP ENTRY
= canonical Spot V4 READY timing
```

## Safety contract

```text
MODEL=SPOT_V4_MAJOR_MOVER_TELEGRAM_V1
SCHEMA_VERSION=1.0.0
CLASSIFICATION=RESEARCH_HEURISTIC_NOT_CALIBRATED_PROBABILITY

PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
RANKING_MUTATION=NO
EXECUTION_EFFECT=NONE
MI_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO

PUBLIC_MARKET_FETCH=ONE_24H_TICKER_PER_CYCLE
KLINE_MARKET_FETCH=NO
```

The sidecar must never:

- create READY;
- alter room, risk, SMC, anti-chase, freshness, FAIR, or max-symbol policy;
- create an order;
- mutate CQMI or Market Intelligence;
- write to the canonical `paper/telegram_delivery_v4.json` store;
- change the full-owner, FAIR, CQMI, Terminal Impulse, or MI scheduler;
- call Binance kline endpoints per candidate.

## Candidate universe

Only symbols already present in current Spot V4 event/checkpoint state are
eligible.

Active states:

```text
V4_WATCH
V4_WATCH_CONFIRMATION
V4_ARMED
V4_ARMED_SHADOW
V4_READY_CANDIDATE_SHADOW
V4_SHADOW_READY
```

The following may be analyzed but are never allowed into the active Telegram
shortlist:

```text
V4_BLOCKED_CURRENT_GENERATION
V4_READY_STALE_NOT_FROZEN
```

The event tail and owner checkpoint are reconciled by timestamp. A newer owner
checkpoint may supersede an older event record; the sidecar must not preserve an
older WATCH state merely because `events.jsonl` exists.

## Market-data contract

V0.2 manual research fetched one 24h ticker plus 15m/1h klines per symbol. V1
removes that repeated kline work.

Per natural sidecar cycle:

```text
one Binance /api/v3/ticker/24hr snapshot
        +
existing Spot V4 local rolling frame cache
        ↓
major-mover features
```

The local frame source is:

```text
<runtime>/research/
spot_v4_incremental_generation_frame_cache_v1/
frames/<SYMBOL>.bin
```

Only the already-written cache loader is reused. No delta fetch, Binance client,
or cache refresh path is allowed from this sidecar.

Cached closed 15m and 1h candles provide:

- EMA13 and EMA34 position/slope;
- RSI14;
- 15m volume acceleration ratio;
- ATR percentage.

The 24h ticker provides:

- current price;
- 24h percentage move;
- 24h high/low position;
- quote-volume liquidity.

If a candidate has no valid local frame cache, it is skipped and reported in
`cache_errors`; missing cache does not block the canonical Spot engine.

## Ranking semantics

The initial V1 scoring intentionally preserves the temporary V0.2 heuristic so
forward evidence can later determine whether it has predictive value.

Approximate +50 score:

```text
0.24 flow quality
+0.20 Spot V4 readiness
+0.17 freshness
+0.17 remaining-edge proxy
+0.10 liquidity
+0.12 volatility suitability
-0.18 chase risk
```

The +100 score starts below the +50 score and applies additional penalties for:

- high RSI / extension;
- weak or missing volume acceleration;
- weak flow;
- stale candidate state;
- blocked state;
- elevated chase;
- already-consumed 24h move.

Hard invariant:

```text
P100_SCORE <= P50_SCORE
```

These values are **ranking scores**, not empirical probabilities. A score of 80
does not mean an 80% chance of a +50% or +100% move.

## Active shortlist contract

The Telegram leaderboard contains at most five candidates.

A shortlisted candidate must be:

```text
active Spot V4 state
AND fresh / still usable
AND not high / very-high chase
AND sufficiently strong +50 or +100 research classification
```

Blocked and stale candidates remain research evidence only.

## Telegram design

V1 uses a **single editable leaderboard message** rather than one message per
candidate. This prevents Telegram amplification while the heuristic is still
uncalibrated.

Dedicated route:

```text
TELEGRAM_CHAT_MAJOR_MOVER
TELEGRAM_MAJOR_MOVER_CHAT_ID

TELEGRAM_THREAD_MAJOR_MOVER
TELEGRAM_MAJOR_MOVER_THREAD_ID
```

A dedicated thread ID is mandatory when Telegram delivery is enabled. The bot
may fall back to the existing Spot chat ID, but it must not fall back to an
existing WATCH/SMC/READY thread.

The feature is disabled by default:

```text
SPOT_V4_MAJOR_MOVER_TELEGRAM_ENABLED=0
```

Independent delivery state:

```text
<runtime>/research/
spot_v4_major_mover_telegram_v1/
telegram_state.json
```

Only one `message_id` is retained. A changed leaderboard edits that message; an
identical rendered message is deduplicated.

Canonical Spot Telegram state remains untouched:

```text
<runtime>/paper/telegram_delivery_v4.json
```

## Example user-facing output

```text
🟣 POTENSI KENAIKAN BESAR

Ranking research kandidat Spot V4 — BUKAN sinyal beli.
+50% / +100%+ adalah skor potensi relatif, bukan probabilitas terkalibrasi.

#1 XXX/USDT
Tahap: ARMED — menunggu trigger final
Potensi +50%: TINGGI (82/100)
Potensi +100%+: SEDANG (61/100)
Skor Major Mover: 75/100
Pergerakan terpakai: RENDAH
Sisa ruang kenaikan: TINGGI
Flow: KUAT | Risiko kejar: RENDAH
Tindakan: PANTAU — MENUNGGU TRIGGER FINAL
```

If a candidate is already READY, the action is deliberately:

```text
LIHAT TOPIK SIAP ENTRY — IKUTI SIGNAL CANONICAL
```

The major-mover topic never replaces the canonical entry plan.

## Research outputs

Bounded current snapshot only:

```text
<runtime>/research/
spot_v4_major_mover_telegram_v1/
latest_summary.json
```

There is no raw market JSONL, raw kline archive, or unbounded sidecar event log.
Forward calibration should later use CQMI/PQR and lifecycle outcomes rather than
turning this current-state Telegram file into a historical truth source.

## Promotion criteria

V1 must remain research-only until forward cohorts can compare at minimum:

```text
P50 / P100 score buckets
vs
+20 / +50 / +100 forward outcomes
MFE / MAE
time-to-20 / time-to-50 / time-to-100
TP1_FIRST / STOP_FIRST for canonical READY signals
precision AND recall
```

No heuristic score may become a production READY gate merely because it looks
plausible on a small retrospective sample.


## Cache eligibility before market-scan truncation

The local Spot V4 frame cache is a hard prerequisite for technical ranking.

Processing order:

1. read current Spot V4 candidates;
2. keep only candidates with an existing local frame-cache file;
3. apply the 24h market prefilter;
4. apply max_market_scan truncation;
5. compute technical major-mover scores.

A missing cache file must not consume a market-scan slot.

This change is research coverage only. It does not fetch missing klines,
does not call the frame-cache delta-fetch path, does not mutate the cache,
does not alter WATCH / ARMED / READY ownership, does not alter canonical
Spot ranking, and does not alter the SIAP ENTRY Telegram path.

The runtime summary additionally reports cache-eligible and cache-missing
candidate counts. Actual cache decode or validation failures remain reported
separately as cache_error_count.
