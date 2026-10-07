# SPOT V4 — Capital Rotation V2 Session Plan

**Date:** 2026-10-07  
**Status:** PLAN / SHADOW-FIRST / NO ENTRY AUTHORITY  
**Rule:** satu sesi pengerjaan = satu PR kecil, target selesai maksimal ±20 menit  

---

## 0. Boundary

Semua PR di bawah ini wajib mempertahankan:

~~~text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
~~~

Global Taxonomy V2 T10 sudah exhaustive dan bukan lagi bottleneck utama.

Current reference:

~~~text
ACTIVE UNIVERSE              = 405
ROTATION ELIGIBLE            = 390
EXPLICITLY EXCLUDED          = 15
UNCLASSIFIED                 = 0
TAXONOMY COVERAGE            = 100%
~~~

Masalah berikutnya adalah evidence quality dan timing fidelity Capital Rotation.

---

# 0.1 Reuse-first implementation policy

Audit source/runtime confirms most Capital Rotation inputs already exist somewhere in Bottrade Spot, with several proven reference implementations also present in Futures.

Mandatory implementation order:

~~~text
AUDIT EXISTING SOURCE
→ REUSE EXISTING CANONICAL DATA
→ ADAPTER / WIRING
→ EXTEND ONLY WHERE NEEDED
→ BUILD NEW ONLY WHEN NO CANONICAL SOURCE EXISTS
~~~

Do **not** create a second implementation of the same concept when a canonical or proven source already exists.

## Existing Spot sources to reuse

~~~text
Global Taxonomy V2 T10
→ canonical sector membership / 100% resolved universe

Fresh Rotation / Market Movers
→ rank, rank movement, current mover context, existing RS evidence path

Micro Sonar
→ micro rank, micro persistence, micro volume

Unified Sonar
→ current attention / motion / evidence aggregation

Major Mover Context / Precursor
→ OI 1H/8H/24H/since-base
→ funding
→ taker buy/sell
→ global/top-account/top-position long-short context

Fast Qualification
→ 1H/15M/5M structure
→ reclaim / failed reclaim
→ accepted continuation
→ resistance authority
→ room / target feasibility
→ current RS / flow gates

SNR / resistance data
→ nearest resistance / room context

Capital Rotation replay/events
→ historical outcomes and forward raw telemetry
~~~

## Futures code is reference/reusable logic, not a runtime dependency

Useful proven Futures implementations include:

~~~text
opportunity_lifecycle.py
→ relative_strength_15m / relative_strength_1h
→ reclaim semantics

fast_room_filter.py
→ deterministic 5M/15M opposing-level room calculation

strategy_engine.py
→ open-interest context

funding.py / scan modules
→ funding context
~~~

Preferred pattern:

~~~text
Futures proven logic
→ semantic/parity reference
→ extract pure/shared helper where justified
OR
→ small Spot-native adapter with parity tests
~~~

Prohibited pattern:

~~~text
Spot Capital Rotation
→ runtime import/call into Futures application
~~~

Capital Rotation must not become operationally coupled to the Futures runtime.

## Reuse classification

### REUSE DIRECTLY

~~~text
taxonomy
sector membership
rank
volume
micro persistence
Fresh Rotation
market-mover memory
~~~

### ADAPTER / WIRING

~~~text
RS vs BTC
structure
reclaim / failed reclaim
room
base / re-accumulation
OI
funding
taker
long-short positioning
~~~

### EXTEND EXISTING

~~~text
sector 1H/4H/24H/7D aggregation
historical replay
forward validation
~~~

### GENUINELY NEW

~~~text
coin-specific Fundamental Capital Attractor
per-coin Capital Sensitivity provider/cache
Detection Episode aggregator
~~~

Sector work must **reuse T10 taxonomy as the only canonical sector base**. No new parallel taxonomy or sector-classification engine is allowed.

New coin-specific fundamental data must be produced as a cached/research provider with timestamp + provenance. Capital Rotation must not perform arbitrary web fetches every scoring cycle.

---

# 1. Session execution rule

Setiap sesi maksimum ±20 menit dan harus berhenti pada boundary yang jelas:

~~~text
read current source
→ implement one narrow change
→ targeted tests
→ docs / manifest
→ PR
→ STOP
~~~

Jangan lanjut ke sesi berikutnya dalam PR yang sama.

Jika satu scope ternyata >20 menit:

~~~text
STOP
→ split lagi
→ jangan memperbesar PR
~~~

---

# 2. PR sequence — maksimum ±20 menit per sesi

## Session 01 / PR A1 — Live RS wiring audit

**Target:** trace and document the existing RS path; do not build a new RS engine.

Reuse candidates already present:

~~~text
Spot Fresh Rotation
→ rs_1h_vs_btc_pct

Unified Sonar
→ features.rs_1h_vs_btc_pct contract

Futures opportunity_lifecycle.py
→ relative_strength_15m / relative_strength_1h reference implementation
~~~

Scope:

~~~text
- identify where Spot RS becomes null
- verify source timestamps/provenance
- compare Spot semantics with proven Futures implementation
- add diagnostic/parity fixture
- no scoring/state behavior change
~~~

Acceptance:

~~~text
root cause documented
existing canonical source chosen
no duplicate RS implementation
missing remains explicit null
next repair PR is narrowly defined
~~~

---

## Session 02 / PR A2 — Repair existing RS 1H adapter

**Target:** restore the existing Spot RS evidence path into Unified Sonar / Capital Rotation.

Preferred flow:

~~~text
existing Spot market/fresh-rotation evidence
→ Unified Sonar RS field
→ Capital Rotation adapter
~~~

Futures may be used only for parity/reference tests.

Acceptance:

~~~text
promoted-cohort rs_1h_vs_btc_pct coverage materially improves
no synthetic fallback
no Futures runtime dependency
null semantics preserved
source timestamp/provenance emitted
~~~

---

## Session 03 / PR A3 — Extend existing RS to multi-horizon projection

**Target:** reuse existing candle/market context and expose research RS horizons without creating a second market-data collector.

Fields:

~~~text
rs_15m_vs_btc_pct
rs_1h_vs_btc_pct
rs_4h_vs_btc_pct
rs_24h_vs_btc_pct
rs_15m_slope
rs_1h_slope
rs_4h_slope
~~~

Reuse Spot data first; Futures RS implementation remains a parity reference.

No state-promotion threshold change in this PR.

---

## Session 04 / PR B1 — Adapt existing Fast Qualification structure evidence

**Target:** map existing Spot structure evidence into Capital Rotation; do not create a new structure engine.

Primary source:

~~~text
sonar_fast_qualification_v1
→ structure_1h_pass
→ structure_15m_pass
→ execution_5m_pass
→ breakout_1h / breakout_15m / break5
→ reclaim5
→ failed_reclaim
→ accepted_15m
→ resistance_authority
~~~

Output contract:

~~~text
trigger_type
trigger_price
trigger_distance_pct
breakout_detected
breakout_close_accepted
reclaim_detected
retest_detected
retest_held
failed_breakout
failed_reclaim
trigger_accepted
~~~

This PR is adapter/contract work only; no new authority.

---

## Session 05 / PR B2 — Capital Rotation structure adapter activation

**Target:** consume the existing Fast Qualification / Sonar evidence to produce Capital Rotation structure-trigger evidence.

Do not independently recalculate 1H/15M/5M structure unless a required field truly does not exist.

Acceptance:

~~~text
accepted breakout/reclaim deterministic
failed breakout/reclaim deterministic
source lineage visible
missing remains null
no disagreement-producing parallel structure engine
~~~

---

## Session 06 / PR B3 — Reuse Spot room / resistance authority

**Target:** map existing Spot room evidence before considering any new room calculation.

Primary Spot sources:

~~~text
SNR nearest_resistance_room_pct
Fast Qualification resistance_authority
target_feasibility
~~~

Futures `fast_room_filter.py` is a parity/reference implementation for:

~~~text
nearest 5M/15M opposing level
room_pct
room_atr
~~~

Capital Rotation output:

~~~text
nearest_supply
major_htf_supply where existing evidence supports it
room_pct
move_consumed_pct
~~~

Do not introduce Futures runtime coupling. Room remains context, not universal BUY authority.

---

## Session 07 / PR B4 — Adapt existing base / re-accumulation evidence

**Target:** locate and reuse current Major-Mover / Sonar base-reset evidence before adding any new detector.

Output:

~~~text
base_type
base_timestamp
base_valid
reaccumulation_state
~~~

If an exact field is missing, add the smallest adapter/derived field from existing causal evidence.

Insufficient history remains explicit; do not fabricate a base.

---

## Session 08 / PR C1 — Reuse Major Mover derivatives admission

**Target:** reuse the existing Major Mover selection/admission path for bounded derivatives enrichment.

Existing Spot Major Mover Context already fetches:

~~~text
premiumIndex
openInterestHist
globalLongShortAccountRatio
topLongShortAccountRatio
topLongShortPositionRatio
takerlongshortRatio
~~~

This PR decides how Capital Rotation promoted candidates reuse that bounded source.

Do not create a second full-universe derivatives scanner.

---

## Session 09 / PR C2 — Wire existing OI reservoir evidence into Capital Rotation

**Target:** reuse existing Major Mover Context fields:

~~~text
oi_delta_1h_pct
oi_delta_8h_pct
oi_delta_24h_pct
oi_since_base_pct
open_interest_value
~~~

Capital Rotation must preserve the distinction:

~~~text
OI_RESERVOIR != OI_IMPULSE
~~~

Spot-only/futures-unavailable symbols remain eligible and explicit unavailable.

No new Binance OI fetcher unless audit proves the existing source cannot satisfy the contract.

---

## Session 10 / PR C3 — Extend existing taker/funding context with persistence

**Target:** reuse Major Mover Context for current:

~~~text
funding_rate_pct
taker_buy_sell_ratio
global_long_short_ratio
top_account_long_short_ratio
top_position_long_short_ratio
~~~

New work should be limited primarily to **persistence/sequence semantics**, not another market-data fetch path.

Output example:

~~~text
taker_ratio_latest
taker_ratio_persistence
buy_flow_state
funding_context
~~~

Acceptance:

~~~text
one taker print != persistent confirmation
existing source freshness carried through
no duplicate fetcher
no Futures runtime dependency
~~~

---

## Session 11 / PR D1 — Evidence coverage state contract

**Target:** pisahkan score tinggi dari evidence confidence.

Add:

~~~text
rotation_evidence_coverage
ignition_evidence_coverage
critical_evidence_flags
~~~

Belum ubah thresholds state.

---

## Session 12 / PR D2 — IGNITION_READY hard gate

**Target:** IGNITION_READY wajib structure accepted.

Reference:

~~~text
trigger_accepted = FALSE
→ cannot IGNITION_READY

failed breakout/reclaim
→ WAIT_RECLAIM / ROTATION_WATCH
~~~

---

## Session 13 / PR D3 — HYPER_ARMED evidence gate

**Target:** rank + volume saja tidak cukup untuk high-confidence HYPER_ARMED.

Shadow reference to validate:

~~~text
low ignition coverage
or live RS missing
→ cap state at PRE_HYPER_WATCH / partial-confidence HYPER research state
~~~

Threshold final belum dipromosikan sebelum validation.

---

## Session 14 / PR E1 — Sector breadth 1H / 4H

Add:

~~~text
breadth_positive_1h
breadth_positive_4h
sector_median_return_1h
sector_median_return_4h
~~~

---

## Session 15 / PR E2 — Sector breadth 24H / 7D

Add:

~~~text
breadth_positive_24h
breadth_positive_7d
sector_median_return_24h
sector_median_return_7d
~~~

---

## Session 16 / PR E3 — Sector excess vs BTC

Add:

~~~text
sector_excess_vs_btc_1h
sector_excess_vs_btc_4h
sector_excess_vs_btc_24h
sector_excess_vs_btc_7d
~~~

---

## Session 17 / PR E4 — Sector excess vs alt-universe

**Target:** bedakan sector-specific rotation dari broad alt beta.

Add:

~~~text
sector_excess_vs_alt_universe
breadth_velocity
~~~

---

## Session 18 / PR E5 — Sector-size normalization

**Target:** sector kecil tidak otomatis menang karena small-N.

Add:

~~~text
minimum-N confidence
small-sample shrinkage
sector-size normalization
~~~

PRIMARY drives breadth; SECONDARY tetap context-only.

---

## Session 19 / PR F1 — Fundamental Capital Attractor schema

**Target:** schema/provenance saja, belum scoring.

Families:

~~~text
catalyst_freshness
protocol_upgrade
adoption
network_usage
product_growth
token_value_capture
tokenomics
unlock_emission_risk
ecosystem_growth
institutional_or_partnership
sector_narrative
event_timing
~~~

---

## Session 20 / PR F2 — Fundamental evidence ingestion

**Target:** research-only ingestion dengan timestamp/provenance.

Rules:

~~~text
fresh catalyst != old catalyst
narrative-only explicit
missing != zero
no browser fetch as canonical scoring dependency
~~~

---

## Session 21 / PR F3 — Capital Attractor scoring

Output:

~~~text
capital_attractor_score
capital_attractor_state
capital_attractor_confidence
~~~

Fundamental tetap bukan BUY authority.

---

## Session 22 / PR F4 — Capital Sensitivity schema + calculation

Inputs where reliable:

~~~text
market_cap
circulating_float
turnover_24h
liquidity_capacity
orderbook_depth
historical_price_response_to_volume
~~~

Do not estimate deterministic future dollar inflow.

---

## Session 23 / PR F5 — Capital Confirmation projection

Expose separately:

~~~text
CAPITAL ATTRACTOR
CAPITAL SENSITIVITY
CAPITAL CONFIRMATION
~~~

Confirmation remains RS/rank/volume/OI/taker/structure.

---

## Session 24 / PR G1 — Historical Replay +3%

Add:

~~~text
plus_3_hit
first_plus_3_at
time_to_plus_3
~~~

NO_LOOKAHEAD remains mandatory.

---

## Session 25 / PR G2 — Replay multi-horizon MFE/MAE

Add:

~~~text
MFE 6H / 12H / 24H / 48H / 72H
MAE 6H / 12H / 24H / 48H / 72H
~~~

---

## Session 26 / PR G3 — Top20 / Top10 / Top5 outcomes

Add post-T0 only:

~~~text
first_top20_at
first_top10_at
first_top5_at
~~~

Future rank outcomes never feed score.

---

## Session 27 / PR G4 — Time-boxed hit-rate report

Report:

~~~text
+3 within 6H / 12H / 24H
+5 within 6H / 12H / 24H
+10 within 12H / 24H / 48H / 72H
+20 within 24H / 48H / 72H
~~~

---

## Session 28 / PR G5 — T10 validation baseline rerun

**Target:** replace stale validation blocker state after exhaustive taxonomy.

Must not reuse old performance claims as if they were T10 results.

---

## Session 29 / PR H1 — Detection Episode schema

Create causal episode model:

~~~text
episode_id
symbol
detected_at
price_at_detection
state_at_detection
ROT/IGN at detection
evidence coverage
sector
~~~

---

## Session 30 / PR H2 — Episode state transitions

Store first:

~~~text
PRE_HYPER
HYPER_ARMED
IGNITION_READY
IGNITION_ACTIVE
episode_end
~~~

---

## Session 31 / PR H3 — Episode outcome attachment

Attach post-T0:

~~~text
+3/+5/+10/+20
time-to-hit
MFE/MAE
Top20/10/5
false_rotation
failed_ignition
late_detection
missed_mover
~~~

---

## Session 32 / PR H4 — Hysteresis / debounce shadow

**Target:** reduce score-bucket/state oscillation.

Test:

~~~text
upgrade requires persistence
downgrade requires persistent degradation
hard invalidation remains immediate
~~~

---

## Session 33 / PR I1 — Operator horizon projections

Add views only:

~~~text
EARLY ROTATION  = ~12–72H
NEXT MOVER      = ~4–24H
IGNITION NOW    = ~0–6H
~~~

Same evidence, no new entry authority.

---

## Session 34 / PR I2 — UI semantics cleanup

Change:

~~~text
Rotation Universe = 390
not
Candidates = 390
~~~

Top Rotation Candidates shows promoted subset only.

---

## Session 35 / PR J1 — Calibration research

Only after evidence/replay/forward episode data is mature.

Compare:

~~~text
precision
recall
base-rate lift
lead time
MFE
MAE
false rotation
failed ignition
missed mover
chase rate
wait-too-conservative rate
~~~

No tuning from selected winners only.

---

## Session 36 / PR J2 — Promotion review

Promotion review only. No automatic authority change.

Separate:

~~~text
taxonomy_promotion_eligible
capital_rotation_model_promotion_eligible
entry_authority
~~~

Taxonomy exhaustive does not mean trading model promotable.

---

# 3. Per-session Definition of Done

Every session PR is DONE only if:

~~~text
scope fits one narrow change
targeted tests PASS
no unrelated behavior change
docs/change manifest updated
authority boundary verified
rollback/source SHA clear when runtime-facing
next session explicitly named
~~~

If the 20-minute boundary is reached before this state, stop and split the remaining scope into a new PR.

---

# 4. Global completion condition

Capital Rotation V2 optimization is complete only when:

~~~text
taxonomy remains exhaustive
+
live RS works
+
structure/room/base evidence works
+
targeted derivatives enrichment works
+
state confidence reflects evidence coverage
+
sector rotation is multi-horizon
+
fundamental attractor is separate from confirmation
+
replay measures time-to-move
+
forward episode outcomes are causal
+
calibration is denominator-based
+
NO_LOOKAHEAD remains PASS
+
entry authority remains downstream
~~~

Target architecture:

~~~text
WHY MONEY MAY ENTER
Fundamental Capital Attractor
        ↓
WHERE MONEY IS ROTATING
Sector breadth / excess strength
        ↓
WHO MAY RECEIVE IT NEXT
Rotation Potential / follower gap
        ↓
IS MONEY ACTUALLY ENTERING
RS / rank / volume / OI / taker
        ↓
IS STRUCTURE ACCEPTED
breakout / reclaim / retest / room
        ↓
Major-Mover / Fast Qualification
        ↓
Entry Decision
        ↓
Canonical READY
~~~

> FUNDAMENTAL EXPLAINS THE ATTRACTION, ROTATION SHOWS THE FLOW, STRUCTURE DECIDES THE ENTRY.
