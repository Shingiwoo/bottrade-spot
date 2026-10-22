# Attention Sonar blank UI — public/private API separation (2026-10-22)

## Production audit and actual root cause

The publicly accessible `/sonar` UI showed dashes and `Sonar / Evidence read model tidak tersedia` even though original Sonar files were intact. Verified current production Web:

- GET `/api/v2/sonar?page=1&page_size=25&state=all&min_score=30&pulse_only=false` returned HTTP 200 with 100 total current *snapshot rows*, 27 WATCH, 12 BUILDING; the API label FRESH is not evidence of recent source freshness.
- GET `/api/v2/research/evidence` returned HTTP 401 `Authentication required` **by design**: `/api/v2/research` is under `web_access.PRIVATE_API_PREFIXES`; never bypass this private authentication gate.
- Original `sonar.js` fetched BOTH endpoints via `Promise.all`, then threw on either failing response and nulled the public Sonar payload. This made all summary counters, queue rows, decision coverage and evidence look deleted whenever public users were not logged into private Research.
- Historical files remain at `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1/`: `latest.json` ~274 KB, `pulse_events.jsonl` ~44.9 MB, `forward_latest.json` ~221 MB, `forward_v2_latest.json` ~137.7 MB. **No files were deleted.** The saved `latest.json` source evaluated_at is `2026-10-21T22:51:38Z` (2026-10-22 05:51 WIB), approximately 8h45m old at diagnosis. This is last-known snapshot, NOT live market data. No Sonar-specific live timer or cron was confirmed on inspection; an owner/process restoration requires separate admission, not a blind restart or state copy.

## Repair: public Sonar remains usable without private Evidence credentials

- Frontend `static/sonar.js`: Sonar endpoint is mandatory; optional private Evidence fetch catches transport errors and handles HTTP401/403/other failures independently. When private Evidence is inaccessible, display `FAST evidence memerlukan login private` in its own panel; keep the valid public Sonar summary, queue, and forward decision counts visible. Private `/api/v2/research/evidence` authentication policy **unchanged**.
- Source evaluated timestamp is always visible; if older than 30 minutes, label `SNAPSHOT LAMA ... (bukan data live)`. Never call old saved Sonar a fresh market update solely because the Sonar HTTP API reports `ui.status=FRESH`. If the public Sonar endpoint itself fails, do not fabricate rows; retain only an explicitly labelled last loaded snapshot during temporary refresh error.
- `static/sonar.html` bumps just the Sonar JS cache-bust string, keeping other UI assets and auth settings intact. No source/producer/market request, READY/PAPER/BE/LIVE or Telegram change.
- Narrow test maintenance corrects two obsolete expectations in the existing read-only Sonar UI suite (2026-10-10 app cache-buster and old 5-column compact layout); currently served unrelated Live Monitor assets use 2026-10-22 cache version and 6-column desktop layout. No CSS/Live Monitor runtime code modified.

## Verification gates

- Static Node syntax plus six browserless functional scenarios: Evidence HTTP401/403/503, Evidence network loss, Evidence HTTP200, and Sonar HTTP503 fail closed, including explicit 3-hour stale snapshot warning.
- Python Web Sonar evidence, private access navigation, readonly API, recent strong Sonar and new public/private tests: **28 PASS** after tests updated for current layout. Before controlled deployment, check exact source hash and current served immutable Web release; preserve previous release + rollback manifest.
- Deploy frontend-only; restart Web only; verify GET `/sonar`, `/static/sonar.js`, `/api/v2/sonar`, `/health` and independent private `/api/v2/research/evidence` still HTTP401 without auth. Independently exercise the served JS against actual read-only HTTP responses to validate UI no longer blanks. Historical freshness/producer activation remains explicitly HOLD until canonical owner is established.
