# BOTTRADE-SPOT — P3-S13 Broader Historical UI Regression (Source Only)

Date: 2026-10-10 WIB. Scope: P1 V4 visual layout source contract and P2/P3/P8 historical UI assertions.
Status: **SOURCE_QA_PASS / NOT MERGED / NOT DEPLOYED / BROWSER_FINAL_PENDING**.

## Provenance and boundary

- Git source parent and tested application source: `bcb551c1875ab0fa30982e4e80a4049fd0e6a3e3` (Draft PR #1060; stacked on P2 #1058 / P1 #1057).
- Current Git main observed: `1b589bf4b06f613958e9875bc47627138b9cc4e6`. Do not infer an active production Web deployment from this QA.
- Exact isolated QA checkout: `/mnt/spot/ext/worktrees/spot-live-ui-v4-p1-s13-20261010`. No runtime package installation, no service restart, no production file changes, no BS/PAPER/READY/BE/Telegram/order mutations.
- Python test-only dependencies installed in `/mnt/spot/ext/tmp/spot-live-ui-v4-p1-s13-deps-20261010`, separate from production environment.

## Existing V4 implementation reviewed (preserved)

- `index.html`: one `ops-trio` row, containing Live Alert + Focused Positions + single Market Movers; Primary-4 and existing Trade Decision Board follow; Rotation and Open PAPER remain below.
- `app.css`: desktop 1 / 1 / 1.3-column grid, responsive stacking below 1160px, local Movers table scrolling.
- `app.js`: independent Top Gainers and Top Losers up to 10 entries each, exact selected 1H/4H/24H source window, visible 1H/4H/24H values, two independent Copy All handlers, clipboard failure fallback. Movers is observational and not READY authority.
- Candidate Workspace/READY fail-closed protections remain untouched. No visual redesign or duplicated source was introduced.

## Regression investigation and source repair

First isolated broader run (FUI historical + Live UI + Custom Plan V2): **221 pass, 2 fail**.
Both failing assertions were obsolete after the V4 migration, not observed functional faults:

1. Glossary V2 test pinned both asset URLs to the retired `glossary2a1` cache token. Updated to check that JS and CSS each have cache-busting values, share the exact same release token, retain the current P3 cache family, and reject old macro tokens.
2. WIB macro no-authority test split JavaScript on retired `quickLensMatches(row)` declaration. Updated to current `quickLensMatches(row, payload)` and preserved the entire no-macro-authority assertion and blocker-alert checks.

No tests were skipped, removed or marked expected-failure. Both fixes are strictly tests, not production application/logic changes.

## Acceptance evidence

- Rerun: **223 passed, 0 failed** across `tests/test_spot_v4_final_live_ui_fui*.py`, `tests/test_spot_v4_live_ui_*.py`, `tests/test_spot_v4_custom_plan_lane_stage_v2.py`.
- `node --check` of root UI and Candidate Workspace JS: PASS.
- Python `py_compile` of Web app and reconciliation: PASS.
- `git diff --check`: PASS.
- Original source QA parent hash unchanged during tests; this commit adds only regression tests and this record.

## Non-claims / release blockers

- No fresh Chromium interactive screenshot or cross-viewport 1440/1200/768/390 acceptance in this S13 session; prior sessions are separate receipts.
- No natural exact current READY with executable best ask and quantity/depth verified. `ENTRY NOW` must remain fail-closed.
- No full-repository pytest, production-Web exact source/hash parity, staging operator Add/Edit/Stop mutation flows, merge acceptance, or controlled Web cutover in this session.
- PR #1057/#1058/#1060 must remain Draft until independent acceptance and stacked-branch/main reconciliation; do not infer production activation from source QA.

**Final: PASS_P3_S13_SOURCE_QA_223_OF_223; P8_RELEASE_PENDING.**
