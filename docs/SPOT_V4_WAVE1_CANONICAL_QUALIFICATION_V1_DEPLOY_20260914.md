# Spot V4 Wave1 Canonical Qualification V1 — Deployment Evidence

```text
DEPLOY_DATE = 2026-09-14
IMPLEMENTATION_PR = 74
MERGED_SOURCE_SHA = 12705b6bdbc2935bd073e9a4fb4da121b4cb721a
ACTIVE_RUNTIME = /home/coin_screener_v4_0_0_rc1_1
GIT_RUNTIME_PARITY = PASS
P12_SHA256 = 431b4f0c5d77a738c199f62b4c4da0d999716ef6bc6611b5f6ba11f8f1f49d3c
FSC_V2_SHA256 = 0e6bdecc56093d0bb569defd03810d5182d462e3b255e81397316dd70ff4187f
TARGETED_TESTS = 7/7 PASS
DOCUMENTATION_SYNC = PASS
SCHEDULER_OWNER = sentinelx
SCHEDULER_CADENCE = every 5 minutes
P12_OFFSET_SECONDS = 140
FSC_V2_OFFSET_SECONDS = 150
PAPER_ONLY = YES
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
BINANCE_ORDER_CHANGE = NO
MACRO_SCALP_V2_CHANGE = NO
```

## Scheduler ownership correction

The pre-deploy plan assumed the downstream P3→P4 research chain was owned by root cron. Runtime verification showed that assumption was incorrect: the active P4 chain is owned by the `sentinelx` user crontab.

The active existing chain was verified before Wave1 scheduler installation:

```text
P4 Shadow Intake V1 = exactly 1 entry @ +90s
P4 Funnel Observability V1 = existing @ +100s
P4 Acceptance Evaluator V1 = exactly 1 entry @ +110s
Final Signal Contract V1 = exactly 1 entry @ +120s
Telegram Dry Run Renderer V1 = exactly 1 entry @ +130s
```

Wave1 therefore follows the same scheduler owner rather than creating mixed root/user ownership:

```text
P12 Final Qualification V1 = exactly 1 entry @ +140s
Final Signal Contract V2 = exactly 1 entry @ +150s
```

The existing P4, Acceptance, Final Signal Contract V1 and Telegram dry-run entries were preserved unchanged.

## Runtime state at deployment

Exact merged-SHA deployment and one-shot real-data validation passed. At the controlled probe, P12 observed one current Wave1 route but did not promote it:

```text
P12_STATUS = WAIT_OR_SOFT_BLOCK
P12_ROUTE_COUNT = 1
P12_CANONICAL_READY_PAPER_COUNT = 0
FSC_V2_STATUS = WAIT_SAMPLE
FSC_V2_CANONICAL_READY_PAPER_COUNT = 0
```

This is the intended fail-closed result. A route must still pass natural P4 reviewability, P4 Acceptance, exact Rise Profile identity, complete trade-plan evidence and all causal/safety gates before a canonical PAPER contract can exist.

## Safety invariants

```text
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
SYMBOL_BLACKLIST = NO
FRESH_GENERATION_REQUALIFICATION = YES
READY_MUTATION = NO
TELEGRAM_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
```

Wave1 remains a BOTTRADE-SPOT qualification/contract layer. BOTTRADE-EXECUTE authority and Binance order semantics are unchanged.

## Superseded pre-deploy assumption

Any pre-deploy wording that refers to a `root-owned scheduler receipt` is superseded by this deployment evidence. The verified active scheduler owner is `sentinelx`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## Upstream WAIT taxonomy and runtime owner correction

Runtime evidence confirmed the active P3→P4 chain is scheduled by user `sentinelx`, not root. Wave1 follows the same owner. The first autonomous attempt exposed root-owned bootstrap output files, so P12/FSC V2 runtime directories are normalized to `sentinelx:sentinelx` before autonomous acceptance.

P12 also preserves `WAIT / P4_ROUTE_NOT_REVIEWABLE` before the P4 reviewable boundary. Missing `signal_id` or causal provenance on an upstream-blocked route is maturation state, not a policy rejection. Full identity remains mandatory for reviewable routes and canonical READY remains fail-closed.

