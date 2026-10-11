# S8 G3 → PAPER — effective runtime evidence repair V2 (2026-10-11)

**Final decision: G3 protected 2-round natural rehearsal PASS; strict S7 PASS; PAPER cutover NO-GO.** No service activation performed.

## Root operator's accepted preflight results

Operator ran root-only G3/PAPER read-only gate from PR #1079 at **2026-10-11T03:51:31.070199Z**. Key evidence:

- Exact trusted source: `db63782bb5658ef19440df016475489493fd12c3`, `trusted_root_release_provenance=true`.
- Root G3 receipt checksum **PASS_TWO_SAMPLES_RECEIPT_INTACT**, SHA256 `2de389e7d57d759b39d861cf56ddbeb460d710f9f0d195631b00022f3b394351`; protected UID980 Micro→QA FAST ages **2.027s** and **2.038s**, round timestamps `03:40:38→03:40:40 UTC` and `03:41:30→03:41:32 UTC`. Snapshot's latest protected evaluated_at at `03:41:30.277768Z`; subsequent periodic protected production updates are **NOT** claimed.
- Legacy Signal Dev timer active; no S8 unit cutover.
- `declared_entrypoint_flags.status=DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE`: **BOTH loaded service declarations MATCH** their individual expected keys, per exact reviewed root attester.
- Root process sampling: Signal Dev yielded `INCONCLUSIVE_PID_NOT_RUNNING` because short-lived oneshot process was absent at that instant. Unified BS had a running **legacy** Python script, but original generic sampler reported four Signal Dev FAST keys `ABSENT_OR_MISMATCH` and `interpreter_legacy=false`.
- Receipt verdict `BLOCKED_NO_S8_PAPER_CUTOVER`, `cutover_authorized=false`, CLI exit **4** exactly expected. `transitive_exchange_live_order_capability=NOT_ATTESTED`, `rollback_cutover=NOT_ATTESTED`, `candidate_natural_request_to_paper=NOT_ATTESTED`.

## Forensic interpretation — avoid false failures or false PASS

1. The original root environment attester explicitly defines Unified BS required runtime key as `PYTHONPATH` only. The four FAST/PAPER admission mode flags are **specific to Signal Dev**. Their absence on Unified BS is *not*, by itself, a failing policy assertion. It is a diagnostic mismatch caused by applying the wrong service schema to a short-lived runtime process.
2. A missing MainPID is **inconclusive** for a `Type=oneshot` service, not an indication that LIVE was enabled/disabled. Actual Signal Dev process must be sampled *while it is executing*.
3. The old sampler's `interpreter_legacy=false` used the resolved `/proc/PID/exe` pathname prefix. A Python virtual environment executable can resolve outside the venv path; the resolved pathname is not sufficient evidence of code/import provenance. A better check must combine trusted systemd ExecStart metadata, actual process argv matching exact legacy interpreter/source script, and the executable inode identity. This is still not proof of transitive signed-order incapability.
4. Effective root service environment is distinct from declared environment and separate from child-subprocess order authority. Never infer end-to-end PAPER-only safety from selected parent flags or an `os.environ` grep. The candidate child environment can retain non-Python inherited variables; its complete downstream import/network/order behavior remains a separate gate.

## Narrow source-only fix and QA

Added read-only root inspection `scripts/ops/spot_v4_s8_runtime_entrypoint_per_service_readonly_v2.py`, using exact service-specific expected keys:

| Service | Expected runtime sampled keys |
|---|---|
| `spot-v4-canonical-signal-dev-paper-v1.service` | FAST first mode `PAPER_ENFORCE`, sonar actionable true, fail-closed on missing decision true, decision max age `120` |
| `spot-v4-unified-bs-v1.service` | **No direct Signal Dev FAST admission flags**; verify unit user/argv/source/interpreter identity only |

The script samples for a caller-bounded window (default 55 seconds, max 90 seconds) to catch short-lived processes, excludes secret values from all output, never alters services/timers/state, identifies missing PID as **INCONCLUSIVE**, checks root effective UID, argv exact interpreter + expected script, and matches Linux executable **device/inode** with the declared interpreter binary. PID reuse is rejected by comparing `/proc/PID/stat` start-time. Results retain the best valid sample instead of overriding it when the oneshot process exits. It always reports `cutover_authorized=false`, `transitive_exchange_live_order_capability=NOT_ATTESTED`, verdict `BLOCKED_NO_S8_PAPER_CUTOVER`, exit code **4**. It is not an S8 cutover script.

Git source and staged VPS script byte parity verified.
- QA-stage: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_runtime_per_service_probe_v2.py`
- SHA256 **`47f60ffd6035a1e54fd312d70b587b9f74938a9c2b932423d6627e37fddb2188`**
- Unprivileged UID994 execution returns `BLOCKED_ROOT_REQUIRED`, code **40**.
- Focused regression (new V2 + existing root env + old G3 PAPER gate + S8 preflight): **57/57 PASS**, including wrong schema, missing PID, invalid ExecStart/user, tampered data, no unearned cutover.
- No ROOT run of V2 yet. No source production rollout, timer pause/restart, PAPER/READY/BE/LIVE mutation.

## Next owner action / mandatory remaining gates

Run the pinned root **read-only** V2 during a 70-second sampling window, without editing flags or forcing services to run. Read the non-secret summary and the recommended `SIGNAL_DEV_FAST_PAPER` key statuses when a real Signal Dev PID is observed. If no PID captured or a required flag mismatches, leave gate BLOCKED. Even a full V2 sample PASS does not authorize cutover.

After V2: still require a separately reviewed, effective end-to-end *transitive* LIVE-order hard-block proof for both service child-process trees and BE/Telegram boundaries, authenticated rollback/cutover unit files and state/ledger receipts, sustained single-owner S8 scheduled protected writes, and a **new** natural Sonar actionable → Generation Request → Generation → Qualification → READY → PAPER event chain. Current Sonar Decision around 03:52Z remained **0 actionable**; historical CHIP remains forensic only.

**Decision: `G3_CONTROLLED_NATURAL_PASS__S7_STRICT_PASS__RUNTIME_PROCESS_ATTESTATION_V2_ROOT_PENDING__S8_NO_GO`.**

## Post-merge verification (2026-10-11 03:57:38 UTC)

PR #1080 merged to `main` as `c34c5c11d994f12e72608278a9ff9e28b2b9e0f9`. The new exact source file was compared to the staged VPS copy; SHA256 remained `47f60ffd6035a1e54fd312d70b587b9f74938a9c2b932423d6627e37fddb2188`. Both legacy timers remained `active`; both service ExecStart configurations still referenced the legacy interpreter and did not contain the candidate release SHA; UID994 remained unable to read protected UID980 state. No root V2 runtime sample has been executed.

**Production state:** unchanged; candidate S8 remains NO-GO. These postmerge checks establish source and staging parity, not signed-order incapability or readiness to migrate.
