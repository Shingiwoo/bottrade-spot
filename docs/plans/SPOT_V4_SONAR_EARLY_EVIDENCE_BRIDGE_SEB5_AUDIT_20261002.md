# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-5 MISMATCH AUDIT

Date: 2026-10-02
Status: **PASS_READ_ONLY_AUDIT / EXPLAINABILITY REPAIR REQUIRED BEFORE SEB-6**

## 1. Scope

SEB-5 audits the causal relationship between:

```text
Market Movers
↔ External Early Evidence
↔ Internal Micro / Sonar
↔ Unified Opportunity / Rotation
↔ Canonical READY
↔ PAPER admission / lifecycle
↔ Trade Decision Board
↔ Candidate Detail
```

This session is audit-only.

```text
CODE_MUTATION=NO
RUNTIME_MUTATION=NO
THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY_AUTHORITY_CHANGE=NO
PAPER_CHANGE=NO
TELEGRAM_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
```

Repository baseline:

```text
MAIN_SHA=a65aa655838610c18a01b9bb6e4ce56b4c98128f
SEB4_IMPLEMENTATION_SHA=f23259eccc3350cba7aadcafc2de83da1bd50a95
```

## 2. Frozen audit packet

Live state changed while the audit was in progress, especially MOVR. To avoid
mixing evidence from different scheduler cycles, a read-only packet was frozen:

```text
/mnt/spot/ext/tmp/seb5_mismatch_audit_20261002
FROZEN_AT=2026-10-01T18:07:30Z
```

Sources:

```text
opportunity.json
generation.json
qualification.json
ready_latest.json
ready_feed.json
paper_status.json
fast_admission_lifecycle.json
fast_ready_pending_decision.json
fast_strength.json
micro.json
attention.json
sonar_decision.json
sonar_fresh_registry.json
external_state.json
presentation_api_latest.json

mismatch_matrix.json
market_mover_mismatch_audit.json
market_mover_mismatch_audit_refined.json
admission_simulation.json
bridge_rebind_simulation.json
```

The relevant source clocks are intentionally different:

```text
Unified Opportunity = 2026-10-01T18:00:19.548982Z
Generation          = 2026-10-01T18:00:43.531519Z
Qualification       = 2026-10-01T18:00:55.548812Z
Canonical READY     = 2026-10-01T18:00:57.909130Z

Attention Sonar     = 2026-10-01T18:01:05.098413Z

PAPER               = 2026-10-01T18:06:45.763239Z
Presentation source = 2026-10-01T18:06:45.763239Z

Micro Sonar         = 2026-10-01T18:06:58.051909Z
FAST Strength       = 2026-10-01T18:06:58.790219Z
Sonar Decision      = 2026-10-01T18:07:08.897487Z

Packet frozen       = 2026-10-01T18:07:30Z
```

Therefore a current FAST-strength row can legitimately be newer than the latest
Unified Opportunity cycle. Such a symbol is classified as waiting for the next
Unified BS refresh, not automatically as a detection miss.

## 3. Primary architecture finding

The HEMI mismatch is not missing canonical plan geometry.

There are two distinct meanings of "READY" in the current system.

### 3.1 Canonical BS READY

Source:

```text
spot_v4_canonical_bs_plan_ready_v1/latest.json
ready_feed.json
```

This means the BS produced an immutable canonical plan.

The Early Evidence bridge mirrors this source as:

```text
current_plan_available
current_ready
current_bs_status
```

### 3.2 Presentation READY pending

Source:

```text
spot_v4_web.adapter.snapshot()
→ persisted PAPER signal files
→ active PAPER rows
→ position_state == READY
→ ready_pending_positions
```

This means the plan has passed the downstream PAPER consumer/admission layer
and remains economically/currently READY.

Therefore:

```text
Canonical READY
!=
PAPER-active READY
```

and:

```text
bridge.current_ready == true
does NOT imply
presentation.ready_pending_positions contains the symbol
```

This is an expected authority boundary.

The current mismatch is an explainability problem because Candidate Detail does
not yet receive the exact downstream PAPER admission/lifecycle reason.

## 4. HEMI forensic timeline

Symbol:

```text
HEMIUSDT
```

### 4.1 Detection existed

External CoinSonar V2 MICRO_ACCELERATION:

```text
10:35:09Z  price 0.00648  micro +1.7%
10:50:45Z  price 0.00656  micro +0.6%
11:01:15Z  price 0.00662  micro +0.8%
12:24:04Z  price 0.00655  micro +0.8%
```

Current Unified Opportunity identity:

```text
opportunity_id=UO-1b6370576ee86a534606
source_class=FRESH_ROTATION_ONLY
first_seen_at=2026-10-01T12:08:47.487789Z
fast_strength_first_seen_at=2026-10-01T12:08:48.383945Z
```

FAST Strength history additionally proves multiple internal episodes. The last
episode before the current canonical READY plan was:

```text
episode_id=FSI-b8ce8f26cd078a7a9b99
opened=2026-10-01T16:35:06.196750Z
closed=2026-10-01T16:36:00.742287Z
```

The last corresponding Sonar Entry Decision was:

```text
decision_id=SD-a918ca7df6f0ee0c8741
observed_at=2026-10-01T16:35:19.340587Z
action=WAIT_RECLAIM
```

This is not a detector miss.

### 4.2 Canonical plan exists

Current canonical identity:

```text
opportunity_id=UO-1b6370576ee86a534606
generation_id=UG-500ee0eb809315a5caf5
signal_id=BSP-728cb4772399f040d8f064c4
plan_hash=b4480690417178302ee1f8d7374a692245551c937f49a1b80f71ece49045a953

plan_status=CANONICAL_READY
canonical_ready=true
plan_complete=true
immutable=true

ready_at=2026-10-01T17:15:51.524471Z
```

Exact canonical geometry:

```text
Entry       = 0.00637
Invalid     = 0.00626
TP1         = 0.00663
TP2         = 0.00690
TP3         = 0.00718
Lane        = FAST
Side        = LONG
```

Thus the phrase used in SEB-4:

```text
READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

is safe from an authority perspective, but it is incomplete semantically.

The geometry is available at the canonical BS layer. What is unavailable at the
Candidate Detail action surface is a **PAPER-active current READY plan**.

### 4.3 PAPER correctly suppresses HEMI

Frozen PAPER evidence for the exact current signal:

```text
signal_id=BSP-728cb4772399f040d8f064c4
gate_admitted=false
admission_evaluated=false
fast_admission_lifecycle_state=HISTORICAL_GENERATION_INACTIVE
current_fast_strength_episode_id=null

reason:
SONAR_DECISION_MISSING
```

At packet time:

```text
current FAST Strength row for HEMI = NO
fresh Sonar decision for HEMI      = NO
pending-decision queue row         = NO
persisted PAPER signal file        = NO
```

The pending scheduler is not missing HEMI. Its contract requires a current
FAST-strength episode. HEMI did not have one at the frozen time.

Read-only exact admission simulation against the frozen packet:

```text
gate_admitted=false
decision_id=null
fast_strength_episode_id=null
reason_codes=[
  SONAR_DECISION_MISSING
]
```

### 4.4 Presentation behavior is therefore expected

At the same frozen state:

```text
Rotation row      = NO
READY pending row = NO
OPEN row          = NO
```

Rotation excludes the exact opportunity because it has reached Canonical READY.

READY pending is absent because PAPER never admitted/persisted the current
signal.

Therefore the correct current explanation is conceptually:

```text
CANONICAL READY
→ PAPER FAST ADMISSION SUPPRESSED
→ SONAR_DECISION_MISSING
→ no current FAST-strength episode
→ NOT PAPER-ACTIVE
→ ENTRY NOW = NO
```

### 4.5 HEMI classification

```text
Trading / current-entry classification:
VALID_REJECTION

Detection classification:
NOT DETECTION_MISS

BS plan classification:
CANONICAL_READY_VALID_PLAN

PAPER classification:
PAPER_FAST_ADMISSION_SUPPRESSED

Primary downstream reason:
SONAR_DECISION_MISSING

Presentation classification:
PRESENTATION_READY_PENDING_ABSENT_BY_CONSUMER_STATE

SEB-5 defect classification:
PRESENTATION_EXPLAINABILITY_HANDOFF_MISS
```

The last classification does not mean trading evidence was lost. It means
Candidate Detail cannot yet explain the downstream consumer reason precisely.

## 5. MOVR forensic timeline

Symbol:

```text
MOVRUSDT
```

MOVR is a different class from HEMI.

### 5.1 Current market state

Frozen Market Movers:

```text
1H  = -7.794% / loser rank #1
4H  = +11.178% / gainer rank #3
24H = +69.878% / gainer rank #1
```

This is mixed second-leg / pullback context, not a clean fresh continuation.

Current internal evidence:

```text
Micro              = BUILDING
Micro rank 1m      = 64
Micro volume ratio = 2.021x

Sonar              = BUILDING
Activity           = SECOND_LEG
Attention score    = 44
Extension          = HIGH_24H_EXTENSION
```

Current FAST-strength episode:

```text
episode_id=FSI-35e788ace70101215d8c
started_at=2026-10-01T17:59:59.794263Z
reason_codes=[
  MARKET_MOVER_TOP10_STRENGTH,
  SONAR_CURRENT_STRENGTH_ACTIVE
]
```

### 5.2 Current BS is not READY

Current Unified Opportunity:

```text
opportunity_id=UO-093540a3255ab1294951
source_class=MULTI_SOURCE
sources=PURE_BS + FAST_STRENGTH
```

Current qualification:

```text
qualification_status=WAIT_ENTRY_POLICY
reason=PHASE5_NOT_ENTRYABLE
```

Current plan:

```text
plan_status=WAIT_TARGET_EXIT_PLAN
canonical_ready=false
plan_complete=false
```

Fresh Sonar decision:

```text
decision_id=SD-27930e2bacbb32520ac0
decision_at=2026-10-01T18:03:11.416985Z
evaluated_at=2026-10-01T18:07:08.897487Z

action=WAIT_RECLAIM
actionable_entry_shadow=false
candidate_stage=POST_EXPANSION_RETEST
relative_strength=NEUTRAL
```

Reasons include:

```text
CHANGE24_EXTENSION_CONTEXT
CURRENT_RECLAIM_FAILURE
DEEP_PULLBACK_FROM_PRIOR_EXPANSION
FAILED_RECLAIM
WAIT_IS_ACTIONABLE_DECISION_NOT_ENTRY
```

Therefore current MOVR is a valid WAIT, not a detector miss.

### 5.3 Historical READY revalidation is safely suppressed

The frozen pending-decision queue contains MOVR, but it references an older
unconsumed READY plan:

```text
signal_id=BSP-538babd8a117516eb5fbfd5c
opportunity_id=UO-9def9dd2ad58bd2357f5
generation_id=UG-4ebb4e6786f5b5489fb5
ready_at=2026-09-29T16:04:19.481811Z

current FAST episode used for revalidation:
FSI-35e788ace70101215d8c
```

A read-only exact gate simulation with the fresh current decision returns:

```text
gate_admitted=false

reason_codes=[
  FAST_CURRENT_LEADER_STRENGTH_MISSING,
  FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION,
  FAST_RS_NOT_STRONG,
  FAST_STRENGTH_FIRST_SUPPRESSED,
  SONAR_ACTION_NOT_ENTRY,
  SONAR_NOT_ACTIONABLE,
  SONAR_STAGE_NOT_ENTRYABLE
]
```

So a historical immutable READY plan cannot be revived merely because MOVR has
new current strength.

The important stale-plan guard is explicitly active:

```text
FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION
```

### 5.4 Early Evidence identity change is causal, not symbol-only

During SEB-4 the retained MOVR evidence was joined to:

```text
UO-8308baa58f531fd128c2
```

At the SEB-5 packet the current opportunity is:

```text
UO-093540a3255ab1294951
```

A source-level read-only rebind simulation with the real SEB-4 prior bridge
state shows that every affected episode archives the old binding as:

```text
end_reason=CURRENT_OPPORTUNITY_IDENTITY_CHANGED_CAUSAL_REBIND
```

and only then exposes the new opportunity with:

```text
join_status=JOINED_CURRENT_OPPORTUNITY
join_relation=EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE
generation_binding_status=NO_ACTIVE_GENERATION
```

The old opportunity identity remains in `bs_binding_history`.

This passes the SEB-2 no-silent-symbol-rebind contract.

### 5.5 MOVR classification

```text
Trading / current-entry classification:
VALID_REJECTION

Detection classification:
NOT DETECTION_MISS

Current BS:
WAIT_ENTRY_POLICY / PHASE5_NOT_ENTRYABLE

Current Sonar:
WAIT_RECLAIM / NOT ACTIONABLE

Historical READY:
HISTORICAL_READY_REVALIDATION_SAFE_SUPPRESSION

Identity transition:
CAUSAL_REBIND_WITH_PRIOR_BINDING_ARCHIVED
```

## 6. Current Top-Mover mismatch audit

Using the frozen multi-window Top-10 Market Movers, there are 44 unique current
symbols across 1H/4H/24H gainers and losers.

Every one received an explicit audit classification.

```text
CURRENT_BS_WAIT_ENTRY_POLICY                         = 22
CURRENT_BS_WAIT_LANE_EVIDENCE                        = 4
VISIBLE_ROTATION                                     = 3
VISIBLE_OPEN_PAPER_POSITION                          = 1
WAIT_UNIFIED_OPPORTUNITY_REFRESH_AFTER_FAST_STRENGTH = 3
INTERNAL_SONAR_PRESENT_NO_CURRENT_UNIFIED_OPPORTUNITY= 2
MARKET_MOVER_ONLY_NO_CURRENT_BS_OPPORTUNITY          = 9

UNKNOWN                                              = 0
TOTAL                                                = 44
```

The three symbols classified as waiting for the next Unified Opportunity
refresh have current FAST-strength evidence that is newer than the frozen
Unified Opportunity source:

```text
JTOUSDT
MARSCOINUSDT
XPLUSDT
```

This is scheduler/source-clock skew, not sufficient evidence for a detector
miss.

MOVR in this current mover set is:

```text
CURRENT_BS_WAIT_ENTRY_POLICY
reason=PHASE5_NOT_ENTRYABLE
```

HEMI is not in the current frozen Top-10 union; HEMI is retained as the
historical/current-authority mismatch fixture.

## 7. Negative controls

### 7.1 COOKIE — active PAPER path works

```text
COOKIEUSDT
signal_id=BSP-94c1fd1171de9309ccb9a702
position_state=OPEN
presentation.open_positions=VISIBLE
```

This proves the presentation can expose exact actionable/current plan geometry
when the PAPER consumer owns an active economic position.

### 7.2 HUMA — Canonical READY may coexist with terminal PAPER state

```text
HUMAUSDT
current canonical plan_status=CANONICAL_READY
current canonical_ready=true

exact PAPER signal:
BSP-4a852ecb2a0b74a291c52150
position_state=CLOSED_PRE_TP1_FAILURE

presentation.ready_pending=NO
presentation.open=NO
```

This confirms again that Canonical READY is plan authority, while current
presentation actionability is consumer lifecycle authority.

## 8. Root-cause taxonomy

SEB-5 separates four different concepts that were previously easy to conflate.

### A. Detection

Did external/internal evidence observe the move?

```text
DETECTED
NOT_DETECTED
UNKNOWN
```

### B. Current BS qualification

```text
NO_CURRENT_OPPORTUNITY
WAIT_LANE_EVIDENCE
WAIT_ENTRY_POLICY
WAIT_TARGET_EXIT_PLAN
CANONICAL_READY
```

### C. PAPER consumer state

```text
NOT_ADMITTED
ADMISSION_SUPPRESSED
READY
OPEN
TERMINAL
```

### D. Presentation state

```text
ROTATION
EARLY_EVIDENCE_ATTENTION
READY_PENDING
OPEN
OBSERVATIONAL_ONLY
```

These states must remain separate.

The HEMI mismatch occurred because the SEB-4 detail surface had A+B but did not
have C, while actionability depends on C.

## 9. Actual SEB-5 defect

No trading-authority defect was found.

The remaining defect is explainability-only:

```text
PRESENTATION_EXPLAINABILITY_HANDOFF_MISS
```

Candidate Detail currently receives:

```text
canonical current_bs_status
canonical current_plan_available
canonical current_ready
```

but not the exact downstream consumer state:

```text
PAPER signal present?
PAPER admitted?
PAPER position_state?
PAPER admission rejection reasons?
FAST admission lifecycle state?
current FAST-strength episode?
pending-decision state?
```

Therefore a canonical READY mirror that was rejected by PAPER can only be
reported generically.

HEMI proves this is insufficient:

```text
actual:
CANONICAL READY
+ exact geometry exists
+ PAPER suppressed
+ SONAR_DECISION_MISSING
+ no current FAST-strength episode

current SEB-4 generic message:
READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

The message is safe but does not explain the real downstream reason.

## 10. Required repair before SEB-6

Create a bounded explanation-only repair:

```text
SEB-5R — Consumer-State Mismatch Explanation Bridge
```

Required behavior:

```text
exact identity join only:
signal_id
+ opportunity_id
+ generation_id
+ symbol

surface read-only consumer facts:
paper_signal_present
paper_admission_state
paper_position_state
paper_rejection_reasons
fast_admission_lifecycle_state
current_fast_strength_episode_id
pending_decision_state
consumer_actionability_state
```

Expected HEMI explanation after SEB-5R:

```text
Canonical BS = READY
Canonical Plan Geometry = AVAILABLE
PAPER Admission = SUPPRESSED
PAPER Reason = SONAR_DECISION_MISSING
Current FAST Episode = NONE
Entry Now = NO
Next = wait for a new causal/current qualification path; do not reuse stale READY
```

Expected HUMA explanation:

```text
Canonical BS = READY
PAPER Position = CLOSED_PRE_TP1_FAILURE
Entry Now = NO
Reason = PAPER TERMINAL
```

The repair must remain:

```text
decision_authority=NONE
execution_effect=NONE

no entry synthesis
no target synthesis
no READY mutation
no PAPER mutation
no Telegram mutation
no BE mutation
no LIVE order change
```

Do not add the full rejected backlog to the root payload. Consumer detail should
remain bounded and per-symbol / lazy where practical.

## 11. Audit validation

Frozen-packet assertions were rerun after the simulations were persisted:

```text
SEB5_AUDIT_ASSERTIONS=PASS

verified:
HEMI_READY_GEOMETRY
HEMI_PAPER_SUPPRESSION
MOVR_WAIT
MOVR_STALE_REARM_GUARD
MOVR_CAUSAL_REBIND
TOP_MOVER_CLASSIFICATION
COOKIE_CONTROL
```

All checks are read-only and use the same frozen packet.

## 12. Binance API check

Current official Binance Spot API documentation was checked during SEB-5.

No Binance endpoint, request-weight, signing, order, or market-data behavior is
implicated by this mismatch.

The fault domain is internal read-model authority and presentation
explainability.

## 13. Verdict

```text
SEB5_FINAL_STATUS=PASS_READ_ONLY_AUDIT_REPAIR_REQUIRED

HEMI_DETECTION_MISS=NO
HEMI_CANONICAL_PLAN_MISSING=NO
HEMI_PAPER_ADMITTED=NO
HEMI_PAPER_SUPPRESSION=SONAR_DECISION_MISSING
HEMI_PRESENTATION_EXPLAINABILITY_COMPLETE=NO

MOVR_DETECTION_MISS=NO
MOVR_CURRENT_BS=WAIT_ENTRY_POLICY
MOVR_CURRENT_BLOCKER=PHASE5_NOT_ENTRYABLE
MOVR_SONAR_ACTION=WAIT_RECLAIM
MOVR_HISTORICAL_READY_REARM=BLOCKED
MOVR_IDENTITY_REBIND=PASS_CAUSAL_WITH_HISTORY

TOP_MOVER_UNIQUE=44
TOP_MOVER_UNKNOWN_REASON=0

TRADING_AUTHORITY_DEFECT=NO
PRESENTATION_EXPLAINABILITY_GAP=YES

RUNTIME_MUTATION=NO
```

Do not advance directly to SEB-6.

Next exact task:

```text
SEB-5R — Consumer-State Mismatch Explanation Bridge
```
