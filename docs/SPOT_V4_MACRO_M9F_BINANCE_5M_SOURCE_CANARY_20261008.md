# SPOT V4 M9F — Binance BTC 5M Causal Source Canary

**Date:** 8 October 2026
**Status:** GIT / RESEARCH-ONLY — no production install, no new timer/cron.
**Trading authority:** NONE; no READY/Paper/Telegram/BE/LIVE changes.

## Purpose

The canonical `SOP_ANALYSIS_DATA_PACKET_V2` remains the stable multi-TF
market-analysis packet. It is not safe to give all its 1H/15M spot/futures
aggregates a new 5-minute timestamp just because the packet was produced now.

This independent M9F research adapter instead captures *point-in-time*
BTCUSDT source evidence from six **public, read-only Binance GET endpoints**:
- Spot /api/v3/klines BTCUSDT 5m, 14 rows. Select exactly 12 contiguous,
  completed 5m candles and compute spot 1H quote volume + taker buy ratio.
- USD-M /futures/data/openInterestHist BTCUSDT period=5m, limit=2.
  Prefer the published quote value `sumOpenInterestValue` if source timestamp
  meets freshness.
- USD-M /fapi/v1/openInterest BTCUSDT. If historic OI is stale, use
  native `openInterest` base-asset contracts and `markPrice` from
  premiumIndex to calculate a **labeled estimate** of quote notional,
  not a claimed native value. Both source clocks must align within 120 sec.
- USD-M /fapi/v1/premiumIndex BTCUSDT. Read `lastFundingRate` and
  the exchange's `time`; negative funding rates remain valid.
- USD-M /futures/data/takerlongshortRatio BTCUSDT period=5m.
  Use exchange `timestamp` only while fresh.
- USD-M /fapi/v1/klines BTCUSDT interval=5m. When historical taker feed
  is stale, compute last CLOSED 5m candle `taker_buy_quote /
  (quote_volume - taker_buy_quote)`, with explicit
  `value_kind=KLINE_QUOTE_TAKER_BUY_SELL_RATIO`. This is **not** the
  same measurement as Binance's native taker long/short volume ratio.

All observations must be nonfuture, timestamped by Binance and within
the source-age threshold (300 sec). Missing, delayed or inconsistent
inputs return `WAIT_SOURCE`. The adapter never invents timestamps, modifies
the original SOP packet or publishes an M3 reaction.

## Probe

```bash
PYTHONPATH=. python3 scripts/spot_v4_macro_m9f_binance_btc_5m_probe.py
# -> NETWORK_DISABLED (default, no web calls)

PYTHONPATH=. python3 scripts/spot_v4_macro_m9f_binance_btc_5m_probe.py --live
# -> exactly six Binance public GETs, no files or trading changes
```

## Live controlled research results (2026-10-08, UTC)

- 06:04:49 UTC: native 5m taker ratio stale; `WAIT_SOURCE`.
- 06:06:52 UTC: closed futures 5m candle taker valid, but OI 5m
  historical data delayed; `WAIT_SOURCE`.
- 06:08:59 UTC: spot 5m + OI 5m + funding + quote-derived 5m futures
  taker valid; **`SOURCE_READY`** and 4 source manifests present.

These tests prove **BTC source leg availability only at the observed instant**.
They are *not* M9F acceptance for any economic event; do not infer historical
T0/+5m/+15m/+1h/+4h snapshots from the current quote.

## Remaining M9F blockers

1. Source-backed intraday US2Y, US10Y, DXY and WTI quotes, with original
   provider observation timestamps and source IDs. Daily FRED and Treasury
   yields are **not** valid 5-minute reaction observations.
2. Bind this independently validated BTC capture to the M9F scheduler and
   M3 immutable snapshot builder. The existing canonical SOP packet SHA
   sidecar workflow remains separate and has not been made production-ready.
3. Implement checkpoint-time observation collection, storage/provenance,
   idempotency, bounded retry, backfill protection, and recovery tests.
4. Git-first cutover after all five M9F checkpoint canaries pass. Until
   then `SPOT_V4_MACRO_REACTION_AUTO=0`.

No paid provider is introduced in this phase.

## Addendum: M3 builder compatibility (same research session)

A pure function `project_btc_binance_5m_to_m3_evidence()` now maps
a validated `SOURCE_READY` BTC sample into the existing
`build_reaction_snapshot()` argument shape without writing/publishing
anything. Every exchange source leg remains in M3 `source_manifest`.
`observed_at` is the exchange's last completed spot 5M candle close,
NOT the time the CLI downloaded the JSON. The OI estimate and
quote-derived taker definitions survive projection as `value_kind`
metadata.

A controlled T+5M event test successfully builds a read-only M3
snapshot with four `UNAVAILABLE` cross-market rows. This confirms
interoperability **only**, and illustrates why the automatic M9F
dispatcher must not publish or enable reaction under the current
source gaps. The M9F checkpoint and official M2 event gates remain
separate mandatory admission controls before any production integration.

**No production runtime modification, network polling timer or M3
automatic publication was introduced in this addendum.**