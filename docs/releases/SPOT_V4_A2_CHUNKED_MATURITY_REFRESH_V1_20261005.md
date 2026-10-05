# Spot V4 — A2 Chunked Maturity Refresh V1

Status: **RUNTIME VALIDATED / NATURAL TIMER PASS**

Date: **2026-10-05**

## 1. Trigger

The active A2 hourly refresher still used the original all-non-final behavior.

At current scale the runtime had:

```text
A2 rows = 2080
existing non-final rows ~= 1567
7d-final rows = 456
```

The regular service had already exceeded the internal:

```text
runtime guard = 840 sec
```

and failed stale-safe.

The bounded `NEW_ANCHORS_ONLY` repair solved exact new-identity admission, but
it deliberately did not mature old non-final rows.

## 2. Design

Refresh schema:

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_INCREMENTAL_REFRESH_V1
1.1.0 -> 1.2.0
```

A2 outcome dataset schema remains:

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1
1.0.0 -> 1.0.0
```

Default regular mode becomes:

```text
CHUNKED_NONFINAL
```

Each cycle:

```text
all new Canonical READY anchors
+
up to 300 existing non-final A2 rows
+
all non-selected existing rows preserved unchanged
+
all final-7d rows preserved unchanged
```

The outcome formula, horizons, thresholds, Binance source and identity contract
are unchanged.

## 3. Persistent cursor

Cursor file:

```text
incremental_refresh_cursor.json
```

Contract:

```text
model = SPOT_V4_A2_INCREMENTAL_REFRESH_CURSOR_V1
schema = 1.0.0
after_key = [ready_at, signal_id]
```

Existing non-final candidates are ordered by:

```text
ready_at
signal_id
```

The next scheduled cycle starts after the previous successful cursor and wraps
to the beginning when required.

The cursor is written only after the new A2 dataset, summary and manifest have
been published successfully.

Therefore:

```text
network/data failure
-> published A2 unchanged
-> cursor unchanged
```

A crash after dataset publication but before cursor publication can only cause a
later chunk to repeat; it cannot skip evidence.

## 4. New-anchor priority

New READY identities are **not counted against the 300 existing-row chunk**.

Every regular cycle selects:

```text
ALL_NEW_ANCHORS
+
EXISTING_NONFINAL_CHUNK
```

This preserves fast exact-outcome availability for new research observations.

## 5. Modes

Default:

```text
--max-existing-refresh-rows 300
=> CHUNKED_NONFINAL
```

For forensic/manual full refresh:

```text
--max-existing-refresh-rows 0
=> FULL_NONFINAL
```

Existing manual research fast-path remains:

```text
--new-anchors-only
=> NEW_ANCHORS_ONLY
```

The hourly systemd unit does not need a cadence or timeout change because the
new safe chunk is the source default.

## 6. Resource rationale

Observed runtime evidence before this repair:

```text
57 new anchors only
= 17 sec

~1567 existing non-final full refresh
= exceeded 840 sec guard
```

A 300-row existing chunk is intentionally conservative and leaves substantial
headroom under the current:

```text
internal RuntimeMax = 840 sec
systemd TimeoutStartSec = 900 sec
CPUQuota = 20%
MemoryMax = 256M
minimum free disk = 120 GiB
```

The final chunk size is an operational bound, not a trading parameter.

## 7. Binance source contract

No Binance endpoint or outcome semantics change.

A2 continues to use Binance Spot public 1m klines through the existing bounded
start/end pagination and local tail cache.

The 2026-10-05 Binance Spot API documentation was rechecked before this repair.
The repair reduces request/work scope per cycle; it does not increase endpoint
fan-out or introduce a second data owner.

## 8. Deterministic validation

Exact branch:

```text
e6e8473171a2a4a405bd6552d17e501e835f86bd
```

Validation:

```text
py_compile = PASS
A2/F3 tests = 8 / 8 PASS
refresh schema = 1.2.0
default existing chunk = 300
```

New coverage includes:

```text
persistent cursor rotates to different existing rows
non-selected existing rows are preserved
new anchors are always included
chunk failure preserves dataset
chunk failure preserves cursor
NEW_ANCHORS_ONLY remains compatible
identity drift still fails closed
```

## 9. Authority

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = NO

A2 outcome semantics change = NO
Canonical READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO
new scheduler = NO
timer cadence change = NO
```

## 10. Runtime acceptance plan

After merge:

```text
exact-SHA deploy refresher
update F3_DEPLOY_SHA provenance env
backup A2 dataset + cursor
run one manual default CHUNKED_NONFINAL cycle
verify:
  status PASS
  selected existing <= 300
  new anchors all included
  fetch errors 0
  identity drift 0
  cursor created/advanced
  duration << 840 sec
  dataset denominator preserved
verify timer remains active/enabled
```

The next natural timer cycle should then use the same chunked default.


## 11. Runtime manual-chunk acceptance — 2026-10-05

Exact Git deployment:

```text
DEPLOY_SHA = c9fa4b224c8fd52da2a0dcc645d54afa3710afd9
runtime source parity = PASS
runtime py_compile = PASS

runtime refresher schema = 1.2.0
default existing chunk = 300
```

Provenance env was updated to the exact deploy SHA:

```text
F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9
```

Backup:

```text
/mnt/spot/ext/backups/a2-chunked-maturity-20261005T140208Z
```

Manual default `CHUNKED_NONFINAL` cycle:

```text
duration = 85 sec
status = PASS

previous dataset rows = 2080
new anchor rows = 4
existing non-final candidates = 1624

selected existing rows = 300
selected total rows = 304

preserved non-selected existing non-final rows = 1324
preserved final-7d rows = 456

post dataset rows = 2084
fetch errors = 0
identity drift = 0
```

This is comfortably below:

```text
internal runtime guard = 840 sec
systemd timeout = 900 sec
```

Persistent cursor published successfully:

```text
model = SPOT_V4_A2_INCREMENTAL_REFRESH_CURSOR_V1
schema = 1.0.0
candidate_rows = 1624
selected_existing_rows = 300
wrapped = false
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_multi_horizon_outcome_dataset_v1/
a2_chunked_maturity_refresh_v1.deploy.receipt.json

sha256 =
5b87e883b2d7c0d957d3c700626cd99bc56a313f42ab9f5b759211d7f2e59000
```

Scheduler unit and timer cadence were not changed.

Natural timer validation on refresher 1.2.0 remains the next acceptance step and
must not be claimed before the timer actually runs.


## 12. Natural timer acceptance — 2026-10-05

The active hourly timer executed refresher 1.2.0 naturally with no manual
service invocation.

```text
service exit = 0 / SUCCESS
refresh mode = CHUNKED_NONFINAL
schema = 1.2.0

started_at  = 2026-10-05T15:18:51.091249Z
finished_at = 2026-10-05T15:22:57.694981Z
duration    = 246.603732 sec
```

Workset:

```text
previous dataset rows = 2085
new anchors = 12

existing non-final candidates = 1587
selected existing = 300
selected total = 312

preserved non-selected existing non-final = 1287
preserved final-7d = 498

post dataset rows = 2097
fetch errors = 0
identity drift = 0
```

Runtime bound:

```text
duration = 246.6 sec
internal guard = 840 sec
systemd timeout = 900 sec

under guard = PASS
```

Cursor advanced naturally:

```text
before:
2026-10-01T02:10:51.131753Z
BSP-71299dd03d79df6a5be3800c

after:
2026-10-02T14:21:03.206565Z
BSP-710a4690b9c02735612b512b
```

The runtime environment continued to report:

```text
F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9
```

Timer remained active/enabled and its cadence was unchanged.

Natural acceptance receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_multi_horizon_outcome_dataset_v1/
a2_chunked_maturity_refresh_v1.natural_acceptance.receipt.json

sha256 =
bf9409e90aeaf41d354fea500ab60ada04264d7dbd3bb61422efc759b7679fd6
```

This closes the A2 chunked maturity scaling tranche.

No canonical trading authority changed.
