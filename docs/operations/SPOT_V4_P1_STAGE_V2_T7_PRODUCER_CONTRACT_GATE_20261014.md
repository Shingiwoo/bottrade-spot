# P1.1 T7 — Natural Stage V2 source packet producer/consumer contract

**Date:** 2026-10-14 WIB. **Scope:** BS-only source QA, no root invocation, staging, broker, trade, BE/LIVE/PAPER/Telegram or UI change. Research branch based on T6 PR #1190 at `f5bf4edaa32d34415ff99c077100e7d647ff2002`. Baseline Git main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`; all upstream PRs #1153/#1183/#1184/#1185/#1186/#1187/#1188/#1189/#1190 remain unmerged and have no independent APPROVED reviews at audit time.

## Two verified compatibility blockers in T6

1. **Snapshot chmod mismatch:** all four canonical source runner scripts `scripts/spot_v4_unified_{opportunity,market_context,invalidation_research,generation_requalification}_v1.py` explicitly publish their `latest.json` using `path.chmod(0o644)`. T6 `_read_bs_owned_blob` required all source/ledger files to be exactly `0600`. Even an authentic UID979-owned snapshot in protected `/var/lib/bottrade-spot-s8/bs/research` could not pass its preflight. The source reader now accepts only modes `0600` or `0644` for **`latest.json`**, while still requiring UID979 owner, single regular file, protected parent dirs opened via dirfd O_NOFOLLOW, no group/other write, <=8MB bounded FD reads, and stable inode/mtime/size. **Stage V2 private append-only ledger still requires exactly 0600**. No producer chmod changes; backward-compatibility with existing on-disk snapshots restored without weakening ledger protection.
2. **Market Context timestamp mismatch:** `screener_v33/spot_v4/unified_market_context_v1.py` publishes top-level `observed_at`; it places the upstream Opportunity `evaluated_at` inside `upstream`. The T6 natural source readiness gate used top-level `evaluated_at` for all four models and would reject valid Market Context. T7 reads **top-level `observed_at` only for `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1`**; Opportunity, Invalidation and Generation continue using `evaluated_at`. Every model must still be exact, timezone aware, not in the future and at most 900 seconds old. Do not silently fall back to nested upstream timestamps.

These two blockers are **confirmed by source producer code**, not by inspection of protected production snapshot bytes: SentinelX account cannot read private UID979 BS research state (`PermissionError`). No claim about current natural readiness or Stage data is made. The existing T4 fail-closed once token/result, T6 protected descriptor reads, 55-second child timeout and `UNOBSERVED` CLI exit 3 remain unchanged.

## Regression evidence

New `tests/test_spot_v4_stage_v2_t7_producer_contract_20261014.py` checks four producer-like mode `0644` packets and their top-level timestamp fields accepted, stronger mode `0600` accepted, Market Context wrong `evaluated_at` rejected, 0640/0664/0666/0777 denied, V2 history 0644 denied and 0600 accepted, market stale/future timestamps denied, and static source contract of all four producers and Market Context builder. One prior T6 test that incorrectly assumed all `0644 latest.json` should be blocked was corrected to test genuinely unsafe `0666` instead. Source-only QA: **54/54 focused PASS** and **577/577 selected P1/V2/S8/UDS/rollback integration PASS**, not full repository suite. No production packet access or real 55s natural acceptance.

## Release control

T5 exact immutable operator `scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py` is frozen at 69 changed paths/2954 blobs pinned to T4 and must not be used for T7. Previous 45/57/64-path operators and consumed Phase78 are unchanged. T7 will add this runbook and new test, yielding expected **73 cumulative changed paths / 2958 Git blobs** against unchanged baseline main; verify actual committed HEAD. **Do not create another successive source stager to conceal missing independent review.** The next gate is upstream PR review/consolidation, final independently approved merged Git SHA, a single reviewed release manifest and separate root authorization. Real protected broker/UDS timing, natural closed 1H Stage with Pattern/three-Lane results are still UNOBSERVED.

Official Binance Spot REST [General](https://developers.binance.com/en/docs/products/spot/rest-api#general-api-information) and [Market](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) docs were checked on 2026-10-14. T7 changes no Binance REST endpoint, socket transport, request quotas, order path or credential mapping.

**Stop-ship status:** `T7_PRODUCER_CONTRACT_SOURCE_QA_PASS / G1_INDEPENDENT_REVIEW_PENDING / G2_FINAL_MANIFEST_REQUIRED / P1_RUNTIME_HOLD / NO_CUTOVER`.

## Exact T7 commit QA receipt — 2026-10-14 WIB

- Source-tested Git SHA `cbc493b0958b3eaa9c924c2267d81bef1c8614c6`, **73 cumulative changed paths / 2958 regular Git blobs** against main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`. Git checkout clean at commit and no root deploy.
- **577/577 selected P1 Stage/Pattern/Lane/V2/S8 UDS/credential/rollback tests PASS** at committed source SHA (6.12s), following **54/54** focused producer/FD/T4/one-shot tests PASS. This is selected coverage, NOT full repository test coverage.
- `DOCUMENTATION_SYNC=PASS` and `CANONICAL_GOVERNANCE=PASS` against original main baseline. New operator code unchanged after testing; follow-up documentation append only.
- Producer-derived source evidence: 4 `latest.json` writers call `chmod(0o644)`; market context builder explicitly returns `observed_at` at top level; Invalidation/Generation/Opportunity return `evaluated_at`. Both original T6 check failures were reproduced in synthetic test cases. Protection on private V2 ledger remains `0600`; exact root path and UID979 fstat/check safeguards intact.
- No Binance endpoint or systemd service changed; real state access and natural market Stage acceptance remain **UNOBSERVED**.
