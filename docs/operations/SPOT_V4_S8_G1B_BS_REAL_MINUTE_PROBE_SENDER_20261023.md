# G1B real BS exchangeInfo reserved-minute sender integration

Date 2026-10-23 WIB. Scope: source path of currently running market-only BS, no additional Binance client, no changes to account/trading/BE/LIVE.

## Audit

The durable G1B core under PR #1539 supports reserved next-minute public exchangeInfo probes, but no actual broker was using that method. Existing PAPER and BS sessions run explicit mode=direct; Web also direct, separate Web governor broker has no network privileges, Micro UID980 is deny-only. Real Binance exchangeInfo REQUEST_WEIGHT=6000/min observed from BS, but whole-public-IP sender inventory and live attested budget are absent. Official Binance Spot limit and 429/418 docs: https://developers.binance.com/en/docs/products/spot/rest-api .

## Repair

- In optional governed mode, the real BS final Session GET hook attempts normal reserve. If denied, ONLY fixed kernel BS owner UID979 public exchangeInfo may attempt begin_minute_probe. Core verifies actual next minute, unique identifier, no unsettled prior requests/ban, fsyncs intent BEFORE a market GET. No PAPER, Micro, arbitrary root or other endpoint may initiate a minute rollover.
- Then the original TLS market-only GET executes exactly once. On 200 the wrapper stores real status and header until the original existing bounded decoder successfully decodes exchangeInfo JSON. The BS broker handler then calls the guarded session same-response completion, passing the decoded rateLimits plus the real response header to complete_minute_probe. On invalid JSON, failed/429/418 response, unobserved request or uncertainty, deny/poison; no retry or direct fallback. Normal same-minute GET uses original reserve -> one GET -> observe.
- Without opt-in, guarded_public_session returns exact original Session and unchanged direct transport. Existing PAPER frozen contract/broker SHA preserved. Web, Micro and historical Sonar untouched.

## Focused QA, scoped deployment

Five new offline tests on actual BS handler: matching reserve/probe/one GET/decode/commit ordering, PAPER owner rejected, malformed JSON blocked, 429 blocked, and normal same-minute 200 unchanged. Eleven existing real sender and BS singleflight checks retained, 16 total PASS.

Merge exact source to Git, clone current reviewed BS app tree, change ONLY guarded source hook and actual BS handler, pin one new mode=direct BS systemd drop-in and restart only BS. Accept only if original BS Unix owner and genuine upstream HTTP200+1m header return, PAPER/Web/Micro/timers unaffected, protected Sonar state unchanged. Root-only rollback manifest and Git runtime documentation mandatory. Do not activate governed mode until whole-IP Web/BS/PAPER admission is attested, dynamic budget is actually initialized and every direct request bypass is blocked.

## Remaining milestones

1. Full actual shared-egress-IP Binance sender inventory, enforceable no-bypass network boundary and real dynamic budget.
2. Coordinated Web/BS/PAPER governed cutover with actual minute rollover and rate-limit receipts plus rollback.
3. Activate Micro UID980 guarded real market producer; verify multiple natural fresh cycles.
4. Freeze canonical Sonar writer, restore original nine-file history and verify full registration/watermark provenance and fresh Web /api/v2/sonar.

Predeploy verdict: BS_REAL_RESERVED_MINUTE_HOOK_QA_PASS / GLOBAL_IP_GOVERNOR_LIVE_HOLD / SONAR_LIVE_HOLD.

## Actual scoped production rollout — 2026-10-23 16:01–16:05 WIB

- PR #1541 merged at Git SHA 39e4d433c8c5612a7254545a77cccf19c4e44cbe. Source QA five new true BS decode/rollover tests plus 11 existing BS real-sender/singleflight regressions = 16 PASS.
- Cloned the *actually running* protected BS app release /opt/bottrade-spot/releases/g1b-bs-real-ip-diagnostic-5ff3177b-20261023/app into /opt/bottrade-spot/releases/g1b-bs-rollover-hook-39e4d433-20261023/app. Exactly THREE Git-pinned files changed: actual BS broker handler (SHA256 4a3acf6585ece8663f7ff6fb0c3e78e4e8167c4c961f13653947af5625daf769), governed outgoing GET hook (SHA256 06bec43d885096632a72efb469d119b2b09ecc1336f98e541b681c98bea5659f), and durable actual-minute quota core (SHA256 6504027c1ddc475679fb000512af09a9da6f8541822dfe3b55a21d6823b888db). Whole-tree SHA comparison verified all other existing BS files unchanged; PAPER frozen SHA source remains untouched.
- Reviewed direct-mode source parity as actual UID977, and verified the opt-in governed-mode without complete policy failed BEFORE any network send.
- Installed ONLY systemd drop-in /etc/systemd/system/spot-s8-public-market-bs.service.d/96-g1b-bs-real-minute-probe-source-20261023.conf, with SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct, original broker peer UID979 and socket path, same prior Python venv. Restarted only BS, then verified current process PID1812236 ACTIVE, socket UID977:GID973 mode0660 and no other broker restart.
- The immediate post-restart socket stat raced process initialization; the second read-only check verified socket existed, service running, no restart and naturally flowing normal market responses. Current-PID live journal contained 165 genuine public Binance HTTP200 responses (161 KLINES, 3 TICKER_24H, 1 EXCHANGE_INFO), all with actual 1m IP weight headers. Runtime receipt correctly says live_quota_governor=false; no false claim of active governed mode.
- PAPER, Web, inert UID980 Micro broker and separate no-network governed-Web UDS broker stayed ACTIVE. Web /health, /macro, /sonar and /api/v2/sonar HTTP200 with truthful Sonar STALE, 100 historical coins; private Research Evidence unauthenticated HTTP401. Protected Micro latest size380927, epoch mtime1791690090 and original Sonar latest size273989, epoch mtime1792623103 unchanged.
- Root-only rollback manifest mode0600 at /opt/bottrade-spot/rollback/g1b-bs-rollover-hook-39e4d433c8c5612a7254545a77cccf19c4e44cbe/rollback_manifest.json includes live unit receipt, exact pinned hashes and scoped remove-only-new-number96-dropin/daemon-reload/restart BS instructions.

## Acceptance split and next

BS_REAL_RESERVED_MINUTE_SENDER_SOURCE_DEPLOY_VERIFY_PASS. LIVE_G1B_ALL_IP_GOVERNOR=HOLD because the running Web, BS, PAPER all remain direct and the complete operator-authenticated same-egress-IP owner coverage and live quota ledger do not exist. MICRO_PRODUCER=HOLD; ATTENTION_SONAR_LIVE=HOLD.

Remaining stages: enforceable complete-IP REST egress attribution/no-bypass; coordinated actual Web+BS+PAPER governed mode/correct first-minute bootstrap, normal minute rollover and 429/418 acceptance with rollback; admit UID980 real market producer for fresh Micro/FAST; restore nine-file historic Sonar registry under one frozen writer, validate watermarks and naturally fresh Web UI.
