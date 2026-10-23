# S8 Micro UID980 — dedicated market-only HOLD broker milestone

Date: 2026-10-23 WIB. Scope: secure Micro transport identity only, no new Binance traffic or Micro state publication.

## Audit

- Existing BS and PAPER public brokers accept only kernel SO_PEERCRED UID979 and UID978, respectively. Micro requires a dedicated socket at /run/bottrade-spot-public-market/micro/market.sock, owned by UID977 and under a UID977 private directory; spotv4micro is UID980/GID974.
- Micro owner preflight and delegated worker source exist, but Micro has no socket and protected state remains stale. Do not start the delegated worker or install its OnSuccess hook until the whole-IP governor is live.
- **Critical additional IP tenant:** the *active* Web market-stream source matches Git SHA byte-for-byte and uses Binance WSS on stream.binance.com:9443, but also performs direct Binance REST calls using HTTPS to api.binance.com and data-api.binance.vision (Spot klines, ticker/price and exchangeInfo). Journal records 102 WEB_PRESENTATION REST calls in 20 minutes at around 11:39 WIB: 60 KLINES and 42 TICKER_PRICE, all HTTP200 with Binance used-weight headers. Therefore the current three-owner PAPER/BS/MICRO shared-IP policy is incomplete and **must not be marked fully attested**.
- Official Binance Spot REST IP-limit docs: https://developers.binance.com/en/docs/products/spot/rest-api ; WebSocket market streams: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~

## Repair

- Added separate never-networked UID977 UDS at the required Micro path. Service group is spotv4micro GID974. Directory mode 0710, socket 0660, with kernel SO_PEERCRED exact UID980; any other peer is denied.
- Every framed request from the allowed UID is answered with a *negative* static payload: {"ok":false,"reason":"GLOBAL_IP_GOVERNOR_HOLD"}. It never forwards, retries, resolves DNS, opens HTTP(S), signs Binance requests or parses a user-selected URL. Only one bounded packet per connection is permitted.
- Service is PrivateNetwork=yes, AF_UNIX only, IPAddressDeny=any, no capabilities, NoNewPrivileges, strict filesystem protection and no new timer or PAPER trigger. **It is not a producer and not a Binance public-market sender.** The existing Micro UDS client treats every response as MarketOnlyRejected, never fallback to direct HTTP.
- Micro owner preflight may now advance its truthful observed status from HOLD_MICRO_BROKER_NOT_APPROVED to HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED, without producing data. No permission broadening on BS/PAPER sockets or protected Micro state.

## Acceptance and rollback

1. Four focused source tests (only UID980, different path fail closed, wrong server UID fail closed, systemd no-network/no-timer contract).
2. Merge Git and create root-owned exact-SHA immutable release with Python venv; install only the new manually-started service, not its enablement or delegated Micro worker.
3. Inspect actual PID UID/GID, socket directory/socket DAC, kernel peer behavior from UID980 and negative access as UID978/UID979, static response, active BS/PAPER and unchanged protected Micro/Sonar state.
4. Run the already installed Micro owner preflight manually; it should report HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED and zero market/trading mutations.
5. On any failure stop this separate unit and remove its socket via systemd, preserving original market brokers. Keep root-only rollback manifest; do not claim Micro/Sonar live.

## Next gate

Implement full-IP live quota coverage including direct REST Web presentation and other unclassified senders, then safely onboard existing BS/PAPER and public Web REST before changing the Micro socket from deny-only to governed forwarding. Finally activate the UID980 worker and migrate 9 canonical Sonar history files with single writer and registration watermarks.

Predeploy verdict: UID980_DENY_SOCKET_SOURCE_PASS_PENDING_RUNTIME / LIVE_GOVERNOR_HOLD / SONAR_PRODUCER_HOLD.
