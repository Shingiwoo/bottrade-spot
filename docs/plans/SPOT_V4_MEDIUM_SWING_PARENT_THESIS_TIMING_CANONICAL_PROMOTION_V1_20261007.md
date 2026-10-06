# Spot V4 MEDIUM/SWING Parent Thesis + Lane Timing Canonical Promotion V1

**Date:** 2026-10-07
**Status:** PLAN / IMPLEMENTATION HANDOFF
**Priority:** P0 foundation completion
**Baseline:** PR #875 merged + deployed in canonical PAPER
**Target runtime after implementation:** canonical PAPER
**Mandatory shadow phase:** NO
**LIVE order:** MUST remain disabled

## 1. Objective

Promote exactly two MEDIUM/SWING components introduced by PR #875 from non-authoritative sidecars into canonical PAPER decision inputs:

1. SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1
2. SPOT_V4_LANE_ENTRY_TIMING_V1

Do not promote Regime/Remaining Move or Lane-native Target/Exit in this change.

The goal is to complete the core decision semantics:

    lane-native thesis exists
    -> exact child execution attempt exists
    -> execution may fail without killing a healthy parent thesis
    -> a new exact generation is required for re-entry
    -> lane-aware timing must be open before MEDIUM/SWING can become canonical READY

This is a correctness completion on top of PR #875, not a new strategy experiment.

## 2. Why a new PR

PR #875 is complete, merged, and deployed in PAPER. It should remain an immutable baseline and audit record.

A new PR keeps this promotion isolated from:

- #875 foundation evidence and implementation;
- #865 entry-quality P0 gates;
- #864 Confluence Thesis research;
- #717 forensic invalidation evidence.

This PR changes canonical decision dependency, so it requires its own change manifest, regression, rollback target, and PAPER cutover receipt.

## 3. Existing contracts that must remain unchanged

### PR #865

Preserve:

- support-safe invalidation;
- active-resistance gate;
- 15M/5M execution-readiness guard;
- momentum/flow fresh-entry guard;
- current-state revalidation;
- no stale historical READY reuse.

Parent Thesis / Lane Timing may add stronger MEDIUM/SWING requirements but must not bypass these gates.

### PR #875

Preserve:

- native HTF structure producer;
- dual execution/thesis invalidation;
- lane-native invalidation selection;
- exact identity/provenance;
- no blind stop widening;
- current canonical Lane owner.

Do not create a second Lane owner.

### SOP v2.1

Preserve the analytical hierarchy:

    1H setup authority
    -> 15M entry structure
    -> 5M precision execution

For MEDIUM/SWING this is extended lane-natively by higher-timeframe thesis ownership, not replaced by a universal 5M trigger.

Also preserve:

    bullish structure != automatic ENTRY NOW
    LTF cooling != automatic HTF thesis invalid
    fresh entry waits for momentum reload when 15M/5M deteriorate

## 4. Promotion scope

### In scope

- parent thesis becomes an explicit canonical dependency for MEDIUM/SWING;
- lane-aware entry timing becomes an explicit canonical dependency for MEDIUM/SWING;
- exact identity binding across opportunity/generation/market context;
- parent thesis state persistence across child generations;
- child execution failure vs parent thesis failure separation;
- fresh-generation-only re-entry;
- current-state revalidation before canonical READY/PAPER admission;
- direct canonical PAPER deployment after replay/regression PASS.

### Out of scope

- Strategy/Profile promotion;
- Regime/Remaining Move canonical promotion;
- Lane-native Target/Exit canonical promotion;
- changing FAST behavior;
- LIVE exchange execution;
- blanket stop widening;
- changing the canonical Lane owner;
- historical PAPER rewrite.

## 5. Canonical MEDIUM behavior after promotion

Target flow:

    4H setup/trend compatible
    -> 1H parent thesis confirmed/alive
    -> 15M entry acceptance
    -> optional 5M precision
    -> all #865 gates pass
    -> canonical READY

If child execution fails:

    execution attempt INVALID
    -> parent thesis reevaluated
    -> if 1H/4H thesis still alive:
         EXECUTION_FAILED_WAIT_REENTRY
         -> require fresh generation
         -> wait new 15M/5M timing
    -> if 1H/4H thesis invalid:
         parent thesis INVALID
         -> no re-entry from this thesis

## 6. Canonical SWING behavior after promotion

Target flow:

    D1/4H parent thesis confirmed/alive
    -> 1H confirmation/reacceleration
    -> 15M entry acceptance
    -> optional 5M precision
    -> all #865 gates pass
    -> canonical READY

If a 5M/15M child execution fails:

    child execution INVALID
    !=
    parent SWING thesis INVALID

Only causal lane-native HTF thesis failure may terminate the SWING parent thesis.

No stale generation may be reused for re-entry.

## 7. Proposed canonical dependency

Current simplified chain:

    Qualification
    -> Target/Exit
    -> READY

Promoted MEDIUM/SWING chain:

    Qualification
    -> Parent Thesis Lifecycle
    -> Lane Entry Timing
    -> Target/Exit
    -> READY

FAST remains on its existing canonical path and must not be forced through the MEDIUM/SWING parent-thesis gate.

## 8. Session plan — 7 sessions x 20 minutes

Total engineering timebox: approximately 140 minutes, excluding additional debugging if an acceptance gate fails.

### Session 1 — Current-main authority trace + promotion boundary

Trace exact merged/deployed #875 code and current main.

Confirm:

- source models/schemas;
- scheduler order;
- exact current consumer of Final Qualification;
- exact READY compilation boundary;
- where Parent Thesis and Lane Timing currently run;
- whether they use the same exact generation/market-context identity as canonical READY;
- whether a new timer is needed (default answer should be NO);
- post-#875 natural PAPER controls available.

Freeze fixtures:

- healthy MEDIUM control;
- RLC #806;
- PHA #803;
- ALICE G1/G2;
- LSK;
- at least one healthy SWING if available;
- FAST controls to prove no FAST regression.

**Exit:** exact integration points and no duplicate canonical owner.

### Session 2 — Promote Parent Thesis Lifecycle

Change authority from research-only sidecar to canonical MEDIUM/SWING dependency.

Required semantics:

    BUILDING
    CONFIRMED
    WAIT_ENTRY
    ACTIVE
    EXECUTION_FAILED_WAIT_REENTRY
    DEGRADED
    INVALID

Canonical requirements:

- exact thesis_id;
- exact opportunity/generation/market-context provenance;
- thesis invalidation must use lane-native HTF evidence;
- 5M/15M child failure cannot directly set parent INVALID;
- thesis INVALID must block future READY from that parent thesis;
- EXECUTION_FAILED_WAIT_REENTRY requires a fresh generation;
- no stale generation reuse;
- missing/ambiguous thesis evidence fails closed.

**Exit:** deterministic state transition tests and causal-cut tests PASS.

### Session 3 — Promote Lane Entry Timing

Make SPOT_V4_LANE_ENTRY_TIMING_V1 a canonical MEDIUM/SWING entry dependency.

MEDIUM authority:

    4H setup/thesis
    -> 1H parent thesis
    -> 15M entry acceptance
    -> optional 5M precision

SWING authority:

    D1/4H parent thesis
    -> 1H confirmation/reacceleration
    -> 15M entry acceptance
    -> optional 5M precision

Rules:

- explicit 5M opposition may block the current child execution attempt;
- 5M does not kill parent thesis;
- 15M hard reset keeps fresh entry WAIT;
- parent thesis must be eligible before timing can open;
- timing evidence must be exact-generation and causal;
- no symbol-only join.

**Exit:** timing-open is required for MEDIUM/SWING canonical continuation; FAST unchanged.

### Session 4 — Canonical READY / admission integration

Wire the two promoted components into canonical compilation/revalidation.

For MEDIUM/SWING:

    qualification PASS
    + parent thesis eligible
    + lane timing open
    + #865 entry-quality gates still valid
    -> READY eligible

Otherwise:

    WAIT_PARENT_THESIS
    WAIT_FRESH_GENERATION
    WAIT_LANE_ENTRY_TIMING
    WAIT_CURRENT_REVALIDATION
    or existing #865 WAIT reason

Required:

- current-state revalidation before admission;
- no READY created from a parent thesis that became invalid after plan creation;
- no admission from stale child generation;
- no duplicate READY/PAPER owner;
- no retroactive READY.

**Exit:** canonical READY/PAPER tests PASS with explicit reason-code provenance.

### Session 5 — Re-entry lifecycle and negative controls

Validate the difficult state transitions.

ALICE-style positive requalification:

    generation A execution fails
    -> parent thesis survives
    -> fresh generation B appears
    -> new timing opens
    -> READY may occur

LSK-style negative sequence:

    execution fails
    -> parent thesis temporarily survives/degrades
    -> later HTF thesis invalidates
    -> no further LONG re-entry

RLC/PHA:

    weak/bad execution timing
    -> WAIT, not READY
    -> no bypass of #865 resistance/momentum rules

**Exit:** no stale-generation reuse; execution failure and thesis failure remain distinct.

### Session 6 — Full causal replay + regression

Run:

- MEDIUM historical controls;
- SWING #717 cohort;
- RLC/PHA;
- ALICE;
- LSK;
- current #875 PAPER controls where available;
- FAST regression controls.

Report old vs new:

    parent thesis state
    child generation id
    timing state
    READY/WAIT
    execution invalid
    thesis invalid
    re-entry eligible
    reason codes
    future leakage

Acceptance:

- future leakage = 0;
- no unexplained all-WAIT collapse;
- healthy controls remain reachable;
- bad timing remains WAIT;
- thesis invalid blocks;
- child failure does not automatically kill healthy thesis;
- #865 gates remain effective;
- FAST behavior unchanged.

### Session 7 — Merge + direct canonical PAPER cutover

**No mandatory shadow.**

Path:

    causal replay PASS
    -> regression PASS
    -> review/merge exact SHA
    -> backup active runtime
    -> deploy exact merged SHA
    -> source/hash parity
    -> canonical PAPER activation
    -> natural scheduler acceptance
    -> Signal Dev acceptance
    -> deployment receipt

PAPER is the forward-validation environment.

LIVE order remains disabled.

Post-cutover checks:

- parent thesis contexts > 0 when natural eligible MEDIUM/SWING appears;
- lane timing contexts > 0 when eligible MEDIUM/SWING appears;
- WAIT reason distribution;
- READY distribution;
- fresh re-entry behavior;
- duplicate signal count = 0;
- lifecycle errors = 0;
- retroactive READY = 0;
- Telegram consistency;
- no LIVE-order change.

## 9. No mandatory shadow policy

This change is treated as correctness completion if Sessions 1-6 prove deterministic behavior.

Required path:

    code
    -> causal replay
    -> regression
    -> merge
    -> canonical PAPER

A separate shadow phase is required only if implementation exposes an unresolved experimental policy question that cannot be decided from the frozen causal fixtures and current contracts.

## 10. Regime/Room and Target/Exit remain research-only

This PR must explicitly preserve:

    SPOT_V4_LANE_REGIME_REMAINING_MOVE_V1
    = non-authoritative

    SPOT_V4_LANE_NATIVE_TARGET_EXIT_V1
    = non-authoritative

They may continue collecting PAPER-side evidence.

They must not block READY or alter exit behavior in this PR.

A later promotion requires a separate evidence review.

## 11. Abort / rollback criteria

Rollback or abort if:

- source parity fails;
- future leakage appears;
- MEDIUM/SWING collapse to unexplained all-WAIT;
- FAST behavior changes unexpectedly;
- parent thesis can be killed directly by 5M/15M child failure;
- stale generation is accepted for re-entry;
- invalid parent thesis still allows READY;
- timing can open without exact parent identity;
- #865 S/R/momentum gates are bypassed;
- duplicate READY/PAPER/Telegram episode appears;
- lifecycle errors materially increase;
- retroactive READY appears;
- LIVE order hard block changes.

## 12. Definition of done

For an exact MEDIUM/SWING opportunity, canonical PAPER must be able to answer:

    WHAT is the parent thesis id/state?
    WHAT timeframe owns the thesis?
    WHAT invalidates the parent thesis?
    WHAT child generation is being executed?
    WHAT invalidates only the child execution?
    DID the child fail while the thesis survived?
    IS a fresh generation required for re-entry?
    IS lane timing currently open?
    WHICH TF opened the timing window?
    WHY is READY allowed or blocked?

Final acceptance target:

    PARENT_THESIS_AUTHORITY = CANONICAL_MEDIUM_SWING_PAPER
    LANE_TIMING_AUTHORITY   = CANONICAL_MEDIUM_SWING_PAPER
    REGIME_ROOM_AUTHORITY   = RESEARCH_ONLY
    TARGET_EXIT_AUTHORITY   = RESEARCH_ONLY
    SOURCE_PARITY           = PASS
    SCHEDULER               = PASS
    SIGNAL_DEV              = PASS
    DUPLICATE               = 0
    RETROACTIVE_READY       = 0
    LIFECYCLE_ERROR         = 0
    LIVE_ORDER              = DISABLED
