# M9B FRED Daily Historical Consumption — preview-only bridge

**Date:** 2026-10-08
**Basis:** SOP Weekly Macro BTC v1.3; SOP Crypto v2.1.
**Deployment:** Git-first; preview-only until root proof.

## Integration

The existing `spot_v4_macro_weekly_source_packet_v1.py` now accepts
`--fred-cache-root /path/to/spot_v4_fred_daily_history_v1` as an
explicit alternative to `--historical <json>`.

The new opt-in path:
1. Reads only the *already-running* FRED daily cache; **zero HTTP calls**
   and **no FRED API credential**.
2. Validates `latest.json`, SHA-256 immutable archive, four official
   series identity, cache age <=48 hours and non-future capture time.
3. Projects only official **DAILY** series DGS2, DGS10, DTWEXBGS,
   DCOILWTICO into `historical_macro_series` of an M9B evidence
   packet in memory. Every history record embeds the source cache SHA
   and original cache as-of time.
4. Prints a **small preview receipt**: source IDs, data dates,
   cache SHA, M9B gate status, cross-market family status.
5. Refuses `--publish`, `--output` or simultaneous `--historical`.
   The default legacy M9B CLI remains unchanged.

A FRED cache failure returns `WAIT_FRED_CACHE` with nonzero status and
no silent empty historical fallback. Historical daily Treasury yields
are not realtime US2Y/US10Y; DTWEXBGS is **NOT** the ICE DXY index.
`--fred-cache-root` **never** supplies M9B `cross_market` nor M9F
event reaction tick data. Missing independent BTC/calendar/live
cross-market input keeps the overall M9B completeness gate non-ready.

## Read-only VPS canary

Root permissions are required only to **read** the existing protected
cache. The exact-SHA script
`deploy/weekly_macro_fred_daily/m9b_readonly_probe.sh`:

- refuses untrusted SHA/week inputs;
- requires active FRED timer and PASS deployment receipt;
- requires unchanged macro feature flags;
- stages pure M9B/FRED modules in temporary directory using exact SHA;
- imports with isolated package paths; never the trading app runtime;
- checks frozen baseline and active revision SHA before/after;
- verifies no M9B canonical packet publication, no cron/service restarts,
  no network calls, and no trading changes.

Example after the PR is merged, as an operator with root access:

```bash
SHA=<exact-merged-commit>
WEEK=2026-10-05/2026-10-11
TMP=$(mktemp /tmp/m9b-fred-readonly.XXXXXXXX.sh)
git -c safe.directory=/home/bottrade-spot-sync -C /home/bottrade-spot-sync \
  show "$SHA:deploy/weekly_macro_fred_daily/m9b_readonly_probe.sh" > "$TMP"
bash -n "$TMP"
sudo bash "$TMP" "$SHA" "$WEEK"
rm -f "$TMP"
```

The desired outcome is `M9B_FRED_HISTORICAL_PREVIEW_READY` with
`FINAL_STATUS=PASS_M9B_FRED_HISTORY_READ_ONLY_PREVIEW`, while
`m9b_gate_status` can legitimately remain FAIL_CLOSED due to
other missing macro packet inputs.

## Still not authorized

This phase does not enable automatic weekly M9B packet publication.
An audited separate M9B scheduler is required before any production
packet/pointer updates, and still would not grant trading authority.
M9F cross-market intraday source integration remains separate and OFF.