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

## Actual isolated VPS deployment/verification — 2026-10-23 18:13–18:15 WIB

- Code PR #1548 MERGED SHA 7f20dd310c6c2d36c073d4b4426f488356dc9536. Five new test cases plus five existing sender-hook regressions: 10 PASS, entirely offline.
- Root-owned exact Git archive installed immutable at /opt/bottrade-spot/releases/7f20dd310c6c2d36c073d4b4426f488356dc9536/app with trusted Python venv. SHA256 pinned to Git: gateway a1e5cdec25bb3978c51a769896feafcd176ed4a1e2ee3bddce6ca186b8516a56; BS/PAPER gateway client 6beaca0702f52064da6bf5ee1a64038e047c2b5ddc067581ef85fb733a2d6863; reviewed existing wrapper fba2a848f527b9c0d4d322f8fa2b61088dc3fc8a98bbad77ac37c993eb1ee6e4.
- New static, nonscheduled spot-v4-s8-global-market-egress-hold.service was installed and manually started. Actual MainPID 1861093, ActiveState active, UID977/GID971, PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, no capabilities, no write path to ledger. Source logs G1B_SINGLE_EGRESS_GATEWAY_STATIC_NO_NETWORK. Service directory mode0710 and market.sock owner977:GID971 mode0660.
- Immediate socket stat after start initially raced server binding; read-only recheck found the correct socket and stable active PID, without reinstall/restart. Actual unauthorized root process whose PID is not the Web systemd MainPID was rejected (closed/reset socket, no public GET). Scanner UIDs978/979/980 were all denied Unix socket access by DAC. These are genuine unauthorized-peer tests; an authorized BS/PAPER broker connection has NOT been activated in running mode.
- Existing Web, BS, PAPER, original isolated Web-only governor, Micro HOLD broker all remain active; original BS/PAPER modes still direct and unchanged. Web Sonar HTTP200, 100 historic coins and STALE status, Research Evidence unauthenticated HTTP401. No market/trading/READY/PAPER/BE/LIVE action or protected Sonar history mutation.
- Protected rollback at /opt/bottrade-spot/rollback/g1b-single-market-gateway-7f20dd310c6c2d36c073d4b4426f488356dc9536/rollback_manifest.json, mode0600, contains actual runtime status, source hashes, scope and stop/remove-only-new-unit instructions.
- Missing root-attested complete shared public IP policy and protected live quota ledger persist. Gateway has no network, while Web/BS/PAPER continue original direct requests. Thus **LIVE_GOVERNOR_IS_NOT_PASS**. Also FIRST-minute reserved Binance exchangeInfo bootstrap for this new single gateway remains to be engineered; the previously reviewed core only handles next-minute intent against an existing initialized ledger.

Postdeploy: SINGLE_PUBLIC_EGRESS_GATEWAY_UDS_DEPLOY_VERIFY_PASS / REAL_NO_BYPASS_CUTOVER_HOLD / MICRO_AND_SONAR_FRESH_HOLD.
