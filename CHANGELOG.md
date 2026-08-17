# Changelog

## 2026-08-17 — Generation-anchored invalidation forensic V1

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1` after RC2 multi-generation V2 proved that timing/generation selection alone did not repair the original SNDK/ROBO controls.
- Added point-in-time same-generation stop analysis: select the latest mature generation before frozen RC1 READY, then the latest mature support geometry from that same generation that already existed before READY.
- Added compressed-stop detection for LONG continuation setups whose frozen invalidation sits above the generation breakout/reclaim floor or remains materially tighter than same-generation support while not protecting below the higher-low structure.
- Replacement invalidation is fail-closed and can only use `min(baseline_invalid, same_generation_support_invalid)`; no synthetic hindsight stop is created when point-in-time support is unavailable.
- Preserves frozen RC1 entry and canonical TP1 for ordered replay and enforces the most conservative existing Main-mode risk cap; no risk threshold is relaxed.
- Added structural lifecycle separation so `STOP_FIRST -> original TP1 later` is no longer assumed to mean one defect: compressed-stop repairs can become `TIGHT_EXECUTION_REPAIR_CONFIRMED`, while an already-structural stop followed by a fresh mature post-stop generation becomes `VALID_STRUCTURAL_STOP_THEN_REARM`.
- Post-stop generation evidence requires a confirmed higher-low before the new trigger; hindsight lifecycle labels remain diagnostic only and are never READY inputs.
- Added targeted regression coverage for SNDK-like compressed stops, ROBO-like already-anchored stops, support provenance, risk fail-closed behavior, post-stop generation maturity, and lifecycle classification.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-15 — RC2 multi-generation fast-entry replay V2

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2` after V1 showed that selecting only the latest structural generation did not repair the known SNDK/ROBO execution controls.
- V2 evaluates every mature raw structural generation inside a bounded pre-READY window rather than assuming the latest generation is the only valid timing anchor.
- Requires higher-low evidence to be confirmed before the generation trigger and again before any lower-timeframe fast candidate can qualify.
- Reuses bounded `FAST_1M_HOLD4_W15` and `FAST_3M_HOLD4_W30` timing primitives, then selects the earliest qualified candidate across all mature generations by timestamp only; future TP/SL outcome is never a selection input.
- Preserves existing room, support/invalidation, risk cap, SMC direction, volume confirmation and anti-chase semantics; no global safety relaxation is introduced.
- Preserves RC1 `TP1_FIRST` rows as hard regression controls: any takeover that becomes `STOP_FIRST` rejects the candidate policy for successor design.
- Keeps wrong-direction rejection separate from fast timing; historical outcome labels remain inadmissible READY inputs.
- Historical Market Intelligence order-book/CVD/trade-flow evidence is still not reconstructed from OHLCV.
- Parent RC2 V1 validation supplied on VPS: documentation PASS, targeted `38 passed`, full regression `747 passed`, replay frame errors `0`; V2 requires its own exact-SHA validation before any promotion decision.
- `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-15 — RC2 bounded fast-entry replay candidate

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` on top of the validated RC1 timing forensic.
- Preserved all existing RC1 `TP1_FIRST` cases as explicit successor regression controls instead of globally replacing the READY path.
- Added bounded same-trigger fast timing policies: `FAST_1M_HOLD4_W15`, `FAST_3M_HOLD4_W30`, and timestamp-only `FAST_EARLIEST_1M3M` selection.
- Fast EMA acceptance is a timing primitive only; the replay recomputes existing point-in-time Spot S&R/room, support/invalidation, risk, SMC direction, volume acceleration and anti-chase geometry at the candidate timestamp.
- Added a fail-closed winner-preservation rule: any fast policy that takes over an RC1 `TP1_FIRST` and replays as `STOP_FIRST` is rejected for successor design.
- Kept the two V1 `REPAIR_LATE_OR_TIGHT_EXECUTION` cases as explicit repair controls; candidate selection never uses future TP/SL evidence.
- Wrong-direction rejection remains a separate successor problem and must use point-in-time negative evidence before READY; hindsight direction labels are not decision inputs.
- Exact historical Market Intelligence order-book/CVD/trade-flow evidence is not reconstructed from OHLCV.
- Parent forensic validation supplied on VPS: targeted `23 passed`; full regression `732 passed`. RC2 replay validation is separate and must be run against this new exact SHA before any promotion decision.
- `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-15 — RC1 entry timing / direction forensic

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_ENTRY_TIMING_FORENSIC_V1` for the active RC1 paper cohort.
- Seed audit: 18 frozen/filled READY signals, with 6 `TP1_FIRST`, 10 `STOP_FIRST`, and 2 `WINDOW_OPEN`; 16 resolved TP1/STOP outcomes imply a descriptive canonical TP1 rate of `37.5%`.
- Added a preservation-first contract: existing `TP1_FIRST` paths are explicit controls and should not be discarded by a successor merely to make entry earlier.
- Added `STOP_FIRST` post-stop original-TP1 recovery classification to separate likely timing/invalidation-geometry failures from candidate direction failures.
- Added bounded 1m/3m/5m/15m rising EMA13 hold-4 timing probes before RC1 READY; these are diagnostic only and do not create READY.
- Added explicit direction-failure candidate handling: a future successor must find point-in-time pre-entry rejection evidence before excluding those cases; hindsight outcome labels are not decision inputs.
- Historical market-intelligence order-book/trade-flow evidence is not invented from OHLCV; future microstructure usage must be captured point-in-time.
- Added targeted regression coverage and synchronized README, release manifest, architecture, upgrade-plan, and domain documentation.
- `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-13 — Documentation checker Python 3.14 test-loader compatibility

**Status: HISTORICAL — GOVERNANCE TOOLING FIX**

- Fixed the documentation-sync checker test harness under Python 3.14 when loading `scripts/check_documentation_sync_v1.py` through `importlib.util`.
- Registered the dynamically-created module in `sys.modules` before `exec_module()`, matching normal Python import semantics so `dataclasses` can resolve postponed annotations safely.
- This changes test/tooling compatibility only; active Spot runtime, strategy semantics, cohort ownership, Telegram presentation, paper settlement, and live-order safety are unchanged.
- `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-08-13 — Documentation governance baseline

**Status: DOCUMENTATION / RELEASE GOVERNANCE**

- Replaced the stale v3.3.35 README snapshot with the current V4 RC1 paper operational baseline.
- Added `RELEASE_MANIFEST.md` for active runtime/strategy ownership, cutovers, safety and promotion state.
- Added `docs/ARCHITECTURE.md` for the V4 discovery -> generation/rearm -> paper READY -> Telegram/settlement ownership model.
- Added `docs/DOCUMENTATION_SYNC_POLICY.md`, modeled after the discipline used by `bottradefuture` and made mandatory for Spot.
- Added `.github/pull_request_template.md` with `DOC_IMPACT`, documentation, safety, exact-SHA and deployment gates.
- Added regression coverage that locks the current documentation baseline and Telegram status meanings.
- Currentized storage, V4 upgrade, RC1 cutover and Telegram presentation documents.
- From this point forward, every material code/config/script/runtime change must update `CHANGELOG.md` and synchronize all affected current-state/domain documentation in the same branch/PR before deployment.
- `DOC_IMPACT=NONE` is not valid for code/config/script/runtime changes.

## 2026-08-13 — V4 RC1.1 Telegram presentation-only hotfix

**Status: ACTIVE PRESENTATION**

- Runtime patch: `4.0.0-rc1.1-paper`.
- Strategy remains `4.0.0-rc1-paper`.
- Corrected the RC1 Telegram regression that introduced hard-coded `V4 RC1 ... / Generation / Version` debug-style user messages.
- Restored the approved `INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1` contract.
- Restored canonical topics: `🚀 PEMANTAUAN AWAL`, `🔥 SIAP ENTRY`, `⚙️ SISTEM`.
- Restored WATCH/ARMED -> `HM_EARLY_WATCH` and READY -> `HM_SMC_CONFIRMED` routing through the canonical editable-message delivery path.
- Added frozen-app import bootstrap so the RC1.1 wrapper can import its own `screener_v33` package from an isolated script context.
- Added explicit user meanings for `🔵 MENUNGGU TRIGGER`, `🟠 MENUNGGU KONFIRMASI`, and `🔥 SIAP ENTRY #<SIGNAL_ID>`.
- Validated before activation: targeted `16 passed`; full regression `709 passed`; prepare/preflight/presentation probe PASS.
- Presentation cutover: `2026-08-13T09:53:46Z`.
- Active frozen source SHA: `851e6ed825f59e2dd470e81956a220a84fe9269d`.
- Strategy cohort cutover remains `2026-08-13T08:08:14Z`.
- Verified: `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-08-13 — V4 RC1 versioned paper strategy cutover

**Status: ACTIVE PAPER**

- Strategy version: `4.0.0-rc1-paper`.
- Replaced v3.3.35 as the active Spot paper decision owner after the false-negative audit identified ARMED -> READY as the dominant observed bottleneck.
- Promoted generation-scoped blocker ownership, fresh-generation rearm, stable lineage/generation/plan identities, fresh room recomputation, and immutable blocker snapshots into the next paper version.
- Preserved the existing minimum room, risk/stop, SMC, CVD/freshness and anti-chase safety contracts.
- V4-native discovery uses fresh V4 mutable state and does not consume v3.3.35 canonical READY for V4 qualification.
- Recent V4 discoveries are eligible for the bounded V4 rearm universe without requiring legacy WATCH/ARMED admission.
- Strategy cohort cutover: `2026-08-13T08:08:14Z`.
- Original RC1 frozen source SHA: `d47a280ff2f196e0c8e609b0e9ff41094d381301`.
- v3.3.35 new decision ownership, old Spot Telegram service and old Spot paper service were disabled after successful single-owner verification.
- Live Binance orders remained disabled and hard-blocked.
- Historical 42-symbol replay improved recall to 21 recovered candidates but produced 11 TP1-first / 10 stop-first (`52.381%`); this supported the next PAPER version, not live-money promotion.

## Historical v3.3.x changelog

# 3.3.35

- Added bounded multi-source Spot leader rotation with source quotas and Pump-to-Main promotion precedence.
- Added research-only forward high-mover denominator and discovery/WATCH/ARMED/READY recall reporting.
- Premium score-4 pre-pump structures now enter `ARMED`; READY requires touch, acceptance, a later hold candle, higher low, EMA13 hold, sell-volume contraction, and bullish volume reacceleration.
- Live pre-pump `room_pct=null` now fails closed as `WAIT_ROOM_REVALIDATION` with `CANONICAL_ROOM_UNAVAILABLE`.
- Added read-only cohort reports by discovery source, mode, status, and lifecycle stage.
- Added compact OOM-safe shadow resume and bounded default workers.
- Added non-destructive v3.3.34 → v3.3.35 migration; old lifecycle plans are archived but not reactivated.
- Preserved v3.3.34 active Spot market, executable-book, freshness, and HTF resistance guards.
- Full regression suite: 288 tests.

# 3.3.34

- Added active Binance Spot universe, live executable-book and market-data freshness gates.
- Revalidation now merges 5m/15m with 1h/4h S&R before READY.
- LOKAUSDT BREAK/stale-market false READY is a permanent negative control.

# 3.3.33

- Added role-reversal support maturity and accepted-retest gates.
- Blocked direct pre-pump READY from premium zones until a closed-candle retest is accepted.
- Added ATR/spread/percentage-aware invalidation geometry with a maximum-risk gate.
- Added persistent top-gainer continuity and acceleration evidence.
- Added terminal-plan resurrection protection, post-stop cooldown, fresh-structure rearm, and signal generations.
- Normalized READY artifacts to one flat canonical object with stable identity and TP fields.
- Added Telegram family routing for WATCH, READY, EXECUTION, OUTCOME, INVALID, and SYSTEM.
- Added current-window-only shadow reporting with MFE, MAE, and post-stop recovery classification.
- Added non-destructive v3.3.32 → v3.3.33 state migration.

# 3.3.32

- Added strict `PRE_PUMP_STRUCTURE_ARMED` promotion from gainer diagnostics after fresh setup CHoCH→BOS and constructive execution structure.
- Added `PRE_PUMP_WATCH` and closed-candle 5M trigger/revalidation contract without turning diagnostic membership into automatic READY eligibility.
- Kept SMC recency, nearest-resistance room, structural invalidation, RR, plan completeness, post-pump rearm, and anti-chase as fail-closed gates.
- Reclassified legacy RSI/Stoch/slow-HTF alignment as context for this narrow lane rather than universal hard blockers.
- Added auditable Telegram material-state store schema 1.1 and excluded non-READY plan-generation churn from dedupe fingerprints.
- Renamed run-local delivery output to `telegram_scan_summary_v3332.json` with explicit counters.
- Added COTI pre-pump contract control and 264-test regression suite.

# 3.3.31

- Added a point-in-time, ATR-normalized S&R zone engine with confirmed pivots, alternating Donchian swings, overlap merging, unique touch/sweep episodes, buffered breaks, role reversal, strength ranking, and nearest-zone selection.
- Added nearest-resistance room gating so a distant daily target cannot bypass a closer active resistance.
- Added lower-timeframe structural invalidation evidence before 1H/4H fallback without relaxing risk or TP caps.
- Made SMC recency-aware: a newer bearish event retires an older bullish CHoCH→BOS sequence.
- Split SMC into bounded structure and execution-readiness scores and added a fail-closed final direction gate.
- Added non-production top-gainer diagnostic admission and candidate-wide SMC/S&R evidence.
- Fixed Telegram material-state deduplication and empty environment-variable loading.
- Added v3.3.31 shadow metrics and 255-test regression suite.

# 3.3.30

- Added point-in-time SMC shadow feature extraction: confirmed pivots, internal CHoCH/BOS, setup structure, EQH/EQL, sweep-reclaim, premium/discount, order blocks, FVGs, and overlap evidence.
- SMC remains shadow-only and does not alter READY eligibility or production thresholds.
- Added private Telegram group delivery for canonical READY signals and optional SMC shadow watches.
- Added Telegram message-thread support and persistent deduplication store.
- Added v3.3.30 shadow collector fields and SMC outcome report.
- Added six regressions; full suite is 246 tests.

## 3.3.29

- Added episode-level positive and negative controls for EDU, BEAMX, OPN, and STEEM.
- Added ordered aggregate-trade replay for exact TARGET_FIRST/STOP_FIRST classification.
- Required an active, fresh impulse episode for Continuation Reclaim.
- Replaced zero-filled median sell-volume with bearish-volume-share contraction.
- Added strict buffered micro-LH breakout acceptance.
- Stabilized structural episode and plan IDs across scan timestamps.
- Added persistent active-plan suppression and continuation production quarantine.
- Added v3.3.29 shadow acceptance with lifecycle-store integration.

## 3.3.28

- Added immutable plan-generation and episode lifecycle metadata.
- Added fail-closed continuation re-arm after invalid-before-fill.
- Prevented re-arm after READY, fill, or STOP_FIRST.
- Rebuilt missed-mover ranking evidence from minute-aligned rolling windows and aggregate trades.
- Added bounded cross-sectional screenshot timestamp inference.
- Added real-market positive-control registry by strategy mode.
- Added one-shot and 24–48h shadow acceptance with lifecycle-store integration.

## Documentation rule from this point forward

Any material Spot PR changing scanner selection, WATCH/ARMED/READY eligibility, generation/rearm semantics, risk, room, TP/SL, lifecycle, Telegram presentation, runtime topology, cutovers, or promotion state must update `CHANGELOG.md`, evaluate/update `README.md` and `RELEASE_MANIFEST.md`, and synchronize the affected domain documentation in the same branch/PR before deployment. See `docs/DOCUMENTATION_SYNC_POLICY.md`.