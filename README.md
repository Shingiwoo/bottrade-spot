# Binance Spot Coin Screener — Current V4 RC1 Paper System

> **Paper research only.** Live Binance orders remain hard-blocked. Software tests and operational PASS results do not prove trading profitability.

## Current operational baseline

Current active Spot baseline after the V4 RC1 strategy cutover and RC1.1 presentation-only hotfix:

- runtime patch: `4.0.0-rc1.1-paper`;
- strategy version: `4.0.0-rc1-paper`;
- active runtime: `/home/coin_screener_v4_0_0_rc1_1`;
- mutable Git workspace: `/home/bottrade-spot-sync`;
- active frozen runtime source SHA: `851e6ed825f59e2dd470e81956a220a84fe9269d`;
- strategy cohort cutover: `2026-08-13T08:08:14Z`;
- Telegram presentation cutover: `2026-08-13T09:53:46Z`;
- discovery owner: V4;
- WATCH / ARMED owner: V4;
- canonical paper READY owner: V4;
- Telegram owner: V4;
- live order owner: none.

Canonical safety:

```dotenv
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
SPOT_V4_PAPER_OWNER=true
```

The RC1.1 patch changed **presentation/delivery only**. It did not reset the RC1 strategy cohort and did not change discovery, generation/rearm, risk, room, SMC, anti-chase, paper settlement, or live-order safety.

## What is active

### ACTIVE PAPER — V4 strategy semantics

The active paper decision path includes:

- V4-native discovery with fresh V4-owned mutable state;
- no v3.3.35 READY or mutable blocker dependency for V4 qualification;
- every recent V4-discovered lineage can enter the bounded V4 rearm universe without requiring legacy WATCH/ARMED admission;
- stable lineage, generation, and plan identities;
- blocker ownership scoped to the current generation instead of permanently poisoning the symbol;
- fresh-generation rearm after a prior blocked/terminal generation when new structure is independently valid;
- fresh base / higher-low continuation acceptance;
- EMA13 hold of at least 4 closed bars where required by the V4 continuation contract;
- fresh room recomputation with the existing minimum room requirement preserved at 4%;
- current-generation risk/stop, SMC, freshness, CVD confirmation/recovery, and anti-chase validation;
- immutable pre-outcome paper candidate freeze;
- V4 paper settlement and cohort reporting.

Do not loosen safety gates solely to increase signal count.

### ACTIVE PRESENTATION — Telegram contract

Canonical user-facing topics are:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

Status meaning:

```text
🔵 MENUNGGU TRIGGER
Coin sudah masuk pemantauan, tetapi pemicu entry belum terbentuk.
Belum disarankan entry.

🟠 MENUNGGU KONFIRMASI
Struktur mulai memenuhi syarat dan semakin dekat ke setup valid,
tetapi masih menunggu konfirmasi akhir.
Belum entry sampai status berubah menjadi SIAP ENTRY.

🔥 SIAP ENTRY #<SIGNAL_ID>
Setup sudah lolos kontrak READY sistem dan mempunyai rencana entry,
invalidasi/SL, serta target.
Eligible untuk PAPER TRADE; bukan izin live order.
```

The presentation contract is cross-version invariant unless it is intentionally versioned and approved. Internal generation IDs, runtime-version diagnostics, raw blockers, and debug ownership text must remain in logs/state/audits rather than the trading topic.

See [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## What is research / not promoted

### ACTIVE SHADOW / RESEARCH — RC1 entry timing forensic

The RC1 forensic is read-only and preserves `TP1_FIRST` signals as controls. It separates later-recovery stops from direction-failure candidates and treats lower-timeframe EMA timing as diagnostic only.

See [`docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`](docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md).

### HOLD / RESEARCH HISTORY — RC2 fast-entry replay V1

`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` tested bounded lower-timeframe timing against the latest mature structural generation before RC1 READY. It did not produce a repair conversion for the known execution-repair controls, so direct 1m/3m READY replacement remains HOLD.

See [`docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md`](docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md).

### HOLD / RESEARCH HISTORY — RC2 multi-generation fast-entry replay V2

`SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2` expanded the timing replay to all mature structural generations in the bounded pre-READY window. It preserved winners but still did not repair the key controls, proving timing/generation selection alone was insufficient.

See [`docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md`](docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md).

### ACTIVE SHADOW / RESEARCH — generation-anchored invalidation forensic V1/R1

The generation-anchored invalidation forensic separated two stop classes: compressed invalidation versus valid structural stop followed by fresh rearm. RR-corrected R1 then proved that stop widening alone is not promotable: SNDK and PLUME both fell below the existing 2R minimum when their old TP1 was preserved.

See [`docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

### HOLD / RESEARCH HISTORY — full-plan recompute R2

`SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2` recomputed complete point-in-time geometry for compressed candidates. SNDK could be repaired, but PLUME passed the same full-plan requirements and still remained `STOP_FIRST`, so full-plan geometry alone is not discriminative and is not promoted.

See [`docs/SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2.md`](docs/SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2.md).

### HOLD / RESEARCH HISTORY — READY direction-quality forensic V1

`SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1` froze 10 winner controls against 4 confirmed direction failures and evaluated 23 transparent pre-READY flags plus 15 single/pair rules. Five rules preserved all winners, but the best clean rule rejected only 1 of 4 direction failures. The resulting verdict is:

```text
NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
```

No direction blocker from V1 is promoted into canonical READY.

See [`docs/SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1.md`](docs/SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1.md).

### HOLD / RESEARCH HISTORY — THETA holdout + execution-failure taxonomy V1

Validated taxonomy evidence showed THETA was not caught by any of the five frozen zero-winner-damage Direction Quality V1 rules. All nine execution-taxonomy rows had earlier lower-timeframe timing evidence, so earlier timing alone was also non-discriminative. Direction-filter advancement is therefore HOLD while admission and execution attribution continue separately.

See [`docs/SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1.md`](docs/SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1.md).

### ACTIVE SHADOW / RESEARCH — fair admission scheduler shadow V1

`SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` addresses the newly confirmed admission-latency bottleneck without changing any trading gate. The current RC1 universe contract does not require legacy WATCH/ARMED, but its bounded ranking sorts WATCH/ARMED stage rank before movement. Under a 60-symbol cap this can become a de-facto admission dependency when the active universe is much larger than the budget.

The admission forensic observed 2,000 >=+4% mover episodes, 491 >=+12% mover episodes, and 229 >=+20% mover episodes. For the >=+20% cohort, 94 were first evaluated only after +4% and 13 had no V4 event; only 6 became V4 READY before +4%. These are episode-level diagnostics and overlapping episodes are not treated as independent trades.

The shadow keeps the existing `60 symbols / 5 minutes` budget, adds no Binance requests, creates no READY, and writes only research state under `/mnt/spot/ext/replay`. Fair slots are calculated from active universe pressure and a 75-minute forward coverage target; remaining slots preserve current priority ordering.

See [`docs/SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1.md`](docs/SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1.md).

### ACTIVE SHADOW / RESEARCH — Promotion Bottleneck Forensic V3

`SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3` isolates the next post-admission maturation questions without touching the running collector or active PAPER semantics.

The frozen forensic scope is:

```text
PRIMARY FALSE NEGATIVE = TUT / RED / LA / XAI
MIXED CONTROLS         = ACE / EDEN / GPS
ROOM CONTROL           = ONG
LATE-READY CONTROL     = OPN
```

H1 compares the current persistent-acceptance path, where structural pullback is frozen from the original generation higher-low, against a counterfactual that recomputes higher-low evidence on each closed 5M candle. H2 decomposes final trigger confirmation into higher-low, persistent acceptance, volume acceleration and local chase. The existing 4% room minimum, risk, support maturity, SMC, anti-chase and trigger thresholds are unchanged.

This tooling is forensic-only. A dynamic-HL acceptance does not create READY; the counterfactual still has to pass the unchanged generation evaluator and generation-rearm contract. Software PASS is not causal proof and no strategy change is authorized until exact-SHA VPS replay evidence is reviewed.

See [`docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md`](docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md).

The following remain unpromoted unless a later reviewed version explicitly promotes them:

- new hard `volume_ratio >= 1.5` admission;
- SUPPORT_15M-only hard preference;
- tighter chase thresholds beyond the validated RC1 contract;
- changed risk cap, RR threshold, or room threshold;
- adaptive target/profit-lock research as automatic execution management;
- 1m/3m EMA13 hold as a direct READY replacement;
- multi-generation fast entry as canonical READY policy;
- generation-anchored stop widening without full-plan recomputation;
- full-plan R2 as canonical READY policy;
- Direction Quality V1 candidate rules as canonical READY blockers;
- Execution Failure Taxonomy V1 as a strategy or execution policy;
- Fair Admission Scheduler Shadow V1 as the active paper scheduler;
- dynamic higher-low acceptance as active PAPER policy;
- final-trigger threshold changes from V3 forensic output;
- live-money execution.

Historical replay and same-cohort diagnostics are evidence inputs, not permission to silently change the active paper strategy.

## Evidence and limitations

The completed v3.3.35 168h operational acceptance observed 489/489 valid runs, but only 4 READY signals and only 2 terminal READY outcomes. That was operationally healthy but statistically insufficient to claim the desired trading edge.

The v3.3.35 false-negative audit found 42 high movers that reached ARMED before +4% but never became READY. The fixed V4 historical generation-rearm replay recovered 21/42, with 11 TP1-first and 10 stop-first outcomes (`52.381%`). This supported replacing the known-deficient paper decision semantics with V4 RC1 for new forward data, but it did **not** prove live-money readiness.

The validated Direction Quality V1 cohort had 10 TP1 winners versus 4 confirmed direction failures. Its best zero-winner-damage rule rejected only one direction failure. A later refresh matured THETA into a fifth confirmed direction failure, while SYN, MITO, and SNDKB completed the bounded post-stop window with only partial recovery. These are research labels, not new production gates.

The active RC1 cohort must be evaluated on its own forward evidence. Current promotion targets remain evaluation gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## System flow

```text
Binance Spot public market data
        ↓
V4 native discovery
        ↓
V4-owned high-mover tracker / journal
        ↓
WATCH / ARMED generation state
        ↓
fresh-generation rearm + room/risk/SMC/CVD/anti-chase revalidation
        ↓
canonical READY_SIGNAL for V4 PAPER
        ├── Telegram presentation adapter
        └── immutable paper freeze
                ↓
          settlement / outcome ledger
                ↓
          RC1 forward cohort report
                ↓
          entry timing forensic
                ↓
          RC2 timing V1 / multi-generation V2
                ↓
          generation-anchored invalidation forensic R1
                ↓
          full-plan recompute R2
                ↓
          READY direction-quality forensic V1
                ↓
          THETA holdout + execution-failure taxonomy V1
                ↓
          admission-latency forensic
                ↓
          fair-admission scheduler shadow V1
          ├── current top-60 simulation
          └── bounded fair + priority top-60 simulation
                ↓
          promotion bottleneck forensic V3
          ├── static original-HL vs dynamic-HL acceptance
          └── final-trigger component attribution
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the current ownership model.

## Current runtime verification

Verify the active RC1.1 runtime with:

```bash
bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/verify_spot_v4_rc1_1_paper_runtime.sh
```

Key invariants include:

```text
STRATEGY_VERSION_UNCHANGED=PASS
COHORT_CUTOVER_CONTINUITY=PASS
APP_SNAPSHOT_INTEGRITY=PASS
NO_OLD_RC1_DISCOVERY_CRON=PASS
NO_OLD_RC1_REARM_CRON=PASS
VERIFY_SINGLE_V4_RC1_1_OWNER=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
LIVE_TRADING_FALSE=PASS
BLOCK_LIVE_ORDER_TRUE=PASS
```

## Source / deployment discipline

Git is the source of truth. The active runtime executes a frozen Git archive, not mutable code from the Git workspace.

For reviewed deployments, use an exact branch + SHA and verify it before prepare/cutover. Do not use a blind `git pull` as the deployment contract.

```bash
git fetch origin
git checkout <reviewed-branch>
git reset --hard <exact-reviewed-sha>
git rev-parse HEAD
```

A successor strategy version must use a new reviewed runtime/cohort. A presentation-only hotfix may preserve the existing strategy cohort only when tests and cutover metadata explicitly prove `STRATEGY_CHANGE=NO` and `COHORT_RESET=NO`.

The forensic/replay branches are research tooling only. Checking them out in `/home/bottrade-spot-sync` does not change the frozen RC1.1 runtime.

## Operational documentation

Current operational and governance references:

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md)
- [`docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md`](docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md)
- [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md)
- [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md)
- [`RELEASE_MANIFEST.md`](RELEASE_MANIFEST.md)
- [`CHANGELOG.md`](CHANGELOG.md)

## VPS storage policy

Current Spot paths:

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       temporary staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
```

Read [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md) before deploy, cleanup, extraction, or backup work.

## Spot V4 signal planes

<!-- SPOT_V4_SIGNAL_PLANES_V1_SYNC_2026_09_09 -->

Spot V4 now defines separate producer contracts for research evidence and canonical READY output. `scripts/spot_v4_research_signal_feed_v1.py` exports research signals as `SIMULATE`-only with `execution_effect=NONE`; it never exports post-entry paper outcomes. The existing canonical READY adapter/model/schema/path remain unchanged for backward compatibility with Bottrade-execute. See `docs/SPOT_V4_SIGNAL_PLANES_V1.md`.

## Spot Opportunity Recall / Persistent Opportunity research

<!-- SPOT_OPPORTUNITY_RECALL_V1_SYNC_2026_09_09 -->

Spot V4 now has a research-only opportunity-recall contract and persistent-opportunity shadow engine. The research path preserves stable opportunity lineage across time/child generations while recomputing structure dynamically; for FAST/MEDIUM it treats 15M as primary structure, 5M as execution precision, and 1H as secondary confidence. It does not alter canonical READY, paper, Telegram execution routing, or live-order behavior. See `docs/SPOT_OPPORTUNITY_RECALL_PHASE1_RUNTIME_ACCEPTANCE_20260909.md` and `docs/SPOT_PERSISTENT_OPPORTUNITY_ENGINE_V1.md`.

