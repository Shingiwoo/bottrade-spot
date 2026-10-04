# Spot V4 — Normal Timing Exposure Audit V1 — preregistration

Status: **RESEARCH-ONLY / OUTCOME-BLIND / PRE-AUDIT**

## Research question

Parent Repair proved too rare to justify another dedicated predictive holdout.

The next question is the common path:

> After a stable BS plan exists, how often do 15M entry structure and 5M execution become ready before the stricter 1H-aligned state, and how much timing latency would be introduced by waiting for 1H?

## Source reconciliation

SOP Analisis Crypto v2.1 uses the default hierarchy:

    1H  = setup authority
    15M = primary entry
    5M  = execution

Current Spot V4 canonical Git documentation is more specific for this runtime/research lineage:

    1H  = macro / secondary context
    15M = structural owner / entry permission
    5M  = execution refinement

It also states that 1H must not be a default hard blocker.

This audit does not silently choose one statement and discard the other. It measures both states separately.

## Frozen states

NORMAL_PARENT_CLEAR:

    4H available and non-adverse
    + 12H unavailable or non-adverse

PRIMARY_READY_15M5M:

    NORMAL_PARENT_CLEAR
    + 15M supportive / non-adverse
    + 5M supportive / non-adverse

1H is observed but is not required for this state.

ALIGNED_IDEAL:

    PRIMARY_READY_15M5M
    + 1H supportive / non-adverse

LTF_LEADING:

    PRIMARY_READY_15M5M
    + 1H not yet supportive / non-adverse

## Frozen cohort and anchor

Use the same 48-symbol deterministic stratified cohort as Parent Repair Exposure Audit V1.

The previous audit completed 48/48 outcome-blind rows and found 33 symbols with a validated first stable-plan timestamp.

For this audit:

- scan only symbols with a validated stable-plan anchor;
- start at that first stable-plan timestamp;
- stop at the frozen canonical baseline decision;
- scan closed 5M cutoffs;
- do not recompute or assert plan actionability;
- do not read trade outcomes.

This is a state-frequency/latency audit only.

## Metrics

Measure:

- frequency of NORMAL_PARENT_CLEAR;
- frequency of PRIMARY_READY_15M5M;
- frequency of ALIGNED_IDEAL;
- frequency of LTF_LEADING;
- lead of PRIMARY_READY_15M5M versus canonical baseline;
- lead of ALIGNED_IDEAL versus canonical baseline;
- delay from PRIMARY_READY_15M5M to 1H alignment;
- count where 1H never aligns before baseline;
- count where waiting for 1H costs at least 15 minutes.

## Preregistered decision rule

A fresh predictive holdout is justified only if both are true:

    PRIMARY_READY_15M5M appears in >= 8 stable-plan symbols

and

    >= 4 symbols show material 1H-wait latency
    (>=15 minutes later alignment or no 1H alignment before baseline)

If the rule is met, the next predictive study may compare:

    Policy A = 15M-primary + 5M execution, 1H secondary
    Policy B = wait for 1H-aligned IDEAL

Both must keep the same stable/frozen BS plan geometry.

If the rule is not met, no predictive holdout is justified.

## Forbidden

This audit must not compute or inspect:

- TP1 / SL outcomes;
- MFE / MAE;
- PnL;
- +4 / +10 hit;
- win rate;
- expectancy.

No READY, Telegram, BE, live order, service, timer, or runtime mutation is allowed.
