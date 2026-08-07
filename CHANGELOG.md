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
- Added current-window-only shadow reporting with MFE, MAE, and post-stop path classification.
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

# Changelog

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
- Added one-shot and 24–48h shadow acceptance with conversion and outcome tracking.
- Added v3.3.28 verifier and 232-test regression suite.

## 3.3.27

- Added point-in-time 15m Pump phase and setup-age ownership for PUMP_SQUEEZE/REVERSAL_WATCH.
- Added post-detection aggregate-trade boundary for partial trigger candles.
- Added rolling 24h ranking parity gate for missed-mover replay.
- Added hard streaming revalidation accounting invariant.
- Added v3.3.27 verifier and 225-test regression suite.

## 3.3.26

- Replaced unconditional Pump revalidation with mode-owned closed-candle trigger contracts.
- Added fresh break/reclaim, EMA13 acceptance, bullish close, and volume reacceleration evidence.
- Added local 15M support and ATR-floor invalidation for Continuation Reclaim.
- Added Pullback risk classification for CHOPPY HTF structure with decreasing 4H volume.
- Added RR epsilon and explicit `REWARD_RISK_BELOW_MIN` blocker.
- Split historical quality cohort into positive and negative controls.
- Added adaptive 24h missed-mover backward replay.
- Made ZKC/ZAMA exact-evidence execution fail-fast and no-clobber.
- Added v3.3.26 verifier and 216-test regression suite.

## 3.3.25

- Added point-in-time 15m phase reconstruction during historical Main revalidation.
- Added tightly scoped Pullback recovery-reclaim acceptance for MITO-like setups without globally disabling post-pump protection.
- Added diagnostic Main evaluation after Pump/promotion rejection for ZAMA acceptance forensics.
- Added a nine-symbol Binance Spot missed-mover forensic cohort from the 24 July 2026 user evidence.
- Classified seven screenshot symbols as Binance Alpha/non-Spot and kept them outside the Spot acceptance universe.
- Added v3.3.25 verifier, cohort, ZKC/ZAMA, MITO, and missed-mover harnesses.

## 3.3.24 Hardened R1

- Fixed five deprecated `pd.Timedelta(minutes=...)` constructions in the v3.3.24 test fixture.
- Restored `PYTHONWARNINGS=error::DeprecationWarning` compatibility on the locked VPS dependency set.
- No runtime, strategy, trigger, promotion, risk, or trade-plan changes.

## 3.3.24

- Added production-route historical acceptance: Pump discovery → exact promotion gate → promoted Main → revalidation.
- Added exact checkpoint admission artifacts and a live capture utility; historical spread is never estimated from candles.
- Added complete trade-plan evidence and deterministic blocker ownership at every acceptance checkpoint.
- Added highest-progress checkpoint selection with READY/WAIT/BLOCKED/lane/universe precedence.
- Added MITO 5m/15m trigger and TP1/invalidation touch forensics.
- Fixed false `PUMP_COMPLETED_BEFORE_READY` classification by comparing the checkpoint high with canonical TP1 after candidate revalidation.
- Added `FAIL_BLOCKED_TRADE_PLAN_WITHOUT_REASON` invariant protection.
- Added v3.3.24 local verifier, ZKC/ZAMA production-path harness, and cohort replay wrapper.

## 3.3.23

- Fixed `ModuleNotFoundError: screener_v33` in ZKC/ZAMA replay harness.
- Added script-root bootstrap and wrapper PYTHONPATH defense.
- Added direct execution tests from an unrelated working directory.
- No strategy-domain changes.

## 3.3.22

- Added deterministic no-candidate replay artifacts.
- Added strict ZKC/ZAMA checkpoint-sweep acceptance.
- Added Pullback 15m-setup/5m-execution dual trigger.
- Added 24-hour persistent impulse episode reconstruction.
- Added WAIT_RETEST historical replay support.
- Preserved all trade-plan and anti-chase gates.

## 3.3.21

- Enforced mode-specific Main trigger ownership.
- Fixed Pullback WAIT_TRIGGER being promoted without a valid trigger.
- Added post-pump retrace phase blocking.
- Replaced unproven live before-pump boolean with explicit unknown state.
- Added initial closed-15m impulse discovery.
- Added ZKC and ZAMA replay acceptance checks.
- Preserved continuation micro-LH and anti-chase contracts.

## 3.3.20

- Replaced static full-market Main admission with dynamic nearest-rank
  liquidity admission plus an absolute safety floor.
- Added Pump-to-Main promotion with fail-closed quality gates.
- Added admission provenance and universe metrics.
- Added incremental 15M-only fetch for promoted Pump symbols.
- Added STOP_FIRST forensic artifact generation.
- Preserved all strategy, trigger, trade-plan, and replay rules.

## 3.3.19

- Fixed full-cohort verdict precedence.
- Added deterministic cohort-accounting invariant validation.
- Separated Main risk, blocked trade plan, and blocked R:R.
- Added separate blocked-plan and blocked-R:R artifacts.
- Preserved the legacy combined blocked artifact.
- Kept all v3.3.18 trading behavior unchanged.

## 3.3.18

- Fixed terminal outcomes being misclassified as pending.
- Limited pending classification to `PENDING_INCOMPLETE_WINDOW`.
- Fixed validator and historical-summary accounting.
- Added terminal-success and terminal-failure regression tests.
- Preserved all v3.3.17 trading behavior.

## 3.3.17

- Enforced micro-LH reclaim for continuation READY.
- Added continuation flow/HTF quality gates.
- Added mode-specific risk and TP1 caps.
- Enforced strictly ascending targets.
- Added replay window maturity and pending status.
- Split confirmed failures from pending cohort cases.

## 3.3.16

- Added mode-aware HTF structural invalidation.
- Added minimum ATR invalidation distance for Main plans.
- Added structural 4%/2R target selection.
- Added Main `CONTINUATION_RECLAIM` lane with 5m trigger.
- Added STOP_FIRST-then-target forensic proof.
- Split cohort verdict into structural, target-first, and full-cohort
  acceptance.

## 3.3.15

- Replaced generic Pandas Timedelta construction in historical replay.
- Added exact interval-duration nanosecond mapping.
- Added runtime-wide Timedelta static regression guard.
- Added warning-clean tests for all supported trigger intervals.
- Preserved v3.3.14 live/replay parity behavior.

## 3.3.14

- Added detection-time closed-candle checkpoint.
- Added strategy-owned trigger timeframe mapping for live and replay.
- Added exact historical execution-price provenance.
- Fixed pre-detection invalidation semantics.
- Added post-READY partial-minute aggregate-trade reconstruction.
- Added live/replay parity evidence and cohort acceptance runner.

## 3.3.13

- Added historical Main/Pump READY_SIGNAL state machine.
- Added explicit CLI-derived plan TTL.
- Added invalid-before-ready and pump-completed-before-ready terminal states.
- Added wait-retest-after-chase behavior without generating a chase signal.
- Added post-READY 1m outcome and peak proof.
- Added canonical before-pump and severe-chase replay fields.
- Added historical replay output and acceptance validator.

## 3.3.12

- Added responsive compact Pump Watch rendering.
- Split Pump trade-plan and market-context columns.
- Added stacked rendering for narrow terminals.
- Retained explicit full-table mode.
- Fixed missing scan_metrics in FINALIZING progress writes.
- Hardened threaded streaming tests against hidden exceptions.

## 3.3.11

- Added independent Main/Pump universe and evaluation counters.
- Added exact no-lane-match versus evaluator-error accounting.
- Added Main risk and blocked-reason terminal tables.
- Added canonical scan metrics JSON artifact.
- Added per-lane counters to live progress JSON.
- Fixed stale production record schema version.

## 3.3.10

- Excluded WBTC benchmark proxy from all screening lanes.
- Rejected trade plans whose invalidation is inside the entry zone.
- Tightened READY_SIGNAL canonical geometry.

## 3.3.9

- Added streaming per-symbol revalidation.
- Added main WAIT_TRIGGER promotion eligibility.
- Shared one ticker and one closed-15M fetch across main and pump lanes.
- Added immediate READY_SIGNAL JSONL stream.
- Added separate screened/finalized incremental journals.
- Added fail-closed revalidation error semantics.

## 3.3.8

- Added shared immutable symbol snapshots.
- Added bounded parallel full-market evaluation.
- Added incremental JSONL and progress artifacts.
- Added fresh 15M trigger and ticker revalidation.
- Added canonical READY_SIGNAL output.
- Added pre-entry invalidation and no-resurrection replay semantics.
- Added thread-local HTTP sessions, shared cache locking, and global
  request pacing.

## 3.3.7

- Fixed MIRA regression fixtures failing under Pandas 2.3.3 and
  NumPy 2.5.1 when deprecation warnings are treated as errors.
- Replaced keyword `pd.Timedelta` construction with exact nanosecond
  timestamp arithmetic.
- Removed the same constructor pattern from runtime replay.
- Added dependency lock file and compatibility regressions.

## 3.3.5

- Added exact aggregate-trade fallback for ambiguous 1-minute replay events.
- Continued replay after exact entry fill instead of terminating ambiguous.
- Split main sendable/risk/blocked result semantics.
- Removed stale output files when a result partition is empty.
- Removed NumPy/Pandas generic timedelta deprecation warnings.

## 3.3.4

- Fixed paginated historical fetch being defined outside the client class.
- Added instance-level pagination regression coverage.
- Classified unconfirmed pullbacks with bearish flow as risk.

## 3.3.3

- Added explicit asset taxonomy exclusions for pegged and commodity-backed assets.
- Added kline cache shared across main and Pump Watch scans.
- Added adaptive replay resolution: 1H -> 15M -> 1M.
- Downgraded bearish-flow pullback triggers from READY to WAIT_TRIGGER_RISK.
- Rejected FULL_BEAR and severe-dump Vol Anomaly candidates.
- Added Pump Watch hard-gate precedence and PUMP_SQUEEZE/REVERSAL_WATCH lanes.
- Split sendable, blocked-RR, and pump-risk outputs and counters.

## 3.3.2

- Enforced Pump Watch gates in single-symbol mode.
- Fixed negative 52-week-low distance with current-week closed 1H lows.
- Added new_52w_low and low provenance.
- Added entry-trigger-aware watch replay and terminal replay output.
- Applied max-symbols after lane filtering.
- Rejected VOL_ANOMALY on DISTRIBUTION.
- Suppressed irrelevant main message in pump-only mode.
- Removed pandas test deprecation warning.

## 3.3.1

- Fixed `EvaluationContext() takes no arguments` by applying `@dataclass`.
- Fixed missing `VERSION` import in `BinancePublicClient`.
- Added live and historical CLI bootstrap regression tests.
- Made `--no-pump` and `--pump-only` mutually exclusive.

## 3.3.0

- Closed-candle and point-in-time contract.
- Unified Wilder RSI.
- Fixed EMA200 data sufficiency.
- Hardened VWAP/CVD/BBW/OBV.
- Added actual resistance breakout and pullback curl-up.
- Added structural reference and first-event historical replay.
- Made Pump Watch independent and corrected score maximum to 23.
- Added explicit logging, JSON output, and unit tests.
