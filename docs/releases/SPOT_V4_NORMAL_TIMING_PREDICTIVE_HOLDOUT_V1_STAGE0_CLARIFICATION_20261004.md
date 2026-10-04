# Spot V4 — Normal Timing Predictive Holdout V1 — Stage 0 execution clarification

Status: **PRE-STAGE0 / OUTCOME-BLIND**

This document resolves implementation details that were intentionally not outcome-derived.

The predictive thresholds, cohort, state definitions, and outcome guardrails are unchanged from preregistration SHA:

`a920edd030f4bcd325594e356f49b261571a37de`

## Stable-plan confirmation

A stable plan is confirmed at the **second** of two consecutive closed-5M cutoffs where:

- canonical snapshot is valid at both cutoffs;
- the canonical plan fingerprint is identical at both cutoffs.

The stabilized/frozen geometry is copied from the second confirmation cutoff:

- strategy;
- lane;
- direction;
- entry zone;
- invalidation;
- TP1.

The second cutoff is the earliest timestamp from which Timing Advisor may begin evaluating Policy A/B.

## Generation continuity

After stabilization, each subsequent closed-5M cutoff up to the canonical baseline is checked causally.

The current generation ends immediately when either is true:

- canonical snapshot becomes invalid / unavailable;
- canonical fingerprint differs from the stabilized fingerprint.

No later reappearance of the same fingerprint is joined back into the original generation.

This prevents Timing Advisor from bridging a broken canonical plan lifecycle.

## Policy timing

At each cutoff while continuity holds:

Policy A requires:

- NORMAL_PARENT_CLEAR;
- 15M supportive/non-adverse;
- 5M supportive/non-adverse;
- current canonical snapshot remains valid;
- fingerprint continuity;
- current causal close lies inside the frozen entry zone.

Policy B requires all Policy A conditions plus:

- 1H supportive/non-adverse.

The first matching cutoff is recorded for each policy.

If Policy B has no matching cutoff before generation break/baseline, Policy B comparison time is the canonical baseline fallback. Candidate recall is therefore unchanged.

## Outcome-blind Stage 0 gate

No outcome file may be read or evaluated in Stage 0.

Only after the complete 24-symbol Stage-0 result is committed may outcome evaluation proceed, and only if:

    Policy A evaluable >= 8
    LTF-leading >= 4

where LTF-leading means Policy A has an early advisory and Policy B has no equally early 1H-aligned advisory at that Policy-A cutoff.

No thresholds may be modified after Stage 0.
