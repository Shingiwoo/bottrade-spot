# Binance Spot Coin Screener — Current V4 RC1 Paper System

> **Paper research only.** Live Binance orders remain hard-blocked. Software tests and operational PASS results do not prove trading profitability.

## Current operational baseline

```text
ACTIVE_STRATEGY        = 4.0.0-rc1-paper
ACTIVE_RUNTIME         = /home/coin_screener_v4_0_0_rc1_1
STRATEGY_COHORT_CUTOVER= 2026-08-13T08:08:14Z
EXECUTION_MODE         = PAPER_ONLY
LIVE_TRADING           = false
BLOCK_LIVE_ORDER       = true
```

Git is the source of truth; the active runtime is a frozen snapshot. Advancing a Git branch does not mutate the running runtime. Deployment must use an exact reviewed SHA with runtime hash parity and a retained deployment receipt.

## Active PAPER ownership

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker / admission
        ↓
V4 generation / rearm
        ↓
WATCH / ARMED / BLOCKED
        ↓
canonical V4 PAPER READY
        ├── Telegram presentation
        └── immutable paper freeze
                 ↓
           settlement / cohort evidence
```

The active PAPER strategy preserves generation-scoped blockers, fresh-generation rearm, room/risk/SMC/CVD/freshness/anti-chase validation and canonical READY ownership. Do not loosen safety gates solely to increase signal count.

## Strategy Matrix partial-promotion pipeline

P1/P2 are merged and P3 is deployed as a research-only gate:

```text
P1 Promotion Registry       = PASS
P2 Strategy Arbitrator      = PASS
P2.1 Git ↔ runtime parity   = PASS
P2.2 autonomous observer    = PASS
P2.3 deployment receipt     = PASS
P2.4 PR / merge main        = PASS — PR #16 / 0cba6211ab3e9d41246b28969078c38db53d5691
P3 Causal Provenance Gate   = DEPLOYED REPAIR / FORWARD ACCEPTANCE PENDING
P4 Entry Timing + Planner   = BLOCKED FROM PROD AUTHORITY UNTIL P3 FORWARD PASS
P9 Partial PROD Cutover     = HOLD
```

`SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1` remains outcome-blind, `EXECUTION_EFFECT=NONE`, and `READY_ALLOWED=false`. Same-family multi-lane conflicts and multiple strategy-family conflicts fail closed.

P3 requires native forward evidence for:

```text
first_choch_tf / at / price
first_bos_tf   / at / price
entry_trigger_tf / type / at
```

and enforces:

```text
CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION
```

The upstream serializer `SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` is now schema `1.1.0`. It freezes the already-causal caller trigger/acceptance timestamp as `entry_trigger_at` when no explicit timestamp is supplied and records `entry_trigger_at_source`; it never reconstructs trigger evidence from future candles or paper outcomes. Legacy frozen signals are not backfilled.

Exact P3 runtime evidence:

```text
SERIALIZER_GIT_BLOB=946436bb75b9ea80a6f6bef6605d122d3ac32d50
GATE_GIT_BLOB=3f3d50fb7b2d1bb48f545e1f0744012332b09531
GIT_RUNTIME_BLOB_PARITY=PASS
TARGETED_ASSERTIONS=21_PASS
EXISTING_AND_INTEGRATION_DIRECT_TESTS=14_PASS
POST_DEPLOY_PAPER_ERROR_COUNT=0
P3_SOURCE_INTEGRITY=PASS
P3_READY_ALLOWED=false
P3_EXECUTION_EFFECT=NONE
```

See `docs/SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1.md`, `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md`, and `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1_DEPLOY_20260910.md`.

## ACTIVE PRESENTATION — Telegram Monitoring Context V5

The approved presentation successor is:

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

Canonical topics remain unchanged:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

### PEMANTAUAN AWAL V5

V5 makes detection timing explicit instead of showing only a price:

```text
🚀 PEMANTAUAN AWAL

$COIN/USDT
Status: 🔵 MENUNGGU TRIGGER
# or: 🟠 MENUNGGU KONFIRMASI

📍 DETEKSI AWAL
Harga : <first/checkpoint price>
Waktu : <first detection time in WIB>

📊 KONDISI SEKARANG
Harga : <latest observed price>
Move  : <move from detection>
Umur  : <opportunity age>
Update: <latest observation time in WIB>

🔎 SETUP
Lifecycle: <presentation lifecycle>
Lane     : <when available>
Strategy : <when available>
Profile  : <when available>

Struktur:
CHoCH / BOS / Trigger + TF + time, only when causally present
# otherwise:
Struktur causal: BELUM TERSEDIA

Signal entry: BELUM
⚠️ Pemantauan, bukan signal entry.
```

The presentation distinguishes immutable market detection facts from mutable current observation facts and from Telegram delivery timestamps. Causal structure is never invented; missing provenance renders `BELUM TERSEDIA`.

### SIAP ENTRY remains unchanged

`🔥 SIAP ENTRY` remains canonical READY only and retains the existing execution geometry contract:

```text
Entry
Invalid / SL
TP1..TPn
Risk
R:R TP1
Trigger TF
Trigger
Trigger closed
Status: ✅ READY
Mode: PAPER TRADE
```

V5 does not create READY and does not change strategy/risk/execution semantics.

Safety declaration:

```text
STRATEGY_CHANGE         = NO
READY_POLICY_CHANGE     = NO
COHORT_RESET            = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE       = NO
PAPER_SETTLEMENT_CHANGE = NO
LIVE_ORDER_CHANGE       = NO
```

See `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`.

## Telegram delivery behavior

Delivery remains one editable canonical message per coin/topic/episode. Material changes edit the same message where Telegram permits it. Existing message ID, first-send/edit timestamps, deduplication, debounce and delivery history stay operational metadata.

## Active research / not promoted

```text
RC1_ENTRY_TIMING_FORENSIC                   = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1                    = HOLD
RC2_MULTI_GENERATION_REPLAY_V2              = HOLD
GENERATION_ANCHORED_INVALIDATION_R1         = HOLD
FULL_PLAN_RECOMPUTE_R2                      = HOLD
READY_DIRECTION_QUALITY_V1                  = HOLD
EXECUTION_FAILURE_TAXONOMY_V1               = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW_V1          = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3            = ACTIVE SHADOW / RESEARCH
STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1     = DEPLOYED RESEARCH OBSERVER
CAUSAL_PROVENANCE_GATE_V1                   = DEPLOYED / FORWARD ACCEPTANCE PENDING
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY         = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                        = BLOCKED
```

Historical replay and same-cohort diagnostics are evidence inputs, not permission to silently change the active PAPER strategy.

## Current evaluation discipline

Live-money evaluation goals remain evidence gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## Spot V4 signal planes

```text
BOTTRADE-SPOT
  Signal Plan
    ├─ RESEARCH SIGNAL  -> SIMULATE only
    └─ CANONICAL READY  -> existing execution intake contract

BOTTRADE-EXECUTE
  policy/routing owner
    ├─ SIMULATE
    └─ SANDBOX -> BINANCE_DEMO | BINANCE_TESTNET

LIVE -> HARD BLOCK
```

The producer owns signal geometry/eligibility; final exchange execution permission remains downstream. P3 only grants downstream **shadow review eligibility**, never order permission.

See `docs/SPOT_V4_SIGNAL_PLANES_V1.md`.

## Runtime / deployment discipline

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     rollback history
/home/coin_screener_v3_3_35_package historical evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
```

Never use a blind `git pull` as the deployment contract. Use reviewed source, verify file/runtime hash parity, retain backup and deployment receipt, and preserve the strategy cohort for observability-only changes.

## Documentation and governance

Current operational references:

- `RELEASE_MANIFEST.md`
- `CHANGELOG.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.md`
- `docs/SPOT_V4_CAUSAL_PROVENANCE_GATE_V1_DEPLOY_20260910.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/DOCUMENTATION_SYNC_POLICY.md`
- `docs/SPOT_STORAGE_LAYOUT_V1.md`

A material change is complete only when implementation, regression tests, synchronized documentation, exact source SHA and operational deployment evidence agree.
