# Canonical Change Control

Status: **CANONICAL_ACTIVE**
Version: **1.0.0**

## Universal lifecycle

```text
HYPOTHESIS
→ RESEARCH
→ QUALIFIED_RESEARCH
→ INDEPENDENT_HOLDOUT
→ FORWARD_VALIDATION
→ PROMOTION_CANDIDATE
→ CANONICAL_PENDING
→ CANONICAL_ACTIVE
→ SUPERSEDED
→ RETIRED
```

Tests can prove implementation integrity; they cannot skip the evidence lifecycle for trading semantics.

## Required impact declaration

Every material PR must declare:

```text
CHANGE_ID
PLAN
SECTOR_OWNER
CHANGE_TYPE
CANONICAL_BEHAVIOR_CHANGE
DIRECTLY_AFFECTED
INDIRECTLY_AFFECTED
EXPLICITLY_UNCHANGED
INPUT_CONTRACT_CHANGE
OUTPUT_CONTRACT_CHANGE
SCHEMA_VERSION_BEFORE
SCHEMA_VERSION_AFTER
RESEARCH_EVIDENCE
HOLDOUT
FORWARD_VALIDATION
REPLACED_RULE
RETIRED_COMPONENTS
ROLLBACK_TARGET
DEPLOY_SHA
RUNTIME_PARITY
DOCUMENTATION_UPDATED
```

## Semantic contract versions

- PATCH — defect repair without semantic authority/interface change.
- MINOR — backward-compatible field/capability addition.
- MAJOR — authority, behavior or incompatible interface change.

## Promotion rule

Promotion must replace or supersede the old authority. Do not create permanent chains such as `old/new/shadow/override/adapter` when one owner can be replaced.

## Cross-sector atomicity

A change that requires multiple sector contracts must version and promote them together with compatibility requirements.

## Operational source of truth

```text
EXACT DEPLOYED GIT SHA
→ DEPLOYMENT RECEIPT + RUNTIME HASH/PARITY
→ CURRENT RUNTIME STATE
→ CANONICAL CONTRACT
→ CURRENT RELEASE RECORD
→ RESEARCH / HANDOFF
```

For intended behavior before deployment, the reviewed canonical contract in Git is authoritative. For what is actually running, deployed evidence wins.


## Research registration — SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1 — 2026-09-20

A new forward-only feature-freeze observer may be deployed without changing
canonical trading semantics.

```text
CHANGE_ID=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1
CHANGE_TYPE=MINOR_RESEARCH_CAPABILITY
CANONICAL_BEHAVIOR_CHANGE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
```

Its registrations must be outcome-free at freeze time and may advance only
through the normal research → holdout → forward-validation promotion lifecycle.


## Repair registration — SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1 — 2026-09-20

```text
CHANGE_ID=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1
CHANGE_TYPE=PATCH_RESEARCH_CAUSALITY
CANONICAL_BEHAVIOR_CHANGE=NO
REPLACES_RESEARCH_MODEL=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1
V1_REGISTRATION_COUNT=0
CAUSAL_FIX=FRAME_PREFIX_REBUILT_AT_EACH_BREAK
STALE_ENTRY_POLICY=REJECT_NEXT_OPEN_IF_OBSERVER_LATENCY_GT_90S
RUNTIME_HOST=EXISTING_MTF_1M_CADENCE
NEW_SERVICE=NO
NEW_TIMER=NO
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```


## Operational patch — V1.1 artifact readability — 2026-09-20

```text
CHANGE_ID=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1_ARTIFACT_MODE
CHANGE_TYPE=PATCH_OBSERVABILITY
CANONICAL_BEHAVIOR_CHANGE=NO
RESEARCH_SEMANTICS_CHANGE=NO
ARTIFACT_FILE_MODE=0644
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```
