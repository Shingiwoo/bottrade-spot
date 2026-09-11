# Spot V4 Initial Detection Elliott Wave Profile V1

Status: **RESEARCH / SHADOW / OBSERVABILITY ONLY**

## Objective

Add a deterministic Elliott-style context layer to the existing causal 15m
`🔎 DETEKSI AWAL` snapshot. This is not discretionary Elliott Wave counting and
is not a signal authority. The model only maps the observed LL/LH reclaim and
Fib pullback geometry into bounded research states.

## Why this exists

Replay of mature initial-detection episodes showed that the recurring structure
under study is not adequately described by Fib alone. The intended sequence is:

```text
bearish LL/LH structure
    -> latest LL reclaims/hits prior LH
    -> impulse high forms (Wave-1 candidate)
    -> pullback from that high toward Fib 0.383 / 0.500 (Wave-2 candidate)
    -> post-pullback rebound (Wave-3 candidate)
```

The existing replay also showed that Fib 0.383/0.500 by itself is not sufficient
for READY authority; therefore V1 remains strictly research-only.

## Causal data contract

Input remains the same Binance Spot 15m kline frame used by
`SPOT_V4_INITIAL_DETECTION_STRUCTURE_SNAPSHOT_V1`.

Only candles satisfying:

```text
KLINE_CLOSE_TIME < first_discovered_at
```

may participate in the snapshot. Binance `startTime`/`endTime` semantics remain
UTC; this feature does not introduce a private endpoint or order call.

## Deterministic states

```text
EW_PRE_RECLAIM
EW_W1_RECLAIM
EW_W2_FIB_0383
EW_W2_FIB_0500
EW_W2_DEEP
EW_W3_CANDIDATE
EW_INVALID
EW_NO_SETUP
```

Definitions:

- `EW_PRE_RECLAIM`: causal LL/LH anchor exists but the LH has not yet been hit.
- `EW_W1_RECLAIM`: price has hit/reclaimed the LH and a valid impulse high is
  present; Wave-2 has not retraced to 0.383 yet.
- `EW_W2_FIB_0383`: retracement is at least 0.383 but still shallower than 0.500.
- `EW_W2_FIB_0500`: retracement is 0.500 through 0.618.
- `EW_W2_DEEP`: retracement is deeper than 0.618 while the Wave-1 origin LL
  remains intact.
- `EW_W3_CANDIDATE`: after a qualifying Wave-2 pullback, the rebound has
  recovered at least 50% of the pullback-to-Wave-1-high distance.
- `EW_INVALID`: the Wave-1 origin LL is broken.
- `EW_NO_SETUP`: no deterministic bearish LL/LH anchor is available.

The `EW_W3_CANDIDATE` threshold is a research heuristic, not a canonical Elliott
Wave rule. It exists so replay can test whether continuation after Wave-2 adds
incremental edge.

## Fibonacci ownership

For V1:

```text
impulse = origin_LL -> Wave1_high
Fib 0.383 = Wave1_high - 0.383 * impulse
Fib 0.500 = Wave1_high - 0.500 * impulse
```

The origin is the latest causal LL participating in the bearish LL/LH anchor.
The high is measured only after the target LH has been touched. This prevents
using an unrelated older swing or the Telegram send price as the Fib anchor.

## Early-structure profile tags

The same model emits a non-authoritative `structure_profile` tag when evidence
allows it:

```text
EARLY_RECLAIM_DOUBLE_LL
EARLY_RECLAIM_DELAYED
EARLY_RECLAIM_COMPRESSED
BULLISH_FLIP_HH_HL
EARLY_RECLAIM_GENERIC
```

These tags are research labels. They must not create READY or bypass Entry
Planner qualification.

## Snapshot integration

`initial_detection_structure_snapshot_v1.py` embeds the result as:

```json
{
  "elliott_wave": {
    "authority": "RESEARCH_SHADOW_ONLY",
    "stage": "EW_W2_FIB_0500",
    "origin_ll": 0.0,
    "target_lh": 0.0,
    "wave1_high": 0.0,
    "fib_0383": 0.0,
    "fib_0500": 0.0,
    "structure_profile": "EARLY_RECLAIM_COMPRESSED"
  }
}
```

Exact prices above are illustrative only.

## Safety invariants

```text
DISCOVERY_CHANGE        = NO
STRATEGY_CHANGE         = NO
ENTRY_PLANNER_CHANGE    = NO
READY_POLICY_CHANGE     = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_DEFINITION_CHANGE   = NO
ANTI_CHASE_CHANGE       = NO
TELEGRAM_FORMAT_CHANGE  = NO
PEMANTAUAN_AWAL_CHANGE  = NO
SIAP_ENTRY_CHANGE       = NO
LIVE_ORDER_CHANGE       = NO
```

## Promotion rule

Do not promote Elliott states into Entry Planner or READY authority from labels
alone. Replay/forward evidence must demonstrate incremental improvement against
the current baseline, especially lower LL-invalidation/direct-SL rates while
preserving meaningful +4%/+8% continuation.
