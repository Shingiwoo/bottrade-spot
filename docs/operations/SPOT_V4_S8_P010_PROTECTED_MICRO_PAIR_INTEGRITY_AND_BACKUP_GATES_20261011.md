# S8 P0.10 — Protected Micro paired-file integrity gate and backup/restore prerequisites

Date: 2026-10-11. **SOURCE-ONLY, ROOT OPERATOR READ-ONLY AUDIT PREPARED, NOT EXECUTED, S8 NO-GO.**
Change ID: `SPOT_V4_S8_P010_PROTECTED_MICRO_PAIRED_STATE_INTEGRITY_READONLY_V1`.
Owner: existing UID980 protected Micro Sonar state within the S8 rollback boundary; no new producer, timer, strategy, READY/PAPER/BE or LIVE execution authority.

## Evidence and exact source

- Initial Git main `3130805316ea020a4e3c0770f09ac2f733b94f95` (PR #1113 P0.9b). Active services still point to root-run legacy Python and three key Spot timers active. The immutable trusted source release `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1` remains inert, without S8 cutover.
- Operator P0.9 `stat`: protected root owner `0:0`, mode `0770`, device `2049`; `latest.json` UID980:GID974 mode `0660`, size 380,927 bytes, same device. Root ACL named and default user `spotv4micro:rwx` plus `other::---`. Operator P0.9b explicitly tested `UID980_READ=PASS`, `UID980_WRITE_PERMISSION=PASS` via `sudo -u spotv4micro test -r/-w`. These only prove effective permissions at test time, not file contents or full service I/O.
- Git `scripts/spot_v4_micro_sonar_observer_v1.py` writes both `latest.json` (snapshot) and `state.json` (continuing observer state), each with its own `.tmp` and atomic replace. The underlying `screener_v33/spot_v4/micro_sonar_observer_v1.py` defines `MODEL=SPOT_V4_MICRO_SONAR_OBSERVER_V1` and `SCHEMA_VERSION=1.0.0`; the state model is `SPOT_V4_MICRO_SONAR_OBSERVER_V1_STATE`. **Independent per-file atomic rename does not ensure the pair reflects the same generation.** A full recovery manifest must contain BOTH files plus generation linkage proof if relevant.

## New exact-SHA root-private diagnostic

Source: `scripts/ops/spot_v4_s8_p010_protected_micro_paired_state_integrity_root_readonly_v1.py`. Its executable MUST NOT be run as root from UID994-writable Git staging. Operator must install an exact SHA256-checked copy under a mode0700 private `/root` directory, use the immutable trusted release Python interpreter, and execute with an empty restricted environment.

- Root-only and argument-free; nonroot returns exit40, options exit42, all root runs return expected exit4, **never a green production GO**.
- Fixed allowlist `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/{latest.json,state.json}`; checks root-controlled ancestry, root-owned protected directory without `other` permissions, opens directory read-only `O_DIRECTORY|O_NOFOLLOW`, then opens file descriptors `O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK` and checks `fstat`, regular file type, no hardlink, UID0/UID980, no `other` permissions, same device, strictly positive bounded size <=16MiB.
- Within an open read-only descriptor, computes SHA256, parses JSON in memory, rejects malformed JSON/nonfinite numbers/duplicate keys, verifies expected `model`, `schema_version`, and an object-shaped `counts` in `latest.json`. Never outputs JSON payloads, account symbols, Telegram details, source strings, or exception message.
- Rechecks size/metadata during each read and repeats the whole two-file scan after one second. Reports *observed* hashes/byte sizes/metadata and `two_sample_metadata_and_sha_stable`; change between samples means blocked, while stability is **not** a writer-freeze attestation.
- Does not create backup or restore, control timers, write temp, alter protected permission, rename/delete files, launch orders or set cutover. The report explicitly keeps `writer_freeze_verified=false`, `state_and_ledger_backup_taken=false`, `snapshot_generation_atomicity_attested=false`, `independent_restore_passed=false`, `quarantine_authorized=false`, `s8_cutover_authorized=false` regardless of success.

## Synthetic tests and source safety

- New isolated pytest fixture covers pair hash/stability, changed file between scans, missing second file, missing counts, wrong model, malformed/duplicate/nonfinite JSON, symlink/hardlink, size limit, arbitrary filename, nonroot, CLI args and failure message sanitization. No live protected file is accessed in tests. The fixture uses permission `0660` to match the real protected DAC. Source and test QA run on exact Git SHA in VPS.

## Controlled backup/restore dependency graph (planning, NOT backup)

1. **Protected Micro pair:** exact two-file `latest.json`/`state.json` hash+inode+owner+generation evidence from operator root; a stable scan is not a consistent generation snapshot. UID980 producer needs coordinated natural drain when allowed.
2. **Signal Dev canonical state:** `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/` and nested `telegram/messages.json`, `public_signal_ids_v1.json`, `route.json` (all exist per P0.8); also its main ledger/events and any locks (determine exact authoritatively from source and user timers). Avoid treating Telegram route contents as public.
3. **Legacy migration + distinct paper lifecycle:** `/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram/` and `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1/telegram_messages.json`, as separate recovery sources. Their current owner/reader relevance must be classified before snapshot coverage is considered complete.
4. **Generation request:** exact S8 candidate/default `/research/spot_v4_sonar_canonical_generation_bridge_v1` remains missing, but the active legacy Signal Dev does NOT call generation-request sidecar, whereas inert S8 source does. This is a **pre-cutover activation/coverage** gap, not proven legacy production data loss.
5. **All other live state and ledger domains:** P0.7 read-only capacity planning showed ~1.49GB non-temp state and ~10.73GB temp, ~197.86GB free and an illustrative two-copy ~24.44GB budget, but its inventory was incomplete due to inaccessible protected files and historical missing roots; no production-safe backup allowlist exists yet.

### Required gates before any real snapshot or quarantine

Reconcile source/runtime owner graph with P0.6 root cron/cgroup receipt, find each actual writer and transitive scheduler, approve smallest timer pause, drain services and children naturally, verify repeated zero active writer and stable file handles, then create a consistent, independently verified per-file-hash backup manifest including Signal Dev ledger/dedup and UID980 pair in protected storage. Rehearse a **real copy's** restore to separate root-owned recovery space, verify integrity and safety and original timer-state restoration. Only then may a separate reviewed reversible stale-temp quarantine be considered. No live mode migration or orphan deletion now.

**FINAL_STATUS=P010_ROOT_HASH_JSON_GATE_SOURCE_ONLY__OPERATOR_ROOT_ATTESTATION_PENDING__PAIRED_GENERATION_NOT_ATTESTED__COHERENT_BACKUP_NO__RESTORE_NO__WRITER_FREEZE_NO__QUARANTINE_NO__S8_NO_GO.**

## Postmerge QA and operator packet — 2026-10-11

- PR #1116 merged source commit `adbad12f89a77437d914f69350739f47e64bdeb8` (tree `d90cab74af6408f15a4dc5e68b73739680eecfe9`), from base `3130805316ea020a4e3c0770f09ac2f733b94f95`.
- Scoped PR regression: **281 passed, 1 deselected** (unchanged baseline hash pin). Exact merged source targeted regression: **141/141 PASS**; governance, documentation sync, and diff checks PASS; no hosted GitHub Actions.
- Byte-matched root-operator source staged at `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p010_protected_micro_paired_state_root_readonly_operator_20261011.py`. SHA256 `27806215112da76bb856b89b1addafb66ec6ac72eecfc44aeb1ac150aa03725d`. Staged file is UID994 writable/untrusted for privileged execution; operator must copy to root-owned mode0700 private directory, verify copied hash, then run only this copy under root.
- Nonroot trial exit **40** `BLOCKED_ROOT_REQUIRED` as designed. No assistant root execution; root data integrity result still PENDING. Even expected root exit 4 never authorizes actual production snapshot/freeze/quarantine.

FINAL_STATUS=P010_MERGED__SOURCE_TEST_281_PASS_1_BASELINE_DESELECTED__EXACT_MERGE_141_PASS__ROOT_HASH_JSON_AUDIT_PENDING__NO_PRODUCTION_CHANGE__BACKUP_NOT_READY__S8_NO_GO

## 2026-10-11 12:38 UTC — independent recheck before root operator run

- Compared UID994-staged `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p010_protected_micro_paired_state_root_readonly_operator_20261011.py` byte-for-byte to source blob at exact merged application SHA `adbad12f89a77437d914f69350739f47e64bdeb8`: **PASS**. Both SHA256 `27806215112da76bb856b89b1addafb66ec6ac72eecfc44aeb1ac150aa03725d`.
- Fresh exact-SHA nonroot regression for P0.10 protected pair + P0.8 source authority + P0.7 capacity: **45/45 PASS**. Attempting P0.10 operator script under UID994 returned expected **exit 40 BLOCKED_ROOT_REQUIRED**. No root execution, service stop/restart, source deployment, content access, backup or quarantine.
- Operator root step is **still required**. Run a SHA-verified copied file only within `/root` private mode0700 directory, capture full JSON receipt privately, report safe verdict and SHA256. The script returns `4` for both complete NO-GO observation and fail-closed scan errors; use `verdict`, `paired_json_observation_complete` and `two_sample_metadata_and_sha_stable` to distinguish them. Never interpret an exit 4 alone as a successful scan, or a stable pair as an atomic multi-domain backup.

FINAL_RECHECK=MERGED_SHA_PARITY_PASS__45_TESTS_PASS__NONROOT_EXIT40_EXPECTED__ROOT_PROTECTED_PAIR_AUDIT_PENDING__S8_NO_GO

## Operator root pair-integrity receipt — 2026-10-11

Operator executed the exact SHA256-verified read-only copy in root-private directory and provided sanitized stdout:

```text
/root/.spot-s8-p010-nyQJZ0Uw/audit.py: OK
STEP_3=RUNNING_READONLY_AUDIT
AUDIT_EXIT=4
REPORT_BYTES=1546
paired_json_observation_complete=true
two_sample_metadata_and_sha_stable=true
verdict=NO_GO_READONLY_PROTECTED_PAIR_OBSERVED
writer_freeze_verified=false
state_and_ledger_backup_taken=false
independent_restore_passed=false
s8_cutover_authorized=false
STEP_4=FINISHED
```

- Operator private receipt path `/root/.spot-s8-p010-nyQJZ0Uw/report.json`; reported SHA256 `51ce4438f93653391239ea84c5c430321f22c19625b22ceda4c148f42e693a76`; 1,546 bytes. Root-private receipt contents were **not independently accessible to or rehashed by the assistant**; the operator's sanitized stdout is the evidence for this limited finding.
- The diagnostic's completed pair plus stable samples imply its pinned structural validations accepted both protected `latest.json` and `state.json` at that observation, including expected model/schema, bounded regular-file checks and duplicate/nonfinite JSON guards. This does NOT mean a production-wide coherent snapshot or recovery exists.
- Subsequent UID994 read-only check found the installed P0.10 audit script still matched Git application SHA `adbad12f89a77437d914f69350739f47e64bdeb8` (SHA256 `27806215112da76bb856b89b1addafb66ec6ac72eecfc44aeb1ac150aa03725d`); Unified BS, Signal Dev PAPER, and Storage Housekeeping timers remain active. Sonar `.tmp` count now 206 (previously 205). **No movement/deletion was authorized.**
- P0.10 root-read-only observation gate is therefore **PASS (operator-reported)**. Remaining release gates are independent: full state/ledger/dedup authority and writer ownership inventory, approved writer-freeze + natural drain, consistent versioned production backup and independent restore rehearsal, explicit root/UID980 service safety attestation, and separate approved quarantine. S8 remains **NO-GO**.

FINAL_ROOT_RECEIPT=P010_OPERATOR_PAIR_JSON_AND_SHA_STABLE__READONLY_PASS__BACKUP_NO__RESTORE_NO__WRITER_FREEZE_NO__QUARANTINE_NO__S8_NO_GO

## Second independent operator audit of protected pair — 2026-10-11

- Operator repeated the exact SHA256-verified root-private P0.10 read-only diagnostic in a **new directory** (`/root/.spot-s8-p010-De5aKRME/audit.py`: `OK`). The input source staged in VPS remains SHA256 `27806215112da76bb856b89b1addafb66ec6ac72eecfc44aeb1ac150aa03725d` (Git merged blob parity verified previously).
- Received sanitized stdout: `AUDIT_EXIT=4` (intentional NO-GO); `REPORT_BYTES=1546`; `paired_json_observation_complete=true`; `two_sample_metadata_and_sha_stable=true`; `verdict=NO_GO_READONLY_PROTECTED_PAIR_OBSERVED`; `writer_freeze_verified=false`; `state_and_ledger_backup_taken=false`; `independent_restore_passed=false`; `s8_cutover_authorized=false`; and `STEP_4=FINISHED`.
- New private root receipt: `/root/.spot-s8-p010-De5aKRME/report.json`, operator-reported SHA256 `7ce89b2b528800bb2d4226fd11538d9e42e27ba01b577d1a0876d6071b12d2ff`. The first operator receipt at `/root/.spot-s8-p010-nyQJZ0Uw/report.json` had operator-reported SHA256 `51ce4438f93653391239ea84c5c430321f22c19625b22ceda4c148f42e693a76`. Different receipt hashes do **not** imply integrity failure; the reports include varying observation metadata and per-file timestamps. Neither private JSON report was accessed or independently hashed by the assistant.
- **Conclusion:** second standalone source-pinned, read-only paired-file structural/hash stability observation is PASS. This does NOT attest cross-run identity of protected file content, an atomic multi-domain generation snapshot, live writer drain, complete backup coverage, restore, quarantine approval or S8 PAPER deployment.

FINAL_REPEAT_ROOT_RESULT=P010_SECOND_OPERATOR_PAIR_STABLE__READONLY_PASS__MULTI_DOMAIN_BACKUP_NO__RESTORE_NO__WRITER_FREEZE_NO__S8_NO_GO
