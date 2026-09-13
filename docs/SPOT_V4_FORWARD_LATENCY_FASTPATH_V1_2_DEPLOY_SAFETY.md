# Spot V4 Fast-Path V1.2 Deploy Safety

Date: 2026-09-13

The approved deployment entrypoint for the V1.2 shared-lock hotfix is:

```text
deploy/run-spot-v4-forward-latency-fastpath-v1_2-lock-hotfix-safe
```

It wraps the exact-SHA core installer and records whether the existing V1.1 timer was enabled before deployment. If the core installer exits early after stopping that timer, the wrapper restores the timer through `systemctl enable --now` before returning the original failure code.

This closes the deployment-failure case where a source/parity/runtime assertion could otherwise leave the research fast-path timer stopped. The wrapper does not suppress the installer failure and does not change the activation watermark, trading thresholds, P2/P3 policy, READY state, paper execution, Telegram, or LIVE orders.

The core installer remains responsible for exact-SHA checkout, self-test, source/runtime parity, real host lock probing, controlled service-cycle validation, crontab parity, receipt and manifest generation.

Safety invariants:

```text
ACTIVATION_WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
STRATEGY_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```
