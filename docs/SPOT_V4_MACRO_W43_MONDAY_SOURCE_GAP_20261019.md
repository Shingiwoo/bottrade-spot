# Spot V4 Macro W43 — Monday morning source admission audit (R0)

**Observed:** Monday, 19 October 2026, ~05:00 WIB.
**Target week:** 2026-10-19/2026-10-25. **Scope:** source-only, BS runtime read-only; no new service, no publishing, no model guessing. SOP Weekly Macro BTC v1.4 (official actual > calendar/consensus > Binance and verified market source).

## Original BS production observed (SentinelX, non-secret, read-only)

- Active immutable baseline pointer remains `MW-2026-W42-CANARY-v1` for `2026-10-12/2026-10-18`. **No W43 baseline** found in the baseline directory.
- M9A latest observed 2026-10-18T21:55:06Z reports `HEALTHY` and W43 week ID, but `SPOT_V4_MACRO_WEEKLY_AUTO=0`, `REACTION_AUTO=0`, `REFORECAST_AUTO=0`, `POSTWEEK_AUTO=0`, `AUTO_PUBLISH=0`; only M9A and original M9E event auto are enabled.
- Latest M9B immutable packet is **W41** (`MWSP-5644bf9729107a7697982db3`), not W43. W41 `READY_FOR_REASONING` contradicts unverified historical, consensus and macro-cluster sections; PR #1250 adds a fail-closed full-READY gate.
- Deployed application M9B CLI is older than GitHub source: rejects `--fred-cache-root`; the active Python module `macro_fred_daily_cache_v1` is not installed in that application tree. A separate WA copy of original cache reader given the BS research FRED directory could not substantiate an eligible source packet; NO historical readiness is claimed.
- Explicit read-only W43 BTC collector preview, `generated_at=2026-10-18T22:01:38.022280Z` (05:01:38 WIB): `gate_status=WAIT_SOURCE`; `btc_current_state=COMPLETE`, `btc_technical_geometry=COMPLETE`, `btc_spot_futures_flow=COMPLETE`; `weekly_calendar=UNAVAILABLE`, `rates_dxy_transmission=PARTIAL`, `historical_macro_series=UNAVAILABLE` **in this preview** (no historical input was supplied), `consensus_nowcast_inputs=REQUIRES_EXTERNAL_VERIFICATION`, `macro_cluster_inputs=REQUIRES_EXTERNAL_VERIFICATION`. Missing required: `WEEKLY_CALENDAR_UNAVAILABLE`, `CORE_CROSS_MARKET_UNAVAILABLE`, `WEEKEND_EVENT_INVENTORY_UNVERIFIED`.
- This preview **did not publish a packet**, change the M1 baseline, or change an M3/M7/M8 pointer.

## Prospective W43 calendar — source discovery, not M9E approved

Use America/New_York EDT UTC-4 for this week; WIB UTC+7, difference +11h.

| WIB | Event / original release-local ET | Provenance | Admission |
| --- | --- | --- | --- |
| Tue 20 Oct **19:30 WIB** | Sep New Residential Construction / Housing Starts, 08:30 ET | **US Census publisher**: https://www.census.gov/construction/soc/schedule.html ; corroborated by https://www.newyorkfed.org/research/calendars/i-oct26.html | Official schedule discovered, NOT approved as complete M9E W43 inventory |
| Thu 22 Oct **19:30 WIB** | Initial Jobless Claims, 08:30 ET | NY Fed economic-calendar cross-reference: https://www.newyorkfed.org/research/calendars/i-oct26.html ; primary DoL release source still must be verified per event | Discovery only, NOT official actual / consensus |
| Fri 23 Oct **21:00 WIB** | Michigan Consumer Survey Final, 10:00 ET | NY Fed economic-calendar cross-reference: https://www.newyorkfed.org/research/calendars/i-oct26.html ; primary U-Michigan schedule still must be verified per event | Discovery only, NOT official actual / consensus |

BEA's 2026 release calendar https://www.bea.gov/news/schedule/ has major releases on 29 Oct, outside W43; this **does not establish complete US macro event coverage** for W43. Calendar dates/times may change; verify at the source before event.

**No actual**, official previous, consensus, surprise, market reaction, future forecast or BTC levels have been assigned by this audit. The exact source/fetch timestamps must be rechecked when the complete M9B packet is prepared.

## Containment and next steps

1. PR #1250 original M9B admission fix: full READY only when historical, consensus and macro-cluster are COMPLETE. All three missing → `PARTIAL_READY_FOR_REASONING`, default M9C rejects until explicit partial approval. Preserve immutable W41 packet, no overwriting.
2. Resolve original BS deployed source adapter and cache parity with Git under exact SHA and rollback review **before** touching shared Unified BS. A healthy M9A heartbeat does not establish source readiness.
3. Discover/verify the **full** W43 calendar and source-time consensus, validated historical observations, true US2Y/US10Y/DXY and weekend inventory. Do not replace historical Treasury daily readings with intraday reaction ticks.
4. Only a genuine source-qualified M9C result + same-week M9D canary/approval may activate W43 M1. Do not reuse W41 canary verification or label the old W42 baseline as W43.
5. M9F/M3 T0/+5m/+15m/+1h/+4h snapshots, M7, M8 remain disabled until independently verifiable causal sources, exact checkpoints, replay/rollback gates, and user-authorized operational switch.
6. Until conditions pass: `W43=WAIT_SOURCE`, do not invent official figures or auto-publish. No READY/PAPER/BE/LIVE mutation.

**Receipt:** Original BS active runtime and data only inspected; one public BTC W43 preview run without `--publish`/`--output`. Git source patch and tests isolated. No external provider reasoning costs incurred.
