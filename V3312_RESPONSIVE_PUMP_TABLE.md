# v3.3.12 Responsive Pump Table

## Defect

The Pump Watch terminal table contained 15–16 columns. Standard SSH
terminals wrapped each record into multiple physical lines, separating
OBV, Trigger, TP1, and warning values from their symbol.

A second defect was found in the FINALIZING progress path:
`_write_stream_progress()` was called without `scan_metrics`. The error
occurred in a background test thread and the old test did not propagate
the exception.

## Resolution

Default compact output:

1. Pump Watch — Trade Plan
   - Symbol, Lane, Status, Price, Chg24, Score, Trigger, TP1, Warn
2. Pump Watch — Market Context
   - Symbol, Struct4H, CVD, BBW, OBV, From52w, NewLow

Terminal width <= 94 columns uses stacked cards.

Full legacy output remains available through:

`--pump-table-mode full`

## Acceptance

- compact table lines fit within 130 columns;
- narrow mode is selected at 80 columns;
- FINALIZING progress completes without TypeError;
- background thread exceptions fail the unit test.
