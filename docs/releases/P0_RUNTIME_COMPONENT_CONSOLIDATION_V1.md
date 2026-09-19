# P0 — Runtime Component Consolidation V1

Status: **P0.1–P0.3 COMPLETE / CONTROLLED RETIREMENT APPROVED BY USER**

Baseline Git: `64d5b93b61d21b570a29a3ff547925723f03e9fa`  
Runtime: `/home/coin_screener_v4_0_0_rc1_1`  
Snapshot: `2026-09-19T03:44:39Z`

## Scope

P0 changes operational scheduling only. It does not change strategy, profile rules, entry logic, READY logic, Telegram canonical behavior, paper execution semantics or Live policy.

Directly affected sectors:

```text
PROFILE research plane
ENTRY research plane
QUALIFICATION legacy research overlays
```

Indirectly affected:

```text
research observability cadence only
```

Explicitly unchanged:

```text
Universe
Discovery
Opportunity
Market Context canonical semantics
Lane/Strategy canonical semantics
Qualification canonical owner
Target/Exit canonical semantics
READY / immutable BS plan
Canonical Telegram
BS→BE handoff
Exchange execution
```

## P0.1 — Runtime health snapshot

21 `spot-v4-*.timer` units were enabled/active at the audit point.

One timer-linked service was failed:

```text
spot-v4-never-ready-forward-outcome-tracker-v1.service
Result=exit-code
ExecMainStatus=1
```

It was **not restarted**.

`spot-v4-multi-strategy-paper-v1.service` was observed `activating/start` during a normal invocation; this was not treated as failure.

A separate historical static service:

```text
spot-v4-terminal-impulse-historical-replay-12m-v1.service
failed since 2026-08-26
ExecMainStatus=143
```

has no active timer and must not be restarted.

## P0.2 — Dependency graph findings

Critical live edges:

```text
research-feed-v2
→ Bottrade-execute research intake

research-settlement-feed-v1
→ Bottrade-execute research settlement

early-entry
→ macro context
→ Rise V3
→ final qualification research

strategy-matrix V1
→ promotion arbitrator V2
→ causal provenance/P3-P4 research

entry-planner V1.1
→ planner refresh V1.2
→ P3/P4 intake

multi-strategy paper evidence
→ entry timing / TP1 causal snapshot / native provenance
```

Important supersession findings:

```text
Rise V3 imports/reuses V2 source logic
BUT DOES NOT consume Rise V2 timer output.

Planner Refresh V1.2 explicitly uses:
spot_v4_entry_planner_persistent_episode_shadow_v1_1

It does NOT require the old V1 timer output.

Entry Structure Confirmation/Rearm V1 consumes the old planner V1
and has no current downstream consumer.

CQMI V1 → CQMI V1.1 → Never-READY tracker
forms an isolated legacy research chain with no downstream current consumer.
```

## P0.3 — Classification

| Timer | Class | Reason |
|---|---|---|
| research-feed-v2 | KEEP | BE research consumer |
| research-settlement-feed-v1 | KEEP | BE settlement consumer |
| terminal-impulse-forward-shadow-v1 | KEEP | standalone current forward-validation collector |
| forward-latency-fastpath-v1_1 | KEEP | bounded research latency coordinator |
| early-entry-shadow-v1 | KEEP | shared upstream evidence |
| strategy-matrix-shadow-v1 | KEEP | arbitrator / latency research dependency |
| rise-profile-shadow-v3 | KEEP | current profile generation; current consumers |
| entry-planner-v11-forward | KEEP | V1.1 planner baseline for P3/P4 |
| major-mover-telegram-v1 | KEEP | unique research observability |
| macro-context-shadow-v1 | KEEP | shared current context provider |
| storage-housekeeping | KEEP | runtime maintenance |
| multi-strategy-paper-v1 | KEEP | current paper/provenance research source |
| rise-profile-shadow-v1 | RETIRE A | superseded; no live output consumer |
| rise-profile-shadow-v2 | RETIRE A | superseded by V3 output authority |
| rise-profile-noise-overlay-v31 | RETIRE A | isolated legacy overlay |
| causal-geometry-freezer-adapter-v1 | RETIRE B | superseded by V1.1 |
| entry-planner-persistent-episode-shadow-v1 | RETIRE B | superseded by V1.1 |
| entry-structure-confirmation-rearm-shadow-v1 | RETIRE B | old planner consumer; no downstream |
| candidate-quality-mi-forward-shadow-v1 | RETIRE C | legacy isolated CQMI chain |
| candidate-quality-mi-forward-shadow-v1-1 | RETIRE C | legacy chain only |
| never-ready-forward-outcome-tracker-v1 | RETIRE C | failed/stale terminal legacy consumer |

No evidence/state/ledger is deleted.

## Protected P2 baseline

P2 remains operationally separate and may not be evaluated early.

```text
EARLIEST_LEGAL_EVALUATION = 2026-09-20T00:00:00Z
                           = 2026-09-20 07:00 WIB

P2_PREREG_RECEIPT_SHA256 =
99b5086cd9bb0cb92fa99b5ef8d48ed9e350f1ef23856d8b76b6175652dd7004

P2_PROFILE_V2_TREE_SHA256 =
b4ecc734a23db8ecf36b02e47f6ae8e063cd86a7d1b4a1e855d26ad6a3ebcb61

P2_HOLDOUT_TREE_SHA256 =
9375263c3bff3191e50e97921288be2478f37823b8702a34a719dcef5cd7ed8f

P2_POINT_IN_TIME_TREE_SHA256 =
ccdb670dd17d4f933c98eb2b326d8919be09d11671b0f5e54c05f550e129e234
```

These hashes are rechecked after every retirement batch.

## Canonical source baseline

```text
spot_v4_paper_rearm_rc1.py
7492b9db4a9409890218434bcbb10dec3fb980a39f6a4cea8ec02fc948ee0

spot_v4_discovery_cycle_rc1.py
6451839d71641188cc9180eef795332a77a0b69e3524b9cd9a24d70cb6d37ee7

spot_v4_multi_strategy_paper_telegram_public_episode_v2.py
978c4f4a23a75551cf33984c63491c29af08482736212da36ce786914aeee9d2
```

The legacy RC1 verifier already has pre-P0 failures caused by stale path/cron/env assumptions and permission to its historical `/home/coin_screener_v4_0_0_rc1/.env`. P0 does not repair that unrelated verifier. Pre/post canonical file hashes and G0 invariants are the parity gate.

## Binance boundary re-check

Official current Binance Spot documentation continues to expose symbol/exchange filters such as `PRICE_FILTER`, `LOT_SIZE`, `MIN_NOTIONAL`/`NOTIONAL` as exchange trading constraints. P0 changes no exchange semantics and keeps those constraints outside BS strategy authority.

## Controlled retirement batches

```text
Batch A
  Rise Profile V1
  Rise Profile V2
  Noise Overlay V3.1

verify parity

Batch B
  Causal Geometry V1
  Entry Planner V1
  Entry Structure Confirmation/Rearm V1

verify parity

Batch C
  CQMI V1
  CQMI V1.1
  Never-READY Tracker V1

verify parity
```

Each retirement disables/stops only the timer (and therefore future one-shot service activation). Unit files, scripts, state, evidence, ledgers and documentation are preserved.

## Acceptance

Final closeout requires:

```text
CANONICAL_GOVERNANCE=PASS
CANONICAL_OWNER_CHANGED=NO
STRATEGY_LOGIC_CHANGED=NO
PROFILE_LOGIC_CHANGED=NO
ENTRY_LOGIC_CHANGED=NO
READY_LOGIC_CHANGED=NO
TELEGRAM_LOGIC_CHANGED=NO
P2_FROZEN_COHORT_MUTATED=NO
LIVE_TRADING=FALSE
BLOCK_LIVE_ORDER=TRUE
ORPHAN_TIMER_COUNT=0
DUPLICATE_AUTHORITY_COUNT=0
ENABLED_UNIT_INVENTORY_DOCUMENTED=YES
RUNTIME_DEPENDENCY_GRAPH_COMPLETE=YES
GIT_RUNTIME_PARITY=PASS
```
