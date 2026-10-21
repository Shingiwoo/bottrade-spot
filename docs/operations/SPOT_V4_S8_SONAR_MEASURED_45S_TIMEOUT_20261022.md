# S8 Sonar — measured 45-second observer sidecar budget

**Date:** 2026-10-22 WIB
**Change ID:** `SPOT_V4_S8_UNIFIED_SONAR_MEASURED_TIMEOUT_45S_20261022`
**Owner:** existing Unified BS sidecar to Unified Attention Sonar.
**Scope:** analytics/signal-generation only; **not** BE or exchange order execution.

## Evidence for repair
- Production after Sonar v1/v2 CLI-owned state optimization (PR #1441) still reported **4/4 FAIL_OPEN TimeoutExpired** at 15 seconds in 2026-10-21 UTC 22:07–22:22.
- An actual full-size, isolated Sonar CLI replay using copies of `state.json`, `forward_state.json` and `forward_v2_state.json`, with all six output paths redirected to a temporary root-only directory, completed successfully **in 17.993 seconds**. 94 input opportunity rows; forward registrations 74,045 (v1) and 40,554 (v2). Produced complete v1/v2 state+latest JSON, Sonar latest/state, append-only fixture event files and audit; returned 0. The temporary sandbox was deleted after receipt generation; **live outputs were not touched**.
- Root-only measured receipt: `/var/backups/spot-v4-cr-d1-tranches/scoped-override-20261021/sonar-full-cycle-isolated-replay-20261022.json`.
- This directly establishes that the legacy fixed 15-second child deadline is **shorter than a proven successful full-cycle duration**. High contention may lengthen the cycle further.

## Minimal implementation
Only `scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_attention_sonar_sidecar`:
- Increase observer subprocess budget from `timeout=15` to bounded `timeout_seconds=45`.
- Keep the exact command, source contracts, output paths, no legacy paper events rescanning, isolated S8 authentication environment, error/return code behavior, `FAIL_OPEN` and `decision_authority=NONE`.
- Existing Unified BS service runtime timeout 10 minutes and recurring systemd timer are unchanged; no new process, service, cron, Binance API, BE endpoint, order request, READY/PAPER state, or trading logic.
- No attempt to resolve unrelated stale Capital Rotation D1 or bypass its previous security refusal.
- If the child exceeds 45 seconds, continue returning `FAIL_OPEN` with `timed_out=true` and `timeout_seconds=45`.

## Verification
- 37 tests PASS covering sidecar PASS/FAIL_OPEN/timeout diagnostics, existing Unified Attention Sonar, owned-state performance opt-in and atomic JSON exception handling.
- Review deploy under simple analysis-only gate: exact reviewed source SHA, one-file preimage backup, atomic replace preserving UID/GID/mode, Python import smoke test, verify first naturally scheduled outcomes and rollback on hard failure.
- The measured 17.993 seconds is one isolated sample, not a proof all future cycles stay under 45 seconds. Watch elapsed_ms, timeout rates and v1/v2 freshness after deploy.

## Rollback
Source: Git revert. Runtime: root-only preimage archive and atomic replace of the single existing orchestrator file, without changing services or data files. Active running Python processes may continue their existing in-memory code until a new service process starts; no forced restart is required.
