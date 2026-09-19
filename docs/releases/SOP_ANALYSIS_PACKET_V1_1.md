# SOP Analysis Packet V1.1

Status: **IMPLEMENTATION CANDIDATE — READ-ONLY SOURCE COVERAGE EXTENSION**

## Source normalization

    CANONICAL V4 READY (V4R1-*) ----\
                                      -> SOP DECISION NORMALIZER -> SOP_ANALYSIS_PACKET_V1_1
    MULTI-STRATEGY READY (MSP-*) ----/

The exporter remains a read-only consumer. It owns neither READY, strategy, entry, qualification, targets nor exchange execution.

## Immutable MSP decision source

New prospective artifact:

    research/spot_v4_multi_strategy_paper_v1/decisions/MSP-<id>.json

Snapshot contract:

    model = SPOT_V4_MULTI_STRATEGY_DECISION_SNAPSHOT_V1
    immutable = true
    historical_reconstruction = false
    decision_state = AUTHORITATIVE_READY
    authoritative_ready = true
    ready_source = MULTI_STRATEGY_PAPER
    ready_owner_contract = strategy_id
    canonical_ready = null

Lifecycle fields such as fill_price, fill_at, MFE, MAE, first_hit_at, invalid_at and same-bar outcome state are absent, not nulled.

Snapshot creation piggybacks the existing multi-strategy cycle. Snapshot failure is recorded but cannot block the existing paper signal or Telegram READY flow.

## Decision data retained

For MACRO_SCALP_V1 the snapshot retains the pristine frozen signal, exact Early Entry registration, exact Macro Context, decision observer, full causal geometry, execution-policy plan, S/R, SMC evidence and exact frozen targets.

For CONTINUATION_V4 it retains the pristine frozen MSP signal and the exact canonical READY row used by the adapter, including ex-ante features, structure provenance, target intelligence and blockers/warnings.

The normalized packet exposes the immutable raw source under source_decision.snapshot so human/ChatGPT analysis can inspect all captured decision facts without opening lifecycle files.

## READY semantics

Canonical V4:

    authoritative_ready = true
    ready_source = CANONICAL_V4_READY
    canonical_ready = true

Multi-strategy:

    authoritative_ready = true
    ready_source = MULTI_STRATEGY_PAPER
    ready_owner_contract = MACRO_SCALP_V1 or CONTINUATION_V4
    canonical_ready = null
    canonical_ready_applicability = NOT_APPLICABLE_MULTI_STRATEGY_OWNER

## SOP 10% semantics

The readiness check is source-neutral:

    authoritative_ready_by_source_owner == true

Entry/chase, target >=10%, structural room, resistance, MTF validity, BTC/USDT.D and distribution checks remain causal and fail closed when evidence is unavailable.

## Target authority

Each target preserves exact kind/source/raw_price/price/return_pct/RR. target_authority is copied from kind. V1.1 never assumes TP2+ are research extensions globally.

## Historical policy

Existing MSP lifecycle signals without a prospective decision snapshot are not reconstructed. They fail closed with MSP_DECISION_SNAPSHOT_NOT_FOUND.

## Acceptance

    CANONICAL_BEHAVIOR_CHANGE = NO
    READY_MUTATION = NO
    STRATEGY_MUTATION = NO
    PROFILE_MUTATION = NO
    ENTRY_MUTATION = NO
    QUALIFICATION_MUTATION = NO
    TARGET_MUTATION = NO
    MSP_SIGNAL_AVAILABILITY_DEPENDS_ON_SOP = NO
    MSP_TELEGRAM_AVAILABILITY_DEPENDS_ON_SOP = NO
    P2_FROZEN_ARTIFACT_MUTATION = NO
    P2_OUTCOME_READ = NO
    LIVE_ORDER_MUTATION = NO
    BE_AUTHORITY_MUTATION = NO
    MSP_DECISION_USES_LIFECYCLE_SOURCE = NO
    DECISION_PACKET_OUTCOME_LEAKAGE = 0
    MISSING_SOURCE_VALUES_SYNTHESIZED = 0
    V4_AUTHORITATIVE_READY_NORMALIZATION = PASS
    MSP_AUTHORITATIVE_READY_NORMALIZATION = PASS
    TARGET_AUTHORITY_PARITY = PASS
    PACKET_IS_REPRODUCIBLE = PASS
    SYSTEMD_TIMER_ADDED = NO

See SOP_ANALYSIS_PACKET_V1_1_SOURCE_COVERAGE_AUDIT.md for the pre-change evidence.

## Change-control provenance

    RESEARCH_EVIDENCE = 329-signal source coverage audit + causal functional smokes
    HOLDOUT = N/A
    FORWARD_VALIDATION = prospective natural MSP decision snapshot after deploy
    REPLACED_RULE = V1 canonical-V4-only Decision Packet source resolution
    RETIRED_COMPONENTS = none
    ROLLBACK_TARGET = 7c1f24355426dbce94aadfde95c528a51e9d534a
