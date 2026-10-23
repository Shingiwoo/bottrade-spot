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

## Actual VPS deploy and runtime verification — 2026-10-23 15:29–15:30 WIB

- Source PR #1539 MERGED SHA 5b921e0c8d26964c32cc761d9dd2914fa945f402. Five new focused offline tests plus three relevant quota/429 regressions: 8 PASS, zero Binance requests.
- Exact merged Git source installed as immutable root-controlled G1B release /opt/bottrade-spot/releases/5b921e0c8d26964c32cc761d9dd2914fa945f402, with code SHA256 6504027c1ddc475679fb000512af09a9da6f8541822dfe3b55a21d6823b888db matching Git and reviewed Python venv cloned from prior no-network release.
- Only the static manually invoked spot-v4-s8-global-ip-governor-readiness.service was repointed. SentinelX agent connection interrupted during deployment, so a second **read-only** inspection verified source and service were already installed; no blind repeated installation. Then systemd-analyze verify and daemon-reload completed, unit remains static, User spotv4market UID977, PrivateNetwork=yes.
- One actual manual unit invocation returned Result=success, ExecMainStatus=0 and journal HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, live_ip_admission=false, all_senders_wired=false, market_requests=0, state_mutations=0, trading_mutations=0. This is correct **negative gate acceptance**, not evidence of active Binance governor or genuine next-minute probe in production.
- Original live BS/PAPER market brokers, Web, inert UID980 Micro HOLD broker, no-network Web governor UDS broker, and original BS/PAPER timers stayed ACTIVE. Web /health, /macro, /sonar HTTP200, /api/v2/sonar HTTP200 with 100 historic coins and truthful STALE, unauthenticated private Research Evidence HTTP401. Protected Micro and historical Sonar latest snapshots size/mtime unchanged.
- Confirmed NO file /etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json and NO live state /var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1. No Web/BS/PAPER source mode switched to governed and no live quota was reset from system time or invented records.
- Root-only rollback manifest mode0600: /opt/bottrade-spot/rollback/g1b-controlled-minute-probe-5b921e0c8d26964c32cc761d9dd2914fa945f402/rollback_manifest.json, storing previous static unit, exact source and unit hashes, real negative readiness journal and stop/restore/daemon-reload procedure.

## Immediate remaining live work

1. Wire fixed reviewed BS public exchangeInfo GET to begin_minute_probe/complete_minute_probe on the genuine next-minute response (one authorized probe, no fallback). Validate live minute boundaries, failed sends and forced 429/418 in a no-network test.
2. Independently attest whole egress-IP REST owner inventory, ensure Web /api.binance.com and BS/PAPER data-api market sends are protected under a reviewed shared budget with actual real quota bootstrap, no direct bypass and safe rollback.
3. Coordinate Web/BS/PAPER governed mode activation only once true runtime atomic reservation and Binance header observations PASS. Then introduce UID980 market-only real Micro request traffic under the same cap.
4. After natural fresh Micro/FAST cycles PASS, restore original protected nine-file Attention Sonar registrations/watermarks under a frozen single-writer restore and validate real fresh Web UI.

Final milestone: CONTROLLED_MINUTE_PROBE_CORE_DEPLOY_VERIFY_PASS / LIVE_GLOBAL_IP_GOVERNOR_HOLD / MICRO_SONAR_PRODUCER_HOLD.
