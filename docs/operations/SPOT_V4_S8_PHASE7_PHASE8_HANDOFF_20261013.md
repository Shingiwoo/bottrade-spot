# HANDOFF — Spot S8 Phase 7–8 (2026-10-13)

**Last verified main before this handoff:** `91c7a6f0ad403c0d9de779f533400615b786f515`  
**Natural tested immutable source:** `c4ede52ea40b041528158a6e33daccfefe4b7c70`  
**Acceptance:** `PASS_DISCOVERY_THROUGH_PHASE6 / HOLD_PHASE7_PHASE8 / CANONICAL_READY_UNVERIFIED`.

## Proven results

Release c4ede staging PASS (2,868 Git blobs); protected S8 natural cycle PASS in **all 9** required stages: Pure, Fresh, Opportunity, Market, Invalidation, Generation, Entry Policy, Qualification Evidence and Final Qualification. All nine had `returncode=0`. Root receipt: `cycle_exit=0` and `rollback_verified=true`.

**Late-stage root forensic result (2026-10-12 20:28:29 UTC):**
- `LANE_PARENT_THESIS_LIFECYCLE_SIDECAR=FAIL_OPEN`, `returncode=1` (**first downstream blocker**).
- `LANE_ENTRY_TIMING_SIDECAR=SKIP_UPSTREAM_NOT_PASS`.
- `FINAL_TARGET_EXIT_PLAN_SIDECAR=FAIL_OPEN`, `returncode=1`.
- `CANONICAL_BS_PLAN_READY_SIDECAR=SKIP_UPSTREAM_NOT_PASS`.
- `STRATEGY_FORWARD_VALIDATION_SIDECAR=SKIP_SOURCE_MISSING`.
- `P4_FAST_PULLBACK_HOLDOUT_SIDECAR=SKIP_UPSTREAM_NOT_PASS`.
- No `latest.json` BS output verified at Parent Thesis, Lane Entry Timing, Target/Exit or Canonical Plan research roots.

**Do not misread** `PASS_BS_ALL_STAGES_READY_UNVERIFIED`: it certifies only those nine required stages and **terminal receipt presence**, not terminal PASS. Terminal itself skipped. Canonical READY was **not** established.

## Evidence paths (SentinelX readbacks)

- `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_RELEASE_STAGE_20261012.json`
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json` (Pure/Fresh PASS, Opportunity failed).
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_RELEASE_STAGE_20261012.json`
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_NATURAL_BS_20261012.json`
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json` (**priority**).

Do **not** rerun previously consumed b8fc/c4ede one-shot root operators or overwrite these evidence files.

## History and source

- [#1165](https://github.com/Shingiwoo/bottrade-spot/pull/1165): native process-group timeout and stage receipts.
- [#1166](https://github.com/Shingiwoo/bottrade-spot/pull/1166), [#1167](https://github.com/Shingiwoo/bottrade-spot/pull/1167): immutable b8fc staging/first BS-only one-shot.
- [#1169](https://github.com/Shingiwoo/bottrade-spot/pull/1169): protected Opportunity input paths.
- [#1170](https://github.com/Shingiwoo/bottrade-spot/pull/1170): Phase 2–6 input allowlist.
- [#1171](https://github.com/Shingiwoo/bottrade-spot/pull/1171): process cleanup test race fix, main source c4ede; 54 focused tests PASS.
- [#1172](https://github.com/Shingiwoo/bottrade-spot/pull/1172): c4ede once-only operator, 60 offline tests PASS and one natural 9/9 PASS.
- [#1173](https://github.com/Shingiwoo/bottrade-spot/pull/1173): verified natural report.
- [#1174](https://github.com/Shingiwoo/bottrade-spot/pull/1174): root-only late-stage forensic report; 7 focused tests PASS. Docs follow-up SHA `91c7a6f0...`.

## Confirmed vs suspected cause

**Confirmed:** parent thesis and target/exit children executed and exited 1; other statuses as above. Strategy Forward checked `script.is_file() or preregister.is_file()` and skipped, but which file was missing was **not** established.

**Strong hypothesis, not confirmed by child stderr:** In c4ede `scripts/spot_v4_strategy_matrix_shadow_v1.py`, Parent Thesis and Final Target/Exit sidecars pass only `--state-root`. Child required input defaults still point to legacy `/home/coin_screener_v4_0_0_rc1_1/research`, while S8 enforces `ProtectHome=yes` and uses BS protected `/var/lib/bottrade-spot-s8/bs/research`. Do not claim a specific historical exception without its stderr evidence.

## Next safe work (20-minute sessions)

1. Read current Git/docs/SOP `SOP-ANALISIS-CRYPTO-v2.1.md` and V2.2 entry timing addendum; recheck read-only VPS conditions and receipts.
2. Audit and explicitly bind **S8-only** Phase 7–8 child input flags: Parent Thesis generation/qualification/evidence; Lane Timing qualification/evidence/parent; Regime timing/market/evidence/qualification; Target/Exit qualification/evidence/parent/timing; Native Exit s7/phase7/evidence; Canonical Plan target/qualification/market/opportunity/parent/timing, plus carefully reviewed authority/consumer paths.
3. Preserve **legacy CLI parity**, protected BS exact-root guard, `ProtectHome`, no PAPER runtime access. `authority-state` missing/invalid must remain fail-closed `CANONICAL_PENDING`. Do not fabricate Strategy Forward `preregister.json`.
4. Git-first minimal patch, focused synthetic tests, document tests and merge SHA. **No Phase 7–8 patch has been implemented yet.**
5. Any later runtime proof requires a **new** immutable SHA and **new** root once-only guarded BS operator/receipt. Never rerun used operators. Prove canonical plan state and same-cycle identity before claiming READY; keep PAPER/Telegram/BE/LIVE outside scope.

**Last successfully checked VPS state:** 5 candidate S8 services inactive/disabled, 3 legacy timers active/enabled, BS pointer `1dfe2c31`, broker `3b433d67`, PAPER `51f13dc2`, temp drop-ins absent, approval guard absent. New read-only service check during handoff was blocked by tool safety checks, so treat this as **last verified**, not current real-time status.
