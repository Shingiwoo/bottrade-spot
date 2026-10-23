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

## Actual VPS source deployment and maintenance acceptance — 2026-10-24 05:06–05:12 WIB

- Source PR #1565 MERGED 0ef00e4454fb8d805fae8e5d41ec5dc9b748a6c6; four focused offline tests PASS. Root-owned immutable standalone source under /opt/bottrade-spot/releases/0ef00e4454fb8d805fae8e5d41ec5dc9b748a6c6/app and symlink to pinned reviewed S8 Python venv. New named service and timer installed and passed systemd-analyze verify. Timer explicitly DISABLED and INACTIVE; service default HOLD and no Internet access (PrivateNetwork=yes, AF_UNIX only, IPAddressDeny=any).
- Source execution under real spotv4bs UID979 default HOLD rejected before even opening a socket (rc3 PASS). One explicit one-shot diagnostic through original BS UDS (still direct mode, NOT a shared-IP governor request) returned HOLD after approximately 10s; no success claim or uncontrolled repeats.
- Independent read-only kernel peer validation confirmed original BS market.sock server UID977, GID973 and exact current systemd MainPID. Actual BS current-PID journal in preceding 20-minute window showed 3788 natural KLINES HTTP200, 39 24h tickers, 6 exchangeInfo HTTP200 and no proof of a persistent governor quota ledger. These real receipts are existing original BS direct transport, not heartbeat/governor PASS.

## Source-bound follow-up

- PR #1566 MERGED 0f8b2f49c5efd4f264cb9f70a06eab078838c016; four focused no-network checks PASS. Original BS UDS protocol permits MAX_RESPONSE_BYTES=16MiB plus 2048 envelope, whereas initial heartbeat capped JSON frame at 4MiB. Aligned bound in a new exact Git-pinned immutable heartbeat source /opt/bottrade-spot/releases/0f8b2f49c5efd4f264cb9f70a06eab078838c016/app. Installed ONLY one source-pin numbered 98 override for the original inactive heartbeat service. Security remains PrivateNetwork=yes, default HOLD, minute timer disabled.
- One additional (only) one-shot explicitly flagged diagnostic from current pinned code returned an authentic original BS MARKET_ONLY_DENIED response in approximately 10s. Therefore source-only 4 tests and actual kernel peer checks pass, but genuine exchangeInfo heartbeat transport / fresh Binance proof has NOT passed. Cause of original BS denial is not proven. Do NOT activate minute timer or claim a successful real next-minute proof until source/broker negative reason is investigated without extra Binance request bursts.
- Root-only mode0600 rollback manifests:
  /opt/bottrade-spot/rollback/g1b-authentic-minute-heartbeat-0ef00e4454fb8d805fae8e5d41ec5dc9b748a6c6/rollback_manifest.json
  /opt/bottrade-spot/rollback/g1b-heartbeat-frame-safe-0f8b2f49c5efd4f264cb9f70a06eab078838c016/rollback_manifest.json
  Both preserve exact source hash, actual inactive/disabled state, and revert-only-new-heartbeat unit/source actions. No baseline BS/PAPER/Web/Micro original unit, history or trading change.

## Whole-public-IP owner inventory clarification

One globally assigned IPv4 directly on VPS network interface; kernel default route uses this same address as source. No private IPv4 on host and ip_forward=0. This materially reduces likelihood of shared NAT co-tenants, but DOES NOT prove that every live application sender is controlled by kernel no-bypass. Twelve Spot/S8-related timers were enumerated on VPS. Three separately packaged Binance research sender timers are actively PAUSED and their public REST code guarded in a root-owned overlay by PR #1563/#1564. Custom Signal one-minute Binance sender remains source-guarded HOLD, while active Web/BS/PAPER still DIRECT.

Root user crontab contains ten historical Binance Futures Paper V3 scanner/guard/executor jobs, all referencing a Futures distribution directory and runner paths that are absent on this host at audit time. Therefore they are not evidence of actual successful Binance Futures or Spot IP requests; preserve crontab untouched since it belongs to another project. Official USD-M Futures API uses fapi.binance.com; do NOT automatically debit fapi traffic against the Spot REST quota or falsely classify it as a verified Spot owner.

Scope acceptance: HEARTBEAT_SOURCE_STAGED_AND_DISABLED_PASS / THREE_NONWEB_RESEARCH_BINANCE_DIRECT_OWNERS_PAUSED_PASS / COMPLETE_IP_NO_BYPASS_STILL_HOLD / REAL_GOVERNED_MINUTE_RECEIPT_HOLD / MICRO_SONAR_LIVE_HOLD.
