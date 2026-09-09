# Spot V4 Telegram Discovery Context Bridge V5.2

## Scope

V5.2 is presentation/observability only. It does not alter strategy qualification, READY policy, room thresholds, anti-chase, cohort state, paper execution, or live-order behavior.

## Problem observed from ZEC/USDT

A real Telegram snapshot at 2026-09-09 20:33 WIB showed `STRUCTURE_FORMING`, no causal structure, no room, and invalid support even though the discovery engine had already computed richer point-in-time SMC/support context in nearby scans.

Audit found that this was not safe to fix by removing `FRESH_SETUP_BULLISH_CHOCH_BOS_REQUIRED`: the pre-pump gate reads `setup_structure`, while `ready_direction_gate.fresh_bullish_choch_then_bos` may come from `internal_execution`. Those are intentionally different evidence channels.

## V5.2 behavior

For non-READY Telegram monitoring only, the formatter may read a bounded set of recent discovery runs and select the latest symbol snapshot whose `snapshot_as_of` is less than or equal to the Telegram `Update` timestamp.

From that causal snapshot it may display:

- fresh setup-structure CHoCH/BOS as 15M evidence;
- otherwise fresh internal-execution CHoCH/BOS as 5M evidence;
- pre-pump room percentage;
- support maturity result;
- a human wait reason derived from existing blockers such as `EXECUTION_READINESS_BELOW_MIN`, room blockers, or missing fresh setup structure.

Future discovery snapshots are ignored. Missing or malformed discovery data fails open to the prior V5.1 presentation.

## Safety invariants

- Strategy change: NO
- READY policy change: NO
- Qualification threshold change: NO
- Cohort reset: NO
- Paper execution change: NO
- Live-order change: NO
- Historical reconstruction: NO
- Outcome-based selection: NO

## ZEC interpretation

At the 20:33 WIB Telegram snapshot, only discovery evidence available at or before that timestamp may be displayed. A later 20:45 WIB `ARMED` discovery state must not be backfilled into the earlier 20:33 message. This is the core causal guard of V5.2.
