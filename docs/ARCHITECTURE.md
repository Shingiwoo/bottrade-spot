# SPOT V4 Current Architecture

## Status

```text
ACTIVE_RUNTIME_PATCH = 4.0.0-rc1.1-paper
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

Current active runtime:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Frozen runtime source SHA:

```text
851e6ed825f59e2dd470e81956a220a84fe9269d
```

Strategy cohort clock:

```text
2026-08-13T08:08:14Z
```

Presentation-only patch clock:

```text
2026-08-13T09:53:46Z
```

## Ownership model

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker/journal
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
           settlement ledger
                 ↓
           cohort report
                 ↓
      read-only timing forensic
        ├── preserve winners
        ├── execution-failure candidates
        └── direction-failure candidates
                 ↓
      RC2 fast-entry replay V1
        └── latest-generation-only timing proved insufficient for repair controls
                 ↓
      RC2 multi-generation replay V2
        ├── all mature raw structural generations
        ├── confirmed-HL-before-trigger maturity gate
        ├── bounded 1m / 3m same-generation timing
        ├── full point-in-time geometry recompute
        └── winner-regression rejection gate
```

Canonical owners:

| Domain | Owner |
|---|---|
| Discovery mutable state | V4 |
| High-mover tracker / journal | V4 |
| WATCH / ARMED lifecycle | V4 |
| Generation/rearm qualification | V4 |
| Canonical paper READY | V4 |
| Paper candidate freeze | V4 |
| Settlement/outcome | V4 |
| Telegram trading messages | V4 presentation adapter |
| Timing forensic | Research tooling only |
| RC2 fast-entry replay V1 | Research tooling only |
| RC2 multi-generation replay V2 | Research tooling only |
| Live Binance orders | NONE |

v3.3.35 is no longer an active decision owner. Its runtime remains only for retained acceptance/history/rollback evidence while those files are still intentionally preserved.

## Discovery boundary

RC1 retains validated Spot discovery logic but runs it with fresh V4-owned mutable state. It does not bootstrap v3.3.35 lifecycle state or consume v3.3.35 canonical READY as qualification input.

The V4 rearm universe is intentionally broader than the old WATCH/ARMED promotion path: every recent V4-discovered lineage can be considered before the bounded API/symbol cap. Historical WATCH/ARMED timestamps may affect priority only; they are not an admission gate.

This separation directly addresses the v3.3.35 false-negative finding where many later high movers reached ARMED but never became READY.

## Generation-scoped strategy semantics

The core V4 correction is generation ownership rather than permanent symbol ownership.

A lineage may contain multiple structural generations:

```text
LINEAGE
  ├── GENERATION 1 -> blocked / terminal
  ├── GENERATION 2 -> fresh structure
  └── GENERATION 3 -> later fresh structure
```

A blocker or terminal outcome in an old generation is retained as history but does not permanently poison later generations.

Each fresh generation receives new point-in-time evaluation of:

- structural trigger / continuation acceptance;
- fresh base / higher low;
- EMA13 hold depth;
- current room geometry;
- mature support / invalidation geometry;
- risk / stop safety;
- SMC directional validity;
- CVD confirmation or current-generation recovery evidence;
- market-data freshness;
- anti-chase state.

Stable identities separate:

```text
lineage_id
  -> generation_id
       -> plan_snapshot_id
```

This prevents mutable plan details or a previous failure from being confused with the identity of a new structural opportunity.

## Safety invariants

The RC1 paper promotion did not authorize global relaxation of core safety:

```text
MIN_ROOM_PCT              = 4.0
EMA13_HOLD_MIN_BARS       = 4 where the continuation contract requires it
LIVE_TRADING              = false
BLOCK_LIVE_ORDER          = true
```

Current risk/stop, SMC, data freshness, anti-chase and CVD confirmation semantics remain fail-closed.

The following are not silently promoted:

- new hard volume-ratio thresholds;
- SUPPORT_15M-only hard preference;
- changed risk cap;
- changed RR threshold;
- changed room minimum;
- tighter chase policy based only on the same historical cohort;
- 1m/3m EMA13 hold as a direct READY replacement;
- multi-generation fast entry as canonical READY policy;
- market-intelligence as an unvalidated READY gate;
- live order access.

## Paper READY and settlement

A qualified V4 generation becomes canonical READY only for the V4 PAPER cohort.

The READY event is frozen before future outcome evidence. Frozen candidates and settlements are separate artifacts so the system cannot select a candidate using later TP/SL information.

The forward cohort evaluates the active version on its own post-cutover data rather than continuing to judge V4 using new decisions from the known-deficient v3.3.35 READY owner.

## RC1 entry timing forensic boundary

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` is downstream of the immutable freeze/settlement ledger and has `EXECUTION_EFFECT=NONE`.

Its job is to split RC1 evidence into successor-relevant classes without changing any historical outcome:

```text
TP1_FIRST
  -> KEEP_RC1_WINNER_PATH

STOP_FIRST + original frozen TP1 reached later
  -> REPAIR_LATE_OR_TIGHT_EXECUTION

STOP_FIRST + bounded post-stop window complete + weak recovery
  -> DIRECTION_FAILURE_CANDIDATE

open / ambiguous / no-fill / incomplete post-stop window
  -> no forced direction conclusion
```

This implements a preservation-first successor rule:

```text
keep correct RC1 behavior
repair only demonstrated execution/timing failures
block genuine direction failures before a successor READY
```

The direction-failure classification is hindsight evidence only. It cannot itself become a live/paper gate. A successor must discover pre-entry, point-in-time evidence that separates the bad-direction class before READY.

The forensic also probes rising EMA13 hold-4 confirmation on 1m, 3m, 5m and 15m between the latest usable V4 stage anchor and RC1 READY. A faster EMA probe is not sufficient for READY; full safety geometry must be recomputed at the earlier timestamp before any versioned strategy promotion.

Historical order-book/trade-flow microstructure is not reconstructed from candles. If `market-intelligence` is later used for timing, it must supply timestamped forward evidence rather than retroactively fabricated book/flow features.

See [`SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`](SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md).

## RC2 fast-entry replay V1 boundary

`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` tested the first bounded lower-timeframe timing design. It redetected raw structural generations from closed 5m/15m data, selected the **latest** mature trigger before each frozen RC1 READY, and then evaluated:

```text
FAST_1M_HOLD4_W15
FAST_3M_HOLD4_W30
FAST_EARLIEST_1M3M
```

Candidate geometry was rebuilt point-in-time using the existing research evaluator for breakout acceptance, volume acceleration, anti-chase, Spot S&R/room, execution support, structural invalidation, risk cap, SMC direction and plan completeness.

VPS validation passed documentation and regression gates, but neither repair control converted to `TP1_FIRST`. The SNDK/ROBO drill-down showed that the selected latest generation appeared only minutes before RC1 READY and therefore did not actually test the earlier opportunities identified by the forensic.

V1 is therefore retained as historical research evidence, not as a promotion candidate.

See [`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md`](SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md).

## RC2 multi-generation replay V2 boundary

`SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2` corrects the specific V1 candidate-scope limitation while keeping the same safety boundaries.

Instead of assuming the latest structural generation is the only valid timing anchor, V2 enumerates every mature raw structural generation inside the bounded pre-READY lookback:

```text
Generation 1
  confirmed higher-low <= trigger
Generation 2
  confirmed higher-low <= trigger
Generation 3
  confirmed higher-low <= trigger
...
```

For each mature generation V2 evaluates the same bounded lower-timeframe timing primitives against **that same generation**:

```text
FAST_1M_HOLD4_W15
  -> rising EMA13 hold4 on closed 1m bars
  -> <=15 minutes after generation trigger

FAST_3M_HOLD4_W30
  -> rising EMA13 hold4 on closed 3m bars
  -> <=30 minutes after generation trigger
```

A second point-in-time maturity gate requires:

```text
higher_low_confirmed_at <= generation_trigger_at <= fast_candidate_at
```

Any candidate failing that chronology is rejected before selection.

Every surviving candidate reuses the V1 point-in-time geometry evaluator; volume confirmation, room minimum, support/SL, mode risk cap, SMC direction and anti-chase are not globally loosened.

The combined V2 policy chooses the earliest **qualified** candidate across all mature generations and both timing policies using timestamp-only ordering. TP/SL outcome is recorded after selection for evaluation and is never used to choose a generation or candidate.

Winner preservation remains a hard research invariant:

```text
baseline RC1 = TP1_FIRST
V2 candidate takes over
V2 replay = STOP_FIRST
→ REJECT policy for successor design
```

Wrong-direction handling remains separate and requires future ex-ante evidence. Exact historical Market Intelligence microstructure is not fabricated.

See [`SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md`](SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md).

## Telegram presentation boundary

Strategy qualification and user-facing presentation are separate contracts.

RC1 originally introduced a presentation regression by hard-coding V4 debug/stage text into Telegram. RC1.1 corrected only the presentation layer while preserving the strategy cohort.

Current presentation adapter:

```text
screener_v33/spot_v4/telegram_presentation.py
```

Canonical presentation contract:

```text
INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1
```

Routes:

```text
V4 WATCH / ARMED -> HM_EARLY_WATCH -> 🚀 PEMANTAUAN AWAL
V4 READY         -> HM_SMC_CONFIRMED -> 🔥 SIAP ENTRY
SYSTEM           -> SYSTEM -> ⚙️ SISTEM
```

User-facing status meanings:

```text
🔵 MENUNGGU TRIGGER      = monitored, trigger not formed, no entry
🟠 MENUNGGU KONFIRMASI   = structure closer to valid, final confirmation pending, no entry
🔥 SIAP ENTRY            = canonical READY complete, PAPER eligible only
```

Internal generation IDs, version ownership and raw blockers stay in state/log/audit artifacts.

See [`SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Runtime immutability

The active runtime executes:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

which is a frozen Git archive snapshot. The mutable checkout `/home/bottrade-spot-sync` is used to prepare future versions but is not the active strategy code source.

Therefore:

- advancing Git HEAD does not silently mutate the active cohort;
- research tooling can read the frozen cohort without changing its owner;
- a strategy change requires a reviewed successor runtime/cohort;
- a presentation-only hotfix may preserve the same strategy cohort only when `STRATEGY_CHANGE=NO` and `COHORT_RESET=NO` are verified;
- failed cutovers/aborted evidence must be preserved rather than rewritten.

## Version evolution model

```text
active version N
      ↓
forward evidence identifies a specific defect
      ↓
forensic diagnosis
      ↓
source fix + tests + replay where appropriate + documentation
      ↓
preflight
      ↓
version N+1 cutover
      ↓
N becomes historical / rollback evidence
```

For the current timing work, the intended successor evaluation order is:

```text
1. retain RC1 TP1_FIRST controls
2. improve timing/geometry only for demonstrated execution failures
3. prevent direction-failure candidates from reaching READY using ex-ante evidence
4. preserve core safety gates
```

This is intentionally not an eternal shadow model. A sufficiently established structural correction becomes the next PAPER version so its own forward evidence can be evaluated.

Live-money promotion remains a separate gate and is not implied by paper-version replacement.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, and `RELEASE_MANIFEST.md` in the same branch/PR before deployment.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).