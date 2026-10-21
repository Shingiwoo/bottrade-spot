# L0/S8 — Single-pinned-file WATCH v1.1 candidate delta review

**Date**: 21 October 2026. **Owner**: existing original Unified BS Stage WATCH producer; source-only readiness, NO production release. The governing 8 Stages / 14 Patterns / 3 Lanes roadmap remains L2 PARTIAL until natural evidence and independent L0/S8 acceptance.

## Live source baseline, not an assumed app import

At the frozen first reviewed main Git source SHA e4f596aeb67b95ef75073c3fd7c900647fd5d17c, existing original Unified BS runs its Stage WATCH through root-owned active bridge /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py, SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542. The bridge references root-owned SHA-pinned immutable child release /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d, original WATCH schema 1.0.0. The active release was left untouched.

All **five** original bridge-pinned source files matched the bridge hashes. Independently comparing the same five relative paths with reviewed Git found **exactly one changed file**:

- Four byte-identical originals: scripts/spot_v4_unified_opportunity_v1.py; screener_v33/spot_v4/native_watch_ledger_rotation_v1.py; screener_v33/spot_v4/unified_opportunity_v1.py; screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py.
- Only one new native WATCH Stage receipt builder: screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py, immutable v1.0 SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20 -> reviewed source-only Git schema v1.1 SHA256 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e.
- Candidate dual-schema Bottrade native-watch reader source Git SHA256 f2bfe16d263dfc8d49c2d1ca2b1ffc6b4abc5a6c5d71fc344d28987593d46438. The production reader is older SHA256 84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8 and still v1.0-only.

These hashes represent an observed source cohort at one point in time. Refresh exact main/release/bridge hashes when preparing a future reviewed release; no permission is inferred from this comparison.

## New offline, fail-closed one-file delta gate

Added scripts/ops/spot_v4_l2_watch_v11_single_delta_gate_v1.py and tests/test_spot_v4_l2_watch_v11_single_delta_gate_v1.py. The on-demand utility:
- checks the effective original Stage bridge with existing read-only AST + root-owned immutable release five-file source SHA pin attestation, and separately checks the reviewed bridge SHA;
- insists the exact original five-file pin set has **no unexpected files**, exactly four are unchanged in candidate Git and the only allowed delta is the native WATCH builder;
- checks old/new schema v1.0/v1.1; only the builder's AST may change, and exactly one pure causal-reason helper can be added. All existing other Stage builder functions must be AST-identical;
- verifies the reviewed candidate WATCH and Web dual-reader Git-source hashes;
- emits a new, exclusive protected JSON report (mode 0600) with no overwrite; on failures returns nonzero HOLD. Even source delta PASS sets deployment_authorized=false and s8_release_approved=false.

Actual offline VPS read-only result: PASS_ONE_PINNED_STAGE_BUILDER_DELTA_REVIEW_ONLY. Root-protected evidence /mnt/spot/research/ops_audit_receipts/root/l2_watch_v11_single_delta_preflight_20261021T0723Z.json (0600). This is NOT a release manifest acceptance for an executable candidate and is NOT a new immutable venv, security barrier, staged release directory or production cutover.

## Test evidence and bounded limitations

**11/11 new focused unittest methods PASS**:
- Exact five-file scope and one legitimate delta with no runtime source writes.
- Any second changed original source, tampered active pinned file/bridge, wrong new schema/source hash, arbitrary new function or unexpected existing function mutation -> HOLD.
- CLI failure creates private output and refuses to overwrite.
- **Three direct pure v1.0 vs v1.1 builder parity fixtures**: positive HTF evidence, denied Generation, future D1 cutoff. Excluding only the intentional new schema version, new per-pattern diagnostic and therefore receipt signature, all legacy original statuses, lane facts, identity and chronology remained identical. All fixtures are synthetic and do NOT prove naturally observed L2 pattern confirmation.
- **One test of original native ledger module using a private temporary directory** appended properly signed v1.0 and v1.1 receipts, verified coexistence and uniqueness and refused duplicate. The original immutable v1.0 WATCH pure builder was copied byte-identically into a non-production tests/fixtures reference (hash cd01a7...), so CI tests do not need access to VPS immutable paths.

Existing 13/13 Stage active bridge preflight and original L2 dual-schema reader/reason tests were validated in earlier sessions, not counted as new tests above. No claim of full repo pytest or deployed Web browser acceptance.

## Independent L0/S8 release gates still OPEN

1. **New** root-trusted immutable Stage release, with immutable full release/app/venv, pinned five originals including the one changed WATCH SHA. No in-place modification of original release, live bridge/environment or original Unified BS executable.
2. Independently audit entire executable dependency closure, ancestor permissions, credentials, rate limits, same-parent time budget, source trust and original Stage ledger atomic rotation; run isolated no-order tests and verify rollback identity.
3. Prepare and accept a compatible immutable Bottrade Web native reader **first**, with strict v1.0/v1.1 source identity and fail-closed receipt validation. Bottrade Web runs on port 8877; **Webanalisa** is a separate intentionally disabled service on port 8866 and must not be activated.
4. Only under a separate authorized, complete L0/S8 release runbook may the original Stage bridge be re-pinned to a new immutable child. Protect the old source/reader and full rollback; no changes to trading/order, canonical READY/PAPER/BE/LIVE, Sonar or Signal Dev admission.
5. After a genuine approved release, analyze fresh original v1.1 geometry rejection reasons for CUP_AND_HANDLE and SYMMETRICAL_PENNANT before closing L2 natural evidence and proceeding to L3/L4 MEDIUM/SWING.

**Current production status: HOLD**. Existing original BS, Signal Dev and Bottrade Web remain active and untouched. No Binance call, market replay, source receipt rewrite, service/timer action or order occurred in this source-only change.


## 2026-10-21 — Five pins are NOT whole import-tree parity

A subsequent read-only local AST dependency closure review found 21 original vs 22 candidate local Python source modules, including 3 unrelated changed modules and 1 newly imported optional telemetry module beyond the WATCH builder. The original five-file-only result remains a valid NARROW source fact but not a release-wide equivalence claim. See docs/operations/SPOT_V4_L0_L2_NATIVE_WATCH_TRANSITIVE_DEPENDENCY_GATE_20261021.md. Full Git HEAD executable cutover is HOLD.
