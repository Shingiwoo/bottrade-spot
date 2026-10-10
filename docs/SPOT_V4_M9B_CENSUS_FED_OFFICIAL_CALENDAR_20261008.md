# M9B Official Census and Federal Reserve Weekly Calendar Evidence — 2026-10-08

Based on SOP-Weekly-Macro-BTC v1.3 and SOP-ANALISIS-CRYPTO-v2.1.
Scope: Git-only read-only optional source inspection; no changes to active runtime.

## Existing limitations
M9E operator-approved calendar overlay covers two events for week
October 5–11, 2026. Official BEA probe previously found two additional
source rows (International Trade and Services Through Affiliates).
The weekly inventory cannot be marked complete with only BEA and M9E.

## New official schedule adapter
- Census **correct 2026 annual schedule**:
  https://www.census.gov/economic-indicators/calendar-listview-2026.html
  (not the general current economic indicators page). A single bounded
  HTTPS request, strict official hostname, native official release date,
  US/Eastern release clock with DST, and exact WIB conversion. Parses
  Indicator / Release Date / Time / Period Covered table, SHA256 source.
- Federal Reserve FOMC meeting calendars:
  https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
  One bounded HTTPS request to official host, parses explicitly stated
  FOMC minutes **release dates** and meeting identities. This page
  alone does not supply an exact release clock; the result preserves
  `release_time_wib=null`, `precision=OFFICIAL_DATE_ONLY_TIME_UNVERIFIED`.
  It does NOT claim all Federal Reserve speaking events, auctions,
  policy commentary or surprise releases are covered.
- Both outputs compare against already-approved M9E overlay, without
  modifying it. They are source discoveries, not approved/released
  actuals, consensus, trading signals or verified full-week inventory.
- Fail-closed on wrong/malformed Census year calendar, duplicates,
  incorrect release time and official-source failures. One provider
  may succeed independently while the other is unavailable.
- New opt-in CLI flag `--census-fed-live-calendar-probe` requires
  `--calendar-overlay-root`, disallows `--publish` or `--output`.
  On success without BTC collector the two separate HTTPS requests
  are accurately counted. Existing BEA opt-in still works separately.
- Root operator exact SHA M9B/FRED read-only probe stages the new
  modules to preserve isolated import parity.

## Real official VPS observations (October 8, ~10:29 UTC)

Approved M9E subset contained 2 events.

Census 2026 official schedule (2 weekly rows):
- October 6, 19:30 WIB — U.S. International Trade in Goods and Services
  (August 2026 reference period). **Same scheduled release as BEA's
  official U.S. International Trade report**, a duplicated source
  observation, not an additional independent event.
- October 8, 21:00 WIB — Monthly Wholesale Trade: Sales and Inventories
  (August 2026 reference period). Not in the 2-event approved overlay.

Federal Reserve FOMC calendar:
- October 7, **U.S. Eastern release date** — September 2026 FOMC
  meeting minutes. Official source calendar does not establish
  the WIB release hour in this parser, so it stays DATE_ONLY.
  Not present in the 2-event overlay.

BLS RSS/calendar request from previous session returned HTTP 403.
No circumvention attempts. Full source inventory (BLS, Census,
BEA, Fed, DOL, Michigan, Treasury and any other event families)
remains **UNVERIFIED**. Weekend catalyst inventory also unverified.

## Activation
None. No new scheduler, recurring automated fetch, paid key,
M9B publication, baseline/revision state change, paper/Telegram/BE/
LIVE execution or M9F. M9B gate must remain WAIT_SOURCE.