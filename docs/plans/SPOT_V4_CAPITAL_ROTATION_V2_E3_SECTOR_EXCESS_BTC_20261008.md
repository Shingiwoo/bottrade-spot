# Capital Rotation V2 — E3 Sector Excess vs BTC

Date: 2026-10-08
Scope: Session 16 / PR E3 of roadmap PR #965
Base main: b3f9e2be1236ae6854ce36ca0386e41392d7011e
Decision authority: NONE
Execution effect: NONE
Production runtime mutation: NO

## Scope

Expose sector_excess_vs_btc_1h, sector_excess_vs_btc_4h,
sector_excess_vs_btc_24h and sector_excess_vs_btc_7d without changing
sector_strength_score, weighting, state gates or BS/BE decision authority.

Excess values are **percentage points**, not a return percentage or
a new score. Missing BTC benchmark is never substituted with zero.

## Reuse-first source contract

1H and 4H: reuse already-produced paired UMC relative strength
coin_vs_btc_1h_pct_points / coin_vs_btc_4h_pct_points. Only
causal_boundary_verified=true, future_source_read!=true and
matched coin/BTC closed-bar cutoffs qualify. observed_at and
market_data_as_of must be valid, not future, ordered; observed-at age
<=900 seconds. Aggregate the median of paired RS values among active
PRIMARY members. Pairwise RS is preferable to separately subtracting
two medians from snapshots with different BTC cutoffs.

24H: use the same E2 Unified Attention Sonar rolling-ticker 24H
return for coin and BTC. The BTCUSDT observation must exist in that
same bounded source and pass its <=900 second freshness rule.
sector excess = sector_median_return_24h - BTC rolling-24H return.

7D: use the same E2 completed D1 cache for both coin and BTC,
with contiguous 8 closes and latest close <=36 hours old.
BTCUSDT is explicitly added to cache read symbols but is never added
to taxonomy or eligible candidates.
sector excess = sector_median_return_7d - BTC closed-D1 7D return.

24H rolling-ticker and 7D completed-D1 values have distinct
time-window semantics and are not mixed.

New matched denominator fields:
excess_matched_member_count_1h/4h/24h/7d.
Source metadata includes BTC anchor availability and per-horizon
matched-benchmark semantics.

## Frozen VPS evidence

Inputs are frozen E2 cohort at 2026-10-08T00:57:00Z.

CANDIDATES=390
SECTORS=20
TAXONOMY_COVERAGE_PCT=100.0

1H: 17/20 sectors, 70 matched members.
4H: 17/20 sectors, 70 matched members.
24H: 0 sectors with matched BTC benchmark, 0 matched members.
7D: 0 sectors, 0 matched members; existing daily archive stale.
BTC daily cache source status: STALE_REJECTED.
Daily scanned rows: 406 (405 active + BTC), all STALE_REJECTED.

Existing 24H *sector return* telemetry is still observed for
104 members across 18 sectors, but without a BTC rolling-24H
observation in the same Sonar snapshot it is **not** excess-vs-BTC.

SECTOR_STRENGTH_EQUAL=true
STATE_EQUAL=true
DOWNSTREAM_EQUAL=true

No source collector, cron, auth, exchange order, LIVE/PAPER,
Telegram, READY or BE path was modified.

## Validation and negative fixtures

Broad relevant regression: 193 PASS / 1 SKIP.

Fixtures test:
- two matched causal RS rows produce 1H/4H sector excess;
- unmatched BTC cutoff is rejected even if raw RS is non-null;
- future/stale relative strength rows are rejected;
- BTC rolling 24H and BTC closed-D1 7D from same sources produce valid excess;
- missing/stale BTC anchor yields null excess even with positive coin returns;
- sector strength remains identical for same input.

## API documentation

Official Binance Spot REST market-data docs checked on 2026-10-08:
Kline/Candlestick and 24hr ticker endpoints remain existing
upstream families. E3 performs only in-memory aggregation of already
collected sources and local D1 archive; adds zero Binance requests.

## Schemas

Capital Rotation Sector Map 1.2.0 -> 1.3.0
Capital Rotation Shadow     1.5.0 -> 1.6.0

## Safety

DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SECTOR_STRENGTH_CHANGE=NO
STATE_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO

Next bounded session: E4 — Sector Excess vs Alt-Universe.
BTC rolling-24H and normalized daily archive freshness are
upstream evidence gaps, not repaired or hidden by this PR.
