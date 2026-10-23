# G1B actual shared-IP egress boundary audit and operator blocker

Date: 2026-10-23 16:09-16:11 WIB. Workstream: source PR #1541 and runtime docs #1542. This is a read-only root audit, not authorization for global governor cutover.

## Actual kernel/process evidence

- BS, PAPER and Web still send public Binance REST in direct transport mode. Root-attested full-IP owner policy and protected global-IP quota state do NOT exist. Authentic Binance dynamic limit 6000/min had been observed from natural BS exchangeInfo body and 1m response header, but this only proves quota value.
- Root SS TCP established snapshot at 16:09:37 WIB showed eleven outbound 443/9443 sockets: seven BS UID977, one PAPER UID977, one root Web UID0, one SentinelX cloud core UID994 and one Telegram UID991. All eleven had process attribution within that single snapshot. SentinelX/Telegram are NOT proven Binance REST tenants; they must not be classified as covered or exempt without endpoint/source investigation. Intermittent timers may not have an established socket during this sample.
- Effective BS/PAPER unit protections: PrivateNetwork=no, AF_INET/AF_INET6 available, and IPAddressDeny empty. Root Web: PrivateNetwork=no, IPAddressDeny empty; it also has an independent WebSocket stream which should not be mistaken for REST weight use. Only the isolated governor-Web HOLD broker currently has PrivateNetwork=yes, AF_UNIX only and IPAddressDeny=any. Narrow host nftables output rule scan showed no egress owner restriction.
- Other timers include BS/PAPER, health/custom signal, Macro and ETF jobs. A dedicated USDtD CoinGecko egress service is active but its endpoint use must be verified before full ownership attestation.
- BS/PAPER/Web/Micro existing services and trading remained untouched; Web Sonar still shows historic STALE.

## Why activation still HOLD

Setting the optional governed mode on BS/PAPER/Web without a real trusted global ledger and enforceable no-direct-Binance-REST bypass would either block price feeds entirely or leave alternate senders uncontrolled. Trusted complete policy requires all_senders_admission_enforced=true; this cannot be claimed from a momentary snapshot or invented configuration. Official Binance Spot IP request-weight and 429/418 rules: https://developers.binance.com/en/docs/products/spot/rest-api .

## Required production gates

1. Attribute Binance REST destinations across continuous and intermittent same-IP services, including root Web, both brokers, scheduled workers and any external IP tenants. Distinguish non-Binance SentinelX/Telegram destinations; redact sensitive network details.
2. Implement and independently verify kernel/service egress controls or a reviewed unique credentialless market egress gateway so no active original BS/PAPER/Web Binance REST call bypasses the reserved channel. Preserve required Web UI and WebSocket.
3. Operator attest actual complete-IP owner inventory, initialize genuine 1m quota from original live exchangeInfo body and header, and establish first and subsequent minute reserved control probes. Ensure no 429/418 or unknown HTTP outcomes can silently reset the budget.
4. Cut over Web+BS+PAPER as one coordinated acceptance with actual Binance request-weight receipts across at least two minute boundaries, no bypass, healthy signals and reversible rollback. Do not enable Micro first.
5. Restore Micro UID980 real market-only data and verify several natural fresh FAST cycles; then restore nine-file Sonar registry with frozen single writer, provenance and watermarks, and verify Web Sonar freshness.

Final: BS_REAL_ROLLOVER_SOURCE_DEPLOY_PASS / GLOBAL_IP_NO_BYPASS_NOT_ATTESTED / LIVE_GOVERNOR_HOLD / MICRO_SONAR_HOLD. No host firewall or original broker network policy modified by this audit.
