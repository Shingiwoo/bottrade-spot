# Spot V4 — A2 incremental refresh post-apply evidence and data freshness

Date: 2026-10-08. Single session, **A2-focused**, with DQ1B recovery work explicitly paused to avoid recurring scope churn. Read-only evidence from control-plane as of 2026-10-08T10:36:21Z (17:36 WIB).

## Operational decision

**A2 memory fix applied by the owner, verified on VPS.**
No additional memory change, restart or forced incremental refresh is authorized in this session.

- Exact source PR #1030 merged SHA `237e34c964d98d94de6ebcf24e247fc3b7d33c6e`; owner applied script `scripts/spot_v4_a2_incremental_memory_headroom_20261008.sh`, receipt `FINAL_STATUS=PASS_A2_MEMORY_HEADROOM_AND_BOUNDED_OOM_RETRY_APPLIED`, exit code 0.
- Effective `spot-v4-a2-incremental-refresh-v1.service`:
  `MemoryMax=536870912` (512MiB), `MemoryHigh=469762048` (448MiB),
  `Restart=on-failure`, `RestartUSec=5min`,
  `StartLimitBurst=2`, `StartLimitIntervalUSec=1h`,
  `RestartPreventExitStatus=2`; CPUQuota remains `200ms` (20%).
  `DropInPaths=/etc/systemd/system/spot-v4-a2-incremental-refresh-v1.service.d/50-memory-headroom.conf`.
- A2 timer `active`, next natural firing **2026-10-08 13:18:32 CEST / 18:18:32 WIB**; Unified BS timer `active`.
- A2 service `inactive/dead` between timer runs; `Result=success` appeared after `systemctl reset-failed`, while historical `ExecMainStatus=9` and `MemoryPeak≈268MiB` still refer to the previous **256MiB cgroup OOM run**. **Do not treat reset-failed success as a new successful A2 refresh.**
- No service was manually started/restarted, no trading LIVE/READY/PAPER/Telegram/BE changes, no archive recovery executed.

## Integrity and backlog at read-only snapshot

Root: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1`.

- Last successful A2 refresh receipt: `finished_at=2026-10-07T02:22:45.602958Z`, `status=PASS`.
- `dataset.jsonl`: **2296 rows**, **2296 unique signal IDs**; manifest, latest summary and receipt agree on row count. The raw file hash was `84cfd93f53559780dfbdb4b63700ea6c46df43e0b5ae3aaa0cd1d5dde7eb8478`, matching `manifest.dataset_file_sha256`. The separate `dataset_sha256=e83d218b7dd7bcced0dcb68d2b1178dccf7245cd6a4eb093f470aa5e311ad0cb` is the canonical JSON-content hash, **not** a raw file hash; do not compare those as identical metrics.
- The real cursor file is `incremental_refresh_cursor.json`, `updated_at=2026-10-07T02:19:49.206380Z`, selected existing rows=300, candidate non-final rows=1567. The last completed run updated 300 existing non-final signals and added 1 new anchor (2295 → 2296 dataset rows).
- Current canonical BS READY feed `ready_feed.json` was updated at **2026-10-08T10:35:53.807908Z**, `evaluated_at=2026-10-08T10:35:51.820542Z`. Its 2497 `signals` entries yield **2343 A2-eligible anchors** by the canonical `extract_anchor` logic; **154 excluded** with `LANE_INVALID` (do not call every READY entry an A2 anchor).
- **47 eligible signal IDs missing** from the A2 dataset, with **0 old A2 IDs missing** from the latest eligible anchor set. These numbers are a **point-in-time comparison**, not proof that all 47 signals would receive complete market-path outcomes immediately. A2's dataset is behind BS discovery; A2 is not the READY decision-maker.
- The current A2 configuration change has not yet passed a fresh natural hourly service run. Do **not** conclude OOM is cured or that the 47 new anchors are included until actual receipts prove it.

## Next validation: natural A2 timer cycle

At or after **18:25 WIB on Oct 8**, read-only inspect:

```bash
systemctl show spot-v4-a2-incremental-refresh-v1.service -p ActiveState -p Result -p ExecMainStatus -p MemoryMax -p MemoryHigh -p MemoryPeak -p NRestarts -p Restart -p RestartUSec -p StartLimitBurst --no-pager
systemctl show spot-v4-a2-incremental-refresh-v1.timer -p ActiveState -p LastTriggerUSec -p NextElapseUSecRealtime --no-pager
```

Verify `last_refresh_attempt.json` has a newer `finished_at`, `status=PASS`,
`manifest.dataset_file_sha256` matches raw `dataset.jsonl`, row count and unique
IDs stay consistent, `incremental_refresh_cursor.json` advances, and compare the
**new** READY feed's A2-eligible ID set to the **new** A2 dataset. Do not compare against
stale 47-count snapshot as a universal target.

If the A2 run still OOM-kills at 512MiB, the bounded restart may attempt again
after 300 seconds but max 2 starts per 3600 seconds. In that case prioritize
A2 memory profiling or reducing existing-refresh work per cycle with tests,
**not** blindly raising memory or causing manual restart loops.
Exit status 2 is data/STALE_ERROR and explicitly excluded from automatic restarts.

## DQ1B status — **paused**, do not continue PR churn

- First owner root background unit `spot-dq1b-btcusdt-once-20261008.service`
  remains failed with `ExecMainStatus=128`; did not reach producer, no BTC D1 recovery.
- Git root credential fix was merged in #1030 and can use the local mirror,
  but **no new DQ1B background job launched during this A2 session**.
- D1 four-symbol batch and 7D T10 coverage, E4/E5B runtime cutover remain
  separately pending. Do not claim E4/E5B in production.
- User requested focus away from DQ1B. Next session owner of BS should prioritize
  natural A2 successful processing and validated outcome data in the analytical loop.

## Provenance

All facts above come from read-only SentinelX observations, existing Git source
and owner-supplied apply receipt. No new production code, service, configuration
or archive change is made by this documentation update. No new Git source tests are
claimed, and there is no need to re-run the 52/52 code tests from PR #1030.
