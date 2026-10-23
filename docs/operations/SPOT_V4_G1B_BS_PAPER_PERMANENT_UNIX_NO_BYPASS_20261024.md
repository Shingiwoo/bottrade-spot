# G1B BS + frozen PAPER persistent kernel Unix-only egress restriction

Date 2026-10-24 WIB. Source and scoped VPS maintenance, NOT a statement that global Binance public-IP governor is LIVE.

## Source and Binance requirements

Binance official Spot REST request weights and HTTP429/418: https://developers.binance.com/en/docs/products/spot/rest-api. The existing reviewed G1B unified market gateway exclusively sends public HTTPS when the full root-owned entire-IP policy exists; without that policy, all market requests MUST be rejected. BS and PAPER source already supports optional governed_uds via exact singleflight wrapper and peer SO_PEERCRED. Previous actual Web–BS–PAPER coordinated no-policy Unix-only negative rehearsal PASS (PR #1571), and Web's separately reviewed dynamic nft-cgroup firewall is now permanently active, preserving FRESH WSS9443 (PR #1572/#1573).

## One strict cutover without touching market/PAPER contract

Two static source-only systemd service dropins with late-sorted numbers 99 enforce existing BS and PAPER governed_uds mode and PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, NoNewPrivileges=yes and NO ambient/bounding capabilities. Original ExecStart/Python virtual environments/source releases/sockets remain unchanged, including frozen PAPER source. No new market requests or endpoints added. Their two original high-frequency market timers are PAUSED during the missing-policy admission HOLD to avoid log storms and stale signals being mistaken for actionable READY. This intentionally prevents fresh S8 BS/PAPER market snapshot updates; user confirmed the system is development-stage without active trading.

## Verification, restoration and scope

Only deploy after original service+timer active status, original source SHA hashes and WebSocket current freshness are saved to root-only rollback. Stop only the two S8 market timers, install one dropin per broker, verify units, restart only BS/PAPER, read actual kernel unit network restriction and test original fixed UID979 and UID978 market Unix sockets. With no root policy both must fail closed BEFORE any upstream Binance HTTP; no external established TCP for either broker. Web UI 200, WebSocket FRESH, global gateway held, Micro historic files protected.

Rollback (root manifest) removes ONLY these two 99 dropins, daemon-reloads, restarts the two original broker services and their two market timers, verifies direct receipts and Web continuity. No source modifications to trading/PAPER business code. Restoring direct modes without complete-IP governor loses the no-bypass enforcement; require explicit operator review.

Following this milestone, global-IP owner attestation remains a separate task. Need distinguish non-Binance service transports SentinelX, Telegram, CoinGecko from Spot Binance REST and enumerate all intermittent tasks, then create a genuine root-attested inventory and REAL SAME-IP governor first and next minute commits before market timers can resume. Only then admit Micro UID980 and Sonar fresh writer. A single socket sample never authorizes attestation.

PREDEPLOY: SOURCE_BS_PAPER_UNIX_ONLY_READY / LIVE_GLOBAL_IP_GOVERNOR_HOLD / MICRO_SONAR_LIVE_HOLD.
