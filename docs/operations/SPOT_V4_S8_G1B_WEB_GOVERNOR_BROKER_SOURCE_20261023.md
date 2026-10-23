# G1B Web public REST governor broker — isolated staged milestone

Date: 2026-10-23 WIB. Scope: Web market-only Unix broker, NOT live Binance governance.

## Audit

PR #1530 already deployed the exclusive opt-in UDS Web REST client to the active Macro-preserving Web release, but the governed_uds transport environment flag is OFF. BS and PAPER public brokers still issue independent real Binance requests and Micro UID980 has a deny-only socket. There is no real all-sender attestation or live shared-IP ledger in /etc/bottrade-spot or /var/lib/bottrade-spot-s8.

Official Binance docs: https://developers.binance.com/en/docs/products/spot/rest-api . REQUEST_WEIGHT is per IP, with real response weight headers, 429/418 and Retry-After.

## Repair

- New scripts/ops/spot_v4_s8_governed_web_broker_v1.py provides a future real reserve-send-observe path matching the existing Web Unix client at /run/bottrade-spot-public-market/governor-web/market.sock. It admits only exact running Web MainPID authenticated from kernel SO_PEERCRED UID0 and /proc systemd cgroup, never arbitrary root/PAPER/BS/Micro.
- Strict bounded GET-only frames validate existing Web public Spot exchangeInfo, klines and ticker/price routes/parameters. No account/keys/signed endpoints, arbitrary URL or custom headers. When and only when root attestation/ledger is truly installed, it reserves a Web owner request in the same four-owner G1B ledger, attempts one credentialless nonredirect TLS request, reconciles upstream Binance used-weight or 429/418 before forwarding response and otherwise poisons on uncertainty.
- Critically the deployed unit template is physically egress-denied: PrivateNetwork=yes, AF_UNIX only, IPAddressDeny=any, ProtectSystem=strict without ledger write paths, zero capabilities, NoNewPrivileges, no timer/OnSuccess, Restart=no. It cannot send real Binance requests and returns 503 with absent policy.
- Web process SPOT_V4_G1B_WEB_REST_TRANSPORT stays unset. Existing direct Web traffic and local Retry-After backoff remain active and unchanged until coordinated Web/BS/PAPER all-owner cutover.

## Narrow acceptance

Four focused no-network tests for missing policy no upstream, unauthorized peer, private/signed endpoint blocking and systemd no egress. Deploy one independent root-owned immutable source-pinned release, install only the static manually started governor-web socket service, prove UID977/GID971 and DAC, no new market HTTP, existing trading/REST/WS services active and Sonar state unchanged. Create root-only rollback and postdeploy Git documentation.

Next mandatory scope: real dynamic Binance exchangeInfo + IP header bootstrap and all-sender protected quota; audited coordinated sender redirects for Web/BS/PAPER with no bypass and rollback, then UID980 real governed fetch, natural Micro cycles and nine-file Sonar history restore. Do not report LIVE GOVERNOR or SONAR PASS until those conditions are verified.

Predeploy: WEB_GOVERNOR_TRANSPORT_SOURCE_PASS / LIVE_GOVERNOR_HOLD / MICRO_SONAR_HOLD.

## Actual production-isolated transport deploy and verification — 2026-10-23 14:26 WIB

- Source PR #1532 merged SHA 14ba08a87c9d5d13ea97e53d401fd5d957929d19; exactly four focused offline no-Binance tests PASS.
- Source pinned as exact merged Git archive under /opt/bottrade-spot/releases/14ba08a87c9d5d13ea97e53d401fd5d957929d19, Python venv copied from reviewed S8 immutable runtime, root-owned code non-group-writable. Source scripts/ops/spot_v4_s8_governed_web_broker_v1.py matches Git SHA256 6fc08aa9ecbdf2f5d259b3e81736220dcdd0140808c41f8435a8169d31e9bf47.
- Only the new static/nonenabled spot-v4-s8-governor-web-hold.service installed and manually started. Actual systemd status ACTIVE, MainPID1772942, UID977 spotv4market, group GID971, PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX. It has no new timer or PAPER OnSuccess hook.
- Actual /run/bottrade-spot-public-market/governor-web directory owner UID977:GID971 mode0710 and market.sock UID977:GID971 mode0660. A root client whose PID was NOT the Web systemd MainPID was rejected (connection reset, no data/market response); direct non-Web UID978/979 socket access must remain denied by DAC and exact peer validation. Do not call Web authorized routing accepted: SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds stays OFF.
- All existing Web, BS, PAPER, inert Micro UID980 market brokers and S8 timers remained ACTIVE after startup. Web /health /macro /sonar all HTTP200, /api/v2/sonar HTTP200 with 100 historical coins and truthful STALE, private /api/v2/research/evidence HTTP401 unauthenticated. Micro latest size380927 epoch mtime1791690090; legacy Sonar latest size273989 epoch mtime1792623103, both unchanged.
- There is NO root-attested all-sender IP quota policy or initialized live governor ledger; the broker unit has private network and no ledger write paths. Therefore its implementation cannot forward a real Binance market request in this release. The server start and socket are legitimate runtime PASS for isolated transport, not live IP governor readiness.
- Root-owned 0600 rollback: /opt/bottrade-spot/rollback/g1b-web-governor-broker-14ba08a87c9d5d13ea97e53d401fd5d957929d19/rollback_manifest.json with exact source hash, actual systemd receipt and isolated unit stop/remove/daemon-reload steps. Existing Web/BS/PAPER releases are not repointed.

Next mandatory milestone: root-authorized real all-IP sender coverage plus current dynamic Binance REQUEST_WEIGHT bootstrap, coordinated public GET reserve-send-observe by Web and BOTH BS/PAPER brokers, verified no direct bypass, recoverable 429/418 handling, and rollback. Only then can Web exclusive UDS mode be enabled, real Micro UID980 fetch restored and Sonar state migrated from its original nine-file continuity backup under one writer.

Actual verdict: WEB_GOVERNOR_UDS_SERVER_DEPLOY_PASS / LIVE_SHARED_IP_GOVERNOR_HOLD / MICRO_SONAR_PRODUCER_HOLD.
