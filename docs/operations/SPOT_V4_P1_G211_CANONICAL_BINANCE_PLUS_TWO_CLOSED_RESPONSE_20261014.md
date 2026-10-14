# P1 G2.11 — canonical Binance response limit+2 closed-only selection

Date: 2026-10-14 WIB. Branch: Draft PR #1200. Scope: **source-only**; no root broker, issuer approval or runtime change.

## Source-grounded incompatibility

- Existing production-path canonical `screener_v33/client.py::BinancePublicClient.get_klines` requests `request_limit=min(max(limit + 2,10),1000)` with `symbol`, `interval`, `limit`, `endTime=market_data_as_of_ms`. It then calls the existing `klines_to_frame`, filters to `close_time <= as_of` and selects `tail(limit)`.
- G2.11 strict `validate_closed_kline_frames` had intentionally required EXACT 160/180/180 complete raw rows for `1h/4h/1d`. Passing the original real response unmodified would therefore incorrectly fail when it has a current *forming* candle and/or the two additional requested rows.
- Official Binance Spot REST `GET /api/v3/klines` has 12 fields, open-time candle identity, `timeZone` default UTC/0, `limit` up to 1000 and an inclusive closing millisecond. `startTime` / `endTime` are UTC even if a caller requests a different `timeZone`. **The request origin, actual timezone parameters and HTTPS peer identity still require independent issuer evidence**; raw data shape cannot prove them.
- Official source checked: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- Linux AF_UNIX source: https://man7.org/linux/man-pages/man7/unix.7.html

## Implemented source fix — full response audited, forming candle excluded

Added `select_closed_from_canonical_binance_response` to existing `scripts/ops/spot_v4_s8_p1_g211_closed_binance_kline_integrity_gate_20261014.py`.

- For each canonical HTF, accepts a bounded raw exchange page length `HTF_SPECS[tf].limit .. limit+2`, not a caller-selected unlimited range.
- Checks **every row, including rows later excluded**: exact 12 fields, integer UTC-aligned open/close milliseconds, no duplicate/gap/reordering, valid decimal prices/volume, valid OHLC/trade counts, no future candle open. Rejects malformed older rows even if the canonical `tail(limit)` would otherwise drop them.
- Permits **at most one currently forming candle**, and only as the **last raw row**. It is **excluded** from all selected Stage/Native inputs. This is not a relaxation of the closed-only canonical gate. Requires exactly the most recent fully closed bar at Market Context `as_of`.
- Excludes only extra older *validated* rows, selects last 160/180/180 fully closed rows, and reruns the **unchanged strict** `validate_closed_kline_frames`.
- Records SHA256 for the entire bounded **raw response** separately from SHA256 for the selected closed page, plus counts of raw/older/partial rows. Hashes are content consistency checks, not exchange or systemd issuer signatures.
- Output explicitly remains `market_issuer_authenticated=false`, `root_writer_authorized=false`, `root_signer_authorized=false`, `runtime_acceptance_authorized=false`, `decision_authority=NONE` and `execution_effect=NONE`.

## QA and current evidence

- **Exact source SHA tested:** `02678024373d00df37b700fa1bd3f9edbd10d98a` in disposable research worktree, not active BS runtime.
- New adversarial fixture file: `tests/test_spot_v4_stage_v2_g211_canonical_plus_two_response_20261014.py`. Positive parity test uses the **existing** `klines_to_frame` and `build_native_htf_structure` with both raw +2 and selected closed pages, asserting equal canonical native output hash.
- **35/35 focused tests PASS**, including earlier strict G2.11 raw gate; **1,312/1,312 selected regression PASS** across **65 changed test files**; 11 known NumPy deprecation warnings. Four historic immutable exact-SHA release manifest suites excluded. This is neither full repository/hosted CI nor live market data authentication.
- No VPS service enabled, root file provisioned, G1 review approved or P1 release cutover performed.

## Still REQUIRED for any real acceptance

1. Review and pin the separately trusted market issuer (nonroot source service exact immutable release, fixed HTTPS `data-api.binance.vision` or approved Binance market origin, TLS, source request `symbol`/`interval`/`limit`/`endTime`/`timeZone=0`, bounded responses, protected UDS peer PID/UID/cgroup and actual original received bytes). A supplied parsed array/digest or arbitrary UID environment variable is **not authenticated market provenance**.
2. Independently compare the reviewed source `as_of` and the original closed 1H/4H/1D with canonical G2.8 Native HTF/G2.9 Stage Fact, G2.10 root Stage prior, and the exact +1ms Binance inclusive-close to Stage-exclusive-bar boundary.
3. Production G2.11 root-only sole writer, real single-use approval, durable consume-before-append journal, kernel-verified source and sender process, root HMAC over fsynced native receipt bytes and journal/offset lineage.
4. G1 independent security review, reviewed exact merged-main immutable SHA, root authorized staging, G3 natural BS-only Stage/Pattern/FAST-MEDIUM-SWING read-only acceptance. Do not create READY/PAPER/BE/LIVE authority.

Status: `G211_CANONICAL_PLUS_TWO_RESPONSE_SOURCE_QA_PASS / MARKET_ISSUER_UNAUTHENTICATED / ROOT_BROKER_NOT_DEPLOYED / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.
