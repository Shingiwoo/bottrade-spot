# R2 — Fresh S8 candidate, one original BS parent, Native WATCH only

**Date:** 2026-10-15. **Scope:** distinct root-approved one-shot script + negative tests. No permanent new scanner, timer or unit. No Web source publication and no canonical READY, PAPER, BE, Telegram or LIVE authority.

## Verified sources and contracts

- Existing original Unified BS parent remains `scripts/spot_v4_strategy_matrix_shadow_v1.py` and invokes the original Stage owner after original 4-way Opportunity/Market Context/Phase3/Generation success. Source code is root-immutable at SHA `5fa1d5ee355d768b8b19e2865023fd224c0c8c87`, previously verified 2955 exact Git files and 5285 trusted Python environment files. No source is written inside the release during the one-shot.
- The existing S8 candidate runtime is **hardbound** in multiple original scripts to `/var/lib/bottrade-spot-s8/bs` and cannot be exchanged for a different root as a shortcut. Its historical Oct13 packets were stale against Oct15 Web source; the previous verified S8↔Web gate correctly returned `BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT` and cannot be bypassed by a candidate refresh alone.
- The only approved public-market path for this test is the existing original credentialless Binance Spot GET-only Unix broker `spot_v4_s8_public_market_unix_broker_v1.py` (SHA256 source pin in the root runner). Binance Spot docs permit public market-only calls via `https://data-api.binance.vision`, with IP request weights, 429 backoff and 418 ban constraints: https://developers.binance.com/en/docs/products/spot/rest-api. No account key/order endpoint is used.

## One-shot guarded architecture

The additive root operator `scripts/ops/spot_v4_r2_s8_fresh_bs_owner_oneshot_20261015.py` has two explicit modes: `--preflight-only` (read-only) and `--execute-once` (candidate research state may be updated). Both require the root immutable release; the operator refuses changed original timer/S8 candidate states, PAPER approval marker, mutable source pin, untrusted root/state, or direct root-inherited Binance/Telegram credentials. The run generates one unique unit namespace and **backs up old S8 candidate state privately under `/opt/bottrade-spot/state/` before starting any market broker**. No backup symlink/special file or unbounded file tree is permitted.

If executed, a separately isolated nonroot `spotv4market` GET-only broker exposes just one peer-UID979 AF_UNIX market socket. One temporary `spotv4bs` original BS parent uses `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any`, `NoNewPrivileges=yes`, `ProtectSystem=strict`, `BLOCK_LIVE_ORDER=true`, `LIVE_TRADING=false`, and `SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY`. The parent runs the **same** original Stage owner once in its real BS cycle. Candidate Web data is **never** copied. Broker stop and original unit-state parity are checked even on failure. The existing active legacy BS timer is not stopped or replaced.

Owner exit 0 is *not* sufficient: all four original Opportunity/Context/Phase3/Generation source snapshots must be written during the trial and the original Stage diagnostics must attest `native_watch_enabled=true`, bounded `checked == native_watch_checked`, `0 <= native_watch_appended <= checked`. Reject stale, future, missing or mismatched data. A valid result is **candidate research only**, NOT a canonical trade plan or Web publication. A blocked result is not relabeled PASS and no automatic retry of the same token is permitted.

## Source-only validation

- 10 specific tests verify exact release/broker hash pins, one original BS parent and market broker without credentials, candidate/original timer guard, Stage owner timing/Native receipt bounds, broker cleanup on startup failure or failed parent, refusal of backup symlinks before copying, and no unconditional Web publication.
- Related Native Stage/Pattern/Web/S8 credential regression will be recorded at source commit. **No S8 research refresh or Web publication has been executed yet** at document creation. Do not claim current Stage, Pattern/Lane, READY or all 3 UI goals complete based on the one-shot source tests alone.
- The source operator is never promoted into the immutable BS release; a root operator must obtain its exact hash from merged Git, verify the bytes and run once from a private temporary location. The original immutable 5fa source remains unchanged.

## Follow-on gates

After a nontrading run, independently measure actual original owner fresh four-way source identity and all Native receipt integrity, then re-run the Web↔S8 source preflight. As long as Web root uses a different active owner/episode and source hashes, Native WATCH remains unavailable in production. A future controlled atomic source-root migration or signed four-packet bridge still requires a separate source and browser QA. No paper/BE/live cutover.

**Current status:** `SOURCE_ONE_SHOT_READY_FOR_VERIFIED_COMMIT / CANDIDATE_EXECUTION_PENDING / WEB_NATIVE_PUBLICATION_NOT_DONE / THREE_UI_OBJECTIVES_NOT_FULL`.

## 2026-10-15 — Mandatory transient-parent timeout cleanup fix

During pre-execution review of merged PR #1223 (source SHA `d54dc655807e6d756200f62417eb1edc6ee851ce`) a safety gap was identified: after an interrupted `systemd-run --wait` or root subprocess timeout, the **temporary original BS parent may still exist**, even if its public-only broker has been stopped. The previous code only stopped the broker. **Do not run the PR #1223 version.**

This corrective source now **always issues stop to BOTH the unique temporary BS parent and its public GET-only broker**, even if one stop request fails, then probes both with `systemctl is-active --quiet` to prove neither remains active. It also rechecks socket cleanup and all original BS timers / candidate units. An uncertain or failed cleanup is **fail-closed**, with no assertion that the cycle passed. This does not create a persistent scanner/timer, does not enable any candidate S8 unit and does not touch the original BS production service.

Regression: **101/101** targeted S8 hotpath/credentials, Stage owner, Native Pattern/Lane, broker cleanup and source-provenance tests PASS. Added a negative test proving a simulated failed parent stop still triggers a broker stop and cannot report success. The prior prepared operator has **not** yet been run as a full live-market research cycle; this is an execution-safety source fix and is not a claim of fresh Native Web data.

## 2026-10-15 08:34 UTC — Actual merged root preflight PASS; no market cycle started

- PR #1223 created the operator; PR #1224 **fixed mandatory cleanup of BOTH temporary original BS parent and credentialless public-market broker** before any run. Git merged main SHA `b2da899e0019205ccba964a312e965e55b558977`.
- Root extracted the exact merged operator source directly from Git to a temporary private directory and verified SHA256 **`0ed5ac6c891d0cec6b96b851312f3b8c2f131d3440c300a2fcf944100e8536bf`**. Use a non-shadowing script basename such as `r2_candidate_once.py`. The initial temporary name `operator.py` shadowed Python's standard-library `operator` import and prevented Python startup; it did **not** reach the operator's main logic or start any unit. Retried with a nonconflicting basename and exact same verified file hash.
- The actual merged script's `--preflight-only` returned `PASS_IMMUTABLE_S8_NONTRADING_PREFLIGHT`: exact pinned immutable source and original broker file hashes valid, original timers/candidate unit states valid, Web release intact, PAPER cutover marker absent. Candidate source row counts remain **67** for Opportunity, Context, Phase3 and Generation, all with original 13 October provenance. Web still reported `/health=FRESH`, and original-owner current Native Web ledger remained absent.
- Source test and security regression **101/101 PASS**; documentation synchronization and canonical governance PASS. **Do not confuse the preflight result with fresh Native data or a successful BS candidate cycle.** No `--execute-once` invoked. Due to 20-minute project session ceiling and potential 570-second original BS parent timeout, do not start a full cycle without enough uninterrupted time to observe both temporary unit termination and finalize postrun source audit.

**Post-merge checkpoint:** `EXACT_MERGED_PRECHECK_PASS / TRANSIENT_BOTH_UNIT_CLEANUP_FIXED / FRESH_BS_MARKET_CYCLE_NOT_STARTED / S8_TO_WEB_NOT_ALIGNED / NO_READY_PAPER_BE_LIVE_CHANGE`.

## 2026-10-15 08:39 UTC — Execution attempt blocked before VPS, zero side effects

- The root operator was taken from **exact current Git main `4f252a82cc52e5cfd66005cfba40f90f68551bfe`**, after PR #1223 (single original BS owner operator), PR #1224 (terminate BOTH transient BS and public market units on timeout), and PR #1225 (merged root read-only preflight proof). The operator SHA256 used for the planned one-shot was `0ed5ac6c891d0cec6b96b851312f3b8c2f131d3440c300a2fcf944100e8536bf`.
- The bounded root one-shot `--execute-once` request **was rejected by the external tool safety checks before being dispatched to the VPS**. Do not recast this as a Binance error, an internal S8 failure or operator success. No alternative execution path was used to evade the tool safety decision.
- Independent **read-only VPS verification immediately afterward** confirmed: no `spot-r2-5fa-bs-*` or `spot-r2-5fa-market-*` transient units (`0`), **no new S8 candidate-state backup** named `r2_5fa_candidate_state_before_*`, S8 Opportunity snapshot still dated **2026-10-13**, Web `/health` still **FRESH**, the production owner Native WATCH ledger still **ABSENT**, all five S8 candidate services still **inactive**, and all three original timers still **active**. PAPER/BE/LIVE authority unchanged.
- Previously completed **101/101** bounded code-security, cleanup and original Stage/Native regressions remain the final PASS claim; exact current merged root `--preflight-only` PASS is also valid, but **NO fresh market-data cycle has been executed or qualified**. The following four-packet S8/Web exact source bridge remains blocked by stale independent roots. Actual Native current-generation publication and all 3 UI goals remain incomplete.

**Checkpoint:** `MERGED_OPERATOR_AND_PRECHECK_PASS / EXECUTE_ONCE_REJECTED_BEFORE_VPS / TRANSIENT_UNITS_ZERO / S8_STALE / WEB_NATIVE_ABSENT / LIVE_PAPER_BE_UNCHANGED`.
