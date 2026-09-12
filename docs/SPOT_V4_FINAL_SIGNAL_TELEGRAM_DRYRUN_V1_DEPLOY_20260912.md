# Spot V4 Final Signal Contract + Telegram Dry-Run V1 — Deployment Evidence

Date: 2026-09-12

## Scope

Research-only downstream deployment for:

- `SPOT_V4_FINAL_SIGNAL_CONTRACT_V1`
- `SPOT_V4_TELEGRAM_DRY_RUN_RENDERER_V1`

The deployment does not grant canonical READY authority, does not send Telegram messages, and does not modify PAPER execution or Live order behavior.

## Git provenance

Implementation PR: `#41`

Merged main SHA:

```text
d39a895d2f3c00a6d1235a57887dff43267f96a7
```

Exact source blob parity:

```text
research/spot_v4_final_signal_contract_v1.py
Git blob    = 57f6c8fac379f534ad77e4346ad44d0307cd606e
Runtime blob= 57f6c8fac379f534ad77e4346ad44d0307cd606e

research/spot_v4_telegram_dry_run_renderer_v1.py
Git blob    = 3e323465b9ca7fc0f935fc8a6a0dfe4008b86092
Runtime blob= 3e323465b9ca7fc0f935fc8a6a0dfe4008b86092
```

`RUNTIME_HASH_PARITY=PASS` and Python compile validation passed.

## Runtime deployment

Active runtime:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Runtime paths:

```text
research/spot_v4_final_signal_contract_v1/observer.py
research/spot_v4_telegram_dry_run_renderer_v1/renderer.py
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_final_signal_contract_v1/deploy.receipt.20260912T022231Z.txt
```

Receipt status:

```text
FINAL_STATUS=DEPLOYED_FINAL_SIGNAL_TELEGRAM_DRYRUN_WAIT_P4
```

## Validation state at deployment

Final Signal Contract V1:

```text
STATUS=WAIT_SAMPLE
INTEGRITY=PASS
CANDIDATE_COUNT=0
READY_ALLOWED=false
CANONICAL_READY_ELIGIBLE=false
ACTUAL_TELEGRAM_SEND_ALLOWED=false
```

Telegram Dry-Run Renderer V1:

```text
STATUS=WAIT_SAMPLE
INTEGRITY=PASS
MESSAGE_COUNT=0
READY_ALLOWED=false
CANONICAL_READY_ELIGIBLE=false
ACTUAL_SEND_ALLOWED=false
```

Current upstream P4 state during receipt creation:

```text
P4_ACCEPTED=0
P4_REVIEWABLE=0
P4_ACCEPTANCE_STATUS=WAIT_SAMPLE
P4_ACCEPTANCE_INTEGRITY=PASS
```

This is expected and is not treated as an error. No threshold, cohort, watermark, or historical data was changed to manufacture a reviewable sample.

## Scheduler

The existing five-minute research chain is preserved and extended after P4 Acceptance Evaluator:

```text
P4 Acceptance Evaluator  +110s
Final Signal Contract V1 +120s
Telegram Dry-Run V1      +130s
```

Exactly one scheduler entry exists for each new component. Cron service is active and the exact scheduler command probe passed.

## Safety invariants

```text
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_SEND=NO
LIVE_ORDER_CHANGE=NO
COHORT_RESET=NO
WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
OUTCOME_SELECTION=NO
```

P8 Rise Profile, P12 Final Qualification, and P14 profile-specific exit remain `NOT_CANONICAL`. The C/D scaffold only becomes preview-capable after natural `P4_SHADOW_INTAKE_REVIEWABLE` evidence appears.

## Operational conclusion

C/D implementation and deployment are complete. The downstream research path is armed and fail-closed. The next gating event is natural P4 reviewable evidence; until then both components correctly remain `WAIT_SAMPLE`.
