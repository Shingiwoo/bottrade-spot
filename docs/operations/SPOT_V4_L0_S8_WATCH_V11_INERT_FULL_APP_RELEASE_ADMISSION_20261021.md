# L0/S8 WATCH v1.1 — guarded full-app immutable source admission

Date: 2026-10-21 WIB. Status: SOURCE INTEGRITY PASS, OPERATOR APPROVAL HOLD, NO PRODUCTION RELEASE. This is not an executable S8/rollback or native writer cutover authorization.

## Frozen audited inputs

- Current original Unified BS Stage app: immutable root-owned release ae933d84a15888a24151c02f83310042b1e15a3d/app. Contains 2,958 regular root-owned files, no symlink or group/other writes. Deterministic full-source [path, SHA256, numeric file mode] SHA256 39ceda87e8e2d7d806750c68220b094558a1d330b426fb81fd19830c08490982.
- Active original WATCH builder v1.0 SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20. Original active bridge SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542.
- Previous root-private inert complete source snapshot: /mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-v11-full-app-source-20261021T1859WIB. All 2,958 file digests verified, exactly 2,957 original-identical and only screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py changed to reviewed WATCH v1.1 SHA256 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e. Private manifest S8_FULL_APP_FILES.sha256.json SHA256 30137c769fdc34a525c9aa67f8fa1c74f6a22b94897cc395d624e9f3cb60e6d0, mode 0600; snapshot source files mode 0600.
- Proposed new target /opt/bottrade-spot/releases/b6834f67acda092a53fa57bb9180762a8ad8f3fa is ABSENT. Original Unified BS and Signal Dev timers and Bottrade Web 8877 remain active; Webanalisa 8866 remains intentionally inactive/disabled.

## New source-only gated operator

scripts/ops/spot_v4_l0_s8_watch_v11_full_app_inert_release_admission_v1.py has TWO modes:

1. DEFAULT --mode preflight: read-only. Rehashes original 2,958 files and exact original numeric modes, pinned full original tree fingerprint, snapshot 2,958 source hashes and manifest SHA, inert receipt nondeployment fields, and EXACT one WATCH builder change. Rejects file/set/owner/mode differences, source symlinks, unexpected file additions, and any existing target path.
2. EXPLICIT --mode stage-source-only: NOT RUN on original VPS and requires a separately reviewed, root-owned 0600 approval file at /etc/bottrade-spot-s8/watch-v11-source-only-approval.json. Approval must authorize ONLY_STAGE_NEW_INERT_FULL_APP_SOURCE_NO_VENV, exact original+new release IDs, frozen source/manifest SHA values, allow_source_stage_only true, allow_venv false, allow_cutover false, allow_live_orders false, and a meaningful independent review reference. No tool in this PR creates that approval file. Root-authored JSON alone is not cryptographic proof of independent reviewer consent.

Only under a future independent approval, a root operator would copy the reviewed source snapshot to a newly allocated random protected TEMP directory under the fixed /opt releases root, restore only original file modes, rehash all 2,958 paths and modes, add root-private no-authority manifest/receipt, and publish using Linux renameat2(RENAME_NOREPLACE). It must fail without overwriting any existing release and never falls back to an ordinary replacing rename. It cleans up only its own freshly created temporary directory upon failure. It does NOT copy the old stale-path venv, run pip, create venv, update service/bridge/active ledgers or call Binance/trading endpoints.

## Real read-only preflight evidence

VPS protected root-only audit:
 /mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_complete_source_admission_preflight_20261021T1220Z.json
Mode 0600. Result HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT (expected read-only exit 2): source_verified=true, source_file_count=2958, unchanged_file_count=2957, exactly one intended WATCH change, operator_approval_verified=false, source_stage_executed=false and deployment_authorized=false. /opt target still ABSENT.

19 new hermetic unit tests PASS: valid preflight, synthetic approved source-only temporary staged file/mode/manifest match, missing approval, overbroad venv/cutover/live permission, original/snapshot hash drift, unlisted file/symlink, forged second source change, bad manifest hash, unsafe path, pre-existing target and Linux renameat2 no-overwrite. The synthetic approved stage test uses only a private TemporaryDirectory, never /opt.

## Important remaining prerequisites

- Independently review merged operator SHA+source, original immutable Stage source and rollback continuity, exact full source and restored mode policy, and issue an explicit separately scoped root approval before any REAL stage-source-only invocation. NO such approval was issued in this session.
- An inert full source release is NOT an executable S8 release. Separate VENV-only approval and exact Python 3.14 interpreter, 18 SHA-pinned wheel files, PEP508 graph, native/ELF dependencies and correct launcher paths are required before future pip/venv.
- Complete public-only market AF_UNIX broker/credential/network isolation, kernel ACL and transactional rollback, the original parent Stage timeout, signed WATCH v1.0 ledger continuity, plus the native Bottrade Web 8877 v1.0/v1.1 reader-FIRST release prior to any writer v1.1. Webanalisa 8866 must remain disabled. L2 natural CUP_AND_HANDLE/SYMMETRICAL_PENNANT reasons and L3/L4 remain pending.

Official Binance Spot REST general security docs reviewed 2026-10-21: https://developers.binance.com/en/docs/products/spot/rest-api . They distinguish public NONE from signed TRADE requests. This code neither invokes Binance nor changes authentication/order logic.

Terminal: SOURCE CHECK PASS, ROOT SOURCE STAGE HOLD; EXECUTABLE L0/S8 HOLD, L2 PARTIAL. No active/runtime service changes.


## 2026-10-21 — Additional read-only L0/S8 preapproval rollback gate

New read-only original VPS inventory verifies 2958 source files, five systemd units and original native writer/bridge/Web reader/ledger/venv hash state. 16 synthetic tests PASS. Current original Unified BS is root with direct network, and neither service nor growing v1.0 ledger rollback has been rehearsed: explicit OS/TRUST/ROLLBACK HOLD, no automatic source approval, /opt stage or VENV. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md.
