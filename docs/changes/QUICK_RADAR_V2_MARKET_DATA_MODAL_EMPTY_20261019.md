# Quick Radar V2 R2 — Market Regime Data + Modal + Empty Default
Date: 2026-10-19
Owner: P8 Web Live Monitor
Status: R1 Web observation candidate; NOT DEPLOYED until exact-SHA cutover and post-cutover HTTP smoke.

## User-facing correction
- BTC Spot 5M close and 15M/1H returns were already in the model; now displayed as a first-class market card with close timestamp and taker buyer pressure.
- ETH/BTC: fixed read-only Binance Spot ETHBTC 15M klines; last closed price, 15M and trailing 1H changes, UTC close and source label. Failure must show UNAVAILABLE without hiding BTC.
- USDT.D: read the existing `spot_v4_unified_market_context_v1/latest.json` as read-only evidence, validate source owner/model, observed age, BTC cutoff equality, USDT sample equality/freshness/full maturity and nonfuture times. CoinGecko global market capitalization percentage USDT is a **proxy** and MUST NOT be portrayed as the identical TradingView USDT.D index. Show source/mode/sample. No producer or scheduler change.
- BTC.D: source unverified; retain explicit UNAVAILABLE until vetted upstream evidence exists.
- Modal: replace long Live Monitor radar panel with compact button + accessible native dialog, four market cards and two radar lanes. Fetch on dialog opening/manual analysis and on one-minute interval while dialog remains visible.
- **Default coin input empty**. Empty list means market-only mode (BTC, ETHBTC, USDT context); no candidate scan and zero preselected coin.
- Fail closed, status source-aware; regime confidence PARTIAL while BTC.D or independent alt breadth is missing.
- No change to READY, PAPER, Telegram BUY, live order systems, stop loss or automated trading.

## Scope
`spot_v4_web/quick_radar_v2_shadow.py`, `spot_v4_web/app.py`, `spot_v4_web/static/index.html`, `spot_v4_web/static/quick-radar-v2.js`, `spot_v4_web/static/quick-radar-v2.css`, and scoped test module. Web-only imports and public market data; existing root-unified-context JSON is read, never written.

## QA / acceptance
Synthetic tests must cover: no default coin, 0 candidates with only BTC requests, ETHBTC closed candle only, graceful ETHBTC failure, stale/future/mismatched USDT context fail closed, buyer and synchronized RS, no BUY authority. Static DOM must confirm native dialog open/close, empty value, no background fetch when closed, responsive CSS, 200/400/503 endpoints and JS parse. Real VPS source must demonstrate BTC, ETHBTC and FULL/FRESH USDT evidence with provenance. Existing 63 Web files should be unchanged outside the five authorized Web module/view files. Exact Git source pin/root trusted release, backup and rollback, fresh health and HTTP runtime parity required before DEPLOYED.
