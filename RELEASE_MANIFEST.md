## 2026-10-22 — Capital Rotation S8 runtime dependency audit (NOT DEPLOYED)
- CHANGE_ID SPOT_V4_CR_S8_DEPENDENCY_AUDIT_20261022: source-only read-only journal and effective systemd service identity observer plus synthetic tests.
- Trusted S8 Paper runs as spotv4paper but inline Micro Sonar requires root before it can drop to spotv4micro. Upstream fail-closed gating holds Major Mover and Capital Rotation; 120/120 journal cycles confirmed. Do NOT elevate paper to root or disable sandbox.
- Source regression 407 PASS + 39 subtests, 1 skipped. No production service, historical data, canonical order, journal or permission changes.
- Runbook: docs/operations/SPOT_V4_CR_S8_MICRO_DEPENDENCY_AUDIT_20261022.md. Separately gated 1H/D1 history and log archive actions remain unapproved.

## 2026-10-22 — Capital Rotation bounded 1H/D1 operator release preflight (NOT DEPLOYED)
- CHANGE_ID SPOT_V4_CR_RECOVERY_PREFLIGHT_20261022. Added scripts/spot_v4_cr_recovery_release_preflight_v1.py and independent synthetic tests; all outputs strictly read-only, execution_allowed=false.
- 395 Capital Rotation tests PASS and 39 subtests PASS; 1 skipped. Historical Oct 5 1H daily archive ZIP HTTP404 now demoted to advisory only if normalized candle continuity independently proves it covered; any unknown/recent failure or internal hole HOLDs.
- VPS read-only 06:00Z: BTC/ETH each 389 missing 1H and 8 missing D1; first 96-hour/4-day tranches verified. Event archive copy disk gate eligible at 130.311GiB, but writer and copy not run. Official D1 operator still requires external exact-SHA authorization; 1H equivalent is pending.
- Runbook docs/operations/SPOT_V4_CR_RECOVERY_RELEASE_PREFLIGHT_20261022.md. Trading canonical order authority unchanged.

## 2026-10-22 — Capital Rotation lifecycle acceptance hardening (NOT DEPLOYED)
- CHANGE_ID SPOT_V4_CR_LIFECYCLE_INTEGRITY_GATES_20261022. Anchored manifest-vs-normalized tail checks, full copy-archive chain audit, orphan detection, exclusive copy lock and shadow event-writer lock. Existing spot/delisting/canonical authority unchanged.
- Observational VPS evidence: BTC/ETH 1H missing 387 closed bars, D1 missing 8, normalized checkpoints match manifests; free disk 120.252 GiB. No writer permission/market or data mutation.
- Existing active writer does not yet use new advisory lock. True rotation and production backfill explicitly not activated. See docs/operations/SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1_20261022.md and docs/operations/SPOT_V4_CAPITAL_ROTATION_ROLLING_HEALTH_20261022.md.

## 2026-10-22 — Capital Rotation bounded gap recovery (NOT DEPLOYED)
- CHANGE_ID SPOT_V4_CR_BOUNDED_REST_TAIL_RECOVERY_20261022; existing Market Data & Intelligence/Capital Rotation owner, source-only. Default 7-day REST tail unchanged; optional 8–30d is bounded to 1–10 unique explicit symbols, single worker, original exact-pair delisting preflight and closed bar checks. Active `events.jsonl` storage is measured but never rotated/pruned.
- 353 focused tests PASS, 39 subtests PASS, 1 skipped. Read-only VPS preview: 386 1H and 8 D1 candles missing for BTC/ETH; disk WARN at 121.534 GiB free. Official D1 operator reports `execution_allowed=false` despite valid dry-run tranche.
- No original market source, manifest, app runtime, services, Web, READY/PAPER/BE/Telegram/live, scheduler or storage bytes changed. Not a release approval. See `docs/operations/SPOT_V4_CR_BOUNDED_REST_TAIL_RECOVERY_20261022.md`.


## 2026-10-22 — Capital Rotation event-archive COPY source (NOT DEPLOYED)
- CHANGE_ID SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1_20261022. One bounded immutable gzip snapshot of complete Capital Rotation JSONL events per approved invocation; SHA-256 and decompression verification, atomic manifest, append-safe source checks and 130 GiB free disk gate.
- Preview is read-only. Archive COPY is not a rotation and reclaims 0 bytes; active `events.jsonl` and writer remain intact. Deployment and deletion forbidden without independent exact-source operator approval and all consumer compatibility checks.
- No READY, PAPER, BE, live trading, market history or scheduler changes. See `docs/operations/SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1_20261022.md`.


## 2026-10-22 — Capital Rotation Spot pre-download delist filter
- CHANGE_ID SPOT_V4_CR_PRE_DOWNLOAD_SPOT_DELIST_GUARD_20261022. Source-only preflight before historical downloader; separate read-only Binance market data API key, otherwise fail closed. Trusted operator/services unaffected. 23 tests PASS. See docs/operations/SPOT_V4_CR_PRE_DOWNLOAD_DELIST_GUARD_20261022.md.

## 2026-10-22 — Capital Rotation read-only rolling health
- CHANGE_ID SPOT_V4_CR_ROLLING_HEALTH_20261022. Dedicated optional hour timer with read-only sandbox and no network. Existing denied historical writer is not invoked or scheduled. Docs: docs/operations/SPOT_V4_CAPITAL_ROTATION_ROLLING_HEALTH_20261022.md.

## 2026-10-22 — S8 Sonar 45s bounded sidecar budget
- CHANGE_ID SPOT_V4_S8_UNIFIED_SONAR_MEASURED_TIMEOUT_45S_20261022. Existing analytics-only Unified Attention Sonar child in strategy matrix orchestration.
- Evidence 17.993s full isolated real-size replay PASS vs original 15s hard kill (four of four post-optimization real cycles timeout). 45s bounded budget, same FAIL_OPEN and decision authority NONE; no BE/market orders or service/timer changes. 37 tests PASS.
- Runbook docs/operations/SPOT_V4_S8_SONAR_MEASURED_45S_TIMEOUT_20261022.md, rollback single file only.

## 2026-10-21 — S8 Sonar owned-state performance source experiment
- CHANGE_ID SPOT_V4_S8_SONAR_OWNED_STATE_PERFORMANCE_20261021. Existing Unified Attention Sonar observer only.
- Optional `owned_prior_state=False` retains default deepcopy; CLI freshly loaded v1/v2 JSON dicts explicitly opt in to reuse. All consumer JSON/registration/timestamp/milestone contracts unchanged.
- 37 tests PASS. Read-only real-size memory benchmark: v1 3.79x, v2 3.35x tracker-only speedup; summary SHA matches. Fixed 15s timeout untouched, end-to-end gate NOT CLEARED. SOURCE-ONLY, NO RUNTIME DEPLOY.
- Operations evidence docs/operations/SPOT_V4_S8_SONAR_OWNED_STATE_PERFORMANCE_20261021.md; issue #1438.

## 2026-10-21 — P0 D1 default backup directory trust closure
- CHANGE_ID SPOT_V4_CR_P0_D1_PRIVATE_BACKUP_DIRECTORY_20261021; existing Capital Rotation on-demand original-owner guarded D1 operator only.
- Root-owned private child /var/backups/spot-v4-cr-d1-tranches/d1-operator-private-backups-v1 (0700) replaces permissive 0755 receipt parent as backup default. Fail closed for symlink, nonroot ownership or group/world access. Existing normal resource and data/canonical owners, Web 8877, PAPER/READY/BE/Telegram/LIVE unchanged.
- Tests 70 PASS +3 subtests; no source-data mutation or background job. Runbook docs/operations/SPOT_V4_CR_P0_D1_PRIVATE_BACKUP_ROOT_20261021.md.

## 2026-10-21 — WATCH v1.1 L0/S8 OS trust and preapproval recovery inventory, no release
- SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_ROLLBACK_20261021: guarded read-only 2958-file source check, five original systemd effective fragment/drop-in hashes, original active bridge/writer/reader, existing venv and v1.0 ledger receipt inventory. Actual VPS receipt 0600 HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK. 17 focused synthetic tests PASS.
- Writer root/network access and absence of tested signed-ledger/service rollback remain blocking. A ledger hash is not an atomic backup; original release presence alone is not rehearsal. No independent promotion approval, new /opt source/venv, service cutover, orders or Webanalisa activation.
- Independent S8 security/AF_UNIX broker/rollback review, source approval, VENV-only operator and Bottrade native Web 8877 dual-reader-FIRST remain pending. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md.

## 2026-10-21 — L0/S8 WATCH complete-app SOURCE admission gate, NOT STAGED
- Change SPOT_V4_L0_S8_WATCH_V11_INERT_SOURCE_ADMISSION_20261021. Read-only actual preflight verifies exact original 2,958 file fingerprint plus 2,958 private snapshot hashes and sole WATCH v1.1 delta. New explicit source-only root stage operator requires independently issued scoped no-venv/no-cutover/no-trade approval and atomic Linux renameat2 NOREPLACE before any /opt candidate exists.
- 16 focused hermetic tests PASS; root-private 0600 receipt HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT. New release remains ABSENT, no staging/venv/pip, no original BS/Signal Dev/Web 8877 or Webanalisa 8866/READY/PAPER/BE/LIVE/orders touched.
- Still need independent security owner approval, full S8 OS/ELF/credential/rollback and Bottrade Web 8877 reader-FIRST. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_INERT_FULL_APP_RELEASE_ADMISSION_20261021.md.

## 2026-10-21 — L0/S8 complete WATCH v1.1 app source copied to INERT private staging, NOT RELEASED
- Change SPOT_V4_L0_S8_WATCH_V11_COMPLETE_APP_SOURCE_SNAPSHOT_20261021. Original immutable app 2,958 root-owned files verified against pinned full-tree SHA 39ceda87e8e2d7d806750c68220b094558a1d330b426fb81fd19830c08490982. Private protected staging copy has 2,958 exact source/asset file SHA matches; only WATCH source differs with reviewed v1.1 SHA. Manifest S8_FULL_APP_FILES.sha256.json SHA 30137c769fdc34a525c9aa67f8fa1c74f6a22b94897cc395d624e9f3cb60e6d0; thirteen focused tests PASS.
- This is NOT /opt release assembly, NOT venv installation, NOT S8/rollback approval. Proposed new /opt/bottrade-spot/releases/b6834f67acda092a53fa57bb9180762a8ad8f3fa remains ABSENT, and no root operator approval exists. Service/bridge/research/READY/PAPER/BE/LIVE and disabled Webanalisa 8866 unchanged.
- Need independent executable full-app release promotion review, exact modes/provenance/OS S8/rollback and native Web 8877 dual-reader-first. Details docs/operations/SPOT_V4_L0_S8_WATCH_V11_COMPLETE_INERT_APP_SOURCE_SNAPSHOT_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 offline VENV-only operator SOURCE, NOT EXECUTED
- Change SPOT_V4_L0_S8_WATCH_V11_OFFLINE_VENV_OPERATOR_20261021. New dual-mode default read-only preflight and separate root VENV-only operator mode bound to exact 18 wheel SHA values, source-only plan, NEW immutable release ID and Python 3.14 hash. Requires independent full source 2,500–6,000-file SHA manifest and distinct root-owned no-cutover/no-trade approval before any installation.
- Real VPS preflight HOLD_NEW_FULL_SOURCE_OR_INDEPENDENT_OPERATOR_APPROVAL (new full release and approval absent), 15 focused tests PASS, root-protected receipt 0600. No pip installation, new venv or active runtime modifications. No S8 executable release approval.
- Remain pending original full source trust, ELF/network/credentials/AF_UNIX and rollback, Bottrade Web 8877 native dual-reader FIRST, original L2 natural receipts. Webanalisa 8866 stays OFF. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_VENV_ONLY_OPERATOR_INSTALLER_20261021.md.

## 2026-10-21 — P0 original Capital Rotation D1 downloader dry-run write-safety
- Change ID SPOT_V4_CR_P0_CANONICAL_BACKFILL_DRYRUN_NO_WRITE_20261021. Existing #1 Market Data & Intelligence original one-shot `scripts/spot_v4_capital_rotation_backfill_v1.py`; fix dry-run manifest write-before-check hazard only.
- Explicit symbol dry-run now reads/plans only; no universe.json/summary.json directory creation or overwrite, no Binance fetch. Normal archive backfill semantics unchanged.
- 60 focused tests PASS. No active root PAPER/READY/BE/Telegram/LIVE/Web/collector modified, production D1 resource HOLD unchanged. Runbook: docs/operations/SPOT_V4_CR_P0_TRUE_DRY_RUN_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 PEP 508 source-only wheel dependency closure PASS
- Change SPOT_V4_L0_S8_WATCH_V11_WHEEL_PEP508_CLOSURE_20261021. Exact source-only offline installation plan SHA + 18 wheel binary SHA/4360 RECORD checks reverified. For target CPython 3.14.4 Linux x86_64, 128 declared Requires-Dist, 13 active requirements all satisfied, 115 inactive optional/conditional. No missing or version conflicts.
- 17 focused tests PASS and natural VPS protected 0600 receipt. No pip, venv, new executable release, service restart, original BS/Signal Dev/Web change, Binance order, READY/PAPER/BE/LIVE or Webanalisa activation. Source PASS is NOT release authorization.
- Need new approved source-bound final-path installer, S8 OS/credential/ELF+rollback and Web 8877 native 1.0/1.1 reader FIRST. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_PEP508_DEPENDENCY_CLOSURE_20261021.md.

## 2026-10-21 — Capital Rotation P0 D1 validated producer Python (source-only)
- Change ID SPOT_V4_CR_P0_D1_TRUSTED_PRODUCER_PYTHON_20261021; existing Market Data & Intelligence one-shot D1 operator only.
- Replace untrusted ambient sys.executable child downloader with explicitly checked existing root-owned venv using isolated Python -I; prebackup pandas/requests/original source import sanity and sanitized subprocess environment. No new service/collector/package/purchase or active PAPER/READY/BE/LIVE runtime changes.
- 65 focused tests plus 3 subtests PASS. Exact reviewed Git source staging pending and actual D1 write HOLD under original disk free >=120 GiB and load1 <=1.5. Source evidence and tests: docs/operations/SPOT_V4_CR_P0_D1_TRUSTED_PYTHON_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 protected offline installer PLAN only
- Change SPOT_V4_L0_S8_WATCH_V11_SOURCE_PINNED_OFFLINE_INSTALL_PLAN_20261021. Protected plan under root audit staging contains 18 exact SHA256-hashed package pin declarations and non-executed offline pip argv, verified against original-preserving 21-file source overlay and actual 18 wheel binaries/4360 RECORD hashes. Ten hermetic tests PASS.
- New deterministic candidate ID b6834f67acda092a53fa57bb9180762a8ad8f3fa not present under /opt. NO installer executed, no venv, no pip, no original service/source/ledger/Webanalisa or trading change. Explicit release and S8 approval FALSE.
- Next separately reviewed actual final path installer and S8 full OS/native/dependency/rollback acceptance; Bottrade Web 8877 dual-reader FIRST. Details docs/operations/SPOT_V4_L0_S8_WATCH_V11_SOURCE_PINNED_OFFLINE_INSTALL_PLAN_20261021.md.

## 2026-10-21 — Capital Rotation P0 standalone monthly target inventory in original D1 operator
- Change ID `SPOT_V4_CR_P0_D1_STDLIB_MONTH_TARGETS_20261021`. Corrected transitive market-package dependency in scoped D1 rollback file list to local bounded date arithmetic; no collector, scheduler, Binance operation, dataset mutation or paid API.
- 62 focused source/regression tests and 3 subtests PASS, including no-site-packages bare Python. Existing source-root SHA, original DQ1B load/disk/RAM, 4-day bounds, original data owner and PAPER/READY/BE/Telegram/live unchanged. New exact trusted source must replace unusable prior staged candidate before even a resource-gated run.
- Data deployment remains HOLD; no actual D1 source written.

## 2026-10-21 — L0/S8 WATCH v1.1 binary wheel audit PASS / release HOLD
- Change SPOT_V4_L0_S8_WATCH_18_LOCAL_WHEEL_BYTES_20261021. Verified 18/18 actual archived wheel SHA256 bytes in protected P2A staging against original G2 18-hash declarations; 18 ZIP/metadata/target cp314 x86_64 checks PASS and 4360 internal RECORD hashes verified. 11 focused tests PASS; receipt 0600.
- This proves historical wheel artifacts exist, not that old G2 db637 installer is valid for new WATCH. No executable release/venv created or authorized, no service/bridge/market/order or Webanalisa change. Release_approved=false.
- Future independent new exact source-pinned offline installer, complete S8 venv/ACL/credential/network/rollback and Bottrade Web native v1.0/v1.1 reader-first. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_LOCAL_WHEEL_BINARY_ATTESTATION_20261021.md.

## 2026-10-21 — P0 guarded D1 operator multi-month rollback closure
- Change ID SPOT_V4_CR_P0_D1_MULTIMONTH_ROLLBACK_CLOSURE_20261021. Existing one-shot Capital Rotation #1 owner operator only; closes partition rollback coverage for <=4-day window over month/year boundary, restores all normalized monthly partitions and manifest with byte/UID/GID/mode proof, drops only newly created failed-partition files.
- 61 focused tests + 3 subtests PASS; original market archive source, PAPER/READY/BE/Telegram/LIVE, Web 8877, scheduler, APIs, scoring unchanged. Root-protected exact-sha release required before any future guarded write.
- No deletion of mixed QA candidates, events or research logs. Original disk free requirement >=120 GiB and load1 <=1.5 remain, hence D1 data recovery HOLD. Runbook docs/operations/SPOT_V4_CR_P0_D1_MULTIMONTH_ROLLBACK_20261021.md.

## 2026-10-21 — L0/S8 historical SHA-pinned wheel declaration review, NOT DEPLOYED
- Change SPOT_V4_L0_S8_WATCH_WHEEL_DECLARATIONS_20261021. Existing reviewed installer bound to historical db637, not new v1.1 WATCH overlay. Embedded hash declarations 18/18, direct requirements covered 13/13; actual binary wheel files verified 0. Historical script must NOT be run for v1.1.
- New read-only no-pip no-network verifier with 10 focused tests PASS, root-protected report 0600. No new executable venv, service/bridge/production source change, market calls or orders. Release remains HOLD until independent wheel artifacts, source-repinned installer, final path venv, full S8 and reader-first Web/rollback gates.
- Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_HISTORICAL_WHEEL_LOCK_REUSE_GATE_20261021.md; Webanalisa stays OFF.

## 2026-10-21 — L0/S8 WATCH v1.1 original venv trust source audit, NOT DEPLOYED
- Change SPOT_V4_L0_S8_WATCH_VENV_RELOCATION_20261021: exact active immutable release direct Python and requirements SHA pinned, 19 installed distributions, 13 direct requirement lock pins match, 4843 wheel RECORD SHA entries PASS, 0 real hash mismatches, no root DAC or symlink anomalies.
- HOLD: twelve CLI launcher shebangs and pyvenv.cfg command reference previous release 3b433d67, not active ae933d84. Six installed distributions outside direct requirements need independent provenance. No active source or venv modification, release activation or tested rollback. New executable release requires correctly located rebuilt hash-pinned venv and separate S8 trust/rollback acceptance; Bottrade 8877 dual-schema reader FIRST.
- Eleven hermetic tests PASS. Protected receipt: /mnt/spot/research/ops_audit_receipts/root/l0_s8_native_watch_venv_verified_record_20261021T0845Z.json. Full runbook docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_VENV_RELOCATION_AND_ROLLBACK_GATE_20261021.md. Webanalisa 8866 stays disabled.

## 2026-10-21 — Capital Rotation P0 operator-gated D1 tranche repair (source-only)
- Change ID `SPOT_V4_CR_P0_D1_GUARDED_TRANCHE_OPERATOR_20261021`. Existing owner #1 Market Data & Intelligence, existing Canonical Binance archive backfill, no new scanner, daemon, scheduler, REST tail, Web or trading authority. Source-only `scripts/ops/spot_v4_cr_p0_d1_guarded_tranche_operator_v1.py`, focused tests, runbook.
- Default preview has zero requests/writes. Explicit execution (NOT APPROVED YET) only after original resource PASS, existing daily cutoff + 8-bar continuity, <=4 UTC closed days, <=10 symbols, exact SHA from root-only trusted release, backup/rollback, second preflight under file lock and post-write checkpoint validation.
- BTC+ETH first-tranche preview source PASS, host resource HOLD. 51 focused regression tests PASS; no original /app, Canonical PAPER/READY, producer history, research state or Web 8877 changed. See docs/operations/SPOT_V4_CR_P0_GUARDED_D1_TRANCHE_OPERATOR_20261021.md.

## 2026-10-21 - L0/S8 isolated minimal Stage WATCH v1.1 source overlay, no release
- Change SPOT_V4_L0_L2_WATCH_V11_INERT_SOURCE_OVERLAY_20261021. Original SHA-pinned Stage active release retained; protected staging contains 21 original imported local Python modules, ONLY native WATCH v1.1 changed. Artifact has no venv or executable release, manifest mode 0600, no bridge/production changes. Nine focused tests PASS.
- NOT DEPLOYED; no S8 release/rollback approval. Complete runtime/venv/credential/egress checks and Bottrade Web native dual-schema reader release must precede Stage. Webanalisa 8866 stays disabled. Source report docs/operations/SPOT_V4_L0_L2_MINIMAL_WATCH_V11_INERT_SOURCE_OVERLAY_20261021.md.

## 2026-10-21 — L0/S8 L2 transitive WATCH import closure HOLD, source only
- Change SPOT_V4_L0_L2_WATCH_DEPENDENCY_CLOSURE_20261021: original five immutable Stage source pins remain verified, but original full local import closure 21 vs Git 22 with 3 unreviewed modified modules and 1 additional telemetry module. Intended WATCH v1.1 is separate from those drifts.
- Added on-demand AST-only source comparison utility and 10 hermetic unittest cases PASS, commit-pinned protected VPS receipt HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED. No executable release, dependency replacement, original BS/Signal Dev/Web restart, Webanalisa start, market/order/READY/PAPER/BE/LIVE change.
- Next approval requires reviewed full package/dependency manifest, S8 ACL/credential/venv and rollback checks plus reader-first Web dual-schema release. Runbook docs/operations/SPOT_V4_L0_L2_NATIVE_WATCH_TRANSITIVE_DEPENDENCY_GATE_20261021.md.

## 2026-10-21 — Capital Rotation D1 source month-boundary repair; nonexecuting chronological batch planner
- Change ID `SPOT_V4_CR_P0_D1_TRANCHE_PREVIEW_20261021`. Existing Capital Rotation #1 owner only: bounded DQ1B source reader correctness repair plus separate **one-shot read-only internal ops planner**, tests and release evidence docs. No separate scanner, state pipeline, scheduler, Binance ingestion, funded API or trading owner.
- Real VPS 466 historical D1 symbol directories: 406 with Oct 5 latest UTC close; 60 without October file. BTC/ETH 8 consecutive bars across Sep/Oct after fix. 15 closed-day gap Oct 6–20 implies proposed 4,4,4,3 daily segments; planner never writes or executes. Original producer remains stale.
- 27 focused regression/negative tests PASS, original DQ1B `MAX_MISSING_DAYS=4` and source-resource gates unchanged; live backfill/deployment **HOLD** due load1 and disk free below original limits and separate guarded chunk execution still unapproved. All active /app/PAPER/READY/Web/order sources untouched.
- Runbook: docs/operations/SPOT_V4_CR_P0_D1_TRANCHE_PREVIEW_20261021.md.

## 2026-10-21 — L0/S8 L2 WATCH v1.1 single-pinned-file delta source review only
- Change: SPOT_V4_L2_WATCH_V11_ONE_PIN_DELTA_GATE_20261021, after actual active bridge and immutable child provenance review. Original five-file bridge SHA pin source scope: FOUR files fully unchanged by reviewed Git, only the native WATCH receipt builder differs (v1.0 SHA cd01a7bc... -> v1.1 SHA 23612687...). Candidate Bottrade dual-reader source SHA f2bfe16d... differs from current active Web SHA 84c4b9d0....
- Exact source-only offline gate added under scripts/ops and 11 focused unittest methods PASS; legacy signed builder preserved as hash-pinned pure test fixture, no live receipt write. Protected source-delta report mode 0600. NO staged executable immutable release, NO venv copy, NO change to bridge/active release/Web 8877/Unified BS/Signal Dev/Webanalisa 8866. Source PASS is NOT S8 or deployment authorization.
- Before deployment a separately reviewed new immutable Stage release, full security/credential/ACL/rollback checks and dual-schema Bottrade native consumer release are mandatory; L2 remains PARTIAL. Operations scope docs/operations/SPOT_V4_L2_WATCH_V11_SINGLE_PINNED_DELTA_REVIEW_20261021.md.

## 2026-10-21 — Capital Rotation P0 D1 freshness Web evidence; no market ingestion
- Change ID SPOT_V4_CR_P0_D1_DATA_QUALITY_WEB_20261021. Add pure existing Web read model `spot_v4_web/cr_data_freshness_v1.py`, modified existing GET/app read projection and same CR HTML/JS; tests/runbook. Web-only presentation, no new logical component, scheduler, collector, score, original PAPER/READY/Telegram/BE/LIVE change.
- Archive UTC cutoffs validated on BTC/ETH latest existing D1 gzip; Oct 5 last close vs Oct 20 expected; memory 15.3-day old; 7D NOT READY, fail closed. UI cache asset v8. One-shot source QA and exact protected presentation release with rollback required before claim of PROD pass.
- DQ1B backfill blocked under source load/disk/gap limits; avoid bypass. More details: docs/operations/SPOT_V4_CR_P0_D1_FRESHNESS_WEB_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 active bridge proof; source-only, no deployment
- Change SPOT_V4_L2_ACTIVE_BRIDGE_PROVENANCE_20261021. Existing preflight tool now attests root-owned active BS immutable bridge and the exact five Stage release SHA pins through AST-only inspection, with same-Stage-path guard. Total 13 focused tests PASS.
- Active bridge SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542 resolves to immutable release ae933d84a15888a24151c02f83310042b1e15a3d, native Stage schema v1.0 SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20. Active Web native reader old v1.0 SHA256 84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8. Release v1.1 remains HOLD until independent new immutable Stage plus coordinated Web consumer and S8 safety acceptance.
- Protected natural audit mode 0600, no deployed artifact or service mutation, no READY/PAPER/BE/LIVE or order. Runbook docs/operations/SPOT_V4_L2_WATCH_V11_RUNTIME_RELEASE_PIN_GATE_20261021.md.

## 2026-10-21 — L0/S8 L2 native WATCH v1.1 preflight, SOURCE ONLY / RUNTIME HOLD
- Change ID SPOT_V4_L2_WATCH_V11_RUNTIME_PREFLIGHT_20261021. Adds only on-demand, no-network, explicit source SHA256 pin verification for actual Stage WATCH writer and Bottrade native reader, plus last signed legacy/new WATCH receipt; source-only ops helper and eight hermetic standard-library tests PASS.
- Production Stage writer v1.1 module unresolved at presumed active original BS package import path. Active Bottrade Web native WATCH reader SHA is old v1.0 only, while currently signed original WATCH v1.0 receipts remain valid. VPS protected preflight returns HOLD_DO_NOT_DEPLOY_WATCH_V11 (exit 2, receipt mode 0600). NO stage v1.1 or reader v1.1 release, NO original BS/Signal Dev/Web/Webanalisa service change, NO REST market call, READY/PAPER/BE/LIVE mutation or order.
- Even a future pin PASS would only allow separate L0/S8 source review; independently vetted immutable release/rollback, owner resolution and source trust are required. Runbook docs/operations/SPOT_V4_L2_WATCH_V11_RUNTIME_RELEASE_PIN_GATE_20261021.md; L2 remains PARTIAL.

## 2026-10-21 — P0 Capital Rotation current causal Web RS observation; trusted presentation release
- Change ID `SPOT_V4_CR_P0_WEB_RS_OBSERVATION_20261021`. Exact code scope: existing `spot_v4_web/app.py`, existing CR JS/HTML, new pure `spot_v4_web/cr_live_rs_observation_v1.py` (same Web logical component), regression tests and runbook. No changes to producer, original `/app`, canonical READY/PAPER/BE/Telegram/LIVE or scheduler.
- Strict causal closed-bar 1H RS vs BTC pp visible read-only as-of Web request; missing data remains UNAVAILABLE; scoring and research states immutable. Web deployment only after exact trusted release and rollback proof, not inferred from Git merge.
- Source owner Market Data & Intelligence input, Presentation Web read-only output. API budget $0. See docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_WEB_RS_OBSERVATION_20261021.md.

## 2026-10-21 — P0 Capital Rotation existing root source-trust gate, NO PROD DEPLOY
- Existing Market Data & Intelligence Capital Rotation owner. Extended on-demand original two-file RS compatibility staging guard to assess import ancestor directories, Python/bytecode/extension file direct-write access, non-root ownership, write bits and symlinks. No API additions, collectors, service/ACL/PAPER/READY/BE changes.
- Source QA 50 focused tests PASS. Actual original code trust FAIL: UID 994 can write 827/923 surveyed source/bytecode files; seven writable dirs; 495 non-root-owned; 760 group/world write-bit files (overlapping categories). Stage candidate remains NOT_DEPLOYED; Web UI original unchanged. Requires separately reviewed root-trusted immutable release, dependency closure, backups, natural-cycle cutover and rollback.
- Docs: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_RS_ONLY_SCOPED_RELEASE_20261021.md.

## 2026-10-21 — Capital Rotation RS-only P0 candidate (NO PRODUCTION DEPLOY)
- Existing owner #1 Capital Rotation, same original PAPER root sidecar. Two-file targeted compatibility staging, original SHA pinning, AST unchanged-function checks, baseline/candidate isolated natural-source T0 comparison, no writer mutation. Candidate script hashes 94c41d16c68b5f15e97709e09de248f174c6a9f2321b86d621bc408b8d37f577 (live context), 736d0fa859f182de1865e321ed81d776082ebb12f50e7c2141a899860c2286c7 (runner).
- All other live components byte/semantic-equivalent in isolated sample; 68 candidate RS values versus 0 baseline. Causal future/stale/unverified RS rejected. P0 staged PASS; **DEPLOY BLOCKED** because original root code ancestor directories are writable by nonroot SentinelX, violating exact-source trust. No timer, ACL, original /app sources, READY/PAPER/Telegram/BE/LIVE or production Web changed.
- Runbook: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_RS_ONLY_SCOPED_RELEASE_20261021.md; requires original root source-trust repair and tested rollback before any cutover.

## 2026-10-21 — Capital Rotation P0 producer-wiring attestation, NO DEPLOY
- Change ID SPOT_V4_CAPITAL_ROTATION_P0_PRODUCER_WIRING_PROOF_20261021; existing Market Data & Intelligence owner, on-demand CLI adjustment, three new deterministic tests, source-acceptance report, changelog/manifest only. 40 focused pytest PASS. Original root-owned PAPER+Capital Rotation sidecar intact, no order/PAPER/READY/BE/Telegram mutation.
- Original runner SHA-256 5733295ce2f5ce9e7fe4c6222385c9ba0e167cb6858199e7de63da6be1a2a61f lacks `unified_market_context` wiring, new isolated source demonstrates RS improvement 0→68 candidate rows; multi-horizon 7D remains unavailable due 406 stale daily source rows.
- Git source only, original runtime 8877 HTTP 200; production rollout remains HOLD until scoped root-trusted exact SHA, backup/restored rollback, PAPER owner isolation and natural-cycle acceptance. Runbook docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_PRODUCER_WIRING_SOURCE_ACCEPTANCE_20261021.md.

## 2026-10-21 — Capital Rotation P0 source-only evidence audit (NOT DEPLOYED)
- Change ID SPOT_V4_CAPITAL_ROTATION_V2_P0_ROADMAP_20261021, starting Git main 12cb0a165273807ac287095cc2d681502b6c5ecb; PR #1369 (DRAFT). Scope: new read-only CLI, 6 focused P0 diagnostics tests, frozen-architecture P0–P6 roadmap; **no executable producer, UI, scheduler, market request, trading or storage mutation**.
- P0 audit on existing VPS read-only data: 69 admissible Unified Market Context RS rows not projected into Capital Rotation, 390 coin / 20 sector, runtime schema 1.0.0 vs current source 1.8.0/1.7.0, 15-day old historical-memory anchor (policy unconfirmed), and 3.48GB event file (retention not modified).
- 37 focused pytest PASS, canonical governance and documentation-sync checks must pass before PR review. **PROD RELEASE = HOLD**, rollback N/A until a separately scoped and proven deployment; exact-SHA/source parity and S7/S8 dependency boundary remain future release gates. No paid hosted CI.

## 2026-10-20 — L3.3 independent functional Native rollback release: source and private-copy PASS

- Produced an independent, pinned 205MB functional Native rollback release from the original prior writer and venv, instead of reusing the primary L3.2 writer. A separate archive-aware recovery adapter implements signed-history read, immutable segment rollover, idempotent append, and ENOSPC/partial write/fsync crash handling; original Stage/Opportunity decision logic remains the old known-good release. Pinned 5-file bridge/source verification PASS with unchanged original production bridge.
- **278 focused tests PASS.** In a copy of the original 287 signed Native receipts, primary source archived the 287 and added copy-only #288, independent rollback appended #289, primary resumed with #290; both verified all 290 across immutable archive and active, dedup preserved, no real production writes or Binance/API requests. Old active-only writer remains categorically unsafe after a real archive.
- Root-only inactive rollback bridge /mnt/spot/research/ops_audit_receipts/root/staging/l3_functional_rollback_20261020/functional_rollback_bridge.py SHA256 ca9930a90ae731a965eaad58b62f1313a65f0003231d52570f337f60f4492707; fallback writer SHA256 8c6d056321674f1650afb1bf36978e09a1edb36dd4afd8f5a3de05980ba14df3, helper 36d6048248fae0ae2e3ba6c11334316606aaf3a51108e9ab639d1ad3ffcb2e6e. L3.3 rollback functional source/inert release PASS, L3.4 production cutover and genuine next receipt NOT STARTED. Full acceptance and rollback contract docs/operations/SPOT_V4_L3_FUNCTIONAL_ARCHIVE_ROLLBACK_RELEASE_20261020.md.

## 2026-10-20 — L3.3 exact immutable Native release candidate and archive-safe recovery (NO LIVE CUTOVER)

- Located actual original Native writer via current Unified BS active-native bridge, not older original app Opportunity script. Active immutable release 5fa1d5ee... Native writer SHA 352cbf86... exactly matches Git parent of PR #1334, with four matching source dependencies. Built and attested a new root-trusted 205MB full inactive immutable candidate release ae933d84... with only exact Git L3 writer+archive helper changed, and a five-file pinned inactive bridge. Candidate dependency imports and focused 270 source regressions PASS.
- Protected inactive fail-closed recovery bridge verified all 288 signed receipts (287 exact original-copy archived plus one synthetic copy-only) without a write and denied tampered archives; this protects history but cannot resume functional Native append. The original old active-only writer would lose 287 archived records on simple downgrade. **Functional archive-aware rollback remains HOLD**, no bridge activation, no production archive/Native mutation. Root-only manifest l3_r2_bridge_candidate_20261020/MANIFEST.json SHA256 93ece547827fc691461073b41fd0e6dd306b2a8b57db226be43511965515d52e. Read docs/operations/SPOT_V4_L3_R2_IMMUTABLE_RELEASE_AND_RECOVERY_CANDIDATE_20261020.md.
- All original timers unchanged, Web FRESH, authority NONE, no additional Binance request/IP, no READY/PAPER/BE/LIVE modification. Keep L3.4 natural production 288+ receipt deployment NOT STARTED pending rollback objective and gates.

## 2026-10-20 — Standalone L3 Native Pattern/Lane archive-aware writer and preflight (SOURCE_READY, PROD HOLD)

- Separated old draft PR #1331 rotation logic from its stacked R0–R3 lifecycle branches onto Git main's existing Unified Opportunity writer/lock. Archive-aware preflight validates all signed archive/active receipts and capacity vs corruption; private complete-file staging protects active JSONL from synthetic ENOSPC/partial write/file-fsync failures. Existing owner and no new market data, strategy, READY/PAPER/BE/LIVE or IP.
- Original VPS still has a **different** exact running writer SHA than Git main, and the original Native ledger has 287 valid receipts / 7,976,305 bytes (Stage advanced to 82 verified). Exact temporary original data copy rotated with 287 original receipt SHA preserved and 288th synthetic copy-only receipt validated. Old active-only reader sees only one record after rollover: **code-only rollback unsafe** after first archive. Need complete immutable original source migration + rotation-aware rollback before deployment. Protected audit /mnt/spot/research/ops_audit_receipts/root/l3_native_ledger_standalone_gate_20261020T063820Z.json SHA256 269fd87eaa5208f6960d70186dc3b83eaeb8c6c416d0597d2fd1356356a1b211.
- Source regression 270 PASS including existing Opportunity Stage source/runner, new fault-injection, rotation and signed preflight. No production file, receipt, permission, timer/service or trading change. Runbook docs/operations/SPOT_V4_L3_NATIVE_LEDGER_STANDALONE_MAIN_GATE_20261020.md. KEEP L3 HOLD_PRODUCTION_CUTOVER pending source parity and exact archive-aware rollback.

## 2026-10-20 — P1 S3/S4 genuine forward entry timing: HOLD exact source lineage (NO DEPLOY)

- Closed a bounded current-live evidence review rather than redoing accepted S4 v1.2 rollout. S2 has 120 capped lineage rows and 55 distinct current Opportunity IDs; S3 groups those into 55, all WAIT_EXACT_PHASE4_JOIN, 0 new challenger. Phase4 independently holds 68 Opportunity contexts, 49 with active generation, but **0 same opportunity_id joins** to the current S3 cohort. Eleven symbol overlaps are not exact identity evidence; historical 2026-10-03 genuine challengers are not current.
- S4 has 240 historical generation records and zero current candidates; last first-entryable dated Oct 4 and no observations beyond Oct 5. The accepted anchor +4 report remains 55 = 52 already consumed at entryable + 3 later with positive room, not realized PnL. Six retained historical identity errors; no current. P1.5 negative controls use a distinct 60-episode, six-hour cohort and must not be mixed with S4 generation counts. No S4 chronology contradictions in inspectable frozen records.
- Decision HOLD_UNTIL_DECLARED_FORWARD_GATE, **KEEP_DEPLOYED_READ_ONLY**. Required future proof: a genuinely new exact S2 Opportunity ID/symbol ↔ Phase4 generation ID and as-of join causing S3 PASS_GENUINE_CHALLENGER, then S4 forward first-entryable/negative control. No symbol fallback, no forced ID rebinding, no new scanner/API/IP, no trading promotion. Original root-only receipt p1_s3_s4_forward_gate_review_20261020T043700Z.json SHA256 56ffbe6526574211dc3ba8c950ddacfae95a474cd0393792cc25f2eba0b7d513; S2/S3/S4/P1.5 source regression 61 PASS. See docs/releases/SPOT_V4_P1_S3_S4_FORWARD_ENTRY_TIMING_GATE_REVIEW_20261020.md.

## 2026-10-20 — P1 Sonar S4 additive +4 room reporting is DEPLOYED_ACCEPTED

- Following merged PR #1326 (Git main ca2902e3b4a4ed4324f2b1164ba99a286c861d56), atomically deployed the one existing S4 module only while original Unified BS oneshot was idle. The original every-five-minute timer was briefly paused to prevent an overlapping source switch and was restored; no permanent unit/timer changes or manual producer run. Source 1.1.0 exact SHA 86dcca71653af3e1e9bf079287cb7cba51616dd7cd91f5e501d2487beb4d0642 protected for rollback, deployed S4 1.2.0 SHA 55ca7ad06a7c066ed4c6226196c2d883543b329fec1d78c8eb67ca71697a05bc.
- Natural Unified BS cycle 2026-10-20 03:00:53–03:04:02 UTC completed successfully; all three S4 data/state outputs now v1.2.0, legacy 55 = 52 + 3 + 0 additive counts; six old identity failures retained, zero current. Both primary timers active, Web FRESH with decision authority NONE, no trading flag changes. Root-only acceptance receipt ACCEPTED.json SHA256 8c8ae0ebafbd1f0115ec4da619a34f299ede6069cb8c7b8bcebf0e53d0c76640. No additional data collector, new IP or deployment-initiated Binance HTTP. P2-A G1B and any Canonical promotion remain HOLD.
- Exact cutover/rollback, natural-cycle evidence and boundaries documented in docs/releases/SPOT_V4_P1_S4_PLUS4_ENTRY_ROOM_CLASSIFICATION_20261020.md. This milestone is an evidence-reporting improvement, not proof of profitable post-entry +4% or a new trading entry rule.

## 2026-10-20 — P1 Sonar S4 +4 anchor target vs post-entry remaining-room (read-only source repair)

- Original live S4 240 tracked generation records, 123 entryable and 55 anchor +4 observed; causal as-of classification reveals 52 already above anchor +4 at the first entryable snapshot, only 3 later observed with positive prior room, 0 unknown. Thus 55 does NOT mean 55 capturable +4% post-entry trades; three also do not establish realized +4% from entry. Median residual room among 55 = -5.888357 percentage points. Six retained historical identity failures, zero current.
- Existing S4 module only: additive schema 1.2.0 summary with separate consumed / later-with-room / unclassified counters, explicit realized_capture_proven=false, no historical event/entry/READY/PAPER/BE/LIVE or source request behavior change. New adversarial and integration tests; existing S2/S3/S4/P1.5 regression. Main SOP v2.1 with V2.2 experimental timing shadow unchanged.
- Source-of-truth root-only original runtime proof: p1_s4_plus4_room_reclassification_20261020T015737Z.json SHA256 fc17b66f51db885de79ef8f59f188c0a6fd824d33cd4fb97d552200e30ed4d64. Detailed exact owner rollout/rollback: docs/releases/SPOT_V4_P1_S4_PLUS4_ENTRY_ROOM_CLASSIFICATION_20261020.md. No new market IP, request, scanner or authority; deployment requires natural-cycle exact-SHA acceptance.

## 2026-10-20 — P0–P5 evidence-backed incremental release sequencing (DOC ONLY)

- Reconciled active canonical Primary Objective P0 with original roadmap P1–P5 historical deployed engineering versus separate trading promotion gates. Recorded a one-capability release protocol: causal source/forward evidence → safety tests and canonical governance → immutable exact-SHA scoped deploy+rollback → original healthy natural cycle → next capability; HOLD/REPAIR rather than open-ended shadow/new collectors.
- Verified original live read-only Web immutable release 44e459b08ee1daf69878d58deb3bd1a8e67a7761 FRESH with 60 exact Opportunity joins, decision authority NONE and no mutations. Existing P1.4 39 resolved reviewed KEEP_SHADOW; P1.5 60/60 manually reviewed with S3/S4 already deployed research-only. S4 current 0 identity failures, 6 retained historical, 240 tracked generations, 123 entryable observations; next bounded review is actual S3/S4 causal conversion, not another G1B synthetic component.
- Root-only evidence: spot_v4_p0_p5_release_gate_reality_20261020T013300Z.json SHA256 1710e3194290aba8ac8c8c1a66445b78acad6c7c0459af7c8a0b8d869a40b991. No new runtime or trading code, service, market request, IP, collector or deployment. Existing P2-A G1B real Spot market source acquisition remains on HOLD; current verified read-only source does not depend on new collector.

## 2026-10-20 — P2-A G1B two-owner inert UID/source/state/S8 handoff integration (NO DEPLOY)

- Continued the EXISTING Market Data & Intelligence #1 Gate C, not a new daemon, IP or research stream. New scripts/ops/spot_v4_p2a_g1b_paired_uid_egress_inert_v1.py and tests/ops/test_spot_v4_p2a_g1b_paired_uid_egress_inert_v1.py run two transient synthetic nonroot identities and one untrusted identity against the existing S8 Unix broker with fake HTTP. Temporary mock source and READY handoff are readable, distinct owner state is writable only by its owner, cross-owner and original restricted source/state reads are blocked, SO_PEERCRED accepts both approved UIDs, spoofed packet owner and unknown UID denied. All temporary sandbox data cleaned. Two fake responses, zero Binance requests.
- Protected original VPS receipt p2a_g1b_paired_uid_inert_20261020T0037Z.json SHA256 f5d5bf9f07feffc83c08f335648d1764836a1f854c4255c7a90aa17b687ec5ff, mode0600. 15/15 new focused tests PASS; combined G1B/S8/P2A 205 PASS, 1 expected nonroot-only skip, plus 37 nonroot tests PASS. Separate Macro test regression exists identically on pristine Git main baseline 44204a04; not repaired in this sector.
- Original BS/Signal Dev remain User=root; original scripts root:root 0770, Signal Dev state root:root 0700 and one root-only Unified BS env file. No production User/Group/ACL/source/env/timer/client/socket/state/Telegram/READY/PAPER/BE/LIVE changed. Test-only socket 0666 is NOT a production permission model. Exact paired-owner versioned cutover/rollback remains HOLD pending full original child writer and network source coverage, real IP-weight header and trusted broker bootstrap. Four-coin pilot and P2-B not authorized.

## 2026-10-20 WIB — P2-A G1B existing S8 kernel peer policy for two original owners (OFFLINE)

- Existing S8 public Unix broker now supports a bounded, immutable two-owner policy bound exclusively to kernel SO_PEERCRED UID. Exactly ORIGINAL_UNIFIED_BS and SIGNAL_DEV_PAPER each require a distinct positive nonroot UID; invalid, bool/string, missing, extra, duplicate and UID0 mappings are denied. The old one-peer contract remains compatible.
- Two-owner mode is OFFLINE fake-session-only, with real requests.Session forbidden before socket creation and the CLI production broker still default-OFF. Source, timers, root original jobs, market requests, trading flags and IP unchanged. Root S8/G1B focused suite 194 PASS / 1 expected kernel-nonroot skip; nonroot S8/peer suite 37 PASS.
- Root-only VPS provenance p2a_g1b_s8_multi_uid_feasibility_20261019T220618Z.json SHA256 f4f998d9804341120b28df890f905aea55cb363be534f157310affbcef6a89a2 confirms original BS and Signal Dev both run as root. Real owner separation, tenant quota, Binance bootstrap and cutover/rollback HOLD.

## 2026-10-19 — P2-A G1B S8 synthetic cross-process two-owner IP ledger (NO DEPLOY)

- Consolidated G1B inside existing frozen Market Data & Intelligence sector #1: new screener_v33/spot_v4/s8_market_only_shared_ip_ledger_v1.py uses owner-private 0700 local storage, atomic POSIX flock, root-owned or process-owner 0600 JSON snapshots, explicit separate nonroot peer UID mapping to ORIGINAL_UNIFIED_BS and SIGNAL_DEV_PAPER, per-owner cumulative weight caps and one conservative shared IP window. No extra broker, IP, Binance request, signal owner or source stream.
- Ledger accepts SYNTHETIC_SINGLE_IP_ONLY bootstrap, refuses root UID/ambiguous owner, stale/unknown header, unknown window, symlink/corrupt state, cap overflow, and poisoned 429. Existing S8 sender explicitly rejects real requests.Session when fed a synthetic ledger. No production bootstrap or deploy, no original BS/Signal Dev unit changes.
- 9 new adversarial tests including 120 multiprocess reservations; 203 root-safe S8/G1B regressions plus 21 nonroot S8 UDS PASS (224 total). Entire-IP external tenants, real trusted initial header, UID separation of original root services, actual request/retry cost and cutover/rollback still HOLD; G1B and four-coin pilot not authorized.

## 2026-10-19 — P2-A G1B source-only existing S8 sender weight integration (NOT DEPLOYED)

- New screener_v33/spot_v4/s8_market_only_weight_gate_v1.py with 18 negative and positive tests. Optional quota reservation wired before existing S8 sender GET, verified upstream weight header callback and fail-closed no-governor genuine HTTP. Existing S8 CLI has no trusted real bootstrap and remains default OFF.
- S8 tests 110 root-safe and 21 non-root UDS PASS, total 131. No per-IP tenant provenance, retry accounting, original BS/Signal Dev cutover or rollback proof, no new requests/IP, no additional service, no READY/PAPER/BE/LIVE change; operational G1B HOLD.

## 2026-10-19 — P2-A G1B same-IP original two-owner endpoint matrix, offline only

- New scripts/ops/spot_v4_p2a_g1b_two_owner_egress_matrix_v1.py and 11 adversarial tests; update unified G1B architecture blueprint, canonical P2-A runbook, changelog. No original live code, systemd, API keys, endpoint requests or service deployment.
- Unified BS 33 candidate script nodes, 8 containing central Spot client constructor; Signal Dev 9 candidate script nodes, 3 egress candidates. Major Mover direct Spot ticker/price bypasses current S8 allowlist, separate Futures source and Telegram requests cannot be silently routed into Spot-only UDS.
- Read-only root receipt SHA256 830da0950fe4198b58f8313919009239ebe3e92d8f7f24f22b28547379e7c1d4. Focused regression 157/157 PASS. Static data classification only; no actual cross-process IP weighted budget proven. G1B real admission HOLD, no four-coin pilot, no new IP, no trading mutations.

## 2026-10-19 — P2-A G1B architecture-first single-IP integration consolidation (NO LIVE CHANGE)
- Root-only two-owner static graph SHA256 b954ae59eb9ae05cd27ad2fc162d5b86c3a5a529aa1c33653a210e0056a08c81: Unified BS 33 literal candidate nodes/32 edges and Signal Dev 9/8, potential client calls 8/2 respectively; one Signal Dev direct-requests syntactic site. Gate A static-only PASS, dynamic reachability and global IP quota HOLD; no source change. Root-only two-owner static graph, never interpreted as real traffic.

- Reconciled the frozen Unified BS architecture (Market Data & Intelligence sector #1, one READY owner) against actual original VPS timers, original legacy source, separate Web release, existing S8 Git-only broker and all 281 original top-level Python scripts. Captured one root-only cross-owner read-only receipt SHA256 2faf201fae6b233fc70bca72f6bb2407956e815f1b0e46b33397d1330f52d806. Source classes overlap/inactive; no false active request attribution.
- Single canonical G1B architecture roadmap in docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md sets gates A–E: both original owner real egress topology, one existing Market Data shared weighted admission (S8 source-only candidate), exact owner cutover/rollback, finite natural existing traffic observation, and real G1B acceptance before G2–G6 or any four-coin pilot. NO new logical component, second broker/collector, IP, Binance request or trading behavior.
- Existing S8 market-only source is not installed and does NOT implement shared IP weighted admission; original direct HTTP and same-IP tenants unclassified. Previous isolated Micro Sonar/venv research is consolidated under this one existing sector and must not spawn another stand-alone code-owner stream. G1B real shared-IP enforcement HOLD; Web/BS/Signal Dev/READY/PAPER/BE/LIVE unchanged.

## 2026-10-19 — P2-A G1B root-only offline Micro Sonar source and venv candidate (SOURCE RESEARCH)

- New fixed-commit, non-root-Git-read archive copier scripts/ops/spot_v4_p2a_g1b_micro_offline_candidate_stage_v1.py; its tests; offline candidate verification scripts/ops/spot_v4_p2a_g1b_micro_offline_candidate_verify_v1.py and tests. Original live app/BS/Signal Dev/Web/venv/systemd files, timers, API budget, READY/PAPER/BE/LIVE remain unchanged.
- Micro Sonar pinned SHA 994abf0419d26959135771616f858107d65877b7, tracked tree 9fc73a0671e51f981db586f308d055dfae250ca5, source files 426, wheel files 18 from preexisting local S8 QA wheelhouse. Source manifest SHA256 a555e0ccaadc9cacf45946be47f729fc03fdae551af4d551a36ff617a668e84e, stage private root 0700, sources and wheels readonly owner root. Existing external source remains untouched.
- Separate staged offline Python3.14.4 venv installed from ONLY staged wheels, 13 pinned package versions exact, 18 total installed incl pip/pluggy/packaging/iniconfig/pygments, pip check PASS. Staged verifier compiled 326 .py files without importing or executing a market module; source/wheel SHA and root perms PASS. Protected verification SHA256 593a8e3758ea2aa58fef789068dd52f66ad1637dd6922c5211aed119e2ec5f63.
- NOT an installed or restartable release: only root-only staged source snapshot (no filesystem immutable attribute or independent wheel signing), process root/data/child-state/privilege boundary, runtime failover/rollback and G1B shared IP budget HOLD. No production canary or four-symbol pilot. No new IP/REST/WS requests; zero paid GitHub Actions.

## 2026-10-19 — P2-A G1B external Micro Sonar runtime provenance, source-only

- New source-only scripts/ops/spot_v4_p2a_g1b_micro_runtime_attestation_v1.py and 13 adversarial tests, canonical P2-A docs. Existing original BinancePublicClient, BS/Signal Dev services, Micro Sonar, Web, timers, environment and shared venv unchanged; no new IP or API requests.
- Original Signal Dev pinned Micro Sonar HEAD 994abf0419d26959135771616f858107d65877b7; worktree clean, runner/requirements Git blob matches. But source root and executable are non-root owned and group-writable, while Signal Dev launches them as root. Existing Python 3.14.4 shared environment not lock-identical (4 versions drift; pytest missing, pip extra). Bounded snapshot provenance PASS, production trusted-code and reproducibility HOLD.
- Root-only receipt p2a_g1b_micro_attestation_20261019T091200Z.json SHA256 f32596d8ab635d17792ad29c4bed80f9ee4dd4f5742f04c9b1d3619ca8750dc7. 125/125 related tests PASS, no deploy/canary/pilot and no trading change. Preserve current one IP.

## 2026-10-19 — P2-A G1B read-only source-root and venv audit

- New source-only scripts/ops/spot_v4_p2a_g1b_owner_runtime_binding_inventory_v1.py and 11 adversarial tests. Reads existing unchanged source and protected staging with exact SHA256, fixed owner AST, and isolated venv metadata only; no original app import, service restart or API call.
- Original Unified BS 27 subprocess call sites (all omit env argument); Signal Dev 9 (all explicit env), absolute APP_ROOT and out-of-tree Micro Sonar observer. External child file exists and is intentionally outside candidate source. Python 3.14.4, 13 distribution entries fingerprinted. No runtime import/recovery/version lock claimed.
- Root-only original VPS receipt p2a_g1b_binding_20261019T084200Z.json SHA256 b202d1e933714353c2d3a2f7cded4607346a8e884cd5ac52e1b88ad35a567805. 112/113 tests PASS. No activation, new IP, Binance calls, READY/PAPER/BE/LIVE mutation or four-coin pilot. G1B remains HOLD.

## 2026-10-19 — P2-A G1B original Python-source root staging and offline rollback

- New read-only scripts/ops/spot_v4_p2a_g1b_original_dependency_rollback_audit_v1.py and its adversarial tests, plus current P2-A runbook. The original 475 Python-source files were independently copied and hashed, with only one existing source changed and one G1B observer added (476 files). The stage is root-only and is NOT a full deployable runtime.
- Unified BS and Signal Dev bounded AST local import graph has 0 unresolved local imports, but hardcoded Signal Dev APP_ROOT and dynamic imports/venv/subprocess/state remain blockers. Simulated atomic pointer revert succeeded in protected stage only. No systemd, source, Web or Binance changes.
- Final protected manifest SHA256 7302c2b2b0153f4e208d94da16a4b6525166508b7f899d7eaad219e9ab7aee8b; 101/101 related regressions PASS; real G1B single-owner observer and four-coin pilot HOLD. No new public IP or paid GitHub Actions.

## 2026-10-19 — P2-A G1B original-source exact overlay stage; not installable yet

- Add a pure pinned-byte source overlay stager and adversarial tests. It reads the existing original BS client with exact pinned SHA256 bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163 and observer source SHA256 1a8cc5ab2cbf2be810834cb0b085408204be96f40ca02a6e2609e564f88b492f from pinned Git 4af87a2647f2472617e3bd16fdf6faa46e34aed3.
- Emits only staged client (SHA256 b6ac6689eb5b350b7b3336dc19b71db767569001be86b7c0216fb7a34218e979), observer and protected manifest SHA256 96723b537b2929a75f7521ec8e56adc421b2b9fd921df43a118ff966ea1052df; stage located outside original app, Web, systemd, timers and services.
- Copied-original-package offline no-network fixture validated observer OFF (0 records) vs ON (1 sanitized final-response metadata record), no real HTTP, same payload, no secret leak and source untouched. Smoke SHA256 d5d55d13a7c5f32336784ef50373fe82f750cc6b90d1bb5951bd10a468298479; 92/92 focused tests PASS.
- This is NOT whole app source parity/deploy/rollback proof and NOT a live original-BS service canary. Source Git can advance independently of active original app. G1B remains HOLD until full package validation, exact unit-bound deployment and rollback, actual one-owner header observation, and shared-IP owner attribution/coordination. No additional IP or paid GitHub Actions.

## 2026-10-19 — P2-A G1B read-only single-owner preflight on current VPS IP

- Add only scripts/ops/spot_v4_p2a_g1b_one_owner_observer_preflight_v1.py, its twelve adversarial tests and canonical P2-A documentation. No production install/deploy/service override, Web/BS/PAPER/BE/LIVE code update, added IP, Binance request or order.
- Git exact base b64646b8277b238e48123f04fa6aa7e1836ad2ba; current app client hash diverges and observer source is not installed, so opt-in cannot be activated safely by an environment switch. Unknown EnvironmentFile flag treated as HOLD, no secret values read or printed.
- Root-only receipt p2a_g1b_one_owner_preflight_20261019T0635Z.json SHA256 fc6c76f117787d9ecfe590e93c6258db348aa3912d5edf8c6568fd26995926d6. Even exact-parity synthetic test never authorizes a live canary; actual result HOLD. Separate atomic original-app source reconciliation/rollback remains prerequisite.

## 2026-10-19 — P2-A G1B response-only metadata hook, source only / NOT deployed

- New pure screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py and narrow disabled-by-default source seam in screener_v33/client.py; adversarial tests and docs. Web immutable release, original BS and Signal Dev services/timers and exchange call rate unchanged.
- Env SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY must be literal 1; existing stderr is the only output sink. No new request, service, external IP, runtime gate, quota or order permission.
- 143/143 focused tests PASS. Separate pre-existing S8 UDS-client suite failed the same five trusted UID fixture cases on both base and patch; security checks preserved.
- owner_declared is self-identified, the Binance header is IP-wide, urllib3 internal retries and direct callers not using the hook remain outside scope. S8 UDS broker code exists in Git but is not an active existing VPS broker. This source-only patch does not install/enable anything. G1B remains HOLD.

## 2026-10-19 — Research-only P2-A G1B cross-process reservation demonstration

- ADD only research/spot_v4_p2a_g1b_shared_ip_reservation_sandbox_v1.py, its adversarial tests, CHANGELOG and canonical P2-A runbook. Sandbox accepts synthetic-only temp-directory state and uses an OS flock for atomic read/check/write. It cannot send any market or trading request and cannot authorize a live consumer.
- Original source/methods BinancePublicClient, Unified BS/P6, Signal Dev, Web service, timer, API surface, admission, READY/PAPER/BE/LIVE and deployed release unchanged. Existing unmetered owners NOT throttled. Any synthetic success expressly means NOT A LIVE REQUEST GRANT.
- G1B real shared-IP enforcement remains HOLD despite passing isolated multiprocess tests. Live caller attribution, shared egress and 429/418 Retry-After coordination remain prerequisites for any four-symbol research pilot.

## 2026-10-19 — G1B P2-A shared-IP offline research budget contract

- Pure read-only/offline research model and tests only, plus CHANGELOG and P2A operations runbook. Original Unified BS/Signal Dev/binance client and source P6, Web immutable package, scheduling, READY/PAPER/BE/LIVE all unchanged.
- Existing owner caps not quantifiable; new optional research additional quota = ZERO. Draft 70%/80% stop thresholds and 10%+10% reserves are not installed. model always returns decision_authority NONE, production_enforcement_installed false, p2a_four_coin_pilot_authorized false, trade mutation flags false.
- Validated against prior root-only authentic 36-sample G1 audit receipt. The 6,000/min quota, sampled peak 2,479, arithmetic spare 3,521 do NOT authorize any new stream. 49/49 focused+existing source tests PASS; root-only receipt SHA256 62892244a054763b4ec6bb68f7788400c63678c486657ac8be870942efb0c8a6.

## 2026-10-19 — P2-A existing-P6 quote sampling coverage explanation

- Source exact observational Web-only change: spot_v4_web/comparative_market_rs.py, comparative_selection.py, original P2A adversarial tests and release docs. Original BinancePublicClient, P6 sampler, API rate budgets, producer timers, Web pages, READY/PAPER/BE/LIVE untouched.
- Only original P6 ENTRYABLE_RESEARCH_CANDIDATE candidates have a sampled ticker quote; an unsampled WAIT coin is not a failed liquidity check. Existing Web read-only candidate output now distinguishes no request under original policy, a bounded observed quote without execution-depth proof, entryable quote missing, and source-policy conflict/unverified. Existing flow proxy remains explicitly candle-based.
- Real-source coverage: 60/60 P6 RS/evidence joins, 59 not requested / 1 top-of-book observed; full original P6 had three entryable/three quotes at that time, no trading promotion. 91 focused/regression tests PASS; actual Web release requires separate immutable SHA staging and ops receipt.

## 2026-10-19 — P2-A exact P6 pending source status; read-only Web comparator

- Scope: existing comparative_market_rs.py, candidate_reconciliation.py, comparative_selection.py, P2-A source adversarial tests and docs only. Original pipeline, Market Context/P6 writers, Binance requests, HTML/CSS/JS and all trade systems are unchanged.
- Exact-current-original-MC P6 source status: prior packet authenticated but older → WAIT_P6_SAME_MARKET_CONTEXT, with **no previous P6 reuse**, and explicit lack of flow/quote; aligned P6 evidence remains observational and unverified as executable liquidity.
- Positive authentic read-only source snapshot: 60 exact RS source joins, 4/4 WAIT Primary-4, 0 P6 source reuse. 88 source/regression tests PASS. Governance/doc-sync and immutable Web R1 release must be verified separately.

## 2026-10-19 — P2A final qualification flow/liquidity source-bound Web observation

- Additive R1 Web-only read, no source writer or new scheduler: `spot_v4_web/adapter.py`, `candidate_reconciliation.py`, `comparative_market_rs.py`, `comparative_selection.py` and existing P2A negative tests. No HTML, CSS, JS or trading system change.
- Exact original P6/MC identity-bound `closed_bar_flow_proxy` and `spot_quote_liquidity` preserve source coverage and unavailable conditions. 60 RS exact, 59 source-joined P6, 58 proxy-complete, 5 quote-complete at one observed natural cycle; 79 focused tests PASS.
- `best_coin_now=null` and all research, READY/PAPER/BE/LIVE hard boundaries preserved. The source merge is distinct from production Web cutover. Procedure and release receipt belong in `docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md`.

## 2026-10-19 — P2-A BTC/USDT.D same-context observational Web source

- Scope: existing Web pure comparator only (`spot_v4_web/comparative_market_rs.py`, `spot_v4_web/comparative_selection.py`), existing adversarial source test and operations/changelog/manifest docs. Original BS Market Context source and canonical READY/PAPER/BE/LIVE are untouched.
- New optional per-row same-context BTC/USDT.D source evidence with fail-closed freshness/maturity and explicit incomplete macro; corrected per-row gap evidence; `best_coin_now` remains null, Primary-4 order unchanged. Live original BS exact join 60/60, macro degraded 60/60; targeted+regression tests 75/75 PASS.
- This manifest entry does not by itself certify production release. Detailed R1 source and deployment ledger: `docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md`. Rollback baseline `ce8940de5a3414227ef542a1ca2dbc824f574b7e`.

## 2026-10-19 — Original BS continuous 24H candle hardening

CHANGE_ID=SPOT_P2A_ORIGINAL_BS_24H_CONTIGUOUS_CLOSED_BAR_20261019
OWNER=EXISTING_ORIGINAL_UNIFIED_BS_MARKET_CONTEXT
SOURCE_BASE=cee7b22caf1d0fcaecb1a1fa77d5c09ffc05eb6b
ORIGINAL_ASOF_BOUNDARY=UNCHANGED
NEW_BINANCE_ENDPOINT=NONE
SOURCE_CANDLE_WINDOW=15M_120_FETCH_CLOSED_97_CONTIGUOUS_RETURN
CANONICAL_READY_PAPER_BE_LIVE_MUTATION=NONE
WEB_PRODUCTION=66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999
BACKUP_ROLLBACK=REQUIRED_FOR_ANY_RUNTIME_CUTOVER
RUNBOOK=docs/operations/SPOT_V4_P2A_24H_ORIGINAL_BS_CLOSED_BAR_REPAIR_20261019.md

## 2026-10-18 — P2-A context ID producer proof (SOURCE ONLY)

CHANGE_ID=SPOT_P2A_ORIGINAL_MARKET_CONTEXT_DIGEST_GUARD_20261018
ORIGINAL_PRODUCER=screener_v33/spot_v4/unified_market_context_v1.py
AUTHORITATIVE_CONTEXT_ID=MC-SHA256_MODEL_OPPORTUNITY_OBSERVED_AT_PREFIX20
SOURCE_ONLY=YES
LIVE_PRODUCTION_DEPLOYMENT=NO
MARKET_CONTEXT_GENERATION_BINDING=NONE
BEST_COIN_NOW=NONE
REGRESSION=76_PASS
PRODUCTION_WEB_PRESERVED=66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999
PENDING=AUTHORIZED_LIVE_MARKET_PACKET_ACCEPTANCE

## 2026-10-18 — Source-only P2-A RS observational provenance

SOURCE_BASE=c773adfa5f3fe4a313840b39600fc42a7cad0974
SECTOR=WEB_GET_ONLY_EXISTING_RECONCILIATION
RUNTIME_DEPLOYMENT=NO
PRODUCTION_WEB=66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999
TRADE_AUTHORITY=NONE
GENERATION_AND_EPISODE_CONTEXT_PROOF=NOT_AVAILABLE
REGRESSION=74_PASS
NEXT_GATE=AUTHORIZED_ACTUAL_SOURCE_PARITY
RUNBOOK=docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md

## 2026-10-18 — P2-A source-only read-model upgrade

CHANGE_ID=SPOT_P2A_CURRENT_BS_COMPARATIVE_EVIDENCE_20261018
SECTOR=EXISTING_WEB_RECONCILIATION_READ_ONLY
SOURCE_BASE_MAIN=9f64f0c9546a8a34a8d92c7d8e0c7b3c8a047414
NEW_SCANNER_SCHEDULER_ENDPOINT_UI_PANEL=NONE
BEST_COIN_WITHOUT_RS_FLOW_RISK_EVIDENCE=NONE
CANONICAL_READY_PAPER_BE_LIVE_MUTATION=NONE
RUNBOOK=docs/operations/SPOT_V4_P2A_COMPARATIVE_COIN_SOURCE_EVIDENCE_20261018.md
ROLLBACK=PRIOR_IMMUTABLE_WEB_RELEASE

## 2026-10-18 — Original BS P0 exact source/runtime inventory (SOURCE ONLY — NO DEPLOY)

CHANGE_ID=BS_P0_SOURCE_RUNTIME_PARITY_INVENTORY_20261018
SOURCE_BASE_GIT_MAIN=09e08918a6faae68997198bee314a7a48d9fcf57
SCRIPT=scripts/ops/spot_v4_p0_runtime_source_inventory_v1.py
SCOPE=EXACT_EIGHT_ORIGINAL_BS_FILES_READONLY_HASHES
ACTIVE_RUNTIME_BASELINE_MARKER=851e6ed825f59e2dd470e81956a220a84fe9269d
ACTIVE_FAST_ADMISSION_BLOB=014cbf46478d4ab997b99eaaee30a38e7d350c16
EXACT_PARITY=4
REVIEW_REQUIRED_SOURCE_DRIFT=4
DRIFT_ACCEPTED_AS_DEPLOYMENT=NO
SOURCE_PROMOTION=NONE
NEW_SERVICES_SCHEDULERS=NONE
VPS_SOURCE_WRITES=NONE
GIT_SOURCE_ONLY=YES
READY_PAPER_BE_LIVE_TRADING_MUTATION=NONE
GOVERNANCE=docs/operations/BS_P0_RUNTIME_SOURCE_PARITY_INVENTORY_20261018.md
ROLLBACK=NOT_NEEDED_SOURCE_READONLY_AUDIT_ONLY

The source Git test tool is **not a runtime release manifest** and cannot authorize automatic Source SHA restamping or opt-in S8 promotion. A full original BS source cutover still requires separate reviewed dependency/state/owner tests and rollback. Never present source-only audit as production parity.

## 2026-10-12 — PAPER epoch and LIVE release governance (DOCS ONLY)

CHANGE_ID=SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012
POLICY=docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md
MODE_PAPER_ZERO_ACTIVE=ARCHIVE_OLD_EPOCH_THEN_NEW_WITH_NO_RETRO_ADMISSION
LEGACY_HISTORY_DELETE=NEVER
TELEGRAM_PUBLIC_IDS_AND_DEDUP=CONTINUOUS
MODE_PROD_LIVE=NO_LEDGER_OR_POSITION_RESET__EXCHANGE_RECONCILIATION_REQUIRED
BOTTRADE_REPO=REFERENCE_ONLY_NOT_SPOT_DEPLOY_SCRIPT
PRODUCTION_MUTATION=NO
LIVE_ORDER_CHANGE=NO

## 2026-10-11 — Evidence-depth retrieval governance (NO DEPLOY)

CHANGE_ID=BOTTRADE_SPOT_EVIDENCE_DEPTH_CAUSAL_REPLAY_RULES_V1_20261011
POLICY=docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md
AGENT_ENTRYPOINT=AGENTS.md
ALLOW=NON_SECRET_BOUNDED_READ_ONLY_SOURCE_HISTORY_REPLAY_PUBLIC_MARKET_WITHIN_APPROVED_TASK
SECRETS=NEVER_READ_EXPOSE_OR_COMMIT
SUDO_ROOT=SAFE_EXACT_OPERATOR_COMMAND_ONLY
NO_AUDIT_PARALYSIS=YES
GOAL_LOCK_20MIN_LIMIT_FROZEN_ARCHITECTURE=UNCHANGED
S8_S7_READY_PAPER_BE_LIVE_SAFETY=UNCHANGED
NEW_SERVICES_SCHEDULERS=NONE
SOURCE_RUNTIME_TRADING_MUTATION=NO
PAID_GITHUB_ACTIONS=FORBIDDEN

## 2026-10-11 — Unified movement lifecycle roadmap registered (NO DEPLOY)

CHANGE_ID=SPOT_V4_UNIFIED_MOVEMENT_LIFECYCLE_8S_14P_3L_ROADMAP_20261011
ROADMAP=docs/plans/SPOT_V4_EIGHT_STAGE_FOURTEEN_PATTERN_THREE_LANE_LIFECYCLE_ROADMAP_20261011.md
SCOPE=8_STAGES_14_PATTERN_EVIDENCE_3_EXISTING_LANES
CANONICAL_STRATEGY_CELLS=14_UNCHANGED
CODE_AND_RUNTIME_DEPLOY=NONE
NEW_DECISION_OWNER_SCHEDULER=NONE
READY_PAPER_BE_LIVE_ORDER_MUTATION=NONE
S8_SECURITY_AND_ROLLBACK_GATE=INDEPENDENT
PAID_GITHUB_ACTIONS=FORBIDDEN
NEXT=CHAT_B_S8_CUTOVER_AND_CHAT_C_GIT_ONLY_L1

## 2026-10-11 — Repository-wide NO-PAID-GITHUB-ACTIONS enforcement (SOURCE ONLY)

```text
CHANGE_ID=BOTTRADE_SPOT_ZERO_PAID_GITHUB_ACTIONS_POLICY_20261011
TYPE=CANONICAL_GOVERNANCE_AND_WORKFLOW_PARKING
SCOPE=ALL_BRANCHES_PR_CHATS_AND_ENGINEERS
GITHUB_HOSTED_RUNNER_AUTOMATIC_TRIGGERS=DISABLED_IN_ALL_6_WORKFLOWS
GITHUB_ACTIONS_MANUAL_JOB_EXECUTION=GUARDED_IF_FALSE
MANDATORY_ALTERNATIVE=VPS_LOCAL_PYTEST_GOVERNANCE_DOCUMENTATION_SYNC
BRANCH_PROTECTION_REQUIRED_CHECKS=MUST_BE_OBEYED_WHERE_APPLICABLE
PAID_UPGRADE_OR_SPENDING_INCREASE=PROHIBITED
HOSTED_CI_GREEN=NOT_CLAIMED
VPS_DEPLOYMENT=NO
TRADING_SEMANTICS_READY_PAPER_BE_LIVE_CHANGE=NO
ROLLBACK=REVERT_THIS_SINGLE_GIT_COMMIT_WITH_REVIEW_IF_OWNER_CHANGES_POLICY
```

No GitHub Actions subscription or hosted CI retry is requested. Previously failed runs remain historical, not recast as PASS. The local governance verifier detects re-enabled GitHub runner jobs. This is a Git policy and workflow-trigger change only; no runtime activation.

## 2026-10-11 — Chat C #1069 source merge with offline governance (NO DEPLOY)

```text
CHANGE_ID=SPOT_CHAT_C_PR1069_MERGE_WITH_OFFLINE_GOVERNANCE_20261011
PR=1069
PR_HEAD_SHA=d8d33caf1c36a8d867443663081053a6796d46de
TESTED_LOCAL_INTEGRATION_SHA=5b1943ccd876e8a7945a56a0af54762872ae2a0d
GITHUB_MERGE_SHA=9e7b668f5a3be2a51bd11954cfa7bf8db011fc52
EXACT_BASE_MAIN_SHA=37f7151c3b8fa25995e9c3d38f5fa06144086463
SELECTED_MERGED_SOURCE_PYTEST=405_PASS_0_FAIL_REPORTED_BY_CHAT_C
LOCAL_CANONICAL_GOVERNANCE=PASS_REPORTED_BY_CHAT_C
LOCAL_DOCUMENTATION_SYNC=PASS_REPORTED_BY_CHAT_C
GITHUB_CANONICAL_GOVERNANCE_ACTION=FAIL_BEFORE_ANY_JOB_STEPS_ACCOUNT_BILLING
GITHUB_DOCUMENTATION_SYNC_ACTION=FAIL_BEFORE_ANY_JOB_STEPS_ACCOUNT_BILLING
HOSTED_CI_GREEN=NO_NOT_CLAIMED
REQUIRED_STATUS_CHECKS_MAIN=NONE_AT_MERGE
GITHUB_ACTIONS_PAYMENT_OR_SPENDING_INCREASE=NO
EXECUTABLE_SOURCE_IN_MAIN=YES
PRODUCTION_DEPLOYMENT=NO
RUNTIME_SOURCE_HASH_PARITY=NOT_ATTESTED
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NONE_FROM_THIS_MERGE
S8_RUNTIME_OWNER=CHAT_B_SEPARATE_COMPATIBILITY_AND_SAFE_CUTOVER
NATURAL_MEDIUM_SWING_ACCEPTANCE=PENDING
SWING_1H_PRIMARY_POLICY_PROMOTION=NO
```

This is Git source integration only, not trading release approval or a statement that hosted CI passed. Local selected pytest and governance evidence is recorded as reported by Chat C, not rerun in this GitHub connector session. Before any deployment, Chat B must validate this merged source SHA against its trusted root release, effective LIVE-order hard block, S7, protected Micro, immutable rollback and PAPER-only acceptance. Historic PR branch text stating merge was pending is superseded by this actual GitHub merge receipt. GitHub Actions subscription/billing changes are not required for this source merge.

## 2026-10-11 — Chat C PR #1069 latest-main source integration (NO MERGE / NO DEPLOY)

- Non-destructive working-tree Git merge of Chat C source branch into latest main 00b25220463ae09b26fc71f11011afc0de9f3563 resolved without conflict; 327/327 targeted pytest regressions PASS on combined source, with immutable FAST episode binding, PURE_BS parent continuity, Phase6/7/8 and no-lookahead controls.
- Source candidate changes canonical Opportunity internal identity continuity only for a continuously active identical PURE_BS native episode; isolated FAST episode rearm still requires fresh Phase4 generation and cannot reuse old READY. FAST/MEDIUM/SWING thresholds, 15M risk, anti-chase and LIVE hard block untouched.
- Existing Phase6 scheduler hook test assertion aligned with latest main S8 trusted source selection. No change to scheduler, runtime executable, service, root ACL, PAPER, Telegram or BE.
- GitHub hosted `canonical-governance` and `documentation-sync` checks do not start due to account GitHub Actions billing/spending limit; local checks will be run. Do NOT label CI green or force-merge across unpassed required checks. PR branch is an integration candidate only, pending governance and Chat B cutover.

## 2026-10-11 — P4/P8 Web Git Merge Closure, five PRs merged, no redeploy

- PR chain #1057 / #1058 / #1060 / #1063 / #1065 all MERGED to main; last Web merge SHA ad9576080a1eaf2d2590208fcb490cc8a71b8405.
- Verified 53/53 exact SHA256 Web source parity with active immutable production source cee42cc16e7e41e54b0a9df23cf5c53f38c09354. S8 G3 four scripts and strict S7 test preserved from concurrent latest main. No Web restart or redeploy.
- Governance/documentation-sync local 5/5 PASS; GitHub runner failed before executing any steps (steps=[] and blank runner), not misrepresented as CI green. Frozen S7 unwaived. Full Git closure and rollback provenance docs/operations/P4_P8_WEB_GIT_MERGE_CLOSURE_20261011.md.

## 2026-10-11 — S8 installed source G1 PASS, G2 Python QA only

    CHANGE_ID=S8_G1_ROOT_SOURCE_G2_HASHED_QA_20261011
    MERGED_SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
    G1_SOURCE_SHA256=2591_OF_2591_PASS
    G1_UID994_WRITABLE_POSIX_ACL_SYMLINKS=0
    G1_S8_TESTS=168_PASS
    G2_QA_WHEELS=18_HASH_PINNED
    G2_HASH_REQUIREMENTS_SHA256=b43ece6f9468cc95f0573b1a3900b80c02331e57c3e68992e9338d7a7c4b8847
    G2_QA_PIP_CHECK_MODULE_ORIGINS_S8_TESTS=PASS_7_ORIGINS_168_TESTS
    G2_ROOT_OPERATOR_PACKET_SHA256=5a501efaca253fdc114829b4c7aec006b5c8a628a507f2a4a5a62204214a1e09
    G2_ROOT_VENV=NOT_INSTALLED
    FROZEN_S7=40_PASS_1_MANIFEST_HASH_FAIL
    UID980_ACL=UNCHANGED
    PAPER_LIVE_ENV=NOT_ATTESTED
    S8_CUTOVER=NO
    BE_LIVE_ORDER_MUTATION=NO

## 2026-10-11 — S8 merged source G0 PASS; root release and frozen S7 NO-GO

```text
CHANGE_ID=SPOT_V4_S8_POSTMERGE_ROOT_SOURCE_PREP_20261011
MERGED_FEATURE_SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
POSTMERGE_DOC_SHA_AT_START=bc7bef47f64a710dc2cb8c73bcea1e856446fc14
GIT_TREE=be8979f24a2b2aaaa066134cd6e9f85b9a1add58
SOURCE_BLOB_PARITY=2591_PASS_0_MISMATCH
SOURCE_ARCHIVE_SHA256=c60263c0860dc6b9a0de64c13190886afed41b8a127c3d820c25403a66be68e8
QA_IMPORT_ORIGINS=7_PASS
SENTINELX_SUDO=DENIED
ROOT_OPERATOR_PACKET_SHA256=4bbb0f6aa445edfd894d07efe5a92878dde174baadd909b3d1b619e9802e95b1
ROOT_SOURCE_RELEASE_INSTALLED=NO
ROOT_OWNED_PYTHON_DEPENDENCIES=NOT_ATTESTED
FROZEN_S7_TESTS=40_PASS_1_MANIFEST_HASH_FAIL
FROZEN_S7_MISMATCH_PREEXISTS_PR988=YES
FROZEN_S7_GATE=NO_GO
UID980_ACTIVE_STATE_ACL_HANDOFF=NOT_DONE
MICRO_FAST_CONTINUITY=NOT_ACCEPTED
S8_OPTIN_AND_PAPER_CUTOVER=NO
CHIP_CAUSAL_ACCEPTANCE=NOT_EXECUTED
PRODUCTION_ORDER_BE_LIVE_MUTATIONS=NO
PRODUCTION_DEPLOY_SHA=NONE
FINAL_STATUS=G0_PASS_OPERATOR_ROOT_INSTALL_PENDING_S7_AND_PYTHON_NO_GO
```

## 2026-10-11 — PR #988 merged to main; S8 root release and PAPER cutover still pending

```text
CHANGE_ID=SPOT_PR988_OWNER_DIRECTED_SOURCE_MERGE_20261011
PR=988
PR_SOURCE_SHA=9368c84ef2bc870a0311a1884734cd24feab4760
MERGE_COMMIT_SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
MERGE_GITHUB_VERDICT=SUCCESS
SOURCE_SCOPE=15_CHANGED_FILES
PREMERGE_EXACT_SOURCE_REGRESSION=168_PASS
PREMERGE_MAIN_PLUS_PR_REGRESSION=176_PASS
POSTMERGE_DEPLOYMENT=NONE
POSTMERGE_RUNTIME_PARITY=NOT_ATTESTED
S8_TRUSTED_CODE_ROOT_ACTIVATION=NO
ROOT_OWNED_RELEASE=ABSENT_AT_MERGE
MICRO_UID980_STATE_ACL_HANDOFF=NOT_DONE
NATURAL_READY_PAPER_ACCEPTANCE=NOT_DONE
S7_FROZEN_TRADING_GATE=UNWAIVED
BE_LIVE_ORDER_CHANGE=NO
NEXT=EXACT_MERGE_SHA_ROOT_RELEASE_INTERPRETER_IMPORT_ATTESTATION_MICRO_UID980_HANDOFF_ROLLBACK_AND_PAPER_ONLY_FORWARD_ACCEPTANCE
APPROVAL_POLICY=OWNER_DIRECTED_CONTINUATION_WITH_TECHNICAL_FAIL_CLOSED_GATES_NOT_REPEATED_MANUAL_APPROVAL_CHECKPOINTS
```

This entry records a Git source merge only. Do not infer deployment authorization from the merge or from targeted test counts. Historical NO-MERGE checkpoints below describe their earlier state. Existing S8 root-code, rootless Micro, effective environment, S7/trading, rollback, and natural acceptance gates remain binding. No BE/LIVE enablement.

## 2026-10-11 — PR #988 final merge review checkpoint; NO DEPLOY

```text
CHANGE_ID=PR988_FINAL_MERGE_READONLY_REVIEW_CHIP_T0_20261011
BEFORE_SHA=0bd7e0da34cc6ca04230fc01a54933cebb236ce7
MAIN_SHA_AT_REVIEW=6ddcbed40edcdc3bb77249f5d097839a904dd3f9
DIFF_PATHS=15_FROZEN
GITHUB_COMPARE=228_AHEAD_7_BEHIND
MERGEABLE_CLEAN=YES
REVIEW_SUBMISSIONS=0
CI_CHECK_RUNS_AND_STATUSES=0
PROTECTION_RULESETS=403_UNVERIFIED
PREVIOUS_EXACT_SOURCE_TESTS=168_PASS
PREVIOUS_MAIN_COMBINED_TESTS=176_PASS
CHIP_T0_DIRECT_ENTRY=CONFIRMED
CHIP_T0_SONAR_TO_FAST_EXACT_JOIN=UNKNOWN
CHIP_T0_GENERATION_AND_PLAN_EVENTS=0
CHIP_EXACT_INPUT_REPLAY=NOT_EXECUTED
MBL_STRK=P7_DEFERRED
SOURCE_CHANGE=NO
MERGE=NO
ROOT_RELEASE=ABSENT
UID980_WRITE_TO_ACTIVE_STATE=NO
PRODUCTION_PAPER_BE_LIVE_CHANGE=NO
DEPLOY_SHA=NONE
FINAL_STATUS=REVIEW_REQUIRED_ROOT_RELEASE_AND_CAUSAL_ACCEPTANCE_NO_GO
```

## 2026-10-11 — PR #988 S8 existing ancillary research executables source parity, NO DEPLOY

```text
CHANGE_ID=SPOT_PR988_S8_3_EXISTING_RESEARCH_CHILD_CODE_ROOT_FIX_20261011
OWNER=EXISTING_UNIFIED_BS
SOURCE_FILE=scripts/spot_v4_strategy_matrix_shadow_v1.py
TEST_FILE=tests/test_spot_v4_s8_hotpath_opt_in_v1.py
CANDIDATE_LEGACY_EXECUTABLE_MISROUTES_REPRODUCED=3
REPAIR=THREE_EXISTING_EXECUTABLES_USE_S8_UNIFIED_CODE_APP
SOURCE_ALGORITHM_OR_STATE_ROOT_MUTATION=NONE
FAST_ENTRY_OR_READY_GATE_MUTATION=NONE
MEDIUM_SWING_STRATEGY_RULE_MUTATION=NONE
NO_OPTIN_LEGACY_PATH=UNCHANGED
MISSING_RELEASE_CHILD=SKIP_NO_FALLBACK
NEW_COMPONENT_OR_SCHEDULER=NO
TARGETED_QA=168_PASS_0_FAIL
PR_CHANGED_FILE_SCOPE=15_UNCHANGED
S8_FLAG_ENABLED=NO
ROOT_RELEASE_OR_STATE_ACL_MODIFIED=NO
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
PR_MERGED=NO
PRODUCTION_DEPLOY_SHA=NONE
CUTOVER_STATUS=NO_GO
```

## 2026-10-11 — PR #988 Phase-3 invalidation executable path fix, source only (NO DEPLOY)

```text
CHANGE_ID=SPOT_PR988_UNIFIED_BS_PHASE3_TRUSTED_EXECUTABLE_FIX_20261011
SOURCE_OWNER=EXISTING_UNIFIED_BS_PHASE3_INVALIDATION
SOURCE_PATH=scripts/spot_v4_strategy_matrix_shadow_v1.py
TEST_PATH=tests/test_spot_v4_s8_hotpath_opt_in_v1.py
OPTIN_SCRIPT_ROOT=EXACT_S8_RELEASE_CODE
UNOPTED_SCRIPT_ROOT=UNCHANGED_LEGACY_RUNTIME_APP
PHASE3_MUTABLE_RESEARCH_ROOT=UNCHANGED
NEGATIVE_REGRESSION=LEGACY_SCRIPT_EXECUTION_PROVEN_BEFORE_FIX
MISSING_TRUSTED_SOURCE=NO_FALLBACK
UPSTREAM_SKIPPED=NO_CHILD_EXECUTION
TARGETED_QA=165_PASS_0_FAIL
PR_REVIEW_SCOPE=15_FILES_UNCHANGED
ROOT_RELEASE_INSTALLED=NO
UID980_ACL_HANDOFF=NO
S8_OPTIN_ACTIVATED=NO
REAL_PAPER_S8_ACCEPTANCE=NO
MERGE=NO
DEPLOY_SHA=NONE
READY_TELEGRAM_BE_LIVE_MUTATION=NO
FINAL_STATUS=SOURCE_FIX_TESTED_CANDIDATE_MERGE_NOT_AUTHORIZED
```

## 2026-10-10 — PR #988 roadmap alignment with current main, QA-only (NO DEPLOY)

```text
CHANGE_ID=SPOT_PR988_ROADMAP_CURRENT_MAIN_QA_MERGE_20261010
PR=988_OPEN_DRAFT
PRE_SESSION_PR_SHA=e6a17425abd43ec52eae91796caaba13300e3166
MAIN_SHA_AT_CHECK=6ddcbed40edcdc3bb77249f5d097839a904dd3f9
ROADMAP=FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009
MERGE_QA_ONLY=NO_COMMIT_NO_PUSH
GIT_MERGE_CONFLICTS=0
MAIN_PR_CHANGED_PATH_OVERLAP=0
MAIN_PLUS_PR_FOCUSED_TESTS=172_PASS_0_FAIL
ACTUAL_PR_REVIEW=NOT_SUBMITTED
SOURCE_CODE_CHANGE_THIS_SESSION=NO
PRODUCTION_DEPLOY=NO
UID980_STATE_HANDOFF=NO
ROOT_OWNED_EXACT_RELEASE=NO
READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
CUTOVER=NO_GO
FINAL_STATUS=ROADMAP_ALIGNED_QA_MERGE_AND_REGRESSION_PASS_DEPLOY_NO_GO
```

## 2026-10-10 — PR #988 exact Git archive and in-tree import QA, no release

```text
CHANGE_ID=SPOT_V4_PR988_EXACT_SOURCE_ARCHIVE_QA_PREP_20261010
PR=988_OPEN_DRAFT_UNMERGED
SOURCE_HEAD_SHA=4c847e6008c7f4a51b266aaff76ebc8843ee7a30
GIT_TREE_SHA=5858a2b29e4d5acc738755279359768c5a06d6f9
GIT_BLOBS_ARCHIVE_EXACT=2584_OF_2584
ARCHIVE_SHA256=078056dc0359491ea30b2b728327b31017d84e7eb6e2d16396c79c749d7103db
ARCHIVE_BYTES=35010560
QA_EXTRACTED_MODULE_IMPORTS=8_OF_8
QA_ONLY_NONROOT_WRITABLE=TRUE
ROOT_OWNED_RELEASE_INSTALLED=NO
ROOT_ENV_ATTESTED=NO
SOURCE_CODE_CHANGE_THIS_SESSION=NO
UID980_MICRO_STATE_WRITE_GRANTED=NO
REAL_MICRO_UID980_EXECUTION=NO
BINANCE_LIVE_OR_TRADING_CALL=NO
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
MERGE=NO
DEPLOY_SHA=NONE
FINAL_STATUS=QA_RELEASE_ARCHIVE_AND_IMPORT_PROOF_PASS_DEPLOY_NO_GO
```

## 2026-10-10 — PR #988 verified UID980 principal, candidate release NO-GO

```text
CHANGE_ID=SPOT_V4_PR988_MICRO_UID980_OPERATOR_ACCOUNT_VERIFIED_20261010
PR=988_DRAFT_NOT_MERGED
SPOTV4MICRO_UID=980
SPOTV4MICRO_GID=974
SPOTV4MICRO_SHELL=NOLOGIN
MICRO_LEGACY_DIR_UID=994
MICRO_LEGACY_UID994_WRITE_ACL=PRESENT
MICRO_UID980_STATE_WRITE=NOT_GRANTED
ROOT_OWNED_IMMUTABLE_RELEASE=ABSENT
ACTUAL_UID980_PRODUCER_RUN=NOT_PERFORMED
SOURCE_CHANGE=NONE
PRODUCTION_ACL_SERVICE_TIMER_CHANGE=NO
S8_FLAG_ENABLED=NO
PAPER_READY_TELEGRAM_BE_LIVE_CHANGE=NO
DEPLOY_SHA=NONE
FINAL_STATUS=UID980_CREATED_CONFIRMED_CUTOVER_NO_GO
```

## 2026-10-10 — PR #988 Micro state ownership operator handoff prep, source unchanged, NO DEPLOY

```text
CHANGE_ID=SPOT_V4_PR988_MICRO_EXISTING_STATE_ACL_HANDOFF_PREP_20261010
PR=988_OPEN_DRAFT
SOURCE_CHANGE_THIS_SESSION=NONE
QA_EXISTING_MICRO_WRITER_CYCLES=4
QA_MICRO_EARLY_ARMED=YES
QA_FAST_EPISODE_ACTIVE=1
QA_INPUT_DATA=SYNTHETIC_NO_NETWORK
QA_CHILD_PRINCIPAL=UID994_STANDIN_NOT_DEDICATED
QA_PRODUCTION_STATE_WRITE=NO
QA_SANITIZED_PYTHON_IMPORTS=PASS
EXISTING_MICRO_STATE_DIR_UID994_WRITE=YES
EXISTING_MICRO_JSON_UID994_EXPLICIT_ACL_WRITE=YES
SPOTV4MICRO_ACCOUNT_PRESENT=NO
ROOT_OWNED_EXACT_MERGED_RELEASE=ABSENT
ROOT_ACCOUNT_OR_ACL_CHANGE=NO
S8_CANDIDATE_ENABLED=NO
READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
ROOT_OPERATOR_APPROVAL_NEEDED=YES
DEPLOY_SHA=NONE
FINAL_STATUS=SOURCE_UNCHANGED_OPERATOR_ACCOUNT_AND_PROTECTED_STATE_HANDOFF_NO_GO
```

## 2026-10-10 — PR #988 existing Micro→FAST nonroot child candidate source fix, NO DEPLOY

```text
CHANGE_ID=SPOT_V4_PR988_EXISTING_MICRO_NONROOT_CHILD_REPAIR_20261010
SOURCE_OWNER=SPOT_V4_SIGNAL_DEV_EXISTING_MICRO_SIDECAR
PR=988_OPEN_DRAFT
SOURCE_CHANGE=EXISTING_SIGNAL_DEV_MICRO_SIDECAR_ONLY
TEST_CHANGE=EXISTING_S8_HOTPATH_TESTS_ONLY
NEW_ENGINE_SERVICE_SCHEDULER_OR_AUDITOR=NO
S8_EXECUTABLE=IN_TREE_MICRO_OBSERVER_EXACT_TRUSTED_RELEASE_CANDIDATE
S8_CHILD_NONROOT_PRINCIPAL=spotv4micro_REQUIRED_OR_SKIP
S8_CHILD_EXTRA_GROUPS=EMPTY
S8_CHILD_ENV=EXPLICIT_PUBLIC_DATA_ONLY_ALLOWLIST
EXTERNAL_UID994_WORKTREE_EXECUTION_UNDER_S8=NO
DEFAULT_LEGACY_RUNTIME_BEHAVIOR=UNCHANGED
FAST_MINUTE_GATE=UNCHANGED_MICRO_PASS_REQUIRED
ROOT_ACCOUNT_PROVISIONED=NO
IMMUTABLE_ROOT_RELEASE=NOT_PRESENT
PYTHON_SITEPACKAGES_TRUST=NOT_ATTESTED
PRODUCTION_RUNTIME_MUTATION=NO
SPOT_V4_S8_TRUSTED_CODE_ROOT=UNSET
ROOT_ACL_SERVICE_TIMER_CHANGE=NO
READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
GITHUB_ACTIONS_REQUESTED=NO
DEPLOY_SHA=NONE
CUTOVER=NO_GO
FINAL_STATUS=SOURCE_ONLY_MICRO_NONROOT_CANDIDATE_REPAIR_DEPLOY_BLOCKED
```

## 2026-10-10 — PR #988 Session 3 exact-SHA preflight NO-GO (no deploy)

```text
CHANGE_ID=SPOT_V4_PR988_SESSION3_CANDIDATE_EXECUTION_PREFLIGHT_20261010
PR=988_DRAFT_NOT_MERGED
BASE_SHA=423d3dbb50de6fed55b494b9baff3c7a98e1d1fd
CHANGED_RUNTIME_SOURCE_FILES=0
REVIEW_SCOPE_FILES=15_UNCHANGED
GIT_SOURCE_PARITY=648_OF_648_PASS_QA_ONLY
QA_STAGING_WRITABLE_FILES=648
TRUSTED_ROOT_RELEASE=ABSENT
ROOT_OWNED_IMPORT_DEPENDENCY_CHAIN=NOT_ATTESTED
MICRO_IN_TREE_EXTERNAL_BLOB_PARITY=2_OF_2
EXTERNAL_MICRO_UID994_WRITABLE=YES
INSTALLED_SEPARATE_MICRO_UNIT=NO
EXISTING_MICRO_UNIT_TEMPLATE_USER=ROOT
EFFECTIVE_SERVICE_PAPER_AND_LIVE_ENV_ROOT_ATTESTED=NO
FOCUSED_QA_MICRO_FAST_AND_HOTPATH=53_PASS_0_FAIL
S8_UNTRUSTED_EXTERNAL_MICRO_SKIP=PRESERVED
CUTOVER=NO_GO
P0=NO_APPROVED_NONROOT_TRUSTED_MICRO_PRODUCER_FOR_EXISTING_FAST_MINUTE_CHAIN
SOURCE_BUG_FIXED_THIS_SESSION=NO
SESSION4_STARTED=NO
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_RUN_NO_DEPLOY
ROOT_OR_SERVICE_MUTATION=NO
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
FINAL_STATUS=BLOCKED_ONE_PROVEN_CAUSE_NO_DEPLOY
```

## 2026-10-10 — PR #988 Session 2 exact-CLI causal bridge and Phase 4 source path correction (NO DEPLOY)

```text
CHANGE_ID=SPOT_V4_PR988_SESSION2_CAUSAL_CLI_AND_PHASE4_TRUSTED_DISPATCH_20261010
BASE_HEAD=3c39f8ff761cc3566404cecf2aad34a5a585cf0b
PR=988_OPEN_DRAFT
CHANGED_RUNTIME_SOURCE_FILES=1_UNIFIED_BS_PHASE4_DISPATCH
CHANGED_TEST_FILES=1_EXISTING_S8_HOTPATH_TESTS
DOCS=IMMUTABLE_S8_PLAN_SECTION_33_CHANGELOG_RELEASE_MANIFEST
QA_VENV_ISOLATED_NONROOT=YES
PANDAS_VERSION=2.3.3
NUMPY_VERSION=2.5.3
PYTEST_VERSION=9.1.1
EXISTING_BRIDGE_TESTS=73_PASS
FOCUSED_POSTFIX_TESTS=110_PASS_0_FAIL
EXACT_CLI_REQUEST_CREATED=SGR-48cf2a7cc5ecd8a495897869
EXACT_CLI_PHASE4_REQUEST_CONSUMED=YES
EXACT_CLI_GENERATION=UG-41db7f05e1ce955f103e
NATIVE_ENTRY_POLICY=ENTRYABLE_RESEARCH_CANDIDATE
NATIVE_QUALIFICATION=QUALIFIED_RESEARCH_CANDIDATE
NATIVE_READY=CANONICAL_READY
NATIVE_PAPER_ENFORCE_PURE_GATE=ADMITTED
REAL_PAPER_EVENT_EMITTED=NO
NEGATIVE_CLI_AND_ADMISSION_CONTROLS=6_PASS
LIVE_LEGACY_DECISION=6_WAIT_RECLAIM_0_ACTIONABLE
CANDIDATE_MICRO_FAST_TRUST=NOT_ATTESTED
TRUSTED_CODE_ROOT_ENABLED=NO
SERVICE_RESTART=NO
PRODUCTION_MUTATION=NO
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
GITHUB_ACTIONS_REQUESTED=NO
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_RUN_NO_DEPLOY
ROLLBACK=SOURCE_ONLY_GIT_REVERT
FINAL_STATUS=SOURCE_BUG_FIXED_SANDBOX_CAUSAL_BRIDGE_PASS_S8_DEPLOY_NO_GO
```

## 2026-10-10 — PR #988 15-file review scope lock and Micro hard dependency (NO DEPLOY)

```text
CHANGE_ID=SPOT_V4_S8_PR988_SCOPE_LOCK_SESSION_1_20261010
REPO=Shingiwoo/bottrade-spot
PR=988_OPEN_DRAFT
BASE_MAIN=1b589bf4b06f613958e9875bc47627138b9cc4e6
PRE_SESSION_PR_HEAD=eae120b22f9a81b5c0cc4b919275b07d1ce0ec86
PR_REVIEW_FILES_BEFORE=22
PR_REVIEW_FILES_AFTER=15
ARCHIVED_QA_AND_DESIGN_PATHS_REMOVED_FROM_TIP=7
EXACT_SOURCE_GIT_HISTORY_PRESERVED=YES
FOCUSED_QA=72_PASS_0_FAIL
NEW_CHAIN_GUARD_TESTS=2_PASS
CAUSAL_BRIDGE=BLOCKED_MICRO_SONAR_SKIP_PREVENTS_QUALIFICATION_AND_REQUEST
RELEASE_TRUST=NOT_ATTESTED
ROOTLESS_SUBSYSTEM_NEW_IMPLEMENTATION=NO
S8_FLAG_ENABLED=NO
ROOT_ACL_SERVICE_TIMER_CHANGE=NO
READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
GITHUB_ACTIONS_REQUESTED=NO
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_RUN_NO_DEPLOY
ROLLBACK=GIT_SOURCE_ONLY
FINAL_STATUS=BLOCKED_ONE_PROVEN_CAUSE_NO_DEPLOY
```

## 2026-10-10 — S8-3 descriptor-pinned Micro/FAST read-only diagnostic hardening (NO DEPLOY)

```text
CHANGE_ID=SPOT_V4_P6_S8_3_DIRFD_NOFOLLOW_AND_CAUSAL_TIMESTAMPS_20261010
PR=988_OPEN_DRAFT
SECTOR_OWNER=EXISTING_CANONICAL_BS_FAST_ADMISSION_PROBE
NEW_COMPONENTS=NO
CHANGED_RUNTIME_SOURCE_FILES=1_READONLY_PROBE_ONLY
S8_REGRESSION=126_PASS_0_FAIL
NEW_FOCUSED_TESTS=10_PASS
REAL_LEGACY_SNAPSHOT_OBSERVATION=4_VALID_SINGLE_SAMPLE
OBSERVED_DECLARED_MICRO_AND_QUALIFICATION_TIMESTAMPS=MATCH
ROOTLESS_MICRO_PRODUCER=NOT_ATTESTED
CANDIDATE_MICRO_FAST_SUSTAINED_CONTINUITY=NOT_PROVEN
SOURCE_AND_INTERPRETER_DEPENDENCIES_ROOT_TRUST=NOT_ATTESTED
S8_TRUSTED_CODE_ROOT_ENABLED=NO
MICRO_EXTERNAL_UNTRUSTED_SKIP=PRESERVED
DIAGNOSTIC_CLI_EXIT=3_NOT_DEPLOY_ACCEPTANCE
S7_FROZEN=UNCHANGED
NATURAL_GENERATION_READY_PAPER=NOT_PROVEN
GITHUB_ACTIONS_INVOKED=NO
PRODUCTION_CODE_CHANGE=NO
ROOT_ACL_OR_UNIT_MUTATION=NO
READY_PAPER_TELEGRAM_MUTATION=NO
BE_LIVE_ORDER_MUTATION=NO
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_RUN_NO_DEPLOY
ROLLBACK=GIT_SOURCE_REVERT_ONLY
FINAL_STATUS=DONE_SOURCE_ONLY_S8_CUTOVER_BLOCKED
```

## 2026-10-10 — S8-3 Micro Sonar / FAST legacy snapshot observation (SOURCE ONLY)

```text
CHANGE_ID=SPOT_V4_P6_S8_3_MICRO_FAST_READONLY_OBSERVATION_20261010
PR=988_OPEN_DRAFT
SECTOR=EXISTING_CANONICAL_BS_FAST_ADMISSION_PROBE
OBSERVATION_ONLY=YES
NEW_COMPONENTS=NO
NEW_TESTS=13_PASS
S8_TESTS=116_PASS_0_FAIL
LIVE_LEGACY_SNAPSHOTS_READONLY=4_VALID_SINGLE_OBSERVATION
MICRO_ROOTLESS_PRODUCER=NOT_ATTESTED
S8_CANDIDATE_MICRO_FAST_INGRESS=NOT_PROVEN
MICRO_EXTERNAL_UNTRUSTED_SKIP=PRESERVED
CLI_EXIT=3_NOT_DEPLOY_ACCEPTANCE
SERVICE_TIMER_SCHEDULER_MUTATION=NO
NEW_MARKET_API_REQUEST=NO
STRATEGY_RISK_SCORING_MUTATION=NO
S7_FROZEN=UNCHANGED
READY_PAPER_TELEGRAM_MUTATION=NO
BE_LIVE_ORDER_MUTATION=NO
ROOT_ACL_OR_PERMISSION_ACTION=NO
GITHUB_ACTIONS_INVOKED=NO
G0_G6=BLOCKED
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_RUN_NO_DEPLOY
ROLLBACK=SOURCE_ONLY_REVERT
FINAL_STATUS=DONE_READONLY_SOURCE_ONLY_S8_CUTOVER_BLOCKED
```

## 2026-10-10 — P6/S8-2 Unified BS candidate child provenance (NO DEPLOY)

```text
CHANGE_ID=SPOT_V4_P6_S8_2_UNIFIED_BS_CHILD_PATH_EXACT_RELEASE_FIX_20261010
PR=988_DRAFT_NOT_MERGED
SECTOR_OWNER=EXISTING_UNIFIED_BS_CANONICAL_PIPELINE
CHANGE_TYPE=EXECUTABLE_PATH_PROVENANCE_REPAIR_SOURCE_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO_WITH_FLAG_UNSET
CHILD_EXECUTABLE_PATH_REWRITES=21
PURE_DISCOVERY_CODE_ROOT_ARG_REWRITES=1
ISOLATED_S8_PYTEST=103_PASS_0_FAIL
NEW_FOCUSED_TESTS=5_PASS
GITHUB_ACTIONS_RUN=NO
S8_TRUSTED_CODE_ROOT_ENABLED=NO
MICRO_SONAR_FAST_CONTINUITY=NOT_YET_ATTESTED
TRUSTED_MERGED_SHA=NOT_APPROVED_OR_MERGED
ROOT_OWNED_RELEASE=NOT_CREATED
INTERPRETER_AND_TRANSITIVE_IMPORT_TRUST=NOT_ATTESTED
S7_FROZEN=UNCHANGED
READY_PAPER_NATURAL_ACCEPTANCE=NOT_VERIFIED
ROOT_OPERATION=NONE
PRODUCTION_RUNTIME_MUTATION=NONE
P4_WEB_MUTATION=NONE
BE_LIVE_ORDERS=UNCHANGED_BLOCKED
ROLLBACK=SOURCE_ONLY_REVERT_IN_PR;FUTURE_RUNTIME_ROLLBACK_REQUIRES_OPERATOR
DEPLOY_SHA=NONE
FINAL_STATUS=DONE_SOURCE_ONLY_S8_CUTOVER_BLOCKED
```

## 2026-10-10 — P6/S8-1 exact merged source dry-run / no cutover

```text
CHANGE_ID=SPOT_V4_P6_S8_IMMUTABLE_SOURCE_EXACT_SHA_RELEASE_DESIGN_S1_20261010
PR=988_DRAFT_UNMERGED
SOURCE_TRUST_MODEL=GIT_FULL_TREE_PARITY_ROOT_MIRROR_NOT_ATTESTED
BASE_MAIN_COMMIT=1b589bf4b06f613958e9875bc47627138b9cc4e6
S8_MERGED_FEATURE_COMMIT=NOT_YET_APPROVED_OR_MERGED
STAGED_SOURCE_COMMIT=1b589bf4b06f613958e9875bc47627138b9cc4e6
OFFLINE_STAGED_GIT_SOURCE_FILES=644
OFFLINE_SOURCE_GIT_PARITY=644_OF_644_PASS
OFFLINE_PY_AST=542_PARSE_PASS
SOURCE_ARCHIVE_SHA256=1a3d905aaf27a4acea22d10c5039c04676f3931b70a572da4c675fa848a5c7ea
OFFLINE_SOURCE_BLOB_PARITY_RECEIPT_SHA256=1f2a69e7f4f0d733eaca41cc9e539e1e7e1100cb7a3ad03af8488acd3e36e6b7
S8_TEST_SUITE=98_PASS
NEW_S8_NEGATIVE_SOURCE_TESTS=10_PASS
NONROOT_STAGING_NOT_ROOT_TRUSTED=YES
ROOT_CONTROLLED_CODE_RELEASE=NOT_CREATED
INTERPRETER_AND_DEPENDENCY_PROVENANCE=NOT_ATTESTED
MICRO_SONAR_FAST_MINUTE_INGRESS_PARITY=NOT_VALIDATED_FOR_OPT_IN
S8_TRUSTED_CODE_ROOT_ACTIVATED_BY_THIS_SESSION=NO
GITHUB_ACTIONS_INVOKED=NO
BE_LIVE_AND_PAPER_RUNTIME_MUTATION=NO
ROOT_COMMANDS_EXECUTED=NO
ROLLBACK_TRANSACTION=DESIGNED_NOT_EXERCISED
RELEASE=BLOCKED_NO_DEPLOY
```

## 2026-10-10 — S8 Draft PR #988 transitive import trust (QA-only; no release)

```text
CHANGE_ID=SPOT_V4_S8_EXISTING_ROOT_SOURCE_ACL_TRANSITIVE_IMPORT_PREFLIGHT_20261010
PR=988_OPEN_DRAFT
OWNER=EXISTING_SPOT_V4_S8_ROOT_SOURCE_ACL_READONLY_AUDITOR
SCOPE=EXISTING_AUDITOR_AND_ITS_TESTS_PLUS_GIT_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE=NO
SOURCE_QA=88_PASS_0_FAIL
LIVE_READONLY_IMPORT_DIRS=6
LIVE_READONLY_IMPORT_TARGETS=1008
LIVE_UNSAFE_OR_UNVERIFIED_PATHS=1014
LIVE_PY_WRITABLE_BY_AUDITOR=435_OF_473
LIVE_VERDICT=BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST
PYTHON_INTERPRETER_SITE_PACKAGES_AND_IMPORTS=NOT_ATTESTED
DEPLOY_APPROVAL=NO
ROOT_SOURCE_ACL_MUTATION=NO
RUNTIME_SOURCE_DEPLOY=NO
SCHEDULER_RESTART=NO
PAPER_READY_MUTATION=NO
BE_LIVE_ORDER_MUTATION=NO
GITHUB_ACTIONS_INVOKED=NO
TRUSTED_ROOT_OWNED_IMMUTABLE_CODE_CUTOVER=NOT_APPROVED_NOT_DEPLOYED
RELEASE_GATE=BLOCKED
```

## 2026-10-10 — PR #988 source-only scope reduction, S8 NOT DEPLOYED

```text
CHANGE_ID=SPOT_V4_S8_PR988_SCOPE_LOCK_RECONCILE_20261010
PR=988_DRAFT_UNMERGED
UPSTREAM_MAIN_SHA=1b589bf4b06f613958e9875bc47627138b9cc4e6
ORIGINAL_DRAFT_HEAD=fb5087202b64273302bdb81a81af72f4f14b35ba
DIVERGED_TREE_FILES=236
AFTER_MAIN_ANCESTRY_MERGE=55
PROPOSED_FINAL_REVIEW_DIFF_FILES=21
CANONICAL_942_BRIDGE_SOURCE_DIFFERENCES=0_OF_10
RETAINED_HOTPATH_MODULES=7
RETAINED_TEST_MODULES=7
FORENSIC_HELPERS_LEFT_IN_HISTORIC_GIT_COMMITS=34_FILES
BILLABLE_GITHUB_ACTIONS_INVOKED=NO
BUILD_TYPE=EXISTING_PR_BRANCH_DOCUMENTATION_AND_QA_NO_RUNTIME_SOURCE_DEPLOY
CANONICAL_BEHAVIOR_CHANGE=NO
ROOT_RELEASE_TRUST=NOT_ATTESTED
FROZEN_S7_SUCCESSOR_HOLDOUT=NOT_APPROVED
NATURAL_PAPER_CONVERSION=NOT_VERIFIED
REAL_BE_OR_LIVE_ORDER_MUTATION=NO
RUNTIME_DEPLOY=NO
CROSS_PR_UI_MERGE=NO
PRODUCTION_RESTART=NO
RELEASE_GATE=BLOCKED
```

## PR #942 S8 Read-Only Acceptance Recovery — PREDEPLOY BLOCK

```text
CHANGE_ID                      = SPOT_V4_S8_READONLY_ACCEPTANCE_RECOVERY_V1
STATUS                         = BLOCKED_NO_RUNTIME_DEPLOY
ROOT_CUTOVER_SCRIPT             = BLOCKED_EXIT_88
OLD_S8_DEPLOY_SHA               = 0e964f822a0e43780b243b5b06d51778a0139f5d
RUNTIME_SOURCE_ROLLBACK_PARITY = 10_OF_10_PASS
UNIFIED_BS_TIMER               = ACTIVE
SIGNAL_DEV_PAPER_TIMER         = ACTIVE
INVALID_CONTROLLED_EVENTS      = 9163_QUARANTINED
INVALID_EVENT_RESIDUAL         = 0
TELEGRAM_MESSAGES_MUTATION     = NO
PAPER_LEDGER_MUTATION_BY_PROBE = NO
PROBE                         = READ_ONLY_NO_WRITER
PROBE_TESTS                   = 3_PASS
PROBE_SOURCE_COMPILE          = PASS
FAST_GATE_MODE                = PAPER_ENFORCE_EXPLICIT
COVERAGE_FIRST_SAMPLE         = 7_OF_10_WITH_MISSING_COUNTER_0_FAIL
COVERAGE_SECOND_SAMPLE        = 10_OF_13_WITH_3_EXPLICIT_MISSING_FAIL
NATURAL_ACTIONABLE_CONSUMPTION = NOT_PROVEN
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
NEXT                          = SANDBOXED_FORWARD_VALIDATION_AND_NEW_CONTROLLED_CUTOVER

## 2026-10-10 — P8-WEB-R02 source QA and runtime trust NO-GO

CHANGE_ID=SPOT_V4_P8_WEB_R02_SOURCE_STAGING_20261010
SOURCE_SHA_PRE_R02_DOCS=8e553e033dcb0517f5e972d06f08b60e27e37ccf
PR=1063_OPEN_DRAFT
EXACT_DIFF_VS_MAIN=8_WEB_FILES_0_PRODUCER_SCRIPTS
WEB_RUNTIME_RELEASE_PREVIOUS=b6d970054fa7012ebe23d7b2bb9a1a2232fb5277
WEB_SOURCE_STAGING=14_HISTORY_PYTEST_PASS_9_LIVE_JOURNAL_ASGI_GET_PASS
PRIOR_P4_BROWSER=36_OF_36_PASS_NOT_RERUN_SOURCE_BLOBS_IDENTICAL
FULL_REGRESSION_PRIOR=5039_PASS_1_FROZEN_S7_FAIL_NOT_WAIVED
WEB_TAR_SHA256=c768ef3f8caff60a8add3e04e63647da612b6ee9806d308573d9fe187be415bc
R02_RECEIPT=/mnt/spot/ext/tmp/spot-p8-web-r02-20261010/r02_web_release_candidate_receipt.json
LOCAL_GOVERNANCE=PASS
LOCAL_DOCUMENTATION_SYNC=PASS
WEB_TRUST_GATE=BLOCKED_ROOT_PROCESS_IMPORTS_NONROOT_WRITABLE_PYTHON_PACKAGES
WEB_DEPLOY_SHA=NONE
S7_TRADING_AUTOMATION=STILL_BLOCKED
PAPER_BE_LIVE_MODIFICATIONS=NONE
ROOT_REMediation=REQUIRES_OWNER_APPROVED_WEB_ONLY_TRUSTED_PYTHON_AND_ROLLBACK
NEXT=R03_AFTER_EXACT_SHA_TRUST_APPROVAL

## 2026-10-10 — P8-WEB-R01 accepted release-scope classification, Draft only

CHANGE_ID=SPOT_V4_P8_WEB_R01_SCOPE_SEPARATION_20261010
OWNER_SCOPE_APPROVAL=YES_WEB_OBSERVATION_ONLY_SEPARATE_FROM_TRADING_AUTOMATION
PR=1063_OPEN_DRAFT
CANONICAL_BEHAVIOR_CHANGE=NO
S7_TEST_MUTATION=NONE
S7_CURRENT_FULL_REGRESSION=5039_PASS_1_FROZEN_SOURCE_MANIFEST_FAIL_NOT_FULL_GREEN
S7_TRADING_RELEASE_GATE=HARD_BLOCK
WEB_SCOPE=EXISTING_SPOT_V4_WEB_GET_AND_PRESENTATION_ONLY_PENDING_EXACT_DEPENDENCY_PROOF
WEB_DEPLOY_GATE=INDEPENDENT_9_SYMBOL_QA_EXACT_SHA_FILE_HASH_TRUST_HEALTH_ROLLBACK_APPROVAL
WEB_DEPLOY_STATUS=NOT_DEPLOYED
P4_HISTORY_PRODUCTION_HTTP=404_AS_OF_2026_10_10
P6_S8_ROOT_TRUST=SEPARATE_BLOCKED
TRADING_READY_PAPER_BE_LIVE_CHANGE=NO
GITHUB_ACTIONS_PAID=NONE_REQUESTED
NEXT=P8_WEB_R02_INDEPENDENT_SOURCE_STAGING
ROLLBACK=PREDEPLOY_NO_RUNTIME_CHANGE

## 2026-10-10 — P4-S03 source-truth acceptance; no deploy

```text
CHANGE_ID=SPOT_V4_P4_S03_NINE_SYMBOL_SOURCE_TRUTH_WITH_LUMIA_20261010
PR=1063_OPEN_DRAFT
SOURCE_SCOPE=EXISTING_WEB_CANDIDATE_WORKSPACE_AND_TESTS
NINE_SYMBOLS=MAGIC,KAIA,BAT,ZK,RLC,PIXEL,C98,ALT,LUMIA
LUMIA_HISTORICAL_EVENTS=523
RLC_HISTORICAL_EVENTS=2318
LIVE_RECONCILIATION_CURRENT_AT_CAPTURE=MAGIC_KAIA_BAT_ZK_PIXEL_C98_LUMIA
LIVE_RECONCILIATION_NOT_CURRENT_AT_CAPTURE=RLC_ALT
FALSE_HISTORICAL_FROM_NARROW_BS_FLAG=PIXEL_ZK_FIXED
NO_HISTORY_IN_SELECTED_SOURCE=EVIDENCE_UNAVAILABLE
PAGINATION_MAX_OFFSET=18000_BOUNDED
SOURCE_JOIN=EXPLICIT_UNLINKED_WHEN_UNPROVEN
DETECTION_PRICE=HISTORICAL_PRICE_UNAVAILABLE
READY_ADMISSION_BE_AUTHORITY=UNCHANGED
MICRO_SONAR_PIPELINE=UNCHANGED
LIVE_OR_PAPER_MUTATION=NO
RUNTIME_DEPLOY=NO
GITHUB_ACTIONS_INVOKED=NO
P8_S7_STRICT_FROZEN_GATE=BLOCKED_UNWAIVED
P4_S03_NEW_TESTS=14_OF_14_PASS
P4_S03_FULL_REGRESSION=5039_PASS_1_FROZEN_S7_FAIL_0_ERRORS
P4_S03_CHROMIUM=36_OF_36_SYMBOL_WIDTH_CASES_PASS
P4_S03_BROWSER_JS_ERRORS=0
P4_S03_BROWSER_GET_ERRORS=0
P4_S03_BROWSER_NON_GET_ATTEMPTS=0
P4_S03_PRODUCTION_WEB_DEPLOY=NO
RELEASE_DECISION=SOURCE_QA_ONLY_NOT_MERGE_OR_DEPLOY_APPROVED
```

## 2026-10-10 — P4-S02 manual discovery Workspace, SOURCE ONLY / no deploy

```text
CHANGE_ID=SPOT_V4_P4_EXISTING_DISCOVERY_HISTORY_MANUAL_WORKSPACE_S02_20261010
PLAN=FINAL_P0_P8_P4_DISCOVERY_HISTORY_AND_MANUAL_ANALYSIS
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_CANDIDATE_WORKSPACE_READ_ONLY
CHANGE_TYPE=BACKWARD_COMPATIBLE_PRESENTATION_COMPLETION
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=EXISTING_CANDIDATE_WORKSPACE_GET_READ_MODEL_JS_CSS_HTML
INDIRECTLY_AFFECTED=UI_ASSET_CACHE_TEST_EXPECTATIONS_AND_MANUAL_REANALYSIS
EXPLICITLY_UNCHANGED=BS_READY_BE_LIVE_PAPER_SIGNALDEV_FAST_MICRO_SONAR_SCHEDULERS_TELEGRAM_FROZEN_S7
INPUT_CONTRACT_CHANGE=NO_PRODUCER_SCHEMA_CHANGE
OUTPUT_CONTRACT_CHANGE=ADDITIVE_BOUNDED_GET_ONLY_WORKSPACE_HISTORY
SCHEMA_VERSION_BEFORE=WORKSPACE_EXISTING_1_0_0
SCHEMA_VERSION_AFTER=WORKSPACE_EXISTING_1_0_0_PLUS_P4_HISTORY_V1
RESEARCH_EVIDENCE=VPS_P4_S01_7_JOURNAL_FIELD_CONTRACT_RLC_CURRENT_ABSENT_BUT_HISTORY_PRESENT
HOLDOUT=P4_S03_BROWSER_AND_INDEPENDENT_ACCEPTANCE_PENDING
FORWARD_VALIDATION=NOT_APPLICABLE_TO_SOURCE_ONLY_HISTORY_UI
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=348b3a6e9650db2a1d7b38481e55ac6e54e8c8f2
DEPLOY_SHA=NONE
RUNTIME_PARITY=NOT_DEPLOYED
DOCUMENTATION_UPDATED=YES
SOURCE_QA_NEW=10_PASS
SOURCE_QA_FOCUSED=275_PASS
BROWSER_QA=4_RESPONSIVE_VIEWPORTS_PASS
HISTORICAL_PRICE_AT_EVENT=UNAVAILABLE_IN_SIX_ALLOWLISTED_JOURNALS
LIVE_READY_AUTHORITY_CHANGE=NO
PRODUCTION_DEPLOY=NO
GITHUB_ACTIONS_BILLABLE_INVOCATION=NO
RELEASE_GATE=P8_AND_P4_S03_REVIEW_PENDING
```

## P8-S30 P1/P2/P3 UI Draft source-only reconciliation — NOT A DEPLOYED RELEASE

~~~text
CHANGE_ID                         = SPOT_V4_P8_S30_UI_DRAFT_GOVERNANCE_DOCUMENTATION_RECONCILIATION
STATUS                            = SOURCE_ONLY_DRAFT_RELEASE_BLOCKED
P1_PR                             = 1057_DRAFT
P2_PR                             = 1058_DRAFT
P3_PR                             = 1060_DRAFT
BASE_MAIN_SHA                     = 1b589bf4b06f613958e9875bc47627138b9cc4e6
P1_UPDATED_SHA                    = 7cf6d7e57ffc75017a472259b60084d468e8e7a5
P2_UPDATED_SHA                    = bfe4376d58abb82c94a302aa6568668500e8940e
P3_PREINHERIT_SHA                 = ca422f470e4819967f7bb268cf981ae48298c4ea
P3_FINAL_SHA                      = SEE_DRAFT_PR_1060_HEAD_NOT_DEPLOYED
STACK_ANCESTRY                    = MAIN_TO_P1_TO_P2_TO_P3
GIT_MAIN_MERGE                    = NO
WEB_RUNTIME_DEPLOY                = NO
WEB_RUNTIME_STATIC_PARITY         = NOT_CLAIMED
BROWSER_STAGING_ACCEPTANCE        = 100_OF_100_PASS
PYTEST_FULL_REPO                  = 5025_PASS_1_HISTORICAL_S7_FAIL_0_ERRORS
S7_SUCCESSOR_HOLDOUT              = NOT_APPROVED_NOT_EXECUTED
NATURAL_EXECUTABLE_READY          = NOT_VERIFIED
CANONICAL_READY_MUTATION          = NO
BE_OR_LIVE_ORDER_MUTATION         = NO
TELEGRAM_RUNTIME_OR_ROUTE_MUTATION= NO
ROOT_RESTART                      = NO
ROLLBACK_TARGET                   = ca422f470e4819967f7bb268cf981ae48298c4ea
RELEASE_APPROVED                  = NO
~~~

## PR #942 Sonar Canonical Generation Bridge V1 — S8 blocked pending validator redesign

~~~text
CHANGE_ID                         = SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1
STATUS                            = S8_BLOCKED_VALIDATOR_REDESIGN_REQUIRED
PR_MERGED                         = YES
REVIEWED_PR_HEAD                  = a7191edfe3f488a561d53458fe0e3698a735f4a4
MERGE_SHA                         = 0e964f822a0e43780b243b5b06d51778a0139f5d
EXACT_SHA_PREDEPLOY               = 295_PASS_0_FAIL
RUNTIME_DEPLOYED                  = NO
LAST_RUNTIME_OVERLAY              = AUTO_ROLLED_BACK
RUNTIME_SOURCE_PARITY_AFTER_RB    = 10_OF_10_LEGACY_RESTORED
UNIFIED_TIMER                     = ACTIVE
SIGNAL_DEV_TIMER                  = ACTIVE
SONAR_BRIDGE_STATE                = ABSENT
CONTROLLED_RUNNER_DEFECT          = SYSTEMD_ENVIRONMENT_NOT_INHERITED
FAST_MODE_OBSERVED_INVALID        = OFF
FAST_MODE_REQUIRED                = PAPER_ENFORCE
FAST_STRENGTH_SIDECAR_INVALID     = FAIL_OPEN_MISSING_PYTHONPATH
GENERATION_REQUEST_SIDECAR_INVALID= FAIL_OPEN_MISSING_PYTHONPATH
ISOLATED_ENV_DRYRUN               = PASS
INVALID_EVENT_ROWS_REMOVED        = 9163
INVALID_EVENT_RESIDUAL            = 0
FORENSIC_COPY_PRESERVED           = YES
TELEGRAM_MESSAGE_MUTATION         = 0
LIVE_ORDER_CHANGE                 = NO
CUTOVER_SCRIPT                    = BLOCKED_EXIT_88
CUTOVER_SCRIPT_SHA256             = aaa5111390c1c819f9b3b545400d617e1d29d3df88bdc97caf2fafcddd0bd8ae
DIRECT_SONAR_READY                = FORBIDDEN
DIRECT_SONAR_PAPER                = FORBIDDEN
SIGNAL_DEV_PAPER_OWNER            = PRESERVED
MEDIUM_SWING                      = UNCHANGED
ENTRY_QUALITY_865                 = PRESERVED
NEXT                              = REDESIGN_S8_READ_ONLY_ACCEPTANCE
~~~

## Capital Rotation Candidate Coin Search

~~~text
CHANGE_ID               = SPOT_V4_CAPITAL_ROTATION_CANDIDATE_SEARCH_V1
SURFACE                 = TOP_ROTATION_CANDIDATES
SEARCH_MODE             = CLIENT_SIDE
SEARCH_MATCH            = CASE_INSENSITIVE_SYMBOL_SUBSTRING
BASE_TICKER_SUPPORTED   = YES
FULL_USDT_SUPPORTED     = YES
STATE_FILTER_COMPOSABLE = YES
API_CHANGE              = NO
SCORING_CHANGE          = NO
TAXONOMY_CHANGE         = NO
DOWNSTREAM_CHANGE       = NO
STATIC_ASSET_VERSION    = 5
TARGETED_REGRESSION     = 23_PASS
FULL_CR_REGRESSION       = 75_PASS_1_SKIP
DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
~~~

## Capital Rotation T10 Taxonomy Consumer Binding

~~~text
CHANGE_ID                               = SPOT_V4_CAPITAL_ROTATION_T10_TAXONOMY_CONSUMER
LEGACY_RUNTIME_TAXONOMY_DEFAULT         = RETIRED_AS_DEFAULT
FINAL_RUNTIME_TAXONOMY                  = research/spot_v4_global_taxonomy_v2/t10/primary_breadth_taxonomy.json
REAL_INTEGRATION_TAXONOMY_COVERAGE_PCT  = 100.0
REAL_EFFECTIVE_EXHAUSTIVE                = TRUE
REAL_PROMOTION_ELIGIBLE                  = TRUE
REAL_UNCLASSIFIED_ACTIVE                 = 0
NEW_LISTING_FAIL_CLOSED                  = TRUE
TARGETED_REGRESSION                      = 23_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION         = 409_PASS_1_SKIP
DATA_CONTRACTS_VERSION                   = 2.6.10
DECISION_AUTHORITY                       = NONE
EXECUTION_EFFECT                         = NONE
READY_MUTATION                           = NO
PAPER_MUTATION                           = NO
TELEGRAM_MUTATION                        = NO
BE_MUTATION                              = NO
LIVE_ORDER_CHANGE                        = NO
~~~

## Global Taxonomy V2 Batch 49 Cutover Acceptance Fix

~~~text
CHANGE_ID                    = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH49_CUTOVER_ACCEPTANCE_FIX
RUNTIME_FAILURE_STATE        = AUTO_ROLLBACK_PASS
RUNTIME_AFTER_ROLLBACK       = 385_385
ROOT_CAUSE                    = DEPLOY_ACCEPTANCE_FALSE_ALL_CLASSIFICATION_ASSUMPTION
AGPUBUSDT_EXPECTED            = EXCLUSION
CYPHBUSDT_EXPECTED            = EXCLUSION
EXCLUSION_REASON              = TOKENIZED_SECURITY_NON_CRYPTO_ROTATION
CLASSIFICATION_COUNT_BATCH49  = 6
EXCLUSION_COUNT_BATCH49       = 2
TARGETED_REGRESSION           = 16_PASS
FULL_CR_PLUS_TAXONOMY         = 404_PASS_1_SKIP
CANONICAL_BEHAVIOR_CHANGE     = NO
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
~~~

## Global Taxonomy V2 T10 Final Exhaustive Gate

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T10_EXHAUSTIVE_GATE
STATUS                              = SOURCE_T10_PASS_EXHAUSTIVE_TRUE
ACTIVE_UNIVERSE                     = 405
CLASSIFIED                          = 390
EXPLICITLY_EXCLUDED                 = 15
RESOLVED                            = 405
PENDING                             = 0
AUDITED_ACTIVE_ROWS                 = 405
EXTERNAL_ANCHORS                    = 1
NEGATIVE_CONTROLS                   = 5
NEGATIVE_CONTROLS_PASSED            = 5
ALL_T1_T9_GATES                     = PASS
SOURCE_PRE_T10_TAXONOMY_SHA256      = e346deef5411a1cd9c86930537433b50a587047ca23d7ea952901e4155e52262
FINAL_EXHAUSTIVE_TAXONOMY_SHA256    = 3b7be0040540a23d4cfacbe383d82bc454225d41d239c370fe4590ecbac6b8f6
T10_TARGETED_REGRESSION              = 5_PASS
TARGETED_T6_T7_T8_T9_T10_CR          = 47_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION     = 404_PASS_1_SKIP
NEW_LISTING_INVALIDATES_EXHAUSTIVE  = TRUE
PENDING_NEW_LISTING_BREADTH_EFFECT  = NONE
TAXONOMY_EXHAUSTIVE                 = TRUE
RUNTIME_MUTATION                    = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
RUNTIME_ADOPTION                    = SEPARATE_GIT_FIRST_CUTOVER
~~~

## Global Taxonomy V2 T9 Negative Controls

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T9_NEGATIVE_CONTROLS
STATUS                              = SOURCE_T9_PASS_EXHAUSTIVE_FALSE
FROZEN_T1_ACTIVE_UNIVERSE           = 405
BTC_EXTERNAL_RS_ANCHOR              = 1
HISTORY_SERIES                      = 406
EVALUATION_DAY                      = 2026-10-05
PRELISTING_DAY                      = 2026-01-01
SOURCE_T8_REPLAY_SHA256             = 46f56ee986541c525edcf70dec4c6b8a12fb33a04ce294c59fad15f1521922e3
TAXONOMY_SHA256                     = e346deef5411a1cd9c86930537433b50a587047ca23d7ea952901e4155e52262
NEGATIVE_CONTROL_COUNT              = 5
NEGATIVE_CONTROL_PASS_COUNT         = 5
SECONDARY_CONTEXT_NO_BREADTH_EFFECT = PASS
DUPLICATE_PRIMARY_REJECTED          = PASS
EXCLUDED_PRIMARY_REJECTED           = PASS
CROSS_SECTOR_RELABEL_DETECTED       = PASS
PRELISTING_RELABEL_NO_EFFECT        = PASS
T9_SYNTHETIC_REGRESSION             = 3_PASS
TARGETED_T6_T7_T8_T9_CR_REGRESSION  = 42_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION    = 399_PASS_1_SKIP
TAXONOMY_EXHAUSTIVE                 = FALSE
RUNTIME_MUTATION                    = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
NEXT                                = T10_FINAL_EXHAUSTIVE_GATE
~~~

## Global Taxonomy V2 T8 Historical Sector Replay

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T8_HISTORICAL_SECTOR_REPLAY
STATUS                              = SOURCE_T8_PASS_EXHAUSTIVE_FALSE
FROZEN_T1_ACTIVE_UNIVERSE           = 405
BTC_EXTERNAL_RS_ANCHOR              = 1
HISTORY_SERIES_AUDITED              = 406
MANIFEST_1D                         = 406_406_PASS
MANIFEST_1H                         = 406_406_PASS
PARTITION_GAPS                      = 0
PARTITION_OVERLAPS                  = 0
MISSING_MANIFESTS                   = 0
MISSING_PARTITION_FILES             = 0
REPLAY_START                        = 2026-01-01
REPLAY_END                          = 2026-10-05
REPLAY_DAYS                         = 278
HISTORICAL_UNCLASSIFIED_MAX         = 0
HISTORICAL_MARKET_NO_LOOKAHEAD_ALL  = TRUE
FUTURE_OUTCOME_READ_ANY             = FALSE
TAXONOMY_FROZEN_SINGLE_VERSION      = TRUE
TAXONOMY_APPLICATION_MODE           = FROZEN_RETROSPECTIVE_CANONICAL_PRIMARY_ONLY
TAXONOMY_POINT_IN_TIME_CLAIMED      = FALSE
SECTOR_REPLAY_SHA256                = 46f56ee986541c525edcf70dec4c6b8a12fb33a04ce294c59fad15f1521922e3
DETERMINISM_RERUN                   = PASS_SAME_SHA256
T8_TARGETED_REGRESSION              = 7_PASS
TARGETED_T6_T7_CR_T8_REGRESSION     = 39_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION    = 396_PASS_1_SKIP
TAXONOMY_EXHAUSTIVE                 = FALSE
RUNTIME_MUTATION                    = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
NEXT                                = T9_NEGATIVE_CONTROLS
~~~

## Global Taxonomy V2 T7 Confidence + Provenance

~~~text
CHANGE_ID                          = SPOT_V4_GLOBAL_TAXONOMY_V2_T7_CONFIDENCE_PROVENANCE
STATUS                             = SOURCE_T7_PASS_EXHAUSTIVE_FALSE
ACTIVE_UNIVERSE                    = 405
AUDITED_ACTIVE_ROWS                = 405
CONFIDENCE_COVERAGE_PCT            = 100.0
PROVENANCE_COMPLETENESS_PCT        = 100.0
PROVENANCE_FAILURES                = 0
CONFIDENCE_HIGH                    = 277
CONFIDENCE_MEDIUM                  = 127
CONFIDENCE_LOW                     = 1
HIGH_PLUS_MEDIUM                   = 404
HIGH_PLUS_MEDIUM_PCT               = 99.75308641975309
LOW_PCT                            = 0.24691358024691357
HIGH_MEDIUM_THRESHOLD              = GE_95_PASS
LOW_THRESHOLD                      = LE_5_PASS
ONLY_LOW_SYMBOL                    = DOGSUSDT_OFFICIAL_PROJECT_SOCIAL
EXTERNAL_ANCHORS_AUDITED           = 1
BTC_ANCHOR_CONFIDENCE              = HIGH
ETH_POLICY_OVERRIDE_AUDITED        = YES
EVIDENCE_HASH_INTEGRITY            = PASS
UNKNOWN_SOURCE_TYPE_POLICY         = FAIL_CLOSED
T7_TARGETED_REGRESSION             = 14_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION   = 389_PASS_1_SKIP
TAXONOMY_EXHAUSTIVE                = FALSE
RUNTIME_MUTATION                   = NO
DECISION_AUTHORITY                 = NONE
EXECUTION_EFFECT                   = NONE
NEXT                               = T8_HISTORICAL_SECTOR_REPLAY
~~~

## Global Taxonomy V2 T6 Breadth Guards

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T6_BREADTH_GUARDS
STATUS                              = SOURCE_T6_VALIDATED_EXHAUSTIVE_FALSE
ACTIVE_UNIVERSE                     = 405
ROTATION_ELIGIBLE_PRIMARY_MEMBERS   = 390
EXPLICITLY_EXCLUDED                 = 15
EXTERNAL_ANCHOR_ONLY                = 1
PRIMARY_ASSIGNMENT_COUNT            = 390
UNIQUE_PRIMARY_MEMBERS              = 390
PRIMARY_DOUBLE_COUNT                = 0
SECONDARY_CONTEXT_ASSIGNMENTS       = 335
SECONDARY_USED_IN_BREADTH           = FALSE
SECTOR_MAP_CLASSIFIED               = 390
SECTOR_MAP_UNCLASSIFIED             = 0
SECTOR_MAP_COVERAGE_PCT             = 100.0
COVERAGE_STATE                      = COMPLETE_COVERAGE_AUDIT_PENDING
PROMOTION_ELIGIBLE                  = FALSE
PROMOTION_BLOCKED_REASON            = NON_EXHAUSTIVE_TAXONOMY
EMPTY_PRIMARY_BREADTH_SECTOR        = BTC_CORE_EXPECTED_EXTERNAL_ANCHOR
EXCLUDED_OVERLAP_PRIMARY            = 0
EXTERNAL_ANCHOR_OVERLAP_PRIMARY     = 0
TAXONOMY_EXHAUSTIVE                 = FALSE
TARGETED_T6_REGRESSION              = 15_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION    = 375_PASS_1_SKIP
RUNTIME_MUTATION                    = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
NEXT                                = T7_CONFIDENCE_PROVENANCE_AUDIT
~~~

## Global Taxonomy V2 T4/T5 Canonical Closure

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T45_CANONICAL_CLOSURE
STATUS                              = SOURCE_CANONICAL_RESOLUTION_100_EXHAUSTIVE_FALSE
ACTIVE_UNIVERSE                     = 405
T3_REVIEWED_INPUTS                  = 397
LEGACY_CANONICAL_REVIEWED_INPUTS    = 8
CANONICAL_REVIEWED_INPUTS           = 405
CANONICAL_CLASSIFIED                = 390
CANONICAL_EXPLICITLY_EXCLUDED       = 15
CANONICAL_PENDING_REVIEW            = 0
CANONICAL_RESOLVED                  = 405
UNIVERSE_RESOLUTION_COVERAGE_PCT    = 100.0
TAXONOMY_CLASSIFICATION_COVERAGE    = 100.0
CANONICAL_GAPS                      = 0
BTC_PRIMARY                         = BTC_CORE
BTC_ROTATION_SCORING                = ANCHOR_ONLY
BTC_RS_BENCHMARK                    = YES
ETH_PRIMARY                         = L1_SMART_CONTRACT
ETH_SECONDARY                       = STAKING_RESTAKING
TAXONOMY_CONFIDENCE                 = PENDING_T7_AUDIT
TAXONOMY_EXHAUSTIVE                 = FALSE
OTHER_BUCKET                        = PROHIBITED
TARGETED_T45_REGRESSION             = 8_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION    = 367_PASS_1_SKIP
RUNTIME_MUTATION                    = NO
PRODUCTION_T2_T3                    = 297_297
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
NEXT                                = T6_BREADTH_DOUBLE_COUNT_GUARDS
~~~

## Global Taxonomy V2 T4/T5 Canonical Foundation

~~~text
CHANGE_ID                         = SPOT_V4_GLOBAL_TAXONOMY_V2_T45_FOUNDATION
STATUS                            = SOURCE_FOUNDATION_VALIDATED
ACTIVE_UNIVERSE                   = 405
SOURCE_T3_REVIEWED                = 397
CANONICAL_CLASSIFIED              = 382
CANONICAL_EXPLICITLY_EXCLUDED     = 15
CANONICAL_PENDING_REVIEW          = 8
CANONICAL_RESOLVED                = 397
UNIVERSE_RESOLUTION_COVERAGE_PCT  = 98.0246913580247
TAXONOMY_CLASSIFICATION_COVERAGE  = NULL_PENDING_ELIGIBILITY_RESOLUTION
EXTERNAL_ANCHORS                  = 1
BTC_PRIMARY                       = BTC_CORE
BTC_ROTATION_SCORING              = ANCHOR_ONLY
BTC_RS_BENCHMARK                  = YES
ETH_PRIMARY                       = L1_SMART_CONTRACT
ETH_SECONDARY                     = STAKING_RESTAKING
TAXONOMY_CONFIDENCE               = PENDING_T7_AUDIT
TAXONOMY_EXHAUSTIVE               = FALSE
OTHER_BUCKET                      = PROHIBITED
TARGETED_REGRESSION               = 22_PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION  = 363_PASS_1_SKIP
RUNTIME_MUTATION                  = NO
DECISION_AUTHORITY                = NONE
EXECUTION_EFFECT                  = NONE
NEXT                              = REVIEW_8_LEGACY_ONLY_SYMBOLS
~~~

## Global Taxonomy V2 Final T2/T3 Batch 50

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH50_FINAL_T2_T3
STATUS                              = SOURCE_T2_T3_CLOSURE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = BIO,FTT,KAT,YB
BATCH_ROWS                          = 4
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 397
T2_PROPOSALS                        = 397
T2_EVIDENCE_REJECTED                = 0
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 98.0246913580247
T3_REVIEWED_SYMBOLS                 = 397
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
FROZEN_T1_PENDING                   = 372
FINAL_PENDING_T2                    = 0
FINAL_PENDING_T3                    = 0
T2_T3_SOURCE_STAGE                  = COMPLETE
FTT_PROPOSAL_TYPE                   = EXCLUSION
FTT_EXCLUSION_REASON                = DEFUNCT_EXCHANGE_TOKEN_NO_ACTIVE_PROTOCOL
CUTOVER_CHAIN_REPAIRED              = BATCH43_THROUGH_BATCH49
CUTOVER_ESCAPED_NEWLINE_REGRESSION  = PASS
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 49
CUTOVER_PREVIOUS_T2_LOCK            = 393
CUTOVER_PREVIOUS_T3_LOCK            = 393
CUTOVER_CUMULATIVE_COUNT_LOCK       = 397
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 19_PASS
FULL_CR_PLUS_BATCH50_REGRESSION     = 359_PASS_1_SKIP
BATCH43_THROUGH_50_BASH_SYNTAX      = PASS
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
NEXT_PHASE                          = T4_T5_CANONICALIZATION
~~~

## Global Taxonomy V2 Evidence + Review Batch 49

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH49
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = AGPUB,CYPHB,AT,A,GENIUS,GRAM,OPG,CHIP
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 393
T2_PROPOSALS                        = 393
T2_EVIDENCE_REJECTED                = 0
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 97.03703703703704
T3_REVIEWED_SYMBOLS                 = 393
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
BSTOCK_EXCLUSIONS                   = 2
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 48
CUTOVER_PREVIOUS_T2_LOCK            = 385
CUTOVER_PREVIOUS_T3_LOCK            = 385
CUTOVER_CUMULATIVE_COUNT_LOCK       = 393
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
FULL_CR_PLUS_BATCH49_REGRESSION     = 353_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 48

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH48
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = 1000SATS,ACT,BARD,MEGA,XPL,ESP,ORDI,ZKC
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 385
T2_EVIDENCE_ACCEPTED                = 385
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 385
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 95.06172839506173
T3_REVIEWED_SYMBOLS                 = 385
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 47
CUTOVER_PREVIOUS_T2_LOCK            = 377
CUTOVER_PREVIOUS_T3_LOCK            = 377
CUTOVER_CUMULATIVE_COUNT_LOCK       = 385
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_385_385
FULL_CR_PLUS_BATCH48_REGRESSION     = 348_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 47

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH47
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = 1000CAT,1000CHEEMS,BANANAS31,MUBARAK,TST,GIGGLE,MARSCOIN,BROCCOLI714
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 377
T2_EVIDENCE_ACCEPTED                = 377
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 377
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 93.08641975308643
T3_REVIEWED_SYMBOLS                 = 377
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 46
CUTOVER_PREVIOUS_T2_LOCK            = 369
CUTOVER_PREVIOUS_T3_LOCK            = 369
CUTOVER_CUMULATIVE_COUNT_LOCK       = 377
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_377_377
FULL_CR_PLUS_BATCH47_REGRESSION     = 343_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 46

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH46
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = ADBEB,AMCB,FWDIB,HPEB,PDDB,SHAZB,WENB,ZMB
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 369
T2_EVIDENCE_ACCEPTED                = 369
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 369
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 91.11111111111111
T3_REVIEWED_SYMBOLS                 = 369
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
TOKENIZED_SECURITY_EXCLUSIONS       = 8
TOKENIZED_SECURITY_EXCLUSION_REASON = TOKENIZED_SECURITY_NON_CRYPTO_ROTATION
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 45
CUTOVER_PREVIOUS_T2_LOCK            = 361
CUTOVER_PREVIOUS_T3_LOCK            = 361
CUTOVER_CUMULATIVE_COUNT_LOCK       = 369
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_369_369
FULL_CR_PLUS_BATCH46_REGRESSION     = 338_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 45

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH45
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = NOM,OPN,ZBT,ROBO,RE,T,KGST,U
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 361
T2_EVIDENCE_ACCEPTED                = 361
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 361
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 89.13580246913581
T3_REVIEWED_SYMBOLS                 = 361
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
KGST_PROPOSAL_TYPE                  = EXCLUSION
KGST_REVIEW_DISPOSITION             = REVIEWED_EXCLUSION
U_PROPOSAL_TYPE                     = EXCLUSION
U_REVIEW_DISPOSITION                = REVIEWED_EXCLUSION
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 44
CUTOVER_PREVIOUS_T2_LOCK            = 353
CUTOVER_PREVIOUS_T3_LOCK            = 353
CUTOVER_CUMULATIVE_COUNT_LOCK       = 361
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_361_361
FULL_CR_PLUS_BATCH45_REGRESSION     = 333_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 44

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH44
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = AVA,FF,G,HOLO,HYPER,C,EPIC,USTC
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 353
T2_EVIDENCE_ACCEPTED                = 353
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 353
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 87.1604938271605
T3_REVIEWED_SYMBOLS                 = 353
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
USTC_PROPOSAL_TYPE                  = EXCLUSION
USTC_REVIEW_DISPOSITION             = REVIEWED_EXCLUSION
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 43
CUTOVER_PREVIOUS_T2_LOCK            = 345
CUTOVER_PREVIOUS_T3_LOCK            = 345
CUTOVER_CUMULATIVE_COUNT_LOCK       = 353
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_353_353
FULL_CR_PLUS_BATCH44_REGRESSION     = 328_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 43

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH43
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = MIRA,MET,FORM,TURTLE,PEOPLE,TUT,ALLO,LA
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 345
T2_EVIDENCE_ACCEPTED                = 345
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 345
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 85.18518518518519
T3_REVIEWED_SYMBOLS                 = 345
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
PEOPLE_PROPOSAL_TYPE                = EXCLUSION
PEOPLE_REVIEW_DISPOSITION           = REVIEWED_EXCLUSION
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 42
CUTOVER_PREVIOUS_T2_LOCK            = 337
CUTOVER_PREVIOUS_T3_LOCK            = 337
CUTOVER_CUMULATIVE_COUNT_LOCK       = 345
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_345_345
FULL_CR_PLUS_BATCH43_REGRESSION     = 323_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 42

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH42
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = AI,BB,BANK,EDEN,BMT,WIF,PNUT,NEIRO
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 337
T2_EVIDENCE_ACCEPTED                = 337
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 337
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 83.20987654320989
T3_REVIEWED_SYMBOLS                 = 337
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 41
CUTOVER_PREVIOUS_T2_LOCK            = 329
CUTOVER_PREVIOUS_T3_LOCK            = 329
CUTOVER_CUMULATIVE_COUNT_LOCK       = 337
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_337_337
FULL_CR_PLUS_BATCH42_REGRESSION     = 318_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 41

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH41
STATUS                              = SOURCE_GOVERNANCE_VALIDATED_VPS_REGRESSION_DEFERRED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = HOME,F,STO,MMT,MITO,ADX,BEL,PEPE
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 329
EXPECTED_T2_PROPOSALS               = 329
EXPECTED_T3_REVIEWED                = 329
EXPECTED_REJECTED                   = 0
EXPECTED_AMBIGUOUS                  = 0
EXPECTED_PROPOSAL_EVIDENCE_COVERAGE = 81.23456790123457
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 40
CUTOVER_PREVIOUS_T2_LOCK            = 321
CUTOVER_PREVIOUS_T3_LOCK            = 321
CUTOVER_CUMULATIVE_COUNT_LOCK       = 329
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
GITHUB_CANONICAL_GOVERNANCE          = PASS
GITHUB_DOCUMENTATION_SYNC             = PASS
SENTINELX_FULL_PYTEST                  = DEFERRED_MAXMEMORY_GUARD
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 40

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH40
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = BABY,TRUMP,ME,MEME,TURBO,LUNC,GUN,1MBABYDOGE
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 321
T2_EVIDENCE_ACCEPTED                = 321
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 321
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 79.25925925925927
T3_REVIEWED_SYMBOLS                 = 321
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 39
CUTOVER_PREVIOUS_T2_LOCK            = 313
CUTOVER_PREVIOUS_T3_LOCK            = 313
CUTOVER_CUMULATIVE_COUNT_LOCK       = 321
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 18_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_321_321
FULL_CR_PLUS_BATCH40_REGRESSION     = 308_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 39

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH39
STATUS                              = SOURCE_VALIDATED_RUNTIME_WAIT_BATCH38
SYMBOLS                             = ARK,PROM,STRAX,HEI,TREE,DOLO,RARE,NEXO
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 313
T2_EVIDENCE_ACCEPTED                = 313
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 313
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 77.28395061728395
T3_REVIEWED_SYMBOLS                 = 313
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 38
CUTOVER_PREVIOUS_T2_LOCK            = 305
CUTOVER_PREVIOUS_T3_LOCK            = 305
CUTOVER_CUMULATIVE_COUNT_LOCK       = 313
PRODUCTION_AT_PREPARATION           = BATCH37_297_297
PRODUCTION_DEPENDENCY_READY         = NO
TARGETED_REGRESSION                 = 19_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS_313_313
FULL_CR_PLUS_BATCH39_REGRESSION     = 303_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
LIVE_T1_MINUS_T2_CANDIDATE_GUARD    = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 25

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH25
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = KAIA,BEAMX,SYN,XNO,TFUEL,POWR,GNO,SXT
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 201
T2_EVIDENCE_ACCEPTED                = 201
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 201
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 49.629629629629626
T3_REVIEWED_SYMBOLS                 = 201
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 24
CUTOVER_PREVIOUS_T2_LOCK            = 193
CUTOVER_PREVIOUS_T3_LOCK            = 193
CUTOVER_CUMULATIVE_COUNT_LOCK       = 201
PRODUCTION_AT_PREPARATION           = BATCH24_193_193
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH25_REGRESSION     = 260_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
COUNT_BOUNDARY_REGRESSION_GUARD     = PASS
LIVE_T1_MINUS_T2_CANDIDATE_GUARD    = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 24

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH24
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = POL,ZRO,XAI,SLP,STEEM,VELODROME,BNSOL,QI
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 193
T2_EVIDENCE_ACCEPTED                = 193
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 193
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 47.654320987654316
T3_REVIEWED_SYMBOLS                 = 193
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 23
CUTOVER_PREVIOUS_T2_LOCK            = 185
CUTOVER_PREVIOUS_T3_LOCK            = 185
CUTOVER_CUMULATIVE_COUNT_LOCK       = 193
PRODUCTION_AT_PREPARATION           = BATCH23_185_185
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH24_REGRESSION     = 256_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
COUNT_BOUNDARY_REGRESSION_GUARD     = PASS
LIVE_T1_MINUS_T2_CANDIDATE_GUARD    = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 23

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH23
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = GLMR,XTZ,XRP,UNI,STG,TAO,LUNA,SUN
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 185
T2_EVIDENCE_ACCEPTED                = 185
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 185
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 45.67901234567901
T3_REVIEWED_SYMBOLS                 = 185
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 22
CUTOVER_PREVIOUS_T2_LOCK            = 177
CUTOVER_PREVIOUS_T3_LOCK            = 177
CUTOVER_CUMULATIVE_COUNT_LOCK       = 185
PRODUCTION_AT_PREPARATION           = BATCH22_177_177
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH23_REGRESSION     = 252_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
COUNT_BOUNDARY_REGRESSION_GUARD     = PASS
STALE_CANDIDATE_COLLISION_GUARD     = PASS_BEFORE_PR
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 22

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH22
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = SOL,DYM,SCR,SAGA,RENDER,NMR,QKC,DOGE
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 177
T2_EVIDENCE_ACCEPTED                = 177
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 177
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 43.7037037037037
T3_REVIEWED_SYMBOLS                 = 177
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 21
CUTOVER_PREVIOUS_T2_LOCK            = 169
CUTOVER_PREVIOUS_T3_LOCK            = 169
CUTOVER_CUMULATIVE_COUNT_LOCK       = 177
PRODUCTION_AT_PREPARATION           = BATCH21_169_169
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH22_REGRESSION     = 248_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
COUNT_BOUNDARY_REGRESSION_GUARD     = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 21

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH21
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = AAVE,FIDA,TRB,UMA,ORCA,RAY,KAITO,WOO
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 169
T2_EVIDENCE_ACCEPTED                = 169
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 169
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 41.7283950617284
T3_REVIEWED_SYMBOLS                 = 169
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 20
CUTOVER_PREVIOUS_T2_LOCK            = 161
CUTOVER_PREVIOUS_T3_LOCK            = 161
CUTOVER_CUMULATIVE_COUNT_LOCK       = 169
PRODUCTION_AT_PREPARATION           = BATCH20_161_161
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH21_REGRESSION     = 244_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
COUNT_BOUNDARY_REGRESSION_GUARD     = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 20

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH20
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = AUDIO,BAT,CYBER,DUSK,HOT,PHA,REQ,RIF
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 161
T2_EVIDENCE_ACCEPTED                = 161
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 161
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 39.75308641975309
T3_REVIEWED_SYMBOLS                 = 161
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 19
CUTOVER_PREVIOUS_T2_LOCK            = 153
CUTOVER_PREVIOUS_T3_LOCK            = 153
CUTOVER_CUMULATIVE_COUNT_LOCK       = 161
PRODUCTION_AT_PREPARATION           = BATCH19_153_153
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH20_REGRESSION     = 240_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 19

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH19
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = DCR,FLUX,JASMY,MAGIC,RVN,WAXP,ZEN,LPT
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 153
T2_EVIDENCE_ACCEPTED                = 153
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 153
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 37.77777777777778
T3_REVIEWED_SYMBOLS                 = 153
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 18
CUTOVER_PREVIOUS_T2_LOCK            = 145
CUTOVER_PREVIOUS_T3_LOCK            = 145
CUTOVER_CUMULATIVE_COUNT_LOCK       = 153
PRODUCTION_AT_PREPARATION           = BATCH18_145_145
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH19_REGRESSION     = 236_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 18

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH18
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = KSM,IOST,ONT,QTUM,SKL,XEC,MINA,ROSE
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 145
T2_EVIDENCE_ACCEPTED                = 145
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 145
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 35.80246913580247
T3_REVIEWED_SYMBOLS                 = 145
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 17
CUTOVER_PREVIOUS_T2_LOCK            = 137
CUTOVER_PREVIOUS_T3_LOCK            = 137
CUTOVER_CUMULATIVE_COUNT_LOCK       = 145
PRODUCTION_AT_PREPARATION           = BATCH17_137_137
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH18_REGRESSION     = 232_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 17

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH17
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = DOT,ONE,QNT,VET,NEO,ZIL,LSK,MOVR
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 137
T2_EVIDENCE_ACCEPTED                = 137
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 137
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 33.827160493827165
T3_REVIEWED_SYMBOLS                 = 137
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 16
CUTOVER_PREVIOUS_T2_LOCK            = 129
CUTOVER_PREVIOUS_T3_LOCK            = 129
CUTOVER_CUMULATIVE_COUNT_LOCK       = 137
PRODUCTION_AT_PREPARATION           = BATCH16_129_129
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH17_REGRESSION     = 228_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 16

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH16
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = APT,AR,NEAR,OSMO,RLC,RUNE,TRX,XLM
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 129
T2_EVIDENCE_ACCEPTED                = 129
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 129
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 31.851851851851855
T3_REVIEWED_SYMBOLS                 = 129
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 15
CUTOVER_PREVIOUS_T2_LOCK            = 121
CUTOVER_PREVIOUS_T3_LOCK            = 121
CUTOVER_CUMULATIVE_COUNT_LOCK       = 129
PRODUCTION_AT_PREPARATION           = BATCH15_121_121
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH16_REGRESSION     = 224_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Batch 15 Final Safety Label Fix

~~~text
CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH15_FINAL_SAFETY_LABEL_FIX
CHANGE_TYPE                     = BUGFIX
CANONICAL_BEHAVIOR_CHANGE       = NO
AFFECTED_FILE                   = deploy/spot_v4_global_taxonomy_v2_batch15/cutover.sh
INCORRECT_FINAL_LABEL           = BATCH_14
CORRECT_FINAL_LABEL             = BATCH_15
RUNTIME_T2                      = 121
RUNTIME_T3                      = 121
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
BATCH15_DEPLOY_TEST             = 1_PASS
RUNTIME_MUTATION                = NO
~~~

## Global Taxonomy V2 Evidence + Review Batch 15

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH15
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = ARB,OP,AIXBT,ARKM,ENA,BONK,CATI,ACE
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 121
T2_EVIDENCE_ACCEPTED                = 121
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 121
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 29.876543209876544
T3_REVIEWED_SYMBOLS                 = 121
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 14
CUTOVER_PREVIOUS_T2_LOCK            = 113
CUTOVER_PREVIOUS_T3_LOCK            = 113
CUTOVER_CUMULATIVE_COUNT_LOCK       = 121
PRODUCTION_AT_PREPARATION           = BATCH14_113_113
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                 = 17_PASS
SOURCE_CUMULATIVE_PREVIEW           = PASS
FULL_CR_PLUS_BATCH15_REGRESSION     = 220_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 14

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH14
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_READY
SYMBOLS                             = CFG,CGPT,CHR,CTSI,C98,BTTC,DGB,GRT
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 113
T2_EVIDENCE_ACCEPTED                = 113
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 113
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 27.901234567901234
T3_REVIEWED_SYMBOLS                 = 113
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 13
CUTOVER_PREVIOUS_T2_LOCK            = 105
CUTOVER_PREVIOUS_T3_LOCK            = 105
CUTOVER_CUMULATIVE_COUNT_LOCK       = 113
PRODUCTION_AT_PREPARATION           = BATCH13_105_105
PRODUCTION_DEPENDENCY_READY         = YES
TARGETED_REGRESSION                  = 17_PASS
SOURCE_CUMULATIVE_PREVIEW            = PASS
FULL_CR_PLUS_BATCH14_REGRESSION      = 216_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                  = PASS
WEB_RESTART                          = NO
PAPER_TIMER_CHANGE                   = NO
NEW_SCHEDULER                        = NO
DECISION_AUTHORITY                   = NONE
EXECUTION_EFFECT                     = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 13

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH13
STATUS                              = SOURCE_VALIDATED_RUNTIME_DEPENDENCY_PENDING
SYMBOLS                             = AERO,HBAR,IOTA,LTC,DASH,HIVE,BNT,BCH
BATCH_ROWS                          = 8
SOURCE_TOTAL_EVIDENCE_AFTER_BATCH   = 105
T2_EVIDENCE_ACCEPTED                = 105
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 105
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 25.925925925925924
T3_REVIEWED_SYMBOLS                 = 105
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_PREVIOUS_BATCH              = 12
CUTOVER_PREVIOUS_T2_LOCK            = 97
CUTOVER_PREVIOUS_T3_LOCK            = 97
CUTOVER_CUMULATIVE_COUNT_LOCK       = 105
PRODUCTION_AT_PREPARATION            = BATCH11_89_89
PRODUCTION_DEPENDENCY_READY          = NO
TARGETED_REGRESSION                  = 17_PASS
SOURCE_CUMULATIVE_PREVIEW            = PASS
FULL_CR_PLUS_BATCH13_REGRESSION      = 212_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                  = PASS
WEB_RESTART                          = NO
PAPER_TIMER_CHANGE                   = NO
NEW_SCHEDULER                        = NO
DECISION_AUTHORITY                   = NONE
EXECUTION_EFFECT                     = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 12

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH12
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = HYPE,LINEA,METIS,MANTA,EUL,MORPHO,CETUS,ETC
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 97
T2_EVIDENCE_ACCEPTED                = 97
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 97
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 23.950617283950617
T3_REVIEWED_SYMBOLS                 = 97
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 97
TARGETED_REGRESSION                 = 17_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH12_REGRESSION     = 208_PASS_1_SKIP
CUTOVER_BASH_SYNTAX                 = PASS
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 11

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH11
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = MAV,AEVO,YFI,LISTA,ARPA,RSR,PIXEL,ALICE
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 89
T2_EVIDENCE_ACCEPTED                = 89
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 89
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 21.975308641975307
T3_REVIEWED_SYMBOLS                 = 89
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 89
TARGETED_REGRESSION                 = 17_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH11_REGRESSION     = 204_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 10

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH10
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = DIA,BICO,SUPER,RPL,SUSHI,CKB,JOE,SPELL
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 81
T2_EVIDENCE_ACCEPTED                = 81
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 81
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 20.0
T3_REVIEWED_SYMBOLS                 = 81
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
RESEARCH_COVERAGE_MILESTONE         = 20_PERCENT
CUTOVER_CUMULATIVE_COUNT_LOCK       = 81
TARGETED_REGRESSION                 = 17_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH10_REGRESSION     = 200_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 09

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH09
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = STRK,ZK,MASK,YGG,ILV,ENJ,RONIN,ALT
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 73
T2_EVIDENCE_ACCEPTED                = 73
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 73
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 18.02469135802469
T3_REVIEWED_SYMBOLS                 = 73
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 73
TARGETED_REGRESSION                 = 17_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH09_REGRESSION     = 196_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 08

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH08
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = ONDO,POLYX,COTI,ACH,ZRX,DODO,XVS,ID
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 65
T2_EVIDENCE_ACCEPTED                = 65
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 65
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 16.049382716049383
T3_REVIEWED_SYMBOLS                 = 65
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 65
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH08_REGRESSION     = 192_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 07

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH07
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = AXL,ANKR,GLM,CVX,GNS,INJ,KNC,LQTY
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 57
T2_EVIDENCE_ACCEPTED                = 57
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 57
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 14.074074074074074
T3_REVIEWED_SYMBOLS                 = 57
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 57
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH07_REGRESSION     = 185_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 06

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH06
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = API3,BAND,CELR,1INCH,COW,JTO,ETHFI,IOTX
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 49
T2_EVIDENCE_ACCEPTED                = 49
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 49
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 12.098765432098766
T3_REVIEWED_SYMBOLS                 = 49
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 49
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH06_REGRESSION     = 178_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## FastAPI Lifespan Migration V1

~~~text
CHANGE_ID                           = SPOT_V4_FASTAPI_LIFESPAN_V1
STATUS                              = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                          = 11938a12ccb51c7bf0016b6d041530f945fd418e
RUNTIME_BASELINE                    = f6e56065bfb8d35ff87b3a2492cb9cc547f27202
FASTAPI_VERSION                     = 0.141.1
OLD_LIFECYCLE                       = APP_ON_EVENT_STARTUP_SHUTDOWN
NEW_LIFECYCLE                       = FASTAPI_LIFESPAN_CONTEXT
ON_EVENT_DECORATORS_AFTER           = 0
UNIT_LIFESPAN_REGRESSION            = 4/4_PASS
CUTOVER_CONTRACT_REGRESSION         = 5/5_PASS
FOCUSED_WOF6_LIFESPAN_REGRESSION    = 172/172_PASS
UVICORN_STARTUP_SHUTDOWN            = PASS
FASTAPI_DEPRECATION_WARNING          = 0
NEW_PYTHON_DEPENDENCY               = NO
NEW_SCHEDULER                       = NO
NEW_MARKET_COLLECTOR                = NO
READY_MUTATION                      = NO
PAPER_MUTATION                      = NO
CANONICAL_TELEGRAM_MUTATION         = NO
BE_MUTATION                         = NO
LIVE_ORDER_CHANGE                   = NO
ROOT_CUTOVER                        = PASS
RUNTIME_SOURCE_PARITY               = 52/52_PASS
FOCUSED_OBSERVER_POST_LIFESPAN      = PASS
WOF4_DEMAND_POST_LIFESPAN           = PASS
FASTAPI_HTTP_ACCEPTANCE             = PASS
FINAL_STATUS                        = PASS_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER
~~~


## Global Taxonomy V2 Evidence + Review Batch 05

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH05
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = FET,THETA,ICP,ENS,CHZ,MANA,SAND,APE
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 41
T2_EVIDENCE_ACCEPTED                = 41
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 41
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 10.123456790123457
T3_REVIEWED_SYMBOLS                 = 41
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 41
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH05_REGRESSION     = 171_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## Global Taxonomy V2 Evidence + Review Batch 04

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH04
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = GMX,SNX,PENDLE,PYTH,IMX,STX,ZEC,SSV
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 33
T2_EVIDENCE_ACCEPTED                = 33
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 33
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 8.148148148148149
T3_REVIEWED_SYMBOLS                 = 33
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
REVIEWED_PENDING_SYMBOLS_DISTINCT   = YES
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
CUTOVER_CUMULATIVE_COUNT_LOCK       = 33
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH04_REGRESSION     = 164_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## WOF-6 Focused WATCH_ONLY Production Closeout

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF6_PRODUCTION_CLOSEOUT
STATUS                        = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                    = f6e56065bfb8d35ff87b3a2492cb9cc547f27202
RUNTIME_SOURCE_PARITY         = 52/52_PASS
FINAL_PREDEPLOY_REGRESSION    = PASS
FOCUSED_OBSERVER_CYCLE        = PASS
WOF4_DEMAND_RUNTIME_GATE      = PASS
WOF4_DEMAND_SYMBOL_COUNT      = 0
WOF5_EVENT_RUNTIME_GATE       = PASS
WOF5_EVENT_COUNT              = 16
WOF6_HTTP_UI_ACCEPTANCE       = PASS
LEGACY_FALSE_WATCH_REMOVED    = 4
MI_RUNTIME_CHANGE             = NO
MI_ACTIVE                     = INACTIVE
MI_ENABLED                    = DISABLED
BE_TIMERS_ENABLED             = 0
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
FASTAPI_ON_EVENT_DEPRECATION  = OPEN_SEPARATE_MAINTENANCE

## Global Taxonomy V2 Evidence + Review Batch 03

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH03
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = TIA,ATOM,AXS,GALA,CAKE,CRV,COMP,LDO
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 25
T2_EVIDENCE_ACCEPTED                = 25
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 25
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 6.172839506172839
T3_REVIEWED_SYMBOLS                 = 25
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH03_REGRESSION     = 157_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## WOF-6 Stop-State Polling Hotfix

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WOF6_STOP_STATE_POLL_V1
FAILED_DEPLOY_SHA             = 720c9c0e261ad1d99fe4214f9fa9fc7dc4e0cc14
FAILED_STEP                   = STEP_7_STOP_WRITER_PRE_MIGRATION
AUTO_ROLLBACK                 = PASS
RESTORED_PRESENTATION         = d51134543f40412f78ae17d17d005283f91a7573
STOP_CHECK_BEFORE             = ONE_SHOT_IS_ACTIVE
STOP_CHECK_AFTER              = BOUNDED_ACTIVE_STATE_POLL_30S
STOP_TIMEOUT_DIAGNOSTIC       = YES
CUTOVER_CONTRACT_TESTS        = 11/11_PASS
FOCUSED_PLUS_WOF6_REGRESSION  = 163/163_PASS
LEGACY_MIGRATION_CHANGE       = NO
WOF4_RUNTIME_GATE_CHANGE      = NO
WOF5_RUNTIME_GATE_CHANGE      = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RETRY_ROOT_CUTOVER            = PENDING_NEW_MERGED_SHA

## Global Taxonomy V2 Evidence + Review Batch 02

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH02
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = SUI,SEI,KAVA,FLOW,DYDX,EIGEN,FIL,LINK
BATCH_ROWS                          = 8
TOTAL_EVIDENCE_ROWS_AFTER_BATCH     = 17
T2_EVIDENCE_ACCEPTED                = 17
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 17
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 4.197530864197531
T3_REVIEWED_SYMBOLS                 = 17
T3_REVIEW_REJECTED                  = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
TARGETED_REGRESSION                 = 20_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_BATCH02_REGRESSION     = 150_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
~~~

## WOF-6 Focused WATCH_ONLY Exact-SHA Cutover

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF6_CUTOVER_V1
STATUS                        = SOURCE_VALIDATED_ROOT_CUTOVER_PENDING
PRODUCTION_BASELINE_SHA       = d51134543f40412f78ae17d17d005283f91a7573
IMPLEMENTATION_BASE_MAIN      = 7059fdc67c9aa01c63bb14a48e939868e696adee
CUTOVER_HELPER                = deploy/wof6_focused_watch_only/cutover.sh
PROVENANCE_GUARD              = deploy/wof6_focused_watch_only/provenance_guard.py
CUTOVER_TEST                  = tests/test_spot_v4_wof6_cutover_v1.py
CUTOVER_CONTRACT_TESTS        = 9/9_PASS
FOCUSED_PLUS_WOF6_REGRESSION  = 161/161_PASS
LEGACY_FALSE_WATCH_MIGRATION  = STRICT_SIGNATURE_ONLY
WOF4_DEMAND_RUNTIME_GATE      = REQUIRED
WOF5_EVENT_RUNTIME_GATE       = REQUIRED
WOF5_UI_RUNTIME_GATE          = REQUIRED
MI_RUNTIME_CHANGE             = NO
NEW_MARKET_COLLECTOR          = NO
NEW_SCHEDULER                 = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
ROOT_CUTOVER                  = PENDING
POSTDEPLOY_CLOSEOUT           = PENDING
~~~


## Global Taxonomy V2 Evidence + Review Batch 01

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH01
STATUS                              = SOURCE_VALIDATED_RESEARCH_CUTOVER_PENDING
SYMBOLS                             = ADA,ALGO,ASTR,AVAX,BNB,CELO,CFX,EGLD,ETH
OFFICIAL_SOURCE_ROWS                = 9
T2_EVIDENCE_ACCEPTED                = 9
T2_EVIDENCE_REJECTED                = 0
T2_PROPOSALS                        = 9
T2_AMBIGUOUS                        = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 2.2222222222222223
T3_REVIEW_ACCEPTED                  = 9
T3_REVIEW_REJECTED                  = 0
T3_REVIEWED_SYMBOLS                 = 9
T3_PROPOSAL_REVIEW_COVERAGE_PCT     = 100.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
CANONICAL_REGISTRY_MUTATION         = NO
CANONICAL_WRITE                     = NO
TAXONOMY_CONFIDENCE                 = NULL_UNTIL_CANONICAL_REVIEW
TARGETED_REGRESSION                 = 22_PASS
FULL_RESEARCH_PREVIEW               = PASS
FULL_CR_PLUS_BATCH01_REGRESSION     = 143_PASS_1_SKIP
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
READY_MUTATION                      = NO
PAPER_MUTATION                      = NO
CANONICAL_TELEGRAM_MUTATION         = NO
BE_MUTATION                         = NO
LIVE_ORDER_CHANGE                   = NO
~~~

## Global Taxonomy V2 T3 Review Layer

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T3
STATUS                              = SOURCE_VALIDATED_RESEARCH_DEPLOY_PENDING
REVIEW_ONLY                         = YES
CANONICAL_REGISTRY_MUTATION         = NO
CURRENT_T2_PROPOSALS                = 0
CURRENT_REVIEWED_SYMBOLS            = 0
PROPOSAL_REVIEW_COVERAGE_PCT        = 0.0
SOURCE_GAP                          = NO_T2_PROPOSALS_TO_REVIEW
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
TARGETED_REGRESSION                 = 16_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_T3_REGRESSION          = 134_PASS_1_SKIP
REVIEW_INPUT_PRESERVED              = YES
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
READY_MUTATION                      = NO
PAPER_MUTATION                      = NO
CANONICAL_TELEGRAM_MUTATION         = NO
BE_MUTATION                         = NO
LIVE_ORDER_CHANGE                   = NO
~~~

## WOF-5 WATCH_ONLY Live Alert + UI Semantics

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF5_ALERT_UI_V1
STATUS                        = SOURCE_VALIDATED_NO_CUTOVER
BASE_MAIN_SHA                 = ff67e1a00c6a9d09b37c96a032e85317628df027
OBSERVER_SCHEMA               = 1.3.0
EVENT_SCHEMA                  = 1.1.0
WATCH_MATERIAL_EVENTS         = IGNITION_READY,IGNITION_ACTIVE,SETUP_DEGRADED,DATA_STALE
WATCH_NONMATERIAL_STATES      = WATCHING,SETUP_BUILDING
FALSE_SYNTHETIC_WATCH_STALE   = BLOCKED
HOLDER_STALE_BEHAVIOR         = PRESERVED
WATCH_HOLDER_PNL              = NOT_APPLICABLE
ASSET_CACHE_BUSTER            = wof5v1
TARGETED_WOF5_REGRESSION      = 47/47_PASS
FOCUSED_POSITION_REGRESSION   = 152/152_PASS
NEW_MARKET_COLLECTOR          = NO
NEW_SCHEDULER                 = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RUNTIME_CUTOVER               = NO
NEXT_SCOPE                    = WOF-6_FINAL_CUTOVER

## Global Taxonomy V2 T2 Proposal Evidence Layer

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T2
STATUS                              = SOURCE_VALIDATED_RESEARCH_DEPLOY_PENDING
PROPOSAL_ONLY                       = YES
CANONICAL_REGISTRY_MUTATION         = NO
SECTOR_FRAMEWORK_COUNT              = 18
OTHER_BUCKET                        = PROHIBITED
CURRENT_EVIDENCE_ROWS               = 0
CURRENT_PROPOSALS                   = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT      = 0.0
CANONICAL_RESOLUTION_COVERAGE_PCT   = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE   = NULL_PENDING_ELIGIBILITY_RESOLUTION
SOURCE_GAP                          = NO_EVIDENCE_BUNDLE_ROWS
TARGETED_REGRESSION                 = 17_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_T2_REGRESSION          = 124_PASS_1_SKIP
EVIDENCE_INPUT_PRESERVED            = YES
WEB_RESTART                         = NO
PAPER_TIMER_CHANGE                  = NO
NEW_SCHEDULER                       = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
READY_MUTATION                      = NO
PAPER_MUTATION                      = NO
CANONICAL_TELEGRAM_MUTATION         = NO
BE_MUTATION                         = NO
LIVE_ORDER_CHANGE                   = NO
~~~

## WOF-4 Focused → MI Demand Continuity

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WOF4_MI_DEMAND_CONTINUITY_V1
STATUS                        = SOURCE_VALIDATED_NO_CUTOVER
BASE_MAIN_SHA                 = ab95dad5400b3f9657e3c9339df6883adec17fbc
MI_AUDITED_MAIN_SHA           = dd4532be74e50ff3e64504c22939be1f114259e4
MI_WOF4_MERGE_SHA             = 60469018fa7a20b7c51e257fc70ef8d536e702c1
DEMAND_MODEL                  = SPOT_V4_FOCUSED_POSITION_DEMAND_V1
DEMAND_SOURCE                 = SPOT_FOCUSED_POSITIONS
DEMAND_PRIORITY_CLASS         = CURRENT_MONITORED
DEMAND_PRIORITY_HINT          = 20
DEMAND_REGISTRY_DRIVEN        = YES
DISCOVERY_INDEPENDENT         = YES
WRITE_BEFORE_EVIDENCE_BUILD   = YES
LEGACY_MI_REACTIVATION        = NO
NEW_MARKET_COLLECTOR          = NO
NEW_SCHEDULER                 = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RUNTIME_CUTOVER               = NO
NEXT_SCOPE                    = WOF-5_LIVE_ALERT_UI_SEMANTICS
~~~


## Global Taxonomy V2 T1 Universe Resolution Baseline

~~~text
CHANGE_ID                           = SPOT_V4_GLOBAL_TAXONOMY_V2_T1
STATUS                              = SOURCE_VALIDATED_RESEARCH_DEPLOY_PENDING
ACTIVE_UNIVERSE                     = 405
LEGACY_CLASSIFIED_ACTIVE            = 33
EXPLICITLY_EXCLUDED                 = 0
PENDING_CLASSIFICATION              = 372
UNIVERSE_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
TAXONOMY_CLASSIFICATION_COVERAGE    = NULL_PENDING_ELIGIBILITY_RESOLUTION
ANTI_OTHER_BUCKET_RULE              = YES
EXHAUSTIVE                          = NO
LEGACY_CONFIDENCE                   = UNREVIEWED_NULL
TARGETED_REGRESSION                 = 18_PASS
RUNTIME_PREVIEW                     = PASS
FULL_CR_PLUS_T1_REGRESSION           = 115_PASS_1_SKIP
DEDICATED_RESEARCH_CUTOVER            = YES
WEB_RESTART                           = NO
PAPER_TIMER_CHANGE                    = NO
NEW_SCHEDULER                         = NO
DECISION_AUTHORITY                  = NONE
EXECUTION_EFFECT                    = NONE
READY_MUTATION                      = NO
PAPER_MUTATION                      = NO
CANONICAL_TELEGRAM_MUTATION         = NO
BE_MUTATION                         = NO
LIVE_ORDER_CHANGE                   = NO
~~~

## Capital Rotation Historical Replay V2

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_HISTORICAL_REPLAY_V2
STATUS                        = SOURCE_VALIDATED_PRODUCTION_CUTOVER_PENDING
REPLAY_MODEL                  = SPOT_V4_WEB_CAPITAL_ROTATION_REPLAY_V2
T0_NO_LOOKAHEAD               = YES
T0_FUTURE_OUTCOME_READ        = NO
EVALUATION_SOURCE             = HOLDOUT_LATEST_DETECTION_ROWS
EVALUATION_MATURE_ONLY        = YES
EVALUATION_FEEDBACK_TO_SCORE  = NO
OUTCOME_FIELDS                = PLUS5,PLUS10,PLUS20,MFE72,MAE72,ENTRY_PRICE
UNSUPPORTED_NOT_FABRICATED    = PLUS3,MFE1H,MFE6H,MFE24H,TOP20,TOP10,TOP5
TARGETED_REGRESSION           = 25_PASS
RUNTIME_PREVIEW               = PASS
FULL_CR_REGRESSION            = 107_PASS_1_SKIP
ROOT_PREDEPLOY_TEST_INCLUDED  = YES
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation Candidate Detail V2

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_CANDIDATE_DETAIL_V2
STATUS                        = SOURCE_VALIDATED_PRODUCTION_CUTOVER_PENDING
DETAIL_SECTIONS               = ROTATION_CONTEXT,LIVE_CONFIRMATION,STRUCTURE,DOWNSTREAM_AUTHORITY
CURRENT_PRICE_INFERENCE       = NONE
LATEST_CLOSE_LABEL            = MEMORY_CLOSE
NULL_SEMANTICS                = PRESERVED
FUNDAMENTAL_ATTRACTOR         = DEFERRED_NO_PRODUCER_CONTRACT
TARGETED_REGRESSION           = 20_PASS_1_SKIP
RUNTIME_PREVIEW               = PASS
FULL_CR_REGRESSION             = 102_PASS_1_SKIP
ROOT_PREDEPLOY_TEST_INCLUDED  = YES
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation Cutover Predeploy Testset V2

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_CUTOVER_TESTSET_V2
STATUS                        = SOURCE_VALIDATED_ROOT_CUTOVER_PENDING
ADDED_PREDEPLOY_TESTS         = DEPLOY_GUARD,UI_CORRECTNESS_V2,TAXONOMY_INFRA
EXPANDED_PREDEPLOY_REGRESSION = 97_PASS_1_SKIP
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation Taxonomy V1.2 Infrastructure Expansion

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_TAXONOMY_INFRA_V1_2
STATUS                        = SOURCE_VALIDATED_SHADOW_CUTOVER_PENDING
TAXONOMY_VERSION              = SOP_V1_1_PLUS_INFRA_20261006
ADDED_SECTOR                  = INFRASTRUCTURE_WEB3_INFRA
ADDED_SYMBOLS                 = QNT,GTC,ZRO,SYN,GRT,FLUX,VTHO,AR
ACTIVE_SYMBOLS                = 405
CLASSIFIED_ACTIVE_BEFORE      = 25
CLASSIFIED_ACTIVE_AFTER       = 33
GLOBAL_COVERAGE_BEFORE_PCT    = 6.172839506172839
GLOBAL_COVERAGE_AFTER_PCT     = 8.148148148148149
TAXONOMY_EXHAUSTIVE           = NO
PROMOTION_ELIGIBLE            = NO
PROMOTION_BLOCKED_REASON      = NON_EXHAUSTIVE_TAXONOMY
ISOLATED_SHADOW_ACCEPTANCE    = PASS
ISOLATED_UI_PREVIEW           = PASS
TARGETED_REGRESSION           = 15_PASS_1_SKIP
FULL_CR_REGRESSION             = 96_PASS_1_SKIP
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation UI V2 Asset Regex Hotfix

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_UI_V2_ASSET_REGEX_FIX
STATUS                        = SOURCE_VALIDATED_ROOT_RECUTOVER_PENDING
ROOT_CAUSE                    = DOUBLE_ESCAPED_ASSET_DISCOVERY_REGEX
FIX                           = SINGLE_REGEX_ESCAPES_FOR_DOT_AND_QUERY
REGEX_RUNTIME_REPRO           = PASS
FULL_CR_REGRESSION             = 93_PASS_1_SKIP
FAILED_ATTEMPT_AUTO_ROLLBACK  = PASS
PRODUCTION_MUTATION_RETAINED  = NO
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation UI Correctness V2 Cutover Acceptance Fix

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_UI_V2_CUTOVER_ACCEPTANCE_FIX
STATUS                        = SOURCE_VALIDATED_ROOT_RECUTOVER_PENDING
ROOT_CAUSE                    = HTTP_ACCEPTANCE_HARD_CODED_JS_CACHE_BUSTER_V1
FIX                           = DISCOVER_AND_VERIFY_SERVED_CR_JS_CSS_ASSETS
STEP11_PREVIEW_REPRO          = PASS
TARGETED_REGRESSION           = 32_PASS_1_SKIP
FULL_CR_REGRESSION             = 92_PASS_1_SKIP
FAILED_ATTEMPT_AUTO_ROLLBACK  = PASS
PRODUCTION_MUTATION_RETAINED  = NO
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation UI Correctness V2

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_UI_CORRECTNESS_V2
STATUS                        = SOURCE_VALIDATED_PRODUCTION_CUTOVER_PENDING
BASE_UI                       = SPOT_V4_CAPITAL_ROTATION_SHADOW_V1
NULL_MISSING_SEMANTICS        = CORRECTED
ROT_EVIDENCE_COVERAGE         = VISIBLE_EXISTING_METADATA
IGN_EVIDENCE_COVERAGE         = VISIBLE_EXISTING_METADATA
SECTOR_MEMBER_COVERAGE        = EXPLICIT
GLOBAL_TAXONOMY_COVERAGE      = EXPLICIT
CURRENT_GLOBAL_TAXONOMY_PCT   = APPROX_6.17
COMPACT_CANDIDATE_TABLE       = YES
DETAIL_REPLAY_PADDING         = YES
TARGETED_UI_REGRESSION        = 27_PASS_1_SKIP
FULL_CR_REGRESSION             = 91_PASS_1_SKIP
REAL_RUNTIME_HTTP_ACCEPTANCE  = PASS
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation V1 Cutover Stage Dependency Fix

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_CUTOVER_STAGE_FIX_V1
STATUS                        = SOURCE_VALIDATED_ROOT_RECUTOVER_PENDING
ROOT_CAUSE                    = PARTIAL_STAGE_MISSING_SHARED_SPOT_V4_IMPORTS
FIX                           = FULL_EXACT_SHA_GIT_ARCHIVE_FOR_PREDEPLOY_REGRESSION
TARGETED_REGRESSION           = 86_PASS_1_SKIP
FAILED_ATTEMPT_RUNTIME_CHANGE = NONE
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

## Capital Rotation V1 Shadow Backend Activation

~~~text
CHANGE_ID                     = SPOT_V4_CAPITAL_ROTATION_SHADOW_LAYER_V1
STATUS                        = SHADOW_BACKEND_ACTIVE_PROMOTION_BLOCKED
SOURCE_BRANCH_HEAD_BASE       = 66dcdae53a985991277a5a367ebf66f4fad1022b
RUNTIME_DEPLOY_SHA            = 66dcdae53a985991277a5a367ebf66f4fad1022b
RUNTIME_APP_BLOB_PARITY       = 16/16_PASS
HISTORICAL_START              = 2025-09-01
HISTORICAL_ARCHIVE_END        = 2026-10-05
DISCOVERED_USDT_SYMBOLS       = 604
FULL_UNIVERSE_TIMEFRAMES      = 1H,1D
HISTORICAL_TASKS              = 1208
HISTORICAL_TASK_FAILURES      = 0
PRIMARY_REPLAY_END            = 2026-10-05
PRIMARY_REPLAY_NO_LOOKAHEAD   = PASS
TARGETED_FIXTURES             = 19
TARGETED_FIXTURE_TF           = 5M,15M
TARGETED_DOWNLOAD_TASKS       = 38/38_PASS
TAXONOMY_COVERAGE_STATE       = PARTIAL_EXPLICIT_UNCLASSIFIED
LATEST_TAXONOMY_COVERAGE_PCT  = APPROX_6.17
PROMOTION_ELIGIBLE            = NO
PROMOTION_STATUS              = BLOCKED_SHADOW_ONLY
FORWARD_SHADOW                = ACTIVE_EXISTING_PAPER_CYCLE
NEW_SCHEDULER                 = NO
UI_ISOLATED_HTTP_ACCEPTANCE   = PASS
PRODUCTION_PRESENTATION       = NOT_CUT_OVER_SENTINELX_READ_ONLY
DECISION_AUTHORITY            = NONE
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
ROLLBACK_TARGET               = /home/spot-v4-hotfix-backups/capital_rotation_v1_pre_66dcdae5/rollback.sh
DEPLOYMENT_RECEIPT            = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1/deployment_receipt.json
NEXT_SCOPE                    = FORWARD_EVIDENCE_PLUS_TAXONOMY_COVERAGE_REVIEW
~~~

## WOF-3 WATCH_ONLY Intelligence Engine

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF3_INTELLIGENCE_V1
STATUS                        = SOURCE_VALIDATED_NO_CUTOVER
BASE_MAIN_SHA                 = f3edd3a4545377baa08d0e2946910bbf36772d56
RUNTIME_BASELINE_SHA          = 44369fef12d52da51b5fa26046e91b3d6cf751cb
WATCH_ENGINE_MODEL            = SPOT_V4_FOCUSED_POSITION_WATCH_STATE_SHADOW_V1
WATCH_ENGINE_SCHEMA           = 1.0.0
TARGETED_WOF3_REGRESSION       = 52/52_PASS
FOCUSED_POSITION_REGRESSION    = 135/135_PASS
WATCH_STATES                  = WATCHING,SETUP_BUILDING,IGNITION_READY,IGNITION_ACTIVE,SETUP_DEGRADED,DATA_STALE
IGNITION_RS_REQUIRED          = YES
IGNITION_INTERNAL_SONAR_REQ   = YES
STALE_FAIL_CLOSED             = YES
EXTERNAL_AMPLIFIER_ONLY       = YES
RESERVOIR_SECONDARY_ONLY      = YES
HOLDER_ENGINE_CHANGED         = NO
NEW_MARKET_COLLECTOR          = NO
NEW_SCHEDULER                 = NO
DECISION_AUTHORITY            = NONE_CANONICAL
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RUNTIME_CUTOVER               = NO
NEXT_SCOPE                    = WOF-4_FOCUSED_MI_DEMAND_CONTINUITY
~~~

## WOF-2 WATCH_ONLY Evidence / Live-Price Path

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF2_EVIDENCE_V1
STATUS                        = SOURCE_VALIDATED_NO_CUTOVER
BASE_MAIN_SHA                 = 56c62fd7642fedc37e05112bc7e3e8614b222002
RUNTIME_BASELINE_SHA          = 44369fef12d52da51b5fa26046e91b3d6cf751cb
FOCUSED_EVIDENCE_SCHEMA       = 1.1.0
COMPACT_OBSERVER_SCHEMA       = 1.1.0
DETAIL_SCHEMA                 = 1.1.0
WATCH_CURRENT_PRICE           = EXISTING_BACKEND_PROVIDER
WATCH_TIMEFRAMES              = 5M,15M,1H
WATCH_BS_CONTEXT              = YES
WATCH_SONAR_CONTEXT           = YES
WATCH_HOLDER_PNL              = NOT_APPLICABLE
WATCH_STATE_ENGINE            = NOT_YET_WOF3
NEW_MARKET_COLLECTOR          = NO
NEW_SCHEDULER                 = NO
DECISION_AUTHORITY            = NONE_CANONICAL
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RUNTIME_CUTOVER               = NO
NEXT_SCOPE                    = WOF-3_WATCH_INTELLIGENCE_ENGINE
~~~

## WOF-1 WATCH_ONLY Contract Freeze

~~~text
CHANGE_ID                     = SPOT_V4_FOCUSED_WATCH_ONLY_WOF1_V1
STATUS                        = SOURCE_CONTRACT_FROZEN
BASE_MAIN_SHA                 = 0624c5fe29399246038c58633c9ce212642b21ca
RUNTIME_BASELINE_SHA          = 44369fef12d52da51b5fa26046e91b3d6cf751cb
WATCH_ONLY_SEMANTICS          = OBSERVATION_NOT_EXISTING_HOLDER
WATCH_ONLY_STATES             = WATCHING,SETUP_BUILDING,IGNITION_READY,IGNITION_ACTIVE,SETUP_DEGRADED,DATA_STALE
DECISION_AUTHORITY            = NONE_CANONICAL
EXECUTION_EFFECT              = NONE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
RUNTIME_CUTOVER               = NO
NEXT_SCOPE                    = WOF-2_EVIDENCE_LIVE_PRICE_PATH
~~~

## FPI-8 Production Closeout

~~~text
CHANGE_ID                     = SPOT_V4_FPI8_PRODUCTION_CLOSEOUT_20261005
STATUS                        = PRODUCTION_ACTIVE_VERIFIED
RUNTIME_DEPLOY_SHA            = 44369fef12d52da51b5fa26046e91b3d6cf751cb
CUTOVER_STATUS                = PASS_FPI8_FOCUSED_EVENTS_LIVE_ALERT_EXACT_SHA_CUTOVER
RUNTIME_SOURCE_PARITY         = 47/47_PASS
FOCUSED_ACTIVE_COUNT          = 2
FIRST_EVENT_COUNT             = 0
LIVE_ALERT_SCHEMA             = 1.2.0
FOCUSED_EVENT_PROJECTION      = SHADOW_UI_ONLY
FOCUSED_EVENT_TELEGRAM        = DISABLED
FOCUSED_EVENT_AUTHORITY       = NONE_CANONICAL
FOCUSED_EVENT_EXECUTION       = NONE
BE_TIMERS_ENABLED             = 0
BROWSER_BINANCE_CONNECTIONS   = 0
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
DEPLOY_RECEIPT                = SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT-44369fef-20261005T152911Z/deploy.receipt.txt
~~~

## FPI-8 Event-Store Cutover Race Repair

~~~text
CHANGE_ID                     = SPOT_V4_FPI8_EVENT_STORE_CUTOVER_RACE_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
FAILED_DEPLOY_SHA             = 7316f845df4e050b011a876c62bd57a639f37d51
FAILED_DEPLOY_RESULT          = AUTO_ROLLBACK_PASS
CURRENT_PRODUCTION_BASELINE   = 896042be666256096234769a5b7615f75bbe8331
ROOT_CAUSE                    = OBSERVER_FRESH_PRECEDES_EVENT_STORE_WRITE
ROLLBACK_RACE                 = WRITER_COULD_RECREATE_EVENT_FILE_AFTER_CLEANUP
EVENT_STORE_READY_WAIT        = ADDED_30S_BOUNDED
ROLLBACK_WRITER_ORDER         = RESTART_BEFORE_EVENT_STATE_CLEANUP
ORPHAN_RESIDUE_HANDLING       = AUDIT_BACKUP_THEN_CLEAN
TARGETED_FPI_REGRESSION       = 47/47_PASS
BS_MUTATION                   = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## FPI-8 Deploy Provenance Guard V2

~~~text
CHANGE_ID                     = SPOT_V4_FPI8_DEPLOY_PROVENANCE_GUARD_V2
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
EXACT_DEPLOY_SHA              = REQUIRED
MERGED_ANCESTOR               = REQUIRED
SPOT_V4_WEB_TREE_PARITY       = REQUIRED
CUTOVER_SCRIPT_BLOB_PARITY    = REQUIRED
PROVENANCE_GUARD_BLOB_PARITY  = REQUIRED
DOC_RESEARCH_ONLY_MAIN_DRIFT  = ALLOWED_IF_DEPLOY_SCOPE_IDENTICAL
RUNTIME_SCOPE_DRIFT           = FAIL_CLOSED
TARGETED_FPI_REGRESSION       = 42/42_PASS
PREVIOUS_ATTEMPTS             = 2_PRECUTOVER_NO_RUNTIME_CHANGE
CURRENT_PRODUCTION_BASELINE   = 896042be666256096234769a5b7615f75bbe8331
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## FPI-8 Focused Events → Live Alert

~~~text
CHANGE_ID                     = SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
BASE_MAIN_SHA                 = 56c1fbcb906268beae211202fea21d23c553e59b
MATERIAL_EVENTS                = SECOND_IGNITION,PROTECT,EXIT_WARN,EXIT,DATA_STALE
FIRST_OBSERVATION              = BASELINE_NO_EVENT
SAME_MATERIAL_STATE_DEDUP      = YES
REENTRY_CAN_EMIT_NEW_EVENT     = YES
LIVE_ALERT_UNION               = PRESENTATION_ONLY
FOCUSED_BADGE                  = FOCUSED_POSITION_MANUAL
TELEGRAM_DELIVERY              = NO
OBSERVER_CADENCE_SECONDS       = 60
NEW_SYSTEMD_TIMER              = NO
NEW_MARKET_COLLECTOR           = NO
BROWSER_BINANCE_CONNECTIONS    = 0
TARGETED_FPI_REGRESSION        = 38/38_PASS
KNOWN_BASELINE_FAILURES        = 5_REPRODUCED_ON_CLEAN_BASE
PYTHON_COMPILE                 = PASS
JS_SYNTAX                      = PASS
DEPLOY_SCRIPT_SYNTAX           = PASS
SHADOW_ONLY                    = YES
AUTOMATIC_PROMOTION            = NO
READY_MUTATION                 = NO
PAPER_MUTATION                 = NO
CANONICAL_TELEGRAM_MUTATION    = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
~~~
## FPI-7 Focused Detail Modal

~~~text
CHANGE_ID                     = SPOT_V4_FPI7_FOCUSED_DETAIL_MODAL_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
BASE_MAIN_SHA                 = 749602922883280364ea30dc3dd0522b460e25e5
DETAIL_MODEL                  = SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1
LAZY_DETAIL                   = YES
ROOT_DEEP_EVIDENCE            = NO
DETAIL_DEEP_EVIDENCE          = BOUNDED_DERIVED_ONLY
RAW_CANDLES_RETURNED          = NO
BROWSER_BINANCE_CONNECTIONS   = 0
TARGETED_FPI_TESTS            = 114/114_PASS
JS_SYNTAX                     = PASS
SHADOW_ONLY                   = YES
AUTOMATIC_PROMOTION           = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
FPI8_LIVE_ALERT               = DEFERRED
~~~

## FPI-6B Compact Intelligence Observer production closeout

```text
CHANGE_ID                     = SPOT_V4_FPI6B_COMPACT_INTELLIGENCE_OBSERVER_CLOSEOUT
STATUS                        = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                    = 091e383e160f9fa2912e2d32977662edccd36364
CURRENT_PRESENTATION          = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/091e383e160f9fa2912e2d32977662edccd36364
RECEIPT                       = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-091e383e-20261005T122104Z/deploy.receipt.txt
ROLLBACK                      = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-091e383e-20261005T122104Z/rollback.sh
STAGE_PARITY                  = 45/45_PASS
RELEASE_PARITY                = 45/45_PASS
RUNTIME_SOURCE_PARITY         = 45/45_PASS
FIRST_OBSERVER_CYCLE          = PASS
OBSERVER_CADENCE_SECONDS      = 60
SUBSEQUENT_CYCLE_REFRESH      = PASS
PENGU_UI_STATE                = WATCH
PENGU_INTERNAL_STATE          = HOLD_STALLED
SAGA_UI_STATE                 = HOLD
SAGA_INTERNAL_STATE           = HOLD_HEALTHY
SHADOW_ONLY                   = YES
AUTOMATIC_PROMOTION           = NO
NEW_MARKET_COLLECTOR          = NO
NEW_SYSTEMD_TIMER             = NO
MI_PROVIDER                   = INACTIVE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
```
## FPI-6B Compact Intelligence Observer

```text
CHANGE_ID                     = SPOT_V4_FPI6B_COMPACT_INTELLIGENCE_OBSERVER_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
OBSERVER_CADENCE_SECONDS      = 60
ACTIVE_SYMBOLS_ONLY           = YES
NEW_SYSTEMD_TIMER             = NO
NEW_MARKET_COLLECTOR          = NO
SHADOW_ONLY                   = YES
AUTOMATIC_PROMOTION           = NO
ROOT_DEEP_EVIDENCE            = NO
BROWSER_BINANCE_CONNECTIONS   = 0
RELEVANT_REGRESSION           = 117/117_PASS
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
```

## Focused Positions no-horizontal-scroll production closeout

~~~text
CHANGE_ID                     = SPOT_V4_FPI6_NO_HORIZONTAL_SCROLL_CLOSEOUT
STATUS                        = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                    = 476dfe5ec3e3a76a08d1c07ead2c1819ae5f8f9e
CURRENT_PRESENTATION          = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/476dfe5ec3e3a76a08d1c07ead2c1819ae5f8f9e
RECEIPT                       = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-476dfe5e-20261005T091451Z/deploy.receipt.txt
ROLLBACK                      = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-476dfe5e-20261005T091451Z/rollback.sh
STAGE_PARITY                  = 44/44_PASS
RELEASE_PARITY                = 44/44_PASS
RUNTIME_SOURCE_PARITY         = 44/44_PASS
HTTP_ACCEPTANCE               = PASS
NO_HORIZONTAL_SCROLL          = PASS
UPDATED_TWO_LINE_WIB          = PRESERVED
EDIT_STOP_UI                  = PRESERVED
FOCUSED_ACTIVE_COUNT          = 2
FOCUSED_WRITE_PATH_ACTIVE     = YES
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## Focused Positions no-horizontal-scroll refinement

~~~text
CHANGE_ID                     = SPOT_V4_FPI6_NO_HORIZONTAL_SCROLL_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
TABLE_WIDTH                   = 100_PERCENT
TABLE_MIN_WIDTH               = 0
WRAPPER_OVERFLOW_X            = HIDDEN
WRAPPER_OVERFLOW_Y            = AUTO
DESKTOP_HORIZONTAL_SCROLL     = NO
MOBILE_FORCED_MIN_WIDTH       = NO
MOBILE_ACTION_LAYOUT          = VERTICAL
MOBILE_ACTION_BUTTON_WIDTH    = 24PX
UPDATED_TWO_LINE_WIB          = PRESERVED
EDIT_STOP_UI                  = PRESERVED
TARGETED_REGRESSION           = 31/31_PASS
RELEVANT_FPI_REGRESSION       = 112/112_PASS
ISOLATED_HTTP_NO_SCROLL       = PASS
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## Focused Positions compact columns + split WIB timestamp

~~~text
CHANGE_ID                     = SPOT_V4_FPI6_COMPACT_COLUMNS_WIB_TIME_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
COIN_WIDTH                    = 24_PERCENT
PNL_WIDTH                     = 14_PERCENT
TYPE_MODE_WIDTH               = 17_PERCENT
MONITORING_WIDTH              = 18_PERCENT
UPDATED_WIDTH                 = 17_PERCENT
ACTION_WIDTH                  = 10_PERCENT
TABLE_MIN_WIDTH               = 660PX
UPDATED_DATE_FORMAT           = DD/MM/YYYY
UPDATED_TIME_FORMAT           = HH.MM.SS_WIB
TIMEZONE                      = ASIA_JAKARTA
TARGETED_REGRESSION           = 29/29_PASS
RELEVANT_FPI_REGRESSION       = 110/110_PASS
ISOLATED_HTTP_COLUMNS         = PASS
ISOLATED_HTTP_WIB_TIME        = PASS
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## Focused Position Edit + Stop Monitoring production closeout

~~~text
CHANGE_ID                    = SPOT_V4_FPI6_EDIT_STOP_PRODUCTION_CLOSEOUT
STATUS                       = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                   = 26a851408abda58a80f22b2fb4cfd543a313f3c0
CURRENT_PRESENTATION         = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/26a851408abda58a80f22b2fb4cfd543a313f3c0
RECEIPT                      = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-26a85140-20261005T081357Z/deploy.receipt.txt
ROLLBACK                     = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-26a85140-20261005T081357Z/rollback.sh
STAGE_PARITY                 = 44/44_PASS
RELEASE_PARITY               = 44/44_PASS
RUNTIME_SOURCE_PARITY        = 44/44_PASS
HTTP_ACCEPTANCE              = PASS
EDIT_UI                      = PASS
STOP_UI                      = PASS
DEFAULT_STOP_REASON          = ROTATE_TO_STRONGER_COIN
FOCUSED_ACTIVE_COUNT         = 2
FOCUSED_WRITE_PATH_ACTIVE    = YES
HARD_DELETE                  = NO
HISTORY_PRESERVED            = YES
EXCHANGE_POSITION_CHANGED    = NO
READY_MUTATION               = NO
PAPER_MUTATION               = NO
CANONICAL_TELEGRAM_MUTATION  = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
~~~
## Focused Position Edit + Stop Monitoring

~~~text
CHANGE_ID                     = SPOT_V4_FPI6_EDIT_STOP_MONITORING_V1
STATUS                        = SOURCE_VALIDATED_CUTOVER_PENDING
EDIT_ACTION                   = ENABLED
EDIT_BACKEND                  = FPI1_EDIT_METADATA
STOP_ACTION                   = ENABLED
STOP_BACKEND                  = FPI1_STOP_MONITORING
HARD_DELETE                   = NO
DEFAULT_STOP_REASON           = ROTATE_TO_STRONGER_COIN
HISTORY_PRESERVED             = YES
EXCHANGE_POSITION_CHANGED     = NO
SAME_ORIGIN_GUARD             = YES
TARGETED_REGRESSION           = 27/27_PASS
RELEVANT_FPI_REGRESSION       = 108/108_PASS
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## FPI-6 Focused store write-path production closeout

~~~text
CHANGE_ID                     = SPOT_V4_FPI6_FOCUSED_STORE_WRITE_CLOSEOUT
STATUS                        = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                    = 3d37de7f5e4a5fbf7924230823a2b3aaba429699
DROPIN                        = /etc/systemd/system/fresh-rotation-web.service.d/97-focused-position-write.conf
FOCUSED_WRITE_PATH            = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
SERVICE_NAMESPACE_WRITE_PROBE = PASS
FOCUSED_API_READ              = PASS
PROTECTSYSTEM_STRICT          = PRESERVED
WEB_SERVICE                   = ACTIVE_ENABLED
UNIFIED_BS_TIMER              = ACTIVE_ENABLED
SIGNAL_DEV_TIMER              = ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER           = ACTIVE_ENABLED
BE_TIMERS_ENABLED             = 0
MI_PROVIDER                   = INACTIVE
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~
## FPI-6 Focused Position store systemd write-path hotfix

~~~text
CHANGE_ID                    = SPOT_V4_FPI6_FOCUSED_STORE_SYSTEMD_WRITE_V1
STATUS                       = SOURCE_VALIDATED_CUTOVER_PENDING
ROOT_CAUSE                   = PROTECTSYSTEM_STRICT_WITHOUT_FOCUSED_READWRITEPATH
DROPIN                       = deploy/spot-v4-focused-position-web-write.conf
INSTALLER                    = deploy/fpi6_focused_store_write/install.sh
WRITE_PATH_SCOPE             = EXACT_FOCUSED_POSITION_ROOT_ONLY
GLOBAL_GIT_CONFIG_MUTATION   = NO
ROLLBACK_PREBUILT            = YES
SERVICE_NAMESPACE_WRITE_TEST = YES
HOTFIX_REGRESSION            = 17/17_PASS
READY_MUTATION               = NO
PAPER_MUTATION               = NO
CANONICAL_TELEGRAM_MUTATION  = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
~~~
## FPI-6 two-column production closeout

~~~text
CHANGE_ID                        = SPOT_V4_FPI6_TWO_COLUMN_PRODUCTION_CLOSEOUT
STATUS                           = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                       = 446ded907496182d0254d53de6c0e850b3a484d7
CURRENT_PRESENTATION             = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/446ded907496182d0254d53de6c0e850b3a484d7
RECEIPT                          = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-446ded90-20261005T051337Z/deploy.receipt.txt
ROLLBACK                         = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-446ded90-20261005T051337Z/rollback.sh
STAGE_PARITY                     = 44/44_PASS
RELEASE_PARITY                   = 44/44_PASS
RUNTIME_SOURCE_PARITY            = 44/44_PASS
HTTP_ACCEPTANCE                  = PASS
DESKTOP_TWO_COLUMN               = PASS
MOBILE_STACK_BREAKPOINT          = PASS
MODAL_USE_CASE_MODE_TOOLTIPS     = PASS
TOP_NAV_TOOLTIP                  = NO
OPEN_PAPER_COUNT                 = 1
LIVE_ALERT_SCHEMA                = 1.2.0
DEEP_FPI_INITIAL_LOAD            = NO
BROWSER_BINANCE_CONNECTIONS      = 0
READY_MUTATION                   = NO
PAPER_MUTATION                   = NO
CANONICAL_TELEGRAM_MUTATION      = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
~~~
## FPI-6 presentation correction — two-column + modal option help

~~~text
CHANGE_ID                       = SPOT_V4_FPI6_TWO_COLUMN_OPTION_HELP_V1
STATUS                          = SOURCE_VALIDATED_CUTOVER_PENDING
DESKTOP_LAYOUT                  = LIVE_ALERT_LEFT__FOCUSED_RIGHT
MOBILE_LAYOUT                   = STACK_AT_MAX_980PX
FOUR_PRIORITY_POSITION          = BELOW_COMBINED_ROW
TOP_NAV_TOOLTIP                 = NO
MODAL_USE_CASE_TOOLTIP          = YES
MODAL_MODE_TOOLTIP              = YES
MODAL_OPTION_HELP_COUNT         = 5
SELECTED_OPTION_DYNAMIC_HELP    = YES
TARGETED_REGRESSION             = 25/25_PASS
RELEVANT_FPI_REGRESSION         = 104/104_PASS
ISOLATED_HTTP_TWO_COLUMN        = PASS
ISOLATED_MODAL_TOOLTIPS         = PASS
CUTOVER_LAYOUT_ACCEPTANCE       = STRENGTHENED
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
~~~

## Focused Position Intelligence V1 — FPI-6 Production Closeout

~~~text
CHANGE_ID                       = SPOT_V4_FPI6_PRODUCTION_CLOSEOUT_20261005
STATUS                          = PRODUCTION_ACTIVE_VERIFIED
DEPLOY_SHA                      = 911993c314a273331b21e915151c909b8cf9c34e
CURRENT_PRESENTATION            = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/911993c314a273331b21e915151c909b8cf9c34e
RECEIPT                         = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-911993c3-20261005T044218Z/deploy.receipt.txt
ROLLBACK                        = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-911993c3-20261005T044218Z/rollback.sh
CUTOVER_SCRIPT_EXACT_SHA        = PASS
STAGE_PARITY                    = 44/44_PASS
RELEASE_PARITY                  = 44/44_PASS
RUNTIME_SOURCE_PARITY           = 44/44_PASS
HTTP_ACCEPTANCE                 = PASS
ROOT_ORDER                      = LIVE_ALERT__FOCUSED_POSITIONS__FOUR_PRIORITY
LIVE_ALERT_SCHEMA               = 1.2.0_ACTIVE
FOCUSED_ACTIVE_COUNT_AT_CUTOVER = 0
OPEN_PAPER_BEFORE               = 1
OPEN_PAPER_AFTER                = 1
DEEP_FPI_INITIAL_LOAD           = NO
BROWSER_BINANCE_CONNECTIONS     = 0
UNIFIED_BS_RESTART              = NO
SIGNAL_DEV_RESTART              = NO
CUSTOM_SIGNAL_RESTART           = NO
MI_RESTART                      = NO
BE_TIMERS_ENABLED               = 0
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-7_FOCUSED_DETAIL_MODAL
~~~

Detailed closeout: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI6_ROOT_WEB_UI_20261005.md

## FPI-6 stage-path variable repair

```text
CHANGE_ID                    = SPOT_V4_FPI6_STAGE_PATH_VAR_FIX_V1
FAILURE                      = SHORT_UNDERSCORE_UNBOUND_VARIABLE
ROOT_CAUSE                   = AMBIGUOUS_SHELL_VARIABLE_CONCATENATION
FIX                          = BRACED_SHORT_AND_STAMP
RUNTIME_MUTATION_ON_FAIL     = NO
UNDEFINED_UPPERCASE_VARS     = 0
FPI6_RELEVANT_REGRESSION     = 100/100_PASS
CANONICAL_BEHAVIOR_CHANGE    = NO
READY_MUTATION               = NO
PAPER_MUTATION               = NO
CANONICAL_TELEGRAM_MUTATION  = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
OLD_DEPLOY_COMMANDS          = RETIRED
```
## FPI-6 canonical cutover V2

```text
CHANGE_ID                       = SPOT_V4_FPI6_CANONICAL_CUTOVER_V2
STATUS                          = SOURCE_VALIDATED_AWAITING_MERGE_SHA
SUPERSEDES                      = FPI6_CUTOVER_V1_AND_BOOTSTRAP_FIX_V1
ROOT_REQUIRED                   = YES
EXACT_SHA_REQUIRED              = YES
CURRENT_MAIN_PIN                = YES
DIRTY_WORKTREE_ALLOWED          = NO
DIRTY_INDEX_ALLOWED             = NO
SAFE_DIRECTORY_SCOPE            = PROCESS_LOCAL_EXACT_REPO
GLOBAL_GIT_CONFIG_MUTATION      = NO
SCRIPT_BLOB_PROVENANCE          = REQUIRED
STAGE_SOURCE                    = GIT_ARCHIVE_EXACT_SHA_SPOT_V4_WEB
STAGE_FULL_TREE_PARITY          = REQUIRED
RELEASE_FULL_TREE_PARITY        = REQUIRED
RUNTIME_FULL_TREE_PARITY        = REQUIRED
ATOMIC_SYMLINK_CUTOVER          = YES
ROLLBACK_PREBUILT               = YES
DEPLOYMENT_RECEIPT              = YES
WEB_RESTART_ONLY                = YES
DEEP_FPI_INITIAL_LOAD           = NO
BROWSER_BINANCE_CONNECTIONS     = 0
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FPI6_CANONICAL_DEPLOY_TESTS     = 99/99_PASS
OLD_FPI6_DEPLOY_COMMANDS        = RETIRED
```
## FPI-6 cutover bootstrap repair

~~~text
CHANGE_ID                  = SPOT_V4_FPI6_CUTOVER_BOOTSTRAP_FIX_V1
FAILURE                    = GIT_REPO_ROOT_RESOLVED_FROM_OPERATOR_CWD
RUNTIME_MUTATION_ON_FAIL   = NO
FIX                        = RESOLVE_REPO_FROM_SCRIPT_DIR
PREFLIGHT_MODE             = FPI6_PREFLIGHT_ONLY=1
FPI6_UI_BEHAVIOR_CHANGE    = NO
READY_MUTATION             = NO
PAPER_MUTATION             = NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
~~~

## Focused Position Intelligence V1 — FPI-6 Root Web UI

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI6
STATUS                          = SOURCE_COMPLETE_PREDEPLOY_VALIDATED
BASE_MAIN                       = f6109bd8a94c9f58e36889a6a751396ec2cd916b
ROOT_ORDER                      = LIVE_ALERT__FOCUSED_POSITIONS__FOUR_PRIORITY
FOCUSED_LIST_API                = GET_/api/v2/focused-positions
FOCUSED_ADD_API                 = POST_/api/v2/focused-positions
ADD_MODAL                       = WATCH_ONLY|ACTIVE_MANUAL_POSITION
FOCUSED_REFRESH                 = 30_SECONDS
DEEP_EVIDENCE_INITIAL_LOAD      = NO
BROWSER_BINANCE_CONNECTIONS     = 0
OPEN_PAPER_DATASET_MERGE        = NO
FPI6_TARGETED_TESTS             = 10/10_PASS
SELECTED_EXPANDED_REGRESSION    = 103_PASS_1_PREEXISTING_STALE_SCHEMA_ASSERTION_DESELECTED
ISOLATED_HTTP                   = PASS
CUTOVER_SCRIPT                  = deploy/fpi6_root_web_ui/cutover.sh
RUNTIME_DEPLOYMENT              = PENDING_ROOT_CUTOVER
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-7_FOCUSED_DETAIL_MODAL
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI6_ROOT_WEB_UI_20261005.md

## Focused Position Intelligence V1 — FPI-5 Historical / Fixture Replay

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI5
STATUS                          = PASS_REPLAY_SHADOW_UNPROMOTED
CHANGE_TYPE                     = RESEARCH_REPLAY_AND_SHADOW_GUARD_REPAIR
BASE_MAIN                       = 2d3844b887301ddd470ddebe01da85b397dac2f9
FIXTURE_TOTAL                   = 10
POSITIVE                        = 5
NEGATIVE_CONTROLS               = 5
REPLAY_PASS                     = 10/10
PREMATURE_EXIT_FAILURES         = 0
CLEAR_FAILURE_PROGRESS          = EXIT_WARNING_TO_INVALID_PASS
LSK_STYLE_MICRO_15M_PROTECTION  = PASS
LSK_STYLE_HTF_FAILURE_EXIT      = PASS
OUTCOME_LABEL_ENGINE_INPUT      = NO
STALE_OPTIONAL_EVIDENCE_GUARD   = FIXED
EXPANDED_RELEVANT_REGRESSION    = 83/83_PASS_2_KNOWN_STALE_ASSET_PINS_DESELECTED
PROMOTION_VERDICT               = HOLD_SHADOW_FOR_FORWARD_EVIDENCE
AUTOMATIC_PROMOTION             = NO
CANONICAL_BEHAVIOR_CHANGE       = NO
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
RUNTIME_DEPLOYMENT              = NO
WEB_API_ROUTE_WIRING            = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-6_ROOT_WEB_UI
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI5_FIXTURE_REPLAY_20261005.md

## Focused Position Intelligence V1 — FPI-4 State Engine SHADOW

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI4
STATUS                          = IMPLEMENTED_SHADOW_PREDEPLOY_VALIDATED
CHANGE_TYPE                     = ADDITIVE_NONCANONICAL_SHADOW_STATE_CAPABILITY
BASE_MAIN                       = 90f52ac70e5f093a631602aa0fa6177ed21f7460
MODEL                           = SPOT_V4_FOCUSED_POSITION_STATE_SHADOW_V1
SCHEMA_VERSION                  = 1.0.0
SHADOW_ONLY                     = YES
AUTOMATIC_PROMOTION             = NO
USER_VISIBLE_ACTION             = NONE
RECOMMENDATION                  = NONE
STATE_VOCABULARY                = FROZEN_FPI4_SET
SINGLE_WICK_AUTO_EXIT           = NO
EXTERNAL_ONLY_EXTEND            = NO
EXTERNAL_ONLY_EXIT              = NO
SECOND_IGNITION_CONFLUENCE      = STRUCTURE_FLOW_RS_INTERNAL_SONAR
MAJOR_MOVER_5M_WEAKNESS_EXIT    = NO
NUMERIC_THRESHOLDS              = RESEARCH_ONLY
FPI1_FPI2_FPI3_FPI4_TESTS       = 62/62_PASS
EXPANDED_RELEVANT_REGRESSION    = 74/74_PASS_2_KNOWN_STALE_ASSET_PINS_DESELECTED
LIVE_SOURCE_DRYRUN              = PASS_HOLD_HEALTHY_SHADOW
CANONICAL_BEHAVIOR_CHANGE       = NO
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
RUNTIME_DEPLOYMENT              = NO
WEB_API_ROUTE_WIRING            = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-5_HISTORICAL_FIXTURE_REPLAY
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI4_STATE_ENGINE_SHADOW_20261005.md

## Focused Position Intelligence V1 — FPI-3 Position Truth + MFE/MAE

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI3
STATUS                          = IMPLEMENTED_PREDEPLOY_VALIDATED
CHANGE_TYPE                     = ADDITIVE_NONCANONICAL_POSITION_TRUTH_CAPABILITY
BASE_MAIN                       = 9135dcde1fb0803aea087936e6b1931ee324a383
MODEL                           = SPOT_V4_FOCUSED_POSITION_TRUTH_V1
SCHEMA_VERSION                  = 1.0.0
ENTRY_BASIS                     = ACTUAL_MANUAL_ENTRY
CANONICAL_ENTRY_REPLACEMENT     = FORBIDDEN
CURRENT_RETURN                  = IMPLEMENTED
MFE                             = IMPLEMENTED
MAE                             = IMPLEMENTED
PEAK_TROUGH                     = IMPLEMENTED
PROFIT_GIVEBACK                 = IMPLEMENTED
BARS_SINCE_ENTRY                = IMPLEMENTED_5M_15M_1H
POSITION_AGE                    = IMPLEMENTED
OPTIONAL_UNREALIZED_QUOTE_PNL   = IMPLEMENTED
PRE_ENTRY_CANDLE_EXCLUSION      = PASS
EXTREMA_COVERAGE_DISCLOSURE     = PASS
FALSE_PEAK_TIMESTAMP            = FORBIDDEN
FPI1_FPI2_FPI3_REGRESSION       = 59/59_PASS_2_KNOWN_STALE_ASSET_PINS_DESELECTED
LIVE_SOURCE_DRYRUN              = PASS_CHIPUSDT_FULL_FROM_ENTRY_5M
RECOMMENDATION                  = NONE
STATE_ENGINE                    = NOT_APPLIED
CANONICAL_BEHAVIOR_CHANGE       = NO
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
RUNTIME_DEPLOYMENT              = NO
WEB_API_ROUTE_WIRING            = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-4_STATE_ENGINE_SHADOW
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI3_POSITION_TRUTH_20261005.md

## Focused Position Intelligence V1 — FPI-2 Evidence Adapter

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI2
STATUS                          = IMPLEMENTED_PREDEPLOY_VALIDATED
CHANGE_TYPE                     = ADDITIVE_NONCANONICAL_EVIDENCE_CAPABILITY
BASE_MAIN                       = 45c9623bf0b97e9f065d95cff462df5a6d91844c
MODEL                           = SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1
SCHEMA_VERSION                  = 1.0.0
DEMAND_MODEL                    = SPOT_V4_FOCUSED_POSITION_DEMAND_V1
FUEL_MODEL                      = SPOT_V4_FOCUSED_POSITION_FUEL_HISTORY_V1
SOURCE_PROVENANCE               = EXPLICIT
SOURCE_FRESHNESS                = EXPLICIT
MISSING_SOURCE                  = UNAVAILABLE
SYNTHETIC_EVIDENCE              = NO
DUPLICATE_DERIVATIVES_COLLECTOR = NO
CANDLES                         = 5M_15M_1H_EXISTING_BACKEND_CACHE
CANDLE_LIMIT                    = 180_EACH
FOCUSED_DEMAND                  = REGISTRY_DRIVEN_CURRENT_MONITORED
MI_PRODUCTION_PROVIDER          = INACTIVE_DISABLED
MI_PRODUCTION_CONSUMER_WIRING   = NOT_ACTIVE
BF_USAGE                        = REPLAY_REFERENCE_ONLY
FPI1_FPI2_TESTS                 = 34/34_PASS
EXPANDED_RELEVANT_REGRESSION    = 45/45_PASS_2_KNOWN_STALE_ASSET_PINS_DESELECTED
LIVE_SOURCE_DRYRUN              = PASS_FAILSAFE_DATA_STALE_WITHOUT_FRESH_MARKET_STREAM
RECOMMENDATION                  = NONE
STATE_ENGINE                    = NOT_APPLIED
CANONICAL_BEHAVIOR_CHANGE       = NO
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
RUNTIME_DEPLOYMENT              = NO
WEB_API_ROUTE_WIRING            = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-3_POSITION_TRUTH_MFE_MAE
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI2_EVIDENCE_ADAPTER_20261005.md

## Account Performance UI Reporting V2

RELEASE                    = ACCOUNT_PERFORMANCE_UI_REPORTING_V2
DEPLOY_SHA                 = b118cdb58db8d25118c3f04fdef066aa6c58c090
STATUS                     = PRODUCTION_PASS
CHANGE_TYPE                = PRESENTATION_ONLY
DATA_SOURCE                 = LOCAL_ACCOUNT_PERFORMANCE_V2_READ_MODEL
BINANCE_HISTORY_QUERY       = NONE
DAILY_REPORT                = YES
WEEKLY_REPORT               = YES
MONTHLY_CALENDAR            = YES
CUMULATIVE_REALIZED_PNL     = YES
PORTFOLIO_CASH_VS_HELD      = YES
DECISION_AUTHORITY          = NONE
EXECUTION_EFFECT            = NONE
BS_READY_PAPER_TELEGRAM_BE  = NO_CHANGE
LIVE_ORDER_CHANGE           = NO
PRODUCTION_PRESENTATION      = account-ui-reporting-v2-b118cdb58db8d25118c3f04fdef066aa6c58c090
ACCOUNT_API_POSTDEPLOY        = V2_FRESH
RECONCILIATION_POSTDEPLOY     = PASS
FULL_REPLAY_EXECUTED          = NO

Detailed contract: docs/ACCOUNT_PERFORMANCE_UI_REPORTING_V2.md.

## Focused Position Intelligence V1 — FPI-1 Registry

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI1
STATUS                          = IMPLEMENTED_PREDEPLOY_VALIDATED
CHANGE_TYPE                     = ADDITIVE_NONCANONICAL_PERSISTENCE_CAPABILITY
PARENT_FPI0_MAIN                = f5788fa29e5fdaf84e47fbc1c9396d87ae248494
MODEL                           = SPOT_V4_FOCUSED_POSITION_REGISTRY_V1
SCHEMA_VERSION                  = 1.0.0
POSITION_TYPES                  = WATCH_ONLY|ACTIVE_MANUAL_POSITION
MAX_ACTIVE_FOCUSED_POSITIONS    = 12
ONE_ACTIVE_SYMBOL               = ENFORCED
ATOMIC_FILE_PERSISTENCE         = PASS
PROCESS_LOCK                    = PASS
RESTART_PERSISTENCE             = PASS
HISTORY_PRESERVATION            = PASS
FOCUSED_TESTS                   = 18/18_PASS
CONCURRENCY_SMOKE               = PASS_1_ACCEPTED_5_DUPLICATE_REJECTED
RELEVANT_REGRESSION             = 31/31_PASS_3_KNOWN_STALE_ASSET_PINS_DESELECTED
CANONICAL_BEHAVIOR_CHANGE       = NO
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
RUNTIME_DEPLOYMENT              = NO
WEB_ROUTE_WIRING                = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEXT                            = FPI-2_EVIDENCE_ADAPTER
~~~

Detailed record: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI1_REGISTRY_20261005.md

## Focused Position Intelligence V1 — FPI-0 Contract Freeze

~~~text
CHANGE_ID                       = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI0
STATUS                          = CONTRACT_FROZEN_IMPLEMENTATION_PENDING
CHANGE_TYPE                     = DESIGN_FREEZE_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE       = NO
BASE_MAIN                       = 2e7d99d8a72a19d8ca4a821c3bab07e7209d0cb5
PRODUCTION_PRESENTATION_SHA     = bd30faee84ba416bd2ebf9e648923591f23f6477
MI_MAIN                         = dd4532be74e50ff3e64504c22939be1f114259e4
MI_LIVE_PROVIDER                = INACTIVE_DISABLED
BF_MAIN                         = d1fae6e7c4d0fb79385213bf63c817a9b28f9222
DECISION_AUTHORITY              = NONE_CANONICAL
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
CANONICAL_TELEGRAM_MUTATION     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
RUNTIME_CHANGE                  = NO
NEXT                            = FPI-1_FOCUSED_POSITION_REGISTRY
~~~

Detailed freeze: docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI0_CONTRACT_FREEZE_20261005.md

## Account Performance V2 P7 Pre-Cutover

```text
RELEASE                         = SPOT_V4_ACCOUNT_PERFORMANCE_V2_P7
STATUS                          = PRODUCTION_ACTIVE_P7_PASS
CHANGE_TYPE                     = ACCOUNT_INTELLIGENCE_INCREMENTAL_LEDGER_PRODUCTION_CUTOVER
CANONICAL_BEHAVIOR_CHANGE       = NO_TRADING_DECISION_CHANGE
SOURCE_SHA                      = bd30faee84ba416bd2ebf9e648923591f23f6477
LATEST_MAIN_REALIGNED           = 9184770c8c879beb7ff881bff2d565ec86fa8ce0
MERGE_SHA                       = 6aea0d85beb0936d916e0da5a3dc07fd583966ed
ACCOUNT_P1_P7_REGRESSION        = 113/113_PASS
UPSTREAM_UI_REGRESSION          = 25/25_PASS
OPENING_BASIS_GUARD             = PASS
KNOWN_OPENING_BASIS_BLOCKS      = 1
UNEXPECTED_ACCOUNTING_BLOCKS    = 0
NIGHTLY_RECONCILIATION          = PASS
FULL_REPLAY_REQUIRED            = FALSE
FULL_REPLAY_EXECUTED            = FALSE
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_RUNTIME_PYTHONPATH       = PASS_CLEAN_ENV
SCHEDULER_SHARED_STATE_LOCK      = PASS
CUTOVER_TRANSACTION_ORDERING     = PREFLIGHT_BEFORE_WEB_SWITCH
WEB_V2_GATE                     = ON_PRODUCTION
PRODUCTION_TIMER                = ENABLED_ACTIVE
SERVICE_ONLY_RETRY              = PASS_RC0
ROOT_CUTOVER                    = PASS
ROLLBACK_VERIFICATION           = PASS
NATURAL_CYCLE                   = PASS
FINAL_RECUTOVER                  = PASS
FULL_REPLAY_EXECUTED             = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed plan: `docs/P6_ACCOUNT_PERFORMANCE_V2_INCREMENTAL_DAILY_LEDGER_PLAN.md`.

## P1.5 Sonar→BS Conversion Attribution V1

```text
RELEASE                         = SPOT_V4_P1_5_SONAR_BS_CONVERSION_ATTRIBUTION_V1
STATUS                          = RUNTIME_ACTIVE_WAIT_FORWARD_SAMPLE
MODEL                           = SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1
SCHEMA_VERSION                  = 1.0.0
CHANGE_TYPE                     = RESEARCH_ATTRIBUTION_SIDECAR
BASE_SHA                        = 79a61731cdad77d8b49acc41007e12970254d47d

REGISTRATION                    = FORWARD_ONLY_POST_P1_5_WATERMARK
COHORT_MAX                      = 60
REVIEW_MIN_RESOLVED_6H          = 30
IDENTITY                        = EARLY_EVIDENCE_EPISODE_PLUS_EXACT_OPPORTUNITY_GENERATION
SYMBOL_ONLY_JOIN                = NO
HISTORICAL_BACKFILL             = NO
MARKET_REQUEST                  = NO
OUTCOME_SOURCE                  = EXISTING_SEB_FORWARD_VALIDATION
NEW_TIMER                       = NO
EXISTING_SCHEDULER_HOOK         = EXTERNAL_INTELLIGENCE_SIDECAR_CHAIN
AUTOMATIC_PROMOTION             = NO

FOCUSED_TESTS                   = 14/14 PASS
EXPANDED_ZERO_ARG_REGRESSION    = 42/42 PASS
EXTERNAL_FIXTURE_TESTS          = 2/2 PASS
PYTHON_COMPILE                  = PASS
ISOLATED_LIVE_SOURCE_RUNTIME_MS = 921.480
ISOLATED_FIRST_COHORT_COUNT     = 0
ISOLATED_HISTORICAL_BACKFILL    = 0

DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

IMPLEMENTATION_PR               = 639
DEPLOY_SHA                      = 7006b2904e8ebe82b973f6b664f94ef5d1d66ceb
RUNTIME_PARITY                  = 3/3 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
ACTIVATION_WATERMARK             = 2026-10-02T10:44:55.234722Z
CURRENT_COHORT_COUNT             = 0
CURRENT_RESOLVED_6H              = 0
CURRENT_VERDICT                  = WAIT_FORWARD_SAMPLE
FIRST_ELIGIBLE_REGISTRATION      = PENDING
EVIDENCE_REGISTRY_POST_CUTOVER   = 14_FRESH_0_STALE_0_BROKEN
A2_POST_CUTOVER                  = FRESH_1328_ROWS
```

Detailed release: `docs/releases/SPOT_V4_P1_5_SONAR_BS_CONVERSION_ATTRIBUTION_V1.md`.
## FAST Strength Bounded Ingress Hardening V1

```text
RELEASE                         = SPOT_V4_FAST_STRENGTH_BOUNDED_INGRESS_V1
STATUS                          = IMPLEMENTED_PENDING_MERGE_AND_PAPER_CUTOVER
CHANGE_TYPE                     = FAST_DISCOVERY_LOAD_AND_PRECISION_HARDENING
BASE_SHA                        = 4f5e9c4ca7b029ab54421eb6ce45e987afc8fc1a
INGRESS_MODEL                   = SPOT_V4_FAST_STRENGTH_INGRESS_V1
MAJOR_MOVER_PATH                = MAJOR_MOVER_PRECURSOR
MARKET_MOVER_PATH               = TOP10_PLUS_CURRENT_STRENGTH_CONFIRMATION
MICRO_SONAR_PATH                = MICRO_EARLY_ARMED_PLUS_SONAR_CURRENT_STRENGTH
PLAIN_SONAR_ONLY_INGRESS        = NO
PLAIN_MICRO_ONLY_INGRESS        = NO
PLAIN_TOP_GAINER_ONLY_INGRESS   = NO
HARD_QUOTA                      = NO
SONAR_FAST_MAX_SYMBOLS          = 6
SONAR_FAST_HOT_SLOTS            = 4
SONAR_FAST_FAIRNESS_SLOTS       = 2
NATURAL_CYCLE1_ACTIVE           = 30
NATURAL_CYCLE2_ACTIVE_PRE_HARDEN= 65
NATURAL_CYCLE2_OPENED           = 52
NATURAL_CYCLE2_CLOSED           = 17
TEMP_SMOKE_ACTIVE_POST_HARDEN   = 11
TARGETED_FAST_SONAR_TESTS       = 47/47_PASS
MEDIUM_CHANGE                   = NO
SWING_CHANGE                    = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
IMPLEMENTATION_PR               = PENDING
DEPLOY_SHA                      = PENDING
RUNTIME_PARITY                  = PENDING
NATURAL_PAPER_CYCLE             = PENDING
```

## FAST Strength Ingress + Resistance Authority V1

```text
RELEASE                         = SPOT_V4_FAST_STRENGTH_INGRESS_RESISTANCE_V1
STATUS                          = IMPLEMENTED_PENDING_MERGE_AND_PAPER_CUTOVER
CHANGE_TYPE                     = FAST_DISCOVERY_REARM_AND_QUALIFICATION
BASE_SHA                        = aa7dff9997ca29635f0318ea757b8f3f79643405
FAST_INGRESS_MODEL              = SPOT_V4_FAST_STRENGTH_INGRESS_V1
FAST_INGRESS_SCHEMA             = 1.0.0
UNIFIED_OPPORTUNITY_BEFORE      = 1.3.0
UNIFIED_OPPORTUNITY_AFTER       = 1.4.0
SONAR_FRESHNESS_MAX_SEC         = 600
MICRO_FRESHNESS_MAX_SEC         = 180
FRESH_ROTATION_MAX_SEC          = 1800
SONAR_FAST_MAX_SYMBOLS          = 6
SONAR_FAST_HOT_SLOTS            = 4
SONAR_FAST_FAIRNESS_SLOTS       = 2
FRESH_RESISTANCE_ACCEPTANCE     = CONDITIONAL
MATURE_RESISTANCE_HARD_BLOCK    = YES
ANTI_CHASE_REMOVED              = NO
DIRECT_READY_BYPASS             = NO
MEDIUM_CHANGE                   = NO
SWING_CHANGE                    = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
AFFECTED_PYTEST                 = 104/104_PASS
PHASE9C_CONSUMER_HARNESS        = 4/4_PASS
PHASE9C_DISCOVERY_HARNESS       = 6/6_PASS
CANONICAL_SIGNAL_DEV_HARNESS    = 18/18_PASS
LIVE_SMOKE_FAST_ACTIVE          = 23
LIVE_SMOKE_MARS_INGRESS         = YES
LIVE_SMOKE_MARS_SONAR_HOT_RANK  = 1
MARS_FAST_EPISODE_STABILITY      = PASS
MARS_UO_ID_STABILITY             = PASS
SECOND_CYCLE_NEW_UO_EPISODES     = 0
IMPLEMENTATION_PR               = PENDING
DEPLOY_SHA                      = PENDING
RUNTIME_PARITY                  = PENDING
NATURAL_PAPER_CYCLE             = PENDING
```

Detailed release: `docs/releases/SPOT_V4_FAST_STRENGTH_INGRESS_RESISTANCE_AUTHORITY_V1.md`.

## Web UI Health Semantics V1

```text
RELEASE                       = SPOT_V4_WEB_UI_HEALTH_SEMANTICS_V1
STATUS                        = IMPLEMENTED_PENDING_CUTOVER
CHANGE_TYPE                   = PRESENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE     = NO
OLD_DEGRADED_CONDITION        = lifecycle_error_count OR rejected_count
NEW_DEGRADED_CONDITION        = lifecycle_error_count > 0
BLOCKED_ROWS_EXPOSED          = YES
PAPER_STATUS_EXPOSED          = YES
CURRENT_BLOCKED_ROWS          = 21
CURRENT_LIFECYCLE_ERRORS      = 0
CURRENT_PROJECTED_UI_STATUS   = FRESH
READY_CHANGE                  = NO
PAPER_BEHAVIOR_CHANGE         = NO
TELEGRAM_CHANGE               = NO
BE_CHANGE                     = NO
LIVE_ORDER_CHANGE             = NO
```

Detailed release: `docs/releases/SPOT_V4_WEB_UI_HEALTH_SEMANTICS_V1.md`.

## Full Pair Copy + RLUSD Stablecoin Exclusion V1

```text
RELEASE                       = SPOT_V4_FULL_PAIR_COPY_RLUSD_STABLECOIN_EXCLUSION_V1
STATUS                        = IMPLEMENTED_PENDING_DEPLOY
CHANGE_TYPE                   = CANONICAL_UNIVERSE_FIX_PLUS_PRESENTATION
CANONICAL_BEHAVIOR_CHANGE     = YES_RLUSD_ELIGIBILITY_ONLY
COPY_SYMBOL_FORMAT_BEFORE     = BASE_WITHOUT_USDT
COPY_SYMBOL_FORMAT_AFTER      = FULL_BINANCE_PAIR
COPY_EXAMPLE                  = UUSDT
RLUSD_IN_STABLECOINS          = YES
RLUSDUSDT_EXCLUDED            = YES
RLUSDXUSDT_FALSE_POSITIVE     = NO
EXCLUSION_METHOD              = EXACT_BASE_MEMBERSHIP
WEB_JS_CACHE_BEFORE           = 10a20
WEB_JS_CACHE_AFTER            = 10a21
STRATEGY_SCORE_CHANGE         = NO
ENTRY_RULE_CHANGE             = NO
PAPER_CHANGE                  = NO
BE_CHANGE                     = NO
LIVE_ORDER_AUTHORITY_CHANGE   = NO
```

Detailed release: `docs/releases/SPOT_V4_FULL_PAIR_COPY_RLUSD_STABLECOIN_EXCLUSION_V1.md`.

## Top Gainers Copy Controls V1

```text
RELEASE                     = SPOT_V4_TOP_GAINERS_COPY_CONTROLS_V1
STATUS                      = IMPLEMENTED_PENDING_CUTOVER
CHANGE_TYPE                 = PRESENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE   = NO
COPY_ALL_TOP_GAINERS        = YES
COPY_INDIVIDUAL_TOP_GAINER  = YES
COPY_CONTROL_STYLE          = ICON_ONLY
COPY_VALUE                  = BASE_COIN_NAME_WITHOUT_USDT
COPY_ALL_SEPARATOR          = NEWLINE
MAX_COPY_ALL_ROWS           = 10
WINDOW_AWARE                = YES
TOP_LOSERS_CHANGE           = NO
WEB_CACHE_BEFORE            = 10a19
WEB_CACHE_AFTER             = 10a20
READY_CHANGE                = NO
PAPER_CHANGE                = NO
TELEGRAM_CHANGE             = NO
BE_CHANGE                   = NO
LIVE_ORDER_CHANGE           = NO
```

Detailed release: `docs/releases/SPOT_V4_TOP_GAINERS_COPY_CONTROLS_V1.md`.

## Market Mover Resilience Coverage Fallback V1

```text
RELEASE                         = SPOT_V4_MARKET_MOVER_RESILIENCE_COVERAGE_FALLBACK_V1
STATUS                          = IMPLEMENTED_PENDING_CUTOVER
CHANGE_TYPE                     = RESEARCH_TELEMETRY_AND_PRESENTATION_COVERAGE
CANONICAL_BEHAVIOR_CHANGE       = NO
FALLBACK_MODEL                  = SPOT_V4_MARKET_MOVER_RESILIENCE_CONTEXT_V1
FALLBACK_SCHEMA                 = 1.0.0
PRIMARY_OWNER_PREFERRED         = YES
MARKET_MOVER_TOP_PER_WINDOW     = 10
WINDOWS                         = 1H_4H_24H
NETWORK_REQUESTS_ADDED          = ZERO
MAX_MARKET_MOVER_AGE_MIN        = 15
RESILIENCE_CLASSIFIER           = SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2
MEMORY_MODEL                    = SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1
MARSCOIN_CONTROLLED_CLASS       = COUNTER_MARKET_LEADER
MARSCOIN_CONTROLLED_SCORE       = 100
NIULAI_CONTROLLED_CLASS         = COUNTER_MARKET_LEADER
NIULAI_CONTROLLED_SCORE         = 100
AUDIO_PRIMARY_CONTEXT_PREFERRED = YES
TARGETED_TESTS                  = 23/23_PASS
READY_CHANGE                    = NO
PAPER_CHANGE                    = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_MARKET_MOVER_RESILIENCE_COVERAGE_FALLBACK_V1.md`.

## Rotation Candidates PRE-SIGNAL Scope + Badge Fit V1

```text
RELEASE                    = SPOT_V4_RC_PRESIGNAL_SCOPE_BADGE_FIT_V1
STATUS                     = IMPLEMENTED_PENDING_ROOT_CUTOVER
CHANGE_TYPE                = PRESENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE  = NO
RC_SCOPE                    = PRE_SIGNAL_ONLY
PROMOTED_READY_VISIBLE_RC   = NO
SIGNALED_VISIBLE_RC         = NO
RC_BADGE_FONT               = 6.75px
MOVER_BADGE_FONT            = 6.75px
WEB_CACHE_BEFORE            = 10a18
WEB_CACHE_AFTER             = 10a19
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
```

## FAST Strength-First Production-PAPER Admission V1

~~~text
RELEASE                         = SPOT_V4_FAST_STRENGTH_FIRST_PAPER_V1
STATUS                          = IMPLEMENTED_PENDING_MERGE_AND_CUTOVER
CHANGE_TYPE                     = FAST_PAPER_ADMISSION_AUTHORITY
CANONICAL_BEHAVIOR_CHANGE       = YES
BASE_SHA                        = 1ace396a7cf3b5658fdcfc22f640e22d7e3dae66
FAST_GATE_MODEL                 = SPOT_V4_FAST_STRENGTH_FIRST_ADMISSION_V1
FAST_GATE_SCHEMA                = 1.0.0
SONAR_DECISION_MODEL            = SPOT_V4_SONAR_ENTRY_DECISION_V1
MODE                            = PAPER_ENFORCE
REQUIRE_SONAR_ACTIONABLE        = YES
DECISION_MAX_AGE_SECONDS        = 120
FAIL_CLOSED_ON_MISSING          = YES
NORMAL_STRENGTH_PATH            = FRESH+MICRO_EARLY_ARMED
MAJOR_MOVER_PATH                = ELIGIBLE_PRECURSOR_PROVENANCE
IMMEDIATE_FLOW_REQUIRED         = YES
RS_STRONG_REQUIRED              = YES
HARD_DAILY_QUOTA                = NO
MEDIUM_CHANGE                   = NO
SWING_CHANGE                    = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
TARGETED_FAST_SONAR_TESTS       = 28/28_PASS
CANONICAL_SIGNAL_DEV_HARNESS    = 18/18_PASS
PHASE9C_CONSUMER_HARNESS        = 4/4_PASS
FORWARD_REPLAY_RAW_ACTIONABLE   = 45
FORWARD_REPLAY_STRENGTH_FIRST   = 6
FORWARD_REPLAY_PLUS4_RAW        = 2/45
FORWARD_REPLAY_PLUS4_STRENGTH   = 2/6
FORWARD_REPLAY_WINNER_RECALL    = 100PCT
FORWARD_REPLAY_MFE180_MED_RAW   = 0.6116PCT
FORWARD_REPLAY_MFE180_MED_NEW   = 2.3449PCT
IMPLEMENTATION_PR               = PENDING
DEPLOY_SHA                      = PENDING
RUNTIME_PARITY                  = PENDING
NATURAL_PAPER_CYCLE             = PENDING
~~~

Detailed implementation/replay: docs/SPOT_V4_FAST_STRENGTH_FIRST_PROD_PAPER_CUTOVER_V1.md.

## Market Mover Resilience Badge Fit Cutover Helper V1

```text
RELEASE                    = SPOT_V4_MARKET_MOVER_RESILIENCE_BADGE_FIT_CUTOVER_HELPER_V1
STATUS                     = IMPLEMENTED_PENDING_ROOT_CUTOVER
CHANGE_TYPE                = DEPLOYMENT_HELPER_ONLY
CANONICAL_BEHAVIOR_CHANGE  = NO
EXPECTED_CSS_CACHE         = 10a18
MOVER_BADGE_VISIBLE_CHECK  = YES
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
```

## Market Mover BTC Resilience Badge Fit V1\n\n```text\nRELEASE                    = SPOT_V4_MARKET_MOVER_RESILIENCE_BADGE_FIT_V1\nSTATUS                     = IMPLEMENTED_PENDING_CUTOVER\nCHANGE_TYPE                = PRESENTATION_ONLY\nCANONICAL_BEHAVIOR_CHANGE  = NO\nWEB_CACHE_BEFORE           = 10a17\nWEB_CACHE_AFTER            = 10a18\nCOIN_COLUMN_BEFORE         = 22%\nCOIN_COLUMN_AFTER          = 30%\nSTATE_COLUMN_BEFORE        = 28%\nSTATE_COLUMN_AFTER         = 20%\nMOVER_BADGE_FONT_BEFORE    = 9px\nMOVER_BADGE_FONT_AFTER     = 6.75px\nREADY_CHANGE               = NO\nPAPER_CHANGE               = NO\nTELEGRAM_CHANGE            = NO\nBE_CHANGE                  = NO\nLIVE_ORDER_CHANGE          = NO\n```\n\nDetailed release: `docs/releases/SPOT_V4_MARKET_MOVER_RESILIENCE_BADGE_FIT_V1.md`.\n\n## BTC Resilience Persistence / Hysteresis V1

```text
RELEASE                         = SPOT_V4_BTC_RESILIENCE_PERSISTENCE_V1
STATUS                          = IMPLEMENTED_PENDING_PRODUCTION_CUTOVER
CHANGE_TYPE                     = RESEARCH_TELEMETRY_AND_PRESENTATION_FIX
CANONICAL_BEHAVIOR_CHANGE       = NO
BASE_SHA                        = 9a83db6455508f87213bbcadac73e4964080512f
UNIFIED_MARKET_CONTEXT_BEFORE   = 1.3.0
UNIFIED_MARKET_CONTEXT_AFTER    = 1.4.0
RESILIENCE_MEMORY_MODEL         = SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1
RESILIENCE_MEMORY_SCHEMA        = 1.0.0
TTL_EARLY_5M_ONLY_MIN           = 20
TTL_TACTICAL_5M_15M_MIN         = 45
TTL_PARTIAL_PRESSURE_MIN        = 30
TTL_CONFIRMED_WITH_1H_MIN       = 120
NEW_FAILED_PRESSURE_INVALIDATES = YES
SYMBOL_SCOPED_MEMORY            = YES
TARGETED_TESTS                  = 20/20_PASS
REAL_RUNTIME_INTEGRATION        = 72/72_MEMORY_ROWS
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
WEB_CACHE_BEFORE                = 10a16
WEB_CACHE_AFTER                 = 10a17
IMPLEMENTATION_PR               = 449
DEPLOY_SHA                      = PENDING_MERGE
RUNTIME_PARITY                  = PENDING
HTTP_ACCEPTANCE                 = PENDING
DECISION_AUTHORITY              = NONE
RANKING_HINT_ONLY               = YES
HARD_GATE                       = NO
READY_CHANGE                    = NO
PAPER_CHANGE                    = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_BTC_RESILIENCE_PERSISTENCE_V1.md`.

## Lane no-reviewable false-HARD repair V1

```text
RELEASE                    = SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1
STATUS                     = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                = EXPLAINABILITY_AND_RESEARCH_CONTINUATION_REPAIR
BASE_SHA                   = 90f01f511d2cec773516ebb29f6cb54a1feee2a5
FINAL_QUAL_SCHEMA_BEFORE   = 1.2.0
FINAL_QUAL_SCHEMA_AFTER    = 1.2.1
BLOCKER_SCHEMA_BEFORE      = 1.0.0
BLOCKER_SCHEMA_AFTER       = 1.0.1
NO_REVIEWABLE_REASON       = CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE
NO_REVIEWABLE_CLASS        = RESEARCH
NO_REVIEWABLE_CONTINUATION = CONTINUE
CANONICAL_BLOCK            = YES
READY_BYPASS               = NO
TRUE_UNVERIFIED_CLASS      = HARD_FIX_REQUIRED
ACH_REPLAY                 = PASS_RESEARCH_CONTINUE_CANONICAL_BLOCK
PIXEL_REPLAY               = PASS_RESEARCH_CONTINUE_CANONICAL_BLOCK
DIRECT_ASSERTIONS          = PASS
PYTHON_COMPILE             = PASS
PYTEST_RUNTIME_AVAILABLE   = NO
IMPLEMENTATION_PR          = 310
DEPLOY_SHA                 = da43232d2aecef1c497baebbc028a132b34b6c6c
RUNTIME_PARITY             = 2/2_PASS
RUNTIME_COMPILE            = 2/2_PASS
NATURAL_UNIFIED_BS_CYCLE   = PASS
NATURAL_SERVICE_EXIT       = 0
ACH_POST_DEPLOY            = WAIT_LANE_EVIDENCE_RESEARCH_CONTINUE_CANONICAL_BLOCK
ACH_CANONICAL_READY        = NO
PIXEL_POST_DEPLOY          = FAST_CANONICAL_READY
PIXEL_LANE_INFERRED_BY_FIX = NO
CURRENT_NEW_REASON_COUNT   = 3
CURRENT_OLD_GENERIC_COUNT  = 0
RUNTIME_TAXONOMY_REPLAY    = PASS
TRUE_UNVERIFIED_CONTROL    = HARD_FIX_REQUIRED
DEPLOY_RECEIPT             = /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1.deploy.receipt.txt
LANE_INFERENCE_CHANGE      = NO
STRATEGY_CHANGE            = NO
PROFILE_CHANGE             = NO
ENTRY_CHANGE               = NO
TARGET_EXIT_CHANGE         = NO
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
NEW_TIMER                  = NO
NEW_SERVICE                = NO
```

Detailed release: `docs/releases/SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1.md`.
## Market Mover Forward Evidence V1

```text
RELEASE                         = SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION_FORWARD_COLLECTION_ACTIVE
CHANGE_TYPE                     = FORWARD_RESEARCH_OBSERVABILITY
BASE_SHA                        = 91017d5008fd7c2d74dfc9dc76dca028167141f4
MODEL                           = SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1
SCHEMA_VERSION                  = 1.0.0
NO_BACKFILL_FORWARD             = YES
CLASSIFICATION_BEFORE_OUTCOME   = YES
SYMBOL_ONLY_JOIN                = FORBIDDEN
EXACT_OPPORTUNITY_JOIN          = REQUIRED
EXACT_SIGNAL_GENERATION_JOIN    = REQUIRED
MIN_DECISIVE_SAMPLE_FOR_REVIEW  = 30

MOVER_FORWARD_TESTS             = 5/5_PASS
MOVER_EXISTING_TESTS            = 8/8_PASS
UNIFIED_OPPORTUNITY_TESTS       = 13/13_PASS
PYTHON_COMPILE                  = PASS

IMPLEMENTATION_PR               = 304
DEPLOY_SHA                      = e4822f0204eb974d051aecf2e0cb25e15bb5316e
RUNTIME_PARITY                  = 3/3_PASS
RUNTIME_COMPILE                 = 3/3_PASS
ACTIVATION_AT                   = 2026-09-24T17:35:46.539779Z
ACTIVATION_BASELINE_READY       = 232
ACTIVATION_REGISTERED_READY     = 0
ACTIVATION_OBSERVATIONS         = 0
SECOND_NATURAL_CYCLE            = PASS
FORWARD_OBSERVATIONS            = 10
EARLY_RANK_ACCEL_OBSERVATIONS   = 1
WINDOW_MIXED_OBSERVATIONS       = 10
MISSING_OPPORTUNITY_ID          = 0
OUTCOME_SELECTION_TRUE          = 0
SYMBOL_ONLY_JOIN_TRUE           = 0
MUTATION_ROWS                   = 0
REGISTERED_READY_COUNT          = 0
PAPER_SIGNAL_JOINED_COUNT       = 0
DECISIVE_COUNT                  = 0
SAMPLE_STATUS                   = WAIT_NEW_POST_ACTIVATION_CANONICAL_READY
DEPLOY_RECEIPT                  = /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1.deploy.receipt.txt

DECISION_AUTHORITY              = NONE
CHANGES_ADMISSION               = NO
CHANGES_SCORE                   = NO
RANKING_HINT_APPLIED            = NO
AUTOMATIC_PROMOTION             = NO
NEW_TIMER                       = NO
NEW_SERVICE                     = NO
READY_CHANGE                    = NO
PAPER_EXECUTION_CHANGE          = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1.md`.

## Market Mover table fit V1

```text
RELEASE                    = SPOT_V4_MARKET_MOVER_TABLE_FIT_V1
STATUS                     = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                = PRESENTATION_ONLY
BASE_SHA                   = f5e999c934716d291bbf37d466681d5ad6937a05
WEB_CACHE_BEFORE           = 10a7
WEB_CACHE_AFTER            = 10a8
DESKTOP_HORIZONTAL_SCROLL  = REMOVED_FOR_MOVER_TABLES
MOBILE_LT_620_SCROLL       = RETAINED
IMPLEMENTATION_PR          = 297
DEPLOY_SHA                 = fecb31a79a65b3108d0babe5972e0e1bdbba692e
DEPLOYED_AT                = 2026-09-24T16:56:43Z
CURRENT_RELEASE            = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/fecb31a79a65b3108d0babe5972e0e1bdbba692e
HTTP_ACCEPTANCE            = PASS
WEB_HEALTH_STATUS          = FRESH
SERVICE_STATE              = active/running
PRODUCTION_MOVER_SCHEMA    = 2.0.0
PRODUCTION_1H_AVAILABLE    = 280
PRODUCTION_4H_AVAILABLE    = 280
PRODUCTION_24H_AVAILABLE   = 280
PRODUCTION_ADMISSION       = false
PRODUCTION_SCORE           = false
DEPLOY_RECEIPT             = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_TABLE_FIT_V1-fecb31a7/deploy.receipt.txt
ROLLBACK_SCRIPT            = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_TABLE_FIT_V1-fecb31a7/rollback.sh
MARKET_DATA_CHANGE         = NO
DISCOVERY_CHANGE           = NO
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
```

## Market Mover Rotation V2 + Multi-Window UI

```text
RELEASE                         = SPOT_V4_MARKET_MOVER_ROTATION_V2
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = DISCOVERY_OBSERVABILITY_AND_PRESENTATION
CANONICAL_BEHAVIOR_CHANGE       = NO

BASE_SHA                        = f02768fd00be6d01f2bdbebaed30bb4790a96aeb
MOVER_MODEL                     = SPOT_V4_MARKET_MOVER_ROTATION_V2
MOVER_SCHEMA                    = 2.0.0
FRESH_ROTATION_SCHEMA_BEFORE    = 1.4.0
FRESH_ROTATION_SCHEMA_AFTER     = 1.5.0
DISCOVERY_CONTRACT_BEFORE       = 1.2.0
DISCOVERY_CONTRACT_AFTER        = 1.3.0
DATA_CONTRACT_BEFORE            = 2.6.1
DATA_CONTRACT_AFTER             = 2.6.2

WINDOWS                         = 1H,4H,24H
ROLLING_ENDPOINT                = GET_/api/v3/ticker
BATCH_MAX_SYMBOLS               = 100
LIVE_SMOKE_ELIGIBLE             = 281
LIVE_SMOKE_1H_COVERAGE          = 281/281
LIVE_SMOKE_4H_COVERAGE          = 281/281
LIVE_SMOKE_24H_COVERAGE         = 281/281
ROLLING_REQUESTS_PER_REFRESH    = 6
UNICODE_SYMBOL_BATCH_FIX        = PASS

SCANNER_BLOB                    = 7b576b03f6a5a739bfef6c7aa36977a024b0edef
CLIENT_BLOB                     = c6759777d92df97503c741c718d8164edb49d32c
REFRESH_BLOB                    = c8d17a6744e2154a738241c4ffc09c9584e01f71
UNIFIED_OPPORTUNITY_BLOB        = 62b0c7a1291d3c7e140c4be5a4343b6b7cbbb7ab
WEB_ADAPTER_BLOB                = 3301bff37e5384cd22fdf3e3d24dd5b4d700a3d0
WEB_JS_CACHE                    = 10a7
WEB_CSS_CACHE                   = 10a7

ROLLING_CLIENT_TESTS            = 3/3_PASS
MOVER_TESTS                     = 8/8_PASS
REFRESH_PROVENANCE_TESTS        = 6/6_PASS
UNIFIED_OPPORTUNITY_TESTS       = 13/13_PASS
WEB_MOVER_TESTS                 = 3/3_PASS
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
LIVE_BINANCE_SMOKE              = PASS

IMPLEMENTATION_PR               = 295
DEPLOY_SHA                      = 9e51c9036ce8b4a2d681c931794de1212ad3e490
RUNTIME_BLOB_PARITY             = 4/4_PASS
RUNTIME_COMPILE                 = 4/4_PASS
FORCED_REFRESH                  = PASS
PRODUCTION_ELIGIBLE             = 280
PRODUCTION_1H_COVERAGE          = 280/280
PRODUCTION_4H_COVERAGE          = 280/280
PRODUCTION_24H_COVERAGE         = 280/280
NATURAL_V2_ANNOTATIONS          = 10/10_FRESH_ROTATION
NATURAL_WINDOW_ANNOTATIONS      = 10/10_FRESH_ROTATION
WEB_HTTP_ACCEPTANCE             = PASS
WEB_HEALTH_STATUS               = FRESH
WEB_CACHE_VERSION               = 10a7
WEB_SERVICE_RESTART             = YES
BACKEND_DEPLOY_RECEIPT          = /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_ROTATION_V2.deploy.receipt.txt
WEB_DEPLOY_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_V2-9e51c903/deploy.receipt.txt
WEB_ROLLBACK                    = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_V2-9e51c903/rollback.sh

DECISION_AUTHORITY              = NONE
CHANGES_ADMISSION               = NO
CHANGES_SCORE                   = NO
NEW_TIMER                       = NO
NEW_SERVICE                     = NO
STRATEGY_CHANGE                 = NO
PROFILE_CHANGE                  = NO
ENTRY_CHANGE                    = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
PAPER_SIGNAL_CHANGE             = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_MARKET_MOVER_ROTATION_V2.md`.

## Market Mover Rotation V1

```text
RELEASE                         = SPOT_V4_MARKET_MOVER_ROTATION_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = DISCOVERY_OBSERVABILITY_OUTPUT
CANONICAL_BEHAVIOR_CHANGE       = NO

SOURCE                          = BINANCE_SPOT_PUBLIC_24H_TICKER
WINDOW                          = 24H_ROLLING
FRESH_ROTATION_SCHEMA_BEFORE    = 1.3.0
FRESH_ROTATION_SCHEMA_AFTER     = 1.4.0
DISCOVERY_CONTRACT_BEFORE       = 1.1.0
DISCOVERY_CONTRACT_AFTER        = 1.2.0
RANK_DELTA_SEMANTICS            = OLD_RANK_MINUS_NEW_RANK
BOOTSTRAP_FORWARD_ONLY          = YES

DECISION_AUTHORITY              = NONE
CHANGES_ADMISSION               = NO
CHANGES_SCORE                   = NO
NEW_TIMER                       = NO
NEW_SERVICE                     = NO
STRATEGY_CHANGE                 = NO
PROFILE_CHANGE                  = NO
ENTRY_CHANGE                    = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
PAPER_SIGNAL_CHANGE             = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO

BASE_SHA                        = a77150e75b4585f0b4d5e2d711082246cdd8b66a
IMPLEMENTATION_PR               = 291
DEPLOY_SHA                      = 4b6decd8cbf326b1e6ae2949af482997db7396b6
SCANNER_BLOB                    = 4e1e689faac2f1d54b132cdf0a4233c7370cc1d5
RUNTIME_BLOB_PARITY             = 3/3_PASS
RUNTIME_SYNTAX                  = 3/3_PASS
SERVICE_RESTART                 = NO
ROOT_REQUIRED                   = NO
FORCED_REFRESH                  = PASS
NATURAL_MOVER_ANNOTATIONS       = 10/10_FRESH_ROTATION
DEPLOY_RECEIPT                  = /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_ROTATION_V1.deploy.receipt.txt
PYTHON_COMPILE                  = PASS
MARKET_MOVER_TARGETED           = 4/4_PASS
FRESH_ROTATION_REFRESH_TARGETED = 5/5_PASS
UNIFIED_OPPORTUNITY_REGRESSION  = 13/13_PASS
LIVE_BINANCE_SMOKE              = PASS
LIVE_SMOKE_ELIGIBLE             = 282
LIVE_SMOKE_FRESH_TOP_N          = 10
```

Detailed release: `docs/SPOT_V4_MARKET_MOVER_ROTATION_V1.md`.

## Market Pressure Resilience V2

```text
RELEASE                         = SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = MARKET_CONTEXT_RESEARCH_SEMANTICS
CANONICAL_BEHAVIOR_CHANGE       = NO

PRIMARY_TIMEFRAME               = 5M
CONFIRMATION_TIMEFRAMES         = 15M,1H
BTC_USDTD_ROLE                  = MARKET_PRESSURE_CONTEXT
HARD_GATE                       = NO
RANKING_HINT_ONLY               = YES
USED_FOR_DECISION               = NO
DECISION_AUTHORITY              = NONE

RESILIENCE_CLASSES              = COUNTER_MARKET_LEADER,DEFENSIVE_OUTPERFORMER,RELATIVE_OUTPERFORMER,MARKET_FOLLOWER,UNDERPERFORMER,NOT_TESTED_RISK_OFF
V1_FORWARD_SIGNALS_FROZEN       = 74
V1_CAUSAL_ELIGIBLE_FROZEN       = 73
V1_TERMINAL_FROZEN              = 28
V1_AUTOMATIC_PROMOTION          = NO
V1_PROMOTION_DECISION           = NONE
V2_HISTORICAL_BACKFILL          = NO
DEPLOY_SHA                      = d81a64eee157dcd1bdfe203e8022ac76651cbd5d
RUNTIME_BLOB_PARITY             = 4/4_PASS
PYTHON_COMPILE                  = PASS
SERVICE_RESTART                 = NO
MANUAL_UNIFIED_BS_CYCLE         = NO
NATURAL_CYCLE_RESULT            = PASS
NATURAL_CONTEXT_COMPLETE        = 69/69
NATURAL_5M_RS_PRESENT           = 69/69
NATURAL_MPR_PRESENT             = 69/69
NATURAL_HARD_GATE_FALSE         = 69/69
V2_ACTIVATION_AT                = 2026-09-24T07:28:55.473396Z
V2_BASELINE_SIGNAL_IDS          = 177
V2_FORWARD_AT_ACTIVATION        = 0
READY_REGISTRY_BEFORE           = 189
READY_REGISTRY_AFTER            = 189
READY_COUNT_DRIFT               = 0
CLOSEOUT_RECEIPT_SHA256         = a2e2e75ce25d490b0e1b18b0a12723e85906fb3a0339d14966c3b6624b42764f

ADDITIONAL_BINANCE_FETCH        = NO
NEW_TIMER                       = NO
ADDITIONAL_SHADOW_WORKLOAD      = NO
STRATEGY_CHANGE                 = NO
PROFILE_CHANGE                  = NO
ENTRY_CHANGE                    = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
TARGET_CHANGE                   = NO
PAPER_SIGNAL_CHANGE             = NO
TELEGRAM_CHANGE                 = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2.md`.

## CoinGecko Demo Key Secret Environment V1

```text
RELEASE                         = SPOT_V4_COINGECKO_DEMO_KEY_SECRET_ENV_V1
STATUS                          = PASS_DEMO_KEY_PRODUCTION
CHANGE_TYPE                     = PROVIDER_CREDENTIAL_PLUMBING
CANONICAL_BEHAVIOR_CHANGE       = NO

UNIFIED_BS_ENV_FILE             = /etc/bottrade-spot/spot-v4-unified-bs.env
ENV_FILE_OPTIONAL               = YES
CURRENT_NO_KEY_BEHAVIOR         = KEYLESS_COMPAT
TARGET_KEYED_BEHAVIOR           = DEMO_KEY
SECRET_FILE_MODE                = 0600
SECRET_VALUE_LOGGING            = FORBIDDEN

USDTD_DECISION_AUTHORITY        = NONE
PROMOTION_MIN_TERMINAL          = 30
AUTOMATIC_PROMOTION             = NO
ENTRY_CHANGE                    = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
TARGET_CHANGE                   = NO
PAPER_SIGNAL_CHANGE             = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO

IMPLEMENTATION_PR                 = 270
MERGE_SHA                         = 9a4b7aeb13f66cead12b9236a649c7e8c106d777
UNIT_GIT_BLOB                     = 2121983b7193b568e3de6d0e92ad48588a78a429
INSTALLED_UNIT_BLOB               = 2121983b7193b568e3de6d0e92ad48588a78a429
RUNTIME_BLOB_PARITY               = PASS
SECRET_FILE_PRESENT               = YES
TIMER_ENABLED                     = enabled
TIMER_ACTIVE                      = active
SERVICE_RESTART                   = NO
UNIFIED_BS_CYCLE_FORCED           = NO
NATURAL_POSTDEPLOY_CYCLE          = PASS
NATURAL_CONTEXT_COMPLETE          = 70/70
NATURAL_USDTD_MODE                = DEMO_KEY
NATURAL_USDTD_GATE_APPLIED        = 0
NATURAL_1D_STATUS                 = WAIT_CONTINUITY
FORWARD_CAUSAL_ELIGIBLE           = 50
FORWARD_TERMINAL_ELIGIBLE         = 21
COINGECKO_KEY_CONFIGURED           = YES
CURRENT_CREDENTIAL_MODE            = DEMO_KEY
INSTALLER_GIT_BLOB                 = c160ed39e108c3bf25559b4b8f5a65130414a91e
INSTALLER_BLOB_PARITY              = PASS
SECRET_MODE_ENFORCED               = 0600
SECRET_OWNER_ENFORCED              = root:root
INDEPENDENT_ROOT_STAT              = NOT_AVAILABLE_SENTINELX_SUDOERS
POST_KEY_NATURAL_CYCLE             = PASS
POST_KEY_CONTEXT_COMPLETE          = 70/70
POST_KEY_GLOBAL_ERRORS             = 0
POST_KEY_SIGNAL_DEV_ADMITTED       = 0
POST_KEY_BE_MUTATION               = NO
POST_KEY_LIVE_ORDER_CHANGE         = NO
PROMOTION_STATUS                   = WAIT_SAMPLE
INSTALL_RECEIPT_SHA256             = 2e7268e6fd5869735d55013ec7e1b27aba4a555437c37e476f16f13765643ec7
```

Detailed release: `docs/releases/SPOT_V4_COINGECKO_DEMO_KEY_SECRET_ENV_V1.md`.

## Unified Lane Promotion V1

```text
RELEASE                         = SPOT_V4_UNIFIED_LANE_PROMOTION_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = CANONICAL_SECTOR_PROMOTION
CANONICAL_BEHAVIOR_CHANGE       = LANE_BECOMES_REQUIRED_CANONICAL_VALUE

LANE_AUTHORITY                  = CANONICAL_ACTIVE
LANE_VALUES                     = FAST,MEDIUM,SWING
LANE_SOURCE                     = EXACT_GENERATION_PHASE6_EVIDENCE
ARBITRATOR_POLICY               = V2_FROZEN_STATIC_PRIORITY_UNCHANGED
MISSING_LANE_POLICY             = WAIT_LANE_EVIDENCE
SYMBOL_ONLY_JOIN                = FORBIDDEN

STRATEGY_AUTHORITY              = UNPROMOTED
PROFILE_AUTHORITY               = UNPROMOTED
TP1_CHANGE                      = NO
EXIT_POLICY_CHANGE              = NO
EXISTING_READY_REWRITE          = NO

QUALIFICATION_SCHEMA            = 1.2.0
QUALIFICATION_EVIDENCE_SCHEMA   = 1.2.0
CANONICAL_READY_SCHEMA          = 2.1.0
LANE_STRATEGY_CONTRACT          = 1.1.0
SYSTEM_CONTRACT                 = 2.4.0
DATA_CONTRACTS                  = 2.6.0

CORE_TARGETED_TESTS             = 74/74 PASS
RUNNER_INTEGRATION_PASS         = 78
BASELINE_PREEXISTING_FAILURES   = 1
DIFFERENTIAL_NOVEL_FAILURES     = 0
READ_ONLY_ENTRYABLE             = 15
READ_ONLY_LANE_VERIFIED         = 5
READ_ONLY_QUALIFIED_LANE        = 4
READ_ONLY_WAIT_LANE             = 10
PHASE7_FALLBACK_ON_QUALIFIED    = 0/4

BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
DEPLOY_SHA                      = 1be607f14f3b8088e6199ad4aafc5bfeebd53bbe
RUNTIME_BLOB_PARITY             = 4/4 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
LANE_EVIDENCE_VERIFIED          = 14
QUALIFIED_CANONICAL_LANE        = 10
PHASE7_FALLBACK_FALSE           = 10/10
READY_HASH_DRIFT                = 0
FORWARD_NEW_READY_LANE          = PASS
FORWARD_READY_SIGNAL_ID         = BSP-b2b2fdb279e48df83c0ab069
FORWARD_READY_SYMBOL            = PLUMEUSDT
FORWARD_READY_CANONICAL_LANE    = FAST
FORWARD_READY_LANE_AUTHORITY    = CANONICAL_ACTIVE
READY_POST_SECOND_CYCLE         = 155
SIGNAL_DEV_FORWARD_CONSUMPTION  = PASS
```

Detailed release: `docs/releases/SPOT_V4_UNIFIED_LANE_PROMOTION_V1.md`.

## Unified USDT.D Refresh Ownership V1

```text
RELEASE                         = SPOT_V4_UNIFIED_USDTD_REFRESH_OWNERSHIP_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = MARKET_CONTEXT_PRODUCER_OWNERSHIP
CANONICAL_BEHAVIOR_CHANGE       = USDTD_OBSERVABILITY_ONLY

REFRESH_OWNER                   = UNIFIED_MARKET_CONTEXT
PRIMARY_PROVIDER                = COINPAPRIKA_PUBLIC
FALLBACK_PROVIDER               = COINGECKO_GLOBAL
LAST_KNOWN_GOOD                 = PRESERVED
COINGECKO_KEY_CONFIGURED        = NO
CURRENT_FALLBACK_MODE           = KEYLESS_COMPAT
PROVIDER_FETCHES_PER_CYCLE      = 1
LOCAL_TIMEFRAMES                = 5M,15M,1H,4H,1D
HISTORY_BACKFILL                = NO
LONG_GAP_FAKE_MATURITY          = BLOCKED

MARKET_CONTEXT_SCHEMA           = 1.2.0
MARKET_CONTEXT_CONTRACT         = 1.3.0
SYSTEM_CONTRACT                 = 2.3.0
DATA_CONTRACTS                  = 2.5.0

SHADOW_CLASSIFIER               = SPOT_V4_USDTD_SHADOW_QUALITY_V1
SHADOW_EVIDENCE                 = SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1
SHADOW_COHORT_PARTITION          = HIST_LT_ACTIVATION__FORWARD_GTE_ACTIVATION
SHADOW_DECISION_AUTHORITY       = NONE
AUTOMATIC_PROMOTION             = NO
PROMOTION_MIN_TERMINAL          = 30

HISTORICAL_SIGNAL_ROWS          = 102
HISTORICAL_CAUSAL_ELIGIBLE      = 0

IMPLEMENTATION_SHA              = e8ed9dd1d9c6d11d8385395cbc4b91db1021a82d
COHORT_HOTFIX_SHA               = 6f22f0b53ca991f89cc5c5dbf739728f65e77d5d
PRODUCTION_HISTORY_LINES        = 7123
PRODUCTION_USDTD_AVAILABLE      = 70/70
PRODUCTION_CONTEXT_COMPLETE     = 70/70
PRODUCTION_READY_TF             = 5M,15M,1H,4H
PRODUCTION_1D_STATUS            = WAIT_CONTINUITY
FORWARD_SIGNALS                 = 40
FORWARD_CAUSAL_ELIGIBLE         = 39
FORWARD_TERMINAL_ELIGIBLE       = 9
LEGACY_USDTD_TIMER              = DISABLED_INACTIVE
UNIFIED_BS_TIMER                = ACTIVE
BE_ENABLED_TIMERS               = 0

PREDEPLOY_STAGE_PARITY          = 7/7 PASS
PYTHON_COMPILE                  = PASS
DETERMINISTIC_ASSERTIONS        = 7/7 PASS
LIVE_PROVIDER_COPY_SMOKE        = PASS
STAGED_PHASE2_E2E               = PASS
STAGED_CONTEXT_COMPLETE         = 70/70
STAGED_USDTD_AVAILABLE          = 70/70
USDTD_GATE_APPLIED              = 0

ENTRY_THRESHOLD_CHANGE          = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
TARGET_CHANGE                   = NO
PAPER_SIGNAL_MUTATION           = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_UNIFIED_USDTD_REFRESH_OWNERSHIP_V1.md`.

## Hide Signaled Opportunities From Rotation Candidates V1

```text
RELEASE                         = SPOT_V4_HIDE_SIGNALED_ROTATION_CANDIDATES_V1
STATUS                          = IMPLEMENTATION_CANDIDATE
CHANGE_TYPE                     = PRESENTATION_FILTER
CANONICAL_BEHAVIOR_CHANGE       = NO

EXCLUSION_SCOPE                 = EXACT_OPPORTUNITY_ID
EXCLUDE_CURRENT_READY           = YES
EXCLUDE_ALREADY_SIGNALED        = YES
SYMBOL_BLACKLIST                = NO
NEW_OPPORTUNITY_SAME_SYMBOL     = ALLOWED

PRODUCTION_TOP10_BEFORE         = 10
PRODUCTION_EXCLUDED             = 5
PRODUCTION_CANDIDATES_AFTER     = 5
READY_IN_CANDIDATES_AFTER       = 0
PRODUCTION_SNAPSHOT_REPLAY      = PASS
PYTHON_COMPILE                  = PASS

DISCOVERY_MUTATION              = NO
OPPORTUNITY_MUTATION            = NO
READY_MUTATION                  = NO
SIGNAL_DEV_MUTATION             = NO
PAPER_LIFECYCLE_MUTATION        = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_HIDE_SIGNALED_ROTATION_CANDIDATES_V1.md`.

## Signal Performance Auto-Refresh State Preservation V1

```text
RELEASE                         = SPOT_V4_PERFORMANCE_AUTO_REFRESH_STATE_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = PRESENTATION_STATE_FIX
CANONICAL_BEHAVIOR_CHANGE       = NO

AUTO_REFRESH                    = 30_SECONDS
SELECTED_DETAIL_PRESERVED       = YES
PERIOD_FILTER_PRESERVED         = YES
STATUS_FILTER_PRESERVED         = YES
SCROLL_POSITION_PRESERVED       = YES
TABLE_SWAP                      = ATOMIC_DOCUMENT_FRAGMENT
AUTO_SCROLL_INTO_VIEW           = NO
OVERLAPPING_FETCH               = BLOCKED
PERFORMANCE_JS_CACHE_KEY        = 10a4

REFRESH_STATE_TESTS             = 7/7 PASS
JAVASCRIPT_SYNTAX               = PASS
STAGED_HTTP_ACCEPTANCE          = PASS
PERFORMANCE_JS_BLOB             = 9b4dafdec6e60e2f5edc67d1b7b6c7f0e380adfe
PERFORMANCE_HTML_BLOB           = 99b85581e150217e8718ac5942759a8de5ac2615

DEPLOY_SHA                      = cb614379d4a62be410a0155a0455c7e435da825a
CURRENT_PRESENTATION            = cb614379d4a62be410a0155a0455c7e435da825a
HTTP_PERFORMANCE_ACCEPTANCE     = PASS
API_ACCEPTANCE                  = PASS
WEB_SERVICE                     = active
UNIFIED_BS_TIMER                = active
SIGNAL_DEV_TIMER                = active
BE_ENABLED_TIMERS               = 0

API_CHANGE                      = NO
SIGNAL_DEV_SCHEMA_CHANGE        = NO
BS_DECISION_CHANGE              = NO
READY_CHANGE                    = NO
PAPER_LIFECYCLE_CHANGE          = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_PERFORMANCE_AUTO_REFRESH_STATE_V1.md`.

## Signal Dev UI Observability V1

```text
RELEASE                         = SPOT_V4_SIGNAL_DEV_UI_OBSERVABILITY_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = PAPER_OBSERVABILITY_AND_PRESENTATION
CANONICAL_BEHAVIOR_CHANGE       = NO

SIGNAL_DEV_SCHEMA_BEFORE        = 1.0.0
SIGNAL_DEV_SCHEMA_AFTER         = 1.1.0
CURRENT_PRICE_SOURCE            = EXISTING_PROCESSED_CLOSED_1M_BAR
CURRENT_MOVE_FORMULA            = (CURRENT_PRICE-FILL_PRICE)/FILL_PRICE*100
UI_MARKET_FETCH                 = NO

LIVE_ACTIVE_DURATION            = FILL_AT_TO_SERVER_TIME
TERMINAL_DURATION               = FILL_AT_TO_TERMINAL_TIME
TARGET_DURATION                 = FILL_AT_TO_FIRST_HIT_AT_TPN
TP_FILTERS                      = TP1_PLUS_THROUGH_TP10_PLUS
PERFORMANCE_DETAIL              = STRUCTURED_NOT_RAW_JSON
MFE_MAE_FORMAT                  = PERCENT

PREDEPLOY_SIGNAL_DEV_TESTS      = 6/6 PASS
PREDEPLOY_UI_TESTS              = 7/7 PASS
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
CURRENT_MOVE_REPLAY             = PASS
PLAN_HASH_PARITY                = PASS
TARGET_HASH_PARITY              = PASS

DEPLOY_SHA                      = 5050e1820506b9cea42e9016a949c73db219427e
CURRENT_PRESENTATION            = 5050e1820506b9cea42e9016a949c73db219427e
HTTP_LIVE_MONITOR_ACCEPTANCE    = PASS
HTTP_PERFORMANCE_ACCEPTANCE     = PASS
API_ACCEPTANCE                  = PASS
ACTIVE_DURATION_COLUMN          = PASS
TP1_TO_TP10_FILTERS             = PASS
STRUCTURED_DETAIL               = PASS
NOW_CURRENT_MOVE                = PASS
MFE_MAE_PERCENT_PRESENTATION    = PASS
ACTIVE_FILLED                   = 23
ACTIVE_WITH_NOW                 = 23
MULTI_TARGET_HISTORY            = 23
WITH_INVALID_AT                 = 18
BE_ENABLED_TIMERS               = 0

BS_DECISION_CHANGE              = NO
ENTRY_CHANGE                    = NO
INVALIDATION_CHANGE             = NO
TARGET_GEOMETRY_CHANGE          = NO
READY_CHANGE                    = NO
EXIT_POLICY_CHANGE              = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_SIGNAL_DEV_UI_OBSERVABILITY_V1.md`.

## Phase 7 Default Lane Target Ladder V1

```text
RELEASE                         = SPOT_V4_PHASE7_DEFAULT_LANE_TARGET_LADDER_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = TARGET_LADDER_POLICY
CANONICAL_BEHAVIOR_CHANGE       = YES_FUTURE_TARGET_LADDER_ONLY

PHASE7_SCHEMA_BEFORE            = 1.1.0
PHASE7_SCHEMA_AFTER             = 1.2.0
TARGET_EXIT_CONTRACT            = 1.1.0

NULL_LANE_FALLBACK              = FAST
NULL_LANE_TARGET_CAP            = 3
FAST_TARGET_CAP                 = 3
MEDIUM_TARGET_CAP               = 5
SWING_TARGET_CAP                = 10
STRATEGY_REQUIRED               = FALSE
PROFILE_REQUIRED                = FALSE

TP1_POLICY                      = MAX_4PCT_OR_2R
DEFAULT_LADDER_FORMULA          = MAX_PREVIOUS_PLUS_4PCT_OR_NPLUS1_R
LATER_TARGET_TICK_ROUNDING      = CEIL_PRESERVE_FLOOR

EXIT_POLICY                     = FULL_TP1_V1
EXIT_ALLOCATION                 = 100_PERCENT_TP1
RUNNER                          = FALSE
TRAILING                        = FALSE

PREDEPLOY_TESTS                 = 9/9 PASS
SIGNAL_DEV_MULTI_TARGET         = PASS
READY_HASH_PARITY               = 23/23
READY_HASH_DRIFT                = 0

DEPLOY_SHA                      = 20a155baf7708399387f78f7b92e49395834628d
RUNTIME_BLOB_PARITY             = 2/2 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
PRODUCTION_PHASE7_SCHEMA        = 1.2.0
PRODUCTION_COMPLETE_PLANS       = 4
PRODUCTION_TARGET_COUNTS        = 3:4
PRODUCTION_NULL_LANE_FAST       = 4/4
CURRENT_MULTI_TARGET_READY      = 0
FORWARD_NEW_READY_EVIDENCE      = WAIT_NATURAL_NEW_GENERATION
BE_ENABLED_TIMERS               = 0

ENTRY_CHANGE                    = NO
QUALIFICATION_CHANGE            = NO
TP1_CHANGE                      = NO
ROOM_POLICY_CHANGE              = NO
EXISTING_READY_REWRITE          = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_PHASE7_DEFAULT_LANE_TARGET_LADDER_V1.md`.

## Market Context USDT.D Telemetry Gate Fix V1

```text
RELEASE                         = SPOT_V4_MARKET_CONTEXT_USDTD_TELEMETRY_GATE_FIX_V1
STATUS                          = PASS_NEW_CANONICAL_READY_RESTORED
CHANGE_TYPE                     = SEMANTIC_BUG_FIX
CANONICAL_BEHAVIOR_CHANGE       = YES_MARKET_CONTEXT_COMPLETENESS
MARKET_CONTEXT_SCHEMA_BEFORE    = 1.0.0
MARKET_CONTEXT_SCHEMA_AFTER     = 1.1.0
MARKET_CONTEXT_CONTRACT         = 1.2.0

USDTD_POLICY                    = NOT_APPLIED_TELEMETRY_ONLY_V1
USDTD_GATE_APPLIED              = FALSE
REQUIRED_CONTEXT                = BTC+COIN_CLOSED_BAR+RELATIVE_STRENGTH

PREDEPLOY_TESTS                 = 6/6 PASS
PRODUCTION_REPLAY_ROWS          = 70
OLD_CONTEXT_COMPLETE            = 0
NEW_CONTEXT_COMPLETE            = 70
PHASE3_GEOMETRY_COMPLETE_REPLAY = 62
PHASE5_ENTRYABLE_REPLAY         = 13

DEPLOY_SHA                      = c566b668540cbdc075286d7b4f2b701cdd7ce307
NATURAL_UNIFIED_BS_CYCLE        = PASS
PRODUCTION_CONTEXT_COMPLETE     = 70/70
PRODUCTION_PHASE3_GEOMETRY      = 63/70
PRODUCTION_PHASE5_ENTRYABLE     = 9
PRODUCTION_PHASE6_QUALIFIED     = 7
PRODUCTION_PHASE7_COMPLETE      = 7
PRE_FIX_CURRENT_READY           = 3
POST_FIX_CURRENT_READY          = 10
NEW_CANONICAL_READY             = 7
SIGNAL_DEV_STATUS               = PASS
SIGNAL_DEV_ACTIVE               = 7
TELEGRAM_NEW_MESSAGES           = 7
BE_ENABLED_TIMERS               = 0

ENTRY_THRESHOLD_CHANGE          = NO
RISK_THRESHOLD_CHANGE           = NO
ANTI_CHASE_CHANGE               = NO
QUALIFICATION_THRESHOLD_CHANGE  = NO
TARGET_CHANGE                   = NO
READY_BYPASS                    = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_MARKET_CONTEXT_USDTD_TELEMETRY_GATE_FIX_V1.md`.

## Discovery Observability V1

```text
RELEASE                         = SPOT_V4_DISCOVERY_OBSERVABILITY_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
CHANGE_TYPE                     = OBSERVABILITY_ONLY
CANONICAL_BEHAVIOR_CHANGE       = NO

FRESH_ROTATION_SCHEMA_BEFORE    = 1.2.0
FRESH_ROTATION_SCHEMA_AFTER     = 1.3.0
DISCOVERY_CONTRACT              = 1.1.0
OPPORTUNITY_SCHEMA_BEFORE       = 1.1.0
OPPORTUNITY_SCHEMA_AFTER        = 1.2.0
OPPORTUNITY_CONTRACT            = 1.2.0

REJECT_EVIDENCE                 = ENABLED
REJECT_EVIDENCE_CHANGES_ADMISSION = FALSE
ROOM_REJECT                     = FORBIDDEN
PURE_ACTIVE_HOURS_SEMANTIC      = LAST_SEEN_RECENCY_NOT_SETUP_AGE
PURE_SETUP_AGE_TIMEOUT          = FALSE
SOURCE_COMBINATION              = SOURCE_PRESERVING_UNION_NO_SCORE_FUSION
OVERLAP_BONUS                   = FALSE
RANK_CHANGE_AUTHORITY           = NONE
VALID_EMPTY_DISTINCT_FROM_FAIL  = TRUE
FAIL_CLOSED_OVERWRITE_EMPTY     = FALSE

PREDEPLOY_TESTS                 = 18/18 PASS
LIVE_SCANNER_DRY_RUN            = PASS
UNIFIED_STATE_REPLAY            = PASS
CURRENT_ID_PARITY               = 70/70
CURRENT_ID_CHURN                = 0

IMPLEMENTATION_SHA              = 0ee56eb353866617a26c354522d3a6379f5473d4
INTEGRATION_GUARD_SHA           = c82c2668af310fab3ec260257ba816c830dfbfd5
NATURAL_UNIFIED_BS_CYCLE        = PASS
FRESH_SCHEMA_VERSION            = 1.3.0
PRODUCTION_D1_4H_QUALIFIED      = 43
PRODUCTION_FLOW_QUALIFIED       = 19
PRODUCTION_TOP_N                = 10
PRODUCTION_EVIDENCE_ROWS        = 380
UNIFIED_OPPORTUNITY_SCHEMA      = 1.2.0
CURRENT_UNION                   = 70
CURRENT_CANONICAL_READY         = 3
RLC_OLD_READY_HISTORICAL_KEEP  = TRUE
BE_ENABLED_TIMERS               = 0

THRESHOLD_CHANGE                = NO
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_DISCOVERY_OBSERVABILITY_V1.md`.

## Unified Opportunity Episode Identity V1

```text
RELEASE                         = SPOT_V4_UNIFIED_OPPORTUNITY_EPISODE_IDENTITY_V1
STATUS                          = PASS_PRODUCTION_ACTIVATION
MODEL                           = SPOT_V4_UNIFIED_OPPORTUNITY_V1
SCHEMA_BEFORE                   = 1.0.0
SCHEMA_AFTER                    = 1.1.0
OPPORTUNITY_CONTRACT            = 1.1.0
CANONICAL_BEHAVIOR_CHANGE       = YES_OPPORTUNITY_IDENTITY

CURRENT_MEMBERSHIP_ID_STABLE    = TRUE
SOURCE_CLASS_CHANGE_ID_STABLE   = TRUE
REENTRY_RESET_HOURS             = 24
REENTRY_RESET_IS_TRADING_TIMEOUT= FALSE
PURE_NATIVE_EPISODE_CHANGE      = NEW_OPPORTUNITY
SOURCE_SPECIFIC_FIRST_SEEN      = REQUIRED
RETROACTIVE_HISTORY_REBUILD     = FALSE
OPPORTUNITY_REAPPEARED_EVENT    = ENABLED

PREDEPLOY_TESTS                 = 10/10 PASS
CURRENT_STATE_REPLAY            = PASS
CURRENT_ID_PARITY               = 70/70
CURRENT_ID_CHURN                = 0

DEPLOY_SHA                      = def501a4b7331131a6108b4e8055b188afecd49f
NATURAL_UNIFIED_BS_CYCLE        = PASS
CURRENT_UNION                   = 70
CURRENT_CONTINUED               = 69
CURRENT_NEW_EPISODE             = 1
CURRENT_NEW_SYMBOL              = NMRUSDT
LINEAGE_RECORDS                 = 71
CANONICAL_READY_COUNT           = 4
BE_ENABLED_TIMERS               = 0

DECISION_AUTHORITY              = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_UNIFIED_OPPORTUNITY_EPISODE_IDENTITY_V1.md`.

## Fresh Rotation Room Semantics Regression Fix V1

```text
RELEASE                         = SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS_FIX_V1
STATUS                          = PASS_CORE_AND_UI_CUTOVER
CHANGE_TYPE                     = DISCOVERY_SEMANTIC_FIX + PRESENTATION
CANONICAL_BEHAVIOR_CHANGE       = YES_DISCOVERY_ADMISSION_ONLY

ROOM_TO_30D_HIGH_HARD_GATE      = FALSE
ROOM_DISTANCE_POLICY            = OBSERVATIONAL_RANKING_ONLY
S/R_HARD_GATE                   = INSIDE_ACTIVE_RESISTANCE_ONLY
TP1_FLOOR_OWNER                 = TARGET_EXIT_PLAN
TP1_FLOOR_SEMANTIC              = max(4%, 2R)
LOW_COVERAGE_RELAXATION         = FALSE

DEPLOY_SHA                      = c2d2af434ec93c8e8fcf809c988e1329282077fc
NATURAL_UNIFIED_BS_CYCLE        = PASS
PRODUCTION_D1_4H_QUALIFIED      = 42
PRODUCTION_FLOW_QUALIFIED       = 19
PRODUCTION_TOP_N                = 10
PRODUCTION_SUB4_ROOM_POOL       = 3
UI_CUTOVER                      = PASS
UI_PRESENTATION_RESTART         = PASS_FRESH_ROTATION_WEB_ONLY
UI_API_SCHEMA                   = 1.3.0
UI_STATUS                       = FRESH
UI_HTTP_ACCEPTANCE              = PASS
UI_API_ACCEPTANCE               = PASS

READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Detailed release: `docs/releases/SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS_FIX_V1.md`.

## Phase 10C Research Conversion & Forward Evidence V1

```text
RELEASE                         = SPOT_V4_PHASE10C_RESEARCH_CONVERSION_EVIDENCE_V1
FINAL_STATUS                    = PASS_PHASE10C_RESEARCH_CONVERSION_EVIDENCE_ACTIVATION
MODEL                           = SPOT_V4_RESEARCH_CONVERSION_EVIDENCE_V1
CHANGE_TYPE                     = RESEARCH_OBSERVER
CANONICAL_BEHAVIOR_CHANGE       = NO

UPSTREAM                        = SPOT_V4_RESEARCH_CONTINUATION_LANE_V1
IDENTITY                        = EXACT_OPPORTUNITY_ID
NEW_TIMER                       = NO
MARKET_FETCH                    = NO
FIXED_TIMEOUT                   = NO
SYMBOL_ONLY_JOIN                = NO
AUTOMATIC_PROMOTION             = NO
PROMOTION_DECISION              = NOT_PERFORMED

CANONICAL_GATE_BYPASSED         = FALSE
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOY_SHA                      = 8963aaaa22585eaa76b3426fb32de1955c5daa8a
APP_RUNTIME_BLOB_PARITY         = 3/3 PASS
RUNTIME_COMPILE                 = PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
UPSTREAM_RECORD_COUNT           = 72
RESEARCH_ELIGIBLE_DENOMINATOR   = 68
BASELINE_OBSERVED_READY          = 4
CURRENT_CANONICAL_READY          = 4
CURRENT_RESEARCH_ACTIVE          = 66
CURRENT_OBSERVATION_INACTIVE     = 2
CONVERTED_READY                  = 0
EVER_HARD_BLOCKED                = 0
BLOCKER_CHANGED_RECORDS          = 1
EVIDENCE_STATUS                  = WAIT_CONVERSION_EVIDENCE
BE_ENABLED_TIMERS                = 0
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE10C_RESEARCH_CONVERSION-20260923T032940Z/deploy.receipt.txt
```

Detailed release: `docs/releases/SPOT_V4_PHASE10C_RESEARCH_CONVERSION_EVIDENCE_V1.md`.

## Phase 10B Research Continuation Lane V1

```text
RELEASE                         = SPOT_V4_PHASE10B_RESEARCH_CONTINUATION_LANE_V1
FINAL_STATUS                    = PASS_PHASE10B_RESEARCH_CONTINUATION_ACTIVATION
MODEL                           = SPOT_V4_RESEARCH_CONTINUATION_LANE_V1
CHANGE_TYPE                     = RESEARCH_OBSERVER
CANONICAL_BEHAVIOR_CHANGE       = NO

IDENTITY                        = EXACT_OPPORTUNITY_ID
NEW_TIMER                       = NO
LEGACY_TRACKER_REACTIVATED      = NO
MARKET_FETCH                    = NO
FIXED_TIMEOUT                   = NO
SYMBOL_ONLY_JOIN                = NO

UNIT_TESTS                      = 8/8 PASS
SIDECAR_TESTS                   = 3/3 PASS
PYTHON_COMPILE                  = PASS
FROZEN_TAXONOMY_DRY_RUN         = PASS

FROZEN_CURRENT_OPPORTUNITIES    = 70
FROZEN_INITIAL_READY            = 4
FROZEN_RESEARCH_ACTIVE          = 66
FROZEN_CONVERTED_READY          = 0
FROZEN_OBSERVED_READY           = 4

CANONICAL_GATE_BYPASSED         = FALSE
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOY_SHA                      = f0b1fd94018c0963d35e2170898116ec933d72a2
APP_RUNTIME_BLOB_PARITY         = 3/3 PASS
RUNTIME_COMPILE                 = PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
CURRENT_OPPORTUNITIES           = 68
CURRENT_READY                   = 4
CURRENT_RESEARCH_ACTIVE         = 64
CURRENT_HARD_BLOCKED            = 0
HISTORICAL_CONVERTED_READY      = 0
HISTORICAL_OBSERVED_READY       = 4
INACTIVE_RECORDS                = 0
BE_ENABLED_TIMERS               = 0
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE10B_RESEARCH_CONTINUATION-20260923T024321Z/deploy.receipt.txt
```

Detailed release: `docs/releases/SPOT_V4_PHASE10B_RESEARCH_CONTINUATION_LANE_V1.md`.

## Phase 10A Blocker Taxonomy Research V1

```text
RELEASE                         = SPOT_V4_PHASE10A_BLOCKER_TAXONOMY_RESEARCH_V1
FINAL_STATUS                    = PASS_PHASE10A_BLOCKER_TAXONOMY_CUTOVER
MODEL                           = SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1
CHANGE_TYPE                     = RESEARCH_OBSERVER + PRESENTATION_EXPLAINABILITY
CANONICAL_BEHAVIOR_CHANGE       = NO

BLOCKER_CLASSES                 = HARD / RESEARCH / INFO
CANONICAL_GATE_BYPASSED         = FALSE
UNKNOWN_TAXONOMY_POLICY         = HARD_FAIL_CLOSED

LIVE_DRY_RUN_OPPORTUNITIES      = 70
LIVE_DRY_RUN_READY              = 4
LIVE_DRY_RUN_RESEARCH           = 66
LIVE_DRY_RUN_HARD               = 0
LIVE_DRY_RUN_UNKNOWN            = 0

ROOT_GEOMETRY_NOT_ENTRYABLE     = 28
ROOT_THESIS_15M_INVALIDATED     = 18
ROOT_PHASE3_GEOMETRY_INCOMPLETE = 16
ROOT_PRE_ACTIVATION             = 4

TAXONOMY_TESTS                  = 7/7 PASS
SIDECAR_TESTS                   = 3/3 PASS
PRESENTATION_TESTS              = 24/24 PASS
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
LIVE_70_ROW_DRY_RUN             = PASS

DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOY_SHA                      = 01ab5a0d9ebc25314529c5b3b2e4d58c26fcf6fa
APP_RUNTIME_BLOB_PARITY         = 3/3 PASS
TAXONOMY_STATE                  = PASS
PRESENTATION_STAGING_PARITY     = 9/9 PASS
READ_ONLY_PRESENTATION_PREFLIGHT= PASS
HTTP_PHASE10A_ACCEPTANCE        = PASS
UI_STATUS                       = FRESH
CUTOVER_OPPORTUNITIES           = 68
CUTOVER_READY                   = 4
CUTOVER_RESEARCH                = 64
CUTOVER_UNKNOWN                 = 0
BE_ENABLED_TIMERS               = 0
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE10A_BLOCKER_TAXONOMY-20260923T022422Z/deploy.receipt.txt
```

Detailed release: `docs/releases/SPOT_V4_PHASE10A_BLOCKER_TAXONOMY_RESEARCH_V1.md`.

## Phase 9E Semantic Explainability V1

```text
RELEASE                         = SPOT_V4_PHASE9E_SEMANTIC_EXPLAINABILITY_V1
FINAL_STATUS                    = PASS_PHASE9E_SEMANTIC_UI_CUTOVER
CHANGE_TYPE                     = PRESENTATION_EXPLAINABILITY_ONLY
CANONICAL_BEHAVIOR_CHANGE       = NO

GLOSSARY_LANGUAGE               = INDONESIAN
BLOCKER_JOIN                    = EXACT_OPPORTUNITY_ID
PHASE_MARKERS                   = P3_TO_P8
ROOT_BLOCKER                    = EARLIEST_VISIBLE_CAUSAL_BLOCKER
RESEARCH_MARKER                 = *R
RESEARCH_TRACKING               = OBSERVE_ONLY_DOES_NOT_BYPASS_READY
CANONICAL_GATE_BYPASSED         = FALSE

PRESENTATION_TESTS              = 24/24 PASS
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
SEMANTIC_STATIC_CONTRACT        = PASS

BS_DECISION_CHANGE              = NO
CANONICAL_READY_CHANGE          = NO
SIGNAL_DEV_LIFECYCLE_CHANGE     = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOY_SHA                      = 719e1ced7ae78f22510db52eeef0297facf8adda
STAGING_BLOB_PARITY             = 9/9 PASS
READ_ONLY_PREFLIGHT             = PASS
HTTP_SEMANTIC_ACCEPTANCE        = PASS
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_RUNTIME_PYTHONPATH       = PASS_CLEAN_ENV
SCHEDULER_SHARED_STATE_LOCK      = PASS
CUTOVER_TRANSACTION_ORDERING     = PREFLIGHT_BEFORE_WEB_SWITCH
SYSTEMD_DROPIN_PARITY           = PASS
UI_STATUS                       = FRESH
BE_ENABLED_TIMERS               = 0
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9E_SEMANTIC_UI-20260923T014855Z/deploy.receipt.txt
```

Detailed release: `docs/releases/SPOT_V4_PHASE9E_SEMANTIC_EXPLAINABILITY_V1.md`.

## Phase 9E.0 Telegram Legacy Cleanup V1

```text
RELEASE                         = SPOT_V4_PHASE9E0_TELEGRAM_LEGACY_CLEANUP_V1
FINAL_STATUS                    = PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP
CHANGE_TYPE                     = TELEGRAM_TRANSPORT_AND_HISTORY_CLEANUP
CANONICAL_BEHAVIOR_CHANGE       = NO

DETEKSI_AWAL_ROUTE              = RETIRED_FAIL_CLOSED
PEMANTAUAN_AWAL_ROUTE           = RETIRED_FAIL_CLOSED
CANONICAL_SIGNAL_DEV_ROUTE      = EXPLICIT_ONLY
GENERAL_FALLBACK                = FORBIDDEN

RELATED_TESTS                   = 24/24 PASS
CREDENTIAL_HOTFIX_TESTS         = 6/6 PASS
PYTHON_COMPILE                  = PASS
CANONICAL_ENV_BOOTSTRAP         = ROOT_ENV + APP_ENV + ETC_ENV
TELEGRAM_PREFLIGHT_ORDER        = BEFORE_SIGNAL_DEV_PAUSE

BS_DECISION_CHANGE              = NO
CANONICAL_READY_CHANGE          = NO
SIGNAL_DEV_LIFECYCLE_CHANGE     = NO
BE_CONSUMER_CONNECTED           = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOY_SHA                      = c5b832d2b74838cd5c7b71f7bb9634c47fd4708b
NEW_SIGNAL_DEV_THREAD           = 18708
DETEKSI_AWAL                    = DELETED
PEMANTAUAN_AWAL                 = DELETED
OLD_SIGNAL_DEV_TOPIC            = DELETED
SIGNAL_DEV_FIRST_CYCLE          = PASS
RETROACTIVE_ADMISSION           = false
BE_ENABLED_TIMERS               = 0
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9E0_TELEGRAM_CLEANUP-20260923T014825Z/deploy.receipt.txt
```

Detailed release: `docs/releases/SPOT_V4_PHASE9E0_TELEGRAM_LEGACY_CLEANUP_V1.md`.

## Phase 9D Canonical UI Density Polish V1

```text
RELEASE                         = SPOT_V4_PHASE9D_UI_DENSITY_POLISH_V1
FINAL_STATUS                    = PASS_PHASE9D_UI_DENSITY_CUTOVER
CHANGE_TYPE                     = PRESENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE       = NO
BASE_PRESENTATION               = SPOT_V4_CANONICAL_PRESENTATION_V1

DEPLOY_SHA                      = 99de310e45e9dae907c5614098f86e3882db887e
STARTED_AT                      = 20260923T001234Z
CURRENT_RELEASE                 = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/99de310e45e9dae907c5614098f86e3882db887e

DESKTOP_DENSITY_TARGET          = APPROX_BROWSER_ZOOM_90_PERCENT
GLOBAL_CSS_ZOOM                 = NO
CANDIDATE_DETAIL_GRID           = 7_COLUMNS_X_3_ROWS_WIDE_DESKTOP
PERFORMANCE_GRID_SELECTOR       = SCOPED
STATIC_CACHE_KEY                = 9d2

PHASE9D_TESTS                   = 22/22 PASS
STAGING_BLOB_PARITY             = 9/9 PASS
JS_SYNTAX                       = PASS
PYTHON_COMPILE                  = PASS
DENSITY_STATIC_CONTRACT         = PASS
READ_ONLY_PREFLIGHT             = PASS
HTTP_DENSITY_ACCEPTANCE         = PASS
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_RUNTIME_PYTHONPATH       = PASS_CLEAN_ENV
SCHEDULER_SHARED_STATE_LOCK      = PASS
CUTOVER_TRANSACTION_ORDERING     = PREFLIGHT_BEFORE_WEB_SWITCH
SYSTEMD_DROPIN_PARITY           = PASS
BS_BE_SCHEDULER_BOUNDARY        = UNCHANGED

UI_MODEL                        = SPOT_V4_CANONICAL_PRESENTATION_V1
UI_STATUS                       = FRESH
LEGACY_FALLBACK                 = NO
LEGACY_STATIC_RUNTIME_ROUTE     = HTTP_404

BS_DECISION_CHANGE              = NO
READY_CHANGE                    = NO
SIGNAL_DEV_LIFECYCLE_CHANGE     = NO
BE_MUTATION                     = NO
BE_ENABLED_TIMERS               = 0
LIVE_ORDER_CHANGE               = NO

DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI_DENSITY-20260923T001234Z/deploy.receipt.txt
ROLLBACK_SCRIPT                 = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI_DENSITY-20260923T001234Z/rollback.sh
```

Detailed release: `docs/releases/SPOT_V4_PHASE9D_PRESENTATION_UI_MIGRATION_V1.md`.

## Phase 9D Presentation UI Migration V1

```text
RELEASE                         = SPOT_V4_PHASE9D_PRESENTATION_UI_MIGRATION_V1
FINAL_STATUS                    = PASS_PHASE9D_PRESENTATION_UI_CUTOVER
IMPLEMENTATION_PR               = 230
REVIEWED_DEPLOY_SHA             = d042109fd2078c73b5b985c3ab003bf26088cfba
IMPLEMENTATION_MERGE_SHA        = 631d3f41ff55228913d5b71032ac8ace8928a90c

PRESENTATION_OWNER              = SPOT_V4_CANONICAL_PRESENTATION_V1
CANONICAL_BEHAVIOR_CHANGE       = NO_TRADING_DECISION_CHANGE

ADAPTER_TESTS                   = 22/22 PASS
READ_ONLY_PREFLIGHT             = PASS
HTTP_CANONICAL_ACCEPTANCE       = PASS
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_RUNTIME_PYTHONPATH       = PASS_CLEAN_ENV
SCHEDULER_SHARED_STATE_LOCK      = PASS
CUTOVER_TRANSACTION_ORDERING     = PREFLIGHT_BEFORE_WEB_SWITCH
SYSTEMD_DROPIN_PARITY           = PASS

CANDIDATES                      = 10
CANONICAL_READY_COUNT           = 11
PAPER_ACTIVE_COUNT              = 0

UNIFIED_BS_TIMER                = ACTIVE / ENABLED
SIGNAL_DEV_PAPER_TIMER          = ACTIVE / ENABLED
LEGACY_FRESH_ROTATION_TIMER     = RETIRED
LEGACY_FRESH_SIGNAL_DEV_TIMER   = RETIRED

LEGACY_STATIC_RUNTIME_ROUTE     = HTTP_404
LEGACY_FALLBACK                 = NO
BE_CONSUMER_CONNECTED           = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI-20260922T232936Z/deploy.receipt.txt
ROLLBACK_SCRIPT                 = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI-20260922T232936Z/rollback.sh
BROWSER_VISUAL_QA               = PENDING_RUNTIME_BROWSER
```

Detailed release: `docs/releases/SPOT_V4_PHASE9D_PRESENTATION_UI_MIGRATION_V1.md`.

## Phase 9C Unified BS Runtime Cutover V1

```text
RELEASE                         = SPOT_V4_PHASE9C_UNIFIED_BS_RUNTIME_CUTOVER_V1
FINAL_STATUS                    = PASS_PHASE9C_RUNTIME_CUTOVER
IMPLEMENTATION_PR               = 228
DEPLOYED_GIT_SHA                = 73524ca5a6612e918b664c6ae1429e3c8db6a023

CANONICAL_BEHAVIOR_CHANGE       = YES
DISCOVERY_OWNER                 = SPOT_V4_UNIFIED_BS
READY_OWNER                     = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
PAPER_OWNER                     = SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1

FRESH_ROTATION_SOURCE_OWNER     = BOTTRADE_SPOT_INTERNAL
FRESH_ROTATION_SCANNER_BLOB     = 4ca127deb4e17307d1e654dd301bbd9fbbd2b958
EXTERNAL_MI_RUNTIME_DEPENDENCY  = NO

UNIFIED_BS_TIMER                = ACTIVE
SIGNAL_DEV_PAPER_TIMER          = ACTIVE
LEGACY_FRESH_ROTATION_TIMER     = RETIRED
LEGACY_FRESH_SIGNAL_DEV_TIMER   = RETIRED
ROOT_SPOT_V4_CRON               = 0
SENTINELX_SPOT_V4_CRON          = 0
MAINTENANCE_GUARD               = DISABLED

RUNTIME_HASH_PARITY             = 8/8 PASS
SYSTEMD_UNIT_HASH_PARITY        = 4/4 PASS
PREDEPLOY_REGRESSION            = 143/143 PASS
FIRST_UNIFIED_BS_CYCLE          = PASS
FIRST_SIGNAL_DEV_CYCLE          = PASS
CANONICAL_READY_FEED_COUNT      = 11
SIGNAL_DEV_BASELINE_COUNT       = 11
SIGNAL_DEV_ADMITTED_FIRST_CYCLE = 0
RETROACTIVE_ADMISSION           = 0
CONSUMER_CUTOVER_AT             = 2026-09-22T22:23:04Z

PAPER_CONSUMER_CONNECTED        = YES
TELEGRAM_CONSUMER_CONNECTED     = YES
BE_CONSUMER_CONNECTED           = NO
BE_TIMERS_ENABLED               = 0
LIVE_ORDER_CHANGE               = NO
TELEGRAM_GENERAL_FALLBACK       = FORBIDDEN

DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9C_UNIFIED_BS_RUNTIME-20260922T222253Z/deploy.receipt.txt
NEXT_PHASE                      = PHASE9D_PRESENTATION_UI_MIGRATION
```

Detailed release: `docs/releases/SPOT_V4_PHASE9C_UNIFIED_BS_RUNTIME_CUTOVER_V1.md`.

## 2026-09-22 — Phase 8D Unified BS READY authority cutover PASS

```text
CHANGE_ID                     = SPOT_V4_PHASE8D_READY_AUTHORITY_CUTOVER_V1
STATUS                        = PASS_PHASE8D
IMPLEMENTATION_PR             = 223
DEPLOYED_SOURCE_SHA           = 740e83859670ebf4cb6055d746aca47dc1b764ea
CUTOVER_AT                    = 2026-09-22T16:19:30Z
READY_PLAN_SCHEMA             = 2.0.0
DATA_CONTRACTS_VERSION        = 2.0.0
ACTIVE_READY_OWNER            = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
SUPERSEDED_READY_OWNER        = V4_RC1_PAPER_READY_OWNER
LEGACY_READY_OWNER_SUPERSEDED = YES
LEGACY_V4_READY_OWNER_ACTIVE  = NO
RETROACTIVE_READY             = NO
DUPLICATE_READY_OWNER         = NO
RUNTIME_BLOB_PARITY           = PASS 7/7
REGRESSION                    = 180/180 PASS
NATURAL_PHASE8_RESULT         = success
NATURAL_PHASE8_EXEC_MAIN      = 0
NATURAL_LEGACY_SUPERSEDED     = PASS
CANONICAL_READY_REGISTRY      = 1
READY_FEED_COUNT              = 1
FIRST_NATURAL_READY            = PASS
FIRST_READY_SIGNAL_ID           = BSP-fe8458a3385d422557aea4b4
FIRST_READY_SYMBOL              = ZBTUSDT
FIRST_READY_GENERATION_ID       = UG-ee391a4e4b99cc8c3594
FIRST_READY_PLAN_HASH           = ee2df3c2a634ef48f3395d8b74098ef14b01f506e8fd13bae5e9db76894193b0
PAPER_CONSUMER_CONNECTED      = NO
TELEGRAM_CONSUMER_CONNECTED   = NO
BE_CONSUMER_CONNECTED         = NO
LIVE_ORDER_CHANGE             = NO
NEXT_PHASE                    = PHASE9_PRESENTATION_PAPER_CONSUMER_CUTOVER
```

Closeout:
`docs/releases/SPOT_V4_PHASE8D_READY_AUTHORITY_CUTOVER_CLOSEOUT.md`

## 2026-09-22 — Phase 8D Unified BS READY authority cutover candidate

```text
CHANGE_ID                     = SPOT_V4_PHASE8D_READY_AUTHORITY_CUTOVER_V1
STATUS                        = REVIEWED_DEPLOYMENT_PENDING
PHASE8C_PREREQUISITE          = PASS
READY_PLAN_SCHEMA             = 2.0.0
DATA_CONTRACTS_VERSION        = 2.0.0
AUTHORITY_SWITCH              = SPOT_V4_READY_AUTHORITY_CUTOVER_V1
LEGACY_READY_OWNER            = V4_RC1_PAPER_READY_OWNER
NEW_READY_OWNER               = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
CUTOVER_MODE                  = ATOMIC_POST_CUTOVER_ONLY
RETROACTIVE_READY             = FORBIDDEN
DUPLICATE_READY_OWNER         = FORBIDDEN
IMMUTABLE_READY_REGISTRY      = REQUIRED
LANE_STRATEGY_PROFILE         = EXPLICIT_NULL_WHILE_UNPROMOTED
PAPER_CONSUMER_CONNECTED      = NO
TELEGRAM_CONSUMER_CONNECTED   = NO
BE_CONSUMER_CONNECTED         = NO
LIVE_ORDER_CHANGE             = NO
TARGETED_REGRESSION            = 180/180 PASS
AUTHORITY_ACTIVATE_IDEMPOTENT  = PASS
CONFLICTING_ACTIVATION_REJECT  = PASS
LIVE_NONRETRO_DRYRUN           = PASS
PRE_CUTOVER_CANDIDATES         = 7
RETROACTIVE_READY_COUNT        = 0
ISOLATED_READY_FEED_COUNT      = 0
```

## 2026-09-22 — Research sectors annotation-only decision boundary candidate

```text
CHANGE_ID                    = SPOT_V4_RESEARCH_SECTORS_ANNOTATION_ONLY_V1
STATUS                       = PASS_DEPLOY_PHASE8C_ACCEPTED
BASE_MAIN_SHA                = a0bc3c42e046dee98445cfd0cfc27dae8161e818
PHASE6_SCHEMA                = 1.1.0
PHASE7_SCHEMA                = 1.1.0
RESEARCH_DECISION_DEPENDENCY = FORBIDDEN_UNTIL_EXPLICIT_CANONICAL_PROMOTION

PHASE6_RESEARCH_STRATEGY_PROFILE = ANNOTATION_ONLY
PHASE6_RESEARCH_ROOM_PROXY       = ANNOTATION_ONLY
PHASE6_RESEARCH_LANE_RISK_CAP    = ANNOTATION_ONLY
PHASE7_RESEARCH_STRUCTURAL_TARGETS = ANNOTATION_ONLY
PHASE7_RESEARCH_EXIT_POLICY      = ANNOTATION_ONLY

CORE_TP1_POLICY             = GTE_MAX_4PCT_OR_2R
DEFAULT_EXIT_POLICY         = FULL_TP1_V1
STOP_WIDENING               = FORBIDDEN
SYMBOL_ONLY_JOIN            = FORBIDDEN
OUTCOME_READ                = FORBIDDEN
FUTURE_READ                 = FORBIDDEN

TARGETED_REGRESSION         = 128/128 PASS
LIVE_DRYRUN_PHASE6_QUALIFIED = 5
LIVE_DRYRUN_PHASE7_PLANS     = 5
LIVE_DRYRUN_PHASE8_CANDIDATES = 5\nNATURAL_PHASE8C_STABLE_SYMBOL = ZBTUSDT\nNATURAL_PHASE8C_STABLE_GENERATION = UG-dc67185031e5f530c422\nNATURAL_PHASE8C_STABLE_PLAN_HASH = 90fe02a8e5af79884c85a804a60e58da732ee36aff3270acbb00f7bd31868c93\nPHASE8C_STATUS               = PASS

READY_MUTATION              = NO
PAPER_MUTATION              = NO
TELEGRAM_MUTATION           = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
```

## Unified Invalidation Research V1 — Phase 3

```text
RELEASE                     = SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
FINAL_STATUS                = PASS_CONTROLLED_DEPLOY
IMPLEMENTATION_PR           = 201
DEPLOYED_SOURCE_SHA         = c6946009d2a77ca32fdd47a90ef9d5901cc327aa

TARGETED_REGRESSION         = 20/20 PASS
RUNTIME_BLOB_PARITY         = PASS
NATURAL_SCHEDULER_CYCLE     = PASS
NATURAL_EXEC_MAIN_STATUS    = 0

PHASE3_OPPORTUNITIES        = 70
PHASE3_GEOMETRY_COMPLETE    = 53
PHASE3_GEOMETRY_INCOMPLETE  = 17
PHASE3_ERRORS               = 0

GENERATION_INVALIDATION     = 5M_CONFIRMED_SWING_LOW_RESEARCH
THESIS_INVALIDATION         = 15M_CONFIRMED_SWING_LOW_RESEARCH
MICRO_GUARD                 = TELEMETRY_ONLY
STOP_WIDENING               = FORBIDDEN

NEW_TIMER                   = NO
EXISTING_TIMER              = spot-v4-strategy-matrix-shadow-v1.timer
DECISION_AUTHORITY          = NONE
EXECUTION_EFFECT            = NONE
SHADOW_ONLY                 = YES

OPPORTUNITY_MUTATION        = NO
MARKET_CONTEXT_MUTATION     = NO
STRATEGY_MUTATION           = NO
ENTRY_MUTATION              = NO
INVALIDATION_MUTATION       = NO
READY_MUTATION              = NO
PAPER_MUTATION              = NO
TELEGRAM_MUTATION           = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
```

Detailed closeout: `docs/releases/SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1_RUNTIME_CLOSEOUT.md`.

## 2026-09-22 — Telegram lossless READY public-episode gate V1 deployed and validated

```text
CHANGE_ID                       = TELEGRAM_LOSSLESS_READY_PUBLIC_EPISODE_GATE_V1
IMPLEMENTATION_PR                = 191
FIX_MERGE_SHA                   = 6024dbba11c0dd318dd9a60f6df44b3fbf421e20
DEPLOY_GIT_SHA                  = 962869aa689ead51ae088e58345eb272f0d9f8c8
FIX_TARGET_BLOB                 = 39e3e48de708aa957335fce017e38fdbd6d52179
DEPLOY_TARGET_BLOB              = 39e3e48de708aa957335fce017e38fdbd6d52179
FIX_TO_DEPLOY_TARGET_PARITY     = PASS
RUNTIME_SOURCE_SHA256           = cc01be04bceb60d2b769be23e0031fbef049b4d83eaf38d088d0cbf9df9cc30b
RUNTIME_HASH_PARITY             = PASS
PUBLIC_EPISODE_POLICY           = FIRST_PUBLICATION_WINS
LOSSLESS_READY_GATE             = ACTIVE
SUPPRESSED_QUEUE_ACTION         = DEDUPLICATED
SUPPRESSED_NETWORK_SEND         = NO
OBSERVABILITY                   = public_episode_suppressed
HISTORICAL_DUPLICATE_MESSAGE    = 17820 REMOVED
CANONICAL_OWNER_MESSAGE         = 17805 PRESERVED
CANONICAL_OWNER_PUBLIC_ID       = BS#400477
TARGETED_REGRESSION             = 12/12 PASS
FULL_REPO_REGRESSION            = 1664/1664 PASS
NATURAL_CYCLE_1                 = 2026-09-22T02:53:48.663044Z / error_count=0
NATURAL_CYCLE_2                 = 2026-09-22T02:54:50.771513Z / error_count=0
NATURAL_DUPLICATE_READY         = 0
TP_UPDATE_NEW_MESSAGE           = 0
MULTI_STRATEGY_TIMER            = ACTIVE
SERVICE_RESTART                 = NO
STRATEGY_CHANGE                 = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
ENTRY_CHANGE                    = NO
INVALIDATION_CHANGE             = NO
TARGET_POLICY_CHANGE            = NO
PAPER_SETTLEMENT_CHANGE         = NO
BE_CHANGE                       = NO
LIVE_ORDER_CHANGE               = NO
```

Closeout evidence:
`docs/releases/TELEGRAM_LOSSLESS_READY_PUBLIC_EPISODE_GATE_V1_RUNTIME_CLOSEOUT.md`

## 2026-09-21 — Telegram BF-style V2.2 / Lifecycle V3.2 deployed

SOURCE_GIT_SHA                    = 6b0399d4d662ba333334bfdad0e8a2af655b15bc
TELEGRAM_PRESENTATION             = V2.2 ACTIVE
TELEGRAM_LIFECYCLE                = V3.2 ACTIVE
PUBLIC_SIGNAL_ID                  = V1 ACTIVE
PRESENTATION_STYLE                = BF_HTML_CODE_V1
INLINE_COPY_KEYBOARD_NEW_CARD     = NO
LEGACY_KEYBOARD_CLEAR_ON_EDIT     = YES
TELEGRAM_PARSE_MODE               = HTML
CODE_VALUES                       = ENTRY,SL,TP1..TP10
RUNTIME_HASH_PARITY               = PASS
TARGETED_REGRESSION               = 45/45 PASS
FULL_REPO_REGRESSION              = 1636/1636 PASS
LIVE_ACCEPTANCE_PUBLIC_ID         = BS#400429
LIVE_ACCEPTANCE_SYMBOL            = MASKUSDT
LIVE_ACCEPTANCE_MESSAGE_ID        = 16916
MULTI_STRATEGY_ERROR_COUNT        = 0
MULTI_STRATEGY_TIMER              = ACTIVE
STRATEGY_CHANGE                   = NO
ENTRY_CHANGE                      = NO
TARGET_POLICY_CHANGE              = NO
READY_CHANGE                      = NO
P3_PROMOTION                      = NO
BE_CHANGE                         = NO
LIVE_ORDER_CHANGE                 = NO

Closeout evidence:
docs/releases/TELEGRAM_BF_STYLE_V2_2_RUNTIME_CLOSEOUT.md

## 2026-09-21 — Telegram V2.1 / Public ID V1 deployed and validated

FINAL_RUNTIME_GIT_SHA                  = f7542e58cf8d6c9763977fef37e6337a47ed0180
IMPLEMENTATION_MERGE_SHA               = a76fc3b2e144e7982778b53c726d92c44be6e66c
TELEGRAM_PRESENTATION                  = V2.1 ACTIVE
TELEGRAM_LIFECYCLE                     = V3.1 ACTIVE
PUBLIC_SIGNAL_ID                       = V1 ACTIVE
SIGNAL_PERFORMANCE_REPORT              = V1.2 ACTIVE
RUNTIME_HASH_PARITY                    = PASS
PUBLIC_ID_ASSIGNMENTS                  = 422
PUBLIC_ID_NEXT_SEQUENCE                = BS#400423
PUBLIC_ID_CANONICAL_MUTATION           = NO
TELEGRAM_COPY_TEXT_API_ACCEPTANCE      = PASS
LIVE_READY_AR                          = BS#400415 / message 16859
LIVE_READY_FTT                         = BS#400418 / message 16861
LIVE_READY_HMSTR                       = BS#400419 / message 16862
LIVE_MIGRATION_SYRUP                   = BS#400422 / message 16831
TP_UPDATE_NEW_MESSAGE                  = 0
MULTI_STRATEGY_FINAL_ERROR_COUNT       = 0
LEGACY_SNAPSHOT_SUPPRESSED             = 9
MULTI_STRATEGY_TIMER                   = ACTIVE
REPORT_TIMER                           = ACTIVE
SPOT_TIMER_COUNT                       = 12
DAILY_REPORT_MESSAGE_ID                = 16445
DAILY_REPORT_PUBLIC_RANGE              = BS#400357 -> BS#400385
WEEKLY_REPORT_MESSAGE_ID               = 16446
WEEKLY_REPORT_PUBLIC_RANGE             = BS#400335 -> BS#400385
REPORT_PACKET_ERROR_COUNT              = 0
DUPLICATE_REPORT_MESSAGE               = NO
STRATEGY_CHANGE                        = NO
ENTRY_CHANGE                           = NO
TARGET_POLICY_CHANGE                   = NO
READY_CHANGE                           = NO
REPORT_MATH_CHANGE                     = NO
P3_PROMOTION                           = NO
BE_CHANGE                              = NO
LIVE_ORDER_CHANGE                      = NO

Closeout evidence:
docs/releases/TELEGRAM_PRESENTATION_V2_1_PUBLIC_ID_COPY_V1_CLOSEOUT.json

## 2026-09-21 — Public ID V1 runtime ownership hotfix candidate

CHANGE_ID                          = PUBLIC_SIGNAL_ID_V1_RUNTIME_OWNERSHIP_HOTFIX
BASE_MAIN_SHA                      = a76fc3b2e144e7982778b53c726d92c44be6e66c
LEGACY_MISSING_DECISION_SNAPSHOT   = FAIL_CLOSED_NOOP
NEW_V31_MISSING_DECISION_SNAPSHOT = HARD_ERROR
PRODUCTION_BOOTSTRAP_ROOT_REQUIRED = YES
STRATEGY_CHANGE                    = NO
ENTRY_CHANGE                       = NO
TARGET_POLICY_CHANGE               = NO
READY_CHANGE                       = NO
BE_CHANGE                          = NO
LIVE_ORDER_CHANGE                  = NO

## 2026-09-21 — Telegram V2.1 Public ID + Copy Buttons candidate

CHANGE_ID                     = TELEGRAM_PRESENTATION_V2_1_PUBLIC_ID_COPY_V1
BASE_MAIN_SHA                 = 3e5d613333958cc71d5c77a3b3a00829715ef792
TELEGRAM_SCHEMA               = 2.1.0
LIFECYCLE_SCHEMA              = 3.1.0
PUBLIC_SIGNAL_ID_SCHEMA       = 1.0.0
REPORT_SCHEMA                 = 1.2.0
PUBLIC_ID_PREFIX              = BS#
PUBLIC_ID_INITIAL_SEQUENCE    = 400001
PUBLIC_ID_MONOTONIC           = YES
PUBLIC_ID_REUSE               = FORBIDDEN
COPY_TEXT                     = YES
COPY_VALUES                   = PUBLIC_ID,SYMBOL,ENTRY,SL,TP1..TP10
ALIAS_PUBLIC_ID               = FIRST_PUBLICATION_OWNER
CANONICAL_SIGNAL_ID_MUTATION  = NO
REPORT_MATH_CHANGE            = NO
STRATEGY_CHANGE               = NO
ENTRY_CHANGE                  = NO
TARGET_POLICY_CHANGE          = NO
READY_CHANGE                  = NO
P3_PROMOTION                  = NO
BE_CHANGE                     = NO
LIVE_ORDER_CHANGE             = NO

## 2026-09-21 — Signal Performance Report V1.1 deployed

DEPLOY_GIT_SHA             = bd42cf0a707334ddd89ad7903a899119f307d36a
REPORT_SCHEMA              = 1.1.0
RUNTIME_SOURCE_PARITY      = PASS
REPORT_TIMER_ACTIVE        = YES
REPORT_TIMER_ENABLED       = YES
PERIOD_LABEL_WIB           = ACTIVE
SIGNAL_ID_FIRST_LAST       = ACTIVE
DAILY_MESSAGE_ID           = 16445
DAILY_EDIT_IN_PLACE        = PASS
DAILY_PERIOD_WIB           = 20 Sep 2026
DAILY_SIGNAL_COUNT         = 29
DAILY_FIRST_SIGNAL_ID      = MSP-e23c19f42dd97cf4eef55391
DAILY_LAST_SIGNAL_ID       = MSP-7796f03ecd5b61f57cd31d26
WEEKLY_MESSAGE_ID          = 16446
WEEKLY_EDIT_IN_PLACE       = PASS
WEEKLY_PERIOD_WIB          = 14–20 Sep 2026
WEEKLY_SIGNAL_COUNT        = 51
WEEKLY_FIRST_SIGNAL_ID     = MSP-15ac508ac8e3f71bc11d09f7
WEEKLY_LAST_SIGNAL_ID      = MSP-7796f03ecd5b61f57cd31d26
TEMP_REFRESH_HELPER        = REMOVED
REPORT_MATH_CHANGE         = NO
CADENCE_CHANGE             = NO
STRATEGY_CHANGE            = NO
READY_CHANGE               = NO
TARGET_POLICY_CHANGE       = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO

Closeout evidence:
docs/releases/SIGNAL_PERFORMANCE_REPORT_V1_1_COVERAGE_CLOSEOUT.json

## 2026-09-21 — Signal Performance Report V1.1 coverage metadata candidate

CHANGE_ID                 = SIGNAL_PERFORMANCE_REPORT_V1_1_COVERAGE_METADATA
BASE_MAIN_SHA             = 21593f13e84b02d9aee92f3c3209d11411d6d943
REPORT_SCHEMA             = 1.1.0
PERIOD_LABEL_WIB          = YES
SIGNAL_ID_FIRST_LAST      = YES
SIGNAL_ORDER              = DECISION_AT_ASC_SIGNAL_ID_TIEBREAK
REPORT_MATH_CHANGE        = NO
CADENCE_CHANGE            = NO
STRATEGY_CHANGE           = NO
READY_CHANGE              = NO
TARGET_POLICY_CHANGE      = NO
BE_CHANGE                 = NO
LIVE_ORDER_CHANGE         = NO

## 2026-09-20 — SOP / Telegram / Report runtime integration deployed

~~~text
DEPLOY_GIT_SHA               = deee836937b8229590930b1ca392e1996b4416a0
CUTOVER_AT                   = 2026-09-20T09:39:53.991486Z
RUNTIME_SOURCE_PARITY        = PASS
SPOT_TIMER_COUNT             = 12
OLD_MAJOR_MOVER_TIMER        = inactive / disabled
REPORT_TIMER                 = active / enabled
SOP_TIMER_COUNT              = 0
DAILY_REPORT_FORWARD         = PASS
DAILY_REPORT_MESSAGE_ID      = 16046
REPORT_IDEMPOTENCY           = PASS
MAJOR_MOVER_INTERNAL         = PASS
MAJOR_MOVER_PUBLIC_TELEGRAM  = NO
V3_RUNTIME_CYCLE             = PASS
TP_UPDATE_NEW_MESSAGE        = 0
DUPLICATE_READY              = 0
POST_CUTOVER_DECISION_COUNT  = 0
NATURAL_PUBLIC_EPISODE       = WAIT_NATURAL_EVENT
STRATEGY_CHANGE              = NO
ENTRY_CHANGE                 = NO
TARGET_POLICY_CHANGE         = NO
READY_CHANGE                 = NO
P3_PROMOTION                 = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
~~~

Closeout evidence:
docs/releases/SPOT_V4_SOP_TELEGRAM_REPORT_RUNTIME_INTEGRATION_V1_CLOSEOUT.json

## 2026-09-20 — SOP / Telegram / Report runtime integration candidate

~~~text
CHANGE_ID                    = SPOT_V4_SOP_TELEGRAM_REPORT_RUNTIME_INTEGRATION_V1
BASE_MAIN_SHA                = 10978861f2393e688d3ec8ebf1f6a27349fc3156
STATUS                       = REVIEWED_DEPLOYMENT_PENDING

SOP_ANALYSIS_PACKET_V1_2     = DEPLOYMENT_CANDIDATE
TELEGRAM_PRESENTATION_V2     = DEPLOYMENT_CANDIDATE
TELEGRAM_SIGNAL_LIFECYCLE_V3 = DEPLOYMENT_CANDIDATE
SIGNAL_PERFORMANCE_REPORT_V1 = DEPLOYMENT_CANDIDATE

TARGETED_TESTS               = 33/33 PASS
FULL_TESTS                   = 1621/1621 PASS
HISTORICAL_PACKET_PAIRS      = 41
HISTORICAL_ERRORS            = 0
CAUSAL_JOIN                  = 36
LEGACY_FAIL_CLOSED           = 5
TELEGRAM_RENDER              = 41/41

PUBLIC_EPISODE               = FIRST_PUBLICATION_WINS
ONE_PUBLIC_MESSAGE           = YES
BOOTSTRAP_NO_BACKFILL        = YES
TP_UPDATE_NEW_MESSAGE        = FORBIDDEN

OLD_MAJOR_MOVER_TIMER        = RETIRE_ON_DEPLOY
REPORT_TIMER                 = ACTIVATE_ON_DEPLOY
EXPECTED_SPOT_TIMER_COUNT    = 12

P2_STATUS                    = FAIL_CLOSED
P3_PROMOTION                 = NO
STRATEGY_CHANGE              = NO
ENTRY_CHANGE                 = NO
TARGET_POLICY_CHANGE         = NO
READY_CHANGE                 = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
~~~

## 2026-09-20 — Planner Refresh origin observability V1

```text
CHANGE = OBSERVABILITY_ONLY
BASE_REPO_SHA = 7bc4a7f8f72c4c55386c904824a3df2e6e54fb2d
BASE_RUNTIME_SOURCE_SHA = 023f93019e5bfb5ab1e6b24e697f8d852059350684ff7fa436196faf195c3d43
PATCHED_SOURCE_SHA = 26525a27743f88f0e6a58935051d82aa3ec4404563d5521fed5dec8e4f3af9fe
STAGE_ROUTES = 39
SHARED_IMMUTABLE_PLANS = 39
BYTE_IDENTICAL_PLANS = 39
IMMUTABLE_MISMATCH = 0
SKL_SOURCE_DETECTION_MOVE_PCT = 6.250000
SKL_PLANNER_ENTRY_CHASE_PCT = 14.488636
SKL_PLANNER_ENTRY_DRIFT_FROM_DETECTION_PCT = 7.754011
ENTRY_POLICY_CHANGE = NO
INVALIDATION_POLICY_CHANGE = NO
TARGET_POLICY_CHANGE = NO
NEW_SHADOW = NO
```

## 2026-09-20 — Track D EPLR failure-attribution result

```text
PREREG_COMMIT = 29e1329e84c7028ed8c9ffdeb78221e65f00c8d9
SCORER_COMMIT = 738b9d537755736acf988bd4fdfe88ed7b99f2f2
OBSERVED_AT = 2026-09-20T05:13:57Z
ROWS = 10
WINNER_CONTROLS = 4
REPAIR_LATE_OR_TIGHT_EXECUTION = 1
UNRESOLVED_DIRECTION_OR_EXECUTION = 4
AMBIGUOUS_NO_DECISION = 1
STOP_COMPLETE_48H_WINDOW = 0
DIRECTION_FAILURE_CANDIDATE = 0
SKL_STOP_TO_ORIGINAL_TP1_MIN = 975
SKL_POST_STOP_MFE_PCT = 39.950372
PRODUCTION_PROMOTION = NO
RUNTIME_DEPLOY = NO
SCORE_DATASET_SHA = fcc35aa66c3d5067fa1993904f5428ce2c9a04ea96cb52c26f1d311837d59dcd
SCORE_FIXTURE_SHA = d242409a94a98e4f675017e6637275bc32c9ea78407d16e90b995fd4e62bb6ac
```

## 2026-09-20 — Track D EPLR failure-attribution freeze

```text
MODEL = SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1_PREREGISTER
COHORT = 10 exact planner-admissible EPLR plans
POST_STOP_LOOKAHEAD_HOURS = 48
DIRECTION_RECOVERY_FLOOR_PCT = 2
EARLY_SETUP_V1_1_HISTORICAL_BACKFILL = NO
OUTCOME_SOURCE_READ = NO
MARKET_OUTCOME_READ = NO
PREREG_DATASET_SHA = 222bd67d91ed708a720e771969f75c5a4c8eecbf87cd5be55a06e46ba8058d61
PREREG_FIXTURE_SHA = 4846621744d6ce43d721ff52b81c89f44155449bcbc8f72252901cffea261ddd
```

## 2026-09-20 — Track C exact EPLR settlement

```text
PREREG_COMMIT = 38a7b161954b22451e9a21182acc30238930e0a8
EPLR_IDENTITY_COVERAGE = 37/37
MARKET_FETCH_ERRORS = 0
HORIZON_COMPLETE = 26
HORIZON_OPEN = 11
PLANNER_ADMISSIBLE = 10
ADMISSIBLE_TP1_FIRST = 4
ADMISSIBLE_STOP_FIRST = 5
ADMISSIBLE_AMBIGUOUS_ENTRY_INVALIDATION = 1
ADMISSIBLE_DECISIVE = 9
ADMISSIBLE_TP1_RATE_PCT = 44.444444
LEGACY_EPL_OUTCOME_REUSE = NO
DETECTION_MOVEMENT_REUSE = NO
PRODUCTION_PROMOTION = NO
RUNTIME_DEPLOY = NO
SCORE_DATASET_SHA = 4996e33294fcd573fbb548d5bc94d178d4f7825ba32c4fdec889ddc4d92da160
SCORE_FIXTURE_SHA = fb20b4133c31d929cc6b18904923e4067605aaf2a501e19194a3f75463c37f64
```

## 2026-09-20 — Track C EPLR pre-outcome freeze

```text
MODEL = SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1_PREREGISTER
PLANNER_ROWS = 37
UNIQUE_EPLR = 37
PLANNER_FILE_PARITY = 37/37
PLAN_SHA_PARITY = 37/37
PLANNER_ADMISSIBLE = 10
DIAGNOSTIC_ONLY = 27
OUTCOME_SOURCE_READ = NO
MARKET_OUTCOME_READ = NO
RUNTIME_MUTATION = NO
PREREG_DATASET_SHA = dea3dcf10b56c6e3c8b4bfa596a9844c961a3b3fb9529514dd497a9fe982e0f8
PREREG_FIXTURE_SHA = b88e2924c48dbe71ff49c79f7aec805fec1faf6ce2c3b73ba1fb8223f9c8c1e9
```

## 2026-09-20 — Track B score closeout

```text
MODEL = SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_SCORE
PREREG_COMMIT = fd61d180c9f2d725b7bb6dea3717571475d392bf
ELIGIBLE_ROWS = 77
DEV_BASELINE_TP1 = 20.833333%
HOLDOUT_BASELINE_TP1 = 19.230769%
PROFILE = HTF_SETUP_THEN_LTF_REACCEL
PROFILE_DEV_TP1 = 25.000000%
PROFILE_DEV_UPLIFT = +4.166667pp
PROFILE_HOLDOUT_TP1 = 26.923077%
PROFILE_HOLDOUT_UPLIFT = +7.692308pp
PROFILE_PASS = NO
PROFILE_BLOCKER_PROMOTED = 0
P3_IMPLEMENTATION_ALLOWED = NO
RUNTIME_DEPLOY = NO
SCORE_DATASET_SHA = 013bbaa47ccad31dcdcd79f3e03822e3968e8af070f34464b142c53ab2e83fd5
SCORE_FIXTURE_SHA = b3bd65f2f2911b6ed320604fcaec640f25a3d354dd5a1e6e85a58b0c67dcefb5
```

## 2026-09-20 — Track B preregistration

```text
MODEL = SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_PREREGISTER
V31_GENERATIONS = 163
V31_FULL_PLAN_PASS = 139
STRUCTURE_AVAILABLE = 116
STRICT_CAUSAL_ELIGIBLE = 77
DEVELOPMENT = 24
HOLDOUT = 53
SCORABLE_PROFILE = HTF_SETUP_THEN_LTF_REACCEL
SCORABLE_PROFILE_DEV = 12
SCORABLE_PROFILE_HOLDOUT = 26
OUTCOME_SOURCE_READ = NO
RUNTIME_MUTATION = NO
PREREG_DATASET_SHA = 3b6e1d0e19b2370272a799cb95ccb8e9eedbaf4ef18fa03f5199b0948abd3cbc
PREREG_FIXTURE_SHA = f436d35b7a84ac15a81285598ef1b85b2af4d49476ac2a00ad5daaea7fa1d8de
```

## 2026-09-20 — Deploy closeout: Macro Target Tick Ceiling V1

```text
CODE_PR                  = 152
CODE_MERGE_SHA           = 80aef864256ddc87399c9ff0414669d1d7ca4a28
RUNTIME_SOURCE_SHA       = a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0
RUNTIME_HASH_PARITY      = PASS
NATURAL_CYCLE            = PASS
NATURAL_EXIT_STATUS      = 0
NATURAL_ERRORS           = 0
NATURAL_SIGNAL_COUNT     = 373
SERVICE_RESTART          = NO
RUNTIME_DEPLOY           = YES
LIVE_ORDER_CHANGE        = NO
BE_CHANGE                = NO
DEPLOY_RECEIPT_SHA       = 3f9d714af6e9719c0ad3975f3df2ea65b36c2c6665236ebdc91d33eb2749b979
```

## 2026-09-20 — Macro Target Tick Ceiling V1

```text
MODEL                         = SPOT_V4_MACRO_TARGET_GEOMETRY_RECONCILIATION_V1
CURRENT_POLICY                = 2.1.0
FUTURE_STRATEGY_VERSION       = 1.2.1-paper

MACRO_FROZEN_ROWS             = 209
LEGACY_POLICY_ROWS            = 46
CURRENT_POLICY_ROWS           = 163
RAW_CONTRACT_PASS             = 163/163
TARGET_FLOOR_PASS             = 3/163
TARGET_MIN_CEIL_PASS          = 163/163
ENTRY_UNCHANGED               = 163/163
STOP_UNCHANGED                = 163/163
TARGET_DELTA                  = <=1_TICK

V32_DEFECT_RECONCILIATION     = 43 + 3 + 160 = 206
HISTORICAL_SIGNAL_REWRITE     = NO
CONTINUATION_CHANGE           = NO
ROOM_POLICY_CHANGE            = NO
LIVE_ORDER_CHANGE             = NO
BE_CHANGE                     = NO

DATASET_SHA = 3f8c36ec7854f4e89d21d4394cd8bc1713ed5efa82b665aa7dcb1b042030426b
```

## 2026-09-20 — P2 V3.2 Outcome Join + Failure Decomposition

```text
MODEL                         = SPOT_V4_P2_V3_2_OWNER_AWARE_OUTCOME_FAILURE_DECOMPOSITION_V1
AUTHORITY                     = RESEARCH_ONLY
V31_FEATURE_RECOMPUTED        = NO
V31_INDEPENDENCE_UNITS        = 957

OWNER_PLANS                   = 409
EXACT_FULL_PLAN_OUTCOME       = 372
NO_EXACT_PLAN_OUTCOME         = 37
MOVEMENT_OUTCOME_JOIN         = 794
MOVEMENT_COMPLETE_24H         = 694
MOVEMENT_WAIT_HORIZON         = 100
P0_RECOVERY_JOIN              = 99

GOOD                          = 39
TARGET_GEOMETRY_DEFECT        = 230
INVALIDATION_GEOMETRY_DEFECT  = 0
ENTRY_GEOMETRY_DEFECT         = 7
ALT_PROFILE                   = 0
MANAGEMENT_PROFILE_PRIMARY    = 0
PROFILE_BLOCKER               = 0
UNRESOLVED                    = 133
MANAGEMENT_PROFILE_CANDIDATE  = 13

CONTINUATION_GOOD             = 38/163
CONTINUATION_TARGET_DEFECT    = 24/163
CONTINUATION_ENTRY_CANDIDATE  = 7/163
MACRO_TARGET_DEFECT           = 206/209
MATRIX_EXACT_EPLR_OUTCOME     = 0/37

DATASET_SHA                   = 853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e
RUNTIME_MUTATION              = NO
P3_IMPLEMENTATION_ALLOWED     = NO
```

## 2026-09-20 — P2 V3.1 Point-in-Time Dataset Freeze

```text
MODEL                           = SPOT_V4_P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_FULL_PLAN_DATASET_V1
AUTHORITY                       = RESEARCH_ONLY
FREEZE_AT                       = 2026-09-20T02:29:26Z
INDEPENDENCE_UNITS              = 957
DETECTION_CLUSTERS              = 794
CONTINUATION_GENERATIONS        = 163

MACRO_CONTEXT_EXACT_JOIN        = 767/794
OWNER_REGISTRATIONS             = 165
OWNER_STRUCTURE_SIGNALS         = 85
CONTINUATION_STRUCTURE          = 116/163
P3P4_ROUTES                     = 144
P3P4_PLANNERS                   = 37
FINAL_CONTRACT_LINKS            = 5

PLAN_PASS_CONTINUATION          = 139/163
PLAN_PASS_MACRO_SCALP           = 3/209
PLAN_PASS_MATRIX_PLANNER        = 37/37
OUTCOME_SOURCE_READ             = NO
POST_DECISION_FILL_IN_FEATURES  = NO

MATRIX_SOURCE_PROVENANCE        = RESTORED_BYTE_IDENTICAL
MATRIX_MODULE_SHA               = f1f261e15b4b7326bd3c2164d6e124145302f0089a73429e0ecef9c47c3e8e2c
MATRIX_RUNNER_SHA               = afc295da4d29c0ce4f1a08e83765bf27f8781470fa41fdd4ac0b295acf1f7105

DATASET_SHA                     = 21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee
RUNTIME_MUTATION                = NO
P3_IMPLEMENTATION_ALLOWED       = NO
```

## 2026-09-20 — Research manifest: Global Signal Inventory + Full-Plan Integrity Audit V1

```text
MODEL                            = SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1
AUTHORITY                        = RESEARCH_ONLY
CANONICAL_MSP_SIGNALS            = 370
CONTINUATION_V4                  = 161
MACRO_SCALP_V1                   = 209
MSP_FULL_PLAN_PASS               = 167
MSP_FULL_PLAN_DEFECT             = 203

STRATEGY_MATRIX_CELLS            = 14
STRATEGY_MATRIX_BUY_ALL          = 791
P3P4_ROUTES                      = 144
P3P4_PLANNER_ARTIFACTS           = 37
P3P4_PLANNER_FULL_PLAN_PASS      = 37/37
P3P4_REVIEWABLE                  = 10
P3P4_REVIEWABLE_FULL_PLAN_PASS   = 10/10
FINAL_CONTRACT_V2                = 5
FINAL_CONTRACT_FULL_PLAN_PASS    = 5/5

CROSS_LAYER_DEDUP_REQUIRED       = YES
MATRIX_HIT_RATE_IS_TRADE_WR      = NO
PLAN_DEFECT_IS_GLOBAL_BLOCKER    = NO
P3_IMPLEMENTATION_ALLOWED        = NO
RUNTIME_MUTATION                 = NO
```

## 2026-09-20 — P2 Target Geometry Correction V1

```text
CHANGE_ID                    = P2_TARGET_GEOMETRY_CORRECTION_V1
PLAN                         = Correct successor target/outcome scoring
SECTOR_OWNER                 = Entry + Target/Exit research
CHANGE_TYPE                  = PATCH research-integrity repair
CANONICAL_BEHAVIOR_CHANGE    = NO
DIRECTLY_AFFECTED            = replay scoring + P2 evidence
INDIRECTLY_AFFECTED          = P2 promotion decision
EXPLICITLY_UNCHANGED         = runtime strategy, READY, Telegram, BE, orders
INPUT_CONTRACT_CHANGE        = NO
OUTPUT_CONTRACT_CHANGE       = YES research scoring evidence
RESEARCH_EVIDENCE            = development + frozen holdout + forward
HOLDOUT                      = corrected 0/3 TP1
FORWARD_VALIDATION           = corrected 2/5 TP1
REPLACED_RULE                = baseline TP scoring of successor entry
RETIRED_COMPONENTS           = none
ROLLBACK_TARGET              = research-only; no runtime deploy
DEPLOY_SHA                   = N/A
RUNTIME_PARITY               = unchanged
DOCUMENTATION_UPDATED        = YES

SUCCESSOR_TP1                = max(4%,2R) FROM ACTUAL SUCCESSOR ENTRY
CUMULATIVE_INDEPENDENT_N     = 8
CUMULATIVE_TP1               = 2/8 = 25%
CUMULATIVE_RETENTION         = 2/5 = 40%
P2_PROFILE_CANDIDATE         = INVALIDATED
P3_IMPLEMENTATION_ALLOWED    = NO
```

# BOTTRADE-SPOT Release Manifest

This file records **release/operational state only**. It is not a trading-rule authority.

Canonical rule definitions: [docs/canonical/](docs/canonical/README.md)

## Current operational baseline

```text
STRATEGY_VERSION = 4.0.0-rc1-paper
ACTIVE_RUNTIME   = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE   = PAPER_ONLY
LIVE_TRADING     = false
BLOCK_LIVE_ORDER = true
CANONICAL_READY_OWNER = V4 RC1 PAPER PATH
```

## Pre-gate source package — SOP V1.2 / Telegram V2 / Report V1

```text
PACKAGE                      = PRE_GATE_SOP_V1_2_TELEGRAM_V2_REPORT_V1
STATUS                       = SOURCE_MERGED_VALIDATED_NOT_DEPLOYED

SOURCE_MERGE_SHA             = 22f5fafcbb18bad6e5f557fa9e4bfbca6c1c038c\n\nSOP_ANALYSIS_PACKET_V1_2     = IMPLEMENTED_VALIDATED
TELEGRAM_PRESENTATION_V2     = IMPLEMENTED_VALIDATED
SIGNAL_PERFORMANCE_REPORT_V1 = IMPLEMENTED_VALIDATED

UNIT_REGRESSION              = 24/24 PASS
HISTORICAL_PACKET_PAIRS      = 28
HISTORICAL_ERRORS            = 0

RUNTIME_MUTATION             = NO
SERVICE_RESTART              = NO
SYSTEMD_TIMER_CHANGE         = NO
TELEGRAM_SEND                = NO
MAJOR_MOVER_PUBLIC_RETIRE    = NOT_YET
REPORT_TIMER_ACTIVATION      = NOT_YET

P2_OUTCOME_READ              = NO
P2_ARTIFACT_MUTATION         = NO
A5_3_BACKFILL                = NO
DEPLOYED                     = NO
FORWARD_CONTINUATION_VERIFIED= NO
A5_3_STATUS                  = PASS_NATURAL_FORWARD_EVIDENCE_N1
```

Deployment and public-route activation are intentionally deferred until the P2 transaction is legally finalized.

## A5.3 Causal Market Context Forward Evidence

```text
RELEASE                     = A5_3_CAUSAL_MARKET_CONTEXT_FORWARD_EVIDENCE
FINAL_STATUS                = PASS_NATURAL_FORWARD_EVIDENCE_N1

NATURAL_CONTINUATION_N      = 1
CAUSAL_JOIN_RATE            = 1/1 = 100%
RETROSPECTIVE_JOIN          = 0
POST_DECISION_CONTEXT_READ  = 0
TARGET_PARITY               = PASS

RUNTIME_MUTATION            = NO
HISTORICAL_BACKFILL         = NO
P2_OUTCOME_READ             = NO
P2_ARTIFACT_MUTATION        = NO
```

Detailed evidence: `docs/releases/A5_3_CAUSAL_MARKET_CONTEXT_FORWARD_EVIDENCE.md`.

## A5.2 Source-Neutral Causal Market Context V1

```text
RELEASE                     = A5_2_CAUSAL_MARKET_CONTEXT_V1
FINAL_STATUS                = PASS_A5_2_DEPLOYED
CANONICAL_BEHAVIOR_CHANGE   = NO
IMPLEMENTATION_PR           = 140
IMPLEMENTATION_MERGE_SHA    = 176e21f7496b3ab39b3eec7a9ddfb4d7fd3a9444
RUNTIME_GIT_PARITY          = PASS
SERVICE_RESTART             = NO
SYSTEMD_TIMER_ADDED         = NO
SPOT_TIMER_COUNT            = 12

MARKET_CONTEXT_CONTRACT     = 1.1.0
DATA_CONTRACT               = 1.3.0

CONTINUATION_IDENTITY       = generation_id
MACRO_SCALP_IDENTITY        = detection_id
CAPTURE_BOUNDARY            = BEFORE_IMMUTABLE_DECISION_SNAPSHOT_FREEZE
RETROSPECTIVE_JOIN          = FORBIDDEN
FUTURE_SOURCE_READ          = FORBIDDEN
OUTCOME_SOURCE_READ         = FORBIDDEN
HISTORICAL_BACKFILL         = NO

READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
TELEGRAM_MUTATION           = NO
LIVE_ORDER_MUTATION         = NO
P2_OUTCOME_READ             = NO
```

Detailed release: `docs/releases/A5_2_CAUSAL_MARKET_CONTEXT_V1.md`.

## SOP Analysis Packet V1.1

```text
RELEASE                     = SOP_ANALYSIS_PACKET_V1_1
FINAL_STATUS                = PASS_SOP_ANALYSIS_PACKET_V1_1_DEPLOYED
IMPLEMENTATION_PR           = 137
IMPLEMENTATION_MERGE_SHA    = 1564d35979abc2191f099f9c9a2a8ead5f7d16f0

RUNTIME_GIT_PARITY          = PASS
SYSTEMD_TIMER_ADDED         = NO
SERVICE_RESTART             = NO
SPOT_TIMER_COUNT            = 12

CANONICAL_BEHAVIOR_CHANGE   = NO
READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
PROFILE_MUTATION            = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ             = NO
LIVE_ORDER_MUTATION         = NO
BE_AUTHORITY_MUTATION       = NO

MSP_DECISION_USES_LIFECYCLE_SOURCE = NO
DECISION_OUTCOME_LEAKAGE    = 0
TARGET_AUTHORITY_PARITY     = PASS
PACKET_IS_REPRODUCIBLE      = PASS
NATURAL_MSP_SNAPSHOT_AT_CLOSEOUT = 11
NATURAL_SAMPLE_STATUS       = PASS_NATURAL_FORWARD_EVIDENCE
```

V1.1 adds prospective immutable MSP decision snapshots and source-neutral authoritative READY normalization. Historical MSP lifecycle rows are not backfilled.

Detailed closeout: `docs/releases/SOP_ANALYSIS_PACKET_V1_1.md`.
## SOP Analysis Packet V1

```text
RELEASE                     = SOP_ANALYSIS_PACKET_V1
FINAL_STATUS                = PASS_SOP_ANALYSIS_PACKET_V1
IMPLEMENTATION_PR           = 135
IMPLEMENTATION_MERGE_SHA    = 4840b458ababd0d34efe13a793d2c60a317bb024

RUNTIME_PATH                = /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_analysis_packet_v1.py
RUNTIME_GIT_PARITY          = PASS
SYSTEMD_TIMER_ADDED         = NO
SPOT_TIMER_COUNT            = 12

CANONICAL_BEHAVIOR_CHANGE   = NO
READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
PROFILE_MUTATION            = NO
ENTRY_MUTATION              = NO
QUALIFICATION_MUTATION      = NO
TARGET_MUTATION             = NO
P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ             = NO
LIVE_ORDER_MUTATION         = NO
BE_AUTHORITY_MUTATION       = NO

PACKET_IS_REPRODUCIBLE      = PASS
DECISION_OUTCOME_LEAKAGE    = 0
```

V1 is an on-demand read-only exporter. Decision and monitoring namespaces are
physically separated; missing optional telemetry remains explicit
`null/NOT_AVAILABLE`. No new Binance fetch, service or timer is introduced.

Detailed closeout: `docs/releases/SOP_ANALYSIS_PACKET_V1.md`.

## P0 Runtime Component Consolidation V1

```text
RELEASE                    = P0_RUNTIME_COMPONENT_CONSOLIDATION_V1
FINAL_STATUS               = PASS_P0_RUNTIME_CONSOLIDATION
P0_PLAN_MERGE_SHA          = d303a356996d9a13fb0c88b2e1b869de3f678bbe

SPOT_TIMER_COUNT_BEFORE    = 21
SPOT_TIMER_COUNT_AFTER     = 12
RETIRED_TIMER_COUNT        = 9
KEEP_TIMER_COUNT           = 12

CANONICAL_OWNER_CHANGED    = NO
STRATEGY_LOGIC_CHANGED     = NO
PROFILE_LOGIC_CHANGED      = NO
ENTRY_LOGIC_CHANGED        = NO
READY_LOGIC_CHANGED        = NO
TELEGRAM_LOGIC_CHANGED     = NO
P2_FROZEN_COHORT_MUTATED   = NO

LIVE_TRADING               = FALSE
BLOCK_LIVE_ORDER           = TRUE
ORPHAN_TIMER_COUNT         = 0
DUPLICATE_AUTHORITY_COUNT  = 0
GIT_RUNTIME_PARITY         = PASS
```

P0 retired only superseded/orphan research scheduling. Unit definitions, source, historical evidence, state and ledgers were preserved. Runtime receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/p0_runtime_component_consolidation_v1/runtime_receipt.json`

Detailed closeout: `docs/releases/P0_RUNTIME_COMPONENT_CONSOLIDATION_V1.md`.

## G0 Canonical Governance V1

```text
RELEASE                  = G0_CANONICAL_GOVERNANCE_V1
FINAL_STATUS             = PASS_G0_COMPLETE
IMPLEMENTATION_PR        = 131
IMPLEMENTATION_MERGE_SHA = 908271ffc9d8723381871316243a4afa2cdebf15
CANONICAL_GOVERNANCE_CI  = PASS
DOCUMENTATION_SYNC_CI    = PASS

CHANGE_TYPE               = DOCUMENTATION_GOVERNANCE
TRADING_BEHAVIOR_CHANGE   = NO
STRATEGY_CHANGE           = NO
READY_CHANGE              = NO
TELEGRAM_BEHAVIOR_CHANGE  = NO
PAPER_EXECUTION_CHANGE    = NO
LIVE_ORDER_CHANGE         = NO
BE_AUTHORITY_CHANGE       = NO
COHORT_RESET              = NO
RUNTIME_DEPLOY_REQUIRED   = NO
RUNTIME_G0_MUTATION       = NONE
```

## Deployment semantics

A future runtime-affecting release must record:

```text
REVIEWED_GIT_SHA
DEPLOYED_GIT_SHA
RUNTIME_HASH_PARITY
DEPLOYMENT_RECEIPT
ROLLBACK_TARGET
COHORT/WATERMARK IMPACT
```

Never infer deployment from repository HEAD.

## History

Chronology remains in `CHANGELOG.md` and feature/release documents. Pre-G0 top-level history is preserved in Git and indexed by `docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md`.


## SonarV2 / CoinSonar V2 Presentation Cutover

~~~text
RELEASE                       = SPOT_V4_SONAR_V2_COINSONAR_V1
STATUS                        = IMPLEMENTED_PENDING_ROOT_CUTOVER
CHANGE_TYPE                   = PRESENTATION_ONLY_CUTOVER
CANONICAL_BEHAVIOR_CHANGE     = NO
SOURCE_MODEL                  = SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1
SOURCE_SCHEMA                 = 1.1.0
WEB_MODEL                     = SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1
WEB_SCHEMA                    = 1.1.0
PRIMARY_ROUTE                 = /sonar-v2
LEGACY_ALIAS                  = /live-v2
COINSONAR_SOURCE              = COINSONAR_V2
COINSONAR_FAMILY              = MICRO_ACCELERATION
EXACT_SHA_REQUIRED            = YES
SELF_BLOB_VERIFY              = YES
STAGE_PARITY                  = REQUIRED
RELEASE_PARITY                = REQUIRED
HTTP_ACCEPTANCE               = REQUIRED
ROLLBACK_SCRIPT               = REQUIRED
FRESH_ROTATION_WEB_RESTART    = YES
UNIFIED_BS_RESTART            = NO
SIGNAL_DEV_RESTART            = NO
NEW_SCHEDULER                 = NO
READY_CHANGE                  = NO
PAPER_CHANGE                  = NO
TELEGRAM_CHANGE               = NO
BE_CHANGE                     = NO
LIVE_ORDER_CHANGE             = NO
~~~

Detailed release: docs/releases/SPOT_V4_SONAR_V2_COINSONAR_V1.md.

SonarV2 / CoinSonar V2 cutover hardening: STAGE_PATH_BOUNDED_VARIABLES = PASS; REGRESSION_TEST = ADDED; CANONICAL_BEHAVIOR_CHANGE = NO.

SonarV2 cutover hardening: HTTP_ACCEPTANCE_DIR = DEPLOY_RECEIPT_SCOPED; FIXED_TMP_FILENAMES = NO; PROTECTED_REGULAR_COLLISION = AVOIDED; CANONICAL_BEHAVIOR_CHANGE = NO.


## Research storage retention V1 — 2026-10-02

```text
owner timer      = spot-v4-storage-housekeeping.timer
new timer        = NO
runtime script   = scripts/spot_v4_research_storage_retention_v1.py
root wrapper     = deploy/spot_v4_storage_housekeeping_v2
archive root     = /mnt/spot/backup/evidence/spot_v4_research_retention_v1
FAST rotate      = >= 512 MiB
stale log guard  = >= 64 MiB AND >= 7d AND not open
archive expiry   = NONE
A2 guard         = unchanged 120 GiB
decision authority = NONE
```


### Storage-housekeeping timer recurrence repair

```text
timer owner       = spot-v4-storage-housekeeping.timer
service owner     = spot-v4-storage-housekeeping.service
first trigger     = OnActiveSec=10min
repeat trigger    = OnUnitInactiveSec=1h
new scheduler     = NO
trading authority = NONE
```


### Research storage retention V1 production provenance

```text
implementation SHA  = cdab0779c1ea9aa890f711c79e3521192bce8c4a
timer repair SHA    = 09cef8d298f42091d06717b50a6141f4091d4f36

archive integrity   = 5/5 PASS
natural timer fire  = 2026-10-02 02:04:02 CEST
next timer fire     = 2026-10-02 03:04:02 CEST
timer state         = enabled / active / waiting

evidence registry   = 14 FRESH / 0 STALE / 0 BROKEN
A2                  = FRESH / 1236 rows
free disk           ~= 224.67 GiB

new scheduler       = NO
A2 guard change     = NO
decision authority  = NONE
```


## 2026-10-02 — P6 A2 Current NAV contract v1.1

```text
CHANGE_ID = SPOT_V4_P6_A2_LD_SIMPLE_EARN_RECONCILIATION_V1
MODEL = SPOT_V4_BINANCE_ACCOUNT_CURRENT_SNAPSHOT_V1
SCHEMA = 1.1.0
CANONICAL_BEHAVIOR_CHANGE = YES

canonical contract:
docs/canonical/DATA_CONTRACTS.md

change:
- current Spot balance source remains read-only
- Simple Earn Flexible Position becomes an additional read-only current-value source
- LD-prefixed rows are not prefix-stripped heuristically
- matched LD receipt rows are excluded from Spot NAV
- authoritative Flexible Earn underlying totalAmount is valued separately
- combined account NAV is Spot NAV + Flexible Earn NAV

unchanged:
- BS authority
- READY/PAPER/Telegram
- BE/LIVE execution
- order/cancel/transfer/withdraw
- A3 historical ledger
```


## 2026-10-03 — P6 A3.1 Cashflow Ledger V1

CHANGE_ID = SPOT_V4_P6_A3_1_CASHFLOW_LEDGER_V1
MODEL = SPOT_V4_BINANCE_ACCOUNT_CASHFLOW_LEDGER_V1
SCHEMA = 1.0.0
CANONICAL_BEHAVIOR_CHANGE = YES_ACCOUNT_OBSERVABILITY

canonical contract:
docs/canonical/DATA_CONTRACTS.md

scope:
- read-only deposit history
- read-only withdrawal history
- read-only Spot-adjacent universal transfer history
- A1 permission recheck
- idempotent normalized event ledger

not included:
- Spot fills/trades (A3.2)
- realized PnL
- A4 reconciliation
- any account mutation

## 2026-10-04 — Weekly Macro M5 presentation root-cutover handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M5_ROOT_CUTOVER_HANDOFF
SOURCE_FEATURE_PR = #768
CUTOVER_SCRIPT = deploy/weekly_macro_m5/cutover.sh
CUTOVER_STATUS = PENDING_OPERATOR_ROOT_COMMAND
ROOT_REQUIRED = YES
EXACT_SHA_REQUIRED = YES
FULL_SPOT_V4_WEB_PARITY = REQUIRED
ATOMIC_PRESENTATION_SWITCH = YES
AUTO_ROLLBACK = YES
ONLY_SERVICE_RESTART = fresh-rotation-web.service
UNIFIED_BS_RESTART = NO
CUSTOM_SIGNAL_RESTART = NO
NEW_SCHEDULER = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
CURRENT_PRODUCTION_PRESENTATION = 1275ae8355685e323587f45508fb8a345393a3c1


### Weekly Macro M5 root safe-directory repair

ROOT_CUTOVER_FAILURE = GIT_DUBIOUS_OWNERSHIP_PRECUTOVER
FAILED_ATTEMPT_RUNTIME_MUTATION = NO
SAFE_DIRECTORY_MODE = PROCESS_LOCAL_EXACT_WORKTREE
ROOT_GLOBAL_GIT_CONFIG_CHANGE = NO
EXACT_SHA_GUARD = PRESERVED
DIRTY_SOURCE_GUARD = PRESERVED
CUTOVER_STATUS = PENDING_OPERATOR_ROOT_COMMAND

### Weekly Macro M5 final production acceptance

DEPLOY_SHA = 75b2bfeee85c3f93c075461abb40e752cf696e41
PRESENTATION_CURRENT = 75b2bfeee85c3f93c075461abb40e752cf696e41
PRESENTATION_HASH_PARITY = 40/40 PASS
READ_ONLY_M5_PREFLIGHT = PASS
M5_STATIC_CONTRACT = PASS
WEB_SERVICE = active / success / exit 0
UNIFIED_BS_TIMER = active / enabled
CUSTOM_SIGNAL_TIMER = active / enabled
LEGACY_MACRO_SHADOW = inactive / disabled
CUSTOM_SIGNAL_RELEASE_UNCHANGED = YES
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M5_PRESENTATION_CUTOVER

## 2026-10-04 — Weekly Macro M6 Alert Context cutover handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M6_ALERT_CONTEXT_V1
RUNTIME_OWNER = spot-v4-custom-signal-v1.timer/service
CUTOVER_SCRIPT = deploy/weekly_macro_m6/cutover.sh
CUTOVER_STATUS = PENDING_OPERATOR_ROOT_COMMAND
ROOT_REQUIRED = YES
EXACT_SHA_REQUIRED = YES
CUSTOM_SIGNAL_RELEASE_FILES = 2
NATURAL_TIMER_ACCEPTANCE = REQUIRED
SERVICE_RESTART = NO
SECOND_ALERT_ENGINE = NO
NEW_SERVICE = NO
NEW_TIMER = NO
MACRO_TRIGGER_AUTHORITY = NONE
CUSTOM_SIGNAL_EVENT_TEXT_CHANGE = YES
CANONICAL_TELEGRAM_SIGNAL_MUTATION = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO

### Weekly Macro M6 final production acceptance

DEPLOY_SHA = 2a88fec1b6ac917894eff4cc309777bcb1251a17
CUSTOM_SIGNAL_CURRENT = 2a88fec1b6ac917894eff4cc309777bcb1251a17
CUSTOM_SIGNAL_HASH_PARITY = 2/2 PASS
READ_ONLY_M6_PREFLIGHT = PASS
NATURAL_M6_ACCEPTANCE = PASS
CUSTOM_SIGNAL_SERVICE = success / exit 0
CUSTOM_SIGNAL_TIMER = active / enabled
UNIFIED_BS_TIMER = active / enabled
LEGACY_MACRO_SHADOW = inactive / disabled
SECOND_ALERT_ENGINE = NO
MACRO_TRIGGER_AUTHORITY = NONE
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M6_ALERT_CONTEXT_CUTOVER

## 2026-10-04 — Weekly Macro M7 revision/reforecast source handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M7_REVISION_REFORECAST_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_revision_v1.py, screener_v33/spot_v4/current_macro_context_v1.py, scripts/spot_v4_macro_revision_v1.py
CURRENT_MACRO_CONTEXT_SCHEMA = 1.1.0
REVISION_CHAIN = IMMUTABLE
ACTIVE_POINTER = macro_revision_active.json
PRODUCTION_REVISION_ACTIVATION = NO
NEW_SERVICE = NO
NEW_TIMER = NO
NEW_ALERT_ENGINE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = PENDING

### Weekly Macro M7 final controlled deployment

DEPLOY_SHA = ebf6c3bb86dc9482f643787ea9a6423e685dd4f2
RUNTIME_PARITY = 3/3 PASS
CURRENT_MACRO_CONTEXT_SCHEMA = 1.1.0
ISOLATED_REVISION_CHAIN = PASS
NATURAL_UMC_CYCLE = PASS
PRODUCTION_BASELINE_ACTIVE = NO
PRODUCTION_REVISION_ACTIVE = NO
NEW_SERVICE = NO
NEW_TIMER = NO
SERVICE_RESTART = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M7_CONTROLLED_DEPLOY

## 2026-10-04 — Weekly Macro M8 accuracy-audit source handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M8_ACCURACY_AUDIT_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_accuracy_audit_v1.py, scripts/spot_v4_macro_accuracy_audit_v1.py
AUDIT_MODEL = SPOT_V4_MACRO_ACCURACY_AUDIT_V1
POST_WEEK_ONLY = YES
SEPARATED_METRICS = YES
COMBINED_OVERALL_SCORE = FORBIDDEN
HINDSIGHT_REWRITING = 0
PRODUCTION_AUDIT_PUBLICATION = NO
NEW_SERVICE = NO
NEW_TIMER = NO
NEW_ALERT_ENGINE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = PENDING

### Weekly Macro M8 final controlled deployment

DEPLOY_SHA = 61164a8d89b56ef2d03f57a1222ab00fd5e32f23
RUNTIME_PARITY = 2/2 PASS
ISOLATED_ACCURACY_AUDIT = PASS
PRODUCTION_BASELINE_ACTIVE = NO
PRODUCTION_ACCURACY_AUDIT_PUBLISHED = NO
SEPARATED_METRICS = YES
COMBINED_OVERALL_ACCURACY_SCORE = FORBIDDEN
HINDSIGHT_REWRITING = 0
NEW_SERVICE = NO
NEW_TIMER = NO
NEW_ALERT_ENGINE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M8_CONTROLLED_DEPLOY

## 2026-10-04 — Weekly Macro M9A orchestrator-core handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9A_ORCHESTRATOR_CORE_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_automation_v1.py, scripts/spot_v4_macro_automation_v1.py, scripts/spot_v4_strategy_matrix_shadow_v1.py
EXISTING_TIMER_REUSED = spot-v4-unified-bs-v1.timer
FEATURE_FLAGS_DEFAULT_DISABLED = YES
NETWORK_CALLS_IDLE = 0
NEW_SERVICE = NO
NEW_TIMER = NO
NEW_DAEMON = NO
M1_M8_PUBLISH = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = 59cb6fe3aa275fc2c205335f7a97dc0640c03c05
RUNTIME_PARITY = 3/3_PASS
TARGETED_TESTS = 17/17_PASS
RELEVANT_M1_M9A_REGRESSION = 127/127_PASS
NATURAL_UNIFIED_BS_CYCLE = PASS
MACRO_AUTOMATION_STATUS = DISABLED
FINAL_STATUS = PASS_MACRO_M9A_FINAL_DARK_CUTOVER

## 2026-10-04 — Weekly Macro M9A final production closeout

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9A_FINAL_CLOSEOUT
DEPLOY_SHA = 59cb6fe3aa275fc2c205335f7a97dc0640c03c05
RUNTIME_FILES = screener_v33/spot_v4/macro_automation_v1.py, scripts/spot_v4_macro_automation_v1.py, scripts/spot_v4_strategy_matrix_shadow_v1.py
TARGETED_TESTS = 17/17_PASS
RELEVANT_M1_M9A_REGRESSION = 127/127_PASS
STAGE_PARITY = 3/3_PASS
RUNTIME_PARITY = 3/3_PASS
DIRECT_DARK_SMOKE = PASS
NATURAL_UNIFIED_BS_CYCLE = PASS
FEATURE_FLAGS_ENABLED = NO
NETWORK_CALL_COUNT = 0
AUTOMATION_ROOT_CREATED = NO
NEW_SERVICE = NO
NEW_TIMER = NO
SERVICE_RESTART = NO
M1_M8_PUBLISH = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M9A_FINAL_DARK_CUTOVER
NEXT = M9B_WEEKLY_SOURCE_PACKET


## 2026-10-04 — Weekly Macro M9B source-packet handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9B_SOURCE_PACKET_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_weekly_source_packet_v1.py, scripts/spot_v4_macro_weekly_source_packet_v1.py
SOURCE_MODEL = SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1
BTC_COLLECTOR_REUSE = SOP_ANALYSIS_DATA_PACKET_V2
DUPLICATE_BINANCE_COLLECTOR = NO
TARGETED_TESTS = 24/24 PASS
RELEVANT_M1_M9B_REGRESSION = 151/151 PASS
LIVE_BTC_SOURCE_SMOKE = PASS
WEEKLY_BTC_PROBE_SECONDS = 3.72
WEEKLY_BTC_PROBE_MAX_RSS_KB = 33052
NETWORK_CALLS_SPOT = 12
NETWORK_CALLS_USDM = 7
NETWORK_CALLS_COINGECKO = 1
NETWORK_CALLS_OTHER = 0
NEW_SERVICE = NO
NEW_TIMER = NO
M1_PUBLISH = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = f46ee6a2348761c137729c43cb18e29b1236452f

## 2026-10-04 — Weekly Macro M9B final production closeout

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9B_FINAL_CLOSEOUT
DEPLOY_SHA = f46ee6a2348761c137729c43cb18e29b1236452f
RUNTIME_FILES = screener_v33/spot_v4/macro_weekly_source_packet_v1.py, scripts/spot_v4_macro_weekly_source_packet_v1.py
TARGETED_TESTS = 24/24_PASS
RELEVANT_M1_M9B_REGRESSION = 151/151_PASS
STAGE_PARITY = 2/2_PASS
RUNTIME_PARITY = 2/2_PASS
ISOLATED_SOURCE_PACKET_PUBLISH = PASS
LIVE_BTC_REUSE_SMOKE = PASS
PRODUCTION_SOURCE_PACKET_PUBLISHED = NO
PRODUCTION_SOURCE_POINTER_CREATED = NO
FEATURE_FLAGS_ENABLED = NO
DUPLICATE_BINANCE_COLLECTOR = NO
NEW_SERVICE = NO
NEW_TIMER = NO
SERVICE_RESTART = NO
M1_PUBLISH = NO
M1_M8_POINTER_MUTATION = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M9B_DARK_CONTROLLED_DEPLOY
NEXT = M9C_REASONING_BRIDGE


## 2026-10-04 — Weekly Macro M9C reasoning-bridge handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9C_REASONING_BRIDGE_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_reasoning_bridge_v1.py, scripts/spot_v4_macro_reasoning_request_v1.py
REQUEST_MODEL = SPOT_V4_MACRO_REASONING_REQUEST_V1
RESULT_MODEL = SPOT_V4_MACRO_REASONING_RESULT_V1
CANDIDATE_MODEL = SPOT_V4_MACRO_BASELINE_CANDIDATE_V1
TARGETED_TESTS = 31/31 PASS
RELEVANT_M1_M9C_REGRESSION = 182/182 PASS
LOCAL_PROBE_ITERATIONS = 500
LOCAL_PROBE_MS_PER_CYCLE = 0.606333
PROVIDER_NETWORK_CALLS = 0
OPENAI_API_NETWORK_CLIENT = NO
AUTO_PUBLISH = NO
M1_PUBLISH = NO
M1_ACTIVE_POINTER_MUTATION = NO
NEW_SERVICE = NO
NEW_TIMER = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = 3de712f6803594fa384cd7bb6c34a7f7b8d31916

## 2026-10-04 — Weekly Macro M9C final production closeout

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9C_FINAL_CLOSEOUT
DEPLOY_SHA = 3de712f6803594fa384cd7bb6c34a7f7b8d31916
RUNTIME_FILES = screener_v33/spot_v4/macro_reasoning_bridge_v1.py, scripts/spot_v4_macro_reasoning_request_v1.py
TARGETED_TESTS = 31/31_PASS
RELEVANT_M1_M9C_REGRESSION = 182/182_PASS
STAGE_PARITY = 2/2_PASS
RUNTIME_PARITY = 2/2_PASS
ISOLATED_REASONING_BRIDGE = PASS
PROVIDER_NETWORK_CALLS = 0
API_NATIVE_EXECUTION_IN_M9C = NO
PRODUCTION_REASONING_REQUEST_CREATED = NO
PRODUCTION_REASONING_RESULT_CREATED = NO
PRODUCTION_BASELINE_CANDIDATE_CREATED = NO
M1_ACTIVE_POINTER_CREATED = NO
AUTO_PUBLISH = NO
FEATURE_FLAGS_ENABLED = NO
NEW_SERVICE = NO
NEW_TIMER = NO
SERVICE_RESTART = NO
M1_PUBLISH = NO
M1_M8_POINTER_MUTATION = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M9C_DARK_CONTROLLED_DEPLOY
NEXT = M9D_WEEKLY_AUTO_PUBLISH_ACTIVATION_VERIFIER


## 2026-10-04 — Weekly Macro M9D activation-verifier handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9D_ACTIVATION_VERIFIER_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_activation_verifier_v1.py, scripts/spot_v4_macro_activation_verify_v1.py, screener_v33/spot_v4/macro_automation_v1.py
TARGETED_TESTS = 30/30 PASS
RELEVANT_M1_M9D_REGRESSION = 212/212 PASS
DISABLED_TICK_MS = 0.003800
DISABLED_NETWORK_CALLS = 0
M1_PUBLISH_REUSE = YES
REAL_CANARY_EXECUTED = NO
BROAD_AUTO_PUBLISH_UNLOCKED = NO
AUTO_PUBLISH_DEFAULT = OFF
NEW_SERVICE = NO
NEW_TIMER = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = 5a824eb4d170b19fd43be14fdb19429ed0000942

## 2026-10-04 — Weekly Macro M9D dark deployment closeout

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9D_DARK_DEPLOY_CLOSEOUT
DEPLOY_SHA = 5a824eb4d170b19fd43be14fdb19429ed0000942
RUNTIME_FILES = screener_v33/spot_v4/macro_activation_verifier_v1.py, screener_v33/spot_v4/macro_automation_v1.py, scripts/spot_v4_macro_activation_verify_v1.py
TARGETED_TESTS = 30/30_PASS
RELEVANT_M1_M9D_REGRESSION = 212/212_PASS
STAGE_PARITY = 3/3_PASS
RUNTIME_PARITY = 3/3_PASS
NATURAL_UNIFIED_BS_CYCLE = PASS
AUTO_PUBLISH = OFF
REAL_CANARY_EXECUTED = NO
BROAD_AUTO_PUBLISH_UNLOCKED = NO
M1_ACTIVE_POINTER_CREATED = NO
NEW_SERVICE = NO
NEW_TIMER = NO
SERVICE_RESTART = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_MACRO_M9D_DARK_CONTROLLED_DEPLOY_CANARY_PENDING
NEXT = REAL_M9D_WEEKLY_CANARY_THEN_M9E


## 2026-10-05 — Live UI WIB + Macro Compact V1 handoff

CHANGE_ID = SPOT_V4_LIVE_UI_WIB_MACRO_COMPACT_V1
RUNTIME_SCOPE = spot_v4_web presentation release
TARGETED_UI1_TESTS = 7/7_PASS
CURRENT_PRESENTATION_REGRESSION = 48_PASS_1_PREEXISTING_K5_FAIL
NODE_CHECK = PASS
BASH_CUTOVER_CHECK = PASS
OPERATOR_TIMEZONE = Asia/Jakarta
RAW_NEXT_EVENT_ISO_VISIBLE = NO
WEEKLY_REGIME_ARRAY_STRINGIFICATION = NO
API_SCHEMA_CHANGE = NO
NEW_BROWSER_FETCH = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = PENDING


## 2026-10-05 — Live UI WIB + Macro Compact V1 production closeout

CHANGE_ID = SPOT_V4_LIVE_UI_WIB_MACRO_COMPACT_V1_CLOSEOUT
DEPLOY_SHA = 20781e48e9461814fff7513fb2d3c4479aaafe42
PRESENTATION_RELEASE = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/20781e48e9461814fff7513fb2d3c4479aaafe42
STAGE_PARITY = 40/40_PASS
RELEASE_PARITY = 40/40_PASS
PRESENTATION_HASH_PARITY = 40/40_PASS
HTTP_LIVE_ROOT = 200
HTTP_CANDIDATE = 200
HTTP_CUSTOM_SIGNAL_FEED = 200
CUSTOM_SIGNAL_RELEASE_UNCHANGED = YES
UNIFIED_BS_TIMER = ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER = ACTIVE_ENABLED
LEGACY_MACRO_SHADOW_ACTIVE = NO
NEW_BROWSER_FETCH = NO
NEW_SERVICE = NO
NEW_TIMER = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_LIVE_UI_UI1_WIB_MACRO_CUTOVER
NEXT = ARTI_ISTILAH_V2_SECTORIZED


## 2026-10-05 — Live UI Arti Istilah V2 handoff

CHANGE_ID = SPOT_V4_LIVE_UI_GLOSSARY_V2_SECTORIZED
RUNTIME_SCOPE = spot_v4_web presentation release
GLOSSARY_SECTORS = 12
GLOSSARY_TERMS = 124
GLOSSARY_DUPLICATE_TERMS = 0
TARGETED_UI2_TESTS = 8/8_PASS
CURRENT_PRESENTATION_REGRESSION = 56_PASS_1_DESELECTED_KNOWN_STALE_K5
NEW_BROWSER_FETCH = NO
API_SCHEMA_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = 9ebc7c8cb0fad8ce5eddfb3d1644f216f6f45e38
RUNTIME_PARITY = 40/40_PASS
HTTP_ACCEPTANCE = 3/3_PASS
CUSTOM_SIGNAL_RELEASE_UNCHANGED = YES
MACRO_STATUS_AT_VERIFY = AVAILABLE
MACRO_AUTHORITY = NONE
LEGACY_MACRO_SHADOW_ACTIVE = NO
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/ui2_glossary_v2.deploy.receipt.txt
FRIX_RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_LIVE_UI_UI2_GLOSSARY_V2-9ebc7c8c-20261004T182259Z/deploy.receipt.txt
INDEPENDENT_VERIFY = PASS
FINAL_STATUS = PASS_LIVE_UI_UI2_GLOSSARY_V2_CUTOVER

## 2026-10-05 — M9D weekend reconciliation event recovery handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9D_WEEKEND_RECONCILIATION_EVENT_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_event_state_v1.py, scripts/spot_v4_macro_event_state_v1.py
TARGETED_M2_M3_M4_M7_M9D_TESTS = 82/82_PASS
M1_BASELINE_MUTATION = NO
NORMAL_M2_VALIDATION_RELAXED = NO
RECONCILIATION_ONLY_EVENT = YES
OFFICIAL_ACTUAL_REQUIRED = YES
FIRST_OFFICIAL_OBSERVED_TIME_REQUIRED = YES
M2_SCHEMA_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = PENDING


## 2026-10-05 — W41 OPEC official reconciliation event production

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_W41_OPEC_RECONCILIATION_EVENT_PROD
DEPLOY_SHA = 03b3371766b4135a5f1863066fadd3922a09b161
RUNTIME_PARITY = 2/2_PASS
EVENT_STATE_ID = MES-d87e6bff216be48071c6e666
OFFICIAL_ACTUAL_VERIFIED = YES
M1_BASELINE_MUTATION = NO
M3_REACTION_STATUS = WAIT_REACTION_MARKET_OPEN
M7_REVISION_STATUS = NOT_EVALUATED_UNTIL_CAUSAL_REACTION
M9D_CANARY_CLOSEOUT = WAIT_REACTION_MARKET_OPEN
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_W41_OPEC_OFFICIAL_RECONCILIATION_EVENT_WAIT_REACTION


W41_OPEC_NATURAL_UMC_OBSERVED_AT = 2026-10-04T18:58:32.074515Z
W41_OPEC_M4_EVENT_STATE_ID = MES-d87e6bff216be48071c6e666
W41_OPEC_M4_ACTUAL_VERIFIED = YES
W41_OPEC_M4_PATH_STATUS = UNRESOLVED
W41_OPEC_M4_REFORECAST_REQUIRED = False
W41_OPEC_ACCEPTANCE_RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/w41_opec_reconciliation.acceptance.txt


## 2026-10-05 — M9D real-canary final closeout

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9D_REAL_CANARY_FINAL
BASELINE_ID = MW-2026-W41-CANARY-v1
ACTIVATION_ID = MAV-35cd23173d2cb5f5b28053ba
EVENT_STATE_ID = MES-d87e6bff216be48071c6e666
REACTION_SNAPSHOT_ID = MRS-e2f8fcdfa35dd55827f6d3a8
M7_REFORECAST_REQUIRED = False
M7_REVISION_PUBLISHED = NO
VERIFICATION_ID = MAVR-8e1729d2193346bccaf5ebff
M9D_VERIFY_STATUS = PASS_ACTIVATION_VERIFIED
BROAD_AUTO_PUBLISH_UNLOCKED = YES
M9_ENV_FLAGS_ENABLED = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
M9D = COMPLETE
NEXT = M9E_AUTOMATIC_M2
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/m9d.real_canary.final.receipt.txt
FINAL_STATUS = PASS_MACRO_M9D_REAL_CANARY_COMPLETE


## 2026-10-05 — Weekly Macro M9E Automatic M2 handoff

CHANGE_ID = SPOT_V4_WEEKLY_MACRO_M9E_EVENT_DISPATCHER_V1
RUNTIME_FILES = screener_v33/spot_v4/macro_event_dispatcher_v1.py, screener_v33/spot_v4/macro_automation_v1.py
TARGETED_TESTS = 77/77_PASS
RELEVANT_REGRESSION = 124/124_PASS
PRE_T0_NETWORK = NO
WAIT_OFFICIAL = YES
OFFICIAL_ACTUAL_VERIFICATION = YES
BEA_TRADE_ADAPTER = YES
FED_FOMC_MINUTES_ADAPTER = YES
DEFAULT_EVENT_AUTO = OFF
NEW_SERVICE = NO
NEW_TIMER = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
DEPLOY_SHA = PENDING


## 2026-10-06 — PR865 P0 S2 lane-aware invalidation — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_LANE_AWARE_INVALIDATION_S2_V1
STATUS                          = IMPLEMENTED_IN_PR_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
READY_RUNTIME_MUTATION          = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FORWARD_VALIDATION_REQUIRED     = YES
FULL_CAUSAL_REPLAY_REQUIRED     = YES
ROLLBACK_GIT_TARGET             = 5efba6b233c5d6268d8bb408726034b921754763
ENTRY_POLICY_SCHEMA             = 1.1.0
QUALIFICATION_SCHEMA            = 1.3.0
TARGET_EXIT_SCHEMA              = 1.3.0
CANONICAL_READY_SCHEMA          = 2.2.0
INVALIDATION_POLICY             = LANE_AWARE_STRUCTURAL_INVALIDATION_V1
FAST_STRUCTURAL_TF              = 5m|15m
MEDIUM_STRUCTURAL_TF            = 15m|1h
SWING_STRUCTURAL_TF             = 1h|4h
MISSING_LANE_LEGAL_ANCHOR       = WAIT_INVALIDATION_AUTHORITY


## 2026-10-06 — PR865 P0 S3 support-safe stop geometry — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_SUPPORT_SAFE_STOP_S3_V1
STATUS                          = IMPLEMENTED_IN_PR_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
READY_RUNTIME_MUTATION          = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FORWARD_VALIDATION_REQUIRED     = YES
FULL_CAUSAL_REPLAY_REQUIRED     = YES
ROLLBACK_GIT_TARGET             = 9d7ced98111ead8618740a0365ab1b9abd447878
PHASE3_INVALIDATION_SCHEMA      = 1.1.0
PHASE4_GENERATION_SCHEMA        = 1.1.0
ENTRY_POLICY_SCHEMA             = 1.2.0
QUALIFICATION_SCHEMA            = 1.4.0
SUPPORT_SAFETY_POLICY           = FROZEN_SNR_STRUCTURAL_BUFFER_V1
BUFFER_SOURCE                   = EXISTING_SNR_INVALIDATION_BUFFER_ATR_MULT
RLC_OLD_SL                      = 0.5570
RLC_SUPPORT_ZONE                = 0.55489-0.56438
RLC_BUFFERED_15M_INVALIDATION   = 0.54956
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — PR865 P0 S4 active-resistance gate — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_ACTIVE_RESISTANCE_GATE_S4_V1
STATUS                          = IMPLEMENTED_IN_PR_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
READY_RUNTIME_MUTATION          = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FORWARD_VALIDATION_REQUIRED     = YES
FULL_CAUSAL_REPLAY_REQUIRED     = YES
ROLLBACK_GIT_TARGET             = 1798f1d8035dc453cce4540033cba4cacbfb3b82
PHASE3_INVALIDATION_SCHEMA      = 1.2.0
PHASE4_GENERATION_SCHEMA        = 1.2.0
ENTRY_POLICY_SCHEMA             = 1.3.0
QUALIFICATION_SCHEMA            = 1.5.0
ACTIVE_RESISTANCE_POLICY        = CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1
RLC_DECISION_PRICE              = 0.5629
RLC_DECISION_GATE               = PASS
RLC_ADMISSION_PRICE             = 0.5573
RLC_ADMISSION_GATE              = WAIT_INSIDE_ACTIVE_RESISTANCE
RLC_ADMISSION_RESISTANCE_METHOD = ROLE_REVERSAL
RLC_ADMISSION_ROOM_PCT          = 0.0
DECISION_CONFLICT_BASELINE      = 15_OF_23
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — PR865 P0 S5 15M/5M execution-readiness gate — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_EXECUTION_READINESS_S5_V1
STATUS                          = IMPLEMENTED_IN_PR_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
READY_RUNTIME_MUTATION          = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FORWARD_VALIDATION_REQUIRED     = YES
FULL_CAUSAL_REPLAY_REQUIRED     = YES
ROLLBACK_GIT_TARGET             = 105ea8a451e76525feec9ab599ad886e7ce10c52
PHASE3_INVALIDATION_SCHEMA      = 1.3.0
PHASE4_GENERATION_SCHEMA        = 1.3.0
ENTRY_POLICY_SCHEMA             = 1.4.0
QUALIFICATION_SCHEMA            = 1.6.0
CANONICAL_READY_SCHEMA          = 2.3.0
EXECUTION_READINESS_POLICY      = ADAPTIVE_15M_5M_EXECUTION_READINESS_V1
SETUP_AUTHORITY_TF              = 1h
ENTRY_STRUCTURE_TF              = 15m
EXECUTION_TF                    = 5m
RLC806_DECISION                 = WAIT_5M_BEARISH_STRUCTURE
PHA803_DECISION                 = WAIT_15M_STRUCTURE_RESET
NOM812_DECISION                 = EXECUTION_READY_NORMAL_RETEST
COHORT_READY_NORMAL_RETEST      = 7_OF_23
COHORT_WAIT_15M_RESET           = 7_OF_23
COHORT_WAIT_5M_BEARISH          = 5_OF_23
COHORT_WAIT_5M_RECLAIM          = 4_OF_23
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — PR865 P0 S6 momentum / flow fresh-entry guard — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_MOMENTUM_FLOW_GUARD_S6_V1
STATUS                          = IMPLEMENTED_IN_PR_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
READY_RUNTIME_MUTATION          = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
FORWARD_VALIDATION_REQUIRED     = YES
FULL_CAUSAL_REPLAY_REQUIRED     = YES
ROLLBACK_GIT_TARGET             = 16ff2c371fbf32de57c91e988b699c49aae7b182
CAUSAL_MARKET_SCHEMA            = 1.2.0
UNIFIED_MARKET_SCHEMA           = 1.6.0
PHASE3_INVALIDATION_SCHEMA      = 1.4.0
PHASE4_GENERATION_SCHEMA        = 1.4.0
ENTRY_POLICY_SCHEMA             = 1.5.0
QUALIFICATION_SCHEMA            = 1.7.0
CANONICAL_READY_SCHEMA          = 2.4.0
MOMENTUM_FLOW_POLICY            = FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1
WEAK_RVOL_NEUTRAL_BOUNDARY      = LT_1.0
WEAK_TAKER_NEUTRAL_BOUNDARY     = LT_0.5
OI_FUNDING_HARD_GATE            = NO
COHORT_MOMENTUM_HEALTHY         = 14_OF_23
COHORT_MIXED_CAUTION            = 7_OF_23
COHORT_WAIT_COOLING             = 2_OF_23
WAIT_COOLING_FIXTURES           = BS900000806_RLCUSDT|BS900000810_C98USDT
NEGATIVE_OVERFILTER_CONTROL     = BS900000807_ATOMUSDT_OPEN
POSITIVE_CONTROL                = BS900000812_NOMUSDT_OPEN
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — PR865 P0 S7 full causal cohort replay — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_CAUSAL_COHORT_REPLAY_S7_V1
STATUS                          = REPLAY_COMPLETE_NOT_DEPLOYED
DEPLOY_SHA                      = PENDING
RUNTIME_MUTATION                = NO
CANONICAL_BEHAVIOR_CHANGE       = NO
SOURCE_COHORT                   = BS900000793-BS900000815
SIGNALS_REPLAYED                = 23
FUTURE_LEAK_FREE                = YES
SOURCE_FEATURE_PARITY           = PASS
OLD_READY                       = 23
NEW_ADMISSION_READY             = 5
NEW_ADMISSION_WAIT              = 18
WAIT_ACTIVE_RESISTANCE          = 5
WAIT_EXECUTION_READINESS        = 9
WAIT_INVALIDATION_AUTHORITY     = 2
WAIT_SUPPORT_SAFE_INVALIDATION  = 2
LIKELY_FALSE_POSITIVE_PREVENTED = 16
POTENTIAL_FALSE_NEGATIVE_REVIEW = 1
RLC806_CONTROL                  = PASS_WAIT_INVALIDATION_AUTHORITY
NOM812_CONTROL                  = PASS_DECISION_READY_LATER_REVALIDATION_WAIT
WIN809_CONTROL                  = EXECUTION_REJECTED_VALIDATOR_UNCHANGED_ENTRY_PREEMPTED
ATOM807_CONTROL                 = PASS_READY_BOTH_CUTS
FORWARD_VALIDATION_REQUIRED     = YES
S8_REGRESSION_REQUIRED          = YES
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — PR865 P0 S8 production-readiness closeout — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_PRODUCTION_READINESS_S8_V1
STATUS                          = PR_READY_RUNTIME_CUTOVER_BLOCKED
IMPLEMENTATION_ASSESSED_SHA         = d6078f5b973de6ad2938e0a74d40d7ba9d9272bb
BASE_MAIN_SHA                   = 2e6124ca895cfecdd05fd8029d28528562cfd299
RUNTIME_SOURCE_SHA              = 851e6ed825f59e2dd470e81956a220a84fe9269d
CANONICAL_BEHAVIOR_CHANGE       = NO_S8_VALIDATION_ONLY
CLEAN_PYTEST_PASS               = 324
KNOWN_MAIN_BASELINE_DESELECT    = 13
PR_UNIQUE_REGRESSION_FAILURES   = 0
SIGNAL_DEV_SELF_RUNNER          = 24_OF_24_PASS
PHASE9C_CONSUMER_SELF_RUNNER    = 4_OF_4_PASS
EFFECTIVE_CLEAN_ASSERTIONS      = 352
RUNTIME_PYTHON_IMPORT_PROBE     = 8_OF_8_PASS
SYSTEMD_CHANGE                  = NO
DEPLOY_SCRIPT_CHANGE            = NO
TELEGRAM_DELIVERY_CODE_CHANGE   = NO
PAPER_SETTLEMENT_CODE_CHANGE    = NO
BE_HANDOFF_CODE_CHANGE          = NO
LIVE_ORDER_CODE_CHANGE          = NO
S7_CAUSAL_REPLAY                = 23_OF_23_PASS
FUTURE_LEAK_FREE                = YES
SOURCE_FEATURE_PARITY           = PASS
PR_REVIEW_MERGE                 = READY
RUNTIME_CUTOVER                 = BLOCKED
FORWARD_VALIDATION_REQUIRED     = YES
MERGED_EXACT_SHA_REQUIRED       = YES
RUNTIME_PARITY_REQUIRED         = YES
DEPLOYMENT_RECEIPT_REQUIRED     = YES
ROLLBACK_RUNTIME_SOURCE_SHA     = 851e6ed825f59e2dd470e81956a220a84fe9269d
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — Spot V4 P0 S9 merged forward-validation preflight — NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_P0_FORWARD_PREFLIGHT_S9_V1
STATUS                          = ACTIVE_COLLECTING_RUNTIME_CUTOVER_BLOCKED
MERGED_EXACT_SHA                = 9969c237326b4827dd7ad9bba9e00f576632f59c
RUNTIME_SOURCE_SHA              = 851e6ed825f59e2dd470e81956a220a84fe9269d
CANONICAL_BEHAVIOR_CHANGE       = NO_S9_VALIDATION_ONLY
EXACT_MERGE_PYTEST_PASS         = 329
KNOWN_MAIN_BASELINE_DESELECT    = 13
PR_UNIQUE_REGRESSION_FAILURES   = 0
SIGNAL_DEV_SELF_RUNNER          = 24_OF_24_PASS
PHASE9C_CONSUMER_SELF_RUNNER    = 4_OF_4_PASS
FORWARD_INPUT_OPPORTUNITIES     = 73
FORWARD_PHASE5_ENTRYABLE        = 4
FORWARD_PHASE6_QUALIFIED        = 1
FORWARD_WAIT_ACTIVE_RESISTANCE  = 3
MEDIUM_HEALTHY_CONTROL          = ADXUSDT_PASS
FAST_HEALTHY_CONTROL_AVAILABLE  = NO
ALL_WAIT_COLLAPSE               = NO
IDENTITY_DRIFT                  = NO
GLOBAL_PIPELINE_ERRORS          = NO
FORWARD_VALIDATION              = ACTIVE_COLLECTING
RUNTIME_CUTOVER                 = BLOCKED
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
RUNTIME_DEPLOY                  = NO


## 2026-10-06 — Spot V4 P0 Entry Quality PAPER runtime activation

CHANGE_ID                       = SPOT_V4_P0_ENTRY_QUALITY_PAPER_DEPLOY_V1
STATUS                          = PASS_ENTRY_QUALITY_P0_PAPER_ACTIVE
SOURCE_GIT_SHA                  = bc1a1b3e6241fb1b59949bc994bb67fa19a6c3d0
RUNTIME_BASE_SOURCE_GIT_SHA     = 851e6ed825f59e2dd470e81956a220a84fe9269d
SOURCE_HASH_PARITY              = 8_OF_8_PASS
PYTHON_COMPILE                  = PASS
RUNTIME_VERSION                 = 4.0.0-rc1.1-paper
PREPARED_LIVE_ORDER_ENABLED     = false
EXECUTION_EFFECT                = PAPER_ONLY
LIVE_ORDER_CHANGE               = NO
MANUAL_UNIFIED_RESULT           = PASS
AUTOMATIC_UNIFIED_RESULT        = PASS
RETROACTIVE_READY_COUNT         = 0
READY_FEED_SIGNAL_COUNT         = 2423
HEALTHY_FAST_CONTROL            = ADXUSDT
HEALTHY_MEDIUM_CONTROL          = MEMEUSDT
SIGNAL_DEV_RESULT               = PASS_WITH_BLOCKED_ROWS
SIGNAL_DEV_SIGNAL_COUNT         = 698
SIGNAL_DEV_ADMITTED_COUNT       = 0
SIGNAL_DEV_DUPLICATE_OPEN       = 0
SIGNAL_DEV_LIFECYCLE_ERRORS     = 0
CUSTOM_SIGNAL_DUPLICATE_REPLAY  = NO
UNIFIED_TIMER                   = ACTIVE_ENABLED
SIGNAL_DEV_TIMER                = ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER             = ACTIVE_ENABLED
BACKUP_ROOT                     = /mnt/spot/backup/SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z
DEPLOYMENT_RECEIPT              = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z/deploy.receipt.txt
DEPLOYMENT_RECEIPT_SHA256       = 898fe7e678fab2f25d8b844264002f9fa8d33efa34919f6cda5e335f23c2fde0
ROLLBACK_SCRIPT                 = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z/rollback.sh


## 2026-10-07 — PR875 MEDIUM/SWING lane-native foundation repair — S10 candidate

CHANGE_ID                       = SPOT_V4_MEDIUM_SWING_FOUNDATION_REPAIR_V1
STATUS                          = S1_S9_PASS_S10_MERGE_DEPLOY_PENDING
SOURCE_PR                       = 875
PRE_MERGE_MAIN_SHA              = 5e50d67620eb6e80701d69f0d8f2a8166d81d1a2
REVIEWED_HEAD_SHA               = e3204a4a4c1a63188486896b4b40c8e4a5cadf09
MERGED_EXACT_SHA                = PENDING
RUNTIME_DEPLOY                  = NO
CANONICAL_BEHAVIOR_CHANGE       = YES_PHASE6_MEDIUM_SWING_QUALIFICATION_FOUNDATION
FINAL_QUAL_EVIDENCE_BEFORE      = 1.2.0
FINAL_QUAL_EVIDENCE_AFTER       = 1.5.0
FINAL_QUALIFICATION_BEFORE      = 1.7.0
FINAL_QUALIFICATION_AFTER       = 1.9.0
EXECUTION_INVALIDATION          = SEPARATE
THESIS_INVALIDATION             = MEDIUM_1H_4H__SWING_4H_D1
STOP_WIDENING                   = FORBIDDEN
PARENT_CHILD_LIFECYCLE          = RESEARCH_SIDE_CAR
LANE_TIMING                     = RESEARCH_SIDE_CAR
REGIME_REMAINING_MOVE           = RESEARCH_SIDE_CAR
LANE_NATIVE_TARGET_EXIT         = RESEARCH_SIDE_CAR
CANONICAL_PHASE7_AUTHORITY      = UNCHANGED
CANONICAL_READY_OWNER           = UNCHANGED
S9_TARGETED_CORE_TESTS          = 216_PASS
S9_HEALTHY_CONTROL_COLLAPSE     = 0
S9_NOVEL_BROAD_FAILURE_ERROR    = 0
FUTURE_LEAK_FREE                = YES
SOURCE_FEATURE_PARITY           = PASS
FORWARD_VALIDATION              = DIRECT_CANONICAL_PAPER_AFTER_MERGE
ROLLBACK_GIT_TARGET             = 5e50d67620eb6e80701d69f0d8f2a8166d81d1a2
LIVE_ORDER_CHANGE               = NO
LIVE_ORDER_ENABLED              = false
PR_CHANGE_MANIFEST              = DECLARED_IN_PR_BODY
DOCUMENTATION_SYNC              = DECLARED_AND_TRACKED


## PR916_S2_PARENT_THESIS_PROMOTION — 2026-10-07

```text
STATUS=CANDIDATE_NOT_DEPLOYED
COMPONENT=SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1
SCHEMA=1.1.0
DECISION_AUTHORITY=CANONICAL_MEDIUM_SWING_PARENT_THESIS
CANONICAL_DEPENDENCY=MEDIUM_SWING_PARENT_THESIS
CANONICAL_CONSUMER_GATE=NOT_CONNECTED_UNTIL_PR916_S4
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

S2 is source-only. Active runtime remains the pre-PR916 canonical PAPER deployment until the later reviewed merge/cutover session.

## 2026-10-07 — Global Taxonomy V2 Batch 26 source candidate — NOT MERGED / NOT DEPLOYED

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH26
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = 65d9dc39d708224f0cfe31845d3dc68bbd6ad8f2
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch26
PREVIOUS_T2_T3                  = 201_OF_201
EXPECTED_T2_T3                  = 209_OF_209
EXPECTED_PROPOSAL_COVERAGE_PCT  = 51.60493827160494
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = REQUIRED
TARGETED_PYTEST                 = 18_PASS
FULL_REGRESSION                 = 227_PASS_1_SKIP
RUNTIME_PREVIEW                 = PASS_209_OF_209
SENTINELX_RUNTIME_ACCESS        = PASS_OPERATIONAL
MERGE                           = NO
RUNTIME_CUTOVER                 = NO
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO

## PR916_S3_LANE_ENTRY_TIMING_PROMOTION — 2026-10-07

```text
STATUS=CANDIDATE_NOT_DEPLOYED
COMPONENT=SPOT_V4_LANE_ENTRY_TIMING_V1
SCHEMA=1.1.0
DECISION_AUTHORITY=CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING
CANONICAL_DEPENDENCY=MEDIUM_SWING_LANE_ENTRY_TIMING
CANONICAL_CONSUMER_GATE=NOT_CONNECTED_UNTIL_PR916_S4
PARENT_AUTHORITY_REQUIRED=CANONICAL_MEDIUM_SWING_PARENT_THESIS
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

S3 is source-only. The active runtime remains on the pre-PR916 timing producer until the later reviewed merge/cutover session.

## 2026-10-07 — Global Taxonomy V2 Batch 27 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH27
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = 4ee6d86ae53b376fbf8e314a9b1cf6f0b4519e3e
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch27
PREVIOUS_T2_T3                  = 209_OF_209
EXPECTED_T2_T3                  = 217_OF_217
EXPECTED_PROPOSAL_COVERAGE_PCT  = 53.58024691358024
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
TARGETED_PYTEST                 = 18_PASS
FULL_REGRESSION                 = 232_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_217_OF_217
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## PR916_S4_CANONICAL_MEDIUM_SWING_ADMISSION — 2026-10-07

~~~text
STATUS=CANDIDATE_NOT_DEPLOYED
ADMISSION_MODEL=SPOT_V4_MEDIUM_SWING_CANONICAL_ADMISSION_V1
ADMISSION_SCHEMA=1.0.0
PHASE7_MODEL=SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1
PHASE7_SCHEMA=1.4.0
PHASE8_MODEL=SPOT_V4_CANONICAL_BS_PLAN_READY_V1
PHASE8_SCHEMA=2.5.0
CANONICAL_TARGET_EXIT_SECTOR=1.6.0
CANONICAL_READY_PLAN_SECTOR=1.4.0
PARENT_CONSUMER_GATE=PHASE7_PHASE8_CANONICAL_ADMISSION
TIMING_CONSUMER_GATE=PHASE7_PHASE8_CANONICAL_ADMISSION
MEDIUM_SWING_PHASE7_REQUIREMENT=CANONICAL_PARENT_PLUS_TIMING_EXACT_CURRENT_CHILD
PHASE8_FIRST_READY_REVALIDATION=REQUIRED
FAST_PARENT_TIMING_BYPASS=YES
EXISTING_READY_IMMUTABLE=YES
TARGET_EXIT_POLICY_PROMOTION=NO
REGIME_ROOM_AUTHORITY=RESEARCH_ONLY
LANE_NATIVE_TARGET_EXIT_AUTHORITY=RESEARCH_ONLY
STRATEGY_PROFILE_PROMOTION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
RUNTIME_DEPLOYED=NO
~~~

## 2026-10-07 — Global Taxonomy V2 Batch 28 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH28
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = d286801223f5b675e6860313fd2c7b71cc8a60ba
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch28-r2
PREVIOUS_T2_T3                  = 217_OF_217
EXPECTED_T2_T3                  = 225_OF_225
EXPECTED_PROPOSAL_COVERAGE_PCT  = 55.55555555555556
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
TARGETED_PYTEST                 = 18_PASS
FULL_REGRESSION                 = 237_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_225_OF_225
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 29 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH29
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = ff50030ac2ae3d5c919e2461c40196d2a58fc6a2
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch29-r2
PREVIOUS_T2_T3                  = 225_OF_225
EXPECTED_T2_T3                  = 233_OF_233
EXPECTED_PROPOSAL_COVERAGE_PCT  = 57.53086419753086
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 243_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_233_OF_233
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## PR916_S5_REENTRY_NEGATIVE_CONTROLS — 2026-10-07

STATUS=CANDIDATE_NOT_DEPLOYED
COMPONENT=SPOT_V4_MEDIUM_SWING_CANONICAL_ADMISSION_V1
SCHEMA_BEFORE=1.0.0
SCHEMA_AFTER=1.1.0
STALE_FAILED_GENERATION_REUSE=HARD_REJECT
FRESH_GENERATION_REQUIRED=HARD_REJECT_UNTIL_NEW_EXACT_CHILD
TERMINAL_PARENT_NEW_THESIS_REQUIRED=HARD_REJECT
ALICE_FRESH_G2_REENTRY=PRESERVED
PHA_WAIT_15M_RESET=PRESERVED
RLC_WAIT_5M_MICRO_EXECUTION=PRESERVED
TIMING_WAIT_REASON_PROVENANCE=PRESERVED
FAST_CHANGE=NO
TARGET_EXIT_POLICY_CHANGE=NO
REGIME_ROOM_CHANGE=NO
STRATEGY_PROFILE_CHANGE=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
RUNTIME_DEPLOYED=NO

## 2026-10-07 — Global Taxonomy V2 Batch 30 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH30
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = c16f1fcc39367c6d6f4e0b0875e9c29c9a7cb9fc
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch30
PREVIOUS_T2_T3                  = 233_OF_233
EXPECTED_T2_T3                  = 241_OF_241
EXPECTED_PROPOSAL_COVERAGE_PCT  = 59.50617283950618
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 249_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_241_OF_241
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## PR916_S6_CAUSAL_REPLAY_REGRESSION — 2026-10-07

STATUS=VALIDATION_ONLY_NOT_DEPLOYED
MODEL=SPOT_V4_PR916_S6_CAUSAL_REPLAY_REGRESSION_V1
SCHEMA=1.0.0
VERDICT=PASS_PR916_S6_CAUSAL_REPLAY_REGRESSION
POST_865_SOURCE_COUNT=23
PR717_SOURCE_PINNED=YES
MEDIUM_HEALTHY_CONTROL=PASS
PHA_BAD_TIMING=WAIT_PRESERVED
RLC_BAD_TIMING=WAIT_PRESERVED
ALICE_STALE_G1=REJECT
ALICE_FRESH_G2=PASS
LSK_TERMINAL_PARENT=REJECT
FAST_865_BEHAVIOR=PRESERVED
FUTURE_LEAKAGE_COUNT=0
HEALTHY_CONTROL_COLLAPSE_COUNT=0
ALL_WAIT_COLLAPSE=NO
FULL_REGRESSION_PASS=191
KNOWN_BASELINE_FAIL=3
NOVEL_S6_FAIL=0
SKIPPED=0
RUNTIME_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

## 2026-10-07 — Global Taxonomy V2 Batch 31 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH31
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = c64126e919e2b344717a53dec48f948a020d7f3b
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch31
PREVIOUS_T2_T3                  = 241_OF_241
EXPECTED_T2_T3                  = 249_OF_249
EXPECTED_PROPOSAL_COVERAGE_PCT  = 61.48148148148148
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 255_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_249_OF_249
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 32 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH32
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = 2bbbdf8ef0046d079225b55efda7f25f6631fc27
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch32
PREVIOUS_T2_T3                  = 249_OF_249
EXPECTED_T2_T3                  = 257_OF_257
EXPECTED_PROPOSAL_COVERAGE_PCT  = 63.456790123456784
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 261_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_257_OF_257
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 33 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH33
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = 61b4d212e365d2b9a74ad166236d87d002291165
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch33-r2
PREVIOUS_T2_T3                  = 257_OF_257
EXPECTED_T2_T3                  = 265_OF_265
EXPECTED_PROPOSAL_COVERAGE_PCT  = 65.4320987654321
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 267_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_265_OF_265
CONCURRENT_MAIN_RECONCILIATION  = PASS
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 34 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH34
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = 9cc85d56be2232e2ccde01a6eb4451e28385771d
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch34
PREVIOUS_T2_T3                  = 265_OF_265
EXPECTED_T2_T3                  = 273_OF_273
EXPECTED_PROPOSAL_COVERAGE_PCT  = 67.4074074074074
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 273_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_273_OF_273
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 35 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH35
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = e691051e72438bdee47cb1b44e51d9e70182682d
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch35
PREVIOUS_T2_T3                  = 273_OF_273
EXPECTED_T2_T3                  = 281_OF_281
EXPECTED_PROPOSAL_COVERAGE_PCT  = 69.38271604938272
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 279_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_281_OF_281
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 36 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH36
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = f3fb686afe76bf2845b155ab04ccd60175bf1de2
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch36
PREVIOUS_T2_T3                  = 281_OF_281
EXPECTED_T2_T3                  = 289_OF_289
EXPECTED_PROPOSAL_COVERAGE_PCT  = 71.35802469135803
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 285_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_289_OF_289
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — Global Taxonomy V2 Batch 37 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH37
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = efeba80bc676801c330eac95c4971f41d5f337b9
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch37
PREVIOUS_T2_T3                  = 289_OF_289
EXPECTED_T2_T3                  = 297_OF_297
EXPECTED_PROPOSAL_COVERAGE_PCT  = 73.33333333333333
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 291_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_297_OF_297
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO


## 2026-10-07 — PR916 S7 canonical PAPER cutover

CHANGE_ID                       = SPOT_V4_PR916_S7_CANONICAL_PAPER_CUTOVER
STATUS                          = PASS_PR916_S7_CANONICAL_PAPER_CUTOVER
IMPLEMENTATION_PR               = 916
DEPLOY_SHA                      = 61b4d212e365d2b9a74ad166236d87d002291165
REMOTE_MAIN_AT_CUTOVER          = 127334e09b9e9d8d8ca745b92711a52c2d49c7d7
SOURCE_RUNTIME_PARITY           = 10_OF_10_PASS
PYTHON_COMPILE                  = PASS
PARENT_THESIS_SCHEMA            = 1.1.0
PARENT_THESIS_AUTHORITY         = CANONICAL_MEDIUM_SWING_PARENT_THESIS
LANE_ENTRY_TIMING_SCHEMA        = 1.1.0
LANE_ENTRY_TIMING_AUTHORITY     = CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING
PHASE7_SCHEMA                   = 1.4.0
PHASE7_AUTHORITY                = RESEARCH_ONLY
PHASE8_SCHEMA                   = 2.5.0
READY_OWNER                     = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
READY_IMMUTABILITY              = PASS_2450_EXISTING_0_NEW
SIGNAL_DEV_PAPER                = PASS
CUSTOM_SIGNAL                   = PASS
DUPLICATE_OPEN_SYMBOL_COUNT     = 0
NATURAL_UNIFIED_BS_CYCLE        = PASS
NATURAL_PARENT_ACTIVE           = 0
NATURAL_TIMING_READY            = 0
NATURAL_PHASE7_WAIT             = 73
NATURAL_PHASE8_WAIT             = 73
PAPER_MUTATION                  = EXISTING_PAPER_CONSUMER_ONLY
TELEGRAM_CODE_MUTATION          = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
RUNTIME_RECEIPT                 = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PR916_PARENT_TIMING_CANONICAL-61b4d212-20261007T025829Z/deploy.receipt.txt


## 2026-10-07 — Global Taxonomy V2 Batch 38 source candidate

CHANGE_ID                       = SPOT_V4_GLOBAL_TAXONOMY_V2_BATCH38
STATUS                          = SOURCE_VALIDATED_MERGE_CUTOVER_PENDING
BASE_MAIN_SHA                   = d8daeb14f06e180aef4b0ae292a84c1c8c1d969d
SOURCE_BRANCH                   = feat/global-taxonomy-v2-evidence-batch38
PREVIOUS_T2_T3                  = 297_OF_297
EXPECTED_T2_T3                  = 305_OF_305
EXPECTED_PROPOSAL_COVERAGE_PCT  = 75.30864197530865
CANONICAL_RESOLUTION_COVERAGE   = 8.148148148148149
CANONICAL_CLASSIFICATION        = NULL
PROPOSAL_ONLY                   = YES
REVIEW_ONLY                     = YES
FROZEN_T1_MINUS_T2_GUARD        = PASS
CURRENT_BATCH_ACCEPTANCE_LOCK   = PASS
TARGETED_PYTEST                 = 19_PASS
FULL_REGRESSION                 = 297_PASS_1_SKIP
CUTOVER_BASH_SYNTAX             = PASS
RUNTIME_PREVIEW                 = PASS_305_OF_305
MERGE                           = PENDING
RUNTIME_CUTOVER                 = PENDING
CANONICAL_REGISTRY_MUTATION     = NO
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
NEW_SCHEDULER                   = NO

### 2026-10-10 — P8-WEB-R03 verified root-stage predeploy acceptance (Web-only, no cutover)

- **Do not deploy the superseded `193178f...` source as the final Web release.** Revised exact Web source SHA: `795a8f571ffe66ce267432ee8cd6cab103c1815b` (fixes actual Candidate Workspace reconciliation membership/as-of GET; not S7/P6/S8).
- Root-owned release `presentation/releases/795a8f...`, trusted root-owned Python `presentation/trusted-web-venvs/193178f...` independently checked: Web closure 53 files; one source change vs prior staged release; current app SHA-256 `7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62`; `pip check`, module import locations, root code path permissions PASS.
- Staging `9/9` real-journal history GET PASS; targeted `17/17` PASS; final **root-owned release** browser `36/36` (9 symbols × 4 viewports), zero JS/non-GET/failed-history requests; lifespan ON isolated focused-position write sandbox PASS; atomic symlink rollback rehearsal PASS (dummy path only).
- Observed request variance: cold Workspace ~8.439s on last root stage (one earlier source-stage cold ~23.4s); warm Workspace ~0.005s. No guaranteed SLA or actual production rollback.
- **Operational production currently** `presentation/current` points to old `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`; fresh-rotation-web.service active with old Python ExecStart. **NO deploy, NO service restart, NO merge, NO trading/S8/S7 waiver.**
- Exact-SHA release/rollback approval packet: `docs/operations/P8_WEB_R03_EXACT_SHA_RELEASE_APPROVAL_PACKET_20261010.md`. Production Web-only cutover remains **PENDING distinct operator approval**; service override and rollback must preserve existing 90/95/96/97 drop-in semantics.

### 2026-10-10 — P8 Web R03 approved deployment preflight abort and bounded retry

- Operator ran **approved Web-only** cutover command for exact source `795a8f571ffe66ce267432ee8cd6cab103c1815b`, but `/health` of **old production** timed out at 8 seconds. Script **BLOCKED BEFORE CUTOVER** (no service restart, symlink update, 98 drop-in, receipt, other trading mutation or need for rollback).
- Forensic follow-up: old release `b6d9700...`, PID `338672`, old ExecStart and Web active unchanged; old /health returns 200/FRESH on repeated checks; route has source snapshot transient retry with 2-second sleeps, so fixed 8-second deadline is too short to cover intended retry path. Exact cause of original stall unproven (nonroot agent lacks journal).
- **Only ops script revised**: `scripts/ops/p8_web_r03_controlled_web_only_cutover.sh`; SHA256 **`6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3`** replaces prior `2cd9c41...`. Preflight requires two consecutive JSON `status=FRESH` health responses, <=4 attempts at 30 seconds each; post-restart smoke also demands FRESH with a bounded timeout. If health remains degraded, block/rollback.
- Read-only preflight **PASS** and full nine-symbol smoke body on exact root-owned final Web staging **PASS** after script change. Code release SHA, Python venv, S7/P6/S8 and other trading systems unchanged. **Deployment remains pending new root operator execution.**
- Incident record: `docs/operations/P8_WEB_R03_PREFLIGHT_HEALTH_TIMEOUT_AND_SAFE_RETRY_20261010.md`; authorization packet updated with the **new hash-verified command**.

### 2026-10-10 — P8 Web R03 controlled production cutover verified

- **Deployed Web-only source exact SHA `795a8f571ffe66ce267432ee8cd6cab103c1815b`**, root-owned release and pinned trusted Python. `fresh-rotation-web.service` now uses dedicated `98-p8-web-r03-trusted-runtime.conf`, retains original 90/95/96/97 drop-in settings, loopback 8877 and security/write paths. Active PID 1142073; production `presentation/current` parity PASS; `app.py` SHA256 `7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62`.
- Independently inspected the root script deployment receipt `PASS_R03_CONTROLLED_WEB_CUTOVER`. Production endpoints `/health` FRESH, `/candidate`, `/api/v3/live-root`, manual focused positions/market movers GET all HTTP 200; 9/9 symbol histories HTTP 200, bounded source/limit invalid inputs 400, no synthetic price or READY authority.
- **Production Chromium 36/36 PASS** (9 symbols × 1440/1200/768/390), using **real live Workspace/history GET**: 38 Workspace GETs, 54 history GETs, 0 JS errors, 0 failed history responses, 0 non-GET actions; RLC/LUMIA pagination, source filter and manual reanalysis dialog verified.
- Focused-position observer thread running; existing root-owned `intelligence_latest.json`, `mi_demand_latest.json`, `live_alert_events.json` mtimes refreshed after cutover at 12:04 CEST. Process RSS sampled 1,281,744 KiB; requires longer observation. Rollback not needed; prior Web release `b6d9700...` and operator backup `/root/p8-web-r03-deploy-backup.36uJPNqL` retained.
- **R03 Web runtime rollout accepted.** Independent S7 strict source test still unresolved, PR #1063 still Draft/unmerged, no P6/S8/BS/Sonar/READY/PAPER/BE/LIVE mutations. Post-cutover Web read-only/browser acceptance is not full repo test or long-duration SLA.
- Canonical deployment receipt: `docs/operations/P8_WEB_R03_PRODUCTION_CUTOVER_VERIFIED_20261010.md`.

### 2026-10-10 — P1 UI S1 compact trio source staged, NOT DEPLOYED

- Production R03 code stays `795a8f571ffe66ce267432ee8cd6cab103c1815b`. Separate existing-Web UI source commit `ca57baa8a611ff807152a30893aaf4565f7da9c0` (root index/app CSS/app JS + related tests) is **Git-first, staged only**, NOT a new root Web production release.
- Reference only visual Preview V4 from user Library. At 1440/1200 desktop, equal-height Live Alert / Focused Positions / Market Movers; 10+10 Movers simultaneously visible without internal scroll; 1H/4H/24H values, sorting, Copy All and copy per coin on both sides. Alert = single Keterangan detail card; Focused = Keterangan|Action with existing modal/Edit/Stop behavior and no WATCH_ONLY invented P/L. No backend mover model, Sonar, BS, READY/PAPER/BE/LIVE change.
- Browser actual data on staged Web: 1440, 1200, 768, 390 screenshots before/after stored privately on VPS. 10 gainers and 10 losers; clipboard and responsiveness PASS. Static regression: **38/38 PASS** after updating old 6-column fixed-layout assertions. No paid CI.
- Canonical record: `docs/operations/P1_HOME_COMPACT_TRIO_S1_STAGING_ACCEPTANCE_20261010.md`. Product acceptance pending review and further P4 milestones/manual UX sessions; **do not claim production UI fixed**.

### 2026-10-10 — P4 compact Sonar History UX S2 (source staged only)

- New exact **Web UI source code** SHA `e010b6622a005a45353ab3622a5808db0e66f014`, stacked after P1 S1, adds 3-or-fewer evidence-backed milestone summary and quick trader conclusion on existing `/candidate`; previous detailed source filter and pagination moved into in-page modal, not new route. Mode remains read-only; historical price absent; no auto READY/BUY.
- Actual 7-coin × 4-viewport browser QA **28/28 PASS**; empty, single event, three disjoint sources **3/3 PASS**; complete P1+P4 targeted regression **80/80 PASS**; matched production before/staging after screenshots for MAGIC at 1440/1200/768/390 plus mobile modal evidence privately on VPS.
- Root R03 production Web remains exact SHA `795a8f571ffe66ce267432ee8cd6cab103c1815b`; **S2 NOT DEPLOYED**. Frozen S7/P6/S8/BS/Sonar/READY/PAPER/BE/LIVE unchanged. S3/manual workflow and final screenshot acceptance pending.
- Canonical: `docs/operations/P4_COMPACT_SONAR_HISTORY_S2_STAGING_ACCEPTANCE_20261010.md`.

### 2026-10-10 — P4 S3 Primary-4 Step evidence badge and OPEN modal (not deployed)

- Exact source commit `0171365cdfd006fc2afb563c213387635edccd53` adds only per-coin historical Step 1/2/3 on unchanged Four Priority Candidates cards, with existing WATCH/WAIT/READY separate; OPEN now launches homepage-native three-milestone read-only Sonar summary, Detail goes to same-symbol existing Candidate Workspace, Perbarui Data refreshes journal/current read model but claims no SOP analysis.
- Step 3 only with `CANONICAL_READY_EMITTED` and complete source event tuple; `PLAN_PENDING`/missing IDs/unlinked source do not qualify. Step 2 only confirmed SONAR_DECISION setup event + decision ID. Step 1 FAST/Sonar retained evidence only; missing evidence ⇒ UNKNOWN. Source-specific GET scans bounded to 360 events/source (partial older evidence explicitly limited).
- Staging real 4 viewport browser PASS; **10/10 negative fixtures**, **84/84 targeted regressions** PASS; four matched production-before/staging-after Priority-4 screenshot pairs plus mobile dialog screenshot saved privately on VPS at `/mnt/spot/ext/tmp/spot-p4-step-modal-s3-20261010/`. No root deploy, Web restart, BS/Sonar producer, P6/S8, READY/PAPER/BE/LIVE mutation. Production stays R03 `795a8f...`.
- Canonical S3 QA documentation: `docs/operations/P4_PRIMARY4_STEP_INDICATOR_OPEN_MODAL_S3_20261010.md`; PR #1065 still Draft.

### 2026-10-10 — P1/P4 combined Web UI final predeploy QA PASS, root stage pending

- **Exact final UI source SHA `bf16816b4c8df8f9f28926bfd076895eac61bb6b`** supersedes `0171365...` only due real Candidate Workspace/global homepage shared CSS cache mismatch fix and updated legacy Web asset regression assertions. Runtime closure changes **six existing Web static assets out of 53**, no backend code.
- Expanded relevant Web regression **319/319 PASS**; combined final-source Playwright staging checks P1 **4/4**, P4 Compact History **28/28**, Primary4 Step/OPEN **4/4**; live-journal views, same-symbol navigation, no browser errors, clipboard and historical authority fail-closed. Four before/after screenshot pairs for Priority4, four for Sonar history plus mobile modal evidence were directly visually inspected versus supplied Preview V4.
- Script `scripts/ops/p4_s3_stage_exact_root_release.sh`, SHA256 `8839bee51816173ff82c316b48532dc360e8cdff8c8f5c7c4eee4cf160b96d`, stages six SHA-pinned files to a root-owned **new release only**; does NOT change current symlink, systemd, Web worker, BS, Sonar, READY, PAPER, BE or LIVE. Operator root stage **PENDING**.
- Production R03 `795a8f...` remains FRESH/ACTIVE with prior PID. S7 strict-source full trading gate remains frozen/unwaived. No Web production cutover or merger implied. Final QA documentation: `docs/operations/P1_P4_COMBINED_UI_FINAL_PREDEPLOY_AND_ROOT_STAGE_20261010.md`.

### 2026-10-10 — Macro Health Git cutover concurrency remediation, merged P1/P4 Web UI not deployed

- Concurrent `432eacbc822874536bd362760de2504bab81b926` macro presentation-only release replaced R03 production, correctly blocking older `bf16816...` root staging. Existing macro release is active/FRESH yet `sentinelx`-owned with root Web process: **ROOT TRUST NOT PASS**. Any root hardening requires operator action and independent receipt.
- Merged Macro Health source-only logic and original P1/P4 UI source pinned at `3d9b57a30be1c9c86ed4fea2ca84902da738ba4d`: 53 Web file paths same, six frontend assets differ from 432, no Python backend delta. Broad Web 321/321 PASS; Macro+P1/P4 browser 4+28+4 PASS on loopback staging; no current production cutover.
- Git stage helper `scripts/ops/p4_s3_stage_exact_root_release.sh` updated to source SHA `3d9b57a...`, baseline `432eac...`, and explicit root ownership/ACL gates, SHA256 `9b10f74fdb5ac884feaf4c9e17eff22843a1415a049ce94b7fcf21a4256e7275`. Do NOT use superseded R03 stage commands. See `docs/operations/P4_WEB_CONCURRENT_MACRO_HEALTH_CUTOVER_BLOCK_20261010.md`.


### 2026-10-10 — Macro P1 dc44 concurrent cutover; source trust remediation pending

- Current active Web source changed again to `dc44f6c469858cfd9b3bde4f53fbb198f5c7beae`; the previous 432-only root trust script correctly refused the changed target without mutation. Active service remains FRESH, but new release is sentinelx-owned with named ACLs while Web worker is root; **root trust NOT PASS**.
- New Macro P1 Git-patched staging source matches active Web files and backend, with one additional pinned bytecode cache. Existing P1/P4+Macro Health source `3d9b57a...` is **not deployable** against Macro P1 because the Web backend changed; no code deployment attempted.
- New current-release-only root ownership/ACL script is staged on VPS, SHA256 `73856a2f5261013ba44b0486f35da68d4b54494d8240ab206d551e8a818b77dd`; **NOT YET EXECUTED**. Need pause concurrent Web cutovers, operator run and independent receipt.
- See `docs/operations/P4_WEB_SECOND_CONCURRENT_MACRO_P1_ROOT_TRUST_BLOCK_20261010.md`.

### 2026-10-10 — Macro P1 + P1/P4 UI final staging acceptance

- Operator dc44 root hardening independently verified: root:root, ACL clear, Web PID unchanged and FRESH.
- Exact final UI code SHA 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e; six Web static source changes vs dc44, backend app.py and bytecode unchanged.
- Scoped regression 323/323 PASS; browser P1 4/4, Compact Sonar 28/28, Step/OPEN 4/4, Macro P1 DOM scenario PASS. Four before/after screenshot pairs reviewed privately on VPS.
- Root stage helper scripts/ops/p4_macro_p1_stage_exact_web_release_20261010.sh, SHA256 7d994e673c996e515c76b609680bc12456fc83326a1c8bad8640984ca3d23b63, stage only, NOT executed. NO production cutover, BS, READY, PAPER, BE, LIVE mutation.
- Canonical docs: docs/operations/P4_MACRO_P1_COMBINED_WEB_PREDEPLOY_20261010.md.

### 2026-10-10 — Root-stage final QA PASS, guarded Web-only cutover script pending operator

- Exact UI source 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e root-staged; independently audited 53 Web paths, 6 static deltas, exact Macro P1 app.py / pyc parity, root ownership and ACL.
- Root-release GET /health, /, /candidate, static assets, nine historical symbols and Live Root PASS; browser Macro P1, homepage 4/4, P4 history 28/28, Step/OPEN 4/4 PASS; scoped 323/323 regression and 4 cutover guard tests PASS.
- New Git control script scripts/ops/p4_macro_p1_controlled_web_cutover_20261010.sh SHA256 e5f16a7debd373d738a0d85755cf43ac49ed3637ac714fdf8851834dcd707eb9, modes preflight/deploy/rollback. Root preflight NOT RUN; production remains dc44 active/FRESH; cutover NOT RUN.
- Canonical documentation docs/operations/P4_MACRO_P1_ROOTSTAGE_FINAL_QA_AND_WEB_CUTOVER_GATE_20261010.md. No BS/Sonar/READY/PAPER/BE/LIVE mutation, no S7 waiver.

### 2026-10-10 — P4 S4 Alert pagination and Focused action geometry (source staging only)

- Exact source code commit `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`. Existing Live Alert font now equals Movers exactly (9px desktop, 8px narrow desktop, 10px mobile) with three alerts per page, Prev/Next and unchanged Detail. Desktop Alert height equals Movers height. Focused Edit/Hapus 32px controls inside proper table cell, without changing server operations.
- 327/327 Web scoped tests PASS; 4/4 real browser viewport PASS, read-only 9 active alerts over 3 pages, 20 mover rows and no JS/page overflow. Focused GET-only fixture private to VPS, modal opens verified; zero POST.
- Pinned Git root-stage helper `scripts/ops/p4_s4_compact_alert_pager_root_stage_20261010.sh` SHA256 `4873a2b072a9a32b5bb680d86cdcdbe91a1d9e426f64d3d8f16edd51f46e0edb`; stage-only, no cutover. Production remains source SHA `89243a2...`, FRESH. See `docs/operations/P4_S4_ALERT_PAGER_FOCUSED_ACTIONS_STAGING_QA_20261010.md`.

### 2026-10-10 — P4 S4 root-owned release final QA, controlled Web cutover queued

- Source e57ccb9c890efd6165e9f8552bc154d92e6f27ce root-staged, exact 53 Web source paths/4 UI static SHA changes, app.py/bytecode Macro P1 unchanged, root/ACL PASS. Production still 89243a2..., FRESH.
- Root-stage HTTP /health, home, Candidate Workspace, Live Root, 4 changed static SHA hashes, nine historic coins PASS. Browser 4/4 viewports, font Alert exactly Movers, 3-per-page pager, equal desktop panel heights and 32px Focused controls PASS. Earlier scoped 327/327 PASS.
- New Git script scripts/ops/p4_s4_compact_alert_pager_controlled_web_cutover_20261010.sh SHA256 972b5bbc3108c62d171e2b851d44499e13160d2b36d228b4f22af441ca89eeb5: preflight/deploy/rollback, exact SHA and immutable source gates, automatic rollback, 4/4 guard tests PASS. **Cutover not executed.** See docs/operations/P4_S4_FINAL_ROOTSTAGE_QA_AND_CONTROLLED_WEB_CUTOVER_20261010.md.

### 2026-10-10 — P4 S4 controlled Web production cutover PASS; browser acceptance complete

- Operator cutover receipt **PASS_P4_S4_CONTROLLED_WEB_CUTOVER**, exact production source **e57ccb9c890efd6165e9f8552bc154d92e6f27ce**; rollback **89243a2...** and root backup retained. One transient connection refusal during Web restart, then health twice FRESH and all runtime checks PASS. Trading mutation NO.
- Independent VPS audit: root-owned 53-file source, four static deltas, backend/pyc parity, ACL clear; Web PID 1277392 active/FRESH/NONE; active Macro/BS timers; no Web errors in 30-minute journal window.
- Live browser no-fixture GET-only QA at 1440/1200/768/390 **4/4 PASS**. Alert and mover exact font 9/8/9/10px, three alert cards/page, 20 server-returned alerts across seven pages; three top desktop panel heights equal; 10+10 movers; Edit/Hapus 32px dialogs open; no write requests, JS errors or overflow. See docs/operations/P4_S4_POSTCUTOVER_PRODUCTION_BROWSER_VERIFIED_20261010.md for receipt and private VPS evidence.
- Production Web-only PASS does **not** approve frozen S7/P6/S8 or alter BS/Sonar/READY/PAPER/BE/LIVE. PR #1065 remains Draft.

### 2026-10-10 — P2/P3 S5 Trade Decision Board six-column visual acceptance (source only)

- Exact Web source SHA `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`, baseline production S4 `e57ccb9...`. Six operator columns Coin/Lane, Action, WHY, NEXT, Current Evidence, Entry/SL/TP; no unverified plan geometry and P3 quote guard unchanged.
- Relevant 343/343 scoped tests PASS. Live GET frozen before/after browser 4/4 widths (1440,1200,768,390) PASS, desktop left-aligned six-column operator layout and responsive table-region scrolling. Eight matched screenshots/receipts private VPS.
- Pinned stage-only helper `scripts/ops/p23_s5_six_column_board_root_stage_20261010.sh` SHA256 `19411d7f3f42045fa828e0d30e7e1e6f5e8163847fa8cd451ff7dd1bc5c884cc`; requires root and current S4 baseline; stage-only NOT executed, Web cutover NOT executed. Canonical: `docs/operations/P23_S5_SIX_COLUMN_TRADING_LANE_BOARD_STAGED_ACCEPTANCE_20261010.md`.

### 2026-10-11 — P2/P3 S5 final root-owned QA PASS; controlled Web-only cutover queued

- Operator root staged exact UI code bfe8d3f3294b5b4186daf2ec3e7660015ab85abd against current production e57ccb9c890efd6165e9f8552bc154d92e6f27ce; independently PASS 53-file/4-static byte provenance, app.py and bytecode parity, root/ACL security.
- Direct GET from root-owned staged source /health, home, Candidate Workspace, Live Root, six static SHA256, nine retained-journal histories PASS. Browser four widths 1440/1200/768/390 PASS; previous 343/343 scoped regression PASS.
- Git versioned cutover helper scripts/ops/p23_s5_six_column_board_controlled_web_cutover_20261011.sh SHA256 aa1eb8b16a0c2679d078f2c3980c77bd9047c793361ec2e785550c5fe5aaac9c; preflight/deploy/rollback, four guard tests PASS, nonroot fail closed, verified source parity. Root preflight and deployment NOT RUN. See docs/operations/P23_S5_ROOTSTAGE_FINAL_QA_AND_WEB_ONLY_CUTOVER_20261011.md.

### 2026-10-11 — P2/P3 S5 controlled production Web cutover independently VERIFIED

- Operator reported PASS_P23_S5_CONTROLLED_WEB_CUTOVER on source bfe8d3f3294b5b4186daf2ec3e7660015ab85abd (rollback e57ccb9... and /root backup retained). Brief localhost curl refusal during only Web restart, followed by FRESH x2, six static hash parity, Live Root and nine histories PASS; trading mutation NO.
- Independent VPS: service PID 1414630, active/FRESH/NONE, 53 Web source files/4 pinned static delta, Macro P1 Web app/pyc unchanged, root/ACL secure, active existing trading timers and no Web journal error matches in last 30min window.
- **Live production browser no fixtures / GET-only**: six-column P2/P3 Board 4/4 widths, eight live sample rows all NO CANONICAL PLAN (none proven current READY), Lane/Action filters, no overflow/JS errors; S4 alert/Focused/Movers 4/4 widths; P4 four cards Step/OPEN/Detail 4/4; Sonar Compact History 28/28. See docs/operations/P23_S5_PRODUCTION_POSTCUTOVER_BROWSER_VERIFIED_20261011.md; private screenshots/receipts on VPS only.
- No backend order, BS/Sonar/READY/PAPER/BE/LIVE changes; frozen S7 unwaived; PR #1065 remains Draft.

### 2026-10-11 — P4/P8 Session 1: MBL, STRK, CHIP historical source-contract audit (documentation only)

- Live production Web source bfe8d3f3294b5b4186daf2ec3e7660015ab85abd, active/FRESH/NONE verified via SentinelX; remote main be283fa96341a3cee5fc2bfcd6877699e547f0b3. No runtime/code/scheduler/trading mutations.
- Bounded six-journal source map completed. MBL 12:21 Qualification BREAKOUT vs Sonar WAIT_RETEST; STRK 21:28 FAST re-detect vs Sonar WAIT_RECLAIM; CHIP 00:31 BREAKOUT → 00:33 DIRECT_ENTRY shadow → 00:35 WAIT_RETEST. Cross-source exact identity NOT proven.
- Source and projected history omit event prices. Do not copy audited prices into canonical/UI history without as-of historical candle provenance; historical READY never current READY. Targeted history regression 18/18 PASS.
- Sesi 2 can repair chronological presentation within existing P4 UI without building a new engine, modifying P6/S8, or deploying. Canonical audit: docs/operations/P4_P8_SESSION1_SOURCE_CONTRACT_MBL_STRK_CHIP_20261011.md.

### 2026-10-11 — P4/P8 S6 Historical Timeline source + four-viewport staging acceptance

- Exact Web source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, based on S5 production bfe8d3f3294b5b4186daf2ec3e7660015ab85abd; six existing static frontend files only, same app.py/bytecode, no prod mutation.
- EVENT ordinals chronological, not historical STEP, Sonar DIRECT_ENTRY shadow or READY/PAPER authority. MBL/STRK/CHIP deterministic fixtures PASS. Timestamp WIB minute, source/from→to/identities, T0 DATA_UNAVAILABLE, CURRENT BS read-only separate, pagination oldest→newest across loaded pages.
- Scoped regression 346/346 PASS, before/after staging Playwright four viewport 1440/1200/768/390 PASS, source price/null and cross-source fail closed. Root stage-only reviewed script pending operator; no Web cutover. Canonical docs: docs/operations/P4_P8_S6_HISTORICAL_TIMELINE_STAGED_ACCEPTANCE_20261011.md.

### 2026-10-11 — P4/P8 S6 root QA and cutover gate PASS (operator deployment pending)

- Exact reviewed source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, baseline S5 bfe8d3f3294b5b4186daf2ec3e7660015ab85abd. Operator staged root release; independent immutable 53 Web source/6 static byte hashes, Macro P1 backend/pyc parity, root/ACL PASS.
- Trusted Python root-owned staged HTTP health/live-root/workspace/six static SHA parity and nine journal GET PASS. MBL/STRK/CHIP fixture timeline, existing pagination and 4 browser viewports PASS; relevant regression 346/346.
- Exact controlled cutover/rollback helper scripts/ops/p4_p8_s6_historical_timeline_controlled_web_cutover_20261011.sh hash 29e2b0bf8f485cb5fec3fd03c2101ceb767ad39fa2784e941d6344dd3012011c, security guards 4/4 PASS, nonroot refused, pinned read-only preflight PASS. Root deployment not executed; operator instructions in docs/operations/P4_P8_S6_ROOT_RELEASE_QA_AND_CONTROLLED_WEB_CUTOVER_20261011.md.

### 2026-10-11 — P4/P8 S6 Historical Timeline Web production cutover independently verified

- Root operator reported PASS_P4_P8_S6_CONTROLLED_WEB_CUTOVER, exact source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, S5 rollback bfe8d3f3294b5b4186daf2ec3e7660015ab85abd and root backup intact. Short localhost connection refusal during only-Web service restart, then dual FRESH and postcutover tests PASS, TRADING_MUTATION=NO.
- Independent production read-only audit: source 53 file/six static hash parity, Macro P1 app.py/pyc unchanged, root/ACL trusted, Web PID 1464262 active/FRESH/NONE with no further restart, existing BS/PAPER timers active.
- Live production no-fixture GET-only browser: S6 timeline 4/4 (1440,1200,768,390), MBL/STRK/CHIP modal, 80 CHIP chronological events/pagination, P2/P3 six-column Board 4/4, S4 upper trio 4/4, P4 STEP/OPEN 4/4, Sonar history 28/28 PASS. Older QA harness label assertion was updated to match intentional S6 T0 DATA_UNAVAILABLE wording; no Web code changed after cutover. Details: docs/operations/P4_P8_S6_PRODUCTION_POSTCUTOVER_VERIFIED_20261011.md.
- Source-backed historical T0 price and Sonar→Generation exact joins remain unavailable; current canonical READY/PAPER not inferred. Current Manual Entry Review next, no frozen S7 waiver or backend/trading changes; PR #1065 remains Draft.

### 2026-10-11 — P4/P8 M1 Current Manual Entry Review staged QA PASS; root gate pending

- Exact Web code commit b9ad1635326edfb3ac467834e625f4009ffef1bf, baseline production S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be; only existing candidate.html, candidate-workspace.js, candidate-workspace.css changed. Source-backend app.py/bytecode and BS/Sonar/READY/PAPER/BE/LIVE untouched.
- Candidate Workspace displays fresh closed 5M price, 5M/15M/1H close-to-close, backend-confirmed chart pivot/resistance observationally, 1H/4H BS structure only where available, BTC/USDT.D source freshness (including DEMO_KEY), source WHY/BLOCKER/NEXT and fail-closed RECHECK_REQUIRED. No synthetic BUY/SL/TP/READY.
- Scoped regression 351/351 PASS; staging four viewport browser 4/4 PASS, MBL/STRK/CHIP read-model 3/3 PASS, closed candle/stale/wrong symbol/future control PASS, cutover safety 4/4 PASS. Exact source and root-gate runbook docs/operations/P4_P8_M1_CURRENT_MANUAL_REVIEW_SOURCE_AND_RELEASE_GATE_20261011.md.
- Root stage-only helper (SHA256 4dc4b449707e711c17c9091dcffeb44d55eed9bf2fb6abead876464efdd161e5) and Web-only cutover/rollback helper (SHA256 afb3055ee78eaa7da9147a43701f619ab8abb5a22fc8fa1cb05c6cd68a392f33) prepared, not root-executed. Production still S6; frozen S7 unwaived, PR #1065 Draft.

### 2026-10-11 — P4/P8 M1B Current Review + Sonar modal UI refinement; source PASS, root stage pending

- Exact executable source cee42cc16e7e41e54b0a9df23cf5c53f38c09354; baseline active S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be. The earlier M1 b9ad163 root-staged release is superseded, NOT deployed, avoid two consecutive Web cutovers.
- Corrected nested Sonar modal scrollbar to one body-only scroll at desktop/mobile with fixed header/footer; 16s terminal failclosed Step DATA_UNAVAILABLE on stalled badge (late verified evidence only same symbol). Current Manual Review MBL/STRK/CHIP unchanged, no new READY/entry authority. Exactly 6 static file deltas of 53 Web source closure, app.py/pyc unchanged.
- 354/354 broad regression PASS, modal scroll browser 4/4, stalled badge fake-time browser PASS, M1 current review browser 4/4, three coin 3/3, cutover guards 4/4 PASS. Root-stage read-only source parity PASS; root stage and production Web cutover pending operator. Runbook: docs/operations/P4_P8_M1B_COMBINED_SONAR_MODAL_SCROLL_BADGE_ROOT_GATE_20261011.md.

### 2026-10-11 — M1B root-owned release independent QA PASS; controlled cutover pending operator

- Root operator supplied PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER. Independently verified exact SHA cee42cc16e7e41e54b0a9df23cf5c53f38c09354 and rollback S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, 53 Web source paths/six pinned changed static hashes, unchanged Macro P1 app.py/bytecode, root owner/trust/ACL and live S6 FRESH. No production restart/cutover.
- Root-release trusted Python HTTP health/live-root/six served assets, nine symbol histories, and four current Workspace GET PASS. Browser from immutable root release: Current Manual Review 4/4 and MBL/STRK/CHIP 3/3, Sonar modal one scrollbar/16s fail-closed 4/4, S6 historical timeline/P2-P3 Board/Priority-4 STEP/OPEN 4/4, S4 upper trio 4/4. Focused Positions showed unavailable in staging, no active-row Edit/Stop test fabricated. Earlier broad source regression 354/354 PASS, controlled cutover safety guards 4/4 PASS.
- Exact pinned Web-only root preflight/deploy/rollback operator command documented in docs/operations/P4_P8_M1B_ROOT_RELEASE_QA_AND_CONTROLLED_CUTOVER_20261011.md; script SHA256 d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2. Root preflight/deploy NOT executed as of this record, production still S6. Frozen S7 unwaived, no trading mutation, PR #1065 Draft.

### 2026-10-11 — P4/P8 M1B controlled production Web cutover and end-to-end QA FINAL PASS

- Exact root-staged Git code cee42cc16e7e41e54b0a9df23cf5c53f38c09354 is now active Web production (rollback S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be preserved). Operator PASS_P4_P8_M1B_CONTROLLED_WEB_CUTOVER and TRADING_MUTATION=NO, followed by independent active/FRESH Web PID 1495469, source 53/6 root parity, same backend app.py/pyc, two health checks.
- Live production read-only browser four widths 1440/1200/768/390 PASS for Current Manual Entry Review, historical 80-row pagination, modal single-scroll and failclosed 16s badge, Priority-4 STEP/OPEN, P2/P3 six-column Board, S4 Live Alert/Focused/Movers (Edit/Stop dialogs inspected no submit); MBL/STRK/CHIP 3/3; no fabricated READY, BUY, SL/TP. Source regression 354/354 PASS and 4/4 controlled cutover guards.
- Full canonical runtime evidence, source limitations and private screenshot paths: docs/operations/P4_P8_M1B_PRODUCTION_POSTCUTOVER_FINAL_VERIFIED_20261011.md. FINAL_STATUS=PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW. PR #1065 remains Draft/unmerged; frozen S7 unwaived, no BS/Sonar producer/Generation/PAPER/BE/LIVE changes.
