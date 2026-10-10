# Independent Leader Radar V2 — same-cycle, fail-closed forward validation

**Scope:** Observation/research only. No automatic entry, no READY/PAPER/Binance/BE authority. No new scheduler, timer, websocket or API call.

## Architecture

Existing Unified Attention Sonar runner -> already-read Fresh Rotation Market Movers + existing Unified Market Context latest.json + existing Sonar snapshot -> Independent Leader Cycle Shadow V2 -> isolated latest.json / forward_state.json. Original Unified Sonar outputs, state and decisions are untouched. If optional radar computation fails, log DEGRADED without interrupting canonical Sonar publishing.

New files in root source:
- screener_v33/spot_v4/independent_leader_cycle_shadow_v2.py
- Existing scripts/spot_v4_unified_attention_sonar_v1.py extended with a fail-isolated shadow-only call.
- tests/test_spot_v4_independent_leader_cycle_shadow_v2.py

## BTC same-clock causal comparison

Read BTC one-hour return and BTC closed-bar cutoff from Unified Market Context, but **accept only** when the BTC cutoff is not later than the Market Movers capture timestamp and is within 15 minutes of it. The current market-context snapshot can be newer than movers; in that case use the bounded previous BTC samples recorded by prior Sonar cycles when their source timestamps prove the candle was closed. Never use a BTC future candle to justify past leader discovery. Any unavailable, stale, misaligned or future data -> BTC_UNVERIFIED and NO new forward cohort registration. Source age >180 seconds also blocks registration; observation output can remain available up to 20 minutes.

## Discovery and outcome model

- Only 1H top-20 Market Movers with >=3 percentage point forward relative strength against actually falling BTC, and not already EXTENDED_NO_CHASE, can enter research forward cohort.
- One active symbol per episode and a six-hour cooldown to avoid duplicate counting across natural Sonar cycles.
- Each episode stores reference price from the Market Movers capture, first actual registration time, price-source timestamp and no-order authority.
- Subsequent same-capture samples are deduplicated. Only actual observed Market Movers prices can update MAE/MFE.
- Target horizons: 15, 60 and 180 minutes. Samples beyond horizon tolerances 5/15/30 minutes become CENSORED_LATE_SAMPLE with no implied return or hit. Missing price by six hours becomes CENSORED_NO_FUTURE_QUOTE.
- Cohort summaries keep censored counts explicit, and all raw hit rates / uplift are withheld until sufficient out-of-sample samples and baseline comparison. No claims about WR/PF/expected returns at this stage.

## Forward validation constraints

Minimum 30 correctly sampled 180m outcomes before review; do not promote until comparing false-positive rates, no-chase retention, and TP1 conversion vs canonical pre-existing baseline across OGN, ERA, NOM, and other leaders. 30 observations trigger REVIEW_SAMPLE_NO_UPLIFT_CLAIM, NOT trading permission.

## Deployment

Existing Unified Sonar script is owned by sentinelx and matches main historical Git blob before this patch. The approved deployment path is: exact merged Git SHA -> preflight/hash guard -> scoped atomic replacement of only existing runner and new additive module -> observe natural cycle -> inspect isolated shadow status. Do not restart, alter or remove existing systemd/cron. Preserve backup of previous runner and rollback if natural cycle throws an exception or canonical Sonar output ceases advancing.

Out of scope: Custom Signal JSON, entry candidates, BE, Binance broker fill/TP/SL, any automatic order, dashboard UI.

## Natural cycle placement hotfix

Post-merge natural cycle observation showed original sidecar call placed after existing forward tracker (which may approach caller timeout 15s), therefore radar output was missing despite canonical Sonar updating. Fix places radar immediately after initial Sonar build_snapshot and **before** heavier forward-v2 computation and artifact writes; preserves complete fail-open isolation of the old canonical processing. No changes to decision authority. Code verified with exact-SHA source parity and natural cycle evidence required.
