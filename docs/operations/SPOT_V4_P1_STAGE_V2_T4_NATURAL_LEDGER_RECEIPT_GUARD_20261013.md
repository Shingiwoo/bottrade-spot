# P1.1 T4 — Stage V2 Natural One-Shot Ledger and Receipt Guard

**Date:** 2026-10-13 WIB
**Base:** stacked T3 source PR #1187 `f54482e46ae0163f5a5da98cf21a2444f41e3dfb`, upstream P1 #1153, V2 #1183, existing owner #1184, inert preview #1185, natural source #1186.
**Status:** SOURCE-ONLY REVIEW CANDIDATE. No approval / main merge / root staging / market cycle / cutover.

## Targeted evidence review, not inferred correctness

The original T2 natural one-shot operator
`scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py`
was checked against the actual canonical writer and protected V2 ledger. Receipt `model="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2"` is **correct** and matches canonical `PRIOR_MODEL`; it is **not** a naming/model bug. This was confirmed from source before modifying the validator. Earlier source-only operator tests largely mocked `_v2_rows()` and did not include a positive parse/chain case using an actually seeded V2 ledger. That test gap has now been closed without editing canonical ledger format or writer.

### Three source-only guard fixes

1. **Durable result after consumed once-token:** the previous operator called `_v2_rows()` **after** it had exclusively fsynced its `<run-id>.started.json`, but **before** the try/except that produces `<run-id>.result.json`. If parsing/permission/chain validation raised, it could consume the token with no terminal receipt. T4 moves all initial ledger parsing into the original guarded block. A malformed ledger yields `BLOCKED_NATURAL_ONCE_EXCEPTION` and a root-private 0600, O_EXCL+fsync result; the same run token is never reused.
2. **No false ledger absence or weakened ACL:** dangling symlinks are rejected before the absence check, not interpreted as an empty/unobserved Stage V2 history. Existing ledger must be 0600 as required by the native owner writer; hash, model, authority flags and full chain validation remain mandatory.
3. **UNOBSERVED is not an accepted release gate:** natural absence remains `UNOBSERVED_NO_NEW_V2_STAGE` in the JSON result, but CLI exits with **3**, distinct from accepted `OBSERVED_V2_STAGE_WATCH_ONLY` exit **0** and blocked/error exit **4**. Thus a supervising release process cannot promote a non-event merely because the parent process exited zero. This is a source gate, NOT proof of an observed stage.

### Tests

NEW `tests/test_spot_v4_stage_v2_t4_natural_receipt_guard_20261013.py` uses **real synthetic source-backed `seed_from_verified_v1_owner()` output**, not only a stub ledger. Includes: positive parse/digest/chain/authority on actual 0600 V2 seed, modified stage without hash update, forged chain with recomputed receipt digest, torn JSONL, 0644 permission, dangling symlink, three injected initial-read failures after start-token fsync with mandatory terminal result, duplicate token denial, and explicit 0/3/4 CLI exit map. Verifies the **old T3 exact blob pin rejects T4 source changes**, rather than silently widening T3.

T3 source-tested before T4: **64 changed paths / 2949 blobs**. T4 adds this runbook plus one new test file, modifies the natural operator, CHANGELOG and the existing Master Plan addendum. Expected cumulative source: **66 changed paths / 2951 Git blobs** compared with main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` (verify on committed HEAD). New T4 source is therefore **NOT** authorized by T3 immutable 64-path/2949-blob staging operator or its nine original reviewed T2 hashes. A separate reviewed exact final merged-main SHA and new immutable manifest are required; no existing stager is altered.

### Source QA receipt

- **27/27** T4 guard + existing one-shot source tests PASS.
- **550/550** selected P1/V2/Stage/UDS/S8 credential/rollback regression PASS on isolated nonroot SentinelX checkout, excluding obsolete T3 exact-manifest tests whose pinned source is intentionally superseded.
- Governance and Documentation Sync must be rerun on final HEAD after this runbook; full repo suite not claimed.
- **No real Binance requests or real public-market UDS service cycle**, no measured natural 55s subprocess latency, no root marker/receipt directory changes, no Git merge or stager invocation, and no READY/PAPER/Telegram/BE/LIVE/Futures mutation. Original Phase78 consumed operators and 45/57/64-path stagers remain untouched.

**Next:** independent review of upstream stacked PRs and T4 code; new exact merged-main immutable release manifest, approved inert root stage and unique receipt; separately approved broker and root V2 marker; one-shot actual BS-only UDS acceptance; natural closed 1H Stage, 14 Pattern and three-Lane evidence. Keep `UNOBSERVED` distinct from `PASS`.

`P0_PASS / P1.1_T4_RECEIPT_GUARD_SOURCE_PASS / G1_REVIEW_PENDING / G2_NEW_MANIFEST_REQUIRED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER`.
