# G1B unified gateway: network and durable ledger readiness

Date 2026-10-23 WIB. Scope: one reviewed systemd gateway configuration, NOT global-IP LIVE governor acceptance.

## Actual VPS blocker

Existing single Web/BS/PAPER gateway has PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, and ProtectSystem=strict without ReadWritePaths. It cannot send approved Binance HTTPS nor persist flock/fsync quota state. Policy parent directory /etc/bottrade-spot mode0700 cannot be traversed by gateway UID977. See Binance https://developers.binance.com/en/docs/products/spot/rest-api for market-only host, rateLimits, IP used-weight and HTTP 429/418.

## Repair

New drop-in 98-g1b-unified-gateway-network-ledger-ready-20261023.conf retains UID977/GID971, manual-only unit, SO_PEERCRED, approved GET-only source, zero capabilities, NoNewPrivileges, and ProtectSystem=strict. Enables AF_INET/AF_INET6 in addition to AF_UNIX and scopes writes to one ledger directory. Future deployment will provision that directory UID977/0700 and grant only UID977 parent directory traverse via filesystem ACL. Existing root-owned non-world-readable credential files retain unchanged permissions. Missing root-attested complete-IP policy still denies BEFORE any external request.

Four narrow offline tests PASS. Deploy only new reviewed unit override, retain all existing Web/BS/PAPER direct modes and WebSocket; verify actual service, fail-closed missing-policy and rollback. A separate complete-IP operator review and no-bypass cutover with genuine Binance first-minute, rollover, 429/418 are still necessary before Micro/Sonar.

Predeploy: G1B_GATEWAY_NETWORK_LEDGER_SOURCE_PASS / GLOBAL_IP_LIVE_HOLD / SONAR_LIVE_HOLD.
