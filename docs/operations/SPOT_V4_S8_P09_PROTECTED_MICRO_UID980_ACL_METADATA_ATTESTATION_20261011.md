# S8 P0.9 — Protected Micro Sonar UID980 metadata + ACL attestation

Date: **2026-10-11**. Change scope: **DOCUMENTATION-ONLY**, based on operator-provided root `stat` output plus fresh nonroot ACL/source observations. No source logic, state, timers or release changed.

Status: **DAC/ACL METADATA CONTRACT CONSISTENT / UID980 END-TO-END ACCESS NOT RETESTED / CONTENT INTEGRITY AND BACKUP-RESTORE PENDING / S8 PAPER NO-GO**.

## 1. Exact Git and active runtime provenance

- Baseline Git `main` when this session started: `ac75228480df767bee293a8fe2625b53fafd3a14` (after P0.8 postmerge documentation).
- Read `scripts/spot_v4_s8_hotpath_opt_in_v1.py::protected_micro_latest()` from the latest Git base. It requires every ancestor under `/opt` to be a root-owned directory with no group/other write bit; protected Micro root must be a root-owned directory, UID0/GID0 and no `other` permission; `latest.json`, when required, must be a regular file with owner UID0 or UID980 and no `other` permission.
- Installed exact root-owned release `044de338988050e0f7628f5c7be5e564e1ae98b1` remains inert (`ACTIVATED=NO`). Unified BS, Signal Dev PAPER and Storage Housekeeping timers remain active and legacy services reference the legacy Python environment. This metadata attestation does **not** activate or deploy the S8 source.

## 2. Operator-reported root `stat` results

User ran the provided root metadata-only `stat` command and supplied:

| Object | Type | UID:GID | Mode | Device | Inode | Size |
|---|---|---|---|---|---|---|
| `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` | directory | `0:0` | `770` | `2049` | `9066436` | `4096` bytes |
| `.../spot_v4_micro_sonar_observer_v1/latest.json` | regular file | `980:974` | `660` | `2049` | `9066438` | `380927` bytes |

These metadata values were transcribed from the **user-supplied result**; the private protected JSON was not accessible/read or independently rehashed using UID994. The result has no signed source receipt or independent immutable-file hash.

## 3. Independently observed nonroot boundaries

- Checked `/opt`, `/opt/bottrade-spot`, `/opt/bottrade-spot/state`: each directory UID0:GID0 and mode `0755`, device `2049`. Protected directory itself was visible to UID994 via `lstat`: owner UID0:GID0, mode `0770`, device `2049`, inode `9066436`. UID994's direct `lstat` of `latest.json` raised `PermissionError`, as expected from the access boundary.
- `getent passwd 980` resolved to `spotv4micro`; `getent group 974` resolved to `spotv4micro`. Account membership lookup returned group `spotv4micro` only (no root-group membership was established).
- Read-only `getfacl -cp` of protected directory returned `user::rwx`, `user:spotv4micro:rwx`, `group::---`, `mask::rwx`, `other::---` plus matching **default ACL** for UID980 (`default:user:spotv4micro:rwx`). Nonroot test `test -x` on protected directory returned `UID994_X_NO`.
- Mode `0770` here reflects a POSIX ACL mask: **it must not be interpreted as proof that all members of group `root` have rwx**. `group::---` specifically shows no group-object rights. The named UID980 ACL provides traverse/write for that writer while `other::---` excludes UID994 unless some other authorization exists. Existing staging G3 design intentionally maintains this separation.
- The file's reported UID980:GID974 mode `0660`, together with the source's accepted UID(0,980) and zero-other-bits rule, is **consistent** with the S8 protected latest-file contract. We did not inspect the file's own ACL or perform a fresh UID980 effective-access test, and therefore do **not** claim a complete kernel access or freshness attestation.

## 4. Scope of PASS and remaining gates

**PASS, limited to observed metadata:** the known root-controlled ancestors, protected-directory root ownership, user identity, directory ACL separation, user-supplied regular file owner/type/permission and same device match the repository's basic path-contract predicates.

**Not proved / intentionally untouched:**

- SHA256/content validity, completeness of JSON schema, freshness, writer PID or origin of `latest.json`, absence of transient writes during the observation, file ACL / extended attributes, verified UID980 `open()` access, active writer freeze.
- The ability to snapshot/restore protected Micro data with a consistent generation together with Signal Dev Telegram mapping, ledger, legacy migration inputs and other critical S8 state. P0.7 backup coverage remains incomplete.
- Actual production writer drain, SHA/content-hash-preserving snapshot, separate-location restore rehearsal, orphan quarantine and S8 PAPER cutover. All remain **NO-GO**.

**Important:** Do not run `chmod`, `chown`, `setfacl`, change UID980 membership, change live timer states or use an unsafe root script to make the check green. No permission repair is indicated by the observed evidence.

## 5. Next bounded step (not executed)

Use a separately authorized, source-pinned root-private **read-only** proof of file lstat and ACL plus the service's UID980 read/write policy (without printing protected payloads or credentials). Reconcile the existing G3 attestation receipts and SHA. Only after complete writer-owner mapping and coordinated maintenance freeze, implement a content-hash-based backup and independently rehearsed restore with separate source/target roots. Do not attempt quarantining the growing Sonar `.tmp` cohort based on this metadata result.

**FINAL_STATUS=P09_PROTECTED_METADATA_ACL_CONSISTENT__FILE_CONTENT_NOT_ATTESTED__BACKUP_RESTORE_NO__WRITER_FREEZE_NO__QUARANTINE_NO__S8_CUTOVER_NO_GO.**

## Postmerge QA / exact Git SHA (2026-10-11)

- PR [#1112](https://github.com/Shingiwoo/bottrade-spot/pull/1112) **MERGED** at exact documentation/source commit `24e66487a554237bce36a83b4524cd6611ab7860`, Git tree `6d01e31438f8bb795e79e5278aae946233deb657`; original Git base `ac75228480df767bee293a8fe2625b53fafd3a14`.
- Exact PR branch QA and exact merged SHA QA: **68/68 PASS** for protected hotpath, G3 Micro FAST handoff and P0.7/P0.8 metadata fixtures. Actual PR-body canonical governance PASS, documentation sync PASS and `git diff --check` PASS. PR was documentation-only (`MATERIAL_CHANGE=FALSE`), no paid GitHub Actions.
- The metadata attestation does not alter the protected file or independently verify SHA256 of its contents. `latest.json` root stat was user-reported; ACL/directory-parent observations were performed as UID994 read-only. No root script execution or privilege/ACL mutation by assistant.

FINAL_STATUS=P09_DOC_MERGED__ROOT_STAT_OPERATOR_EVIDENCE_CONSISTENT_WITH_GIT_CONTRACT__ACL_VERIFIED_READONLY__EXACT_MERGE_68_PASS__BACKUP_NO__REAL_RESTORE_NO__S8_PAPER_NO_GO

## P0.9b — Operator UID980 effective permission check (2026-10-11)

The operator subsequently ran the documented read-only `sudo -u spotv4micro test -r /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json` and `test -w` checks and supplied the exact result:

```text
UID980_READ_PERMISSION=PASS
UID980_WRITE_PERMISSION=PASS
```

**Scope note:** `UID980_TRAVERSE=PASS` was **not** included in the operator's supplied output. Do not assert that this separate test passed or failed; effective permissions reported by the two file checks do not establish complete service sandbox/path attestation.

**What this proves:** under the operator's effective UID980 (`spotv4micro`) context, both POSIX shell `test` checks reported readable and writable access to the existing `latest.json` pathname at the instant tested. These outcomes are consistent with the root `stat` (`latest.json` UID980:GID974 mode0660; protected directory UID0:GID0 mode0770), named/default ACL `user:spotv4micro:rwx`, and source contract `protected_micro_latest()`. They materially strengthen the P0.9 path-accessibility evidence without modifying the protected data.

**What this does NOT prove:** no file contents were read, no actual file bytes were written, no JSON structure/freshness, inode contents SHA256, file integrity, atomic snapshot, open/read/write lifecycle with the S8 service's full sandbox/namespace, writer drain, or independent production-equivalent restore was attested. Do not equate `test -w` with completion of a write transaction. This evidence is operator-supplied output, not an assistant-executed root operation.

Fresh UID994 read-only VPS observation on 2026-10-11 12:12 UTC reconfirmed the protected root owner/mode and that UID994 could not stat the latest file; all three key legacy timers were still active and the trusted `044de338...` S8 release remained inert. No permission changes, root code execution, service changes, production backup, or cleanup have been performed by the assistant.

**Updated narrow result:** `P09B_UID980_READ_PERMISSION_PASS__UID980_WRITE_PERMISSION_PASS__DAC_ACL_BOUNDARY_CONSISTENT__CONTENT_SHA_PENDING__BACKUP_RESTORE_NO__WRITERS_NOT_FROZEN__QUARANTINE_NO__S8_NO_GO`.
