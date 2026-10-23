# S8 G1B — safe real Binance minute rollover reservation

Date 2026-10-23 WIB. Scope: next-minute exchangeInfo reserved intent and actual upstream receipt reconciliation; no live automatic sender.

## Audit

- Current Web, BS, PAPER sends still operate in direct mode. UID980 Micro is deny-only. Root-attested complete-IP sender inventory and live global ledger are ABSENT. Natural BS same-response exchangeInfo confirmed actual REQUEST_WEIGHT=6000/min at 15:08 WIB, NOT continuous governor admission.
- Existing LockedIPGovernor.bootstrap accepts a genuine new-minute exchangeInfo response but normal reserve denies when the minute changes. Without an authorized new-minute control-plane permit, any real governed cutover would deadlock at the first minute boundary.
- Official Binance docs: https://developers.binance.com/en/docs/products/spot/rest-api#limits . Request-weight is per IP; exchangeInfo rateLimits and X-MBX-USED-WEIGHT-1M are real response sources; 429/418 require Retry-After.

## Repair

- begin_minute_probe can permit ONLY fixed BS UID979 to perform one **reviewed public exchangeInfo** next-minute GET. The method performs NO network calls and grants no market data outside the reviewed broker. Existing kernel SO_PEERCRED binding remains mandatory in the eventual sender.
- Persist exactly one next-minute bootstrap probe identifier/minute/issued timestamp under the same locked fsync ledger BEFORE any HTTP request. Untrusted root UID0, PAPER/Micro, duplicate/restarted probe, unsettled prior requests, wrong minute and blocked ledger are rejected.
- complete_minute_probe only commits a matching authentic response, with real dynamic 1m REQUEST_WEIGHT limit from same successful Binance exchangeInfo body, validated real 1m header, exact ID/minute and bounded timing. It retains 20 exchangeInfo weight as already spent under BS cap and uses observed header as a conservative floor. Invalid/uncertain response poisons budget until operator recovery, never auto-retries.
- Existing four-owner caps, response out-of-order rules, trading and private API prohibitions unchanged. No new timer, service, socket or actual market request is introduced.

## Acceptance

Five targeted source tests and three existing core regressions: 8 PASS, no Binance network. Deploy immutable Git SHA release and repoint ONLY manual static no-network G1B readiness unit; require UID977 negative journal HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, no writes/requests, unchanged active Web/BS/PAPER/Micro and historical Sonar state. Root-only rollback and postdeploy Git docs mandatory.

## Still required for LIVE and SONAR

- Wire the existing BS natural exchangeInfo sender to begin and complete minute probe with actual bounded TLS response, no direct/fallback path.
- Independently attest the complete same-public-IP Binance REST owner inventory and network egress/no-bypass across Web/BS/PAPER and possible external tenants. Initialize the real global ledger and coordinate strict cutover, test minute rollover + 429/418 + rollback.
- Activate Micro UID980 real market fetch only after LIVE GOVERNOR PASS; then restore nine original Sonar files with source registration and watermark consistency, and verify naturally fresh UI status.

Verdict: CONTROLLED_ROLLOVER_SOURCE_QA_PASS / REAL_GOVERNOR_LIVE_HOLD / SONAR_LIVE_HOLD.
