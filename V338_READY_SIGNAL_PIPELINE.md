# v3.3.8 READY_SIGNAL Pipeline

## Required state transition

WATCH_SETUP / WAIT_TRIGGER
-> fresh ticker and closed 15M revalidation
-> READY_SIGNAL | WAIT_TRIGGER | AVOID_CHASE | INVALIDATED

## READY_SIGNAL invariants

- entry_zone exists
- invalid_below exists and is below entry
- targets exist
- TP1 distance from revalidated entry is at least 4%
- R:R is at least 2
- closed 15M trigger is confirmed
- live execution price is not above entry-zone upper bound
- spread does not exceed the entire entry-zone width

## Freshness

The HTF snapshot remains point-in-time immutable. Entry status is
recalculated after the scan using a fresh ticker snapshot and the latest
closed 15M candle. Therefore stale READY_CANDIDATE rows cannot be treated
as executable READY_SIGNAL without revalidation.
