# v3.3.9 Streaming READY Pipeline

## Pipeline

Symbol snapshot completed
-> main/pump evaluator
-> candidate submitted immediately to revalidation executor
-> one fresh ticker + one latest closed 15M frame
-> READY_SIGNAL / WAIT_TRIGGER / AVOID_CHASE / INVALIDATED
-> immediate JSONL emission

## Artifacts

- `scan_incremental_v3_3.jsonl`: raw screening completion.
- `signal_incremental_v3_3.jsonl`: finalized result after revalidation.
- `ready_signal_stream_v3_3.jsonl`: canonical READY_SIGNAL emitted
  immediately.
- `scan_progress_v3_3.json`: scan/revalidation counters.

## Main lane

Both `WAIT_TRIGGER` and `READY_CANDIDATE` are eligible for fresh
revalidation. `BLOCKED_RR` remains excluded.

## Failure policy

A ticker or trigger-frame fetch failure produces:

`status=REVALIDATION_ERROR`
`sendable=false`

No stale candidate can remain executable after a failed revalidation.
