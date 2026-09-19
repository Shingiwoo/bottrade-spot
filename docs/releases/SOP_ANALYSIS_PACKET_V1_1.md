# SOP Analysis Packet V1.1

Status: **DEPLOYED / PASS — READ-ONLY SOURCE COVERAGE EXTENSION**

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

## Deployment closeout — 2026-09-19

Implementation PR: #137
Implementation merge SHA: 1564d35979abc2191f099f9c9a2a8ead5f7d16f0

    Canonical Governance = PASS
    Documentation Sync   = PASS

Exact merged source was deployed without service restart.

Runtime Git blobs:

    multi_strategy_paper.py          = 10bc1f39c5efae9a639cc1bf0c960ddfd169efd7
    multi_strategy producer          = 63ae52b169788d88933537fa32f94286ece7792c
    SOP exporter                     = d4d460bd9632002275662b798e67150b4ae28f5d
    RUNTIME_GIT_PARITY               = PASS

Runtime source SHA256:

    core     = 445969babc2c55f4b433016fe56e29b4c79ddc913029cc78b687d6ee90f813dd
    producer = 06458ecd0454e594026c64fa6c3bdffd75e79966a6ce7ae4f1164095615e87dc
    exporter = bc6bc44f2878eff7a28622d2998fb9eadbe375b30d8f660acde03fe3d6bbba2e

Post-deploy natural cycle loaded the new decision snapshot model with error_count=0 and decision_snapshot_error_count=0. That cycle created no new MSP signal, so the prospective decision directory had N=0 at closeout. This is recorded as NO_NEW_MSP_SIGNAL_YET_NON_BLOCKING; no historical signal was backfilled.

Post-deploy exact-runtime functional validation:

    V4_BACKWARD_COMPATIBILITY = PASS
    MSP_DECISION_SNAPSHOT_ONLY = PASS
    MSP_LIFECYCLE_SOURCE_READ  = FALSE
    MSP_UPDATE_SEPARATION      = PASS
    TARGET_AUTHORITY_PARITY    = PASS
    AUTHORITATIVE_READY_NORMALIZATION = PASS
    DECISION_PACKET_OUTCOME_LEAKAGE = 0

Legacy MINA MSP-929f5127e3770e2e3999e938 predates V1.1 and correctly fails closed with MSP_DECISION_SNAPSHOT_NOT_FOUND. The next newly created MSP signal will have its immutable decision snapshot written automatically before lifecycle settlement.

P2 protected checksums remained byte-identical and no P2 outcome was read.

    P2_FROZEN_ARTIFACT_MUTATION = NO
    P2_OUTCOME_READ              = NO

Runtime receipt:

    /home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_packet_v1_1/deployment_receipt.json
    /home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_packet_v1_1/latest.txt

Final status:

    PASS_SOP_ANALYSIS_PACKET_V1_1_DEPLOYED

## Natural forward verification update

11 naturally-created MSP decision snapshots were later observed and all 11 produced valid Decision Packets with exact entry/invalidation/target price/kind/source parity. Ten were MACRO_SCALP_V1 and one was CONTINUATION_V4. No lifecycle/outcome/P2 source was read by Decision Packet. See `SOP_ANALYSIS_PACKET_V1_1_FORWARD_EVIDENCE.md`.

Final runtime status is `PASS_SOP_ANALYSIS_PACKET_V1_1_DEPLOYED_FORWARD_VERIFIED`.
