# FAST SL causal pivot-scope diagnostic — October 21, 2026

**Scope and disposition:** REPAIR IN GIT / 11 TARGETED TESTS PASS / DEPLOY HOLD. Previous PR #1402 annotation placement is superseded by this hash-isolation correction. Existing Phase-6 owner only; annotation does not change entry, stop, target, READY, PAPER, Telegram, BE or LIVE. No runtime files, timers, services or order actions were modified.

## AUDIT
Previous four-coin conditional historical first-hit proxy: GMX TP1-first; GTC, AMP and EDU SL-first. Original `BS_FAST_SL_FIRST_CAUSAL_FORENSIC_20261017.md` explains AMP/EDU pivot-touch stops, GTC buffered-loss, and GMX positive even though the stop is above deeper 15m thesis. These outcomes are **not actual fill or economic profit evidence**. A wider universal SL would be unsupported.
SOP ANALISIS CRYPTO v2.1 is canonical. Entry timing v2.2 remains shadow. Binance Spot market klines and exchange `PRICE_FILTER` must be revalidated before economic SL decisions.

## REPAIR
Added source-only `_sl_pivot_scope_observation` inside existing `screener_v33/spot_v4/final_qualification_research_v1.py`. **Original PR #1402** attached `sl_pivot_scope_observation` to `invalidation_selection`; this was unsafe for plan-hash isolation because Phase-7 and Phase-8 copy that selection into the immutable READY plan. **Corrected source** computes the same FAST diagnostic on the final selected stop but places it at the **top-level Phase-6 row** (`sl_pivot_scope_observation`), explicitly outside the canonical selection. The existing SNR stop selector and its output remain byte-for-byte equivalent at the AST level. It distinguishes `UNBUFFERED_SWING_TOUCH`, below/above 5m execution pivot, and deeper 15m thesis scope. Missing, unverified, future 5m pivot remains UNKNOWN. Numeric equality means the exact preexisting source price, not tolerance derived from an unknown tick size. No widening, requalification, new gate or claimed buffer safety. Existing support status retains its narrow original meaning and is not a comprehensive swing-buffer safety guarantee.

## TEST
`tests/test_spot_v4_fast_sl_pivot_scope_observation_v1.py` — 11 standalone stdlib causal function tests: GMX/GTC/AMP/EDU, future confirmed pivot, missing causal pivots, existing SNR reselection, and non-LONG. Exact corrected Git candidate in-memory on VPS: **11/11 PASS**. Added protection for frozen AST hash of original `_support_safe_invalidation`, isolated Phase-6 metadata, and absence of this diagnostic field in Phase-7/8 consumer source. No paid GitHub Actions were used. Not full regression, live natural-cycle verification, or verified PnL.

## DEPLOY / VERIFY — HOLD
Git main prior source = Phase6 schema 1.11.0 / SHA256 `61f363e05155c958bf5ae020eedc3e0b936236a03eeaff620e6754af5f2420f5`.
Production original `/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/final_qualification_research_v1.py` = schema **1.10.0** / SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`.
Exact difference includes Git Sonar lineage fields and event provenance missing in active file. This is **production source drift**, not an authorization to copy whole Git source; file/ancestors are writable under SentinelX identity, which by itself does not pass root-trust or controlled release gates.
Before any production cutover: reconcile original source/version, hash-pinned exact release and dependency/owner provenance; targeted plus full regression; certified rollback and stopped affected writer, natural verified original cycle, exact count parity, and unchanged READY/BE/LIVE. No deployment was attempted.

**Audit=PASS; Repair=PASS (source and Phase-8 hash isolation); Test=11/11; Deploy=HOLD; Verify=runtime untouched.**

## Follow-up integration correction and cutover blocker (same day)
The active Unified BS `spot-v4-unified-bs-v1.service` is a **root** service and current Phase-6 active source is UID 994 / mode **0660** at `/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/final_qualification_research_v1.py`. It remains writable to non-root. Runtime `SOURCE_GIT_SHA` and `ACTIVE_OWNER.json.source_git_sha` report `851e6ed825f59e2dd470e81956a220a84fe9269d` from August, not exact active file provenance. No R2 root-trusted immutable release, scoped writer drain, rollback and natural-cycle acceptance is proven for the corrected branch. **NO direct file replacement, git checkout over active app, sudo from agent, service pause, READY replan, PAPER reset or live order change**. Verify trust and release packaging under the existing R2 procedure before attempting deployment. Root commands remain operator-owned when genuinely needed.



## Controlled R2 preflight continuation — 2026-10-21 (non-activating)
**Goal lock:** stage exactly reviewed Phase-6 FAST SL diagnostic source without changing the running immutable READY/PAPER flow. This is **not** evidence that structural stops, first-hit outcomes, or realized PnL improved.

- Reviewed code commit: `07ed9ccc7d23294a3405dc5ca3d481793b220512` (PR #1404), Git worktree exact detached `HEAD`, clean, stored at `/mnt/spot/ext/tmp/bs_fast_sl_r2_preflight_07ed9ccc_20261021` as **non-root writable, never executable as root**.
- Local offline regression: **151 PASSED** under the existing root-owned release interpreter `/opt/bottrade-spot/releases/5fa1d5ee355d768b8b19e2865023fd224c0c8c87/venv/bin/python`. Modules covered: FAST SL, Final Qualification, Dual Invalidation, Final Target, READY, default target ladder, S8 code-path contract, and S7 replay. No paid GitHub Actions. One interrupted SentinelX call was ignored and later exact local test completed successfully.
- Verified source archive: `/mnt/spot/ext/tmp/bs_fast_sl_r2_artifacts_20261021/bottrade-spot-07ed9ccc7d23294a3405dc5ca3d481793b220512.tar`, **41,431,040 bytes**, 3,313 tar entries, **zero symlinks**, SHA256 `35d2a1b80b02585fd3d60cb0fed562898bab7bd6ae69258389f2a1623579ebe3`. Exact pinned Phase-6 source file SHA256 `32c51c1e1ebc3b89cbedc82e3ccd1b064ee4cc2d4feaf80a1d420d4f7f06d35d`. This tar is a source-only candidate; it contains no running virtualenv, live state or secrets, and its nonroot-writable storage must never be directly imported by a root service.
- Existing `/opt/bottrade-spot/releases` contains **17** old root-owned release folders with proper root-owned `app` and `venv` examples. The active service remains pointed at `/home/coin_screener_v4_0_0_rc1_1/app`; original Phase-6 SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`, UID 994 mode 0660. App parents and Phase7/8 imports are nonroot-writable. Unified BS and Signal Dev PAPER timers were left enabled and active. No root-owned candidate for 07ed exists yet.
- **Next single operator action:** copy the exact verified archive to a *new root-owned inactive* `/opt/bottrade-spot/releases/07ed9ccc7d23294a3405dc5ca3d481793b220512/app` directory, verifying archive SHA256 and file SHA256 before final rename. Run only an operator-authored inline root script; **do not execute files from agent-writable temp directories as root**.
- **Remaining R2 cutover gate:** this staged code must independently obtain a compatible root-trusted environment, exact source/interpreter/dependency validation, proof of affected Unified BS root scheduler/writer quiescence, coherent state backup with isolated restore/rollback and source switch that leaves canonical READY immutable. Existing `SPOT_V4_S8_TRUSTED_CODE_ROOT` is an opt-in mechanism, **not** evidence it is activated or safe today. Root cron writer intersection remains not fully attested. No switch, timer stop/restart, ledger reset, READY mutation, or BE/LIVE order was performed.
- Receipt: `/mnt/spot/research/ops_audit_receipts/agent/bs_fast_sl_r2_package_20261021T1126Z.txt`, SHA256 `9199c9271dde41d00d0299fad1bb60120427b56f415e303cbdbf4d02113f02dd`.

**Session final:** AUDIT=PASS; REPAIR=none needed (source frozen); TEST=151/151 PASS; DEPLOY=NO / OPERATOR ROOT-OWNED NONACTIVATING STAGE REQUIRED; VERIFY=original production source and timers unchanged. No claim of full R2 deployment or profit improvement.


## Self-executed root staging acceptance — 2026-10-21
**Operator request:** run the previously documented staging action directly via connected SentinelX sudo privilege. This is a source-only release staging operation, **not a live R2 cutover**.

- Root staging successfully created **inactive** release:
  `/opt/bottrade-spot/releases/07ed9ccc7d23294a3405dc5ca3d481793b220512/app`
- Input full archive `35d2a1b80b02585fd3d60cb0fed562898bab7bd6ae69258389f2a1623579ebe3` was copied to a newly created root-side temporary stage, verified, inspected for exactly 3,313 regular-file/directory members (no symlinks), extracted without special file types, and atomically renamed into the previously absent release directory. Original agent-writable archive was **not executed as source code**; the staging operation included exact SHA validation.
- Phase-6 staged SHA256 `32c51c1e1ebc3b89cbedc82e3ccd1b064ee4cc2d4feaf80a1d420d4f7f06d35d` verified a second time by non-root SentinelX. All examined release path ancestors through the Phase-6 file are root-owned and deny non-root write; staged file mode 0644.
- Post-staging **151/151 tests PASS** using exact staged source with existing root-owned QA interpreter `/opt/bottrade-spot/releases/5fa1d5ee355d768b8b19e2865023fd224c0c8c87/venv/bin/python` in a no-cache, no-bytecode, isolated environment.
- The freshly staged release **does not yet contain its own `venv`**; cross-release QA interpreter PASS is **not** approval of production runtime interpreter provenance. S8 trusted-code-root opt-in and root-owner scheduler/write-set isolation, coherent state snapshot/restore and rollback remain unproven. It is **unsafe to activate** solely based on staging.
- Production source still SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`; Unified BS and Signal Dev PAPER timers remained active throughout. No change to original mutable app, service/env/scheduler, existing positions, orders, Telegram, immutable READY, PAPER or LIVE.

**AUDIT=PASS; REPAIR=prior Git SHA only; TEST=151 PASS; DEPLOY=ROOT-TRUSTED_INACTIVE_STAGE_PASS / PRODUCTION_NOT_DEPLOYED; VERIFY=SHA+ROOT_TRUST+TIMER_UNCHANGED_PASS.**

**One remaining release task:** assemble and attest a **complete compatible root-owned deployment environment and writer/rollback cutover**, then test and activate only with existing R2 safeguards. Do not replace live `/home/coin_screener_v4_0_0_rc1_1/app` module directly.


## R2 release environment + writer gate — 2026-10-21 (inactive)
**Goal lock:** resolve the one blocker `candidate root-owned release lacks its own compatible interpreter and package environment`, without activating production, affecting BS/READY/PAPER writers, or changing stop prices. The source SHA remains the reviewed PR #1404 commit `07ed9ccc7d23294a3405dc5ca3d481793b220512`.

**Audit:** The existing trusted `5fa1d5ee...` virtualenv was root-owned, with **0 writable/untrusted nodes and zero symlinks**, but 16 activation/script references still pointed to `3b433d...` (including console script shebangs). Simply copying it without path correction would not yield a coherent self-contained release. The new candidate `/opt/bottrade-spot/releases/07ed9ccc7d23294a3405dc5ca3d481793b220512/app` remains root-controlled.

**Repair (inactive R2 preparation, performed with permitted SentinelX sudo):** Copied the existing trusted offline virtualenv into `/opt/bottrade-spot/releases/07ed9ccc7d23294a3405dc5ca3d481793b220512/venv`, corrected the 16 path references to the new release and verified `venv/bin/python -I` reports `sys.prefix` equal to the candidate `venv`. NumPy, pandas and pytest imports resolve **inside that same root-owned venv**; no legacy project path appears in isolated `sys.path`. All **5,907 venv tree entries** inspected are nonroot-unwritable, root-owned, nonsymlink files/directories. Source and venv were not changed in Git; release candidate is staged, not activated. Existing legacy production `.venv` and service templates were not modified.

**Tests (same exact candidate source + venv):** Phase6/7/8, dual invalidation, S7, path-contract group **151/151 PASS**. Added separate S8 runtime-entrypoint, OS live-order boundary, synthetic rollback and hotpath/exact-SHA preflight tests **101/101 PASS**; total **252 targeted PASS**. Synthetic rollback PASS does **not** establish an actual production state restore. No paid GitHub Actions.

**Direct production scope verdict:** Both root systemd services `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` currently execute the **legacy** `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` and scripts in legacy `/home/coin_screener_v4_0_0_rc1_1/app`. The pinned root-owned candidate contains transitive source differences beyond Phase-6: Phase7 target producer, Phase8 canonical READY, entry policy, orchestrator and Signal Dev PAPER code, although `dual_invalidation_v1.py` matches. Therefore switching the execution path would be a **multi-writer R2 release**, not an isolated Phase6 observability activation; the systemd root code switch, affected-writer quiescence, coherent state+ledger/dedup backup/restoration, idempotency and natural acceptance have **not** passed on the real service. No blanket global cron stop or source overwrite is permitted. One smallest next action: prove and rehearse an exact **scoped writer drain + cohesive real-state restore/rollback and release switch** for the two positively identified services, without unauthorized root cron or LIVE order effects. Do not interpret the existing opt-in `SPOT_V4_S8_TRUSTED_CODE_ROOT` as an active switch.

**Verification:** `READY/PAPER/Telegram/BE/LIVE` unchanged; active mutable Phase6 file SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`; new candidate Phase6 SHA256 `32c51c1e1ebc3b89cbedc82e3ccd1b064ee4cc2d4feaf80a1d420d4f7f06d35d`. Sanitized **root-origin** receipt `/mnt/spot/research/ops_audit_receipts/root/bs_fast_sl_r2_venv_writer_gate_20261021T1210Z.json`, SHA256 `38d0f73ba64840f726eda0e6c8d118502fca87e2d6edac8ed117c6034f2f74d1`; independently read back via nonroot SentinelX (PASS).

**Audit=PASS; Repair=PASS (offline release venv); Tests=252 PASS; Deploy=INACTIVE_STAGE_ONLY; Verify=PASS source and root trust, NO production cutover.**


## Scoped legacy source/unit rollback checkpoint — 2026-10-21 (nonactivating)
**Single objective:** establish a pinned, root-controlled backup and separately tested copy-restore for the two positively identified root systemd services before any FAST SL R2 deployment. No change to the canonical strategy, timer, service config, LIVE, READY or PAPER state.

Root SentinelX staged a protected **12-file** code/unit baseline at `/opt/bottrade-spot/rollback/fast-sl-r2-07ed9ccc-legacy-baseline-20261021` (**0700 root-owned**) from existing production: seven legacy source/consumer/orchestrator modules and five unit files, including the active `99-recovery-telegram-disabled.conf` Signal Dev PAPER drop-in. SHA256 was compared before copying, after copying, after reading all 12 from the protected snapshot, and after an **isolated private scratch copy-restore**. All 12 matched their original bytes; baseline manifest SHA256 `bd8e33287a226179d32857fa44a50ad7eb2aec00e826d65ad56dfc8768794e9d`. This backs up **only the scoped code/unit fragments, not live economic state**. No production restoration or service rewrite was performed.

Current two service/timer SHA pins match the existing P0.5 inventory (Unified BS service `6851a3e84ed5d4b70259e11d9cad786897e650f4041c9d4f57614da17730b872`, timer `cd683b92d01b8e406e57d524076d1df69ca9fb48bc932aedc85ab7c3dd082767`; Signal Dev PAPER service `e5358f7a5de1e5066207efe1b04d88026a30617853fb7c79a62b78df8beb8cdf`, timer `8c4bfa882438cee79a7fef51475f65f8d70aeb438bfdde54c7a3c7548b4734cd`). Both unit timers remained **active** and carry `Persistent=true`. Their calendar schedule and possible missed-run catch-up on reactivation must be incorporated into the real causal-generation/dedup resume acceptance, **not** handled by clearing persistent timestamps or forcing historical READY. Verified official `systemd.timer(5)` Persistent semantics: <https://www.freedesktop.org/software/systemd/man/260/systemd.timer.html>. The recovery Telegram drop-in is part of the rollback boundary.

**Hard boundary:** a 12-file static backup and copy-restore **do not** constitute coordinated writer drain, consistent mutable state / PAPER ledger / Telegram dedup snapshot or an independently tested actual production recovery. Existing root cron writer intersection remains unverified, so do not stop global cron, mutate the live source or enable the new R2 release. The running Phase-6 SHA256 remained `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`; candidate is still `07ed9ccc7d23294a3405dc5ca3d481793b220512` staged under `/opt/bottrade-spot/releases`. **Next smallest action:** demonstrate exact BS/PAPER writer scope, time-bounded quiescence/auto-resume and coherent real-state snapshot+restore without retroactive READY, duplicate PAPER/Telegram or exchange orders, then review one cutover transaction.

Independent root-authored receipt `/mnt/spot/research/ops_audit_receipts/root/bs_fast_sl_r2_rollback_snapshot_20261021T121815Z.json`, SHA256 `5aa6973554c680aade6935703a244496c255b66d5036879055bdb9a21a036241` independently read back from SentinelX identity.

**Audit PASS / Repair source-unit backup PASS / Test isolated restore 12/12 PASS / Deploy HOLD / Verify old source and both timers unchanged PASS.**


## R2 deploy gate recheck — 2026-10-21 (writer policy + mutable state, READ ONLY)
**Goal lock:** determine the actual remaining operational gate to production deployment of the already-staged exact SHA `07ed9ccc7d23294a3405dc5ca3d481793b220512`; no code/strategy revision, no service stop, no state/ledger backup of live writers, no LIVE orders.

**Confirmed service-control blocker:** SentinelX `sentinel_service_status` returned `service_not_allowed` for both `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service`; the service catalog currently exposes only `bottrade-execute-preflight`, `cloudflared-svpsa` and `sentinelx-cloud-core`. A previously approved, independently available SentinelX `sudo` script used for inactive root-owned staging does **not** supersede service-specific policy. No `systemctl stop/start` was attempted through a generic root script. The operator must explicitly register the **exact two services and their timers with minimum necessary control actions** in SentinelX's service policy, reload the agent via the supported path, and verify least-privilege access, before orchestration of a selective drain/restore is considered. Never grant unrestricted sudo or stop all cron as a shortcut.

**Nonsecret runtime metadata:** Staged orchestrator `scripts/spot_v4_strategy_matrix_shadow_v1.py` dispatches multiple Phase1–8 `--state-root` children, including Final Qualification and canonical READY; PAPER script `scripts/spot_v4_canonical_signal_dev_paper_v1.py` points to `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1`. In read-only root metadata census on 2026-10-21:
- `spot_v4_signal_dev_paper_v1`: **17 files / 3 subdirs / 1,617,118,420 bytes**, 0 symlinks.
- `spot_v4_canonical_bs_plan_ready_v1`: **5 files / 160,313,987 bytes**, 0 symlinks.
- `spot_v4_unified_attention_sonar_v1`: **387 files / 18,892,064,215 bytes**, 0 symlinks.

These are directory totals, **not** proof that every byte requires the same backup or that a live copy is transactionally consistent. A nonroot scan could not traverse root mode-0700 PAPER and appeared empty; the root-only metadata census corrected that false negative. Ledger/dedup boundary and exact write-set must be scoped via the existing component owners; avoid a blind 20+GB snapshot while services write. No private payload, secret environment, order, journal contents or exchange keys were inspected.

**Disposition:** Existing offline **252 PASS** and **12/12 isolated code/unit restore PASS** still hold for the previously pinned candidate only; this session added **no new code tests or production cutover**. Production writer quiescence, state/ledger consistent backup, independently proved production restore, and timer resume idempotency remain **NOT ATTESTED**. `DEPLOY=HOLD_SERVICE_POLICY_AND_REAL_STATE_RELEASE_GATE`. No reliable calendar/time-to-deploy claim is possible until these real gates pass. The next smallest authorized action is service-policy enrollment by the operator; then one bounded affected-writer quiescence and state/ledger restore rehearsal, avoiding new architectures or strategy expansion.


## R2 operator-controls + shipped P0.12B compatibility preflight — 2026-10-21
**Goal:** remove uncertainty in the bounded writer drain plan for staged commit `07ed9ccc7d23294a3405dc5ca3d481793b220512`. This subsection is an exact control-plane *proposal*, **not** permission to stop or restart services, skip rollback, or activate the new code.

**Actual SentinelX policy, verified 2026-10-21:** `file_ops` grants `/etc/sentinelx` read-only (`r`), **not** `rw`. The `services` map has only `sentinelx-cloud-core`, `cloudflared-svpsa`, `bottrade-execute-preflight`. Both `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` returned `service_not_allowed`. A generic SentinelX root script or file modification is **not** an acceptable way to bypass a deliberate service-management policy. Only the operator should install the following proposed entries **within the existing services map** (never replace other services or duplicate `services:`), with minimal actions:

```yaml
  spot-v4-unified-bs-v1:
    unit: spot-v4-unified-bs-v1.service
    actions: [status, is-active, is-enabled]
    requires_sudo: true
  spot-v4-unified-bs-v1-timer:
    unit: spot-v4-unified-bs-v1.timer
    actions: [status, is-active, is-enabled, start, stop]
    requires_sudo: true
  spot-v4-canonical-signal-dev-paper-v1:
    unit: spot-v4-canonical-signal-dev-paper-v1.service
    actions: [status, is-active, is-enabled]
    requires_sudo: true
  spot-v4-canonical-signal-dev-paper-v1-timer:
    unit: spot-v4-canonical-signal-dev-paper-v1.timer
    actions: [status, is-active, is-enabled, start, stop]
    requires_sudo: true
```

This allows status-only observation of the two root services, and start/stop of their **timers only**, so a natural drain can be attempted after independently proving affected writer-scope and auto-resume. Do **not** allow manual service stop/kill, broad root cron stop or LIVE execution by default. Follow SentinelX's built-in `add_service` playbook for operator review, actual edit and agent restart, followed by capability/status verification. Do not use `sentinel_edit` against a read-only policy path. Declaring these units would only make maintenance possible; it is **not** itself R2 GO.

**Existing shipped P0.12B preflight is currently incompatible and must NOT be executed as a freeze tool.** A read-only AST extraction of `scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py` at the candidate commit and root systemd metadata showed:
- P0.12B pins `spot_v4_strategy_matrix_shadow_v1.py` SHA256 `5ad518c9f6f713e1c44953d12947f39f5a10fa64402524c7e348fc10a84f57ea`; actual legacy runtime begins `82ad4b4d9d0327289e5f9f73b213a77c39de32c11f5975a146c95fffffb41b18`. **PIN FAIL**.
- P0.12B pins `spot_v4_canonical_signal_dev_paper_v1.py` SHA256 `db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3`; current active code matches. **PIN PASS**.
- Two targeted BS/PAPER timers active+enabled (**PASS**). Its third `spot-v4-storage-housekeeping.timer` precondition is active+enabled, but actual state is **inactive+disabled** (**PINNED_BASELINE FAIL**). Do not enable it merely to pass a historical test.
- The old checkpoint program explicitly **stops timers and arms a failsafe**, so this compatibility check was conducted **without running its `main` or maintenance functions**. No timer/state mutation was made. Its prior source-pinned backup record is historical evidence, not current cutover authorization.

**Causal state-boundary update, root metadata only:** The `spot_v4_signal_dev_paper_v1` directory has approximately 1.62GB of mutable content (four `.jsonl` event journals dominate); `events/fast_strength_first.jsonl` alone was about 1.586GB during this audit, so checkpoint capacity, temporal consistency and journal/dedup identity matter. No state payloads, secrets or event data were read. Git's existing `scripts/ops/spot_v4_s8_p011_signal_dev_recovery_census_readonly_v1.py` defines journal/Telegram-domain recovery annotations and `p012b` defines an old maintenance procedure—reuse their conceptual scope, **but do not run stale source-pinned cutover logic**.

**Next bounded action:** operator installs and verifies exact minimal SentinelX service/timer policy; then reconcile current writer dependencies and timer baseline in a *reviewed and independently tested* scoped recovery plan before any controlled writer drain. Production remains on old Phase6 SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`; candidate retains its separate root-owned app+venv; no release activation/BE/LIVE/PAPER state change.

**Audit=PASS; Repair=no production changes; Test=read-only P0.12B gates FAIL as designed; Deploy=HOLD; Verify=existing timers active, legacy Phase6 unchanged.**


## SentinelX YAML recovery and offline service policy test — 2026-10-21
An operator attempted to add four BS/PAPER service registrations manually to `/etc/sentinelx/config.yaml`; after agent restart, the runtime reported an **empty** services/command/file-path policy. An external read-only YAML parse identified a `ScannerError` at line 46 column 1. A protected pre-edit backup was found at `/etc/sentinelx/config.yaml.bak.20261021-144453`.

The operator restored the original backup directly through SSH and restarted `sentinelx-cloud-core`. Independent SentinelX readback proves **current config and backup byte-identical**, SHA256 `755bdc97c4aa9cc8605233b401bfa849752e5511b29f6d8efb93c42913369a5a`; YAML parser PASS; restored services **3**, allowlisted commands **43**, file ops paths **49**. Both BS and PAPER timers remained `active`; active Phase6 SHA256 stayed `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`.

Current YAML has exactly one `services:` top-level anchor (line 45) and exactly 3 existing service children indented by 2 spaces. An **in-memory only** insertion of the four previously scoped units into this exact live backup was successfully validated with PyYAML: candidate SHA256 `f791719fe356b4d88833673ef80cc8012ff2005b61a2dee3d7f831762f344f7c`; candidate reduced by its four service keys equals the entire original parsed config; both service units remain status-only and only two timers gain start/stop. No config bytes were modified by the preflight.

**Operator next action:** perform this exact-SHA checked, YAML-parsing, atomic config edit from an interactive VPS SSH session with independent backup and fail-closed rollback/restart. Do not grant `/etc/sentinelx` writable access to the agent, add unrestricted `sudo tee` or silently alter command allowlists. After edit+restart, independently verify the active four service keys and timer-only action set via SentinelX; do not pause any timers until writer and PAPER/Telegram snapshot/restore gates pass. **R2 DEPLOY still HOLD**.


## P0.12B timer-scope and source-pin repair — 2026-10-21 (Git-only)
**Goal lock:** make the *existing* `scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py` fail closed against verified October 21 production baseline, without introducing a new scheduler, enabling housekeeping, or executing a maintenance transaction. This is an **offline repair**, not a live state snapshot or R2 deployment.

- Production source pin `spot_v4_strategy_matrix_shadow_v1.py` updated to observed SHA256 `82ad4b4d9d0327289e5f9f73b213a77c39de32c11f5975a146c95fffffb41b18`. Signal Dev PAPER source pin remains `db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3`. These pins apply **only while that exact legacy runtime still runs**; before any future transaction they must be rechecked.
- Scoped maintenance `TIMERS` contains exactly the two active+enabled Unified BS and Signal Dev PAPER timers. `spot-v4-storage-housekeeping.timer` stays **inactive+disabled**, and its service stays **inactive**. The script now rejects changes in housekeeping state before snapshot and after copy. Its failsafe and timer restoration act **only on the two originally active timers**. The disabled timer cannot be re-enabled as an incidental side effect.
- The existing `P0.12B` checkpoint script still requires a root-authenticated, deliberate maintenance window and internally sets `s8_paper_cutover_authorized=False`. All writer graph/cron closure, atomic mutable ledger/Telegram dedup restore, end-to-end natural acceptance, idempotency and LIVE order hard-block requirements remain independent R2 gates.
- New targeted **11/11 stdlib unittest PASS** using agent-only isolated staging at `/mnt/spot/ext/tmp/bs_fast_sl_p012b_compat_20261021`; tests simulate timer metadata and failsafe, reject changed/missing scope, revalidate source hashes and never call production systemctl to stop/start anything. No paid GitHub CI; code/QA will be rerun from exact merged SHA before any activation.
- This is **Git-source repair only**. Neither active production files, systemd unit state, immutable READY, PAPER ledger, Telegram, BE nor LIVE was modified. Exact pinned candidate `07ed9ccc7d23294a3405dc5ca3d481793b220512` staged separately is still inactive.

**Audit=PASS; Repair=PASS in Git; Tests=11/11 simulated PASS; Deploy=HOLD; Verify=NO production changes.** Next: exact-commit local regression and approved writer/rollback gate; do not run P0.12B live from an agent-writable checkout.


## P0.12B post-merge local acceptance — 2026-10-21
The scoped checkpoint repair was merged in PR [#1421](https://github.com/Shingiwoo/bottrade-spot/pull/1421), exact Git merge SHA `f163e31be9fa45e65c33ee59020223bcb73b874b`. A fresh detached checkout at that **exact merge commit** was clean, and local pytest inside the existing root-owned release QA venv passed **263/263 targeted tests** (11 new P0.12B + S7, S8, Phase6/7/8, READY and synthetic rollback suites). The merged P0.12B source SHA256 is `5db12d86123beb6e73dc89a46740b7fc99b2967f7fd3657cb0d19cf810a41f45`. No paid GitHub Actions were used.

After the merge the legacy production Phase6 remained SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`, Unified BS + Signal Dev PAPER timers each active/enabled and housekeeping inactive/disabled. No timer pause, root checkpoint `main()` run, ledger copy, READY replan, Telegram change, BE/LIVE or exchange action occurred. Source is **merged Git-only**, not deployed runtime and not evidence that FAST SL economic first-hit results changed. The prior root-owned inactive release `07ed9ccc` remains a separate earlier candidate and does not automatically include this new checkpoint script.

Receipt `/mnt/spot/research/ops_audit_receipts/agent/bs_fast_sl_p012b_frozen_timer_qa_20261021T1310Z.txt`, SHA256 `24acb8f9a30128209735bbf51dcdc3572a3416cb640b2cc50819bbb0bb5a866c`. **R2 CUTOVER HOLD** pending identified active-writer closure and actual coherent production state/PAPER/Telegram restore + bounded drain/resume proof. Do not switch root service source or perform LIVE orders before those gates.


## R2 capital rotation writer scope closure — 2026-10-21 (checkpoint only)
**Goal lock:** resolve one concrete omitted state path in the *existing* P0.12B recovery allowlist; preserve the Capital Rotation shadow append-only telemetry, never expand trading authority or change FAST SL economics.

A root-only **read-only** inventory, using the same 18 `DOMAINS` and protected/legacy Telegram paths as `scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py`, found **4,395 checkpoint files / 3,331,789,290 bytes**, with zero missing roots, zero unsafe entries. The script's intentional Sonar `.tmp` exclusion covers **378 files / 17,939,429,087 bytes**; no temp file was opened, deleted or renamed. The live disk had **127,873,925,120 bytes** free and the original two-copy + 1 GiB reserve required **7,737,320,404 bytes**. This is capacity feasibility, not a consistent snapshot.

A separate root-only *instantaneous* process FD survey (171 processes, 780 file descriptors, 0 unreadable, one vanished/raced entry) found one writable FD in `research/spot_v4_capital_rotation_v1` in the **Signal Dev PAPER** systemd cgroup. The existing 18-domain P0.12B allowlist omitted that directory. Source trace confirms Signal Dev PAPER calls `scripts/spot_v4_capital_rotation_shadow_v1.py` as a **non-authoritative shadow/UI sidecar**, which writes `state.json` and appends persistent `events.jsonl` in that same root. Such research telemetry is not READY/PAPER order authority, but its existing persisted continuity should not be silently lost during recovery. `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1` currently has **13 regular files, 3,581,895,451 bytes, zero unsafe files**. These findings are not proof the complete writer graph or external cron ownership is closed; the FD sampling race prevents an absolute zero-writer claim.

**Git repair:** extend existing P0.12B `DOMAINS` by precisely `spot_v4_capital_rotation_v1`, retaining all previous domains, current two-timer pause/restore contract, disabled housekeeping, SHA-pinned legacy source and no LIVE/READY changes. Existing `safe_tree_items`, hash-pinned private copies, `reserve_bytes` and `isolated_restore` thereby apply unchanged to Capital Rotation `state.json`/`events.jsonl`. The expanded manifest should now include **19 research roots / approximately 4,408 files / 6,913,684,741 bytes** at the observed instant. Estimated two-copy reserve + 1 GiB is **14,901,111,306 bytes**, well below the contemporaneous free space; recheck capacity again **after quiescence**, not from historical totals.

**Offline tests:** 5 new synthetic tests cover the actual source-backed sidecar writer contract, exact inclusion once, preserved telemetry in enumerated restore manifest, capacity reserve positive/negative, and unsafe symlink rejection. Tests run in an isolated nonproduction temp checkout, no writer pause, no backup of live state, no economic SL change. Prior P0.12B 11-case protection, S7 and Phase6/7/8 suites require exact PR-head/merge SHA regression before accepting the fix.

**Residual real R2 blocker:** writer set / cron intersection must be independently closed and actual coordinated freeze + coherent PAPER ledger/Telegram ID state checkpoint and isolated restore must pass. Snapshotting 6.9 GB while writers are running is **not** acceptable. Root-owned release `07ed9ccc7d23294a3405dc5ca3d481793b220512` is inactive and does not automatically absorb this merged ops script. This patch adds no new scheduling or producer authority. **Deploy=HOLD pending real quiescence and state restore.**


## P0.12B Capital Rotation postmerge QA — 2026-10-21
Git fix PR [#1424](https://github.com/Shingiwoo/bottrade-spot/pull/1424) was merged at exact SHA `ef19c713bb12acf85d914a24c5869b6bc68d343c`. The reviewed recovery script at that SHA is SHA256 `33812647579e1703318086eedf61863494a144e81448ea5941a136c4af2f90ec`. Local VPS detached worktree at this **exact merge commit** was clean; **268/268 selected pytest PASS**, including five Capital Rotation state scope/recovery fixtures, eleven previous P0.12B tests and S7/S8/Phase6/7/8/READY regressions.

Nonsecret audit receipt: `/mnt/spot/research/ops_audit_receipts/agent/bs_p012b_capital_rotation_merge_20261021T1325Z.txt`, SHA256 `28387acab5ad821e514b66926739621a5dc049ba2942629d3ef762369441e770`. Existing production Phase6 source remains SHA256 `df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e`, both principal BS/PAPER timers `active/enabled`, housekeeping `inactive/disabled`. No P0.12B real maintenance execution, service/timer pause, mutable-state snapshot, ledger/Telegram reset, source cutover, BE or LIVE order was performed. `07ed9ccc` remains the earlier **inactive** release code candidate and does not auto-update from the newly merged P0.12B script.

**Goal achieved:** correct known **Capital Rotation research/UI writer checkpoint omission**, with enough measured disk capacity. **R2 deployment still NO-GO** until positively identified writer scheduler closure (including opaque cron effect), coherent checkpoint with stopped writers, isolated recovery of state+PAPER/Telegram dedup and safe timer resume/natural-cycle acceptance. **Audit=PASS; Git repair=PASS; source tests=268/268 PASS; deploy=HOLD; production verify=unchanged.**


## R2 direct Unified BS state-root coverage — 2026-10-21 (offline correction)
**Goal lock:** close the newly verified 12 *direct* Unified BS subprocess `--state-root` omissions in P0.12B, without touching production, running a writer drain or claiming that the cron/transitive writer graph is complete.

Read-only source-derived audit of the actual legacy `spot_v4_strategy_matrix_shadow_v1.py` identified **24 direct `state_root` assignments under `research/spot_v4_*`**, of which **12 existed outside** the 19-domain P0.12B manifest. The omitted set: `spot_v4_unified_invalidation_research_v1`, `spot_v4_final_qualification_inputs_v1`, `spot_v4_lane_parent_thesis_lifecycle_v1`, `spot_v4_lane_entry_timing_v1`, `spot_v4_lane_regime_remaining_move_v1`, `spot_v4_research_continuation_lane_v1`, `spot_v4_research_conversion_evidence_v1`, `spot_v4_blocker_taxonomy_research_v1`, `spot_v4_market_mover_forward_evidence_v1`, `spot_v4_market_pressure_resilience_evidence_v2_1`, `spot_v4_strategy_forward_validation_v1`, `spot_v4_lane_native_target_exit_v1`. All twelve root directories existed; root-only `lstat`/tree inspection found **38 regular files totaling 438,650,868 bytes**, with no unsafe items in this snapshot. The roots include Unified Invalidation and qualification input producers; references as source-declared `--state-root` outputs are stronger than arbitrary string mentions, but do not prove absence of other indirect writers.

**Scoped Git-only repair:** append exactly these 12 roots to the existing P0.12B `DOMAINS` and reuse its existing file manifest, symlink/hardlink denial, two-copy reserve and isolated restore logic. Total now **31 research roots**. Prior 19-root snapshot estimated `6,913,684,741` bytes; expected new volume at this timestamp is **7,352,335,609 bytes** with two copies + 1GiB reserve **15,778,413,042** (recalculate on VPS immediately before any real snapshot; source file sizes change every cycle). Zero existing roots removed, Capital Rotation remains included, Sonar historical temp file exclusion unchanged. The 2 active BS/PAPER timers and inactive housekeeping contract remain unchanged. No new scheduler, strategy, entry timing, SL economics, READY or LIVE authority.

**Limit:** This closes one identifiable *direct source-writer-output* coverage gap only. It does not establish active root-cron write-set closure, indirect subprocess outputs, a live process drain or a transactionally consistent backup. P0.12B remains a same-filesystem checkpoint procedure with `s8_paper_cutover_authorized=False` and must not be invoked until those real safety gates pass. Offline synthetic fail-closed tests include source-backed roots, 31-root manifest, missing-root/unsafe-link denial, capacity reserve and no housekeeping activation. Use local exact-SHA pytest and Git QA receipt; no paid hosted CI.
