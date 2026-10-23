# G1B WebSocket-safe kernel REST cgroup and three-owner acceptance

2026-10-24 WIB. This is a nonproduction source and actual maintenance acceptance, NOT complete shared-public-IP governor authorization.

## Root cause and implementation

The initial generic Web IPAddressDeny=any, IPAddressAllow=localhost correctly denied external Web REST but disconnected its actual rolling Binance WebSocket on TCP9443. An initial simultaneous Web–BS–PAPER reboot also timed out because health checking ran before the Web process was ready.

Binance official Spot REST (https://developers.binance.com/en/docs/products/spot/rest-api) documents real per-IP REQUEST_WEIGHT headers and 429/418 backoff. Its market WebSocket API (https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~) supports the existing stream.binance.com TCP9443 feed. Web REST must still flow through the reviewed one shared quota gateway using the governed_uds_unified transport.

New nftables source ops/nftables/spot_v4_s8_g1b_websocket_safe_rest_egress_v1.nft defines an isolated inet table with a dynamic cgroupsv2 set for the exact Web systemd service. It rejects all remote TCP except port9443, preserves loopback HTTP and DNS UDP53, and rejects other external UDP. New Web service-source overlay ops/systemd/g1b-maintenance/97-g1b-web-ws-safe-unified-rest-source-20261024.conf uses the actual systemd259 [Service] NFTSet directive to register Web cgroup at every restart, sets its REST transport to governed_uds_unified, removes CAP_NET_ADMIN/CAP_NET_RAW/CAP_BPF/CAP_SYS_ADMIN and ambient caps, and enables NoNewPrivileges and ProtectControlGroups. Original HTTP, WebSocket and trading code is untouched.

The source is NOT an automatic production install: the table must exist before the systemd service is started, dynamic exact-unit membership must be verified, and an independent guard must prevent Web running without the table. The 9443 egress exception is intentionally limited to the WebSocket protocol port but does not prove a destination IP allowlist or absence of every hypothetical ungoverned IP tenant.

## Actual VPS evidence

- nft --check PASS; exact systemd NFTSet cgroup membership appeared after a real Web restart. Effective Web capability bounding lacked NET_ADMIN, NET_RAW, SYS_ADMIN and BPF. Its local /health, /macro, /sonar and /api/v2/sonar returned HTTP200; /api/v2/market-movers/live reported connected=true, stale=false and the actual TCP9443 socket was established.
- In a separate deliberately guarded test, Web used original direct REST while the dynamic nft cgroup rule was already installed. The kernel recorded **nine rejected outbound IPv4 TCP packets** for Web on ports other than 9443, while the real Binance WebSocket stayed FRESH and local Web HTTP200. This is real network enforcement, not a simulated Python rule. One premature WebSocket check in an earlier test failed during startup and automatically rolled back; bounded readiness polling corrected the check.
- A subsequent **coordinated Web–BS–PAPER three-owner UDS and firewall rehearsal passed**. Original BS/PAPER market timers were paused, their brokers used PrivateNetwork=yes, AF_UNIX only and governed_uds, and Web used the dynamic nft WebSocket-safe guard and governed_uds_unified. After all three services restarted, Web health was ready at first bounded poll, Macro/Sonar returned HTTP200, WebSocket remained FRESH after three polls, Web chart failed closed HTTP503 (root policy absent), original UID979 BS and UID978 PAPER market socket requests both failed closed PUBLIC_DATA_UNAVAILABLE. Established external TCP from BS/PAPER was zero; Web had only remote port9443. Current cgroup set matched the Web service. ALL temporary overrides removed, three services and original BS/PAPER timers restarted, scoped nft table deleted successfully. No trading or Sonar history mutation.
- Five focused offline tests PASS, including port/cgroup boundary, explicit Web UDS and privilege dropping, bounded readiness, stale feed hold and local-only probe restriction. Actual maintenance rollback directory /opt/bottrade-spot/rollback/g1b-web-nft-cgroup-dynamic-20261024 includes original root-only nft ruleset, original Web unit state, source rules, verification and test receipts.

## Remaining LIVE conditions

Global root all-IP owner attestation and live quota ledger are intentionally ABSENT. The original Web/BS/PAPER remain DIRECT between rehearsals, Custom Signal direct Binance market pull is held, and three separate legacy Macro research timers remain paused. Real first and subsequent minute Binance header and quota ledger reconciliation through the single gateway, no bypass from any other Spot REST sender, 429/418 handling, Micro UID980 and live Sonar fresh producer are still required. It is not permitted to mark the whole-IP governor LIVE from this maintenance-only success.

Verdict: WEB_WS_FRESH_WITH_KERNEL_BLOCKED_HTTPS_PASS / THREE_OWNER_CONCURRENT_NO_POLICY_CUTOVER_REHEARSAL_PASS / WHOLE_PUBLIC_IP_GOVERNOR_LIVE_HOLD / MICRO_SONAR_LIVE_HOLD.
