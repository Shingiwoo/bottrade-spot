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
