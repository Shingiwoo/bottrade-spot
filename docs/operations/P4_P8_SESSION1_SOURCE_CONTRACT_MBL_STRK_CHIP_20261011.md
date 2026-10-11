# P4/P8 Sesi 1 — Source Contract & Minimum Web UI Scope (2026-10-11)

**FINAL_STATUS: PASS_P4_P8_SESSION1_SOURCE_CONTRACT_WITH_PRICE_AND_IDENTITY_GAPS**

- **Sesi:** 1 dari 4, audit/read-only + dokumentasi Git. Belum ada executable Web patch atau deployment.
- **Sector owner:** Spot V4 Web Presentation / Candidate Workspace existing; P6/S8/PR #988 tidak disentuh.
- **Exact deployed production Web SHA (confirmed from /presentation/current):** `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`.
- **Rollback source:** `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- **Main remote SHA checked 11 Oct:** `be283fa96341a3cee5fc2bfcd6877699e547f0b3`.
- **P4/P8 input:** handoff 11 Oct `Pasted text(20261010-224350).txt`; audit MBL/STRK/CHIP `data.md`; Git `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`; `docs/operations/P8_WEB_R03_PRODUCTION_CUTOVER_VERIFIED_20261010.md`; `docs/operations/P23_S5_PRODUCTION_POSTCUTOVER_BROWSER_VERIFIED_20261011.md`.
- **Analytical policy:** library `SOP-ANALISIS-CRYPTO-v2.1.md` (dated 7 Oct 2026), market-regime/BTC/USDT.D + multi-TF/flow/risk evidence before entry; addendum `SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md` cited in handoff **not located in accessible Git tree or Library search in this session**; do not invent its exact thresholds. P4 remains observational, not an independent analyst or BUY engine.

## 1. Latest Git / PR provenance and production

| PR | Status (checked) | HEAD |
|---|---|---|
| #1057 P1 | Draft/open, unmerged | `7cf6d7e57ffc75017a472259b60084d468e8e7a5` |
| #1058 P2 | Draft/open, unmerged | `bfe4376d58abb82c94a302aa6568668500e8940e` |
| #1060 P3 | Draft/open, unmerged | `348b3a6e9650db2a1d7b38481e55ac6e54e8c8f2` |
| #1063 P4 | Draft/open, unmerged | `dcb41dc7b25d2211d7838db20db83612f2ede0f8` |
| #1065 P1/P4/S5 Web | Draft/open, unmerged | `bbb5fb1005a9c3d0f02bae380e01f5807e05ba1d` before this docs-only commit |

Current production was independently checked `fresh-rotation-web.service active`, main PID `1414630`, `NRestarts=0`, health HTTP 200 `FRESH`, `decision_authority=NONE`. **No merge, restart, symlink change, Web mutation, BS/PAPER/BE/LIVE change or source repair in this session.** Do not treat older stacked PR heads as the deployed executable SHA. All further Web UI changes must preserve the S5 active Web as exact starting baseline.

## 2. Existing P4 historical read contract

`spot_v4_web/app.py`: `GET /api/v2/candidate-workspace/{symbol}/history?source=ALL|SOURCE&offset=N&limit=N`.

- Fixed allowlist of **six** journal sources; `limit=1..60`, `offset=0..18000`. Default 40 and 0. Source paging/filter and `has_more` already exist.
- The projector reads up to **32 MiB / source** and retains up to **3000 matching events / source**, timestamp-order **descending**. `coverage` reports earliest/latest within scanned bytes, count, status, truncation. `total_retained_in_projection` is **not** the lifetime event count; never claim "first ever".
- Each projected row: `source`, `observed_at` (UTC timestamp), `event`, `from`, `to`, source-local identity fields, `authority`, `exact_cross_source_link=false`, `historical_detection_price=null`, `price_source=HISTORICAL_PRICE_UNAVAILABLE`.
- Every response reports `scope=RETAINED_EVENT_JOURNALS_ONLY`, `cross_source_identity_join=UNLINKED_UNLESS_EXACT_SOURCE_IDS`, `current_ready_authority=NONE`, `execution_effect=NONE`, `read_only=true`, `historical_price_status=HISTORICAL_PRICE_UNAVAILABLE`.
- No current READY inference from Sonar DIRECT_ENTRY, FAST BREAKOUT, an old canonical READY event, any plan pending, top-gainer/ranking, or symbol/time proximity. Current `bs.current_reconciliation_member` is not READY. Current `bs.current_plan=AVAILABLE` only means a plan is present, not that it is executable READY.

### Source availability matrix (live VPS, six bounded retained journals)

| Source | Historical event/time | Identity in read-model | Status change / blockers | Price at event | Permitted UI |
|---|---|---|---|---|---|
| `FAST_STRENGTH` | Yes, opened/closed | Source-local `fast_episode_id`; raw `episode_seq`, `reason_codes` only on some entries | Episode open/close, not full per-event "why" in Web projection | **No** | "FAST episode observed", source/time; no price or cross-source link |
| `SONAR_QUALIFICATION` | Yes, `QUALIFICATION_STATUS_CHANGED` | No shared opportunity/generation ID in raw journal | `from → to`, including BREAKOUT_CONFIRMATION / WAIT_* | **No** | Show actual source state/time, not generation result |
| `SONAR_DECISION` | Yes, `ENTRY_DECISION_CHANGED` | Source-local `sonar_decision_id` | `from → to`, e.g. DIRECT_ENTRY, WAIT_RETEST; full WHY/BLOCKER **not recorded in journal** | **No** | Actionable **shadow historical** vs current canonical distinct |
| `UNIFIED_OPPORTUNITY` | Yes | `opportunity_id` | Raw source membership/new_sources/episode_index; projector only partial | **No** | Source-local opportunity events; never symbol-only Sonar join |
| `GENERATION` | Yes | `opportunity_id`, `generation_id` where populated; rare optional request fields in raw | Lifecycle event/state, no direct Sonar decision ID in projector | **No** | Record lineage only when exact identity is truly available |
| `CANONICAL_PLAN` | Yes | `opportunity_id`, `generation_id`, `signal_id`, `plan_hash` when populated | `CANONICAL_PLAN_PENDING_INITIALIZED` vs `CANONICAL_READY_EMITTED` separate | **No** | Historical canonical event only, not current READY/PAPER |

Crucial verified gap: **none of the six raw event schemas sampled for these three coins records an event-price field** in the inspected bounded retained bytes, and the API projector intentionally sets `null` regardless. The audited MBL/STRK/CHIP prices from an independent Binance historical candle audit **cannot be copied into Web as immutable event prices without an authenticated as-of mapping contract**. The current Binance Spot docs (`GET /api/v3/klines`) key klines by open time and support `startTime/endTime` in UTC; a future controlled producer/read-model design must explicitly define candle selection, as-of sample vs closed candle, tolerance, future leakage prevention, price source and timestamps, no new polling loop.

Official source: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

## 3. Actual production historical coverage of acceptance coins

Snapshot around **11 Oct 2026 05:51 WIB**, not a frozen eternal cohort.

| Coin | Retained event rows | Source availability | All-event current response |
|---|---:|---|---|
| MBLUSDT | **351** | FAST 119; Sonar Decision 98; Sonar Qualification 67; Opportunity 20; Generation 25; Canonical Plan 22 | 60/page, more, historical price unavailable |
| STRKUSDT | **2608** | FAST 821; Sonar Decision 510; Qualification 214; Opportunity 334; Generation 437; Canonical Plan 292 | 60/page, more, historical price unavailable |
| CHIPUSDT | **2166** | FAST 641; Sonar Decision 337; Qualification 152; Opportunity 237; Generation 501; Canonical Plan 298 | 60/page, more, historical price unavailable |

Note: concurrent journal append and cache fingerprint can alter counts between calls, and `total_retained` is a projection, not proof of all-time coverage. The six sources were available without scan truncation in those responses, but earlier deleted/rotated journals remain outside its scope.

### Exact timestamp verification from raw bounded journals

Times below are **WIB** and reflect separate source records, **not linked single episodes** by symbol-only:

| Fixture | Confirmed source observations | Narrow-window Generation/Plan |
|---|---|---|
| **MBL** | 10 Oct **12:21:13** Qualification `WAIT_RECLAIM → BREAKOUT_CONFIRMATION`; **12:21:14** Sonar `WAIT_RECLAIM → WAIT_RETEST` | None observed in ±10min around 12:21 |
| **STRK** | 10 Oct **21:28:02** FAST episode opened; **21:28:12** Sonar `WAIT_RECLAIM → WAIT_RECLAIM` | **21:29:35** Generation initialized; **21:29:59** Canonical Plan PENDING `WAIT_TARGET_EXIT_PLAN`, identity connection to FAST/Sonar **not proven** |
| **CHIP** | 11 Oct **00:31:15** Qualification/Decision `BREAKOUT_CONFIRMATION`; **00:33:13** Sonar `BREAKOUT_CONFIRMATION → DIRECT_ENTRY`; **00:35:15** Sonar `DIRECT_ENTRY → WAIT_RETEST` | None observed in ±10min around 00:33; no claim "generation FAILED" or absence outside inspected window |

These observations confirm the existence and chronology of the cited journal events. The audit's historical prices remain **audit-context only, not a field in the Web historical GET**. FAST reacceleration and qualification events are source-local observations; "WAIT wrong because subsequent price pumped" is invalid hindsight.

## 4. Current-context contract and missing data

Existing `GET /api/v2/candidate-workspace/{symbol}` works for all three symbols and reports:
- `source_evaluated_at`, `bs.source_evaluated_at`, `bs.source_status`, `bs.current_reconciliation_member` and `bs.current_reconciliation_evaluated_at`. `ui.decision_authority=NONE`, `charts_active=false`.
- `market_reference` has BTC reference/context, USDT.D sample/trend, with source timestamps; `market_stream.freshness` available.
- `candidate_detail.full_structure` includes structure 4H/1H, score structure/flow/freshness/RS/room/liquidity, relative strength vs BTC, volume acceleration, taker ratio, structure reasons, `root_blocker` and `blocker_chain` when present.
- `candidate_detail.detection_evidence.sonar` includes current_state, current_score/pulse, last_seen and peak context; `early_evidence` has additional source/freshness fields.
- `candidate_detail.extended_targets` includes `available`, `plan_identity`, `plan_state`, entry and target fields; **presence does not authorize current READY nor a manual BUY suggestion**.
- Existing `GET /api/v2/candidate-chart/{symbol}` supports market candles via the existing cache; it is **not** a preverified historical event-price join. The chart endpoint is optional data and can be unavailable/limited; do not create a new Binance browser loop.
- Current snapshots from the session: MBL/STRK `bs.current_reconciliation_member=true`, `bs.current_plan=AVAILABLE`; CHIP `current_candidate=false`, `current_reconciliation_member=true`, `current_plan=NONE`. None implies a currently executable READY. Values can change; always use fresh current read-model.
- Closed 5M/15M/1H evidence, resistance/remaining room, and price/volume must be shown only when individual sources and as-of/closed flags have been checked. For absent evidence show `UNAVAILABLE` / `RECHECK_REQUIRED`; don't compute a new Web entry engine.
- `Refresh Histori & Konteks` reloads existing GETs. `Review Entry Manual` routes to current Candidate Workspace, not a full SOP V2.1 AI analysis and not BUY.

## 5. Existing UI defects and minimal Sesi 2/3 scope

| File | Minimum permitted follow-up | Phase |
|---|---|---|
| `spot_v4_web/static/app.js` | Keep existing four Priority cards and compact 3 milestone summary. Separate **Event #** from `STEP` historical evidence label/current canonical state. Add minute-level WIB + observational provenance in existing Sonar modal and honest current-status badge only when current BS source validates. Do not infer current readiness from a historical READY. | Sesi 2 |
| `spot_v4_web/static/candidate-workspace.js` | Existing paginated `candidateHistoryRows` already renders date/time/source/status/technical IDs. Strengthen event timeline, episode grouping/UNLINKED labels, current vs historical distinction, keep price `UNAVAILABLE`, and preserve pagination. No all-history unbounded fetch. | Sesi 2 |
| `spot_v4_web/static/index.html` / `candidate.html` | Text/labels for historical timeline, source-as-of, separate `REFRESH HISTORI & KONTEKS` from manual review. No new standalone dashboard/page. | Sesi 2/3 |
| `spot_v4_web/static/app.css` / `candidate-workspace.css` | Minimal responsive styling only if required by QA at 1440/1200/768/390. | Sesi 2/3 |
| `spot_v4_web/app.py` | **No change planned in Sesi 2.** Only consider a separately reviewed contract extension if exact source-tagged historical price and/or exact cross-source IDs become provably available. Until then historical `null` must remain. | Deferred |
| Existing P4 regression tests | Add MBL/STRK/CHIP deterministic case fixtures + controls for mismatched opportunity/generation, stale history, null prices, no future high leakage, preservation of old READY as historical. | Sesi 2–4 |

Current `milestoneDate()` in home `app.js` and Workspace uses only day/month; the **expanded historical event list** in Workspace already has minute-level WIB via `historyTimeWib()`. Do not conflate those. The `primarySonarClassification()` historical badge currently prefers *any fully ID'd historical CANONICAL_READY_EMITTED* (STEP 3) over a historical Sonar actionable decision, even when episodes are unrelated. It is correctly caveated as historical but visually ambiguous as a candidate's current progress. `compactMilestones()` chooses up to three source-disparate rows and can miss crucial transitions. Separate event ordinal from evidence category and current canonical read-model.

The existing modal and Candidate Workspace already support bounded pagination and identity-fail-closed behavior. **Do not rebuild** P4 R03, S5 Trading Lane, Market Movers/alerts/focused actions, chart adapters, APIs, database, scanner or scheduler.

## 6. Acceptance and negative controls for next session

1. MBL: 12:21 breakout + Sonar WAIT_RETEST shown as **separate historical source events**; no unsupported canonical READY or price.
2. STRK: FAST 21:28 and Sonar WAIT_RECLAIM, plus Generation/Plan pending events as **unlinked unless identical source IDs**. No "Sonar→generation succeeded" inference.
3. CHIP: 00:31 BREAKOUT_CONFIRMATION → 00:33 DIRECT_ENTRY **shadow** → 00:35 WAIT_RETEST; no invented Generation, current READY or PAPER admission status from limited window.
4. All historical timestamps including hour/minute `Asia/Jakarta`, original UTC metadata preserved; event ordinals 1/2/3 reflect timeline order only, not READY progress.
5. Null price `HARGA EVENT BELUM TERVERIFIKASI` unless independently sourced as-of with documented semantics; never render audit future highs on live side or as T0-known fields.
6. Current READ ONLY `bs.source_evaluated_at` separate from history; current WAIT/CHASE/INVALID preserved if truly source backed, else `CURRENT_STATUS_UNVERIFIED`.
7. No non-GET trading actions; four top cards/Step OPEN modal, S4 three panels, P2/P3 S5 six-column Board all preserved. Four viewport screenshots + no overflow/JS errors.
8. Documentation updated on **existing** PR/source branch only; don't merge stacked PRs. Existing S7 frozen, P6/S8 untouched.

## 7. Evidence, test and session report

- Source audit on VPS via SentinelX, read-only on production Web and six fixed retained journal files. Production snapshots and raw line contents were **not** stored in public Git.
- Contract regression: `tests/test_spot_v4_candidate_workspace_p4_discovery_history_v1.py` + `tests/test_spot_v4_candidate_workspace_p4_compact_history_ui_v1.py`: **18/18 PASS**.
- Current repo documentation + SOP V2.1 and official Binance Spot REST Kline documentation read before future source changes.
- No source/API/DB/schema, VPS runtime, systemd, symlink, scheduler or trading mutation.
- **Remaining blocker:** authenticated immutable historical event price and exact Sonar→Generation linkage **not present in inspected existing history contract**; do not fill either via heuristic. SOP V2.2 exact standalone file not located in accessible sources; do not assume its unverified details. These do **not** block the honest chronology UI repair in Sesi 2.
- **Next smallest action:** Sesi 2 Web-only patch in existing files, starting with CHIP 00:31/00:33/00:35 and two negatives (MBL unlinked qualification, STRK unlinked Generation), preserving existing P4 and S5 controls.
