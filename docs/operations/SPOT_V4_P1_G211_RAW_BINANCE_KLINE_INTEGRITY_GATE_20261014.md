# Spot V4 P1 G2.11 — strict Binance closed kline source integrity gate

**Date:** 2026-10-14 (WIB). **Branch:** Draft PR #1200. **Status:** Source QA, **NO production market-issuer attestation**, `P1_RUNTIME_HOLD/NO_CUTOVER`.

## Why

Prior G2.7 proves four protected BS owner snapshots; G2.8 rebuilds Native HTF from a **synthetic test client**; G2.9 reconstructs the existing Stage Fact; G2.10 reads protected Stage ledger. None proves the actual bytes returned by the future **independently authenticated** market UDS issuer.

Binance official Spot REST `GET /api/v3/klines` has 12 fields per row and open-time-identified UTC candles. The documented closeTime is the **inclusive final millisecond** of the interval, not the next interval boundary. A Stage 1H bar at 12:00:00Z refers to the Binance candle whose closeTime is 11:59:59.999Z, not a hypothetical 12:00 closeTime. `timeZone` must remain default UTC or explicitly `0`; endTime interpretation alone does not prove interval timezone.

Official reference verified October 14, 2026:
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- https://man7.org/linux/man-pages/man7/unix.7.html

## Implemented — source-only

- `scripts/ops/spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014.py`
  - validates exact 12-field raw Binance UTC `1h/4h/1d` pages, `HTF_SPECS` bar counts (160/180/180), one openTime per interval, no missing/reordered/duplicate/future/partial bars and the most recent completed candle as of canonical Market Context.
  - validates finite decimal **strings** and OHLC/volume/trade-number constraints before the existing canonical `klines_to_frame` can drop/massage malformed rows. Does not change `screener_v33/client.py` or the canonical Native HTF producer.
  - returns independent SHA-256 of the raw per-timeframe JSON page for **content consistency only**, not cryptographic provenance or authenticated exchange data.
  - `rebuild_from_raw_test_only` uses the **existing** `build_native_htf_structure`, checks caller-pinned Native HTF SHA-256, explicitly denies root fixture invocation and keeps `market_issuer_authenticated=false`, `runtime_acceptance_authorized=false`.
  - `verify_g28_g210_one_hour_boundary_test_only` checks exact inclusive Binance last-close millisecond against G2.8 Native HTF cutoff, and **+1 ms** against G2.10 exclusive 1H Stage bar boundary. A wrong/stale boundary is denied, never auto-adjusted.
- `tests/test_spot_v4_stage_v2_g211_closed_binance_kline_integrity_20261014.py`
  - positive whole-frame raw pages to canonical Native HTF parity and G2.8 recomputation; malformed/reordered/missing/stale/partial/trade/nonfinite/future candle negatives; Native SHA mismatch, forged authority, 1ms timestamp drift negatives.
  - **All test pages are synthetic and do not prove Binance origin.** The positive fixture is not a natural closed 1H observation.

## Exact-SHA QA

- **Tested source SHA: `0f67696fbf5fb20b8b182c87109fc27d0b7e4ce8`**.
- **43/43 focused PASS** (G2.11 raw integrity + existing G2.8 and G2.9).
- **1,297/1,297 selected regression PASS** across **64 changed test files** (four historic exact-SHA immutable release suites excluded); 11 NumPy deprecation warnings. QA ran on an isolated nonproduction VPS Git worktree, with existing read-only installed Python dependencies. Not full CI or natural production runtime.
- Existing prior-session G2.11 reservation-journal/append CAS source QA is still preserved in `docs/operations/SPOT_V4_P1_G211_DURABLE_JOURNAL_SECURITY_CHECKPOINT_20261014.md`; not retested as a production root process.

## Remaining security boundary — mandatory, not waived

1. Actual authenticated **original Binance** closed-candle reader, with separately trusted fixed market-source UDS/service, immutable source executable, kernel peer UID/PID process-generation/cgroup, exact HTTPS destination and UTC endpoint request, bounded network response read-back, no secret/proxy/network fallbacks. A **caller-supplied array or digest is never trusted origin**. Current separate nonroot public-market socket `/run/bottrade-spot-public-market/bs/market.sock` was absent on read-only VPS inspection. Its existing systemd candidate was pinned to older SHA `3b433d6758c152d1a01166e0ae2fd08971e51303`, not this unmerged Draft PR.
2. G1 independent review of cumulative PR and one exact **reviewed merged-main immutable release**. No root dynamic Python imports from UID994 writable research worktrees.
3. Approved root-only single-use issuance and explicit stage/root broker marker (distinct from legacy operator marker), UID979/GID973 trusted kernel sender; UID0 protected reservation journal/Stage V2 sole writer and root private signer/HMAC bound to original market candle digest, signed consumed journal and fsynced native receipt bytes/inode/offsets. T16/T22 are test contracts, **not installed root broker**.
4. Native trusted market source → original closed 1H/4H/1D → exact existing Native HTF → exact Stage Fact → persistent prior ledger → fsynced root receipt, followed by G3 natural BS-only Stage/Pattern/FAST-MEDIUM-SWING read-only acceptance. No automatic READY/PAPER/BE/LIVE/Telegram transition.

**Final result:** `G211_BINANCE_RAW_KLINE_SHAPE_AND_CUTOFF_SOURCE_QA_PASS / MARKET_ISSUER_AUTHENTICATED=FALSE / ROOT_BROKER_UNIMPLEMENTED / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.
