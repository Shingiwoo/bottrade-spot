# Spot V4 Terminal Impulse Deceleration Forensic V1

## Purpose

`SPOT_V4_TERMINAL_IMPULSE_DECELERATION_FORENSIC_V1` is a read-only research study that follows the validated late-impulse / exhaustion parity forensic.

The preceding study established two facts on the 26-row out-of-sample parity subset:

1. existing chase / stale / exhaustion parity is not selective enough to become the answer by itself; and
2. invalidations showed a narrower point-in-time pattern worth measuring: larger long-horizon displacement, weaker recent displacement relative to that longer impulse, and more frequent volume climax.

This module freezes that feature shape. It does **not** create a production gate, classifier, score, room bypass, READY state, or execution change.

## Source contracts

Two pinned reports are required by the VPS validation wrapper:

- `SPOT_V4_LATE_IMPULSE_EXHAUSTION_PARITY_FORENSIC_V1`
- `SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1`

The parity source must have:

- zero row errors;
- zero fetch errors;
- exactly 26 OOS rows; and
- research decision `EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY`.

The ladder source supplies the complete resolved generation set and exact acceptance identities.

## Cohort roles

### Discovery subset

The exact 26 OOS rows from the parity forensic remain the discovery subset:

- 14 `TARGET4_FIRST`
- 12 `INVALIDATION_FIRST`

The same rows were already inspected to formulate the deceleration hypothesis. Therefore this module does **not** call them a fresh holdout.

### Historical context

The remaining resolved rows from the same ladder cohort are reconstructed only as historical context. They precede some of the discovery rows and therefore cannot be relabeled as independent OOS validation.

Expected resolved ladder rows:

- 92 binary resolved rows in total
- 26 discovery rows
- 66 historical-context rows

A strictly later temporal forward or shadow cohort remains mandatory before any policy proposal.

## Point-in-time feature reconstruction

For every binary-resolved generation, the script fetches only closed 5-minute candles available at or before `accepted_at`.

It reconstructs ATR-normalized displacement:

- `displacement_3bar_atr`
- `displacement_6bar_atr`
- `displacement_12bar_atr`

and volume context:

- current volume / prior-20 median volume
- current volume / prior-20 mean volume

No future candle is used to create a feature. Future `TARGET4_FIRST` versus `INVALIDATION_FIRST` is only the post-hoc label.

## Frozen deceleration features

For a positive 12-bar long impulse:

```text
ratio_3_to_12 = displacement_3bar_atr / displacement_12bar_atr
ratio_6_to_12 = displacement_6bar_atr / displacement_12bar_atr

gap_12_minus_3 = displacement_12bar_atr - displacement_3bar_atr
gap_12_minus_6 = displacement_12bar_atr - displacement_6bar_atr
```

The ratios are unavailable when 12-bar displacement is not positive. This is a semantic/numerical rule: a non-positive 12-bar move is not a long bullish impulse to which a terminal-bull-impulse ratio should be attached.

The continuous deceleration fraction is:

```text
deceleration_fraction_6_vs_12 = max(0, 1 - ratio_6_to_12)
```

No production cutoff is applied to that value.

## Volume

The prior forensic already used `2.5x` current/prior-20-median as a diagnostic volume-climax marker. V1 preserves that exact diagnostic only:

```text
volume_climax_ge_2_5x
```

There is no sweep over 2.0x, 2.25x, 2.75x, 3.0x, or other alternatives.

## Interaction diagnostics

The module computes continuous interactions only:

```text
long_impulse_x_volume
    = max(displacement_12bar_atr, 0)
      * volume_vs_prior20_median

decel6_x_volume
    = deceleration_fraction_6_vs_12
      * volume_vs_prior20_median

long_impulse_x_decel6_x_volume
    = max(displacement_12bar_atr, 0)
      * deceleration_fraction_6_vs_12
      * volume_vs_prior20_median
```

These are research features, not scores and not gates.

## Frozen feature directions

Before evaluating this module, the expected failure-risk directions are fixed as follows:

- higher 12-bar displacement: higher failure risk;
- lower `3/12` ratio: higher failure risk;
- lower `6/12` ratio: higher failure risk;
- higher `12-3` gap: higher failure risk;
- higher `12-6` gap: higher failure risk;
- higher volume/median20: higher failure risk;
- higher volume/mean20: higher failure risk;
- higher interaction terms: higher failure risk.

The tool never flips a direction simply because the observed AUC would look better in the opposite direction.

## Effect measurement

For every frozen continuous feature, V1 reports:

- winner and failure coverage;
- risk-oriented pairwise AUC;
- risk-oriented Cliff's delta; and
- leave-one-symbol-out AUC stability.

This is descriptive discrimination measurement, not classifier training.

An AUC is always interpreted in the frozen risk direction. A value below 0.5 therefore counts against the hypothesis instead of triggering an automatic direction reversal.

## Discovery directional check

V1 also reports four predeclared median-direction checks:

1. `ratio_6_to_12` lower in failures;
2. `gap_12_minus_6` higher in failures;
3. volume/median20 higher in failures;
4. long-impulse × deceleration × volume interaction higher in failures.

The resulting research decision is only one of:

- `DISCOVERY_PATTERN_DIRECTIONALLY_CONSISTENT`
- `DISCOVERY_PATTERN_MIXED`

Even a directionally consistent result is **not** production evidence because the feature shape was discovered from this same 26-row subset.

## What this study explicitly does not do

V1 does not:

- change room from 4%;
- create room bypass or rearm policy;
- alter risk or stop geometry;
- alter SMC;
- alter anti-chase;
- change trigger confirmation;
- create a new exhaustion gate;
- train a classifier;
- fit feature weights;
- create an aggregate momentum/exhaustion score;
- sweep deceleration thresholds;
- sweep volume thresholds;
- create canonical READY;
- change paper execution;
- change live execution;
- reset or mutate the FAIR collector.

## Required next step

If the frozen feature directions remain coherent, the only supported next step is to collect a **strictly later** forward or shadow cohort with the feature definitions unchanged.

That later study should record the continuous feature values before the outcome and only then evaluate:

- distribution stability;
- discrimination;
- symbol concentration;
- regime sensitivity;
- candidate precision / recall tradeoffs if a threshold study is eventually justified.

No production threshold should be chosen from this V1 discovery cohort.
