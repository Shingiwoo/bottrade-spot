# P1.1 T5 — New Stage V2 immutable source staging manifest

**Date:** 2026-10-14 WIB. **MODE:** RESEARCH SOURCE ONLY / NOT EXECUTED / NO CUTOVER.

## Release lineage (verified 2026-10-14)
- Current Git `main` `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`; upstream #1153 `2748d767650b23ac066686e9d56daba4580c8bf1`, standalone V2 #1183 `1e6323eb48b57711967f5dfa0cbf3c462de96f0e`.
- Existing-owner #1184 `b7232c6c508ae55e51405fde3916734958539af4`, inert V2 #1185 `435662fac7c4d96b8dbd7164d162ea784eb1d6d8`, natural once #1186 `65ab3c612e242d1d4cd5d90cdae817cd8ce80b4d`, T3 #1187 `f54482e46ae0163f5a5da98cf21a2444f41e3dfb`, and T4 #1188 `a50eda6ba7a71825a50b483cb0711ab565e2b8bd`.
- No reviewed PR has independent APPROVED status, none merged. This T5 source branch is stacked upon #1188. T4 cumulative candidate = **66 changed paths / 2951 Git blobs**; this new operator+test+runbook add three paths => expected **69 changed paths / 2954 Git blobs** vs exact baseline main. Counts must be independently revalidated at committed HEAD; never assume they describe a future merged tree.

## Source fixes

- New, separate inert operator `scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py` requires exact 69-file changed-path equality, exact full 2954-Git-blob tree, matching 10 source/test Git blob IDs from T4, 10 unchanged S8 security/credential/UDS/Phase78 old release pins, and 5 unchanged Social Radar main pins. It rejects arbitrary additions or deletions, wrong source modes/owner, symlinks and untrusted venv.
- **T3 source review discovered a latent fatal preflight bug** in the frozen T3 operator: its `mandatory` collection includes literal template placeholders `'+app+'`, `'+test+'`, `'+doc+'`, `'+new_op+'`. They do not correspond to Git changed paths, so a real staging preflight cannot pass. The T3 tests had checked changed-file count and security pins but not whether mandatory paths were real Git entries. **Do not repair the old T3 operator in place.**
- T5 replaces those placeholders with an explicit named `REQUIRED_CHANGED` constant for actual Git paths, verified by negative and positive tests for subset of the 69-path manifest and exact Git `blob` identity. The absence of placeholder values is separately asserted.
- Explicitly deny main/prior review SHA values as candidate `--source-sha`. Require a NEW **independently APPROVED exact merged-main** source SHA matching clean local HEAD, `origin/main`, and GitHub remote main, operator root ownership/private SHA256, no PAPER cutover marker, exact five S8 disabled candidate services, three original active/enabled timers, frozen effective BS/PAPER/market-broker pointers and old root-owned release/venv checks. Only archive/copy and `--help` smoke a new inert candidate into a new release path; NEVER execute a Stage V2 natural one-shot, start a broker, update units/pointers or create a root approval marker.
- Historical consumed Phase78 operators and prior 45-path P1, 57-path V2, 64-path T3 source stagers remain unchanged and invalid for T4/T5 source; separate reviewed immutable staging policy remains mandatory.

## Source QA & next gate
- Nonroot isolated QA: `tests/ops/test_spot_v4_s8_p1_v2_t5_immutable_manifest_20261014.py` verifies real required paths, complete changed-file/tree equality, pinned T4 source blobs, S8 pins, Social Radar, nonroot/draft/source drift denial and no service starts/legacy operator reuse.
- Existing owner V2, native continuity, source/market 1H, S8 UNIX broker/credential protections and synthetic rollback should be rerun; selected suites do NOT prove natural timing.
- Binance Spot REST Market and General endpoint reference was rechecked 2026-10-14 at `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market` and `/general`. **No Binance API, order, exchangeInfo, kline, credential transport or UDS request change in T5.**
- Source tests passing is not root stage approval or natural acceptance. After independent review of upstream stacked PRs, the final merged Git SHA, 69-file/2954-Git scope and operator SHA256 must be reverified and re-pinned if main advanced. Explicitly authorized root inert stage with unique receipt, separately approved broker+marker, real 55s bounded existing-owner UDS child, natural closed-bar 1H Stage, per-coin Pattern and three independent Lanes remain pending.
- KEEP `UNOBSERVED_NO_NEW_V2_STAGE` distinct from natural acceptance (CLI exit 3); do not promote READY/PAPER/Telegram/BE/LIVE/Futures and do not replay consumed Phase78 operators.

**STATUS:** `T5_NEW_IMMUTABLE_SOURCE_CANDIDATE / PR_REVIEW_REQUIRED / ROOT_STAGE_HOLD / P1_RUNTIME_HOLD / NO_CUTOVER`.

## Exact nonroot T5 source QA closure (2026-10-14 WIB)

- **Tested source commit:** `e2b3395898d89370994fba7025d16eebeb0793e7`; baseline main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`; cumulative exact **69 changed paths / 2954 Git blobs**.
- **Actual isolated QA:** `38 passed` focused manifest tests; `588 passed in 6.88s` combined Stage V2, T4 natural receipt guard, S8 UDS/broker/credentials, selected P1 strategy/Stage/Pattern/Lane, and rollback tests. Full repository tests not claimed.
- Mandatory-path regression: T3's original source indeed includes literal `'+app+'` mandatory placeholder; NEW T5 uses `REQUIRED_CHANGED` with 25 actual Git paths, exact `git cat-file -t HEAD:<path> == blob`, subsets manifest, and strict 69/2954 equality. Source review pins cover **10 exact T4 source/test blobs**, **10 historical S8 security blobs**, **5 Social Radar** blobs.
- `DOCUMENTATION_SYNC=PASS`, `CANONICAL_GOVERNANCE=PASS` against unchanged baseline main. The new operator's script SHA256 must be calculated and externally signed off only after final approved merge; do **not** treat a branch SHA as root authorization.
- READ-ONLY VPS at 2026-10-14 01:20 WIB: five S8 candidate services `inactive/disabled`, three original timers `active/enabled`, Stage V2 approval marker absent, legacy immutable app/venv `0e90df...` uid=0/mode=0755. No service or broker start, root manifest staging, marker, trading, PAPER/READY/Telegram/BE/LIVE or Futures mutation.
- **Still blocked:** independent approved reviews on stacked PRs, approved merged main SHA, new inert stage receipt, scoped root-only Stage V2 approval, protected broker/UDS natural timing 55s, real closed 1H Stage transitions, Pattern+three-Lane evidence. `UNOBSERVED` remains distinct from source PASS.

**CLOSURE:** `T5_SOURCE_QA_PASS / G1_REVIEW_REQUIRED / ROOT_STAGE_HOLD / P1_RUNTIME_HOLD / NO_CUTOVER`.
