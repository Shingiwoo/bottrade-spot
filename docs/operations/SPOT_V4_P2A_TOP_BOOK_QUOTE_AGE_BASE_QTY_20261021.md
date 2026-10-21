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


## VPS controlled Web acceptance — 2026-10-21, 10:17 WIB

**Verdict: DEPLOYED_ACCEPTED_READ_ONLY_SOURCE_QUOTE; roadmap P2-A remains PARTIAL.** Source tests/doc changes merged via [PR #1362](https://github.com/Shingiwoo/bottrade-spot/pull/1362), source Git main SHA `7433149609b1ff23e20032bf485ec48d0b8ef51a`.

- Prior immutable presentation release retained intact for rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/p2a-p6-zone-e541eed5-20261021`. New immutable release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/p2a-quote-age-74331496-20261021`. Precisely **one Python file** differs, `spot_v4_web/comparative_market_rs.py`, SHA256 `615285e2034c9a4a62da0a7af01afc0ad11321c8efb496af832973e78623d686`, identical to tested merged Git.
- Atomic symlink pointer swap to `presentation/current`; only existing `fresh-rotation-web.service` restarted with original pointer automatic rollback on failure. Original Unified BS and Signal Dev timers remained active and were not touched.
- Web `/health` and `/api/latest` FRESH; decision authority NONE, zero lifecycle errors, **67** current source candidate observations, Primary4 `EDENUSDT`, `UNIUSDT`, `PEPEUSDT`, `AVNTUSDT`, exact current READY **0**, `best_coin_now=null`, all `entry_plan_authorized=false`.
- **Natural positive observed** from the original P6 source on Primary4 `PEPEUSDT`: best bid quantity **15,140,301,501 PEPE**, best ask quantity **27,404,086,361 PEPE**, read-model source-stamp age **46.108 seconds** at 2026-10-21T03:17:59Z. These are **single best-level quantities** and a BS pre-request source-marker delta, NOT live executable orderbook depth, exchange timestamp, fill guarantee, fee schedule, symbol/order filters or realized price. No order size, net R:R or slippage suitability was inferred. Other Primary4 records did not have exact source-verified quote observations at that source time.
- Test receipt: eight newly added source-age/size tests plus 69 previous original P2-A source/READY tests = **77 focused PASS**. Staging full existing Web adapter against original VPS sources PASS; Git docs sync PASS. No full historic repository pytest, GUI browser QA, order book depth, or real trade fill check claimed.
- Root-protected audit directory `/mnt/spot/research/ops_audit_receipts/root/p2a_quote_age_cutover_20261021T0318Z/` holds `ACCEPTED.json` mode `0600`, before/after Web API and health payloads, `diff.txt`, `events.log`, old/new release evidence.
- All source policy labels stay the same: `ENTRYABLE_RESEARCH_CANDIDATE` had original ticker quote; WAIT has no quote by policy. Original original-source top-book metadata is strictly supplemental per SOP V2.1, not new BUY criteria or standalone liquidity check.
- Binance reference verified: [Spot REST General Information](https://developers.binance.com/en/docs/products/spot/rest-api), last modified June 26 2026. Asynchronous data sources require caution. The old P6 producer stamps one source observed_at before iterating requests; we explicitly expose age as **source-clock-only**, not false matching engine freshness. No new exchange API calls, price filters, trading/admission/policy/Telegram/BE/LIVE changes.

**Next P2-A blocker:** independently verify real order-size-dependent Spot depth, current exchange filters, fees/slippage and a valid quote/event timestamp along with active FAST+Sonar, structural risk and source-authorized immutable READY before any actionable trade comparison. No promotion to P2-B/BE/LIVE from source age/top-of-book alone.
