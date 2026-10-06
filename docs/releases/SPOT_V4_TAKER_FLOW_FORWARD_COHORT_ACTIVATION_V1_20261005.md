# Spot V4 — Taker Flow Forward Cohort Activation V1

Status: **RUNTIME ACTIVE / WAIT_FORWARD_SAMPLE / RESEARCH ONLY**

Date: **2026-10-05**

## 1. Purpose

Activate the already validated Spot taker-flow research chain in the live Spot
runtime without changing canonical BS trading authority.

Activated chain:

```text
Canonical READY
    ↓
Causal Feature Snapshot V1.1
    ↓
BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
    ↓
SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1
    ↓
forward research evidence only
```

No scheduler, service, canonical decision rule, PAPER behavior, Telegram
behavior, BE behavior, or live-order behavior is added by this activation.

## 2. Exact Git deployment

```text
DEPLOY_SHA
= f756c15818df9d7a3aa53eea55951fd52dd7edf0

worktree
= /mnt/spot/ext/worktrees/taker-flow-activation-f756c158

backup
= /mnt/spot/ext/backups/taker-flow-forward-activation-20261005T131558Z
```

Runtime root:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

Deployed files:

```text
screener_v33/spot_v4/binance_spot_taker_flow_evidence_v1.py
screener_v33/spot_v4/causal_feature_snapshot_v1.py
screener_v33/spot_v4/taker_flow_forward_evaluator_v1.py
scripts/spot_v4_causal_feature_snapshot_v1.py
scripts/spot_v4_taker_flow_forward_evaluator_v1.py
```

Hash parity:

```text
5 / 5 PASS
```

Runtime `py_compile`:

```text
PASS
```

The VPS system Python does not currently have `pytest`, so runtime pytest was
not used as the acceptance source. The same exact Git source had already passed
the repository targeted regression before deployment.

## 3. Activation watermark

The forward watermark was frozen **before** the first bounded causal run:

```text
activation_at
= 2026-10-05T13:16:30.476482790Z
```

Runtime activation state:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_taker_flow_forward_cohort_v1/
```

Files:

```text
activation.json
activation_at.txt
activation.receipt.json
first_causal.stdout
first_evaluator.stdout
causal/
evaluator/
```

Activation receipt:

```text
path
= /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_taker_flow_forward_cohort_v1/activation.receipt.json

sha256
= d216f4ec1e97f47aa496ab71c238df151d78fb8fc955fcd89fe54ad25edb28e6
```

## 4. First bounded Causal Snapshot V1.1 run

The first runtime smoke was deliberately limited to one latest eligible anchor:

```text
max_signals = 1
new scheduler = NO
```

Result:

```text
model                = SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1
schema_version       = 1.1.0
source_git_sha       = f756c15818df9d7a3aa53eea55951fd52dd7edf0

source_signal_count  = 2230
eligible_anchor_count = 2076
processed_anchor_count = 1
snapshot_row_count   = 1
unique_symbol_count  = 1
lane                 = FAST
errors               = {}
```

Safety:

```text
future_data_read = false
outcome_source_read = false
decision_authority = NONE
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false
```

## 5. Taker-flow field acceptance

First V1.1 snapshot:

```text
signal_id = BSP-9d91046af118731afd126396
symbol    = CGPTUSDT

decision_at
= 2026-10-05T13:13:55.413894Z

activation_at
= 2026-10-05T13:16:30.476482790Z

pre_activation = true
```

Flow contract:

```text
model  = BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
schema = 1.0.0
state  = MIXED_UNCALIBRATED

5m imbalance  = +0.97766175
15m imbalance = -0.42944057
30m imbalance = -0.14589564
1h imbalance  = +0.04850404
```

The mixed sign pattern is retained as evidence. It is not converted into a BUY
or SELL rule.

Flow safety:

```text
decision_authority = NONE
future_data_read = false
new_market_request = false
```

## 6. First evaluator cycle

Inputs observed:

```text
causal snapshots = 1
A2 outcome rows  = 2023
R4 outcome rows  = 29
```

Result:

```text
status = KEEP_COLLECTING_FORWARD_EVIDENCE
joined_row_count = 0

exclusions:
PRE_ACTIVATION = 1
```

This is the expected first-cycle result.

The smoke snapshot decision existed before the activation watermark, therefore
it was correctly excluded from the forward cohort.

This proves:

```text
historical-backfill-as-forward guard = PASS
```

The evaluator did not reuse the pre-activation row merely because A2/R4 future
outcome data existed.

## 7. Review state

```text
TURNING_BUY_AGGRESSION 6H mature-complete rows = 0
NON_TURNING_BUY_CONTROL 6H mature-complete rows = 0

declared review gate
= 30 exact mature-complete 6H rows per arm

review gate met = false
promotion authorized = false
```

No inference about flow edge is permitted from this zero-row forward cohort.

## 8. Scheduler and service safety

No new taker-flow scheduler or systemd unit was created.

Filesystem scan:

```text
TAKER_FLOW_SCHEDULER_MATCHES=[]
```

Existing core timers remained active and enabled:

```text
spot-v4-unified-bs-v1.timer
= active / enabled

spot-v4-canonical-signal-dev-paper-v1.timer
= active / enabled

spot-v4-custom-signal-v1.timer
= active / enabled
```

No core service restart was performed.

## 9. Authority boundary

```text
research_only = true

decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
same_cohort_threshold_tuning = false

new scheduler = false

Discovery mutation = NO
Opportunity mutation = NO
Lane mutation = NO
Strategy mutation = NO
Profile mutation = NO
Entry mutation = NO
Qualification mutation = NO
Target/Exit mutation = NO

READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO
```

## 10. Operational next step

Do not change flow thresholds or trading rules.

The next bounded research action is:

```text
wait for genuinely post-watermark Canonical READY observations
        ↓
rerun Causal Snapshot V1.1 bounded collection
        ↓
rerun Taker Flow Forward Evaluator V1
        ↓
confirm joined_row_count > 0
        ↓
continue collection toward
30 mature-complete 6H rows per primary arm
```

The first genuinely post-watermark row, not this smoke row, is the next evidence
milestone.

No promotion review is allowed before the declared review gate.


## 11. First genuine post-watermark exact join — 2026-10-05

Two Canonical READY decisions appeared after the frozen watermark:

```text
decision_at = 2026-10-05T13:20:46.529539Z

ESPUSDT
BSP-050ca15df93f42c485c1ebb5

RSRUSDT
BSP-632f75a117c022bb513e351c
```

Causal Snapshot V1.1:

```text
processed = 2
errors = 0
schema = 1.1.0
future_data_read = false
```

Observed flow states:

```text
ESPUSDT = MIXED_UNCALIBRATED
RSRUSDT = BUY_AGGRESSION
```

Initial evaluator attempt correctly exposed a stale A2 dependency:

```text
A2_EXACT_OUTCOME_MISSING = 2
joined = 0
```

After the bounded A2 new-anchor fast-path appended the missing exact outcome
identities:

```text
A2 rows = 2080
A2_EXACT_OUTCOME_MISSING = 0
joined_row_count = 2
exclusions = {}
```

Both rows remain immature/partial. They are evidence registration only, not an
edge conclusion.

```text
6H review gate:
TURNING_BUY_AGGRESSION = 0 / 30 mature-complete
NON_TURNING_BUY_CONTROL = 0 / 30 mature-complete

promotion_authorized = false
```

Receipt SHA256:
`19687e500982c0e13f79a9a631ca1210de3b6c766e5cb191af919d51432b434c`.


## 12. Collection-gap finding — 2026-10-07

Runtime audit found:

```text
Canonical READY post-watermark = 208
Causal Snapshot V1.1 rows = 2
Forward evaluator joined rows = 2
```

The forward cohort had not been continuously collected. The existing causal
runner was a bounded rebuild/overwrite tool rather than an incremental
collector.

This invalidates any interpretation that the 2-row cohort represented all
post-watermark READY observations.

Repair:
`SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_COLLECTOR_V1@1.0.0`.

Detailed record:
`docs/releases/SPOT_V4_TAKER_FLOW_INCREMENTAL_COLLECTOR_V1_20261007.md`.
