# v3.3.15 Pandas/NumPy Timedelta Compatibility

## Failure

VPS verification used:

- Pandas 2.3.3
- NumPy 2.5.1
- `PYTHONWARNINGS=error::DeprecationWarning`

`pd.Timedelta("1min")` and related generic interval strings triggered
a NumPy generic-unit deprecation warning. Twelve historical replay tests
therefore failed before evaluating replay semantics.

## Fix

Historical trigger durations use exact integer nanoseconds:

- 1m: 60,000,000,000 ns
- 3m: 180,000,000,000 ns
- 5m: 300,000,000,000 ns
- 15m: 900,000,000,000 ns
- 1h: 3,600,000,000,000 ns

Conversion:

`pd.to_timedelta(duration_ns, unit="ns")`

No runtime module may contain `pd.Timedelta(`.

## Scope

This patch is compatibility-only. Trigger mappings, detection
checkpoint semantics, ordered replay outcomes, and acceptance criteria
remain unchanged from v3.3.14.
