# S8 — Non-root client kernel acceptance and recursive rollback preflight (2026-10-11)

**Safety verdict: source test PASS; production network/file/IPC order hard-block NOT ATTESTED; cutover NO-GO.**

## Starting checkpoint — do not repeat old phases

Exact root-owned source/venv application `044de338988050e0f7628f5c7be5e564e1ae98b1` was successfully installed by the operator. Its `source_provenance.txt`, 2740 source hashes, 18 hashed wheels, import origins, `pip check`, and prior **455/455** regressions all passed with the new trusted interpreter. The installed `044de` release contains PR #1069 and PR #1083. It is still `ACTIVATED=NO`, and the existing BS and Signal Dev legacy systemd services/timers are unchanged.

Official Binance market-data-only documentation, updated 2026-08-08, confirms `data-api.binance.vision` serves public market-data GET without an API key: https://developers.binance.com/en/docs/products/spot/faqs/market_data_only . General REST information advises that public-only host for public market requests: https://developers.binance.com/en/docs/products/spot/rest-api . This does not mean application hostname filtering alone is equivalent to kernel-enforced egress or TRADE capability isolation.

## NEW: actual installed candidate Python client in network-isolated kernel process

Source: `scripts/ops/spot_v4_s8_nonroot_uds_kernel_e2e_synthetic_v1.py`.

Performed on VPS as UID994/nonroot from the exact **root-installed `044de` interpreter/source** under `bubblewrap --unshare-net`, with a private `/run` containing two synthetic, local Unix broker sockets. No actual API keys, network services, Telegram token, order endpoint, PAPER ledger or mutable production state were accessed.

The isolated Python process actually instantiated `BinancePublicClient` (not just a mock function), proved `client.session is None`, returned synthetic `BTCUSDT` ticker data through the existing S8 public-only Unix transport, and rejected `/api/v3/order` before IPC. It also invoked the real S8 Telegram Unix client against a separate fake broker with a synthetic message ID. An attempted direct TCP Internet connection to RFC5737 TEST-NET-1 failed at the kernel. Packet handlers allowed exactly two fake requests (one per broker), **zero real exchange or Telegram API calls**. The harness declares `PRODUCTION_SERVICE_ISOLATION=NOT_ATTESTED` and `S8_CUTOVER_AUTHORIZED=NO`. Fake `BINANCE_API_KEY=FAKE_QA_ONLY_CANNOT_TRADE` is a synthetic test string and never provides authentication.

This demonstrates a **possible sandbox topology** for both transports and process descendants only to the extent that they remain in the same kernel namespace. It does not prove that production systemd units enforce that topology, that other child processes cannot escape their execution context, or that production broker servers have safe outbound egress and credential segregation.

## NEW: deep read-only rollback state and ledger inventory

Source: `scripts/ops/spot_v4_s8_recursive_state_ledger_readonly_inventory_v1.py`:
- Requires UID0 to inspect protected owner-controlled state; UID994 returns `BLOCKED_ROOT_REQUIRED`, code 40, without scanning.
- Recursively inventories 12 explicit legacy research/state roots plus protected `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1`. Includes nested Telegram, signals, triggers, event ledgers and dedup/registry filenames, owner UID/GID counts, totals by metadata only, missing root detection and systemd unit fragment SHA256. No file content is read except public unit file bytes to compute their hash; secrets, event payloads and credential contents are never read or printed.
- Refuses a complete-inventory claim on missing roots, symlinks, hardlinks, unrecognized special files, unreadable children, depth/entry caps or unit/drop-in provenance errors. Snapshot and rollback fields remain `false`/`NOT_ATTESTED`, even if metadata inventory were complete.
- No file mutation, timer stop/reload, source change, source installation, snapshot or rollback. Exit **4** is intentional `BLOCKED_NO_S8_PAPER_CUTOVER` and **not** installation failure. Root command is a separate manual step below.

The previous root read-only OS gate covered four unit/timer fragments and **only six shallow roots**. That `errors=[]` never attested nested state coverage or frozen ledger. New inventory explicitly includes `spot_v4_sonar_canonical_generation_bridge_v1` even if absent and provides safer sizing/ownership evidence for a later backup-and-restore test.

## QA

- New rootless kernel end-to-end: `KERNEL_DIRECT_INET_DENIED=PASS`; `CANONICAL_CLIENT_UDS_PUBLIC_GET=PASS`; `CANONICAL_CLIENT_ORDER_DENIED=PASS`; `CANONICAL_TELEGRAM_UDS_NO_TOKEN=PASS`; accepted fake brokers=2; real calls=0.
- New recursive metadata inventory negative/positive controls: **7/7 PASS**; rootless access denied, ledger/dedup recursion, missing root, symlink, hardlink and cap protections.
- Combined 28 scoped suites from frozen exact `044de` source overlaid with **only the two new scripts and new test source**: **462/462 PASS** using installed trusted `044de` venv. These added modules are **not part of immutable release `044de`**; do not copy/overwrite root release. Recheck exact new merge SHA after merge.

## Production service/access matrix — requirements not yet satisfied

| Role | Desired identity and mandatory boundary | Status |
|---|---|---|
| Unified BS | dedicated nonroot `spotv4bs`; no secrets or signed-order capability; `PrivateNetwork=yes`, `IPAddressDeny=any`, `RestrictAddressFamilies=AF_UNIX`, no extra Linux capabilities, restricted state RW + read-only protected Micro projection | NOT BUILT |
| Signal Dev PAPER | dedicated nonroot `spotv4paper`; only approved public-market UDS and independent token-free Telegram UDS; same kernel network block, protected idempotent PAPER ledger with single writer | NOT BUILT |
| Public-only broker | separate `spotv4public` with no exchange credentials; per-path GET allowlist, client UID ACL, restricted outbound origin and transport, no generic CONNECT or Binance signed-order capability | NOT BUILT |
| Telegram broker | separate `spotv4telegram` with only Telegram token under protected credential path; exact chat/thread allowlist, outbound idempotent send/edit receipt and no Binance key | NOT BUILT |
| Protected Micro | existing `spotv4micro` UID980 and root-owned protected state; candidate gets only narrowly projected, authenticated read-only snapshots; preserve prior owner/scheduler | HANDOFF NOT ATTESTED |

Read-only VPS observations: dedicated S8 candidate users and both `/run/bottrade-spot-{public-market,telegram}` socket directories absent. Both existing active service units have `User=root`, `PrivateNetwork=no`, direct network capable paths, env files and loaded credentials. Their service working directory and mutable research roots live under `/home`; simple `ProtectHome=yes` on a candidate would also block state access. **Do not weaken sandbox controls or broaden UID980 protected state ACL to make the service start.** Map approved state through an independently vetted projection/bind or separate privilege-limited state broker first.

Public-only server prototype currently supports exactly one configured Unix peer UID; final integration must support both appropriate consumers safely, e.g. independently authorized per-service sockets, without broadening peer rights. Telegram server with canonical route allowlist and durable idempotent delivery has **not** been implemented. Child scripts with `urllib.request` and other external intelligence need a complete transitive egress classification before service activation.

## Root-only READ-ONLY operator inventory packet (separate from cutover)

Source staged at `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_rollback_deep_inventory_root_readonly_v1.py`.

Exact SHA256 (verified Git source vs VPS stage): `27b218c2030dcf8cb7c18c7c00ae358c47e7097d90286717ce55817eb8725b69`.

Check hash and execute only from a copied private root path using the already-validated `044de` interpreter; `env -i`, `-B`, no secret environment propagation. Exit code **4** is the expected fail-closed gate, not proof of snapshot or restore. This report may list sensitive *filenames* (not contents); store receipts privately, not in a public Git issue or PR. **Never use its output to claim `rollback_restoration_tested=true`**.

## Next mandatory safety gates

1. Root metadata inventory receipt and writer ownership reconciliation, including the protected Micro state, Telegram nested dedup/outbox, append-only PAPER events, generation request root and extra systemd timers/producers.
2. Explicit systemd sandbox service definitions and nonroot identities; no direct BS/PAPER network, no credential files/FDs, trusted Unix socket peer policies, and state path projection rather than opening legacy `/home` indiscriminately.
3. Dedicated broker integration and negative testing from actual bounded systemd process trees; assure Binance public-only broker has no credential/file/Unix route to TRADE and Telegram broker has independent token/outbox/idempotency.
4. A real coordinated freeze, transactional backup, ledger+dedup exact parity validation and fail-safe rollback rehearsal in a separate namespace before any production writer switch.
5. Only when all above PASS, controlled S8 PAPER-only single-owner cutover and natural Sonar ACTIONABLE→Generation Request→Generation→Qualification→READY→PAPER evidence plus correct WAIT retention.

**FINAL: `S8_NONROOT_KERNEL_E2E_QA_PASS__ROLLBACK_RECURSIVE_INVENTORY_READY__PRODUCTION_ISOLATION_NOT_PROVEN__NO_CUTOVER`.**

## Postmerge 2026-10-11 07:03 UTC verification

- PR [#1087](https://github.com/Shingiwoo/bottrade-spot/pull/1087) merged at SHA 9389573a94385df4d8d4f2f76e5ead07291b16bc.
- Exact Git tree 1aacdb12aedb6c68d2efbaefc0b242958ceb8ea3; unprefixed archive SHA256 ebec12e207123c2eaba3fd9837604acc0c25ac7a6ff66d57fe8809b86b9e7e73; 2746 tracked blobs.
- Re-extracted exact merged Git archive and ran scoped 462/462 tests with the installed trusted 044de root interpreter. Actual installed Binance and Telegram Unix clients both passed separate synthetic Unix broker kernel tests, with direct Internet denied.
- Recursive inventory operator-stage source bytes match exact merged Git, SHA256 27b218c2030dcf8cb7c18c7c00ae358c47e7097d90286717ce55817eb8725b69.
- Both legacy timers remained active; both service ExecStart paths remain legacy; installed trusted 044de source has ACTIVATED=NO. No PAPER or LIVE cutover.
- This documentation-only postmerge record does not modify the immutable installed application source, BE, or production state.

NEXT: Run the checksum-pinned root read-only recursive inventory to enumerate metadata ownership, nested ledgers, dedup and protected state. This is NOT an atomic snapshot and does not authorize cutover.
