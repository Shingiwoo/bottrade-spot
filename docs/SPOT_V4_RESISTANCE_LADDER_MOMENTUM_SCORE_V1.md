# Spot V4 Resistance Ladder Momentum Score V1

Status: **research-only / read-only**

Model:

```text
SPOT_V4_RESISTANCE_LADDER_MOMENTUM_SCORE_V1
```

This study follows `SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1`.
It does **not** change Spot V4 production or paper execution.

## Evidence carried forward

The prior resistance-ladder forensic showed that the binary nearest-resistance
room rule loses information. Across the validated cohort, `TARGET4_FIRST` and
`INVALIDATION_FIRST` differed in resistance burden and especially in subsequent
clearance behavior.

However, post-acceptance clearance cannot be used to authorize an earlier
trade. That would be look-ahead.

V1 therefore asks the narrower question:

> Can resistance burden at the decision timestamp plus clearance/momentum that
> already occurred before that timestamp improve separation of TARGET4_FIRST
> versus INVALIDATION_FIRST?

## Source input

The sole row/outcome source is a pinned
`SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1` report.

The source contract must already satisfy:

```text
fetch_error_count = 0
row_error_count = 0
initial_features_are_point_in_time = true
no_lookahead_for_initial_ladder = true
```

The report's +4% versus structural-invalidation outcome remains a **research
proxy**, not canonical TP1.

## Safety contract

```text
READ_ONLY = TRUE
EXECUTION_EFFECT = NONE
PRODUCTION_GATE_CHANGE = NO
THRESHOLD_CHANGE = NO
ACTIVE_ROOM_MIN_PCT = 4.0
CANONICAL_READY_CREATED = NO
FULL_READY_CLAIMED = NO
RISK_POLICY_CHANGED = NO
SMC_POLICY_CHANGED = NO
ANTI_CHASE_POLICY_CHANGED = NO
```

No FAIR collector reset is required. No live-order path is touched.

## Point-in-time feature boundary

For a generation accepted at time `T`:

```text
feature timestamp = T
pre-decision start = T - 120 minutes
pre-decision end = T
```

All market features use closed candles whose data is available no later than
`T`.

Future +4% / invalidation information is not used in any feature or score.
It is attached only after feature construction as the evaluation label.

## Canonical and context timeframes

Canonical resistance geometry remains:

```text
5m
15m
1h
4h
```

The existing comparison context remains:

```text
6h
8h
12h
1d
1w
```

All comparison HTFs retain:

```text
gate_effect = NONE
```

They are reported for diagnosis and are **not** components of this V1 score.

# A. Resistance burden

The point-in-time initial ladder fields from the pinned source report are
converted into six bounded `0..1` components.

Fixed denominators:

```text
raw_zone_count_within_4pct       / 10
cluster_count_within_4pct        / 5
overlap_excess_zone_count        / 8
max_strength                     / 100
htf_zone_count                   / 6
multi_timeframe_cluster_count    / 4
```

Each component is clipped into `0..1`.

The resistance burden index is the **equal-weight arithmetic mean** of those
six components.

No outcome is used to learn or adjust these weights or denominators.

A larger burden index is worse.

# B. Pre-decision clearance capacity

At `T - 120m`, V1 freezes the actionable canonical resistance ladder that lies
within +4% of the then-current closed 5M reference price.

It then replays only the already-known interval:

```text
T - 120m -> T
```

using the existing resistance-break ATR buffer semantics.

This produces:

```text
pre_zone_clearance_ratio
pre_cluster_clearance_ratio
pre_clearance_velocity_zones_per_hour
```

If there were no zones/clusters at the start of the lookback, the corresponding
clearance ratio is `1.0`: there was no resistance burden to clear.

This is not future information because the interval ends at the decision.

# C. Closed-5M momentum

At `T`, using only closed 5M candles:

```text
EMA13 hold ratio over existing MAIN_CONTINUATION_HOLD_BARS
consecutive EMA13 hold bars
positive-close ratio
3-bar displacement / ATR
6-bar displacement / ATR
current volume / median prior 8 closed bars
close distance from EMA13
```

The implementation reuses current configuration values where applicable:

```text
EMA_FAST
MAIN_CONTINUATION_HOLD_BARS
MAIN_CONTINUATION_EMA13_TOLERANCE_PCT
SNR_ATR_PERIOD
```

## Capacity components

Eight equal-weight bounded components are used:

```text
1. pre_zone_clearance_ratio
2. pre_cluster_clearance_ratio
3. min(clearance_velocity / 2 zones/hour, 1)
4. EMA13 hold ratio
5. positive-close ratio
6. max(3-bar ATR displacement, 0) / 2
7. max(6-bar ATR displacement, 0) / 3
8. volume acceleration component
```

Volume acceleration is mapped as:

```text
clip((volume_accel - 0.8) / 1.2, 0, 1)
```

The capacity index is the equal-weight mean.

A larger capacity index is better.

# D. Combined score

The research score is deliberately simple and monotonic:

```text
burden   = mean(six burden components)
capacity = mean(eight capacity components)

net_edge = capacity - burden

ladder_momentum_score =
    clip(50 + 50 * net_edge, 0, 100)
```

Therefore:

```text
capacity == burden -> score 50
capacity > burden  -> score >50
capacity < burden  -> score <50
```

This is a ranking score only.

It does **not** mean:

```text
score >= X -> production READY
```

# E. Evaluation labels

Binary evaluation includes only:

```text
TARGET4_FIRST       -> positive
INVALIDATION_FIRST  -> negative
```

`HORIZON` is retained in the report but excluded from binary precision, recall,
F1 and AUC.

The target is still a fixed +4% research outcome, **not canonical TP1**.

# F. Per-symbol chronological calibration/OOS split

A global date split would be vulnerable to symbol/date confounding because the
historical primary and control episodes occur at different periods.

V1 instead sorts resolved generations separately inside every symbol.

Default:

```text
first 70% per symbol -> CALIBRATION
last 30% per symbol  -> OOS
```

For symbols with at least two resolved rows, at least one row is retained for
OOS.

A symbol with only one resolved row is calibration-only and cannot contribute
to its own OOS evaluation.

This is a chronological split, not random shuffling.

# G. Threshold calibration

The score weights are fixed and are not trained.

Only a **selection threshold** is calibrated.

Candidate thresholds are observed calibration scores. A threshold must select
at least:

```text
max(5 rows, 15% of calibration rows)
```

Preferred selection rule:

```text
maximize calibration recall
subject to calibration precision >= 65%
```

Tie breaks prefer:

```text
higher precision
more selected rows
lower threshold
```

If no calibration threshold reaches 65%, the fallback is maximum calibration
F1.

Critically:

```text
OOS_DATA_USED_FOR_THRESHOLD_SELECTION = FALSE
```

The chosen calibration threshold is then applied unchanged to OOS.

# H. Reported discrimination

V1 reports three point-in-time discrimination views:

```text
burden AUC
capacity AUC
combined score AUC
```

for overall and OOS where available.

For burden AUC, lower burden is considered better.
For capacity and combined score AUC, higher is better.

It also reports fixed score bins:

```text
0-20
20-40
40-60
60-80
80-100
```

with target4/invalidation rates.

# I. Research decision

The report does not authorize production changes.

Possible labels:

```text
PROMISING_FOR_LARGER_FORWARD_VALIDATION
PROMISING_BUT_BELOW_65PCT_TARGET
OOS_SAMPLE_TOO_SMALL_FOR_SUPPORT
NOT_SUPPORTED_BY_OOS
```

`PROMISING_FOR_LARGER_FORWARD_VALIDATION` requires at least five selected OOS
rows and OOS precision >=65%.

Even that verdict means only:

```text
larger forward / shadow counterfactual validation is justified
```

It does not mean the score may bypass the active 4% room gate.

# J. What would justify the next phase

A useful V1 result should show more than in-sample fit.

We want, at minimum:

```text
combined OOS AUC > random directionally
selected OOS precision >= 60%
preferably >= 65%
selected sample not trivially tiny
combined score better or materially more useful than burden alone
```

If that occurs, the next phase is a larger forward or shadow counterfactual
study using the score as **diagnostic evidence**, while canonical room, risk,
SMC and anti-chase remain owners of READY.

If OOS separation collapses, the resistance-ladder score hypothesis is rejected
instead of being tuned indefinitely on the same 96 historical rows.

# K. Explicit non-goals

V1 does not:

```text
lower room 4% -> 3% or 2%
bypass nearby resistance
create READY_SIGNAL
change risk geometry
change stop placement
change SMC
change anti-chase
change market guard
change data-freshness policy
change FAIR collector
place orders
```

The study exists to decide whether `resistance burden versus already-observed
clearance capacity` is worth carrying into a larger independent validation set.
