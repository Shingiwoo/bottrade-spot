# BS Structure/HHLL S1 — Baseline and Read-Only Owner Map (2026-10-18 WIB)

**Status:** S1_AUDIT_DONE / HHLL_PARITY_NOT_TESTED / NO_SOURCE_REPAIR / NO_DEPLOY  
**Change ID:** BS_STRUCTURE_REGIME_HHLL_S1_BASELINE_20261018  
**Sector owners:** existing Market Context / Structure / Entry / Qualification / READY; no new decision owner.  
**Scope:** documentation and read-only source/runtime orientation for `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md` (Library, 406 lines).  
**Session boundary:** S1 only; do **not** interpret this note as S2–S11 completed or as authorization to patch PAPER production.

## 1. Objective and Definition of Done

- **Actual problem:** FAST LONG can be READY on 5m bullish HH+HL while the 15m parent remains in a conflicted LH+HL/transition structure; stops in the four reference plans sometimes sit exactly on micro pivots. Need causal TradingView HHLL 5/5 parity and parent/child structure context **before** production entry/SL changes.
- **This session outcome:** freeze an exact Git/source map, inspect active runtime read-only, record known fixtures, and identify the smallest next test task.
- **Allowed scope:** bounded repository docs + read-only GitHub/SentinelX/Binance documentation.
- **Not in scope:** changing HHLL algorithms, READY, frozen plans, SL/TP, Strategy/Profile promotion, WebAnalisa, BE, services, timers, any exchange order.
- **S1 done criterion:** source/ref and limited runtime parity explicitly recorded; S2 test requirements concretely pinned, with unverified areas declared.

## 2. Version/provenance check

| Object | Read-only observation |
|---|---|
| GitHub repository | `Shingiwoo/bottrade-spot` private, branch `main` |
| Exact remote `refs/heads/main` on 18 October | `09e08918a6faae68997198bee314a7a48d9fcf57` (GitHub commit listing **and** `git ls-remote` from VPS agree) |
| Research PR #560 | CLOSED, **not merged**; original A/B/C/D did not demonstrate improvement (B 1/6, C/D 0/6) |
| Research PR #1239 | OPEN DRAFT, research plan only; not a READY owner or approved patch |
| Connected host | `vmi3305168` (`control-plane`), SentinelX agent 0.11.18 |
| Runtime root | `/home/coin_screener_v4_0_0_rc1_1`; directory snapshot, **not** a Git worktree |
| Runtime top-level `SOURCE_GIT_SHA` | `851e6ed825f59e2dd470e81956a220a84fe9269d` (August base manifest, **not a complete inventory of October per-file deployments**) |
| Active owner manifest | `ACTIVE_OWNER.json` still records V4 RC1 source base; live-order flag false in that **historic owner manifest**; not proof of every current writer setting |
| Old Git workspace | `/home/bottrade-spot-sync`, branch `fix/spot-v4-crypto-only-universe-gate-v3-ready-telegram`, HEAD `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` (September), clean but **not** usable as latest `main` |
| Observed systemd timers | `spot-v4-unified-bs-v1.timer` and `spot-v4-canonical-signal-dev-paper-v1.timer`: active at check; corresponding oneshot services: `activating` at instant checked, not terminal-cycle PASS |

**Verified precise module parity:** Git `main` blob `c3b7dcfbabed90b66c31bbfed0cd6a3473e498f9` for `screener_v33/spot_v4/unified_invalidation_research_v1.py` **equals** `git hash-object` of runtime `app/screener_v33/spot_v4/unified_invalidation_research_v1.py`. Runtime SHA256 `c9eddc36ebfd706535e81de653de01043b07be542749c211c56611dbe696b630`.

**LIMIT:** This is **one-file** parity, not runtime global parity. Other modules, active import routing, runtime writer data and service end-to-end behavior were not certified. Do not infer all components match `main`.

## 3. Canonical and indicator reference hierarchy

1. `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `SECTOR_REGISTRY.md`, `CHANGE_CONTROL.md`: exactly one owner; no new scanner, scheduler or separate READY authority. `Strategy`/`Profile` remain unpromoted unless separately evidenced.
2. Library `SOP-ANALISIS-CRYPTO-v2.1.md`: canonical; BTC, USDT.D, market and flow context retained; technical structure is not an independent trade permission.
3. Library `SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md`: experimental/shadow; `RECHECK_ENTRY_NOW` **not BUY**.
4. User's `hh-script(1).md`: TradingView Pine v6 HHLL 5/5 and ZigZag/pivot-state semantics only. Comparator parity is **not yet certified**.
5. User's `smc-snr.md`: separate Swing HiLo20 S/R and Trendline20 Close Body reference only. BS existing ATR-zone support/resistance authority stays unchanged.
6. PR #560 source branch contains research comparator / parent-state proposals, but closed rejected baseline is **not automatically reusable in production**. PR #1239 is draft research.
7. Binance Spot API docs: `GET /api/v3/klines` (REST) provides OHLCV and closeTime; stream `<symbol>@kline_<interval>` includes `k.x` closed-bar boolean. Retain exact event clocks, filter current unclosed bars, and never use visual `offset=-5` as availability time.

## 4. Source-to-owner audit map (initial, not all transitive writers)

| Existing file or component | Current observed/baseline role | S1 decision |
|---|---|---|
| `screener_v33/smc.py` | common swing/SMC helpers | Review exact HHLL semantics in S2 |
| `screener_v33/spot_v4/unified_invalidation_research_v1.py` | 5m/15m structure/invalidation research; file blob parity verified | Do **not** change risk gate in S1 |
| `screener_v33/spot_v4/native_htf_structure_v1.py` | native parent TF geometry | Review per-TF pivot and clock in S2 |
| `screener_v33/support_resistance.py` | existing S/R source | Preserve canonical ATR-zone authority |
| `spot_v4_web/chart_overlays.py` | `PIVOT_SPAN=2`, presentation-only; 2/2 labels are **not** Pine 5/5 authority | Do not equate UI overlay with canonical HHLL |
| `screener_v33/spot_v4/dual_invalidation_v1.py`, `lane_parent_thesis_lifecycle_v1.py`, `lane_entry_timing_v1.py` | execution-vs-thesis invalidation and MEDIUM/SWING parent policy | No change |
| `screener_v33/spot_v4/final_qualification_research_v1.py`, `canonical_bs_plan_ready_v1.py` | existing qualification/immutable plan path | No READY/SL mutation |
| PR #560 `research/tv_hhll_5x5_reference_v1.py`, `research/mtf_parent_structure_v1.py`, `research/tv_trendline_snr_reference_v1.py` | closed research-only reference source | Recover exact branch blobs for S2/S4/S5, not merge wholesale |

`spot_v4_web/chart_overlays.py` has its own simple 2/2 strict extrema rule (`PIVOT_SPAN=2`, previous high/low comparison); this is not proof of ZigZag a–e parity.

## 5. Frozen reference set for later causal replay

From existing read-only forensic documents; **not a new live-fill evaluation**:

| Case | READY WIB | Entry | Frozen SL | TP1 | Historical first-hit proxy |
|---|---|---:|---:|---:|---|
| GMXUSDT | 2026-10-15 19:42:59 | 8.22 | 8.15004 | 8.55 | TP1 first (positive retention control) |
| GTCUSDT | 2026-10-16 02:33:34 | 0.19712 | 0.19483469 | 0.20501 | SL first |
| AMPUSDT | 2026-10-16 05:21:42 | 0.000673 | 0.000655 | 0.000709 | SL first; stop equals raw 5m LL |
| EDUUSDT | 2026-10-16 05:47:48 | 0.0754 | 0.0743 | 0.0785 | SL first; stop equals raw 5m HL |

All four: FAST LONG NORMAL_RETEST original plans. Historical Signal Dev rejected their admission with `SONAR_DECISION_MISSING`; no verified actual fill. **No economic improvement claim** from those four observations. Freeze original timestamp, exchange type Binance Spot, identical causal candle inputs, as-of cutoff and immutable plan ID before B/C replay. Independent positive and negative controls must be preregistered in S8/S9.

## 6. Next exact action — S2 only

Create **RED** parity fixtures using original user Pine code (including `hl/zz`, alternating cleanup, `findprevious()` a–e, equal plateaus, simultaneous pivots, `max_lookback=300`) and exact same closed Binance Spot OHLC.

Minimum event tuple: `symbol, tf, pivot_time, available_at, price, kind, expected_tv_label, bs_label, discrepancy_reason`. Confirm a 5/5 pivot on completion of the 5th right **closed** candle, never retroactively at visual pivot bar. Required cases: same-direction replacement, equal high/low, parent provisional versus confirmed distinction, prefix no future leakage, current unclosed bar exclusion.

Do not begin S3 production rewrite until S2 fixtures reproduce a meaningful baseline discrepancy. Do not implement the old PR #560 all-AND gates, which suppressed useful entries in the bounded sample.

## 7. Session receipt

- `DONE`: exact remote main recorded; canonical source docs and SOP consulted; Binance closed-bar semantics checked; one actual runtime module blob parity PASS; source/owner map and four fixture IDs recorded; service read-only snapshot taken.
- `NOT_DONE`: whole-runtime source parity; exact original Pine event parity; RED tests; historical candle normalization/fixture hashes; S/R20 and trendline20 parity; statistical SL-first improvement; code patch; pytest; deployment; natural-cycle outcome acceptance.
- `CHANGES`: Git documentation on isolated branch only. Existing `main`, VPS source, timers, READY, stop, paper ledger, Telegram, BE and LIVE orders unchanged.
- `TESTS`: NOT_RUN (S1 reconnaissance, documentation-only). This is **not** a green test receipt.
- `RELEASE`: R0 documentation only, no runtime deploy, rollback = discard audit branch/document.
- `NEXT`: S2 parity RED fixture construction on exact source, independent 20-minute session.


## 8. Concurrent-main update discovered before S1 close

After the initial pinned S1 read, `main` advanced to **`9f64f0c9546a8a34a8d92c7d8e0c7b3c8a047414`** via merged PR #1241, which added `docs/operations/BS_P0_RUNTIME_SOURCE_PARITY_INVENTORY_20261018.md` and a bounded eight-file source inventory. Its verified result is **4/8 exact parity; 4/8 scoped drift/review holds**, explicitly including the Native HTF source. No runtime promotion/deployment accompanied that PR.

This does **not** invalidate the previously recorded S1 snapshot `09e08918...` or its independently checked one-file blob match, but `09e08918...` must not be described as the ongoing latest HEAD. **At the beginning of S2 re-pin current `main`; reuse PR #1241's inventory instead of duplicating source-parity audits.** Confirm the already documented Native HTF mismatch and its decision relevance before tests or any change. This S1 branch has not rebased or merged; local CI/governance checks remain pending.
