# M9B BTC Binance SOP V2 quality admission — 8 October 2026

**SOP:** SOP-ANALISIS-CRYPTO-v2.1 and Weekly Macro BTC v1.3.
**Mode:** One-time opt-in read-only BTC evidence preview; no recurring poll.

## Existing collector, not a duplicate service

The M9B CLI already supports `--collect-btc` using the established
`scripts/spot_v4_sop_analysis_data_packet_v2.py` collector, including
Binance Spot candles, futures open interest, funding and positioning.
This phase does NOT create a new market scanner, exchange order,
credential, cron, daemon or subscription.

### Why this change was needed

Previous `build_weekly_source_packet()` treated an SOP packet fetched
within 15 minutes as **COMPLETE for all three M9B BTC sections**, even
when its separately sourced futures legs were unavailable and candle
timestamps were not individually validated.

New `macro_m9b_btc_quality_v1.py` verifies:
- Exactly BTCUSDT, SOP V2, nontrading packet authority and source SHA-256.
- Source-packet actual capture date and causal <=15-minute freshness.
- Native exchange `open_time` and `close_time` for Binance 5M, 15M,
  1H, 4H, D1 candles; rejects stale/future/invalid windows and prices.
- Current BTC price is a **last observed/forming 1H spot candle close**,
  not an independently verified last-trade quote.
- Futures OI must have genuine positive quote-value and >=25 time-ordered
  approximately hourly observations for a 24h historical change,
  including a recent original exchange timestamp.
- 1H futures taker ratio must be positive and carry a recent native
  observation timestamp. Spot RVOL and volume must be present.
- Funding can be 0% or negative; the existing SOP mapping does NOT
  preserve the exchange premiumIndex observation timestamp. A funding
  value without that original clock cannot be a verified M9F tick.
- For **forming** technical candle bars, structure is PARTIAL; no
  candle-close BOS/CHoCH or finalized volume is inferred.
- If original SOP hash is missing/tampered, statuses are unavailable
  and the builder redacts the untrusted price/flow/technical fields.

The builder recomputes the quality report independently from the packet;
a caller cannot forge `COMPLETE` sections by editing the report.

The new explicit `--btc-quality-preview` works with `--btc-packet`
(no network) or `--collect-btc` (one bounded **existing SOP collector**
run). Both prohibit `--publish` and `--output` while active. The
result displays BTC source SHA, original exchange observation timestamps,
per-section quality, blockers and the exact M9B completeness gap report.
Legacy builder/CLI paths remain unchanged when the option is not used.
Within FRED/calendar read-only previews, the quality gate is applied
whenever a BTC SOP packet is supplied.

**The CLI does not know the exact count of Binance/other public HTTP
requests performed by the SOP collector.** The counter is therefore
`null` (unmetered), with
`binance_live_collection_performed=true`, never falsely shown as zero.
No new extra source fetch was added.

## Real one-time VPS source canary, 2026-10-08 08:28–08:34 UTC

The existing source collector completed once with:
- SOP V2 packet provenance present, BTCUSDT, no reported source errors;
- Binance 5m/15m/1h/4h/daily technical data;
- 1h historical Binance futures OI, funding, taker data;
- native last observed BTC Spot and OI/taker timestamps.

Strict M9B gate returned:
- BTC Current State: **COMPLETE** (candle price kind explicitly noted)
- BTC Technical Geometry: **PARTIAL** (all selected TF latest
  candles still forming)
- BTC Spot/Futures Flow: **PARTIAL** (rolling spot volume includes
  forming 5m/15m candles; native funding exchange clock absent).
- Overall M9B: **WAIT_SOURCE** due separately missing cross-market
  providers and complete verified seven-day macro event inventory.

This is proof of a read-only one-off source canary, **not** proof of
successful signal entries, price forecasting or continuous M9B uptime.

## Production activation and limitations

No Git code is installed into the active trading runtime in this phase.
No M9B weekly baseline packet is written or automatically published.
FRED daily root timer and M9E event dispatcher are untouched.
M9F requires independently approved direct yield/DXY/oil original
intraday timestamps, and `SPOT_V4_MACRO_REACTION_AUTO=0` remains OFF.
All READY/Paper/Telegram/BE/LIVE effects remain NONE.

**Next:** Provenance-based HTF *closed-bar-only* technical geometry
and re-qualification when 1H/4H candles close; cross-market verified
provider coverage and seven-day US official event inventory.