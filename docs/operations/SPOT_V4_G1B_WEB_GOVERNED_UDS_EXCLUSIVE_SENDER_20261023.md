# G1B Web public REST — exclusive governed UDS sender preparation

Date: 2026-10-23 WIB. Target project Shingiwoo/bottrade-spot. Scope: one source-level Web egress path change, not yet active governor cutover.

## Audit

Web production runs one shared public Binance REST wrapper called by the Spot chart, price alert, Macro and Quick Radar modules. The common observed_public_urlopen currently dispatches directly to urllib. Web's root process has an existing 429/418 local backoff but still bypasses the G1B durable governor. BS and PAPER public brokers also still fetch independently and must be coordinated before Micro UID980 can use Binance.

Official Binance REST IP weights are shared between public Binance clients on the same public IP, regardless of independent API keys: https://developers.binance.com/en/docs/products/spot/rest-api . A Web-only or BS-only quota rollout must NOT imply complete-IP protection.

## Repair

- Introduced spot_v4_web/g1b_governed_rest_uds_client_v1.py, an exclusive AF_UNIX transport to a future operator-reviewed UID977 market-only governor broker under /run/bottrade-spot-public-market/governor-web/market.sock.
- The client accepts only fixed Binance HTTPS origins and existing GET public Spot routes exchangeInfo/klines/ticker-price and strict parameter shapes. It forwards a sanitized GET path+params only, never arbitrary URL, request headers, credentials or private/account/orders. It validates SO_PEERCRED server UID977, bounded one-frame JSON response, explicit HTTP statuses and JSON body. A returned 429/418 is converted to urllib HTTPError so Web's existing Retry-After backoff is retained. A successful response preserves .status, .headers, .read(), .geturl(), .getcode() and context-manager semantics used by the existing Web modules.
- Existing common Web wrapper now chooses its sender only via SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds. With that flag, a missing socket/invalid peer/server response raises WebGovernorUnavailable. It **MUST NEVER call the direct urllib opener as fallback**.
- With the flag absent (the production default), existing direct urllib behavior, telemetry, local 429/418 cooldown, Web price stream, and all source consumers remain unchanged.
- No new network requests, independent timer, socket server, privileged code, live owner attestation or production shared-IP quota bootstrap introduced by this source change.

## Acceptance and staged rollout

- Four targeted new tests cover direct-default unchanged, socket absent with zero direct bypass, real local Unix socket request roundtrip and response compatibility, and private/duplicate query rejection. Existing 16 telemetry/backoff tests included: 20 PASS, all offline.
- Deploy one Web-only immutable source-pinned release copied from current presentation/current. Replace only the modified common wrapper plus new governed UDS client, and **DO NOT ENABLE governed_uds mode** until a real cross-process market broker for the Web peer has separately passed authentication, dynamic quota, response reconciliation, no-bypass, and rollback tests alongside BS/PAPER.
- Verify live Web health, chart/Sonar HTTP200 and truthful STALE, private Evidence HTTP401, existing Web public REST response receipts after restart, immutable source hashes and flags. If any fails, restore current pointer and restart Web. This is a source-capability deployment with production Web still using direct REST, not LIVE GOVERNOR PASS.
- Next: implement the UID977 governor-web UDS server tied to the single protected G1B ledger, attest Web root service PID/cgroup, provide trustworthy fresh global-IP limit/bootstrap, cut over Web/BS/PAPER in a coordinated acceptance window, then replace the UID980 Micro HOLD socket with a governed sender. Activate Micro producer under natural-cycle acceptance and restore Sonar nine-file historical data with single-writer provenance and watermarks before calling SONAR PASS.

Release verdict: WEB_EXCLUSIVE_GOVERNED_TRANSPORT_QA_PASS / WEB_SENDER_CUTOVER_HOLD / LIVE_GOVERNOR_HOLD / SONAR_HOLD.

## Actual runtime acceptance, 2026-10-23 14:13 WIB

- Source PR #1530 MERGED SHA 1dc5e3bc84b308acf8f283ff84bf25b528573c71; 4 new focused plus 16 existing REST/backoff regressions: 20 PASS, no Binance network tests.
- Concurrent Macro ETF deployment changed Web current to the macro-etf-dual-037d07dd-20261023 release at predeploy. The initial guarded cutover STOPPED with no production change. The newer release was re-audited and its G1B wrapper matched the exact Git parent source SHA.
- New Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-g1b-uds-client-macro-1dc5e3bc-20261023. Full file-hash comparison proved every prior Macro ETF file unchanged except the modified G1B wrapper and exactly one added governed Unix client. No other source, schema or artifacts overwritten.
- Git SHA256 parity: G1B Web wrapper ad37603a2a1c52831e841321721c375e16d196b58c0f1c2adfd6553133dbc86f; new G1B governed Unix client c49a2f1f4bf637d58ecdc2279f3dd381b479516841016cf06cf222c614cbe409.
- Atomic current symlink cutover and restart of Web only passed. Actual HTTP /health, /macro, /sonar, /api/v2/sonar all 200; Web Sonar remains truthful STALE with 100 historic coins; unauthenticated /api/v2/research/evidence 401.
- Running Web process environment has SPOT_V4_G1B_WEB_REST_BACKOFF=1, but NOT SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds. This is intentional: there is no production governor-web Unix market broker or complete real-IP sender attestation. Web continues its original direct Binance GETs.
- Actual Web journald after restart recorded 19 natural HTTP200 REST responses: 9 TICKER_PRICE, 9 KLINES, 1 EXCHANGEINFO. All had genuine 1m IP request weight response headers. No intentional new market queries or ban.
- The BS/PAPER broker services, inert Micro UID980 broker and their timers stayed active. Protected Micro and historical Sonar latest files unchanged. No strategy, READY/PAPER/BE/LIVE, exchange order, Telegram or account changes.
- Root-only rollback 0600: /opt/bottrade-spot/rollback/g1b-web-uds-client-1dc5e3bc84b308acf8f283ff84bf25b528573c71/rollback_manifest.json. Preserves prior Macro ETF presentation/current release and file SHA, and safe Web-only symlink/restart restore commands. No systemd transport flag was installed.

Next: production governor-web Unix broker with authenticated root Web PID/cgroup and actual fresh dynamic global-IP quota; simultaneous BS/PAPER sender admission; then enable opt-in governed Web mode after runtime cutover tests. Only after LIVE GOVERNOR PASS should Micro UID980 fetch be permitted and nine-file Attention Sonar history restored under one canonical writer and exact registration/watermark checks.

Verdict: WEB_EXCLUSIVE_GOVERNED_UDS_CLIENT_DEPLOY_PASS / LIVE_GOVERNOR_HOLD / MICRO_SONAR_PRODUCER_HOLD.
