# Spot V4 Sonar -> Canonical Generation -> Signal PAPER Bridge V1

**Date:** 2026-10-07
**Status:** PLAN / IMPLEMENTATION HANDOFF
**Priority:** P0 conversion correctness
**Target lane:** FAST only in V1
**Target runtime after implementation:** canonical PAPER
**Mandatory shadow phase:** NO
**LIVE order:** MUST remain disabled
**Maximum engineering session:** 20 minutes per session

## 1. Operator problem

Current Sonar can detect and classify a FAST candidate, but Sonar actionability is not itself a canonical generation producer.

Current effective behavior:

    Sonar / FAST Strength detects candidate
    -> Sonar Entry Decision evaluates it
    -> Sonar may say DIRECT_ENTRY or BREAKOUT_CONFIRMATION
    -> but Sonar cannot create/rearm a fresh canonical generation
    -> Signal Dev still waits for an independently-created Canonical READY
    -> old READY can be suppressed if current Sonar identity is missing/mismatched

The result is a conversion gap:

    useful Sonar decision
    -> no fresh canonical generation
    -> no fresh canonical READY
    -> no PAPER signal

The repair must close that gap without turning Sonar into a direct Signal Dev or PAPER writer.

## 2. Correct target architecture

The target flow is:

    FAST Strength confirmed ingress
    -> current Sonar Entry Decision
    -> actionable DIRECT_ENTRY / BREAKOUT_CONFIRMATION
    -> exact Sonar decision lineage
    -> existing Unified Opportunity owner
    -> fresh/rearmed canonical Generation
    -> Entry Policy
    -> Final Qualification
    -> PR #865 entry-quality gates
    -> Canonical READY
    -> FAST Strength-First admission
    -> Signal Dev PAPER
    -> Telegram/PAPER lifecycle

Important:

    Sonar actionable
    != direct PAPER signal

Sonar becomes a bounded trigger for fresh canonical generation/rearm only.

All downstream canonical gates remain authoritative.

## 3. Why this is a new PR

This work must not be appended to completed PRs.

Preserve these merged contracts:

- PR #454: FAST Strength-First production-PAPER admission.
- PR #474: FAST Strength ingress bridges into canonical planning.
- PR #475: FAST Strength ingress is bounded to confirmed paths.
- PR #482: FAST READY pending decisions get bounded Sonar priority.
- PR #636: Sonar conversion forensic; direct gate relaxation rejected.
- PR #683: persistent Sonar evidence lineage.
- PR #729: persistent Sonar generation evidence.
- PR #735: Sonar Generation -> Entryable timing observer.
- PR #829: stale FAST READY cannot rebind to a later strength episode.
- PR #865: entry-quality P0 gates.
- PR #875 / #916: MEDIUM/SWING foundation and parent/timing authority.

This change introduces a new canonical conversion boundary and therefore needs its own change manifest, replay, regression, rollback target, and exact-SHA PAPER receipt.

## 4. Existing source facts

Current Sonar Entry Decision remains non-authoritative for automatic promotion:

    shadow_only = true
    automatic_promotion = false
    ready_mutation = false
    paper_mutation = false

Current Sonar Generation Entry Timing observer also explicitly does not create:

    opportunity
    generation
    entry
    READY
    PAPER

FAST Strength-First admission already requires a current actionable Sonar decision before FAST PAPER admission.

Therefore the missing link is upstream of READY:

    actionable Sonar
    -> fresh canonical generation

not:

    actionable Sonar
    -> direct PAPER write

## 5. No second Opportunity owner

PR #474 already established FAST Strength ingress into canonical planning.

This repair must reuse that owner.

Rule:

    Sonar must NOT become a second independent Unified Opportunity owner.

Preferred behavior:

    confirmed FAST Strength episode
    -> existing FAST_STRENGTH Unified Opportunity

    actionable Sonar decision for the same episode
    -> request/mint a fresh Generation under that existing opportunity

If an actionable Sonar decision has no eligible FAST Strength / Unified Opportunity identity:

    fail closed
    -> WAIT_SONAR_CANONICAL_OPPORTUNITY_BINDING

Do not create a symbol-only opportunity fallback.

## 6. Exact identity contract

The canonical bridge must bind at minimum:

    symbol
    fast_strength_episode_id
    sonar_decision_id
    sonar_decision_at
    sonar_evaluated_at
    sonar_action
    opportunity_id
    generation_id
    market_context_id

Where available, retain the existing persistent Sonar lineage / evidence episode id.

Forbidden:

    symbol-only generation rebinding
    historical READY rebinding
    decision from old strength episode
    future evidence
    outcome-derived selection

The same Sonar decision + same strength episode must be idempotent.

Repeated scheduler cycles must not mint duplicate generations.

## 7. Sonar actions eligible for canonical generation request

Only current actionable actions:

    DIRECT_ENTRY
    BREAKOUT_CONFIRMATION

WAIT states never mint/rearm a generation:

    WAIT_RETEST
    WAIT_RECLAIM
    WAIT_PULLBACK

Also fail closed for:

    VERTICAL_CHASE
    FAILED_RECLAIM
    POST_EXPANSION_RETEST
    stale decision
    stale strength episode
    episode identity mismatch
    missing flow
    weak RS where required by current FAST contract
    missing current strength discovery authority

This plan does not loosen Sonar thresholds.

## 8. Current-state rule

SOP v2.1 rule remains mandatory:

    current decision state beats historical READY

Therefore:

    Sonar actionable at t0
    -> generation is created

    Sonar later changes to WAIT before READY/admission
    -> current-state revalidation must block admission

A previously actionable Sonar decision may not permanently authorize a later entry.

Fresh entry must still respect current 15M/5M structure, momentum reload, S/R, RS, flow, room, and invalidation.

## 9. Interaction with PR #865

The new bridge must never bypass:

- active resistance gate;
- support-safe invalidation;
- 15M/5M execution readiness;
- fresh-entry momentum/flow guard;
- current-state revalidation;
- anti-chase;
- sufficient remaining room;
- causal invalidation.

Example:

    Sonar DIRECT_ENTRY
    -> fresh Generation
    -> price sits inside mature resistance
    -> WAIT_ACTIVE_RESISTANCE
    -> no PAPER signal

Another example:

    Sonar BREAKOUT_CONFIRMATION
    -> fresh Generation
    -> 15M breakout accepted
    -> 5M reclaim/HL valid
    -> flow/RS valid
    -> qualification PASS
    -> Canonical READY
    -> exact Sonar episode still actionable
    -> Signal Dev PAPER

## 10. Interaction with MEDIUM/SWING

V1 is FAST-only.

MEDIUM/SWING #875/#916 must remain unchanged.

A Sonar FAST decision must not silently mint:

    MEDIUM
    SWING

If the canonical Lane Router later resolves MEDIUM/SWING from independent evidence, that is a separate pipeline decision and not authority from this bridge.

## 11. Signal Dev contract after repair

Signal Dev remains the only canonical PAPER signal writer.

For a FAST signal produced from this bridge, admission provenance must expose:

    sonar_decision_id
    fast_strength_episode_id
    source_generation_id
    opportunity_id
    canonical_ready_id / plan identity
    admission evaluated_at

Required invariant:

    generation created from Sonar decision X
    -> READY built from that generation
    -> FAST admission must see current decision X or an explicitly superseding current actionable decision in the same causal episode

A fresh Sonar-generated READY should not fail with SONAR_DECISION_MISSING merely because the Sonar evidence that created the generation was dropped from the exact admission lineage.

If the current decision truly disappears or becomes stale:

    fail closed

This is lineage continuity, not threshold relaxation.

## 12. Session plan — 8 sessions x maximum 20 minutes

Total planned engineering timebox: approximately 160 minutes, excluding additional debugging required by a failed acceptance gate.

Every session must stop/checkpoint at 20 minutes maximum.

### Session 1 — Active runtime authority trace and frozen gap audit

Goal: prove the exact current conversion gap on merged main/runtime before changing behavior.

Trace:

    FAST Strength ingress
    -> Unified Opportunity
    -> Sonar Fast Qualification
    -> Sonar Entry Decision
    -> persistent Sonar lineage
    -> Phase 4 Generation
    -> Phase 5 Entry Policy
    -> Phase 6 Qualification
    -> Canonical READY
    -> FAST Strength-First admission
    -> Signal Dev PAPER

Required evidence:

- exact file/function owners;
- current scheduler order;
- exact Sonar freshness window;
- exact current episode identity;
- exact generation creation/rearm owner;
- exact FAST pending-decision path;
- exact reason SONAR_DECISION_MISSING can still occur;
- current natural Sonar WAIT/actionable rows;
- current natural FAST READY rows.

Freeze positive and negative fixtures from existing evidence:
- SAND;
- MANA;
- ENJ;
- MINA;
- AXS;
- ALGO;
- HEMI;
- MOVR;
- current VTHO/ZRO if identity is still reviewable;
- negative COTI/PENDLE/PYTH/GRT;
- ACT borderline control.

Exit:
- authority map complete;
- no duplicate Opportunity owner design;
- exact bridge insertion point proven.

### Session 2 — Canonical Sonar Generation Request contract

Goal: implement a bounded canonical request/bridge model without direct READY/PAPER authority.

Proposed model:

    SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1

Input requires:
- current actionable Sonar decision;
- exact active FAST Strength episode;
- exact Unified Opportunity;
- causal/fresh evidence;
- matching symbol/episode identity.

Output states:

    WAIT_NOT_ACTIONABLE
    WAIT_OPPORTUNITY_BINDING
    WAIT_EPISODE_IDENTITY
    WAIT_STALE
    GENERATION_REQUEST_READY
    GENERATION_REQUEST_CONSUMED
    SUPERSEDED

Properties:

    creates_ready = false
    creates_paper_signal = false
    telegram_mutation = false
    live_order_change = false

The request identity must be deterministic and idempotent.

Exit:
- focused identity/dedupe/freshness tests PASS.

### Session 3 — Fresh Generation mint/rearm integration

Goal: let a valid Sonar generation request create/rearm a fresh Phase-4 generation under the existing canonical opportunity.

Rules:

    existing valid active generation for same request
    -> reuse/idempotent

    terminal/failed/stale generation
    + same still-current actionable Sonar episode
    -> requalification may mint fresh generation only under existing lifecycle rules

    new actionable Sonar episode
    -> must mint a new generation identity
    -> never rebind historical geometry

Persist provenance:

    generation_source = SONAR_ACTIONABLE_CANONICAL_BRIDGE
    sonar_decision_id
    fast_strength_episode_id
    sonar_action
    request_id

Do not manufacture entry/SL/TP at this layer.

Exit:
- generation lineage tests PASS;
- #829 stale-READY contract preserved;
- duplicate generation count = 0.

### Session 4 — Phase 5/6 canonical pipeline continuity

Goal: ensure Sonar-triggered fresh generations use the same entry-quality pipeline as every other canonical generation.

Required path:

    fresh generation
    -> current Market Context
    -> Entry Policy
    -> Qualification
    -> #865 gates
    -> READY only if valid

No Sonar override fields may set qualification PASS.

Required explicit results:

    Sonar actionable + resistance conflict
    -> WAIT

    Sonar actionable + 15M reset incomplete
    -> WAIT

    Sonar actionable + weak current flow/RS
    -> WAIT

    Sonar actionable + all canonical conditions pass
    -> READY eligible

Exit:
- no direct Sonar-to-READY bypass;
- RLC-style bad timing remains blocked;
- causal current-state tests PASS.

### Session 5 — Signal Dev exact-lineage admission repair

Goal: make fresh Sonar-derived canonical READY consumable by FAST Strength-First PAPER admission with exact lineage continuity.

Bind admission to:

    opportunity_id
    generation_id
    fast_strength_episode_id
    sonar_decision_id

Rules:

- same current actionable episode -> eligible for normal FAST admission;
- current Sonar WAIT/stale -> block;
- current strength episode changed -> require fresh plan/generation;
- no historical READY rebound;
- no symbol-only decision lookup if exact lineage exists;
- missing exact lineage -> fail closed with explicit reason.

Add reason codes separating:

    SONAR_LINEAGE_MISSING
    SONAR_DECISION_STALE
    SONAR_EPISODE_MISMATCH
    SONAR_CURRENTLY_NOT_ACTIONABLE
    FAST_PLAN_REQUIRES_FRESH_GENERATION

Exit:
- no false SONAR_DECISION_MISSING for correctly bound fresh generation;
- stale/mismatched controls still suppressed.

### Session 6 — Causal replay / conversion fixtures

Replay existing forensic fixtures without future leakage.

Required positive/repair cases:
- SAND persistent positive;
- MANA late-promotion miss;
- ENJ identity/revalidation gap;
- MINA entryable-to-qualification continuity;
- AXS early Sonar without early generation;
- HEMI canonical geometry / consumer mismatch;
- MOVR early detection then extended;
- current fresh actionable natural case if available.

Required negative controls:
- ALGO intentional FAST suppression;
- COTI;
- PENDLE;
- PYTH;
- GRT;
- ACT borderline/high-MAE;
- WAIT_RECLAIM / WAIT_PULLBACK natural cases.

For each report:

    Sonar action
    Strength episode
    Opportunity
    generation before
    generation after
    Entry Policy result
    Qualification result
    READY result
    PAPER admission result
    reason codes
    future leakage
    duplicate generation/signal

Exit:
- positive conversion gap repaired where all canonical gates pass;
- negative controls remain blocked;
- future leakage = 0.

### Session 7 — Full regression and governance

Run affected and broad regression across:

- Unified Opportunity / FAST Strength ingress;
- Sonar Fast Qualification;
- Sonar Entry Decision;
- Sonar lineage S2/S3/S4 research observers;
- Phase 4 Generation;
- Phase 5 Entry Policy;
- Phase 6 Qualification;
- Canonical READY;
- FAST Strength-First admission;
- Signal Dev PAPER;
- Telegram route;
- MEDIUM/SWING #875/#916 regression;
- #865 entry-quality fixtures.

Acceptance:

    FAST healthy controls reachable
    no unexplained all-WAIT collapse
    duplicate generation = 0
    duplicate signal = 0
    retroactive READY = 0
    lifecycle errors = 0
    MEDIUM/SWING unchanged
    LIVE order unchanged
    future leakage = 0

Exit:
- reviewed exact candidate SHA ready to merge.

### Session 8 — Merge and direct canonical PAPER cutover

No mandatory shadow.

Required path:

    causal replay PASS
    -> regression PASS
    -> merge exact reviewed SHA
    -> backup runtime
    -> exact-SHA source deploy
    -> source/hash parity
    -> canonical PAPER activation
    -> natural Unified BS cycle
    -> natural Sonar cycle
    -> Signal Dev PAPER acceptance
    -> Telegram consistency
    -> deployment receipt

PAPER is the forward-validation environment.

LIVE order remains disabled.

Post-cutover observe:

    actionable Sonar count
    Sonar generation requests
    fresh generations minted
    qualification WAIT/PASS
    Canonical READY
    Signal Dev admissions
    SONAR_DECISION_MISSING rate
    episode mismatches
    duplicates
    MFE/MAE/TP/SL after natural fills

Do not require a multi-day shadow soak before PAPER.

## 13. No mandatory shadow policy

This is a deterministic conversion/lineage repair if Sessions 1-7 prove correctness.

Default:

    source implementation
    -> causal replay
    -> regression
    -> merge
    -> canonical PAPER
    -> forward validation in PAPER

Use shadow only if implementation discovers a genuinely experimental policy question, such as a new Sonar threshold or new action class.

No threshold experiment is authorized by this plan.

## 14. Explicit non-goals

This PR must not:

- let Sonar write PAPER directly;
- let Sonar write Telegram directly;
- let Sonar set READY directly;
- lower #865 gates;
- bypass mature resistance;
- bypass 15M/5M execution readiness;
- use future MFE/outcomes for selection;
- enable MEDIUM/SWING Sonar generation authority;
- create a second Unified Opportunity owner;
- rebind an old READY to a new FAST episode;
- enable LIVE exchange orders.

## 15. Rollback / abort criteria

Abort or rollback if:

- source/hash parity mismatch;
- future leakage;
- duplicate generation creation;
- duplicate Signal Dev episode;
- historical READY is rebound to a new Sonar episode;
- Sonar WAIT action can mint generation;
- Sonar-generated generation bypasses Entry Policy/Qualification;
- #865 gate behavior changes unexpectedly;
- FAST healthy controls disappear without attributable reason;
- MEDIUM/SWING behavior changes;
- lifecycle errors materially increase;
- retroactive READY appears;
- Telegram duplicates appear;
- LIVE-order hard block changes.

## 16. Definition of done

For one exact Sonar FAST episode, canonical PAPER must be able to answer:

    WHAT Sonar decision became actionable?
    WHICH FAST Strength episode owns it?
    WHICH Unified Opportunity owns the setup?
    DID that decision request a fresh generation?
    WHAT generation id was minted/rearmed?
    DID Entry Policy accept or wait?
    DID Final Qualification accept or wait?
    WHICH #865 gate blocked/allowed it?
    DID Canonical READY come from the same exact generation?
    DID Signal Dev see the same current Sonar/strength lineage?
    WHY was PAPER admitted or suppressed?

Final target:

    SONAR_ACTIONABLE_GENERATION_BRIDGE = CANONICAL_FAST_PAPER
    DIRECT_SONAR_READY                 = FORBIDDEN
    DIRECT_SONAR_PAPER                 = FORBIDDEN
    SIGNAL_DEV_PAPER_OWNER             = PRESERVED
    SOURCE_PARITY                      = PASS
    SCHEDULER                          = PASS
    DUPLICATE_GENERATION               = 0
    DUPLICATE_SIGNAL                   = 0
    RETROACTIVE_READY                  = 0
    LIFECYCLE_ERROR                    = 0
    FUTURE_LEAK                        = 0
    MEDIUM_SWING_REGRESSION            = PASS
    LIVE_ORDER                         = DISABLED

## 17. BTC-correction-sensitive RS and Sonar V2 enrichment

### 17.1 Scope clarification

PR #942 originally centers on the internal FAST Sonar / FAST Strength path.

This plan is extended so the canonical bridge may also consume **CoinSonar V2** as bounded external corroborating evidence.

CoinSonar V2 does **not** become decision authority.

The authority order remains:

    canonical internal BTC market context
    -> internal RS / structure / flow
    -> internal Sonar action
    -> optional CoinSonar V2 corroboration
    -> fresh Generation request
    -> canonical Entry / Qualification / READY

External-only evidence may never mint a generation by itself.

### 17.2 Current source fact

The current CoinSonar V2 parser provides per-symbol SPOT micro-acceleration evidence such as:

    direction
    micro_price_change_pct
    micro_window_seconds
    micro_volume_usdt
    dominant_side
    dominant_pct
    alerts_this_hour
    24h change

Current production snapshot does not provide reliable BTCUSDT CoinSonar V2 events as a required source.

Therefore BTC correction detection must **not** depend on CoinSonar V2.

BTC correction/downtrend state is owned by canonical internal market data.

CoinSonar V2 is used to answer:

    while BTC is correcting,
    is this alt showing independent micro strength,
    repeated acceleration,
    buyer dominance,
    or instead joining the selloff?

### 17.3 BTC correction regime

Reuse current internal BTC evidence:

    BTC 5M / 15M / 1H returns
    BTC 4H context where available
    BTC structure / support / resistance
    candidate RS 15M / 1H / 4H
    RS slope 15M / 1H

Preserve the existing hard shock protection as a baseline:

    BTC 1H <= -1.5%
    and
    BTC 15M <= -0.5%
    -> BTC_CONTEXT = FAIL

Do not weaken that protection in this PR.

Add a more sensitive intermediate correction state so the system does not treat every negative BTC move the same.

Target semantics:

    BTC_NORMAL
    BTC_SOFT_CORRECTION
    BTC_ACTIVE_CORRECTION
    BTC_SHOCK_FAIL

Exact boundaries must be derived from the current causal fields and frozen replay evidence. Do not introduce arbitrary thresholds without replay.

### 17.4 Adaptive RS behavior during BTC correction

When BTC is positive/neutral:

    standard FAST RS contract applies

When BTC is in SOFT/ACTIVE correction:

    require stronger evidence of independent strength

Preferred evidence:

    RS 1H > 0
    RS 4H > 0 where available
    RS 15M not materially negative
    RS slope 15M / 1H stable or improving
    candidate drawdown materially smaller than BTC
    current buyer/flow evidence alive
    15M/5M structure not deteriorating

Interpretation:

    BTC -2.0%
    coin +1.0%
    -> RS +3.0pp
    -> strong resilience

    BTC -2.0%
    coin -0.3%
    -> RS +1.7pp
    -> downside resilience

    BTC -2.0%
    coin -3.0%
    -> RS -1.0pp
    -> weak
    -> do not promote

The stronger BTC downside becomes, the stronger the candidate resilience evidence required before generation promotion.

### 17.5 Sonar V2 correction-response evidence

For each candidate, causally join CoinSonar V2 events observed during the same BTC correction episode.

Positive corroboration examples:

    BTC correcting
    + candidate CoinSonar V2 repeated UP micro-acceleration
    + dominant BUYS
    + repeated alerts
    + internal RS positive
    -> RESILIENCE_CONFIRMED_EXTERNAL

Negative corroboration:

    BTC correcting
    + candidate CoinSonar V2 DOWN acceleration
    or SELL dominance
    + internal RS deteriorating
    -> RESILIENCE_FAILURE

Mixed external evidence:

    -> do not decide from CoinSonar V2
    -> internal canonical evidence remains authority

Required exact-time rule:

    external observed_at
    must be <= generation request time
    and within the same bounded correction episode

No future source event may be consumed.

### 17.6 Breadth / isolated-leader context

Optionally compute a bounded CoinSonar V2 breadth annotation for the same correction window:

    count UP micro-acceleration symbols
    count DOWN micro-acceleration symbols
    repeated-alert leaders
    buy-dominant leaders

Use it only as context:

    BTC correction
    + broad alt weakness
    + one candidate repeatedly accelerates upward
    -> stronger isolated-leader evidence

But breadth is not allowed to override:

    weak candidate RS
    broken structure
    mature resistance
    chase
    insufficient room
    invalidation failure

### 17.7 Bridge output additions

A valid Sonar canonical generation request should persist, where available:

    btc_correction_state
    btc_return_15m_pct
    btc_return_1h_pct
    candidate_rs_15m_pp
    candidate_rs_1h_pp
    candidate_rs_4h_pp
    rs_slope_15m_pp
    rs_slope_1h_pp
    downside_resilience_status
    internal_sonar_decision_id
    coinsonar_v2_event_ids
    coinsonar_v2_event_count
    coinsonar_v2_up_count
    coinsonar_v2_down_count
    coinsonar_v2_dominant_side
    coinsonar_v2_corroboration_status

These are provenance/evidence fields.

They must not bypass normal Entry Policy / Qualification.

### 17.8 Promotion decision

Target flow during BTC correction:

    BTC correction detected internally
    -> candidate RS/resilience evaluated
    -> internal Sonar actionable?
       NO -> WAIT
       YES
    -> CoinSonar V2 corroboration available?
       YES -> enrich confidence/provenance
       NO  -> internal evidence may still proceed
    -> BTC shock FAIL?
       YES -> WAIT stabilization/reclaim
       NO
    -> fresh Generation
    -> Entry Policy
    -> Qualification
    -> #865 gates
    -> READY
    -> PAPER

Important:

    CoinSonar V2 missing
    != automatic WAIT

because external source availability must not become a hard single point of failure.

### 17.9 Additional Session-1 requirements

Session 1 must also freeze:

- internal BTC correction windows;
- corresponding internal Sonar candidate decisions;
- CoinSonar V2 candidate events in those windows;
- examples of isolated leaders;
- examples of coins that only followed BTC lower;
- timestamp/provenance alignment.

### 17.10 Additional Session-6 replay controls

Replay must include at least:

    BTC down + coin stronger than BTC + actionable internal Sonar
    BTC down + coin only slightly down + positive RS
    BTC down + coin weaker than BTC
    BTC shock + strong alt but no stabilization
    BTC correction + repeated CoinSonar V2 UP/buy-dominant events
    BTC correction + CoinSonar V2 DOWN/sell-dominant events
    no CoinSonar V2 event but internal evidence fully valid

Acceptance:

    independent-strength candidates remain discoverable
    weak followers remain blocked
    BTC shock remains fail-closed
    external evidence never becomes sole entry authority
    CoinSonar V2 absence does not break internal Sonar conversion
    future leakage = 0

## 18. BTC Correction Resilience -> Stabilization -> Leader Rotation filter

### 18.1 Objective

Add a causal leader-selection layer for the exact market pattern:

    BTC declines
    -> identify coins that resist the decline
    -> BTC stops falling / stabilizes
    -> identify which resilient coins accelerate first
    -> reconcile with Top Gainer / Fresh Rotation
    -> internal Sonar + optional CoinSonar V2 confirmation
    -> fresh canonical Generation request
    -> normal canonical qualification

This is intended to find independent-strength leaders early without converting every Top Gainer into an entry.

### 18.2 Three-phase BTC episode

Track one bounded BTC correction episode with causal states:

    BTC_CORRECTION_ACTIVE
    BTC_STABILIZING
    BTC_RECOVERY_ACCEPTED

The implementation must derive these states from existing internal BTC market data and structure.

Suggested evidence:

    BTC 5M / 15M / 1H return
    BTC 15M / 1H structure
    BTC support interaction
    BTC 5M / 15M lower-low continuation
    BTC reclaim / higher-low / EMA acceptance where already available

Do not require external Sonar V2 to determine BTC state.

Do not invent fixed thresholds unless replay proves them.

### 18.3 Phase A — resilience while BTC is falling

During BTC_CORRECTION_ACTIVE classify each candidate using causal evidence:

    coin return vs BTC return
    RS 15M / 1H / 4H
    RS slope 15M / 1H
    candidate drawdown during BTC correction
    candidate structure survival
    support hold / reclaim state
    immediate buyer flow
    internal Sonar persistence
    optional CoinSonar V2 micro events

Target states:

    RESILIENT_LEADER
    RESILIENT_NEUTRAL
    FOLLOWER_WEAK
    STRUCTURE_BROKEN

Examples:

    BTC -2.0%
    coin +0.5%
    -> strong positive RS
    -> RESILIENT_LEADER candidate

    BTC -2.0%
    coin -0.3%
    -> positive relative resilience
    -> RESILIENT_NEUTRAL / possible leader

    BTC -2.0%
    coin -3.0%
    -> FOLLOWER_WEAK
    -> do not prioritize

Important:

    top-gainer rank is not required during Phase A

because a true resilient leader may be flat while the market is falling and only accelerate after BTC stabilizes.

### 18.4 Phase B — BTC stabilization

When BTC moves from correction to stabilization, freeze the resilient cohort from Phase A.

For each frozen resilient candidate observe:

    price relative to its correction-period base
    15M structure recovery
    5M reclaim / shallow HL
    RS slope turn
    volume / taker-flow turn
    internal Sonar state transition
    CoinSonar V2 UP/DOWN micro events
    Fresh Rotation / Market Mover rank transition

The key question is:

    BTC has stopped falling
    -> which previously resilient coins begin moving first?

This is more informative than scanning Top Gainer in isolation.

### 18.5 Phase C — post-stabilization leader acceleration

Candidate receives stronger promotion priority when:

    was resilient during BTC decline
    + BTC is now stabilizing/recovering
    + candidate starts positive acceleration
    + RS remains positive/improving
    + internal Sonar becomes actionable
    + structure/flow remains valid

Top Gainer / Fresh Rotation evidence should be fused here.

Current available market-mover evidence already includes:

    gainer_rank_1h
    gainer_rank_4h
    gainer_rank_24h
    gainer_rank_delta_1h
    gainer_rank_delta_4h
    gainer_rank_delta_24h
    gainer_state_1h
    gainer_state_4h
    NEW_GAINER
    GAINER_ACCELERATING
    GAINER_DECELERATING

Use these as causal leader-rotation evidence.

Preferred transition:

    resilient during BTC correction
    -> BTC stabilizes
    -> gainer rank improves quickly
    -> NEW_GAINER / GAINER_ACCELERATING
    -> internal Sonar DIRECT_ENTRY / BREAKOUT_CONFIRMATION
    -> fresh Generation request

### 18.6 Top Gainer must not become a direct entry gate

Top Gainer is a ranking / rotation signal, not entry authority.

Forbidden:

    Top-10 Gainer
    -> automatic Generation
    -> automatic READY

Required:

    Top Gainer
    + prior correction resilience
    + current RS
    + current structure
    + current flow
    + current Sonar action
    -> higher promotion priority

A coin that appears in Top Gainer only after a vertical move must still be blocked by anti-chase.

Example:

    rank #2
    + vertical extension
    + mature resistance
    -> WAIT / CHASE

### 18.7 Leader-transition state

Persist one bounded state per exact candidate/correction episode:

    CORRECTION_RESILIENT
    STABILIZATION_WATCH
    LEADER_IGNITION
    LEADER_ACCELERATING
    LEADER_DEGRADED
    FOLLOWER_WEAK

Suggested transitions:

    BTC falling + candidate outperforms
    -> CORRECTION_RESILIENT

    BTC stabilizing + candidate holds base
    -> STABILIZATION_WATCH

    candidate reclaim + RS slope up + flow alive
    -> LEADER_IGNITION

    rank acceleration + actionable Sonar + accepted structure
    -> LEADER_ACCELERATING

    RS loss / support break / flow collapse
    -> LEADER_DEGRADED

    underperforms BTC during correction
    -> FOLLOWER_WEAK

These states are evidence for generation priority only.

They do not bypass Entry Policy or Final Qualification.

### 18.8 Internal Sonar + CoinSonar V2 + Top Gainer fusion

Use the sources with distinct authority:

    Internal BTC context
    = BTC correction/stabilization authority

    Internal RS / structure / flow
    = candidate canonical strength evidence

    Internal Sonar
    = actionable FAST timing evidence

    CoinSonar V2
    = external micro-acceleration corroboration

    Fresh Rotation / Market Movers / Top Gainer
    = cross-sectional leader/rank evidence

No one source may dominate all others.

Preferred confluence:

    BTC correction
    -> candidate resilient
    -> BTC stabilizes
    -> Fresh Rotation rank rises
    -> CoinSonar V2 prints repeated UP acceleration / BUY dominance
    -> internal Sonar actionable
    -> request fresh Generation

But valid internal evidence can proceed when CoinSonar V2 is absent.

### 18.9 Recovery latency

Measure how quickly a resilient coin reacts after BTC stabilization.

Persist:

    btc_stabilization_at
    candidate_first_positive_reaccel_at
    candidate_first_new_gainer_at
    candidate_first_actionable_sonar_at
    recovery_latency_seconds

Use latency as ranking/priority evidence, not as a direct hard gate until causal replay validates useful boundaries.

Desired behavior:

    coin A held during BTC drop
    + starts rising 2 minutes after BTC stabilizes

    coin B held during BTC drop
    + remains flat for 40 minutes

    -> coin A gets higher leader priority

without automatically rejecting coin B if its setup later becomes valid.

### 18.10 Correction-relative rank

In addition to ordinary Top Gainer rank, derive a correction-relative leaderboard from already available causal prices:

    candidate performance during BTC correction
    candidate performance after BTC stabilization
    RS improvement
    rank acceleration

This answers two separate questions:

    WHO resisted BTC best?
    WHO accelerated first after BTC stabilized?

A candidate strong in both becomes a preferred FAST leader.

### 18.11 Required evidence fields

Add to bridge/replay evidence where available:

    btc_correction_episode_id
    btc_correction_started_at
    btc_stabilization_at
    btc_correction_state

    candidate_return_during_btc_correction_pct
    btc_return_during_correction_pct
    correction_rs_pp
    max_relative_drawdown_pp
    correction_resilience_state

    post_stabilization_return_pct
    rs_slope_15m_pp
    rs_slope_1h_pp
    recovery_latency_seconds

    gainer_rank_1h
    gainer_rank_4h
    gainer_rank_24h
    gainer_rank_delta_1h
    gainer_rank_delta_4h
    gainer_state_1h
    gainer_state_4h

    internal_sonar_action
    internal_sonar_decision_id

    coinsonar_v2_event_count
    coinsonar_v2_up_count
    coinsonar_v2_down_count
    coinsonar_v2_buy_dominant_count
    coinsonar_v2_sell_dominant_count

    leader_transition_state
    generation_priority_reason_codes

### 18.12 Required replay cohorts

Session 6 must add causal replay cases for:

1. BTC falls -> coin holds -> BTC stabilizes -> coin becomes Top Gainer -> valid entry.
2. BTC falls -> coin rises already -> BTC stabilizes -> second-leg continuation.
3. BTC falls -> coin holds -> BTC stabilizes -> coin does not accelerate.
4. BTC falls -> coin underperforms -> later briefly appears in Top Gainer from one spike.
5. BTC falls -> resilient coin accelerates but is already vertical/chase.
6. BTC stabilizes -> rank acceleration appears before internal Sonar action.
7. Internal Sonar acts before Top Gainer rank acceleration.
8. CoinSonar V2 confirms leader transition.
9. CoinSonar V2 contradicts internal leader evidence.
10. CoinSonar V2 unavailable but internal evidence is complete.

Acceptance:

    resilient-then-accelerating leaders are prioritized
    followers are not promoted just because BTC stabilizes
    late vertical Top Gainers remain blocked
    no future rank information is consumed
    no outcome/MFE is used for selection
    Top Gainer remains evidence, not direct entry authority
    #865 anti-chase / resistance / structure / flow gates remain intact

### 18.13 Session timebox impact

The eight-session structure remains unchanged and each session remains maximum 20 minutes.

Additions are distributed as:

    S1 -> freeze BTC correction episodes + Top Gainer transitions
    S2 -> add correction-resilience fields to bridge contract
    S3 -> use leader-transition state for generation priority
    S4 -> preserve normal Entry/Qualification gates
    S5 -> carry exact leader provenance into PAPER admission
    S6 -> replay correction-resilience cohorts
    S7 -> regression including Fresh Rotation / Market Movers
    S8 -> direct canonical PAPER cutover after PASS

## 19. Persistent evaluation dataset and outcome separation

### 19.1 Objective

All BTC-correction resilience / stabilization / leader-rotation decisions must be persisted so they can be evaluated later.

The system must retain enough point-in-time evidence to answer:

    why was this coin classified resilient?
    why was another coin classified weak?
    when did BTC stabilize?
    which coin accelerated first?
    what did Top Gainer / Fresh Rotation show at that time?
    what did internal Sonar show?
    what did CoinSonar V2 show?
    was a fresh Generation requested?
    did the candidate later reach READY / PAPER?
    what was the realized MFE / MAE / TP / SL afterward?

Selection evidence and realized outcome must remain strictly separated.

### 19.2 Storage model

Use the existing research persistence pattern:

    latest.json
    latest_summary.json
    state.json
    events.jsonl

Add a dedicated bounded research/evaluation root, proposed:

    research/spot_v4_btc_resilience_leader_rotation_v1/

Required files:

    latest.json
        current correction episode + current candidate states

    latest_summary.json
        current counts / transition summary / health

    state.json
        bounded persistent identities and lifecycle state

    events.jsonl
        append-only point-in-time transition/event ledger

Optional dedicated post-selection evaluator:

    research/spot_v4_btc_resilience_leader_rotation_outcome_v1/

This separation is preferred so future price outcomes cannot leak back into the selection state.

### 19.3 Episode identity

Each BTC correction episode receives a stable causal id:

    btc_correction_episode_id

Each candidate state must bind at minimum:

    btc_correction_episode_id
    symbol
    opportunity_id if available
    generation_id if available
    fast_strength_episode_id if available
    sonar_decision_id if available

No outcome row may be joined by symbol-only when a stronger exact identity is available.

### 19.4 Event ledger

Append transition events such as:

    BTC_CORRECTION_STARTED
    CANDIDATE_RESILIENCE_OBSERVED
    CANDIDATE_RESILIENCE_CONFIRMED
    CANDIDATE_FOLLOWER_WEAK
    BTC_STABILIZATION_OBSERVED
    BTC_STABILIZATION_CONFIRMED
    LEADER_IGNITION
    LEADER_ACCELERATING
    LEADER_DEGRADED
    SONAR_ACTIONABLE
    GENERATION_REQUEST_CREATED
    GENERATION_CREATED
    QUALIFICATION_WAIT
    QUALIFICATION_PASS
    CANONICAL_READY
    PAPER_ADMITTED
    PAPER_SUPPRESSED

Each event must contain:

    observed_at
    evaluated_at
    source timestamps
    exact identity
    causal input snapshot
    reason codes
    decision state before
    decision state after

### 19.5 Frozen selection snapshot

When a candidate first reaches one of these milestones:

    CORRECTION_RESILIENT
    LEADER_IGNITION
    LEADER_ACCELERATING
    GENERATION_REQUEST_READY

freeze a selection snapshot.

Required fields include:

    BTC correction state
    BTC 15M / 1H return
    candidate return during correction
    RS 15M / 1H / 4H
    RS slopes
    support / structure state
    flow / taker evidence
    internal Sonar state
    CoinSonar V2 evidence ids and metrics
    Top Gainer / Fresh Rotation ranks and rank deltas
    anti-chase state
    room
    resistance state
    generation request decision

Frozen selection data is immutable.

### 19.6 Post-selection outcome evaluator

Outcomes must be computed only after the selection timestamp.

Track horizons such as:

    +15m
    +30m
    +1h
    +2h
    +4h
    +8h
    +12h
    +24h

Where appropriate for FAST evaluation.

At each horizon record:

    max_return_pct / MFE
    min_return_pct / MAE
    close_return_pct
    time_to_+2pct
    time_to_+4pct
    time_to_+8pct
    TP1 hit
    invalidation / SL hit
    TP1-first vs invalidation-first where causally resolvable
    max Top Gainer rank reached
    best rank delta after selection
    PAPER signal id if admitted
    final lifecycle state

Outcome fields must include:

    outcome_used_for_selection = false

and must never be read by the generation/qualification decision path.

### 19.7 Evaluation cohorts

Persist explicit cohorts:

    RESILIENT_LEADER
    RESILIENT_NEUTRAL
    FOLLOWER_WEAK
    LEADER_IGNITION
    LEADER_ACCELERATING
    SONAR_ACTIONABLE_GENERATION_REQUEST
    GENERATION_REQUEST_BLOCKED
    READY
    PAPER_ADMITTED

This lets evaluation compare:

    resilient vs follower
    leader ignition vs no ignition
    Top Gainer-confirmed vs no Top Gainer confirmation
    CoinSonar V2-confirmed vs internal-only
    generation requested vs blocked
    READY vs non-READY

### 19.8 Required evaluation reports

Generate bounded summaries for mature rows:

    sample size
    +2% hit rate
    +4% hit rate
    +8% hit rate
    median MFE
    median MAE
    median recovery latency
    median time-to-+4%
    TP1-first rate
    invalidation-first rate
    conversion rate:
        resilience -> ignition
        ignition -> generation
        generation -> READY
        READY -> PAPER
    false-positive rate
    false-negative review candidates

Break down by BTC state:

    BTC_SOFT_CORRECTION
    BTC_ACTIVE_CORRECTION
    BTC_SHOCK_FAIL
    BTC_STABILIZING
    BTC_RECOVERY_ACCEPTED

Also break down by evidence combination:

    internal-only
    + Top Gainer
    + CoinSonar V2
    + Top Gainer + CoinSonar V2

### 19.9 False-negative review

Store candidates that were blocked but later moved strongly.

Examples:

    FOLLOWER_WEAK but later +8%
    WAIT_RS but later +8%
    WAIT_RECLAIM but later +8%
    no Top Gainer confirmation but later +8%

These rows are for manual/research review only.

They must not automatically loosen thresholds.

The purpose is:

    identify whether the filter missed a valid leader
    -> inspect exact point-in-time evidence
    -> decide whether root cause was correct WAIT or overly strict logic

### 19.10 False-positive review

Also persist promoted candidates that failed:

    LEADER_ACCELERATING
    -> Generation
    -> READY/PAPER
    -> low MFE / high MAE / invalidation-first

This permits evaluation of whether:

    correction resilience was real
    stabilization detection was too early
    Top Gainer rank was late/chasing
    Sonar action was noisy
    CoinSonar V2 confirmation was misleading
    canonical entry gate was too permissive

### 19.11 Retention and bounded state

events.jsonl may remain append-only for forensic history.

state.json / latest.json must remain bounded.

Do not retain unbounded raw candle arrays inside state.

Persist compact derived evidence + exact source ids/timestamps.

If raw market reconstruction is needed, use existing canonical market history/provenance rather than duplicating large OHLCV blobs.

### 19.12 Session integration

The eight-session limit remains unchanged.

Additions:

    S1
    -> define persistence schema + episode identity

    S2
    -> implement event/state writer contract

    S3
    -> persist generation-request lineage

    S4
    -> persist qualification/WAIT reason transitions

    S5
    -> persist READY/PAPER admission lineage

    S6
    -> implement causal outcome evaluator and replay reports

    S7
    -> validate no selection/outcome leakage and bounded retention

    S8
    -> activate persistence with canonical PAPER cutover

### 19.13 Acceptance

Required:

    every correction episode has stable id
    every persisted selection snapshot is point-in-time
    every leader transition has reason codes
    every Generation request has exact lineage
    outcome_used_for_selection = false
    no future data in decision records
    outcome evaluator starts strictly after selection timestamp
    duplicate event identities = 0
    state remains bounded
    PAPER/LIVE behavior unchanged except authorized canonical generation bridge

## 20. Full-Universe Rank Memory + Top-20 Active Radar

### 20.1 Objective

Do not rely only on a visible Top-10 snapshot.

The system should detect rank movement earlier by separating:

    full-universe lightweight ranking
    -> Top-50 rank memory
    -> Top-20 active radar
    -> Top-10 visible leader board
    -> Top-4 highest-priority leaders

The purpose is to identify:

    #55 -> #37 -> #24 -> #16 -> #8

before the candidate is already fully extended inside Top-10.

### 20.2 Scope and computational boundary

The whole Binance Spot universe may be ranked with lightweight fields only.

Do not run full deep technical analysis on the whole universe each cycle.

Target computational model:

    FULL UNIVERSE
    -> lightweight rank / return / velocity / volume snapshot

    Top-50 + strongest rank accelerators
    -> retain rank history and trajectory

    Top-20
    -> active radar
    -> RS / BTC-resilience / volume / internal Sonar / leader-state review

    Top-10
    -> visible primary leader board

    Top-4
    -> highest-priority leader set for bounded deeper FAST review

This preserves system load while increasing lead time.

### 20.3 Why Top-20 alone is not enough

Top-20 is useful for active monitoring, but rank memory should extend farther.

Example:

    coin A
    #48 -> #31 -> #18 -> #11

    coin B
    #6 -> #7 -> #10 -> #14

Coin A is strengthening.
Coin B is deteriorating.

Therefore:

    rank velocity
    > static rank alone

for early detection.

### 20.4 Rank-memory fields

Persist per symbol, where available:

    rank_current_1h
    rank_current_4h
    rank_current_24h

    rank_prev_1h
    rank_prev_4h
    rank_prev_24h

    rank_delta_1h
    rank_delta_4h
    rank_delta_24h

    rank_velocity_5m
    rank_velocity_15m
    rank_velocity_60m

    best_rank_1h_seen
    best_rank_4h_seen
    best_rank_24h_seen

    first_top50_at
    first_top20_at
    first_top10_at
    first_top4_at

    minutes_top50_to_top20
    minutes_top20_to_top10
    minutes_top10_to_top4

    gainer_state_1h
    gainer_state_4h

    NEW_GAINER
    GAINER_ACCELERATING
    GAINER_DECELERATING

All timestamps must be point-in-time and causal.

### 20.5 Top-50 Rank Memory

Top-50 is a memory / trajectory layer, not an entry lane.

Store:

    current rank
    prior rank
    rank delta
    trajectory
    time-in-top50
    best rank
    active pulse / decay

Candidates outside Top-20 can still become priority if rank acceleration is unusually strong.

Example:

    #47 -> #29 -> #18

may deserve more attention than:

    #8 -> #9 -> #12

### 20.6 Top-20 Active Radar

Top-20 receives lightweight enriched monitoring:

    RS vs BTC
    correction resilience
    RS slope
    volume acceleration
    taker / immediate flow where available
    internal Sonar state
    CoinSonar V2 corroboration
    BTC correction episode state
    support / reclaim summary
    anti-chase state

Top-20 is still not direct entry authority.

### 20.7 Top-10 Visible Board

Top-10 remains the concise operator-facing leader board.

A candidate does not need to be Top-10 to be detected or prepared.

Top-10 means:

    visible high-priority market leader

not:

    automatic BUY

### 20.8 Top-4 Priority Leaders

Top-4 can receive the most expensive bounded review where system cost matters.

Preferred use:

    deeper FAST qualification refresh
    immediate-flow refresh
    current resistance / room review
    active Sonar decision refresh

Still preserve:

    Top-4 + chase
    -> WAIT

    Top-4 + mature resistance
    -> WAIT

    Top-4 + weak RS
    -> WAIT

### 20.9 BTC-correction integration

During BTC_CORRECTION_ACTIVE:

    full universe rank memory
    + correction resilience

is more useful than Top-10 snapshot alone.

Target flow:

    BTC declines
    -> candidate survives better than BTC
    -> candidate stored in resilient cohort
    -> rank may still be #35 or #28

    BTC stabilizes
    -> #28 -> #19 -> #12
    -> RS slope improves
    -> flow activates
    -> internal Sonar arms

    #12 -> #7
    -> NEW_GAINER / GAINER_ACCELERATING
    -> stronger leader priority

This allows the system to see leadership forming before a late vertical Top-Gainer print.

### 20.10 Rank-acceleration priority

Add bounded priority evidence such as:

    RAPID_RANK_ACCELERATION
    ENTERED_TOP50
    ENTERED_TOP20
    ENTERED_TOP10
    ENTERED_TOP4
    RANK_PERSISTENCE
    RANK_DETERIORATION

Suggested priority semantics:

    large positive rank delta
    + correction resilience
    + improving RS
    -> priority rises

    rank high but deteriorating
    -> priority decays

Do not turn rank delta into direct entry authority.

### 20.11 Persistence and evaluation

Persist all rank transitions into the leader-rotation evaluation dataset defined in Section 19.

For each transition record:

    symbol
    btc_correction_episode_id
    observed_at
    prior_rank
    new_rank
    rank_delta
    rank_velocity
    correction_resilience_state
    internal_sonar_state
    CoinSonar V2 context
    generation state
    qualification state
    READY/PAPER state

Later evaluate:

    detected_before_top20
    detected_before_top10
    detected_before_top4
    minutes_lead_before_top20
    minutes_lead_before_top10
    minutes_lead_before_top4

and outcome checkpoints:

    +2%
    +4%
    +8%
    MFE
    MAE
    TP1-first
    invalidation-first

All post-selection outcomes remain:

    outcome_used_for_selection = false

### 20.12 False-positive / false-negative rank review

False positive example:

    #40 -> #12 quickly
    -> Sonar arms
    -> then immediate collapse
    -> evaluate whether rank velocity lacked persistence / flow / RS support

False negative example:

    #32 -> #18 -> #9
    -> system did not promote attention
    -> later +8%
    -> inspect whether Top-20 radar threshold or source freshness caused the miss

No automatic threshold relaxation from these reviews.

### 20.13 Session integration

The eight-session maximum-20-minute structure remains unchanged.

Add:

    S1
    -> audit existing full-universe rank source and rank-history availability

    S2
    -> define Top-50 memory / Top-20 radar contract

    S3
    -> integrate rank acceleration into generation priority only

    S4
    -> preserve normal canonical Entry / Qualification

    S5
    -> carry rank provenance into Signal Dev lineage

    S6
    -> replay Top50 -> Top20 -> Top10 -> Top4 transitions

    S7
    -> load / regression / no-future-leak validation

    S8
    -> activate persistence and canonical PAPER bridge after PASS

### 20.14 Acceptance

Required:

    full-universe rank calculation remains lightweight
    Top-50 memory does not trigger deep analysis for all symbols
    Top-20 radar increases early visibility
    Top-10 remains presentation/leader evidence
    Top-4 remains priority, not entry authority
    rank acceleration is causal
    rank deterioration reduces priority
    no future rank is consumed
    no Top-Gainer-only automatic Generation
    no anti-chase bypass
    no #865 gate bypass
    persistence captures transitions for later evaluation

## 21. FAST READY -> Sonar Decision Coverage / SONAR_DECISION_MISSING repair

### 21.1 Scope

Include the post-READY conversion defect where a valid FAST Canonical READY reaches Signal Dev PAPER but the FAST Strength-First gate cannot resolve an exact current Sonar decision.

Observed runtime class:

    Canonical READY / FAST generation exists
    -> Signal Dev FAST Strength-First gate
    -> SONAR_DECISION_MISSING
    -> PAPER suppressed

This belongs in PR #942 because the repair owns Sonar <-> canonical generation <-> PAPER lineage continuity.

It does not belong back in the completed Canonical READY starvation repair.

### 21.2 Current runtime controls

Freeze at implementation Session 1:

OGNUSDT — missing-decision positive fixture

Current Signal Dev rejection evidence includes multiple FAST generations with:

    SONAR_DECISION_MISSING
    decision_id = null
    decision_action = null
    gate_admitted = false

Examples currently observed:

    UG-f43f1750527c9787b6c1
    UG-ce9097f91c9ffd401743
    UG-ef6eabf2018bcc8a8c83
    UG-7b7d7c0104baa2331836

The Sonar decision snapshot itself is fresh enough to be evaluated, so the root cause must distinguish:

    symbol omitted from bounded Sonar allocation
    vs
    no active FAST Strength episode
    vs
    episode expired before READY
    vs
    pending-decision handoff missing
    vs
    exact identity mismatch
    vs
    legitimate no-decision state

Do not assume the fix before the authority trace proves which branch applies.

CITYUSDT — non-missing negative/control fixture

Current CITY FAST READY has an exact Sonar decision:

    decision_id = SD-1a87cb5c4d8fe119072a
    decision_action = WAIT_RECLAIM
    fast_strength_episode_id = FSI-259a4d65c228f3858bd6

and is currently suppressed for legitimate current-state reasons including:

    SONAR_NOT_ACTIONABLE
    SONAR_ACTION_NOT_ENTRY
    FAST_RS_NOT_STRONG
    FAST_CURRENT_LEADER_STRENGTH_MISSING
    FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN

Current Sonar also reports:

    WAIT_RECLAIM
    MATURE_ACTIVE_RESISTANCE_HARD_BLOCK

Therefore CITY must not be converted into PAPER merely because a READY exists.

This is an important control proving:

    missing decision repair
    !=
    force every FAST READY into a signal

### 21.3 Required authority trace

For every current FAST READY candidate, resolve:

    ready opportunity_id
    ready generation_id
    ready_at
    current FAST Strength episode
    strength episode_started_at
    current Sonar allocation membership
    Sonar qualification row
    Sonar decision row
    pending-decision registration
    Signal Dev FAST gate row
    final suppression/admission reason

The final status must be one of:

    EXACT_ACTIONABLE_DECISION
    EXACT_WAIT_DECISION
    DECISION_MISSING_NO_ACTIVE_STRENGTH
    DECISION_MISSING_ALLOCATION_GAP
    DECISION_MISSING_PENDING_HANDOFF_GAP
    DECISION_MISSING_IDENTITY_GAP
    DECISION_MISSING_STALE_EPISODE
    DECISION_MISSING_LEGITIMATE_NO_CURRENT_EPISODE

No unexplained generic SONAR_DECISION_MISSING is acceptable after closeout.

### 21.4 Pending-decision contract

PR #482 established bounded priority for FAST READY candidates waiting for a Sonar decision.

PR #942 must verify that the current runtime still preserves this behavior end-to-end.

Target:

    FAST Canonical READY
    + current eligible FAST Strength episode
    + no exact Sonar decision yet
    -> register exact pending-decision identity
    -> bounded Sonar priority on next cycle
    -> produce current decision
    -> re-evaluate FAST admission

Pending-decision identity must include at minimum:

    symbol
    opportunity_id
    generation_id
    ready_at
    fast_strength_episode_id

No symbol-only pending registration.

### 21.5 Fresh-generation rule

If the current FAST Strength episode starts after the READY freeze:

    old READY
    -> cannot bind to new episode
    -> require fresh generation / fresh canonical plan

Preserve PR #829.

Therefore a SONAR_DECISION_MISSING case may resolve in two different ways:

Case A — same causal episode, decision handoff missing

    same current strength episode
    + READY causally belongs to it
    + Sonar decision missing due handoff/allocation
    -> repair decision coverage
    -> same generation may continue if all identities remain valid

Case B — new strength episode after old READY

    READY predates current strength episode
    -> do not manufacture a decision for old plan
    -> PR #942 fresh-generation bridge creates/rearms a fresh generation
    -> normal canonical pipeline
    -> fresh READY
    -> current Sonar decision binding

### 21.6 Sonar allocation coverage

The Sonar bounded allocation must give priority to:

    exact current FAST READY pending decision
    exact fresh Sonar-generated generation approaching READY
    current leader/hot candidates
    fairness candidates

But capacity changes must remain bounded.

Do not solve missing decisions by making Sonar scan every deep candidate with expensive logic each cycle.

Required metric:

    ready_pending_decision_count
    pending_selected_count
    pending_deferred_count
    pending_decision_resolved_count
    median_cycles_to_decision
    p95_cycles_to_decision

### 21.7 Signal Dev admission semantics

After repair:

    current FAST READY
    + exact current strength episode
    + exact current Sonar decision
    + actionable DIRECT_ENTRY/BREAKOUT_CONFIRMATION
    + current RS / flow / resistance / anti-chase pass
    -> PAPER eligible

Whereas:

    current FAST READY
    + exact current Sonar WAIT_RECLAIM
    -> PAPER suppressed

and:

    old FAST READY
    + new strength episode
    -> fresh generation required

This preserves current-state authority.

### 21.8 Persistence / evaluation

Add decision-coverage events into the persistence dataset:

    FAST_READY_PENDING_SONAR
    FAST_READY_SELECTED_FOR_SONAR
    FAST_READY_DECISION_RESOLVED
    FAST_READY_DECISION_WAIT
    FAST_READY_DECISION_ACTIONABLE
    FAST_READY_DECISION_MISSING
    FAST_READY_REQUIRE_FRESH_GENERATION

Persist:

    opportunity_id
    generation_id
    ready_at
    strength_episode_id
    sonar_decision_id
    sonar_action
    cycles_waiting
    final admission result
    reason codes

Evaluate:

    % FAST READY with exact Sonar decision
    % actionable
    % legitimate WAIT
    % missing due no active strength
    % missing due allocation/handoff/identity
    median READY -> Sonar decision latency
    PAPER conversion after exact actionable decision

### 21.9 Session integration

Keep the same 8 sessions, maximum 20 minutes each.

Additions:

    S1
    -> freeze OGN missing-decision fixtures and CITY exact-WAIT control
    -> trace PR #482 pending-decision path in current main/runtime

    S2
    -> add exact decision-coverage / pending identity contract

    S3
    -> ensure fresh-generation bridge and pending decision share exact lineage

    S4
    -> verify no old READY is rebound to a new strength episode

    S5
    -> repair Signal Dev exact-decision consumption

    S6
    -> causal replay:
       OGN missing-decision class
       CITY WAIT_RECLAIM control
       old-READY/new-episode control
       actionable exact-decision positive case

    S7
    -> regression:
       missing decision rate
       duplicate decisions
       duplicate generations
       no forced-WAIT-to-signal conversion

    S8
    -> natural PAPER acceptance and decision-coverage metrics

### 21.10 Acceptance

Required:

    unexplained SONAR_DECISION_MISSING = 0
    exact current FAST READY decision coverage = attributable 100%
    legitimate WAIT decisions remain WAIT
    CITY-style WAIT_RECLAIM is not forced into PAPER
    OGN-style missing-decision root cause is explicitly classified/repaired
    old READY cannot bind to later strength episode
    fresh generation required when episode causality demands it
    duplicate Sonar decision identity = 0
    duplicate generation = 0
    duplicate PAPER signal = 0
    current-state revalidation preserved
    LIVE order remains disabled
