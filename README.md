# Binance Spot Coin Screener — Current V4 RC1 Paper System

> **Paper research only.** Live Binance orders remain hard-blocked. Software tests and operational PASS results do not prove trading profitability.

## Current operational baseline

- runtime patch: `4.0.0-rc1.1-paper`;
- strategy version: `4.0.0-rc1-paper`;
- active runtime: `/home/coin_screener_v4_0_0_rc1_1`;
- mutable Git workspace: `/home/bottrade-spot-sync`;
- frozen runtime source SHA: `851e6ed825f59e2dd470e81956a220a84fe9269d`;
- strategy cohort cutover: `2026-08-13T08:08:14Z`;
- Telegram presentation cutover: `2026-08-13T09:53:46Z`;
- discovery / WATCH / ARMED / canonical PAPER READY / Telegram / settlement owner: V4;
- live order owner: none.

Canonical safety:

```dotenv
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
SPOT_V4_PAPER_OWNER=true
```

RC1.1 is presentation-only. It did not reset the RC1 strategy cohort and did not change discovery, generation/rearm, room, risk, RR, SMC, anti-chase, settlement, or live-order safety.

## Active PAPER semantics

The current V4 PAPER path includes:

- V4-native discovery state;
- generation-scoped blocker ownership;
- fresh-generation rearm after a prior blocked/terminal generation;
- fresh base / higher-low continuation acceptance;
- EMA13 hold where required by the current continuation contract;
- fresh room recomputation with minimum room preserved at 4%;
- current-generation support/invalidation, risk, RR, SMC, freshness, CVD and anti-chase validation;
- immutable pre-outcome freeze and V4-owned settlement.

Do not loosen safety gates solely to increase signal count.

## Telegram presentation contract

Canonical user-facing topics remain:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

Status meaning:

```text
🔵 MENUNGGU TRIGGER
Coin dipantau, trigger belum terbentuk, belum entry.

🟠 MENUNGGU KONFIRMASI
Struktur mendekati valid, konfirmasi akhir belum lengkap, belum entry.

🔥 SIAP ENTRY #<SIGNAL_ID>
Canonical READY lengkap dan eligible untuk PAPER TRADE; bukan izin live order.
```

Presentation contract: `INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1`.

See [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Latest RC1 forward evidence

Refresh on 2026-08-17:

```text
FROZEN / AUDITED                         = 27
TP1_FIRST                                = 10
STOP_FIRST                               = 17
CANONICAL_TP1_RATE_PCT                   = 37.037037
REPAIR_LATE_OR_TIGHT_EXECUTION           = 6
DIRECTION_FAILURE_CANDIDATE              = 4
UNRESOLVED_DIRECTION_OR_EXECUTION        = 7
FRAME_OR_SYMBOL_ERROR_COUNT              = 0
```

These are descriptive PAPER outcomes, not proof of the 65–80% quality target.

## Research status

### RC1 entry-timing forensic

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` preserves `TP1_FIRST` paths as controls and separates STOP cases for timing/geometry versus direction analysis. 1m/3m EMA evidence is diagnostic only and is not a direct READY replacement.

### RC2 fast-entry replay V1 — HOLD

Latest-generation 1m/3m timing did not convert the identified repair controls to `TP1_FIRST`. It remains research history only.

### RC2 multi-generation replay V2 — timing alone insufficient

Validated on the refreshed 27-signal cohort with zero winner-stop regression, but:

```text
FAST_1M_HOLD4_W15        REPAIR_CONVERTED_TO_TP1 = 0
FAST_3M_HOLD4_W30        REPAIR_CONVERTED_TO_TP1 = 0
FAST_MULTI_GEN_EARLIEST  REPAIR_CONVERTED_TO_TP1 = 0
```

Therefore no EMA V3 / direct fast-entry promotion is planned from this evidence.

### Generation-anchored invalidation V1 — structural diagnosis useful, promotion verdict superseded

V1 correctly separated:

```text
SNDK -> compressed stop candidate
ROBO -> valid structural stop followed by fresh rearm
```

On the 27-signal cohort it reported:

```text
COMPRESSED_STOP_COUNT               = 2
TIGHT_EXECUTION_REPAIR_CONFIRMED    = 1
VALID_STRUCTURAL_STOP_THEN_REARM    = 4
BASELINE_WINNER_COUNT               = 10
WINNER_REGRESSION_STOP_COUNT        = 0
```

However the apparent SNDK repair preserved the old TP1 while widening the stop and produced `RR_TP1=1.649566`; PLUME produced `RR_TP1=1.554913`. Both are below the existing canonical minimum RR of `2.0`.

The original V1 promotion verdict is therefore not admissible for a PAPER successor.

### Generation-anchored invalidation V1 R1 — RR-corrected research

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1` keeps the V1 point-in-time support selection and lifecycle classification but fails closed when the anchored stop causes:

```text
RR_TP1 < 2.0
```

It preserves baseline entry and baseline canonical TP1 for this forensic. If widening the stop makes the canonical target invalid by RR, the candidate becomes `COUNTERFACTUAL_NOT_READY`; it is not rescued by silently relaxing RR.

A later full-plan study may recompute target/room point-in-time, but that is a separate contract and must preserve room, risk, RR, SMC, freshness and anti-chase.

See [`docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

## Not promoted

```text
VOLUME_RATIO_GE_1_5_HARD_GATE        = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE     = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                      = HOLD / NOT PROMOTED
RR_THRESHOLD_CHANGE                  = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE                = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING           = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY             = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY                = HOLD
GENERATION_ANCHORED_INVALIDATION     = RESEARCH ONLY / RR-CORRECTED VALIDATION REQUIRED
MARKET_INTELLIGENCE_READY_GATE       = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                 = BLOCKED
```

Historical replay and same-cohort diagnostics are evidence inputs, not permission to silently change the active PAPER strategy.

## Live-promotion evaluation gates

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

These are evaluation gates, not guarantees.

## System flow

```text
Binance Spot public data
        ↓
V4 discovery
        ↓
WATCH / ARMED generation state
        ↓
fresh generation + room/risk/RR/SMC/CVD/anti-chase revalidation
        ↓
canonical V4 PAPER READY
        ├── Telegram adapter
        └── immutable paper freeze
                 ↓
           settlement ledger
                 ↓
           RC1 forward cohort
                 ↓
           timing / multi-generation research
                 ↓
           generation-anchored invalidation V1
                 ↓
           RR-corrected V1 R1
```

## Runtime verification

```bash
bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/verify_spot_v4_rc1_1_paper_runtime.sh
```

Key invariants include:

```text
STRATEGY_VERSION_UNCHANGED=PASS
COHORT_CUTOVER_CONTINUITY=PASS
APP_SNAPSHOT_INTEGRITY=PASS
VERIFY_SINGLE_V4_RC1_1_OWNER=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
LIVE_TRADING_FALSE=PASS
BLOCK_LIVE_ORDER_TRUE=PASS
```

## Source / deployment discipline

Git is the source of truth. The active runtime executes a frozen Git archive, not mutable code from `/home/bottrade-spot-sync`.

Use exact reviewed branch + SHA:

```bash
git fetch origin
git checkout <reviewed-branch>
git reset --hard <exact-reviewed-sha>
git rev-parse HEAD
```

Do not use blind `git pull` as the deployment contract.

Research branch checkout does not mutate the active RC1.1 runtime. A strategy change requires a separately reviewed successor runtime/cohort.

## VPS storage policy

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       temporary staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
```

Read [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md) before deploy, cleanup, extraction, or backup work.

## Documentation Definition of Done

Every material code/config/script/runtime change must update in the same branch:

- `CHANGELOG.md`;
- `README.md`;
- `RELEASE_MANIFEST.md`;
- `docs/ARCHITECTURE.md` when architecture/status is affected;
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md` when V4 promotion status is affected;
- the relevant domain document.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).