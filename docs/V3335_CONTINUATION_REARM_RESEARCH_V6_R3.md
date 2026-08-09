# Coin Screener v3.3.35 — Continuation Rearm Research V6 R3

## Scope

`V6 R3` is a **research-only attribution layer** over persisted V6/R2 JSON reports.
It does not modify core READY, execution, Telegram, lifecycle state, room, risk,
RR, SMC, or chase thresholds.

## Why R3 exists

TUTUSDT R2 established three shadow-ready generations:

- generation 3: risk ~3.76%, STOP_FIRST, MFE >4%;
- generation 11: risk ~2.50%, STOP_FIRST;
- generation 24: risk ~1.95%, TP1_FIRST.

This is enough to prove that post-stop re-arm can become valid later, but not
enough to create a production gate. R3 therefore extracts point-in-time
features and performs descriptive rule sweeps only.

## Canonical outcome remains canonical

R3 never rewrites `STOP_FIRST` as a win. It adds a separate research milestone:

- `TP1_FIRST`
- `FOUR_PCT_BEFORE_STOP`
- `STOP_BEFORE_FOUR_PCT`

This matters because the current research plan defines TP1 as
`max(+4%, 2R)`. A setup with 3.75% risk needs roughly +7.5% to hit canonical
TP1 even if price first advances more than +4%.

## Features

For every `strategy_ready_executable_shadow` generation R3 records:

- risk percentage;
- TP1 distance percentage;
- support source/timeframe/provenance;
- support confirmation age at trigger;
- distance from entry to support;
- local chase;
- volume acceleration;
- SMC structure/execution scores;
- room state;
- canonical TP1/STOP outcome;
- +4% milestone-before-terminal;
- MFE and MAE.

## Rule sweep

The rules are predeclared attribution probes, not production gates:

- `RISK_LE_2P0`
- `RISK_LE_2P5`
- `SUPPORT_AGE_LE_5M`
- `SUPPORT_AGE_LE_10M`
- `SUPPORT_DISTANCE_LE_1P5`
- `TP1_DISTANCE_LE_4P25`
- `RISK_LE_2P5_AND_SUPPORT_AGE_LE_10M`
- `COMPACT_GEOMETRY`
- `BALANCED_REACCELERATION`

Every rule emits `small_sample_warning=true` until at least 20 selected
observations exist. No rule may be promoted from the TUT control alone.

## Usage

```bash
PY=/home/coin_screener_v3_3_35_package/.venv/bin/python
REPORT=/home/coin_screener_v3_3_35_package/research/continuation_rearm_v6_r2/tut_*.json

$PY scripts/spot_continuation_rearm_research_v6_r3.py \
  $REPORT \
  --json-out /home/coin_screener_v3_3_35_package/research/continuation_rearm_v6_r3/tut_r3.json
```

Multiple persisted V6-style reports or shell globs may be supplied. This is the
intended path for cohort expansion.

## Safety contract

```text
READ_ONLY=TRUE
CORE_STRATEGY_CHANGED=NO
CORE_THRESHOLDS_CHANGED=NO
RISK_CAP_CHANGED=NO
ROOM_THRESHOLD_CHANGED=NO
RR_THRESHOLD_CHANGED=NO
READY_CREATION_CHANGED=NO
EXECUTOR_CHANGED=NO
PRODUCTION_STATE_TOUCHED=NO
```

R3 is evidence collection only. A production quality-reset change requires a
larger positive/negative cohort and explicit acceptance evidence.
