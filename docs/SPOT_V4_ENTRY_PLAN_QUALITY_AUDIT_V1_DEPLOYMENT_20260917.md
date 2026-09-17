# Spot V4 Entry Plan Quality Audit V1 — Deployment 2026-09-17

## Final status

```text
FINAL_RUNTIME_STATUS=DEPLOYED_AUTONOMOUS_PASS_FORWARD_SAMPLE_1_FAIL_CLOSED
SOURCE_PR=111
SOURCE_MERGE_SHA=67282fcb260c67412c0fbd6dc94421a174910b71
```

This deployment adds a research-only entry-plan quality measurement plane after the existing P3/P4 chain. It does not replace Planner V1/V1.1/V1.2, create a new entry authority, or alter READY/BE behavior.

## Exact source/runtime parity

```text
observer.py
SHA256=9357daae1b5cab6d322d4a5c20aa210723a05d8dfe085f78b722c3dbec6bbd10

run_v1_6.sh
SHA256=b2001e28133b6689b60c8068f35b31dde60e0469a27d416e7814265ff69ac6cd
```

Pinned planner hashes remained unchanged:

```text
Planner V1  =13a3b6d857a6833d76980c5720656d7bd98c97464aedb4c5c17f70806a4b8643
Planner V1.1=7d7c59b4fc83fe22a035a7c8853585fc09ceec65ada9fce0ae3ab80354e84c99
```

## Watermark

```text
FORWARD_NOT_BEFORE=2026-09-17T03:29:12Z
WATERMARK_MODE=0444
```

Rows with `signal_decision_at` before this timestamp are reference-only and cannot enter the official Entry Plan Quality forward cohort.

## Controlled deployment

Backup directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_plan_quality_audit_v1_deploy/backups/20260917T032911Z
```

Controlled V1.6 cycle result:

```text
CONTROLLED_CYCLE=PASS
AUDITED_ROUTE_COUNT=2
FORWARD_ROUTE_COUNT=0
PRE_CUTOVER_REFERENCE_COUNT=2
ENTRY_ARCHETYPE=BREAKOUT_RETEST_CONFIRMATION
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
```

`AUDIOUSDT` and `SYNUSDT` were retained strictly as pre-cutover reference rows.

## Cron cutover

The first cron-edit attempt aborted on a `sed` delimiter parsing error before any cron mutation. The cron still contained exactly one V1.5 tagged line afterward.

The successful cutover used an exact Python line replacement:

```text
SPOT_V4_P3_P4_SHADOW_INTAKE_V1
V1.5 count: 1 -> 0
V1.6 count: 0 -> 1
CUTOVER=2026-09-17T03:29:59Z
```

No process was killed and no service/VPS restart occurred.

## Autonomous acceptance

Latest accepted autonomous observer cycle:

```text
AUTONOMOUS_V16_OBSERVED_AT=2026-09-17T04:51:47.802532Z
AUTONOMOUS_INTEGRITY=PASS
AUDITED_ROUTE_COUNT=3
FORWARD_ROUTE_COUNT=1
FORWARD_SEQUENCE_COMPLETE_COUNT=1
FORWARD_UNIQUE_SYMBOL_COUNT=1
FORWARD_SYMBOLS=OPGUSDT
```

The first official forward sample:

```text
symbol=OPGUSDT
matrix_cell=MEDIUM_MOMENTUM
baseline_entry_type=PENDING_RETEST
sequence_state=BOS_RETEST_5M_CONFIRMATION
entry_archetype_evidence=BREAKOUT_RETEST_CONFIRMATION
confirmed_5m_hl_after_bos=true
same_generation_action=BLOCK_CURRENT_GENERATION
blocker=TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
proposed_entry_price=null
entry_backdating_allowed=false
quality_thresholds_applied=false
```

This demonstrates that the observer measures the causal sequence while preserving the existing planner/risk blocker.

## Downstream fail-closed proof

```text
P12_OBSERVED_AT=2026-09-17T04:52:21.927960Z
P12_INTEGRITY=PASS
P12_STATUS=WAIT_OR_SOFT_BLOCK
P12_CANONICAL_READY_PAPER_COUNT=0
P12_LIVE_EXECUTION=HARD_BLOCKED

P13_OBSERVED_AT=2026-09-17T04:52:31.899094Z
P13_INTEGRITY=PASS
P13_STATUS=WAIT_SAMPLE
P13_CANONICAL_READY_PAPER_COUNT=0
P13_LIVE_EXECUTION=HARD_BLOCKED
P13_BE_AUTHORITY=NO_CHANGE
```

## Receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_plan_quality_audit_v1/deploy.receipt.latest.txt
SHA256=1d39dbe1f501d079db300a60b8389990ea996d150261f9d645b65c93ed73b56e
mode=0444
```

## Safety boundary

```text
SERVICE_RESTART=NO
VPS_RESTART=NO
SYSTEMD_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
LIVE_ORDER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
PROPOSED_ENTRY_PRICE=NULL
ENTRY_BACKDATING_ALLOWED=NO
```

## Forward evidence state

```text
complete forward samples = 1
unique symbols           = 1
sanity checkpoint        = 1 / 5
descriptive checkpoint   = 1 / 10
```

No entry-quality threshold or successor planner policy should be frozen from this sample count. Continue collecting causal forward evidence while preserving the current planner and resistance/rearm gates.
