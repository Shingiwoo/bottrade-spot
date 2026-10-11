# BOTTRADE-SPOT — Unified Movement Lifecycle: 8 Stages × 14 Patterns × FAST/MEDIUM/SWING

Status: OWNER-APPROVED IMPLEMENTATION ROADMAP / NOT IMPLEMENTED / NOT DEPLOYED
Date: 2026-10-11
Change ID: SPOT_V4_UNIFIED_MOVEMENT_LIFECYCLE_8S_14P_3L_ROADMAP_20261011

References: docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md; docs/canonical/SECTOR_REGISTRY.md; docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md; docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md; docs/canonical/CHANGE_CONTROL.md; Library SOP-ANALISIS-CRYPTO-v2.1.md (stage-first P1-P3, second-leg N3-N8, pullback-first O14.2). V2.2 entry-timing remains observational until separate promotion.

## 1. Objective and hard architecture boundaries

Maximize the useful causal lifecycle from first pump -> pullback -> base -> reclaim -> second leg, including early operator WATCH before an entry is READY. Reuse existing SMC, Sonar, FAST Strength, Unified Opportunity, Structure/Generation, MEDIUM/SWING Parent Thesis, 14-cell Strategy Matrix, Entry Planner, Qualification, READY/PAPER and Candidate Workspace. No new logical subsystem, fourth lane, 15th strategy, parallel READY, duplicate observer/scheduler, synthetic BUY or additional BE authority. Spot bearish patterns inform risk/avoidance/reversal-watch, NOT Futures SHORT.

Pattern is observational setup geometry; Movement Stage is where the asset is in its evolving cycle; FAST/MEDIUM/SWING is trading horizon. Pattern != Strategy != Entry Signal. Only current independent canonical controls may produce an immutable READY trade plan. Historical pattern context must never resurrect a stale Generation.

## 2. Eight-stage SOP V2.1 movement taxonomy

| Stage | Evidence and expected operator information |
|---|---|
| PRE_GAINER | Base/compression and early-next-mover watch before vertical expansion |
| EARLY_IGNITION | First breakout/reclaim confirmed from closed candles; early recheck |
| ACTIVE_MOVER | Ongoing impulse and healthy trend with current flow/RS |
| HEALTHY_PULLBACK | Retest/base maintains structural support after prior impulse |
| SECOND_LEG_REACCELERATION | Fresh reclaim and accepted renewed momentum after reset |
| POST_EXPANSION | Extended relative to value; watch for reset, do not chase |
| POST_EXPANSION_REJECTION | Failed expansion/rejection; bearish risk warning |
| FAILED_IGNITION | First breakout fails; invalidate trigger and require new evidence |

Not a mandatory chronological 8-step sequence. Different source timeframes can legitimately show different stages simultaneously. Required transitions include first-pump -> healthy-pullback -> base -> second-leg, accepted CHASE/EXTENDED reset, failure/rejection, and next-generation rearm. Preserve first-leg high, base support, transition timestamps, WHY/BLOCKER/NEXT. Do not treat 24h change or a historical CHASE label as permanent prohibitions, but preserve current location/risk/flow gates.

## 3. Exactly fourteen named pattern labels

| Family | Pattern | Direction if confirmed |
|---|---|---|
| Reversal | DOUBLE_BOTTOM | bullish |
| Reversal | INVERSE_HEAD_AND_SHOULDERS | bullish |
| Reversal | FALLING_WEDGE | bullish |
| Reversal | DOUBLE_TOP | bearish |
| Reversal | HEAD_AND_SHOULDERS | bearish |
| Reversal | RISING_WEDGE | bearish |
| Continuation | BULLISH_FLAG | bullish |
| Continuation | ASCENDING_TRIANGLE | bullish breakout candidate |
| Continuation | CUP_AND_HANDLE | bullish |
| Continuation | BEARISH_FLAG | bearish |
| Continuation | DESCENDING_TRIANGLE | bearish breakdown candidate |
| Continuation | BEARISH_PENNANT | bearish |
| Bilateral | SYMMETRICAL_TRIANGLE | unknown until accepted breakout |
| Bilateral | SYMMETRICAL_PENNANT | unknown until accepted breakout |

Count: six reversal + six continuation + two bilateral. Bearish Pennant is not a geometric inverse of Cup & Handle; keep both because explicitly selected. No new strategy cell. Use existing confirmed pivots, alternating HH/HL/LH/LL swings, bullish and bearish BOS/CHoCH, S/R, sweeps, FVG, EMA and flow. Implement only falsifiable geometry from causal closed OHLCV, timestamped confirmed pivots, neckline/trendline and invalidation. Observational state: FORMING / CONFIRMING / CONFIRMED / FAILED / INVALIDATED / UNAVAILABLE. Do not claim all 14 detectors already exist.

## 4. Concurrent three-lane setup, single canonical trading owner

| Lane | Native structure | Concurrent example | Trigger meaning | Capture objective, not hard gate |
|---|---|---|---|---|
| FAST | 1H/15M | 15M SYMMETRICAL_TRIANGLE | 15M and 5M precision | 2-12h, +4-10% |
| MEDIUM | 4H/1H | 4H/1H BULLISH_FLAG | fresh 15M child | 1-2d, +20-40% |
| SWING | D1/4H | D1/4H DOUBLE_BOTTOM | 1H support; 15M optional only after separate validation | up to 7d, +50-100%+ |

Three pattern hypotheses can coexist for ONE coin but not imply three READYs. Bilateral direction stays unresolved until break. FAST false breakout invalidates its child but not an independently healthy D1/4H SWING thesis. Higher-timeframe invalidation requalifies dependent children. Maintain one owner per symbol, exact opportunity_id + generation_id + market_context_id + lane joins; watch-only evidence may lack a Generation. No symbol-only merges and no stale plan reuse.

## 5. Planned evidence contract, NOT a new active API

Existing Structure/Opportunity/Generation evidence only: symbol; first_seen; previous/current movement stage and transition time; 5M/15M/1H/4H/D1 source; last-closed-candle time and confirmed pivot times; deterministic pattern identity, label, direction, geometric anchors, neckline/trendlines, support/invalidation and breakout/retest; source provenance/freshness; lane-specific pattern/state, valid Parent Thesis if any, WHY/BLOCKER/NEXT trigger and recheck; RS, flow, BTC/USDT.D, active resistance and current room; exact opportunity/generation/market context IDs when meaningful. Return DATA_UNAVAILABLE/STALE/PARTIAL for missing sources, never a retrospective fabricated early alert.

## 6. Work packages and gated acceptance (maximum 20 minutes per engineering session)

| Gate | Owner, existing sector | Deliverable | Minimum acceptance |
|---|---|---|---|
| L0 S8 dependency | Chat B release owner | trusted PAPER-only gateway, network hard-block, G3/S7, rollback | independent PASS before any production cutover |
| L1 geometry batch 1 | Chat C SMC/Structure | Double Bottom/Top, Bull/Bear Flag, Asc/Desc Triangle, Falling/Rising Wedge: 8 patterns | positive/negative closed-candle fixtures, no lookahead, no READY mutation |
| L2 geometry batch 2 | Chat C same owner | H&S and Inverse H&S, Cup & Handle, Bear Pennant, Sym Triangle/Pennant: 6 patterns | geometry tolerance, neckline and fake breakout/invalid tests |
| L3 stage continuity | Chat C Opportunity/Generation | eight-stage causal transitions and fresh post-pump second-leg requalification | preserve existing valid thesis, no old child or READY reuse |
| L4 3-lane confluence | Chat C Lane/Parent Thesis/Strategy Matrix | concurrent TF-specific patterns and lane rechecks | FAST failure does not erase SWING; bearish guard and single owner |
| L5 read-only UI | Chat A Candidate Workspace/alerts | Pattern/Stage/Lane + forming status, evidence timestamp, WHY/BLOCKER/NEXT | 4 viewport QA, no synthetic price or signal |
| L6 outcome review | Existing research, Chat C | holdout/replay and independent forward evidence | stage lead time, false patterns, recheck latency, MFE/MAE, TP1-first, STOP-first, fees and net capture |
| L7 governed release | Chat B BS release owner | accepted source with exact SHA, local QA, PAPER rollback | S8 safety, source/runtime parity and natural acceptance; no automatic promotion |

L1-L4 may be developed Git-only while Chat B works S8; NO production runtime mixing, strategy-promotion or cutover without independent compatibility and gates. L5 only after a sourced read model. L6 outcome maturation never justifies a new indefinite collector. L7 cannot be inferred from a green unit test.

## 7. Fixtures, metrics, Definition of Done

LUMIA Oct 10-11 is an as-of positive WATCH/recheck fixture for first pump, pullback/base around $0.1008-$0.1100 and second-leg opportunity; it is NOT proof that an early BUY was valid. Add fake reclaim and base breakdown negative cases. Reuse MBL/STRK/CHIP with exact causal histories; missing T0 evidence remains UNKNOWN. Synthetic control: SWING D1/4H Double Bottom + MEDIUM 4H/1H Bull Flag + FAST 15M Symmetrical Triangle; verify bullish breakout, opposite bearish breakout, FAST child failure, intact SWING thesis and stale-generation rejection.

Track separate denominators: unique discovery, forming and confirmed patterns, watch/rechecks, fresh Generations, qualified, READY, PAPER and decisive outcomes; measure latency/false positives/false negatives, MFE/MAE, TP1-first vs STOP-first, realized PnL after fees and capture by lane/stage/pattern. Never present one winning mover as statistical edge. Target DONE = eight causal stages, fourteen falsifiable pattern geometries, persistent three-lane evidence with one owner, readable early UI WATCH, negative regression and independently supported canonical promotion decisions.

## 8. Status and operational constraints

ROADMAP_REGISTERED=YES. IMPLEMENTATION_8x14x3_COMPLETE=NO. PRODUCTION_DEPLOYMENT=NO. READY_PAPER_BE_LIVE_MUTATION=NO. Existing 14 strategy cells stay unchanged; V2.2 timing not promoted. GitHub Actions paid runners and upgrades are prohibited; run pytest/governance locally on VPS. Each session ends within 20 minutes, updates Git documentation, and reports DONE/PENDING/TEST/EXACT_SHA/DEPLOY/NEXT. Chat B owns S8 and cutover; Chat C owns research/source; Chat A owns observational Web only after data provenance is trustworthy.


---

## 9. L1.1 Chat C source-only checkpoint — Double Bottom / Double Top (2026-10-11)

**Scope:** L1 geometry batch 1, **first two of the selected fourteen patterns ONLY**.
This is source implementation/test evidence, NOT L1 full batch completion and
NOT 8-stage/3-lane canonical deployment. The owner-approved roadmap remains
the single controlling implementation plan; do not create another subsystem.

**Existing primitives reused:** `screener_v33/smc.py`
`confirmed_pivots()`, `alternating_swing_chain()`, confirmed-index/time
and HH/HL/LH/LL swing output; existing
`screener_v33/spot_v4/native_htf_structure_v1.py` provides closed-candle
1H/4H/D1 timeframe snapshots and retains all existing BOS/CHoCH, S/R
and qualification behavior. No duplicate pivot detector.

**Observational geometry:** `double_reversal_pattern(...)` accepts only
`DOUBLE_BOTTOM` (LOW-HIGH-LOW) or `DOUBLE_TOP` (HIGH-LOW-HIGH),
all three pivots chronologically alternating and right-confirmed.
The two matching extremes must be within **1.5%** of the lower price;
neckline height from the pattern extremes must exceed **2.0%**.
Those are detector-shape parameters only (explicit kwargs), not new
risk/RR, TP/SL, trade-management or canonical entry thresholds.

The pattern is:
- `UNAVAILABLE`: no validated complete closed-candle input, missing pivot
  confirmations, false geometry, invalid dates/OHLC, or insufficient data;
- `FORMING`: two extremes + intervening neckline pivot independently
  confirmed from strictly closed bars, without a neckline close breakout;
- `CONFIRMED`: after latest pivot confirmation, a closed-bar **close**
  crosses the neckline in the pattern direction;
- `FAILED`: an as-of closed-bar **close** breaches the opposite
  structural pattern extreme, including following earlier confirmation.
  A wick-only neckline test never confirms.

**Output contract (evidence only):**
`pattern_label`, `timeframe`, `direction`, `pattern_status`,
`pivot_anchors` (with `index`, `confirmed_index`, `time`,
`confirmed_at`, `kind`, `price`, SMC label),
`neckline`, `invalidation`, `source_close_time`,
`pivot_confirmation_time`, `confirmation_close_time`,
`failure_close_time`, `geometry`, `status_reason`,
`causal_boundary_verified`, `decision_authority=NONE`,
`execution_effect=NONE`, `ready_mutation=false`,
`paper_mutation=false`, `live_order_change=false`.

When existing Native HTF input already passes its integrity/closed-bar checks,
`timeframes[1h|4h|1d].pattern_evidence` contains **both** labels as
independent observational fields on the **same** timeframe packet.
No symbol-only join or new owner/worker; missing HTF still fails closed
under pre-existing Native HTF controls. No field affects canonical Lane,
Strategy Matrix 14 cells, risk/anti-chase, READY, PAPER, BE or LIVE.

**Evidence and causal tests:** 20 new deterministic positive/negative
fixtures in `tests/test_smc_double_reversal_l1_1.py`, including synthetic
LUMIA WATCH/recheck (clearly NOT a reconstruction of Oct 10-11 actual
historical T0), bullish/bearish neckline confirmation, forming/false geometry,
wick-only, support/top invalidation, terminal after prior confirmation,
missing candle, corrupt timestamps, future-tail filtering, future-only
confirmation rejection and injected future outcome ignored. Existing
Native HTF and SMC ZigZag regressions are rerun using actual pytest on
an isolated latest-main Git checkout. **Natural historical LUMIA OHLCV
and outcome conversion remain unverified: no historical READY asserted.**

```text
L1_1_DOUBLE_BOTTOM_SOURCE=IMPLEMENTED
L1_1_DOUBLE_TOP_SOURCE=IMPLEMENTED
L1_1_NATIVE_HTF_PATTERN_EVIDENCE=ADDITIVE_OBSERVATIONAL
L1_COMPLETE=NO
L2_L3_L4=NOT_STARTED
CANONICAL_READY_STRATEGY_RISK_MUTATION=NO
PRODUCTION_DEPLOYMENT=NO
```

**Next separate 20-minute session:** L1.2 Bullish/Bearish Flag, then
Ascending/Descending Triangle and Falling/Rising Wedge; all within the
existing SMC/Structure owner, with independent causal controls and
no 15th strategy. The LUMIA historical WATCH/recheck replay requires
its own verified frozen T0 candles and is not provided by this
synthetic negative/positive-control suite.


---

## 10. L1.2 Chat C source-only checkpoint — Bullish / Bearish Flag (2026-10-11)

**Scope:** second pair in L1 geometry batch 1, bringing total implemented
patterns from **2/14 to 4/14**. This checkpoint is stacked on source-only
L1.1 PR #1089, NOT a production merge, S8 release or READY promotion.
No replacement roadmap.

**SMC structure owner:** screener_v33/smc.py::flag_continuation_pattern
reuses alternating_swing_chain() and right-confirmed pivots. A bullish
flag needs LOW→HIGH pole then LOW→HIGH→LOW correction pivots; bearish
flag mirrors HIGH→LOW then HIGH→LOW→HIGH. No duplicate pivot detector,
new strategy cell, worker, scheduler, DB or engine.

**Causal geometry:** minimum pole move 5%, retracement ≤55% of the pole,
4–25 bars between pole extreme and last correction extreme, parallel
channel slopes opposing the pole (relative divergence ≤60%).
All are configurable geometry-only tolerances, **NOT** new risk/anti-chase,
RR, TP, SL, liquidity or entry policy.
Flag evidence uses upper/lower trendlines instead of a fictitious
neckline. Anchor prices, timestamps, pivot right-confirmation times,
pole height, retracement, invalidation, status, WHY, last closed-candle
time and first confirming/failing closes are included.

**Observational status contract (L1.1-compatible subset):**
- UNAVAILABLE: missing/invalid closed OHLC, chronology, incomplete
  confirmed pivots, false channel geometry, excessive pullback;
- FORMING: all five pivots are right-confirmed, but no close has accepted
  the trendline breakout;
- CONFIRMED: after final pivot confirmation a closed-candle CLOSE crosses
  the upper trendline (bull) or lower trendline (bear); wick-only is rejected;
- FAILED: closed bar breaches correction structure, even after confirmation.

The broader roadmap's CONFIRMING / INVALIDATED vocabulary requires a
separate compatibility decision; do not silently change current L1.1
status semantics.

**Native HTF:** optional read-only pattern_evidence keys DOUBLE_BOTTOM,
DOUBLE_TOP, BULLISH_FLAG, BEARISH_FLAG in existing 1H/4H/1D
structure snapshots; same closed-bar cutoff, exact source timestamps.
No symbol-only canonical join. No change to 14 Strategy Matrix cells,
lane, Opportunity, Generation, Parent Thesis, risk/anti-chase, READY,
PAPER, Telegram, BE or LIVE orders.

**Tests:** 23 deterministic L1.2 tests cover bullish/bearish, FORMING,
wick-only, geometry negative controls, deep retracement, non-parallel
wedge rejection, weak pole, closed-bar failure before/after confirmation,
insufficient candles, future-only pivot rejection, future tail,
future outcome leakage and invalid timestamps/OHLC.
Existing Native HTF regression now checks all four observational labels.
Executed in source-only isolated checkout, no runtime deployment/restart.
These generated fixtures are NOT real LUMIA October 10–11 causal T0
replay, historical READY, or profit evidence.

L1_1_DOUBLE_REVERSAL_SOURCE=IMPLEMENTED_NOT_MERGED
L1_2_BULL_BEAR_FLAG_SOURCE=IMPLEMENTED_NOT_MERGED
PATTERNS_IMPLEMENTED_SOURCE=4/14
L1_REMAINING=ASC_DESC_TRIANGLE,FALLING_RISING_WEDGE
L2_L3_L4=NOT_STARTED
CANONICAL_READY_STRATEGY_RISK_MUTATION=NO
PRODUCTION_DEPLOYMENT=NONE
S8_COMPATIBILITY_REVIEW=REQUIRED_BEFORE_RELEASE

**Next separate max-20-minute session:** Ascending/Descending Triangle,
reusing SMC/Structure with negative-control and as-of tests. Natural
LUMIA T0 WATCH/recheck validation remains pending. Chat B owns S8
production cutover independently.


---

## 11. L1.3 Chat C source-only checkpoint — Ascending / Descending Triangle (2026-10-11)

**Scope:** third pair in existing L1 geometry batch 1; implementation status
now **6/14 patterns in Git source only**. This change is stacked on L1.2
PR #1091 and L1.1 PR #1089, and cannot be deployed without independent
S8 compatibility review by Chat B. No new roadmap, subsystem or owner.

**Existing SMC primitives:** screener_v33/smc.py::triangle_continuation_pattern
uses the existing alternating_swing_chain() and its right-confirmed pivots.
ASCENDING_TRIANGLE requires HIGH→LOW→HIGH→LOW→HIGH, three near-flat
resistance touches with two strictly rising support pivots. DESCENDING_TRIANGLE
mirrors LOW→HIGH→LOW→HIGH→LOW, three near-flat support touches with
two strictly falling resistance pivots. Three flat anchors distinguish it
from a single bounce. All five anchors must be known from closed candles
before the pattern becomes observable as FORMING.

**Falsifiable geometry:** horizontal side ≤1% divergence across
confirmed pivots, converging side ≥0.5% move, initial height ≥2%,
remaining-height ratio ≤0.85, and span 8–80 bars from first to fifth
pivot. Converging trendline must remain on the correct side of
the flat boundary at the fifth pivot. These are configurable
**pattern-shape filters**, NOT risk, TP/SL, anti-chase, capital,
RR or canonical entry thresholds.

**Output:** pattern_label, direction, timeframe, five pivot anchors
(index, price, time, confirmed_index, confirmed_at),
horizontal_level/neckline, horizontal and converging trendlines,
as-of projected structural invalidation, geometry metrics,
source_close_time, pivot_confirmation_time, confirmation_close_time,
failure_close_time, status_reason and no-execution authority.

**Observational status:** UNAVAILABLE for unavailable/corrupted
source, unconfirmed pivots or false geometry; FORMING only after
all pivots confirm; CONFIRMED only after a subsequent-or-same
closed candle CLOSE crosses flat resistance (ascending) or
flat support (descending); FAILED when a closed candle breaches
opposite converging trendline even after a previous confirmation.
Wick-only never confirms. Roadmap's separate CONFIRMING/INVALIDATED
names await compatibility review; preserve the four L1.1 states.

**Native HTF:** existing 1H/4H/1D timeframes now carry six
independent observational pattern labels on their established closed
OHLC packets. No symbol-only canonical join, new timer, system service,
Strategy Matrix cell, READY authority, risk change, BE or LIVE order.
Descending Triangle in Spot is bearish risk evidence, not SHORT order.

**Tests:** 26 deterministic L1.3 tests for both directions,
formation/confirmation, wick-only, breakdown pre/post confirmation,
false flat levels or missing convergence, insufficient data,
right-pivot confirmation wait (1/2 right candles),
future-tail point-in-time equality, injected future outcome isolation,
corrupt OHLC/chronology and no trading authority.
Existing Native HTF regression updated to check all six labels.
Synthetic fixtures do not establish historic LUMIA T0 READY,
profit or factual WATCH emission.

L1_1_DOUBLE_REVERSAL=SOURCE_ONLY
L1_2_BULL_BEAR_FLAG=SOURCE_ONLY
L1_3_ASC_DESC_TRIANGLE=SOURCE_ONLY
PATTERN_SOURCE_IMPLEMENTED=6/14
L1_REMAINING=FALLING_WEDGE,RISING_WEDGE
L2_L3_L4=NOT_STARTED
S8_COMPATIBILITY_REVIEW=PENDING
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next separate <=20-minute session:** L1.4 Falling/Rising Wedge.
Natural LUMIA T0 WATCH/recheck replay requires independent real
frozen timestamped closed candles, not hindsight.


---

## 12. L1.4 Chat C source-only checkpoint — Falling / Rising Wedge (2026-10-11)

**Scope and owner:** Fourth and last L1 source geometry pair completes
**8/14 selected pattern labels in source-only stacked Draft PRs**.
This checkpoint is based on L1.3 PR #1093 and depends on L1.2
PR #1091 and L1.1 PR #1089. It does NOT merge to main and does NOT
authorize Chat B's S8 production cutover or start the eight-stage
movement-persistence program. The approved roadmap remains canonical.

**Existing SMC primitives:** screener_v33/smc.py::wedge_reversal_pattern
uses only existing alternating_swing_chain(), including right-confirmed
price anchors, OHLC validation, confirmation index and close time.
No new pivot detector, data model, scheduled worker or strategy.

**Six confirmed alternating anchors:**
- FALLING_WEDGE: HIGH→LOW→HIGH→LOW→HIGH→LOW, with strictly lower
  three highs and strictly lower three lows, both trendlines falling.
  Upper trendline declines *faster* than the lower trendline, producing
  a narrowing channel. Bullish directional **pattern evidence only**.
- RISING_WEDGE: LOW→HIGH→LOW→HIGH→LOW→HIGH, with strictly higher
  three highs and strictly higher three lows, both trendlines rising.
  Lower trendline rises *faster* than the upper trendline, producing
  a narrowing channel. Bearish **Spot risk evidence**, not short order.

**Falsifiable geometry parameters (all configurable, evidence only):**
6 confirmed pivots; 10–80 bars across anchor span; minimum 3% width
at initial overlap; at least 20% upper/lower width contraction by
last confirmed anchor; slope-magnitude ratio ≥1.35; the middle high/low
must fit its 3-touch trendline to within 2% price residual; upper
trendline above lower at the last pivot and their extrapolated apex
strictly in the future. These are not entry, TP, SL, RS, liquidity,
capital, or anti-chase qualification gates.

**Observation status:** UNAVAILABLE until six anchors have fully
right-confirmed or where input/geometry invalid; FORMING from sixth
right-confirmed pivot without a closed-bar boundary cross; CONFIRMED
when a closed-bar close exceeds the falling upper line or breaks the
rising lower line; FAILED when a closed bar crosses the opposite wedge
boundary (including after confirmation) or a still-FORMING wedge
exhausts its apex without a breakout. Wick-only does not confirm.
The existing four-state L1.1 API remains stable; separate future
roadmap CONFIRMING and INVALIDATED semantics are NOT implemented.

**Output contract:** pattern_label, timeframe, direction, six complete
pivot anchors (index, price, time, confirmed_index, confirmed_at),
upper/lower trendlines with all three anchors and projected as-of values,
projected structural invalidation, first breakout close time,
first failure close time, source_close_time, pivot_confirmation_time,
geometry (initial/last width, contraction, slope ratio, fit error,
projected apex index), status_reason, causal_boundary_verified,
decision_authority=NONE, execution_effect=NONE, all ready/paper/live
mutations false. Each 1H/4H/1D pattern_evidence map remains scoped to
the already-existing Native HTF closed-candle packet with all eight labels.

**Verification and limits:** 27 deterministic new wedge unit tests
cover positive/negative shapes, no-ready, right-side 1/2-bar delay,
forming/confirmation, wick-only, early/late opposite-line breaches,
future-tail and future-outcome isolation, timestamp/OHLC fail-close,
and strict no-trade authority. Native HTF regression asserts all
8 keys on existing packet. Synthetic fixtures are not actual natural
LUMIA October 10–11 frozen-as-of historical replay. No historical
READY, outcome conversion or profitability claim.

L1_1_DOUBLE_BOTTOM_DOUBLE_TOP=SOURCE_ONLY
L1_2_BULLISH_FLAG_BEARISH_FLAG=SOURCE_ONLY
L1_3_ASCENDING_DESCENDING_TRIANGLE=SOURCE_ONLY
L1_4_FALLING_RISING_WEDGE=SOURCE_ONLY
PATTERN_SOURCE_IMPLEMENTED=8/14
L1_SOURCE_GEOMETRY_BATCH=COMPLETE_PENDING_GOVERNANCE
L2_REMAINING_PATTERN_LABELS=6
L3_EIGHT_STAGE_PERSISTENCE=NOT_STARTED
L4_LANE_CONFLUENCE=NOT_STARTED
S8_COMPATIBILITY_REVIEW=REQUIRED_BEFORE_ANY_MERGE_OR_DEPLOY
PRODUCTION_DEPLOYMENT=NONE
CANONICAL_READY_PAPER_BE_LIVE_MUTATION=NO

**Next session:** verify PR stack and S8 main divergence,
then L2 approved remainder of 6/14 pattern labels in successive
<=20-minute source-only batches. Do not assume stacked PRs are
mergeable to latest main merely because each is mergeable against
its immediate parent. Chat B alone governs S8 release.


---

## 13. L2.1 Chat C source-only checkpoint — Inverse Head & Shoulders / Head & Shoulders (2026-10-11)

**Scope and merge dependency:** Initial L2 geometry pair, selected labels
INVERSE_HEAD_AND_SHOULDERS and HEAD_AND_SHOULDERS. The first 8 labels
were implemented on stacked source-only L1.1 PR #1089, L1.2 #1091,
L1.3 #1093, and L1.4 #1095. This batch stacks on the unchanged L1.4
head SHA 66d04cc66550356750f141b48962fa1b61e28e09, bringing
**10/14 source labels**. Do not merge/deploy without S8 compatibility review
by Chat B. Git source is NOT the live deployed signal generator.

**Reused owner and evidence:** screener_v33/smc.py::
head_shoulders_reversal_pattern() reads existing
alternating_swing_chain() right-confirmed SMC pivots. Five complete
alternating swings are mandatory:
- INVERSE_HEAD_AND_SHOULDERS: LOW (left shoulder) → HIGH (left
  neckline) → LOW (lower head) → HIGH (right neckline) → LOW
  (right shoulder). The neckline is the **point-in-time line joining
  the two intervening right-confirmed HIGH pivots**.
- HEAD_AND_SHOULDERS: HIGH → LOW → HIGH (higher head) → LOW → HIGH.
  The neckline joins the two intervening right-confirmed LOW pivots;
  this is bearish Spot **risk evidence only**, not SHORT permission.

The head must lie beyond both shoulders. Shape-only, configurable
geometry tolerances: shoulder height divergence ≤5% of lower
shoulder price, head prominence ≥2%, shoulder-to-neckline relief
height ≥2%, neckline-anchor divergence ≤6%, left/right head spacing
ratio ≤3 and pattern length ≤90 bars. Anchors must be chronological;
the fully confirmed right shoulder must also remain on the correct
side of the projected neckline. These tolerances do NOT change any
risk, liquidity, room, capital, anti-chase, RR, TP or SL policy.

**Causal observation contract:** UNAVAILABLE until valid five
right-confirmed pivots exist, or on invalid/false geometry.
FORMING after right-shoulder confirmation but before neckline
break; CONFIRMED only by a closed candle crossing the dynamically
projected neckline after the right-shoulder pivot is visible.
Wick-only breakout is rejected; a close beyond the head's opposite
structural extreme yields FAILED even after prior confirmation.
This preserves the existing L1.1 four-state observational API;
roadmap CONFIRMING/INVALIDATED semantics require separate future
owner compatibility review and are NOT silently introduced.

**Native HTF source only:** read-only pattern_evidence now contains
ten selected labels independently on existing 1H/4H/1D structure
packets, with source close-time cutoff, confirmed pivot anchor times,
neckline anchor times, current as-of line projection, head structural
invalidation, confirming/failing first close and explicit WHY reason.
Every label carries decision_authority=NONE, execution_effect=NONE,
ready_mutation=false, paper_mutation=false and live_order_change=false.
No new service, scheduler, DB, new Strategy Matrix cell, Lane/Generation
owner, canonical READY, Telegram, PAPER, BE or LIVE order change.

**Tests and limits:** 28 deterministic new tests cover both polarity
shapes, FORMING vs CONFIRMED, insufficient/unconfirmed right shoulder,
one/two right-candle maturation, fake wick-only breakout,
head breach pre/post confirmed, false shoulder divergence,
weak head, tilted neckline, too shallow neckline relief,
pattern-length rejection, future-tail equivalence, injected
outcome-column isolation, chronology/OHLC failures and strict
no-trading authority. Existing Native HTF integration regression
now requires all ten labels. Fixture candles are synthetic, not
historical natural LUMIA October 10–11 T0 or claimed profit.

L2_1_INVERSE_HEAD_AND_SHOULDERS=SOURCE_ONLY
L2_1_HEAD_AND_SHOULDERS=SOURCE_ONLY
PATTERNS_IMPLEMENTED_SOURCE=10/14
L1_SOURCE_COMPLETE_WITH_GOVERNANCE_PENDING=YES
L2_REMAINING=CUP_AND_HANDLE,BEARISH_PENNANT,SYMMETRICAL_TRIANGLE,SYMMETRICAL_PENNANT
L3_EIGHT_STAGE_PERSISTENCE=NOT_STARTED
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S8_COMPATIBILITY_REVIEW=PENDING
NATURAL_LUMIA_AS_OF_REPLAY=PENDING
PRODUCTION_DEPLOYMENT=NONE
CANONICAL_READY_PAPER_BE_LIVE_MUTATION=NO

**Next separate ≤20-minute Chat C session:** L2.2 Cup & Handle and
Bearish Pennant, each with independently falsifiable geometry,
synthetic adversarial fixtures and causal right-confirmation.
L2.3 bilateral triangles/pennants remain direction-UNRESOLVED until
their respective closed-bar breakout; never invent a BUY direction
from the geometric shape alone.


---

## 14. L2.2 Chat C source-only checkpoint — Cup & Handle / Bearish Pennant (2026-10-11)

**Scope:** second L2 source-only geometry batch, stacked on L2.1 PR #1097
and earlier L1 Draft PRs #1089/#1091/#1093/#1095. Existing source
pattern coverage is now **12/14**, NOT deployed or automatically READY.
All logic stays inside existing SMC/Structure owner, in
screener_v33/smc.py, using the existing confirmed
alternating_swing_chain() and CLOSED OHLCV. No new independent scanner,
scheduler, Strategy Matrix cell, Ready owner, BE engine or persistence DB.

**CUP_AND_HANDLE (bullish observational continuation):**
requires four confirmed alternating pivots HIGH (left rim) →
LOW (cup bottom) → HIGH (right rim) → LOW (handle).
The two rims differ by ≤3%, minimum cup depth is 8%, cup duration
10–90 bars, handle duration 3–30 bars and handle retracement ≤50%
of the bottom-to-right-rim span. To distinguish a rounded bottom
from a narrow instant V-reversal, require **at least six confirmed
historical closed-candle closes** within the low-price band
(bottom plus 22% of cup depth), spanning at least five bar intervals
inside the cup. The handle remains above the cup bottom and below
both rims. FORMING requires independent right-side confirmation of
all four anchors; CONFIRMED requires a subsequent CLOSED candle
above the higher rim. Wick-only does not confirm. A close below the
handle low FAILS the shape even if previously confirmed. Output
includes both rim anchors, horizontal neckline, structural handle
invalidation, rounded bottom count and timestamp provenance.

**BEARISH_PENNANT (bearish Spot-risk continuation, NOT SHORT order):**
requires six confirmed alternating pivots
HIGH→LOW bearish pole, then HIGH→LOW→HIGH→LOW converging correction.
The pole must fall by ≥8% measured from the confirmed LOW,
retracement ≤60% of pole size, 6–40 bars from pole low to latest
pennant low, upper boundary strictly declining, lower boundary
strictly rising, initial converging channel width ≥2% of lower
line and ≥20% channel contraction, with projected future apex.
FORMING begins only after sixth pivot has its complete right-side
confirmation. CONFIRMED requires a CLOSED candle below the
projected lower trendline; wick-only does not confirm. A closed
upward break through the upper trendline FAILS the shape even after
earlier confirmation; unbroken FORMING evidence expires at apex.
No symmetric/bilateral direction inference and no Futures short
or Spot BUY authorization is introduced.

**Shared provenance:** each evidence packet has pattern_label,
direction, timeframe, pivot_anchors with confirmed_index/confirmed_at,
source_close_time, pivot_confirmation_time, confirmation_close_time,
failure_close_time, status_reason, shape-specific neckline/pole/
trendlines, structural invalidation and explicit
decision_authority=NONE, execution_effect=NONE,
ready_mutation=false, paper_mutation=false, live_order_change=false.
One Native HTF 1H/4H/1D structure packet now holds twelve
independent pattern_evidence labels without affecting canonical
Strategy, Opportunity/Generation, READY or PAPER/BE/LIVE.

**Tests:** 37 deterministic new L2.2 tests cover positive and false
geometry (including instant V rejection), right-pivot 1/2 closed-bar
causality, no READY, fake wick-only, negative pole/compression,
terminal failure before/after confirmation, as-of future-tail
equality, injected outcome-column isolation and fail-closed
chronology/OHLC. Existing Native HTF regression checks all 12 labels.
Full repository regression, natural LUMIA Oct 10–11 T0,
replay/holdout and live performance remain PENDING; generated
fixtures do not imply historical signals or profitability.

L2_2_CUP_AND_HANDLE=SOURCE_ONLY
L2_2_BEARISH_PENNANT=SOURCE_ONLY
PATTERNS_IMPLEMENTED_SOURCE=12/14
L2_REMAINING=SYMMETRICAL_TRIANGLE,SYMMETRICAL_PENNANT
L3_EIGHT_STAGE_PERSISTENCE=NOT_STARTED
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S8_MAIN_COMPATIBILITY_REVIEW=REQUIRED_BEFORE_RELEASE
NATURAL_LUMIA_T0_REPLAY=PENDING
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next separate ≤20-minute Chat C session:** L2.3 Symmetrical
Triangle/Pennant with explicit UNRESOLVED bilateral geometry until
a fresh accepted closed-bar directional break; do not coerce
bullish/bearish based on shape alone.


---

## 15. L2.3 Chat C source-only checkpoint — Symmetrical Triangle / Symmetrical Pennant (2026-10-11)

**Final L2 shape batch, NOT live READY:** existing source-only SMC
geometric coverage reaches **14/14 specifically approved labels**.
This change stacks on L2.2 PR #1098, L2.1 PR #1097, L1.4 #1095,
L1.3 #1093, L1.2 #1091 and L1.1 #1089. All Git work remains
Draft/not merged into current main and cannot be considered runtime
deployment or completed 8-stage/three-lane movement lifecycle.

**Shared SMC owner:** screener_v33/smc.py::
symmetrical_consolidation_pattern() reads only the existing
alternating_swing_chain() confirmed 1H/4H/1D Native HTF closed OHLCV
snapshot as-of cutoff. The two bilateral geometries have **no direction
before accepted closed-candle breakout**: direction=UNRESOLVED and
breakout_direction=null while FORMING. Even a bullish or bearish pole
in SYMMETRICAL_PENNANT is context, NOT trade or breakout direction.
After a closed accepted upper line break, observational direction
is BULLISH; after a lower line break, BEARISH. Neither direction
grants Spot BUY, Futures SHORT, Strategy/READY/PAPER/BE/LIVE authority.

**SYMMETRICAL_TRIANGLE:** exactly six consecutive confirmed SMC
pivot anchors for the selected segment, three strictly descending
HIGH anchors, three strictly ascending LOW anchors; use a sloped
upper resistance line and sloped lower support line.
**SYMMETRICAL_PENNANT:** same six confirmed converging correction
anchors PLUS an independently right-confirmed preceding
LOW→HIGH bullish or HIGH→LOW bearish pole, yielding eight
alternating right-confirmed pivots overall. Pole magnitude ≥8%,
triangle retracement ≤65% of pole, consolidation span ≤26 bars,
and triangle must remain inside pole extremes. Pennant is not an
arbitrary symmetrical triangle or an automatic continuation side.

**Falsifiable geometry, evidence only:** six alternating swings,
10–85 bars for stand-alone triangle, 10–26 bars for pennant,
upper line falling and lower line rising, absolute upper/lower
slope balance ratio 0.45–2.2, initial channel width ≥3% of
lower boundary, width contraction ≥25% by last confirmed anchor,
middle high and low both fitted to their respective three-touch
line within ≤2% of pivot price, positive upper-minus-lower
width throughout chosen anchors, and line apex after last
confirmed pivot. These tunable SHAPE thresholds are NOT
changes to canonical entry, anti-chase, risk, RR, capital, TP/SL
or trading lane.

**Causal observational lifecycle:** UNAVAILABLE for malformed
source, insufficient/right-unconfirmed anchors or false geometry;
FORMING (UNRESOLVED) after all required pivots confirm with
no closed-bar breakout; CONFIRMED with first source-close time,
direction and breakout_direction assigned only by subsequent
closed-bar cross above/below its corresponding trendline; FAILED
on a later close through the opposite structural trendline,
or exhaustion of an unbroken FORMING apex. Fake wick-only high/low
never resolves direction. A FAILED pattern retains its historically
observed breakout_direction where one actually occurred; an
unbroken exhausted shape remains UNRESOLVED. Outputs include
source_close_time, pivot_confirmation_time, both conditional
upper/lower invalidation thresholds (NOT single speculative
entry/invalidation), upper/lower 3-touch anchors, projected
line values, contraction/fit/apex metrics, optional independently
confirmed pole anchors, reason and first confirmation/failure times.

**Nonregression:** each existing Native HTF 1H/4H/1D
pattern_evidence map includes all 14 labels from the SINGLE
approved roadmap. decision_authority=NONE,
execution_effect=NONE, ready_mutation=false,
paper_mutation=false and live_order_change=false preserved.
No additional subsystem, database, scheduler, 15th
strategy, duplicate READY owner or BE endpoint.

**Tests:** 49 new deterministic L2.3 tests cover bullish/bearish
closed breakout on both triangle and pennant, positive and
opposite-direction breakout relative to bullish/bearish pole,
right-confirmation 1/2-bar wait, FORMING=UNRESOLVED, wick-only
both sides, failures after breakout both directions,
middle-line fit false positives, parallel/slope/contraction
negative controls, missing pole/short pole/oversized retest,
no-lookahead full-future-tail equality at frozen as-of,
injected future outcome columns ignored, corrupt OHLC/times
fail-closed, no order authority. Synthetic fixtures are
NOT factual LUMIA Oct 10–11 first T0 WATCH and do not
establish historical conversion, entry precision or profit.
Full repository regression, realistic holdout and S8
compatibility review are separate required gates.

L1_SOURCE_GEOMETRY=8/8
L2_SOURCE_GEOMETRY=6/6
APPROVED_PATTERN_LABELS_IMPLEMENTED_SOURCE=14/14
L1_L2_MERGED_MAIN=NO
L3_EIGHT_STAGE_LIFECYCLE=NOT_STARTED
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
LUMIA_NATURAL_T0_REPLAY=PENDING
S8_MAIN_RECONCILIATION_REQUIRED=YES
PRODUCTION_DEPLOYMENT=NONE
CANONICAL_READY_PAPER_BE_LIVE_MUTATION=NO

**Next separate max-20-minute Chat C session:** first reconcile
the full L1/L2 PR stack against newest main and Chat B S8
without changing production, or proceed with approved L3
eight-stage causal persistence in existing Opportunity/
Generation owners on a separately gated source branch.
Do not infer L3 readiness merely from 14/14 shape detectors.


---

## 16. L3.1 Chat C source-only checkpoint — Eight-stage observational transition contract (2026-10-11)

**Scope: partial L3; eight stage labels implemented as an OPTIONAL
read-only deterministic replay function; NOT wired to live data, registry
builder, scheduler, canonical Generation, strategy, UI or READY.**
Base for this batch is the source-only Chat C/S8 main reconciled Draft
PR #1101 at exact SHA 047d71cd622b4f33848f8e33e02d6b3e351091ad.
S8 production cutover still NO-GO and frozen S7 baseline remains blocked;
this source development must not imply release readiness.

**Reused owner, unchanged snapshot schema:**
screener_v33/spot_v4/unified_opportunity_v1.py now exports
replay_movement_stages_v1() and MOVEMENT_STAGES_V1, *without*
modifying build_registry(), Opportunity SCHEMA_VERSION 1.4.0,
upstream source-normalization, identity lineage or live JSON writer.
Function receives:
- the exact existing Opportunity symbol/opportunity_id, optionally
  market_context_id;
- a sequence of externally attested causal CLOSED-BAR event facts
  (event_kind, source_close_time, timeframe, close_price,
  closed_bar_validated=True and exact symbol/opportunity_id/context);
- an optional previously returned observational state with matching
  model, opportunity/context IDs, source timestamp and no READY authority;
- an explicit evaluation cutoff (as-of).

**Eight observational movement stages:** PRE_GAINER from BASE_CONFIRMED;
EARLY_IGNITION from FIRST_RECLAIM_ACCEPTED;
ACTIVE_MOVER from IMPULSE_CONTINUATION_ACCEPTED;
HEALTHY_PULLBACK from PULLBACK_SUPPORT_HELD or valid post-expansion base;
SECOND_LEG_REACCELERATION from SECOND_LEG_RECLAIM_ACCEPTED;
POST_EXPANSION from EXPANSION_EXTENDED;
POST_EXPANSION_REJECTION from EXPANSION_REJECTED;
FAILED_IGNITION from IGNITION_FAILED. Inputs are distinct
observational EVIDENCE FACTS, not automatic BUY/SELL/SHORT instructions.
Transition edges are explicit but NOT a required fixed eight-step
linear path. POST_EXPANSION/POST_EXPANSION_REJECTION can reset to
HEALTHY_PULLBACK when new confirmed base/HL support and prior
first-leg high are still structurally valid, avoiding permanent
chase labels. The user still needs the independent SOP P3
Stage→Location→RS→Flow→Room and entry timing/risk gates.

**Causal protection and no old-generation reuse:**
event source_close_time may not be newer than evaluation cutoff;
future events are not inspected. Duplicates/older timestamps, corrupt
price, missing closed-bar attestation, unknown event, missing timeframe,
mismatched opportunity ID/symbol/context and invalid prior provenance
block further replay. Changing Opportunity or Market Context identity
discards previously persisted observational state. Source facts cannot
silently fabricate historical READY or PnL. PULLBACK requires the
previous first-leg high and held base support; SECOND_LEG requires
fresh accepted reclaim above support. A supplied old/reused Generation
ID is explicitly BLOCKED; a WATCH-only SECOND_LEG stage without an
existing fresh Generation is permitted observationally, but returns
fresh_generation_recheck_required=true and
recheck=WATCH_ONLY_WAIT_FRESH_GENERATION_NO_READY_REUSE.
No Generation ID is created by this function. Prior stage and
transition receipts are deterministic, compact (last 32 events
in current call), JSON-serializable and non-mutating.

**Explicit source-to-stage gap (not complete L3):** The function
assumes CLOSED-BAR event facts have been independently verified.
It does NOT yet translate actual Native HTF 1H/4H/15M/5M OHLCV,
SOP RSI/MACD/forward RS/flow, base/reclaim and Generation evidence
into trusted event types. It does not persist any stage in the
production Opportunity state, and has no runner or UI consumer.
Attestation, real causal replay, strict source freshness, lifecycle
continuity across absent cycles and canonical consumer boundaries
must be implemented/reviewed in later L3 sessions. Do not claim
eight-stage end-to-end operational implementation, early Telegram
WATCH or improved profitability.

**Tests:** 41 deterministic new L3.1 tests cover all eight stage
labels; post-expansion reset and fresh second-leg; early WATCH-only
without Generation; non-reuse of stale Generation; rejected
out-of-order/duplicate/future/unknown/unauthenticated evidence;
source as-of prefix invariance; strict episode/context identity
and prior model/no-authority checks; incremental replay parity;
no READY/PAPER/Telegram/BE/LIVE mutations. Fixture labels and
prices are artificial, not real LUMIA historical T0 evidence.
Main reconciled S8 source tests, frozen S7 and full repository
regression remain separate required gates.

L3_1_OBSERVATIONAL_STAGE_STATE_MACHINE=SOURCE_ONLY
EIGHT_STAGE_LABELS=8_OF_8_SOURCE_DEFINED
L3_AUTOMATIC_CAUSAL_EVIDENCE_BRIDGE=NOT_IMPLEMENTED
L3_PERSISTENCE_IN_ACTIVE_REGISTRY=NOT_IMPLEMENTED
L3_NATURAL_T0_REPLAY=NOT_IMPLEMENTED
L3_FULL_PRODUCTION_READY=NO
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S8_WRITER_FREEZE=NO_GO
S7_FROZEN_REVIEW=FAIL_PREEXISTING
MAIN_MERGE=NO
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next <=20-minute Chat C source-only batch:** L3.2 validation
of the closed-bar stage-fact adapter from existing actual
Native HTF/Opportunity/Generation sources with causal as-of
provenance and exact opportunity/context/generation joins; no
synthetic alert or duplicate persistence worker.


---

## 17. L3.2 Chat C source-only checkpoint — Actual Native HTF / Generation closed-bar evidence adapter (2026-10-11)

**Scope:** additive, OPTIONAL and READ-ONLY adapter
screener_v33/spot_v4/unified_opportunity_v1.py::
derive_movement_stage_facts_v1(). It consumes the **actual output
contract** from existing build_native_htf_structure() and
build_generation_registry(), does not call Binance, never creates
raw price/flow data, never creates a new Generation or new scheduler,
and does not alter existing build_registry()/Opportunity 1.4.0 output,
READY/strategy/entry/Telegram/BE/PAPER/LIVE, or stored JSON schema.

Source ancestry: L3.1 Draft PR #1102 at head
29fa36ff7fa44b9a63e826a88927d26a21c6b15e atop Chat C
reconciliation Draft PR #1101. Chat B S8 owns production release.
Frozen S7 strict lineage and S8 P0.5 writer-freeze remain NO-GO;
no approval for source merge into main or runtime deployment.

**Mandatory fail-closed producer identity and time boundary:**
1. Match precise existing Opportunity symbol/opportunity_id and optional
   market_context_id. Native HTF must be model
   SPOT_V4_NATIVE_HTF_STRUCTURE_V1, status PASS, complete,
   causal_boundary_verified, no decision/READY/PAPER/BE/LIVE authority.
2. Require Native HTF timeframes 1h/4h/1d status PASS,
   causal_boundary_verified and exact top-level cutoff parity.
   Every closed_bar_cutoff must be <= market_data_as_of <= evaluated_at.
   Observational freshness windows (NOT trade policy) are
   1h<=120 minutes, 4h<=480 minutes, 1d<=2880 minutes;
   no clock-unknown/unavailable/future evidence promotion.
3. Prior L3.1 stage must belong to the *same* exact Opportunity,
   Market Context, model/no-order authority; cannot have
   source/evaluated times in future. Same/older 1h closed bar is
   NO_NEW_CLOSED_HTF_BAR, never duplicate transition.
4. Existing Generation packet must match its canonical research
   model and zero order mutations; exactly one row for the
   requested opportunity, with matching symbol/context and
   nonfuture evaluation. ACTIVE_RESEARCH Generation may be
   observed only if its started_at <= source 1h closed bar. A
   fresh second-leg binding additionally demands distinct ID
   and parent_generation_id matching the prior generation chain.
   Generation never gains trade authorization from this adapter.
5. Observational pattern must be one of the approved 14 source
   labels (supported bullish evidence subset explicitly named
   in _L32_BULLISH_SHAPES). Exact 1h source cutoff, pivot-confirmed
   at <= source bar, no future pivot anchors, precise
   pattern_status/direction, and first CONFIRMED candle timestamp
   matching *current* 1h cutoff. Historical old confirmation
   cannot be reused as a new ignition. Bilateral FORMING remains
   UNRESOLVED and DOES NOT become bullish PRE_GAINER, even if
   its old pole was bearish or bullish. Bilateral CONFIRMED
   requires actual breakout_direction BULLISH.
6. Source rows are read only; injected future outcome, PnL,
   wick-only and arbitrary symbol fields do not create a fact.

**Only 5 supported stage fact types at L3.2 (not eight full
classifiers):**
- BASE_CONFIRMED: fresh newly right-confirmed *directional
  bullish* FORMING pattern pivot (or separately new confirmed
  HL after a prior expanded/rejected phase).
- FIRST_RECLAIM_ACCEPTED: source-closed bullish pattern
  first-confirmed at current 1h cutoff after prior PRE_GAINER.
- IMPULSE_CONTINUATION_ACCEPTED: bullish BOS event at exact
  source cutoff above its earlier confirmed structure level
  after EARLY_IGNITION.
- PULLBACK_SUPPORT_HELD: current right-confirmed 1h HL,
  structure price holding base/room under prior first-leg high,
  after ACTIVE_MOVER.
- SECOND_LEG_RECLAIM_ACCEPTED: first closed pattern breakout
  above independently observed reclaim line and held prior
  base after HEALTHY_PULLBACK; existing fresh generation with
  valid parent relationship may be referenced, while absent
  Generation remains strictly WATCH-only and requires new
  independent canonical recheck before any READY consideration.

The adapter emits **at most one deterministic observational fact
per new 1h closed bar** with exact timeframes/cutoffs, pattern
provenance, source model, identity, optional existing Generation
and no-order authority, consumable by L3.1 pure
replay_movement_stages_v1(). Native output can legitimately
produce NO_NEW_VERIFIED_STAGE_EVENT without a suitable fact.
This is an observation, not an automated trade plan.

**L3 gaps deliberately not guessed:** automatic evidence for
EXPANSION_EXTENDED, EXPANSION_REJECTED, IGNITION_FAILED needs
stage/location, RSI/MACD multi-TF, forward RS, flow, BTC/USDT.D,
room, and robust causal price/volume context following
SOP-ANALISIS-CRYPTO-v2.1 and shadow timing addendum V2.2.
These events remain available to the L3.1 transition contract,
but are not inferred by this L3.2 adapter. Nor does L3.2
introduce 15M/5M bridge, persistence into active Opportunity
state, scheduler, Telegram, lane confluence or natural
LUMIA T0 evidence. Synthetic tests do not prove profit.
Reference Binance's current Spot REST API general information
for exchange time provenance; **no Binance endpoint changed**.

**Testing:** 58 deterministic new L3.2 tests include all
five supported event types, real Native HTF builder integration
using controlled closed OHLC fixture, read-only replay parity,
4h/1d/1h stale/future and top-level cutoff mismatch,
late pivot and BOS confirmation, fake old breakout, bilateral
bearish-pole guards, exact Opportunity/context join,
Generation idempotency/parent/stale/start-time blockers,
injected outcome isolation, and fail-closed non-authority.
Related L1–L3/Opportunity/Generation/S8 regressions and
canonical governance must remain independent release gates.

L3_2_CAUSAL_NATIVE_STAGE_FACT_ADAPTER=SOURCE_ONLY
L3_2_SUPPORTED_STAGE_FACT_EVENTS=5_OF_8
L3_2_SYNTHETIC_UNIT_TESTS=58
L3_2_AUTOMATIC_FLOW_RS_MOMENTUM_PHASES=NOT_IMPLEMENTED
L3_2_15M_5M_ENTRY_TIMING_BRIDGE=NOT_IMPLEMENTED
L3_ACTIVE_REGISTRY_PERSISTENCE=NOT_IMPLEMENTED
L3_NATURAL_T0_REPLAY=NOT_IMPLEMENTED
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S7_FROZEN_STRICT=FAIL_PREEXISTING
S8_WRITER_FREEZE=NO_GO
MAIN_MERGE=NO
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next <=20-minute Chat C session:** L3.3 stage persistence
read model integrated into the existing Opportunity owner
as an optional, prior-identity-bound source-only projection,
with no new writer or scheduler and no changes to current
canonical READY/BE. Separately build remaining three causal
phase-fact classes using real SOP data and replay/holdout.


---

## 18. L3.3 Chat C source-only checkpoint — Opportunity-owned read-model stage continuity (2026-10-11)

**Status: SOURCE-ONLY, OPTIONAL READ-MODEL / STAGE CONTINUITY PROJECTION;
NOT ACTIVE PRODUCTION PERSISTENCE, NOT A NEW WRITER.** This change stacks
on L3.2 Draft PR #1105 exact SHA
32a21a5aa73b3898907d41783ca0f3c6f3c94da8, itself atop L3.1
#1102, S8 source reconciliation #1101, and original unmerged L1/L2
pattern PR stack. Changing latest main is NOT implicitly reconciled.
S8 production cutover and strict S7 release controls are separate gates.

**Reused canonical source boundary:** one optional pure function
project_movement_stage_registry_v1() added inside existing
screener_v33/spot_v4/unified_opportunity_v1.py.
It consumes:
- an *already-built* exact Unified Opportunity registry packet from
  build_registry() (model SPOT_V4_UNIFIED_OPPORTUNITY_V1,
  schema 1.4.0, zero READY/PAPER/LIVE authority), including the
  authoritative identity_lineage records and active flag;
- optional prebuilt Native HTF packets keyed by exact symbol, with
  the optional existing Generation research packet;
- an optional prior projection read model with exact version/model/
  absence of trading authority; an explicit as-of evaluation time.

**Per-symbol lifecycle read model, no source mutation:**
The output is an ordinary JSON-serializable
SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_PROJECTION_V1,
schema_version=1.0.0, with exactly one current retained row per
symbol (<=1000 symbols to bound source-only memory use), a compact
episode-change receipt, and counts for ACTIVE/DORMANT/currently
verified/accepted transition events. The function does not call
network/SQLite/files, does not persist this JSON anywhere,
does not alter build_registry(), active Opportunity 1.4.0 schema,
Generation identity, Strategy Matrix, READY/Telegram/PAPER/BE/LIVE,
root/cron/systemd, or any active timer/writer.

**Key safe continuity rules:**
1. Each ACTIVE registry row must have the matching
   identity_lineage symbol, exact opportunity_id, episode_index
   and active_last_cycle=true. Duplicate symbols, missing model,
   invalid registry freshness (>35 minutes), future timestamps,
   unauthorized live/order effects fail closed.
2. Previously persisted projection is only READ as caller-supplied
   data, not stored. It must match model/version, exact source owner,
   NO trade authority, nonfuture prior projection/source stage
   timestamps, and no duplicate symbols. A corrupted/future
   stage cannot silently seed the current episode.
3. The same Opportunity ID and optional Market Context ID
   allow stage continuity across regular cycles and temporary
   Opportunity absence. A missing symbol becomes DORMANT with
   its stage retained solely for historical continuity:
   presence=DORMANT, currently_verified=false,
   phase_status=DORMANT_NOT_ACTIVE_WATCH. Repeated absence
   remains dormant, not false FAILED_IGNITION.
4. Reappearance with the exact same owner-issued Opportunity ID
   restores historical WATCH context only. Any changed
   Opportunity ID or Market Context ID supersedes the old
   stage, discards that old stage as current, emits
   STAGE_EPISODE_SUPERSEDED and restarts from UNAVAILABLE.
   Reappearance without trusted L3 prior is UNKNOWN, not
   retroactive reconstruction; owner reentry grace remains
   an identity rule, not a trading timeout.
5. If Native HTF evidence is missing or invalid/stale,
   previously observed stage is historical only:
   currently_verified=false, phase_status WAIT_NATIVE_PACKET
   or WAIT_VERIFIED_NATIVE_EVIDENCE. An old PRE_GAINER/
   SECOND_LEG_REACCELERATION stage cannot by itself produce
   current trade permission. Unknown previous stage is not
   falsely replayed as a confirmed stage.
6. A fresh verified L3.2 fact is offered to L3.1 pure
   replay_movement_stages_v1() at the exact evaluation cutoff;
   only a supported accepted transition updates source stage.
   Rejected transitions preserve prior accepted stage
   with an explicit rejection status, never auto-advance.
   Same/older 1h bar is idempotent; no duplicate stage event.
7. All outputs carry decision_authority=NONE,
   execution_effect=NONE, persistence_effect=
   NONE_SOURCE_ONLY_PROJECTION and no READY/PAPER/BE/LIVE
   mutations. No new direct Binance REST call, authentication
   action, order path, or scheduler is introduced.

**Validated synthetic fixtures and actual owner packet contracts:**
44 L3.3 deterministic tests cover real build_registry()
Opportunity/identity_lineage output, optional Native HTF/L3.2
packet as real producer-shaped fact, BASE to EARLY closed-bar
continuation, same-candle idempotency, missing/invalid packet
historical retention, dormant/reappeared same episode vs new ID
or Context supersession, two-symbol isolation, JSON round-trip,
strict future/stale/duplicate/mismatched/forged prior protection,
max retained row cap, arbitrary future outcome column isolation
and no-order authorization. Integrated 566/566 selected
L1–L3/Opportunity/Generation/SMC/Native HTF/S8 safety tests PASS.
Synthetic test pass is NOT actual live runtime persistence,
natural LUMIA first T0 WATCH evidence, realized performance,
or full repo/S7/S8 production approval.

**Not implemented:** actual writer integration into the
active Unified Opportunity state file, reliable persistent
storage backed by existing owner between process restarts,
source-to-stage evidence for the remaining EXPANSION_EXTENDED,
EXPANSION_REJECTED, IGNITION_FAILED classes, 15M/5M timing
confluence, L4 three-lane continuity, natural LUMIA T0 replay
and S8 production release. Real production wiring requires
Chat B/governance approval after strict S7 and S8 NO-GO
are independently resolved. No assumption that DRY RUN
projection JSON exists on the VPS after process exit.

L3_3_OPPORTUNITY_STAGE_CONTINUITY_PROJECTION=SOURCE_ONLY
L3_3_TESTS_NEW=44
L3_3_SELECTED_REGRESSION=566_PASS
L3_ACTIVE_PERSISTENCE_WRITER=NOT_IMPLEMENTED
L3_3_LIVE_RUNTIME_STATE_FILE_MUTATION=NO
L3_CURRENT_STAGE_VERIFIED_BY_LIVE_FORWARD=NO
L3_NATURAL_T0_REPLAY=PENDING
L3_EXPANSION_REJECTION_FAILED_IGNITION_EVIDENCE=PENDING
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S7_STRICT_REVIEW=BLOCKED_BASELINE
S8_RELEASE=NO_GO_UNTIL_OWNER_REVIEW
MAIN_MERGE=NO
DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next distinct <=20-minute Chat C batch:** L3.4 complete
the three missing stage-event evidence families using
observed source/flow/RS/momentum/breakdown and natural
as-of negative fixtures. Do not call these DONE from
L3.1 synthetic transitions alone. Actual production
persistence-writer integration remains gated.


---

## 19. L3.4 Chat C source-only checkpoint — Expansion / Rejection / Failed Ignition evidence (2026-10-11)

**Status: SOURCE-ONLY, OPTIONAL PHASE-EVIDENCE CLASSIFIER, NO ACTIVE
WORKER, NO TRADING DECISION AUTHORITY.** Stacked above L3.3
Draft PR #1108 exact SHA 8e131a4b3409017ed5cd7edebbbb562330353103,
which remains downstream of L3.2 #1105, L3.1 #1102, S8
source reconciliation #1101 and the original unmerged L1/L2
14-pattern stack. This source branch is not integrated with
subsequently updated main; separate owner review required.

**Existing Unified Opportunity owner, no new collector:** The
additive pure derive_movement_phase_facts_v1() function is
implemented in screener_v33/spot_v4/unified_opportunity_v1.py.
It consumes pre-existing, externally supplied
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1 (Phase3) and
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 (Phase2) rows matching
the same Opportunity ID, symbol and Market Context ID as
an existing L3.1 observational stage. It does not fetch or
persist external data and is not called by build_registry(),
the L3.3 read projection, any runner/cron, or canonical READY.

**Actual producer evidence fields used, source-derived:**
Phase3 momentum_flow_guard includes available + closed-bar-only
momentum_5m/momentum_15m (RSI14 and slope, MACD histogram
and 15M slope, 15M EMA13-relative distance), its existing
Binance Spot Kline taker flow proxy (1H rVol and taker-buy
ratio), 15M right-confirmed SMC latest_points and
thesis_invalidation anchor. Phase2 provides causal
relative_strength.rs_slope_15m_pp and rs_slope_1h_pp
versus BTC, source cutoff provenance and BTC stress
context. Flow is a *candle proxy*, NOT trade-level CVD
or direct capital-flow measurement; no Futures OI is
fabricated. The underlying producer shapes were checked
against the actual Phase3 helper functions and Git source.

**Three additional conditional observational transitions only:**

1. EXPANSION_EXTENDED from ACTIVE_MOVER or
   SECOND_LEG_REACCELERATION if 5M candle closes above
   prior confirmed first-leg high by research observation
   margin and well above preserved base, 5M+15M bullish
   MACD, 15M RSI stronger, positive RS slopes both 15M
   and 1H, elevated 1H rVol, taker-buy participation
   stronger, and no observed BTC stress veto. This
   updates the observational first_leg_high, never TP,
   entry, margin, signal rank or chase authorization.
2. EXPANSION_REJECTED **only after** POST_EXPANSION,
   with source-closed price below established first-leg
   high but above structural base, a *new* right-confirmed
   15M LL since last stage, weak taker and sub-baseline
   rVol, RSI/MACD cooling together on 5M+15M, price
   below 15M EMA13 and forward RS slope worsening on
   both 15M and 1H. Old resistance rejection alone,
   RSI overbought alone and price decline without
   structure cannot trigger this stage.
3. IGNITION_FAILED only after EARLY_IGNITION or
   SECOND_LEG_REACCELERATION with a new right-confirmed
   15M LL after prior stage, price closing beneath
   both the preserved base support and confirmed
   Phase3 thesis-invalidation anchor, concurrent
   5M+15M MACD/RS/flow deterioration and no
   incomplete/future anchor timing. An old LL or
   weak taker alone cannot classify failure.

**Research threshold disclaimer:** prototype observation
thresholds in this pure function (e.g. expansion +12%
beyond previous high and +20% over base; rVol>=1.5 and
taker>=0.55 for extension; rVol<1.0 and taker<0.48
for rejection/failure, plus momentum/RS confluence)
are UNCALIBRATED SHADOW RESEARCH controls, not SOP
entry requirements, production admission thresholds,
guaranteed targets or evidence of improved performance.
Their numeric calibration requires natural as-of
negative/positive replay. SOP-ANALISIS-CRYPTO-v2.1.md
remains main evidence hierarchy; an independent V2.2
entry timing document was not located among accessible
Library files in this bounded session; no entry-timing
policy was altered.

**Causal and non-duplication guarantees:** every packet
must match exact owner/model/id/context, no future/
outcome/trading-effect flags, explicit 5M+15M closed-bar
cutoffs <= respective source as-of <= evaluation time,
fresh 5M <=10m, 15M <=20m, Phase2 context <=20m and
cross-owner coin-cutoff skew <=20m. New 5M close MUST
postdate the stored observational stage; future pivots
and unconfirmed thesis anchors fail closed. RS slope
must match the provenance already embedded by Phase3,
with independently complete Phase2 relative_strength.
Missing field, invalid taker bound, stale data, malformed
producer model or incomplete flow/momentum returns
WAIT/NO_MULTI_FACTOR_PHASE_CONFIRMATION, NOT a guess.
At most ONE source-only event for current 5M closed bar,
feeding existing optional L3.1 replay. No retrospective
future outcome, TP1, MFE/MAE or PnL consulted.

**Tests:** 72 new deterministic L3.4 tests include positive
three stage events, L3.1 replay integration, actual
Phase3 momentum/flow helper producer key-contract
check using artificial OHLCV, cross-owner identity and
cutoff mismatches, stale/reused LL, unavailable indicators,
RS deterioration, isolated volume/RSI false positives,
taker negative controls, future source/pivot/thesis,
BTC stress veto, no-order authority and future-outcome
column isolation. Prior L3/Opportunity/SMC/Native HTF
and selected S8 safety regression remain separate gates.
Test fixtures synthetic; no natural LUMIA T0 replay or
full-suite success and no claimed live profitability.

**Source contract correction in L3.4 final verification (additive):**
the actual upstream BTC producer uses STRONG / NEUTRAL /
WEAK / STRESS (or INSUFFICIENT if incomplete), not NORMAL.
The phase adapter now requires complete BTC context,
strict nonfuture/fresh BTC closed-bar provenance, and
blocks positive EXPANSION_EXTENDED on WEAK or STRESS;
a missing/incomplete BTC source cannot fail open.
USDT.D remains telemetry-only where so declared by
its upstream source; its sample, if provided, cannot
come from the future. Both BTC cutoff and optional
USDT.D sample are preserved in the resulting
non-authoritative event receipt. Eight additional
adversarial tests cover these guards. 72/72 new
L3.4 tests and 638/638 selected combined source/S8
regressions passed after this correction. No trade
threshold or S8 runtime authority has changed.

**Known integration blocker (MUST FIX BEFORE L3 wiring):**
Current Phase2 Unified Market Context uses
_snapshot_id(opportunity_id, observed_at) to create
market_context_id, so the context ID is SNAPSHOT-SCOPED
and can legitimately rotate every cycle despite an
unchanged Opportunity ID. Exact prior-stage
market_context_id equality in L3.3/L3.4 is an
intentional fail-closed guard, but it will prevent
normal cross-cycle stage continuation once stage rows
are actually bound to these varying Phase2 identities.
This is NOT an acceptable production-persistence
design yet. It requires an explicit, owner-approved
persistent Opportunity-episode identity plus a separately
verified current per-cycle Market Context provenance
join, including timestamped generation association
and negative cross-symbol/context controls. Do NOT
simply delete the context binding to make tests green.
The actual Phase2 _snapshot_id() behavior is now
covered by an L3.4 negative unit test.

**What remains:** 15M/5M entry-timing addendum confluence
has not been changed; L3.4 adapter is NOT called by L3.3
source-only projection or any production state writer.
A follow-up must validate the optional joining interface
and producer provenance in a frozen natural T0 LUMIA
and failed-reclaim historical replay, calibrate research
thresholds and remove any observational bias before any
owner-approved wiring. L4 persistent FAST/MEDIUM/SWING
lane evidence, UI early WATCH and Chat B S8 production
cutover remain separate. Strict S7 baseline manifest
failure remains outside Chat C ownership.

L3_4_THREE_PHASE_FACT_TYPES=SOURCE_ONLY
L3_4_NEW_TESTS=72
L3_4_SELECTED_L1_L3_S8_REGRESSION=638_PASS
L3_4_CLASSIFIER_CALIBRATION=NOT_VALIDATED_ON_NATURAL_MARKET
L3_4_PRODUCTION_EVENT_WIRING=NONE
L3_3_PRODUCTION_PERSISTENCE=NONE
L3_NATURAL_LUMIA_T0_REPLAY=PENDING
L4_THREE_LANE_CONFLUENCE=NOT_STARTED
S7_STRICT=BLOCKED_BASELINE
S8_CUTOVER=NO_GO
MAIN_MERGE=NO
DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO

**Next bounded Chat C session:** independently audit
actual producer-to-phase packet availability/joins using
frozen natural historical snapshots; verify stale/negative
LUMIA and non-mover controls; preserve source-only status.
Do not wire new writers, strategy routes, READY, S8 timers
or BE from this source branch.


---

## 20. Natural LUMIA T0 / Phase2 snapshot-ID audit — Chat C read-only checkpoint (2026-10-11)

The exact read-only evidence audit is documented in
docs/operations/CHAT_C_L3_LUMIA_NATURAL_T0_IDENTITY_AUDIT_20261011.md.
The isolated VPS audit examined real 10–11 October LUMIA
Opportunity, Market Context, Phase3 and Generation event logs
through 2026-10-11T12:05:48Z, and the retained 1M
Binance Spot price-only archive. Observed: 48 Opportunity
change events with 42 distinct Opportunity IDs; 116 Phase2
Market Context events with 116 distinct context IDs; up to
nine context IDs inside one identical Opportunity ID.
Phase3 and Generation data are event-change logs, not
immutable per-bar full replay inputs. One FRESH_GENERATION_OPENED
event exists, without READY evidence.

Real 1M OHLC-lite archive spans 2,059 consecutive minute
candles for 10 October through 11 October 10:18 UTC,
without quote volume, taker-buy, complete cross-market
context or exact frozen Phase3/Generation T0 snapshots.
The episode first_seen at 2026-10-10T06:57:27Z has
last causally closed one-minute price 0.0879 at 06:56,
NOT the later 06:57 close. Subsequent high excursions
are outcomes only, not causal entry or profit evidence.

CRITICAL: Phase1 Opportunity rows do not possess
market_context_id; Phase2 assigns a distinct
_snapshot_id(opportunity_id, observed_at) each cycle,
while Phase3 and Generation rows bind to the exact
CURRENT snapshot ID. Future cross-cycle stage projection
must preserve stable owner-issued episode identity
and separately prove exact current snapshot joins,
rather than deleting strict context protection.
No L3 persistence/source wiring changed.

NATURAL_FULL_EIGHT_STAGE_T0_REPLAY=NO_GO_SOURCE_INSUFFICIENT
PARTIAL_PRICE_CAUSAL_CUTOFF_AND_EPISODE_AUDIT=COMPLETE
L3_PHASE2_CONTEXT_IDENTITY_ROTATION=CONFIRMED_NATURAL_DATA
L3_3_CROSS_CYCLE_WRITER=NOT_IMPLEMENTED
MAIN_RECONCILIATION_WITH_S8_P09=PENDING_CHAT_B
READY_PAPER_BE_LIVE_MUTATION=NO

**Next Chat C <=20-minute session:** isolated source-only
episode/current-snapshot provenance join tests and verified
negative control, without changing production L3 runner
or S8 release authority.


---

## 21. L3.5 — Episode vs current snapshot join validation only (Chat C source-only, 2026-10-11)

Parent: d52c25a4ac85a5d2ee4d6b05770b68a35bb93966,
natural LUMIA forensic Draft PR #1114.
Chat B owns S8 merge and production. No runtime or main changes.

Added pure optional
screener_v33/spot_v4/unified_opportunity_v1.py::
validate_movement_episode_snapshot_join_v1().
This source-only helper accepts an existing Opportunity row,
single current Market Context Phase2 row, optional Phase3 and
Generation rows and an earlier episode snapshot receipt.
Stable episode key is symbol+opportunity_id+episode_index;
snapshot key is the actual Phase2
_snapshot_id(opportunity_id, observed_at), separately verified.

A current Phase2 pass requires exact symbol/Opportunity ID,
valid current context ID hash, complete causal nontrading
context, fresh nonfuture observed_at, upstream Opportunity
source provenance, confirmed BTC and coin cutoffs never
newer than market_data_as_of <= observed_at.
When supplied, downstream Phase3 and Generation must match
exact current snapshot ID, symbol and episode ID, have
valid nonfuture time and zero trading authority. Active
Generation ID must have valid nonfuture start time.
Prior provenance must match same stable episode, earlier
valid source snapshot hash and nontrading authority.
The helper reports snapshot_rotated=True when the
stable episode is unchanged but the context hash changes.
Cross-episode, mixed symbol, forged snapshot ID,
duplicate/nonmonotonic time, future or stale sources,
unauthorized execution and invalid Generation fail closed.

**Stage carryover authorization ALWAYS FALSE.** The
receipt PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY is only
source identity evidence. No L3.1/L3.2/L3.3/L3.4
strict context guard has been relaxed. No active
Opportunity output schema, stage state or writer
is changed. The prospective stage bridge still
needs independent causal history validation and
governed owner review.

20 new deterministic L3.5 tests PASS and 281/281
selected L3/Opportunity/Market Context/Generation
regressions PASS. Real LUMIA natural full eight-stage
T0 replay remains SOURCE_INSUFFICIENT, as in §20.
Full repository validation, S7 strict and S8 Chat B
release approval are independent pending gates.

L3_5_JOIN_VALIDATOR=SOURCE_ONLY
L3_5_TESTS=20_PASS
L3_5_SELECTED_REGRESSION=281_PASS
STAGE_CARRYOVER_AUTHORIZED=NO
L3_3_CROSS_CYCLE_PRODUCTION_WIRING=NO
S7_STRICT=BLOCKED
S8_CUTOVER=NO_GO
MAIN_MERGE=NONE
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO



---

## 22. L3.6 Stage Provenance Replay Validation (source-only, Chat C, 2026-10-11)

Implementation and measured source coverage:
docs/operations/CHAT_C_L3_6_STAGE_PROVENANCE_REPLAY_VALIDATION_20261011.md.

Added optional read-only review_movement_stage_provenance_v1()
in the existing Unified Opportunity owner; it calls the L3.5
validator first, then checks old source stage versus current
Market Context, Phase3, native 1h/4h/1d closed bars, thesis
invalidation, bearish structure, selected closed pattern
reclaim/BOS/HL and exact Generation lineage. Old-to-new
stage evidence is a PARTIAL causal proposal only.
stage_carryover_authorized=false and
transition_applied=false on all paths. The original
L3.5 validator and existing active L3.1–L3.4
snapshot-matching guards remain unchanged.
No new stage persistence or runtime pipeline was wired.

37 new deterministic tests PASS, 708 selected regression
tests PASS, including negative broken support, bearish
BOS/CHoCH, false reclaim, future 5M/15M/1H,
stale/current mismatched snapshot, cross-episode/
cross-symbol, missing Phase3 geometry and expired/
reused Generation. Positive fixture-only coverage
LUMIA, MBL, STRK, CHIP is PARTIAL, NOT a live
natural T0 stage claim. Real event log coverage exists
for all four, but complete reproducible historical
candle/volume/forward RS/flow/SMC packets do not:
no confirmed natural eight-stage transitions this session.

L3_6_SOURCE_PROVENANCE_REVIEW=PARTIAL_PASS
L3_6_UNIT_TESTS=37_PASS
L3_6_SELECTED_REGRESSION=708_PASS
L3_6_NATURAL_CONFIRMED_STAGE_TRANSITIONS=0
L3_6_STAGE_CARRYOVER_AUTHORIZED=NO
L3_ACTIVE_RUNTIME_PERSISTENCE=NO
S7_STRICT_GATE=BLOCKED
S8_CUTOVER=NO_GO
PRODUCTION_DEPLOYMENT=NONE

**Next separate <=20-minute batch:** design and validate
independent bounded intervening structural-event history
receipts and complete natural 5M/15M/1H/BTC/USDT.D
T0 replay negative controls before any authority review.
Git main/S8 source reconciliation is exclusively Chat B.


---

## 23. Market Movers and four-coin historical OHLCV rediscovery (Chat C, 2026-10-11)

The operator screenshot correctly challenges an overly broad
L3.6 natural data-unavailability inference. Read-only
source recheck:
docs/operations/CHAT_C_L3_6_MARKET_MOVER_CANDLE_SOURCE_RECHECK_20261011.md.

V4 Market Movers has live Binance rolling 1H/4H/24H
ticker observations; existing VPS per-coin 5m/15m/1h/4h
OHLCV/taker frame caches exist for STRK/MBL/CHIP/LUMIA
but those particular files end in September, not
the Oct 10–11 T0 interval. The public Spot 5M historical
API was independently verified to return 433 contiguous
full OHLCV/taker bars for EACH of the four symbols for
Oct 10–11 12:04 UTC; 1H and 4H historical retrieval for
all four and BTC likewise succeeded. Thus missing
one 1M outcome cache NEVER meant unavailable historical
market data.

The 24H ticker ranks and recovered public OHLCV
do not reconstruct an already-completed, immutable,
natural Phase2/Phase3/Generation Stage receipt by
themselves. Time-safe as-of SMC/RS/flow reconstruction,
BTC/USDT.D and exact episode/snapshot source joins
remain prerequisites. L3.5/L3.6 stage carryover FALSE.
No active pipeline or production data mutation.

FOUR_COIN_SPOT_OHLCV_PUBLIC=VERIFIED_RECOVERABLE
STALE_LOCAL_FRAME_CACHE=SEPTEMBER_ONLY
NATURAL_COMPLETE_T0_REPLAY=NOT_YET_VERIFIED
READY_PAPER_BE_LIVE_MUTATION=NO


---

## 24. Four-Coin Natural T0 Causal Market-Data Replay (Chat C, 2026-10-11)

Verified independent as-of public Binance Spot OHLCV
reconstruction for STRK, MBL, CHIP, LUMIA at exact
first in-window **Unified Opportunity event timestamps**.
Do NOT confuse earliest SOURCE_PROVENANCE_CHANGED
(STRK/CHIP) with creation (MBL/LUMIA), or any
of these events with later canonical READY.
Full receipt and scoped manual offline script:
docs/operations/CHAT_C_L3_FOUR_COIN_NATURAL_T0_MARKET_REPLAY_20261011.md
and docs/operations/data/CHAT_C_L3_FOUR_COIN_NATURAL_T0_PREFLIGHT_20261011.json.

Every coin has finite gap-free, fully closed
5m/15m/1h/4h/1d lookback and aligned BTC 15m/1h,
canonical SMC right-confirmed swing/structure,
existing Phase3 RSI/MACD/flow, and strict
post-hoc reconstruction cutoff. 4/4 MARKET
DATA REPLAY PASS; 10 new offline as-of negative
tests PASS and 718 selected regressions PASS.
No future TP/24H gainer outcome was used.

Importantly the first SAME-Opportunity Phase2,
Phase3 and Generation event in each cohort occurred
seconds AFTER the selected Opportunity event T0.
These later records cannot justify full Stage
evidence at that earlier T0. Previous Stage state
and complete intervening history are absent;
USDT.D as-of not verified. Hence 0/4
full natural stage carryover claims. Distinct
later downstream decision-time reconstruction
is the next research gate, not automatic READY.
L3.5/L3.6 stage_carryover_authorized=false is
unchanged; no production pipeline/service change.

FOUR_COIN_T0_MARKET_REPLAY=4_OF_4_SOURCE_AVAILABLE
FOUR_COIN_FULL_STAGE_VALIDATION=0_OF_4_UNPROVEN
NEW_TESTS=10_PASS
SELECTED_REGRESSION=718_PASS
STAGE_CARRYOVER_AUTHORIZED=FALSE
S7_S8_RELEASE_GATES=UNRESOLVED
MAIN_MERGE=NO
DEPLOYMENT=NONE


---

## 25. Existing Replay Reuse — Post-T0 Source Event Decision Cohort (Chat C, 2026-10-11)

See docs/operations/CHAT_C_L3_POST_T0_EXISTING_REPLAY_ADOPTION_AUDIT_20261011.md
and docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json.

H4 Historical Causal Replay --dry-run PASS with 239520 H3
rows / 23952 snapshots; its frozen H3 archive ends
September 24 and cannot directly replay Oct 10 T0.
Canonical and Incremental Generation replay are
existing owner tools but require different original
detection/Generation inputs. The correct pre-existing
L3 pure replay_movement_stages_v1 was reused directly
at each actual Phase2→Phase3→Generation decision
time for STRK, MBL, CHIP, LUMIA (25.597–27.962s
after each frozen Opportunity event T0).

All four post-T0 decisions occurred BEFORE any new
5M/15M/1H/4H/1D candle closed, so the frozen
market-data receipt from §24 was safely REUSED
without re-fetching Binance market history.
Phase2 reports complete context, Phase3 complete
geometry; however natural downstream change-event
rows omit original exact market_context_id
and verified prior L3 Stage facts. The existing
L3 replay correctly returned UNAVAILABLE and
WAIT_CAUSAL_STAGE_FACTS for all four, with
zero transitions. This MUST NOT be mislabeled as
four failed trading setups or READY outcomes.

Next: source-only T1 archive/Stage provenance lookup
and existing L3 replay with truly complete original
data only; do not build a new engine, fake Stage
history or enable a Stage persistence writer.
Chat B S8 and frozen S7 controls still gate any
eventual source merge and runtime activation.

REPLAY_ENGINE_REUSED=YES
NO_NEW_CANDLE_BETWEEN_T0_AND_OWNER_DECISION=4_OF_4
STAGE_REPLAY_CURRENT_VERDICT=UNAVAILABLE_4_OF_4
SOURCE_AUTHORIZED_STAGE_CARRYOVER=FALSE
PRODUCTION_DEPLOYMENT=NONE


---

## 26. T1 Prior L3 Stage Archive Forensic (Chat C source-only, 2026-10-11)

See docs/operations/CHAT_C_L3_T1_PRIOR_STAGE_ARCHIVE_PROVENANCE_20261011.md
and docs/operations/data/CHAT_C_L3_T1_EVENT_COVERAGE_RECEIPT_20261011.json.

For STRK, MBL, CHIP, LUMIA use existing prior
Oct 10 Opportunity+decision timestamps and the first
eligible 15M and 1H closed-bar T1 boundaries
for each exact same Opportunity episode.
Read original Unified owner event logs; do
not infer Stage transitions from future winners.
All 4 lack a complete Phase2→Phase3→Generation
changed-event triple after these T1 boundaries.
CHIP has Phase2/Phase3 changed-state observations,
STRK has a Phase2 change; absent event is NOT
proof of a failed periodic owner cycle.

Latest main bb77e37dea21d18ad092ab8baf5d0d562d434541
does not contain Chat C L3 source-only
movement replay, so Stage observations cannot
be presumed to exist from an active owner.
Owner latest packets are current, not immutable
prior Stage history at T1. The existing
movement replay on no fabricated Stage source
correctly remains UNAVAILABLE /
WAIT_CAUSAL_STAGE_FACTS for 4/4.

NATURAL_T1_STAGE_PROVENANCE=SOURCE_INSUFFICIENT_4_OF_4
CHANGED_EVENT_TRIPLES_AFTER_T1=0_OF_4
STAGE_CARRYOVER_AUTHORIZED=NO
NEXT=APPROVED_IMMUTABLE_STAGE_SOURCE_PROVENANCE_DESIGN
MAIN_MERGE=NO
PRODUCTION_DEPLOYMENT=NONE


---

## 27. L3.9 Immutable Stage Provenance Draft (Chat C 2026-10-11)

Design document:
docs/operations/CHAT_C_L3_9_IMMUTABLE_STAGE_PROVENANCE_DRAFT_CONTRACT_20261011.md

Proposed immutable research-only Stage receipt schema with stable
Opportunity episode and rotating verified Phase2 snapshot,
previous receipt SHA256 link, source-owner manifest hashes
for Phase2/Phase3/Native HTF/Generation, closed 5M/15M/1H/
4H/1D/BTC cutoffs, Stage transition source/first leg/base,
invalidation, fresh Generation and claimed intervening adverse
BOS/CHoCH/support/reclaim event coverage. No Stage writer
or runtime change. Existing L3.5 identity and L3.6 source
validators are unchanged.

Pure source-only validator can only return
PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER for coherent
synthetic receipts. Hash field consistency is NOT
independent archive authenticity and user asserted
bar counts do not establish complete natural event history.
The fields producer_authenticity_verified,
intervening_history_independently_verified,
stage_carryover_authorized and transition_applied
are ALWAYS false.

Prior Stage natural receipts are absent for inspected
LUMIA/MBL/STRK/CHIP episodes. Any real immutable
producer storage, parent lineage adoption or stage
migration needs explicit Chat B/S8 owner approval
after main/S7/S8 reconciliation and independent
archive proof. This is draft source-only groundwork,
not approval, merge or deployment.

L3_9_STAGE_SOURCE_SCHEMA=SOURCE_ONLY_DRAFT
L3_9_UNIT_TESTS=60_PASS
L3_9_SELECTED_REGRESSION=811_PASS
OWNER_S8_APPROVAL=PENDING
NATURAL_STAGE_ACCEPTANCE=0_OF_4
STAGE_CARRYOVER_AUTHORIZED=FALSE
MAIN_MERGE=NO
DEPLOYMENT=NONE
