# S8 Sesi 2026-10-11 — Candidate transport integration, synthetic rollback and release gate

**Decision: SOURCE-ONLY PASS / CANDIDATE PAPER CUTOVER NO-GO.** This session continues after PR #1083 without reopening G1/G2/S7/G3. Legacy service and timers remain running. No order requests or BE/LIVE changes.

## Verified Git ancestry and release provenance

Before modifications, `origin/main` at `1be63a0a7d0577f4b5a679027de7d7f89ad3a8f7` includes:
- PR #1069, merge `9e7b668f5a3be2a51bd11954cfa7bf8db011fc52` — `git merge-base --is-ancestor` PASS.
- PR #1083, merge `70b6b8cab5f256fc15dfe2974e217781416c2062` — `git merge-base --is-ancestor` PASS.

Installed root trusted source still `db63782bb5658ef19440df016475489493fd12c3` (inactive candidate). Services still use mutable *legacy* `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`. A new merged SHA is mandatory for the updated transport; **no file is copied into the immutable db637 root release**.

Binance documentation: `https://developers.binance.com/en/docs/products/spot/faqs/market_data_only` lists `https://data-api.binance.vision` and public GET endpoints; Spot REST `https://developers.binance.com/en/docs/products/spot/rest-api` distinguishes NONE from TRADE / SIGNED. Both references verified in this session. Public-only URL restrictions are useful but NOT a substitute for OS egress isolation or absence of signed-order credentials.

## Source implementation — explicit candidate opt-in ONLY

1. `screener_v33/client.py` (existing production API interface): when `SPOT_V4_S8_TRUSTED_CODE_ROOT` is explicitly set, `BinancePublicClient._get_json()` requires the public-market Unix client. Failure to find/trust a broker **raises**, never falls back to HTTPS. Its candidate constructor does not allocate a `requests.Session` and `_session_for_thread()` rejects direct HTTP. Without opt-in, legacy path behavior remains unchanged.
2. `screener_v33/spot_v4/s8_public_market_uds_client_v1.py`: client validates exact public GET and parameters *before* socket access; socket must be under `/run/bottrade-spot-public-market`, be a real Unix socket with restricted world access, have a dedicated configured nonroot broker UID that matches Linux `SO_PEERCRED`, and return exactly one bounded JSON `{"ok": true, "data": ...}` frame. Missing socket/UID, wrong peer, unknown paths or malformed response fail closed. No direct network call.
3. `screener_v33/spot_v4/s8_telegram_uds_client_v1.py`: separate Unix notifier interface under `/run/bottrade-spot-telegram`, with independent trusted broker UID, `SO_PEERCRED` and strict send/edit message operations. No HTTPS, token or exchange API credentials can be passed as packet fields; broker ack must include positive message ID.
4. `scripts/spot_v4_canonical_signal_dev_paper_v1.py`: two Telegram send/edit call sites now dispatch through a candidate-only Unix adapter. In S8 opt-in, `_telegram_token()` is **not called**; any missing notifier broker errors fail closed. In legacy mode, existing HTTP Telegram path is unchanged, including current message state/dedup flow.

**Importantly:** These are candidate **client** integrations. A production Telegram *server* with dedicated token, chat/thread permission policy, idempotency/outbox and actual Telegram delivery is NOT installed. The public-data Unix server from PR #1083 is a prototype only. No production unit, socket, rate limits, process owner, or OS namespace is attested.

## Tests and rollback

- UDS data source request/response integrity, no HTTP fallback, wrong peer UID, missing socket and forbidden signed-order endpoints; candidate constructor has no live HTTP session.
- Candidate Telegram Unix send/edit client with fake ack; test rejection of credential fields, wrong UID, unknown operation and direct HTTPS bypass; legacy Telegram presentation unaffected.
- New **synthetic-only** transactional rollback fixture `scripts/ops/spot_v4_s8_transactional_rollback_synthetic_v1.py` and tests: fake unit files, fake timer files, nested READY state, synthetic PAPER event ledger and Telegram dedup watermarks. Verify a consistent isolated snapshot and exact byte restoration after fake cutover; block if writer running, frozen ledger tampered, external Telegram effects declared, missing epoch or symlink. The fixture requires an explicit marked `/tmp/spot_s8_rollback_qa_*` root and rejects `/etc`, `/opt`, `/home` production roots. This is **NOT** a live service/state/ledger restore rehearsal; production consistent snapshot remains NOT ATTESTED.
- Combined 27-suite broad candidate regression **455/455 PASS**, plus kernel `bwrap` smoke: direct INET unreachable, fake market Unix GET allowed, fake signed order denied, zero real Binance requests. Executed on a private isolated source overlay of exact upstream `70b6b8...` + current branch patches; merged-source parity must be rechecked after merge.

## Critical production safety blockers

1. **Transitive network call coverage:** direct children include 26 Unified BS and 10 Signal Dev script references (35 unique); several children use `BinancePublicClient` and are covered by the shared client integration, but at least `spot_v4_major_mover_context_v1.py` uses `urllib.request` for external sources. Nested modules, broader external intelligence, public WebSocket and data sources remain to map. A systemd network airgap would block any of these unless separately brokered. The source modifications are not a complete transitive signed-order block.
2. **Credential/file/principal separation:** active legacy units run as root, have `PrivateNetwork=no`, environment files, broader filesystem access. Candidate nonroot/namespace unit controls and root-protected state ACL for UID980 must be designed and independently tested.
3. **Telegram broker:** candidate token-free Unix client is ready in source, but there is no reviewed credential-owning notifier service, allowlisted chat targets or durable outbound idempotency receipt. Do not cut over while this is missing.
4. **Live rollback:** root operator preflight enumerated 4 unit/timer fragments and 6 state roots with no read error, but **NO complete immutable backup**, no all-producer drain and no real restore. The previous inventory omitted Signal Dev nested `telegram`, `signals`, `events`, `triggers`, `trigger_evaluation`, `deployments` and Generation Request root `spot_v4_sonar_canonical_generation_bridge_v1`. Real rewind risks duplicated Telegram or PAPER events. Synthetic test does not waive this.
5. **New source release:** after Git merge, only install from exactly pinned new SHA/tree/archive with a trusted Python interpreter and source hash manifest. Prior immutable db637 venv is a **QA interpreter only**; cannot be silently reused as authenticated exact-new-release provenance.
6. **Natural lifecycle acceptance:** protected scheduled single-owner Micro→FAST, actionable Sonar→Generation Request→Generation→Qualification→READY→PAPER with WAIT conservation remain not attested. Historical CHIP remains forensic.

## Gate outcome

**Source changes DONE; targeted/synthetic tests PASS; production service isolation, full transitive network coverage, live rollback, trusted new source/venv root install, controlled PAPER-only cutover, and natural acceptance PENDING.** Never classify the synthetic kernel or rollback test as deployed LIVE-order capability proof.

**Decision: NO S8 OPT-IN, NO SYSTEMD RESTART, NO BE/LIVE, NO ORDER.**
