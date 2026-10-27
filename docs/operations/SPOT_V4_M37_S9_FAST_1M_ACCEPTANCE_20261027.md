# M37 Sesi 9 — FAST 1m controlled activation and SWING 1W hold (27 October 2026)

Status: **FAST_1M_ACCEPTED_ON / SWING_1W_OFF / WAIT_NATURAL_EVIDENCE_SWING**.

## Prerequisite cadence gate

Stagger V2 natural heavy-Pure acceptance passed before FAST activation:
- Pure age 16.424962m -> heavy refresh;
- Fresh age 6.745938m -> remained SNAPSHOT_FRESH and did not heavy-refresh;
- full cycle 284.238s;
- Pure+Fresh collision did not recur.

## FAST 1m controlled activation

Existing release remained `8e5ad3e782005fdac351fb6912be377aabf8eb12`. Only the existing release-pin environment was changed:
- `SPOT_V4_FAST_1M_SHADOW_ENABLED=1`;
- `SPOT_V4_SWING_1W_SHADOW_ENABLED=0`.

Activation rollback receipt:
`/opt/bottrade-spot/rollback/m37-s9-fast1m-activate-20261027T030932Z`.

Natural exact FAST evidence:
- source model `SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1`;
- status `PASS_OBSERVATION_ONLY`;
- observed symbol `SOLVUSDT`;
- exact lane FAST;
- fetch_count=1;
- 1m observation status `WAIT_1M_MICRO_BREAKOUT`;
- closed bar cutoff causal;
- decision_authority=NONE;
- execution_effect=NONE;
- READY/PAPER/Telegram/BE/LIVE mutations all false;
- no observed 429/418.

M37 projected the same exact candidate as:
- timeframe 1m;
- `EXACT_CURRENT_OBSERVATIONAL`;
- availability AVAILABLE;
- `observation_only=true`;
- `ready_authority=false`;
- decision_authority NONE.

A subsequent steady FAST cycle completed success/0 in 144.161s. A later accepted steady cycle completed in 115.102s while FAST remained active.

The first FAST-enabled heavy cycle completed success/0 in 321.632s. Comparison with the prior heavy-Pure cycle showed the increase was dominated by Pure/M10 runtime variation; M19 performed only one 1m fetch. Historical heavy-path cadence debt remains separate and is not attributed to the observer.

## SWING 1W controlled attempt

SWING was temporarily configured ON after FAST acceptance, but there were zero exact SWING candidates. The first cycle after that configuration failed closed upstream in Fresh Rotation because the existing UDS `get_all_tickers()` call timed out; M08-M21 were skipped before the SWING observer could execute. This was not an observer failure.

Because the bounded session ended before a valid M19 SWING sample existed, SWING was restored to OFF for subsequent invocations:
- FAST 1m = 1;
- SWING 1W = 0.

The running writer was never killed.

SWING activation receipt retained:
`/opt/bottrade-spot/rollback/m37-s9-swing1w-activate-20261027T031852Z`.

## Current post-session state

At 2026-10-27T03:32:46Z:
- M19 contexts: 70;
- lanes: 69 NONE / 1 FAST / 0 SWING;
- FAST observation: PASS_OBSERVATION_ONLY, fetch_count=1, SOLVUSDT WAIT_1M_MICRO_BREAKOUT;
- M21 canonical_ready_current=4;
- M21 live_order_change=false;
- PAPER: 6 active signals / 1 active position / 104 terminal;
- timer active/enabled.

## Boundary

FAST 1m remains accepted ON in DEV observation-only mode.

SWING 1W remains OFF until exact SWING lane evidence exists. Do not manufacture a SWING candidate and do not weaken lane/readiness rules to obtain one.

G1B production attestation/governor remains a separate production-hardening concern and is not a DEV observer blocker.

Final: **FAST_1M_ACCEPTED_ON / SWING_1W_WAIT_NATURAL_EVIDENCE**.
