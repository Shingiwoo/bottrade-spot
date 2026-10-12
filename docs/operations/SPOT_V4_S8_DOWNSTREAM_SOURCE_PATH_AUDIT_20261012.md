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

## Phase 2–6 S8 input-source normalization — 2026-10-12 candidate source patch

Scope: the Unified BS parent (`scripts/spot_v4_strategy_matrix_shadow_v1.py`) now uses a static, per-stage allowlist `_S8_PHASE_INPUTS` to pass candidate **BS-owned** input paths *only* when S8 trusted-code selection is active. The helper enforces exact `app_root == SPOT_V4_S8_MUTABLE_RUNTIME_ROOT == /var/lib/bottrade-spot-s8/bs` and raises before child invocation on mismatch or unknown stage. Legacy invocations pass no additional flags and retain existing historical defaults.

| Stage | Explicit candidate-only input flags | Underlying BS-owned source |
|---|---|---|
| Market Context | `--unified-opportunity-state`, `--usdt-d-history`, `--macro-state-root` | `research/spot_v4_unified_opportunity_v1/latest.json`, `research/spot_v4_macro_context_v1/usdt_d_history.jsonl`, `research/spot_v4_weekly_macro_context_v1` |
| Invalidation | `--market-context-state` | `research/spot_v4_unified_market_context_v1/latest.json` |
| Generation | `--invalidation-state`, `--opportunity-state`, `--generation-request-state` | `research/spot_v4_unified_invalidation_research_v1/latest.json`, `research/spot_v4_unified_opportunity_v1/latest.json`, `research/spot_v4_sonar_canonical_generation_bridge_v1/latest.json` |
| Entry Policy | `--generation-state` | `research/spot_v4_unified_generation_requalification_v1/latest.json` |
| Qualification Evidence | `--entry-state`, `--market-state` | `research/spot_v4_final_entry_policy_v1/latest.json`, `research/spot_v4_unified_market_context_v1/latest.json` |
| Final Qualification | `--entry-state`, `--market-state`, `--evidence-state`, `--owner-state` | prior corresponding BS research snapshots; optional owner only at `BS_ROOT/paper/latest_states.json`, **never** `/var/lib/bottrade-spot-s8/paper` |

S8 Market Context internal Market Mover resilience fallback is not a child CLI flag. `scripts/spot_v4_unified_market_context_v1.py` now redirects **only in S8 mode** its fallback snapshot to `BS_ROOT/research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json` and output to `BS_ROOT/research/spot_v4_market_mover_resilience_context_v1`. An invalid S8 runtime root raises before loading legacy data. Legacy call defaults are unaffected. The fallback remains explicitly **fail-open/telemetry-only** as previously designed; it has no READY authority.

**Root/policy constraints:** no filesystem permission widening; no `ProtectHome` disablement; no direct access to PAPER/BE runtime; no adoption of legacy `/home` research snapshots; no change to Binance public REST endpoints, order APIs, broker IPC transport or credentials. Binance official Spot market-data-only docs were reviewed on 2026-10-12 and still classify the public GET market endpoints as unauthenticated.

**Validation completed:** `193/193 PASS` in VPS using Git-archived candidate source and existing immutable b8fc Python venv. Includes 6 candidate-sidecar CLI tests, 6 legacy-dispatch parity tests, 6 wrong-root-denial tests, BS-local Market Mover fallback tests, existing Opportunity, Pure/Fresh/native timeout, rollback and source-level downstream Phase 2–6 suites. `6,469` historical NumPy timedelta deprecation warnings; no test failures. No live scanner, service start, PAPER enable, Telegram send or exchange order during tests.

**Unresolved acceptance gates:** A successful source-level path contract is not proof that the S8 weekly macro/USDT.D history/generation-request/optional owner inputs are present and fresh, or that other late-lane/research sidecars are isolated. Some sources may validly fail-closed/skip. The first b8fc real natural cycle remains `PARTIAL` (Pure/Fresh PASS, Opportunity FAIL_OPEN, downstream SKIP, rollback PASS). Do not repeat the already-used b8fc root one-shot or stage/activate a new release as a side effect of merging this PR. Before new root natural acceptance, review additional post-Phase-6 reader defaults, secure an exact immutable SHA and a **new** one-use root operator with status-only receipts.

## 2026-10-12 follow-up independent Phase-1/Phase-2 verification and flaky test correction

A fresh direct SentinelX read reconfirmed the original b8fc one-shot root receipt as PARTIAL: Pure/Fresh PASS, Opportunity returncode=1, downstream SKIP, old pointers restored, READY unverified. Root-cause evidence remains source-level legacy default /home paths under systemd ProtectHome. The actual private historical child stderr is not available in the sanitized operator receipt, so the specific underlying exception is **not** independently proven.

GitHub PR #1169 was confirmed **MERGED** as `d5233421b8d0ec1459031c98762003afdee0959c` (S8-only protected Opportunity CLI paths), and PR #1170 **MERGED** as `4797db94c359a106826555c25593887a7dcadffd` (Phase 2–6 S8-only state paths and mover fallback). They do not change Binance order routes or promote READY.

A fresh Git-archive test run on VPS, using the **existing immutable b8fc Python environment** but `4797db94...` source, observed 53 PASS, one test race (test-only `/proc/<pid>/stat` vanished between exists/read). Corrected only `tests/ops/test_spot_v4_s8_native_timeout_isolation_v1.py` to treat `FileNotFoundError`/`ProcessLookupError` as the correct nonrunning process state, while still refusing any live runnable child. Reran the exact five suites (Opportunity source flags, six Phase 2–6 bindings, native timeout, Fresh, old b8fc root operator) under Git-archived corrected source: **54/54 PASS**. No S8 scanner or service was started.

**No runtime cutover** was performed. Existing release `b8fc...` remains the last staged/naturally exercised root source and its one-shot operator must not be reused. Source merges #1169/#1170 are not an effective S8 runtime activation. Next gate: independently reviewed new immutable source release and one-use root BS-only operator with existing security/rollback contracts, phase 7+ isolated data dependencies verified, and a new unique SentinelX-readable receipt. Keep all S8 units disabled and legacy timers active until that acceptance; PAPER, Telegram and BE/LIVE unchanged.
