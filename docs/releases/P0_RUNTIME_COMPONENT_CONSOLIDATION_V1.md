# P0 — Runtime Component Consolidation V1

Status: **PASS_P0_RUNTIME_CONSOLIDATION**

Runtime: `/home/coin_screener_v4_0_0_rc1_1`  
Host: `vmi3305168`  
P0.1–P0.3 Git merge: `d303a356996d9a13fb0c88b2e1b869de3f678bbe`

## Objective

Remove redundant/superseded runtime scheduling without changing trading semantics or touching the frozen P2 research cohort.

```text
21 enabled Spot timers
→ dependency + authority audit
→ KEEP / RETIRE
→ three controlled retirement batches
→ 12 justified enabled Spot timers
```

No state, ledger, historical evidence, script or unit file was deleted.

## P0.1 — Runtime inventory / health

Initial snapshot: `2026-09-19T03:44:39Z`.

Observed:

- 21 enabled/active `spot-v4-*.timer` units.
- `spot-v4-never-ready-forward-outcome-tracker-v1.service` was already failed, exit 1. It was **not restarted**.
- `spot-v4-terminal-impulse-historical-replay-12m-v1.service` was an already-failed static historical service, exit 143, with no timer. It was **not restarted**.
- `spot-v4-multi-strategy-paper-v1.service` may appear `activating/start` while its one-shot invocation is in progress; this was not classified as a failure.

## P0.2 — Dependency / consumer graph

Key retained edges:

```text
research-feed-v2
→ Bottrade-execute research intake

research-settlement-feed-v1
→ Bottrade-execute research settlement

early-entry
→ macro context
→ Rise Profile V3
→ current profile/final-qualification research

strategy-matrix V1
→ promotion arbitrator V2
→ provenance/P3-P4 research

entry-planner V1.1
→ planner refresh V1.2
→ P3/P4 intake

multi-strategy paper evidence
→ timing / TP1 causal / native provenance research
```

Supersession facts:

- Rise V3 imports V2 **source helpers**, but does not consume the Rise V2 timer output.
- Planner Refresh V1.2 explicitly reads `spot_v4_entry_planner_persistent_episode_shadow_v1_1`, not the old V1 timer output.
- old Entry Structure Confirmation/Rearm consumes the old Planner V1 chain and has no current downstream consumer.
- CQMI V1 → V1.1 → Never-READY forms an isolated legacy research chain with no current downstream canonical/P2 consumer.

## P0.3 — Final classification

### KEEP — 12

```text
spot-v4-research-feed-v2.timer
spot-v4-research-settlement-feed-v1.timer
spot-v4-terminal-impulse-forward-shadow-v1.timer
spot-v4-forward-latency-fastpath-v1_1.timer
spot-v4-early-entry-shadow-v1.timer
spot-v4-strategy-matrix-shadow-v1.timer
spot-v4-rise-profile-shadow-v3.timer
spot-v4-entry-planner-v11-forward.timer
spot-v4-major-mover-telegram-v1.timer
spot-v4-macro-context-shadow-v1.timer
spot-v4-storage-housekeeping.timer
spot-v4-multi-strategy-paper-v1.timer
```

Each has a unique current function: canonical support, current research cohort, required validation/observability, or a proven current consumer.

### RETIRE — 9

Batch A:

```text
spot-v4-rise-profile-shadow-v1.timer
spot-v4-rise-profile-shadow-v2.timer
spot-v4-rise-profile-noise-overlay-v31.timer
```

Batch B:

```text
spot-v4-causal-geometry-freezer-adapter-v1.timer
spot-v4-entry-planner-persistent-episode-shadow-v1.timer
spot-v4-entry-structure-confirmation-rearm-shadow-v1.timer
```

Batch C:

```text
spot-v4-candidate-quality-mi-forward-shadow-v1.timer
spot-v4-candidate-quality-mi-forward-shadow-v1-1.timer
spot-v4-never-ready-forward-outcome-tracker-v1.timer
```

No separate MERGE action was required because successor/current functionality already existed in V3/V1.1/current owners. Retirement removes duplicate scheduling; it does not rewrite their evidence.

## P0.4 — Controlled retirement

### Batch A

Completed with all three timers `disabled + inactive`.

Post-batch evidence at `2026-09-19T03:56:17Z`:

```text
timer count                  = 18
canonical source hash parity = PASS
P2 frozen hash parity        = PASS
Rise Profile V3 still fresh  = YES
```

Rise V3 wrote a current summary after V1/V2 were stopped, proving it does not depend on their timer output.

### Batch B

Completed with all three timers `disabled + inactive`.

Post-batch evidence at `2026-09-19T03:56:58Z`:

```text
timer count                  = 15
canonical source hash parity = PASS
P2 frozen hash parity        = PASS
Entry Planner V1.1 fresh     = YES
```

### Batch C

Completed with all three timers `disabled + inactive`.

Final timer inventory:

```text
before = 21
after  = 12
retired= 9
keep   = 12
```

Paired retired one-shot services were stopped without restart. The pre-existing failed state of Never-READY and the static historical terminal-impulse replay are retained as explicit non-running historical defects; they are not active/scheduled authority.

## P0.5 — Final parity

### Canonical source pre/post hashes

```text
spot_v4_paper_rearm_rc1.py
7492b9db4a9409890218434bcbb10dec3fb980a39f6a4cea8ec0ec02fc948ee0

spot_v4_discovery_cycle_rc1.py
6451839d71641188cc9180eef795332a77a0b69e3524b9cd9a24d70cb6d37ee7

spot_v4_multi_strategy_paper_telegram_public_episode_v2.py
978c4f4a23a75551cf33984c63491c29af08482736212da36ce786914aeee9d2
```

All are identical before/after P0.

Runtime Git component provenance:

```text
paper_rearm runtime blob
15b5eaf5e71e6df918a2dd351a013f4d4e23ea3f
→ main@d303a356996d9a13fb0c88b2e1b869de3f678bbe

discovery runtime blob
65e8e65c33964a22ecf3071c3bd38ea0669143bf
→ Git commit dd24184086827025a68d18ce869d94144de4eed5

public-episode-v2 runtime blob
1d9b7c8a8ee14cd1604fa6913071e1997d94be56
→ Git commit f0c201093f79ea3fd483f7126b70e02ef476b9e4
```

The runtime is a frozen base plus controlled historical overlays; P0 introduced no source byte change. Component provenance and P0 pre/post runtime parity are PASS.

### Frozen P2 hashes

```text
prereg receipt
99b5086cd9bb0cb92fa99b5ef8d48ed9e350f1ef23856d8b76b6175652dd7004

profile V2 tree
b4ecc734a23db8ecf36b02e47f6ae8e063cd86a7d1b4a1e855d26ad6a3ebcb61

independent holdout tree
9375263c3bff3191e50e97921288be2478f37823b8702a34a719dcef5cd7ed8f

point-in-time profile tree
ccdb670dd17d4f933c98eb2b326d8919be09d11671b0f5e54c05f550e129e234
```

All are byte-identical before/after P0.

P2 remains frozen and its earliest legal evaluation remains:

```text
2026-09-20T00:00:00Z
2026-09-20 07:00 WIB
```

No P2 outcome was opened by P0.

### Runtime receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/
p0_runtime_component_consolidation_v1/runtime_receipt.json

/home/coin_screener_v4_0_0_rc1_1/research/
p0_runtime_component_consolidation_v1/latest.txt
```

## Safety / final acceptance

The active runtime discovery path still enforces:

```text
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
```

P0 changed no source or environment.

```text
CANONICAL_OWNER_CHANGED = NO
STRATEGY_LOGIC_CHANGED = NO
PROFILE_LOGIC_CHANGED = NO
ENTRY_LOGIC_CHANGED = NO
READY_LOGIC_CHANGED = NO
TELEGRAM_LOGIC_CHANGED = NO

P2_FROZEN_COHORT_MUTATED = NO

LIVE_TRADING = FALSE
BLOCK_LIVE_ORDER = TRUE

ORPHAN_TIMER_COUNT = 0
DUPLICATE_AUTHORITY_COUNT = 0

ENABLED_UNIT_INVENTORY_DOCUMENTED = YES
RUNTIME_DEPENDENCY_GRAPH_COMPLETE = YES

GIT_RUNTIME_PARITY = PASS

FINAL_STATUS = PASS_P0_RUNTIME_CONSOLIDATION
```

The legacy RC1 verifier has unrelated pre-P0 failures caused by stale historical path/cron/env assumptions. P0 does not repair or reinterpret that verifier; parity is established from pre/post canonical bytes, component Git provenance, current unit state and protected P2 hashes.
