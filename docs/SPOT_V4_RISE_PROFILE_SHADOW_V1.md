# Spot V4 Rise Profile Shadow V1

## Purpose

Classify Spot BUY_ALL / Early Entry detections by the *shape and expected persistence of upside* before any entry signal is produced. This is research-only evidence collection and does not modify Strategy Matrix, READY, paper execution, Telegram, or live orders.

## Core rule

Decision profile and realized outcome are separate objects:

- `decision_profile`: point-in-time Early Entry + exact Macro Context + existing Strategy Matrix facts only;
- `realized_profile`: post-detection MFE/MAE truth label for evaluation only.

Outcome fields are forbidden from profile assignment.

## Decision profiles

- `FAST_EXPLOSIVE` -> `CURRENT_OR_SHALLOW_RETEST`
- `PULLBACK_EXPANSION` -> `PENDING_PULLBACK_OR_RECLAIM`
- `CONTINUATION_TREND` -> `RETEST_OR_EMA_ACCEPTANCE`
- `SWING_EXPANSION` -> `PERSISTENT_HTF_PULLBACK_OR_RETEST`
- `MAJOR_MOVER_CANDIDATE` -> `BASE_BREAK_RETEST_WITH_RUNNER`
- `NO_EDGE_UNCLASSIFIED` -> `NO_SIGNAL`

A detection may have several candidate profiles. `primary_profile` is deterministic and preserves all secondary candidates in evidence. V1 precedence is:

`MAJOR_MOVER_CANDIDATE > SWING_EXPANSION > CONTINUATION_TREND > PULLBACK_EXPANSION > FAST_EXPLOSIVE`.

This precedence is a research hypothesis, not a production admission rule.

## Realized move classes

MFE is bucketed exclusively as:

- `< +2%`: `LT_2`
- `+2% .. < +4%`: `MOVE_2_4`
- `+4% .. < +8%`: `MOVE_4_8`
- `+8% .. < +20%`: `MOVE_8_20`
- `+20% .. < +50%`: `MOVE_20_50`
- `>= +50%`: `MOVE_50_PLUS`

The evaluation also records `UPSIDE_DOMINANT`, `DOWNSIDE_DOMINANT`, or `BALANCED` from `MFE` versus `abs(MAE)`.

## Causality / forward contract

- Early Entry source: immutable point-in-time registration.
- Macro join: exact `detection_id`.
- Strategy Matrix: existing point-in-time classifier reused, not changed.
- Market fetch: none.
- Forward profile registrations freeze only after activation cutover and only when exact macro evidence is available.
- Historical rows are descriptive calibration only and are not written into forward registration storage.
- Forward profile registrations never contain MFE/MAE outcome fields.
- Outcome updates are joined only while producing aggregate evaluation.

## Output

Research root:

`research/spot_v4_rise_profile_shadow_v1/`

Files:

- `activation_manifest.json`
- `registrations/<detection_id>.json` — immutable forward profile registration
- `latest_summary.json`

Summary exposes:

- BUY_ALL and macro-join counts;
- forward frozen registration count;
- pending-macro forward count;
- profile match counts;
- historical descriptive profile evaluation;
- forward profile evaluation;
- currently active forward profiles and profile-specific entry-model hint.

## Safety contract

- `EXECUTION_EFFECT=NONE`
- `profile_assignment_uses_outcome=false`
- `strategy_mutation=false`
- `ready_mutation=false`
- `paper_mutation=false`
- `telegram_mutation=false`
- `live_order_change=false`
- `historical_backfill=false`

## Interpretation

V1 is not a claim that the profile taxonomy is already predictive. It exists to collect forward evidence that answers:

1. Which point-in-time profile catches the largest share of coins reaching +2 / +4 / +8 / +20 / +50?
2. Which profiles produce upside-dominant versus downside-dominant excursions?
3. Which profiles need immediate entry, retest, pullback, or persistent swing geometry?
4. Which detections remain `NO_EDGE_UNCLASSIFIED` and should not produce a signal?

Only after enough forward evidence should profile-specific entry rules be connected to canonical paper signal production.
