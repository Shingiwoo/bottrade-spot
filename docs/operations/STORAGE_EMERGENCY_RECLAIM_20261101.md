# VPS storage emergency reclaim — owner-safe 1 November 2026

## Initial state and ownership map
VPS ext4 /dev/sda1 is 387G capacity, around 360G used (~93–94%) and 28G available. Inodes ~11% in use. Large owner sources:
- Canonical S8 discovery ~84G, active 8–10GiB/day, **not eligible for direct deletion** without coherent independent backup and replay restore.
- Legacy /home/coin_screener_v4_0_0_rc1_1/discovery ~47G across 457 run dirs Oct15–21, NOT older than the 60-day cutoff Sep1. Old destructive housekeeping timer disabled and left disabled.
- Root-only P012B checkpoint ~21G; no deletion or assumption of verified independent full discovery backup.
- /home/coin_screener_v4_0_0_rc1_1/research ~29G; no arbitrary deletion.
- Rebuildable code worktrees /home/sentinelx-bot-worktrees ~20G initially; immutable app releases /opt/bottrade-spot/releases ~12G initially. Additional disposable scratch under /mnt/spot/ext has existing S4/S5 guard.
- Journald ~1.1G, apt metadata 154M, no significant deleted-but-open disk files. Journal and system audit evidence were preserved.

## Actually removed — Git worktree copies only
One scoped one-off audit+cleanup used git worktree remove (never blanket rm -rf). Eligibility strict: path immediately inside /home/sentinelx-bot-worktrees, root Git registry exactly identifies tree, clean porcelain including untracked, only Python/pytest ignored cache, HEAD commit ancestor of origin/main (so source recoverable), older than 14 days, no service/cron/active process/fd reference, and each target individually rechecked immediately before delete. Remote Git branches and commit history were NOT deleted. Explicit fail-closed no --force.
- 1 worktree test canary: +26,042,368 bytes df available.
- 50 old merged clean worktrees: +1,816,444,928 bytes df available, 0 errors.
- 26 more: +1,152,917,504 bytes df available, 0 errors.
- **77 total** old Git worktree directory copies reclaimed **2,995,404,800 bytes** of filesystem headroom. The associated Git history remains reachable via origin/main. Paths with uncommitted work, unmerged commits, active references, or unsafe ignored data were skipped.

## Actually removed — orphaned immutable code releases only
Second conservative one-off exact-release audit: each release path exactly /opt/bottrade-spot/releases/<40hex> with root owner, >14d idle, commit merged into origin/main, contains only app and venv, no runtime/secret directories, not mentioned in root-owned systemd/cron/operational configurations, not used in process argv, executable/cwd/fds, not a venv symlink target from another release or active app. Revalidated right before removal.
- 10 orphaned code release copies reclaimed **2,110,308,352 bytes** df available, 0 errors.
- ALL active services and referenced release/rollback source paths preserved. No attempt to prune working Python virtualenv target or symbolic link currently used by a service.

**Subtotal actual df availability increase for worktrees + orphan releases: 5,105,713,152 bytes (~4.75 GiB).** Root occupancy ~360G -> ~355G, space free ~28G -> ~32G, rounded usage 93–94% -> 92%. Other concurrent S8 writes may change future df results.

## Legacy derived-only export reclamation
PR #1869 introduces fixed-root legacy CSV exact regeneration: only hasil_screener_v3_3.csv and hasil_gainer_diagnostic_v3_3.csv, successful source discovery completion ledger, min72h, keep24 newest runs, two SHA256 byte-equality checks and source metadata stability, 48 files /1GiB cap, JSON originals and JSONL/READY/ledger unchanged. Production 3-run sample: 6/6 CSV byte-identical from JSON. 16 fixture regressions PASS and systemd-analyze verify PASS. Installed fixed UID root into strict sandbox with only legacy discovery writable, no network.
- Real manual 2-file production canary removed 22,249,472 bytes allocated; **df available increased 22,216,704 bytes**, both JSON source SHA256 and legacy completion ledger SHA256 unchanged.
- First strict systemd oneshot, confirmed via journal after the remote caller timed out: **48 further CSV removed, 866,627,584 allocated bytes, errors=0, Result=success, ExecMainStatus=0**. The user-facing remote command timed out at 130 seconds, while the systemd unit completed normally in ~2min12s.
- Source PR #1870 raised only systemd memory guard to 1536MiB and timeout to 300s after first batch's rounded ~1GiB memory peak. The merged exact source unit was deployed and the **new separate timer enabled/active** on 1 November 2026 at 12:23:23 CET. First timer trigger was immediately due under OnBootSec=10min; subsequent automatic receipts must be observed separately. Old destructive housekeeping stayed inactive.
- First automatically triggered timer run (1 Nov 12:23:25 CET) completed successfully at 12:24:18 CET, removing an additional **48 derived CSV** with **350,511,104 allocated file bytes**, errors=0; wall time ~52s, 659.9MiB peak memory. Timer active/waiting with next scheduled 12:39:04 CET (18:39:04 WIB).
- Initial manual canary + strict systemd one-shot + first fully automatic timer: **98 verified derived CSV exports** removed, summed **1,239,388,160 allocated file bytes**; JSON, JSONL, READY, ledger, canonical S8 and active code unchanged. This is NOT blanket deletion of legacy run directories and not an offsite backup.

## Safety boundary / urgent follow-up
The ~5GB code-worktree/release cleanup is a one-time operational reclaim, NOT automatically scheduled; this avoids unattended removal of code snapshot/rollback resources without reviewed safe cleanup automation. Existing disposable scratch retention and canonical S8 derived CSV timer remain active independently. Legacy derived CSV cleanup is separately scheduled only after strict service acceptance.

Remaining critical concern: even a 5GB gain is not enough against continuing 8–10GiB/day canonical S8 raw discovery growth. S8 compact JSON/CSV opt-ins are under corrected immutable release natural-cycle validation; JSONL/archive-aware readers, independent restore and bounded retention still need development. DO NOT solve by deleting source JSON/JSONL, S8 run directories, research audit evidence or P012B restore checkpoints without the full producer/owner/backup/restore contract.

## Recovery notes
Original Git commit SHAs and branches were not deleted, so removed clean worktrees can be recreated from Git. Removed release directories may be rebuilt from merged source and pinned dependency environment, but removing a release is NOT an instantaneous runtime rollback; only unreferenced releases were eligible. Deleted derived CSV can be regenerated only from preserved JSON using the exact pinned scanner flatten_for_csv; simply disabling a cleaner does not recreate it. Active immutable S8 service configuration and all backup/evidence files remain untouched.
