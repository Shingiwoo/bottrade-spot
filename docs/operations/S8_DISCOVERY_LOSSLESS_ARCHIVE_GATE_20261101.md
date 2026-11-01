# S8 discovery — Lossless independent-volume archive gate (1 November 2026)

STATUS: SOURCE_TESTED / PRODUCTION_ARCHIVE_NO_GO / RAW_DISCOVERY_UNCHANGED / RETENTION_NOT_ENABLED.

## Design and scope
New standalone source scripts/ops/spot_v4_s8_discovery_archive_v1.py. It does not modify BS producer, M21 READY, PAPER, Telegram, BE/LIVE, Web, existing timers or the legacy housekeeping script. Existing S8 creates 73–82 uncompressed discovery run folders per day (~8–10 GiB/day). Source investigations and gzip compression ratios are in S5_DISCOVERY_GROWTH_ROOT_CAUSE_20261101.md.

## Implemented lossless archiver
- Requires EXACT canonical S8 discovery root, no arbitrary production source paths. CLI default performs metadata-only preflight. Only explicit --execute can write archives.
- Allows at most two completed runs per invocation, older than seven days, always protecting at least the latest 24 run directories. Flat regular files only; symlinks, hardlinks, nested/special files, cross-device objects, malformed run names or sizes over bounds fail closed. Maximum 64 files, 400MiB/run, 128MiB/file.
- Archive destination must itself be a real independent mountpoint on a different device number from source. Does NOT accept a different directory on /dev/sda1, even /mnt/spot/backup.
- Root user cannot execute archive writes; run as spotv4bs UID, canonical source owner. Validates source inode, timestamp and size against preflight.
- Streaming gzip level 1 + tar archive, SHA256 per archive member and archive file, round-trip extraction streamed into hash verification, root and per-run manifest. No extraction to live source. Existing complete archive/manifest pairs must verify or fail closed, and are not overwritten.
- Archive verification mode --verify-run verifies exact archive bytes and member SHA256 from independent destination without needing source. These checks prove byte-level integrity, NOT full ledger/dedup/M21 historical replay.
- Production source files are never renamed, rewritten or deleted, archive writes only to specified independently mounted destination; no automatic timer activation and no garbage collection.

## Live VPS blocker
At ~10:12 CET Nov 1, /dev/sda1 ~387GB total, ~360GB used, ~28GB available, 93%. findmnt reveals only one primary data filesystem: canonical discovery and /mnt/spot/backup are BOTH on /dev/sda1. No separate verified destination and full discovery restore exist. Running additional gzip on the same 93%-full source disk would worsen headroom.

Nonroot production preflight outcome:
NO_GO_DESTINATION_NOT_INDEPENDENT; archive_created=false; source_deleted=false.

## Required next gates
1. Attach a truly independent block device or off-host mounted storage, verify SOURCE and TARGET with findmnt -T, df, stat device IDs, and backup retention/durability; do not format unknown devices or treat mkdir on /mnt as a new volume.
2. Ensure destination mount is writable by spotv4bs with tight ACLs. Perform a bounded --execute trial of 1 completed run and independently re-run --verify-run.
3. Restore original member files in an isolated destination; verify actual continuity of read-only historical scanner/replay, READY/PAPER consumer references and per-run provenance. Existing raw consumers include spot_continuation_rearm_research_v1.py and spot_paper_signal_sidecar_v1.py.
4. Add archive-aware readers or a verified explicit isolated restore workflow, build complete reader/reference inventory, and prove independent coherent backup plus full restore including lineage/ledger/dedup before considering original deletion.
5. Enable a separately approved S8-owned bounded retention service only after all checks. Never enable the legacy destructive spot-v4-storage-housekeeping.timer for S8, never delete by raw age and never change trading authority to free disk.

## Runbook after an independent mount exists
- Default metadata-only preflight:
  runuser -u spotv4bs -- /usr/bin/python3 /usr/local/libexec/spot-v4-s8-discovery-archive-v1.py --destination /path/to/independent/mount
- Explicit archive (NO source deletion):
  runuser -u spotv4bs -- /usr/bin/python3 /usr/local/libexec/spot-v4-s8-discovery-archive-v1.py --destination /path/to/independent/mount --max-runs 1 --execute
- Verify byte-level restore:
  runuser -u spotv4bs -- /usr/bin/python3 /usr/local/libexec/spot-v4-s8-discovery-archive-v1.py --destination /path/to/independent/mount --verify-run run_YYYYMMDDTHHMMSSZ

No actual archive run was authorized on production at document creation; above is a future controlled execution gate. Do not confuse an archive copy with reclaimed disk bytes.

## Failure handling and rollback
Standalone opt-in module; do not run --execute without external mount. An error never removes or overwrites raw source. Partial staging files only within target can be cleaned; completed archive/manifest artifacts are never auto-deleted. Rollback simply stops invocation and removes standalone archiver from /usr/local/libexec after confirming it is unused. No service restart or systemd alteration required.

## Production standalone installation and NO-GO confirmation
- PR #1859 merged Git main at SHA 111d7bfb0dd6daeff51de7108d63f7dc8449b6bf.
- Exact reviewed script installed under /usr/local/libexec/spot-v4-s8-discovery-archive-v1.py as root:root mode 0555, bytewise identical to merged source. NO systemd timer or service activation; script is manual and inert between invocations.
- Production fixture tests re-run: **7/7 PASS**, cross-session S5 metadata tests **5/5 PASS**, 12 total focused tests.
- CLI as root with --execute: exit4, NO_GO_EXECUTION_OWNER; no source/archive changes.
- CLI as spotv4bs with --destination /mnt/spot/backup: exit4, NO_GO_DESTINATION_NOT_INDEPENDENT, archive_created=false, source_deleted=false. This is a valid, required safety gate.
- BS PID and Web PID unchanged by installation; Web continued active (PID 2653398), no restart, S8 producer continued natural generation.
- Disk on 1 November at VPS 10:22 CET: **94%** root use, ~27GB available (previous 93%/~28GB). Monitoring alone does not reclaim storage. Source archiving was NOT run because destination was not independent. No original run files were modified or deleted.
- Next execution prerequisite is external block volume/off-host mounted storage, correctly owned, and isolated archive restore plus consumer migration. No cloud-provider volume was provisioned or mounted in this session, and none can be assumed to exist based on /mnt naming.
