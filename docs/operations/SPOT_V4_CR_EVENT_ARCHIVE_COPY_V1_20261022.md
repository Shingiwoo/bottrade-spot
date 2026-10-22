# Capital Rotation: verified event archive COPY v1 — 22 Oct 2026

**Change ID:** SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1_20261022
**Scope:** Capital Rotation analytics event journal ONLY, no trading authority.
**Status:** SOURCE / OPERATOR REVIEW. Not deployed to production or scheduled.

## Why

Original Capital Rotation \`events.jsonl\` is ~3.69 billion bytes
(~3.44 GiB), growing by append-only writes from
\`scripts/spot_v4_capital_rotation_shadow_v1.py\`. Existing Web candidate
history reads a separate fixed allowlist of other event journals.
External consumers of Capital Rotation history have not been proven compatible
with renaming or truncating the active file.

Therefore *do not* rename, truncate, unlink or logrotate the live journal yet.

## What the new code does

- Default invocation is **read-only preview**, including available disk gate.
- Copy one bounded, completed-line segment of the original journal into
  \`event_archive_copy_v1/events-<start>-<end>.jsonl.gz\` (max 256 MiB per
  approved invocation, default 64 MiB).
- SHA-256 verify source bytes and compressed bytes, round-trip decompress and
  verify every line is a JSON object before writing an atomic manifest.
- Persist sequential \`start/end\` byte offsets, record count, stable source
  inode/device and prior archive checksum for restart continuity.
- Permit new events to be appended while the snapshot copy occurs. Before
  committing, compare the stable source segment again. Fail closed if old
  bytes changed, the source was replaced, or the target already exists.
- Use mode 0600 for new archival artifacts and 0700 for archive directory.
- Leave original \`events.jsonl\` and original producers/readers untouched.
  This produces **no reclaimed disk**. It is a prerequisite, not a claim
  of completed storage rotation.

## Resource and authorization boundary

- **Minimum disk free 130 GiB.** With observed 121.534 GiB free, production
  archive execution must remain HOLD, because another copy adds disk usage.
- \`--execute\` requires explicit \`--ack-copy-only\` and
  \`--approved-source-sha\`. The SHA is an audit label, not a trusted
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

\`\`\`bash
python3 -I scripts/spot_v4_capital_rotation_event_archive_v1.py \
  --state-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1
\`\`\`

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
\`execution_allowed=false\` until independently approved.
