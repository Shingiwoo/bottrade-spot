# Spot V4 — Sonar S4 Frozen Lineage Anchor Reuse V1

Status: **DEPLOYED / POST-CUTOVER NATURAL-CYCLE PASS**
Date: **2026-10-05**

## Context

After Sonar S4 Exact Generation-Instance Identity Repair V1 was deployed,
natural runtime output correctly moved to schema 1.1.0 and exposed exact
generation-instance identity.

The first post-deploy runtime validation found one current identity failure:

    IOUSDT
    LINEAGE_EVIDENCE_INCOMPLETE:SEL-d7d3b70031b57fc2de39ae5a

This was not a missing canonical generation or Phase5 identity.

The same persistent lineage had already been resolved successfully by S4 in
older tracked generations. Its frozen Sonar anchor remained present in S4
state:

    persistent lineage = SEL-d7d3b70031b57fc2de39ae5a
    episode_id         = EE-48bd82fc617bd4a44c15
    anchor event       = 79c870bcb9e1c0cf91fa50fa
    anchor price       = 0.1546
    observed_at        = 2026-10-03T09:20:54Z

The Early Evidence Bridge current retention window no longer contained that
episode, so a new S4 generation using the same persistent lineage could not
re-resolve the anchor from the current bridge snapshot.

## Existing-code reuse rule

No new collector, market request, lineage ID, or anchor source is introduced.

S4 now reuses a prior frozen S4 Sonar anchor only when:

    persistent_opportunity_lineage_id is identical
    AND
    symbol is identical
    AND
    prior frozen anchor has a valid source event ID and price

If multiple prior anchors for the same lineage+symbol disagree on event ID,
price, or episode ID, reuse fails closed with an anchor collision condition.

Resolution order:

    same-generation existing frozen anchor
    -> prior S4 frozen anchor for exact lineage + symbol
    -> current live S2 + Early Evidence Bridge resolution
    -> fail closed

A reused anchor is annotated:

    reuse_source = PRIOR_S4_FROZEN_LINEAGE

This preserves the original causal anchor; it does not reconstruct or
retroactively choose a better anchor.

## Validation

Focused regression:

    Sonar S4 + Early Evidence Bridge = 30/30 PASS

A dedicated test covers:

- a new generation;
- the same persistent lineage and symbol;
- the original bridge episode absent from the current retention snapshot;
- a valid prior S4 frozen anchor.

Expected behavior:

    reuse prior frozen anchor = PASS
    identity failure          = NONE
    generation-instance join  = PASS

## Live-source scratch validation

Input:

- current runtime S3/S2/Phase4/Phase5/Early Evidence sources;
- copied current S4 prior state;
- all output redirected to scratch.

Result:

    tracked generations          = 240
    current candidates            = 3
    entryable forward             = 123
    +4 objective observed         = 55
    identity failures total       = 5
    current identity failures     = 0
    retained identity failures    = 5
    verdict                       = COLLECT_S4_GENERATION_ENTRYABLE_TIMING

IOUSDT:

    opportunity_id       = UO-6676db4d07345e147db1
    generation_id        = UG-039c3c36c0eba12be82a
    generation_started   = 2026-10-05T01:00:34.926204Z
    generation_instance  = GI-46738ceda84a7a217138142d
    entry_plan_id        = EP-ce8328f31e7834241fa1
    market_context_id    = MC-aaeda67f4f2a04a5a046
    Phase5 instance join = PASS
    tracking_status      = WAIT_ENTRYABLE_FORWARD
    identity_failures    = []

The frozen anchor reused by IOUSDT is the previously stored causal S4 anchor,
not a new external fetch.

## Safety

Unchanged:

    decision_authority = NONE
    execution_effect   = NONE
    market_request     = NONE
    READY mutation     = NONE
    PAPER mutation     = NONE
    Telegram mutation  = NONE
    BE mutation        = NONE
    LIVE order change  = NONE

Schema remains 1.1.0.


## Production deployment closeout

Deployment completed from merged PR #809.

    DEPLOY_SHA = 157484e8f02abd9b4ebf56fbe3fe729f9d52a9b1

Runtime module:

    screener_v33/spot_v4/sonar_generation_entry_timing_v1.py

Deployment receipt:

    /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
    SPOT_V4_S4_LINEAGE_ANCHOR_REUSE-157484e8-20261005T022452Z/
    deploy.receipt.txt

Final cutover verification:

    runtime owner        = root:root
    runtime mode         = 0644
    py_compile           = 3/3 PASS
    runtime hash parity  = 3/3 PASS
    service restart      = NO
    new scheduler        = NO
    new timer            = NO
    new market request   = NO
    READY mutation       = NO
    PAPER mutation       = NO
    Telegram mutation    = NO
    BE mutation          = NO
    LIVE order change    = NO

Natural Unified BS post-deploy cycle:

    service result                    = success
    ExecMainStatus                    = 0
    cycle start                       = 2026-10-05 02:25:03Z
    cycle end                         = 2026-10-05 02:29:40Z
    S4 evaluated_at                   = 2026-10-05T02:29:31.924906Z
    S4 schema                         = 1.1.0
    tracked_generation_count          = 240
    current_candidate_count           = 2
    identity_failure_count            = 6
    current_identity_failure_count    = 0
    retained_identity_failure_count   = 6
    entryable_forward_count           = 123
    plus4_objective_observed_count    = 55
    verdict                           = COLLECT_S4_GENERATION_ENTRYABLE_TIMING

Current BIGTIMEUSDT and QUICKUSDT rows continued to expose exact
`generation_instance_id + entry_plan_id` and passed the Phase5 exact
generation-instance join.

IOUSDT was no longer a current S3 candidate in this natural cycle, so the
natural cycle did not re-exercise the IO frozen-lineage reuse path. The IO
reuse path was validated immediately before merge against current live-source
inputs in scratch, where it resolved:

    generation_instance_id = GI-46738ceda84a7a217138142d
    entry_plan_id          = EP-ce8328f31e7834241fa1
    identity_failures      = []
    tracking_status        = WAIT_ENTRYABLE_FORWARD
    reuse_source           = PRIOR_S4_FROZEN_LINEAGE

The old IO identity-review row remains retained historical evidence and is
included in `retained_identity_failure_count`; it is not a current-cycle
failure.

Final status:

    FINAL_STATUS = PASS_S4_LINEAGE_ANCHOR_REUSE_PRODUCTION_ACCEPTANCE


## Production deployment closeout

Merged PR:

    #809

Exact deployment SHA:

    157484e8f02abd9b4ebf56fbe3fe729f9d52a9b1

Runtime module SHA256:

    86dcca71653af3e1e9bf079287cb7cba51616dd7cd91f5e501d2487beb4d0642

Deployment receipt:

    /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
    SPOT_V4_S4_LINEAGE_ANCHOR_REUSE-157484e8-20261005T022452Z/
    deploy.receipt.txt

Receipt verification:

    runtime hash parity = 3/3 PASS
    module owner        = root:root
    module mode         = 0644
    py_compile          = 3/3 PASS
    service restart     = NO
    new scheduler       = NO
    new timer           = NO
    new market request  = NO

No READY/PAPER/Telegram/BE/live-order mutation occurred.

## Post-cutover natural-cycle acceptance

Cutover completed at:

    2026-10-05T02:24:52Z

A subsequent natural S4 output was produced at:

    evaluated_at = 2026-10-05T02:29:31.924906Z

Therefore the acceptance sample is strictly post-cutover.

Observed:

    schema_version                   = 1.1.0
    tracked_generation_count         = 240
    current_candidate_count          = 2
    identity_failure_count           = 6
    current_identity_failure_count   = 0
    retained_identity_failure_count  = 6
    entryable_forward_count          = 123
    plus4_objective_observed_count   = 55
    verdict                          = COLLECT_S4_GENERATION_ENTRYABLE_TIMING

Current BIGTIMEUSDT and QUICKUSDT both retained:

    generation_instance_id
    entry_plan_id
    market_context_id
    phase5_exact_generation_instance_join = true
    identity_failures = []

### IOUSDT evidence distinction

The pre-merge live-source scratch validation proved that IOUSDT can reuse the
previously frozen exact-lineage anchor and resolve to:

    generation_instance_id = GI-46738ceda84a7a217138142d
    entry_plan_id          = EP-ce8328f31e7834241fa1
    Phase5 instance join   = PASS
    identity failures      = []

By the first completed post-cutover natural cycle, IOUSDT was no longer in the
current S3 candidate set. Its older failed row therefore became retained
history and the reuse path was not naturally re-exercised for IOUSDT after
cutover.

Accordingly, production acceptance claims:

    exact merged runtime parity               = PASS
    post-cutover S4 natural cycle              = PASS
    current S4 identity health                 = PASS
    frozen-lineage reuse unit/regression       = PASS
    frozen-lineage reuse live-source dry-run   = PASS
    IOUSDT post-cutover natural reuse exercise = NOT_APPLICABLE_CANDIDATE_EXITED

No stronger claim is made.

## Final status

    FINAL_STATUS=PASS_S4_LINEAGE_ANCHOR_REUSE_RUNTIME_ACCEPTANCE
