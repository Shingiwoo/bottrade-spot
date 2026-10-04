# Spot V4 — Plan Identity Continuity Diagnostic V1 — preregistration

Status: **PRE-DIAGNOSTIC / OUTCOME-BLIND**
Date: **2026-10-05**

## Why this diagnostic exists

Normal Timing Predictive Holdout V1 Stage 0 failed before outcomes were opened.

The failure was caused by full canonical fingerprint continuity:

- 21/24 fresh symbols formed a stabilized plan;
- 20/21 broke the full fingerprint before baseline;
- median stable-to-break time was 5 minutes;
- only one symbol remained evaluable for Policy A.

That failed 24-symbol holdout is not reused here.

## Fresh cohort

Use all 24 remaining plan-bearing symbols with at least 10 minutes of pre-decision history after excluding:

- all prior outcome-seen timing symbols;
- all Parent Repair / Normal Timing exposure symbols;
- all 24 failed predictive Stage-0 symbols.

Frozen symbols:

DYMUSDT, CETUSUSDT, ARPAUSDT, AEVOUSDT, GMXUSDT, ALTUSDT,
ANIMEUSDT, APEUSDT, CVCUSDT, GALAUSDT, PIXELUSDT, PROVEUSDT,
CHRUSDT, SYNUSDT, C98USDT, ROBOUSDT, RSRUSDT, ENJUSDT,
TLMUSDT, BANANAUSDT, QNTBUSDT, ASTSBUSDT, FTTUSDT, SKLUSDT.

No trade outcome is used to select this cohort.

## Frozen canonical fingerprint components

The current research fingerprint is decomposed into:

1. strategy
2. lane
3. direction
4. nearest-support zone_id
5. invalid_source
6. support_tier
7. TP1 target source

Direction is derived from canonical-valid frozen geometry and is not guessed from symbol naming.

## Stabilization

A reference plan is stabilized when the **full fingerprint** is identical on two consecutive closed-5M cutoffs.

The second matching cutoff is the stabilization time.

The snapshot at that cutoff becomes the frozen reference.

## Identity masks

The diagnostic measures continuity of four preregistered masks from the same frozen reference:

FULL
    strategy + lane + direction + zone_id
    + invalid_source + support_tier + target_source

NO_ZONE
    strategy + lane + direction
    + invalid_source + support_tier + target_source

SOURCE_CORE
    strategy + lane + direction
    + invalid_source + target_source

OWNER_ONLY
    strategy + lane + direction

These are diagnostic masks only. None is promoted by this study.

## Continuity

Scan every closed-5M cutoff from stabilization through the canonical baseline.

- invalid canonical snapshot breaks every still-active mask;
- a valid snapshot breaks a mask when one of that mask's fields differs from the frozen reference;
- a broken mask cannot rejoin the same stabilized generation.

## First FULL-break diagnostics

When the full fingerprint first breaks, record which components changed.

If the break snapshot remains canonical-valid, also record:

- entry-zone overlap ratio;
- entry-zone midpoint drift %;
- invalidation drift %;
- TP1 drift %;
- whether current causal entry remains inside the frozen entry zone.

Descriptive drift bands are frozen at:

    <=0.10%
    <=0.25%
    <=0.50%
    <=1.00%

Zone-overlap bands:

    >=0.50
    >=0.80

No geometry tolerance in this diagnostic declares two plans equivalent.

## Interpretation rules

A component is tagged **dominant churn** only if it changes in at least 50% of valid full-fingerprint breaks.

A strong full-vs-owner instability signal requires:

    FULL survival to baseline <25%
    AND
    OWNER_ONLY survival to baseline >=50%

If observed, the study may propose a revised identity hypothesis only.

It may not promote that identity and may not reopen outcomes.

Any revised identity must be preregistered and validated on a separate future fresh cohort.

## Forbidden

This diagnostic must not inspect:

- TP1/SL realized outcome;
- MFE/MAE;
- PnL;
- win rate;
- expectancy.

It must not:

- retune the failed Stage-0 cohort;
- mutate canonical fingerprint/runtime;
- alter READY, Telegram, BE, live-order, service, or timer behavior.
