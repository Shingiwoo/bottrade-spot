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
