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

## R1 Web production deployment — VERIFIED (supersedes earlier NOT DEPLOYED)

- Deployed exact pinned Git SHA: `718d5ea63b9c151061dcbc9a225f87a6553e1138` (merged PR #1295).
- Host: SentinelX `control-plane`, service `fresh-rotation-web.service`, pinned Web runtime `presentation/releases/718d5ea63b9c151061dcbc9a225f87a6553e1138`.
- Verified service process working directory and active symlink both resolve to the exact deployed SHA. Root-owned release contains 66 Web files matching Git; five scoped Web files changed from previous release.
- Previous Web release preserved for rollback: `a13087b1dd2da9770b1c896122de78701779fa72`. No production rollback was necessary.
- Production checks PASS: health FRESH; modal in main HTML, blank `value=""` coin field, no old large panel; GET assets; GET market-only with `symbols=` yields zero coin candidates but has actual BTC/ETHBTC and fresh verified CoinGecko USDT share proxy; manual `AMP,ENA` returns 2 candidates; duplicate coin returns HTTP 400.
- Independent post-deployment readback PASS: live service process CWD exact SHA, modal, 0 candidate blank mode, BTC/ETHBTC/USDT context available and `can_buy=false`.
- Root-only audit receipt: `/mnt/spot/research/ops_audit_receipts/root/p8_quick_radar_v2_r2_20261019T063754Z.txt`.
- No READY/PAPER/BE/LIVE execution, scheduler, strategy writer or Telegram changes. Market regime remains PARTIAL, USDT.D explicitly CoinGecko-derived global market-cap share proxy; BTC.D source remains unavailable.
- Full interactive real-browser visual inspection remains unverified, while deterministic modal interaction, static DOM/JS, API and live HTTP smoke PASS. This is accepted within Web R1 observation scope, not a trading release.

**Current status: DONE_DEPLOYED_AND_HTTP_VERIFIED on 19 Oct 2026 at approximately 06:38 UTC / 13:38 WIB.**

## Extension: Basic / Advanced UI, 19 Oct 2026
- Basic is the default presentation mode within the existing native dialog; Advanced keeps the raw RS, buyer and RVOL readings.
- Default coin remains empty: opening the modal shows market context without selecting any coin.
- Each Basic coin card converts relative BTC strength, weighted taker buyer, and volume into plain Indonesian, explains what still must happen for a 5M evaluation, and explicitly says BELUM ENTRY.
- Price breakout reference is not an executable entry price. Entry, SL and TP remain unverified/null/empty if spread, structural stop and available target room are not established.
- All existing read-only, source timestamp, market-proxy, failed input and no-order protections remain intact.
- Before activating the Web UI: regression tests, DOM click behavior, documentation and governance checks, exact Git SHA deployment and HTTP smoke.
