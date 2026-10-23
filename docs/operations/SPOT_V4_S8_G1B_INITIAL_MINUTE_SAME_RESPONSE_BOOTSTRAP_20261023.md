# G1B authentic first-minute Binance exchangeInfo bootstrap

Date 2026-10-23 WIB. Scope: first minute of single Web/BS/PAPER shared-IP governor. Source and network-isolated gateway only, not LIVE.

## Audit
- Existing source had a controlled next-minute probe but NO first-minute reserved intent, meaning the live gateway would deny every normal market GET when quota.json was missing. Existing bootstrap accepted a supplied upstream body without durable prior send intent. This is not safe to treat as live admission.
- Binance official Spot REST docs: https://developers.binance.com/en/docs/products/spot/rest-api . Request weights are IP-scoped; valid exchangeInfo rateLimits and real X-MBX-USED-WEIGHT-1M headers establish observed quota, 429/418 require backoff.
- In current VPS, Web/BS/PAPER are DIRECT, unified gateway is PrivateNetwork=yes and root operator whole-public-IP attestation/ledger are missing.

## Repair
- Existing LockedIPGovernor now provides begin_initial_probe: a fixed BS owner UID979 can create precisely one exclusive, fsynced first-minute exchangeInfo request intent under root-attested UID977 quota directory, guarded by existing interprocess flock. Unique ID, UTC minute, policy digest and timestamp bind the intent. Marker is permanently retained across success, crash, and restart as a replay tombstone, disabling duplicate probes and legacy bootstrap bypass.
- complete_initial_probe only commits actual one-response 200 public exchangeInfo JSON plus X-MBX-USED-WEIGHT-1M header if unique ID/minute matches and age <=15s. It accounts weight20 already spent for BS, uses the actual header as a conservative shared-IP floor, and writes quota.json through fsync/atomic replace. Invalid response leaves a persistent intent and requires manual intervention; no retry or invented budget.
- The single Unix gateway tries an ordinary reservation; ONLY for fixed BS unfiltered exchangeInfo with genuinely missing quota.json can it call begin_initial_probe and make one original credentialless public GET. It reads and validates the complete JSON response before completing the first-minute ledger. WEB/PAPER/other endpoints cannot bootstrap. All other market routes remain fail-closed.
- No order/private routes, no new API keys or extra market traffic; source tests use fake upstream. The actual running no-network gateway remains isolated.

## Narrow validation
Four offline focused tests: valid same-response initial quota+spent-cost20; replay/foreign-owner/legacy bypass denied; invalid response retains HOLD; actual gateway dispatch reserve -> persisted intent -> one GET -> body+header commit. Four PASS.

Deploy source pinned to merged Git only as replacement static UID977 no-network gateway release; require kernel socket UID977/GID971, denied unauthorized peers, Web/BS/PAPER direct services intact, Web Sonar STALE, and 0600 root-only rollback. Add Git runtime closeout after deploy.

## Remaining LIVE and Sonar gates
Operator attestation of ALL Binance REST senders behind public IP; enforce no direct Binance REST bypass with network protections preserving Web UI/WebSocket; guarded all-owner shared ledger cutover and real multi-minute traffic/429/418 acceptance. Only then activate UID980 Micro for fresh FAST inputs and certify single Sonar writer/watermarks and fresh Web. Nine historical Sonar files are already intact, so no historic copy is required.

Predeploy: FIRST_MINUTE_SOURCE_PASS / LIVE_GOVERNOR_HOLD / MICRO_SONAR_LIVE_HOLD.
