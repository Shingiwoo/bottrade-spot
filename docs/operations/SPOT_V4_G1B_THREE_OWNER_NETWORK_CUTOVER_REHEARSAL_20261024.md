# G1B Web–BS–PAPER network no-bypass maintenance rehearsal

Date: 2026-10-24 WIB. Project: Shingiwoo/bottrade-spot S8. **This is a temporary nonproduction cutover rehearsal, not LIVE governor activation.**

## Governing facts

Binance Spot official REST limits: https://developers.binance.com/en/docs/products/spot/rest-api . Each public REST response reports actual IP REQUEST_WEIGHT used headers, not per-API-key capacity. HTTP429 requires backoff and continued violation causes HTTP418. The previously deployed gateway has a valid real `GET /api/v3/exchangeInfo?symbol=BTCUSDT` one-response diagnostic through original BS UDS, but no complete root-owned all-IP owner attestation or authentic governed ledger exists.

Root V​PS inventory invoked via the immutable read-only `spot-v4-s8-g1b-egress-inventory.service` confirmed active BS/PAPER broker processes but observed additional Web and an unattributed socket. A socket sample does **not** establish full same-IP ownership or no future senders. Custom Signal direct Binance KLINES is explicitly held; three legacy Macro Binance research timers are intentionally paused and source guarded.

## Reviewed temporary service overrides

- Web `98-g1b-web-localonly-cutover-rehearsal-20261024.conf`: explicit exclusive UDS client, `IPAddressDeny=any` and `IPAddressAllow=localhost`, preserving the HTTP UI bound to loopback. This also prevents Web's outbound Binance WebSocket port 9443 and **all other external HTTPS**, so it must never be left installed as a permanent WebSocket-preserving solution.
- BS and PAPER `98-g1b-broker-uds-only-cutover-rehearsal-20261024.conf`: both same reviewed source, explicit `governed_uds`, `PrivateNetwork=yes`, only `AF_UNIX`, blanket `IPAddressDeny=any`, zero capabilities. Stop only the two reviewed S8 market timers before testing. Existing peer credentials, business logic, PAPER frozen modules and root-owned single outbound gateway are unchanged.
- Four focused no-network source tests PASS. Overrides are not enabled in the baseline main service units and are expressly for short-lived, operator-controlled acceptance with a trap restoring originals.

## Actual VPS observations

1. **Web-only rehearsal PASS (05:49 WIB).** Temporary Web override was installed, unit verified and restarted. Effective systemd showed denied all IPv4/IPv6 except localhost (`127.0.0.0/8`, `::1/128`). Web `/health`, `/macro`, `/sonar`, `/api/v2/sonar` remained HTTP200; actual historic Sonar 100 symbols STALE. Chart GET returned HTTP503 because complete operator quota policy is absent. Web had ZERO observed established external TCP connections after restart. Sonar historical file size/mtime unchanged. Trap removed the override, reloaded and restarted only Web successfully.
2. **Simultaneous three-owner rehearsal CONDITIONAL HOLD (about 05:51 WIB).** Both broker services actually restarted in Unix-only, with `PrivateNetwork=yes` and `IPAddressDeny=0.0.0.0/0 ::/0`; original BS UID979 and PAPER UID978 UDS client requests returned genuine `MARKET_ONLY_DENIED` before any public Binance HTTP admission. Web service also started with actual kernel `IPAddressDeny=0.0.0.0/0 ::/0`. Immediately querying its local UI hit a client HTTP timeout during the three-service restart; therefore final combined HTTP/UI and all-PID external socket acceptance was **NOT COMPLETED**, and must not be called PASS. The automatic trap removed all three temporary overrides, daemon-reloaded, restarted Web/BS/PAPER, and restarted both S8 market timers. It reported original units/timers restored and exit1. Exact Web startup readiness timing remains to be validated before another simultaneous attempt; use bounded readiness polling rather than assuming ActiveState means HTTP ready.
3. The protected global owner policy file and live quota ledger remain absent. The governed gateway is not authorized to send market requests. No trading was active, no fabricated policy or quota was produced, no permanent firewall changes were installed, and no Sonar writer/history was modified.

Web-only root mode0600 rollback receipt: `/opt/bottrade-spot/rollback/g1b-web-localonly-rehearsal-20261024/rollback_manifest.json`. Original unit snapshots and combined verification logs were saved under the same root-only directory.

## Remaining actual blockers to LIVE

Prove complete external Spot REST owner attribution and no-bypass for all senders behind the public IP (not merely Web, BS and PAPER). Introduce a reviewed WebSocket-preserving split or other scoped Web network egress protection; generic Web `IPAddressDeny=any` breaks the rolling ticker stream. Make the three-owner maintenance readiness deterministic and accept simultaneous no-bypass. Only after that, provision independently reviewed root-owned attestation, perform actual single gateway first-minute and subsequent-minute ledger/header proof, protect HTTP 429/418, enable the minute heartbeat, and admit UID980 Micro then fresh Sonar writer. No approval to mark LIVE from this rehearsal.

**Status:** WEB_KERNEL_LOCAL_ONLY_PASS; BS/PAPER_SIMULTANEOUS_UNIX_DENIAL_PASS; THREE_OWNER_FULL_ACCEPTANCE_HOLD_WEB_STARTUP_TIMEOUT; GLOBAL_IP_LIVE_GOVERNOR_HOLD; MICRO_SONAR_LIVE_HOLD.
