> **REVISION NOTE — 28 Sep 2026 after PR #474/#475**
>
> This handoff was originally written before FAST Strength Ingress reached canonical production-PAPER. PR #474 and #475 have since completed and hardened that path. The audit evidence below is preserved, but the implementation scope is now revised:
>
> - **COMPLETED / FROZEN:** FAST_STRENGTH ingress, current-leader -> Unified Opportunity bridge, bounded confirmation paths, FAST fresh zero-touch resistance authority, canonical FAST PAPER path.
> - **STILL ACTIVE:** R1 causal Forward Tracker V2, R2 UI metric semantics, R3 lane-aware INVALID repair, R4 Major-Mover context enrichment, R5 causal replay + negative controls, R6 clean forward cohort.
> - **R7 SUPERSEDED:** do **not** create a second/duplicate PAPER fastpath. Use the existing FAST_STRENGTH canonical PAPER path for forward evaluation; Sonar Entry Decision remains research/shadow unless separately promoted by evidence.
> - Preserve anti-chase, mature resistance, MEDIUM, SWING, BE and LIVE authority.
>
> **Rebase baseline:** `main @ f70c71ce638bd177f4ea701bc957c4d04cf37f11`.

# Spot V4 — Micro Sonar / Market-Mover Forward Audit & Repair Handoff

**Status:** READY_FOR_IMPLEMENTATION  
**Date:** 2026-09-28  
**Repository:** `Shingiwoo/bottrade-spot`  
**Audit base:** `origin/main = 0d14410f8aa2d5d28671af18a7498cebe053be2c`  
**Runtime:** `/home/coin_screener_v4_0_0_rc1_1`  
**VPS access:** SentinelX only  
**Decision authority:** no new authority granted by this document  
**LIVE order authority:** unchanged / blocked  
**Purpose:** canonical engineering handoff for the next chat/session. Read this file before changing Micro Sonar, Market Mover fusion, Sonar Fast Qualification, Major-Mover precursor, forward validation, UI metrics, or production-paper fastpath.

---

## 0. Mandatory bootstrap for the next session

Before editing code:

1. Read the latest Library `SOP-ANALISIS-CRYPTO-v2.1.md`.
2. Use SentinelX for all VPS/runtime inspection.
3. Fetch current GitHub `main`; do not use a stale worktree as source of truth.
4. Record current `origin/main` SHA, runtime hashes, artifact timestamps, scheduler owner, and safety flags.
5. Create a fresh isolated branch/worktree from current `origin/main`.
6. Do not modify LIVE order authority.
7. Do not silently replace Canonical READY ownership.
8. Preserve old forward artifacts; repair by versioned cutover, never by rewriting history.

Canonical direction:

```text
detect early != automatic buy

PRE_HYPER / HYPER_ARMED
-> attention / qualification
-> Technical / SMC
-> RS
-> immediate flow
-> entry quality / anti-chase
-> final entry authority
```

The Major-Mover detector is additive and multi-family. One evidence family alone must not create `HYPER_ARMED`.

---

# 1. Audit verdict

```text
MICRO 1M/5M DETECTION       = PASS
MARKET MOVER FUSION         = PASS
LEADER MEMORY               = PASS
ACTIVE PULSE / DECAY        = PASS
FRESH / REACCEL / 2ND LEG   = PASS AS DETECTION LAYERS
ROOM SEMANTICS              = PASS

LEGACY PULSE FORWARD V1     = KEEP FOR FORENSICS, NOT PERFORMANCE
DECISION FORWARD VALIDATOR  = CURRENT REVIEW BASIS
FAST QUALIFICATION          = REPAIR REQUIRED
INVALID SEMANTICS           = TOO AGGRESSIVE
MAJOR-MOVER CONTEXT         = PARTIAL / PARITY AUDIT REQUIRED
FASTPATH PAPER              = NOT ACTIVE
LIVE ORDER                  = UNCHANGED / BLOCKED
```

Main conclusion:

```text
the bottleneck has moved
from "coin is not detected"
to "coin is detected but ENTRY / WAIT / INVALID is not precise enough"
```

Do not start by widening thresholds.

---

# 2. What is already implemented and should be preserved

## 2.1 Micro Sonar 1M / 5M

The live observer is working. Audit snapshot around 2026-09-28 15:34–15:37 WIB:

```text
Micro universe    ~370 symbols/cycle
NORMAL            188
MICRO_WATCH       142
BUILDING           32
EARLY_ARMED         8
```

Examples seen live:

```text
QUICK   EARLY_ARMED  rank1m #5
CELR    EARLY_ARMED  rank1m #8
MOVR    EARLY_ARMED  large positive rank acceleration
HBAR    BUILDING     rank1m #1
ALGO    BUILDING     rank1m #2
BABY    BUILDING     rank1m #27 with positive rank acceleration
```

Relevant implementation lineage includes:

```text
aead5bfd184cd5e8171897c9a38fee2717b0d2f5  lightweight Micro Sonar 1m observer
994abf0419d26959135771616f858107d65877b7  60s scheduler contract
47e4c053a2a60beee2951d4e6df2be3f2f2e78e6  active pulse decay + Micro fusion
4aa2f5c450806625ac04af1208bdf33130c2d60a  admit Micro-only candidates
71b9782e3d23d89769f775e355e1286405b576cb  bounded fast qualification
```

## 2.2 Source-agnostic Market Mover fusion

Relevant commit:

```text
2e626bae6dbcdb7d2226cf2bed7cb4134c0e8501
feat(research): add Market Mover memory and source-agnostic Sonar fusion
```

Pure-BS opportunities can now receive Market Mover telemetry independently of Fresh admission.

## 2.3 Active pulse / decay

Current Sonar carries:

```text
lifetime_pulse
active_pulse_15m
active_pulse_60m
decay_flags
activity_state
```

Do not revert Live ranking/attention semantics to lifetime xN alone.

## 2.4 FRESH / REACCEL / SECOND_LEG detection lanes

Current overall 180-minute forward evidence:

```text
FRESH
resolved  = 3362
+3%       = 10.797%
+5%       =  4.521%
+8%       =  1.695%
+10%      =  1.220%
avg MFE   = +1.506%
avg MAE   = -1.476%

REACCEL
resolved  = 448
+3%       = 32.143%
+5%       = 17.634%
+8%       =  9.598%
+10%      =  7.366%
avg MFE   = +3.407%
avg MAE   = -2.858%

SECOND_LEG
resolved  = 470
+3%       = 25.745%
+5%       = 14.894%
+8%       =  7.660%
+10%      =  6.170%
avg MFE   = +2.930%
avg MAE   = -2.341%
```

Interpretation: REACCEL / SECOND_LEG contain richer future movement than generic FRESH. These are detector-cohort diagnostics, not trade-entry win rates.

## 2.5 Room semantics

Current Fast Qualification uses:

```text
FINITE_ROOM_BELOW_TARGET_OBSERVATIONAL_ONLY
```

This is correct. Do not restore:

```text
nearest resistance room <= 4% -> automatic hard block
```

TP1 minimum distance and nearest-resistance context are separate concepts.

---

# 3. `Forward Samples = 9238` is not a clean performance sample

The UI reads `summary.forward.registrations` from:

```text
research/spot_v4_unified_attention_sonar_v1/forward_latest.json
```

At audit start:

```text
Forward Samples = 9238
```

During the same audit it advanced to 9280 because it is a continuing pulse-registration ledger.

At the 9238 snapshot:

```text
pulse registrations   = 9238
unique opportunities  = 1161
unique symbols        = 400

MICRO_SONAR            = 5525
PURE_BS                = 2516
FRESH_ROTATION         = 1197
```

One symbol/opportunity can contribute many pulse rows; examples included GLMR ~80, QNT ~75, TOWNS ~71, HUMA ~70 and AUDIO ~70.

Therefore:

```text
Forward Samples != independent trade samples
Forward Samples != independent opportunities
Forward Samples != clean forward decision cohort
```

Required UI semantics:

```text
Forward Samples -> Pulse Registrations
```

and add separate counters:

```text
Pulse Registrations
Unique Opportunities
Decision Samples
Resolved 180m
Current Calibration Actionable
Sample Gate
```

---

# 4. Legacy forward tracker contamination

## 4.1 Stale PURE_BS anchor provenance

The pulse event currently inherits `current_price` from Unified Opportunity provenance. For PURE_BS-only opportunities this can be an old discovery/provenance price rather than the market price at pulse time.

Audit of 57 current PURE_BS-only opportunities vs current Micro price:

```text
median price difference       = 4.705%
mean absolute difference      = 12.576%

abs difference >= 1%          = 89.47%
abs difference >= 3%          = 73.68%
abs difference >= 5%          = 50.88%
abs difference >= 10%         = 40.35%
abs difference >= 20%         = 19.30%
```

Examples:

```text
QNT   provenance 98.53     current Micro ~259.82   difference +163.7%
RARE  provenance 0.01315   current Micro ~0.01921  difference +46.1%
SAGA  provenance 0.03730   current Micro ~0.02714  difference -27.2%
```

This explains impossible-looking pulse-level PURE_BS hit rates. Those figures are not valid performance evidence.

## 4.2 Pre-pulse market price usage

At the 9280 audit snapshot:

```text
market_price_observed_at < pulse_at
= 42 registrations
= 0.453%
```

Example pattern:

```text
pulse_at                 = 08:40:44 UTC
market_price_observed_at = 08:33:23 UTC
```

A new pulse must not be forward-evaluated with an older market price as if it were post-pulse.

Required behavior:

```text
if market_price_observed_at < pulse_at:
    status = WAIT_SOURCE_CURRENT
    do not update MFE/MAE
    do not set +3/+5/+8/+10
    do not capture milestone
```

Do not delete the old ledger. Keep it as legacy forensic evidence.

---

# 5. R1 — Forward Tracker V2 repair contract

Create a versioned clean tracker, suggested identity:

```text
SPOT_V4_UNIFIED_ATTENTION_SONAR_FORWARD_V2
```

The anchor must be a point-in-time market price observed at or immediately after the meaningful pulse.

Priority sources, only when timestamp-valid:

```text
1. MICRO_SONAR current price
2. Fresh Rotation Market Mover current rank-index price
3. another explicitly timestamped current price source
```

Do not use stale discovery provenance as the V2 pulse anchor.

Persist:

```text
pulse_id
opportunity_id
symbol
pulse_at
anchor_price
anchor_price_observed_at
anchor_price_source
anchor_source_age_sec
source_valid_at_registration
```

If no current source exists:

```text
WAIT_SOURCE_CURRENT
```

V2 must have an activation watermark:

```text
activation_at
activation_git_sha
HISTORICAL_BACKFILL=false
```

Required aggregate keys:

```text
pulse_registrations
unique_opportunities
unique_symbols
unique_decision_ids
resolved_15m
resolved_30m
resolved_60m
resolved_180m
```

Tests must prove:

```text
stale PURE_BS provenance cannot become V2 anchor
pre-pulse market price cannot update outcome
no retroactive V2 registration before activation
same pulse cannot duplicate
milestones use only post-pulse observations
```

---

# 6. Use decision-level forward validation for qualification review

Current cleaner engineering evaluation:

```text
SPOT_V4_SONAR_FORWARD_VALIDATION_V1
schema 1.2.0
```

Audit snapshot:

```text
registered decision episodes = 4615
resolved 180m                = 4280
actionable resolved          = 109
hard-control resolved        = 859
```

Current calibration:

```text
ACTIONABLE_CALIBRATION_V1_2026-09-27
```

At audit time:

```text
current-calibration actionable resolved = 58
minimum actionable resolved gate        = 100
SAMPLE_GATE                              = WAIT_SAMPLE
AUTOMATIC_PROMOTION                      = NO
```

Do not lower the gate just to promote sooner.

---

# 7. Fast Qualification is now the main bottleneck

Current-calibration actionable results are weak.

```text
FRESH BREAKOUT_CONFIRMATION
n   = 35
+3% = 2.86%
+5% = 2.86%

FRESH DIRECT_ENTRY
n   = 6
+3% = 16.67%
+5% = 16.67%

combined FRESH actionable
n   = 41
+3% = 4.88%
+5% = 4.88%

SECOND_LEG DIRECT_ENTRY
n   = 17
+3% = 11.76%
+5% = 0%
+8% = 0%
+10%= 0%

REACCEL actionable direct entry
n   = 0
```

Yet REACCEL and SECOND_LEG detector cohorts are materially stronger. The detector is finding useful movement, while the entry classifier is not selecting it well.

---

# 8. `INVALID` semantics are too aggressive

For the current calibration:

```text
INVALID resolved = 675
INVALID -> later +5%  = 72
INVALID -> later +10% = 30
```

All 72 false-INVALID +5% cases contained:

```text
STRUCTURE_RS_FLOW_FAILURE
```

Important examples:

```text
QI   REACCEL      anchor 0.002889  MFE +30.91%  +5% ~60m
ONE  FRESH        anchor 0.002214  MFE +30.71%  +5% ~145m
GLMR FRESH/2ND    anchors ~0.00717 MFE ~+21–22%
RARE SECOND_LEG   anchor 0.01911   MFE +21.04%  +5% ~27.8m
QI   SECOND_LEG   anchor 0.00316   MFE +19.68%  +5% ~2m
ONE  SECOND_LEG   anchor 0.002572  MFE +14.42%  +5% ~5.1m
RARE REACCEL      anchor 0.02036   MFE +13.61%  +5% almost immediate
QNT  FRESH        anchor 254       MFE +13.26%  +5% ~53m
QNT  REACCEL      anchor 173.57    MFE +11.60%  +5% ~41m
```

These are exactly the classes the early detector is intended to preserve for requalification.

---

# 9. Root cause in current Fast Qualification

Current logic effectively derives:

```text
severe_failure =
    drawdown_from_recent_high <= -8%
    OR
    (
      1H structure fail
      AND 15M structure fail
      AND RS weak
      AND immediate flow fail
    )

severe_failure -> INVALID -> STRUCTURE_RS_FLOW_FAILURE
```

This mixes two different meanings:

```text
A. deep pullback from an old expansion high
B. current multi-factor structure / RS / flow failure
```

That is too coarse for REACCEL and SECOND_LEG.

Valid mover path can be:

```text
first expansion
-> -8% to -15% pullback
-> base / reclaim
-> reacceleration
-> second leg +10% / +20%
```

Therefore:

```text
drawdown <= -8% from old high != automatic terminal INVALID
```

especially for REACCEL, SECOND_LEG, POST_EXPANSION_RETEST and REACCUMULATION.

---

# 10. R3 — Lane-aware qualification repair

Split current severe failure into explicit fields/reasons:

```text
DEEP_PULLBACK_FROM_PRIOR_EXPANSION
CURRENT_STRUCTURE_FAILURE
CURRENT_RS_FAILURE
CURRENT_FLOW_FAILURE
CURRENT_RECLAIM_FAILURE
STRUCTURAL_INVALIDATION_BROKEN
```

FRESH may remain relatively strict.

For REACCEL, deep pullback alone should normally route toward one of:

```text
REACCEL_WATCH
WAIT_RECLAIM
WAIT_RETEST
```

For SECOND_LEG, old-high drawdown is context. More important inputs are:

```text
new local base
new reclaim / BOS
15M acceptance
5M execution
RS slope
immediate flow
current structural invalidation
```

Semantic direction for terminal invalidation:

```text
terminal_invalid =
    structural_invalidation_broken
    OR (
      current_structure_failed
      AND current_rs_failed
      AND current_flow_failed
      AND current_reclaim_failed
    )
```

Do not copy that expression blindly. Validate with positive and negative fixtures first.

---

# 11. Fixtures and negative controls

Positive forensic fixtures:

```text
QI
ONE
RARE
QNT
GLMR
```

Existing architecture fixtures:

```text
LSK
ONE
QNT
```

Prior late/miss fixtures still useful:

```text
RESOLV
BABY
IO
TNSR
2Z
RARE
```

Negative controls are mandatory:

```text
Micro BUILDING / ARMED but no continuation
Top-10 1H entry followed by immediate rejection
high RVOL but weak RS / failed reclaim
deep pullback that never recovered
```

Do not tune only against successful movers.

---

# 12. Major-Mover precursor context remains incomplete

Major-Mover Early Detector deploy record:

```text
PR #441
deploy SHA = f4585979a2f6ee8ffa74b39c4344f9f7d87a65d7
31/31 targeted tests PASS
file parity PASS
service restart NO
decision authority NONE
normal +10/+20/+30 path preserved
```

Current runtime rows still frequently show:

```text
base        = UNAVAILABLE
derivatives = UNAVAILABLE
trigger     = UNAVAILABLE
room        = UNAVAILABLE
catalyst    = UNAVAILABLE
```

Examples at audit time:

```text
LSK   IMMEDIATE_FLOW + VELOCITY
ONE   IMMEDIATE_FLOW
QNT   VELOCITY
RARE  IMMEDIATE_FLOW + VELOCITY
QI    IMMEDIATE_FLOW
```

Current Git main has moved beyond PR #441. Relevant later change:

```text
PR #469
cover non-unified market movers with resilience
```

Audit base current main:

```text
0d14410f8aa2d5d28671af18a7498cebe053be2c
Merge PR #472: separate UI health from admission filtering
```

R4 must begin with current-main -> runtime parity verification. Do not assume later main commits are deployed.

Where genuinely available, Major-Mover context should consume:

```text
base / reaccumulation
trigger proximity
room
OI reservoir
funding / positioning
immediate flow
catalyst
```

Missing optional values remain `UNAVAILABLE`; never synthesize them and never make them a hard requirement for ordinary Spot candidates.

---

# 13. Threshold shadow: do not promote directly

Examples:

```text
EMA10 / Change10
matured 217
+3 64
+5 42
+8 23

EMA15 / Change15
matured 342
+3 108
+5 70
+8 43
noise proxy 234
chase proxy 196
```

EMA distance is the larger lever, but wider thresholds also increase noise/chase exposure.

Do not solve the system by only changing 10 -> 15.

Correct sequence:

```text
detect regardless
-> classify stage
-> qualify lane-aware
-> use EMA/Change24 as extension context
-> decide ENTRY / WAIT / CHASE / INVALID
```

---

# 14. Production-paper fastpath is not active yet

Current entry decision artifact reports:

```text
paper_mutation      = false
ready_mutation      = false
automatic_promotion = false
shadow_only         = true
```

Current chain:

```text
Micro Sonar
-> Unified Sonar
-> Major-Mover precursor
-> Fast Qualification
-> Entry Decision
-> Forward Validation
```

Not yet:

```text
-> MICRO_SONAR_FASTPATH_PAPER_V1
```

Do not activate parallel production-paper before R1–R6 pass.

---

# 15. Repair work packages

## R1 — Forward Tracker V2 temporal integrity

Implement point-in-time pulse anchors, `WAIT_SOURCE_CURRENT`, activation watermark, legacy V1 preservation, episode aggregation, and no pre-pulse outcome updates.

## R2 — UI metric semantics

Replace ambiguous `Forward Samples` with explicit pulse/opportunity/decision/resolved counters. Presentation only; no trading authority.

## R3 — Lane-aware INVALID repair

Separate deep-pullback context from current terminal failure. REACCEL/SECOND_LEG must requalify on current base/reclaim/RS/flow rather than old-high drawdown alone.

## R4 — Major-Mover current-main/runtime parity + context audit

Verify exact parity first, then improve optional context sourcing only where real data exists.

## R5 — Causal replay and negative controls

Replay QI / ONE / RARE / QNT / GLMR plus negative controls. Measure old vs repaired state, future +3/+5/+8/+10, MFE/MAE, time-to-target, false positives, chase rate, miss rate, failed ignition. Selection must not read outcome.

## R6 — Clean forward cohort

Activate only after R1–R5 tests pass:

```text
FORWARD_ONLY
HISTORICAL_BACKFILL=false
OUTCOME_FEEDBACK_TO_SELECTION=false
```

Track detector quality and decision quality separately.

## R7 — Parallel production-paper fastpath

Only after clean evidence. Suggested identity:

```text
source = MICRO_SONAR_FASTPATH_V1
```

Run parallel with existing canonical paper; do not replace Canonical READY and do not touch LIVE.

Freeze per paper record:

```text
decision_id
opportunity_id
micro_episode_id
symbol
detected_at / detected_price
decision_at / decision_price
lane
stage
action
entry_mode
rank trajectory
leader memory
micro evidence
RS / RS slope
immediate flow
extension context
support/resistance
target feasibility
BTC context
why_entry / why_wait / why_chase / why_invalid
```

---

# 16. Acceptance gates

Integrity:

```text
LOOKAHEAD_VIOLATIONS                = 0
PRE_PULSE_PRICE_OUTCOME_UPDATE      = 0
RETROACTIVE_V2_REGISTRATION         = 0
DUPLICATE_PULSE_REGISTRATION        = 0
CURRENT_PAIRLIST_HISTORY_LEAK       = 0
```

Regression:

```text
existing canonical tests = PASS
Micro Sonar tests        = PASS
source-agnostic fusion   = PASS
active pulse/decay       = PASS
room semantics           = PASS
Major-Mover fail-open    = PASS
LIVE authority unchanged
```

Qualification report must include:

```text
old vs new false INVALID +5
old vs new false INVALID +10
FRESH action quality
REACCEL action quality
SECOND_LEG action quality
```

Runtime after deploy must record:

```text
exact deploy SHA
runtime hash parity
scheduler owner
natural cycle PASS
artifact freshness
no duplicate owner
```

---

# 17. Do not do

1. Do not treat legacy 9238/9280 pulse registrations as clean trade samples.
2. Do not delete legacy evidence to improve statistics.
3. Do not backfill V2 before activation.
4. Do not use pre-pulse prices as post-pulse observations.
5. Do not change `CHANGE24 10 -> 15` and call the repair complete.
6. Do not change `EMA50 10 -> 15` and call the repair complete.
7. Do not restore nearest-resistance `room <= 4%` hard blocking.
8. Do not make Major-Mover state mandatory for ordinary Spot READY.
9. Do not turn unavailable derivatives/catalyst data into synthetic FAIL.
10. Do not make a 1M spike an automatic entry.
11. Do not force every detected mover to READY.
12. Do not auto-promote from historical replay.
13. Do not alter LIVE order authority.
14. Do not use stale `/home/bottrade-spot-sync` working-tree content as source of truth.
15. Do not assume Git main == runtime; verify exact file parity.

---

# 18. First files to inspect in the next chat

Runtime artifacts:

```text
research/spot_v4_unified_attention_sonar_v1/latest.json
research/spot_v4_unified_attention_sonar_v1/forward_latest.json
research/spot_v4_micro_sonar_observer_v1/latest.json
research/spot_v4_micro_sonar_observer_v1/state.json
research/spot_v4_sonar_fast_qualification_v1/latest.json
research/spot_v4_sonar_entry_decision_v1/latest.json
research/spot_v4_sonar_forward_validation_v1/latest.json
research/spot_v4_sonar_threshold_shadow_v1/latest.json
research/spot_v4_major_mover_precursor_v1/latest.json
research/spot_v4_major_mover_precursor_v1/deploy_receipt.json
```

Relevant source files:

```text
screener_v33/spot_v4/unified_attention_sonar_v1.py
screener_v33/spot_v4/micro_sonar_observer_v1.py
screener_v33/spot_v4/sonar_fast_qualification_v1.py
screener_v33/spot_v4/sonar_entry_decision_v1.py
screener_v33/spot_v4/sonar_forward_validation_v1.py
screener_v33/spot_v4/sonar_threshold_shadow_v1.py
screener_v33/spot_v4/major_mover_precursor_v1.py
scripts/spot_v4_canonical_signal_dev_paper_v1.py
spot_v4_web/app.py
spot_v4_web/static/sonar.js
spot_v4_web/static/sonar.html
```

Relevant tests:

```text
tests/test_spot_v4_unified_attention_sonar_v1.py
tests/test_spot_v4_micro_sonar_observer_v1.py
tests/test_spot_v4_micro_sonar_minute_sidecar_v1.py
tests/test_spot_v4_sonar_fast_qualification_v1.py
tests/test_spot_v4_sonar_entry_decision_forward_validation_v1.py
tests/test_spot_v4_sonar_threshold_shadow_v1.py
tests/test_spot_v4_major_mover_precursor_v1.py
tests/test_spot_v4_web_sonar_readonly_api_v1.py
```

---

# 19. Definition of success

```text
coin begins abnormal movement
-> Micro detects early
-> Market Mover identifies leader acceleration
-> Sonar classifies FRESH / REACCEL / SECOND_LEG
-> Fast Qualification produces ENTRY / WAIT / CHASE / INVALID
   using lane-appropriate semantics
-> forward evaluation uses only point-in-time data after decision/pulse
-> UI distinguishes pulse counts from decision samples
-> clean forward evidence accumulates
-> existing FAST_STRENGTH canonical PAPER path remains the sole production-PAPER owner without touching LIVE
```

The goal is not more READY. The goal is earlier detection + correct stage + correct ENTRY/WAIT/INVALID semantics + causally valid forward measurement.

---

# 20. Engineering priority

```text
R1 Forward Tracker V2
-> R2 UI metric semantics
-> R3 lane-aware INVALID repair
-> R4 current-main/runtime Major-Mover parity/context
-> R5 causal replay + negative controls
-> R6 clean forward cohort
-> R7 SUPERSEDED by existing FAST_STRENGTH canonical PAPER path
```

Do not start by widening thresholds.

---

# 21. Runtime deployment closeout — 2026-09-28 UTC / 2026-09-29 WIB

R1–R6 are no longer pending implementation or deployment.

```text
IMPLEMENTATION_PR            = 473
DEPLOYED_GIT_SHA             = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
CORE_RUNTIME_PARITY          = 10/10 PASS
PRESENTATION_RELEASE_PARITY  = 15/15 PASS
UNIFIED_BS_NATURAL_CYCLE     = PASS
SIGNAL_DEV_NATURAL_CYCLE     = PASS
HTTP /health                 = 200
HTTP /api/latest             = 200
HTTP /sonar                  = 200
BE_ENABLED_TIMERS            = 0
LIVE_ORDER_CHANGE            = NO
R7                           = SUPERSEDED / NOT IMPLEMENTED
FINAL_STATUS                 = PASS_PR473_FULL_RUNTIME_CLOSEOUT
```

R1 causal Forward V2 activation:

```text
ACTIVATION_AT         = 2026-09-28T15:19:10.465680Z
ACTIVATION_GIT_SHA    = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
HISTORICAL_BACKFILL   = false
```

R6 clean cohort activation:

```text
ACTIVATION_AT                 = 2026-09-28T15:15:18.546584Z
ACTIVATION_GIT_SHA            = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
HISTORICAL_BACKFILL           = false
OUTCOME_FEEDBACK_TO_SELECTION = false
```

Canonical deployment/rollback evidence is recorded in:

```text
docs/releases/SPOT_V4_SONAR_FORWARD_REPAIR_R1_R6_RUNTIME_CLOSEOUT_20260928.md
```

Future work is forward evidence accumulation/evaluation, not another R1–R6 implementation pass.
