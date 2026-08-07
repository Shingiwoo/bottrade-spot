# v3.3.18 Terminal/Pending Accounting Fix

## Defect

v3.3.17 treated `replay_window.complete=false` as pending even after an
outcome had become terminal. This incorrectly reclassified:

- MIRA and MITO: TARGET_FIRST;
- OP and LINK: STOP_FIRST.

## Invariant

Replay-window completeness describes available market-data coverage.
It cannot supersede an event already observed.

Terminal success:
- TARGET_FIRST

Terminal failure:
- STOP_FIRST
- INVALID_BEFORE_READY
- INVALID_AT_DETECTION
- PUMP_COMPLETED_BEFORE_READY
- EXPIRED_NO_READY
- EXPIRED_WAIT_RETEST

Pending:
- PENDING_INCOMPLETE_WINDOW only

## Expected current cohort

- structural pass: 2
- target-first pass: 2
- confirmed fail: 2
- pending: 4

No trading strategy or trade-plan formula changed in this patch.
