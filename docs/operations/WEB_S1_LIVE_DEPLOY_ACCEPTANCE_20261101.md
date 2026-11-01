# Sesi 1 — Verified completed Web snapshot: production acceptance (1 November 2026)

## Release ownership, canonical guard
- Source PR #1837 merged at `8130bee29ccbc35e521909ddcc1367f9b7f93af2`; adapter field compatibility PR #1838 merged at `af063f26a60a3964ce81827553dd7344bfd131ab`. Source change was strictly Web read-model/presentation.
- Immutable candidate `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-completed-cache-af063f26-20261031`, full tracked Web byte parity **85/85 PASS**, zero different/missing.
- Previous release preserved for rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r3-0476d43d-20261031`.
- Natural BS producer cycle at 2026-11-01 02:00 CET completed `Result=success`. From the candidate Web adapter itself, a canonical `FRESH` snapshot timestamp 2026-11-01T01:03:48.144069Z was verified and saved; `WARM_CACHE_PASS`.
- Private persistence path `/home/coin_screener_v4_0_0_rc1_1/presentation/state/verified-web-snapshot/last-completed.json` owner root, parent 0700, file 0600. Bound to canonical S8 root; digest verified on load, source TTL hard cap 600 seconds.
- Deployment used atomic `presentation/current` symlink switch and existing `fresh-rotation-web.service` restart. Environment inherited `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY`; systemd Web-only override adds `BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE`. No BS/PAPER/timer/Telegram/BE/LIVE changes.

## Test and runtime acceptance
- Focused Web/S8 regression after code fix: **95 PASS / 3 deselected** historical-only failures (legacy POST auth HTTP401 vs old 405 test; old JS cache keys). Do not misrepresent this as the full 556/556 canonical release suite.
- Initial controlled deployment canary: `/health=200`, `/api/v3/live-root=200`, `/api/v2/market-movers/live=200`, `decision_authority=NONE`, `execution_effect=NONE`. New Web PID and opt-in cache environment verified.
- Follow-up public and loopback endpoints: 200 for all three, live Web process `NRestarts=0`.
- Natural in-progress producer cycle observed at 2026-11-01 02:05 CET: 17 samples over ~116 seconds; **17/17 HTTP 200** for each of live-root and movers. At 2026-11-01 01:06:54Z live-root showed `UPDATING`, `LAST_COMPLETED_CANONICAL`, verified snapshot age **68.18 seconds**, with authority/execution both `NONE`; no sampled failed responses.
- Actual Web restart during an ongoing `UPDATING` read-model: **PASS**, `PRE_RESTART_UPDATING 99.862s`, old PID `2497827` -> new PID `2500964`; post-restart live-root and market-movers both HTTP200, `COLD_RESTART_DISK_FALLBACK_PASS 340.574s` and `LAST_COMPLETED_CANONICAL`. A stricter attempt to wait for the coherence helper to return `false` did not encounter that state in its window and correctly made no changes. The later real restart proves disk recovery of the active `UPDATING` presentation state without claiming the helper itself was false at the restart instant.
- TTL and safety contract unchanged: expiry >600 seconds, absent/invalid/tampered cache or unverified canonical evidence must fail closed HTTP503; cache is not new READY/PAPER/Telegram authority.

## Rollback
The prior release stays immutable. If post-deploy Web becomes unhealthy, atomically restore `presentation/current` symlink to `web-performance-r3-0476d43d-20261031`, remove only `90-web-completed-snapshot-s1.conf` from `fresh-rotation-web.service.d`, run `systemctl daemon-reload` and restart Web, then verify endpoint statuses. Do not alter BS, PAPER, or execution services.

## Long-cycle refresh observation
- First natural-cycle rollover watcher sampled 25 successful local live-root and market-movers requests from 01:10:17Z through 01:13:41Z, including transitions `UPDATING` -> `FRESH`, and observed **no automatic on-disk cache mtime change** before its timeout. Its 210-second watcher job exceeded configured timeout; this is not a PASS for persistent cache refresh.
- Manual read-only-compatible instrumentation in a separate short-lived Web Python process at ~02:15 CET verified coherent new data (`FRESH`, source 2026-11-01T01:14:50.860268Z), private cache eligibility, serialization (~3.98 MB) and `save_completed_snapshot=True`, resulting in cache mtime update at 02:15:08 CET. This proves storage primitive works, **not** that the active Web worker refreshes the file automatically.
- Next natural-cycle autonomous cache refresh: **PENDING**; a separate read-only observer is checking without manual cache writes. Do not claim sustained absence of HTTP503 until autonomous renewal is evidenced.
- An automated public probe using Python urllib once received HTTP403, while subsequent curl probes with both `python-urllib/3.14` and browser User-Agent returned HTTP200. That single 403 is not attributed to origin without independent request/Cloudflare evidence.
- Acceptance is limited to observed cycles and test windows; no assertion of permanent zero 503 or full 24h stability.

## Second Web-only production patch — 1 November 2026
- **Observed first release limitation:** FRESH responses from the running Web process did not reliably advance the completed disk file. An isolated Web Python invocation was able to validate and atomically save a later FRESH read-model; this does not demonstrate automatic refresh.
- **PR #1840** merged into GitHub main at `4fe9642b79aa505bb0f454d65612b2628b830514`. When a Web snapshot remains a validated `FRESH` cache-hit after an initial disk-save failure, the Web-only persistence helper now retries no more than once per five seconds per unchanged producer fingerprint, and stops after success. Persistent cache never accepts `UPDATING` or expired/invalid source. No canonical owner or trading changes.
- Focused Web suite after PR #1840: **97 PASS / 3 known historical-only assertions deselected**; new tests verify bounded retry and no persistence of `UPDATING` data.
- New immutable Web release staged and activated: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-completed-retry-4fe9642b-20261101`; **85/85 exact Web file parity** and Python syntax PASS.
- Controlled Web-only restart used existing systemd opt-in cache configuration and retained the previous Web release as rollback. Initial canary after restart: `/health=200`, live-root=200, movers=200, `UPDATING` age 450.587 seconds, canonical authority NONE, process environment verified. No BS/PAPER/Telegram/BE/LIVE mutation.
- Natural automatic renewal following PR #1840: **PENDING verification**. A background reader is tracking subsequent fresh generations and private cache mtime; do not report steady-state success until its actual result is recorded.

## Current rollback reference
With retry Web active, rollback release is now `web-completed-cache-af063f26-20261031`, which already supports the existing private cache override. If that rollback release itself is unsafe, original pre-S1 release `web-performance-r3-0476d43d-20261031` is retained but requires also removing the S1 cache override. All rollback steps require endpoint checks; do not mutate producer ownership/timers.

## Root cause of missed automatic persistence — systemd sandbox (1 Nov)
- The live process was PID 2507253 with UID 0, source directory and private cache file also owned by UID0; its `/proc/PID/cwd` and `PYTHONPATH` resolved to the intended retry release. No stale Web listener was present.
- **Important verified differential:** manual Python code outside the Web unit serialized and saved a FRESH snapshot correctly, while live worker requests returned FRESH but the cache file mtime did not change.
- `systemctl show fresh-rotation-web.service` revealed `ProtectSystem=strict` and `ProtectHome=read-only` with `ReadWritePaths` limited to custom-signal intake and focused-intelligence paths; **the new private Web cache path was not included**. Therefore the unit sandbox, not Unix UID, blocked worker persistence.
- Scope of corrective unit override: append exactly `ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/presentation/state/verified-web-snapshot` to the existing S1 drop-in; preserve strict/read-only protection and existing ReadWritePaths, do not grant general /home write access.
- **Scoped override attempt was NOT ACTIVATED**: an automated guarded attempt waited for a new FRESH snapshot to seed before restarting the Web unit, but `NO_FRESH_SEED_WINDOW` (exit37) occurred after 102 seconds. Its rollback path confirmed the unit stayed active; the pre-existing override remained unchanged (Environment only), without the new ReadWritePaths exception. No second unit restart/change occurred.
- **Final disposition:** S1 server HTTP availability improved and Web cold-restart fallback is verified within 600 seconds, but long-term autonomous disk renewal is still **BLOCKED_BY_SYSTEMD_SANDBOX**. Do not claim zero future HTTP503 or completed S1 production acceptance. The next bounded attempt must add only the private-cache ReadWritePaths exception with guarded rollback and prove a worker-generated FRESH cache mtime refresh after a natural cycle.
