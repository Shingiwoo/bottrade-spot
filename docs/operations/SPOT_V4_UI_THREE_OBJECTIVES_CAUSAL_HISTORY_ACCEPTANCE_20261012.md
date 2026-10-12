# Spot V4 — UI Three Objectives, History-Proven Lifecycle Acceptance (P1–P3)

Date: 2026-10-12 WIB  
Change ID: `SPOT_V4_UI_THREE_OBJECTIVES_CAUSAL_TRUTH_V1_20261012`  
Current gate: **SOURCE PRESENTATION HARDENING ONLY / NOT RELEASED / FULL P1–P3 ACCEPTANCE PENDING**.

## Primary purpose and source precedence

Owner control: Library/upload `Hasil-UI-saat ini.md` (12 Oct, 21:18 WIB); canonical `PRIMARY_SYSTEM_OBJECTIVE_V1.md`; 8 Stage × 14 Pattern × FAST/MEDIUM/SWING roadmap; SOP ANALISIS CRYPTO V2.1 with experimental V2.2 entry timing. **Reuse existing Market Intelligence, Discovery, Opportunity, Generation, Market Context, Candidate Reconciliation, Live Board and Candidate Detail**. No new engine, scheduler, decision authority, independent READY, order execution or paid data service.

**UI's first three obligations, in chronological order:**

1. **Discovery and lifecycle:** earliest *actual* as-of detection, exact Opportunity episode, current movement stage and transition, confirmed/failed/forming 14-pattern geometric evidence, closed-bar and pivot timestamp. External/Sonar first seen is a separate historical telemetry fact, not BS Stage.
2. **Coin/market tradability:** current verified BTC/USDT.D and market regime, coin structure, RS, flow, room to active resistance, catalyst if causally available, one exact current BS blocker + WHY/NEXT, and same-T0 comparable competing candidates. Old 30D high distance is historical room context, never active tradable room.
3. **Lane and timing:** independent FAST 1H/15M, MEDIUM 4H/1H, SWING D1/4H observational thesis with valid closed trigger, next recheck, exact-generation canonical Lane if promoted, and final ENTRY/WAIT/SKIP only through existing BS authority.

**Order:** history proof → truthful current evidence → conclusion; no future outcome leakage or symbol-only joins.

## Verified initial production gap (at snapshot, NOT invariant)

Read-only `GET /api/v3/live-root` around 21:14 WIB on 12 October: HTTP 200, `ui.status=FRESH`; universe 413, Unified Discovery 70, Candidate Reconciliation 81, Primary-4 selected 4, `NEAR_ENTRY` 27, `WATCH_BUILDING` 46. Only **1/81** has a canonical Lane, **0/81** have current 8-Stage field, **0/81** have current 14-pattern field; pending READY 0. These are **different cohorts**, never compare denominators as one funnel. Four real archived stage receipts are all `PRE_GAINER`; they are WATCH-only historical receipts, not current Stage for all symbols or proof of a transition.

Source finding: Candidate Detail previously labelled `rotation_state || status ...` as `Stage`, and an inferred presentation `Horizon` was displayed without distinguishing it from promoted canonical Lane. **This creates a false semantic implication** even while entry authority remains protected.

## Source-only patch in this PR (no runtime activation)

- **Fix current labels:** `Rotation State (bukan Stage SOP)`; `Horizon indikatif (bukan Lane canonical)`; observational `Expected Start`. Existing data remains visible, not removed.
- Within **existing Candidate Detail** (no new page or API), add a visible, read-only three-block `BS LIFECYCLE · BUKTI TUJUAN 1–3` panel. It shows external/internal First Seen as **telemetry**, existing observational structure/RS/flow/30D-high distance, current public BTC/USDT.D context if fresh, and exact-generation canonical Lane only if identity and age gates pass.
- **Explicit unavailable state:** `DATA_UNAVAILABLE` for SOP current Stage, pattern and lane-specific trigger until authentic source projection exists; `BELUM TERKLASIFIKASI` for Lane without trusted exact identity; comparative T0 ranking remains unverified. Historical telemetry, rotation ranking and future high cannot create current Stage/Pattern/Lane or READY.
- Market context and snapshot freshness are checked; mismatch in Opportunity/Generation, duplicate owner, missing timestamp or stale snapshot fails closed. No change to Trade Decision Board READY verification, paper, legacy schedulers, root broker, Telegram or BE.
- Tests run the real pure JS helper via Node with positive/negative as-of evidence, deliberately forged `rotation_state=EARLY_IGNITION`, wrong opportunity/generation, missing IDs, future First Seen, and stale snapshot. Static test confirms the meaningful labels and three blocks.

## Mandatory historical proof before FULL ACCEPTANCE

| Gate | Evidence requirement | Acceptance now |
| --- | --- | --- |
| U1 — discovery/lifecycle | Timestamped first-seen vs actual market move; real archived per-Opportunity Stage transition ledger; 14 pattern formation→confirmed/failed with closed candles and pivot finality; compare positive & negative T0 controls | **PENDING** (4 historical PRE_GAINER receipts ≠ full transition) |
| U2 — tradability | At `T0`, BTC/USDT.D, structure, RS 1H/4H/24H, flow, resistance/room, actual current blocker and alternative same-T0 coin; missing/stale sources explicitly flagged; no future lookahead | **PENDING** (observational fragments only) |
| U3 — lane/timing | Three horizon-specific WATCH hypotheses without extra READY, exact current canonical Lane/Generation, 5M/15M/1H closed-candle recheck, no inferred Lane, stale/OPEN/NO-ROOM negative controls | **PENDING** (1/81 source snapshot canonical Lane) |
| U4 — UI/Web acceptance | 1440,1200,768,390 viewport screenshots, no lost existing panels, navigation/selection refresh parity, Stage/Pattern provenance in Candidate Detail and Board, network/API freshness, one-cycle natural readback, web rollback | **PENDING** (source-only tests; no browser/production cutover) |
| U5 — historical reproducibility | Replay same frozen T0 decision from append-only archives; `as_of <= T0` + `first_seen <= T0` and exact `opportunity_id/generation_id/market_context_id`; log hash and mismatch/no-evidence counts | **PENDING** (historical coverage audit not done) |

Minimum cases: actual PRE_GAINER with real receipt (existing 4 rows); first pump/pullback/second-leg LUMIA; failed/rejected/pump-dump; cohort GTC vs CRV at same T0 and alternate nonwinner; three-lane confluence synthetic negative fixture ONLY for code tests, never as production actual. Do not reinterpret past winner outcomes as causally known at T0.

Every case must report: SOURCE_TIMESTAMPS, EPISODE_ID, GENERATION_ID, STAGE/PATTERN/TF, MARKET_BTC_USDTD, RS/FLOW/ROOM, CURRENT_BLOCKER, CANONICAL_LANE_OR_NULL, DECISION, LATER_OUTCOME_FOR_VALIDATION_ONLY, negative-control result. Outcome statistics must separate discovered, WATCH, QUALIFIED, READY and realized positions.

## Follow-on bounded transactions (no parallel system)

1. Chat C integrates approved L3/L4 source and causal Stage/pattern receipts with latest S8 into existing owner; Chat B validates natural BS cycle. **Do not consume draft 1153 as production truth**.
2. Existing read-model owner attaches **current** versioned Stage/Pattern/provenance with exact Opportunity/Generation to `candidate_reconciliation` and compact `live-root` (bounded, no large history dump). Pair historical stage archive in the already-present research/observability pathway, not root UI polling.
3. Existing Lane owner projects three observational Watch hypotheses and BS current Lane with proof; UI consumes without becoming authority.
4. Then repair Market/Coin conclusion + comparable same-T0 shortlist, with historical negative controls, and expose Why/Blocker/Next. Promote web presentation only with exact SHA and four-view QA.

Stop conditions: missing source timestamp, symbol-only matching, stale external evidence, hallucinated 8-stage label/14-pattern confirmation, no actual fresh lane, no real resistance/room, or a change that would mutate READY/BE. Report `DATA_UNAVAILABLE` rather than force entries. Deferred: Profile Exit, runner, PAPER cutover and BE/LIVE changes unrelated to points 1–3.

## Source and release receipt

```text
CHANGE_CLASS=WEB_PRESENTATION_SOURCE_ONLY
CANONICAL_CONTRACT_CHANGE=NO
TRADING_ORDER_CHANGE=NO
BE_LIVE_CHANGE=NO
SYSTEMD_SCHEDULER_CHANGE=NO
EXACT_BASE_SHA=f812c341119761864b100bd2004e760f469afb90
WEB_DEPLOYMENT=NO
FIRST_PATCH_TEST_SCOPE=JS_SYNTAX_TARGETED_UI_LIFECYCLE_AND_EXISTING_DECISION_BOARD
P1_P3_FULL_ACCEPTANCE=PENDING_HISTORY_AND_RUNTIME_PROVENANCE
ROLLBACK=REVERT_THIS_WEB_ONLY_PR
```
