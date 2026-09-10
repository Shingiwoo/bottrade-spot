# SPOT V4 Current Architecture

## Status

```text
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
STRATEGY_COHORT       = 2026-08-13T08:08:14Z
```

The active runtime is a frozen Git snapshot. `/home/bottrade-spot-sync` is a mutable preparation/research workspace and is not the production source at runtime.

## Ownership model

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker / recent-discovery pool
        ↓
V4 bounded admission scheduler
        ↓
V4 generation evaluator
        ↓
WATCH / ARMED / BLOCKED CURRENT GENERATION
        ↓
fresh-generation rearm
        ↓
canonical V4 PAPER READY
        ├── Telegram presentation adapter
        └── immutable paper freeze
                 ↓
           settlement / cohort evidence
                 ↓
              research
```

Canonical owners:

| Domain | Owner |
|---|---|
| Discovery mutable state | V4 |
| Admission scheduler | V4 RC1 |
| WATCH / ARMED lifecycle | V4 |
| Generation/rearm qualification | V4 |
| Canonical paper READY | V4 |
| Paper candidate freeze | V4 |
| Settlement/outcome | V4 |
| Telegram delivery | V4 presentation adapter |
| Live Binance orders | NONE |

## Telegram presentation plane

The presentation plane is downstream of strategy state and upstream only of Telegram delivery. It is not part of qualification.

```text
V4 WATCH / ARMED event
        ↓
observation snapshot
        ↓
Telegram presentation adapter
        ↓
monitoring context formatter
        ↓
HM_EARLY_WATCH
        ↓
🚀 PEMANTAUAN AWAL
```

READY stays separate:

```text
V4 canonical READY
        ↓
existing canonical READY formatter
        ↓
HM_SMC_CONFIRMED
        ↓
🔥 SIAP ENTRY
```

## Telegram Monitoring Context V5

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
BASE_PRESENTATION     = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

V5 adds observational context to pre-READY messages only:

```text
DETECTION FACTS
  checkpoint_price
  first_discovered_at / checkpoint_at

CURRENT FACTS
  last_price
  last_forward_return_pct
  last_observed_at
  opportunity age

PRESENTATION CONTEXT
  lifecycle
  optional lane / strategy / profile
  optional CHoCH/BOS/trigger provenance
  human-readable wait reason
```

These namespaces must remain distinct from Telegram delivery metadata:

```text
MARKET DETECTION          != TELEGRAM FIRST SEND
CURRENT MARKET OBSERVATION!= TELEGRAM LAST EDIT
```

### No-invention rule

The presentation adapter may render causal structure only when the stage event contains the corresponding fields, either directly or through `structure_provenance`.

Recognized examples:

```text
first_choch_tf / first_choch_at
first_bos_tf   / first_bos_at
entry_trigger_tf / entry_trigger_type / entry_trigger_at
trigger_timeframe / trigger_source / trigger_at
```

If those fields are absent:

```text
Struktur causal: BELUM TERSEDIA
```

A generic structure score must never be converted into a synthetic CHoCH/BOS timestamp.

### Presentation lifecycle mapping

```text
V4_WATCH        -> STRUCTURE_FORMING
V4_ARMED        -> ENTRY_WINDOW_FORMING
V4_SHADOW_READY -> READY
```

This mapping is display-only and cannot promote a state.

## Telegram delivery state

The existing delivery engine remains unchanged in ownership and keeps:

- one editable canonical message per coin/topic/episode;
- `message_id`;
- `first_sent_at`;
- `last_edited_at`;
- material hash/deduplication;
- edit debounce;
- message/delivery history;
- close/archive behavior.

V5 presentation version is included in material identity so an existing eligible monitoring message can refresh once after presentation activation.

## Safety boundary

V5 explicitly preserves:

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

It must not alter discovery admission, generation/rearm rules, room threshold, invalidation/risk, reward:risk, SMC/CVD/freshness, anti-chase, READY creation, canonical entry/TP/SL geometry, paper settlement or live-order safety.

## Generation-scoped strategy semantics

A lineage may contain multiple structural generations:

```text
LINEAGE
  ├── GENERATION 1 -> blocked / terminal
  ├── GENERATION 2 -> fresh structure
  └── GENERATION 3 -> later fresh structure
```

Blockers and terminal outcomes are generation-scoped. Fresh generations recompute structure, room, support/invalidation, risk, SMC, freshness, CVD and anti-chase.

Identity hierarchy remains:

```text
lineage_id
  -> generation_id
       -> plan_snapshot_id
```

Telegram must not expose these internal IDs as user market facts.

## Active safety invariants

```text
MIN_ROOM_PCT        = 4.0
MIN_REWARD_RISK     = 2.0
LIVE_TRADING        = false
BLOCK_LIVE_ORDER    = true
```

Current research does not silently promote new thresholds, fast-entry replacements, stop widening, scheduler changes, dynamic-HL policy or live execution.

## Research market-overlay layer — Counter-BTC

`SPOT_V4_COUNTER_BTC_EXPANSION_OVERLAY_SHADOW_V1` is a research-only market/regime overlay and is **not deployed**.

Its ownership is deliberately narrower than Rise Profile or Entry Planner:

```text
Early Detection
      ↓
Exact Macro Context
      ↓
Strategy Matrix                 # thesis owner
      ↓
Rise Profile V1/V2/V3           # shape/persistence owner
      ↓
COUNTER_BTC_EXPANSION overlay   # regime/context only
      ↓
Entry Planner                   # entry policy + causal geometry owner
      ↓
RESEARCH SIGNAL                 # SIMULATE only
```

The overlay may attach:

```text
market_overlay=COUNTER_BTC_EXPANSION
counter_btc_subtype=ACTIVE_COUNTER_BTC_LEADER
# or
counter_btc_subtype=BTC_PULLBACK_CONTINUATION
```

It must not overwrite `primary_profile`, mutate a Strategy Matrix cell, select Entry Planner entry type, change canonical `MIN_ROOM_PCT=4.0`, manufacture CHoCH/BOS/reclaim provenance, or create READY.

The active Rise Profile chain remains authoritative. In particular, V3 preserves every non-`NO_EDGE_UNCLASSIFIED` V2 decision; Counter-BTC is not an alternate primary-profile precedence path.

Research artifacts from this overlay must obey Signal Planes V1:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

Historical/same-cohort MFE/MAE is evaluation-only. Prospective activation requires an exact reviewed SHA, a new activation watermark, no historical backfill and immutable outcome-free registrations.

## Research boundary

The following remain separate from active strategy semantics:

```text
ENTRY_TIMING_FORENSIC             = ACTIVE SHADOW / RESEARCH
RC2_FAST_ENTRY_V1                 = HOLD
RC2_MULTI_GENERATION_V2           = HOLD
ANCHORED_INVALIDATION_R1          = HOLD
FULL_PLAN_RECOMPUTE_R2            = HOLD
READY_DIRECTION_QUALITY_V1        = HOLD
EXECUTION_FAILURE_TAXONOMY_V1     = HOLD
FAIR_ADMISSION_SCHEDULER_SHADOW   = ACTIVE SHADOW / RESEARCH
PROMOTION_BOTTLENECK_FORENSIC_V3  = ACTIVE SHADOW / RESEARCH
COUNTER_BTC_EXPANSION_OVERLAY_V1  = ACTIVE SHADOW / RESEARCH CANDIDATE / NOT DEPLOYED
```

Telegram Monitoring Context V5 is not evidence of promotion for any research policy.

## Signal-plane boundary

```text
BOTTRADE-SPOT
  Signal Plan
    ├─ RESEARCH SIGNAL -> SIMULATE only
    └─ CANONICAL READY -> existing execution intake

BOTTRADE-EXECUTE
  execution policy/routing
    ├─ SIMULATE
    └─ SANDBOX -> Demo/Testnet

LIVE -> HARD BLOCK
```

V5 is a BOTTRADE-SPOT presentation concern and does not grant downstream execution permission. Counter-BTC remains strictly on the RESEARCH side of this boundary.

## Deployment / provenance rule

A presentation deployment requires reviewed exact Git SHA, targeted regression PASS, documentation sync PASS, runtime file/hash parity PASS, unchanged READY/safety regressions, retained deployment receipt and post-deploy presentation probe PASS.

A Counter-BTC prospective research activation is a separate change class. It must not be inferred from PR creation. If later activated, it requires exact-SHA research deployment evidence and its own forward cutover/watermark without resetting existing Rise Profile cohorts.

## Documentation ownership

Architecture/presentation/research changes must synchronize the applicable documents, including:

- `README.md`
- `CHANGELOG.md`
- `RELEASE_MANIFEST.md`
- `docs/ARCHITECTURE.md`
- `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`
- `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`
- `docs/SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1.md`

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
