# S8 G1B — live outbound egress inventory milestone

Date: 2026-10-23 WIB. Parent PR #1513. Scope: read-only inventory of active outbound connection owners before BS/PAPER quota cutover.

## Audit

- S8 PAPER broker UID977 serves peer UID978 and BS broker UID977 serves peer UID979. Shared-IP core exists but neither production broker uses it for live reservations.
- Active VPS snapshot included one Web outbound client (root; fresh-rotation-web.service), in addition to BS and PAPER. Web's 9443 connection is consistent with market WebSocket activity, but destination identity and Binance quota scope are **not verified** by this inventory.
- SentinelX and Telegram also have outbound sockets; these are unclassified, not automatically Binance clients. A single established-connection snapshot cannot prove cron, short connections, external NAT tenants or full shared-IP coverage.
- Official Binance Spot REST reference: https://developers.binance.com/en/docs/products/spot/rest-api

## Repair and limited tests

- scripts/ops/spot_v4_s8_g1b_egress_inventory_v1.py reads one ss -H -tnp established snapshot, host /proc process UID and systemd cgroup only. Logs no remote IP, hostname, command arguments, secrets or raw network packets. Makes zero Binance HTTP requests and writes no files.
- Reports process-group counts with snapshot_complete=false, same_ip_tenants_attested=false, live_ip_admission=false **always**. Only UID977 identified under the two exact S8 market broker units is positively attributed; other outbound owners require separate classification.
- Static, manually triggered root systemd unit has no capabilities, no timer, no OnSuccess, no write paths, restricted AF_UNIX/AF_NETLINK, and host network namespace access to read established sockets. No changes to existing BS/PAPER/Web services.
- Five focused tests cover correct broker/unclassified identification, empty inventory never being proof, wrong UID blocking, unavailable socket snapshot and read-only systemd contract.
- Predeploy source-read VPS sample at 11:17 WIB: 5 outbound connections matching target ports, attributed S8 BS=1, S8 PAPER=1, other Web=1, SentinelX=1, Telegram=1. No new market request.

## Acceptance and next steps

After merge, install exactly one immutable source-pinned standalone read-only unit and manually run once. Require evidence of correctly attributed broker processes where permitted, no new market requests, existing brokers active, unchanged protected Micro/Sonar history and root-only rollback receipt. If PID visibility fails inside sandbox, HOLD/rollback; never fabricate complete tenant coverage.

Next milestone: classify intermittent and external shared-IP Binance senders and their rate-limit domains, operator-attest all participants, then separately stage a coordinated live BS/PAPER governor cutover with rollback and 429/418 handling. Only then add Micro UID980 market-only broker, fresh protected Micro, and continuity-attested historical Attention Sonar state.

Predeploy verdict: INVENTORY_SOURCE_QA_PASS / FULL_IP_ATTESTATION_HOLD / GLOBAL_IP_LIVE_HOLD / MICRO_SONAR_PRODUCER_HOLD.
