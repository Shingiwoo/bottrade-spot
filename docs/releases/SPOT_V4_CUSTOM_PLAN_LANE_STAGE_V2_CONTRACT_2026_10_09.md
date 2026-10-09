# SPOT V4 — Custom Entry Alert V2: Lane × Movement Stage

**Date:** 2026-10-09
**Status:** Git-first implementation candidate; NOT deployed.
**Authority:** USER_MANUAL_ALERT / decision_authority=NONE / execution_effect=NONE
**Compatibility:** existing `SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1` stays accepted unchanged.

## 1. Contract

New strict schema: `SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2`.

The following top-level properties are required IN ADDITION to all existing V1 properties:

| Key | Allowed | Meaning |
|---|---|---|
| `trading_lane` | `FAST`, `MEDIUM`, `SWING` | Scalping / Day Trading / Swing Trading |
| `movement_stage` | `FRESH`, `CONTINUATION`, `SECOND_LEG` | Analyst-chosen market stage |
| `entry_mode` | `FIRST_IGNITION`, `SHALLOW_ACCEPTANCE`, `REACCELERATION` | Must match stage |
| `timeframe` | `5M`, `15M`, `1H` respectively | Actual execution trigger timeframe |

**`CHASE` is not a valid entry-stage plan.** A V2 JSON with `movement_stage=CHASE` returns `CHASE_IS_SKIP_NOT_ENTRY`. This is a hard deny, not an alarm to ARM.

| Lane | Trading mode | Setup authority (human analysis) | JSON execution timeframe | Max pre-entry expiry | Max post-trigger tracker hold |
|---|---|---|---|---|---|
| FAST | Scalping | 1H/15M | 5M | 12h | 12h |
| MEDIUM | Day Trading | 4H/1H | 15M | 24h | 24h |
| SWING | Swing Trading | 1D/4H | 1H | 168h | 168h |

V1 expiry stays 0.25–72h. V2 expires 0.25–12/24/168 hours by lane. V2 post-TP inactivity tracker: FAST 4h, MEDIUM 12h, SWING 48h. These are *paper/advisory lifecycle observations*, not forced live exits.

## 2. Phase-aware JSON trigger contract

`FRESH`: base → volume starts increasing → first BOS → micro higher-low → consider entry. JSON must use `FIRST_IGNITION`.

`CONTINUATION`: breakout → shallow pullback → buyer holds → micro-high reclaim → consider entry. JSON must use `SHALLOW_ACCEPTANCE`.

`SECOND_LEG`: first pump → healthy correction → higher-low → buyer reacceleration → reclaim → consider entry. JSON must use `REACCELERATION`.

**Important limitation:** V2 does NOT invent candle history or automatically infer the entire narrative. The stage and entry mode are explicitly provided by the analyst. Existing runtime primitives support **simultaneous** `conditions.all` evaluation: they cannot prove a historical sequence (BOS → pullback → reclaim), real-time buyer-flow persistence, RS, or OI by themselves. Those gates remain mandatory analyst-side before ARM and at trigger. Do not claim V2 implements a stateful sequence engine.

Before accepting an entry alert, **V2 strict validator and server pretrigger** both require:
1. Exactly one `PRICE_IN_ZONE`.
2. At least one `CANDLE_CLOSE_ABOVE` (LONG) or `CANDLE_CLOSE_BELOW` (SHORT) on the lane timeframe.
3. At least one `HL_CONFIRMED` or `HH_CONFIRMED` (LONG), `LH_CONFIRMED` or `LL_CONFIRMED` (SHORT) at a **lane-allowed refinement TF**: FAST 5M; MEDIUM 5M or 15M; SWING 15M or 1H. The closed-candle requirement remains on the lane's primary timeframe. This prevents MEDIUM first-ignition from being forced to wait for a new 15M pivot when a valid 5M HL already exists.
4. The candle-close trigger threshold must be capable of overlapping the entry zone: for LONG, close threshold ≤ zone high; for SHORT, close threshold ≥ zone low.
5. All V1 geometry, target ordering, authority and supported primitive checks remain in force.

V2 metadata identifies the expected setup and makes wrong-lane JSON fail closed. **It does not by itself fix missed-move notification** or automatically convert a stale retest plan into a continuation plan.

## 3. Example JSON — FAST / CONTINUATION (fictional only)

```json
{
  "schema": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2",
  "symbol": "EXAMPLEUSDT",
  "side": "LONG",
  "trading_lane": "FAST",
  "movement_stage": "CONTINUATION",
  "entry_mode": "SHALLOW_ACCEPTANCE",
  "timeframe": "5M",
  "entry": {"type": "ZONE", "low": 0.1010, "high": 0.1020},
  "conditions": {"all": [
    {"type": "PRICE_IN_ZONE"},
    {"type": "CANDLE_CLOSE_ABOVE", "price": 0.1014, "timeframe": "5M"},
    {"type": "HL_CONFIRMED", "timeframe": "5M", "within_bars": 6}
  ]},
  "invalidation": 0.0980,
  "targets": [0.1080, 0.1150],
  "expires_in_hours": 4,
  "repeat": false,
  "note": "FICTIONAL DATA; advisory only. Revalidate flow, room and BTC at alert."
}
```

To turn this into FRESH, use `movement_stage=FRESH` and `entry_mode=FIRST_IGNITION`, but **rederive** entry zone and levels from a fresh base, not by editing labels alone. For SECOND_LEG, use `movement_stage=SECOND_LEG` and `entry_mode=REACCELERATION`, and require actual pullback/reclaim evidence before ARM.

MEDIUM changes: `trading_lane=MEDIUM`, `timeframe=15M`; the candle condition is 15M while HL may be 5M or 15M. SWING uses `trading_lane=SWING`, `timeframe=1H`; close must be 1H and structural refinement may be 15M or 1H. Prices, setup, targets and expiry must always be recalculated for the lane.

## 4. Operational controls and known gaps

- **NO AUTO-BUY:** Triggered JSON is a *notification*, never `CANONICAL_READY` or an order.
- **NO CHASE:** A post-pump/vertical symbol with insufficient room stays SKIP and has no Custom Plan V2 JSON.
- **NO OLD-ZONE SHIFT:** RLC/STRK/NEAR were missed due to deep retest assumptions. A missed opportunity needs *new* 1H/15M/5M structure, not automatic zone adjustment.
- **V1 STILL SUPPORTED:** Existing V1 imports and existing ARMED tracker records remain unchanged.
- **NOTIFICATIONS:** `MOMENTUM_OBSERVED` and `MISSED_MOVE/STALE_PLAN` are separate future capabilities and must not be claimed deployed by this PR.
- **DEPLOY CONTROL:** merge exact SHA → isolated tests → Git-first deploy with rollback. No running process, cron, data file, or Telegram route is modified by this PR.
