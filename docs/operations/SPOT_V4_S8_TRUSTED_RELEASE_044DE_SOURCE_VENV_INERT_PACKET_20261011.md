# S8 trusted source/venv inert release packet — 2026-10-11

**Current decision: SOURCE QA PASS; root release NOT INSTALLED; PAPER CUTOVER NO-GO.**

## Git provenance

- Exact application source merge PR #1084: `044de338988050e0f7628f5c7be5e564e1ae98b1`.
- Git tree: `6d8f3e2ca959d6b91ec5c3c3d485bea467981521`.
- `git archive --format=tar --prefix=app/ <SHA>` SHA256: `39fc433d573a6f2af16f22e7fdbcbe3010e1fba4f36830032fed0360f11d16ad`.
- Tracked blobs: **2740**.
- Verified Git merge ancestors: PR #1069 `9e7b668f5a3be2a51bd11954cfa7bf8db011fc52` and PR #1083 `70b6b8cab5f256fc15dfe2974e217781416c2062`.
- Source is verified exact merged SHA, not mutable QA branch code. Previous root-owned candidate db63782bb5658ef19440df016475489493fd12c3 remains immutable and MUST NOT receive new source patches.

## Exact root operator packet, source and dependency installation ONLY

Two SHA-pinned scripts are staged on VPS under `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011`. These were generated from the **reviewed Git-first source-only and wheel-hashed G2 installer scripts** by replacing only the exact previous source SHA/tree/archive/count and rebuilding the locked embedded wheel-list hash. They have been syntax checked with `bash -n` and rejected unprivileged UID994 execution without mutation.

1. **Source-only:** `s8_root_source_only_044de338_operator.sh`. SHA256 `0ec3d54b38d3542b20bfe6245987bab716dca84d8510cd780568ec7714426015`. It clones authenticated GitHub remote under temporary root staging, checks exact source SHA/tree, archive bytes, 2740 mode-safe files and source manifest, then atomically publishes `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1/app`. **Does not modify systemd**.
2. **Source-matched wheel-hashed venv:** `s8_root_venv_only_044de338_operator.sh`. SHA256 `5c950ee25479e3cfd7fb0a291941ca939f8e004078418b6defc24bdf4879f1dd`. Embedded wheel lock SHA256 `e8380b2883eb7204128265472cf27ce6f78d8a952bbdb7dfdad634e7c001f25f`, 18 wheel dependency/version hashes, isolated CPython 3.14 venv; verifies no legacy-source imports, no active site startup hooks, package versions, app module provenance, root-owned read-only source. `requirements.txt` SHA256 equal between old trusted root release and this source: `5e9153df5c7b24f119fabf4f88210a98c517c4cdfb4bfcba533190a20ab9f23e`. **Does not modify systemd**.

**Both packets were NOT run as root yet** (only checked root gate rejection, bash syntax and staged file checksums). Running them requires root operator on VPS, hash-verifying and copying to a private root temp directory first. No CLI flag in these scripts authorizes service cutover.

Read-only after installation: verify source_provenance SHA/TREE/ARCHIVE and app_files.sha256; verify venv s8_venv_provenance SOURCE_SHA and wheel lock hash, `pip check`, interpreter path/module origins, both existing legacy service/timer states, and ensure no S8 opt-in variables were added to existing units.

Source-only rollback: installer supports `S8_SOURCE_ACTION=rollback`, **but only after matching venv is absent**, unit ExecStart references absent, no processes in staged root, and exact app_file_sha parity. Venv-only rollback supports `S8_VENV_ACTION=rollback`, checking no service references/running venv process before quarantine. They do not restore production state or ledgers because neither stage action writes to those.

## Proven source tests and remaining blocks

After merging PR #1084, extracted `git archive` of exact SHA into isolated QA. **455/455 regression PASS** including candidate BinancePublicClient Unix-only/no-fallback, Telegram token-free Unix routing, kernel SO_PEERCRED behavior, 9 synthetic unit/timer/nested state/ledger/Telegram-dedup rollback tests, strict previously frozen S7 and G3 suites. Bwrap network namespace smoke `DIRECT_INET_KERNEL_AIRGAP=PASS`, synthetic public-data GET/pass, signed-order POST/reject, zero real Binance API calls.

The synthetic rollback fixture **is not** a real production backup/restore; the previous root inventory is non-atomic and incomplete. Separate Telegram broker, all externally accessing child scripts, effective OS network isolation and deterministic publisher ownership/permissions still fail production acceptance. Without all these gates, **do not change current systemd services or activate PAPER**. Persist S8 detection→Generation→READY→PAPER and WAIT evidence only from future genuine natural events after a separately approved controlled cutover.

## Status

**DONE:** source integration, Git merge & exact SHA retest, inert root source+venv operator packages QA.
**PENDING:** root-only inert release install; complete transitive egress migration (including urllib/external sources), Telegram broker service and idempotency, nonroot credentialless systemd isolation, frozen production state/ledger/dedup backup+rollback rehearsal, controlled PAPER cutover, and natural forward actionable lineage.

**FINAL: S8_SOURCE_044DE_QA_455_PASS; ROOT_INSTALL_OPERATOR_PENDING; LIVE_ORDER_HARDBLOCK_NO_GO; PAPER_CUTOVER_NO.**
