# Spot V4 — Timing Advisor Exact Identity Source Requirements V1

Status: **RESEARCH DATA REQUIREMENT / NO RUNTIME CHANGE**
Date: **2026-10-05**

## Purpose

The historical point-in-time freeze cannot support a valid persistent Timing Advisor identity because it lacks exact canonical lineage fields.

Future Timing Advisor research must not infer identity from mutable S/R-derived fingerprint components when canonical generation lineage is available.

## Required identity tuple

For each causal plan observation, capture:

    symbol
    opportunity_id
    generation_id
    generation_started_at
    generation_instance_id
    entry_policy_id / entry_plan_id
    plan_hash

Generation instance must follow the canonical contract:

    generation_instance_id =
      hash(opportunity_id + generation_id + generation_started_at)

Do not use `generation_id` alone as persistent identity.

## Required timing fields

Also capture, at the same causal observation:

    observed_at / decision_at
    canonical plan valid
    strategy
    lane
    side
    entry zone
    invalidation
    TP1
    1H timing/context state
    15M structural/timing state
    5M execution state
    anti-chase status
    S/R hard-block status

## Research use

The next identity-validation study should ask:

1. Does one exact `generation_instance_id + entry_plan_id` remain stable across the period where Timing Advisor should wait/execute?
2. When `plan_hash` changes inside the same generation instance, is the change an allowed immutable-plan replacement/new plan or evidence that timing must stop?
3. Can 15M/5M timing states vary inside one exact canonical generation without changing BS trade ownership?

## Safety boundary

This document does not authorize:

- changing canonical generation semantics;
- weakening exact-lineage joins;
- merging separate generation instances;
- changing READY authority;
- changing plan geometry;
- opening trade outcomes before a future fresh identity-validation preregistration is committed.

The requirement is to improve research provenance, not to alter BS or BE runtime behavior.
