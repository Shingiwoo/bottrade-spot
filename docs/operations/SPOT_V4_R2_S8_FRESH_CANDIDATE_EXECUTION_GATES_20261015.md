# R2 S8 fresh-source candidate — verified boundaries and remaining execution gate

**Date:** 2026-10-15. **Type:** technical audit and controlled-run design only. **Status:** source preparation incomplete; no candidate execution or production promotion.

## Verified on control-plane

- Current Git `main` after PR #1221: `ea6b4825748c922e51390d99515db3eb6685ec1f`. The immutable R2 Stage+Native source remains `5fa1d5ee355d768b8b19e2865023fd224c0c8c87`, with exact root-owned source and previously verified 2,955 Git blobs / 5,285 trusted Python environment files.
- The existing Unified BS S8 parent and Stage child both passed **read-only non-root systemd startup** under `spotv4bs`, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any`, `NoNewPrivileges=yes`, `ProtectSystem=strict`, `BLOCK_LIVE_ORDER=true`, and `LIVE_TRADING=false`. No order, public market fetch, or candidate state write occurred in that startup check.
- All five existing S8 candidate systemd units remain **inactive/disabled**; original Unified BS, PAPER and housekeeping timers remain **active/enabled**. The PAPER cutover marker is absent. Web still uses release `00f66adb26d98fe831c51b214eb7703c54347a3d` and reports FRESH. No original-owner Native WATCH ledger has been published in the Web research root.
- The existing S8 candidate state `/var/lib/bottrade-spot-s8/bs/research` held **67 Opportunity rows with Oct 13 timestamps**. The production Web research root held **74 Opportunity rows with Oct 15 timestamps**; exact cross-root Opportunity+episode overlap was **zero** at the audited point. Root-only four-packet preflight from PR #1221 correctly returned `BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT` (S8 current active Generations 0, Web 26, matching source hashes 0). A stale S8 receipt must not be copied into Web.
- Binance's current Spot REST documentation identifies `https://data-api.binance.vision` for public market-data-only endpoints. Any one-shot uses the existing *credentialless public GET-only* S8 Unix socket broker and never account/order endpoints: https://developers.binance.com/en/docs/products/spot/rest-api .

## Important source-root constraint

The reviewed Unified BS S8 pipeline is intentionally **hardbound to `/var/lib/bottrade-spot-s8/bs`**, not an arbitrary private `--app-root`: `spot_v4_strategy_matrix_shadow_v1.py` checks Opportunity and downstream trusted runtime roots; `spot_v4_bs_fresh_rotation_refresh_v1.py` and `spot_v4_unified_market_context_v1.py` also enforce their exact source roots. Do not relax, monkeypatch or bypass these guards to simulate freshness.

A prospective fresh-source test must run a **single legitimate original BS parent** once with the exact immutable code and its sanctioned non-production S8 candidate state, keeping the old active BS scanner and timers untouched. It must use an independently bounded `spotv4market` Unix broker (peer UID 979), no inherited credentials, a temporary nonroot AF_UNIX-only BS worker, and a root-private backup of the previous inactive candidate state before a run. The candidate run may write research to the **candidate** root only, never production Web or live trading state.

Success requires more than subprocess exit code 0: all four S8 Opportunity, Market Context, Phase3 and active Generation packets must originate from the **same new cycle**, have valid source timestamps and exact identity, with a persisted opt-in Native diagnostic `native_watch_enabled=true`, integer `native_watch_checked==checked`, `0 <= native_watch_appended <= checked` and explicit no-trade authority. Then re-run the independent S8/Web exact-source gate. Fresh S8 evidence alone does **not** authorize Web publication when Web still uses another owner root; a later controlled source-root cutover or atomic attested four-packet-plus-receipt transaction is required.

## Work stopped before execution

A **draft** unique one-shot operator and six preliminary unit-test cases were prepared only in an isolated VPS worktree, not committed, merged, deployed or run. Attempts to execute/parse the new draft were blocked **before reaching the VPS by the tool-side safety gate**. The draft has **no passing test claim**, must not be treated as approved, and should receive full failure-path and cleanup tests before any use. Previous root-only `--preflight-only` readback passed but was **not** the fresh candidate run.

Next verified step: complete security/functional tests for one bounded legitimate original-owner candidate cycle, including cleanup on broker launch failure and timeout, exact code/venv pins, UID socket checks and candidate-only backup. Only after the test and Git gate pass should one nontrading candidate execution be considered. READY, PAPER, Telegram, BE, LIVE and production Web must remain unchanged. SOP-ANALISIS-CRYPTO-v2.1 stays the trading-analysis data standard; v2.2 adds entry timing only.

**Checkpoint:** `IMMUTABLE_SOURCE_SANDBOX_BOOT_PASS / SOURCE_ROOT_BOUNDARY_VERIFIED / FRESH_S8_CANDIDATE_NOT_EXECUTED / WEB_NATIVE_PUBLICATION_BLOCKED / THREE_UI_OBJECTIVES_NOT_FULL`.
