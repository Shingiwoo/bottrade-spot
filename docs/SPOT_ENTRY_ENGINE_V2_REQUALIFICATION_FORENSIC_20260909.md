# Spot V4 Entry Engine V2 — Requalification Forensic

Date: 2026-09-09

Status: RESEARCH / SHADOW ONLY

## Safety contract

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Problem isolated

The Early Entry V1 execution filters keep using the immutable historical
checkpoint as the denominator for several current-execution distances:

- entry-zone consumed / chase;
- distance to previous 1H high;
- distance to previous 4H high;
- distance to EMA13 5M.

The checkpoint is valid provenance, but it is not always the correct current
execution anchor after the same opportunity has formed a fresh structure.

Entry Engine V2 separates:

```text
OPPORTUNITY_ORIGIN
  immutable provenance / analytics

REQUALIFICATION_ANCHOR
  dynamic current setup anchor / execution geometry
```

The anchor may reset only when contemporaneous structure qualifies. Time alone
cannot reset the anchor.

## Runtime evidence — Early Entry registrations

Runtime cohort inspected: 276 exact Early Entry registrations.

V1 `ENTRY_ZONE_CONSUMED` blocked 165 registrations. All 165 were within 2.5%
of their local detection/requalification anchor when measured locally.

For previous-1H-high proximity:

```text
V1 checkpoint-relative blocker count = 196
requalification-relative blocker     = 19
rescued denominator mismatches        = 180
```

No thresholds were relaxed in this counterfactual; only the denominator was
changed from stale checkpoint to the current requalification anchor while the
frozen market level stayed unchanged.

## Requalification-only counterfactual

Using the existing structural requirements:

- features complete;
- current price within the existing previous-1H-high proximity threshold;
- EMA13 5M hold >= 1;
- higher-low 5M present;
- local move from requalification anchor <= 2.5%;
- local invalidation not below -3%;

produced:

```text
V1 eligible                 = 34 / 276
V2 requalification eligible = 143 / 276
V1 fail -> V2 rescue        = 109 in the earlier fixed snapshot
```

The live research directory continued receiving new registrations during the
analysis, so the later exact replay contained 110 rescue IDs. This difference
is cohort growth, not a denominator rewrite.

## 24h outcome replay on exact detection IDs

Later exact replay:

```text
rescue IDs with outcome = 110
mature >=24h            = 93
immature                 = 17
```

Mature V2-rescue cohort:

```text
+4% hit       = 36 / 93 = 38.7%
+8% hit       = 17 / 93
+20% hit      = 8 / 93
median MFE    = +2.31%
median MAE    = -2.95%
MAE <= -2.5% = 52 / 93
```

The anchor correction therefore improves opportunity recall but is not, by
itself, a sufficient entry-quality gate.

For comparison, the mature V1-pass cohort in the same runtime evidence had:

```text
n             = 27
+4% hit        = 7 / 27 = 25.9%
median MFE     = +2.10%
median MAE     = -1.90%
```

The rescue cohort captures more upside but also incurs materially heavier
adverse excursion.

## Causal ordering proxy

The retained outcome tracker has exact timestamps for standardized +4% and
-3% threshold hits when those thresholds are reached.

Important: -3% is a standardized adverse threshold for paired research. It is
not a replacement for profile-specific structural SL.

Mature V2-rescue ordering:

```text
TP +4 first       = 30
-3% first         = 35
not decisive      = 28
decisive total    = 65
TP-first decisive = 46.2%
```

Mature V1-pass ordering:

```text
TP +4 first       = 7
-3% first         = 8
not decisive      = 12
decisive total    = 15
TP-first decisive = 46.7%
```

Requalification alone improves recall, not decisive precision.

## Strategy Matrix re-run with corrected geometry facts

The existing Strategy Matrix thresholds were kept unchanged. Only these stale
geometric facts were recomputed against the requalification anchor while
retaining the same frozen market levels:

- `fill_move_pct`;
- `dist_ema13_5m_pct`;
- `vs_prev1h_high_pct`;
- `vs_prev4h_high_pct`.

Momentum cells do not depend on those stale distance fields and therefore
serve as an important independent check.

Selected cell results in the mature rescue cohort:

```text
FAST_MOMENTUM
  n=25
  +4 hit=68.0%
  TP-first decisive=68.2%

MEDIUM_MOMENTUM
  n=36
  +4 hit=61.1%
  TP-first decisive=62.1%

MEDIUM_BREAKOUT
  n=29
  +4 hit=62.1%
  TP-first decisive=70.8%

PULLBACK_ANY
  n=24
  +4 hit=37.5%
  TP-first decisive=41.2%

NO V2 MATRIX MATCH
  n=32
  +4 hit=21.9%
  TP-first decisive=33.3%
```

## High-confidence triple confluence

The strongest existing-matrix combination was:

```text
FAST_MOMENTUM
+ MEDIUM_MOMENTUM
+ MEDIUM_BREAKOUT
```

No Strategy Matrix threshold was changed to obtain this group.

Observed mature rescue result:

```text
n                         = 17
+4 hit                    = 12 / 17 = 70.6%
TP +4 first / decisive    = 12 / 16 = 75.0%
-3% first / all           = 4 / 17  = 23.5%
median MFE                = +6.64%
median MAE                = -3.02%
```

This is promising enough to freeze as a forward-shadow hypothesis, not to
promote to canonical READY.

## Shadow gate contract

`SPOT_V4_EARLY_ENTRY_REQUALIFICATION_MATRIX_GATE_V1` classifies:

```text
requalification invalid
  -> REQUALIFICATION_BLOCKED

0 strong cells
  -> WATCH_NO_STRONG_MATRIX

1 strong cell
  -> WATCH_SINGLE_STRONG_CELL

2 strong cells
  -> ARMED_STRONG_CONFLUENCE

3 strong cells + incomplete structural geometry
  -> HIGH_CONFIDENCE_WAIT_GEOMETRY

3 strong cells + complete structural geometry
  -> HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW
```

Strong cells are frozen as:

```text
FAST_MOMENTUM
MEDIUM_MOMENTUM
MEDIUM_BREAKOUT
```

Timeframe ownership remains:

```text
15M = primary structure
5M  = execution precision
1H  = context / relative-strength evidence, not the entry trigger
```

## Next validation requirement

Before any canonical mutation:

1. run the triple-confluence gate prospectively;
2. build/attach structural invalidation and target geometry;
3. replay first-touch pending retest/pullback causally;
4. compare TP1_FIRST, STOP_FIRST, MFE, MAE and move-consumed versus current
   canonical entry;
5. verify VET-like delayed-ignition episodes remain persistent and can
   requalify without time-only lineage reset;
6. reject promotion if adverse-first materially exceeds the research target.
