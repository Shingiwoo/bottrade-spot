# Coin Screener v3.3.35 — Leader Rotation, Forward Recall, and Premium Retest Hardening

## Incident basis

The v3.3.34 shadow window produced four READY plans: three `STOP_FIRST` and one
`FILLED_NO_EVENT`. All four were premium-zone pre-pump structures with execution
score 4 and `retest_required=true`. At least one record also carried
`room_pct=null` while `room_gate_pass=true`. The same VPS run demonstrated high
memory use when `runs.jsonl` duplicated complete evaluator arrays across resumes.

## Implemented controls

### 1. Spot leader-rotation discovery

`SPOT_LEADER_ROTATION_DISCOVERY_V3335` expands diagnostics through bounded source
quotas:

- scan-to-scan acceleration;
- early momentum;
- top gainers;
- volume rotation;
- proximity to the 24-hour high;
- reversal acceleration.

Leader admission remains `diagnostic_only=true`. It cannot bypass Main/Pump
strategy, active-market, freshness, room, risk, anti-chase, or revalidation
gates. Pump-to-Main production promotion retains precedence over diagnostic
leader admission.

### 2. Premium two-stage retest

Premium pre-pump candidates now enter `ARMED`, not READY. Closed-candle READY
requires this ordered evidence:

1. touch of the retest/support zone;
2. a later bullish acceptance close above the zone and EMA13;
3. a distinct later hold candle;
4. a higher low;
5. EMA13 hold;
6. contracting bearish-volume share;
7. renewed bullish quote volume.

A touch or one recovery candle alone remains non-READY.

### 3. Canonical null-room fail-closed

For live `PRE_PUMP_STRUCTURE_ARMED` revalidation:

```text
nearest_resistance missing
OR nearest_resistance_room_pct = null
→ WAIT_ROOM_REVALIDATION
→ CANONICAL_ROOM_UNAVAILABLE
→ sendable=false
```

A distant synthetic target cannot convert unknown room into live READY.

### 4. Forward high-mover denominator

`FORWARD_HIGH_MOVER_AUDIT_V3335` registers every active Binance Spot ticker at
fixed checkpoints and compares candidate lifecycle timestamps against sampled
forward returns. It records first discovery, WATCH, ARMED, READY, and first
+4/+8/+12/+20 percent timestamps.

This is research-only and does not change a strategy decision. The sampled
maximum is scan-resolution evidence; exact intrainterval highs still require a
separate 1-minute replay.

### 5. Read-only cohort reporting

`spot_outcome_cohort_audit_v3335.py` produces:

- all observations;
- 8% high movers;
- missed high movers;
- blocked-but-rallied observations;
- discovery/WATCH/ARMED/READY episode cohorts;
- coverage breakdowns by mode, status, and discovery source.

### 6. OOM-safe shadow resume

`shadow_acceptance_v3335.py` writes compact `runs.jsonl` records. Full evaluator
arrays remain in each `run_*` directory and are not duplicated into cumulative
state. Historical run records are streamed line-by-line during resume. Default
worker counts are reduced to the package's bounded runtime defaults: 8 scanner
workers and 6 revalidation workers.

### 7. Non-destructive migration

`migrate_state_v3334_to_v3335.py`:

- merges Telegram delivery evidence;
- preserves advisory gainer persistence;
- archives v3.3.34 lifecycle evidence but imports zero active plans;
- starts a clean forward-audit denominator;
- deletes no source state.

## Static acceptance

```text
VERSION=3.3.35
UNIT_TEST_SUITE=288_PASS
LEADER_ROTATION_EARLY_DISCOVERY=PASS
PREMIUM_ONE_CANDLE_READY=BLOCKED
PREMIUM_TWO_STAGE_RETEST=PASS
NULL_ROOM_READY=BLOCKED
FORWARD_HIGH_MOVER_DENOMINATOR=PASS
V3334_ACTIVE_SPOT_MARKET_GUARD=PASS
EXECUTOR_ENABLED=NO
```

## Non-claims

Static acceptance does not prove profitability, high-mover recall, or a 60%
TP1-first rate. Domain acceptance requires a fresh v3.3.35 shadow window of at
least seven days, at least 20 mature +8% mover episodes, and at least 15–20
mature READY outcomes. Live order execution remains absent and disabled.
