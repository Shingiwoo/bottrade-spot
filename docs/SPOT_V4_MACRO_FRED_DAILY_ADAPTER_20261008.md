# FRED Daily Macro Adapter — Oct 8, 2026

**Scope:** Git-only, operator-run key setup and one-time read-only canary.
**SOPs:** SOP Weekly Macro BTC v1.3, SOP Analisis Crypto v2.1.
**Production trading authority:** NONE.

## Purpose and data identity

Use FRED API **daily historical macro context only**:

| Series | Instrument | Units | Notes |
| --- | --- | --- | --- |
| DGS2 | US 2Y Treasury constant-maturity yield | percent | official daily yield, not 5m US2Y |
| DGS10 | US 10Y Treasury constant-maturity yield | percent | official daily yield, not 5m US10Y |
| DTWEXBGS | broad trade-weighted USD index | index | NOT ICE DXY |
| DCOILWTICO | spot WTI crude at Cushing | USD/barrel | NOT CL futures, may be delayed |

The adapter never substitutes DGS2/DGS10/DTWEXBGS/DCOILWTICO
for the M9F five-minute US2Y/US10Y/DXY/oil data requirements.
This maintains the M9F provider gate and `REACTION_AUTO=0`.

It reads the official `/fred/series/observations` JSON endpoint,
using an operator-supplied API key, exact series allowlist, a bounded
50-day query window, **FRED vintage dates** `realtime_start=realtime_end`
set to the observed US/Eastern day, and observation-date filters.
No publication timestamps are fabricated from daily dates.

Every source carries observation date, vintage date, actual retrieval
timestamp, status and daily calendar age. Missing `.` values, invalid
numbers, future dates or mismatched vintage fail closed; old series are
STALE. History can be mapped into M9B `historical_macro_series`
only. Data timestamp/freshness from the pull does not imply
a market-tick observation timestamp or permission for intraday signals.

## Safe secret handling

Key is **never** supplied in ChatGPT, Git, URLs in logs, stdout,
shell arguments or service flags. Interactive root-only
`deploy/weekly_macro_fred_daily/setup_secret.sh` stores it in
`/etc/bottrade-spot/secrets/fred_api_key` as root-owned mode 0600,
under a mode-0700 directory. It asks using hidden terminal input.
Existing key files are not overwritten. A separate read-only CLI
requires the path's permissions before using it.

**No FRED API key was available to the agent during source tests.**
Therefore network authentication and real values cannot be claimed PASS
until the operator runs the live read-only canary and shares **only its
sanitized status output**, never the secret.

## Root canary after exact Git merge

1. Fetch merge SHA to `/home/bottrade-spot-sync`.
2. Extract `deploy/weekly_macro_fred_daily/operator_canary.sh`
   using `git show EXACT_SHA:...`.
3. Run `sudo bash operator_canary.sh EXACT_SHA` in a real TTY.
4. Provide FRED API key when prompted (input hidden).
5. Read `DAILY_HISTORY_READY` and per-series timestamps or
   `WAIT_SOURCE` with reasons; do not treat it as live M9F status.

No runtime module is installed or integrated into the scheduled
weekly publisher by this task. Do not change the M1 frozen baseline,
M7 revision, BS scoring, signal authority or auto-reaction flag.

## Tests

Tests mock the API responses, including security/no-network defaults,
four daily series, market identities, New York vintage cutoff, missing
values, stale dates, as-of consistency, redaction and M9B historical
compatibility without upgrading DXY or intraday readiness.

**Next step:** once a real FRED read-only canary succeeds,
add an independently tested schedule for weekly historical macro
context refresh with strict source timestamps and unchanged
canonical baseline/revision. No new paid provider is required.