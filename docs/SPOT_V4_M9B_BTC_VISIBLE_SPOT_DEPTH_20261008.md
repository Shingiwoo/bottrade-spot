# M9B BTC Visible Spot Order Book Evidence — 8 October 2026

**SOP basis:** SOP-ANALISIS-CRYPTO-v2.1.md + SOP-Weekly-Macro-BTC.md v1.3.
**Scope:** Existing Binance BTCUSDT Spot /api/v3/depth limit=100 request,
already in SOP V2 collector. No added HTTP call, API subscription, new
scheduler, execution or auto macro publication.

## Problem

Existing SOP BTC collector provides bids/asks cumulative quote notional
inside 0.25%, 0.5% and 1% of midpoint but did not retain a timestamp
or the Binance book sequence ID. A generic "orderbook COMPLETE" status
cannot prove the whole M9B liquidity context (notably liquidation
clusters, stop pools, exchange-wide depth, spoof/cancel behavior,
institutional positioning and event pre-pricing).

## Implementation

The collector now emits the LOCAL timestamp immediately after the
Binance HTTP response, the Binance `lastUpdateId` as an order book
**sequence** (NEVER an exchange timestamp), endpoint ID, requested
100-level scope and timestamp-origin semantics.

New pure module
`macro_m9b_btc_visible_spot_depth_v1.py` verifies:
- BTCUSDT original Spot depth source, endpoint, limit and provenance;
- positive best bid/ask, non-crossed spread and quote-spread parity;
- complete, nonnegative cumulative quote notionals for +/-0.25%,
  0.5% and 1.0% bands, monotonic depth and actual bid-share ratio;
- Binance update ID as positive sequence number and clearly labeled
  local receipt timestamp (maximum 120 seconds before SOP capture);
- no missing, stale, future, negative, NaN, crossed or inconsistent
  data can mark visible-depth evidence available.

Output includes depth imbalance and bid/ask total notional for each
band, `VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE` on valid evidence, and
explicit `WAIT_VISIBLE_SPOT_DEPTH_SOURCE` otherwise.

M9B quality recomputes from the SHA-verified SOP source packet.
The read-only weekly packet includes the evidence under
`liquidity_context.btc_visible_spot_orderbook_evidence`, and the
operator preview shows source status and local receipt time.

**Critically** the enclosing `liquidity_context` remains UNAVAILABLE
without independently sourced full contextual evidence. Similarly
`institutional_context` and `pre_pricing_state` remain UNAVAILABLE.
Order book snapshots cannot identify actual stop losses, hidden
liquidity, liquidation levels, spoofing, stable institutional ownership
or whether a macro event is already priced in.

## Real one-off Binance proof

Research Git checkout via SentinelX, Oct 8 2026 ~13:52 UTC:
- BTC visible Spot depth = VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE;
- local observed at 2026-10-08T13:52:51.883418+00:00;
- BTC current COMPLETE, BTC closed-15m Spot/Futures flow COMPLETE,
  causal swing evidence available, technical overall PARTIAL;
- M9B liquidity_context, institutional_context and pre_pricing_state
  remain UNAVAILABLE; overall M9B gate WAIT_SOURCE;
- no weekly packet publication or canonical M1/M7 pointer mutation.

No readiness/trade authorization, provider subscription, additional
polling process, Telegram, Paper, BE, LIVE or M9F effect.
Both macro WEEKLY_AUTO and REACTION_AUTO stay OFF.

Next: institutional original source, pre-pricing methodology tied to
verified macro event times, BTC liquidity beyond a single capped order
book, true ICE DXY and independent 2Y/10Y intraday feeds.