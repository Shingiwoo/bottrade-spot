# FRED Daily Historical Momentum for M9B — research-only

**Date:** 8 October 2026
**SOP basis:** SOP Weekly Macro BTC v1.3, `DATA MOMENTUM / CONSISTENCY`.

## What is added

The opt-in `--fred-cache-root` M9B preview now includes **descriptive
change across actual daily observations** from the validated FRED cache.
This is not a BTC direction forecast or trading signal.

Allowlisted series:
- `DGS2` / `DGS10` US Treasury yields, reported in percent annualized.
  Changes are **percentage points**, also shown as **basis points**.
  Never report a yield move as an ordinary price percent return.
- `DTWEXBGS` broad USD trade-weighted index, **NOT ICE DXY**.
  Differences reported in index points (optional ordinary % change).
- `DCOILWTICO` WTI crude spot daily, **NOT futures**.
  Differences in USD/barrel (optional % when the base is strictly positive).

Only the actual 1, 5, and 20 **observation-step** comparisons are calculated.
`5 observations` does **not** mean five calendar days or 5-minute
reaction bars. A 5-step change needs at least 6 real observations; a 20-step
change needs 21. Missing data produces `INSUFFICIENT_OBSERVATIONS`,
`change=null`, and `direction=UNDETERMINED`.

Checks: exact series identity and unit, daily-only classification,
unique strictly-descending dates, source-vintage cutoff, finite numeric
values, and alignment with original latest observation date.

## Provenance and authority

The momentum context is embedded in each FRED
`historical_macro_series.<series>.data.historical_momentum` as a
descriptor. Its source is the same SHA-256-verified immutable daily
cache; each historical series also contains that cache hash.

The read-only CLI preview displays only the 5-observation change and
direction, with no long raw price tables or API keys. The rest of M9B
remains non-ready if its independent market/technical/calendar sources
are missing; no automatic M9B publication, M1 baseline mutation, M7
revision, M3 reaction or READY/Telegram/execution authority is added.

FRED historical daily yields never satisfy M9F live intraday
US2Y/US10Y/DXY/oil evidence. `REACTION_AUTO=0` and
`WEEKLY_AUTO=0` remain unchanged.

## Source status

Unit tests use **simulated** 25-observation sequences and sparse
histories. No claims of real Oct 8 directional movements are made
without the operator read-only canary on the protected live FRED cache.

The operator probe stages the new pure momentum module together with
the existing isolated M9B/FRED modules from exact SHA, then prints only
its sanitized preview. The protected root cache itself is never changed.