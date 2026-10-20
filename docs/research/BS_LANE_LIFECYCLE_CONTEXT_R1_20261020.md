# BS Lane Lifecycle R1 — 20 Oktober 2026

Status: RESEARCH_ONLY. Stacked on draft PR #1322, NOT MERGED. No trading execution.
CHANGE_ID: BS_LANE_LIFECYCLE_CONTEXT_R1_20261020
Canonical owner unchanged: Unified BS market context, Qualification, Target/Exit and existing READY writer.

Goal: read lifecycle at each lane independently, with separate regime, phase, price location, zone role and confirmed/provisional structure. FAST=15M/5M/1M, MEDIUM=4H/1H/15M, SWING=1W/1D/4H. BTC HTF 1H/4H and micro 1M/3M/5M are separate axes. BTC HTF bearish does not prohibit every strong alt; positive BTC 5M return does NOT prove a causal micro reversal event.

Existing owner source: screener_v33/spot_v4/unified_market_context_v1.py returns RS 5m/15m/1h/4h/24h and selected RS slope; Phase6 Qualification returns 15M/5M HHLL, S/R and Binance Spot kline taker ratio + rVol. S6/S7 structure regime/location research remains draft separate and may not be silently promoted. Entry Timing v2.2 is shadow, SOP-ANALISIS-CRYPTO-v2.1.md is analysis/data SOP.

R1 evaluates frozen original READY at exact decision T0 using source-bound identity, ready_at, market_context_id and closed candle cutoffs. Source time after READY is rejected. Optional upstream supplied coin TF/ BTC TF receipts require source_version, market_context_id, close time <= observed time <= T0; coin receipts also require same generation. BTC micro event requires independently sourced event_id, never inferred from return alone.

Missing lifecycle phase, demand/supply location or missing BTC 1M/3M are UNKNOWN, not bullish, not safe, and not a reason for synthetic WAIT/BUY. Buyer ratio sourced from BINANCE_SPOT_KLINE_TAKER_PROXY is a proxy, not net flow. Forward RS cannot enter decision-time features. No autonomous market/order/limit recommendation.

Four original source samples in research/fixtures/bs_lane_lifecycle_4coin_t0_20261020.json include GMX/GTC/AMP/EDU. GTC source has 15M LH and 5M HH plus RS 15M negative vs 1H positive. GMX positive BTC 5M return is not micro reversal proof. ERA hypothesis can be tested with BTC bearish HTF + source-proved micro rebound + strong pre-existing RS and buyer participation, but this R1 does NOT include historical ERA source replay; test BTC micro receipts are SYNTHETIC contract tests.

Implementation in research/bs_lane_lifecycle_context_r1.py is a read-only evidence view; it is NOT a full market regime detector, source authenticity validator, new READY gate, or post-READY invalidation stream. Post-READY invalidation requires a different exact-generation event and evaluation time; immutable historical plan is unchanged.

Official Binance Spot Market documentation: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; supported 1m/3m/5m klines and closed candle time are required when wiring the real market data owner. R1 performs no Binance API requests, no exchange orders, no new runtime service.

Next: connect proven existing S6/S7 producer and real BTC 1m/3m/5m events; obtain signal revalidation lifecycle events; preregister replay including ERA-like positives, false rebound negatives, all four initial cases and non-READY candidates. Compare missed mover, false entry, room/risk and TP/SL ordering without tuning on these same examples.

Governance: CANONICAL_BEHAVIOR_CHANGE=NO; READY_MUTATION=NO; TARGET_MUTATION=NO; STOP_MUTATION=NO; PAPER_MUTATION=NO; TELEGRAM_MUTATION=NO; BE_MUTATION=NO; LIVE_ORDER_CHANGE=NO; DEPLOY=NO; TIMER_CHANGE=NO.

## QA receipt — verified exact Git content, 20 Oct 2026

- Initial SentinelX isolated Python unittest: 15 PASS, 0 FAIL, no production writes.
- Exact source re-fetched from Git after code/test commit fd5faeb8c3e3b4e789ed52fbaeaed278a7ced5ee: 15 PASS / 0 FAIL with ResourceWarning treated as error. Source blob 95b9035c7218bbd1abc3b5828df7d57d82955cd8, fixture 978d0641447058d727f0d7355ed36f0e20556463, test 364873d17a0dcdb03a2bf52e3c7be9858893f3d4.
- Only focused isolated stdlib tests; full repo regression, independent Binance market replay, real ERA as-of 1M/3M, deployment parity and canonical admission integration remain NOT RUN / HOLD.
- The QA documentation commit is doc-only; code blob remains unchanged.
