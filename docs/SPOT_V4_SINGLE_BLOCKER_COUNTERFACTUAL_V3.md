# SPOT V4 Single-Blocker Counterfactual V3

Status: **RESEARCH ONLY / READ ONLY**

## Why V3 exists

V2 preserved every R5 baseline READY generation and showed that naive additive
persistent-acceptance recovery still reduced precision:

- baseline: 15 READY, 8 TP1_FIRST, 7 STOP_FIRST, 53.333% TP1 rate;
- new V4 recovery: 3 READY, 1 TP1_FIRST, 2 STOP_FIRST, 33.333% TP1 rate;
- combined: 18 READY, 9 TP1_FIRST, 9 STOP_FIRST, 50.0% TP1 rate.

Therefore persistent acceptance is not sufficient to promote every recovered
candidate.

V2 also reported 135 accepted-but-non-READY rows, but its diagnostic denominator
can still contain baseline READY generations that V1 re-evaluated later as
non-READY. V3 corrects the denominator: only baseline-NON-READY generations are
eligible for recovery analysis.

## Refined blocker attribution

V2 used a broad SUPPORT label whenever no execution support was selected. V3
separates this state:

- `EXECUTION_SUPPORT_OUTSIDE_RISK_CAP` -> `RISK`;
- `EXECUTION_SUPPORT_UNAVAILABLE` -> `SUPPORT_UNAVAILABLE`;
- candidates exist but selection failed for another reason -> `SUPPORT_SELECTION`.

This prevents a risk-cap failure from being misread as a missing-support problem.

## Counterfactual replay scope

Only two single-blocker classes are replayed:

1. `TRIGGER` only: test whether the already point-in-time persistent acceptance
   composite could substitute for the missing final-trigger confirmation.
2. `ROOM` only: diagnostic replay using the already-complete point-in-time plan
   to find possible S/R room false negatives.

The following are intentionally not replayed:

- `RISK`: unchanged hard safety cap;
- `SUPPORT_UNAVAILABLE`: no structural stop, therefore no invented/hindsight SL;
- `SMC`, `CHASE`, or multi-blocker rows: no global relaxation.

A positive ROOM replay is not permission to relax the room threshold. It is a
candidate for a point-in-time resistance/maturity/epsilon audit.

## Trigger subreason audit

For trigger failures V3 reports:

- `HIGHER_LOW_MISSING`;
- `VOLUME_ACCEL_UNAVAILABLE`;
- `VOLUME_ACCEL_BELOW_MIN`;
- `CHASE_REFERENCE_UNAVAILABLE`;
- `CHASE_EXCEEDED`;
- `TRIGGER_COMPOSITE_OTHER`.

## Room gap audit

Room shortfall is classified as:

- `AT_OR_ABOVE_BOUNDARY`;
- `EPSILON_NEAR_BOUNDARY` <= 0.05 percentage point shortfall;
- `NARROW_SHORTFALL` <= 0.50 point;
- `MATERIAL_SHORTFALL` > 0.50 point;
- `UNAVAILABLE`.

## Safety contract

V3 does not mutate or relax:

- canonical READY;
- baseline READY geometry;
- risk caps;
- room threshold;
- SMC;
- anti-chase;
- support policy;
- paper executor;
- Telegram;
- runtime state;
- the active v3.3.35 168h acceptance process.

No production version promotion is implied by this audit.
