# BOTTRADE Spot P1 Stage V2 G2.9 — recompute existing Stage Fact only

Date 2026-10-14 WIB. Parent PR #1200 at G2.8 HEAD ddef26b67b4108a6e0addf40a04ca5b3cdf65c68. Original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_CUTOVER.

## Verified implementation scope
- Added scripts/ops/spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014.py. This invokes the **existing** screener_v33.spot_v4.unified_opportunity_v1.derive_movement_stage_facts_v1 and the existing canonical Stage digest function, with named inputs for hash-matched Opportunity/Market Context/Generation rows, native_htf, previous Stage state and evaluated_at. It does NOT introduce a new detector, strategy, source fixture promotion or trading signal.
- Checks exact opportunity/Market Context/Generation identity, native HTF packet canonical hash, native causal flags and time, Stage Fact status PASS_CAUSAL_STAGE_FACT_WATCH_ONLY with exactly one fact, no READY/PAPER/BE/LIVE/Telegram authority, full recomputed Stage Fact SHA256 parity.
- Negative controls: wrong source/native hash, wrong Market Context, wrong Generation ownership, changed generation Market Context ID, invalid prior-stage type, changed prior Stage/replay, native READY mutation, no genuine new closed-1H event, and future/as-of drift.
- This is an isolated test-only function: requires synthetic_source_fixture=True and refuses root execution. Inputs here are deliberately simulated, not verified private UID979 files or actual root-native prior ledger. Every result explicitly sets market_issuer_authenticated=false, protected_owner_provenance_authenticated=false, prior_native_ledger_attested=false, root_signer_authorized=false, runtime_acceptance_authorized=false.

## Production trust requirements
1. Obtain the opportunity, market context and generation rows from the actual G2.7 protected UID979 file descriptors (no sender-provided row), with authenticated root-only exact SHA/run context.
2. Obtain the native HTF by *independent reviewed market UDS* plus G2.8 re-derivation using existing 1H/4H/1D builder and protected Market Context as_of. Separate TEST market client never confers issuer identity.
3. Obtain verified prior Stage state from an approved append-only native V2 ledger under the sole root writer lock, not from socket JSON; rebuild Stage Fact under same causal run, and only then validate digest against candidate.
4. Only an independently reviewed immutable root service may durably consume the reservation, append/fsync native ledger, readback and root-private sign T22. G1 independent review and natural closed 1H Stage/Pattern/FAST/MEDIUM/SWING acceptance remain pending.

Official references checked 2026-10-14: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux AF_UNIX https://man7.org/linux/man-pages/man7/unix.7.html . No direct Binance request, service start or BE/READY/PAPER/LIVE/Telegram/order path change.

STATUS: G29_EXISTING_STAGE_FACT_RECALC_TEST_ONLY / INDEPENDENT_MARKET_ISSUER_PENDING / PREVIOUS_NATIVE_LEDGER_ROOT_PENDING / ROOT_SIGNER_PENDING / G1_REVIEW_PENDING / NO_CUTOVER.

## Exact source SHA QA evidence — 2026-10-14 WIB

- Tested source bfb4d5938395f754a9c8b9ae90a75e0dbdac9ab1: G2.9 focused 12/12 PASS; selected Stage/P1/S8/SMC/Pattern/Lane 1643/1643 PASS across 88 files (11 warnings and 6 subtests) in 34.10 seconds. Four historic immutable exact-SHA manifest suites excluded unchanged; not a full repository CI or privileged root runtime test.
- Documentation Sync PASS and Canonical Governance PASS vs unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- The G2.9 positive Stage Fact fixture is an existing L3.2 causal test fixture, NOT the same independently attested native source as the G2.8 1H/4H/1D fixture. This is separate computational QA, NOT an end-to-end trusted market and Stage Fact chain. Their real source/ledger trust integration is still pending.
- No existing Stage V2 operator approval, root broker marker, privileged HMAC key, service, READY/PAPER/BE/LIVE/Telegram or Binance orders were changed.

## G2.9 source QA hardening — 2026-10-14 WIB

- Additional review found overly permissive behavior: a G2.9 source fixture could recompute a fresh first Stage Fact with verified_prior_stage=None. Stage V2 is an EPISODE TRANSITION, not the initial seed creator. G2.9 now demands an exact previous Stage model, opportunity, symbol, Market Context and valid previous closed-1H source.
- Positive now uses the existing L3.2 PRE_GAINER to FIRST_RECLAIM_ACCEPTED example with verified previous Stage. Same-bar replay, absent/mismatched prior, falsified Generation and unauthorized effects are rejected. This does NOT independently attest that prior Stage actually came from root-native ledger; production remains HOLD.

## Final exact-source regression after previous-Stage guard — 2026-10-14 WIB

- Tested commit SHA 7d484f51cde33e5b014a859bc56b9715726a59f8: 13/13 focused G2.9 causal Stage Fact checks PASS, combined selected Stage/P1/S8/SMC/Pattern/Lane 1644/1644 PASS across 88 files in 32.68s (11 warnings, 6 subtests). Four unchanged immutable exact-SHA historic manifest suites excluded; no full repository GitHub CI or protected runtime claim.
- Documentation Sync PASS and Canonical Governance PASS versus original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- Root source and signing remain STOP-SHIP: fixture prior Stage is only structurally verified here and not attested against root native V2 ledger; market source independent UDS still inactive. No private key or root service activation, no trading state change.
