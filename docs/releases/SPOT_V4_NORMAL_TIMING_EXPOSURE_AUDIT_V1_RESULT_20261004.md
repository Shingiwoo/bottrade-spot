# Spot V4 — Normal Timing Exposure Audit V1 — Final Result

Status: **COMPLETE / OUTCOME-BLIND / PREDICTIVE HOLDOUT JUSTIFIED**
Date: **2026-10-04**

## Frozen provenance

- Preregistration SHA: `cd7c8e7165ca18c4b2524b72a0185a66cce7d296`
- Execution/checkpoint SHA: `5915b31038df456fa701d90ed6d5c5c9adb35fac`
- Final checkpoint doc predecessor: `f2038e9fef1b0457af1e22f9f5dac4b52352443e`
- Raw result SHA256: `20bd9b2bb44e0d96ae3e7302759ad6f7f2ac1106d7c29bfc694b161192ddb36e`
- Semantic result SHA256: `19e1f5bae5e6c622bc74ab7648ef399be062f2b93c3157ba34eacfc2e82685f0`
- Parent checkpoint validation: 48/48 HIT
- Normal Timing checkpoint completion: 48/48
- Outcome data read: NO

## Authority reconciliation

SOP Analisis Crypto v2.1 default hierarchy:

    1H  = setup authority
    15M = primary entry
    5M  = execution

Current Spot V4 canonical Git contract is more specific:

    1H  = macro / secondary context
    15M = structural owner / entry permission
    5M  = execution refinement
    1H  = not a default hard blocker

The audit therefore measured both timing states separately.

## Frozen state definitions

PRIMARY_READY_15M5M:

    normal parent clear
    + 15M supportive / non-adverse
    + 5M supportive / non-adverse
    + 1H observed but not required

ALIGNED_IDEAL:

    PRIMARY_READY_15M5M
    + 1H supportive / non-adverse

LTF_LEADING:

    PRIMARY_READY_15M5M
    + 1H not yet supportive / non-adverse

## Final exposure summary

    sample_n                                  = 48
    stable_plan_anchor_n                      = 33
    normal_parent_clear_n                     = 16

    PRIMARY_READY_15M5M                       = 14/33 = 42.424%
    ALIGNED_IDEAL                             = 8/33  = 24.242%
    LTF_LEADING                               = 6/33  = 18.182%

    primary without pre-decision 1H alignment = 6
    material 1H-wait latency cases            = 6

    median PRIMARY_READY lead vs baseline      = 102.966 minutes
    median ALIGNED_IDEAL lead vs baseline      = 25.922 minutes
    median primary -> 1H alignment             = 0.0 minutes

The zero median primary-to-1H alignment lag requires interpretation: the eight aligned cases were already 1H-aligned when PRIMARY_READY first appeared. The six LTF-leading cases never obtained 1H alignment before the canonical baseline. There were no sampled cases where 1H aligned later inside the pre-decision window after a 15M+5M-ready state.

## PRIMARY_READY symbols

- BMTUSDT
- SFPUSDT
- CGPTUSDT
- AXLUSDT
- FIDAUSDT
- ORCAUSDT
- WUSDT
- RAYUSDT
- QKCUSDT
- INTWBUSDT
- KERNELUSDT
- OPGUSDT
- AUDIOUSDT
- THEUSDT

## Material 1H-wait latency symbols

All six had PRIMARY_READY_15M5M before the canonical baseline but no ALIGNED_IDEAL before baseline:

| Symbol | PRIMARY_READY lead vs baseline |
| --- | ---: |
| CGPTUSDT | 11.485m |
| RAYUSDT | 76.543m |
| INTWBUSDT | 210.456m |
| KERNELUSDT | 410.159m |
| OPGUSDT | 1671.031m |
| AUDIOUSDT | 191.037m |

This is the exact operational question the audit was designed to detect: requiring 1H alignment as a mandatory confirmation would suppress these six 15M+5M-ready windows entirely before the canonical baseline.

## Preregistered decision rule

Required:

    PRIMARY_READY_15M5M >= 8 stable-plan symbols
    AND
    material 1H-wait latency >= 4 symbols

Observed:

    PRIMARY_READY_15M5M = 14
    material latency     = 6

Verdict:

    PRIMARY_READY_REQUIREMENT   = PASS
    MATERIAL_LATENCY_REQUIREMENT = PASS
    PREDICTIVE_HOLDOUT_JUSTIFIED = YES

## Interpretation

The exposure audit supports the current Spot V4 authority split more strongly than a universal 1H confirmation requirement.

The state evidence says:

    stable BS plan
    -> parent clear
    -> 15M + 5M can become execution-ready
    -> in a meaningful subset, 1H never aligns before baseline

This does **not** prove that the earlier 15M+5M timing is more profitable or safer. No TP1, SL, MFE, MAE, PnL, hit-rate, or expectancy was read.

It only establishes that the earlier state is common enough, and the 1H-wait opportunity cost is large enough, to justify a fresh predictive holdout.

## Decision

    AUDIT_COMPLETE          = PASS_48_OF_48
    OUTCOME_BLIND           = PASS
    PRIMARY_READY_EXPOSURE  = SUFFICIENT
    1H_WAIT_LATENCY         = MATERIAL
    PREDICTIVE_HOLDOUT      = JUSTIFIED_BY_PREREGISTERED_RULE

    1H_HARD_BLOCKER         = NOT_JUSTIFIED_FROM_EXPOSURE
    CANONICAL_PROMOTION     = NO
    RUNTIME_DEPLOYMENT      = NO

No threshold is changed by this result.

## Next research stage

Preregister a fresh predictive holdout that compares two timing policies over the same frozen BS plan identity:

Policy A — 15M-primary:

    stable plan identity exists
    + parent clear
    + 15M supportive / non-adverse
    + 5M supportive / non-adverse
    + canonical structural/anti-chase/actionability still valid
    + 1H remains secondary context

Policy B — 1H-aligned:

    same frozen plan identity and actionability
    + Policy A requirements
    + 1H supportive / non-adverse

The two policies must not rebuild strategy, lane, stop, target geometry, or plan ownership. They may differ only in execution timing.

A fresh holdout must be selected outcome-blind before any TP/SL/MFE/MAE outcome is inspected.
