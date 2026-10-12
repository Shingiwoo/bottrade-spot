# S8 Unified BS downstream protected-input path audit — 2026-10-12

## Verified natural-cycle status and provenance

First b8fc BS-only natural operator source `b8fc2822af38b33f40371e8abec94a9f42729706`: root receipt `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json` was read directly via SentinelX. `cycle_exit=0`, `rollback_verified=true`, `BS_PURE_DISCOVERY_SIDECAR=PASS`, `BS_FRESH_ROTATION_SIDECAR=PASS`, `UNIFIED_OPPORTUNITY_SIDECAR=FAIL_OPEN` (returncode 1), Phase-2 onward `SKIP_UPSTREAM_NOT_PASS`, final callback reached but also skipped. PAPER, Telegram, BE and LIVE unchanged.

PR [#1169](https://github.com/Shingiwoo/bottrade-spot/pull/1169) merged as `d5233421b8d0ec1459031c98762003afdee0959c`. It fixes **only S8 Opportunity** input provenance: `--pure-bs-ledger`, `--fresh-rotation-snapshot`, `--fast-strength-snapshot` explicitly target the S8 protected BS research root; legacy remains default; mismatch fails before child launch. Separate static and synthetic tests plus native/Fresh/old operator: **46/46 PASS** in Git archive on VPS. Additional tests for downstream core components `125/125 PASS` in that exact commit, but those tests do not validate S8 parent-to-child CLI binding or natural execution. NumPy timedelta deprecation warnings are test-only warnings, not test failures.

Official Binance Spot API documentation `binance/binance-spot-api-docs` REST and market-data-only FAQ was consulted. #1169 changes **no Binance API endpoint, authentication, exchange parameters, order or network boundary**.

## Remaining protected-path contract risks — source evidence only

A read-only audit at source `d5233421...` shows these **child default inputs are still legacy /home paths**, while S8 sidecar currently supplies only `--state-root`. Under S8 `ProtectHome=yes` this is a likely failure when the upstream stage eventually becomes PASS. They **have not** naturally run in the last S8 cycle, so do not claim they failed.

| Stage | Child CLI inputs still requiring S8 provenance binding |
|---|---|
| Phase-2 Market Context | `--unified-opportunity-state`, `--usdt-d-history`, `--macro-state-root` default to legacy; mover fallback additionally has internal `DEFAULT_FRESH_ROTATION` and `DEFAULT_MARKET_MOVER_RESILIENCE_ROOT` without CLI flags |
| Phase-3 Invalidation | `--market-context-state` defaults legacy |
| Phase-4 Generation | `--invalidation-state`, `--opportunity-state`, `--generation-request-state` defaults legacy |
| Phase-5 Entry Policy | `--generation-state` defaults legacy |
| Qualification Evidence | `--entry-state`, `--market-state` default legacy |
| Phase-6 Final Qualification | `--entry-state`, `--market-state`, `--evidence-state`, `--owner-state` default legacy; owner-state provenance must **not** grant BS access to PAPER |

Beyond Phase-6, audit Parent Thesis, Lane Entry Timing, Native Target/Exit, canonical BS plan READY and research sidecars in a separate source review before new cutover. Do not assume all default source paths can simply be rebased: cross-service market sources, optional stale evidence, protected Micro/PAPER state and sidecars have separate explicit authority contracts. Enforce fail-closed on unavailable required inputs; do not widen filesystem permissions or turn off `ProtectHome`. Preserve `legacy` defaults for non-S8 execution.

## Change and operations gates

- `S8_OPPORTUNITY_INPUT_PATH_FIX=MERGED_SOURCE_ONLY`; release **b8fc** remains the last immutable staged & naturally tested release.
- `S8_OPPORTUNITY_NATURAL=NOT_YET_RETESTED`; `MARKET_CONTEXT` onward **UNVERIFIED**, canonical READY **UNVERIFIED**.
- All five S8 candidate units must remain disabled/inactive, three legacy timers active/enabled, no PAPER approval guard, no Telegram/BE/LIVE.
- Root one-shot operator `S8_B8FC_NATURAL_BS_20261012.json` has been used; **NEVER rerun**. There is no authorization to root-stage `d523` or test a new natural BS cycle until protected input provenance for dependent stages is reviewed and a new exact-SHA immutable release and one-shot operator are prepared.
- Preserve the existing immutable audit receipt. Future diagnostics should write a **new** nonsecret JSON to the already verified SentinelX-readable report path; never ask user to paste long logs.
