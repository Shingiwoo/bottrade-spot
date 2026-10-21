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
