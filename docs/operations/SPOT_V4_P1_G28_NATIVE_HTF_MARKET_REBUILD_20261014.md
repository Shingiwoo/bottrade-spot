# P1 Stage V2 G2.8 — independent native HTF 1H/4H/1D calculation trial

Date 2026-10-14 WIB. PR #1200, parent HEAD 3f63080d3d88f0366157670cc395514dc03f9676, unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. No root or trading runtime changes.

## Implemented path
- In G2.7 descriptor-verified UID979 latest.json Market Context, read market_data_as_of from the hash-matched protected row, require timezone-aware timestamp, <= approved checked_at and no older than 900 seconds. Sender-provided market_data_as_of cannot override this.
- G2.8 uses the EXISTING native_htf_structure_v1.build_native_htf_structure(client,symbol,as_of), not a new indicator/detector. The reconstruction fetches native 1H/4H/1D candles from a separately passed market client fixture with the protected Market Context as_of; demands all three frames causal/complete/PASS, exact 1H source_close_time, no future bars or non-NONE authority, and full native_htf packet SHA256 parity with the existing Stage owner digest.
- Negative controls: wrong native digest, mismatched closed 1H cutoff, 4H future bar, inconsistent as_of/evaluated_at, naive timestamp, missing independent client and default production path denied.
- A real integration test creates separate UID-current simulated canonical files for the FOUR existing BS owners, independently reads their Market Context market_data_as_of and rebuilds all three frames using the same production Native HTF builder against a separate fake market client. This is source QA, NOT a real Binance market data fetch.

## Critical trust boundary
The synthetic separate client supplied for source QA DOES NOT attest the true market provider or SOCK_SEQPACKET peer origin. Source code does not enable the inactive market broker or use direct HTTP, and the test requires explicit synthetic_test_source=True plus unprivileged UID. The result always says market_issuer_authenticated=false, independent_stage_fact_authenticated=false, root_writer_authorized=false, root_signer_authorized=false, runtime_acceptance_authorized=false. Production independent UDS sender and original candle source remain missing and stop-ship.
Binance Spot official GET /api/v3/klines contract has symbol/interval/endTime and closeTime in millisecond fields; no endpoint or weight changes were made. References: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html .

## Remaining
Independent root-verified UID0 market data producer/source release over preapproved UDS, true raw closed 1H candle signature/provenance, recompute Stage Fact against protected prior V2 event/Generation, root sole writer/key/issuer and independent G1 review before any protected natural acceptance. No READY/PAPER/BE/LIVE/Telegram/orders or BE changes.
STATUS: G28_NATIVE_THREE_TF_RECOMPUTE_SANDBOX_PASS / MARKET_ISSUER_PENDING / STAGE_FACT_RECOMPUTE_PENDING / ROOT_BROKER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Exact source SHA QA checkpoint — 2026-10-14 WIB

- Tested SHA 5449733bf3424215eb6d7b179a6d56620b647daa: 10/10 focused G2.8 native builder tests PASS, G2.7 source read tests 14/14 PASS. Selected Stage/P1/S8/SMC/Pattern/Lane **1631/1631 PASS** across 87 files (11 warnings, 6 subtests) in 35.91s. Four historic exact-SHA immutable manifest tests omitted unchanged; not full-repo CI or protected market issuer validation.
- Documentation Sync PASS and Canonical Governance PASS vs unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- Independent data provider identity **NOT** proven. No actual protected UID979 native owner market packet fetched, public-market service still disabled, and Stage Fact remains unverified. The positive is a real computational call to existing 3-frame Native HTF builder using fixture data, NOT signed root provenance.
