# Spot V4 — Normal Timing Predictive Holdout V1 — Stage 0 Result

Status: **COMPLETE / OUTCOME-BLIND / OUTCOME GATE FAILED**
Date: **2026-10-04**

## Frozen provenance

- Predictive preregistration SHA: `a920edd030f4bcd325594e356f49b261571a37de`
- Stage-0 implementation SHA: `1ca6d565732d0d11b717d29c22cc1ad436575e6e`
- Raw result SHA256: `1c93236b6d56611275ef0ce99b64d84e30e6fc56750af144294770987f453a28`
- Semantic result SHA256: `4f82ee58b4992dc9f2368f7ee127fe4528373a40f0da65c894413cded294edc7`
- Fresh source cohort: 24 symbols
- Outcome inspected: NO

## Frozen Stage-0 gate

Outcome could be opened only if both were true:

    Policy A evaluable >= 8
    LTF-leading >= 4

Observed:

    stable plan found       = 21/24
    Policy A evaluable      = 1/24
    Policy B early          = 0/24
    Policy B fallback       = 1/24 among Policy A
    LTF-leading             = 1/24
    candidate recall        = 100%

Only LAYERUSDT produced a valid pre-baseline Policy-A advisory.

Therefore:

    POLICY_A_GATE = FAIL
    LTF_GATE      = FAIL
    OUTCOME_OPEN  = PROHIBITED

No TP1, SL, MFE, MAE, PnL, win rate, expectancy, or future outcome was inspected.

## Outcome-blind bottleneck diagnosis

The dominant failure was not lack of a stable plan.

Of the 21 stable plans:

    generation break before baseline = 20
    stable through baseline          = 1
    stable but no Policy A           = 20
    no-Policy-A with generation break= 20

Time from stable confirmation to generation break:

    median = 5 minutes
    minimum = 5 minutes
    maximum = 110 minutes

The only stabilized generation that survived to the baseline was LAYERUSDT, and it was also the only Policy-A / LTF-leading case.

## Interpretation

The result does **not** establish that 15M+5M timing itself is rare.

The previous Normal Timing Exposure Audit showed PRIMARY_READY_15M5M in 14/33 stable-plan symbols.

The fresh predictive Stage 0 added a stricter requirement:

    immutable canonical fingerprint continuity
    + current canonical snapshot validity
    + frozen entry-zone containment

That stricter identity-continuity contract reduced evaluability to 1/24 because the fingerprint churned quickly.

The current fingerprint includes fields such as canonical S/R zone identity and plan-source metadata that can change while the broader trade idea may still be economically the same. Stage 0 does not prove which fingerprint component is responsible; it only proves that the full frozen fingerprint, as preregistered, is too unstable for this predictive study.

## Decision

    STAGE0_COMPLETE                  = PASS_24_OF_24
    OUTCOME_BLIND                    = PASS
    OUTCOME_OPEN_GATE                = FAIL
    OUTCOME_REPLAY                   = PROHIBITED
    SAME_HOLDOUT_THRESHOLD_TUNING    = PROHIBITED
    CANONICAL_PROMOTION              = NO
    RUNTIME_DEPLOYMENT               = NO

Do not weaken the gate or change the fingerprint on this same 24-symbol holdout and then open outcomes.

## Recommended next research

The next valid research step is a separate **plan-identity continuity diagnostic**, still outcome-blind.

Its purpose should be to determine which canonical fingerprint components are stable enough to represent the same BS trade generation versus which are expected telemetry/source churn.

That diagnostic must not use TP/SL/MFE/MAE and must not retroactively alter this failed Stage-0 study.

Any revised identity model must be preregistered and evaluated on a separate fresh cohort before outcome-based testing.
