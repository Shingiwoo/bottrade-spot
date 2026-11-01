# Sesi 1 — verified completed snapshot recovery (draft)

Status: HISTORICAL PRE-DEPLOY DRAFT (31 October 2026), superseded by `docs/operations/WEB_S1_LIVE_DEPLOY_ACCEPTANCE_20261101.md`. Production acceptance of the Web-only completed-snapshot cache, bounded retry and systemd private write exception was recorded on 1 November 2026. Do not use the old draft status as the current deployment state.

The Web adapter `spot_v4_web/adapter.py` uses `_canonical_snapshot_paths()`. When `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY`, canonical Web reads the current S8 producer root `/var/lib/bottrade-spot-s8/bs/research`, not the legacy `RESEARCH` default. A manual Python invocation without the systemd service environment cannot establish a production root mismatch. This corrects the provisional interpretation in `WEB_503_CANONICAL_SOURCE_PROVENANCE_20261031.md`.

Current limitation: the in-memory last-completed snapshot is lost on Web restart, while a BS cycle may run minutes. PR #1834 only retries cold coherence for 250 milliseconds.

The proposed opt-in `BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE` persists only a validated `FRESH` presentation snapshot in an operator-owned private directory (0700; file 0600), with atomic replacement, content digest, canonical-root binding and a 600-second maximum source age. On cold restart, a still-valid snapshot may be presented exclusively as `UPDATING` with `decision_authority=NONE` and `execution_effect=NONE`. Unavailable/expired/invalid snapshots must still yield 503; no BS/PAPER/Telegram/BE/LIVE writes are permitted.

Before activation: add and run unit/integration tests for path ownership, tampering, stale age, changed producer roots, coherent/pending-cycle behavior and API outputs; run the exact current release gate. Provision the private cache directory, set environment explicitly, warm a verified completed snapshot, deploy with exact parity and controlled rollback. No production changes in this draft.

## Test continuation (31 October)
- Confirmed active Web systemd environment explicitly sets BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY; the earlier manual root-mismatch hypothesis is **not** a production misconfiguration.
- Restricted disk recovery to canonical-cycle / producer fingerprint change / transient snapshot error. Permanent schema invalidity must remain an error; S8 missing coherence inputs now fail-closed explicitly rather than return silently coherent.
- Tests include fresh commit -> persisted copy -> simulated process restart -> partial cycle UPDATING, wrong source root, tampered data, expired data, private-directory permissions, and S8 missing evidence.
- Focused Web coherence suite previously passed 54/54 (two known unrelated historical assertions deselected). Adjacent S8 root-read tests passed 16/16. Full legacy test groups involving pandas need dedicated dependencies; no claim of an overall 556/556 new-release gate.
- Runtime config BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE remains absent, therefore new cache module is **disabled** until an operator-controlled release sets it.

## Pre-deployment evidence and limits
- Focused cross-cutting Web subset: **62 PASS / 2 deselected** (two baseline-only historical assertions: legacy POST 405 vs current 401 and old app.js cache key).
- Other adjacent S8 root/guard suite: **16 PASS**.
- Production-environment-matched coherence read: BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY yielded coherent=true and no lagging stages after the completed producer cycle.
- No new Web release was activated during these checks. 600-second expiry is not extended; a disk snapshot cannot become new canonical READY.

## API acceptance regression
- Two actual FastAPI endpoints exercised with test client under simulated cold writer cycle. With verified private cache, live-root=HTTP200 and ui.status=UPDATING, market-movers=HTTP200. After removing the cache, both return HTTP503 fail-closed.
- The eight cache-specific tests are PASS. Changes still require exact-SHA staging, safe service environment, private cache warming and runtime rollback gates.

## Post-merge adapter field compatibility correction
A real GET /api/latest with status FRESH had ui.decision_authority=NONE and ui.execution_effect=NONE, but omitted ui.presentation_only. The first cache implementation rejected it on write (fail closed). The Web caller now deep-copies only the already-validated FRESH read-model for persistence and marks its own saved projection as presentation_only=true, without changing the live response or canonical source. Regression test checks persisted marker and original payload immutability.

## Additional bounded persistence retry — 1 November 2026
Natural-cycle observation found FRESH Web responses while the private disk cache mtime remained at a previous completed generation. The existing fast `_snapshot_cached()` cache-hit branch bypassed persistence retries after an initial best-effort save failure. A new Web-only helper retries persisting a currently verified FRESH snapshot using the producer fingerprint as idempotency token. Failed writes are retried at most once per 5 seconds per fingerprint; a successful write is not repeated. UPDATING and stale snapshots never overwrite the verified completed disk record. This is source-only until regression and production acceptance; no schema, trading authority or 600-second limit changes.
