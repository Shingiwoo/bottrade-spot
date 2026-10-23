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
