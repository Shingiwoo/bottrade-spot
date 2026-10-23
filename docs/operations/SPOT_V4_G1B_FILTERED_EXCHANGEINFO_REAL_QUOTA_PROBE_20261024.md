# G1B fixed-symbol exchangeInfo heartbeat and IP quota

2026-10-24 WIB. Binance official Spot REST https://developers.binance.com/en/docs/products/spot/rest-api supports exchangeInfo symbol filtering, real dynamic rateLimits, X-MBX-USED-WEIGHT-1M headers, IP-scoped weights and 429/418 handling.

Problem: the existing unfiltered exchangeInfo heartbeat returned MARKET_ONLY_DENIED from original BS UDS despite normal Binance market data; precise source of denial unproven. Enlarging the heartbeat frame did not resolve it.

Coordinated fix: send exactly GET /api/v3/exchangeInfo?symbol=BTCUSDT using the existing UID979 BS Unix-only heartbeat. The reviewed shared gateway allows this exact fixed-symbol shape (and NO unfiltered or arbitrary-symbol request) to create the first-minute or next-minute fsynced reservation intent, followed by exactly one public Binance GET. Quota is committed ONLY after a matching original HTTP200 response with real rateLimits and X-MBX-USED-WEIGHT-1M. Ordinary market requests, owner attestations, 429/418 poisoning and budgets are unchanged. No user credentials and no new trading path.

Root-only narrow offline QA: 4 first-minute, 4 next-minute, 4 heartbeat tests PASS, plus prior isolated two-minute fixed-symbol synthetic acceptance; ZERO live Binance GETs. Actual production rollout must clone current immutable releases, replace exactly TWO Git-pinned source modules, install pointer-only systemd overrides and store 0600 root rollback, without changing Web/BS/PAPER direct modes. Heartbeat service default HOLD; its timer remains disabled. A future successful actual BS UDS filtered exchangeInfo must be observed before live cutover.

Still HOLD: entire-public-IP source admission, live ledger first minute and two subsequent real rollover minutes, controlled Web/BS/PAPER no-direct-bypass cutover, Micro UID980 fresh and original Sonar writer/watermarks. Historical Sonar remains protected.
