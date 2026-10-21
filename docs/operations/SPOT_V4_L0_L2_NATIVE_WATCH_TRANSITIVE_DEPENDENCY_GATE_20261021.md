# L0/S8 -> L2: native WATCH v1.1 transitive local Python dependency gate

Date: 2026-10-21. Terminal result: HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED. All work is SOURCE ONLY, no Stage/reader runtime cutover, no S8 release acceptance.

## Why original five source pins did not suffice

At source checkout Git main 6406338387738b28a0c078631045182401c49b94 (read-only local HEAD pinned by the gate) the original Unified BS Stage WATCH source still executes through the root-owned native bridge at /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py, SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542. The bridge attests five immutable release files under /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d. Only the intended native_pattern_lane_watch_source_v1.py of those five differs from Git (legacy v1.0 SHA cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20; Git candidate v1.1 SHA 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e). That is NOT whole-import-tree equivalence.

Static recursive AST inspection from the Stage entrypoint and original native WATCH module finds 21 reachable local Python source files in the original release vs 22 in Git. In addition to intended WATCH, unreviewed differences are:
- screener_v33/client.py: optional response telemetry import/callback when G1B env opt-in is enabled.
- screener_v33/spot_v4/causal_market_context_v1.py: changed contiguous CLOSED-15m calculation for 24-hour return.
- screener_v33/spot_v4/s8_market_only_egress_contract_v1.py: optional on_response observer callback during market-only HTTP.
- screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py: extra imported dependency present only in candidate Git, under optional telemetry branch.

These differences do NOT prove an existing exploit or defect. They mean a raw full Git checkout cannot be asserted equivalent to the original Stage executable except for one WATCH builder file. The optional module is statically included even if the original Stage child sanitized env does not request the opt-in. It is a separate review obligation, not permission to turn telemetry on or change exchange behavior.

## New on-demand audit and tests

The new source-only scripts/ops/spot_v4_l0_l2_watch_dependency_closure_audit_v1.py:
- validates the actual original root-owned SHA-pinned bridge/release, explicit bridge and future WATCH SHA, and optionally the exact reviewed local Git HEAD (no network/fetch);
- recursively parses AST import statements, including function-local and relative imports, for both Stage entrypoint and WATCH builder and local Python dependency modules;
- compares reachable local Python file sets and SHA256 values; fails CLOSED on unreviewed differences, added/missing modules, symlink/untrusted source, changed HEAD, or unresolved dynamic import calls;
- never imports or runs market/client/source code, never stages release, writes an exclusive JSON report under an already-existing protected directory with mode 0600, and grants NO S8 release or trading authority.

Ten hermetic stdlib unittest tests PASS: only WATCH difference allowed for source review, transitive client drift, newly imported lazy relative telemetry, market egress drift, missing original import, dynamic import, untrusted symlink, bridge SHA, WATCH SHA and reviewed Git HEAD mismatch.

Real VPS read-only receipt: /mnt/spot/research/ops_audit_receipts/root/l0_l2_watch_transitive_dependency_commit_pinned_20261021T0800Z.json (0600). Exact original bridge PASS; active 21 vs Git 22; 3 unexpected SHA drifts plus 1 added import; original WATCH v1.1 intended delta is separate. Result HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED. This audit is local source-only, NOT complete Python virtualenv, compiled/native wheel, interpreter linker, pip/site-packages, broker, kernel, credentials, full source supply-chain or independent rollback/ACL validation.

Original production BS service boundary observed read-only: User=root, NoNewPrivileges=yes, PrivateNetwork=no. Existing bridge sanitizes child environment with BLOCK_LIVE_ORDER=true, LIVE_TRADING=false and timeout=55 seconds. These are runtime facts but DO NOT qualify the current original service as an independently approved nonroot S8 candidate sandbox. No service changes performed.

## Next explicit release gates

1. Review a minimal isolated new immutable release preserving the original transitive dependencies byte-identically, changing only WATCH builder v1.1, OR review the three extra dependency changes plus newly imported telemetry in a separate, explicit release scope. Do not blindly deploy entire latest Git.
2. Verify full executable package dependency/native extension/wheel/pip pins, root and package ancestor ACLs, credentials, market egress, bounded parent budget and rollback separately; preserve original ledger v1.0 hashes and atomic append behavior.
3. Coordinate compatible native WATCH dual-schema reader for BOTTRADE Web port 8877 first; Webanalisa.service at port 8866 remains disabled. Any release/cutover requires a new independently approved L0/S8 runbook and tested rollback; this source-only PR does not authorize it.
4. Only after future authorized Stage v1.1 publication, observe natural original CUP_AND_HANDLE and SYMMETRICAL_PENNANT source geometry reasons. Then L3 movement stage and L4 independent FAST/MEDIUM/SWING.

Status: HOLD_EXECUTABLE_FULL_IMPORT_CLOSURE; L0/S8 and L2 PARTIAL. No service stop/restart; no market request, position/order, READY/PAPER/BE/LIVE, Webanalisa toggle or active source modification.


## 2026-10-21 - Minimal overlay without unreviewed Git dependency drift

Rather than promoting the full Git checkout with new market-client/egress/telemetry changes, a private non-executable source-only overlay preserving 21/21 original imported Python modules and changing only WATCH v1.1 has passed its local source parity review (nine new focused tests). No production deployment. See docs/operations/SPOT_V4_L0_L2_MINIMAL_WATCH_V11_INERT_SOURCE_OVERLAY_20261021.md.
