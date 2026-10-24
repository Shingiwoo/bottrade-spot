# DEV-only Micro UID980 rolling market observer recovery

2026-10-24 WIB, development / no live orders, not production authorization.

## Existing blocker

The original Micro broker is an unconditional socket HOLD that never forwards any market request. Hence the root-preserved original Micro observer latest.json stayed stale for approximately 13 days despite recovered BS/PAPER/Web/Sonar. The original privileged Micro delegated worker is already strictly UID980-only, validates root-pinned immutable release and state owner, uses SO_PEERCRED UID977, a root-protected runtime socket under GID974, a no-follow UID980 lock, and never opens network. Its original client needs public GET /api/v3/exchangeInfo, /api/v3/ticker/24hr and rolling GET /api/v3/ticker with 1m window, all documented Binance Spot market-data endpoints (https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market). Public data host https://data-api.binance.vision. Binance weight is per external IP, headers are authoritative; HTTP429/418 requires HOLD/backoff.

## Scoped real market data path

Introduce a separate explicit DEV broker source for the existing Micro socket, using the already audited source-side public-market-only Binance packet parser, safe GET-only session and bounded JSON response. Preserve the same real kernel UID980/GID974 peer authentication, socket owner UID977/GID974 and 0660 permissions, original G1B source tests/market endpoint allowlist, and no direct network for UID980. The broker's own UID977 is the sole new network-capable market-only process in this temporary development lane; its reviewed override sets sender_mode direct and PrivateNetwork=no. Its original hardened HOLD source remains available for rollback. No POST, signed order, trading, account, API keys, arbitrary origin, proxy or Telegram use permitted. The user has explicitly prioritized working analysis over production governor hardening.

Install a separate networkless spot-v4-dev-micro-uid980.service with original root immutable release, UID980/GID974, trusted code root, original delegate, protected state, no-Internet systemd restrictions, no capabilities and timeout <=65 seconds. Start ONE manual verified observation, assert genuine current timestamp, execution_effect NONE, and current total count and stage freshness; only then arm a 5-minute non-persistent timer. The original nine Sonar historical files are not affected, and a Micro snapshot does not itself permit live trading or auto-actionable READY.

If real Micro fails, stop and restore original inert root broker unit/source, leave timer disabled and exact old Micro state preserved from root0600 backup. Persistent market-data path is dev only; still needs the whole-public-IP market governor before production.

Offline six focused tests (GET allowlist, UID/GID and packet bounds, original existing /ticker/24hr parser, rolling 1m and strict UID980 no Internet timer) must PASS. Git and actual VPS rollback report required.
