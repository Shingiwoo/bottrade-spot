# Spot V4 — RC1 Active Scheduler Source Parity Restore B0

Date: 2026-09-17
Status: SOURCE PARITY RESTORE / NO RUNTIME MUTATION
Base main: `2d52e9a4c360ba0cbd0ec232639fcf79525215f5`

## Purpose

Before implementing the fresh-generation episode bridge, audit found that the tracked RC1 owner source was older than the active runtime producer that publishes `paper/scheduler_selection_v1.jsonl`. Building Phase B on the older tracked file would risk overwriting already-active scheduler behavior.

B0 therefore restores the exact active runtime source into Git first. It intentionally does not change the running host.

## Exact parity

```text
active runtime:
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_paper_rearm_rc1.py

tracked source:
scripts/spot_v4_paper_rearm_rc1.py

SHA256:
128f8346c18eaec0bcd8a98f1a32dce5c99118e2dbea2cea86969019262ef6ac

line count:
936 / 936
```

The restored source contains the already-active scheduler observability contract, including:

- `SCHEDULER_LEDGER_FILENAME = "scheduler_selection_v1.jsonl"`;
- `_capture_scheduler_point_in_time(...)`;
- scheduler observability status fields;
- the already-active Multi-TP persistence bridge dependency on `merge_stage_events`.

## Test parity repair

The old Git tests exposed two stale assumptions after exact source recovery:

1. the fake RC1 live module did not provide `merge_stage_events`, although the active runtime already requires it;
2. an isolated-import assertion still expected the old V4 Telegram presentation contract while current canonical source and runtime use `INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1`.

Only test fixtures/expectations were synchronized. Runtime behavior was not modified.

## Validation

```text
related pytest = 23 passed
Forward Latency Fast-Path V1.1 selftest = 15 assertions PASS
git diff --check = PASS
```

## Safety / ownership

```text
RUNTIME_MUTATION=NO
STRATEGY_MUTATION=NO
QUALIFICATION_CHANGE=NO
ROOM_POLICY_CHANGE=NO
RISK_POLICY_CHANGE=NO
READY_MUTATION=NO
TELEGRAM_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
CRON_MUTATION=NO
SYSTEMD_MUTATION=NO
SERVICE_RESTART=NO
VPS_RESTART=NO
```

## Phase boundary

B0 must merge before B1 begins. B1 will use the restored scheduler producer as its source base and will be reviewed/deployed independently.
