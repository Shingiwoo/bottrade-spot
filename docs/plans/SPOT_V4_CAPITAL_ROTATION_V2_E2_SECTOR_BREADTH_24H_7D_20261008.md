# Capital Rotation V2 — Session 15 / E2: Sector Breadth 24H / 7D

Date: 2026-10-08
Base main: c707f399f8c5565b9421bcfa772bf907733a8be0
Scope: Research observability only. Production runtime mutation: NO.

## Objective and fields

Add breadth_positive_24h, breadth_positive_7d,
sector_median_return_24h, sector_median_return_7d, with
observed_member_count_24h/7d and short_horizon_coverage_24h/7d.

Reuse T10 PRIMARY sector membership; no new Binance collector.

## Source audit

Capital Rotation 30D memory has no 7D return. Unified Market Context runtime
schema 1.6.0 does not expose its newer-source 24H return in the frozen output.
Frozen Unified Sonar has 106 rolling 24H return observations.

Existing normalized 1D archive in /mnt/bottrade-data/market/binance/spot/
capital_rotation_v1/normalized/1d has hundreds of symbol folders.
Inspected BTC/FET/DIA/W sources had latest completed bar ending
2026-10-05T23:59:59Z, stale at 2026-10-08T00:57:00Z.

## Provenance and causal contract

24H source = Unified Attention Sonar features.change_24h_pct, rolling
ticker 24H snapshot; last_seen_at must be <= evaluation and <=900s old.
This is a rolling 24H ticker measure, not a completed UTC D1 change.

7D source = existing normalized 1D archive only, no API call. Require eight
consecutive daily closes, most recent close <= evaluation and <=36h old.
Return = (latest closed D1 close / closed D1 close 7 calendar days ago - 1) * 100.
This is completed UTC D1 close-to-close 7D, not current-price 7D.

Missing, stale, future or corrupt observations remain null. None become zero.
Both horizons count only observed active PRIMARY member returns.

Both remain descriptive; short_horizon_used_for_sector_strength=false.
No weights, state thresholds, D1-D3 gates, READY/PAPER/Telegram/BE/orders
or other runtime authority change.

## Frozen same-input evidence (E1 to E2)

Evaluated at 2026-10-08T00:57:00Z:

24H: 18/20 sectors; 104 observed sector members;
median sector coverage 26.67%.
7D: 0/20 sectors; 0 observed sector members.
All 405 scanned active daily-cache rows rejected STALE_REJECTED.

STATE_EQUAL=true; DOWNSTREAM_EQUAL=true; SECTOR_STRENGTH_EQUAL=true.
390 candidates; 20 sectors; taxonomy 100%.

7D archive freshness is a separate upstream operational blocker.
E2 documents it, does not mutate source schedulers.

## Binance documentation

2026-10-08: official Binance Spot market-data documentation checked.
Upstream kline and 24-hour ticker data families confirmed. Zero new requests.

## Schema and safety

Sector Map 1.1.0 -> 1.2.0
Shadow 1.4.0 -> 1.5.0
Daily Return Cache helper new 1.0.0

DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
STATE_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO

Next bounded session E3 — sector excess vs BTC.
