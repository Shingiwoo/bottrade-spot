# BOTTRADE-SPOT — Web UI Weekly Macro Forecast + Corrections (R1)

Date: 19 October 2026 WIB | Change owner: existing BS Web M5 presentation | SOP: `SOP-Weekly-Macro-BTC-v1.4`.

## Intent

The Web UI must display a **frozen pre-release BTC weekly forecast** as soon as original M1 is activated, including BASE/BULL/BEAR, 6 daily paths, event date/time WIB, original predicted actual range, **dated reference consensus**, and technical switches. As real official releases arrive, append original M2 official actual **next to** the original forecast; never overwrite the forecast or turn forecast/reference consensus into actual. Show same-baseline M7 `KEEP/MINOR_REVISE/REBASE/FAILED` corrections independently.

## Exact source owners and UI surface

- Original M1: `research/spot_v4_weekly_macro_context_v1/macro_baseline_active.json` → **basename-derived** `baselines/<baseline_id>.json`; both exact week, ID and original SHA256 canonical content hash checked, no arbitrary pointer paths followed.
- Original M2: `events/<event_id>/latest.json` only if validated same baseline/content-hash and official-source evidence; otherwise `WAIT_OFFICIAL`. Never show W41/W42 actual as W43.
- Original M7: `macro_revision_active.json` and immutable `revisions/<revision_id>.json`, only same baseline/week/hash; stale W41 revision never appears as W43 revision.
- Presentation: `GET /api/v3/macro-roadmap` no writes, body bounded, additive, `decision_authority=ready_effect=execution_effect=NONE`; `GET /macro` responsive static page; navigation from root Web UI.
- Polling UI every 30 seconds using same-origin GET. Text rendered via DOM `textContent`, not untrusted HTML injection. Display source completeness and confidence. No Google Drive connector, uploads, remote storage, paid API, external media, or new service.

## One-way lifecycle

Original source/frozen M1 → read-only Web forecast before release → original M2 official actual arrives → page updates actual+surprise with timestamps → original M3/revision assessment → original M7 if approved → page displays new path/reason under separate corrections block. Original immutable forecast remains unchanged. No UI-triggered M2/M7 fabrication or direct trading authority.

If M1 absent/stale/hash-invalid → `UNAVAILABLE` / `STALE`. If M2 not yet published → `WAIT_OFFICIAL`, not 0; if no same-week M7 → `NONE_FOR_CURRENT_WEEK`. Unsupported official M9E adapters still need their *separate* adapter/producer work: this UI does not claim to automatically acquire every W43 actual.

## QA and deployment scope

R1 Web observation-only: `spot_v4_web/macro_roadmap.py`, read-only additions to `spot_v4_web/app.py`, new standalone `static/macro.html`, `static/macro.js`, `static/macro.css`, and a root-nav link in `static/index.html`. `spot_v4_web/static/app.js`, `app.css`, trading imports, root orchestrator, M1/M2/M7 writers, M9A flags, and WebAnalisa service are unchanged. Run one targeted real W43 contract + JS syntax, static DOM contract, and Web API smoke; root-trusted immutable release copy with exact-source hashes, rollback target, and Web-service-only restart. No broad BS root/PAPER writer drain.

Current W43 baseline: `MW-2026-W43-PRE_RELEASE-OPERATOR-v2` (PARTIAL/LOW), six forward forecast ranges. At initial UI acceptance, zero official actuals W43 and no W43 M7 revision; W41 revision pointer must be ignored.

## 30 October 2026 — Forecast-first direction/range correctness (production-verified)

**Status: PASS_DEPLOY_VERIFIED (Web presentation only).** Existing Macro Web read-model and table were repaired in-place. PR [#1789](https://github.com/Shingiwoo/bottrade-spot/pull/1789), merged source SHA `fa3db9b9736aacb41680b5284540bbab96f2bb6f`, reviewed branch HEAD `4425912061f961c3de838a13c52fbc1d456f960c`. No M1/M2/M7 write paths or new lifecycle services were added.

- Backend `spot_v4_web/macro_roadmap.py` exposes frozen `expected_direction` (UP/DOWN/FLAT), `base_direction`, and independent `direction_status`/`range_status` for officially verified M2 actuals. Comparison is only permitted with an immutable per-event `forecast_created_at_utc` earlier than event T0 and matching verified units/previous; `FLAT` needs frozen `stability_tolerance`. Lacking pre-T0 evidence, M2 source, comparable unit, or forecast direction does **not** produce a fabricated accuracy score.
- Existing `static/macro.js` table now labels NAIK/TURUN/STABIL, numeric range, confidence, forecast timestamp, reference consensus as-of (when available), and independent Akurasi Arah/Akurasi Rentang. W44's published empty `forecast_actual_ranges=[]` stays `BELUM BISA DINILAI` even where official actuals exist; no hindsight/backfill.
- QA on VPS detached checkout: `PYTHONPATH=. python3 -m unittest tests.test_spot_v4_macro_web_roadmap_v1 -v` → **15/15 PASS**, including previously incomplete M2 immutable identity fixture, causal positive/negative direction & range, missing/post-T0 forecast, and Node DOM tests. `node --check spot_v4_web/static/macro.js` PASS.
- Release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-forecast-direction-fa3db9b9-20261030`, activated via existing `presentation/current` symlink and existing `fresh-rotation-web.service` restart. Reviewed source metadata: `DEPLOY_SOURCE_GIT_SHA=fa3db9b9736aacb41680b5284540bbab96f2bb6f`, `REVIEWED_HEAD_SHA=4425912061f961c3de838a13c52fbc1d456f960c`; release `FILES.sha256` validated. Served `static/macro.js` SHA256 `9264f730c46d40ad0937a7b4fc875e92764314e6af8b5074f539516cdabdce0d` matches installed file.
- Runtime verification **PASS** after restart: localhost `/api/v3/macro-roadmap` HTTP 200, current baseline `MW-2026-W44-OPERATOR-PARTIAL-v1`, `PARTIAL`, ten events, no invented event directions, explicit direction statuses, and `execution_effect=NONE`. Served `/static/macro.js` is byte-identical to installed release.
- Rollback: atomically repoint `presentation/current` to `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-m2-t0-9d123b52-20261027` and restart existing `fresh-rotation-web.service`. The deployment procedure provided an automatic rollback trap on failure; no rollback was triggered.
- Scope limit: this is **Web presentation correctness**, not proof that W45 M9B→M9C→M9D generates/publishes automatically. W44 remains frozen and incomplete by design.


### 30 October 2026 — BTC BASE direction presentation follow-up

**PASS_DEPLOY_VERIFIED** for the same existing scenario-card surface: PR [#1790](https://github.com/Shingiwoo/bottrade-spot/pull/1790), merge SHA `6b1a0cfd91480b8f526097d5b9828868ac452678`, reviewed source HEAD `4c0aa208a3518a9f8ccf10b33d16c9ca0066c6c5`. `static/macro.js` now shows the frozen BTC BASE direction as NAIK/TURUN/SIDEWAYS, or UNAVAILABLE when absent (as on W44). It never infers a direction from price action.

- QA focused macro Web unittest **16/16 PASS** and Node syntax PASS.
- Active immutable release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-direction-base-6b1a0cfd-20261030`.
- Runtime `GET /api/v3/macro-roadmap` HTTP 200, W44 PARTIAL/10 events, `base_direction=None` as genuinely frozen, all event direction assessment fields present, `execution_effect=NONE`.
- Served static Macro JS SHA256 `f11243ddc97853545991608abf68772ebebab0ad7ab66f26c3ed527624b2138c` matches current release; restart of existing Web service passed.
- Immediate rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-forecast-direction-fa3db9b9-20261030`; original October 27 release remains available behind it. No change to weekly M9A flags, provider bridge, immutable W44, BS or trading authority.
