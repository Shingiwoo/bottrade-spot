# Capital Rotation: verified event archive COPY v1 — 22 Oct 2026

**Change ID:** SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1_20261022
**Scope:** Capital Rotation analytics event journal ONLY, no trading authority.
**Status:** SOURCE / OPERATOR REVIEW. Not deployed to production or scheduled.

## Why

Original Capital Rotation `events.jsonl` is ~3.69 billion bytes
(~3.44 GiB), growing by append-only writes from
`scripts/spot_v4_capital_rotation_shadow_v1.py`. Existing Web candidate
history reads a separate fixed allowlist of other event journals.
External consumers of Capital Rotation history have not been proven compatible
with renaming or truncating the active file.

Therefore *do not* rename, truncate, unlink or logrotate the live journal yet.

## What the new code does

- Default invocation is **read-only preview**, including available disk gate.
- Copy one bounded, completed-line segment of the original journal into
  `event_archive_copy_v1/events-<start>-<end>.jsonl.gz` (max 256 MiB per
  approved invocation, default 64 MiB).
- SHA-256 verify source bytes and compressed bytes, round-trip decompress and
  verify every line is a JSON object before writing an atomic manifest.
- Persist sequential `start/end` byte offsets, record count, stable source
  inode/device and prior archive checksum for restart continuity.
- Permit new events to be appended while the snapshot copy occurs. Before
  committing, compare the stable source segment again. Fail closed if old
  bytes changed, the source was replaced, or the target already exists.
- Use mode 0600 for new archival artifacts and 0700 for archive directory.
- Leave original `events.jsonl` and original producers/readers untouched.
  This produces **no reclaimed disk**. It is a prerequisite, not a claim
  of completed storage rotation.

## Resource and authorization boundary

- **Minimum disk free 130 GiB.** With observed 121.534 GiB free, production
  archive execution must remain HOLD, because another copy adds disk usage.
- `--execute` requires explicit `--ack-copy-only` and
  `--approved-source-sha`. The SHA is an audit label, not a trusted
  proof by itself; source integrity and operational approval must come
  from the independent exact-SHA release process.
- No root/systemd cron, no writer replacement, no external download, no
  market data modifications, and no order/READY/PAPER/BE/Telegram side effects.
- A crash after an archive file is created but before manifest commit leaves
  an untracked output and **fails closed** on next run. Never auto-delete
  or silently overwrite that orphan.
- Preview is safe to run against the real state directory; **do not run the
  execute option against production** until a reviewed operator authorizes it.

## Read-only preview

```bash
python3 -I scripts/spot_v4_capital_rotation_event_archive_v1.py \
  --state-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1
```

## Remaining steps before real storage rotation

1. Inventory ALL readers, including external pipelines and runbooks, and
   implement merged archive+live replay compatibility with source-order
   correctness and checksum verification.
2. Add cooperative exclusive writer/rotator lock and lock-acquisition
   rehearsal for original Capital Rotation shadow writer; preserve state
   and event ordering across crash/restart.
3. After isolated replay and exact-SHA approval, rotate active journal
   using atomic rename / new active inode under the shared lock. Verify
   every archived line can be recovered through the reader.
4. Only then approve deletion of **verified detached** uncompressed
   segments after retention expiry, with independent backup. Never
   truncate/delete an active log.
5. Keep >=120 days of normalized 1H/D1 bars; do not prune archived OHLCV.

This tool deliberately does **not** grant permission to run a market-history
writer. Capital Rotation original D1 recovery gate remains separate, with
`execution_allowed=false` until independently approved.

## Acceptance and production preview evidence (22 Oct 2026)

- On isolated SentinelX VPS branch, `tests/test_spot_v4_capital_rotation_event_archive_v1.py`: **9 passed**.
- All available Capital Rotation/D1 suites on this source: **340 passed,
  39 subtests passed, 1 skipped, 0 failed**. Canonical governance PASS.
- The unrelated existing Web asset-version test originally expected JS v6
  while current canonical HTML points to JS v8. The regression assertion was
  aligned to v8 in this source branch before final acceptance.
- Actual production preview: source **3,688,678,590 bytes**, proposed first
  completed-line segment end offset **67,108,688**, free disk **120.756 GiB**,
  `eligible=false`, reason **DISK_FREE_BELOW_130_GIB**.
- Later read-only disk inspection showed ~121 GiB available; all checked
  /mnt/spot ext/backup and runtime data reside on the **same /dev/sda1**
  filesystem. Relocating archived bytes inside this filesystem will not
  resolve the free-space gate.
- Inventory only (no cleanup): /mnt/spot/ext/tmp ~3.5 GiB, Spot backups
  ~1.7 GiB, runtime research ~23 GiB, including the active event log.
  Some subtrees are inaccessible to the SentinelX OS user. No unowned,
  frozen, or externally referenced artifact was deleted.
- The 130 GiB threshold would require reclaiming **at least about 9 GiB**
  given ~121 GiB available, plus headroom for the next archive copy.
  Cleanup, backup, and retention need separate evidence and authorization.

**Important:** no production archive copy was written; production event log,
canonical OHLCV, research writer, Web, market decisions and service schedules
were not modified.

## Full-chain integrity audit and concurrent copy protection

The copy-only module now provides `--verify-all`. This **read-only** command
checks every manifest segment in order, recalculates SHA-256 on compressed
bytes, decompresses every gzip, compares uncompressed lengths and hashes, and
matches each segment to the same byte range of the active original file.
Appending new events after an archived segment remains supported. The audit
does not create or change data.

The archive copy executor also takes an advisory `flock` on
`event_archive_copy_v1/.copy.lock` with nonblocking acquisition. It retries
the data-root preview inside the lock and refuses overlapping archive-copy
runs. This lock coordinates *only new archive-copy invocations*; the **original
Capital Rotation shadow writer has not adopted the lock**, so this must
**not** be used to justify truncation, active-file rename, or log rotation.

A crashed copy leaving an untracked gzip or temporary artifact now blocks
new copy runs with `UNTRACKED_ARCHIVE_REQUIRES_OPERATOR_REVIEW`. Review and
reconcile the file and manifest explicitly; do not auto-delete it. A full
audit covers previous segments, whereas a normal incremental preview only
checks the final manifest segment for speed.

Read-only audit:

```bash
python3 -I scripts/spot_v4_capital_rotation_event_archive_v1.py \
  --state-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1 \
  --verify-all
```

Without any archived segments, `--verify-all` reports a valid empty chain,
**not** a successful retention/rotation deployment. Neither this command nor
the default preview needs permission to mutate the original log.

## Shadow event-writer serialization (source candidate 22 Oct)

The Capital Rotation research shadow writer now creates a private 0600
.events-writer.lock and uses a nonblocking advisory exclusive flock
around the entire read-prior / append-transitions / atomic-state-update
cycle. A concurrent invocation fails closed with
CAPITAL_ROTATION_EVENT_WRITER_BUSY instead of racing event or state writes.
Symlinked root directories and lock files are rejected.

This is distinct from the archive copier's .copy.lock. Copy-only runs
are safe under ordinary append activity due to byte-range verification,
but neither lock constitutes a production-ready lock protocol for
renaming/truncating the active journal. A future true rotator MUST take
the same event-writer lock, and all active producers must first have
the reviewed version deployed with lock acquisition verified.

The new writer lock is not deployed to the original production writer.
No active log or state has been renamed, truncated or rotated.
