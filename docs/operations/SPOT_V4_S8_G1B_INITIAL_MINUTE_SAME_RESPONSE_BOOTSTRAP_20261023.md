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

## Actual VPS isolated deploy and verification — 2026-10-23 18:32–18:36 WIB

- Source PR #1550 MERGED SHA 818d71c7c690eadbdb86045b1ccaac46a9643191. Exactly FOUR targeted offline tests PASS. No Binance requests performed by the tests.
- New root-owned Git-pinned immutable app /opt/bottrade-spot/releases/818d71c7c690eadbdb86045b1ccaac46a9643191/app with trusted existing Python venv. Exact merged source hashes: real shared-IP core 75a311526a360794d2f3dd74ffae3bf041d2188733d770cee9ea759a4922544a; unified gateway d8699b949b96f26ace3dd597d63f6f50997dd2c980a1f42394f3471da272cd20.
- Only the existing static/manual spot-v4-s8-global-market-egress-hold.service was repointed to the new reviewed release; unit verified with systemd-analyze and restarted. Actual ACTIVE PID1868671, owner UID977, PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=all. Gateway cannot issue any external Binance requests in this release.
- Actual socket ownership UID977:GID971 and mode0660 preserved; an unauthorized root client not matching exact Web systemd MainPID was rejected by kernel-attested dispatcher. A UID977 unit-specific import check using its PINNED venv confirmed missing full-IP policy and ledger still fails closed. An initial manual import used the OS Python interpreter without application dependencies; corrected to pinned venv, and the correct actual UID977 test PASS. Existing BS/PAPER/Web services remained active and unchanged, with their original direct traffic modes.
- Operator whole-IP attestation and actual protected live quota ledger remain absent. No actual initial-minute Binance GET was sent through the gateway. The script provides an egress-path implementation that is READY FOR A FUTURE REVIEWED CUTOVER, not live actual IP admission.
- Root-only rollback mode0600: /opt/bottrade-spot/rollback/g1b-initial-minute-818d71c7c690eadbdb86045b1ccaac46a9643191/rollback_manifest.json. Previous pinned isolated gateway unit saved at same location. Rollback affects only the new static gateway unit; does not change BS/PAPER/Web/Micro, trades or historical Sonar.
- Previous real original nine-file Sonar parity remains certified at 954546364 bytes and 114642 unique registrations, but Micro data is not fresh and /api/v2/sonar remains STALE.

Postdeploy: FIRST_MINUTE_BOOTSTRAP_GATEWAY_SOURCE_AND_ISOLATED_RUNTIME_PASS / REAL_SHARED_IP_CUTOVER_HOLD / MICRO_SONAR_LIVE_HOLD.

## Next concrete cutover
Independently attest every Binance REST egress tenant and enforce no-bypass for Web/BS/PAPER while preserving WebSockets. Establish trusted complete operator policy, live protected ledger, and real gateway network sender; switch all three services to reviewed UDS with atomic rollback. Confirm real Binance first-minute exchangeInfo+header, subsequent reserved rollover across multiple minute boundaries, 429/418 handling and that old direct connections stop. Only then admit UID980 Micro guarded requests and resume natural fresh Sonar producer under a frozen single writer. Do not re-copy intact original historical files.
