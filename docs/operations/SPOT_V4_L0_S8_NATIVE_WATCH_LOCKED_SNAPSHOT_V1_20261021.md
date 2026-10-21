# L0/S8 Native WATCH — Owner-Locked Ledger Snapshot v1 (source-only)

Date: 2026-10-21 WIB. Change ID: `SPOT_V4_L0_S8_NATIVE_WATCH_LOCKED_SNAPSHOT_V1`.
Owner: existing Unified BS Opportunity writer / S8 WATCH. **Snapshot tooling only; not a production restore.**

**Post-merge update (2026-10-21):** the root-only snapshot was actually taken,
independently checked, and restored into a disposable root-private directory
using the original WATCH chain validator: **1,182/1,182 receipts PASS,
32,832,089 bytes PASS**. See the auditable root-result receipt
`SPOT_V4_L0_S8_NATIVE_WATCH_REAL_ROOT_REPLAY_20261021.md`. Full Unified BS
rollback and v1.1 release remain HOLD.


## Scope

The active owner `scripts/spot_v4_unified_opportunity_v1.py` serializes
Native WATCH writes and ledger rotation with exclusive `flock` on
`research/spot_v4_unified_opportunity_v1/.stage_provenance.lock`.
Native WATCH archives are immutable numbered JSONL segments; the active
segment is atomically replaced during append.

A separate, root-only copy operator now has one narrowly defined responsibility:
**take a consistent byte snapshot of the native WATCH ledger chain**, including
all numbered archive files and the active JSONL, using a nonblocking *shared*
lock on that same existing lock inode. It does not stop systemd or copy any
other subsystem state. The owner cannot write concurrently while the shared
lock is held. The operator aborts if the lock is busy; it does not wait on or
steal a writer lock. The copy loop has a 5-second best-effort deadline (not
a hard upper bound on blocking I/O), a per-file 8,000,000-byte ceiling and
160-MB total ceiling.

Under that lock, it writes new mode-0600 private files to an exclusively
allocated directory under the already root-owned mode-0700
`/mnt/spot/research/ops_audit_receipts/root/staging/`.
After releasing the lock it verifies copied byte hashes and every receipt
checksum / duplicate identity in the archive-plus-active chain and writes
a private manifest (never a public dump of ledger contents). A receipt SHA
is an integrity checksum, **not proof of external cryptographic authenticity**.

A source or active-file symlink, unexpected archive gap, missing owner lock,
incomplete record, changed inode, concurrent owner or other integrity problem
fails closed. If a failure occurs after creating a destination directory,
any incomplete private material has NO success manifest and must never be
treated as a restore point. There is no production ledger restoration,
truncation, replacement, new generation, Telegram send, order or Web writer
interaction.

## Current observed data and acceptance

On the connected VPS, the existing root-owned WATCH ledger comprises four
private numbered archive files and one actively evolving JSONL, all mode 0600,
and the real owner lock exists as mode-0600 root-owned inode.

New code:
- `scripts/ops/spot_v4_l0_s8_native_watch_locked_snapshot_v1.py`
- `tests/test_spot_v4_l0_s8_native_watch_locked_snapshot_v1.py`

Non-root staging QA:
- 13/13 hermetic pytest fixture checks PASS (including held writer lock,
  archive gaps, symlink, incomplete row, tampered or duplicate receipt,
  lock budget, private backup permissions and byte parity).
- Real non-root *preflight* observed 4 archive names and active filename,
  returning `HOLD_ROOT_OPERATOR_COPY_NOT_EXECUTED` by design.
- At the original source-only PR #1426 stage, no production data were opened;
  the subsequent explicitly authorized root-only operation is recorded in
  `SPOT_V4_L0_S8_NATIVE_WATCH_REAL_ROOT_REPLAY_20261021.md`.
  No production ledger was modified.

## Root operator follow-up — completed for the native ledger only

The owner supplied explicit root authorization and the exact reviewed code
from Git merge `95f7c8e3d203fa68fb33e75296fa0cb530ea6ce5` was validated by
SHA256 before the root operator ran. SentinelX `sudo` was subsequently
confirmed operational (UID 0), and an independent root read of the private
snapshot plus a full isolated replay of the real Native WATCH chain **PASS**.

The exact outcomes, private snapshot identity, validator provenance and
hard limitations are in
`SPOT_V4_L0_S8_NATIVE_WATCH_REAL_ROOT_REPLAY_20261021.md`.
No second snapshot operation or systemd modification is required by this
documentation correction.

Even after the operator produces a `PASS_NATIVE_WATCH_ONLY_LOCKED_SNAPSHOT`,
it means **Native WATCH ledger chain only**, not a complete rollback
checkpoint for Unified BS. A real transactional recovery still requires
all mutable producer/sidecar state at a verified quiescent epoch, service
fragments and effective drop-ins, producer/reader/release pointers,
ownership/modes/xattrs, Telegram/dedup and append-only event reconciliation,
plus independently tested isolated restore and no double-writer continuity.

## Hard blockers unchanged

- Native WATCH v1.1 executable release has not been approved or staged under
  `/opt`. Original schema 1.0.0 owner remains active.
- Existing Unified BS `User=root`, `PrivateNetwork=no`, no `IPAddressDeny=any`,
  `RestrictAddressFamilies=~`; a nonroot AF_UNIX-only broker + signed-order
  incapability has NOT been proven.
- Native Web 8877 dual-schema reader FIRST; Webanalisa 8866 disabled.
- No production rollback rehearsal, S8 source/venv/cutover approval,
  trading changes, actual Binance orders, or deployment authorization.

Reference: `SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md`,
`SPOT_V4_S8_LIVE_ORDER_OS_BOUNDARY_AND_TRANSACTIONAL_ROLLBACK_20261011.md`,
`SPOT_V4_L0_S8_WATCH_V11_ISOLATED_ROLLBACK_REHEARSAL_20261021.md`.

**Verdict: SOURCE/TEST PASS, NATIVE REAL CAPTURE PASS, NATIVE ISOLATED
REPLAY PASS; FULL UNIFIED BS PRODUCTION RESTORE UNTESTED; L0/S8 DEPLOYMENT
HOLD; L2 PARTIAL.**
