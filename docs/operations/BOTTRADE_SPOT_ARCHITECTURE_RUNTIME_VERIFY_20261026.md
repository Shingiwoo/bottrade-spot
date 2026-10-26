## M11 Adaptive Signed Current-Stage Coverage — 27 October 2026

FINAL STATUS: PASS_M11_ADAPTIVE_CAUSAL_COVERAGE_DEPLOYED.

Root cause: the healthy M11 owner sampled at most five exact-current Opportunities per cycle. With roughly 68-79 current Opportunities and separate active-Generation/other rotation, some rows could be revisited later than the causal 1H Stage event window.

Repair PR #1699 / merge 71b1c5f4f5f5d4c35106d616a27a9cec5134c208:
- Native WATCH minimum 5, maximum 8, target twelve five-minute cycles;
- legacy path remains exactly 5;
- active-Generation and other exact-current cohorts receive independently calculated slots;
- no Stage transition rule or eight-stage taxonomy changed;
- parent telemetry verifier only widens accepted checked count from 5 to 8.

Baseline: 68 current rows, 66 without current signed M11, 1 stale, 1 exact-current; ledger 46 receipts (43 PRE_GAINER, 3 EARLY_IGNITION).

QA:
- focused M11/M37/S11: 208 PASS;
- owner/hotpath/runtime: 118 PASS;
- compile/diff check: PASS.

Rejected 12-row prototype: approximately 41 seconds on copied state. Adaptive benchmark: checked 6 in approximately 26 seconds and found one genuine causal INITUSDT UNAVAILABLE -> PRE_GAINER / BASE_CONFIRMED receipt in the copy only. Production state was not mutated.

Natural acceptance:
- release: /opt/bottrade-spot/releases/71b1c5f4f5f5d4c35106d616a27a9cec5134c208;
- cycle start 2026-10-26 23:35:03 CET, finish 23:38:17 CET;
- wall 194.131s, exit 0/SUCCESS;
- M11 checked 7, Native WATCH checked 7, observational append 4, signed receipts appended 0;
- M21 evaluated 2026-10-26T22:38:11.869093Z, approximately 188.869s after start;
- timer active/enabled.

Coverage proof with exact deployed scheduler and current rows: eligible 68, active Generation 39, other 29, batch 7, seen 68/68 within twelve cycles, missing 0, last first-visit cycle index 9 (about 50m). Current signed Stage count intentionally did not jump; rows without causal signed events remain UNAVAILABLE.

Safety: M11 decision authority NONE; no new scanner/service/timer; no synthetic Stage, symbol-only join, future/outcome inference, M19/M21 threshold change, Primary-4 change, Telegram/PAPER/BE/LIVE change. M21 remains sole READY owner and BE remains disconnected.

Receipt: /mnt/spot/research/ops_audit_receipts/root/m11_stage_hourly_coverage_session_20261027.json
SHA256: a79d86d3839accb4e10005168f982b7f35f9800a82a70537f4cc6d1173d98ef3.

## M36 Timer Recovery Post-Rollback — 27 October 2026

FINAL STATUS: PASS_TIMER_RESTORED_STEADY_CADENCE_RECOVERED.

### Context

The Pure 12->14 S8 worker experiment did not improve latency and was rolled back by PR #1697 / merge 54ea2be55a93ea8ca22b1df7877690e52b760724.

Post-rollback audit found:
- spot-v4-unified-bs-v1.timer = enabled but inactive;
- spot-v4-unified-bs-v1.service = inactive with last Result=success / ExecMainStatus=0;
- the timer had been stopped manually during the bounded cadence experiment, not disabled by a runtime failure.

### Recovery

The existing timer was started without changing the unit, cadence or service definition.

Current runtime:
- timer: active/enabled;
- service release: /opt/bottrade-spot/releases/54ea2be55a93ea8ca22b1df7877690e52b760724;
- Pure workers: 12;
- Fresh workers: 14;
- broker MAX_ACTIVE: 16;
- stagger policy: PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1.

### Recovery cycle

Because the timer had been stopped for roughly 49 minutes:
- Pure tracker age before refresh = 62.446924m;
- Fresh snapshot age before refresh = 65.861996m;
- both required full refresh;
- service wall = 478.431s.

This is classified as operator-downtime catch-up, not steady-state cadence acceptance.

### First steady cycle

Immediately after catch-up:
- Pure = TRACKER_FRESH, refreshed=false, age 3.224498m;
- Fresh = SNAPSHOT_FRESH, refreshed=false, age 1.913428m;
- full service wall = 127.659s;
- M21 evaluated at 2026-10-26T18:16:13.649920Z;
- approximate M21 latency = 121.65s.

Status: PASS_LT_300_SECONDS for the recovered steady cycle.

### Heavy cadence debt

The accepted heavy-Pure stagger sample remains:
- M21 about 303.629s;
- full service 309.242s;
- Pure+Fresh collision removed;
- prior collision 375.612s.

Strict heavy-cycle <300s remains open by about 3.629s at M21. No additional worker tuning is justified by current evidence: the 14-worker experiment increased observed Pure scanner wall from 153.854s to 203.310s and was correctly rolled back.

This residual debt is no longer treated as a blocker for the main business-completeness work. Any future optimization requires a new focused acceptance and must not change universe, timeframe, qualification or READY semantics.

### Safety

- no new service/timer;
- no timer file change;
- no production source change in this recovery;
- no M19/M21/Primary-4 change;
- no Telegram/PAPER/BE/LIVE change.

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_timer_recovery_postrollback_20261027.json

SHA256:
3b3b014ce2d0360be97edb32ca45d56c940a6ecd9e404127de499edd60f5475c.

## M36 Discovery Refresh Stagger — 26 October 2026

FINAL STATUS: PASS_COLLISION_REMOVED_CADENCE_TARGET_PARTIAL.

### Root cause

Current runtime proved that the remaining intermittent >5-minute path was dominated by two existing discovery refreshes becoming stale together and executing serially before M08.

Representative evidence:
- previous cycle: Pure age 11.545m and Fresh age 10.298m, both still fresh;
- next collision cycle: Pure age 16.666m refreshed heavy;
- stale Fresh then age 18.779m attempted its own heavy scan and failed closed with exchangeInfo UDS TimeoutError;
- collision cycle wall time: 6m15.612s.

The existing public-market broker already caps active upstream work at 16. Pure Discovery remains 12 workers and Fresh Rotation remains 14 workers. Parallel heavy scanners were explicitly rejected for this repair because they would compress shared-IP request weight without an accepted global-IP quota governor.

### Repair

Implementation PR #1693, merge c31b8a8bdf504341c3d296050abce358ef0f744d.

S8-only parent policy:
- Fresh normal max age = 12m;
- if Pure is PASS, not refreshed, and age is within 9–12m, request Fresh with max age 8m;
- Fresh <=8m stays snapshot-fresh;
- Fresh >8m refreshes early;
- if Pure itself refreshed or the evidence is unavailable/outside the trigger window, Fresh uses its original 12m rule.

The policy marker is:
PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1

Legacy/unopted runtime keeps the original 12m behavior.

### QA

Focused source/regression suite: 73 PASS.

Coverage includes:
- M36 stagger policy;
- Fresh Rotation wrapper;
- S8 immutable child dispatch/hotpath;
- Unified discovery runtime;
- M37 lifecycle;
- Primary-4;
- S9 and S11 regression.

No universe denominator, indicator, timeframe, revalidation, M19, M21, Primary-4, Telegram, PAPER, BE or LIVE rule changed.

### Controlled bootstrap

Because the release was activated after a cycle where Pure was already age 11.421m and Fresh age 8.663m, one existing Fresh wrapper invocation was used to establish the phase offset before the next heavy Pure cycle.

Properties:
- existing wrapper only;
- UID spotv4bs;
- existing public-market Unix broker;
- timer paused only for the bounded bootstrap;
- max age 8m;
- Fresh PASS, refreshed=true;
- wall 77s;
- Fresh age 12.641m -> 0.0046m;
- 409 broker responses;
- max observed X-MBX-USED-WEIGHT-1M 2478;
- zero HTTP 429/418.

### Natural heavy-cycle acceptance

The next natural heavy Pure cycle proved the intended separation:
- Pure: refreshed=true, age 16.714m -> near zero;
- Fresh: refreshed=false, SNAPSHOT_FRESH, age 2.774m;
- Fresh telemetry carried cadence_stagger_policy=PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1;
- no Fresh UDS timeout;
- broker observation: 1053 responses, max observed used-weight-1m 2606, zero HTTP 429/418.

Timing:
- pre-repair collision cycle: 375.612s;
- accepted heavy cycle after stagger: 309.242s;
- improvement: 66.370s, approximately 17.67%;
- M21 evaluated approximately 303.629s after service start.

### Verdict

The Pure+Fresh heavy collision is closed. The strict five-minute heavy-cycle objective is still OPEN:
- M21 is approximately 3.629s above 300s;
- full service wall is approximately 9.242s above 300s.

No further worker/concurrency tuning was made in this session. A Pure 12->higher worker experiment, if ever attempted, requires separate focused broker/weight/coverage acceptance.

Runtime release:
/opt/bottrade-spot/releases/c31b8a8bdf504341c3d296050abce358ef0f744d

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_discovery_refresh_stagger_session_20261026.json

Receipt SHA256:
73b888975161d1cd5e544e644965380980ea9aed3a3a74cad50015db640096a9

## M36 Web Cycle Coherence — 26 October 2026

FINAL STATUS: PASS_M36_PRESENTATION_CYCLE_COHERENCE_DEPLOYED.

### Defect

Pre-repair runtime evidence showed an internally valid but cross-cycle read window:
- M08/M10/M14 could already point at a newer Opportunity episode;
- M19/M21 could still belong to the previous cycle;
- because every JSON file remained schema-valid, M37 could temporarily project UNAVAILABLE_EXACT_CURRENT_M19 and Primary-4 could change while the producer was still progressing.

This was a presentation-coherence defect, not evidence that M19 or M21 authority was invalid.

### Repair

PR #1690 / merge 5fd40ed93f7b0b7ec0f840504972742319c02e4d.

spot_v4_web/app.py now:
1. resolves the canonical root through the existing _canonical_snapshot_paths() mapping, so S8 READ_ONLY uses /var/lib/bottrade-spot-s8/bs/research;
2. extends the producer fingerprint with Pure Discovery, Fresh Rotation, Fast Strength, M10 and M14 files;
3. computes a read-only cycle boundary:
   - discovery_boundary = max(PURE, FRESH, FAST);
   - M08 must be at or after that boundary;
   - M10, M14, M18, M19 and M21 must each be at or after current M08;
4. if the boundary is partial, reuses the existing LAST_COMPLETED_CANONICAL cache and marks UI UPDATING;
5. if there is no completed cache, fails closed with CANONICAL_CYCLE_IN_PROGRESS.

No producer file is mutated by the Web guard.

### QA and runtime

- Web-runtime direct assertion harness: PASS_M36_CYCLE_COHERENCE_V2.
- Focused M37 / Primary-4 / S11 regression: 23 PASS.
- Python compile + diff check PASS.
- Post-deploy restart initially returned UPDATING during producer mutation, then naturally returned FRESH.
- Stable post-cycle snapshot restored exact-current M19 projections rather than the all-unavailable transient seen during the pre-repair audit.
- Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m36-coherence-5fd40ed9-20261026.
- Web source SHA: 5fd40ed93f7b0b7ec0f840504972742319c02e4d.

### Cadence root cause remains open

The same session isolated the intermittent slow path:
- Pure Discovery and Fresh Rotation both use a 12-minute freshness policy;
- when both are stale they refresh serially before M08;
- audited stale-refresh cycle: 6m15.612s;
- following fresh-source cycle: 2m12.360s;
- one audited stale cycle showed roughly 2m53s until Pure Discovery publish plus roughly 1m17s additional until Fresh Rotation publish.

No scanner parallelization was deployed in this session. Both scanners share public-market/rate-budget infrastructure, so any concurrency change requires explicit request-weight and natural-cycle acceptance.

### Safety

- no new service or timer;
- Unified BS not restarted for this repair;
- no M19/M21 logic change;
- no Primary-4 selector change;
- no Telegram/BE/LIVE change;
- presentation authority remains NONE.

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_web_cycle_coherence_session_20261026.json

SHA256:
36c9f86ff94f3fe840ea2df01b233418b440e3c8a3a27455d1fb4ae69cb7fc85.

## Sesi 11 Regression Four-Coin + Negative Controls — 26 October 2026

**FINAL STATUS: PASS_S11_FOUR_COIN_NEGATIVE_CONTROLS_NO_PRODUCTION_CHANGE.**

### Scope and result

The roadmap's final regression was executed after Sesi 1–10. No production defect requiring a repair was established, so Sesi 11 is test-only and has no runtime deployment.

Regression PR #1688 merged at 8c92a2518fbd9ad2bf31fd1661ee5a201569ce97. The only Git delta is tests/test_spot_v4_session11_four_coin_negative_controls_20261026.py. Production files changed from the Sesi-10 main = 0.

### Golden fixtures

TREE:
- representative retained M19 WAIT at 2026-10-23T20:17:03Z was followed by a large move;
- historical replay classification remains OUTCOME_FALSE_NEGATIVE_POLICY_DEFECT_NOT_PROVEN;
- later blockers included WAIT_15M_STRUCTURE_RESET, WAIT_5M_BEARISH_STRUCTURE and WAIT_INSIDE_ACTIVE_RESISTANCE;
- Sesi 11 locks that later outcome/rank/extension cannot retroactively promote the decision or fill Primary-4.

BMT:
- representative exact UO-d61471a68dcfbfa5dd76 / UG-f64be7f869ac2e0e7fec was a historical FAST true positive;
- Sesi 11 keeps exact current M19 qualification eligible as a positive control;
- when only historical READY exists and no current Opportunity exists, the row remains HISTORY_ONLY and cannot be rebound by symbol.

DODO:
- representative exact UO-7450f2b13cdff8d246e1 / UG-769f23a2e991c740e733 was a historical FAST +4% true-positive control;
- old external/Sonar evidence with an old Opportunity ID remains separated from a new same-symbol Opportunity;
- the old evidence row cannot become current READY or enter Primary-4.

ERA:
- old exact UO-bd74b1a6b3a95dfa5ef6 / UG-d0ec861d4442fe16f574 remains a valid historical READY;
- new UO-711ca3ba3ee7d11ee38b / UG-6ae2b34905b55dd28ef8 remains independent;
- old READY is projected history-only for the new episode;
- WAIT_RETEST remains fail-closed even though later market outcome was strongly positive.

### Negative controls

All PASS:

1. Sonar BUY / dominant buy evidence plus failed or unfinished breakout cannot override M19.
2. Transient positive RS without a qualified persistent lane cannot override M19.
3. Stale source remains NOT_NOW.
4. False/incomplete breakout remains WAIT rather than READY.
5. Closed/old same-symbol Opportunity cannot donate Generation/READY to a new Opportunity.
6. Historical READY cannot promote a current WAIT generation.
7. Extended high-rank candidate remains CAPTURED/NOT-NOW and cannot fill Primary-4.
8. HTF-bearish/LTF-bounce with an M19 structural-reset blocker remains NOT_NOW.

### QA

Merged-main focused regression:

    172 passed

The batch includes S11 contract plus M37 lifecycle, Primary-4, M14 Generation ownership, M19 qualification/evidence, Sonar forward-decision, Sonar lineage and Early Evidence bridge tests.

Current live M37 also keeps TREE/BMT/DODO/ERA out of Primary-4. Current rows remain exact Opportunity rows; historical READY rows for ERA/BMT remain separate history-only rows.

### Binance verification / causality

Official Binance Spot REST documentation was rechecked. GET /api/v3/klines remains the public kline endpoint; klines are keyed by open time and the project-relevant intervals remain available.

Independent Binance 5m market-data sanity checks confirmed the historical mover outcomes. Those post-decision bars were used only to validate the diagnostic outcome labels; they were not fed to M08/M09/M14/M18/M19/M21 or Primary-4 decisions.

Causal safety remains:
- future_source_read=false;
- outcome_source_read=false;
- retrospective_join=false;
- symbol-only current-generation join=false;
- M14 generation ownership = EXACT_OPPORTUNITY_ID_V1;
- cross-opportunity generation reuse=false.

### Runtime / deployment

No deploy, service restart or timer mutation was performed because no production source changed.

At close:
- Web health = FRESH;
- Unified BS timer = active;
- Signal Dev timer = active;
- S8 Telegram notifier = active;
- decision authority of M37 remains NONE;
- no BE/LIVE mutation.

Receipt: /mnt/spot/research/ops_audit_receipts/root/session11_four_coin_negative_controls_20261026.json
SHA256: f4d50b61b9df734a526ede1d742269c24f218024a0e1f7099ea98cbd03b29a8d.

## Sesi 10 Telegram Contract / Canonical Delivery Cutover — 26 October 2026

**FINAL STATUS: PASS_TELEGRAM_CANONICAL_CUTOVER_ARMED_NO_BACKFILL.**

### Scope

Telegram presentation was not redesigned. User-facing Signal Dev wording/layout remains exactly the existing Lifecycle V3 contract. No extra trigger-TF/risk/anti-chase fields were added and MEDIUM was not renamed to INTRADAY.

### Implementation

- PR #1685 -> merge a9b1f81dae92f96e6aaba25d41c32cae43547951: S8 Telegram cutover watermark and legacy-message ownership guard.
- PR #1686 -> merge/runtime 7b4630fb10839b8288270e72a276db5aa777138b: first-time send additionally requires canonical READY itself to be post-cutover, preventing old READY from being backfilled after a later PAPER admission.
- Exact runner SHA256: 9d2c8100caa967f84829071a9ee29f6753c0ae88cc673c05726108dee38710c2.
- Existing renderer SHA256 remains 1db35a639c6308b2683090be756bf1bdb26c81509901cad83fd5ab6e73b2b7f2.

Formatter function parity:
- _dev_lifecycle_labels: 69035cfd82c1c3b2904e42b2d0848fee6966ca3d97c355026d2e8011da7065da unchanged.
- _apply_dev_lifecycle_labels: 6b5e32dcccab1215fe4d3bba1fc8c59df1c0bcb8fe00e9532b21c67a73d78372 unchanged.
- _dev_text: 3d5597d9daec87dc6ceca01a745061911014579a3b4a436f61bc6fadad4150a9 unchanged.

### Existing S8 notifier activation

The already provisioned spot-s8-telegram-notifier.service was enabled; no new service/timer was created.

- dedicated notifier user: spotv4notify UID976;
- allowed Signal Dev peer: spotv4paper UID978;
- explicit Signal Dev chat/thread only;
- private notifier policy mode 0600;
- socket /run/bottrade-spot-telegram/notify.sock;
- delivery journal uses PREPARED -> CONFIRMED durable at-most-once semantics;
- UNCERTAIN outcome is never automatically resent;
- negative route test was denied before network preparation; journal remained zero bytes.

Signal Dev remains PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, and communicates only through the existing Unix broker.

### Phase9 consumer-state migration into S8

The authoritative Phase9C consumer state was byte-copied from the previous canonical root into the S8 BS protected root; source and destination SHA256 both equal 1d03feb571140a66d86128df375e3a79fd4880a6a3d2a403d372928375641fb8.

A natural M21 refresh subsequently published:
- paper_consumer_connected=true;
- paper_consumer_owner=SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1;
- telegram_consumer_connected=true;
- telegram_consumer_owner=SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1;
- be_consumer_connected=false.

### Natural Signal Dev acceptance

Existing timer ran naturally from exact release 7b4630fb... with telegram_mode=live.

Cutover:
- activated at 2026-10-26T10:31:47.210940Z;
- baseline PAPER signals = 93;
- historical_backfill=false;
- legacy_message_adoption=false.

Second natural cycle with refreshed M21 feed completed successfully:
- ExecMainStatus=0;
- lifecycle errors = 0;
- admitted new signals = 0;
- historical mappings = 703;
- broker-owned new mappings = 0;
- notifier journal = 0 bytes.

No synthetic Telegram message was sent. No post-cutover canonical READY arrived during the acceptance window, so the first real send remains naturally pending; this is intentional and avoids polluting the Signal Dev topic with test traffic.

### Safety

- existing FAST/MEDIUM/SWING wording unchanged;
- one public episode -> one Telegram message/edit lifecycle unchanged;
- legacy senders remain retired;
- Custom Signal contract unchanged;
- no READY mutation;
- no BE mutation;
- no LIVE order change.

Official references rechecked:
- Telegram Bot API still supports sendMessage, editMessageText, and message_thread_id;
- Binance Spot market-data behavior was not changed by Sesi 10.

Receipt: /mnt/spot/research/ops_audit_receipts/root/telegram_canonical_cutover_session10_20261026.json
SHA256: f62714c395bc18546c9d02a0f79a2840fa52bdf70fc6e2b6f3b05628c50ace47.

## Sesi 9 Primary-4 Regression Only — 26 October 2026

**FINAL STATUS: PASS_PRIMARY4_REGRESSION_ONLY_NO_SELECTOR_CHANGE.**

- **Regression PR:** #1683, merge 750971eec9ff3ad90713e920dea6d81890ad512e.
- **Production code change:** none. Only regression tests plus one stale UI-test assertion were updated.
- **Selector hash:** 6d9dd202e78b15090e14f2cfb0002cf8ffce54930e43e1874cd03835394ce1d0, identical to Sesi 8 production.
- **Tests:** 38 focused Primary-4/M37 tests PASS.
- **Acceptance:** generic WATCH blocked; HISTORY_ONLY blocked; stale/unavailable blocked; READY/qualified NEAR_ENTRY/reclaim REENTRY eligible; 0/4 valid; no weak padding; extended rank-1 candidate cannot displace valid tradeability.
- **Natural VPS snapshot:** 93 rows; 68 WATCH selected 0; 20 HISTORY_ONLY selected 0; 28 M19-unavailable selected 0; only POWRUSDT READY selected at slot 1; slots 2–4 empty.
- **Safety:** decision_authority=NONE, execution_effect=NONE, READY/PAPER/Telegram/BE/LIVE mutation flags false.
- **Deployment:** not required. Web production release remains /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m37-lifecycle-radar-30f393db-20261026; no service restart and no timer/service addition.
- **Binance documentation check:** official Spot REST market docs still expose GET /api/v3/klines and the project-relevant intervals; no Binance API behavior was changed in Sesi 9.

Receipt: /mnt/spot/research/ops_audit_receipts/root/primary4_regression_session9_20261026.json, SHA256 d8b0645a2b7cadea8b4897d01cc363f53059520b72644508e31697889a2c8cf4.

## Sesi 8 M37 Candidate Reconciliation Lifecycle Radar — 26 October 2026

**FINAL STATUS: PASS_M37_LIFECYCLE_RADAR_DEPLOYED_VERIFIED.**

- **Implementation:** PR #1681, merge 30f393dbe483c3bccbc09d0f6cfa8af1280c28e9.
- **Deploy:** Web-only immutable release /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m37-lifecycle-radar-30f393db-20261026; only fresh-rotation-web.service restarted. Unified BS was not restarted and no service/timer was added.
- **Schema:** SPOT_V4_CANDIDATE_RECONCILIATION_READ_MODEL_V1/1.5.0.
- **Root causes repaired:** legacy first-seen scope overwrite; RS existing only in comparison sidecar; Sonar state collapsed to source badges; exact current no-Generation M19 WAIT misreported as unavailable; secondary cards required opening each coin to see lifecycle.
- **Lifecycle surface:** FIRST SEEN, source first seen/membership, Opportunity/Episode, Swing 1W/1D/4H, Intraday 4H/1H/15M, FAST 15M/5M/1M, S/R + breakout/retest, Sonar internal/external + freshness, RS vs BTC, Movement Stage, current qualification, READY, freshness/as-of, WHY/BLOCKER/NEXT. Historical timeline is separately labelled historical-only.
- **Current four-coin verification:** TREE/BMT/ERA publish exact current M19 WAIT with no active Generation instead of false UNAVAILABLE_EXACT_CURRENT_M19; DODO publishes generation-bound EXACT_CURRENT_M19_QUALIFICATION with WAIT_LANE_EVIDENCE. BMT/ERA old READY events are present only in history timeline with same_current_opportunity=false. Stale Sonar is explicitly STALE. RS remains UNAVAILABLE when exact market-context alignment is absent.
- **Primary-4 guard:** _primary4_tradeability, _primary4_eligibility, _primary4_sort_key, _apply_primary4_selection byte-identical to base. Before/after production slots identical: POWRUSDT READY slot 1; slots 2–4 empty.
- **QA:** 28 focused M37/Candidate tests PASS, Python compile PASS, node --check PASS, immutable release hashes equal exact Git merge content. One old P2-A test expecting obsolete pre-tradeability Primary-4 behavior fails identically on the previous production source and is not a Sesi-8 regression. Candidate-workspace suite requiring httpx was not runnable in this production venv.
- **Binance contract:** no Binance request behavior was changed. Existing public Spot kline evidence remains closed-candle/UTC based per the official Spot REST Kline endpoint.
- **Safety:** Web health FRESH, decision_authority=NONE, execution_effect=NONE, canonical READY/PAPER/Telegram/BE/LIVE mutations all false.
- **Rollback:** repoint presentation/current to web-m11-stage-ttl-562aa803-20261026, restart fresh-rotation-web.service.

Receipt: /mnt/spot/research/ops_audit_receipts/root/m37_lifecycle_radar_session8_20261026.json, SHA256 bb03950e84f7ad5989468a21b871845b2e449d9ce38a601006b24f633eb4c6cf.

# BOTTRADE-SPOT — Architecture currency verification, 26 October 2026

**Scope:** read-only verification of latest merged repairs and current VPS; documentation-only correction.  
**Git main at audit:** `10c7958ded6f57ed1080de3cb87126eb3e474248` (PR #1651, checkout synchronization only).  
**VPS:** `vmi3305168`, read via SentinelX; `2026-10-26T00:46:29Z` initial snapshot, with following reads within minutes.  
**Prior Library snapshot:** `/BOTTRADE-SPOT/Arsitektur-2026-10-25-1412-WIB/` (historically correct at 2026-10-25 ~14:13 WIB; not a live-status guarantee).

## Sesi 7 M18/M19 Qualification Replay — 26 October 2026

**FINAL STATUS: PASS_M18_M19_CAUSAL_QUALIFICATION_REPLAY_NO_CODE_CHANGE.**

This session replays M18/M19 from decision-time evidence before/through expansion. The objective is to separate a true missed signal from a causally justified WAIT. No threshold or authority was changed.

- **Runtime/source:** exact Unified BS release remained bacb0e8b3e4a94a6962af3e7d6d9beb64dde08cf. M18 is SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1/1.6.0; M19 is SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1/1.11.0.
- **Replay market source:** existing S8 Binance public-market UDS broker only. Current official Binance Spot REST documentation confirms GET /api/v3/klines is public market data, klines are keyed by open time, startTime/endTime are UTC, and supported intervals include 1m/5m/15m/1h/4h/1d/1w. Replay uses only bars closed at or before each decision timestamp; future outcome bars are evaluated only after the decision for diagnostic classification. Official reference: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data
- **ERA old exact chain:** UO-bd74b1a6b3a95dfa5ef6 / UG-d0ec861d4442fe16f574 / MC-6e7ea77d6d9c38ff5ef5 reached M19 QUALIFIED_RESEARCH_CANDIDATE FAST at 2026-10-25 22:57:20 WIB. M21 emitted CANONICAL_READY at 22:57:24 WIB, signal BSP-5f10ed1d3c205a0efd93737e. The causal price 0.0756 later reached local 0.1001 at 13:05 WIB 26 Oct (+32.4074%). This is a true positive for that exact historical episode, not permission to carry READY across a later episode reset.
- **ERA new episode boundary:** UO-711ca3ba3ee7d11ee38b / UG-6ae2b34905b55dd28ef8 initialized at 07:10:51 WIB. M18 initially reported WAIT_RETEST. M10 at 07:10/07:15 still had CRITICAL/HIGH micro risk and deeper-structural disposition.
- **ERA first M18-entryable window:** at 07:21:15 WIB, M18 emitted ENTRYABLE_RESEARCH_CANDIDATE, candidate entry reference 0.0786. This is **not** a full valid entry window because M19 did not pass.
- **ERA M19 at the same boundary:** evidence evaluated 07:21:16 WIB using closed bars only (5m cutoff 07:19:59.999; 15m cutoff 07:14:59.999). No reviewable matrix cell matched. FAST_BREAKOUT failed above-EMA13-5m and RS1H>=2pp; FAST_PULLBACK failed above-EMA13-5m, EMA5 hold>=4 and RS1H>=1pp; FAST_MOMENTUM failed above-EMA13-5m and RS1H/RS4H>=3pp. At 07:22:41 M19 was WAIT_LANE_EVIDENCE / CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE.
- **Resistance/room replay:** at 07:20 closed-5m price was 0.0792. Nearest causal 15m resistance was 0.0800989–0.0809174, room ~1.135%, M19 4h-high proxy room ~1.9802%, and active-resistance gate was WAIT_RESISTANCE_REJECTION_RECLAIM. At 07:29 closed-5m price was 0.0812, nearest resistance room ~0.1115%, 4h proxy room ~0.2457%, and the newly created role-reversal support was ROLE_REVERSAL_TOO_NEW, producing WAIT_BREAKOUT_ACCEPTANCE. M18 returned to WAIT_RETEST at 07:30:05.
- **ERA outcome diagnostic:** from M19 WAIT at 07:22:41, causal price 0.0795 reached local high 0.1001 at 13:05 WIB (+25.9119%; +4% and +8% both reached; delay 342.31 min). Classification is OUTCOME_FALSE_NEGATIVE, but **policy defect not proven / causal rejection valid** because required lane and resistance/reclaim evidence was absent at the decision snapshot. First full M19-qualified window for the new episode before the local high: **NONE**.
- **DODO control:** retained M18 has 15 entryable events and M19 has five qualified FAST events. Representative M19 qualification 22 Oct 14:40:31 WIB, exact UO-7450... / UG-769f..., had verified closed-bar FAST_BREAKOUT evidence and reached +4.786% within 24h (+4 yes, +8 no). This is a true-positive control and disproves a general M19 availability failure.
- **TREE control:** retained M18 has 27 entryable events; M19 has zero qualified events but many exact M19 rows. Representative WAIT at 24 Oct 03:17:03 WIB was followed by +77.3494% within 24h. At the decision boundary no reviewable lane matched; later exact FAST_PULLBACK evidence appeared, but M19 still encountered execution-readiness/active-resistance blockers including WAIT_15M_STRUCTURE_RESET, WAIT_5M_BEARISH_STRUCTURE, and WAIT_INSIDE_ACTIVE_RESISTANCE. Classification: outcome false-negative; M19 availability defect not proven.
- **BMT control:** retained M18 has 11 entryable events and M19 one qualified FAST event. Representative qualification at 25 Oct 23:02:40 WIB, exact UO-d614... / UG-f64be..., reached +30.6971% in 24h (+4/+8 both reached). Historical periods without exact Opportunity are not force-qualified.
- **Current exact state:** current M18/M19 rows exist for ERA/DODO/TREE/BMT. At close they are respectively WAIT_REQUALIFICATION, WAIT_THESIS_RESET, WAIT_GEOMETRY and WAIT_GEOMETRY in M18, all mapping to M19 WAIT_ENTRY_POLICY / PHASE5_NOT_ENTRYABLE. Therefore prior M37-era “M19 unavailable” symptoms are not reproduced as a current M19 identity-availability defect.
- **QA:** 170 focused M14/M18/M19/lane-timing tests PASS on exact production release. A broader batch gave 178 PASS + six existing failures in test_spot_v4_medium_swing_canonical_admission_s4_v1.py, all downstream Phase7/Phase8 target-level expectations; no Sesi-7 source change exists to regress them.
- **M21 authority:** current SPOT_V4_READY_AUTHORITY_CUTOVER_V1 reports active owner SPOT_V4_CANONICAL_BS_PLAN_READY_V1, duplicate_ready_owner=false, status UNIFIED_OWNER_ACTIVE. Sesi 7 did not create or bypass READY.
- **Runtime close:** service/timer unchanged, timer active/enabled; Web /health HTTP 200/FRESH. No deploy was required because no implementation defect was established.

Receipt: /mnt/spot/research/ops_audit_receipts/root/m18_m19_qualification_replay_session7_20261026.json, SHA256 e17bec1cc4fa604536f7434c5c80e8f40dac1a4f800d078d3d2a0f3921b231e6.

## Sesi 6 M14 Generation / Rearm Integrity — 26 October 2026

**FINAL STATUS: PASS_M14_EXACT_GENERATION_OWNERSHIP.**

This session repairs only M14 Generation ownership and lifecycle closure observability. It does not loosen Generation create/rearm gates, does not change M19/M21, and does not create a new READY owner.

- **Pre-repair runtime:** exact Unified BS release `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`, M14 `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1/1.5.0`.
- **Current-state audit passed before repair:** M14 already maps `prior_state` by exact `opportunity_id` and requires exact Phase3↔Opportunity ID parity. New same-symbol Opportunity rows therefore do not inherit an old Opportunity's Generation. Sonar requests also require exact current Opportunity plus FAST Strength episode binding.
- **Actual root cause:** `classify_generation_changes()` iterated only current M14 rows. If an Opportunity disappeared while its Generation was `ACTIVE_RESEARCH`, the next current snapshot dropped that row and no event closed Generation ownership. Full ledger audit found **1,388** historical non-current Opportunities whose final pre-repair M14 event still looked `GENERATION_ACTIVE_RESEARCH` with a generation ID.
- **Representative fixture history:** old active tails exist for DODO (including `UG-fef88023...`, `UG-3d3ce7ba...`), TREE (`UG-56b76fa...`, `UG-1989e12d...`), BMT (`UG-427014e...`, `UG-a7f50fe...`) and ERA. Critically, ERA opportunity `UO-711ca3ba3ee7d11ee38b` from the Sesi-5 pre-breakout boundary ended with `UG-6ae2b34905b55dd28ef8` active in the old ledger; this is historical ambiguity, not a valid current-generation carry.
- **Source repair:** PR #1678 merged at exact SHA `bacb0e8b3e4a94a6962af3e7d6d9beb64dde08cf`; M14 schema is now `1.6.0`. New Generation birth freezes `owner_opportunity_id`, `birth_market_context_id`, `birth_invalidation_research_id`, and `birth_market_data_as_of`. A declared prior-owner mismatch raises `PHASE4_PRIOR_GENERATION_OWNER_MISMATCH`.
- **Explicit contract:** current state now publishes `generation_ownership_policy=EXACT_OPPORTUNITY_ID_V1` and `cross_opportunity_generation_reuse=false`.
- **Future closure event:** when an `ACTIVE_RESEARCH` Generation's exact Opportunity leaves current registry, M14 emits `GENERATION_OWNERSHIP_ENDED`, state `HISTORICAL_ONLY`, reason `OPPORTUNITY_NOT_CURRENT`, with exact old Opportunity/Generation provenance. The event intentionally does not claim `GENERATION_INVALIDATED_5M` or `THESIS_INVALIDATED_15M` unless those facts were actually observed.
- **Historical policy:** no retroactive ledger rewrite/backfill. The 1,388 pre-repair ambiguous tails remain immutable and must be treated as history-only once their Opportunity is not current. No synthetic terminal timestamp/reason is invented.
- **Tests:** M14 unit suite 25 PASS. Relevant M14/rearm/incremental-owner/parent-thesis/final-entry regression 92 PASS on exact merged release. Six unaffected Sonar/canonical-chain tests PASS. Three downstream Phase8 READY-feed expectations fail identically on untouched pre-repair `fc0fd434...`; they are baseline debt and were not repaired in Sesi 6. One Web test needs `httpx`, absent from the Unified BS venv; production Web was verified through its live API instead.
- **Deployment:** immutable release `/opt/bottrade-spot/releases/bacb0e8b3e4a94a6962af3e7d6d9beb64dde08cf`; code SHA256 `fd0bc6b9e001c58d6f8b8a9ae1a2dcc91ec4c1382992ea8db1bcea09f52de25f`; test SHA256 `fdcd0d5972472349f5c79d07a933f14f1bdbf9c3b315ff4e9298e988a5390eb2`. Existing Unified BS service/timer only; `daemon-reload`, no forced restart.
- **Natural production verification:** post-cutover cycle 1 ran 14:40:14–14:45:45 WIB and completed successfully (5m31.104s wall); cycle 2 ran 14:45:45–14:47:47 WIB and completed `status=0/SUCCESS`. Exact working directory was the `bacb0e8b...` release.
- **M14 post-cutover state:** schema `1.6.0`, evaluated `2026-10-26T07:46:56.931909Z`, 66 Opportunities, 28 active and 38 inactive Generations, ownership policy exact and cross-opportunity reuse false. M08 and M14 current Opportunity ID sets were exactly equal 66/66 with zero symbol mismatch.
- **Fixture final snapshot:** ERA `UO-cef1dad782640f04c00d` episode 14 → generation seq 0/inactive/WAIT_GEOMETRY; DODO `UO-39dc4e67111777a0691b` episode 10 → seq 1/inactive/THESIS_INVALIDATED_RESEARCH; TREE `UO-9a42c7d4602c7df919e9` episode 16 → seq 0/inactive/WAIT_GEOMETRY; BMT `UO-2aba3ec6ddf61fd4161e` episode 19 → seq 0/inactive/WAIT_GEOMETRY. Fixture rows remained `future_source_read=false`, `outcome_source_read=false`, `retrospective_join=false`.
- **Natural closure observation:** neither sampled post-cutover cycle happened to remove an active Generation owner, so zero `GENERATION_OWNERSHIP_ENDED` events were naturally emitted. Explicit regression proves the transition and verifies inactive exits do not fabricate closure; production did not manufacture an event merely to satisfy acceptance.
- **Web/safety:** `/health` HTTP 200/FRESH/authority NONE; `/api/v3/live-root` HTTP 200 and `spot_root` equals exact `bacb0e8b...` release. M14 mutation flags remain false and decision/execution authority NONE.
- **Rollback:** remove `/etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzzzzzzzz-m14-generation-ownership-bacb0e8b.conf` and `systemctl daemon-reload`; prior selector restores `fc0fd434...`. No state rewrite is required.

Receipt: `/mnt/spot/research/ops_audit_receipts/root/m14_generation_ownership_session6_20261026.json`, SHA256 `dd5efa98029d8bb0ec3f4c3380993dbeeecd4478733a3dd82580e43fa2fb07a8`.

## Sesi 5 M09 RS/Market Context Replay Pra-breakout — 26 October 2026, 14:03–14:14 WIB

**FINAL STATUS: PASS_M09_CAUSAL_RS_REPLAY_EVIDENCE_ONLY_NO_CODE_CHANGE.**

This session audits M09 point-in-time BTC/coin returns, RS 1H/4H/24H, USDT.D context, exact `market_context_id`, source cutoffs and pre-breakout timestamps. It does not change M09 producer logic or grant any trading authority.

- **Current owner:** `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1` schema `1.7.0`, exact Unified BS release `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`. Code hashes: `unified_market_context_v1.py=fa9762757a080c5ca90338541e7005b952fbef4a0832375b942f5bfb4efbec5d`; `causal_market_context_v1.py=d06719a9598ec13179f33647897bfe55c53b0f711e69b2a24b335dc05ed83f77`.
- **Binance reference:** official Spot `/api/v3/klines` is the historical candle source; current docs define klines by open time, support 5m/15m/1h/4h intervals, `startTime`/`endTime` in UTC, max limit 1000, IP weight 2: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market.
- **ERA expansion boundary:** 15m candle beginning `2026-10-26T00:15:00Z` / 07:15 WIB opened 0.0789, high 0.0849, low 0.0787 and closed 0.0838 (+6.2104% close/open). This candle is used only to label the retrospective movement boundary, never as a replay input before it closes.
- **ERA 06:30 WIB / exact old episode:** `UO-c0f2860c85d3f52628dd`, `MC-387fbcf50c76ec6bef50`, source cutoff 06:29:59 WIB. BTC 1H -0.5349%, ERA 1H 0.0000%, RS1H +0.5349pp, RS4H -0.2808pp, RS24H +1.6987pp. BTC `WEAK`, USDT.D 15m/1h/4h UP, FRESH/FULL. M09 resilience `RELATIVE_OUTPERFORMER` 59.8, annotation only.
- **ERA 06:45 WIB / exact old episode:** `MC-cfd06dc2be26304bd202`, source cutoff 06:44:59 WIB. BTC 1H -0.6098%, ERA 1H +0.5051%, RS1H +1.1149pp, RS4H +0.4240pp, RS24H +1.6082pp, RS1H slope +0.5932pp; BTC `WEAK`, USDT.D 1H UP. This is causal pre-breakout counter-BTC evidence.
- **Episode reset:** at 07:10:15 WIB M08 emitted `OPPORTUNITY_EPISODE_RESET / PURE_NATIVE_EPISODE_CHANGED`, previous `UO-c0f2860c85d3f52628dd`, new `UO-711ca3ba3ee7d11ee38b`, episode 12. No symbol-only evidence carry is allowed.
- **ERA 07:10 WIB / immediate pre-breakout new episode:** exact `MC-5ebb4fe2293506cdb72f`, source cutoff 07:09:59 WIB. BTC 1H -0.3577%, ERA 1H -1.6270%, RS1H -1.2693pp, RS4H -0.2223pp, RS24H +0.4025pp, RS1H slope -0.7230pp. Therefore strength was **not continuously positive** into the immediate pre-breakout state.
- **ERA 07:29 WIB / early move:** exact new episode `MC-26b503e44dab6c726027`, coin cutoff 07:24:59 WIB. This is still before the 07:15–07:29:59 15m expansion candle closed. Closed 5m evidence already showed ERA 1H +1.2469% vs BTC -0.2021%, RS1H +1.4490pp, RS4H +3.3309pp, RS24H +1.8556pp; resilience `COUNTER_MARKET_LEADER` 100. This is early-move confirmation, not pre-breakout proof.
- **Cross-sectional control at 06:30 WIB:** under identical BTC_WEAK / USDT.D-rising context, TREE RS1H +1.3479pp (`COUNTER_MARKET_LEADER`), DODO -11.8829pp (`UNDERPERFORMER`), BMT -2.2085pp. ERA's positive RS is therefore coin-specific evidence rather than a regime-derived BUY label.
- **BTC structure ownership:** M09 source has no HH/HL/LH/LL/BOS/CHoCH field. Existing M10 Native HTF replay, causal at the same boundary, supplied BTC structure separately. At 07:10 WIB: 1H BULLISH/LH-HL/CHOCH bullish; 4H BEARISH/LH-LL/CHOCH bearish; 1D BEARISH/HH-LL/CHOCH bearish. This remains M10 evidence, not a new M09 field.
- **Tests:** 48 focused causal market context, unified M09, USDT.D telemetry and resilience tests PASS. Only existing NumPy/Pandas timedelta deprecation warnings were emitted.
- **Current runtime close check:** M09 72 opportunities, 72 complete, 0 incomplete; all mutation flags false; `future_source_read=false`, `outcome_source_read=false`, `retrospective_join=false` on the four current fixture rows; Web health FRESH.
- **Conclusion for Sesi 6:** ERA had genuine pre-move counter-BTC evidence, but the strongest pre-breakout observations belong to the immediately preceding exact Opportunity. M14/generation replay must respect that episode boundary and must not borrow the old RS as current-generation qualification evidence.

Receipt: `/mnt/spot/research/ops_audit_receipts/root/m09_rs_market_context_replay_session5_20261026.json`, SHA256 `bb179353d7b920e832b1aa1f7f3b6b05c8bbafd8bbc4ac34006a6765385545d1`.

## Sesi 4 M11 Movement Stage Current + History — 26 October 2026, 12:47–13:00 WIB

**FINAL STATUS: PASS_M11_CURRENT_STAGE_TTL_HISTORY_SEMANTICS.**

- Audit membuktikan bug provenance lama tidak kambuh: `READ_ONLY_INTEGRITY_PASS`, Stage ledger `VERIFIED`, owner cycle `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`.
- Root cause current: Web/M37 tidak membatasi umur signed receipt untuk current Stage, sedangkan owner M11 hanya mengizinkan signed cross-snapshot continuation dari receipt <=24h.
- PR #1675 exact merge `562aa80352506482fb2ed6aef872fdf2e2c0281d` mempertahankan semua receipt valid sebagai history, tetapi current attestation dibatasi 86400 detik.
- TREE `UO-cc6ea04b393c95cd67c4` episode 15, DODO `UO-ea120b0d0035b4212886` episode 9, dan ERA `UO-b59926aad31fe305e022` episode 13 tidak memiliki signed receipt pada episode current; Stage current tetap `UNAVAILABLE_NO_SIGNED_M11_STAGE_CURRENT_EPISODE`.
- BMT tidak memiliki current Opportunity dan tidak memiliki signed M11 Stage receipt; status current `UNAVAILABLE_NO_CURRENT_OPPORTUNITY`, tanpa history sintetis.
- DODO memiliki PRE_GAINER historical hanya pada old episode 2 `UO-7450f2b13cdff8d246e1`; tetap historical dan tidak direbind ke episode 9.
- POWR membuktikan negative control: signed PRE_GAINER ~34h menjadi `STALE_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11` namun history tetap ada. AIGENSYN membuktikan positive control: fresh signed PRE_GAINER tetap exact-current.
- Lifecycle regression mencakup PRE_GAINER → EARLY_IGNITION → ACTIVE_MOVER → HEALTHY_PULLBACK → SECOND_LEG_REACCELERATION → POST_EXPANSION → POST_EXPANSION_REJECTION dan FAILED_IGNITION menggunakan causal closed-bar events. Ledger production saat verifikasi hanya berisi PRE_GAINER=37 dan EARLY_IGNITION=3.
- QA: 166 focused tests PASS. Satu assertion K1 lama sengaja dikecualikan karena sudah gagal pada base akibat lokalisasi label Web, bukan akibat Sesi 4.
- Deployment Web: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m11-stage-ttl-562aa803-20261026`; rollback `web-watch4-scroll-96ad799a-20261026`. Unified BS producer tetap `fc0fd434...`; tidak ada BS restart/timer mutation.
- Safety tetap `decision_authority=NONE`, `execution_effect=NONE`, BE disconnected; READY/PAPER/Telegram/BE/LIVE mutation false.

Receipts:
- `/mnt/spot/research/ops_audit_receipts/root/m11_current_stage_ttl_session4_20261026.json`, SHA256 `2130f714e73461ce5b09e6408aaa18c9eaeb76c66f5c5b0d440c28ef4c7a0da1`.
- `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-m11-stage-ttl-562aa803-20261026-receipt.json`, SHA256 `b6e8ea106aeebc353c6411640f293512931fcfafa2145456fe8800e532d9f9d0`.

## Sesi 3 M10 HTF/LTF Structure Projection — 26 October 2026, 12:30–12:36 WIB

**FINAL STATUS: PASS_M10_HTF_LTF_EXACT_CURRENT_PROJECTION.**

This section repairs only the existing M10→M37 structure projection gap. It does not alter M19 qualification, M21 Canonical READY, selector admission, PAPER, Telegram, BE or LIVE authority.

- **Root cause:** `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1` published current 15M/5M structure only, while the existing M10-owned `SPOT_V4_NATIVE_HTF_STRUCTURE_V1` already generated causal closed-candle 1D/4H/1H HH/HL/LH/LL, BOS/CHoCH, active leg and support/resistance. M37 therefore hardcoded those HTF clocks as unavailable.
- **Exact repair:** PR #1670 merged at `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`. M10 schema `1.5.0` now publishes compact `SPOT_V4_M10_MULTI_TIMEFRAME_STRUCTURE_V1`: 1D/4H/1H from the existing native HTF owner and 15M/5M from existing M10 LTF. M37 consumes it only when exact opportunity ID, market-context ID, `market_data_as_of`, and causal guards agree.
- **No invented lane evidence:** 1W is `UNAVAILABLE / M10_OWNER_DOES_NOT_PUBLISH_1W_STRUCTURE`; 1M is `UNAVAILABLE / M10_OWNER_DOES_NOT_PUBLISH_1M_STRUCTURE`. Return observations remain separate and are not treated as structure.
- **Closed-bar provenance:** each AVAILABLE timeframe carries its owner, exact closed-bar cutoff, HH/HL/LH/LL, bias and latest BOS/CHoCH event; HTF also carries existing S/R/active-leg evidence.
- **Performance design:** the existing full native HTF path with 14-pattern evaluation measured 156.633s for the cohort and was not accepted for this caller. An additive optional `include_pattern_evidence=False` is used by M10 only; default remains `True` for existing pattern consumers. Governed S8 UDS benchmark: 77/77 HTF complete in 33.122s; full M10 read-only dry-run: 77 opportunities, 77 HTF complete / 0 incomplete, 54.267s.
- **Regression:** 170 focused M10/native-HTF/M14/M19/lane/M37/Web tests PASS on exact merged release; JS syntax checks PASS.
- **Controlled deployment:** immutable BS release `/opt/bottrade-spot/releases/fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`; existing service only, no forced BS restart. Initial Web release `web-m10-htf-ltf-fc0fd434-20261026` was verified and later superseded by compatible `web-watch4-scroll-96ad799a-20261026`, which retains the same M10 read-model change.
- **Natural production acceptance:** timer invocation `07052a09ff494cbc9aaa477c7945e301` started 12:30:14 WIB and completed 12:36:10 WIB with `status=0/SUCCESS`. M10 evaluated at `2026-10-26T05:34:21.835253Z`, runtime 36.104673s, 67 opportunities, `htf_structure_complete=67`, incomplete 0, errors 0. Mutation flags remained false and decision/execution authority NONE.
- **Natural per-TF coverage:** all 67 exact M10 contexts report AVAILABLE for 1D/4H/1H/15M/5M, and UNAVAILABLE with explicit owner-gap reasons for 1W/1M.
- **Fixtures:** DODO `UO-ea120b0d0035b4212886`, ERA `UO-b59926aad31fe305e022`, and TREE `UO-cc6ea04b393c95cd67c4` now project exact 1D/4H/1H/15M/5M in M37. BMT remains without current opportunity/context and all exact-current M10 TFs correctly fail closed with `EXACT_OPPORTUNITY_CONTEXT_MISSING`.
- **Cadence caveat:** the full Unified BS cycle took 355.941s wall clock, above the nominal 300s target. M10 itself rose from prior observed 16.236988s to 36.104673s (+19.867685s). The broader >300s condition remains a separate M36 cadence issue and was not repaired in this session.
- **Rollback:** remove `zzzzzzzzzzzz-m10-htf-ltf-fc0fd434.conf` and daemon-reload to restore the retained M08 release selector; Web rollback target recorded in the deployment receipt. No data-state rewrite is required.

Receipts:
- `/mnt/spot/research/ops_audit_receipts/root/m10_htf_ltf_projection_session3_20261026.json`, SHA256 `f1df6499f8c9fcf50ad3639c6a2adc84dd1067067cfe4da02d3c7a64cbf4ef49`.
- `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-m10-htf-ltf-fc0fd434-20261026-receipt.json`, SHA256 `1e81210f43064ab4f06ffbe2baf716d6018c358dd86a12aa1b9ef3b572b537a3`.

## Sesi 2 M08 Opportunity Continuity repair — 26 October 2026, 11:39–11:52 WIB

**FINAL STATUS: PASS_M08_OPPORTUNITY_CONTINUITY_REASON_CODED.**

This section supersedes only M08 continuity/current-history observability status. It does not loosen discovery admission, Generation, M19 qualification, Canonical READY, PAPER, Telegram, BE or LIVE.

- **Root cause:** M08 retained one lineage record per symbol, but `classify_changes()` iterated only opportunities still present in the current source union. When an exact opportunity left the union, lineage could silently become `active_last_cycle=false` without an explicit departure event or reason. BMT therefore had valid historical discovery/episode evidence but no auditable answer for why the latest episode was no longer current.
- **Repair:** PR #1662 merged as exact SHA `e7f2094edcb0a85d0520881d3a8d18f022eeeb98`. Existing M08 now publishes `first_seen_scope=CURRENT_OPPORTUNITY_EPISODE`; lineage `membership_state` / `membership_transition`; current absence reason codes; and `OPPORTUNITY_LEFT_CURRENT_UNION` only for a genuinely observed current→inactive transition.
- **No hindsight reconstruction:** an episode already inactive before this repair keeps `last_exit_at=null` and `last_exit_reason_codes=[PREPATCH_EXIT_REASON_UNAVAILABLE]`. The repair never fabricates an old exit timestamp or rebinds history by symbol.
- **Identity contract unchanged:** re-entry grace remains 24h and remains identity-only, not a setup/trading timeout. A real Pure-BS native `first_discovered_at` change can still mint a new opportunity episode. FAST refresh does not erase an independently anchored Pure-BS thesis.
- **Tests:** 277 focused Opportunity / Stage / FAST-parent continuity / Early-Evidence tests PASS from the exact merged release before cutover.
- **Deployment:** immutable release `/opt/bottrade-spot/releases/e7f2094edcb0a85d0520881d3a8d18f022eeeb98`; existing `spot-v4-unified-bs-v1.service` only. A later drop-in selects the exact merged release; no new service/timer and no forced mid-cycle restart.
- **Natural production verify:** timer-launched invocation `f9c29aea8fbd40babcc2a5ccc7991a8a` ran the exact `e7f2094e...` release and completed `status=0/SUCCESS` at 2026-10-26 11:52:05 WIB. M08 summary status PASS, decision/execution authority unchanged.
- **Fixtures after cutover:** DODO remains exact current `UO-ea120b0d0035b4212886` episode 9; ERA exact current `UO-b59926aad31fe305e022` episode 13; TREE exact current `UO-cc6ea04b393c95cd67c4` episode 15. All current rows state `first_seen_scope=CURRENT_OPPORTUNITY_EPISODE`.
- **BMT remains historical/non-current:** it is not resurrected. Latest retained lineage is episode 19 `UO-2aba3ec6ddf61fd4161e`; current absence is reason-coded `FAST_STRENGTH_NOT_PRESENT_CURRENT`. Because its departure predates this patch, exact historical exit time/reason remains explicitly unavailable rather than inferred.
- **Generation audit:** DODO/TREE exact current opportunities are `NO_ACTIVE_GENERATION / WAIT_REQUALIFICATION`; ERA is `NO_ACTIVE_GENERATION / WAIT_RETEST_CANDIDATE`; BMT has no current opportunity so generation is `NOT_EVALUATED`. No M14/M19 bypass was added.
- **M37 safety:** current Web remained FRESH with `decision_authority=NONE`, `execution_effect=NONE`, `be_connected=false`. M37 still owns its own current/history presentation semantics; this Sesi 2 did not rewrite selector/UI.
- **Rollback:** remove `zzzzzzzzzzz-m08-opportunity-continuity-e7f2094e.conf` and daemon-reload; the prior `b4f0305104b93149bba590d48839b3ffd36db9a0` release drop-in remains intact.

Receipt: `/mnt/spot/research/ops_audit_receipts/root/m08_opportunity_continuity_session2_20261026.json`, SHA256 `24a2f785093334d02f55e34087a6ad4d53e0664a5ccaa5cc351bee38aa4969bb`.

## Sesi 1 M30/M36 Early Evidence Bridge writer ownership repair — 26 October 2026, 11:26–11:33 WIB

**FINAL STATUS: PASS_M30_M36_EARLY_EVIDENCE_BRIDGE_WRITER_OWNERSHIP_REPAIRED.**

This section supersedes only the M30 Early Evidence Bridge failure status below. The component topology and READY authority remain unchanged.

- Root cause was runtime filesystem ownership only: `/var/lib/bottrade-spot-s8/bs/research/spot_v4_early_evidence_bridge_v1` was `root:root 0755`, while the existing Unified BS writer runs as `spotv4bs` UID 979. The bridge repeatedly failed at atomic temp creation `.latest.json.<pid>.tmp` with `PermissionError`.
- Exact runtime remains immutable release `b4f0305104b93149bba590d48839b3ffd36db9a0`. The bridge wrapper Git blob `c2a2b6b9d62a8fa6c5d714a0aae4b1352bfdf451` and model blob `5f517b8a5421339ff4e6f25dd16f79939f5b31f6` are identical between that runtime commit and current Git main; no code fix was required.
- Repair was limited to ownership of the existing bridge state directory: `chown spotv4bs:spotv4bs <bridge-dir>`, preserving mode `0755`. No named runtime ACL remains, no chmod-777, no service restart, timer mutation, network change or new component.
- Positive same-writer atomic create/replace/delete probe PASS; negative SentinelX write probe remains denied. Three focused suites passed: **29 passed in 0.96s**.
- Natural cycle 1 at `2026-10-26T04:30:55.067756Z`: bridge PASS, 498 retained episodes, 215 current-BS joins, 19 current-generation joins, no permission error.
- Natural cycle 2 at `2026-10-26T04:32:55.543220Z`: bridge PASS again, 499 retained episodes, 215 current-BS joins, 19 current-generation joins, no permission error.
- Final filesystem integrity: `latest.json` and `state.json` valid JSON and owned by `spotv4bs:spotv4bs`; zero temp/probe files. Web `/api/v3/live-root` is FRESH and now projects Early Evidence (`early_evidence_candidate_count=40`; compact response contains 20 rows), `early_evidence_source_error=null`, presentation remains attention-only. External Intelligence remains FRESH with 7/9 fresh sources and 0 source errors.
- Safety unchanged: Web/bridge decision authority NONE, execution effect NONE, BE disconnected; no READY, PAPER, Telegram or LIVE mutation.
- Rollback is the single metadata action `chown root:root <bridge-dir>` with mode unchanged; this intentionally restores the pre-repair failure state and should be used only if the ownership repair itself causes an unexpected issue.
- Separate observed downstream issue: `EARLY_EVIDENCE_FORWARD_VALIDATION=FAIL_OPEN` with `EARLY_FORWARD_SOURCE_UNAVAILABLE`. It was recorded but **not repaired in Sesi 1** to preserve one-fix scope. It does not invalidate the writer/bridge acceptance above.
- Sesi 2 continuity note: DODO/TREE show exact current opportunity joins in the repaired bridge; BMT preserves `NO_CURRENT_OPPORTUNITY`. ERA bridge continuity differs from the current M37 HISTORY_ONLY projection and belongs to the planned M08 continuity audit, not this repair.

Sanitized root receipt: `/mnt/spot/research/ops_audit_receipts/root/early_evidence_bridge_acl_session1_20261026.json`, SHA256 `ca9012e67f363a16b739e207e1822d18f5a47edae5751a4265c1e3215f542f9a`.

## 1. Reconciliation verdict

The current **structural component map** in Git `docs/ARCHITECTURE.md`, canonical frozen contracts and M01–M40 access runbook already includes the merged repair families through PR #1649:
- M03 bounded closed-candle cross-stage KLINE cache;
- M04 Pure BS S8 worker=12;
- M05 Fresh Rotation S8 worker=14;
- M09/M27 official read-only W43 Macro M4 integration;
- M19 bounded evidence worker default 6 / max 8;
- M36 immutable release and 300s cadence acceptance limitation;
- M37/M39 atomic canonical Web read and BTC live quote projection;
- native Macro Daily, Wall Street session, ETF Reaction timers and source-specific caveats;
- W44 partial-source M9B source preflight, not falsely labeled COMPLETE.

PR #1650 changes architecture/runbook/inventory documentation, and PR #1651 records VPS checkout synchronization only; neither constitutes a new trading module/READY authority.

**The prior snapshot is not fully current operationally:** the 26-Oct W44 operator partial baseline is now on the active M09/Web path, and multiple runtime source-health conditions changed. These are documented below without rewriting prior dated historical receipts.

## 2. Exact current execution boundary

| Owner | Verified effective runtime | Interpretation |
|---|---|---|
| Git | `main=10c7958ded6f57ed1080de3cb87126eb3e474248` and `/home/bottrade-spot-sync` HEAD matches | VPS preparation checkout is synchronized; Git HEAD is not automatically deployed producer release |
| M36 BS | `spot-v4-unified-bs-v1.timer` active/enabled, service `activating/start` during sampled cycle; effective immutable release `b4f0305104b93149bba590d48839b3ffd36db9a0`, user `spotv4bs` | Prior Oct24 enabled-but-inactive timer record is superseded for the latest observed point; sampled in-flight cycle not yet guaranteed complete |
| M22 PAPER | timer active/enabled; latest oneshot inactive/dead with result success/0 | One-shot inactive after completion is normal |
| M37 Web | `fresh-rotation-web.service/socket` active; release `web-btc-route-projection-884a5802-20261025` | Existing Web read model / BTC quote path remains active |
| HTTP | loopback `/health`, `/api/latest`, `/api/v3/live-root`, `/api/v3/macro-roadmap`, `/api/v2/sonar`, `/api/v2/capital-rotation/health`, `/candidate` all HTTP 200 | Transport success does not imply complete/fresh per-source data |
| M37 Primary-4 | `M37_PRIMARY4_TRADEABILITY_V1`, 0 selected / 4 empty, `padding_weak_candidates=false` | No weak candidate padding; not proof upstream source completeness |
| BE | no new BE/LIVE activation from any verified repair | Web and research still have no order authority |

Known unclosed heavy-cycle acceptance from PR #1634: 369.837s >300s nominal timer; later fast cycles do not prove an end-to-end 300s guarantee.

## 3. W44 operator partial publication — critical current delta

An existing W44 operator-managed baseline now exists and is used:

- File: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/baselines/MW-2026-W44-OPERATOR-PARTIAL-v1.json`
- `baseline_id=MW-2026-W44-OPERATOR-PARTIAL-v1`
- `generated_at=2026-10-25T20:43:10.736993Z` = **2026-10-26 03:43:10 WIB**
- `week_id=2026-10-26/2026-11-01`, `status=FROZEN`
- `macro_confidence=LOW`
- `completeness.source_gate=PARTIAL_READY_FOR_REASONING`
- Verified evidence limitations include `CALENDAR_PARTIAL`, `consensus=UNVERIFIED`, `event_actuals=WAIT_OFFICIAL`, `historical_macro_series=UNAVAILABLE`, `institutional_flow=UNAVAILABLE`, `liquidity=UNAVAILABLE`, `rates_dxy=PARTIAL_LAST_FRIDAY_CLOSE`, `weekend=UNVERIFIED`. Source manifest explicitly retains timestamps and origin; no missing evidence hidden.
- `authority.decision_authority=NONE`, `execution_effect=NONE`, `ready_effect=NONE`.

Current read-only `GET /api/v3/macro-roadmap` reports this W44 baseline with `source_complete=false`; `daily_today.status=PUBLISHED`, `date_wib=2026-10-26`, with the same partial baseline ID. Current M09 `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1` had 69 contexts; sampled `macro_context_ref` has W44 baseline ID, `status=AVAILABLE`, `source_complete=false`, `degraded_sources=[MACRO_CALENDAR_PARTIAL]`, with `reaction_source_status=NO_SNAPSHOT`.

**Critical source-authority distinction:** previous 25-Oct M9B W44 *full original-source completeness* rehearsal stayed `WAIT_SOURCE`, and W44 M1 was not yet published *at that earlier time*. A **newer** operator `FROZEN` partial baseline now exists and is being observed by M09/Web. This is **not** proof that the full M9B original-source gate became PASS, consensus is complete, or automatic Macro/READY publication was enabled. Do not overwrite historical preflight results or describe the current partial operator baseline as complete.

## 4. Current component source-health divergences

| Existing owner | Latest observed state | Next scoped verification |
|---|---|---|
| M30 → M36 Early Evidence Bridge | `latest.json` mtime still 2026-10-24; directory `/var/lib/bottrade-spot-s8/bs/research/spot_v4_early_evidence_bridge_v1` owner `root:root` mode 0755; BS writer is `spotv4bs`. Oct26 BS journal repeats `PermissionError` on `.latest.json.<pid>.tmp`, downstream Sonar lineage/forward validation skips | Owner/ACL or write-path repair only after dedicated permission audit; root required if changing protected ownership; never broad chmod |
| M30 External Intelligence collector | `/api/v2/external-intel ui.status=FRESH`, `sources_fresh=7/9`, `sources_error=0` | Healthy collector does **not** make the failed Early Evidence Bridge healthy |
| M25 Micro / Sonar | Micro and Sonar writer latest oneshots success/0; Sonar API `ui.status=FRESH` | Do not propagate historical service FAILED as latest condition; verify future scheduled cycles independently |
| M27 ETF Reaction | `spot-v4-etf-btc-reaction-v1.timer` active, but service FAILED status1 on Oct26 01:00 and 01:30 CET, journal `ReactionError`; Macro API `etf_btc_reaction.status=STALE`, reason `ETF_EVIDENCE_CHANGED_OR_STALE` | Separate service/source repair; successful prior Oct25 recovery does not guarantee current producer PASS |
| M27 ETF institutional flow | latest service `FAILED`, `ExecMainStatus=1`; Macro API `institutional_flow.status=STALE`, `SOURCE_DATE_TOO_OLD` | Source-specific blocker separate from ETF Reaction |
| M27 ETF holdings | issuer coverage remains 6/12, `PARTIAL`, no valid cross-date total | Do not synthesize holdings total |
| M27 Macro Daily | exact unit `spot-v4-macro-daily-0700-v1.timer` active/enabled; daily service last success/0; 2026-10-26 daily snapshot `PUBLISHED` | Correct unit name uses **0700**, not `07wib`; data source-complete gate still separate |
| M27 Wall Street | native timer active; last service success/0, Macro API `btc_wallstreet_session.status=AVAILABLE` | Last verified US session, not fabricated weekend trading |
| M26 Capital Rotation | HTTP 200 but `ui.status=STALE`; latest `evaluated_at=2026-10-21T23:03:13.452268Z` | Presentation needs explicit stale label; no inferred live sector signals |
| M37 Web macro weekend | `macro_weekend_update.status=STALE` / `BTC_PRICE_SNAPSHOT_OVER_4H` | No fake weekend fresh snapshot |
| M37 | `/api/v3/live-root ui.status=FRESH` and `/api/latest` FRESH | Does **not** override any STALE/PARTIAL source card |

## 5. Required repair routing / privilege

- **M36 scheduling/cadence:** inspect `systemctl show`, actual timer firing/completion and 300s wall-clock acceptance. Read-only via SentinelX; root for unit/drop-in/restart changes.
- **M30/M36 Early Evidence Bridge:** audit exact directory owner/mode/getfacl and intended writer `spotv4bs`; root for narrow ACL/ownership remediation; preserve existing protected writer/state.
- **M27 ETF Reaction vs institutional-flow:** separate each service result and true source availability; root for existing unit changes; no arbitrary Binance egress or fabricated ETF row.
- **M27 Macro W44:** respect separately governed M9B source-complete gate and operator partial M1 publication; never use partial availability as READY authority. Root for protected FRED/source state only if separately authorized.
- **M26 Rotation:** source age and native worker cadence before any code change.
- **M37 Web:** current M19 identity and 0–4 selection; do not inject WATCH/RETURN-only candidates.

No systemd unit, code, runtime data, Macro baseline, source packet, credentials, PAPER/Telegram/BE/LIVE or trading authority was changed during this verification.

## 6. Relationship to older documentation

- `docs/ARCHITECTURE.md`: current topology and latest effective runtime delta.
- `docs/canonical/RUNTIME_COMPONENT_INVENTORY_V1.md`: dated current-state addendum; older 24/25-Oct entries remain historical evidence.
- `docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md`: M01–M40 access ownership and quick routing.
- `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`: M9B original-source preflight and its historical `WAIT_SOURCE`; do not silently replace with partial operator M1.
- Library 00–05 in the dated 25-Oct folder remains a valid *25-Oct snapshot*, not continuous monitoring. A new 26-Oct delta should accompany, not overwrite, that frozen historical audit.


### Natural partial-cycle acceptance

After deployment, a real Unified BS cycle advanced M08 while downstream modules had not yet caught up. The Web response was verified as:

    ui_status = UPDATING
    presentation_snapshot_mode = LAST_COMPLETED_CANONICAL
    canonical_update_in_progress = true
    update_reason = CANONICAL_CYCLE_IN_PROGRESS:M10,M14,M18,M19,M21

Therefore the pre-repair mixed-cycle behavior is no longer presented to the operator; the prior completed canonical snapshot is held until the downstream boundary catches up.

Acceptance receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_web_cycle_coherence_natural_acceptance_20261026.json

Acceptance receipt SHA256:
810f374fe15dbc976133eed26583b219b2b6e468d24d8abbde651b1b92ed6150
