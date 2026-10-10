# M9B BTC Closed 15M Spot/Futures Flow (8 October 2026)

**Basis:** SOP-ANALISIS-CRYPTO-v2.1.md + SOP-Weekly-Macro-BTC.md v1.3.
**Mode:** existing Binance collector, Git-only, read-only M9B evidence.

## Improvement
Existing 1-hour rolling volume/taker metrics contained the *forming* 15M candle. New `macro_m9b_btc_closed_15m_flow_v1.py` takes native Binance Spot and USD-M 15M klines from the existing collector. It requires four most recent fully closed 15M candles plus twelve earlier closed bars for normalized 1H-vs-3H RVOL on **both venues**. The Futures 15M kline request limit changes from 16 to 20 (same endpoint, no extra request).

Native candle times and quote/taker volumes are validated: no future, stale, gapped, duplicate, negative or invalid data; taker-buy quote cannot exceed total quote. It requires identical closing windows across Spot/Futures. Computes quote volumes, taker buy/sell ratios, signed taker deltas, relative volume, and Futures/Spot quote-volume ratio.

The SOP packet includes original Futures 15M klines and additive `closed_15m_flow` evidence. M9B independently **recomputes** the receipt from native Spot/Futures klines instead of trusting a claimed quality status. Existing rolling metrics are retained for compatibility but not used for M9B closed-15M flow admission. This BTC evidence is `NOT_APPLICABLE_NON_BTC` for other coins.

## Real one-off Binance source canary
Executed 2026-10-08 ~09:12 UTC on research Git checkout via SentinelX:
- Four recent closed 15M Binance Spot and USD-M windows aligned, latest close both 08:59:59.999 UTC.
- M9B BTC Current State COMPLETE.
- M9B BTC Spot/Futures Flow **COMPLETE**.
- M9B BTC Technical Geometry PARTIAL (BOS/CHoCH not fully confirmed).
- M9B overall WAIT_SOURCE (cross-market providers and complete official calendar inventory unavailable).
- No weekly packet publication, baseline/revision mutation, or trading authority.

This is source-completeness evidence only, not signal correctness or profit validation. HTTP request count remains unmetered by the SOP collector.

## Safety
No new paid API, polling process, service/timer, trading runtime installation, Telegram, BE, Paper or LIVE changes. M9B WEEKLY_AUTO and M9F REACTION_AUTO remain OFF. Partial technical/cross-market/calendar states never become complete by inference.