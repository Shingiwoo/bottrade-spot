# S8 P0.8 — Canonical Signal Dev, generation and protected Micro state authority (2026-10-11)

**Status: READ-ONLY SOURCE/RUNTIME RECONCILIATION / ROOT PROTECTED AUDIT PENDING / NO PRODUCTION BACKUP, FREEZE, QUARANTINE OR S8 CUTOVER.**

Git baseline at start: `9cef339d04954a7dee30c4b3009a7d02a95c41d2`. Reference: S8 P0.7 document `docs/operations/SPOT_V4_S8_P07_SNAPSHOT_CAPACITY_RESTORE_COVERAGE_20261011.md`. Earlier P0.7 budget estimate fits available storage, but remains incomplete because of missing legacy roots and protected Micro visibility.

## Canonical source evidence, not guesses from directory names

| Category | Source-backed location | Observed on VPS | Recovery interpretation |
|---|---|---|---|
| Canonical Signal Dev message delivery/lifecycle state | `scripts/spot_v4_canonical_signal_dev_paper_v1.py::_messages_path` → `research/spot_v4_signal_dev_paper_v1/telegram/messages.json` | Exists, 527,187 bytes, UID0 | Include as state recovery input; do not expose message payload |
| Public stable signal-ID assignments | `_public_id_state_path` → `research/spot_v4_signal_dev_paper_v1/telegram/public_signal_ids_v1.json` | Exists, 220,374 bytes, UID0 | Include to prevent post-restore ID reuse/collisions |
| Explicit Telegram destination route | `_route_path` → `research/spot_v4_signal_dev_paper_v1/telegram/route.json` | Exists, 232 bytes, UID0 | Include as sensitive metadata, private backup only |
| Legacy Signal Dev migration fallback | `LEGACY_SIGNAL_DEV_ROOT` → `/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram/{route.json,public_signal_ids_dev_v1.json}` | Both exist (175 and 36,605 bytes) | Historical migration source; assess whether still read before retire |
| Separate legacy multi-strategy PAPER Telegram episode mapping | `scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py` → `research/spot_v4_multi_strategy_paper_v1/telegram_messages.json` | Exists, 789,260 bytes | Separate paper lifecycle state; not interchangeable with Signal Dev |
| Generation-request default state root | `scripts/spot_v4_sonar_generation_request_v1.py::DEFAULT_STATE_ROOT` → `research/spot_v4_sonar_canonical_generation_bridge_v1` | **MISSING** | Code still declares default; requires owner activation/scheduling evidence to classify as dormant or required |
| Old S8 inventory Telegram root | `research/spot_v4_telegram_signal_lifecycle_v2` | **MISSING** | A historical inventory name; canonical Signal Dev code instead uses a `telegram/` subdirectory. Do not create the absent directory speculatively or mark all Telegram data lost |
| S8 protected Micro Sonar | `scripts/spot_v4_s8_hotpath_opt_in_v1.py::PROTECTED_MICRO_STATE_ROOT` → `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` | Root directory exists, UID0; `latest.json` raises **PermissionError** to UID994 | Must be verified by operator root *metadata only*, retain UID980 boundary. Never change ACL merely to satisfy scanner |

**Limit:** existence/mtime and source markers establish intended storage paths, **not** complete transitive writer ownership, atomicity, current freshness, actual Telegram delivery safety or complete restore coverage. Canonical Telegram delivery also may use historical migration fallback. All file content (including route and messages) was deliberately not read.

## Source-only diagnostic and receipt

`scripts/ops/spot_v4_s8_p08_canonical_state_path_authority_readonly_v1.py` reads four Git source Python files for exact structural string anchors, then performs bounded `lstat()` on a ten-entry allowlist. It never opens production state payloads or exposes IDs/tokens/messages, never calls systemctl, and never mutates active state. It is **nonroot only**; CLI flags are blocked; every run exits 4 with NO-GO. Two-pass metadata fingerprint is diagnostic, not writer-freeze proof.

After correcting a source marker to match the multi-strategy paper root inside an absolute Path literal, **12/12** fixture tests passed and live source anchors were all present. Nonroot read-only live receipt: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p08_state_authority_readonly_20261011.json`, SHA256 `5d74d25d82401218b2cc210bdf7c59ec68bc14f684d6a3238077426b50fea2de`. Live result at 11:55 UTC: two-pass stable, Signal Dev message/public-ID/route metadata all present, default generation bridge absent, protected Micro latest inaccessible. This receipt is NOT a backup.

## Operator-only protected metadata audit — not executed in this session

Use trusted system `stat` binaries with `sudo`, **no script from UID994 storage as root**. Collect only path type/owner/permission/file size and inode/dev. Do not print contents of any JSON, account IDs or route tokens. Operator may use:

```bash
sudo stat -c 'TYPE=%F UID=%u GID=%g MODE=%a DEVICE=%d INODE=%i SIZE=%s' /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1 /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json
```

Never recursively chmod/chown/ACL-change the protected root. UID980 writer can require a root-controlled boundary that UID994 intentionally cannot traverse.

## Remaining go/no-go gates

1. **Active generation-request owner:** verify whether the generation bridge default state is actually invoked by a running scheduler or sidecar; missing default root cannot be auto-retired or made mandatory without evidence.
2. **Protected Micro Sonar:** obtain root metadata evidence and owner/UID980 access-boundary attestation. If contents need backup, use a separately reviewed root-private consistent snapshot procedure, not the nonroot P0.8 diagnostic.
3. **Complete backup graph:** correlate actual Signal Dev root, its Telegram paths, relevant legacy migration inputs, independent multi-strategy PAPER store, generation/state/ledger roots, protected Micro and other dedup sources, including non-Spot writers.
4. **Controlled drain and restore:** acquire a complete writer/scheduler ownership receipt, exact timer state rollback, quiesced state/ledger/dedup hash snapshot and independently rehearsed restore before any historic Sonar `.tmp` quarantine. A transient zero FD count or successful fixture-only restore is insufficient.

**P08_PRODUCTION_FREEZE=NO; BACKUP_COVERAGE_COMPLETE=NO; PROTECTED_ROOT_ATTESTED=NO; REAL_RESTORE=NO; QUARANTINE=NO; S8_CUTOVER=NO_GO.**

## Postmerge source parity and runtime classification — 2026-10-11

- PR [#1111](https://github.com/Shingiwoo/bottrade-spot/pull/1111) MERGED at source SHA `1a02ed0aaea7ab02fb305c5005750db33cef484a`, tree `9085833e100c13abad35ac9bc807d4be4ab0c33d`. Original P0.8 Git baseline `9cef339d04954a7dee30c4b3009a7d02a95c41d2`; the merge base advanced independently to `c5be366d392dfad9442c6f626fddd97f972ce48d` through unrelated Macro W42 PR #1110. Exact merged SHA was revalidated against its real first parent.
- Exact PR head QA **583 passed, 1 deselected** (`test_internal_scanner_blob_is_pinned` known baseline stale-hash fixture). Exact merged source targeted P0.1–P0.8 plus Sonar **125/125 PASS**; canonical governance with genuine PR body PASS, docs sync PASS and diff check PASS; no paid hosted Actions.
- CRITICAL **SOURCE VS ACTIVE LEGACY**: Git and installed inert release `044de338...` include `spot_v4_canonical_signal_dev_paper_v1.py::_run_sonar_generation_request_sidecar()` and a call to it, with S8 source delegating to `spot_v4_sonar_generation_request_v1.py`; however the ACTUAL legacy `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_canonical_signal_dev_paper_v1.py` has **no matching function and no call**, and its legacy generation runner Python script is missing. Active service `ExecStart` still uses legacy Python. Therefore the missing `research/spot_v4_sonar_canonical_generation_bridge_v1` is **not proven an active-generation state loss in current legacy operations**. It is a **future S8 cutover activation, migration and backup coverage gap**, and must remain unapproved until independent S8 source/runtime attestation. Do not create the directory, force-enable the sidecar or make a runtime change now.
- Exact immutable-file SHA256 evidence: current legacy Signal Dev source `db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3`; inert S8 Signal Dev `c96912bae6abb7fa78e5aeaa712b0d6a047463b417d6ae2d6a5c6d0f6b6c78d8`; inert generation runner `bda48d359e725b23b61cd050aa457978c2d8aaa9f0a5c8e7cc4fabb0afbf3f8f`.
- Root protected-state metadata remains **PENDING**; UID994 cannot stat its `latest.json`, as expected by the strict UID980 access boundary. No root privileged script, service stop/restart, file migration, production snapshot, quarantine or S8 opt-in occurred.

FINAL_STATUS=P08_SOURCE_MAPPING_MERGED__QA_583_PASS_1_BASELINE_DESELECTED__MERGED_125_PASS__TELEGRAM_FILES_IDENTIFIED__LEGACY_GENERATION_CALLER_ABSENT__PROTECTED_MICRO_ROOT_PENDING__BACKUP_NO__QUARANTINE_NO__S8_NO_GO

## P0.9 operator root metadata + nonroot ACL update

The user subsequently provided root `stat` output for the protected Micro directory (`directory`, UID0:GID0, mode770, device2049) and `latest.json` (`regular`, UID980:GID974, mode660, size380927 bytes, device2049). Independent nonroot read-only parent and `getfacl` metadata confirmed root-owned 0755 ancestors, a root-owned protected directory with named `spotv4micro:rwx` / default ACL and no `other` permissions, and UID994 cannot traverse it. These values are **consistent with** the current Git `protected_micro_latest()` path contract. This resolves the **basic protected file metadata/access-policy classification** gap from P0.8, **NOT** actual data-content SHA, complete uid980 effective-I/O test, writer freeze or real backup/restore.

See `docs/operations/SPOT_V4_S8_P09_PROTECTED_MICRO_UID980_ACL_METADATA_ATTESTATION_20261011.md` for the exact reported stat values, source contract, ACL and remaining NO-GO gates. No change to existing protected ownership, ACLs, installed release or timer topology.
