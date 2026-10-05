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
0.10×breadth_10
+0.20×breadth_20
+0.25×breadth_30
+0.30×breadth_50
+0.15×breadth_100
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
