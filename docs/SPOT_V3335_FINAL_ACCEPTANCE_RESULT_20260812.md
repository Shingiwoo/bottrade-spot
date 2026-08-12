# SPOT v3.3.35 final 168h acceptance result

Status: operational acceptance **PASS**. Quality evidence remains descriptive because the READY sample is too small for promotion decisions.

Validated on VPS against Git checkout `0c2600ae93f51b1cb83d22fae8cc88de7dda5832`.

## Validation

```text
targeted final-audit tests = 5 passed
full repository regression = 608 passed

OPERATIONAL_ACCEPTANCE_STATUS=PASS
SHADOW_STARTED_AT=2026-08-05T09:47:24.123574+00:00
SHADOW_DEADLINE=2026-08-12T09:47:24.123574+00:00
WINDOW_HOURS=168.0
DEADLINE_PASSED=True
RUN_COUNT=489
VALID_RUN_COUNT=489
EXIT_CODE_COUNTS={"0":489}
POST_DEADLINE_RUN_START_COUNT=0
PRE_WINDOW_RUN_START_COUNT=0
HISTORICAL_READY_IGNORED=0
RUN_GAP_MAX_MINUTES=25.248278
RUN_GAP_MEDIAN_MINUTES=20.28965
RUN_GAP_P95_MINUTES=23.094069
VIOLATIONS=[]
PRODUCTION_GATE_CHANGE=NO
```

The final run started 2.417365 minutes before the deadline and completed 3.28942 minutes after the deadline. This is accepted because the run started inside the frozen 168h window and the acceptance loop checks the deadline after the in-flight scan completes.

## READY outcomes

```text
CURRENT_WINDOW_READY_TOTAL=4
TARGET_FIRST=1
STOP_FIRST=1
FILLED_NO_EVENT=2
TERMINAL_READY_COUNT=2
TERMINAL_TP1_RATE_PCT=50.0
ALL_READY_TP1_RATE_PCT=25.0
QUALITY_EVIDENCE_STATUS=DESCRIPTIVE_ONLY_INSUFFICIENT_SAMPLE
```

READY rows:

```text
ACTUSDT  PRE_PUMP_STRUCTURE_ARMED  TARGET_FIRST
BNBUSDT  PUMP_SQUEEZE              FILLED_NO_EVENT
CRVUSDT  BREAKOUT                  FILLED_NO_EVENT
FORMUSDT INITIAL_IMPULSE_15M       STOP_FIRST / STOP_CONTINUED_DOWN
```

These four observations do not establish the target 60–70% TP1 quality level and must not be used to relax or promote production gates.

## Service retirement

After the final verifier passed, `coin-screener-shadow3335.service` was disabled and remained inactive:

```text
is-enabled = disabled
is-active  = inactive
```

The acceptance root is now frozen evidence. Do not restart the seven-day acceptance service and do not use it as the continuous producer for the P4 forward cohort.

## Next operational steps

1. Inventory the acceptance root read-only before deleting anything.
2. Create a compact, checksummed retained evidence bundle.
3. Establish a separate continuous forward READY producer for P4.
4. Only after the producer transition and evidence verification, prune transient `run_*` directories/logs under the completed acceptance root.
5. Keep P4 frozen/settlement state immutable and separate from acceptance cleanup.

No strategy, READY, room, SMC, chase, risk, target, executor, or Telegram production contract changed as part of this acceptance closeout.
