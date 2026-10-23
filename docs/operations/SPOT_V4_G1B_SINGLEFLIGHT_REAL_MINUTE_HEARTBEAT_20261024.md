# G1B real per-minute public Binance exchangeInfo heartbeat through BS UDS

2026-10-24 WIB. Source milestone to close actual persistent LIVE governor rollover liveness, not a new Binance REST sender.

## Verified blocker

The shared root-protected G1B quota core already requires one original Binance exchangeInfo proof to authorize the first minute and another reserved proof for each later minute; a next-minute probe is denied if the previous accepted minute is older than two clock minutes. Existing BS singleflight naturally sends exchangeInfo irregularly, and therefore cannot guarantee LIVE IP admission remains usable beyond initial bootstrap. Clock-bound refill without a response body + real X-MBX-USED-WEIGHT-1M violates Binance documented IP weight rules (see https://developers.binance.com/en/docs/products/spot/rest-api).

## Repair

- A single fixed-purpose systemd oneshot runs as UID979 spotv4bs and sends exactly one original GET /api/v3/exchangeInfo with empty params to the ALREADY EXISTING protected BS market-only Unix socket. This process opens only AF_UNIX, verifies actual BS kernel SO_PEERCRED UID977/GID973 and exact active MainPID, sends a bounded frame and validates returned real exchangeInfo REQUEST_WEIGHT/MINUTE/1 with nonzero dynamic limit. No keys, arbitrary endpoints, direct Binance HTTPS, retries, replacement quota values or trading paths.
- The only network sender remains the source-pinned BS broker (UID977) forwarding to the one shared protected IP gateway. If that broker is in explicit governed_uds mode, the heartbeat verifies the real BS service is PrivateNetwork=yes with the right flag before accepting the peer. The shared governor alone controls unique durable new-minute reserve, one upstream GET, 429/418 poisoning and same-response reconciliation.
- New manual-only systemd service is default HOLD (SPOT_V4_G1B_MINUTE_HEARTBEAT=hold), network isolated AF_UNIX only. Its separate inactive timer is authored for exactly second 02 every minute, no randomized delay and Persistent=false. Do NOT enable the timer or change service to governed until a real complete-IP operator policy, live first-minute ledger, and coordinated Web/BS/PAPER exclusive UDS cutover PASS. Without these gates a heartbeat on legacy direct BS would only add weight to the public IP and confer zero governance.
- Four focused offline tests PASS: fixed public-only request, dynamic real exchangeInfo parse/deny, default HOLD before socket, and exact PID/UID and static no-network unit specs. All are synthetic and do not exercise Binance.

## Deployment and acceptance requirements

Install source from merged Git in a root-owned immutable release and manually install systemd service/timer WITHOUT enable/start. Verify static timer disabled/inactive, source SHA, actual UID979 imports and zero network. Optional single explicitly flagged root-approved diagnostic against still-direct BS is one real exchangeInfo call for BS socket functionality ONLY; record real upstream receipt separately from governor admission. Root-only 0600 rollback file and Git post-deploy closeout are mandatory.

After real IP governor cutover, arm service flag=governed and timer together, verify at least two real consecutive minute receipt transitions from protected ledger and one HTTP 429/418 synthetic path; deny or disable on missing receipt. Do not use source tests as proof of LIVE.

## Other owner evidence

24 Oct audit: VPS has one directly assigned globally routable IPv4, no private IPv4 and ip_forward=0. Three separate Macro Binance jobs have been safely paused/guarded (PR #1563 and #1564), Custom Signal 1m held, current Web/BS/PAPER direct until reviewed governed cutover. Ten root cron jobs point to paths of a separate Futures Paper Trading V3 distribution that do not exist on this VPS; do not interpret their names as actual active Spot REST transactions. Must still verify each running Binance Spot REST owner and unknown/non-Spot egress before signing all_senders_admission_enforced. All original nine Sonar history files remain intact.

PREDEPLOY: REAL_MINUTE_SINGLEFLIGHT_HEARTBEAT_SOURCE_PASS / LIVE_GOVERNOR_HOLD / MICRO_SONAR_HOLD.
