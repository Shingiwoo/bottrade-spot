# Spot V4 — P3 → P4 Timing Refresh V1

Status: **DEPLOYED / CONTROLLED PASS / AUTONOMOUS PASS** on shadow/research only. LIVE remains hard-blocked.

## Problem

P3 owner-route continuity can now surface a valid current route from the native signal union even when the legacy paper collector no longer contains that signal. The existing Entry Timing Paired Shadow collector still scans the legacy `spot_v4_multi_strategy_paper_v1/signals` root. Therefore a valid P3 route can reach P4 without the exact timing-pair artifact that P4 requires.

Observed forward case:

```text
symbol       = SYNUSDT
signal_id    = MSP-SO-b096cf78e3954de159ed1a37
detection_id = DET-6f8a4d6a7c9d89bf199dab01
P3 state     = PROVENANCE_GATE_PASS_SHADOW
P4 state     = P4_SHADOW_INTAKE_WAIT_TIMING_PAIR
```

The native signal already contains causal 15m CHoCH → BOS and a later 5m BOS. A read-only probe of the existing pinned timing builder produces `ENTRY_WINDOW_OPEN`; 1h remains absent and non-blocking, as required by the existing FAST contract.

## Repair boundary

This repair does **not** change entry-timing semantics.

The existing timing policy remains:

```text
FAST/MEDIUM:
15M structure owner
→ 5M execution refinement
→ 1H context secondary / non-blocking
```

The repair only restores orchestration continuity:

```text
P3 P4-eligible route
→ exact current native-signal-union record
→ pinned Entry Timing Paired Shadow builder
→ dedicated P3/P4 timing refresh root
→ existing P4 Bridge V1.2
```

## Exact identity contract

A refresh artifact is accepted only when all of the following match the P3 route:

```text
signal_id
detection_id
symbol
primary_lane
primary_cell
primary_strategy
provenance_sha256
```

The native structure provenance model must remain `SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1`.

Any identity or provenance mismatch is a fail-closed integrity rejection.

## Dedicated refresh state

The repair never writes into the legacy timing cohort:

```text
research/spot_v4_entry_timing_paired_shadow_v1
```

It writes only into:

```text
research/spot_v4_p3_p4_timing_refresh_v1
```

Each exact `(detection_id, signal_id, provenance_sha256)` observation is stored as an immutable `pair_attempts` artifact. `pairs/<signal_id>.json` is the current exact read view consumed by P4.

If the pinned timing engine has insufficient causal evidence, the refresh can write that explicit non-open state. P4 then remains `P4_SHADOW_INTAKE_WAIT_TIMING_EVIDENCE`; no READY is manufactured.

## Runtime dependency pin

The deployed timing collector is intentionally runtime-pinned and is used only as the existing timing-policy implementation.

Expected SHA256:

```text
app/scripts/spot_v4_entry_timing_paired_shadow_v1.py
4a633ec3ce1ab9f130b742d95d347086d49ae49a5777afb570e93866ad7ae4e4
```

The refresh observer fails closed if that runtime dependency changes.

## Scheduler integration

`research/spot_v4_p3_p4_shadow_intake_run_v1_3.sh` preserves the current single P4 cadence:

1. Planner Refresh V1.2;
2. P3-bound Timing Refresh V1;
3. existing P4 Bridge V1.2.

No additional timer is introduced.

## Safety contract

```text
EXECUTION_EFFECT                     = NONE
PRODUCTION_MUTATION                  = false
STRATEGY_MUTATION                    = false
READY_MUTATION                       = false
PAPER_EXECUTION_MUTATION             = false
TELEGRAM_MUTATION                    = false
LIVE_ORDER_CHANGE                    = false
HISTORICAL_STRUCTURE_RECONSTRUCTION = false
MARKET_FETCH                         = false
EXISTING_TIMING_COHORT_MUTATION      = false
```

P4 remains a shadow intake. Final qualification, final signal contract and BE authority are unchanged.

## Binance Spot reference

The current Binance Spot market-data contract still supports `5m`, `15m` and `1h` for `GET /api/v3/klines`. This repair does not call Binance and does not change candle-close, exchange-filter, sizing or execution logic.

## Deployment result — 2026-09-16

Source PR `#98` merged as:

```text
cc186ce0e5bc66236d0ed787cc4d4a471345bfc4
```

The active P4 cron now runs `run_v1_3.sh` on the existing five-minute cadence. No additional timer or service restart was introduced.

The forward SYN route now has an exact timing artifact:

```text
alternative.state       = ENTRY_WINDOW_OPEN
candidate_entry_at      = 2026-09-15T12:54:59.999000Z
candidate_entry_price   = 0.08099
candidate_entry_source  = STRUCTURE_PROVENANCE_5M
```

P4 therefore no longer waits for a timing pair. It now stops at the independent planner gate:

```text
P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE
TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
```

That is expected fail-closed behavior and proves the timing-continuity defect was removed without relaxing planner/risk admission.

Autonomous chain after cutover:

```text
Timing Refresh  2026-09-16T02:16:34.596397Z  PASS
P4              2026-09-16T02:16:34.836259Z  PASS
P4 Funnel       2026-09-16T02:16:42.115457Z  PASS
Acceptance      2026-09-16T02:16:52.126036Z  PASS / WAIT_SAMPLE
P12             2026-09-16T02:17:22.130500Z  PASS / WAIT_OR_SOFT_BLOCK
P13             2026-09-16T02:17:32.136520Z  PASS / WAIT_SAMPLE
canonical_ready_paper_count = 0
live_execution              = HARD_BLOCKED
BE authority                = NO_CHANGE
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.timing-refresh-v1.latest.txt
SHA256 4102c3b2f79f336960b9878d720a57b589383d5c2f95f3b30fd40ce6ca2fcc05
```

This deployment result is orchestration/causal-evidence validation only. It does not establish win rate, profit factor, expectancy, or production promotion.
