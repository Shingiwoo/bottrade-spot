# RELEASE MANIFEST — SPOT V4 RC1 Current Operational State

| Domain | Current state |
|---|---|
| Runtime patch | `4.0.0-rc1.1-paper` |
| Strategy version | `4.0.0-rc1-paper` |
| Active runtime | `/home/coin_screener_v4_0_0_rc1_1` |
| Frozen runtime source SHA | `851e6ed825f59e2dd470e81956a220a84fe9269d` |
| Strategy cohort cutover | `2026-08-13T08:08:14Z` |
| Presentation cutover | `2026-08-13T09:53:46Z` |
| Execution mode | Paper only |
| Live order access | Hard-blocked |
| Discovery owner | V4 |
| WATCH / ARMED owner | V4 |
| Canonical paper READY owner | V4 |
| Telegram owner | V4 |
| Settlement / cohort owner | V4 paper ledger |
| v3.3.35 new decision owner | Disabled / historical |
| Presentation contract | `INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1` |
| Presentation version | `HM_TELEGRAM_INDONESIAN_SIMPLE_V4` |
| Strict firewall | `HM_TELEGRAM_STRICT_SIMPLE_V5_R1` |
| Strategy change from RC1 to RC1.1 | No |
| Cohort reset from RC1 to RC1.1 | No |
| Entry timing forensic | `ACTIVE SHADOW / RESEARCH` |
| Entry timing forensic execution effect | `NONE` |
| RC2 fast-entry replay | `ACTIVE SHADOW / RESEARCH` |
| RC2 fast-entry replay execution effect | `NONE` |

## Active paper strategy

`4.0.0-rc1-paper` is the active paper strategy family. Its material V4 correction is generation-scoped continuation/rearm semantics:

- V4-native discovery state;
- no v3.3.35 canonical READY dependency;
- recent V4 discoveries admitted to the bounded V4 rearm universe without requiring legacy WATCH/ARMED promotion;
- stable lineage/generation/plan identities;
- prior blocked generation does not permanently poison a fresh generation;
- fresh continuation/base/higher-low and EMA13 acceptance;
- fresh room recomputation while preserving the 4% minimum;
- current risk/stop, SMC, CVD, freshness and anti-chase validation;
- immutable pre-outcome paper freeze and V4-owned settlement.

## Active presentation

RC1.1 is a presentation-only runtime patch. It restores the approved compact Indonesian Telegram contract:

```text
🚀 PEMANTAUAN AWAL
  🔵 MENUNGGU TRIGGER
  🟠 MENUNGGU KONFIRMASI

🔥 SIAP ENTRY #<SIGNAL_ID>

⚙️ SISTEM
```

`🔥 SIAP ENTRY` remains PAPER-only. Internal generation/version/debug text stays outside the user trading topic.

## ACTIVE SHADOW / RESEARCH — entry timing forensic

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` consumes the frozen RC1 paper cohort read-only and does not alter runtime ownership.

Seed evidence from the 2026-08-15 audit:

```text
FROZEN / FILLED         = 18
TP1_FIRST               = 6
STOP_FIRST              = 10
WINDOW_OPEN             = 2
RESOLVED TP1/STOP       = 16
CANONICAL TP1 RATE      = 37.5%
```

Research policy:

```text
TP1_FIRST
  -> KEEP_RC1_WINNER_PATH
  -> preserve as successor regression control

STOP_FIRST + original TP1 reached later
  -> REPAIR_LATE_OR_TIGHT_EXECUTION
  -> investigate earlier entry and invalidation geometry

STOP_FIRST + weak bounded recovery
  -> DIRECTION_FAILURE_CANDIDATE
  -> successor must find ex-ante rejection evidence before READY

WINDOW_OPEN / ambiguous / no-fill
  -> no forced direction conclusion
```

The forensic also checks 1m/3m/5m/15m rising EMA13 hold-4 timing before RC1 READY. These probes are diagnostic and are **not promoted** as READY semantics.

Exact historical market-intelligence order-book/trade-flow data is not invented from OHLCV. Any later microstructure confirmation must be captured point-in-time.

See [`docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`](docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md).

## ACTIVE SHADOW / RESEARCH — RC2 fast-entry candidate replay

`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` tests whether selected RC1 execution failures can be repaired without destroying already-correct RC1 winners.

Candidate policies:

```text
FAST_1M_HOLD4_W15
FAST_3M_HOLD4_W30
FAST_EARLIEST_1M3M
```

Lower-timeframe EMA hold is only a timing primitive. Every candidate is bound to the latest raw structural trigger before the frozen RC1 READY and then re-evaluated with the existing point-in-time Spot room, support, invalidation, risk, SMC and anti-chase geometry.

The successor-design rejection rule is explicit:

```text
fast path takes over an RC1 TP1_FIRST
and replay becomes STOP_FIRST
→ REJECT_FAST_POLICY_WINNER_REGRESSION
```

The two `REPAIR_LATE_OR_TIGHT_EXECUTION` signals from V1 are repair controls. Positive evidence requires ex-ante fast qualification and improved TP1/STOP ordering without outcome-based candidate selection.

This replay does not perform a strategy cutover and does not authorize canonical READY changes.

See [`docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md`](docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md).

## Not promoted / research only

The following are not active hard strategy changes unless a successor version explicitly promotes them:

```text
VOLUME_RATIO_GE_1_5_HARD_GATE      = HOLD / NOT PROMOTED
SUPPORT_15M_ONLY_HARD_PREFERENCE   = HOLD / NOT PROMOTED
RISK_CAP_CHANGE                    = HOLD / NOT PROMOTED
ROOM_THRESHOLD_CHANGE              = HOLD / NOT PROMOTED
CHASE_THRESHOLD_TIGHTENING         = HOLD / NOT PROMOTED
EMA13_1M_3M_DIRECT_READY           = HOLD / NOT PROMOTED
RC2_FAST_ENTRY_POLICY              = ACTIVE SHADOW / RESEARCH ONLY
MARKET_INTELLIGENCE_READY_GATE     = HOLD / NOT PROMOTED
ADAPTIVE_TARGET_EXECUTION_CHANGE   = HOLD / NOT PROMOTED
LIVE_ORDER_EXECUTION               = BLOCKED
```

Research modules and same-cohort diagnostics must not be described as active paper policy unless a versioned promotion explicitly changes that contract.

## Evidence warning

Historical evidence supporting the RC1 paper replacement improved recall but did not establish the target precision:

```text
v3.3.35 >=20% high movers                   = 66 symbols
ARMED before +4% but never READY            = 42
V4 historical recovered candidates          = 21
TP1_FIRST                                   = 11
STOP_FIRST                                  = 10
historical TP1 rate                          = 52.381%
frame / semantic mismatch                    = 0 in the replay
```

This evidence justified testing the structural correction as the next forward PAPER owner. It does not authorize live-money trading.

The active RC1 forward cohort must be evaluated independently. Current evaluation gates remain:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

The entry-timing forensic and RC2 replay may justify a narrow successor PAPER correction before those live-promotion thresholds are met, but only after tests and point-in-time replay show that the correction preserves good RC1 signals, repairs identified execution failures, and does not use future outcome in selection.

## Cutover chronology

Strategy cutover:

```text
2026-08-13T08:08:14Z
v3.3.35 new decision ownership -> disabled
V4 RC1 -> discovery / WATCH / ARMED / paper READY / Telegram / settlement owner
```

Presentation-only cutover:

```text
2026-08-13T09:53:46Z
runtime patch -> 4.0.0-rc1.1-paper
strategy      -> remains 4.0.0-rc1-paper
cohort clock  -> remains 2026-08-13T08:08:14Z
```

The timing-forensic and RC2 fast-entry replay branches do not perform a cutover and do not reset the cohort.

## Runtime / storage

Current protected Spot paths:

```text
/home/coin_screener_v4_0_0_rc1_1   ACTIVE frozen runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace
```

Use:

```text
/mnt/spot/ext      temporary staging/replay/tmp
/mnt/spot/backup   retained rollback/config/audit/release evidence
```

Timing-forensic and RC2 replay reports belong under `/mnt/spot/ext/replay` until an evidence artifact is intentionally retained.

## Documentation policy

Every material Spot repair or feature must update `CHANGELOG.md`, evaluate/update `README.md` and this release manifest, and synchronize all affected domain documentation in the same branch/PR before deployment.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).