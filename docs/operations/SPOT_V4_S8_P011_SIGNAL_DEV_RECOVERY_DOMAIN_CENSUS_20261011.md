# S8 P0.11 — Source-anchored Signal Dev recovery domain and Telegram dedup census

Date: 2026-10-11. Status **SOURCE-ONLY READ-ONLY METADATA CENSUS, LIVE WRITERS NOT DRAINED, NO COHERENT BACKUP/RESTORE, S8 NO-GO**. Change ID: `S8_P011_SIGNAL_DEV_RECOVERY_CENSUS_READONLY`.

## Inherited proven evidence

- S8 P0.10 root operator reported private `/root/.spot-s8-p010-nyQJZ0Uw/report.json` SHA256 `51ce4438f93653391239ea84c5c430321f22c19625b22ceda4c148f42e693a76`, **paired JSON complete and two-pass SHA/metadata stable**, exit 4 expected. This is file-integrity observation, **not** a cross-domain consistent snapshot. Recorded at `docs/operations/SPOT_V4_S8_P010_PROTECTED_MICRO_PAIR_INTEGRITY_AND_BACKUP_GATES_20261011.md` on commit `dae01f88a1a42727be8a0be6f0fa8ed1d6ab74f0`.
- Parent Git main at P0.11 branch creation: `dae01f88a1a42727be8a0be6f0fa8ed1d6ab74f0`. Existing production legacy Unified BS/Signal Dev and Storage Housekeeping remain active; S8 immutable release `044de338...` inert. Existing P0.7/P0.8 inventory and P0.9 ACL classification remain authoritative safety gates.

## New nonroot metadata-only inspector

`scripts/ops/spot_v4_s8_p011_signal_dev_recovery_census_readonly_v1.py` uses source-anchor strings from `scripts/spot_v4_canonical_signal_dev_paper_v1.py`, then metadata-only `lstat`/`os.scandir` counts on fixed legacy Signal Dev state paths. It reads only Git source content; no runtime signal/message/route/event JSON bytes are opened, printed or hashed. It rejects symlink/hardlink/special files and enforces entry and recursion limits. Root execution and CLI flags are denied. Every execution returns **exit 4 / NO-GO** even when every declared file is present.

Source-declared backup-domain candidates (not a complete live writer graph):

| Domain | Runtime path (relative to `research/spot_v4_signal_dev_paper_v1`) | Role |
|---|---|---|
| Signal objects | `signals/` | Per-signal persisted geometry/generations |
| Trigger objects | `triggers/` | Per-signal trigger state |
| Trigger evaluation | `trigger_evaluation/` | Evaluation and its event journal |
| Event journals | `events/` | Admission, lifecycle, position management, FAST strength, execution geometry, forward quality |
| Canonical Telegram state | `telegram/messages.json` | Delivery/presentation state; private |
| Stable public IDs | `telegram/public_signal_ids_v1.json` | ID mapping/dedup; preserve across restore |
| Telegram routing | `telegram/route.json` | Sensitive routing metadata; private backup only |
| Canonical root state | `activation.json`, `latest_summary.json`, `latest_status.json`, `fast_ready_pending_decision.json`, `fast_admission_lifecycle.json`, `fast_admission_forward_quality.json` | Admission and status state |
| Lock | `.runner.lock` | Coordination evidence; do not reinterpret as ledger or copy it blindly as an active lock |
| Separate migration inputs | `/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram/{route.json,public_signal_ids_dev_v1.json}` | Distinct legacy fallback reads |
| Separate PAPER lifecycle | `research/spot_v4_multi_strategy_paper_v1/telegram_messages.json` | Separate historical paper lifecycle |

## VPS observation — 2026-10-11

| Scope | File count | Apparent bytes | Structural result |
|---|---:|---:|---|
| Signal objects | 702 | 20,064,595 | complete, no unsafe entries |
| Trigger objects | 128 | 211,621 | complete, no unsafe entries |
| Event journals directory | 6 | 418,183,049 | complete, no unsafe entries |
| Telegram subdirectory | 4 | 747,793 | complete, no unsafe entries |
| Trigger evaluation directory | 4 | 275,683 | complete, no unsafe entries |

Additionally, all six individually declared event journals and all three core Signal Dev Telegram files have metadata `METADATA_PRESENT`. The legacy migration `route.json`, legacy public IDs, and the separate PAPER Telegram messages file also exist. Named top-level canonical root state files and `.runner.lock` exist. Source anchors PASS. These are **one-time read-only metadata observations**, not SHA/content-proof or frozen state; event journals can change during cycles.

Evidence on VPS: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p011_signal_dev_recovery_metadata_readonly_20261011.json`, SHA256 `ce3d51250701798036866ca72d589a031274fdbad5390c1edd478a68003572fd`; tested source SHA256 `685a12edccc4c5d9c5895c21ff2d9a5e625762e864a23ad1906de1bae9bc4fc5`. Isolated fixture regression **12/12 PASS**; no files are copied to backup, no root read performed in P0.11.

## Recovery blockers and next root boundary

1. Verify *active* legacy Signal Dev source hash/sidecar callsites and exact production runtime root before finalizing the allowlist. Source Git S8 and legacy live files can differ; P0.8 found the S8 Generation Request sidecar absent from legacy. Verify no additional writer in independent `frix_ops`, migrations, trading/Telegram providers or nested dirs.
2. Reconcile full protected Micro pair hash/metadata receipt P0.10 with current generation/owner and full list of live state, ledger, Telegram mappings, prior migrations, timers, locks and key state roots. Coverage must be a dependency graph, not only directories that happen to exist.
3. For a **production snapshot**, obtain specific operator approval for a minimal timed writer pause and natural drain, complete all cgroups/cron and child-process detection, and freeze actual state without changing LIVE order authority. Verify no writer rearm and repeated no-filehandles.
4. Only then prepare an exact-SHA-pinned root-private transactional backup, per-file SHA manifest and real independent restore to protected **different target** with original service/timer state restoration tests. Current P0.7 synthetic copy and P0.10 paired file read do not establish this.
5. A separate root-approved reversible `.tmp` quarantine requires full provenance/backup/restore and cannot occur as part of this census. Never delete orphan Sonar temps or change active state.

**Decision: P011_DECLARED_SIGNAL_DEV_SUBTREE_METADATA=PASS; FULL_RECOVERY_ROOT_COVERAGE=INCOMPLETE; WRITER_FREEZE=NO; ATOMIC_SNAPSHOT=NO; REAL_RESTORE=NO; QUARANTINE=NO; S8_PAPER=NO_GO.**

## Postmerge exact SHA and operator boundary — 2026-10-11

- PR [#1120](https://github.com/Shingiwoo/bottrade-spot/pull/1120) MERGED at exact application commit `98fe31656305331524aad65cc5b77ba061dec4ba`, tree `98c391c3199b9d152f93039fbd065bc83e9273f8`, based on `dae01f88a1a42727be8a0be6f0fa8ed1d6ab74f0`.
- The source-anchored metadata census and associated Signal Dev/S8 protected fixtures passed **99/99** tests before merge and **99/99** again on the exact merged SHA; no paid CI. Git diff check, genuine PR-body canonical governance and documentation sync PASS on both the PR SHA and merged SHA.
- The live scanner's output correctly reports `critical_signal_dev_paths_accessible=true` for the specifically declared local state/Telegram files while **always** reporting `full_state_ledger_backup_allowlist_attested=false`. This is intentional. Required further root/operator work: complete all upstream/downstream owners, coordinated writer-drain, consistent protected+Signal Dev state/ledger/Telegram generation snapshot and separate protected-location restore proof. Do not treat `99 PASS` as live recovery attestation.
- No service/timer change, root code, source deploy, order, credential, protected state or orphan `.tmp` change was performed by this phase. P0.10 operator root pair validation is recorded separately and remains a **narrow paired-file** PASS.

FINAL_STATUS=P011_GIT_MERGED__EXACT_MERGE_99_TESTS_PASS__SIGNAL_DEV_METADATA_CENSUS_PASS__FULL_RECOVERY_NO__WRITER_FREEZE_NO__PRODUCTION_BACKUP_NO__REAL_RESTORE_NO__QUARANTINE_NO__S8_PAPER_NO_GO

## Post-operator P0.10 pair receipt and P0.11 live-source parity — 2026-10-11

- A second root operator P0.10 read-only attestation returned `paired_json_observation_complete=true`, `two_sample_metadata_and_sha_stable=true`, and a full NO-GO verdict. The second private receipt path is `/root/.spot-s8-p010-De5aKRME/report.json`, operator-reported receipt SHA256 `7ce89b2b528800bb2d4226fd11538d9e42e27ba01b577d1a0876d6071b12d2ff`. The initial operator receipt is separately recorded in P0.10. This confirms narrow protected-pair structure/hash stability at the new observation, **not** a coordinated consistent backup.
- Following P0.11 exact merged tests (99/99 PASS), a fresh unprivileged VPS source inspection confirmed current legacy Signal Dev SHA256 `db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3`, no S8 generation-request sidecar callsite, and **no** legacy `spot_v4_sonar_generation_request_v1.py` runner. Installed S8 inert Signal Dev hash `c96912bae6abb7fa78e5aeaa712b0d6a047463b417d6ae2d6a5c6d0f6b6c78d8` *does* contain the sidecar invocation; installed inert generation runner SHA256 `bda48d359e725b23b61cd050aa457978c2d8aaa9f0a5c8e7cc4fabb0afbf3f8f`. This is the earlier P0.8 source/runtime split reconfirmed, not a new production defect.
- Unified BS/Strategy Matrix legacy source SHA256 `5ad518c9f6f713e1c44953d12947f39f5a10fa64402524c7e348fc10a84f57ea`; inactive installed S8 Strategy Matrix source SHA256 `8925720295cec127ef207f9daa17bbaf567159871ad3df6cde458d624fa7708b`. Existing `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` both still reference legacy venv; no S8 release activation. Exact service arguments/secret environment were NOT disclosed.
- **Safe nonroot scope now exhausted for meaningful recovery authorization:** inspected data references and known state-domain structural metadata, but producing timers remain active. Additional proof of complete writer ownership, root/private protected state checks, actual writer drain, coherent backup and independently rehearsed restore requires separate root/operator authorization and a reviewed transactional plan. No blanket timer stop or Sonar `.tmp` cleanup is safe at this stage.

NEXT=P012_OWNER_DRAIN_AND_SNAPSHOT_TRANSACTIONAL_DESIGN_PENDING__OPERATOR_ROOT_GATE__S8_NO_GO
