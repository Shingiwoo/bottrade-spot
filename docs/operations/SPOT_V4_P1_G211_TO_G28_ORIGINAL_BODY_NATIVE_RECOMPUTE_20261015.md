# P1 G2.11 → G2.8: Native HTF independently recomputed from original HTTP bodies

Date: 2026-10-15 (WIB). **Draft PR #1200; source-only verification, NOT root origin, Stage acceptance or cutover.**

## Scope

Added `rebuild_native_from_original_body_content_only` to the **existing** `scripts/ops/spot_v4_p1_observation_market_issuer_body_frames_v1_20261014.py`. This reuses the already tested G2.11 frame protocol and Binance credentialless GET; no new AF_UNIX transport, owner snapshot reader, detector, service, marker or synthetic Stage ledger was created. Intended for future reviewed UID0 root verifier *only after* authenticated market issuer transport.

### Causal computation

1. Reverify exactly three original decoded Binance public Klines HTTP response bodies, canonical GET request parameters, symbol, challenge, SHA256/length, 12-field/limit+2 raw row shape, full closed-bar sequence, complete 1H/4H/1D timeframe set. Reject response body corruption even if only the sender's claimed hash is changed. Incoming sender cannot supply Native HTF object/digest as authority.
2. Decode the actual body bytes and invoke **existing** `select_closed_from_canonical_binance_response` to discard older excess and unfinished trailing candle.
3. Pass those decoded raw candles through the canonical `screener_v33.client.klines_to_frame` and **existing** `build_native_htf_structure` market client, locked to requested symbol, timeframe, exact spec limit and as-of. Validate full PASS/complete/causal status, 1H/4H/1D Native cutoff, no READY/BE/live mutations.
4. Enforce G2.11 exact 1H boundary `native_last_inclusive_close_ms + 1 = exclusive_stage_hour_boundary_ms`, then calculate native SHA256 from the recomputed canonical native result, not sender claims.
5. Return `ORIGINAL_BODY_G211_G28_RECOMPUTED_CONTENT_ONLY`, native object/hash and boundary for future G2.9 processing; **issuer_os_identity_authenticated=false, immutable_release_authenticated=false, g27b_owner_authenticated=false, root_native_prior_authenticated=false, stage_fact_authenticated=false, root_receipt_committed=false, runtime_acceptance_authorized=false**. These flags are intentionally not editable.

The function is pure/source-only and does not check euid0 or assume a trusted caller. It is not the privileged root service; its acceptance output is content-only even when running in an authorized root process later. Parent service must independently authenticate issuer source and its exact release, root-issued bounded nonce, actual owner UID/state and protected prior. Do NOT infer Binance HTTPS authenticity merely from a matching body SHA.

## Actual verification

Exact tested code SHA `5def15865d7afe04713a09326941951cfef41ca0`:
- Focused issuer-body/UDS/Native tests: **43/43 PASS**.
- **1,438/1,438 selected regression PASS**, 71 changed test files, 11 existing NumPy deprecation warnings. Four historical immutable exact-SHA manifest suites excluded, not full CI.
- Actual NONROOT Binance public HTTPS one-shot `BTCUSDT` as-of **2026-10-14T21:47:00Z (2026-10-15 04:47 WIB)**. GET 1H original decoded 28884 bytes; 4H 33081 bytes; 1D 33772 bytes. Rebuilt Native HTF `complete=True`, SHA256 `e760b193ac7c3e670385a4560b693cf735f08b4c7aca138391a2ab799b34aa85`.
- Closed bar cutoffs: 1H `2026-10-14T20:59:59.999000Z`, 4H `2026-10-14T19:59:59.999000Z`, 1D `2026-10-13T23:59:59.999000Z`. Native 1H inclusive cutoff and Stage exclusive 1H boundary were validated with existing G2.11 check.
- Actual NONROOT result `ROOT_PRIOR_VERIFIED=False` and `ROOT_RECEIPT_COMMITTED=False`. No standalone root receipt was issued.

## G2.9/G2.10 and G1 blockers: NO synthetic bypass

The canonical Stage Fact builder requires actual G2.7B matched owner evidence and **verified prior Stage V2 from root-only native ledger**, not a caller/fixture-provided prior. The unprovisioned UID0 Stage store and `spotv4observe` account/state prevent real G2.9/G2.10 verification today. The existing `recompute_stage_fact_test_only` is synthetic and cannot be used as a production root approval.

Independent G1 must still approve exact immutable issuer/interpreter/dependency closure, root-issued challenge/expiration, kernel SO_PEERCRED + SCM_CREDENTIALS + SO_PEERPIDFD held through actual fsynced commit, independent owner UID/state, G2.9 actual Stage derivation, G2.10 chain/ledger read under root sole-writer lock, durable consumed-before-append, readback and root private HMAC. Do not create accounts, approval markers, ledger, service, stale-to-fresh copies or fake priors just to make acceptance green.

Source references: Binance official Spot market Klines `GET /api/v3/klines` https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux Unix domain socket peer credentials https://man7.org/linux/man-pages/man7/unix.7.html.

**STATE: G211_G28_ORIGINAL_BODY_CONTENT_QA_PASS / TRUE_ROOT_ISSUER_AUTH_MISSING / G29_STAGE_FACT_PENDING_REAL_ROOT_PRIOR / G210_PRIOR_STORE_ABSENT / ROOT_RECEIPT_UNCOMMITTED / G1_INDEPENDENT_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.**
