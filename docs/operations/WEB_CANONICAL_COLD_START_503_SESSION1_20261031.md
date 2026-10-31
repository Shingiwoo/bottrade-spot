# Web canonical cold-start 503 — Session 1 (31 October 2026)

Status: SOURCE_PATCH_TESTED / NOT_DEPLOYED.

## Problem and root cause
Both /api/v3/live-root and /api/v2/market-movers/live use the existing M37 _snapshot_cached() coherence gate. A cold Web process has no in-memory last-completed snapshot; while M08/M10/M14/M18/M19/M21 are mid-cycle, the correct fail-closed response is 503 CANONICAL_CYCLE_IN_PROGRESS. The in-memory last-completed fallback remains limited to 600 seconds and cannot provide an unverified snapshot after restart.

## Narrow correction
On cold cache only, when canonical coherence initially fails, re-check once after 250 ms. A coherent, completed generation proceeds through existing validated snapshot loader, fingerprint double-read and authoritative integrity checks. Still fail-closed on persistent partial cycle. Never synthesize a snapshot, widen the 600s grace, bypass ownership/integrity checks, or change canonical READY/PAPER/Telegram/BE.

## Test evidence
- Existing + new coherence/cache tests: 12 passed, 39 deselected.
- 2 added regression tests: transient cold-cycle convergence and persistent incomplete cycle fail-closed.
- Full file tests blocked by missing httpx/httpx2 from isolated Web/TestClient environment (other 27 tests passed before dependency error).
- Tested in separate worktree. Source checkout and production untouched.

## Deployment blocker
At check time production Web is `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r3-0476d43d-20261031`. Production app.py has an additional private performance-daily endpoint/import (21 lines) not in the Git starting point afb13fd5. DO NOT overwrite active release from this branch. First reconcile latest Git source with that release and run current Web release gate, exact SHA/blob parity, controlled deploy, HTTP/API and canonical safety checks with rollback.

## Operational acceptance
Live-root and movers return 200 with validated coherent snapshot or recent verified last-completed snapshot, and 503 when data cannot be proven coherent. Repeated short cold-start 503s may be reduced but not guaranteed absent; measure them with explicit request status/timestamps. No change to authority or trading behavior.

## Continuation validation (31 October)
- Isolated pytest dependency `httpx==0.28.1` successfully installed in a dedicated worktree-local test directory, not in Web runtime.
- Full historical `test_spot_v4_phase9d_presentation_v1.py`: **49 passed / 2 failed**. Both failures identically reproduced on unpatched main; legacy POST `/api/latest` expects 405 but auth middleware returns 401, and old static app.js cache-key assertion no longer matches current HTML. These are existing historical baseline drifts, not introduced by this patch.
- Relevant test selection excluding the two proven baseline failures: **49 passed / 2 deselected**.
- Current production Web has daily-performance route already present in latest Git main; patch branch rebased onto that exact main, with no dropped endpoint.
- Production deployment still requires exact source parity, current release safety gate and controlled release verification; no claim of a full all-green historical suite.

## Controlled deploy attempt and automatic rollback (31 October 2026)
- PR #1834 merged into main with SHA `6e5a92098505ca6bd39c01cbc7e36feef1784393`.
- Candidate immutable Web release staged at `presentation/releases/web-cold-coherence-6e5a9209-20261031`, preserving other active Web files. Python parse passed; candidate app.py matched exact merged Git source.
- During canary (five checks), `/health=200` but both `/api/v3/live-root=503` and `/api/v2/market-movers/live=503`. HTTP 503 was *not suppressed* to conceal unresolved partial-cycle data.
- Automated rollback restored `presentation/current` to `web-performance-r3-0476d43d-20261031`, with systemd active and PID restored as a new process. Follow-up on prior baseline also produced root/movers 503 while canonical BS service was `activating/start`; therefore canary is not sufficient evidence of candidate-specific regression. No READY/PAPER/BE/LIVE behavior changed.
- Final disposition: `SOURCE_MERGED / RUNTIME_ROLLED_BACK / PRODUCTION_FIX_NOT_ACCEPTED`. Do not claim Sesi 1 production PASS. Evaluate canonical writer/coherence duration and apply an appropriate bounded snapshot/last-completed safety model before attempting a new deployment.
