# G1B BS broker — authenticated public sender response receipts (2026-10-22)

## Why this is a bounded integration milestone

Gate A source mapping already identified multiple direct public Spot senders: BS, PAPER, and Web, with additional conditional same-IP tenants still unverified. Existing Web actual sender telemetry was deployed in PR #1483 and naturally observed X-MBX-USED-WEIGHT-1M responses. The BS public-only broker, however, had no active actual-sender header reconciliation. The Git shared-IP ledger is explicitly synthetic and owner-2 only; enabling it as a live global admission governor before all tenants are attributable is FORBIDDEN.

Authoritative source: docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md and docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md. Official Binance Spot limit: https://developers.binance.com/en/docs/products/spot/rest-api#limits; IP-based REQUEST_WEIGHT, X-MBX-USED-WEIGHT-*, 429/418 and Retry-After. No additional Binance requests may be made for acceptance.

## Scoped repair

- Existing S8 BS market-only Unix broker script scripts/ops/spot_v4_s8_public_market_bs_singleflight_v1.py adds an on_response callback to the **existing** fetch_public_json transport. No changes to the method, URL, params, 45-second exchangeInfo singleflight, socket path, SO_PEERCRED trusted client UID979, concurrency bound 16, UDS return payload, or fail-closed deny rules.
- New pure bounded metadata formatter screener_v33/spot_v4/s8_public_market_sender_receipts_v1.py emits records model SPOT_V4_G1B_S8_BS_ACTUAL_SENDER_RESPONSE_V1 to the existing broker journal. Trust is the **service identity** (UID977 broker serving UID979-only socket), never a label provided over UDS. Endpoint enum is from already-validated public path, integer HTTP status, validated numeric used-weight intervals, Retry-After when status is 403/418/429, timestamp and bool of absent global governor. No symbol, endpoint query, arbitrary hostname/IP/header, exception text, response body, private key, credentials or payload. Best-effort logger failure cannot interrupt an otherwise valid market response. SPOT_V4_G1B_BS_SENDER_TELEMETRY=0 disables messages.
- The callback runs on actual completed HTTP response **before** the source checks non-200; 429/418 may be recorded without modifying upstream retry/backoff (still outside this milestone). ExchangeInfo cache hits do not cause extra HTTP and do not create fake sender events.
- This milestone does NOT coordinate admission, reserve shared-IP weight, grant new P2-A budget, add a second scanner/broker, change canonical READY, PAPER, BE, LIVE or Binance authentication, or claim missing same-IP tenants are absent.

## Audit / Test / Deploy / Verify gate

1. Audit real immutable BS broker source SHA256 4f3ed3755e7959cf9da7a99745f1edbacdafd805c94cdb70b5e51d294d9a00f8 and egress-contract SHA256 721925af234b1cd33bd7a55931dbdf347db8830e52cde862913d4fde25113dc4 matched Git. Existing broker UID977 group spotv4bs, socket mode 0660, BS peer UID979, current separate PAPER broker untouched.
2. Isolated fake session callbacks: successful GET with x-mbx header, rejected status 429 and Retry-After, unknown/secret response headers sanitized, logger failure, disabled behavior, 8-client exchangeInfo singleflight and the existing market-only/routing/bounded concurrency tests. No network Binance access. Existing privileged test run: 40 PASS; legacy mock fetch signature updated to allow new on_response kwarg.
3. The older UDS broker suite contains tests requiring non-root test process identity; when run as root, those tests fail on the **existing** dedicated-nonroot-UID guard. Do NOT treat them as a new regression or mark PASS unless rerun under an actual non-root principal; no disabling this guard.
4. For production, **copy current immutable broker release** into a new read-only versioned release; overlay only two audited source files. Use same pinned Python venv, same UID/GID, unchanged socket/permissions. Test process import with current interpreter, do not use network test calls. Before switching, BS oneshot MUST be inactive; never stop/restart broker mid-Unified-BS cycle. Keep old unit drop-in and immutable release for exact rollback; apply one new later-sorting systemd drop-in to change only broker source root to new immutable version, and restart ONLY spot-s8-public-market-bs.service when safe. Fail = rollback original drop-in, daemon reload/restart, verify.
5. Verify actual live broker process source path, UID, socket permission, both BS/PAPER timers and stages; observe headers from naturally occurring BS cycles only, no extra Binance probes. Git receipt only after acceptance.

## Gate status

This change can PASS independently as bounded actual-sender telemetry but full Gate A and Gate B remain HOLD until complete shared-IP tenant coverage and an atomic, source-trusted, observed-header-conservative governor for **all** live Spot market senders exists. No future source pilot/extra Binance acquisitions allowed merely because this logging change passes.

SOP v2.1 remains the trading SOP and v2.2 the entry timing addendum; this is purely infrastructure.

### Additional real-principal isolated acceptance

Root-run broker structural/regression suites: 40 PASS. The Unix public-market client suite (21 cases) was run independently under the actual nonroot UID979 spotv4bs using a disposable standalone copy of repository modules under /tmp and the existing pinned production BS-broker venv: **21/21 PASS** (2026-10-22). No service/socket changes and zero exchange API calls were made for these test cases. The temporary nonroot QA directory was removed after the run. Total scoped tests: **61 PASS**.

## Real VPS staged release and cutover guard — 2026-10-22 12:54:46 UTC

**Source PR #1485:** merged to Git main at `355dbb2c4500bdfc551979773259d0b0a7ace299`. Actual current source parity before staging: old BS public broker script SHA256 `4f3ed3755e7959cf9da7a99745f1edbacdafd805c94cdb70b5e51d294d9a00f8`, unchanged S8 public-only egress contract SHA256 `721925af234b1cd33bd7a55931dbdf347db8830e52cde862913d4fde25113dc4`.

**Independently accepted patch:** root isolated 40 PASS; actual nonroot UID979 isolated UDS 21 PASS; Documentation Sync PASS. New immutable broker application has already been staged at `/opt/bottrade-spot/releases/g1b-bs-sender-a8ab05a5-20261022/app`, copied from real existing release with **only the broker executable and new metadata module overlaid**. Staged actual broker program SHA256 `0195eb824911ead4b20fd9297f5db2089d1a7dc7a774db9e01c637b1a76e8b68`; metadata module SHA256 `16b45c7aa7b7d510f05b3ecfcbdb15913e353d2175f82eb69616b8de31c83cde`. Original interpreter/venv preserved. Source import, public-only POST deny, and true nonroot UID977 `spotv4market:spotv4bs` staged import+safe sanitizer all PASS.

**Deploy gate: HOLD_BS_ORIGINAL_ONESHOT_ACTIVE.** The original production `spot-v4-unified-bs-v1.service` was `activating` with PID `1345953` since 2026-10-22 12:50:10 UTC, still running at 12:54:46 UTC (4min35s elapsed, 30 service tasks). A bounded 14-second exact-idle wait returned no safe interval. **Correctly NO restart was executed, no new systemd drop-in installed**, and running BS market broker remains at original immutable `55d861b63c3543bae7fbc6488d8b8c77a886e318`. PAPER and Web remain unchanged and active. Deliberately refuse broker restart while canonical BS/its children can have pending UDS operations; do not silently miss the natural cycle or alter trading state. The staged release is *not deployed*. Socket/header natural acceptance must remain NOT_PROVEN for this new BS metadata module.

**Safe remaining cutover action** (separate bounded operator session, not an asynchronous task): first verify original BS oneshot and child tree idle with no imminent trigger, current broker active and old known-good unit; create a later-sorting reversible systemd drop-in for BS broker only overriding WorkingDirectory, PYTHONPATH to the staged immutable app and ExecStart to the pinned old Python venv with identical `--socket` and `--allowed-peer-uid 979`. Daemon reload and restart only the BS public broker, rollback the drop-in + restart original if source/UID 977/socket mode 0660/group spotv4bs/PAPER/BS-timer checks fail. Observe actual natural BS response headers after cutover before a full VERIFY PASS. Do not start extra requests. The original private BS state/READY/PAPER/BE/LIVE remains protected.

**Gate summary:** AUDIT PASS; REPAIR PASS; OFFLINE TEST PASS (61 total); GIT DOC PASS; IMMUTABLE STAGING PASS; **DEPLOY HOLD / NATURAL VERIFY NOT YET DONE**. G1B Gate A full shared-IP coverage HOLD; Gate B global atomic IP-weight admission NOT IMPLEMENTED. The source telemetry is not a quota governor and does not grant P2-A pilot.


## Actual production cutover receipt — 23 October 2026, 05:54 WIB (2026-10-22T22:54:49Z)

STATUS: DEPLOY_PASS_BS_PUBLIC_BROKER_SENDER_ONLY. This entry supersedes the earlier staging-only HOLD for the narrowly scoped BS broker source. **It does not supersede full same-IP Gate A HOLD or Gate B NOT_AUTHORIZED.**

### User-authorized controlled maintenance and safety

The administrator-authorized maintenance script was transferred to VPS vmi3305168 via SentinelX attachment transfer. The original script was checked against its SHA256 before first execution. The procedure stopped the Unified BS **timer only**, allowed the already-running BS oneshot to complete normally without signals or forced restart, switched the BS-only broker in a genuinely idle slot, and restored the original BS timer on exit. Web and PAPER broker/timer untouched, no additional Binance REST probes. Existing current production READY/PAPER/BE/LIVE mutation policies and broker UDS ACL unchanged.

There were two automatic safe rollbacks before success:
- 2026-10-22T22:47:07Z–22:48:15Z: after the BS oneshot naturally finished at 22:48:11Z, an instantaneous socket-stat validation raced broker socket creation immediately after a systemd Type=simple restart. The rollback removed the later drop-in, restarted the known-good original BS broker and restored the BS timer. No missing socket remained after rollback.
- 2026-10-22T22:50:52Z–22:52:40Z: the immediate broker PID/process-cwd readiness checks were still before initialization completion; original broker and timer were again restored successfully.
- Fix applied only to the **operator maintenance procedure**: a bounded composite readiness check verifies that the service is active, PID is valid, process cwd matches the staged release, effective WorkingDirectory matches, and Unix socket exists with exact original owner, group and permissions. Allow up to 20 seconds after systemd reports Type=simple active. Security requirements were NOT relaxed. Corrected procedure SHA256: bbd73e6e3cfc59a950a1d95eb902b3b5b5d51b7ec784b4fccfc25c21eb9d1ace (operator script transferred under /mnt/spot/ext/tmp/g1b_bs_maintenance_cutover_20261023.sh, not application code).
- 2026-10-22T22:54:48Z–22:54:49Z: original BS oneshot was already confirmed inactive, timer paused, immutable BS broker cutover succeeded, then timer restarted. Recorded FINAL_RESULT=0.

### Effective production verification (SentinelX root read-only)

- Production unit: spot-s8-public-market-bs.service ACTIVE; PID 1564567, effective WorkingDirectory /opt/bottrade-spot/releases/g1b-bs-sender-a8ab05a5-20261022/app; runs as spotv4market (UID977), group spotv4bs, while original UDS client allowlist remains UID979.
- New reversible systemd drop-in active: /etc/systemd/system/spot-s8-public-market-bs.service.d/92-g1b-bs-sender-receipts-20261022.conf. Original drop-ins and immutable broker release 55d861b63c3543bae7fbc6488d8b8c77a886e318 retained for rollback. No shared/third broker was installed.
- Unix socket /run/bottrade-spot-public-market/bs/market.sock is a real socket with **0660 spotv4market:spotv4bs**. Broker source SHA256 0195eb824911ead4b20fd9297f5db2089d1a7dc7a774db9e01c637b1a76e8b68; sender-observer SHA256 16b45c7aa7b7d510f05b3ecfcbdb15913e353d2175f82eb69616b8de31c83cde. Both match staged tested source.
- Unchanged components confirmed ACTIVE: spot-s8-public-market-paper.service, fresh-rotation-web.service, spot-v4-unified-bs-v1.timer and spot-v4-canonical-signal-dev-paper-v1.timer. Original BS service resumed under its timer after maintenance, e.g. PID1564686 at 2026-10-22T22:56:07Z. There was no forced kill of a BS cycle.
- Stage receipt diagnostics last seen evaluated 2026-10-22T22:51:08Z: status PASS_RESEARCH_STAGE_RECEIPT_CYCLE, native_watch_appended=3, ready_mutation=false, paper_mutation=false, be_mutation=false and live_order_change=false. This is the last completed Stage evidence then, **not** proof that the first post-cutover BS cycle itself had already completed at 22:56:41Z.

### Authentic naturally occurring Binance sender responses

At 2026-10-22T22:56:07Z, bounded actual broker journal parsing since cutover observed **250 authentic completed HTTP response events**: KLINES 245, TICKER_24H 4 and EXCHANGE_INFO 1. HTTP 200 250/250; valid numeric X-MBX-USED-WEIGHT-* counter(s) present in **250/250**; HTTP403/418/429 0 in that bounded sample. One authentic initial EXCHANGE_INFO counter showed X-MBX-USED-WEIGHT-1M=24. These are **IP-wide exchange-reported counters, not the isolated BS-owned quota**, and this sample cannot establish all other tenants, every retry, or future rate-limit behavior. The observed events were generated by **normal BS operations**, never a synthetic request to Binance for testing. The source handler emits exactly one callback per completed upstream response and does not log identifiers or change market decisions.

### Final acceptance and remaining gates

AUDIT=PASS, REPAIR=PASS, OFFLINE_TEST=PASS (40 root + 21 real UID979 IPC = 61 PASS), IMMUTABLE_STAGE=PASS, BS_BROKER_DEPLOY=PASS, RUNTIME_SECURITY_VERIFY=PASS, NATURAL_SENDER_HEADER_OBSERVATION=PASS (bounded 250). Two startup-race validation failures recovered automatically before final acceptance, and timer restarts were explicitly verified. No BE/READY/PAPER/LIVE authority was added.

**Full G1B Gate A remains HOLD**: response attribution for all other same-IP actual senders and retry paths is not exhaustively proven. **G1B Gate B NOT_AUTHORIZED**: no production shared-IP atomic reserve/reconcile/backoff governor has been deployed; Web/PAPER remain independent. This cutover may not authorize new discretionary market-data acquisition or P2-A coin-source pilot.

Rollback if needed: stop BS timer only for a bounded interval, wait for active original BS cycle to finish, remove the named 92-g1b drop-in, daemon-reload and restart only BS public-market broker on original immutable release; verify socket mode/UID and original broker, then restore timer. Do not interrupt BS while running.

## 2026-10-25 — Session 4 cross-stage closed-kline reuse candidate

Fresh Rotation was traced in isolation with worker-14: 934 logical kline calls produced 934 actual Binance kline requests in 112.503 seconds, with zero repeated symbol/timeframe keys inside that Fresh run. Therefore no local Fresh-only cache is justified. The duplication relevant to Session 4 is sequential Pure Discovery → Fresh Rotation acquisition of the same closed candle windows.

The candidate changes only the existing BS public-market broker. For validated GET `/api/v3/klines` packets with exactly `symbol, interval, limit, endTime`, and only intervals 15m/1h/4h/1d, the broker can retain a bounded tail keyed by symbol + interval + the UTC candle bucket implied by endTime. A request in a different candle bucket always misses. Requests with startTime, timeZone, unsupported intervals, malformed fields, or any other shape bypass the kline cache and preserve the original upstream path.

Memory is explicitly bounded: 2048 entries maximum, TTL at most 600 seconds, and a deep Pure response is trimmed before storage to the largest tail needed by Fresh (122 raw rows for 15m/1h, 92 for 4h, 72 for 1d). Cached capacity is the minimum of requested limit, configured store cap, and **actual returned row count**; empty responses are not cached. Therefore a later request larger than the actual stored tail is never answered from cache, including newly listed symbols with short history. The broker's existing MAX_ACTIVE=16, exchangeInfo 45-second singleflight, UID977 service / UID979 peer boundary, 0660 Unix socket, public-only GET allowlist, response telemetry and Binance HTTP handling are unchanged.

Closed-candle safety is supported by the current canonical client behavior: raw klines are converted with `close_time <= as_of`, so the still-open candle is excluded. Offline parity coverage proves that even if that open raw candle changes later within the same bucket, the closed frame consumed by analysis is identical. When the bucket changes, a new upstream request is mandatory.

Predeploy runtime source SHA256 is `4a3acf6585ece8663f7ff6fb0c3e78e4e8167c4c961f13653947af5625daf769`, identical between active production broker and Git main. Broker baseline MemoryCurrent observed before candidate cutover: 179,826,688 bytes. Deployment must pause only the existing Unified BS timer, allow any running BS oneshot to finish, replace only the existing broker source via immutable release/drop-in, restart only that broker, then restore the timer. Forward acceptance must use natural Unified BS traffic; no synthetic Binance probe.

## 2026-10-25 — Session 4 production closeout

**Final source:** PR #1630 / `3ed5516289da3aed2182dce71ad51c71d7797eef` introduced closed-kline reuse; PR #1631 / `ebcfbc6dd52855e2ae0c7fc5add2fd20cab9a46b` tightened the short-history invariant so cached capacity can never exceed the actual returned row count. Final immutable broker release is `/opt/bottrade-spot/releases/bs-cross-stage-kline-ebcfbc6d-20261025`, source SHA256 `0533ff2169dd25c683750e1ccded64770472a7865eb54c982710048925536d15`.

**Heavy production evidence:** the pre-repair isolated Fresh baseline generated 934 actual KLINES upstream requests and took 112.503s. In a natural Unified BS cycle after Pure Discovery had populated the existing broker cache, Fresh ran from 23:19:26.358079Z to 23:20:51.980982Z and completed in **85.623s**. Exact broker sender telemetry in that Fresh window contained **314 KLINES** instead of 934, a **66.38% reduction** (620 fewer kline requests). Because Binance Spot `GET /api/v3/klines` has request weight 2, those 620 suppressed calls correspond to 1,240 endpoint-weight units that this Fresh stage did not send upstream; the exchange-reported 1m counter remains IP-wide and must not be interpreted as BS-exclusive quota. No HTTP 429/418 occurred. Fresh output remained PASS with scanner returncode 0, Stage-1 selected 235 / qualified 203, Stage-2 selected 90, final candidates 37 and Top-10 10.

**Whole heavy cycle:** systemd journal gives exact first acceptance cycle 2026-10-24T23:14:43.648864Z → 23:23:03.091023Z = **499.454s (~8m19s)**, status 0/SUCCESS. The earlier watcher field spanning 626.318s accidentally included an immediately queued second timer cycle and is explicitly superseded; do not use that combined field. Against the Session-3 controlled ~541s cycle, observed whole-cycle wall-clock improved about **7.68%**, but remains above five minutes. End-to-end cadence remains a separate Session-5 acceptance/repair scope.

**Memory cost:** broker baseline before Session 4 was 179,826,688 bytes (~171.5 MiB). After two back-to-back cache-filling cycles, the maximum observed broker peak was 364,199,936 bytes (~347.3 MiB), an increase of about 175.8 MiB. The VPS had about 11 GiB total RAM and 8.4 GiB available at observation time. Cache ownership remains in-memory inside the existing broker process only and is hard-bounded: max 2,048 entries, TTL <=600s, and stored tails 122/122/92/72 raw rows for 15m/1h/4h/1d. No disk cache or new state owner was introduced.

**Final-source health verification:** after PR #1631 cutover, a controlled Unified BS run with the normal pipeline completed 2026-10-24T23:27:50.290037Z → 23:30:08.958205Z = 138.668s, status 0/SUCCESS. It emitted 255/255 HTTP 200 broker sender receipts, 245 KLINES, no HTTP 429/418, max observed IP-wide 1m weight 992. Fresh correctly returned `SNAPSHOT_FRESH` and did not spawn its heavy scanner because the existing Fresh snapshot was only ~7 minutes old; therefore this run proves final-source pipeline health, not heavy-cache performance.

**Safety and rollback:** UID977 broker / UID979 client, `0660 spotv4market:spotv4bs` Unix socket, public-only GET allowlist, Binance origin, existing sender mode, MAX_ACTIVE=16, exchangeInfo singleflight, READY/PAPER/Telegram/BE/LIVE/order boundaries and strategy semantics were unchanged. Immediate PR #1631 rollback target is `bs-cross-stage-kline-3ed55162-20261025`. Full Session-4 rollback removes `/etc/systemd/system/spot-s8-public-market-bs.service.d/zzzzz-cross-stage-kline-reuse-20261025.conf` only while the BS timer is paused and BS oneshot idle, daemon-reloads, restarts the existing broker, verifies socket/UID/source, then restores the timer.

**Final state:** broker active on the final immutable release; existing Unified BS timer active/enabled. Receipt: `/mnt/spot/research/ops_audit_receipts/root/bs_cross_stage_kline_3ed55162_20261025.txt`. Full G1B Gate A/B remains unchanged/HOLD; this reuse repair does not grant additional market-data budget.

## 2026-10-25 — Session 5 cadence repair candidate

The Session-4 heavy acceptance cycle was 499.454s. Exact broker telemetry for the Pure→Fresh interval recorded 1,935 KLINES upstream calls over roughly 282s. The existing closed-kline cache cannot materially help the next heavy Pure refresh because its universal 600s TTL is shorter than the Pure 12-minute tracker horizon and its stored long-TF tails are smaller than Pure's raw 262-row requests.

Session 5 changes only the existing BS public-market broker cache. The 15m policy remains 600s / 122 rows. 1h, 4h and 1d may retain up to 3600s and 262 raw rows. Cache identity remains symbol + interval + candle bucket; therefore crossing the interval boundary cannot hit an older candle bucket. A newly stored bucket removes the prior bucket for that exact symbol/timeframe before the 2048-entry global bound is applied.

This specifically targets two duplicate classes without changing scanner semantics: (1) main-scan long-TF frames can satisfy later smaller revalidation requests in the same Pure cycle; (2) later tracker-stale heavy Pure refreshes can reuse 1h/4h/1d only when those exact UTC candle buckets remain current. 15m is intentionally kept short because it rolls frequently and remains the primary short-TF freshness boundary.

Acceptance requires a full-universe production cycle after a priming cycle, no 429/418, unchanged counts/coverage semantics, exact source/socket/UID checks, and explicit memory measurement. A cold broker/bootstrap cycle is tracked separately from steady-state cadence; no claim of sub-5-minute heavy cadence is allowed until a natural/controlled stale-Pure cycle proves it.

## 2026-10-25 — Session 5 production acceptance

Final source is PR #1633 merge `d15c1ba4330be59fdde912b22f833898bad84efa`, deployed through immutable broker release `/opt/bottrade-spot/releases/bs-cadence-longtf-d15c1ba4-20261025` with source SHA256 `04a11c41d7337fd18dd86d9f5c7e321df09ef6bdd863e032ed1b54ffb9537491`.

A cold-prime cycle after broker restart completed in **458.715s**, status 0/SUCCESS, with 2,320 KLINES upstream sender receipts and no HTTP 429/418. It was intentionally treated only as cache priming.

The decisive steady-heavy cycle started only after Pure discovery had aged **12.220 minutes**. Its Pure sidecar independently reported tracker age 12.253 minutes, `refresh_reason=TRACKER_STALE_OR_MISSING`, `refreshed=true`, scanner returncode 0, eligible 360 and selected 60. Therefore this was a real full Pure refresh, not a snapshot-fresh bypass. The complete Unified BS cycle finished in **369.837s (~6m10s)** with status 0/SUCCESS.

Steady-heavy sender telemetry recorded **1,166 KLINES**, 1,254 total sender responses, 1,252 HTTP 200 plus the existing two optional-ticker HTTP 400 responses, **zero HTTP 429/418**, and max observed IP-wide 1m used-weight telemetry 1,514. Session-4 heavy-cycle windows totalled 2,435 KLINES, so observed full-cycle KLINES fell about **52.11%**. Session-4 heavy wall-clock was 499.454s; Session 5 reduced this to 369.837s, a **25.95% improvement**.

The target is nevertheless **not closed**: 369.837s remains about **69.837s above the nominal 300s cadence**. Session 5 therefore accepts the broker-cache repair but explicitly leaves cadence validation OPEN/FAIL against the 5-minute objective. Further work must identify the remaining stage-level wall-clock without reducing the full-universe denominator, changing timeframes/indicators, weakening closed-candle provenance, or bypassing canonical revalidation.

Memory observed during acceptance was approximately 446,214,144 bytes current and 503,889,920 bytes peak for the broker. The cache remains in-memory only, globally capped at 2,048 entries, 15m capped at 600s/122 rows, long TFs capped at 3600s/262 rows, and superseded symbol/timeframe buckets are removed on replacement. No new service, socket, disk cache, endpoint, feeder, scheduler, or trading authority was introduced.

Receipts: `/mnt/spot/research/ops_audit_receipts/root/session5_longtf_cache_d15c1ba4_20261025.txt` and `/mnt/spot/research/ops_audit_receipts/root/session5_longtf_cache_acceptance_20261025.txt`.
