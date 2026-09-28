# SPOT V4 Web UI Health Semantics V1

Date: 2026-09-28
Status: presentation semantics fix
Canonical behavior change: NO

## Problem

The Live Monitor marked Unified BS as `DEGRADED` whenever `latest_status.json.rejected_count > 0`. In the current paper runtime the 21 rejected rows are expected FAST Strength-First admission blocks (`SONAR_DECISION_MISSING`) while `lifecycle_error_count = 0` and paper status is `PASS_WITH_BLOCKED_ROWS`. Treating those expected admission blocks as lifecycle degradation produced an inaccurate operator warning.

## Fix

Presentation health now distinguishes admission filtering from lifecycle errors:

- `lifecycle_error_count > 0` -> UI `DEGRADED`
- `rejected_count > 0` with zero lifecycle errors -> UI remains `FRESH`
- blocked rows are exposed as `blocked_signal_count`
- source paper status is exposed as `paper_status`
- UI message explicitly says blocked candidates are held by an admission gate and are not lifecycle errors

## Current-runtime proof

Using the live runtime artifacts with the patched adapter:

- paper_status = PASS_WITH_BLOCKED_ROWS
- blocked_signal_count = 21
- lifecycle_error_count = 0
- projected UI status = FRESH
- message = `Sumber canonical sehat. 21 kandidat ditahan admission gate (bukan lifecycle error); Rotation 10/10, reserve discovery 3.`

## Safety

Presentation-only. No admission gate, Signal Dev, READY, Paper lifecycle, Telegram, BE, or live-order behavior changes.

## Validation

- expected admission-reject health test: PASS
- actual lifecycle-error degraded test: PASS
- controlled live-runtime projection: PASS
- Python compile: PASS
