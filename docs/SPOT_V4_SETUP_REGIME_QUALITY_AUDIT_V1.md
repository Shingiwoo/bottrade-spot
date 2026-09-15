# SPOT V4 Setup / Regime Quality Audit V1

**Status:** `STRUCTURE AUDIT COMPLETE / RESEARCH DESIGN READY / IMPLEMENTATION NOT STARTED`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline reviewed:** `main@9411512607a6e5dac8f08a1e6764c74882b6e440`

**Frozen PAPER runtime reviewed:** `/home/coin_screener_v4_0_0_rc1_1`

**Date:** 2026-09-15

**Parent research:**

- `docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md`
- `docs/SPOT_V4_FULL_HISTORY_CAUSAL_REPLAY_V1.md`
- `docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md`
- `docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md`

---

## 1. Why this audit exists

The corrected full-history causal replay established that the documented entry architecture has positive aggregate edge, especially for continuation, but the result is strongly regime-dependent.

Corrected full-history benchmark:

```text
baseline entries = 3,465
Initial          = 1,338
Continuation     = 2,127
qualified reentry = 98
```

Under the strongest frozen benchmark allocation (`30/30/40`):

```text
overall PF                 = 1.331
overall expectancy         = +0.3448% / attempt
10bps/side sensitivity net = +501.793 pct-points
```

However the temporal shards were materially unstable:

```text
Aug-13..20 fee-sensitive = +885.347
Aug-21..27               =  -14.788
Aug-28..Sep-03           = -177.099
Sep-04..09               =   +6.743
Sep-10..14               = -198.410
```

Therefore the next defect is not simply “find another trigger”.

The missing layer is:

```text
STRUCTURE VALID
        ↓
SETUP / REGIME QUALITY
        ↓
ENTRY QUALITY
        ↓
MARKET QUALITY
        ↓
READY
```

This audit identifies which existing modules already own those responsibilities, which evidence can be reused, and where a new decision layer may be inserted without building a parallel strategy engine.

---

## 2. Ownership boundary remains unchanged

```text
BOTTRADE-SPOT (BS)
  decides whether an opportunity is worth trading
  decides strategy / mode / entry archetype
  decides setup / regime quality
  decides entry + structural SL + targets
  decides exit profile / runner intent
  emits complete immutable plan

BOTTRADE-EXECUTE (BE)
  executes the BS plan against the exchange
  handles quantity/tick/min-notional constraints
  handles partial fills / retries / replacement mechanics
  executes partial exits / stop movement / trailing exactly as authorized
  does not choose strategy, setup quality or market regime
```

Setup/regime quality therefore belongs in BS before canonical READY.

It must not be moved into BE.

---

## 3. Current operational truth

Git architecture still declares:

```text
ACTIVE_STRATEGY = 4.0.0-rc1-paper
ACTIVE_RUNTIME  = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE  = PAPER_ONLY
LIVE_TRADING    = false
BLOCK_LIVE_ORDER= true
```

The active runtime is a frozen snapshot. The mutable VPS repository `/home/bottrade-spot-sync` is not the runtime source.

At audit time the mutable workspace remained on the older preparation branch:

```text
branch = fix/spot-v4-macro-scalp-observer-rejection-v1
HEAD   = 60c03802a105...
clean  = true
```

No `git pull` or in-place runtime mutation was performed by this audit.

---

## 4. Binance primary-source constraints rechecked

The latest Binance Developer documentation was rechecked before defining ownership.

Relevant current Spot semantics remain:

```text
exchangeInfo
  = trading rules / symbol metadata / filters

PRICE_FILTER
  = min/max price + tick size

LOT_SIZE
  = min/max quantity + step size

MIN_NOTIONAL / NOTIONAL
  = order notional constraints

kline
  = executed OHLCV-derived candle data

bookTicker / depth
  = executable best bid/ask / order-book liquidity state
```

Current Spot glossary also preserves the distinction:

```text
TRADING = normal tradable state
HALT    = trading unavailable; market data may still be generated
```

Implication for BS quality architecture:

- structural/regime evidence comes from causal closed market data;
- exchange tradability/filter constraints remain a separate market/execution-quality concern;
- a symbol producing market data is not automatically tradable;
- historical replay must not invent historical order-book depth or spread when those snapshots were not recorded.

---

## 5. Owner map found in existing code

| Responsibility | Existing component | Audit verdict |
|---|---|---|
| Exchange tradability / live quote sanity | `market_guard.py` | KEEP as market-quality owner |
| Universe liquidity / volume / spread promotion | `admission.py` | KEEP as universe/admission owner |
| Generation structure / trigger / risk / SMC / freshness | `generation_rearm_v2.py` | KEEP semantics, but do not turn it into an ad-hoc regime engine |
| Ex-ante pre-READY feature export | `pre_ready_quality_export_v1.py` | REUSE as feature/evidence adapter |
| Historical movement calibration | `spot_v4/calibration.py` | REUSE concepts; never fit inside live decision cycle |
| Diagnostic pre-pump quality / WAIT_RETEST semantics | `pre_pump_structure.py` | REUSE selected semantics only; not universal owner |
| Gainer persistence | `gainer_persistence.py` | FEATURE INPUT only |
| Discovery / leader rotation | `leader_rotation.py` | DISCOVERY INPUT only |
| Strategy Matrix / macro / relative-strength taxonomy | `strategy_matrix_shadow.py` | FEATURE/TAXONOMY INPUT only |
| Forward BTC/relative-strength/USDT.D context | `spot_v4_macro_context_shadow_v1.py` | REGIME FEATURE source, research-only |
| Pre-READY quality + exact READY/outcome consumer | `spot_v4_candidate_quality_mi_forward_shadow_v1_1.py` | REUSE identity/data-plane contract; current READY outcome join insufficient |
| Never-READY forward outcomes | `spot_v4_never_ready_forward_outcome_tracker_v1.py` | REUSE as independent outcome evidence |
| Final strategy qualification observer | `spot_v4_final_qualification_v1` | NOT CURRENT OWNER; currently integrity-failed/no decisions |
| Latest isolated incremental owner harness | `incremental_generation_owner_cycle.py` on Git main | Preferred shadow integration harness after policy validation |

No existing component should be replaced merely because a new quality policy is needed.

---

## 6. `pre_ready_quality_export_v1.py` is already the correct ex-ante feature boundary

This module is explicitly research-only and consumes facts already calculated by the canonical owner cycle.

It performs:

```text
MARKET_FETCH             = NO
INDICATOR_RECOMPUTATION  = NO
READY_MUTATION           = NO
RANKING_MUTATION         = NO
EXECUTION_EFFECT         = NONE
TELEGRAM_EFFECT          = NONE
```

Exported feature classes include:

```text
risk / reward / RR
EMA13 hold 5M / 15M
local chase / chase utilization
volume acceleration
opposing-volume contraction
structure_valid
trigger_valid
higher_low_present
support maturity / source / timeframe
mode risk-cap status
SMC direction / structure / execution-readiness scores
room/open-room observations
```

That is close to the feature surface required for a setup-quality gate.

### Runtime evidence available at audit time

Direct audit of the frozen runtime records found:

```text
pre-ready snapshots       = 2,163
unique generations        = 2,156
first exported timestamp  = 2026-08-23T17:29:59.999Z
last exported timestamp   = 2026-09-15T04:29:59.999Z

V4_BLOCKED_CURRENT_GENERATION = 2,035
V4_ARMED                      =   101
V4_READY_STALE_NOT_FROZEN     =    27

INCREMENTAL_REPLAY         = 1,519
FULL_REPLAY_FALLBACK       =   644
```

Core feature coverage is strong for EMA hold, chase, volume acceleration, structure, trigger, support, SMC and open-room fields.

Risk/reward/RR geometry is available on 1,790 / 2,163 records.

### Important contamination from old room semantics

The current export also exposes old room fields. Audit evidence shows:

```text
ROOM_INVALID_CURRENT_GENERATION = 1,561 blocker occurrences
ROOM_PCT_REQUIRED               =   836
```

Current research has already established:

```text
TP1 minimum +4%
!=
resistance room minimum +4%
```

Therefore old `room_pct`, `room_minimum_pct`, `room_headroom_pct` and derived room blocker labels must **not** be used blindly as quality labels in the next calibration.

Before production use, the semantic split must be explicit:

```text
tp1_distance_pct
active_resistance_distance_pct
room/target geometry state
```

A quality model trained directly on the old room blocker would learn an obsolete policy artifact.

---

## 7. Existing blocker frequency explains why “blocked” cannot be treated as a negative label

Top runtime pre-READY blockers included:

```text
ROOM_INVALID_CURRENT_GENERATION       1,561
TRIGGER_CONFIRMATION_REQUIRED         1,316
ROOM_PCT_REQUIRED                       836
SMC_DIRECTION_REVALIDATION_REQUIRED     373
SUPPORT_REVALIDATION_REQUIRED           341
SUPPORT_MATURITY_REQUIRED               341
RISK_GEOMETRY_REVALIDATION_REQUIRED     341
STOP_SAFETY_REVALIDATION_REQUIRED       341
ANTI_CHASE_REVALIDATION_REQUIRED        212
```

Several of these represent “not ready yet”, not “bad future trade”.

Therefore:

```text
V4_BLOCKED_CURRENT_GENERATION
```

must not become a supervised loser label.

The correct labels must come from independent future outcome tracking, while the candidate state remains an input/context field only.

---

## 8. CQMI V1.1 is a useful identity firewall, not yet the required quality calibrator

`SPOT_V4_CANDIDATE_QUALITY_MI_FORWARD_SHADOW_V1_1` already enforces important causal boundaries:

```text
PRE_READY identity
  candidate_key + symbol + generation_id

READY link
  exact symbol + generation_id

MI join
  exact READY signal_id only

fuzzy symbol-only/time-window join
  FORBIDDEN

outcome before READY
  unavailable
```

Its latest autonomous summary near audit time contained approximately:

```text
pre-ready snapshots = 2,162
unique generations  = 2,155
READY links          = 0
outcome overlays     = 0
```

This means CQMI V1.1 currently cannot answer the most important question:

> Which blocked/armed candidates would have been good trades even if canonical READY never occurred?

So CQMI identity semantics should be reused, but its READY-only outcome path cannot be the sole quality-training source.

---

## 9. Never-READY forward tracker already solves part of that denominator problem

`SPOT_V4_NEVER_READY_FORWARD_OUTCOME_TRACKER_V1` exists specifically to track pre-READY opportunities independently of canonical settlement.

Its latest frozen summary from the existing cohort recorded:

```text
opportunities        = 535
forward eligible     = 433
finalized            = 370
incomplete geometry  = 91

TP1_FIRST            = 81
INVALID_FIRST        = 305
AMBIGUOUS invalid/entry same candle = 30
INVALID_BEFORE_ENTRY = 13
entry not touched / horizon expired = 11
```

It explicitly forbids outcome-selection feedback into the candidate freeze.

This is the correct pattern for quality research:

```text
freeze ex-ante candidate/features first
        ↓
observe independent future path later
        ↓
join by immutable identity
        ↓
calibrate only after outcome matures
```

The limitation is coverage: its existing cohort does not cover the whole corrected Aug-13..Sep-14 full-history strategy replay.

The next research dataset should therefore reproduce this contract over the corrected 3,465-entry causal history rather than trying to infer quality from READY-only settlements.

---

## 10. `MovementBucketCalibrator` is the closest existing regime-quality engine

`spot_v4/calibration.py` is explicitly audit-only.

It already groups evidence hierarchically:

```text
L1_SETUP
  setup

L2_SETUP_LANE
  setup + lane

L3_PLUS_REGIME
  setup + lane + market_regime

L4_PLUS_LOCATION_FRESHNESS
  + HTF location
  + trigger freshness

L5_PLUS_PRIOR_MOVE
  + prior move consumed
```

It also already implements sample-size fallback/backoff and descriptive states such as:

```text
WATCH_ONLY
LATE_MOVE_CONSUMED
LOW_EXPECTED_MOVE
HIGH_CONFIDENCE
NORMAL
```

This is materially aligned with the new full-history diagnosis.

### Critical constraint

`fit()` consumes retrospective outcome/movement fields.

Therefore the calibrator itself must never be trained/re-fit inside the live PAPER cycle.

Correct use:

```text
historical TRAIN cohort
        ↓
fit audit calibrator
        ↓
freeze versioned policy / cell artifact
        ↓
future TEST cohort receives annotation only
```

Incorrect use:

```text
current candidate
→ include its future outcome in the same calibration
→ immediately decide current candidate
```

That would be leakage.

---

## 11. `generation_rearm_v2.py` is not the right place to invent the regime model

Current rearm already owns revalidation of:

```text
fresh structure / fresh base or HL
EMA13 hold
continuation acceptance
trigger
support / maturity
risk geometry
stop safety
SMC
market guard
freshness
anti-chase
CVD recovery
```

These are generation validity and execution-quality checks.

It does **not** currently own a calibrated setup/regime expectation layer.

Adding several historical thresholds directly into this file would mix two responsibilities:

```text
"is current generation structurally/execution-valid?"
vs
"does this type of setup historically have enough edge in this regime?"
```

The new quality policy should be a bounded input to generation promotion, not a collection of new hard-coded conditions scattered through rearm.

Also, `generation_rearm_v2.py` still participates in the old `MIN_ROOM_PCT=4.0` semantics. That must be repaired separately when implementation starts; it should not contaminate the quality-policy experiment.

---

## 12. `admission.py` and `market_guard.py` must remain separate

### `market_guard.py`

Correctly owns real-time tradability/executability facts such as:

```text
TRADING status
Spot allowed
quote asset
required order type support
positive/non-crossed best bid/ask
positive bid/ask quantity
ticker freshness
frame freshness
```

### `admission.py`

Owns universe/admission characteristics including:

```text
24h quote volume
volume quantiles
trade count
spread constraints
promotion liquidity requirements
```

These answer:

```text
"can/should this market be admitted and executed?"
```

They should not be made responsible for:

```text
"does this particular structural setup have sufficient expectancy in the current regime?"
```

The existing separation is correct and should be preserved.

---

## 13. Other reusable quality/context inputs

### `pre_pump_structure.py`

Contains useful behavior semantics:

```text
WATCH
WAIT_RETEST
quality-improvable state
support maturity
anti-chase
premium-zone retest
SMC execution readiness
post-pump / resistance context
```

But it is tied to a diagnostic/pre-pump lane and inherited older room assumptions. Reuse selected concepts, not the module as the universal owner.

### `gainer_persistence.py`

Useful ex-ante persistence evidence:

```text
consecutive scans
rank persistence
change acceleration
price-return since prior scan
scan gaps
```

Feature only; no READY authority.

### `leader_rotation.py`

Useful discovery context:

```text
TOP_GAINER
SCAN_ACCELERATION
EARLY_MOMENTUM
VOLUME_ROTATION
NEAR_24H_HIGH
REVERSAL
```

Discovery owner only. A leader label must not become automatic READY.

### `strategy_matrix_shadow.py`

Already exposes causal taxonomy/context such as:

```text
FAST / MEDIUM / SWING
BREAKOUT / PULLBACK / MOMENTUM / TREND_FOLLOWING / REVERSAL
BTC context
coin 15M/1H/4H returns
relative strength vs BTC
EMA persistence
USDT.D / macro regime context when available
```

These are suitable setup/regime inputs, but Strategy Matrix remains research-only and must not bypass the canonical owner.

### `spot_v4_macro_context_shadow_v1.py`

Provides forward-only context at detection time:

```text
BTC 15M / 1H / 4H return
BTC EMA state
BTC distance from local high
BTC 1H volatility / stress state
coin 15M / 1H / 4H return
coin relative strength vs BTC
USDT.D proxy level / EMA / deltas
```

This is a promising regime feature source because its contract is explicitly forward-only and outcome feedback is forbidden.

Provider/source fallback for the USDT.D proxy is source-labelled and pinned per cohort; any future policy must preserve that provenance rather than silently combining providers.

---

## 14. Existing final-qualification observer is not a usable owner today

Runtime `SPOT_V4_FINAL_QUALIFICATION_V1` currently reports:

```text
status    = INTEGRITY_FAIL
route_count = 0
decisions   = []
```

with integrity failures upstream in P4/acceptance evidence.

Therefore it is not a valid insertion point for the new regime-quality policy today.

The audit must not interpret the existence of a “final qualification” module as evidence that the quality problem is solved.

---

## 15. Latest Git already contains the safest shadow-owner harness

Latest `main` contains:

```text
screener_v33/spot_v4/incremental_generation_owner_cycle.py
```

Its contract is explicitly:

```text
PRODUCTION_INSTALLED = false
LIVE_OWNER           = false
EXECUTION_EFFECT     = ISOLATED_RESEARCH_OWNER_CANDIDATE
```

It reuses existing live fetch/detection/owner primitives but writes isolated research checkpoints only.

It explicitly leaves unchanged:

```text
strategy qualification
risk
room
SMC
anti-chase
freshness
scheduler
paper freeze / settlement
Telegram
live orders
```

This file is **not present in the frozen runtime snapshot**, which is expected because Git main is ahead of that frozen runtime.

For the next quality experiment this is preferable to patching the active runtime owner directly.

---

## 16. Recommended minimal-change architecture

Do not create another parallel screener.

Use the existing owner and place one bounded quality contract between structural/execution validity and canonical promotion:

```text
EXISTING DISCOVERY / ADMISSION
        ↓
15M STRUCTURAL OWNER
        ↓
5M EXECUTION / ENTRY ARCHETYPE
        ↓
EXISTING PRE-READY QUALITY FEATURES
        ↓
SETUP_REGIME_QUALITY_POLICY_V1
        ↓
PASS / WATCH / WAIT_RETEST / SKIP
        ↓
EXISTING ENTRY PLANNER
        ↓
MARKET GUARD
        ↓
CANONICAL PAPER READY
```

Conceptually:

```text
structure layer
  asks: is the setup causally valid?

quality policy
  asks: is this valid setup worth trading in this regime/state?

market guard
  asks: is the instrument executable now?
```

Those responsibilities must stay distinct.

---

## 17. Proposed quality policy contract

Working research name:

```text
SPOT_V4_SETUP_REGIME_QUALITY_POLICY_V1
```

Input must be causal and frozen before outcome.

Recommended small interpretable feature groups:

```text
A. SETUP IDENTITY
   entry type / archetype
   strategy family
   mode / lane

B. STRUCTURE / EXECUTION QUALITY
   15M owner state
   trigger freshness
   support maturity
   risk geometry
   anti-chase / prior move consumed
   SMC direction/readiness

C. REGIME CONTEXT
   BTC stress / 1H / 4H direction
   coin relative strength vs BTC
   macro regime / USDT.D context when causally available

D. PERSISTENCE
   EMA hold
   scan/rank persistence
   volume acceleration

E. LOCATION
   active resistance / HTF location
   without reintroducing the obsolete TP1=room coupling
```

Avoid a large black-box feature surface in V1.

The full-history defect is temporal instability; the first quality policy should be interpretable enough to explain why a setup was passed, delayed or skipped.

---

## 18. Decision semantics

The quality policy should not be only binary.

Recommended states:

```text
PASS
  enough ex-ante evidence; continue normal promotion

WATCH
  sample/evidence insufficient; do not promote yet

WAIT_RETEST
  structural thesis remains valid but entry quality is currently late/stretched

SKIP_CURRENT_GENERATION
  causal quality is poor enough that this generation should not consume capital
```

`SKIP_CURRENT_GENERATION` must remain generation-scoped.

It must not kill the entire lineage unless independent structural thesis invalidation occurs.

---

## 19. Mandatory temporal validation before implementation

The next test must be walk-forward, not same-cohort optimization.

Use the corrected causal-history periods already established by the full-history replay.

Minimum validation design:

```text
TRAIN A
Aug-13..20
        ↓ freeze policy
TEST B
Aug-21..27

TRAIN A+B
        ↓ freeze new version
TEST C
Aug-28..Sep-03

TRAIN A+B+C
        ↓ freeze new version
TEST D
Sep-04..09

TRAIN A+B+C+D
        ↓ freeze new version
TEST E
Sep-10..14
```

For every test period:

```text
NO threshold tuning using that test period
NO outcome field in decision input
NO future universe membership
NO future candle/pivot leakage
NO fitting on the row being evaluated
```

The existing `MovementBucketCalibrator.fit(..., fit_before=...)` semantics are suitable for this pattern, but the final policy artifact must be immutable for each forward segment.

---

## 20. Outcome and scoring requirements

Do not optimize only hit-rate.

The full-history work showed that many losses can still coexist with positive expectancy if winners are materially larger.

Primary evaluation therefore needs:

```text
fee-sensitive net expectancy
profit factor
trade count / coverage
Initial vs Continuation contribution
bad-regime loss reduction
major-mover / continuation recall
SL-first then later continuation count
consecutive-loss / concentration diagnostics
```

The candidate policy is useful only if it improves economic quality **out of sample** without simply deleting nearly all trades or systematically removing the large movers that pay for losses.

No production threshold is frozen by this audit.

---

## 21. How outcome labels should be built

Quality research requires two denominator classes:

```text
A. candidates that eventually became canonical READY
B. candidates that never became READY
```

READY settlement alone is insufficient because it creates survivorship/selection bias.

Recommended data join:

```text
pre_ready_quality_export candidate
        ↓ exact candidate/generation identity
independent 24h forward path
        ↓
TP1 first / invalid first / unresolved / ambiguous
+ realized exit-policy economics where applicable
```

Existing CQMI exact identity contracts and Never-READY tracker semantics should be reused.

For the corrected full-history replay, equivalent ex-ante feature snapshots may need causal reconstruction because PQR export begins only on Aug-23 and therefore cannot cover the whole Aug-13..Sep-14 sample directly.

Any reconstructed historical feature must follow the same closed-candle semantics and be version-labelled as replay evidence, not silently mixed with native forward PQR records.

---

## 22. Important data limitations found

1. Native PQR forward export starts around Aug-23, so it cannot cover the strongest Aug-13..20 regime directly.
2. CQMI V1.1 currently has no exact READY links/outcomes in its latest state, so it cannot by itself train the policy.
3. The Never-READY tracker has useful independent outcomes but only a bounded earlier cohort.
4. Old room fields are semantically contaminated by the now-rejected `MIN_ROOM_PCT=4%` coupling.
5. Historical order-book depth/spread is not available for all replay points and must not be fabricated.
6. Rise Profile labels are not validated as a major-mover selector and must not be used as a shortcut regime target.

These are data-contract constraints, not reasons to loosen causality.

---

## 23. What must NOT be done

```text
DO NOT:
- put regime-quality logic in BE;
- replace market_guard with a strategy-quality scorer;
- make admission.py decide structural expectancy;
- fit MovementBucketCalibrator inside the live cycle;
- use the same test cohort to choose thresholds and report performance;
- label all BLOCKED candidates as losers;
- use old ROOM_INVALID as a negative quality label;
- promote HL15 as a hard re-entry rule from the earlier tiny sample;
- use current Rise Profile label as direct 5M-vs-1H runner selector;
- add arbitrary RSI/ADX/volume thresholds only because they improve one historical shard;
- mutate the frozen runtime in place;
- grant Live authority.
```

---

## 24. Minimal implementation map after walk-forward proof

Implementation should proceed only if temporal validation provides a defensible out-of-sample improvement.

Target sequence:

```text
1. Build versioned causal quality dataset adapter.
2. Reuse existing quality/export feature semantics where valid.
3. Reconstruct missing historical ex-ante fields only with closed candles.
4. Fit/calibrate only on prior periods.
5. Freeze versioned quality-policy artifact.
6. Run test period with artifact read-only.
7. Repeat walk-forward over all shards.
8. If accepted, integrate policy first into isolated incremental owner candidate harness.
9. Compare candidate owner with unchanged canonical owner in PAPER shadow.
10. Repair TP1-distance vs resistance-room semantics separately and explicitly.
11. Add fail-closed policy loader with provenance/hash/version.
12. Only after regression + forward acceptance, perform controlled canonical PAPER cutover.
```

No direct modification of BE is required at this stage.

---

## 25. Proposed BS contract addition

If ultimately promoted, the BS plan should expose the quality decision as provenance, not leave it implicit.

Conceptual fields:

```text
setup_quality_policy_id
setup_quality_policy_sha256
setup_quality_decision
setup_quality_reasons[]
setup_quality_sample_level
setup_quality_sample_size
market_regime
trigger_freshness
prior_move_consumed_pct
quality_decided_at
```

These fields explain **why BS chose the trade**.

BE may log them but must not reinterpret them.

---

## 26. Audit verdict

The repository does **not** need a new parallel quality engine.

The required building blocks already exist:

```text
pre_ready_quality_export
+ macro / RS / persistence context
+ MovementBucketCalibrator hierarchy
+ exact candidate identity contracts
+ Never-READY forward outcome pattern
+ isolated incremental owner candidate harness
```

What is missing is the controlled glue:

```text
causal ex-ante dataset
        ↓
walk-forward calibration
        ↓
versioned frozen quality policy
        ↓
isolated shadow decision
        ↓
forward PAPER acceptance
```

The strongest immediate research task is therefore:

```text
TEMPORAL WALK-FORWARD
SETUP / REGIME QUALITY CALIBRATION
on the corrected 3,465-entry historical strategy cohort
```

Only after that result should code be written to change PAPER signal promotion.

---

## 27. Safety declaration

```text
DOC_IMPACT=DOC_ONLY
STRATEGY_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
ADMISSION_CHANGE=NO
MARKET_GUARD_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
BE_CHANGE=NO
TELEGRAM_CHANGE=NO
COHORT_RESET=NO
RUNTIME_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

This audit records ownership and the next validation design only. It does not implement the quality policy.