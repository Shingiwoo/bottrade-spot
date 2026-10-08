# Spot V4 Sonar -> Canonical Generation Bridge — S2 Request Contract

**Date:** 2026-10-07
**Session:** S2 / bounded engineering session
**Status:** PASS — source implemented and predeploy validated
**Scope:** FAST only
**Runtime deployment:** NO
**LIVE order:** unchanged / disabled

## Result

Implemented a request-only bridge:

    current Sonar Entry Decision
    + current active FAST Strength episode
    + exact existing Unified Opportunity FAST_STRENGTH provenance
    -> SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1
    -> GENERATION_REQUEST_READY

The bridge does not create a Generation.

It only materializes deterministic exact-lineage intent for S3 to consume.

## Files

    screener_v33/spot_v4/sonar_generation_request_v1.py
    scripts/spot_v4_sonar_generation_request_v1.py
    tests/test_spot_v4_sonar_generation_request_v1.py
    scripts/spot_v4_canonical_signal_dev_paper_v1.py

Minute-sidecar insertion:

    Micro Sonar
    -> FAST Strength
    -> Fast Qualification
    -> Sonar Entry Decision
    -> Sonar Generation Request

The canonical 5-minute Phase-4 owner is not changed in S2.

## Identity

A ready request binds:

    symbol
    opportunity_id
    fast_strength_episode_id
    sonar_decision_id
    sonar_decision_at
    sonar_evaluated_at
    sonar_action

Request ID:

    SGR = hash(
        model
        + symbol
        + opportunity_id
        + fast_strength_episode_id
        + sonar_decision_id
        + sonar_action
    )

The same exact identity is deterministic/idempotent.

Symbol-only Opportunity matching is forbidden.

## Eligibility

Only:

    DIRECT_ENTRY
    BREAKOUT_CONFIRMATION

can become:

    GENERATION_REQUEST_READY

The bridge fails closed for:

    non-actionable Sonar action
    missing immediate flow
    VERTICAL_CHASE
    FAILED_RECLAIM
    POST_EXPANSION_RETEST
    stale/future Sonar decision
    stale/future FAST Strength
    missing/inactive FAST Strength episode
    Sonar/FAST episode mismatch
    stale/future Unified Opportunity snapshot
    missing exact Opportunity episode provenance
    duplicate Opportunity binding for one FSI episode

Important cadence behavior:

    current Sonar episode exists
    but latest 5m Unified Opportunity still has older FSI episode
    -> WAIT_OPPORTUNITY_BINDING
    -> no Generation request

This preserves the S1 exact-episode rule and prevents symbol-only rebinding.

## Output states

The model contract exposes:

    WAIT_NOT_ACTIONABLE
    WAIT_OPPORTUNITY_BINDING
    WAIT_EPISODE_IDENTITY
    WAIT_STALE
    GENERATION_REQUEST_READY
    GENERATION_REQUEST_CONSUMED
    SUPERSEDED

S2 produces request/wait states only. GENERATION_REQUEST_CONSUMED and SUPERSEDED
are reserved for downstream S3 lifecycle integration.

## Safety invariants

    creates_generation   = false
    creates_ready        = false
    creates_paper_signal = false

    ready_mutation       = false
    paper_mutation       = false
    telegram_mutation    = false
    be_mutation          = false
    live_order_change    = false

No entry, SL, TP, leverage, quantity, order, or READY geometry is manufactured here.

## Validation

Focused S2 contract:

    tests/test_spot_v4_sonar_generation_request_v1.py
    11 / 11 PASS

Adjacent regression:

    test_spot_v4_fast_strength_ingress_v1.py
    test_spot_v4_unified_opportunity_v1.py
    test_spot_v4_sonar_entry_decision_forward_validation_v1.py

    38 / 38 PASS

Existing Signal Dev canonical harness:

    tests/test_spot_v4_canonical_signal_dev_paper_v1.py
    PHASE9_SIGNAL_DEV_TARGETED_TESTS = 24 / 24 PASS

Note: that file is a direct run_all() harness rather than a pytest-fixture suite,
so it was executed using its intended direct runner.

## Runtime-data dry-run

Dry-run source:

    current runtime Sonar Fresh Registry
    current FAST Strength ingress
    current Unified Opportunity

Output redirected to:

    /mnt/spot/ext/tmp/sonar-generation-request-s2-dryrun

Result around 2026-10-07 08:28 UTC:

    status                    = PASS
    decisions_observed        = 15
    generation_requests_ready = 0

    WAIT_NOT_ACTIONABLE = 6
    WAIT_STALE          = 9

    creates_generation   = false
    creates_ready        = false
    creates_paper_signal = false
    live_order_change    = false

This is a valid negative control: the bridge did not fabricate a request when
the current evidence was not eligible.

## S2 verdict

    S2_STATUS=PASS_REQUEST_CONTRACT_PREDEPLOY

    EXACT_FSI_BINDING=REQUIRED
    SYMBOL_ONLY_FALLBACK=FORBIDDEN
    REQUEST_ID_IDEMPOTENT=PASS

    GENERATION_MUTATION=NO
    READY_MUTATION=NO
    PAPER_MUTATION=NO
    LIVE_ORDER_CHANGE=NO
    RUNTIME_DEPLOY=NO

Next bounded session:

    S3 — consume GENERATION_REQUEST_READY in the existing Phase-4
         Unified Generation/Requalification owner and mint/rearm only
         through canonical lifecycle rules.
