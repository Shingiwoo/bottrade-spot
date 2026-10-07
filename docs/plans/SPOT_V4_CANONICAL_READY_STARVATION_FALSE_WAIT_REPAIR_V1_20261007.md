# Spot V4 Canonical READY Starvation / False-WAIT Repair V1

**Date:** 2026-10-07
**Status:** PLAN / IMPLEMENTATION HANDOFF
**Priority:** P0 canonical decision continuity
**Scope:** FAST + MEDIUM + SWING up to Canonical READY
**Separate from:** PR #942 Sonar -> fresh FAST Generation bridge
**Target runtime after implementation:** canonical PAPER
**Mandatory shadow phase:** NO
**LIVE order:** MUST remain disabled
**Maximum engineering session:** 20 minutes per session

## 1. Operator problem

After the recent entry-quality and MEDIUM/SWING foundation repairs, natural signal production is near-zero.

The objective of this repair is **not** to force more signals.

The objective is to prove exactly where candidates stop and separate:

    VALID WAIT
    vs
    FALSE WAIT caused by architecture / ownership / stale identity / research dependency

A candidate that is genuinely inside resistance, has broken entry structure, lacks momentum reload, has weak RS, or has insufficient room must continue to WAIT.

A candidate must not WAIT merely because an unpromoted Strategy/Profile research annotation is missing or conflicting when the canonical Lane and all required core evidence are otherwise valid.

## 2. Current runtime evidence that motivates this PR

Recent runtime snapshots showed:

    Unified opportunities = 72

    Entry Policy:
      ENTRYABLE_RESEARCH_CANDIDATE = 9
      WAIT_RETEST                  = 37
      WAIT_GEOMETRY                = 14
      WAIT_THESIS_RESET            = 7
      WAIT_REQUALIFICATION         = 5

    Final Qualification:
      QUALIFIED                    = 0
      WAIT_ENTRY_POLICY            = 63
      WAIT_ACTIVE_RESISTANCE       = 2
      WAIT_EXECUTION_READINESS     = 2
      WAIT_LANE_EVIDENCE           = 5

A later evidence snapshot showed:

    entryable candidates       = 11
    identity evidence verified = 4
    WAIT_STRATEGY_PROFILE      = 7

Current examples include valid technical WAITs:

    ADX  -> active resistance
    FIL  -> WAIT_15M_STRUCTURE_RESET
    MEGA -> WAIT_15M_STRUCTURE_RESET
    SCR  -> resistance rejection / reclaim required

Those are not targets for relaxation.

The suspicious class is:

    entryable
    -> strategy/profile owner unresolved or conflicting
    -> Lane becomes NULL / unavailable
    -> WAIT_LANE_EVIDENCE / WAIT_STRATEGY_PROFILE
    -> no Qualification PASS
    -> no Canonical READY

Example observed:

    RAY:
      MEDIUM_BREAKOUT
      MEDIUM_TREND_FOLLOWING
      SWING_BREAKOUT
      SWING_MOMENTUM
      SWING_PULLBACK
      SWING_TREND_FOLLOWING

    -> INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES
    -> candidate_lane = null
    -> lane = null
    -> WAIT_STRATEGY_PROFILE

This requires a canonical-authority audit because prior merged contracts explicitly separated canonical Lane from unpromoted Strategy/Profile.

## 3. Canonical contracts that must be preserved

### PR #220 — research sectors annotation-only until promotion

Preserve the rule:

    CANONICAL / CORE requirement
    -> may WAIT / REJECT

    RESEARCH / EXPERIMENTAL sector
    -> annotation only
    -> missing/stale/unverified research cannot block
    -> cannot change canonical target/exit behavior unless explicitly promoted

### PR #266 — Unified BS Lane is canonical authority

Preserve:

    Phase-6 exact generation evidence
    -> frozen canonical Lane arbitration
    -> FAST | MEDIUM | SWING
    -> Final Qualification
    -> Target/Exit
    -> Canonical READY

Strategy and Profile may remain null/unpromoted.

A Strategy/Profile research conflict must not silently erase an otherwise valid canonical Lane.

### PR #865 — Entry Quality P0

Do not weaken:

- active-resistance gate;
- support-safe invalidation;
- 15M/5M execution readiness;
- momentum/flow guard;
- current-state revalidation;
- anti-chase;
- sufficient room;
- causal invalidation.

### PR #875 / #916 — MEDIUM/SWING foundation

Preserve:

- native HTF structure;
- lane-native invalidation;
- execution invalidation != thesis invalidation;
- parent thesis lifecycle;
- lane-aware entry timing.

Do not bypass MEDIUM/SWING parent/timing requirements.

### PR #942 — Sonar canonical generation bridge

PR #942 is a separate repair.

It owns:

    actionable FAST Sonar
    -> fresh canonical generation
    -> canonical pipeline

This READY-starvation PR owns:

    once a candidate/generation is in canonical BS
    -> does it reach READY when all canonical requirements truly pass?

This PR must not duplicate Sonar generation authority or Signal Dev PAPER logic.

## 4. SOP v2.1 behavior to preserve

Canonical analysis must preserve:

    1H = setup authority
    15M = primary entry structure
    5M = execution / precision

Also preserve:

    bullish structure != ENTRY NOW

    fresh entry waits for momentum reload
    when 15M/5M deteriorate

    current decision state beats historical READY

    bearish divergence + weakening flow + resistance rejection
    blocks fresh chase

    room too narrow
    -> JANGAN ENTRY

Therefore this repair is **false-WAIT removal**, not gate loosening.

## 5. Target architecture

The desired canonical dependency is:

    Discovery / Opportunity
    -> Generation
    -> Market Context
    -> Canonical Lane
    -> Entry Policy
    -> Core Qualification
    -> lane-native Parent/Timing where applicable
    -> Target/Exit canonical fallback
    -> Canonical READY

Research annotations remain attached but non-blocking unless explicitly promoted:

    Strategy research
    Profile research
    experimental expected-move research
    experimental structural target/exit research
    unpromoted regime/room research

The canonical flow must answer:

    Why is this WAIT?
    Is that WAIT caused by a promoted canonical rule?
    If not, why is research evidence blocking production?

## 6. Required WAIT taxonomy

Every non-READY current candidate must be classifiable into exactly one primary class:

    VALID_TECHNICAL_WAIT
    VALID_RISK_ROOM_WAIT
    VALID_IDENTITY_WAIT
    VALID_PARENT_TIMING_WAIT
    FALSE_WAIT_RESEARCH_DEPENDENCY
    FALSE_WAIT_CANONICAL_OWNER_GAP
    FALSE_WAIT_STALE_IDENTITY_CONTINUITY
    FALSE_WAIT_PHASE_HANDOFF
    DATA_UNAVAILABLE_FAIL_CLOSED

No generic unexplained WAIT bucket is acceptable for final closeout.

Examples:

    inside mature resistance
    -> VALID_TECHNICAL_WAIT

    15M LL / reset incomplete
    -> VALID_TECHNICAL_WAIT

    canonical Lane unavailable because canonical Lane evidence is genuinely absent/stale
    -> VALID_IDENTITY_WAIT

    canonical Lane evidence exists but Strategy/Profile research conflict nulls Lane
    -> FALSE_WAIT_RESEARCH_DEPENDENCY

## 7. Session plan — 8 sessions x maximum 20 minutes

Every session must checkpoint and stop at 20 minutes maximum.

### Session 1 — Full current READY funnel forensic

Freeze one exact natural runtime snapshot and trace all active opportunities:

    Opportunity
    -> Generation
    -> Entry Policy
    -> Final Qualification Evidence
    -> Final Qualification
    -> Parent Thesis / Lane Timing
    -> Target/Exit
    -> Canonical READY
    -> Signal Dev state

For every row persist:

    symbol
    opportunity_id
    generation_id
    market_context_id
    lane
    strategy_id
    profile_id
    entry-policy status
    evidence status
    qualification status
    parent status
    timing status
    target/exit status
    ready status
    primary blocking reason
    blocking authority owner

Required output:

- funnel counts at each stage;
- blocker histogram;
- FAST/MEDIUM/SWING split;
- exact false-WAIT suspects;
- exact valid-WAIT controls.

Exit:
- 100% of current rows have an attributable blocker.

### Session 2 — Canonical Lane vs Strategy/Profile authority audit

Audit current main against PR #220 and PR #266.

Questions:

1. Which module currently owns canonical Lane?
2. Is Final Qualification Evidence recomputing Lane from Strategy Matrix research?
3. Can Strategy/Profile conflict null a canonical Lane?
4. Can profile_id = null block qualification?
5. Is a research-only owner being consumed as a canonical dependency?

Required positive controls:

    canonical Lane exists
    + strategy_id null
    + profile_id null
    -> must remain eligible for downstream core qualification

Required negative controls:

    canonical Lane missing/stale/future/unverified
    -> WAIT_LANE_EVIDENCE remains valid

Exit:
- exact ownership violation proven or ruled out;
- no code change if there is no violation.

### Session 3 — Repair Lane/Strategy/Profile decoupling if proven

Only if Session 2 proves the regression.

Target rule:

    Canonical Lane
    = consumed from canonical Lane owner / exact generation evidence

    Strategy/Profile
    = optional research annotations unless separately promoted

Therefore:

    valid canonical FAST/MEDIUM/SWING Lane
    + strategy/profile unresolved
    -> Lane remains valid
    -> continue core qualification

Do not:

- infer Lane from future outcome;
- infer Lane by symbol-only join;
- create a second Lane owner;
- promote Strategy/Profile;
- weaken MEDIUM/SWING HTF compatibility.

Persist annotations:

    strategy_profile_status = UNRESOLVED_RESEARCH

without turning the row into WAIT solely for that reason.

Exit:
- RAY-style strategy-family conflict cannot erase a valid canonical Lane;
- genuine Lane absence still fails closed.

### Session 4 — Exact identity continuity / stale handoff audit

Audit exact joins across:

    Opportunity
    Generation
    Market Context
    Lane
    Entry Policy
    Qualification Evidence
    Qualification
    Parent Thesis
    Timing
    Target/Exit
    READY

Detect:

- generation ID stored at nested vs top-level shape;
- stale evidence from prior generation;
- market_context_id mismatch;
- fresh generation with missing frozen Lane;
- current valid evidence discarded because a research annotation refreshed later;
- retrospective symbol-only joins.

Repair only deterministic continuity defects.

Required rules:

    exact opportunity_id + generation_id
    exact market_context_id where required
    no symbol-only fallback
    no future evidence
    no stale generation reuse

Exit:
- all healthy controls preserve exact lineage end-to-end.

### Session 5 — Core Qualification false-WAIT audit

Now inspect only rows that reach Entry Policy ENTRYABLE.

Classify every Phase-6 blocker.

Preserve valid gates:

    active resistance
    role-reversal resistance
    15M structure reset
    5M micro opposition where applicable
    momentum/flow deterioration
    RS weakness
    invalidation/risk geometry
    room too narrow
    parent thesis/timing not eligible

Repair only blockers caused by:

    wrong authority source
    stale identity
    missing producer despite available canonical evidence
    research-only dependency
    contradictory duplicated owner

No numeric threshold loosening is authorized in this PR unless a threshold implementation is proven inconsistent with its already-merged specification.

Exit:
- every WAIT is explainable as canonical or repaired as false-WAIT.

### Session 6 — Phase 7 Target/Exit -> READY continuity audit

A candidate that passes Qualification must not become stuck because an unpromoted Target/Exit research layer is unavailable.

Audit:

    Qualification PASS
    -> canonical lane target capacity/fallback
    -> target geometry
    -> exit policy
    -> READY

Preserve current promoted target/exit contract.

Do not promote:

    lane-native Target/Exit research from #875
    Regime/Remaining Move research from #875/#916

unless a separate explicit promotion is authorized.

Required rule:

    research target/exit unavailable
    -> cannot block if canonical fallback contract is already valid

but:

    canonical target geometry invalid
    -> WAIT remains valid

Exit:
- no research-only target/exit dependency starves READY.

### Session 7 — Causal replay + full regression

Replay both healthy and blocked controls.

Healthy / reachability controls should include where evidence is available:

    NOM
    ATOM
    VTHO
    ADX historical healthy control
    MEME historical healthy control
    one healthy MEDIUM
    one healthy SWING

Negative / WAIT controls:

    RLC
    PHA
    FIL current 15M reset
    MEGA current 15M reset
    ADX current resistance if still applicable
    SCR resistance-reclaim wait
    RAY strategy-family conflict case

For each compare:

    old blocker
    new blocker
    canonical Lane
    strategy/profile annotation
    qualification
    target/exit
    READY
    future leakage
    identity continuity

Acceptance:

    false-WAIT repaired
    valid WAIT preserved
    no unexplained all-WAIT collapse
    no READY flood
    no future leakage
    no retroactive READY
    no duplicate READY owner
    #865 gates preserved
    #875/#916 preserved
    #942 compatibility preserved or rebase required

Exit:
- exact candidate SHA ready to merge.

### Session 8 — Merge + direct canonical PAPER cutover

No mandatory shadow.

Required path:

    forensic root cause proven
    -> deterministic fix
    -> causal replay PASS
    -> regression PASS
    -> merge reviewed exact SHA
    -> backup runtime
    -> exact-SHA deploy
    -> source/hash parity
    -> canonical PAPER
    -> natural scheduler acceptance
    -> Signal Dev observation

Post-cutover metrics:

    opportunities
    entryable count
    qualification PASS count
    valid WAIT count
    false-WAIT count
    target/exit complete count
    Canonical READY count
    FAST/MEDIUM/SWING READY split
    Signal Dev admissions
    duplicate READY = 0
    retroactive READY = 0
    lifecycle errors = 0

LIVE order remains disabled.

## 8. Interaction / merge order with PR #942

PR #942 may touch Generation and Signal Dev paths.

This READY-starvation PR must avoid duplicating those changes.

Before final merge:

    if #942 merged first
    -> rebase this PR on latest main
    -> rerun Session 7 regression

    if this PR merges first
    -> #942 must rebase
    -> #942 reruns its Generation/READY/Signal Dev regression

Shared contract:

    #942 = create/rearm fresh FAST generation from actionable Sonar

    this PR = ensure canonical candidates are not falsely starved before READY

Neither PR may bypass the other canonical gates.

## 9. No mandatory shadow policy

This work is a correctness repair if the root cause is deterministic.

Default:

    forensic
    -> fix
    -> causal replay
    -> regression
    -> merge
    -> canonical PAPER

PAPER is the forward-validation environment.

Shadow is only required if the investigation discovers an actually experimental policy question rather than a deterministic authority/continuity defect.

## 10. Explicit non-goals

This PR does not:

- guarantee a minimum number of signals;
- force READY when market conditions are poor;
- lower active-resistance requirements;
- weaken 15M/5M execution readiness;
- weaken momentum/flow or RS rules;
- increase room by assumption;
- promote Strategy/Profile;
- promote Regime/Remaining Move research;
- promote Lane-native Target/Exit research;
- change Sonar action thresholds;
- duplicate PR #942 Sonar generation bridge;
- alter BE;
- enable LIVE exchange orders.

## 11. Abort / rollback criteria

Abort or rollback if:

- READY count rises because canonical technical gates were weakened;
- Strategy/Profile is accidentally promoted;
- a missing genuine canonical Lane is silently guessed;
- symbol-only joins appear;
- future/outcome data enters selection;
- MEDIUM/SWING parent/timing is bypassed;
- #865 resistance/momentum/support-safe behavior regresses;
- target/exit fallback manufactures invalid geometry;
- duplicate READY owner appears;
- duplicate signal appears;
- retroactive READY appears;
- lifecycle errors materially increase;
- LIVE-order hard block changes.

## 12. Definition of done

For every current non-READY candidate, the system must answer:

    WHERE did it stop?
    WHICH exact component owns that decision?
    IS the blocker canonical or research-only?
    IS the blocker technically valid right now?
    IS Lane independently valid?
    DID Strategy/Profile incorrectly erase Lane?
    IS identity current and exact?
    IF Qualification passed, why did Phase 7/8 not create READY?

Final acceptance target:

    CURRENT_ROWS_ATTRIBUTED            = 100%
    FALSE_WAIT_RESEARCH_DEPENDENCY     = 0
    FALSE_WAIT_CANONICAL_OWNER_GAP     = 0
    FALSE_WAIT_PHASE_HANDOFF            = 0
    VALID_TECHNICAL_WAITS_PRESERVED    = PASS
    CANONICAL_LANE_OWNER               = SINGLE
    STRATEGY_PROFILE_PROMOTION          = NO
    #865_ENTRY_QUALITY_REGRESSION       = PASS
    #875_#916_MEDIUM_SWING_REGRESSION  = PASS
    #942_COMPATIBILITY                  = PASS
    FUTURE_LEAK                         = 0
    DUPLICATE_READY_OWNER               = 0
    RETROACTIVE_READY                   = 0
    LIFECYCLE_ERROR                     = 0
    LIVE_ORDER                          = DISABLED
