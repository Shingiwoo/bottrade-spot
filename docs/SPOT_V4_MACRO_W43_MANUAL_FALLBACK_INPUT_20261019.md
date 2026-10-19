# W43 Macro M9B — operator manual-source fallback receipt

Date: **19 October 2026 (WIB)**. Applies to original BOTTRADE-SPOT M9B; SOP Weekly Macro BTC v1.4. **Actual manually provided source input EXISTS on BS VPS**. This note documents operator-initiated, read-only source intake; **no M1/M2/M3/M7/M8 auto-publish, no READY/PAPER/BE/LIVE effect**.

## Why

W43 `2026-10-19/2026-10-25` automatic M9B weekly source pipeline could not verify the complete weekly calendar, consensus snapshot time, authentic US2Y/US10Y/DXY source set, FRED historical inputs and weekend inventory. A manual **source-only** evidence backup has now been supplied and verified by the original M9B builder using existing paths. Manual fallback does **not** mean authority to invent missing data or bypass original M9C/M9D gates.

## Active operator-managed W43 input, written by SentinelX

- Source input: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/automation/manual_inputs/w43_m9b_calendar_operator_v2_20261019.json`
- Provenance and candidate-consensus receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/automation/manual_inputs/w43_m9b_calendar_operator_v2_20261019.receipt.json`
- Input SHA256: `b4a4e7137c5e3d7ada49f6e6fb2822653c03507b73922dae5a27c9f8807ac989`.
- Six events with exact WIB time where source-backed:
  - NAHB/Wells Fargo Housing Market Index, **Mon 19 Oct 21:00 WIB**, publisher NAHB exact date and normal ET time.
  - Census New Residential Construction (Housing Starts and Building Permits), **Tue 20 Oct 19:30 WIB**, official Census schedule; candidate PARTIAL because full inventory unavailable.
  - DoL Initial Jobless Claims, **Thu 22 Oct 19:30 WIB**, official recurring ET rule, *not* individually dated source, PARTIAL.
  - S&P Global US Manufacturing Flash PMI and Services Flash PMI, **Fri 23 Oct 20:45 WIB**, secondary TD Economics calendar, S&P Global release general corroboration; PARTIAL.
  - U-Michigan Sentiment Final, **Fri 23 Oct 21:00 WIB**, original university publisher explicit date/time.
- Separate source receipt contains six **consensus *candidates*** from TD Economics 16 Oct weekly calendar with numeric values and units; **not inserted as original M9B verified consensus**, because exact consensus-as-of instant cannot be established from publication date alone. No actual release numbers or unverifiable source timestamps entered.

## Existing original BS M9B read-only invocation

When the automatic calendar is unavailable or incomplete, **operator/ChatGPT** enters source evidence with explicit provenance into `automation/manual_inputs` and can test it using the **existing** CLI:

~~~bash
cd /home/coin_screener_v4_0_0_rc1_1/app
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python \
 scripts/spot_v4_macro_weekly_source_packet_v1.py \
 --week-id 2026-10-19/2026-10-25 \
 --calendar /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/automation/manual_inputs/w43_m9b_calendar_operator_v2_20261019.json \
 --collect-btc
~~~

This invocation **does NOT include** `--publish` or `--output`; it prints a source packet for preview, not a source pointer, actual M1 or live macro. Before reuse, verify SHA256 matches the receipt, provenance/as-of still meets original M9B freshness, the target week, and authoritative dates. Avoid overwriting existing immutable/manual inputs; version them.

**Acceptance receipt, executed through SentinelX:** original BS M9B read-only CLI returned exit 0 with `weekly_calendar.events` **6/6** accepted, `weekly_calendar.status=PARTIAL`, `completeness.gate_status=WAIT_SOURCE`. Earlier diagnostic mistakenly counted four object keys in `weekly_calendar`; corrected independent original builder read shows six actual events. Remaining gaps with input and live BTC collection: `CORE_CROSS_MARKET_UNAVAILABLE`, `WEEKEND_EVENT_INVENTORY_UNVERIFIED`. Macro historical/consensus/cluster inputs still unverified; source completeness is not inferred from fewer gap-reason strings.

## Reusable manual fallback contract

`AUTOMATIC SOURCE VALID` → use original automatically checked M9B sources.

`AUTOMATIC SOURCE FAILED/INCOMPLETE` → ChatGPT/operator reads genuine official publisher/secondary calendar → enters versioned **manual** evidence and SHA receipt → verifies date and freshness → uses `--calendar <verified-file>` read-only → original M9B computes `WAIT_SOURCE`/`PARTIAL`/`READY` **from evidence** → only genuine approved M9C reasoning and same-week M9D canary can publish M1.

**This is an operator-assisted manual fallback, not an installed unattended M9A hook or a new collector/scheduler.** Neither absent data nor secondary consensus candidates can upgrade original readiness. The BS production runtime source module is still older than newly merged Git until a separate scoped R2 release; no implicit deployment has occurred.

## Input origin links

- Original official primary: https://www.nahb.org/news-and-economics/housing-economics/indices/NAHB-Wells-Fargo-Housing-Market-Index-Release-Dates ; https://www.census.gov/economic-indicators/calendar-listview-2026.html ; https://oui.doleta.gov/unemploy/archive.asp ; https://www.sca.isr.umich.edu/
- TD Economics 16 Oct 2026 calendar: https://economics.td.com/domains/economics.td.com/documents/reports/bottom-line/tables/2026-10-16/upcoming.htm
- General S&P Global Flash PMI release context: https://www.spglobal.com/market-intelligence/en/news-insights/research/2026/10/us-investor-risk-appetite-tempered-as-apprehension-on-rates-october-flash-pmi-to-provide-fresh-market-guidance

No passwords, private environment files or trading state were inspected.

## 19 October — M9B operator fallback intake now implemented in source (NOT DEPLOYED)

M9B original CLI now adds explicit `--operator-calendar-fallback`. If a verified automatic calendar is missing and an operator has already placed a **versioned JSON + SHA256 receipt** in the existing `automation/manual_inputs`, the CLI loads the *latest receipt for the requested week*, verifies its source file SHA256, bounded size, no symlink/world-writable files, receipt/event count, source cutoff, target week and original M9B packet validation. Invalid/missing evidence fails closed as `WAIT_MANUAL_SOURCE`. The manual calendar is not silently substituted when `--calendar` or the original approved overlay is supplied. No paid API.

Usage **only after exact-SHA reviewed deployment** (existing VPS source was not changed by this Git PR):

~~~bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python scripts/spot_v4_macro_weekly_source_packet_v1.py \
 --week-id 2026-10-19/2026-10-25 \
 --operator-calendar-fallback
~~~

`--operator-calendar-fallback` and `--publish`/`--output` are deliberately mutually forbidden: source admission does **not** authorize source publication, M9C paid reasoning, M9D activation, M1, M2, M3, READY, PAPER or trading. Existing M9A `WEEKLY_AUTO=OFF` means this is an **operator-on-demand route**, not an automatically scheduled weekly producer. To make it unattended requires separate affected-writer R2 cutover, rollback and natural cycle verification. Do not turn weekly_auto ON because a calendar partial source exists.

Focused isolated tests 9/9 PASS with real already-curated W43 VPS file: SHA `b4a4e7137c5e3d7ada49f6e6fb2822653c03507b73922dae5a27c9f8807ac989`, 6 calendar events accepted, `PARTIAL`, original M9B `WAIT_SOURCE`. Additional CLI smoke tested six real W43 events and refusal of `--publish`; legacy deployed VPS lacks some newer optional Git M9B dependencies, so that CLI smoke used throwaway stubs only for **unused** optional import modules. It is not a full exact checked-out main regression or deployment acceptance.

Remaining genuine blocker for W43: canonical cross-market US2Y/US10Y/true DXY, weekend inventory verification, history/consensus and M9C/M9D original approval. The manually saved candidate-consensus values remain unadmitted.
