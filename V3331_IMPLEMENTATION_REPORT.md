# Coin Screener v3.3.31 — Implementation Report

## Scope

v3.3.31 implements the corrective scope derived from the v3.3.29/v3.3.30 shadow evidence, LINKUSDT contradictory READY case, top-gainer recall audit, lower-timeframe BTW reference, and the reviewed Support/Resistance scripts.

The S&R code is an independent Python reimplementation of the underlying concepts. No Pine source is copied into the package.

## Implemented changes

### 1. Recency-aware SMC

- A bullish CHoCH→BOS sequence is retired after a newer bearish structure event.
- SMC output now separates:
  - `structure_score` from 0–5;
  - `execution_readiness_score` from 0–5;
  - signed `raw_score` for diagnostics.
- Scores can no longer display values such as `6/5` or `-1/5`.
- `ready_direction_gate` records exact conflicts.

### 2. Final READY direction consistency

A long READY is blocked when the latest confirmed execution/setup structure is bearish and no fresh bullish CHoCH→BOS exists afterward.

Resulting status:

```text
WAIT_FRESH_BULLISH_STRUCTURE
```

This directly addresses the LINKUSDT v3.3.30 failure mode.

### 3. Point-in-time S&R zone engine

New module:

```text
screener_v33/support_resistance.py
```

Features:

- right-confirmed pivots;
- lazy 5M execution-frame acquisition for lane-eligible Main and Pump candidates;
- alternating Donchian swings;
- ATR-normalized support/resistance zones;
- overlap merging;
- unique touch episodes;
- sweep/reclaim episodes;
- buffered close break/mitigation;
- one-step role reversal;
- zone strength score;
- nearest active support and resistance;
- structural invalidation;
- room to nearest resistance.

### 4. Resistance room gate

A long plan cannot skip a nearby active resistance and use a distant daily swing as TP1.

When room to the nearest valid resistance is below 4%:

```text
NEAREST_RESISTANCE_ROOM_BELOW_MIN
WAIT_RESISTANCE_BREAK_RETEST
```

### 5. Structural invalidation salvage

The trade-plan builder can use the nearest confirmed S&R support zone and lower-timeframe ATR noise floor before falling back to 1H/4H EMA or swing support.

Risk caps and TP caps are unchanged.

### 6. Candidate-wide SMC/S&R evidence

SMC and S&R are attached before the trade-plan gate for Main candidates, including `BLOCKED_TRADE_PLAN`. Pump risk records also receive SMC/S&R evidence.

This removes the v3.3.30 diagnostic gap where gainer candidates showed `SMC_SCORE=None`.

### 7. Top-gainer diagnostic admission

The top 50 eligible gainers with at least +2% 24h change are tracked as a complete diagnostic cohort. Symbols outside the normal Main universe receive a non-production diagnostic evaluation; already-admitted symbols are tagged into the same recall output.

Properties:

```text
diagnostic_only=true
production_eligible=false
revalidation disabled
READY emission impossible
```

Output:

```text
hasil_gainer_diagnostic_v3_3.json
hasil_gainer_diagnostic_v3_3.csv
```

### 8. State migration helper

Added `scripts/migrate_state_v3330_to_v3331.py` to archive v3.3.30 shadow history and merge READY/lifecycle state without contaminating v3.3.31 S&R statistics with old `runs.jsonl` records.

### 9. Telegram corrections

- Empty exported variables can now be populated by `.env`.
- SMC messages show separate structure/execution scores.
- S&R room is shown in shadow alerts.
- Deduplication excludes `snapshot_as_of` and uses material state transitions.
- Repeated unchanged TRX-style notifications are suppressed.

## Local verification

```text
VERSION=3.3.31
PYTHON_COMPILE=PASS
BASH_SYNTAX=PASS
EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS
SMC_RECENCY_DIRECTION_GATE_CONTRACT=PASS
SNR_POINT_IN_TIME_ZONE_LIFECYCLE_CONTRACT=PASS
SNR_NEAREST_ROOM_GATE_CONTRACT=PASS
GAINER_DIAGNOSTIC_ADMISSION_CONTRACT=PASS
TELEGRAM_MATERIAL_STATE_DEDUP_CONTRACT=PASS
UNIT_TEST_SUITE=255_PASS
```

## Network acceptance still required

Local tests do not prove real-market performance. The following remain VPS acceptance gates:

- EDU exact outcome remains `TARGET_FIRST`;
- BEAMX exact outcome remains `TARGET_FIRST`;
- OPN exact outcome remains `STOP_FIRST`;
- positive/negative quality cohort;
- LINK snapshot rejected until fresh bullish execution structure;
- gainer diagnostic recall target ≥90%;
- S&R room and invalidation impact over at least 24 hours of shadow runs.

## Package acceptance

```text
MANIFEST_FILES=230
ZIP_ENTRIES=235
EXTRACTED_MANIFEST_HASH=PASS
EXTRACTED_FORBIDDEN_CONTENT=0
EXTRACTED_VERIFY_EXIT_CODE=0
```

## Release status

```text
STATIC_AND_UNIT=PASS
PACKAGE_INTEGRITY=PASS
REAL_MARKET_EPISODE_REPLAY=PENDING_VPS
GAINER_RECALL_ACCEPTANCE=PENDING_VPS
SHADOW_24H_ACCEPTANCE=PENDING_VPS
FINAL_STATUS=DOMAIN_ACCEPTANCE_PENDING
```
