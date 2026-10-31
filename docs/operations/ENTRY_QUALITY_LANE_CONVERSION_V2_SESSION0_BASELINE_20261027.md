## P7/S13 P7.6 FINAL CLOSEOUT — 31 OCTOBER 2026

**Authoritative current status:** `P7_6_DONE / P7_S13_CLOSED / DOCUMENTATION_ONLY / NO_RUNTIME_CHANGE`.

P7.5 accepted the existing production baseline with exact runtime/source parity and a 556/556 current release gate. P7.6 performs documentation closeout only. Older dated text saying P7/S13 is open, P7.4 is blocked, HAEDAL still awaits receipt reconciliation, or the old English Web hierarchy assertion is unresolved is historical and superseded by the P7.4.1 operator close, P7.5 production acceptance, and this P7.6 closeout.

No automatic P7.7 exists. Natural SWING remains NATURAL_PENDING, Macro remains PARTIAL/non-authoritative, historical broad-suite debt remains archival test debt, and HAEDAL remains one formally closed no-positive-receipt exception; none of these alone reopens P7/S13.

Canonical closeout: `docs/operations/P7_S13_P76_FINAL_DOCUMENTATION_CLOSEOUT_20261031.md`.

---

## P7/S13 P7.5 FINAL PRODUCTION ACCEPTANCE — 31 OCTOBER 2026

**Status:** `PASS_EXISTING_DEPLOY_VERIFIED / CURRENT_RELEASE_GATE_556_OF_556 / NO_APPLICATION_DEPLOY_REQUIRED`

P7.5/S13 verifies the already deployed production system; it does not promote a new strategy, threshold, READY owner, service, timer, Telegram route, BE path or LIVE execution path. Git main at acceptance base is `f97564040b8d62e32d4b6c0f4276660c9e302b2f`. BS/PAPER continue to run immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`; Web continues to run `web-primary4-readable-9933475e-20261031`.

### Exact source/runtime identity

All tracked executable source under `screener_v33` + `scripts` was compared byte-for-byte against the e82d runtime release: **809/809 match, 0 missing, 0 different**. All tracked `spot_v4_web` source was compared against the active Web release: **82/82 match, 0 missing, 0 different**. Git main has no executable core/Web delta from the deployed component sources.

### Current release-gate regression

Current canonical-owner tests were run one file per fresh pytest process to prevent Python module-cache contamination from historical tests:

- canonical/core owner gate: **515/515 PASS** across 29 files;
- current distribution/presentation gate: **41/41 PASS** across 7 files;
- total current release gate: **556/556 PASS, 0 FAIL**.

The only P7.5 source repair is test-only: `test_spot_v4_live_ui_p1_trading_lane_hierarchy_v1.py` no longer anchors layout ordering to the old English heading or four retired macro DOM IDs; it uses the stable semantic `secondaryPaperDetails` ID and current owned selectors. Production Web source was already correct.

### Natural production full-cycle acceptance

Exact e82d Unified BS natural cycle:

```text
start: 2026-10-31 05:55:01 CET
exit : 2026-10-31 05:58:05 CET
Result=success
ExecMainStatus=0
NRestarts=0
```

The next PAPER consumer cycle began only after that producer completion:

```text
start: 2026-10-31 05:58:54 CET
exit : 2026-10-31 05:59:05 CET
Result=success
ExecMainStatus=0
```

This establishes natural producer→consumer ordering rather than comparing a PAPER snapshot that predates BS completion.

Post-cycle state: M21 schema3.1 remains `CANONICAL_ACTIVE`, sole owner `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`, duplicate owner false, generation identity preserved, and symbol-only/future/outcome/retrospective joins false. PAPER schema4.1 has signal_count285, active positions6, duplicate symbols0, one-symbol-one-active-position=true, lifecycle errors0, `PAPER_ONLY`, live_order_change=false and be_mutation=false.

### Current distribution and idempotency

M21 and PAPER ready feeds are byte-identical at SHA256 `34a17aeddf3080e957b2f309a862ab2c93efc4dc2b2b7a8f5344a5da75086832`. All 300 feed rows are accounted: **285 PAPER + 5 explicit rejection + 10 trigger-only + 0 missing**. All PAPER rows preserve exact symbol/OID/GID/plan hash/full canonical plan. Trigger-only rows create no new owner signal/message/capital.

Current economic positions are **6**, and Web exposes the exact same six IDs with exact OID/GID/hash/state/accounting. Stable Web acceptance is HTTP200/FRESH, ready_pending0, decision_authority=NONE, execution_effect=NONE, be_connected=false. Telegram mapping count894 has zero duplicate message owners; all current economic positions have exact public-ID/hash mapping.

Notifier final ownership audit has exactly one unresolved send key: the already formally closed HAEDAL historical case. Six other PREPARED keys are historical edit-attempt identities; none equals the current edit key for any mapped signal. Therefore there is no current Telegram edit outcome uncertainty.

### Safety / airgap

All inspected `bottrade-execute*` units remain inactive; preflight remains disabled; active execution process count is zero. M24/BE remains disconnected and LIVE remains off. No P7.5 application deployment or runtime mutation was required.

M09 current context is causal and complete for required BTC/coin/relative-strength components; USDT.D is now FRESH/FULL telemetry. Macro roadmap remains PARTIAL because calendar/reaction sources are incomplete, but macro carries decision_authority=NONE and is not a canonical READY gate.

### Historical broad-corpus disclosure

A diagnostic glob over all 849 historical `test_spot_v4_*.py` files produced **6885 PASS / 136 FAIL / 6 SKIP**. This corpus contains mutually historical/frozen contracts: old UI asset cache keys/headings/DOM surfaces, old release-lineage pinning, retired research target ladders, synthetic ACL/rollback fixtures, and replay artifacts. It is not treated as the current release gate. Representative current-looking failures were audited: SWING failure was module-cache contamination and passes 2/2 isolated; the old six-target adaptive ladder conflicts with the current structural-target contract; Web failures pin superseded presentation revisions. These historical failures are retained as test-maintenance debt rather than repaired by changing current production semantics.

### Remaining non-blocking observations

- Natural canonical SWING READY/PAPER remains `NATURAL_PENDING`; implementation/causal lane acceptance is already PASS and no event is fabricated.
- Macro roadmap remains PARTIAL/non-authoritative.
- HAEDAL remains one formally closed historical no-positive-receipt case: 190 confirmed/mapped + 1 formally closed + 0 unaccounted. It is not reported as a successful delivery.

**Decision:** P7.5 / S13 current production acceptance is PASS on the existing deployed system. This is an operational correctness/authority/safety acceptance, not a profitability claim.

---

# P7/S13 — P7.4 EXACT DISTRIBUTION PARITY — 31 OCTOBER 2026

**Status:** `CURRENT_PARITY_PASS / HISTORICAL_TELEGRAM_OUTCOME_UNCERTAIN_BLOCKER`
**Runtime change:** none; existing timers only paused/drained/restored for a coherent read-only snapshot.
**BS/PAPER source:** `e82dba912c4107e4db8b9bac3881c5035c913a5d`
**Web runtime:** `presentation/releases/web-primary4-readable-9933475e-20261031`

### Frozen producer/consumer checkpoint

- BS cycle drained with exit0 before snapshot.
- M21 feed: `2026-10-31T04:03:35.339956Z`, signal_count300.
- PAPER: `2026-10-31T04:03:47.856668Z`, signal_count284.
- Exact M21/PAPER ready-feed byte hash: `edddeb972052269821f3c7750d579afad41d99201855d18b7ed75e46f2e1049a`.
- Route accounting: PAPER284 + rejected6 + trigger-only10 = 300, no missing.
- Current M21 READY10: PAPER8 + rejected2.
- Frozen Web: HTTP200/FRESH, canonical-ready cumulative300, open positions5, ready pending0, rotation10, BE disconnected, decision authority NONE, execution effect NONE.

### Exact parity

M21->M22: all 284 PAPER rows preserve signal ID, symbol, OID, GID, plan hash and complete canonical plan. Rejections are explicit and do not mutate the canonical plan. Trigger-only episodes create no second PAPER signal/message and add no capital; they bind to the existing owner signal.

M22->M37: five capital-active positions match exactly across ID/OID/GID/hash/lane/entry/invalidation/exit-profile/position/accounting/target identity. Current states are OPEN4 + PARTIAL_TP1_60=1. Historical Runner replay against deployed adapter: 9/9 CLOSED_RUNNER correctly terminal, realized1.0/remaining0.0.

M22->M23 current economic scope: all five positions have exact broker-owned message, public Signal ID, plan hash, current Runner-V2 presentation revision and normalized lifecycle signature. Legacy observation-active terminal cards are not required to be mass-refreshed; Session-2 contract explicitly kept historical terminal refresh disabled.

### Historical Telegram exception

Telegram cutover: `2026-10-26T10:31:47.210940Z`, baseline93, historical_backfill=false, legacy_message_adoption=false. PAPER totals: 93 pre-cutover + 191 post-cutover. Post-cutover broker mappings: 190 valid, 1 uncertain.

Uncertain owner:
- signal `BSP-8d62c80c8921bcd682da1025`
- symbol HAEDALUSDT
- public ID `BS#900001097`
- notifier send journal state `PREPARED`, message_id=0, no `CONFIRMED`
- later trigger `BSP-ffe519ef873ad2429d62fdf9` received `TRIGGER_TELEGRAM_EDIT_ERROR` because the notifier could not confirm an owned message ID.

The durable broker's documented safety contract says PREPARED without CONFIRMED is OUTCOME_UNCERTAIN and **must not** be automatically retried. Operator-controlled Telegram receipt reconciliation is required. P7.4 intentionally does not guess a message ID, synthesize success or resend.

### Regression

Distribution/read-model suite after correcting one stale test-only schema assertion (`1.2.1 -> 1.5.0`) is **96/96 PASS**. Production candidate-reconciliation owner was already schema1.5.0; no application code changed.

### Disposition

P7.4 automated work is complete. Current production parity is exact. Full historical Telegram exactness remains blocked by one at-most-once uncertain delivery. Carry this blocker into P7.5/S13; do not declare final PASS_DEPLOY_VERIFIED until reconciled or formally closed under the operator reconciliation contract.

---

# P7/S13 — P7.3 NEGATIVE / SAFETY REGRESSION — 31 OCTOBER 2026

**Status:** `P7_3_SAFETY_REGRESSION_PASS / TEST_HARNESS_REPAIR_ONLY / NO_RUNTIME_CHANGE`  
**Source main at start:** `9933475e701fa6043f9472851d651ae20c774a20`  
**BS/PAPER runtime:** immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`  
**Web runtime at audit:** `presentation/releases/web-ux-nav-id-fe44ef18-20261031`  
**Purpose:** prove fail-closed behavior for identity, causality, risk, Runner, Telegram/Web presentation and BE/LIVE airgap. No strategy/threshold/runtime deployment.

## Regression evidence

Primary P7.3 suites completed:

```text
Core negative/risk safety          61/61 PASS
Airgap/delivery/Web fail-closed    50/50 PASS
Telegram broker safety             12/12 PASS
TOTAL PRIMARY SAFETY               123/123 PASS
Critical spotlight                 15/15 PASS (subset, not additive)
```

Critical spotlight covers exact MCID mismatch, future closed-bar rejection, duplicate exact identity, wrong-generation no-symbol-join, anti-chase block, TP1 net<1% rejection, M21 authority fail-close, plan-hash fail-close, Runner fresh-only/non-decreasing ratchet, FAST4h / MEDIUM no-overnight / SWING30d deadlines, Telegram pre-cutover ownership, Web unverified READY-plan suppression, and root/live-cutover preflight refusing authorization.

One Web safety test harness was stale after the production JS owner gained the shared `isCapitalActiveState()` helper and PAPER partial/Runner states. Production behavior was already correct. The Node harness omitted that helper and therefore crashed before asserting anything. The test-only repair mirrors the existing helper semantics; production JS/code is unchanged. Re-run after repair is green.

## Production safety snapshot

At 2026-10-31T02:54:40Z:

- M21 schema3.1: `CANONICAL_ACTIVE`, sole owner `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`, duplicate owner false, generation identity preserved, symbol-only/future/outcome/retrospective reads all false, no LIVE/BE mutation.
- PAPER schema4.1: active positions9, active signals19, duplicate open symbols0, one-symbol-one-active-position=true, lifecycle errors0, `PAPER_ONLY`, live_order_change=false, be_mutation=false.
- Active PAPER symbol-owner audit found zero duplicate symbols.
- Telegram message map cardinality893; zero duplicate (chat,thread,message_id) owners.
- Web current runtime reports HTTP200/FRESH with open_positions9. Its service environment includes `BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY` and `SPOT_V4_WEB_NATIVE_S8_READ_ONLY=READ_ONLY`. Current main vs deployed Web release differs only in later CSS/HTML UX files; the safety JS functions are present in the deployed release.
- All inspected `bottrade-execute*` units are inactive; preflight remains disabled; active bottrade-execute process count=0. M24/BE/LIVE remains disconnected.

Natural fail-closed evidence is also present. Current M19 contained 2 `WAIT_ANTI_CHASE` rows caused by `EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED` and 61 `WAIT_ENTRY_POLICY`. M21 held 57 rows at `WAIT_TARGET_EXIT_PLAN` while keeping only 10 READY. PAPER latest rejected six rows, including SPK/ENA/ZKP/ZEC with `EXECUTION_TP1_CONSUMED`; the gate reports `canonical_plan_mutation=false` and `live_order_change=false`. Legacy synthetic target plans are also explicitly rejected rather than adopted.

## External exchange contract recheck

Official Binance Spot REST documentation rechecked during P7.3. `GET /api/v3/klines` remains IP weight2 and returns explicit close-time with 1m/5m/15m/1h/4h/1d/1w intervals used by the system. Rate-limit handling remains fail-safe: HTTP429 requires backoff, continued requests can trigger HTTP418 auto-ban, and `Retry-After` is supplied. No Binance contract change required a code repair in P7.3.

## Disposition

**P7.3 PASS.** No production safety defect was found. Only the Web test harness was repaired; no application deploy is required. **Historical status at P7.3:** P7/S13 remained open. The stale pre-localization Web layout assertion was later resolved test-only in P7.5; production Web was already correct.

---

# P7/S13 — P7.2 FAST / MEDIUM / SWING LANE REGRESSION — 31 OCTOBER 2026

**Status:** `P7_2_REGRESSION_PASS_WITH_SWING_NATURAL_PENDING`  
**Base main at start:** `009cd8fe1bb64017c78ab8f6bbbea11566e8dca6`  
**Production core:** immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`  
**Runtime mutation:** NONE  
**Application deploy:** NONE  

## Canonical lane contracts verified

Exact production source declares:

```text
FAST   bias 15m | confirmation 5m | entry_trigger 1m
MEDIUM bias 4h  | confirmation 1h | entry_trigger 15m
SWING  bias 1w  | confirmation 1d | entry_trigger 4h
```

FAST 1m remains observational/precision only and cannot independently promote READY. MEDIUM requires supportive 4h+1h context before 15m primary timing. SWING requires closed 1D confirmation; strong 4h alone cannot manufacture SWING, and 5m/15m precision cannot replace the canonical 4h trigger. The 1W role remains the SWING bias/regime source.

Runner V2 production rules were read directly from e82d:

```text
FAST   runner TF=5m | guard=none | ELAPSED 14400s (4h)
MEDIUM runner TF=1h | guard=none | SAME_WIB_DAY
SWING  runner TF=4h | guard=1d   | ELAPSED 2592000s (30d)
```

Deterministic deadline check for TP2 activation at 2026-10-31 10:30 WIB: FAST deadline 14:30 WIB same day; MEDIUM deadline exactly 00:00 WIB next calendar day; SWING deadline 30-Nov-2026 10:30 WIB.

## Regression evidence

Initial broad lane suite exposed 7 failures from 207 tests. Six were confined to `test_spot_v4_medium_swing_canonical_admission_s4_v1.py`: its old qualification fixture had no `entry_support_resistance_geometry`, while current P4/P5 target contract correctly requires real causal structural resistance and forbids manufactured percentage targets. Runtime behavior `WAIT_STRUCTURAL_TARGET_LEVEL` was correct. The test fixture was repaired only by adding causal 15m resistance lines (102/103/104 against entry100); no production module changed.

After fixture repair: targeted S4 file **14/14 PASS**; cross-lane core set excluding unrelated Web UI **204/204 PASS**. A critical spotlight set covering MEDIUM 4h+1h, SWING 1d-before-4h, strong-4h-alone rejection, SWING 5m noncanonical, FAST 1m no-promotion/no-symbol-rebind, FAST Runner4h, MEDIUM no-overnight and SWING30d completed **10/10 PASS**.

The original broad set then became **206 PASS / 1 FAIL**. The remaining failure is not trading-lane logic: `test_spot_v4_live_ui_p1_trading_lane_hierarchy_v1.py` still searches literal English heading `Open PAPER Positions`, while approved Web localization PR #1802 changed the owned heading to `Posisi Simulasi (PAPER) Aktif`. P7.2 does not modify the separate Web test owner; this stale assertion is carried forward for Web/full-system regression cleanup.

## Natural production evidence

Canonical READY history contains 300 READY: FAST289, MEDIUM11, SWING0. PAPER history contains FAST275 and MEDIUM9, SWING0. All **9 MEDIUM PAPER admissions** have exact canonical admission with non-null `parent_thesis_id` and `lane_entry_timing_id`, `execution_effect=PAPER_ONLY`, and `live_order_change=false`. Current lane-parent state also demonstrates fail-closed behavior: current KERNEL MEDIUM parent is INVALID / `canonical_parent_eligible=false`, so no timing row is emitted.

No SWING READY/PAPER event exists yet, therefore **natural SWING production evidence is NATURAL_PENDING**. This is not converted into a fabricated PASS. SWING implementation acceptance is based on exact e82d runtime constants plus causal/fail-closed source tests; natural production confirmation remains pending until the market produces an eligible SWING episode.

## Disposition

P7.2 lane semantics PASS. Test-only fixture repair is required and documented; no application deployment is required. **Historical status at P7.2:** P7/S13 remained open and P7.3 was next. The localized-Web literal assertion was later resolved test-only in P7.5; final P7/S13 acceptance is closed by P7.6.

---

# P7/S13 — P7.1 CANONICAL END-TO-END REGRESSION — 31 OCTOBER 2026

**Status:** `P7_1_REGRESSION_PASS / NO_RUNTIME_CHANGE`  
**Source baseline:** P7.0 Git main `477aa9a8858e5268a01e962aa121efa48681c928`  
**Core runtime source:** `e82dba912c4107e4db8b9bac3881c5035c913a5d`  
**Web runtime source:** adapter `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`  
**Method:** isolated worktree + production-state causal/identity audit through SentinelX; no code/config/service/timer/state mutation.

## Regression result

Targeted canonical regression across Opportunity, Market Context, HTF structure, Stage provenance, Lane timing, Generation, Entry, QIN, Final Qualification, Target/Exit, M21 READY, M22 PAPER, P6 distribution/Web-history and causal provenance completed **375/375 PASS**. A second negative/fail-closed selection focused on identity mismatch, stale/future evidence, symbol/generation mismatch, duplicate/owner conflict, immutable/hash and retrospective guards completed **44/44 PASS**.

The source delta check showed no core `screener_v33`/runtime script changes between e82d and the P7.0 main. The only non-doc runtime-source delta is the already-deployed M37 `spot_v4_web/adapter.py` plus its parity test. Therefore M03→M22 test results exercise the same core code as the immutable production release; M37 parity tests exercise the deployed 2c9 Web adapter.

## Exact authority and causality checks

Current M21 reports `CANONICAL_ACTIVE`, sole owner `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`, `duplicate_ready_owner=false`, `generation_identity_preserved=true`, `symbol_only_join=false`, `future_source_read=false`, `outcome_source_read=false`, and `retrospective_join=false`. The deployed M21 implementation keys plans by exact `opportunity_id + generation_id`, waits on missing exact Phase-6 qualification, and fails closed on `market_context_id` mismatch. M19 similarly rejects lane evidence exact-binding mismatch instead of symbol-joining.

Decision-time replay was evaluated from immutable READY plans plus transition ledgers. Important ledger nuance: M09/QIN/M19 event ledgers are state-change ledgers, so a refreshed market-context ID is not guaranteed to emit a new event when semantic status remains unchanged. P7.1 therefore does **not** require every frozen MCID to have its own state-change event. Exact per-decision binding is established by the immutable M21 plan, the tested fail-closed builder contract, exact OID/GID READY event, and causal source cutoffs contained in the frozen plan. Latest-state joins after READY are explicitly invalid because upstream may legitimately return WAIT after an immutable READY has already been emitted.

## Production consumer boundary sample

At the sampled current M21 state there were 10 current READY rows, all FAST. Every one resolved exactly at M22: **8 admitted** with exact `signal_id + opportunity_id + generation_id + plan_hash`, and **2 explicitly rejected**, with no missing consumer row. SPKUSDT and ENAUSDT were rejected by PAPER execution admission with `EXECUTION_TP1_CONSUMED`; they correctly had no PAPER signal file and no Telegram mapping. All 8 admitted rows had `execution_effect=PAPER_ONLY`, `live_order_change=false`; Telegram mappings existed for those admitted identities. Telegram mapping cardinality was 892 during the audit and may advance naturally.

Current PAPER status: signals283, active positions8, active signals18, duplicate open symbols0, one-symbol-one-active-position=true, lifecycle errors0, PAPER_ONLY, live_order_change=false, be_mutation=false. Web `/api/v3/live-root` returned HTTP200/`UPDATING` during Unified BS writer overlap and exposed open_positions=8, matching PAPER active positions; cumulative canonical READY metadata=300. M21 at that point had current READY10/registry300. Web/Telegram remain consumer/presentation only.

## Disposition

**P7.1 PASS.** No canonical identity/causality/consumer-drop defect was found and no application repair/deploy was required. The active BS one-shot was still `activating` at the closing sample; P7.1 does not relabel that in-progress cycle as completed. P7.1 also does not prove MEDIUM/SWING lane behavior because the current READY sample was FAST-only; lane-specific acceptance is intentionally reserved for P7.2.

---

# P7/S13 — P7.0 FINAL ACCEPTANCE BASELINE FREEZE — 31 OCTOBER 2026

**Status:** `P7_0_BASELINE_FROZEN_AUDIT_ONLY_PASS`  
**Freeze time:** 2026-10-31T01:51:43Z / 31 Oktober 2026 08:51:43 WIB  
**VPS:** `vmi3305168`, SentinelX root-capable audit, READ-ONLY for P7.0  
**GitHub main:** `246959ad41c19d1fec326bdc86e9bc064d445b2c` (PR #1799 closeout docs)  
**Runtime BS/PAPER:** immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`  
**Runtime Web:** `presentation/releases/runner-v2-parity-2c9ca009-20261031`, adapter from `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`  
**Purpose:** authoritative point-in-time baseline for P7.1–P7.5/S13. This is an audit/freeze only: no code, service, timer, state, READY, PAPER, Telegram, BE or LIVE mutation.

## Source precedence and architecture freeze

When older Library snapshots differ, precedence for this P7 baseline is: **exact effective runtime/receipts > current canonical Git contracts > Git main source > dated Library/archive snapshot**. The 31-Oct Library architecture snapshot remains useful for the M01–M40 owner map, but its pre-Runner-V2 runtime SHAs and old structural-only Runner wording are historical. Current Git/runtime supersede them.

Frozen end-to-end owner chain for final acceptance:

```text
M03 Binance/public governed data
 -> M04 Pure / M05 Fresh / M07 FAST sensors
 -> M08 exact Opportunity/Episode
 -> M09 BTC + coin + RS + USDT.D context
 -> M10 Structure -> M11 signed Stage
 -> M12 one canonical Lane; Strategy/Profile remain UNPROMOTED
 -> M13 thesis/profile research -> M14 exact Generation
 -> M18 Entry / QIN within canonical lane
 -> M19 Final Qualification
 -> M20 Target/Exit
 -> M21 sole immutable READY owner
 -> M22 PAPER
 -> M23 Telegram + M37 Web read-only presentation
 -> M24 BE handoff DISCONNECTED
```

Lane invariants at freeze: FAST parent 15m/5m with 1m observational only; MEDIUM 4H/1H/15m; SWING canonical 1W bias -> 1D closed confirmation -> fresh 4H trigger. Systemd flags are `SPOT_V4_FAST_1M_SHADOW_ENABLED=1` and `SPOT_V4_SWING_1W_SHADOW_ENABLED=1`; these flags do not create a second READY owner. P3 independent parallel READY remains NO-GO.

Runner V2 current contract is additive to the existing 60/20/20 allocation: TP2 floor, fresh causal ratchet only upward for Spot LONG; FAST 5m/4h, MEDIUM 1h/same-WIB-day, SWING 4h + 1d guard/30d. Telegram/Web Session-2 parity is already PASS_DEPLOY_VERIFIED and is baseline, not P7 evidence to be re-promoted.

## Exact source/runtime freeze

- Effective BS ExecStart and PAPER ExecStart both resolve to `/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d` and expose `SPOT_V4_S8_EXACT_MERGED_SHA=e82d...`.
- Effective Web symlink resolves to `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/runner-v2-parity-2c9ca009-20261031`.
- Byte parity against Git PASS for deployed M20, M21, M22 module, canonical Signal Dev script and Unified BS scheduler at e82d; Web adapter parity PASS against 2c9.
- GitHub main is intentionally newer than BS/PAPER runtime because main also contains later Web-only and documentation commits. This is not an exact-SHA defect; P7 must compare each runtime component with its own reviewed immutable source.
- Non-authoritative checkout `/home/bottrade-spot-sync` remains detached at `f3190eec848fc2adea86da6c8d7bf7315c219f04` with six pre-existing modified documentation files. Do not reset, sync or treat that checkout as production source during P7.

## Runtime state at freeze

- Unified BS timer: active/running/enabled. Current one-shot was **activating**, triggered 02:50:07 CET; it is not counted as a completed-cycle PASS in this freeze. A previous exact-e82d full cycle is separately documented as SUCCESS.
- Canonical PAPER timer: active/waiting/enabled. Latest sampled PAPER one-shot 02:50:47–02:50:59 CET exited 0.
- Telegram notifier: active/running/enabled; no new notifier path.
- Web service/socket: active/running/enabled. During the active Unified BS writer cycle, `/health` and `/api/v3/live-root` returned HTTP200 with `UPDATING`, which is the expected atomic read contract and is not promoted to FRESH.
- All inspected `bottrade-execute*` intake/preflight/research/shadow/spot-intake services are inactive; preflight is disabled; no active bottrade-execute process was found. M24/BE remains disconnected for P7 baseline.

## Producer/data snapshot at freeze

```text
Pure Discovery       PASS  schema1.0  eligible402 selected60  @01:50:08Z
Fresh Rotation       PASS  schema2.2                     @01:50:09Z
M08 Opportunity      PASS  schema1.4  union67            @01:50:10Z
M09 Market Context          schema1.7  complete67/67      @01:50:11Z
M14 Generation              schema1.6  active36           @01:51:04Z
M18 Entry Policy            schema1.7  entryable4         @01:51:29Z
QIN evidence                 schema2.0  identity verified3 @01:51:30Z
M19 Qualification           schema2.0  qualified2         @01:51:51Z
M20 Target/Exit              schema2.1  admission pass2    @01:51:55Z
M21 Canonical READY          schema3.1  current15 / registry300 @01:51:56Z
```

All sampled producer summaries above report `live_order_change=false`; non-owner stages report no READY/PAPER/Telegram mutation. M21 reports `active_ready_owner=SPOT_V4_CANONICAL_BS_PLAN_READY_V1`, `authority_mode=CANONICAL_ACTIVE`, and supersedes `V4_RC1_PAPER_READY_OWNER`.

PAPER sampled state: schema4.1.0, `PASS_WITH_BLOCKED_ROWS`, signals281, active signals18, active positions8, lifecycle errors0, `PAPER_ONLY`, `live_order_change=false`, `be_mutation=false`. Economic position distribution: OPEN7, PARTIAL_TP1_60=1, CLOSED_RUNNER8 and other terminal histories; no active Runner happened to exist at this exact sample. Telegram mapping cardinality was 890.

## Read-model/source-health freeze

- Web `/api/v3/live-root`: HTTP200 / `UPDATING` during writer overlap, cumulative canonical-ready metadata299, open positions8, rotation candidates10. Do not compare this count transactionally to the concurrently advancing M21 registry while BS is writing; P7.4 will freeze a stable producer/consumer snapshot.
- Sonar: HTTP200, nested UI `FRESH`, source as-of 2026-10-31T01:50:08.670381Z.
- Capital Rotation: HTTP200 outer status FRESH but nested UI `STALE`; source evaluated 2026-10-21T23:03:13.452268Z. This remains a known non-green source, not hidden by top-level health.
- Macro roadmap: HTTP200 `PARTIAL`; W44 missing valid frozen pre-T0 forecast remains historical and must not be backfilled.
- M09 current contexts were complete 67/67 but `usdt_d_shadow_quality=IMMATURE` for all 67 at this sample. P7 must preserve the existing fail-closed/quality semantics; P7.0 does not reinterpret IMMATURE as high-quality evidence.

## SOP / Binance compatibility freeze

SOP `SOP-ANALISIS-CRYPTO-v2.1.md` remains CANONICAL/LATEST for analytical requirements: Binance live priority, BTC+USDT.D market filter, RS-vs-BTC mandatory. `SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md` remains EXPERIMENTAL/SHADOW/NOT CANONICAL; `RECHECK_ENTRY_NOW` is observational and cannot bypass M19/M21.

Official Binance Spot docs rechecked on 31 Oct: `GET /api/v3/klines` remains current, IP weight2, supports 1m/5m/15m/1h/4h/1d/1w and returns explicit close-time; REST still defines 429 for rate-limit excess, 418 auto-ban after continued requests, mandatory backoff and `Retry-After`. Official API changelog latest published entry found was 2026-09-18; no newer documented Spot change invalidates this P7 baseline.

## P7.0 disposition / gates carried into P7.1

**P7.0 = DONE / BASELINE FROZEN.** This is not P7/S13 final PASS and not a trading performance claim. Known non-green facts carried forward explicitly: Capital Rotation STALE, Macro PARTIAL, current USDT.D quality IMMATURE, and the sampled BS cycle still in progress. None is silently repaired in P7.0.

P7.1 must start from this exact architecture/runtime baseline and perform canonical end-to-end regression without new modules/owners. Required invariants: exact OID/GID/MCID/provenance, closed-bar causality, one canonical lane, M19 risk veto, M20 current target contract, M21 sole READY, M22 PAPER-only, M23/M37 consumer-only, M24 disconnected, no hindsight/symbol-only rebind/parallel READY.

---

# BOTTRADE-SPOT — Sesi 0: Frozen Baseline Entry Quality & Lane Conversion V2

**Status:** S0_CAPTURED_GIT_DOC_ONLY / REPLAY_AND_MISSING_FIELDS_OPEN  
**Tanggal capture VPS:** 2026-10-27T15:32:29.383718+00:00 (UTC) / 27 Oct, 22:32 WIB  
**Git parent source:** `3b638a88b328a43ae6c469fedf517a33d39764b3`, `Shingiwoo/bottrade-spot` `main` saat pembekuan branch  
**VPS:** `vmi3305168`, SentinelX `control-plane`, script Python **READ-ONLY** (hanya membaca tujuh event ledger existing).  
**BS executable saat pemeriksaan status service:** `/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12` (jangan disamakan dengan source Git).  
**PAPER executable:** `/opt/bottrade-spot/releases/7b4630fb10839b8288270e72a276db5aa777138b` (observasi dari systemd).  
**Operator evidence:** `kendala-saat-ini.md`, audit 27 Okt 2026, ~3.593 baris, diberikan owner; klaim hasil future candle / MFE/MAE/realized dalam berkas **belum direplay ulang di S0**.

## Batas arsitektur dan keputusan

Ini pembekuan evidence dan regression fixtures, **bukan** perubahan trading logic, threshold, signal, ready owner, timers, atau PAPER/LIVE authority. Berlaku `docs/canonical/CHANGE_CONTROL.md`, hard-freeze 24 Okt (existing-only), `SECTOR_REGISTRY.md`, SOP Library V2.1 canonical, addendum entry timing V2.2 **SHADOW/NOT CANONICAL**. Satu M21 sole READY authority; `LIVE_TRADING=false`, `BLOCK_LIVE_ORDER=true`. FAST 1M observational post-M19, SWING 1W shadow OFF; keduanya **bukan** trigger READY saat capture.

**Hypothesis taxonomy dari operator audit:** HUMA=M08/M14 continuity; NIL-27=QIN lane; OSMO=M19 resistance; ANIME-26=negative-control valid veto; DODO=execution drift; MEDIUM/SWING=underproduction dan arbitration review. *Hipotesis tidak berarti root cause final atau otorisasi melonggarkan gate.* Outcome setelah anchor adalah **label outcome-only**, tidak boleh memasuki causal input.

## Fixture cohort (14 symbol, 11 anchor cases langsung dibekukan)

Case ID: TREE, BMT, DODO-A/B/27, ERA-25, NIL-25/27, OSMO-26, HUMA-27, ANIME-26/27, HAEDAL, ONT, REZ, DASH, AVA, FF. TREE/HAEDAL/ONT/REZ/DASH/AVA/FF dan initial BMT/ERA yang belum memiliki **window point-in-time tunggal** dari operator audit dicatat sebagai `WINDOW_TO_BE_PINNED`, tidak dibuat-buat anchor-nya. NIL-25 dan NIL-27 harus tetap dua fixture terpisah, demikian pula dua fase ANIME.

| Fixture (anchor) | Exact Opportunity ID | M14 generation (near anchor) | M18 | QIN | M19 | M21 |
|---|---|---|---|---|---|---|
| DODO-22-A (22 Oct, 14:40 WIB) | `UO-7450f2b13cdff8d246e1` | `UG-769f23a2e991c740e733` | ENTRYABLE_RESEARCH_CANDIDATE @0.02132 → WAIT_RETEST (time ordered; see JSON) | 22 Oct, 14:39 WIB IDENTITY_EVIDENCE_VERIFIED FAST_BREAKOUT [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 22 Oct, 14:40 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 22 Oct, 14:40 WIB CANONICAL_READY |
| DODO-22-B (23 Oct, 00:10 WIB) | `UO-7450f2b13cdff8d246e1` | `UG-5742b719cfaa6d499711` | ENTRYABLE_RESEARCH_CANDIDATE @0.02189 → WAIT_RETEST (time ordered; see JSON) | 23 Oct, 00:09 WIB IDENTITY_EVIDENCE_VERIFIED FAST_BREAKOUT [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 23 Oct, 00:10 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 23 Oct, 00:10 WIB CANONICAL_READY |
| DODO-27 (27 Oct, 08:12 WIB) | `UO-57f5e0d28981da004822` | `UG-30678b28df3598e26ed6` | ENTRYABLE_RESEARCH_CANDIDATE @0.02379 → WAIT_RETEST (time ordered; see JSON) | 27 Oct, 07:41 WIB IDENTITY_EVIDENCE_VERIFIED FAST_PULLBACK [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 27 Oct, 08:12 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 27 Oct, 08:12 WIB CANONICAL_READY |
| BMT-25 (25 Oct, 23:02 WIB) | `UO-d61471a68dcfbfa5dd76` | `UG-f64be7f869ac2e0e7fec` | 25 Oct, 22:56 WIB ENTRYABLE_RESEARCH_CANDIDATE @0.02992 | 25 Oct, 22:56 WIB IDENTITY_EVIDENCE_VERIFIED FAST_PULLBACK [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 25 Oct, 23:02 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 25 Oct, 23:02 WIB CANONICAL_READY |
| ERA-25 (25 Oct, 22:57 WIB) | `UO-bd74b1a6b3a95dfa5ef6` | `UG-d0ec861d4442fe16f574` | 25 Oct, 22:32 WIB ENTRYABLE_RESEARCH_CANDIDATE @0.0747 | 25 Oct, 22:50 WIB IDENTITY_EVIDENCE_VERIFIED FAST_PULLBACK [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 25 Oct, 22:57 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 25 Oct, 22:57 WIB CANONICAL_READY |
| NIL-25 (25 Oct, 22:42 WIB) | `UO-0c1852673dd5057f3820` | `UG-76eeea354d160719c391` | ENTRYABLE_RESEARCH_CANDIDATE @0.08511 → WAIT_RETEST (time ordered; see JSON) | 25 Oct, 22:41 WIB IDENTITY_EVIDENCE_VERIFIED FAST_BREAKOUT [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 25 Oct, 22:42 WIB QUALIFIED_RESEARCH_CANDIDATE [PHASE5_ENTRYABLE,POST_PHASE6_ACTIVATION_CANDIDATE] | 25 Oct, 22:42 WIB CANONICAL_READY |
| NIL-27 (27 Oct, 11:12 WIB) | `UO-56e6d197be08b7bd5525` | `UG-8cfcc31c85d6e9781b6e` | WAIT_RETEST → ENTRYABLE_RESEARCH_CANDIDATE @0.08834 (time ordered; see JSON) | 27 Oct, 11:12 WIB WAIT_STRATEGY_PROFILE [NO_REVIEWABLE_MATCH] | 27 Oct, 11:13 WIB WAIT_LANE_EVIDENCE [CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE] | 27 Oct, 11:05 WIB WAIT_TARGET_EXIT_PLAN |
| OSMO-26 (26 Oct, 12:18 WIB) | `UO-8536483c261229ef7faa` | `UG-12f9790951868d6b84c1` | ENTRYABLE_RESEARCH_CANDIDATE @0.0496 → WAIT_RETEST (time ordered; see JSON) | 26 Oct, 12:17 WIB IDENTITY_EVIDENCE_VERIFIED FAST_PULLBACK [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 26 Oct, 12:18 WIB WAIT_ACTIVE_RESISTANCE [WAIT_INSIDE_ACTIVE_RESISTANCE] | 26 Oct, 11:11 WIB WAIT_TARGET_EXIT_PLAN |
| HUMA-27 (27 Oct, 10:44 WIB) | `UO-fc092dc0eb6662c35764` | `NULL / belum tercatat` | 27 Oct, 10:44 WIB WAIT_RETEST | — | 27 Oct, 10:45 WIB WAIT_ENTRY_POLICY [PHASE5_NOT_ENTRYABLE] | 27 Oct, 10:45 WIB WAIT_TARGET_EXIT_PLAN |
| ANIME-26 (26 Oct, 02:17 WIB) | `UO-48eafa93113956c122bb` | `UG-2b4c6eee19a6ddb15ceb` | 26 Oct, 02:16 WIB ENTRYABLE_RESEARCH_CANDIDATE @0.00292 | 26 Oct, 02:16 WIB IDENTITY_EVIDENCE_VERIFIED FAST_PULLBACK [EXACT_OPPORTUNITY_GENERATION_IDENTITY,EXACT_MARKET_CONTEXT_ID] | 26 Oct, 02:17 WIB WAIT_ACTIVE_RESISTANCE [WAIT_INSIDE_ACTIVE_RESISTANCE] | 25 Oct, 23:34 WIB WAIT_TARGET_EXIT_PLAN |
| ANIME-27 (27 Oct, 07:22 WIB) | `UO-88e2b0f68d420f9458f7` | `UG-31c69fc42ab8dcdc0b4d` | 27 Oct, 07:22 WIB WAIT_RETEST | — | 27 Oct, 07:24 WIB WAIT_ENTRY_POLICY [PHASE5_NOT_ENTRYABLE] | 27 Oct, 07:24 WIB WAIT_TARGET_EXIT_PLAN |

**Cara membaca tabel:** untuk tiap owner diambil event **exact opportunity_id yang sama**; kolom selain M18 memilih event pertama hingga 20 menit sesudah anchor bila ada, jika tidak event terakhir tepat/sebelum anchor. Khusus M18, transisi sebelum→sesudah dicetak jika status berubah; entry yang sempat ENTRYABLE lalu kembali WAIT_RETEST tidak berarti READY historis invalid. Ini *bukan* satu snapshot transaksional semua owner karena proses asynchronous; verifikasi urutan serta closed-candle cutoff wajib pada replay. Dokumen tidak melakukan symbol-only join untuk menetapkan keputusan. Beberapa field kosong berarti `NOT_CAPTURED`, bukan dianggap PASS.

## Bukti kekinian M21: event `CANONICAL_READY_EMITTED`, bukan keuntungan/PAPER

| Symbol | Emitted READY (ledger saat capture) | ID signal / waktu pertama (jika ada) |
|---|---:|---|
| TREEUSDT | 0 | Tidak tercatat dalam file yang dibaca |
| BMTUSDT | 1 | `BSP-784223946dbfde80abeaa17a` 25 Oct, 23:02 WIB |
| DODOUSDT | 3 | `BSP-d766f0af64c48db2c06e4ff2` 22 Oct, 14:40 WIB |
| ERAUSDT | 1 | `BSP-5f10ed1d3c205a0efd93737e` 25 Oct, 22:57 WIB |
| NILUSDT | 1 | `BSP-3795abe5f0cdc50e08712dcc` 25 Oct, 22:42 WIB |
| OSMOUSDT | 0 | Tidak tercatat dalam file yang dibaca |
| HUMAUSDT | 2 | `BSP-8b63bc8aee36aa74a7a5578d` 23 Oct, 16:50 WIB |
| ANIMEUSDT | 0 | Tidak tercatat dalam file yang dibaca |
| HAEDALUSDT | 0 | Tidak tercatat dalam file yang dibaca |
| ONTUSDT | 0 | Tidak tercatat dalam file yang dibaca |
| REZUSDT | 2 | `BSP-9147b5dcd9057437ecbcc5ec` 25 Oct, 11:32 WIB |
| DASHUSDT | 3 | `BSP-d37e419a82797c1880aebade` 22 Oct, 23:42 WIB |
| AVAUSDT | 1 | `BSP-34d083a2dcc8263a671d6cd3` 23 Oct, 19:51 WIB |
| FFUSDT | 0 | Tidak tercatat dalam file yang dibaca |

Jumlah merupakan **event yang ada di file saat diambil**, bukan jumlah trade yang actionable sekarang, bukan PAPER fill, bukan jumlah alert Telegram, dan bukan sample profit/win-rate. Khusus **HUMAUSDT**, dua READY di ledger adalah **episode historis** (bukan bukti HUMA-27 pukul 10:43 WIB menjadi READY); jangan melakukan symbol-only join lintas episode. `M21 latest_summary` saat pemeriksaan awal S0 melaporkan `canonical_ready_registry=127`, `canonical_ready_current=5` pada 2026-10-27T15:22:07Z; snapshot ringkasan ini berasal dari siklus yang berbeda dari manifest event hash di bawah.

## Frozen provenance manifest — exact source event ledgers

| Owner | Size bytes | SHA-256 (ledger event pada saat baca) | mtime UTC |
|---|---:|---|---|
| M08 | 4010534 | `1458c474ccc9f2c13c8429d9fd41670ea08590b5432c1bf3fece75af4f6df130` | 2026-10-27T15:31:44.121114+00:00 |
| M14 | 8070426 | `623d4f10309bf6f4ba93d7b0d0407bf9a0012066e6380060209b0b3d3841b16f` | 2026-10-27T15:27:54.009355+00:00 |
| M18 | 8825937 | `11ac94f9e91008084c26e0dafca77be1c548acdef18a3d8219516986927e3cfc` | 2026-10-27T15:28:27.650174+00:00 |
| QIN | 9006700 | `1de969226c5a375a3070c5a185e627e82dfd85a1f532cc8fc658cbefff6881d3` | 2026-10-27T15:29:02.350986+00:00 |
| M19 | 8186029 | `de1785a4aed6fa688ff8745ac67124425c4d263ff7f7ba610a56bc230b92a85c` | 2026-10-27T15:29:23.628872+00:00 |
| M20 | 2811196 | `911b9b026953971f965ef76d28abe0aaab7020811d43425a7df298124cdf8d59` | 2026-10-27T15:29:29.503840+00:00 |
| M21 | 3540044 | `6f1ee2002de74f18a1485b00c16e56d89f28c098f182d120df89ecd48ee1e0a8` | 2026-10-27T15:29:30.959832+00:00 |

File dibaca secara read-only dari prefix `/var/lib/bottrade-spot-s8/bs/research/<owner>/events.jsonl`. Karena writer live, **file on-disk dapat terus bertambah/rotasi setelah capture**. SHA di sini mengikat bytes tepat saat dibaca; evidence mini-fixture tersalin secara statis di bawah. Jangan memperlakukan hash hari esok berbeda sebagai bukti korupsi tanpa memeriksa event append/rotation. Tidak dilakukan penyalinan/penulisan file ke BS atau perubahan hak akses.

## Frozen exact event slices (point-in-time audit fixtures)

Di bawah ini ada event last-at-or-before dan first-within-20m-after untuk *exact opportunity ID*, termasuk UTC dan reason code maksimum tujuh item per event. Jika reason code dipotong dalam slice ditandai `reason_codes_partial=true`; **event lengkap tetap harus dibaca dari ledger yang di-hash sebelum replay**. Slice sebelum/sesudah adalah *audit evidence*, bukan legal future input untuk keputusan historis.

```json
[
 {
  "case": "DODO-22-A",
  "symbol": "DODOUSDT",
  "anchor_utc": "2026-10-22T07:40:00Z",
  "opportunity_id": "UO-7450f2b13cdff8d246e1",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-22T07:38:20.949683+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "episode_index": 2
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-21T22:39:02.386566Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T07:39:47.173631Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.02132
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-22T07:42:05.987696Z",
     "event": "ENTRY_POLICY_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T07:39:47.776156Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_BREAKOUT",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T07:20:26.188351Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-22T07:40:31.520394Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-21T22:40:42.230784Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-22T07:40:33.874807Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-21T22:40:45.948213Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-d766f0af64c48db2c06e4ff2"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-22T07:40:34.824938Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-769f23a2e991c740e733",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-d766f0af64c48db2c06e4ff2"
    }
   }
  }
 },
 {
  "case": "DODO-22-B",
  "symbol": "DODOUSDT",
  "anchor_utc": "2026-10-22T17:10:00Z",
  "opportunity_id": "UO-7450f2b13cdff8d246e1",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-22T10:38:24.911658+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "episode_index": 2
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-22T17:28:36.468543+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "episode_index": 2
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-22T17:08:50.523749Z",
     "event": "FRESH_GENERATION_OPENED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "generation_seq": 2,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T17:09:25.260209Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.02189
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-22T17:16:38.563801Z",
     "event": "ENTRY_POLICY_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T17:09:25.946936Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_BREAKOUT",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-22T08:20:25.474066Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-22T17:10:28.556779Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-22T08:20:28.235019Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-22T17:10:36.577551Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-22T08:20:29.437425Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-c527e512942ff701e6a29920"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-22T17:10:37.638862Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-7450f2b13cdff8d246e1",
     "generation_id": "UG-5742b719cfaa6d499711",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-3d3f92f0c21ba5783ee8afac"
    }
   }
  }
 },
 {
  "case": "DODO-27",
  "symbol": "DODOUSDT",
  "anchor_utc": "2026-10-27T01:12:00Z",
  "opportunity_id": "UO-57f5e0d28981da004822",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T00:24:14.408477+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "episode_index": 15
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T20:10:16.243443Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-27T00:41:45.855160Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.02379
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T01:21:57.506049Z",
     "event": "ENTRY_POLICY_STATE_CHANGED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-27T00:41:46.614656Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_PULLBACK",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-27T00:48:47.497058Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "lane": "FAST",
     "qualification_status": "WAIT_EXECUTION_READINESS",
     "reason_codes": [
      "WAIT_5M_RECLAIM_OR_HL"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T01:12:06.485751Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T20:11:21.893771Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T01:12:11.064090Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T20:11:23.054623Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-95acfd0df303033d2d0db7c0"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T01:12:12.225505Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-57f5e0d28981da004822",
     "generation_id": "UG-30678b28df3598e26ed6",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-95acfd0df303033d2d0db7c0"
    }
   }
  }
 },
 {
  "case": "BMT-25",
  "symbol": "BMTUSDT",
  "anchor_utc": "2026-10-25T16:02:00Z",
  "opportunity_id": "UO-d61471a68dcfbfa5dd76",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T16:00:13.959169+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "episode_index": 10
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T15:55:49.875152Z",
     "event": "FRESH_GENERATION_OPENED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:56:10.326283Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.02992
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:56:11.202032Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_PULLBACK",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:57:20.036757Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "lane": "FAST",
     "qualification_status": "REJECT_RESEARCH_CANDIDATE",
     "reason_codes": [
      "SPOT_SYMBOL_NOT_TRADING"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-25T16:02:40.683448Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T15:57:23.409719Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T16:02:44.108506Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T15:57:24.695091Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-784223946dbfde80abeaa17a"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T16:02:45.681911Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-d61471a68dcfbfa5dd76",
     "generation_id": "UG-f64be7f869ac2e0e7fec",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-784223946dbfde80abeaa17a"
    }
   }
  }
 },
 {
  "case": "ERA-25",
  "symbol": "ERAUSDT",
  "anchor_utc": "2026-10-25T15:57:00Z",
  "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:09:33.830763+00:00",
     "event": "OPPORTUNITY_EPISODE_RESET",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "episode_index": 7
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T16:00:13.959169+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "episode_index": 7
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:10:09.899061Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:32:56.582742Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.0747
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:50:55.191012Z",
     "event_type": "QUALIFICATION_EVIDENCE_STATE_CHANGED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_PULLBACK",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:51:12.813334Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "lane": "FAST",
     "qualification_status": "WAIT_ACTIVE_RESISTANCE",
     "reason_codes": [
      "WAIT_BREAKOUT_ACCEPTANCE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-25T15:57:20.036757Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:11:26.853808Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T15:57:23.409719Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:11:28.556174Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-5f10ed1d3c205a0efd93737e"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T15:57:24.695091Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
     "generation_id": "UG-d0ec861d4442fe16f574",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-5f10ed1d3c205a0efd93737e"
    }
   }
  }
 },
 {
  "case": "NIL-25",
  "symbol": "NILUSDT",
  "anchor_utc": "2026-10-25T15:42:00Z",
  "opportunity_id": "UO-0c1852673dd5057f3820",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:09:33.830763+00:00",
     "event": "OPPORTUNITY_EPISODE_RESET",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "episode_index": 8
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:10:09.899061Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:41:28.254529Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.08511
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-25T15:50:54.415156Z",
     "event": "ENTRY_POLICY_STATE_CHANGED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:41:29.075123Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_BREAKOUT",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T15:37:20.648279Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-25T15:42:33.524344Z",
     "event": "QUALIFIED_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "lane": "FAST",
     "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
     "reason_codes": [
      "PHASE5_ENTRYABLE",
      "POST_PHASE6_ACTIVATION_CANDIDATE",
      "MARKET_CONTEXT_CAUSAL_COMPLETE",
      "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
      "DUAL_INVALIDATION_MODEL_ACTIVE",
      "EXECUTION_INVALIDATION_SELECTED",
      "FAST_THESIS_INVALIDATION_NON_BLOCKING",
      "…"
     ],
     "reason_codes_partial": true
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:11:26.853808Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T15:42:36.723573Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T14:11:28.556174Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-3795abe5f0cdc50e08712dcc"
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-25T15:42:38.067367Z",
     "event_type": "CANONICAL_READY_EMITTED",
     "opportunity_id": "UO-0c1852673dd5057f3820",
     "generation_id": "UG-76eeea354d160719c391",
     "plan_status": "CANONICAL_READY",
     "signal_id": "BSP-3795abe5f0cdc50e08712dcc"
    }
   }
  }
 },
 {
  "case": "NIL-27",
  "symbol": "NILUSDT",
  "anchor_utc": "2026-10-27T04:12:00Z",
  "opportunity_id": "UO-56e6d197be08b7bd5525",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T04:03:59.923935+00:00",
     "event": "OPPORTUNITY_EPISODE_RESET",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "episode_index": 21
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T04:16:32.071356+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "episode_index": 21
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T04:05:04.263375Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-27T04:05:27.855885Z",
     "event": "ENTRY_POLICY_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "entry_policy_status": "WAIT_RETEST"
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T04:12:49.422425Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.08834
    }
   },
   "QIN": {
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T04:12:50.157082Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "evidence_status": "WAIT_STRATEGY_PROFILE",
     "reason_codes": [
      "NO_REVIEWABLE_MATCH"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-27T04:05:54.104637Z",
     "event": "FINAL_QUALIFICATION_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T04:13:13.379289Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "qualification_status": "WAIT_LANE_EVIDENCE",
     "reason_codes": [
      "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"
     ]
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T04:05:57.036982Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T04:05:58.386056Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-56e6d197be08b7bd5525",
     "generation_id": "UG-8cfcc31c85d6e9781b6e",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-33b689e28acee83aa1badea2"
    }
   }
  }
 },
 {
  "case": "OSMO-26",
  "symbol": "OSMOUSDT",
  "anchor_utc": "2026-10-26T05:18:00Z",
  "opportunity_id": "UO-8536483c261229ef7faa",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T04:09:25.667149+00:00",
     "event": "OPPORTUNITY_EPISODE_RESET",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "episode_index": 9
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T04:09:57.621074Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-26T04:21:14.091249Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.0496
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-26T05:21:20.303613Z",
     "event": "ENTRY_POLICY_STATE_CHANGED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-26T05:17:42.067589Z",
     "event_type": "QUALIFICATION_EVIDENCE_STATE_CHANGED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_PULLBACK",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-26T04:22:05.873196Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "qualification_status": "WAIT_LANE_EVIDENCE",
     "reason_codes": [
      "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-26T05:18:29.842885Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "lane": "FAST",
     "qualification_status": "WAIT_ACTIVE_RESISTANCE",
     "reason_codes": [
      "WAIT_INSIDE_ACTIVE_RESISTANCE"
     ]
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T04:11:00.480556Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-26T04:11:01.835467Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-8536483c261229ef7faa",
     "generation_id": "UG-12f9790951868d6b84c1",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-b2e8975433e607175f77e10a"
    }
   }
  }
 },
 {
  "case": "HUMA-27",
  "symbol": "HUMAUSDT",
  "anchor_utc": "2026-10-27T03:44:00Z",
  "opportunity_id": "UO-fc092dc0eb6662c35764",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T03:43:27.683890+00:00",
     "event": "OPPORTUNITY_CREATED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "episode_index": 17
    },
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T03:51:38.889978+00:00",
     "event": "OPPORTUNITY_LEFT_CURRENT_UNION",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "episode_index": 17,
     "reason_codes": [
      "FAST_STRENGTH_NOT_PRESENT_CURRENT"
     ]
    }
   },
   "M14": {
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T03:44:36.246530Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "generation_seq": 0,
     "lifecycle_state": "WAIT_RETEST_CANDIDATE"
    }
   },
   "M18": {
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T03:44:56.085308Z",
     "event": "ENTRY_POLICY_INITIALIZED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {},
   "M19": {
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T03:45:06.847354Z",
     "event": "FINAL_QUALIFICATION_INITIALIZED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    }
   },
   "M20": {
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T03:45:11.124379Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    }
   },
   "M21": {
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T03:45:12.334920Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-fc092dc0eb6662c35764",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-771e14e8a8d095d6e0caa727"
    }
   }
  }
 },
 {
  "case": "ANIME-26",
  "symbol": "ANIMEUSDT",
  "anchor_utc": "2026-10-25T19:17:00Z",
  "opportunity_id": "UO-48eafa93113956c122bb",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T07:55:06.982823+00:00",
     "event": "SOURCE_PROVENANCE_CHANGED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "episode_index": 6
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T16:33:46.362297Z",
     "event": "FRESH_GENERATION_OPENED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T19:16:36.952820Z",
     "event": "ENTRYABLE_RESEARCH_CANDIDATE_OPENED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
     "candidate_entry_reference": 0.00292
    }
   },
   "QIN": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T19:16:37.731863Z",
     "event_type": "QUALIFICATION_EVIDENCE_INITIALIZED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
     "primary_cell": "FAST_PULLBACK",
     "lane": "FAST",
     "reason_codes": [
      "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
      "EXACT_MARKET_CONTEXT_ID",
      "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
      "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
      "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
      "POINT_IN_TIME_PROFILE_RECOMPUTE",
      "OUTCOME_FEEDBACK_FORBIDDEN"
     ]
    }
   },
   "M19": {
    "last_at_or_before_anchor": {
     "evaluated_at": "2026-10-25T19:03:27.121149Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    },
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-25T19:17:02.769491Z",
     "event": "FINAL_QUALIFICATION_STATE_CHANGED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "lane": "FAST",
     "qualification_status": "WAIT_ACTIVE_RESISTANCE",
     "reason_codes": [
      "WAIT_INSIDE_ACTIVE_RESISTANCE"
     ]
    }
   },
   "M20": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T16:34:45.160367Z",
     "event_type": "FINAL_TARGET_EXIT_STATE_CHANGED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    }
   },
   "M21": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-25T16:34:46.465309Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-48eafa93113956c122bb",
     "generation_id": "UG-2b4c6eee19a6ddb15ceb",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-f87812ed3095dddf4df67e52"
    }
   }
  }
 },
 {
  "case": "ANIME-27",
  "symbol": "ANIMEUSDT",
  "anchor_utc": "2026-10-27T00:22:00Z",
  "opportunity_id": "UO-88e2b0f68d420f9458f7",
  "streams": {
   "M08": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T00:20:39.698983+00:00",
     "event": "OPPORTUNITY_EPISODE_RESET",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "episode_index": 8
    }
   },
   "M14": {
    "last_at_or_before_anchor": {
     "observed_at": "2026-10-27T00:21:59.803454Z",
     "event": "GENERATION_LIFECYCLE_INITIALIZED",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "generation_id": "UG-31c69fc42ab8dcdc0b4d",
     "generation_seq": 1,
     "lifecycle_state": "GENERATION_ACTIVE_RESEARCH"
    }
   },
   "M18": {
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T00:22:35.073378Z",
     "event": "ENTRY_POLICY_INITIALIZED",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "generation_id": "UG-31c69fc42ab8dcdc0b4d",
     "entry_policy_status": "WAIT_RETEST"
    }
   },
   "QIN": {},
   "M19": {
    "first_within_20m_after_anchor": {
     "evaluated_at": "2026-10-27T00:24:01.212083Z",
     "event": "FINAL_QUALIFICATION_INITIALIZED",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "generation_id": "UG-31c69fc42ab8dcdc0b4d",
     "qualification_status": "WAIT_ENTRY_POLICY",
     "reason_codes": [
      "PHASE5_NOT_ENTRYABLE"
     ]
    }
   },
   "M20": {
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T00:24:03.988966Z",
     "event_type": "FINAL_TARGET_EXIT_INITIALIZED",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "generation_id": "UG-31c69fc42ab8dcdc0b4d",
     "target_exit_status": "WAIT_FINAL_QUALIFICATION"
    }
   },
   "M21": {
    "first_within_20m_after_anchor": {
     "observed_at": "2026-10-27T00:24:05.208827Z",
     "event_type": "CANONICAL_PLAN_PENDING_INITIALIZED",
     "opportunity_id": "UO-88e2b0f68d420f9458f7",
     "generation_id": "UG-31c69fc42ab8dcdc0b4d",
     "plan_status": "WAIT_TARGET_EXIT_PLAN",
     "signal_id": "BSP-3c35c90a13c0268f2b830ddd"
    }
   }
  }
 }
]
```

## Pembatasan coverage dan kebutuhan saat sesi berikut

- Source yang benar-benar di-hash di S0: M08, M14, M18, QIN, M19, M20, M21. Tidak ada hash/raw export historic untuk Sonar V1, external Sonar, Binance Spot klines per anchor, market context M09, M11, atau Telegram/PAPER ledger (akses yang tersedia saat ini belum menghasilkan forensic frozen evidence lengkap).
- Maka timestamp `first_detected`, `first_sonar`, `first_fast_strength`, `market_context_id`, `M20 full completion`, `Telegram message_id`, `PAPER fill`, `+4/+8/+10`, first actionable 1M price, MFE, MAE, stop/TP event order, fee/slippage, dan realized PnL adalah `NOT_INDEPENDENTLY_VERIFIED_IN_S0` kecuali terlihat eksplisit dalam slice.
- Metodologi replay berikutnya: historical as-of join `opportunity_id + generation_id + market_context_id`, prior closed bars only; first forward 1M **proxy** terpisah dari actual PAPER admission/fill; horizon 6H FAST, hingga 48H MEDIUM dan 7D SWING (right-censor yang belum matang). Outcome digunakan setelah keputusan untuk scoring, **tidak** digunakan memilih setup/gate. Jangan tunjukkan total current READY sebagai sinyal perdagangan.
- Untuk Sesi 1 fokus **M08 opportunity continuity HUMA**, bandingkan natural valid recovery vs invalid episode, gunakan frozen exact fixture ini. Sesi 0 **tidak** membenarkan langsung mengubah threshold RS, resistance gate, global TTL, lane primary arbitration, 1M/1W authority, atau M20 FULL_TP1.

## Kriteria S0 dan keadaan pekerjaan

- [x] Git parent SHA dan service executable SHA dipisahkan.
- [x] Ledger M08/M14/M18/QIN/M19/M20/M21 dibaca read-only, bytes + SHA-256 direkam.
- [x] Fixture NIL-25/27, OSMO-26, HUMA-27, ANIME-26/27, DODO-27, BMT-25, ERA-25 dan DODO-22 A/B dipisah pada exact OID & anchor UTC.
- [x] Positive/negative control didefinisikan tanpa mengubah keputusan historis.
- [ ] Bukti Sonar, Binance after-candle, MFE/MAE, PAPER & Telegram end-to-end exact per fixture belum dibekukan; **BLOCKED / NEXT EVIDENCE** (bukan PASS penuh).
- [ ] Tree/other unscoped anchor time harus dipin ke sumber alami, bukan ditebak.
- [ ] QA source/Git docs, merged-published commit, dan checkout VPS receipt perlu dicatat setelah commit bila ada.

**Safety:** no runtime mutation, no new service/timer/module, no LIVE or BE cutover, no backfill and no reclassification of historical READY. `S0_CAPTURED` **bukan** `S0_ALL_EVIDENCE_COMPLETE`.

---

## Sesi 1 — M08 HUMA continuity: forensic NO-GO (27 Oktober 2026)

**Status:** `AUDIT_PASS_NO_CODE_CHANGE / REPAIR_NO_GO_UNPROVEN_THESIS_CONTINUITY`. Audit read-only atas satu masalah sesuai roadmap V2. **Tidak ada klaim M08 entry-recall telah membaik.**

### Gejala dan ledger production

Host `vmi3305168` via SentinelX, aktif release S8 BS `/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12`; source **yang benar-benar dibaca dari release ini**, `app/screener_v33/spot_v4/unified_opportunity_v1.py`, SHA256 `1f0e1af7c238566b15ccd51af900b42242da97a083e13e01a01fa34d7deb80a4`. Workspace lama `/home/coin_screener_v4_0_0_rc1_1/app/.../unified_opportunity_v1.py` **berbeda** (SHA256 `4da5e5c7488f5923515a3826a20a7ec88aaf52b0838450dffdb9848f0b0af0ac`); replay awal workspace lama **tidak dipakai sebagai sign-off**.

| HUMA time UTC / WIB | M08 event | Exact opportunity | Evidence |
|---|---|---|---|
| 2026-10-27 03:43:27Z / 10:43:27 WIB | `OPPORTUNITY_CREATED` | `UO-fc092dc0eb6662c35764` (#17) | `FAST_STRENGTH_EPISODE_CHANGED`, source `[FAST_STRENGTH]`, FSI `FSI-1cb9f10e8efb1af3e69d`, Pure anchor absent |
| 03:51:38Z / 10:51:38 WIB | `OPPORTUNITY_LEFT_CURRENT_UNION` | same #17 | `CURRENT_UNION_MEMBERSHIP_ENDED`, FAST episode CLOSED |
| 03:56:21Z / 10:56:21 WIB | `OPPORTUNITY_CREATED` | `UO-e7620f214c3b8b3fa250` (#18) | `FAST_STRENGTH_EPISODE_CHANGED`, new FSI `FSI-e5085a659b691677c5a9`, Pure absent |
| 04:03:59Z / 11:03:59 WIB | `OPPORTUNITY_LEFT_CURRENT_UNION` | same #18 | FAST episode CLOSED |
| 04:11:16Z / 11:11:16 WIB | `OPPORTUNITY_CREATED` | `UO-78cdd146f7d4ff3d296f` (#19) | `FAST_STRENGTH_EPISODE_CHANGED`, new FSI `FSI-2a7c100e600c430f4839`, Pure absent |
| 04:23:13Z / 11:23:13 WIB | `OPPORTUNITY_LEFT_CURRENT_UNION` | same #19 | FAST episode CLOSED |

These are **natural-production records**, not historical entry reconstructions. The reason for leaving the union is the source pulse closing, **not a 24-hour opportunity timeout**. Historical HUMA M21 READY from other episodes cannot be joined to these HUMA-27 episodes.

### Code/contract comparison

Exact production `build_registry()` sets `fast_episode_changed` from the current versus historical FAST episode ID; `identity_reset = pure_episode_changed or (fast_episode_changed and not fast_refresh_on_pure)`. The protection `fast_refresh_on_pure` requires the **prior active PURE_BS source** with the **same native Pure anchor**. For HUMA #17–19 the current and prior sources are FAST-only, so this protection does not apply. This behavior matches `docs/canonical/sectors/OPPORTUNITY.md` (FAST-only/new Pure/changed native anchors keep prior reset behavior). A return in under 24h alone is **not** permission to merge distinct FAST native episodes. At 2026-10-27 10:51:38Z a later FAST pulse on HUMA accompanied **stable active Pure BS**, and M08 naturally emitted `FAST_EPISODE_REFRESH_PURE_BS_THESIS_CONTINUES` on the **same** `UO-ac6a1607c792d13deded` (episode #21), demonstrating this protection actually works.

### Reproduction/QA (read-only, exact active release code)

A short synthetic sequence was executed by direct in-memory import of `/opt/bottrade-spot/releases/8e5ad3e.../app/screener_v33/spot_v4/unified_opportunity_v1.py` (no writes): **5/5 checks PASS**:
- FAST-only new episode after source disappearance => new OID with `FAST_STRENGTH_EPISODE_CHANGED`;
- source disappeared => current union empty;
- existing Pure anchor stable across FAST ID rotation => same OID, `FAST_EPISODE_REFRESH_PURE_BS_THESIS_CONTINUES`;
- genuine Pure native anchor changed => OID reset, `PURE_NATIVE_EPISODE_CHANGED`;
- all cases `ready_mutation=false`.

This proves deterministic contract behavior, **not** that FAST-only pulses were the same market thesis, not a repaired recall result and not a production deploy.

### Decision, acceptance and safety

**NO-GO for code repair in this session.** Root of *observed OID churn* identified (FAST-only native episode changes and source union exits), but there is **no as-of causal evidence** that #17–19 were the same valid persistent structural thesis. Preserving identities by merely lengthening TTL, ignoring FAST episode ID, or reusing prior Generation risks stale-identity or phantom-READY violations. No broadening of Pure selected eligibility and no new system/service/canonical authority is authorized.

Further evidence needed **within this one issue** before considering a minimal existing-owner patch: frozen as-of Pure selected/not-selected provenance, M10/M11 causal structural reset/reclaim for each gap, closed-candle 15M/5M point-in-time, FAST episode close conditions, and a negative control where independent thesis must reset. If unable to prove same thesis, preserve current behavior and stop. Do not claim Sesi 1 repair PASS, do not proceed to code mutation on inference from future +8.8% HUMA move.

**Git/source vs runtime:** source Git main docs update is not BS deployment; no BS/PAPER/M21/Web/Telegram service/timer restart, no LIVE/BE activity, no historical ledger mutation. Binance Spot public API reference/changelog was checked; this audit makes **no** requests and changes **no** Spot endpoint, weight, candle or order behavior.

---

## Sesi 2 — M14 Generation/Rearm HUMA–ANIME–REZ (27 Oktober 2026)

**Status:** \`AUDIT_PASS_NO_M14_CODE_REPAIR\`; \`CONVERSION_OUTCOME_STILL_OPEN\`. Read-only investigation in one bounded session. M14 was not changed because the investigated *HUMA generation_seq=0* followed the upstream M13 disposition. No target/threshold/gate adjustments, restart or production code deployment.

**Sources and authority:** Git main at session start \`eeed561fb67dc20cd443a6d65fa8137f7b7300a7\`, \`docs/canonical/CHANGE_CONTROL.md\`, \`docs/canonical/sectors/OPPORTUNITY.md\`, Library SOP \`SOP-ANALISIS-CRYPTO-v2.1.md\` (canonical) and V2.2 timing (shadow only). SentinelX \`control-plane\` on VPS \`vmi3305168\` inspected actual active BS release \`/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12\`, not detached legacy workspace. Production M14 \`app/screener_v33/spot_v4/unified_generation_requalification_v1.py\` SHA256 \`fd0bc6b9e001c58d6f8b8a9ae1a2dcc91ec4c1382992ea8db1bcea09f52de25f\`; legacy app SHA256 \`a0a2996fc6cb9533346db24e11f04105670b9eae0f47827db7109d18d9a13e43\` differs and **must not** be used as proof of deployed behavior. Exact M13 production SHA256 \`af721b1b55eec0a05d300ec9b728efc56dff73b6b11591c7be22c6c3a11345a6\`.

Official Binance Spot market-data documentation \`https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market\`, generic rate/429/418 \`https://developers.binance.com/en/docs/products/spot/rest-api\`, and Spot changelog \`https://github.com/binance/binance-spot-api-docs/blob/master/CHANGELOG.md\` reviewed for source currency. Public changelog page reported last updated 2026-09-18 at audit; **no Binance network requests made from production, no market-data transport modified**.

### Natural ledger evidence — UTC is authoritative

| Case | M08 exact opportunity | M13 natural event | M14 natural event | M18 natural event | Assessment |
|---|---|---|---|---|---|
| HUMA #17, Oct27 03:43–03:45Z (10:43–10:45 WIB) | \`UO-fc092dc0eb6662c35764\` | 03:43:46, \`WAIT_RETEST_CANDIDATE\`, \`geometry_complete=true\`, \`micro_guard_state=CLEAR\` | 03:44:36, \`WAIT_RETEST_CANDIDATE\`, \`generation_seq=0\` | 03:44:56 \`WAIT_RETEST\` | Correct M14 response to upstream M13 wait |
| HUMA #18, Oct27 03:56–03:58Z | \`UO-e7620f214c3b8b3fa250\` | 03:56:48 \`WAIT_RETEST_CANDIDATE\` | 03:57:40 \`generation_seq=0\`, wait | 03:58:07 wait | Separate native FAST-only episode; no illicit Generation reuse |
| HUMA #19, Oct27 04:11–04:13Z | \`UO-78cdd146f7d4ff3d296f\` | 04:11:37 wait | 04:12:25 \`generation_seq=0\`, wait | 04:12:49 wait | Same ownership/phase order |
| ANIME Oct27 #8 | \`UO-88e2b0f68d420f9458f7\` | 00:20:59 \`DEEPER_STRUCTURAL_ANCHOR_CANDIDATE\`, \`micro_guard_state=HIGH_MICRO\` | 00:21:59 \`UG-31c69fc42ab8dcdc0b4d\` \`generation_seq=1\` ACTIVE; 01:36:10 invalidated | 00:22:35 WAIT_RETEST, 01:36:35 WAIT_REQUALIFICATION | Generation did form; neither claim that it was READY nor that it missed move at that point |
| REZ Oct27 | \`UO-aced6b224a6ef9fbb6a3\` | 04:04:18 \`DEEPER_STRUCTURAL_ANCHOR_CANDIDATE\`, \`micro_guard_state=ELEVATED_MICRO\` | 04:05:04 \`UG-e0f5077f3107c3a62c81\` ACTIVE | 04:07:35 \`ENTRYABLE_RESEARCH_CANDIDATE\`; 05:03:20 WAIT_RETEST | M14 did not globally suppress Generation or M18 conversion |

These are asynchronous **natural** events and exact opportunity identity, not a single atomic snapshot. M08 Sesi 1 explains why HUMA #17–19 are different FAST-only episodes; they cannot be joined by symbol to historical HUMA READY. Old and new Generation IDs cannot be spliced across Opportunity resets.

### Causal root within the scoped observation

Deployed M14 \`_initial_row\` validates geometry and positive reference above both 5M generation / 15M thesis anchor, but **explicitly blocks Generation opening** when M13 \`research_disposition == WAIT_RETEST_CANDIDATE\`. For an already open Generation, \`_transition_row\` holds frozen anchors until genuine 5M/15M invalidation or valid requalification; it does not casually widen stops or borrow another OID's Generation.

Deployed M13 \`_research_disposition\` has a **3.0% research thesis-risk ceiling** (\`RESEARCH_THESIS_RISK_CEILING_PCT=3.0\`), separate from the M14 *3% anti-chase premium research watch*. For the **03:43:46Z HUMA event**, M13 recorded complete geometry, CLEAR micro guard and WAIT_RETEST. Following that M13 decision tree, the 15M thesis risk exceeded its 3% research ceiling; the event did **not** include the exact historical risk value. A **later** 15:51Z M13 current snapshot for a **different HUMA opportunity** reported 15M risk approximately 8.453%, not valid for backfilling the 03:43 historical value. Do not claim a numeric 03:43 risk without replaying that exact input cutoff.

Notable research distinction: M14 opens a *research* Generation on the \`DEEPER_STRUCTURAL_ANCHOR_CANDIDATE\` M13 disposition if geometry is valid (ANIME/REZ natural cases). This is not canonical READY, and downstream M18/M19 must still reject unqualified timing/risk. Treat its precision/false-positive economics as a **separate evidence question** before changing eligibility in either module.

### Scoped replay — exactly deployed M14 code

An ephemeral Python script loaded the exact production \`unified_generation_requalification_v1.py\` via \`importlib\` and fed six synthetic in-memory cycles; **10/10 deterministic assertions passed**:
1. M13 WAIT_RETEST with valid geometry -> M14 \`generation_seq=0\`, \`WAIT_RETEST_CANDIDATE\`.
2. Valid initial M13 candidate -> active Generation seq1 with correct owner.
3. Generation ID is stable for same exact OID and seq.
4. M13 DEEPER structural candidate -> research Generation, but no READY authority.
5. Already-active Generation remains immutable even if current M13 transitions to WAIT_RETEST; M18 can independently wait.
6. Reference crosses frozen 5M generation anchor -> terminal Generation / WAIT_REQUALIFICATION.
7. Reference crosses frozen 15M thesis anchor -> THESIS_INVALIDATED_RESEARCH.
8. Different OID creates a different Generation, not reuse.
9. Future-dated M13 upstream rejected (\`PHASE4_UPSTREAM_FROM_FUTURE\`).
10. All cases preserve \`ready_mutation=paper_mutation=telegram_mutation=live_order_change=false\`.

Replay used fabricated test fixtures only **in memory**. No generated READY is a production signal; the PASS figure measures code contract consistency, not hit-rate, early entry recall, an improvement in MFE, or deployment acceptance.

### Decision and next owner

**NO-GO for speculative M14 repair**: no evidence that its \`generation_seq=0\` on HUMA is a defect. Root of the observed wait comes from M13 risk/retest disposition, while ANIME and REZ demonstrate M14 Generation activation works. Altering M14 to ignore M13 \`WAIT_RETEST_CANDIDATE\`, weakening the 3% ceiling, reusing stale Generation, or suppressing the negative control is not justified by this dataset and violates the existing risk boundaries. Sesi 2 intentionally ships **documentation only**.

For **Sesi 3**, per original roadmap, examine M18 \`WAIT_RETEST\`→\`ENTRYABLE\` timing on the same exact OID+Generation with contemporaneous M13 evidence; start ANIME Oct27 \`UG-31c69f...\`, REZ Oct27 \`UG-e0f507...\`, HUMA #17–19 with \`generation_seq=0\` as **upstream-blocked controls**, plus ONT. Avoid claiming M18 can fix HUMA with no current Generation. Need actual as-of closed-candle replay and economic positive/negative controls before any change. Correct any current-state claims only from fresh VPS receipts.

**Deploy/rollback:** source code and live services/timers **not changed**. Documentation-only Git merge means source-of-record update, not BS deployment; on VPS \`/home/bottrade-spot-sync\` was detached at \`cf68150209bd...\`, not silently synced. Rollback this section by reverting its documentation-only commit. Status stays \`AUDIT_PASS_NO_M14_CODE_REPAIR\`; entry-conversion repair and economic impact \`NOT_VERIFIED\`.

---

## Sesi 3 — M18 Entry Maturity, frozen-entry drift, and causal decision boundary (28 October 2026 WIB)

**Status:** `S3_AUDIT_PASS_REPLAY_66_OF_66 / ENTRY_CONVERSION_REPAIR_OPEN`. One bounded session, **production read-only and Git documentation-only**. Scope is the existing M18 Phase-5 research entry policy. No code mutation, no newly authorized threshold, no READY/PAPER/BE/LIVE change. The apparent anti-chase gap below is reproducible but not authorization to convert an observational threshold into a canonical admission hard gate.

### Provenance

GitHub `Shingiwoo/bottrade-spot` baseline `main=9a229e2049b78f5e7b212c8c4f6afad87bd25c49`; `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/sectors/ENTRY.md`, `docs/canonical/sectors/OPPORTUNITY.md`, Library `SOP-ANALISIS-CRYPTO-v2.1.md` canonical and `SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md` **SHADOW/NOT CANONICAL**. Official Binance Spot General REST/API market-data documentation and Spot changelog reviewed: no request, endpoint, transport, live candle, or order behavior changed.

VPS SentinelX `control-plane`, active Unified BS release `/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12`; production source `app/screener_v33/spot_v4/final_entry_policy_research_v1.py`, **SHA256 `cc918b66a2c5b8541e7530a11a24780fb7ace6f5ae4ef82c9add03d13f16214d`**. M14 runtime SHA256 `fd0bc6b9e001c58d6f8b8a9ae1a2dcc91ec4c1382992ea8db1bcea09f52de25f`. The Git repo checkout at `/home/bottrade-spot-sync` was **clean, detached at `cf68150209bd`**; do not claim merged Git documentation exists in that stale checkout or claim app deploy.

### Historical exact-identity lane conversion — event ledger

| Case | M14 exact Generation | M18 decision (UTC) | M19 result (UTC) | Interpretation |
|---|---|---|---|---|
| HUMA 27 Oct 03:43Z | `UO-fc092dc0eb6662c35764`, `generation_seq=0` | 03:44:56Z `WAIT_RETEST` | 03:45 approx upstream wait | M13/M14 had no active Generation, M18 cannot originate one |
| ANIME 27 Oct 00:21Z | `UO-88e2b0f68d420f9458f7`, `UG-31c69fc42ab8dcdc0b4d`, seq1 | 00:22:35Z `WAIT_RETEST`; after invalidation 01:36:35Z `WAIT_REQUALIFICATION` | `WAIT_ENTRY_POLICY` | Generation exists but M13 `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE`/micro guard not yet suitable for M18 ENTRYABLE; replay must not invent an entry |
| REZ 27 Oct 04:05Z | `UO-aced6b224a6ef9fbb6a3`, `UG-e0f5077f3107c3a62c81` | 04:07:35Z `ENTRYABLE_RESEARCH_CANDIDATE`; 05:03:20Z `WAIT_RETEST` | downstream may reject independently | M18 can mature then return to wait without changing the frozen Generation |
| ONT 27 Oct 10:53Z | `UO-ea1db2bffa243473a793`, `UG-3116ebf36a2fc6623d9a` | 10:53:43Z `ENTRYABLE_RESEARCH_CANDIDATE`, frozen origin 0.0484 | 10:55:07Z `WAIT_LANE_EVIDENCE` (canonical lane reviewable owner missing) | ONT's remaining blocker was M19/QIN lane, not M18 |

The ONT cohort has no M21 READY for this exact OID in inspected events. Events are produced asynchronously; times and stages must not be treated as one atomic snapshot. The historical ANIME-26 resistance veto remains a **negative control**: later favorable price motion must not retroactively establish safe entry.

### Reproducible anti-chase evaluation gap — current same-cycle M14/M18/M19/M21

At exact **M14 `2026-10-27T18:42:44.481488Z` → M18 `2026-10-27T18:43:08.695257Z`**, verified `M18.upstream.evaluated_at == M14.evaluated_at` (same exact input cycle). **66 opportunities** checked by exact `opportunity_id`, with no symbol-only cross-episode joins.

| Coin and exact immutable Generation | Origin | M18 observed reference | Drift (observed / origin − 1) | M14 anti-chase | M18→M19→M21 |
|---|---:|---:|---:|---|---|
| LSKUSDT `UO-ff2782934520439541c5` / `UG-e8bfd3525a36cad2c440` | 0.160000 | 0.170200 | **+6.375%** | `NOT_EVALUATED` | `ENTRYABLE` → `WAIT_ACTIVE_RESISTANCE` → `WAIT_TARGET_EXIT_PLAN` |
| SYNUSDT `UO-0385d1e02ff87c7f3e37` / `UG-fc37d512ccea33985d53` | 0.175420 | 0.180700 | **+3.009919%** | `NOT_EVALUATED` | `ENTRYABLE` → `QUALIFIED_RESEARCH_CANDIDATE` → **`CANONICAL_READY`** |

Both M18 rows have `candidate_entry_reference` at the **frozen origin**, not the later observed market price. Both M18 entries emit `ANTI_CHASE_NOT_BLOCKING`. LSK is correctly blocked by downstream resistance. SYN's M21 READY is an **immutable plan signal**, **not evidence of PAPER admission, an actual fill at observed price, executable effective R:R or a real order**; do not classify it as unsafe live execution or profitable/losing trade without PAPER/price admission trace.

M18 `_classify` explicitly blocks `anti_chase.state=CHASE_PREMIUM_WITHOUT_REBASE` as `WAIT_REBASE` but does not block `NOT_EVALUATED`. Meanwhile, M14 can leave `anti_chase.state=NOT_EVALUATED` during an already-active Generation without a new actionable Sonar request, even though M18 computes and reports **current `entry_drift_pct_from_origin`**. This **explains** the observed output but does not settle whether effective R:R or fill admission is violated.

**Crucial policy boundary:** M14's `REENTRY_PREMIUM_WATCH_PCT=3.0` is explicitly **research telemetry** (`canonical_threshold=false`). Hard-coding `if drift >=3: WAIT_REBASE` into M18/M19/M21 would silently promote a noncanonical watch threshold into trading authority, violate freeze/change control, potentially suppress a valid future retest back to the frozen entry, and lacks 5M/15M closed-candle/effective-execution negative-control evidence. **NO GO for this speculative patch.** The precise outstanding owner issue is anti-chase evaluability (`NOT_EVALUATED` versus `CLEAR` or `CHASE_PREMIUM_WITHOUT_REBASE`) and consumer PAPER fill/entry-distance enforcement; it is not proof of an actual unprotected market fill.

### Exact deployed-code regression and parity

A temporary **in-memory, no-write** Python replay dynamically loaded the exact deployed M18 source, read the matching M14 `latest.json` and M18 `latest.json`, preserved production watermark and timestamps, and re-built `build_entry_policy_registry`.

- **66/66** exact OID M18 output statuses equal production; **66/66** frozen candidate entry references equal production.
- **13/13 scoped assertions PASS:** OID parity; status parity; origin parity; natural SYN +3.009919% and LSK +6.375% with `NOT_EVALUATED` remain ENTRYABLE (current behavior, **not** a security/pass assertion); explicit `CHASE_PREMIUM_WITHOUT_REBASE` blocks as WAIT_REBASE; M13 `WAIT_RETEST` blocks; M13 `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE` blocks; HIGH_MICRO blocks; missing Generation blocks; pre-activation Generation is observation-only; future M14 input fails closed; and READY/PAPER/Telegram/LIVE mutation flags all stay false.
- The test validates **code/determinism and the evaluation gap**, **not** real 1m/5m fills, optimized entry precision or improved trading results.

### Closure / next bounded action

**M18 conversion itself is functioning on REZ and ONT; no verified missing M18 maturity event on the inspected cases.** The important **anti-chase evaluability gap remains OPEN**: determine from existing PAPER consumer plus frozen plan and 1m/5m closed-candle timing whether SYN was actually admitted/fillable >3% away, or its entry order remained bounded to the frozen level. Then repair **one existing owner in-place only if actual harmful behavior is proven**; keep structural/HTF/active-resistance/risk checks. This may be handled under roadmap **Sesi 8 Execution anti-chase / effective R:R**; it must not be prematurely "fixed" in the S3 M18 audit by elevating a research-only threshold. For the next roadmap **Sesi 4**, isolate QIN/M19 lane-review continuity on exact ONT (and NIL-27), but do not claim a resolution to SYN admission.

**No app deployment or service restart; no Git source code change; no evidence-ledger mutation.** Git documentation update may be merged separately but **VPS checkout remains behind** unless separately synced and verified. Outcome: `AUDIT_PROVEN / BEHAVIOR_GAP_REPRODUCED / REPAIR_NOT_DONE / PROFIT_NOT_VERIFIED`.

### Sesi 3 — Git documentation VPS read-back after PR #1732

**2026-10-27 ~18:54 UTC / 28 October ~01:54 WIB (operator follow-up inside the same bounded session).** PR #1732 merged to GitHub `main` at `5973435255f6a18f17762f2154100a34c081990e`. A read-only SentinelX non-root Git checkout attempt was blocked by existing filesystem ACLs: `screener_v33/` is root-owned mode `0700`; non-root `git status/diff` can falsely report tracked files as deleted because they cannot be traversed. **Do not cite that non-root diff as real data deletion.** Root-only read-back confirmed `screener_v33/__init__.py` and deployed-policy source files exist; `git status --porcelain=v1` was clean and `HEAD` remained `cf68150209bd5ad13b84b1d4dffde7d8ed79d464` after the rejected checkout.

Then the already-authorized SentinelX `sudo` capability was used **only for an existing Git checkout refresh** under `/home/bottrade-spot-sync`. Preconditions: `git status --porcelain` empty; current HEAD exact `cf68150209bd5ad13b84b1d4dffde7d8ed79d464`; `origin/main` exact `5973435255f6a18f17762f2154100a34c081990e`. Command `git -C /home/bottrade-spot-sync checkout --detach 5973435255f6a18f17762f2154100a34c081990e` **PASS**, then verify `HEAD` SHA, S3 heading in actual checked-out documentation and clean Git working tree **PASS**. Rechecked BS timer and PAPER timer **active/enabled**; Unified BS was within its normal running cycle. **No deployment from checkout to active immutable release path, service restart, LIVE order or PAPER mutation.** The later Git doc verification commit will require a corresponding clean checkout refresh; final Git SHA/VPS state should be checked together before claiming docs closure.

Sesi 3 **documentation-delivery status** now includes actual VPS checkout evidence; **entry-conversion CODE REPAIR remains OPEN**. Rollback for docs only: clean detached checkout to prior SHA; do not roll back BS release because it was never redeployed in S3.

---

## Sesi 4 — QIN/M19 Lane Review Continuity: ONT + NIL-27 (28 October 2026)

**Status:** \`S4_AUDIT_PASS / NO_QIN_M19_CODE_REPAIR / LANE_WAIT_PROVEN_CAUSAL\`. One bounded session. Existing QIN Final Qualification Evidence and M19 Final Qualification were inspected against exact OID+Generation production ledgers, canonical qualification contract, exact deployed source, and targeted regression tests. **No Lane, Strategy, Profile, READY, PAPER, Telegram, BE, LIVE, threshold, service or timer behavior was changed.**

### Source/runtime parity and current contract

Git \`main\` and VPS checkout started at \`7b825dc78286a838841ad8094628488a341afda6\`, clean detached. Active Unified BS release remains \`8e5ad3e782005fdac351fb6912be377aabf8eb12\`.

Exact Git-vs-runtime SHA256 parity:

- QIN \`final_qualification_evidence_v1.py\`: \`16a8588348b48fbe855490b3d0451f5b14562e7b5e0a4edfe7c60f1c4de8406f\` — **same Git/runtime**.
- M19 \`final_qualification_research_v1.py\`: \`32c51c1e1ebc3b89cbedc82e3ccd1b064ee4cc2d4feaf80a1d420d4f7f06d35d\` — **same**.
- Strategy Matrix \`strategy_matrix_shadow.py\`: \`f1f261e15b4b7326bd3c2164d6e124145302f0089a73429e0ecef9c47c3e8e2c\` — **same**.
- Lane-native compatibility \`lane_native_compatibility_v1.py\`: \`e731443d9989807ea22c51caf6f4952a52e007a22b66a52a86181763be3ba3e6\` — **same**.

Canonical \`docs/canonical/sectors/QUALIFICATION.md\` explicitly requires exact-generation Lane evidence for READY. \`WAIT_STRATEGY_PROFILE / NO_REVIEWABLE_MATCH\` or \`INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES\` maps to M19 \`WAIT_LANE_EVIDENCE / CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE\`; this is normal fail-closed research continuation, not permission to infer a Lane. The prior production repair \`docs/releases/SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1.md\` confirms that forcing \`FAST\` when no reviewable owner exists is forbidden.

The canonical SOP V2.1 minimum-sufficient-confirmation rule does **not** remove RS, market regime, anti-chase, room or structural validation. V2.2 remains SHADOW/NOT CANONICAL. Official Binance Spot API changelog checked at session time: last published update 2026-09-18; no relevant Spot market-data contract change requires code adjustment here. No Binance API request behavior was modified.

### Exact ONT evidence

Exact identity:
\`UO-ea1db2bffa243473a793 / UG-3116ebf36a2fc6623d9a\`.

Natural sequence:
- M14 2026-10-27T10:53:09Z: \`GENERATION_ACTIVE_RESEARCH\`, seq1.
- M18 10:53:43Z: \`ENTRYABLE_RESEARCH_CANDIDATE\`, frozen entry 0.0484.
- QIN 10:53:43.886625Z: \`WAIT_STRATEGY_PROFILE\`, \`NO_REVIEWABLE_MATCH\`, lane null.
- M19 10:55:07Z: \`WAIT_LANE_EVIDENCE\`, \`CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE\`.

QIN causal trace is decisive:
- \`lane_ingress_scope=FAST_STRENGTH_ONLY_FAST_CELLS\`;
- \`all_matched_cells_before_ingress=[]\`;
- \`matched_cells_after_ingress=[]\`;
- \`suppressed_by_fast_only_ingress=[]\`.

Therefore the FAST-only source filter did **not** discard a valid MEDIUM/SWING or FAST owner. There was no matched Strategy Matrix cell before ingress filtering. The exact FAST failures were real threshold failures, not missing fields: FAST_BREAKOUT failed \`rs_1h_vs_btc_pp >= 2.0\`; FAST_PULLBACK failed \`rs_1h_vs_btc_pp >= 1.0\`; FAST_MOMENTUM failed 1H and 4H RS thresholds. Closed-bar cutoffs were 10:49:59.999Z (5M) and 10:44:59.999Z (15M), both before evidence timestamp.

**Decision:** ONT's M19 wait is a valid exact-generation Lane evidence wait. Do not inject FAST from source class, M18 status, future price outcome, or symbol identity.

### Exact NIL-27 evidence

Exact identity:
\`UO-56e6d197be08b7bd5525 / UG-8cfcc31c85d6e9781b6e\`.

Natural sequence:
- M14 initial active Generation at 04:05:04Z.
- M18 04:12:49Z: \`ENTRYABLE_RESEARCH_CANDIDATE\`, frozen entry 0.08834.
- QIN 04:12:50Z: \`WAIT_STRATEGY_PROFILE / NO_REVIEWABLE_MATCH\`.
- M19 04:13:13Z: \`WAIT_LANE_EVIDENCE / CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE\`.
- M18 returned to WAIT_RETEST at 04:24:48Z.

At first QIN event:
- \`lane_ingress_scope=NON_FAST_STRENGTH_FULL_MATRIX\`;
- \`all_matched_cells_before_ingress=[]\`;
- \`matched_cells_after_ingress=[]\`;
- no Lane was suppressed.
- FAST_BREAKOUT failed 1H RS; FAST_PULLBACK failed EMA5 hold and 1H RS; FAST_MOMENTUM failed 1H/4H RS.
- MEDIUM/SWING cells separately failed their own 15M persistence / 4H RS / position-to-high requirements.
- Closed-bar cutoffs: 04:09:59.999Z (5M), 03:59:59.999Z (15M).

At 04:18:12Z, NIL became multi-source full-matrix but still had \`matched_cells=[]\`; source expansion did not create a reviewable Lane. This isolates the remaining NIL question to **whether the numeric RS/feature values themselves are correct**, not to QIN/M19 owner continuity. Per roadmap that is **Sesi 5 numeric RS verification**; do not change QIN thresholds before that verification.

### Per-lane owner behavior / regression

Exact deployed test suite subset:
\`17 passed, 61 deselected\` in 0.83s, covering FAST-strength cannot promote MEDIUM/SWING, lane evidence exact binding, stale/future evidence fail-closed, no-reviewable WAIT semantics, lane promotion exact evidence, and resolved Lane persistence without Strategy/Profile authority.

Direct exact-runtime \`_reviewable_owner()\` assertions: **6/6 PASS**:
- no matched cell -> \`NO_REVIEWABLE_MATCH\`, lane null;
- one FAST cell -> FAST owner;
- one MEDIUM cell -> MEDIUM owner;
- one SWING cell -> SWING owner;
- same strategy family across lanes follows the frozen static priority owner;
- incompatible strategy families -> \`INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES\`, fail closed.

This confirms the current system has **one frozen canonical Lane owner**, not three simultaneously authoritative lane owners. Per-lane Strategy Matrix cells are evaluated independently, but ownership arbitration intentionally resolves one owner or waits. Changing this to multi-owner lane promotion would be a policy/architecture change and is prohibited in this repair session.

Natural current-cycle control at 2026-10-27T23:07Z: M18 had 3 entryable candidates; QIN verified exact identity for all 3 and resolved all 3 to FAST. M19 then blocked them only at later existing gates (active resistance/execution readiness), demonstrating that QIN→M19 Lane handoff is operational when a reviewable owner exists.

### S4 disposition

**NO code repair is justified for ONT or NIL-27 QIN/M19 continuity.** The observed waits are contract-consistent and causally explained. A forced Lane would create false READY risk and violate exact-generation qualification rules.

Roadmap next action: **Sesi 5 — numeric RS verification for NIL-27**. Verify the exact 1H/4H relative-strength values and their BTC comparison at the QIN cutoffs against the existing market-context calculation/source. Only if those numbers are wrong may the existing RS owner be repaired in place. Do not weaken Strategy Matrix thresholds merely because NIL later moved.

**Runtime/deploy boundary:** no application code deployment, service restart or trading authority mutation occurred in S4. This Git change is documentation only. After merge, update the clean detached VPS documentation checkout to the merge SHA and verify clean status; active immutable BS release remains unchanged.

---

## Sesi 5 — Numeric RS Verification NIL-27 (28 October 2026)

**Status:** \`S5_AUDIT_PASS_RS_CORRECT / NO_RS_CODE_REPAIR\`. One bounded session. Scope was the exact NIL-27 QIN rejection from S4, with one question only: whether 1H/4H \`coin_vs_btc\` values were numerically wrong. Result: **they were correct**. No threshold, formula, Lane, Strategy, READY, PAPER, BE or LIVE behavior changed.

### Exact identity / cutoff

Target:
- Opportunity \`UO-56e6d197be08b7bd5525\`
- Generation \`UG-8cfcc31c85d6e9781b6e\`
- QIN market context \`MC-de69ea7169bf2fc2ec3c\`
- Market context / evidence boundary \`2026-10-27T04:11:17.722876Z\`
- last eligible 5M close \`2026-10-27T04:09:59.999Z\`
- last eligible 15M close \`2026-10-27T03:59:59.999Z\`

Production client semantics are explicit: Binance \`/api/v3/klines\` is requested with \`endTime=as_of\`; \`klines_to_frame()\` then removes every row whose \`close_time > as_of\`. The causal market-context module computes 1H from 12 closed 5M bars and 4H from 48 closed 5M bars:

\`return = (latest_close / close_(bars+1) - 1) * 100\`

and relative strength is:

\`coin_vs_btc_Xh_pct_points = coin_return_Xh - btc_return_Xh\`.

### Independent Binance Spot reconstruction

Using official Binance Spot klines for NILUSDT and BTCUSDT at the exact as-of boundary:

| Metric | NILUSDT | BTCUSDT | NIL minus BTC |
|---|---:|---:|---:|
| 1H return | +1.0531083682% | +0.1187583350% | **+0.9343500332 pp** |
| 4H return | -2.7568922306% | -0.5664674869% | **-2.1904247437 pp** |
| prior 1H RS | — | — | -0.1895410083 pp |
| prior 4H RS | — | — | -2.6336936555 pp |
| RS slope 1H | — | — | +1.1238910415 pp |
| RS slope 4H | — | — | +0.4432689119 pp |

NIL was improving sharply on 1H, but the exact RS level remained **0.0656499668 pp below** the FAST_PULLBACK minimum \`1.0 pp\`. 4H RS was still materially negative. This is a legitimate distinction between *improving* and *already meeting the frozen owner threshold*.

### Exact deployed-code replay with official Binance rows

The exact active release modules were loaded with the official historical Spot kline rows supplied as frozen in-memory frames. The runtime itself produced:
- \`market_context_id = MC-de69ea7169bf2fc2ec3c\` — exact production identity match;
- \`closed_bar_cutoff_at = 04:09:59.999Z\`;
- NIL \`ret_1h_pct = 1.0531083682482123\`;
- BTC \`ret_1h_pct = 0.11875833500487598\`;
- \`coin_vs_btc_1h_pct_points = 0.9343500332433363\`;
- NIL \`ret_4h_pct = -2.7568922305764465\`;
- BTC \`ret_4h_pct = -0.5664674869240938\`;
- \`coin_vs_btc_4h_pct_points = -2.1904247436523527\`;
- \`relative_strength_complete=true\`.

The exact QIN feature reconstruction also reproduced **all 11 reviewable-cell rejection reason arrays byte-for-byte in meaning** with the production event, including:
- FAST_BREAKOUT: 1H RS < 2.0;
- FAST_PULLBACK: EMA5 hold <4 and 1H RS <1.0;
- FAST_MOMENTUM: 1H RS <3.0 and 4H RS <3.0;
- MEDIUM/SWING variants: 4H RS and/or persistence/position requirements not met.

Checks: **6/6 PASS** for exact 5M cutoff, exact 15M cutoff, exact Strategy Matrix rejection parity, no matched reviewable cell, 1H RS below FAST_PULLBACK threshold, and negative 4H RS.

### Source parity / regression

Git-versus-runtime SHA256 parity:
- \`screener_v33/client.py\`: \`71f1f6385b9aac006f0941ad8484779d359936e65532eca9be17c024289eb235\` — same.
- \`causal_market_context_v1.py\`: \`d06719a9598ec13179f33647897bfe55c53b0f711e69b2a24b335dc05ed83f77\` — same.
- \`unified_market_context_v1.py\`: \`fa9762757a080c5ca90338541e7005b952fbef4a0832375b942f5bfb4efbec5d\` — same.

Exact active-release regression:
\`27 passed\` across causal market context, unified market context and USDT.D telemetry-gate tests. Pytest emitted NumPy/Pandas timedelta deprecation warnings from existing tests/source; they do not change pass/fail or the reconstructed NIL values and are **not** repaired in this session because they are unrelated to the RS question.

Official Binance Spot API changelog was checked at session time; latest published update remains **2026-09-18**. No kline response/close-time change relevant to this calculation was found.

### S5 disposition

**NO code repair.** NIL-27 was correctly blocked by its exact causal data at 04:11Z. Lowering or bypassing the RS thresholds because NIL later moved would be hindsight tuning and would violate the frozen Strategy Matrix owner contract.

The S4 conclusion is strengthened:
- QIN/M19 owner continuity was correct;
- the underlying NIL RS numbers were also correct;
- the missed later movement is therefore **not attributable to a numeric RS bug**.

Roadmap next: **Sesi 6 — M19 contextual active-resistance behavior**, using OSMO/TREE and ANIME as negative control. Test whether resistance veto/reclaim timing is too conservative or stale while preserving causal S/R and anti-chase. Do not revisit NIL RS unless a different data-source integrity defect is independently proven.

**Runtime/deploy boundary:** documentation-only Git update. No app deploy, restart, data rewrite, READY/PAPER/Telegram/BE/LIVE mutation.

---

## Sesi 6 — M19 Contextual Qualification: OSMO, TREE, HAEDAL + ANIME negative control (28 October 2026)

**Status:** \`S6_AUDIT_PASS_CONTEXTUAL_RESISTANCE_NO_CODE_REPAIR / OUTCOME_FALSE_NEGATIVES_RETAINED / ROOM_ECONOMIC_CHECK_OPEN\`.

Scope sesi ini sengaja mencakup semua kasus utama yang sudah dipin: **OSMO, TREE, HAEDAL**, dengan **ANIME sebagai negative control**. Yang diuji adalah causal active-resistance/reclaim behavior pada M19 beserta interaksinya dengan Lane dan execution-readiness. Tidak ada threshold, Lane, Strategy, READY, PAPER, Telegram, BE atau LIVE authority yang diubah.

### Source/runtime parity

Active Unified BS release tetap:
\`/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12\`.

SHA256 Git-versus-runtime:
- \`screener_v33/support_resistance.py\`: \`87cb18559d04e0c723487332e4af83f54ef140603ff9fdd040e5fc9e2fb23188\` — same.
- \`screener_v33/spot_v4/unified_invalidation_research_v1.py\`: \`af721b1b55eec0a05d300ec9b728efc56dff73b6b11591c7be22c6c3a11345a6\` — same.
- \`screener_v33/spot_v4/final_qualification_research_v1.py\`: \`32c51c1e1ebc3b89cbedc82e3ccd1b064ee4cc2d4feaf80a1d420d4f7f06d35d\` — same.

Canonical behavior remains:
- current causal containment inside active resistance -> \`WAIT_ACTIVE_RESISTANCE\`;
- latest touch/wick rejection below resistance -> \`WAIT_RESISTANCE_REJECTION_RECLAIM\`;
- accepted role-reversal retest -> \`BREAKOUT_RETEST_ACCEPTED\`;
- one completed shallow hold above role-reversal support -> \`SHALLOW_BREAKOUT_HOLD_ACCEPTED\`;
- once resistance passes, M19 still independently requires execution-readiness and momentum/flow.

Official Binance Spot API/changelog was checked during the session. Changelog still reports last update 2026-09-18; no current kline contract change invalidates the point-in-time closed-candle reconstruction.

### OSMO — exact target case

Identity:
\`UO-8536483c261229ef7faa / UG-12f9790951868d6b84c1\`.

Historical chain:
- M18 exact generation produced \`ENTRYABLE_RESEARCH_CANDIDATE\` at frozen candidate entry \`0.0496\`.
- QIN later resolved FAST / FAST_PULLBACK.
- M19 2026-10-26T05:18:29.842885Z: \`WAIT_ACTIVE_RESISTANCE / WAIT_INSIDE_ACTIVE_RESISTANCE\`.

Independent exact runtime replay at source market-context boundary \`2026-10-26T05:16:45.157962Z\`:
- last closed 5M/15M = 05:14:59.999Z;
- current reference = \`0.0502\`;
- exact M19-relevant gate = \`WAIT_INSIDE_ACTIVE_RESISTANCE\`;
- reason = \`ROLE_REVERSAL_RESISTANCE\`;
- nearest 15M zone = \`0.0500423–0.0507042\`;
- zone strength \`83.15\`, touch episodes \`3\`, sweep episodes \`2\`, mature=true.

Outcome-only diagnostic from the same causal close:
- first +4% high: 05:50 UTC;
- first +8% high: 05:55 UTC;
- 24h max high: \`+15.1394%\`;
- 24h min low: \`-2.7888%\`.

This is a real **outcome false-negative**, but M19 staleness is not reproduced. At exact later M13 market boundaries:
- 05:51:21Z: resistance gate recomputes to **PASS / SHALLOW_BREAKOUT_HOLD_ACCEPTED**, reference 0.0512, next resistance room 1.0924%;
- 05:55:14Z: gate recomputes again to **WAIT_INSIDE_ACTIVE_RESISTANCE** at a new 15M resistance \`0.0520472–0.0530022\`.

At both later boundaries M13 itself remained \`WAIT_RETEST_CANDIDATE\`; M18 was no longer entryable. Therefore the missed continuation cannot be attributed to a stale M19 resistance gate. Any repair candidate must be evaluated at M13/M18 requalification/anti-chase/economic-entry layers, not by disabling active resistance.

### TREE — exact target case

Identity:
\`UO-194b60eb0c1816747db2 / UG-56b76fa724c5bd615960\`.

Retained exact episode has:
- M18 \`ENTRYABLE_RESEARCH_CANDIDATE\` events: 16;
- M19 exact rows: 33;
- M19 \`WAIT_ACTIVE_RESISTANCE\`: 7;
- M19 \`WAIT_EXECUTION_READINESS\`: 10;
- M19 \`QUALIFIED_RESEARCH_CANDIDATE\`: **0**.

Three sequential causal resistance snapshots prove live recomputation rather than a frozen veto:

1. \`2026-10-23T22:10:19.665739Z\`, reference 0.0412:
   - nearest 5M resistance \`0.0413138–0.0417518\`;
   - room 0.2762%;
   - latest bar touched the zone and closed below it;
   - gate = \`WAIT_RESISTANCE_REJECTION_RECLAIM / TOUCH_REJECTION\`.

2. \`2026-10-23T22:15:14.732103Z\`, reference 0.0414:
   - same causal resistance band;
   - current price now lies inside it;
   - gate = \`WAIT_INSIDE_ACTIVE_RESISTANCE\`.

3. \`2026-10-23T22:27:28.808098Z\`, reference 0.0413:
   - gate = **PASS / SHALLOW_BREAKOUT_HOLD_ACCEPTED**;
   - accepted mode = \`ROLE_REVERSAL_SHALLOW_HOLD\`;
   - M19 then moved to the next owner gate and returned \`WAIT_EXECUTION_READINESS / WAIT_5M_RECLAIM_OR_HL\` at 22:29:54Z.

Outcome-only diagnostic from the 22:15 causal close:
- first +4%: 2026-10-24T00:35Z;
- first +8%: 01:15Z;
- 24h max high: \`+77.7778%\`;
- 24h min low: \`-1.9324%\`.

TREE is therefore another outcome false-negative, but the exact transition **rejection → containment → accepted shallow hold → execution wait** disproves a permanent/stale resistance veto. The remaining miss spans execution-readiness/momentum and later episode state, not one static M19 resistance condition.

### HAEDAL — exact target case

Identity pinned in this session:
\`UO-5f78f605645863392823 / UG-34487834dbaaa6aff5d3\`.

Relevant exact sequence:
- M18 entryable episodes exist on the same Generation, frozen candidate entry \`0.0189\`.
- QIN at 10:24:10Z resolved exact FAST / FAST_PULLBACK.
- M19 10:25:27Z first waited on \`WAIT_5M_RECLAIM_OR_HL\`.
- M19 10:32:35Z then waited on \`WAIT_INSIDE_ACTIVE_RESISTANCE\`.

Exact causal replay at source market-context boundary \`2026-10-24T10:30:18.556790Z\`:
- reference \`0.01999\`;
- 5M and 15M closed cutoff = 10:29:59.999Z;
- nearest resistance is a 5M pivot zone \`0.0199634–0.0199976\`;
- current price is inside the zone;
- strength 34.232, touch episodes 1, sweep episodes 1;
- exact gate = \`WAIT_INSIDE_ACTIVE_RESISTANCE / ACTIVE_RESISTANCE_CONTAINMENT\`.

24h outcome diagnostic:
- max high only \`+1.3507%\`;
- min low \`-3.7019%\`;
- +4%: not reached;
- +8%: not reached.

HAEDAL is therefore a **protective control** for the same policy family. Removing the containment gate to recover OSMO/TREE would also admit this weaker case without evidence that doing so improves expectancy.

### ANIME — negative control

Exact identity:
\`UO-48eafa93113956c122bb / UG-2b4c6eee19a6ddb15ceb\`.

At source boundary \`2026-10-25T19:15:19.529526Z\`:
- reference \`0.00297\`;
- 5M/15M cutoff = 19:14:59.999Z;
- exact gate = \`WAIT_INSIDE_ACTIVE_RESISTANCE\`;
- reason = \`ROLE_REVERSAL_RESISTANCE\`;
- nearest 15M resistance \`0.00294786–0.0030288\`;
- strength 81.9, touches 3, sweeps 2, mature=true.

24h outcome:
- max high \`+0.3367%\`;
- min low \`-7.4074%\`;
- neither +4% nor +8% reached.

ANIME remains a valid **negative control**: the same gate that missed later expansion on OSMO/TREE prevented admission directly into a strong causal resistance zone before a material downside move.

### Exact replay / regression

The exact deployed S/R + M19 code was run against official Binance historical Spot klines with the original point-in-time boundaries.

Resistance-state parity: **6/6 PASS**:
- OSMO inside role-reversal resistance;
- ANIME inside role-reversal resistance;
- HAEDAL inside active 5M pivot resistance;
- TREE touch rejection;
- TREE inside resistance;
- TREE shallow breakout hold accepted.

Full active-release regression for M13/M19 scope:
\`61 passed\` across \`test_spot_v4_final_qualification_v1.py\` and \`test_spot_v4_unified_invalidation_research_v1.py\`.
A narrower resistance/causal subset also passed \`6/6\`.

### Important found issue retained for later roadmap — economic room after resistance acceptance

Do **not** lose this observation:

- OSMO at 05:51:21Z could pass resistance as \`SHALLOW_BREAKOUT_HOLD_ACCEPTED\` while nearest next resistance room was only **1.0924%**.
- TREE at 22:27:28Z could pass resistance with nearest next resistance room only **0.0334%**.

This is **not a hidden M19 implementation bug** under the current canonical contract: \`support_resistance.py\` explicitly marks room distance as observational (\`room_distance_hard_gate=false\`) and M19 records room proxy as research-only while target/exit authority is deferred. However SOP V2.1 requires sufficient remaining room and forbids chase/stale entry.

Therefore this is retained as an **OPEN economic-quality check**, not silently discarded:
- evaluate with S8 execution anti-chase/effective R:R and S11 M20 target/exit;
- prove whether PAPER/plan admission can actually proceed when next causal resistance leaves economically insufficient room;
- repair the existing execution/target owner only if harmful admission is demonstrated.
No 4% room threshold is promoted into M19 in S6.

### S6 disposition

**NO M19/S/R code repair.**

Evidence supports all four cases simultaneously:
- OSMO: missed strong continuation, but resistance gate later cleared dynamically while upstream M13/M18 no longer allowed entry;
- TREE: missed very large continuation, but M19 resistance gate cleared and execution-readiness became the blocker;
- HAEDAL: resistance/execution waits protected against a weak/non-continuing setup;
- ANIME: negative control strongly validates the protective veto.

A blanket relaxation of \`WAIT_INSIDE_ACTIVE_RESISTANCE\` or reclaim requirements would be hindsight tuning and would fail the HAEDAL/ANIME controls. The causal engine is demonstrably dynamic rather than stale.

Roadmap next remains **Sesi 7 — FAST 1m shadow timing**, while the newly retained economic-room observation must be revisited in **Sesi 8 execution anti-chase/effective R:R** and **Sesi 11 M20 exits**.

**Runtime/deploy boundary:** documentation-only Git update. No app deploy, service restart, data rewrite, READY/PAPER/Telegram/BE/LIVE mutation.

---

## Sesi 7 — FAST 1m Shadow Timing (28 October 2026)

**Status:** S7_AUDIT_PASS_OBSERVER_SAFE / TIMING_GAIN_NOT_PROVEN / NO_CODE_REPAIR / SPARSE_1M_COVERAGE_LIMIT_RETAINED.

Scope sesi ini hanya existing post-M19 FAST 1m observer. Tidak ada perubahan ke M18 Entry, M19 Qualification, M21 READY, PAPER, Telegram, BE atau LIVE. Canonical execution authority tetap 5M/15M sesuai SOP V2.1; 1M tetap observer/shadow. Addendum V2.2 tetap EXPERIMENTAL / SHADOW / NOT CANONICAL.

### Existing owner / production state

Existing in-place owner:
- runner: 'scripts/spot_v4_final_qualification_v1.py';
- model: 'SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1';
- schema 1.0.0;
- optional output hanya di M19 'conditional_timeframe_observations.fast_1m';
- tidak ada separate runtime state owner/service/timer;
- decision_authority=NONE dan execution_effect=NONE;
- READY/PAPER/Telegram/BE/LIVE mutation flags false.

Effective service flags sampled:
- SPOT_V4_FAST_1M_SHADOW_ENABLED=1;
- SPOT_V4_SWING_1W_SHADOW_ENABLED=0.

Observer shortlist contract:
- exact M18/M19 Opportunity + Generation + Market Context + Entry Policy binding;
- FAST LONG only;
- M18 masih ENTRYABLE_RESEARCH_CANDIDATE;
- M19 hanya QUALIFIED_RESEARCH_CANDIDATE atau WAIT_EXECUTION_READINESS;
- explicit anti-chase block dikeluarkan;
- observed/frozen entry deviation <= 1.25%;
- maksimum 2 FAST symbol/cycle;
- closed 1M only, <=120s old, minimum 40 bars;
- observation tidak menghitung ulang M19 atau memutasi M21.

Artinya 1M adalah post-M19 near-entry telemetry, bukan bypass resistance/lane/risk qualification.

### Natural production controls

Prior accepted S9 runtime receipt mencatat natural SOLVUSDT exact FAST:
- PASS_OBSERVATION_ONLY;
- WAIT_1M_MICRO_BREAKOUT;
- causal closed-bar cutoff;
- decision authority NONE;
- no READY/PAPER/Telegram/BE/LIVE mutation.

Point-in-time current sample pada S7:
- KATUSDT;
- OID UO-ba536e1f9343add7accf;
- Generation UG-23288bc745b2f6865ffa;
- M19 WAIT_EXECUTION_READINESS;
- frozen entry 0.00422 / observed 0.00422 / deviation 0.0%;
- closed 1M cutoff 2026-10-27T23:37:59.999Z;
- latest closed 1M 0.00421 vs prior-five high 0.00422;
- WAIT_1M_MICRO_BREAKOUT;
- causal_boundary_verified=true;
- authority NONE / READY mutation false.

Tidak ada durable historical observer ledger selain current M19 state. Karena itu S7 tidak mengklaim historical natural CLOSED_1M_BREAKOUT_OBSERVED jika evidence tersebut memang tidak tersimpan.

### Scoped exact case replay

Exact deployed observer direplay memakai official Binance Spot historical 1M/5M closed candles pada original M19 evaluation boundary. Untuk row yang natural shortlist akan tolak, direct '_observe_one()' hanya dicatat sebagai raw diagnostic, bukan production fetch.

#### TREE — near-entry case dan sparse-1M limitation

Identity:
UO-194b60eb0c1816747db2 / UG-56b76fa724c5bd615960.

M19 2026-10-23T22:09:55.068458Z:
- WAIT_EXECUTION_READINESS / WAIT_5M_RECLAIM_OR_HL;
- frozen entry 0.0407;
- latest closed 5M 0.0411 at 22:04:59.999Z;
- deviation 0.982801%, masih di dalam 1.25%;
- exact shortlist semantics = SELECT.

Closed-1M packet berisi 80 causal bars sampai 22:08:59.999Z. Tetapi alternating_swing_chain dan structure_events sama-sama belum memiliki confirmed 1M structure pada window tick-flat tersebut. '_timeframe_snapshot()' menghasilkan status PASS, available=false, causal=true, zero confirmed swing/event. Observer kemudian menghasilkan WAIT_1M_STRUCTURE_UNVERIFIED.

Ini real coverage limitation, tetapi belum terbukti menyebabkan missed move. Pada boundary yang sama:
- latest 1M close 0.0413;
- prior-five closed 1M maximum high 0.0414;
- raw condition close > prior_5_high = false.

M19 berikutnya pada 22:29:54.686150Z:
- closed 5M 0.0413;
- deviation 1.474201%;
- shortlist = FAR_FROM_FROZEN_ENTRY;
- raw 1M diagnostic juga belum breakout dan belum memiliki confirmed 1M swing structure.

Jadi menghapus structure-availability guard tidak akan menghasilkan trigger valid pada dua boundary TREE yang diperiksa.

#### HAEDAL — protective timing control

Identity:
UO-5f78f605645863392823 / UG-34487834dbaaa6aff5d3.

M19 2026-10-24T10:25:27.634645Z:
- WAIT_EXECUTION_READINESS / WAIT_5M_RECLAIM_OR_HL;
- frozen 0.0189;
- closed 5M 0.01988;
- deviation 5.185185%;
- shortlist = FAR_FROM_FROZEN_ENTRY.

Raw 1M diagnostic:
- cutoff 10:24:59.999Z;
- close 0.01988;
- prior-five high 0.01994;
- WAIT_1M_MICRO_BREAKOUT.

S6 sudah menunjukkan episode ini tidak mencapai +4% dalam 24h dan mengalami downside material. Near-entry exclusion bertindak sebagai protective anti-chase boundary pada control ini.

#### DODO-27 — positive READY control tetapi sudah jauh dari frozen origin

Identity:
UO-57f5e0d28981da004822 / UG-30678b28df3598e26ed6.

M19 WAIT_EXECUTION_READINESS pada 2026-10-27T00:48:47.497058Z:
- frozen 0.02379;
- closed 5M 0.02487;
- deviation 4.539723%;
- natural shortlist = FAR_FROM_FROZEN_ENTRY;
- raw 1M = WAIT_1M_MICRO_BREAKOUT, 0.02493 vs prior-five high 0.02498.

M19 QUALIFIED_RESEARCH_CANDIDATE pada 2026-10-27T01:12:06.485751Z:
- M21 CANONICAL_READY beberapa detik kemudian;
- frozen tetap 0.02379;
- closed 5M 0.02505;
- deviation 5.296343%;
- observer shortlist tetap FAR_FROM_FROZEN_ENTRY;
- raw 1M = WAIT_1M_MICRO_BREAKOUT, 0.02495 vs prior-five high 0.02505.

Ini penting untuk S8 execution anti-chase/effective R:R, bukan alasan melemahkan S7 1.25% observer boundary. Canonical chain dapat menjadi READY ketika observer secara benar menolak mengejar frozen origin yang sudah jauh.

#### OSMO / ANIME — resistance tidak boleh dibypass 1M

OSMO:
UO-8536483c261229ef7faa / UG-12f9790951868d6b84c1.

ANIME:
UO-48eafa93113956c122bb / UG-2b4c6eee19a6ddb15ceb.

Pada scoped M19 boundary keduanya WAIT_ACTIVE_RESISTANCE. Exact shortlist replay menghasilkan NOT_NEAR_QUALIFICATION sebelum fetch 1M, termasuk OSMO walaupun deviation hanya sekitar 1.21%.

Ini authority separation yang benar: 1M micro breakout tidak boleh override active resistance. ANIME negative-control outcome dari S6 memperkuat boundary ini.

### Shortlist semantics / regression

Exact deployed shortlist replay:
1. TREE early -> SELECT;
2. TREE later -> FAR_FROM_FROZEN_ENTRY;
3. HAEDAL -> FAR_FROM_FROZEN_ENTRY;
4. DODO READY -> FAR_FROM_FROZEN_ENTRY;
5. OSMO WAIT_ACTIVE_RESISTANCE -> NOT_NEAR_QUALIFICATION;
6. ANIME WAIT_ACTIVE_RESISTANCE -> NOT_NEAR_QUALIFICATION.

Result: **6/6 PASS**.

Focused active-release observer + M37 projection regression:
**11 passed**.

Git/runtime SHA256 parity:
- scripts/spot_v4_final_qualification_v1.py = b449c420680d7973d7fbb9814389f903849659e9a5b3086b2593d60f9e563c8f;
- screener_v33/spot_v4/native_htf_structure_v1.py = 0b8bd2c31ae5cc09407dfee2baeaff409bd010997706a0babfe2d729d2c9f464;
- screener_v33/client.py = 71f1f6385b9aac006f0941ad8484779d359936e65532eca9be17c024289eb235.

Semua Git/runtime sama.

Official Binance API documentation direcheck pada sesi ini. Spot API changelog tetap last-updated 2026-09-18; tidak ditemukan perubahan Kline close-time contract yang relevan. Existing client tetap memfilter close_time <= as_of.

### S7 disposition

**NO code repair / NO threshold change.**

Terbukti:
- exact identity, closed candle, bounded, no authority, fail closed;
- observer tidak dapat bypass Lane/resistance/M19;
- near-entry filter mencegah chase pada HAEDAL/DODO-like extended candidates;
- current KAT dan prior SOLV bekerja observation-only;
- TREE menunjukkan real sparse-1M structure-availability limitation.

Belum terbukti:
- belum ada retained natural CLOSED_1M_BREAKOUT_OBSERVED yang menunjukkan timing improvement;
- belum ada scoped case raw valid 1M breakout=true yang ditekan oleh sparse-structure limitation pada actual eligible boundary;
- maka perubahan structure guard atau 1.25% boundary masih spekulatif.

Retain untuk sesi berikut:
- SPARSE_1M_STRUCTURE_COVERAGE_LIMIT hanya direpair bila ada causal near-entry case dengan raw micro-breakout=true tetapi observer WAIT_1M_STRUCTURE_UNVERIFIED;
- DODO READY pada +5.296% dari frozen entry memperkuat pertanyaan anti-chase S3/S8;
- current S8 anchor: MTL UO-6cc55e3b3f1ebef8266f / UG-adf5fea04702fe0da841, frozen 0.2616 vs observed 0.2705 (+3.4021%), anti-chase NOT_EVALUATED, M19 WAIT_EXECUTION_READINESS setelah BREAKOUT_RETEST_ACCEPTED.

Roadmap next: **Sesi 8 — execution anti-chase + effective R:R**, membawa DODO, MTL, SYN, LSK dan S6 economic-room OSMO/TREE. Wajib membuktikan actual admission/fillability terhadap immutable plan sebelum mengubah owner.

**Runtime/deploy boundary:** documentation-only Git update. FAST 1M tetap ON DEV observation-only; SWING 1W tetap OFF. Tidak ada app deploy, restart, state rewrite atau mutation READY/PAPER/Telegram/BE/LIVE.


---

## Repair R1 — Executable Anti-Chase + Effective R:R (28 October 2026)

**Status:** `R1_REPAIR_DONE / CODE_MERGED / DEPLOYED / NATURAL_ACCEPTANCE_PASS`.

This is the first Entry Quality V2 session that changes trading-path code. S0-S7 remain diagnostic/audit work; they are not retroactively relabeled as repairs.

### Proven production defect

Natural persisted Signal Dev PAPER evidence showed that current execution geometry computed effective edge and effective R:R but both hard minimums were zero. Therefore a stale immutable entry could still be admitted/fill when its structural TP1 had almost no edge left.

Exact examples from production PAPER:

| Case | Frozen entry | Paper fill | Drift | Effective TP1 edge | Effective R:R | Historical gate |
|---|---:|---:|---:|---:|---:|---|
| DODO `BSP-95acfd0df303033d2d0db7c0` | 0.02379 | 0.02491 | +4.707860% | 0.802890% | 0.095434R | PASS |
| SYN `BSP-a82ddf1affd899606b96ca84` | 0.17542 | 0.18075 | +3.038422% | 0.437068% | 0.086718R | PASS |
| LSK `BSP-4f6fafa800b7f8234f3f9e2a` | 0.16000 | 0.17010 | +6.312500% | 1.704879% | 0.226562R | PASS |
| MTL control `BSP-5e23c2df99c66aaf6e494d24` | 0.26160 | 0.26440 | +1.070336% | 0.075643% | 0.048780R | PASS |

This proves an **executable anti-chase evaluability gap**. It does not prove that a global minimum R:R predicts winners: the post-structural-target cohort contains many TP1 winners at low effective R:R, so R1 deliberately does not resurrect the retired global 4%/2R target-distance floors.

### Repair owner and rule

Existing owners only; no new module/service/state owner:

1. `final_qualification_research_v1.py` (M19):
   - schema 1.11.0 -> 1.12.0;
   - imports existing M14 `REENTRY_PREMIUM_WATCH_PCT=3.0`;
   - evaluates current observed/frozen entry drift for every Phase-5 ENTRYABLE candidate;
   - >=3% -> `WAIT_ANTI_CHASE / EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED`;
   - missing current drift evidence -> fail closed;
   - <3% preserves the existing qualification path.

2. `canonical_signal_dev_paper_v1.py`:
   - schema 1.6.0 -> 1.7.0;
   - independent current-price failsafe rejects admission/fill at >=3% drift while price is still between invalidation and TP1;
   - consumed TP1 / breached invalidation retain their existing reason precedence;
   - records planned/effective edge, risk, R:R, reward retention and risk expansion;
   - `MIN_EXECUTION_TP1_EDGE_PCT=0.0` and `MIN_EXECUTION_TP1_RR=0.0` remain unchanged under the current structural-target policy.

R1 does **not** mutate immutable M21 plans. It forces WAIT/rebase before new READY or rejects stale PAPER execution if market movement occurs after READY.

### Test evidence

Targeted owner chain:
- M14 + M19 + M20 + M21 + Signal Dev PAPER: **168 passed**.

Additional evidence / consumer regression:
- QIN evidence + evidence runner + Lane Timing + M21 runner + FAST 1M/M37 projection: **81 passed**.
- Python compile for both modified runtime files: PASS.

Total across the two non-overlapping targeted suites: **249 passed**.

### Exact persisted historical replay with patched PAPER geometry

Result: **5/5 PASS**.

- DODO-27 +4.707860% -> now REJECT `EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED`.
- SYN +3.038422% -> now REJECT same.
- LSK +6.312500% -> now REJECT same.
- MTL +1.070336% -> remains PASS despite 0.048780R; proves R1 is not an arbitrary R:R hard floor.
- earlier DODO +2.157598% -> remains PASS.

Economic telemetry also quantifies degradation:
- DODO reward retention 14.4703%, risk expansion 2.0513x;
- SYN reward retention 12.5278%, risk expansion 2.3390x;
- LSK reward retention 20.9831%, risk expansion 4.4593x.

### Boundaries preserved

- exact Opportunity + Generation + Market Context identity remains mandatory;
- no symbol-only rebind;
- no stop widening;
- no target synthesis;
- dynamic structural TP policy remains active;
- no 1M observer promotion;
- no READY authority change;
- no BE/LIVE connection.

### Deployment and natural acceptance

Merged repair SHA: `3ccb559b8dd3fe2dde2859841225300392c1115e` (PR #1744).

Immutable release:
`/opt/bottrade-spot/releases/3ccb559b8dd3fe2dde2859841225300392c1115e`.

Release construction and trust:
- exact Git archive tracked-byte parity: **3500/3500**;
- root-owned source, nonroot-unwritable;
- release root mode corrected to `0755` before activation after the initial private staging directory inherited `0700`; both `spotv4bs` and `spotv4paper` then imported M19 1.12.0 / PAPER 1.7.0 successfully;
- trusted Python SHA256 remained `52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41`;
- M19 source SHA256 `cd41c8e4bb8a502ced132c8467eee6e3ae9c26c6b4dcfa22aa8e9cdac2c7ad8d`;
- PAPER source SHA256 `e09ba21a8a7cdda6eae9f6f0584c9f33ffab9a640ba914a65cd7f5e38bd7be44`.

Existing release-pin drop-ins only were repointed. No service/timer/authority was created. The already-running old Unified BS cycle was not killed; it finished successfully at 00:25:21Z, and the natural next cycle started from the new release at 00:25:22Z.

Natural new-release acceptance:
- M19 evaluated 2026-10-28T00:27:21.033571Z, schema **1.12.0**, 66 Opportunities, 0 qualified, `live_order_change=false`;
- six M18 ENTRYABLE rows naturally carried `ACTIVE_GENERATION_EXECUTION_REBASE_V1`; all were below 3% and recorded `PASS_ENTRY_DRIFT_WITHIN_REBASE_LIMIT`;
- no synthetic >=3% candidate was created to manufacture a natural block;
- M21 evaluated 00:27:26.725627Z, schema 2.7.0, service path continuous, `live_order_change=false`;
- Unified BS service cycle ended `Result=success`; timer remains active/enabled;
- Signal Dev PAPER naturally evaluated on the same deployed release with schema **1.7.0**, `Result=success`, `live_order_change=false`; timer remains active/enabled.

Rollback/acceptance receipt:
`/opt/bottrade-spot/rollback/r1-entry-quality-3ccb559b8dd3fe2dde2859841225300392c1115e-20261028T002153Z`.

**R1 is therefore the first Entry Quality V2 item that satisfies the full repair lifecycle: code diff -> tests -> positive/negative replay -> merge -> exact-SHA deploy -> natural runtime acceptance -> documentation update.**

Remaining work is separate:
- R2 M13 -> M14/M18 conversion for HUMA / reclaim cases;
- S6 economic-room question for OSMO/TREE remains open and is not silently solved by R1;
- Strategy Matrix/RS threshold optimization remains a cohort/policy task, not a bug repair.


---

## Repair R2 — M13 → M14/M18 adaptive conversion (28 October 2026)

**Predeploy status:** `R2_CODE_REPAIR_TESTED / DEPLOY_PENDING`.

### Root cause

R2 rechecked HUMA, OSMO, TREE, ANIME and HAEDAL with exact identity and
point-in-time closed 5M/15M Binance Spot data. The historical misses do **not**
justify bypassing M13:

- HUMA #17/#18/#19 all had 15M `LL` at their exact cutoffs. #17 was also
  inside active role-reversal resistance. Their M14 `generation_seq=0` waits
  remain valid.
- OSMO at 05:51Z had S4 shallow-breakout acceptance, but S5 remained
  `WAIT_15M_STRUCTURE_RESET` with 15M `LL`; no entry bridge is allowed.
- TREE at 22:27Z had resistance acceptance but S5
  `WAIT_5M_RECLAIM_OR_HL` because the latest 5M low was `LL`.
- HAEDAL and ANIME preserve the protective resistance/structure controls.

The deterministic integration defect appeared instead in an **already-active
Generation** cohort. M13 publishes S4 current S/R, S5 current execution
readiness and S6 current momentum/flow as admission evidence, but M18 returned
immediately on `phase3_research_disposition=WAIT_RETEST_CANDIDATE` before any
of those current admission gates could reach QIN/M19.

One natural example before repair:

```text
ALTUSDT
OID UO-bc073d1d7f599cea3e70
Generation UG-c5ab585714dc75517b8d
frozen origin 0.0066

M13 current:
  disposition = WAIT_RETEST_CANDIDATE
  micro = CLEAR
  execution = EXECUTION_READY_NORMAL_RETEST
  15M = HL
  5M = HH/HL
  resistance = SHALLOW_BREAKOUT_HOLD_ACCEPTED
  momentum = MOMENTUM_FLOW_HEALTHY

M14:
  Generation ACTIVE

M18:
  WAIT_RETEST / PHASE3_RETEST_REQUIRED
```

The wait was therefore not a lack of retest evidence; it was an ordering /
reachability defect caused by the generic M13 research disposition.

### Repair

Existing M18 owner only:
`screener_v33/spot_v4/final_entry_policy_research_v1.py`.

Schema `1.6.0 -> 1.7.0`.

New policy:
`M18_ADAPTIVE_CURRENT_ADMISSION_BRIDGE_V1`.

It applies only to an already-active Generation and only when:
- M13 disposition is `WAIT_RETEST_CANDIDATE`;
- micro guard is `CLEAR`;
- current causal S5 execution readiness passes with a supported adaptive mode;
- current causal S4 resistance gate passes;
- current closed-bar S6 momentum/flow passes.

The candidate remains anchored to the frozen Generation origin. Anti-chase is
evaluated after the bridge and still wins. QIN/M19 remain mandatory and may
still reject Lane, resistance, execution-readiness, momentum, structural
invalidation, market compatibility or R1 current/frozen entry drift.

### Predeploy validation

Targeted M13/M14/M18/QIN/M19/M20/M21 regression: **191 passed**.

Frozen production snapshot:
`/var/lib/bottrade-spot-s8/audit/r2-m18-adaptive-bridge-20261028T0310Z`.

Snapshot replay using the patched M18:
- exact row identity: **66/66** retained;
- status/entry changes: **1/66** only;
- changed row: `SOLVUSDT UO-cfc44a65f9da40c9777b / UG-58b0ce22be2200ac9962`;
- historical M18 `WAIT_RETEST` -> patched `ENTRYABLE_RESEARCH_CANDIDATE`;
- candidate entry remains frozen Generation origin **0.00494**;
- current bridge evidence: `EXECUTION_READY_NORMAL_RETEST`,
  `BREAKOUT_RETEST_ACCEPTED`, `MIXED_CONFIRMATION_CAUTION`, all gate-pass;
- `frozen_generation_mutation=false`, `current_price_reanchor=false`.

This replay measures deterministic policy reachability only. It does not
declare SOLV READY or profitable; QIN/M19 remain downstream authorities.

### Safety boundaries

No M13 threshold is deleted. No M14 Generation rule is weakened. No
no-Generation HUMA/HAEDAL case is promoted. No 1M observer promotion, target
change, stop widening, symbol-only join, outcome feedback, BE mutation or LIVE
order change is introduced.


### R2 production acceptance — 28 October 2026

**Status:** `R2_PRODUCTION_ACCEPTED`.

Exact deployed merge SHA:
`455d8a3ad899ccc9a33d7e400de30ca4846cece9`.

Unified BS cutover was performed by repinning the existing
`spot-v4-unified-bs-v1.service` to:

`/opt/bottrade-spot/releases/455d8a3ad899ccc9a33d7e400de30ca4846cece9`

The in-flight pre-R2 cycle on `3ccb559b8dd3fe2dde2859841225300392c1115e`
was **not interrupted**. It finished cleanly, and the first natural R2 process
started at **2026-10-28T03:38:55Z**.

First full natural R2 cycle:

```text
M18 2026-10-28T03:40:24.416560Z
schema 1.7.0
66 opportunities
5 ENTRYABLE_RESEARCH_CANDIDATE
live_order_change=false
```

Natural bridge-pass row:

```text
ALTUSDT
OID UO-bc073d1d7f599cea3e70
Generation UG-c5ab585714dc75517b8d
frozen candidate entry 0.0066
observed entry reference 0.00668
drift from frozen origin +1.212121%

M18:
  M18_ADAPTIVE_CURRENT_ADMISSION_BRIDGE_V1 = PASS
  execution = EXECUTION_READY_NORMAL_RETEST
  resistance = SHALLOW_BREAKOUT_HOLD_ACCEPTED
  momentum = MIXED_CONFIRMATION_CAUTION
  current_price_reanchor = false
  frozen_generation_mutation = false
```

The downstream chain then **correctly blocked** the candidate:

```text
QIN 2026-10-28T03:40:25.162456Z
  WAIT_LANE_STRUCTURE
  MEDIUM_NATIVE_HTF_THESIS_OPPOSED
  OPPOSED_4H

M19 2026-10-28T03:40:51.092038Z
  WAIT_LANE_EVIDENCE
  CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED

M21 2026-10-28T03:40:57.089502Z
  canonical_plan_candidates = 0
  canonical_ready_current = 4
  canonical_ready_registry = 145
  live_order_change = false
```

Those M21 READY counts were unchanged across the R2 acceptance boundary, so
R2 created **no new READY plan** in the first natural cycle.

Exact ALT signal identity
`BSP-7e6ba1bedfb8f8cd46278332` was searched under the PAPER JSON/JSONL state
and was not present. PAPER therefore has no admission record for this R2
bridge candidate.

PAPER binary was deliberately **not repinned** by R2 and remained on the R1
release `3ccb559b8dd3fe2dde2859841225300392c1115e`.
At acceptance verification, PAPER service `Result=success` and
`live_order_change=false`.

Unified BS runtime checks after acceptance:

```text
ExecStart release = 455d8a3ad899ccc9a33d7e400de30ca4846cece9
spot-v4-unified-bs-v1.timer = active / enabled
service Result = success
M18 schema = 1.7.0
M19 schema = 1.12.0
M21 schema = 2.7.0
```

Rollback receipt:

`/opt/bottrade-spot/rollback/r2-m18-adaptive-455d8a3ad899ccc9a33d7e400de30ca4846cece9-20261028T033102Z`

Predeploy evidence retained:
- Git-byte parity: **3500/3500**;
- targeted M13→M21 regression: **191 passed**;
- merged-release compile: PASS;
- frozen replay: **66/66 identities retained**, exactly **1 expected conversion**
  (`SOLVUSDT` WAIT_RETEST → ENTRYABLE) with frozen entry preserved.

**Acceptance conclusion:** R2 repairs only the M18 reachability defect. Current
causal S4/S5/S6 evidence can now reach QIN/M19 for an already-active exact
Generation, while HTF/lane/resistance/anti-chase/final-qualification and
PAPER admission remain independently fail-closed.


---

## ISSUE-HUMA — M13 recovery → Generation production closeout (28 October 2026)

**Status:** ISSUE_HUMA_PRODUCTION_ACCEPTED.

This closes the original unresolved HUMA issue rather than treating M08, M14
or M18 audits as separate completion milestones.

### Symptom and exact root cause

Exact opportunity: UO-ac6a1607c792d13deded.

M14 wait boundary: 2026-10-27T06:32:50.267374Z.

The deployed pre-repair M13 classified HUMA as WAIT_RETEST_CANDIDATE whenever
current 15M thesis risk exceeded the 3% research-only ceiling. At later causal
boundaries, existing current entry evidence had already recovered, but that
research disposition still prevented M14 from reaching its own fresh-5M
requalification logic.

At 2026-10-27T10:10:00Z the exact closed-bar replay was:

~~~text
entry reference       = 0.0264
generation risk       = 1.287879%
thesis risk           = 6.628788%
base M13 disposition  = WAIT_RETEST_CANDIDATE
micro guard           = CLEAR
S5                    = EXECUTION_READY_NORMAL_RETEST
15M / 5M structure    = HL / HH+HL
S4 resistance         = BREAKOUT_RETEST_ACCEPTED
S6 momentum/flow      = MIXED_CONFIRMATION_CAUTION / gate-pass
fresh 5M low→HH       = confirmed
~~~

The 3% M13 ceiling is documented as research telemetry rather than a canonical
risk mutation, so allowing it to remain terminal after all existing recovery
evidence converged was the defect.

### Repair

PR #1750, merge SHA:

eca183a9ba8f452f1cfba94a38641cb1c550a4ac

Existing owner only:
screener_v33/spot_v4/unified_invalidation_research_v1.py.

M13 schema: 1.5.0 -> 1.6.0.

New in-place policy: M13_RECOVERY_TO_GENERATION_V1.

The gate may supersede only the effective M13 research disposition when base
state is WAIT_RETEST_CANDIDATE and current S4/S5/S6 + micro evidence all pass.
M14 freshness and anti-chase remain unchanged.

### Test and causal replay

- M13/M14/M18: **63 PASS**
- QIN/M19/M21: **115 PASS**
- total targeted: **178 PASS**
- compile: PASS
- exact HUMA predeploy replay: **5/5 PASS**
- exact deployed-release replay: **3/3 PASS**

~~~text
09:25Z resistance control -> WAIT / generation_seq=0
10:10Z HUMA positive       -> GENERATION_ACTIVE_RESEARCH
                              generation_seq=1
                              UG-1567e3dcff47cdf54ddd
                              origin=0.0264
12:00Z 15M-LL control      -> WAIT / generation_seq=0
~~~

### Production deployment and natural verification

Unified BS exact release:

/opt/bottrade-spot/releases/eca183a9ba8f452f1cfba94a38641cb1c550a4ac

Tracked Git-byte parity: **3500/3500**.

The first natural M13 state was written at
2026-10-28T05:58:43.086525Z with schema **1.6.0**. Natural recovery-gate PASS
was observed for ALT and KAT, proving the path was active in the real writer.

The gate still did not bypass M14 freshness: first-cycle KAT remained
WAIT_REQUALIFICATION / generation_seq=0 because fresh 5M requalification was
still required.

Current natural HUMA UO-c1d776d21e37f956055a also remained correctly blocked:

~~~text
M13 = WAIT_RETEST_CANDIDATE
S5  = WAIT_5M_RECLAIM_OR_HL
S4  = WAIT_INSIDE_ACTIVE_RESISTANCE
~~~

Thus production does not manufacture a HUMA Generation when recovery is not
complete.

First full cycle completed successfully:

~~~text
M13 05:58:43Z schema 1.6.0
M14 05:59:24Z schema 1.6.0
M18 05:59:49Z schema 1.7.0
M19 06:00:09Z schema 1.12.0
M21 06:00:17Z schema 2.7.0
service finished 06:00:23Z / Result=success

M21 canonical_plan_candidates = 0
M21 canonical_ready_current   = 4
M21 live_order_change         = false
~~~

PAPER remained pinned to
3ccb559b8dd3fe2dde2859841225300392c1115e; no PAPER code was changed.

Rollback / acceptance receipt:

/opt/bottrade-spot/rollback/issue-huma-m13-eca183a9ba8f452f1cfba94a38641cb1c550a4ac-20261028T055418Z/acceptance-final.txt

**Conclusion:** ISSUE-HUMA is repaired. A fully recovered causal HUMA boundary
can now reach M14 and open a Generation, while incomplete reclaim, active
resistance, bearish 5M, cooling and 15M-LL controls remain fail-closed.


---

## ISSUE-OSMO — post-resistance requalification / entry recovery — 28 October 2026

**Final status:** `BLOCKED / NO CODE CHANGE`.

This issue was replayed independently after ISSUE-HUMA using the exact
production code release:

`eca183a9ba8f452f1cfba94a38641cb1c550a4ac`

Exact identity:

```text
OSMOUSDT
Opportunity UO-8536483c261229ef7faa
Generation  UG-12f9790951868d6b84c1
frozen Generation origin 0.0496
frozen 5M Generation anchor 0.0492
frozen 15M Thesis anchor 0.0491
```

### Question tested

After the causal active resistance became accepted, can the current M13/M18
path requalify this exact setup while it is still economically actionable?

The acceptance test was deliberately not "OSMO must become READY". A valid
requalification required, at the same closed-bar boundary:

1. active resistance accepted;
2. valid current recovery / execution structure;
3. momentum-flow still valid;
4. exact Opportunity + Generation identity;
5. R1 anti-chase still respected;
6. downstream QIN/M19/M20/M21 still fail closed when later gates fail.

### Current-production causal replay

Historical Binance Spot 5M/15M bars for OSMOUSDT and BTCUSDT were replayed
through the production implementations of BTC context, relative strength,
M13 structure/SR/execution/momentum, M14, M18 and the downstream qualification
chain.

Operational times below are WIB.

#### 12:35 WIB — resistance first accepted, but already at anti-chase boundary

```text
current price                     0.0511
frozen entry                      0.0496
drift from frozen entry           +3.0242%

S4 resistance                     BREAKOUT_RETEST_ACCEPTED / PASS
S5 execution                      WAIT_15M_STRUCTURE_RESET
5M structure                      HH / LL
15M structure                     LH / LL
S6 momentum-flow                  MOMENTUM_FLOW_HEALTHY / PASS
M13 recovery gate                 FAIL
next resistance bottom            0.051804
remaining first-zone room         +1.3777%
effective risk to frozen stop     3.7182%
effective R:R to first-zone line  0.3705R
```

Even if entry-policy reachability were forced here, R1's existing >=3%
current-vs-frozen drift gate would correctly reject the stale frozen plan.

#### 12:45 WIB — closest economically actionable shallow-hold point

```text
current price                     0.0509
frozen entry                      0.0496
drift from frozen entry           +2.6210%

S4 resistance                     SHALLOW_BREAKOUT_HOLD_ACCEPTED / PASS
S5 execution                      WAIT_15M_STRUCTURE_RESET
5M structure                      HH / LL
15M structure                     LH / LL
S6 momentum-flow                  MOMENTUM_FLOW_HEALTHY / PASS
M13 base/effective disposition    WAIT_RETEST_CANDIDATE
M13 recovery gate                 FAIL

next resistance bottom            0.0517593
remaining first-zone room         +1.6882%
effective risk to frozen stop     3.3399%
effective R:R to first-zone line  0.5055R
```

This is the decisive boundary. Resistance has cleared and drift remains below
3%, but the required recovery structure has **not** cleared: both the latest
15M low and the latest 5M low are still `LL`. Under SOP v2.1, 15M remains the
entry-structure timeframe and 5M is execution precision; shallow acceptance
does not authorize ignoring a broken 15M entry structure.

The HUMA repair therefore correctly does not bridge this row.

For reference only, the current structural target engine would see the
nearest causal resistance line as the first target candidate. From the
original frozen entry, that line represented about +4.3534% and 5.3983R.
By 12:45 WIB, only +1.6882% / 0.5055R remained to the same line. This is
counterfactual economic telemetry, **not a historical M20 plan**, because
M19 never qualified OSMO and M20 never minted a target plan.

#### 12:50 WIB — micro structure improves, but economics and anti-chase fail

```text
current price                     0.0512
drift from frozen entry           +3.2258%
S4 resistance                     SHALLOW_BREAKOUT_HOLD_ACCEPTED / PASS
5M structure                      HH / HL
15M structure                     LH / LL
micro guard                       ELEVATED_MICRO
next resistance room              +1.0924%
effective R:R to first-zone line  0.27965R
```

This remains invalid for requalification and is independently blocked by R1
anti-chase.

### Exact downstream chain at accepted-resistance boundaries

At both 12:45 WIB and 12:50 WIB:

```text
M13  WAIT_RETEST_CANDIDATE
  ↓
M14  exact UG-12f9790951868d6b84c1 remains active
  ↓
M18  WAIT_RETEST / PHASE3_RETEST_REQUIRED
  ↓
QIN  WAIT_ENTRY_POLICY / PHASE5_NOT_ENTRYABLE
  ↓
M19  WAIT_ENTRY_POLICY / PHASE5_NOT_ENTRYABLE
  ↓
M20  WAIT_FINAL_QUALIFICATION / PHASE6_NOT_QUALIFIED
  ↓
M21  WAIT_TARGET_EXIT_PLAN / PHASE7_NOT_COMPLETE
```

No exact closed-bar boundary from 12:05–13:05 WIB produced the required
combination `resistance PASS + execution PASS + momentum PASS`.

At 13:04:16 WIB the OSMO source episode changed and M08 created a **new**
Opportunity ID `UO-08459bd859fc515b378e`. Evidence after that boundary
cannot be retroactively attached to `UO-8536483c261229ef7faa`.

### Negative control — ANIME

Exact ANIME control `UO-48eafa93113956c122bb` at 26 October 02:15 WIB
(19:15 UTC) remains protected on the same production code:

```text
M13 disposition    GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE
micro              CLEAR
resistance         WAIT_INSIDE_ACTIVE_RESISTANCE / FAIL
execution          WAIT_15M_STRUCTURE_RESET / FAIL
momentum-flow      PASS
HUMA recovery gate FAIL
```

The HUMA repair therefore does not weaken the initial resistance veto.

### Conclusion

No executable defect is proven for this exact OSMO issue.

The old diagnosis "resistance later passed but entry did not recover" is
incomplete. On the current production code, resistance does pass, but the
same exact causal boundaries do **not** have valid 15M/5M recovery structure.
When 5M improves later, 15M is still LL and the plan is already at or beyond
the existing anti-chase boundary with little first-zone room remaining.

Changing M13/S5/M18 to promote OSMO here would require weakening a valid
structure gate based on knowledge that price subsequently rose. That would
violate the SOP, exact-causal replay rules and the no-outcome-feedback rule.

**Decision:** no source patch, no service/timer change, no deploy, no READY
mutation. ISSUE-OSMO is closed as `BLOCKED / NO CODE CHANGE`.


---

## ISSUE-TREE — post-resistance execution-readiness causal replay — 28 October 2026

**Disposition:** `BLOCKED / NO EXECUTION-READINESS DEFECT PROVEN / NO CODE CHANGE`.
**Exact historical identity:** `TREEUSDT`, Opportunity `UO-194b60eb0c1816747db2`, Generation `UG-56b76fa724c5bd615960`, FAST, frozen entry `0.0407`.
**Effective production source:** `eca183a9ba8f452f1cfba94a38641cb1c550a4ac` (M13 schema 1.6.0, HUMA repair included); Git source/docs baseline `1a3d035aff5e26cefe7be2855a40a98f3afaa765`.

### Evidence and scope

The old production journals were read directly from the existing S8 BS root, without mutation. M13, M18, QIN/M19, and M21 exact identity were checked. The same *deployed* M13 functions for causal swing structure, S4 resistance, S5 adaptive execution-readiness, S6 momentum/flow and M13 recovery-to-generation were invoked on historical Binance **Spot** 5m/15m OHLCV with closed-bar cutoff (165 5m, 135 15m source rows; each evaluation used only the last 120 closed bars). 29 five-minute boundaries were reconstructed from 2026-10-23 22:20 UTC through 2026-10-24 00:40 UTC. This is an independent point-in-time **reconstruction**, NOT a claim that all 29 boundaries were natural historical M13/M19 service evaluations.

Preserved sanitized root receipt:

`/mnt/spot/research/ops_audit_receipts/root/issue_tree_s5_causal_replay_20261028.json`

SHA256: `a578b77ec134700dfd86ae45139994d0dcb9c7eeebae614d5e0e652f9d3ce809`.

| Closed 5m boundary (UTC) | Current | Frozen drift | 15m high/low | 5m high/low | S4 resistance | M13/S5 | First-zone room* |
|---|---:|---:|---|---|---|---|---:|
| 22:25 | 0.0413 | +1.474% | LH/HL | HH/LL | PASS shallow hold | WAIT_5M_RECLAIM_OR_HL | +0.033% |
| 22:45 | 0.0410 | +0.737% | LH/HL | HH/HL | PASS shallow hold | **EXECUTION_READY_NORMAL_RETEST** | +0.658% |
| 22:50 | 0.0408 | +0.246% | LH/HL | HH/HL | PASS shallow hold | **EXECUTION_READY_NORMAL_RETEST** | +1.151% |
| 23:05 | 0.0409 | +0.491% | LH/HL | HH/HL | PASS shallow hold | **EXECUTION_READY_NORMAL_RETEST** | +0.904% |
| 23:15 | 0.0410 | +0.737% | LH/HL | LH/HL | PASS shallow hold | **EXECUTION_READY_SHALLOW_ACCEPTANCE** | +0.220% |
| 23:55 | 0.0416 | +2.211% | LH/HL | LH/HL | WAIT inside resistance | EXECUTION_READY_REACCELERATION | -0.794% |
| 00:25 | 0.0419 | +2.948% | LH/HL | LH/HL | WAIT rejection/reclaim | EXECUTION_READY_REACCELERATION | +0.091% |
| 00:35 | 0.0428 | **+5.160%** | LH/HL | LH/HL | PASS shallow hold | EXECUTION_READY_SHALLOW_ACCEPTANCE | +2.843% |

*First-zone room is a counterfactual `(nearest causal resistance bottom / observed close - 1)`, not an M20-issued TP, not a complete economic plan, and not an independent M19 readiness claim. Risk and effective R:R proxies in receipt use the latest confirmed 5m structural low at the same closed-bar boundary, not a historical M20 final stop.

**Six** reconstructed boundaries met `resistance PASS + S5 PASS + drift < 3%`: 22:45, 22:50, 22:55, 23:00, 23:05, 23:15 UTC. Their nearest first-zone room was only **+0.220% to +1.151%**. At 22:45 the effective first-zone R:R proxy was 0.899R. At 22:50/22:55 it was 4.697R solely because the 5m structural-risk proxy shrank to 0.245%; the remaining first-zone room was still only 1.151%. **None proves an economically actionable complete entry plan.** Do not substitute a historical outcome or presumed distant TP for this causal room.

### Distinguish S5 recognition from M13 recovery and M18 admission

S5 **does** correctly recognize confirmed HH/HL after resistance acceptance on the new deployed release. The old claim that execution-readiness remained permanently unaware of TREE's post-resistance 5m HL is disproved. M13 recovery remains constrained independently:

- At 22:45 the reconstruction has base `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE` and `HIGH_MICRO`; at 22:50 `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE` / `CRITICAL_MICRO`. M13's narrow HUMA bridge does not override these states. This is not an S5 false negative.
- Actual historical M13 event at 22:48:09 recorded `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE / HIGH_MICRO`; at 22:50:32 it recorded `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE / CRITICAL_MICRO`, in agreement with reconstructed classification.
- Actual M18 event changed from `ENTRYABLE_RESEARCH_CANDIDATE` to `WAIT_RETEST` at 22:49:05, briefly reopened at 23:54:02 and returned to WAIT at 00:24:01. M19 exact historical state changes were 22:29:54 `WAIT_EXECUTION_READINESS`, 22:49:44 `WAIT_ENTRY_POLICY`, 23:55:48 `WAIT_ACTIVE_RESISTANCE`, 00:25:12 `WAIT_ENTRY_POLICY`. No historical canonical M21 READY was minted for the exact generation.
- At 00:35 reconstructed resistance and execution were both PASS, but drift from the frozen entry was **+5.160%**, independently violating R1's existing 3% active-generation anti-chase ceiling. Do not rebase old entry to force READY.

M9 historical journal shows 1h RS **OUTPERFORMING** at the relevant 22:47–22:55Z contexts, but its full numeric RS slopes are not preserved in those event rows. S6 computations in the detailed reconstruction use empty numeric-RS input and are **diagnostic only**, not full historical market-context parity. The record therefore does not claim complete production M13→M21 replay for each five-minute synthetic boundary.

### Negative controls, tests and safety

The unchanged active code retains the previously verified **ANIME** initial-resistance veto and **HAEDAL** active-resistance protective control; neither is promoted by any TREE analysis. Relevant production-source regression on the exact active release: `test_spot_v4_unified_invalidation_research_v1.py` + `test_spot_v4_final_qualification_v1.py` + `test_spot_v4_resistance_break_rearm_v1.py`: **81/81 PASS** (local VPS pytest, no GitHub paid/hosted CI).

Current observed VPS: Unified BS timer active/enabled and service Result=success; live-order changes=false for replay; no code or configuration changes, no restart, no PAPER/Telegram/BE/LIVE/READY mutation. Existing production release remains `eca183a9ba8f452f1cfba94a38641cb1c550a4ac` and rollback policy remains unchanged.

**Decision:** Close this exact ISSUE-TREE as `BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`. Executable S5 is able to identify the recovered 5m structure; the successful S4+S5 boundaries do not establish adequate economic room, and later accepted boundaries breach anti-chase. The +77% later outcome must not be used as a decision-time qualifier. No patch, additional owner, service, timer or forced READY is authorized.

---

## ISSUE-NIL — Strategy Matrix recall / causal threshold boundary — 28 October 2026

**Final disposition:** `BLOCKED / NO IMPLEMENTATION OR COHORT POLICY DEFECT PROVEN / NO CODE CHANGE`. This closes only ISSUE-NIL; ONT is a separate pending issue.

**Exact fixture:** NILUSDT, Opportunity `UO-56e6d197be08b7bd5525`, Generation `UG-8cfcc31c85d6e9781b6e`, market context `MC-de69ea7169bf2fc2ec3c`. Frozen M18 entry `0.08834`. Effective immutable BS executable production release `eca183a9ba8f452f1cfba94a38641cb1c550a4ac`; Git/docs starting point `75ff53428086c373083443aa7628d6e586be53bb`. SOP v2.1 canonical and entry-timing addendum v2.2 SHADOW/non-canonical; no new owner, lane/strategy, RS-slope override, future-outcome feedback or threshold tuning.

### Exact point-in-time parity

NIL QIN at `2026-10-27T04:12:50.157082Z` used existing M9 market-context as-of `04:11:17.722876Z`, closed Binance Spot 5m `04:09:59.999Z`, closed 15m `03:59:59.999Z`. Existing production historical events show M13 `GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE/CLEAR` at 04:11:37Z, M18 `ENTRYABLE_RESEARCH_CANDIDATE` at 04:12:49Z, QIN `WAIT_STRATEGY_PROFILE/NO_REVIEWABLE_MATCH` at 04:12:50Z, and M19 `WAIT_LANE_EVIDENCE` at 04:13:13Z.

Independent in-memory replay with official Binance Spot historical klines and **deployed M13 existing functions** found:

| Causal measure | Value |
|---|---:|
| RS 1H vs BTC | `+0.9343500332433363 pp` |
| FAST_PULLBACK RS 1H threshold | `>= +1.0 pp` |
| RS 1H rolling 5m slope | `+1.1238910415202197 pp` |
| RS 15M rolling 5m slope | `+0.7600747680911124 pp` |
| RS 4H | `-2.1904247436523527 pp` |
| M13 current closed reference / frozen entry | `0.08924 / 0.08834` |
| Drift from frozen | `+1.018791%` |
| S4 resistance | `CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT / PASS` |
| S5 execution | `WAIT_15M_STRUCTURE_RESET / FAIL` |
| 15m latest confirmed structure | `LH/LL` |
| 5m confirmed structure | `LH/HL`; micro-high reclaim=true |
| S6 momentum-flow | `MIXED_CONFIRMATION_CAUTION / PASS` |
| Next causal resistance bottom | `0.09006279` |
| First-zone remaining room | `+0.921997%` |
| Effective structural risk proxy | `1.467952%` |
| Effective R:R to first-zone proxy | `0.628084R` |

The first-zone geometry and R:R are **counterfactual diagnostics**, not an M20-issued TP/SL plan. Crucially, Strategy Matrix `FAST_PULLBACK` rejected NIL on **two independent conjunctive rules**: `FAIL:ema5_hold:>=:4` AND `FAIL:rs_1h_vs_btc_pp:>=:1.0`. Changing RS alone could not make the original QIN cell match, and changing QIN alone would not fix the real closed-bar 15m LL execution gate. The strong RS slope is known causally but is not a promoted Strategy Matrix override. No QIN/M19 implementation mismatch has been demonstrated.

### Bounded cross-sectional control: not sufficient to change policy

Reused the **existing M18-entryable → QIN exact-generation event ledger**, including actual FAST_PULLBACK match/rejection arrays, and fetched public Binance Spot closed 5m bars at the **QIN-recorded M9 evidence_as_of**, not the QIN evaluation clock. For RS slope, the production calculation compares current 1h excess-return with the previous **5m-shifted rolling 1h excess-return**; it does *not* compare one 1h window with the previous disjoint hour.

- 20 deliberately selected exact-generation QIN events (2026-10-27 02:00–07:00 UTC): seven FAST_PULLBACK `only RS 1H fail`, seven matched FAST_PULLBACK, six RS+EMA5 or additional failure controls. After excluding 2 records with materially old M9 context (IOTX 222m, WIN more than one day), 18 are comparable for this short-window sample.
- Define *near boundary* **descriptively** as RS 1H in `[+0.7,+1.3] pp`: nine valid sampled records. Among five `RS-only below 1.0`, 2/5 reached +4% sometime over the following 24h. Two `FAST_PULLBACK matched` cases reached +4% in 0/2. Both multi-gate failures (NIL, LSK) reached +4% in 2/2. These are **future high labels only**, NOT fillable opportunities, NOT time-ordered TP-before-SL evidence, NOT a statistical estimate of win rate or proof that a weaker threshold improves strategy expectancy.
- Near-boundary controls: CHIP RS `0.829`/RS slope `+0.404`, future 24h high `+7.58%`, low `-2.86%` (RS-only rejection); PARTI RS `0.713`, future high `+4.95%`, low `-5.47%` (risk counterexample); BEAMX passed at RS `1.297` but future high `+2.25%`, low `-5.15%` (matched does not guarantee success); ENA passed at RS `1.014` but future high `+3.69%`, low `-5.46%`; NIL near boundary was a multi-gate structural failure. Separate DODO control failed multiple criteria, future high only `+2.08%`, low `-8.52%`.
- This is **purposive small-sample screening, not a population-wide exhaustive cohort**, with unequal sample sizes and no price-path/fee/SL/R:R controls. Results can identify false negatives as future outcome labels but **cannot prove a systematic threshold policy defect**. Do not promote Sonar, RSI/RS-slope, or outcome into Strategy Matrix authority.

Receipt stored with sanitized full 20-case exact identity, timestamps, values and control labels:

`/mnt/spot/research/ops_audit_receipts/root/issue_nil_cohort_20261028.json`

SHA256 `a790ece3abf2bcce2e4da17a05a60101ba520afc1c05a1035c3737bd2e1a33ce` (read back after final receipt write). Exact source regression on production release: **98/98 passed** across QIN, M13 and M19 tests; eight focused in-memory positive/negative Strategy Matrix assertions **8/8 PASS**. No paid/hosted CI. Binance public REST/market data contract checked without changing client, endpoint, rate budget or data path.

### Decision and operational closure

No demonstrated implementation defect and no cohort-level evidence sufficient to override the frozen static `1.0 pp` requirement; the independent EMA5 hold and M13 15m LL also prevent actionable NIL entry. **Do not change Strategy Matrix, RS threshold, slope authority, QIN, M13, M18, M19, M20, M21 or trading risk guards.** This exact NIL missed move is an **outcome false-negative with legitimate causal WAIT**, not an executable bug. Existing ANIME/HAEDAL protective gate behavior and positive READY paths are untouched. No application deployment, restart, PAPER, Telegram, BE, LIVE, READY or order mutation required. Git documentation only; verify merged main / clean VPS checkout and unchanged executable SHA. Close ISSUE-NIL as `BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`; ONT remains pending and **was not investigated in this session**.


---

## ISSUE-ONT — two exact-episode M18 versus Strategy Matrix/QIN replay — 28 October 2026

**Status:** `BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`; ISSUE-ONT only. No ONT threshold relaxation, no new authority, no READY/PAPER/Telegram/BE/LIVE mutation. `MEDIUM`, `SWING`, and `EXIT` remain pending and were not investigated. SOP ANALISIS CRYPTO v2.1 is canonical; Entry Timing v2.2 remains SHADOW / NOT CANONICAL.

### Exact sources and identities

Current Git/checkout initial SHA `bc711fc9f4bdf68bb2f8583637d04c01b76628d4`. Effective Unified BS source release `eca183a9ba8f452f1cfba94a38641cb1c550a4ac` with M13 HUMA repair. Six existing source owners (M13, M14, M18, Strategy Matrix, QIN, M19) have byte-identical SHA256 between current Git checkout and effective production release.

The existing S8 BS root historical journals of M09, M13, M14, M18, QIN, M19 and M21 were matched by **exact immutable Opportunity + Generation ID**, never symbol-only. In-memory replays of current deployed M13 S4/S5/S6 and existing Strategy Matrix used historical official Binance Spot 5m/15m closed bars as of each **historical M09 market-data timestamp**, without future outcomes or unclosed bars. The modern source is deliberately applied to the earlier October 26 fixture to distinguish legitimate historical WAIT from repaired eligibility; we do not claim an old historical live binary already contained HUMA.

**Primary 27 Oct ONT:** `UO-ea1db2bffa243473a793 / UG-3116ebf36a2fc6623d9a`, M09 `MC-32e19541d801c470ac35`; M09 as-of `2026-10-27T10:51:39.040191Z`; closed 5m `10:49:59.999Z`, closed 15m `10:44:59.999Z`.

**Old comparison 26 Oct ONT:** `UO-651380710ae21dbee52b / UG-63279aab26d3b2891789`, M09 `MC-bfbd7f34d9ed6866b824`; as-of `2026-10-26T12:05:05.096823Z`; closed 5m `12:04:59.999Z`, closed 15m `11:59:59.999Z`.

### Exact-stage causal outcomes

| Evidence | 26 Oct OLD | 27 Oct PRIMARY |
|---|---|---|
| BTC context, macro | NEUTRAL, BTC_NEUTRAL_USDTD_RISING | NEUTRAL, BTC_NEUTRAL_USDTD_RISING |
| RS 1h / RS 4h against BTC | `+0.340662 / -0.000883 pp` | `+0.191932 / -0.799922 pp` |
| RS 1h slope | `-0.005410 pp` | `+0.554147 pp` |
| 5m closed observed | `0.04973` | `0.0484` |
| M13 disposition, micro | `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE / HIGH_MICRO` | `GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE / CLEAR` |
| 15m / 5m confirmed high-low | `LH/HL` / `LH/LL` | **`LH/LL` / `LH/LL`** |
| S4 active resistance | `CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT / PASS` | **`WAIT_INSIDE_ACTIVE_RESISTANCE / FAIL`** |
| S5 execution readiness | `WAIT_5M_BEARISH_STRUCTURE / FAIL` | **`WAIT_15M_STRUCTURE_RESET / FAIL`** |
| S6 momentum-flow | `MOMENTUM_FLOW_HEALTHY / PASS` | `MIXED_CONFIRMATION_CAUTION / PASS` |
| M14 natural event | `GENERATION_ACTIVE_RESEARCH` 12:06:15Z | `GENERATION_ACTIVE_RESEARCH` 10:53:09Z |
| M18 actual event | **`WAIT_RETEST`** 12:06:34Z | **`ENTRYABLE_RESEARCH_CANDIDATE`** 10:53:43Z; origin `0.0484` |
| QIN actual event | None; upstream M18 WAIT | `WAIT_STRATEGY_PROFILE/NO_REVIEWABLE_MATCH` 10:53:43.886625Z |
| M19 actual event | `WAIT_ENTRY_POLICY/PHASE5_NOT_ENTRYABLE` | `WAIT_LANE_EVIDENCE/CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE` 10:55:07Z |
| M21 actual event | `WAIT_TARGET_EXIT_PLAN` | `WAIT_TARGET_EXIT_PLAN` |

At the **primary** cutoff, the active code reconstructs 5m EMA13 hold = **4**, 15m EMA13 hold = **0**, coin 1h return `+0.623701%`, BTC 1h return `+0.431768%`, RS 1h `+0.191932 pp`, 4h RS `-0.799922 pp`. The full **11 Strategy Matrix reviewable-cell failure arrays match the exact natural QIN journal**; no cell matched before FAST-only ingress, none was suppressed, and no reviewable owner was lost during arbitration. `FAST_PULLBACK` failed only its **1h RS >= 1.0 pp** rule; `FAST_BREAKOUT` failed 1h RS >= 2.0; `FAST_MOMENTUM` failed 1h and 4h RS >= 3.0; MEDIUM/SWING cells failed separate 4h RS and 15m EMA hold/persistence criteria. **Do not weaken thresholds based on later motion.**

Primary observed = frozen origin `0.0484` (drift **0%**). Next causal resistance-zone bottom at `0.04839662` gives **-0.00698% first-zone room** (price already inside active resistance). An effective first-zone R:R is **not positive/actionable**; diagnostic numerical proxy `-0.00528R` must not be interpreted as a canonical M20 plan. Primary 5m micro high reclaim is true, but 15m remains `LL` and active resistance rejects the setup. **M18 ENTRYABLE is not M19 QUALIFIED and never automatically authorizes READY.**

At the **old** cutoff, nearest resistance-zone bottom `0.04992077` gives only **+0.3836% first-zone room** with `0.6813R` structural-risk proxy, not an M20 target. Current code confirms 5m `LH/LL`, no micro-high reclaim, and `HIGH_MICRO`, so pre-HUMA M18 `WAIT_RETEST` was not a missed valid admission. Historical M14 ended this old Generation's ownership at `12:11:15Z`; the new one ended at `10:57:44Z`. Later bars cannot be joined back to either expired Generation.

### Positive controls and verification

**Same exact QIN evaluation cycle (27 Oct 10:53:43.886625Z)** independently resolved `CVCUSDT` FAST_BREAKOUT, `ETHFIUSDT` FAST_PULLBACK, and `ZECUSDT` MEDIUM_PULLBACK through the existing Strategy Matrix/QIN owner. This is a local positive control that classification and lane arbitration actually work without opening a new owner. Negative protection is reproduced by old ONT HIGH_MICRO + 5m LL, and primary ONT resistance FAIL + 15m LL. Existing S4 resistance veto/Strategy Matrix negative-control tests were executed unchanged.

**Exact effective-release pytest on VPS:** `164 passed` across M13, M14, M18, QIN, M19, resistance and Strategy Matrix arbitration. Six Git-vs-runtime source-file SHA256 checks **PASS**. Direct ONT full 11-cell failure-array comparison **PASS**. No external hosted or paid GitHub CI.

Full sanitized receipt (root-controlled; JSON, mode 0644) with exact identities, event timestamps, archived natural-state changes, structural and numeric replays, eleven rejection reason arrays, positive controls, source parity and limitations:

`/mnt/spot/research/ops_audit_receipts/root/issue_ont_exact_episode_replay_20261028.json`

SHA256 `e2f519be132b42829b7f3c7329ed9dd82288d6ef361531601753c9a8b41900ce`.

### Acceptance decision and scope boundary

**Outcome A: TRUE.** Old ONT is legitimately WAIT because M13 micro/5m structural gates fail; new ONT legitimately reaches M18 ENTRYABLE but **QIN/Strategy Matrix has no valid reviewable cell**, and M13 entry-readiness would independently fail 15m LL and active resistance. No M18 or Matrix/QIN implementation defect proven. The newer M18 admission demonstrates the owner **can** convert eligible geometry; it does **not** prove that a positive future return is actionable. Historical M14/M18 were cross-checked against exact journal events rather than fully rehydrating archived complete registry snapshots; this is a scoped closed-bar reconstruction, not a claim that the entire historical service graph was executed atomically.

**No patch, no runtime deployment, no threshold/policy change, no service restart, no PAPER/Telegram/BE/LIVE/READY or order mutation.** For docs-only change, merge in authoritative Git and verify clean VPS documentation checkout at the merged SHA. `ISSUE-ONT CLOSED — BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`.


---

## ISSUE-MEDIUM — Single-owner Lane Arbitration & Signal Quality — 28 October 2026

**Final status:** `BLOCKED / POLICY HARM NOT PROVEN / NO CODE CHANGE`. This is an audit of **MEDIUM quality under the existing frozen single-owner Arbitrator V2**, not an investigation into whether MEDIUM can ever produce READY, and not an authorization to create a parallel MEDIUM owner or rewrite the strategy priority.

**Contract/source:** Git baseline `ac4d125e08ed2d14ee79e4f1a29e7b991e64dfbb`, effective Unified BS release `eca183a9ba8f452f1cfba94a38641cb1c550a4ac` (checked against VPS production). Six owner modules byte-identical between Git and running release: `final_qualification_evidence_v1`, `strategy_matrix_shadow`, `native_htf_structure_v1`, `lane_native_compatibility_v1`, `unified_invalidation_research_v1`, `final_qualification_research_v1`. Read `AGENTS.md`, canonical qualification/change-control documentation, Library SOP-ANALISIS-CRYPTO v2.1 (canonical), entry timing addendum v2.2 (SHADOW). Official Binance Spot REST kline handling checked: https://developers.binance.com/en/docs/products/spot/rest-api (milliseconds, historical candle ordering; request budget respected).

### Fixed existing Ledger cohort, exact Generation lineage

For reproducibility, population freezes **22 Oct 00:00 UTC–28 Oct 09:00 UTC** (= 28 Oct 16:00 WIB), before any later cycles are counted. QIN has **95 MEDIUM-lane events across 15 distinct OID+Generation pairs**. M19 has **91 MEDIUM events, nine `QUALIFIED_RESEARCH_CANDIDATE` events across four pairs**. Four M21 `CANONICAL_READY` can be attributed to a MEDIUM M19 qualification using the *same immutable OID+Generation*, despite M21 not storing `lane`:

| Native positive control | Exact Opportunity / Generation | QIN cell | M19 MEDIUM qualified → M21 READY (UTC) |
|---|---|---|---|
| INIT | `UO-9d073bc852812be1c79b / UG-280bd10c76943b5d9efd` | MEDIUM_BREAKOUT | 22 Oct 18:37:15 → 18:37:28 |
| BARD | `UO-913c2a5cbb2ce16943ba / UG-443790438a64c8aec531` | MEDIUM_PULLBACK | 24 Oct 21:58:03 → 21:58:29 |
| SCR | `UO-8153c00cef9a309a4e41 / UG-d1788ee54a8c198ec600` | MEDIUM_PULLBACK | 27 Oct 12:55:24 → 12:55:32 |
| SYN | `UO-0385d1e02ff87c7f3e37 / UG-fc37d512ccea33985d53` | MEDIUM_PULLBACK | 27 Oct 18:43:36 → 18:43:45 |

The BARD QIN MEDIUM record is 21:51:32Z but M19 qualified later with a **different** `market_context_id` at 21:58:03Z. This is exact Generation lineage, **not atomic same-market-context parity**. The other three controls have same-context lineage. M21 READY remains a plan signal; **not proof of a Spot fill, fill price, realized PnL, position close or hold duration**.

The frozen QIN population contains **374 FAST+MEDIUM multi-match events across 103 exact Generation pairs**. Results after ingress/owner selection: **346 FAST**, **28 no Lane** due `INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES`; not 374 lost MEDIUM trades. Re-evaluation of every event's `matched_cells_after_ingress` via **the active `_reviewable_owner()` policy matched the natural primary owner in all 374/374 cases**. This is deterministic implementation parity, not economic validation. Static priority is `FAST_MOMENTUM=10, FAST_BREAKOUT=11, FAST_PULLBACK=12`, preceding `MEDIUM_MOMENTUM=20, MEDIUM_BREAKOUT=21, MEDIUM_PULLBACK=22, MEDIUM_TREND_FOLLOWING=23`. MEDIUM native structure is checked only for its chosen MEDIUM owner; a FAST primary does not create a second independent MEDIUM admission.

### Bounded exact-causal quality control — 12 immutable Generation fixtures

From the frozen population, purposively selected **four native controls** (above) and **eight collision Generations**: BANK, QI, SOLV, HUMA-22, HUMA-28, DODO-25, NIL-25, ERA-23. HUMA-22 and HUMA-28 are *different exact Generations*, never one symbol-only history. Full 12 rows with OID, GID, QIN/M19/M21 timestamps, matched cells, owner, market as-of, closed 1D/4H/1H/15m/5m bars, numeric RS, frozen drift, S4/S5/S6, structural-risk/room proxies, full 4h/24h MFE/MAE labels and censor flags are in the receipt.

Use the **deployed** `build_native_htf_structure()` and `evaluate_lane_native_compatibility()` on the official Binance Spot point-in-time 1D/4H/1H frames. Existing M13 S4/S5/S6 was recomputed on historical closed 5m/15m and BTC 5m as-of each QIN M9 reference. The production `MEDIUM` native thesis checks **4H bias + 1H confirmation**; 15m is entry structure and 5m precision. A MEDIUM Matrix match alone is **not** full 4H→1H→15m admission.

| Exact fixture, chosen owner | MEDIUM 4H/1H native | S4 resistance / S5 timing at causal as-of | M19 outcome on recorded owner | 4h MFE / MAE only from post-as-of 5m bars |
|---|---|---|---|---|
| INIT / MEDIUM_BREAKOUT | PASS | S4 WAIT / S5 PASS | QUALIFIED; M21 READY | +1.10% / −0.80% |
| BARD / MEDIUM_PULLBACK | PASS | S4 WAIT / S5 PASS | qualified at later context; M21 READY | +2.43% / −2.95% |
| SCR / MEDIUM_PULLBACK | PASS | S4 PASS / S5 PASS | QUALIFIED; M21 READY | +4.78% / −0.92% |
| SYN / MEDIUM_PULLBACK | PASS | S4 PASS / S5 PASS | QUALIFIED; M21 READY | +1.52% / −1.48% |
| BANK / FAST_PULLBACK + MEDIUM_PULLBACK → FAST | PASS | **S4 FAIL** inside resistance / S5 PASS | WAIT_ACTIVE_RESISTANCE | **+11.71%** / +0.33% |
| QI / FAST_PULLBACK + MEDIUM_PULLBACK → FAST | **FAIL** 4H bearish LH/LL | S4 FAIL / S5 FAIL | WAIT_ACTIVE_RESISTANCE | +2.35% / −2.92% |
| SOLV / FAST_BREAKOUT + MEDIUM + SWING → FAST | PASS | S4 PASS / S5 PASS | **FAST QUALIFIED; M21 READY** | **+7.72%** / −0.20% |
| HUMA-22 / FAST_BREAKOUT + MEDIUM → FAST | PASS | S4 FAIL / S5 FAIL | WAIT_ACTIVE_RESISTANCE | +0.56% / −5.79% |
| HUMA-28 / FAST_BREAKOUT + MEDIUM + SWING → FAST | PASS | S4 PASS / S5 PASS | **FAST QUALIFIED** (no M21 READY at sampled cycle) | +3.61% / −2.73%, **censored** |
| DODO-25 / FAST_PULLBACK + MEDIUM_PULLBACK → FAST | PASS | S4 PASS / **S5 FAIL** reclaim/HL | WAIT_EXECUTION_READINESS | **+25.28%** / −1.54% |
| NIL-25 / FAST_BREAKOUT + MEDIUM_MOMENTUM → FAST | PASS | **S4 FAIL** / S5 FAIL | WAIT_ACTIVE_RESISTANCE | +1.32% / −1.78% |
| ERA-23 / FAST_BREAKOUT + MEDIUM + SWING → FAST | **FAIL** 4H/1H opposed/conflicted | **S4 FAIL** / S5 FAIL | WAIT_ACTIVE_RESISTANCE | +5.96% / −3.20% |

**Summary:** all four MEDIUM-native controls pass 4H/1H compatibility; **6/8** collisions also pass MEDIUM native HTF, but only **2/8** collision fixtures (SOLV and HUMA-28) pass HTF **and** S4 **and** S5 at the sampled cutoff. Both already reached M19 `QUALIFIED_RESEARCH_CANDIDATE` with the **existing FAST owner**. QI and ERA fail native 4H/1H. BANK is blocked by active resistance; DODO fails 5m confirmation. Therefore selection of FAST is **not proven to have removed an economically qualified MEDIUM trade** on these fixtures.

**Confront the strongest outcome counterexamples without hindsight tuning:** DODO went as high as **+25.28% in 4h** after a closed-bar `WAIT_5M_RECLAIM_OR_HL`; BANK +11.71% after `WAIT_INSIDE_ACTIVE_RESISTANCE`. These are *outcome false-negative labels*, not accepted alternative MEDIUM entries. They do not establish a pre-decision MEDIUM target/SL, actual fill, stop-before-TP sequencing, fees, or expectancy. Conversely MEDIUM-native READY is not proof the entry was economical. First-zone room/R:R diagnostics are **not M20-issued exit plans**; some sampled READY references have tight next resistance. For example, INIT closed reference vs frozen entry gives **+3.27765% drift**, SYN **+3.00992% drift**; research drift alone is not a canonical anti-chase order rejection or evidence of a filled chase.

**Censoring and as-of discipline:** all but HUMA-28 (**11/12**) have a complete subsequent 4h price-label window; only **6/12** have a complete 24h window as of 28 Oct 09:00 UTC. Price extremes of incomplete windows are *right-censored*, never counted as complete 24h returns. INIT's historical QIN evidence_as_of is **21.37 min** before QIN evaluation, HUMA-28's is **52.22 min** older. They are strictly replayed at their recorded causal market context, but excluded from any claim about a fresh contemporaneous alternate entry. BARD changes market context between QIN and eventual M19 qualified. No actual historical Spot entry/exit fills and **no measured position hold duration** were available in the inspected S8 research evidence. No true FAST vs MEDIUM paired performance experiment can be computed without promoting a parallel owner, which the architecture forbids.

### Acceptance and verification

- **Implementation:** `374/374` exact-generation QIN owner results equal deployed frozen Arbitrator-V2 code, with **3/3** positive/negative direct owner assertions. `136/136` deployed-source targeted pytest PASS for Matrix, native HTF, Lane, M19 and M21; six code file SHA256 Git/runtime PASS. No user-paid GitHub CI.
- **Policy:** Static FAST preference and 28 family-conflict no-owner cases are observable by contract, but no same-cutoff, economically actionable **MEDIUM alternative with a verifiable superior fill/hold/exit** is established. A causal treatment-effect or expectancy difference is **not identifiable** from 12 purposively selected Generations or 374 diagnostic events. Do **not** change frozen single-owner architecture, promote extra MEDIUM owner, edit priority or tune thresholds. Any such change would be out of scope of a bugfix and requires a separately authorized canonical change-control decision (subject to owner hard freeze).
- **Decision:** `ISSUE-MEDIUM CLOSED — BLOCKED / NO IMPLEMENTATION OR POLICY DEFECT PROVEN / NO CODE CHANGE`. No source edit, deploy, service/timer restart, historical READY mutation, PAPER, Telegram, BE, LIVE or order changes. Verify docs-only merged SHA on actual clean VPS Git checkout. SWING and EXIT still pending, not started.

Audit evidence receipt (root-controlled, mode 0644):

`/mnt/spot/research/ops_audit_receipts/root/issue_medium_arbitration_cohort_20261028.json`

**SHA256:** `df67681a9e0132ba7314db317bd50dbb4266d2f4b1c6d86867cfcf382ebc5691`. This receipt is a finite read-only audit, not a new pipeline, scheduler or alternative Lane producer.

---

## ISSUE-SWING — Session 1, 28 Oct 2026: 1W/1D/4H alignment (PARTIAL)

**Status: PARTIAL / CONTRACT MISMATCH PROVEN / SHADOW VALIDATION REQUIRED / NO CODE CHANGE.** Main baseline `87e683d84d30b3a63b78ae0934bc49bc4c7bac12`, active source `eca183a9ba8f452f1cfba94a38641cb1c550a4ac`. Owner SWING contract = 1W bias, 1D confirmation, 4H entry/trigger. Deployed `lane_native_compatibility_v1` requires 1D+4H, `lane_entry_timing_v1` additionally requires 1H and 15M (5M optional); parent thesis/invalidation also follow old 1H/4H/D1. Existing `build_native_weekly_structure_v1` uses closed 1W, left/right 3/2, minimum 40 bars and 14-day freshness guard, but `decision_authority=NONE` and is excluded from ordinary HTF. Owner reports weekly shadow flag OFF; not independently read or changed. An isolated 1W gate patch would leave the owner contracts inconsistent.

**Exact PEPE:** `UO-6df2db6fbb605c2fcbbc / UG-97cbca535d5389066a51`. At M9 as-of `2026-10-28T04:06:13.861408Z`, closed 5M `04:04:59.999Z`, closed 15M `03:59:59.999Z`, QIN `04:07:38Z` selected `SWING_MOMENTUM`, old HTF PASS. M18 earlier ENTRYABLE with origin `0.00000494`; closed-5M reference `0.00000488` = -1.21457% observational drift. M19 `04:08:08Z` `WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP`; M21 `WAIT_TARGET_EXIT_PLAN`. Numeric actual selected thesis risk, resistance room and M20 R:R not in compact historical event: **UNVERIFIED**; risk veto remains. Earlier same exact Generation QIN `03:57:58Z` was `INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES` at a different market-context ID. Later M18 reverted WAIT_RETEST; never retroactively promote.

**Six frozen exact Generation fixtures, Binance Spot historical close-time bounded to respective QIN evidence_as_of; reconstructed existing SMC confirmed-pivot rules, manual research-only 1W/1D/4H proxy (NOT deployed weekly runner parity):** PEPE weekly SUPPORTIVE and old 1D/4H PASS; HAEDAL `UO-64a98e2b2dd5aa2b40bb / UG-81dcc1728665afba458c` and OSMO `UO-378d8cb0098ff4c7aa6a / UG-133afa1fb53ac062856e` both old QIN SWING PASS but weekly OPPOSING (bearish), so proposed weekly veto would change classification. OSMO QIN later reused older 22 Oct market-context as-of: do not treat as new fresh evidence. BMT `UO-adf218961668f910859f / UG-3f616409c0a5ff053981` weekly supportive but 1D CONFLICT; INIT `UO-8e5ada7a44fb49bb1032 / UG-09c62b146fe3f80eba40` 1W/4H CONFLICT; ERA `UO-8c02f670d4cda29b423d / UG-9c3694e64029a436ffb2` weekly OPPOSING and 1D CONFLICT. Negative controls would not pass proposed full bias/confirmation/trigger proxy.

**Post-T0 4H MFE/MAE labels only, not executions:** PEPE +0.82%/-3.48%, HAEDAL +42.17%/-1.06%, OSMO +2.08%/-5.30%, BMT +1.07%/-9.42%, INIT +5.34%/-2.78% (window incomplete), ERA 0.00%/-4.96%. At cutoff 28 Oct 09:30 UTC only OSMO/BMT 24H outcomes complete. HAEDAL's strong later rise despite bearish 1W is an explicit counterexample to claiming weekly hard-veto superiority from this sample. No actual fill/hold duration or weekly shadow natural receipts established.

**Decision:** Old canonical source/docs deliberately implement 1D/4H; owner business requirement conflicts. **PARTIAL, not NO DEFECT, not REPAIR DONE.** Next same ISSUE: verify effective weekly flag/wiring, run actual existing `build_native_weekly_structure_v1` on causal fixtures with negative controls, reconstruct PEPE selected numeric thesis stop/risk/resistance room, validate 4H trigger and holding suitability, then bounded opt-in observer-only 1W natural shadow with separately governed canonical promotion. Do not create new owner, change timer/service, waive 5M/15M safeguards, or alter M21 READY. EXIT pending. Official Binance API: https://developers.binance.com/en/docs/products/spot/rest-api.


## 2026-10-28 — ISSUE-SWING Session 2: existing 1W observer controlled activation

**Status: PARTIAL / SHADOW ON / WIRING VERIFIED / WAIT_NATURAL_EXACT_SWING / NO CANONICAL PROMOTION.**

The VPS documentation checkout was first synchronized cleanly from `87e683d84d30b3a63b78ae0934bc49bc4c7bac12` to the Session-1 merge `a827d045b6f036acb45f7addd4f04b8796c1aaff`. The executable Unified BS release remains `eca183a9ba8f452f1cfba94a38641cb1c550a4ac`.

Preflight on the exact active release:
- focused weekly observer tests: **14 PASS**;
- direct `build_native_weekly_structure_v1()` replay for PEPE `UO-6df2db6fbb605c2fcbbc / UG-97cbca535d5389066a51` at QIN cutoff `2026-10-28T04:07:38.642376Z` succeeds when executed as the production `spotv4bs` user through the existing public-market UDS broker;
- the packet contains 160 closed weekly rows, cutoff `2026-10-25T23:59:59.999Z`, `status=PASS`, `causal_boundary_verified=true`, `decision_authority=NONE`, `execution_effect=NONE`;
- the same root-shell probe is intentionally rejected/reset by the peer-credential-protected broker; this is not a weekly-builder defect.

Official Binance Spot REST documentation was rechecked: `GET /api/v3/klines` supports case-sensitive `1w`, request weight 2, and publishes explicit close-time provenance. No exchange contract change blocks the existing weekly observer.

Controlled runtime activation used only the existing service and existing observer:
`/etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzzzzzzzzzzzzzzzzzzz-swing-1w-shadow-on-20261028.conf`
with `SPOT_V4_SWING_1W_SHADOW_ENABLED=1`, followed by `systemctl daemon-reload`. No executable release, service definition, timer cadence, READY/PAPER/Telegram/BE/LIVE authority or order path changed.

First natural post-activation Unified BS cycle:
- start `2026-10-28 10:57:24 CET`;
- end `2026-10-28 10:59:41 CET`;
- service `Result=success`;
- observer model `SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1`;
- `status=WAIT_NO_EXACT_SWING`;
- `fetch_count=0`, `max_requests_per_run=1`, contexts empty;
- `decision_authority=NONE`, `execution_effect=NONE`;
- `m19_qualification_recalculated=false`, `m21_ready_mutated=false`;
- READY/PAPER/Telegram/BE/LIVE mutation flags all false.

This proves the opt-in wiring can remain enabled safely, but **does not yet provide a natural exact-current SWING 1W observation** because no exact current SWING Long candidate existed in that cycle. Canonical SWING remains on the old contract and MUST NOT be promoted to 1W→1D→4H from this receipt alone.

Rollback for the observer flag is bounded to removing the above drop-in and running `systemctl daemon-reload`; no state rewrite is required.

Next bounded session remains the same ISSUE-SWING: wait for/capture a natural exact-current SWING candidate with the observer ON, verify its closed-weekly packet and 4H target-trigger proxy against negative controls, then decide whether a separately governed canonical policy promotion is justified. EXIT remains pending.


---

## 2026-10-29 — ISSUE-SWING Session 3: M19 observer 1W persistence repair and production proof

**Scoped outcome: SOURCE REPAIR DEPLOYED AND VERIFIED / WAIT_NATURAL_EXACT_SWING / NO CANONICAL PROMOTION.** P1 SWING remains PARTIAL; the owner rule stays 1W bias, 1D confirmation, 4H trigger, not yet promoted in canonical decision logic.

**Root cause:** the existing post-M19 opt-in closed-1W shadow packet was only stored in overwritten M19 latest.json. Existing M19 events.jsonl contained only qualification status transitions, while parent service retained the child stdout tail (maximum 2KB). Therefore historical exact 1W PASS/WAIT could not reliably be audited. On 28 Oct, GTCUSDT had natural exact M18 entryable / M19 SWING at 11:43 UTC: UO-9106435a59c2adff46d3 / UG-92d023f4db1db554f72f / MC-9c295e9481f9eba684bb, but M19 correctly returned WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP. It was not an approved trade; observer absence is NOT evidence of failed Binance retrieval.

**In-place change:** merged PR #1762, commit 76f2a71aa32b6b7f5e16e645285a7bc617284839, modifies only existing scripts/spot_v4_final_qualification_v1.py and existing tests/test_spot_v4_s3_swing_conditional_weekly_20261027.py. The existing events.jsonl now additionally receives SWING_1W_SHADOW_OBSERVATION only for exact-current shadow SWING, preserving opportunity/generation/market-context/entry-policy/qualification identity, causal closed-1W cutoff, verified structure or explicit WAIT. Invalid future cutoff becomes WAIT_OBSERVATION_INTEGRITY (never a positive structure); no candidate, mismatched identity or non-shadow packet adds an event. Original M19 qualification event classifications and events_emitted counts are unchanged. No strategy owner, new service, timer, collector, Binance requests, READY, PAPER, Telegram, BE or LIVE authority changed.

**Tests and source:** targeted VPS pytest 71/71 PASS including positive, negative, identity, stale/future candle, mutation-guard and original qualification tests. Original active source M19 SHA256 b449c420680d7973d7fbb9814389f903849659e9a5b3086b2593d60f9e563c8f matched VPS Git baseline. Patch source SHA256 737eeece911c5ca62583bdcfbe3ed33d0107bb2da0ae80043de80b77d30d7265 matched reviewed Git bytes. Binance Spot REST 1w/closed-candle documentation checked; API/client path unchanged.

**Controlled deploy:** old root-owned immutable BS release eca183a9ba8f452f1cfba94a38641cb1c550a4ac preserved. New root-owned release is a surgical copy of that deployed baseline overlaying only the reviewed M19 file, NOT a claim of whole-tree byte identity with Git main. First candidate used a descriptive release directory name and failed startup on strict S8 PathContractError: exact SHA required; operator promptly restored the original pin and active timer, without rewriting journals. After correcting to exact 40-character path /opt/bottrade-spot/releases/76f2a71aa32b6b7f5e16e645285a7bc617284839, real entrypoint --help preflight passed under spotv4bs with trusted-root flags. Operator paused only existing spot-v4-unified-bs-v1.timer, drained original one-shot, backed up M19 state and final controlling systemd pin, switched that existing pin, daemon-reloaded, and restored the same timer. No PAPER or other service restarted.

**Actual VPS verification:** first natural Unified BS timer cycle started 2026-10-29 10:30:14 UTC, completed 10:33:52 UTC with status 0/SUCCESS. Existing FINAL_QUALIFICATION_SIDECAR receipt at 10:33:38.444927 UTC = PASS / returncode 0 / source_release exact 76f2a71aa32b6b7f5e16e645285a7bc617284839. M19 summary evaluated 10:33:37.080706 UTC: swing_1w WAIT_NO_EXACT_SWING, fetch_count 0, contexts 0, decision_authority NONE; ready_mutation, paper_mutation, be_mutation, live_order_change all false. This **proves production deployment/wiring and no-candidate safety**, not natural exact-current 1W persistence yet.

**Rollback:** root-private original M19 state and original source-pin copy: /mnt/spot/backup/issue-swing-1w-evidence-76f2-exact-20261029T102844Z/. To revert, pause ONLY Unified BS timer, drain its one-shot, restore original-bs-pin.conf into /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzzzzzzzzzzzzzzz-m11-stage-coverage-71b1c5f4.conf, systemctl daemon-reload and restore the timer; confirm old eca183a9... ExecStart. Do NOT restore stale M19 event journals, replay historical generations or mutate PAPER.

**P1 next gate:** await a new natural exact OID+GID+MCID SWING 1W observer journal row, verify Binance closed weekly packet, 1D confirmation, 4H trigger, numeric structural risk/room and negative controls before any separately governed canonical SWING promotion. No P2 FAST or EXIT work began.


---

## 2026-10-29 — ISSUE-SWING Session 4: exact-current availability and historical 1W/1D/4H replay

**Status: PARTIAL / WAIT_NATURAL_EXACT_SWING / HISTORICAL_CAUSAL_REPLAY_PASS / NO CANONICAL PROMOTION / NO CODE CHANGE.** This session is read-only for production market/trading logic; it does not claim the new 1W journal writer has been naturally exercised for a SWING candidate.

**Real post-deployment census:** At about 2026-10-29 11:44 UTC, production BS still used the merged exact release 76f2a71aa32b6b7f5e16e645285a7bc617284839 with timer active. M19 observer summary: WAIT_NO_EXACT_SWING / fetch_count=0 / contexts=0; READY/PAPER/BE/LIVE mutation flags false. From 2026-10-29 10:30 UTC onward, existing M19 events.jsonl contained 223 qualification events, of which **0** had canonical lane SWING; existing M18 events contained **34** ENTRYABLE_RESEARCH_CANDIDATE_OPENED events; M19 existing journal contained **0** SWING_1W_SHADOW_OBSERVATION records. The absence of observed SWING is an eligibility gap, not a failed observer call or an excuse to fabricate a sample.

**Current GTC identity is NOT the old GTC opportunity:** New GTCUSDT UO-a66aec506533619a79b4 / UG-ef7c3e4da48609499aad was M18 ENTRYABLE, but M19 reported WAIT_LANE_EVIDENCE / CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE, with canonical lane null. Existing QIN row had six coincident matrix matches: MEDIUM_BREAKOUT/PULLBACK/TREND_FOLLOWING and SWING_BREAKOUT/PULLBACK/TREND_FOLLOWING, but candidate_lane=null and lane native compatibility WAIT_LANE_OWNER. This does not authorize arbitrarily selecting SWING, weakening the owner gate, or fetching 1W merely because a raw matrix cell matched. Only a single exact canonical lane owner can satisfy the current post-M19 observer selector.

**Frozen historical natural GTC:** On 2026-10-28 11:43:09–11:43:30 UTC, GTCUSDT UO-9106435a59c2adff46d3 / UG-92d023f4db1db554f72f / MC-9c295e9481f9eba684bb had a unique QIN SWING_MOMENTUM match, M18 ENTRYABLE, QIN IDENTITY_EVIDENCE_VERIFIED with old 1D/4H lane-native compatibility PASS, and M19 SWING WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP. M19 veto stands. Compact historical event data does not substantiate a numeric risk/R:R/room reconciliation, so no numerical risk claim is made.

**Separate offline point-in-time native structural replay, NOT a natural observer receipt:** Retrieved Binance Spot GTCUSDT 1W/1D/4H klines with endTime=2026-10-28T11:43:30.368459Z using read-only public Binance connector; filtered out all unfinished candles, retained 160 closed 1W, 180 closed 1D, 180 closed 4H. Executed the exact deployed native HTF source (via existing production release Python interpreter), using an in-memory replay client for 1W and existing _timeframe_snapshot for 1D/4H, without writing production files or trading state. Structural evidence:

| TF | Last closed UTC | Native structure | Latest high/low | Latest event | Causal |
| --- | --- | --- | --- | --- | --- |
| 1W | 2026-10-25 23:59:59.999 | BULLISH | HH / HL | BULLISH BOS (event at 2026-10-04) | PASS |
| 1D | 2026-10-27 23:59:59.999 | BULLISH | LH / HL | BULLISH BOS (event at 2026-10-12) | PASS |
| 4H | 2026-10-28 07:59:59.999 | BULLISH | LH / HL | BULLISH CHOCH (event at 2026-10-28 07:59) | PASS |

Replay status=PASS and causal_boundary_verified=true on each TF. **4H fresh_bullish_choch_then_bos=false**; a bullish structural snapshot or CHOCH alone does not establish a canonical final 4H entry trigger, and neither a 1W nor 1D bias can cancel the original M19 structural-risk veto. Negative control mutated the weekly close time into the future and correctly produced WAIT_WEEKLY_FUTURE_CLOSED_BAR / available=false / causal_boundary_verified=false / ready_mutation=false.

**Interpretation:** Offline native structure replay is useful historical evidence and confirms closed-candle causal handling, but does not prove the actual post-M19 opt-in observer emitted an exact-current 1W event, does not establish 4H entry acceptance, and does not prove strategy profitability. The current standard still requires natural exact OID+GID+MCID 1W observer evidence and whole-lane 1W/1D/4H acceptance with M18/M19 numeric stop, room, R:R and anti-chase controls before canonical SWING change. No trading code, systemd, timer, PAPER, BE, or LIVE modification occurred in this session.

Reference: https://developers.binance.com/en/docs/products/spot/rest-api (public market-data chronological/endTime semantics and timestamp units). No additional Binance sender, collector, feeder, service, or decision owner was added.


### 2026-10-29 Session 4 addendum — FIRST NATURAL EXACT 1W OBSERVER RECEIPT

**This later natural event supersedes only the earlier point-in-time 11:44 UTC count of zero observer receipts. Scoped observer evidence persistence: NATURAL PASS; complete canonical SWING 1W/1D/4H contract: STILL PARTIAL / NO PROMOTION.**

On 2026-10-29 11:48:57.818971 UTC, the original S8 service (merged deployed release 76f2a71aa32b6b7f5e16e645285a7bc617284839) emitted and persisted a real SWING_1W_SHADOW_OBSERVATION in the existing M19 events.jsonl. It is not a fabricated/backfilled historical receipt. Identifiers: GTCUSDT, UO-a66aec506533619a79b4, UG-ef7c3e4da48609499aad, MC-2e7261e1fbab648269bd, EP-b100f16a58ccc510b797, qualification FQ-9e0158c581798989ad33; unique event_id SW1-2896cbf3291715c8b53e. Exact QIN event at 11:48:17.737768 UTC had the same OID/GID/MCID/entry-policy identity, lane SWING, IDENTITY_EVIDENCE_VERIFIED and LANE_NATIVE_HTF_COMPATIBILITY_PASS (which still follows the old lane timeframe roles). The same M19 evaluation appended a FINAL_QUALIFICATION_STATE_CHANGED event, SWING / WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP, qualification_pass=false. A subsequent independent natural observer receipt appeared at 11:53:36 UTC with the same OID/GID but a newer MCID: do not merge or rebind those exact contexts.

The first natural 1W receipt: status EXACT_1W_OBSERVATION; closed_bar_cutoff 2026-10-25T23:59:59.999Z; available=true; causal_boundary_verified=true; 1W BULLISH, confirmed HH/HL and last BULLISH BOS; actual model SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1; all decision/execution/PAPER/READY/Telegram/BE/LIVE mutation flags false. The weekly S/R output reports inside_active_resistance=true (active 1W resistance 0.237863–0.38536); this is adverse room evidence, not a trading instruction.

At the same frozen observer as-of 11:48:57.818971 UTC, separate read-only Binance Spot public klines and the existing native HTF structure functions were used to replay **1D and 4H**, excluding one unfinished candle in each TF: both status=PASS and causal_boundary_verified=true. 1D last close 2026-10-28 23:59:59.999 UTC: BULLISH LH/HL with last BULLISH BOS, fresh_bullish_choch_then_bos=true. 4H last close 2026-10-29 07:59:59.999 UTC: BULLISH HH/HL, last event BULLISH CHOCH; fresh_bullish_choch_then_bos=false. Future-4H close negative control returned WAIT_FUTURE_CLOSED_BAR / available=false / causal_boundary_verified=false. This **offline replay** is not an independent canonical entry trigger. The M19 state at 11:53:36 UTC for the SAME GTC generation but NEW MCID remained WAIT_BETTER_ENTRY with thesis_structural_risk_pct=13.882558325984123 versus research lane risk_max_pct=5.0; generation_risk_pct=1.675619337769578. Do not apply the later numeric value retroactively to the first MCID without its own frozen receipt. Phase6 risk veto persists. Exact generation was absent from M21 ready_feed.json at the subsequent read-only check.

**Result:** natural M19 1W evidence persistence from PR #1762 is now production-proven. No further logging patch is justified. But existing QIN thesis_roles SWING still state regime_reference=1d, parent_thesis=4h, confirmation=1h, entry_precision=15m, fill_precision=5m, contrary to owner's desired 1W bias, 1D confirmation, 4H trigger. Changes to canonical timing/strategy must be reviewed across existing owners with risk controls and explicit normal promotion gates, not inferred from the observer-only 1W bullish result. Do not weaken M19 veto or mark P1 complete. No code, service, scheduler, M21, PAPER, BE, or LIVE changes in this follow-up.


---

## 2026-10-29 — ISSUE-SWING Session 5: canonical timeframe alignment safety preflight

**Result: BLOCKED FOR CANONICAL CODE CUTOVER / NO CODE CHANGE / OLD RUNTIME RETAINED.** This is a bounded preflight for the owner's SWING 1W bias -> 1D confirmation -> 4H entry/trigger requirement. It does NOT reverse the Session-4 natural weekly receipt PASS or weaken the retained M19 structural-risk veto.

**Exact source and running baseline.** Authoritative Git and clean VPS documentation checkout: 81ebf524feac2c94bedaa11b8caa3bd88fa60981. Production Unified BS still runs the surgical immutable M19 evidence release 76f2a71aa32b6b7f5e16e645285a7bc617284839 (its weekly observer is optional after M19). Reviewed AGENTS.md owner timeframes and hard freeze, canonical freeze/sectors, Library SOP-ANALISIS-CRYPTO-v2.1.md and experimental/SHADOW, NOT canonical v2.2 timing addendum. Official Binance Spot API/changelog last official changelog update seen 2026-09-18; closed-bar 1w supported. No need for a new service, timer, market feeder, READY owner or LIVE endpoint.

**Why a one-line SWING timeframe change is unsafe:**

1. Native causal HTF producer screener_v33/spot_v4/native_htf_structure_v1.py fetches HTF_SPECS 1h/4h/1d only. Its build_native_weekly_structure_v1 is separately available but the current M19 1W invocation is after the normal M19 qualification, and has decision_authority NONE.
2. QIN owner screener_v33/spot_v4/final_qualification_evidence_v1.py builds native HTF first, then selects one exact Strategy Matrix owner, then calls evaluate_lane_native_compatibility. That function currently requires SWING 1d+4h; simply changing REQUIRED_TIMEFRAMES to 1w+1d+4h with no upstream packet makes every SWING candidate miss 1w and fail closed.
3. The canonical parent/child owners retain different old semantics: dual_invalidation_v1 SWING execution 1h/15m/5m versus thesis 4h/1d; lane_parent_thesis_lifecycle_v1 restricts thesis invalidation to 1h/4h/1d and its confluence SWING source to 1d+4h; lane_entry_timing_v1 SWING D1/4H parent -> 1H confirmation -> 15M acceptance -> optional 5M precision. canonical_medium_swing_admission_v1 consumes parent/timing admission and gates M20/M21. A metadata-only change would not implement the owner's trigger.
4. A counterfactual **in-memory only** QIN experiment (source market packet MEGAUSDT, NOT promoted or reclassified as actual SWING) had native packet timeframes [1d,1h,4h]. Calling the existing compatibility function as hypothetical SWING/LONG yielded PASS under old 1d+4h, but WAIT_LANE_STRUCTURE, MISSING_1W if only its required TF tuple is changed. No production state or source was written.
5. Same-generation natural GTCUSDT M19 (29 Oct 11:48–11:53 UTC) correctly remained WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP, with observed 1W active resistance and later exact MCID risk 13.8826% vs 5% research lane cap. Do not use bullish weekly bias to override the risk veto.

**Exact verification of current baseline before any code modification:** owner-local tests native_htf_structure, lane_native_compatibility, lane_entry_timing, conditional_swing_weekly: 63/63 PASS. Adding the pre-existing canonical_medium_swing_admission_s4 test file caused SIX baseline failures: TARGET_EXIT_PLAN_RESEARCH_CANDIDATE was expected but M20 returned WAIT_STRUCTURAL_TARGET_LEVEL, with downstream M21 cases consequently returning WAIT_TARGET_EXIT_PLAN. This happened on unmodified Git source, so it is a pre-existing acceptance/fixture discrepancy, NOT evidence of a new SWING patch regression and NOT justification to change M20/target risk out of scope. Separate focused prior tests for parent/M19 passed. Full canonical promotion acceptance cannot be claimed while this baseline is unresolved.

**Action/disposition:** No code edit, no runtime cutover/restart, no READY/PAPER/BE/LIVE/Telegram policy change. The next bounded repair, if feasible under freeze, must route existing exact-selected SWING 1W closed-bar evidence through an existing upstream QIN/native HTF ownership path **before** compatibility decisions, without a full-universe extra 1W fetch, extra feeder, new flag, or greater than existing market request budget; then align existing parent thesis/invalidation and M18/S6 lane timing to 1W/1D/4H, keeping all anti-chase/resistance/room/risk controls. Require negative identity, future/stale closed-candle, owner-conflict and cross-lane regression fixtures, then M20/M21 acceptance, before any staged source release. If that cohesive existing-owner data contract cannot be provided within one controlled session, do not flip canonical gate. P1 remains PARTIAL and P2/EXIT are not started.


---

## 2026-10-29 — ISSUE-SWING Session 6: relocate exact conditional weekly evidence into existing QIN (M18 -> QIN -> M19)

**Scoped status: QIN+M19 SOURCE REPAIR DEPLOYED / RUNTIME SIDEcars PASS / WAIT_NATURAL_EXACT_SWING_REUSE / CANONICAL OWNER 1W-1D-4H STILL PARTIAL.**

**Root cause and bounded repair.** Before this patch, optional weekly 1W evidence existed only as a separate post-M19 observer. The already-existing QIN canonical structure owner still produces closed 1h,4h,1d packets and chooses one exact lane from the Strategy Matrix. Changing the SWING tuple to require 1w would fail every selected SWING with MISSING_1W before that evidence could exist. Repair PR [#1768](https://github.com/Shingiwoo/bottrade-spot/pull/1768), merged commit c9ab99a39bd3a8644c1c56f7e4ab899e348f5351, edits only existing QIN producer, QIN runner, M19 runner and weekly observer tests. No new module, service, timer, collector, market feeder, database, policy flag, or READY authority.

On the already-existing SPOT_V4_SWING_1W_SHADOW_ENABLED opt-in, exact selected QIN SWING/LONG after verified causal generation/lane identity requests at most ONE native closed-weekly 1w candle packet per Unified BS cycle. It records the packet under the existing QIN latest.json as conditional_swing_1w, with OID/GID/MCID/EPID/symbol/sequence/source_asof and shadow-only decision_authority=NONE. Source must be a single exact owner; FAST, MEDIUM, conflicts and duplicate/rebound identities cannot initiate a conditional fetch. The QIN->M19 runtime path passes the existing QIN state; M19 reuses a matching closed 1w packet without ANY second weekly broker request, or explicitly WAITs when source/identity/cutoff is stale, missing, future or inconsistent. M19 continues to calculate qualification first, independently of the observer. The previous M19 event-journal persistence remains intact. No future closed-bar, fallback re-fetch, READY/PAPER/Telegram/BE/LIVE mutation or structural-risk-cap relaxation is introduced. The old offline direct-call M19 interface retains the prior optional weekly fetch for test/backward-compatibility when no QIN state argument is provided; the production runner always supplies a QIN state (or empty mapping) to prevent duplicate calls.

**Exact scope limitation:** QIN currently performs the conditional weekly request AFTER the old 1d/4h lane compatibility gate has selected a reviewable SWING. Thus this source repair makes weekly evidence available BEFORE M19, but **does not yet place 1w before the initial QIN compatibility decision** and does NOT replace the old canonical SWING 1d/4h, parent, or 1h/15m entry timing roles. No canonical 1W bias / 1D confirmation / 4H trigger promotion. Existing M19 veto for GTC SWING (thesis structural risk ~13.88% against a 5% cap and weekly resistance) must remain.

**Tests and immutable release:** 113/113 focused tests PASS on clean source worktree (existing QIN, M19, weekly observer, lane native compatibility, Phase6 provenance); release-copy QIN/M19/weekly targeted 98/98 PASS. Merged Git blob bytes were checked SHA256-identical to the three overlaid source files. Production old release 76f2a71aa32b6b7f5e16e645285a7bc617284839 preserved. New root-owned surgical immutable release pinned to exact merged SHA: /opt/bottrade-spot/releases/c9ab99a39bd3a8644c1c56f7e4ab899e348f5351. Verified entrypoint --help under spotv4bs/exact S8 source-root environment. Only existing spot-v4-unified-bs-v1.timer paused and original one-shot drained before atomic seven-reference source-pin switch; existing timer reactivated. No PAPER timer restart.

**Rollback source + state backup:** /mnt/spot/backup/issue-swing-upstream-qin-c9ab99-20261029T162829Z/. For rollback, stop ONLY the BS timer, drain service one-shot, restore original-bs-pin.conf to /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzzzzzzzzzzzzzzz-m11-stage-coverage-71b1c5f4.conf, daemon-reload and reactivate timer; verify old 76f2a71a... effective ExecStart. Snapshot QIN/M19 JSONL and latest retained for audit, NEVER overwrite newer journals with stale copies.

**First automatic new-release QIN/M19 evidence (2026-10-29 UTC):** QIN receipt 16:36:23.676626Z PASS/returncode 0 from new c9ab99 release; exact QIN latest evaluated 16:35:58.660659Z, conditional_swing_1w WAIT_NO_EXACT_SWING, fetch_count=0, cap=1, contexts=0. M19 receipt 16:36:59.114970Z PASS/returncode 0 from the same release; M19 latest evaluated 16:36:56.933469Z, swing_1w WAIT_NO_EXACT_SWING / fetch_count=0 / reused_from_qin_count=0 / contexts=0; ready_mutation, paper_mutation, be_mutation, live_order_change all false. At the initial QIN check, Unified BS and Signal Dev PAPER timers were both active and downstream phases were still running. The exact new-release one-shot then **completed successfully at 2026-10-29 16:37:12 UTC** (systemd journal `Deactivated successfully` and `Finished`); the same timer subsequently began its next cycle, and both BS and PAPER timers remained active. This verifies the full natural production cycle and *no-candidate/budget guard wiring*, NOT positive natural weekly reuse or SWING canonical promotion.

**Next acceptance:** Wait for naturally selected exact SWING QIN 1w packet and exact same OID/GID/MCID M19 receipt with QIN fetch_count=1, M19 fetch_count=0, reused_from_qin_count=1 and unchanged M19 structural-risk veto. Only after that, separately review how to move the weekly packet before the QIN compatibility gate and align existing parent/invalidation/timing to owner's 1W -> 1D -> 4H without altering FAST/MEDIUM or admission/target/READY gates. Pre-existing unmodified M20/M21 acceptance fixture discrepancies remain a separate dependency, not permission to weaken exit gates. No P2 FAST work began.


---

## 2026-10-29 — ISSUE-SWING Session 7: QIN exact 1W / 1D / 4H reference shadow contract

**Scoped status: RESEARCH READ-MODEL PATCH MERGED + IMMUTABLE RELEASE CUTOVER / NO CANONICAL SWING PROMOTION / NATURAL POSITIVE STILL PENDING.** Owner-required trading-style analysis roles remain **1W bias → 1D confirmation → 4H entry/trigger**; no claim that the existing canonical SWING lane has been migrated.

**Source and design.** PR [#1770](https://github.com/Shingiwoo/bottrade-spot/pull/1770), merged SHA `53cc0a33aa5aaa225c7cf01ba2945f20031a0207`, changes only existing `screener_v33/spot_v4/final_qualification_evidence_v1.py`, existing `scripts/spot_v4_final_qualification_v1.py`, and existing weekly observer tests. The QIN exact selected, opted-in SWING/LONG conditional weekly packet from PR #1768 (max 1 weekly fetch per cycle) now also receives `reference_timeframe_alignment_v1`: strict same-symbol and same-`market_data_as_of` 1W/1D/4H read-only structure, verified closed-candle cutoffs, 1W bullish supportive bias, 1D supportive confirmation and a **conservative, research-only** 4H trigger condition requiring a fresh bullish CHOCH→BOS (CHOCH by itself remains `WAIT_4H_TRIGGER`). A completed triple check reports `OBSERVED_STRUCTURE_ONLY`, not READY. All `WAIT` codes are diagnostic observations, not new strategy decisions.

The exact QIN weekly row carries the observation into the existing M19 conditional SWING packet, with no duplicate Binance fetch and with the same exact opportunity/generation/market-context/entry-policy binding; M19's **existing** event journal also records this non-authoritative diagnostic for natural exact weekly events. Explicit `decision_authority=NONE`, `canonical_entry_authority=false`, `risk_gates_checked=false`, `trade_ready=false`, and all READY/PAPER/Telegram/BE/LIVE mutation flags false. Existing canonical QIN SWING 1D/4H lane owner gate, parent/invalidation 1D/4H, 1H/15M entry timing and M19/M20/M21 structural-risk/room/anti-chase/target/exit/READY gates are **unchanged**. Therefore this source change is a prerequisite observer alignment, **NOT** a completed canonical admission migration.

**Verification:** 170/170 existing + added targeted worktree regression tests passed for weekly, QIN/M19, lane compatibility, parent thesis, entry timing and Phase6 provenance; independent immutable release-copy run 164/164 passed. Positive native structural fixture, bearish 1D, wrong HTF symbol, future 1W/4H candle cutoff, 4H CHOCH only, exact QIN→M19 event-journal retention and no-extra-fetch safety tested. Current M20/M21 full acceptance regression still has pre-existing fixture blockers previously recorded in Session 5; no unsafe M20 policy change was made. Official Binance Spot REST kline end-time/closed-candle semantics and HTTP 429/418 backoff rules reviewed; no new endpoint or 1W requests introduced.

**Production source:** Original immutable release `c9ab99a39bd3a8644c1c56f7e4ab899e348f5351` retained. New exact merged-SHA immutable release `/opt/bottrade-spot/releases/53cc0a33aa5aaa225c7cf01ba2945f20031a0207` assembled by copying the already deployed baseline and overlaying only the two reviewed source files, not by claiming whole-tree Git identity. New source blobs SHA-matched to Git and passed real service-user S8 entrypoint preflight. Existing BS timer paused, prior service drained, QIN/M19 state and original controlling systemd pin backed up, final seven-reference pin changed, same timer restored. No PAPER timer/service or READY ledger touched. Rollback: `/mnt/spot/backup/issue-swing-reference-53cc0a-20261029T165314Z/original-bs-pin.conf`, restore ONLY after pausing original BS timer and draining one-shot, then `systemctl daemon-reload` and restart timer; never overwrite newer event journals with old snapshots. The active production source-path pin was verified to be `53cc0a33...` with BS/PAPER timers active.

**Runtime acceptance boundary:** Successful cutover and source entrypoint/tests do not by themselves prove a new natural QIN 1W/1D/4H alignment record. Initial checked QIN/M19 receipts were earlier `SKIP_UPSTREAM_NOT_PASS` from old `c9ab99...` cycle and therefore must NOT be misrepresented as new-release success. Verify a subsequent QIN/M19 PASS receipt from `53cc0a33...`; for positive observer validation require exact natural QIN SWING OID/GID/MCID weekly fetch_count=1, M19 reuses same packet with fetch_count=0/reused_from_qin_count=1, 1D/4H cutoff and causal checks and journal persistence. Until this is met, P1 SWING overall is PARTIAL; no READY, PAPER, BE or LIVE promotion, and P2 is not started.


### 2026-10-29 Session 7 runtime addendum — verified no-candidate PASS

The first complete natural new-release Unified BS one-shot started near 2026-10-29 16:55 UTC and finished **2026-10-29 17:03:08 UTC** (systemd journal: Deactivated successfully then Finished, ExecMainStatus=0). This supersedes only the earlier status of runtime verification pending; it is NOT a positive natural 1W reference-evidence receipt.

On exact merged source release **53cc0a33aa5aaa225c7cf01ba2945f20031a0207**:

- QIN stage receipt 2026-10-29T17:02:37.950053Z: PASS, returncode=0. QIN evaluated 2026-10-29T17:02:25.087612Z, conditional_swing_1w.status=WAIT_NO_EXACT_SWING, fetch_count=0, contexts=0.
- M19 stage receipt 2026-10-29T17:02:55.735669Z: PASS, returncode=0. M19 evaluated 2026-10-29T17:02:53.337421Z; swing_1w.status=WAIT_NO_EXACT_SWING, fetch_count=0, reused_from_qin_count=0, contexts=0. ready_mutation=false, paper_mutation=false, be_mutation=false, live_order_change=false.
- Existing BS and Signal Dev PAPER timers remained ACTIVE; no new service or canonical owner. Source pin remains 53cc0a33...; the old c9ab99... release and rollback snapshot remain retained.

**Acceptance established:** new code executes a natural full pipeline and fails closed without SWING candidate; no extra 1W Binance request or READY/order mutation. **Still not established:** natural exact SWING 1W QIN fetch and valid 1D/4H shadow read model, matching M19 journal, or complete canonical SWING admission migration. P1 stays PARTIAL; do not promote READY/PAPER/BE/LIVE or weaken M20/exit safeguards based on this no-candidate PASS.


---

## 2026-10-30 — MASTER PLAN V3 P1.1/P1.2 closure by deployed natural proof + historical causal replay

**Scope:** MASTER PLAN — ENTRY QUALITY & 3-LANE COMPLETION V3 only. No new rule, owner, module, observer, service, timer, flag, READY authority or trading mutation.

### P1.1 — CLOSED

P1.1 does **not** need another post-release natural sample. The required natural exact-current proof already exists from production after the 1W observer deployment: GTCUSDT on 2026-10-29 11:48:57.818971Z, exact OID `UO-a66aec506533619a79b4`, GID `UG-ef7c3e4da48609499aad`, MCID `MC-2e7261e1fbab648269bd`, EP `EP-b100f16a58ccc510b797`, lane SWING, `EXACT_1W_OBSERVATION`, closed 1W cutoff `2026-10-25T23:59:59.999Z`, causal boundary true, decision/execution authority NONE and all READY/PAPER/BE/LIVE mutation flags false. This satisfies the Master Plan P1.1 natural-evidence acceptance. Do not add a requirement that the same evidence must recur on every later release.

### P1.2 — historical replay method

Owner explicitly permits historical replay after the observer path has been deployed. Replay is read-only: historical Binance Spot candles were requested through the existing public market-data interface, unfinished bars were removed with `close_time <= exact QIN/as-of`, and the existing deployed production structure implementation from release `53cc0a33aa5aaa225c7cf01ba2945f20031a0207` (`native_htf_structure_v1._timeframe_snapshot`) was executed against the frozen data. No BS/PAPER state was written. Existing `lane_native_compatibility_v1._structure_state` semantics were used only to summarize SUPPORTIVE/OPPOSING/CONFLICT; no new compatibility threshold was invented.

Required Master Plan controls were all replayed: PEPE, HAEDAL, OSMO, BMT, INIT, ERA plus natural SWING GTC.

| Fixture / exact anchor | Existing old-lane result near anchor | 1W | 1D | 4H structure event | 4H structural risk from frozen entry | Existing BTC/RS context |
|---|---|---|---|---|---:|---|
| OSMO 2026-10-24 08:42:40Z, exact old SWING generation | SWING QUALIFIED at 08:43:57Z; anti-chase clear | OPPOSING; bearish CHOCH; weekly active resistance | SUPPORTIVE | bullish BOS; fresh CHOCH→BOS true | 4.9070% | BTC NEUTRAL; USDT.D flat/unknown; RS OUTPERFORMING |
| BMT 2026-10-25 15:56:11Z | FAST; later QUALIFIED; anti-chase clear | SUPPORTIVE | CONFLICT | bullish BOS; fresh CHOCH→BOS true | 2.5453% | BTC NEUTRAL; USDT.D FALLING; RS OUTPERFORMING |
| ERA 2026-10-25 15:50:55Z | FAST WAIT_BREAKOUT_ACCEPTANCE, then QUALIFIED; anti-chase clear | OPPOSING | OPPOSING | bullish CHOCH; fresh flag false | 17.4673% | BTC NEUTRAL; USDT.D FALLING; RS OUTPERFORMING |
| PEPE 2026-10-28 22:06:15Z | FAST identity existed; entry/anti-chase lifecycle later WAIT | SUPPORTIVE; weekly active resistance | SUPPORTIVE | bullish CHOCH; fresh flag false | 7.1402% | BTC NEUTRAL; USDT.D FALLING; RS OUTPERFORMING |
| HAEDAL 2026-10-28 14:23:07Z | FAST identity; M19 WAIT_ANTI_CHASE / entry drift | OPPOSING; weekly active resistance | SUPPORTIVE | bullish BOS; fresh CHOCH→BOS true | 16.9464% | BTC NEUTRAL; USDT.D RISING; RS UNDERPERFORMING |
| INIT 2026-10-29 11:40:43Z | FAST had natural QUALIFIED states; anti-chase clear before later lifecycle change | CONFLICT; weekly active resistance | SUPPORTIVE | bullish BOS; fresh CHOCH→BOS true | 30.4042% | BTC NEUTRAL; USDT.D RISING; RS OUTPERFORMING |
| GTC 2026-10-29 11:48:17Z exact natural SWING | SWING WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP | SUPPORTIVE; bullish BOS; weekly active resistance | SUPPORTIVE; bullish BOS | bullish CHOCH; fresh flag false | **13.8826%** | BTC NEUTRAL; USDT.D RISING; RS OUTPERFORMING |

Additional causal observations from the same replay:
- every 1W/1D/4H snapshot was PASS and its closed-bar cutoff was <= exact replay as-of;
- OSMO demonstrates that the **old production SWING contract could qualify while 1W was opposing**, because old SWING semantics were D1/4H thesis plus 1H/15M/5M execution;
- PEPE and GTC are the key target-contract controls: both have 1W and 1D SUPPORTIVE under existing structure semantics, while their last 4H structural event is CHOCH rather than a completed fresh CHOCH→BOS sequence;
- the Master Plan only says **4H = trigger**. It does not define “BOS-only”, “CHOCH-only”, or a new threshold. Therefore P1.2 must not invent that rule;
- GTC remains the decisive risk negative-control: even with supportive 1W/1D and bullish 4H CHOCH, exact 4H structural risk from the frozen entry is 13.8826% and existing M19 correctly vetoed it. Weekly active resistance also remained present;
- OSMO/HAEDAL/INIT and other controls show why timeframe alignment cannot replace BTC/RS/resistance/anti-chase/structural-risk gates.

### P1.2 decision

**P1.2 VALIDATION COMPLETE / NO CODE CHANGE.**

The historical replay is sufficient to compare the owner target `1W bias → 1D confirmation → 4H trigger` against the old production contract. It proves a real semantic mismatch (old OSMO SWING could qualify with opposing 1W), while also proving that target timeframe alignment alone cannot authorize a trade (GTC risk veto and PEPE/HAEDAL anti-chase/entry blockers remain required).

P1.2 deliberately does **not** define a new 4H trigger rule. That belongs to P1.3 contract reconciliation across the existing owners named by the Master Plan: native HTF structure, Lane compatibility, Parent Thesis, Invalidation selection, Lane Entry Timing, Qualification and Target/Exit dependency.

**Next locked step: P1.3 Contract Reconciliation. P2 is not started.**


---

## 2026-10-30 — MASTER PLAN V3 P1.3 canonical SWING role reconciliation — DEPLOY VERIFIED

**Status: P1.3 COMPLETE / P1 DECISION GATE PASS_DEPLOY_VERIFIED / NATURAL_EXACT_SWING_POST-DEPLOY PENDING (non-blocking).** This closes the P1 SWING timeframe-contract issue under the owner's explicit rule that deployed historical causal replay is sufficient; a new natural SWING market event is not required before proceeding to the next Master Plan issue.

### Final canonical role semantics

The old “all required timeframes must already be directionally SUPPORTIVE” interpretation is **not** the SWING contract. P1.3 reconciles the existing owners to three distinct roles:

- **1W = Bias / Regime.** It is not required to turn bullish before a LONG swing can progress. A persisted bearish LH/LL label is allowed when closed bars are no longer extending the confirmed LL. Fresh adverse downside continuation remains fail-closed.
- **1D = Confirmation.** Confirmation is based on closed-candle evidence and must occur in the intended trade direction.
- **4H = Entry Trigger.** Trigger must be a closed 4H event after the 1D confirmation cutoff. Sub-4H 15M/5M evidence remains observable but is not canonical entry authority for SWING.
- If the **1W is already aligned and structurally intact** (LONG: bullish HH/HL with its confirmed higher low not broken; SHORT mirrored), the bias role returns **TREND_REINFORCEMENT**. This is additional trend strength, not a shortcut around 1D confirmation, 4H trigger, risk or resistance gates.

The same role vocabulary and lane mapping are defined in the existing Lane compatibility owner for later Master Plan use: FAST 15M→5M→1M, MEDIUM 4H→1H→15M, SWING 1W→1D→4H. **Only SWING authority is changed in P1.3.** FAST and MEDIUM remain on their current canonical contracts until their own Master Plan phases.

### Existing-owner implementation only

Merged code PR #1775, merge SHA **05bd1565f3cbe8c60abf63186bb6c53ee545eb1d**. No new module/service/timer/feeder/database/owner/flag.

Changed existing owners:
1. `native_htf_structure_v1`: adds latest/previous closed-bar facts and current continuation facts, so a stale LL/HH label is not treated as proof of ongoing extension.
2. `lane_native_compatibility_v1`: adds generic Bias/Confirmation/Trigger role evaluators. SWING QIN owner now requires current 1D closed-candle confirmation instead of requiring both 1D+4H to be uniformly supportive; 4H is delegated to entry timing.
3. `final_qualification_evidence_v1`: reuses the existing exact-candidate weekly builder as the canonical SWING bias source, with **max one exact SWING 1W request/cycle**. No universe-wide 1W fetch; additional SWING candidates fail closed on request budget. Existing observer reuses the same packet with no second fetch.
4. `final_qualification_research_v1`: M19 requires the current SWING 1W bias regime, but preserves structural risk, invalidation, active resistance, momentum/flow, anti-chase, market context and liquidity gates. Legacy 15M/5M readiness is retained as non-blocking observation for SWING.
5. `lane_entry_timing_v1`: canonical SWING timing becomes 1W bias → 1D confirmation → 4H trigger. MEDIUM remains 4H/1H → 15M + optional 5M.
6. `dual_invalidation_v1` is intentionally unchanged: SWING thesis invalidation stays **4H then 1D**. 1W is regime context, never an economic stop; no stop widening.

Semantic contract versions per canonical CHANGE_CONTROL:
- Native HTF structure: 1.0.0 → **1.1.0** (backward-compatible evidence capability).
- Lane-native compatibility: 1.0.0 → **2.0.0** (authority behavior).
- QIN final qualification evidence: 1.6.0 → **2.0.0**.
- M19 final qualification: 1.12.0 → **2.0.0**.
- Lane entry timing: 1.1.0 → **2.0.0**.

### Causal historical acceptance

**BTCUSDT owner example, Binance Spot closed candles + merged code:**
- 1W cutoff 2026-08-16 23:59:59.999Z: structure remains LH/LL, bias BEARISH, but confirmed LL 57,800.19 is not broken by later closed weekly bars. New role result: `PASS / REVERSAL_OR_TRANSITION_REGIME_ALLOWED`, not a false all-TF bearish veto.
- 1D close 2026-08-17: O 62,900 / H 64,610.01 / L 62,751.10 / C 64,532.10; close breaks the previous daily high and role result is **CONFIRMATION PASS**.
- 4H close 2026-08-18 15:59:59.999Z: O 64,351.18 / H 65,058.81 / L 64,027.85 / C 64,855.06; occurs after the 1D confirmation and closes above the preceding 4H high. Role result is **ENTRY_TRIGGER PASS**.
This proves the contract does not wait for 1W to turn bullish before a valid reversal swing can become eligible.

**GTCUSDT strengthening + risk negative control:**
- Natural historical GTC weekly HH/HL/BULLISH with the confirmed higher low intact evaluates **TREND_REINFORCEMENT**.
- Existing GTC-style M19 structural risk remains authoritative: 13.8826% against the 5% SWING cap returns `WAIT_BETTER_ENTRY / THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP`, even when legacy sub-4H execution readiness is forced WAIT in the regression. Stop widening remains FORBIDDEN.

### Regression and known separate baseline

Focused/connected source and runner regression: **225/225 PASS**. Includes BTC reversal contract, bearish-but-no-new-LL bias, fresh adverse LL negative control, 1W trend reinforcement, one-request budget, future/stale cutoff guards, no duplicate 1W fetch, LONG/SHORT role symmetry, MEDIUM unchanged, parent/invalidation continuity and GTC-style risk veto.

`test_spot_v4_medium_swing_canonical_admission_s4_v1.py` still has **six pre-existing M20 structural-target fixture failures** (`WAIT_STRUCTURAL_TARGET_LEVEL` versus older expected target candidate); the exact six failures were reproduced on a clean unmodified `origin/main` worktree before deployment. They are not a P1.3 regression and were not “fixed” by weakening M20/target/exit policy.

### Production release and acceptance

Immutable executable release: **/opt/bottrade-spot/releases/05bd1565f3cbe8c60abf63186bb6c53ee545eb1d**. It was assembled from the prior executable baseline with only the five reviewed runtime source files overlaid from the exact merge SHA; each changed blob was SHA256-matched to Git. Candidate release regression: **225/225 PASS** plus real `spotv4bs` S8 entrypoint preflight.

Cutover paused only `spot-v4-unified-bs-v1.timer`, allowed every already-started old-release one-shot to finish success/0, then atomically replaced the seven-reference exact release pin and reactivated the same timer. PAPER was not restarted or repinned.

Rollback/audit backup:
`/mnt/spot/backup/master-v3-p13-swing-role-05bd1565f3cbe8c60abf63186bb6c53ee545eb1d-20261029T234014Z/`.
Rollback must pause BS timer, drain its one-shot, restore `original-bs-pin.conf`, run daemon-reload, and reactivate the timer. **Do not restore stale JSONL/latest snapshots over newer journals.**

First natural new-release cycle:
- Unified BS start 2026-10-29 23:50:02Z; full one-shot completed **2026-10-29 23:52:57Z**, systemd `Result=success / ExecMainStatus=0`.
- QIN receipt 23:52:42.125470Z: PASS/0 from exact release 05bd1565…, latest schema **2.0.0**. Two entryable candidates; no exact SWING, therefore 1W fetch_count=0.
- M19 receipt 23:52:48.349854Z: PASS/0 from the same release, schema **2.0.0**, no qualified candidate, mutation flags READY/PAPER/BE/LIVE false.
- Lane timing receipt 23:52:49.498184Z: PASS/0, schema **2.0.0**. Runtime authority contract advertises SWING `1W_REGIME_NOT_ALL_TF_DIRECTIONAL_GATE → 1D_CLOSED_CANDLE → 4H_FRESH_TRIGGER_AFTER_1D`; MEDIUM remains 4H/1H → 15M/5M. No timing context because no exact SWING this cycle.
- Unified BS timer ACTIVE; Signal Dev PAPER timer ACTIVE.

**P1 disposition:** P1.1 natural 1W proof CLOSED, P1.2 target-contract replay CLOSED, P1.3 canonical reconciliation DEPLOY VERIFIED. The post-deploy absence of a new exact SWING is `NATURAL_PENDING` observational evidence only and does not reopen P1. Under Master Plan V3 the next issue is P2; no P2 implementation is included in this change.

---

## 2026-10-30 — MASTER PLAN V3 P2 FAST canonical 1M timing — BLOCKED / EVIDENCE INSUFFICIENT

**Status: P2 CAUSAL REPLAY COMPLETE / NO CODE CHANGE / FAST 1M REMAINS OBSERVER.**

P2 was evaluated only after the P1 SWING Decision Gate reached PASS_DEPLOY_VERIFIED. Scope is the existing in-place M19 FAST closed-1M observer SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1; no service, timer, feeder, state store, database, owner, READY authority or execution path was added.

### Contract tested

Owner target for FAST remains:

    15M Bias / Regime
      -> 5M Confirmation
      -> 1M Trigger / Precision

The test explicitly rejects the shortcut "1M rises -> BUY". The role semantics follow the owner-approved P1 rule that the bias timeframe need not already be bullish: a transition regime can remain eligible if adverse continuation has stopped. The 5M confirmation remains mandatory and 1M cannot repair an invalid 5M, bypass active resistance, bypass M19 risk/anti-chase, or mint READY.

The currently deployed observer itself remains more conservative and post-M19: exact OID/GID/MCID/EP binding, FAST LONG only, M18 still entryable, M19 only near qualification, <=1.25% observer near-entry deviation, maximum two FAST 1M requests per cycle, closed bars only and no mutation.

### Official exchange contract

Binance Spot REST market documentation was rechecked on 2026-10-30. /api/v3/klines still supports case-sensitive 1m, 5m, and 15m; request weight remains 2; response field [6] remains explicit close time. Historical replay used the existing VPS public-market broker/client and discarded bars beyond each exact historical as-of boundary for decision inputs.

### Exact causal cohort

The replay uses the exact production release 05bd1565f3cbe8c60abf63186bb6c53ee545eb1d, exact historical M19 OID/GID rows, existing M18 frozen entry origins, and Binance Spot closed bars. Existing M19 execution_readiness_gate is the authority for whether the 15M/5M parent was already valid at that exact boundary. The exact observer primitive was then replayed only inside the immediately following child 1M window of that confirmed 5M parent: causal 1M structure available and closed 1M close above the prior-five closed-1M high. Once the next 5M candle closes, 5M must be re-evaluated; a stale 5M parent is not extended to manufacture a later 1M trigger.

| Case | M19 at anchor | Existing 15M/5M | Drift vs frozen origin | Exact 1M trigger in same 5M child window | Trigger price vs anchor | 60m outcome label from trigger |
|---|---|---|---:|---|---:|---:|
| DODO-22-A | QUALIFIED | HH/HL + HH/HL | +1.9231% | 07:41:59Z | **+0.5983% worse** | MFE 0.0000% / MAE -3.4309% |
| DODO-27 | QUALIFIED | HH/HL + HH/HL | **+4.8760%** | 01:14:59Z | **+0.4409% worse** | MFE +0.7582% / MAE -1.5563% |
| BMT-25 | QUALIFIED | HH/HL + HH/HL | -0.2674% | none | n/a | n/a |
| NIL-25 | QUALIFIED | HH/HL + HH/HL | +2.4556% | none | n/a | n/a |
| HUMA exact G1 | QUALIFIED | HH/HL + HH/HL | +0.8130% | none | n/a | n/a |
| SYN exact G | QUALIFIED | HH/HL + HH/HL | +1.9177% | 03:21:59Z | **+0.3650% worse** | MFE +0.3323% / MAE -2.3826% |
| LSK exact G | QUALIFIED | 15M LH/HL transition + 5M HH/HL | **+6.3750%** | none | n/a | n/a |
| TREE | WAIT_EXECUTION | 15M LH/HL + **5M HH/LL invalid** | +1.4742% | not eligible | n/a | n/a |
| OSMO-26 | **WAIT_ACTIVE_RESISTANCE** | canonical parent not admitted | +1.8145% | not eligible; raw 1M breakout=true at anchor in diagnostic | n/a | outcome-only +10.89% later does not legalize entry |
| ANIME-26 | **WAIT_ACTIVE_RESISTANCE** | canonical parent not admitted | +1.3699% | not eligible | n/a | n/a |
| HAEDAL | WAIT_EXECUTION | 15M HH/HL + **5M HH/LL invalid** | **+5.1852%** | not eligible | n/a | n/a |

Outcome numbers are labels after the cutoff only. They never participate in trigger selection. Exact historical order/fill sequence and a uniform exact stop-first label are not available for every row and therefore are not invented.

### Decision evidence

Among the seven rows whose existing 15M/5M gate was valid at the anchor (DODO-22-A, DODO-27, BMT-25, NIL-25, HUMA, SYN, LSK):

- only 3/7 produced the exact current 1M observer trigger inside the same confirmed-5M child window;
- all 3/3 triggered at a higher LONG price than the M19 anchor, by +0.5983%, +0.4409%, and +0.3650%;
- BMT, NIL and HUMA would become false-negative waits if that exact 1M primitive were made mandatory at the sampled parent window;
- DODO-27 and LSK were already far beyond the frozen origin (+4.8760% and +6.3750%), so 1M cannot be used to rescue chase geometry;
- OSMO provides the decisive authority-separation control: a raw 1M breakout existed while M19 was WAIT_INSIDE_ACTIVE_RESISTANCE; therefore micro breakout is not independently trustworthy and must remain subordinate to resistance/5M/M19;
- TREE and HAEDAL retain invalid 5M structures and cannot be legalized by any later 1M movement.

The previous S7 conclusion is therefore strengthened rather than overturned: **the currently defined closed-1M breakout primitive does not demonstrate improved FAST entry precision**. In the positive rows where it fired, it was later/more expensive; in several already-valid controls it did not fire in the valid child window; in an invalid/resistance control raw 1M breakout could occur anyway.

Current natural production check at 2026-10-30T00:08:03Z had no exact FAST M19 lane row and the observer had no new natural candidate. This is recorded as ordinary natural availability, not a reason to invent a signal.

### Regression and disposition

Focused current-source observer/forensic/M19 regression: **76 passed**.

No source changed, so there is no executable release or runtime cutover for P2. Production remains exact BS release 05bd1565f3cbe8c60abf63186bb6c53ee545eb1d; existing BS and PAPER timers are not changed.

**P2 final status: BLOCKED / EVIDENCE INSUFFICIENT FOR CANONICAL 1M PROMOTION.**

Retain FAST 1M observer ON with decision authority NONE and execution effect NONE; retain 15M bias and 5M confirmation authority; retain existing risk, room, resistance, anti-chase, M19, M20/M21 and READY boundaries.

Do not promote CLOSED_1M_BREAKOUT_OBSERVED, FAST_1M_HOLD4_W15, or any universal 1M EMA/price rule from this evidence. A future P2 reopen requires new causal evidence showing that a 1M rule improves entry location/false-entry behavior on already-valid 15M+5M parents without winner regression, chase expansion or gate bypass.


---

## 2026-10-30 — MASTER PLAN V3 P3 Lane Independence, Session 1 — PRE-ARBITRATION NATIVE VERDICTS DEPLOYED / P3 PARTIAL

**Status: P3.1 SUPPRESSION AUDIT COMPLETE / EXISTING-QIN OBSERVABILITY REPAIRED / P3 FULL LANE VERDICT STILL PARTIAL.**

P3 remains constrained by the frozen single-owner architecture. This session does **not** create three BS instances, three lifecycle owners, a second M21, a second READY writer, another service/timer, or a parallel signal engine.

### Exact suppression audit

The inspected existing QIN event ledger contains the following multi-lane Strategy Matrix collision population:

| Collision set | QIN events | distinct exact OID+GID pairs | natural global owner result |
|---|---:|---:|---|
| FAST + MEDIUM | 388 | 100 | FAST 383 / NONE 5 |
| FAST + MEDIUM + SWING | 136 | 68 | FAST 96 / NONE 40 |
| MEDIUM + SWING | 122 | 86 | MEDIUM 10 / NONE 112 |
| FAST + SWING only | 0 | 0 | none observed |

Source audit proved the suppression order structurally: QIN computed all closed-candle Matrix matches, then called the frozen global _reviewable_owner(), and only after that evaluated evaluate_lane_native_compatibility() for the single selected owner. Therefore a non-winning lane hypothesis could exist in the same exact causal Matrix packet but receive no native-lane verdict.

This is an observability defect, not evidence that the static owner policy itself is economically wrong.

### Natural current proof before cutover

A current exact QIN row for TRXUSDT, Opportunity UO-5d3a8860a4ccdd85805a, Generation UG-f9f101dc7848f689d67d, was selected globally as FAST / FAST_MOMENTUM.

Using that same persisted current native-HTF packet in memory, without a later market fetch:

- FAST local Matrix hypothesis remained valid; FAST has no separate native HTF blocker at this stage.
- MEDIUM local owner resolved MEDIUM_MOMENTUM; 4H and 1H native compatibility both passed.
- SWING local owner resolved SWING_MOMENTUM; exact 1D closed-candle confirmation passed.
- SWING 1W bias and 4H entry trigger were **not** synthesized for the unselected lane.

This proves a real P3 premise: a valid MEDIUM native hypothesis and a valid SWING 1D confirmation can coexist in the exact same current Generation while global arbitration selects FAST.

It does **not** prove that MEDIUM or SWING would have passed resistance, invalidation, risk, target/exit, or READY.

### Existing-owner repair

Code PR #1778 adds SPOT_V4_PRE_ARBITRATION_LANE_NATIVE_DIAGNOSTICS_V1 **inside the existing QIN owner**.

For every reviewable lane represented in matched_cells_after_ingress, QIN now computes before global arbitration:

- lane-local matched cells;
- lane-local primary Strategy Matrix cell using the already frozen owner rule on that lane only;
- lane-local strategy-family conflict state;
- the existing lane-native compatibility verdict;
- explicit no-authority/no-mutation metadata.

The resulting packet is nested under lane_conversion_diagnostics.pre_arbitration_lane_native_diagnostics.

Canonical arbitration still executes afterward using the unchanged global _reviewable_owner() over the unchanged matched-cell set.

All diagnostic rows declare decision_authority=NONE, execution_effect=NONE, canonical_owner_mutation=false, ready_mutation=false, paper_mutation=false, telegram_mutation=false, be_mutation=false, live_order_change=false, and single_canonical_owner_preserved=true.

### Explicit scope limit

This diagnostic is **not full trade qualification**.

FAST:
- Matrix hypothesis is retained;
- existing QIN native gate remains PASS_NOT_REQUIRED_FAST;
- 15M/5M/1M timing authority is not duplicated here.

MEDIUM:
- existing 4H/1H native compatibility is evaluated independently;
- downstream 15M entry timing, structural invalidation, resistance, risk, target/exit and READY remain under the existing selected-owner chain.

SWING:
- existing 1D native confirmation is evaluated independently;
- weekly_bias_evaluated_here=false;
- entry_trigger_4h_evaluated_here=false;
- complete_swing_contract=false;
- exact 1W bias remains the bounded selected-SWING QIN path from P1;
- 4H trigger remains the existing canonical SWING entry-timing owner.

No unselected SWING weekly request was added. This avoids multiplying Binance requests or inventing a new weekly source path merely to satisfy P3.

### Regression

Focused current-source regression: **200 passed**.

Coverage includes FAST-strength ingress rules, QIN evidence builder and runner, lane native compatibility, lane entry timing, parent thesis lifecycle, final qualification, Phase-6 provenance, and SWING conditional weekly path.

New controls prove:
- FAST + MEDIUM + SWING can all retain lane-local native diagnostics while global owner remains FAST;
- a global incompatible-family wait does not erase lane-local hypotheses;
- FAST_STRENGTH_ONLY still suppresses non-FAST cells before diagnostics;
- event payload can carry the diagnostic with all authority/mutation flags disabled.

### Merge and immutable production release

Code commit: ead2ab99cf700b6a6844640ab9b6598db3d378af

Code PR: #1778

Merged Git SHA / production release: 9024044a6b0bba7f1ab0f45f88d38db05f2230eb

The immutable release was assembled from previous production 05bd1565f3cbe8c60abf63186bb6c53ee545eb1d with only the changed QIN source overlaid. SHA256 of worktree, merged Git file and release file all matched:

781e90dbd7d5e449190c5e6b20d7a97461a596151a0060e4c77ce48b212f8ade

Candidate release regression: **200 passed**.

Rollback backup:
/mnt/spot/backup/p3-lane-independence-9024044a6b0bba7f1ab0f45f88d38db05f2230eb-20261030T021525Z

Rollback must restore the old BS pin only after stopping the BS timer and draining the one-shot. Do **not** restore stale QIN journals over newer production journals.

### Natural production verification

After exact-SHA cutover:

- BS executable pin: 9024044a6b0bba7f1ab0f45f88d38db05f2230eb;
- first natural one-shot finished Result=success, ExecMainStatus=0;
- BS timer active;
- Signal Dev PAPER timer active and was not restarted/touched for the cutover.

Natural QIN at 2026-10-30T02:17:34.723421Z:

- 8 entryable candidates;
- 1 IDENTITY_EVIDENCE_VERIFIED;
- 7 WAIT_STRATEGY_PROFILE;
- the seven newly evaluated WAIT rows carried pre_arbitration_lane_native_diagnostics;
- all diagnostic authority/mutation flags remained disabled.

The one verified GNSUSDT row was already frozen before this release and therefore retained its prior frozen lane_conversion_diagnostics without the new additive field. This is intentional: the repair does not rewrite an already verified historical Generation merely to backfill new telemetry.

No natural post-cutover multi-lane row was present in that first cycle, so the TRX multi-lane proof remains the immediately preceding exact current in-memory replay rather than a post-cutover persisted natural multi-lane receipt.

### P3 decision after Session 1

**P3 remains PARTIAL.**

Completed:
- exact multi-lane suppression population audit;
- proof that valid non-winning lane-native hypotheses can be lost before native qualification;
- existing-owner feasibility for pre-arbitration native diagnostics;
- source repair, regression, Git merge, immutable deploy and VPS verification;
- one global canonical Lane owner remains intact.

Not completed:
- full independent downstream causal verdict for each lane;
- unselected SWING exact 1W bias + 4H trigger evaluation;
- lane-specific independent resistance/risk/target/exit verdicts for all three lanes;
- any policy decision to choose a different canonical owner after comparing complete lane verdicts.

Do not create a parallel M19/M21/READY path to close those gaps. The next P3 session must first determine whether complete per-lane downstream verdicts can be represented through the existing owners without duplicating lifecycle or request ownership. If that requires a new service, new Generation owner, second M21 or parallel READY engine, P3 must stop as NO-GO.

Binance Spot documentation was rechecked on the same session; no exchange API change relevant to this in-owner diagnostic was required. The change adds no new Binance endpoint or request.


---

## 2026-10-30 — MASTER PLAN V3 P3 Lane Independence, Session 2 — BOUNDED ACCEPTANCE CLOSED / FULL PARALLEL DOWNSTREAM NO-GO

**Final P3 status: CLOSED AT ALLOWED SCOPE. Evidence independence = PASS. Full three-lane downstream qualification = NO-GO UNDER HARD FREEZE.**

This session continues the same P3 issue from Session 1. No source change is made here because the remaining question is data-model feasibility, not a new implementation defect.

### Natural post-deploy proof

The deployed P3 diagnostic release `9024044a6b0bba7f1ab0f45f88d38db05f2230eb` produced a real persisted multi-lane QIN event after cutover:

- evaluated_at: `2026-10-30T02:27:55.779298Z`;
- symbol: `TRXUSDT`;
- Opportunity: `UO-d9848755d0aedc342e3a`;
- Generation: `UG-7be12873ab525ed960e8`;
- Market Context: `MC-20f63e1754548405e903`;
- global canonical owner: none / `WAIT_STRATEGY_PROFILE`;
- pre-arbitration matched lanes: MEDIUM + SWING;
- MEDIUM native 4H/1H compatibility: PASS;
- SWING 1D closed-candle confirmation: PASS;
- all diagnostic authority/mutation fields remained NONE/false.

This is a natural persisted receipt from the new release, not replay/backfill. It proves that MEDIUM and SWING evidence can coexist and remain visible before global arbitration.

Session 1 also captured the exact current `TRXUSDT` Generation `UO-5d3a8860a4ccdd85805a / UG-f9f101dc7848f689d67d`, where global owner was FAST while the same exact packet independently produced MEDIUM native PASS and SWING 1D confirmation PASS. Together with source tests, this satisfies the bounded P3 evidence-independence objective: a FAST match does not erase MEDIUM/SWING evidence, and MEDIUM evidence is not conditioned on FAST failing first.

### Existing-owner feasibility result

A direct read-only production-code probe was run against exact release `9024044a...` using two synthetic rows with the same Opportunity/Generation but different lanes. This was not written to production state.

Results:

- Parent Thesis prior index: `PARENT_THESIS_PRIOR_OPPORTUNITY_DUPLICATE`.
- Lane Entry Timing parent index: `LANE_TIMING_PARENT_OPPORTUNITY_DUPLICATE`.
- M19 evidence index key is only `(opportunity_id, generation_id)`; two lanes with the same identity collapse to one value, with the later row replacing the earlier one.
- M20 source enforces one qualification row per Opportunity and raises `PHASE7_OPPORTUNITY_ID_DUPLICATE`.
- M21 exact index rejects two rows for the same `(opportunity_id, generation_id)` with identity duplicate.
- M21 READY registry remains one immutable canonical plan per exact Opportunity/Generation identity.

Therefore full simultaneous downstream verdicts for FAST/MEDIUM/SWING cannot be represented by the current M19 → Parent Thesis → Lane Timing → M20 → M21 data model without changing canonical identity/lifecycle semantics.

Making full downstream lane verdicts coexist would require at least one of:

- changing persistent parent-thesis identity from Opportunity-only to Opportunity+Lane;
- changing qualification identity to include Lane;
- changing timing parent identity/index semantics;
- allowing multiple M20 rows per Opportunity;
- changing M21 exact plan identity or adding a parallel non-canonical qualification lifecycle.

Those are lifecycle/authority architecture changes, not an in-place diagnostic repair. Under Master Plan V3 hard-freeze rules, this is **NO-GO**.

### Regression

Focused downstream owner regression after the feasibility audit: **134 passed**.

Covered parent thesis lifecycle, lane entry timing, final qualification, final target/exit plan, and Phase-6 execution provenance.

No production source was changed in Session 2, therefore no new executable release/cutover is required. Production remains exact BS release `9024044a6b0bba7f1ab0f45f88d38db05f2230eb`, with BS and PAPER timers active and the last BS one-shot success/0.

### Final P3 disposition

The allowed P3 acceptance is closed as follows:

- **PASS:** FAST evidence no longer erases MEDIUM/SWING pre-arbitration native evidence.
- **PASS:** MEDIUM native evidence is evaluated independently of FAST winning/failing.
- **PASS:** SWING retained evidence remains exact causal to the existing native packet; no symbol-only or future join is introduced.
- **PASS:** one canonical global owner is preserved.
- **PASS:** M21 remains sole canonical READY authority.
- **NO-GO:** three simultaneous full downstream lane qualification lifecycles.

P3 does **not** authorize three READY plans, parallel M19 rows, multi-parent thesis state, extra SWING weekly fetch ownership, or a second M21.

This is the intended closure under the Master Plan's feasibility branch: preserve causal hypotheses in the existing owner where feasible; stop when further expansion requires new lifecycle/authority architecture.

**Next Master Plan issue: P4 — S8 Final Executable Entry Economics.**


---

## 2026-10-30 — MASTER PLAN V3 P4 Final Executable Entry Economics — REPAIR DONE / DEPLOY VERIFIED

**Status: P4 CLOSED / HARMFUL PAPER ADMISSION DEFECT REPAIRED.**

### Proven defect

Master Plan V3 requires PAPER admission to evaluate the immutable decision plan against the currently executable price:

`M18 frozen entry -> M19 qualification -> M20 TP1/SL -> M21 immutable READY -> M22 PAPER -> current executable price`.

The active M22 owner already recalculated current entry drift, remaining TP1 edge and effective R:R, but its hard minimums had been set to zero:

- `MIN_EXECUTION_TP1_EDGE_PCT=0.0`
- `MIN_EXECUTION_TP1_RR=0.0`

That allowed READY plans to be admitted while their current ask had economically consumed most of the original reward, as long as positive entry drift stayed below the independent 3% anti-chase ceiling.

Natural current example:

- TRXUSDT `BSP-965a70ae4ef38f266aeb6fdc`
- frozen entry 0.3512
- PAPER ask 0.3596
- entry drift +2.3917995%
- structural stop 0.3389874
- TP1 0.3640
- remaining TP1 edge 1.2235818%
- effective R:R 0.2134617R
- reward retention 33.5720%
- risk expansion 1.6484x
- historical PAPER decision: PASS / admitted

This is harmful admission evidence: anti-chase alone was not sufficient to prove final executable economics.

### Repair

Existing owner only:

- `screener_v33/spot_v4/canonical_signal_dev_paper_v1.py`
- `scripts/spot_v4_canonical_signal_dev_paper_v1.py`

Signal Dev PAPER schema: **1.7.0 -> 2.0.0**.

Execution admission now requires, at current executable price:

- remaining TP1 edge >= **4.0%**;
- effective TP1 R:R >= **2.0R**;
- positive entry drift remains < **3.0%**;
- price remains above structural invalidation;
- price remains below TP1.

The gate emits explicit Master Plan P4 checks:

- `ENTRY_DISTANCE_OK`
- `TP1_EDGE_OK`
- `EFFECTIVE_RR_OK`
- `ANTI_CHASE_OK`
- `CURRENT_RESISTANCE_OK`

It also records:

- `entry_distance_pct`
- `current_resistance_room_pct`
- `slippage_allowance_pct`
- planned/effective edge
- planned/effective risk
- planned/effective R:R
- reward retention
- risk expansion.

For LONG PAPER admission the existing Binance Spot ticker response is still used. Ask is explicitly preferred as the executable reference; `lastPrice` is fallback only when ask is unavailable/invalid. The source is persisted as either `BINANCE_SPOT_TICKER_ASK_PRICE` or `BINANCE_SPOT_TICKER_LAST_PRICE_FALLBACK`.

No extra Binance request, service, timer, state owner, execution engine or READY authority was added.

### Invariants preserved

The repair never:

- reanchors the M21 entry;
- widens the stop;
- moves TP1;
- rewrites M20 targets;
- mutates the immutable M21 plan;
- changes BE or LIVE.

P4 is an admission-time economic validity gate only.

### Fixture replay

Exact historical/current PAPER geometry replay with the patched owner:

| Fixture | Drift | Remaining TP1 edge | Effective R:R | Patched result |
|---|---:|---:|---:|---|
| DODO good | +2.2983% | 5.7772% | 2.1739R | PASS |
| DODO low-edge | -0.4111% | 0.9633% | 0.3683R | REJECT |
| NIL | +2.5261% | 1.3408% | 0.4075R | REJECT |
| BMT | +0.4011% | 0.6325% | 0.2262R | REJECT |
| SYN low-edge | +2.2904% | 0.8982% | 0.2318R | REJECT |
| DODO stale | +4.7499% | 0.7624% | 0.0902R | REJECT drift + economics |
| SYN stale | +3.0213% | 0.4537% | 0.0903R | REJECT drift + economics |
| LSK stale | +6.2500% | 1.7647% | 0.2362R | REJECT drift + economics |
| WLD current-structural control | +0.4362% | 1.2571% | 0.5612R | REJECT |
| TRX natural current | +2.3918% | 1.2236% | 0.2135R | REJECT |

DODO-good proves the repair is not a blanket rejection. WLD remains the required negative control. TRX proves the defect existed on a current natural READY/PAPER admission.

### Tests

Connected M19 -> M20 -> M21 -> PAPER regression: **190 passed**.

A broader run produced **206 passed plus 3 unrelated legacy SWING holdout runner import/path failures**. Those three import `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_lane_entry_timing_v1.py` and are outside P4; they were not changed or weakened.

### Git and deployment

Code PR: **#1781**

Merge SHA / exact PAPER executable release:

`2f65f75d4c01bafd979f0614ccb056edf5830b6b`

Changed runtime file SHA256 parity:

- canonical PAPER core: `98befe20f3af0cc2320763677f01dbc5077a3612cb57f1143c99866b1b69beb3`
- PAPER runner: `c71e2e899fb4a833993158d089419e090fe0718ab6673c614b1ed450df3d57e5`

Candidate immutable release: **190 passed**.

Rollback backup:

`/mnt/spot/backup/master-v3-p4-paper-economics-2f65f75d4c01bafd979f0614ccb056edf5830b6b-20261030T033332Z`

Only the PAPER timer/service pin was changed. BS remains on exact release `9024044a6b0bba7f1ab0f45f88d38db05f2230eb`.

### Natural post-cutover verification

Scheduled PAPER cycle at `2026-10-30T03:34:47.690958Z`:

- model `SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1`;
- schema `2.0.0`;
- service `Result=success / ExecMainStatus=0`;
- PAPER timer active;
- BS timer active;
- lifecycle_error_count = 0;
- admitted_count = 0.

The cycle had no new structural READY row requiring the new geometry gate. Two historical synthetic WLD/CRV rows were blocked earlier by `LEGACY_SYNTHETIC_TP_PLAN_NOT_ELIGIBLE`. Therefore no natural post-cutover economics event is fabricated. Historical exact replay plus immutable candidate tests establish functional acceptance, consistent with the owner-approved replay rule.

The prior TRX signal remains historical PAPER state and is not retroactively rewritten; its position had already reached `CLOSED_PRE_TP1_FAILURE`.

### P4 disposition

**P4 CLOSED / REPAIR DONE / DEPLOY VERIFIED.**

Every new PAPER geometry decision can now explicitly answer:

- ENTRY_DISTANCE_OK?
- TP1_EDGE_OK?
- EFFECTIVE_RR_OK?
- ANTI_CHASE_OK?
- CURRENT_RESISTANCE_OK?

Next Master Plan issue: **P5 — S11 M20 Target / Exit Quality**.


---

## 2026-10-30 — MASTER PLAN V3 P4 CORRECTION — TP1 NET 1% AFTER TWO MARKET FEES

**Status: P4 CORRECTED / REPAIR DONE / DEPLOY VERIFIED.**

Owner clarification supersedes the interim P4 hard `gross TP1 >=4%` and `effective RR >=2R` admission rule deployed earlier on 2026-10-30.

### Correct policy

M22/PAPER must evaluate the existing immutable structural TP1 at the current executable BUY price.

Hard admission rules:

- positive entry drift remains below the existing 3% anti-chase ceiling;
- current executable price remains above structural invalidation;
- TP1 has not already been consumed;
- **NET TP1 return after two market-side fees is at least 1.0%**.

There is no universal gross-4% TP1 floor and no universal 2R TP1 hard gate.

The existing Spot V4 fee baseline is retained:

- market BUY taker fee rate: 0.001 (0.10%);
- market SELL taker fee rate: 0.001 (0.10%).

For current executable price `P` and immutable structural TP1 `T`:

`gross_ratio = T / P`

`net_tp1_return = gross_ratio * (1 - sell_fee) - 1 - buy_fee`

The admission threshold is:

`net_tp1_return_pct >= 1.0`

R:R remains measured and persisted, but it is not a universal TP1 blocker.

No authenticated Binance commission endpoint was added in this repair. The existing 0.10%/side baseline remains the PAPER policy so the repair does not introduce a new USER_DATA/auth dependency. Binance account/symbol-specific commission can be lower or otherwise differ; that remains a separate execution-account concern.

### Structural ladder boundary

P4 does not choose a new TP.

M20's existing structural line remains immutable through M21. If the nearest structural line cannot satisfy NET 1% at execution time, M22 rejects the plan. Deciding whether the next causal structural line should become TP1 belongs to **P5 / M20 Target Ladder**, not M22.

Therefore:

- no target is changed in PAPER;
- no target is fabricated from a percentage;
- TP2+ are not capped by 4%;
- a valid structural ladder may extend well beyond 4%, including 100%+ where causal market structure supports it.

### Corrected fixture replay

| Fixture | Gross TP1 | Net TP1 after fees | Drift | Result |
|---|---:|---:|---:|---|
| DODO good | 5.7772% | 5.5714% | +2.2983% | PASS |
| DODO low-edge | 0.9633% | 0.7623% | -0.4111% | REJECT NET |
| NIL | 1.3408% | 1.1395% | +2.5261% | PASS |
| BMT | 0.6325% | 0.4319% | +0.4011% | REJECT NET |
| SYN low-edge | 0.8982% | 0.6973% | +2.2904% | REJECT NET |
| DODO stale | 0.7624% | 0.5617% | +4.7499% | REJECT NET + ANTI-CHASE |
| SYN stale | 0.4537% | 0.2533% | +3.0213% | REJECT NET + ANTI-CHASE |
| LSK stale | 1.7647% | 1.5629% | +6.2500% | REJECT ANTI-CHASE |
| WLD | 1.2571% | 1.0559% | +0.4362% | PASS |
| TRX natural | 1.2236% | 1.0224% | +2.3918% | PASS |

This explicitly corrects the prior temporary P4 interpretation that rejected WLD/TRX solely for being below gross 4% / 2R.

### Implementation

PAPER schema: **2.0.0 -> 3.0.0**.

New authoritative execution-economics fields:

- `net_tp1_return_pct`
- `minimum_net_tp1_return_pct=1.0`
- `market_buy_fee_rate=0.001`
- `market_sell_fee_rate=0.001`
- `estimated_total_market_fee_pct`
- `TP1_NET_OK`
- `gross_edge_hard_gate=false`
- `effective_rr_hard_gate=false`

Compatibility telemetry remains:

- gross/effective TP1 return;
- effective R:R;
- planned/effective risk;
- reward retention;
- risk expansion;
- current resistance room.

Paper/Telegram execution presentation now distinguishes:

- Gross to TP1;
- Net after fee;
- RR observation.

### Tests and deploy

Connected regression: **191/191 PASS**.

Code PR: **#1783**

Merge SHA / exact PAPER production release:

`25522a7fa91209ecb8740b861935d0184b14f31f`

Candidate immutable release: **191/191 PASS**.

Rollback backup:

`/mnt/spot/backup/master-v3-p4-net1-fee-25522a7fa91209ecb8740b861935d0184b14f31f-20261030T040322Z`

Only PAPER was repinned. BS remained untouched.

### Runtime verification

Scheduled PAPER cycle at `2026-10-30T04:03:46.422292Z`:

- schema `3.0.0`;
- service `Result=success / ExecMainStatus=0`;
- lifecycle_error_count = 0;
- `minimum_net_tp1_return_pct=1.0`;
- `market_buy_fee_rate=0.001`;
- `market_sell_fee_rate=0.001`;
- `gross_edge_hard_gate=false`;
- `effective_rr_hard_gate=false`;
- PAPER timer active;
- BS timer active.

No new execution-geometry event occurred in the first post-cutover cycle; exact historical/current replay and immutable candidate tests provide the functional acceptance. No signal was fabricated.

**P4 final corrected status: CLOSED / REPAIR DONE / DEPLOY VERIFIED.**

Next: **P5 — M20 structural target ladder and exit quality**, including the owner requirement that the first economically valid structural level may become TP1 while higher structural levels remain uncapped.


---

## 2026-10-30 — MASTER PLAN V3 P5-A M20 Structural Target Geometry — REPAIR DONE / DEPLOY VERIFIED

**Status: P5-A CLOSED. P5 overall remains PARTIAL pending P5-B exit/capture audit.**

### Issue / owner

Issue:
M20 collected valid causal structural resistance lines, tick-normalized them, sorted them, then always promoted the nearest line to TP1. The selection did not apply the corrected P4 economic contract that TP1 must remain at least 1.0% NET after the existing two-market fee baseline.

Owner:
`screener_v33/spot_v4/final_target_exit_plan_research_v1.py`

No new target service, target engine, READY authority, database, timer, feeder, or execution path was added.

### Exact base / runtime

Git base before repair:
`c5b285aa2976c61f6f8d5c2388cc5792dd75fd51`

BS runtime before repair:
`9024044a6b0bba7f1ab0f45f88d38db05f2230eb`

PAPER remains independently pinned to:
`25522a7fa91209ecb8740b861935d0184b14f31f`

### Root cause

Before P5-A:

`raw causal structural lines -> tick floor -> sort ascending -> first line = TP1`

This meant a genuine but economically too-close resistance could become TP1 even when the next genuine structural line was the first level capable of yielding NET >=1%.

The existing regression fixture demonstrates the defect without inventing a price target:

- frozen entry = 100;
- structural lines = 101 / 102 / 103;
- fee baseline = BUY 0.10% + SELL 0.10%;
- line 101 NET ~= 0.799% -> not valid TP1;
- line 102 NET ~= 1.798% -> first valid TP1;
- line 103 remains the next target.

The correct ladder is therefore:

`TP1=102, TP2=103`

The skipped 101 line remains structural evidence; it is not deleted or moved.

### Correct M20 contract

M20 now performs:

`exact causal structural lines -> PRICE_FILTER tick floor -> ascending sort -> net economics -> first net-valid line = TP1 -> all higher structural lines = TP2+`

Fee/economics baseline is identical to P4 PAPER:

- `minimum_net_tp1_return_pct = 1.0`;
- `market_buy_fee_rate = 0.001`;
- `market_sell_fee_rate = 0.001`.

For entry `E` and structural line `T`:

`NET = ((T / E) * (1 - sell_fee) - 1 - buy_fee) * 100`

The threshold decision uses the unrounded value. Rounded values are telemetry only.

M20 still has:

- no gross 4% TP1 hard floor;
- no universal 2R target-distance hard floor;
- no FAST/MEDIUM/SWING target-count cap;
- no percentage-generated TP ladder;
- no target price mutation;
- no stop mutation.

### Audit trail / fail-closed behavior

Structural lines below the TP1 economic floor are persisted under:

`skipped_pre_tp1_structural_lines`

with:

- original structural rank;
- actual normalized price;
- source;
- known_at;
- gross return;
- NET return;
- estimated two-market fee;
- `skip_reason=NET_TP1_BELOW_MINIMUM`.

The selected ladder is reindexed contiguously as TP1/TP2/... without changing any source price.

If all causal structural lines are below NET 1%:

`WAIT_TARGET_ECONOMICS / NO_CAUSAL_STRUCTURAL_LINE_MEETS_MINIMUM_NET_TP1_RETURN`

M20 does not manufacture a farther target.

### Tick correctness

Binance Spot `PRICE_FILTER.tickSize` is applied before economic selection. Therefore an observed line that becomes too close after floor normalization cannot remain TP1 merely because the pre-normalized price would have met the threshold. The next real structural line must qualify, or M20 waits.

Latest Binance Spot filter documentation was rechecked on this session; `price % tickSize == 0` remains part of the PRICE_FILTER contract. Commission documentation was also rechecked; actual commission can be account/symbol-specific. P5-A intentionally reuses the existing conservative 0.10%/side policy and does not introduce a new authenticated commission dependency.

### Exit policy boundary

P5-A does **not** modify exit/capture policy.

Still unchanged:

- `exit_policy_id = FULL_TP1_V1`;
- allocation = 100% at TP1;
- runner = false;
- trailing = false.

TP2+ remain higher causal structural levels, uncapped by percentage, but under current FULL_TP1 policy they are still post-close observation milestones.

Whether that exit contract captures lane movement appropriately is **P5-B**, not part of this repair.

### Tests

Source/worktree expanded regression:

`144 passed`

Covered:

- M20 target/exit owner;
- M20 runner;
- P5 default structural ladder;
- structural-line no-cap policy;
- lane-native target/exit compatibility;
- dynamic-target compatibility;
- M21 canonical READY;
- PAPER contract;
- execution provenance.

Immutable BS candidate decision-side regression:

`95 passed`

PAPER was not mixed into the BS immutable tree because PAPER has its own exact release. P4 PAPER remains separately deployed and healthy.

Positive controls:

- entry 100 / lines 101,102,103 -> TP1 102, TP2 103;
- skipped 101 retained with NET ~=0.799%;
- selected 102 NET ~=1.798%;
- higher target preserved.

Negative controls:

- all structural lines NET<1% -> WAIT_TARGET_ECONOMICS;
- tick floor causing nearest line to fall below NET threshold -> skip nearest, use next real line;
- missing structural evidence still fails closed;
- no target price fabrication.

### Git / deploy

Code PR:
`#1785`

Code commit:
`faf964cc5c2d19fda38152d083809efc261cf4e0`

Merge SHA / exact BS production release:
`c3d1d7063e0b3b799445c2bd6502b131a1ac738a`

Changed M20 source SHA256:
`207efa410f947ecf087054fa907a692d85cd4ecd42bd3d47d35696e6c0488b5d`

Rollback backup:
`/mnt/spot/backup/master-v3-p5-m20-net1-c3d1d7063e0b3b799445c2bd6502b131a1ac738a-20261030T063415Z`

Only BS was repinned. PAPER was not repinned.

### Natural production verification

First natural M20 cycle on the new release:

- evaluated_at: `2026-10-30T06:36:34.927869Z`;
- M20 schema: `1.6.0`;
- BS service: `Result=success / ExecMainStatus=0`;
- BS timer active;
- PAPER timer active;
- PAPER lifecycle errors after the cycle: 0.

Natural exact negative fixture:

- symbol: `QNTUSDT`;
- Opportunity: `UO-500d3f4557c564d319ec`;
- Generation: `UG-ea02d62b9174d3867ed7`;
- Market Context: `MC-9bacfdb4dd41217fbe1f`;
- lane: FAST;
- frozen candidate entry: 195.38;
- structural source timeframe: 5m;
- structural known_at / causal cutoff: `2026-10-30T06:29:59.999Z`.

Observed structural lines after tick normalization:

| Structural line | Price | Gross | NET after fees | Decision |
|---|---:|---:|---:|---|
| bottom | 196.27 | 0.4555% | 0.2551% | skip |
| base | 196.66 | 0.6551% | 0.4545% | skip |
| top | 196.77 | 0.7114% | 0.5107% | skip |

Result:

`WAIT_TARGET_ECONOMICS / NO_CAUSAL_STRUCTURAL_LINE_MEETS_MINIMUM_NET_TP1_RETURN`

No synthetic TP was created, no target price was shifted, and no bad plan was forwarded to M21.

### P5 status

**P5-A TARGET GEOMETRY: CLOSED / REPAIR DONE / DEPLOY VERIFIED.**

**P5 overall: PARTIAL — CONTINUE SAME PHASE.**

Next P5 issue is **P5-B Exit/Capture Quality**: compare existing `FULL_TP1_V1` economic close against actual PAPER post-TP1 continuation per lane using lifecycle evidence. No runner or partial-exit policy may be promoted merely because price later traded higher.


---

## 2026-10-30 — MASTER PLAN V3 P5-B Exit/Capture closure

**P5-B CLOSED / P5 OVERALL CLOSED.**

The existing `STANDARD_60_20_20_REFERENCE_V1` has been promoted in-place for new plans with corrected semantics:

`TP1 60% of original fill -> TP2 20% of original fill -> runner 20% of original fill`.

Runner activates after TP2 and remains active through TP3+ structural objective hits. TP3+ do not trigger an additional sale. Runner exits only on the existing structural invalidation. Auto trailing and auto break-even remain disabled; stop widening remains forbidden.

### Natural production proof

SHELLUSDT exact lineage:

- Signal ID: `BSP-57916ab8c175a344cdf9d232`;
- Opportunity: `UO-9c5a82f028e07dbe173a`;
- Generation: `UG-d83d641455ccaa77ba12`;
- nearest exact upstream QIN Market Context before plan decision: `MC-3fe6f6bf7bb3927b0562` at `2026-10-30T08:49:16.229252Z`;
- decision_at: `2026-10-30T08:49:52.219737Z`;
- admitted_at: `2026-10-30T08:57:47.417269Z`;
- fill_at: `2026-10-30T08:58:00Z`;
- fill_price: 0.02436.

Lifecycle:

| Event | Time | PAPER economic state |
|---|---|---|
| TP1 | 2026-10-30T09:12:00Z | `PARTIAL_TP1_60` |
| TP2 | 2026-10-30T09:34:00Z | `RUNNER_ACTIVE_20` |
| TP3 | 2026-10-30T09:42:00Z | runner remains `RUNNER_ACTIVE_20` |

Targets:
- TP1 0.02466;
- TP2 0.02508;
- TP3 0.02526.

At the recorded acceptance snapshot:
- realized fraction = 0.80;
- remaining runner fraction = 0.20;
- realized net contribution = +1.168719212% of normalized initial notional;
- runner current net return = +2.711699507%;
- runner current contribution = +0.542339901%;
- economic net contribution = +1.711059113%.

This proves the new policy naturally progresses through TP1 and TP2 without closing all exposure and that TP3 is observational for the runner.

The persisted PAPER/M21 signal does not carry a Market Context ID itself; the MCID above is taken only from the exact same OID+GID upstream QIN row immediately preceding plan decision. No symbol-only join was used.

### Runner-close acceptance

Natural structural invalidation of the SHELL runner had not occurred at closure time. No invalidation event was fabricated.

Focused regression covers the remaining exit branch and passed:
- structural invalidation after TP2 closes only the residual 20%;
- structural invalidation after TP1 closes the residual 40%;
- TP1/TP2 realized legs remain frozen;
- partial and runner states remain same-symbol capital owner and prevent duplicate ownership.

Focused regression: **122 passed**.

### Production

Code PR #1787 merged.

Exact production release:
`54085c49d215f78fc253cf1271556c59698bc2a3`

BS and PAPER are both pinned to this exact release. PAPER schema is 4.0.0. No new service/timer/database/READY authority was introduced.

**P5 final: CLOSED.**

Next Master Plan phase: **P6 — S12 Telegram/Web/PAPER parity**.

P5-B rollback backup: `/mnt/spot/backup/master-v3-p5b-60-20-runner20-54085c49d215f78fc253cf1271556c59698bc2a3-20261030T072352Z`


---

## 2026-10-30 — MASTER PLAN V3 P6 Distribution / Consumer Parity closure

**P6 CLOSED / WEB REPAIR DEPLOYED / EXACT NATURAL PARITY PASS.**

### Proven defect

After P5-B deployment, Signal Dev PAPER correctly persisted `PARTIAL_TP1_60` and `RUNNER_ACTIVE_20`, while the existing Web economic projection still derived only READY / OPEN / CLOSED states. Direct production-source replay failed with:

`PAPER_ECONOMIC_STATE_MISMATCH`

The Web read model also:
- treated only OPEN as capital-active;
- placed partial/runner exposure on the observation side;
- re-derived the superseded TP1 >=4% and >=2R hard rule instead of consuming P4 `TP1_NET_OK`;
- had multiple browser duplicate-entry/actionability guards that recognized only OPEN.

Telegram had no corresponding defect: the same natural public signal episode was already being edited in place.

### Repair

Web-only files:
- `spot_v4_web/adapter.py`;
- `spot_v4_web/app.py`;
- `spot_v4_web/static/app.js`;
- `spot_v4_web/static/index.html`.

Web now treats `OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20` as economic-capital-active. The existing `open_positions` name is retained for compatibility. Partial and runner exposure remain duplicate-entry blockers and are excluded from post-exit observation monitoring.

Web projects `paper_position_accounting` directly. TP1 execution qualification consumes producer-owned execution geometry `passed=true` plus `TP1_NET_OK=true`.

Browser presentation distinguishes:
- OPEN;
- TP1 60% realized / 40% remaining;
- TP2 reached / 20% runner active.

The immutable app.js cache query was bumped to `master-v3-p6-paper-parity-20261030`.

### Exact natural parity fixture

SHELLUSDT:
- Signal ID `BSP-57916ab8c175a344cdf9d232`;
- OID `UO-9c5a82f028e07dbe173a`;
- GID `UG-d83d641455ccaa77ba12`;
- plan hash `0a158c0a35145fca18fb1ad65131229645b1d67b1baa18f422fceff6a7c69a35`;
- lane FAST;
- entry 0.02418;
- invalidation 0.02377;
- TP ladder 0.02466 / 0.02508 / 0.02526;
- public ID `BS#900001051`;
- Telegram message ID `19762`;
- PAPER/Web state `RUNNER_ACTIVE_20`;
- remaining 0.20.

Exact replay required equality across M21 READY / M22 PAPER / Web for symbol, OID, GID, plan hash, lane, entry, SL, targets and decision timestamp. Telegram mapping supplied the same public ID and same existing message. No symbol-only join was used.

### Telegram natural receipt

- admission: one `SEND_SIGNAL_DEV`;
- TP1: `EDIT_SIGNAL_DEV`, same message 19762;
- TP2: `EDIT_SIGNAL_DEV`, same message 19762;
- TP3: `EDIT_SIGNAL_DEV`, same message 19762.

No duplicate public signal episode was created.

### Tests

Focused P6 positive/negative regression: **63 passed**.

Coverage includes:
- wrong OID/GID/generation/plan identity fail-closed;
- current vs historical opportunity separation;
- WAIT/research observation cannot become actionable entry;
- public signal ID copy/lifecycle uniqueness;
- retired alternate Telegram route remains off;
- partial/runner remain capital owner;
- partial/runner never enter post-exit observation while active;
- Web reads P4 NET gate rather than reintroducing 4%/2R.

Node syntax and Web app import on the trusted production Web venv also PASS.

### Git and production

Code PR: **#1791**

Merge SHA:
`71aff9167fe6e001ac9aaab2da71abb9f24520f5`

Immutable Web release:
`/home/coin_screener_v4_0_0_rc1_1/presentation/releases/master-v3-p6-71aff916-20261030`

Rollback:
`/mnt/spot/backup/master-v3-p6-web-parity-71aff916-20261030T103127Z`

Only `fresh-rotation-web.service` was restarted.

Unified BS and PAPER stayed on:
`54085c49d215f78fc253cf1271556c59698bc2a3`

### Runtime acceptance

Active `presentation/current` and the Web process CWD both resolve to the immutable P6 release.

Exact runtime read-model replay:
- `WEB_RUNTIME_PARITY_PASS`;
- Web source status FRESH;
- SHELL `RUNNER_ACTIVE_20`;
- public ID `BS#900001051`;
- remaining 0.20;
- `execution_tp1_qualified=true`;
- SHELL in capital-active `open_positions`;
- SHELL absent from `observation_monitoring`.

Public `/health` returned HTTP 200. During one verification it reported `UPDATING / CANONICAL_CYCLE_IN_PROGRESS`, which is the existing bounded snapshot behavior while BS writes the next generation; direct completed-source replay was FRESH.

No BS/PAPER/Telegram/BE/LIVE mutation occurred.

**P6 CLOSED. Next: P7 S13 full regression + final production acceptance.**
