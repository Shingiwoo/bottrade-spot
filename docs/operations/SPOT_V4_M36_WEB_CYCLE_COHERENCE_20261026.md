# Spot V4 M36 — Web Cycle Coherence

Date: 2026-10-26

Status: PASS_M36_PRESENTATION_CYCLE_COHERENCE_DEPLOYED

## Problem

Unified BS writes its modules sequentially. During a long cycle, upstream state can become current before downstream qualification/READY has caught up. All individual files can still be valid JSON, so schema validation alone is insufficient to prove that one Web response represents one completed canonical cycle.

Observed pre-repair example:

    M08/M10/M14 -> newer cycle
    M19/M21     -> previous cycle

The safe behavior is to display the last completed snapshot rather than construct a mixed read model.

## Coherence contract

The Web read model uses the existing S8 canonical root resolver.

Discovery boundary:

    PURE_DISCOVERY
    FRESH_ROTATION
    FAST_STRENGTH
        -> M08

Downstream completion boundary:

    M08
      -> M10
      -> M14
      -> M18
      -> M19
      -> M21

A new Web snapshot can be committed only if:
- M08 is not older than the newest discovery-side timestamp; and
- M10, M14, M18, M19 and M21 are each not older than M08.

If not:
- a warm Web process serves LAST_COMPLETED_CANONICAL with UI UPDATING;
- a cold process fails closed with CANONICAL_CYCLE_IN_PROGRESS.

This does not create a new writer, transaction owner, READY owner, service or timer.

## Implementation

PR #1690

Merge:
5fd40ed93f7b0b7ec0f840504972742319c02e4d

Web release:
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m36-coherence-5fd40ed9-20261026

## Verification

- Direct production-Web-runtime harness: PASS.
- Upstream-ahead-M08 case: PASS.
- M19/M21-behind-M08 case: PASS.
- Cold partial snapshot: fail closed.
- Focused M37/Primary-4/S11 regressions: 23 PASS.
- Post-deploy health: returns to FRESH after completed producer boundary.
- No Unified BS restart.

## Cadence diagnosis

The coherence repair prevents operator-visible mixed cycles, but does not shorten the producer.

The intermittent slow path was isolated to discovery refresh:

- Pure Discovery freshness window: 12m.
- Fresh Rotation freshness window: 12m.
- They are invoked serially before M08.
- Audited slow cycle: 6m15.612s.
- Following cycle with fresh discovery sources: 2m12.360s.

A future cadence session may test safe overlap/staggering only after public-market weight and UDS-broker acceptance. No speculative parallelization was made here.

## Follow-up ordering

1. M36 scanner cadence optimization / request-weight acceptance.
2. M11 signed current-stage coverage.
3. M10 1W structural coverage.
4. Conditional closed-1m micro-trigger for FAST near-entry candidates.

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_web_cycle_coherence_session_20261026.json

Receipt SHA256:
36c9f86ff94f3fe840ea2df01b233418b440e3c8a3a27455d1fb4ae69cb7fc85


### Natural partial-cycle acceptance

After deployment, a real Unified BS cycle advanced M08 while downstream modules had not yet caught up. The Web response was verified as:

    ui_status = UPDATING
    presentation_snapshot_mode = LAST_COMPLETED_CANONICAL
    canonical_update_in_progress = true
    update_reason = CANONICAL_CYCLE_IN_PROGRESS:M10,M14,M18,M19,M21

Therefore the pre-repair mixed-cycle behavior is no longer presented to the operator; the prior completed canonical snapshot is held until the downstream boundary catches up.

Acceptance receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_web_cycle_coherence_natural_acceptance_20261026.json

Acceptance receipt SHA256:
810f374fe15dbc976133eed26583b219b2b6e468d24d8abbde651b1b92ed6150
