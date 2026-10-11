# S8 P0 — Public market-only Unix gateway and kernel network airgap (2026-10-11)

**SCOPE:** Source-only fail-closed market-data boundary prototype, never promoted to a service or connected to BS/PAPER. Existing legacy services/timers remain active. **S8 PAPER cutover NO-GO.**

## Operator root gate accepted

At 2026-10-11 05:54:28 UTC the operator ran the previously reviewed `S8_OS_LIVE_ORDER_BOUNDARY_AND_ROLLBACK_READONLY_V1`. Verified outcomes:
- Root invoked true; candidate exact source `3c4c972a3516df3ab2fba915e740165b1c2e3cd9` **not installed**; both ExecStart paths still legacy.
- Neither service had the required OS network isolation. `User=root`, `PrivateNetwork` and `IPAddressDeny` MISMATCH; ProtectHome/ProtectSystem and capability restrictions missing or mismatched. `NoNewPrivileges` matched.
- All four systemd unit/timer file hashes were captured (user's preflight JSON). Six state roots inspected successfully, but `consistent_atomic_snapshot=false`, `rollback_restoration_tested=false`. `rollback_inventory.errors=[]` means scanned paths are readable; it **does not mean snapshot completeness**.
- Exit 4 `BLOCKED_NO_S8_PAPER_CUTOVER` is correct, not an application failure.
- Previous G1/G2, S7, G3, hardening tests have not been restarted as operational work. Old exact SHA source `3c4c972...` was used in isolated QA as a baseline, not deployed.

## Official public-data trust opportunity

Binance's [Market Data Only URLs](https://developers.binance.com/en/docs/products/spot/faqs/market_data_only) (published as updated 2026-08-08) explicitly describes `https://data-api.binance.vision` as **no-auth public-only**, with GET `exchangeInfo`, `ticker`, `ticker/24hr`, `klines`, `aggTrades`, and other endpoints. Binance's [General REST API Information](https://developers.binance.com/en/docs/products/spot/rest-api#request-security) separates `NONE` public data from `TRADE` authenticated signed endpoints. The official data-only host is a better upstream authority than an unrestricted `api.binance.com` proxy. No live HTTP request was made to either endpoint in this QA session.

## New source and static boundary

1. `screener_v33/spot_v4/s8_market_only_egress_contract_v1.py`
   - Literal origin `https://data-api.binance.vision` with **exact five public endpoint paths** matching known `BinancePublicClient` calls.
   - Accept only JSON packet fields `method/path/params`, method exactly GET and per-path parameter name allowlist. Reject `POST/DELETE/PUT/CONNECT`, orders, account, futures, margin, signed parameter names, arbitrary hosts/URLs, headers, cookies, body/auth fields, path traversal, and malformed or oversized frames.
   - Transport must be non-inheriting (`trust_env=False`), no proxy/client certificates/auth/cookies/unknown session headers; `allow_redirects=False`, `verify=True`, bounded timeout, bounded JSON response (16 MiB), no forwarding of caller credentials.
   - Conservative policy rejects unknown legitimate public endpoints. This is intentional fail closed. Any new endpoint must have documented market-only provenance and its own tests.

2. `scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py`
   - Separately nonroot Unix-domain socket server prototype, not an installed timer/service; rejects root service account, unsafe socket directories, existing paths, and unauthorized peer UID using kernel `SO_PEERCRED`.
   - Creates a clean `requests.Session` with proxies, cookies, auth, client certs and inherited environment disabled.
   - Only delegates the exact public GET packet to the bounded transport. Fake tests confirm signed order packet never reaches transport. **The broker is NOT an arbitrary TLS CONNECT proxy.**
   - Still needs a root-reviewed dedicated broker principal, socket group/mode, state/access namespace, service version pin, network egress policy, rate limiting, availability/freshness, Telegram separation and rollback before installation.

3. `scripts/ops/spot_v4_s8_market_only_kernel_airgap_smoke_v1.py`
   - Nonroot QA-only reproducible `bubblewrap --unshare-net` smoke. Inside isolated kernel namespace, test attempts direct external socket to reserved TEST-NET-1 (`192.0.2.1`) and expects `ENETUNREACH`; protected fake Unix socket GET succeeds; POST signed-order packet rejected. Zero Binance calls, no actual trading. Does not inspect current systemd services.
   - Root invocation is rejected; no systemd changes.

## Evidence / tests

- Positive and negative pure market-only policy tests + fake transport + real local Unix socket peer enforcement: **85/85 PASS**.
- Combined 23-suite previously scoped 305 + 85 new gateway tests: **390/390 PASS** in isolated QA with exact previous reviewed `3c4c972...` source plus added files from this branch.
- Rootless kernel airgap smoke: `DIRECT_INET_KERNEL_AIRGAP=PASS` (errno 101), `FAKE_PUBLIC_UNIX_REQUEST=PASS`, `FAKE_SIGNED_ORDER_REJECTED=PASS`, accepted fake requests = 1, real Binance calls = 0, `S8_CUTOVER_AUTHORIZED=NO`.
- Existing production unchanged, no source upgrade installed, no rollback event, no actual market request, no signed request.

## Network dependency gap and hard no-go

AST inspection of the exact source's two parent entrypoints found **35 distinct referenced child scripts** (26 Unified BS, 10 Signal Dev with one shared Micro observer). Nine distinct child scripts use `BinancePublicClient` or `urllib.request` directly: final qualification evidence, final qualification, final target exit, lane parent thesis, major mover context (urllib), sonar fast qualification, sonar threshold shadow, unified invalidation and unified market context. This is a shallow direct-child inventory, NOT a full transitive graph. Many nested modules may make additional egress calls.

The current BS/PAPER workflows also send Telegram messages and use other external intelligence. Turning on `PrivateNetwork=yes` before routing every **required** data input to the public Unix gateway and separating Telegram output would break natural cadence. The candidate nonroot service must never inherit an exchange TRADE credential, access root-owned private key files, contact unrestricted local Unix brokers, or have direct Internet access. A new broker's own upstream access must be separately constrained to the Binance data-only origin and publicly unauthenticated endpoints; source restrictions alone do not prevent arbitrary network activity after code compromise.

## Corrected rollback coverage

The previous six-root rollback inventory is incomplete. Actual `spot_v4_signal_dev_paper_v1` contains nested directories **signals, telegram, triggers, trigger_evaluation, events, deployments** alongside its 7 top-level files. These may contain PAPER lifecycle, dedup, and ledger identities and MUST be atomically captured in the same frozen epoch—not merely top-level files. The Generation Request script stores under **spot_v4_sonar_canonical_generation_bridge_v1**, not `spot_v4_sonar_generation_request_v1`. Other observed active roots include `spot_v4_unified_generation_requalification_v1` and `spot_v4_sonar_fast_qualification_v1`. Their exact writer and ownership registry must be discovered prior to declaring a complete freeze/restore. Unit fragments' SHA and root ACL must be preserved. NEVER restore append-only events or Telegram dedup independently of the frozen PAPER state.

Rollback phases remain: R0 exact unit/timer/drop-ins + owner and release hashes → R1 exclusive lock, timer pause, natural job drain and **all** writer freeze → root-only atomic snapshot of **all** state and ledger trees + dedup watermarks → R2 separately authorized candidate switch only after OS/trust gates → R3 candidate stop/drain then verified original unit files and reconciled ledger/dedup restore → R4 timers restored, no duplicate producer, two FRESH legacy cycles. No freeze/backup/rollback executed in this session; status **PENDING**.

## Provenance and next action

- The earlier source `3c4c972a3516df3ab2fba915e740165b1c2e3cd9` remains an exact **QA baseline**, not a trusted installed release; this PR adds gateway source and tests. A future release must be installed from the *exact new reviewed merged commit*, never by copying this branch code into `db637` or a partial `3c4` root source.
- Next engineering task: map all transitive source network calls; design candidate-only client Unix transport adapter for BinancePublicClient and other required public feeds; separate Telegram presentation into independently authorized, non-exchange capability channel; implement/verifiably lock down nonroot systemd BS/PAPER/broker units and their file paths; test backup/restore with a complete frozen writer set. Only THEN consider new root-reviewed release and single-owner cutover.
- The protected UID980 Micro→FAST rehearsal is not sustained scheduled S8 acceptance; natural Sonar actionable→Generation Request→Generation→Qualification→READY→PAPER with WAIT remains separately pending.

**FINAL: PUBLIC_MARKET_ONLY_GATEWAY_SOURCE_QA_PASS__KERNEL_SYNTHETIC_AIRGAP_PASS__PRODUCTION_OS_ORDER_HARDBLOCK_NOT_PROVEN__ROLLBACK_NOT_TESTED__S8_NO_GO.**
