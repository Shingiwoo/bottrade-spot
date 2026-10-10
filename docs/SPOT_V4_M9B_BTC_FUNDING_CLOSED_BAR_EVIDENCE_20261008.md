# M9B BTC closed-bar and Binance funding snapshot provenance (2026-10-08)

**SOP:** SOP-ANALISIS-CRYPTO-v2.1.md and SOP-Weekly-Macro-BTC.md v1.3.
**Scope:** existing Binance SOP V2 collector + optional research-only M9B preview.
**Production authority:** NONE. No macro canonical publication, orders, or event reaction.

## Issue 1 — futures funding identity

The existing SOP V2 collector already fetches Binance USD-M
`GET /fapi/v1/premiumIndex?symbol=BTCUSDT` but discarded its native
`time` field. It therefore could not prove the age of the funding/mark
**snapshot**, even though packet capture time was available.

The additive `_premium_funding_snapshot()` normalizer preserves:
- `premium_snapshot_exchange_time_ms` = the Binance `premiumIndex.time` timestamp;
- `premium_snapshot_time_source=BINANCE_USDM_PREMIUM_INDEX.time`;
- existing mark price/index price/funding rate/next funding time fields;
- `last_funding_settlement_time_ms=None` and
  `last_funding_settlement_observed=False`.

**Important:** premiumIndex `time` is the exchange's observation time
for a snapshot of mark/funding data. It is **not** the settlement time
of any previous funding payment. `nextFundingTime` is future schedule,
never market-observed settlement. A 0% funding rate is a valid value.

The M9B quality gate now checks the snapshot time directly against the
BTC SOP capture time, rejecting missing, stale (over 120 seconds) and
future exchange timestamps. No additional Binance request is introduced,
and this does not authenticate five-minute M9F US2Y/DXY sources.

## Issue 2 — forming candles pollute technical indicators

The SOP collector's full `technical_smc.timeframes` preserves Binance
candles including the **current forming** 5M/15M/1H/4H/D1 bars.
Existing EMA/RSI, volume and structure inputs may therefore change before
a candle closes. Labelling them final BOS/CHoCH would be inaccurate.

New pure module `macro_m9b_btc_closed_bars_v1.py`:
1. Reads native `open_time` and `close_time` and validates Binance
   fixed-width candle clocks and contiguous OHLCV history.
2. Excludes forming candles. Refuses future opens, missing bars, invalid
   price/volume or stale last close.
3. Uses at least **51 fully closed bars per timeframe** for D1, 12H, 8H,
   6H, 4H, 1H, 15M, 5M; reports each actual last exchange close.
4. Derives *descriptive* close-only EMA13/21/50 (limited 60-bar warmup),
   simple RSI14, simple ATR14, last/prior 20-bar HH/HL/LH/LL inputs,
   upper/lower reference levels and close-vs-prior20 structure conditions.
5. Explicitly retains `smc_bos_choch=REQUIRES_REASONING`, no trading
   authority and no M9F reaction eligibility.
6. Exposes this evidence independently in the quality gate and in M9B
   `btc_technical_geometry.closed_bar_evidence`.

**The M9B Technical Geometry overall remains PARTIAL** while BOS/CHoCH
and SMC structural classifications are unverified, despite a validated
8/8 closed-bar evidence subset. The existing rolling-spot-volume flow
still includes forming bars; M9B Futures Flow remains PARTIAL until
closed 15M flow aggregates are derived from separately timestamped
Spot and USD-M Futures series. Do not claim full M9B completion.

## One-time VPS data read

A manual, standalone, one-time BTC SOP collector canary was executed
on the research Git checkout at approximately 08:56 UTC October 8
without writing M1/M7 packet pointers or trading state.

The source reported:
- Native Binance `premiumIndex.time` at **08:56:01 UTC**.
- Fully closed 8/8 timeframe evidence: `CLOSED_BAR_EVIDENCE_AVAILABLE`.
- BTC Current State COMPLETE, Technical Geometry PARTIAL and BTC
  Spot/Futures Flow PARTIAL.
- M9B overall WAIT_SOURCE (additional calendar/cross-market gaps).
- A few forming candles remain at the tip of each TF. This is normal.
- No exact HTTP request count available from the existing collector
  (`network_call_count=null`), not falsely reported zero.

These are source-quality results, **not** any proof of trade profitability,
signal success, or future market direction.

## Operational safeguards

- Git-first only, exact reviewed SHA, deterministic mocked test fixtures.
- No live runtime code replacement, cron/timer modification, extra API,
  paid provider or service restart.
- No canonical M9B/M1/M7 writes, READY, Paper, Telegram, BE or LIVE effects.
- `SPOT_V4_MACRO_WEEKLY_AUTO=0`; `SPOT_V4_MACRO_REACTION_AUTO=0` remain.
- The FRED daily timer and M9E event automation remain untouched.