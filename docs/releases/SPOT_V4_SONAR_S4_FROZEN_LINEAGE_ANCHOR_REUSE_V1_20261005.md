# Spot V4 — Sonar S4 Frozen Lineage Anchor Reuse V1

Status: **PREDEPLOY VALIDATED**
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
