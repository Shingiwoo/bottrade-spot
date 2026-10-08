# A2 post-apply evidence — 2026-10-08

Status: **A2 memory/restart configuration APPLIED by owner; successful subsequent refresh NOT YET OBSERVED**.
Research/data evidence only. No DQ1B implementation work and no trading/production mutation in this documentation PR.

## Verified runtime

At 2026-10-08T10:34–10:36Z, SentinelX read-only inspection observed:

| Field | Observed |
|---|---|
| A2 service | inactive/dead between timer cycles |
| Result | success (systemd state after owner reset) |
| ExecMainStatus | 9, old failed invocation; **not proof of a new successful cycle** |
| MemoryMax | 536870912 B = 512 MiB |
| MemoryHigh | 469762048 B = 448 MiB |
| CPUQuotaPerSecUSec | 200ms (20%), unchanged |
| Restart | on-failure |
| RestartUSec | 5min |
| RestartPreventExitStatus | 2 |
| StartLimitBurst | 2 |
| StartLimitIntervalUSec | 1h |
| NRestarts | 0 |
| A2 timer | active |
| Next scheduled A2 cycle | 2026-10-08 13:18:32 CEST = **18:18:32 WIB** |
| Unified BS timer | active |

Root operator's `--apply --ack-a2-memory-512m` reported
`FINAL_STATUS=PASS_A2_MEMORY_HEADROOM_AND_BOUNDED_OOM_RETRY_APPLIED` and exit 0.
This was subsequently independently verified through read-only
`systemctl show` and effective systemd drop-in content.

## Actual dataset/data impact

- `dataset.jsonl`: **2,296 rows, 2,296 unique signal IDs**, last modified 2026-10-07T02:22:45Z.
- Latest successful `last_refresh_attempt.json`: **PASS** with `finished_at=2026-10-07T02:22:45.602958Z`, `CHUNKED_NONFINAL`, 300 existing refreshed and 1 new anchor, 728 preserved complete 7d rows.
- Dataset raw SHA-256 = `84cfd93f53559780dfbdb4b63700ea6c46df43e0b5ae3aaa0cd1d5dde7eb8478`, **matches** `manifest.json.dataset_file_sha256` and `latest_summary.json.dataset_file_sha256`. Semantic dataset digest `e83d218b7dd7bcced0dcb68d2b1178dccf7245cd6a4eb093f470aa5e311ad0cb` matches manifest and summary separately (these hashes are for different representations and MUST NOT be compared directly).
- A2 cursor `incremental_refresh_cursor.json` is readable, with 300 selected existing nonfinal rows in last PASS. Updated_at 2026-10-07T02:19:49Z.
- Canonical BS READY feed at 2026-10-08T10:35:51Z has 2,497 raw signals. Applying the **existing A2 extractor** yields **2,343 eligible**, 154 excluded as `LANE_INVALID` under its own semantics.
- **47** eligible current signals are not yet present in the persisted A2 dataset; 0 old A2 IDs missing from latest eligible feed. Thus *A2 freshness is behind BS READY*, even though data integrity checks pass. Do not call the 154 excluded rows losses or untracked trades without further analysis.
- No evidence yet that the **new 512MiB limit** has enabled successful A2 processing. Check the next natural A2 timer cycle; do not force restart or claim resolved prematurely.

## One-session decision

No additional DQ1B resource guard/preview/recovery PR. The old transient DQ1B job failed `exit 128` on GitHub HTTPS credentials **before any archive producer run**. Its fixed local-mirror operator is source-merged but not used for a new root recovery. Keep DQ1B as **PENDING**, stop repeated implementation churn.

Operational priorities: (1) verify A2 next natural cycle after 18:18 WIB (Result, ExecMainStatus, MemoryPeak, NRestarts, timer active, updated dataset & manifest hash, cursor and 47-ID gap); (2) if A2 still OOMs, investigate data-size and memory profile/chunking instead of lifting memory ceilings indefinitely; (3) then evaluate causal BS signal quality using **fresh** A2 and strategy/profile buckets. No LIVE/READY/PAPER/Telegram/BE changes.

Read-only owner check (no `set -e` or `set -o pipefail`):

```bash
systemctl show spot-v4-a2-incremental-refresh-v1.service -p ActiveState -p Result -p ExecMainStatus -p MemoryMax -p MemoryPeak -p NRestarts --no-pager
systemctl show spot-v4-a2-incremental-refresh-v1.timer -p ActiveState -p LastTriggerUSec -p NextElapseUSecRealtime --no-pager
cat /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/last_refresh_attempt.json
```

Rollback: none (docs-only PR). The prior runtime A2 memory drop-in was applied by owner and must not be reverted solely as a consequence of these documentation changes.
