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
