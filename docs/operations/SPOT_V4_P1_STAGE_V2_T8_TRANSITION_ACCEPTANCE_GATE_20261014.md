# P1.1 T8 — Natural Stage V2 seed versus transition acceptance

**Date:** 2026-10-14 WIB. **Mode:** SOURCE ONLY / no root / no protected-state reads / no live acceptance. Based on T7 PR #1191 (6c3a7075db7e71480b22edcafb7d733b4a639c1a) and main (aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6).

## Verified bug and change
The prior natural one-shot operator returned OBSERVED_V2_STAGE_WATCH_ONLY and exit code 0 on **any** new V2 row, even a first-ever PRE_GAINER seed or an unrelated second coin's PRE_GAINER seed. A seed is a causal Stage root, **not** a cross-cycle Stage transition. A gate treating exit 0 as successful Stage progression would produce a false positive.

T8 recognizes OBSERVED_V2_STAGE_WATCH_ONLY only for a newly appended native row with prior episode receipt link, non-PRE_GAINER target, a concrete non-UNAVAILABLE previous Stage, and native event_kind. The existing V2 owner hash, chained receipt, prior Stage identity and increasing native closed-1H bar proof remain required via _v2_rows(). A seed-only change produces UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION with **exit 3**; unchanged no-new-row is UNOBSERVED_NO_NEW_V2_STAGE also exit 3; actual qualified WATCH transition stays exit 0, and blocked is exit 4. WATCH never equals READY, PAPER or full P1 acceptance.

## QA / boundaries
New tests/test_spot_v4_stage_v2_t8_transition_acceptance_20261014.py asserts first seed, another coin seed, actual-transition-shaped row, missing episode link/previous Stage/native event, no new row and 0/3/4 exit codes. These particular classifier test rows are synthetic; real digest/chain/native bar tests remain in established T4/V2 owner fixture suites. Neither source testing nor synthetic rows proves natural occurrence.

**Residual blocked attribution:** a natural one-shot currently observes receipts appended during its time window, but no V2 row contains its root one-shot run_id. A concurrent independently approved writer might produce a valid transition. Therefore even WATCH observation is not yet proven to be caused by the specific transient process. External independent review must address attribution/serialization, final approved merged-main SHA and single new final source manifest before root staging.

No Stage/Pattern/Lane state schema changes; no V1/V2 owner writer modification; original 55s child bound, root one-shot receipt and UDS security remain. Historical Phase78 and 45/57/64/69-path frozen stagers cannot authorize T8. No operator execution, root or market service action, protected packet read, READY/PAPER/BE/LIVE/Telegram/Futures mutation. T5 69-path stager remains intentionally stale. Expected source delta 75 files / 2960 Git regular blobs versus main, verify after commit.

Binance Spot official public references rechecked on 2026-10-14: https://developers.binance.com/en/docs/products/spot/rest-api and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance API call, endpoint, credentials, request rate or trading code changed.

**HOLD:** G1 independent reviewer required; G2 final merged release manifest pending; protected UDS 55s natural timing and native T1/T2 plus per-coin Pattern + three-Lane evidence unobserved; NO_CUTOVER.

## Initial QA note
- Focused T8 + inherited natural/T4/T7 tests: 50 passed.
- Broad mixed historical-manifest suite: 1405 passed, 11 failed because frozen P1/P1V2/T3/T5 manifest tests intentionally compare their original source path/commit count and blob pins to latest HEAD. These are NOT acceptance for this changed source and were NOT altered, loosened, or marked xfail. Re-run a clean source behavior/S8 regression excluding only the old per-release immutable manifest suites; retain the failed full mixed-suite result as auditable evidence of release hold.

## Verified source QA receipt (2026-10-14 WIB)
- Tested committed source SHA: fda1dc4ea4307e0e38d35f237a83843392590d90; baseline main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; exact 75 changed paths / 2960 regular Git files.
- Focused T8+T7+T4+natural: 50/50 PASS. Integrated Stage/Pattern/Lane, UDS/S8, native structure, SMC, source owner tests: **1293/1293 passed**, 11 warnings, 6 subtests, from 64 files, on exact committed source (19.51s). The four frozen historical immutable manifest test files were EXCLUDED from this clean source-behavior suite; initial mixed suite yielded 1405 PASS / 11 FAIL exclusively from their expected old exact-Git-tree and blob pins. Frozen release tests/operators unchanged; this new source is NOT approved for any old release.
- DOCUMENTATION_SYNC=PASS; CANONICAL_GOVERNANCE=PASS (including BS/BE boundary, LIVE hard-block, research READY ban, zero paid Actions); git diff --check clean.
- Production remains unchanged: no root, S8 candidate activation, market broker start, protected file read, one-shot execution or trading. Exact latest release candidate and independent review still missing. A later documentation-only receipt commit does not modify source code.
