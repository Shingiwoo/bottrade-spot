# Spot V4 — Sonar S4 Exact Generation-Instance Identity Repair V1

Status: **PREDEPLOY VALIDATED**
Date: **2026-10-05**

## Why this repair exists

Timing/identity research initially used a surrogate S/R-derived plan fingerprint. A later audit of existing code showed that Spot V4 already has canonical lineage infrastructure:

- Unified Opportunity produces `opportunity_id`;
- Unified Generation/Requalification produces `generation_id + started_at`;
- Early Evidence Bridge already computes `generation_instance_id`;
- Final Entry Policy already produces `market_context_id + entry_policy_id`;
- Canonical BS READY already carries `opportunity_id + generation_id + plan_hash`;
- Sonar S4 Generation -> Entryable Timing is already active in the existing External Intelligence chain.

Therefore this repair does not create a new Timing Advisor or identity producer.

It repairs the existing S4 observer to reuse canonical identity fields already available upstream.

## Existing defect

S4 previously considered the Phase5 join exact when only these matched:

    symbol
    opportunity_id
    generation_id

Canonical identity documentation already states that `generation_id` alone is not sufficient because the same deterministic ID may reappear after lifecycle reset.

The exact instance contract is:

    generation_instance_id =
      hash(opportunity_id + generation_id + generation_started_at)

Therefore S4's Phase5 timing join was weaker than the current canonical identity contract.

A second observability issue existed in the S4 summary:

- S4 retains up to 240 historical tracked generations;
- five retained historical challenger rows currently contain old lineage failures;
- `identity_failure_count` included those retained failures;
- the runtime verdict therefore remained `IDENTITY_REVIEW_REQUIRED` even though the two current candidates had no identity failure.

Historical failures are valid evidence and must remain retained, but they must not be confused with current-cycle health.

## Repair

S4 schema is bumped from 1.0.0 to 1.1.0.

For every valid S4 generation row, S4 now exposes:

    generation_instance_id
    generation_instance_identity =
      opportunity_id+generation_id+started_at

The value is produced by reusing the existing canonical helper from:

    screener_v33.spot_v4.early_evidence_bridge_v1

No second identity algorithm is introduced.

For an exact Phase5 join S4 now requires:

    same symbol
    + same generation_id
    + same generation_started_at

A matching opportunity/generation pair with a different generation start fails closed as:

    PHASE5_GENERATION_INSTANCE_MISMATCH

When the exact Phase5 instance join passes, S4 exposes already-existing Phase5 identity:

    market_context_id
    entry_policy_id
    entry_plan_id = entry_policy_id
    entry_plan_identity_alias = true

The alias matches the existing canonical R2 contract; it is not a new plan identity.

## Current vs retained identity health

S4 keeps the existing total:

    identity_failure_count

and adds:

    current_identity_failure_count
    retained_identity_failure_count

The S4 health verdict now uses only current identity failures:

    current_identity_failure_count > 0
      -> IDENTITY_REVIEW_REQUIRED

    current_identity_failure_count == 0
      -> COLLECT_S4_GENERATION_ENTRYABLE_TIMING

Retained historical failures remain in the rows and total count.

## Validation

Focused regression:

    S4 tests + Early Evidence Bridge tests = 29/29 PASS

Live-data dry-run used current runtime inputs and copied prior S4 state, with all output redirected to scratch:

    /mnt/spot/ext/tmp/sonar-s4-exact-identity-dryrun

No production state was mutated.

Dry-run result:

    schema_version                  = 1.1.0
    tracked_generation_count        = 240
    current_candidate_count         = 2
    identity_failure_count          = 5
    current_identity_failure_count  = 0
    retained_identity_failure_count = 5
    entryable_forward_count         = 124
    plus4_objective_observed_count  = 56
    verdict                         = COLLECT_S4_GENERATION_ENTRYABLE_TIMING

Current exact candidates:

### BIGTIMEUSDT

    opportunity_id       = UO-2bd1f515f4cfffbed074
    generation_id        = UG-83b28b04a04aedf371df
    generation_instance  = GI-802ad3bc8cc1936db95ea8af
    entry_plan_id        = EP-7d1a6fabd4a98f0623a4
    market_context_id    = MC-544b497006dbf620776d
    Phase5 instance join = PASS
    tracking_status      = ENTRYABLE_FORWARD_TRACKING

### QUICKUSDT

    opportunity_id       = UO-0caa32e09c5c5642907a
    generation_id        = UG-0519150333d52a35c8e1
    generation_instance  = GI-3580e673a38646253fbf1521
    entry_plan_id        = EP-f66d3660050be461ef6c
    market_context_id    = MC-fc67d4d8b6d32807a032
    Phase5 instance join = PASS
    tracking_status      = ENTRYABLE_FORWARD_TRACKING

The repair does not change:

- tracked generation count;
- entryable count;
- +4 observation count;
- S3 candidate selection;
- Phase4 generation semantics;
- Phase5 entry policy;
- READY authority;
- PAPER;
- Telegram;
- BE;
- live orders.

## Existing-code reuse finding

A scratch rerun of the older R2 Exact Lineage Bridge was also performed using the current runtime sources.

The R2 implementation SHA in live runtime matches latest Git exactly, but its R1 origin-event source stopped on 2026-10-03. With current Unified Opportunity state, all 1,426 historical origins therefore correctly return:

    WAIT_EXACT_OPPORTUNITY

This is source staleness, not missing identity code.

The active Early Evidence Bridge has already absorbed current generation-instance binding and is the correct current source for S4.

## Safety

    decision_authority = NONE
    execution_effect   = NONE
    market_request     = NONE
    READY mutation     = NONE
    PAPER mutation     = NONE
    Telegram mutation  = NONE
    BE mutation        = NONE
    LIVE order change  = NONE
