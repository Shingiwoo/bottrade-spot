# SPOT V4 — BS Capital Rotation Layer V1

**Date:** 2026-10-06  
**Status:** IMPLEMENTATION-READY / SHADOW-FIRST  
**Repository:** Shingiwoo/bottrade-spot  
**Canonical source:** `docs/SOP_CRYPTO_CAPITAL_ROTATION_V1_1.md`  
**Initial authority:** DISCOVERY / PRIORITIZATION ONLY  
**READY / PAPER / Telegram / BE / LIVE mutation:** NONE in Phase 1

---

## 1. Objective

Add a sector-aware capital-rotation layer to Unified BS so the system can identify:

- sectors already receiving liquidity;
- funded leaders;
- followers beginning to activate;
- laggards with improving relative strength and reservoir flow;
- weak laggards that should not be treated as "cheap";
- reacceleration / second-leg candidates;
- candidates that should be promoted into the existing Major-Mover / Micro Sonar qualification stack.

The target is **Stage 3 → Stage 4** detection:

```text
SECTOR DORMANT
→ FIRST LEADER
→ BREADTH EXPANSION
→ LAGGARD / FOLLOWER RESERVOIR
→ FOLLOWER ACTIVATION   ← primary detection target
→ IGNITION
→ MAJOR MOVER
```

This layer must not create BUY authority.

---

## 2. Architecture

```text
BINANCE ACTIVE SPOT UNIVERSE
        ↓
4 × ROLLING 30D / ~120D ROTATION MEMORY
        ↓
SECTOR CLASSIFICATION
        ↓
SECTOR BREADTH + LEADER MAP
        ↓
LEADER / FOLLOWER GRAPH
        ↓
ROTATION_POTENTIAL
        +
IGNITION_NOW
        ↓
PENALTIES + CONFIDENCE
        ↓
FINAL_PRIORITY + ROTATION_STATE
        ↓
MAJOR-MOVER EARLY DETECTOR
        ↓
MICRO SONAR / FAST STRENGTH
        ↓
FAST QUALIFICATION
        ↓
SONAR ENTRY DECISION
        ↓
CANONICAL READY
```

Hard boundary:

```text
ROTATION SCORE ≠ ENTRY AUTHORITY
```

---

## 3. Proposed modules

New modules may use these names unless current-main audit finds a more appropriate existing home:

```text
screener_v33/spot_v4/capital_rotation_v1.py
screener_v33/spot_v4/capital_rotation_sector_map_v1.py
scripts/spot_v4_capital_rotation_refresh_v1.py
tests/test_spot_v4_capital_rotation_v1.py
```

Research/output path:

```text
research/spot_v4_capital_rotation_v1/
    latest.json
    sector_map.json
    candidates.json
    outcomes.jsonl
    summary.json
```

Do not duplicate evidence already produced by existing Market Mover, Major-Mover Precursor, Micro Sonar, or Sonar Fast Qualification. Reuse causal telemetry/provenance when available.

Known downstream code paths that must remain authoritative:

```text
screener_v33/spot_v4/sonar_fast_qualification_v1.py
screener_v33/spot_v4/sonar_entry_decision_v1.py
```

---

## 4. Historical memory contract

Default = 4 non-overlapping rolling 30D blocks.

For block k:

```text
R30[k] = ((Close_end[k] / Close_start[k]) - 1) × 100
```

Where:

```text
k=0 latest 30D
k=1 previous 30D
k=2 60–90D ago
k=3 90–120D ago
```

Trajectory deltas:

```text
ΔR1 = R30[0] - R30[1]
ΔR2 = R30[1] - R30[2]
ΔR3 = R30[2] - R30[3]

TRAJECTORY_RAW =
0.50×ΔR1
+0.30×ΔR2
+0.20×ΔR3

TRAJECTORY_SCORE =
percentile_rank(TRAJECTORY_RAW) × 100
```

Never compare raw trajectory across universes without normalization.

For new listings, preserve available history and lower confidence. Do not synthesize missing 30D blocks.

---

## 5. Relative strength

For each horizon h:

```text
RS_h = ReturnCoin_h - ReturnBTC_h
```

Required horizons:

```text
15M / 1H / 4H / 24H / 7D / 30D
```

Historical RS acceleration follows the same weighted-delta concept as return trajectory:

```text
ΔRS1 = RS30[0] - RS30[1]
ΔRS2 = RS30[1] - RS30[2]
ΔRS3 = RS30[2] - RS30[3]

RS_ACCEL_RAW =
0.50×ΔRS1
+0.30×ΔRS2
+0.20×ΔRS3

RS_ACCELERATION_SCORE =
percentile_rank(RS_ACCEL_RAW) × 100
```

Live RS slope is separate and belongs to IGNITION_NOW.

### A2 live RS source contract

For the current 1H live RS component, Capital Rotation reuses the existing
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 causal market-context output. It does not
recalculate coin/BTC returns inside Capital Rotation and does not use Futures
as a runtime dependency.

~~~text
Unified Market Context
  relative_strength.coin_vs_btc_1h_pct_points
        ↓
Capital Rotation live context
  live_rs_1h_pct_points
        ↓
percentile normalization
        ↓
live_rs_score
~~~

A row is admissible only when the Unified Market Context source is causal,
not future-dated, both coin/BTC closed-bar cutoffs are valid, and
market_data_as_of is no older than the existing Capital Rotation stale-live
boundary of 900 seconds. Missing, stale, future, unverified, or invalid source
data remains explicit null; there is no zero fill and no rank/24H proxy.

Field-level provenance records the source model/schema, opportunity/context
identity, observed/data-as-of timestamps, coin/BTC closed-bar cutoffs, age,
semantics, and the raw 1H RS value.

### A3 multi-horizon live RS projection

A3 extends the same causal source; it does not add a parallel market-data
collector.

~~~text
existing 5M closed candles
→ RS 15M / 1H / 4H
→ previous 15M / 1H / 4H
→ slope 15M / 1H / 4H

existing 15M closed-candle request
60 bars → 120 bars
→ RS 24H
~~~

The Binance endpoint and request count do not change. The wider 15M payload
stays below the documented 1000-kline maximum and retains the same request
weight class.

Capital Rotation exposes:

~~~text
live_rs_projection.rs_15m_vs_btc_pct
live_rs_projection.rs_1h_vs_btc_pct
live_rs_projection.rs_4h_vs_btc_pct
live_rs_projection.rs_24h_vs_btc_pct
live_rs_projection.rs_15m_slope
live_rs_projection.rs_1h_slope
live_rs_projection.rs_4h_slope
~~~

live_rs_score remains normalized only from the existing 1H RS value. A3 adds
research projection/observability only; it does not change score weights,
thresholds, state gates, or downstream trading authority.


### B1 Fast Qualification structure adapter contract

B1 introduces a research-only adapter around existing Spot structure evidence.
It does not recalculate candles, BOS/CHoCH, EMA acceptance, S/R, reclaim, or
execution structure.

Primary source:

~~~text
SPOT_V4_SONAR_FAST_QUALIFICATION_V1
  setup_1h.pass
  structure_15m.pass / accepted
  execution_5m.pass / breakout / reclaim
  decision_snapshot.breakout_1h / breakout_15m / breakout_5m
  decision_snapshot.current_reclaim_failure
  support_resistance.fast_resistance_authority
  S/R accepted_retest evidence

SPOT_V4_UNIFIED_ATTENTION_SONAR_V1
  decay_flags.FAILED_BREAKOUT
~~~

Projected B1 contract:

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

trigger_price is never copied from price_at_decision. It remains null unless
an upstream source emits an explicit trigger level.

trigger_accepted is structure-only and fail-closed:

~~~text
1H setup pass
+ 15M accepted
+ 5M execution pass
+ breakout or reclaim event
+ no explicit failed breakout
+ no explicit failed reclaim
→ trigger_accepted = true
~~~

If the explicit failed-breakout source is unavailable, acceptance remains
null rather than assuming no failure.

B1 only defines and validates the adapter contract. It does not wire the
contract into Capital Rotation scoring/state; that boundary belongs to B2.

---

## 6. Sector breadth

For each sector compute at minimum:

```text
breadth_10  = count(return_30D >= 10%) / N
breadth_20  = count(return_30D >= 20%) / N
breadth_30  = count(return_30D >= 30%) / N
breadth_50  = count(return_30D >= 50%) / N
breadth_100 = count(return_30D >= 100%) / N
```

Reference weighted breadth:

```text
BREADTH_RAW =
0.30×breadth_10
+0.25×breadth_20
+0.20×breadth_30
+0.15×breadth_50
+0.10×breadth_100
```

Normalize against sectors in the same snapshot.

One vertical coin with weak breadth must remain an isolated mover, not a hot sector.

---

## 7. Dual score

### 7.1 ROTATION_POTENTIAL

Question answered:

> Is this coin structurally plausible as a next recipient of sector liquidity?

All sub-scores are 0–100.

```text
ROTATION_POTENTIAL =
0.25×SectorStrengthScore
+0.20×TrajectoryScore
+0.15×RSAccelerationScore
+0.10×LaggardGapScore
+0.10×OIReservoirScore
+0.10×RoomScore
+0.10×BaseStructureScore
```

Sector strength:

```text
SECTOR_STRENGTH_SCORE =
0.40×BreadthScore
+0.25×percentile(SectorMedianRS30)
+0.20×percentile(BreadthAcceleration)
+0.15×LeaderDensityScore

LeaderDensity =
count(sector coins return_30D >= +50%) / N_sector × 100
```

Apply sector coverage dampening for small sectors.

### 7.2 IGNITION_NOW

Question answered:

> Is liquidity actually beginning to enter now?

```text
IGNITION_NOW =
0.15×LiveRSScore
+0.20×RankVelocityScore
+0.15×VolumeAccelerationScore
+0.10×OIImpulseScore
+0.15×ImmediateBuyFlowScore
+0.15×StructureTriggerScore
+0.10×PricePersistenceScore
```

Interpretation:

- OIReservoir = 4H / 8H / 24H / since-base buildup.
- OIImpulse = 15M / 1H immediate change.
- Reservoir strong + immediate weak = PRE_HYPER / WATCH.
- Reservoir strong + immediate strong + accepted trigger = IGNITION candidate.

### 7.3 Final priority

```text
FINAL_PRIORITY =
clamp(
    0.60×ROTATION_POTENTIAL
  + 0.40×IGNITION_NOW
  - PENALTY_TOTAL,
  0,
  100
)
```

Final priority is for ordering only. State must remain two-dimensional.

---

## 8. State matrix

Reference v1.1:

```text
ROTATION_POTENTIAL <45
→ LOW / LAGGARD_WEAK candidate

ROTATION_POTENTIAL 45–60
+ IGNITION_NOW <40
→ ROTATION_WATCH

ROTATION_POTENTIAL >=60
+ IGNITION_NOW 40–60
→ FOLLOWER_ACTIVATING / PRE_HYPER_WATCH

ROTATION_POTENTIAL >=65
+ IGNITION_NOW 60–75
→ HYPER_ARMED

ROTATION_POTENTIAL >=60
+ IGNITION_NOW >=75
+ accepted trigger
→ IGNITION_READY candidate
```

Leader history / high consumed move:

```text
→ SECOND_LEG_WATCH / REACCELERATION
```

Do not force a funded leader into the follower lane.

---

## 9. Penalties

Reference ranges:

```text
RS deterioration             -5..-15
OI collapse                  -5..-15
seller taker dominant        -5..-10
volume decay                 -5..-10
rank deterioration           -5..-10
failed breakout              -10
inside major supply          -8..-15
vertical / chase             -15..-25
BTC / market risk-off        -5..-15
```

```text
PENALTY_TOTAL = min(40, sum(active_penalties))
```

Penalty must reduce priority/state but never delete observability.

---

## 10. Confidence

```text
HISTORY_CONF = min(history_periods_available / 4, 1.0)
SECTOR_CONF  = min(N_sector / 8, 1.0)
LIVE_CONF    = freshness_factor
```

Reference freshness:

```text
<=2m   1.00
<=5m   0.85
<=15m  0.60
>15m   <=0.40
```

```text
CONFIDENCE_SCORE =
100 × (
  0.40×HISTORY_CONF
 +0.30×SECTOR_CONF
 +0.30×LIVE_CONF
)
```

```text
>=80 HIGH
60–79 MEDIUM
<60 LOW
```

Low confidence must be visible in output and must never be silently promoted.

---

## 11. Required candidate schema

Minimum per symbol:

```json
{
  "symbol": "DOTUSDT",
  "sector_id": "L1_L2",
  "observed_at": "...",
  "history": {
    "return_30d_0": null,
    "return_30d_1": null,
    "return_30d_2": null,
    "return_30d_3": null,
    "trajectory_raw": null,
    "trajectory_score": null
  },
  "relative_strength": {
    "rs_15m": null,
    "rs_1h": null,
    "rs_4h": null,
    "rs_24h": null,
    "rs_7d": null,
    "rs_30d": null,
    "rs_acceleration_score": null
  },
  "sector": {
    "breadth_10": null,
    "breadth_20": null,
    "breadth_30": null,
    "breadth_50": null,
    "breadth_100": null,
    "sector_strength_score": null,
    "leader_density": null
  },
  "reservoir": {
    "oi_1h": null,
    "oi_4h": null,
    "oi_8h": null,
    "oi_24h": null,
    "oi_since_base": null,
    "funding": null
  },
  "immediate_flow": {
    "rank_velocity_score": null,
    "volume_acceleration_score": null,
    "oi_impulse_score": null,
    "buy_flow_score": null,
    "price_persistence_score": null
  },
  "structure": {
    "base_type": null,
    "base_timestamp": null,
    "trigger_type": null,
    "trigger_accepted": false,
    "room_score": null,
    "move_consumed_pct": null
  },
  "scores": {
    "rotation_potential": null,
    "ignition_now": null,
    "penalty_total": null,
    "final_priority": null,
    "confidence_score": null
  },
  "rotation_state": "ROTATION_WATCH",
  "provenance": {}
}
```

Every nontrivial input should carry source timestamp/provenance when available.

---

## 12. Sector map output

Minimum:

```json
{
  "sector_id": "L1_L2",
  "sector_state": "ROTATING",
  "sector_strength_score": 0,
  "leaders": [],
  "followers_activating": [],
  "rotation_watch": [],
  "second_leg_watch": [],
  "weak_laggards": []
}
```

The UI/Telegram layer may later expose this, but Phase 1 is JSON/research observability only.

---

## 13. Phase plan

### Phase A — data contract + deterministic historical memory

- add sector classification source with explicit version;
- compute 4×30D blocks;
- compute BTC-relative returns;
- compute trajectory/RS acceleration;
- output deterministic JSON;
- no live decision effect.

### Phase B — sector map

- breadth buckets;
- sector median RS;
- leader density;
- leader/follower/laggard graph;
- small-sector coverage handling.

### Phase C — dual score shadow

- ROTATION_POTENTIAL;
- IGNITION_NOW;
- penalty;
- confidence;
- state matrix;
- output only.

### Phase D — bridge into Major-Mover / Sonar context

Add rotation context as evidence/priority metadata only.

Do **not** make rotation score an actionable Sonar Entry Decision by itself.

### Phase E — forward validation

Record state transitions and outcomes before any authority promotion.

### Phase F — promotion review

Only after evidence passes guardrails may selected rotation evidence affect candidate ordering/admission. Entry still remains under Sonar Fast Qualification + Sonar Entry Decision + Canonical READY.

---

## 14. Golden fixtures

Positive fixtures:

```text
REVERSAL → MAJOR MOVER
ONE / MOVR / SYN / GLMR / GTC

BUILDING → MAJOR MOVER
LSK / RAY / NEAR / NIL / KMNO

CURRENT ROTATION WATCH
APT / OP / UNI / TAO / AVAX / RENDER / DOT / ZK
```

Mandatory negative controls:

- sector hot but symbol RS deteriorates;
- OI increases but price/RS/volume do not confirm;
- laggard remains weak while leaders rise;
- isolated vertical mover with no breadth;
- fresh listing with insufficient history;
- high score but inside major supply;
- high rotation potential but stale live telemetry.

---

## 15. Required tests

At minimum:

1. 4×30D blocks are non-overlapping and deterministic.
2. No lookahead: each snapshot only uses data available at observed_at.
3. New listing with <4 blocks gets lower confidence, no synthetic history.
4. Sector breadth excludes stablecoins/leveraged tokens according to canonical universe rules.
5. One isolated +100% mover does not automatically make sector hot.
6. DOT-like progressive trajectory ranks above equal-current-return deteriorating trajectory.
7. APT-like RS flip can raise potential/ignition without auto-BUY.
8. ZK-like OI collapse applies penalty.
9. High potential + low ignition maps to WATCH/PRE-HYPER, not READY.
10. High ignition + failed trigger maps to WAIT/failed reclaim, not READY.
11. Consumed leader maps to SECOND_LEG/REACCEL lane.
12. Missing/stale live data lowers confidence.
13. Penalty cap = 40.
14. Scores are clamped to 0..100.
15. Reordering candidates does not mutate Canonical READY.
16. Existing Sonar Fast Qualification and Entry Decision tests remain unchanged/pass.

---

## 16. Forward outcome contract

For every detected candidate persist:

```text
rotation_detected_at
price_at_detection
rotation_potential_at_detection
ignition_now_at_detection
final_priority_at_detection
confidence_at_detection
rotation_state_at_detection

first +3 / +5 / +8 / +10 / +20 / +50
time_to_3 / 5 / 10 / 20 / 50
max_MFE
max_MAE
became_top20 / top10 / top5
false_rotation
failed_ignition
chase
state_transition_accuracy
sector_rotation_true_positive
sector_rotation_false_positive
```

Primary research question:

> Did the detector find the future major mover **before** the move was already consumed?

---

## 17. Promotion guardrails

Formula weights and thresholds are reference defaults, not sacred constants.

Any change requires:

```text
historical replay
→ negative controls
→ forward shadow
→ precision/recall
→ lead time
→ MFE/MAE
→ chase + suppressed-winner review
→ promotion decision
```

Do not tune on one successful coin.

No Phase A–E change may independently create live-order authority.

---

## 18. Definition of done — implementation PR

Implementation is complete when:

- deterministic 120D memory exists;
- sector classification/version is explicit;
- sector breadth + leader/follower map is emitted;
- dual scores + penalties + confidence are emitted;
- rotation state is emitted;
- positive fixtures + negative controls pass;
- no lookahead audit passes;
- existing Sonar/FAST tests pass;
- runtime output is observable;
- no Canonical READY / Paper / Telegram / BE / LIVE authority changes in initial shadow phase;
- exact Git SHA is deployable with existing Git-first policy.

---

## 19. Operator-readable flow

```text
sector panas
→ leader sudah naik
→ follower belum consumed
→ 4M trajectory membaik
→ RS vs BTC membaik
→ reservoir mulai build
→ ROTATION_POTENTIAL naik
→ rank/RVOL/taker/OI impulse hidup
→ IGNITION_NOW naik
→ trigger accepted
→ masuk Major-Mover / Fast Qualification
→ ENTRY / WAIT / CHASE / INVALID tetap diputuskan downstream
```

Canonical principle:

> **FOLLOW THE MONEY, BUT ENTER THE STRUCTURE.**

---

## 20. Historical backfill requirement — Sep 2023 warm-up, Jan 2024→present replay

Historical backfill adalah capability wajib.

### 20.1 Boundaries

~~~text
BACKFILL_SOURCE_START     = 2023-09-01T00:00:00Z
PRIMARY_EVALUATION_START = 2024-01-01T00:00:00Z
BACKFILL_END              = latest fully closed source interval
~~~

Purpose:

~~~text
Sep–Des 2023 → warm-up seed untuk 4×30D / ~120D memory
1 Jan 2024→present → primary causal historical replay
~~~

### 20.2 Backfill engine responsibilities

Engine harus:

1. membaca/fetch historical Spot market data sejak source start;
2. membentuk point-in-time eligible universe;
3. menghitung 4×30D return dan BTC-relative trajectory per historical date;
4. merekonstruksi sector breadth + leader/follower map tanpa future data;
5. menghasilkan daily rotation snapshots;
6. menghasilkan state-transition events;
7. menambahkan outcome checkpoints hanya setelah detection snapshot dibekukan;
8. melaporkan data coverage;
9. idempotent dan dapat resume setelah interruption;
10. tidak mengubah live READY/Paper/Telegram/BE/LIVE.

### 20.3 No-lookahead contract

Untuk snapshot T:

~~~text
MAX_SOURCE_TIMESTAMP <= T
~~~

Dilarang:

~~~text
future close masuk feature
future top-gainer status masuk score
later delisting menghapus symbol yang eligible pada T
current OI/taker menggantikan historical OI/taker
outcome label terlihat saat score dihitung
~~~

Output menyimpan provenance watermark:

~~~text
snapshot_at
max_source_timestamp
universe_version
sector_taxonomy_version
taxonomy_mode = POINT_IN_TIME | RETROSPECTIVE_STATIC
coverage
~~~

### 20.4 Tiered history

~~~text
TIER A — LONG-HORIZON
4×30D return / RS
sector breadth
leader density
capital gap
move consumed
range / room proxies
ROTATION_POTENTIAL

TIER B — MICRO / DERIVATIVES
rank velocity
RVOL
taker
spot buy
OI/funding/positioning
trigger acceptance
IGNITION_NOW
~~~

Tier B hanya diisi jika historical source tersedia. Missing telemetry = null + NOT_AVAILABLE + confidence reduction.

### 20.5 Cadence

~~~text
1 DAILY snapshot / symbol / sector
+ EVENT snapshots pada rotation-state transition
~~~

Targeted intraday replay boleh dipakai untuk golden fixture ketika 1H/15M/5M causal data tersedia.

### 20.6 Research split

~~~text
Sep–Des 2023 = WARM-UP
2024 = DEVELOPMENT
2025 = OOS HISTORICAL VALIDATION
2026 = RECENT HOLDOUT / REGIME ROBUSTNESS
POST-DEPLOY = NATURAL FORWARD SHADOW
~~~

### 20.7 Additional tests

17. Snapshot 2024-01-01 tidak membaca source setelah boundary.
18. Sep–Des 2023 diberi label WARM_UP.
19. Snapshot Jan 2024 boleh memakai trailing warm-up 2023.
20. Coin belum listing pada historical timestamp harus excluded.
21. Delisted symbol tidak dibuang hanya karena tidak aktif hari ini.
22. Missing OI/taker tetap null dan menurunkan confidence.
23. Backfill rerun idempotent.
24. Interrupted backfill dapat resume tanpa duplicate events.
25. Development/validation/holdout label deterministic dari timestamp.
26. Outcome checkpoints tidak bocor ke scoring.
27. taxonomy_mode selalu eksplisit.
28. Coverage report mengekspos missing symbol/date/feature.

### 20.8 Historical DoD

Capability selesai jika:

- source history mulai paling lambat 2023-09-01;
- first 2024 evaluation mempunyai trailing 4×30D context jika listing history memungkinkan;
- setiap hari 2024→present mempunyai deterministic snapshot atau explicit coverage gap;
- yearly coverage summaries tersedia;
- survivorship handling eksplisit;
- no-lookahead audit PASS;
- report 2024 / 2025 / 2026 terpisah;
- replay berjalan tanpa production authority;
- exact source/data provenance direkam.

---

## 21. Historical bootstrap first — avoid full raw backfill

This section supersedes any implication that V1 must download and permanently retain the full Sep-2023→present raw market archive before implementation.

### 21.1 V1 data strategy

~~~text
PUBLIC / PREPROCESSED HISTORICAL SOURCES
→ normalized bootstrap
→ derived rotation features
→ targeted enrichment only
→ deploy shadow
→ collect canonical local data from cutover forward
~~~

Historical source candidates to audit first:

~~~text
CoinMarketCap historical snapshots
- historical rank
- price
- market cap
- volume
- short-horizon return columns

CryptoDataDownload Binance datasets
- prebuilt daily/hourly OHLCV CSV
- exchange-specific historical data

Binance public archive
- authoritative fallback / targeted verification
~~~

Other sources may be added only with explicit provenance and coverage audit.

### 21.2 Do not block V1 on full history

V1 must NOT require:

~~~text
all symbols × 1M × 3 years
all symbols × 5M × 3 years
all historical derivatives telemetry
full daily reconstruction for every historical date before shadow starts
~~~

V1 SHOULD require:

~~~text
broad historical snapshot chronology
+
enough exact daily/hourly data to validate formulas
+
targeted deep replay for fixtures/controls
+
canonical local collection from deployment day onward
~~~

### 21.3 Bootstrap schema

Minimum historical row:

~~~text
snapshot_at
symbol
rank
price
market_cap
volume_24h
change_1h
change_24h
change_7d
sector_id
taxonomy_mode
source_id
source_timestamp
retrieved_at
source_hash/checksum when available
history_mode = BOOTSTRAP_EXTERNAL
~~~

Derived fields may be appended after normalization.

### 21.4 Progressive fidelity

~~~text
LEVEL 1
historical snapshots
→ broad sector/leader/follower chronology

LEVEL 2
daily/hourly prebuilt OHLCV on demand
→ exact 30D/RS/range features

LEVEL 3
15M/5M + derivatives on selected windows
→ ignition/deep replay
~~~

Only candidates and validation fixtures should normally reach LEVEL 3.

### 21.5 Cache policy

~~~text
raw permanent archive = OFF by default

temporary cache:
fetch
→ verify
→ normalize/derive
→ persist provenance
→ delete raw
~~~

Initial operational target:

~~~text
bootstrap + derived permanent data < 1 GB
temporary cache <= 2–5 GB
~~~

### 21.6 Cutover continuation

At shadow deployment:

~~~text
CUTOVER_AT = timestamp
~~~

From that point:

~~~text
Unified BS / Market Mover / Micro Sonar telemetry
→ canonical local history
→ incremental append
→ no need to backfill the same fidelity into older years
~~~

Mark:

~~~text
pre-cutover = BOOTSTRAP_EXTERNAL
post-cutover = CANONICAL_LOCAL
~~~

### 21.7 Revised V1 implementation order

1. historical source audit + licensing/ToS check;
2. bootstrap source adapter;
3. normalized snapshot schema + provenance;
4. broad 2024→cutover chronology;
5. targeted exact daily/hourly enrichment;
6. dual-score calibration + fixtures/negative controls;
7. shadow deployment;
8. canonical local collection starts immediately;
9. optional historical deepening only where evidence gaps matter.

### 21.8 Revised V1 DoD

V1 does NOT need a full raw archive.

V1 is ready for shadow when:

- historical bootstrap is reproducible;
- coverage/provenance is explicit;
- enough 2024→cutover history exists for broad regime/rotation calibration;
- selected fixtures have exact targeted replay;
- no-lookahead tests pass;
- dual score emits correctly;
- post-cutover local collection is active;
- no production entry authority is changed.

---

## 22. Free-first source policy

Capital Rotation V1 MUST be implementable without a paid historical-data subscription.

Preferred source order:

~~~text
1. CryptoDataDownload
   - free prebuilt Binance spot daily/hourly CSV
   - use as historical bootstrap/enrichment where license permits
   - retain source/license provenance

2. Binance public historical data
   - free authoritative exchange-specific fallback/verification
   - use targeted downloads, not permanent full raw archive

3. Coin Metrics Community API
   - free/keyless community endpoints
   - use only where required metrics/markets are covered

4. CoinMarketCap historical snapshots/API
   - OPTIONAL enrichment only
   - do not make V1 dependent on paid historical depth
~~~

Important:

~~~text
CMC Basic free historical depth is insufficient for the full 2024→2026 replay target.
Therefore CMC historical API is NOT a V1 dependency.
~~~

If a public website exposes historical pages but does not provide an automation-friendly/free API contract, do not make scraping that site a critical production dependency.

Source adapter interface must allow replacement:

~~~text
HistoricalBootstrapSource
  → fetch_snapshot/date-range
  → normalize
  → provenance
  → coverage
~~~

So V1 can ship with free sources first and later add paid or richer sources without changing the Capital Rotation scoring engine.

### Licensing guardrail

Every adapter must persist:

~~~text
source_id
source_url/base
license_or_terms
commercial_use_flag
retrieved_at
source_timestamp
checksum/hash where available
~~~

If a source license is incompatible with the intended production/commercial use, it may be used only for research/validation according to its terms and must not become the canonical production dependency.

### Development priority

Do not spend implementation time reconstructing data that already exists in a usable preprocessed form.

Preferred path:

~~~text
prebuilt historical dataset
→ normalize
→ derive required features
→ validate against Binance sample
→ discard raw cache
→ continue with canonical local collection
~~~

---

## 23. Canonical self-download window — Sep 2025→present

For V1, use a bounded self-controlled historical window.

~~~text
SELF_DOWNLOAD_START      = 2025-09-01T00:00:00Z
PRIMARY_LOCAL_REPLAY     = 2026-01-01T00:00:00Z
END                      = latest fully closed source interval
~~~

Meaning:

~~~text
Sep–Dec 2025 = 4M warm-up
Jan 2026→present = primary exact local replay
older history = external bootstrap/reference only
~~~

### 23.1 Default data depth

Full-universe:

~~~text
1H + 1D Binance Spot
~~~

Targeted only:

~~~text
15M + 5M
OI / funding / taker
~~~

Use targeted depth for fixtures, candidates and ambiguous periods only.

### 23.2 Storage objective

Expected V1 storage should remain small because only ~13 months are self-downloaded and micro timeframes are selective.

Operational design target:

~~~text
1H + 1D full-universe normalized/compressed history
≈ sub-GB to low-single-digit GB range

targeted 15M/5M cache
≈ bounded temporary storage

derived feature/event store
< 1 GB target
~~~

Exact usage must be measured after symbol-count and compression audit; do not hard-code estimates as capacity limits.

### 23.3 Source policy

~~~text
2025-09→present
→ Binance/self-downloaded canonical history

pre-2025-09
→ bootstrap from usable free/preprocessed sources
→ targeted Binance verification only when needed
~~~

### 23.4 Revised V1 critical path

1. self-download Sep-2025→present 1H/1D;
2. normalize + provenance;
3. construct 4×30D warm-up;
4. replay Jan-2026→present;
5. validate formulas/fixtures;
6. shadow deploy;
7. begin canonical live append;
8. deepen older history only when evidence value justifies it.

This bounded window is the preferred V1 implementation path because it reduces development time, storage and source-complexity while preserving a full 4M warm-up for 2026.



---

## 24. Capital Rotation UI — observability dashboard

Capital Rotation V1 SHOULD expose an operator-facing UI so the rotation model can be inspected without reading raw JSON.

Hard boundary:

~~~text
UI = OBSERVABILITY / RESEARCH / EXPLANATION

UI != BUY AUTHORITY
UI != READY AUTHORITY
UI != PAPER AUTHORITY
UI != LIVE ORDER AUTHORITY
~~~

The UI reads detector outputs and downstream decision outputs. It must not mutate them.

### 24.1 Main dashboard

Primary screen:

~~~text
ROBOTSIGNAL — CAPITAL ROTATION                         SHADOW

Updated: <timestamp>
Data coverage: <percent>
Live telemetry: FRESH | DEGRADED | STALE

HOT SECTORS
L1/L2       87   ROTATING
AI/Data     81   ROTATING
DeFi        68   BUILDING
Gaming      43   DORMANT

CAPITAL ROTATION PIPELINE
WATCH → FOLLOWER → PRE-HYPER → HYPER ARMED → IGNITION

TOP ROTATION CANDIDATES

Coin | Sector | State | ROT | IGN | Priority | Conf | RS | OI | Room
DOT  | L1/L2  | HYPER_ARMED | 84 | 71 | 79 | HIGH | ↑↑ | ↑ | 18%
APT  | L1/L2  | FOLLOWER    | 86 | 57 | 72 | HIGH | ↑↑ | → | 24%
TAO  | AI     | PRE_HYPER   | 81 | 49 | 67 | HIGH | ↑  | ↑ | 31%
OP   | L1/L2  | WATCH       | 75 | 34 | 58 | HIGH | →  | → | 21%
ZK   | L2     | WEAK        | 67 | 22 | 38 | MED  | ↓  | ↓ | 16%
~~~

Required main-dashboard fields:

- observed_at / freshness;
- historical coverage;
- sector state + sector strength;
- candidate rotation state;
- ROTATION_POTENTIAL;
- IGNITION_NOW;
- FINAL_PRIORITY;
- CONFIDENCE;
- current RS direction;
- OI/reservoir direction;
- room;
- penalty / warning badges when active.

The operator must be able to distinguish:

~~~text
high potential + low ignition
→ WATCH

high potential + rising ignition
→ PRE-HYPER / HYPER_ARMED

high ignition + accepted trigger
→ eligible to continue downstream

high score + chase / failed trigger
→ NOT ENTRY
~~~

### 24.2 Candidate detail

Clicking a symbol should open an explainable detail view.

Minimum layout:

~~~text
DOTUSDT                                      HYPER_ARMED
Sector: L1 / L2

ROTATION POTENTIAL     84 / 100
IGNITION NOW           71 / 100
FINAL PRIORITY         79 / 100
CONFIDENCE             HIGH

4M MEMORY
P-3       P-2       P-1       P0
-10.5% → -4.8% → +11.8% → +31.7%

RELATIVE STRENGTH
15M
1H
4H
24H
7D
30D
RS slope

RESERVOIR
OI 1H
OI 4H
OI 8H
OI 24H
OI since base
funding context

IMMEDIATE FLOW
rank trajectory
RVOL
taker / buy flow
price velocity
OI impulse
trigger acceptance

ROOM / STRUCTURE
current price
major supply
room %
move consumed
base type
trigger type

STATE HISTORY
ROTATION_WATCH
→ FOLLOWER_ACTIVATING
→ PRE_HYPER_WATCH
→ HYPER_ARMED
~~~

At the bottom always show downstream authority separately:

~~~text
CAPITAL ROTATION
HYPER_ARMED
        ↓
MAJOR-MOVER / MICRO SONAR
        ↓
FAST QUALIFICATION
WAIT_RETEST
        ↓
ENTRY STATUS:
BELUM ENTRY
~~~

This separation is mandatory.

### 24.3 Sector map

The UI should expose capital flow at sector level.

Example:

~~~text
L1 / L2                            SECTOR SCORE 87

LEADERS
ONE      +210%     MAJOR MOVER
LSK      +164%     LEADER
MOVR     +148%     LEADER

          ↓ capital rotation

FOLLOWER ACTIVATING
APT      +37%       ROT 86 / IGN 57
OP       +34%       ROT 79 / IGN 52

          ↓

PRE-HYPER / HYPER
DOT      +31%       ROT 84 / IGN 71

          ↓

ROTATION WATCH
AVAX
ZK

          ↓

WEAK LAGGARD
symbols with deteriorating RS / flow
~~~

The sector map must visualize relationship/prioritization only. It must not imply deterministic order.

### 24.4 Historical replay UI

Historical replay Jan-2026→present must be inspectable through time.

Minimum controls:

- replay date/time;
- sector selector;
- symbol selector;
- playback / step forward;
- data coverage / provenance indicator;
- state-transition timeline;
- price at detection;
- future outcome checkpoints displayed only after their causal timestamp.

Example:

~~~text
HISTORICAL REPLAY

Date: 2026-08-01
Sector: L1/L2

00:00 ROTATION_WATCH
   ↓
04:00 FOLLOWER_ACTIVATING
   ↓
07:00 PRE_HYPER
   ↓
09:00 HYPER_ARMED
   ↓
10:15 IGNITION
   ↓
13:30 TOP-20
   ↓
17:40 +10%
~~~

Outcome panel:

~~~text
Detection price       0.0321
First +5%             +46m
First +10%            +2h17m
Top-20                +1h08m
MFE 24H               +18.4%
MAE                    -2.1%

RESULT
EARLY DETECTION
~~~

Replay UI must preserve the no-lookahead contract:

~~~text
at replay timestamp T
→ only feature/source data <= T is visible to scoring

future outcome
→ rendered as outcome annotation only after detection is frozen
~~~

### 24.5 Status semantics

Recommended operator colors:

~~~text
GREEN   = IGNITION_READY / downstream actionable state
YELLOW  = FOLLOWER / PRE_HYPER / HYPER_ARMED
BLUE    = ROTATION_WATCH
ORANGE  = SECOND_LEG / REACCELERATION
RED     = CHASE / FAILED / WEAK
GRAY    = LOW CONFIDENCE / MISSING / STALE DATA
~~~

Color must never be the only semantic carrier. Every state must also have explicit text.

### 24.6 UI data contract

Prefer UI to consume stable research/API outputs instead of recalculating scores in the browser.

Suggested endpoints or equivalent internal data contracts:

~~~text
GET /capital-rotation/summary
GET /capital-rotation/sectors
GET /capital-rotation/candidates
GET /capital-rotation/candidate/{symbol}
GET /capital-rotation/replay
GET /capital-rotation/health
~~~

Equivalent file-backed JSON is acceptable for initial shadow:

~~~text
research/spot_v4_capital_rotation_v1/
    latest.json
    sector_map.json
    candidates.json
    outcomes.jsonl
    summary.json
    health.json
~~~

Frontend MUST NOT independently derive canonical score/decision state from partial data.

### 24.7 UI validation requirements

At minimum verify:

1. Dashboard state matches canonical backend JSON.
2. Candidate ranking does not mutate backend ordering.
3. Candidate detail displays score components and penalties correctly.
4. Sector map differentiates leaders, followers, watch, and weak laggards.
5. Stale/missing data is visible.
6. Low confidence is visible.
7. Replay cannot expose future feature data.
8. Outcome annotations do not leak into historical scoring.
9. CHASE/FAILED remains non-entry even if priority score is high.
10. UI clearly separates rotation state from downstream entry state.
11. UI failure cannot affect detector/scheduler/runtime decisions.
12. Existing READY/Paper/Telegram/BE/LIVE behavior remains unchanged.

### 24.8 Revised 20-minute implementation plan

For operator execution, split the V1 path into 16 bounded work sessions.

~~~text
PLAN 01  Audit main/head, existing code, storage, scheduler, baseline
PLAN 02  Binance 1H/1D downloader + manifest + resume/idempotency
PLAN 03  Download Sep-2025→present + coverage audit
PLAN 04  Normalize OHLCV + provenance + canonical historical schema
PLAN 05  Build 4×30D / 120D memory + BTC-relative history
PLAN 06  Sector taxonomy + breadth + leader/follower/laggard map
PLAN 07  Implement ROTATION_POTENTIAL
PLAN 08  Implement IGNITION_NOW + penalties + confidence + state
PLAN 09  Replay Jan-2026→present + strict no-lookahead
PLAN 10  Golden fixtures + negative controls + targeted deep replay
PLAN 11  Validate precision/recall + lead time + MFE/MAE + false rotation
PLAN 12  UI/API output contract
PLAN 13  Main Dashboard + Sector Map
PLAN 14  Candidate Detail + Historical Replay UI
PLAN 15  Shadow deploy + canonical local live append
PLAN 16  End-to-end verification + runtime parity + UI validation
~~~

Timebox:

~~~text
16 plans × 20 minutes
= 320 minutes
= 5 hours 20 minutes of planned implementation sessions
~~~

Long-running downloads/replays may exceed a single 20-minute wall-clock interval. The 20-minute plan is a work/checkpoint boundary, not a guarantee that external data transfer or replay compute completes inside the session.

### 24.9 Revised operator flow

~~~text
download Sep-2025→present
→ normalize + provenance
→ build 4M memory
→ sector map + dual score
→ replay Jan-2026→present
→ validate
→ expose Dashboard / Sector Map / Candidate Detail / Replay UI
→ deploy shadow
→ begin canonical live append
→ observe forward outcomes
→ only later review promotion
~~~

Canonical UI principle:

> **SHOW THE MONEY FLOW, EXPLAIN THE STATE, BUT DO NOT MOVE ENTRY AUTHORITY INTO THE UI.**


---

## 25. Implementation closeout evidence — 2026-10-06

The implementation described above has been built through the shadow-deploy gate.

### 25.1 Historical store

~~~text
SELF_DOWNLOAD_START = 2025-09-01
ARCHIVE_END          = 2026-10-04
SYMBOLS_DISCOVERED   = 604
FULL_UNIVERSE_TF     = 1H + 1D
TASKS                = 1208
TASKS_PASS           = 1208
TASKS_FAIL           = 0
NORMALIZED_ROWS      = 4,130,879
~~~

Archive-period misses for symbols that did not yet exist or no longer had an
archive are stored as explicit source failures. They are not synthesized into
historical candles.

### 25.2 4M memory + causal replay

Latest 4M memory snapshot:

~~~text
SERIES                    = 604
ROWS_WITH_HISTORY         = 465
ACTIVE_AT_SNAPSHOT        = 405
ROTATION_HISTORY_ELIGIBLE = 392
NO_LOOKAHEAD              = TRUE
~~~

Primary replay:

~~~text
2026-01-01 → 2026-10-04
DAYS                  = 277
NO_LOOKAHEAD_ALL      = TRUE
FUTURE_OUTCOME_READ   = FALSE
~~~

Historical broad replay intentionally leaves live `IGNITION_NOW` components
unavailable when Tier-B point-in-time evidence is not present.

### 25.3 Taxonomy boundary

The currently source-backed taxonomy is intentionally non-exhaustive.

~~~text
ACTIVE_UNIVERSE              ≈ 405
CLASSIFIED_ACTIVE_SYMBOLS    = 25
LATEST_TAXONOMY_COVERAGE     ≈ 6.17%
TAXONOMY_COVERAGE_STATE      = PARTIAL_EXPLICIT_UNCLASSIFIED
PROMOTION_ELIGIBLE           = FALSE
PROMOTION_BLOCKED_REASON     = NON_EXHAUSTIVE_TAXONOMY
~~~

Unclassified assets remain explicit. No sector membership is guessed.

### 25.4 Targeted fixture depth

A bounded 5M/15M cache was downloaded for 19 named research fixtures, including
the reversal/major-mover, building/major-mover, rotation-watch cohorts and QNT.

~~~text
FIXTURES                  = 19
TARGETED_TF               = 5M + 15M
DOWNLOAD_TASKS            = 38
DOWNLOAD_PASS             = 38
DOWNLOAD_FAIL             = 0
TARGETED_MICRO_ROWS       = 65,664
PRE_REFERENCE_CAPTURE     = 19 / 19
~~~

The fixture windows are outcome-selected case studies and are explicitly marked
`NOT_HOLDOUT`; they cannot be used to tune thresholds.

Historical derivatives evidence is explicitly unavailable in this fixture
dataset and is not fabricated.

### 25.5 Independent holdout

Frozen historical detector threshold:

~~~text
ROTATION_POTENTIAL >= 60
~~~

Independent mature holdout:

~~~text
HOLDOUT                = 2026-07-01 → 2026-10-02
DETECTIONS             = 84
+5% / 72H HIT RATE     = 60.71%
+10% / 72H HIT RATE    = 45.24%
+20% / 72H HIT RATE    = 22.62%
FALSE ROTATION (<+5%)  = 39.29%
MEDIAN MFE 72H         = +7.50%
MEDIAN MAE 72H         = -4.46%
+10% EPISODE RECALL    = 18.91%
MEDIAN LEAD TO +10%    ≈ 3,720 min
~~~

These measurements do **not** satisfy a promotion gate.

~~~text
PROMOTION_STATUS = BLOCKED_SHADOW_ONLY

BLOCKERS:
- NON_EXHAUSTIVE_TAXONOMY
- HISTORICAL_REPLAY_HAS_NO_LIVE_IGNITION_TIER
- FORWARD_SHADOW_REQUIRED_BEFORE_PROMOTION
~~~

### 25.6 Forward shadow collection

Capital Rotation reuses the existing Canonical Signal Dev Paper cycle. No new
scheduler is introduced.

Every successful cycle may write:

~~~text
research/spot_v4_capital_rotation_v1/
    latest.json
    sector_map.json
    candidates.json
    summary.json
    health.json
    live_context.json
    state.json
    events.jsonl
~~~

`events.jsonl` is transition-only and records changes in:

- rotation state;
- 5-point rotation score bucket;
- 5-point ignition score bucket;
- downstream display action;
- source health.

Identical reruns do not append duplicate events.

### 25.7 Deployment rule

The production cutover remains shadow-only:

~~~text
READY_MUTATION      = NO
PAPER_MUTATION      = NO
TELEGRAM_MUTATION   = NO
BE_MUTATION         = NO
LIVE_ORDER_CHANGE   = NO
NEW_SCHEDULER       = NO
DECISION_AUTHORITY  = NONE
EXECUTION_EFFECT    = NONE
~~~

Canonical promotion remains blocked until a later independent review explicitly
removes the recorded blockers.

---

## 26. Global Taxonomy V2 — exhaustive eligible-universe classification plan

This section is additive post-cutover work. It follows Historical Replay V2 and does not change Capital Rotation authority.

### 26.1 Current gap

Runtime coverage is defined as classified active symbols divided by active symbols.

Current reference snapshot:

~~~text
ACTIVE_SYMBOLS             ≈ 405
CLASSIFIED_ACTIVE_SYMBOLS  = 33
GLOBAL_TAXONOMY_COVERAGE   ≈ 8.15%
UNCLASSIFIED               ≈ 372
~~~

Therefore Hot Sector means strongest among the currently classified subset, not necessarily strongest across the entire market.

### 26.2 Target semantics

Do not reach 100% by assigning every unresolved coin to a generic OTHER bucket.

Target flow:

~~~text
ACTIVE UNIVERSE
→ eligibility resolution
→ PRIMARY sector
→ optional SECONDARY sectors
→ confidence
→ provenance
→ explicit exclusion where justified
→ unclassified = 0
~~~

Required taxonomy fields:

~~~text
symbol
eligible_for_rotation
primary_sector
secondary_sectors[]
taxonomy_confidence
taxonomy_source
taxonomy_version
valid_from
exclusion_reason
review_status
~~~

### 26.3 Coverage metrics

Expose three metrics:

~~~text
UNIVERSE_RESOLUTION_COVERAGE
= (classified + explicitly_excluded) / active_universe

TAXONOMY_CLASSIFICATION_COVERAGE
= classified / eligible_rotation_universe

TAXONOMY_CONFIDENCE_DISTRIBUTION
= HIGH / MEDIUM / LOW
~~~

Targets before taxonomy becomes exhaustive:

~~~text
UNIVERSE_RESOLUTION_COVERAGE      = 100%
TAXONOMY_CLASSIFICATION_COVERAGE  = 100%
UNCLASSIFIED_ACTIVE_SYMBOLS       = 0
HIGH + MEDIUM CONFIDENCE          >= 95%
LOW CONFIDENCE                    <= 5%
~~~

The exhaustive flag may be set true only after these conditions are audited. Do not flip it merely to remove the promotion blocker.

### 26.4 Sector framework

The exact taxonomy must be derived from the live Binance eligible universe, but it should support at least:

~~~text
L1 / L2 / SCALING
AI / DATA / COMPUTE
DEFI
DEX / TRADING / PERPS
INFRASTRUCTURE / WEB3 INFRA
INTEROPERABILITY / BRIDGES
STORAGE
ORACLE
DEPIN
RWA
GAMING / METAVERSE
MEME / MEME INFRA
PRIVACY
PAYMENTS
BTC ECOSYSTEM
STAKING / RESTAKING
SOCIAL / CONSUMER
EXCHANGE / LAUNCHPAD ECOSYSTEM
~~~

Multi-sector projects use one primary sector plus explicit secondary sectors. Secondary memberships must not create breadth double-counting.

### 26.5 Explicit exclusions

Assets that should not participate in sector rotation must be explicitly resolved, not silently left unclassified. Possible exclusion classes, subject to canonical universe rules:

~~~text
stablecoins
leveraged or tokenized products
synthetic duplicates
wrapped duplicates where breadth would double-count exposure
non-crypto instruments
unsupported or insufficiently identified assets
~~~

Every exclusion must carry reason and provenance.

### 26.6 Implementation phases

~~~text
T1  Freeze/reference active eligible-universe snapshot
T2  Generate proposed memberships from documented metadata/sources
T3  Review ambiguous and multi-sector assets
T4  Add PRIMARY + SECONDARY membership support
T5  Add explicit exclusion semantics
T6  Recompute breadth/leader density with duplicate safeguards
T7  Add coverage + confidence + provenance audit
T8  Replay sector metrics under expanded taxonomy
T9  Negative-control review for misclassification/breadth distortion
T10 Set exhaustive=true only after unclassified=0 and audit PASS
~~~

Coverage milestones:

~~~text
8% current
→ 25%
→ 50%
→ 75%
→ 90%
→ 95%+
→ 100% audited
~~~

Do not sacrifice taxonomy correctness to hit a milestone.

### 26.7 New-listing maintenance

After exhaustive coverage, new listings must enter a review queue:

~~~text
NEW ACTIVE SYMBOL
→ PROPOSED taxonomy
→ evidence/provenance
→ REVIEW
→ CANONICAL membership or EXPLICIT EXCLUSION
→ coverage restored
~~~

Pending symbols remain visible as PENDING_CLASSIFICATION and are never silently assigned.

### 26.8 UI requirements

UI must distinguish:

~~~text
GLOBAL TAXONOMY COVERAGE
SECTOR MEMBER COVERAGE
UNIVERSE RESOLUTION COVERAGE
TAXONOMY CONFIDENCE
UNCLASSIFIED / PENDING COUNT
~~~

Hot Sector cards must not imply whole-market completeness while global taxonomy is partial.

### 26.9 Definition of Done

Global Taxonomy V2 is complete only when:

1. active/eligible universe denominator is deterministic;
2. every eligible active symbol has reviewed primary classification;
3. secondary memberships are explicit;
4. exclusions are explicit and justified;
5. unresolved active symbols = 0;
6. confidence and provenance are emitted;
7. breadth/leader-density replay passes regression and negative controls;
8. secondary memberships do not double-count breadth;
9. UI exposes global versus sector coverage separately;
10. Historical Replay remains NO_LOOKAHEAD;
11. Capital Rotation remains DECISION_AUTHORITY=NONE and EXECUTION_EFFECT=NONE;
12. only then may taxonomy exhaustive status be promoted.

### 26.10 Updated execution order

~~~text
Historical Replay V2
→ Snapshot T0
→ Outcome after T0
→ MFE / MAE
→ time to +3 / +5 / +10 / +20
→ Top20 / Top10 / Top5 outcome
→ NO_LOOKAHEAD validation
→ GLOBAL TAXONOMY V2
→ universe resolution
→ primary/secondary sector classification
→ exclusions + confidence + provenance
→ sector replay/regression
→ taxonomy coverage 100% audited
→ only then review removal of NON_EXHAUSTIVE_TAXONOMY blocker
~~~

Hard boundary remains:

~~~text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT   = NONE
READY_MUTATION     = NO
PAPER_MUTATION     = NO
TELEGRAM_MUTATION  = NO
BE_MUTATION        = NO
LIVE_ORDER_CHANGE  = NO
~~~

### B2 structure adapter activation

B2 activates the B1 adapter inside Capital Rotation research live-context
scoring.

Production research path:

~~~text
Fast Qualification + Unified Sonar
        ↓
B1 Structure Adapter
        ↓
Capital Rotation Live Context
        ↓
structure_trigger_score / trigger_accepted / structure penalties
        ↓
Capital Rotation research state
~~~

The previous Capital Rotation-only heuristic is no longer the source owner:

~~~text
Unified Sonar BREAKOUT_HOLD
Major-Mover IGNITION_READY / HYPER_ARMED
Major-Mover trigger near / very_near
→ old partial structure scores
~~~

B2 does not fall back to that heuristic when adapter evidence is missing.

Deterministic score semantics:

~~~text
adapter trigger_accepted = true
→ structure_trigger_score = 100

failed_breakout = true
or failed_reclaim = true
→ structure_trigger_score = 0
→ matching failure penalty emitted

adapter available but trigger not accepted
→ structure_trigger_score = null

adapter missing / stale / future
→ structure_trigger_score = null
→ trigger_accepted = null
~~~

Structure source freshness reuses the existing Capital Rotation 900-second
STALE_LIVE boundary; no new timing threshold is introduced.

trigger_accepted remains tri-state through the scoring snapshot rather than
being coerced to false. A null trigger can never produce IGNITION_READY.

Schema changes:

~~~text
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1 1.2.0 -> 1.3.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1      1.0.0 -> 1.1.0
~~~

The shadow runner persists structure_adapter.json alongside live_context.json
for source-lineage inspection.

Current bounded VPS dry-run:

~~~text
Capital Rotation candidates = 390
Structure adapter rows       = 6
Structure accepted           = 2
Structure explicit false     = 2
Structure unknown/null       = 2
Structure score non-null     = 3
Failed structure penalties   = 1

Research IGNITION_READY      = 1
Downstream actions           = unchanged
READY authority              = unchanged
~~~

The single research IGNITION_READY observed in the dry-run remained downstream
WAIT_RETEST with actionable_entry_shadow=false. Capital Rotation therefore
gains structure evidence without taking over entry authority.

### B3 Spot room / resistance authority

B3 replaces the empty Capital Rotation Major-Mover room proxy with existing
Spot Fast Qualification / SNR room evidence.

Source path:

~~~text
Spot SNR
  nearest_resistance_room_pct
  nearest_resistance
        ↓
Fast Qualification
  fast_resistance_authority
  fast_resistance_gate_pass
  target_feasibility
        ↓
Capital Rotation Room Adapter
        ↓
Capital Rotation Live Context
  room_score
  nearest_supply
  major_htf_supply
  room_pct
~~~

The adapter does not recalculate S/R zones.

Research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1@1.0.0
~~~

Freshness reuses the existing Capital Rotation stale-live boundary:

~~~text
ROOM_SOURCE_MAX_AGE_SECONDS = 900
~~~

Room score semantics preserve the existing Capital Rotation 20 percent
normalization scale:

~~~text
finite room_pct
→ clamp(room_pct / 20, 0..1) * 100

hard_block mature resistance
→ room_score = 0
→ INSIDE_MAJOR_SUPPLY penalty

explicit open room with no active/nearest resistance
→ room_score = 100

missing / stale / future
→ room_score = null
~~~

There is no fallback to Major-Mover room when the B3 adapter is absent.

Supply semantics are conservative:

~~~text
nearest_supply
= exact existing nearest_resistance zone

major_htf_supply
= that same zone only when its timeframe is 4H-or-higher
~~~

A 15M/1H resistance is never relabeled as HTF supply.

move_consumed_pct remains a separate Capital Rotation Sector Map metric based
on the historical leader-relative move-consumed model. B3 exposes that existing
metric at candidate level but does not derive it from room/resistance.

Frozen same-input VPS A/B evidence:

~~~text
Fast Qualification room rows = 6
eligible candidate matches   = 4

room_score before B3         = 0 non-null
room_score after B3          = 6 live rows

nearest_supply               = 6
major_htf_supply             = 2
hard mature resistance       = 4
move_consumed candidate      = 389 / 390

state counts                 = unchanged
downstream counts            = unchanged
~~~

The two 4H supplies were exact existing SNR zones; one was outside the eligible
Capital Rotation candidate universe. B3 therefore preserves evidence instead of
inventing broader HTF supply coverage.

### B4 base / re-accumulation evidence

B4 replaces the empty Major-Mover base path with a narrow adapter over existing
causal Spot evidence.

Source path:

~~~text
Fast Qualification
  nearest_support.accepted_retest
  nearest_support.state / mitigated_at
  nearest_support.last_touch_at
  15M acceptance
  micro higher-low 5M
        +
Unified Sonar
  REACCEL / SECOND_LEG context
        ↓
Capital Rotation Base Adapter
        ↓
Capital Rotation Live Context
  base_structure_score
  base_type
  base_timestamp
  base_valid
  reaccumulation_state
~~~

New research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1@1.0.0
~~~

B4 does not run a new candle base detector.

Base-valid semantics are fail-closed and tri-state:

~~~text
accepted support retest
+ support ACTIVE and unmitigated
+ 15M accepted
+ micro higher-low 5M
→ base_valid = true
→ base_structure_score = 100

accepted support retest exists
but current structural acceptance fails
→ base_valid = false
→ base_structure_score = 0

no accepted support retest
→ base_valid = null
→ base_structure_score = null
~~~

base_timestamp is only the existing accepted-retest last_touch_at. The adapter
does not replace a missing confirmation timestamp with support origin time.

base_type preserves the upstream support/retest method:

~~~text
ROLE_REVERSAL_RETEST
SUPPORT_RETEST
null when no accepted retest
~~~

Reacceleration state is context on top of base evidence:

~~~text
valid base + REACCEL/SECOND_LEG context
→ REACCUMULATION_CONFIRMED

valid base without reacceleration context
→ STRUCTURAL_BASE_CONFIRMED

reacceleration context without confirmed base
→ REACCUMULATION_WATCH_NO_CONFIRMED_BASE

explicit invalid base in reacceleration context
→ RESET_INVALIDATED
~~~

Reacceleration context cannot manufacture base_valid=true.

Breakout-origin is intentionally not treated as a base in B4. Existing project
research treats breakout-origin as secondary/noisy evidence; B4 preserves that
boundary instead of creating a new base owner.

Freshness reuses:

~~~text
BASE_SOURCE_MAX_AGE_SECONDS = 900
~~~

No Major-Mover base fallback is used.

Frozen same-input VPS A/B:

~~~text
Base adapter rows             = 6
Eligible candidate matches    = 5

base_valid true               = 3
base_valid false              = 1
base_valid null               = 2

baseline base score non-null  = 0
B4 base score non-null        = 4 live rows
eligible scored bases         = 3
~~~

Research state counts changed only by one candidate:

~~~text
B3 baseline:
LAGGARD_WEAK      184
ROTATION_WATCH    118

B4:
LAGGARD_WEAK      183
ROTATION_WATCH    119
~~~

TIAUSDT moved to ROTATION_WATCH because an existing 15M role-reversal support
retest was active, accepted, unmitigated, with 15M acceptance and micro HL.
Its downstream action remained WAIT_RECLAIM.

All downstream counts remained unchanged.

### C1 bounded derivatives admission reuse

C1 does not create a Capital Rotation derivatives fetcher. It reuses the
existing SPOT_V4_MAJOR_MOVER_CONTEXT_V1 bounded collector.

Cycle ordering is important:

~~~text
Micro / Unified Sonar
→ Major-Mover Context
→ Major-Mover Precursor
→ Fast Qualification / Entry Decision
→ Capital Rotation
~~~

Because Major-Mover Context runs before Capital Rotation in the same cycle, C1
uses the latest Capital Rotation snapshot from the prior cycle only.

Capital Rotation source freshness:

~~~text
max age = 900 seconds
future snapshot = rejected
stale snapshot  = rejected
missing snapshot = native selector only
~~~

Eligible prior-cycle research states:

~~~text
IGNITION_READY
HYPER_ARMED
SECOND_LEG_WATCH
PRE_HYPER_WATCH
~~~

ROTATION_WATCH and LAGGARD_WEAK do not consume derivatives slots.

Admission remains bounded:

~~~text
Major-Mover maximum symbols = 6
Capital Rotation reserved   = at most half, cap 3
remaining slots             = native Sonar/Micro selector
full-universe scan          = false
~~~

Capital Rotation candidates keep their existing canonical ordering; C1 does not
add another ranking formula.

Bounded VPS dry-run selected ARKUSDT/KSMUSDT/BIGTIMEUSDT from Capital Rotation
and CFGUSDT/CVXUSDT/WUSDT from native Sonar/Micro. All 6 returned derivatives
AVAILABLE with zero fetch errors. C1 changes admission only; C2 owns OI wiring
and C3 owns taker/funding persistence.

### C2 OI reservoir / impulse wiring

C2 makes the existing bounded Major-Mover Context derivatives payload the
direct OI evidence owner for Capital Rotation.

~~~text
Major-Mover Context
  derivatives.oi_delta_1h_pct
  derivatives.oi_delta_8h_pct
  derivatives.oi_delta_24h_pct
  derivatives.oi_since_base_pct
  derivatives.open_interest_value
        ↓
Capital Rotation OI Adapter
        ↓
Capital Rotation Live Context
        ├─ oi_reservoir_score
        └─ oi_impulse_score
~~~

New research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1@1.0.0
~~~

The distinction is explicit:

~~~text
OI_RESERVOIR != OI_IMPULSE
~~~

Reservoir preserves the existing historical Capital Rotation formula:

~~~text
15% * OI 1H
20% * OI 8H
30% * OI 24H
35% * OI since base
~~~

Only available components are renormalized, matching the prior implementation.

Impulse remains:

~~~text
oi_impulse_raw = oi_delta_1h_pct
~~~

A symbol can therefore have a meaningful reservoir while current OI impulse is
missing or weak. The two fields are never aliases.

Source freshness:

~~~text
OI_SOURCE_MAX_AGE_SECONDS = 900
~~~

Source states include AVAILABLE, UNAVAILABLE_FUTURES, MISSING,
TIMESTAMP_INVALID, FUTURE_REJECTED and STALE_REJECTED.

Spot-only/futures-unavailable symbols remain in the Capital Rotation universe.
Their OI evidence is null rather than zero and they receive no OI-based
exclusion or penalty.

The old Major-Mover Precursor reservoir_flow path is not used as an OI fallback
once C2 is active. Precursor remains an upstream source for non-OI Major-Mover
context until later sessions.

Observed runtime before source cutover had 5 usable OI rows through the legacy
Precursor path. The bounded C1 dry-run context used for C2 contained 6
derivatives-AVAILABLE rows and C2 mapped all 6 without another Binance request.

A same-process causal A/B with identical loaded inputs produced:

~~~text
adapter OFF:
OI reservoir scores = 0
OI impulse scores   = 0

adapter ON:
OI reservoir scores = 6
OI impulse scores   = 6

state delta:
KSMUSDT PRE_HYPER_WATCH -> ROTATION_WATCH

downstream counts:
unchanged
~~~

The A/B isolates adapter influence; it is not a claim that the pre-C2 runtime
had zero OI, because the legacy Precursor path separately exposed 5 rows.

### C3 taker persistence / funding-positioning context

C3 reuses SPOT_V4_MAJOR_MOVER_CONTEXT_V1 for current taker, funding and
long/short positioning evidence.

The Major-Mover collector already requested the last two 1H records for taker
and long/short endpoints. Before C3 it normalized only the last record and
discarded the previous sample. C3 preserves both samples; it adds no request.

Source path:

~~~text
Major-Mover Context
  taker ratio latest + previous
  funding rate
  global long/short latest + previous
  top account long/short latest + previous
  top position long/short latest + previous
        ↓
Capital Rotation Flow Adapter
        ↓
Capital Rotation Live Context
~~~

New research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1@1.0.0
~~~

Taker persistence semantics:

~~~text
2 valid 1H samples, both ratio > 1.0
→ PERSISTENT_BUY

2 valid 1H samples, both ratio < 1.0
→ PERSISTENT_SELL

latest > 1.0 but two-sample persistence fails
→ LATEST_BUY_UNCONFIRMED

latest < 1.0 but two-sample persistence fails
→ LATEST_SELL_UNCONFIRMED

only one valid sample
→ PARTIAL
→ never persistent confirmation
~~~

taker_ratio_persistence is the fraction of the two valid samples whose ratio is
above 1.0. It is null when fewer than two valid samples exist.

Immediate buy-flow scoring is now persistence-aware:

~~~text
COMPLETE + PERSISTENT_BUY
→ existing latest taker ratio / 2 normalization to 0..100

COMPLETE but not PERSISTENT_BUY
→ score 0

PARTIAL / MISSING / STALE / FUTURE
→ score null
~~~

The component weight remains unchanged at 15 percent of Ignition Now.

There is no fallback to Major-Mover Precursor single-print taker evidence or
Unified Sonar TAKER_BUY_DOMINANT for immediate_buy_flow_score once C3 is active.

Funding context is descriptive only:

~~~text
funding < 0 → NEGATIVE
funding = 0 → FLAT
funding > 0 → POSITIVE
missing     → UNAVAILABLE
~~~

C3 does not convert funding sign into BUY/SELL authority.

Long/short positioning fields carry latest, previous and delta context. They are
not scored in C3.

Freshness reuses:

~~~text
FLOW_SOURCE_MAX_AGE_SECONDS = 900
~~~

Bounded live collector evidence:

~~~text
selected symbols       = 6
derivatives available  = 6
fetch errors           = 0

PERSISTENT_BUY              = 1
LATEST_SELL_UNCONFIRMED     = 4
LATEST_BUY_UNCONFIRMED      = 1
~~~

Frozen same-input Capital Rotation A/B:

~~~text
flow adapter OFF:
immediate_buy_flow_score non-null = 0

flow adapter ON:
immediate_buy_flow_score non-null = 6
persistent_buy_confirmed          = 1

research state counts             = unchanged
downstream counts                 = unchanged
~~~

The adapter-off branch isolates C3 influence; it is not a historical statement
about older Precursor single-print flow coverage.

### D1 evidence coverage state contract

D1 separates score magnitude from evidence completeness without changing the
current state machine.

Capital Rotation already computed weighted component coverage inside:

~~~text
rotation_components.component_coverage
ignition_components.component_coverage
~~~

D1 does not invent another coverage formula. It promotes those existing values
to stable candidate-level contract fields:

~~~text
rotation_evidence_coverage
ignition_evidence_coverage
critical_evidence_flags
~~~

Coverage semantics:

~~~text
coverage = available canonical component weight / total canonical component weight
range    = 0.0 .. 1.0
~~~

This is intentionally weight-aware rather than a raw number-of-fields ratio.

The existing generic confidence_score is not the same thing. confidence_score
primarily describes history coverage, sector sample size and live freshness.
Evidence coverage describes whether the actual Rotation/Ignition score
components are present.

Critical evidence flags include:

~~~text
ROTATION_EVIDENCE_INCOMPLETE
IGNITION_EVIDENCE_INCOMPLETE

LIVE_RS_MISSING
STRUCTURE_TRIGGER_MISSING
STRUCTURE_TRIGGER_NOT_ACCEPTED
TRIGGER_ACCEPTANCE_UNKNOWN

OI_RESERVOIR_MISSING
OI_IMPULSE_MISSING
IMMEDIATE_BUY_FLOW_MISSING

ROOM_MISSING
BASE_STRUCTURE_MISSING
~~~

D1 explicitly emits:

~~~text
evidence_coverage_contract.state_gate_applied = false
~~~

Therefore a candidate may still be HYPER_ARMED with incomplete evidence in D1.
That visibility is intentional. D2 owns IGNITION_READY structure gating and D3
owns HYPER_ARMED evidence gating.

Frozen same-input evidence using the C3 cohort:

~~~text
rotation median coverage = 0.60
ignition median coverage = 0.45

rotation coverage < 0.60 = 3 / 390
ignition coverage < 0.50 = 320 / 390

rotation full coverage = 0 / 390
ignition full coverage = 0 / 390
~~~

Most common critical gaps:

~~~text
IGNITION_EVIDENCE_INCOMPLETE = 390
ROTATION_EVIDENCE_INCOMPLETE = 390
STRUCTURE_TRIGGER_MISSING    = 389
BASE_STRUCTURE_MISSING       = 384
ROOM_MISSING                 = 384
OI_RESERVOIR_MISSING         = 385
OI_IMPULSE_MISSING           = 385
IMMEDIATE_BUY_FLOW_MISSING   = 385
LIVE_RS_MISSING              = 320
~~~

State counts and downstream counts were unchanged versus the exact frozen C3
snapshot.

### D2 IGNITION_READY hard gate

D2 audits and hardens the existing IGNITION_READY structure requirement.

The classifier already required trigger acceptance before entering
IGNITION_READY and already handled FAILED_BREAKOUT / FAILED_RECLAIM as
ROTATION_WATCH + WAIT_RECLAIM overrides. D2 therefore does not introduce a
second state machine.

The hardened contract is:

~~~text
trigger_accepted is True
→ structure gate passes

trigger_accepted is False
→ cannot IGNITION_READY

trigger_accepted is None
→ cannot IGNITION_READY

truthy non-boolean value
→ cannot IGNITION_READY
~~~

This removes reliance on generic Python truthiness and makes the state contract
schema-explicit.

Candidate output now includes:

~~~text
ignition_ready_gate
  passed
  reason
  required_trigger_accepted
~~~

Reasons:

~~~text
STRUCTURE_ACCEPTED
STRUCTURE_TRIGGER_NOT_ACCEPTED
STRUCTURE_TRIGGER_UNKNOWN
FAILED_BREAKOUT
FAILED_RECLAIM
~~~

FAILED_BREAKOUT and FAILED_RECLAIM remain hard overrides:

~~~text
failed breakout/reclaim
→ rotation_state = ROTATION_WATCH
→ downstream_hint = WAIT_RECLAIM
→ ignition_ready_gate.passed = false
~~~

D2 does not change Rotation/Ignition weights or numeric state thresholds.

Frozen same-input evidence from the D1 cohort:

~~~text
gate pass STRUCTURE_ACCEPTED          = 1
gate fail STRUCTURE_TRIGGER_NOT_ACCEPTED = 4
gate fail STRUCTURE_TRIGGER_UNKNOWN   = 385

IGNITION_READY                        = 1
IGNITION_READY without exact True     = 0
~~~

The one IGNITION_READY row was WUSDT with trigger_accepted=true and
ignition_ready_gate.reason=STRUCTURE_ACCEPTED.

State counts and downstream counts remained identical to D1. D2 therefore
hardens the contract and regression boundary without introducing a new
promotion path.

### D3 HYPER_ARMED evidence gate

D3 converts the D1 evidence-quality observability contract into a bounded
research-state gate for HYPER_ARMED.

The gate is intentionally separate from the D2 IGNITION_READY structure gate.

Required HYPER_ARMED evidence:

~~~text
ignition_evidence_coverage >= 0.60
AND
LIVE_RS_MISSING not present
~~~

If a candidate otherwise classifies as HYPER_ARMED but fails either condition:

~~~text
state_before_evidence_gate = HYPER_ARMED
rotation_state             = PRE_HYPER_WATCH
downstream_hint             = WATCH_IMMEDIATE_FLOW
~~~

The gate does not apply to IGNITION_READY, SECOND_LEG_WATCH, ROTATION_WATCH,
LAGGARD_WEAK or INSUFFICIENT_DATA.

Candidate output adds:

~~~text
hyper_armed_evidence_gate
  applied
  passed
  reasons
  min_ignition_evidence_coverage
  live_rs_required
  state_before_gate
  state_after_gate
  cap_state

state_before_evidence_gate
~~~

Gate reasons:

~~~text
IGNITION_EVIDENCE_COVERAGE_BELOW_MINIMUM
LIVE_RS_MISSING
~~~

D3 also changes the current evidence coverage contract marker to:

~~~text
evidence_coverage_contract.state_gate_applied = true
~~~

because D1 coverage is now consumed by a state-quality gate.

Threshold validation was performed before promotion on the exact frozen D2
cohort:

~~~text
baseline HYPER_ARMED = 9

threshold 0.50 + Live RS mandatory
  keep = 4
  cap  = 5

threshold 0.60 + Live RS mandatory
  keep = 4
  cap  = 5

threshold 0.70 + Live RS mandatory
  keep = 0
  cap  = 9
~~~

0.60 was selected because it matches the documented state-quality reference,
does not exclude additional candidates versus 0.50 in this cohort, and avoids
the blanket elimination produced by 0.70.

Frozen same-input D2 -> D3:

~~~text
HYPER_ARMED       9 -> 4
PRE_HYPER_WATCH  57 -> 62
IGNITION_READY    1 -> 1
all other states  unchanged
downstream counts unchanged
~~~

Capped symbols:

~~~text
AVAXUSDT
BERAUSDT
DOTUSDT
HBARUSDT
SUIUSDT
~~~

BERAUSDT is an important independent RS example:

~~~text
ignition_evidence_coverage = 0.70
LIVE_RS_MISSING            = true
HYPER_ARMED                -> PRE_HYPER_WATCH
~~~

The remaining HYPER_ARMED rows all satisfy both requirements.

D3 changes state quality, not score calculation. Rotation Potential, Ignition
Now, final priority, component weights and numeric score thresholds are
unchanged.

### E1 sector breadth 1H / 4H

E1 extends the existing sector map rather than creating a new sector engine.

Source:

~~~text
Global Taxonomy V2 T10 PRIMARY membership
+
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
  coin_context.ret_1h_pct
  coin_context.ret_4h_pct
~~~

Only causal market-context rows are accepted:

~~~text
causal_boundary_verified = true
future_source_read        = false
~~~

For each sector E1 adds:

~~~text
breadth_positive_1h
breadth_positive_4h
sector_median_return_1h
sector_median_return_4h

observed_member_count_1h
observed_member_count_4h
short_horizon_coverage_1h
short_horizon_coverage_4h
~~~

Breadth semantics:

~~~text
breadth_positive_1h
= percent of observed 1H members with return_1h > 0

breadth_positive_4h
= percent of observed 4H members with return_4h > 0
~~~

Missing members are not converted to zero.

E1 explicitly emits:

~~~text
short_horizon_used_for_sector_strength = false
~~~

because current Unified Market Context is a bounded causal cohort rather than a
full 390-symbol short-horizon universe.

Frozen E1 evidence:

~~~text
sectors                     = 20
sectors with 1H evidence    = 17
sectors with 4H evidence    = 17
observed 1H member rows     = 70
observed 4H member rows     = 70
median sector coverage 1H   = 0.16
median sector coverage 4H   = 0.16
~~~

Examples from the frozen cohort:

~~~text
STORAGE
  observed 2 / 4
  breadth_positive_1h = 100%
  breadth_positive_4h = 100%

DEFI
  observed 8 / 31
  breadth_positive_1h = 87.5%
  breadth_positive_4h = 75%
~~~

Because coverage is still partial, these values are evidence/telemetry only.
E2 adds 24H/7D breadth, E3 adds excess vs BTC, and E5 handles sector-size /
small-N confidence before multi-horizon breadth can affect canonical sector
strength.

### E2 24H / 7D Sector Breadth

E2 reuses 24H rolling ticker changes already in Unified Attention Sonar
and locally stored normalized 1D closed candles for exact 7-calendar-day
daily-close returns. It does not fetch new Binance market data.

Sector fields: breadth_positive_24h, breadth_positive_7d,
sector_median_return_24h/7d, observed_member_count_24h/7d and
short_horizon_coverage_24h/7d.

24H: max source age 900 seconds, no future last_seen_at.
7D: eight contiguous completed D1 bars, max latest-close age 36 hours,
no future close, no missing-to-zero substitution.

Source semantics differ: 24H rolling ticker versus 7D completed daily
close-to-close. Neither affects sector_strength_score in E2.

Frozen evidence: 24H 104 members in 18/20 sectors, median coverage 26.67%.
7D cache 405/405 stale rejected, valid sector 7D observations zero.
State/downstream/sector strength are unchanged versus E1.

### E3 sector excess versus BTC

Sector output now contains sector_excess_vs_btc_1h/4h/24h/7d
(percentage points) and excess_matched_member_count_1h/4h/24h/7d.

1H/4H excess: median of valid paired UMC coin-vs-BTC RS values,
requiring matching coin/BTC closed candle cutoff and causal
timestamp, source freshness <=900s. These are **not** recomputed
through separate or stale BTC market snapshots.

24H excess: E2 rolling 24H Sonar sector return minus the **same
Sonar source's fresh BTCUSDT rolling 24H return**.

7D excess: E2 completed closed D1 sector return minus the **same
D1 cache's valid BTCUSDT 7D return**. BTC is read for benchmarking
but not added to eligible sector membership.

Missing BTC benchmark leaves excess null, not zero. Neither horizon
changes sector_strength_score or D1-D3 research-state gates.

Frozen E3 evidence: 1H/4H excess available at 70 matched members
across 17/20 sectors. 24H rolling BTC benchmark absent, 7D daily
archive stale (406/406 rows including BTC), so 24H/7D excess null.
Sector strength, state and downstream parity versus E2 PASS.

### E4 Sector Excess vs Alt-Universe and Breadth Velocity

E4 uses the active unique classified T10 PRIMARY alt-universe (BTC and
excluded/anchor-only symbols removed) and exposes an excess-vs-alt map
for horizons 1h/4h/24h/7d plus matched-member denominators.

1H/4H compare median sector paired causal BTC-relative RS to median
universe paired RS on exactly the same dominant closed-bar cutoff.
24H compares same-Sonar rolling-ticker sector and alt returns.
7D compares same-archive completed-D1 sector and alt returns.
Missing/stale values remain null, never backfilled.

The alt_universe_benchmark snapshot/UI field records denominators,
coverage, cutoff, and median for every horizon; the benchmark is
self-inclusive. E5 small-N confidence/shrinkage is not yet applied.

breadth_velocity is the 1H minus 4H positive participation breadth
for the SAME paired sector members, measured in percentage points.
It is NOT a chronological derivative or a BUY/SELL indicator.

Frozen: 390 eligible alt symbols, 70 valid 1H/4H observations
(17.95% coverage), 104 valid 24H (26.67%), 0 valid 7D.
Sector excess valid 17/20 at 1H/4H; 18/20 at 24H; 0 at 7D.
Breadth velocity valid for 17/20 sectors.
Sector-strength/state/downstream parity with E3 remains true.

### E5B — Small-N observability, no score calibration (8 October 2026)

E5A PR #989 froze the legacy double-coverage penalty: breadth contribution
is proportional to c^2 while other components use c, c=min(observed_n/8,1).
E5B (SectorMap 1.5.0 / Shadow 1.8.0) adds sample size/coverage,
confidence tier, shrinkage reference, and normalization mode diagnostics
to sector records and Shadow/UI. No scoring/ranking/sector-state modification.
Frozen same-input evidence 41 targeted+existing tests PASS; full suite
NOT RUN; runtime E4/E5B not cutover. Next DQ1A producer freshness audit.
See docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_E5B_SMALL_N_OBSERVABILITY_20261008.md.


### DQ1B (2026-10-08) — Guarded D1 archive resume preflight (source only)

Operator DQ1A proof at 2026-10-08T04:32:37Z: 466 scanned archive symbols,
409 STALE_REJECTED, 57 MISSING; 406 latest cutoffs at 2026-10-05
23:59:59.999 UTC, 3 older anomalies at 2026-09-03 02:59:59.999 UTC.
Prior producer universe.json archive_end=2026-10-05, 604 symbols.
No matching root-cron or timer hint; precise scheduler provenance remains
unverified. 466/604/390 cohorts are different and must not be conflated.

New DQ1B source-only operator preflight:
`scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py`.
Preview-only default. Explicit <=10 symbols, confirmed existing cutoff date,
8 closed contiguous D1 bars, <=4 missing fully closed days, no mixed cutoff,
and post-run D1 verification on future explicitly authorized execution.
Reuses existing archive producer (1D/one worker), not new collector or timer.
No production recovery or cutover performed in DQ1B source PR. See
`docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_BOUNDED_D1_RESUME_20261008.md`.
