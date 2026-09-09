# Spot Persistent Opportunity Entry Forward Shadow V1.1

Status: **forward-only research shadow / exact Early Entry feature parity / no execution effect**

Model:

`SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_1`

Schema: `1.1.0`

## Why V1.1 exists

V1 successfully established the forward-only architecture:

- Early Entry detection opens a persistent opportunity lineage;
- requalification does not require a second detector generation;
- 15M is primary structure;
- 5M is execution precision;
- 1H is context only;
- Strategy Matrix thresholds remain unchanged;
- high confidence requires `FAST_MOMENTUM + MEDIUM_MOMENTUM + MEDIUM_BREAKOUT`;
- `MEDIUM_MOMENTUM` V1.1 owns structural invalidation;
- existing `INITIAL_IMPULSE_15M` risk cap remains hard;
- canonical ROOM is telemetry/context only inside this research counterfactual;
- candidate selection never consumes future outcome.

Before any forward opportunity or candidate was admitted, a runtime parity audit found that the V1 market observer did not reproduce three historical Early Entry feature definitions exactly.

Therefore V1 was stopped **before sample collection** and replaced by this V1.1 wrapper.

## V1 retirement evidence

The V1 activation watermark was:

`2026-09-09T08:10:59.113637Z`

At the last manual V1 cycle before retirement:

- `seeded_opportunity_count = 0`
- `indexed_opportunity_count = 0`
- `scanned_opportunity_count = 0`
- `new_candidate_count = 0`
- `settled_candidate_count_this_cycle = 0`
- `error_count = 0`

The V1 scheduler was removed before a forward sample entered the cohort.

Retirement reason:

`EARLY_ENTRY_FEATURE_PARITY_MISMATCH_PRE_SAMPLE`

V1 evidence is retained for audit; it is not deleted and is not mixed with V1.1 forward evidence.

## Exact feature owner

V1.1 explicitly freezes the feature owner as:

`SPOT_V4_EARLY_ENTRY_SHADOW_V1_CAUSAL_FEATURES`

The canonical reference implementation is the existing `causal_features()` contract from `spot_v4_early_entry_shadow_v1.py`.

## Parity corrections

### Previous 1H high

V1.1 uses:

`max(high of last 12 closed 5M candles)`

It does not substitute the previous closed 1H candle high.

### Previous 4H high

V1.1 uses:

`max(high of last 48 closed 5M candles)`

It does not substitute the previous closed 4H candle high.

### EMA13 hold

V1.1 uses the original strict rule:

`close >= EMA13`

for each consecutive closed candle counted backwards from the most recent close.

The V1 observer's tolerance-based hold is retired for this shadow.

### 5M higher-low proxy

V1.1 uses the original Early Entry proxy:

`latest closed 5M low > immediately previous closed 5M low`

It does not use a 3-bar-low versus preceding-3-bar-low comparison.

## What does not change from V1

V1.1 is deliberately a feature-parity wrapper. It does **not** retune Strategy Matrix thresholds or create a new strategy.

Unchanged:

- persistent opportunity lineage semantics;
- no time-only expiry;
- no new detection required for requalification;
- Strategy Matrix rule table;
- triple-confluence requirement;
- `MEDIUM_MOMENTUM` V1.1 structural-invalidation ownership;
- current/requalification-price research entry;
- active runtime `MAIN_MODE_RISK_MAX_PCT[INITIAL_IMPULSE_15M]` as hard risk cap;
- unknown geometry blockers remain hard;
- canonical ROOM threshold remains unchanged in production;
- ROOM is soft telemetry/context only inside this research shadow;
- outcome settlement uses closed 1M bars after candidate registration;
- +4% is a research target proxy, not canonical TP1;
- 24-hour outcome horizon;
- outcome never feeds candidate selection.

## Forward-only cutover

V1.1 must use a new activation watermark.

The first V1.1 invocation must return:

`ACTIVATED_NO_BACKFILL`

and seed zero historical opportunities.

Only Early Entry registrations strictly newer than the V1.1 watermark can open a V1.1 opportunity.

The retired V1 activation watermark must never be reused to backfill V1.1.

## Prospective states

Opportunity state remains persistent across scheduled rescans.

Execution research states remain:

- `WATCH_NO_STRONG_MATRIX`
- `WATCH_SINGLE_STRONG_CELL`
- `ARMED_STRONG_CONFLUENCE`
- `HIGH_CONFIDENCE_WAIT_GEOMETRY`
- `HIGH_CONFIDENCE_GEOMETRY_BLOCKED`
- `HIGH_CONFIDENCE_RISK_BLOCKED`
- `HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW`

Only the final state registers a counterfactual entry candidate, and even that state has no canonical execution effect.

## Outcome states

After candidate registration, closed Binance 1M candles may settle:

- `TARGET4_FIRST`
- `STOP_FIRST`
- `AMBIGUOUS_TARGET_STOP_SAME_1M`
- `HORIZON_24H`
- `OPEN`

Outcome replay begins with the first complete 1M candle after the entry timestamp to avoid pre-entry same-minute leakage.

## Evidence required before promotion discussion

The historical 7/7 `TARGET4_FIRST` result remains hypothesis evidence only.

V1.1 prospective evidence should report at minimum:

- independent opportunity count;
- high-confidence candidate count;
- risk-blocked high-confidence count;
- `TARGET4_FIRST` / `STOP_FIRST` / ambiguous / horizon counts;
- structural-stop-first rate;
- median MFE and MAE;
- opportunity-origin to candidate latency;
- move consumed at candidate;
- ROOM-state distribution for winners and failures;
- forward recall for opportunities later reaching +4%, +8%, and +20%.

No canonical READY change is authorized solely by the historical replay.

## Provenance contract

Deployment must record:

- exact Git commit SHA;
- GitHub CI conclusion for that exact SHA;
- Git blob SHA for the V1.1 wrapper;
- runtime `git hash-object` parity;
- V1 retirement path and reason;
- new V1.1 activation watermark;
- scheduler marker;
- first two V1.1 cycle summaries.

## Mutation contract

Always:

- `READY_MUTATION = NO`
- `STRATEGY_MUTATION = NO`
- `PAPER_MUTATION = NO`
- `TELEGRAM_MUTATION = NO`
- `LIVE_ORDER_CHANGE = NO`
- `SELECTION_USES_OUTCOME = NO`
- `FORWARD_ONLY = YES`
- `HISTORICAL_BACKFILL = NO`

Futures are untouched.
