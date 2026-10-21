# L0/S8 - Original WATCH v1.1 Stage/reader release preflight

Date: 2026-10-21. Project: 8 Stage / 14 Pattern / 3 Lane. **Decision: HOLD**.

## Original source and current production contrast

L2 geometry-reason source PR #1375 merged signed native Stage WATCH schema v1.1 and Bottrade native-watch reader compatibility for v1.0/v1.1. This is source-only: no Stage runtime release, new canonical READY, PAPER or BE authority.

At 2026-10-21T06:49:39Z, pinned Git main was 10ffe57e88372a84b3bd3c125aabb07428935593. Its original native WATCH source SHA256 was 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e (SCHEMA_VERSION 1.1.0), and dual-schema Bottrade native reader SHA256 was f2bfe16d263dfc8d49c2d1ca2b1ffc6b4abc5a6c5d71fc344d28987593d46438.

The presumed service app source path /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py was **ABSENT**. Import resolution in the active BS app Python also could not find this module. This does NOT prove that no Stage WATCH writer is running; original signed v1.0 WATCH receipts continue to update naturally, most recently at 2026-10-21T06:46:54Z. **The effective original writer executable/source path is not yet established.** Do not copy source to the guessed app path or assume a stale worktree is the production owner.

Active Bottrade Web 8877 release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/p2a-two-stage-entry-recheck-ui-20261021. Its native reader SHA256 84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8, still strictly accepts schema 1.0.0. A v1.1 Stage writer release made without a compatible reader could cause observational data to disappear. Webanalisa 8866 is unrelated and remains disabled by explicit user request.

Original native ledger /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl has a valid last complete original WATCH schema v1.0 receipt, SHA256 canonical digest PASS, decision_authority NONE, execution_effect NONE, READY/PAPER/BE/LIVE effects false. This is neither proof of natural new v1.1 rejection reasons nor an actionable signal.

## New fail-closed audit only

Added scripts/ops/spot_v4_l2_watch_v11_runtime_preflight_v1.py. It is an operator-invoked read-only source-hash gate, not a collector, deployer or scheduler. Explicit inputs: true original Stage writer source path, current Bottrade native reader path, current original WATCH ledger path, two pinned Git source SHA256 values and a new protected output path. No service start/stop/restart, market requests, executable imports, writer changes, order, READY/PAPER or LIVE.

The gate requires exact producer/reader runtime hash matches to separately pinned reviewed Git code, Stage static SCHEMA_VERSION=1.1.0, and a bounded last complete signed v1.0/v1.1 non-authoritative WATCH ledger row. Inability to resolve the Stage writer, hash mismatch, partial ledger tail or forged trade effect returns nonzero process code 2, result HOLD_DO_NOT_DEPLOY_WATCH_V11. Even a complete match returns only SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY; deployment_authorized remains false and the real S8 security/release gate remains unfulfilled. It creates a new permission-0600 receipt atomically with NOFOLLOW/EXCL to reject overwrite.

Eight native stdlib unittest tests PASS, covering two valid signed schema versions, no source path, old producer schema, mismatched reader SHA, tampered receipt signature, forged READY, partial tail, protected output/no-overwrite and no execution authority. The real VPS run returned HOLD_DO_NOT_DEPLOY_WATCH_V11: Stage source unresolved, Bottrade Web SHA mismatch, existing original signed v1.0 receipt PASS. Protected result: /mnt/spot/research/ops_audit_receipts/root/l2_v11_source_runtime_gate_20261021T0650Z.json (mode 0600).

Operator example, READ ONLY, with exact verified runtime path and SHA pins refreshed from main before use:
  python3 -B scripts/ops/spot_v4_l2_watch_v11_runtime_preflight_v1.py --stage-source ACTUAL_STAGE_EXECUTING_MODULE --web-reader /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/native_watch_read_model.py --receipt-ledger /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl --expected-stage-sha 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e --expected-web-sha f2bfe16d263dfc8d49c2d1ca2b1ffc6b4abc5a6c5d71fc344d28987593d46438 --output /mnt/spot/research/ops_audit_receipts/root/UNIQUE_NEW_REPORT.json

The above frozen SHA values are not evergreen pins; review actual current Git main and runtime before every future release.

## Correct next step

1. Find the **real** effective Stage WATCH writer/executable and imported source via read-only timer/service/process + existing code call chain and log proof, not by assumption. Investigate why signed v1.0 source still advances while the expected app package module is absent. No service interruption.
2. Stage a coordinated immutable release plan for original Stage writer v1.1 plus native Bottrade reader v1.0/v1.1 with separately pinned SHA, full S8 test/security trust, receipt-schema coexistence, signed immutable archive continuity, and tested rollback. Never change the active Stage producer before the legitimate consumer is compatible.
3. Before calling it a full L2 natural acceptance, observe real *future* v1.1 closed-bar geometry reasons for SYMMETRICAL_PENNANT and CUP_AND_HANDLE. Existing 944 signed historical v1.0 receipts cannot provide missing reason codes, and synthetic positives are not natural acceptance. Do not relax detector thresholds.
4. Then L3 causal movement stage and L4 independent MEDIUM/SWING parent/qualified child work; do not divert into BE order sizing.

Bottrade Web 8877, Unified BS and Signal Dev timers were ACTIVE throughout. Webanalisa 8866 stayed OFF. This session performs no runtime/source cutover, stop/restart, READY/PAPER/BE/LIVE or Binance order.


## 2026-10-21 14:04 WIB — Active original immutable Stage owner FOUND (supersedes guessed path)

Current corrected original Unified BS owner chain: spot-v4-unified-bs-v1.service runs /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py, which invokes _run_unified_opportunity_stage_receipt_sidecar after upstream PASS. Environment SPOT_V4_ACTIVE_NATIVE_WATCH_MODE=WATCH_ONLY is confirmed without exposing secrets. The parent calls /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py, SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542 (root-owned, mode 0644). This verified existing bridge launches an immutable child at /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d/ using the release's venv Python, setting PYTHONPATH to release/app and calling scripts/spot_v4_unified_opportunity_v1.py with --stage-receipts-only --emit-native-lane-watch. The actual Stage WATCH model source is /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d/app/screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py, schema 1.0.0, SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20.

The bridge's FIVE source SHA256 pins were read as literal AST constants and checked against all actual root-owned release files (not imported, executed or written). All five PASS. This corrects the earlier guessed app-path unresolved finding. Do NOT overwrite the active immutable release in-place or fabricate a missing source in app. Source-tree/bridge proof does not alone constitute independent S8 ancestor/ACL/credential/rollback approval.

Preflight utility adds optional --active-bs-bridge path. With it, the gate verifies active bridge release ID, its exact five immutable file SHA pins and the requested Stage source path must match the bridge's executing Stage model. Four additional hermetic tests cover good release, tampered pinned file, wrong otherwise-hash-identical Stage path and symlink/malicious bridge; 12/12 tests PASS. Without this optional input, the tool explicitly reports owner provenance NOT_VERIFIED, so historic interface remains usable for source-only review but cannot prove executing owner.

Real protected rerun at 2026-10-21T07:03:59Z: active bridge PASS_ACTIVE_IMMUTABLE_STAGE_BRIDGE_PINS with 5/5 pins; old native Stage vs new Git v1.1 SHA WAIT_RUNTIME_GIT_SHA_MISMATCH; old Bottrade 8877 read-model vs new Git dual-schema SHA WAIT_RUNTIME_GIT_SHA_MISMATCH; original signed v1.0 WATCH PASS_EXISTING_SIGNED_NONTRADING_WATCH. Overall HOLD_DO_NOT_DEPLOY_WATCH_V11; deployment_authorized=false. Protected receipt /mnt/spot/research/ops_audit_receipts/root/l2_v11_active_bridge_exact_release_audit_20261021T0710Z.json, mode 0600. The original WATCH ledger naturally advanced to 2026-10-21T07:01:41Z, still schema 1.0.

Remaining real L0/S8 task: build and vet a NEW immutable Stage release and coordinated Bottrade native dual-schema Web release, with full source trust/ACL/credential safety, per-file bridge pin review, backwards-compatible original receipt ledgers, tests, authorized rollback and production acceptance. Only then accept natural new v1.1 geometry reason distribution for SYMMETRICAL_PENNANT and CUP_AND_HANDLE. No runtime file, service, READY/PAPER/BE/LIVE or Binance order changed here; Webanalisa 8866 remains disabled, Bottrade 8877 stays active.


### Additional mandatory active bridge source pin
The enhanced bridge mode additionally **requires an explicitly reviewed SHA256 of the bridge itself** via --expected-active-bridge-sha, rather than trusting its own embedded PINS as sufficient proof. A missing or changed bridge hash fails closed even when all release files and Stage target hashes match. Intermediate Python package directory ancestors within the immutable release must be root-owned and not group/world-writable or symlinked. Five pinned release source files and the bridge source are attested separately; this is still not the full S8 trust/permission audit. A new negative-control test covers missing/mismatched bridge SHA, total 13 focused tests. Frozen active bridge source SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542.


## 2026-10-21 — One-file source-delta review follow-up

Original five-file immutable Stage release pins all matched, and four source files are identical to Git; only the native WATCH builder changes for v1.1. Separate fail-closed offline single-delta test and three pure builder parity fixtures plus private v1.0/v1.1 ledger coexistence test PASS (11 new focused tests); no executable release or Web cutover occurred. New independent gate: docs/operations/SPOT_V4_L2_WATCH_V11_SINGLE_PINNED_DELTA_REVIEW_20261021.md. L0/S8 still HOLD.
