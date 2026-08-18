# SPOT V4 Promotion Bottleneck Forensic V3

## Status

```text
STATUS=ACTIVE SHADOW / RESEARCH — FORENSIC ONLY
MODEL=SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3
EXECUTION_EFFECT=NONE
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_GATE_CHANGE=NO
THRESHOLD_CHANGE=NO
```

This forensic does **not** modify the active FAIR admission scheduler, active V4 paper/runtime state, canonical READY, Telegram, paper settlement, or live-order safety.

## Why this forensic exists

Promotion Bottleneck V2 isolated two unusually clean false-negative families after admission:

1. **TUT** repeatedly reached `V4_ARMED_SHADOW` while the only blocker was `TRIGGER_CONFIRMATION_REQUIRED`, then continued materially higher.
2. **RED / LA / XAI** repeatedly failed `PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED` while later producing material forward movement.

Source review identified a concrete semantic mismatch in the existing persistent-acceptance search:

```text
original generation trigger
        ↓
original higher_low evidence
        ↓
structural_pullback frozen once
        ↓
scan later closed candles
        ↓
new higher-low may form later
        ↓
current acceptance search does not recompute it
```

By contrast, `_generation_at_acceptance()` already recomputes the latest higher-low at the acceptance timestamp. V3 tests whether this mismatch is causally relevant without changing the running implementation.

## Frozen scope

```text
PRIMARY FALSE NEGATIVE
TUTUSDT
REDUSDT
LAUSDT
XAIUSDT

MIXED CONTROLS
ACEUSDT
EDENUSDT
GPSUSDT

ROOM CONTROL
ONGUSDT

LATE-READY CONTROL
OPNUSDT
```

Overlapping tracker observations are deduplicated to one symbol-level anchor for this forensic. Observation counts remain recorded as provenance and must not be treated as independent opportunities.

## H1 — Dynamic Higher-Low Acceptance

### Current path

The current path is replayed unchanged:

```text
HL = original generation higher-low evidence
structural_pullback = frozen boolean
        ↓
closed-candle acceptance scan
        ↓
EMA13 hold >= 4 on 5m or 15m
opposing bearish volume contracts
```

### Counterfactual path

V3 adds a research-only comparator:

```text
for every closed 5m candle after trigger
and before min(next generation, acceptance window):

    recompute latest higher-low using only candles closed by that timestamp
    recompute EMA13 hold
    recompute opposing-volume contraction
    run the same continuation acceptance proxy
```

If the higher-low detector exposes a pivot timestamp, an explicitly pre-trigger pivot is rejected as a newly-developed pullback. If the detector does not expose a pivot timestamp, the report records that limitation rather than inventing a timestamp.

The following remain unchanged:

```text
MIN_ROOM_PCT = existing policy (4%)
risk policy = unchanged
support / maturity = unchanged
SMC direction = unchanged
anti-chase = unchanged
volume acceleration threshold = unchanged
closed-candle-only = required
no lookahead = required
```

A dynamic-HL acceptance is **not** a READY by itself. V3 then reruns the existing generation evaluator and `SPOT_V4_GENERATION_REARM_V2`. `counterfactual_ready=true` requires both:

```text
strategy_ready_executable_shadow = true
AND
generation_rearm_qualified = true
```

## H2 — Final Trigger Attribution

The existing `_generation_at_acceptance()` trigger is decomposed exactly as implemented:

```text
trigger_valid =
    higher_low
    AND persistent_acceptance
    AND volume_accel >= configured minimum
    AND local_chase <= configured limit
```

V3 records for every accepted generation:

```text
higher_low       PASS / FAIL
acceptance       PASS / FAIL
volume_accel     PASS / FAIL
chase            PASS / FAIL
stored_trigger_valid
recomputed_trigger_valid
trigger_formula_match
failed_components
```

This is intended to answer the TUT question directly. A result such as:

```text
higher_low       PASS 5/5
acceptance       PASS 5/5
volume_accel     FAIL 5/5
chase            PASS 5/5
```

would isolate the final-trigger bottleneck much more precisely than `TRIGGER_CONFIRMATION_REQUIRED` alone.

## Point-in-time and outcome discipline

Candidate selection never uses the later TP/SL outcome.

For each generation V3 first determines the earliest point-in-time current/dynamic candidate using only data available by that candidate timestamp. Only after qualification does the existing ordered TP1 replay supply the descriptive outcome.

The report records:

```text
current_acceptance_found_count
dynamic_hl_acceptance_found_count
dynamic_hl_acceptance_rescue_count
current_ready_count
dynamic_hl_ready_count
earliest_dynamic_hl_ready_at
earliest_dynamic_hl_ready_before_first_4pct
earliest_dynamic_hl_ready_outcome
current_trigger_attribution
dynamic_hl_trigger_attribution
```

## Interpretation rules

### H1 candidate defect strengthened

H1 is strengthened when RED/LA/XAI-like generations show:

```text
current acceptance = NOT FOUND
dynamic-HL acceptance = FOUND
```

and the later unchanged safety/strategy gates remain valid.

### H1 not sufficient

Dynamic acceptance by itself is insufficient if the candidate still fails room, risk, support maturity, SMC, stop safety, market freshness, or anti-chase.

### H2 candidate defect strengthened

H2 is strengthened when TUT's `V4_ARMED_SHADOW` generations repeatedly fail one trigger component while the other three pass and the move later continues.

This forensic does not decide whether a threshold should change. It only identifies which implemented component is responsible.

## Required VPS validation

Use the exact branch SHA after the documentation-sync commit is complete.

```bash
cd /home/bottrade-spot-sync

git fetch origin
git checkout <EXACT_V3_SHA>

git status --short
git rev-parse HEAD

RUNTIME="/home/coin_screener_v4_0_0_rc1_1"
TRACKER="/home/coin_screener_v3_3_35_package/forward_runtime_v3335/forward_high_mover_v3335.json"
PY="$RUNTIME/.venv/bin/python"
OUT="/mnt/spot/ext/replay/spot_v4_promotion_bottleneck_forensic_v3.json"

"$PY" -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_v4_promotion_bottleneck_forensic_v3.py

"$PY" -W error::DeprecationWarning -m pytest -q

"$PY" scripts/check_documentation_sync_v1.py \
  --base 6b78416ff0b374cb916f72292b8838aab625b4c3 \
  --head HEAD

"$PY" scripts/spot_v4_promotion_bottleneck_forensic_v3.py \
  --target "$RUNTIME" \
  --tracker "$TRACKER" \
  --json-out "$OUT" \
  --acceptance-window-minutes 180 \
  --replay-horizon-hours 72 \
  --max-generations 12

sha256sum "$OUT"
```

Expected invariant lines:

```text
READ_ONLY=TRUE
PRODUCTION_GATE_CHANGE=NO
THRESHOLD_CHANGE=NO
COHORT_RESET=NO
```

The replay must additionally have no unexplained frame errors before any causal conclusion is accepted.

## Promotion rule

No strategy change is authorized by the existence of this tool or by a software PASS.

A successor patch is permitted only after the V3 report identifies a narrow causal mechanism and the proposed fix is separately validated against:

```text
primary false negatives
mixed controls
room control
late-ready control
existing RC1 winners / regression suite
forward cohort after a new reviewed cutover if strategy semantics change
```

The FAIR collector continues independently toward its evidence target while this forensic runs.