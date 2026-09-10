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

Current V4 ownership remains:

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

The active PAPER strategy preserves generation-scoped blockers, fresh-generation rearm, room/risk/SMC/CVD/freshness/anti-chase validation and canonical READY ownership.

Do not loosen safety gates solely to increase signal count.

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

The presentation distinguishes immutable market detection facts from mutable current observation facts and from Telegram delivery timestamps.

Causal structure is **never invented**. If CHoCH/BOS/trigger provenance is not present in the stage event, Telegram says it is unavailable instead of synthesizing a structure event from a score.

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

See [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Telegram delivery behavior

Delivery remains one editable canonical message per coin/topic/episode. Material changes edit the same message where Telegram permits it. Existing message ID, first-send/edit timestamps, deduplication, debounce and delivery history stay operational metadata.

V5 presentation version is part of material identity so an already-active eligible message can be refreshed once after cutover without changing strategy state.

Internal generation IDs, runtime-version diagnostics and raw debug blockers remain outside the user trading topic.

## Active research / not promoted

Current research state remains separate from the V5 presentation change:

```text
RC1_ENTRY_TIMING_FORENSIC            = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_REPLAY_V1             = HOLD
RC2_MULTI_GENERATION_REPLAY_V2       = HOLD
GENERATION_ANCHORED_INVALIDATION_R1  = HOLD
FULL_PLAN_RECOMPUTE_R2               = HOLD
READY_DIRECTION_QUALITY_V1           = HOLD
EXECUTION_FAILURE_TAXONOMY_V1        = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW_V1   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3     = ACTIVE SHADOW / RESEARCH
COUNTER_BTC_EXPANSION_OVERLAY_V1     = ACTIVE SHADOW / RESEARCH CANDIDATE / NOT DEPLOYED
DYNAMIC_HL_ACCEPTANCE_ACTIVE_POLICY  = HOLD / NOT PROMOTED
FINAL_TRIGGER_THRESHOLD_CHANGE       = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION                 = BLOCKED
```

`COUNTER_BTC_EXPANSION_OVERLAY_V1` is a market/regime overlay only. It preserves the existing Strategy Matrix cell, preserves Rise Profile `primary_profile`, and leaves entry selection to Entry Planner. Its two prospective context subtypes are `ACTIVE_COUNTER_BTC_LEADER` and `BTC_PULLBACK_CONTINUATION`. It is restricted to the RESEARCH signal plane and SIMULATE eligibility; it cannot create canonical READY.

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

Spot V4 keeps research evidence and canonical READY as separate producer contracts:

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

The producer owns signal geometry/eligibility; final exchange execution permission remains downstream. V5 Telegram presentation does not alter this boundary.

Counter-BTC research follows the same boundary:

```text
existing Strategy Matrix
        +
existing Rise Profile primary_profile
        +
COUNTER_BTC_EXPANSION market overlay
        ↓
existing Entry Planner / causal geometry
        ↓
RESEARCH SIGNAL -> SIMULATE only
```

See [`docs/SPOT_V4_SIGNAL_PLANES_V1.md`](docs/SPOT_V4_SIGNAL_PLANES_V1.md) and [`docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md`](docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md).

## Runtime / deployment discipline

Current paths:

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     rollback history
/home/coin_screener_v3_3_35_package historical evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
```

A presentation-only deployment may preserve the existing strategy cohort only when tests and deployment evidence explicitly prove:

```text
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
```

Never use a blind `git pull` as the deployment contract. Use the reviewed exact SHA, verify file/runtime hash parity, and retain a deployment receipt.

Counter-BTC overlay source changes do not mutate the frozen runtime. Prospective activation, if later approved, requires its own exact reviewed SHA, immutable activation watermark, forward-only registrations, regression/doc-sync PASS and retained evidence. It must not reset or backfill existing Rise Profile cohorts.

## Documentation and governance

Current operational references:

- [`RELEASE_MANIFEST.md`](RELEASE_MANIFEST.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/SPOT_V4_0_0_UPGRADE_PLAN.md`](docs/SPOT_V4_0_0_UPGRADE_PLAN.md)
- [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md)
- [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md)
- [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md)
- [`docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md`](docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md)

A material change is complete only when implementation, regression tests, synchronized documentation, exact source SHA and operational deployment evidence agree.
