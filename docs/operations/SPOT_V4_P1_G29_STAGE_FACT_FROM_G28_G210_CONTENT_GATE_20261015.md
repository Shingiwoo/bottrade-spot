# P1 G2.9 — Recompute Stage Fact from Native G2.8 and protected-prior G2.10 result (content-only)

Date: 2026-10-15 WIB. PR #1200 DRAFT, not merged. **NO root acceptance, no deployment, no cutover.**

## Source change and exact boundary

Added `recompute_stage_fact_from_prior_content_only` to the EXISTING `scripts/ops/spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014.py` module, without creating a new detector, snapshot reader, market protocol or service. This is a PURE recomputation helper for a future separately reviewed root broker, not a privileged gate.

- Takes exact opportunity, market context and generation owner **content**, full recomputed Native HTF G2.8 packet and a **G2.10-style read-only prior result**, plus evaluated_at. Verifies identical symbol/opportunity_id/market_context_id and WATCH/no mutation flags across canonical owners, native and prior.
- Requires `PRIOR_STAGE_SOURCE_CHAIN_READ_ONLY`, a nonempty prior record count, strict lowercase hex SHA256 prior receipt and ledger tail IDs, a correct prior Stage model, matching episode/context and no privileged/trading side effects. A RESULT DICT IS NOT ROOT PROVENANCE: these fields are independently verifiable only when returned by the real root-only G2.10 ledger reader in the trusted broker while its exclusive writer lock remains held.
- Requires Native `PASS`, `complete`, causal, no trade authority; 1H/4H/1D frame-to-top-cutoff exact parity; prior source close strictly earlier than **1H exclusive close**; actual Binance 1H Native inclusive close `HH:59:59.999` + 1ms = exclusive `HH+1:00:00.000`, evaluated_at after Native as-of, fresh <=900s and 1H <=7200s. Rejects stale/future/missing/contradictory input, missing/new unproven episode and output without exactly one new causal Stage Fact. No invented Stage seed.
- Uses the already canonical `derive_movement_stage_facts_v1` engine, and computes `stage_fact_sha256` from the actual derived fact (not a sender-asserted expected digest), retaining corresponding G2.8 native hash and claimed prior/tail content identifiers. **Content-only status**: `G29_STAGE_FACT_FROM_G28_AND_G210_CONTENT_ONLY`; all UID0 source/issuer/immutable-release/prior-attestation/pidfd/native-append/HMAC/runtime-acceptance flags FALSE. The helper neither reads a root ledger nor writes/locks one.
- This cannot by itself prove that a root broker generated or authenticated the prior. Actual G2.10 `require_root_prior_stage_readonly` currently releases its SH lock after returning; to perform a safe root append the future sole writer must obtain/hold its exclusive lock throughout prior-check → G2.9 → reservation consume → native fsync → original-byte readback → root HMAC, with a still-live issuer pidfd. **A prior read in one call followed by an unlocked write is not acceptable.**

## QA and real-data timestamp reconciliation

Source QA SHA `35ed15fa82a6bfc81fce3c2d9aeb33ff5c013de8`:
- **24/24 new G2.9 focused tests PASS** (positive content-only event, missing/self-approved root prior, conflicting episode/owner context, trading effect flags, prior temporal causality, G2.8 cutoff parity, malformed ledger receipt hashes, and missing real new Stage event).
- **81/81 combined focused tests PASS** across new G2.9, existing G2.10 prior-reader and original Binance body/Native bridge.
- **1,462/1,462 selected repository regression PASS** on 72 changed test files; 11 existing NumPy deprecation warnings; four historic immutable SHA-manifest suites excluded. This is source QA, not full hosted CI or root runtime acceptance.
- Real *nonroot* Binance BTCUSDT HTTPS data inspected at `2026-10-14T22:03:00Z`, produced actual 1H G2.8 cutoff `2026-10-14T21:59:59.999000Z`; **14/14** Native 1H pattern `source_close_time` values refer to that same UTC instant. Literal text equality can be false (`Z` vs `+00:00`), but canonical engine parses UTC timestamps, so there is NO evidence of a 1H causal mismatch. Synthetic test initially failed because its legacy hourly fixture used a different instant, not merely a different display format; fixture was corrected to a genuine Binance inclusive close.
- No real G2.9 event or actual protected G2.10 root prior was witnessed on production: account `spotv4observe`, state `bs-observation-v1`, UID0 Stage ledger and root approval still ABSENT; old S8 PAPER inactive, Legacy timer active.

## Unresolved independent-review and root integration gates

1. G1 independent reviewer must approve exact immutable source/dependency release, issuer and dedicated observer UID/cgroup, separate kernel-attested public market UDS with ROOT-ISSUED bounded challenge. Current source tested on a research worktree only, with no actual root service.
2. Actual G2.7B owner snapshot evidence must come from new dedicated approved observer UID/state by protected root FD. Current historical UID979 S8 and Legacy research paths CANNOT be reused or copied to fake freshness.
3. Actual G2.10 native prior ledger must be present, private and authenticated under the **same sole-writer exclusive lock** that protects append and consumed reservation. Missing first prior → HOLD; no synthetic genesis/seed.
4. The future root service must recompute G2.11→G2.8→G2.9 in one trusted transaction, bind the ORIGINAL issuer peer PIDFD and released executable source, then consume-before-append with durable fsync, read native bytes back and issue HMAC bound to exact committed content. This source change does NONE of those privileged actions.
5. Natural BS-only acceptance must verify real Stage/Pattern/FAST/MEDIUM/SWING Watch-only outputs, rollback, no READY/PAPER/BE/LIVE/Telegram effects; avoid using PAPER marker to start S8.

Official references: Binance Spot Klines docs `GET /api/v3/klines` (https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market), Linux `unix(7)` AF_UNIX peer credentials (https://man7.org/linux/man-pages/man7/unix.7.html).

**STATUS: G29_CONTENT_RECOMPUTE_SOURCE_QA_PASS / G210_PRIOR_ROOT_ABSENT / G1_INDEPENDENT_REVIEW_PENDING / IMMUTABLE_ISSUER_NOT_APPROVED / ROOT_LOCK_HELD_THROUGH_COMMIT_MISSING / ROOT_HMAC_RECEIPT_NOT_COMMITTED / P1_RUNTIME_HOLD / NO_CUTOVER.**
