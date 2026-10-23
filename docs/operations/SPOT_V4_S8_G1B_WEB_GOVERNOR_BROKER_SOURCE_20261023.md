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
