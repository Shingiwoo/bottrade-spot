# v3.3.11 Main Observability

## Problem

The terminal showed one union progress value such as `551/551`.
When Main had zero sendable results, operators could not distinguish:

- Main was not selected;
- Main was selected but produced no lane match;
- Main evaluator failed;
- Main matched only risk/blocked records.

## Resolution

Main and Pump now expose independent counters:

- selected
- attempted
- evaluated
- matched
- no_lane_match
- errors
- sendable
- risk
- blocked_rr
- ready_signal

Main risk and blocked records are printed with a deterministic reason.

## Canonical artifact

`output/hasil_scan_metrics_v3_3.json`

This artifact is the source of truth for proving that Main was actually
evaluated.
