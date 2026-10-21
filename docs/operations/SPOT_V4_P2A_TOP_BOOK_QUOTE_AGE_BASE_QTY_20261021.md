# P2-A — Original P6 top-book size and source-clock age

21 October 2026 | P2-A original Web read model | NON-AUTHORITATIVE

## Canonical roadmap and SOP
P0–P5 roadmap P2-A requires comparing source liquidity, structure, RS/flow, risk and current readiness, not fabricated BUY. SOP ANALISIS CRYPTO V2.1 says order-book walls/imbalance are supplementary, spoofable evidence rather than sufficient BUY/SELL authority. SOP entry timing V2.2 is experimental SHADOW, not canonical admission.

Official Binance Spot REST General Information, last modified June 26 2026, documents asynchronous data sources and request-weight/IP limits. Actual Spot PRICE_FILTER, LOT_SIZE, MARKET_LOT_SIZE, MIN_NOTIONAL and NOTIONAL require real symbol and intended order. This change makes NO Binance request, filter assumption, fee or order calculation.

## Audit of existing producer
Existing original Phase6 _liquidity_for_entryable calls BinancePublicClient.get_ticker only for ENTRYABLE_RESEARCH_CANDIDATE, collecting 24hr ticker best bidPrice/askPrice, bidQty/askQty, quoteVolume, and exchange-status flags. It timestamps observed_at ONCE before iterating symbol requests; thus its quote-age is a delta from BS's pre-request source marker, NOT the exchange timestamp, trade age or matching engine freshness. It has no full-depth book, order notional, order type, fee schedule or executable slippage evidence.

Original natural VPS snapshot 2026-10-21T03:06:28Z had 68 P6 opportunities, 6 ENTRYABLE_RESEARCH_CANDIDATE with sampled top book and 62 WAIT with no quote BY POLICY. P6 qualified count 0, P7 qualified count 0, Signal Dev FAST temporary WAIT. A missing quote for WAIT must NOT be reported as measured failed liquidity.

## Minimal change
Only the existing verified_source_flow_liquidity in spot_v4_web/comparative_market_rs.py changes. It already enforces same Opportunity and MarketContext, original P6 authority, no retrospective joins, valid P6/quote chronology, positive finite bid/ask and qty, coherent spread, TRADING/Spot flags, original entryable-only policy. New additive source fields:
- bid_quantity_base and ask_quantity_base: original best level base-asset quantities.
- bid_best_level_notional_quote and ask_best_level_notional_quote: respective one-level price times size in quote-asset units, never orderbook depth or guaranteed executable order size.
- quote_age_at_p6_seconds and quote_age_at_read_model_seconds: BS source-clock deltas from pre-request observed_at marker; not exchange event time.
- quote_age_source_clock_only, exchange_quote_event_timestamp_unavailable, quote_scope, order_quantity_not_supplied, quote_is_not_depth, size_dependent_slippage_not_verified, fee_schedule_not_verified, exchange_filters_deferred_to_be, net_rr_after_costs_not_verified, depth_execution_not_verified: all explicitly bound to non-authoritative research.
- executable_liquidity_verified=false. Multiplication overflow cannot leak infinity into JSON. Existing source spread/price guards remain intact.

No hypothetical trading size or fill probability. All original P6 WAIT quote-state labels, Web comparison gaps, Primary4 rank, READY and best_coin_now=null stay unchanged. No BE/LIVE, PAPER, Telegram, Sonar, native BS or Binance API mutation.

## Test/release
Eight new focused tests cover real synthetic source bid/ask size/notional and age, changing as-of time, WAIT no-quote by policy, conflicting WAIT quote, zero/nonfinite quantities, notional overflow, forged MC/future quote, and trading/spread guards. Existing original comparative/flow and P2-A tests also run. Full staged Web adapter snapshot against natural VPS files required.

After source Git/docs merge: immutable Web release changing precisely ONE Python source file and retaining old release as rollback; atomic presentation/current switch and restart only fresh-rotation-web.service. Acceptance requires FRESH /health and /api/latest, no lifecycle error, no new trade authority, no altered rank or READY, and source-positive quote evidence only if naturally present in the current comparison. Otherwise positive natural quote QA remains OPEN, not a defect. Root-only protected SHA/receipt/rollback artifacts mandatory.

Roadmap P2-A remains PARTIAL: true executable quote, size-dependent depth, current filters, fees/slippage, net RR, same-generation FAST and Sonar remain unverified. No auto-entry.
