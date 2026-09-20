> **SUPERSEDED — 2026-09-20:** successor-target correction (`TP1=max(4%,2R)` from actual successor entry) invalidated this candidate. Corrected development is 3/6 TP1 with 50% positive-control retention. Corrected cumulative independent evidence is 2/8 TP1 with 40% retention. P3 is not authorized. See `docs/SPOT_V4_P2_TARGET_GEOMETRY_CORRECTION_AND_INVALIDATION_V1.md`.

# Spot V4 — P2 Profile Characterization V2

Status: **SUPERSEDED / P2 PROFILE CANDIDATE INVALIDATED**

Date: 2026-09-18

Baseline:

```text
main@de4687c5e36c378e9a80d3730cffc85f556ced98
```

This document extends
`SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1.md`.

## 1. Purpose

P2 V1 found `CONFIRMED_HL_BOS_CONTINUATION` as the strongest causal
entry-profile candidate, but positive-control retention was only 2/3 because
DGBUSDT regressed.

V2 applies the project-wide failure-decomposition rule:

```text
BAD CASE != AUTOMATIC GLOBAL BLOCKER
```

The DGB regression is decomposed before any production rule is considered.

## 2. Source cohort

Source artifact:

```text
spot_v4_entry_plan_quality_p0_candidate_v4/latest.json
```

Current contract is frozen to:

```text
strategy_id      = CONTINUATION_V4
strategy_version = 4.0.0-rc1-paper
archetype        = CONFIRMED_HL_BOS_CONTINUATION
```

This gives seven current-contract archetype rows:

```text
UNI
DGB
ATOM
NEAR
ESP
ZEC
MINA
```

Legacy/current Macro Scalp rows in the same research artifact are excluded.

## 3. Point-in-time causal refinement

V2 reconstructs the existing `recent_impulse_phase` from Binance Spot 15m
candles strictly closed before successor entry.

The profile-specific rule is:

```text
CONFIRMED_HL_BOS_CONTINUATION
+
impulse_phase != POST_PUMP_RETRACE
```

The excluded phase is not promoted to a global blocker.

Scope is explicitly:

```text
PROFILE_BLOCKER_SCOPE =
CONFIRMED_HL_BOS_CONTINUATION_ONLY
```

It remains valid for another strategy/profile to interpret
`POST_PUMP_RETRACE` differently.

## 4. Development result

```text
current-contract archetype rows = 7

POST_PUMP_RETRACE
  DGB                         = 1
  profile-specific blocked   = 1

matched profile rows         = 6
successor TP1_FIRST          = 6 / 6 = 100%

positive controls            = 2
positive controls retained   = 2 / 2 = 100%

P1 ENTRY_GEOMETRY_DEFECT     = 4
entry defects repaired       = 4 / 4 = 100%
```

Matched rows:

| Symbol | Baseline | P1 class | Causal phase | Successor |
| --- | --- | --- | --- | --- |
| UNI | STOP_FIRST | ENTRY_GEOMETRY_DEFECT | ACTIVE_CONTINUATION | TP1_FIRST |
| ATOM | TP1_FIRST | GOOD | ACTIVE_CONTINUATION | TP1_FIRST |
| NEAR | STOP_FIRST | ENTRY_GEOMETRY_DEFECT | NO_RECENT_IMPULSE | TP1_FIRST |
| ESP | STOP_FIRST | ENTRY_GEOMETRY_DEFECT | NO_RECENT_IMPULSE | TP1_FIRST |
| ZEC | TP1_FIRST | GOOD | ACTIVE_CONTINUATION | TP1_FIRST |
| MINA | STOP_FIRST | ENTRY_GEOMETRY_DEFECT | ACTIVE_CONTINUATION | TP1_FIRST |

Profile-specific blocked row:

| Symbol | Baseline | P1 class | Causal phase | Successor |
| --- | --- | --- | --- | --- |
| DGB | TP1_FIRST | GOOD | POST_PUMP_RETRACE | STOP_FIRST |

## 5. Why this is not outcome leakage

The classifier reads only:

```text
closed Binance Spot 15m candles
with close_time < successor_entry_at
```

Then:

```text
recent_impulse_phase()
→ profile identity / profile-specific blocker
→ freeze classification
→ score already-existing historical successor outcome
```

Outcome is not an input feature.

## 6. Negative evidence retained

P2 causal strengthening also tested broader alternatives on the development
window. These are deliberately **not** promoted.

### Generic fresh generation

Fresh-generation trigger + current full-plan qualification was too broad.
Generation validity alone did not distinguish outcome.

### Generic 5m HL → BOS with retracement

A generic confirmed 5m HL → bullish BOS sequence with retracement <= 0.618
routed many failures. It is not a standalone profile.

### ZigZag / slower pivot overlay

5m/15m 5/5 structure adds useful context but does not independently separate
winner and failure clusters.

Therefore:

```text
HH/HL engine replacement = NO
ZIGZAG as entry trigger  = NO
5/5 overlay              = STRUCTURAL CONTEXT ONLY
```

### Macro regime and relative strength

Existing causal BTC, USDT.D and coin-vs-BTC telemetry was reconstructed at the
first requalification attempt. Macro regime and relative strength were not
sufficient standalone discriminators.

### Current generation-trigger features

Existing generation features:

```text
unbroken HL
fresh micro breakout
EMA13 5m hold
EMA13 15m acceptance
volume acceleration >= existing threshold
anti-chase <= existing threshold
```

were not sufficient standalone profile discriminators.

No thresholds were relaxed to force a PASS.

## 7. DGB invalidation geometry is supporting evidence only

DGB also has unusually small successor stop distance relative to local ATR.
That observation supports the interpretation that DGB is a different
execution/invalidation character.

It is **not** converted into an arbitrary global ATR-floor or minimum-percent
stop rule.

Structural invalidation remains authoritative.

## 8. P2 acceptance

Frozen gate:

```text
minimum routed sample                >= 5
minimum successor TP1 rate           >= 80%
minimum positive-control retention   >= 80%
```

V2 result:

```text
routed                               = 6
successor TP1 rate                   = 100%
positive-control retention           = 100%
entry-geometry repair                = 100%

P2_PROFILE_CANDIDATE_PASS            = YES
P2_VERDICT                           = P3_RESEARCH_CANDIDATE_AVAILABLE
```

This means P2 now has at least one qualifying **research candidate**.

It does **not** authorize P3 implementation yet.

## 9. Independent historical holdout — opened once / HOLD_SAMPLE

The exact Candidate V4 generator was recovered from SentinelX audit and verified
against historical bytecode before the reserved holdout was opened.

Development reproduction:

```text
Candidate V4 rows              = 99
plan / selection parity        = 99 / 99
CONFIRMED_HL_BOS_CONTINUATION = 12
SWEEP_CHOCH_BOS               = 20
NO_TRADE                      = 67
```

The reserved holdout selector remained unchanged:

```text
2026-09-02T00:00:00Z
→ 2026-09-07T00:00:00Z

CONTINUATION_V4 / 4.0.0-rc1-paper
crypto-only decisive rows = 39
STOP_FIRST                = 26
TP1_FIRST                 = 13
excluded                  = 4
```

The holdout was then run exactly once.

Frozen P2 profile result:

```text
matched profile rows          = 3
AR   TP1_FIRST -> TP1_FIRST
NEAR STOP_FIRST -> TP1_FIRST
ZEC  TP1_FIRST -> TP1_FIRST

successor TP1 rate            = 3 / 3 = 100%
positive-control retention    = 2 / 2 = 100%
POST_PUMP_RETRACE blocked     = 0
```

The pre-registered minimum routed sample is 5. Therefore:

```text
P2_HOLDOUT_PERFORMANCE_FAIL = NO
P2_HOLDOUT_SAMPLE_PASS      = NO
P2_HOLDOUT_STATUS           = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED   = NO
```

The 39-row holdout must not be rerun, redefined or used for threshold tuning.
At least two additional independent routed profile cases are required under the
same frozen classifier.

Full closeout:
`docs/SPOT_V4_P2_INDEPENDENT_HISTORICAL_HOLDOUT_V1.md`.

## 10. Binance market-data contract

Historical reconstruction uses public Binance Spot klines with 5m/15m
intervals and a strict closed-candle cutoff.

No authenticated endpoint or exchange execution action is required.

## 11. Reproducible artifacts

Implementation:

```text
research/spot_v4_p2_profile_characterization_v2.py
tests/test_spot_v4_p2_profile_characterization_v2.py
```

Validated research snapshot:

```text
snapshot_sha256 =
1827151c415a53c4369a52cea3247b466bd24cd9731db935f0f03942f9200e75

script_sha256 =
f95aa50285932bbe551e2d2c7a4c4049539303333dc839e36d76ef9fd1831511

test_sha256 =
5fcb54b98f90dd8fa4bc87de88b788838a91e1ad3b6be52cbdebf33d259447d1
```

## 12. Safety

```text
AUTHORITY                     = RESEARCH_ONLY
STRATEGY_MUTATION             = NO
READY_MUTATION                = NO
TELEGRAM_MUTATION             = NO
PAPER_EXECUTION_MUTATION      = NO
LIVE_ORDER_CHANGE             = NO
BE_AUTHORITY_CHANGE           = NO
GLOBAL_BLOCKER_PROMOTION      = NO
P3_IMPLEMENTATION_ALLOWED     = NO
PRODUCTION_PROMOTION_ALLOWED  = NO
```
