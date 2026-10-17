# PR #560 follow-up: Early 1H HL under post-#865/#875 foundation
Date: 2026-10-17
Status: RESEARCH PLAN / NO CODE CHANGE / NO RUNTIME DEPLOY
Branch: research/pr560-post865875-early-hl-foundation-20261017
Research authority: NONE. No READY/PAPER/Telegram/BE/exchange execution or timer modification.

## 1. Why this is new research rather than restoring the old PR

Original PR #560 was closed on 2026-10-03 after a six-symbol replay: baseline A 1/6 TP1-first; B parent inference 1/6 entry and SL-first; C/D no entries. This is valid evidence AGAINST THE SPECIFIC OLD B/C/D DESIGN, not evidence against all causal child-to-parent HL inference. PR #560 predates canonical entry-quality changes in PR #865 (merged Oct 6), lane-native HTF/dual invalidation changes in PR #875 (merged Oct 6 UTC / Oct 7 WIB), and the later canonical MEDIUM/SWING parent-thesis/timing integration in PR #916. Do not rewrite or relabel the original PR #560 outcomes.

Historical PR #560 source baseline: exact head d731c36aa4a94dfae79cb676150a42827a54a36b, research/mtf_parent_structure_v1.py and research/mtf_structure_entry_abcd_replay_v1.py. Current development must pin its own exact Git base SHA, ensure per-module blob parity, and use original immutable records read-only.

## 2. Confirmed root hypothesis: late parent swing anchor

Old infer_parent_candidate() calls tv_hhll_reference(parent_1h, cutoff), then uses only reference.labeled_points[-1], i.e. the latest confirmed 5/5 parent pivot. If that pivot is LOW, the function can ONLY produce a provisional HIGH (HH/LH); it does not track an intervening unconfirmed 1H high AND a subsequent lower-timeframe-confirmed corrective low at the same time. Old Session4 policy B admits ONLY candidate_type == HL and state ending EARLY_VALIDATED. Thus, in a real-time new-HH -> pullback -> young-HL sequence where the 1H high has not yet gained five closed 1H right bars, B can be structurally unable to observe the timely HL candidate. This is a directly source-derived architectural deficiency requiring a failing synthetic causal test; quantitative prevalence in historical records remains UNMEASURED.

Additional old test limitations: six symbols frozen from pre-P0-era point-in-time owner plans, scans only 5m cutoffs between detection anchor and old baseline decision; a mandatory CHoCH-then-BOS 15m + CHoCH 5m chain; entry uses latest 5m close and newly rebuilt plan. These may bias against bounce/reclaim timing or defer first detection. This must be verified with chronological traces, not presumed to explain all 5/6 missed candidates.

## 3. User-defined goal / correct semantics

1H has moved up toward/through recent high (developing HH) and has begun pulling back without confirmed 1H HL. Infer a PROVISIONAL turning zone and HL candidate from CONFIRMED CLOSED 15m and 5m candles immediately, including possibly inside the currently forming 1H candle, rather than waiting for 1H pivot 5/5 confirmation or even two later completed 1H candles. No future candle or retroactive TradingView offset may enter the decision.

Keep separate:
- PARENT_1H_TREND_OR_THESIS: intact / degraded / invalid from its actual 1H-owner support and swing history.
- PARENT_SWING_CANDIDATE: provisional 1H HH, developing correction, provisional 1H HL, early-child validated, extension invalidated, eventually final-1H pivot confirmed. This is a hypothesis, NOT a confirmed 1H HL.
- CHILD_15M: current causal structure (HH+HL, LH+LL, LH+HL compression, HH+LL expansion), S/R role and location, CHoCH/BOS/reclaim/retest/failed-reclaim facts.
- MICRO_5M: reversal/reclaim/BOS/hold/failure and evidence freshness; 1M remains optional micro-confirmation telemetry and does NOT have authority to declare 1H pivot or READY.
- SETUP: WAIT, RECHECK, FAILED, READY-ELIGIBLE ONLY AFTER EXISTING canonical location/room/SL/flow/risk gates. Child execution invalidation is not automatically parent thesis invalidation.

Respect actual lane ownership: #875/#916 parent thesis + entry timing are MEDIUM/SWING canonical, while FAST remains 1H context, 15m primary entry structure, 5m execution. Do not silently alter FAST policy or append a second lane owner.

## 4. Research task sequence (bounded <=20 minute sessions, separate acceptance)

### R1: source/parity forensic + failing tests (FIRST TASK, next session)
- Pin latest main Git SHA and current source blob hashes; map #865 qualification / invalidation improvements, #875 native HTF / dual invalidation and #916 canonical MEDIUM/SWING parent/timing; confirm exact VPS runtime mismatch BEFORE testing.
- Port old PR #560 research code to isolated worktree/branch only, NOT to production, preserving original comparator as control.
- Create explicit RED regression fixture with chronology: last confirmed 1H LOW; post-low 1H developing HIGH that is not 5/5 confirmed; fully closed 15m pullback / 5m reversal; current 1H HL remains unconfirmed. Assert old implementation fails to produce HL at that cutoff; separate negative: micro bounce lacking parent support / failed reclaim is NOT early-valid HL. Ensure all T0 features have source_available_at <= T0 and no incomplete 1H OHLC is used.
- Output: exact test assertions, trace (pivot_at, high_candidate_at, child_event_at, first_hl_observation_at, 1h_final_confirmed_at), and evidence of failure. No score/optimisation yet.

### R2: minimum corrected source model (no promotion)
- Replace the single latest-confirmed-1H-pivot dependence with a causal **two-phase candidate tracker** within existing research structures: last confirmed parent swing + PROVISIONAL_HH_FROM_LTF + correction candidate + PROVISIONAL_HL_AT_CHILD_SUPPORT.
- Maintain invalidation and versioned candidate identity when high extends or support breaks; do not label provisional HH/HL FINAL; require explicit source times, prior comparison pivot, parent support, child CHoCH/BOS/reclaim and current S/R location, not simple majority voting.
- Distinguish support touch/hold/reclaim/retest from structural invalidation and parent thesis health; include closed-15m / closed-5m causal evidence and earliest available_at for each claim.
- Avoid brittle mandatory-all-indicators stack; distinguish valid support bounce vs breakout continuation vs compression. Evidence UNKNOWN -> UNKNOWN/WAIT, never fake valid.
- Keep stop calculation structurally scoped and separate from entry signal; do not optimize SL/TP retroactively or loosen canonical #865 gates.

### R3: frozen A/B/C evidence study (preregister BEFORE outcomes)
- Re-run original #560 cohort only as a historical parity control. New independent, outcome-blind sample must include observations AFTER #865/#875 source changes or replay those versions under correct causal cutoffs, with exact Opportunity+Generation+Episode IDs. Stratify FAST/MEDIUM/SWING, healthy pullback, sideways/compression, resistance trap, broken parent thesis, early genuine leader, and missed-mover negatives.
- A = pinned post-#865/#875/#916 canonical rules and original immutable decision when applicable; B = A plus new research-only parent turning-state evidence (non-gating); C = B plus predeclared structure-location-event entry recheck hypothesis (research only).
- Compare under identical information available at T0, forward candle data unlocked ONLY after prerequisites frozen. Measure candidate recall, time to early support/HL observation, lead vs final 1H 5/5 and baseline READY, first-entry price, invalidation validity, earliest feasible fill, TP1-first/SL-first, MFE/MAE, R:R, after-fee expectancy, false-positive provisional HL, rejected profitable leaders and gate collapse. Ambiguous same-bar hits remain ambiguous.
- Never claim future low/pivot index at earlier T0. Confirmed-future-HL may be a FOLLOW-UP outcome label only, never decision input.

### R4: evaluate GO/NO-GO and separate canonical PR
- Promote only if causal coverage and sample robustness support an actual better entry outcome without destructive false-negative candidate losses, and existing immutable generation/READY ownership and #865 safety invariants remain intact. Otherwise retain candidate as observer/WAIT/RECHECK or reject.
- No automatic reopening/merge of old PR #560. A new implementation PR, additional bounded tests, writer-state checkpoint/restore and exact-source-deploy approval are required for canonical change.

## 5. Non-goals / safety

No new scanner, scheduler, source owner, lane, strategy voting or capital-rotation dependency. No WebAnalisa restart. No service/start/stop, DB/writer mutation, PAPER admission change, Telegram, user execution or trade order. Preserve original #560 negative research evidence. No paid GitHub Actions; use isolated VPS/local tests.

R1 deliverables and outcomes are OPEN, NOT_DONE. This documentation-only branch records the revised hypothesis and work boundary, not a claim that corrected inference has been implemented or backtested.

## 6. Operator-confirmed TradingView source separation — 2026-10-17

**Evidence origin:** operator-provided `hh-script(1).md` and `smc-snr.md`, directly inspected, not a guess based on screenshots. This supersedes any claim that diagonal trendlines come from the HHLL indicator.

| Use | Reference script | Selected method | Confirmation |
|---|---|---|---|
| HH/HL/LH/LL confirmed | `HH & LL Scalper (v6) + Toggles`, `hh-script(1).md` | `ta.pivothigh/ta.pivotlow`, `hl/zz` pivot cleanup and `findprevious()` a–e classification | Left 5 / Right 5, causal `available_at` after rightmost bar closes |
| S/R only | `Smarter SnR (v6 fix)`, `smc-snr.md` | `snrType='Swing HiLo'`; `Period=20`; corrected `fixPh/fixPl` / `f_AA()`, `S1–S3/R1–R3` | 20 / 20; do not treat a confirmed level as known before source `available_at` |
| Trendline only | Same `smc-snr.md` | `periodTL=20`, `srcI='Close Body'`; declining pair of close-pivot highs forms upper line, ascending pair of close-pivot lows forms lower line; `breakUpper/breakLower` and confirmed close-based events | 20 / 20; causal line anchors and generation timestamps required |
| Early swing research | Method from #560, repaired after #865/#875/#916 | Child-TF CHoCH/BOS/reclaim/SR and parent provisional HIGH/LOW tracker | No right-side future candles; always explicitly `PROVISIONAL`, not `CONFIRMED` |

**Source-scope rule:** Do NOT use HHLL indicator's optional horizontal S/R or derive the referenced diagonal trendline from that script. Do NOT import RSI, Stochastic, dashboard, quotes or other `smc-snr.md` widgets into the structure model. The operator reports the `smc-snr.md` S/R and trendline useful on TradingView; this is user experience, NOT proof of BS-ready trading uplift.

**Existing PR #560 implementation reference:** `research/tv_trendline_snr_reference_v1.py` at historical head `d731c36aa4a94dfae79cb676150a42827a54a36b` already contains `TV_TRENDLINE20_CLOSE_BODY_REFERENCE` and `TV_SNR_SWING_HILO20_REFERENCE`. Reuse for exact code-level parity/comparator rather than creating a redundant third indicator engine. Check its Pine-equivalence against the operator's exact file (including pivot offset handling and `f_AA()` adjustment); do not claim equivalence merely because period=20.

**Entry/SL-first research integration:** interpret `HHLL confirmed + Early Structure provisional + active S/R location + trendline trajectory/break/retest + CHoCH/BOS + room/risk` as **sequenced structural evidence**, not numeric voting and not compulsory 20/20 trendline gating. S/R 20/20 and TL 20/20 are confirmed, slow context; no-data/not-yet-confirmed != broken structure. Existing BS ATR-zone S/R remains canonical until a separate versioned evidence-based change passes tests. For early setups whose new parent slope/level cannot be confirmed yet, report provisional child-supported geometry distinctly. Protect economic stop based on exact setup invalidation, not forced tight 5m pivot to manufacture R:R.

**Next test contract:** frozen identical closed candle set; full Pine-v6 HHLL 5/5 parity; full `smc-snr.md` Swing-HiLo20 and Close-Body-Trendline20 parity (separate markers for `pivot_time` and `available_at`); early parent/child provisional replay; then GMX/GTC/AMP/EDU entry-location/SL-first study and independent holdout. No production code, scheduler, writer, or WebAnalisa changes in this update.
