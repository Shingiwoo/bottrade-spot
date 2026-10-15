# P4 Candidate Workspace — WAL Longitudinal Status History (2026-10-15)

## Goal locked to three operator questions

The operator needs to understand (1) WHEN a coin first appeared in retained evidence and how Sonar/FAST/Unified BS status **changed over time**, (2) WHY a current opportunity remains WATCH/WAIT/NEAR instead of READY, and (3) whether an exact canonical FAST/MEDIUM/SWING Lane and entry plan actually exist. WALUSDT's 12–15 October chronology is a concrete high-value regression example, **not a permission to invent a new ranking signal**.

No new scanner, scheduler, owner, root ledger, strategy, or Web endpoint is introduced. This release is exclusively a bounded additive projection on the existing `GET /api/v2/candidate-workspace/{symbol}/history` endpoint and existing Candidate Workspace UI. It does not alter Canonical READY, BE, PAPER, LIVE, or Sonar decisions.

## Actual diagnosed defect

The current production Web GET serves journal history, but the main compact panel selected three milestones from only the latest 40 returned events. WAL's minute-by-minute repeated `WAIT_RETEST`/`WAIT_PULLBACK` records on 15 October crowded out important 12–14 October events, including the Sonar `WAIT_RECLAIM` on 13 October 14:18 WIB. The full source journals already exist. No invented price candles or strategy inference is needed.

## Change

- Existing P4 source projection now returns `historical_timeline`, a capped **15-event excerpt** from the latest **5 WIB calendar days with retained events**, 0–3 selected events per day, sorted by actual observed time, with unchanged source and identity fields.
- Existing Workspace UI includes a bounded scrollable `Perubahan status lintas hari` section, retains the original 3-event summary for compatibility, and clearly labels observational evidence.
- Existing history detail modal gains a **WIB date filter** (`?day=YYYY-MM-DD`). This is an actual time filter on retained source journal events with unchanged pagination and source filter; invalid dates fail closed with HTTP 400.
- On **all-source** view the cross-day excerpt remains independent of day/source detail filtering. The Web does **not** derive `PRIORITY WATCH`, `MEDIUM`, or `BUY` from price hindsight. Current LIVE/READY authority is unchanged, source-incomplete fields still show UNAVAILABLE, and historic `DIRECT_ENTRY` remains `OBSERVATION_ONLY`.
- No new HTTP Binance call, no separate market collector, no new service or command.

## Grounded evidence

Audit source file: user-provided WALUSDT 12–15 October 2026 report. Independently inspected VPS existing journals read-only: FAST, Sonar Entry Decision, Unified Opportunity, Generation present. Initial WAL retained projection contained approximately 1,539 event rows (time-dependent, and **not a current number of opportunities**); repeated minute journal records can bury a 13-Oct event from the first 40. Actual offline source projection returned a 15-event cross-day sample with SONAR statuses `INVALID`, `WAIT_RECLAIM`, `WAIT_RETEST`, `WAIT_PULLBACK` from the October period, not a 14:18 candle integrity proof. Full-day exact Sonar timeline remains available using the new day filter.

The WAL market-price observations in the audit are historical independent analysis, NOT data fields emitted by the existing history GET. An additional Stage/Pattern/Canonical Lane producer-to-API release remains required for the full three objectives. Do not mark `FULL_3_OBJECTIVE_DELIVERY=PASS` from this limited Web change.

## Release classification / gate

`R1 WEB_OBSERVATION_ONLY` **candidate**. Source-only until all exact-SHA tests, canonical governance, docs sync and Web transitive dependency/allowlist review pass. A single controlled Web-only deployment requires a root-trusted release, pre-cutover baseline/restore and rollback, approval of the exact release SHA and HTTP/browser smoke. Never place a Git worktree directly in root-run app's import path or change BS/PAPER/BE/LIVE executables.

Existing `/api/v3/live-root` still lacks current-first-seen / Stage / Pattern in reconciliation and only two of 73 candidate rows had canonical FAST Lane at the audited time. These remain **separate producer integration gaps**, not a reason to forge fields or rerun P1 G2 root research.

## Verification and remaining work

- Focused: `tests/test_spot_v4_p4_wal_cross_day_history_ui_20261015.py`
- Existing static-history compatibility: `tests/test_spot_v4_candidate_workspace_p4_compact_history_ui_v1.py`, `tests/test_spot_v4_p4p8_s6_historical_timeline_ui_v1.py`
- Existing full API history tests depend on `httpx`; if unavailable in VPS QA interpreter, report as environment blocker, not PASS.
- `node --check spot_v4_web/static/candidate-workspace.js`
- Deploy status until independently proven: `SOURCE_ONLY / PENDING_REVIEW / NOT_DEPLOYED`.

### Stop rule

No further G2/T numbered work or extra history engine. Prioritize existing BS Stage/Pattern/first_seen/Lane output into `/api/v3/live-root`, then one reviewed observational cutover and 4-viewport QA. End each repair session within 20 minutes per active Git Change Control. No background operation.
