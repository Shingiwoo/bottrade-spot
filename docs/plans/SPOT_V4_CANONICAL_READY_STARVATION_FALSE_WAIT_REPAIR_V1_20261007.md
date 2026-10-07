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


## 13. Session 1 checkpoint — 2026-10-07

Status:

```text
SESSION=1_FULL_CURRENT_READY_FUNNEL_FORENSIC
VERDICT=PASS_FORENSIC_ATTRIBUTION
CODE_CHANGE=NO
THRESHOLD_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Source-of-truth reviewed before the runtime audit:

```text
MAIN_HEAD=15bd66f4d062e22f4a40eb935a4441a68feb6698
MAIN_HEAD_INCLUDES=PR_953
PR_951_HEAD=99de99b67468a5e3b19ec757b2fa88159d9b1711
SOP=SOP-ANALISIS-CRYPTO-v2.1.md
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
```

The local preparation checkout `/home/bottrade-spot-sync` was not used as source authority because it was still on an older September branch. GitHub current `main` plus current VPS runtime evidence were used instead.

### Frozen natural funnel snapshot

The internally consistent Phase-5/Phase-6 cycle around 10:25–10:26 UTC produced:

```text
Unified opportunities = 71

Phase 5 Entry Policy:
  ENTRYABLE_RESEARCH_CANDIDATE = 9
  WAIT_RETEST                  = 21
  WAIT_GEOMETRY                = 15
  WAIT_REQUALIFICATION         = 12
  WAIT_THESIS_RESET            = 14

Phase 6 Evidence:
  IDENTITY_EVIDENCE_VERIFIED = 3
  WAIT_STRATEGY_PROFILE      = 6

Phase 6 Qualification:
  WAIT_ENTRY_POLICY          = 62
  WAIT_LANE_EVIDENCE         = 6
  WAIT_ACTIVE_RESISTANCE     = 2
  WAIT_EXECUTION_READINESS   = 1
  QUALIFIED                  = 0

Phase 7:
  WAIT_FINAL_QUALIFICATION   = 71

Phase 8 current registry view:
  CANONICAL_READY current    = 2
  WAIT_TARGET_EXIT_PLAN      = 69
```

Therefore every Phase-6 row in this cycle has an attributable primary blocker:

```text
62 -> Phase-5 Entry Policy owner
 6 -> Phase-6 Lane evidence unavailable because upstream evidence stopped at WAIT_STRATEGY_PROFILE
 2 -> canonical active-resistance gate
 1 -> canonical execution-readiness gate

UNATTRIBUTED = 0
CURRENT_ROWS_ATTRIBUTED = 100%
```

The two current READY rows are existing immutable/current registry rows; this cycle did not manufacture a new Qualification PASS.

### Deterministic authority defect proven in current main

Current `screener_v33/spot_v4/final_qualification_evidence_v1.py` still:

1. recomputes Strategy Matrix research matches;
2. calls the research `_reviewable_owner(...)`;
3. derives `candidate_lane` / `lane` from that research owner;
4. returns `WAIT_STRATEGY_PROFILE` when the research owner is unresolved/conflicting;
5. also returns `WAIT_STRATEGY_PROFILE` when the research profile is not reviewable.

Current `screener_v33/spot_v4/final_qualification_research_v1.py` then converts the unavailable research-derived Lane annotation into canonical `WAIT_LANE_EVIDENCE`.

This conflicts with the current canonical contracts that simultaneously state:

```text
canonical Lane     = FAST | MEDIUM | SWING
canonical Strategy = null
canonical Profile  = null

STRATEGY_PROFILE_FORBIDDEN_UNTIL_EXPLICIT_CANONICAL_PROMOTION
```

The defect is therefore not a numeric gate problem. It is an authority/dependency problem:

```text
UNPROMOTED Strategy/Profile research
-> can prevent Lane evidence from becoming available
-> Phase 6 WAIT_LANE_EVIDENCE
-> false-WAIT starvation
```

### Natural follow-up confirms the defect is active

A later natural evidence cycle at approximately 10:34 UTC moved to:

```text
entryable_candidates       = 10
identity_evidence_verified = 3
WAIT_STRATEGY_PROFILE      = 7
```

The current research-blocked symbols observed in that cycle were:

```text
BEAMXUSDT
FETUSDT
IOTXUSDT
RAYUSDT
SANDUSDT
SYNUSDT
TRBUSDT
```

The point-in-time reason was `NO_REVIEWABLE_MATCH` for these rows. Several still had causal room at or above the current 4% minimum (for example RAY, SAND, SYN), but they never reached the room decision because Strategy/Profile research stopped Lane evidence first. This is evidence of dependency starvation, not evidence that those symbols should automatically become READY.

### Session 1 classification

```text
FALSE_WAIT_RESEARCH_DEPENDENCY = PROVEN_PRESENT
FALSE_WAIT_CANONICAL_OWNER_GAP = SUSPECTED / SESSION_2
VALID_ACTIVE_RESISTANCE_WAIT   = PRESERVED
VALID_EXECUTION_READINESS_WAIT = PRESERVED
PHASE5_TECHNICAL_WAITS         = ATTRIBUTED; NOT RELAXED
STRATEGY_PROFILE_PROMOTION     = NO
ENTRY_THRESHOLD_CHANGE         = NO
```

Session 1 intentionally makes no production-code change. Session 2 must now audit the single canonical Lane owner and build the required positive/negative controls before any repair is written.

Before Session 2 code work, rebase or otherwise reconcile PR #951 with the current `main`, because `main` advanced after this plan branch was created.

## 14. Session 2 checkpoint — Canonical Lane vs Strategy/Profile authority audit — 2026-10-07

Status:

    SESSION=2_CANONICAL_LANE_VS_STRATEGY_PROFILE_AUTHORITY_AUDIT
    VERDICT=PASS_OWNERSHIP_VIOLATION_PROVEN
    PRODUCTION_CODE_CHANGE=NO
    THRESHOLD_CHANGE=NO
    READY_MUTATION=NO
    PAPER_MUTATION=NO
    LIVE_ORDER_CHANGE=NO

### Current source-of-truth

    MAIN_HEAD=15bd66f4d062e22f4a40eb935a4441a68feb6698
    PR_951_HEAD_BEFORE_CHECKPOINT=da1f259f579f34043fe3876d87837aa2a761e1b9
    PR_951_VS_MAIN=DIVERGED
    MAIN_UNIQUE_COMMITS=18
    PR951_UNIQUE_COMMITS=2
    MERGE_BASE=68b503a1cbdc2712530ddaee7a2f3153cead8b42

PR #220 and PR #266 were re-read against current main.

PR #220 freezes the generic rule:

    CANONICAL / CORE -> may block
    UNPROMOTED Strategy/Profile research -> annotation only -> may not block qualification

PR #266 later explicitly promotes Lane only, with the current Lane source defined as:

    exact generation
    -> Phase-6 evidence
    -> closed-candle Strategy Matrix recompute
    -> frozen Arbitrator V2 ownership policy
    -> canonical FAST | MEDIUM | SWING Lane

Therefore the Session-1 hypothesis needs one important refinement:

- a Strategy Matrix NO_REVIEWABLE_MATCH or unresolved Arbitrator-V2 owner does not automatically mean false WAIT;
- under PR #266 that can be a legitimate inability to resolve the promoted canonical Lane;
- Strategy/Profile values themselves remain unpromoted.

### Five authority questions — result

#### 1. Which module currently owns canonical Lane?

The causal Lane producer is screener_v33/spot_v4/final_qualification_evidence_v1.py.
It recomputes closed-candle Strategy Matrix evidence and calls the frozen _reviewable_owner(...) policy. Final Qualification consumes the resulting exact-generation Lane, and Phase 8 carries that Lane into Canonical READY.
There is no second independent canonical Lane value in Phase 5 / Entry Policy.

#### 2. Is Final Qualification Evidence recomputing Lane from Strategy Matrix research?

YES, intentionally under the PR #266 Lane-promotion contract.
This is not by itself a defect. The defect boundary is whether an unpromoted Strategy/Profile requirement is allowed to invalidate an already-resolved Lane.

#### 3. Can Strategy/Profile conflict null a canonical Lane?

Two different cases must be separated.

    A. NO_REVIEWABLE_MATCH / incompatible owner before Lane resolution
       -> canonical Lane has not been resolved by Arbitrator V2
       -> WAIT_LANE_EVIDENCE is valid fail-closed behavior under PR #266

    B. Lane owner already resolved
       + unpromoted Profile is not reviewable
       -> current evidence producer still returns WAIT_STRATEGY_PROFILE
       -> causal_identity_verified=false
       -> Final Qualification converts it into WAIT_LANE_EVIDENCE
       -> resolved Lane is effectively discarded
       -> FALSE_WAIT_RESEARCH_DEPENDENCY

Case B is a deterministic ownership violation.

#### 4. Can profile_id null/unreviewable block qualification?

YES, at the evidence-producer boundary.

Current source contains the equivalent rule:

    if profile_id in INVALID_PROFILE_IDS:
        evidence_status = WAIT_STRATEGY_PROFILE
        return

This check executes after _reviewable_owner(...) may already have resolved candidate_lane / candidate_strategy_id / lane.
Final Qualification itself does not require Strategy/Profile once valid Lane evidence is available. The blockage is introduced upstream by the evidence producer.

A concrete deterministic control exists in current policy:

    MEDIUM_BREAKOUT only
    or
    MEDIUM_MOMENTUM only

These are reviewable Strategy Matrix cells and can resolve candidate_lane = MEDIUM, but current profile classification has no profile family for a standalone MEDIUM_BREAKOUT / MEDIUM_MOMENTUM match, producing:

    profile_id = NO_EDGE_UNCLASSIFIED
    -> PROFILE_NOT_REVIEWABLE
    -> WAIT_STRATEGY_PROFILE
    -> WAIT_LANE_EVIDENCE

That is the forbidden dependency: Profile is unpromoted but erases an otherwise resolvable canonical Lane.

#### 5. Is a research-only owner being consumed as a canonical dependency?

Nuanced result:

    Strategy Matrix / Arbitrator V2 as Lane evidence = explicitly promoted by PR #266 = ALLOWED
    strategy_id itself = unpromoted annotation = must not be required
    profile_id itself = unpromoted annotation = must not be required

The current Profile-reviewability check violates this boundary.

### Existing tests encode both the valid and invalid behavior

Current tests correctly preserve valid Lane fail-closed behavior:

    missing Lane evidence -> WAIT_LANE_EVIDENCE
    stale Lane evidence   -> WAIT_LANE_EVIDENCE
    future Lane evidence  -> WAIT_LANE_EVIDENCE
    NO_REVIEWABLE_MATCH   -> WAIT_LANE_EVIDENCE

However there is no positive control proving:

    resolved canonical Lane + strategy/profile unresolved or null
    -> Lane remains usable
    -> downstream core qualification continues

The evidence-producer tests currently assert that verified identities always have a non-null reviewable Profile, which preserves the accidental coupling.

### Repair boundary authorized for Session 3

Session 3 must be narrow.

Required code rule:

    Arbitrator V2 fails to resolve Lane
    -> WAIT_LANE_EVIDENCE remains valid

    Arbitrator V2 resolves FAST/MEDIUM/SWING Lane
    + lane-native compatibility passes
    + exact identity valid
    + Profile is null / NO_EDGE_UNCLASSIFIED / otherwise unresolved
    -> preserve Lane
    -> mark Strategy/Profile as unresolved research annotation
    -> do NOT fail Lane evidence solely because Profile is unpromoted

The repair must not:

- invent a Lane when Arbitrator V2 has no reviewable owner;
- convert NO_REVIEWABLE_MATCH into READY;
- change static Lane priority;
- promote strategy_id;
- promote profile_id;
- bypass MEDIUM/SWING native HTF compatibility;
- change resistance, execution-readiness, momentum/flow, anti-chase, support-safe invalidation, room, or TP policy.

Required new regression controls:

    POSITIVE: resolved FAST/MEDIUM/SWING Lane + profile unresolved -> Lane retained; Strategy/Profile remain annotation-only
    NEGATIVE: NO_REVIEWABLE_MATCH -> no Lane guessed -> WAIT_LANE_EVIDENCE preserved
    NEGATIVE: stale/future/mismatched exact identity -> WAIT_LANE_EVIDENCE preserved

### Binance documentation recheck

Current Binance Spot documentation was rechecked before authorizing code work:

- Spot PRICE_FILTER.tickSize remains an exchange-validity requirement;
- Spot market-data REST endpoints remain the external candle/exchange-info source contract;
- this Session-3 repair does not alter exchange filters, candle boundary semantics, order sizing, or execution.

### Branch strategy for Session 3

Do not implement the fix directly on the stale PR #951 plan history.
Use current main 15bd66f4d062e22f4a40eb935a4441a68feb6698 as the implementation base, then keep PR #951 as the forensic/plan handoff.
This avoids mixing 18 newer main commits with a stale plan branch before the actual regression patch is built.

Session 2 exit condition is satisfied:

    EXACT_OWNERSHIP_VIOLATION=PROVEN
    PROFILE_RESEARCH_CAN_ERASE_RESOLVED_LANE=YES
    NO_REVIEWABLE_MATCH_AUTOMATIC_FALSE_WAIT=NO
    CODE_REPAIR_SCOPE=BOUNDED


## 15. Session 3 checkpoint — Lane/Profile decoupling implementation — 2026-10-07

Implementation moved to a fresh branch based on current main rather than rebasing
the stale planning branch.

```text
IMPLEMENTATION_BRANCH=fix/spot-v4-lane-profile-decouple-v1
IMPLEMENTATION_PR=#955
BASE_MAIN_SHA=15bd66f4d062e22f4a40eb935a4441a68feb6698
CANDIDATE_HEAD=e13b1a0f7befcce0c9c94367fd2971285a0b78b9
RUNTIME_DEPLOYED=NO
```

Repair completed:

```text
resolved Lane + unresolved unpromoted Profile
-> Lane retained
-> IDENTITY_EVIDENCE_VERIFIED
-> strategy_profile_status=UNRESOLVED_RESEARCH
```

Preserved:

```text
NO_REVIEWABLE_MATCH -> no Lane guessed / fail closed
owner conflict -> fail closed
stale/future/mismatched identity -> fail closed
MEDIUM/SWING native HTF compatibility -> required
Strategy/Profile promotion -> NO
threshold change -> NO
```

Validation:

```text
PYTHON_COMPILE=PASS
FOCUSED=69/69 PASS

CANDIDATE_BROAD=191 PASS / 3 FAIL
MAIN_BASELINE=186 PASS / same 3 FAIL
DIFFERENTIAL_NOVEL_FAILURES=0
```

The three common failures are the pre-existing Phase-7 target-count fixture
failures already recorded by PR #916 S6. No Target/Exit code was changed.

Git documentation updated in PR #955:

- `docs/releases/SPOT_V4_LANE_PROFILE_DECOUPLING_V1_20261007.md`
- `docs/research/SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1.md`
- `CHANGELOG.md`

Session 3 is complete. Session 4 remains exact-identity continuity / stale
handoff audit. No merge or canonical PAPER deployment is authorized by this
checkpoint.


## 16. Session 4 checkpoint — exact identity / stale phase handoff — 2026-10-07

```text
SESSION=4_EXACT_IDENTITY_STALE_HANDOFF
STATUS=IMPLEMENTED_VALIDATED_NOT_DEPLOYED
IMPLEMENTATION_PR=#955
CURRENT_MAIN=3571123242cd896b8aa80fe8af2c6b65f9168745
```

Branch #955 was reconciled with current main before the audit.

Audit result:

```text
generation freeze across normal market-context refresh = VALID
new generation inheritance = BLOCKED
entry binding mismatch = BLOCKED
stale/future evidence freshness = BLOCKED
standalone prior-cycle Lane evidence handoff = DEFECT_FOUND_AND_FIXED
```

Market Context IDs are cycle-scoped, so `market_context_id` is intentionally
not part of the frozen generation archive key. Instead, every **fresh Phase-6
handoff envelope** must now exactly match:

```text
opportunity_id
generation_id
market_context_id
entry_policy_id
symbol
side
```

Mismatch result:

```text
WAIT_LANE_EVIDENCE
CANONICAL_LANE_EVIDENCE_EXACT_BINDING_MISMATCH
```

The original Lane source provenance may remain older through
`identity_source_market_context_id` for the same still-active generation.

Validation:

```text
PYTHON_COMPILE=PASS
FOCUSED=74/74 PASS
CANDIDATE_BROAD=196 PASS / 3 FAIL
CURRENT_MAIN_BASELINE=186 PASS / SAME 3 FAIL
DIFFERENTIAL_NOVEL_FAILURES=0
NATURAL_RUNTIME_CURRENT_HANDOFF_MISMATCHES=0
```

Final Qualification schema advances `1.9.0 -> 1.10.0`.

No runtime deployment, READY/PAPER/Telegram/BE mutation, Target/Exit change, or
LIVE-order change occurred.

Session 4 complete. Next planned session: Session 5 core Qualification false-WAIT audit.


## 17. Session 5 checkpoint — Core Qualification false-WAIT audit — 2026-10-07

```text
SESSION=5_CORE_QUALIFICATION_FALSE_WAIT_AUDIT
VERDICT=PASS_NO_ADDITIONAL_CORE_FALSE_WAIT_PROVEN
PRODUCTION_CODE_CHANGE=NO
THRESHOLD_CHANGE=NO
AUTHORITY_CHANGE=NO
RUNTIME_DEPLOYED=NO
```

PR #955 was reconciled through `main@2fd9d18708c1d033f748ed860d08d54570fdf867`
before the audit.

Every Phase-6 blocker was traced. Valid canonical/core waits remain:

```text
WAIT_ENTRY_POLICY
WAIT_INTEGRITY
OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE
WAIT_MARKET_CONTEXT
WAIT_LANE_EVIDENCE
WAIT_ANTI_CHASE
WAIT_INVALIDATION_AUTHORITY
WAIT_SUPPORT_SAFE_INVALIDATION
WAIT_THESIS_INVALIDATION
WAIT_BETTER_ENTRY
WAIT_ACTIVE_RESISTANCE
WAIT_EXECUTION_READINESS
WAIT_MOMENTUM_FLOW
WAIT_RISK_POLICY
WAIT_OWNER_CONFLICT
WAIT_LIQUIDITY
REJECT_RESEARCH_CANDIDATE when Spot is not TRADING
```

No remaining blocker depends on an unpromoted Profile after Session 3.
No stale current-phase handoff survives Session 4.

Phase-6 room proxy remains intentionally annotation-only. Minimum target
feasibility is a Phase-7 responsibility and must not be duplicated here.

Read-only candidate dry-run against current runtime sources:

```text
EVIDENCE_SCHEMA=1.6.0
FINAL_QUALIFICATION_SCHEMA=1.10.0
ENTRYABLE=3

ACMUSDT -> NO_REVIEWABLE_MATCH -> WAIT_LANE_EVIDENCE
BARUSDT -> NO_REVIEWABLE_MATCH -> WAIT_LANE_EVIDENCE
INJUSDT -> NO_REVIEWABLE_MATCH -> WAIT_LANE_EVIDENCE

WAIT_ENTRY_POLICY=67
WAIT_LANE_EVIDENCE=3
QUALIFIED=0
```

These are valid PR #266 canonical-Lane waits; no Lane is guessed.

Focused deterministic regression:

```text
PR955_CANDIDATE=152/152 PASS
CURRENT_MAIN_BASELINE=142/142 PASS
SESSION5_NOVEL_FAILURES=0
```

After validation, main advanced through Global Taxonomy V2 T10. The new main-only
changes do not touch the audited Qualification implementation paths. Reconcile
again at the start of Session 6.

Session 5 complete. Next planned session: Session 6 — Phase 7 Target/Exit ->
READY continuity audit.


## 18. Session 6 checkpoint — Phase 7 Target/Exit -> READY continuity — 2026-10-07

```text
SESSION=6_PHASE7_PHASE8_CONTINUITY
STATUS=IMPLEMENTED_VALIDATED_NOT_DEPLOYED
IMPLEMENTATION_PR=#955
BASE_MAIN=4882778a4550ed554698460e36bf1cec30319206
```

Phase 7 audit result: unpromoted Target/Exit research is already excluded from canonical decision authority. The canonical fallback uses qualified entry + structural invalidation, TP1 >= max(4%,2R), Binance tick normalization, deterministic Lane-capacity ladder, and FULL_TP1_V1.

Three recurring Phase-7 test failures were stale pre-ladder fixtures. They were corrected to assert the actual invariant: research structural-target evidence cannot alter the canonical fallback plan.

Phase 8 defect proven and repaired: Strategy/Profile research annotation parity was still a hard READY identity dependency. Pre-fix 4/4 Strategy/Profile mismatch controls returned WAIT_PLAN_INTEGRITY. Schema 2.6.0 removes only those two research fields from READY parity.

Hard checks preserved:

```text
qualification_id
symbol
side
canonical Lane
market_context_id
entry/invalidation geometry
MEDIUM/SWING parent/timing admission identity where required
target ladder / exit allocation integrity
```

Validation:

```text
PHASE7_PHASE8_FOCUSED=54/54 PASS
SOURCE_CONTROLS=52/52 PASS
CANDIDATE_BROAD_PHASE5_TO_PHASE8=207/207 PASS
CURRENT_MAIN_BASELINE=186 PASS / 3 STALE_FIXTURE FAIL
SESSION6_NOVEL_FAILURES=0
```

Natural runtime read-only state at audit cut:

```text
Phase7 schema=1.4.0
WAIT_FINAL_QUALIFICATION=70

Phase8 schema=2.5.0
WAIT_TARGET_EXIT_PLAN=68
CANONICAL_READY=2
READY symbols=QUICKUSDT,VTHOUSDT
both Strategy/Profile=null
```

No runtime deployment, READY/PAPER/Telegram/BE consumer mutation, threshold change, or LIVE-order change occurred.

Session 6 complete. Next planned session: Session 7 causal replay + full regression.


## 19. Session 7 checkpoint — causal replay + full regression — 2026-10-07

```text
SESSION=7_CAUSAL_REPLAY_FULL_REGRESSION
STATUS=PASS_READY_TO_MERGE_NOT_DEPLOYED
IMPLEMENTATION_PR=#955
TESTED_RECONCILED_CODE_SHA=70fd0881c1b546bdfb9c9fd68d9f958d8af9e80a
```

Session-7 successor artifact:

```text
research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json
fixture_sha256=006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb
required_outcomes=11/11 PASS
```

Historical evidence from #865/#875/#916 is not rewritten. PR916 replay
regeneration differs from its frozen artifact only in the current
`canonical_bs_plan_ready_v1.py` source hash; decision payload parity is PASS.

Core controls:

```text
ATOM807 healthy MEDIUM -> admission PASS
NOM812 decision READY -> later valid WAIT_ACTIVE_RESISTANCE at admission
PHA803 -> valid WAIT preserved
RLC806 -> valid WAIT preserved
ALICE G1 stale -> rejected; fresh G2 -> PASS
LSK terminal parent -> reuse blocked
future leakage = 0
healthy control collapse = 0
all-WAIT collapse = false
```

#942 compatibility:

```text
temporary merge conflicts = 0
Sonar Generation Request = 11/11 PASS
Signal Dev legacy test fixture gap = baseline/reproduces without #942
```

Regression:

```text
reconciled replay + core + Batch49 = 243 PASS / 1 deselected
broad non-web candidate = 2943 PASS / 11 FAIL / 7 ERROR / 1 deselected
same failing/error files on current main = exact 11 FAIL / 7 ERROR
SESSION7_NOVEL_FAILURES=0
```

Full 543-file Spot-V4 collection is not claimable in the installed test
environment because FastAPI/Starlette are absent for seven UI/web modules.
This gap is documented rather than hidden.

Latest runtime read-only safety cut:

```text
canonical_ready_current=0
canonical_ready_registry=2461
duplicate exact READY identity=0
duplicate current READY symbol=0
retroactive READY=0
duplicate_ready_owner=false
active READY owner=SPOT_V4_CANONICAL_BS_PLAN_READY_V1
```

No runtime deployment, PAPER/Telegram/BE mutation, or LIVE-order change occurred.

Session 7 complete. Session 8 is the merge + exact-SHA canonical PAPER cutover.


## 20. Session 8 final checkpoint — merge + canonical PAPER cutover — 2026-10-07

```text
SESSION=8_MERGE_EXACT_SHA_CANONICAL_PAPER_CUTOVER
FINAL_STATUS=PASS_READY_STARVATION_CANONICAL_PAPER_CUTOVER
IMPLEMENTATION_PR=#955
IMPLEMENTATION_HEAD=5b8b6234db6977c20a7f7d60f75f6cfe4bf6d31f
MERGED_EXACT_SHA=bf9087f2cf2ade551f068e281afb580fdbfed131
RUNTIME_DEPLOYED=YES
```

Pre-merge/current-main reconcile:

```text
behind=0
mergeable=true
pre-merge regression=259 PASS / 1 historical exact-hash test deselected
merged-SHA runtime-path gate=186/186 PASS
```

Runtime mapping was proven before deployment:

```text
/home/coin_screener_v4_0_0_rc1_1/app
spot-v4-unified-bs-v1.service
5-minute natural timer
```

Only three BS modules were changed:

```text
final_qualification_evidence_v1.py
final_qualification_research_v1.py
canonical_bs_plan_ready_v1.py
```

Cutover occurred at an exact `inactive/dead` Unified-BS boundary with 162
seconds remaining before the next five-minute slot. No service restart and no
timer mutation was used.

Exact postdeploy component hashes:

```text
final_qualification_evidence_v1.py
c23097729ab63c77ffbc73c5f9114d38ec55a3ded30cccac62fe1bfbe94449b0

final_qualification_research_v1.py
df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e

canonical_bs_plan_ready_v1.py
b2b0ae571edc776a7935467b91f6f0618ef9ba2d8ce7c3b61935d64332472bdf

COMPONENT_SOURCE_RUNTIME_PARITY=3/3 PASS
PY_COMPILE=PASS
```

First natural Unified-BS cycle:

```text
start=2026-10-07T13:10:06Z
end=2026-10-07T13:11:58Z
Result=success
ExecMainStatus=0

Evidence schema=1.6.0
entryable=6
IDENTITY_EVIDENCE_VERIFIED=6

Qualification schema=1.10.0
QUALIFIED_RESEARCH_CANDIDATE=1
WAIT_ENTRY_POLICY=64
WAIT_ACTIVE_RESISTANCE=2
WAIT_EXECUTION_READINESS=3

Target/Exit schema=1.4.0
canonical_admission_pass=1
target_exit_complete=1

READY schema=2.6.0
canonical_ready_current=2
canonical_ready_registry=2463
READY=CITYUSDT,OGNUSDT
```

Safety:

```text
duplicate_ready_owner=false
duplicate exact READY=0
duplicate READY symbol=0
retroactive READY=0
ACTIVE_OWNER.live_order_enabled=false
Signal Dev execution_effect=PAPER_ONLY
Signal Dev live_order_change=false
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Signal Dev observed the new READY registry but admitted no new PAPER position:

```text
CITYUSDT -> SONAR_DECISION_MISSING
OGNUSDT  -> SONAR_DECISION_MISSING
```

This is an existing downstream FAST admission gate and is not relaxed by the BS
READY repair.

Deployment/rollback evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_READY_STARVATION_V1-bf9087f2-20261007T130402Z

rollback sha256=
aa522b5ca6a111f7349da8fc2fda248b77e7791c415e16f25e0ccb9078fd2f96
```

Global runtime `SOURCE_GIT_SHA` is intentionally not rewritten because the
legacy full-app manifest is componentized and does not have full-tree parity
with the merged SHA. Exact cutover provenance is the immutable merged SHA plus
3/3 component source/runtime hashes and the deployment receipt.

Production closeout is merged in documentation PR #961. Runtime remains pinned
to the implementation merge SHA `bf9087f2...`; the later documentation merge
is not a new deployment SHA.

The Canonical READY starvation repair plan is complete.
