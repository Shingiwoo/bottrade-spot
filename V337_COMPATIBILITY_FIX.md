# v3.3.7 Compatibility Fix

## Root cause

`pd.Timedelta(hours=1)` and `pd.Timedelta(milliseconds=1)` emitted a
NumPy generic-timedelta deprecation warning on the VPS environment:

- Python 3.12
- Pandas 2.3.3
- NumPy 2.5.1

The validation command promoted that warning to an exception using
`PYTHONWARNINGS=error`.

## Resolution

Fixture close timestamps now use exact integer nanoseconds:

`close_time_ns = open_time_ns + interval_ns - 1_000_000`

Runtime replay uses `pd.to_timedelta(value, unit=...)` with an explicit
unit.

## Acceptance

- all unit tests pass with DeprecationWarning treated as error;
- MIRA FAST_RELOAD regressions execute instead of failing during fixture
  construction;
- historical MIRA acceptance remains mandatory through
  `scripts/verify_mira_pre_pump.sh`.
