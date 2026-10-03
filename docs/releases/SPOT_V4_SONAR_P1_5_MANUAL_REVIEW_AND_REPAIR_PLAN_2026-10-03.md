# Spot V4 — SONAR P1.5 Manual Conversion Review & Repair Plan

Status: **FORWARD SAMPLE COMPLETE / MANUAL REVIEW COMPLETE / S2 DEPLOYED / S3 DEPLOYED COLLECTING / S4 NOT STARTED / NO TRADING AUTHORITY CHANGE**
Date: **2026-10-03**
Repository: `Shingiwoo/bottrade-spot`

## 1. Scope

This document freezes the completed P1.5 SONAR→BS forward review and defines the staged repair plan.

Canonical boundary remains:

```text
BS = determines what is tradeable and produces the complete immutable trade plan.
BE = determines how the approved plan is executed to the exchange.
```

SONAR remains evidence-only. This review does not promote SONAR into an Entry, READY, PAPER, Telegram, BE, or LIVE authority.

## 2. Source of truth

Implementation release:
`docs/releases/SPOT_V4_P1_5_SONAR_BS_CONVERSION_ATTRIBUTION_V1.md`

Implementation PR / deployment:

```text
PR #639
DEPLOY_SHA = 7006b2904e8ebe82b973f6b664f94ef5d1d66ceb
FINAL_STATUS = PASS_P1_5_RUNTIME_CUTOVER
```

Canonical runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P1_5_SONAR_BS_CONVERSION-7006b290-20261002T101600Z/deploy.receipt.txt
```

Runtime evidence directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_sonar_bs_conversion_attribution_v1/
```

## 3. Completed P1.5 forward cohort

Reviewed runtime summary:

```text
cohort_count                 = 60
cohort_max                   = 60
cohort_full                  = true
resolved_6h_count            = 60
review_sample_sufficient     = true
runtime verdict              = READY_FOR_MANUAL_CONVERSION_REVIEW

+4% within 6h                = 14 / 60 = 23.3333%
+8% within 6h                =  6 / 60 = 10.0000%

opportunity_seen_count       = 44
generation_seen_count        = 34
entryable_seen_count         = 20
qualified_seen_count         = 7
canonical_ready_seen_count   = 7
paper_admitted_seen_count    = 0
paper_suppressed_seen_count  = 6

opportunity_rebind_episodes  = 32
generation_rebind_episodes   = 15
```

Resolved attribution states:

```text
SONAR_ONLY                         = 16
OPPORTUNITY_NO_GENERATION         = 10
GENERATION_NOT_ENTRYABLE          = 14
ENTRYABLE_NOT_QUALIFIED           = 13
CANONICAL_READY_NO_PAPER_OBSERVED = 1
READY_PAPER_SUPPRESSED            = 6
PAPER_ADMITTED                    = 0
```

The cohort contains 60 episodes across 54 unique symbols.

## 4. Main finding

For the 14 rows that reached +4% within 6 hours:

```text
Unified Opportunity before +4 = 12 / 14
Generation before +4          =  5 / 14
Entryable before +4           =  4 / 14
Qualified before +4           =  2 / 14
Canonical READY before +4     =  2 / 14
PAPER admitted before +4      =  0 / 14
```

This is the key engineering finding:

```text
SONAR detection
    ↓
Unified Opportunity      = mostly present before the move
    ↓
Generation               = major conversion loss
    ↓
Entryable                = additional timing / policy loss
    ↓
Qualification            = additional reconciliation loss
    ↓
Canonical READY          = healthy after qualification in this sample
```

Therefore the dominant problem is not early detection. It is loss of continuity and timing between Opportunity, Generation, Entryability, and Qualification.

## 5. Winner forensic

Important +4 winners included:

| Symbol | First SONAR | Resolved state | MFE 6h | MAE 6h |
|---|---|---|---:|---:|
| BAT | BUILDING | OPPORTUNITY_NO_GENERATION | +8.384% | -5.726% |
| MAGIC | BUILDING | READY_PAPER_SUPPRESSED | +5.778% | -7.544% |
| SKY | BUILDING | ENTRYABLE_NOT_QUALIFIED | +4.453% | -5.776% |
| GALA | BUILDING | ENTRYABLE_NOT_QUALIFIED | +7.391% | -4.419% |
| NIGHT | IGNITION | ENTRYABLE_NOT_QUALIFIED | +14.035% | -0.373% |
| BAT | BUILDING | OPPORTUNITY_NO_GENERATION | +10.647% | -3.758% |
| APE | ARMED | ENTRYABLE_NOT_QUALIFIED | +18.703% | -0.062% |
| ENJ | ARMED | ENTRYABLE_NOT_QUALIFIED | +22.317% | -3.405% |
| BROCCOLI714 | EARLY_ARMED | OPPORTUNITY_NO_GENERATION | +4.717% | -0.436% |
| SPK | BUILDING | OPPORTUNITY_NO_GENERATION | +9.475% | -0.155% |
| WLD | BUILDING | READY_PAPER_SUPPRESSED | +5.839% | -3.772% |
| SPK | BUILDING | GENERATION_NOT_ENTRYABLE | +7.513% | -1.858% |
| TUT | BUILDING | OPPORTUNITY_NO_GENERATION | +4.323% | -0.659% |
| ZRO | ARMED | ENTRYABLE_NOT_QUALIFIED | +6.453% | -7.413% |

Six of the fourteen +4 winners had MAE >= -2%. This is outcome evidence only and must not be used as a causal entry gate.

## 6. SONAR state conclusion

First-state summary:

```text
ARMED       n=8   +4=3   +8=2   avg MFE +6.229%   avg MAE -5.980%
BUILDING    n=38  +4=9   +8=3   avg MFE +2.576%   avg MAE -6.598%
EARLY_ARMED n=12  +4=1   +8=0   avg MFE +1.619%   avg MAE -5.839%
IGNITION    n=2   +4=1   +8=1   avg MFE +7.685%   avg MAE -3.765%
```

Conclusion: SONAR state alone is not a safe entry rule. `ARMED => ENTRY` and `IGNITION => ENTRY` remain rejected.

Current implementation ranks `EARLY_ARMED` above `IGNITION`. For chronology-sensitive review, use first-state and per-state timestamps rather than assuming a conventional stage progression.

## 7. PAPER and qualification conclusion

Observed PAPER suppression reasons included:

```text
SONAR_DECISION_MISSING                = 6
FAST_STRENGTH_FIRST_SUPPRESSED        = 3
SONAR_ACTION_NOT_ENTRY                = 3
SONAR_NOT_ACTIONABLE                  = 3
FAST_CURRENT_LEADER_STRENGTH_MISSING  = 2
FAST_IMMEDIATE_FLOW_NOT_ACTIVE        = 2
FAST_RS_NOT_STRONG                    = 2
SONAR_DECISION_EVALUATION_STALE       = 2
```

Current evidence does not justify globally weakening PAPER admission. MAGIC and WLD are possible false negatives, but the same layer also rejected materially poor rows.

`ENTRYABLE_NOT_QUALIFIED` contains both winners and non-winners. Therefore the repair must not simply disable qualification reasons. It must preserve exact causal context and reconcile freshness correctly.

## 8. Final manual-review verdict

```text
SONAR DETECTION                  = KEEP
DIRECT SONAR → ENTRY             = REJECT
P1.5 SAMPLE                      = COMPLETE 60/60
PERSISTENT SONAR → OPPORTUNITY   = WORKING, HARDEN
OPPORTUNITY → GENERATION         = REPAIR PRIORITY #1
GENERATION → ENTRYABLE           = REVIEW TIMING / CAPTURE
ENTRYABLE → QUALIFICATION        = REPAIR PRIORITY #2
QUALIFIED → CANONICAL READY      = HEALTHY IN CURRENT SAMPLE
FAST PAPER ADMISSION             = KEEP FOR NOW
SONAR PROMOTION                  = NOT YET
SONAR RETIRE                     = NO
FINAL                            = KEEP DETECTOR + REPAIR CONVERSION
```

# Repair Plan

## S1 — Freeze P1.5 baseline

Status after this document:

```text
FORWARD_SAMPLE_COMPLETE
MANUAL_REVIEW_COMPLETE
REPAIR_PLAN_READY
```

Preserve exact identity fields for every episode: `episode_id`, `opportunity_id`, `generation_id`, first SONAR timestamp, entryable timestamp, qualification timestamp, READY signal ID, PAPER state, +4/+8 timestamps, MFE6H, and MAE6H.

Root-cause classes must distinguish missed opportunity creation, missed generation, late generation, entry-policy delay, qualification loss, PAPER suppression, identity rebind, true negatives, and unresolved rows.

## S2 — Persistent SONAR → Opportunity continuity

Primary evidence:

```text
12 / 14 winners had Unified Opportunity before +4
opportunity_rebind_episode_count = 32 / 60
```

Proposed bounded research contract:

```text
SONAR_EVIDENCE_LINEAGE_V1
sonar_episode_id
  → persistent_opportunity_lineage_id
  → current_opportunity_id
```

Opportunity IDs may rotate, but valid causal evidence should not disappear only because a new opportunity ID is minted.

Persist first BUILDING/ARMED/IGNITION timestamps, best observed state/score, anchor prices, RS snapshot, flow snapshot, structure snapshot, and lineage ID.

Safety invariant: persistent evidence enables fresh revalidation; it never creates automatic READY.

Initial positive fixtures: SPK, BAT, APE, NIGHT, ENJ, TUT. Negative controls are mandatory.

## S3 — Opportunity → Generation requalification

Primary evidence:

```text
12 winners had opportunity before +4
only 5 had generation before +4
```

Target:

```text
PERSISTENT OPPORTUNITY
    ↓
NEW CAUSAL EVIDENCE
    ↓
REQUALIFICATION
    ↓
GENERATION
```

FAST revalidation should use 15M structural authority, 5M execution refinement, and 1H context, while retaining RS, flow, room, anti-chase, and structural invalidation checks.

Distinguish:

```text
NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
SAME_GENERATION_REQUALIFIED
```

## S4 — Generation → Entryable timing

Measure:

```text
SONAR → generation latency
generation → entryable latency
entryable → +4 latency
move consumed at generation
move consumed at entryable
remaining capture room
```

Add research metric `MOVE_CONSUMED_PCT`. The goal is earlier valid conversion, not looser chasing. A late technically-valid setup must remain blocked if capture room is already consumed.

## S5 — Entryable → Qualification reconciliation

Current evidence:

```text
ENTRYABLE_NOT_QUALIFIED = 13
+4 winners inside it    = 6
```

Proposed bounded research contract:

```text
ENTRY_QUALIFICATION_SNAPSHOT_V1
```

At first valid entryability freeze the exact generation identity, trigger, trigger TF, structural state, entry/invalidation, BTC context, USDT.D context, RS15M/RS1H, flow, volume, room, move-consumed state, liquidity, timestamp, and freshness.

Qualification should evaluate:

```text
ENTRY SNAPSHOT
+
LATEST DETERIORATION CHECK
```

If no material deterioration exists, preserve the valid causal setup. If fresh invalidating evidence exists, reject it.

## S6 — Forward challenger

Do not directly promote S2-S5 into Canonical READY.

Create one bounded challenger:

```text
SONAR_PERSISTENT_CONVERSION_V2
decision authority = NONE
automatic promotion = FALSE
READY mutation = FALSE
PAPER mutation = FALSE
Telegram mutation = FALSE
BE mutation = FALSE
LIVE mutation = FALSE
```

Compare current vs challenger on opportunity continuity, generation conversion, entryable conversion, qualified conversion, READY conversion, +4/+8 capture, MFE, MAE, entry lead time, move consumed, remaining capture room, false positives, stop-first/direct-SL behavior, chase rate, owner conflicts, duplicate generations, and duplicate signals.

## Acceptance gates

Identity and causal integrity:

```text
identity_collision        = 0
future_leakage            = 0
symbol_only_join          = 0
stale_decision_misuse     = 0
cross_generation_leakage  = 0
```

Conversion baseline:

```text
opportunity before +4 = 12 / 14
generation before +4  =  5 / 14
entryable before +4   =  4 / 14
qualified before +4   =  2 / 14
```

The challenger must materially improve conversion before the move without materially worsening MAE, stop-first behavior, chase rate, owner conflicts, duplicates, or identity integrity.

Track the clean-move subset separately: `+4 within 6h AND MAE >= -2%`. Current cohort contains six such winners.

## Explicit non-actions

Until new forward evidence proves otherwise:

```text
SONAR threshold changes          = NO
ARMED / IGNITION direct entry    = NO
remove WAIT_RETEST               = NO
remove WAIT_RECLAIM              = NO
global RS relaxation             = NO
global flow relaxation           = NO
disable FAST Strength-First      = NO
risk model change                = NO
SL model change                  = NO
Canonical READY direct mutation  = NO
PAPER direct mutation            = NO
Telegram mutation                = NO
BE mutation                      = NO
LIVE mutation                    = NO
```

## Engineering order

```text
S1 freeze P1.5 review
  → S2 SONAR evidence lineage
  → S3 persistent opportunity / generation requalification
  → S4 entry timing / remaining capture
  → S5 entry snapshot / qualification reconciliation
  → S6 forward challenger
  → compare
  → promote / repair / retire
```

Each repair session must remain bounded and independently testable.

## S2 implementation closeout — 2026-10-03

S2 was implemented as `SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1`.

```text
PR                    = 683
DEPLOY_SHA            = 6b2d297e88954f9488bf8a8633c364e2a1f50cfd
focused regression    = 50 / 50 PASS
runtime hash parity   = 3 / 3 PASS
manual sidecar smoke  = PASS
activation watermark  = 2026-10-03T01:42:42.887100Z
initial lineage count = 0
verdict                = COLLECT_FORWARD_LINEAGE_EVIDENCE
```

The initial zero-row state is intentional: S2 is forward-only and performs no historical backfill.

S2 now preserves exact episode+symbol lineage across causal Opportunity/Generation rebinds and exposes SONAR/binding transitions. It does not create an Opportunity or Generation and has no trading authority.

Runtime ownership normalization is complete and verified as `root:root`; post-normalization runtime hash parity remains 3/3 PASS.

## Next implementation scope

Do not start S3 in the S2 repair session.

The next bounded repair session is S3: use genuine S2 lineage evidence to design Opportunity→Generation requalification. Before mutation, verify the post-watermark S2 cohort and confirm that the missed-generation pattern persists under the new lineage contract.

## Closeout

```text
P1.5 source implementation       = DONE
P1.5 exact-SHA runtime cutover   = DONE
P1.5 natural scheduler cycle     = DONE
P1.5 forward cohort              = COMPLETE 60/60
P1.5 manual conversion review    = COMPLETE
P1.5 repair plan                 = READY

Runtime mutation in this review  = NO
Strategy mutation                = NO
Entry mutation                   = NO
Qualification mutation           = NO
PAPER mutation                   = NO
Telegram mutation                = NO
BE mutation                      = NO
LIVE mutation                    = NO
```

Final engineering conclusion: **repair conversion first; do not weaken safety gates globally; do not make SONAR an entry authority.**

## Current staged status

```text
S1 P1.5 baseline freeze                  = DONE
S2 persistent SONAR evidence lineage     = DEPLOYED / COLLECTING
S2 ownership normalization               = PASS
S3 Opportunity -> Generation requal      = NOT STARTED
S4 Generation -> Entryable timing        = NOT STARTED
S5 Entryable -> Qualification snapshot   = NOT STARTED
S6 forward challenger                    = NOT STARTED
```


## S2 final runtime closeout verification

```text
ROOT_OWNERSHIP_NORMALIZATION      = PASS
POST_CHOWN_HASH_PARITY            = 3/3 PASS
NATURAL_UNIFIED_BS_CYCLE          = YES
UNIFIED_BS_TIMER                  = active / enabled
UNIFIED_BS_SERVICE_RESULT         = success
UNIFIED_BS_SERVICE_EXIT           = 0
FINAL_STATUS                      = PASS_S2_RUNTIME_CUTOVER_COMPLETE
S2_STATUS                         = DEPLOYED_COLLECTING
S3_STATUS                         = NOT_STARTED
```


## S2 R1 evidence-boundary correction

A forward review after S2 activation found one boundary defect before S3 was started.

```text
DYDX bridge first seen       = 2026-10-03T01:42:40.431283Z
S2 activation watermark      = 2026-10-03T01:42:42.887100Z
DYDX internal first detected = 2026-10-03T01:44:45.093781Z
```

S2 V1 excluded the episode because it only evaluated `bridge_first_seen_at`.

R1 now accepts post-activation causal internal first detection while preserving the original activation watermark and rejecting historical/future evidence.

```text
R1 PR                       = 690
R1 DEPLOY_SHA               = 2983638a004c7f0b9d5ad2574643d0a93e98cc2d
focused regression          = 53 / 53 PASS
runtime hash parity         = PASS
DYDX lineage registration   = PASS
current S2 lineage count    = 1
current opportunity bound   = 0
current generation bound    = 0
```

### S3 gate

S3 remains blocked for now.

The repaired S2 has only one genuine post-watermark lineage and that lineage has not yet produced an Opportunity or Generation binding.

Therefore there is not yet enough post-R1 evidence to evaluate the S3 hypothesis against the new lineage contract.

```text
S2 = DEPLOYED / COLLECTING
S3 = NOT STARTED
reason = INSUFFICIENT_POST_R1_LINEAGE_CONVERSION_EVIDENCE
```

This prevents using the historical P1.5 conversion gap as an excuse to bypass the newly repaired causal lineage boundary.

## S3 implementation start — 2026-10-03

S2 forward evidence reached sufficient breadth to start the research-only S3 bridge.

Implementation-start snapshot:

    S2 lineages                 = 35
    current Opportunity groups  = 17
    canonical Generation groups = 5
    Opportunity without Gen     = 12
    exact Phase-4 joins          = 17 / 17

S3 reuses the deployed SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1 instead of creating a second structural requalification owner.

The bounded contract is S2 persistent lineage → exact current opportunity_id + symbol → existing Phase-4 research lifecycle → forward challenger attribution.

Candidate classification is deduplicated at exact current Opportunity level so multiple SONAR episodes cannot create duplicate generation challengers.

S3 distinguishes NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY from SAME_GENERATION_REQUALIFIED.

DECISION_AUTHORITY=NONE and EXECUTION_EFFECT=NONE. It cannot create Generation or mutate Entry, Qualification, READY, PAPER, Telegram, BE, or LIVE.

See docs/releases/SPOT_V4_SONAR_S3_PERSISTENT_GENERATION_REQUALIFICATION_V1_2026-10-03.md.


## S3 runtime closeout — 2026-10-03

S3 has now crossed from source-complete to deployed forward collection.

```text
PR               = 706
DEPLOY_SHA       = c55b21a313cd0c6452cd9af098b0a689f817abc4
ACTIVATION       = 2026-10-03T04:37:00.237138Z
PREDEPLOY_TESTS  = 43 / 43 PASS
RUNTIME_PARITY   = 3 / 3 PASS
PARENT_SMOKE     = PASS
```

Activation baseline:

```text
S2 lineages                              = 35
current Opportunity groups               = 17
exact Phase-4 joins                       = 17 / 17
canonical Generation groups              = 6
Opportunity without canonical Generation = 11
new-generation challengers               = 0
WAIT_RETEST                               = 9
WAIT_REQUALIFICATION                      = 2
identity collisions                       = 0
```

No historical Phase-4 event was backfilled into the S3 event ledger. The
activation baseline emitted zero transition events as designed.

Natural post-deploy Unified-BS cycle validation was not yet observed within the
bounded session; the last timer trigger preceded the S3 activation boundary.
Manual parent-sidecar smoke passed.

Runtime mode normalization for the two newly created files remains root-only
hygiene and does not block S3 forward collection.

```text
S3 = DEPLOYED / COLLECTING
S4 = NOT STARTED
```

S4 must not start from the activation baseline alone. S3 must first collect
genuine post-activation transitions, especially
`NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY`,
`SAME_GENERATION_REQUALIFIED`, and canonical-generation comparison evidence.


## S3 final runtime verification

Root mode normalization and natural post-activation execution are complete.

```text
ROOT_MODE_NORMALIZATION     = PASS
POST_CHMOD_HASH_PARITY      = 3 / 3 PASS
NATURAL_POSTDEPLOY_CYCLE    = PASS
NATURAL_LAST_TRIGGER        = Sat 2026-10-03 06:45:07 CEST
NATURAL_S3_EVALUATED_AT     = 2026-10-03T04:46:27.745786Z
NATURAL_S3_AFTER_ACTIVATION = TRUE
S3_EVENTS_TOTAL             = 9
IDENTITY_COLLISIONS         = 0
NEW_GENERATION_CHALLENGERS  = 0
FINAL_STATUS                = PASS_S3_RUNTIME_CUTOVER_COMPLETE
```

S3 remains in forward collection. S4 is still blocked until S3 records enough
genuine post-activation generation-conversion evidence, especially at least one
`NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY` or equivalent canonical comparison
case.


## S4 activation — 2026-10-03

PR-G has satisfied the S3 activation dependency:

```text
genuine challenger evidence > 0 = PASS
canonical comparison available  = PASS
lineage / identity defect        = NONE
```

S4 is therefore activated as the research-only
`SPOT_V4_SONAR_GENERATION_ENTRY_TIMING_V1` observer.

It measures:

```text
SONAR -> generation latency
generation -> entryable latency
MOVE_CONSUMED_PCT at generation
MOVE_CONSUMED_PCT at entryable
remaining room to primary +4 objective
entryable -> +4 objective latency
```

The first materialization is baseline-only and cannot retroactively convert
pre-activation ENTRYABLE states into forward S4 evidence.

Current predeploy baseline:

```text
tracked generations        = 7
S3 challengers             = 3
canonical comparisons      = 4
identity failures          = 0
first-cycle forward events = 0
```

No new scheduler, market request, entry authority, READY/PAPER mutation, or
automatic promotion is introduced.

See
`docs/releases/SPOT_V4_PR_H_SONAR_S4_ACTIVATION_20261003.md`.
