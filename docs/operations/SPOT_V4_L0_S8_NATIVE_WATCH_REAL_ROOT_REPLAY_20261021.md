# L0/S8 — Native WATCH root checkpoint and isolated replay receipt (2026-10-21)

Evidence ID: `SPOT_V4_L0_S8_WATCH_REAL_NATIVE_LEDGER_REPLAY_20261021`  
Scope: **Native WATCH append-only ledger chain only**, not Unified BS transactional restore.  
Git provenance: operator merged by PR #1426, merge commit `95f7c8e3d203fa68fb33e75296fa0cb530ea6ce5`.

## 1. Verified root snapshot

The operator ran on the VPS as root with explicit native-only acknowledgment. Its
`sha256sum -c` matched the exact Git-pinned operator bytecode script SHA256
`1504ff8732f20bde4eed1d1959ecc53aec4e5bd1f57734cd257bf3ee942dfa48`.

- Snapshot UTC: **2026-10-21T13:41:58.446038+00:00**
- Protected path: `/mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-locked-native-only-e65ebibp/`
- Root private directory 0700, snapshot files/manifest 0600.
- Manifest: `NATIVE_ONLY_SNAPSHOT.json`
- Manifest SHA256: `96ed9b9dcbc2da323a3aff5e45ef618c2ebd46aa4bf9295e20726f7f1b73dcc5`
- Four immutable archive parts + one active JSONL; **5 files / 32,832,089 bytes**.
- **1,182 receipt IDs verified**, all per-receipt JSON integrity digests and
  cross-segment dedup checks PASS.
- Snapshot report `owner_lock_acquired=true`,
  `ledger_production_modified=false`, `service_modified=false`,
  `orders_created=false`.
- Manifest is a point-in-time Native WATCH-only state, not a signature proving
  external data provenance or proof of quiescent state for every BS writer.

An independent SentinelX root read verified the copied file sizes, 5 SHA256
digests, owner/mode, line termination, JSON receipt hashes, and global
uniqueness. Result:
`PASS_INDEPENDENT_ROOT_READ_ONLY_MANIFEST_AND_RECEIPTS`.

## 2. Actual isolated replay from real snapshot — PASS

A separate root-scoped, temporary **0700** destination under the protected
staging parent was created. Five files were reproduced using no-follow
source reads, exclusive destination creates, 0600 modes and fsync, with
byte-for-byte SHA and length parity. The restored chain was then evaluated
with the repository's **existing Native WATCH validator**
`screener_v33/spot_v4/native_watch_ledger_rotation_v1.py`.

Validator was imported from the immutable, original release at
`/opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d/app/screener_v33/spot_v4/native_watch_ledger_rotation_v1.py`.
Its SHA256 `e12dfe7c2de257e07cdfaff0282151475a600b7f50a81be209b91f2a5c2c2f1c`
was matched independently against the same file at Git merge commit
`95f7c8e3d203fa68fb33e75296fa0cb530ea6ce5`.

Actual replay output:

| Field | Verified value |
|---|---|
| Result | `PASS_ROOT_ISOLATED_RESTORE_NATIVE_WATCH_REAL_SNAPSHOT` |
| Restored files | 5 |
| Restored bytes | 32,832,089 |
| Receipt IDs | 1,182 |
| Archive segments | 4 |
| Active receipt rows | 32 |
| Pending split | false |
| Source manifest SHA256 | `96ed9b9dcbc2da323a3aff5e45ef618c2ebd46aa4bf9295e20726f7f1b73dcc5` |
| Producer mutation | false |
| Production restore attempted | false |
| Systemd change | false |
| WATCH v1.1 cutover authorized | false |

The replay destination was removed immediately after validation, with no
live ledger path replaced. The protected original snapshot remains intact.
There was an initial harmless validator-path lookup failure before the
correct `release/app/` path was resolved; it occurred **before** any replay
directory creation or ledger write.

## 3. Service continuity and limits

Observed at verification: `spot-v4-unified-bs-v1.timer` ACTIVE,
`spot-v4-canonical-signal-dev-paper-v1.timer` ACTIVE,
`fresh-rotation-web.service` ACTIVE; legacy `webanalisa.service` INACTIVE.
No restart, stop, release pointer change, Telegram or Binance transaction
was executed by this test.

**PASS now means a real Native WATCH-only ledger snapshot can be copied into
private isolation and validated.** It does **not** assert that a complete
BS state, external sidecar, stage receipts, event journal, Web view, Telegram
dedup, complete service/drop-in inventory or downstream side effects can be
rolled back coherently.

Remaining L0/S8 blockers:
- A coherent multi-writer transactional checkpoint and *complete* isolated
  restore rehearsal, including event/consumer continuity, are **untested**.
- Unified BS root runtime and current network permissions are not demonstrated
  to prevent network order submission. Nonroot AF_UNIX-only proof and
  `IPAddressDeny` controls remain **HOLD**.
- Source/venv exact admission, signed-order incapability, Web 8877 dual-schema
  reader-first and candidate WATCH v1.1 cutover remain **HOLD**.
- No production recovery, LIVE or BE authorization is inferred from this QA.

**Verdict: Native ledger real snapshot PASS; Native isolated replay PASS;
complete production recovery HOLD; L0/S8 deployment HOLD; L2 PARTIAL.**

Reference: `docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_LOCKED_SNAPSHOT_V1_20261021.md`,
`docs/operations/SPOT_V4_L0_S8_WATCH_V11_ISOLATED_ROLLBACK_REHEARSAL_20261021.md`.
