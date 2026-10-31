# Sesi 1 — verified completed snapshot recovery (draft)

Status: SOURCE_DRAFT / NOT_TESTED / NOT_DEPLOYED. Do not merge or deploy before full regression tests.

The Web adapter `spot_v4_web/adapter.py` uses `_canonical_snapshot_paths()`. When `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY`, canonical Web reads the current S8 producer root `/var/lib/bottrade-spot-s8/bs/research`, not the legacy `RESEARCH` default. A manual Python invocation without the systemd service environment cannot establish a production root mismatch. This corrects the provisional interpretation in `WEB_503_CANONICAL_SOURCE_PROVENANCE_20261031.md`.

Current limitation: the in-memory last-completed snapshot is lost on Web restart, while a BS cycle may run minutes. PR #1834 only retries cold coherence for 250 milliseconds.

The proposed opt-in `BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE` persists only a validated `FRESH` presentation snapshot in an operator-owned private directory (0700; file 0600), with atomic replacement, content digest, canonical-root binding and a 600-second maximum source age. On cold restart, a still-valid snapshot may be presented exclusively as `UPDATING` with `decision_authority=NONE` and `execution_effect=NONE`. Unavailable/expired/invalid snapshots must still yield 503; no BS/PAPER/Telegram/BE/LIVE writes are permitted.

Before activation: add and run unit/integration tests for path ownership, tampering, stale age, changed producer roots, coherent/pending-cycle behavior and API outputs; run the exact current release gate. Provision the private cache directory, set environment explicitly, warm a verified completed snapshot, deploy with exact parity and controlled rollback. No production changes in this draft.
