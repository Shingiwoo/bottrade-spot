# Spot V4 — Confluence Thesis Reconciler V1 — Session 5

Status: **SESSION 5 COMPLETE / RESEARCH SHADOW ONLY / NO RUNTIME DEPLOY**  
Date: **2026-10-07**

## 1. Objective

Session 5 combines already-normalized evidence semantically.

It does not add a new market-data producer, indicator, support/resistance engine,
flow engine, or strategy gate.

Existing owners remain:

- native HTF structure;
- Parent Thesis lifecycle;
- Lane Entry Timing;
- Final Qualification evidence;
- causal market context / relative strength;
- Binance Spot taker-flow evidence;
- Trendline20 adapter from Session 3;
- RSI/MACD momentum adapter from Session 4;
- Session-2 evidence reconciliation contract.

## 2. Implementation

New module:

    screener_v33/spot_v4/confluence_thesis_reconciler_v1.py

Model:

    SPOT_V4_CONFLUENCE_THESIS_RECONCILER_V1
    schema_version = 1.0.0
    decision_authority = RESEARCH_SHADOW_ONLY
    execution_effect = NONE

The resolver first validates all evidence through the Session-2 contract, then
applies deterministic semantic precedence rules.

It does not count CONFIRM versus CONTRADICT states and does not compute a
weighted score.

Frozen:

    score = null
    vote = null
    all_indicators_must_agree = false
    minimum_sufficient_confirmation = true

## 3. Thesis vocabulary

Session 5 supports:

    TREND_CONTINUATION
    PULLBACK_HEALTHY
    BOUNCE_DEVELOPING
    BOUNCE_CONFIRMING
    REACCELERATION_CONFIRMED
    CORRECTION_RISK
    TRENDLINE_BREAK
    FAILED_RECLAIM
    STRUCTURE_REVERSAL
    RANGE_NO_EDGE

A hard contract blocker is not converted into any bullish/bearish thesis.

Instead:

    resolver_status = UNRESOLVED_BLOCKING_CONFLICT
    thesis_state = null
    price_phase = UNRESOLVED

This preserves:

    missing/stale hard evidence != bearish evidence

## 4. Deterministic precedence

High-level precedence:

1. FAILED_RECLAIM
2. STRUCTURE_REVERSAL
3. CORRECTION_RISK
4. TRENDLINE_BREAK
5. REACCELERATION_CONFIRMED
6. BOUNCE_CONFIRMING
7. BOUNCE_DEVELOPING
8. PULLBACK_HEALTHY
9. TREND_CONTINUATION
10. RANGE_NO_EDGE

The order exists to prevent a lower-severity continuation interpretation from
overwriting explicit structural failure.

## 5. Example semantic rules

### PULLBACK_HEALTHY

Requires the existing side-relative evidence to show:

    HTF structure intact
    + no 1H/15M structural contradiction
    + valid trendline/support location
    + pullback contraction or 15M momentum cooling/developing

A bearish 5M momentum row alone does not invalidate the parent thesis.

### BOUNCE_DEVELOPING

Representative path:

    valid support/trendline location
    + 15M reclaim developing
    + 5M CHoCH/structure improving
    + participation not yet confirmed

Output includes the next evidence needed, such as:

    FLOW_OR_RVOL_EXPANSION
    15M_RECLAIM_CONFIRMATION
    ANTI_CHASE_AND_ROOM_EVIDENCE

### BOUNCE_CONFIRMING

Requires location + 15M reclaim/structure + 5M confirmation plus flow
participation, but may still require entry-quality evidence.

### REACCELERATION_CONFIRMED

Requires:

    15M reclaim/BOS/structure confirmation
    + 5M micro-HL/BOS/structure confirmation
    + flow confirmation
    + anti-chase / room entry-quality pass

This is still a shadow descriptive thesis. It does not create READY.

### CORRECTION_RISK

Requires the stronger conjunction:

    adverse trendline break
    + 1H or 15M structure damage
    + selling-flow expansion

A trendline break without the other evidence remains TRENDLINE_BREAK rather
than being escalated automatically to reversal.

### STRUCTURE_REVERSAL

Requires HTF structure contradiction plus 15M entry-structure contradiction.

### FAILED_RECLAIM

Has precedence when explicit failed-reclaim evidence is available.

The preserved Trendline20 engine still does not fabricate this event; a source
must actually provide it.

## 6. Conflict reporting

Every result exposes:

    confirmations
    contradictions
    developing_evidence
    neutral_evidence
    unavailable_evidence
    blocking_conflicts
    non_blocking_risks
    next_evidence_needed

Thus unresolved evidence remains visible instead of being hidden inside one
numeric confidence score.

Context contradiction remains non-blocking unless its source contract explicitly
owns a hard requirement.

## 7. Exact identity

Session 5 reuses Session-2 identity:

    opportunity_id
    generation_id
    market_context_id
    symbol
    lane
    side

Stronger identities are preserved when supplied:

    generation_instance_id
    entry_plan_id
    parent_thesis_id
    lane_entry_timing_id

No identity is fabricated.

## 8. Binance documentation check

Latest official Binance Spot market documentation was rechecked before Session
5. The Kline/Candlestick endpoint remains GET /api/v3/klines.

Session 5 introduces no Binance request, collector, order, authentication, or
exchange execution semantics. It consumes already-produced causal evidence.

    BINANCE_API_SEMANTICS_CHANGE_REQUIRED = NO

## 9. Validation

New deterministic fixture suite:

    tests/test_spot_v4_confluence_thesis_reconciler_v1.py

Coverage includes:

- exact planned thesis vocabulary;
- healthy pullback despite non-blocking 5M contradiction;
- bounce developing;
- bounce confirming;
- reacceleration confirmed;
- correction risk;
- standalone trendline break;
- failed reclaim precedence;
- structure reversal;
- hard blocker -> explicit unresolved state;
- context contradiction remains non-blocking;
- no score/vote/trading mutation authority;
- deterministic result independent of input ordering.

Combined targeted validation:

    Session-2 evidence contract tests = 14 PASS
    Session-3 Trendline adapter tests = 12 PASS
    Session-4 momentum adapter tests  =  4 PASS
    Session-5 thesis resolver tests   = 13 PASS

    TOTAL = 43 PASS
    FAILED = 0

Python compilation of the resolver also passed.

The host still does not have the pytest package installed; no package was
installed. Test bodies were executed with the same compatibility runner used in
earlier sessions.

## 10. Safety

    RUNTIME_DEPLOY = NO
    STRATEGY_MUTATION = NO
    PROFILE_MUTATION = NO
    ENTRY_MUTATION = NO
    INVALIDATION_MUTATION = NO
    TARGET_MUTATION = NO
    READY_MUTATION = NO
    PAPER_MUTATION = NO
    TELEGRAM_MUTATION = NO
    BE_MUTATION = NO
    LIVE_ORDER_CHANGE = NO
    NEW_SCHEDULER = NO

## 11. Session result

    FINAL_STATUS = PASS_SESSION5_SHADOW_THESIS_RECONCILER

## 12. Next allowed session

Session 6 only:

    historical causal validation

Replay known positive and negative fixtures and measure thesis transitions,
false-continuation / false-correction behavior, bounce latency, trendline
break/reclaim behavior, and 15M/5M timing.

Do not tune thresholds after reading outcomes.
