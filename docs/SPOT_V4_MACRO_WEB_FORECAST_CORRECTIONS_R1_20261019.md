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
