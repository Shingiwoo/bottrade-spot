# Spot V4 — P3 → P4 Timing Refresh V1 Deployment Verification

Date: 2026-09-16

Status: `DEPLOYED / CONTROLLED PASS / AUTONOMOUS PASS / FAIL-CLOSED`

## Source provenance

- Source PR: `#98`
- Source merge/deployed source SHA: `cc186ce0e5bc66236d0ed787cc4d4a471345bfc4`
- Runtime: `/home/coin_screener_v4_0_0_rc1_1`
- Cutover UTC: `2026-09-16T02:10:20Z`
- Backup: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy_backups/timing_refresh_v1_20260916T014130Z`
- No service restart was required.
- No additional timer was introduced.

## Root cause confirmed

Owner-route continuity restored a valid SYNUSDT route to P3, but P4 still waited for a timing-pair artifact because the legacy timing collector reads the old multi-strategy paper signal root rather than the current native signal union.

The affected forward identity was:

```text
symbol       = SYNUSDT
signal_id    = MSP-SO-b096cf78e3954de159ed1a37
detection_id = DET-6f8a4d6a7c9d89bf199dab01
cell         = FAST_MOMENTUM
lane         = FAST
strategy     = MOMENTUM
provenance   = 355691871f1c5db30255e95db7062238b4df84ff8dec9e51a32da298ca7c3e00
```

Before repair:

```text
P3 = PROVENANCE_GATE_PASS_SHADOW
P4 = P4_SHADOW_INTAKE_WAIT_TIMING_PAIR
```

A read-only pre-deploy probe through the pinned timing builder proved the native record already carried sufficient causal evidence:

```text
15m CHoCH = 2026-09-15T06:59:59.999000Z
15m BOS   = 2026-09-15T12:29:59.999000Z
5m BOS    = 2026-09-15T12:54:59.999000Z
alternative.state      = ENTRY_WINDOW_OPEN
candidate_entry_price  = 0.08099
timing_lead_seconds    ≈ 62.19
1h blocking            = false
```

No entry-timing threshold or strategy rule was changed.

## Deployed contract

FAST/MEDIUM remains:

```text
15M structure owner
→ 5M execution refinement
→ 1H secondary/non-blocking context
```

SWING remains delegated to the existing `SPOT_V4_SWING_TIMING_ADAPTER_V1` and is never sent through FAST/MEDIUM timing semantics.

Timing refresh exact-joins:

```text
signal_id
detection_id
symbol
lane
matrix_cell
strategy
provenance_sha256
```

The refresh writes only to:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_timing_refresh_v1
```

The legacy timing cohort remains separate. The SYN legacy timing pair remained absent after deployment.

## Runtime parity

Exact Git/runtime parity passed:

```text
base source
  Git blob     = 4f2dc928844261ec2d669de7d60764a1b78b7752
  runtime blob = 4f2dc928844261ec2d669de7d60764a1b78b7752
  SHA256       = 39aae750fc30cfac1c14526d45e9eda4612667400a0598377e266091527b6e1f

V1.1 wrapper
  Git blob     = 6c3e0c2e5b48913fff40becc082859f73c1edfd5
  runtime blob = 6c3e0c2e5b48913fff40becc082859f73c1edfd5
  SHA256       = 53e06354e02f8910ca3ee3319ca9c02f5c9f37994c4e89541ad51a878035548a

P4 run V1.3
  Git blob     = 2e3ecb12cd20ab350ce182badf3dc87c2d9ae28e
  runtime blob = 2e3ecb12cd20ab350ce182badf3dc87c2d9ae28e
  SHA256       = efac28e344213eedad664ecda2f4b889587c39ec57bb2cf6e42934d5d0eaab21
  mode         = 755
```

Pinned timing collector remained unchanged:

```text
4a633ec3ce1ab9f130b742d95d347086d49ae49a5777afb570e93866ad7ae4e4
```

## First controlled attempt

The first controlled V1.3 attempt aborted before cron cutover.

Cause:

```text
FileNotFoundError:
.../spot_v4_p3_p4_timing_refresh_v1/spot_v4_p3_p4_timing_refresh_v1.py
```

The base Git source had initially been staged as `observer.py`, while the V1.1 compatibility wrapper intentionally loads the base by its repository filename `spot_v4_p3_p4_timing_refresh_v1.py`.

Safety result:

```text
active cron remained run_v1_2.sh
P4 latest remained the old valid state
no READY/PAPER/LIVE mutation
```

The deployment layout was corrected without changing source logic, the exact base Git blob was revalidated, and the duplicate temporary filename/probe files were later removed.

## Controlled acceptance after layout correction

Second controlled run completed with return code `0`.

Timing refresh:

```text
model       = SPOT_V4_P3_P4_TIMING_REFRESH_V1_1
integrity   = PASS
route_count = 10
TIMING_REFRESH_ENTRY_WINDOW_OPEN = 1
UPSTREAM_BLOCKED                 = 9
```

SYN timing evidence:

```text
alternative_state      = ENTRY_WINDOW_OPEN
candidate_entry_at     = 2026-09-15T12:54:59.999000Z
candidate_entry_price  = 0.08099
candidate_entry_source = STRUCTURE_PROVENANCE_5M
```

P4 then moved from timing starvation to the next independent gate:

```text
state          = P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE
planner_source = SIGNAL_TIME_REFRESH_V1_2
planner reason = TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
```

This is the expected fail-closed result. Timing continuity was repaired without bypassing planner/risk evidence.

## Cron cutover

Only the existing P4 cron line was changed:

```text
*/5 * * * * /bin/sleep 90; /usr/bin/flock -n /tmp/spot-v4-p3-p4-shadow-intake-v1.lock /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/run_v1_3.sh >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/scheduler.log 2>&1 # SPOT_V4_P3_P4_SHADOW_INTAKE_V1
```

`crontab -n` validation passed before installation.

## Autonomous verification

The first independent V1.3 scheduler cycle after cutover produced:

```text
Timing Refresh  2026-09-16T02:16:34.596397Z  PASS
P4              2026-09-16T02:16:34.836259Z  PASS
```

P4 autonomous state:

```text
route_count = 10
P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE = 1
UPSTREAM_BLOCKED = 9
p4_reviewable_count = 0
ready_allowed = false
```

Downstream artifacts were then required to be newer than the autonomous P4 observation, not merely newer than the cron cutover:

```text
P4 Funnel   2026-09-16T02:16:42.115457Z  PASS
Acceptance  2026-09-16T02:16:52.126036Z  PASS / WAIT_SAMPLE
P12         2026-09-16T02:17:22.130500Z  PASS / WAIT_OR_SOFT_BLOCK
P13         2026-09-16T02:17:32.136520Z  PASS / WAIT_SAMPLE
```

Final safety state:

```text
canonical_ready_paper_count = 0
live_execution              = HARD_BLOCKED
BE authority                = NO_CHANGE
READY mutation              = false
PAPER execution mutation    = false
Telegram mutation           = false
LIVE order change           = false
```

## Deployment receipt

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.timing-refresh-v1.latest.txt
```

Receipt SHA256:

```text
4102c3b2f79f336960b9878d720a57b589383d5c2f95f3b30fd40ce6ca2fcc05
```

Receipt final status:

```text
FINAL_RUNTIME_STATUS=PASS_DEPLOYED_FAIL_CLOSED
```

## Safety conclusion

The repair changes orchestration continuity only.

```text
TIMING_POLICY_CHANGE=NO
P3_CAUSAL_PROVENANCE_RELAXATION=NO
PLANNER_GATE_RELAXATION=NO
COHORT_RESET=NO
WATERMARK_RESET=NO
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
BE_CHANGE=NO
```

The current forward sample proves the timing artifact can now follow the P3-native owner route causally. It does not support a win-rate, profit-factor, expectancy, or production-promotion conclusion.
