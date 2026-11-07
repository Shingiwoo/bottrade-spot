# M9E Verified Calendar Overlay → M9B Source Preview (October 8, 2026)

## 8 Nov 2026 — DoL weekly claims and ADP NER Pulse first-party W46 evidence

Existing M9B source-only opt-in calendar preview now additionally accepts DoL first-party recurring Claims rule (12 Nov 08:30 ET) and ADP official 27 Oct press confirming **10 Nov weekly NER Pulse 08:15 ET**, distinct from ADP monthly report. Both project into M9B as **PARTIAL** source candidates, never M9E approved calendar or full inventory. Official ISM November 2026 Manufacturing/Services releases 2/4 Nov are outside W46 (external official publisher web review, native ISM direct source hash unavailable). Original raw DoL+ADP bytes can join existing BLS+BiQuote+ShowMyTrades immutable 0700/0600 source-only archive via `--free-evidence-archive`. 39/39 tests and temp-root five-source SHA parity PASS; producer-exact live W46 calendar = 5 rows, M9B calendar/consensus still PARTIAL and gate WAIT_SOURCE. See full handoff.


## 7 Nov 2026 ~23:25 WIB — BLS schedule source-only M9B pre-baseline bridge
Existing M9E approved overlay requires the **currently active M1 baseline and M7 revision** and whitelist only DoL/UM, so it cannot be misused to mark a future W46 calendar fully complete. Existing M9B opt-in source preview now reads the official BLS ICS via the existing agency parser, retains byte SHA256/captured_at, and projects its three Nov9–15 events **with `verification_status=PARTIAL` and `weekly_inventory_verified=false`** into M9B's pre-baseline source packet. BLS exact release clocks now match CPI/PPI aggregate forecast candidates, but do **not** validate market survey forecast or missing ISM/ADP/DoL inventory. Optional separate 0600 immutable Base64-encoded raw provider/BLS archive writes *only* to the M9B research child directory, without baseline/overlay mutation. 34/34 focused tests PASS; full week admission and automated weekly flow still OPEN. Receipt `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.


## 7 Nov 2026 — Official BLS ICS added to existing M9B primary source subset (not M9E approval)

Existing M9B official source-only primary probe was missing BLS CPI/PPI even when BLS had confirmed dates for W46. The existing `macro_m9b_primary_publisher_schedule_v1.py` can now fetch/parse `https://www.bls.gov/schedule/news_release/bls.ics`, strict first-party producer and exact ET clock via `America/New_York`, with source SHA256, bounded payload and fail closed for invalid/missing provider data. Existing `spot_v4_macro_m9b_primary_publisher_probe_v1.py --week-id ... --live` includes `bls_status` and discovery candidates. No M9E approval or source-packet publication. Read-only W46 live probe found CPI and Real Earnings 10 Nov 20:30 WIB, PPI 13 Nov 20:30 WIB; 22/22 targeted stdlib tests PASS. One initial HTTP403 showed availability is not guaranteed at every request; keep explicit WAIT on failure. Missing survey consensus and source-to-M9B promotion remain open. See M9B handoff runbook.


**Mode:** Git-first, read-only, no runtime or market-data publishing.
**SOP:** Weekly Macro BTC v1.3 + Analisis Crypto v2.1.

## What is and is not automatically updated

Existing **M9E event automation is HEALTHY** and processes already
approved, scheduled events. It does *not* discover every upcoming US
economic release automatically. On October 8 the validated active M9E
operator-approved overlay contained two high-importance US releases:
Oct 8 DOL Initial Jobless Claims and Oct 9 preliminary University of
Michigan Consumer Sentiment. No full-week calendar inventory was
available in that overlay. No third-party calendar subscription,
scraping or added HTTP polling was introduced.

The M9B bridge reads that **existing official-source overlay**, subject
to the frozen baseline + active M7 revision identity/hash chain. The
overlay itself is immutable and previously operator-approved. It has an
official source URL and verified schedule but **no actual, consensus, or
previous values**. Those remain null, never copied from unrelated M2
actual/event state. The M9B projection records:

- Approved event schedule and instant in UTC and WIB.
- Original official source URL; overlay SHA-256 as provenance.
- Operator approval timestamp, explicitly labelled *not the official
  publisher's exact first observed time*.
- `verification_status=PARTIAL` for M9B's entire weekly calendar
  section, even though each event's schedule was individually approved.
  This intentionally blocks a misleading claim that the complete
  seven-day economic calendar has been verified.

## Read-only M9B preview

New optional CLI flag:

`--calendar-overlay-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1`

It can be combined with the existing FRED daily history option:

`--fred-cache-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1`

The combination yields `M9B_FRED_CALENDAR_PREVIEW_READY` in memory,
showing individual source hashes, calendar event IDs, FRED four
historical series, 1/5/20-observation momentum and exact M9B missing
families. If overlay is absent, future, corrupt or tied to another
active baseline/week/revision, it fails closed as
`WAIT_CALENDAR_OVERLAY` or an explicit source validation error.

Crucially, preview status is **not M9B overall READY**.
`m9b_gate_status=WAIT_SOURCE` is expected until independently sourced
BTC, official/consensus events, cross-market (US2Y/US10Y/true DXY),
weekend inventory and other required SOP fields pass separate checks.

Preview flags refuse `--publish` and `--output` and perform no FRED
HTTP requests, file writes or actual/reaction inference. Legacy M9B
CLI (without flags) remains unchanged. No M1 baseline/M7 revision,
M3 reaction or trading system modification.

## Root-only operator canary

The existing
`deploy/weekly_macro_fred_daily/m9b_readonly_probe.sh` now stages
M9B/FRED/M9E code at **exact reviewed GitHub SHA** and reads both
root-protected state roots without copying secrets. It checks FRED
timer active and previous FRED cutover receipt, key macro feature flags,
baseline/revision SHA before and after, sanitized preview provenance,
no automatic publication, and calendar
`CALENDAR_WEEK_INVENTORY=UNVERIFIED`.

Expected:
`FINAL_STATUS=PASS_M9B_FRED_M9E_CALENDAR_READ_ONLY_PREVIEW`.

No new root deployment or timer changes are needed for the Git-only
code. Operator executes this read-only probe separately; SentinelX
unprivileged agent cannot read root cache.

## Next safe improvements

1. Add source-vetted, *complete* US weekly calendar inventory and
   independently verified consensus when legitimately available; do
   not infer from partial operator overlay or FRED observation series.
2. Reuse the existing SOP V2 Binance BTC packet collector on an
   explicit isolated operator canary, with causal source timestamps and
   bounded network usage, without scheduling additional heavy polling.
3. Keep genuine DXY vs broad USD index, direct rates vs yield-futures
   distinctions. Never treat FRED daily as 5-minute market reaction
   evidence. Keep `SPOT_V4_MACRO_REACTION_AUTO=0`.

No additional paid API has been purchased or authorized.