# S8 P0.1 — Unified Attention Sonar atomic JSON exception cleanup

Status: **SOURCE REPAIR / NOT DEPLOYED / S8 CUTOVER NO-GO**
Date: 2026-10-11
Change ID: `SPOT_V4_S8_P01_UNIFIED_ATTENTION_SONAR_ATOMIC_JSON_CLEANUP`
Owner: Existing Unified Attention Sonar BS research/observer writer. No new service, scheduler, READY, PAPER or exchange authority.

## Root cause and observed evidence

At the verified source base Git main `5e635921a054372b05705d4c7488eb8b760d3b54`, `scripts/spot_v4_unified_attention_sonar_v1.py::atomic_json()` used a temporary filename formatted `.<destination>.<PID>.tmp`, `Path.write_text()`, then `os.replace()`. A write or replace exception left a partial/complete temporary file without a cleanup attempt. PID-only names can also be reused over time or clash between threads in the same process.

The previous **read-only** VPS inspection saw approximately 197 hidden `.tmp` files (~10.04 GB) under Unified Attention Sonar; inspection of the filename PID pattern showed no matching current PID *at that observation time*. This supports orphan suspicion, not a right to delete or an assertion about when/why each file was abandoned. The repair **does not enumerate, move, quarantine, truncate, chmod, or unlink those existing files**. The session does not repeat the overall state inventory.

## Minimal fix

- Serialize to JSON text first; a serialization exception leaves existing destination bytes unmodified and creates no attempt-specific temp.
- Create the temporary file **exclusively** via `tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=..., suffix=".tmp", delete=False)`. The temp is in the **same directory/filesystem** as destination; its unique basename does not depend only on PID. Creation is exclusive so multiple threads/processes do not share or overwrite a temporary file.
- Write and close the new temp before `os.replace(temp, path)`. The original `os.replace()` atomic replacement contract remains unchanged; no change to JSON formatting, target path, data semantics, strategy or signal emission.
- On a caught exception (including `KeyboardInterrupt`/other Python `BaseException` subclasses), attempt to unlink **only that invocation's temp path**, then re-raise the **original** exception. Cleanup errors are best-effort and do not replace the original write/replace failure. Destination prior bytes are retained when serialization/write/replace fails.
- Do not automatically clean a directory, assume an existing `.tmp` is orphaned, or change file retention policy.

## Test matrix

Add `tests/test_spot_v4_unified_attention_sonar_atomic_json_cleanup_p01.py` with isolated `tmp_path` fixtures:

| Case | Required acceptance |
|---|---|
| Nonserializable value | TypeError; old target unchanged; no temp |
| Partial write raises OSError | temp removed; old target unchanged |
| os.replace raises OSError | attempt temp removed; historical temp untouched; old target unchanged |
| Successful os.replace | exact JSON-format parity, destination old bytes unchanged until replace, zero attempt temps |
| KeyboardInterrupt | temp cleanup and original destination preserved |
| Temp cleanup also fails | original replace error still propagated, no deletion of target |
| Eight concurrent writers | exclusive unique names, each writes a complete payload, final target valid JSON, zero temps |
| Replace failure with no existing target | no destination created, temp removed |

Existing `tests/test_spot_v4_unified_attention_sonar_v1.py` remains a required related test suite. Governance and documentation-sync checks must run **locally**, no paid GitHub Actions.

## Explicit limitations and recovery boundary

**SIGKILL, process hard kill, OOM killer, kernel crash, abrupt power loss and disk/FS failure may bypass Python exception handlers, leaving partial temp files.** This change is Python-exception cleanup, **not** crash-consistent journaling, persistent transactional rollback, write fsync/directory fsync, or orphan garbage collection. Do **not** infer power-loss durability from POSIX atomic rename: `os.replace` governs namespace atomicity, not guaranteed persistence after a crash.

P0.2 in a different session must separately enumerate candidate orphans, prove writer quiescence and stable process/lock ownership, preserve a source and file metadata receipt, and perform a controlled **quarantine with rollback** before any eventual deletion. P0.2 must not run during P0.1. Protect append-only `events.jsonl`, Telegram `messages.json`, live `forward_state.json`, `forward_latest.json`, and all active state. No root execution from mutable UID994 code.

## Release and governance boundaries

- Git source-only; immutable root-installed `044de338988050e0f7628f5c7be5e564e1ae98b1` remains unmodified.
- No active systemd service/timer restart, no changed writer ownership or lifecycle state, no S8 opt-in/cutover, no BE/LIVE/READY/PAPER mutation, no paid hosted CI.
- Even after tests pass: S8 rollback `snapshot_is_atomic=false`, `writers_frozen=false`, `rollback_restore_tested=false`; LIVE order hard-block is not attested.
- The new merge SHA, local governance QA commands, and source/merge provenance must be recorded before considering future release planning. Never copy a source patch into the immutable installed release.

**NEXT (separate session):** P0.2 orphan evidence, quarantine and recovery receipt; then missing-root investigation, full-writer freeze/snapshot/restore, broker privilege isolation, and gated PAPER-only cutover.

## Postmerge verification — 2026-10-11 08:33 UTC

- Merged PR: [#1088](https://github.com/Shingiwoo/bottrade-spot/pull/1088). Exact application source merge SHA: `72266b1e6b727f6e64bc326bfe2d9cb8648421aa`; Git tree: `022691fe628f63b26ebe4a02705ecff07da33483`.
- Exact pre-merge head `293159907478a5988bc0218bf8f8ffcc858df3de`, from verified main base `5e635921a054372b05705d4c7488eb8b760d3b54`.
- Local QA on original branch: `26/26 PASS` (8 new and existing Sonar suite). Extended selected regression: **470/470 PASS** (29 suites), installed trusted `044de338...` Python venv running isolated branch source. No paid hosted Actions.
- At exact merged SHA: `26/26 PASS`, `git diff --check PASS`, canonical governance with actual PR body PASS, repository zero-paid-GitHub-Actions gate PASS, documentation sync PASS (`CHANGELOG.md` present).
- Production VPS read-only verification 08:33 UTC: both legacy timers active, both legacy service executable paths unchanged, immutable root release `044de338988050e0f7628f5c7be5e564e1ae98b1` still `ACTIVATED=NO`. **No application deployment, root execution, service restart, state deletion, old temp cleanup or S8 cutover.**
- The Git code fix is **not installed** in the immutable `044de` runtime. Future deployment requires a fresh exact SHA release with independent gates; do not patch root-owned release in place.

FINAL_STATUS=S8_P01_SOURCE_FIX_MERGED_TESTED__RUNTIME_UNCHANGED__S8_NO_GO
