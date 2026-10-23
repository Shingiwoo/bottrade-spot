# S8 G1B Web/BS/PAPER single outbound market gateway — source milestone

Date 2026-10-23 WIB. Scope: kernel-attested shared market-only Unix broker, not currently LIVE.

## Current root audit

- Real BS and PAPER broker source and response hooks exist and run direct. Root Web REST likewise is direct. Existing Web-only governor unit is network-denied, so it cannot currently enforce a live Binance IP quota. The actual system-wide NFT firewall has no output firewall rules; BS/PAPER have PrivateNetwork=no and Internet-capable socket families, Web is root with Internet capabilities. A mode flag alone cannot establish no-bypass.
- One S8 root socket snapshot found concurrent outbound connections from BS, PAPER, Web, Telegram and SentinelX; external endpoints/short-lived cron tenants were not fully attested. Binance REST limits are per shared public IP, including X-MBX-USED-WEIGHT-1M and 429/418 backoff; see https://developers.binance.com/en/docs/products/spot/rest-api .
- Original nine-file Sonar archive **already** byte-matches all currently present historical files, with v1 74,081 and v2 40,561 matching pulse IDs; PR #1546 and runtime closeout #1547 verified 954,546,364 bytes. No historical copy is required before a future frozen-writer/freshness acceptance.

## Material repair

- New scripts/ops/spot_v4_s8_g1b_unified_market_egress_gateway_v1.py is a single reviewed market-only UDS dispatch for Web, BS, and PAPER, bound at /run/bottrade-spot-public-market/governor-all/market.sock. Exact kernel SO_PEERCRED client PID/UID/GID and systemd active MainPID/cgroup are checked; Web requires the existing exact root Web MainPID identity, BS expects UID977/GID973/real BS service and PAPER UID977/GID972/real PAPER service. Other sources (including arbitrary same-UID processes) are rejected.
- The single broker validates public GET-only Spot routes and fixed parameter allowlist, constructs a credentialless/proxyless HTTPS request to fixed data-api.binance.vision, reserves in ONE G1B protected UID977 flock/fsync global ledger BEFORE HTTP, reconciles actual upstream status and IP weight header before returning JSON. Unknown sends/invalid bodies poison the ledger; 429/418 responses preserve bounded Retry-After with no retry; only bounded JSON body and filtered response headers are forwarded. No API keys or account/order routes.
- New scripts/ops/spot_v4_s8_g1b_unified_uds_session_v1.py provides the future network-isolated BS/PAPER client. New opt-in source mode SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds replaces session GET with a kernel-authenticated Unix socket request; verifies exact reviewed systemd gateway service PID plus UID977/GID971; returns a requests.Response-compatible object. If socket or peer is absent/mismatched, fails closed with NO direct requests.get fallback. Original mode direct and previous guarded HTTP-mode source remain unchanged until cutover.
- New unit spot-v4-s8-global-market-egress-hold.service is physically offline: PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, ProtectSystem=strict, no ledger WritePaths, UID977/GID971, no capabilities, no timers, Restart=no. This is a manual/static transport acceptance only. Do not enable LIVE sends with a missing full-IP policy.
- Five focused synthetic source tests plus five existing real-sender tests: 10 PASS, no Binance network tests. Tests cover unauthorized peer, signed/private denial, missing gateway no-fallback, actual reserve/GET/observe ordering with fake upstream and restricted systemd service.

## Gates that still block LIVE and SONAR

1. Add a durable FIRST-minute trusted single-sender exchangeInfo bootstrap intent to the unified gateway. Existing controlled NEXT-minute probe core does not authorize a first send into a missing live quota.json state.
2. Independently document all same-public-egress-IP Binance REST tenants and enforce that no Web/BS/PAPER public request bypasses this gateway: network-isolate BS/PAPER clients after UDS cutover, implement reviewed outbound restrictions that preserve Web UI/WebSocket, preserve other unrelated services. The live observed request-weight limit 6000/min alone does not prove no-bypass.
3. Operator attest real owner coverage, enable reviewed gateway egress and real shared-IP ledger. Switch BS/PAPER/Web to UDS together with rollback; verify real HTTP200 headers, minute rollover, live bans and service availability. Do not fabricate a policy file.
4. Admit guarded UID980 Micro requests under same proven quota; resume natural fresh Micro cycles; certify single Sonar writer/watermarks and publish fresh Attention Sonar using the intact historic cohort.

Predeploy: SINGLE_EGRESS_UNIFIED_GATEWAY_SOURCE_QA_PASS / LIVE_ALL_IP_ATTESTATION_HOLD / MICRO_AND_SONAR_FRESHNESS_HOLD.
