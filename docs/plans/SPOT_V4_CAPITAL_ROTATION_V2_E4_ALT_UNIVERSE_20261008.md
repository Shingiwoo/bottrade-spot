# Capital Rotation V2 — Session 17 / E4 Alt-Universe Excess

Date: 2026-10-08
Scope: One bounded PR, roadmap PR #965 Session 17 / E4.
Source base: 8efac308266604df347ce73514985d3722d98248.
Decision/Execution authority: NONE. Production runtime mutation: NO.

## Objective

Expose sector_excess_vs_alt_universe for horizons 1h/4h/24h/7d,
alt_universe_matched_member_counts for each horizon, and
breadth_velocity / breadth_velocity_member_count.

The same benchmark/denominator metadata is propagated through
Shadow latest and UI sector_map outputs:

alt_universe_benchmark:
  eligible_active_primary_members
  self_inclusive
  per_horizon:
    median
    observed_member_count
    matching_cutoff_at
    coverage

## Source audit and semantics

Eligible alt universe = unique active, classified T10 PRIMARY symbols
from the same Capital Rotation memory snapshot, excluding BTC and
declared excluded, anchor-only, and external anchor symbols.

1H/4H: existing paired causal Unified Market Context coin-vs-BTC RS
with matching closed-bar cutoff, valid ordered timestamps, no
future reads, <=900s age. Deterministic most common eligible cutoff
is used for each horizon; ties use later cutoff. Other cutoffs are
excluded to avoid stale comparison. The difference between sector median
paired RS and universe median paired RS at that same cutoff is alt-relative
excess in percentage points, not a second RS collector.

24H: E2 rolling ticker Sonar sector return minus median of eligible
universe rolling ticker returns from the identical Sonar source.
7D: E2 completed-D1 sector 7-day return minus median eligible
universe completed-D1 returns from the identical daily archive.
Missing/stale remains null; no substituted BTC, 30D, or 24H proxy.

The benchmark is SELF-INCLUSIVE: a sector can contribute to the alt
universe median. E5 must examine small-N confidence before scoring.

## Breadth velocity

breadth_velocity = 100 * (
  count(matched eligible sector members with 1H return > 0)
  - count(the SAME members with 4H return > 0)
) / count(paired eligible sector members)

Units: percentage points. This is a nested-horizon positive participation
differential; NOT a chronological derivative of breadth, price
acceleration or a forward prediction. It requires valid causal coin
returns for 1H and 4H in the matched cohort. Missing remains null.

## Frozen same-input evidence

Evaluation time: 2026-10-08T00:57:00Z.
Input: same frozen E3 Capital Rotation cohort.

Active classified alt universe: 390

Horizon   Benchmark N   Coverage    Sectors with Excess
1H               70     17.95%         17/20
4H               70     17.95%         17/20
24H             104     26.67%         18/20
7D                0      0.00%          0/20

Benchmark medians:
1H +0.2021683 percentage points (BTC-relative)
4H +0.9405815 percentage points (BTC-relative)
24H -3.346% rolling ticker return
7D null, stale archive

Breadth velocity populated for 17/20 sectors; median 0 pp.
Coverage is limited; these values are observation only.

SECTOR_STRENGTH_EQUAL=true
STATE_EQUAL=true
DOWNSTREAM_EQUAL=true
CANDIDATES=390
SECTORS=20
TAXONOMY_COVERAGE_PCT=100.0

## Validation

Broad relevant regression: 196 PASS / 1 SKIP.
Frozen same-input sector-score/state/downstream/UI-provenance A/B: PASS.

Focused regression covers eligible classification and exclusion, paired
RS cutoff consistency, deterministic benchmark, valid same-source
24H and 7D reference, missing/null semantics, and paired-member
breadth velocity. No Binance collection, cron or source scheduler changes.

Official Binance Spot API docs checked 2026-10-08: GET /api/v3/klines
and GET /api/v3/ticker/24hr. No new API calls are added.

## Version / safety

Sector Map schema 1.3.0 -> 1.4.0.
Shadow schema 1.6.0 -> 1.7.0.
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
CANONICAL_BEHAVIOR_CHANGE=NO
SECTOR_STRENGTH_CHANGE=NO
STATE_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
ROLLBACK_BASE=8efac308266604df347ce73514985d3722d98248

Next bounded session: E5 — sector size / small-N normalization.
