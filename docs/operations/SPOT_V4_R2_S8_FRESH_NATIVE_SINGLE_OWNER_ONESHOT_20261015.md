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
