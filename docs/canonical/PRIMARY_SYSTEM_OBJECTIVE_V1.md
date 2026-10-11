# BOTTRADE-SPOT Primary System Objective V1

Status: **CANONICAL_ACTIVE / PROGRAM PRIORITY P0**
Version: **1.0.0**
Date: **2026-10-02**
Repository: `Shingiwoo/bottrade-spot`

**Final architecture fixed as of 2026-10-09:**
[FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md](FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md).
Research and subsequent work must complete/optimize the **existing** components,
not add new ones. The objective, metrics, evidence review gates and current
canonical authorities are otherwise unchanged.


## 1. Purpose

This document defines the **first objective the current system must achieve**.

BOTTRADE-SPOT is not complete merely because it produces many signals, collects
large research datasets, or keeps all observers technically healthy.

The system objective is:

> **Detect useful market opportunity early enough, decide whether it is worth
> trading, create a complete realistic immutable trade plan, and continuously
> measure whether BS is capturing the move efficiently enough to justify the
> rule that produced the decision.**

The intended end-to-end loop is:

```text
MARKET EVIDENCE
      ↓
EARLY OPPORTUNITY
      ↓
MARKET / WINDOW DECISION
      ↓
COIN SELECTION
      ↓
ENTRY NOW / WAIT / SKIP
      ↓
EXPECTED REMAINING MOVE
      ↓
REALISTIC CAPTURE
      ↓
STRATEGY + PROFILE
      ↓
ENTRY / INVALIDATION / TARGET / EXIT
      ↓
CANONICAL READY
      ↓
IMMUTABLE BS PLAN
      ↓
BE EXECUTION OR OPERATOR ACTION
      ↓
ACTUAL OUTCOME / CAPTURE
      ↓
RESEARCH REVIEW
      ↓
PROMOTE / REPAIR / KEEP UNTIL DECLARED GATE / RETIRE
      ↓
BETTER BS DECISION
```

Research and observability exist to improve this loop. They are not independent
end goals.

## 2. Non-negotiable system boundary

```text
MARKET INTELLIGENCE / SENSORS
= normalized evidence about what is happening

BOTTRADE-SPOT / BS
= decides whether the market is tradable
= decides which coin is worth trading
= decides when the trade plan is valid
= estimates expected remaining move / realistic capture
= creates the complete immutable trade plan

BOTTRADE-EXECUTE / BE
= executes an already-approved immutable BS plan

WEB UI
= read-only operator decision support

ACCOUNT INTELLIGENCE
= read-only actual capital / fill / fee / cash-flow / capture measurement
```

No MI, UI, research, or Account Intelligence component receives READY or
execution authority merely by supplying evidence.

## 3. Seven questions BS must answer

The current first objective is reached only when BS can answer, causally and
with explicit evidence:

```text
1. MARKET LAYAK?
2. KAPAN WINDOW TERBAIK?
3. COIN MANA?
4. ENTRY SEKARANG / TUNGGU / SKIP?
5. BERAPA EXPECTED REMAINING MOVE?
6. BERAPA REALISTIC CAPTURE?
7. DI MANA INVALIDATION, TARGET, DAN EXIT POLICY?
```

These questions map to the canonical pipeline in
`docs/canonical/SYSTEM_CONTRACT.md`.

## 4. Primary success criteria

The primary KPI is **not signal count**.

A system or research change is useful when it improves one or more of:

```text
EARLIER
- first-visible opportunity quality
- detection lead time
- operator/BS visibility latency

BETTER
- precision
- false-positive reduction
- false-negative reduction
- correct market / coin / strategy selection

MORE CAPTURABLE
- remaining move from proposed entry
- expected move calibration
- realistic capture
- target-depth fit

SAFER
- MAE
- structural invalidation quality
- anti-chase quality
- room / resistance quality

FASTER CAPITAL
- time-to-threshold
- time-to-profit
- holding efficiency
- capital recycling

MORE REAL
- actual capture efficiency
- entry latency
- exit efficiency
- realized result after costs
- net withdrawable profit
```

The current business objective of assessing whether approximately IDR 9M–10M
working capital can support approximately IDR 7M/month net withdrawable profit
remains **observational**, not guaranteed and not a reason to force trades.

## 5. Lane capture objective

New design and calibration must use
`docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`:

```text
FAST
~2–12h
target capture objective ~+4% to +10%

MEDIUM
~1–2d
target capture objective ~+20% to +40%

SWING
<=~7d
target capture objective ~+50% to +100%+
```

These are business calibration objectives, not guaranteed returns, fixed TP
prices, or permission to infer Lane from future outcomes.

The important quantity for a new decision is **causal remaining move from the
proposed entry**, not only how far the coin has already moved.

## 6. Research exists to change a decision

Every active observation/research program must identify the canonical or
business decision it is intended to improve.

A research program without a defined decision target must not remain an
open-ended collector.

Minimum research closure contract:

```text
BUSINESS_QUESTION
DECISION_TARGET
INDEPENDENT_UNIT
CAUSAL_INPUT_BOUNDARY
PRIMARY_METRIC
NEGATIVE_CONTROL
MATURITY_GATE
REVIEW_TRIGGER
PROMOTION_CONDITION
REPAIR_CONDITION
RETIRE_CONDITION
MAX_OBSERVATION_HORIZON_OR_EXPLICIT_OPEN_ENDED_REASON
AUTHORITY_BOUNDARY
```

Allowed lifecycle result after review:

```text
PROMOTE_CANDIDATE
REPAIR
KEEP_COLLECTING_UNTIL_DECLARED_GATE
RETIRE
CONSOLIDATE_WITH_EXISTING_RESEARCH
```

`KEEP_COLLECTING` without a declared gate or review boundary is not a valid
terminal state.

## 7. Current active research → decision target

| Evidence / research | Decision target |
|---|---|
| Early Evidence / SEB | detect useful movers earlier and reduce visibility latency without bypassing BS |
| FAST False Negative | determine whether misses come from bad filtering, stale entry geometry, or missing requalification |
| FAST Admission Forward Quality | evaluate admission precision before changing admission policy |
| A2 Multi-Horizon Outcome | calibrate move path, MFE/MAE, horizon and time-to-threshold |
| A3.2 Expected Move | estimate causal remaining move / realistic capture by supported cell |
| Consumed Plan Requalification | determine whether a fresh second-leg plan after consumed geometry has independent edge |
| Primary vs Repeat Requalification | determine whether repeated retries from one immutable baseline should be limited, repaired, or retired |
| R4 Exact Forward Outcome | provide exact plan-level TP1_FIRST / STOP_FIRST ground truth |
| R4.1 Target/Profile | calibrate target depth and profile-specific capture behavior |
| R5 Forward Promotion Cohort | decide whether a rule is ready for promotion, needs repair, or must remain out of canonical BS |
| MI breadth / cross-sectional intelligence | improve market tradability, market-state and dynamic-window evidence |
| Persistent density / wall lifecycle | improve causal room, acceptance and liquidity context after validation |
| Account Intelligence / BS capture attribution | measure actual capital result and actual capture efficiency without changing BS automatically |

This table does not promote any research into trading authority.

## 8. Promotion destination

Research must ultimately converge into one of the canonical BS decisions:

```text
MARKET CONTEXT
LANE
STRATEGY FAMILY
PROFILE
CAUSAL STRUCTURE
ENTRY PLAN
FINAL QUALIFICATION
TARGET / EXIT PROFILE
CANONICAL READY
```

Or it must be retired/consolidated.

A healthy research producer is not automatically valuable merely because it is
`FRESH` or has a large sample.

## 9. Observation and outcome discipline

Research must preserve causal identity and independence.

At minimum:

```text
no future outcome in decision features
no symbol-only join when opportunity/generation identity exists
no duplicate downstream rows counted as independent opportunities
no historical relabeling after outcome
no synthetic missing evidence
no same-cohort threshold tuning and validation
no automatic promotion
```

Outcome evidence may inform a later review, but it may not rewrite the frozen
decision-time record.

## 10. Operator product objective

The operator should not need to inspect every research artifact manually.

Validated evidence should eventually improve:

```text
LIVE ROOT
  → discovery / prioritization

TRADE DECISION BOARD
  → actionable state

ROTATION CANDIDATES
  → broader opportunity pool

CANDIDATE WORKSPACE
  → focused single-symbol analysis

CANDIDATE DETAIL
  → current condition
  → early evidence
  → actionability
  → next condition
  → real BS plan only when one exists
```

UI remains presentation-only and must not synthesize a plan.

## 11. End-state measurement

The long-term closed loop is:

```text
BS first-visible opportunity
→ BS opportunity / generation
→ immutable BS plan
→ execution / actual fill when applicable
→ actual exit
→ available forward move
→ BS expected move
→ BS realistic capture
→ actual captured move
→ capture efficiency
→ realized result after costs
```

This is why the planned Binance Read-Only Account Intelligence plane is
separate but strategically important: it closes the measurement loop without
giving account telemetry trading authority.

Additional owner-approved implementation plan (documentation only): docs/plans/SPOT_V4_EIGHT_STAGE_FOURTEEN_PATTERN_THREE_LANE_LIFECYCLE_ROADMAP_20261011.md. Integrates 8-stage SOP V2.1 lifecycle, 14 observable chart patterns and 3 existing FAST/MEDIUM/SWING lane hypotheses. Canonical objective and runtime authorities remain unchanged.

Implementation roadmap:

`docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## 12. Current program priority

Until this objective is materially achieved, engineering and research work
should be prioritized in this order:

```text
P0  protect causal / authority / runtime integrity

P1  earlier useful detection and visibility
P2  better opportunity and entry selection
P3  causal expected remaining move / realistic capture
P4  strategy/profile/target/exit calibration
P5  independent forward validation and promotion/repair/retirement
P6  actual account capture / capital-efficiency measurement
P7  presentation refinement that helps the operator use the above
```

UI work may proceed in parallel when it improves operator use, but presentation
must not displace unresolved BS decision-quality work.

## 13. Relationship to canonical change control

This objective does not itself alter trading authority.

Any research result that proposes a trading-semantic change must still pass:

```text
HYPOTHESIS
→ RESEARCH
→ QUALIFIED_RESEARCH
→ INDEPENDENT_HOLDOUT
→ FORWARD_VALIDATION
→ PROMOTION_CANDIDATE
→ CANONICAL_PENDING
→ CANONICAL_ACTIVE
```

as defined in `docs/canonical/CHANGE_CONTROL.md`.

## 14. Authority declaration

```text
DOCUMENTATION_CHANGE       = YES
PRIMARY_PROGRAM_OBJECTIVE  = YES

CANONICAL_TRADING_RULE_CHANGE = NO
RUNTIME_SOURCE_CHANGE         = NO
SCHEDULER_CHANGE              = NO
SERVICE_RESTART               = NO
READY_CHANGE                  = NO
PAPER_CHANGE                  = NO
TELEGRAM_CHANGE               = NO
BE_CHANGE                     = NO
LIVE_ORDER_CHANGE             = NO
AUTOMATIC_PROMOTION           = NO
```
