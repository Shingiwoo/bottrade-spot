# 2026-11-01 — HYBRID STRUCTURAL/FIBONACCI M20 SHADOW-ONLY SOURCE CANDIDATE

**STATUS: SOURCE-ONLY / NOT_DEPLOYED / NOT_PROMOTED.** Existing M20 now accepts an optional, exact-generation `fib15m_shadow` evidence annotation for causal 300 closed 15M-candle low→high BOS swings. It checks source/timestamp chronology, tick-floor, BUY/SELL 0.1% fee NET≥1% at decision-time reference, and combines mature, time-bounded S/R with Fib levels 0.382–2.618. It will not jump a known mature resistance barrier with an unconfirmed extension, nor regard two lines in the same resistance zone as independent TP1/TP2; research TP2 spacing is at least 1% or 3 ticks. The preview reports required M22 recheck and maximum economic fill price. **It does not change target_plan, M21 READY, M22 PAPER, exit 60/20/20, runner V2, or add a new veto.** `FIB_PROJECTION` retains its separate type and must not be mislabelled `STRUCTURAL`. No M10 producer evidence schema for the new optional packet has been promoted, so deployment has no automatic Fibonacci target authority. Native CHoCH/BOS provenance validation, M22 full-cohort counterfactual and forward holdout remain acceptance gates. Current structural P5-A targets remain sole production owners.

---

## 2026-11-01 — M10 causal 300×15M shadow evidence adapter (not deployed)

Existing M10 now offers a pure offline research helper: `build_m10_fib15m_shadow_evidence`. A research caller must provide 300 contiguous, closed 15M candles as-of. The helper reuses actual SMC confirmed pivots and bullish CHoCH→BOS events, with prior LOW/HIGH confirmations and no later bearish retirement. M10 production still requests 120 15M candles; no extra Binance fetch or service is introduced.

M20 consumes an optional Fib shadow preview only on exact OID/GID/symbol/market-context match, verified evidence identity, and decision-time causal cutoff. It does not modify M20 canonical structural target_plan, M21 READY, M22 PAPER, Runner V2, or impose a new veto. Integration with a promoted generation producer and HTF S/R remains pending; full M22 replay/holdout is still required before promotion.

---
## 2026-11-01 — Native M10/Binance as-of spot-check and M22 STX counterfactual (research)

Historical Binance Spot 300×15m CLOSED frames were checked at the immutable M21 READY times for three previously promising Fib-replay examples:

| Coin | M21 READY (UTC) | Native SMC evidence as-of READY | Consequence |
|---|---|---|---|
| SOPHUSDT | 2026-10-30 22:15:31 | BEARISH; latest BEARISH CHOCH | NO active bullish CHOCH→BOS; previous hypothesized Fib target invalid as candidate |
| ROBOUSDT | 2026-10-30 21:45:57 | BULLISH CHOCH only; following BOS not yet confirmed | NO active confirmed sequence; previous hypothesized Fib target invalid as candidate |
| STXUSDT | 2026-10-31 13:07:29 | Active BULLISH CHOCH→BOS; confirmed LOW 0.3011 → HIGH 0.3180 | Research swing available; entry reference 0.3162 = Fib ratio ~0.89349 |

For STX, the new anchor supersedes the earlier heuristic LOW=0.2680 assumption. Fee-aware Binance Spot prices (tickSize=0.0001): Fib 1.272=0.3225 lies **below** 0.3242 PAPER fill; Fib 1.414=0.3249 yields only ~0.016% net on actual fill, below the 1% TP1 requirement. Fib 1.618=0.3284 yields ~1.094% indicative net on fill, and Fib 2.0=0.3349 yields ~3.097%; both were touched in the subsequent historical 1m bars.

The existing **native M22** `make_paper_signal`/`apply_bar`/`apply_runner_structure` replay was run on a copy of the same frozen STX signal with 160-bar causal 5m S/R runner evaluation. Unchanged baseline: CLOSED_INVALID at 2026-10-31T14:04:00Z, NET **−4.498750617%**, exactly matching PAPER. Research targets TP1=0.3284, TP2=0.3349, TP3 observational=0.3394 produced TP1 at 13:09Z, TP2 at 13:20Z, runner structural close at 13:24:59.999Z and NET **+1.500950031%**. This is a *post-hoc counterfactual*, NOT new READY authority, a forward-validated expected return, or a production-approved structural target.

**Blocking caveat:** A previously observed 4h resistance around 0.320273–0.325322 lies before/around the trade fill. The M20 candidate must pass genuine HTF supply/reclaim/breakout evidence; this 1m+5m lifecycle counterfactual does NOT independently approve those 4h constraints. The SOP v2.1 requirement for actual CHOCH/BOS disqualifies the earlier SOPH and ROBO heuristic examples from strategy performance promotion. Complete exact-generation resistance evidence, forward holdout, execution headroom, no-lookahead full cohort and native M22 regression remain pending. No new LL veto, no M21/M22 modification, no production deployment.

---
## 2026-11-01 — Full 47 close cohort causal Fib/HTF replay (research-only)

Scope: 47 filled+closed PAPER positions on 2026-10-31 WIB, including 7 legacy migrated runner closures. Data: historical Binance Spot **300 CLOSED 15M** and **160 CLOSED 1H/4H** candles as-of each immutable READY; SMC native structure_events/confirmed_pivots (3 left, 2 right); existing support_resistance ACTIVE/mature zones; current Binance exchangeInfo tick size; 1M candles and native M22 for all initial eligible Fib variations. Official historical tick-filter revisions were not separately archived.

| Frozen screening disposition | Count |
|---|---:|
| Causal active bullish CHoCH→BOS | 32/47 |
| CHoCH→BOS unavailable/not active | 15/47 |
| Fib path crosses known mature HTF resistance | 17 of 32 |
| Earliest unblocked Fib TP1 fails >=1% NET from actual PAPER fill | 6 of 32 |
| No independently separated Fib TP2 | 3 of 32 |
| First-pass Fib pair passes numerical check | 6 of 32 |

**Critical screening detail:** 3 of 6 initially numerically viable pairs (KERNEL, EIGEN, RLC) lay **inside mature ACTIVE HTF resistance** at entry/fill, so cannot be promoted without a causal breakout/reclaim. One further case (OGN) belongs to the legacy migration class; only RED and LA were outside mature supply, though nearby non-mature supply still needs confirmation. The criteria here screen a Fib pair against S/R constraints; they **do not represent fully approved mixed structural+Fibonacci plans**, and failing a shadow screen does not veto existing READY.

Native M22 target-change replay (not a fixed-close-price proxy) was conducted on all six first-pass cases, with runner structural evaluation from closed 5M for FAST and 1H for MEDIUM. **Five non-migration baselines match PAPER exactly** (state, actual close, and NET); all five experimental Fib target plans were terminal PRE_TP1_FAILURE with NET unchanged: KERNEL −5.876136364%, EIGEN −1.675316456%, RED −1.509406322%, LA −0.380650995%, RLC −0.434207161%. Thus no improvement was demonstrated on the comparable subset. OGN's archive NET +1.412391119% at 00:18 UTC belongs to the Runner V2 migration; current-M22 baseline is +1.147924851% and an alternative target simulation +2.410538002%, **non-parity, not valid ROI improvement**.

The M20 research preview was hardened after finding two evidence defects: legitimate 5M structural target lines timestamped after a 15M swing candle close were being dropped, even though known by M20 evaluation; ACTIVE mature supply covering the entry reference was ignored because its bottom was below entry. Research preview now uses the exact M20 evaluation time for line availability and returns `ENTRY_INSIDE_MATURE_HTF_RESISTANCE` (shadow-only) for occupied mature supply. Compact zones with only `bottom/base_price` remain compatible by treating missing top as base. No new LL veto; no READY, Paper or production target mutation.

Promotion remains blocked: accepted M10→M20 automatic evidence transport, complete **mixed** S/R+Fib target selection with actual per-generation mature/broken HTF supply/retest, native lifecycle replay on all *changed* hybrid plans, segregated migration exits, and out-of-sample holdout/expectancy. The six-case stress test alone does not justify a production change or a higher TP1 threshold.

---
## 2026-11-01 — FULL 47-CASE MIXED M20 / NATIVE M22 REPLAY (RESEARCH ONLY)

**NOT DEPLOYABLE, NO READY/PAPER MUTATION, NO NEW LL VETO.** This exact frozen cohort contains 47 filled+closed PAPER positions on October 31 (WIB), including seven previously documented legacy runner migration closures. Each READY received 300 closed 15M candles, closed 1H/4H contextual SnR, native SMC CHoCH/BOS and current exchangeInfo tick filtering. Historical tick revisions are not independently archived. M20 branch hybrid shadow preview used original immutable structural target lines and S/R mature zones. M22 evaluated projected TP1 again at PAPER fill. Source was not deployed.

| Screening / replay category | Count |
|---|---:|
| Native bullish CHoCH→BOS present as-of READY | 32/47 |
| No active bullish CHoCH→BOS | 15/47 |
| Entry inside mature HTF supply in mixed preview | 8/47 |
| Valid mixed preview pair (before actual fill check) | 24/47 |
| Of 24: structural+structural | 15 |
| Of 24: mixed structural/Fibonacci | 6 |
| Of 24: Fibonacci+Fibonacci | 3 |
| Fails fill-time native M22 execution geometry | 13 |
| Passes fill geometry but baseline runner migration is not parity | 4 |
| Native M22 filled + terminal and reproduces baseline, nonmigrated | 7 |
| **Sum of NET deltas across seven comparable** | **-10.037345971 percentage points** |

Of the seven comparable nonmigrated positions, **six are unchanged** (their revised TP1 is not touched before the normal invalidation / pre-TP1 failure). **LSK** changes from **+12.505937096%** baseline to **+2.468591125%** in mixed target replay: **−10.037345971 pp**. Early TP1/TP2 activates the 5M runner earlier, truncating a genuine large winner. This is a strong counterexample to automatic nearest-target selection. The 13 fill-geometry rejects are never accounted as profitable fills. Four migrations (SHELL/OGN/RE/NIL) cannot be compared, because archived max-hold cutover differs from native M22 baseline. Seven-result delta is not capital-weighted ROI or population expectancy.

### Complete per-position disposition (47 positions, sorted by immutable READY)

| Coin | Signal suffix | Actual PAPER NET % | Mixed preview gate | Proposed TP1 / TP2 | Replay NET % (comparable only) |
|---|---|---:|---|---|---:|
| SHELLUSDT | `cdf9d232` | 1.9981 | MIGRATION_NONPARITY | 0.02466 / 0.02503 | — |
| OGNUSDT | `dcab39a5` | 1.4124 | MIGRATION_NONPARITY | 0.02372 / 0.02427 | — |
| AVAUSDT | `a2e8dbed` | 3.4106 | NO_BOS | — | — |
| PUNDIXUSDT | `63956448` | 8.9094 | FILL_REJECT | 0.1056 / 0.1068 | — |
| REUSDT | `a64d85b3` | 1.5315 | MIGRATION_NONPARITY | 0.3729 / 0.377 | — |
| RSRUSDT | `a2216bcb` | 5.3886 | FILL_REJECT | 0.001379 / 0.001401 | — |
| NILUSDT | `5276ffe2` | 3.3721 | MIGRATION_NONPARITY | 0.08044 / 0.08133 | — |
| ZKCUSDT | `7ebea2b6` | 0.4404 | M22_COMPARABLE | 0.0316 / 0.0328 | 0.4404 |
| ZROUSDT | `09755aae` | -0.5332 | NO_BOS | — | — |
| WOOUSDT | `96708e17` | 2.5905 | SUPPLY_AT_REFERENCE | — | — |
| UNIUSDT | `021b53d9` | -0.6724 | SUPPLY_AT_REFERENCE | — | — |
| REZUSDT | `32b3b581` | -2.3251 | NO_BOS | — | — |
| BICOUSDT | `78b694a7` | -1.5734 | NO_BOS | — | — |
| GTCUSDT | `d9544865` | -0.6610 | FILL_REJECT | 0.21084 / 0.21345 | — |
| ESPUSDT | `b21ce59d` | -1.1509 | M22_COMPARABLE | 0.08686 / 0.08789 | -1.1509 |
| KERNELUSDT | `f6e1d2af` | -5.8761 | SUPPLY_AT_REFERENCE | — | — |
| EIGENUSDT | `48337357` | -1.6753 | SUPPLY_AT_REFERENCE | — | — |
| EDENUSDT | `d9b07531` | -0.2545 | NO_BOS | — | — |
| SOLVUSDT | `e19afe6e` | -0.5547 | NO_BOS | — | — |
| HOTUSDT | `2a05b4d2` | -1.7720 | NO_BOS | — | — |
| CKBUSDT | `2a25d09a` | -0.2814 | NO_BOS | — | — |
| ROBOUSDT | `28d33d94` | -2.5098 | NO_BOS | — | — |
| REDUSDT | `0b95379a` | -1.5094 | M22_COMPARABLE | 0.1314 / 0.133 | -1.5094 |
| SOPHUSDT | `04dd0ac7` | -9.9680 | NO_BOS | — | — |
| SPKUSDT | `3d760e53` | 1.1677 | FILL_REJECT | 0.018742 / 0.018973 | — |
| HAEDALUSDT | `82da1025` | -1.8932 | M22_COMPARABLE | 0.02519 / 0.02684 | -1.8932 |
| ZECUSDT | `ac799219` | 0.0092 | FILL_REJECT | 1261.31 / 1281.06 | — |
| LAUSDT | `6092e35f` | -0.3807 | M22_COMPARABLE | 0.0561 / 0.0568 | -0.3807 |
| TLMUSDT | `be096558` | -0.0708 | FILL_REJECT | 0.001246 / 0.001259 | — |
| RLCUSDT | `5942968e` | -0.4342 | SUPPLY_AT_REFERENCE | — | — |
| CVXUSDT | `bb6878fb` | -0.6887 | SUPPLY_AT_REFERENCE | — | — |
| LSKUSDT | `a305bee3` | 12.5059 | M22_COMPARABLE | 0.236 / 0.2428 | 2.4686 |
| REUSDT | `4ac9b543` | -0.3572 | FILL_REJECT | 0.3792 / 0.3838 | — |
| ADXUSDT | `8f14b6a5` | 1.4160 | FILL_REJECT | 0.0545 / 0.0551 | — |
| GTCUSDT | `8e84cdde` | -0.9996 | M22_COMPARABLE | 0.23528 / 0.23896 | -0.9996 |
| TOWNSUSDT | `62f72f45` | 1.6537 | NO_BOS | — | — |
| ENAUSDT | `4ae00dab` | -0.2000 | SUPPLY_AT_REFERENCE | — | — |
| ANKRUSDT | `70197bd7` | 0.3163 | FILL_REJECT | 0.00387 / 0.00391 | — |
| BEAMXUSDT | `7fe3f4ef` | 1.2653 | NO_BOS | — | — |
| CVCUSDT | `b62e2d17` | -0.2000 | NO_BOS | — | — |
| SOLVUSDT | `04584d13` | -0.5851 | SUPPLY_AT_REFERENCE | — | — |
| EDENUSDT | `3ab32fca` | 2.0045 | FILL_REJECT | 0.0573 / 0.05818 | — |
| SKYUSDT | `ac025f2f` | 0.4698 | FILL_REJECT | 0.06912 / 0.07 | — |
| BMTUSDT | `35cf0d9a` | 1.4160 | NO_BOS | — | — |
| STXUSDT | `a4705c92` | -4.4988 | FILL_REJECT | 0.3202 / 0.37 | — |
| TOWNSUSDT | `7610736c` | 0.4350 | NO_BOS | — | — |
| REDUSDT | `338a823c` | 4.3549 | FILL_REJECT | 0.1413 / 0.1499 | — |

### Constraints before any promotion

Do NOT promote the branch yet. Need genuine point-in-time breakout/retest and continuation-strength detection, a policy that preserves large structural winners rather than automatically taking nearby TP2, accepted M10-generation transport, robust 1H/4H causal confluence, validated fill-time price filters, complete as-of mixed target lifecycle replay and out-of-sample holdout. Shadow screening never becomes a new lane/LL veto or modifies immutable READY. Production retains existing P5-A structural targets and P5-B 60/20/20 Runner V2.

---
## 2026-11-01 — NET 47 signal comparison and supplemental 12-signal partial-day shadow holdout

**Calculation contract:** NET is `paper_position_accounting.realized_net_return_pct_on_initial_notional`, already including estimated fee. Sum of per-position NET percentages is **percentage-points (pp)**, not account ROI or compounding. No nominal capital-weighted PnL was calculated. The comparison always uses the **same fixed 47 signal opportunity IDs** first, with seven legacy Runner V2 migration cases held at archived baseline whenever parity is unavailable. Hybrid numbers are **research counterfactual outcomes only**, never actual fills of that plan.

### Primary 47-position cohort — closed 31 October WIB

| Scenario | NET sum (pp) across 47 signal opportunities | Mean per signal (%) | Model of rejected hybrid at fill |
|---|---:|---:|---|
| Baseline PAPER, 47 fills/terminal closes | **+14.442319714** | **+0.307283398** | Not applicable; 47 original trades recorded |
| Earliest mixed structural/Fibonacci preview, *post-hoc only*, fallback to archival baseline if no fill parity/geometry | +4.404973743 | +0.093722846 | Baseline substituted for 40; includes known-future fill eligibility, therefore NOT executable prospective policy |
| Earliest mixed preview selected as-of READY; M22 reject = no trade (0 NET), all 7 migrated held baseline | **−5.134259592** | **−0.109239566** | 19 nonmigrated selected, 7 admitted, 12 rejected; large winner LSK loses −10.037345971 pp |
| Research **Fibonacci additive only**, preserve existing structure+structure; M22 reject = no trade | **+9.469228549** | **+0.201472948** | 7 selected, 3 admitted unchanged, 4 rejected; excludes pure structural re-ranking |
| Fibonacci additive only, pre-READY +1% execution-headroom stress | +9.053711018 | +0.192632149 | 2 selected, 1 admitted unchanged (ESP), 1 reject at fill (RSR) |
| Fibonacci additive only, pre-READY +1.5% stress | +14.442319714 | +0.307283398 | 0 selections, identical to original (NOT proof of improvement) |

Source facts: **21 winners / 26 losers** among original 47. Original seven migrated runners contribute **+23.224556976 pp**; the **40 nonmigrated** contribute **−8.782237262 pp**, so the positive 47 total is heavily influenced by the incomparable migration cohort. The 47-case prospective scenarios above preserve migration results unchanged as a bookkeeping convention; **not a full, implementable 47-position hybrid strategy**. The prospective scenario's baseline-to-zero treatment for fill-rejected proposals is an explicit hypothetical *no admission = no exposure* assumption; the original immutable M21 plans were not altered. Different selection policies require pre-READY nomination, and native M22 fill-time geometry is mandatory.

### Independent chronological check — 1 November WIB, incomplete-day 12 already closed positions

| Scenario | NET sum (pp) | Mean per opportunity (%) |
|---|---:|---:|
| Baseline 12 archived PAPER | **−3.903902443** | **−0.325325204** |
| Additive Fib with 0% entry-headroom stress (PROVE passes fill; AMP fails and has 0 no-trade NET) | **−0.913399650** | **−0.076116638** |
| Additive Fib with pre-READY +1% stress (neither qualifies) | **−3.903902443** | **−0.325325204** |

PROVEUSDT native M22 baseline reproduces actual PAPER NET **+0.033302195%**, and its mixed structure/Fib replay also returns **+0.033302195%** (no TP reached). AMPUSDT proposed Fib TP1 was consumed on the archived fill; under the hypothetical admission policy, it would have **no trade**, thus avoiding an archived **−2.990502793%** position. This apparent holdout benefit comes exclusively from skipping one loser, NOT better TP/runner results. The sample is a partial ongoing day and is **NOT a prospective forward performance claim**; it can change when later terminal positions are included.

### Research-only continuation protection

M20 preview now explicitly annotates `PRESERVE_CANONICAL_STRUCTURAL_PATH` for **structural+structural** candidate pairs. A Fib augmentation receives `COMPARE_FIB_ADDITIVE_WITH_STRUCTURAL_BASELINE` and `shadow_switch_research_candidate=true`, **without changing any actual M20 target plan or M21/M22 owner**. This prevents falsely treating structural re-ranking (e.g. LSK +12.505937096% baseline → +2.468591125% re-ranked) as a proven Fibonacci improvement. The annotation is research metadata, **not** an LL veto, production gate, or prediction of future continuation. No new economic threshold has been promoted; stress scenarios are sensitivity measurements.

**Current decision:** No mode demonstrated independently validated improved TP expectancy. Keep Draft PR #1843, no merge/deploy, preserve existing structural target owner and Runner V2. Still missing full 1H/4H causal breakout/retest transport, truly unseen forward sample, and validated M22 acceptance with exchange historical tick/time. Binance Spot general REST behavior is documented in https://developers.binance.com/en/docs/products/spot/rest-api; tick filters through current `exchangeInfo`. SOP v2.1 requires distinguishing `MAGNITUDE_ROOM` from `ACTIVE_TARGET_PATH` and confirmed structural activation; no policy override is introduced.

---
# 2026-10-31 P5-B RUNNER V2 CURRENT CORE SUPERSESSION

The existing Target/Exit allocation remains `STANDARD_60_20_20_REFERENCE_V1`: TP1 realizes 60%, TP2 realizes 20%, and the remaining 20% becomes Runner. Runner activates only after TP2; TP3+ remain structural objectives and do not sell Runner.

Active Runner management is `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2`. The original entry invalidation is no longer the Runner stop after TP2. TP2 is the initial protection floor. A higher level may replace it only from fresh causal structure whose availability is after Runner activation; for Spot LONG the Runner protection cannot move downward. FAST uses closed 5m structure and a 4h maximum hold. MEDIUM uses closed 1h structure and must close by the next WIB day boundary. SWING uses closed 4h structure with a 1D guard and a 30d maximum hold. Exit reasons include Runner structural invalidation, 1D guard invalidation where applicable, and max-hold expiry. Auto BE/trailing remains disabled; no stop widening.

M20 schema 2.1.0 owns the immutable Runner rule attached to new plans; M21 schema 3.1.0 validates it and remains the sole READY owner; M22 schema 4.1.0 owns actual PAPER lifecycle, including forward-only management of immutable legacy V1 plan hashes. Production release: `7c84e05c132cfeb35cf2680918d16299f86ae20c`. Seven legacy FAST runners were production-migrated and closed by max hold with immutable historical plan fields preserved. Web/Telegram distribution fields are a separate consumer concern and remain open until Session 2.

---

# 2026-10-30 P5-B CURRENT CANONICAL SUPERSESSION

For **new Canonical READY plans compiled after the P5-B promotion**, the active exit contract is:

```text
exit_policy_id = STANDARD_60_20_20_REFERENCE_V1

TP1 allocation = 60% of ORIGINAL filled quantity
TP2 allocation = 20% of ORIGINAL filled quantity
RUNNER          = 20% of ORIGINAL filled quantity

runner activation = after TP2
runner exit       = existing structural invalidation only
auto trailing     = false
auto break-even   = false
stop widening     = forbidden
TP3+              = structural runner objectives / observations, not extra allocation
```

This supersedes older sections below that describe `FULL_TP1_V1` as the current default. Those sections remain historical contract records. Already-published READY/PAPER plans are immutable and are **not retroactively rewritten**; historical `FULL_TP1_V1` plans retain 100% TP1 economic-close semantics.

P5-A remains active: the first causal structural line with NET >=1% after the existing BUY 0.10% + SELL 0.10% fee baseline becomes TP1, lower too-close structural lines remain skipped evidence, and higher causal lines remain TP2+ without a percentage/count cap.

PAPER accounting for the promoted policy is normalized to original filled quantity = 1.0 because the current PAPER runtime does not own an actual capital or quantity field. For any realized fraction `f` at exit price `X` and fill price `E`:

```text
leg_net_return_pct =
  ((X / E) * (1 - sell_fee) - 1 - buy_fee) * 100

leg_contribution_pct_on_initial_notional =
  f * leg_net_return_pct
```

Thus TP1 realizes 0.60 of original exposure, TP2 realizes 0.20, and the 0.20 runner remains economically active until structural invalidation. TP3+ hits do not consume runner inventory.

---

# Target + Exit Contract

PRE-CUTOVER LEGACY OWNER: `current V4 target/paper-management authority`\nUNIFIED BS POST-CUTOVER OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting Phase-7 core target/exit plan

VERSION: **1.4.0**

INPUT: qualified entry geometry, structure, volatility, resistance/liquidity room, lane/strategy/profile.

OUTPUT: dynamic target ladder and exit-profile identifier/management semantics.

MAY NOT: change symbol, lane, strategy, profile, entry thesis, or delegate target invention to BE.

The +4% concept is a minimum-edge benchmark where applicable, not a universal fixed single target.


## Successor/new-plan target integrity — 2026-09-20

A new successor/rearm entry is a new BS plan candidate. Its target ladder must be derived from that plan's qualified entry and structural invalidation.

A stale TP inherited from an earlier plan may not be used to score or publish the later entry.

For the current research contract:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
TP1 anchor = actual qualified entry
```

This remains separate from resistance-room distance.

## Decision-time target audit note — 2026-09-20

For causal profile research, target geometry is evaluated against the entry
known in the frozen plan at decision time. A later paper fill is execution
evidence and must not replace the decision-time entry inside the feature
snapshot.

The current research minimum remains:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

Failure of this research contract is decomposition evidence, not automatic
strategy rejection.

## V3.2 target-geometry decomposition — 2026-09-20

A plan that fails the frozen research target contract is classified as target
geometry defect before realized outcome is interpreted:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

A later TP hit cannot retroactively make a decision-time target contract
coherent.

Current evidence shows a large Macro Scalp target-geometry mismatch. This
requires research reconciliation of the target owner; it does not authorize
synthetic entry changes, stale-target reuse, or automatic strategy blocking.

## Minimum-target tick normalization — 2026-09-20

For a LONG plan, the canonical minimum TP1 is a lower-bound contract.

After the raw target is constructed:

```text
raw_tp1_distance >= max(4%, 2R)
```

exchange-grid normalization must preserve that inequality.

Therefore:

```text
canonical minimum TP1 -> ceil to Binance tickSize
later target ladder   -> existing floor policy
```

Tick normalization must not silently convert a valid plan into
`TP1_BELOW_CURRENT_RESEARCH_CONTRACT`.

This rule does not alter entry, structural invalidation, risk cap or
resistance-room semantics.

## Phase 8D Unified BS target/exit adoption — 2026-09-22

The Unified BS final compiler adopts the Phase-7 core target/exit plan only
after exact-generation integrity checks.

Current canonical fail-closed semantics at promotion are:

```text
TP1 >= max(4%, 2R)
TP1 normalized to Binance PRICE_FILTER.tickSize
exit policy = FULL_TP1_V1
runner = false
trailing = false
stop widening = forbidden
```

Unpromoted structural-target extensions, room/resistance hypotheses and runner
policies remain research annotations and cannot alter the canonical plan.


## Default lane target ladder V1 — 2026-09-23

For a newly qualified generation, target depth no longer depends on canonical
Strategy/Profile promotion.

Capacity is:

```text
lane = null / unknown -> effective FAST -> TP1..TP3
lane = FAST           -> TP1..TP3
lane = MEDIUM         -> TP1..TP5
lane = SWING          -> TP1..TP10
```

Canonical `lane`, `strategy`, and `profile` fields remain unchanged.
The null-lane fallback controls target capacity only; it does not promote or
rewrite the Lane sector.

TP1 remains unchanged:

```text
TP1 >= max(4%, 2R)
```

Default later targets generalize the historical Spot TP2/TP3 rule:

```text
TPn = max(previous_target * 1.04, entry + (n + 1)R)
for n >= 2
```

Every generated floor is normalized upward to
`PRICE_FILTER.tickSize`, so normalization cannot lower the target beneath the
risk/spacing floor.

This default ladder is independent of room-to-resistance, ranking, Strategy and
Profile. Exact promoted structural target evidence may supersede a default
milestone in a future reviewed contract; unpromoted structural research still
has no canonical decision authority.

Exit management is unchanged:

```text
exit policy = FULL_TP1_V1
allocation  = 100% at TP1
runner      = false
trailing    = false
stop widening = forbidden
```

Therefore TP2+ are immutable plan milestones/monitoring targets in this release,
not partial-exit or runner instructions.

Already-emitted Canonical READY plans remain immutable. The Phase-8 READY
registry freezes the original plan/hash for an existing
`opportunity_id + generation_id`; this policy applies forward to newly
compiled plans/generations and cannot rewrite a published signal.

## Position vs observation lifecycle — 2026-09-24

FULL_TP1_V1 means economic exposure closes at the first TP1 hit because the
allocation is 100% at TP1 and runner/trailing are disabled.

The PAPER consumer must therefore distinguish position_state from
observation_state. TP2+ remain post-exit market-observation milestones and must
not keep the symbol capital owner active after TP1 under FULL_TP1_V1.


## PAPER PRE_TP1_FAILURE_V1 execution overlay — 2026-09-24

This is a BE/PAPER execution-management overlay. It does **not** change the
immutable BS target ladder or replace `FULL_TP1_V1` inside Canonical READY.

Forward-only policy for newly admitted PAPER positions:

```text
checkpoint 30m:
  close PAPER exposure when cumulative MFE < 0.30%

checkpoint 60m+:
  close PAPER exposure when cumulative MFE < 1.00%
```

Preconditions are: position filled, still economically open, TP1 not hit, and
structural invalidation not hit. Once the overlay closes exposure,
`position_state=CLOSED_PRE_TP1_FAILURE`; market observation continues so the
system can measure whether TP1 or invalidation would have occurred later.

The existing same-symbol trigger path remains one-position-only:

```text
TRIGGER_ONLY_NO_NEW_POSITION
additional_capital = 0
```

Trigger x2/x3/x4 context is recorded as supporting evidence at the PAPER
pre-TP1 exit. A trigger alone does not force an exit and never opens/adds
capital to the symbol.

Historical signals created before policy activation have no
`paper_position_management_policy` field and are intentionally unaffected.
Live orders remain unchanged.


## PAPER PRE_TP1_FAILURE_V2 — 2026-09-24

V2 keeps the existing 30m/60m no-follow-through gates and adds one strict
stall-after-progress gate:

```text
180m+:
  TP1 not hit
  invalidation not hit
  MFE >= 1.00%
  MFE < 2.00%
  current move <= +0.50%
  MFE - current move >= 0.75pp
  => close PAPER exposure
```

This is a PAPER execution overlay, not a BS target rewrite and not a hard
three-hour timeout. Stronger or retained progress remains open.

V2 activation may migrate currently economically OPEN pre-TP1 PAPER records
into the V2 management metadata. Closed history is not reopened.

Historical same-symbol owner violations are reconciled separately: if a
currently open PAPER record was originally admitted while an earlier filled
owner for that symbol was still economically active, its economic exposure is
closed as `CLOSED_DUPLICATE_OWNER_RECONCILIATION`. Observation history remains
available.

The existing future admission guard remains
`TRIGGER_ONLY_NO_NEW_POSITION`.


## A1 Target-vs-Capture semantic boundary — 2026-09-25

A1 freezes the distinction between **minimum edge, target map, expected move,
and exit/capture policy**.

```text
minimum edge
!= expected move
!= target ladder
!= exit decision
```

The existing canonical TP1 floor:

```text
TP1 >= max(4%, 2R)
```

is a **minimum first tradable edge / first milestone**. It is not the complete
profit objective of FAST, MEDIUM, or SWING and must not be interpreted as
"trade finished because +4% exists."

Analytical definitions for subsequent research are:

```text
EXPECTED MOVE
= causal estimate of how far the current opportunity can plausibly travel
  inside its capture horizon.

TARGET MAP
= structural/liquidity milestones along that possible path.

EXIT / CAPTURE
= policy describing when the thesis or capture is complete, invalid, exhausted,
  or horizon-expired.
```

A future Expected Move model must emit at least:

```text
minimum_edge
base_case
primary_case
stretch_case
expected_window
```

without using future outcome data at decision time.

The research objective bands are:

```text
FAST   : approximately +20% to +50% within 0–6h
MEDIUM : approximately +80% to +150% within ~1–2d
SWING  : approximately +300% to +500% within <=7d
```

These are calibration objectives only. They are not fixed TPs, not promises,
not mandatory acceptance thresholds, and may not be hardcoded as canonical
returns before A2/A3 validation.

Current runtime behavior remains unchanged:

```text
default target ladder = existing lane milestone policy
exit policy           = FULL_TP1_V1
allocation            = 100% at TP1
runner                 = false
trailing               = false
```

That behavior remains the current canonical baseline until a later evidence-
backed Target/Exit promotion explicitly supersedes it. A1 itself performs no
target or exit-policy cutover.


## Economic close freeze — 2026-10-03

PAPER economic exposure is now frozen by the **first causal close event**. The
observation lifecycle may continue after capital is closed, but a later market
observation cannot rewrite the economic exit classification.

For `FULL_TP1_V1`:

```text
TP1 first hit
=> 100% PAPER exposure CLOSED_TP1
=> position_closed_at = TP1 first_hit_at
=> later TP2+ / invalidation remain observation evidence only
=> later invalidation MUST NOT rewrite CLOSED_TP1 to CLOSED_INVALID
```

Conversely, when structural invalidation occurs before TP1, the economic result
remains `CLOSED_INVALID`. If TP1 and invalidation share the same timestamp,
the existing conservative invalid-first rule wins.

Other PAPER close events participate in the same first-event ordering:
execution rejection, duplicate-owner reconciliation, and PRE_TP1_FAILURE. The
immutable Canonical READY plan, target ladder, and observation history are not
rewritten.


## 2026-10-06 — S2 selected structural-risk propagation

Target/Exit consumes the structural invalidation selected by Qualification. Risk geometry is checked against `selected_structural_risk_pct`; the older 5M `generation_risk_pct` remains execution-candidate observability and may not define target RR for a deeper MEDIUM/SWING structural stop.

`target_plan.structural_invalidation_selection` preserves the Lane-aware selection provenance. Missing or mismatched selected structural risk fails closed as `WAIT_TARGET_GEOMETRY`.


## PR #916 S4 MEDIUM/SWING admission dependency — 2026-10-07

Phase-7 Target/Exit remains RESEARCH_ONLY; S4 does **not** promote Regime/Room,
lane-native Target/Exit research, runner policy, or a new exit policy.

The additional canonical admission rule is only:

~~~text
FAST
-> Parent/Timing dependency BYPASS
-> existing Target/Exit behavior

MEDIUM/SWING
-> Phase6 qualified exact generation
-> canonical Parent Thesis exact/current/eligible
-> canonical Lane Entry Timing exact/current/open
-> then existing Phase7 Target/Exit policy may materialize
~~~

The exact MEDIUM/SWING admission tuple is:

~~~text
opportunity_id
generation_id
market_context_id
lane
parent_thesis_id
lane_entry_timing_id
~~~

If that tuple is missing, stale, mismatched, the parent is not ACTIVE, or the
timing window is not open, Phase 7 emits
WAIT_CANONICAL_ADMISSION_DEPENDENCY and does not create a complete target/exit
plan.

This gate does not alter the existing target ladder formula, TP1 floor, exit
allocation, runner prohibition, stop-widening prohibition, or FAST behavior.
