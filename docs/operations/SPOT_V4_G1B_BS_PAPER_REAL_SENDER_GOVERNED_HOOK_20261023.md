# S8 G1B actual PAPER/BS sender integration — opt-in quota hooks

Date: 2026-10-23 WIB. Milestone scope: install guarded public sender code on existing S8 broker channels; never alter trading/order/account or historical Sonar.

## Audit

- PAPER is a SHA-pinned frozen public-only Unix broker wrapped with actual sender telemetry. Its existing broker and market egress SHA bytes differ from the latest Git tree, and MUST remain frozen in any candidate runtime release. Its current wrapper is scripts/ops/spot_v4_s8_paper_public_sender_receipts_v1.py.
- BS is the separately deployed bounded singleflight source scripts/ops/spot_v4_s8_public_market_bs_singleflight_v1.py. Each sends directly to Binance data-api and neither currently reserves in the global G1B core.
- Web governed Unix transport and isolated broker are installed but Web remains direct REST. Complete real-IP attestation and dynamic bootstrap are absent. Binance IP REST header and 429/418 obligations: https://developers.binance.com/en/docs/products/spot/rest-api.

## Repair

- Added scripts/ops/spot_v4_s8_g1b_governed_session_v1.py: an exact fixed-owner wrapper at each actual outgoing requests.Session.GET. BS owner UID979 and PAPER owner UID978 are source constants, never client packet fields.
- Default sender mode (no SPOT_V4_G1B_PUBLIC_SENDER_MODE flag) returns the same original session unchanged. Unsupported explicit modes block.
- Optional mode governed initializes UID977 protected LockedIPGovernor with verified full-owner root attestation and IP ledger. Missing policy or state denies before any HTTP. Validates market-only fixed data-api HTTPS URL, known GET route/params, no redirect, no arbitrary headers/credentials and exact existing timeout/signature; reserves per owner with unique ID BEFORE one upstream GET, observes actual response status/header BEFORE returning JSON; uncertain upstream errors permanently poison global budget until operator recovery. No automatic retry or direct fallback.
- Original BS bounded concurrency/singleflight, PAPER frozen source and both SO_PEERCRED peer admission boundaries remain unchanged. This code does NOT bootstrap policy, claim a valid rate budget or trigger Sonar producer.

## QA and rollout

- Five focused offline new source tests: original direct behavior, invalid owner, fail-closed missing policy, reserve→GET→observe ordering/unique IDs, uncertain HTTP poison and private/invalid path denial. Also 18 relevant original BS/PAPER regressions; total 23 PASS. No new Binance requests.
- Only deploy the source-pinned mode-direct runtime **one broker at a time** after merge, with original frozen PAPER modules overlaid from protected prior production release and SHA checks retaining their expected values. Save prior effective systemd unit paths and rollback. Require live broker socket, natural REST 200 and used-weight headers, original S8 timers and Micro/Sonar state unchanged.
- Do NOT set governed mode until full real-IP Web+BS+PAPER same-ledger cutover and no-bypass acceptance has passed. LIVE GOVERNOR and SONAR remain HOLD.

## Future acceptance

Root-verified all-sender inventory, fresh real Binance dynamic request-weight/bootstrap, atomic Web+BS+PAPER admission without bypass, rollback and ban handling; then allow UID980 real Micro data and natural FAST cycles. Restore original nine-file 954,546,364-byte Attention Sonar historical cohort with single canonical writer, registration identities/watermarks and actual fresh Web source before SONAR PASS.

Status: BS_PAPER_SOURCE_HOOK_TEST_PASS / PROD_BROKER_DIRECT_DEPLOY_PENDING / LIVE_GLOBAL_IP_HOLD / SONAR_LIVE_HOLD.

## Actual production deploy and verified runtime — 2026-10-23, 14:48 WIB

Source PR #1534 merged SHA 58f188649c8fab92b0376911a89c880514d637c0. The new hook had five focused new offline tests plus 18 existing PAPER/BS behavior tests, total 23 PASS.

Exact actual-broker source overlays from the two previously live reviewed immutable app trees, preserving all other runtime files:
- PAPER: /opt/bottrade-spot/releases/g1b-paper-governed-hook-58f18864-20261023/app
- BS: /opt/bottrade-spot/releases/g1b-bs-governed-hook-58f18864-20261023/app

Pinned to merged Git exact SHA contents: scripts/ops/spot_v4_s8_g1b_governed_session_v1.py (SHA256 5f746d10e09ac5ad91ac9e629370e36b8c8eeadd236beac59696452f53f15a24); scripts/ops/spot_v4_s8_public_market_bs_singleflight_v1.py (BS); scripts/ops/spot_v4_s8_paper_public_sender_receipts_v1.py (PAPER); the current shared-IP core, Web public REST weight parser, and market-only weight gate. A missing old PAPER weight-gate dependency was found during pradeploy import smoke and explicitly added from the same reviewed Git commit BEFORE touching production. Frozen PAPER broker SHA256 74f741e7a19f2c6c9029e78431593be9c97f4234550d968ac3f4ded5cfbd8230 and frozen contract SHA256 e22f57a1d757f62b68f6b70c9c958e17ca16f1e68432971fa132693ef2a43724 stayed identical to prior PAPER production. Runtime import/frozen checks and missing-policy fail-closed smoke PASS as UID977 for both owners, no Binance requests.

Deploy sequence: install a new root-owned systemd drop-in number 93 for PAPER, validate full effective service unit, restart PAPER, verify ACTUAL current process PID1781216, socket owner UID977 GID972 mode0660, and 14 NATURAL PAPER Binance HTTP200 responses with corresponding real 1m used-weight headers. Only after PAPER PASS, add separate root-owned number 93 drop-in for BS, validate full effective unit, restart BS, verify current PID1781490, socket owner UID977 GID973 mode0660, and 13 NATURAL BS Binance HTTP200 receipts with 1m headers. Their original systemd service privileges/UIDs, source singleflight, frozen PAPER contract, and source receipt telemetry remained intact. Both service processes have explicit SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct; G1B reserve/observe hook source is installed but **NOT ENGAGED IN LIVE MARKET EGRESS**.

After both deployments, Web /health, /macro, /sonar and /api/v2/sonar HTTP200; Sonar UI remains truthful STALE with 100 historic coins; private Research Evidence unauthenticated HTTP401. Existing Web, BS, PAPER, UID980 inert Micro broker, isolated governor-web socket, and both original BS/PAPER timers remain active. Protected Micro latest size380927 and epoch mtime1791690090, legacy Sonar latest size273989 and epoch mtime1792623103 unchanged. No READY/PAPER/BE/LIVE state, order or historic Sonar data mutation.

Real G1B whole-IP operator attestation /etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json and associated live ledger /var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1 remain ABSENT, so do not claim full admission based on successful mode-direct traffic.

Root-only mode0600 rollback manifest /opt/bottrade-spot/rollback/g1b-real-senders-58f18864-20261023/rollback_manifest.json stores SHA parity, prior effective PAPER/BS unit configuration, current process source modes and exact scoped removal of only the two new number 93 drop-ins plus daemon-reload/restart of original units. No Web or historic Sonar rollback is needed.

Next milestone must establish authenticated real-IP inventory/limits/bootstrap, coordinated Web and both BS/PAPER source switches from direct to governed without a bypass, monitor real shared budget headers and 429/418 safely, then authorize UID980 real market producer and restore nine-file Sonar history with provenance and watermarks.

Final: PAPER_SENDER_HOOK_DIRECT_DEPLOY_VERIFY_PASS / BS_SENDER_HOOK_DIRECT_DEPLOY_VERIFY_PASS / LIVE_GLOBAL_IP_GOVERNOR_HOLD / SONAR_LIVE_HOLD.
