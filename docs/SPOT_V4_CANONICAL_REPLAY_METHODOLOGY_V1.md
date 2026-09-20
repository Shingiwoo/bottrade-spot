# SPOT V4 Canonical Replay Methodology V1

**Status:** `CANONICAL REPLAY GOVERNANCE / DOC-ONLY / NO RUNTIME AUTHORITY`

**Repository baseline frozen for this revision:** `main@e334cfe9129e5ea69b517c146642fe75a2e4996e`

**Date:** 2026-09-15

**Scope:** Bottrade-Spot (BS), Binance Spot, PAPER/research replay. This document does **not** grant LIVE authority and does not mutate strategy, READY, Telegram, BE, orders, services, or runtime.

---

## 0. Why this document exists

Replay evidence had become distributed across architecture docs, entry/re-entry research, exit research, capital replay, temporary VPS artifacts, and chat handoffs. Several historical tests were individually valid for the question they asked but were later at risk of being interpreted as a replay of the current production architecture.

This document is the canonical methodology that must be read **before creating, running, or interpreting any new Spot replay**.

The central rule is:

> **Do not test the strategy before proving that the historical universe, discovery layer, lifecycle, and admission path feeding that strategy match the system being evaluated.**

A result may still be useful when this rule is not satisfied, but it must be labeled a **strategy stress test**, not production-parity system evidence.

Existing research documents remain evidence and are not rewritten by this methodology. Where an old research document and this methodology differ in replay governance, this methodology governs new replay work.

---

## 1. Source-of-truth order

Every replay starts by resolving current operational truth in this order:

```text
EXACT DEPLOYED GIT SHA
        ↓
DEPLOYMENT RECEIPT + RUNTIME HASH/PARITY
        ↓
CURRENT RUNTIME SOURCE / CONFIG
        ↓
CURRENT RESEARCH EVENTS / ARTIFACTS
        ↓
CURRENT GIT DOCUMENTATION
        ↓
HANDOFF / CHAT HISTORY
```

Required preflight:

```text
1. Fetch latest Git main HEAD.
2. Read README and docs/ARCHITECTURE.md.
3. Review recent merged/open PRs that affect universe, discovery, admission,
   generation, entry, exit, execution semantics, or replay tooling.
4. Inspect the deployed runtime and exact source/hash parity.
5. Read the latest deployment receipt when runtime behavior is in scope.
6. Read the relevant research documents and replay artifacts.
7. If Binance semantics are involved, re-check the current official
   Binance Spot API documentation/changelog.
8. Freeze all replay inputs and policy versions before execution.
```

Never implement a rule solely because a chat or handoff says it existed. Git/runtime evidence wins.

---

## 2. BS / BE ownership boundary

### 2.1 Bottrade-Spot (BS)

BS owns **what is tradable** and the immutable trading plan:

```text
Market / historical eligibility
→ Discovery
→ Opportunity / lineage
→ Lane / mode
→ Strategy family
→ Structure
→ Setup / regime quality
→ Entry archetype
→ Entry planner
→ Risk / structural invalidation
→ Target geometry
→ Exit profile / exit intent
→ Ranking / capital priority intent
→ Final qualification
→ CANONICAL SIGNAL PLAN
```

### 2.2 Bottrade-Execute (BE)

BE owns **how an already-authorized BS plan is executed**:

```text
Signal registry
→ Account routing
→ Capital allocation under allowed policy
→ Execution intent
→ Exchange adapter
→ Actual fill
→ Partial exit
→ stop / BE / trailing execution
→ reconciliation
→ restart recovery
```

BE must not invent a better coin, change strategy/thesis, or redesign entry/SL/TP.

Historical replay may simulate BE mechanics only to estimate realized Spot outcomes. Such simulation does not move execution ownership into BS.

---

## 3. Spot-only scope

This methodology is for **Spot**.

Do not import Futures-only mechanics into Spot replay:

```text
NO leverage
NO initial/maintenance margin
NO liquidation
NO mark-price liquidation logic
NO cross/isolated mode
NO Futures funding
```

Spot costs that may apply are:

```text
entry commission
partial-exit commissions
terminal-exit commission
slippage / modeled execution cost
quote/base/BNB commission conversion when required
```

Any Futures replay requires a separate contract.

---

## 4. Two replay classes must never be confused

### 4.1 BROAD STRATEGY STRESS TEST

Purpose:

```text
broad historical market
→ frozen strategy detector
→ measure strategy behavior / failure modes
```

Useful for:

- stress-testing structural rules;
- discovering failure archetypes;
- comparing exit mechanics on a frozen cohort;
- generating hypotheses.

It is **not** current-system performance.

### 4.2 PRODUCTION-PARITY SYSTEM REPLAY

Purpose:

```text
historical market state
→ reconstruct the system's historical selection path
→ only then evaluate strategy / entry / exit / capital
```

Only this class may be used to estimate how the current architecture would have behaved historically, subject to declared historical approximations.

Every output artifact must include:

```text
REPLAY_CLASS = BROAD_STRATEGY_STRESS_TEST
or
REPLAY_CLASS = PRODUCTION_PARITY_SYSTEM_REPLAY
```

If the label is missing, the artifact is incomplete.

---

## 5. Canonical current Spot production-parity pipeline

For a production-parity replay, the required order is:

```text
Historical Binance Spot universe
        ↓
Historical market eligibility
        ↓
V4 native discovery
        ↓
V4 tracker / recent-discovery pool
        ↓
V4 bounded admission scheduler
        ↓
V4 generation evaluator
        ↓
WATCH / ARMED / BLOCKED CURRENT GENERATION
        ↓
fresh-generation rearm
        ↓
canonical READY candidate / frozen BS plan
        ↓
INITIAL / CONTINUATION / qualified re-entry semantics
        ↓
profile-specific exit policy
        ↓
modeled or actual Spot execution lifecycle
        ↓
FINAL NET REALIZED PnL
        ↓
capital-constrained portfolio replay
```

Do **not** shortcut to:

```text
all historical symbols
→ strategy
→ TP/SL label
```

when the stated goal is current-system replay.

The architecture can evolve. Before each new replay, re-read `docs/ARCHITECTURE.md` and freeze the current exact pipeline rather than copying this diagram blindly.

---

## 6. Replay manifest: mandatory freeze before running

Every serious replay must persist a machine-readable manifest before outcomes are evaluated.

Minimum fields:

```text
replay_id
replay_class
created_at
period_start
period_end
reporting_timezone

repo_sha
runtime_path
runtime_source_hashes
config_hash / config snapshot
architecture_version
strategy_contract_version
entry_contract_version
exit_contract_version
execution_model_version
capital_model_version

market_data_source
market_data_cutoff
checkpoint_cadence
candle_close_policy
universe_policy_version
crypto_only_gate_version
historical_eligibility_model_version
historical_approximation_flags

data_gap_symbols
excluded_symbols_with_reason
random_seed if any
same_timestamp_priority_policy
same_bar_ambiguity_policy
fee_model
slippage_model
```

Thresholds/policies used in a test must be frozen in this manifest. A replay is not reproducible if the report gives results but cannot identify the exact policy that generated them.

---

## 6.1 Observation-time and closed-candle integrity

Every replay that scores future outcome must freeze an explicit
`replay_observed_at` before market outcome is evaluated.

The mandatory invariant is:

```text
decision_at + configured_outcome_horizon <= replay_observed_at
```

If false:

```text
OUTCOME_HORIZON_INCOMPLETE
→ FAIL CLOSED
```

A historical request's `endTime` is only a request boundary. It must never be
used as evidence that a returned candle was closed at replay observation time.

For every replay kline used in causal selection or outcome scoring:

```text
effective_request_end = min(requested_end, replay_observed_at)

eligible candle:
close_time <= replay_observed_at
```

For deterministic historical evidence, persist `replay_observed_at` in the
manifest/result alongside the data-source and source hashes.


## 6.2 New-entry full-plan and target integrity

A later successor/rearm entry is a new plan candidate. It must not inherit an old plan TP only for replay scoring.

```text
successor entry
→ successor invalidation
→ successor risk
→ successor target ladder
```

Where the current research contract applies:

```text
successor_tp1_distance_pct = max(4%, 2 * successor_structural_risk_pct)
successor_tp1 = successor_entry * (1 + successor_tp1_distance_pct / 100)
```

A target at or below the new entry is an integrity failure, not an instant TP.

For historical repair, prefer the frozen plan artifact and rescore only the defective field. Otherwise reproduce the exact original `replay_observed_at` plus transitive dependency snapshot and policy hashes. A planner rerun at a later observation time is not plan-selection parity solely because the top-level planner source hash is unchanged.

## 7. Historical Spot universe and eligibility

### 7.1 No current-universe backfill

Do not use today's active symbol list as if every symbol existed throughout the historical period.

Required principle:

```text
symbol may enter replay
only at/after historically supportable availability
```

Historical listing/availability may require a causal proxy when exact point-in-time `exchangeInfo` is unavailable. The proxy must be versioned and labeled.

### 7.2 Current crypto-only universe policy

As of baseline `e334cfe9129e5ea69b517c146642fe75a2e4996e`, PR #91 introduced and PR #92 documented/closed deployment of a crypto-only Spot universe gate. New production-parity replay must account for the **current universe policy** rather than silently reusing an older symbol population.

Current intent includes exclusion of non-crypto/tokenized-equity products and preservation of explicit exclusions such as stablecoin-like, commodity-backed PAXG/XAUT, and benchmark-proxy WBTC categories according to the current runtime implementation. Do not invent a suffix heuristic such as “symbol ends in B = non-crypto”; ARB is an explicit counterexample from the gate validation.

Historical replay must record whether this gate is:

```text
EXACT_POINT_IN_TIME
CURRENT_POLICY_APPLIED_CAUSALLY
or
HISTORICAL_APPROXIMATION
```

A symbol blocked by the universe policy is not a strategy rejection. It is an upstream universe exclusion and must remain a separate denominator.

### 7.3 Eligibility is not discovery

Keep these separate:

```text
HISTORICALLY_AVAILABLE
MARKET_ELIGIBLE
DISCOVERY_EVALUATED
DISCOVERED
```

A market-eligible coin is not automatically a discovered opportunity.

---

## 8. Historical market reconstruction and approximation contract

### 8.1 Usually reconstructable causally

Depending on retained historical data, the following can normally be reconstructed without future leakage:

```text
OHLCV
24h price change
24h quote volume
24h high / low
scan-to-scan return
scan-to-scan change acceleration
persistence
near-high state
volume rotation
rank / top-gainer state
closed-candle structure
```

### 8.2 Generally not exact from ordinary candle archives

The following must not be invented when point-in-time records are unavailable:

```text
historical bid/ask spread
historical best-bid/best-ask quantity
historical order-book depth / slippage curve
exact point-in-time exchangeInfo/status/filter state
exact network/API latency
exact live ticker freshness
```

Use:

```text
HISTORICAL_APPROXIMATION = true
```

and enumerate every approximated field/model.

Absence of historical evidence is **not** permission to fill it with current data silently.

### 8.3 Data gaps

Missing symbols or missing intervals must be represented as data gaps, not economic rejection.

Required reporting:

```text
requested symbols
available symbols
missing symbols
missing periods
reason if known
coverage_pct
```

Final system-level claims must state whether gaps were filled or remain unresolved.

---

## 9. Causal time policy and anti-lookahead

### 9.1 Closed information only

At checkpoint `T`, a decision may use only data that would have been available at `T` under the frozen data model.

For candle-derived structure:

```text
closed candles only
```

unless a separately versioned replay explicitly models intrabar live state.

### 9.2 No future universe leakage

Forbidden:

```text
symbol observed later
→ retroactively allowed before its first supportable availability
```

### 9.3 No future structure leakage

Forbidden:

```text
pivot requiring future candles for confirmation
→ treated as already known at earlier decision time
```

`first CHoCH/BOS` means first causal event for the current opportunity/generation, not the first event found by scanning the completed future chart.

### 9.4 No outcome-based selector

Forbidden:

```text
coin later becomes +100% mover
→ classify it as major mover at entry
```

A profile/selector must use only point-in-time features available before the decision it controls.

### 9.5 Replay is not forward evidence

Historical reconstruction must be labeled `REPLAY`/`FORENSIC`, never presented as natural forward evidence.

---

## 10. Discovery must be replayed before strategy

Current V4 discovery includes multiple source lanes. The exact values and code must be re-frozen from current runtime before each replay.

At the baseline of this document, research/runtime inspection has included concepts such as:

```text
Main Core dynamic liquidity
Leader Rotation
Gainer diagnostic / early mover evidence
Pump / promotion lane
persistence across scans
scan acceleration
near-high
volume rotation
reversal lane
```

Do not treat a lane's **scanner-evaluation membership** as actual discovery.

Required distinction:

```text
MARKET ELIGIBLE
→ SOURCE-LANE ELIGIBLE / SCANNER SELECTED
→ ANALYZER RESULT
→ ACTUAL DISCOVERED CANDIDATE
→ TRACKER / RECENT-DISCOVERY STATE
```

This distinction is mandatory because a broad pre-analyzer lane can make scanner membership look almost identical to the full market while actual discovery remains narrower downstream.

---

## 11. Tracker, recent-discovery, bounded scheduler, and generation evaluator

Production-parity replay must reconstruct state over time. Running each checkpoint as a stateless independent screen is insufficient if production uses persistence/tracker history.

Replay must preserve, under an isolated replay state path:

```text
discovery first_seen
last_seen
scan persistence
rank / acceleration history
forward/tracker lifecycle fields required by current code
recent-discovery eligibility
scheduler ordering
scheduler cap
current generation identity
acceptance / expiry state
WATCH / ARMED / BLOCKED
fresh-generation rearm
```

Never write replay state into the live runtime state directory.

If the production scheduler is bounded (for example a max-symbol budget), report both:

```text
PRE_CAP_ELIGIBLE
SELECTED_AFTER_CAP
```

and the exact deterministic ordering/ranking policy that caused selection.

---

## 12. Strategy, mode, entry archetype, exit profile are separate dimensions

Canonical research model:

```text
STRATEGY != MODE != ENTRY ARCHETYPE != EXIT PROFILE
```

Typical mode/horizon vocabulary:

```text
FAST
MEDIUM
SWING
```

Typical strategy-family vocabulary:

```text
BREAKOUT
PULLBACK
MOMENTUM
TREND FOLLOWING
REVERSAL / EXHAUSTION / RECLAIM
```

A production-parity replay must not flatten these dimensions into a single “signal type” if the current system treats them separately.

---

## 13. Entry structure research state

These rules are research contracts/evidence and must be frozen explicitly if used. They are not automatically production authority.

### 13.1 Timeframe ownership

```text
15M = structural owner / primary timing authority
5M  = execution refinement
1H  = context / secondary, non-blocking by default
```

5M must not overrule 15M owner structure.

### 13.2 INITIAL research model

```text
15M bullish structural shift / CHoCH
→ meaningful causal LH is broken
→ confirmed 15M HL
→ 1H not hard-bear
→ structural risk <= 4%
→ entry
→ structural invalidation
```

### 13.3 CONTINUATION research model

```text
15M bullish owner
→ 5M HH
→ pullback creates HL
→ retracement geometry approximately .382-.618
→ break prior HH
→ confirmed 15M HH
→ 1H not hard-bear
→ risk <= 4%
→ entry
→ structural invalidation
```

Research repeatedly found `CONTINUATION > INITIAL` directionally, but this is not permission to hard-code an unvalidated production threshold.

### 13.4 TP1 semantics

```text
minimum first tradable edge around +4%
!=
minimum resistance room of 4%
```

A research candidate used:

```text
TP1 distance >= max(4%, 2 × structural risk)
```

but exact current runtime target rules must be frozen from current code/docs for production-parity replay.

### 13.5 Structural SL

SL must represent structural invalidation.

Do not widen or tighten it solely to manufacture attractive R:R.

If risk is too wide:

```text
reduce planned size
or wait for retest
or skip current generation
```

---

## 14. Generation and re-entry lifecycle

One execution stop is not necessarily thesis death.

Required taxonomy:

```text
EXECUTION_STOP
= current attempt stopped; thesis may remain alive

GENERATION_INVALID
= current structural generation is finished; lineage may rearm

THESIS_INVALID
= owner thesis is invalid; lineage terminates
```

Identity must remain generation-scoped:

```text
opportunity_id / lineage_id
        ↓
generation_id
        ↓
plan_snapshot_id
```

A fresh generation must recompute the plan from fresh point-in-time evidence. It must not inherit stale entry/SL/TP values merely because the symbol is the same.

### 14.1 Re-entry research candidate

The strongest current research sequence is approximately:

```text
old generation stops
→ lineage remains structurally alive
→ pre-existing structural liquidity is swept
→ reclaim
→ 15M acceptance
→ meaningful 15M BOS
→ retest
→ causal 5M execution confirmation
→ fresh generation
```

Candidate research qualifier:

```text
structural risk >= 1%
structural risk <= 4%
entry remains fresh, approximately <=120m after retest
```

This remains research evidence. Do not promote it automatically from historical results.

### 14.2 Re-entry ideas already shown insufficient as universal rules

Do not silently revive these as hard rules without new evidence:

```text
raw 15M CHoCH → entry
raw 5M CHoCH re-entry
old SL sweep → reclaim → immediate buy
structural sweep → reclaim alone
volume spike alone
Fib alone
breakout-origin as universal liquidity owner
universal stop widening
displacement as a sole hard gate
```

Confirmed 15M HL has shown promising structural-liquidity quality in small subsets, but historical full-period evidence did not justify a universal production priority rule.

---

## 15. Quality / regime layer

Research showed:

```text
STRUCTURE VALID
!=
TRADE WORTHY
```

The target decision path is:

```text
STRUCTURE VALID
→ SETUP / REGIME QUALITY
→ ENTRY QUALITY
→ MARKET QUALITY
→ READY
```

Quality features may include strategy/mode context, trigger freshness, support maturity, risk geometry, anti-chase, SMC, BTC stress/context, relative strength, macro context, persistence, volume acceleration, and HTF location where current architecture exposes them causally.

Quality thresholds may not be selected using the same future period later presented as validation.

Required progression:

```text
FORENSIC / TRAIN
→ hypothesis
→ freeze
→ future holdout / shadow
→ validation
→ promotion decision
```

---

## 16. Exit profile research state

Historical research supports that runner-enabled exits can materially improve expectancy versus universal full-TP1 exits, but no one allocation is automatically a universal production rule.

Research has compared policies such as:

```text
TP1_100
60/20/20
50/20/30
30/30/40
```

and structural runner mechanics such as:

```text
TP1 partial
→ breathing room
→ TP2 partial
→ runner floor / protection
→ confirmed 5M HL
→ later bullish 5M BOS
→ tighten / ratchet without loosening
```

For major movers, wider 1H structural breathing has been a useful mechanics hypothesis. However the current Rise Profile failed as a reliable sole hard router between 5M and 1H runner management.

Therefore:

```text
Rise Profile = feature / evidence input
NOT sole hard horizon selector
```

Any exit-profile selector must be causal and frozen before outcome evaluation.

---

# PART II — SPOT EXECUTION AND REALIZED OUTCOME CONTRACT

## 17. A TP touch is not a trade win

Canonical Spot lifecycle:

```text
SIGNAL / READY PLAN
→ ENTRY ORDER ELIGIBLE
→ ENTRY FILL
→ TARGET TOUCHED
→ TARGET EXECUTED
→ PARTIAL PROFIT REALIZED
→ REMAINING POSITION
→ PROFIT PROTECTION / BE / TRAILING
→ FINAL EXIT
→ FEES + SLIPPAGE / MODELED EXECUTION COST
→ FINAL NET REALIZED PnL
```

The following are **not equivalent**:

```text
TARGET_TOUCHED
!= TARGET_EXECUTED
!= PROFIT_SECURED
!= TRADE_WIN
```

This distinction is mandatory for all new replay reports.

---

## 18. Target state machine

For every target `TPn`, track separate states.

### 18.1 TARGET_TOUCHED

Historical price evidence reaches/crosses the target according to the frozen candle/intrabar model.

This is a market-path statistic only.

### 18.2 TARGET_EXECUTED

The frozen execution model proves that an executable exit occurred.

For forward/PAPER evidence, use actual order/fill records when available.

For historical replay, this is modeled and must carry:

```text
EXECUTION_SOURCE=MODELED
```

A candle touching a target is not enough if causal order placement or intrabar ordering cannot support a fill under the frozen model.

### 18.3 PROFIT_SECURED

Profit can be secured in two distinct senses:

```text
REALIZED_SECURED_PNL
= already-executed exit PnL net of associated execution cost

PROTECTED_FLOOR_PNL
= modeled minimum total trade outcome if the current protective stop
  later executes according to the same frozen execution model
```

`PROTECTED_FLOOR_PNL` is not realized money. Keep it separate from `REALIZED_PNL`.

At every checkpoint, distinguish:

```text
REALIZED_PNL
PROTECTED_FLOOR_PNL
UNREALIZED_PNL
```

---

## 19. Entry and fill provenance

Every funded trade must state:

```text
ENTRY_SOURCE = ACTUAL | MODELED
EXECUTION_SOURCE = ACTUAL | MODELED
```

### Forward/PAPER/actual evidence

When actual execution data exists, prefer:

```text
actual executed quantity
actual average fill price
actual commission
actual commission asset
actual execution timestamp(s)
actual partial-fill sequence
```

Do not replace actual fills with planned quantity or target price.

### Historical replay

Historical candles usually cannot prove exact exchange matching behavior. A versioned execution model is mandatory.

At minimum freeze:

```text
entry order assumption
entry activation time
fill delay policy
partial-fill policy
price/slippage policy
stop execution policy
target execution policy
same-bar ambiguity policy
fee model
```

If those are not defined, report only market-path metrics such as `TARGET_TOUCHED`; do not label the result `FINAL_NET_REALIZED_PNL`.

---

## 20. Intrabar ambiguity

OHLC candles do not reveal the exact path inside the bar.

Examples:

```text
same bar reaches entry and TP
same bar reaches TP and SL
same bar reaches stop and later high
```

When event order cannot be established from finer causal data, the replay must use a frozen deterministic ambiguity policy. The existing research convention has generally been conservative (`STOP_FIRST`) for same-candle TP/SL ambiguity.

Never choose the favorable sequence trade by trade.

Required artifact field:

```text
INTRABAR_AMBIGUITY_POLICY=<versioned policy>
```

and count ambiguous trades separately.

---

## 21. Spot fees and slippage

### 21.1 Fees

Fees should be accounted **per actual/modeled fill**, including partial exits.

For actual Binance Spot evidence, commission can be charged in assets other than the reporting quote asset. Store:

```text
commission_amount
commission_asset
conversion_price
conversion_timestamp
conversion_source
commission_reporting_ccy
```

when normalization is required.

A simple `10 bps/side` sensitivity is still useful as a benchmark, but it must be labeled `FEE_SENSITIVITY_MODEL`, not actual account commission.

### 21.2 Slippage

If no historical book/depth exists, exact slippage cannot be claimed.

Use either:

```text
SLIPPAGE_MODEL=NONE
```

with an explicit limitation, or a versioned conservative model such as fixed-bps / volatility-aware / notional-aware approximation.

Do not invent historical depth.

### 21.3 No funding in Spot

Spot outcome formula contains no Futures funding term.

---

## 22. Canonical final Spot PnL

For a fully terminal Spot trade:

```text
GROSS_REALIZED_PNL
= Σ realized PnL of every partial exit
  + realized PnL of terminal remainder

FINAL_NET_REALIZED_PNL
= GROSS_REALIZED_PNL
  - entry commissions
  - exit commissions
  - modeled/actual slippage and explicit execution costs
```

All quantities must be weighted by **executed quantity**, not planned quantity.

Trade classification:

```text
WIN        = FINAL_NET_REALIZED_PNL > 0
LOSS       = FINAL_NET_REALIZED_PNL < 0
FLAT       = FINAL_NET_REALIZED_PNL = 0
UNRESOLVED = position not terminal at replay cutoff/horizon
```

An unresolved/open trade must not be counted as a realized WIN solely because it has positive realized partial profit or a positive protected floor.

Canonical realized WR:

```text
FINAL_REALIZED_WR
= WIN / (WIN + LOSS + FLAT)     # all terminal trades
```

A decisive variant may additionally report:

```text
DECISIVE_WR
= WIN / (WIN + LOSS)
```

but it must not silently discard FLAT/UNRESOLVED from the main denominator without stating so.

---

## 23. Required target-level event schema

For every target:

```text
target_level
target_price

touched_at
touch_price

execution_attempted_at
executed_at
executed_qty
executed_fraction
avg_fill_price
execution_source

fee_amount
fee_asset
fee_reporting_ccy
slippage_cost

remaining_qty

stop_before_target
stop_after_target

protected_floor_before
protected_floor_after

realized_pnl_after_target
```

If a field is unknowable historically, use `null` plus an explicit provenance/approximation field rather than fabricating a value.

---

## 24. Required terminal schema

For every terminal trade:

```text
final_exit_reason
final_exit_at
final_exit_price
final_exit_qty

gross_realized_pnl
entry_fees
exit_fees
total_fees
slippage_cost
net_realized_pnl

result = WIN | LOSS | FLAT
```

For non-terminal trades:

```text
result = UNRESOLVED
realized_pnl_to_date
protected_floor_pnl
unrealized_pnl_at_cutoff
remaining_qty
```

---

## 25. Runner and profit-retention metrics

The goal is not merely to find the strategy with the highest TP1 touch rate. The goal is to measure how effectively a strategy/profile converts market movement into retained realized profit.

Required profile-level metrics where applicable:

```text
TP1_TOUCH_RATE
TP1_EXECUTION_RATE
TP2_TOUCH_RATE
TP2_EXECUTION_RATE

REALIZED_PROFIT_AT_TP1
REALIZED_PROFIT_AT_TP2

PROFIT_SECURED_AFTER_TP1
PROFIT_SECURED_AFTER_TP2

RUNNER_GROSS_CONTRIBUTION
RUNNER_NET_CONTRIBUTION
RUNNER_GIVEBACK

PEAK_MANAGED_NET_PNL
FINAL_NET_REALIZED_PROFIT
PROFIT_RETENTION_RATIO

FINAL_REALIZED_WR
NET_PF
NET_EXPECTANCY
```

### 25.1 Preferred profit-retention denominator

To avoid an undefined “maximum achievable” oracle, freeze a managed-position metric:

```text
PEAK_MANAGED_NET_PNL(t)
= realized net PnL up to t
  + marked-to-market PnL of the remaining executed quantity at t
  - estimated terminal execution cost for that remaining quantity

PEAK_MANAGED_NET_PNL
= max over the trade lifecycle after entry
```

For trades with a positive peak:

```text
PROFIT_RETENTION_RATIO
= FINAL_NET_REALIZED_PNL / PEAK_MANAGED_NET_PNL
```

Also report:

```text
RUNNER_GIVEBACK
= max(0, PEAK_MANAGED_NET_PNL - FINAL_NET_REALIZED_PNL)
```

The mark convention and estimated exit-cost model must be frozen in the replay manifest.

Do not replace this denominator after seeing outcomes merely to improve the metric.

---

# PART III — CAPITAL-CONSTRAINED SPOT REPLAY

## 26. Equal-notional edge is not portfolio performance

These are different experiments:

```text
EQUAL-NOTIONAL STRATEGY REPLAY
= every candidate hypothetically gets the same notional

CAPITAL-CONSTRAINED PORTFOLIO REPLAY
= only candidates that can actually be funded are entered
```

Never claim that equal-notional PnL is achievable account growth when historical concurrency exceeds available capital.

---

## 27. Spot cash mechanics

In Spot, a buy consumes quote asset and creates base-asset inventory. Capital is released when executed sells return quote asset.

A rigorous simulator should process each timestamp in a frozen order, for example:

```text
1. process executable partial/final exits at T
2. deduct actual/modeled fees and execution cost
3. return net released quote cash
4. evaluate candidates eligible at T
5. rank using frozen causal priority
6. fund only while quote cash / position constraints allow
7. mark remaining candidates with explicit skip reason
```

Do not allow cash from a future exit to fund an earlier signal.

Fees should reduce available cash in a production-grade capital replay. Older gross-capacity simulations where fees were reported only as sensitivity remain valid as historical research, but must not be mislabeled as exact account replay.

---

## 28. Fixed-notional vs compounding

Always label the capital model.

```text
FIXED_NOTIONAL_CASH_RECYCLING
= profit/loss returns to cash, but future planned trade notional stays fixed

TRUE_COMPOUNDING
= future sizing changes according to a frozen equity/risk rule
```

A fixed `$300` normal entry and `$140` re-entry that recycles proceeds is not true compounding.

---

## 29. Ranking and same-timestamp priority

When capital is limited, signal ordering becomes part of economic outcome.

A production-parity replay must freeze the actual current scheduler/ranking semantics. If an alternative research ranking is tested, run it as a separate variant.

Forbidden:

```text
sort same-timestamp candidates by future PnL
sort by later peak return
select winners retrospectively
```

Required reporting:

```text
opportunities eligible
opportunities funded
SKIPPED_CASH
SKIPPED_POSITION_CAP
SKIPPED_RANK
other explicit skip reasons
capital utilization
peak concurrent positions
peak committed quote capital
```

---

# PART IV — DENOMINATORS, REPORTING, VALIDATION

## 30. Funnel denominators

At minimum, a production-parity replay should preserve separate counts for:

```text
HISTORICAL_UNIVERSE
HISTORICALLY_AVAILABLE
MARKET_ELIGIBLE
SCANNER_SELECTED
DISCOVERED
TRACKER_ACTIVE
RECENT_DISCOVERY_ELIGIBLE
SCHEDULER_PRE_CAP
ADMITTED_SELECTED
GENERATION_EVALUATED
WATCH
ARMED
BLOCKED
READY
FUNDED
ENTRY_EXECUTED
TARGET_TOUCHED
TARGET_EXECUTED
TERMINAL
EXITED
WIN
LOSS
FLAT
UNRESOLVED
```

A percentage without its denominator is incomplete.

Examples that must remain distinct:

```text
TP1_TOUCH_RATE
TP1_EXECUTION_RATE
FINAL_REALIZED_WR
DISCOVERY_TO_READY_RATE
READY_TO_FUNDED_RATE
FUNDED_TO_WIN_RATE
```

---

## 31. Core economic metrics

Do not evaluate a strategy solely on WR.

Minimum economic report:

```text
FINAL_REALIZED_WR
NET_PROFIT_FACTOR
NET_EXPECTANCY
NET_REALIZED_PNL
fees
slippage/model cost
average/median win
average/median loss
max loss streak
runner net contribution
runner giveback
profit retention
capital utilization
coverage / opportunity capture
regime/time-slice stability
```

When possible also report by:

```text
strategy family
mode
entry archetype
INITIAL vs CONTINUATION vs RE-ENTRY
exit profile
quality bucket
market regime
time cohort
```

---

## 32. January 2026 methodology correction — permanent warning

An earlier January replay used approximately:

```text
historical Binance Spot USDT universe (~429 symbols)
→ frozen structural strategy detector directly
```

and produced approximately:

```text
baseline = 6,774
INITIAL = 2,835
CONTINUATION = 3,939
qualified re-entry = 216
```

That result is permanently classified as:

```text
JAN2026_BROAD_UNIVERSE_STRATEGY_STRESS_TEST
```

It is **not**:

```text
JAN2026_CURRENT_SYSTEM_PERFORMANCE
```

Reason:

```text
current V4 discovery
tracker / recent discovery
bounded scheduler
generation evaluator
```

were not reconstructed before the strategy detector.

Do not use the broad January result to tune current production thresholds and then claim validation.

---

## 33. January production-parity replay: current reconstruction status

A causal Stage-A reconstruction has been created outside the runtime under:

```text
/mnt/spot/ext/replay/jan2026_v4_native_detection_causal_v1/
```

Stage-A purpose is only:

```text
historical market eligibility
→ current source-lane admission / scanner-evaluation membership
```

It is **not yet** full current-system performance evidence.

The Stage-A run covered 15-minute checkpoints for January 2026 using historical approximations consistent with the frozen helper semantics. A cold 1H cache covered 383 of the 429 broad-universe symbols; 46 symbols were recorded as data gaps rather than economic exclusions.

Observed Stage-A behavior showed that the pre-analyzer scanner-evaluation union can remain very broad, especially because the Pump lane admits many historically eligible symbols. This is an important correction:

> **Do not infer current discovery selectivity from source-lane membership alone. Actual analyzer discovery, tracker lifecycle, recent-discovery pool, scheduler cap, and generation evaluation still need to be replayed.**

Before any final January current-system claim, complete:

```text
Stage B
current analyzers
→ actual discovered candidates
→ tracker / recent-discovery state
→ bounded scheduler

Stage C
current generation evaluator
→ WATCH / ARMED / BLOCKED
→ fresh-generation rearm / READY eligibility

then
frozen strategy / entry
→ exit execution model
→ capital replay
```

The outstanding 46-symbol data gap must be filled or explicitly carried into the final coverage limitation.

---

## 34. January → February anti-overfit protocol

For the current correction program:

```text
1. Freeze current architecture + replay contract.
2. Complete January production-parity reconstruction.
3. Do not tune the strategy/quality thresholds from January and then
   pretend January remains validation.
4. Freeze any hypothesis intended for validation.
5. Replay February with the same frozen contract.
6. Compare funnel + realized economic metrics across both periods.
```

If January is used for training/tuning, February or later unseen evidence must become the validation set.

Any threshold change creates a **new replay version**.

---

## 35. Invalid replay conditions

A replay must fail closed or be explicitly downgraded from production-parity if any of these occur:

```text
future universe membership leakage
future candle/pivot leakage
outcome-based feature/selector
strategy applied before required current discovery path
live state files mutated by replay
missing replay manifest
unversioned thresholds
unknown data gaps silently dropped
historical spread/depth invented
TP touched counted as executed without execution model
TP1 touched counted as trade WIN
open/protected trade counted as terminal WIN
planned quantity used instead of actual fill when actual fills exist
fees omitted from claimed net PnL
Futures funding inserted into Spot PnL
same-bar ambiguity chosen favorably case-by-case
January tuning reused as January validation
capital reused before causal exit releases it
same-timestamp ranking based on future outcome
```

---

## 36. Required replay outputs

A complete replay package should contain:

```text
manifest.json
universe_coverage.json
funnel_summary.json
trade_events.jsonl or equivalent
trade_terminal_summary.json
profile_metrics.json
capital_replay.json
approximation_and_gap_report.json
replay_receipt.txt
```

The receipt should record:

```text
repo SHA
script SHA256
config/manifest SHA256
data source/cutoff
row/trade counts
period
replay class
execution source
historical approximation flags
runtime mutation = NO
service restart = NO
live order mutation = NO
```

Large research artifacts may live outside Git, but the methodology, script provenance, artifact paths/hashes, key result interpretation, and limitations must be committed to Git.

---

## 37. Relationship to existing research documents

Read this methodology together with:

```text
docs/ARCHITECTURE.md
docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md
docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md
docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md
docs/SPOT_V4_FULL_HISTORY_CAUSAL_REPLAY_V1.md
docs/SPOT_V4_SETUP_REGIME_QUALITY_AUDIT_V1.md
docs/SPOT_V4_CAPITAL_CONSTRAINED_PORTFOLIO_REPLAY_V1.md
```

Interpretation hierarchy:

```text
ARCHITECTURE / CURRENT RUNTIME
= what the current system actually owns

THIS METHODOLOGY
= how a valid new replay must reconstruct and evaluate that system

RESEARCH DOCUMENTS
= evidence, hypotheses, frozen historical experiments, and candidate policies
```

Old research results are not invalid merely because they are not production-parity. They must be interpreted according to the question and cohort they actually tested.

---

## 38. Binance Spot semantics checkpoint

For this revision, the official Binance Spot API documentation and changelog were re-checked. The current Spot API documentation continues to distinguish exchange information, market data, orders/fills, and commission semantics. Binance's 2026 changelog also includes evolving symbol-status/execution-rule semantics, reinforcing why a historical replay must not silently substitute current `exchangeInfo` for unavailable point-in-time metadata.

Official API semantics may change. Every replay that depends on exchange behavior must re-check the official docs at execution time rather than assuming this note remains current.

---

## 39. Safety / mutation declaration for methodology work

```text
DOC_IMPACT=DOC_ONLY
STRATEGY_CHANGE=NO
DISCOVERY_CHANGE=NO
ADMISSION_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
BE_CHANGE=NO
TELEGRAM_CHANGE=NO
COHORT_RESET=NO
RUNTIME_CHANGE=NO
SERVICE_RESTART=NO
LIVE_ORDER_CHANGE=NO
```

---

## 40. Canonical one-page checklist

Before replay:

```text
[ ] current main SHA verified
[ ] runtime/hash/receipt verified when production parity is claimed
[ ] latest ARCHITECTURE read
[ ] Binance Spot docs checked if semantics are relevant
[ ] replay class declared
[ ] universe policy frozen
[ ] crypto-only gate frozen
[ ] historical availability model frozen
[ ] all approximation flags declared
[ ] discovery/tracker/scheduler/generation path frozen
[ ] strategy/entry/re-entry contract frozen
[ ] exit profile frozen
[ ] execution model frozen
[ ] fee/slippage model frozen
[ ] capital/ranking model frozen
[ ] anti-lookahead assertions enabled
[ ] isolated replay state/output path used
```

After replay:

```text
[ ] funnel denominators reconciled
[ ] data gaps reported
[ ] touched != executed verified
[ ] executed != secured verified
[ ] secured != final win verified
[ ] unresolved trades excluded from terminal WR
[ ] final outcome uses NET REALIZED Spot PnL
[ ] fees/slippage provenance reported
[ ] runner contribution/giveback/retention reported
[ ] capital constraints applied causally
[ ] no outcome-based ranking/selector
[ ] time/regime stability reported
[ ] artifact/script/config hashes recorded
[ ] Git documentation updated with interpretation and limitations
[ ] no production/runtime mutation unless separately reviewed/deployed
```

The governing equation is:

```text
UNIVERSE
↓
DETECTION
↓
ADMISSION / STATE
↓
GENERATION
↓
STRATEGY / ENTRY
↓
EXECUTION
↓
EXIT
↓
FINAL NET REALIZED PnL
↓
CAPITAL
```

If an upstream layer is reconstructed incorrectly, every downstream performance statistic can be misleading.