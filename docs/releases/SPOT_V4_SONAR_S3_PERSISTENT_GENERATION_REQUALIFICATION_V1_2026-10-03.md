# Spot V4 — SONAR S3 Persistent Opportunity → Generation Requalification V1

Status: **SOURCE COMPLETE / PREDEPLOY PASS / RESEARCH-ONLY**
Date: **2026-10-03**

## Objective

S3 measures the P1.5 priority: persistent Opportunity → new causal evidence → requalification → Generation.

S3 does not create a production Generation. It joins the deployed S2 persistent SONAR lineage to the existing research-only SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1 contract.

## Architecture

    S2 persistent SONAR lineage
      → exact current opportunity_id + symbol
      → existing Unified Generation/Requalification V1
      → S3 forward comparison

Existing Phase-4 structural logic is reused rather than duplicated.

## Identity

S2 remains the lineage source: episode_id + symbol → persistent_opportunity_lineage_id → current_opportunity_id.

S3 candidate ownership is deduplicated at the current Opportunity level. Multiple SONAR lineages may converge on one Opportunity; their lineage IDs remain visible but only one Opportunity-level challenger row exists. Symbol-only fallback is prohibited.

## Classifications

- CANONICAL_GENERATION_PRESENT
- NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
- WAIT_RETEST
- WAIT_REQUALIFICATION
- WAIT_REBASE
- WAIT_GEOMETRY
- THESIS_INVALIDATED
- WAIT_INTEGRITY
- WAIT_EXACT_PHASE4_JOIN
- IDENTITY_COLLISION

A NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY challenger requires an S2 current Opportunity, exact Phase-4 Opportunity+symbol join, no canonical Generation, Phase-4 lifecycle GENERATION_ACTIVE_RESEARCH, and a Phase-4 research generation_id.

This remains observation only; S3 does not mint or bind canonical Generation.

## Required event distinction

- NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
- SAME_GENERATION_REQUALIFIED
- CANONICAL_GENERATION_BOUND
- S3_REQUALIFICATION_STATE_CHANGED

SAME_GENERATION_REQUALIFIED is emitted only when the same canonical Generation identity persists while the research lifecycle returns to GENERATION_ACTIVE_RESEARCH.

## Predeploy baseline probe

Read-only VPS probe during implementation:

    S2 lineages                              = 35
    current Opportunity groups              = 17
    exact Phase-4 joins                      = 17
    canonical Generation groups             = 5
    Opportunity groups without canonical Gen= 12
    new-generation challengers now          = 0
    WAIT_RETEST                              = 9
    WAIT_REQUALIFICATION                     = 2
    WAIT_GEOMETRY                            = 1
    identity collisions                      = 0

This is not an S3 outcome cohort. The S3 activation watermark starts when the deployed runner first materializes state.

## Causality and safety

    historical backfill    = FALSE
    outcome source read    = FALSE
    future source read     = FALSE
    symbol-only join       = FALSE
    market request         = FALSE
    Opportunity creation   = FALSE
    Generation creation    = FALSE
    Entry mutation         = FALSE
    Qualification mutation = FALSE
    READY mutation         = FALSE
    PAPER mutation         = FALSE
    Telegram mutation      = FALSE
    BE mutation            = FALSE
    LIVE mutation          = FALSE
    automatic promotion    = FALSE
    DECISION_AUTHORITY     = NONE
    EXECUTION_EFFECT       = NONE

S3 reads only S2 and Phase-4 research snapshots and performs no additional Binance request.

## Scheduler

No new scheduler. Existing External Intelligence chain becomes Early Evidence Bridge → Forward Validation → P1.5 Attribution → S2 Evidence Lineage → S3 Persistent Generation Requalification. S3 is fail-open.

## Validation

    focused suite = 43 / 43 PASS
    py_compile    = PASS
    diff check    = PASS

Coverage includes exact identity join, no symbol fallback, duplicate lineage deduplication, wait states, challenger classification, canonical Generation suppression, baseline no-event behavior, both required requalification event classes, canonical Generation observation, future-source rejection, and regressions for S2/Phase-4/External Intelligence.

## Promotion boundary

S3 evidence may support later S4/S6 work. It does not authorize global gate relaxation, direct SONAR entry, production Generation creation, READY/PAPER changes, or automatic promotion.
