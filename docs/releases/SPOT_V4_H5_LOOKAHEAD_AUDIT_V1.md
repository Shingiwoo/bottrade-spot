# Spot V4 H5 Lookahead Audit V1 — Phase-A Closeout

Date: 2026-09-26

Status: **LOOKAHEAD_PASS_PHASE_A / H5 COMPLETE / H6 READY TO START**

## Contract

H5 implements the plan requirement:

```text
full history logically truncated at t
vs
dataset physically ending at t
```

Expected parity:

```text
same feature snapshot
same discovery
same lane
same strategy/profile evidence
same entry plan
```

Any material mismatch is `LOOKAHEAD_FAIL` and the affected evidence must not
enter calibration.

## Audit method

Each audited timestamp is evaluated from the same causal checkpoint immediately
before `t`.

Logical branch:

```text
full H2.3 normalized history
→ unchanged H4 HistoricalKlineClient
→ as_of=t
→ H4 pipeline for t
```

Physical branch:

```text
H2.3
→ separately materialized Parquet root
→ only 5m/15m rows with close_time_ms <= t
→ unchanged H4 pipeline for t
```

The physical root contains 256 trailing closed bars per Phase-A symbol and
interval, which is greater than the maximum 120 bars requested by the H4
market-context/invalidation/qualification modules.

Both branches use the exact same pre-`t` checkpoint.

## Static causal guard

The H4 modules used by H5 currently contain six `get_klines(...)` calls.

```text
market reads found       = 6
market reads with as_of  = 6
unbounded market reads   = 0
STATIC_CAUSAL_GUARD      = PASS
```

This test fails if a future code change adds an H4 market read without an
explicit `as_of` boundary.

## Stratified physical-vs-logical evidence

Seven audits were run.

| Case | Year | Expected anchor | Decision rows | Decision mismatch | Anchor mismatch | Stage mismatch | Future physical rows | Verdict |
|---|---:|---|---:|---:|---:|---:|---:|---|
| FAST / BREAKOUT / FAST_EXPLOSIVE | 2024 | AVAXUSDT | 3 | 0 | 0 | 0 | 0 | PASS |
| MEDIUM / PULLBACK / PULLBACK_EXPANSION | 2024 | BNBUSDT | 8 | 0 | 0 | 0 | 0 | PASS |
| SWING / MOMENTUM / SWING_EXPANSION | 2024 | PEPEUSDT | 8 | 0 | 0 | 0 | 0 | PASS |
| MEDIUM / BREAKOUT / SWING_EXPANSION | 2024 | AVAXUSDT | 6 | 0 | 0 | 0 | 0 | PASS |
| FAST / BREAKOUT / SWING_EXPANSION | 2024 | XRPUSDT | 2 | 0 | 0 | 0 | 0 | PASS |
| FAST / PULLBACK / PULLBACK_EXPANSION | 2025 | XRPUSDT | 1 | 0 | 0 | 0 | 0 | PASS |
| FAST / PULLBACK / PULLBACK_EXPANSION | 2026 | DOGEUSDT | 5 | 0 | 0 | 0 | 0 | PASS |

Every expected anchor was reproduced by both branches.

For every common anchor, H5 compares canonical hashes for:

- feature snapshot;
- discovery;
- opportunity identity;
- market context;
- structure;
- lane;
- full strategy/profile evidence;
- entry plan;
- freeze metadata;
- complete anchor payload.

All compared stage hashes matched.

## Coverage gate

The H4 full Phase-A replay produced 323 frozen anchors with six distinct
lane-strategy-profile combinations.

H5 covers all six:

```text
FAST   / BREAKOUT / FAST_EXPLOSIVE
FAST   / BREAKOUT / SWING_EXPANSION
FAST   / PULLBACK / PULLBACK_EXPANSION
MEDIUM / BREAKOUT / SWING_EXPANSION
MEDIUM / PULLBACK / PULLBACK_EXPANSION
SWING  / MOMENTUM / SWING_EXPANSION
```

Year coverage:

```text
2024 = covered
2025 = covered
2026 = covered
```

Aggregate:

```text
FINAL_STATUS                    = LOOKAHEAD_PASS_PHASE_A
AUDIT_COUNT                     = 7
REQUIRED_COMBOS                 = 6
COVERED_COMBOS                  = 6
MISSING_COMBOS                  = 0
MISSING_YEARS                   = 0

DECISION_MISMATCHES             = 0
ANCHOR_MISMATCHES               = 0
STAGE_MISMATCHES                = 0
PHYSICAL_FUTURE_ROW_VIOLATIONS  = 0
```

## Scope limitation

This closeout is a **stratified causal-contract audit**, not an exhaustive
physical re-materialization for each of the 323 H4 anchors.

The closure criterion is:

1. every lane-strategy-profile combination actually observed in H4 anchors is
   represented;
2. 2024, 2025 and 2026 are represented;
3. all required stage payloads are exactly equal;
4. physical data has no candle beyond `t`;
5. all H4 market reads are statically verified to require `as_of`;
6. H4 full replay itself already has zero future-cutoff violations across
   23,952 source snapshots.

Therefore H5 passes for the frozen Phase-A contract. This does **not** claim
full-market parity and does not validate strategies/cells absent from H4 Phase-A
evidence.

## Provenance

```text
SOURCE_GIT_SHA =
f6778daea255e5a9533eaf227e9cfe0c973a889a

H5 audit script SHA256 =
8317306af047b2d2e0f3d2d149c51b2de9a4a0781755e594634d67160c404166

H5 closeout script SHA256 =
0043c60a00e0e50a93d5e2ec11a0bbf0ca2554cd1167ce545b0cbfc806fad240

closeout JSON =
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h5_lookahead_audit_v1/H5_PHASE_A_CLOSEOUT.json

closeout JSON SHA256 =
c957ef8afbc48a958f3d8744bc7e790f115a8ed4e9aa79815a20fac75b949d99

closeout receipt =
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h5_lookahead_audit_v1/H5_PHASE_A_CLOSEOUT_RECEIPT.txt

receipt SHA256 =
fe220bb39b1f365a3ceb725804a3b8b5c5465d52fdc89d39ae43b2a0db8c778e
```

The latest official Binance Spot and public-data repositories were rechecked
before H5. The public-data contract still documents microsecond Spot archive
timestamps from 2025-01-01 onward; H5 consumes the normalized H2.3 millisecond
representation already validated in H2.3/H4.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
```

Final process state:

```text
H5_PROCESS_RUNNING=NO
H4_REPLAY_PROCESS_RUNNING=NO
```

## Next phase

H5 is closed.

```text
H6 HISTORICAL A2 = READY_TO_START
```

H6 may now use future candles only after the immutable H4 anchor timestamp to
calculate evaluation evidence such as MFE/MAE, multi-horizon realized move and
time-to-target. Those future values remain evaluation evidence and must never
feed back into H4 decisions.
