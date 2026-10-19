# BS Macro Web R1 — Native M2 event identity without optional content_hash

20 October 2026, W43.

## Root cause
Original `screener_v33/spot_v4/macro_event_state_v1.build_event_state()` emits immutable M2 event state with `MES-<hash>` event_state_id but no `content_hash`; its publisher stores exactly `events/<event_id>/<MES>.json` and `latest.json`. The Web read-model originally required the optional `content_hash`, silently rendering genuine future automated M2 actuals as WAIT_OFFICIAL. Operator-attested NAHB M2 actual was temporarily published with optional content_hash and confirmed 1/6 in Web, but other M2 automation still needed a matching native reader.

## Repair
R1 Web-only `spot_v4_web/macro_roadmap.py` verifies:
1. Original frozen active M1 week/baseline SHA.
2. M2 event matches active M1 source event, same baseline ID/content hash, official authority, observed_at after scheduled_at.
3. Original canonical event identity MEVT hash computed from **event name/category/schedule/source**.
4. M2 exact MES hash rederived from baseline, event identity, observed_at, actual_status, actual and official source_id.
5. Immutable sibling `events/<event_id>/<MES>.json` is bytewise equivalent in JSON to `events/<event_id>/latest.json`. No arbitrary path, oversized file, symlink, or cross-baseline record.
6. Optional M2 content_hash, if present, must match canonical hash; absent hash is legitimate only if MEVT/MES+immutable copy checks all pass.
7. Official actual fields, source type/units and retrieved_at no later than observed_at are required.

This is a source read fix, not a shortcut to accept arbitrary actual or create consensus/revision. Native M2 publisher remains unchanged.

The HTML cache URLs for `/macro` JS and the Live Monitor modal JS/CSS are versioned to 2026-10-20-r3 so clients do not silently reuse cached old presentation logic. **No Google Drive**, external data service, WebAnalisa service, new source producer, altered M1/M2/M7 trader or order effect.

## Forward check
W43 M1 forecast 30–33 stays unchanged. Official NAHB M2 actual 29 was published via native original writer and Web shows 1/6 with FORECAST_BELOW_RANGE. Later originally published M2 official actuals with no optional checksum must display only when their immutable MES source pair and event identity match. No source before release, M7 still independent.
