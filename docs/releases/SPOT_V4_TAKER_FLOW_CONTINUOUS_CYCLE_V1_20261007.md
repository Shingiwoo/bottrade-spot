# Spot V4 — Taker Flow Continuous Cycle V1

Status: **RUNTIME ACTIVE / NATURAL TIMER PASS / KEEP_COLLECTING**

Date: **2026-10-07**

## 1. Trigger

The 2026-10-07 collection-gap audit found that the taker-flow causal runner had
not been executing continuously after activation.

After the incremental collector repair and bounded backfill, runtime reached:

```text
Causal Snapshot V1.1 rows = 211
remaining missing = 0
errors = 0
```

Final evaluator result:

```text
joined exact rows = 211
exclusions = {}

6H mature overall = 181

TURNING_BUY_AGGRESSION:
rows = 6
6H mature-complete = 5

NON_TURNING_BUY_CONTROL:
6H mature-complete = 176
```

The evidence is now large enough overall, but the primary treatment state is
still rare and remains below its declared review gate.

## 2. Current evidence — no promotion

At the final 211-row checkpoint:

```text
flow states:
BUY_AGGRESSION          = 79
MIXED_UNCALIBRATED      = 84
SELL_AGGRESSION         = 26
TURNING_BUY_AGGRESSION  = 6
TURNING_SELL_AGGRESSION = 16
```

6H mature comparison:

```text
TURNING_BUY_AGGRESSION
n = 5
median MFE = 3.79146919%
median MAE = -2.01421801%
+4% hit = 40.0%
+8% hit = 20.0%
+10% hit = 20.0%

NON_TURNING_BUY_CONTROL
n = 176
median MFE = 2.56367028%
median MAE = -1.66429830%
+4% hit = 26.136364%
+8% hit = 9.090909%
+10% hit = 6.25%
```

These treatment numbers are **descriptive only** because:

```text
TURNING_BUY mature 6H = 5 / 30 required
```

No threshold tuning or canonical promotion is authorized.

## 3. Continuous cycle

New owner:

```text
SPOT_V4_TAKER_FLOW_FORWARD_CYCLE_V1@1.0.0
```

One systemd timer runs the bounded research chain:

```text
Canonical READY
↓
incremental Causal Snapshot V1.1
↓
Taker Flow Forward Evaluator V1
```

A2 is deliberately **not** executed by this cycle.

Existing owner remains:

```text
spot-v4-a2-incremental-refresh-v1.timer
```

Therefore:

```text
A2 market-outcome owner = unchanged
duplicate A2 scheduler = NO
```

## 4. Schedule and bounds

Timer:

```text
spot-v4-taker-flow-forward-cycle-v1.timer
every 5 minutes
RandomizedDelaySec = 10
```

Collector bound per cycle:

```text
--incremental
--selection-order oldest
--max-signals 20
--runtime-max-sec 180
--sleep 0.05
--request-timeout 8
```

Systemd bounds:

```text
Nice = 10
IOSchedulingClass = idle
CPUQuota = 20%
MemoryMax = 256M
TimeoutStartSec = 240
```

A nonblocking cycle lock prevents overlapping executions.

## 5. Outcome-lag behavior

The cycle reads the existing A2 dataset after causal collection.

If a new causal row does not yet have an exact A2 outcome:

```text
A2_EXACT_OUTCOME_MISSING
```

is retained as an evaluator exclusion.

The row is not fabricated, dropped, or replaced.

After the existing hourly A2 owner ingests the identity, a later 5-minute cycle
joins it automatically.

This keeps ownership separated:

```text
continuous flow evidence collection = this cycle
market-path outcome ingestion = existing A2 scheduler
```

## 6. Safety boundary

```text
research_only = true
decision_authority = NONE
execution_effect = NONE
automatic promotion = NO

new market endpoint = NO
A2 owner changed = NO

Discovery mutation = NO
Lane mutation = NO
Strategy/Profile mutation = NO
Entry mutation = NO
Qualification mutation = NO
Target/Exit mutation = NO

READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO
```

## 7. Source validation

Exact branch:

```text
b8188abbc729416dfe454dab2f98259ff27546d4
```

Validation:

```text
py_compile = PASS
cycle contract tests = 2 / 2 PASS
systemd-analyze verify = PASS
```

Repository targeted taker-flow CI must also pass before merge.

## 8. Runtime acceptance plan

After merge:

```text
deploy exact merged SHA:
  forward cycle runner
  service
  timer

write:
  cycle.env with exact deploy SHA

systemctl daemon-reload
enable --now timer

run one service cycle manually
verify:
  service exit = 0/SUCCESS
  causal remaining missing = 0 or bounded new count
  evaluator joined rows retained
  no authority mutation
  timer active/enabled

then verify one natural timer cycle
```

Runtime documentation must record the exact receipt and natural-cycle result.


## 9. Manual runtime acceptance

Exact merged source:

```text
aac790f7af4f5c4e38436ab9dca62410ee7b2ff7
```

The cycle was executed directly from the exact merged worktree because
SentinelX does not have permission to install the new systemd unit under
`/etc/systemd/system`.

First manual cycle:

```text
duration = 14 sec
new causal snapshots = 3
causal rows = 214
remaining missing = 0

evaluator joined = 213
A2_EXACT_OUTCOME_MISSING = 1
```

After the existing A2 `NEW_ANCHORS_ONLY` fast-path ingested the one missing
exact outcome, a second manual cycle returned:

```text
status = PASS
causal rows = 214
new causal snapshots = 0
remaining missing = 0

evaluator joined = 214 / 214
exclusions = {}
```

Final observed flow states:

```text
BUY_AGGRESSION          = 81
MIXED_UNCALIBRATED      = 85
SELL_AGGRESSION         = 26
TURNING_BUY_AGGRESSION  = 6
TURNING_SELL_AGGRESSION = 16
```

Primary review gate remains:

```text
TURNING_BUY 6H mature = 5 / 30
CONTROL 6H mature = 176
promotion authorized = false
```

Manual runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_taker_flow_forward_cohort_v1/cycle/
manual_runtime_acceptance.receipt.json

sha256 =
e35f10dbd168b776ae2dc2ca018c108530551634a42d7ced298e70d22e67c5fd
```

## 10. Root activation pending

Source unit/timer validation passed:

```text
py_compile = PASS
cycle tests = 2 / 2 PASS
systemd-analyze verify = PASS
targeted GitHub CI = PASS
Canonical Governance = PASS
Documentation Sync = PASS
```

SentinelX privileged execution was denied by the host sudo policy, so the
service/timer have **not** been installed or enabled yet.

This is the only remaining operational step for the continuous cycle.

Until root activation is performed:

```text
historical gap = CLOSED
manual runtime logic = PASS
continuous automatic collection = NOT ACTIVE
```


## 11. Root activation and natural timer closeout

Operator root activation completed successfully on 2026-10-07.

Installed exact source:

```text
DEPLOY_SHA = aac790f7af4f5c4e38436ab9dca62410ee7b2ff7

cycle script parity = PASS
service unit parity = PASS
timer unit parity = PASS
```

Systemd state after activation:

```text
timer active = YES
timer enabled = YES
service type = oneshot
service result = success
service exit = 0
```

The first natural timer cycle ran at:

```text
started_at  = 2026-10-06T22:15:22.237432Z
finished_at = 2026-10-06T22:15:29.242033Z

status = PASS
causal rows = 215
new snapshots = 0
remaining missing = 0
joined = 214
A2_EXACT_OUTCOME_MISSING = 1
```

That one exclusion was the expected asynchronous lag between the 5-minute
flow cycle and the separately-owned hourly A2 outcome scheduler.

A bounded existing A2 `NEW_ANCHORS_ONLY` refresh ingested the missing exact
outcome without changing A2 ownership.

The next **natural** flow timer cycle then produced the clean end-to-end
acceptance:

```text
started_at  = 2026-10-06T22:20:21.809284Z
finished_at = 2026-10-06T22:20:28.792440Z

status = PASS

causal rows = 215
new snapshots = 0
remaining missing = 0
errors = {}

evaluator joined = 215 / 215
exclusions = {}

timer active = YES
timer enabled = YES
service result = success
service exit = 0
```

Final flow-state counts at this acceptance:

```text
BUY_AGGRESSION          = 81
MIXED_UNCALIBRATED      = 86
SELL_AGGRESSION         = 26
TURNING_BUY_AGGRESSION  = 6
TURNING_SELL_AGGRESSION = 16
```

The frozen review gate remains intentionally unmet:

```text
TURNING_BUY 6H mature = 5 / 30
CONTROL 6H mature = 176

promotion authorized = false
```

Natural runtime acceptance receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_taker_flow_forward_cohort_v1/cycle/
natural_runtime_acceptance.receipt.json

sha256 =
b3470c96764d1176c42786919d6fcb0cdfc1e9595ba66c18b936ebbdaaff16be
```

The collection-gap repair and continuous-cycle activation are now
operationally closed.

No canonical trading authority changed.
