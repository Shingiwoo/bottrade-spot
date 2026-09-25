# Spot V4 H2.3 Normalize + Derive V1

Date: 2026-09-25

Status: **PHASE A COMPLETE 10 OF 10 / H2.3 CLOSED / H3 NEXT**

## Purpose

Normalize the frozen H2.2 Phase-A raw Spot 1m archives into one canonical
timestamp representation and deterministically derive the shared candle
timeframes required by historical replay.

Phase-A cohort remains:

1. BTCUSDT
2. ETHUSDT
3. SOLUSDT
4. XRPUSDT
5. BNBUSDT
6. DOGEUSDT
7. PEPEUSDT
8. ADAUSDT
9. TRXUSDT
10. AVAXUSDT

Phase-B expansion to 40 coins is still deferred until Phase-A replay analysis.

## Source semantics

Official Binance public-data documentation states that Spot archive timestamps
from 2025-01-01 onward are microseconds. Stored 2024 archives use milliseconds.

Canonical H2.3 time unit:

~~~text
epoch milliseconds UTC
~~~

Normalization:

~~~text
2024 source milliseconds -> unchanged
2025+ source microseconds -> integer floor divide by 1000
~~~

Raw ZIPs remain immutable. Before normalization each ZIP is checked again
against the stored official .CHECKSUM and ZIP CRC.

## Storage

Normalized 1m:

~~~text
/mnt/bottrade-data/market/binance/spot/normalized/parquet/<SYMBOL>/
  <SYMBOL>-1m-YYYY-MM.parquet
~~~

Derived:

~~~text
/mnt/bottrade-data/market/binance/spot/derived/
  5m/<SYMBOL>/
  15m/<SYMBOL>/
  1h/<SYMBOL>/
  4h/<SYMBOL>/
  1d/<SYMBOL>/
  W1/<SYMBOL>/
~~~

H2.3 operational manifests:

~~~text
/mnt/bottrade-data/market/binance/spot/manifests/h2_3_normalize_derive_v1/
~~~

## Aggregation contract

All derived candles come only from normalized 1m.

~~~text
open  = first open
high  = max high
low   = min low
close = last close

volume                 = sum
quote asset volume     = sum
trade count            = sum
taker-buy base volume  = sum
taker-buy quote volume = sum
~~~

Intervals:

~~~text
5m  = 5 source bars
15m = 15
1h  = 60
4h  = 240
1d  = 1440
W1  = 10080
~~~

W1 anchor is Monday 00:00 UTC.

A derived bucket is written only if its source bars are complete, contiguous,
and start/end exactly on the expected bucket boundaries. Partial buckets are
dropped and counted in the manifest; missing source bars are never synthesized.

## Parquet runtime isolation

System Python remains unchanged.

H2.3 uses an isolated environment:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/h2_3_pyarrow_env_v1
~~~

Pinned packages:

~~~text
numpy==2.5.3
pyarrow==25.0.1
~~~

This prevents the historical data builder from mutating the dependencies used
by BS, BE, A2, Signal Dev, or the Web UI.

## Workload protection

The H2.3 runner is intended to execute with nice/ionice and has built-in
fail-closed guards:

~~~text
minimum filesystem free = 120 GiB
Spot subtree budget = 60 GiB
max load1 = 1.5
minimum MemAvailable = 3 GiB
single-process flock = yes
~~~

It also skips a run when any of these critical services is active:

~~~text
spot-v4-a2-incremental-refresh-v1.service
spot-v4-unified-bs-v1.service
spot-v4-canonical-signal-dev-paper-v1.service
~~~

The 60 GiB H2.3 budget is evaluated on the Spot subtree because H1 intentionally
grants the sentinelx producer traverse-only access at the shared root. The
120 GiB filesystem free-space guard still protects the entire filesystem.

## Unit tests

Dependency-free pure-function tests:

~~~text
7 / 7 PASS
~~~

Covered:

- millisecond timestamp normalization;
- microsecond timestamp normalization;
- 2025 close-time floor semantics;
- fixed interval bucket alignment;
- W1 Monday UTC alignment;
- exact OHLCV aggregation;
- partial-bucket drop policy;
- critical workload contract.

## BTCUSDT production pilot

Implementation source SHA:

~~~text
9803ad1c9023a572976586c3a2760ac49c6775bd
~~~

Pilot range:

~~~text
2024-01-01 through 2026-09-24
~~~

Acceptance:

~~~text
normalized 1m rows = 1,437,120
missing 1m bars = 0

5m  = 287,424 complete
15m = 95,808 complete
1h  = 23,952 complete
4h  = 5,988 complete
1d  = 998 complete
W1  = 142 complete

W1 partial buckets skipped = 1
all other incomplete buckets = 0
~~~

Timestamp evidence:

~~~text
2024 milliseconds rows = 527,040
2025+ microseconds rows = 910,080

first open = 1704067200000
last open  = 1790294340000
~~~

The January 2025 normalized Parquet partition was read back and verified:

~~~text
first open_time_ms  = 1735689600000
first close_time_ms = 1735689659999
rows                = 44,640
~~~

Output partition counts:

~~~text
normalized 1m = 33 files
5m            = 33
15m           = 33
1h            = 33
4h            = 33
1d            = 33
W1            = 33
~~~

Approximate BTC storage:

~~~text
normalized = 100 MiB
5m         = 19 MiB
15m        = 6.5 MiB
1h         = 1.8 MiB
4h         = 660 KiB
1d         = 268 KiB
W1         = 268 KiB
~~~

Free filesystem space after pilot remained approximately 193 GiB.

## Safety

~~~text
DECISION_AUTHORITY = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
AUTOMATIC_PROMOTION = NO
~~~

H2.3 is historical research infrastructure only.

## Current boundary

~~~text
BTCUSDT = H2.3 PILOT PASS
other 9 Phase-A coins = NOT YET PROCESSED
H3 = NOT STARTED
~~~

The next H2.3 session should process a small additional batch only after this
pilot is merged/deployed and runtime parity is verified.


## Exact-SHA runtime deployment closeout — 2026-09-25

Merged/deployed SHA:

~~~text
635958a4983d375c2ed25e5b0b49881e962fc0cb
~~~

Runtime hash parity passed for the H2.3 normalizer, isolated environment installer, shared market-data contract, and shared storage bootstrap.

Runtime data environment:

~~~text
NumPy = 2.5.3
PyArrow = 25.0.1
~~~

Runtime dry-run PASS selected ETHUSDT as the next candidate but did not process it. Observed guard state:

~~~text
Spot dataset bytes = 721,059,178
filesystem free bytes = 207,229,497,344
load1 = 0.6187
MemAvailable = 10,610,597,888
guard reasons = []
critical services active = []
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/h2_3_normalize_derive_v1/deployment_receipt.txt
~~~

Final checkpoint for this session:

~~~text
H2.3 processed = BTCUSDT only
H2.3 remaining Phase-A coins = 9
H3 = NOT STARTED
~~~


## Phase-A ETH + SOL closeout — 2026-09-25

ETHUSDT and SOLUSDT were processed sequentially with the production H2.3 runtime and the same resource/critical-workload guards used for BTC.

### ETHUSDT

~~~text
normalized 1m rows = 1,437,120
missing 1m bars = 0
5m = 287,424
15m = 95,808
1h = 23,952
4h = 5,988
1d = 998
W1 = 142 complete
W1 partial skipped = 1
~~~

ETH January-2025 Parquet readback passed with 44,640 rows and canonical first open/close times `1735689600000 / 1735689659999`.

### SOLUSDT

~~~text
normalized 1m rows = 1,437,120
missing 1m bars = 0
5m = 287,424
15m = 95,808
1h = 23,952
4h = 5,988
1d = 998
W1 = 142 complete
W1 partial skipped = 1
~~~

During the first SOL audit, candle counts were correct but `timestamp_unit_row_counts` was `0/0` because all 33 normalized monthly partitions were reused. This exposed a provenance-only bug in the reuse path.

The fix was merged and deployed at:

~~~text
a54fea510f5897254459ddf33967a3823b6eb67c
~~~

After rerunning SOL through the reuse path:

~~~text
reused normalized partitions = 33 / 33
2024 milliseconds rows = 527,040
2025+ microseconds rows = 910,080
first open = 1704067200000
last open = 1790294340000
SOL_REUSE_PROVENANCE_ACCEPTANCE = PASS
~~~

The fix also forces canonical first/last times to be read from persisted normalized Parquet so fresh, reused, and mixed paths have identical provenance.

### Current Phase-A progress

~~~text
BTCUSDT = PASS
ETHUSDT = PASS
SOLUSDT = PASS

processed = 3 / 10
remaining = 7
next candidates = XRPUSDT, BNBUSDT
H3 = NOT STARTED
~~~

Runtime health after closeout:

~~~text
H2.3 process count = 0
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
free disk ~= 192.6 GiB
Spot dataset bytes = 951,293,141
~~~


## Phase-A XRP + BNB closeout — 2026-09-25

XRPUSDT and BNBUSDT were processed sequentially under the same H2.3 resource and critical-workload guards.

Both produced the full expected calendar coverage:

~~~text
normalized 1m rows = 1,437,120
missing 1m bars = 0
5m = 287,424
15m = 95,808
1h = 23,952
4h = 5,988
1d = 998
W1 = 142 complete
W1 partial skipped = 1
~~~

Both manifests recorded the canonical source timestamp provenance:

~~~text
2024 milliseconds rows = 527,040
2025+ microseconds rows = 910,080
first open = 1704067200000
last open = 1790294340000
~~~

January-2025 Parquet readback passed for both symbols with 44,640 rows and canonical first open/close times `1735689600000 / 1735689659999`.

Current Phase-A progress:

~~~text
BTCUSDT = PASS
ETHUSDT = PASS
SOLUSDT = PASS
XRPUSDT = PASS
BNBUSDT = PASS

processed = 5 / 10
remaining = 5
next candidates = DOGEUSDT, PEPEUSDT
H3 = NOT STARTED
~~~

Runtime health after closeout:

~~~text
H2.3 process count = 0
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
free disk ~= 192.41 GiB
Spot dataset bytes = 1,153,162,108
~~~


## Phase-A DOGE + PEPE closeout — 2026-09-25

DOGEUSDT and PEPEUSDT were processed sequentially under the deployed H2.3 guards.

Both produced:

~~~text
normalized 1m rows = 1,437,120
missing 1m bars = 0
5m = 287,424
15m = 95,808
1h = 23,952
4h = 5,988
1d = 998
W1 = 142 complete
W1 partial skipped = 1
2024 milliseconds rows = 527,040
2025+ microseconds rows = 910,080
~~~

January-2025 Parquet boundary readback passed for both symbols.

Current progress:

~~~text
processed = 7 / 10
remaining = ADAUSDT, TRXUSDT, AVAXUSDT
next candidates = ADAUSDT, TRXUSDT
H3 = NOT STARTED
~~~

Post-run health remained clean: H2.3 process count 0, A2/Unified BS/Signal Dev timers active, F4 Web active, free disk about 190.92 GiB, Spot dataset about 1.355 GB.


## Phase-A final closeout 10/10 — 2026-09-26

The final bounded batch processed ADAUSDT, TRXUSDT, and AVAXUSDT sequentially under the production H2.3 guards. Each symbol passed normalization, derived aggregation, timestamp provenance, and January-2025 Parquet boundary validation.

Final Phase-A cohort:

~~~text
BTCUSDT  PASS
ETHUSDT  PASS
SOLUSDT  PASS
XRPUSDT  PASS
BNBUSDT  PASS
DOGEUSDT PASS
PEPEUSDT PASS
ADAUSDT  PASS
TRXUSDT  PASS
AVAXUSDT PASS
~~~

Cohort-wide acceptance:

~~~text
symbol count = 10
normalized 1m rows = 14,371,200
5m rows = 2,874,240
15m rows = 958,080
1h rows = 239,520
4h rows = 59,880
1d rows = 9,980
W1 complete rows = 1,420
missing 1m bars = 0
normalized monthly partitions per symbol = 33
~~~

All 10 manifests use canonical epoch-milliseconds UTC and preserve the source-unit boundary:

~~~text
2024 source = milliseconds
2025+ source = microseconds normalized by floor-divide 1000
~~~

The previously fixed reused-partition provenance path remains PASS. Partial W1 buckets remain dropped-and-counted; no synthetic candles are introduced.

Final runtime health after H2.3 completion:

~~~text
H2.3 process count = 0
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
free disk ~= 187.02 GiB
Spot dataset bytes = 1,641,436,337
~~~

Final receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/h2_3_normalize_derive_v1/deployment_receipt.txt
FINAL_STATUS=PASS_H2_3_PHASE_A_COMPLETE_10_OF_10
~~~

H2.3 Phase A is closed. H3 Historical Universe Reconstruction is the next research stage. Phase-B expansion to 40 coins remains deferred until Phase-A replay analysis is reviewed.
