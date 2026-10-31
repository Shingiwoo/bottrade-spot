# Web HTTP 503 — Sesi 1 staged source, no production deployment (31 Oct 2026)

**Status:** `SOURCE_MERGED / WEB_STAGE_PARITY_85_OF_85_PASS / CACHE_WARM_GATE_BLOCKED / PRODUCTION_UNCHANGED`.

## Git and tests
- PR #1837 merged `8130bee29ccbc35e521909ddcc1367f9b7f93af2`: private verified last-completed snapshot storage, bounded 600s, cold restart `UPDATING`, fail-closed when unavailable.
- PR #1838 merged `af063f26a60a3964ce81827553dd7344bfd131ab`: the real adapter `ui` omitted `presentation_only` on FRESH; a deep-copied persisted Web projection now adds the tag without altering live Web response or canonical producer.
- Focused Web/S8 suite 68 PASS / 2 baseline-only historical assertions excluded; PR #1838 targeted test subset 58 PASS / 2 baseline-only exclusions. TestClient covering live-root and movers verifies 200 on valid last-completed cache, 503 when absent.
- Current service environment confirmed `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY` from its process environment. The manual non-service root mismatch documented earlier is not a proven production misconfiguration.

## Immutable stage and runtime disposition
- Candidate release staged at `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-completed-cache-af063f26-20261031`. Exact Git source Web parity: **85/85 PASS**, syntax validated.
- Active release remained `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r3-0476d43d-20261031`; `fresh-rotation-web.service` remained active. `/api/v3/live-root` returned 200 on last check; no production application switch, restart, or systemd override in this continuation.
- Private cache directory created at `/home/coin_screener_v4_0_0_rc1_1/presentation/state/verified-web-snapshot/`, but **no completed cache was seeded**; do not claim deployment passed. Original opt-in build could not persist the real adapter response lacking `presentation_only`; the source correction in PR #1838 has now resolved that code defect, but has **not** been runtime-accepted.
- BS natural cycles observed around 15:35, 15:40, 15:45 and 15:50 CET, with short windows for a completed snapshot. Attempts to warm a new cache from a cold process failed closed while coherence was incomplete. One HTTP seed attempt hit its timeout; no unverified snapshot was stored.

## Next bounded session
1. Do not rerun the old candidate `8130bee2` or its deploy script without updating exact source/metadata; use only the staged `af063f26` candidate after checking latest Git.
2. Warm the private cache from the newly fixed verified M37 source, with explicit real `FRESH` evidence and expiry/permissions checks; avoid forcing producer state or extending 600s TTL. Recheck stage parity and test gate.
3. Activate via a **controlled existing Web unit** override for `BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE`, atomic current symlink pivot and restart; use automatic rollback of both symlink and override if local/public live-root and movers canary fail.
4. Verify after a natural active BS cycle that UI displays `UPDATING` with bounded source age and never asserts authority. Validate no BE/LIVE/PAPER/Telegram mutation, then update Git docs with deployment evidence.

No BE/LIVE/BS/PAPER/Telegram changes occurred in this continuation.
