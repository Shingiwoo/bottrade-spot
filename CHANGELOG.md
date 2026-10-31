## 2026-10-31 14:47 WIB — Latest architecture verified after Runner V2 and P7/S13 closeout

- Docs-only update on GitHub main baseline `9ccec7013bf04278de59b00c346dd4a66fd21bc9`, 83 commits since architecture early 31 October; SentinelX read-only at 2026-10-31T07:47:41Z. Canonical change control and historical data untouched.
- Runner V2 existing M20/M21/M22 `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2` supersedes entry-invalidation-only runner after TP2. Preserve TP1 60% / TP2 20% / Runner20; fresh structure after activation only, floor TP2/monotonic LONG, FAST5m max4h, MEDIUM1h same WIB day, SWING4h+1D max30d; TP3+ observation. Old FULL_TP1 and V1 plan hashes immutable; Web CLOSED_RUNNER terminal, Telegram same-message EDIT.
- P7/S13 P7.5 556/556 active release tests and exact core/Web 809/809+82/82 byte parity; natural BS→PAPER PASS. P7.6 PR #1814 CLOSED/no automatic P7.7. Historic mixed test corpus 6885 PASS/136 FAIL/6 SKIP does not override current release gate.
- Historical HAEDAL no-positive-receipt accounted separately (190 confirmed+1 no receipt of 191), no resend or fabricated message; BE/LIVE remain inactive, single M21 owner.
- Runtime: BS/PAPER `e82dba912c4107e4db8b9bac3881c5035c913a5d`, Web `web-primary4-readable-9933475e-20261031`; Web HTTP200/UPDATING during BS cycle, Primary4 4/4, Macro PARTIAL and Capital Rotation nested STALE. Git checkout detached/stale six docs, no mutation.
- New Library snapshot: `/BOTTRADE-SPOT/Arsitektur-2026-10-31-1447-WIB`. Only canonical docs and Library updated; no code/service/systemd/Telegram/BE trade action.

---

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

## P7/S13 P7.4.1 HAEDAL — FORMAL NEGATIVE RECEIPT CLOSE — 31 OCTOBER 2026

P7.4.1 is now **FORMALLY_CLOSED_NO_POSITIVE_RECEIPT / NO_OWNERSHIP_IMPORT / NO_RESEND**. The operator manually searched the configured Signal Dev Telegram topic for `BS#900001097` / `HAEDALUSDT` around the expected 06:22–06:23 WIB window and did not find the message.

Server evidence agrees with the negative receipt: adjacent public IDs have confirmed mappings (`BS#900001096 -> message 19833`, `BS#900001098 -> message 19840`), while HAEDAL has no message mapping and its exact notifier send key remains PREPARED/message_id0 with no CONFIRMED row. No positive receipt can be established.

Per the at-most-once broker contract, the resolution is to preserve PREPARED as immutable ambiguous evidence and perform **no** CONFIRMED import, ownership import, message-ID inference or historical resend. Historical post-cutover Telegram accounting is now complete: 191 PAPER signals = 190 confirmed/mapped + 1 formally closed no-positive-receipt HAEDAL + 0 unaccounted.

This removes the P7.4.1 blocker for P7.5/S13 while explicitly **not** claiming 191/191 successful Telegram delivery. No production runtime/state mutation occurred.

---

## P7/S13 P7.4.1 HAEDAL RECONCILIATION — 31 OCTOBER 2026

P7.4.1 is **BLOCKED_EXTERNAL_RECEIPT_REQUIRED / SERVER_SIDE_READY / NO_PRODUCTION_MUTATION**. HAEDAL owner `BSP-8d62c80c8921bcd682da1025` / public ID `BS#900001097` is pinned to notifier send key `aecb8ca0789f7efde900c3294ad8400bb80187a822144b693d2e7c7def12a522`, packet SHA `5a768651c95cc76e82f6a9b92d6bf47453896d6865774123e689fc11018fcfad`, journal state PREPARED/message_id0 with no CONFIRMED. Root-private evidence checkpoint: `/mnt/spot/backup/p741-haedal-telegram-20261031T042947Z`.

Telegram Bot API cannot provide a general outbound-history lookup after a lost `sendMessage` response, and no authenticated Telegram-history connector is available. No message ID is guessed or inferred. Existing broker reconciliation primitive was regression-tested: externally confirmed PREPARED->CONFIRMED for the identical key+packet digest replays without a network resend. Broker tests 13 PASS (+6 subtests); focused PAPER/Telegram tests18 PASS; copied HAEDAL journal dry-run PASS; production journal unchanged.

Positive operator receipt is the only remaining gate: locate `BS#900001097` in the configured Signal Dev topic and obtain its real Telegram message link/message_id. Only then may existing journal ownership be imported and the verified original card force-edited to current CLOSED_INVALID state. No historical resend is allowed.

Runbook: `docs/operations/P7_S13_P741_HAEDAL_TELEGRAM_RECONCILIATION_20261031.md`.

---
## 2026-10-31 — P7.4 distribution parity audit

- Built a quiescent M21/PAPER/Web snapshot without changing strategy or runtime ownership; both original timers restored afterward.
- BS/PAPER `ready_feed.json` byte parity PASS, SHA256 `edddeb972052269821f3c7750d579afad41d99201855d18b7ed75e46f2e1049a`.
- All 300 READY feed rows accounted: 284 PAPER + 6 explicit rejection + 10 trigger-only; zero dropped/unaccounted rows.
- Current 10 READY = 8 PAPER + 2 rejection. Current economic PAPER/Web parity exact for 5 positions (OPEN4 + PARTIAL_TP1_60=1).
- Current economic Telegram parity exact for all five broker-owned cards; exact public IDs/plan hashes/lifecycle signatures.
- Historical Runner M37 projection: 9/9 CLOSED_RUNNER PASS, realized100%/remaining0%.
- Telegram cutover audit: 190/191 post-cutover PAPER signals have valid broker mappings. HAEDAL `BSP-8d62c80c8921bcd682da1025` remains notifier PREPARED without CONFIRMED, so historical Telegram delivery is outcome-uncertain and must not be auto-retried.
- Updated stale Web identity-schema test assertion from 1.2.1 to existing schema 1.5.0; distribution suite 96/96 PASS. No production code/runtime deploy.
- P7.4 status: CURRENT_PARITY_PASS / HISTORICAL_TELEGRAM_OUTCOME_UNCERTAIN_BLOCKER.

---

## 2026-10-31 — P7.3 negative/safety regression

- 123/123 primary safety checks PASS: 61 core identity/risk/Runner, 50 airgap/delivery/Web, 12 Telegram broker; critical spotlight 15/15 PASS.
- Verified exact-MCID/GID fail-close, future/stale evidence rejection, duplicate/symbol-only protections, anti-chase, TP1 net floor, immutable/hash/authority, Runner non-decreasing protection/max-hold, same-message ownership and Web unverified-plan suppression.
- Production snapshot: M21 sole owner, PAPER active9/duplicates0/errors0/PAPER_ONLY, Telegram duplicate owners0, Web FRESH/read-only, bottrade-execute inactive/process0.
- Natural fail-closed evidence: M19 drift-rebase waits and PAPER `EXECUTION_TP1_CONSUMED` rejections with no canonical-plan mutation.
- Repaired one stale Web safety test harness to define the existing active-position helper; no production code/runtime deploy.

---

## 2026-10-31 — P7.2 cross-lane regression and stale fixture alignment

- Verified FAST 15m/5m/1m, MEDIUM 4h/1h/15m and SWING 1w/1d/4h contracts against current source and exact e82d runtime constants.
- Verified Runner lane rules: FAST 5m/4h, MEDIUM 1h/no-overnight, SWING 4h + 1d guard/30d.
- Cross-lane core regression 204/204 PASS; critical contract spotlight 10/10 PASS.
- Repaired only the S4 MEDIUM/SWING admission test fixture to include causal structural resistance now mandatory under P4/P5 target construction. No production trading code/runtime changed.
- Natural history: FAST289/MEDIUM11/SWING0 READY; FAST275/MEDIUM9/SWING0 PAPER. SWING production remains NATURAL_PENDING.
- Recorded unrelated Web test drift: old literal `Open PAPER Positions` no longer matches approved Indonesian heading from #1802. No Web owner change in P7.2.

---

## 2026-10-31 — Runner V2 Session 2 Telegram/Web parity production-verified

- Scope remained presentation/distribution only; 60/20/20 Runner core, M21 READY authority, M22 PAPER decisions and BE/LIVE boundaries were not changed.
- Telegram PR #1797 merged as `e82dba912c4107e4db8b9bac3881c5035c913a5d`. Existing Signal Dev renderer now presents READY 60/20/20 allocation, PARTIAL_TP1_60 remaining 40%, RUNNER_ACTIVE_20 producer-owned protection/source/TF/deadline, and CLOSED_RUNNER human-readable exit reason/price/time/final allocation. `PRESENTATION_REVISION=RUNNER_V2_PARITY_20261031` refreshes current broker-owned active cards once without changing the existing cutover model.
- Runner protection/deadline/close fields were added to the existing material lifecycle signature, so a fresh structural ratchet causes `editMessageText` on the same message ID. Tests prove SEND -> EDIT activation -> EDIT ratchet with one message ID.
- QA: 77/77 focused PAPER/Telegram/P6/Web-history tests PASS; exact release replay across current production signals PASS and all text remained <=4096 chars. Deployed renderer lane checks: FAST 5M/4h; MEDIUM 1H/no overnight; SWING 4H + 1D guard/30d.
- Telegram production cutover updated existing BS/PAPER pins to exact `e82dba912c4107e4db8b9bac3881c5035c913a5d`. Five existing broker-owned active mappings retained IDs TLM 19841, ROBO 19829, BIO 19830, SOPH 19832, PENDLE 19842; mapping count remained 887 -> 887 and lifecycle journal recorded `EDIT_SIGNAL_DEV` for each. PAPER remained schema4.1.0, lifecycle errors0, PAPER_ONLY, no LIVE/BE mutation; notifier active/running, NRestarts0.
- Web root cause was two-stage. PR #1795 already projected `runner_closed_at -> CLOSED_RUNNER`. Stable production then proved old observation-terminal logic omitted producer state `RUNNER_CLOSED`, causing eight closed runners to inflate active count and fail `CONSUMER_SNAPSHOT_IN_PROGRESS`. PR #1798 merged `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`, adding that existing producer state to the Web terminal set; 15/15 Web tests PASS.
- Actual frozen Web snapshot after #1798 completed in 0.76s: producer/projected 278/278, active_signals16, open_positions6, UI FRESH. Deployed Web release `presentation/releases/runner-v2-parity-2c9ca009-20261031`; final `/api/v3/live-root` HTTP200/FRESH, canonical_ready_count298, open_positions6, rotation_candidates10.
- Exact BS/PAPER release cycle on e82d started 02:11:16 CET and finished systemd SUCCESS at 02:18:51 CET, wall 7m34.813s. Both original timers active afterward. Backup `/mnt/spot/backup/runner-v2-presentation-e82dba91-20261031T005853Z`.
- A future natural RUNNER_ACTIVE protection-ratchet Telegram event is `NATURAL_PENDING`; implementation/deployment is still PASS because causal tests, real presentation refresh, actual close replay and current runtime safety all passed. **Runner V2 core + distribution = PASS_DEPLOY_VERIFIED.** P7/S13 remains separate.

---

## 2026-10-31 — P5-B Runner V2 core deployed; Web/Telegram parity remains open

- Root cause: the existing 60/20/20 Runner continued to use the entry-era structural invalidation indefinitely after TP2 and had no lane maximum hold.
- PR #1794 merged `7c84e05c132cfeb35cf2680918d16299f86ae20c`. M20/M21/M22 existing owners only: `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2`; TP2 floor, fresh post-TP2 causal structure only, monotonic LONG protection; FAST 5m/4h, MEDIUM 1h/same-WIB-day, SWING 4h + 1D guard/30d. Allocation remains 60/20/20 and TP3+ remain objectives only.
- QA: 115/115 targeted PASS; 143/143 connected M20/M21/M22/Runner/READY/lane/P6/history PASS. Official Binance Spot docs rechecked: /api/v3/klines supports 5m, 1h, 4h, 1d and returns explicit close time; no order endpoint added.
- Immutable release staged and then activated by updating the two existing BS/PAPER pin files only. Backup: `/mnt/spot/backup/master-v3-p5b-runner-v2-7c84e05c-20261031T001928Z` (110M). No new service/timer/database/authority.
- First V2 PAPER cycle SUCCESS/0. Seven legacy FAST runners, all already beyond 4h, migrated to `CLOSED_RUNNER` with `RUNNER_MAX_HOLD_EXPIRED`; each realized=1.0, remaining=0.0, plan hash/TP history/initial invalidation unchanged. Close bar 00:18Z was the first unprocessed bar after old observed_at 00:17Z.
- PAPER schema 4.1.0: lifecycle errors 0, PAPER_ONLY, live_order_change=false, BE mutation=false. Existing Telegram message IDs for all seven were EDITed, not replaced; detailed Runner Telegram presentation is deferred to Session 2.
- First full BS cycle on exact release SUCCESS/0. M20 schema 2.1.0 and M21 schema 3.1.0 emitted V2 plans; RLCUSDT FAST became CANONICAL_READY with plan hash `67da06bbc8b56afd82829d6a6b09fcc9b3311df350eff35a4d834fafa109fb41`, Runner TF 5m and max hold 14400s.
- Required downstream compatibility defect found: old Web P6 projection did not consume `runner_closed_at`, which would map persisted CLOSED_RUNNER back to RUNNER_ACTIVE_20. PR #1795 merged `2beed174dc149486df33692f6d303b24a2201469`, 14/14 tests PASS and actual SHELL replay projects CLOSED_RUNNER correctly. Two production Web cutover attempts were rolled back because acceptance stayed 503/UNAVAILABLE during canonical snapshot/cold-start; active Web remains `master-v3-p6-71aff916-20261030` at session cutoff.
- Session disposition: **Runner Core PASS_DEPLOY_VERIFIED; overall Runner+distribution work PARTIAL until Session 2 Web/Telegram parity is deployed and verified.**

---

## 2026-10-31 — Architecture audit / documentation refresh for Master V3 P1–P6

- Documentation only. Baseline Git main `d153a4a3748ea3452b628206cbb3e469a3afdc36`, VPS SentinelX non-secret read 2026-10-30T22:33:26Z. Exact immutable production BS/PAPER release `54085c49d215f78fc253cf1271556c59698bc2a3`, Web `master-v3-p6-71aff916-20261030`; no deployment of source, root change, service restart or change to PAPER/Telegram/BE/LIVE.
- Updated present system truth: canonical SWING 1W bias/1D confirm/4H fresh trigger after P1; FAST 1m remains OBS-only P2 insufficient evidence; QIN research-only multi-lane diagnostic P3 but single selected owner/READY; PAPER net>=1% TP1 after 0.1% BUY+0.1% SELL fees P4, overwriting prior superseded 4% gross/2R assertions; M20 first net-valid structural TP1, higher structural TP2+ uncapped P5-A; 60% TP1/20% TP2/20% runner P5-B for new plans, historical FULL_TP1 unchanged; Web P6 partial/runner capital-active and exact SHELL Telegram parity.
- Latest Macro Web frozen pre-release direction/range and independent accuracy; no retroactive W44 forecast creation; W44 baseline still PARTIAL.
- Runtime caveats: BS service activating during sample, Web 200/UPDATING with Primary4 4/4, Sonar FRESH, Rotation UI STALE, Macro PARTIAL, BE disconnected. Cumulative 284 READY count not live orders. VPS checkout detached/dirty 6 historical documentation paths; do not silently force synchronize or broaden root permissions.
- Historical status at this checkpoint: P7/S13 final regression was still pending here. **Superseded by P7.5 acceptance and P7.6 closeout**; preserve `PASS_DEPLOY_VERIFIED` vs `NATURAL_PENDING` separation. Library new snapshot `/BOTTRADE-SPOT/Arsitektur-2026-10-31`. No hard freeze exception.

---

## 2026-10-30 — Master Plan V3 P6 Telegram/Web/PAPER parity closed

- Proven Web presentation defect after P5-B: producer PAPER states `PARTIAL_TP1_60` / `RUNNER_ACTIVE_20` caused old Web projection to fail `PAPER_ECONOMIC_STATE_MISMATCH` and OPEN-only logic misclassified residual exposure.
- Web now treats OPEN / partial-TP1 / runner-20 as economic-capital-active and keeps them out of post-exit observation monitoring.
- Web projects producer-owned normalized PAPER accounting and consumes persisted `TP1_NET_OK` instead of re-deriving the superseded 4%/2R rule.
- Browser duplicate-entry/actionability/current-position guards now preserve partial/runner capital ownership; cache-buster updated.
- Telegram required no source change: natural SHELL `BS#900001051` used one message ID 19762 for SEND then TP1/TP2/TP3 EDIT updates.
- Exact SHELL parity across M21/PAPER/Telegram/Web PASS for identity, plan hash, lane, entry, SL, target ladder, decision timestamp, public ID and runner state.
- 63/63 focused P6 positive/negative tests PASS.
- PR #1791 merged SHA `71aff9167fe6e001ac9aaab2da71abb9f24520f5`.
- Web-only immutable release `presentation/releases/master-v3-p6-71aff916-20261030`; only `fresh-rotation-web.service` restarted. BS/PAPER remain `54085c49d...`.
- Runtime Web replay FRESH with SHELL `RUNNER_ACTIVE_20`, remaining 20%, NET TP1 qualified, not observation.
- P6 CLOSED. Next: P7 S13 full regression / production acceptance.

---

## 2026-10-30 — Master Plan V3 P5-B 60/20/runner20 naturally verified

- Promoted existing `STANDARD_60_20_20_REFERENCE_V1` for new plans as 60% TP1, 20% TP2, 20% runner, all fractions relative to original fill.
- Runner activates after TP2; TP3+ remain structural objectives/observations and do not consume runner inventory.
- Runner exits only on existing structural invalidation; auto trailing/BE remain disabled and stop widening forbidden.
- PAPER schema 4.0.0 records normalized original-fill accounting with fee-aware per-leg contribution, realized fraction, remaining fraction, and runner unrealized contribution.
- Natural SHELLUSDT `BSP-57916ab8c175a344cdf9d232` reached TP1 -> `PARTIAL_TP1_60`, TP2 -> `RUNNER_ACTIVE_20`, then TP3 while the 20% runner remained active.
- Natural SHELL snapshot: 80% realized, 20% runner, realized contribution +1.168719212%, runner contribution +0.542339901%, economic contribution +1.711059113%.
- 122/122 focused regression PASS, including structural invalidation closing residual 20%/40% correctly and duplicate-owner prevention.
- PR #1787 / production release `54085c49d215f78fc253cf1271556c59698bc2a3`.
- P5-A and P5-B are both CLOSED; P5 overall CLOSED. Next: P6 presentation parity.

---

## 2026-10-30 — Master Plan V3 P5-A M20 net-valid structural TP1

- M20 no longer promotes the nearest structural resistance automatically when it is economically too close.
- After causal validation and Binance tick flooring, the first structural line with NET TP1 >=1.0% after BUY 0.10% + SELL 0.10% fee baseline becomes TP1.
- Lower real structural lines remain preserved as skipped evidence; higher real lines remain TP2+ with no percentage/count cap.
- If no real structural line meets the net floor, M20 returns WAIT_TARGET_ECONOMICS and does not fabricate a farther target.
- FULL_TP1_V1 remains unchanged; exit/capture policy is deferred to P5-B.
- 144 expanded source tests and 95 immutable BS candidate tests PASS.
- PR #1785 merged/deployed exact BS release `c3d1d7063e0b3b799445c2bd6502b131a1ac738a`.
- Natural QNTUSDT exact Generation had all three 5m resistance lines below net 1% and correctly returned WAIT_TARGET_ECONOMICS.
- P5-A CLOSED; P5 overall remains PARTIAL pending exit/capture audit.

---

## 2026-10-30 — P4 corrected to TP1 NET 1% after two market fees

- Corrected the interim P4 rule: TP1 is not a fixed gross 4% target and TP1 R:R is not universally required to be >=2R.
- M22 PAPER now requires **NET TP1 >=1.0%** after the existing market BUY 0.10% + market SELL 0.10% fee baseline, while retaining <3% positive entry drift, structural stop and consumed-target protection.
- M22 does not move targets. M20/M21 structural lines stay immutable; selecting a later structural line as TP1 when the nearest line is net<1% is deferred to P5.
- Corrected replay: DODO-good/NIL/WLD/TRX PASS; DODO-low/BMT/SYN-low reject NET; stale DODO/SYN/LSK remain rejected by anti-chase and/or NET.
- PAPER schema 3.0.0 adds net TP1 and fee telemetry; RR remains observation only.
- 191/191 connected tests and 191/191 immutable candidate tests PASS.
- PR #1783 merged and deployed exact PAPER release `25522a7fa91209ecb8740b861935d0184b14f31f`.
- First scheduled cycle SUCCESS/0 with net floor 1%, fee rates 0.001/0.001, gross/RR hard gates disabled.

---

## 2026-10-30 — Master Plan V3 P4 final executable entry economics deployed

- Proven harmful PAPER admission: natural TRX READY was admitted at +2.3918% drift while only 1.2236% remained to TP1 and effective R:R had fallen to 0.2135R.
- M22 PAPER now requires remaining TP1 edge >=4%, effective R:R >=2R, existing positive entry drift <3%, stop not breached and TP1 not consumed.
- Admission records explicit ENTRY_DISTANCE_OK, TP1_EDGE_OK, EFFECTIVE_RR_OK, ANTI_CHASE_OK, CURRENT_RESISTANCE_OK plus resistance room and slippage/drift allowance.
- Binance Spot ask is explicitly preferred as executable BUY reference; lastPrice is fallback only.
- DODO-good remains PASS; WLD/TRX/BMT/NIL/low-edge SYN-DODO reject; stale DODO/SYN/LSK reject.
- M21 plan remains immutable: no re-anchor, stop widening or TP movement.
- Connected regression 190/190 PASS; immutable candidate 190/190 PASS.
- PR #1781 merged/deployed exact PAPER release `2f65f75d4c01bafd979f0614ccb056edf5830b6b`; first scheduled PAPER cycle schema 2.0.0 SUCCESS/0.
- P4 CLOSED. Next: P5 M20 Target / Exit Quality.

---

## 2026-10-30 — Master Plan V3 P3 Lane Independence closed at bounded scope

- Natural post-deploy TRX receipt persisted simultaneous MEDIUM and SWING pre-arbitration native diagnostics; MEDIUM 4H/1H PASS and SWING 1D confirmation PASS, with no authority/mutation.
- Existing downstream identity model cannot represent simultaneous full lane qualification: Parent Thesis and Timing are Opportunity-singleton, M19 keys evidence by OID+GID, M20 rejects duplicate Opportunity, and M21 rejects duplicate OID+GID plans.
- 134 downstream owner regressions PASS.
- P3 bounded acceptance is complete: causal lane evidence is preserved before arbitration and M21 remains sole READY authority.
- Full parallel FAST/MEDIUM/SWING downstream qualification is NO-GO under hard freeze; no new lifecycle, M19/M20/M21 path or READY authority is created.
- No source/deploy change in Session 2. Production remains exact release `9024044a6b0bba7f1ab0f45f88d38db05f2230eb`.
- Next Master Plan issue: P4 Final Executable Entry Economics.

---

## 2026-10-30 — Master Plan V3 P3 pre-arbitration Lane diagnostics

- Audited QIN multi-lane collisions: FAST+MEDIUM 388 events/100 exact pairs; FAST+MEDIUM+SWING 136/68; MEDIUM+SWING 122/86; no FAST+SWING-only event observed.
- Proved source-order suppression: global Arbitrator-V2 ran before native-lane compatibility, so non-winning hypotheses did not receive native verdicts.
- Current TRXUSDT exact Generation was globally FAST while the same native packet independently passed MEDIUM 4H/1H and SWING 1D confirmation.
- PR #1778 adds research-only pre-arbitration native verdict diagnostics inside existing QIN; global canonical owner remains unchanged and SWING 1W/4H downstream roles are not fabricated.
- 200/200 source tests and 200/200 immutable candidate tests PASS.
- Deployed exact release 9024044a6b0bba7f1ab0f45f88d38db05f2230eb; first natural one-shot SUCCESS/0; BS/PAPER timers active.
- P3 remains PARTIAL: full independent downstream lane qualification is not yet proven feasible without duplicating ownership.

---

## 2026-10-30 — Master Plan V3 P2 FAST 1M promotion review blocked

- Completed exact causal P2 replay for FAST 15M bias -> 5M confirmation -> 1M trigger using existing M19/M18 identities and the deployed closed-1M observer.
- Of seven rows with valid existing 15M/5M parents, the exact 1M observer trigger appeared in only three; every trigger was later/more expensive than the M19 anchor (+0.5983%, +0.4409%, +0.3650%). BMT/NIL/HUMA had no trigger in the same confirmed-5M child window.
- OSMO produced a raw 1M breakout while still blocked by active resistance, confirming that 1M cannot be independent entry authority. TREE/HAEDAL invalid 5M and DODO/LSK chase controls remain protected.
- Focused regressions: 76 PASS. No source/runtime change or deployment.
- P2 status: **BLOCKED / EVIDENCE INSUFFICIENT FOR CANONICAL 1M PROMOTION**. Existing FAST 1M observer remains observation-only.

---

## 2026-10-30 — P1.3 SWING canonical 1W/1D/4H role reconciliation deployed

- Master Plan V3 P1 SWING contract is production-reconciled: **1W Bias/Regime → 1D closed-candle Confirmation → 4H Entry Trigger**. SWING no longer waits for every timeframe to turn bullish.
- Bearish 1W is permitted for LONG when fresh downside continuation has stopped; an intact bullish HH/HL 1W is explicit **TREND_REINFORCEMENT**, not an entry shortcut.
- SWING 15M/5M is no longer canonical timing authority; MEDIUM remains unchanged. 1W is not an economic stop; 4H→1D thesis invalidation, 5% SWING risk cap, resistance, anti-chase, BTC/USDT.D/RS and target/exit protections remain.
- BTC 16–18 Aug 2026 causal replay validates bearish-1W transition → 1D confirmation → 4H trigger. GTC replay validates trend reinforcement and preserves the 13.8826% > 5% structural-risk veto.
- PR #1775 merged/deployed exact SHA `05bd1565f3cbe8c60abf63186bb6c53ee545eb1d`; candidate and connected regression **225 PASS**. First natural new-release Unified BS cycle QIN/M19/timing PASS/0 and full systemd success/0; no exact SWING occurred, so new natural SWING evidence is non-blocking `NATURAL_PENDING`.
- P1.1/P1.2/P1.3 are closed; P1 Decision Gate is **PASS_DEPLOY_VERIFIED**. Next Master Plan issue is P2; no P2 code is part of this release.

---

## 2026-10-30 — Arsitektur terkini + klarifikasi completion gate AI agent

- Documentation-only: audited Git main at `5f2b7c9a1d8dd4527ca5623599211c0d0ebce34e` and non-secret production VPS, synced existing AGENTS, canonical change control, architecture, M01–M40 runbook and runtime inventory; preserved previous historical snapshots.
- Effective BS `53cc0a33aa5aaa225c7cf01ba2945f20031a0207`; PAPER `3ccb559b8dd3fe2dde2859841225300392c1115e`; Web `web-macro-m2-t0-9d123b52-20261027`. FAST 1m=ON observational; SWING 1W=ON observational; BE disconnected. Source-status/freshness separately audited; no source/runtime mutation in this change.
- Latest owner deltas: M19/PAPER anti-chase R1 >=3%, M18 causal current-retest bridge R2, M13 HUMA recovery, M9C forecast-first pre-T0 directional guard, QIN/M19 single exact weekly fetch and 1W/1D/4H OBS ONLY reference, PR #1773 P1.1 GTC natural prior receipt CLOSED and P1.2 causal historical replay CLOSED; P1.3 SWING canonical contract remains OPEN.
- Clarified **PASS_DEPLOY_VERIFIED** requires issue repair, relevant historical/current causal negative regression, exact prod SHA deploy, current real VPS install/function/safety/rollback acceptance, and Git docs. Distinct **NATURAL_PENDING** applies only to not-yet-occurred market/outcome event, without blocking independent work or requiring invented shadow/services; mandatory LIVE/order safety gates remain strict BLOCKED if unmet. TEST-only is not a deploy PASS.
- New Library six-part archive: `/BOTTRADE-SPOT/Arsitektur-2026-10-30`. No new service/timer, source code, request, order, unit restart, BE/PAPER authority, or legacy ledger modifications.

---

## 2026-10-28 — ISSUE-HUMA M13 recovery → Generation repair accepted

- Fixed the HUMA reachability defect in existing M13: the 3% thesis-risk research ceiling no longer keeps WAIT_RETEST_CANDIDATE terminal after causal S4 resistance, S5 execution-readiness and closed-bar S6 momentum/flow have all recovered with micro guard CLEAR.
- Added M13_RECOVERY_TO_GENERATION_V1; M13 schema is 1.6.0. M14 remains the sole Generation owner and still requires existing fresh-5M requalification/anti-chase.
- Exact deployed HUMA replay: 10:10Z now opens UG-1567e3dcff47cdf54ddd at origin 0.0264; 09:25 active-resistance and 12:00 15M-LL controls remain generation_seq=0.
- Targeted tests: 63 PASS + 115 PASS; compile PASS; immutable release tracked-byte parity 3500/3500.
- Deployed SHA eca183a9ba8f452f1cfba94a38641cb1c550a4ac; first natural M13 1.6.0 cycle completed successfully through M21 with no new canonical plan candidate and live_order_change=false.
- Current natural HUMA remained correctly blocked by incomplete 5M reclaim and active resistance. PAPER/BE/LIVE code and authority were unchanged.
- ISSUE-HUMA status: PRODUCTION_ACCEPTED.

## 2026-10-28 — R2 M18 production acceptance

- Production accepted merge `455d8a3ad899ccc9a33d7e400de30ca4846cece9` for Unified BS.
- First natural M18 1.7.0 cycle produced one bridge-pass ALT candidate while preserving frozen entry 0.0066; QIN blocked it on `OPPOSED_4H`, M19 remained `WAIT_LANE_EVIDENCE`, and M21 created no new READY.
- Unified BS timer remained active/enabled; no in-flight cycle was killed during cutover.
- PAPER stayed on the R1 binary and has no record of the exact ALT bridge signal.
- R2 status: `DEPLOYED / ACCEPTED`.

## 2026-10-28 — Entry Quality R2 M18 adaptive current-admission repair

- Fixed a Phase-5 reachability defect for already-active Generations: M18 no longer treats generic M13 `WAIT_RETEST_CANDIDATE` as terminal when current causal S4 resistance, S5 execution-readiness and S6 closed-bar momentum/flow all independently pass with micro guard CLEAR.
- Added `M18_ADAPTIVE_CURRENT_ADMISSION_BRIDGE_V1`; bridged candidates retain the immutable Generation origin and frozen invalidation geometry and still require QIN/M19.
- Preserved no-Generation waits, DEEPER/non-CLEAR micro blocks, anti-chase/rebase, downstream Lane/S/R/structure/momentum gates and R1 >=3% current/frozen drift protection.
- HUMA #17/#18/#19, OSMO, TREE, HAEDAL and ANIME point-in-time controls remained blocked for their actual structural/resistance reasons.
- Targeted M13→M21 regression: 191 PASS. Frozen 66-row production replay changed exactly one eligible active-Generation row (SOLV), retaining frozen entry 0.00494.
- Existing M18 owner only; no new module/service/timer/READY owner/BE/LIVE authority.



## 2026-10-28 — Entry Quality R1 executable anti-chase repair

- Fixed the active-generation anti-chase evaluability gap: M19 now fails closed when current observed price is >= the existing Phase-4 3% rebase boundary above the immutable frozen entry, returning `WAIT_ANTI_CHASE / EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED`.
- Added missing-drift fail-closed behavior; no active frozen plan may qualify by silently carrying `anti_chase=NOT_EVALUATED`.
- Signal Dev PAPER independently enforces the same 3% stale-entry/rebase ceiling at current admission/fill price and records planned-vs-effective edge/risk/R:R degradation.
- Preserved current dynamic structural-target policy: no global 4% edge or 2R execution floor was restored; consumed TP1 and breached invalidation retain precedence.
- Exact persisted replay: DODO/SYN/LSK stale fills now reject; MTL and earlier DODO below 3% remain eligible.
- Targeted regressions: 168 PASS + 81 PASS; compile PASS.
- Existing owners only; no new service, timer, runtime module, READY owner, BE or LIVE path.
- PR #1744 merged as `3ccb559b8dd3fe2dde2859841225300392c1115e`; exact Git tree staged under `/opt/bottrade-spot/releases/3ccb559b8dd3fe2dde2859841225300392c1115e` and both existing Unified BS and Signal Dev PAPER release pins moved to it without killing the active BS cycle.
- Natural acceptance PASS: M19 schema 1.12.0 at 2026-10-28T00:27:21.033571Z, M21 schema 2.7.0 with `live_order_change=false`, PAPER schema 1.7.0 with service Result=success; BS/PAPER timers active/enabled.
## 2026-10-27 — Web private mutation password prompt repair
- Fixed public Web mutation controls that could return Authentication required without presenting a password input.
- Added shared 401 -> private-login -> one-time retry flow for Focused Position Add/Edit/Stop, Custom Signal focused-link, root alert arm, and Candidate Workspace manual-alert mutations.
- Password remains transient in the browser input and is never stored in localStorage/sessionStorage; the existing VPS-only verifier, HttpOnly signed session cookie, rate limiting, and middleware authorization boundary are unchanged.
- Presentation-only repair: no Discovery/Strategy/READY/PAPER/Telegram/BE/Binance-order/live-order authority change.
- Runbook: docs/operations/SPOT_V4_WEB_PRIVATE_MUTATION_AUTH_UI_20261027.md.
- Production: PR #1714 merged at c2081e4479759d02038043ef4a9de6a268a3bd28 and deployed as immutable Web release web-private-auth-ui-c2081e44-20261027; health/root/candidate asset checks PASS and unauthenticated mutation remains HTTP 401.
- VPS receipt: /home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-private-auth-ui-c2081e44-20261027-receipt.json; final verdict PASS_CONTROLLED_DEPLOY.

## 2026-10-26 — Architecture currency verification and W44 operator partial temporal correction
- Audited Git main `10c7958ded6f57ed1080de3cb87126eb3e474248`, latest 25-Oct architecture/Library snapshot and current read-only VPS. No new trading components or authority changes after the merged repair families; PR #1651 synchronizes checkout only.
- Current effective BS release `b4f0305`; BS timer active/enabled (prior inactive observation historical), Web `web-btc-route-projection-884a5802-20261025`, M37 0/4/no weak padding. End-to-end <=300s heavy cadence still not proven.
- New W44 operator `MW-2026-W44-OPERATOR-PARTIAL-v1` is FROZEN/current in M09 and Macro Web, 26-Oct Macro Daily PUBLISHED; source_complete=false, LOW confidence; not evidence that original full-source M9B WAIT_SOURCE became PASS.
- Current unresolved evidence: M30 Early Evidence Bridge permission error despite fresh External Intel collector; M27 ETF Reaction/Institutional Flow failed and holdings partial; Capital Rotation UI stale. Micro and Sonar latest writer oneshots success.
- Added `docs/operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md`. Documentation only, no code/unit/network/ACL/trading changes.

## 2026-10-25 — W44 primary-calendar + single-survey preflight: WAIT_SOURCE
- Existing original-source M9B dry run expanded read-only W44 event subset from 10 to **16** (Fed/BEA/Census + NY Fed, BLS and Conference Board schedule observations; not a verified full week).
- Used **one** Oct23 Dow Jones/WSJ poll: **13 metrics covering 7/16 events**, preserving each sample count, metric units, and source identity, with no averaging across conflicting providers and no fabricated actual/consensus for uncovered event windows.
- Existing CLI rehearsal `MWSP-bdc9e9c06ac899ea2855a370`: calendar/consensus/macro-cluster still PARTIAL, full M9B **WAIT_SOURCE** (cross-market, weekend inventory, consensus, macro cluster); **104 tests PASS**. No source packet/M1 publication, new service, G1B, READY/PAPER/BE/LIVE change.
- Detailed evidence in `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

## 2026-10-25 — W44 calendar and consensus evidence preflight: partial sources, WAIT_SOURCE
- Existing official BEA/Census/Fed schedule adapters were run directly and read-only for W44: 2 BEA, 5 Census, 0 FOMC minutes, 7 distinct discovered events; separately checked Fed meeting/press and BLS ECI official schedule, making a 10-event research subset (NOT full approval). Consumer Confidence / Claims / Treasury / other events still require review.
- Public Oct23 Dow Jones/WSJ, TD Economics and other calendar consensus expectations differ (e.g. durable goods 1.2/1.4/1.8%, Q3 GDP 3.2 vs 3.0); no provider picked as canonical and no forecast labeled actual. Draft FOMC and GDP/PCE clusters explicitly PARTIAL.
- Existing M9B read-only CLI accepted ten partial events plus partial consensus/macro clusters; gate remained **WAIT_SOURCE** due cross-market, calendar inventory and incomplete reasoning-core families. **104 tests PASS**. No W44 M1 publication, G1B, READY/PAPER/BE/LIVE change.
- Full source/QA details: `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

## 2026-10-25 — W44 FRED historical source refresh: production PASS, cross-market still WAIT_SOURCE
- Existing `spot-v4-fred-daily-v1.service` run succeeded at 02:13:39 UTC, timer retained active/enabled; root-only 344KB cache backup/isolated restore PASS.
- Four official FRED series retrieved; new cache hash `48b8cda9a49a077f596dc3c2201ec579f0b2c08b9d6b7678e2c6e805a355b959`; latest rate observation *still Oct22*, which is also what FRED publicly reports with next release Oct26. Retrieval refresh is not new observation.
- 42 targeted FRED/Treasury/rate-identity regression tests PASS. M9B historical COMPLETE, but true comparable intraday US2Y/US10Y and ICE DXY absent; M9B `WAIT_SOURCE`, W44 M1 NOT_PUBLISHED, trading authority unchanged.
- Root-only backup `/opt/bottrade-spot/rollback/w44-fred-existing-cache-refresh-20261025`; detailed evidence: `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

## 2026-10-25 — W44 Weekly Macro existing-source preflight: WAIT_SOURCE, no M1 publication
- Read Library SOP Weekly Macro BTC **v1.4** and tested the original existing M9B runner with pre-existing root-only FRED cache + original BTC Spot/Futures collector. Focused M9B regression **66 PASS**.
- Eight Oct 27–30 official calendar times in WIB checked from Fed, BEA, Census, NY Fed and BLS, marked SUBSET/PARTIAL (no operator full-inventory approval, no reliable consensus-as-of).
- Existing live M9B read-only preview yielded BTC current/flow COMPLETE, FRED historic COMPLETE, BTC technical PARTIAL (forming candles), calendar PARTIAL and **WAIT_SOURCE**: missing true cross-market/DXY, complete weekend event inventory, macro cluster and consensus/nowcast. W44 M1 remains NOT_PUBLISHED; W43 active pointer hash unaffected; no auto-publish, G1B, READY/PAPER/BE/LIVE mutation.
- Technical receipt and source links: `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`. No production code/service changes.

## 2026-10-25 — ETF BTC holdings total: PARTIAL by verified issuer coverage (BLOCKED)
- Existing `spot-v4-etf-btc-holdings-v1` producer/timer ran successfully and refreshed source as of 2026-10-25T00:50:02Z; Web API returns `etf_btc_holdings.status=PARTIAL`, not an operational fetch failure.
- Verified coverage is **6 of 12** US-listed spot BTC ETF tickers: IBIT, FBTC, GBTC, BTC, BITB, ARKB. Missing validated tickers: BRRR, BTCO, BTCW, EZBC, HODL, MSBT. Valid issuer dates are **mixed** (2026-10-22 to 2026-10-23); IBIT/ARKB match available crosschecks while other issuers have no same-date crosscheck or differing source date. Existing `TOTAL_UNAVAILABLE_INCOMPLETE_OR_MIXED_DATES` gate is working as designed.
- **BLOCKED** on complete same-date primary issuer-derived holdings; no summed total BTC, false ETF aggregate, invented missing issuer values, change to data-validity threshold, or production code mutation. USD fund flows remain a different unit/source; ETF Reaction still uses last source trade date 22 Oct. READY/PAPER/BE/LIVE authority remains `NONE`.
- Keep existing timer/publisher and explicit `PARTIAL` UI until all original approved 12 issuer holdings are available on a common date with source validation. Recheck in a later source cycle.

## 2026-10-25 — Weekend W43 review → W44 preview: stale source is real, no false refresh (BLOCKED)
- Existing weekend evidence was last independently reviewed/published `2026-10-24T09:27:47.537Z`, baseline `MW-2026-W43-PRE_RELEASE-OPERATOR-v2`, 23 Oct US cash-market close, 22 Oct verified ETF flow and BTC spot observed no later than that 24 Oct timestamp. Web `macro_weekend_update.status=STALE`, `reason=BTC_PRICE_SNAPSHOT_OVER_4H` follows the existing freshness gate correctly.
- Current `scripts/spot_v4_macro_weekend_snapshot_v1.py` consumes a separately reviewed offline W43/W44 packet; it **does not** fetch market data. Reusing the same old `docs/research/w43_w44_weekend_macro_preview_20261024.json` while replacing `created_at_utc` or `observation_not_after_utc` would **misstate source freshness**, so no such mutation was made. No new reviewed input was found in the runtime research tree.
- W44 (26 Oct–1 Nov) is only a `PREVIEW`; no official W44 M1 baseline in `baselines/` or `inbox/` as of 25 Oct check. `SPOT_V4_MACRO_WEEKLY_AUTO=false` and `SPOT_V4_MACRO_AUTO_PUBLISH=false` are intentional owner guards. Do not represent W43 path or W44 preview as a freshly published, frozen W44 forecast, and do not turn on automation without explicit approved source and change authority.
- **BLOCKED:** a newly reviewed, accurately timestamped W43/W44 packet with source provenance/price confirmation is required to publish a fresh weekend evidence version through existing code. Continue showing `STALE` rather than inventing live BTC or backdating price. Does not affect Macro Daily (25 Oct PUBLISHED) or Unified BS M4 W43 (AVAILABLE). No READY/PAPER/BE/LIVE mutation.

## 2026-10-25 — ETF→BTC Reaction native research and timer recovery: production PASS
- Existing service G1B HOLD drop-in was backed up and removed, restoring its pre-existing public BTC price reader; original timer is active/enabled (next natural poll 08:30 WIB).
- 8 targeted tests PASS, controlled oneshot `Result=success` on 25 Oct 01:12:56 UTC. Web API `etf_btc_reaction=AVAILABLE`, source trade date remains 22 Oct, fresh research computed time 25 Oct, all decision effects `NONE`. **No Sunday ETF market data fabricated.**
- Rollback state/drop-in saved root-only at `/opt/bottrade-spot/rollback/etf-btc-reaction-native-recovery-20261025`. Institutional Farside completeness remains a separate issue. Details: `docs/SPOT_V4_ETF_BTC_REACTION_V1_20261023.md`.

## 2026-10-25 — Existing BTC vs Wall Street research timer restored: PRODUCTION PASS
- **Defect:** existing `spot-v4-btc-wallstreet-session-v1.timer` was `enabled/inactive` since 23 Oct 23:56:44 CEST; API reported `STALE/RESEARCH_POLL_OVERDUE`, last US cash session 22 Oct. Its service had the same previously installed `97-g1b-macro-independent-binance-rest-hold-20261024.conf` overriding the original native import and injecting Binance REST HOLD.
- **One-issue existing-only repair:** backed up and removed solely this unit's named legacy HOLD drop-in, restored its original `PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app` and existing `spot_v4_web/btc_wallstreet_session_v1.py`; no new service, timer, network source, proxy, G1B dependency, or trading authority. Original Yahoo 5m indices and Binance Spot BTC 5m reader retained with source checks. Existing timer restarted without modifying its original `OnCalendar`.
- **Tests / evidence:** eight targeted Wall Street module tests PASS under original native application; effective unit validated; manual existing oneshot 2026-10-25T01:10:28Z finished `Result=success`, exit 0. Immutable/hash-verified evidence pointer updated to last legitimately completed US cash session `2026-10-23`, not an invented Sunday equity session. Existing Web `GET /api/v3/macro-roadmap` HTTP 200, `btc_wallstreet_session.status=AVAILABLE`, `us_session_date=2026-10-23`, `decision_authority=NONE`. Timer `active/enabled`, next trigger 2026-10-25 06:15 CET (12:15 WIB); next natural run not yet independently verified.
- **Rollback:** root-only original named unit drop-in/config and research pointer/state under `/opt/bottrade-spot/rollback/wallstreet-native-recovery-20261025`; restore only targeted drop-in on failure after writer drain and daemon-reload; do not overwrite a newer verified session snapshot or alter READY/PAPER/BE/LIVE. This is a research observation of latest **completed** market session, not new market trading data over weekend.
- **Separate issues unchanged:** ETF Reaction timer, Farside institutional source failures, Macro M3 reaction source coverage, W44 weekly source completeness.

## 2026-10-25 — Macro Daily 07 WIB original-source recovery: production PASS
- Root cause: effective legacy G1B HOLD drop-in replaced original native Macro Daily importer, failing 25 Oct 07:02 WIB with `G1B_RESEARCH_BINANCE_DIRECT_HOLD`.
- Scope: backed up/removed only the named Macro Daily G1B HOLD drop-in; restored original pre-existing Binance Spot BTCUSDT four-interval closed-candle public fetch under the existing timer and user. No new transport, service, G1B governor or code module.
- Acceptance: 10 focused tests PASS, unit validation PASS; controlled service 2026-10-25T01:02:22Z succeeded in 2 seconds; immutable 25 Oct snapshot `PUBLISHED_FROZEN`, correctly marked `LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES`. Web Macro API returned `daily_today=PUBLISHED` and original W43 baseline. Second run `ALREADY_PUBLISHED`, original bytes/mtime unchanged. Timer active/enabled with next trigger 26 Oct 07:02 WIB, natural unattended run PENDING.
- Backup/rollback: root-only `/opt/bottrade-spot/rollback/macro-daily-restore-native-20261025`; no Weekly M1/M7, READY/PAPER/BE/LIVE change. Other Macro cards may still be STALE/PARTIAL. Full details in `docs/SPOT_V4_MACRO_DAILY_07WIB_R1_20261020.md`.

## 2026-10-25 — Macro M4 source binding production closeout
- **Resolved:** production S8 M4 `ACTIVE_BASELINE_MISSING` caused by lookup of a nonexistent BS-private M1 root. Original frozen Macro W43 publisher data was healthy.
- **Merged/deployed:** PR #1629 / immutable root-owned release `b4f0305104b93149bba590d48839b3ffd36db9a0`; existing Phase-2 input points to S8-local read-only bind mount of original Weekly Macro source. No new unit/timer, no broader `/home` access, `ProtectHome=yes` preserved.
- **Checks:** 72 focused tests + 23 subtests PASS; scoped R2 backup and isolated restore PASS (root-only `/opt/bottrade-spot/rollback/m4-weekly-bind-b4f03051-20261025/precutover-20261025T004420Z`). Controlled S8 cycle finished `success` at 00:46:07Z. Existing timer restored active/enabled and natural cycle published 00:46:34Z, Macro W43 `AVAILABLE`, 67/67 coin macro refs match.
- **Safety/limits:** M4 authority effects `NONE`, no READY/PAPER/BE/LIVE change; calendar/reaction still PARTIAL/PENDING. Rollback: remove only named M4 service drop-in and return to prior immutable release `a17aa759...` with writer-drain and existing timer recovery; no ledger rewind. Detailed receipt in `docs/SPOT_V4_WEEKLY_MACRO_M4_CURRENT_CONTEXT_V1_20261004.md`.

## 2026-10-25 — Session 5 steady-state cadence production acceptance
- **Implementation:** PR #1633 merged as `d15c1ba4330be59fdde912b22f833898bad84efa` and deployed as immutable broker release `/opt/bottrade-spot/releases/bs-cadence-longtf-d15c1ba4-20261025`.
- **Cold prime:** controlled full cycle after broker restart completed **458.715s**, status 0/SUCCESS, with 2,320 KLINES sender receipts and 0 HTTP 429/418. This run primed the expanded long-TF cache and is not the steady-state cadence verdict.
- **Steady heavy acceptance:** after discovery aged **12.220 minutes**, a second controlled cycle forced real Pure refresh. Pure receipt confirmed `TRACKER_STALE_OR_MISSING`, `refreshed=true`, scanner returncode 0, eligible 360, selected 60. Full cycle completed **369.837s (~6m10s)**, status 0/SUCCESS.
- **Request reduction:** steady heavy cycle emitted **1,166 KLINES** versus 2,435 KLINES across the Session-4 heavy cycle windows, about **52.11% fewer KLINES** overall. It emitted 1,254 total sender receipts (1,252 HTTP 200 + 2 existing optional-ticker HTTP 400), **0 HTTP 429/418**, max observed IP-wide 1m weight 1,514.
- **Cadence result:** Session-4 heavy cycle 499.454s → Session-5 steady heavy 369.837s, **25.95% lower wall-clock**. However the nominal 300s cadence target is **NOT MET**; remaining gap is about **69.837s**. No claim of cadence closure is permitted.
- **Fresh:** steady cycle also refreshed Fresh normally (`MISSING_OR_STALE`), scanner returncode 0; no shortcut was taken through a fresh-snapshot skip.
- **Memory trade-off:** broker observed about 446,214,144 bytes current and 503,889,920 bytes peak during acceptance. This is higher than pre-Session-4 broker memory, but bounded by the existing 2,048-entry cap and superseded-bucket eviction. No disk cache/new owner was introduced.
- **Safety:** full universe, timeframe set, raw KLINE request limits, workers, indicators, Pure revalidation, ranking/admission, READY/PAPER/Telegram/BE/LIVE/orders, UDS socket/UID boundary, Binance origin/endpoint and MAX_ACTIVE=16 remain unchanged.
- **Verdict:** repair **PASS**, production acceptance **PASS**, but **5-minute cadence target FAIL / OPEN**. Further optimization must target the remaining ~70s without reducing coverage or weakening closed-candle/fail-closed semantics.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/session5_longtf_cache_d15c1ba4_20261025.txt`; detailed acceptance `session5_longtf_cache_acceptance_20261025.txt`.

## 2026-10-25 — Session 5 cadence repair candidate: retain full long-TF closed-candle tails
- **Measured bottleneck:** Session-4 heavy cycle was 499.454s. The Pure→Fresh window alone consumed about 282s and emitted 1,935 KLINES upstream requests; Fresh then used 314 KLINES / 85.623s and downstream consumed the remaining ~131s. Pure is therefore the only single stage large enough to close the nominal 5-minute cadence gap without reducing coverage.
- **Root cause:** the existing Session-4 broker cache is candle-bucket keyed but expires every timeframe after 600s and stores only Fresh-sized tails (15m=122, 1h=122, 4h=92, 1d=72 raw rows). Canonical Pure refresh is allowed at 12 minutes and its main scan requests raw depth 262 for 1d/4h/1h. Thus the next heavy Pure cycle cannot reuse still-valid long-TF closed candles, and even same-cycle deeper-to-smaller Pure revalidation cannot use the undersized 1d/4h/1h tails.
- **Scoped repair candidate:** keep 15m at 600s / 122 raw rows, but retain 1h/4h/1d for up to 3600s and full raw depth 262. Freshness remains keyed by the UTC candle bucket, so a new 1h/4h/1d candle creates a new key and forces upstream fetch. When a new bucket for the same symbol/timeframe is stored, the superseded bucket is dropped immediately; max entries remains 2048.
- **No coverage reduction:** 398-symbol full-universe scan, indicator inputs, KLINE limits, worker counts, revalidation, ranking/admission and READY/PAPER/Telegram/BE/LIVE/order authority remain unchanged. This repair changes only whether an identical still-current closed-candle window is re-fetched from Binance.
- **Offline QA:** 37 focused broker/G1B tests PASS. Added long-TF >12-minute reuse, 15m short-expiry, superseded-bucket eviction, and a steady-heavy-cycle fixture proving the second pass only re-fetches 15m while same-bucket 1h/4h/1d are reused. Python compile PASS; git diff --check PASS.
- **Exchange contract:** current Binance Spot docs keep GET /api/v3/klines at IP request weight 2, max limit 1000, with endTime interpreted in UTC. No endpoint, limit, authentication, retry or request concurrency change.

## 2026-10-25 — Session 4 cross-stage closed-kline reuse production closeout
- **Implementation:** PR #1630 merged as `3ed5516289da3aed2182dce71ad51c71d7797eef` and introduced bounded closed-candle kline-tail reuse in the existing S8 BS public-market broker. Conservative short-history follow-up PR #1631 merged as `ebcfbc6dd52855e2ae0c7fc5add2fd20cab9a46b`, making cache capacity respect the actual returned row count and leaving empty responses uncached.
- **Final production release:** `/opt/bottrade-spot/releases/bs-cross-stage-kline-ebcfbc6d-20261025`, broker source SHA256 `0533ff2169dd25c683750e1ccded64770472a7865eb54c982710048925536d15`. Existing socket, UID977/UID979 boundary, public GET allowlist, MAX_ACTIVE=16 and effective sender mode were preserved. Full Session-4 rollback is removal of `zzzzz-cross-stage-kline-reuse-20261025.conf` while the BS timer is paused and the BS oneshot is idle, followed by broker restart on the pre-session effective release.
- **Heavy Fresh acceptance:** isolated pre-repair Fresh baseline was 934 actual KLINES requests / 112.503s. Natural Pure→Fresh production under PR #1630 completed Fresh in **85.623s** with **314 actual KLINES requests**, a **66.38% request reduction** and **23.89% runtime reduction**. Exact Fresh sender window contained 324 receipts: 322 HTTP 200 + the same 2 HTTP 400 optional ticker pattern, **0 HTTP 429/418**, max observed IP-wide 1m weight telemetry 1,384. Fresh refresh PASS, scanner returncode 0, Stage-1 235 selected / 203 qualified, Stage-2 90, final candidates 37, Top-10 10.
- **Heavy full-cycle acceptance:** first controlled production cycle started 2026-10-24T23:14:43.648864Z and finished 23:23:03.091023Z, status 0/SUCCESS, **499.454s (~8m19s)**. Compared with the prior Session-3 controlled ~541s cycle, this is about **7.68% lower wall-clock**, but it still exceeds the nominal 5-minute cadence and does not close Session 5.
- **Final-source verification:** after PR #1631, a timer-paused controlled cycle on the final broker release completed status 0/SUCCESS in **138.668s** with 255/255 HTTP 200 sender receipts, 245 KLINES, no HTTP 429/418 and max observed 1m weight 992. Fresh was correctly skipped because its snapshot was still fresh (~7 minutes), so this 138.668s run is a health verification, **not** a heavy-cycle performance benchmark.
- **Memory trade-off:** pre-session broker MemoryCurrent was 179,826,688 bytes (~171.5 MiB). During two back-to-back cache-filling cycles the highest observed broker MemoryPeak was 364,199,936 bytes (~347.3 MiB), roughly +175.8 MiB. Host observation was ~11 GiB total / ~8.4 GiB available, and cache remains hard-bounded to 2,048 entries, <=600s TTL and small per-timeframe raw tails. This memory increase is the principal negative operational effect of Session 4.
- **Safety/authority:** no new service, socket, file cache, broker, endpoint or data path; no universe/indicator/admission/score/ranking change; no READY/PAPER/Telegram/BE/LIVE/order authority change. Binance `GET /api/v3/klines` remains the same endpoint; the repair only suppresses redundant upstream requests for the same closed-candle bucket.
- **Timer:** existing `spot-v4-unified-bs-v1.timer` restored active/enabled after final verification.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/bs_cross_stage_kline_3ed55162_20261025.txt`.
- **Completion:** AUDIT PASS → REAL BASELINE PASS → OVERLAP PROVEN → REPAIR PASS → 33 focused tests PASS → GOVERNANCE/DOC SYNC PASS → PR #1630 HEAVY PRODUCTION PASS → PR #1631 CONSERVATIVE FOLLOW-UP PASS → FINAL BROKER DEPLOY PASS → CONTROLLED PIPELINE SUCCESS → TIMER RESTORED.

## 2026-10-25 — M4 Weekly Macro source binding repair candidate (NOT DEPLOYED)
- **Root cause:** original W43 M1/M2/M3/M7 data is readable at the existing original Macro research root, but S8 Unified BS Phase2 resolves `--macro-state-root` to a missing BS-private directory and emits `ACTIVE_BASELINE_MISSING`. Direct read-only M4 check returns `AVAILABLE` for W43 with partial-source/reaction-pending evidence; no false `source_complete`.
- **Scoped code repair:** existing Phase2 S8 input binding now targets `research/spot_v4_weekly_macro_context_v1_official_ro` as a read-only source view. Existing mutable M9A state remains separate. Requires a narrow `BindReadOnlyPaths` on the existing Unified BS unit, with `ProtectHome=yes`, no new feeder/timer/service or REST path.
- **Isolated QA:** 72 PASS + 23 subtests PASS across S8 Phase2–6 binding, Phase7–8 protected input, M4 context, and S8 hotpath tests. UID979 independently read verified canonical W43 baseline; existing systemd sandbox may not access `/home` directly.
- **Deployment status:** DRAFT PR #1629, root-trusted immutable S8 release / scoped writer-state rollback / natural-cycle acceptance PENDING. Do not label Macro recovered until Unified BS production snapshot shows exact baseline identity with source and authority checks. Existing READY/PAPER/LIVE unchanged.

## 2026-10-25 — Unified BS cross-stage closed-kline reuse candidate
- **Incident:** Session-4 baseline traced a full isolated Fresh Rotation run at **934 logical `get_klines` calls and 934 actual Binance kline requests** (112.503s, worker-14), proving there was no useful duplicate cache hit *inside* Fresh itself. The useful duplication is between sequential Unified BS stages: Pure Discovery first reads deeper 1D/4H/1H/15M history, then Fresh Rotation requests the same symbol/timeframe closed candles with smaller limits.
- **Production overlap evidence:** latest Pure Discovery scanned 396 symbols. In the adjacent Fresh baseline, all 65 observed symbols reaching 1H-flow evidence were present in that Pure set; 31/32 D1+4H rejection symbols were also present. This supports cross-stage reuse without narrowing the candidate union.
- **Repair candidate:** extend the **existing** S8 BS public-market Unix broker singleflight object with a bounded closed-kline tail cache for only 15m/1h/4h/1d GET `/api/v3/klines` requests that have exactly `symbol,interval,limit,endTime`. Cache identity is `(symbol, interval, closed-candle bucket)`; crossing a candle boundary forces an upstream fetch. Unsupported intervals/request shapes bypass unchanged.
- **Boundaries:** max TTL 600s, max 2048 entries, and stored raw tails are capped to only what downstream Fresh needs: 15m=122, 1h=122, 4h=92, 1d=72 rows. Cache capacity records the **actual returned row count** as well as the requested/store cap, so a newly listed symbol with short history cannot satisfy a later larger request from an undersized tail; empty results are not cached. Existing broker MAX_ACTIVE=16, SO_PEERCRED UID979, public GET allowlist, Binance origin, sender telemetry and retry behavior are unchanged.
- **Closed-candle parity:** SOP V2.2 notes `BinancePublicClient.get_klines()` filters `close_time <= as_of`. Offline parity proves that a changed still-open raw candle does not alter the canonical closed frame; cache reuse is allowed only inside the same interval bucket, while historical/other request shapes are not coalesced.
- **QA:** broker/G1B regression suite **33 PASS**, including newly listed/short-history returned-row-count coverage; Python compile PASS and `git diff --check` PASS. No new service/socket/file cache/data path, no second broker, no strategy/admission/ranking/READY/PAPER/Telegram/BE/LIVE/order change.
- **Exchange rationale:** Binance Spot `GET /api/v3/klines` currently has IP request weight 2. The repair removes redundant upstream calls rather than increasing quota or changing endpoint behavior. Full G1B Gate A/B status remains unchanged/HOLD.

## 2026-10-25 — Web BTC route-projection production closeout
- **Implementation:** PR #1626 added shared BTC quote projection; PR #1627 added cold-start activation of the existing singleton market stream. Final production source merge is `884a5802cb095dc577d60343a0ba5178dc43ff4c`.
- **Deployment:** immutable Web release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-btc-route-projection-884a5802-20261025`; rollback remains `web-canonical-snapshot-stability-a34f32a0-20261024`.
- **Acceptance:** cold `/api/v3/live-root` activated the existing singleton stream and projected fresh `BINANCE_SPOT_ROLLING_WS` BTC price to `/api/latest`, live-root, and Candidate Workspace. Production verify observed the same BTC price across all three read-models with sub-2s quote age.
- **Domain parity:** three localhost and three `https://bot.frixcore.com` verification rounds returned HTTP 200/FRESH; live-root and GMX Candidate Workspace consistently exposed the same rolling BTC quote source.
- **Preserved bytes:** `market_stream.py`, `static/app.js`, and `static/candidate-workspace.js` are unchanged from the prior release. Candidate exact identity/generation fail-closed logic is unchanged; a stale Board selection may still correctly show `SELECTED BS PLAN STALE`.
- **Safety:** Web-only presentation/read-model repair. No new service/feed, no second WebSocket stream, no BS/PAPER/READY/Telegram/BE/LIVE/order/timer change. Existing singleton stream performs its normal cold bootstrap exchangeInfo refresh.
- **Deploy history:** two earlier PR #1626 cutover attempts were automatically rolled back by guards (first: cold exchangeInfo workspace 503 before cache warm-up; second: singleton stream not activated by root read). Neither failed attempt remained active.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/web_btc_route_projection_884a5802_20261025.txt`.

## 2026-10-25 — Web BTC live projection parity repair candidate
- **Incident:** production Binance rolling WebSocket was healthy and `/api/latest` exposed a fresh BTC/USDT presentation quote, while the current homepage `/api/v3/live-root` and `/api/v2/candidate-workspace/{symbol}` returned no `market_reference.btc_usdt_price`. The UI therefore showed `NO LIVE PRICE` / `—` even though the existing Web stream had a valid quote.
- **Root cause:** the 2026-10-23 BTC rolling-WS patch projected the existing stream quote only inside `/api/latest`. The homepage subsequently uses `/api/v3/live-root`, and Candidate Workspace has its own GET read-model, so those routes never received the same presentation-only projection.
- **Repair candidate:** extract the existing projection into `_project_fresh_btc_usdt_price()` and reuse it from `/api/latest`, `/api/v3/live-root`, and Candidate Workspace. Current root routes now idempotently ensure the **existing singleton** `MARKET_MOVER_STREAM` is started; this creates no second stream/feed and uses the stream's already-existing bootstrap path (including its normal exchangeInfo refresh when cold). The projection never overwrites an existing canonical BTC price, copies rather than mutates the cached snapshot, and preserves stale/disconnected fail-closed behavior.
- **Identity safety:** Candidate Workspace exact opportunity/generation/signal/plan matching is unchanged. The BARDUSDT `SELECTED BS PLAN STALE` screenshot was an expected stale-selection fail-closed condition; current direct BARDUSDT workspace data was independently FRESH/AVAILABLE and is not relaxed by this repair.
- **QA:** Python compile PASS; direct route/helper assertions PASS for fresh projection, stale fail-closed, canonical non-overwrite, live-root and Candidate Workspace. Focused pytest completed 23 PASS; one unrelated stale asset-cache-token assertion in the broader FUI7 suite failed against current `index.html`. A separate legacy TestClient suite could not collect because the production Web environment intentionally lacks optional `httpx2`; no dependency was added.
- **Scope:** Web presentation/read-model only. No BS, Fresh Rotation, scanner, candidate admission, READY, PAPER, Telegram, BE/LIVE, order, timer, identity-gate or Binance sender change.

## 2026-10-25 — Fresh Rotation S8 bounded worker production closeout
- **Implementation:** PR #1624 merged as `a17aa759be3bd48733fe149a91f225ef84281d39`. Exact production release is `/opt/bottrade-spot/releases/a17aa759be3bd48733fe149a91f225ef84281d39`; rollback is the prior release `/opt/bottrade-spot/releases/3ef31a6c6a414966264b17baa3233211632a9f2f` by removing `zzzzzzzzz-fresh-rotation-workers-20261025.conf` and daemon-reloading systemd.
- **Production Fresh Rotation acceptance:** natural stale snapshot age was >28 minutes when Fresh stage executed. The exact S8 scanner command included `--workers 14`; process wall-clock was **116.397s** from `2026-10-24T22:15:30.704Z` to `22:17:27.101Z`, with scanner returncode 0 and refresh status PASS.
- **Benchmark/latency:** controlled full-path benchmark before cutover measured worker-12 **159.557s** and worker-14 **130.647s** (18.12% reduction / 1.221x). The natural production worker-14 run was **27.05% faster** than that worker-12 baseline. Scanner source itself stayed byte-identical.
- **Coverage/integrity:** production market snapshot contained 407 crypto Spot symbols; Stage-1 selected 247 and qualified 214, Stage-2 selected 90, final candidates 38, Top-10 remained 10. These core counts matched the paired benchmark. Fresh Rotation stage receipt PASS and source release matched the exact immutable release.
- **Binance safety:** exact Fresh window produced 963 broker sender receipts: **961 HTTP 200 + 2 HTTP 400 TICKER**, with **no HTTP 429/418** and maximum observed 1-minute request-weight telemetry 2,154. The same two TICKER 400 responses occurred in both predeploy worker-12 and worker-14 benchmark runs, together with incomplete optional short-window mover telemetry; this is not attributed to the concurrency repair.
- **Source/authority freeze:** Fresh scanner blob remains `97a2c25e3127bb5ca6408568ba994b85a6cdf77e` and Binance client blob remains `2df74dc44a212f4da05dcacb6e6af69379ec031f`. Universe/admission, Early Expansion, Stage-1/Stage-2 limits, score/ranking, Market Mover semantics, refresh TTL, READY, PAPER, Telegram, BE/LIVE and order authority are unchanged. Legacy/default scanner workers remain 12; S8 wrapper alone selects 14.
- **Whole-cycle verification:** controlled Unified BS cycle completed `success` / exit 0 from 22:11:26Z to 22:20:27Z (**541s / 9m01s**). This is lower than the prior controlled ~581s cycle but still exceeds the nominal 5-minute cadence; end-to-end cadence and cross-stage request reuse remain separate sessions.
- **Timer:** existing `spot-v4-unified-bs-v1.timer` was restored **active/enabled** at 22:21:21Z and immediately started the next normal cycle on the new exact release. No cadence change.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/fresh_rotation_workers_a17aa759_20261025.txt`.
- **Completion:** AUDIT PASS → FULL-PATH BENCHMARK PASS → REPAIR PASS → 17 focused tests PASS → GOVERNANCE/DOC SYNC PASS → DEPLOY PASS → NATURAL STALE-REFRESH PASS → SERVICE SUCCESS → TIMER RESTORED.

## 2026-10-25 — Fresh Rotation S8 bounded worker runtime repair candidate
- **Incident:** a forced full Fresh Rotation refresh remains a material contributor to long Unified BS cycles. Controlled production-path baseline on exact release `3ef31a6c6a414966264b17baa3233211632a9f2f` completed in **159.557s** at the current 12-worker scanner setting, leaving limited margin below the wrapper's unchanged 180s timeout.
- **Root cause:** S8 Fresh Rotation invokes the existing scanner without an explicit worker override, so it inherits the scanner's legacy/default **12 workers** while the existing protected public-market broker permits up to 16 active requests. The path is network-bound across Early Expansion, D1+4H Stage-1, and 1H Stage-2 enrichment.
- **Repair candidate:** only the S8 Fresh Rotation wrapper passes `--workers 14`. The scanner source and its legacy/default worker value remain unchanged at 12; broker `MAX_ACTIVE=16`, shared client pace 18 requests/s, refresh TTL, stage caps, admission, score/ranking and all downstream authority remain unchanged.
- **Benchmark:** full-path worker-12 = **159.557s**; worker-14 = **130.647s**, a **18.12% reduction / 1.221x speedup**. Both returned 0, selected Stage-1 247, qualified Stage-1 214, selected Stage-2 90, produced 38 final candidates and Top-10=10. Live market universe changed 415→416 between runs.
- **Exchange safety:** each run produced 964 broker sender receipts with the same distribution: 962 HTTP 200 + 2 HTTP 400 TICKER responses; no HTTP 429/418 occurred. The two HTTP 400 responses and incomplete short-window mover telemetry were identical across both worker settings and are not attributed to this concurrency change.
- **Scope:** no market-data dedup/cache reuse or cross-stage fetch redesign in this session; that remains a separate repair scope.

## 2026-10-25 — Pure Discovery S8 worker runtime production closeout
- **Implementation:** PR #1622 merged as `3ef31a6c6a414966264b17baa3233211632a9f2f`. Exact production release is `/opt/bottrade-spot/releases/3ef31a6c6a414966264b17baa3233211632a9f2f`; rollback is the prior release `/opt/bottrade-spot/releases/f56f86f582727c1281263211f477ea8f8a24a070` by removing `zzzzzzzz-pure-discovery-workers-20261024.conf` and daemon-reloading systemd.
- **Production full-scan acceptance:** exact S8 process ran `--max-symbols 400 --workers 12 --revalidation-workers 6`. The natural stale-tracker refresh completed `2026-10-24T17:53:41.776707Z → 17:58:18.627068Z` in **276.850s (4m36.85s)**; scanner reported 276.0s. Pre-repair latest-20 full-scan baseline was 347.6–414.4s, median 379.2s and average 379.4s, so the production median comparison improved **26.99%**.
- **Coverage/integrity:** current market snapshot had 417 eligible Spot markets and a 397-symbol Main/Pump union; **397/397** completed, `main_core_truncated=0`, revalidation **13/13 PASS**, Pure Discovery sidecar PASS and exact source-parity PASS. Main/Pump lane error counters were 1/1, within the pre-repair observed range; no scanner exception/rate-limit log was present.
- **Binance safety:** the exact full-scan window produced **1,852/1,852 HTTP 200** public-market sender receipts, no HTTP 429/418, and maximum observed `X-MBX-USED-WEIGHT-1M` telemetry of 1,838. Existing client pacing stayed 18 requests/s, revalidation stayed 6 workers, and broker hard cap stayed 16; no Binance endpoint or account/order path changed.
- **Whole-cycle verification:** controlled Unified BS smoke completed with service status 0/SUCCESS from 17:53:40Z to 18:03:21Z (~581s / 9m41s). The improvement does **not** make the whole heavy cycle fit the 5-minute cadence yet; Fresh Rotation and later stages remain separate repair sessions.
- **Timer state:** the historical documentation observation that the timer was inactive remains valid for that earlier instant. After this controlled cutover, the existing `spot-v4-unified-bs-v1.timer` was restored **active/enabled** at 18:03:58Z and immediately started the next normal cycle on the same exact release. No cadence change.
- **Safety/authority:** crypto universe, 400-symbol cap, Pump/Main admission, indicators, strategy/score/ranking, revalidation semantics, READY, PAPER, Telegram, BE/LIVE and order authority are unchanged. Legacy/non-S8 worker default remains 8; only S8 native discovery uses 12.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/pure_discovery_workers_3ef31a6c6a414966264b17baa3233211632a9f2f_20261024.txt`.
- **Completion:** AUDIT PASS → BENCHMARK PASS → REPAIR PASS → 49 focused tests PASS → GOVERNANCE/DOC SYNC PASS → DEPLOY PASS → NATURAL FULL-SCAN PASS → SERVICE SUCCESS → TIMER RESTORED.

## 2026-10-25 — Runtime scheduler-state documentation correction
- Final read-only verification after the architecture sync found `spot-v4-unified-bs-v1.timer` still enabled but currently `inactive/dead` (stopped 2026-10-24 19:38:19 CEST; last trigger 19:36:36 CEST).
- The last triggered Unified BS service cycle completed successfully with exit status 0 at 19:39:25 CEST on release `f56f86f582727c1281263211f477ea8f8a24a070`.
- This is recorded as an open M36 scheduler-state issue and is not attributed to the completed M19 bounded-concurrency repair. Documentation session did not start/restart/enable/disable any service or timer.

## 2026-10-25 — Architecture sync after bounded M19 qualification repair
- Updated architecture/runtime maps after PR #1618/#1619: Unified BS now runs immutable release `f56f86f582727c1281263211f477ea8f8a24a070`; M19 Final Qualification Evidence uses bounded parallelism only for independent evidence calculation (default 6, hard max 8) while identity validation/freeze/publication remain serial.
- Added `docs/operations/SPOT_V4_FINAL_QUALIFICATION_BOUNDED_CONCURRENCY_20261025.md` with owner, access, drop-in, runtime limits, production acceptance and no-authority-change boundaries.
- Recorded the operator-managed `btc-context.frixcore.com` Cloudflare consumer boundary for existing read-only `/api/v3/macro-roadmap`; this is external edge routing/security configuration, not a new BOTTRADE-SPOT component.
- Recorded current unresolved runtime observations separately: Early Evidence Bridge atomic temp-write permission failure causing downstream Sonar lineage skip, Micro UID980 failed, ETF institutional-flow failed, and long Unified BS cycles.
- Documentation/architecture only; this sync changes no runtime, systemd, network, ACL, qualification semantics, READY, PAPER, Telegram, BE or LIVE state.

## 2026-10-24 — Pure Discovery S8 worker-bound runtime repair candidate
- **Incident:** Unified BS full Pure Discovery repeatedly exceeded the nominal 5-minute scheduler interval. Across the latest 20 production full scans before this repair, Pure Discovery elapsed time was 347.6–414.4s, median **379.2s**, average **379.4s**.
- **Root cause:** the scanner already uses bounded symbol-level concurrency, but S8 production inherited the legacy 8-worker default while its existing public-market broker supports up to 16 active requests. Each symbol loads the same 1D/4H/1H/15M causal frames serially; with network-bound public-market reads, 8 workers left broker concurrency unused.
- **Repair candidate:** S8-only native discovery default increases from **8 → 12 workers**. Non-S8/legacy discovery remains at 8. Binance request pacing remains capped by the existing shared client at 18 requests/s; revalidation remains 6 workers; broker hard cap remains 16. No universe, timeframe, filter, score, ranking, candidate, READY, PAPER, Telegram, BE/LIVE, or timer/cadence rule changes.
- **Benchmark:** controlled S8 broker benchmark at a single fixed `as_of`, 40 symbols × 4 causal kline intervals (160 expected kline reads per pass): 8 workers = **30.882s**, 12 workers = **23.964s**, a **22.4% wall-clock reduction / 1.289x speedup**. Both completed 40/40 with zero request errors; exact broker journal check found no HTTP 429/418.
- **Source integrity:** Pure Discovery exact source-parity table updated only for `scripts/spot_v4_discovery_cycle_rc1.py`; scanner and launcher blobs remain unchanged. Focused QA: 49 tests PASS; source parity PASS; Python compile PASS; `git diff --check` PASS.
- **Production validation:** pending exact-release natural full-scan verification.


## 2026-10-24 — Final Qualification Evidence bounded-parallel production closeout
- **Implementation:** PR #1618 merged as `f56f86f582727c1281263211f477ea8f8a24a070`. Production exact immutable release is `/opt/bottrade-spot/releases/f56f86f582727c1281263211f477ea8f8a24a070`; rollback is the prior release `/opt/bottrade-spot/releases/a5ce67a3995ba555c8dd113470c0a82358d1acd1` by removing the final qualification drop-in and daemon-reloading systemd.
- **Production acceptance:** a controlled timer-paused natural Unified BS smoke cycle completed with service result `success`. Phase-6 received **11 entryable candidates** and completed in **38.114453s**, below the unchanged 90s sidecar timeout. This compares favorably with the pre-repair evidence of 5 candidates taking 40.344761s and a 14-candidate cycle reaching `TimeoutExpired` at 90s.
- **Downstream integrity:** `FINAL_QUALIFICATION_EVIDENCE_SIDECAR`, Final Qualification, Parent Thesis Lifecycle, Lane Entry Timing, Remaining Move, Final Target/Exit and Canonical BS Plan READY all returned `PASS` from the same exact release. No READY/PAPER/Telegram/BE/LIVE authority was added or bypassed.
- **Exchange safety:** exact smoke window journal showed no Binance HTTP 429/418 and no `TimeoutExpired`. Shared `BinancePublicClient` pacing remained authoritative; no new endpoint or sender was introduced.
- **Runtime parity:** deployed qualification module SHA256 `16a8588348b48fbe855490b3d0451f5b14562e7b5e0a4edfe7c60f1c4de8406f`. Between the previous runtime SHA and this merge, the only runtime file changed under `screener_v33/scripts/deploy` was `screener_v33/spot_v4/final_qualification_evidence_v1.py`; dependency manifests were unchanged.
- **Timer:** existing `spot-v4-unified-bs-v1.timer` was paused only for idle-slot cutover, then restored active/enabled after verification. No cadence change.
- **Receipt:** `/mnt/spot/research/ops_audit_receipts/root/final_qualification_bounded_parallel_f56f86f582727c1281263211f477ea8f8a24a070_20261024.txt`.
- **Completion:** AUDIT PASS → REPAIR PASS → 54 focused tests PASS → GOVERNANCE/DOC SYNC PASS → DEPLOY PASS → PRODUCTION PHASE-6 PASS → DOWNSTREAM PASS → TIMER RESTORED.

## 2026-10-24 — Final Qualification Evidence bounded-parallel repair candidate
- **Incident:** Unified BS cycles can exceed 10 minutes; `FINAL_QUALIFICATION_EVIDENCE_SIDECAR` has already failed open with `TimeoutExpired` at 90 seconds when 14 entryable candidates reached the stage, causing downstream Final Qualification / Parent Thesis / Entry Timing / Target-Exit / READY stages to skip.
- **Root cause:** Phase-6 evidence computed every entryable candidate serially. Each candidate reads closed 5M/15M frames plus causal native 1H/4H/D1 structure, so wall-clock latency scaled roughly linearly with candidate count even though the shared `BinancePublicClient` already provides a thread-safe global rate gate and exact-as-of kline cache.
- **Repair candidate:** only per-candidate `_evidence_for_row()` is evaluated with bounded parallelism (default 6, hard cap 8) using the same shared market-data client. Exact-identity validation occurs before workers start. Identity freeze, retained-generation semantics, deterministic result ordering and canonical publication remain serial.
- **Safety:** no change to candidate eligibility, Strategy Matrix, Lane/Profile, room/risk, entry rule, invalidation, READY authority, PAPER, Telegram, BE/LIVE or order execution. Invalid worker configuration fails closed.
- **QA before merge:** Python compile PASS; 54 focused qualification/runner/causal tests PASS; synthetic 14-candidate and 20-candidate serial-vs-parallel outputs were identical, with bounded max concurrency 6 and latency-fixture speedups 3.79x and 4.16x respectively. Production timing verification pending.

## 2026-10-24 — Architecture sync after atomic Web read repair
- Synchronized `docs/ARCHITECTURE.md`, canonical runtime inventory, README and the M01–M40 operational runbook after PR #1615/#1616.
- Corrected the operational runbook so all 40 modules now carry their actual function, input, output, source and authority details from the maintained per-module architecture map; removed the generic placeholders.
- Added `docs/operations/SPOT_V4_WEB_ATOMIC_CANONICAL_READ_20261024.md` with the current atomic read contract, active release/rollback, access boundary, natural-cycle acceptance and the separate M36 long-cycle observation.
- Documentation only: no service/timer/network/ACL/trading/READY/PAPER/Telegram/BE/LIVE runtime change in this sync.

## 2026-10-24 — Web canonical snapshot atomic-read production closeout
- **Incident:** around 14:24 UTC / 21:24 WIB Unified BS Web again showed `API unavailable` while the Web process stayed alive, cloudflared logged no event in the exact window, and Web→Binance requests remained HTTP 200. Exact UTC evidence showed Unified BS running a long producer cycle (14:21:47→14:27:08 UTC) while canonical files changed incrementally.
- **Root cause:** existing Web `_snapshot_cached()` invalidated the last valid cache as soon as the producer fingerprint changed, then rebuilt from several producer-owned files. During an in-progress generation that could observe mixed state and return 503 even though the prior generation had already passed canonical validation.
- **Repair:** PR #1615, merged as `a34f32a0f1a3e481710e45469140aa7d753d207f`. The existing Web read boundary now commits a new cache only when the producer fingerprint is identical before/after the read. If the fingerprint changes and rebuild fails, Web serves a deep-copy of the last completed validated canonical snapshot as `UPDATING` for at most 600 seconds based on `ui.source_evaluated_at`; it remains `decision_authority=NONE`, `execution_effect=NONE`, and presentation-only. No valid cache or grace expiry remains fail-closed.
- **QA:** Python compile PASS; 8/8 focused tests PASS; `git diff --check` PASS; Canonical Governance PASS; Documentation Sync PASS. One unrelated historical POST route assertion remains stale against the current private-Web auth middleware (expects 405 but unauthenticated runtime returns 401) and was not used as acceptance for this repair.
- **Production release:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-canonical-snapshot-stability-a34f32a0-20261024`; runtime `spot_v4_web/app.py` SHA256 `4f0c4e17f2ad16bdfc5351d729daece3c684cd4c605331240cfaeeaf9b21f4bb`. Existing `app.js` remained unchanged at SHA256 `5f91c067907a6a1ce84a02bcac9ddab5958759d00349c0dcae45c7e6cf4cc8cf`. Exact rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/aef0558081b821191c0db83218807a048d490f3f`. Root deployment receipt: `/mnt/spot/research/ops_audit_receipts/root/web_atomic_snapshot_a34f32a0_20261024.txt`.
- **Natural-cycle verification:** after cutover, three observation windows delivered 155/155 localhost and 155/155 domain `/api/v3/live-root` responses as HTTP 200 while Unified BS remained in a long write cycle. At `2026-10-24T15:46:48Z` localhost naturally entered `UPDATING / LAST_COMPLETED_CANONICAL` with `PRODUCER_SNAPSHOT_CHANGED_DURING_READ`, preserved candidate count 59, and returned HTTP 200; the following read returned the new `FRESH` generation. No Web 503 occurred. The observation continued while Unified BS stayed `activating` for more than 11 minutes; the Web remained available, and later reads were HTTP 200 `FRESH` with candidate pool 61 and source `2026-10-24T15:55:48.583983Z`.
- **Cloudflare evidence:** during verification, cloudflared total requests increased from 59,130 to 59,441 (+311) while `cloudflared_tunnel_request_errors` stayed 489 and `cloudflared_tunnel_response_by_code{status_code="503"}` stayed 883. No new Tunnel request error or HTTP 503 occurred in the observed production window.
- **Binance boundary:** official Binance Spot API changelog was rechecked on 2026-10-24 and was last updated 2026-07-27. This repair changes no Binance endpoint, market request, rate-limit behavior, account request, order action, or execution path.
- **Scope/safety:** Web presentation/read-model only; no BS strategy/READY/PAPER/Telegram/BE/LIVE mutation, no new service/timer/pipeline/source, and no live-order change. Unified BS runtime exceeding the nominal five-minute timer interval is recorded as a separate producer-performance observation and was not mixed into this one-fix session.
- **Completion:** REPAIR PASS → TEST PASS → DEPLOY PASS → VPS/DOMAIN NATURAL-CYCLE VERIFY PASS → GIT DOCS UPDATED.

## 2026-10-24 — Full M01–M40 architecture/access repair map
- Added `docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md` as the operational index for all existing M01–M40 modules: function/input/output/source/authority, code/runtime paths, service/timer/process owner, ACL/read-write boundary, network/secret boundary, root requirements, acceptance checks, prohibited actions, quick symptom routing and repair closeout template.
- Updated `docs/ARCHITECTURE.md` and canonical runtime inventory with the current M37 tradeability state, active Web release, protected BS/PAPER/Web ownership, and the latest scoped S8 External Intelligence Telegram egress repair. Historical P0 timer inventory is explicitly marked as baseline, not current runtime truth.
- Current audit also records source-specific failures for Micro UID980 and ETF institutional-flow; they are not generalized into a whole-BS outage.
- Documentation/architecture only: no trading logic, READY/PAPER/Telegram/BE/LIVE authority, service/timer, network policy, filesystem permission or runtime state was changed by this documentation session.

## 2026-10-24 — Web live-root transient outage resilience production closeout
- **Symptom:** Unified BS Web intermittently displayed `API unavailable` and cleared the dashboard even while BTC live price or other independent presentation data remained available.
- **Failure mode/root cause:** existing `loadData()` treated one `/api/v3/live-root` failure and any downstream JavaScript render exception through the same catch path, set `state.payload = null`, and blanked the whole canonical presentation. Cloudflare Tunnel telemetry also retained historical transient failure evidence (594 HTTP 503 responses and 459 request errors before verification), while incident-window Binance Web Presentation requests remained HTTP 200/transport_error=false and direct localhost/domain probes returned a valid canonical payload. The exact failed browser request was not captured, so the infrastructure trigger is recorded as transient-path evidence rather than a proven single 503 for that screenshot.
- **Repair:** PR #1602 / merge `fd4918272ed2c1a1696903289a77b68385cb0bef` adds a bounded retry to the existing live-root fetch only: max 3 attempts, retrying transport failures and HTTP 502/503/504 after 250 ms then 750 ms. Exhaustion remains fail-closed and never reuses stale canonical state. Render exceptions are separated as `UI render error` and no longer misreported as `API unavailable`.
- **Scope/safety:** R1 Web observation/presentation only. No BS Discovery/strategy/READY/PAPER/Telegram/BE/LIVE mutation, no new service/timer/feeder/proxy, no Binance request path change, and no live-order change.
- **QA:** focused trusted-Web regression 6/6 PASS, including JavaScript syntax, compact live-root contract, retry/fail-closed behavior, render-error classification and selection reconciliation; `git diff --check` PASS. Two pre-existing asset-version assertions and one unrelated pytest-environment dependency issue were excluded from acceptance after focused reproduction.
- **Production release:** immutable hybrid Web release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-live-root-resilience-fd491827-20261024`; served `static/app.js` SHA256 `9a0fd0cbd0bc78a1ee1ce85533475162a6179860a071b33d57b73913178b9212`. Exact rollback remains `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/primary4-mtf-43ea6bd-20261024`.
- **VPS/domain verify:** deployment receipt `/mnt/spot/research/ops_audit_receipts/root/web_live_root_resilience_fd491827_20261024.txt` records health/live-root PASS and exact served hash. Post-cutover localhost and `https://bot.frixcore.com` each returned 10/10 HTTP 200 for `/health`, `/api/v3/live-root`, and `/static/app.js`; live-root reported 49 candidates with `NORMAL_COVERAGE`. During the domain verification probe, Cloudflare counters increased by 26 successful requests with **0 new request errors and 0 new HTTP 503**.
- **Completion:** REPAIR PASS → TEST PASS → DEPLOY PASS → VPS VERIFY PASS. This documentation entry closes the required Git documentation gate.

## 2026-10-24 — Owner one-repair production-verification principle
- Bind Codex and operator to one existing issue at a time: Audit → Repair → minimal relevant Test → immediate Deploy → real VPS Verify; update existing Git documentation only after production verification.
- DONE requires REPAIR PASS / TEST PASS / DEPLOY PASS / VPS VERIFY PASS / GIT DOCS UPDATED. If unresolved within 20–30 minutes, report blocker, not PASS. This is policy only; no new services or trading changes.
- **POST-DEPLOY VPS VERIFY (policy-only):** Git main commit 6dcabbd38c4da48bf1da30677a91dc1b8dedc8e0 verified from existing VPS checkout: AGENTS.md, canonical CHANGE_CONTROL.md, PR template, README, and CHANGELOG all contain the owner completion rule. Existing-only precedence, canonical governance and docs synchronization PASS; Macro daily snapshot for 24 Oct remains intact. No production trading code, Web API, G1B, service or timer modified. This post-verification Git entry completes the documentation gate.


## 2026-10-24 — Owner hard freeze: NO new systems, features, or workaround modules
- Permanent existing-only directive applies to Codex, all AI agents and operator tasks even when a proposed out-of-system change has explicit approval. Repair existing components until timely market information and correctly gated READY are restored; forbid additional services, timers, feeders, gateways, pipelines, dashboards or alternate architectures. Update AGENTS.md, canonical CHANGE_CONTROL and architecture freeze, README and PR template.
- Tighten existing canonical governance checker to reject additions of runtime files and services in diffs, while retaining existing controls and docs/tests. No trading/runtime/network changes. The newly introduced G1B offline inbox timer is separately disabled pending correction of existing data sourcing.

## 2026-10-23 — S8 P1 Stage bounded timeout test/source parity
- Correct two stale 55-second test expectations to actual 70-second bounded production Stage subprocess timeout. No runtime code, execution cadence, causal state, trading authority, or API request changed. Full natural Stage/Pattern coverage still HOLD. See docs/operations/SPOT_V4_S8_P1_STAGE_TIMEOUT_CONTRACT_PARITY_20261023.md.

## 2026-10-23 — G1B Custom Signal direct 1m Klines final sender receipt
- Source-only response/transport telemetry wrapper captures actual Binance IP weight/Retry-After without more calls, altering lifecycle, Telegram or quota authority. Original runtime code differs from main; exact-pinned overlay required. 33 tests PASS; Gate A/B and full 8/14 causal join HOLD. See docs/operations/SPOT_V4_S8_G1B_CUSTOM_SIGNAL_FINAL_SENDER_AND_STAGE_CAUSAL_AUDIT_20261023.md.

## 2026-10-23 — G1B S8 PAPER actual final-sender receipts
- New frozen SHA-pinned PAPER-only launcher observes actual completed Binance Spot public GET status, numeric X-MBX-USED-WEIGHT, and Retry-After in existing broker journal without extra HTTP calls, UDS auth changes, trading authority or synthetic governor promotion. See docs/operations/SPOT_V4_G1B_GATE_A_PAPER_ACTUAL_SENDER_ATTRIBUTION_20261023.md.

## 2026-10-23 — USDT.D CoinGecko restricted egress boot availability
- Declare multi-user.target enablement for the new fixed-URL, UID979-only S8 Unix transport after runtime validation; no extra schedule or provider producer, original history writer unchanged. See docs/operations/SPOT_V4_S8_USDTD_RESTRICTED_COINGECKO_UNIX_TRANSPORT_20261023.md.

## 2026-10-23 — S8 USDT.D restricted CoinGecko public-data transport
- New single-purpose, peer-UID979-authorized AF_UNIX source transport over a separate low-privilege process resolves provider DNS barrier without relaxing the isolated Unified BS. Strictly sanitizes CoinGecko Global USDT market-cap percentage and updated_at, enforces event-age cap, 240s single cache/cooldown, never proxies Binance or calls unknown URLs. Original Unified Market Context remains sole causal history writer; no READY/PAPER/BE/LIVE mutation. Source tests 38 PASS. Deploy must update exact S8 immutable release/python contract and preserve rollback. See docs/operations/SPOT_V4_S8_USDTD_RESTRICTED_COINGECKO_UNIX_TRANSPORT_20261023.md.

## 2026-10-23 — Web BTC spot price from existing rolling WebSocket, USDT.D provenance hold
- Add strictly fresh (5s receive, 15s Binance event timestamp) read-only BTCUSDT last-price projection to /api/latest using the already-running backend 1h Binance ticker stream. Preserve no additional REST/WS subscription, canonical source selection, mover ranking and trading authority. Separately identified USDT.D CoinPaprika/CoinGecko DNS failures inside AF_UNIX-only original BS; keep causal STALE, no fake fresh value or network bypass. See docs/operations/SPOT_V4_WEB_BTC_LIVE_WS_USDTD_PROVIDER_BOUNDARY_20261023.md.

## 2026-10-22 — G1B actual BS public market broker sender telemetry
- Add bounded no-secret, no-request observation at the existing BS S8 public market broker's real HTTP response callback. Logs per-IP Binance used-weight interval counters and 429/418 Retry-After before fail-closed status handling, preserves existing 45s exchangeInfo singleflight and peer-UID network sandbox. Does NOT deploy or authorize shared-IP governor (Gate A/B still HOLD). The addition and mock-only tests were scoped to immutable BS broker parity and no Web/PAPER/BE/READY/LIVE changes. See docs/operations/SPOT_V4_G1B_BS_PUBLIC_BROKER_ACTUAL_SENDER_RECEIPTS_20261022.md.

## 2026-10-22 — G1B Web exact public REST sender response telemetry
- Observe all five existing Web presentation public Spot REST openers (chart, alert price, quick radar, exchangeInfo and macro daily) at the final urllib sender with status, validated Binance used-weight counters and Retry-After; never log query, symbol, URL, keys or response body, never send an extra request. Unknown/nonpublic routes fail closed, normal cache/response preserved. Source offline 112 PASS + seven subtests; 2 unrelated old UI layout test failures reproduced identically on base. Gate A global IP tenancy remains HOLD; not a quota governor. See docs/operations/SPOT_V4_G1B_WEB_REST_SENDER_HEADER_ATTRIBUTION_20261022.md.

## 2026-10-22 — S8 G1B Web chart/alert public REST cache singleflight (Web-only)
- Coalesce concurrent identical public GET /api/v3/klines chart and /api/v3/ticker/price alert cache misses using bounded 64-stripe locks with post-lock cache recheck. Preserve 5s/2s TTL, error/stale fallback, UI-only read authority, without extra API calls or a new producer. Predeploy isolated regressions: 73 PASS + 7 subtests, exact production source baseline matched, current Web venv import and 50 routes verified. Web-only immutable release cutover is a separate operator gate; this is NOT G1B shared-IP admission and Web direct REST remains subject to Gate A HOLD. See docs/operations/SPOT_V4_G1B_WEB_CHART_ALERT_SINGLEFLIGHT_REPAIR_20261022.md.

## 2026-10-22 — Attention Sonar public UI restored; private Evidence login preserved
- PR #1475 merged and immutable frontend-only Web release sonar-public-private-separation-903a11d2-20261022 deployed. 28 pytest and 6 Node functional scenarios, Documentation Sync and Governance PASS. Public /api/v2/sonar HTTP200 with 100 saved rows; protected Evidence HTTP401 still enforced without blanking Sonar. Served JS SHA256 verified against Git. Sonar source approximately 9 hours old and explicitly labeled historical, not live. No ledger mutation, producer restart, trading or Telegram action. See docs/operations/SPOT_V4_ATTENTION_SONAR_PUBLIC_UI_PRIVATE_EVIDENCE_20261022.md.

## 2026-10-22 — Attention Sonar public data blanked by private Evidence HTTP401
- Root cause: public Sonar API HTTP200 with saved history, while optional `/api/v2/research/evidence` correctly requires authentication (401); frontend `Promise.all` failure discarded both. Public Sonar now renders independently, gated private FAST Evidence shows login warning, old Sonar source age is marked `SNAPSHOT LAMA` instead of live. Original pulse/forward history retained, no auth relaxation, producer restart, READY/PAPER/BE/LIVE action. Six Node scenarios and 28 related Python tests PASS; see docs/operations/SPOT_V4_ATTENTION_SONAR_PUBLIC_UI_PRIVATE_EVIDENCE_20261022.md.

## 2026-10-22 — L6 Native WATCH Web read-only coverage verified in production
- PR #1473 deployed from main 0886448d as immutable Web presentation native-l6-forward-coverage-0886448d-20261022. 52 related tests, documentation and governance PASS. Live Web /health and /api/latest returned HTTP200; current S8 projected 3 WATCH observations / 3 Generations, 0 causally attested entry outcomes, and explicit missing Stage/Timing evidence. Original Web release and rollback retained. See docs/operations/SPOT_V4_L6_NATIVE_WATCH_FORWARD_COVERAGE_20261022.md.

## 2026-10-22 — L6 Web Native WATCH forward-evidence coverage guard
- Current S8 26 signed WATCH receipts / 17 symbols are observational; latest Stage cycle appends zero true Stage transitions and current Web lacks a v2.2 timing RECHECK join. Add read-only denominator, recent/historical per-timeframe count, and explicit Stage/Timing NOT_ATTESTED; zero forward entry outcomes. A four-symbol Binance closed-bar pilot is descriptive only, not performance or READY. See docs/operations/SPOT_V4_L6_NATIVE_WATCH_FORWARD_COVERAGE_20261022.md.

## 2026-10-22 — L4 Native WATCH Web confirmation recency runtime PASS
- Exact Git PR #1471 reader change deployed to immutable presentation native-watch-confirm-recency-e616e75f-20261022; 53 regression tests PASS and production reader source SHA256 6a108b2a. Web health HTTP200 FRESH, original app/adapter unaffected; active current S8 Web candidate model displays 3 signed WATCH observations, **2 recent vs 11 historical** confirmed patterns, original READY authority false. Existing BS/PAPER/Macro timers active, original Web release and rollback preserved. Six-closed-bar split is observational only, not a backtested entry rule. See docs/operations/SPOT_V4_L4_WEB_NATIVE_PATTERN_CONFIRMATION_RECENCY_20261022.md.

## 2026-10-22 — L4 Native WATCH Web Pattern CONFIRMED timing recency
- Real signed Native v1.1 receipts show historical CONFIRMED patterns up to ~119 days old alongside recent FAST 15m patterns. Web read-only Native reader now projects confirmation_age_closed_bars and separate RECENT_CLOSED_BARS/HISTORICAL counts (6 closed bars, reporting heuristic only); rejects confirmed timestamps after the timeframe cutoff. No change to structural status, signed receipt, dual 1.0/1.1 support, original BS/PAPER/BE/LIVE/Telegram/timers or market-client. See docs/operations/SPOT_V4_L4_WEB_NATIVE_PATTERN_CONFIRMATION_RECENCY_20261022.md.

## 2026-10-22 — L3 Native WATCH active Generation fair cohort runtime VERIFY PASS
- Exact new immutable BS source `aab7fe83` completed its natural UID979 Stage cycle (2026-10-22T04:41:31Z) with journal/persisted diagnostic equality: `native_watch_enabled=true`, 5 checked, **3 signed Native WATCH receipt appends** and 2 correctly blocked `CURRENT_GENERATION_MISSING`. All 3 ledger receipts independently SHA256-validated, Native v1.1 WATCH-only, 15m/1h/4h/1d evidence, no READY/PAPER/Telegram/BE/LIVE authority. Actual Web fresh read-only model consumed 3 current exact-generation WATCH observations, health HTTP200. Full A→R→T→D→V PASS; signed observations do not prove entry accuracy or READY. See `docs/operations/SPOT_V4_L3_WATCH_ACTIVE_GENERATION_RUNTIME_DEPLOY_20261022.md`.

## 2026-10-22 — L3 Native WATCH bounded live-Generation cohort code deployed; next natural process verification
- Exact merged PR #1467 source `aab7fe83` deployed as immutable Unified BS release under existing UID979 owner, original unit source paths switched seven times with WATCH_ONLY preserved. 227 root-owned tests PASS, 53 as UID979 PASS; final exact module read-only selected three current Generations and two other candidates from live 69 identities. No change to the max-five Stage cohort, PAPER/Web/Macro services, BE/LIVE or Telegram. Prior immutable release and root-private rollback unit preserved. Current old-process scan predates cutover; *actual new-process Stage PASS* remains required. See `docs/operations/SPOT_V4_L3_WATCH_ACTIVE_GENERATION_RUNTIME_DEPLOY_20261022.md`.

## 2026-10-22 — L3 existing Stage Native WATCH: active Generation bounded fair sampling
- Real deployed evidence: 69 exact S8 owner identities, 15 legitimate active Generations but last 5-row Stage WATCH sample spent all five slots on inactive rows. Existing Stage owner now uses up to 3 active + 2 nonactive Generation rows in Native WATCH opt-in cycles, deterministic fair rotation and max 5 total, preserving the exact legacy rotation when WATCH is OFF. No changes to Stage/Generation admission, readiness, Binance endpoint, READY/PAPER/BE/LIVE, or a new scanner. See docs/operations/SPOT_V4_L3_WATCH_ACTIVE_GENERATION_BOUNDED_COHORT_20261022.md.

## 2026-10-22 — Native WATCH 1.1 first natural BS cycle and Web reader-first PASS
- After PR #1464 Web S8 canonical source cutover and 1.0/1.1 Native reader deployment, Web `/health` and `/` both HTTP200. Existing Unified BS UID979 Stage writer WATCH_ONLY produced real same-cycle persisted diagnostic `PASS` and journal `PASS` with `native_watch_enabled=true`, `checked=5`, `native_watch_checked=5`, zero append, and five `CURRENT_GENERATION_MISSING` blockers. No synthetic signed receipt/READY claim or LIVE action; source eligibility and nonzero forward receipt verification remain pending. See docs/operations/SPOT_V4_WEB_S8_NATIVE_READER_FIRST_DEPLOY_RECEIPT_20261022.md.

## 2026-10-22 — Web S8 /health FRESH and L4 Native WATCH same-owner reader-first deployment
- Existing Web canonical root was stale by >4h while current S8 BS/PAPER sources were healthy. PR #1464 canonical-only split repair plus PR #1462 signed Native 1.0/1.1 reader deployed to immutable Web presentation `web-s8-canonical-native-eef9f2e8-20261022`. Web GET /health HTTP200 FRESH and / HTTP200 verified; historical root retained for other Web routes. Existing Unified BS Stage owner UID979 has WATCH_ONLY enabled for **next natural cycle**; no new timer or trade authority. Original Web/BS drop-in rollback assets kept. See `docs/operations/SPOT_V4_WEB_S8_NATIVE_READER_FIRST_DEPLOY_RECEIPT_20261022.md`. Natural-cycle WATCH emission verification still needed before full PASS.

## 2026-10-22 — Web canonical source freshness via isolated S8 BS/PAPER read model
- Repair original Web SOURCE_STALE after BS/PAPER S8 owner cutover: canonical-only opt-in read selection for BS current state + distinct PAPER state + BS refresh discovery, with matching cache fingerprint. Preserve legacy research roots for all other Web endpoints; strict fail-closed invalid mode, no source mixing or synthetic data. Read-only integration with PR #1462 Native 1.0/1.1 Web reader; documentation at docs/operations/SPOT_V4_WEB_S8_CANONICAL_SPLIT_READONLY_20261022.md.

## 2026-10-22 — Native WATCH Web reader-first cutover aborted on SOURCE_STALE
- PR #1462 signed dual reader and S8 UID979 read-only source gate: 80 targeted tests PASS. Root-owned candidate based on exact currently served Web presentation was staged and the Web reader-only switch attempted; new Web process started but `/health` did not PASS. Automatic rollback restored original presentation/current and removed S8 read-only flag. Independent check: original Web process active, UI `/` HTTP 200, `/health` HTTP 503 `SOURCE_STALE` even after rollback, indicating canonical snapshot freshness is unresolved. Unified BS Native WATCH writer remains OFF. Do not claim completed reader/writer deployment until scoped health/reader-first verification passes. See `docs/operations/SPOT_V4_NATIVE_WEB_READER_FIRST_CUTOVER_HOLD_20261022.md`.

## 2026-10-22 — Web Native WATCH v1.0/v1.1 reader-first, S8 scoped owner (bug-fix)
- Repair signed Native Pattern/Lane WATCH dual reader: preserve existing 1.0/1.1 evidence and bounded status reasons, accept valid FAST 15m SHA with PARTIAL rejected frame, reject invalid provenance/permissions. Native Web optionally selects fixed S8 UID979 root and all four current owner sources with opt-in READ_ONLY. Never mutate READY/PAPER/BE/LIVE; other legacy Web roots unchanged. See docs/operations/SPOT_V4_NATIVE_WATCH_WEB_DUAL_READER_S8_OWNER_20261022.md.

## 2026-10-22 — PR #1459 code deployed; Native WATCH writer reader-first HOLD
- L4 FAST 15m provenance fix is installed in immutable exact-main Unified BS release `72ff0ddb728c5bdd9ee07fa121781eccffc28755` (3,241 Git source files; 208MB incl copied venv). Production UID979 `spotv4bs`: 191 targeted tests PASS; legacy bridge (not activated) 13 root tests PASS. The old release is preserved.
- Existing Unified BS producer drop-in switched its seven release refs from 4f2a97f9 to 72ff0ddb; Stage original owner remains UID979. WATCH_ONLY was initially configured, **then withdrawn before the new process cycle** upon finding that current Bottrade Web Native WATCH reader admits schema `1.0.0` only, whereas the writer builds schema `1.1.0`. Reader-before-writer safeguard retains opt-in OFF. No new scanner, restart, PAPER/BE/LIVE/Telegram change. Code deployment and separate WATCH writer activation must not be conflated. See `docs/operations/SPOT_V4_L4_FAST15M_S8_OWNER_RUNTIME_DEPLOY_20261022.md`.

## 2026-10-22 — L4 FAST 15m PR #1459 deployment admission (INERT STAGED, ACTIVE HOLD)
- Exact `main` PR #1459 source 2f4fee3d, 184 tests PASS, checksum pinned and written as one root-owned **nonexecuted** module candidate with mode 0600 to `/opt/bottrade-spot/rollback/l4-fast15m-inert-2f4fee3de5ffc9c1623c56a113bc6f03b0b4f42e`; root-private manifest records old vs new SHA. Production BS/PAPER currently executes original 4f2a97f9 release; timers unchanged.
- WATCH bridge still pins old L4 hash in a separate immutable Stage release and requires original ACTIVE_ROOT inconsistent with the current S8 BS root. This change cannot safely be activated simply by flipping an environment flag or editing one live file. Cutover **HOLD** until precise owner/immutable source acceptance and bounded runtime verification. See `docs/operations/SPOT_V4_L4_FAST15M_RUNTIME_CUTOVER_ADMISSION_20261022.md`. Does not require completing unrelated roadmap milestones.

## 2026-10-22 — L4 FAST 15m source-boundary repair (WATCH-only, no deploy)
- Corrected `build_lane_pattern_confluence_watch_v1()` to ignore untrusted `native_htf.timeframes["15m"]`: FAST 15m requires the separately attested `fast_15m` packet with exact symbol, Opportunity/Market Context/episode, closed-bar causality, and no execution authority. Embedded 15m no longer turns FAST partial into observational pass. MEDIUM/SWING context preserved.
- Regression cases cover injected HTF 15m, valid external packet, stale episode, 1h≠15m pattern confirmation, native projection exclusion. Read `docs/operations/SPOT_V4_L4_FAST_15M_EXACT_SOURCE_GATE_20261022.md`. Git-only; no READY/PAPER/Telegram/BE/LIVE behavior change or production deployment. 184 targeted regressions PASS; forward validation pending.

## 2026-10-22 — Capital Rotation exact-Spot delist guard before download (SOURCE ONLY)
- Filter checks Spot exchangeInfo and scheduled delist API. SKIP exact scheduled pair/nontrading pair; HOLD unverified status. No historical deletion or BE changes. 23 tests PASS.

## 2026-10-22 — Capital Rotation rolling data monitor
- Added 120-day read-only hourly 1H/D1 health, bounded catch-up proposals and storage warning. No market writer, data deletion, BE or trading change.

## 2026-10-22 — S8 Unified Attention Sonar measured observer timeout repair
- Isolated replay of the optimized full-size Sonar CLI completed in **17.993s** with full v1/v2 outputs. Production still timed out 4/4 times under the legacy fixed 15s sidecar budget; evidence receipt root-only under scoped-override-20261021.
- Increase only the Unified BS Sonar observer subprocess deadline to **45s**; preserve FAIL_OPEN, no BE/LIVE order authority, unchanged timer/service and all output/registration schemas. 37 focused tests PASS. See docs/operations/SPOT_V4_S8_SONAR_MEASURED_45S_TIMEOUT_20261022.md.

## 2026-10-21 — S8 Sonar owned-state copy-elision benchmark (SOURCE ONLY, NOT DEPLOYED)
- Real Sonar v1/v2 state (73,976 / 40,539 registrations): tracker compute 2.891→0.763 s (3.79x), 1.757→0.525 s (3.35x); identical summary SHA digests and 37 focused tests PASS. No state writes, no Binance request, no timeout extension or service change.
- Default defensive deepcopy remains; only CLI-owned JSON dicts opt in. Large snapshot serialization and fixed 15s sidecar deadline still require isolated full-path evidence before release. Issue #1438 remains open; see docs/operations/SPOT_V4_S8_SONAR_OWNED_STATE_PERFORMANCE_20261021.md.

## 2026-10-21 — S8 P0.12B stale prior auto-resume admission guard (HOLD)
- A previous real scoped maintenance trial at 14:50:04Z left an independent `spot-s8-p012b-resume-20261021145004.timer` still active even after all three BS/PAPER/Macro timers resumed. A new checkpoint started during this pending auto-resume could suffer unexpected producer reactivation during its copy. Never cancel this other session's failsafe automatically.
- Extended P0.12B pre-stop `assert_no_uncontrolled_spot_timers()` to reject active/transitional prior P0.12B resume timers and unknown state **before** arming a new failsafe or stopping/copying. Existing foreign Spot timer gate unchanged; 55 tests + 12 subtests PASS after PR #1434 post-drain rebase, live rootless metadata-only gate returns `P012B_PENDING_PRIOR_AUTO_RESUME`. No systemd/ledger/trading change.
- This is not a multi-session atomic lock nor a complete scheduler/writer graph; the prior 31-root rehearsal failed closed and full backup, Telegram continuity, OS isolation, WATCH v1.1 release remain HOLD. See docs/operations/SPOT_V4_S8_P012B_PRIOR_AUTO_RESUME_TIMER_ADMISSION_20261021.md.

## 2026-10-21 — S8 P0.12B foreign Spot timer declared write-scope audit (HOLD)
- Added read-only, non-root unit/entrypoint SHA-pinned and systemd scope inspector for four active unscoped timers (Custom Signal, healthcheck, ETF Flow, FRED Daily). Cross-checked 31 P0.12B research roots plus protected Micro / legacy Telegram roots: **4/4 declared writable directories disjoint** and unit SHA/config check PASS.
- **Three root-run units still expose CAP_SYS_ADMIN**; declarative ReadWritePaths alone is not transitive write-process proof. Cron, subprocess outputs and Telegram dedup/effects unresolved. Tool is hardwired to exit 4/HOLD with no production systemd, copy, trading, Web, or WATCH v1.1 changes. New 14 isolated tests PASS; see docs/operations/SPOT_V4_S8_P012B_FOREIGN_TIMER_DECLARED_WRITE_SCOPE_AUDIT_20261021.md.

## 2026-10-21 — S8 P0.12B unscoped live Spot timer admission guard (NO-GO)
- VPS read-only systemd audit originally found **five additional active/enabled Spot timers** beyond the two BS/PAPER timers; PR #1430 added Macro Daily as a third controlled timer, leaving **four unscoped active timers**: Custom Signal, its healthcheck, ETF Institutional Flow, FRED Daily, Macro Daily. Idle oneshot services can restart from an active timer during a multi-GiB backup; cross-writer closure is not established.
- Added pre-stop read-only `assert_no_uncontrolled_spot_timers()` to the P0.12B checkpoint operator. Unscoped active/activating timers fail closed before failsafe arming, timer stop or copy. Unknown state/incomplete timer inventory also blocks. Combined **45 tests + 7 subtests PASS**, real metadata-only gate **HOLD (4 uncontrolled active)**; no runtime change.
- Previously staged inactive P0.12B source at /opt/bottrade-spot/rollback/p012b-31roots-inactive-286892fad37340dc2ca819b57be682c83c9dbe02 is superseded and remains DO_NOT_EXECUTE. No checkpoint, cutover, cron/foreign-writer closure or order authority. See docs/operations/SPOT_V4_S8_P012B_FOREIGN_SPOT_TIMER_PRESTOP_GATE_20261021.md.

## 2026-10-21 — L0/S8 real Native WATCH root snapshot and isolated restore PASS (no cutover)
- Operator on exact pinned Git source + root-owned checkpoint PASS: native WATCH chain 4 archives + 1 active = 5 files, 32,832,089 bytes, 1,182 signed-checksum receipts, SHA/mode ownership and dedup verified. Snapshot metadata SHA256 `96ed9b9dcbc2da323a3aff5e45ef618c2ebd46aa4bf9295e20726f7f1b73dcc5`.
- SentinelX sudo independently verified root snapshot then replayed real data into a disposable root-private directory, 5/5 byte-parity and native release validator 1,182/1,182 receipt identities PASS (32 active); temporary replay removed. Root and systemd access proven, but neither complete BS rollback nor OS network isolation, Web dual-schema read, WATCH v1.1 source/cutover approval is proven. No production mutation, trading, LIVE or BE authority. Details docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_REAL_ROOT_REPLAY_20261021.md.

## 2026-10-21 — L0/S8 guarded Native WATCH owner-locked snapshot (SOURCE ONLY)
- Implemented root-only, explicit opt-in WATCH native ledger-chain snapshot operator. It uses the existing Opportunity owner flock shared/nonblocking, copies the numbered archives and active JSONL into an exclusive root-private directory, releases the owner lock and then validates full SHA/receipt dedup integrity. No producer/timer, order, Web, READY or PAPER changes.
- VPS non-root test suite 13/13 PASS and production-name preflight finds 4 archives; actual root-copy NOT EXECUTED. Coherent *full BS* state snapshot, isolated production restore, writer OS/network isolation, source/venv approval and Bottrade Web dual-reader remain HOLD. See docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_LOCKED_SNAPSHOT_V1_20261021.md.

## 2026-10-21 — WATCH v1.1 isolated rollback simulation (L0/S8; no production cutover)
- Added a fully ephemeral, fixture-only snapshot-and-restore rehearsal for native WATCH v1.0-style ledger plus service/timer/pointer with 13 fail-closed tests (writer drain, append preservation, corruption, and trust boundary); no live files or systemd affected.
- VPS non-root QA 13/13 PASS; actual coherent ledger recovery, OS signed-order prevention, independent root source admission, new venv and native Web dual-reader remain HOLD. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_ISOLATED_ROLLBACK_REHEARSAL_20261021.md.

## 2026-10-21 — Capital Rotation P0 guarded D1 private backup directory (SOURCE ONLY)
- Audited initial BTC Oct6–9 one-shot D1 attempt: backup operation failed closed because shared receipt parent /var/backups/spot-v4-cr-d1-tranches is 0755 while writer requires private root-owned backup root. Actual approved recovery succeeded using separately protected 0700 scoped backup; the default guarded operator still had the latent error.
- Set default backup to a NEW dedicated 0700 root-owned child, reject symlinks and preexisting untrusted backup roots without chmod or bypass. Original disk/load/RAM thresholds, exact Git SHA, 1–4-day writer/restore semantics, existing service/trading unchanged. 70 focused tests +3 subtests PASS.
- No D1 archive writes or pending Oct10–20 recovery. docs/operations/SPOT_V4_CR_P0_D1_PRIVATE_BACKUP_ROOT_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 source preapproval OS + rollback inventory (HOLD)
- Implemented strictly read-only gate re-verifying complete 2958 source/SHA cohort and one WATCH delta, inventoried five active/disabled systemd units and Web 8877 drop-in SHA plus original bridge/writer/reader/venv/ledger. 17 new hermetic tests PASS.
- Real root-only 0600 report: SOURCE VERIFIED and RECOVERY INVENTORY VERIFIED, but HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK. Active Unified BS service still User=root, PrivateNetwork=no, IP egress not denied, no AF_UNIX restriction. Existing growing ledger SHA is a point-in-time observation, NOT a recoverable backup or signature verification.
- No source root approval or /opt candidate, no pip/venv/restart/trade/rollback. Webanalisa 8866 disabled, Bottrade Web 8877 FRESH. Details docs/operations/SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 immutable source admission gate, root approval HOLD
- Implemented exact root-only complete-app SOURCE admission operator with read-only default preflight. It rehashes all original 2,958 file SHA/modes, 2,958 protected private snapshot hashes and one reviewed WATCH v1.1 delta. Explicit future stage-source-only requires separate private root approval forbidding venv/service cutover/live orders and Linux atomic no-replace publication.
- Actual VPS preflight verified source 2,958/2,958 and 2,957 unchanged, but returned HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT. Source was NOT promoted into /opt; 19 new hermetic safety tests PASS. No pip/venv/active runtime or Webanalisa 8866 change.
- See docs/operations/SPOT_V4_L0_S8_WATCH_V11_INERT_FULL_APP_RELEASE_ADMISSION_20261021.md; executable L0/S8/rollback and Bottrade Web native reader-first remain HOLD.

## 2026-10-21 — L0/S8 WATCH v1.1 complete root-private 2,958-file source-only snapshot
- Added strict read-only-input, root-only inert full-app source snapshot builder that pins exact original immutable release full-tree SHA, all 2,958 file hashes/modes, and the existing 21-module source-only review. Exactly ONE file changes: native WATCH v1.1 builder; all 2,957 others retain original immutable release bytes. No newest Git market/egress drift included.
- Created private audit staging app/ and 0600 S8_FULL_APP_FILES.sha256.json (SHA 30137c769f...), separate NO-AUTHORITY source receipt. Independently post-verified 2,958/2,958 hashes and single delta. Thirteen hermetic tests PASS. No /opt candidate release, venv, installer, bridge, service, Webanalisa or trading mutation.
- Source snapshot PASS is NOT S8 release approval. Need independent immutable full release staging and mode/credential/rollback review, separate VENV-only approval and Bottrade 8877 native reader-first release. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_COMPLETE_INERT_APP_SOURCE_SNAPSHOT_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 VENV-only offline operator source and preflight HOLD
- Added explicitly opt-in root VENV-only executable operator source with default READ-ONLY preflight. It validates pinned original offline installer plan, 18 wheel bytes/lock, exact Python binary and NEW immutable full-app 2,500+ file SHA manifest plus separate root-owned VENV-only operator approval. No automatic source staging, trading or service cutover.
- Original VPS preflight correctly HOLDs with new complete release source absent and independent operator approval absent. No pip/venv installation; 15 synthetic unit tests PASS. Audit receipt root-only 0600. Full source, trusted native/ELF, OS S8/credential/rollback and Bottrade 8877 reader-first remain HOLD.
- Ops docs/operations/SPOT_V4_L0_S8_WATCH_V11_VENV_ONLY_OPERATOR_INSTALLER_20261021.md. Webanalisa 8866 OFF, original BS and Signal Dev unchanged.

## 2026-10-21 — Capital Rotation P0 canonical backfill dry-run is truly read-only
- Existing one-shot Binance archive backfill wrote universe.json before checking --dry-run, silently overwriting audit receipts even in inspection mode. Fixed ordering: dry-run prints model/plan and explicit NOT_WRITTEN status without creating or overwriting state files. Actual backfill keeps existing universe.json writer intact.
- Two direct isolated process negative tests prove no new directories and unchanged preexisting universe/latest_summary receipts; 60 focused original history/DQ1B/operator regressions PASS. No data production writes, no new collector/scheduler/cost/order.
- Source/immutable release QA runbook: docs/operations/SPOT_V4_CR_P0_TRUE_DRY_RUN_20261021.md. Disk/load original D1 writer gate remains HOLD.

## 2026-10-21 — L0/S8 WATCH v1.1 default PEP 508 dependency graph verified; executable HOLD
- New no-install source-only wheel dependency gate re-verifies 18 actual wheel SHA/4360 RECORD checks, parses 128 Requires-Dist declarations for CPython 3.14.4 Linux x86_64. All 13 active required dependency edges satisfy the pinned 18-wheel set; 115 optional/conditional inactive, ZERO missing or version conflicts.
- 17 hermetic tests PASS for markers, extras, Requires-Python, missing/wrong versions, invalid metadata and pinned install plan. Root protected 0600 report PASS_18_WHEEL_DEFAULT_PEP508_GRAPH_REVIEW_ONLY. No pip, venv, release or original production effect.
- Full S8 native/ELF/egress, final-path installer, Web 8877 reader-first and rollback remain HOLD. Webanalisa 8866 stays disabled. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_PEP508_DEPENDENCY_CLOSURE_20261021.md.

## 2026-10-21 — Capital Rotation P0 guarded D1 exact trusted Python preflight
- Audited protected one-shot D1 operator child interpreter. System /usr/bin/python3 lacks pandas, causing canonical archive downloader import failure after resource gates open; existing root-owned venv has pandas/numpy/requests. Add root+immutable dependency tree verification, isolated prebackup original producer import probe, fixed trusted interpreter and sanitized child environment.
- Existing Git SHA/source-trust, max 4 days/10 symbols, dual disk/load/RAM gates, all-month rollback and original PAPER/READY/BE/Telegram/LIVE remain unchanged; no source archive writes. 65 tests + 3 subtests PASS.
- 2026-10-21 retention: QA groups 1–5 archived/retired with byte-level comparison; group6 verified archive but source not retired due safety gate; groups7–8 pending, existing resource HOLD. See docs/operations/SPOT_V4_CR_P0_D1_TRUSTED_PYTHON_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 source-bound offline INSTALL PLAN (no install)
- Added on-demand SOURCE-ONLY offline installer planner: rehashes the complete 21-file original-preserving native WATCH v1.1 source overlay, requires exact reviewed Git HEAD, and re-runs the actual 18-wheel binary SHA+4360 RECORD checks. Generates a protected 0600 fully hashed 18-package pip requirements file and strictly offline pip argument REVIEW plan, but NEVER executes pip or creates an executable release.
- Deterministic new candidate ID b6834f67acda092a53fa57bb9180762a8ad8f3fa is absent under /opt. Ten new hermetic unit tests PASS; real protected VPS plan and requirements checksum verified. S8 executable/rollback, dependencies, Bottrade Web 8877 reader-first remain HOLD. Webanalisa 8866 OFF.
- Ops: docs/operations/SPOT_V4_L0_S8_WATCH_V11_SOURCE_PINNED_OFFLINE_INSTALL_PLAN_20261021.md.

## 2026-10-21 — P0 Capital Rotation D1 protected operator standalone monthly backup inventory
- Post-merge root-only staging of original all-month rollback code discovered an avoidable transitive `pandas` import when calculating monthly file targets via the full historical market package. Corrected to pure bounded calendar-month arithmetic local to the existing D1 operator; target set and all previous source/resource/backup controls unchanged.
- Regression now asserts a bare `/usr/bin/python3 -S` interpreter can inventory Oct→Nov and Dec→Jan backup partitions with no third-party imports. 62 focused tests +3 subtests PASS; original Capital Rotation archives/PAPER/Web unchanged.
- Source-only deployment and exact protected root SHA staging require separate gate; D1 archive writes still HOLD while load/disk fail. See docs/operations/SPOT_V4_CR_P0_D1_MULTIMONTH_ROLLBACK_20261021.md.

## 2026-10-21 — L0/S8 actual 18 historical wheel binary hashes and RECORD verified
- Protected P2A staging holds 18/18 actual root-owned, read-only wheel binaries with exact reviewed G2 historical SHA256 hashes; ZIP CRC, package METADATA/compatibility tags PASS, 4360 internal wheel RECORD file SHA hashes verified. Unlike prior source-only declaration check, the actual archive bytes are now inspected.
- New fail-closed no-install wheel binary audit plus 11 synthetic negative/positive tests PASS; protected 0600 evidence PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY, release_approved=false. Does not imply publisher signature or runnable new S8 candidate.
- Historical db637 installer cannot be executed for WATCH v1.1. Need new release-specific source-pinned offline installer, trusted executable/venv/OS S8/rollback and Web 8877 reader-first. Original BS and Webanalisa unchanged. Details docs/operations/SPOT_V4_L0_S8_WATCH_V11_LOCAL_WHEEL_BINARY_ATTESTATION_20261021.md.

## 2026-10-21 — Capital Rotation P0 D1 complete multi-month backup/rollback repair (SOURCE ONLY)
- Found a fail-open rollback coverage gap in original guarded 4-day D1 operator: a tranche across month end could alter two normalized monthly partitions, but backup previously covered only end-month. Protected every inclusive monthly partition using existing iter_months plus per-symbol manifest, preserved original bytes/mode/owner and removed newly created partitions during failure restore.
- Explicitly bounds backup range 1–4 closed days; existing resource gate, trusted source SHA, original producer and authority unchanged. 61 focused tests + 3 subtests PASS, including Oct→Nov and Dec→Jan fixtures.
- Current disk free (~115–116 GiB) and load (>1.5) remain BELOW resource gate; no live history write or cleanup of mixed other-team QA evidence. See docs/operations/SPOT_V4_CR_P0_D1_MULTIMONTH_ROLLBACK_20261021.md.

## 2026-10-21 — L0/S8 WATCH v1.1 historical wheel-hash source compatibility
- Source-only G2 wheel declaration SHA audit: 18 explicit version/SHA rows, embedded LOCK_SHA verifies and all 13 active direct requirements covered; 5 added transitive/tooling pin declarations. NO wheel bytes downloaded/checked, no pip run.
- Historical G2 installer is bound to db637 and cannot be used to install the new WATCH v1.1 source overlay. Added exact-source SHA fail-closed checker and 10 hermetic tests PASS; natural protected report mode 0600. No production runtime change.
- Executable venv/rollback and dual-schema Bottrade Web 8877 reader-first release remain HOLD. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_HISTORICAL_WHEEL_LOCK_REUSE_GATE_20261021.md.

## 2026-10-21 — L0/S8 original WATCH venv shebang relocation HOLD
- Root-only read-only immutable venv inspection: 19 installed distributions, all 13 requirement pins matched, 4843 hashed RECORD files verified, no true digest mismatches, 0 unsafe root-owned DAC/symlink venv entries. Six other installed distributions remain separately subject to dependency provenance review.
- Twelve of twelve venv/bin command wrappers and historical pyvenv.cfg command still point to previous release 3b433d67 rather than active ae933d84. Current Stage direct Python prefix matches active; do not infer a trading fault. NO venv edits.
- New exact-hash offline venv integrity gate, 11 tests PASS, root-only corrected report mode 0600. Supersedes exploratory zero-byte/digest false positives. Need new path-correct independently pinned executable venv, full S8/rollback and Web reader-first release. Runbook docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_VENV_RELOCATION_AND_ROLLBACK_GATE_20261021.md. No runtime change.

## 2026-10-21 — Capital Rotation P0 guarded one-tranche D1 operator (SOURCE ONLY; PROD HOLD)
- Added a one-shot fail-closed original-owner D1 recovery operator which invokes existing Binance Spot Capital Rotation backfill with `1d`, one worker, no REST tail and at most four closed UTC days/ten symbols. It requires exact previous cutoff and eight causal closed daily bars, original CPU/RAM/disk guards, root protected immutable Git release, exact SHA, explicit acknowledgement and backup of original D1 monthly partition/manifests.
- Includes atomic original byte and ownership/mode rollback on write or verification failure, separate operator lock and per-tranche checkpoint requirement. Source preview on real BTC/ETH Sep/Oct files PASS; resource gate still HOLD (load1 >1.5, free disk <120GiB); no market requests or archive writes performed.
- 51 focused tests PASS across new operator, legacy DQ1B, history and month-boundary plan. Production deployment NOT attempted. Details: docs/operations/SPOT_V4_CR_P0_GUARDED_D1_TRANCHE_OPERATOR_20261021.md.

## 2026-10-21 - L0/S8 minimal inert WATCH v1.1 source-only overlay
- Built private source-only overlay from original immutable BS Stage imported local modules, replacing ONLY reviewed WATCH v1.1 module; exact 21 original vs 21 candidate closure and one intended change. No full Git market/egress/telemetry drift.
- Original bridge, five pins, Git HEAD, WATCH schema/hash and added-only re import attested; manifest 0600 under protected audit staging; no venv/executable release or live source change. Nine new focused hermetic tests PASS.
- L0/S8 and L2 still HOLD/PARTIAL pending independent complete executable/S8/rollback and native Web reader-first release. Details docs/operations/SPOT_V4_L0_L2_MINIMAL_WATCH_V11_INERT_SOURCE_OVERLAY_20261021.md. No service changes or Webanalisa activation.

## 2026-10-21 — L0/S8 WATCH v1.1 transitive local Python dependency review HOLD
- Prior five-file bridge source pin scope was insufficient for full executable parity. Original Stage static import closure has 21 local Python modules vs Git 22; three unreviewed existing transitive source drifts (client, causal market context and S8 market-only egress) and one newly imported telemetry module, beyond the planned WATCH builder v1.1.
- Added read-only AST recursive local import closure gate, explicitly pinned original bridge/source/current Git HEAD; ten focused negative-control tests PASS. Protected actual VPS receipt mode 0600 returns HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED. Not a full venv/native extension/security attestation.
- No runtime release, service/timer or Webanalisa change. BS, Signal Dev, Bottrade Web continue; release needs reviewed minimal dependency manifest, S8 validation, compatible Web native reader first, rollback. See docs/operations/SPOT_V4_L0_L2_NATIVE_WATCH_TRANSITIVE_DEPENDENCY_GATE_20261021.md.

## 2026-10-21 — Capital Rotation P0 source-only D1 month-boundary repair and 4-day chronological plan
- Fixed original on-demand DQ1B archive reader month-window selection: on Oct 21 it previously loaded only October despite existing Sep/Oct cross-month closed D1 candles. Read current plus prior 2 calendar months; canonical UTC close/continuity, scope and resource guards stay intact.
- Added zero-write, zero-network Capital Rotation D1 chronological tranche preview (4+4+4+3 missing closed UTC days for Oct 6–20 BTC/ETH), with source cutoff/8-candle tests and explicit `execution_allowed=false` even on healthy input. Original 15-day DQ1B execution remains HOLD because original max total gap=4, load1 >1.5 and disk <120 GiB.
- 27 focused tests PASS including existing guarded DQ1B regression. No producer, systemd timer, market archive, Web 8877, READY/PAPER/BE/Telegram or live order changes. Plan: docs/operations/SPOT_V4_CR_P0_D1_TRANCHE_PREVIEW_20261021.md.

## 2026-10-21 — L0/S8 L2 WATCH v1.1 one-file immutable candidate delta source review
- Bounded exactly-one-pinned-Stage-builder-change audit vs original root-owned immutable v1.0 WATCH active release. Four other bridge-pinned Stage files are byte-identical to current Git, and only original native WATCH source changes to bounded causal diagnostic schema v1.1. Active Bottrade native reader remains v1.0-only, so runtime release is still HOLD.
- Added standalone fail-closed offline one-file-delta gate and 11 focused tests PASS including 3 old/new pure-builder parity cases and private mixed v1.0/v1.1 append-only receipt ledger continuity, no market orders or live sources. Pure original v1.0 source preserved in an exact SHA-pinned test fixture.
- Protected audit (0600) PASS_ONE_PINNED_STAGE_BUILDER_DELTA_REVIEW_ONLY: no release authorization or production cutover. New immutable Stage+Web coordinated L0/S8 acceptance/rollback still OPEN. Details docs/operations/SPOT_V4_L2_WATCH_V11_SINGLE_PINNED_DELTA_REVIEW_20261021.md.

## 2026-10-21 — Capital Rotation P0 archive freshness truth in existing trusted Web (READ-ONLY)
- Added bounded UTC D1 source-memory freshness read model to existing Capital Rotation Web 8877. Reads existing BTC/ETH monthly normalized D1 files and memory provenance without external requests, changes to root PAPER producer, or rerunning data collector. Displays stale memory and BTC/ETH daily gap; marks 7D breadth NOT READY while evidence stale.
- Real VPS read-model QA at 2026-10-21: last closed BTC/ETH D1 on Oct 5, expected Oct 20, lag 15 days; memory snapshot Oct 5 (~15.3 days). 1H RS and ROT/IGN/authority remain unchanged.
- Backfill **HOLD** under existing DQ1B thresholds: load1 1.83 above 1.5, disk free 116.6 GiB below 120 GiB, and 15-day backlog above max four closed days. No forced source writes or new timer/collector.
- Source tests, static JS, protected Web release and runtime acceptance documented in docs/operations/SPOT_V4_CR_P0_D1_FRESHNESS_WEB_20261021.md.

## 2026-10-21 — Exact original immutable Stage WATCH bridge source identified
- Corrected prior assumed app-path owner. Active Unified BS original parent invokes a pinned root-owned native WATCH bridge and immutable release ae933d84a15888a24151c02f83310042b1e15a3d; 5/5 bridge source pins PASS. Actual native Stage schema is v1.0; original signed WATCH keeps advancing.
- Enhanced offline preflight with optional active bridge AST/release pin validation and same-executable Stage path. Four additional tests PASS, total 13 focused PASS. Real protected preflight v1.1 still HOLD because active Stage and Bottrade native reader are older than Git v1.1/dual-schema, not because effective Stage owner is unknown.
- No mutable release updates, restarts, original BS/Signal Dev or Web 8877 changes, Webanalisa 8866 activation, market API or orders. Operations documentation: docs/operations/SPOT_V4_L2_WATCH_V11_RUNTIME_RELEASE_PIN_GATE_20261021.md. L2 PARTIAL.

## 2026-10-21 - L0/S8 original native WATCH v1.1 runtime pin gate: HOLD
- Audited natural original BS and Web active runtime vs merged L2 WATCH v1.1 source. Existing Stage module unresolved at presumed BS app path while legitimate legacy v1.0 receipts continue; Bottrade Web current reader still v1.0-only. No blind writer or Web source replacement.
- Added explicit-argument offline fail-closed Stage/reader SHA256 and signed WATCH receipt verification utility, 8 new stdlib regression tests PASS. Real VPS gate HOLD (producer unresolved, Web SHA mismatch; signed legacy v1.0 PASS). Protected audit mode 0600.
- Neither S8 release authority nor actual source owner was proven; no Bottrade service restart, no Webanalisa start, no Binance orders or READY/PAPER/BE/LIVE change. Roadmap L2 still PARTIAL. Details: docs/operations/SPOT_V4_L2_WATCH_V11_RUNTIME_RELEASE_PIN_GATE_20261021.md.

## 2026-10-21 — Capital Rotation P0 Web-only live RS 1H/BTC observation
- Existing trusted presentation Web 8877 now has a source-only read model for current strict causal UMC 1H coin-vs-BTC RS (percentage points); separate from producer Live RS score, ROT/IGN, states and execution authority. No new scanner/collector/timer or paid API.
- Available in Capital Rotation table, detail and Copy Detail with status/time/source metadata; explicit MISSING/STALE/FUTURE/UNVERIFIED; cache-busted JS v7. Source tests and isolated real VPS GET handler acceptance; root-protected presentation staged release subject to actual deployment gate.
- Original root PAPER sidecar, READY/PAPER/Telegram/BE/LIVE and historical replay unchanged; P0 producer/writable root original source trust still HOLD. Operations: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_WEB_RS_OBSERVATION_20261021.md.

## 2026-10-21 — Capital Rotation P0 root source-trust closure gate (SOURCE ONLY)
- Extended the existing RS-only staging trust preflight beyond writable parents: now scans original PAPER Python and bytecode trees for effective SentinelX writes, non-root-owned code, group/world-writable files, symlinks and writable caches. Exact production scan: 923 Python/bytecode/extension source files; 827 directly writable, 495 non-root-owned, 760 group/world-writable (overlapping categories); seven writable source directories.
- 50 focused Capital Rotation/RS/negative-security tests PASS. Original application, ACLs, Web 8877, service/PAPER timer, READY/Telegram/BE/live orders unchanged. Root source trust is still **HOLD**; requires independently verified root-owned protected release before scoped RS cutover.
- Release note: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_RS_ONLY_SCOPED_RELEASE_20261021.md.

## 2026-10-21 — L2 native WATCH schema 1.1 causal geometry reason source-only
- Original SMC already produces status_reason, but native Stage 14-pattern/three-lane receipt previously dropped it. Add source-exact individually causal bounded code to per-pattern native WATCH v1.1.0; no reinterpretation, geometry/strategy/admission change or permission for READY/PAPER/BE/LIVE.
- Original native receipt audit now preserves immutable legacy v1.0 and validates future v1.1 diagnostics fail-closed. Five native source projection + eleven offline archive integrity + four Bottrade native WATCH read-model compatibility test methods PASS; real original source 944/944 legacy receipts PASS, while SYMMETRICAL_PENNANT still lacks natural non-UNAVAILABLE evidence and CUP_AND_HANDLE has no natural CONFIRMED.
- **SOURCE ONLY; coordinated Stage writer + Bottrade native WATCH read-model release HOLD** until separate L0/S8 immutable cutover. All Bottrade services untouched and running; Webanalisa port 8866 remains disabled. Runbook docs/operations/SPOT_V4_L2_SOURCE_GEOMETRY_REASON_OBSERVABILITY_20261021.md. Roadmap L2 PARTIAL, then L3/L4.

## 2026-10-21 — Capital Rotation P0 RS-only legacy compatibility candidate (SOURCE ONLY; PROD HOLD)
- Staged a two-file **existing Capital Rotation** compatibility repair against exact audited old production SHA: reuse original canonical causal Unified Market Context RS, with no additional API, code owner, collector, trading action, or parallel scheduler. 390 coins/20 sectors retained; candidate RS coverage 0→68; all unrelated live components identical; research state changed for only 1 candidate in a fixed-T0 replay.
- 47 focused regression and negative-causality tests PASS. Scoped release preflight explicitly identifies original root PAPER code directory ancestors as writable by SentinelX UID 994. **DEPLOY HOLD**: root-trust gate fails, so no app files, systemd timer, ACL, PAPER, READY, BE or live orders changed. Details: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_RS_ONLY_SCOPED_RELEASE_20261021.md.

## 2026-10-21 — L1/L2 14-pattern native receipt integrity and natural-coverage checkpoint
- Independently audited 930 original native WATCH receipts across four current/rotated source shards. SHA256 uniqueness, Opportunity/Generation/MarketContext identifier shape, per-timeframe 14 labels, causal close/confirmation time and no READY/PAPER/BE/LIVE authorization all PASS.
- 14/14 source labels present; only 13/14 have natural non-UNAVAILABLE statuses and 12/14 ever CONFIRMED in this repeated-observation cohort. SYMMETRICAL_PENNANT has no non-UNAVAILABLE case; CUP_AND_HANDLE has failures but no confirmations. L1/L2 source integrity PASS, full natural geometry acceptance PARTIAL.
- Added offline ops receipt validator and 9 passing negative-control unit tests; no live source, collector, scheduler, Bottrade service or Webanalisa change. See docs/operations/SPOT_V4_L1_L2_14_PATTERN_NATIVE_RECEIPT_INTEGRITY_20261021.md.

## 2026-10-21 — Capital Rotation P0 root-owner wiring proof and 7D data gap (SOURCE ONLY)
- Enhanced existing one-shot P0 diagnostic: SHA-256/AST attestation proves original production Capital Rotation runner does **not** pass causal Unified Market Context into Live RS; no original code execution, new producer, scheduler, API request or runtime mutation.
- Isolated exact-source runner dry-run: 390 candidates / 20 sectors, 69 valid UMC RS, 68 scored candidate RS, research authority NONE. New source also emits breadth 1H/4H/24H with low sector denominator coverage; 7D 0/20 and all 406 cache symbols stale. Original production root PAPER sidecar remains unchanged.
- 40 focused tests PASS; production cutover HOLD pending exact trusted release/rollback/natural-cycle proof. Source acceptance: docs/operations/SPOT_V4_CAPITAL_ROTATION_P0_PRODUCER_WIRING_SOURCE_ACCEPTANCE_20261021.md.

## 2026-10-21 — Three-lane roadmap exact current source gate, no runtime change
- Re-focused P0–P5 L4/P2-A on the 8-stage/14-pattern/FAST-MEDIUM-SWING owner contract instead of BE execution filters. Audited original P6/P7/P8 and MEDIUM/SWING parent, timing and target source at current producer timestamps.
- Source shows one MEDIUM APT parent WAIT for an exact child P6 `WAIT_GEOMETRY`, no current SWING parent; early Phase5 WAIT yields null Lane and is not evidence of a lane defect. Existing original 13 P8 READY payload rows have canonical BS authority but are not automatically active entry plans.
- 80/80 existing focused Git L4 pattern, parent thesis, lane timing and native target/exit tests PASS. No source changes, no Binance requests, runtime changes, new scheduler, READY/PAPER/BE/LIVE/order mutation or Bottrade service restart. Webanalisa on 8866 remains disabled; Bottrade Web 8877 stays enabled.
- Operations/acceptance: docs/operations/SPOT_V4_THREE_LANE_CURRENT_COHORT_GATE_20261021.md. Terminal forward gate HOLD, not P2-A completion.

## 2026-10-21 — Capital Rotation V2 P0 runtime-evidence diagnostics (SOURCE ONLY)
- Added a one-shot, read-only Capital Rotation P0 audit that compares original persisted runtime artifacts with the inspected Git source schema, reuses the existing causal Unified Market Context RS validator, checks symbol-specific projection, missing evidence, historical-memory age and existing event-log size. No Binance request, new daemon/scheduler, independent signal engine or separate dashboard.
- Exact VPS snapshot: 390 candidate symbols, 20 sectors, 69 causal UMC 1H RS symbols but 0 Capital Rotation Live RS projections; runtime shadow/live schemas 1.0.0 vs current source 1.8.0/1.7.0; memory anchor 2026-10-05 and events.jsonl ~3.48GB. P0 BLOCKED pending exact runtime/source reconciliation; no automated deploy or cleanup.
- 37 focused pytest checks PASS for P0, Capital Rotation shadow, RS adapter/projection and scoring. Frozen architecture #1/#10/#12 honored; READY/PAPER/Telegram/BE/LIVE unmodified. Roadmap: docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_ROADMAP_P0_P6_20261021.md.

## 2026-10-21 — Existing SOP depth provenance one-function VPS alignment
- One original on-demand depth source function on VPS now matches Git: local REST receipt time, lastUpdateId sequence identifier and depth GET limit. Six no-network depth parity scenarios PASS, original fields/values untouched. No additional API requests, orders, source owners or READY/PAPER/BE/LIVE effects.
- Other Git/VPS SOP runtime differences remain OPEN; not full source sync. SHA and protected rollback/acceptance: docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md. P2-A PARTIAL.

## 2026-10-21 — P2-A existing on-demand SOP L100 budget helper runtime compatibility
- Opt-in explicit quote-budget Decimal L100 ask research is activated on the original VPS on-demand SOP analyzer via narrow one-file compatibility graft, not whole-file Git replacement; active hash 0a22baaf1408f8cb43cc83820ffdd1ff76d1566df0af7f9cb0ced9f8b9d43b0e.
- All 29 unrelated original functions AST-identical; default original output parity PASS; 8 compatible new and 15 prior SOP direct test case executions PASS, plus mocked original one-request/no-network acceptance.
- No default nominal, live Binance call, order, scheduled component or READY/PAPER/BE/LIVE effect. Full preexisting Git/VPS script drift remains OPEN and no real depth/fee/filter/net R:R acceptance claimed.
- Operations proof: docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md. P2-A PARTIAL.

## 2026-10-21 — P2-A optional explicit-budget Spot L100 visible ask sweep (SOURCE ONLY)
- Extended the existing on-demand SOP analysis packet only when a human provides a positive quote-asset budget. Pure Decimal limited-L100 ask sweep reuses the already fetched depth JSON with zero additional Binance requests, fees, filters or trading mutations.
- Gross modeled snapshot-only VWAP/impact are explicitly NOT real fill, price guarantee, exchange event-clock, slippage net of fees or actionable R:R. Uncovered L100 quote budget returns WAIT with no fictitious complete VWAP; no budget means original output unchanged.
- 9 new and 15 original SOP regression test executions PASS via minimal pytest shim (native VPS pytest unavailable), NOT full pytest.
- **Production HOLD:** current VPS SOP packet script SHA differs materially from canonical Git and must not be overwritten. Runbook docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md. P2-A PARTIAL.

## 2026-10-21 — P2-A best-level P6 quote size and source-stamp age
- Read-only exact original P6 quote now surfaces bid/ask base quantity, best-level quote-asset notional and delta from BS pre-request observed_at marker to P6/Web evaluation; explicitly NOT exchange event timestamp or actual quote freshness.
- Original entryable-only quote collection and WAIT/not-requested policy unchanged; depth, size slippage, exchange filters, fee/net RR and executable order remain UNVERIFIED. No new source owner, API request, BUY, READY/PAPER/BE/LIVE or Telegram change.
- Eight new plus previous focused source/READY regressions; operational runbook docs/operations/SPOT_V4_P2A_TOP_BOOK_QUOTE_AGE_BASE_QTY_20261021.md. P2-A remains PARTIAL.

## 2026-10-21 — P2-A original causal P6 resistance room observation
- Added exact original BS source 5m active resistance zone room and original resistance-entry gate state to P2-A existing Web read model, never changing trade classification, ranking, READY/PAPER, or liquidity collection.
- Nine new plus 26 prior focus tests PASS. Full staged adapter snapshot against natural VPS sources PASS; original source 5m room visible only with strict current identity and causal zone timestamps. Source quote absence on WAIT remains NOT_REQUESTED, not a liquidity failure.
- See docs/operations/SPOT_V4_P2A_EXACT_P6_RESISTANCE_ROOM_20261021.md. P2-A PARTIAL.

## 2026-10-21 — P2-A original P7 research RR vs room proxy
- Web read-model now independently checks P7 research TP1 price/return/RR against source-qualified P6 entry/risk, exact Opportunity/Generation/MarketContext and qualification ID. Room proxy remains RESEARCH_ANNOTATION/NOT_USED_FOR_DECISION and cannot become trade veto.
- Same original source gaps/ranking, best_coin_now, READY/PAPER/BE/LIVE, Binance calls and Telegram unchanged. 8 new + 18 prior focused tests PASS. Runbook docs/operations/SPOT_V4_P2A_P7_RR_VS_ROOM_PROXY_20261021.md. P2-A remains PARTIAL.

## 2026-10-21 — P2-A exact qualified P6 structural risk read-model
- Exposed optional ORIGINAL P6 qualified research structural risk reference (entry, causal 5m invalidation, selected risk) only with exact current Opportunity+Generation+MarketContext and research authority. Invalid source/stale join/nonfinite or inconsistent risk omits evidence.
- Explicit NOT executable SL, RR not established by P6, no best coin or READY/admission change. Risk/room/flow/quote completeness remains HOLD.
- 7 new P2-A risk regressions plus prior P6 and P0 tests; runbook docs/operations/SPOT_V4_P2A_SOURCE_EXACT_QUALIFIED_RISK_OBSERVATION_20261021.md. Web-only, no BS/BE/LIVE mutation.

## 2026-10-21 — P2-A original Sonar MISSING as-of consumer provenance
- Added audit-only missing_sonar_asof nested on existing FAST active diagnostic: original gate Sonar snapshot age and verified current Strength episode relative to immutable READY. Later Sonar data never backfills admission.
- No original READY/PAPER/BE/LIVE, Signal Dev runner S8, Sonar quality gate, market request or order changes. Six new and 17 previous regression tests PASS. See docs/operations/SPOT_V4_P2A_SONAR_MISSING_ASOF_CONSUMER_20261021.md.

## 2026-10-20 — P2-A original active FAST gate diagnostics
- Added audit-only active_gate_diagnostics to existing FAST lifecycle, limited to active current-strength READY episodes; historical READY excluded and active-missing Sonar decision preserved.
- Original rows, counts, gate, PAPER admission, READY immutability, ranking and BE/LIVE unchanged. Five new + seven original + five Phase-8 consumer regression tests PASS.
- Runbook: docs/operations/SPOT_V4_P2A_ACTIVE_FAST_GATE_DIAGNOSTICS_20261020.md. P2-A remains PARTIAL.

## 2026-10-20 — P2-A Phase-8 immutable READY vs Signal Dev consumability audit
- Corrected source interpretation: Phase-8 issued immutable ETHFIUSDT READY at 12:40:01Z after Phase-6/7; ten current-opportunity READY signals matched exactly to Signal Dev but were historical/inactive under the current FAST episode admission, with zero newly PAPER-admitted signals. Web exact READY 0 does not imply no original BS READY issuance.
- Added five model-only regressions for historical immutability, active missing decision coverage, older-generation suppression, covered WAIT and newer-generation admission isolation. No trading source changes and no Binance, PAPER/BE/LIVE/threshold mutation.
- Root-only acceptance receipt and roadmap conclusions: docs/operations/SPOT_V4_P2A_PHASE8_SIGNAL_DEV_READY_AVAILABILITY_AUDIT_20261020.md. P2-A remains PARTIAL.

## 2026-10-20 — P2-A original Phase-6 qualification blocker telemetry
- Source audit confirms Phase-6 zero qualified research candidates and Phase-7 WAIT_FINAL_QUALIFICATION, due to current market/Lane/entry gates rather than a proven Web SL/RR computation defect.
- Added read-only native P6 latest_summary entryable-only funnel with qualified/blocked, per-status/reason counts and original Opportunity+Generation audit identities. No change to P6 registry, READY/PAPER/BE/LIVE, market/quote requests or owner service.
- Four source diagnostics regressions PASS. See docs/operations/SPOT_V4_P2A_PHASE6_BLOCKER_TELEMETRY_20261020.md; P2-A remains PARTIAL.

## 2026-10-20 — P2-A Trade Board JS immutable-cache delivery guard
- Original Web app.js was served with immutable one-year cache and reused an old query version. Bump only the script query version in original index.html so users load the source-verified P6 WAIT research presentation. Preserve existing JS path/route, UI semantics, READY/PAPER/BE/LIVE authority, and prior immutable releases. See docs/operations/SPOT_V4_P2A_TRADE_DECISION_BOARD_P6_WAIT_EVIDENCE_20261020.md.

## 2026-10-20 — P2-A Trade Decision Board source-exact P6 research WAIT
- Display source-exact BS P6 entry policy/15M–5M readiness as RESEARCH WAIT explanation on existing Board only; no canonical trade SL/RR exists in current native source and no BUY, ranking, filter or action change.
- Legacy discovery canonical_ready=true is not an exact READY identity; current source with missing independent BS/PAPER ID remains WAIT. Fail closed on stale/mismatched/forged evidence, no new market requests.
- 16 Node focused tests, 7 original P6 Python and 4 P0 READY regressions. Runbook: docs/operations/SPOT_V4_P2A_TRADE_DECISION_BOARD_P6_WAIT_EVIDENCE_20261020.md. P2-A remains PARTIAL.

## 2026-10-20 — P2-A exact Generation P6 entry-state read-only source
- Audit verified P6/Market Context can be one natural cycle apart: 67/67 mismatch on asynchronous snapshots, 67/67 exact IDs when coherent. Never join P6 by symbol to force comparison.
- Added strict P2-A optional source-only P6 entry state projection (exact Opportunity + Generation + original MC ID + as-of closed-bar geometry + research authority). Comparator surfaces verified P6 entry timing WAIT states when available but retains best_coin_now=null, no qualified trade ranking, risk/RR and flow gaps and exact READY admission rules. No new owner, fetch, scheduler, order or trade-policy mutation.
- Seven focused negative/positive regressions plus four existing P0/P2-A READY tests. Runbook: docs/operations/SPOT_V4_P2A_EXACT_GENERATION_P6_ENTRY_EVIDENCE_20261020.md. P2-A remains PARTIAL, not full promotion.

## 2026-10-20 — P0/P2-A prevent unverified current READY claims in candidate explanations

- Audited canonical READY→Signal Dev: 181 FAST admission rejects largely comprise 173 inactive historical generations, 4 suppressed episodes and 4 temporary waits; active Sonar decision coverage 4/4. No permission to bypass protective PAPER admission. Live P2-A comparison has 67 protected candidates, 4 Primary4 discovery slots and zero exact current READY identities.
- Fixed existing read-only Candidate Reconciliation wording: `PRIORITY_NOW` without an exact opportunity/generation/signal/plan-hash READY identity is explicitly a discovery priority with `CURRENT_READY_IDENTITY_UNVERIFIED` / `WAIT_EXACT_CURRENT_READY`, not a claimed actionable canonical READY. Verified READY text retains its exact existing semantics. No change to shortlist, canonical authority, entry/SL/TP, Binance requests, Signal Dev/PAPER/BE/LIVE.
- Isolated, source-pinned presentation patch SHA256 `15af6c9b30793e9134884ca402f94b33013668207e2f64226c4a03cb4687a5c1`; four hermetic regressions PASS. Deployment requires separate release, safe pointer cutover and current Web/identity verification. Research Web A2 STALE is deferred as non-authoritative, not repaired for a green dashboard. See `docs/operations/SPOT_V4_P0_P2A_CURRENT_READY_EXPLANATION_GATE_20261020.md`.

## 2026-10-20 — L3.3 independent functional Native rollback release: source and private-copy PASS

- Produced an independent, pinned 205MB functional Native rollback release from the original prior writer and venv, instead of reusing the primary L3.2 writer. A separate archive-aware recovery adapter implements signed-history read, immutable segment rollover, idempotent append, and ENOSPC/partial write/fsync crash handling; original Stage/Opportunity decision logic remains the old known-good release. Pinned 5-file bridge/source verification PASS with unchanged original production bridge.
- **278 focused tests PASS.** In a copy of the original 287 signed Native receipts, primary source archived the 287 and added copy-only #288, independent rollback appended #289, primary resumed with #290; both verified all 290 across immutable archive and active, dedup preserved, no real production writes or Binance/API requests. Old active-only writer remains categorically unsafe after a real archive.
- Root-only inactive rollback bridge /mnt/spot/research/ops_audit_receipts/root/staging/l3_functional_rollback_20261020/functional_rollback_bridge.py SHA256 ca9930a90ae731a965eaad58b62f1313a65f0003231d52570f337f60f4492707; fallback writer SHA256 8c6d056321674f1650afb1bf36978e09a1edb36dd4afd8f5a3de05980ba14df3, helper 36d6048248fae0ae2e3ba6c11334316606aaf3a51108e9ab639d1ad3ffcb2e6e. L3.3 rollback functional source/inert release PASS, L3.4 production cutover and genuine next receipt NOT STARTED. Full acceptance and rollback contract docs/operations/SPOT_V4_L3_FUNCTIONAL_ARCHIVE_ROLLBACK_RELEASE_20261020.md.

## 2026-10-20 — L3.3 exact immutable Native release candidate and archive-safe recovery (NO LIVE CUTOVER)

- Located actual original Native writer via current Unified BS active-native bridge, not older original app Opportunity script. Active immutable release 5fa1d5ee... Native writer SHA 352cbf86... exactly matches Git parent of PR #1334, with four matching source dependencies. Built and attested a new root-trusted 205MB full inactive immutable candidate release ae933d84... with only exact Git L3 writer+archive helper changed, and a five-file pinned inactive bridge. Candidate dependency imports and focused 270 source regressions PASS.
- Protected inactive fail-closed recovery bridge verified all 288 signed receipts (287 exact original-copy archived plus one synthetic copy-only) without a write and denied tampered archives; this protects history but cannot resume functional Native append. The original old active-only writer would lose 287 archived records on simple downgrade. **Functional archive-aware rollback remains HOLD**, no bridge activation, no production archive/Native mutation. Root-only manifest l3_r2_bridge_candidate_20261020/MANIFEST.json SHA256 93ece547827fc691461073b41fd0e6dd306b2a8b57db226be43511965515d52e. Read docs/operations/SPOT_V4_L3_R2_IMMUTABLE_RELEASE_AND_RECOVERY_CANDIDATE_20261020.md.
- All original timers unchanged, Web FRESH, authority NONE, no additional Binance request/IP, no READY/PAPER/BE/LIVE modification. Keep L3.4 natural production 288+ receipt deployment NOT STARTED pending rollback objective and gates.

## 2026-10-20 — Standalone L3 Native Pattern/Lane archive-aware writer and preflight (SOURCE_READY, PROD HOLD)

- Separated old draft PR #1331 rotation logic from its stacked R0–R3 lifecycle branches onto Git main's existing Unified Opportunity writer/lock. Archive-aware preflight validates all signed archive/active receipts and capacity vs corruption; private complete-file staging protects active JSONL from synthetic ENOSPC/partial write/file-fsync failures. Existing owner and no new market data, strategy, READY/PAPER/BE/LIVE or IP.
- Original VPS still has a **different** exact running writer SHA than Git main, and the original Native ledger has 287 valid receipts / 7,976,305 bytes (Stage advanced to 82 verified). Exact temporary original data copy rotated with 287 original receipt SHA preserved and 288th synthetic copy-only receipt validated. Old active-only reader sees only one record after rollover: **code-only rollback unsafe** after first archive. Need complete immutable original source migration + rotation-aware rollback before deployment. Protected audit /mnt/spot/research/ops_audit_receipts/root/l3_native_ledger_standalone_gate_20261020T063820Z.json SHA256 269fd87eaa5208f6960d70186dc3b83eaeb8c6c416d0597d2fd1356356a1b211.
- Source regression 270 PASS including existing Opportunity Stage source/runner, new fault-injection, rotation and signed preflight. No production file, receipt, permission, timer/service or trading change. Runbook docs/operations/SPOT_V4_L3_NATIVE_LEDGER_STANDALONE_MAIN_GATE_20261020.md. KEEP L3 HOLD_PRODUCTION_CUTOVER pending source parity and exact archive-aware rollback.

## 2026-10-20 — P1 S3/S4 genuine forward entry timing: HOLD exact source lineage (NO DEPLOY)

- Closed a bounded current-live evidence review rather than redoing accepted S4 v1.2 rollout. S2 has 120 capped lineage rows and 55 distinct current Opportunity IDs; S3 groups those into 55, all WAIT_EXACT_PHASE4_JOIN, 0 new challenger. Phase4 independently holds 68 Opportunity contexts, 49 with active generation, but **0 same opportunity_id joins** to the current S3 cohort. Eleven symbol overlaps are not exact identity evidence; historical 2026-10-03 genuine challengers are not current.
- S4 has 240 historical generation records and zero current candidates; last first-entryable dated Oct 4 and no observations beyond Oct 5. The accepted anchor +4 report remains 55 = 52 already consumed at entryable + 3 later with positive room, not realized PnL. Six retained historical identity errors; no current. P1.5 negative controls use a distinct 60-episode, six-hour cohort and must not be mixed with S4 generation counts. No S4 chronology contradictions in inspectable frozen records.
- Decision HOLD_UNTIL_DECLARED_FORWARD_GATE, **KEEP_DEPLOYED_READ_ONLY**. Required future proof: a genuinely new exact S2 Opportunity ID/symbol ↔ Phase4 generation ID and as-of join causing S3 PASS_GENUINE_CHALLENGER, then S4 forward first-entryable/negative control. No symbol fallback, no forced ID rebinding, no new scanner/API/IP, no trading promotion. Original root-only receipt p1_s3_s4_forward_gate_review_20261020T043700Z.json SHA256 56ffbe6526574211dc3ba8c950ddacfae95a474cd0393792cc25f2eba0b7d513; S2/S3/S4/P1.5 source regression 61 PASS. See docs/releases/SPOT_V4_P1_S3_S4_FORWARD_ENTRY_TIMING_GATE_REVIEW_20261020.md.

## 2026-10-20 — P1 Sonar S4 additive +4 room reporting is DEPLOYED_ACCEPTED

- Following merged PR #1326 (Git main ca2902e3b4a4ed4324f2b1164ba99a286c861d56), atomically deployed the one existing S4 module only while original Unified BS oneshot was idle. The original every-five-minute timer was briefly paused to prevent an overlapping source switch and was restored; no permanent unit/timer changes or manual producer run. Source 1.1.0 exact SHA 86dcca71653af3e1e9bf079287cb7cba51616dd7cd91f5e501d2487beb4d0642 protected for rollback, deployed S4 1.2.0 SHA 55ca7ad06a7c066ed4c6226196c2d883543b329fec1d78c8eb67ca71697a05bc.
- Natural Unified BS cycle 2026-10-20 03:00:53–03:04:02 UTC completed successfully; all three S4 data/state outputs now v1.2.0, legacy 55 = 52 + 3 + 0 additive counts; six old identity failures retained, zero current. Both primary timers active, Web FRESH with decision authority NONE, no trading flag changes. Root-only acceptance receipt ACCEPTED.json SHA256 8c8ae0ebafbd1f0115ec4da619a34f299ede6069cb8c7b8bcebf0e53d0c76640. No additional data collector, new IP or deployment-initiated Binance HTTP. P2-A G1B and any Canonical promotion remain HOLD.
- Exact cutover/rollback, natural-cycle evidence and boundaries documented in docs/releases/SPOT_V4_P1_S4_PLUS4_ENTRY_ROOM_CLASSIFICATION_20261020.md. This milestone is an evidence-reporting improvement, not proof of profitable post-entry +4% or a new trading entry rule.

## 2026-10-20 — P1 Sonar S4 +4 anchor target vs post-entry remaining-room (read-only source repair)

- Original live S4 240 tracked generation records, 123 entryable and 55 anchor +4 observed; causal as-of classification reveals 52 already above anchor +4 at the first entryable snapshot, only 3 later observed with positive prior room, 0 unknown. Thus 55 does NOT mean 55 capturable +4% post-entry trades; three also do not establish realized +4% from entry. Median residual room among 55 = -5.888357 percentage points. Six retained historical identity failures, zero current.
- Existing S4 module only: additive schema 1.2.0 summary with separate consumed / later-with-room / unclassified counters, explicit realized_capture_proven=false, no historical event/entry/READY/PAPER/BE/LIVE or source request behavior change. New adversarial and integration tests; existing S2/S3/S4/P1.5 regression. Main SOP v2.1 with V2.2 experimental timing shadow unchanged.
- Source-of-truth root-only original runtime proof: p1_s4_plus4_room_reclassification_20261020T015737Z.json SHA256 fc17b66f51db885de79ef8f59f188c0a6fd824d33cd4fb97d552200e30ed4d64. Detailed exact owner rollout/rollback: docs/releases/SPOT_V4_P1_S4_PLUS4_ENTRY_ROOM_CLASSIFICATION_20261020.md. No new market IP, request, scanner or authority; deployment requires natural-cycle exact-SHA acceptance.

## 2026-10-20 — P0–P5 evidence-backed incremental release sequencing (DOC ONLY)

- Reconciled active canonical Primary Objective P0 with original roadmap P1–P5 historical deployed engineering versus separate trading promotion gates. Recorded a one-capability release protocol: causal source/forward evidence → safety tests and canonical governance → immutable exact-SHA scoped deploy+rollback → original healthy natural cycle → next capability; HOLD/REPAIR rather than open-ended shadow/new collectors.
- Verified original live read-only Web immutable release 44e459b08ee1daf69878d58deb3bd1a8e67a7761 FRESH with 60 exact Opportunity joins, decision authority NONE and no mutations. Existing P1.4 39 resolved reviewed KEEP_SHADOW; P1.5 60/60 manually reviewed with S3/S4 already deployed research-only. S4 current 0 identity failures, 6 retained historical, 240 tracked generations, 123 entryable observations; next bounded review is actual S3/S4 causal conversion, not another G1B synthetic component.
- Root-only evidence: spot_v4_p0_p5_release_gate_reality_20261020T013300Z.json SHA256 1710e3194290aba8ac8c8c1a66445b78acad6c7c0459af7c8a0b8d869a40b991. No new runtime or trading code, service, market request, IP, collector or deployment. Existing P2-A G1B real Spot market source acquisition remains on HOLD; current verified read-only source does not depend on new collector.

## 2026-10-20 — P2-A G1B two-owner inert UID/source/state/S8 handoff integration (NO DEPLOY)

- Continued the EXISTING Market Data & Intelligence #1 Gate C, not a new daemon, IP or research stream. New scripts/ops/spot_v4_p2a_g1b_paired_uid_egress_inert_v1.py and tests/ops/test_spot_v4_p2a_g1b_paired_uid_egress_inert_v1.py run two transient synthetic nonroot identities and one untrusted identity against the existing S8 Unix broker with fake HTTP. Temporary mock source and READY handoff are readable, distinct owner state is writable only by its owner, cross-owner and original restricted source/state reads are blocked, SO_PEERCRED accepts both approved UIDs, spoofed packet owner and unknown UID denied. All temporary sandbox data cleaned. Two fake responses, zero Binance requests.
- Protected original VPS receipt p2a_g1b_paired_uid_inert_20261020T0037Z.json SHA256 f5d5bf9f07feffc83c08f335648d1764836a1f854c4255c7a90aa17b687ec5ff, mode0600. 15/15 new focused tests PASS; combined G1B/S8/P2A 205 PASS, 1 expected nonroot-only skip, plus 37 nonroot tests PASS. Separate Macro test regression exists identically on pristine Git main baseline 44204a04; not repaired in this sector.
- Original BS/Signal Dev remain User=root; original scripts root:root 0770, Signal Dev state root:root 0700 and one root-only Unified BS env file. No production User/Group/ACL/source/env/timer/client/socket/state/Telegram/READY/PAPER/BE/LIVE changed. Test-only socket 0666 is NOT a production permission model. Exact paired-owner versioned cutover/rollback remains HOLD pending full original child writer and network source coverage, real IP-weight header and trusted broker bootstrap. Four-coin pilot and P2-B not authorized.

## 2026-10-20 — Web Macro read native immutable M2 events and cache bust (R1)

- Original M2 emitter has hash-addressed MES event_state_id with immutable per-event JSON and latest pointer, not mandatory content_hash. Existing Web Macro treated those native official events as WAIT_OFFICIAL. New Web-only read model validates original baseline/event MEVT+MES identities, exact immutable pair and optional digest, release times/source provenance, while retaining frozen M1 forecast. Bumps macro page/modal cache version. No M2 writer, M7, trading or Google Drive changes. See docs/SPOT_V4_MACRO_WEB_NATIVE_M2_READER_R1_20261020.md.

## 2026-10-20 — W43 NAHB original M9E automatic official-actual source adapter (R0)

- Official NAHB October 2026 event adapter with exact-date publisher validation. The missing adapter caused the 0/6 NAHB actual; a verified operator action has already published M2 actual 29. Production adapter deployment is a separately gated change; original M1/trading unaffected.

## 2026-10-20 — BS Macro UI frozen forecast-range assessment from official M2 (R1)

- Same-week, source-verified M2 actuals now get separate **FORECAST_BELOW_RANGE / FORECAST_WITHIN_RANGE / FORECAST_ABOVE_RANGE** assessment against immutable frozen M1 predicted range. Require matching units; consensus surprise remains UNAVAILABLE when M1 exact consensus source missing. Show range miss explicitly on /macro and Live Monitor modal. No fabricated M7 revision, no trading change.

## 2026-10-20 WIB — P2-A G1B existing S8 kernel peer policy for two original owners (OFFLINE)

- Existing S8 public Unix broker now supports a bounded, immutable two-owner policy bound exclusively to kernel SO_PEERCRED UID. Exactly ORIGINAL_UNIFIED_BS and SIGNAL_DEV_PAPER each require a distinct positive nonroot UID; invalid, bool/string, missing, extra, duplicate and UID0 mappings are denied. The old one-peer contract remains compatible.
- Two-owner mode is OFFLINE fake-session-only, with real requests.Session forbidden before socket creation and the CLI production broker still default-OFF. Source, timers, root original jobs, market requests, trading flags and IP unchanged. Root S8/G1B focused suite 194 PASS / 1 expected kernel-nonroot skip; nonroot S8/peer suite 37 PASS.
- Root-only VPS provenance p2a_g1b_s8_multi_uid_feasibility_20261019T220618Z.json SHA256 f4f998d9804341120b28df890f905aea55cb363be534f157310affbcef6a89a2 confirms original BS and Signal Dev both run as root. Real owner separation, tenant quota, Binance bootstrap and cutover/rollback HOLD.

## 2026-10-19 — P2-A G1B S8 synthetic cross-process two-owner IP ledger (NO DEPLOY)

- Consolidated G1B inside existing frozen Market Data & Intelligence sector #1: new screener_v33/spot_v4/s8_market_only_shared_ip_ledger_v1.py uses owner-private 0700 local storage, atomic POSIX flock, root-owned or process-owner 0600 JSON snapshots, explicit separate nonroot peer UID mapping to ORIGINAL_UNIFIED_BS and SIGNAL_DEV_PAPER, per-owner cumulative weight caps and one conservative shared IP window. No extra broker, IP, Binance request, signal owner or source stream.
- Ledger accepts SYNTHETIC_SINGLE_IP_ONLY bootstrap, refuses root UID/ambiguous owner, stale/unknown header, unknown window, symlink/corrupt state, cap overflow, and poisoned 429. Existing S8 sender explicitly rejects real requests.Session when fed a synthetic ledger. No production bootstrap or deploy, no original BS/Signal Dev unit changes.
- 9 new adversarial tests including 120 multiprocess reservations; 203 root-safe S8/G1B regressions plus 21 nonroot S8 UDS PASS (224 total). Entire-IP external tenants, real trusted initial header, UID separation of original root services, actual request/retry cost and cutover/rollback still HOLD; G1B and four-coin pilot not authorized.

## 2026-10-19 — P2-A G1B source-only S8 weighted request gate (NOT DEPLOYED)

- Existing S8 broker and public egress now support an optional in-process atomic weighted Spot admission callback before HTTP and upstream X-MBX-USED-WEIGHT-1M reconciliation, with fail-closed error, untrusted peer, stale header and rollover handling. Normal production CLI has no trusted quota bootstrap and stays blocked.
- New 18 offline tests; 110 S8 root-safe plus 21 non-root UDS tests PASS (131/131). No IP-wide tenant proof, live canary, new IP, Binance request, source allowlist expansion, service, READY/PAPER/BE/LIVE or trading change. G1B remains HOLD.

## 2026-10-19 — P2-A G1B both-owner Spot/Futures/Telegram egress source matrix (NO DEPLOY)

- Architecture-first Gate A original Unified BS+Signal Dev audit: added offline source analyzer scripts/ops/spot_v4_p2a_g1b_two_owner_egress_matrix_v1.py and 11 tests. Traverses source literal child links for both service entrypoints; 33/9 candidate script nodes, 8/3 possible egress scripts. The graph is static, NOT actual runtime executed request counts, retry weights or complete source-import closure.
- Found Signal Dev Major Mover Context direct urllib Spot /api/v3/ticker/price?symbol=BTCUSDT, not in existing source-only S8 broker allowlist. Its derivatives calls use Binance Futures and distinct limits; Signal Dev direct requests.post calls are Telegram send/edit rather than Binance Spot. Original central client five public GET routes remain ungoverned cross-process.
- Protected original VPS receipt p2a_g1b_two_owner_egress_20261019T121300Z.json SHA256 830da0950fe4198b58f8313919009239ebe3e92d8f7f24f22b28547379e7c1d4. 157/157 G1B/P2-A/Macro tests PASS. Single Market Data #1 integration plan updated. G1B real owner weight and one-owner cutover HOLD; no new IP, API calls, market producer, systemd or trading changes.

## 2026-10-19 — P2-A G1B architecture-first single-IP integration consolidation (NO LIVE CHANGE)

## 2026-10-19 — R1 Market Mover Opportunity Journal with BTC macro (shadow research)

- Adds isolated source `research/market_mover_opportunity_v1`: as-of Top10 Gainer/Loser 1H/4H/24H snapshot journal, BTC Spot regime, official weekly macro forecast provenance, causal 15/30/60/120m outcome, candidate WATCH ranking and WIB best-hour report with minimum sample gates.
- **Anti-hindsight:** generated/activated macro timestamps mandatory; later weekly baseline from 08:24 cannot be attributed to 05:40. Missing market prices and startup discoveries are censored; no artificial winning trades.
- Reuses existing research-feed minute timer via fail-isolated post-publisher observation hook; NO NEW TIMER or service, no Web/BS/READY/PAPER/BE/Telegram source changes, no order endpoints or secrets.
- Full rationale and ops acceptance: `docs/changes/MARKET_MOVER_OPPORTUNITY_MACRO_RECORDER_R1_20261019.md`.

- Root-only two-owner static graph SHA256 b954ae59eb9ae05cd27ad2fc162d5b86c3a5a529aa1c33653a210e0056a08c81: Unified BS 33 literal candidate nodes/32 edges and Signal Dev 9/8, potential client calls 8/2 respectively; one Signal Dev direct-requests syntactic site. Gate A static-only PASS, dynamic reachability and global IP quota HOLD; no source change. Root-only two-owner static graph, never interpreted as real traffic.

- Reconciled the frozen Unified BS architecture (Market Data & Intelligence sector #1, one READY owner) against actual original VPS timers, original legacy source, separate Web release, existing S8 Git-only broker and all 281 original top-level Python scripts. Captured one root-only cross-owner read-only receipt SHA256 2faf201fae6b233fc70bca72f6bb2407956e815f1b0e46b33397d1330f52d806. Source classes overlap/inactive; no false active request attribution.
- Single canonical G1B architecture roadmap in docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md sets gates A–E: both original owner real egress topology, one existing Market Data shared weighted admission (S8 source-only candidate), exact owner cutover/rollback, finite natural existing traffic observation, and real G1B acceptance before G2–G6 or any four-coin pilot. NO new logical component, second broker/collector, IP, Binance request or trading behavior.
- Existing S8 market-only source is not installed and does NOT implement shared IP weighted admission; original direct HTTP and same-IP tenants unclassified. Previous isolated Micro Sonar/venv research is consolidated under this one existing sector and must not spawn another stand-alone code-owner stream. G1B real shared-IP enforcement HOLD; Web/BS/Signal Dev/READY/PAPER/BE/LIVE unchanged.

## 2026-10-19 — P2-A G1B isolated Micro Sonar Git source and offline pinned venv staging (NOT DEPLOYED)

- Continued same-IP G1B source trust work. New root-only fixed-commit Git archive staging of 426 source files and 18 existing QA wheel copies, SHA256 per file, no symlinks or path traversal, read-only root-owned source files and dirs. Source manifest SHA256 a555e0ccaadc9cacf45946be47f729fc03fdae551af4d551a36ff617a668e84e. No app/unit/timer/venv production changes.
- In the staged candidate, successfully built a separate Python 3.14.4 venv entirely offline with PIP_NO_INDEX=1 and --no-index --only-binary=:all: from the staged local wheels; 13/13 Micro Sonar lock pins match exactly, 18 installed distributions including 5 expected transitive/installer packages; pip check PASS. 326 staged Python files compiled without executing any original Micro Sonar routine. Read-only verifier receipt SHA256 593a8e3758ea2aa58fef789068dd52f66ad1637dd6922c5211aed119e2ec5f63.
- Root-only staged source is protected from non-root write, NOT kernel immutable nor a verified signed wheel supply chain; Signal Dev source root, child environment, state writes, root privileges, production rollback and per-IP Binance shared quota are still HOLD. No API calls, public IP addition, execution/order authority, G1B canary or four-coin pilot.

## 2026-10-19 — P2-A G1B external Micro Sonar commit/lock/ownership attestation (no deployment)

- Same-IP original VPS read-only attestation confirmed Signal Dev expected Micro Sonar Git SHA 994abf0419d26959135771616f858107d65877b7 matches detached worktree HEAD, zero tracked/untracked changes and pinned runner, requirements.txt and requirements.lock.txt Git blob equality. Git read operations are executed as non-root sentinelx, not privileged root.
- Added fail-closed offline scripts/ops/spot_v4_p2a_g1b_micro_runtime_attestation_v1.py and adversarial tests. Shared Python 3.14.4 environment does not match the Micro Sonar 13-pin lock: certifi, charset-normalizer, numpy, pytz version drifts; pytest missing, pip extra. No installation or changes to shared venv.
- Privilege finding: external Micro Sonar runtime and runner are owned by sentinelx, with group-write access to root and runner; original Signal Dev executes the script as root. Snapshot Git correctness is NOT immutable privileged provenance. ACL/race not fully verified. No in-place permissions/service changes made.
- Root-only receipt p2a_g1b_micro_attestation_20261019T091200Z.json SHA256 f32596d8ab635d17792ad29c4bed80f9ee4dd4f5742f04c9b1d3619ca8750dc7; 125/125 focused G1B/P2-A/Macro tests PASS. No Binance calls, new IP, observer opt-in, service restart, trading mutation or pilot. G1B remains HOLD pending immutable source/venv/owner isolation and IP budget.

## 2026-10-19 — P2-A G1B source-root/subprocess and venv identity audit (NO DEPLOY)

- Continued P2-A G1B on the existing one VPS public IP: read-only AST/venv inspector checks pinned live source, previous root-only candidate, both owner entrypoints and original Python distribution metadata, without executing original project modules or adding Binance requests.
- Unified BS has 27 subprocess.run call sites without explicit env keyword (inherited baseline); Signal Dev has 9 subprocess.run call sites with explicit env, plus a hardcoded absolute original app root and out-of-tree external Micro Sonar child. The external script exists but its version/runtime semantics are not proven. These are source call sites, not 36 observed child processes.
- Isolated interpreter CPython 3.14.4, 13 installed distribution entries hashed; not a reproducible dependency lock. Protected root receipt SHA256 b202d1e933714353c2d3a2f7cded4607346a8e884cd5ac52e1b88ad35a567805; 112/112 scoped tests PASS. G1B original source isolation, live rollback, per-owner IP budget, four-coin market-data pilot HOLD; original BS/Web/Signal Dev/READY/PAPER/BE/LIVE unchanged.

## 2026-10-19 — P2-A G1B original-owner source dependency audit and synthetic rollback (NOT DEPLOYED)

- Existing original BS and Signal Dev share one Python application root; Signal Dev hardcodes the absolute APP_ROOT and prepends it to import path. PYTHONPATH-only isolation is not sufficient for a one-owner observer. No production source, service or timer changed.
- New read-only offline dependency audit reproduced 475 actual original .py files, adding only the already-pinned opt-in G1B observer and its minimal client hunk to yield 476 candidate source files. Static AST local import slice reached 16 Unified BS and 17 Signal Dev files with no missing local imports or parse errors. Dynamic imports, external packages, subprocess and non-Python runtime inputs are NOT proven.
- Only within protected root-only staging, an atomic symlink pointer simulation successfully swapped revision_A -> revision_B -> revision_A; no actual service cutover or rollback. Corrected final manifest SHA256 7302c2b2b0153f4e208d94da16a4b6525166508b7f899d7eaad219e9ab7aee8b. An earlier exploratory static import false-positive was corrected before final acceptance.
- 101/101 focused P2-A/G1B/Macro tests PASS; no new Binance calls, no IP changes, no activation or 4-coin pilot, no READY/PAPER/BE/LIVE changes. Original runtime dependency/owner accounting G1B HOLD.

## 2026-10-19 — P2-A G1B original client minimal overlay staged OFFLINE (not deployed)

- Existing original BS client source is not exact Git main; line-level audit showed two unrelated Git feature families: S8 candidate UDS broker and G1B default-off telemetry. The original app has neither S8 UDS client nor observer module. Do NOT wholesale copy current Git client or perform a blind app git pull.
- New scripts/ops/spot_v4_p2a_g1b_original_client_overlay_stage_v1.py checks pinned original live client SHA256 bae1502c... and Git observer SHA256 1a8cc5ab..., then inserts only a byte-reversible G1B disabled-by-default observation hunk into root-only protected staging. Fails closed on source drift, symlinks, ambiguous hunk, preexisting observer, S8 presence, invalid output path. No source in active app modified.
- Staged client SHA256 b6ac6689eb5b350b7b3336dc19b71db767569001be86b7c0216fb7a34218e979; staged manifest SHA256 96723b537b2929a75f7521ec8e56adc421b2b9fd921df43a118ff966ea1052df. Offline copied original-package smoke with sockets blocked: observer OFF no record, ON exactly one sanitized record, two stub requests, ZERO live Binance requests; smoke receipt SHA256 d5d55d13a7c5f32336784ef50373fe82f750cc6b90d1bb5951bd10a468298479.
- 92/92 focused G1B/P2A/Macro regressions PASS. Staging IS NOT a complete deployment, no unit override, no process reload, no new public IP, no four-coin pilot/READY/PAPER/BE/LIVE authority. Additional full original-app dependency/restart/rollback proof remains HOLD.

## 2026-10-19 — P2-A G1B one-owner telemetry activation preflight, safely HELD

## 2026-10-19 — P8 Quick Radar V2 Basic/Advanced (Web presentation only)

- Set Basic as the default mode in the existing Quick Analysis modal; Advanced retains numeric RS, taker-buyer, RVOL and provenance. Empty coin field remains empty and market-only.
- Translate per-coin data into Indonesian condition, reason, waiting conditions, failure and BELUM ENTRY. BTC regime summary source-bound, confidence remains PARTIAL. No invented entry, stop loss or TP when spread/structural-risk evidence is incomplete.
- Scope is Web observer, modal JS/CSS/HTML, scoped unit tests and docs; no READY, PAPER, Telegram or live order mutation. R1 Web deploy only after pinned-SHA and rollback checks.
- Detail: `docs/changes/QUICK_RADAR_V2_MARKET_DATA_MODAL_EMPTY_20261019.md`.


- The requested continuation is P2-A G1B on the same original VPS IP, not P2-B. Reusable strictly read-only one-owner source/runtime preflight added at scripts/ops/spot_v4_p2a_g1b_one_owner_observer_preflight_v1.py. It never installs files, activates an environment flag, restarts a service, sends a Binance request or authorizes trading.
- Actual protected VPS preflight 2026-10-19T06:37:11Z found active original Unified BS client SHA256 bae1502c... not equal Git main client SHA256 71f1f638..., observer module absent from app, and opt-in EnvironmentFile completeness unknown. Thus HOLD_EXACT_SOURCE_AND_OWNER_GATES; no canary activation or source cutover attempted.
- Twelve fail-closed preflight tests PASS; production Web/BS/Signal Dev and READY/PAPER/BE/LIVE unchanged. Protected root-only receipt SHA256 fc6c76f117787d9ecfe590e93c6258db348aa3912d5edf8c6568fd26995926d6. G1B real shared-IP owner attribution HOLD, optional four-coin feed unauthorized.

## 2026-10-19 — P2-A G1B optional existing-Spot-client response metadata (DEFAULT OFF)

## 2026-10-19 — Quick Radar V2 R2: Market Regime sources, modal, empty default (R1 Web candidate)

- Corrected first-class BTC Spot metrics, fixed ETHBTC public Binance Spot 15M klines and FULL/FRESH upstream USDT global-market-cap share with CoinGecko proxy label and source timestamp; BTC.D remains explicitly unverified.
- Replaced full Live Monitor radar panel with accessible scrollable modal; input coin defaults to EMPTY; without selected coins show Market Regime only and no candidate requests. Fetch on open/visible refresh only.
- Validated 20/20 synthetic tests and live Binance + unified context reads at staging; no trading authority or orders. Deployment status recorded separately after exact-SHA runtime acceptance. See `docs/changes/QUICK_RADAR_V2_MARKET_DATA_MODAL_EMPTY_20261019.md`.


- Existing BinancePublicClient direct public GET source has a strictly opt-in final-response observer. No extra Binance API calls, IP, proxy, process, producer, scanner or scheduler. It is OFF by default and not deployed to original live BS.
- When enabled via SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY=1, metadata logs to existing process stderr: allowlisted declared owner or UNATTRIBUTED, PID, static endpoint class, final HTTP status, validated global used-weight header. No URL, symbol, signature, request query, API key, body or arbitrary headers; no request authority.
- IP counter is global and cannot establish per-process consumption; internal adapter retries and legacy direct urllib remain unobserved. S8 UDS path unaffected. No pilot/READY/PAPER/BE/LIVE changes. Canonical runbook and release manifest updated.

## 2026-10-19 — Quick Analysis V2 · P8 Live Monitor Dual Radar (SHADOW ONLY; NOT DEPLOYED)

- Memasukkan kandidat PRE-GAINER dan ACTIVE/SECOND LEG ke Live Monitor utama sebagai pengamatan Web GET-only, mengikuti audit ALT/OSMO/SENT. Market regime BTC tetap PARTIAL jika BTC.D/USDT.D/ETH-BTC/breadth tidak terverifikasi.
- RS 5M/15M dibandingkan pada candle Spot tertutup yang tersinkron dengan BTC; buyer taker quote dan RVOL prior-bar. WAIT tetap dimonitor dan RECHECK_RISK_PENDING tidak mengotorisasi BUY.
- Scope: `spot_v4_web/quick_radar_v2_shadow.py`, GET `/api/v2/quick-radar`, Web HTML/CSS/JS, test dan change note. Tidak ada perubahan canonical READY/PAPER/BE/LIVE/Telegram atau scheduler.
- Bukti: 15/15 scoped unit PASS di checkout exact SHA; compile Python, Node JS, GET 200/400/503 dan DOM contract PASS di QA terisolasi. Deployment R1 Web belum dilakukan; masih perlu exact-SHA trust/rollback dan pemeriksaan HTTP runtime. PR #1283.


## 2026-10-19 — P2-A G1B isolated multiprocess reservation sandbox (NOT DEPLOYED)

- Roadmap continuation: P2-A shared Binance Spot IP-weight source feasibility G1B, not P2-B entry timing. One new research-only file-lock simulator demonstrates atomic synthetic reservation between independent processes; no Binance REST/WebSocket imports or runtime call path.
- Simulation has strict synthetic IP scope, timestamped header freshness, per-owner caps, checked soft/hard headroom, duplicate-id idempotency and corruption/symlink/window-drift denial. Every result sets live_request_authorized=false, production_enforcement_installed=false, p2a_four_coin_pilot_authorized=false and all trading mutations false. Existing original BS/Signal Dev are NOT integrated, quota limits NOT enforced in production.
- Synthetic concurrency adversarial tests plus previous offline owner budget tests PASS; original P2-A source/Market/RS and Macro regression results documented in P2-A runbook. G1B stays HOLD until genuine shared-IP accounting, observed busy-period load, timeout/retry behavior and an approved producer-integration path. Zero paid GitHub Actions.

## 2026-10-19 — P2-A G1B offline Binance shared-IP budget (not installed)

- Source audit confirmed original BinancePublicClient is limited by per-instance requests/sec, not by shared-IP used weight; HTTP adapter retries up to 3 with backoff. Earlier root G1 samples: Binance Spot quota 6,000/min and highest observed 2,479/min; owner attribution and stress peak unknown.
- Added pure offline, deterministic research/spot_v4_p2a_g1b_ip_weight_budget_v1.py and adversarial tests. Owner ledger leaves existing BS/Signal Dev/other same-IP budgets UNKNOWN (not zero), optional P2-A new usage cap ZERO; every outcome denies a live four-coin pilot.
- Hypothetical unactivated proposal: soft-stop new P2-A optional work at 70% quota, hard stop at 80%, 10% unknown retry plus 10% burst reserve. No new Binance requests, scanner, producer, scheduler, runtime limiter, Web or trading changes; policy remains HOLD pending true shared-IP owner accounting/enforcement. 49/49 focused+existing source regression tests PASS. Root-only offline receipt SHA256 62892244a054763b4ec6bb68f7788400c63678c486657ac8be870942efb0c8a6.

## 2026-10-19 — P2-A P6 quote-sampling source coverage is not liquidity rejection (Web R1)

- Audited original P6 scripts/spot_v4_final_qualification_v1.py::_liquidity_for_entryable(): Binance Spot ticker/quote is intentionally fetched only for entry-policy status ENTRYABLE_RESEARCH_CANDIDATE; WAIT/RETEST/GEOMETRY/etc. do not get a liquidity request. Retain original P6 and Binance client unchanged.
- Existing read-only P2-A Market Context + P6 verifier now carries spot_quote_collection_state, spot_quote_policy_source=ORIGINAL_P6_ENTRYABLE_ONLY, and closed_bar_flow_evidence_class for exact currently joined P6 rows. The comparator exposes truthful state/count and a distinct SPOT_QUOTE_NOT_SAMPLED_BY_P6_ENTRY_POLICY gap rather than treating unsampled as failed measured liquidity. Unexpected nonentryable P6 quote is quarantined as policy conflict, not promoted. Incomplete/unverified policy metadata remains explicit. Real taker flow remains closed-bar only and not verified live immediate flow.
- Genuine original BS snapshot 2026-10-19T03:21:08Z: 60 original RS exact, 60 P6 exact evidence records, 59 nonentryable-not-requested, 1 top-of-book observed among those same 60; 60 closed-bar taker flow proxies. P6 packet as a whole had 3 ENTRYABLE and 3 filled quotes. Primary4 4/4 NOT_REQUESTED_BY_P6_ENTRY_POLICY, best_coin_now=null, all trading mutations false. No new Binance API request, order-book-depth feed, scheduler, score or current trading authority.
- Local regression including new sampling/contradiction/invalid quote, P2A, K1/K2, Native/P1 and Macro Web checks: 91/91 PASS. Staging and actual immutable R1 release result are separately recorded in P2A operations runbook.

## 2026-10-19 — P2-A source-only P6 same-market-context WAIT diagnostic (Web R1)

- Reuse the existing P2-A Web pure comparator and original BS Market Context/P6 data. Add optional read-only per-candidate p6_source_alignment_status and p6_previous_cycle_not_admitted plus primary4_p6_source_status_counts: WAIT_P6_SAME_MARKET_CONTEXT only for an authenticated existing original P6 packet still older than a verified current Market Context; P6_PARTIAL_OBSERVATION if joined partial flow/quote research evidence exists; P6_EVIDENCE_UNAVAILABLE when unproven; MARKET_CONTEXT_UNVERIFIED when original MC identity was not accepted. WAIT explicitly does **not** reuse last-cycle P6 as present flow, does not promise a future completion time and does not grant execution authority.
- A pending row retains LIQUIDITY_FLOW_NOT_PROJECTED and adds WAIT_P6_SAME_MARKET_CONTEXT as a cause; all other comparability gaps, Primary-4 source ordering, best_coin_now=null, READY/PAPER/BE/LIVE safety flags and producer cadence are unchanged. No JS/CSS/UI panel and no new runner.
- Real read-only VPS source snapshot on 2026-10-19T03:04:34Z: current MC 03:04:11Z, previous P6 02:56:22Z, **60 valid exact-source RS**, **0 cross-cycle P6 joins**, verified WAIT **4/4 Primary-4**, with flow/quote still absent. Existing P2-A+K1/K2+Native/P1 and macro regression **88/88 PASS** on isolated source worktree. Actual merged-SHA production acceptance tracked separately in P2-A operations doc.
- SOP V2.1 still requires immediate live taker-flow evidence, actual liquidity and structural room. This change only explains the temporary interstage data-availability window previously validated using two genuine natural MC→P6 cycles; it does not satisfy trade selection or V2.2 entry timing.

## 2026-10-19 — Live Monitor Macro BTC summary modal (R1 Web-only)

- Add visible Macro BTC button to the existing Live Monitor topbar, launching a responsive native dialog with week/confidence, frozen BTC BASE/BULL/BEAR, next/recent economic releases, verified official M2 actuals vs original range, and same-week M7 revisions. It reads the existing source-guarded `GET /api/v3/macro-roadmap` on demand and every 30 seconds only when open. Link to full `/macro` remains. Separate static CSS/JS; no dashboard app.js change, no new source/writer, Google Drive, READY/PAPER/BE/LIVE changes. See `docs/SPOT_V4_MACRO_SUMMARY_MODAL_WEB_R1_20261019.md`.

## 2026-10-19 — P2-A original P6 flow proxy and quote-liquidity observation (R1 Web source)

- Reused the existing source-neutral original BS P6 `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1` packet as a strictly optional Web research input. Only exact original Opportunity ID, identical original Market Context SHA identity, symbol, current producer/packet timestamps, unmodified research authority flags, causal 1H candle-derived flow source and bounded quote observation are accepted. No extra scanner or Binance requests.
- `closed_bar_flow_proxy` reports only real `BINANCE_SPOT_KLINE_TAKER_PROXY` taker buy fraction, RVOL and 3-bar directional persistence where the bars are complete. It expressly does NOT claim literal capital inflow, live immediate taker aggression, or an entry signal. `spot_quote_liquidity` reports bid/ask, spread and 24H quote volume only for valid recent original P6 SPOT/TRADING quotes, with no order execution/depth claim; unavailable original quotes stay absent.
- On the 2026-10-19T02:06:11Z live observed rotation, source-exact RS candidates 60, original P6 matching 59, validated 1H closed-bar flow proxy **58**, current source quote liquidity **5**. Remaining coins have incomplete/non-admitted data; no fabricated zeros. Existing safety fields remain `decision_authority=NONE`, `best_coin_now=null`, Generation/episode unbound and no READY/PAPER/BE/LIVE mutations. Verified 79/79 P2A/K1/K2/Native/P1 tests with new wrong-ID/future/stale/NaN/incomplete-bar/nontrade-quote negatives.
- Canonical SOP V2.1 demands immediate flow persistence and tradable liquidity; this partial read-only projection does not satisfy that trade gate. The comparative row preserves `IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED` even when both observations exist, and `SPOT_QUOTE_LIQUIDITY_UNAVAILABLE` where the quote is missing. P2-B/V2.2 entry timing is unchanged. Runtime release status and rollback are recorded separately in the P2A ops runbook.

## 2026-10-19 — BOTTRADE-SPOT Macro forecast and correction Web UI (R1 observation)

- New `/macro` page linked from the BS Live Monitor displays frozen 7-day M1 BASE/BULL/BEAR, original per-event forecast range vs actual official M2, WIB times and same-week immutable M7 corrections. Refreshes via `GET /api/v3/macro-roadmap` every 30 seconds; strict baseline/actual/revision hash, week and authority guards prevent false actuals or W41 revision carryover. No Google Drive, trading orders, ready/paper mutations or other services. See `docs/SPOT_V4_MACRO_WEB_FORECAST_CORRECTIONS_R1_20261019.md`.

## 2026-10-19 — P2-A source-bound BTC/USDT.D observational comparison (Web R1 source)

- Reuse the original Unified Market Context packet **only after** original source Opportunity ID, deterministic Market Context ID, same-cycle UTC and closed-bar RS 1H/4H/24H guards pass. Extend the existing pure Web helper to copy finite BTC 1H/4H/24H stress/return evidence and only fresh FULL USDT.D sample + 1H/4H telemetry under the same Market Context ID. Preserve explicit fallback source/mode; never infer a market risk gate or zero-fill unavailable evidence.
- Existing comparative read model now publishes optional `btc_usdtd_source_observational` and `btc_usdtd_source_present` per exact candidate. Per-candidate evidence gaps accurately distinguish sourced RS/slope/BTC/USDT.D from missing flow, structural risk, and degraded/incomplete macro. Primary-4 order, best coin null, READY/PAPER/BE/LIVE flags and strategies are unchanged.
- Read-only live original BS source test at 2026-10-19T01:33:57Z: **60/60 exact-source BTC/USDT.D joins**, source mode **FALLBACK**, macro degraded **60/60** (`source_complete=false`, reaction incomplete). Strict future/stale/mismatch/NaN and missing-slope tests added; local focused regression **75/75 PASS**. Release status is tracked separately in the P2-A operations runbook; this commit alone does not prove a deployed Web release.

## 2026-10-19 — W43 operator forecast actual-review M9E source-adapter handoff (source-only Git)

- Current production W43 baseline `MW-2026-W43-PRE_RELEASE-OPERATOR-v2` is frozen before official release, carries six explicitly partial/LOW-confidence predicted ranges and scenario paths; original M9D natural M4/UMC/M5 verification passed with no READY/PAPER/BE/LIVE mutation.
- Fix W43 M9E gaps: admit **2026-10-22** DoL claims schedule from genuine `oui.doleta.gov` schedule but fetch only exact dated `www.dol.gov/newsroom/releases/eta/eta20261022` official bulletin, match the week ending Oct 17 and reject stale weeks. Admit **2026-10-23** final University of Michigan sentiment only when official HTML has `Final Results for October 2026`; October preliminary cannot be reused as final. Preserve existing 2026-10-08/09 adapters and other unsupported events.
- Four isolated exact branch-source targeted negative/source-phase/date tests **4/4 PASS**. No application deployment or automation-flag changes included in Git PR; wider producer M9A and remaining NAHB/Census Housing/PMI official adapters are still incomplete. Operator hourly conditional release review is separate, and no forecast or actual is overwritten.

## 2026-10-19 — P2A original BS 24H source promotion safely blocked by active owner

- PR #1259 reviewed exact original BS causal/unified Market Context modules staged with root-only original backups, Git hashes checked. One bounded original BS timer pause/wait 72s could not acquire quiescent owner (`spot-v4-unified-bs-v1.service` continuously `activating`; PID58733 running ~3m45s). Deployment **ABORTED WITHOUT CHANGING EITHER LIVE FILE**, timer automatically restored active/enabled, Signal Dev and Web FRESH. Next step is read-only analysis of long original owner cycle, not forced restart or bypass. Full production HOLD receipt in `docs/operations/SPOT_V4_P2A_24H_ORIGINAL_BS_CLOSED_BAR_REPAIR_20261019.md`.

## 2026-10-19 — Original BS 24H RS requires continuous closed 15m window

- Added strict 97-point continuous closed 15m/96-interval 24H return validation to reviewed original causal Market Context; rejects gaps, bad prices and future/stale intervals. Current Git already includes 120-bar requests and source projection of coin/BTC 24H in causal/unified schemas; active originals have not yet been promoted. Standalone real public Binance GET BTCUSDT/ETHUSDT 15m120 produced valid as-of 24H (research only). Regression and gated cutover runbook: docs/operations/SPOT_V4_P2A_24H_ORIGINAL_BS_CLOSED_BAR_REPAIR_20261019.md. No READY/PAPER/BE/LIVE changes.

## 2026-10-19 — M9B manual calendar fallback with strict SHA and original source gate (Git only)

- Existing operator-reviewed W43 calendar source input can be reloaded when automatic calendar unavailable using opt-in original M9B CLI `--operator-calendar-fallback`; matching week, SHA256, receipt, bounded JSON, provenance, timestamps and original M9B validation required. Reject tampering, future timestamps, duplicate events, wrong week, partial numeric consensus mistaken for actual. Manual mode forbids `--publish` and `--output`.
- On connected VPS read-only isolated source tests 9/9 PASS plus CLI smoke using real original 6-event W43 manual input (6/6 accepted; section PARTIAL, gate WAIT_SOURCE; publish refused). No new scheduler, M9A feature-flag activation, M1 baseline, READY/PAPER/BE/LIVE or production source modification; separate R2 safety gates for deployment. See docs/SPOT_V4_MACRO_W43_MANUAL_FALLBACK_INPUT_20261019.md.

## 2026-10-19 — Macro M9B W43 source gate fail-closed (Git-only; runtime unchanged)

- W41 M9B historical packet falsely labeled full `READY_FOR_REASONING` with unverified macro history, consensus and cluster inputs. Tightened the original M9B gate: those three core inputs must be COMPLETE, otherwise `PARTIAL_READY_FOR_REASONING`; old mislabeled READY packets fail validation. Original M9C still requires explicit partial approval. No original macro module owner, M1/M2/M3/M7/M8 publisher or BS trading decision altered.
- Monday 19 October read-only BTC W43 preview returned `WAIT_SOURCE`: calendar, genuine US2Y/US10Y/DXY, weekend inventory and consensus insufficient. WA existing original-publisher discovery cross-check confirmed Census Housing Starts (20 Oct 19:30 WIB), DoL weekly claims rule (22 Oct 19:30 WIB) and University Michigan final survey (23 Oct 21:00 WIB). WA BLS primary HTTP403; **not full calendar verified**.
- Local isolated original M9B/M9C real pytest **62/62 PASS** against exact PR source; W43 provenance report in `docs/SPOT_V4_MACRO_W43_MONDAY_SOURCE_GAP_20261019.md`. No paid CI, production deployment, auto-flags or READY/PAPER/BE/LIVE change.
- Reused original WA DoL/Michigan primary publisher calendar parser with only BS-local import adaptation; added dark-default standalone official source cross-check using original BS BEA/Census/Fed modules. Source run 19 Oct 05:32 WIB returned 3 genuine schedule candidates, five source SHA256s, all promotion/actual/consensus flags OFF. New targeted parser/CLI tests under isolated QA; no WA service or BS production write.

## 2026-10-19 — P2-A SentinelX original Market Context access validated; actual missing 24H RS input isolated

- Direct SentinelX file read/list/script on current original BS Opportunity and Market Context works without any permission or root ACL changes. Previous tool safety-block diagnosis is superseded (SentinelX internal diagnose inconclusive, no recorded safety refusal). Read-only actual matching Opportunity/source-cycle/provenance/MC digest **84/84**, RS vs BTC 1H/4H and 1H slope **84/84**, required 24H RS **0/84**; later rotating source 73 contexts also lacks numeric 24H coin and BTC inputs. Existing P2-A helper correctly fail-closes on missing 24H; NO Web deployment, source calculations or READY/PAPER/BE/LIVE change. Revised acceptance evidence in `docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md`.

## 2026-10-18 — P2-A original producer Market Context ID deterministic proof (source-only)

- Before any Web rollout, tightened source-only optional P2A market RS projection: recompute original Unified Market Context `MC-` SHA256 prefix from original Opportunity ID and UTC observed instant; reject nonempty but wrong context IDs. Additional negative test plus valid UTC spelling; now 76 source tests PASS. Production original market packet acceptance remains blocked by tool-side safety, so **NO WEB DEPLOYMENT** or trading/READY changes. See docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md.

## 2026-10-18 — P2-A source-only original Market Context RS projection

- Existing Web comparative reconciliation optionally projects original BS Opportunity-snapshot-bound BTC RS 1H/4H/24H and 1H slope with closed-bar provenance, without binding nonexistent Generation/episode or changing Primary4, READY and orders. 74 source regressions PASS. Production cutover HOLD pending authorized current BS source inspection. See docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md.

## 2026-10-18 — P2-A source-exact comparison LIVE baseline acceptance

- PR #1243 exact merged Git 66b1f9ae source Web release deployed with 56/56 read-only Git blob parity; Web PID 501258 → 635001 FRESH, original BS/Signal Dev timers active. Existing /api/v3/live-root now exposes source-based P2A comparison (78 rows, 60 exact identity, 0 exact READY at snapshot) with WHY/BLOCKER/NEXT and no fake best winner. Existing Primary4 and candidate UI checked in sequential Chrome GET-only 390/768/1200/1440 with no errors/overflow/nonGET; previous Web release preserved rollback. Full receipt appended to docs/operations/SPOT_V4_P2A_COMPARATIVE_COIN_SOURCE_EVIDENCE_20261018.md. Multi-horizon RS/flow/risk/macro comparable owner joins remain pending.

## 2026-10-18 — P2-A BS evidence-based comparison baseline

- Added read-only exact original BS candidate comparative evidence to existing Web reconciliation; no fake best coin, score, new endpoint/panel or authority. Primary4 and current canonical READY unchanged. Source/test and SOP V2.1 guard details: docs/operations/SPOT_V4_P2A_COMPARATIVE_COIN_SOURCE_EVIDENCE_20261018.md.

## 2026-10-18 — P0 eight-component original BS runtime/source inventory and controlled source holds

- Added standard-library read-only operator `scripts/ops/spot_v4_p0_runtime_source_inventory_v1.py` with exact Git object hash comparison for 8 reviewed original BS components and 5 negative tests. Actual active source vs merged main 09e08918: 4 exact parity (including deployed FAST gate v1.4 and READY writer) and 4 reviewed holdouts (Opportunity Stage/Native WATCH rollover, Signal Dev S8 micro/Telegram wrapper, Market Context S8 fallback, Native HTF optional FAST 15m). Original timer and Web FRESH unchanged; old root SOURCE_GIT_SHA is a baseline marker, not falsely overwritten with main. Git source contract tests 64 PASS and new parity tests 5 PASS. No source code copied to production. Runbook: `docs/operations/BS_P0_RUNTIME_SOURCE_PARITY_INVENTORY_20261018.md`.

## 2026-10-17 — P0 FAST Sonar exact-lineage runtime protection hotfix verified

- The original runtime FAST admission gate 1.3.0 lacked the Git main reviewed 1.4.0 Sonar lineage verification; offline exact comparison proved invalid Opportunity and missing episode could have passed an otherwise actionable gate. Replayed 119 actual post-activation candidates (both old and new gates blocked 119), and 67 focused main tests PASS. Root privately backed up the old file; paused only original Signal Dev timer, waited until service idle, installed **exact Git blob 014cbf46...** of only the FAST gate module, restarted existing timer. Actual consumer post-cutover schema 1.4.0, 119 rejected, 0 admitted, 0 active, Telegram disabled, BE/LIVE untouched; Web FRESH. Git main versus full BS runtime still differs on four of eight sampled modules, intentionally not mass-synced. Full audit and rollback: `docs/operations/BS_P0_ACTIVE_FAST_ADMISSION_LINEAGE_CUTOVER_20261017.md`.

## 2026-10-16 — P1 cold Workspace and CONFIRMED-only Native Web PRODUCTION accepted

- [PR #1237](https://github.com/Shingiwoo/bottrade-spot/pull/1237) source exact Git `659715e4...` **deployed** immutable 55/55 blob parity to existing Web, PID 163059→192178, HTTP200/FRESH, served JS hashes correct, old 15efd4a1 Web preserved rollback. Actual cold Binance symbol universe pending returned fail-closed HTTP503 in 0.004s (previous blocking 31.8s), background exchangeInfo validated before subsequent HTTP200 after 16.02s, warm NEAR 0.013s. Original BS positive ETHFIUSDT + FORMUSDT exact-episode/Opportunity/receipt hashes matched Workspace and displayed only source-confirmed SMC pattern labels+timeframe in actual Chromium **390/768/1200/1440**, 0 JS error/overflow/nonGET, unchanged Primary4/WHY/BLOCKER/NEXT/canonical Lane and no READY/PAPER/BE/LIVE. 99 source tests PASS. Full evidence appended to `docs/operations/SPOT_V4_P1_R1_COLD_WORKSPACE_EXCHANGEINFO_CONFIRMED_ONLY_20261016.md`; natural Stage transition still WAIT EVIDENCE.

## 2026-10-16 — P1-R1 cold Workspace synchronous Binance Spot exchangeInfo isolated, Native CONFIRMED-only UI

- Found dominant genuine cold-request delay: request 35.297s, `symbol_status`/`_refresh_exchange_info` synchronous 31.798s; existing background mover separately fetched Binance Spot exchangeInfo. Web Workspace alone now relies on already-running background refresh and stays **503 fail-closed** until authenticated Spot symbol universe is ready; no symbols granted without exchange filters, no timeout change. Isolated patched cold 1.665s HTTP503, subsequent validated warm HTTP200 in 0.368s. Existing Primary/Workspace Native display now only confirmed actual pattern names and timeframe; `FORMING` and `FAILED` hidden in compact cards but preserved in backend; canonical Lane or UNCLASSIFIED only. No Stage/READY/PAPER/BE/LIVE modification. Runbook `docs/operations/SPOT_V4_P1_R1_COLD_WORKSPACE_EXCHANGEINFO_CONFIRMED_ONLY_20261016.md`.

## 2026-10-16 — P1 CVXUSDT exact active Native Generation / two production Web rollbacks

- PR #1234 source Web-only exact original BS non-Primary episode fallback merged, but **not deployed**: two controlled production cutover attempts were automatically rolled back to healthy immutable Web `15efd4a1...` (first workspace cold GET timeout 20s, second verified true CVXUSDT Native owner whose deep-detail active Generation matched signed Native but outer reconciliation generation was null). Minimal follow-up now accepts only that exact signed Native Generation/detail pair and rejects genuine conflicting/missing/stale/wrong episode Generation; 71 targeted source tests PASS, no READY/PAPER/BE/LIVE changes. **No further Web cutover in this 20min session.** Operations receipt `docs/operations/SPOT_V4_P1_CVX_ACTIVE_NATIVE_GENERATION_WEB_ROLLBACK_20261016.md`.

## 2026-10-16 — P1 Native WATCH not visible in non-Primary Workspace despite exact original owner

- Fixed a real current NEARUSDT source-to-UI false-negative: live-root already had four-source-verified Native `DOUBLE_BOTTOM/15m/CONFIRMED` but old deep-detail Opportunity null suppressed Candidate Workspace evidence and original First Seen. Add additive original BS `episode_index` in reconciliation and restrict Workspace fallback to unique `EXACT_OPPORTUNITY` `PURE_BS` same positive episode when deep-detail ID absent; explicit conflicts, orphaned plan claims, stale/duplicate/wrong-generation and receipt episode fail closed, no symbol-only cross-source joins. Original Stage remains unavailable, Native WATCH is never READY. New direct positive and adversarial regression coverage. Runbook `docs/operations/SPOT_V4_P1_NONPRIMARY_NATIVE_EXACT_OWNER_WORKSPACE_20261016.md`. No BS/PAPER/BE/LIVE modifications.

## 2026-10-16 — P1 original BS First Seen / Native Pattern to Candidate Workspace DEPLOYED

- Merged #1232 Git `15efd4a1...`, shipped exact **55/55** Git blob immutable Web release, atomic Web-only current pointer, PID 33109→60054, `/ /candidate /health /api/v3/live-root` HTTP200 FRESH and both served JS SHA256 match. Real ACEUSDT `/api/v2/candidate-workspace` carries original BS source-scoped First Seen 2026-10-13T02:07:36.261912Z with exact Opportunity, Stage current null, native current null, canonical READY false; no fake stage/pattern. Actual Chrome 390/768/1200/1440 GET-only Candidate and Live passed: labels rendered, Primary4 and WHY/BLOCKER/NEXT retained, 0 JavaScript error/overflow/nonGET. Source 39 pytest PASS and original BS/PAPER/BE/LIVE unchanged; old Web ba69635e preserved rollback. Details in `docs/operations/SPOT_V4_P1_ACTIVE_BS_FIRST_SEEN_STAGE_PATTERN_WORKSPACE_20261016.md`. Natural Stage transition remains pending.

## 2026-10-16 — P1 original BS First Seen/Stage/Native Pattern evidence into existing Workspace

- Web-only bridge: preserve already four-owner/closed-bar/hash-validated Native Pattern label/status/TF/candle time (non-UNAVAILABLE only) instead of losing name to count-only projection. Existing Candidate Workspace now projects First Seen and Stage HISTORY_ONLY from the same exact current BS reconciliation snapshot via matching Opportunity/Generation and freshness, with Stage current/previous UNAVAILABLE until natural BS publication and never deriving READY. Existing Primary4 shows bounded Native WATCH names without re-ranking. New guards/tests for duplicate/wrong identity, stale/future, false READY, future candle, and missing pattern. No scanner, new endpoint, S8, PAPER/BE/LIVE. Details: `docs/operations/SPOT_V4_P1_ACTIVE_BS_FIRST_SEEN_STAGE_PATTERN_WORKSPACE_20261016.md`.

## 2026-10-15 — R2 Sonar cached pending/Native WATCH UI deployed, four real browsers PASS

- PR #1230 merged Web `ba69635e...`; 55/55 Git blob parity immutable staging, changed only reviewed app.js/index.html assets, Web service PID 4095686→33109, served JS exact SHA256 4393506c, FRESH HTTP200. Production GET-only Chromium verified **390/768/1200/1440** after 19 seconds: 4/4 Primary Sonar badges now `STEP DATA_UNAVAILABLE · RECHECK` instead of indefinitely `Memeriksa bukti Sonar…`, 0 JS errors/failed GET/overflow, WHY/BLOCKER/NEXT preserved. Native WATCH line fail-closed to exact original owner source, no READY. Existing original BS/PAPER/BE/LIVE unchanged. Immutable old Web release `abc8856e...` preserved for rollback. Full audit in `docs/operations/SPOT_V4_R2_WEB_SONAR_NATIVE_AVAILABILITY_20261015.md`.

## 2026-10-15 — Web R2 Primary Sonar 16s deadline across refresh + exact Native WATCH visibility

- Fixed a real Chromium 19s persistent Primary `Memeriksa bukti Sonar…` problem: the 16s fallback formerly reset on every periodic card replacement while its per-symbol network request stayed pending. Timeout is now based on the original cached request start; fails closed to STEP DATA_UNAVAILABLE/RECHECK until verified response. Read-only Watch/Recency availability line displays only exact-current Native Pattern/Lane WATCH source rows even outside Primary and the first 16 secondary rows, never granting READY or changing ordering. Existing app.js cache key bumped. GET-only browser QA at 1440/390 plus native positive fixture/negative timeout. See `docs/operations/SPOT_V4_R2_WEB_SONAR_NATIVE_AVAILABILITY_20261015.md`. Original BS/BE/PAPER/LIVE and Stage remain unchanged.

## 2026-10-15 — Web MEGA three-panel decision label consistency (R1)

- Fixed Trade Decision Board treating `MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP` + BS `WAIT_RETEST` as terminal `SKIP / INVALID` due to substring matching. Now only explicit terminal INVALID tokens grant SKIP, independent WATCH classification remains observational and READY unchanged.
- Show BS genuine P5 WAIT blocker and next recheck in Decision Board and Rotation Candidates; rename `Stage / Status` to `Rotasi / Gate BS` to distinguish rotation status from canonical Movement Stage. Bust app.js asset cache.
- Regression tests and source grounding: `tests/test_spot_v4_web_bs_gate_classification_20261015.py`, `docs/operations/SPOT_V4_WEB_MEGA_THREE_PANEL_GATE_CONSISTENCY_20261015.md`. No BS/PAPER/Telegram/BE/LIVE modification.

## 2026-10-15 — LIVE original Unified BS Native 14 Pattern/3 Lane to Web accepted (MEGAUSDT)

- First **real regular active Unified BS cycle** after source cutover generated **one signed MEGAUSDT original-owner Native WATCH** at 11:45:46 UTC, episode 207 and active Generation UG-5b7bd28de7d4f25777ec, actual four closed 15m/1h/4h/1d frames each with 14 canonical Pattern labels and FAST/MEDIUM/SWING WATCH keys. SHA256 receipt integrity PASS, root-owned original ledger 0600. Original BS Stage sidecar `status=PASS`, Native checked=5, appended=1. Existing unchanged Web live API `/api/v3/live-root` returned `native_watch_observations=1` among 77 candidates, MEGAUSDT `EXACT_CURRENT_OWNER_WATCH_ONLY`, no Native-granted READY. BS service completed normally and timer active, Web FRESH/HTTP200, PAPER/BE/LIVE unchanged. Natural Stage progression and full READY Entry/SL/TP remain pending. Receipt in `docs/operations/SPOT_V4_R2_ACTIVE_BS_NATIVE_WATCH_PROD_CUTOVER_20261015.md`.

## 2026-10-15 — Direct active Unified BS Native Stage/Pattern/3 Lane production source cutover

- Merged #1226 exact Git SHA `99c63d...`: narrow patch deployed in the **existing active BS Stage child slot**, original BS source root, new root-owned SHA-pinned immutable Stage/Native bridge, root-only `SPOT_V4_ACTIVE_NATIVE_WATCH_MODE=WATCH_ONLY`. The existing BS service was idle before file changes and its timer briefly paused/restored, original parent/source and environment privately backed up. New parent SHA `82ad4b4d...`, bridge SHA `12301a2d...`, immutable Stage module pins/runtime import PASS, original timer active, Web FRESH and unchanged. Real 74-source private current BS clone yielded one HAEDALUSDT valid Native 14 Pattern × four TF + three-Lane WATCH accepted by current Web reader, but **active Web Native receipt publication still pending the next regular BS cycle**. No READY/PAPER/BE/LIVE alteration. See `docs/operations/SPOT_V4_R2_ACTIVE_BS_NATIVE_WATCH_PROD_CUTOVER_20261015.md`.

## 2026-10-15 — R2 direct original-active-BS native 14 Pattern/3 Lane WATCH source bridge

- Do **not** extend the stale S8-to-Web research path. Wire the existing live Unified BS parent Stage child slot directly to exact reviewed immutable original Stage+Native owner source under an explicit `SPOT_V4_ACTIVE_NATIVE_WATCH_MODE=WATCH_ONLY` flag. Stage-only when off; root-owned source SHA pins, current active BS research root, no credentials, public-market-only and all trading-authority flags false. Existing Web GET rejects stale/forged/other-episode Native receipts. Real private snapshot of **74 current BS opportunities/33 active generations** generated **one HAEDALUSDT 4-timeframe/14 Pattern/three-Lane signed Native WATCH** accepted in-memory by the existing live Web read model. No live owner or Web mutation in compatibility test. 74 focused tests PASS. Runbook: `docs/operations/SPOT_V4_R2_NATIVE_ACTIVE_BS_TO_WEB_DIRECT_20261015.md`.

## 2026-10-15 — R1 WAL history timeline deployed to Web (PR #1203)

- PR #1203 merged main `38fa38f8da52e68a5bb4c142e83e34db993c7db5`; deployed root-owned Web source `3dd943e25c188d0944a4aaa26f1914fd3c894fa8` at PID `4004030`. 55/55 exact Web source files passed SHA parity and 14/14 focused local tests PASS, governance/docs PASS.
- Real WAL 13-Oct WIB journal filter and 15-event cross-day status excerpt served HTTP 200 post-cutover; `WAIT_RECLAIM` remains historical observation, never BUY. Existing Live Monitor/BS/PAPER/Telegram/BE/LIVE unchanged, no trading authority granted. Prior Web release `00f66adb...` preserved for rollback.
- R2 current Native Stage/Pattern remains blocked by stale S8 Oct13 source vs Legacy Oct15 and not solved by Web-only deployment. Details: `docs/operations/SPOT_V4_R1_PR1203_WAL_WEB_CUTOVER_20261015.md`.

## 2026-10-15 — WAL historical status continuity and exact WIB date filter (R1 Web)

- Add a bounded, source-authentic 5-day observed-status excerpt in the existing Candidate Workspace and an optional WIB date filter on the GET history endpoint. WAL 13 Oct 14:18 WAIT_RECLAIM evidence becomes inspectable without generating BUY/READY or synthesizing Stage/Pattern/Lane. No BS writer/PAPER/BE/LIVE change.
- Tests and release evidence: `tests/test_spot_v4_p4_wal_cross_day_history_ui_20261015.py`; `docs/operations/SPOT_V4_P4_WAL_CROSS_DAY_HISTORY_UI_20261015.md`.

## 2026-10-15 — Final merged candidate operator read-only root preflight accepted

- Exact source SHA `b2da899e0019205ccba964a312e965e55b558977`, operator SHA256 `0ed5ac6c...`, passed new protected `--preflight-only` after avoiding a temporary Python stdlib module shadowing basename. Candidate S8 still has 67 stale Oct13 source rows and Web remains FRESH with no Native current receipt; **no market cycle started**, no persistent S8 unit activated or trading cutover. 101 security tests passed. See `docs/operations/SPOT_V4_R2_S8_FRESH_NATIVE_SINGLE_OWNER_ONESHOT_20261015.md`.

## 2026-10-15 — Mandatory cleanup of both Native S8 transient units before any one-shot

- Before executing merged PR #1223 source, identified missing stop of the transient nonroot original BS parent on root `systemd-run --wait` interruption/timeout. Now always stop *both* temporary owner and public GET-only UDS broker even if one stop fails, independently confirm neither unit active, verify socket and original service parity, and fail closed otherwise. Added parent stop failure negative coverage; **101/101** S8/Stage/Native security regressions PASS. No root nontrading candidate cycle executed and no LIVE/PAPER/BE/Web modification. Runbook: `docs/operations/SPOT_V4_R2_S8_FRESH_NATIVE_SINGLE_OWNER_ONESHOT_20261015.md`.

## 2026-10-15 — Fresh immutable S8 single-original-BS-owner nontrading one-shot source

- Introduce a strict `--preflight-only` / `--execute-once` original Unified BS S8 candidate one-shot, sourcing exact immutable `5fa1d5ee...` and existing credentialless public GET-only UDS broker under nonroot private-network Stage owner boundaries. Preserves legacy timer and all S8 candidate units inactive, root-private candidate-state backup, no Web publication, forced fail-closed four fresh source snapshots and persisted Native checked/appended diagnostic. Broker cleanup on any failure. 10 dedicated tests and related S8/Native/Web regression in `docs/operations/SPOT_V4_R2_S8_FRESH_NATIVE_SINGLE_OWNER_ONESHOT_20261015.md`; source-only, no production deployment or trading action.

## 2026-10-15 — S8→Web Native WATCH source-root alignment preflight (read-only, fail-closed)

- Actual root-immutable R2 source 5fa Unified BS parent and original Stage-owner entrypoints booted successfully as **nonroot `spotv4bs`** under strict `PrivateNetwork/AF_UNIX/IPAddressDeny/ProtectSystem` sandbox with trading hard blocked; no running service touched. Found source-coherence blocker: S8 has 67 stale Oct 13 Opportunity rows, legacy Web has 74 Oct 15 rows; **0 common Opportunity+episode identities**, 0 S8 generation fresh within 15 minutes versus 26 on Web. Created pinned root read-only preflight for exact current four original Opportunity/MC/Phase3/Generation packet hashes across S8 and Web; actual host returns correct `BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT` exit 3, zero native publishing and zero trade authority. **119/119** related tests PASS. Runbook: `docs/operations/SPOT_V4_R2_NATIVE_CROSS_ROOT_PUBLISHER_PREFLIGHT_20261015.md`. LIVE/READY/PAPER/BE/Web unchanged.

## 2026-10-15 — R2 native same-owner merged SHA 5fa immutable 2955-file stage verified

- Merged PR #1219 exact source `5fa1d5ee355d768b8b19e2865023fd224c0c8c87` staged root-only inert with 2955/2955 Git bytes/modes, exact 13-path manifest, 10 protected S8 blob parity, 5285/5285 previous trusted venv SHA256 parity, BS and Stage no-network smoke and original S8 unit states unchanged. **No live BS native ledger publication** or READY/PAPER/BE/LIVE cutover. See `docs/operations/SPOT_V4_R2_NATIVE_WATCH_SAME_BS_OWNER_OPTIN_20261015.md`.

## 2026-10-15 — Native 14 Pattern/3 Lane opt-in on SAME immutable BS Stage owner

- The live BS parent remains an earlier source release than the reviewed R2 immutable source, so Web correctly shows 0 current Native WATCH. Added **source-only** opt-in to the existing Unified BS Stage-receipt subprocess (not another scanner/timer): `SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY` is accepted only under the trusted immutable S8 code-root selection, default Stage command unchanged, legacy/malformed opt-in fail closed. Required strict actual persisted same-cycle native telemetry to avoid false PASS and retained literal Stage AST guard and all blocked READY/PAPER/BE/LIVE flags. **120 tests + 23 S8 subtests PASS**; no active scheduler, env, Web or ledger mutation. See `docs/operations/SPOT_V4_R2_NATIVE_WATCH_SAME_BS_OWNER_OPTIN_20261015.md`.

## 2026-10-15 — R2 Native WATCH Web-only production exact-SHA cutover PASS

- Merged PR #1217 SHA `00f66adb...` root-staged 55/55 Git Web source blobs; Chromium 4/4 viewport PASS; restarted **only** fresh-rotation-web PID 3951865 with FRESH HTTP 200. Original owner Native ledger absent means 0 current Native signals (correct) and no current Stage/READY fabrication. Previous Web source kept for rollback, no BS/PAPER/BE/LIVE mutation. Receipt `docs/operations/SPOT_V4_R2_EXACT_NATIVE_WATCH_WEB_READMODEL_20261015.md`.

## 2026-10-15 — R2 exact-current Native 14 Pattern/three-Lane Web WATCH source bridge (source only)

- Added a strict GET-only read model for original-owner Native Pattern/Lane WATCH receipts: canonical JSON hash, source packet SHA256 binding to exact current Opportunity/MarketContext/Phase3/active Generation+episode, <=900 sec freshness, 14 canonical SMC labels for each independently verified 15m/1h/4h/1d with mandatory `fast_15m` evidence hash, and all trade authority flags false. Candidate Reconciliation API and Primary4 cards show a clearly separated observational WATCH only if true; canonical READY/Stage/current Pattern fields untouched. Default production original-owner native ledger absent: zero live native current results, no fabricated UI signals. 73/73 Web/API/source tests PASS. Details: `docs/operations/SPOT_V4_R2_EXACT_NATIVE_WATCH_WEB_READMODEL_20261015.md`.

## 2026-10-15 — Real 14 Pattern / three-Lane WATCH receipt accepted offline after FAST 15m verifier fix

- Actual isolated native owner cycle on immutable `fbac70d...` source: 68 current source identities at preflight, five real Spot observations, **one signed PRE_GAINER Stage receipt (INITUSDT)** and **one signed native 14-Pattern/four-TF/three-Lane WATCH receipt (IOTXUSDT)**. External checker erroneously denied valid independent FAST 15m timeframe. Fixed its strict allowlist to include 15m, require independent `fast_15m` source hash and reject wrong 5m/bad hashes; archived natural root scope reverified **PASS offline**, no rerun or live mutation. 111 tests PASS. Still no native current Web/READY. See `docs/operations/SPOT_V4_R2_NATIVE_FBAC_DIAGNOSTIC_FIXED_NATURAL_ONESHOT_20261015.md`.

## 2026-10-15 — R2 immutable fbac 2947-blob source and fresh Native natural one-shot operator

- Staged root immutable source `fbac70d539d055a5b3332012c6ae065a4940fdc1` from corrected Stage opt-in diagnostics (PR #1214), 2947/2947 Git blobs, 6 reviewed deltas, 10 S8 protected blobs, 5285 SHA256-matched prior trusted venv files. No candidate service activated; production Web unchanged. Added NEW distinct source-pinned root one-shot operator with `r2native2-*` state scopes and original nonroot UDS/PrivateNetwork trading boundaries. First `5c00ee` run was correctly blocked on absent Native persisted counters; do not reuse previous token. New source-focused tests 39 PASS. See `docs/operations/SPOT_V4_R2_NATIVE_FBAC_DIAGNOSTIC_FIXED_NATURAL_ONESHOT_20261015.md`.

## 2026-10-15 — R2 native Watch one-shot diagnostics fail-closed fix

- Exact new root test of Native Pattern/Lane (`864a784…` runner with immutable `5c00ee…` source) passed fresh 75-cohort preflight, but stopped safely at `NATIVE_WATCH_DIAGNOSTICS_INVALID`: the original Stage owner computed Native counters but its diagnostics allowlist silently dropped all four opt-in Native fields. 5 real candidate checks, 0 Stage receipts and 0 Native receipts; blockers Stage `NO_CAUSAL_NEW_STAGE_EVENT=1` and `PHASE3_GENERATION_EXACT_CAUSAL_JOIN_FAILED=4`. No live/READY/PAPER/BE or Web mutation. Add strict allowlisted Native diagnostic counters **only when opt-in true** with rejection of inconsistent counts, while default Stage remains byte-contract compatible; 77 focused tests PASS. Details and next-release retest constraints in `docs/operations/SPOT_V4_R2_NATIVE_2944_IMMUTABLE_STAGE_AND_ONESHOT_20261015.md`.

## 2026-10-15 — Native R2 immutable 2944 blob staging and separate no-trading Stage+Pattern+Lane one-shot

- Root-staged exact Git `5c00ee928b8f192b8d4e5c483c0c8b45c965eb6f` immutable R2 source with **2944/2944** Git blob parity, exact 17-path allowlist, ten S8 sensitive source blob pins and **5285/5285** trusted venv file hash parity. All five S8 candidate services remain disabled/inactive, original BS/PAPER timers unchanged, no trade or Web runtime change. Added a **new** explicit root-only once-only `--emit-native-lane-watch` source acceptance operator: nonroot public market UDS and AF_UNIX-only BS owner, signed observable Stage/14 Pattern/3 Lane receipts, READY/PAPER/BE/LIVE always false. Operator source focused tests 39 PASS. Natural source execution still pending. Runbook: `docs/operations/SPOT_V4_R2_NATIVE_2944_IMMUTABLE_STAGE_AND_ONESHOT_20261015.md`.

## 2026-10-15 — R2 14 Native Pattern + 3 Lane source-truth WATCH capture (not deployed)

- Added optional `--stage-receipts-only --emit-native-lane-watch` to the existing Unified BS Opportunity owner: capture its already-fetched 1H/4H/D1 real native evidence, optionally independently retrieve 15M only for active Generation, validate 14 SMC Pattern types per verified timeframe and independent FAST/MEDIUM/SWING observational Lane statuses, and SHA256-link a bounded WATCH packet to exact Opportunity/MarketContext/Generation/episode identity. No Stage transition, READY or trading authority inferred. Default Stage owner unchanged; current runtime not switched. Regression 420/420 Stage/native/Lane and 140/140 S8/Web boundary PASS (partly overlapping suites). Source and tests: `docs/operations/SPOT_V4_R2_NATIVE_14PATTERN_THREE_LANE_WATCH_SOURCE_20261015.md`.

## 2026-10-15 — R2 natural BS-only closed-bar source cycle observed, no Stage event

- Git exact operator SHA e8261f90002326723d1a54f924255c687df6942a after scoped umask fix successfully ran once in isolated nonroot BS and separate nonroot public market broker. 71 exact current 4-way Opportunity identities, 5 coins examined, 0 Stage receipts, five truthful `NO_CAUSAL_NEW_STAGE_EVENT` blockers. Both transient processes stopped; original producer/timers/PAPER/BE/LIVE/Web source unchanged. This is successful *execution*, not an observed Stage transition. Record: `docs/operations/SPOT_V4_R2_P1_BOUNDED_NATURAL_STAGE_OWNER_20261015.md`.

## 2026-10-15 — R2 Stage one-shot scoped root umask traversal fix

- First signed one-shot after PR #1209 failed closed without original state mutation: root private `umask=0077` masked the unique parent folder from requested 0750 to 0700, blocking UID979 Stage worker. New one-shot operator explicitly reattests root:spotv4bs parent 0750, preserves root-owned 0440 sources and UID979 only-scoped ledger write root; adds regression proving exact modes. See Stage P1 bounded natural source runbook.

## 2026-10-15 — R2 P1 bounded BS-only Stage natural one-shot source

- Added a distinct once-only, fail-closed, original-owner `--stage-receipts-only` observation operator with root-verified coherent Opportunity/Market Context/Phase3/Generation snapshot, private scoped write root, `spotv4bs` AF_UNIX-only/PrivateNetwork systemd-run and separate limited public Binance market broker; no other BS scanner, active systemd unit, PAPER, BE, LIVE, Telegram or READY mutation. Root read-only upstream preflight 71/71 PASS; 101/101 root Stage/Native/S8 tests plus 106/106 nonroot public-market/broker contract tests PASS. Exact source and release specification: `docs/operations/SPOT_V4_R2_P1_BOUNDED_NATURAL_STAGE_OWNER_20261015.md`. **Natural one-shot runtime not yet executed, native producer Stage/Pattern current not yet live.**

## 2026-10-15 — R2 Stage WATCH history Web production cutover PASS

- Git merge PR #1207 `fc2aede7ea2ac014e84a4ba1065831796af06ee8` deployed Web-only: root-owned 54/54 exact blob manifest, Chromium real browser 390/768/1200/1440 4/4 PASS, 57/57 Web regression PASS, actual Web PID 3856923 HTTP200 FRESH. Original Web R1 `0ad125fb…` remains rollback-ready; five S8 candidates inactive; READY/PAPER/BE/LIVE untouched. 36 signed source Stage WATCH receipts, bounded last 32 returned via API as **history only**, no fabricated current Stage/Pattern. Receipt: `docs/operations/SPOT_V4_R2_SIGNED_STAGE_HISTORY_WEB_PRODUCTION_CUTOVER_20261015.md`.

## 2026-10-15 — R2 original Stage WATCH historical read model (Web source only)

- Added bounded root-owned, SHA-verified original Unified BS Stage historical receipt projection to Candidate Reconciliation, never current Stage/Pattern/READY. Exact symbol+opportunity+episode required for candidate history. 36/36 actual VPS receipts hash-valid, 17 focused tests PASS; future/tampered/untrusted history fails closed. No active Web deployment. Details: `docs/operations/SPOT_V4_R2_SIGNED_WATCH_STAGE_HISTORY_WEB_READONLY_20261015.md`.

## 2026-10-15 — R2 P1 integrated immutable source staging PASS (runtime still untouched)

- PR #1153 source merged and PR #1205 strict old/new blob count operator repair merged to main. Root executed exact signed S8 P1 inert operator on Git SHA `f74074a079e48e030215a083952f208f042dfcf1`: **2933/2933 root immutable release Git blobs PASS, candidate BS/PAPER help-smoke PASS**, original 2888-blob source retained. Five S8 candidates remain inactive/disabled; no PAPER, Telegram, BE, LIVE, order, or Web R1 restart.
- Production Web R1 remains `0ad125fb…` FRESH; source receipt and remaining Stage/Pattern/Lane BS-only natural/GET bridge steps: `docs/operations/SPOT_V4_R2_P1_INERT_SOURCE_STAGING_RECEIPT_20261015.md`. Full 3-objective UI is NOT DONE.

## 2026-10-15 — R2 inert release exact OLD and NEW tree counts (runtime fail-closed repair)

- First root inert stage attempt for merged R2 SHA `f9380dd0ced49c8140d7327c127a6a928cde6316` failed safely at `unexpected_git_tree_count`: the old 2,888-blob immutable source was mistakenly passed through the candidate 2,933-blob validator. No candidate service started, no release published and no trading state changed.
- Corrected original inert S8 P1 operator to require **role-specific exact manifest counts**: 2,888 on trusted old release, 2,933 on future candidate. Added regression for both call-site roles and mismatched count denial. Exact 46-path changed-file allowlist, ten protected S8 blobs, five Social Radar blobs, Git remote pin, and all systemd/PAPER safety gates remain unchanged. Root staging must be rerun on the next merged exact SHA only.

## 2026-10-15 — R2 P1 source integration to R1-live main, exact inert gate repin (NOT DEPLOYED)

- PR #1204 merged into source branch #1153 at `76dab0ccfd98ce907e34a9cfcf4a3994e7990bae`. Merged exact latest main `e3ce7ba82ce2d45f2eef1ad58eed65fff244af79` in a clean isolated worktree; one CHANGELOG conflict resolved without dropping either R1 or P1 history. **R1 Web remains unchanged byte-for-byte against main**.
- Exact reviewed R2 source delta grows from 45 to **46 files** solely to include `docs/operations/SPOT_V4_R2_CAUSAL_STAGE_CONTEXT_ROLLOVER_20261015.md`; merged total Git tree **2933 regular blobs**, original immutable S8 baseline remains **2888**. Updated existing inert stage operator and tests to pin the new main SHA, exactly 46 expected paths, 2933 blobs. All ten old S8 sensitive blobs + five Social Radar blobs remain protected and match.
- P1 Stage source is still WATCH only; negative exact source, SHA, systemd, and credential controls preserved. All existing Web routes/R1 First Seen source identical to deployed main; PR #1203 WAL not included. **No root staging, scanner run, systemd restart, READY, PAPER, Telegram, BE, LIVE or Binance order.**
- Release status: **R2_SOURCE_MERGE_TESTS_PASS / R2_IMMUTABLE_PROD_STAGE_NOT_RUN / R2_UI_3_GOALS_NOT_FULL**. Separate natural Stage/Pattern/Lane end-to-end acceptance and GET-only UI projection remain required before FULL.

## 2026-10-15 — R2 source-only signed Stage snapshot rollover, no trading cutover

- Fix existing Unified Opportunity Stage receipt writer: rotate per-cycle Market Context snapshots without resetting a signed same-opportunity/same-episode observational Stage; exact owner ID, new closed 1H, prior hash, chronological as-of, 24h freshness and root-safe provenance remain required. Link old/new source IDs in signed receipt, continue only Stage WATCH. All READY/PAPER/BE/LIVE mutations remain false.
- Regression 432/432 PASS (344 lifecycle + 88 S8/Phase3 security), including original owner and 14-Pattern/three-Lane tests. **Not merged/deployed** to active BS. Details: `docs/operations/SPOT_V4_R2_CAUSAL_STAGE_CONTEXT_ROLLOVER_20261015.md`.

## 2026-10-13 — P1.4 natural Stage progression blocker proven (NO GO)

- Review found Market Context ID is SHA-derived from Opportunity ID + observed_at; new natural snapshots create new Market Context identities by design. Stage receipt writer and builder reject reuse of prior PRE_GAINER across different Market Context IDs, so the existing V1 cannot provide the requested cross-cycle PRE_GAINER→later Stage timeline. This is an integrity/safety protection that must not be bypassed.
- Added paired as-of test with a genuinely later 1H close and matching current Phase3/Generation/Market Context, confirming `EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER` (no fabricated Stage).
- Tightened inert staging preflight from subset-delta to exact equality of all 45 reviewed changed paths (missing as well as extra change fails closed); new root staging must not occur until an independently reviewed, versioned cross-snapshot episode-continuity contract is designed and accepted.
- No root changes; P1 source stage-label tests pass but **natural timeline acceptance remains blocked by source contract**, not merely lack of observed market movement. Proposed V2 episode-continuity design in `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`. PR #1153 remains unmerged; no PAPER, Telegram, BE, LIVE or READY changes.

## 2026-10-13 — P1.4 rebase acceptance: Social Radar preserved, PR ready for independent review

- Verified new main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` and merge sync into PR #1153; five Social Radar Shadow files unmodified (all exact Git blob parity). P1 delta 45 files, full tree 2930 blobs, existing S8 security pins unchanged.
- New root-only inert stager manifest updated to new baseline/tree and five Radar blob pins; source-only QA exact HEAD `9c7bca850d9e3d103c37ffc60116ad11f3adcfd1`: **1112 pytest PASS**, canonical governance PASS, docs sync PASS. 55-second bounded Stage receipt and fail-closed timeout tests added; natural acceptance spec includes UDS, closed T0 provenance, rollback.
- PR #1153 transitioned from Draft to **Ready for Review**, but independent APPROVED review still missing, so neither merge, root staging, nor natural BS-only acceptance was executed. No PAPER/READY/BE/LIVE/Telegram changes.
- Runbook: `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`.

## 2026-10-13 — P1.4 re-pin after main Social Radar #1182

- Merged Git main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` into Draft P1 PR #1153. Five newly added Social Radar Shadow files preserved unchanged (5/5 exact Git blob parity, no duplicate scheduler or new authority). P1 changed paths remain 45; whole source tree now 2930 blobs (previously 2925).
- New distinct inert P1 release operator now pins new main and 2930 blobs, retains old S8 immutable 2888 source and ten security blob parity checks, and adds five fixed Social Radar blob pins. Root stage remains forbidden before reviewed merged main SHA.
- Extended tests with Social Radar 5-blob/zero-delta controls and existing Opportunity Stage sidecar subprocess 55s upstream skip/timeout fail-closed contracts. Selected Social Radar+P1/S8 223 pytest PASS; 82 contract/credential pytest PASS (subset overlaps). All validation source-only.
- Detailed separate future BS-only natural operator acceptance specifies existing UDS/AF_UNIX isolation, bounded Stage child 55s, exact as-of Stage provenance, expected UNOBSERVED behavior, scoped backup/rollback and no READY/PAPER/BE/LIVE.
- PR #1153 review still pending; no root staging or production cutover. Runbook: `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`.

## 2026-10-13 — P1.4 inert staging verified remote-main provenance

New P1 inert root stage rejects locally forged origin/main and untrusted remote, checks live GitHub main before any stage write. 21 source safety tests PASS; 275 selected P1/S8 regressions PASS. Inert helper hash e9116a06fd6d20596289955d5ea9ab3800fc9e08daa46e2cc754a77c792bcda6; manifest 45 changed paths, 2925 blobs. PR #1153 Draft/no independent review, no root stage or live acceptance. Root procedure: docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md.

## 2026-10-13 — P1.4 new immutable inert staging source (ROOT NOT RUN)

- Prepared a NEW P1 root-only inert staging operator `scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py` on PR #1153, separate from consumed Phase78 stage/natural operators. It requires an exact future reviewed merged main SHA and clean checkout, fixed P0 base, 45 allowed changed files and Git tree count 2925 vs prior immutable 2888, all Git blob owner/mode parity, trusted venv, pin-preserved client/broker/PAPER, five S8 disabled/inactive units, legacy timers active and no PAPER approval.
- Added 19 test cases for immutability and root gating (PASS). Inert staging can publish only a new Git source+venv tree; it does not run BS cycles or touch systemd/pointers/orders/READY.
- Nonroot VPS verification showed 5 S8 candidates disabled/inactive, 3 legacy timers active, all expected effective unit SHA pointers match and previous `0e90df...` release root-owned 0755. Root byte-parity staging and future BS natural acceptance remain **NOT EXECUTED**.
- Source audit runbook: `docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md`. PR stays Draft until independent exact-SHA review; Stage transition after PRE_GAINER still UNOBSERVED. No cutover, no new scheduler, no BE/LIVE/PAPER.

## 2026-10-13 — P1 Stage/Pattern/Lane source synchronization checkpoint (NOT DEPLOYED)

- Synced existing PR #1153 with exact P0 main `816c680c107187021309bcfb4d17e75c9c2c9ba5` through merge commit `917c32f2e448f6dc9192a1755ba5add3a9314c64`; resolved sole `CHANGELOG.md` conflict preserving both histories. Existing S8 invariant release files untouched.
- Verified exactly 8 observational Movement Stages, 14 native geometry Pattern labels, and independent FAST/MEDIUM/SWING WATCH Lane sources. Added 74 fail-closed contract tests covering 14 patterns x 5 timeframes with no candle → `UNAVAILABLE`, no READY/BE/LIVE; existing causal Stage/Pattern/Lane suites remain present.
- Exact source HEAD `0d8039622511038dd5b9c0298fd5beb35dc67d20` plus docs: **1,069 targeted pytest PASS**, 11 warnings; earlier merged-worktree 771 PASS. No natural stage transition after archived PRE_GAINER yet proven; no 14 current pattern packet or active three-lane source proof.
- Historical consumed S8 Phase78 exact-delta operator test **expected FAIL** on new source (verified full Git history). Do not widen/reset it. New independently approved immutable P1 merged-SHA release/staging + root natural BS-only acceptance required before runtime.
- Four-state Pattern statuses observed (`FORMING/CONFIRMED/FAILED/UNAVAILABLE`), while master plan also enumerates `CONFIRMING/INVALIDATED`: no unsupported statuses invented. Pattern WATCH does not create Spot SHORT, canonical Lane, READY or trade.
- Full reviewer gate: `docs/operations/SPOT_V4_P1_STAGE_PATTERN_LANE_INTEGRATION_GATE_20261013.md`. Verdict `P1_SOURCE_TESTS_PASS / P1_GIT_SYNC_DONE / P1_RUNTIME_HOLD / NO_PAPER_BE_LIVE_CHANGE`.

## 2026-10-13 — Chat C source diagnosis of real Parent Thesis starvation

- Live Final Qualification 72 rows: all 72 lack lane/profile/strategy/
  structural thesis invalidation (65 WAIT_ENTRY_POLICY, 7
  WAIT_LANE_EVIDENCE). Parent Thesis HTF symbols and contexts both 0.
- This is missing upstream causal lane evidence, not a confirmed
  zero-pattern result. WATCH must remain non-authoritative.
- Source-only diagnostics and handoff updated; no live mutation.

## 2026-10-13 — Chat C PR1153 S8 main 63c7 and UI evidence gate

- Reconciled SMC/Stage/three-lane WATCH source with S8 main 63c7fbca.
- 839 core and 262 S8 security PASS; historical exact delta
  immutable operator rejects new Chat C sources as designed.
- Five natural hashed PRE_GAINER Stage receipts only, no next Stage.
  Parent Thesis contexts zero, live Pattern/Lane evidence unavailable.
- Chat B must authorize a NEW exact-SHA immutable staging manifest
  before integrated runtime cutover. No READY/PAPER/BE/LIVE changes.

## 2026-10-13 — Chat C PR1153 latest main #1174 additive sync

- Merged exact main 91c7a6f0 with Chat B late-stage S8 forensic
  operator #1174 into existing Draft PR1153; no conflicts, no
  changes to L3/L4 source or protected S8 network/trading control.
- Postmerge targeted 113 tests PASS including new #1174, path fixes,
  Stage/Lane WATCH; prior full L3/L4 826 PASS + 10 subtests and
  S8 security 268 PASS remain byte-identical in existing source.
- Natural Stage next transition and live Pattern/Lane provenance
  remain not proven; production state untouched.

## 2026-10-12 — Chat C PR1153 sync to f026 main and S8 path fixes

- Merged newer S8 main f026e859, including #1169–#1173, into the
  existing Chat C integration. Preserved Phase2–6 protected BS-owned
  path flags alongside research-only Stage receipt sidecar.
- Updated outdated S8 hotpath test expectations to deny legacy
  candidate state and validate exact protected BS source flags.
- Latest 106 focused path tests PASS, 826 L3/L4/inert tests PASS
  plus 10 subtests, and 268 S8 security regressions PASS.
- Read-only runtime: 71/71 source identity joins; four previous
  PRE_GAINER Stage receipts valid, no next-stage transition proved;
  Parent Thesis 0 and Stage cycle diagnostics absent.
- No READY, PAPER, BE, LIVE, Telegram, UI or production mutation.

## 2026-10-12 — Chat C PR1153 S8 pin and latest main acceptance

- Clean merge of exact main 366426170a674b1f62579652525deb5d95e4d6bc
  into the existing source-only L3/L4 PR #1153, retaining immutable S8
  client, Fresh Rotation legacy/S8 pins, broker and transport bytes.
- Previously failing isolated Fresh Rotation pin 1/1 PASS.
- 730 targeted L3/L4 PASS plus 10 subtests; 214 S8 targeted PASS.
- Four valid legacy PRE_GAINER Stage receipts; future Stage progression
  and S8 Stage cycle diagnostics not yet proven.
- Source ready for Chat B exact-SHA review; zero runtime/READY/PAPER/BE/LIVE
  or Telegram changes.

## 2026-10-12 — Chat C L3/L4 to exact S8 main (isolated source only)

- Integrated 14 existing SMC detectors, eight-stage causal receipts,
  optional FAST 15m, and three-lane Parent Thesis WATCH on main 95c97840,
  without blind merge of stacked drafts #1131/#1139.
- Preserved exact S8 security Fresh Rotation/Pure BS/client/UDS transport.
- 720 L3/L4 PASS + 10 subtests; 193 S8 PASS with one baseline client
  blob-pin mismatch, retained fail-closed for Chat B release owner.
- Root legacy ledger now has four real hashed PRE_GAINER WATCH receipts.
  No Stage continuation, READY, PAPER, BE, LIVE or UI release claimed.
- Handoff: docs/operations/SPOT_V4_CHATC_L3L4_S8_EXACT_MAIN_SOURCE_RECONCILIATION_20261012.md.
## 2026-10-15 — R1 Web First Seen deployed (single-operator Git-first release)

- PR #1202 merged to main `8ff31dd401d6570e2394639492c955c27ceff5a3`. Exact source release `0ad125fbcaec87fc3f3d10a34e18ca2c2b55c8d7` is now active via root-trusted `fresh-rotation-web.service`; 53/53 file SHA256 parity, 28/28 rerun focused local tests PASS.
- Actual post-cutover Web PID `3812435`, `/`, `/candidate` and `/api/v3/live-root` HTTP 200, 67 exact Unified BS First Seen among 71 candidate reconciliation rows; zero newly fabricated Stage/Pattern/READY. Rollback release `cee42cc16e7e41e54b0a9df23cf5c53f38c09354` retained.
- Scope is R1 Web-only; BS, PAPER, Telegram, BE and LIVE untouched. Eight Stage/fourteen Pattern authentic producer publication remains pending. Full receipt: `docs/operations/SPOT_V4_R1_PR1202_WEB_PRODUCTION_CUTOVER_20261015.md`.

## 2026-10-15 — R1 Web observation: exact First Seen + honest Stage/Pattern (source-only)

- Existing GET-only Candidate Reconciliation projects `first_seen_at` strictly from the exact Unified BS opportunity identity, labeled `UNIFIED_BS_OBSERVED_WINDOW` (not all-time history); malformed/future data and symbol-only joins stay `UNAVAILABLE`.
- Eight Movement Stage and fourteen Pattern **are not yet published by the accepted runtime producer**. Read-model fields remain explicit `UNAVAILABLE_SOURCE_NOT_PUBLISHED`, never aliased from Rotation, generic Market Mover, historic research, or fabricated READY.
- Existing Live Monitor Primary-4 now shows First Seen / native Stage status / SMC Pattern status / verified canonical Lane next to existing WHY/BLOCKER/NEXT. Candidate Detail renames the old misleading Stage field to `Rotation / Status`.
- Scope: `WEB_OBSERVATION_ONLY` source candidate; no deployed Web SHA claim, no source Stage producer, S8/PAPER/Telegram/BE/LIVE mutation. PR #1153 Stage-continuity gap remains a separate R2 blocker. Canonical 20-minute Change Control and exact-SHA deployment approvals preserved.

## 2026-10-13 — P0 67-cohort frozen evidence acceptance

- Exact 67-cohort follow-up: 11 of 11 Matrix no-match rows have valid frozen T0 threshold-failure traces; 271 cell-rule fail events, zero reported missing-feature failures, and no FAST-only ingress suppression. Four widespread failed features across all 11: RS vs BTC 1H, RS vs BTC 4H, EMA13 15M hold, and coin 4H return. Rule failures do not establish economic false negatives.
- The remaining single exact-identity Lane row shows WAIT_15M_STRUCTURE_RESET with a failed execution gate and valid causal-boundary flag. The restricted output does not independently re-evaluate individual candles. Phase6 zero qualified, Phase7 all wait, Phase8 all pending and zero READY are consistent.
- Added nine synthetic Phase6→7→8 chained tests. Valid evidence forms a complete pending plan without READY; invalid 15M, entry WAIT, active resistance, unavailable tick, exchange non-trading, risk geometry, or wrong identity stays blocked.
- P0 source/frozen cohort PASS. No deployment or trading gate changes; unpromoted room proxy remains annotation-only. Full evidence: docs/operations/SPOT_V4_P0_PHASE4_TO_PHASE8_67_COHORT_CAUSAL_ACCEPTANCE_20261013.md.

## 2026-10-13 — P0 protected 67-cohort verified; redacted frozen T0 Lane reasons + 15M guard follow-up

- Operator actual root-only SHA-pinned Phase4–8 same-cycle readback: 67 Opportunity, Phase4 18 Generation/49 missing, Phase5 12 ENTRYABLE/55 other, 12 Lane evidence, 11 NO_REVIEWABLE_MATCH with zero post-ingress cell matches/11 T0 reason traces, 1 exact Lane evidence verified, Phase6 0 QUALIFIED (55 WAIT_ENTRY_POLICY/11 WAIT_LANE_EVIDENCE/1 WAIT_EXECUTION_READINESS with WAIT_15M_STRUCTURE_RESET), Phase7 67 WAIT_FINAL_QUALIFICATION and Phase8 67 WAIT_TARGET_EXIT_PLAN.
- All six Opportunity sets align except expected Lane evidence sparse 55; identity mismatch counters empty (zero). Phase8 CANONICAL_PENDING, READY registry 0, READY mutation false. Independent classification: **no proof 11 false negatives**; 67 S8 remains separate from 72 legacy.
- Extended existing root-only read-only P0 forensic in `scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py`: aggregate only whitelisted `MISSING` versus `FAIL` Matrix rule field counters, frozen ASOF reason trace/ingress evidence, and exact 15M execution guard provenance. No raw symbol, threshold values, Generation IDs, secrets, prices, plans, orders or protected state write.
- New synthetic negative fixtures include T0 future/invalid provenance, Matrix invalid reason redaction, and 15M guard/identity mismatch. Source-only regression PASS `161 pytest +23 subtests`; 165 additional S8 credential/UDS/broker/rollback/hotpath security tests PASS; governance/docs sync PASS on the PR review HEAD.
- No Matrix rule change, Lane override, new service, READY/PAPER/Telegram/BE/LIVE or rerun of historical natural BS cycle. `P0.1_PASS / P0.2_FUNNEL_VERIFIED / P0.3_CAUSAL_REASON_PENDING_ROOT_FOLLOWUP / P0.4_HOLD`.
- Canonical operations documentation: `docs/operations/SPOT_V4_P0_S8_COHORT_PHASE4_PHASE8_CAUSAL_READBACK_20261013.md`.

## 2026-10-13 — P0 exact-cohort S8 Phase4–8 read-only forensic gate (SOURCE ONLY)

- P0.1 source audit on `main=63c7fbcaac9aab71374ed24b027a729e0c70922c`: Draft #1153 Stage/Pattern/Lane HEAD `26e1956c` (40 files, ahead 8/behind 0, no reviews); Draft #1168 UI HEAD `f3bd1c37` (5 files, diverged 71 behind, no reviews). Diff overlap only `CHANGELOG.md`; source scopes separate, but #1153 still requires new exact-SHA immutable release and causal admission proof.
- P0 as-of 67 S8 reported cohort (49 no Generation, 18 with, Phase5 12 ENTRYABLE, Phase6 zero QUALIFIED and 11 `NO_REVIEWABLE_MATCH`) is **not** legacy 72 cohort. Row-level frozen identity/root readback pending; no false-positive WAIT repair asserted.
- Added root-only read-only 6-file aggregate diagnostic `scripts/ops/spot_v4_p0_s8_funnel_forensic_readonly_20261013.py`, strict exact natural-cycle window, fixed owner/model and protected path checks, no raw symbol/ID/secret exports, no changes to scanner/strategy/gates/PAPER/BE/LIVE.
- Added 12 negative/test cases for missing Generation, duplicate/wrong Opportunity, Generation/market mismatch, owner/model drift, future/out-of-cycle source, symlink, no-root and no side effects. Exact main + new tests: **156 pytest PASS, 23 subtests PASS**.
- `P0.1_SOURCE_AUDIT_DONE / P0.2_ROOT_FROZEN_T0_NOT_RUN / P0.3_HOLD / P0.4_HOLD / NO_TRADE_AUTHORITY_CHANGE`.
- Operations runbook: `docs/operations/SPOT_V4_P0_S8_COHORT_PHASE4_PHASE8_CAUSAL_READBACK_20261013.md`.

## 2026-10-13 — S8 Strategy Forward terminal SKIP: root-only preregistration gate confirmed

- Subsequent bounded root **read-only**, same-cycle verified stage scalar output:
  `STRATEGY_FORWARD_VALIDATION_SIDECAR=SKIP_SOURCE_MISSING` (rc None),
  `P4_FAST_PULLBACK_HOLDOUT_SIDECAR=SKIP_UPSTREAM_NOT_PASS` (rc None),
  `CANONICAL_BS_PLAN_READY_SIDECAR=PASS` (rc 0).
- Exact protected `spot_v4_strategy_forward_validation_v1/preregister.json` **MISSING**; `spot_v4_canonical_bs_plan_ready_v1/ready_feed.json` **PRESENT_REGULAR** (authority/schema not yet validated by this metadata check). Existing Unified BS source gates Strategy Forward on preregister existence, and P4 on Strategy Forward PASS.
- Independent source contract: forward validation requires frozen `forward_validation_preregister` parameters and a `CANONICAL_ACTIVE` READY feed. Existing natural cycle Phase8 `CANONICAL_PENDING` and READY unverified. Do not create synthetic preregistration or assert active READY from file presence.
- Outcome remains `PASS_PHASE7_PHASE8_NATURAL / HOLD_STRATEGY_FORWARD_PREREGISTRATION / P4_SKIP_EXPECTED / CANONICAL_PENDING / ROLLBACK_PASS`; no executable, scheduler, service or protected state mutation and no root natural cycle replay.
- Full documented classification: `docs/operations/SPOT_V4_S8_PHASE78_RELEASE_OPERATOR_RUNBOOK_20261013.md`.

## 2026-10-13 — S8 Phase7/8 natural acceptance: 13/13 PASS, CANONICAL_PENDING, rollback verified

- Operator root S8 BS-only natural cycle `0e90dfb0889684d185f97d5e8097c054d04e7258` returned `cycle_exit=0`, 13/13 mandatory stages PASS (including Parent Thesis, Lane Timing, Final Target/Exit, Canonical Plan), **fresh CANONICAL_PENDING** research artifact, `canonical_ready_independently_verified=false`.
- Receipt independently retrieved through SentinelX: `/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_NATURAL_BS_20261013_R1.json`. Independent VPS read-only status confirms both scoped drop-ins absent, all 5 S8 candidates inactive/disabled, all 3 legacy timers enabled/active, and original BS/broker/PAPER pointers restored. `rollback_verified=true`; no PAPER, Telegram, BE or LIVE mutation.
- Terminal callback `P4_FAST_PULLBACK_HOLDOUT_SIDECAR=SKIP_UPSTREAM_NOT_PASS`: source gates it on `STRATEGY_FORWARD_VALIDATION_SIDECAR == PASS`. The exact Strategy Forward stage status is **not included** in natural public receipt. Historical root preflight classified its preregister parent as absent/untrusted; current-cycle state must be independently checked. Never fabricate preregistration or activate READY to satisfy terminal.
- **PASS Phase7/8 source recovery; HOLD downstream Strategy Forward/P4 terminal and Canonical READY.** Both root once-only operators consumed; do not rerun. UI Stage/Pattern/Lane and causal plan row-level admission remain separate verification tasks.
- Canonical operational handoff: `docs/operations/SPOT_V4_S8_PHASE78_RELEASE_OPERATOR_RUNBOOK_20261013.md`.

## 2026-10-13 — S8 Phase7/8 immutable stage VERIFIED (NO NATURAL CYCLE)

- Operator-produced exact-SHA staging receipt reports `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, 2,888 Git blobs, candidate service pointers unchanged, PAPER/BE/LIVE false.
- Independent SentinelX read-only verification confirms root-owned release `0e90dfb0889684d185f97d5e8097c054d04e7258`, SHA256 parity on unified BS runner / natural operator, all 5 candidate units disabled/inactive and all 3 legacy timers enabled/active.
- Current repo main is allowed to advance only for documentation; natural run is pinned to this **already-staged immutable SHA**. New one-shot BS-only natural cycle **NOT EXECUTED**, Canonical READY **UNVERIFIED**.
- Evidence and safe next operator boundaries: `docs/operations/SPOT_V4_S8_PHASE78_RELEASE_OPERATOR_RUNBOOK_20261013.md`.

## 2026-10-13 — S8 Phase7/8 exact-SHA immutable stage and BS-only natural operator (SOURCE ONLY)

- New inert release staging helper derives from the verified c4ede operator, binds an exact merged SHA, checks root-owned Git source blob parity and the 5 S8 candidate service/timer boundaries; stage is never a service cutover.
- New single-cycle S8 BS-only natural operator requires all 13 early and late stage receipts PASS, fresh `CANONICAL_PENDING` proof and no READY/BE/LIVE authority; archives old stage receipts to a distinct path, uses unique systemd drop-ins, and restores original BS/broker pointers in `finally`.
- Runbook: [Phase7/8 release operator](docs/operations/SPOT_V4_S8_PHASE78_RELEASE_OPERATOR_RUNBOOK_20261013.md). **No root stage or natural cycle executed** by this source change; no claim of Canonical READY or PAPER activation.

## 2026-10-13 — S8 protected-root provenance preflight executed (SOURCE ONLY)

- S8 candidate remains off: 5 disabled/inactive services, original 3 timers active, PAPER approval marker absent. Nonroot SentinelX is intentionally unable to inspect protected BS state and never widens permission.
- Added a SHA256-pinned **read-only, root-only** Phase 7–8 path/JSON/freshness probe with 15 fixed input paths and a new single-write sanitized audit receipt. The operator command is prepared at [S8 root preflight runbook](docs/operations/SPOT_V4_S8_PHASE78_PROTECTED_ROOT_OPERATOR_PREFLIGHT_20261013.md) and was executed successfully for read-only evidence.
- Probe negative tests 9 PASS; supplemental S7/S8/UDS/rollback tests 156 PASS (+6 subtests). The operator **has now executed** the root-only probe; SentinelX read back a 15-path sanitized receipt at 2026-10-13 00:42 UTC. Opportunity/Market/Generation/Qualification/Evidence exist as JSON; Generation/Qualification 63 contexts and ~486 minutes stale. Parent/Target latest absent; downstream directories unresolved. No inference of READY, fresh generation or preregistration. PR #1175 remains Draft, unmerged/undeployed.

## 2026-10-13 — S8 Phase 7–8 protected BS input binding (SOURCE ONLY / Draft PR #1175)

- The existing Unified BS runner now forwards explicit BS-owned protected-state input paths to the existing Parent Thesis, Lane Entry Timing, Lane Regime/Remaining Move, Final Target/Exit, Lane-native Target/Exit, and Canonical Plan sidecars **only with exact S8 trusted-code opt-in**. No change to legacy defaults, shared READY authority, core trading logic, service/scheduler, PAPER, Telegram, BE or LIVE.
- Candidate Canonical Plan uses a BS-private optional authority/consumer path and must remain `CANONICAL_PENDING` when no valid authority exists. Strategy Forward script exists in source; protected `preregister.json` presence is not confirmed and was not fabricated.
- Isolated VPS source clone: new contract **10 PASS**, targeted Phase 7/8/S8 safety **253 PASS** (+23 subtests), Phase 2–6/Canonical Plan **175 PASS**; total **428 pytest PASS / 0 FAIL**. No natural S8 run, release staging, merge or deployment. Protected-state root requires separate audited privileged inspection, with old receipt Phase 7–8 failures still unresolved.
- Source report: [S8 Phase 7–8 protected input repair](docs/operations/SPOT_V4_S8_PHASE7_PHASE8_PROTECTED_INPUT_SOURCE_REPAIR_20261013.md). PR #1175 is Draft, not a signal/READY acceptance or authorization for PAPER cutover.

## 2026-10-12 — durable sanitized VPS audit receipts readable by SentinelX (operator setup pending)

- Adds mandatory README and [Shared Audit Receipts runbook](docs/operations/SPOT_V4_SHARED_AUDIT_RECEIPTS_SENTINELX_V1_20261012.md): one-time operator root provisioning of `/mnt/spot/research/ops_audit_receipts` under a root-controlled non-group-writable parent; `root/` root-write and SentinelX-read, `agent/` group-write for SentinelX.
- Adds bounded, non-secret, exclusive-file receipt CLI `scripts/ops/spot_v4_audit_receipt_store_v1.py` and scoped negative tests. Later chats can read status/log receipts via SentinelX after operator replies simply "sudah"—no user-side copy of long terminal logs.
- Setup is **not executed by Git merge**. SentinelX read/write proof must follow real operator setup; sensitive/private logs are forbidden. No systemd, schedulers, root-home ACL, BS/PAPER/Telegram/BE/LIVE runtime mutation or new collector.

## 2026-10-12 — S8 next immutable 1dfe candidate release and BS-native UTC epoch marker (inert only)

- Already accepted operator receipts: 51f13 immutable 2825 Git source blobs PASS, disabled S8 BS/PAPER unit pointers to 51f13 2/2 PASS, 703 public ID/dedup identities unchanged, original three Spot timers active/enabled. Fresh Rotation candidate-local snapshot/evidence source fixed and merged at 1dfe2c31 but not installed into 51f13 runtime.
- Two independent root-operator helpers prepared: exact Git 1dfe immutable release staging based on verified 51f13 source (old 2825 blobs vs new 2830; full SHA1/owner/mode verification and trusted root venv, SHA256 Fresh Rotation fix, BS/PAPER help-only import); and BS-only nonroot runtime namespace/CUTOVER_AT marker bootstrap with real UTC creation time and owner spotv4bs 0700/0600. Marker is NOT PAPER epoch/cutover guard and does not start services.
- 14/14 scoped tests PASS. Entire disposable new source Git archive 2830/2830 blob parity PASS with simulated UID0 metadata; root operator staging and bootstrap not yet executed. Failure rolls back only newly created versioned release/BS directory. BS/PAPER units, old releases, live paper, Telegram, 703/703 dedup, and BE/LIVE unchanged. G1/G2, broker market smoke and S7 not repeated.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 51f13 inert unit pointers root PASS; Fresh Rotation candidate output isolation (SOURCE ONLY)

- Operator exact SHA-pinned root receipt `PASS_S8_NEW_RELEASE_UNIT_POINTERS_INERT`: two S8 BS/PAPER disabled units effectively select immutable 51f13 code and Python, original root-owned 3b433 release preserved, 703/703 public ID/delivery mapping preserved, three legacy Spot timers unchanged; no PAPER, Telegram or BE/LIVE activation. Independent nonroot readback confirms both units inactive/disabled and original PrivateNetwork/AF_UNIX sandbox unchanged.
- Source audit shows BS-native discovery requires an independent `bs/CUTOVER_AT` marker; absent BS namespace would block native discovery. The Fresh Rotation wrapper previously defaulted to an external /home market intelligence snapshot and wrote child evidence to legacy /home research, conflicting with S8 `ProtectHome=yes`.
- Candidate-only Fresh Rotation source now pins snapshot and rejection evidence to `/var/lib/bottrade-spot-s8/bs/research/...`, denies any S8 runtime root other than the approved BS root, and passes `--evidence-jsonl` explicitly to its child. Legacy defaults and child args unchanged; strategy/READY/market API logic unchanged.
- 5/5 narrowly scoped tests PASS using simulated candidate and legacy environments. **Not deployed** to old/new immutable release; real nonroot BS→Generation→READY, BS-native CUTOVER_AT bootstrap and notifier journal remain unverified. No G1/G2, S7 or prior broker smoke rerun; no PAPER cutover.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — Actual immutable S8 51f13 release PASS; inert disabled BS/PAPER unit release pointer staged in Git

- Operator SHA-pinned root staging PASS: 2825/2825 Git source blob parity, native Pure-BS fix SHA256 82774d2950..., relocated Python BS/PAPER help-only import PASS, original 3b433 release untouched. SentinelX independently confirms new release root owner 0 and correct hash, existing 3b433 and 51f13 BS/PAPER executable code parity, all five S8 candidate units inactive/disabled and legacy three Spot timers active/enabled.
- Source-only root operator helper prepares **two 30-s8-51f13-release-pointer.conf drop-ins** for only disabled BS/PAPER candidates, repoints effective ExecStart, WorkingDirectory and exact-SHA/python/PYTHONPATH/env to immutable 51f13, with candidate READY path preserved and Telegram disabled. Checks old original systemd units and 10/20-level overrides by exact SHA256, new release blob hashes, nonroot protected 703/703 public ID+dedup identity, network sandbox and 3/3 legacy timers before touching anything; applies daemon-reload and systemd verify, then asserts effective config and rollback of only new drop-ins on any failure.
- 11/11 focused tests PASS, source compiles. **No root repoint executed and no BS/PAPER start/READY/Telegram/epoch/cutover**, no other systemd mutation. Previous G1/G2 and broker smoke retained without rerun; BE/LIVE unchanged.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 51f13 Git TAR staging blocked by source group-write modes; new-stage-only normalization

- First root SHA-pinned new immutable release staging command returned `BLOCKED_source_mode_or_owner_invalid` (exit 4); BS/PAPER candidates remained inactive/disabled, no PAPER/BE/LIVE change and no published new release or leftover temp. Old 2818 immutable source files were independently verified with **0 owner/mode/hardlink violations**.
- Actual exact Git TAR archive encodes **2589 non-executable files as 0664** and **236 executable files as 0775**, while original strict `verify_tree()` appropriately requires root-owned 0644/0755 after staging. No relaxation to trusted-release policy.
- Scoped operator staging helper now refuses unknown files, symlinks, unexpected owners/hardlinks; normalizes permissions **only in the private newly extracted archive**, then rechecks **every** Git blob SHA1 and exact file mode/owner as before. No change to accepted old immutable release, systemd units, active PAPER or 703/703 identity map.
- 10/10 isolated tests PASS. One disposable full-archive integration QA run: **2825/2825 source Git blobs and modes PASS** after normalization (2589 at 0644; 236 at 0755); root stage not rerun. Prior G1/G2, P0.12B, S7 and market smoke not repeated.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 exact-Git-SHA immutable candidate release staging, no cutover

- A true read-only VPS comparison of trusted old immutable source against its Git commit verified **2818/2818 blobs**, 0 missing/mismatch; Git candidate SHA `51f13dc2...` changes only one existing runtime code file (Pure-BS immutable Python selection), alongside docs/operator helpers/tests. Candidate Git tree: 2825 regular blobs, no symlink/submodule entries.
- New root-only Git-first S8 operator helper stages exactly `/opt/bottrade-spot/releases/51f13dc2d670b1c47974a1bd7d33e6bdf897aa46` without touching the active/old `3b433d67...` release: Git exact archive blob verification, root-owned old venv copy, SHA256 native fix check, atomic versioned publish and both BS/PAPER help-only imports at exact new SHA. New release rollback deletes ONLY the newly staged version. No changes to candidate unit ExecStart, legacy Spot timers, PAPER ledger, 703 ID+dedup state, Telegram broker, activation, BE or LIVE.
- Root helper/source package targeted 7/7 isolated tests PASS, compiled; previously validated S8 native source 9/9 tests reused. Operator root staging has **NOT** executed; BS→READY and notifier delivery gates remain unproven, PAPER cutover NO. NEXT: one SHA-verified root inert staging transaction, then separately controlled candidate-unit version switch after verifiable installed candidate help/import evidence.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 703/703 identity and exact SHA env root PASS; native Pure-BS Python missing from state root (SOURCE FIX ONLY)

- Root operator ran previous SHA-pinned `PASS_S8_INERT_EXACT_RELEASE_ENV` command: exactly two disabled BS/PAPER unit drop-ins installed with immutable SHA 3b433 and trusted Python; no candidate started, three Spot legacy timers unchanged, no PAPER/BE/LIVE effect.
- Read-only VPS demonstrates candidate BS runtime `/var/lib/bottrade-spot-s8/bs/.venv/bin/python` is absent; immutable release venv Python exists; all three Pure-BS expected native code blobs match. The existing Pure-BS refresh wrapper unconditionally selected missing mutable-runtime interpreter even after S8 exact SHA opt-in, blocking natural BS→READY generation.
- Scoped source change chooses SHA-matched root-owned immutable interpreter **only under S8 opt-in**, denies wrong code root/Python/SHA or mutable state `.env`, and otherwise preserves entire existing legacy process environment and native execution. No new scheduler, strategy, READY, broker, credential, production state or exchange order changes.
- 9/9 scoped isolated tests PASS in immutable Python venv, including S8 fail-closed controls and unchanged legacy native path. **Git source only**: root-owned immutable 3b433 release remains unchanged; new Git SHA immutable release staging and natural candidate BS→READY evidence are pending. No S8 PAPER cutover, Telegram broker-notifier activation, or old 703 identity replay.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 PAPER identity stage actual operator PASS; fix candidate exact-SHA opt-in omission (source only)

- Root operator receipt: SHA-verified helper staged 703 public IDs and 703 message/dedup mappings into new nonroot PAPER namespace with byte-identical old hashes; explicit BS S8 READY feed drop-in installed; no activation, no terminal copy, no Telegram notifier, no PAPER cutover or BE/LIVE changes. Nonroot verification confirms spotv4paper 0700 state and three legacy timers active.
- Proven candidate startup blocker: installed S8 units opt in via `TRUSTED_CODE_ROOT` but omit mandatory `SPOT_V4_S8_EXACT_MERGED_SHA` (and explicit S8 runtime root/trusted child Python). Exact immutable BS and Signal Dev entrypoint `--help` fails RC1 in existing unit-style environment, but both pass safe `--help` with three exact release env variables. No service started or trading state modified.
- New inert operator code only installs two disabled candidate systemd env drop-ins after rechecking unit hashes, 703/703 staged identity hashes, and legacy timers; no token, daemon start, immutable release or state mutation. 7/7 scoped tests PASS. ROOT RUN PENDING. Candidate BS READY and notifier journal remain separate cutover gates; active epoch watermark remains absent.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 PAPER_NEW_EPOCH eligible: scoped identity projection and candidate-only READY feed staging (NOT DEPLOYED)

- Operator root read-only preflight: 0 active PAPER positions/signals, 703 public IDs, 703 Telegram message mappings, all delivery keys mapped, original public ID SHA256 fb2480ae... and message dedup SHA256 261e5683..., no files changed. Eligibility is time-scoped, not authorization.
- New inert operator helper stages **only** SHA-pinned public_signal_ids_v1.json, messages.json and a minimally reconstructed nonsecret Signal Dev topic route into dedicated spotv4paper-only S8 namespace, never copies full 0700 legacy root, terminal signal history, old activation watermark, event ledger, or credential file.
- One scoped candidate Signal Dev systemd drop-in explicitly selects BS S8 READY feed under /var/lib/bottrade-spot-s8/bs, not default root legacy READY; candidate is still disabled and Telegram mode remains disabled. Root operator transaction fail-closes on any active count/hash change and rolls back its own new namespace and drop-in only, without stopping legacy timers.
- Isolated source compile and 8/8 synthetic contract checks PASS; no root staging run or S8 PAPER cutover claimed. Notifier private token/journal and natural candidate READY generation remain distinct safety gates. No G1/G2, market smoke or old S7 regression repeated, no Binance LIVE or BE change.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 inert OS smoke: explicit broker socket readiness and sanitized diagnostics (NO DEPLOY)

- Second SHA-verified root retry of previous inert provisioning still returned blocked smoke exit 4, 3/3 legacy Spot timers active, candidate units all rolled back. Root journal category scan found 0 matching errors and was inconclusive; previous generic output did not identify the failing stage.
- Found a directly provable source race: `systemctl start` on Type=simple public brokers was followed immediately by client smoke, with no proof of socket readiness. Added bounded wait for actual live Unix socket + exact owner, peer group, directory 0710/socket 0660 DAC; refuse wrong identities/modes.
- The same sandbox smoke now reports only bounded error classes and a synthetic result frame, differentiating service/unit, missing socket, denied AF_INET, UDS/client rejection and transient failure without leaking credentials/HTTP payloads; no softening of OS or broker allowlist.
- 16/16 focused isolated tests PASS; true root kernel/Unix acceptance not yet rerun and S8 PAPER cutover NO. Source-only, unchanged Chat C L3/PAPER runtime, no G1/G2 reinstall, no new scheduler, broker or ledger mutation.
- Receipt: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 first inert root OS smoke failed because probe used excluded /api/v3/ping (SOURCE FIX ONLY)

- Operator first root attempt with PR #1138 code returned `BLOCKED_os_or_market_broker_smoke_not_pass`, exit4; the existing three Spot timers stayed active/enabled, candidate five units cleaned up, S8 cutover false, LIVE unchanged. No assertion that socket/kernel isolation passed.
- Root cause verified in source: `/api/v3/ping` is **not** in S8 public GET broker `PUBLIC_PATH_PARAMS`, so the original integration smoke always fail-closed prior to reaching UDS. Corrected only the probe to approved public `/api/v3/klines` BTCUSDT 1m limit1; no broker allowlist change or reduced sandbox.
- 11/11 scoped offline tests PASS, including negative endpoint regression, and a separate credentialless public data GET via installed immutable 3b433 venv succeeded. The root systemd kernel/Unix-socket smoke **still requires one operator retry** using the new exact reviewed Git SHA; never reuse old runner hash.
- Documentation: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md. No G1/G2 reinstall, backup/ChatC deploy repeated, BE/live order changes or new scheduler.

## 2026-10-12 — S8 inert nonroot OS candidate unit provisioning and real public GET socket probe (NOT DEPLOYED)

- Correct G1/G2 source/venv PASS re-verified on VPS for 3b433d6758c152d1a01166e0ae2fd08971e51303; no reinstallation. Created one scoped S8 operational provisioning source (existing public-market GET and durable Telegram UDS brokers reused), four dedicated nonroot principals and five **disabled/inert** systemd unit specifications. No additional signal owner/scheduler.
- Candidate BS and Signal Dev service definitions fail closed by requiring absent root cutover marker, PrivateNetwork=yes, AF_UNIX-only, IPAddressDeny=any, no capabilities or EnvironmentFile/LoadCredential; legacy Chat C BS/PAPER timers/services remain untouched. Two public broker instances enforce distinct client UIDs; notifier requires a private separately provisioned policy and remains inactive.
- Root operator program validates immutable broker hashes and three legacy timer states, installs with exclusive root-only writes, verifies units, briefly starts only public GET brokers to smoke AF_INET denial and `/api/v3/ping` over Unix socket from each client, stops them on exit, rolls back newly-created units on failure.
- 10/10 isolated fixture tests PASS; rendered units `systemd-analyze verify` PASS. Actual root test/run pending; NO S8 PAPER cutover or Binance LIVE access/order. Documentation updated at docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 3b433d67 exact trusted inert release operator packet (NOT EXECUTED)

- Following merged PR #1134 candidate-only Telegram token-separated durable broker and PR #1135 frozen S7 exact-lineage repair, tested exact merged Git 3b433d6758c152d1a01166e0ae2fd08971e51303: **465 PASS + 16 subtests**.
- Recomputed deterministic Git tree c8f35849ad9329c595a41a20e430a23be88ed10e, 2818 tracked regular files, archive SHA256 277085c146d97e71f5c9de8025c568d820053dd1d28ce2073f1cb13736afd170. Prepared distinct SHA-pinned G1 source-only and G2 locked-wheel venv root-operator scripts; `bash -n` and nonroot refusal PASS. Installed immutable release 044de is unchanged; no S8 cutover attempted.
- Root execution of 3b433 inert release G1/G2 is still **PENDING**. Not authorized to start candidate BS/PAPER until dedicated nonroot identities, egress-broker/kernel LIVE-order hard-block, protected Micro single owner, dedup journal migration and natural request→Generation→READY→PAPER pass. Prior P0.12B backup+isolated restore PASS unchanged.
- Operator packet: docs/operations/SPOT_V4_S8_3B433D67_TRUSTED_INERT_RELEASE_OPERATOR_PACKET_20261012.md.

## 2026-10-12 — S8 strict frozen S7 exact-source lineage restored (SOURCE-ONLY)

- Full 30-suite S8/S7 regression initially found 459 PASS / 1 FAIL due to stale S7 reviewed-source hash allowlist; the same failure existed on pre-PR#1134 main. Frozen historical fixture remained unchanged and all outcome replay assertions were intact.
- Reviewed/pinned exact SHA256 frozen/current pairs for `lane_entry_timing_v1.py` and `final_qualification_evidence_v1.py` (matching installed 044de root release), plus revised final_qualification_research_v1.py from prior trusted 044de. Added strict tamper controls, no wildcard/source waiver or fixture rewrite.
- Result: 465 tests and 16 subtests PASS across 30 S8/S7 suites using the unchanged trusted 044de interpreter in isolated QA. No strategy/WAIT/READY/PAPER/BE/LIVE/root service mutation. The earlier staged candidate 3dd source install packet is superseded; root source+venv install and S8 cutover remain NO-GO until exact merged source and OS broker authority gates.
- Details: docs/operations/SPOT_V4_S8_S7_EXACT_LINEAGE_RECONCILIATION_20261012.md.


## 2026-10-12 — Permanent PAPER epoch versus PROD LIVE deploy policy (DOCS ONLY)

- Added `docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md` (`SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`); updated README, AGENTS, canonical Change Control and Fast Deployment Runbook.
- PAPER_NEW_EPOCH permits archive-then-new-cohort only when **fresh** active position and signal counts are zero; preserves old historical files, anti-replay watermark, exact signal/Generation identifiers, Telegram public IDs/dedup and rollback.
- LIVE follows the `Shingiwoo/bottrade` reference of reviewed exact source/tag and scoped tests, but requires exchange/OMS open-order/position reconciliation and NEVER resets live state.
- Current 703 terminal, 0 active-paper observation is **historical reference only**; does not itself prove a safe shared root S8/SMC/L3 source cutover. Documentation only, no runtime/script/secret/trading mutation.

## 2026-10-12 — S8 candidate-only token-isolated Telegram UDS broker and durable delivery identity (NOT DEPLOYED)

- Added an inert dedicated nonroot Telegram Unix notification broker prototype: exact send/edit method and chat/thread allowlist; dedicated owner-only token file; SO_PEERCRED client authorization; no inherited HTTP proxy/netrc; append-only fsynced PREPARED/CONFIRMED idempotency journal. Ambiguous sends are held for manual receipt reconciliation rather than resent.
- Under exact S8 opt-in only, Canonical Signal Dev derives stable per-signal send and lifecycle/presentation edit SHA256 delivery identities; the candidate Telegram Unix client rejects missing keys. Legacy HTTPS Telegram behavior remains unchanged when S8 is disabled.
- 12/12 new offline broker fixtures PASS, 198/198 tests plus 6 subtests in 11 selected S8 suites PASS; no real Telegram/Binance HTTP, state/prod/BS/BE/LIVE/timer change. Source still needs new immutable release, true OS-separated broker identities, private journal reconciliation and sustained S8 request→Generation→READY→PAPER acceptance before cutover.
- Prior P0.12B real checkpoint/isolated restore 2,755 files / 1.88 GB PASS is retained, not rerun. Details: docs/operations/SPOT_V4_S8_TELEGRAM_DURABLE_UNIX_BROKER_SOURCE_ONLY_20261012.md.


## 2026-10-12 — Fast deployment runbook (DOCS ONLY)

- Added `docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md`, linked README, AGENTS and Change Control. Maps frozen BS stages, root-run 5m BS and 1m PAPER owner, R0/R1/R2 actual affected writer gates and seven-step 20m release transaction.
- P0.12C 10 current root cron jobs remain unresolved, R2 S8 NO-GO; no new scan, production mutation or LIVE permission.

## 2026-10-12 — S8 P0.12B real scoped PAPER backup + isolated restore PASS (S8 NOT CUT OVER)

- Root operator ran SHA-verified P0.12B transaction from the fixed PR #1130 Git SHA 3a13951063f18d2e63dd6c13df3d8dd08aec0ae8. Actual checkpoint included 2,755 files (1,880,296,133 bytes) at /root/.spot-s8-p012b/20261011T182931Z; SHA-verified isolated restore PASS, exit0, independent failsafe armed, original 3 PAPER timers returned active/enabled. No source-deploy/S8 cutover/Binance LIVE order.
- Follow-up SentinelX read-only checks confirmed all three PAPER timers active/enabled and Unified BS + Signal Dev services running new cycles. Immutable S8 candidate release still inert.
- Only scoped same-filesystem recovery proven; disk-loss resilience, transitive cron writer coverage, restored Telegram/dedup logical reconciliation, and natural S8 request→Generation→READY→PAPER acceptance remain separate gates. No generic storage re-audit, no extra operator root action requested in this documentation-only closeout.
- Operator receipt: docs/operations/SPOT_V4_S8_P012B_REAL_BACKUP_RESTORE_PASS_RECEIPT_20261012.md. Existing P0.12B runbook retains historical first failed drain and fix.

## 2026-10-11 — S8 P0.12B root attempt blocked by naturally long Unified BS cycle (source-only repair)

- Real operator root transaction returned BLOCKED_RuntimeError_PRODUCERS_DID_NOT_DRAIN, exit4, checkpoint_bytes=0; no snapshot/restore created. Independent failsafe armed and all 3 PAPER timers restored active. Post-attempt read-only VPS showed legitimate Unified BS oneshot already 5m into a systemd-allowed 10m cycle.
- Increased bounded natural drain 120s → 600s, script SIGALRM 450s → 900s, and independent systemd failsafe 9m → 18m. Added 30s safe status lines. No forced termination, no runtime strategy/code release, no Telegram/ledger rewrite, no Binance LIVE order.
- 12 offline fixture tests, canonical governance, and documentation sync required before merge. Root rerun remains operator-only; previous root attempt is not a backup and S8 remains NO-GO.
- See docs/operations/SPOT_V4_S8_P012B_SCOPED_CHECKPOINT_AND_ISOLATED_RESTORE_20261011.md.

## 2026-10-11 — S8 P0.12B scoped PAPER checkpoint operator transaction (SOURCE ONLY)

- Introduced root-private exact-Git-SHA operator procedure for a real scoped continuity checkpoint, SHA256 per-file manifest and a full isolated restore copy of the selected legacy READY / Signal Dev PAPER / Telegram / protected Micro state. Separate systemd failsafe plus finally-based timer resume; original critical three active+enabled timers restored on any failure. No runtime trading release deployed; no Binance LIVE order.
- Operator root execution is PENDING. Initial stdlib fixture tests 10/10 PASS; source-only test is not a real protected backup. The backup is on the existing filesystem, with independent disk and complete cron/transitive-writer ownership still unproven, so S8 PAPER cutover remains NO-GO.
- Deliberately excludes 206 historical Sonar temporary files from the backup copy without modifying them. A2 research and Web/FPI are not stopped. Scope is a continuity checkpoint, not a complete all-project clone or final S8 ownership clearance.
- Details: docs/operations/SPOT_V4_S8_P012B_SCOPED_CHECKPOINT_AND_ISOLATED_RESTORE_20261011.md.


## 2026-10-11 — Cross-chat independence and smallest production release gates (DOCS ONLY)

- `SELF_SERVICE_RELEASE_OWNER_CHAT_INDEPENDENCE_20261011`: Chat B/Chat C are workstreams, not required mutual approvals; a single authorized chat may independently verify Git/VPS preflight and complete the minimum safe deployment if the *actual* canonical release gates PASS.
- Separate truly isolated observation-only deploys from active S8/BS/Signal Dev data-writer migrations; prohibit blanket freeze of A2/Web absent a proven dependency.
- P0.12A did not complete the coherent S8 backup/independent restore, so S8 PAPER remains NO-GO until transactional P0.12B accepted. Root actions remain operator-executed, no credential access; no software or runtime changes in this commit.

## 2026-10-11 — Owner-approved evidence-depth and private-secret hard boundary (DOCS ONLY)

- Added `docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md` and repo `AGENTS.md`; linked from README and Change Control.
- Require active bounded read-only investigation of missing non-sensitive history/replay/market evidence within already approved objectives, including multi-coin T0 and negative controls, without repetitive audit or speculative gates.
- Absolutely forbid reading API keys, .env/EnvironmentFile values, passwords, tokens, private SSH keys or Telegram private routing. For necessary root operations draft exact safe command for operator. Freeze/backup/quarantine/cutover still require existing real approval.
- No code/runtime/trading mutation, no added scheduler/strategy or paid GitHub Actions. Preserve previous notes.

## 2026-10-11 — S8 P0.12A PAPER writer-drain rehearsal and scope expansion (S8 NOT CUT OVER)

- Operator-authorized real pause and resume of legacy Unified BS, Canonical Signal Dev PAPER, and Storage Housekeeping timers at 2026-10-11 13:40 UTC. All three timers started active+enabled, underlying services naturally drained without forced termination, and all three timer schedules were restored active within 36 seconds. Post-resume Unified BS and Signal Dev PAPER activity observed. No Binance LIVE order, S8 code deployment, ledger rewrite, credential change or file deletion.
- Read-only inspection of running legacy Unified BS and Signal Dev code found 34 candidate research-root names, of which 33 corresponding directories existed. Previous 12-root inventory is not an exhaustive restoration allowlist; 34 source names are not yet proven active writers. Other active Spot timers and root cron remain ownership gaps.
- Added source-only fail-closed synthetic transaction model and root-private read-only writer closure census. Isolated targeted fixtures 25/25 PASS, plus nonroot scan expected exit 40. Root scan requires separate operator command and remains unexecuted; real coherent backup and isolated restore remain PENDING. No change to trading strategy, canonical READY, Binance LIVE, BE or existing timer configuration.
- Evidence: docs/operations/SPOT_V4_S8_P012A_PAPER_TIMER_DRAIN_AND_RESUME_REHEARSAL_20261011.md and docs/operations/SPOT_V4_S8_P012A_ACTIVE_WRITER_CLOSURE_AND_OPERATOR_ROOT_STEP_20261011.md; PR #1122. Git change is source-only, not production S8 cutover.

## 2026-10-11 — S8 P0.11 Signal Dev recovery metadata census (NOT DEPLOYED)

- After operator P0.10 protected pair root hash/JSON PASS observation (still no coherent backup), added a nonroot-only read-only Git-source-anchored recovery-domain census for Signal Dev `signals`, `triggers`, journal events, Telegram message/public-ID mapping/route, status/lock and separate legacy/PAPER Telegram inputs.
- Live metadata: Signal files 702 (~20.06MB); trigger files 128 (~0.21MB); event journals 6 (~418.18MB); Telegram entries 4 (~0.75MB); trigger evaluation entries 4 (~0.28MB), no unsafe entries in these scanned subtrees. No payload content read, no production backup, writer freeze, quarantine, timer restart or S8 cutover. See `docs/operations/SPOT_V4_S8_P011_SIGNAL_DEV_RECOVERY_DOMAIN_CENSUS_20261011.md`.
- Strict no-GO even when all declared state exists: complete writer graph, content hashes across a frozen epoch and independent restore are still missing. No paid GitHub Actions.
## 2026-10-11 — S8 P0.10 protected Micro paired state integrity (SOURCE ONLY)

- Added root-only NO-GO read-only pinned `scripts/ops/spot_v4_s8_p010_protected_micro_paired_state_integrity_root_readonly_v1.py` validating protected UID980 Micro `latest.json` and `state.json` against expected model/schema using bounded O_NOFOLLOW descriptors, SHA256, duplicate-key-safe JSON and two-pass stability. Not a production backup or same-generation proof.
- Synthetic-only tests cover symlink/hardlink, unauthorized paths, JSON errors, missing counterpart, inode drift, permissions, and no exposed JSON payload. Future operator root-private SHA-pinned invocation required; no direct root run by assistant, service restart, writer-freeze, state mutation, orphan quarantine, S8/PAPER/BE/LIVE cutover, or paid hosted CI.
- Runbook `docs/operations/SPOT_V4_S8_P010_PROTECTED_MICRO_PAIR_INTEGRITY_AND_BACKUP_GATES_20261011.md` maps pending protected pair plus Signal Dev state/Telegram dedup and legacy/generation recovery prerequisites.
## 2026-10-11 — S8 P0.9b UID980 protected Micro permissions operator receipt (DOC ONLY)

- Operator provided `UID980_READ=PASS` and `UID980_WRITE_PERMISSION=PASS` from nonmutating `sudo -u spotv4micro test -r` / `test -w` on protected Micro `latest.json`. This corroborates P0.9 UID980 ownership and named/default ACL metadata; it does not read/write file payloads or establish protected JSON SHA, snapshot consistency or a real restore.
- Recorded scope and NO-GO boundaries in `docs/operations/SPOT_V4_S8_P09_PROTECTED_MICRO_UID980_ACL_METADATA_ATTESTATION_20261011.md`. No ACL/UID change, root-run script, service restart, active state/ledger/dedup mutation, orphan quarantine, READY/PAPER/BE/LIVE or S8 cutover.
## 2026-10-11 — S8 P0.9 protected UID980 Micro Sonar metadata/ACL attestation (DOCUMENTATION ONLY)

- Reconciled user root `stat`: protected Micro root UID0:GID0 mode0770 and `latest.json` UID980:GID974 mode0660 (380,927 bytes, same device). Fresh read-only UID994 `getfacl` confirmed named/default `spotv4micro:rwx` and denied UID994 traverse, consistent with Git S8 path-contract owner/type/other-permission predicates.
- No protected content/crypto hash or restore validated, no root execution by assistant, no ACL/chown/chmod change, no state file read/write, no scheduler changes or S8 PAPER cutover. See `docs/operations/SPOT_V4_S8_P09_PROTECTED_MICRO_UID980_ACL_METADATA_ATTESTATION_20261011.md` and P0.8 addendum. Backup/restore and writer freeze remain NO-GO.
## 2026-10-11 — S8 P0.8 canonical state/Telegram dedup path reconciliation (SOURCE ONLY)

- Added nonroot, metadata-only source-anchored path observer and fixture tests to reconcile canonical Signal Dev Telegram messages, stable public ID mappings, route, legacy migration inputs, separate multi-strategy PAPER messages and Generation Request default root.
- Nonroot VPS evidence confirms live Signal Dev Telegram state files and legacy fallback are present; the old dedicated `spot_v4_telegram_signal_lifecycle_v2` inventory root is missing but is not the current Signal Dev code path. The generation bridge default root is still missing; protected Micro `latest.json` cannot be read by UID994 as expected by the security boundary.
- Docs: `docs/operations/SPOT_V4_S8_P08_CANONICAL_STATE_AUTHORITY_DEDUP_PROTECTED_20261011.md`. No production file-content read, state snapshot, root privilege escalation, timer change, backup, quarantine, strategy/READY/PAPER/BE/LIVE mutation or S8 cutover.
## 2026-10-11 — S8 P0.7 snapshot coverage/capacity and synthetic restore (NO DEPLOY)

- Added nonroot metadata-only `scripts/ops/spot_v4_s8_p07_snapshot_capacity_restore_fixture_v1.py` scanning 12 declared S8 research domains plus protected micro-sonar, segregating preserved orphan `.tmp` sizes from active state/ledger/dedup backup requirements, and estimating available disk versus 2x copy+recovery budget.
- VPS read-only receipt: ~1.49GB active files, ~10.73GB temp, 12.22GB total observed; 197.86GB free, so capacity estimates fit. However, two legacy domains are missing and the protected state is unreadable to UID994. This is **NOT a complete root inventory** or coherent production backup.
- Isolated marked `/tmp/spot_s8_p07_fixture_*` checksum backup/restore + corruption/missing-sector tests add failure evidence without touching production. See `docs/operations/SPOT_V4_S8_P07_SNAPSHOT_CAPACITY_RESTORE_COVERAGE_20261011.md`. No production freeze, backup, quarantine, service restart, strategy/READY/PAPER/BE/LIVE/S8 change, or paid CI.
## 2026-10-11 — S8 P0.6 writer/cron/cgroup root read-only audit (NOT DEPLOYED)

- Mapped active legacy Unified BS -> Strategy Matrix -> Unified Attention Sonar subprocess; Signal Dev PAPER remains transitive writer candidate. Storage-housekeeping helper may mutate discovery retention and invokes research retention with `--execute`; no runtime control changed.
- Root/user cron spool is unreadable by UID994; added `scripts/ops/spot_v4_s8_p06_root_writer_cron_cgroup_readonly_v1.py` for SHA-pinned root-only, read-only systemd unit/cgroup, root and per-user cron hash/reference census. Cgroup parser v2 tested with descendant and unrelated paths. No cron command disclosure, no PID argv/env, no active state deletion/rename, and every diagnostic exits NO-GO.
- Added synthetic fail-closed tests plus `docs/operations/SPOT_V4_S8_P06_WRITER_CRON_CGROUP_FREEZE_RUNBOOK_20261011.md` with future freeze/drain/snapshot/restore/quarantine prerequisites. No service stop/restart, no root execution by assistant, no paid GitHub Actions, no READY/PAPER/BE/LIVE or S8 cutover.
## 2026-10-11 — S8 P0.5 writer-freeze readiness and synthetic timer restore (NO DEPLOY)

- Added read-only, nonroot `scripts/ops/spot_v4_s8_p05_writer_freeze_readonly_manifest_rehearsal_v1.py`: pinned SHA256 for six systemd fragments, dynamic state manifest for nine active Spot timers, two-pass drift detection, unknown timer/drop-in checks, and memory-only exact-prior-state timer freeze/restore rehearsal.
- Live read-only VPS preview: 9/9 expected active timers present, six known fragment hashes matched, two metadata scans stable, Unified BS service observed `activating`; `WRITERS_FROZEN=false`, `REAL_RESTORE_TESTED=false`, `PRODUCTION_QUARANTINE=false`, `S8_CUTOVER=NO_GO`.
- Operator handoff and receipt: `docs/operations/SPOT_V4_S8_P05_WRITER_FREEZE_READINESS_MANIFEST_20261011.md`. No actual systemctl stop/start, orphan deletion, state/ledger/dedup writes, root execution, production backup, BE/READY/PAPER/LIVE mutation, or hosted paid GitHub CI.
## 2026-10-11 — S8 P0.4 Sonar 15-second sidecar timeout evidence (SOURCE ONLY)

- Instrumented existing Unified BS to distinguish actual Sonar child `TimeoutExpired` from other FAIL_OPEN causes using `timed_out`, `timeout_seconds=15` and `elapsed_ms` fields, without changing the deadline, child network/credential boundary, strategy, READY, PAPER or BE authority.
- New isolated tests exercise success/nonzero/timeout/generic exception/missing input/monotonic clamp and demonstrate that a synthetic hard child kill can strand a `.tmp`. That mechanism is plausible for legacy Sonar orphan accumulation, **not** confirmed production causality.
- Legacy `.tmp` files untouched, no service restart, no root/script deployment, no S8 cutover, no paid hosted CI. Docs: `docs/operations/SPOT_V4_S8_P04_SONAR_15S_TIMEOUT_OBSERVABILITY_20261011.md`.
## 2026-10-11 — S8 P0.3b root process FD gap diagnostics (SOURCE ONLY)

- Root P0.3 operator-reported preflight: 201 Sonar temp files / 10.624 GB, 148 aged candidates; zero observed Sonar FD but exactly one unreadable/raced /proc FD entry per scan, nine active timers; freeze/rollback/quarantine/S8 cutover remain NO-GO.
- Extended scripts/ops/spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py with categorized FD directory / FD entry / CWD errors, without losing incomplete-coverage evidence or modifying root service or state.
- Added negative fixture tests for permission, vanished process, FD list/stat races and invariant that zero visible FD never authorizes production quarantine. See docs/operations/SPOT_V4_S8_P03B_PROC_FD_GAP_CLASSIFICATION_NO_GO_20261011.md.
- No paid CI, root run from untrusted staging, data deletion, active ledger/dedup mutation, service restart, READY/PAPER/BE/LIVE order or S8 opt-in.
## 2026-10-11 — S8 P0.3 root-only writer FD/scheduler metadata preflight (NO DEPLOY)

- Added scripts/ops/spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py for two-pass metadata fingerprints of legacy Sonar temp files, /proc FD inode survey and systemd/cron scheduler provenance. Root-only and always fail-closed; no file data, service or state mutation.
- Added tests/test_spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py with synthetic /proc fixtures and fail-closed tests. Existing P0.2 production orphan evidence is NOT a writer freeze.
- See docs/operations/SPOT_V4_S8_P03_ROOT_WRITER_FD_SCHEDULER_READONLY_PREFLIGHT_20261011.md. Operator-only SHA256-pinned root-private preflight pending. No production quarantine, deletion, timer change, READY/PAPER/BE/LIVE modification, S8 opt-in or paid GitHub Actions.
## 2026-10-11 — S8 P0.2 Sonar orphan read-only evidence and synthetic recovery (NO DEPLOY)

- Added `scripts/ops/spot_v4_s8_p02_sonar_orphan_observer_recovery_fixture_v1.py`: precise legacy PID temp-name/owner/age/links classifier, two-pass metadata fingerprint, explicit writer-freeze and S8 NO-GO. Production mode **never moves/deletes** state and cannot be run as root.
- At 08:48 UTC observed 201 temp files/10.62 GB, including 148 stale candidates (>24h, ~7.03 GB) but two legacy timers active; file descriptor and writer freeze **NOT ATTESTED**. Observation receipt SHA256 `6f89a5b6dd780e9581ebda2bcca48e62bc8f6a69f4453e180673b69875ba442e` is metadata-only.
- Fixture-only bounded reversible quarantine + SHA256 recovery receipt tests; prohibited on production root. No historical temp, active state, ledger, dedup, service, BE/LIVE/READY/PAPER, or S8 cutover mutation.
- See `docs/operations/SPOT_V4_S8_P02_UNIFIED_SONAR_ORPHAN_QUARANTINE_EVIDENCE_20261011.md`. Operator quarantine pending independently verified writer freeze and root-controlled procedure. No paid GitHub Actions.

## 2026-10-11 — S8 P0.1 Unified Attention Sonar atomic JSON temp exception cleanup (SOURCE ONLY)

- Repaired existing `scripts/spot_v4_unified_attention_sonar_v1.py::atomic_json()` to create exclusive unique same-directory temporary files and remove **only the current attempt's file** after Python write/replace failures. Preserves JSON format, `os.replace()` atomic replace, and old target bytes on failure.
- Added isolated negative/positive tests for serialization, partial write, replacement failure, KeyboardInterrupt, cleanup failure, successful replace, concurrent same-process writers and new-file failure. Historic `.tmp` files untouched.
- CRASH/SIGKILL/POWER_LOSS can still strand temps; P0.2 orphan quarantine/receipts and production snapshot/rollback are **separate**; no cleanup of the ~197 old files, no active state/ledger/dedup mutation.
- Documentation: `docs/operations/SPOT_V4_S8_P01_UNIFIED_SONAR_ATOMIC_JSON_EXCEPTION_CLEANUP_20261011.md`. Git source only; installed immutable release `044de338...` and legacy runtime unchanged; S8 PAPER cutover remains NO-GO. No paid GitHub Actions.

## 2026-10-11 — Approved unified 8S/14P/3L lifecycle roadmap (documentation only)

- Added docs/plans/SPOT_V4_EIGHT_STAGE_FOURTEEN_PATTERN_THREE_LANE_LIFECYCLE_ROADMAP_20261011.md and linked existing active research roadmap and canonical Primary System Objective, retaining historical notes.
- Planned early WATCH after pump→pullback→base→reclaim→second leg, 8 SOP V2.1 movement stages, exactly 14 named pattern labels, and FAST/MEDIUM/SWING hypotheses.
- Existing SMC/Opportunity/Generation/Lane/Parent Thesis/Strategy/READY/PAPER/BE owners unchanged. S8 safety and independent evidence required; no executable/runtime change and no paid GitHub Actions.

## 2026-10-11 — Chat C PR #1069 latest-main source integration (NO MERGE / NO DEPLOY)

- Non-destructive working-tree Git merge of Chat C source branch into latest main 00b25220463ae09b26fc71f11011afc0de9f3563 resolved without conflict; 327/327 targeted pytest regressions PASS on combined source, with immutable FAST episode binding, PURE_BS parent continuity, Phase6/7/8 and no-lookahead controls.
- Source candidate changes canonical Opportunity internal identity continuity only for a continuously active identical PURE_BS native episode; isolated FAST episode rearm still requires fresh Phase4 generation and cannot reuse old READY. FAST/MEDIUM/SWING thresholds, 15M risk, anti-chase and LIVE hard block untouched.
- Existing Phase6 scheduler hook test assertion aligned with latest main S8 trusted source selection. No change to scheduler, runtime executable, service, root ACL, PAPER, Telegram or BE.
- GitHub hosted `canonical-governance` and `documentation-sync` checks do not start due to account GitHub Actions billing/spending limit; local checks will be run. Do NOT label CI green or force-merge across unpassed required checks. PR branch is an integration candidate only, pending governance and Chat B cutover.

## 2026-10-11 — P4/P8 Web Git Merge Closure, five PRs merged, no redeploy

- PR chain #1057 / #1058 / #1060 / #1063 / #1065 all MERGED to main; last Web merge SHA ad9576080a1eaf2d2590208fcb490cc8a71b8405.
- Verified 53/53 exact SHA256 Web source parity with active immutable production source cee42cc16e7e41e54b0a9df23cf5c53f38c09354. S8 G3 four scripts and strict S7 test preserved from concurrent latest main. No Web restart or redeploy.
- Governance/documentation-sync local 5/5 PASS; GitHub runner failed before executing any steps (steps=[] and blank runner), not misrepresented as CI green. Frozen S7 unwaived. Full Git closure and rollback provenance docs/operations/P4_P8_WEB_GIT_MERGE_CLOSURE_20261011.md.

## 2026-10-11 — S8 G1 installed root source PASS; G2 hash-pinned Python QA PASS, NO DEPLOY

- Independently verified operator-installed merged feature SHA be283fa96341a3cee5fc2bfcd6877699e547f0b3 source: 2591/2591 SHA256 checks, 0 UID994 writes/extra ACL/symlink, 168/168 source regressions. Services still use legacy runtime.
- Established 18 SHA256-pinned PyPI wheel lock, installed fresh nonroot QA Python3.14.4 (pip check and seven import origins PASS, 168/168 S8 tests PASS); prepared but did NOT run root-only hashed-wheel installer and guarded rollback. See S8 plan Section 44.
- Frozen S7 still 40 PASS / 1 preexisting manifest hash mismatch, root effective PAPER/LIVE environment not attested, UID980 ACL and CHIP acceptance pending. No production runtime mutation.

## 2026-10-11 — P6/S8 postmerge exact Git source release preparation (NO DEPLOY)

- Verified PR #988 merged source SHA `be283fa96341a3cee5fc2bfcd6877699e547f0b3` and docs child `bc7bef47f64a710dc2cb8c73bcea1e856446fc14`. Source tar exact Git blob parity **2,591/2,591**, 0 symlink, 7/7 QA module origin matches. SentinelX sudo denied; root-owned immutable release **not installed**. Prepared idempotent independently root-fetching operator packet with SHA256 verification and source-only quarantine rollback, §43.
- Trusted Python blocked: /usr/bin/python3.14 missing pandas/NumPy and legacy venv is outside S8 source trust. Frozen S7 tests **40 PASS/1 manifest-hash parity FAIL**; all outcome controls PASS, mismatched source/fixture blobs unchanged from premerge main. Do not alter frozen historical evidence; reconcile before cutover.
- No production service, ACL, runtime, READY/PAPER/Telegram/BE/LIVE change; no opt-in or rollback required now. MBL/STRK P7 deferred; CHIP acceptance awaits actual gates.

## 2026-10-11 — PR #988 final merge review + CHIP T0 journal evidence (NO MERGE/DEPLOY)

- Reviewed frozen 15-file S8 source candidate `0bd7e0da34cc6ca04230fc01a54933cebb236ce7` against final roadmap and main `6ddcbed40edcdc3bb77249f5d097839a904dd3f9`. Prior exact-Git 168/168 and main-combined 176/176 QA passed. GitHub compare 228 ahead/7 behind; mergeable clean, but 0 reviews/checks; branch protection/rulesets detail inaccessible (403). Explicit owner merge approval required.
- Verified CHIP 11 Oct 00:33 WIB DIRECT_ENTRY in legacy Sonar journal, FSI episode open as of T0, and zero CHIP Generation/Canonical Plan events in 00:31–00:35 WIB window. Exact decision↔episode identity, event_at/candle close, Request, T0 qualification, Generation/READY/PAPER remain UNKNOWN; no exact-input replay or future-high inference. MBL/STRK deferred P7.
- Documented no-go source trust/immutable release, UID980 state ACL, effective PAPER/LIVE controls and rollback in S8 plan §42. No code or production changes and no automatic merge.

## 2026-10-11 — PR #988 unify three existing research child code-root paths for S8 (NO DEPLOY)

- A tightly scoped AST regression reproduced three existing Unified BS ancillary subprocess sources selecting UID994-writable legacy app code under trusted-release opt-in: parent thesis lifecycle, lane regime/remaining move and P4 FAST pullback holdout. All three are existing helpers; no new producer/scheduler.
- Route only these three executable paths via the existing `_s8_unified_code_app(app_root)` function. No-opt-in paths, research state roots, upstream gates, existing FAST/PAPER/READY authorities, MEDIUM/SWING trade rules, wait/anti-chase/target logic unchanged. Missing release source skips rather than falling back to mutable executable.
- Existing S8 hotpath test module gains 3 negative/positive regression fixtures; **168/168 focused source tests PASS**. PR remains Draft, no root release/ACL/service, READY/PAPER/Telegram/BE/LIVE mutation; detailed handoff at S8 plan §41.

## 2026-10-11 — PR #988 exact S8 Phase-3 invalidation child path causal repair (NO DEPLOY)

- Fixed existing Unified BS Phase-3 `_run_unified_invalidation_sidecar`: replace the hardcoded legacy `app_root/app/scripts` child executable with existing `_s8_unified_code_app(app_root)/scripts`. Exact-release candidate uses trusted source while retaining mutable research state; missing release fails closed. No-opt-in path unchanged.
- Isolated actual-function regression proved the pre-fix candidate **executed the mutable legacy fixture** before repair, then validated release-only path, no fallback, unchanged legacy and upstream gating after repair; the Phase-3 status gates Phase-4 Generation in existing canonical orchestration.
- Focused S8/Micro/FAST/Sonar→Generation/READY admission tests **165/165 PASS** in QA. PR remains Draft, no root service/ACL, PAPER/READY/Telegram/BE/LIVE change. See §40 of existing S8 remediation plan.

## 2026-10-10 — PR #988 roadmap/current main compatibility checkpoint (NO DEPLOY)

- Verified PR's 15-file frozen bridge scope against the canonical 2026-10-09 Unified BS architecture; no new components or READY/PAPER owners. Current main `6ddcbed40edcdc3bb77249f5d097839a904dd3f9` has 7 newer commits, with no changed-path overlap. QA-only no-commit merge of current main + draft PR `e6a17425abd43ec52eae91796caaba13300e3166` had no conflict.
- Combined S8/Micro/FAST/Sonar→Generation→READY/admission plus latest Macro/UI regressions: **172/172 PASS**. No source fix warranted; PR not reviewed/merged, no protected root-owned release, UID980 Micro state handoff or effective PAPER/LIVE controls. Source and production unchanged. See S8 plan §39; human review and exact release authorization remain next gate.

## 2026-10-10 — PR #988 exact Git SHA immutable-release QA prep (NO DEPLOY)

- Built a nonroot QA-only `git archive` from Draft HEAD `4c847e6008c7f4a51b266aaff76ebc8843ee7a30`; verified **2,584/2,584 exact Git blob hashes**, zero missing/extra, zero symlinks. Archive SHA-256 `078056dc0359491ea30b2b728327b31017d84e7eb6e2d16396c79c749d7103db` (35,010,560 bytes). QA extraction is UID994-writable, **NOT** a trusted root release.
- Existing root-owned Python environment with `env -i` imported eight actual Micro/FAST/Sonar→Phase4→READY/Admission entrypoints only from the extracted Git tree, no network/service/production writes; pandas 2.3.3, numpy 2.5.2, requests 2.34.2. No source code changes.
- Root-owned immutable release, approved merged SHA, effective PAPER/LIVE env and state ACL handoff UID980 still NO-GO. Existing S8 plan §38 documents evidence and operator-authorized next step; PR Draft and 15-file review scope unchanged.

## 2026-10-10 — PR #988 operator-created Micro user verified, UID980/GID974 (read-only, NO deploy)

- Confirmed `spotv4micro` UID980/GID974, nonlogin, with SentinelX nonroot. Legacy state dir and JSON still expose UID994 write; UID980 dedicated write not yet granted and immutable release absent.
- Added read-only user-operated UID/import/ACL checks and operator-governed exact release and nonrecursive ACL handoff to §37 of the existing S8 plan. No source code, production service, root ACL, timer, Python runtime, READY/PAPER/Telegram/BE/LIVE change; Draft PR retained.

## 2026-10-10 — PR #988 existing Micro state permission handoff / QA proof (NO DEPLOY)

- Read-only VPS investigation identifies exact outstanding state-owner constraint: existing Micro directory UID994 writable with explicit sentinelx ACL; existing root-owned state/latest JSON also grant UID994 write; `spotv4micro` group/user and immutable release absent. Creating the account alone is not authorization to cut over.
- Sanitized existing runtime Python imports PASS (pandas 2.3.3/numpy 2.5.2/requests 2.34.2); 4 cycles of the **existing** Micro script's file writer into QA-only state + existing FAST ingress pure model produced `EARLY_ARMED` → **1 FAST episode** with fake market inputs. No real dedicated principal run or sustained Binance continuity claim.
- Added concrete two-stage operator handoff to S8 plan §36: optional dedicated nonlogin account creation command, followed only on separate approval by root-owned release and nonrecursive removal of UID994 writable state ACLs. PR remains Draft, no runtime source, user, ACL, timer, READY/PAPER/Telegram/BE or LIVE modification.

## 2026-10-10 — PR #988 Micro→FAST S8 candidate minimal source repair (NO DEPLOY)

- In the **existing** Signal Dev Micro sidecar, replaced the S8 candidate's unconditional external-UID994 source skip with a guarded release-local in-tree Micro observer subprocess under **dedicated nonroot `spotv4micro`**, using `subprocess.run(user=..., group=..., extra_groups=[])` and public-data-only env whitelist. Absent account, missing/unsafe executable, nonroot parent, zero UID/GID, or child failure still FAIL-CLOSED; current VPS account absent so S8 remains blocked and opt-in unset.
- Preserved original no-opt-in Micro runner, existing FAST minute cadence, Sonar/READY/PAPER/BE/LIVE authorities. Added isolated exact-function regression including mocked nonroot identity and positive Micro PASS→existing FAST dispatch. No account creation, runtime root ACL, service, scheduler, Python production env, GitHub Actions or deployment changes.
- Source-only candidate requires operator-reviewed root-owned immutable merged SHA, interpreter/transitive import trust, narrow existing research-state permissions for the dedicated account, root-only PAPER/LIVE env proof and natural Micro→FAST continuity before Session 4 can be considered. See existing S8 plan §35.

## 2026-10-10 — PR #988 Session 3 exact-SHA candidate preflight: NO-GO (read-only)

- Exact Draft PR SHA source parity **648/648** by existing offline preflight, but all 648 are nonroot-writable QA staging files; no root-owned `/opt/.../releases/<SHA>`, interpreter/wheel trust or root effective PAPER/LIVE environment attested. No source, service or runtime change this session.
- Existing in-tree Micro Sonar script and model match external source blobs **2/2**, but external runner remains UID994-writable and existing Micro unit *template* still has `User=root` with external source, and is **not installed**. Protected S8 candidate's Micro skip is mandatory; it would otherwise prevent FAST→Sonar→Generation. **53/53** focused read-only/synthetic QA tests pass.
- Final `NO_GO_SESSION3`: one P0 primary blocker = no independently approved nonroot trusted existing Micro producer for the FAST minute chain. Session 4 cannot proceed until that, root exact release/interpreter env parity, PAPER-only controls, and rollback are operator-approved. Full receipt in S8 immutable plan §34. Git review scope remains 15 paths, PR Draft/unmerged.

## 2026-10-10 — PR #988 Session 2: exact Sonar→Phase 4→READY sandbox proof and Phase 4 trusted-path fix (NO DEPLOY)

- Nonroot QA venv from declared `requirements.txt` plus pytest solved prior pandas import failure: pandas 2.3.3, numpy 2.5.3, pytest 9.1.1. Four exact-bridge test modules 73/73 PASS.
- Actual existing producer and Phase 4 runner CLI with QA-only state: one deterministic `SGR-48cf2a7cc5ecd8a495897869` request CREATED/CONSUMED; generation `UG-41db7f05e1ce955f103e`, followed by native pure Entry Policy, Qualification, Canonical READY and PAPER_ENFORCE gate admission. Six negative controls and second-run zero duplicate events. No actual Signal Dev PAPER event.
- Fixed one existing S8 candidate-path defect in Unified BS Phase 4 wrapper: use `_s8_unified_code_app(app_root)` for Phase 4 child executable instead of legacy mutable `app_root/app/scripts` while preserving runtime state root and unchanged default behavior; new direct fake-subprocess regression. Affected tests 110/110 PASS.
- Active old runtime read-only Decision has 0 actionable/6 WAIT_RECLAIM; untrusted external Micro remains exact candidate ingress blocker. No merge, root, production interpreter/ACL, flag, scheduler, READY/PAPER/Telegram, BE, LIVE or deployment changes. Details: immutable S8 plan §33.

## 2026-10-10 — PR #988 scope-lock Session 1 (source-only, NO deploy)

- Reduced Draft PR #988 against current main from **22 to 15 files** by excluding 3 unimported S8 synthetic security/read-only QA script+test pairs and a superseded 602-line rootless Micro subsystem design note; historical versions remain reachable at pre-session SHA `eae120b22f9a81b5c0cc4b919275b07d1ce0ec86`.
- Proved existing Signal Dev orchestration's Micro skip → FAST skip → Qualification skip → Entry Decision skip → Generation Request skip with two new test-only exact-branch controls; **72/72 focused tests PASS** across retained S8 QA modules.
- **NO-GO**: S8's untrusted external Micro executable is a real prerequisite for the existing bridge, not optional as currently wired. Do not bypass the skip, deploy, merge or add a new rootless subsystem without separate approval. See immutable S8 plan §32. LIVE/BE/READY/PAPER/Telegram unchanged.

## 2026-10-10 — S8-3 dirfd-pinned packet read and causal timestamp negative controls (source-only)

- Hardened the existing S8 read-only Micro/FAST snapshot probe against mutable directory symlink replacement via descriptor-relative `O_DIRECTORY|O_NOFOLLOW` opens and bounded single-link regular-file reads; added mismatch rejection for FAST's declared Micro timestamp and Sonar decision's declared Fast Qualification upstream timestamp.
- **126/126 isolated S8 tests PASS** (10 new negative/causal controls). One nonroot live legacy snapshot observation had 4 valid reads and matched declared timestamps but explicitly remains unauthenticated, exit 3.
- Existing S8 candidate external Micro skip preserved. No root/ACL or running unit changes, no new API calls, no READY/PAPER/Telegram/BE/LIVE mutation; all G0–G6 release/UID/candidate continuity gates remain blocked. See S8 immutable plan §31.

## 2026-10-10 — S8-3 read-only Micro Sonar / FAST minute continuity observation (no cutover)

- Extended the existing S8 FAST admission read-only probe with an explicit no-writer/nonzero-exit Micro Sonar→FAST ingress→FAST qualification→Sonar entry decision snapshot diagnostic, validating bounded model/schema/recency/safe JSON and refusing symlink/nonfinite/oversized input.
- Added **13 candidate-only safety regression tests**: 116/116 S8 suite PASS; one actual legacy point-in-time observation had four valid minute snapshots; observer returns exit 3 and explicitly **never** attests candidate Micro source, trusted producer UID, immutable imports or deploy authorization.
- Preserved existing S8 candidate skip of UID994-writable external Micro executable and consequent FAST fail-closed. PR #988 Draft, zero service/root/READY/PAPER/Telegram/BE/LIVE changes; G0–G6, sustained rootless continuity and S8-4 remain blocked. See existing immutable S8 plan §30.

## 2026-10-10 — P6/S8-2 Unified BS candidate executable child paths (source-only; Draft PR #988)

- Fixed an existing root entrypoint transitive-code provenance gap: when S8 trusted-code opt-in is explicitly selected, 21 Unified BS child `scripts/` paths and the Pure BS `--app-root` argv resolve under the exact candidate release, not the legacy mutable runtime. With the S8 flag unset, all old entrypoints and state roots remain unchanged.
- Reused existing S8 opt-in exact-SHA path contract before importing BS modules; targeted no-execution child argv checks and regression **103/103 PASS** on isolated nonroot VPS staging (five added checks); GitHub Actions not invoked.
- No release constructed, no root change, timer/service restart, Micro Sonar/FAST opt-in, READY/PAPER/Telegram or BE/LIVE mutation. G0–G6, Micro Sonar continuity, frozen S7 and natural exact-identity acceptance remain **BLOCKED**; see existing S8 immutable release §29.

## 2026-10-10 — S8-1 immutable source dry-run, exact SHA complete code parity

- Existing S8 exact-SHA no-deploy preflight now verifies **all 644 Git-tracked `scripts/` and `screener_v33/` source files** in an isolated main-SHA extraction, rejects tampered/extra/symlinked/exec-bit-mismatched code, records stage write exposure without confusing Git byte-parity for root ACL security. Offline CLI always exits 4. Staged exact main 1b589bf4: 644/644 match; 542 source AST parsed; **98/98** existing S8 scoped pytest PASS.
- Added concrete G0–G6 root-controlled release/interpreter/wheelchain/Micro Sonar/FAST continuity/transactional rollback prerequisites to existing S8 remediation plan. **No opt-in, main merge, root ACL change, runtime deployment, scheduler, BE/LIVE or PAPER order**; PR #988 remains Draft and S8 activation BLOCKED pending Micro Sonar trust and owner approval.

## 2026-10-10 — S8 root trust: complete transitive Python import ACL preflight (QA-only)

- Hardened the existing S8 read-only root-source ACL preflight to traverse nested scripts/screener import directories and executable import targets (`.py`, `.pyc`, `.so`, `.pth`, `.sh`), including symlink import directories, named/default ACLs, nonroot write, parent replacement, owner and group write. A declared symlinked app-root cannot be normalized into an apparently safe resolved target.
- Fail closed when any path is unsafe/unreadable, and explicitly preserve `INTERPRETER_SITE_PACKAGES_AND_TRANSITIVE_IMPORTS_NOT_ATTESTED` as an independent hard blocker; no fake “safe release” result. Same existing auditor always exits 4 and cannot enable production, Signal Dev, orders or Telegram.
- Isolated S8 tests **88/88 PASS** (previous 81 + 7 new negative/positive controls). Read-only VPS audit: 6 import directories, 1,008 import targets, 1,014 unsafe/unverified paths (directory+file counts), 435/473 Python source files writable by the nonroot auditor. `deploy_approved=false`, exit 4.
- No root operation, chmod/chown, git main merge, Web/BS/PAPER runtime code modification, service restart, scheduler, BE/LIVE or order authority; S8 trusted release and natural PAPER conversion remain BLOCKED.

## 2026-10-10 — PR #988 S8 existing bridge Draft scope-lock (no runtime release)

- Reconciled `main` Git ancestry into the existing S8 recovery Draft and preserved its previous S8 CHANGELOG notes. Pruned review diff from 236 out-of-date tree changes to 55 after merge and **21 source/doc/QA files** after archiving S8R extended proof-only tooling in the prior branch Git history.
- The ten canonical Sonar→Generation→READY→PAPER bridge source targets were already **10/10 identical** in merged #942 and current `main`, and are not newly changed by this PR. The retained production-source edits remain opt-in (trusted code root) and **not deployed**.
- Kept seven fail-closed S8 QA/helper modules, their seven tests, two opt-in scripts and existing three S8 recovery design/ACL docs, plus CHANGELOG/RELEASE_MANIFEST. Source-scope tests **81/81 PASS**. Other old forensic tests remain accessible at pinned pre-trim commit `fb5087202b64273302bdb81a81af72f4f14b35ba`, but are **not** integrated into the current limited PR tip; any missing independent security proofs block deployment.
- Existing S7 historical exact-source replay, natural Sonar request→generation→READY→PAPER admission, effective root-owned code/source trust, rollback and owner approval remain **BLOCKED**. No GitHub Actions run requested (`[skip ci]`), no merge to main, no scheduler/PAPER/BE/LIVE/order/Telegram mutation.

## 2026-10-08 — Spot V4 S8 read-only acceptance and invalid PAPER event cleanup

- S8 cutover remains blocked; prior attempts were rolled back and the old root script deliberately exits before staging.
- Fourth cutover root cause: direct Signal Dev validation did not inherit systemd `PYTHONPATH` or `PAPER_ENFORCE`, causing `FAST mode OFF`, sidecar import failures, and invalid PAPER event generation.
- Preserved full forensic ledger copies and quarantined exactly 9,163 invalid controlled-run event rows; residual invalid timestamps 0. Normal later `PAPER_ENFORCE` events were retained.
- Added a no-writer, no- Telegram, no-order FAST admission probe using canonical pure evaluators with explicit `PAPER_ENFORCE` config. Unit regression 3/3 PASS; live snapshot inspection made no Telegram/admission mutations.
- Found a counter mismatch: active FAST covered 7/10 with `active_decision_missing=0`; probe now fails closed on `covered != denominator`. A later 10/13 snapshot found three explicit `SONAR_DECISION_MISSING` symbols.
- S8 deployment and natural request-consumption acceptance remain pending. No new root action, no source runtime mutation and no LIVE-order change.

## 2026-10-10 — P8-WEB-R02 nine-symbol staging PASS, root Web dependency trust blocks deployment

- Existing P4 Web 8 changed files vs main; underlying Web/test source unchanged since P4-S03. Local 14/14 history tests and 9/9 source-backed ASGI GET (plus negative filter) PASS without production mutation; previous 36/36 browser QA cited but not rerun.
- Web service runs as root and currently imports Python site-packages writable by a nonroot account. R03 withheld pending a reviewed trusted Web interpreter/dependency runtime or least-privileged service, exact SHA and rollback approval; no in-place chmod, GitHub paid Actions, BS/PAPER/BE/LIVE changes. Frozen S7 still 1 FAIL separately and is not waived.
- Staged Web-only tar and exact hash/receipt on VPS under `/mnt/spot/ext/tmp/spot-p8-web-r02-20261010/`; deployment **NO**.

## 2026-10-10 — P8-WEB-R01 review-only Web Manual Discovery release scope

- Owner approved **separating Web observation-only release acceptance** from the still-blocked S7 trading/plan/PAPER release; scope-specific canonical policy recorded in existing `docs/canonical/CHANGE_CONTROL.md` and P4 plan. No new decision owner or automated order path.
- Frozen S7 test remains untouched and fails on current P3/P4 (5,039 PASS / 1 strict S7 FAIL): **not full green**, no waiver or automatic permission to deploy. Web executable/transitive dependency isolation, Web QA, trusted service runtime, explicit exact-SHA rollout approval and rollback are still required.
- Existing PR #1063 stays Draft stacked on #1060→#1058→#1057; no BS/Sonar/READY/PAPER/Telegram/BE/LIVE production mutation or GitHub Actions usage.

## 2026-10-10 — P4-S03 nine-symbol source truth (adds LUMIA) and bounded history fixes

- Independent existing P4 Workspace acceptance expanded to MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/**LUMIA** with actual VPS journal snapshots; LUMIA 523 history events and current reconciliation at capture. RLC 2,318 history events and historical-only at capture. No price or identity fabricated.
- Add explicit current reconciliation membership **separate** from narrower BS candidate flag; fixes false historical labels for PIXEL/ZK. Source filter empty results now fail-closed, bounded pagination supports all up to 18,000 projected source events, and cross-source `UNLINKED` is always shown, even with a Sonar decision ID.
- Existing Draft #1063 only; BS READY/PAPER/Sonar/BE/LIVE/Telegram/macro/lane/schedulers unchanged; source-only 14 history tests, nine-symbol browser/QA and frozen S7 release blocker documented. No merge/deploy/paid GitHub Actions.

## 2026-10-10 — P4-S02 Existing Candidate Workspace discovery history (source-only)

- GET-only bounded original FAST/Sonar/Opportunity/Generation/Canonical Plan journals in existing Workspace Web owner; searchable RLC history even absent current reconciliation; source timeline/filters/WIB/event pagination and `Analisis Ulang` current detail, WITHOUT historical price fabrication or symbol-only Sonar→READY joins. No BS/BE/PAPER/Telegram/LIVE writes, no new scanner/scheduler/store; no production deploy.
- RLC 2,318, MAGIC 2,105 historical event projections in QA point-in-time; 10/10 new backend contract PASS, 275/275 focused regression PASS, GET-only Chromium 1440/1200/768/390 PASS (0 JS errors/non-GET), six legacy asset-version-only test assertions aligned. Historical price UNAVAILABLE; P4-S03 and P8 mandatory gates remain pending.

## 2026-10-10 — P8-S30 P3 Draft source-only UI release governance QA

- Existing Draft stack `main → #1057 P1 → #1058 P2 → #1060 P3` updated by non-force Git ancestry; exact P3 trading source/fixtures and production code unchanged in S30.
- Source-only Chromium four-viewport UI acceptance 100/100 PASS at previous P3 SHA; complete 5,025 PASS / 1 frozen S7 FAIL / 0 errors. Final P3 SHA revalidation and actual Web deployment remain independent gates.
- Canonical governance PR change manifests have been added to existing PR descriptions, preserving Draft status and old descriptions; no READY, PAPER, Telegram/legacy thread, BE, scheduler, strategy, LIVE order or executable authority change.
- `RELEASE_MANIFEST.md` and canonical Telegram sector document receive explicit source-only non-change records to synchronize the presentation/Telegram-related P3 review diff. S7 independent successor holdout and natural executable READY remain blocked; this is NOT a production release.

## 2026-10-10 — P8-S30 P2 Draft canonical-lane UI documentation synchronization

- Existing P2 Draft PR #1058 inherits updated P1 exactly. FAST/MEDIUM/SWING lane filters are read-only projections of current BS opportunity/generation identity, never an independent READY/order producer.
- FUI2A/FUI2C historical V4 test corrections from P8-S25 remain; no new application source changes in P8-S30. PR governance manifest maintained in existing description, documentation-sync satisfied by this CHANGELOG entry.
- No merge to main or Web deploy; S7 frozen exact-source replay, natural executable READY and owner review remain blocking gates. BE, Telegram, PAPER, scheduler and LIVE orders unchanged.

## 2026-10-10 — P8-S30 P1 Draft UI source-only governance/documentation synchronization

- Existing P1 Draft PR #1057: seven navigation links moved into one accessible Menu, read-only Operational Trio (Live Alert, Focused Positions, Market Movers) and source-only trading board layout; no READY/BE authority added.
- PR review manifest restored in the existing PR description; staged browser/source checks remain distinct from production release acceptance. Source-only ancestor includes canonical main Custom Plan V2; no deploy or merge to main.
- Documentation-sync gate: this CHANGELOG entry describes the P1 material-source diff. Release remains BLOCKED by historical frozen S7/holdout, natural executable READY and explicit approval; no Telegram, PAPER, scheduler or LIVE order changes.

## 2026-10-09 — Custom Plan JSON V2: lane and movement-stage validation (manual advisory only)

- Introduced backward-compatible V2 custom entry alert with FAST/Scalping, MEDIUM/Day Trading, SWING/Swing Trading and FRESH, CONTINUATION, SECOND_LEG stages; stage-specific modes and CHASE fail-closed.
- Added lane-specific candle-close and microstructure-refinement validation, price-in-zone overlap checks, expiry and paper observation horizons; V1 alerts and execution authority unchanged.
- Candidate Workspace preview/editor and Custom Signal Tracker carry V2 metadata; documented known limits: no historical sequence engine, no automatic momentum or missed-entry Telegram.
- Regression evidence: 40/40 isolated assertions; separate formal targeted pytest and Git-first staging; CI unavailable owing to GitHub billing rather than executed test failure.
- Rollback: restore prior presentation/current and custom_signal/current release symlinks. No canonical READY, execution, BE, live orders, Telegram routes or scheduler changes.

## 2026-10-08 — Early-cycle Independent Leader Radar sidecar placement hotfix

- Moved Independent Leader Radar V2 sidecar invocation before heavy Unified Sonar forward-tracker writes to keep research output within the upstream 15-second sidecar budget; no additional timer/API/READY/BE/order actions.
- Preserved old canonical Sonar pipeline and fault isolation, added a source-order regression test and natural-cycle acceptance requirement.

## 2026-10-08 — Independent Leader Radar V2: native Sonar cycle shadow with BTC time alignment

- Integrated existing Market Movers leader radar as observational sidecar inside the existing Unified Sonar cycle: no new timer or Binance requests.
- Added fail-closed same-clock BTC 1H matching using Unified Market Context and bounded prior BTC sample memory; no look-ahead or retroactive registration.
- Added causal forward 15/60/180m outcome tracking, missing/late data censoring, duplicate capture deduplication, and six-hour episode expiry; no automatic READY, paper, BE or order mutation.
- Added focused regression tests and deployment rollback handoff; no incremental conversion/uplift claim before forward validation.

## 2026-10-08 — OGN independent-leader radar shadow forensic (research only)

- Audited OGN missed leader versus ERA and NOM under weak BTC. Distinguished historical Capital Rotation D1 latest_close from live Market Movers price and Sonar old Pure BS anchor.
- Added independent-leader watch research classifier on current Market Movers price/time, early versus second-leg versus extended and gap diagnostics; BTC unverified stays explicit.
- Manual one-shot CLI only, no cron, no live/paper/BE/order changes, no canonical READY modification.
- Added causal synthetic fixtures, stale-data and no-chase regression; wrote forensic evidence and required forward validation before promotion.

## 2026-10-08 — A2 post-apply runtime evidence (documentation only)

- Owner-applied A2 cgroup MemoryMax 512MiB and MemoryHigh 448MiB, guarded restart 5min/2 starts per hour; verified effective systemd unit and timer active. No successful cycle under new limit yet (next 18:18 WIB).
- Verified 2,296 intact A2 dataset rows, raw-file hash matches manifest and summary. Current BS feed has 2,343 A2-eligible signals, **47 not yet in A2**. No DQ1B producer execution and no LIVE/READY/PAPER/Telegram/BE changes.
- See `docs/plans/SPOT_V4_A2_POST_APPLY_DATA_FRESHNESS_20261008.md`.

## 2026-10-08 — Focused Position detail Custom Signal button and explicit post-monitor linking (presentation only)

- Expose Hubungkan Custom Signal directly in an unlinked ACTIVE_MANUAL_POSITION detail modal; no link action on BTC WATCH_ONLY or already linked positions.
- Retain existing explicit operator confirmation of prior manual BUY and backend audit sidecar; Add Position now explains link after Start Monitoring.
- Bump JS asset query version to force current browser UI. No Custom Plan JSON/schema change, signal decision, position registry mutation, execution order or BE activation.
- Add root-only exact-SHA presentation V2 preflight/deploy/rollback helper targeting the audited current web release; isolated UI regression and governance checks required before root action.

## 2026-10-08 — DQ1B background root-Git auth + A2 incremental service OOM

- Root-owned transient DQ1B service `spot-dq1b-btcusdt-once-20261008` failed at exit 128 due to missing HTTPS GitHub credential; no archive writes. New owner script clones the already-fetched local Git mirror with exact SHA/ancestry verification instead of needing remote root credentials.
- A2 incremental refresh was OOM-killed at its own 256MiB `MemoryMax` while VPS RAM remained available. New root-ACK operator script creates the A2-only drop-in (`MemoryHigh=448M`, `MemoryMax=512M`) and guarded automatic OOM recovery (`Restart=on-failure`, 300s delay, at most 2 starts per 3600s, `RestartPreventExitStatus=2` for non-retriable data errors). No immediate service restart.
- No D1 backfill or A2 runtime mutation by this Git PR. Exact owner-root apply is separately required. See `docs/plans/SPOT_V4_DQ1B_BG_GIT_AUTH_AND_A2_OOM_20261008.md`.

## 2026-10-08 — Custom Signal → Focused Positions manual lineage + BTC post-alert review (source only)

- Added an immutable, idempotent user-confirmed link from a triggered Custom Plan to an **already existing** ACTIVE_MANUAL_POSITION. BTCUSDT WATCH_ONLY cannot be linked as a holder or emit BE order/TP/SL authority.
- Added the fail-closed current BTC WATCH_ONLY and historical macro-at-trigger review, including a pre-BUY advisory endpoint and browser action. Historical macro risk is retained but does not permanently veto a fresh recovery; coin RS/flow/OI/structure/room remain manual revalidation requirements.
- Corrected UI labelling of simulated tracker Fill to avoid confusing it with actual Binance fills; preserved user-entered actual entry price and all Focused registry records. No automatic position creation.
- Added exact-Git-SHA root operator presentation-only release helper with source-drift protection, health checks and rollback. PR must be merged before deployment; root commands are explicitly operator-owned.
- Scoped VPS regression 83/83 PASS; Python/JS/Bash syntax and isolated canonical web-source import PASS. Canonical Governance local PASS; Documentation Sync local check being re-run after this changelog entry.
- **NO runtime deploy, live-order mutation, canonical READY/PAPER mutation, scheduler restart, BE activation or real Binance execution.** See `docs/SPOT_V4_CUSTOM_FOCUSED_MANUAL_HANDOFF_V1.md` and `docs/SPOT_V4_CUSTOM_FOCUSED_MANUAL_LINK_V1_DEPLOY_HANDOFF_2026-10-08.md`.

## 2026-10-08 — DQ1B bounded read-only wait for simultaneous guarded window

- Extend existing exact-SHA one-off root operator script with opt-in `--wait-until-safe`, at most 600s of 15-second read-only preflight retries; never auto-launch without both explicit owner write ACKs.
- Retries only transient load, CPU/IO PSI and protected Unified BS timer conditions. Fails closed immediately for bad archive plan, storage and expired UTC date; retains original 60s low-priority single-symbol producer cap and all resource thresholds.
- **44/44** targeted regressions PASS. No producer or archive writes, scheduler edits, LIVE/READY/PAPER/Telegram/BE changes or E4/E5B cutover.
- Runbook: `docs/plans/SPOT_V4_DQ1B_BOUNDED_WAIT_UNTIL_SAFE_20261008.md`.

## 2026-10-08 — DQ1B explicit one-day load1-only recovery exception

- Operator requested a temporary exception to absolute load1<=1.5 after repeated stalls despite VPS RAM/storage/CPU headroom.
- Added owner-root-only, one-symbol, UTC-2026-10-08-only DQ1B exception with two explicit acknowledgements; capacity/PSI/disk/inodes and protected Unified BS timer remain fail-closed at preview and immediately before producer.
- Original default load1 threshold **remains 1.5**. No cron restart, no LIVE/READY/PAPER/Telegram/BE mutation.
- Temporary path adds D1 public archive-only `--no-rest-tail`, one-worker, max 60 seconds, nice/ionice and isolated control receipts; timed-out partial research writes are possible and require audit before reattempt.
- Source/tests only in PR; no actual archive write or deployment. See `docs/plans/SPOT_V4_DQ1B_TEMPORARY_LOAD_EXCEPTION_ONEOFF_20261008.md`.

## 2026-10-08 — DQ1B storage-first capacity profile shadow

- Add read-only disk/inode/readonly, memory, I/O PSI, CPU PSI/interval busy and vCPU-normalized load comparison to old load1<=1.5 policy; shadow profile has no execution authority.
- VPS evidence: ext4 root/data 387GiB, 200GiB free, ~6% inodes used, Capital Rotation footprint ~246MiB, low disk I/O pressure. Legacy load blocked at a sample where nonauthoritative experimental profile passed.
- 30/30 targeted tests PASS; no canonical threshold, archive, runtime, scheduler or trading change. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_STORAGE_FIRST_CAPACITY_SHADOW_20261008.md`.

## 2026-10-08 — DQ1B guarded one-symbol 60-second operator microbatch (source-only)

- Alternative to the 10-minute four-symbol D1 batch after H14 30/31 high-load samples. Explicit root owner only; single allowed symbol; original exact #996 source, one worker, original load1<=1.5/memory/disk guards and unchanged BTC/ETH/ONE/LSK cutoff.
- Requires idle healthy Unified BS service and conservative 5-minute nominal timer slice; hard 60s process timeout, nice 19 and ionice idle. No scheduled execution, no retries; partial research writes on timeout remain a documented caveat.
- Canonical global control hash protection and per-symbol D1 verification retained. Actual archive recovery **NOT RUN**, E4/E5B and LIVE/READY/PAPER/Telegram/BE unchanged.
- See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_ONE_SYMBOL_MICROBATCH_20261008.md`.

## 2026-10-08 — DQ1B observed-span proof for quiet-window review

- Repair observer completeness logic: verify real UTC sample span, expected count and cadence gaps, not just requested 900s duration.
- Fail closed on incomplete/invalid timestamps; even valid observation is review-only, not permission to recover D1.
- Targeted tests 42/42 PASS; no runtime deploy, archive write, service or strategy change.
- See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_QUIET_WINDOW_SPAN_INTEGRITY_20261008.md`.

## 2026-10-08 — Capital Rotation DQ1B quiet-window cycle evidence (read-only)

- Added bounded 15-minute operator probe for host load, CPU PSI and Unified BS timer/service cycles; progress to stderr and machine-readable JSON to stdout.
- 3-second SentinelX functional check observed four load-gate failures and accessible systemd timer metadata; **15-minute evidence not yet gathered**.
- Does not relax load1 <=1.5, authorize archive writes or change protected runtime. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_QUIET_WINDOW_EVIDENCE_20261008.md`.

## 2026-10-08 — Capital Rotation V2 DQ1B capacity audit (read-only)

- Added repeatable stdlib-only host CPU PSI, CPU delta and cgroup pressure evidence probe. Does not authorize the D1 producer.
- Evidence: CPU contention can coexist with idle capacity; load1 fluctuates around the current 1.5 gate. **No resource threshold change.**
- 7 new +16 existing DQ1B targeted unit tests PASS in isolated checkout; full regression not run.
- No archive writes, deployment, READY/PAPER/Telegram/BE/LIVE or scheduler change. Details in `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_CAPACITY_AUDIT_20261008.md`.

## 2026-10-08 — Capital Rotation DQ1B preview status hardening

- Replace inline preview resource AssertionError with deterministic `FINAL_STATUS=WAIT_RESOURCE`, safe `REASON`, `ARCHIVE_WRITES=NO` and `ACTION=RETRY_PREFLIGHT`; nonzero exit still blocks producer.
- Resource thresholds, preflight constraints, exact-SHA pin, LIVE/READY/PAPER/Telegram/BE and archive content unchanged.
- 30/30 targeted tests PASS in isolated SentinelX checkout; no deploy or real producer run.
- Details: `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_OPERATOR_ROOT_RUNBOOK_20261008.md`.

## 2026-10-08 — Capital Rotation V2 DQ1B operator-controlled root recovery runbook

- Adds owner-only, exact-SHA pinned research D1 recovery runbook and tests; preview is the default.
- Only an explicitly approved operator root action may update BTCUSDT, ETHUSDT, ONEUSDT and LSKUSDT D1, with 10-minute cap, runtime resource recheck, isolated batch receipts and post-run bar verification.
- Source and runtime trading contracts unchanged. No archive write, deploy, service change or Binance producer call performed during PR preparation.
- See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_OPERATOR_ROOT_RUNBOOK_20261008.md`.

## 2026-10-08 — Capital Rotation DQ1B receipt isolation (source only)

- Protect 604-symbol global producer control/universe.json from replacement during a 4-symbol bounded D1 recovery.
- Route batch `--state-root` to deterministic isolated `control/dq1b_batches/` path; existing resource guards and archive scope unchanged.
- Synthetic targeted 22/22 PASS; no archive write or production runtime cutover. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_ISOLATED_BATCH_RECEIPT_20261008.md`.

## 2026-10-08 — Capital Rotation V2 DQ1B bounded daily archive preflight (research only)

- Reconciled DQ1A operator evidence: 409/466 stale, 57/466 missing;
  the majority of archive D1 bars ended October 5 UTC.
- Added source-only preview-first D1 recovery guard, <=10 symbols, matched
  existing cutoff, 8 daily bars, <=4 missing days, no automatic scheduler.
- No producer run, archive writes, E4/E5B cutover or trading mutations.
- Details: `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_BOUNDED_D1_RESUME_20261008.md`.

## 2026-10-08 — Capital Rotation V2 E5B small-N observability (research only)

- SectorMap 1.5.0 / Shadow 1.8.0: add five diagnostic small-N fields,
  forwarded to Shadow and UI. Existing score/state/downstream unchanged.
- Same-input E5B parity PASS, isolated targeted and relevant 41 tests PASS.
- No runtime/READY/PAPER/Telegram/BE/LIVE cutover; next DQ1A read-only.
- Reference: docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_E5B_SMALL_N_OBSERVABILITY_20261008.md.

## 2026-10-08 — Capital Rotation V2 E4 alt-universe excess and breadth velocity

- Sector Map 1.3.0 -> 1.4.0; Shadow 1.6.0 -> 1.7.0.
- Added per-horizon sector_excess_vs_alt_universe (1H/4H/24H/7D)
  and matched denominators using unique active T10 PRIMARY alt members.
- 1H/4H reuse paired causal UMC RS at matching closed-bar cutoff;
  24H uses same-Sonar rolling returns, 7D same completed-D1 archive.
- Added paired-member breadth_velocity: positive breadth 1H minus 4H
  in percentage points; descriptive cross-horizon differential.
- Alt benchmark median, coverage and cutoff projected into Shadow latest
  and UI sector_map. Missing/stale remains null.
- Frozen: n=70 benchmark 1H/4H (17.95% coverage), n=104 at 24H
  (26.67%), n=0 at 7D; sectors with alt excess 17/17/18/0.
- Frozen sector strength/state/downstream unchanged; no collector,
  exchange request or production runtime mutation.

## 2026-10-08 — Capital Rotation V2 E3 sector excess vs BTC

- Capital Rotation Sector Map 1.2.0 -> 1.3.0; Shadow 1.5.0 -> 1.6.0.
- Added sector_excess_vs_btc_1h/4h/24h/7d and matched-source member counts.
- 1H/4H reuse paired causal UMC coin/BTC closed-bar RS with cutoff/time/freshness guards; no duplicate RS collector.
- 24H and 7D require corresponding same-source BTC benchmark; absent/stale stays null.
- E3 daily-cache intake adds BTCUSDT as benchmark only (not as sector member).
- Frozen cohort: 17/20 sectors and 70 matched RS members at 1H/4H;
  24H has no same-Sonar BTC row; 7D cache 406/406 stale including BTC.
- Frozen sector strength, research state and downstream parity unchanged.
- Broad relevant regression 193 PASS / 1 SKIP; no Binance request, trading authority or production runtime change.

## 2026-10-08 — Capital Rotation V2 E2 sector breadth 24H / 7D

- Sector Map 1.1.0 -> 1.2.0; Shadow 1.4.0 -> 1.5.0.
- Added breadth and median returns at 24H and 7D plus observed-member counts/coverage.
- Reused Unified Sonar rolling 24H data with 900s freshness; local-only
  normalized Spot 1D archive with 8 contiguous closed D1 bars and <=36h freshness.
- Missing/stale/future remains null. No Binance requests added.
- Frozen 24H: 104 observed members / 18 sectors, median 26.67% coverage.
- Frozen 7D: 405/405 archive rows stale, so 0 valid 7D breadth members.
- Frozen sector strength, state and downstream identical. No runtime mutation.

## 2026-10-08 — PR #942 S8 controlled-runner environment defect / ledger cleanup

- Fourth cutover attempt again reached exact-source overlay and natural Unified cycles but controlled Signal Dev did not inherit the systemd EnvironmentFile.
- FAST admission therefore ran with default mode `OFF` instead of canonical `PAPER_ENFORCE`; observed gate_admitted=1644, gate_suppressed=0.
- Fast Strength and Sonar Generation Request sidecars also failed open with `ModuleNotFoundError: screener_v33` because direct runner lacked runtime `PYTHONPATH`.
- Isolated dry-run with explicit `PYTHONPATH` and FAST PAPER_ENFORCE env passed: Fast Strength sidecar PASS, Generation Request sidecar PASS, request state created as `SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1@1.0.0`.
- Invalid controlled PAPER telemetry was removed under the Signal Dev runner lock using exact attempt timestamps only: 9,163 rows removed; residual invalid rows 0.
- Full forensic pre-clean copies and removed rows are preserved under the failed deployment directory.
- Telegram message state was unchanged.
- Current cutover script is intentionally blocked with exit 88 before any staging/runtime mutation until S8 validation is redesigned as research/read-only rather than direct production PAPER mutation.
- Runtime remains rolled back; Unified BS and Signal Dev PAPER timers active; Sonar bridge state absent; LIVE-order change NO.

## 2026-10-08 — Capital Rotation V2 E1 sector breadth 1H / 4H

- Capital Rotation Sector Map advances 1.0.0 -> 1.1.0; Capital Rotation Shadow advances 1.3.0 -> 1.4.0.
- Added breadth_positive_1h, breadth_positive_4h, sector_median_return_1h, and sector_median_return_4h.
- Reused existing SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 causal closed-candle coin returns; no sector engine or market-data collector was added.
- Only causal_boundary_verified rows with future_source_read=false are eligible; duplicate symbols prefer the latest observed row.
- Missing short-horizon members remain missing, not zero. Each sector exposes observed_member_count_1h/4h and short_horizon_coverage_1h/4h.
- Short-horizon breadth is observability-only in E1: short_horizon_used_for_sector_strength=false, so existing 30D sector_strength_score and all D1-D3 state gates remain unchanged.
- Frozen same-input result: 20 sectors, 17 with 1H/4H evidence, 70 observed 1H members, 70 observed 4H members, median per-sector coverage 0.16.
- Frozen D3 -> E1 state counts and downstream counts are identical.
- Broad relevant regression: 186 PASS / 1 SKIP.
- No Binance request/auth/order change and no production runtime mutation.

## 2026-10-08 — Capital Rotation V2 D3 HYPER_ARMED evidence gate

- Capital Rotation Scoring advances 1.5.0 -> 1.6.0; Capital Rotation Shadow advances 1.2.0 -> 1.3.0.
- Promoted the D1 evidence coverage contract into a research-state gate for HYPER_ARMED only.
- HYPER_ARMED now requires ignition_evidence_coverage >= 0.60 and live RS evidence present.
- Candidates that would otherwise be HYPER_ARMED but fail either requirement are capped at PRE_HYPER_WATCH; IGNITION_READY remains governed separately by the D2 structure gate.
- Threshold sensitivity was checked on the frozen D2 cohort before promotion: 0.50 and 0.60 both keep 4/cap 5, while 0.70 caps all 9 HYPER_ARMED; 0.60 matches the documented SOP/project reference without adding extra exclusions versus 0.50.
- BERA demonstrates the RS gate independently: ignition coverage 0.70 but LIVE_RS_MISSING, therefore HYPER_ARMED -> PRE_HYPER_WATCH.
- Frozen same-input state counts: HYPER_ARMED 9 -> 4, PRE_HYPER_WATCH 57 -> 62; IGNITION_READY remains 1 and downstream counts are unchanged.
- After D3 there are zero HYPER_ARMED rows with ignition coverage <0.60 or LIVE_RS_MISSING.
- Broad relevant regression: 184 PASS / 1 SKIP.
- Score weights, numeric ROT/IGN score thresholds, source collectors, Binance API use, READY/PAPER/Telegram/BE/live-order authority remain unchanged.
- Production runtime not mutated.

## 2026-10-08 — PR #942 S8 READY-feed validator + natural coverage convergence hardening

- Third cutover reached exact-SHA overlay, runtime parity 10/10, and four controlled natural cycles PASS, then failed only because the S8 validator expected the internal READY registry identity on `ready_feed.json`.
- Canonical consumer contract confirmed as `SPOT_V4_CANONICAL_READY_FEED_V1@1.1.0` with `ready_owner=SPOT_V4_CANONICAL_BS_PLAN_READY_V1` and `authority_mode=CANONICAL_ACTIVE`.
- Auto-rollback restored source parity 10/10 and both PAPER timers.
- Read-only exact-#942 replay found transient active FAST READY coverage 5/7 with EIGEN/GTC missing; EIGEN was then selected through the existing pending-decision queue and received an exact same-episode WAIT_RETEST decision, while GTC left the active FAST Strength denominator.
- Controlled S8 sequencing corrected to Unified A -> Telegram-disabled Signal Dev refresh/request -> Unified B consume -> bounded Signal Dev convergence (max 3) -> strict coverage acceptance.
- Acceptance now requires active decision missing=0, 100% coverage for any non-empty active denominator, and consumed Sonar Generation request whenever request_ready>0.
- Controlled acceptance now uses Telegram disabled and requires Telegram messages hash unchanged.
- Rollback backup expanded to full non-event Signal Dev mutable state. Append-only gate telemetry remains audit evidence.
- Failed-attempt audit found no Telegram state mutation and no new admission event.
- Runtime deployment remains pending; LIVE-order change remains NO.

## 2026-10-08 — Capital Rotation V2 D2 IGNITION_READY hard gate

- Capital Rotation Scoring advances 1.4.0 -> 1.5.0; Capital Rotation Shadow advances 1.1.0 -> 1.2.0.
- Audited the existing classifier and confirmed IGNITION_READY already required trigger acceptance and failed breakout/reclaim already forced ROTATION_WATCH / WAIT_RECLAIM.
- Hardened the requirement from generic truthiness to exact boolean trigger_accepted is True.
- Added ignition_ready_gate contract with passed/reason/required_trigger_accepted.
- Gate reasons are STRUCTURE_ACCEPTED, STRUCTURE_TRIGGER_NOT_ACCEPTED, STRUCTURE_TRIGGER_UNKNOWN, FAILED_BREAKOUT, or FAILED_RECLAIM.
- High Rotation/Ignition scores cannot produce IGNITION_READY when trigger acceptance is false, unknown, or non-boolean.
- Failed breakout/reclaim remains an earlier hard override to ROTATION_WATCH / WAIT_RECLAIM.
- Frozen D1 same-input result: 1 accepted gate, 4 explicitly not accepted, 385 unknown; 1 IGNITION_READY candidate and zero IGNITION_READY rows without exact trigger_accepted=true.
- Frozen state counts and downstream counts remain unchanged versus D1.
- Broad relevant regression: 181 PASS / 1 SKIP.
- No score-weight change, no threshold tuning, no Binance request/auth change, and no production runtime mutation.

## 2026-10-08 — Capital Rotation V2 D1 evidence coverage state contract

- Capital Rotation Scoring advances 1.3.0 -> 1.4.0; Capital Rotation Shadow advances 1.0.0 -> 1.1.0.
- Promoted existing weighted component_coverage into explicit candidate fields: rotation_evidence_coverage and ignition_evidence_coverage.
- Added critical_evidence_flags for missing live RS, structure trigger, room, base, OI reservoir/impulse, immediate buy flow, unknown/rejected trigger acceptance, and incomplete rotation/ignition evidence.
- Evidence coverage semantics are the existing available-weight / canonical-weight fraction, not a second formula or raw field-count ratio.
- Added evidence_coverage_contract.state_gate_applied=false. D1 is observability-only and does not change state thresholds, weights, penalties, or classification.
- Frozen C3 same-input comparison: median rotation coverage 0.60, median ignition coverage 0.45, ignition coverage <0.50 for 320/390 candidates, full rotation coverage 0/390, full ignition coverage 0/390.
- Frozen state counts and downstream counts are byte-equivalent by value between C3 and D1.
- D1 exposes high-state/low-evidence cases for D2/D3 rather than gating them early.
- Broad relevant regression: 177 PASS / 1 SKIP.
- No Binance endpoint, request, auth, READY/PAPER/Telegram/BE/live-order or production-runtime change.

## 2026-10-08 — Capital Rotation V2 C3 taker persistence + funding/positioning context

- Extended SPOT_V4_MAJOR_MOVER_CONTEXT_V1 from 1.1.0 to 1.2.0 without adding any Binance request.
- The existing taker and long/short requests already used limit=2; C3 now preserves the previous sample instead of discarding it.
- Added research-only SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1@1.0.0.
- Capital Rotation Live Context advances 1.6.0 -> 1.7.0; Capital Rotation Scoring remains 1.3.0 because component weights and state thresholds are unchanged.
- Taker persistence requires two consecutive 1H buy/sell ratios above 1.0 for PERSISTENT_BUY. One latest buy-dominant print is LATEST_BUY_UNCONFIRMED and cannot produce persistent confirmation.
- immediate_buy_flow_score now uses the flow adapter directly: persistent buy keeps the existing latest-ratio scaling; complete non-persistent sequence scores 0; partial/missing/stale sequence stays null.
- No fallback to Major-Mover Precursor single-print taker or Unified Sonar TAKER_BUY_DOMINANT for this score.
- Funding is exposed as sign-only descriptive context (NEGATIVE / FLAT / POSITIVE / UNAVAILABLE); global/top account/top position long-short ratios expose latest/previous/delta context and are not BUY authority.
- Flow source freshness reuses the existing 900-second stale-live boundary.
- Bounded live Major-Mover dry-run: 6/6 derivatives available; 1 PERSISTENT_BUY, 4 LATEST_SELL_UNCONFIRMED, 1 LATEST_BUY_UNCONFIRMED; zero fetch errors.
- Frozen same-input A/B: immediate buy-flow evidence 0 -> 6 explicit rows; state counts and downstream counts unchanged.
- Full integration remains 390 candidates, 20 sectors, 100% taxonomy coverage.
- Relevant regression: 174 PASS / 1 SKIP.
- Production runtime not mutated.

## 2026-10-08 — PR #942 S8 second cutover validator rollback/fix

- Corrected component-compatible cutover reached runtime overlay and natural validation successfully through four controlled cycles.
- Runtime hash parity was 10/10 PASS before natural validation.
- Natural Unified BS A/B and Signal Dev A/B all PASS.
- Post-cutover acceptance failed on the validator's first assertion because it expected the wrong Sonar request model name.
- Canonical source defines `SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1@1.0.0`; the validator incorrectly expected `SPOT_V4_SONAR_CANONICAL_GENERATION_REQUEST_V1`.
- Auto-rollback restored source parity 10/10, both PAPER timers active, bridge state absent; no partial deployment remained.
- Validator corrected and strengthened to assert model+schema identities for request, generation, entry, qualification, target/exit, READY, and Signal Dev.
- Request WAIT telemetry now derives from `counts.states[WAIT_*]` per the actual request snapshot contract.
- Corrected cutover script syntax and acceptance Python compile PASS.
- Runtime deployment remains pending; LIVE-order change remains NO.

## 2026-10-08 — Capital Rotation V2 C2 OI reservoir adapter

- Added research-only SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1@1.0.0.
- Rewired Capital Rotation OI evidence directly from existing bounded SPOT_V4_MAJOR_MOVER_CONTEXT_V1 derivatives output instead of using Major-Mover Precursor as the OI source owner.
- Capital Rotation Live Context advances 1.5.0 -> 1.6.0; scoring schema remains 1.3.0 because weights/thresholds/formulas are unchanged.
- Adapter exposes oi_delta_1h_pct, oi_delta_8h_pct, oi_delta_24h_pct, oi_since_base_pct, open_interest_value, explicit derivatives availability, and admission provenance.
- OI reservoir preserves the existing 15/20/30/35 percent weighted available-component formula; OI impulse remains oi_delta_1h_pct only.
- Explicit contract: OI_RESERVOIR != OI_IMPULSE.
- Spot-only/futures-unavailable symbols remain eligible with UNAVAILABLE_FUTURES and null OI scores; no zero fill and no exclusion.
- OI freshness reuses the existing 900-second stale-live boundary. Missing/stale/future evidence is null and there is no Precursor OI fallback.
- Bounded C1 cohort dry-run produced 6/6 OI adapter rows AVAILABLE. Same-process causal A/B changed one research state (KSM PRE_HYPER_WATCH -> ROTATION_WATCH) while downstream counts stayed identical.
- Full integration dry-run remained 390 candidates, 20 sectors, 100% taxonomy coverage and no trading authority.
- Relevant regression: 145 PASS / 1 SKIP.
- No new Binance OI fetcher and no production runtime mutation.

## 2026-10-08 — PR #942 S8 first cutover safe-abort / guard correction

- PR #942 merged at `0e964f822a0e43780b243b5b06d51778a0139f5d`.
- Exact merge-SHA predeploy regression: 295 PASS / 0 FAIL.
- First root cutover aborted before runtime overlay because `origin/main` advanced to unrelated commits.
- Post-abort runtime verification: Unified BS/PAPER timers active, source provenance unchanged, Sonar bridge state absent; no partial activation.
- All 10 PR #942 runtime target blobs are identical between merge SHA and the advanced main.
- Current-main compatibility regression also passed 295 / 0.
- Cutover guard corrected from strict `origin/main == DEPLOY_SHA` to: reviewed merge SHA must be an ancestor of current main **and** all 10 target component blobs must remain identical.
- Any target-component drift still fails closed.
- Runtime deployment remains pending; LIVE-order change remains NO.

## 2026-10-08 — Capital Rotation V2 C1 derivatives admission reuse

- Extended SPOT_V4_MAJOR_MOVER_CONTEXT_V1 from schema 1.0.0 to 1.1.0.
- Reused the existing bounded Major-Mover derivatives collector for Capital Rotation promoted candidates; no second derivatives scanner was created.
- Major-Mover Context now reads the prior-cycle Capital Rotation research snapshot with a 900-second freshness gate.
- Eligible Capital Rotation states are IGNITION_READY, HYPER_ARMED, SECOND_LEG_WATCH, and PRE_HYPER_WATCH, preserving existing canonical candidate ordering.
- At most half of the 6-symbol Major-Mover budget, capped at 3 slots, is reserved for fresh Capital Rotation promoted candidates; remaining slots preserve native Sonar/Micro selection.
- Missing/stale/future Capital Rotation input falls back to the previous native selector exactly.
- Snapshot now records selected_symbol_sources and derivatives_admission provenance, including prior-cycle semantics and explicit full_universe_derivatives_scan=false.
- Bounded VPS dry-run selected ARK/KSM/BIGTIME from Capital Rotation plus CFG/CVX/W from native Sonar/Micro; all 6 returned derivatives AVAILABLE with zero fetch errors.
- Regression: 154 PASS / 1 SKIP.
- No score/state threshold change and no READY/PAPER/Telegram/BE/live-order mutation; production runtime not mutated.

## 2026-10-08 — PR #942 Session 7 affected + broad regression / governance

- Reconciled PR #942 onto current main before S7; Capital Rotation B3 changes were preserved.
- Official Binance Spot docs were rechecked: `POST /api/v3/order` remains signed TRADE authority and exchange filters remain external execution authority; PR #942 does not change exchange execution semantics.
- Affected S2-S6 regression: 192/192 PASS using an existing pytest environment without installing packages.
- Broad cross-contract regression: 69/69 PASS across #865 entry-quality replay/closeout, #875/#916 MEDIUM/SWING, lane target-exit, READY authority, Telegram dryrun, and Sonar generation timing.
- Signal Dev manual regression harness: 24/24 PASS.
- Telegram BF-style contract: 10/10 PASS.
- Total executed S7 assertions/tests: 295 PASS / 0 failed.
- PR #916 replay source-hash drift was isolated to the two PR #942-modified source files; MEDIUM/SWING cases, FAST #865 controls, and required outcomes were behaviorally identical. Frozen provenance hashes were refreshed only.
- Changed Python compile PASS; MEDIUM/SWING owner source hashes equal to main; direct order/Telegram writer scan PASS; Signal Dev remains sole PAPER owner.
- No new dependency was installed. Suites requiring unavailable pandas/numpy are explicitly recorded as dependency-blocked and not claimed PASS.
- Future leakage 0, duplicate Generation 0, duplicate PAPER identity 0, retroactive READY 0, stale READY rebind 0, LIVE-order change NO.
- No runtime deployment/restart in S7.

## 2026-10-08 — PR #942 Session 6 causal replay / conversion fixtures

- Added an executable S6 causal replay covering the Sonar request producer through Generation, Entry Policy, Final Qualification, Target/Exit, Canonical READY and FAST PAPER admission.
- Replay uses no post-selection MFE/MAE as entry input; future leakage count is zero.
- SAND/MANA/ENJ/MINA/AXS repair classes are reachable through the canonical chain when current exact identity and all existing gates pass.
- MANA source-clock skew waits at the request producer until Unified Opportunity exposes the same FAST Strength episode, then may mint a fresh Generation; symbol-only binding remains forbidden.
- Actual frozen SEB5 HEMI remains PAPER-suppressed on SONAR_DECISION_MISSING.
- Actual frozen SEB5 MOVR remains safely suppressed; its old READY cannot rearm against the newer FAST Strength episode.
- ALGO WAIT_RECLAIM remains suppressed.
- COTI/PENDLE/PYTH/GRT/ACT remain forensic outcome controls only; historical MFE/MAE is not promoted into decision evidence.
- Current natural KAVA WAIT_RECLAIM and ORDI WAIT_RETEST remain non-entryable; no actionable current natural case existed in the inspected runtime snapshot, so none was synthesized.
- No-dependency SentinelX S6 replay: 9/9 PASS; duplicate Generation/PAPER identity 0; runtime deployment NO.

## 2026-10-08 — PR #942 Session 5 Signal Dev exact Sonar-lineage admission candidate

- Phase 7 now preserves Sonar generation lineage (schema 1.4.0 -> 1.5.0) without using it for Target/Exit decisions.
- Canonical READY schema advances 2.6.0 -> 2.7.0 and freezes exact Sonar lineage only for generations sourced from `SONAR_ACTIONABLE_CANONICAL_BRIDGE`.
- FAST Strength-First admission schema advances 1.3.0 -> 1.4.0 and validates current Sonar/FAST-strength evidence against frozen READY lineage before PAPER admission.
- Same decision is `EXACT_DECISION`; a newer actionable decision may supersede only inside the same frozen FAST Strength episode.
- Current WAIT/non-actionable, stale decision, episode mismatch, and missing lineage fail closed with explicit S5 reason codes.
- A later FAST Strength episode cannot rebind an old READY; it requires a fresh generation/plan.
- Legacy/non-Sonar FAST keeps V2 admission semantics; MEDIUM/SWING unchanged.
- Signal Dev remains the only PAPER writer. No READY/Telegram/BE/LIVE-order authority is granted to Sonar.
- Python compile PASS; no-dependency SentinelX selected regression 13/13 PASS.
- No runtime deployment in S5.

## 2026-10-08 — PR #942 Session 4 Phase-5/6 Sonar lineage continuity candidate

- Reconciled PR #942 onto latest main before Session 4; the branch was cleanly ahead of main with no missing base commits at the S4 start point.
- Phase 5 Entry Policy schema advances 1.5.0 -> 1.6.0 and carries Sonar generation provenance from the exact Phase-4 generation.
- Phase 6 Final Qualification schema advances 1.10.0 -> 1.11.0 and preserves that provenance only as non-authoritative lineage.
- `sonar_lineage_decision_authority=NONE` and `sonar_lineage_used_for_qualification=false`; Sonar does not set Qualification PASS.
- Existing #865 resistance, execution-readiness, momentum/flow, anti-chase, invalidation, Lane and owner gates remain authoritative.
- No-dependency SentinelX selected regression: 9/9 PASS after Python compile PASS.
- No runtime deployment; READY/PAPER/Telegram/BE/LIVE-order authority unchanged.

## 2026-10-07 — PR #942 Session 3 Phase-4 Sonar Generation consumer candidate

- Added an optional request consumer to `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1` (schema 1.4.0 -> 1.5.0) for exact `GENERATION_REQUEST_READY` records from the request-only Sonar bridge.
- Consumption is bound to the current `opportunity_id + FAST Strength episode`; symbol-only rebinding is forbidden.
- Same request is idempotent; a different current actionable Sonar episode may mint a fresh Generation identity under the same opportunity while freezing current Phase-3 geometry.
- Existing Phase-4 geometry, WAIT_RETEST, fresh-5m requalification, 15m reset and anti-chase rules remain authoritative; Sonar cannot manufacture entry/SL/TP or bypass them.
- Focused SentinelX assertion harness: PASS across exact provenance, idempotency, fresh-episode supersession, anti-chase, current-opportunity binding, stale-request handling and terminal requalification.
- Python compile PASS; host system Python has no pytest package, so full repository regression is not claimed in this session.
- No runtime deployment and no READY/PAPER/Telegram/BE/LIVE-order mutation.
- PR branch reconciled onto current main before further Session-4 work.

## 2026-10-08 — Capital Rotation V2 B4 base / re-accumulation adapter

- Added research-only SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1@1.0.0.
- Replaced the empty Major-Mover base path in Capital Rotation with a minimal adapter over existing Fast Qualification support-retest/15M/micro-HL evidence plus Unified Sonar reacceleration context.
- Capital Rotation Live Context advances 1.4.0 -> 1.5.0; Capital Rotation Scoring advances 1.2.0 -> 1.3.0.
- Base validity is tri-state: accepted active/unmitigated support retest + 15M acceptance + micro higher-low = true; explicit accepted retest that fails current structure = false; no accepted retest = null.
- base_timestamp uses accepted-retest last_touch_at only; origin_at is never substituted as confirmation time.
- Reacceleration/second-leg context can classify a confirmed base or watch state but cannot manufacture a base.
- Breakout origin is explicitly not promoted to base in B4.
- Base freshness reuses the existing 900-second STALE_LIVE boundary. Missing/stale/future base evidence remains null with no Major-Mover fallback.
- Frozen same-input VPS A/B: base score coverage 0 -> 4 live rows / 3 eligible candidates; state shift only TIAUSDT LAGGARD_WEAK -> ROTATION_WATCH; downstream counts unchanged and TIA remained WAIT_RECLAIM.
- Broad regression: 154 PASS / 1 SKIP.
- Decision authority NONE; READY/PAPER/Telegram/BE/live-order authority unchanged; production runtime not mutated.

## 2026-10-08 — Capital Rotation V2 B3 Spot room / resistance authority adapter

- Added research-only SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1@1.0.0.
- Rewired Capital Rotation room evidence from the currently empty Major-Mover room proxy to existing Fast Qualification / Spot SNR evidence.
- Capital Rotation Live Context advances 1.3.0 -> 1.4.0; Capital Rotation Scoring advances 1.1.0 -> 1.2.0.
- Reuses nearest_resistance_room_pct, nearest_resistance zone, fast_resistance_authority, fast_resistance_gate_pass, and target_feasibility; no new room detector or Binance request.
- Exact nearest_supply is preserved from SNR. major_htf_supply is emitted only when that same nearest resistance is 4H-or-higher; otherwise it remains null.
- Room freshness reuses the existing 900-second STALE_LIVE boundary. Missing/stale/future room evidence remains null with no Major-Mover fallback.
- Existing room score scaling is preserved: finite room is normalized against the existing 20% research scale; explicit mature-resistance hard block scores 0 and emits the existing INSIDE_MAJOR_SUPPLY penalty; explicit open-room/no-resistance can score 100.
- move_consumed_pct remains owned by Capital Rotation Sector Map and is now exposed in scored candidate output; it is not relabeled as resistance room.
- Frozen same-input VPS A/B: room score coverage 0 -> 6 live rows / 4 eligible candidates; state counts and downstream counts unchanged; 2 exact 4H major_htf_supply rows existed, one inside the eligible candidate universe.
- Broad regression: 142 PASS / 1 SKIP.
- Decision authority NONE; READY/PAPER/Telegram/BE/live-order authority unchanged; production runtime not mutated.

## 2026-10-08 — Capital Rotation V2 B2 structure adapter activation

- Activated the B1 research-only structure adapter as the sole Capital Rotation structure-trigger evidence owner.
- Removed the production research path legacy structure heuristic based on Unified Sonar BREAKOUT_HOLD, Major-Mover IGNITION state, and trigger proximity.
- Capital Rotation Live Context advances 1.2.0 -> 1.3.0; Capital Rotation Scoring advances 1.0.0 -> 1.1.0.
- Structure score is fail-closed: accepted structure = 100; explicit failed breakout/reclaim = 0 plus penalty; incomplete/non-accepted structure = null.
- Structure evidence older than the existing 900-second STALE_LIVE boundary, future-dated, or missing remains null.
- trigger_accepted remains tri-state through scoring; null is no longer coerced to false.
- Existing FAILED_BREAKOUT/FAILED_RECLAIM state override now reports the actual failure type.
- Shadow runner now builds and persists structure_adapter.json before live-context scoring.
- Current VPS bounded dry-run: 390 candidates, 6 structure adapter rows, 2 accepted, 2 explicit false, 2 null; 1 research IGNITION_READY; downstream action counts unchanged.
- Broad regression: 132 PASS / 1 SKIP.
- READY/PAPER/Telegram/BE/live-order authority remains unchanged; production runtime not mutated by this source PR.

## 2026-10-08 — Capital Rotation V2 B1 Fast Qualification structure adapter

- Added research-only SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1@1.0.0.
- Reuses existing SPOT_V4_SONAR_FAST_QUALIFICATION_V1 structure evidence instead of creating a second 1H/15M/5M structure engine.
- Maps breakout/reclaim/retest/failure evidence into the Capital Rotation B1 contract while preserving explicit nulls for unavailable evidence.
- Explicit FAILED_BREAKOUT is sourced from Unified Sonar decay evidence; it is not inferred from generic structure weakness.
- trigger_price and trigger_distance_pct are populated only from explicit upstream trigger fields; price_at_decision is never relabeled as a trigger level.
- trigger_accepted is fail-closed and requires 1H setup pass + 15M acceptance + 5M execution pass + breakout/reclaim event, with no explicit failed breakout/reclaim.
- Current VPS read-only dry-run: 6 Fast Qualification rows, 0 trigger accepted, 4 explicit false, 2 explicit null due missing matching Sonar failure evidence; trigger-price coverage remains 0/6.
- Regression: 113 PASS / 1 SKIP.
- No Capital Rotation live-context/scoring/state wiring in B1; activation remains B2.
- Decision authority NONE; no READY/PAPER/Telegram/BE/live-order mutation and no production runtime mutation.

## 2026-10-08 — Capital Rotation V2 A3 multi-horizon RS projection

- Extended the existing causal market-context source instead of creating a second RS collector.
- SPOT_V4_CAUSAL_MARKET_CONTEXT_V1 advances 1.2.0 -> 1.3.0; SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 advances 1.6.0 -> 1.7.0; Capital Rotation live context advances 1.1.0 -> 1.2.0.
- The existing 15M Binance kline request is widened from 60 to 120 bars so the same collector can derive causal 24H return; request count and endpoint are unchanged.
- Existing 5M history now also provides previous-4H return, enabling causal 4H RS slope without another request.
- Capital Rotation now exposes research-only RS 15M/1H/4H/24H plus RS slope 15M/1H/4H while preserving 1H RS as the only existing Live RS scoring input.
- Missing projection fields remain explicit null; no synthetic fallback and no Futures runtime dependency.
- Full Capital Rotation + Causal/Unified Market Context regression: 106 PASS / 1 SKIP.
- Decision authority NONE; no READY/PAPER/Telegram/BE/live-order authority change.
- Production runtime is not mutated by this source PR.

## 2026-10-08 — Capital Rotation V2 A2 causal Live RS adapter

- Rewired Capital Rotation Live RS to reuse SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 instead of the sparse Unified Attention Sonar RS path.
- Capital Rotation live-context schema advances 1.0.0 -> 1.1.0 and emits raw 1H RS plus field-level source provenance.
- The adapter rejects source rows that are stale beyond the existing 900-second stale-live boundary, future-dated, causally unverified, or have invalid/future coin/BTC closed-bar cutoffs.
- Missing RS remains explicit null; no zero fill, rank proxy, 24H proxy, duplicate calculator, or Futures runtime dependency is introduced.
- Frozen same-input VPS parity check: old Sonar RS coverage 0 -> A2 live-context RS coverage 73; bounded full-shadow dry-run exposed RS on 72/390 eligible candidates.
- Full Capital Rotation + Unified Market Context regression: 97 PASS / 1 SKIP; downstream action counts remained unchanged in the bounded dry-run.
- Decision authority NONE; execution effect NONE; no READY/PAPER/Telegram/BE/live-order authority change.
- Production runtime is not mutated by this source PR; runtime adoption remains Git-first after merge.

## 2026-10-08 — Capital Rotation V2 A1 Live RS source-path audit

- Completed Session 01 / A1 from PR #965 without production/runtime mutation.
- Runtime audit confirmed Capital Rotation Live RS coverage was 1/390 candidates; median IGNITION component coverage was 45%, with 378/390 candidates below 50%.
- Root cause: current Capital Rotation Live RS depends on Unified Attention Sonar `features.rs_1h_vs_btc_pct`, while that field is only populated through nested Fresh Rotation early-expansion evidence.
- Reuse decision: Unified/Causal Market Context is the existing Spot semantic owner for point-in-time RS 15M/1H/4H plus RS slope 15M/1H and closed-bar provenance.
- Futures remains semantic/parity reference only; no Futures runtime dependency or duplicate Spot RS calculator was introduced.
- Focused regression: 26/26 PASS.
- Decision authority NONE; execution effect NONE; no scoring/state/READY/PAPER/Telegram/BE/live-order mutation.

## 2026-10-07 — Capital Rotation Copy/Glossary production cutover complete

- Deployed exact SHA `348e8408265277aa4278ae1ffda20d27427aaafd` after the first attempt rolled back cleanly on an over-broad BE timer guard.
- Guard hotfix PR #964 classified the demo-only custom-signal intake by actual hard-block authority rather than name prefix.
- Exact cutover: 116 passed / 1 skipped, app parity PASS, presentation parity 52/52 PASS, shadow first cycle PASS, HTTP acceptance PASS.
- Live page serves Capital Rotation asset v6 with Copy All on Candidate Detail and Historical Replay plus the Arti Istilah modal.
- Live API remains decision_authority=NONE, execution_effect=NONE, and all READY/PAPER/Telegram/BE/LIVE mutation flags false.
- Existing PAPER scheduler reused; no new Capital Rotation scheduler created.

## 2026-10-07 — Capital Rotation cutover BE guard hotfix

- First Copy/Glossary production cutover aborted safely before app/presentation mutation because the deployment guard rejected the enabled demo-only custom-signal intake timer.
- Audited timer is demo-only and hard-blocked from live Spot/Futures orders, with PrivateNetwork=yes and AF_UNIX-only networking.
- Cutover now allows only that exact timer when all hard-block properties match; any other enabled bottrade-execute timer still aborts.
- Live host guard preflight: SAFE_DEMO_BE_GUARD=PASS, UNSAFE_BE_COUNT=0, LIVE_CAPABLE_BE_TIMERS_ENABLED=0.
- Regression after hotfix: 78/78 Capital Rotation tests PASS.
- No trading authority or runtime behavior change; deployment safety logic only.

## 2026-10-07 — Capital Rotation Copy All + glossary UI

- Added independent Copy All controls to Candidate Detail and Historical Replay.
- Copy payloads are human-readable structured text, not raw JSON.
- Added a Capital Rotation-specific Arti Istilah modal covering scores, states, evidence, replay terms, MFE/MAE, Canonical READY and authority boundaries.
- Copy buttons stay disabled until their source detail/replay exists; modal supports backdrop/Escape close and responsive layout.
- Capital Rotation asset cache-busters advance to v6.
- Cutover HTTP acceptance now requires Copy All, glossary modal, and human-readable copy builders.
- Validation: focused UI/deploy 15/15 PASS; broader Capital Rotation non-FastAPI regression 77/77 PASS.
- Presentation only; no scoring, taxonomy, READY/PAPER/Telegram/BE, or LIVE-order authority change.
## 2026-10-07 — READY starvation root env safety verified

- Operator root verification confirmed `PAPER_TRADING=true`, `LIVE_TRADING=false`, and `BLOCK_LIVE_ORDER=true`.
- This closes the final literal-env safety evidence gap from Session 8.
- Runtime source was not changed; deployed repair remains pinned to `bf9087f2cf2ade551f068e281afb580fdbfed131`.

## 2026-10-07 — Canonical READY starvation repair deployed

- Merged PR #955 at exact SHA `bf9087f2cf2ade551f068e281afb580fdbfed131`.
- Exact merged-SHA runtime-path gate: 186/186 PASS.
- Deployed only Final Qualification Evidence, Final Qualification, and Canonical READY modules at a verified inactive/dead Unified-BS boundary; Python compile and component source/runtime parity 3/3 PASS.
- First natural Unified-BS cycle succeeded with Evidence 1.6.0, Qualification 1.10.0, READY 2.6.0.
- Natural funnel: 6 verified evidence rows, 1 qualified row, 1 Target/Exit complete row, 2 current CANONICAL_READY rows (CITYUSDT and OGNUSDT).
- Safety: duplicate READY owner false, duplicate current READY identity/symbol 0, retroactive READY 0.
- Signal Dev remained PAPER_ONLY and fail-closed; CITY/OGN were not admitted because existing FAST gate reported SONAR_DECISION_MISSING.
- Runtime rollback bundle and receipt are stored under `research/sentinelx/deployments/SPOT_V4_READY_STARVATION_V1-bf9087f2-20261007T130402Z`.
- Legacy global SOURCE_GIT_SHA was intentionally not rewritten because the global app manifest is not full-tree parity with the component deployment; exact provenance is the merged SHA plus explicit 3/3 component hashes.
- No BE authority or LIVE-order change.

## 2026-10-07 — Capital Rotation candidate coin search

- Added a client-side coin search field to Top Rotation Candidates.
- Search is case-insensitive and accepts base ticker or full USDT symbol, e.g. ARB / arbusdt / CELR.
- Coin search composes with the existing State filter.
- No API, scoring, taxonomy, candidate ordering, or downstream decision logic changed.
- Added responsive styling and bumped Capital Rotation static assets to v5.
- HTTP deployment acceptance now verifies the search field and input listener.
- Targeted Capital Rotation UI/deploy regression: 23 PASS; full Capital Rotation regression: 75 PASS / 1 SKIP.

## 2026-10-07 — READY starvation Session 7 causal replay

- Added successor causal replay artifact binding the #865/#875/#916 frozen controls to the current Session-3..6 source without rewriting historical evidence.
- Replay required outcomes: 11/11 PASS; future leakage 0; healthy-control collapse 0; unexplained all-WAIT collapse false.
- ATOM healthy MEDIUM remains reachable; RLC/PHA WAITs remain preserved; NOM current-state resistance revalidation remains valid; ALICE fresh-generation lineage and LSK terminal-parent guards remain intact.
- #942 temporary merge is conflict-free; Sonar Generation Request tests 11/11 PASS. Signal-Dev fixture errors reproduce without #942 and remain baseline test-harness debt.
- Broad executable non-web Spot-V4 regression: 2943 PASS / 11 FAIL / 7 ERROR / 1 deselected; exact 11 FAIL + 7 ERROR reproduce on current main, so novel failures = 0.
- Reconciled replay/core suite after latest-main drift: 243 PASS / 1 historical exact-hash test deselected.
- Runtime remains undeployed; latest read-only READY owner reports duplicate_ready_owner=false and retroactive READY=0.

## 2026-10-07 — Phase 7/8 READY continuity hardening candidate

- Confirmed Phase-7 Target/Exit research evidence is non-authoritative; canonical fallback remains TP1 >= max(4%,2R), Binance tick-normalized, with default Lane ladder and FULL_TP1_V1.
- Fixed Phase-8 false-WAIT where Strategy/Profile research annotation mismatch was treated as canonical READY identity.
- Canonical READY schema advances 2.5.0 -> 2.6.0; hard parity remains qualification ID, symbol, side, canonical Lane, market context, admission identity and plan geometry.
- Corrected three stale Phase-7 regression fixtures that still expected pre-ladder target_count=1.
- Validation: Phase7/8 54/54 PASS; broad Phase5->8 candidate 207/207 PASS; current-main baseline 186 PASS / 3 stale-fixture FAIL.
- Runtime remains undeployed; no PAPER/Telegram/BE/LIVE mutation.

## 2026-10-07 — Core Qualification false-WAIT audit

- Re-audited every Phase-6 blocker after the Lane/Profile and exact-handoff repairs; no additional core false-WAIT was proven.
- Preserved #865 active-resistance, support-safe invalidation, 15M/5M execution-readiness and momentum/flow gates, plus #875/#916 MEDIUM/SWING thesis/timing controls.
- Confirmed Phase-6 room proxy remains annotation-only; minimum target feasibility stays owned by Phase 7 rather than a duplicate Phase-6 hard gate.
- Read-only candidate dry-run: 3 natural ENTRYABLE rows, all valid `WAIT_LANE_EVIDENCE` due no reviewable canonical Lane owner.
- Focused core regression: candidate 152/152 PASS; current-main baseline 142/142 PASS.
- No production-source behavior, threshold, READY/PAPER/Telegram/BE, or LIVE-order change in Session 5.

## 2026-10-07 — Exact Lane evidence phase-handoff hardening candidate

- Reconciled PR #955 onto current main `3571123242cd896b8aa80fe8af2c6b65f9168745`.
- Hardened Final Qualification so current Lane evidence must exactly match opportunity, generation, market context, entry-policy ID, symbol and side.
- Preserved generation-scoped Lane freeze semantics: `identity_source_market_context_id` may be older while the fresh evidence envelope must match the current market-context ID.
- Final Qualification schema advances from 1.9.0 to 1.10.0.
- Focused Evidence + Qualification regression: 74/74 PASS.
- Broader candidate: 196 PASS / 3 baseline failures; current-main baseline: 186 PASS / the same 3 failures; novel failures = 0.
- Natural runtime read-only audit found 0 handoff-binding mismatches in the current joined evidence snapshot.
- No runtime deployment, threshold change, READY/PAPER/Telegram/BE mutation, Target/Exit change, or LIVE-order change.

## 2026-10-07 — Canonical Lane / unpromoted Profile decoupling candidate

- Fixed a Phase-6 evidence authority regression where an unresolved research Profile could erase an already-resolved canonical FAST/MEDIUM/SWING Lane.
- Preserved fail-closed `NO_REVIEWABLE_MATCH`, owner conflict, stale/future identity, FAST Strength isolation, and MEDIUM/SWING native-HTF compatibility.
- Added `strategy_profile_status=RESOLVED_RESEARCH|UNRESOLVED_RESEARCH`; Strategy/Profile remain annotation-only and are not promoted.
- Evidence schema advances from 1.5.0 to 1.6.0.
- Focused regression: 69/69 PASS.
- Broader candidate: 191 PASS / 3 baseline failures; exact main baseline: 186 PASS / the same 3 failures; novel failures = 0.
- No runtime deployment, READY/PAPER/Telegram/BE mutation, threshold change, or LIVE-order change in this candidate.

## 2026-10-07 — Capital Rotation T10 taxonomy consumer binding

- Capital Rotation shadow no longer defaults to the legacy static sector taxonomy; it resolves the final runtime T10 primary taxonomy under research/spot_v4_global_taxonomy_v2/t10.
- Canonical paper sidecar and Capital Rotation first-cycle deploy path now pass the T10 taxonomy explicitly.
- Sector-map exhaustive status is now effective/fail-closed: a declared exhaustive taxonomy with any active unclassified symbol is treated as non-exhaustive and promotion-ineligible.
- Shadow/UI projections now expose declared/effective exhaustive state, invalidation-by-unclassified, coverage state, promotion eligibility, and block reason.
- Real integration dry-run against runtime T10: coverage 100%, effective exhaustive TRUE, promotion eligible TRUE, unclassified active 0, authority NONE.
- Validation: targeted 23 PASS; full Global Taxonomy + Capital Rotation 409 PASS / 1 SKIP.
- Canonical Data Contracts bumped to 2.6.10. No READY/PAPER/Telegram/BE/live-order authority added.

## 2026-10-07 — Batch 49 cutover acceptance fix

- Fixed Batch 49 runtime acceptance logic: AGPUBUSDT and CYPHBUSDT are canonical EXCLUSION proposals, not CLASSIFICATION proposals.
- Cutover now verifies 2 reviewed exclusions with TOKENIZED_SECURITY_NON_CRYPTO_ROTATION and 6 reviewed classifications explicitly.
- Strengthened Batch 49 deploy regression so exclusion/classification semantics are checked inside the exact-SHA cutover acceptance block.
- Runtime failure was fail-closed and auto-rolled back to 385/385 before this fix; no canonical/trading runtime mutation survived the failed attempt.
- Validation: targeted Batch49/50/T10 16 PASS; full Global Taxonomy + Capital Rotation 404 PASS / 1 SKIP.

## 2026-10-07 — Global Taxonomy V2 T10 final exhaustive gate

- Added the only final gate permitted to promote Global Taxonomy V2 to taxonomy_exhaustive=true.
- Real T10 gate PASS: active universe 405, classified 390, explicitly excluded 15, resolved 405, pending 0, audited rows 405, external anchors 1, T9 negative controls 5/5.
- T10 revalidates T1/T45/T6/T7/T8/T9, exact taxonomy version/hash continuity, no-double-count, provenance/confidence, historical no-lookahead, negative controls, and authority boundary before promotion.
- Source pre-T10 taxonomy SHA256 e346deef5411a1cd9c86930537433b50a587047ca23d7ea952901e4155e52262; final exhaustive taxonomy SHA256 3b7be0040540a23d4cfacbe383d82bc454225d41d239c370fe4590ecbac6b8f6.
- Added fail-closed maintenance: any new active symbol absent from the final audited registry immediately invalidates exhaustive status until canonical PRIMARY classification or explicit exclusion.
- Canonical Data Contracts bumped to 2.6.9 for the exhaustive taxonomy contract.
- Validation: T10 targeted 5 PASS; targeted T6/T7/T8/T9/T10 + Capital Rotation 47 PASS; full Global Taxonomy + Capital Rotation 404 PASS / 1 SKIP.
- taxonomy_exhaustive=true does not grant trading authority: decision_authority NONE, execution_effect NONE, runtime_mutation FALSE.
- No READY/PAPER/Telegram/BE/live-order/scheduler mutation. Runtime adoption remains a separate Git-first cutover.

## 2026-10-07 — Global Taxonomy V2 T9 negative controls

- Added T9 adversarial taxonomy controls gated by a passing T8 artifact and exact T8↔T9 taxonomy SHA match.
- Real negative controls 5/5 PASS: secondary-context poisoning has zero breadth effect; duplicate-primary injection is rejected; explicit-exclusion injection is rejected; cross-sector relabel changes sector metrics and is detected; pre-listing relabel has zero historical effect.
- Real controls used 406 history series from frozen T1 405 active symbols plus BTC external RS anchor.
- T9 remains research-only: taxonomy_exhaustive FALSE, decision_authority NONE, execution_effect NONE.
- Validation: T9 synthetic 3 PASS; targeted T6/T7/T8/T9 + Capital Rotation 42 PASS; full Global Taxonomy + Capital Rotation 399 PASS / 1 SKIP.
- No READY/PAPER/Telegram/BE/live-order/scheduler mutation. Next gate is T10 final exhaustive evaluation.

## 2026-10-07 — Global Taxonomy V2 T8 historical sector replay

- Added T8 historical sector replay audit using frozen T6 canonical PRIMARY-only taxonomy and causal Capital Rotation history.
- T8 explicitly labels taxonomy application as FROZEN_RETROSPECTIVE_CANONICAL_PRIMARY_ONLY and does not claim the October 2026 taxonomy was known historically.
- Corrected replay universe source to frozen T1 active universe: 405 active symbols plus BTC external RS anchor = 406 history series audited.
- Real history manifest audit: 1D 406/406 PASS, 1H 406/406 PASS, partition gaps 0, overlaps 0, missing manifests 0, missing partition files 0.
- Broad replay 2026-01-01 through 2026-10-05: 278/278 days PASS, historical unclassified max 0, market no-lookahead TRUE, future outcome read FALSE.
- Replay fingerprint 46f56ee986541c525edcf70dec4c6b8a12fb33a04ce294c59fad15f1521922e3; independent rerun produced the exact same fingerprint.
- Validation: T8 targeted 7 PASS; targeted T6/T7/Capital Rotation/T8 39 PASS; full Global Taxonomy + Capital Rotation 396 PASS / 1 SKIP.
- taxonomy_exhaustive remains false; next gate is T9 negative controls. No READY/PAPER/Telegram/BE/live-order/scheduler mutation.

## 2026-10-07 — Global Taxonomy V2 T7 confidence + provenance audit

- Added deterministic T7 confidence/provenance audit and CLI.
- Confidence grades are source-authority based: direct first-party technical sources HIGH; official project website/exchange/ecosystem sources MEDIUM; official social-only evidence LOW; unknown source types fail closed.
- Real 405-symbol audit: HIGH 277, MEDIUM 127, LOW 1; HIGH+MEDIUM 99.75308641975309%; LOW 0.24691358024691357%.
- Confidence coverage and provenance completeness are both 100%; provenance failures 0.
- DOGS remains LOW because its canonical evidence is official project social/community material; no metric-driven confidence inflation was applied.
- T3 evidence SHA256 values are recomputed and linked back to accepted evidence; legacy-review hashes, reviewer metadata, ETH policy override, and BTC external-anchor policy are also audited.
- BTC external anchor audits HIGH through canonical project policy; ETH policy override is explicitly provenance-audited.
- Validation: T7 targeted 14 PASS; full Capital Rotation + Global Taxonomy 389 PASS / 1 SKIP.
- taxonomy_exhaustive remains false pending T8 historical replay and T9 negative controls.
- No production runtime, READY, PAPER, Telegram, BE, live-order, or scheduler mutation.

## 2026-10-07 — Global Taxonomy V2 T6 breadth / no-double-count safeguards

- Added T6 canonical primary-only breadth adapter and preview CLI.
- Secondary sectors remain context-only and are never inserted into the breadth / leader-density denominator.
- Added fail-closed guards for excluded-symbol overlap, active/external anchor overlap, and duplicate primary membership.
- Sector-map coverage denominator now uses rotation-eligible active symbols rather than all active symbols when explicit exclusions are provided.
- Corrected non-exhaustive coverage state: zero unclassified + exhaustive=false now reports COMPLETE_COVERAGE_AUDIT_PENDING, not PARTIAL_EXPLICIT_UNCLASSIFIED.
- Real 405-symbol preview: 390 eligible/classified, 15 excluded, 0 unclassified, coverage 100%, primary double-count 0, 335 secondary context assignments with zero denominator effect.
- BTC_CORE remains empty in follower breadth because BTC is an external ANCHOR_ONLY RS benchmark.
- Validation: targeted 15 PASS; full Capital Rotation + Global Taxonomy 375 PASS / 1 SKIP.
- taxonomy_exhaustive remains false; decision authority NONE; execution effect NONE; runtime unchanged.

## 2026-10-07 — Global Taxonomy V2 T4/T5 canonical closure

- Reviewed the eight legacy-only taxonomy symbols from first-party evidence instead of copying legacy primary labels: GTC, KMNO, NIGHT, NIL, SENT, VTHO, WLD, ZAMA.
- Added a guarded one-time legacy canonical review path that only accepts active T1 LEGACY_CARRIED_FORWARD symbols with no T3 review; T3 overlaps, non-legacy rows, unknown sectors, OTHER, duplicates, and missing provenance fail closed.
- Final canonical preview: 390 classified + 15 explicitly excluded = 405/405 resolved; pending canonical review 0; universe-resolution coverage 100%; taxonomy-classification coverage 100%.
- BTC remains separate BTC_CORE / ANCHOR_ONLY RS benchmark; ETH remains L1_SMART_CONTRACT + STAKING_RESTAKING sector leader.
- taxonomy_confidence remains unassessed pending T7; taxonomy_exhaustive remains false pending T6-T9 validation.
- Validation: T45 targeted 8 PASS; full Capital Rotation + Global Taxonomy 367 PASS / 1 SKIP.
- Production runtime remains unchanged at 297/297; no READY/PAPER/Telegram/BE/LIVE/scheduler mutation.

## 2026-10-07 — Global Taxonomy V2 T4/T5 canonical foundation

- Added source-only T4/T5 canonical registry builder and canonical BTC/ETH anchor policy.
- Extended taxonomy framework with BTC_CORE and L1_SMART_CONTRACT; OTHER remains prohibited.
- BTC is represented as external MARKET_ANCHOR_RS_BENCHMARK / ANCHOR_ONLY because Capital Rotation memory intentionally excludes BTC follower rows and uses BTC as RS benchmark.
- ETH canonical semantics are L1_SMART_CONTRACT + STAKING_RESTAKING with MARKET_ANCHOR_SECTOR_LEADER role.
- Canonical preview from frozen T1 + all 397 T3 reviews: 382 classified, 15 explicitly excluded, 8 pending canonical review, 397 resolved / 405 = 98.0246913580247%.
- Eight legacy-only symbols remain fail-visible rather than copied into canonical taxonomy without review: GTC, KMNO, NIGHT, NIL, SENT, VTHO, WLD, ZAMA.
- taxonomy_confidence remains null / PENDING_T7_AUDIT; taxonomy_exhaustive remains false.
- Validation: targeted 22 PASS; full Capital Rotation + Global Taxonomy 363 PASS / 1 SKIP.
- Runtime production remains unchanged; decision authority NONE and execution effect NONE.

## 2026-10-07 — Global Taxonomy V2 final T2/T3 Batch 50 + cutover-chain repair

- Resolved final T1-pending symbols BIO, FTT, KAT, and YB.
- BIO maps to EXCHANGE_LAUNCHPAD_ECOSYSTEM; KAT to L1_L2_SCALING + DEFI + STAKING_RESTAKING; YB to DEFI; FTT is explicitly excluded as DEFUNCT_EXCHANGE_TOKEN_NO_ACTIVE_PROTOCOL.
- Source cumulative state reaches 397 T2 proposals / 397 T3 reviews with rejects 0, ambiguous 0, unreviewed 0.
- Frozen T1 PENDING_CLASSIFICATION set is fully covered: FINAL_PENDING_T2=0 and FINAL_PENDING_T3=0.
- Proposal-evidence coverage is 98.0246913580247% of active universe because 33 active symbols were already resolved outside the T1 pending set; this is not an unresolved gap.
- Repaired latent literal escaped-newline defects in exact-SHA cutover scripts Batch 43 through Batch 49; runtime was unaffected because production remains Batch 37.
- Added regression preventing literal escaped Python newline sequences in Batch 43–50 cutover acceptance blocks.
- Validation: targeted 19 PASS; full Capital Rotation + Global Taxonomy suite 359 PASS / 1 SKIP; Batch 43–50 bash syntax PASS.
- T2/T3 source research is complete; next phase is T4/T5 canonicalization and exhaustive audited coverage.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 49

- Added sourced taxonomy evidence for AGPUB, CYPHB, AT, A, GENIUS, GRAM, OPG, and CHIP.
- AGPUB/CYPHB are explicit tokenized-security exclusions; AT maps to ORACLE; A to L1; GENIUS to on-chain trading; GRAM preserves TON identity; OPG maps to AI infrastructure; CHIP maps to GPU-backed RWA/DeFi credit.
- Source cumulative preview: 393 T2 proposals / 393 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 97.03703703703704%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 353 PASS / 1 SKIP; bash syntax PASS.
- Batch 49 cutover is fail-closed on exact Batch 48 state 385/385; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 48

- Added sourced taxonomy evidence for 1000SATS, ACT, BARD, MEGA, XPL, ESP, ORDI, and ZKC.
- 1000SATS keeps SATS multiplier semantics; ACT remains MEME-only because AI-compute is not inferred from naming; ORDI is classified from direct BRC-20/Bitcoin evidence.
- Source cumulative preview: 385 T2 proposals / 385 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 95.06172839506173%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 348 PASS / 1 SKIP; bash syntax PASS.
- Batch 48 cutover is fail-closed on exact Batch 47 state 377/377; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 47

- Added sourced taxonomy evidence for 1000CAT, 1000CHEEMS, BANANAS31, MUBARAK, TST, GIGGLE, MARSCOIN, and BROCCOLI714.
- 1000CAT/1000CHEEMS retain underlying CAT/CHEEMS identity instead of treating Binance multiplier units as separate projects.
- Seven meme/community assets map to MEME_MEME_INFRA; Marscoin maps to PAYMENTS with L1_L2_SCALING secondary based on its independent PoW blockchain/currency design.
- Source cumulative preview: 377 T2 proposals / 377 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 93.08641975308643%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 343 PASS / 1 SKIP; bash syntax PASS.
- Batch 47 cutover is fail-closed on exact Batch 46 state 369/369; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 46

- Added official Binance bStocks eligibility evidence for ADBEB, AMCB, FWDIB, HPEB, PDDB, SHAZB, WENB, and ZMB.
- All eight are proposed/reviewed as TOKENIZED_SECURITY_NON_CRYPTO_ROTATION exclusions; none contribute to crypto sector breadth.
- Source cumulative preview: 369 T2 proposals / 369 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 91.11111111111111%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 338 PASS / 1 SKIP; bash syntax PASS.
- Batch 46 cutover is fail-closed on exact Batch 45 state 361/361; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 45

- Added first-party taxonomy evidence for NOM, OPN, ZBT, ROBO, RE, T, KGST, and U.
- NOM uses current Nomina identity; OPN uses current Opinion prediction-market identity; ROBO uses current Fabric Protocol identity.
- KGST and U are proposed/reviewed as explicit fiat-backed stablecoin exclusions so stable settlement assets cannot contaminate directional sector breadth.
- Source cumulative preview: 361 T2 proposals / 361 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 89.13580246913581%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 333 PASS / 1 SKIP; bash syntax PASS.
- Batch 45 cutover is fail-closed on exact Batch 44 state 353/353; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 44

- Added first-party taxonomy evidence for AVA, FF, G, HOLO, HYPER, C, EPIC, and USTC.
- EPIC uses its current official crypto-travel identity instead of stale historical sector framing.
- USTC is proposed/reviewed as an explicit exclusion: depegged historical fiat-denominated asset, not forced into a rotation sector.
- Source cumulative preview: 353 T2 proposals / 353 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 87.1604938271605%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 328 PASS / 1 SKIP; bash syntax PASS.
- Batch 44 cutover is fail-closed on exact Batch 43 state 345/345; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 43

- Added first-party taxonomy evidence for MIRA, MET, FORM, TURTLE, PEOPLE, TUT, ALLO, and LA.
- PEOPLE is explicitly proposed/reviewed as an exclusion because the official ConstitutionDAO project is wound down and no active protocol sector remains; no generic OTHER bucket is used.
- Source cumulative preview: 345 T2 proposals / 345 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 85.18518518518519%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 323 PASS / 1 SKIP; bash syntax PASS.
- Batch 43 cutover is fail-closed on exact Batch 42 state 337/337; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 42

- Added first-party taxonomy evidence for AI, BB, BANK, EDEN, BMT, WIF, PNUT, and NEIRO.
- Source cumulative preview: 337 T2 proposals / 337 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 83.20987654320989%; canonical classification remains null.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 318 PASS / 1 SKIP; bash syntax PASS.
- Batch 42 cutover is fail-closed on exact Batch 41 state 329/329; production remains Batch 37 at 297/297.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 41

- Added documented taxonomy evidence for HOME, F, STO, MMT, MITO, ADX, BEL, and PEPE.
- Expected source cumulative state: 329 T2 proposals / 329 T3 reviews; proposal-evidence coverage 81.23456790123457%.
- ADX uses current official heyAura identity rather than stale AdEx-only sector framing.
- Batch 41 cutover is fail-closed on exact Batch 40 runtime/source dependency 321/321; active production remains Batch 37 at 297/297.
- Capital Rotation / taxonomy authority remains research-only with no READY/PAPER/Telegram/BE/LIVE or scheduler mutation.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 40

- Added first-party evidence for BABY, TRUMP, ME, MEME, TURBO, LUNC, GUN, and 1MBABYDOGE.
- Source cumulative preview: 321 T2 proposals / 321 T3 reviews; rejects 0; ambiguous 0; unreviewed 0.
- Proposal-evidence coverage increases to 79.25925925925927%; canonical classification remains null.
- Batch 40 cutover is fail-closed on exact Batch 39 runtime/source dependency 313/313; active production remains Batch 37 at 297/297 because root privilege is unavailable.
- Validation: targeted 18 PASS; full Capital Rotation + Global Taxonomy suite 308 PASS / 1 SKIP; bash syntax PASS.
- No READY/PAPER/Telegram/BE/LIVE or scheduler authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 39

- Added first-party evidence for ARK, PROM, STRAX, HEI, TREE, DOLO, RARE, and NEXO.
- Proposed research sectors: ARK L1/L2 + Web3 Infra; PROM L1/L2 + Web3 Infra; STRAX L1/L2 + Web3 Infra + Staking/Restaking; HEI Interoperability + L1/L2 + Web3 Infra; TREE DeFi + Staking/Restaking; DOLO DeFi + DEX/Trading; RARE Social/Consumer; NEXO Exchange Ecosystem + Payments.
- All 8 symbols are present in frozen T1, still pending classification, and absent from active production T2 at preparation time.
- Source preview: 313 accepted evidence rows, 313 proposals, 0 rejects, 0 ambiguous, and 77.28395061728395% proposal-evidence coverage.
- T3 preview: 313 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Runtime remains Batch 37 at 297/297 because SentinelX root privilege is unavailable; Batch 39 is fail-closed on Batch 38 runtime state 305/305.
- Validation: targeted Batch 39 regression 19 PASS; full Capital Rotation + Global Taxonomy suite 303 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview 313/313 PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — FPI inactive-event Live filter production acceptance

- Deployed presentation SHA `d286801223f5b675e6860313fd2c7b71cc8a60ba`.
- Live Alert now projects Focused Position events only when their `focused_position_id` remains ACTIVE in the current Focused Position registry.
- Production acceptance: 0 active Focused positions, 0 Focused rows visible in Live, 17 historical events retained, 17 inactive events suppressed.
- Registry failure policy is fail-closed for Focused presentation only; independent Custom Signal rows are not coupled to this filter.
- Health, Focused Positions API, and Live/custom-signal feed returned HTTP 200; source/runtime parity 2/2 PASS; fresh-rotation-web active.
- No event-history deletion, BS/READY/PAPER/BE mutation, Telegram delivery change, or LIVE-order authority change.
- Receipt: `research/frix_ops/deployments/SPOT_V4_FPI_LIVE_ACTIVE_FILTER-d2868012-20261007T003936Z/deploy.receipt.txt`.

## 2026-10-07 — Focused Position inactive-event Live filter

- Fixed Live Alert accumulation of historical Focused Position events after the owning manual position was stopped.
- Focused event history remains durable; Live projection now filters by the current ACTIVE Focused Position registry.
- Added fail-closed Focused presentation when the registry is unavailable, without suppressing independent Custom Signal rows.
- Added audit metadata for stored events, suppressed inactive events, active position count, and filter status.
- No Focused observer logic, BS/READY/PAPER/BE, Telegram delivery, or LIVE-order authority changes.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 25

- Added official-source evidence for KAIA, BEAMX, SYN, XNO, TFUEL, POWR, GNO, and SXT.
- Proposed research sectors: KAIA L1/L2; BEAMX L1/L2 + Gaming; SYN Interoperability + DeFi; XNO Payments; TFUEL DePIN + AI/Data/Compute + Web3 Infra; POWR DePIN + Web3 Infra; GNO L1/L2 + Staking/Restaking; SXT AI/Data/Compute + Web3 Infra + L1/L2.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime preview: 201 accepted evidence rows, 201 proposals, 0 rejects, 0 ambiguous, and 49.629629629629626% proposal-evidence coverage.
- T3 preview: 201 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 25 cutover is fail-closed on exact Batch 24 runtime state 193/193 before mutation.
- Validation: targeted Batch 25 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 260 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- Count-boundary regression remains section-locked: previous 193/193, post 201/201.
- Candidates were selected from live T1-minus-T2 after Batch 24 runtime validation.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 24

- Added official-source evidence for POL, ZRO, XAI, SLP, STEEM, VELODROME, BNSOL, and QI.
- Proposed research sectors: POL L1/L2 + Web3 Infra; ZRO Interoperability + Web3 Infra; XAI Gaming + L1/L2; SLP Gaming; STEEM Social/Consumer + L1/L2; VELODROME DEX + DeFi; BNSOL Staking/Restaking + DeFi; QI DeFi + Staking/Restaking.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime preview: 193 accepted evidence rows, 193 proposals, 0 rejects, 0 ambiguous, and 47.654320987654316% proposal-evidence coverage.
- T3 preview: 193 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 24 cutover is fail-closed on exact Batch 23 runtime state 185/185 before mutation.
- Validation: targeted Batch 24 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 256 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- Count-boundary regression remains section-locked: previous 185/185, post 193/193.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 23

- Added official-source evidence for GLMR, XTZ, XRP, UNI, STG, TAO, LUNA, and SUN.
- Proposed research sectors: GLMR L1/L2 + Interoperability; XTZ L1/L2; XRP Payments; UNI DEX + DeFi; STG Interoperability + DeFi; TAO AI/Data/Compute; LUNA L1/L2; SUN DEX + DeFi.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- A stale pre-Batch22 unresolved candidate set was detected before regression/PR and replaced; no runtime mutation occurred from the stale draft.
- Runtime preview: 185 accepted evidence rows, 185 proposals, 0 rejects, 0 ambiguous, and 45.67901234567901% proposal-evidence coverage.
- T3 preview: 185 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 23 cutover is fail-closed on exact Batch 22 runtime state 177/177 before mutation.
- Validation: targeted Batch 23 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 252 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- Count-boundary regression remains section-locked: previous 177/177, post 185/185.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 22

- Added official-source evidence for SOL, DYM, SCR, SAGA, RENDER, NMR, QKC, and DOGE.
- Proposed research sectors: SOL L1/L2; DYM L1/L2 + Web3 Infra; SCR L1/L2; SAGA L1/L2 + Web3 Infra; RENDER DePIN + AI/Data/Compute; NMR AI/Data/Compute; QKC L1/L2 + Web3 Infra; DOGE Payments + Meme/Meme Infra.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime preview: 177 accepted evidence rows, 177 proposals, 0 rejects, 0 ambiguous, and 43.7037037037037% proposal-evidence coverage.
- T3 preview: 177 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 22 cutover is fail-closed on exact Batch 21 runtime state 169/169 before mutation.
- Validation: targeted Batch 22 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 248 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- Count-boundary regression remains section-locked: previous 169/169, post 177/177.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 21

- Added official-source evidence for AAVE, FIDA, TRB, UMA, ORCA, RAY, KAITO, and WOO.
- Proposed research sectors: AAVE DeFi; FIDA Web3 Infra; TRB Oracle; UMA Oracle + DeFi; ORCA/RAY/WOO DEX + DeFi; KAITO AI/Data/Compute + Web3 Infra.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime preview: 169 accepted evidence rows, 169 proposals, 0 rejects, 0 ambiguous, and 41.7283950617284% proposal-evidence coverage.
- T3 preview: 169 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 21 cutover is fail-closed on exact Batch 20 runtime state 161/161 before mutation.
- Validation: targeted Batch 21 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 244 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- Fixed a pre-merge count-boundary transform defect found during audit: previous lock 161/161 and post-batch acceptance 169/169 are now section-locked by regression tests.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 20

- Added official-source evidence for AUDIO, BAT, CYBER, DUSK, HOT, PHA, REQ, and RIF.
- Proposed research sectors: AUDIO Social/Consumer; BAT Social/Consumer + Payments; CYBER L1/L2 + Social/Consumer + AI/Data/Compute; DUSK Privacy + RWA + L1/L2; HOT DePIN + Web3 Infra; PHA DePIN + AI/Data/Compute + Privacy; REQ Payments + Web3 Infra; RIF BTC Ecosystem + Web3 Infra + DeFi.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime preview: 161 accepted evidence rows, 161 proposals, 0 rejects, 0 ambiguous, 39.75308641975309% proposal-evidence coverage.
- T3 preview: 161 reviewed symbols, 0 rejects, 0 unreviewed proposals, 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 20 cutover is fail-closed on exact Batch 19 runtime state 153/153 before mutation.
- Validation: targeted Batch 20 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 240 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 19

- Added official-source evidence for DCR, FLUX, JASMY, MAGIC, RVN, WAXP, ZEN, and LPT.
- Proposed research sectors: DCR L1/L2; FLUX DePIN + Web3 Infra + AI/Data/Compute; JASMY Web3 Infra; MAGIC Gaming; RVN Web3 Infra + RWA; WAXP Gaming + Social/Consumer + Interoperability; ZEN Privacy + L1/L2; LPT DePIN + AI/Data/Compute + Web3 Infra.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime-based source preview: 153 accepted evidence rows, 153 proposals, 0 rejects, 0 ambiguous, and 37.77777777777778% proposal-evidence coverage.
- T3 preview: 153 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 19 cutover is fail-closed on exact Batch 18 runtime state 145/145 before mutation.
- Validation: targeted Batch 19 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 236 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 18

- Added official-source evidence for KSM, IOST, ONT, QTUM, SKL, XEC, MINA, and ROSE.
- Proposed research sectors: KSM Interoperability + L1/L2; IOST L1/L2 + RWA; ONT L1/L2 + Web3 Infra; QTUM L1/L2; SKL L1/L2 + Web3 Infra + Interoperability; XEC Payments + L1/L2; MINA L1/L2; ROSE Privacy + L1/L2.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime-based source preview: 145 accepted evidence rows, 145 proposals, 0 rejects, 0 ambiguous, and 35.80246913580247% proposal-evidence coverage.
- T3 preview: 145 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 18 cutover is fail-closed on exact Batch 17 runtime state 137/137 before mutation.
- Validation: targeted Batch 18 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 232 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Taker-flow continuous cycle natural runtime closeout

- Root activation installed and enabled `spot-v4-taker-flow-forward-cycle-v1.timer` from exact source SHA `aac790f7af4f5c4e38436ab9dca62410ee7b2ff7`.
- Runtime parity passed for the cycle script, service unit, and timer unit; timer is active/enabled and the oneshot service exits 0/SUCCESS.
- The first natural cycle demonstrated the expected asynchronous A2 lag with one `A2_EXACT_OUTCOME_MISSING`; the existing A2 owner then ingested that exact identity without any ownership change.
- The next natural 5-minute cycle completed cleanly with 215 causal snapshots, zero remaining missing identities, 215/215 exact evaluator joins, and zero exclusions.
- Final flow counts at acceptance: 81 BUY_AGGRESSION, 86 MIXED_UNCALIBRATED, 26 SELL_AGGRESSION, 6 TURNING_BUY_AGGRESSION, and 16 TURNING_SELL_AGGRESSION.
- Review gate remains unmet: TURNING_BUY has 5 mature-complete 6H rows versus 30 required; control has 176. Promotion remains unauthorized.
- Natural runtime receipt SHA256: `b3470c96764d1176c42786919d6fcb0cdfc1e9595ba66c18b936ebbdaaff16be`.
- The taker-flow collection-gap/continuous-cycle operational repair is closed; no READY/PAPER/Telegram/BE/LIVE authority changed.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 17

- Added official-source evidence for DOT, ONE, QNT, VET, NEO, ZIL, LSK, and MOVR.
- Proposed research sectors: DOT Interoperability + L1/L2; ONE L1/L2; QNT Interoperability + Web3 Infra; VET/NEO/ZIL/LSK/MOVR L1/L2.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime-based source preview: 137 accepted evidence rows, 137 proposals, 0 rejects, 0 ambiguous, and 33.827160493827165% proposal-evidence coverage.
- T3 preview: 137 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 17 cutover is fail-closed on exact Batch 16 runtime state 129/129 before mutation.
- Validation: targeted Batch 17 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 228 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Taker-flow continuous cycle manual runtime acceptance

- Manual runtime acceptance from exact merged SHA `aac790f7af4f5c4e38436ab9dca62410ee7b2ff7` passed.
- The cycle collected 3 new causal snapshots, taking the cohort from 211 to 214 rows with zero remaining missing identities.
- After the existing A2 fast-path ingested one missing exact outcome, evaluator coverage reached 214/214 with zero exclusions.
- Final flow counts: 81 BUY_AGGRESSION, 85 MIXED_UNCALIBRATED, 26 SELL_AGGRESSION, 6 TURNING_BUY_AGGRESSION, 16 TURNING_SELL_AGGRESSION.
- Review gate remains unmet: TURNING_BUY has 5 mature-complete 6H rows versus 30 required; control has 176. No promotion is authorized.
- Source unit/timer validation and targeted CI passed, but SentinelX sudo policy denied installation under `/etc/systemd/system`; automatic systemd activation remains pending root.
- Manual runtime receipt SHA256: `e35f10dbd168b776ae2dc2ca018c108530551634a42d7ced298e70d22e67c5fd`.

## 2026-10-07 — Taker-flow continuous forward cycle V1

- Closed the historical taker-flow collection gap: incremental backfill advanced causal snapshots from 2 to 211 with zero collection errors and zero remaining missing identities at the checkpoint.
- Final evaluator joined all 211 causal rows exactly; 181 rows were 6H mature-complete.
- Flow states: 79 BUY_AGGRESSION, 84 MIXED_UNCALIBRATED, 26 SELL_AGGRESSION, 6 TURNING_BUY_AGGRESSION, 16 TURNING_SELL_AGGRESSION.
- Primary review arm remains insufficient: TURNING_BUY has 5 mature-complete 6H rows versus the frozen 30-row minimum; control has 176. No promotion is authorized.
- Added `SPOT_V4_TAKER_FLOW_FORWARD_CYCLE_V1@1.0.0`: one bounded 5-minute research timer runs incremental causal collection followed by evaluation.
- Existing hourly A2 scheduler remains the sole market-path outcome owner; the continuous cycle does not duplicate A2 ingestion.
- Cycle bounds: max 20 new READY anchors, 180-second collector budget, 20% CPU quota, 256 MB memory cap, nonblocking overlap lock.
- No READY/PAPER/Telegram/BE/LIVE authority change.

## 2026-10-07 — Taker-flow incremental causal collector V1

- Runtime audit found 208 Canonical READY rows after the taker-flow activation watermark but only 2 Causal Snapshot V1.1 / evaluator rows; the cohort was under-collected rather than merely immature.
- Added opt-in incremental causal collection with activation cutoff, exact identity preservation, already-collected exclusion, same-signal identity-drift fail-closed behavior, selection order, and bounded runtime support.
- Existing validated snapshots are preserved and successful missing snapshots are merged atomically; snapshot schema remains `SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0`.
- Added collector metadata `SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_COLLECTOR_V1@1.0.0` and collector-specific regression coverage.
- Latest Binance Spot kline contract and Library `SOP-ANALISIS-CRYPTO-v2.1.md` were rechecked; no new endpoint or canonical flow authority is introduced.
- No scheduler, READY/PAPER/Telegram/BE/LIVE mutation or threshold promotion is included in this source tranche.

## 2026-10-07 — Global Taxonomy V2 evidence/review Batch 16

- Added official-source evidence for APT, AR, NEAR, OSMO, RLC, RUNE, TRX, and XLM.
- Proposed research sectors: APT L1/L2; AR Storage + Web3 Infra; NEAR L1/L2; OSMO DEX + DeFi; RLC DePIN + AI/Data/Compute + Web3 Infra; RUNE DEX + Interoperability + DeFi; TRX L1/L2 + Payments; XLM Payments + L1/L2.
- All 8 symbols are present in frozen T1 and absent from production T2 at preparation time.
- Runtime-based source preview: 129 accepted evidence rows, 129 proposals, 0 rejects, 0 ambiguous, and 31.851851851851855% proposal-evidence coverage.
- T3 preview: 129 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 16 cutover is fail-closed on exact Batch 15 runtime state 121/121 before mutation.
- Validation: targeted Batch 16 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 224 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-07 — Global Taxonomy V2 Batch 15 final safety label fix

- Corrected the Batch 15 cutover FINAL SAFETY label from `BATCH=14` to `BATCH=15`.
- Added a regression assertion that Batch 15 cutover contains two `echo "BATCH=15"` labels and no `echo "BATCH=14"`.
- Runtime T2/T3 state, proposal/review counts, canonical registry, READY, PAPER, Telegram, BE, and LIVE behavior are unchanged.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 15

- Added official-source evidence for ARB, OP, AIXBT, ARKM, ENA, BONK, CATI, and ACE.
- Proposed research sectors: ARB L1/L2; OP L1/L2 + Web3 Infra; AIXBT AI/Data/Compute; ARKM AI/Data/Compute + Web3 Infra; ENA DeFi; BONK Meme + Social/Consumer; CATI Gaming + Social/Consumer; ACE L1/L2 + Gaming + Social/Consumer.
- JUP was explicitly excluded from this batch candidate set because JUPUSDT is not present in the frozen 405-symbol T1 active universe.
- Runtime-based source preview: 121 accepted evidence rows, 121 proposals, 0 rejects, 0 ambiguous, and 29.876543209876544% proposal-evidence coverage.
- T3 preview: 121 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 15 cutover is fail-closed on exact Batch 14 runtime state 113/113 before mutation.
- Validation: targeted Batch 15 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 220 PASS / 1 SKIP; cutover bash syntax PASS; runtime source preview PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 14

- Added official-source evidence for CFG, CGPT, CHR, CTSI, C98, BTTC, DGB, and GRT.
- Proposed research sectors: CFG RWA; CGPT AI/Data/Compute + Web3 Infra; CHR Web3 Infra; CTSI L1/L2 + Web3 Infra; C98 DeFi; BTTC L1/L2 + Interoperability; DGB Payments + L1/L2; GRT Web3 Infra.
- Runtime-based source preview: 113 accepted evidence rows, 113 proposals, 0 rejects, 0 ambiguous, and 27.901234567901234% proposal-evidence coverage.
- T3 preview: 113 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null; no T1/T4/T5 mutation occurs.
- Batch 14 cutover is fail-closed on exact Batch 13 runtime state 105/105 before mutation.
- Validation: targeted Batch 14 regression 17 PASS; full Capital Rotation + Global Taxonomy suite 216 PASS / 1 SKIP; cutover bash syntax PASS; runtime-based source preview PASS.
- BTC/ETH are deliberately deferred from this proposal batch because the current framework does not yet expose the newer BTC_CORE / L1_SMART_CONTRACT anchor semantics from the handoff.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 13

- Added official-source evidence for AERO, HBAR, IOTA, LTC, DASH, HIVE, BNT, and BCH.
- Proposed research sectors: AERO/BNT DEX + DeFi; HBAR/IOTA L1/L2; LTC/BCH Payments; DASH Payments + Privacy; HIVE Social/Consumer + L1/L2.
- Source-cumulative T2 now previews 105 accepted evidence rows, 105 proposals, 0 rejects, 0 ambiguous, and 25.925925925925924% proposal-evidence coverage.
- T3 previews 105 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- The 25% milestone is research-only: canonical resolution remains 8.148148148148149%, canonical classification remains null, and no T1 mutation occurs.
- Added a fail-closed Batch 12 dependency lock: Batch 13 cutover requires production T2/T3 to be exactly 97/97 before any mutation.
- Validation: targeted Batch 13 regression 17 PASS; source-cumulative preview PASS; full Capital Rotation + Batch 13 suite 212 PASS / 1 SKIP; cutover bash syntax PASS.
- At preparation time production remained Batch 11 (89/89), so Batch 13 runtime cutover is correctly blocked until Batch 12 is applied.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 12

- Added official-source evidence for HYPE, LINEA, METIS, MANTA, EUL, MORPHO, CETUS, and ETC.
- Proposed research sectors: HYPE DEX/Trading/Perps + L1/L2; LINEA/METIS/ETC L1/L2; MANTA L1/L2 + Privacy; EUL/MORPHO DeFi; CETUS DEX + DeFi.
- Starting from deployed Batch 11, T2 now previews 97 accepted evidence rows, 97 proposals, 0 rejects, 0 ambiguous, and 23.950617283950617% proposal-evidence coverage.
- T3 previews 97 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 12 regression 17 PASS; runtime preview PASS; full Capital Rotation + Batch 12 suite 208 PASS / 1 SKIP; cutover bash syntax PASS.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 11

- Added official-source evidence for MAV, AEVO, YFI, LISTA, ARPA, RSR, PIXEL, and ALICE.
- Proposed research sectors: MAV DEX + DeFi; AEVO DEX/Derivatives + L1/L2; YFI DeFi; LISTA DeFi + Staking; ARPA Infrastructure; RSR DeFi + Staking; PIXEL Gaming; ALICE Gaming + Social/Consumer.
- Starting from Batch 10, T2 now previews 89 accepted evidence rows, 89 proposals, 0 rejects, 0 ambiguous, and 21.975308641975307% proposal-evidence coverage.
- T3 previews 89 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 11 regression 17 PASS; runtime preview PASS; full Capital Rotation + Batch 11 suite 204 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 10

- Added official-source evidence for DIA, BICO, SUPER, RPL, SUSHI, CKB, JOE, and SPELL.
- Proposed research sectors: DIA Oracle; BICO Infrastructure; SUPER Gaming + AI/Data/Compute + DeFi; RPL Staking; SUSHI/JOE DEX + DeFi; CKB L1/L2; SPELL DeFi + Staking.
- Starting from Batch 09, T2 now previews 81 accepted evidence rows, 81 proposals, 0 rejects, 0 ambiguous, reaching exactly 20.0% proposal-evidence coverage of the frozen 405-symbol active universe.
- T3 previews 81 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- The 20% milestone is research-only: canonical resolution remains 8.148148148148149%, canonical classification remains null, and no T1 mutation occurs.
- Validation: targeted Batch 10 regression 17 PASS; runtime preview PASS; full Capital Rotation + Batch 10 suite 200 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 09

- Added official-source evidence for STRK, ZK, MASK, YGG, ILV, ENJ, RONIN, and ALT.
- Proposed research sectors: STRK/ZK L1-L2 scaling; MASK Social/Consumer + Privacy; YGG AI/Data/Compute + Gaming; ILV Gaming; ENJ/RONIN Gaming + L1/L2; ALT L1/L2 + Infrastructure.
- YGG uses its current 2026 official positioning around AI/human-feedback/data evaluation rather than historical gaming-only classification.
- Starting from Batch 08, T2 now previews 73 accepted evidence rows, 73 proposals, 0 rejects, 0 ambiguous, and 18.02469135802469% proposal-evidence coverage.
- T3 previews 73 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 09 regression 17 PASS; runtime preview PASS; full Capital Rotation + Batch 09 suite 196 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 08

- Added official-source evidence for ONDO, POLYX, COTI, ACH, ZRX, DODO, XVS, and ID.
- Proposed research sectors: ONDO/POLYX RWA; COTI Privacy + L1/L2; ACH Payments; ZRX/DODO DEX + DeFi; XVS DeFi + Staking; ID Infrastructure + Social/Consumer.
- Starting from Batch 07, T2 now previews 65 accepted evidence rows, 65 proposals, 0 rejects, 0 ambiguous, and 16.049382716049383% proposal-evidence coverage.
- T3 previews 65 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 08 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 08 suite 192 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 07

- Added official-source evidence for AXL, ANKR, GLM, CVX, GNS, INJ, KNC, and LQTY.
- Proposed research sectors: AXL Interoperability; ANKR Infrastructure; GLM AI/Data/Compute; CVX DeFi + Staking; GNS DEX/Perps + DeFi; INJ L1/L2 + DEX/Perps; KNC DEX/Perps + DeFi; LQTY DeFi.
- Starting from Batch 06, T2 now previews 57 accepted evidence rows, 57 proposals, 0 rejects, 0 ambiguous, and 14.074074074074074% proposal-evidence coverage.
- T3 previews 57 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 07 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 07 suite 185 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 06

- Added official-source evidence for API3, BAND, CELR, 1INCH, COW, JTO, ETHFI, and IOTX.
- Proposed research sectors: API3/BAND Oracle; CELR Interoperability + L1/L2; 1INCH/COW DEX + DeFi; JTO Staking; ETHFI Staking + DeFi; IOTX DePIN + L1/L2.
- Starting from Batch 05, T2 now previews 49 accepted evidence rows, 49 proposals, 0 rejects, 0 ambiguous, and 12.098765432098766% proposal-evidence coverage.
- T3 previews 49 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 06 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 06 suite 178 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — FastAPI lifespan migration V1 production closeout

- Exact-SHA production cutover succeeded at 11938a12ccb51c7bf0016b6d041530f945fd418e.
- Removed deprecated FastAPI on_event startup/shutdown wiring from production and activated lifespan context management.
- Root acceptance passed: natural Focused observer cycle, WOF-4 demand continuity, HTTP health, zero FastAPI deprecation warning, and 52/52 runtime-source parity.
- Independent post-cutover verification confirmed fresh-rotation-web active/success, canonical timers unchanged, MI inactive/disabled, and BE timers disabled.
- READY/PAPER/canonical Telegram/BE/LIVE authority remained unchanged.
- FastAPI on_event deprecation maintenance debt is now resolved.

## 2026-10-06 — FastAPI lifespan migration V1

- Replaced deprecated FastAPI @app.on_event startup/shutdown wiring for the Focused observer with an async lifespan context manager.
- Preserved the existing observer start/stop functions, thread idempotency, stop event, join timeout, WOF-4 demand writer and WOF-5/WOF-6 semantics.
- Added lifecycle regression for single startup, guaranteed cleanup, duplicate-start protection and shutdown join.
- Added exact-SHA cutover helper with natural post-restart observer/demand acceptance and zero-deprecation-warning gate.
- Real Uvicorn startup/health/SIGTERM/shutdown acceptance passed with FASTAPI_ON_EVENT_DEPRECATION_WARNING=0.
- Relevant Focused/WOF-6/lifespan regression: 172/172 PASS with no prior FastAPI on_event warnings.
- No trading authority, scheduler, collector, BE/LIVE, or Python dependency change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 05

- Added official-source evidence for FET, THETA, ICP, ENS, CHZ, MANA, SAND, and APE.
- Proposed research sectors: FET AI/Data/Compute; THETA AI/Data/Compute + DePIN; ICP/ENS Infrastructure; CHZ Social/Consumer + L1/L2; MANA Gaming + Social/Consumer; SAND Gaming; APE Gaming + Social/Consumer.
- Starting from Batch 04, T2 now previews 41 accepted evidence rows, 41 proposals, 0 rejects, 0 ambiguous, and 10.123456790123457% proposal-evidence coverage.
- T3 previews 41 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 05 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 05 suite 171 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 04

- Added official-source evidence for GMX, SNX, PENDLE, PYTH, IMX, STX, ZEC, and SSV.
- Proposed research sectors: GMX DEX/Perps + DeFi; SNX DEX/Perps; PENDLE DeFi; PYTH Oracle; IMX Gaming + L1/L2; STX BTC Ecosystem + L1/L2; ZEC Privacy + Payments; SSV Staking + Infrastructure.
- Starting from Batch 03, T2 now previews 33 accepted evidence rows, 33 proposals, 0 rejects, 0 ambiguous, and 8.148148148148149% proposal-evidence coverage.
- T3 previews 33 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; the matching percentage is coincidental because the 33 reviewed pending symbols are separate from the 33 legacy T1 classifications. Canonical classification remains null and no T1 mutation occurs.
- Batch 04 cutover fixes inherited batch section labels and adds exact cumulative 33-row acceptance checks to prevent partial merges from passing.
- Validation: targeted Batch 04 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 04 suite 164 PASS / 1 SKIP.
- Validation: targeted Batch 05 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 05 suite 171 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — WOF-6 Focused WATCH_ONLY production closeout

- Exact-SHA production cutover succeeded at f6e56065bfb8d35ff87b3a2492cb9cc547f27202 after the prior safe rollback attempt.
- Final receipt: PASS_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER with 52/52 runtime-source parity.
- Natural observer cycle, WOF-4 demand contract, WOF-5 event-store contract and HTTP/UI acceptance all passed.
- Four strict legacy false WATCH stale rows were removed after backup; holder event semantics were preserved.
- Unified BS / Signal Dev / Custom Signal timers remained active/enabled; MI stayed inactive/disabled; BE timers remained disabled.
- READY/PAPER/canonical Telegram/BE/LIVE authority remained unchanged.
- FastAPI on_event deprecation warning is recorded as separate maintenance debt and is not part of WOF-6 acceptance.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 03

- Added official-source evidence for TIA, ATOM, AXS, GALA, CAKE, CRV, COMP, and LDO.
- Proposed research sectors: TIA Infrastructure/Web3 Infra; ATOM Interoperability; AXS/GALA Gaming; CAKE/CRV DEX + DeFi; COMP DeFi; LDO Staking/Restaking.
- Starting from Batch 02, T2 now previews 25 accepted evidence rows, 25 proposals, 0 rejects, 0 ambiguous, and 6.172839506172839% proposal-evidence coverage.
- T3 previews 25 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 03 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 03 suite 157 PASS / 1 SKIP.
- Validation: targeted Batch 05 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 05 suite 171 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — WOF-6 stop-state polling hotfix after safe rollback

- Root attempt at exact SHA 720c9c0e261ad1d99fe4214f9fa9fc7dc4e0cc14 passed provenance/regression/stage/release gates but stopped safely at Step 7 and auto-rolled back to d51134543f40412f78ae17d17d005283f91a7573.
- Replaced the one-shot fresh-rotation-web inactive assertion with bounded ActiveState polling and explicit timeout diagnostics.
- SERVICE_STOPPED is now armed before systemctl stop so rollback can reliably restore service availability if stop handling fails.
- Legacy WATCH event migration logic, exact-SHA parity, WOF-4/WOF-5 runtime gates, READY/PAPER/Telegram/BE/LIVE safety boundaries remain unchanged.
- Retry validation: WOF-6 contract 11/11 PASS; full Focused + WOF-6 regression 163/163 PASS.
- Production remains on the pre-WOF-6 presentation until a new merged exact-SHA retry succeeds.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 02

- Added official-source evidence for SUI, SEI, KAVA, FLOW, DYDX, EIGEN, FIL, and LINK.
- Proposed research sectors: SUI L1; SEI L1 + Trading/Perps; KAVA L1 + Interoperability; FLOW L1 + Social/Consumer; DYDX Trading/Perps + L1; EIGEN Restaking; FIL Storage; LINK Oracle.
- Starting from Batch 01, T2 now previews 17 accepted evidence rows, 17 proposals, 0 rejects, 0 ambiguous, and 4.197530864197531% proposal-evidence coverage.
- T3 previews 17 reviewed symbols, 0 rejects, 0 unreviewed proposals, and 100% proposal-review coverage.
- Canonical resolution remains 8.148148148148149%; canonical classification remains null and no T1 mutation occurs.
- Validation: targeted Batch 02 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 02 suite 150 PASS / 1 SKIP.
- Validation: targeted Batch 05 regression 20 PASS; runtime preview PASS; full Capital Rotation + Batch 05 suite 171 PASS / 1 SKIP.
- No Web/Paper/systemd/scheduler or trading authority change.

## 2026-10-06 — WOF-6 exact-SHA production cutover preparation

- Added root-only exact-SHA WOF-6 cutover helper with Git provenance, immutable release parity, rollback, final Focused regression, natural observer acceptance and deployment receipt.
- WOF-6 deploy scope is limited to spot_v4_web changes from WOF-4 and WOF-5 relative to the current production presentation; no unrelated presentation commit is included.
- Added strict migration for legacy false WATCH-only FOCUSED_DATA_STALE rows identified by WATCH ONLY + null holder truth + WATCH_ONLY_HAS_NO_POSITION_TRUTH.
- Added runtime acceptance for SPOT_FOCUSED_POSITIONS / CURRENT_MONITORED demand output and separated WATCH material event taxonomy.
- Market Intelligence runtime remains intentionally unchanged; BE timers, READY, PAPER, canonical Telegram and LIVE order authority remain unchanged.
- Source validation: WOF-6 contract 9/9 PASS; full Focused + WOF-6 regression 161/161 PASS.
- Root cutover remains pending; WOF-6 is not complete until exact merged SHA receipt and post-deploy closeout are verified.

## 2026-10-06 — Global Taxonomy V2 evidence/review Batch 01

- Added the first bounded source-backed Global Taxonomy V2 evidence batch for ADA, ALGO, ASTR, AVAX, BNB, CELO, CFX, EGLD, and ETH using official project documentation.
- T2 preview: 9 evidence rows accepted, 0 rejected, 9 proposals, 0 ambiguous, proposal-evidence coverage 2.2222222222222223%; canonical resolution remains 8.148148148148149% and canonical classification remains null.
- Added Review Batch 01: all 9 non-ambiguous proposals accepted for research review only; T3 review coverage for the current proposal set is 100%, with canonical_write=false and taxonomy_confidence=null.
- Added deterministic idempotent merge helpers for evidence and review JSONL inputs.
- Added an exact-SHA research-only batch cutover that rebuilds T2/T3 together, preserves canonical coverage, stores batch provenance, and has rollback.
- Validation: Batch 01 targeted regression 22 PASS; full research preview PASS; full Capital Rotation + Batch 01 suite 143 PASS / 1 SKIP.
- No Capital Rotation scoring, canonical taxonomy mutation, READY, PAPER, Telegram, BE, LIVE, Web, or scheduler authority change.

## 2026-10-06 — Global Taxonomy V2 T3 review layer

- Added a review-only T3 layer for ambiguous and multi-sector T2 proposals.
- Review actions are explicit: ACCEPT_PROPOSAL, SELECT_PRIMARY, ACCEPT_EXCLUSION, REJECT_PROPOSAL, and NEED_MORE_EVIDENCE.
- Selected sectors/exclusions must already exist in T2 evidence; T3 cannot invent new classifications during review.
- Ambiguous proposals cannot use generic ACCEPT_PROPOSAL and require explicit reviewed selection.
- All accepted reviews remain canonical_write=false and taxonomy_confidence=null; T4/T5 remain responsible for canonical PRIMARY/SECONDARY and exclusion semantics.
- Current runtime baseline correctly emits 0 reviews because T2 currently has 0 proposals.
- Added a research-only exact-SHA cutover preserving review_input.jsonl with no Web/Paper/scheduler changes.
- Validation: T3 targeted regression 16 PASS, runtime preview PASS, and full Capital Rotation + T3 suite 134 PASS / 1 SKIP.
- No Capital Rotation scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or execution authority change.

## 2026-10-06 — WOF-5 WATCH_ONLY Live Alert and UI semantics

- Separated WATCH_ONLY material-event taxonomy from existing-holder FPI-8 events.
- WATCH_ONLY now emits only IGNITION READY, IGNITION ACTIVE, SETUP DEGRADED, and WATCH DATA STALE material events; WATCHING/SETUP BUILDING remain non-material.
- Stale compact observer transport no longer synthesizes holder-style FOCUSED_DATA_STALE for WATCH_ONLY; root UI renders WATCH ONLY · OBSERVER STALE instead.
- WATCH_ONLY compact UI now reflects WOF-3 state semantics and may display current price without creating P/L/MFE/MAE holder truth.
- Preserved ACTIVE_MANUAL_POSITION event behavior and all authority boundaries.
- Bumped browser asset cache-buster to wof5v1.
- Validation: targeted WOF-5 47/47 PASS; full Focused Position regression 152/152 PASS.

## 2026-10-06 — Global Taxonomy V2 T2 proposal evidence layer

- Added the Section 26.4 sector framework and a strict evidence schema for proposal-only taxonomy research.
- Added a T2 proposal engine that accepts explicit documented evidence and produces CLASSIFICATION, EXCLUSION, or AMBIGUOUS_REVIEW_REQUIRED proposals without mutating the canonical T1 registry.
- Generic OTHER, unknown sectors, ticker-name heuristics, price-behavior sector identity, and unsourced model guesses are prohibited.
- Conflicting primary-sector evidence or simultaneous classification/exclusion evidence is surfaced as ambiguous review rather than auto-resolved.
- Current runtime baseline has no evidence bundle rows, so T2 correctly emits 0 proposals and SOURCE_GAP=NO_EVIDENCE_BUNDLE_ROWS while canonical resolution remains 8.148148148148149% and canonical classification coverage remains null.
- Added a research-only exact-SHA cutover that preserves evidence_input.jsonl byte-for-byte and does not restart Web, touch Paper, or add a scheduler.
- Validation: T2 targeted regression 17 PASS; empty-evidence runtime preview PASS; full Capital Rotation + T2 suite 124 PASS / 1 SKIP.
- No Capital Rotation scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or execution authority change.

## 2026-10-06 — WOF-4 Focused → MI demand continuity

- Wired the existing registry-driven SPOT_V4_FOCUSED_POSITION_DEMAND_V1 writer into the Focused observer cycle.
- Active WATCH_ONLY and ACTIVE_MANUAL_POSITION symbols are exported as SPOT_FOCUSED_POSITIONS / CURRENT_MONITORED / priority 20 before per-symbol evidence evaluation.
- Demand therefore survives temporary evidence-adapter failure and remains independent of discovery ranking.
- Coordinated MI Dynamic Consumer Universe source wiring is implemented in Shingiwoo/market-intelligence; legacy standalone MI runtime remains disabled.
- No new collector, Binance endpoint, scheduler, READY/PAPER/Telegram/BE/LIVE mutation, or production cutover.

## 2026-10-06 — Global Taxonomy V2 T1 universe-resolution baseline

- Added the Global Taxonomy V2 schema and deterministic T1 registry builder for the current active universe.
- T1 freezes every active symbol as CLASSIFIED, EXCLUDED, or PENDING_CLASSIFICATION; unresolved symbols are never assigned to a generic OTHER bucket.
- Current runtime preview: 405 active, 33 legacy-classified, 0 explicitly excluded, 372 pending, universe-resolution coverage 8.148148148148149%.
- Canonical taxonomy-classification coverage remains null/PENDING_ELIGIBILITY_RESOLUTION until the eligible-rotation denominator is fully resolved.
- Legacy classifications carry forward with null V2 confidence and LEGACY_CARRIED_FORWARD review status; no confidence is fabricated.
- CLI emits latest.json, registry.jsonl, pending_review.jsonl, input provenance hashes, and a deterministic registry SHA256.
- Added an exact-SHA research-only T1 cutover with rollback; it does not restart Web/Paper, add a scheduler, or change trading authority.
- Validation: targeted T1 regression 18 PASS; full Capital Rotation + T1 suite 115 PASS / 1 SKIP.
- No Capital Rotation scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or execution authority change.

## 2026-10-06 — Capital Rotation Historical Replay V2

- Split Historical Replay presentation into causal Snapshot T0 and independent Outcome After T0 evaluation sections.
- Replay scoring continues to read no future outcome; post-T0 outcomes are projected only from mature validation detection rows and are explicitly barred from feedback into score.
- Outcome panel exposes only produced fields: +5/+10/+20 hit/time, MFE72, MAE72, and validation entry price.
- Unsupported +3%, MFE 1H/6H/24H, and Top20/10/5 rank outcomes remain explicit unavailable rather than fabricated.
- Asset version bumped to v4 and root cutover predeploy regression includes Replay UI V2.
- Validation: targeted replay/UI regression 25 PASS, runtime preview PASS, full Capital Rotation regression 107 PASS / 1 SKIP.
- No READY, PAPER, Telegram, BE, LIVE, scheduler, or scoring authority change.

## 2026-10-06 — Capital Rotation Candidate Detail V2

- Reorganized Candidate Detail into Rotation Context, Live Confirmation, Structure, and Downstream Authority sections using existing producer fields only.
- Preserved null semantics: missing live metrics remain unavailable instead of becoming zero/down.
- Labeled historical `latest_close` as Memory Close with its source timestamp; the UI does not misrepresent it as current spot price.
- Added Sonar/Micro/Major-Mover states, context age, flow evidence, price persistence, structure evidence, and downstream hint where available.
- Fundamental Capital Attractor remains deferred until its evidence producer/contract exists.
- Validation: targeted Detail/UI regression 20 PASS / 1 SKIP, runtime preview PASS, full Capital Rotation regression 102 PASS / 1 SKIP.
- Root cutover predeploy testset now includes the Candidate Detail V2 regression.
- No scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or browser market-fetch authority change.

## 2026-10-06 — Capital Rotation cutover predeploy testset V2

- Expanded the exact-SHA Capital Rotation root cutover TEST_RELS to include deploy guard regression, UI Correctness V2 regression, and Infrastructure taxonomy regression.
- Expanded predeploy regression now passes 97 tests with 1 skip before any APP or presentation mutation.
- No scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or authority change.

## 2026-10-06 — Capital Rotation taxonomy V1.2 Infrastructure expansion

- Added the explicitly approved Infrastructure / Web3 Infra membership: QNT, GTC, ZRO, SYN, GRT, FLUX, VTHO, and AR.
- Current frozen-memory measurement moves classified active symbols from 25 to 33 of 405 and global taxonomy coverage from about 6.17% to about 8.15%.
- Taxonomy remains non-exhaustive; unclassified symbols stay explicit and promotion remains blocked by NON_EXHAUSTIVE_TAXONOMY. Validation: isolated shadow/UI preview PASS, targeted regression 15 PASS / 1 SKIP, full Capital Rotation regression 96 PASS / 1 SKIP.
- No other sector membership was invented. Multi-horizon breadth, ALT excess strength, and capital-flow state remain deferred until their causal metric/data contract is explicitly defined.
- No scoring authority, READY, PAPER, Telegram, BE, LIVE, scheduler, or browser market-fetch change.

## 2026-10-06 — Capital Rotation UI V2 asset regex hotfix

- Fixed the Capital Rotation root cutover asset-discovery regex; the prior pattern was double-escaped and returned an empty asset list during Step 11.
- Added an executable regression test that applies the exact regex to the current Capital Rotation HTML and requires both served v2 JS/CSS references to be discovered; regex runtime reproduction PASS and full Capital Rotation regression 93 PASS / 1 SKIP.
- The failed operator cutover auto-rolled back APP and presentation as designed; production stayed on the prior release.
- No scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or browser market-fetch authority change.

## 2026-10-06 — Capital Rotation UI Correctness V2 cutover acceptance fix

- Fixed the Capital Rotation root cutover HTTP acceptance so it no longer hard-codes the previous `capital-rotation.js?v=1` cache-buster.
- HTTP acceptance now discovers the served Capital Rotation JS/CSS asset references from the exact-SHA HTML, verifies both assets return HTTP 200, and checks the UI Correctness V2 contract (null-safe formatter, evidence coverage, and distinct member coverage).
- The failed root attempt auto-rolled back APP and presentation as designed; production remained on the previous release with Web, Unified BS, and Paper active and BE timers disabled.
- Preview reproduction of the corrected Step 11 passed against real shadow data with 25 candidates and authority NONE; full Capital Rotation regression is 92 PASS / 1 SKIP.
- No scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or browser market-fetch authority change.

## 2026-10-06 — Capital Rotation UI Correctness V2

- Fixed Capital Rotation presentation semantics so null/missing live evidence renders as unavailable instead of numeric zero or a bearish/down arrow.
- Added visible component evidence coverage for ROTATION_POTENTIAL and IGNITION_NOW using existing causal producer metadata, including missing-component tooltip detail.
- Separated sector member coverage from global taxonomy coverage; current live taxonomy remains partial at about 6.17%.
- Tightened the Top Rotation Candidates table and added consistent internal padding/alignment for Candidate Detail and Historical Replay.
- Validation: JS syntax PASS, 27 PASS / 1 SKIP targeted UI regression, 91 PASS / 1 SKIP full Capital Rotation regression, isolated real-runtime HTTP acceptance PASS, and null-vs-real-zero semantic check PASS.
- No scoring, READY, PAPER, Telegram, BE, LIVE, scheduler, or market-fetch authority change.

## 2026-10-06 — Spot V4 P0 entry-quality repair activated in canonical PAPER runtime

- Operator explicitly chose direct PAPER activation after S9 isolated forward preflight so integration/runtime errors become visible in the real canonical scheduler instead of remaining shadow-only.
- Deployed the 8 P0 source modules from exact Git SHA `bc1a1b3e6241fb1b59949bc994bb67fa19a6c3d0` as a versioned runtime overlay; source hash parity 8/8 PASS and runtime Python compile PASS.
- Runtime safety manifest remains `4.0.0-rc1.1-paper` with `live_order_enabled=false`; no BE/live-order implementation change.
- Manual Unified BS acceptance PASS with zero global errors, zero retroactive READY, and READY feed unchanged at 2423.
- Signal Dev PAPER acceptance PASS (`PASS_WITH_BLOCKED_ROWS`): 698 signals, 0 new admissions, 0 duplicate open symbols, 0 duplicate-owner reconciliation, 0 lifecycle errors, `execution_effect=PAPER_ONLY`, `live_order_change=false`.
- Custom Signal acceptance PASS with no file-count change or duplicate/replay evidence.
- First automatic Unified BS scheduler cycle completed successfully. Natural runtime controls included ADXUSDT FAST and MEMEUSDT MEDIUM as qualified candidates; ADAUSDT/SKYUSDT remained fail-closed on missing Lane evidence.
- Unified BS, Signal Dev PAPER and Custom Signal timers are active/enabled. Backup, rollback script and immutable deployment receipt were recorded.

## 2026-10-06 — P0 Spot V4 S9 merged forward-validation preflight

- PR #865 merged at exact SHA `9969c237326b4827dd7ad9bba9e00f576632f59c` using expected-head protection.
- Reran the S8 regression gate from the merged exact SHA: 329 pytest PASS, 13 known-main baseline deselects, 0 PR-unique failures, Signal Dev 24/24 PASS, Phase9C consumer 4/4 PASS.
- Ran one isolated non-live natural-snapshot preflight against 73 current Unified Opportunities and 4 Phase5 entryable candidates; production READY/PAPER/Telegram/BE/live-order state was not mutated.
- Merged Phase6 result: ADXUSDT MEDIUM remained qualified; MEMEUSDT, SCRUSDT and WINUSDT waited on attributable active resistance. No all-WAIT collapse, identity drift, or global pipeline error was observed.
- Forward validation remains `ACTIVE_COLLECTING` because the current natural snapshot did not contain a healthy FAST entryable control outside active/role-reversal resistance; runtime cutover remains blocked.
- Added durable S9 evidence and forward-validation handoff documentation.

## 2026-10-06 — P0 Spot V4 S8 production-readiness closeout

- Completed differential regression for PR #865 against exact current main `2e6124ca895cfecdd05fd8029d28528562cfd299`.
- Clean S8 gate: 324 pytest PASS with 13 exact-main baseline failures explicitly deselected; Signal Dev self-runner 24/24 PASS; Phase9C consumer self-runner 4/4 PASS; effective clean assertions 352 with zero PR-unique regression failures.
- All 13 deselected failures reproduce identically on current main and are existing repository debt, not PR #865 regressions.
- Runtime-Python import probe passes for all 8 changed source modules; static source-diff scan found no newly added order/network/Telegram action path; no scripts or systemd units changed.
- S7 causal evidence remains 23/23 future-leak free with source feature parity PASS.
- Final S8 decision: PR review/merge READY; canonical runtime cutover BLOCKED pending reviewed merged exact SHA, forward validation, exact-SHA staging/parity, deployment receipt, and existing Spot V4 cutover gates.
- Added durable S8 regression/readiness JSON and production-readiness closeout documentation with rollback/cutover checklist.
- Runtime remains unchanged at `851e6ed825f59e2dd470e81956a220a84fe9269d`.

## 2026-10-06 — P0 Spot V4 S7 full old-vs-new causal cohort replay

- Replayed BS#900000793–815 (23 signals) against the current S2–S6 policy head using public Binance historical closed klines plus frozen signal identity; no historical MFE/MAE/terminal outcome is read until after each policy decision is complete.
- Replay completed 23/23 with `FUTURE_LEAK_FREE=true` and source market/feature parity PASS.
- Admission-cut result: 5 remain READY, 18 become WAIT. Breakdown: 5 WAIT_ACTIVE_RESISTANCE, 9 WAIT_EXECUTION_READINESS, 2 WAIT_INVALIDATION_AUTHORITY, 2 WAIT_SUPPORT_SAFE_INVALIDATION.
- Estimated false-positive reduction: 16 historical INVALID/no-TP signals are blocked before admission. This is a forensic estimate, not a forward win-rate claim.
- RLC #806 is blocked persistently by S2 because SWING has no causal 1H/4H structural invalidation candidate; the old 5M stop can no longer own invalidation.
- NOM #812 remains READY at the original decision cut, then later revalidates to WAIT after a real 15M resistance rejection; historical MFE after admission was ~1.89% with no TP1, so it is retained as a bounded false-negative review rather than treated as a proven regression.
- WIN #809 historical execution terminal remains EXECUTION_REJECTED; repaired entry policy preempts it earlier on active resistance while the execution validator remains unchanged.
- ATOM #807 remains READY at both cuts and OPEN historically, serving as an anti-overfilter control.
- Added reproducible replay script, 23 compact source forensic files, JSON/CSV/Markdown cohort report, SHA256 manifest, and focused S7 regression tests.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE behavior remain unchanged; S7 is research/replay only and not deployed.

## 2026-10-06 — P0 Spot V4 S6 momentum / flow fresh-entry timing guard

- Added same-cut RS-slope telemetry to Unified Market Context using already-fetched Phase-2 candles; no per-symbol Binance request increase.
- Added closed-candle 5M/15M RSI14, MACD(12,26,9), histogram slope, 1H spot rVol versus prior 3H, and Binance Spot kline taker-buy ratio/persistence to Phase 3.
- Added `FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1`: two-timeframe cooling blocks fresh entry, convergent momentum+weak-flow+RS deterioration blocks, reload evidence can pass, and isolated/mixed warnings remain caution rather than hard WAIT.
- OI/funding are explicitly not hard gates in S6 because same-cut decision impulse is not yet available on this canonical path; historical reservoir cannot substitute for immediate confirmation.
- Frozen 23-signal summary-only classification: 14 MOMENTUM_FLOW_HEALTHY, 7 MIXED_CONFIRMATION_CAUTION, 2 WAIT_COOLING (RLC #806 and C98 #810). ATOM #807 OPEN remains caution/pass; NOM #812 remains healthy/pass.
- Canonical READY now persists the accepted `momentum_flow_gate` for immutable auditability.
- Validation: Phase2→Phase8 core/forensic 132/132 PASS; non-overlapping downstream Target/Exit runner/default-ladder regression 25/25 PASS with 3 known unrelated stale Target/Exit expectations deselected.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE behavior remain unchanged; S6 is Git-only pending S7 causal replay.

## 2026-10-06 — P0 Spot V4 S5 adaptive 15M/5M execution-readiness gate

- Added a causal structure-only timing gate that keeps 1H as setup authority, 15M as primary entry structure, and 5M as execution precision.
- Phase 3 now classifies NORMAL_RETEST, SHALLOW_ACCEPTANCE, REACCELERATION, or WAIT from closed 15M/5M structure and EMA13 acceptance only; momentum/flow inputs remain excluded for S6.
- Phase 6 now fails closed when execution evidence is missing/noncausal or when 15M/5M structure is not entry-ready.
- RLC #806 raw decision cut: 15M HH/HL but 5M LH/LL => WAIT_5M_BEARISH_STRUCTURE. PHA #803 => WAIT_15M_STRUCTURE_RESET. NOM #812 remains EXECUTION_READY_NORMAL_RETEST.
- Frozen 23-signal structure-only reclassification: 7 WAIT_15M_STRUCTURE_RESET, 5 WAIT_5M_BEARISH_STRUCTURE, 4 WAIT_5M_RECLAIM_OR_HL, 7 EXECUTION_READY_NORMAL_RETEST.
- Canonical READY now persists execution mode, active-resistance gate, and execution-readiness gate for immutable auditability.
- Validation: S5 core/forensic 85/85 PASS; Phase7/8 regression 41 PASS with 3 known unrelated stale Target/Exit expectations deselected; Phase7 runner/default-ladder 10/10 PASS.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE order behavior remain unchanged; S5 is Git-only pending later replay/regression sessions.

## 2026-10-06 — P0 Spot V4 S4 active-resistance entry gate

- Separated frozen generation-birth S/R used for stop safety from current admission-time S/R used for entry gating.
- Promoted current `inside_active_resistance` into canonical qualification behavior. Entries inside active resistance, including role-reversal resistance from broken support, now fail closed to WAIT.
- Latest-bar resistance touch/wick rejection below the zone waits for reclaim rather than being treated as breakout.
- Legitimate breakout acceptance remains possible only from causal role-reversal-support evidence: accepted retest/maturity or a shallow hold above the reversed level after a completed bar.
- RLC #806 raw causal replay: decision cut 0.5629 remains clear; later admission 0.5573 is inside 5M ROLE_REVERSAL resistance with room 0% and is blocked deterministically.
- Frozen 23-signal cohort contains 15 decision-time active-resistance conflicts; the new policy deterministically classifies them as WAIT unless causal accepted-breakout/reclaim evidence proves the exception during replay.
- Validation: S4 core/raw replay 77/77 PASS; downstream Phase7/8 regression 41 PASS with 3 known unrelated stale Target/Exit expectations deselected.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE order behavior remain unchanged; S4 is Git-only.

## 2026-10-06 — P0 Spot V4 S3 support-safe stop geometry

- Added causal S/R geometry to Phase 3 using the existing ATR-normalized support/resistance engine and its existing invalidation buffer policy; no arbitrary fixed stop percentage was introduced.
- Frozen S/R geometry is stored at generation birth and propagated through Entry Policy, preventing later market movement from widening or redefining the generation stop.
- Qualification now validates the Lane-selected structural stop against buffered support/resistance geometry. A shallow LONG stop is reselected to the existing buffered structural invalidation only when that timeframe is Lane-legal; otherwise the candidate fails closed to WAIT_SUPPORT_SAFE_INVALIDATION.
- RLC-like 0.5570 stop inside 0.55489–0.56438 support is no longer admissible under the same causal geometry. MEDIUM may use the existing 0.54956 buffered 15M invalidation when legal; SWING remains WAIT when the only buffered replacement is 15M.
- NOM-like structurally safe geometry remains unchanged.
- Validation: Phase3→Phase6 core 64/64 PASS; downstream Phase5→Phase8 regression 89 PASS / 3 known unrelated stale Target/Exit expectations deselected; Phase7 runner/default-ladder 10/10 PASS.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE order behavior remain unchanged; S3 is Git-only pending later replay/regression sessions.

## 2026-10-06 — P0 Spot V4 S2 lane-aware invalidation implementation

- Implemented lane-aware structural invalidation selection on PR #865 without runtime deployment.
- Phase 5 now exports explicit causal 5M generation and 15M thesis candidates; 5M is no longer implicitly the final structural stop.
- Phase 6 selects only Lane-legal causal anchors: FAST 5M/15M, MEDIUM 15M/1H, SWING 1H/4H; missing legal evidence fails closed with WAIT_INVALIDATION_AUTHORITY.
- Phase 7 computes RR/targets from selected structural risk rather than micro generation risk; Phase 8 persists invalidation owner/provenance in the immutable plan.
- Targeted S2 regression: 96 PASS across the changed Phase5→Phase8 path, plus 10/10 PASS for Phase7 runner/default-ladder fixtures updated to the new structural-risk contract.
- Three unrelated pre-existing Target/Exit expectation failures and one unrelated Canonical READY runner fixture issue were not changed.
- Runtime, scheduler, PAPER settlement, Telegram, BE and LIVE behavior remain unchanged pending later replay/regression sessions.

## 2026-10-06 — P0 Spot V4 entry-quality forensic S1 authority trace

- Refreshed PR #865 against current main and traced the active invalidation authority path from Unified Generation through Phase 5 Entry Policy, Phase 6 Qualification, Phase 7 Target/Exit, Phase 8 Canonical READY, and Signal Dev PAPER.
- Verified byte parity for the five authority-path source files between the refreshed Git branch and the active runtime snapshot.
- Confirmed the deterministic defect: Phase 5 freezes the 5M generation anchor as candidate invalidation before exact-generation Lane is available, while downstream canonical stages propagate it without lane-aware invalidation reselection.
- Added regression fixtures freezing the 23-signal BS#900000793–815 cohort, RLC #806 bad-entry fixture, WIN #809 execution-rejection control, and NOM #812 positive entry-quality control.
- Research/test/documentation only: no canonical behavior, READY, PAPER, Telegram, BE, LIVE order, runtime, or scheduler mutation.

## 2026-10-06 — Capital Rotation V1 cutover staging dependency fix

- Fixed the Capital Rotation root cutover predeploy regression to stage the complete exact-SHA Git tree instead of only Capital Rotation/test/web paths.
- The prior root attempt failed safely before APP or presentation mutation because pytest could not import shared Spot V4 dependencies (screener_v33.config, Major-Mover, and Sonar modules) from the partial stage.
- Added a regression guard requiring full exact-SHA staging; targeted source validation is 86 PASS / 1 SKIP.
- Trading authority remains unchanged: research/shadow only, no READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-06 — Capital Rotation V1 shadow backend activation

- Added Binance Spot Capital Rotation V1 as a research/shadow layer: resumable historical store, causal 4×30D memory, sector map, `ROTATION_POTENTIAL`, `IGNITION_NOW`, confidence/penalty state, causal replay, targeted fixture validation, and forward transition telemetry.
- Historical store covered 604 discovered USDT symbols on 1H+1D with 1,208/1,208 tasks PASS and zero task failures; missing pre-listing/delisted archive periods remain explicit provenance gaps rather than synthesized history.
- Primary replay covered 2026-01-01 through 2026-10-05 with no-lookahead PASS and no future-outcome feedback into scoring.
- Targeted research depth covered 19 named fixtures on 5M+15M; fixture results remain explicitly outcome-selected case studies and are not holdout evidence.
- Independent mature holdout remained not promotable: +5%/72h hit rate about 61%, +10% about 46%, +20% about 24%, with promotion blocked by non-exhaustive taxonomy, missing historical live-ignition Tier-B evidence, and insufficient forward-shadow history.
- Deployed the shadow backend at exact runtime source SHA `66dcdae53a985991277a5a367ebf66f4fad1022b`; runtime Capital Rotation app blobs were 16/16 parity and the existing Canonical Signal Dev Paper timer naturally refreshed transition telemetry.
- No new scheduler was added. READY, PAPER settlement, canonical Telegram, BE, and LIVE order authority remain unchanged; Capital Rotation has `DECISION_AUTHORITY=NONE` and `EXECUTION_EFFECT=NONE`.
- Capital Rotation UI/API code passed isolated HTTP acceptance against real shadow data, but production presentation cutover was intentionally not forced because SentinelX exposes the presentation release tree read-only.

## 2026-10-06 — Telegram lifecycle semantics VNext production closeout

- Closed production rollout for PR #835 at exact merge SHA `613481d775cc82382cacc448ae4098aa40b9bfe7`.
- Signal Dev runtime source/hash parity PASS with presentation model `CANONICAL_BS_SIGNAL_DEV_LIFECYCLE_SEMANTICS_V3`; natural cycle remained healthy with zero lifecycle errors.
- Custom Signal cut over to immutable release `613481d775cc82382cacc448ae4098aa40b9bfe7` with SHA-256 `61365378c08524beb0fd17aef5b69114a2c6a7fc7b779ef81b5e98c3f453505c`.
- Natural Custom Signal cycle confirmed SAGA TP2 and BIO TP3 edited their existing Telegram message IDs under `SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_SEMANTICS_V2`.
- Active-only migration preserved historical terminal cards and one-episode/one-message delivery.
- No BS/READY, entry/SL/TP, PAPER-settlement, BE, or LIVE-order behavior changed.
- Final status: `PASS_TELEGRAM_LIFECYCLE_SEMANTICS_PRODUCTION`.

## 2026-10-06 — WOF-3 WATCH_ONLY intelligence engine

- Added dedicated WATCH_ONLY shadow engine with the WOF-1 frozen states: WATCHING, SETUP_BUILDING, IGNITION_READY, IGNITION_ACTIVE, SETUP_DEGRADED, DATA_STALE.
- Uses causal closed-candle 1H/15M/5M structure/flow, RS, and internal Sonar; external intelligence and reservoir positioning remain secondary amplifiers only.
- IGNITION_READY/ACTIVE require RS plus internal Sonar confirmation; stale evidence fails closed to DATA_STALE.
- WATCH_ONLY continues to reject holder truth and never emits holder HOLD/PROTECT/EXIT/INVALID semantics.
- Existing ACTIVE_MANUAL_POSITION state engine remains unchanged; UI/event semantics remain deferred to WOF-5.
- No collector, scheduler, READY/PAPER/canonical Telegram/BE/LIVE authority change and no runtime cutover.

## 2026-10-06 — WOF-2 WATCH_ONLY evidence/live-price path

- Enabled WATCH_ONLY observer acquisition through the existing backend current-price provider; no new collector or browser exchange connection.
- Added explicit bounded WATCH evidence for current price, 5M/15M/1H candle-source status, Unified BS context status, and Unified Attention Sonar context.
- Compact API now consumes observer WATCH evidence while preserving return/MFE/MAE/giveback/P&L as non-applicable.
- Bumped focused evidence, compact observer, and detail schemas to 1.1.0 for the additive WATCH evidence contract.
- WOF-3 state intelligence remains intentionally not implemented; READY/PAPER/canonical Telegram/BE/LIVE are unchanged.
- Validation: 46/46 targeted WOF-2 tests and 124/124 Focused Position regression PASS.

## 2026-10-06 — WOF-1 WATCH_ONLY contract freeze

- Froze WATCH_ONLY as market/opportunity observation, explicitly not an existing-holder position.
- Added separate WATCH_ONLY state vocabulary: WATCHING, SETUP_BUILDING, IGNITION_READY, IGNITION_ACTIVE, SETUP_DEGRADED, DATA_STALE.
- Reserved watch-only material event names so later Live Alert work cannot reuse holder PROTECT/EXIT semantics.
- Preserved FPI advisory authority: NONE_CANONICAL, execution NONE, no READY/PAPER/Telegram/BE/LIVE mutation.
- Added contract tests and clarified the original FPI-0 holder-state freeze. No runtime cutover.

## 2026-10-05 — A2 chunked maturity natural timer acceptance

- Verified the active hourly timer executed A2 refresher 1.2.0 naturally with service exit 0/SUCCESS.
- Natural `CHUNKED_NONFINAL` cycle completed in 246.603732 seconds, below the unchanged 840-second internal guard and 900-second systemd timeout.
- Refreshed 12 new anchors plus 300 existing non-final rows, preserving 1,287 non-selected existing non-final rows and 498 final-7d rows; dataset advanced from 2,085 to 2,097 rows.
- Fetch errors and identity drift were zero and the persistent cursor advanced successfully.
- Timer remained active/enabled with unchanged cadence and exact runtime provenance `F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9`.
- Natural acceptance receipt SHA256: `bf9409e90aeaf41d354fea500ab60ada04264d7dbd3bb61422efc759b7679fd6`.
- The A2 chunked-maturity scaling tranche is operationally closed; no canonical trading authority changed.

## 2026-10-05 — FPI-8 production activation verified

- FPI-8 Focused Events → Live Alert is production active at exact runtime SHA `44369fef12d52da51b5fa26046e91b3d6cf751cb`.
- Exact-SHA cutover completed with 47/47 runtime source parity and first event-store baseline `event_count=0`.
- Independent runtime verification confirmed fresh focused observer state, Custom Signal schema 1.2.0, non-canonical/manual advisory authority, UI-only FPI events, BE timers disabled, and no browser Binance connection.
- READY, PAPER, canonical Telegram, BE, and LIVE order behavior remain unchanged.
- Added production closeout document with failed-attempt history, receipt provenance, runtime verification, and rollback boundary.

## 2026-10-05 — FPI-8 event-store cutover race repair

- Diagnosed failed FPI-8 cutover `7316f845...`: compact focused observer reached FRESH before the event projector finished its first event-store write, so acceptance checked `live_alert_events.json` too early and rolled back.
- Added bounded event-store readiness wait that validates the FPI-8 shadow authority contract before acceptance copies/validates the store.
- Reordered automatic and manual rollback to restart/kill the FPI-8 writer before restoring or removing event-store state, preventing post-cleanup recreation.
- Detects a pre-existing event store as orphan failed-cutover residue when the active presentation does not contain FPI-8; preserves a deployment backup and removes the residue before a new cutover.
- Targeted FPI regression: 47/47 PASS. Production remained on FPI-7 after the failed attempt.
## 2026-10-05 — FPI-8 deploy provenance guard V2

- Replaced the FPI-8 cutover requirement that deploy SHA must equal current `origin/main` with a stricter deployment-scope compatibility rule.
- Deploy SHA must remain an ancestor of current main; `spot_v4_web`, the FPI-8 cutover script, and the provenance helper must be byte-identical to current main.
- Docs/research-only main advancement can no longer create a false deployment block, while any Web/FPI runtime or cutover-provenance change still fails closed.
- Added deterministic provenance tests for exact-main PASS, ancestor/docs-only PASS, runtime-tree divergence FAIL, and cutover-script divergence FAIL.
- Two earlier FPI-8 attempts (`2ff69304...` and `c9fa4b22...`) stopped before cutover with `SOURCE_NOT_CURRENT_MAIN`; production remained on FPI-7 SHA `896042be...` and no event store was created.
## 2026-10-05 — A2 chunked maturity runtime acceptance

- Deployed A2 refresher 1.2.0 from exact Git SHA `c9fa4b224c8fd52da2a0dcc645d54afa3710afd9`; runtime hash parity and `py_compile` passed, and `F3_DEPLOY_SHA` provenance was updated.
- Manual default `CHUNKED_NONFINAL` cycle completed in 85 seconds: 4 new anchors + 300 existing non-final rows, 304 total selected.
- Preserved 1,324 non-selected existing non-final rows and 456 final-7d rows unchanged; dataset advanced from 2,080 to 2,084 rows.
- Fetch errors and identity drift were zero; persistent cursor publication passed.
- The existing systemd unit/timer cadence was not changed. Natural timer acceptance on refresher 1.2.0 remains pending.
- Runtime receipt SHA256: `5b87e883b2d7c0d957d3c700626cd99bc56a313f42ab9f5b759211d7f2e59000`.
- No canonical READY/PAPER/Telegram/BE/LIVE authority changed.

## 2026-10-05 — A2 chunked maturity refresh V1

- Advanced the A2 incremental refresher contract from 1.1.0 to 1.2.0; A2 outcome dataset schema remains 1.0.0.
- Replaced the regular all-non-final workset with a default `CHUNKED_NONFINAL` cycle: all new READY anchors plus up to 300 existing non-final rows.
- Added a persistent round-robin cursor keyed by `ready_at + signal_id`; cursor advances only after successful dataset publication.
- Preserves unselected non-final rows and final-7d rows unchanged; failed chunks preserve both dataset and cursor.
- Retained `NEW_ANCHORS_ONLY`; `--max-existing-refresh-rows 0` provides explicit manual full refresh.
- Exact branch validation: `py_compile` PASS and 8/8 A2/F3 tests PASS.
- No A2 outcome semantic change, no scheduler/cadence change, and no READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-05 — FPI-8 Focused Events → Live Alert source validated

- Added bounded SHADOW event projection for material Focused Position transitions only: SECOND IGNITION, PROTECT, EXIT WARN, EXIT, and DATA STALE.
- First observation is baseline-only; repeated same-state cycles are deduplicated; re-entry after leaving a material state may emit a new event.
- Added UI-only presentation union into the existing Live Alert / Signal Notifications feed with exact badge `FOCUSED POSITION · MANUAL` and Telegram status `UI ONLY`.
- Added stale-observer projection without a new scheduler or browser Binance connection.
- Added exact-SHA cutover helper with event-store baseline validation and event-store rollback as well as presentation rollback.
- FPI remains SHADOW-only with automatic promotion disabled; READY/PAPER/canonical Telegram/BE/LIVE behavior is unchanged.
- Five unrelated stale assertions are reproducible on clean baseline `4beceb8047cd1ea551ae12305821a82a2cad4e51` and are documented in the FPI-8 release note.

## 2026-10-05 — First post-watermark taker-flow exact join

- Deployed A2 incremental refresh schema 1.1.0 from exact Git SHA `2cd5db1048aafbecfda1f5b4f90ee91476316772`; runtime hash parity and `py_compile` passed.
- Ran one bounded `NEW_ANCHORS_ONLY` refresh: A2 grew from 2,023 to 2,080 rows in 17 seconds, adding 57 new exact anchors while preserving 1,567 existing non-final rows and 456 final-7d rows unchanged.
- Fetch errors and identity drift were both zero; the active hourly service remains on unchanged `FULL_NONFINAL` mode and no scheduler/service was added or restarted.
- Reran the taker-flow evaluator for the two genuine post-watermark causal rows (ESPUSDT and RSRUSDT): `A2_EXACT_OUTCOME_MISSING` cleared from 2 to 0 and `joined_row_count` became 2.
- Both rows remain partial/immature; review gate remains unmet and no promotion or canonical trading mutation occurred.
- Runtime acceptance receipt SHA256: `19687e500982c0e13f79a9a631ca1210de3b6c766e5cb191af919d51432b434c`.
- Separate remaining issue: the regular full non-final A2 refresh still needs a scaling repair because it can exceed the 840-second guard.

## 2026-10-05 — A2 new-anchor bounded refresh fast-path

- Added opt-in `--new-anchors-only` to the A2 incremental refresher after the regular full non-final refresh hit its 840-second timeout and preserved the prior dataset.
- In bounded mode, all existing A2 rows are preserved unchanged and only Canonical READY identities absent from A2 are fetched and appended using the unchanged A2 outcome definition.
- Added `refresh_mode`, `preserved_existing_nonfinal_rows`, and `selected_refresh_rows` observability.
- The existing hourly scheduler remains on the unchanged `FULL_NONFINAL` default; this does not claim to fix full-refresh scaling.
- Exact branch VPS validation: `py_compile` PASS and 6/6 A2/F3 deterministic tests PASS.
- No READY/PAPER/Telegram/BE/LIVE mutation and no new scheduler.

## 2026-10-05 — Spot taker-flow forward cohort runtime activation

- Deployed the validated taker-flow research chain from exact Git SHA `f756c15818df9d7a3aa53eea55951fd52dd7edf0` with 5/5 runtime hash parity and runtime `py_compile` PASS.
- Preserved the historical Causal Snapshot 1.0 dataset and activated a separate forward cohort root at `research/spot_v4_taker_flow_forward_cohort_v1`.
- Froze forward watermark `2026-10-05T13:16:30.476482790Z` before the first bounded snapshot/evaluator run.
- First Causal Snapshot V1.1 run produced 1 FAST row with populated 5M/15M/30M/1H taker-flow evidence and zero errors.
- First evaluator cycle returned `KEEP_COLLECTING_FORWARD_EVIDENCE`, joined 0 rows, and excluded the smoke row as `PRE_ACTIVATION=1`; historical data was not relabelled as forward evidence.
- No new scheduler/service was created; Unified BS, Signal Dev PAPER and Custom Signal timers remained active/enabled.
- No Discovery/Lane/Strategy/Profile/Entry/Qualification/Target/READY/PAPER/Telegram/BE/LIVE authority changed.

## 2026-10-05 — Spot taker-flow forward evaluator V1

- Added research-only `SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1` joining Causal Feature Snapshot V1.1 to exact A2 multi-horizon outcomes and optional R4 TP1/STOP outcomes.
- Frozen exact identity join on signal/opportunity/generation/plan-hash/symbol/decision timestamp; no symbol-only join.
- Runtime audit found 2,023/2,023 A2 rows exactly overlapping current Canonical READY identity with zero decision timestamp mismatch.
- Evaluator reuses existing 1H/3H/6H/12H A2 horizons; the previously conceptual 2H horizon is not synthesized and no new Binance request is added.
- Added preregistered 30-vs-30 mature-complete 6H review gate for TURNING_BUY_AGGRESSION vs non-turning control; passing only opens research review and never automatic promotion.
- Added lane/strategy and RS/15M-structure diagnostics plus MFE/MAE, +4/+8/+10 and optional R4 TP1_FIRST/STOP_FIRST reporting.
- Manual bounded runner requires explicit activation watermark; no scheduler, READY/PAPER/Telegram/BE/LIVE mutation or production deployment.

## 2026-10-05 — FPI-7 Focused Detail Modal source validated

- Added lazy GET /api/v2/focused-positions/{focused_position_id} backed by the existing FPI evidence adapter, actual-entry truth and FPI-4 shadow state engine.
- Added a bounded decision-first detail modal with truth, 1H/15M/5M health, RS/BTC/USDT.D context, Sonar, continuation/second ignition, target checkpoints, protection/invalidation, and freshness/provenance.
- Compact root remains lightweight with deep_evidence_loaded=false; raw candles are not returned to the browser.
- Added Candidate Workspace / Copy Analysis / Edit Position / Stop Monitoring; no SELL, close-order, BE or execution action exists in the modal.
- Relevant FPI regression passed 114/114 plus py_compile, JS syntax, static contract and lazy-endpoint smoke PASS.
- Added exact-SHA FPI-7 cutover with post-restart lazy-detail HTTP acceptance and automatic rollback.
- FPI remains SHADOW-only with automatic_promotion=false; READY/PAPER/canonical Telegram/BE/LIVE unchanged.
- FPI-8 Focused Events → Live Alert remains deferred.

## 2026-10-05 — Spot taker-flow causal feature integration V1

- Bumped SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1 research schema from 1.0.0 to 1.1.0.
- Embedded BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1 into each causal feature snapshot using the existing historical 5M bar input and the exact snapshot decision_at cutoff.
- Bound flow provenance to the same signal/opportunity/generation/plan/symbol decision identity; symbol, cutoff, observed-at, authority or resource drift fails closed.
- Updated SOP packet compatibility pointer to SOP_ANALYSIS_DATA_PACKET_V2@2.2.0 and mapped flow_positioning.spot.taker_flow_v1 to the causal snapshot flow evidence.
- Extended targeted flow CI to compile and regress the flow module, causal feature snapshot and SOP Analysis Data Packet together.
- No new market request, scheduler, READY/PAPER/Telegram/BE/LIVE mutation or production runtime deployment.


## 2026-10-05 — Binance Spot taker-flow evidence V1 research source

- Added research-only `BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1` using existing closed Binance Spot 5m kline `quote_volume` and `taker_buy_quote` fields.
- Standardized causal 5m/15m/30m/1h taker buy/sell notional, delta, buy ratio, normalized imbalance, RVOL, acceleration and persistence evidence.
- Added explicit research-only turning-buy / turning-sell aggression transition flags without calibrated strong-state thresholds.
- Added normalized cross-sectional imbalance/acceleration percentiles and rotation rank; raw USDT taker delta is not the primary cross-symbol rank.
- Extended SOP Analysis Data Packet with `flow_positioning.spot.taker_flow_v1` by reusing its already-fetched 5m bars; no new Binance market request or scheduler.
- Targeted source regression passed 16/16 with py_compile PASS; Canonical Governance and Documentation Sync passed on the validated source tranche.
- Taker flow is explicitly aggressor/liquidity-taker evidence, not literal net capital inflow/outflow and not BUY/SELL authority.
- No admission, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, READY, PAPER, Telegram, BE or LIVE-order mutation.

## 2026-10-05 — FPI-6B Compact Intelligence Observer production verified

- Deployed exact SHA 091e383e160f9fa2912e2d32977662edccd36364.
- Verified first compact observer cycle during cutover and independently verified two subsequent ~60-second cycles.
- PENGUUSDT currently projects WATCH from HOLD_STALLED with summary `STALLED · WEAK`.
- SAGAUSDT currently projects HOLD from HOLD_HEALTHY with summary `HEALTHY · NEUTRAL`.
- Compact state is now dynamic and refreshed from FPI evidence/truth/state-engine shadow output instead of a static MONITORING label.
- Observer remains shadow-only and unpromoted; MI remains inactive; no new market collector or systemd timer was introduced.
- Unified BS, Signal Dev PAPER and Custom Signal remain active/enabled; BE enabled timers remain zero.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — FPI-6B Compact Intelligence Observer

- Replaced static Focused `MONITORING` presentation with bounded dynamic SHADOW state projection.
- Added a 60-second in-Web observer for active focused symbols only; no new systemd timer and no new market collector.
- Reused FPI evidence adapter, actual-entry truth, FPI-4 state engine, Web kline cache, and existing price helper.
- Added compact HOLD / EXTEND / WATCH / PROTECT / EXIT WARN / EXIT projection while preserving `recommendation=null` and `automatic_promotion=false`.
- Root remains compact with `deep_evidence_loaded=false`; FPI-7 deep detail remains deferred.
- Relevant regression passed 117/117; isolated startup observer PASS.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.

## 2026-10-05 — Focused Positions no-horizontal-scroll production verified

- Deployed exact SHA 476dfe5ec3e3a76a08d1c07ead2c1819ae5f8f9e.
- Verified production Focused Positions no longer depends on forced 660px/620px minimum widths and uses overflow-x:hidden.
- Verified two-line WIB Updated formatting remains active and Edit/Stop controls are preserved.
- Focused Position persistence write-path remains active; production currently reports 2 active focused positions.
- Stage/release/runtime parity passed 44/44 and HTTP acceptance passed.
- Unified BS, Signal Dev PAPER and Custom Signal remain active/enabled; BE enabled timers remain zero; MI remains inactive.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — Focused Positions no-horizontal-scroll refinement

- Removed residual horizontal scrolling from the Focused Positions table by replacing forced 660px/620px minimum widths with min-width:0.
- Changed Focused table wrapper to vertical scrolling only with overflow-x:hidden.
- Preserved the existing 24/14/17/18/17/10 column proportions and two-line WIB Updated cell.
- Added narrow-screen compaction: smaller font/padding, wrap-safe cells, and vertically stacked 24px Edit/Stop buttons.
- Strengthened exact-SHA cutover acceptance to reject the old forced minimum widths and require the no-horizontal-scroll contract.
- Targeted regression passed 31/31; relevant FPI-1..6 regression passed 112/112; isolated HTTP no-scroll/WIB/Edit-Stop checks passed.
- Presentation-only; no READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — Telegram lifecycle semantics VNext

- Signal Dev presentation now distinguishes SIGNAL BARU, active pre-TP1, PRE-TP1 failure close, TP1 economic close, and post-exit TP2+ observation.
- `FULL_TP1_V1` economic close can no longer render as `RUNNER AKTIF`.
- `READY Kanonik: YA` is replaced by `Plan Authority: CANONICAL BS READY` so provenance is not confused with current lifecycle state.
- Custom Signal headers now lead with `NON-CANONICAL` and `NO EXECUTION AUTHORITY`; ambiguous `SIGNAL · BS ENTRY` wording is retired.
- One-episode/one-message edit-in-place lifecycle remains unchanged.
- Presentation-revision migration is active-only; historical terminal cards are not mass-rewritten.
- No BS/READY/entry/SL/TP/PAPER-settlement/BE/LIVE-order logic changed.

## 2026-10-05 — Focused Positions compact columns and two-line WIB timestamp

- Rebalanced compact Focused Positions columns to Coin 24%, P/L 14%, Type/Mode 17%, Monitoring 18%, Updated 17%, Action 10%.
- Reduced table minimum width from 790px to 660px and compacted cell horizontal padding.
- Centered all non-Coin columns while preserving Coin left alignment.
- Changed Updated display to two lines: `DD/MM/YYYY` and `HH.MM.SS WIB` using explicit Asia/Jakarta formatting.
- Added tabular numerals to stabilize timestamp alignment.
- Strengthened exact-SHA cutover acceptance for the compact column and split-timestamp contract.
- Targeted regression passed 29/29; relevant FPI-1..6 regression passed 110/110; isolated HTTP checks passed.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — Focused Position Edit + Stop Monitoring production verified

- Deployed Edit + Stop Monitoring controls from exact SHA 26a851408abda58a80f22b2fb4cfd543a313f3c0.
- Verified Action column, Edit modal and Stop Monitoring modal in production.
- Verified default stop reason ROTATE_TO_STRONGER_COIN and explicit non-SELL/non-execution wording.
- Stage, release and runtime parity passed 44/44; HTTP acceptance passed.
- Focused Position persistence write-path remains active inside the Web service sandbox.
- Production currently has 2 active focused positions.
- Unified BS, Signal Dev PAPER and Custom Signal remain active/enabled; BE enabled timers remain zero; MI remains inactive.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — Focused Position Edit + Stop Monitoring actions

- Added Edit action for correcting manual Focused Position inputs using the existing FPI-1 edit_metadata lifecycle; edit history remains auditable.
- Added Stop Monitoring / trash action using the existing ACTIVE -> STOPPED lifecycle, not hard delete.
- Added default ROTATE_TO_STRONGER_COIN reason plus Manual Position Closed, No Longer Interested, Thesis Invalid and Other.
- Stop confirmation explicitly states that the action does not sell or close the exchange position and does not mutate PAPER/READY/BE.
- Added PATCH /api/v2/focused-positions/{id} and POST /api/v2/focused-positions/{id}/stop with same-origin protection and explicit no-execution invariants.
- Updated compact Focused table with Action column and Edit/Stop controls.
- Targeted regression passed 27/27; relevant FPI-1..6 regression passed 108/108.
## 2026-10-05 — Signal Dev FAST stale-plan rearm guard production acceptance

- Merged implementation PR #829 at exact SHA `baa10f0f68f8a381c41dcc38fc3d33660cd174e1`.
- Deployed only `fast_strength_first_admission_v1.py` to Signal Dev runtime with exact source/runtime SHA-256 parity and py_compile PASS; no root access and no service restart.
- First natural post-cutover cycle at `2026-10-05T07:35:46.258206Z` completed with lifecycle_error_count=0.
- The causal episode-start guard suppressed 18 historical FAST READY rows whose READY freeze preceded the current FAST-strength episode, preventing later cross-episode stale-plan resurrection.
- FAST ingress coverage at pre-deploy check was 9/9 active episode rows with `episode_started_at` present.
- Targeted validation remained 25/25 FAST admission + 22/22 Signal Dev PASS after rebase to current main.
- Canonical READY, MEDIUM/SWING admission, Telegram presentation, BE, and LIVE-order behavior are unchanged.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/deployments/FAST_STALE_REARM_GUARD_V1-baa10f0f-20261005T073528Z/deploy.receipt.json`.

## 2026-10-05 — P7 Active Alert rehydrate + Custom edit production acceptance

- Deployed presentation and Custom Signal runtime SHA `c30027a2e92dd1c42b69c1cc61bd1834aed1c553`.
- Active Alert Queue now rehydrates durable ARMED manual alerts from the server; browser localStorage is only a cache and is no longer the sole list source.
- Production audit restored/confirmed four active Custom Plans: SAGAUSDT, BEAMXUSDT, FLOKIUSDT, and GRTUSDT, all ARMED and editable.
- Added pencil editing for ARMED, never-triggered `CUSTOM_PLAN` rows with form + Advanced JSON; server independently rejects edits after trigger.
- Existing limits remain admission limits only: 50 cached rows, 20 armed alerts, 8 active symbols; they do not delete existing alerts.
- Health/feed/Candidate returned HTTP 200; Custom Signal timer active+enabled; tracker result success; source/runtime parity 6/6 PASS.
- Authority preserved: `decision_authority=NONE`, `execution_effect=NONE`, no LIVE-order mutation.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_ACTIVE_ALERT_EDIT-c30027a2-20261005T073038Z/deploy.receipt.txt`.

## 2026-10-05 — Signal Dev FAST stale-plan rearm guard V1

- Fixed a causal admission hole where an immutable FAST Canonical READY plan from an older generation could be rebound by symbol to a newly active FAST-strength episode days later.
- FAST PAPER admission now requires the current FAST-strength episode to have started no later than the READY freeze; if the active episode is newer, the old READY plan is suppressed with `FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN`.
- Missing FAST episode-start provenance now fails closed in PAPER enforcement.
- This is episode-causal, not a global age timeout: a long-lived READY plan may remain valid only while it still belongs to the same continuously active strength episode and all existing fresh Sonar/flow/RS/geometry gates pass.
- No canonical READY mutation, target/SL rewrite, Telegram presentation change, BE change, or live-order change.
- Regression adds the 7-day stale READY -> new FAST episode case and missing episode-start provenance case.

## 2026-10-05 — P7 Custom Plan timeout production acceptance

- Deployed Custom Signal runtime SHA `2d39b324c0f08174435c08b86bede7d0ad57e8e4`.
- Post-TP inactivity timeout is 24h from the latest TP; each higher TP resets the clock.
- Absolute Custom Plan max hold is 72h from first trigger.
- Production acceptance: ADXUSDT moved to `TIMEOUT_AFTER_TP` and left the active feed; AEROUSDT remains `TP1_HIT`; STXUSDT remains `TP2_HIT`.
- ADX Telegram updated via the existing event message; no timeout-only Telegram message was created.
- Pre-trigger expiry semantics unchanged; evidence retained; timeout is not trading INVALID.
- Custom Signal timer active+enabled, tracker result success, health/feed HTTP 200, source/runtime parity 2/2 PASS.
- Authority preserved: `decision_authority=NONE`, `execution_effect=NONE`, no LIVE-order mutation.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_CUSTOM_TIMEOUT-2d39b324-20261005T063912Z/deploy.receipt.txt`.

## 2026-10-05 — P7 Custom Plan progress timeout

- Added post-trigger Custom Plan lifecycle bounds so partial TP runners cannot remain in Live indefinitely.
- After any TP hit, 24 hours without a higher TP terminalizes the signal as `TIMEOUT_AFTER_TP`; each new TP resets that inactivity clock.
- Added absolute 72-hour hard cap from first trigger as `MAX_HOLD_REACHED`.
- Timeout states leave the active Live feed but preserve durable evidence and are not classified as trading INVALID.
- Telegram updates the existing event message when present and never creates a timeout-only message without a prior event message.
- Existing pre-trigger `expires_at` semantics are unchanged; BS, Canonical READY, PAPER, BE, and LIVE-order authority are unchanged.

## 2026-10-05 — FPI-6 Focused store write-path production verified

- Activated exact-SHA systemd sandbox hotfix at SHA 3d37de7f5e4a5fbf7924230823a2b3aaba429699.
- Verified the Web service now has a narrow ReadWritePaths exception for the Focused Position registry root while ProtectSystem=strict remains in place.
- Root installer receipt confirms service namespace write probe PASS and Focused API read PASS.
- fresh-rotation-web, Unified BS, Signal Dev PAPER, and Custom Signal remain active/enabled; BE enabled timers remain zero; MI remains inactive.
- Focused API remains advisory-only with no READY/PAPER/BE/live-order mutation.
- Add Position OSError persistence blocker is closed.
## 2026-10-05 — FPI-6 Focused Position store systemd write-path hotfix

- Diagnosed Add Position OSError as a systemd sandbox issue: fresh-rotation-web.service uses ProtectSystem=strict and did not include the Focused Position registry path in ReadWritePaths.
- Added a narrow Focused Position Web drop-in granting write access only to `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1`.
- Added an exact-SHA root installer with process-local safe.directory, rollback, service namespace write probe, API read check and BS/PAPER/Custom-Signal/BE safety checks.
- Hotfix regression passed 17/17; installer undefined uppercase shell variables = 0.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
## 2026-10-05 — FPI-6 two-column correction production verified

- Deployed corrected FPI-6 presentation from exact SHA 446ded907496182d0254d53de6c0e850b3a484d7.
- Verified production desktop layout as Live Alert | Focused Positions; <=980px stacks vertically.
- Verified Focused Position Add modal option help is active only for Use Case and Mode selectors; no top-navigation tooltip exists.
- Stage, release and runtime full-tree parity passed 44/44; HTTP acceptance passed.
- Open PAPER Positions remained 1; Live Alert remained schema 1.2.0.
- Unified BS, Signal Dev PAPER and Custom Signal timers remained active/enabled; BE enabled timers remained zero; MI remained inactive.
- No READY/PAPER/canonical Telegram/BE/live-order behavior changed.
- Exact receipt and rollback paths are recorded in the FPI-6 closeout documentation.
## 2026-10-05 — FPI-6 desktop two-column and modal option-help correction

- Corrected root desktop composition to `Live Alert | Focused Positions` in one two-column row; screens <=980px stack vertically.
- Kept Four Priority Candidates below the combined alert/focused row.
- Added selected-option help tooltips to the Focused Position Add modal Use Case and Mode fields only.
- Use Case help covers Active Manual Position vs Watch Only; Mode help covers HOLD, SCALP and SCALP_HOLD without introducing execution semantics.
- Removed the mistakenly prepared top-navigation tooltip implementation from this change.
- Strengthened cutover acceptance to require the grid/CSS breakpoint and modal option-help contract.
- Targeted regression passed 25/25; relevant FPI-1..6 regression passed 104/104; isolated HTTP layout/tooltip smoke passed.
- No READY/PAPER/Telegram/BE/live-order behavior changed.

## 2026-10-05 — FPI-6 production cutover verified

- Deployed FPI-6 Root Web UI from exact SHA `911993c314a273331b21e915151c909b8cf9c34e`.
- Stage, immutable release and runtime full-tree parity all passed 44/44.
- Production UI order verified as Live Alert -> Focused Positions -> Four Priority Candidates, with no duplicated Live Alert panel.
- Focused compact API is active with deep evidence disabled, zero browser Binance connections and no READY/PAPER/BE/live-order mutation.
- Open PAPER Positions count stayed 1 -> 1 across cutover; Live Alert remained active on schema 1.2.0.
- Unified BS, Signal Dev PAPER and Custom Signal timers remained active/enabled; BE enabled timers remain zero.
- Rollback and deployment receipt were created under the FPI-6 SentinelX deployment directory.
- FPI-6 is now PRODUCTION ACTIVE / VERIFIED.

## 2026-10-05 — FPI-6 stage-path unbound-variable fix

- Fixed canonical cutover V2 stage path from ambiguous `$SHORT_$STAMP` to braced `${SHORT}_${STAMP}`.
- The failed operator invocation stopped before runtime mutation; production presentation and Web service remained unchanged.
- Added regression that forbids `$SHORT_` and requires braced adjacent variables.
- Added static uppercase-variable audit; undefined references = 0.
- FPI-6 relevant regression passed 100/100.
## 2026-10-05 — FPI-6 canonical cutover V2

- Rebuilt the FPI-6 root deploy script from canonical repository deployment patterns instead of continuing incremental patches.
- Added root-only, exact-SHA, current-main and clean-source guards.
- Uses process-local safe.directory after deriving the repo path without Git; git config --global is forbidden.
- Replaced the previous five-file overlay with exact-SHA git archive staging of the full spot_v4_web tree plus stage/release/runtime parity.
- Added exact script-blob provenance, immutable release, atomic symlink cutover, prebuilt rollback, deployment receipt, HTTP acceptance and BS/PAPER/Custom-Signal/BE safety checks.
- Canonical FPI-6 deploy regression plus Weekly Macro safe-directory regression passed 99/99.
- Earlier FPI-6 deploy commands are retired; both failed attempts were pre-cutover and production remained unchanged.
## 2026-10-05 — FPI-6 cutover bootstrap repo-root fix

- Fixed deploy/fpi6_root_web_ui/cutover.sh so it resolves the Git repository from the script location instead of the operator current working directory.
- Added non-mutating FPI6_PREFLIGHT_ONLY=1 exact-SHA/repo-root verification.
- First operator cutover attempt failed safely before any runtime mutation; production presentation and Web service remained unchanged.

## 2026-10-05 — Focused Position Intelligence V1 FPI-6 root Web UI

- Moved Live Alert / Signal Notifications immediately below the header/status cards and placed Focused Positions directly below it, before Four Priority Candidates, per operator screenshot.
- Added compact manual Focused Positions panel, 30-second refresh, and Add Position modal for WATCH_ONLY / ACTIVE_MANUAL_POSITION.
- Added compact GET/POST /api/v2/focused-positions using FPI-1 registry; root load does not invoke deep FPI evidence/state logic.
- Focused manual records remain separate from Open PAPER Positions and cannot mutate READY/PAPER/Telegram/BE/live orders.
- Targeted FPI-6 tests passed 10/10; selected expanded regression passed 103 tests with one verified pre-existing stale Custom Signal schema assertion deselected.
- Added root-only surgical exact-SHA cutover with rollback/parity/HTTP acceptance; production cutover pending merged SHA + sudo execution.

## 2026-10-05 — Focused Position Intelligence V1 FPI-5 fixture replay

- Added deterministic FPI-5 replay covering five required positive fixtures and five negative controls.
- Final replay passed 10/10 with zero premature-exit failures; clear failed-reclaim progressed EXIT_WARNING -> INVALID.
- LSK-style delayed-mover mechanics produced HOLD_STALLED -> HOLD_DEGRADED -> INVALID only after modeled 1H failure; historical LSK outcome facts remain replay/reference metadata only.
- Replay exposed and repaired stale optional-evidence consumption: stale Sonar, RS, positioning and external intelligence no longer drive shadow states.
- Corrected the false-acceleration fixture so structure is genuinely unaccepted.
- Expanded relevant regression passed 83/83 with two known stale asset-version assertions deselected.
- Promotion remains HOLD_SHADOW_FOR_FORWARD_EVIDENCE; no production runtime/UI/READY/PAPER/Telegram/BE/live-order change.

## 2026-10-05 — Focused Position Intelligence V1 FPI-4 state engine shadow

- Added SPOT_V4_FOCUSED_POSITION_STATE_SHADOW_V1 with the frozen FPI internal state vocabulary.
- State engine is shadow-only: no recommendation, user-visible action, automatic promotion, canonical mutation or execution effect.
- Added closed-bar 1H thesis-health, 15M pullback/reclaim and 5M immediate-flow shadow proxies; single-wick reclaim explicitly cannot trigger EXIT.
- Added second-ignition confluence requiring structure + immediate flow + RS + internal Sonar; external CoinSonar remains amplifier-only.
- Added conservative PROFIT_PROTECTION, EXIT_WARNING, INVALID, major-mover protection and DATA_STALE paths.
- Numeric thresholds are declared research-only and must be validated in FPI-5 replay before any promotion.
- FPI-1..4 focused tests passed 62/62; expanded relevant regression passed 74/74 after rebasing on latest main.
- Production-shaped read-only dry-run produced HOLD_HEALTHY with recommendation/action null and all mutation flags false.
- No production Web/API/service/timer, READY, PAPER, canonical Telegram, BE or live-order behavior changed.

## 2026-10-05 — Sonar S4 frozen-lineage anchor reuse production acceptance

- Deployed merged SHA `157484e8f02abd9b4ebf56fbe3fe729f9d52a9b1` for PR #809 using root-owned exact-SHA cutover.
- Deployment receipt records 3/3 runtime hash parity, root:root ownership, mode 0644 and 3/3 py_compile PASS; no service restart, scheduler/timer, market request, READY/PAPER/Telegram/BE/live-order mutation.
- First completed post-cutover natural S4 output at `2026-10-05T02:29:31.924906Z` remained schema 1.1.0 with current_identity_failure_count=0 and verdict `COLLECT_S4_GENERATION_ENTRYABLE_TIMING`.
- BIGTIMEUSDT and QUICKUSDT retain exact generation-instance + entry-plan + market-context joins.
- IOUSDT left the current S3 candidate set before the first completed post-cutover cycle, so its reuse path is validated by regression and pre-merge live-source dry-run, not claimed as a post-cutover natural reuse exercise.
- Final status: `PASS_S4_LINEAGE_ANCHOR_REUSE_RUNTIME_ACCEPTANCE`.

## 2026-10-05 — Focused Position Intelligence V1 FPI-3 position truth

- Added `SPOT_V4_FOCUSED_POSITION_TRUTH_V1` for current return, peak/trough, MFE, MAE, giveback, bar counts, age and optional quote P/L using the operator's actual manual entry.
- Enforced causal extrema: candles opening before manual `entry_at` are excluded; non-aligned/bounded/discontinuous history is marked PARTIAL rather than treated as exact.
- Added explicit extrema coverage metadata and avoided false exact timestamps for candle-derived highs/lows.
- Integrated position truth into the FPI-2 evidence packet and preserved market-price observation time/source in compact fuel history.
- FPI-1/2/3 plus relevant chart/Sonar regression passed 59/59 with two known stale asset-version assertions deselected.
- Production-shaped CHIPUSDT dry-run produced FULL_FROM_ENTRY 5M coverage, no recommendation and no canonical/execution mutation.
- No production Web/API/service/timer, READY, PAPER, canonical Telegram, BE or live-order behavior changed.

## 2026-10-05 — Focused Position Intelligence V1 FPI-2 evidence adapter

- Added `SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1` normalized evidence packets with explicit provenance, freshness and source-family identity.
- Reused Unified BS opportunity/market-context/qualification/Sonar, external intelligence, existing BS positioning artifacts and the existing backend Spot kline cache; no duplicate derivatives client was added.
- Missing/stale sources fail explicitly to UNAVAILABLE/STALE; current price is never reconstructed from candles.
- Added registry-driven `SPOT_V4_FOCUSED_POSITION_DEMAND_V1` artifact contract so focused symbols remain demanded independently of discovery ranking once a consumer is wired.
- Added bounded compact fuel-history support without raw tick/candle persistence.
- FPI-2 + FPI-1 tests passed 34/34; expanded relevant regression passed 45/45 with two pre-existing stale asset-version assertions deselected.
- Production-shaped CHIPUSDT dry-run produced the packet with 180 fresh candles on 5M/15M/1H and no recommendation/mutation. MI remained unavailable because its production provider is disabled.
- No production Web/API/service/timer, READY, PAPER, canonical Telegram, BE or live-order behavior changed.

## 2026-10-05 — Account Performance UI Reporting V2 production acceptance

- Deployed canonical merge SHA b118cdb58db8d25118c3f04fdef066aa6c58c090 into the production presentation release.
- Live HTML and JavaScript verification PASS for cumulative realized PnL, portfolio allocation, daily report, weekly report, and monthly calendar.
- Account API remained V2/FRESH with 8 daily-ledger rows at post-deploy verification.
- Web service, Account V2 incremental timer, and bounded reconciliation timer remained active.
- Reconciliation remained PASS with one known opening-basis exclusion, zero unexpected blocks, and no full replay required/executed.
- Deployment remained presentation-only: no accounting, BS, READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-05 — Account Performance UI Reporting V2

- Added detailed daily report with realized PnL, sell fills, WR, fees, deposit and cash-out columns.
- Added current-vs-previous weekly report and seven-day breakdown.
- Added current-month realized-PnL calendar.
- Added cumulative realized-PnL local-ledger chart and Cash-vs-Held portfolio allocation.
- Browser remains read-only and consumes only /api/v2/account/performance; no Binance history request, accounting mutation, BS/BE change, or order authority is added.

## 2026-10-05 — Sonar S4 frozen persistent-lineage anchor reuse

- Fixed a current S4 identity failure caused by Early Evidence Bridge retention dropping an episode whose causal Sonar anchor was already frozen in prior S4 state.
- Reuses only a prior S4 anchor with exact persistent_lineage_id + symbol; conflicting prior anchors fail closed.
- Resolution order is same-generation frozen anchor -> prior exact-lineage frozen anchor -> current live lineage resolution -> fail closed.
- No new collector, identity engine, Binance request, or retrospective anchor selection.
- Focused S4 + Early Evidence Bridge regression passed 30/30.
- Current live-source scratch validation resolves IOUSDT to exact generation instance GI-46738ceda84a7a217138142d and entry plan EP-ce8328f31e7834241fa1 with zero current identity failures.
- No canonical READY/PAPER/Telegram/BE/live-order authority changes; S4 schema remains 1.1.0.

## 2026-10-05 — Focused Position Intelligence V1 FPI-1 registry

- Added `spot_v4_web/focused_position_store.py` as the non-canonical persistence boundary for WATCH_ONLY and ACTIVE_MANUAL_POSITION records.
- Enforced one active focused position per symbol, max 12 active, strict trade-truth validation, atomic file replacement, process locking, restart persistence and non-destructive history.
- Entry/metadata corrections emit explicit audit events; STOP_MONITORING preserves the full position episode.
- Focused registry tests passed 18/18; six-process duplicate-symbol concurrency smoke passed; relevant regression passed 31/31 with 3 known stale asset-version assertions deselected and reproduced on parent main.
- No production runtime/API/UI/service/timer, READY, PAPER, canonical Telegram, BE or live-order behavior changed.

## 2026-10-05 — Focused Position Intelligence V1 FPI-0 contract freeze

- Froze the manual-position advisory boundary before implementation.
- Verified current BS/MI/BF Git heads, production presentation, canonical registry, MI provider runtime state, BF historical cache, SOP v2.1 and current Binance market-data documentation.
- Recorded MI live-provider as inactive/disabled; FPI must reuse existing BS evidence and mark missing MI fields UNAVAILABLE rather than create a duplicate collector.
- Froze manual-position identity/input semantics, source priority, data-quality/state enums, advisory API surface and replay fixtures.
- FPI remains NONE_CANONICAL / execution_effect=NONE; READY, PAPER, canonical Telegram, BE and LIVE orders remain unchanged.
- Runtime mutation/deployment: NONE in FPI-0.

## 2026-10-05 — Sonar S4 exact generation-instance identity repair

- Reused existing Spot V4 identity infrastructure instead of building a new Timing Advisor/lineage producer.
- S4 now derives `generation_instance_id` with the existing Early Evidence Bridge canonical helper.
- Tightened the existing Phase5 join from opportunity/generation-level to exact generation-instance semantics by requiring matching `generation_started_at`.
- S4 now exposes existing Phase5 `market_context_id` and `entry_policy_id`, with explicit canonical alias `entry_plan_id = entry_policy_id`.
- Split current versus retained historical identity failures; retained failures remain preserved but no longer poison current health verdict.
- Focused regression passed 29/29.
- Live-data scratch dry-run preserved tracked/entryable/+4 counts (240 / 124 / 56), current identity failures = 0, retained historical failures = 5, verdict = COLLECT_S4_GENERATION_ENTRYABLE_TIMING.
- No READY/PAPER/Telegram/BE/live-order authority or execution semantics changed.

## 2026-10-05 — P7 Account Performance V2 production acceptance

- Completed exact-SHA production cutover at `bd30faee84ba416bd2ebf9e648923591f23f6477`.
- Production Account Web now serves `SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL` with FRESH NAV.
- 3-minute incremental refresh and nightly bounded reconciliation timers are enabled and active.
- Natural production timer cycle PASS; reconciliation PASS; known opening-basis exclusion count 1; unexpected blocks 0; full replay required/executed false/false.
- Verified rollback to the prior V1 presentation release, then final recutover back to the exact V2 SHA.
- No BS, READY, PAPER, Telegram, BE or LIVE-order authority changed.

## 2026-10-05 — P7 reconciliation lock and transactional cutover hardening

- Fixed reconciliation systemd lock failure under `ProtectSystem=strict` by moving all Account Performance V2 scheduler locks to one shared writable state lock.
- Preserved systemd hardening; no broad `/run` write permission was added.
- Full P1–P7 regression now 113/113 PASS; shared state lock creation and clean-environment reconciliation both PASS.
- Hardened cutover ordering so Web V2 drop-in/presentation changes occur only after production refresh and reconciliation service preflights pass.
- Cutover now fails closed on an unrecorded pre-existing Web V2 drop-in; rollback clears the active marker only after verified V1 restore.
- Production Web remained V1 and timers remained OFF after the failed preflight.

## 2026-10-05 — P7 final cutover sync

- Merged latest main `9184770c8c879beb7ff881bff2d565ec86fa8ce0` at `6aea0d85beb0936d916e0da5a3dc07fd583966ed` before root cutover.
- Post-merge Account P1-P7 regression 110/110 PASS; macro-event delta regression 19/19 PASS.
- Service-only retry remains PASS; production Web remains V1 and V2 timer remains OFF.

## 2026-10-05 — P7 service-only retry acceptance

- Root operator retry of `spot-v4-account-performance-v2.service` completed successfully with `SERVICE_START_RC=0`.
- Read model PASS/FRESH with 2.022-second NAV age; bounded reconciliation PASS; known opening-basis block count 1; unexpected blocks 0; no full replay required/executed.
- V2 production timer remained disabled/inactive and production Web source remained V1.
- Merged latest main `03b3371766b4135a5f1863066fadd3922a09b161` at `30fb2de7a027a56d08c0a6beb6bb57a5b46ebd3f`.
- Post-merge Account P1-P7 regression 110/110 PASS; changed macro-event regression 19/19 PASS.

## 2026-10-05 — P7 final latest-main pre-cutover checkpoint

- Merged latest main `2c57c0ad0dfc680be6af1195f16f3f82d1f474e3` at `3a60158d3c03fee5634148f2ec58d668b8231af9`.
- Account P1–P7 regression 110/110 PASS; upstream changed UI regression 33/33 PASS.
- Systemd Python-path fix remains validated under clean environment.
- Production Web remains V1; next root step is service-only retry before full cutover.

## 2026-10-05 — P7 systemd runtime Python path fix

- Fixed Account Performance V2 systemd wrappers to export the canonical runtime app root in PYTHONPATH.
- First root cutover failed safely before Web/presentation cutover with ModuleNotFoundError for screener_v33; no production V2 activation occurred.
- Fix source SHA: `e1187014a6ad9ea8a8734c5aff1d27b7b2cf94dc`.
- Full P1–P7 regression: 110/110 PASS; systemd verification PASS.
- Production/shadow/reconciliation runtime wrapper hash parity PASS.
- Nightly reconciliation wrapper executed successfully under a clean environment with no externally supplied PYTHONPATH.

## 2026-10-05 — P7 latest-main realignment checkpoint

- Merged latest main `d9c5354e10323cf4d77cdcefc960dea557b9845e` into P7 branch at `e866a84df93f657183931066a71da8c46c0dbc9f`.
- Upstream delta was Live UI macro/Telegram presentation work; no Account Performance V2 source conflict.
- Post-merge Account P1–P7 regression 109/109 PASS; changed upstream UI regression 25/25 PASS.
- Production V2 remains OFF pending root-controlled cutover.

## 2026-10-05 — P7 persistent opening-basis accounting guard

- Added persistent `OPENING_BASIS_REQUIRED_POSITIVE_CURRENT_QTY` guard before WAC processing.
- Guard seeding uses accepted A2 Spot + Flexible current quantity only for cursor symbols lacking trusted inventory/carrying cost.
- Future fills cannot clear the guard, advance accounting cursor, create inventory or emit realized PnL while basis remains unknown.
- Known opening-basis exclusions no longer trigger pointless automatic full replay; unexpected accounting blocks still escalate.
- Canonical acceptance: 1 guard seeded, 27 zero-current cursor-only symbols left unblocked, 0 unexpected blocks, nightly reconciliation PASS.
- Full P1–P7 regression: 109/109 PASS. Web V2 and production timers remain OFF pending root cutover.

## 2026-10-05 — P7 opening-basis production blocker

- Pre-cutover audit found 1 cursor-seeded symbol with positive current quantity but no inventory/carrying-cost seed.
- Production cutover was stopped to prevent a future fill from incorrectly initializing WAC from zero.
- 27 other cursor-only symbols had zero current quantity and do not present the same opening-basis risk.
- Runtime V2 source/state staging remains intact; Web V2 gate and production timers remain OFF.

## 2026-10-05 — P7 NAV timestamp ordering fix

- Fixed production/shadow wrapper ordering so A2 NAV refresh completes before the read-model `ASOF_MS` is captured; prevents first-cycle selection of an older/missing NAV snapshot.
- Final pre-cutover source SHA: `21adf479788351929959c6d798fb850eb6584b1b`.
- Final P1–P7 regression: 106/106 PASS; runtime wrapper hash parity PASS.
- No production timer/Web V2 cutover performed; root-controlled cutover remains pending.

## 2026-10-05 — P7 Account Performance V2 pre-cutover checkpoint

- Added nightly bounded reconciliation with escalation-only full replay semantics; automatic full replay is forbidden.
- Added exact-SHA production cutover and rollback scripts plus production 3-minute refresh units.
- P7 focused tests 5/5 PASS; full P1–P7 source regression 105/105 PASS; systemd verification PASS.
- Runtime source parity at SHA `11ebb894824b097d8ece5154bc9b86bf668400c3` PASS.
- Canonical V2 SQLite bootstrap/reconciliation PASS; `full_replay_required=false`.
- Production timer/Web V2 gate/presentation cutover remain OFF pending root-controlled cutover and rollback verification.

## 2026-10-05 — P6 Account Performance V2 P6 acceptance

- Accepted weekly/monthly local aggregation, NAV freshness, gated V2 Account Web read model and shadow scheduler source at exact SHA `e31d03bad344a9d2e3dfe51e80100e74ac2993fc`.
- Final validation: P6 integration 8/8 PASS; full P1–P6 + Account/Web regression 100/100 PASS; systemd unit/timer verification PASS.
- Live read-only NAV benchmark: 2462.990 ms, valuation complete, history ingestion disabled.
- Explicit period parity tolerance: `1E-24 USDT`; observed maximum residual `2E-26 USDT`.
- Fiat provenance matched V1 exactly: weekly 57.29150544 USDT, MTD 20.29150544 USDT; end-to-end Daily WIB -> weekly/monthly parity PASS.
- V2 Web gate remains OFF by default. No runtime service/timer installation, production cutover, or BS/READY/PAPER/Telegram/BE/LIVE-order mutation occurred. P7 remains pending.

## 2026-10-04 — P6 Account Performance V2 fiat provenance source checkpoint

- Added bounded incremental Binance fiat-sell cashflow ingestion and sanitized historical provenance import.
- Operator evidence matched frozen V1 cash-out exactly: weekly 57.29150544 USDT, MTD 20.29150544 USDT, with WIB allocation 37.0 on 2026-09-29 and 20.29150544 on 2026-10-02.
- Raw fiat order numbers are hashed before persistence; cashflow checkpoint remains atomic across deposit/withdraw/transfer/fiat sources.
- Full P1-P6 + Account/Web regression: 99/99 PASS.
- P6 remains NOT PASS only because the sanitized provenance file is root-owned mode 0600 and cannot yet be read by SentinelX for exact-row import/parity validation.
- No runtime/service/timer/BS/READY/PAPER/Telegram/BE/LIVE-order mutation occurred.

## 2026-10-04 — P6 Account Performance V2 P6 resume checkpoint

- Accepted operator live NAV benchmark: 2462.990 ms, A2 PASS, valuation complete, history ingestion disabled.
- Closed the NAV benchmark blocker; 3-minute shadow cadence remains within the <=5-minute FRESH target.
- Frozen acceptance-only additive-period parity tolerance at \`1E-24 USDT\`; observed frozen V1/V2 residuals were <=2E-26 USDT.
- Added a tested parity helper without changing stored/report arithmetic.
- Remaining P6 blocker: raw \`/sapi/v1/fiat/payments\` sell-event provenance/timestamps for fiat cash-out parity.

## 2026-10-04 — P6 Account Performance V2 P6 blocked checkpoint

- Implemented local weekly/monthly aggregation, WR/PF recomputation, NAV freshness, gated V2 Account Web read model and shadow scheduler definitions through source SHA \`4fddc11f61d0643813cc04d02a9839a1e5ef9680\`.
- 95/95 focused + Account/Web regression tests PASS; systemd unit verification PASS.
- V1 remains the default Account Web source; no runtime service/timer was installed or enabled.
- P6 remains BLOCKED: V2 has no raw fiat-payment events for V1 cash-out parity (weekly 57.29150544 USDT; MTD 20.29150544 USDT), and privileged live NAV benchmark/shadow activation is unavailable under current SentinelX sudo policy.
- No BS, READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-04 — P6 Account Performance V2 P5 acceptance

- Accepted Daily WIB summary and rollover at exact source SHA \`54c4f2fb7fdb784c076406e5d2388eb0b2a5243f\`.
- Added provisional current-day and finalized prior-day local daily primitives without Binance history replay.
- Midnight rollover preserves trade cursor, accounting cursor and persistent WAC inventory.
- Daily fees are derived locally from trade evidence; effective external USDT cashflow remains separate from trading PnL and internal transfers are excluded.
- Corrected an acceptance-discovered edge case so pre-baseline 29-day trade timestamps do not create misleading zero-PnL historical daily rows.
- Real frozen V1 parity: 7 expected rows, 7 V2 rows, 0 core primitive mismatches, 0 extra rows.
- Validation: 38/38 P1-P5 focused tests PASS and 47/47 existing Account Intelligence regression PASS.
- No canonical V2 runtime state, service/scheduler, BS, READY, PAPER, Telegram, BE or LIVE-order mutation occurred.

## 2026-10-04 — P6 Account Performance V2 P4 acceptance

- Accepted persistent WAC accounting state at exact source SHA \`fc2c770f73bd7037dc960439a8e1880d317ed8d7\`.
- Added schema 2.2.0/user_version 3 with \`realized_pnl_events\` and \`accounting_blocks\`.
- Added persistent prior-day inventory carry, partial-fill WAC removal, realized SELL PnL, base/quote fee parity and third-asset fee fail-closed handling.
- Bootstrap now seeds an accounting cursor for every accepted trade symbol; real V1 bootstrap had 50 accounting cursors and 22 inventory seeds, and the first no-change P4 cycle applied 0 historical fills.
- Actual accepted A3.2 fee evidence: 234 base-fee, 286 quote-fee, 2 zero-fee, 0 third-asset-fee fills.
- Validation: 33/33 P1-P4 focused tests PASS and 47/47 existing Account Intelligence regression PASS.
- Cashflow remains separate from trading PnL. No runtime deployment, service/scheduler, BS, READY, PAPER, Telegram, BE, or LIVE-order mutation occurred.

## 2026-10-04 — P6 Account Performance V2 P3 acceptance

- Accepted Spot User Data Stream + persisted gap recovery at exact source SHA \`f7c2c845e7dae62e4dbe88c0a398ec6899b157d9\`.
- VPS validation: py_compile PASS, 25/25 combined P1+P2+P3 focused tests PASS, 47/47 existing Account Intelligence regression PASS.
- SQLite schema migration 2.0.0/user_version 1 -> 2.1.0/user_version 2 PASS with deduped \`stream_events\`.
- \`executionReport\` TRADE persistence, unknown/manual forward symbol capture, event dedupe and termination-triggered recovery PASS.
- Real accepted V1 evidence recovery processed all 50 seeded cursors in bounded 20+20+10 batches and cleared persisted recovery only after completion.
- \`websocket-client\` was added to source requirements only; no runtime package install, service/scheduler, accounting authority, BS, READY, PAPER, Telegram, BE or LIVE-order mutation occurred.

## 2026-10-04 — P6 Account Performance V2 P3 User Data Stream checkpoint

- Added read-only Binance Spot WebSocket API User Data Stream source with HMAC \`userDataStream.subscribe.signature\` subscription.
- Added \`executionReport\` fill normalization into the same trade identity as REST, forward capture for previously unseen/manual symbols, and deduped account-event evidence.
- Added persistent disconnect/termination recovery state and bounded P2 REST gap-recovery batching before stream health is considered restored.
- Advanced V2 SQLite schema to 2.1.0/user_version 2 with \`stream_events\`.
- Added bounded reconnect source runner and lightweight \`websocket-client\` runtime dependency.
- Source checkpoint only: no runtime service/scheduler, accounting authority, BS, READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-04 — P6 Account Performance V2 P2 acceptance

- Accepted bounded incremental REST ingestion at exact source SHA \`91a14b2e5fa9e7e12cc50516f40f96b89d28f4ff\`.
- VPS validation: py_compile PASS, 18/18 combined P1+P2 focused tests PASS, 47/47 existing Account Intelligence regression PASS.
- Real accepted V1 bootstrap produced 50 trade cursors; a normal no-change P2 smoke used exactly 10 cursor-based requests and processed 0 historical rows.
- Normal \`myTrades\` budget is 10 requests/cycle, gap recovery 20; unseeded symbols fail closed, duplicate pages add zero economics, restart resumes from committed cursor.
- Cashflow overlap/dedupe and failed-batch checkpoint safety PASS.
- No Daily Account Snapshot, canonical V2 runtime state, scheduler/service, accounting authority, BS, READY, PAPER, Telegram, BE, or LIVE-order behavior was activated.

## 2026-10-04 — P6 Account Performance V2 P1 acceptance

- Accepted SQLite/bootstrap foundation at exact source SHA \`767e5d067529110ec96087239f815cc85dc9005b\`.
- VPS isolated validation: py_compile PASS, 10/10 P1 focused tests PASS, 47/47 existing Account Intelligence regression PASS.
- Real accepted V1 evidence bootstrapped locally with 522 trades, 1 cashflow row, 22 inventory seeds and 7 daily seeds; immediate rerun returned \`ALREADY_APPLIED\` with identical counts and zero duplicate groups.
- DB/parent permissions validated as 0600/0700; WAL + foreign keys active; secret scan PASS.
- No canonical V2 runtime state, service, scheduler, accounting authority, BS, READY, PAPER, Telegram, BE, or LIVE-order behavior was activated.

## 2026-10-04 — P7 K6 superseded identity + compact Live production acceptance

- Deployed presentation and Custom Signal runtime SHA `1275ae8355685e323587f45508fb8a345393a3c1`.
- K6 exact-identity lifecycle now terminalizes old opportunities as `SUPERSEDED` when a fresh current reconciliation for the same symbol owns a different opportunity id.
- Production ARKUSDT `CS#000011` became `SUPERSEDED` by `UO-1dfefd3fd97646dfa620` and left the active Live feed.
- Evidence remains durable; supersession is not trading INVALID and does not delete server history.
- Live table reduced to six columns; long Rule text remains in the modal only; banner uses last-event semantics.
- Telegram supersession does not create a new message when no prior real-event message exists.
- Live, health, Account UI/API, Candidate Workspace, and Custom Signal feed all returned HTTP 200; source/runtime parity 5/5 PASS.
- Custom Signal timer active+enabled; tracker result success; `decision_authority=NONE`, `execution_effect=NONE`, no LIVE-order mutation.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_K6_SUPERSEDED-1275ae83-20261003T235125Z/deploy.receipt.txt`.

## 2026-10-04 — P7 K6 identity supersession + compact Live table

- K6 exact-identity alerts now terminalize as `SUPERSEDED` when the old opportunity disappears and a fresh current reconciliation for the same symbol owns a different opportunity id.
- Supersession is lifecycle identity handling, not trading INVALID; evidence remains durable and the old alert leaves the active Live feed.
- Added `last_eval_at`, `superseded_at`, and `superseded_by_opportunity_id` evidence.
- Prevented supersession from creating a new Telegram message when no prior real-event message exists.
- Live table reduced from eight columns to six: Alert, Coin, State, Server Eval, Telegram, Update; long Rule/Web detail remains in the modal.
- Live banner now summarizes the last actual event instead of mixing a historical trigger rule with a current re-armed state.
- No Canonical READY, PAPER, BS decision, BE, or LIVE-order authority changes.

## 2026-10-04 — P7 K6 / Custom distinction production acceptance

- Deployed presentation SHA `fb37efdd8f70f3461e4ffdb475cbced0371eea9c`.
- Live Alert / Signal Notifications keeps one shared P7 surface while distinguishing `K6` vs `CUSTOM` in `Source / Type` and the detail modal.
- K6 remains defined by `BS_CONDITION` / `LIVE_FUNNEL_ONE_CLICK_ALERT`; Candidate Workspace manual alerts remain `CUSTOM`.
- Fixed the double-scroll modal by keeping only the inner detail shell as vertical scroll owner.
- Production sample verified: ARKUSDT = K6/ARMED; ADXUSDT and STXUSDT = CUSTOM/TP1_HIT.
- Live, health, Account UI/API, Custom Signal feed, and Candidate Workspace all returned HTTP 200; source/runtime parity 3/3 PASS.
- No evaluator, trigger, expiry, Telegram, Canonical READY, PAPER, BE, or LIVE-order behavior changed.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_K6_CUSTOM_LABEL-fb37efdd-20261003T233043Z/deploy.receipt.txt`.

## 2026-10-04 — P7 Live K6 / Custom distinction

- Live Alert / Signal Notifications now labels each row as `K6` or `CUSTOM` while preserving one shared P7 feed.
- K6 is derived only from `BS_CONDITION` / `LIVE_FUNNEL_ONE_CLICK_ALERT`; all Candidate Workspace manual alert classes remain `CUSTOM`.
- Detail modal now includes an explicit Source field.
- Fixed nested modal scrolling by keeping a single inner vertical scroll owner.
- No evaluator, trigger, expiry, Telegram, Canonical READY, PAPER, BE, or LIVE-order semantics changed.

## 2026-10-04 — P7 Active Alert Queue production acceptance

- Deployed presentation SHA `7f8f5db762dcd6085da2e088f60a20db55269093` for Candidate Workspace Active Alerts cleanup.
- Candidate Workspace now keeps only active/waiting alerts in its local UI cache; EXPIRED, CANCELLED-after-server-ack, one-shot TRIGGERED, and Custom Plan rows after first trigger are pruned automatically.
- Server evidence/history is preserved; Telegram event-only behavior remains unchanged.
- CANCEL remains fail-closed: local pruning occurs only after the server accepts the cancellation request.
- Independent production audit: HTTP surfaces 200, `fresh-rotation-web` active, Custom Signal timer active+enabled, tracker result success, source/runtime parity 2/2 PASS, active-queue semantics 7/7 PASS.
- Initial deployment attempt rolled back safely because the diff guard included runtime `__pycache__/*.pyc`; retry corrected the guard to compare source files only while remaining fail-closed.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_ACTIVE_ALERT_PRUNE-7f8f5db7-20261003T225943Z/deploy.receipt.txt`.

## 2026-10-04 — P7 Candidate Active Alert Queue cleanup

- Candidate Workspace Saved Alerts is now presented as an Active Alerts queue.
- Local cache automatically removes EXPIRED, CANCELLED, one-shot TRIGGERED, and Custom Plan rows after first trigger so terminal rows do not accumulate.
- Custom Plan lifecycle/evidence continues on the P7 server and Live/Telegram after leaving the waiting list.
- CANCEL is fail-closed: local row is removed only after server queue acceptance; sync failure restores ARMED with CANCEL_SYNC_FAILED.
- Server evidence is never deleted by this UI cleanup; Telegram remains event-only and BS/BE/LIVE authority is unchanged.

## 2026-10-04 — K8 Final Production Acceptance

- Closed the K1–K8 Four-Candidate Funnel / Reconciliation / Proper Alert implementation after final production acceptance.
- Accepted runtime SHA: `ceaf74abb1c35ad6f7f71330fd95d5b946f48f26` for both Web presentation and P7 Custom Signal tracker.
- Exact source/runtime parity: Web 40/40 PASS; Custom Signal 2/2 PASS.
- K1–K6 focused regression 40/40 PASS; ONE/SAND/GLMR/AI regression PASS.
- Live, Candidate Workspace, Live-root, and Custom Signal feed all HTTP 200.
- Primary shortlist slots = 4; selected = 4 at audit; omitted-without-reason = 0; weak padding = NO.
- WHY/BLOCKER/NEXT, existing WIB prior display, one-click blocker alert, durable P7 server evaluation, and Telegram event-only semantics all PASS.
- Six phase deployment receipts present: 6/6 PASS.
- No new decision score, timer, scheduler, alert engine, Telegram topic, Canonical READY/PAPER/BE/LIVE mutation.
- Final receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/SPOT_V4_K8_FINAL_ACCEPTANCE-ceaf74ab-20261003T221341Z/acceptance.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_K8_FINAL_PRODUCTION_ACCEPTANCE_20261004.md`.
- Final status: `PASS_K8_PRODUCTION_ACCEPTANCE`.

## 2026-10-03 — K6 Alert UX Truthfulness

- P7 feed now keeps ARMED server-evaluated notification alerts visible before first trigger.
- Feed schema advanced to 1.2.0 with explicit server evaluation, Web-feed delivery, Telegram delivery, and event-only delivery contract.
- Live Monitor now separates Server Eval / Web / Telegram state; ARMED is shown as event-only wait rather than a sent notification.
- K5 Primary-4 alert buttons rehydrate SERVER ARMED state from the durable server feed after refresh.
- Candidate Workspace wording now identifies P7 server as durable evaluator and browser storage as local UI cache/server mirror.
- K1–K6 focused assertions 40/40 PASS; node check and Python compile PASS.
- No second alert engine, scheduler, timer, Telegram topic, Canonical READY/PAPER/BE/LIVE mutation.
- Release record: `docs/releases/SPOT_V4_K6_ALERT_UX_TRUTHFULNESS_20261003.md`.
- K6 production cutover completed from exact merge SHA `ceaf74abb1c35ad6f7f71330fd95d5b946f48f26`; Web parity 40/40 PASS, Custom Signal parity 2/2 PASS, feed schema 1.2.0 live, ARMED server-feed visibility PASS, Telegram-on-ARM remained NO, and no new timer/scheduler/alert engine/topic was introduced.

## 2026-10-03 — PR-J Legacy GitHub PR Cleanup

- Froze canonical dispositions for legacy open PRs #1, #2, #3, #4, #6, #15, and #90; none is eligible for wholesale merge.
- REBUILT_ELSEWHERE: #1 entry/rearm shadow, #2 storage retention, #4 causal entry timing, #6 persistent opportunity engine.
- ARCHIVED_EVIDENCE: #3 Rise Profile V3.1 noise-overlay research, #15 Counter-BTC Expansion in-sample forensic, #90 setup/regime walk-forward planning branch.
- Current replacements are documented in Generation Rearm V2, production Research Storage Retention V1, current causal entry-timing/S4, and Unified Generation + Sonar S2/S3/S4 paths.
- PR-J is repository hygiene only: no VPS/runtime/scheduler/READY/PAPER/Telegram/BE/LIVE mutation.
- PR-J closure complete: legacy targets #1, #2, #3, #4, #6, #15, and #90 are all closed with `merged=false` after receiving canonical disposition notes.
- Final dispositions: #1/#2/#4/#6 `REBUILT_ELSEWHERE`; #3/#15/#90 `ARCHIVED_EVIDENCE`; open target legacy PR count = 0.
- Unrelated open PRs #716, #717, and #740 were intentionally preserved because they are outside the PR-J target list.
- No runtime, VPS, scheduler, Canonical READY, PAPER, Telegram, BE, or LIVE mutation occurred.
- Release record: `docs/releases/SPOT_V4_PR_J_LEGACY_GITHUB_PR_CLEANUP_20261003.md`.

## 2026-10-03 — PR-I Legacy Research Scheduler Cleanup

- Frozen the scheduler-retirement plan after PR-E/F/G/H adjudication.
- Approved retirement set: SGT3, R1, standalone R2, standalone R3, standalone R4, R4.1, and R5.
- Pre-cutover `sentinelx` crontab contains exactly seven entries and all seven are the approved retirement set; no target process was running at audit time.
- Replacement paths are healthy: Strategy Forward 1,533 registered / 479 decisive / integrity 0; P4 independent holdout 168 rows with legacy-R5 dependency false; S3 gate PASS; S4 active with 19 tracked / 8 forward Entryable / identity 0.
- PR-I will remove only the seven user-cron entries with backup + rollback verification. No source deletion, historical evidence deletion, root/futures scheduler mutation, or trading-authority change.
- PR-I runtime scheduler retirement PASS: all 7 approved legacy `sentinelx` cron entries were removed; current user crontab is empty. Exact pre-cutover crontab backup is preserved for rollback.
- After the old 13:30 UTC schedule boundary, SGT3/R1/R2/R3/R4/R4.1/R5 artifacts remained frozen while Strategy Forward, P4, S3, and S4 refreshed naturally at 13:31 UTC.
- Unified BS timer remains active/enabled; no root/futures scheduler mutation, runtime source mutation, or research-history deletion occurred.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/pr_i_scheduler_cleanup_20261003_1328/deploy.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_PR_I_LEGACY_RESEARCH_SCHEDULER_CLEANUP_20261003.md`.

## 2026-10-03 — K5 One-Click Blocker Alert

- Added `BS_CONDITION / BLOCKER_CLEARED` to the existing P7 custom-signal intake/tracker for K4 blocker alerts.
- Live Primary-4 cards can now ARM ALERT using exact `opportunity_id` and K4 blocker/next evidence.
- Added reconciliation-only candidate alert snapshots so blocker evaluation does not fetch Binance price or refresh the market-mover universe.
- Existing P7 timer, durable intake, Live notification feed, and Custom Signal Telegram route are reused; no second alert engine or scheduler.
- ARMED remains Telegram-silent; Telegram is sent only after the server confirms an actual blocker-cleared event.
- Triggered K5 Telegram text explains previous blocker, trigger preset, current disposition/blocker/NEXT, and Canonical READY state.
- K1–K5 focused assertions 34/34 PASS; exact-identity reconciliation-only canary PASS.
- No Canonical READY/PAPER/BE/LIVE mutation; decision authority and execution effect remain NONE.
- Release record: `docs/releases/SPOT_V4_K5_ONE_CLICK_BLOCKER_ALERT_20261003.md`.
- K5 production cutover completed from exact merge SHA `edeb7b543bff13f6ac56672bb99abd8d4459b7ea`; Web parity 40/40 PASS, Custom Signal parity 2/2 PASS, exact-identity reconciliation-only evaluation PASS, arming remained Telegram-silent, and no new timer/scheduler/alert engine/topic was introduced.

## 2026-10-03 — K4 WHY / BLOCKER / NEXT Normalization

- Added server-side normalized operational explanation for every protected reconciliation row.
- Specific blocker conditions now outrank generic phase-propagation codes; positive/provenance markers are excluded from blocker fallback.
- Live Primary-4 and secondary reconciliation rows now render WHY / BLOCKER / NEXT from the shared read model.
- Reconciliation schema advanced from 1.1.0 to 1.2.0.
- K1+K2+K3+K4 focused assertions 23/23 PASS; live-data dry-run PASS.
- No new score, market fetcher, alert engine, or Canonical READY/PAPER/Telegram/BE/LIVE mutation.
- Release record: `docs/releases/SPOT_V4_K4_WHY_BLOCKER_NEXT_NORMALIZATION_20261003.md`.
- K4 production cutover completed from exact merged SHA `36a97971a7bb627fad41b37cb204c92eba256a32`; 40/40 Web release parity PASS, schema 1.2.0 live, WHY/BLOCKER/NEXT present on every protected row, Primary-4 4/4 at cutover, omission guard 0.

## 2026-10-03 — K3 Window-Aware Live Funnel

- Added an in-place Live Monitor funnel driven by the K2 candidate reconciliation read model.
- Added frozen WIB session-prior context for A/B/C/D windows; explicitly context-only, not BUY/NO-BUY authority.
- Added expandable current context from existing Live-root BTC, USDT.D, Rotation, Flow, and BTC-volatility fields; unavailable canonical breadth/macro fields are shown as unavailable rather than synthesized.
- Added combinable Quick Lens controls and Four Priority cards while preserving all four K2 slots; non-matching Primary cards are dimmed, not removed.
- Added Watch/Reentry/Captured/Not Now protected-candidate strip with K2 omission/exclusion reasons.
- Candidate Workspace handoff now carries exact `opportunity_id` when available.
- No new market fetcher, shadow, score, scheduler, Canonical READY/PAPER/Telegram/BE/LIVE mutation.
- Release record: `docs/releases/SPOT_V4_K3_WINDOW_AWARE_LIVE_FUNNEL_20261003.md`.
- K3 production cutover completed from exact merged SHA `cc3b7fe6d9deb4ee0d201eb1d3726a68e2ba9836`; Web release parity 40/40 PASS, index/JS/Live-root HTTP 200, Primary-4 4/4 at cutover, omission guard 0, authority remained NONE.

## 2026-10-03 — PR-H Sonar S4 Generation → Entryable Timing Activation

- S3 dependency gate is satisfied: 3 genuine generation challengers, current canonical comparisons available, exact Phase4 join parity, and zero lineage/identity defects.
- Added research-only `SPOT_V4_SONAR_GENERATION_ENTRY_TIMING_V1` to measure Sonar→Generation and Generation→Entryable latency, signed `MOVE_CONSUMED_PCT`, remaining room to the primary +4 objective, and forward Entryable→+4 timing.
- S4 candidate identity is exact opportunity_id + generation_id; comparison classes are S3_CHALLENGER and CANONICAL_COMPARISON. Symbol-only fallback is forbidden.
- First materialization is baseline-only: pre-activation ENTRYABLE states are not retroactively counted as forward conversions.
- Integrated S4 after S3 in the existing External Intelligence sidecar chain. No new scheduler, timer, or market request.
- Predeploy: Python compile PASS, focused assertions 5/5 PASS, live first-activation dry-run PASS.
- Current dry-run baseline: 7 tracked generations = 3 challengers + 4 canonical comparisons; identity failures 0; first-cycle forward events 0.
- No Opportunity/Generation/Entry creation, no READY/PAPER/Telegram/BE/LIVE mutation, and no automatic promotion.
- PR-H runtime cutover completed from exact merged SHA `8b49313b24283db783fd06c91d07997583c26223`; runtime parity 3/3 PASS with no service restart, scheduler, timer, or market request added.
- Natural first activation created S4 at `2026-10-03T12:29:46.118258Z` with 11 tracked generations (4 challengers / 7 canonical comparisons), identity failures 0, and forward events 0.
- By `2026-10-03T13:16:13.109737Z`, S4 had 19 tracked generations, 7 forward Entryable observations, 0 identity failures, and 15 cumulative events.
- Parent Unified BS service completed successfully (`Result=success`, `ExecMainStatus=0`).
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PR_H_SONAR_S4-8b49313b-20261003T122221Z/deploy.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_PR_H_SONAR_S4_ACTIVATION_20261003.md`.

## 2026-10-03 — K2 Omission Guard + Primary Four Selector

- Added deterministic four-slot Primary-4 selection to the K1 reconciliation read model.
- Every protected row outside Primary-4 now has an explicit exclusion reason; omitted-without-reason must remain zero.
- Empty slots remain empty instead of padding with non-current or disqualified candidates.
- Selection is semantic lexicographic ordering, not a new trade score.
- K1+K2 focused assertions 10/10 PASS; ONE/SAND/GLMR/AI regression PASS.
- Current VPS read-only validation: 88 protected rows, 4 selected, zero silent omissions.
- No canonical trading-authority mutation, scheduler, or new market fetch.
- K2 production cutover completed from exact merged SHA `b2b6eb9714166df3809d5002ea6c92cc4b434c16`; 40/40 Web release hash parity PASS, Live root HTTP 200, 4/4 Primary slots selected at cutover, zero silent omissions, authority remained NONE.
- Release record: `docs/releases/SPOT_V4_K2_OMISSION_GUARD_PRIMARY4_20261003.md`.

## 2026-10-03 — PR-G Sonar S3 Persistent Generation Forward Completion

- Classified the persistent `new_generation_challenger=0` result as a semantic observer defect, not a lack-of-sample result.
- Found the contract mismatch: Phase4 publishes research generation identity at `context.generation.generation_id`, while S3 v1.0 read `context.generation_id`.
- Advanced S3 schema `1.0.0 -> 1.1.0`; nested Phase4 generation identity is authoritative with legacy top-level fallback and mismatch fail-closed handling.
- Added explicit `phase4_active_research_without_generation_id_count`, `gate_status`, and generation-source evidence.
- Live-data dry-run recovered 3 genuine `NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY` cases: LPTUSDT, CVXUSDT, and BIGTIMEUSDT.
- Dry-run: 120 S2 lineages, 33 opportunity groups, 33 exact Phase4 joins, 5 canonical-generation groups, 3 challengers, 0 active-generation ID gaps, 0 identity collisions.
- Historical S3 event log already contains 12 distinct `CANONICAL_GENERATION_BOUND` comparison cases; history is not rewritten.
- Predeploy validation: Python compile PASS, focused semantic assertions 5/5 PASS, live-data dry-run PASS.
- No Entry/Qualification/READY/PAPER/Telegram/BE/LIVE mutation, no market request, no generation creation, no automatic promotion. S4 remains not started.
- PR-G runtime cutover completed from exact merged SHA `7296c888f3416233bbc2f6e404a2bb3bbcb22be3`; runtime hash parity 2/2 PASS with no service restart, scheduler change, market request, or S4 activation.
- The next natural Unified BS cycle evaluated S3 v1.1.0 at `2026-10-03T11:51:22.280687Z`: 120 S2 lineages, 32 opportunity groups, 32 exact Phase4 joins, 3 genuine challengers, 0 active-generation ID gaps, and 0 identity collisions.
- Natural gate: `PASS_GENUINE_CHALLENGER`; verdict: `PASS_S3_GENUINE_GENERATION_EVIDENCE`.
- PR-G is complete. PR-H remains separate and S4 is still NOT_STARTED.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PR_G_SONAR_S3-7296c888-20261003T114635Z/deploy.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_PR_G_SONAR_S3_FORWARD_GATE_COMPLETION_20261003.md`.

## 2026-10-03 — K1 Candidate Reconciliation Read Model

- Added presentation-only `SPOT_V4_CANDIDATE_RECONCILIATION_READ_MODEL_V1` for the PR #723 four-candidate funnel.
- Reconciles Unified Opportunity (Pure BS / Fresh Rotation / Fast Strength), current Canonical Plan/READY, Early Evidence/Sonar, recent READY history, and market-wide gainers before shortlist narrowing.
- Preserves exact `opportunity_id` identity and refuses ambiguous symbol-only merges when multiple current opportunities exist.
- Every protected row receives an explicit current disposition; K1 deliberately leaves Primary-4 selection inactive for K2.
- Exposed additively through `/api/v3/live-root.candidate_reconciliation`; existing UI remains unchanged.
- No canonical READY/PAPER/Telegram/BE/LIVE mutation and no new scheduler/alert engine.
- K1 runtime cutover completed from exact merged SHA `a251aaecf316671e49a30a8df9306f1a8f6ed765`; 40/40 Web release hash parity PASS, Live root HTTP 200, 86 protected rows at cutover, Primary-4 still disabled.

## 2026-10-03 — PR-F FAST_PULLBACK P4 Holdout Resolution

- Resolved the P4 independent-holdout dead path without adding a scheduler, timer, market fetch, or decision authority.
- Preserved the frozen 2026-10-02 watermark and H0/H1/H2 hypotheses; development baseline remains H0 2/16, H1 2/8, H2 2/4.
- Replaced the legacy R5 holdout dependency with current `SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1` + immutable Canonical READY exact identity/features.
- Integrated P4 as a downstream sidecar after Strategy Forward Validation on the existing Strategy Matrix cadence.
- Exact post-watermark integrity requires signal/generation/opportunity/plan identity parity. Legacy preregister rows before the watermark are excluded before the forward integrity gate.
- Current-data dry-run: 1,078 FAST_PULLBACK source registrations; 920 pre-watermark; 158 independent holdout rows; H1 111 registered; H2 24 registered; 0 source-contract failures; 0 integrity failures.
- Decisive holdout remains immature: H0 1 decisive (0 TP1 / 1 STOP), H1 0, H2 0. Promotion remains blocked.
- Focused direct tests 11/11 PASS and Python compile PASS.
- PR-F runtime cutover completed from exact merged SHA `9498abfb5f378ba6179d41bcefef43f59ecf8fd5`; 3/3 runtime hash parity PASS with no service restart, new scheduler, or new market request.
- Natural Unified BS cadence refreshed P4 to schema 1.1.0 at `2026-10-03T11:29:54.252926Z`: 1,078 FAST_PULLBACK source registrations, 920 pre-watermark excluded, 158 independent holdout rows, source-contract failures 0, integrity failures 0.
- Holdout remains immature: H0 158 registered / 1 decisive (0 TP1, 1 STOP), H1 111 / 0 decisive, H2 24 / 0 decisive. Promotion remains blocked.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PR_F_FAST_PULLBACK_HOLDOUT-9498abfb-20261003T112122Z/deploy.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_PR_F_FAST_PULLBACK_HOLDOUT_RESOLUTION_20261003.md`.

## 2026-10-03 — PR-E R1→R5 Promotion Chain Disposition

- Adjudicated SGT3/R1/R2/R3/R4/R4.1/R5 against the latest forward cohort and current Strategy Forward Validation.
- R4 remains 6 TP1_FIRST / 21 STOP_FIRST = 22.22%; waiting to 30 decisive cannot rescue the aggregate frozen 65% hypothesis.
- R5 has 28 members / 26 decisive / zero cells passing gate. FAST_PULLBACK is 3/20 = 15%; even ten consecutive wins would only reach 13/30 = 43.33%.
- The apparent R5 FAST_BREAKOUT 2/3 small-N result is contradicted by current-system Strategy Forward Validation: FAST_BREAKOUT 46/85 = 54.12%, below the 65% gate.
- Current Strategy Forward Validation has 1,512 registrations / 479 decisive / zero passing cells and is already invoked from the existing Strategy Matrix cadence with no new timer/shadow.
- Disposition: SGT3 RETIRE; R1 RETIRE; R2/R3/R4 MERGE_INTO_UNIFIED_BS semantics already subsumed; R4.1 RETIRE; R5 RETIRE.
- Promotion hypothesis: REJECTED. No strategy/profile promotion and no canonical/PAPER/Telegram/BE/LIVE mutation.
- Cron removal is intentionally deferred to PR-I after PR-F/PR-G dispositions.
- Release record: `docs/releases/SPOT_V4_PR_E_R1_R5_PROMOTION_CHAIN_DISPOSITION_20261003.md`.

## 2026-10-03 — PR-D Phase10C Blocker Conversion Adjudication

- Reviewed latest Phase10C conversion evidence: 11,704 eligible research opportunities, 1,063 converted READY (9.08%), 232 ever hard-blocked (1.98%).
- Classified `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE` as `EXPECTED_WAIT`; current median conversion is 9.90 minutes with 20.47% eventual READY conversion.
- Classified `MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP` and `GEOMETRY_NOT_ENTRYABLE` as `PROTECTIVE`; both show later causal requalification rather than permanent blocking.
- Classified `STRUCTURAL_RETEST_REQUIRED` as `EXPECTED_WAIT`, not proven overblocking: 5,298 cohort, 144 eventual READY (2.72%), median conversion 182.81 minutes, 1,609 blocker-changed records, 270 reappearances.
- Exact converted PAPER join for `STRUCTURAL_RETEST_REQUIRED`: 29 CLOSED_TP1 / 33 CLOSED_PRE_TP1_FAILURE / 30 CLOSED_INVALID = 31.52% economic TP1 across 92 terminal rows.
- Current Phase10C evidence cannot measure never-READY market path for every blocked opportunity; the existing FAST mover false-negative tracker intersection contains converted READY rows only, so low conversion rate alone is not evidence of overblocking.
- Classified `THESIS_15M_INVALIDATED` and pre-activation no-retroactive-entry as `PROTECTIVE`; `PHASE3_GEOMETRY_INCOMPLETE` as `EXPECTED_WAIT`.
- Hard `ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS` remains `PROTECTIVE`; `CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED` is a `DATA_DEFECT` when present and must be repaired, never bypassed.
- Confirmed overblocking: none. Confirmed semantic defect: none. No threshold relaxation, READY/PAPER/Telegram/BE/LIVE mutation.
- Release record: `docs/releases/SPOT_V4_PR_D_PHASE10C_BLOCKER_CLASSIFICATION_20261003.md`.

## 2026-10-03 — PR-C Trigger Multiplicity Economic Evaluation

- Re-audited repeated READY trigger xN evidence using owner-level exact multiplicity and economic PAPER outcomes.
- Found V1.1 evidence-integrity defect: `CLOSED_PRE_TP1_FAILURE` was counted as `WAIT`, inflating TP1/INVALID-only xN rates.
- Patched Trigger Evaluation schema to 1.2.0 with additive economic decisive/failure fields while preserving legacy compatibility metrics.
- Current event-level economic TP1 rates: x2 51.85%, x3 50.00%, x4 63.64%; previous TP1/INVALID-only values were 77.78%, 80.00%, 87.50%.
- Exact owner-level economic TP1 rates are non-monotonic: x1 22.88%, x2 54.29%, x3 20.00%, x4+ 60.00%; xN is therefore not a linear confidence score.
- Repeated-trigger cohorts are predominantly FAST and x3/x4+ remain small-N; current strategy/profile fields are null under unpromoted contracts.
- Disposition: keep xN as persistence/requalification research evidence; reject automatic BUY, leverage increase, re-entry, and strategy promotion.
- Predeploy validation: Python compile PASS, focused PRE_TP1 economic test PASS, isolated full 87-event patched projection PASS.
- Runtime cutover completed from exact merged SHA `27ce13ece189ab9161f49d6185425f2761fc381f`; runtime script hash parity PASS, no service restart.
- Natural post-deploy cycle produced schema 1.2.0 with 87 economic decisive trigger events, 31 PRE_TP1_FAILURE, WAIT=0, and overall economic TP1 rate 51.724138%.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_PR_C_TRIGGER_MULTIPLICITY-27ce13ec-20261003T102334Z/deploy.receipt.txt`.
- Release record: `docs/releases/SPOT_V4_PR_C_TRIGGER_MULTIPLICITY_EVALUATION_20261003.md`.

## 2026-10-03 — PR-B Sonar Forward Validation Manual Review

- Adjudicated the mature Sonar Forward Validation V1 cohort; sample gate is no longer the blocker.
- Current calibration cohort: 20,097 resolved, 377 actionable resolved, 2,604 hard-control resolved, actionable +3 precision 36.60%.
- CHASE remains a hard control despite +3 hit rate 50%: average MFE +4.41% versus average MAE -5.92%, mean structural risk ~10%, and most newer CHASE rows have 15m structure fail while 5m execution remains active.
- Found material conditional-selection and symbol-dependence risk in CHASE; no broad delayed-registration or obvious future-outcome registration defect in the reviewed forward evaluator.
- Full canonical market-regime stratification is not present in this V1 cohort, so promotion remains blocked.
- Final PR-B disposition: `RECALIBRATE`; keep Sonar as research/detection evidence, reject direct Sonar/CHASE entry promotion, preserve all BS/BE authority boundaries.
- Release record: `docs/releases/SPOT_V4_PR_B_SONAR_FORWARD_VALIDATION_REVIEW_20261003.md`.

## 2026-10-03 — P0 Performance History Integrity

- Added read-only economic-history projection for every Signal Dev PAPER row before Web Performance evidence is computed.
- Current runtime forensic: 652 PAPER rows = 651 projected economic closed + 1 open; 109 older rows without persisted position_state are explicitly marked LEGACY_DERIVED.
- Modern persisted position_state / position_closed_at must match the first-causal-close projection or Web evidence fails closed.
- /api/v2/performance now exposes economic_history_denominator, economic open/ready count, economic TP1 metrics, legacy-derived count, and the performance_integrity block while preserving existing compatibility fields.
- Lane/regime invalid-first evidence now uses the economic projection when a legacy persisted state is absent.
- BIGTIME BSP-de0b0e003acf43490e0840b4 remains CLOSED_TP1 economically with later INVALID observation; execution-qualified TP1 semantics remain unchanged.
- Predeploy branch validation: Python compile PASS, focused semantic checks 5/5 PASS, full 652-row runtime projection PASS with 0 unprojected rows.
- No Canonical READY, PAPER producer, plan/target, Telegram, BE, LIVE order, market-fetch, or scheduler mutation.
- Runtime cutover completed at exact merged SHA `5010adcdc480f313b4989e5055369c9ba92dcaa7`; active presentation symlink and both modified file hashes match the merged source.
- Post-deploy API integrity PASS: 652 producer rows = 651 economic-history rows + 1 open/ready, 109 legacy-derived, 0 duplicate IDs, 0 unprojected rows.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P0_PERFORMANCE_HISTORY_INTEGRITY-5010adcd-20261003T095233Z/deploy.receipt.txt`.
- Release record: docs/releases/SPOT_V4_P0_PERFORMANCE_HISTORY_INTEGRITY_20261003.md.

## 2026-10-03 — P0 Economic Close Freeze

- Fixed Signal Dev PAPER economic-state ordering so the first causal close event owns the position result.
- Under FULL_TP1_V1, a later observation invalidation can no longer rewrite an earlier 100% TP1 close from CLOSED_TP1 to CLOSED_INVALID.
- Preserved conservative invalid-first semantics for exact same-timestamp TP1/invalidation.
- Added natural-cycle reconciliation for persisted producer rows with overwritten derived position state; predeploy audit found 91 CLOSED_INVALID -> CLOSED_TP1 corrections.
- Legacy rows without persisted position_state are intentionally not rewritten by this emergency migration.
- Canonical READY/plan/targets, fill data, observation history, BE and LIVE orders remain unchanged.
- Targeted Signal Dev suite: 22/22 PASS.
- Release record: docs/releases/SPOT_V4_P0_ECONOMIC_CLOSE_FREEZE_20261003.md.

## 2026-10-03 — P7 Telegram event-only correction

- Corrected Custom Signal Telegram semantics: alert registration/ARMED no longer sends a Telegram message.
- First delivery now requires server-confirmed trigger evidence; PRICE/MOVE/BS_ENTRY send on TRIGGERED and CUSTOM_PLAN sends on OPEN.
- Post-trigger lifecycle updates continue editing the same Telegram message.
- Pre-trigger CANCELLED/EXPIRED produce no Telegram delivery.
- Added bounded cleanup for legacy ARMED-on-create Telegram messages using Bot API deleteMessage while preserving lifecycle/audit state.
- Preserved Signal Dev isolation, `decision_authority=NONE`, `execution_effect=NONE`, and no BE/LIVE-order mutation.

## 2026-10-03 — P0 Signal Execution Safety Repair

- Emergency repair after forward Signal Dev evidence showed stale immutable plans could be admitted near or at their old TP1.
- Added fail-closed Binance Spot current-price execution geometry gate before new PAPER admission/Telegram: remaining TP1 edge must be >=4%, effective TP1 RR >=2R, price above invalidation and below TP1.
- Added second first-forward-1m fill guard; invalid geometry becomes EXECUTION_REJECTED with no PAPER fill.
- Signal Dev Telegram now distinguishes Waktu sinyal from Plan dibuat, labels immutable Entry plan, and shows current/fill execution edge + RR.
- Signal Performance TP1 KPI now uses fill-qualified execution TP1 rather than absolute target touch alone; immutable plan hits remain observation evidence.
- Canonical BS plan/READY remains immutable; BE and LIVE orders unchanged.
- Release record: docs/releases/SPOT_V4_P0_SIGNAL_EXECUTION_SAFETY_REPAIR_20261003.md.

## 2026-10-03 — P7 ALERT-3 Custom Signal Telegram + Lifecycle V1

- Added durable server intake for every Candidate Workspace manual alert: PRICE, MOVE, BS_ENTRY and CUSTOM_PLAN.
- Added dedicated Custom Signal Telegram topic provisioning in the same BS Telegram chat while preserving the existing Signal Dev topic.
- Added one-message Telegram lifecycle: first send uses the Custom Signal thread; material updates use editMessageText on the same message ID.
- Added full LONG/SHORT Custom Plan TP1..TP10 + invalidation tracking on closed Binance Spot 1m bars; same-bar TP+SL resolves conservatively SL-first.
- Simple PRICE/MOVE/BS_ENTRY alerts remain notification-only and do not receive synthetic TP/SL geometry.
- Added SPOT_V4_CUSTOM_SIGNAL_EVALUATION_V1, latest_feed.json, and a Live Monitor Custom Signal Notifications panel.
- Custom Signal state/evaluation is isolated under research/spot_v4_custom_signal_v1; signal_dev_mixed=false.
- Web manual-event endpoint is strict and same-origin guarded; presentation service only receives bounded write access to intake and never receives Telegram credentials.
- Added dedicated systemd tracker service/timer at 60-second cadence.
- Focused tests passed; P7 scoped regression 94/94 PASS; isolated durable preview, cross-origin rejection and Chromium Live panel PASS.
- No BS/READY/PAPER/Signal Dev/BE/LIVE-order authority mutation.
- Production cutover pending exact merged SHA.

## 2026-10-03 — P6 A5 Account Performance UI V1

- Added separate read-only `/account` surface for actual Binance Account Performance.
- Added whitelisted `/api/v2/account/performance` read model.
- Displays NAV, cash, held assets, daily/weekly/monthly realized PnL, deposit, WD, daily PnL series, and scope/blocker information.
- Signal Performance and Account Performance remain separate evidence domains.
- PR #694; deploy SHA `babdfd7a964d1726a994a3c8540b9bea6e437aa8`.
- UI tests 4/4 PASS; web regression 17/17 PASS; source/runtime parity 5/5 PASS.
- Static account page already deployed; FastAPI route/API activation requires operator-authorized restart of `fresh-rotation-web.service`.
- No service restart or scheduler change performed.

## 2026-10-03 — P6 Account Performance V1

- Simplified Account Intelligence reporting around current NAV, deposits, withdrawals, and realized trade result.
- Daily = current WIB calendar day; weekly = Monday-to-date WIB; monthly = calendar month-to-date WIB.
- Current-price < $1 symbols are excluded from detailed realized trade-PnL but remain in NAV.
- Current-price >= $1 symbols use full fromId=0 trade history and moving weighted average cost; unverifiable symbols are explicitly excluded rather than estimated.
- Deposit remains external capital in, never trading profit.
- Withdrawal remains external capital out, never trading loss.
- Implementation PR #692; runtime SHA `e43a40f3bff688ee03492ed0f8d30b49919934d7`.
- Runtime tests 5/5 PASS; source/runtime parity 3/3 PASS.
- A4.2.2 Dividend/Dust forensic retained as non-blocking research.
- No service restart, scheduler change, or execution-authority mutation.

## 2026-10-03 — P6 A4.2.2 dividend and dust forensic

- Live A4.2.1 passed with 6 total pre-window cashflow events but 0 events for the 10 unresolved candidate assets.
- Added `SPOT_V4_BINANCE_ACCOUNT_DIVIDEND_DUST_FORENSIC_V1@1.0.0`.
- Asset Dividend is scanned per candidate in 89-day segments; numeric direction is retained but not interpreted without documented semantics.
- Dust applies only explicit `fromAsset.amount` outflow and remains PARTIAL due the endpoint's recent-100-record limit.
- Implementation PR #688; runtime SHA `e294b614e379b969c46701281b077a9ebad68d10`.
- Runtime tests 4/4 PASS; source/runtime parity 3/3 PASS.
- Realized PnL remains disabled; no service/scheduler/execution mutation.

## 2026-10-03 — P6 A4.2.1 pre-window cashflow forensic

- Live A4.2 passed: 27/27 alternate pairs covered, 0 alternate trade events, all 10 quantity gaps remain.
- Candidate pre-window trades extend up to 162.85 days before the accounting-window start.
- Added `SPOT_V4_BINANCE_ACCOUNT_PREWINDOW_CASHFLOW_FORENSIC_V1@1.0.0`.
- Bounded 179-day pre-window scan; deposit/withdraw segmented at 89 days; universal transfer capped by current 180-day recency.
- Implementation PR #684; runtime SHA `ef93606a0a784070f334ae003c5a3881fa9e1b0e`.
- Runtime tests 3/3 PASS; source/runtime parity 3/3 PASS.
- Realized PnL remains disabled; no service/scheduler/execution mutation.

## 2026-10-03 — P6 A4.2 canonical Binance symbol normalization

- Second live A4.2 run failed cleanly on valid Binance Spot symbol `REU`.
- Current exchangeInfo shows Spot symbols can be 3 characters and can contain Unicode alphanumeric asset names.
- Replaced fixed ASCII symbol regex with bounded Unicode-alphanumeric validation.
- Current TRADING Spot universe validates 1372/1372.
- PR #681; runtime SHA `b8cb20d95c415558c77e758fa3ab44cf9d12189f`.
- Runtime focused tests 22/22 PASS; source/runtime parity 1/1 PASS.
- No service restart, scheduler change, or execution-authority mutation.

## 2026-10-03 — P6 A4.2 four-character symbol validator fix

- Live A4.2 failed on valid Binance Spot symbol `ARBU` because shared symbol validation required length >= 5.
- Binance exchange metadata confirms `ARBU` is TRADING, base `ARB`, quote `U`.
- Shared Spot symbol validator now accepts 4..30 uppercase alphanumeric identifiers.
- A4.2 runner now catches trade-parser failures and emits controlled fail-closed output.
- PR #678; runtime SHA `3b40c21fe7bf5e9d6cfc73aaa14b45d2c1041e3e`.
- Runtime focused tests 18/18 PASS; source/runtime parity 2/2 PASS.
- No service restart, scheduler change, or execution mutation.

## 2026-10-03 — P6 A4.2 alternate-pair forensic

- A4.1.1 deterministic coverage passed for 47/47 target symbols.
- All 10 unresolved trade-basis assets have alternate currently-active Spot base pairs; 27 alternate pairs total.
- Added `SPOT_V4_BINANCE_ACCOUNT_RECONCILIATION_ROOT_CAUSE_V1@1.0.0`.
- Implementation PR #676; runtime SHA `3612d1ad95e5fc218c0c1a4c72254e5d0270eabd`.
- Focused tests 3/3 PASS; source/runtime parity 3/3 PASS.
- Quantity forensic only; realized PnL remains disabled.
- No service restart, scheduler change, or execution-authority mutation.

## 2026-10-03 — P6 A4.1.1 deterministic fromId prefix repair

- Replaced ambiguous recent-`myTrades` completeness inference with deterministic `fromId=0` prefix pagination.
- Schema bumped to `SPOT_V4_BINANCE_ACCOUNT_OPENING_BASIS_EVIDENCE_V1@1.1.0`.
- Implementation PR #674; deploy SHA `7236180deba83ab7da8ec76b7e1441ec9b760838`.
- Focused tests 9/9 PASS; source/runtime parity 2/2 PASS.
- Bounded at 120 trade requests and 10 prefix pages per symbol.
- Realized PnL remains disabled; no service/scheduler/execution mutation.

## 2026-10-03 — P6 A4 aligned cohort live acceptance

- Canonical aligned refresh passed with A2/A3.2 temporal delta = 0 ms.
- A3.1 fully covers A3.2; A3.2 completed 103/103 candidate symbols with 516/516 unique fill IDs.
- A4.0 and A4.1 both PASS on the aligned cohort.
- Strict A4.2 diagnostic found 10 trade-derived basis candidates but 0 quantity reconciliations.
- Realized PnL remains blocked for all assets.
- Next: P6 A4.2 Reconciliation Root-Cause Forensic.

## 2026-10-03 — P6 A4 temporal-alignment repair

- Forensic review found A2 holdings were ~3h09m older than A3.2 window end.
- Previous A4.0 residual classifications are not accounting-grade and are deprecated.
- A4.0 schema 1.1.0 now hard-gates A2/A3.2 alignment and filters A3.1 to the exact trade window.
- Repair PR #670 / runtime SHA `bafd13ee9d6df990afc15baafefc991e7a0fc271`.
- Added aligned root refresh wrapper in PR #671 / SHA `09c471589c3cace2ed4d312305e92e960db0c54d`.
- No service restart, scheduler change, or execution-authority mutation.

## 2026-10-03 — P6 A4.1 opening-basis evidence deployed

- Added `SPOT_V4_BINANCE_ACCOUNT_OPENING_BASIS_EVIDENCE_V1@1.0.0`.
- Implementation PR #668; exact runtime SHA `62e9106ad77f9c912cd6face5b35936effa9d2fc`.
- Focused tests 6/6 PASS; source/runtime parity 3/3 PASS.
- Bounded older Spot fill probe plus Flexible Earn subscription/redemption/reward history.
- Subscription/redemption are provenance-only; rewards are potential economic inflows.
- Realized PnL remains disabled.
- Live root acceptance pending due SentinelX sudo allowlist.

## 2026-10-03 — P6 A4.0 Accounting Reconciliation Gate live acceptance

- Added and deployed read-only `SPOT_V4_BINANCE_ACCOUNT_ACCOUNTING_RECONCILIATION_GATE_V1@1.0.0`.
- Exact runtime SHA: `f8d32e237c4398e2d0537833ce1b03366843bb30`.
- Source/runtime parity 3/3 PASS; focused tests 9/9 PASS.
- Live artifact classified all 50 traded base assets: 2 zero-opening diagnostics, 9 opening-cost unknown, 39 negative residual.
- `realized_pnl_ready=false`; no realized-PnL number is emitted.
- No service restart, scheduler change, order/cancel/transfer/withdrawal, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Next: P6 A4.1 Opening Basis + Non-Trade Flow Evidence.

## 2026-10-03 — P6 A3.2 final live acceptance

- P6 A3.2 Account Trade/Fill Ledger reached final live PASS.
- Bounded candidate coverage: 103/103; 516 fills; 516/516 unique event IDs.
- BUY/SELL reconciliation: 233 + 283 = 516.
- Account-wide historical-symbol completeness remains false by design.
- No order, transfer, withdrawal, BS, READY, PAPER, Telegram, BE or LIVE mutation.
- Next phase: P6 A4 Accounting Reconciliation, gated by opening cost-basis and non-trade-flow reconciliation.

## 2026-10-03 — P6 A3.2 bounded symbol-backlog repair

- First live A3.2 run exposed `SYMBOL_BUDGET_EXCEEDED:103>40` before trade-history ingestion.
- Splits discovery safety from per-run workload: max 200 discovered symbols, 40 queried symbols/run, 80 `myTrades` requests/run.
- Adds resumable `PARTIAL_A3_2_SYMBOL_BACKLOG` state with a frozen time window.
- Completed symbols are skipped on subsequent runs; `--reset-progress` explicitly starts a new cohort.
- Exact runtime deploy SHA: `98cacb56885c2b42ca0f874866ab30c4d645fbac`.
- Runtime parity 3/3 PASS; focused tests 13/13 PASS; no service restart or scheduler change.
- P6 A4 remains blocked pending A3.2 live acceptance.

## 2026-10-03 — Candidate Workspace Lightweight Charts V1 production active

- Exact-SHA cutover passed for `febf84d2f496ab49d75760943e415c13f5471cd4`.
- Production presentation is now `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/febf84d2f496ab49d75760943e415c13f5471cd4`; rollback target is Chart Layout V1 `95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59`.
- TradingView Lightweight Charts 5.2.1 runtime assets, Unicode workspace, alert source, 5M/15M/1H endpoints, browser Binance=0 and SEB watermark all passed post-deploy verification.
- Independent Chromium production QA passed wheel zoom, drag pan, mobile timeframe change and preserved 1:2 chart geometry.
- Production vendor resource measured 63,243 bytes transfer, 62,943 bytes encoded and 197,922 bytes decoded; one local bundle is shared by all three charts.
- Direct browser Binance/CDN runtime requests remain 0; no BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_LWC_V1-febf84d2-20261002T221810Z/deploy.receipt.txt`.
- ALERT-3 remains HOLD.

## 2026-10-03 — P6 A3.1 live acceptance COMPLETE

- Repaired A3.1 30-day live run now passes: `PASS_A3_1_CASHFLOW_LEDGER` / `PASS_P6_A3_1_CASHFLOW_LEDGER`.
- Runtime artifact integrity checks pass: unique event identity, source-count reconciliation, strict A1 permission recheck, and internal-transfer classification.
- Live cohort contains 0 deposits, 0 withdrawals, and 1 Spot-adjacent internal transfer; no account nominal amounts are committed to Git.
- P6 A3.1 is now COMPLETE.
- Next account-intelligence tranche is explicitly named `P6 A3.2 Account Trade/Fill Ledger` to distinguish it from the existing `A3.2 Expected Move` research component.

## 2026-10-03 — Candidate Workspace Lightweight Charts V1

- Replaced the hand-drawn Candidate Workspace candlestick renderer with locally vendored TradingView Lightweight Charts 5.2.1.
- Added wheel zoom, drag pan, pinch zoom, price/time scale drag, crosshair and auto-resize.
- Preserved the operator-approved 5M/15M-left + 1H-right layout and all six independent timeframe selectors.
- Preserved SnR using price lines and HH/HL/LH/LL using v5 series markers from the existing presentation-only projection.
- Browser market data remains backend-only; direct Binance and CDN runtime requests remain 0.
- Vendored bundle is 197922 bytes uncompressed, about 62 KB gzip, SHA256 e21cc5caa0226ef30bd8549c50b9ef926615f2a4ee6b4e486353477a55f598cf.
- Included Apache-2.0 LICENSE and TradingView NOTICE; visible attribution/link and chart attribution logo remain enabled.
- Scoped regression 84/84 PASS; Chromium desktop/mobile, wheel zoom, drag pan and timeframe switch PASS.
- No BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation.
- Production cutover pending exact merged SHA.

## 2026-10-03 — P6 A3.1 empty-transfer compatibility runtime cutover

- PR #656 merged and exact SHA `b7f6eb79bc1977febfa64064c6fc8b6824849ee9` deployed to A3.1 runtime.
- Source/runtime parity 3/3 PASS; focused tests 13/13 PASS; py_compile and wrapper syntax PASS.
- No service restart or scheduler change.
- Live 30-day root rerun remains the acceptance gate; A3.2 remains NOT STARTED.

## 2026-10-03 — P6 A3.1 empty universal-transfer page compatibility

- Fixes the live A3.1 failure `TRANSFER_ROWS_NOT_LIST` observed after the first bounded 30-day root run.
- Treats `GET /sapi/v1/asset/transfer` with `total=0` and missing/null `rows` as an empty page only.
- Preserves fail-closed behavior for non-list `rows` whenever `total>0` or the total is invalid.
- Adds focused regression coverage. No A1/A2, BS/READY/PAPER/Telegram, BE/LIVE, scheduler, order, transfer-create, or withdrawal-create behavior changes.

## 2026-10-03 — Candidate Workspace chart layout V1 production active

- Exact-SHA V2 cutover passed for `95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59`.
- Cold warm-up BTCUSDT passed on attempt 1 in 23.984s; the original Unicode workspace/alert/chart acceptance then passed.
- Stage parity and release parity both passed 32/32.
- Production presentation is now `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59`; rollback target remains UI Refinement V1 `4ec279660cfb5f07843e7e757dcd8cb72c6736e3`.
- Independent Chromium verification against production measured A=497.328125x351.5, B=497.328125x351.5 and C=994.671875x711 with C:A width ratio 2.0000314; geometry PASS.
- Unicode workspace and 5M/15M/1H chart endpoints passed post-deploy; browser Binance connections remain 0.
- ALERT-1/ALERT-2, CW-6 root, CW-5 overlays and SEB watermark remain preserved; no BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CHART_LAYOUT_V1-95c89ca3-20261002T214436Z/deploy.receipt.txt`.
- ALERT-3 remains HOLD.

## 2026-10-03 — Candidate Workspace chart layout cutover retry

- First exact-SHA cutover for `95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59` passed stage/release parity 32/32 and all preflight gates, then timed out on the first post-restart `candidate-workspace/币安人生USDT` request at 45 seconds.
- Automatic rollback restored presentation `4ec279660cfb5f07843e7e757dcd8cb72c6736e3`; no BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation occurred.
- Exact-SHA cold probing measured 28.133s for the first workspace call and 10ms/7ms for subsequent calls.
- BTCUSDT warm-up measured 32.922s; afterward the Unicode workspace returned in 5ms and 5M/15M/1H chart calls in about 0.26-0.28s.
- Cutover V2 preserves the same deploy SHA and adds a 120s, two-attempt BTCUSDT post-health warm-up before the original Unicode acceptance.
- V2 script: `/mnt/spot/ext/tmp/spot_v4_candidate_workspace_chart_layout_cutover_v2_95c89ca3.sh`.
- Production remains on UI Refinement V1 until V2 passes.

## 2026-10-03 — P6 A3.1 exact-SHA runtime cutover

- Deployed P6 A3.1 from exact SHA `b9f7ca80b43fee8210bbff2f1d9192ef1b86ead4`.
- Runtime parity 3/3 PASS, focused tests 10/10 PASS, runtime compile PASS, root wrapper syntax PASS.
- No service restart, scheduler, trade/fill ingestion, order/cancel/transfer/withdraw creation, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Live bounded cashflow history query remains pending root execution.
- Runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P6_A3_1_CASHFLOW_LEDGER-b9f7ca80-20261002T210708Z/deploy.receipt.json`.

## 2026-10-03 — P6 A3.1 read-only cashflow ledger source

- Added bounded read-only account-wide deposit and withdrawal history ingestion plus Spot-adjacent universal/internal transfer history.
- Every run rechecks the A1 strict read-only permission contract before any history request.
- Added immutable event identities, idempotent merge, and conflicting-duplicate fail-closed behavior.
- Internal Spot wallet transfers are explicitly classified as INTERNAL and never treated as external deposits/withdrawals or trading PnL.
- Epoch-ms source times receive UTC/WIB normalization; withdrawal string times remain timezone-unresolved rather than inferred.
- Spot fill/trade history is intentionally deferred to A3.2 because Binance myTrades is per-symbol.
- Runtime account amounts and holdings are excluded from Git docs.
- Focused tests 10/10 PASS; py_compile, wrapper syntax and diff-check PASS.
- No order/cancel/transfer/withdraw creation, BS/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-03 — Candidate Workspace chart layout correction V1

- Corrected desktop chart geometry to Chart A/5M top-left, Chart B/15M bottom-left, and Chart C/1H full-height on the right.
- Desktop column ratio is 1:2. Chromium measured A/B at 497.3px wide and C at 994.7px wide, ratio 2.00003.
- Chart C aligns to the top of A and bottom of B; A/B share identical left-column width.
- Mobile <=1000px remains vertical 5M -> 15M -> 1H.
- Existing timeframe controls and all six intervals remain unchanged.
- No chart-data, SnR, HH/HL/LH/LL, BS, READY, PAPER, Telegram, BE, LIVE or alert-semantic mutation.
- Scoped regression 77/77 PASS and Chromium desktop/mobile rendered QA PASS.
- Production cutover pending exact merged SHA.

## 2026-10-03 — Candidate Workspace UI Refinement V1 production cutover

- Candidate Workspace UI Refinement V1 is production active from exact merged SHA 4ec279660cfb5f07843e7e757dcd8cb72c6736e3.
- Exact-SHA cutover passed stage parity 32/32, release parity 32/32, static/read-only preflight, HTTP acceptance, Unicode workspace/alert/chart checks, ALERT-1/ALERT-2 preservation, CW-6 root preservation and CW-5 chart preservation.
- 币安人生USDT is accepted end-to-end in Candidate Workspace; workspace, alert snapshot and 5M/15M/1H chart endpoints passed after deployment.
- Browser Binance connections remain 0; decision authority and execution effect remain NONE.
- SEB activation watermark remains 2026-10-01T23:09:25.097436Z; automatic promotion and READY/PAPER/Telegram/BE/LIVE mutations remain false.
- Current presentation: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3.
- Rollback target: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/79a61731cdad77d8b49acc41007e12970254d47d.
- Receipt: /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_UI_REFINEMENT_V1-4ec27966-20261002T202620Z/deploy.receipt.txt.
- ALERT-3 remains HOLD by operator request.

## 2026-10-02 — Candidate Workspace UI Refinement V1 rendered QA

- Reworked Candidate Workspace into a chart-dominant operational workspace from operator-annotated screenshots: compact symbol command bar, five market-context metrics preserved, Selected Symbol compacted, and redundant Charts/Alerts status cards removed.
- ALERT-1 / ALERT-2 moved into modal tabs (Create Alert / Custom Plan / Saved Alerts); bell icon shows locally saved alert count.
- Saved terminal alerts (TRIGGERED/CANCELLED/EXPIRED) can be deleted from browser localStorage; ARMED alerts still require Cancel first.
- Candidate Detail / BS Plan moved into a dedicated modal.
- Native alert dropdown presentation and chart timeframe selects replaced with dark custom menus; 5M/15M/30M/1H/4H/1D behavior preserved.
- Chart viewport enlarged for price-structure readability.
- Fixed Candidate Workspace symbol normalization to accept Unicode letters/numbers. 币安人生 and 币安人生USDT now normalize to 币安人生USDT; Binance live exchangeInfo confirms the pair is TRADING and runtime workspace/alert/chart endpoints return 200.
- Fixed UI timeframe-label ReferenceError found during rendered browser QA.
- Scoped source regression 72/72 PASS. Chromium desktop/mobile interaction QA 2/2 PASS, plus dark-dropdown/timeframe-menu and Saved Alerts visual proof PASS.
- No BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation; browser Binance connections remain 0.
- ALERT-3 remains HOLD by operator request.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — P6 A2 v1.1 LD / Simple Earn runtime cutover

- Deployed A2 schema `1.1.0` from exact SHA `6221a0bf2c9e9accc5356fba4cfd51546da43c72`.
- Runtime parity 3/3 PASS, focused tests 11/11 PASS, runtime compile PASS and root wrapper syntax PASS.
- Runtime now reads Simple Earn Flexible Position as read-only underlying evidence and reconciles matched unpriced LD receipts without heuristic prefix stripping or double-counting.
- No service restart, scheduler, history ingestion, Earn subscribe/redeem, order/cancel/transfer/withdraw, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Live repaired snapshot remains pending root rerun; A3 remains blocked.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P6_A2_LD_EARN_RECON-6221a0bf-20261002T130352Z/deploy.receipt.json`.

## 2026-10-02 — P6 A2 LD / Simple Earn reconciliation repair

- First live A2 snapshot correctly returned PARTIAL: 22 nonzero account rows, 17 unvalued `LD*` rows, available cash 242.13414666 USDT and currently valued subtotal 508.6244506267783 USDT.
- Added signed read-only `GET /sapi/v1/simple-earn/flexible/position` as authoritative Flexible Earn position evidence.
- A2 does not blindly strip the `LD` prefix. An unpriced LD row becomes a Simple Earn receipt only when its underlying asset is present in the official Flexible Position response.
- Reconciled receipts are excluded from Spot NAV to prevent double-counting; Simple Earn `totalAmount` is valued separately and combined into account NAV.
- Output now separates available Spot cash, Spot NAV, Flexible Earn NAV, combined account NAV and LD receipt reconciliation.
- Schema advanced to `1.1.0`; focused tests 11/11 PASS, py_compile PASS, wrapper syntax PASS, diff-check PASS.
- No Earn subscribe/redeem, history ingestion, order/cancel/transfer/withdraw, BS/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-02 — P6 A2 exact-SHA runtime cutover

- P6 A2 current Spot balance/NAV source deployed from exact SHA `fd52096e8f54ca2955553c034acced7fd7091f59`.
- Runtime parity 3/3 PASS, focused tests 10/10 PASS, runtime compile PASS, root wrapper syntax PASS.
- No service restart, scheduler, history ingestion, order/cancel/transfer/withdraw capability, or BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Live current balance/NAV acceptance remains pending root execution because the canonical Account Intelligence credential is root-owned 0600.
- Runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P6_A2_CURRENT_SPOT_NAV-fd52096e-20261002T112640Z/deploy.receipt.json`.

## 2026-10-02 — P6 A2 current Binance Spot balance/NAV source

- A1 dedicated key fingerprint `85e4ba0b444d` passed strict live read-only permission verification before A2 work began.
- Added P6 A2 current Spot snapshot using signed `GET /api/v3/account?omitZeroBalances=true` and public `GET /api/v3/ticker/price`.
- Every A2 run rechecks `/sapi/v1/account/apiRestrictions`; permission drift blocks balance ingestion before account read.
- NAV valuation uses USDT par, direct ASSETUSDT mark, then ASSETBTC→BTCUSDT fallback. Any remaining nonzero unvalued asset yields explicit PARTIAL status rather than a falsely complete NAV.
- Account canTrade/canDeposit/canWithdraw are treated as account capabilities, not API-key mutation permissions.
- Focused tests 10/10 PASS, py_compile PASS, git diff --check PASS.
- No history ingestion, order/cancel/transfer/withdraw capability, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Exact-SHA runtime snapshot remains pending after merge.

## 2026-10-02 — Candidate Workspace ALERT-2 production cutover

- ALERT-2 is production active at exact SHA `79a61731cdad77d8b49acc41007e12970254d47d`.
- Successful cutover at `2026-10-02T10:47:52Z` moved presentation from ALERT-1 `a6d54b473fd57d931aa26f71b6a6522b9c828abc` to ALERT-2; stage/release parity 27/27 and all ALERT-2 preflight/HTTP acceptance checks passed.
- Post-deploy verification confirmed health FRESH, Custom Plan UI live, internal alert/chart sources read-only, invalid pair fail closed, ALERT-1 preserved, CW-6 root preserved, and CW-5 workspace preserved.
- Browser Binance connections remain 0 and all BS/READY/PAPER/Telegram/BE/LIVE mutation flags remain false.
- SEB watermark remains `2026-10-01T23:09:25.097436Z`; verdict remains KEEP_SHADOW with review_sample_sufficient=true and automatic_promotion=false.
- Canonical receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_ALERT2-79a61731-20261002T104752Z/deploy.receipt.txt`.
- ALERT-2 is closed; next P7 stage is ALERT-3 custom Telegram delivery / delivery receipts / failure state.

## 2026-10-02 — P1.5 Sonar→BS runtime cutover closeout

- Deployed `SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1@1.0.0` from exact merged SHA `7006b2904e8ebe82b973f6b664f94ef5d1d66ceb`; stage/runtime hash parity 3/3 PASS and runtime compile PASS.
- Existing Unified BS timer remained enabled/active; no service restart and no new scheduler were introduced. A natural Unified BS cycle advanced from 12:40:09 CEST to 12:45:05 CEST with service `success` / exit 0.
- P1.5 activation watermark is `2026-10-02T10:44:55.234722Z`. The first verified runtime snapshot remained cohort 0 / resolved-6h 0 / `WAIT_FORWARD_SAMPLE`, which correctly proves no historical backfill; no qualifying post-watermark episode had appeared yet.
- Post-cutover Evidence Registry remained 14 FRESH / 0 STALE / 0 BROKEN; A2 remained FRESH at 1,328 rows; SEB remained KEEP_SHADOW with 120 resolved-6h rows; Signal Dev reported zero lifecycle errors.
- Engineering source/deploy/natural-cycle work is complete. Forward evidence remains `ACTIVE_COLLECTING / WAIT_FORWARD_SAMPLE`; first eligible post-watermark registration is still pending and will not be synthesized from historical data.
- No Sonar threshold, admission, Strategy/Profile, Entry, Qualification, Canonical READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-02 — P6 A1 canonical secret-path runtime cutover

- Exact-SHA `435d8586b08f8e87b0ac82037fce9236414e7144` installer cutover completed.
- Runtime installer now resolves Account Intelligence credential only from `/data/binance/account-intelligence.env`; legacy `/etc/bottrade-spot/spot-v4-account-intelligence.env` is absent from installer logic.
- Runtime installer SHA256 `536d0963120271d15fab12d3bd068003b76fac218044e35b587950036b68ff15`; focused tests 9/9 PASS and bash syntax PASS.
- No credential value was read or logged during cutover; no service restart, scheduler, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- A2 remains blocked until root/operator live permission verification returns `PASS_A1_READ_ONLY_CONNECTION`.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P6_A1_SECRET_PATH-435d8586-20261002T104745Z/deploy.receipt.json`.

## 2026-10-02 — P6 A1 canonical Binance secret-path normalization

- Operator moved the dedicated Account Intelligence credential from `/etc/bottrade-spot/spot-v4-account-intelligence.env` to `/data/binance/account-intelligence.env`; reported move PASS, old path absent, new path present, mode 0600, uid/gid 0:0.
- Updated the A1 installer to use the existing `/data/binance` secret zone without recreating or mutating directory ownership/mode.
- Account Intelligence credential remains separate from BE `/data/binance/binance-api.md`; no automatic BE credential fallback is introduced.
- Live read-only permission verification remains mandatory before P6 A2 balance/history ingestion.
- No BS/READY/PAPER/Telegram/BE/LIVE authority mutation.

## 2026-10-02 — Candidate Workspace ALERT-2 Custom Plan import

- Added SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1 import with strict JSON validation, normalized preview, and explicit ARM CUSTOM PLAN.
- Imported plans are USER_MANUAL_ALERT artifacts with decision_authority=NONE, execution_effect=NONE, canonical_ready=false, automatic_promotion=false, and all READY/PAPER/Telegram/BE/LIVE mutation flags false.
- V1 supports ZONE entry geometry for LONG/SHORT, 1-10 monotonic targets, bounded invalidation geometry, 0.25-72h expiry, repeat boolean, and note <=500 chars.
- Enabled deterministic conditions: PRICE_IN_ZONE, PRICE_ABOVE/BELOW, CANDLE_CLOSE_ABOVE/BELOW, MOVE_UP/DOWN_PCT, HH/HL/LH/LL_CONFIRMED, BS_STATUS_IN.
- SNR_BREAK/SNR_RECLAIM/SNR_RETEST/BLOCKER_CLEARED are explicitly rejected in V1; unknown conditions and unknown JSON keys fail validation.
- PRICE_IN_ZONE is required exactly once; candle-close conditions use only fully closed candles; confirmed structure uses CW-5 presentation projection with bounded within_bars recency.
- Editing imported JSON after validation invalidates preview and disables ARM until re-validation.
- Custom plan ARM re-verifies fresh internal market/BS/chart sources and rejects an already-true full condition set.
- No eval/Function/free-form expression path exists; browser Binance connections remain 0.
- Scoped regression 62 PASS; isolated Candidate Workspace, alert source, chart source, and metadata acceptance PASS.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — P1.5 Sonar→BS Conversion Attribution V1 source

- Added bounded forward-only `SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1@1.0.0` to attribute internal Sonar progression through exact opportunity/generation, Entry, Qualification, Canonical READY, and Signal Dev PAPER.
- Reuses the existing Early Evidence bridge/forward-validation cohort and its +4/+8/MFE/MAE outcome state; P1.5 makes no Binance/market request.
- Exact downstream joins require symbol + opportunity_id + generation_id; PAPER uses canonical signal_id and verifies exact identity when available. No symbol-only fallback.
- Cohort is capped at 60 post-watermark episodes; manual review gate is 30 resolved-6h rows; historical fixtures are not backfilled and automatic promotion is disabled.
- Existing External Intelligence scheduler chain is reused; no new timer/cron is added.
- Predeploy validation: 14/14 focused P1.5+SEB tests, 42/42 expanded zero-arg regression, 2/2 external tmp_path fixture tests, py_compile PASS, isolated live-source first cycle 0 rows as expected, ~0.92s runtime.
- No Sonar threshold, admission, Strategy, Entry, Qualification, READY, PAPER, Telegram, BE, or LIVE-order mutation.
- Runtime exact-SHA cutover remains pending merge.

## 2026-10-02 — Candidate Workspace ALERT-1 production cutover

- ALERT-1 is production active at exact SHA `a6d54b473fd57d931aa26f71b6a6522b9c828abc`.
- Successful cutover at `2026-10-02T09:29:07Z` moved presentation from CW-6 `c2d939a76ada7086ecf7dac9e6865631a13f3b78` to ALERT-1; stage/release parity 27/27 and all ALERT-1 preflight/HTTP acceptance checks passed.
- Post-deploy verification confirmed health FRESH, ALERT-1 UI/endpoint live, fresh MOVR price snapshot, READY-only canonical BS contract, invalid pair fail closed, CW-6 root preserved, and CW-5 workspace/charts preserved.
- Browser Binance connections remain 0 and all BS/READY/PAPER/Telegram/BE/LIVE mutation flags remain false.
- SEB watermark remains `2026-10-01T23:09:25.097436Z`; verdict remains KEEP_SHADOW with review_sample_sufficient=true and automatic_promotion=false.
- Canonical receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_ALERT1-a6d54b47-20261002T092907Z/deploy.receipt.txt`.
- ALERT-1 is closed; next P7 stage is ALERT-2 Custom Plan import / strict JSON validation / preview / explicit ARM.

## 2026-10-02 — Sonar-to-Signal conversion forensic V1

- Audited SAND/MANA/ENJ/MINA/AXS/ALGO from internal Sonar through generation, entry policy, final qualification, Canonical READY and Signal Dev PAPER.
- Internal Sonar detected all six; the failure domain is conversion/persistence rather than basic detection.
- SAND is the positive persistent-chain control. MANA shows late promotion, ENJ/AXS show persistent identity/generation continuity gaps, MINA shows entryable-to-final-qualification loss, and ALGO shows intentional post-READY FAST PAPER suppression.
- Binance public forward bars confirm strong remaining move after first ARMED for MANA/ENJ/MINA/AXS, while matched ARMED controls COTI/PENDLE/PYTH/GRT stayed below +4% within 6h.
- Global ARMED/IGNITION auto-entry, WAIT_RETEST/WAIT_RECLAIM removal, broad RS/flow weakening, and disabling FAST Strength-First PAPER admission are rejected by the controls.
- Next bounded task is P1.5 Sonar→BS Conversion Attribution V1 using existing SEB/P1 evidence with no new scheduler/market request.
- Documentation/forensic only; no READY/PAPER/Telegram/BE/MI/LIVE mutation.
## 2026-10-02 — P6 A1 exact-SHA runtime closeout

- Deployed P6 A1 Binance Account Intelligence security source from exact SHA `e380bc0d6fc9ea7aa27070540416a53cbfc57557`; source parity 3/3 PASS, focused tests 8/8 PASS, runtime compile PASS and installer bash syntax PASS.
- Config-only runtime state is correctly `A1_NOT_CONFIGURED`; no API key or secret is present in the Account Intelligence environment and live permission verification has not been attempted.
- Balance and history ingestion remain disabled and P6 A2 is blocked until a dedicated Binance read-only key passes `/sapi/v1/account/apiRestrictions`.
- Root-owned credential installer is deployed at `/home/coin_screener_v4_0_0_rc1_1/app/ops/install_spot_v4_binance_account_intelligence_key_v1.sh`.
- No service restart, scheduler, order/cancel/transfer/withdraw capability, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P6_A1_ACCOUNT_SECURITY_V1-e380bc0d-20261002T091855Z/deploy.receipt.json`.

## 2026-10-02 — P6 A1 Binance Account Intelligence security gate source

- Implemented the first Account Intelligence tranche as a strict read-only security gate; no balance/history ingestion is enabled.
- Added a narrow signed GET client for Binance server time and `/sapi/v1/account/apiRestrictions` only.
- Permission acceptance requires `enableReading=true` and rejects enabled withdrawal/internal-transfer/margin/futures/universal-transfer/options/FIX-trade/spot-margin-trade/portfolio-margin permissions.
- Unknown future boolean permission-like fields that are true fail closed.
- Added backend-only HMAC credential environment contract and a root-owned mode-0600 installer that never prints the API key or secret.
- Config-only validation currently reports `A1_NOT_CONFIGURED`, which is expected before the operator installs a dedicated read-only key.
- Focused tests 8/8 PASS, py_compile PASS, installer bash syntax PASS.
- ORDER_CREATE/ORDER_CANCEL/TRANSFER/WITHDRAW remain forbidden; no BS/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-02 — Candidate Workspace ALERT-1 Price/Move + BS Entry alerts

- Added browser-local ALERT-1 lifecycle to Candidate Workspace with strict JSON preview and explicit ARM.
- PRICE supports ABOVE, BELOW, and ENTER_ZONE; MOVE supports UP_PCT and DOWN_PCT with baseline captured at ARM.
- BS_ENTRY supports canonical READY only and reads actual current BS state from the canonical snapshot; already-READY at ARM is rejected.
- One-shot is default; repeat requires explicit opt-in and uses a re-cross latch to avoid repeated firing while a condition remains true.
- Added CANCEL and bounded TTL EXPIRED lifecycle states.
- Added backend-only Binance Spot symbol price snapshot using GET /api/v3/ticker/price with 2-second cache and 10-second stale threshold.
- Stale market data cannot trigger PRICE/MOVE; stale BS data cannot trigger BS_ENTRY.
- Browser Notification permission is requested only on ARM; denied/unsupported notification capability leaves lifecycle visible in-page.
- Alert definitions persist only in browser localStorage; ALERT-1 engine runs while Candidate Workspace tab is open.
- No BS/READY/PAPER/Telegram/BE/LIVE mutation and no browser Binance connection.
- Scoped regression 54 PASS; live MOVR alert snapshot and invalid-symbol fail-closed checks PASS.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — P1.3 consumed-plan exact 1m forensic refresh

- Refreshed P1.3 against a frozen 50-row comparison snapshot and 1,662-row shadow snapshot using Binance Spot closed 1m candles.
- PRIMARY: 30 rows, 24 verified decisive, 12 TP1_FIRST / 12 STOP_FIRST / 6 OPEN; REPEAT: 20 rows, 18 decisive, 5 TP1_FIRST / 13 STOP_FIRST / 2 OPEN.
- Independent holdout after `2026-10-02T05:19:29.953264Z` is now PRIMARY 2/30 decisive and REPEAT 1/30 decisive; policy gate remains KEEP_COLLECTING.
- HUMAUSDT is the first new holdout observer mismatch: sampled observer still OPEN while exact Binance 1m recorded STOP_FIRST at 07:51 UTC; direct Binance spot-check confirms low 0.03281 below structural invalidation 0.03375048.
- Total observer mismatch remains 9/50 because an older RESOLVUSDT observer lag has since caught up; mismatch count is therefore not monotonic and exact 1m adjudication remains required.
- No retry rule, stop widening, risk threshold, READY/PAPER/Telegram/BE/LIVE mutation, restart, or scheduler change.
- Audit receipt: `research/sentinelx/audits/SPOT_V4_P1_3_1M_FORENSIC_REFRESH-20261002T090118Z/refresh.receipt.json` on runtime host.

## 2026-10-02 — Candidate Workspace CW-6 production cutover

- CW-6 is production active at exact SHA `c2d939a76ada7086ecf7dac9e6865631a13f3b78`.
- Successful cutover at `2026-10-02T08:24:11Z` moved presentation from CW-5 `b78c028d9e45f5e09bb909a24281de9602d6e1a8` to CW-6; stage/release parity 26/26 and root-navigation acceptance all passed.
- Post-deploy verification confirmed health FRESH, root Candidate Detail absent, Candidate Workspace CW-5 preserved, and browser Binance connections 0.
- Candidate row routing remains presentation-only; no BS/READY/PAPER/Telegram/BE/LIVE or alert authority mutation was introduced.
- SEB watermark remains `2026-10-01T23:09:25.097436Z`; current evidence remains KEEP_SHADOW with review_sample_sufficient=true and automatic_promotion=false.
- Canonical receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW6-c2d939a7-20261002T082411Z/deploy.receipt.txt`.
- CW-6 is closed; next P7 stage is ALERT-1 Price/Move + BS Entry alert.

## 2026-10-02 — P1.4 SEB manual review closeout

- P1.4 crossed its declared >=30 resolved-6h gate and was manually reviewed from a frozen 39-row resolved-6h cohort.
- Frozen review: 181 external detections, 178 internal matches (98.34%), median external lead 3.8516 minutes and median presentation latency 17.48 seconds.
- Common 6h denominator: +4% 15/39 (38.46%), +8% 3/39 (7.69%), false-attention 24/39 (61.54%).
- Registration-time persistence is promising but low-N: persistent 6/8 +4% within 6h versus 9/31 non-persistent; this same cohort cannot validate or promote the subset.
- Final verdict: `KEEP_SHADOW_AS_ATTENTION_ONLY`; no BS admission, READY, Entry, PAPER, Telegram, BE or LIVE authority change, no new early-detection shadow and no automatic promotion.
- P1.4 is closed as a primary-roadmap blocker; next core-BS evidence task is the P1.3 consumed-plan exact Binance 1m forensic refresh.
- Runtime manual-review receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p1_4_seb_manual_review_v1/20261002T080400Z/review.json`.

## 2026-10-02 — Candidate Workspace CW-6 final root navigation

- Finalized root navigation so every candidate-context row click opens the dedicated Candidate Workspace with symbol + presentation-source provenance.
- Covered Sonar Current/Recent, market gainers/losers, Rotation Source, Trade Decision Board READY/OPEN/CANDIDATE/EARLY_EVIDENCE, Open PAPER Positions, horizon projection, and Rotation Review replacement candidates.
- Removed the legacy Candidate Detail panel, transitional Open Chart button, and root deep-detail controls from index.html.
- Removed unconditional root-detail rendering from loadData() so root startup no longer depends on removed Candidate Detail DOM.
- Preserved copy/pin controls with stopPropagation() so dedicated controls do not navigate.
- Root still performs no candidate chart preload and has no browser Binance connection.
- Candidate Workspace CW-5 charts/overlays remain unchanged.
- Scoped regression 45 PASS; isolated root HTTP and Candidate Workspace preservation PASS.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — Candidate Workspace CW-5 production cutover

- CW-5 is production active at exact SHA `b78c028d9e45f5e09bb909a24281de9602d6e1a8`.
- Successful cutover at `2026-10-02T07:50:14Z` moved presentation from CW-4 `113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd` to CW-5; stage/release parity 26/26 and all CW-5 preflight/HTTP acceptance checks passed.
- Post-deploy verification passed for 5M/15M/30M/1H/4H/1D, SnR + HH/HL/LH/LL overlay provenance, invalid interval/limit/symbol fail-closed guards, and browser Binance connections 0.
- Overlay remains `PRESENTATION_CANDLE_PROJECTION_V1` with `decision_authority=NONE`, `execution_effect=NONE`, `overlay_bs_authority=false`, and no BS Entry/SL/TP chart lines.
- SEB watermark remained `2026-10-01T23:09:25.097436Z`; forward sample independently reached review sufficiency, but verdict remains KEEP_SHADOW with automatic_promotion=false and no READY/PAPER/Telegram/BE/LIVE mutations.
- Canonical receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW5-b78c028d-20261002T075014Z/deploy.receipt.txt`.
- CW-5 is closed; next P7 step is CW-6 final root navigation cutover.

## 2026-10-02 — CW-5 cutover cold-fetch acceptance repair

- First exact-SHA CW-5 cutover passed stage/release parity and overlay preflights, then timed out on the first post-restart chart HTTP request and rolled back cleanly to CW-4.
- Forensic line mapping identified the timeout at the first candidate-chart fetch, not health or static Candidate Workspace rendering.
- Exact CW-5 isolated cold-start reproduced successfully at 17.237s for first 5M request; subsequent 15M/1H requests were ~1.4s. Current CW-4 also showed a 13.228s first 5M request, proving this is cold upstream/cache latency rather than overlay computation.
- Cutover acceptance chart timeout was raised from 20s to 45s. No application source, upstream timeout, BS/READY/PAPER/Telegram/BE/LIVE authority, overlay semantics, or fail-closed policy changed.
- Production remains CW-4 until the same exact CW-5 SHA is rerun.

## 2026-10-02 — Candidate Workspace CW-5 presentation overlays

- Added presentation-only SnR + HH/HL/LH/LL overlays to all three Candidate Workspace charts.
- Overlay model is PRESENTATION_CANDLE_PROJECTION_V1, source CHART_CANDLES_ONLY, provenance PRESENTATION_ONLY_NOT_BS_STRUCTURE.
- Confirmed swing pivots require 2 candles on both sides; same-kind confirmed pivots produce HH/LH and HL/LL labels.
- SnR clusters confirmed pivots over the most recent 120 candles using adaptive tolerance and caps output at 3 support + 3 resistance levels.
- Overlay code does not read canonical BS structure_1h / structure_4h and does not emit BS Entry/SL/TP chart lines.
- No READY/PAPER/Telegram/BE/LIVE mutation, browser Binance connection, alert path, or CW-6 navigation change.
- Scoped regression 38 PASS; live MOVR 5M/15M/1H overlays produced SnR plus HH/HL/LH/LL labels.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — Candidate Workspace CW-4 production cutover

- CW-4 is production active at exact SHA `113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd`.
- The canonical production-changing run at `2026-10-02T07:15:40Z` moved presentation from CW-3 `3c107e966e91bbc56a7f5ecf680d6b7f19470c46` to CW-4; stage/release parity 25/25, all six selector intervals, default 5M/15M/1H triple, alternate 30M/4H/1D selectors, fail-closed guards, and SEB watermark checks all passed.
- The later `2026-10-02T07:24:29Z` PASS was an idempotent rerun; its OLD_PRESENTATION and ROLLBACK_TARGET already point to the CW-4 release because CW-4 was active before that invocation.
- Post-deploy verification confirmed health FRESH, all six chart intervals PASS, invalid interval/limit/symbol fail closed, browser Binance connections 0, decision_authority NONE, execution_effect NONE, no BS price lines, and no overlays.
- Canonical receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW4-113730b5-20261002T071540Z/deploy.receipt.txt`.
- No BS/READY/PAPER/Telegram/BE/LIVE-order/alert/overlay authority mutation was introduced.
- CW-4 is closed; next P7 step is CW-5 presentation-only SnR + HH/HL/LH/LL overlays.

## 2026-10-02 — P5 bounded MI exact-SHA runtime closeout

- Deployed P5 Bounded Market Intelligence V1 from exact SHA `0b142fd4127212898f22e11d8a0785d98d1ca3bb`; source parity 2/2 PASS, focused tests 6/6 PASS and runtime compile PASS.
- Runtime snapshot covers 265 Binance Spot symbols and 73 Unified BS opportunities; 68/73 (93.15%) receive current-snapshot exact MI overlays.
- Five opportunities absent from the active cross-section fail closed; no historical symbol-only or nearest-time fallback is used.
- MI-R1 breadth and MI-R2 cross-sectional intelligence are active manual/read-only; MI-R4 exact contract requires opportunity_id + market_context_id + symbol.
- Legacy CQMI remains inactive; no service restart, scheduler, provider loop, or new Binance request is introduced.
- Dynamic Market Window and persistent density remain deferred until forward evidence supports them.
- No canonical ranking/decision/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-02 — P5 bounded Market Intelligence capability V1

- Audited current MI resources: legacy CQMI V1/V1.1 artifacts remain on disk but summaries are stale from 2026-09-19 and related services are inactive/static; full legacy MI reactivation remains rejected.
- Reused existing BOTTRADE-SPOT Fresh Rotation market-mover cross section (265 Binance Spot symbols) plus Unified Opportunity and Unified Market Context; added zero Binance/provider requests and zero scheduler/services.
- MI-R1 live dry run: 1h breadth 30.57% positive / 65.28% negative, 4h 60.00% positive / 38.87% negative, 24h 49.06% positive / 50.94% negative; multi-window alignment 48 up-all / 57 down-all / 160 mixed.
- MI-R2 current BS opportunities 73; exact current-snapshot cross-sectional overlay 68/73 (93.15%). Five symbols absent from current rank index fail closed instead of historical symbol-only filling.
- MI-R4 contract requires exact BS opportunity_id + market_context_id + symbol, permits symbol lookup only inside the same current MI snapshot, and forbids historical symbol-only/time-window-only joins.
- Dynamic Market Window and persistent density remain deferred pending forward evidence.
- Focused tests 6/6 PASS, py_compile PASS, live dry run PASS_P5_BOUNDED_MI, source contract failures 0.
- No canonical ranking/decision/READY/PAPER/Telegram/BE/LIVE mutation; no legacy MI reactivation, scheduler, service, or new market request.

## 2026-10-02 — CW-4 cutover gate fix

- First exact-SHA CW-4 production attempt stopped safely before runtime cutover after stage parity 25/25 PASS.
- Root cause was deployment-script-only: a `grep` regex interpreted the JavaScript `CHART_SLOTS = ["A", "B", "C"]` brackets as a regex character class.
- Reproducing the preflight against exact SHA `113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd` showed all CW-4 source markers valid.
- Cutover script assertion was corrected to fixed-string `grep -Fq`; production remains on CW-3 until the operator reruns the same exact-SHA cutover.
- No BS/READY/PAPER/Telegram/BE/LIVE, service, symlink, or production release mutation occurred.

## 2026-10-02 — Candidate Workspace CW-4 full 3-chart workspace

- Expanded the read-only candidate chart backend from CW-3 5M-only to the frozen CW-4 selector set: 5M, 15M, 30M, 1H, 4H, and 1D.
- Candidate Workspace now renders three same-symbol chart slots with defaults 5M / 15M / 1H.
- Every chart has an independent timeframe selector and independent refresh/request state.
- Each chart has its own AbortController and request-version guard in addition to the workspace symbol/version guard.
- Retained strict backend candle bounds (60..240, default 180), 5-second backend cache, backend-only Binance REST access, and zero browser Binance connections.
- Desktop uses a three-column chart grid; mobile collapses to one column.
- No SnR/HHHL overlays, no BS Entry/SL/TP chart lines, no alerts, and no BS/READY/PAPER/Telegram/BE/LIVE authority mutation.
- Post-main-merge scoped regression = 32 PASS; all six backend intervals and the default 5M/15M/1H HTTP triple acceptance passed.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — P4 FAST_PULLBACK exact-SHA runtime closeout

- Deployed P4 FAST_PULLBACK Repair Shadow V1 from exact SHA `f38b7abe9fa7435e2fdec2aacf70311fa7f80f75`; source parity 2/2 PASS, tests 6/6 PASS and runtime compile PASS.
- Frozen independent holdout watermark at `2026-10-02T06:57:51.549203Z`; only later canonical decisions count.
- Holdout starts 0/30 decisive for H0 current, H1 risk<=2%, and H2 risk<=2% + 15M pullback + preserved 1H relative leadership.
- Development cohort remains isolated: H0 12.5%, H1 25%, H2 50%; none may close the holdout gate.
- No STOP_FIRST row in development reached +4% or even +3% before structural stop; fixed +4% TP1 rescue remains 0, so target geometry is not the primary repair target.
- No Lane/Strategy/Profile/Entry/Qualification/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation; no restart, scheduler, or new market request.

## 2026-10-02 — P4 FAST_PULLBACK failure decomposition / repair shadow V1

- R5 FAST_PULLBACK development cohort: 18 registered, 16 decisive, 2 TP1_FIRST / 14 STOP_FIRST (12.50%).
- Exact counterfactual shows none of the 14 STOP_FIRST rows reached +4% before structural stop, and none reached +3%; changing TP1 to fixed +4% would rescue 0 rows.
- Target geometry is therefore not the primary repair target; entry/setup selection remains the repair candidate.
- Development hypotheses frozen before forward holdout: H0 current 12.5%, H1 structural risk <=2% 25%, H2 risk<=2% + 15M pullback + preserved 1H relative leadership 50%.
- Legacy room proxy <4% occurs in all 16 decisive rows including both winners and remains excluded from canonical decision authority; no room hard gate is promoted.
- Independent holdout requires 30 decisive rows per hypothesis and >=65% TP1_FIRST for review; same-cohort tuning forbidden.
- Focused tests 6/6 PASS and live dry run PASS.
- No Lane/Strategy/Profile/Entry/Qualification/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation; no scheduler or new market request.

## 2026-10-02 — Candidate Workspace CW-3 production cutover

- Activated CW-3 presentation release at exact merged SHA `3c107e966e91bbc56a7f5ecf680d6b7f19470c46`.
- Cutover checks passed: stage parity 25/25, CW3 static preflight, read-only chart preflight, release parity 25/25, 5M HTTP acceptance, and SEB watermark preservation.
- Post-deploy verification passed: service health FRESH, MOVR 5M returns 180 candles from backend Binance Spot REST klines, 15M remains blocked in CW-3, limit >240 remains blocked, invalid pairs fail closed, browser Binance connections remain 0.
- Current presentation points to `presentation/releases/3c107e966e91bbc56a7f5ecf680d6b7f19470c46`; rollback target remains CW-2 release `f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2`.
- No BS, READY, PAPER, Telegram, BE, LIVE-order, alert, overlay, or SEB authority mutation was introduced.
- CW-3 is closed; next P7 step is CW-4 full 3-chart workspace.

## 2026-10-02 — Candidate Workspace CW-3 one-chart backend

- Added backend-only `/api/v2/candidate-chart/{symbol}` using Binance Spot `GET /api/v3/klines`.
- CW-3 enables only 5M, defaults to 180 candles, bounds requests to 60–240 candles, and caches backend candle responses for 5 seconds.
- Reuses CW-2 Spot-USDT symbol validation and fails closed for unsupported symbols, unavailable symbol universe, unsupported intervals, and out-of-range limits.
- Candidate Workspace now renders one responsive 5M candlestick chart from BOTTRADE backend data with manual refresh.
- Added stale-request sequence + AbortController protection; a late symbol response cannot overwrite the current symbol.
- No browser Binance connection, no BS Entry/SL/TP chart lines, no overlays, no alert path, and no BS/READY/PAPER/Telegram/BE/LIVE authority mutation.
- Scoped regression = 25 PASS; live direct MOVR 5M, bounded interval/limit checks, and isolated HTTP acceptance all PASS.
- Production cutover remains pending exact merged SHA.

## 2026-10-02 — P3 exact-SHA runtime closeout

- Deployed P3 Expected Move / Capture Alignment V1 from exact SHA `91bcb914d12a1d6915c722c98040de46c4dd42f2`; source parity 2/2 PASS, tests 6/6 PASS and runtime compile PASS.
- Runtime artifact integrates 25/25 rows with zero integrity failures; 23 lane horizons are mature and only 3/23 reach the lane-objective floor, while all 25 defined target paths reach at least the lane floor.
- FAST_PULLBACK remains diagnostic repair candidate: 17 exact mature rows, Primary +4% hit 2/17 and median 6h MFE +0.9682%.
- MEDIUM_PULLBACK remains below semantic support: Primary +9.7712% versus +20% MEDIUM floor; only Stretch +21.6826% enters the objective and current lane-floor hit is 0/2.
- P3 engineering integration is complete; production promotion remains blocked until the preregistered 30 exact-mature-row per-cell review gate.
- No Lane/Strategy/Profile/Expected-Move-mode/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation; no restart, scheduler, or new market request.

## 2026-10-02 — P3 Expected Move / realistic capture alignment V1

- Added exact P3 integration across A4 V2, A3.2 Expected Move, R4.1 target-depth, A2 lane-horizon outcomes and Lane Capture Objectives V2.
- Current dry run: 25/25 rows integrated, 0 integrity failures, 23 mature lane horizons and only 3/23 (13.04%) reaching the lane objective floor, while all 25 target ladders extend to at least the lane floor.
- FAST_PULLBACK: 17 exact mature rows, Primary +4% hit 2/17 (11.76%), Stretch hit 1/17 (5.88%), median 6h MFE +0.9682%; diagnostic points to Expected Move / selection quality rather than insufficient target depth.
- MEDIUM_PULLBACK: Primary +9.7712% is below the +20% MEDIUM floor; only Stretch +21.6826% reaches lane semantics; current 2-row mature cohort has zero +20% hits.
- Preregistered P3 review gate of 30 exact mature rows per Strategy/Profile cell; same-cohort threshold tuning and production promotion remain forbidden.
- Focused tests 6/6 PASS; py_compile and live dry run PASS.
- No Lane/Strategy/Profile/Expected-Move-mode/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation; no scheduler or market request added.

## 2026-10-02 — Candidate Workspace CW-2 production cutover

- Activated CW-2 presentation release at exact merged SHA `f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2`.
- Exact-SHA cutover checks passed: stage parity 24/24, CW2 static preflight, read-only app preflight, release parity 24/24, HTTP acceptance, and SEB watermark preservation.
- Post-deploy verification passed: service health FRESH, `/candidate` route active, MOVR resolves to valid `MOVRUSDT`, nonexistent pair remains 404 fail-closed, browser Binance connections remain 0.
- Current presentation points to `presentation/releases/f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2`; rollback target remains CW-1 release `ce12d9d0273c8d752d8bcd33fb678436fc14f69e`.
- No BS, READY, PAPER, Telegram, BE, LIVE-order, chart-backend, alert, or SEB authority mutation was introduced.
- CW-2 is closed; next P7 step is CW-3 backend chart endpoint + one 5M chart.

## 2026-10-02 — P2 A4 exact integration runtime closeout

- Deployed exact SHA `2963a24cd50f193c2a359e42b88b4412ff80400b`; source parity 2/2 PASS, focused tests 5/5 PASS, runtime compile PASS.
- Canonical A4 V2 manual run integrated 25/25 R4.1 frozen registrations with zero R3 identity/owner parity failures.
- Expected Move evidence states: 20 exact-cell case contracts, 3 exact-cell monitor/no-contract, 2 lane-proxy fallbacks.
- R4/R4.1 outcomes remain observation-only: 5 TP1_FIRST, 18 STOP_FIRST, 2 WAIT_MATURITY.
- P2 provenance/fallback integration is complete; unsupported Strategy families remain explicit and are not inferred.
- No Strategy/Profile/Expected-Move/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation, no restart, no scheduler, no new market request.
- Deployment receipt: `research/sentinelx/deployments/SPOT_V4_P2_A4_EXACT_V2-2963a24c-20261002T054402Z/deploy.receipt.json` on runtime host.

## 2026-10-02 — P2 A4 exact Strategy/Profile integration V2 source

- Replaced the research-integration path conceptually from legacy ready-feed/F2 A4 Phase A with exact R3 owner + R4.1 frozen profile evidence.
- Added fail-closed identity parity across signal, opportunity, generation, generation-instance, market-context and entry-plan ids.
- Added explicit A3.2 Expected Move states: exact case contract, exact monitor/no contract, lane-proxy fallback, unsupported.
- Current VPS dry run: 25/25 R4.1 registrations integrated, 0 integrity failures; 20 exact case contracts, 3 exact monitor-only, 2 lane fallbacks.
- R4/R4.1 outcomes are observation-only and cannot feed Strategy/Profile selection.
- No Strategy/Profile/Expected Move/Target/Exit/READY/PAPER/Telegram/BE/LIVE mutation; no scheduler and no new market request.
- Focused tests 5/5 PASS and py_compile PASS.

## 2026-10-02 — Candidate Workspace CW-2 shell

- Added dedicated `/candidate?symbol=` Candidate Workspace presentation shell with BTC/USDT + USDT.D context, current market/BS freshness, open-position count, universal symbol search, and collapsed Candidate Detail / BS Plan.
- Added fail-closed backend Binance Spot USDT symbol validation using the existing backend `exchangeInfo` cache; browser Binance connections remain zero.
- Search normalizes `MOVR` → `MOVRUSDT`, accepts already-normalized pairs, and rejects invalid/unsupported/delisted pairs without synthesizing a plan.
- Chart-only valid pairs can open the workspace while explicitly showing `CURRENT BS CANDIDATE = NO` and `CURRENT PLAN = NONE`.
- Added request-version stale-response protection and transitional root Candidate Detail `Open Chart` action.
- No chart/OHLC endpoint, chart fetch, alert subsystem, BS/READY/PAPER/Telegram/BE/LIVE mutation, or P6 Account Intelligence work is included.
- Isolated VPS validation: Python/Node syntax PASS, 19 scoped static/regression tests PASS, app import/symbol-status PASS, live BTC/MOVR/invalid-pair checks PASS.
- Production cutover remains pending exact merged SHA; see `docs/releases/SPOT_V4_CANDIDATE_WORKSPACE_CW2_SHELL_V1.md`.

## 2026-10-02 — P1.3 exact-SHA runtime closeout

- Deployed manual consumed-plan 1m forensic from exact SHA `d3442e1ce104d3c7c0f7d8c01abb58cb89ad247f`; source parity 2/2 PASS, tests 7/7 PASS and runtime compile PASS.
- Frozen independent holdout watermark at `2026-10-02T05:19:29.953264Z`.
- Canonical manual audit confirms PRIMARY 11 TP1 / 11 STOP / 5 OPEN and REPEAT 4 TP1 / 13 STOP / 1 OPEN, with 9/45 sampled-price observer mismatches.
- Independent holdout starts at 0/30 NEW verified decisive for PRIMARY and 0/30 for REPEAT; development rows cannot close the policy gate.
- No retry rule, stop widening, risk threshold, admission, READY, PAPER, Telegram, BE, scheduler, or LIVE-order mutation.
- Manual runner has a non-blocking pandas Timedelta deprecation warning; cleanup deferred because it does not affect the validated artifact.

## 2026-10-02 — P1.3 consumed-plan 1m forensic source

- Audited all 45 frozen consumed-plan requalification rows against Binance Spot closed 1m candle high/low over the bounded 12h window.
- Found 9/45 outcome mismatches versus the sampled-price observer.
- Verified PRIMARY = 11 TP1 / 11 STOP / 5 OPEN; REPEAT = 4 TP1 / 13 STOP / 1 OPEN.
- Added a manual research-only 1m forensic overlay; source shadow remains immutable.
- Same-1m TP+STOP touch is scored STOP_FIRST conservatively.
- Preregistered independent holdout of 30 NEW verified decisive PRIMARY and 30 NEW verified decisive REPEAT after an immutable deployment watermark.
- Current structural-risk association is development evidence only; no stop widening, risk threshold, retry, admission, READY, PAPER, Telegram, BE, scheduler, or LIVE-order change.
- Focused tests 7/7 PASS; py_compile and diff-check PASS.

## 2026-10-02 — Candidate Workspace CW-1 production cutover

- Activated CW-1 presentation release at exact merged SHA `ce12d9d0273c8d752d8bcd33fb678436fc14f69e`.
- Exact-SHA cutover checks passed: stage parity 21/21, CW1 static preflight, read-only app preflight, release parity, SEB watermark preservation, health status FRESH, and production root markers.
- Current presentation now points to `presentation/releases/ce12d9d0273c8d752d8bcd33fb678436fc14f69e`; rollback target remains `8d5dffa1a93d0661388916586848bacbba306d40`.
- No BS, READY, PAPER, Telegram, BE, LIVE-order, or SEB authority mutation was introduced.
- CW-1 is closed; next P7 step is CW-2 Candidate Workspace shell.

## 2026-10-02 — P1.1R/P1.2R exact-SHA runtime closeout

- Deployed P1 evidence-semantics repair from exact SHA `85c4dc75f9d9d1ffe0b5da5b8e85d77c2dad7e4c`.
- Runtime source parity 3/3 PASS; focused regression 19/19 PASS; runtime py_compile PASS.
- First natural Signal Dev cycle produced FAST Admission schema 1.2.0 with actual-fill capture and FAST False-Negative schema 1.2.0 with exact decision reconciliation.
- First reconciliation overlay resolved 5 registration-phase DECISION_MISSING rows by exact generation + Fast Strength episode without rewriting immutable classification.
- No admission threshold, READY, PAPER management, Telegram, BE, scheduler or LIVE-order change.
- P1.3 Primary consumed-plan STOP forensic is next; P1.4 SEB remains KEEP_SHADOW at resolved 6h 0/30.

## 2026-10-02 — P1.1R/P1.2R evidence-semantics source repair

- Added actual PAPER-fill capture semantics to FAST Admission forward quality while preserving immutable-plan TP1 touch evidence.
- Added exact generation + Fast Strength episode reconciliation overlay to FAST False-Negative evidence; immutable registration classification remains unchanged.
- Symbol-only reconciliation is forbidden and outcome fields are excluded from reconciliation.
- Focused isolated regression: 19/19 PASS.
- Evidence-only source change; no admission threshold, READY, PAPER management, Telegram, BE, scheduler, market-request or LIVE-order mutation.
- Exact-SHA runtime cutover and first-cycle acceptance remain required before P1.3.

## 2026-10-02 — Candidate Workspace CW-1 root layout

- Implemented CW-1 presentation-only root layout on top of latest main: Trade Decision Board is now a full-width compact surface and Rotation Candidates a full-width detailed surface.
- Preserved current Candidate Detail, canonical candidate ordering/identity, READY/PAPER/Telegram/BE/LIVE authority boundaries, and SEB forward cohort.
- No Candidate Workspace route, chart/OHLC endpoint, browser Binance connection, or alert subsystem was introduced in CW-1.
- Added dedicated CW-1 regression coverage and updated the superseded FUI-2A 50/50 layout expectation; isolated VPS static regression run: 8/8 PASS.
- Production exact-SHA cutover remains pending; see `docs/releases/SPOT_V4_CANDIDATE_WORKSPACE_CW1_ROOT_LAYOUT_V1.md`.

## 2026-10-02 — P1 evidence-semantics correction

- Deepened the P1.1 FAST Admission review with actual PAPER fill geometry: median fill markup versus immutable planned entry is +2.14%, median TP1 remaining from fill is +2.17%, 37/47 decisive rows have <4% TP1 remaining, and 4/47 have TP1 at/below fill.
- All reported TP1 timestamps remain post-admission; the issue is remaining-capture erosion, not outcome backfill.
- Reclassified the P1.1 63.83% TP1 statistic as immutable-plan target-touch evidence, not realistic +4% capture from actual fill.
- Verified P1.2 scheduler sequencing: false-negative registration occurs before same-cycle Sonar qualification/entry decision; immutable `DECISION_MISSING` is therefore a registration-phase state until exact decision reconciliation.
- Current active decision coverage is 6/6 with zero active missing; historical raw SONAR_DECISION_MISSING rows remain auditable but cannot be treated as confirmed current BS misses.
- Next bounded tasks are P1.1R actual-fill capture semantics and P1.2R exact decision reconciliation. No trading-policy mutation.

## 2026-10-02 — P1 FAST Admission / False-Negative review closeout

- Closed P1.1 FAST Admission first review: verdict `PREREGISTER_NEW_FORWARD_TEST`; no global admission/quality threshold change.
- Closed P1.2 consolidated 2h/6h/12h False-Negative review: verdict `REPAIR` focused on decision continuity and causal requalification, not weakening INVALID/CHASE gates.
- Current evidence shows DECISION_MISSING + WAIT_RECLAIM + WAIT_RETEST account for ~89% of observed 12h +4% false-negative hits.
- Preserved P1.4 SEB `KEEP_SHADOW / WAIT_FORWARD_SAMPLE` until the existing >=30 resolved-6h gate.
- Next exact P1 task is P1.3 Primary consumed-plan STOP forensic.
- Documentation/research review only; no READY, PAPER, Telegram, BE, scheduler or LIVE-order mutation.

## 2026-10-02 — Primary-objective research roadmap audit V1

- Audited the 14 Evidence Control Center items plus active SEB Early Evidence and Consumed-Plan Comparison against `PRIMARY_SYSTEM_OBJECTIVE_V1`.
- Split decision research from causal/provenance infrastructure so R1/R2/R3/R4/SGT3 are not incorrectly treated as independent edge hypotheses.
- FAST Admission and the consolidated FAST False-Negative 2h/6h/12h program are now the immediate review queue.
- Consumed-plan raw outcome is consolidated into Primary-vs-Repeat Comparison for decision review; next diagnostic is 9 PRIMARY STOP_FIRST vs 8 PRIMARY TP1 controls.
- A3.2 already declares `READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS`; roadmap now starts A4 Strategy/Profile research integration instead of passive WAIT MORE.
- R5 remains at the frozen 30-decisive-per-cell gate, but 10 exact cells are blocked by Strategy semantics; FAST_PULLBACK 2/16 TP1 receives early non-authoritative repair diagnostic.
- SEB remains KEEP_SHADOW until its preregistered >=30 resolved 6h review gate.
- MI capability is required for the Primary Objective, but the legacy standalone MI stack remains OFF. Future MI work starts with bounded MI-R0/MI-R1 current-source/resource + breadth/participation design, not reactivation of stale Phase-1/1B services.
- Documentation/governance only; no runtime, scheduler, READY, PAPER, Telegram, BE or LIVE-order change.

## 2026-10-02 — Primary System Objective V1

- Canonicalized the current first BOTTRADE-SPOT program objective: detect useful opportunities early enough, select what is worth trading, estimate causal remaining move / realistic capture, create the complete immutable BS plan, and close the loop with measured outcomes.
- README now starts with system purpose, BS/BE boundary, capture objectives, success criteria and research-closure rules instead of historical release chronology.
- Research/observation must map to a declared decision target and close as promote candidate, repair, declared-gate collection, retire or consolidate; technical freshness/sample accumulation alone is not an end goal.
- Signal count is explicitly not the primary KPI; lead time, decision quality, capturable move, MAE/risk quality, capital velocity, actual capture efficiency and realized result are the target measurement families.
- Existing historical README release notes are preserved below the current system overview.
- Documentation/governance only; no runtime, READY, PAPER, Telegram, BE or LIVE-order mutation.

## 2026-10-02 — Consumed-plan comparison V1 production closeout

- PR #598 deployed at exact SHA `943cd63b7c671aaf4e194e231fbaa7c418253c33`; comparison module + Signal Dev runner runtime hash parity PASS.
- First natural Signal Dev cycle passed with lifecycle_error_count=0; existing consumed shadow and new comparison sidecar both PASS.
- Source/derived parity is exact: 42 frozen, 30 decisive, 10 TP1_FIRST, 20 STOP_FIRST, zero missing baseline identity.
- Comparison unit exposes 24 immutable baseline plans: PRIMARY 8/17 TP1 (47.06%) versus REPEAT 2/13 (15.38%), a descriptive +31.67 pp gap.
- All 42 fresh freezes occurred after baseline TP1 was already consumed; suppressed baseline remains provenance-only, not counterfactual PnL.
- No scheduler/service restart, market request, admission/quality threshold, READY/PAPER/Telegram/BE/LIVE-order change.

## 2026-10-02 — Consumed-plan requalification comparison V1

- Added research-only comparison keyed by immutable suppressed baseline plan `signal_id + generation_id + plan_hash`.
- The earliest frozen shadow per baseline is classified as `PRIMARY_REQUALIFICATION`; later shadows are `REPEAT_REQUALIFICATION`. Raw source rows remain unchanged.
- Current dry-run: 42 frozen rows across 24 baseline plans; primary 17 decisive = 8 TP1 / 9 STOP (47.06%), repeat 13 decisive = 2 TP1 / 11 STOP (15.38%).
- All 42/42 frozen rows had the old baseline TP1 already consumed at fresh freeze; suppressed baseline remains provenance and is not scored as a trade.
- Comparison is derived inside the existing Signal Dev PAPER cycle with no new scheduler or market request.
- No admission/quality threshold/READY/PAPER/Telegram/BE/LIVE-order change.

## 2026-10-02 — R4 multi-origin exact-lineage production closeout

- PR #596 merged/deployed at exact SHA `589e00996e219c1ee83f399169e31fc9a9d44acb`; runtime R4 hash parity and py_compile PASS.
- First natural R4 cron returned `PASS_R4_FORWARD_OUTCOME` with cycle_error_count=0 and registered BICO exactly once from deterministic earliest FAST_PULLBACK origin.
- R4 moved from STALE back to FRESH; Evidence Registry returned to 14 FRESH / 0 STALE / 0 BROKEN.
- R4.1 remained FRESH with sample 25; R5 remained FRESH with 23 members / 22 decisive.
- No cron/service/timer restart and no strategy/profile/admission/READY/PAPER/Telegram/BE/LIVE-order change.

## 2026-10-02 — R4 multi-origin exact-lineage repair V1

- Identified R4 STALE root cause: cron remained healthy, but each cycle crashed on `R2_DUPLICATE_EXACT_SIGNAL` after one immutable BICO signal acquired two valid causal FAST_PULLBACK origin events.
- R4 now collapses multi-origin evidence only when immutable R2 identity and R3 owner semantics are identical; conflicting identity/owner evidence remains fail-closed.
- Exact R3/R2 origin pairing, generation-instance parity, and R2-vs-READY plan-hash parity are now enforced before registration.
- Equivalent origins are selected deterministically by earliest owner first-seen time, then origin event ID.
- Current-source isolated replay created exactly one BICO registration with zero errors; source/downstream zero-arg regression 57/57 PASS.
- No strategy/profile/admission/READY/PAPER/Telegram/BE/LIVE-order/scheduler change.

## 2026-10-02 — Binance Read-Only Account Intelligence V1 design

- Added `docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md` as a separate design for actual Binance account balance, trade/fill/fee history, deposit/withdrawal/internal-transfer ledger, and daily/weekly/monthly reporting.
- Account balance/NAV must follow actual Binance data; a BUY cash decrease is not treated as loss, withdrawal is not treated as trading loss, and deposit is not treated as trading profit.
- Defines external-flow-adjusted account result separately from realized fill-based trading PnL and explicitly supports monthly withdrawable-profit/business-target reporting.
- Adds a Binance-account calendar distinct from the existing Signal Performance calendar; WD/deposit markers are shown separately from trading-day PnL.
- Requires a dedicated read-only API key, backend-only secret handling, permission verification, and rejection of mutation-capable keys.
- Future exact BS capture attribution may compare first-visible opportunity/plan evidence with actual fills, but remains observational and forbids symbol-only joins.
- Design-only: no runtime, credential, API connection, BS/READY/PAPER/Telegram/BE/LIVE-order or scheduler change.

## 2026-10-02 — BS research storage retention V1 production closeout

- Research Storage Retention V1 is production-active: implementation PR #584 at `cdab0779c1ea9aa890f711c79e3521192bce8c4a`; timer recurrence PR #587 at `09cef8d298f42091d06717b50a6141f4091d4f36`.
- First controlled run preserved 2,351,611,525 source bytes / 1,813,044 lines into 5 gzip archives + 5 manifests; all archives passed decompression and SHA256/byte/line parity checks.
- Compression independently saved 2,132,557,227 bytes; whole housekeeping also executed the existing discovery retention path.
- A2 freshness was recovered without lowering its 120 GiB guard; live A2 later advanced to 1236 rows and remained FRESH.
- Repaired existing housekeeping timer fired naturally at 02:04:02 CEST, service exit 0, discovery returned to 24 retained runs, and the next trigger was scheduled for 03:04:02 CEST.
- Final registry: 14 FRESH / 0 STALE / 0 BROKEN; free disk ~224.67 GiB.
- No BS gate, READY, PAPER, Telegram, BE, LIVE-order, or new-scheduler change.

## 2026-10-02 — Storage-housekeeping timer recurrence repair

- First Research Storage Retention V1 cutover successfully archived/compressed eligible evidence, but the legacy timer restored as `active (elapsed)` with no next trigger.
- Replaced the existing timer's monotonic schedule with `OnActiveSec=10min + OnUnitInactiveSec=1h`; same timer/service owner, no new scheduler.
- A2 freshness failure during cutover was independent of retention integrity and is recovered separately; the 120 GiB guard remains unchanged.

## 2026-10-02 — BS research storage retention V1

- Added bounded research retention to the existing hourly Spot storage-housekeeping owner; no new scheduler.
- `fast_strength_first.jsonl` rotates at 512 MiB under the Signal Dev runner lock and is retained as gzip with SHA256/line-count manifest.
- Four explicit stale scheduler logs are archived only when >=64 MiB, >=7 days old, and not open by a process.
- Production dry-run identified ~1.48 GB FAST audit evidence plus ~748 MB stale scheduler logs eligible for compression.
- No canonical state/evidence deletion, A2 guard change, BS gate, READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-02 — Osiris reference + MI/BS ownership + dynamic market-window design V1

- Added docs/OSIRIS_REFERENCE_MI_BS_MARKET_WINDOWS_V1.md as a research/design reference.
- Separates EXISTING M1-M5 capabilities from genuine MI gaps (whole-market breadth, persistent density, unified cross-sectional intelligence, formalized macro-risk evidence) and BS gaps (dynamic market-window decision and market-state interpretation).
- Freezes historical WIB activity priors from forward_high_mover_v4.jsonl: 06-08, 12-14, 18-20 and 21-23 WIB are candidate activity windows, not fixed trading schedules.
- Explicitly rejects BTC bullish = morning / BTC bearish = night as a system rule; macro, liquidity, breadth, flow and regime must be evaluated causally.
- Captures operator-provided Osiris Screener/Densities/Market concepts as design reference only; no third-party scoring/algorithm is adopted.
- Defines staged implementation order MI breadth -> cross-sectional intelligence -> bounded density -> read-only MI->BS contract -> BS dynamic-window research -> reviewed decision integration -> Web UI presentation.
- Documentation-only: no canonical behavior, runtime, READY, PAPER, Telegram, BE, LIVE-order or scheduler change.

## 2026-10-01 — Sonar atomic-temp hygiene V1 production closeout

- PR #576 merged and deployed from exact SHA `c9d6be39dc6bbd411110bf02dea97f6d9a6ec06a`; runtime parity 3/3 and py_compile PASS.
- Two natural Signal Dev cycles passed with lifecycle error 0 and no restart.
- Pre-cutover dead Sonar temp residue (2 forward-validation + 15 clean-forward files, ~706 MiB total) fell to zero after the first natural cycle and remained zero after the second.
- Large Sonar state/latest files are now compact (~68 MiB forward, ~59 MiB clean) and valid JSON.
- Evidence Registry remained 14 FRESH / 0 STALE / 0 BROKEN; A2 remained FRESH with 1178 rows.
- A2's 120 GiB disk guard remains unchanged; no BS gate, READY, PAPER, Telegram, BE, LIVE-order, or scheduler mutation.

## 2026-10-01 — Sonar atomic-temp hygiene V1

- Root cause of recurring Sonar orphan temp files identified: two research sidecars write 85–96 MiB pretty JSON while the parent enforced a 5-second subprocess timeout.
- Large Sonar state/latest writes now use compact JSON, dead-PID stale-temp cleanup, and normal-exception `finally` cleanup.
- Only the two large-state Sonar sidecars receive an 8-second bounded timeout; patched production-size benchmarks are ~4.60s and ~4.90s.
- A2 120 GiB disk guard is unchanged. No strategy/admission/READY/PAPER/Telegram/BE/LIVE-order change and no new scheduler.
- Predeploy executed zero-argument regression: 23/23 PASS; pytest-dependent tests were not claimed because pytest is unavailable on the VPS.

## 2026-10-01 — BS data hygiene, A2 recovery, and evidence review

- Recovered A2 Multi-Horizon Outcome from `SKIP_DISK_GUARD` without lowering the 120 GiB guard.
- Removed only project-scoped disposable/orphan storage: 292 first-pass Sonar temp files (~5.56 GiB), 141 clean+merged worktrees (~2.96 GiB), user-owned `/mnt/spot/ext` scratch (~4.92 GiB), plus the root cleanup approved by the operator.
- A2 incremental refresh PASS: `940 -> 1178` rows, `238` new anchors, `identity_drift=0`.
- Evidence Registry returned to `14 fresh / 0 stale / 0 broken`; four evidence items remain READY_FOR_REVIEW.
- FAST Admission review: 42 decisive, 26 TP1, 61.9% decisive TP1 rate; producer still forbids quality/capacity policy changes.
- FAST false-negative review: +4% hit rate is 17.80% at 2h, 36.66% at 6h, and 45.95% at 12h.
- Consumed-plan requalification remains research-only: 24 decisive, 6 TP1_FIRST / 18 STOP_FIRST, 25.0%; diagnostic repair, not promotion.
- R5 remains WAIT SAMPLE; A3.2 remains PRECALIBRATION / WAIT MORE.
- Recurring orphan atomic temp files in Sonar writers were identified as the next storage-hardening task. No BS gate, READY, PAPER, Telegram, BE, or LIVE-order mutation.

## 2026-10-01 — Performance calendar-WIB runtime closeout

- Deployed exact presentation SHA `ea7b9ac8ca5d72b388da02e4e57555b2954210a1`; stage/release parity 21/21 and HTTP filter/cohort acceptance PASS.
- Production Signal Performance now uses calendar WIB boundaries with `FILL_AT` for bounded periods; 1 Oct FAST first fill verified as TRBUSDT at 00:41 WIB.
- FAST 1 Oct cohort verified at 20 filled, TP1+ 10/20 = 50.0%.
- Post-Exit Observation filtered summary matched pagination total (8/8).
- FAST false-negative WAIT_RETEST 360m summary matched pagination total (657) with rates recomputed from 539 resolved rows.
- Analytical Research remained FRESH, presentation-only, authority NONE; filter-summary parity code active.
- fresh-rotation-web restarted only; Unified BS and Signal Dev remained active without restart; BE timers enabled=0.
- Final deploy status: `PASS_PERFORMANCE_CALENDAR_WIB_FILTER_PARITY_V1_EXACT_SHA_CUTOVER`.

## 2026-10-01 — Performance cutover durable-path correction

- Corrected the root handoff: temporary /mnt/spot/ext/worktrees paths are not operator-stable and may be cleaned.
- Canonical deployment now materializes the exact cutover script from the exact current main SHA into /mnt/spot/ext/tmp, verifies Git blob parity, then executes that file with the same SHA.
- This also prevents an older merged presentation SHA from being deployed after main advances.

## 2026-10-01 — Performance calendar-WIB controlled deploy helper

- Added root-only exact-SHA cutover helper for the calendar-WIB/filter-parity UI repair.
- Acceptance verifies Performance calendar/FILL_AT cohort, filter-aligned summary denominator, Observation filtered summaries, false-negative filtered rates, and Research labels/UI assets.
- Deployment restarts only fresh-rotation-web.service and auto-rolls back on acceptance failure.

## 2026-10-01 — Web performance calendar-WIB + filter parity V1

- Signal Performance 24/168/720 presets sekarang memakai batas hari kalender WIB dan fill_at untuk bounded performance cohort; 24 berarti hari ini 00:00–24:00 WIB (end-exclusive).
- Signal Performance summary cards sekarang memakai cohort yang sama setelah filter period/status/lane sebelum pagination.
- Post-Exit Observation dan FAST false-negative summaries sekarang mengikuti filter tabel; Observation Active diberi label global.
- Research Predicted-vs-Actual summary sekarang mengikuti filter Lane + Maturity; registry overview diberi label global.
- Ditambahkan regression coverage dan release documentation. Presentation/read-model only; tidak ada perubahan BS, READY, PAPER, Telegram, BE, LIVE, atau request Binance.

## 2026-10-01 — Comparison no-scroll + equal Market Movers deployed

- Exact presentation SHA `babb063955cbdb80d73413f0aa6bfe1f57460b62` deployed successfully.
- Desktop Trade Decision Board and Rotation Candidates now expand to bounded content height without internal horizontal/vertical scroll.
- Rotation Candidates independently verified at 10 rows.
- Market Movers Gainer/Loser body rows share 27px height; 1H/4H/24H each remain 10 Gainers + 10 Losers.
- Stage/release parity = 21/21 PASS; HTTP acceptance PASS.
- Warm mover age = 34ms; backend Binance connection = 1; browser Binance connection = 0.
- Unified BS and Signal Dev were not restarted; BE timers remain 0.
- Production remains pinned to deployed exact SHA; this docs-only closeout does not require redeployment.

## 2026-10-01 — Comparison tables no-scroll + equal Market Mover row height

- Trade Decision Board and Rotation Candidates now expand to content height on desktop instead of using fixed 348px panels with internal vertical scroll.
- Desktop comparison tables fit the panel width with `min-width:0` + fixed table layout; horizontal scroll is removed on desktop.
- Mobile <=620px keeps a bounded 360px scroll fallback and the previous minimum table widths.
- Market Movers body rows now use a shared 27px height so Top Losers visually matches Top Gainers even though only Top Gainers has per-row copy buttons.
- Root CSS asset bumped to `app.css?v=10a35`.
- Presentation-only: no BS/READY/PAPER/Telegram/BE/LIVE-order authority change.

## 2026-10-01 — Market Movers Top-10 height deployed

- Exact presentation SHA `51f50d45d04d7a0dc3420e10704cac06c844515f` deployed successfully.
- Desktop Market Movers now shows all 10 Top Gainers and all 10 Top Losers without vertical height clipping.
- 1H / 4H / 24H each verified at 10 Gainers + 10 Losers.
- Mobile remains bounded to 320px with vertical scroll.
- Stage/release parity = 21/21 PASS; HTTP acceptance PASS.
- Warm mover age = 210ms; backend Binance connection = 1; browser Binance connection = 0.
- Unified BS and Signal Dev were not restarted; BE timers remain 0.
- Production remains pinned to the deployed exact SHA; this docs-only closeout does not require redeployment.

## 2026-10-01 — Market Movers Top-10 cutover preflight grep fix

- First root cutover attempt for Market Movers Top-10 height stopped safely in SOURCE PREFLIGHT before immutable release/cutover.
- Root cause: basic-regex `grep -q` parsed the literal JavaScript `[]` in `(rows || []).slice(0, 10)` as an invalid character class.
- All literal source-preflight assertions now use `grep -Fq --`.
- Added regression preventing the regex-sensitive Top-10 renderer assertion from returning to ordinary `grep -q`.
- Failed attempt status was `FAIL_MARKET_MOVER_TOP10_HEIGHT_PRECUTOVER_NO_RUNTIME_CHANGE`; production remained on the previous presentation release.
- No BS/READY/PAPER/Telegram/BE/LIVE-order change.

## 2026-10-01 — Market Movers Top-10 full-height view

- Removed the 220px desktop height cap from Market Movers so all 10 Top Gainers and all 10 Top Losers are visible without vertical scrolling.
- Renderer remains bounded to `slice(0, 10)`; ranking/data semantics are unchanged.
- Mobile remains bounded at 320px with vertical scrolling to avoid excessive page length.
- Bumped root CSS asset to `app.css?v=10a34`.
- Source regression including current SonarV2 compatibility = 154/154 PASS before cutover-script coverage.
- Production warm mover stream verified healthy: connected, non-stale, backend Binance connection 1, browser Binance connection 0.
- Change class: presentation-only; no BS/READY/PAPER/Telegram/BE/LIVE-order authority change.

## 2026-10-01 — SonarV2 cutover acceptance-path fix

- Replaced fixed /tmp SonarV2 HTTP acceptance filenames with a unique acceptance directory inside the deployment receipt directory.
- This avoids sticky-directory protected_regular ownership collisions when the root cutover follows a sentinelx preflight.
- Added regression coverage preventing fixed /tmp acceptance filenames from returning.
- No BS, READY, PAPER, Telegram, BE, LIVE, scheduler, collector, or presentation-source change.

## 2026-10-01 — SonarV2 cutover staging-path fix

- Fixed the exact-SHA cutover staging path to use explicitly bounded SHORT and STAMP shell variables under set -u.
- Added regression coverage so the ambiguous $SHORT_ form cannot return.
- No presentation, BS, READY, PAPER, Telegram, BE, LIVE, or scheduler change from this fix itself.

## 2026-10-01 — SonarV2 exact-SHA cutover helper

- Added root-only exact-SHA presentation cutover for SonarV2 / CoinSonar V2 with self-blob verification, stage/release parity, HTTP acceptance, and automatic rollback.
- Cutover restarts only the presentation service; no new scheduler or BS/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-10-01 — SonarV2 / CoinSonar V2

- Renamed the External Intelligence page label and primary route to **SonarV2** at /sonar-v2; /live-v2 remains a backward-compatible alias.
- Added public CoinSonar V2 source as MICRO_ACCELERATION evidence with micro price change, micro volume, buy/sell dominance, and alerts-this-hour persistence.
- Raised External Intelligence Shadow schema to 1.1.0 and web wrapper schema to 1.1.0.
- Repaired Telegram published-time extraction and stabilized event identity on source + Telegram post id so repeated collector cycles do not inflate persistence.
- Existing duplicate state rows collapse by stable public-message identity on the next collector write.
- No new scheduler and no BS/READY/PAPER/Telegram/BE/LIVE authority change.

## 2026-10-01 — Final Live UI V3 FUI-8 production cutover

- Exact immutable presentation SHA `39cef3323544bdf27e0e3023af4b9a620c19ebfc` deployed successfully; previous release was `4388badf404322f3072fd3e8878c0c29f17acc40`.
- Stage/release parity = 21/21 PASS; runtime-source parity PASS; rollback artifact generated.
- Final V3 HTTP acceptance PASS: compact root 173,299 bytes; 10 Rotation candidates; 0 READY; 2 OPEN; mover age 703 ms; backend Binance connection 1; browser Binance connection 0.
- Independent warm audit PASS: root p50 1.88 ms; compact root 11.89 ms; mover 9.79 ms; Candidate Detail 2.36 ms; warm mover age 93 ms.
- `fresh-rotation-web.service` restarted successfully; Unified BS and Signal Dev were not restarted; BE timers remain 0.
- Final regression before deployment = 150/150 PASS.
- Canonical closeout: `docs/releases/SPOT_V4_FINAL_LIVE_UI_V3_FUI8_CLOSEOUT_20261001.md`.
- Deployed source SHA remains `39cef3323544bdf27e0e3023af4b9a620c19ebfc`; this docs-only closeout does not require redeployment.

## 2026-10-01 — Live UI One-Screen V3 · FUI-8 Pre-Cutover

- Added root-only exact-SHA Final Live UI V3 cutover script with self-blob provenance verification, `git archive` staging, per-file SHA256 parity, immutable release, atomic symlink cutover, receipt and rollback.
- Cutover acceptance is updated to V3: compact `/api/v3/live-root` <500KB, assets 10a37/10a33, three deep actions, max_sections=3, Live Monitor V2 + External Intelligence parity, one backend/zero browser Binance connections.
- Removed dependence on obsolete UI-R2 assertions and avoided the earlier health-port typo; all service checks use loopback 8877.
- Release permission handling uses explicit 0755 directories / 0644 files rather than the previously problematic recursive chmod expression.
- Focused pre-cutover regression = 150/150 PASS; Bash syntax, Node syntax, Python compile, diff check, isolated source acceptance and non-root rc77 guard PASS.
- Production remains `4388badf404322f3072fd3e8878c0c29f17acc40`; no service restart or runtime mutation in this checkpoint.
- Next: merge, detached exact-SHA validation, root cutover, independent receipt/runtime audit, then final docs closeout.

## 2026-10-01 — Live UI One-Screen V3 · FUI-7 Performance / Mobile Acceptance

- Added presentation-only `/api/v3/live-root` compact bootstrap; root no longer downloads full `/api/latest`.
- Compact root measured 153,004 bytes / 11.89ms p50 versus ~4.51MB / ~1.21s p50 full snapshot; heavy signal history, observation payload and Market Mover rank_index are excluded.
- Initial API footprint measured 4 requests / 265,020 bytes; initial Candidate Detail deep requests remain zero.
- Candidate Detail p50 measured 1.37–2.06ms for five current symbols.
- Warm Market Mover stream: connected, non-stale, 113ms event age, one backend Binance connection, zero browser Binance connections. Isolated source reached healthy steady-state at T+4s.
- Preserved rapid-switch stale-response guards.
- Hardened mobile Candidate Detail header/actions at <620px; desktop/internal table overflow and mobile stacking/scroll contracts are test-covered.
- VPS has no browser binary, so mobile acceptance is responsive source-contract validation, not pixel/screenshot validation.
- Regression = 144/144 PASS; Node syntax, Python compile, diff check, HTTP/performance and mover freshness acceptance PASS.
- Production remains independent Live Monitor V2 release `4388badf404322f3072fd3e8878c0c29f17acc40`; FUI-7 itself is not deployed.
- Next: FUI-8 exact-SHA cutover + final docs.

## 2026-10-01 — Live UI One-Screen V3 · FUI-6 Copy Detail + Clear

- Copy Detail now emits `BOTTRADE SPOT — CANDIDATE DETAIL` human-readable text from current validated selection only; stale stored external rows are never used.
- Missing/null/placeholder values are omitted rather than printed as `—`/`-`; no raw JSON, `Loaded: NO`, or cache identity diagnostics are copied.
- Section 05 is gated by current real READY/OPEN plan; Section 06 additionally requires valid positive entry/invalidation/target geometry.
- Client target validation now requires finite target price > 0; missing MFE/MAE is not rendered as synthetic 0/0.
- If deep detail was explicitly loaded, copy includes only the selected Detection / Structure / Targets deep section.
- Clear removes selected coin only and preserves moverWindow, decisionMode, and decisionAction; hidden Horizon/Rotation Review rerenders were removed from Clear.
- Focused regression = 136/136 PASS; Node syntax, Python compile, diff check, stale-copy rejection, missing-value filtering, Clear state-preservation and isolated HTTP acceptance PASS.
- Production changed independently during this source-only session to Live Monitor V2 release `4388badf404322f3072fd3e8878c0c29f17acc40`; receipt PASS, BS/PAPER/BE unaffected. FUI-6 itself was not deployed.
- Next: FUI-7 Performance / mobile acceptance.

## 2026-10-01 — Live UI One-Screen V3 · FUI-5 Deep Lazy Detail

- Replaced generic Load Deep Detail / Expand All with three explicit actions: Show Detection Evidence, Show Full Structure, Show Extended Targets.
- Initial root and normal candidate selection still perform zero candidate-detail request; first explicit action fetches one bounded per-symbol payload and later actions reuse the identity-bound cache.
- Removed Cache / Version Identity from operator-facing deep sections; identity remains internal response metadata and stale-response guard.
- Extended Targets now accepts current real OPEN or READY plans, requires valid entry/invalidation/target geometry, and caps the ladder at TP10.
- Deep opportunity/generation identity falls back to the current plan when a READY/OPEN symbol is no longer in Rotation Candidates.
- PRE-SIGNAL/WAIT cannot activate targets; unavailable deep targets return no entry/invalidation/target geometry and explicitly preserve MAGNITUDE ROOM != ACTIVE TARGET PATH.
- Synthetic READY/WAIT/OPEN fixtures PASS; natural NOMUSDT OPEN and RADUSDT PRE-SIGNAL HTTP acceptance PASS.
- Focused regression including current External Intelligence sidecar compatibility = 127/127 PASS; Node syntax, Python compile and diff check PASS.
- Production runtime remains immutable `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. Next: FUI-6 Copy Detail + Clear V3 alignment.

## 2026-10-01 — Live UI One-Screen V3 · FUI-4 Candidate Detail Compact

- Compacted Candidate Detail default surface to 01 Current Condition, 02 Sonar/Early Detection, 03 Current Actionability, 04 Next Condition.
- Current Condition now shows only operator-useful Price/Source/Stage/Structure/RS/Flow/Anti-Chase/Horizon/Expected Start/Expected Move fields.
- Section 05 SIGNAL / TRADE PLAN requires current real READY/OPEN identity and omits missing fields instead of printing fake placeholders.
- Section 06 RISK / TARGET / ROOM additionally requires valid current entry/invalidation/target geometry.
- Current plan lookup includes OPEN first and current valid READY second, so universal surface clicks can expose a real current plan without synthesis.
- PRE-READY/WAIT/INVALID fake-geometry fixture produces no 05/06 sections.
- Natural lifecycle changed INITUSDT READY→OPEN during the session; final acceptance observed 3 valid OPEN plans and 0 READY.
- Rebased regression including upstream Live Monitor V2/External Intelligence compatibility = 117/117 PASS; Node syntax, Python compile, diff check and isolated HTTP/source acceptance PASS.
- No runtime/service/BS/READY/PAPER/Telegram/BE/live-order/Binance-stream mutation. Next: FUI-5 Deep lazy detail V3 alignment.

## 2026-10-01 — Live Monitor V2 / External Intelligence Shadow V1

- Added SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1, a read-only public-Telegram event collector for whale flow, movers, liquidation, orderbook-source health, and qualifying smart-money/on-chain evidence.
- Added timestamp-only observational correlation against existing Sonar and FAST-strength event ledgers.
- Added separate simple page /live-v2 named Live Monitor V2, with compact KPIs, External Radar, Source Health, Correlation legend, and Recent External Events.
- Live Monitor V2 uses the operator-selected visual baseline 5a8907318a2727ef17b099c8f922559d763fded4 through an isolated baseline stylesheet while integration remains additive to the active presentation.
- Added read-only API /api/v2/external-intel.
- Collector runs from the existing Unified BS five-minute cycle as a fail-open research sidecar; no new scheduler is added and the browser performs no external-provider fetch.
- No BS/READY/PAPER/Telegram/BE/LIVE authority changes.

## 2026-10-01 — Live UI One-Screen V3 · FUI-3 Source Checkpoint

- Hardened universal row-click from Top Gainers, Top Losers, Trade Decision Board, Rotation Candidates, and Open PAPER into one Candidate Detail surface.
- Added selection identity: source, symbol, opportunity_id, generation_id, signal_id, plan_hash, mover-window context and monotonic selectionVersion.
- Centralized refresh reconciliation; same-symbol new opportunity/generation and missing current source rows fail closed instead of reusing stale snapshots.
- External detail no longer falls back to stored stale row data when the current source row disappears.
- Sonar and lazy deep-detail responses require current request sequence + selectionVersion + symbol; deep detail also validates current opportunity/generation/signal/plan identity where available.
- Market Mover window changes invalidate prior external mover selection context.
- Dedicated mover-copy, PAPER pin and PAPER copy controls retain stopPropagation behavior.
- Focused regression = 104/104 PASS; Node syntax, Python compile, diff check, synthetic same-symbol identity fixture and isolated HTTP/source acceptance PASS.
- Production remains immutable `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. Next: FUI-4 Candidate Detail compact 01–04 + conditional 05–06.

## 2026-10-01 — Live UI One-Screen V3 · FUI-2C Source Checkpoint

- Hardened Rotation Candidates as a distinct PRE-SIGNAL source panel; it now consumes only `rotation_candidates`, with no generic `candidates` fallback for root rendering or symbol lookup.
- Valid source contracts are explicit: `UNIFIED_OPPORTUNITY` requires canonical identity + opportunity_id and no reserve flag; `FRESH_ROTATION_RESERVE` requires reserve flag with no canonical identity/opportunity_id. Invalid source rows are excluded fail-closed.
- Preserved source order without UI re-sort: `presentation_rank` is visible order, `source_rotation_rank` is retained provenance and may contain valid gaps after READY/signaled exclusions.
- Added compact provenance line (`UNIFIED/RESERVE · SRC#n`) plus DOM/tooltip presentation rank, source rank, scope and opportunity identity.
- Source selection is explicit `ROTATION_SOURCE`; selected candidate refresh and mover-to-current-candidate lookup reuse the validated source contract.
- Panel status reports valid/visible counts, UNIFIED/RESERVE mix, source-order state, PRE-SIGNAL scope and invalid exclusions.
- Source mix remains dynamic: observed 6 Unified + 4 Reserve earlier, then 10 Unified + 0 Reserve after normal upstream refresh; no mix is hard-coded.
- Focused regression = 94/94 PASS; Node syntax, Python compile, diff check, synthetic contract fixture and isolated HTTP/source acceptance PASS.
- No runtime/service/BS/READY/PAPER/Telegram/BE/LIVE-order/Binance-stream mutation. Next: FUI-3 Universal Click / stale-selection protection.

## 2026-10-01 — Live UI One-Screen V3 · FUI-2B Source Checkpoint

- Activated Trade Decision Board read-model with ALL/FAST/MEDIUM/HOLD/ROTATION and ALL/ENTRY/NEAR/WATCH/WAIT filters.
- ENTRY NOW is hard-bound to current READY rows with valid canonical plan geometry and not-already-OPEN ownership; `active_signals` is never an entry source.
- PRE-SIGNAL actionability is presentation-only: NEAR ENTRY / WATCH / WAIT / EXTENDED / INVALID from current blocker, immediate-flow, RS, structure, Sonar and anti-chase evidence.
- Board ranking is explicit lexicographic ordering; no new global/horizon/rotation magic score is used.
- PRE-SIGNAL Potential remains room-class only; numeric current-plan potential comes only from real READY target geometry.
- ROTATION mode uses economic OPEN rows as context only and compares candidates against the weakest current OPEN health state; no auto sell/buy.
- READY selection is fail-closed across refresh and is cleared when the current READY row disappears.
- Sonar refresh rerenders the board; no additional Binance connection/request is introduced.
- Current natural snapshot had 10 rotation / 0 READY-pending / 0 OPEN, so deterministic synthetic acceptance covered READY/OPEN/NEAR/WAIT/EXTENDED paths.
- Focused regression = 84/84 PASS; Node syntax, Python compile, diff check and isolated HTTP/source acceptance PASS.
- Production remains immutable `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. Next: FUI-2C compact Rotation Candidates hardening.

## 2026-10-01 — Live UI One-Screen V3 · FUI-2A Source Checkpoint

- Implemented V3 one-screen layout source: Market Movers → side-by-side Trade Decision Board / Rotation Candidates → Open PAPER → Candidate Detail.
- Trade Decision Board is intentionally fail-closed in FUI-2A: disabled ALL/FAST/MEDIUM/HOLD/ROTATION and ALL/ENTRY/NEAR/WATCH/WAIT controls, no synthetic decision rows, no ENTRY authority.
- Preserved Rotation Candidates as a distinct source-candidate panel and compacted it to #/Coin/Score/Stage-Status/Flow/Freshness/Move-Room; default visible source rows bounded to 10.
- Added desktop density contract: mover viewport 220px, two equal comparison columns, 348px comparison panels with internal scroll; stacks below 1100px.
- Focused compatibility regression = 74/74 PASS; Node syntax, Python compile, diff check, isolated HTTP acceptance PASS.
- Production runtime remains immutable release `a8bd30547b60aa578d748b1ee6e1d6a563f93504`; no service/BS/READY/PAPER/Telegram/BE/LIVE-order mutation.
- Next: FUI-2B Trade Decision Board read-model under V3 source/authority contract.

## 2026-10-01 — Final Live UI Simplification · FUI-1 Source Checkpoint

- Simplified root source to compact BTC/USDT.D/Market freshness/BS freshness/Open header plus exactly four primary panels: Market Movers, Rotation Candidates, Open PAPER Positions, Candidate Detail.
- Removed standalone root Current Sonar, Recent Strong, FAST/MEDIUM/HOLD horizon tables, Rotation / Replacement Review, and the large operational KPI grid; backend/read models remain intact.
- `renderMeta()` now tolerates removed legacy metric nodes and mover freshness is mirrored into the compact header without a new Binance connection/request.
- Root HTML source preview decreased from deployed 15,001 B to 8,854 B; this is HTML-only and does not yet solve the ~4.55MB `/api/latest` payload targeted by FUI-8.
- Focused FUI-1/UI-1..UI-7/Sonar/BTC-resilience gate: 68/68 PASS; Node syntax, Python compile, diff check and isolated HTTP root acceptance PASS.
- Production runtime remains immutable release `a8bd30547b60aa578d748b1ee6e1d6a563f93504`; no service restart or BS/READY/PAPER/Telegram/BE/LIVE-order mutation.
- Next: FUI-2 Rotation Main Table read model and filters.

## 2026-10-01 — Final Live UI Simplification · FUI-0 Audit / Plan

- Added canonical plan `docs/plans/SPOT_V4_FINAL_LIVE_UI_SIMPLIFICATION_PLAN_20261001.md`.
- Final root target is one compact header plus exactly four operator areas: Market Movers, Rotation Candidates, Open PAPER Positions, Candidate Detail.
- Standalone root Current Sonar, Recent Strong, FAST/MEDIUM/HOLD Horizon tables, and Rotation Review are demoted to evidence/read-model inputs or dedicated-page/detail capability; data is not deleted.
- FUI-0 read-only runtime audit: root HTML 15,001 B; `/api/latest` 4,545,573 B p50 ~263.69 ms; current Sonar 28,313 B p50 ~6.47 ms; Recent Strong 8,068 B p50 ~3.08 ms; live movers 76,846 B p50 ~11.44 ms.
- Key first-load resources are ~4.82MB before cache/compression. Full `market_movers` + `signal_history` account for ~93.5% of `/api/latest`, making compact-root projection a required FUI-8 performance target.
- Identified an authority gap for the final `ENTRY NOW` filter: current `rotation_candidates` is PRE-SIGNAL only. FUI-2 must union PRE-SIGNAL rotation with current `ready_pending_positions`, exclude OPEN positions, and must not treat backward-compatible `active_signals` as entry authority.
- Re-checked official Binance Spot rolling-window stream contract: `!ticker_{windowSize}@arr`, 1h/4h/1d, 1000ms updates, changed tickers only. Existing UI-5 stateful backend cache remains valid.
- FUI-0 made no runtime/service/BS/READY/PAPER/Telegram/BE/LIVE-order changes. Next session: FUI-1 Simplify Root.

## 2026-10-01 — Live UI Revision 2 · UI-0 / UI-1 / UI-2 / UI-3 / UI-4 / UI-5 / UI-6 / UI-7 source checkpoint

- Completed the bounded UI-0 read-only baseline audit against active immutable presentation release `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19`.
- Removed only the redundant Live-root Observation Monitoring card / duplicate `Buka Observation` CTA in source.
- Observation top navigation/page/backend, Open PAPER Positions and Candidate Detail remain unchanged.
- No runtime deploy/service restart and no BS/READY/PAPER/Telegram/BE/gate/LIVE-order mutation.
- Shared click-to-detail selection shell is source-complete for Rotation, Top Gainers/Losers, Sonar Current Pulse, and Open PAPER Positions; Clear preserves the mover window and source-only rows cannot synthesize Entry/SL/TP/READY.
- Focused UI-1 regression gate: 9/9 PASS; Node syntax and diff checks PASS.
- UI-2 adds read-only horizon projections for FAST 15–60m, MEDIUM 2–8h, and HOLD/FRESH 8–24h using current BS evidence only; Expected Start, room/potential, Capture Horizon, and Capital Velocity stay semantically separate.
- UI-2 does not synthesize Entry/SL/TP/READY, mutate canonical Lane/BS authority, or add browser-side Binance connections.
- Focused UI-1/UI-2 regression gate: 13/13 PASS; Node syntax, Python compile, and diff checks PASS.
- UI-3 replaces the old flat Candidate Detail with Revision 2 semantic order 01–06; Signal/Risk sections are conditional on real OPEN plan geometry only.
- Candidate Sonar uses the existing per-symbol read model with late-response protection; missing historical peak-memory is shown as unavailable rather than inferred and remains UI-4 scope.
- Focused UI-1/UI-2/UI-3 regression gate: 19/19 PASS; Node syntax, Python compile, and diff checks PASS.
- UI-4 separates Sonar Current Pulse Top 8 from bounded 24H Recent Strong Detections and restores peak state/score/time to Candidate Detail from existing pulse-event history.
- Recent Strong is read-only (`decision_authority=NONE`), excludes Current Top 8 on the root surface, uses a 60-second latest-only cache, and does not change Sonar detector thresholds/capacity or add Binance requests.
- Current acceptance recovered historical peaks for MOVR/ARK/GTC even after their current Sonar states changed; no historical detection is converted into entry authority.
- Focused UI-1/UI-2/UI-3/UI-4 regression gate: 27/27 PASS; ephemeral loopback HTTP acceptance, Node syntax, Python compile, and diff checks PASS.
- UI-5 adds one presentation-backend Binance Spot combined rolling-window stream (`1h/4h/1d`) with stateful merge cache, async exchangeInfo filtering, 5s stale fallback, and zero browser-to-Binance connections.
- Root Live consumes Top-10 from `/api/v2/market-movers/live` every 3s while visible; producer mover snapshot remains the fail-safe fallback when stream is stale/bootstrap.
- Binance parity acceptance showed Top-10 overlap 10/10 for 1H/4H/24H; final stream event age ~36–287ms and Top-10 endpoint ~76.5KB / ~11.6ms.
- Focused UI-1..UI-5 regression gate: 34/34 PASS; WebSocket/filter/parity/ephemeral HTTP acceptance, Node syntax, Python compile, and diff checks PASS.
- UI-6 adds presentation-only Rotation / Replacement Review for OPEN position vs current Rotation candidate using lane capture budget, TP progress, flow, 1H/4H movement, RS24, room, freshness, Expected Start, and anti-chase.
- HOLD_STALLED / HOLD_DEGRADED remain review states, not SELL authority; candidate BS blocker remains authoritative and no automatic sell/buy or READY promotion is introduced.
- Exact capital nominal is not present in the current PAPER presentation payload, so UI-6 reports `1 OPEN SLOT` instead of synthesizing USDT capital locked.
- Current acceptance snapshot had 0 OPEN PAPER positions; deterministic function tests cover LOW/MEDIUM/HIGH and chase-blocked review paths without creating fake production positions.
- Focused UI-1..UI-6 regression gate: 42/42 PASS; Node syntax, Python compile, and diff checks PASS.
- UI-7 adds lazy per-symbol deep detail with bounded Detection Evidence, Full Structure, Extended Targets, and Cache/Version Identity; initial page load performs no deep fetch.
- Deep requests are protected by AbortController, request sequence, selected-symbol, and source-generation checks; browser cache is generation-bound.
- Extended Targets are projected only from current OPEN plan geometry and bounded to TP10; PRE-READY remains `NO_CURRENT_PLAN_GEOMETRY` and magnitude room is not converted into an active target path.
- Copy Detail now emits one human-readable semantic 01–06 text projection for Rotation/external selection and includes deep evidence only when loaded; no JSON dump.
- Real deep payload acceptance was ~3KB, ~180ms first post-snapshot fetch and ~4ms warm same-generation; synthetic 12-target OPEN plan correctly returned TP1–TP10 with truncation.
- Focused UI-1..UI-7 regression gate: 50/50 PASS; ephemeral HTTP acceptance, Node syntax, Python compile, and diff checks PASS.
- UI-8 pre-cutover validation completed: broad presentation regression 115/115 PASS, JS/Python/diff checks PASS, and isolated UI-8 HTTP/freshness/performance acceptance PASS.
- Added `deploy/live_ui_r2_ui8/cutover.sh`: root-only exact-SHA self-verifying immutable presentation cutover with file parity, pre/post latency, UI-1..UI-7 feature acceptance, automatic rollback, and retained receipt.
- Production remains on `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19` because SentinelX runs as UID 994 and production lifecycle requires root. No privilege escalation was attempted.
- First UI-8 root attempt at `ce4da6f514e66661445c92ee55fc4a7a3f884d06` failed safely before the atomic symlink cutover because the script used invalid chmod mode `a+rH`; production remained on `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19` with unchanged presentation service PID/start time.
- Corrected immutable-release hardening to `chmod -R a+rX,go-w` and hardened failure receipts to distinguish `FAIL_UI8_PRECUTOVER_NO_RUNTIME_CHANGE` from a real `FAIL_UI8_ROLLED_BACK`.
- Corrected UI-8 exact-SHA production cutover PASSED at `a8bd30547b60aa578d748b1ee6e1d6a563f93504`: 17/17 stage parity, 17/17 release parity, HTTP feature acceptance, and runtime-source parity all PASS.
- Production `presentation/current` now points to immutable release `a8bd30547b60aa578d748b1ee6e1d6a563f93504`; only `fresh-rotation-web.service` restarted. Unified BS/PAPER did not restart, BE timers remain disabled, and live-order behavior did not change.
- Final receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_LIVE_UI_R2_UI8-a8bd3054-20260930T220328Z/deploy.receipt.txt`; rollback script is retained in the same directory.
- Independent post-cutover audit confirmed UI `FRESH`, decision authority `NONE`, live mover stream connected with ~173ms event age, zero browser Binance connections, Candidate Deep Detail/Observation/Performance/Research/Sonar all healthy.
- Live UI Revision 2 UI-0..UI-8 is closed as deployed. The failed never-activated `ce4da6f5...` release remains unreferenced and is retained only for forensic trace.
## 2026-09-30 — SOP Analysis Data Packet V2.2 Production Activation

- Deployed exact merged SHA da590e3e97a7219cf13ac24c8cb9345b5ecad656 from PR #521.
- Runtime hash parity and py_compile PASS for packet core, runner, and S1 adapter.
- MOVRUSDT and ARKUSDT production packet acceptance PASS with analysis_ready=true, source_errors=0, Sonar evidence present, and unchanged decision authority NONE.
- S1 Data Packet 2.2 compatibility acceptance PASS; A2 outcome read remains false.
- No service/timer restart, new scheduler, Sonar detector/capacity change, READY/PAPER/Telegram/BE/LIVE-order mutation.

## 2026-09-30 — Web Project Progress Status V1 Production Closeout

- PR #520 merged at exact SHA `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19`.
- Presentation cutover PASS with `16/16` stage parity, `16/16` release parity, and HTTP acceptance PASS.
- Production `/research` now exposes server-side project progress semantics and live consumed-plan status.
- Cutover snapshot: `registered=50`, `frozen=4`, `open=4`, `decisive=0`; validation remains `WAIT_SAMPLE` and promotion remains `NOT_ELIGIBLE_YET`.
- Only `fresh-rotation-web.service` restarted; Unified BS and Signal Dev PAPER timers stayed active. No BS/READY/PAPER/Telegram/BE/gate/LIVE-order mutation.

## 2026-09-30 — Web Project Progress Status V1

- Added a server-side project status/control-plane projection to Evidence Control Center with explicit `DONE`, `ACTIVE_COLLECTING`, `WAIT_SAMPLE`, `WAIT_MORE`, `PRECALIBRATION`, `PENDING`, `RETIRED`, and `FINAL_UI` semantics.
- Registered `FAST_CONSUMED_PLAN_REQUALIFICATION` as a first-class evidence source and exposed live registered/frozen/open/TP1_FIRST/STOP_FIRST/decisive metrics.
- `/research` now shows current roadmap state, consumed-plan runtime focus, validation status, promotion eligibility, next gate, and source without browser-side promotion inference.
- Evidence Registry schema advances to `1.1.0`; existing Evidence Queue and A1/A2/A3 views remain intact.
- Presentation-only: no BS, READY, PAPER, Telegram, BE, gate, scheduler, or LIVE-order change.

## 2026-09-30 — SOP Analysis Data Packet V2.2 Sonar Handoff

- Upgraded the preferred SOP analysis evidence packet to schema 2.2.0 and bound it to SOP-ANALISIS-CRYPTO-v2.1.md.
- Added read-only symbol-bounded sonar_context and sonar_transition projections from existing Micro Sonar, Unified Attention Sonar, FAST Strength, Major-Mover, qualification, and Entry Decision artifacts.
- Preserved raw Binance evidence and assistant reasoning authority; Sonar detection remains distinct from entry/admission.
- Missing or stale Sonar detail remains PARTIAL/UNAVAILABLE instead of being reconstructed from later outcomes.
- S1 Analytical Adapter now accepts historical 2.1.0 and current 2.2.0 packets without mutating Sonar handoff blocks.
- No Sonar detector/capacity, scheduler, READY, PAPER, Telegram, BE, or LIVE-order change.

## 2026-09-30 — FAST Consumed-Plan Shadow R1/R1.1 Production Closeout

- R1/R1.1 lifecycle-accounting repair is production-active at exact merge SHA `a25d1ca66c4e3b0225ff112de50220d4b71722ad` with runtime hash parity PASS.
- Natural PAPER cycle PASS: 13 registrations, 1 frozen PHAUSDT plan, 5 active WAIT, 7 superseded-before-requalification, 0 decisive outcomes, and lifecycle_error_count=0.
- Frozen PHAUSDT remains correctly `SHADOW_PLAN_FROZEN / OPEN`; obsolete episode registrations no longer masquerade as active WAIT.
- No service/timer restart and no canonical admission, READY, PAPER, Telegram, BE, gate, or LIVE-order mutation.
- Forward status remains WAIT SAMPLE; no promotion is authorized.

## 2026-09-30 — FAST Consumed-Plan Shadow Detached Frozen-State R1.1

- Natural-cycle verification after R1 found a frozen PHAUSDT shadow plan whose source lifecycle row had left the current loop, leaving persisted registration state incorrectly labelled WAIT.
- Persisted registrations with an immutable shadow plan are now always normalized to `SHADOW_PLAN_FROZEN` before outcome observation, even when detached from current lifecycle input.
- Research bookkeeping only; no gate, admission, READY, PAPER, Telegram, BE, scheduler, or LIVE-order change.

## 2026-09-30 — FAST Consumed-Plan Shadow Superseded Lifecycle R1

- Corrected research-only lifecycle accounting so unfrozen consumed-plan registrations no longer remain active WAIT after the same symbol moves to a different latest generation / FAST-strength episode.
- New terminal research state: `SUPERSEDED_BEFORE_REQUALIFICATION`; temporary source gaps do not close registrations.
- Added `superseded_before_requalification` summary telemetry and explicit supersession journal events.
- Frozen shadow plans remain immutable and continue outcome observation across later identity rolls; later WAIT snapshots can no longer demote `SHADOW_PLAN_FROZEN` state.
- Live proof before R1: PHAUSDT had a naturally frozen DIRECT_ENTRY plan but was relabelled WAIT by V1; R1 dry-run restores `SHADOW_PLAN_FROZEN / OPEN`.
- No canonical admission, READY, PAPER, Telegram, BE, scheduler, gate, or LIVE-order change.

## 2026-09-30 — FAST Consumed-Plan Requalification Shadow V1 Production Activation

- Deployed exact merged SHA `2c230cd489cb42b03ea734058263a9a38929250c` with module/runner runtime hash parity PASS using the existing Signal Dev runner lock.
- First natural cycle at `2026-09-30T06:33:47.092952Z` returned Signal Dev `PASS_WITH_BLOCKED_ROWS`, lifecycle errors 0, and shadow status PASS.
- Shadow cohort started with 5 consumed-plan registrations, 0 fresh plans frozen, and all 5 still waiting under unchanged current qualification gates.
- No new scheduler, service/timer restart, automatic promotion, admission/READY/PAPER/Telegram/BE/LIVE mutation.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FAST_CONSUMED_PLAN_REQUAL_SHADOW-2c230cd4-20260930T063237Z/deploy.receipt.txt`.

## 2026-09-30 — FAST Consumed-Plan Requalification Shadow V1

- Added a forward-only research shadow for current FAST-strength episodes suppressed because their immutable READY plan was already consumed before admission.
- The shadow requires exact current FAST-strength episode identity in both qualification and Entry Decision and preserves existing RS, immediate-flow, anti-chase, resistance, BTC-context and structural-risk gates.
- A fresh shadow plan freezes current causal entry/invalidation/target geometry only after the existing qualification and Entry Decision are actionable; the old plan remains provenance-only and is never revived.
- No historical backfill or new scheduler. Research output has decision authority NONE, automatic promotion false, and no admission/READY/PAPER/Telegram/BE/LIVE mutation.
- Predeploy validation: py_compile PASS; 76/76 targeted zero-argument tests PASS; current-state dry-run registered four consumed-plan candidates and froze zero plans because current gates still required WAIT.
- Production deployment remains pending.

## 2026-09-30 — R4 Waiting-Owner Boundary Repair Production Activation

- Deployed exact merged SHA `7807dd40c809bedf2c2a9b2d1e1898f70a987533` to the R4 runtime with exact blob parity.
- First natural 5-minute cycle passed at `2026-09-30T04:50:01.916489Z`: `PASS_R4_FORWARD_OUTCOME`, 11 registrations, 2 waiting R3 owners, 9 decisive, 0 cycle errors.
- Evidence Registry reclassified `R4_FORWARD_OUTCOME` from BROKEN to FRESH / ACTIVE_COLLECTING; aggregate Registry health became 11 fresh, 2 stale, 0 broken.
- Existing R4.1 and R5 artifacts remained PASS with zero cycle errors and no automatic promotion.
- Deployment used the existing cron flock; no service/timer restart and no R3 policy, promotion gate, Binance request budget, BS/READY/PAPER/Telegram/BE/LIVE mutation.

## 2026-09-30 — R4 Forward Outcome Waiting-Owner Boundary Repair V1

- Root-caused persistent `R3_OWNER_NOT_RESOLVED` cycle errors to two valid R3 `WAIT_EXACT_LANE_ORIGIN` rows, not corrupted owner identities.
- R4 now skips the three producer-defined R3 WAIT statuses before exact registration and reports waiting-owner counts separately from cycle errors.
- Unknown/malformed R3 owner states remain fail-closed; exact lineage, immutable READY plan hash, lane, geometry and first-touch semantics are unchanged.
- Current live-source replay: 11 resolved registrations, 2 waiting owners, 0 source-chain errors.
- Validation: 19/19 R4 direct tests PASS; 52 zero-arg R4/R4.1/R5/Registry tests PASS; py_compile and git diff check PASS.
- No promotion gate, R3 policy, Binance request budget, BS/READY/PAPER/Telegram/BE/LIVE mutation. Production deploy pending.

## 2026-09-30 — Evidence Control Center V1 / E6 Production Activation

- Activated E6 `/performance` evidence integration from exact merged SHA `15c9d675171b4e09c20563805f28c91c5669b7a1`.
- Stage, release, and post-cutover presentation parity passed `16/16`; previous release was `c944eee494ca41fce9ce539ca6ebbe822007d056`.
- `/health`, Performance API, Performance Evidence API, Evidence Registry, `/performance`, `/observation`, `/sonar`, and `/research` all passed runtime acceptance.
- Signal Dev lane closeout: FAST 377 signals / 248 decisive / 163 TP1+; MEDIUM 40 / 27 / 15; SWING 17 / 15 / 9.
- A2 closeout: 818 rows; FAST 753 / MEDIUM 48 / SWING 17; 6h median MFE 2.7636%, MAE -1.6999%.
- `cohort_mixing=false`; small macro-regime cells remain observational and receive no presentation-layer promotion interpretation.
- Evidence Registry closeout: 13 total, 12 fresh, 0 stale, 1 broken, 4 ready-for-review.
- Only `fresh-rotation-web.service` restarted; Unified BS and canonical Signal Dev PAPER timers remained active.
- No new Binance request or BS/READY/PAPER/Telegram/BE/LIVE-order mutation.

## 2026-09-30 — Evidence Control Center V1 / E6 Performance Integration

- Added read-only `/api/v2/performance/evidence` and expanded `/performance` with lane performance, persisted macro-regime breakdown, A2 multi-horizon MFE/MAE, and Registry readiness.
- Signal Dev decisive is TP1+ plus CLOSED_INVALID-before-TP1; `CLOSED_PRE_TP1_FAILURE` remains a separate metric.
- A2 canonical READY research evidence remains a separate cohort with `cohort_mixing=false`; it is not presented as realized Signal Dev PnL.
- Live replay: FAST 377 signals / 248 decisive; MEDIUM 40 / 27; SWING 17 / 15. A2 has 818 rows; 6h median MFE 2.7636%, MAE -1.6999%.
- BTC/USDT.D breakdown uses persisted Signal Dev `macro_regime`; no retroactive current-market join.
- Validation: 43/43 direct regression PASS, JS/Python compile PASS, live-source replay PASS, duplicate DOM IDs 0.
- No new Binance request, BS/READY/PAPER/Telegram/BE/LIVE mutation. Production deploy remains pending.

## 2026-09-30 — Evidence Control Center V1 / E5 Production Activation

- Activated E5 `/observation` evidence integration from exact merged SHA `c944eee494ca41fce9ce539ca6ebbe822007d056`.
- Stage, release, and post-cutover presentation parity passed `16/16`; previous release was `f22226b5260da6b1a9474f0af00a30be39c8110d`.
- `/health`, Post-Exit API, False-Negative API, Evidence API, `/observation`, `/sonar`, and `/performance` all passed runtime acceptance.
- Closeout Post-Exit state: observation_active 20, monitoring_rows 18, closed TP1 11, PRE-TP1 closed 6, reconciled 1, counterfactual TP2+ 10.
- Closeout FAST False-Negative 6h state: 766 registered, 489 resolved, +4% 24.3354%, +10% 8.5890%; BTC regime remains `NOT_RECORDED_IN_SOURCE_V1`.
- Evidence Registry closeout: 13 total, 12 fresh, 0 stale, 1 broken, 4 ready-for-review.
- Only `fresh-rotation-web.service` restarted; Unified BS and canonical Signal Dev PAPER timers remained active.
- No new Binance request, producer/scheduler change, BS/READY/PAPER/Telegram/BE/LIVE-order mutation.

## 2026-09-30 — Evidence Control Center V1 / E5 Observation Integration

- Split `/observation` into Post-Exit Observation and FAST False-Negative Observation evidence planes while preserving the existing post-exit contract.
- Added read-only `/api/v2/observation/false-negative` over the persisted FAST false-negative producer with lane/classification/horizon/outcome filtering and horizon-snapshot outcome semantics.
- Explicitly surface BTC regime as `NOT_RECORDED_IN_SOURCE_V1`; no historical row is joined to current BTC conditions.
- Added fail-closed checks for authority, automatic promotion, outcome-feedback, execution-effect, quality/capacity change, and trading mutation flags.
- Live source replay: Post-Exit 18 monitoring rows; False-Negative 758 registered, 659 resolved at 2h, 483 at 6h, 190 at 12h.
- No new Binance request, producer/scheduler change, BS/READY/PAPER/Telegram/BE/LIVE mutation. Production deploy remains pending.

## 2026-09-30 — Evidence Control Center V1 / E4 Production Activation

- Activated E4 `/sonar` evidence integration from exact merged SHA `f22226b5260da6b1a9474f0af00a30be39c8110d`.
- Stage, release, and post-cutover presentation parity all passed `16/16`; previous release was `68daba91cd356f5cc57cad5cd62172f183ce17da`.
- `/health`, `/api/v2/sonar`, `/api/v2/research/evidence`, and `/sonar` all returned HTTP 200 after cutover.
- E4 Sonar markers and decision-forward/Evidence Registry contracts passed runtime acceptance.
- Closeout decision-forward state: 10,671 registered episodes, 226 actionable registered, 209 actionable resolved 180m, `SAMPLE_READY_MANUAL_REVIEW`, automatic promotion false.
- Evidence Registry closeout: 13 total, 12 fresh, 0 stale, 1 broken, 4 ready-for-review.
- Only `fresh-rotation-web.service` restarted; Unified BS and canonical Signal Dev PAPER timers remained active.
- No Sonar scheduler, market request, BS/READY/PAPER/Telegram/BE/LIVE-order mutation.

## 2026-09-30 — Evidence Control Center V1 / E4 Sonar Integration

- Extended `/sonar` with FAST Decision Coverage and FAST Evidence Registry readiness while preserving Sonar as research/presentation-only.
- Reused existing `decision_forward` fields for registered/actionable/resolved/pending cohort display and action distribution across DIRECT_ENTRY, BREAKOUT_CONFIRMATION, WAIT_RETEST, WAIT_RECLAIM, WAIT_PULLBACK, CHASE and INVALID.
- Did not invent unsupported eligible/covered/missing coverage semantics; the UI labels only persisted fields actually present in the producer contract.
- FAST evidence cards render Registry-provided health, maturity, review readiness, promotion readiness and next action without browser-side threshold decisions.
- No new scheduler, market request, BS/READY/PAPER/Telegram/BE/LIVE mutation. Production deploy remains pending.
- See `docs/releases/SPOT_V4_EVIDENCE_CONTROL_CENTER_V1.md`.

## 2026-09-30 — Evidence Control Center V1 / Production Activation

- Activated E1/E2/E3 in production from exact merged SHA `68daba91cd356f5cc57cad5cd62172f183ce17da`.
- Presentation stage/release/post-cutover parity all passed `16/16`; previous release was `76e3a18cee697d8a8a5762a55dcd175d1cbf3692`.
- `/health`, `/api/latest`, `/api/research/latest`, `/api/v2/research/evidence`, and `/research` all returned HTTP 200 after cutover.
- Only `fresh-rotation-web.service` restarted; Unified BS and canonical Signal Dev PAPER timers remained active.
- Registry closeout: 13 total, 10 fresh, 2 stale, 1 broken, 4 ready-for-review; all items remain `promotion_ready=false`.
- R4 remains visibly BROKEN due producer cycle errors; SGT3 and R1 were STALE from freshness expiry. These are evidence-health states, not deployment failure or trading authority.
- Rollback and deployment receipt are retained under the Evidence Control Center deployment directory.
- No BS/READY/PAPER/Telegram/BE/LIVE-order mutation.

## 2026-09-30 — Evidence Control Center V1 / E3 Research UI

- Converted `/research` into an additive Evidence Control Center while preserving all existing A1/A2/A3 and Predicted-vs-Actual research sections.
- Added evidence health counters, Needs Attention cards, filterable evidence queue, and explicit What/Ready/Next operator semantics.
- UI consumes `/api/v2/research/evidence` and does not calculate promotion thresholds or promotion readiness in JavaScript.
- Replaced unconditional 60s interval refresh with visibility-aware bounded timeout refresh.
- Bumped research JS/CSS asset versions for immutable static caching.
- No scheduler, market fetch, BS/READY/PAPER/Telegram/BE/LIVE mutation or production deploy in this phase.
- See `docs/releases/SPOT_V4_EVIDENCE_CONTROL_CENTER_V1.md`.

## 2026-09-30 — Evidence Control Center V1 / E2 Read-Only API

- Added `GET /api/v2/research/evidence` as a presentation-only API over `SPOT_V4_EVIDENCE_REGISTRY_V1`.
- Added server-side source fingerprint caching across every registered evidence producer; API responses remain `Cache-Control: no-store`.
- API returns producer-derived registry state without recalculating readiness or promotion semantics.
- Systemic failures return fail-closed HTTP 503 with decision authority NONE, automatic promotion false, market fetch false and trading mutation false.
- Added E2 API regression coverage. No UI, scheduler, Binance request, BS/READY/PAPER/Telegram/BE/LIVE mutation or production deploy in this phase.
- See `docs/releases/SPOT_V4_EVIDENCE_CONTROL_CENTER_V1.md`.

## 2026-09-30 — Evidence Control Center V1 / E1 Registry Contract

- Added read-only \`SPOT_V4_EVIDENCE_REGISTRY_V1\` server-side projection for active research/shadow evidence.
- Separates technical health, evidence maturity, and governance state; no universal sample threshold is introduced.
- Registered FAST admission quality, horizon-specific false-negative evidence, A2, A3.2, SGT3, R1, R2, R3, R4, R4.1 and R5 sources.
- Producer-reported cycle errors, authority violations, stale/missing sources fail visibly as evidence health problems; they never auto-promote.
- Runtime Web source was verified as the versioned \`presentation/current\` release consumed by the canonical systemd drop-in.
- No new scheduler, market fetch, BS/READY/PAPER/Telegram/BE/LIVE mutation.
- See \`docs/releases/SPOT_V4_EVIDENCE_CONTROL_CENTER_V1.md\`.

## 2026-09-30 — FAST WAIT_RETEST Requalification Priority V1

- Added one bounded priority slot for overdue current-strength `WAIT_RETEST` requalification; max Sonar capacity remains 6.
- Full-slot layout is now 2 pending-decision + 1 overdue WAIT_RETEST requalification + 2 hot + 1 fairness; unused reserved capacity returns to hot.
- Requalification becomes due after 120 seconds since the last Sonar qualification and only causes a fresh evaluation through unchanged 15m/5m/RS/flow/resistance gates.
- Runtime audit found MUBARAKUSDT active in WAIT_RETEST but not requalified for ~606–768 seconds; branch dry-run correctly selected it as `WAIT_RETEST_REQUALIFICATION_DUE`.
- Mature 6h false-negative evidence supports auditing timing: WAIT_RETEST n=53, +4% 24.53%, +6% 15.09%, +8% 9.43%, +10% 5.66%.
- Initial natural acceptance exposed a runner-only missing `_map` helper while persisting FAST episode context; primary PAPER remained successful with lifecycle_error_count=0 and runtime acceptance was not claimed. R1 adds the helper and passes py_compile, 82/82 targeted tests, and an isolated end-to-end runner execution at schema 1.5.0 with selected_count=6. Final natural R1 acceptance PASS at `e7707cbb0f0a889054542becc146a5fc12558487`: MUBARAKUSDT and ZROUSDT were requalified within the bounded six-symbol cycle; MUBARAK remained WAIT_RETEST because flow was still not confirmed despite 15m acceptance, 5m execution PASS and RS STRONG, proving scheduler timing improved without weakening the gate.
- No auto-entry, threshold, max-capacity, READY/PAPER/Telegram/MEDIUM/SWING/BE/LIVE change.
- See docs/releases/SPOT_V4_FAST_WAIT_RETEST_REQUALIFICATION_PRIORITY_V1.md.

## 2026-09-29 — FAST Market Mover False-Negative Audit R1

- Added horizon-specific 2h/6h/12h summaries using the stored boundary MFE/MAE snapshot, preventing later moves from retroactively inflating earlier hit rates.
- Current causal 2h cohort before deployment: 113 resolved registrations / 27 unique symbols; +4% 13.27%, +6% 8.85%, +8% 6.19%, +10% 1.77%.
- 2h WAIT_RETEST subset: n=28, +4% 17.86%, +6% 10.71%, +8% 7.14%, +10% 3.57%. DECISION_MISSING: n=61, +4% 13.11%.
- Latest active decision coverage separately reached 100% (3/3), so no Sonar-capacity or quality-policy change is made from the transitional false-negative cohort.
- R1 validation: py_compile PASS, 78/78 targeted direct tests PASS. Runtime closeout PASS at `23a7a2d5a00162a19177eb70372429436f883bed`: 116 resolved 2h / 28 unique symbols, +4% 13.79%, +6% 8.62%, +8% 6.03%, +10% 1.72%; WAIT_RETEST +4% 17.24%, DECISION_MISSING +4% 13.11%, lifecycle errors 0.
- Reporting-only; no admission/quality/capacity/READY/PAPER/Telegram/MEDIUM/SWING/BE/LIVE mutation.

## 2026-09-29 — FAST Market Mover False-Negative Audit V1

- Added a forward-only research observer for suppressed latest-generation FAST READY candidates that are current Top-20 1H/4H Market Movers.
- Freezes exact generation + FAST-strength episode identity, gate classification/reasons, mover ranks/returns, and causal anchor price at first registration.
- Tracks snapshot-based MFE/MAE and +4/+6/+8/+10% milestones through 2h/6h/12h, aligned with Lane Capture Objectives V2.
- Read-only VPS dry-run registered current NIGHTUSDT (WAIT_RETEST, 1H rank 4 / 4H rank 11) and AMPUSDT (WAIT_RECLAIM, 1H rank 8 / 4H rank 9).
- Predeploy validation: py_compile PASS, 76/76 targeted direct tests PASS.
- Runtime closeout PASS at `6e47c43392b21a3e7b849d6d9f2f0fc790d41580`: first natural cycle registered 10 forward-only false-negative candidates (6 DECISION_MISSING, 3 WAIT_RETEST, 1 WAIT_RECLAIM), lifecycle_error_count=0, historical backfill disabled, and no policy/capacity mutation.
- No admission/quality/Sonar-capacity/READY/PAPER/Telegram/MEDIUM/SWING/BE/LIVE mutation and no outcome feedback.
- See docs/releases/SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_AUDIT_V1.md.

## 2026-09-29 — FAST Strength Minute Refresh V1

- Fixed a verified cadence mismatch: FAST-strength ingress was refreshed by the 5-minute Unified BS timer while PAPER/decision freshness is 120 seconds and PAPER runs every minute.
- Runtime evidence: BIOUSDT was DIRECT_ENTRY + actionable + flow PASS + RS STRONG + exact episode identity; once its decision became FRESH/Micro-authorized, its only hard fail was stale FAST-strength (~150–210s > 120s).
- Canonical PAPER minute chain now refreshes the existing observational FAST-strength ingress after Micro Sonar and before Sonar Fast Qualification, for consumption on the next PAPER cycle.
- Freshness TTL remains 120s; Sonar capacity remains 6; no Strength-First predicate, RS/flow, anti-chase, resistance, Market Mover authority, MEDIUM/SWING, BE, or LIVE change.
- Predeploy VPS validation: py_compile PASS and 72/72 targeted direct tests PASS.
- Runtime closeout PASS at `aad7cb740402b0dc712de81996ad555fe1ea9df8`: next PAPER consumed ~52s-old FAST-strength, latest age was 35.39s, stale-strength rejections fell to 0 and lifecycle errors remained 0. With freshness fixed, active coverage was 2/11 (18.18%) with 9 pending decisions, identifying decision coverage as the next bottleneck.
- See docs/releases/SPOT_V4_FAST_STRENGTH_MINUTE_REFRESH_V1.md.

## 2026-09-29 — Lane Capture Objectives V2 Semantic Freeze

- Added the mandatory future-design Lane contract: FAST ~2–12h / +4–10%, MEDIUM ~1–2d / +20–40%, SWING <=~7d / +50–100%+.
- Added asymmetric BTC-regime semantics: FAST can operate on strong relative leaders across regimes; MEDIUM strongly prefers bullish BTC; normal SWING LONG requires bullish support and is default-disabled in bearish/risk-off conditions except confirmed reversal-transition candidates.
- Clarified that prior 1H/4H appreciation is neither automatic CHASE nor automatic entry; FAST must evaluate current location, causal remaining room, 1H setup, 15M structure, 5M execution, RS/flow and anti-chase evidence.
- Market Mover 1H/4H/24H remains non-authoritative today; future FAST work may explicitly promote it only as bounded candidate-priority/context through separate change control.
- Historical A1 research bands remain preserved for provenance and are not retroactively rewritten. V2 supersedes them only as the objective for new design/calibration work.
- Documentation-only: no Lane/Strategy/Profile/Entry/Target/Exit/READY/PAPER/BE/LIVE runtime mutation.
- See `docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`.

## 2026-09-29 — FAST Admission Forward Quality Audit V1

- Added research-only forward quality evidence for the corrected Phase-3 active denominator.
- Official FAST Strength-First outcome cohort starts at the PAPER Fill Boundary R1 natural acceptance cutoff `2026-09-29T04:18:48.129254Z`.
- Historical CRV/NMR pre-boundary records are excluded from official TP1/INVALID rates but remain preserved for forensic audit.
- Per-cycle evidence records active coverage, scheduler load, TP1/INVALID/PRE_TP1_FAILURE, MFE/MAE and decision-action mix with no outcome feedback to selection.
- Observer writes a full latest snapshot plus compact JSONL journal and is fail-open to the primary PAPER cycle.
- Current dry-run official forward cohort = 0 signals / 0 decisive outcomes; no evidence yet supports Sonar capacity increase or quality-threshold loosening.
- Final predeploy validation after two caught predeploy source-integration errors: py_compile PASS, 64/64 targeted direct tests PASS.
- Runtime closeout PASS: PR #489 merged/deployed as `1db27817f9ddb1b5425e87ebb2e52b769aec7766` with 2/2 runtime parity. First natural observer cycle returned PASS, lifecycle_error_count=0, selected_count=6, compact journal append PASS, and official causal forward cohort remained 0 signals / 0 decisive outcomes.
- R1 adds reporting-only sample sufficiency (`NO_FORWARD_SAMPLE`, `WAIT_DECISIVE_OUTCOMES`, `WAIT_SAMPLE`, `INITIAL_EVIDENCE`) with 10 decisive outcomes required for initial evidence, and labels prior-cycle qualification snapshots explicitly so pending selection is not misread as applying to the current queue. R1 validation: 68/68 PASS; missing/unknown qualification snapshots now fail closed for current-queue attribution. Runtime closeout PASS at `48b99d0173c5f748e837de13c8eead1372b40a5c`: observer schema 1.1.0 reported `NO_FORWARD_SAMPLE`, correctly labeled the embedded qualification as `PREVIOUS_QUALIFICATION_SNAPSHOT`, and kept selected_count at 6 with lifecycle_error_count=0.
- No admission/READY/quality/Sonar-capacity/MEDIUM/SWING/BE/LIVE change.
- See docs/releases/SPOT_V4_FAST_ADMISSION_FORWARD_QUALITY_AUDIT_V1.md.

## 2026-09-29 — FAST Admission Backlog Lifecycle V1

- Added observability-only FAST admission lifecycle states: `CURRENT_EVALUABLE`, `TEMPORARY_WAIT`, `EPISODE_SUPPRESSED`, `HISTORICAL_GENERATION_INACTIVE`, and `FAST_ADMISSION_EVALUATED`.
- Active decision coverage now uses only the latest FAST READY generation per symbol that actually reached the FAST gate and still has a fresh current FAST-strength episode.
- Older duplicate generations, no-current-strength backlog, stale strength snapshots, and pre-gate-invalid READY rows no longer inflate the active coverage denominator.
- Raw FAST gate reason codes, including `SONAR_DECISION_MISSING`, remain preserved for forensic audit.
- Canonical Signal Dev publishes `fast_admission_lifecycle.json` and nested `fast_strength_first.active_coverage` metrics; admission behavior is unchanged.
- Sonar capacity remains 6/cycle; no RS/flow/anti-chase/resistance, MEDIUM/SWING, BE, or LIVE-order change.
- Predeploy VPS validation: py_compile PASS and 58/58 targeted direct tests PASS.
- Initial runtime lifecycle classification PASS at merge `787dd1d913ee6454975353df8380bc5c905d6e2b`: 182 raw missing rows were separated from active coverage; the observed 270.6s-old FAST-strength snapshot correctly produced active denominator 0 and lifecycle_error_count 0.
- R1 fixes pending-queue freshness parity discovered by that cycle: stale FAST-strength snapshots can no longer create `FAST_READY_PENDING_DECISION` rows. R1 targeted validation: 59/59 PASS.
- Runtime closeout PASS: Phase 3 `787dd1d9...` deployed at 2/2 parity and R1 `9f637022...` at 1/1 parity. Natural R1 cycle had 187 raw missing rows but only 5 active-coverage rows (4 CURRENT_EVALUABLE + 1 TEMPORARY_WAIT), with 188 historical inactive and 5 episode-suppressed rows; lifecycle errors remained 0.
- See docs/releases/SPOT_V4_FAST_ADMISSION_BACKLOG_LIFECYCLE_V1.md.

## 2026-09-29 — FAST READY Pending Decision V1

- Added canonical `FAST_READY_PENDING_DECISION` queue for post-activation FAST candidates that have a current FAST-strength episode but no fresh exact Sonar decision.
- Queue is emitted by the PAPER owner, deduplicates multiple READY generations to the newest generation per symbol, and carries current FAST-strength episode identity.
- Sonar Fast now consumes the queue with bounded allocation: up to 2 pending + 3 hot + 1 fairness, with unused pending capacity returned to hot selection.
- Total Sonar Fast capacity remains 6 symbols/cycle.
- Old-episode pending rows are not given reserved priority.
- No RS/flow/anti-chase/resistance threshold change; no MEDIUM/SWING, BE, or LIVE-order change.
- Predeploy VPS validation: py_compile PASS and 51/51 targeted direct tests PASS.
- R1 fixes a post-deploy `NameError: HOT_SLOTS is not defined` in qualification snapshot telemetry; policy now reports 2 pending + 3 hot + 1 fairness directly. R1 validation: 52/52 targeted tests PASS.
- Runtime: PR #482 deployed as `1ef91c403b0a2b0b9e7435648a211a008109559a` at 3/3 parity; R1 PR #483 deployed as `77c743727d83bc647c5f38254cdd849f79c92385` at 1/1 parity. Manual production-runner validation selected exactly 6 symbols with 2 pending (`PHAUSDT`, `CELOUSDT`) from a 108-symbol pool. Natural end-to-end scheduler validation PASS: WUSDT rotated from pending queue into exact decision `SD-292498108efcb8a0e360` (`WAIT_RECLAIM`) and left `SONAR_DECISION_MISSING`; a second natural rotation selected 2ZUSDT + STGUSDT and the next PAPER cycle consumed exact `WAIT_RETEST` decisions for both with zero missing-decision rows. Remaining 184 missing rows are dominated by backlog: 178 have no current FAST-strength episode and 51 symbols carry duplicate generations. Phase 3 backlog/suppression lifecycle remains pending.
- See docs/releases/SPOT_V4_FAST_READY_PENDING_DECISION_V1.md.

## 2026-09-29 — FAST Decision Fresh Registry V1

- Added a per-symbol Sonar decision registry that carries decisions across bounded cycles only while each row's own evaluated_at remains within the existing 120-second freshness limit.
- Registry refresh does not refresh retained row age; stale decisions still fail closed.
- FAST-strength ingress episode identity now propagates through Sonar Qualification into Entry Decision; a changed FAST episode rolls decision identity.
- FAST Strength-First PAPER admission now binds READY generation + current FAST-strength episode + fresh Sonar decision and suppresses episode mismatch or missing identity.
- Canonical Signal Dev PAPER consumes fresh_registry.json first with latest.json as transitional empty-registry fallback.
- Sonar capacity remains 6 symbols/cycle (4 hot + 2 fairness); no RS/flow/anti-chase/resistance threshold, MEDIUM/SWING, BE, or LIVE-order change.
- Phase 2 FAST_READY_PENDING_DECISION queue is intentionally not part of this change.
- Runtime closeout PASS: PR #480 merged as `6152fad9289b12e0e2c90c39227dc49d9e99acb8`, 48/48 targeted executable tests PASS, 6/6 runtime blob parity PASS, and three natural PAPER cycles completed with `decision_source=FRESH_REGISTRY` and `lifecycle_error_count=0`.
- Final coverage objective remains pending Phase 2: current read-only join found 7 active FAST-strength post-activation candidates without a fresh exact decision (`ALICE`, `AUDIO`, `NIGHT`, `ONE`, `RUNE`, `W`, `ZEC`); current `SONAR_DECISION_MISSING` remains dominated by scheduling coverage, not registry aging.
- See docs/releases/SPOT_V4_FAST_DECISION_FRESH_REGISTRY_V1.md.

## 2026-09-29 — PAPER Admission Fill Boundary V1

- Fixed a forward-causality defect where a delayed FAST Strength-First PAPER admission could backfill its 1m fill/lifecycle from the older Canonical READY timestamp.
- CRVUSDT forensic fixture: Telegram admission at 2026-09-29T03:21:49Z, but old lifecycle filled at 2026-09-28T22:36:00Z and credited TP1 at 2026-09-28T23:19:00Z before the signal was sent.
- Read-only audit: 549 Signal Dev records; 209 fills were earlier than admission at sub-minute bar granularity, but only CRVUSDT (~285.82m) and NMRUSDT (~57.80m) exceeded five minutes.
- New Signal Dev PAPER records use admission time as execution eligibility; bars before admission cannot fill or advance lifecycle.
- FAST Strength-First now fails closed when the current causal decision price is already at/above the immutable TP1 or at/below structural invalidation.
- Existing historical CRV/NMR records are not rewritten; repair is forward-only.
- Canonical BS plan, Sonar bounded capacity, Web presentation semantics, MEDIUM/SWING, BE, and LIVE orders are unchanged.
- See docs/releases/SPOT_V4_PAPER_ADMISSION_FILL_BOUNDARY_V1.md.
- R1 natural-cycle correction preserves incremental observed_at settlement for already-filled historical records; admission boundary applies only before first fill.
- Runtime closeout: PR #477 merge 1d5b2077... deployed at 3/3 blob parity; R1 PR #478 merge 8fe7bec4... deployed at 1/1 parity; next natural cycle returned lifecycle_error_count=0.

## 2026-09-28 — Sonar Forward Repair R1–R6 Runtime Closeout

- PR #473 merged and exact SHA `76e3a18cee697d8a8a5762a55dcd175d1cbf3692` was deployed to the active Spot V4 core and canonical presentation release.
- R1 causal Forward Tracker V2 is active with `historical_backfill=false`, timestamp-valid post-pulse anchoring, no new Binance request, and no outcome-to-selection feedback.
- R2 Sonar UI semantics are live: Pulse Registrations, Unique Opportunities, Decision Samples, Resolved 180m, and Current Calibration all passed HTTP/UI acceptance.
- R3 lane-aware INVALID repair is active; REACCEL/SECOND_LEG deep pullback is no longer terminal by old-high drawdown alone, while FRESH, anti-chase, mature resistance and structural invalidation protections remain.
- R4 fixed Major-Mover derivative-context consumption without making missing optional context blocking.
- R5 outcome-blind replay + negative controls passed; 41 positive-fixture recovery episodes were proven non-terminal from frozen decision evidence, while negative-control reclassification remained 0. Outcome inspection after classification found 21 later +5% and 11 later +10%.
- R6 clean forward detector/decision cohort is active with `historical_backfill=false`, `outcome_feedback_to_selection=false`, separate detector/decision quality, and no automatic promotion.
- Core runtime exact-blob parity: **10/10 PASS**. Presentation immutable release parity: **15/15 PASS**.
- Natural Unified BS and Canonical Signal Dev PAPER cycles completed with exit 0 after cutover.
- Canonical presentation now points to `presentation/releases/76e3a18cee697d8a8a5762a55dcd175d1cbf3692`; `/health`, `/api/latest`, `/sonar`, and `/` all returned HTTP 200.
- Existing FAST_STRENGTH production-PAPER path remains the sole PAPER path; old duplicate-paper R7 is superseded and was not implemented.
- Unified BS and Signal Dev were not restarted for presentation cutover; only `fresh-rotation-web.service` was restarted as required by the canonical presentation deployment contract.
- BE enabled timers remain 0; no MEDIUM/SWING, BE, READY-owner or live-order authority change.
- Deployment receipts/rollback and full closeout: `docs/releases/SPOT_V4_SONAR_FORWARD_REPAIR_R1_R6_RUNTIME_CLOSEOUT_20260928.md`.

## 2026-09-28 — FAST Strength Bounded Ingress Hardening V1

- Production-PAPER natural cycles exposed over-broad FAST ingress: a single Sonar BUILDING/current-strength flag or a single Micro EARLY_ARMED flag could mint canonical opportunity episodes.
- The first two natural cycles expanded FAST-strength activity from 30 to 65 rows; the second cycle opened 52 and closed 17 strength episodes and pushed Unified Opportunity union to 121.
- Ingress is now bounded to three explicit confirmation paths: MAJOR_MOVER_PRECURSOR, MARKET_MOVER_CONFIRMED, or MICRO_SONAR_CONFIRMED.
- Plain Sonar-only, plain Micro-only, and plain Top-Gainer-only observations remain observable but no longer create/rearm canonical opportunities.
- Current live temp-state smoke after hardening: 11 active ingress rows (9 MARKET_MOVER_CONFIRMED + 2 MICRO_SONAR_CONFIRMED), down from the over-broad 65-row natural snapshot without imposing a hard quota.
- Sonar Fast remains bounded at 6 symbols with 4 hot + 2 fairness slots; no READY bypass, MEDIUM/SWING, BE, or LIVE-order change.
- Targeted FAST/Sonar tests now 47/47 PASS.
- This hardening is evidence-family confirmation, not a symbol-specific or fixed-count filter.

## 2026-09-28 — FAST Strength Ingress + Resistance Authority V1

- Added `SPOT_V4_FAST_STRENGTH_INGRESS_V1` so current leaders from Market Movers/Micro Sonar/Unified Attention/Major-Mover can open or rearm a FAST opportunity episode before canonical planning.
- Unified Opportunity schema advances to 1.4.0 and persists FAST-strength episode provenance; a changed FAST-strength episode can create a fresh opportunity identity instead of reusing a stale multi-day READY generation.
- Original evidence freshness is enforced: Sonar 10m, Micro 3m, Fresh Rotation 30m; stale evidence cannot be minted as a fresh episode.
- FAST-strength provenance is lane-isolated during final qualification and cannot promote MEDIUM/SWING.
- Sonar Fast Qualification remains bounded at 6 symbols (4 hot + 2 fairness) but now prioritizes active FAST-strength episodes, closing the Sonar/READY population starvation gap.
- Added FAST-local resistance authority: fresh zero-touch breakout zones can become BREAKOUT_ACCEPTED only with accepted structure, 5M execution, RS STRONG, immediate-flow PASS and non-chase state; mature resistance remains WAIT_RECLAIM.
- MARS false-negative and JST stale-generation/false-positive episodes are retained as forensic fixtures, not hard-coded symbol rules.
- Pre-cutover validation: 104/104 affected pytest PASS; Phase9C consumer 4/4 PASS; Phase9C discovery 6/6 PASS; Canonical Signal Dev 18/18 PASS.
- Live temp-state smoke: 23 FAST-strength episodes; MARS becomes FAST_STRENGTH_ONLY Unified Opportunity and is selected #1 in patched Sonar Fast hot slots; current MARS remains WAIT_RECLAIM on mature resistance + neutral RS.
- MEDIUM/SWING, BE and LIVE-order behavior remain unchanged.
- See `docs/releases/SPOT_V4_FAST_STRENGTH_INGRESS_RESISTANCE_AUTHORITY_V1.md`.

## 2026-09-28 — Web UI Health Semantics V1

- Fixed Live Monitor falsely showing `DEGRADED` merely because Signal Dev/Paper had expected admission-gate rejected rows.
- UI health now degrades only when `lifecycle_error_count > 0`.
- `PASS_WITH_BLOCKED_ROWS` + zero lifecycle errors remains `FRESH`; rejected rows are reported separately as `blocked_signal_count`.
- Current runtime proof: 21 blocked FAST Strength-First rows, 0 lifecycle errors -> projected UI `FRESH`.
- Presentation-only; no admission/READY/Paper/Telegram/BE/live-order behavior changed.
- See `docs/releases/SPOT_V4_WEB_UI_HEALTH_SEMANTICS_V1.md`.

## 2026-09-28 — Full Pair Copy + RLUSD Stablecoin Exclusion V1

- Top Gainers copy-all and per-row copy now preserve the full pair symbol, including the trailing `USDT` quote (for example `UUSDT` remains `UUSDT`).
- This supersedes the earlier copy behavior that removed `USDT`.
- Added `RLUSD` to canonical `STABLECOINS`; therefore `RLUSDUSDT` is blocked by the shared `is_excluded_spot_symbol` gate.
- Existing Phase-B historical stable/fiat exclusion already contained `RLUSD`; runtime canonical eligibility is now aligned with that classification.
- Exclusion uses exact base membership only; unrelated symbols such as `RLUSDXUSDT` remain eligible.
- JS cache version advances from `10a20` to `10a21`.
- No strategy score, READY rule, Paper, Telegram semantics for eligible crypto assets, BE, or live-order authority change.
- See `docs/releases/SPOT_V4_FULL_PAIR_COPY_RLUSD_STABLECOIN_EXCLUSION_V1.md`.

## 2026-09-28 — Top Gainers Copy Controls V1

- Added an icon-only header control to copy all visible Top Gainers coin names for the selected Market Mover window (up to 10).
- Added an icon-only per-row control to copy one Top Gainer coin name.
- Copy output uses base coin names with trailing `USDT` removed and newline-separated output for copy-all.
- Top Losers is unchanged.
- Web cache version advances to `10a20`.
- Presentation-only; no trading-authority behavior changed.
- See `docs/releases/SPOT_V4_TOP_GAINERS_COPY_CONTROLS_V1.md`.

## 2026-09-28 — Market Mover Resilience Coverage Fallback V1

- Fixed missing BTC-resilience badges for Market Movers that are not currently inside Unified Opportunity.
- Root cause was coverage, not classifier logic: Web UI previously indexed resilience only from Unified Market Context.
- Added research-only `SPOT_V4_MARKET_MOVER_RESILIENCE_CONTEXT_V1` for missing Market Mover symbols.
- Fallback reuses existing BTC/USDT.D context and Market Mover 1H return; it makes zero extra Binance/network requests.
- Market Mover snapshots older than 15 minutes are rejected; fallback is fail-open.
- Primary Unified Market Context remains preferred whenever the symbol exists there.
- Controlled runtime proof: MARSCOINUSDT and 牛来USDT classify as `COUNTER_MARKET_LEADER` score 100; AUDIOUSDT remains primary-owned.
- No Canonical READY, Paper, Telegram, BE or live-order change.
- Targeted validation: 23/23 PASS.
- See `docs/releases/SPOT_V4_MARKET_MOVER_RESILIENCE_COVERAGE_FALLBACK_V1.md`.

## 2026-09-28 — Rotation Candidates PRE-SIGNAL Scope + Badge Fit V1

- Live Monitor now states explicitly that Rotation Candidates shows PRE-SIGNAL opportunities only.
- Opportunities already PROMOTED / CANONICAL READY or already emitted as SIGNAL DEV are not shown in Rotation Candidates.
- The note explains why RC count can be lower than Top Rotation.
- Rotation Candidates BTC-resilience badge font is reduced to 6.75px, matching Top Gainers / Market Movers.
- CSS cache version advances from 10a18 to 10a19.
- Presentation-only; no candidate filtering or trading-authority behavior changed.

## 2026-09-28 — FAST Strength-First Production-PAPER Admission V1

- FAST Signal Dev admission now requires fresh Sonar entry authority plus current strength-discovery evidence; structure-only FAST READY rows no longer automatically create PAPER signals.
- Normal FAST authority requires FRESH + MICRO EARLY_ARMED, immediate-flow PASS and RS STRONG; eligible Major-Mover provenance is an alternate strength path.
- WAIT_RETEST, WAIT_PULLBACK, WAIT_RECLAIM, CHASE, INVALID, missing and stale Sonar decisions remain observable but cannot create a new FAST PAPER signal under PAPER_ENFORCE.
- Stable Sonar episode ids may persist while the decision snapshot is freshly revalidated; generation + episode binding is persisted for forensic provenance.
- Major-Mover FAST signals carry a presentation-only ⚡ MAJOR MOVER FAST subtype badge; the badge cannot override chase/failed-reclaim guards.
- MEDIUM/SWING, BE and LIVE-order behavior are unchanged.
- Current-calibration resolved forward replay: raw actionable 45 / +4 proxy 2; Strength-First 6 / +4 proxy 2; suppressed +4 winners 0; +4 winner recall 100%; median 180m MFE 0.6116% -> 2.3449%.
- Replay is Sonar-episode evidence, not a one-to-one reconstruction of historical paper admissions; this limitation is retained explicitly.
- Targeted validation: FAST/Sonar 28/28 PASS; Canonical Signal Dev harness 18/18 PASS; Phase9C consumer harness 4/4 PASS.

## 2026-09-28 — Market Mover Resilience Badge Fit Cutover Helper V1

- Updated the root presentation cutover helper to accept CSS cache `10a18` for the Market Mover badge-fit release.
- Added explicit `MOVER_BADGE_VISIBLE=PASS` receipt marker.
- Presentation deployment helper only; no trading behavior change.

## 2026-09-28 — Market Mover BTC Resilience Badge Fit V1\n\n- Fixed BTC-resilience badges in Top Gainers / Market Movers being present for hover but visually clipped in the Coin column.\n- Market Mover Coin width 22% -> 30%; State width 28% -> 20%.\n- Market Mover badge font reduced from 9px to 6.75px and Coin-cell clipping removed.\n- CSS cache version bumped from 10a17 to 10a18.\n- Presentation-only; no trading authority changes.\n- See `docs/releases/SPOT_V4_MARKET_MOVER_RESILIENCE_BADGE_FIT_V1.md`.\n\n## 2026-09-28 — BTC Resilience Persistence / Hysteresis V1

- Fixed Live Monitor resilience badges disappearing immediately when a short BTC risk-off pulse cleared on the next market-context refresh.
- Unified Market Context schema bumped from 1.3.0 to 1.4.0 with research-only `SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1`.
- Qualifying resilience is retained as `RECENT_PROVEN` with confirmation-aware TTL: 20m for 5M-only, 45m for 5M+15M, 30m partial, 120m confirmed 1H.
- A fresh risk-off test that no longer qualifies invalidates previous positive memory immediately.
- Memory follows symbol across opportunity/source refreshes; it does not mutate candidate identity or canonical state.
- Web badges add a `RECENT` suffix and dashed styling for retained evidence.
- Arti Istilah now documents BTC↓ LEADER, BTC↓ STRONG, BTC↓ RS+, ACTIVE and RECENT.
- No Canonical READY, Paper, Telegram, BE or live-order authority change.
- See `docs/releases/SPOT_V4_BTC_RESILIENCE_PERSISTENCE_V1.md`.

## 2026-09-28 — BTC Downside Resilience UI + Major-Mover Context V1

- Live Monitor now exposes existing Market Pressure Resilience as non-blocking `BTC↓ LEADER`, `BTC↓ STRONG`, and `BTC↓ RS+` badges on Rotation Candidates and Market Movers.
- Badges require actual BTC/USDT.D risk-off frames; no badge is fabricated from static 24H return alone.
- Captured date/time is split into two lines, summary cards are compacted, and a BTC/USDT + USDT.D reference strip is added below the eight cards.
- Added cached `SPOT_V4_MAJOR_MOVER_CONTEXT_V1` for bounded OI/funding/positioning/taker enrichment on at most six Sonar/Micro candidates per refresh.
- OI/funding/positioning now feed Major-Mover Precursor before classification while remaining research-only and fail-open.
- Catalyst remains verified-external-only; unavailable catalyst does not reject or downgrade normal candidates.
- Normal +10/+20/+30% path, Canonical READY, Paper, Telegram, BE and live orders are unchanged.
- Targeted regression 38/38 PASS; Python compile and JavaScript syntax checks PASS.
- See `docs/releases/SPOT_V4_BTC_RESILIENCE_UI_MAJOR_MOVER_CONTEXT_V1.md`.

## 2026-09-28 — Major-Mover Early Detector V1

- Added research-only SPOT_V4_MAJOR_MOVER_PRECURSOR_V1 between Micro Sonar and bounded Fast Qualification.
- New states: PRE_HYPER_WATCH, HYPER_ARMED, IGNITION_READY, IGNITION_ACTIVE.
- Added LSK/ONE/QNT-style evidence families: structure, velocity, RS, reservoir flow, positioning asymmetry, immediate flow, trigger proximity, catalyst and supply room.
- Optional futures/OI/funding/catalyst inputs fail open when unavailable; no data is synthesized.
- Major-Mover can boost candidate priority but cannot reject, downgrade or replace the normal Spot path.
- Explicit invariant: +10/+20/+30% candidates remain eligible when Major-Mover state is NONE.
- Major-Mover sidecar failure does not block Fast Qualification.
- No Canonical READY, Paper, Telegram, BE or live-order authority change.
- No new global Binance scan; precursor consumes existing local Sonar/Micro artifacts and optional local context.
- Added regression coverage for non-blocking behavior and ONE/QNT-style fixture states.
- See docs/releases/SPOT_V4_MAJOR_MOVER_EARLY_DETECTOR_V1.md.

## 2026-09-26 — Active Strategy workflow changed to Historical -> Short Shadow -> Production-Paper

- Added canonical handoff: `docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md`.
- Historical causal replay is now the primary design/threshold/no-lookahead screening layer.
- Shadow is now a short implementation/runtime verification stage, normally 2-5 natural cycles, not the long-term edge laboratory.
- Production-paper becomes the primary forward experimentation laboratory after historical and short-shadow gates pass.
- Promotion states are explicit: RESEARCH_DESIGN -> HISTORICAL_VALIDATED -> SHADOW_VERIFIED -> PAPER_PROMOTED -> LIVE_PROMOTED.
- Origin Strategy must remain separate from later entry-state Strategy.
- RS-vs-BTC remains a selection overlay; it must not be deleted or conflated with semantic Strategy identity.
- Momentum remains under-specified after the RS split; Reversal remains deferred.
- Phase-B Total-40 is now UNBLOCKED_NOT_STARTED because Phase-A Strategy diagnosis is complete enough to proceed.
- Phase-B must freeze its cohort before download/replay and must never use a current pair list as historical membership.
- Next priorities: Phase-B 40 data foundation -> Strategy replay -> finalize Strategy definitions -> no-lookahead/temporal gate -> 2-5 cycle shadow -> PAPER promotion -> production-paper evidence loop.
- SGT-3 may continue accumulating while Phase-B is built, but must be retired after a clean paper cutover; shadow is not the permanent evidence plane.

## 2026-09-26 — SGT-3 Forward Origin Strategy Shadow ACTIVE

- Added stateful forward Origin Strategy shadow over Fresh Rotation flow-admitted, flow-rejected and Early Spot Expansion sources.
- Causal market facts use only closed candles bounded by Fresh Rotation captured_at_utc.
- First cycle: 55 symbols, 0 feature errors, 50 current full Matrix matches and 50 new origin events.
- BBUSDT and FLOWUSDT were FLOW_REJECTED while already carrying expansion-family Strategy matches.
- All three Early Spot Expansion candidates (ALICE, IMX, T) carried expansion-family origins.
- Exact causal READY lineage is persisted separately from later entry-state Strategy.
- Runtime script deployed from exact Git SHA 0f30887a100e0ea94d3a1150441df6a0250005f2 with hash parity PASS.
- Research-only sentinelx cron runs every 5 minutes under flock; stale sources over 20 minutes fail safe.
- No Strategy/Profile/READY/PAPER/Telegram/BE/live-order mutation and no production service restart.
- Natural cron second cycle PASS: Fresh Rotation 08:18:34Z was consumed at 08:20:02Z with 0 feature errors, 7 new origin events and no process overlap.
- BBUSDT and FLOWUSDT remained expansion-origin matches while FLOW_REJECTED on the natural cycle.
- SGT-3 status is ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS.
- Next: Phase-B 40 historical Strategy replay while SGT-3 continues accumulating forward evidence.

## 2026-09-26 — SGT-2 origin Strategy lineage diagnostic

- Split current Strategy Matrix rules into technical pattern versus RS-vs-BTC selection overlay without inventing new thresholds.
- RS-vs-BTC materially improves precision and remains a selection filter; it is no longer treated as intrinsic semantic Strategy identity in the research decomposition.
- Benchmark-neutral Momentum remains explicitly under-specified after the RS split.
- BTC can now serve as a technical Breakout/Trend positive control; 2024 SWING_BREAKOUT and SWING_TREND_FOLLOWING technical patterns show ~60-62% +4% lane-horizon MFE.
- Preserved causal origin Strategy lineage through each origin cell's lane horizon.
- 153/301 H6 Pullback anchors (50.83%) have a valid pre-entry Breakout/Momentum/Trend origin.
- PEPE 2024-04-19 re-confirmed: H6 FAST_PULLBACK entry state retains Medium/Swing Breakout/Momentum/Trend origins.
- Next action: SGT-3 forward Origin Strategy Shadow on current broad pre-admission discovery inputs; Phase-B 40 historical replay follows after forward validation.
- No production/READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — SGT-1 historical Strategy ground-truth diagnostic

- Added pre-admission multi-label Strategy Matrix replay for Phase-A altcoins across 2024-2026.
- Current Matrix is confirmed altcoin-relative-to-BTC: all 11 reviewable cells require positive RS versus BTC, so BTC cannot be an unmodified positive control.
- 18,090 pre-admission MATCH_START events were observed versus 323 H6 post-admission frozen anchors.
- H6 collapsed to 301 Pullback / 21 Breakout / 1 Momentum / 0 Trend while pre-admission Medium/Swing Breakout, Momentum and Trend cells show substantial lane-horizon MFE potential.
- Historical-discovery loss is material in the H3 replay: about 69-79% of successful +4% Medium/Swing expansion events begin before H3 Fresh Rotation eligibility.
- Concrete PEPE 2024-04-19 lineage case confirms early Swing Breakout/Momentum/Trend -> FLOW_REJECT -> later FAST_PULLBACK frozen H6 identity.
- Root diagnostic: origin Strategy is classified too late after Phase-5 entryability and is conflated with entry/retest state.
- Next action: SGT-2 origin-Strategy lineage and benchmark-neutral pattern layer.
- No production/READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — Final Production Review COMPLETE / zero new promotion

- Final status: PASS_FINAL_PRODUCTION_REVIEW_ZERO_PROMOTION.
- Lane remains CANONICAL_ACTIVE.
- Strategy/Profile remains research-only; preregistered exact-plan gate is not met.
- Expected Move remains PRECALIBRATION: 0 ready case contracts, 1 below-edge cell, 1 provisional low-N cell, 4 insufficient cells.
- Magnitude remains research-only.
- Canonical target baseline remains default lane ladder with TP1 >= max(4%, 2R).
- Canonical exit remains FULL_TP1_V1.
- Production change required = false; no deploy/restart.
- No READY/PAPER/Telegram/BE/live-order mutation.
- Next action is evidence accumulation against frozen promotion gates.
## 2026-09-26 — A4 Strategy/Profile Integration COMPLETE (research)

- Added immutable research overlay over the frozen canonical READY feed.
- Frozen READY snapshot: 401 signals; A4 overlay: 401 unique rows.
- Canonical plan/entry/invalidation/targets/exit parity audit: 0 failures.
- Exact usable strategy/profile research annotations: 247.
- Fail-closed annotations: 154 = 126 IGNORED_UNVERIFIED + 28 older READY plans
  whose canonical lane remains null/unpromoted.
- A4 never substitutes research lane for a missing canonical lane.
- A3.2 integration: 183 distribution-only below-edge overlays, 14 provisional
  low-N overlays, 48 precalibration integration overlays, 2 forward-only/no
  historical-cell overlays.
- Frozen F2 overlap: 153/153 exact plan_hash parity.
- Target distribution annotations are emitted only for STRONG/MODERATE A3.2
  support; canonical target values remain unchanged.
- Canonical FULL_TP1_V1 exit remains unchanged; no runner/target/exit promotion.
- Expected Move runtime remains PRECALIBRATION.
- Final Production Review gate is READY_WITH_ZERO_AUTO_PROMOTION.
- No READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — A3.2 Support-Aware Expected Move Calibration COMPLETE (research)

- Added development-only Expected Move fitting using H7 temporal splits.
- Frozen lane endpoints: FAST=6h, MEDIUM=48h, SWING=7d.
- Validation, holdout, OOS and Forward evidence are evaluation-only and never used to fit P50/P75/P90.
- Six historical cells evaluated: 1 STRONG, 1 MODERATE, 4 INSUFFICIENT.
- FAST/PULLBACK/PULLBACK_EXPANSION is FORWARD_MONITORED_STRONG as a distribution, but development 6h MFE P50=2.15% and P75=3.34%; +4% is above P75, so no calibrated tradable case contract is promoted.
- MEDIUM/PULLBACK/PULLBACK_EXPANSION is HOLDOUT_VALIDATED_PROVISIONAL with research cases 4.85% / 9.77% / 21.68%, but remains low-N and unpromoted.
- Four cells remain PRECALIBRATION_INSUFFICIENT_SUPPORT.
- Exact Forward strategy/profile monitoring recovered by immutable signal/opportunity/generation/plan identity against canonical READY research annotations: 243/243 matched, 0 missing, 0 invalid; annotation used_for_decision=false and evidence_as_of <= ready_at.
- No calibrated case contract is currently eligible for runtime promotion.
- Existing Expected Move runtime remains PRECALIBRATION.
- A4 research integration is READY_WITH_FALLBACKS; A4 was not started.
- No READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — H7 Temporal Validation Phase-A COMPLETE

- Added deterministic non-random temporal partitions:
  2024 development, 2025 validation, Jan-Jun 2026 holdout, Jul-2026 through
  pre-Forward-A2 recent OOS.
- All 323 H6 historical rows are assigned exactly once.
- Duplicate exact generations = 0; historical/Forward decision overlap = 0;
  horizon leakage violations = 0; maturity-rule violations = 0.
- Added horizon-specific purge: a label is usable only when mature-complete and
  its horizon end remains inside the temporal split.
- Threshold validation uses only split-purged 7d mature-complete labels.
- Frozen exact current Forward A2 snapshot: 243 rows, SHA256
  `0df92f9825a6391a256f108848c2620523fe61cb6498af3552f7c276c2a9cde3`.
- Temporal cell support is uneven: 3 MULTI_SPLIT, 2 LIMITED, 1
  DEVELOPMENT_ONLY. A3.2 must not force standalone calibration on unsupported
  cells.
- H7 status = PASS_H7_TEMPORAL_VALIDATION.
- Expected Move remains PRECALIBRATION.
- A3.2 gate = READY_WITH_SUPPORT_AWARE_CELL_POLICY; calibration was not started.
- No READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — H6 Historical A2 Phase-A COMPLETE

- Implemented Historical A2 over all 323 immutable H4 causal anchors.
- Reuses current A2 Forward `compute_outcome_row()` semantics for MFE/MAE,
  close return, nine horizons, maturity/coverage and +4%..+500% time-to-hit.
- Historical source is H2.3 normalized local Binance Spot 1m data.
- Every read is bounded to the first full minute after the anchor through at
  most anchor+7d.
- Accepted run: 323 source anchors -> 323 rows; 323 unique exact generations;
  0 duplicates; 0 fetch errors; 0 pre-anchor rows; 0 requested-end violations;
  0 row-hash failures.
- 1h through 72h: 323/323 mature-complete.
- 5d and 7d: 321 mature-complete + 2 partial; no incomplete horizon is
  fabricated as complete.
- First implementation attempt correctly failed because a refactor append was
  outside the anchor loop (323 reads -> 1 row). The failed artifact was
  rejected, code fixed, and cardinality-loop regression coverage added.
- Dataset SHA256:
  `50109a22ba6b6783707f340650870a83c6ca6313c5c5144b88006dab796527b3`.
- Dataset file SHA256:
  `8b22e9362681c1f7268b9e956ddc83f567c98b246ebd9b80824e4a43c1e2c09d`.
- No READY/PAPER/Telegram/BE/live-order mutation and no H4 feedback.
- H7 Temporal Validation is READY_TO_START but was not started in this session.

## 2026-09-26 — H5 Lookahead Audit Phase-A COMPLETE

- Implemented physical-vs-logical historical lookahead audit.
- Each audited timestamp starts from the same pre-t causal checkpoint.
- Physical branch uses separately materialized 5m/15m Parquet data with no
  candle later than t.
- Seven audits PASS across all six lane-strategy-profile combinations observed
  in the 323 H4 Phase-A anchors and across 2024, 2025 and 2026.
- Decision mismatches = 0, anchor mismatches = 0, stage mismatches = 0,
  physical future-row violations = 0.
- Static causal guard found six H4 market reads and all six require explicit
  as_of boundaries.
- Scope is stratified contract parity, not exhaustive 323-anchor physical
  re-materialization.
- H5 status = LOOKAHEAD_PASS_PHASE_A.
- H6 Historical A2 is now READY_TO_START but was not started in this session.
- No READY/PAPER/Telegram/BE/live-order mutation.

## 2026-09-26 — H4 Full Phase-A Historical Causal Replay COMPLETE

- Completed 2026 Q1, Q2 and Q3-partial through 2026-09-24 from the frozen
  2025Q4 checkpoint.
- Merged the complete 11-shard Phase-A chain covering 2024-01-01 through
  2026-09-24.
- Full result: 23,952 source snapshots, 19,621 processed snapshots, 63,430
  decision rows and 323 unique HISTORICAL_CAUSAL_ANCHOR rows.
- H3 source snapshot parity = PASS.
- Exact duplicate decisions = 0; future-cutoff violations = 0.
- Independent audit: all 323 anchor hashes valid; forbidden outcome-key hits = 0.
- Current pairlist, future-source and outcome-source usage remain false.
- Full anchors SHA256:
  `24f213c5d7d13bea98abe714fd25753ae7e371602734c122a58740c9659bbb44`.
- Full decision-ledger SHA256:
  `79ab9c6c1ccf146a5c2c4a102091c8edd8df2cabefc82a98c81e0dba9fd742bc`.
- Final VPS state clean: no H4 replay process and no replay lock.
- H4 is closed. H5 Lookahead Audit is now READY_TO_START; H6 remains blocked
  until H5 passes.

## 2026-09-26 — H4 Phase-A 2025 quarterly replay COMPLETE

- Continued directly from the frozen 2024Q4 checkpoint; no lifecycle reset.
- Replayed 2025 as four sequential checkpoint-continuous quarterly shards.
- Deterministic merged result: 8,760 source snapshots, 7,760 processed
  snapshots, 25,314 decision rows and 157 unique HISTORICAL_CAUSAL_ANCHOR rows.
- Exact duplicate decision rows = 0 and future-cutoff violations = 0.
- Current pairlist, future source and outcome source usage all remain false.
- Merged anchor SHA256:
  `16d7b3cd80ad6eba517e48949f85729fb1bbff47d9151d0f1b680e6c5c0631c9`.
- Merged decision-ledger SHA256:
  `e13d8fc9fa59c7e3b4adb028fb317124da7f62037fe4fd62b9a6de48c9c77c39`.
- Final VPS state clean: no H4 replay process and no replay lock.
- Remaining H4 Phase-A period: 2026-01-01 through 2026-09-24.
- H5 remains blocked.

## 2026-09-26 — H4 Phase-A 2024 quarterly replay COMPLETE

- Replayed 2024 as four sequential checkpoint-continuous quarterly shards.
- Deterministic merged result: 8,784 source snapshots, 5,939 processed
  snapshots, 17,259 decision rows and 100 unique HISTORICAL_CAUSAL_ANCHOR rows.
- Exact duplicate decision rows = 0 and future-cutoff violations = 0.
- Current pairlist, future source and outcome source usage all remain false.
- Merged anchor SHA256:
  `0d243379c5fb75f9e1bd0b24c8d4a62e85691df0794728796514128d378b548a`.
- Merged decision-ledger SHA256:
  `9eb1c9f6960a6dcb6ffb5c9d872fc3e40c93c276307c1c11a4fe5866c4a0eaf4`.
- Final VPS state clean: no H4 replay process and no replay lock.
- H4 remains incomplete until 2025 and 2026-01-01..2026-09-24 complete;
  H5 remains blocked.

## 2026-09-26 — H4 sharded replay hardening

- Replaced advisory replay lock with atomic exclusive-create lock.
- Added checkpoint continuity across historical replay shards.
- Added deterministic shard merger and causal merge guards.
- Adjacent two-day checkpoint/merge smoke PASS: 48 source snapshots, 18
  decision rows, zero exact duplicate decisions, zero future-cutoff violations.
- Full 2024 shard remained CPU-active beyond the session boundary and was
  terminated intentionally; no 2024 manifest/checkpoint was accepted.
- Final process state clean: H4_PROCESS_RUNNING=NO.
- H4 remains pending; H5 remains blocked.

## 2026-09-26 — H4 Historical Causal Replay V1 pilot

- Added H4 Phase-A historical causal replay adapter using current Unified BS
  Phase 1-6 research modules over H2.3 local candles.
- 24h and 7d pilots PASS with zero future-cutoff violations.
- 7d replay preserved exact decision-ledger parity after inactive-snapshot
  optimization.
- Full Phase-A run is not closed: connector timeout produced two duplicate
  processes; both were terminated and no full manifest was accepted.
- H4 remains research-only, not deployed, with no READY/PAPER/Telegram/BE/live
  mutation. H5 remains blocked until H4 full sharded replay completes.

## 2026-09-26 — H3 Historical Universe Reconstruction Phase A

- Added `SPOT_V4_H3_HISTORICAL_UNIVERSE_V1`.
- Reconstructed 23,952 closed-1H historical timestamps for the frozen 10-symbol
  Phase-A cohort: 239,520 rows across 2024-01-01 through 2026-09-24.
- Added causal 1H/4H/24H returns, quote volume/rVol, BTC regime, coin-vs-BTC
  relative strength, Phase-A breadth, historical mover ranks/rank deltas, and
  historical Fresh Rotation evidence.
- H3 never uses the current pair list for historical timestamps; USDT.D is
  explicitly NOT_AVAILABLE and non-blocking.
- Full validation: 0 duplicate keys, 0 future-cutoff violations across stored
  1H/4H/1D cutoffs, 0 USDT.D policy violations.
- Phase-A Fresh Rotation is labelled closed-bar approximation and
  `full_market_parity=false`; Phase B remains deferred.
- No READY/PAPER/Telegram/BE/live-order mutation.
- Next roadmap phase: H4 Historical Causal Replay.

## 2026-09-26 — H2.3 Phase A COMPLETE 10/10

- Processed final ADAUSDT, TRXUSDT, and AVAXUSDT under the production H2.3 resource/critical-workload guards.
- All 10 Phase-A symbols now PASS normalization, timestamp provenance, Parquet boundary validation, and deterministic 5m/15m/1h/4h/1d/W1 aggregation.
- Cohort totals: 14,371,200 normalized 1m rows; 2,874,240 5m; 958,080 15m; 239,520 1h; 59,880 4h; 9,980 1d; 1,420 complete W1.
- Missing 1m bars across the cohort: 0. Every symbol has 33 normalized monthly partitions.
- Final H2.3 receipt: `PASS_H2_3_PHASE_A_COMPLETE_10_OF_10`.
- H3 Historical Universe Reconstruction is next; Phase-B expansion to 40 coins remains deferred until Phase-A replay analysis.

## 2026-09-25 — H2.3 Phase A 7/10 PASS

- Processed DOGEUSDT and PEPEUSDT sequentially with the deployed H2.3 runtime.
- Both produced 1,437,120 normalized 1m rows, zero missing bars, exact derived counts, correct timestamp provenance, and January-2025 Parquet boundary readback PASS.
- Progress is now 7/10; remaining ADAUSDT, TRXUSDT, AVAXUSDT; H3 remains not started.
- Runtime health remained clean; free disk ~190.92 GiB and Spot dataset ~1.355 GB.

## 2026-09-25 — H2.3 Phase A 5/10 PASS

- Processed XRPUSDT and BNBUSDT sequentially with the deployed H2.3 runtime.
- Both produced 1,437,120 normalized 1m rows, zero missing bars, exact derived counts, correct timestamp-unit provenance, and January-2025 Parquet boundary readback PASS.
- H2.3 progress is now 5/10; next candidates DOGEUSDT + PEPEUSDT; H3 remains not started.
- Runtime health remained clean; free disk ~192.41 GiB and Spot dataset ~1.153 GB.

## 2026-09-25 — H2.3 Phase A 3/10 PASS

- Processed ETHUSDT and SOLUSDT sequentially after BTC; both produced 1,437,120 normalized 1m rows with zero missing bars and exact derived counts.
- ETH Parquet boundary readback PASS.
- SOL audit exposed a provenance-only reuse bug: timestamp-unit counts were zero when normalized partitions were reused.
- PR #355 fixed reuse provenance and canonical first/last time handling; deployed SHA `a54fea510f5897254459ddf33967a3823b6eb67c`.
- SOL reuse-path validation PASS with 33/33 normalized partitions reused and correct 527,040 ms / 910,080 µs row provenance.
- H2.3 progress is now 3/10; next candidates XRPUSDT + BNBUSDT; H3 remains not started.
- Runtime health remained clean and free disk ~192.6 GiB.

## 2026-09-25 — H2.3 BTC Pilot Exact-SHA Deployment

- Merged/deployed SHA `635958a4983d375c2ed25e5b0b49881e962fc0cb`.
- Runtime hash parity PASS for normalizer, environment installer, shared contract, and bootstrap.
- Isolated runtime environment verified at NumPy 2.5.3 / PyArrow 25.0.1.
- Runtime dry-run PASS with clean load/memory/disk/critical-workload guards.
- ETHUSDT was selected only as the next dry-run candidate and was not processed.
- H2.3 remains bounded at BTCUSDT 1/10; H3 remains not started.

## 2026-09-25 — H2.3 Normalize + Derive V1 BTC Pilot PASS

- Added H2.3 deterministic normalization from Binance Spot raw 1m archives to epoch-ms UTC Parquet.
- Added derived 5m / 15m / 1h / 4h / 1d / W1 candles from normalized 1m only.
- W1 is Monday 00:00 UTC; partial/non-contiguous buckets are dropped and counted.
- Isolated data environment uses NumPy 2.5.3 + PyArrow 25.0.1; system Python remains unchanged.
- Added load, memory, disk, Spot-budget, flock, and critical-workload guards.
- BTCUSDT pilot PASS: 1,437,120 normalized 1m rows, zero missing 1m bars, exact derived counts through 2026-09-24.
- Verified 2024 ms / 2025+ us timestamp normalization and January 2025 Parquet readback.
- H3 remains not started; 9 Phase-A coins remain for later bounded H2.3 sessions.

## 2026-09-25 — H2.2 Phase-A Timer Retired

- Disabled and stopped `spot-v4-h2-2-archive-autocollector-v1.timer` after Phase-A reached 10/10 complete.
- Verified timer inactive+disabled, service inactive, collector/downloader process counts both zero.
- A2, Unified BS, Signal Dev and F4 Web remained active.
- H2.2 Phase A is now fully closed; H2.3 historical normalization is next.

## 2026-09-25 — H2.2 Phase A Top-10 COMPLETE

- Final AVAXUSDT run completed with 56 ZIP + 56 CHECKSUM files, 0 residual .part files, and 0 downloader errors.
- H2.2 Phase-A cohort is now 10/10 complete: BTC, ETH, SOL, XRP, BNB, DOGE, PEPE, ADA, TRX, AVAX.
- Final collector state: status COMPLETE, completed_count=10, remaining_count=0.
- Final resource guard remained clean: load1 0.27, no guard reasons, free disk ~194.53 GiB equivalent.
- No READY/PAPER/Telegram/BE/live mutation.
- Phase-A scheduler is no longer required and should be disabled before H2.3 to avoid periodic no-op cycles.
- H2.3 historical normalization is next; Phase-B expansion to 40 total coins remains deferred until Phase-A analysis is reviewed.

## 2026-09-25 — H2.2 Auto-Collector First Natural Cycle PASS

- First timer-owned cycle ran naturally from 20:15:37 to 20:22:26 WIB with service result success.
- XRPUSDT completed with 56 files / 56,811,426 bytes / 0 errors.
- DOGEUSDT completed with 56 files / 58,229,071 bytes / 0 errors.
- Phase-A progress advanced from 4/10 to 6/10.
- Remaining anchors: PEPEUSDT, ADAUSDT, TRXUSDT, AVAXUSDT.
- Collector/downloader processes returned to zero; A2, Unified BS, Signal Dev and F4 Web remained active.
- Next natural cycle is expected around 22:24:58 WIB.

## 2026-09-25 — H2.2 Auto-Collector Timer Activated

- Root installer completed successfully; service/timer units are loaded and timer is enabled+active.
- The oneshot service correctly remains inactive before the first natural trigger.
- Effective first trigger verified at 2026-09-25 20:15:37 WIB.
- Empty installer `NEXT=` was only a property-selection issue: monotonic timer scheduling uses `NextElapseUSecMonotonic`, while `NextElapseUSecRealtime` remains empty.
- Production resource controls verified: Nice=15, I/O idle, CPUQuota=15%, MemoryMax=384 MiB, CPU/IO weight=10, TasksMax=64.
- A2, Unified BS, Signal Dev timers and F4 Web remained active.
- No manual first cycle was forced; timer now owns scheduling.

## 2026-09-25 — H2.2 Auto-Collector Exact-SHA Deployment

- Deployed merged SHA `55af36abdb618120fd12405a0ad210ce68f18118`.
- Runtime parity PASS for collector, frozen cohort config, systemd units, and installer.
- Production dry-run PASS: 4/10 complete, 6 remaining, next XRPUSDT + DOGEUSDT.
- Dry-run guards PASS at load1 0.35, MemAvailable ~9.58 GiB, free disk ~195.82 GiB.
- Scheduler remains inactive pending one root installer command; no download was started by deployment.
- Phase A target is 10 anchors; Phase B total target is 40 after Phase A analysis.

## 2026-09-25 — H2.2 Top-10 Archive Auto-Collector V1

- Narrowed historical collection from all-time archive discovery to Phase A top-10 anchors; Phase B target is 40 total coins after Phase A analysis.
- Frozen top-10 by 2024-01-01..2026-09-24 continuity and median daily quote volume: BTC, ETH, SOL, XRP, BNB, DOGE, PEPE, ADA, TRX, AVAX.
- Added sequential auto-collector with max 2 symbols/cycle, 30s inter-symbol delay, 120 GiB disk guard, load1 <=1.5 and MemAvailable >=3 GiB.
- Added critical-workload deferral for A2 refresh, Unified BS and Signal Dev.
- Prepared systemd controls: Nice=15, idle I/O, CPUQuota=15%, MemoryMax=384M, 2h low-cadence timer.
- Tests 5/5 PASS; systemd-analyze PASS; production dry-run seeds 4/10 completed and selects XRP+DOGE next.
- 748 all-time archive symbols are now reference-only, not the immediate download target.
- No READY/PAPER/Telegram/BE/live mutation; H2.3 remains not started.

## 2026-09-25 — H2.2 SOLUSDT Archive Complete

- Completed SOLUSDT Spot 1m archives from 2024-01-01 through 2026-09-24.
- Downloaded 56 archive files / 60,724,206 bytes with 0 errors.
- Stored 56 ZIP + 56 CHECKSUM files; no residual .part files.
- Verified 2026 Jan-Aug monthly plus Sep 01-24 daily coverage.
- BTC, ETH, BNB, SOL are complete; 744 historical archive symbols remain.
- Current Binance USDT Spot/TRADING count is 496, while current Pure BS eligible count is 363; H2.2 historical archive discovery count remains 748.
- No scheduler or trading-path mutation.

## 2026-09-25 — H2.2 BNBUSDT Archive Complete

- Completed all currently available BNBUSDT Spot 1m archives from 2024-01-01 through 2026-09-24.
- Downloaded 56 archive files / 57,522,665 bytes with 0 errors.
- Stored 56 ZIP + 56 official CHECKSUM files with no residual .part files.
- Verified 2026 monthly Jan-Aug plus daily Sep 01-24 coverage.
- Verified raw timestamp boundary directly from BNB archives: 2024 milliseconds, 2025 microseconds.
- BTCUSDT, ETHUSDT, and BNBUSDT are now complete; 745 historical USDT archive symbols remain.
- A2 timer and F4 Web remained active; no scheduler or trading-path mutation was introduced.

## 2026-09-25 — H2.2 ETHUSDT Archive Complete

- Completed all currently available ETHUSDT Spot 1m archives from 2024-01-01 through 2026-09-24.
- Downloaded 56 archive files / 67,100,182 bytes with 0 errors.
- Stored 56 ZIP + 56 official CHECKSUM files with no residual .part files.
- Verified 2026 monthly Jan-Aug plus daily Sep 01-24 coverage.
- Verified raw timestamp boundary directly from ETH archives: 2024 milliseconds, 2025 microseconds.
- BTCUSDT and ETHUSDT are now both complete; 746 historical USDT archive symbols remain.
- A2 timer and F4 Web remained active; no scheduler or trading-path mutation was introduced.

## 2026-09-25 — H2.2 BTCUSDT Archive Complete

- Second bounded production batch completed all currently available BTCUSDT Spot 1m archives through 2026-09-24.
- Batch 2 downloaded 32 files, reused 24 valid files from batch 1, and produced 0 errors.
- BTCUSDT now has 56 ZIP + 56 CHECKSUM files with no residual .part files.
- Verified 2026 daily coverage through Sep 24.
- Verified raw timestamp boundary directly from stored archives: 13-digit milliseconds in 2024 and 16-digit microseconds in 2025.
- H2.2 remains open for the remaining 747 historical USDT symbols; H2.3 normalization has not started.
- No scheduler and no READY/PAPER/Telegram/BE/live mutation.

## 2026-09-25 — H2.2 Production Storage + Batch 1

- Root storage initialization verified with bounded SentinelX access to the Binance Spot subtree.
- Disk guard precheck PASS with ~198.13 GiB free.
- First bounded production batch completed for BTCUSDT with 24 new archive files covering Jan-2024 through Dec-2025.
- Downloaded 51,211,883 bytes; 24 ZIP + 24 CHECKSUM files; 0 errors; 0 residual .part files.
- A concurrent retry was correctly rejected by the downloader flock as SKIP_LOCKED.
- Post-batch free disk remained ~197.92 GiB.
- No scheduler and no READY/PAPER/Telegram/BE/live mutation.
- BTCUSDT 2026 and the remaining historical USDT archive universe remain for later bounded H2.2 sessions.

## 2026-09-25 — H2.2 Exact-SHA Runtime Deployment Closeout

- Deployed merged SHA `23b4ced2e5ed772c402f1050f6aa42dc4bb62ee2`.
- Downloader/installer runtime SHA parity PASS.
- Runtime archive discovery smoke PASS with 748 historical USDT symbols.
- Production historical storage remains intentionally inactive pending one root ACL initializer.
- No bulk download started and no scheduler added.
- READY/PAPER/Telegram/BE/live mutation remains NO.

## 2026-09-25 — H2.2 Binance Spot 1m Historical Archive Downloader V1

- Added archive-driven Binance Spot USDT 1m downloader for 2024-01-01 onward.
- Historical symbol discovery uses public S3 archive prefixes, not current exchangeInfo; live discovery found 748 archived USDT symbols.
- Added monthly/full-month preference plus daily partial/fallback coverage.
- Added official .CHECKSUM SHA-256 verification, ZIP CRC verification, resumable .part downloads, quarantine of invalid finals, bounded retries, single-instance lock, and 120 GiB disk guard.
- Added bounded batch semantics where SKIP_VALID does not consume a work slot.
- Live BTCUSDT Jan-2024 pilot PASS; immediate rerun SKIP_VALID PASS; Jan->Feb bounded progression PASS.
- Raw 2025+ microsecond timestamps are preserved and normalization is deferred to H2.3.
- Production storage initialization is prepared but pending one root operator step for bounded SentinelX ACL access.
- No scheduler and no READY/PAPER/Telegram/BE/live mutation.

## 2026-09-25 — S1 Exact-SHA Deployment Closeout

- Deployed merged SHA `593d5a7db9846282f8565f457260d08a97ac7257` as an on-demand read-only adapter.
- Runtime core/runner hash parity PASS; base SOP V2 packet runtime parity PASS.
- Live DYMUSDT acceptance PASS with exact frozen A3 match `BSP-4d0587b0dbf03c4a1087ee02`.
- A2 outcome read=false, same-cohort retuning=false, decision_authority=NONE, source_errors=0.
- F4 remained FRESH; A2 timer and Web remained active.
- No service restart, scheduler addition, READY/PAPER/Telegram/BE/live mutation.

## 2026-09-25 — S1 SOP V2 Analytical Adapter V1

- Added `SOP_V2_ANALYTICAL_ADAPTER_V1` between frozen A3/F2 PRECALIBRATION evidence and `SOP_ANALYSIS_DATA_PACKET_V2`.
- Adapter enriches only candidate-stage, magnitude, target, hyper-pump, and invalidation sections with optional `analytical_research` evidence.
- Existing live/public section values and statuses remain unchanged.
- Exact-symbol latest A3 row is selected deterministically; missing match is explicit UNAVAILABLE.
- A2 outcomes are never read; future/outcome/PAPER-contaminated A3 rows fail closed.
- A3 cannot set final stage, canonical TP, final magnitude, hyper status, or structural invalidation.
- End-to-end DYMUSDT acceptance PASS: A3 match BSP-4d0587b0dbf03c4a1087ee02, FAST 0-6H, source errors 0.
- Dependency-free equivalent assertions: 6/6 PASS; no new VPS package installed.
- No READY/PAPER/Telegram/BE/live mutation and no scheduler.

## 2026-09-25 — F4 Analytical Research Web UI V1

- Added read-only `/research` and `/api/research/latest` to the canonical presentation service.
- Added A1 horizon cards, A2 maturity/MFE/MAE/threshold evidence, A3 PRECALIBRATION summaries, and maturity-aware predicted-vs-actual comparison.
- Prediction error and case-hit flags are emitted only for the lane endpoint after `MATURE_COMPLETE`.
- Added A2/F2 source digest and authority validation; contaminated or inconsistent research sources fail closed.
- A failed/stale A2 refresh is surfaced as STALE while preserving the last valid research dataset; no legacy fallback.
- Real-source adapter verification: A2 161 rows, A3 153 predictions, 153 exact overlaps.
- Deterministic tests: 5/5 PASS; temporary loopback HTTP smoke PASS for /research, /api/research/latest, and /health.
- No market fetch, READY/PAPER/Telegram/BE/live mutation, A2 calibration change, or F2 retuning.

## 2026-09-25 — F3 Scheduler Activation Closeout

- Root installer executed successfully; timer is now enabled and active.
- First natural scheduler-triggered refresh completed with service result `success` and exit status 0.
- Natural refresh preserved 161-row denominator, refreshed all 161 partial rows, produced 0 fetch errors, and advanced 1h maturity to 153 rows.
- Post-refresh canonical dataset SHA256: `7d0cf6fbba0a27e0a0362ffac0ddf04227330cf1fda75a8081af8595e5ed97fe`.
- F3 is fully closed; F4 Analytical Research Web UI is next.

## 2026-09-25 — F3 Exact-SHA Deployment Closeout

- Deployed merged SHA `a1b0df42418828d63efec6eb540b0c2190f66b38` research-only.
- Runtime source/unit/installer hash parity PASS.
- First production incremental refresh PASS: A2 136 -> 161 rows; 25 new anchors; 0 fetch errors; 41 sec.
- Pre-deploy A2 dataset/summary/manifest backed up.
- Scheduler files staged but timer activation remains pending root operator command.
- No READY/PAPER/Telegram/BE/live mutation or service restart.

## 2026-09-25 — F3 A2.1 Incremental Refresh V1

- Added tail-incremental Binance Spot 1m cache behavior for A2.
- Added single-instance incremental A2 refresher that preserves 7d-final rows, matures partial rows, appends new READY anchors, and preserves previous-only denominator rows.
- Added identity-drift fail-closed and fetch-failure stale preservation.
- Added 120 GiB disk guard, internal timeout, Nice/ionice-compatible systemd resource controls, and approximately hourly timer units.
- Targeted tests: 12 PASS; real Binance isolated scratch refresh: 136 -> 160 rows, 24 new, 0 fetch errors, ~44 sec.
- No READY/PAPER/Telegram/BE/live mutation; A2 remains outside the critical path.

## 2026-09-25 — F2 PRECALIBRATION Exact-SHA Deployment Closeout

- Deployed merged SHA `d22c92b1265c0e02a7e14a1a697054e8f69d2341` research-only.
- Runtime source/hash parity PASS; 153/153 frozen F1 rows produced F2 outputs with 0 errors.
- Frozen prediction SHA256: `d12c88f5136b0c6acf006be66a18213c3d81f26615f65353da157cb02d08970d`.
- A2 was read only after prediction freeze; same-cohort calibration changes remain forbidden.
- No READY/PAPER/Telegram/BE/live mutation, service restart, or timer addition.

## 2026-09-25 — F2 A3.1 Expected Move PRECALIBRATION V1

- Added research-only Expected Move hypotheses from frozen F1 causal feature snapshots.
- Lane controls capture window only; base/primary/stretch magnitude cases are row-local structural/range hypotheses, not lane constants.
- Preserved A1 4% analytical minimum-edge floor without replacing canonical max(4%,2R) target semantics.
- Added uncalibrated continuation evidence from EMA acceptance, structure, RS, velocity and rVol.
- Evidence quality is capped at MEDIUM until H7 temporal validation/A3.2.
- Added post-freeze A2 evaluator that cannot regenerate or modify F2 predictions.
- Initial frozen-F1 run: 153/153 rows, 0 errors; targeted tests 6/6 PASS.
- Existing A2 descriptive baseline remains immature and is not used for same-cohort retuning.
- No READY/PAPER/Telegram/BE/live mutation and no automatic promotion.

## 2026-09-25 — F1 Full-Cohort Causal Freeze Closeout

- Froze an immutable copy of the 307-row Canonical READY feed before collection; active READY advanced independently to 309 during the run.
- Closed F1 with 153/153 lane-valid causal feature snapshots across 83 symbols: FAST 138, MEDIUM 11, SWING 4.
- Preserved 154 historical lane-null rows as excluded; no future lane reconstruction.
- Verified identity-set parity, lane parity, per-row feature hash parity, all closed-bar cutoffs, and feature cutoff <= decision_at.
- Full audit: technical COMPLETE 153/153, relative strength COMPLETE 153/153, 0 timeframe gaps, 0 cutoff violations, 0 snapshot hash mismatches, 0 runtime errors.
- Frozen dataset SHA256: `cd7ea3aa876faa919fad70c14c798813787969ea3348edb94ec18e27c72e1b44`.
- Frozen source READY SHA256: `d8272323429a19cd7e0ae2fa158429075425aa72e7851a5af3da1f681fc0aed5`.
- No READY/PAPER/Telegram/BE/live mutation, service restart, or timer addition. F2/A3.1 remains the next phase.

## 2026-09-25 — F1 A3.0 Causal Feature Snapshot V1

- Added research-only point-in-time feature snapshots for canonical READY anchors.
- Enforced closed-bar/source timestamp cutoffs at or before `decision_at`; future/outcome/PAPER reads fail closed.
- Added W1/D1/12H/8H/6H/4H/1H/15M/5M mechanical features, BTC-relative strength, structural room, and provenance.
- Preserved missing historical order-book/breadth/strategy/profile evidence as explicit unavailable data.
- Added SOP_ANALYSIS_DATA_PACKET_V2 compatibility mapping without changing reasoning or trading authority.
- Targeted equivalent tests: 4/4 PASS; real Binance bounded smoke: 3/3 PASS, 0 errors.
- No READY/PAPER/Telegram/BE/live mutation and no timer/service added.

## 2026-09-25 — H2.1 Existing Futures Cache Shared Adoption

- H1 filesystem activation completed PASS at `/mnt/bottrade-data`.
- Audited Bottrade Futures replay storage: two reusable Binance USDⓈ-M cache
  roots total 7,985,400,801 logical bytes.
- Confirmed source endpoint family is `fapi.binance.com/fapi/v1`; these files
  are Futures data and are never substituted for Spot OHLC.
- Added root adoption helper using same-filesystem hardlinks, so the shared
  mirror consumes effectively zero duplicate file payload while the original
  `/mnt/future/...` paths remain intact.
- Added full inode-parity verifier and manifest receipt.
- No BF cache rename/delete, no service restart, and no READY/PAPER/BE/live
  mutation.

## 2026-09-25 — H1 Shared Historical Market Data Foundation V1

- Added `SHARED_MARKET_DATA_CONTRACT_V1` for shared VPS path `/mnt/bottrade-data`.
- Frozen read-shared/write-controlled ownership model with reader group
  `bottrade-data` and accounts bottrade-dev, bottrade-execute, alpha-coin and
  sentinelx; existing root-run Spot services require no additional access.
- Frozen 60 GiB shared-data budget and 120 GiB minimum filesystem-free guard.
- Added deterministic tree for Binance raw 1m, normalized/derived timeframes,
  historical universe, replay anchors/features/outcomes, checksums/manifests.
- Added idempotent root bootstrap and read-only verifier.
- USDT.D is explicitly optional/not inferred; it does not block historical OHLC
  storage or later replay.
- No historical data is downloaded by H1.
- READY/PAPER/Telegram/BE/live-order behavior is unchanged.
- VPS activation requires one operator root command because SentinelX runs as
  non-root `sentinelx`.

## 2026-09-25 — A2 Multi-Horizon Outcome Dataset V1

- Added research-only `scripts/spot_v4_multi_horizon_outcome_dataset_v1.py`.
- A2 binds immutable Canonical READY identity + entry reference to raw Binance
  Spot closed-1m market path and measures MFE/MAE at 1h/3h/6h/12h/24h/48h/72h/5d/7d.
- Added first-hit timing for +4/+10/+20/+30/+50/+80/+100/+150/+300/+500 percent.
- PAPER fill/exit/lifecycle is explicitly excluded from outcome truth, so
  `FULL_TP1_V1` cannot truncate the analytical move measurement.
- Added local per-symbol resumable OHLC cache. Official Binance bulk archives
  are allowed for large 2024–2026 history, but only rows with valid causal
  pre-outcome anchors may enter the analytical dataset.
- Rows with missing historical canonical Lane fail closed rather than being
  retrospectively classified.
- Targeted A2 tests: 7/7 PASS; live Binance 1m smoke on 3 actual Canonical READY
  signals: PASS, zero fetch errors.
- No READY/PAPER/Telegram/BE/live-order authority change.
- Post-deploy: exact merged SHA `7a8b2d9c6dde7dcc9127db6f070c19fa5d5f5cd2`
  deployed research-only with runtime hash parity PASS and no timer/service.
  First full A2 run produced 136/136 eligible rows across 76 symbols with zero
  fetch errors; 154 pre-Lane rows remained excluded. No row is yet 48h/72h/5d/7d
  mature, so target-band calibration remains pending.


## 2026-09-25 — Market Pressure V2 propagation repair / V2.1 forward epoch

- Fixed the Canonical READY safe market-context projection to preserve the already-causal `market_pressure_resilience` research payload for newly created immutable READY plans.
- Bumped Canonical READY schema 2.1.0 -> 2.1.1; no decision/admission/entry/target/exit policy change.
- Diagnosed pre-repair V2 evidence as 59 forward rows / 0 causal eligible even though Unified Market Context carried the V2 payload on 68/68 current contexts.
- Historical READY plans remain immutable and are not backfilled.
- The old V2 evidence root is frozen; Unified BS now targets a fresh `spot_v4_market_pressure_resilience_evidence_v2_1` no-backfill state root.
- No new timer/service/shadow; no Strategy/Profile/BE/LIVE mutation.\n- Production deploy PASS at exact SHA `d26720766d85366ab18cd0b878d6908ec73461a1`: runtime parity 2/2, natural Unified BS cycle PASS, fresh V2.1 activation baseline 236 / forward 0, and CVCUSDT proved READY→Signal Dev payload propagation. The pre-repair V2 latest artifact remained byte-identical.

## 2026-09-25 — Lane no-reviewable false-HARD repair V1

- Fixed Phase-6 explainability so exact causal `NO_REVIEWABLE_MATCH` Lane evidence is no longer collapsed into generic unverified-integrity semantics.
- New canonical wait reason: `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`.
- Phase 10A classifies that reason as `RESEARCH / CONTINUE` while preserving `canonical_block=true`; no Lane or READY is inferred.
- True unverified/invalid Lane evidence remains explicit `HARD / FIX_REQUIRED`.
- Exact read-only production replay: ACHUSDT and PIXELUSDT both map to the new research-continuation reason with Canonical READY still blocked.
- Final Qualification schema `1.2.0 -> 1.2.1`; Blocker Taxonomy schema `1.0.0 -> 1.0.1`.
- Direct assertion harness and Python compile PASS. Host runtime venv does not include pytest, so validation used direct module assertions plus exact production-state replay.
- No Discovery/Lane inference/Strategy/Profile/Entry/Target/READY/Paper/Telegram/BE/live-order authority change.
- Production deploy PASS from exact SHA `da43232d2aecef1c497baebbc028a132b34b6c6c`; runtime parity/compile 2/2 PASS and natural Unified BS cycle exit 0.
- ACHUSDT naturally remained `WAIT_LANE_EVIDENCE` but now exposes `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE` instead of false `HARD/FIX_REQUIRED`; Lane stays null and Canonical READY stays false.
- PIXELUSDT naturally requalified to exact `FAST` Lane and Canonical READY after its evidence producer changed to `IDENTITY_EVIDENCE_VERIFIED`; the repair did not infer or inject Lane.
- Current post-deploy reason count: 3 `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`, 0 generic `CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED`.
- Runtime taxonomy replay confirmed current no-reviewable examples are `RESEARCH/CONTINUE` with `canonical_block=true`; true unverified Lane evidence remains `HARD/FIX_REQUIRED`.
- Receipt: `research/frix_ops/deployments/SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1.deploy.receipt.txt`.

## 2026-09-24 — Market Mover Forward Evidence V1

- Added forward-only `SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1` inside the existing Unified BS cycle; no new timer/service/scanner.
- Freezes exact Market Mover V2 Fresh Rotation provenance before outcome inspection and excludes all READY signals already present at activation.
- Binds future READY only through exact `opportunity_id` with causal `mover_observed_at <= ready_at`, then joins Signal Dev outcome only when `signal_id + opportunity_id + generation_id` match.
- Symbol-only join and historical outcome backfill are forbidden.
- Pre-registers non-exclusive cohorts: EARLY_RANK_ACCELERATION, MATURE_GAINER, LOSER_RECOVERY, WINDOW_ALIGNED_UP/DOWN, WINDOW_MIXED/PARTIAL, and NO_PRIMARY_MOVER_TAG.
- Compares each cohort against ALL_CAUSAL_MOVER_READY using TP1-first rate uplift, SL-first delta, median MFE/MAE and median time-to-TP1.
- First review threshold is 30 decisive outcomes per category; automatic promotion and ranking hints remain disabled.
- Unified Opportunity now preserves window-specific mover states/prior ranks required by the forward evidence freezer.
- Regression: Market Mover Forward Evidence 5/5 PASS, existing Market Mover 8/8 PASS, Unified Opportunity 13/13 PASS; Python compile PASS.
- Explicitly unchanged: Discovery admission/score, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, Canonical READY, Paper execution, Telegram, BE and live orders.
- Production activation PASS from exact SHA `e4822f0204eb974d051aecf2e0cb25e15bb5316e`; runtime parity/compile 3/3 PASS and no new timer/service/root action.
- Natural no-backfill activation at `2026-09-24T17:35:46.539779Z` baseline-excluded 232 pre-existing READY signals and registered 0 historical READY.
- The next natural Unified BS cycle collected 10 causal mover observations with 0 missing opportunity IDs, 0 outcome-selected rows, 0 symbol-only joins, and 0 mutation rows.
- Initial forward tags: 1 EARLY_RANK_ACCELERATION observation and 10 WINDOW_MIXED observations. No post-activation READY existed at closeout, so outcome cohort correctly remains `WAIT_NEW_POST_ACTIVATION_CANONICAL_READY`.
- Deployment receipt: `research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1.deploy.receipt.txt`.

## 2026-09-24 — Market Mover table fit V1

- Corrected the Web Gainer/Loser panel so all seven mover columns fit inside each half-width desktop card without horizontal scrolling.
- Root cause: the mover table inherited the global `table { min-width: 1280px; }` rule used by wide canonical tables.
- Added mover-specific `min-width:0 !important`, `table-layout:fixed`, proportional column widths totaling 100%, compact cell padding, and State ellipsis protection.
- Screens narrower than 620px retain horizontal scroll intentionally for readability.
- Live Monitor asset cache advances `10a7 -> 10a8`.
- Presentation-only: no Market Mover data/rank change and no Discovery/READY/Paper/Telegram/BE/LIVE mutation.
- Production cutover PASS from exact SHA `fecb31a79a65b3108d0babe5972e0e1bdbba692e` at `2026-09-24T16:56:43Z`; canonical presentation remained FRESH and active/running.
- HTTP acceptance confirmed cache `10a8`, mover fixed-layout CSS, and exact release symlink `presentation/releases/fecb31a79a65b3108d0babe5972e0e1bdbba692e`.
- Post-cutover API parity confirmed Market Mover V2 schema 2.0.0, multi-window complete, 280/280 available in 1H/4H/24H, with admission/score still false.
- Receipt/rollback stored under `research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_TABLE_FIT_V1-fecb31a7/`.

## 2026-09-24 — Market Mover Rotation V2 + Multi-Window UI

- Extended observational Market Mover telemetry from 24H-only to independent 1H / 4H / 24H Gainer and Loser rankings.
- 1H and 4H use Binance Spot public rolling-window `GET /api/v3/ticker` in bounded batches of at most 100 symbols; 24H continues to reuse the canonical ticker snapshot.
- Current live smoke used 281 eligible crypto-only USDT symbols: 3 requests per short window, 6 rolling-window requests total; coverage 281/281 for 1H, 4H, and 24H.
- Fixed Binance Unicode symbol batching by preserving UTF-8 literals (`ensure_ascii=false`); escaped `\\u...` symbols were proven to return Binance HTTP 400 while literal symbols return HTTP 200.
- Added independent prior rank, rank delta, and mover state per window while keeping V1 rank aliases mapped to 24H.
- Short-window fetch failure is telemetry fail-open: 24H remains visible and Fresh Rotation score/admission are unchanged.
- Fresh Rotation snapshot schema advances 1.4.0 -> 1.5.0; mover model advances to `SPOT_V4_MARKET_MOVER_ROTATION_V2` schema 2.0.0.
- Refresh provenance now pins both the scanner blob and canonical Binance client blob.
- Added Web Gainer/Loser panel with 1H/4H/24H selector, defaulting to 1H for earlier visibility. The panel is presentation-only and suppresses mover payloads with unsafe authority flags.
- Regression: rolling client 3/3, mover 8/8, refresh provenance 6/6, Unified Opportunity 13/13, Web mover 3/3; Python compile and JavaScript syntax PASS.
- Explicitly unchanged: candidate score/admission, Opportunity identity, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, READY, Paper, Telegram, BE, and live orders.
- Production activation PASS at exact SHA `9e51c9036ce8b4a2d681c931794de1212ad3e490`: runtime parity 4/4, forced Fresh Rotation V2 refresh PASS, production mover coverage 280/280 on 1H/4H/24H, Top-10 remained 10, and candidate pool was 52.
- First observed natural Unified Opportunity cycle after the V2 refresh propagated Market Mover V2 plus window annotations on 10/10 Fresh Rotation opportunities at `2026-09-24T16:45:11.832678+00:00`.
- Web cutover PASS at `2026-09-24T16:45:23Z`: canonical presentation remained FRESH, cache version `10a7`, Gainer/Loser panel exposed 1H/4H/24H selectors, and HTTP/API acceptance confirmed V2 with 280 rows per window.
- Backend receipt: `research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_ROTATION_V2.deploy.receipt.txt`; Web receipt/rollback stored under `research/sentinelx/deployments/SPOT_V4_WEB_MARKET_MOVER_V2-9e51c903/`.

## 2026-09-24 — Market Mover Rotation V1

- Added observational Binance-style 24h gainer/loser ranking inside the existing BS-owned Fresh Rotation scanner; no new service/timer.
- Computes mover ranks across the liquid crypto-only USDT universe before Fresh Rotation anti-chase admission, so strongly expanded symbols remain observable without becoming candidates automatically.
- Added prior gainer/loser rank, rank delta, and NEW/ACCELERATING/STABLE/DECELERATING states using only the previous persisted Fresh Rotation snapshot.
- Fresh Rotation snapshot schema advances 1.3.0 -> 1.4.0 while model identity remains `FRESH_ROTATION_TOP10_V1_2`.
- Unified Opportunity preserves mover fields only as Fresh Rotation source annotations with `market_mover_observational_only=true`.
- Explicitly unchanged: Fresh Rotation candidate score/admission, source-union membership, Lane, Strategy, Profile, Entry, Qualification, READY, Paper, Telegram, BE, and live orders.
- Predeploy validation: Python compile PASS; Market Mover targeted 4/4 PASS; Fresh Rotation refresh 5/5 PASS; Unified Opportunity regression 13/13 PASS.
- Temporary live Binance Spot smoke PASS: 282 liquid crypto-only USDT symbols ranked; existing Fresh Rotation still produced Top-10; mover `changes_admission=false` and `changes_score=false`.
- Official Binance Spot market-stream documentation rechecked; V1 deliberately reuses the current canonical ticker snapshot rather than adding a new WebSocket daemon.
- Production activation PASS at exact SHA `4b6decd8cbf326b1e6ae2949af482997db7396b6`: runtime parity 3/3, forced Fresh Rotation refresh PASS, schema 1.4.0 active, 276 mover-eligible symbols, and the next natural Unified Opportunity cycle preserved mover annotations on 10/10 Fresh Rotation opportunities.
- No service restart or root escalation was required; deployment receipt stored at `research/frix_ops/deployments/SPOT_V4_MARKET_MOVER_ROTATION_V1.deploy.receipt.txt`.

## 2026-09-24 — Strategy Forward Validation V1

- Added research-only exact-generation Strategy forward validation using the frozen Strategy Promotion Audit V3 gate.
- Bootstraps only the nine outcome-free post-Lane identities frozen by Audit V3, then registers only new post-activation Canonical READY rows.
- Registration requires exact generation identity, canonical Lane authority, Lane parity with research Strategy annotation, immutable plan hash, and outcome-independent Strategy identity.
- Settles TP1_FIRST / STOP_FIRST from the existing Signal Dev PAPER lifecycle; same-1m-bar TP1+stop remains non-decisive and reported.
- Performs no Binance market fetch; no new service, timer, or shadow.
- Frozen review gate remains 30 decisive exact-plan outcomes per candidate cell and TP1_FIRST >=65%; automatic promotion is false.
- Strategy/Profile remain unpromoted; no READY, Paper, Telegram, BE, or live-order mutation.\n- Production research activation PASS at exact SHA `006ff9b84a9d9e5b7a7aabe3742246fc603af050`: runtime blob parity 4/4, first natural Unified BS cycle PASS, validator refreshed automatically with 9 registered / 3 decisive / 0 integrity errors, and no cell passed the frozen gate.

## 2026-09-24 — Market Pressure Resilience V2

- Reframed BTC + USDT.D from an opposition/hard-gate hypothesis into market-pressure context used to measure coin strength and resilience.
- Added causal 5M coin return and coin-vs-BTC relative strength using the already-fetched closed 5M candles; no additional per-symbol Binance request is introduced.
- V2 timeframe policy is 5M primary, 15M tactical confirmation, 1H context confirmation.
- Added non-authoritative response states under BTC-down + USDT.D-up pressure: rising, holding, declining less than BTC, tracking BTC, and underperforming BTC.
- Added ranking-only resilience classes: COUNTER_MARKET_LEADER, DEFENSIVE_OUTPERFORMER, RELATIVE_OUTPERFORMER, MARKET_FOLLOWER, UNDERPERFORMER, NOT_TESTED_RISK_OFF.
- V1 opposition evidence is frozen at 74 forward signals / 73 causal eligible / 28 terminal with automatic promotion false; no V1 decision is carried into V2.
- Replaced the Unified BS V1 evidence sidecar call with V2 evidence collection on a new no-backfill state root; no new timer or additional shadow workload.
- V2 is explicitly hard_gate=false, ranking_hint_only=true, used_for_decision=false, decision_authority=NONE.
- No Entry/Qualification/Strategy/Profile/READY/Target/Paper/Telegram/BE/LIVE-order mutation.
- Production activation PASS at exact SHA `d81a64eee157dcd1bdfe203e8022ac76651cbd5d` with runtime blob parity 4/4 and no service restart/manual Unified BS cycle.
- First natural V2 cycle PASS: Market Context schema 1.3.0, 69/69 complete, 5M return/coin-vs-BTC telemetry 69/69, resilience field 69/69, hard gate false 69/69, and READY registry unchanged at 189.
- V2 no-backfill cohort activated naturally at `2026-09-24T07:28:55.473396Z` with 177 baseline Signal Dev IDs and zero forward rows at activation.
- V1 collector is retired from Unified BS at final frozen state 74 forward / 73 causal eligible / 28 terminal; no V1 promotion decision was made.

## 2026-09-24 — Strategy Promotion Audit V3

- Re-audited Strategy promotion after canonical Lane activation using 613 terminal OOS detections from 2026-09-11 onward.
- BUY_ALL +4% control is 362/613 = 59.05%.
- V3 QUALIFIED_RESEARCH movement cells: FAST_BREAKOUT 77.63%, FAST_MOMENTUM 72.14%, MEDIUM_MOMENTUM 70.22%, SWING_MOMENTUM 68.06%.
- MEDIUM_BREAKOUT and SWING_BREAKOUT remain VALIDATION; Pullback and Trend-Following cells fail the current V3 movement promotion path; reversal cells remain EVIDENCE_MISSING.
- Exact EPLR maturity is now 37/37 complete; planner-admissible exact plans remain 4 TP1 / 5 STOP / 1 ambiguous, so Strategy promotion is not authorized.
- Froze 9 post-Lane exact-generation Canonical READY identities without outcome join for future Strategy validation.
- Preregistered future promotion review: exact generation + canonical Lane + immutable plan hash, no historical backfill/outcome feedback, minimum 30 decisive exact-plan outcomes per review cell and TP1_FIRST >=65%; passing still requires separate change-control.
- No Strategy/Profile/READY/Paper/Telegram/BE/LIVE mutation and no runtime deployment.

## 2026-09-24 — CoinGecko Demo key secret environment V1

- Unified BS systemd unit now accepts optional root-owned `/etc/bottrade-spot/spot-v4-unified-bs.env`.
- Missing env file is explicitly non-fatal, preserving current `KEYLESS_COMPAT` behavior until a Demo key is installed.
- Added root-only secret installer that reads the key with terminal echo disabled, writes mode 0600, runs one Unified BS cycle, and verifies `credential_mode=DEMO_KEY` without printing the key.
- USDT.D remains telemetry-only; 1D continuity and the >=30 forward-terminal promotion gate are unchanged.
- No Entry/Qualification/READY/Target/Paper/BE/LIVE-order mutation.
- Production activation PASS at exact SHA `9a4b7aeb13f66cead12b9236a649c7e8c106d777`: installed unit blob matches Git, optional env file is active with secret absent, timer remained enabled/active, and no restart/manual cycle was used.
- First natural post-deploy cycle completed successfully with 70/70 Market Context complete, CoinGecko `KEYLESS_COMPAT`, USDT.D gate 0, 1D still correctly PARTIAL, and forward shadow advanced to 15/30 terminal rows.
- Demo key installation PASS using the exact Git installer blob `c160ed39e108c3bf25559b4b8f5a65130414a91e`; acceptance reported CoinGecko `DEMO_KEY`, key configured true, and the secret value was never logged.
- First natural post-key cycle PASS with 70/70 Market Context complete, USDT.D decision authority NONE/gate 0, Final Qualification still research-only, Signal Dev admitted 0, BE mutation false, and live-order change false.
- USDT.D forward evidence advanced to 51 signals / 50 causal eligible / 21 terminal; promotion remains WAIT_SAMPLE against the frozen minimum of 30 with automatic promotion disabled.

## 2026-09-24 — Unified Lane Promotion V1

- Promotes exact-generation `FAST|MEDIUM|SWING` Lane into the Unified BS canonical plan.
- Final Qualification now requires current exact Lane evidence and uses `WAIT_LANE_EVIDENCE` when missing/stale/future/unverified.
- Strategy and Profile remain unpromoted/null; no Strategy/Profile cutover is included.
- Phase 7 receives canonical Lane directly, so qualified generations no longer depend on null→FAST fallback.
- Existing Arbitrator V2 static-priority overlap policy is preserved unchanged.
- TP1 remains `max(4%,2R)`; target-size tuning is explicitly deferred.
- Predeploy core tests: 74/74 PASS; integration differential novel failures: 0.
- Read-only runtime probe: 15 entryable, 5 exact Lane evidence verified, 4 qualified with canonical FAST Lane, 10 WAIT_LANE_EVIDENCE, 1 owner conflict.
- BE/live-order behavior unchanged; existing READY immutable.
- Production activation PASS at exact SHA `1be607f14f3b8088e6199ad4aafc5bfeebd53bbe`: runtime parity 4/4, natural Unified BS cycle PASS, 14 exact Lane evidence rows verified, 10 qualified rows carried canonical Lane, Phase 7 used `fallback=false` for all 10 complete plans, and 154 historical READY plans had zero hash drift.
- Forward READY proof PASS on the second natural cycle: `BSP-b2b2fdb279e48df83c0ab069` / `PLUMEUSDT` emitted with canonical `lane=FAST`, Lane authority `CANONICAL_ACTIVE`, Strategy/Profile still null, target count 3; Signal Dev consumed the same plan as READY with `lane=FAST`. Historical READY hash drift remained zero.

## 2026-09-24 — USDT.D shadow cohort boundary correction

- Partitioned USDT.D shadow evidence exactly at activation: historical uses `decision_at < activation_at`, forward uses `decision_at >= activation_at`.
- Staged replay: historical 103 / causal-fresh 0; forward 38 / causal-eligible 37 / terminal eligible 8; partition PASS.
- Research reporting only; no Market Context, READY, PAPER, BE, or live-order behavior change.

## 2026-09-23 — Unified USDT.D refresh ownership V1

- Moved USDT.D refresh ownership into Unified Market Context; no independent legacy producer timer is required.
- Provider policy is CoinPaprika public -> CoinGecko fallback -> local last-known-good. CoinGecko Demo API key is supported via backend environment; current host has no key and predeploy fallback operates as explicitly labelled KEYLESS_COMPAT.
- Added local 5M/15M/1H/4H/1D USDT.D frames from one provider point per Unified cycle.
- Added continuity guards so the ~29h collector gap cannot manufacture FULL maturity from one restored sample.
- Added non-authoritative ALIGNED/NEUTRAL/MIXED/IMMATURE/UNAVAILABLE/STRONG_OPPOSITION shadow quality labels.
- Added causal shadow evidence observer with no-backfill forward activation and minimum 30-terminal promotion review.
- Historical Signal Dev replay: 102 records, 0 causal-fresh USDT.D rows; no stale evidence was promoted.
- Predeploy: 7/7 exact stage parity, compile PASS, 7/7 deterministic assertions, live-provider copy smoke PASS, Phase-2 staged E2E 70/70 context complete with USDT.D available and gate-applied 0.
- No entry/qualification/READY/target/PAPER/BE/live-order authority change.
- Production activation PASS at `e8ed9dd1...` plus cohort hotfix `6f22f0b5...`: USDT.D fresh under Unified Market Context ownership, 70/70 contexts available/complete, 5M/15M/1H/4H ready, 1D correctly waiting continuity, forward shadow 40 signals / 39 causal eligible / 9 terminal, legacy timer disabled, BE 0.

## 2026-09-23 — Hide signaled opportunities from Rotation Candidates V1

- Rotation Candidates now excludes an exact `opportunity_id` once it is current `CANONICAL_READY` or has already produced a Signal Dev record.
- Exclusion is opportunity-scoped, not symbol-scoped; a genuinely new opportunity for the same coin can appear again.
- Current production replay: 10 Top-10 rows -> 5 visible candidates; 5 already-ready/signaled opportunities excluded; zero Canonical READY rows remain in the candidate table.
- Current excluded examples include HOLO, NOM, OG, SKY, and ZKC; OG/ZKC are historical Signal Dev opportunities currently INVALID even though their P8 observer returned to WAIT.
- Presentation-only; no discovery, opportunity, READY, Signal Dev, PAPER lifecycle, target, BE, or live-order mutation.

## 2026-09-23 — Signal Performance auto-refresh state preservation V1

- Fixed the 30-second Signal Performance data refresh so it no longer resets the selected Detail panel.
- Selected signal, Period/Status filters, and scroll position are preserved across automatic refresh.
- History rows are built off-DOM and replaced atomically, eliminating the visible clear/rebuild effect.
- Automatic refresh updates the selected signal detail in place from the fresh canonical payload; it clears only if that signal no longer exists in canonical history.
- Only explicit Detail clicks may scroll the detail panel into view.
- Added overlap protection for refresh fetches and bumped the performance JavaScript cache key to `10a4`.
- Predeploy: JavaScript syntax PASS, 7/7 refresh-state assertions PASS, staged HTTP acceptance PASS.
- Presentation-only; no API, Signal Dev schema, BS, READY, PAPER lifecycle, target, BE, or live-order change.
- Production activation PASS at exact SHA `cb614379d4a62be410a0155a0455c7e435da825a`; canonical presentation switched to the new release, HTTP/API acceptance passed, selected-detail/filter/scroll preservation markers were present, and BE remained disabled.

## 2026-09-23 — Signal Dev UI observability V1

- Restored live `NOW` by persisting the latest closed 1m `current_price` and `current_move_pct` inside the existing PAPER lifecycle; the UI still performs no market fetch.
- Signal Dev PAPER schema advances from 1.0.0 to 1.1.0 for additive mutable observability fields only.
- Added `Durasi Aktif` to the Signal Dev active/pinned table, measured from paper `fill_at`; terminal pinned rows freeze at terminal time.
- Signal Performance now shows Decision/Entry/Invalid timestamps, lifecycle duration, TP1+ through TP10+ filters, percent-formatted MFE/MAE, and structured plan detail.
- Per-target detail shows immutable plan price/return/RR, first-hit time, and duration from entry.
- Removed raw JSON detail presentation.
- Predeploy: Python compile PASS, JavaScript syntax PASS, Signal Dev targeted 6/6 PASS, UI observability assertions 7/7 PASS, current-move replay PASS with plan/target hash parity.
- No BS decision, entry, invalidation, target geometry, READY, exit policy, BE, or live-order change.
- Production activation PASS at exact SHA `5050e1820506b9cea42e9016a949c73db219427e`; canonical presentation switched to the new release, Live Monitor/Performance/API acceptance passed, 23/23 active filled signals exposed NOW, TP1–TP10 filters and lifecycle duration UI were present, and BE remained disabled.

## 2026-09-23 — Phase 7 default lane target ladder V1

- Added forward-only default target capacity for new Phase-7 plans: null/unknown lane → effective FAST max TP3, FAST max TP3, MEDIUM max TP5, SWING max TP10.
- Canonical lane remains unchanged/null; fallback applies only to Target/Exit capacity.
- Strategy/Profile null no longer limits target depth to TP1.
- TP1 remains `max(4%,2R)`.
- Later default milestones use the historical Spot progression generalized as `TPn=max(previous×1.04, entry+(n+1)R)`, tick-ceiled to preserve the floor.
- Exit management remains `FULL_TP1_V1`, 100% TP1, runner/trailing disabled.
- Existing READY plans remain immutable; predeploy Phase-8 replay showed 23/23 plan-hash parity and zero drift.
- Validation: 9/9 policy tests PASS, Signal Dev multi-target validation PASS, current qualified replay produced 3-target ladders for all null-lane rows.
- No entry, invalidation, risk, anti-chase, qualification, room, BE, or live-order change.
- Production activation PASS at exact SHA `20a155baf7708399387f78f7b92e49395834628d`; first natural cycle emitted Phase-7 schema 1.2.0 with four complete null-lane→FAST 3-target plans. Existing READY plans remained immutable; forward multi-target READY/Telegram evidence awaits the next naturally new generation.

## 2026-09-23 — Market Context USDT.D telemetry gate fix

- Fixed a semantic contradiction where USDT.D was marked telemetry-only but still participated in `context_complete`.
- Required Unified BS market context now consists of causal BTC, coin closed-bar context, and coin-vs-BTC relative strength while USDT.D policy remains `NOT_APPLIED_TELEMETRY_ONLY_V1`.
- Missing required BTC/coin/relative-strength evidence still fails closed.
- Predeploy 6/6 tests PASS; current production semantic replay changes 70/70 contexts from incomplete to complete because all 70 already had complete required evidence.
- Causal downstream replay produced 62/70 Phase-3 geometries and 13 Phase-5 entryable research candidates.
- No entry/risk/anti-chase/qualification/target threshold was relaxed; READY is not bypassed; BE/live orders unchanged.
- Production activation PASS at exact SHA `c566b668540cbdc075286d7b4f2b701cdd7ce307`: 70/70 market contexts complete, 63 geometries, 9 entryable, 7 qualified, 7 complete target/exit plans, and 7 new Canonical READY plans. Signal Dev admitted all seven and published seven Telegram messages; BE remains disabled.

## 2026-09-23 — Discovery Observability V1

- Added per-cycle Fresh Rotation reject evidence for Prefilter, D1/4H qualification, and 1H flow qualification without changing admission thresholds.
- Confirmed room-to-30D-high remains observational only and produces zero reject events.
- Clarified Pure BS `active_hours=8` as last-seen recency, not setup age; no 12h/24h setup timeout was introduced.
- Declared Unified Opportunity `BOTH` as source-preserving union with no score fusion, no overlap bonus, and no unified-priority authority.
- Added observational source-rank delta telemetry.
- Distinguished valid empty union from upstream FAIL_CLOSED; source failure preserves the previous latest state and downstream skips the cycle.
- Live dry-run: 400 universe → 270 Prefilter → 43 D1/4H → 19 flow → Top-10; 381 reject-evidence rows persisted successfully.
- Current-state replay preserved 70/70 opportunity IDs with zero churn.
- Validation: 18/18 tests PASS, compile PASS, live scanner dry-run PASS, state replay PASS.
- Fresh Rotation refresh V2 expected-scanner blob is updated atomically with the observability scanner so the existing fail-closed source-parity guard remains enforced.
- READY, Paper, Telegram, BE, live-order, and threshold behavior remain unchanged.
- Production activation PASS via implementation SHA `0ee56eb353866617a26c354522d3a6379f5473d4` plus refresh-guard SHA `c82c2668af310fab3ec260257ba816c830dfbfd5`; natural cycle emitted Fresh schema 1.3.0, Unified Opportunity schema 1.2.0, 380 reject-evidence rows, and BE remained disabled.
- Forward observation: RLCUSDT rolled to opportunity episode 2 after Pure native `first_discovered_at` changed; its prior Canonical READY remains historical and current READY count moved 4→3. This is identity/lifecycle evidence, not a threshold change.

## 2026-09-23 — Unified Opportunity episode identity V1

- Fixed opportunity identity churn when symbols temporarily leave and re-enter the Unified Opportunity union.
- Added persisted episode lineage inside Unified Opportunity state.
- Current-union membership preserves exact `opportunity_id` across source-class changes.
- Re-entry within 24h preserves the prior opportunity identity unless Pure BS exposes a changed native `first_discovered_at`.
- Re-entry after more than 24h mints a new opportunity episode and increments `episode_index`.
- The 24h continuity boundary is identity-only; it is not a setup, thesis, READY, or execution timeout.
- Added explicit timestamps: `opportunity_id_created_at`, `episode_anchor_at`, `pure_bs_first_seen_at`, `fresh_rotation_first_seen_at`, and `last_seen_at`.
- `first_seen_at` remains a backward-compatible episode anchor; source freshness must use source-specific timestamps.
- Added `OPPORTUNITY_REAPPEARED` event semantics for preserved re-entry.
- Migration is non-retroactive: currently active IDs are adopted unchanged; historical missing lineage is not reconstructed.
- Predeploy validation: 10/10 identity tests PASS; production-state replay preserved 70/70 current IDs with zero churn.
- READY, Paper, Telegram, BE, and live-order authority remain unchanged.
- Production activation PASS at exact SHA `def501a4b7331131a6108b4e8055b188afecd49f`; first natural cycle preserved 69 current identities, minted only new `NMRUSDT/FIRST_OBSERVATION`, persisted 71 lineage records, kept Canonical READY at 4, and left BE disabled.

## 2026-09-23 — Fresh Rotation room semantics regression fix

- Removed the Fresh Rotation Stage-1 hard rejection `room_to_30d_high < 4%`.
- Restored the canonical distinction: the 4% floor belongs to TP1/target geometry, not distance-to-resistance discovery filtering.
- Fresh Rotation room distance is now observational/ranking-only; canonical S/R blocking remains `INSIDE_ACTIVE_RESISTANCE_ONLY`.
- Replaced `ROOM_GE_4PCT` discovery semantics with explicit 30D-high context labels.
- Added funnel telemetry: Stage-1 pass rate, 1H-flow pass rate, Stage-2 capacity semantics, and explicit LOW_COVERAGE without automatic threshold relaxation.
- Updated monitor labels from generic Stage 1/Stage 2 to Prefilter, D1/4H Qualified, and 1H Flow Pool.
- Added regression tests preventing the TP1 4% floor from being reused as a Fresh Rotation room hard gate.
- BE/live-order behavior remains unchanged and disabled.
- Production core activation PASS at exact SHA `c2d2af434ec93c8e8fcf809c988e1329282077fc`; natural Unified BS cycle produced schema 1.2.0 with 42 D1/4H-qualified, 19 flow-qualified, Top-10 full, and 3 sub-4% room observations. Atomic UI release cutover remains pending root-only symlink deployment.
- First root UI cutover attempt rolled back because Uvicorn retained the old release module/static path after symlink-only switch. Root script now restarts only `fresh-rotation-web.service` after atomic switch and restarts the previous presentation on rollback; Unified BS and Signal Dev are not restarted.
- Final root UI cutover PASS: canonical presentation now points to `c2d2af434ec93c8e8fcf809c988e1329282077fc`; HTTP markers PASS, API schema 1.3.0, UI FRESH, room hard gate false, room↔TP1 link false. A stale 1.2.0 acceptance assertion was corrected to current 1.3.0 and API validation now participates in automatic rollback.

## 2026-09-23 — Phase 10C research conversion & forward evidence

- Added `SPOT_V4_RESEARCH_CONVERSION_EVIDENCE_V1` after Phase 10B continuation.
- Measures exact-opportunity research-to-READY conversion, blocker transitions, cycle/time-to-conversion, HARD transitions, leave/reappear behavior, and root-blocker cohorts.
- Baseline READY observations remain excluded from conversion denominator.
- Stateful capture records exact Phase 10B cycle count only for conversions first observed after Phase 10C activation; pre-existing conversions never receive fabricated cycle numbers.
- Emits descriptive evidence only; `promotion_decision=NOT_PERFORMED` and `automatic_promotion=false`.
- No new timer, market fetch, symbol-only join, READY mutation, Paper mutation, Telegram mutation, BE mutation, or live-order change.
- Production activation **PASS** at exact SHA `8963aaaa22585eaa76b3426fb32de1955c5daa8a`; natural Unified BS cycle created Phase 10C evidence with 72 historical records, 68 research-eligible opportunities, 2 inactive exact opportunities, zero READY conversions so far, and all non-authoritative safety boundaries preserved.

## 2026-09-23 — Phase 10B research continuation lane

- Added `SPOT_V4_RESEARCH_CONTINUATION_LANE_V1` after Phase 10A taxonomy.
- Tracks exact `opportunity_id` across Unified BS cycles without recomputing decisions.
- States: RESEARCH_ACTIVE, HARD_BLOCKED, CANONICAL_READY, OBSERVATION_INACTIVE.
- Meaningful transition events only: OPENED, BLOCKER_CHANGED, CONVERTED_CANONICAL_READY, BECAME_HARD_BLOCKED, LEFT_CURRENT_SET, REAPPEARED.
- No global timeout; leaving the current taxonomy set does not delete history.
- Baseline READY rows are observed but not counted as conversions.
- Legacy never-ready outcome tracker remains disabled and is not reused.
- No new timer, market fetch, symbol-only join, READY mutation, Telegram mutation, BE mutation, or live-order change.
- Validation: unit 8/8 PASS, sidecar 3/3 PASS, compile PASS, frozen taxonomy dry-run PASS.
- Production activation **PASS** at exact SHA `f0b1fd94018c0963d35e2170898116ec933d72a2`; first natural Unified BS cycle created 68 continuation records (4 READY / 64 RESEARCH_ACTIVE), with zero converted READY baseline inflation, no timeout, no market fetch, and BE still off.

## 2026-09-23 — Phase 10A blocker taxonomy research

- Added non-authoritative `SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1` observer after Canonical READY.
- Separates blocker class (`HARD / RESEARCH / INFO`) from canonical blocking effect.
- `RESEARCH` rows remain canonical-blocked but may continue forward observation/requalification.
- Downstream `PHASE5_NOT_ENTRYABLE → PHASE6_NOT_QUALIFIED → PHASE7_NOT_COMPLETE` is treated as propagation, not automatically as root cause.
- Corrected UI root-blocker semantics: P3 observer errors are no longer assumed to be canonical blockers unless a canonical gate reason references them.
- UI shows gate/origin notation such as `[P5←P3]`, plus `*R`, `!H`, or `!?`.
- Unknown blocker reasons fail closed as HARD/FIX_REQUIRED.
- Live dry-run: 70 opportunities → 4 INFO/READY, 66 RESEARCH, 0 HARD, 0 unknown; current root reasons are 28 geometry-not-entryable, 18 thesis-invalidated, 16 Phase3-geometry-incomplete, 4 pre-activation.
- Validation: taxonomy 7/7 PASS; sidecar 3/3 PASS; presentation 24/24 PASS; compile/JS/static/live dry-run PASS.
- No Canonical READY, Signal Dev, BE, Telegram, or live-order mutation.
- Production cutover **PASS** at exact SHA `01ab5a0d9ebc25314529c5b3b2e4d58c26fcf6fa`; taxonomy state accepted, canonical presentation switched atomically, UI FRESH, `canonical_gate_bypassed=false`, BE remains off.

## 2026-09-23 — Phase 9E semantic explainability

- Added Indonesian `Arti Istilah` glossary for Unified BS / Signal Dev monitor terminology.
- Added exact-`opportunity_id` causal blocker explainability across P3–P8.
- Candidate Detail now shows root blocker, phase-coded blocker chain, and raw provenance codes.
- Added `*R` research-only marker for non-READY candidates. It never bypasses Canonical READY.
- Added explicit `canonical_gate_bypassed=false` invariant to the presentation projection.
- Missing/stale optional phase evidence is surfaced as unavailable explainability rather than replaced by stale data.
- Validation: presentation tests 24/24 PASS, Python compile PASS, JavaScript syntax PASS, semantic static contract PASS.
- Presentation-only: no BS decision, Canonical READY, Signal Dev lifecycle, BE, or live-order mutation.
- Production cutover **PASS** at exact SHA `719e1ced7ae78f22510db52eeef0297facf8adda`; canonical UI is FRESH, blocker explainability is live, `canonical_gate_bypassed=false`, and BE remains off.

## 2026-09-23 — Phase 9E.0 Telegram legacy cleanup

- Retired `Deteksi Awal` and `Pemantauan Awal` public-delivery routes fail-closed in source.
- Added controlled clean-slate Signal Dev topic migration tool with admin-permission preflight, archive, atomic route switch, legacy-topic deletion, and receipt evidence.
- Existing Telegram history is archived locally before topic cleanup; tokens are never logged or written to Git.
- Canonical Signal Dev remains explicit-topic-only with General fallback forbidden.
- Related validation: 24/24 PASS plus Python compile PASS.
- No BS decision, Canonical READY, Signal Dev lifecycle, BE, or live-order change.
- First root cutover attempt failed safely before Telegram mutation because the Pemantauan Awal thread ID was absent from env; the Signal Dev timer was restored automatically. Hotfix now infers the latest actual HM_EARLY_WATCH thread from `paper/telegram_delivery_v4.json` when env is absent.\n- Second root retry also failed safely before Telegram mutation because the cleanup omitted the runtime root `.env` used by the canonical Signal Dev bootstrap. Hotfix now uses the exact canonical env order and performs credential/admin preflight before pausing Signal Dev. Validation: 6/6 PASS + compile + shell syntax PASS.\n- Production cleanup **PASS**: Deteksi Awal, Pemantauan Awal, and the old Signal Dev topic were deleted; a new explicit Signal Dev topic was created and the first canonical cycle passed. BE remained off.

## 2026-09-23 — Phase 9D canonical UI density polish

- **Deployment PASS:** `PASS_PHASE9D_UI_DENSITY_CUTOVER`.
- Deployed exact SHA `99de310e45e9dae907c5614098f86e3882db887e`; production release symlink now points to that immutable release.
- Reduced desktop typography, padding, controls, metrics, and table density to approximate the useful information density seen at browser zoom ~90% without using CSS `zoom`.
- Fixed Candidate Detail CSS namespace collision with Signal Performance; candidate detail now uses a deterministic 7-column × 3-row wide-desktop grid instead of an uneven auto-fit layout.
- Regrouped Candidate Detail fields into identity/decision, rotation/market, and structure/score rows for faster scanning.
- Scoped performance trade-detail grid styles to `.trade-detail-panel`.
- Bumped static cache keys to `9d2`.
- Production acceptance: staging blob parity 9/9 PASS, read-only preflight PASS, HTTP density acceptance PASS, runtime source parity PASS, systemd drop-in parity PASS.
- Canonical UI remains `FRESH`; legacy static runtime route remains HTTP 404.
- Presentation-only: no adapter/API, BS decision, READY, Signal Dev lifecycle, BE, or live-order change; BE enabled timers remain 0.
- Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE9D_UI_DENSITY-20260923T001234Z/deploy.receipt.txt`.

## 2026-09-23 — Phase 9D Presentation UI migration

```text
FINAL_STATUS                    = PASS_PHASE9D_PRESENTATION_UI_CUTOVER
IMPLEMENTATION_PR               = 230
REVIEWED_DEPLOY_SHA             = d042109fd2078c73b5b985c3ab003bf26088cfba
IMPLEMENTATION_MERGE_SHA        = 631d3f41ff55228913d5b71032ac8ace8928a90c
PRESENTATION_OWNER              = SPOT_V4_CANONICAL_PRESENTATION_V1
SOURCE                          = UNIFIED_BS + CANONICAL_SIGNAL_DEV_PAPER
TRADING_DECISION_CHANGE         = NO
BE_CONSUMER_CONNECTED           = NO
LIVE_ORDER_CHANGE               = NO
TESTS                           = 22/22 PASS
HTTP_CANONICAL_ACCEPTANCE       = PASS
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_DROPIN_PARITY           = PASS
```

The Fresh Rotation web surface now consumes canonical Unified BS and Signal Dev/PAPER output. It fails closed on stale or inconsistent source data and has no legacy static snapshot fallback. Production cutover completed at receipt `SPOT_V4_PHASE9D_UI-20260922T232936Z`; the legacy static runtime route returns HTTP 404 and the BS/BE scheduler boundary remained unchanged.

## 2026-09-23 — Phase 9C Unified BS runtime consolidation candidate

- Fresh Rotation scanner source is now owned inside `bottrade-spot`; runtime dependency on the separate Market Intelligence worktree is removed.
- Fresh Rotation scanner blob remains byte-identical to the frozen V1.2 implementation: `4ca127deb4e17307d1e654dd301bbd9fbbd2b958`.
- Pure-BS native discovery and Fresh Rotation are ordered under one Unified BS scheduler before Unified Opportunity.
- New runtime owner is `spot-v4-unified-bs-v1.timer/service`; standalone Fresh Rotation and legacy Fresh Rotation Signal Dev timers are scheduled for retirement at deployment.
- Phase 9B Canonical READY → Signal Dev PAPER contract is preserved; explicit Telegram topic/thread remains mandatory and General fallback remains forbidden.
- BE remains disconnected and live-order behavior remains unchanged.
- Deployment and natural-cycle acceptance are still pending.

## 2026-09-22 — First natural Unified BS READY after the Phase 8D cutover

- `ZBTUSDT` produced the first post-cutover `CANONICAL_READY` under `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`.
- Signal ID: `BSP-fe8458a3385d422557aea4b4`; generation: `UG-ee391a4e4b99cc8c3594`.
- The immutable plan hash is `ee2df3c2a634ef48f3395d8b74098ef14b01f506e8fd13bae5e9db76894193b0`.
- Exactly one READY event was emitted and later evaluation preserved the same plan without a repeated event.
- Paper, Telegram and BE consumers remain disconnected.

## 2026-09-22 — Phase 8D Unified BS READY authority cutover PASS

- Canonical READY authority moved atomically at `2026-09-22T16:19:30Z` from `V4_RC1_PAPER_READY_OWNER` to `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`.
- Final pre-cutover synchronization preserved all pre-existing Unified BS candidates as pending; no retroactive READY was emitted.
- Natural Unified BS scheduler passed after cutover and retained the new owner.
- Natural legacy root cycle reported `legacy_ready_owner_superseded=true` and `v4_paper_canonical_ready_owner=false`.
- Runtime Git parity passed 7/7 and relevant regression passed 180/180.
- Unified READY feed remains isolated from Paper, Telegram, UI, BE, and live orders.
- Phase 8A–8D are now complete. Consumer/presentation cutover remains the next phase.

## 2026-09-22 — Phase 8D atomic Unified BS READY authority cutover candidate

- Added a shared READY-authority contract used by both the legacy V4 RC1 owner and Unified BS owner.
- Missing/invalid authority state keeps the legacy owner active; one atomic activation switches post-cutover READY authority to Unified BS.
- Pre-cutover Unified candidates cannot be retroactively promoted.
- New Unified READY plans are immutable and append-only in a dedicated registry/feed.
- Legacy post-cutover READY rows become non-actionable diagnostics and cannot enter the legacy paper freeze or READY Telegram path.
- Lane/Strategy/Profile remain explicit null while unpromoted; research cannot fill canonical fields.
- Phase 8D does not connect the new feed to Paper, Telegram, BE or live orders.

## 2026-09-22 — Phase 8C natural complete-plan acceptance PASS

- Research-sector annotation-only policy deployed from PR #220 / SHA d5aa66896ed8a53aad5f8e060fe717182b9532f4.
- Runtime parity PASS 4/4; relevant Phase 1–8 regression 128/128 PASS.
- Natural cycle produced Phase6 QUALIFIED, Phase7 complete plans and Phase8 plan candidates.
- ZBTUSDT exact generation remained stable on the next natural cycle with unchanged plan_hash and decision_at.
- PHASE8C=PASS; READY/Paper/Telegram/BE/LIVE remain unchanged.
- Next gate: Phase 8D canonical READY authority cutover.

## 2026-09-22 — Research sectors become annotation-only until promotion

- Phase 6 no longer waits on missing/unverified Strategy Matrix or profile research.
- Lane-specific research risk caps no longer gate qualification.
- The current 4H-high room proxy remains telemetry only; it cannot block qualification until an explicit room-sector promotion.
- Phase 7 ignores unpromoted research structural targets / exit policies and keeps the fail-closed FULL_TP1_V1 plan.
- Core TP1 remains at least max(4%, 2R) and Binance PRICE_FILTER.tickSize normalization remains required.
- Symbol-only joins, future/outcome evidence and retrospective backfill remain forbidden.
- READY/Paper/Telegram/BE/LIVE remain unchanged.

## 2026-09-22 — Phase 8 prerequisite retention deployed

- Exact implementation d31df16c934e8ecd2e5cd06918c4db4de1aa2fe3 deployed from PR #219; PR remains open.
- Runtime parity PASS; natural scheduler schema 1.1.0, exit 0; 7 identities retained.
- Phase 8C still waiting for a natural complete plan.
- See docs/releases/SPOT_V4_PHASE8_EVIDENCE_RETENTION_DEPLOYMENT_20260922.md.

## 2026-09-22 — Phase 8 prerequisite: persist frozen qualification identity

- Preserve first verified exact-generation identity across WAIT_RETEST and temporary data failures.
- Binding mismatches remain fail-closed across repeated cycles.
- Add bounded research-only frozen_identities state (schema 1.1.0); no historical backfill.
- Evidence tests 20/20; Phase 1–8 targeted regression 126/126 PASS.
- Phase 8C remains pending natural complete-plan acceptance; canonical READY unchanged.

## 2026-09-22 — Phase 6 evidence generation-identity freeze hardening

- Frozen lane/strategy/profile identity after the first verified exact-generation evidence.
- Dynamic room and market-context gates continue to refresh without rewriting generation identity.
- Strict frozen binding uses opportunity_id + generation_id + entry_policy_id + symbol + side.
- Binding mismatch fails closed; no symbol-only fallback.
- Post-hardening Phase 1–8 regression: 116/116 PASS.

## 2026-09-22 — Phase 6 exact-generation qualification evidence producer

- Added `SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1` producer for the evidence path already consumed by Phase 6.
- Evidence is bound by exact `opportunity_id + generation_id + market_context_id`; symbol-only joins remain forbidden.
- Strategy/profile hypotheses are recomputed from closed Spot candles bounded by Phase-2 `market_data_as_of`.
- Eleven causal-complete Strategy Matrix cells are research-reviewable; the three under-specified reversal cells remain fail-closed.
- Room uses source-neutral current 4h-high distance; research lane risk caps are FAST 2.5%, MEDIUM 3.5%, SWING 5.0%.
- The existing scheduler now runs the evidence producer after Phase 5 and before Phase 6; no new timer/service.
- No READY, Paper, Telegram, BE, or live-order authority is added.

## 2026-09-22 — Phase 8A/8B Canonical BS Plan pending assembler

- Added `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` in `CANONICAL_PENDING` mode.
- Assembles exact-generation Phase 1/2/6/7 evidence into an immutable-shaped BS plan candidate.
- Excludes raw Phase-1 source payloads from decision plans to avoid post-discovery outcome leakage.
- Adds no-retroactive activation freeze and stable repeat-cycle candidate freeze.
- Chains Phase 8 after Phase 7 on the existing Strategy Matrix scheduler; no new timer/service.
- Explicitly preserves the legacy V4 READY owner. READY/Paper/Telegram/BE/LIVE mutations remain disabled.
- Phase 8D authority cutover remains blocked pending natural Phase 8C acceptance and separate cross-sector promotion.

## 2026-09-22 — Telegram lossless READY public-episode gate V1 deployed

## 2026-09-22 — Phase 7 exchangeInfo fail-closed hardening

- Hardens `SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1` so a temporary Binance Spot `exchangeInfo` failure cannot crash the Phase 7 sidecar.
- On exchange metadata failure, Phase 7 now records `exchange_info_status=DEGRADED_FAIL_CLOSED`, supplies no synthetic tick size, and qualified rows remain `WAIT_TARGET_EXECUTABILITY_METADATA`.
- No target is created on an unknown price grid and no READY/Paper/Telegram/BE/Live authority changes.
- Adds a dedicated runner regression for the outage path.


## 2026-09-22 — Phase 7 Final Target / Exit Plan Research V1

- Added `SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1` after Phase 6 on the existing Strategy Matrix scheduler.
- Phase 7 preserves exact opportunity/generation identity and freezes pre-activation qualified generations to prevent retroactive target planning.
- TP1 uses `max(4%, 2R)` from the qualified entry and frozen structural invalidation, then rounds upward to Binance Spot `PRICE_FILTER.tickSize` so the lower-bound contract is preserved.
- Target count is dynamic 1..10 with lane caps (FAST 3, MEDIUM 5, SWING 10); later structural targets require exact-generation causal evidence.
- Exit management fails closed to `FULL_TP1_V1` unless exact causal policy evidence exists; the unvalidated 5M-vs-1H advanced runner router remains explicitly deferred.
- No canonical READY, Paper, Telegram, BE, or Live mutation; Phase 8 remains the canonical BS Plan/READY boundary.


- Fixed duplicate Signal Entry publication across the RC1.1 lossless READY queue and Public Episode V3 lifecycle ownership.
- RENDERUSDT duplicate `V4R1-0f8478b136c3c8f4af` / message `17820` was removed once; canonical owner `BS#400477` / message `17805` was preserved.
- Implementation merged in PR #191 at `6024dbba11c0dd318dd9a60f6df44b3fbf421e20`; controlled runtime deploy used exact current-main SHA `962869aa689ead51ae088e58345eb272f0d9f8c8`.
- Fix/deploy target blob parity PASS and runtime SHA256 parity PASS; no service restart.
- Regression: targeted 12/12 PASS; full repository 1664/1664 PASS.
- Post-deploy natural cycles at `02:53:48Z` and `02:54:50Z` completed with `error_count=0`, `duplicate_ready=0`, and `tp_update_new_message=0`; timer remained active.
- No natural collision occurred during closeout, so live health is established while collision suppression remains proven by deterministic regression.
- Strategy, qualification, READY, Entry, SL, TP, paper settlement, BE and LIVE-order semantics are unchanged.
- Closeout: `docs/releases/TELEGRAM_LOSSLESS_READY_PUBLIC_EPISODE_GATE_V1_RUNTIME_CLOSEOUT.md`.

## 2026-09-21 — Telegram BF-style V2.2 runtime closeout

- Final runtime source matches Git SHA `6b0399d4d662ba333334bfdad0e8a2af655b15bc`.
- READY presentation now follows Bottrade Futures style: HTML code-formatted Entry/SL/targets and no inline copy keyboard on new cards.
- Existing V2.1 keyboards are explicitly cleared on the next material Lifecycle V3.2 edit.
- Live Telegram acceptance recorded `BS#400429` / `MASKUSDT` / message `16916`.
- Registry/lock ownership is normalized; natural Multi-Strategy cycles report `error_count=0`; timer is active.
- Regression: 45/45 targeted and 1636/1636 full repository PASS.
- Strategy, entry, target, READY, P3, BE and live-order semantics are unchanged.

## 2026-09-21 — Telegram V2.1 / Public ID V1 deployment closeout

- Deployed Telegram Presentation V2.1, Lifecycle V3.1, Public Signal ID V1 and Signal Performance Report V1.2.
- Final runtime parity matches Git SHA f7542e58cf8d6c9763977fef37e6337a47ed0180.
- Production registry contains 422 canonical-to-public assignments; next ID is BS#400423.
- Live Telegram send/edit API accepted short IDs and copy_text keyboards. ARUSDT uses BS#400415 on message 16859; FTTUSDT BS#400418 on 16861; HMSTRUSDT BS#400419 on 16862; SYRUPUSDT migrated in place to BS#400422 on 16831.
- Final Multi-Strategy cycle PASS with error_count 0; nine historical mapped rows without decision snapshots were fail-closed/no-op.
- Daily message 16445 and weekly message 16446 were edited in place to short BS ID ranges; no duplicate report messages were created.
- Multi-Strategy and Report timers are active; total Spot timer topology remains 12.
- Strategy, Entry, READY, target policy, report math, P3, BE and live-order semantics are unchanged.

## 2026-09-21 — Public ID V1 legacy snapshot and bootstrap ownership hotfix

- Legacy mapped Telegram cards that lack an SOP decision snapshot now fail closed as NOOP_LEGACY_DECISION_SNAPSHOT_UNAVAILABLE instead of failing the entire Multi-Strategy cycle.
- New V3.1 cards still hard-fail if their required decision snapshot is missing.
- Production Public Signal ID bootstrap now requires root so registry/lock ownership matches the root runtime service.
- No strategy, entry, READY, target, report-math, BE, or live-order semantics change.

## 2026-09-21 — Telegram V2.1 short public IDs + copy buttons candidate

- Adds persistent Public Signal ID V1 using BS#NNNNNN, starting at BS#400001.
- Canonical MSP-... IDs remain unchanged in signal state, research, audit, BS -> BE handoff, and logs.
- Adds Telegram inline copy_text buttons for public ID, symbol, Entry, SL, and TP1..TP10.
- Public episode aliases now inherit the public ID of the first-publication owner.
- Adds Signal Performance Report V1.2 public coverage IDs while retaining canonical first/last IDs in JSON.
- Existing public cards are not mass rewritten; old cards migrate only on legitimate lifecycle touch or explicit controlled migration.
- No strategy, entry, target, READY, P3, BE, report-math, or live-order semantics change.

## 2026-09-21 — Signal Performance Report V1.1 deployment closeout

- Deployed exact Git SHA bd42cf0a707334ddd89ad7903a899119f307d36a with runtime source parity PASS.
- Daily report message_id 16445 was edited in place to show Periode 20 Sep 2026 (WIB) and Signal ID MSP-e23c19f42dd97cf4eef55391 → MSP-7796f03ecd5b61f57cd31d26.
- Weekly report message_id 16446 was edited in place to show Periode 14–20 Sep 2026 (WIB) and Signal ID MSP-15ac508ac8e3f71bc11d09f7 → MSP-7796f03ecd5b61f57cd31d26.
- No duplicate report message was sent.
- The one-shot refresh helper was removed after use; the auditable runtime receipt remains.
- Report math, cadence, strategy, READY, target policy, BE and live-order semantics are unchanged.

## 2026-09-21 — Signal Performance Report V1.1 coverage metadata

- Adds WIB reporting-period labels to DAILY/WEEKLY/MONTHLY Telegram reports.
- Adds first and last Signal ID actually included in each report cohort.
- Signal bounds are ordered by decision_at ascending with Signal ID tie-breaker.
- Empty cohorts render an explicit no-signal marker.
- Reporting math, outcome accounting, cadence scheduling, strategy, READY, targets, BE and live-order semantics are unchanged.

## 2026-09-20 — SOP / Telegram / Report deployment closeout

- Deployed exact Git SHA deee836937b8229590930b1ca392e1996b4416a0 with runtime source hash parity PASS.
- Replaced the standalone public Major Mover timer with Signal Performance Report V1 while preserving total Spot timers at 12 and continuing Major Mover research internally with Telegram disabled.
- Natural daily report dispatch PASS: message_id 16046, packet errors 0. Second cycle due_count 0 confirms idempotency.
- Telegram Lifecycle V3 runtime cycle PASS with one-public-episode/one-message active, TP update new-message count 0 and duplicate READY count 0.
- No post-cutover canonical decision existed at closeout, so natural READY/TP same-message evidence remains WAIT_NATURAL_EVENT rather than fabricated.
- Hardened deployment to create the report state directory before systemd report timer activation.
- No strategy, entry, target, READY, P3, BE or live-order semantics changed.

## 2026-09-20 — SOP V1.2 + Telegram Presentation V2 + Report V1 runtime integration candidate

- Reconciles the pre-gate source package onto current main 10978861f2393e688d3ec8ebf1f6a27349fc3156.
- Adds Git-owned Telegram Lifecycle/Public Episode V3 runtime wiring: READY creates/adopts one public entry message; TP/RUNNER/CLOSED/INVALID edit that same message; creation of a second lifecycle update message is forbidden.
- Adds bootstrap no-backfill for pre-cutover public episodes and prevents secondary strategy aliases from rewriting the public owner message.
- Adds one Daily/Weekly/Monthly Signal Performance Report dispatcher with explicit TP outcome / SL-before-TP1 / closed-after-TP accounting.
- Controlled deployment retires the public Major Mover timer but keeps Major Mover internal research running with Telegram disabled; expected Spot timer inventory stays 12 -> 12.
- Latest historical validation is 41/41 packets with zero errors, 36 causal joins, 5 legacy fail-closed, and 41/41 V2 renders.
- Validation on current main: targeted 33/33 PASS; full repository 1621/1621 PASS.
- No strategy, entry, target, READY, P3, BE or live-order semantics change.
- See docs/releases/SPOT_V4_SOP_TELEGRAM_REPORT_RUNTIME_INTEGRATION_V1.md.

## 2026-09-20 — SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1 schema 1.1.1

- Natural runtime closeout PASS at 08:15:15Z: 5 active WATCH episodes, effective fairness budget 5, AXL starvation witness re-observed, runtime hash parity PASS, no service restart or promotion.

- Fixed newest-first starvation in the existing forward-only early-setup observer.
- Added bounded six-symbol fairness burst while preserving the configured 3-symbol baseline.
- Added causal latency decomposition for detection, break, next 5M open and observer materialization.
- Retained research-only/outcome-free semantics; no historical backfill or trading-authority mutation.

## 2026-09-20 — SKL FAST_MOMENTUM entry/invalidation repair diagnostic V1

- Preregistered Track D's single confirmed execution-repair case into a bounded retrospective counterfactual.
- The same detection-bounded FAST geometry (entry 0.00370 / SL 0.00361689 / TP1 0.00390) scores TP1_FIRST if materialized at detection; exact later EPLR remains STOP_FIRST.
- Causal geometry materialization lag was 12.708608 minutes; late EPLR signal arrived 1713.388197 minutes after detection.
- Late entry + early structural stop is rejected ex-ante at 10.250868% risk versus the 3% research cap.
- Diagnostic supports early causal-geometry materialization research only; no canonical Entry/SL/READY/Telegram/BE/LIVE change and no new shadow.
- See `docs/SPOT_V4_SKL_FAST_MOMENTUM_ENTRY_INVALIDATION_REPAIR_V1.md`.

## 2026-09-20 — Planner Refresh origin/chase observability hardening

- Planner Refresh V1.2 now separates source detection move from actual planner-entry chase in its mutable summary.
- Existing immutable `EPLR-*` plan attempts are not rewritten.
- SKL illustrates the defect: source detection move +6.25%, but true planner entry chase from original checkpoint +14.488636% and planner-entry drift from detection +7.754011%.
- Staging replay produced 39/39 byte-identical shared immutable plans and zero mismatches.
- No entry/SL/TP/blocker/P4/READY/Telegram/BE/LIVE change and no new shadow.
- See `docs/SPOT_V4_PLANNER_REFRESH_ORIGIN_OBSERVABILITY_V1.md`.

## 2026-09-20 — Exact EPLR Failure Attribution V1 result

- Track D is complete at a valid partial-maturity boundary.
- 10 planner-admissible EPLR plans classify as 4 winner controls, 1 execution-repair candidate, 4 unresolved STOP rows, and 1 ambiguity.
- SKLUSDT FAST_MOMENTUM is the single `REPAIR_LATE_OR_TIGHT_EXECUTION` row: original frozen TP1 arrived 975 minutes after stop and post-stop MFE reached +39.95%.
- None of the five STOP rows has a completed 48h post-stop window yet, so direction-failure count remains zero.
- No Early Setup V1.1 backfill, classifier promotion, production repair, runtime deploy or new shadow.
- See `docs/SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1.md`.

## 2026-09-20 — Exact EPLR Failure Attribution V1 preregistered

- Track D freezes the 10 pre-outcome planner-admissible `EPLR-*` plans before opening post-stop recovery evidence.
- Reuses existing Entry Timing Forensic V1 policy: 48h post-stop window and +2% partial-recovery floor.
- Historical Early Setup/Profile Forward V1.1 backfill is forbidden; current clean forward V1.1 cohort remains separate.
- No classifier, production repair, READY, Telegram, BE, runtime or LIVE mutation.
- See `docs/SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1.md`.

## 2026-09-20 — Strategy Matrix exact EPLR outcome bridge complete

- Pre-outcome contract was frozen first at `38a7b161954b22451e9a21182acc30238930e0a8`.
- Exact `EPLR-*` settlement coverage is now 37/37 with zero market-fetch errors and no legacy `EPL-*` or detection-movement outcome substitution.
- Frozen observation: 2026-09-20T04:56:18Z; 26 plans have complete 24h horizons and 11 remain younger than 24h.
- Pre-registered planner-admissible cohort: 10 rows → 4 TP1_FIRST / 5 STOP_FIRST / 1 same-5M entry-invalidation ambiguity; 9 decisive, TP1-first 44.44%.
- The other 27 remain diagnostic-only regardless of favorable path because they were blocked/non-reviewable at freeze time.
- Track C closes the outcome-identity gap but authorizes no promotion, runtime change or new shadow.
- See `docs/SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1.md`.

## 2026-09-20 — Strategy Matrix EPLR outcome bridge preregistered

- Track C freezes exact `EPLR-*` planner identity before any market settlement.
- 37/37 planner files and plan hashes match frozen V3.1; 37 unique EPLR identities.
- Entry types: 19 CURRENT_PRICE / 8 PENDING_PULLBACK / 10 PENDING_RETEST.
- Planner-admissible cohort is 10; 27 blocked/non-reviewable plans remain diagnostic-only.
- Settlement is frozen to closed 5M, 24h evidence horizon, pre-fill invalidation, fill-bar exclusion and explicit same-bar ambiguity.
- Detection movement and legacy `EPL-*` outcomes are not accepted as `EPLR-*` lifecycle outcomes.
- No runtime/READY/Telegram/BE/LIVE mutation and no new shadow.
- See `docs/SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1.md`.

## 2026-09-20 — Track B Continuation Character Profile V3 complete

- Preregistration was frozen first at `fd61d180c9f2d725b7bb6dea3717571475d392bf`; V3.2 outcomes were opened only afterward.
- Strict causal/full-plan cohort: 77 rows, split 24 development / 53 holdout.
- Same-window baseline TP1_FIRST: 20.83% development and 19.23% holdout.
- Pre-registered `HTF_SETUP_THEN_LTF_REACCEL` scored 25.00% development (+4.17pp) and 26.92% holdout (+7.69pp); it failed both 65% absolute-rate and +10pp uplift gates.
- No profile passed; no blocker promoted; P3 remains HOLD.
- BOS ordering alone is rejected as a sufficient Continuation entry profile. Next independent evidence must add entry-location/pullback/acceptance/extension geometry before outcome.
- Runtime/READY/Telegram/BE/LIVE are unchanged; no new shadow and no deploy.
- See `docs/SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3.md`.

## 2026-09-20 — Continuation Character Profile Discovery V3 preregistered

- Track B restarts profile discovery from corrected V3.1/V3.2 evidence; the superseded old profile candidate is not reused.
- Outcome-free V3.1 eligibility: 163 generations → 139 full-plan PASS → 77 strict causal-profile rows.
- Chronological split frozen at 2026-09-16T00:00:00Z: 24 development / 53 holdout.
- Only `HTF_SETUP_THEN_LTF_REACCEL` has pre-outcome sample >=10 in both windows: 12 development / 26 holdout.
- Frozen acceptance: >=10 routed and >=8 decisive per window, TP1_FIRST >=65% in both windows, and >=+10pp uplift over the same-window eligible structured Continuation baseline.
- Outcome is not read in preregistration; no runtime/READY/Telegram/BE/LIVE mutation.
- See `docs/SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3.md`.

## 2026-09-20 — Macro Target Tick Ceiling V1 deployed

- PR #152 merged at `80aef864256ddc87399c9ff0414669d1d7ca4a28`.
- Active PAPER runtime module hash matches merged source: `a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0`.
- Natural post-deploy systemd cycle: exit 0 / result success / errors 0 / signal_count 373.
- No service/timer restart, historical rewrite, Continuation change, BE change or LIVE-order change.
- Deployment receipt SHA: `3f9d714af6e9719c0ad3975f3df2ea65b36c2c6665236ebdc91d33eb2749b979`.
- See `docs/SPOT_V4_MACRO_TARGET_TICK_CEILING_V1.md`.

## 2026-09-20 — Macro Target Tick Ceiling V1

- Root cause of V3.2 Macro target defects is fully decomposed: 43 policy-1.0 legacy rows + 3 policy-2.0 transitional rows + 160 policy-2.1 tick-floor rows = 206 defects.
- All 163 current policy-2.1 raw plans satisfy `TP1 >= max(4%,2R)`; generic target floor normalization reduced 160 below the minimum after tick normalization.
- Candidate `TARGET_MINIMUM -> ROUND_CEILING` restores 163/163 current-policy rows while preserving entry 163/163, stop 163/163, and changing TP1 by at most one tick.
- Future Macro signals align to intended `1.2.1-paper`; historical 1.1/1.2 signals remain immutable.
- Continuation, room, risk, anti-chase, BE and LIVE semantics are unchanged.
- Pre-merge validation: 43/43 targeted and 113/113 broad regression PASS.
- See `docs/SPOT_V4_MACRO_TARGET_TICK_CEILING_V1.md`.

## 2026-09-20 — P2 V3.2 Owner-Aware Outcome Join + Failure Decomposition

- V3.1 feature matrix remains immutable; V3.2 joins outcomes only by exact identity.
- 409 owner plans decomposed: 39 GOOD, 230 TARGET_GEOMETRY_DEFECT, 7 ENTRY_GEOMETRY_DEFECT candidates, 133 UNRESOLVED, 0 PROFILE_BLOCKER.
- Exact full-plan lifecycle outcome exists for 372 MSP plans; 37 Strategy Matrix planners remain outcome-scope-limited because no exact `EPLR-*` outcome exists.
- 794/794 frozen detection clusters join Early Entry movement outcome; 694 are complete at 24h and 100 remain WAIT_HORIZON.
- Macro Scalp split: 1.1 = 43/43 target-geometry defect; 1.2 = 163/166 target-geometry defect, 1 GOOD, 2 unresolved.
- Continuation: 38 GOOD, 24 target-geometry defect, 7 entry-geometry candidates, 94 unresolved.
- 13 secondary management-profile candidates require TP1-only followed by later invalidation.
- Next work split: Macro target-geometry reconciliation; Continuation character-profile discovery; exact Strategy Matrix EPLR plan-outcome bridge.
- See `docs/SPOT_V4_P2_V3_2_OWNER_AWARE_OUTCOME_FAILURE_DECOMPOSITION_V1.md`.

## 2026-09-20 — P2 V3.1 Multi-Strategy Point-in-Time Dataset Freeze

- Frozen 957 independent units: 794 `detection_id` clusters + 163 `CONTINUATION_V4` generation clusters.
- Outcome sources are excluded; `fill_price` is excluded because all 372 frozen MSP fills occurred after their decision timestamp.
- Exact Macro Context coverage: 767/794 detections.
- Native causal structure: 85 Strategy Matrix owner signals + 116 Continuation generations.
- P3/P4 planner evidence: 37/37 decision-time full-plan PASS.
- Decision-time plan geometry: Continuation 139/163 PASS, Macro Scalp 3/209 PASS, Matrix planner 37/37 PASS. These are plan-integrity labels, not trading outcomes.
- Restored active Strategy Matrix classifier/runner source to Git using byte-identical runtime/staging files; no runtime file changed and no deploy/restart occurred.
- Next gate: `P2 V3.2 OWNER-AWARE OUTCOME JOIN + WITHIN-OWNER FAILURE DECOMPOSITION`.
- See `docs/SPOT_V4_P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_DATASET_FREEZE_V1.md`.

## 2026-09-20 — Global Signal Inventory + Full-Plan Integrity Audit V1

- P2 V3 scope is expanded from `CONTINUATION_V4` to all current BS signal/evidence owners.
- Canonical MSP ledger: 370 signals = 161 `CONTINUATION_V4` + 209 `MACRO_SCALP_V1`.
- Under the current same-plan entry/SL/TP contract, 167/370 are full-plan PASS and 203 are plan-integrity defect rows.
- Strategy Matrix remains a separate namespace: 14 cells, 791 BUY_ALL registrations, 144 P3/P4 owner routes, 37 row-level planner artifacts, and 5 Final Signal Contract V2 PAPER READY contracts.
- All 37 available P3/P4 planner artifacts and all 5 final Strategy Matrix contracts pass the current full-plan integrity audit.
- Aggregate Strategy Matrix +4% rates remain movement evidence, not trade win rate.
- Cross-layer counts must not be summed as independent opportunities.
- Next gate: `P2 V3.1 MULTI-STRATEGY POINT-IN-TIME FULL-PLAN DATASET FREEZE`.
- See `docs/SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1.md`.

## 2026-09-20 — P2 Target Geometry Correction + Candidate Invalidation V1

- Legal forward cohort: 28 decisive rows, 28/28 replay integrity PASS.
- Candidate V4 had reused baseline TP1 to score later successor entries.
- Corrected successor TP1 is anchored to actual successor entry as `max(4%, 2R)`; planner selection is unchanged.
- Corrected development: 3/6 TP1, 50% positive-control retention.
- Corrected holdout: 0/3 TP1, 0/2 controls retained.
- Corrected forward: 2/5 TP1, 2/3 controls retained.
- Cumulative independent: 2/8 TP1 = 25%; retention 2/5 = 40%.
- P2 candidate is invalidated; P3 and production promotion are prohibited.
- Six independent failures remain `UNRESOLVED`; no blocker/alternate/management profile is promoted.
- See `docs/SPOT_V4_P2_TARGET_GEOMETRY_CORRECTION_AND_INVALIDATION_V1.md`.

- A5.3 natural forward evidence: CELRUSDT CONTINUATION_V4 provided the first post-A5.2 generation-owned snapshot; causal market join 1/1, retrospective/post-decision context reads 0, target parity PASS. A5.3 closes as PASS_NATURAL_FORWARD_EVIDENCE_N1. Pre-gate SOP V1.2/Telegram V2/Report V1 source package is merged at 22f5fafcbb18bad6e5f557fa9e4bfbca6c1c038c but remains NOT DEPLOYED.\n- Pre-gate source package: implement and validate SOP_ANALYSIS_PACKET_V1_2, Telegram Presentation V2 pure single-message formatter, and SIGNAL_PERFORMANCE_REPORT_V1. Regression 24/24 PASS; read-only validation 28/28 MSP packet pairs with 0 errors. Source/contract/test only: no runtime mutation, Telegram send, timer/service change, P2 outcome read, A5.3 backfill, or deployment.\n- A5.2 deployed from merge SHA 176e21f7496b3ab39b3eec7a9ddfb4d7fd3a9444 with exact runtime parity, no restart/timer addition, P2 protected hashes unchanged, legacy Continuation fail-closed, and natural post-deploy cycle success; A5.3 waits for a new natural Continuation sample without backfill.
- A5.2: add source-neutral causal market context keyed by detection_id or generation_id; prospective Continuation captures BTC/USDT.D/relative-strength before immutable decision freeze, and MSP SOP removes retrospective market-context fallback. No strategy/READY/entry/qualification/target/live-order change.
- Natural forward update: 11 prospective MSP decision snapshots now exist (10 MACRO_SCALP_V1, 1 CONTINUATION_V4); all 11 Decision Packets pass entry/invalidation/target price-kind-source parity with zero lifecycle/outcome/P2 reads.
## 2026-09-19 — SOP Analysis Packet V1.1

- Audited all 329 current multi-strategy lifecycle signals before changing the exporter: 181 MACRO_SCALP_V1 and 148 CONTINUATION_V4.
- Adds prospective immutable pre-lifecycle decision snapshots under research/spot_v4_multi_strategy_paper_v1/decisions/ for newly created MSP signals.
- Extends Decision Packet coverage from V4R1-only to V4R1 + MSP while keeping UPDATE_PACKET as the only lifecycle/outcome consumer.
- Normalizes READY provenance with authoritative_ready, ready_source and ready_owner_contract; canonical_ready remains backward-compatible and is null/not-applicable for MSP ownership.
- Preserves exact target kind/source/raw price/return/RR; no TP-level authority inference.
- Macro Scalp snapshots capture exact Early Entry registration, exact Macro Context, decision observer and full causal geometry used by the decision.
- Continuation snapshots capture the exact READY row used by the adapter.
- Historical MSP lifecycle rows are not backfilled; missing pre-lifecycle snapshot fails closed with MSP_DECISION_SNAPSHOT_NOT_FOUND.
- Snapshot errors are analysis-observability errors only and do not block the existing paper signal or Telegram READY flow.
- No new timer/service, no Binance fetch, no strategy/entry/qualification/target/READY-owner/execution policy change, and no P2 read/mutation.
- See docs/releases/SOP_ANALYSIS_PACKET_V1_1.md and SOP_ANALYSIS_PACKET_V1_1_SOURCE_COVERAGE_AUDIT.md.- Deployment closeout: PR #137 merged at `1564d35979abc2191f099f9c9a2a8ead5f7d16f0`; exact runtime blob parity PASS, service restart NO, timer count remains 12.
- Post-deploy natural cycle loaded the V1.1 snapshot model with zero errors; no new MSP signal appeared before closeout, so natural snapshot count is 0 and explicitly non-blocking.
- Exact-runtime smoke confirms V4 compatibility, MSP snapshot-only Decision source, UPDATE/lifecycle separation, target-authority parity and authoritative READY normalization.
- Legacy MINA `MSP-929f5127e3770e2e3999e938` correctly fails closed because it predates immutable MSP decision snapshots; no historical backfill was performed.
- P2 protected hashes remained byte-identical and P2 outcome was not read.

## 2026-09-19 — SOP Analysis Packet V1

- Adds on-demand `SOP_ANALYSIS_PACKET_V1` as a read-only analysis/export interface with no BS decision or exchange-execution authority.
- Separates causal `DECISION_PACKET` from post-decision `UPDATE_PACKET`; Decision Packet reads only canonical READY, exact pre-entry frozen state, point-in-time structure/target intelligence and exact causal macro context when available.
- Decision generation fails closed on outcome/future-field leakage and never reads paper settlements or outcome-bearing multi-strategy lifecycle files.
- UPDATE_PACKET is a separate monitoring namespace for MFE/MAE, TP reached, invalidation/lifecycle and cannot feed the Decision Packet.
- Adds deterministic presentation-only `SOP_10PCT_CANDIDATE` based on fixed `entry_reference`; it does not qualify, reject or mutate the canonical BS signal.
- Optional flow telemetry is never synthesized: unavailable OI/funding/taker/global/top-trader fields remain explicit `null / NOT_AVAILABLE`; no new Binance REST/WebSocket fetch is introduced.
- No systemd timer is added. READY, strategy, profile, entry, qualification, target, canonical Telegram, BE authority and live-order behavior are unchanged.
- Frozen P2 profile-validation artifacts are not inputs and are not read or mutated.
- Unit coverage: 7 tests pass for canonical parity, reproducibility, causal separation, missing-source handling and presentation-only authority.
- See `docs/releases/SOP_ANALYSIS_PACKET_V1.md` and `docs/contracts/SOP_ANALYSIS_PACKET_V1.schema.json`.
- Deployment closeout: PR #135 merged at `4840b458ababd0d34efe13a793d2c60a317bb024`; runtime Git blob parity PASS; no systemd timer was added and Spot timer count remains 12.
- Runtime causal smoke: Decision Packet parity/reproducibility PASS with outcome leakage 0; UPDATE lifecycle smoke proves `can_feed_decision_packet=false`.
- Current READY feed had zero rows at validation, and historical/non-current Decision requests fail closed rather than elevating research/canary state into READY authority.
- P2 protected checksums remained byte-identical; P2 outcome was not read.

## 2026-09-19 — P0 Runtime Component Consolidation V1

- Completed read-only runtime/consumer audit over 21 enabled Spot timers.
- Classified 12 KEEP and 9 RETIRE; no strategy/profile/entry/READY/Telegram semantics were changed.
- Retired in three controlled batches: Rise V1/V2/noise V3.1; old geometry/planner/rearm V1 chain; CQMI V1/V1.1/Never-READY chain.
- All 9 retired timers are disabled/inactive; historical evidence/state/unit files are preserved.
- Enabled Spot timer inventory reduced from 21 to 12, with every remaining timer assigned a current function/consumer.
- Canonical source hashes are byte-identical before/after; runtime component Git provenance PASS.
- Frozen P2 preregistration/profile/holdout hashes are byte-identical; P2 was not evaluated early and remains gated until 2026-09-20T00:00:00Z.
- Runtime safety remains LIVE_TRADING=false and BLOCK_LIVE_ORDER=true.
- Runtime receipt: `research/p0_runtime_component_consolidation_v1/runtime_receipt.json` on the active VPS.
- Final runtime verdict: `PASS_P0_RUNTIME_CONSOLIDATION`.
- See `docs/releases/P0_RUNTIME_COMPONENT_CONSOLIDATION_V1.md`.

## 2026-09-18 — P2.2 Independent Forward Cohort Preregistration V1

- No untouched pre-2026-09-02 `CONTINUATION_V4` cohort exists in the local research archive.
- Next independent cohort is pre-registered for 2026-09-18T00:00Z .. 2026-09-19T00:00Z.
- At preregistration time, 15 matching metadata rows existed and no outcome fields were read.
- Earliest legal evaluation is 2026-09-20T00:00Z after the full 24h horizon.
- Frozen profile, blocker, Candidate V4 reproducer, Manifest Runner V2 and closed-candle guard may not change.
- No new shadow/service is created.
- P2 remains `HOLD_SAMPLE` and P3 remains prohibited.
- See `docs/SPOT_V4_P2_FORWARD_COHORT_PREREGISTRATION_V1.md`.

## 2026-09-18 — Replay Integrity Hardening V1

- Historical replay now separates Binance request `endTime` from replay
  `observed_at` and candle `close_time`.
- Outcome scoring fails closed with `OUTCOME_HORIZON_INCOMPLETE` until the
  full configured horizon has elapsed.
- Research kline access is capped to `observed_at` and discards bars with
  `close_time > observed_at`.
- Candidate V4 planner logic is unchanged; Manifest Runner V2 adds only the
  integrity guard.
- Historical fully elapsed smoke: 102/102 integrity PASS.
- P2 remains `HOLD_SAMPLE`; P3 remains prohibited.
- See `docs/SPOT_V4_REPLAY_INTEGRITY_HARDENING_V1.md`.

## 2026-09-18 — P2 Independent Historical Holdout V1

- Exact Candidate V4 generator provenance was recovered from SentinelX audit and verified against historical bytecode; development plan-selection parity is 99/99.
- Reserved 2026-09-02..06 holdout was opened once with frozen membership: 39 decisive rows (26 STOP_FIRST, 13 TP1_FIRST; 4 canonical exclusions).
- Frozen `CONFIRMED_HL_BOS_CONTINUATION` profile routed 3 rows: AR, NEAR and ZEC; all 3 were TP1_FIRST and both positive controls were retained.
- Pre-registered minimum routed sample is 5, so the result is `HOLD_SAMPLE`, not promotion.
- P3 implementation and production promotion remain prohibited. No strategy/READY/Telegram/paper/live/BE authority mutation.
- See `docs/SPOT_V4_P2_INDEPENDENT_HISTORICAL_HOLDOUT_V1.md`.

## 2026-09-18 — P2 Profile Characterization V2

- Refines `CONFIRMED_HL_BOS_CONTINUATION` with causal, profile-specific
  `POST_PUMP_RETRACE` exclusion.
- Current-contract development result: 6/6 successor TP1, 2/2 positive controls
  retained, 4/4 P1 entry-geometry defects repaired.
- No global blocker, Strategy Matrix, READY, Telegram, paper/live execution, or
  BE authority change.
- P3 implementation remains HOLD pending reproducible archetype generator and
  independent historical holdout.
- See `docs/SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.

## 2026-09-18 — Point-in-Time Profile Characterization V1

- Completes P2 profile characterization over P1 hypotheses using causal event sequences only for profile recognition.
- No profile passes all P3 entry-implementation gates: minimum sample 5, successor TP1 >=80%, positive-control retention >=80%.
- Strongest candidate CONFIRMED_HL_BOS_CONTINUATION reaches 85.71% successor TP1 but only 66.67% positive-control retention; P3 remains HOLD.
- No Strategy Matrix, READY, Telegram, paper/live execution, or BE authority change.
- See `docs/SPOT_V4_POINT_IN_TIME_PROFILE_CHARACTERIZATION_V1.md`.

## 2026-09-18 — Failure Decomposition + Profile Discovery V1

- Adds research-only P1 failure decomposition over the current-contract Spot V4 cohort: 57 `CONTINUATION_V4` + 21 current `MACRO_SCALP_V1` V2 rows.
- Result: 20 `GOOD`, 11 `ENTRY_GEOMETRY_DEFECT`, 12 `ALT_PROFILE`, 35 `UNRESOLVED`, 0 promoted `PROFILE_BLOCKER`; 9 GOOD rows carry secondary management-profile hypotheses.
- Historical outcome is used only to discover research classes; forward/production profile identity remains point-in-time causal only.
- Compressed-stop evidence is explicitly non-blocking by itself. No strategy, READY, Telegram, paper/live execution, or BE authority mutation.
- See `docs/SPOT_V4_FAILURE_DECOMPOSITION_PROFILE_DISCOVERY_V1.md`.

## 2026-09-18 — Crypto-Only Scheduler / Fair Admission Boundary V1

- Adds canonical exact-membership crypto-only filtering to the active RC1 scheduler candidate pool **before ranking/max-60 selection** and to Fair Admission Shadow **before current/fair selection**.
- Historical continuation tracker rows and Fair Admission journal/state are retained; no historical evidence is deleted or rewritten.
- The fix closes the `RDDTBUSDT` integrity failure surfaced by Fair Admission Acceptance Evaluator V1 and blocks all current `EXCLUDED_BASE_ASSETS`, not only RDDTB.
- Ranking formula, 60-symbol budget, fairness-slot formula, Strategy Matrix, room/risk, READY, Telegram, paper/live execution and BE authority are unchanged.
- Read-only live-tracker probe: 62 excluded historical tracker symbols, 0 excluded rows after RC1 filtering, 0 after Fair-pool filtering; crypto controls `ONEUSDT` and `ARBUSDT` remain eligible.
- See `docs/SPOT_V4_CRYPTO_ONLY_SCHEDULER_FAIR_BOUNDARY_V1.md`.

## 2026-09-18 — Fair Admission Acceptance Evaluator V1

- Adds research-only `SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1` over the existing point-in-time Fair Admission shadow and RC1 scheduler ledgers.
- The evaluator is bounded to the first fully clean Crypto-Only V4 autonomous owner cycle (`2026-09-17T02:26:01.912299Z`) and uses the canonical exact-membership `is_excluded_spot_symbol()` classifier.
- It measures same-budget selector parity, fair-vs-current pre-mover coverage, selection lead time, current/watch-rank-2 retention, and projected fair coverage. Outcome fields are evaluation-only and never feed selection.
- Initial dry-run after the crypto-only cut found `RDDTBUSDT` in 68 paired scheduler candidate cycles and in 7 fair-selected cycles; therefore `crypto_only_integrity=FAIL`, `safety_integrity=FAIL`, and promotion remains `HOLD_HUMAN_REVIEW`.
- No scheduler, strategy, READY, Telegram, paper/live execution, or BE authority mutation.
- See `docs/SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1.md`.

## 2026-09-17 — Generation Episode Scheduler Bridge V1.1 Idempotent Reuse Correction

- Fixes a post-deploy acceptance defect in V1: freshness windows (`<=15m` generation trigger, `<=10m` source price) are now enforced **only when a generation is first frozen**.
- Once an exact generation ID has been frozen, later scheduler cycles reuse the original `first_observed_at + detection_price` even after those freshness windows expire.
- This restores the documented invariant: one immutable scheduler identity per generation across later cycles; no fallback to the old 72h lineage identity.
- New/unseen generations remain fail-closed: pre-watermark, stale trigger, stale/missing source price, corrupt state, and symbol/trigger mismatch are still rejected.
- No historical backfill, entry backdating, scheduler ranking/universe change, READY mutation, Telegram mutation, live order change, or BE authority change.
- Regression adds explicit >15m reuse coverage while retaining stale-first-observation rejection.
- See `docs/SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1.md`.

## 2026-09-17 — Generation Episode Scheduler Bridge V1

- Adds forward-only `SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1` to the existing RC1 scheduler ledger; canonical RC1 universe rows, ranking and qualification are not mutated.
- Solves the semantic mismatch where 72h lineage continuity could keep `first_discovered_at` old while a genuinely new V4 generation appeared, causing research Early Entry to terminally `STALE_SUPPRESSED` the new episode.
- A generation episode is eligible only when its natural incremental-generation `trigger_at` is at/after an immutable deployment watermark and is no older than 15 minutes when first observed. No trigger-time backdating is allowed.
- First scheduler observation freezes one `(first_discovered_at, checkpoint_price)` pair per exact `generation_id`; later cycles reuse the frozen pair, preventing duplicate detections. A different generation ID receives a different episode identity.
- Detection price uses the existing fresh continuation `last_price` only when its source observation is after the generation trigger and no older than 10 minutes. Corrupt/mismatched state fails closed to the original lineage identity.
- State/watermark live under `research/spot_v4_generation_episode_scheduler_bridge_v1/`; no root or systemd path mutation is required.
- Fast-Path carries optional generation episode metadata into its own research state without changing the canonical Early Entry detection-key contract.
- Prospective natural dry-run before deployment: ONE/AVA/SAGA were pre-watermark references, MARSCOIN had no generation checkpoint, overlay count = 0.
- Validation: 32/32 focused+related tests PASS; Forward Latency Fast-Path V1.1 selftest 16 assertions PASS.
- No strategy threshold, room/risk, canonical READY, Telegram presentation, paper/live execution, or BE authority change.
- See `docs/SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1.md`.

## 2026-09-17 — RC1 Active Scheduler Source Parity Restore B0

- Restores the exact active runtime `app/scripts/spot_v4_paper_rearm_rc1.py` into tracked `scripts/spot_v4_paper_rearm_rc1.py` before Generation Episode work.
- Runtime/source SHA256 parity is `128f8346c18eaec0bcd8a98f1a32dce5c99118e2dbea2cea86969019262ef6ac` and both files are 936 lines.
- This is source-control recovery only: **no runtime deploy/mutation** is performed because the restored bytes already run in production/paper runtime.
- The recovered source includes existing scheduler-ledger observability (`scheduler_selection_v1.jsonl`, `_capture_scheduler_point_in_time`, and scheduler observability status) that was absent from current Git main.
- Test parity was also restored: RC1 fixtures now expose the already-active `merge_stage_events` dependency and isolated-import expectations use the current V5 monitoring presentation contract.
- Validation: 23/23 related tests PASS; Forward Latency Fast-Path V1.1 selftest 15 assertions PASS.
- No strategy, qualification, room/risk, READY, Telegram presentation behavior, paper/live order, BE authority, service, timer, cron, or VPS mutation.
- See `docs/SPOT_V4_RC1_ACTIVE_SCHEDULER_SOURCE_PARITY_20260917.md`.

## 2026-09-17 — TLM Equal-Time Provenance Tie Fix V1

- Fixes a serializer ownership tie observed on `TLMUSDT`: when a valid 15M setup BOS and the 5M execution BOS share the exact same timestamp, native provenance now prefers `setup_structure` for the top-level first structural BOS.
- Default serializer semantics remain unchanged for all callers that do not opt into tie preference.
- Frozen legacy signals are not rewritten. Entry Plan Quality V1 may resolve only an exact legacy equal-time tie when the stored 15M setup BOS matches the top-level BOS timestamp, level, and confirmation price; any mismatch remains fail-closed.
- TLM replay after the compatibility resolver: `stored_first_bos_tf=5m`, `effective_first_bos_tf=15m`, `integrity=PASS`, `same_generation_action=BASELINE_PLAN_UNCHANGED`.
- No Strategy Matrix, room/risk, READY, Telegram, paper/live execution, or BE authority change.
- See `docs/SPOT_V4_TLM_PROVENANCE_EQUAL_TIME_TIE_FIX_V1.md`.


## 2026-09-17 — Entry Plan Quality Audit V1

- Added research-only `SPOT_V4_ENTRY_PLAN_QUALITY_AUDIT_V1` and scheduler wrapper V1.6.
- Reuses existing P3 provenance and `smc.py`; pinned Planner V1/V1.1 remain untouched.
- Measures BOS-level retest → existing 5M confirmation evidence versus Planner Refresh V1.2 baseline.
- Never proposes/backdates an entry price. `INSIDE_ACTIVE_RESISTANCE` continues to block the current generation.
- Adds immutable deployment-watermark semantics so pre-cutover AUDIO/SYN remain reference-only.
- Initial natural probe: AUDIO and SYN both show `BOS_RETEST_5M_CONFIRMATION` while baseline is `CURRENT_PRICE`; `N=2`, descriptive only.
- Focused tests 7/7 PASS; related planner/P3/P4 regression 23/23 PASS.
- READY/PAPER/LIVE/Telegram/BE authority unchanged.

# Changelog

<!-- SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V4_RESEARCH_CONTINUITY_20260917 -->
## 2026-09-17 — Crypto-Only Universe Gate V4 / Research Continuity

- Catalog maintenance: Binance added bStocks `GPROB` and `RDDTB` on 2026-09-16; exact deny-set increases from 75 to 77 assets.
- Closes a defense-in-depth gap outside V1–V3: frozen Owner Continuity registrations and persisted native signals could remain active in P3/P4 research after a bStock had already disappeared from the current scanner/Strategy Matrix universe.
- Canonical exact-membership `is_excluded_spot_symbol()` now gates native owner registration, frozen-owner continuation, active native-signal union, P3 current/fallback routes, and Fresh Generation Clearance observation.
- Read-only active-artifact probe found 6 excluded frozen registrations (`ARMB`, `CBRSB`, `CRDOB`, `DELLB`, `HIMSB`, `QNTB`) and 26 excluded persisted signal files; the four-blocker clearance reference reduces to crypto-native `SYNUSDT` only.
- Historical registration/signal/evidence JSON remains retained for audit; no strategy, timing, READY, Telegram, BE, or LIVE-order authority changes.
- Pre-merge regression: focused V4 `6 passed`; broader crypto/owner/P3/observer suite `50 passed`.
- Deployment closeout: PR #108 + catalog PR #109 merged, runtime/source parity PASS, natural post-deploy cycle PASS, active excluded leaks zero through P3/P4/audit/fresh/final, LIVE remains hard-blocked.
- See `docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V4_RESEARCH_CONTINUITY.md`.


<!-- SPOT_V4_REARM_POLICY_PARITY_V1_20260916 -->
## 2026-09-16 — Rearm / Requalification Policy Parity V1

- Aligns fresh-generation Rearm and MTF requalification with the current Planner/Promotion room contract.
- Finite resistance distance is observational; the structural room hard block is `INSIDE_ACTIVE_RESISTANCE`.
- Legacy 4% room remains an observability reference only; TP1 2R construction remains intact.
- Old blocked generations remain immutable; fresh generation identity, causal freshness, support/risk/stop/SMC/anti-chase/CVD revalidation remain required.
- Compatibility audit: 371/371 explicit inside-resistance snapshots had room `0.0`; 303/303 legacy room-gate failures outside resistance had positive finite room.
- Validation: focused pytest `24 passed`; broader related pytest `51 passed`; no service/systemd/cron/live-order mutation.
- See `docs/SPOT_V4_REARM_POLICY_PARITY_V1.md`.


## 2026-09-14 — Macro Scalp Qualification + Invalidation V2

- Status: `HOLD / NOT PROMOTED`; `DOC_IMPACT=MATERIAL`.
- Restored the exact active Macro Scalp runtime core/runner provenance into current source control before modifying strategy semantics.
- `MACRO_SCALP_V1` advances to `1.2.0-paper` / `MACRO_SCALP_QUALIFICATION_INVALIDATION_V2`.
- CTSI regression: fail closed when causal 15m setup CHoCH→BOS / serialized structure provenance is incomplete.
- LSK regression: distinguish local execution stop `0.1085548` from 15m BOS thesis anchor `0.1044`; qualification risk is computed from the structural anchor, so a >2% structural-risk CURRENT_PRICE entry is blocked rather than given an artificially tight stop.
- Mature support is fail-closed for Macro Scalp; existing 2% max-risk, dynamic room, anti-chase, Continuation V4 and live-order safety are not relaxed.
- Verification: lifecycle 28/28 PASS; broader related regression 77/77 PASS. Historical LSK/CTSI outcomes are forensic fixtures, not forward performance proof.
- See `docs/SPOT_V4_MACRO_SCALP_QUALIFICATION_INVALIDATION_V2.md`.


## 2026-09-13 — Incremental PAPER Owner MTF Requalification Parity Repair

**Status: HOLD / NOT PROMOTED — MATERIAL PAPER-OWNER REPAIR**

- Forensics on `LSKUSDT` showed the active `FULL_SELECTED_UNIVERSE` incremental PAPER owner continued creating/evaluating fresh generations after the original signal terminal, but bypassed `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` that was already used by the legacy rearm owner.
- Wired the existing MTF ENTRY_CANDIDATE trigger/target-aware geometry bridge into incremental owner generation evaluation before `SPOT_V4_GENERATION_REARM_V2` final gates.
- Added LSK post-terminal regression: new generation may qualify only with fresh generation identity and fresh structural stop; the original `0.1085548` invalidation is not reused.
- Added negative control proving non-room failures such as `SMC_DIRECTION_NOT_CONFIRMED` remain blocking.
- Targeted regression moved from 26/26 baseline PASS to 28/28 PASS after repair.
- `GLOBAL_ROOM_CHANGE=NO`, `RISK_RELAXATION=NO`, `STOP_RELAXATION=NO`, `SMC_RELAXATION=NO`, `ANTI_CHASE_RELAXATION=NO`, `LIVE_ORDER_CHANGE=NO`.
- Source status remains `HOLD / NOT PROMOTED` until exact-SHA frozen-runtime deployment and autonomous PAPER verification complete.

<!-- SPOT_V4_FASTPATH_V131_TERMINAL_JOURNAL_REHYDRATE_20260913 -->
## 2026-09-13 — Fast-Path V1.3.1 Terminal Journal Rehydrate

**Status: SOURCE / PRE-DEPLOY COMPATIBILITY REPAIR — NO STRATEGY OR EXECUTION CHANGE**

- Cross-source forward evidence confirmed V1.3 retry suppression works: IOTX remained processed and did not return to pending after scheduler `source_observed_at` advanced to `2026-09-13T08:20:12.156061Z`.
- The same cycle exposed an audit-state compatibility defect: the unchanged V1.2 Fast-Path runner rewrites `state.json` with its older schema and drops the V1.3 `terminal_consumed` key while durable `terminal_consumed.jsonl` remains intact.
- Added terminal reconciler schema `1.0.1` that validates durable terminal rows and rehydrates missing `terminal_consumed` state after each runner cycle without creating a new terminal decision or duplicate journal row.
- Added regression coverage for runner-style state rewrite -> journal rehydration -> zero duplicate append evidence.
- `LQTYUSDT` with `REGISTRATION_ERROR: NO_TRADE_AT_DETECTION` remains retryable; terminal/retry classification is unchanged.
- Runner, service, timer, activation watermark, Strategy Matrix/P2/P3/P4, READY, Paper, Telegram and LIVE behavior remain unchanged.
- `HISTORICAL_BACKFILL=NO`, `SELECTION_USES_OUTCOME=NO`, `EXECUTION_EFFECT=NONE`, `LIVE_ORDER_CHANGE=NO`.

<!-- SPOT_V4_FASTPATH_V13_TERMINAL_CONSUMED_20260913 -->
## Spot V4 Fast-Path V1.3 — terminal-consumed retry semantics (2026-09-13)

Fast-Path V1.3 adopts the idempotent consumed-detection lifecycle pattern verified in the active `Shingiwoo/bottradefuture` runtime. Deterministic canonical Early Entry outcomes `BOOTSTRAP_SUPPRESSED` and `STALE_SUPPRESSED` are terminal-consumed in Fast-Path research state so later scheduler snapshots do not retrigger the same detection. `REGISTRATION_ERROR`, unknown/missing Early status, and a detection with an existing canonical registration remain retryable/fail-open.

The existing V1.2 coordinator runner, immutable activation watermark `2026-09-12T22:25:50Z`, Strategy Matrix/P2 registry, native 15M CHoCH→BOS provenance rules, P3/P4 policy, READY authority, Paper execution, Telegram behavior, and LIVE block are unchanged. No second timer or strategy shadow is added; reconciliation runs as a second command in the existing Fast-Path oneshot service.

Natural V1.2 evidence before this repair: `IDUSDT / DET-f2f188f9ab0d8d2439af80c2` published with `158.510314s` discovery→scheduler lag, registered canonically, and completed P2/Owner/P3 using the protected-regular-safe shared lock path. The retry-state defect was isolated to `IOTXUSDT / DET-97ee7d027d493bbcf6d47fa6`, whose canonical Early index had already frozen `STALE_SUPPRESSED` but which reappeared when scheduler `observed_at` changed.

Safety: `HISTORICAL_BACKFILL=NO`, `SELECTION_USES_OUTCOME=NO`, `PROMOTION_REGISTRY_MUTATION=NO`, `P3_CAUSAL_RULE_CHANGE=NO`, `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `EXECUTION_EFFECT=NONE`.

## 2026-09-12 — MTF Early-W3 Profile V1

**Status: RESEARCH / SHADOW ONLY — OUTSIDE DETEKSI AWAL CRITICAL PATH**

- Added deterministic 15M-primary / 30M-secondary SPOT_V4_INITIAL_DETECTION_MTF_EARLY_W3_PROFILE_V1 under research/, not the active notifier package.
- 30M context is derived locally from the causal 15M frame; a full 30M bar requires two closed 15M constituents and a one-constituent bucket is explicitly provisional.
- Research progression: early LL/LH structure -> LH reclaim/W1 -> 30M W2/Fib context -> 15M refinement -> W3 candidate.
- Added observational bullish FVG, terminal-demand, 30M Fib overlap, 15M volume and research-only confluence score fields; none is a production threshold.
- BIGTIME/USDT fixture at 2026-09-11T22:17:39.089239Z reproduces 30M Fib 0.500=0.006725, Fib 0.383=0.00677999, 15M/30M EW_W3_CANDIDATE, volume ratio 1.67472, research score 60.
- Historical BIGTIME displayed price 0.00657 is excluded as an entry baseline because it predates the fixed discovery price-time provenance; replay uses immutable detection timestamp plus Binance reconstruction.
- The MTF module is not imported by the active initial-detection notifier or causal snapshot, so DETEKSI AWAL receives zero new HTTP calls and zero MTF CPU dependency.
- AUTHORITY=RESEARCH_SHADOW_ONLY, EXECUTION_EFFECT=NONE, READY_MUTATION=NO, STRATEGY_MUTATION=NO, RISK_MUTATION=NO, ROOM_MUTATION=NO, TELEGRAM_FORMAT_CHANGE=NO, LIVE_ORDER_CHANGE=NO.

## 2026-09-11 — P4 Funnel Observability + Acceptance V1

**Status: RESEARCH OBSERVABILITY / WAIT_SAMPLE / NO READY OR EXECUTION AUTHORITY**

- Added `SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1` as an outcome-blind, read-only observer of the natural P2 → P3 → P4 funnel. It records P2 promotable/blocked, P3 PASS/blocked, P4 eligible/intake/reviewable counts and blocker taxonomy without changing any eligibility rule.
- Added deterministic route identity from `detection_id + signal_id + primary_cell + provenance_sha256` and a time-independent snapshot hash so unchanged scans cannot inflate the forward denominator.
- Added `SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1` with states `WAIT_SAMPLE`, `REVIEW`, `PROMOTION_CANDIDATE`, and `INTEGRITY_FAIL`.
- Frozen descriptive minimum: 10 unique reviewable routes, 5 unique symbols and 10 complete timing pairs. This is not a production-performance threshold; reaching it without a separately approved/versioned promotion policy produces only `REVIEW`.
- `PROMOTION_CANDIDATE` requires an explicit external policy artifact with `approved=true`; `automatic_promotion=false` is invariant.
- Exact Git/scratch source parity passed for the two engines; compile PASS; regression-equivalent 8 assertions PASS; initial live read-only probe PASS.
- Initial live funnel: `P2_ROUTE=2`, `P2_BLOCKED=2`, `P3_PASS=0`, `P4_REVIEWABLE=0`; blocker reasons are `NO_PROMOTION_CANDIDATE_CELL_MATCHED=1` and `MULTIPLE_PROMOTABLE_STRATEGY_FAMILIES=1`. Existing timing evidence has 3 complete pairs; evaluator correctly returns `WAIT_SAMPLE`.
- No P2/P3/P4 threshold relaxation, no cohort/watermark reset, no historical backfill, no outcome-based route selection, no READY/paper/Telegram/Live mutation.
- `DECISION_EFFECT=NONE`, `READY_ALLOWED=false`, `AUTOMATIC_PROMOTION=false`, `PRODUCTION_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-09-11 — SWING Timing Adapter V1

**Status: RESEARCH SHADOW SOURCE / NO READY OR EXECUTION AUTHORITY**

- Added `SPOT_V4_SWING_TIMING_ADAPTER_V1` to close the SWING-specific P4 timing gap without copying FAST/MEDIUM timing semantics into the SWING lane.
- Runtime audit found 51 existing SWING plan attempts and confirmed current native `structure_provenance` carries 5M/15M structural event channels, while point-in-time 1H/4H evidence exists as macro/relative-strength context rather than native 1H/4H CHoCH/BOS events.
- V1 therefore treats 1H/4H strictly as causal context and does not reconstruct or claim HTF structure. It requires native provenance schema `1.1.0`, point-in-time HTF context frozen before detection/decision, native closed 15M CHoCH→BOS, and a native 5M/15M trigger at or after the 15M BOS.
- Integrated the adapter into `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` with exact `detection_id + signal_id + symbol + primary_cell + provenance_sha256` matching. FAST/MEDIUM behavior remains unchanged.
- A SWING timing window still cannot bypass the existing Entry Planner; missing invalidation/target evidence remains fail-closed. P5 Rise Profile remains a separate downstream stage and is not used by this adapter.
- Added bounded WAIT and REJECT states for missing/non-causal signal, provenance, HTF context, 15M structure and trigger evidence; the adapter performs no market fetch, historical reconstruction or outcome-based selection.
- Targeted validation: `23 passed`; current-runtime read-only probe: PASS. Existing P4 cohorts and watermarks were not reset or rewritten.
- `EXECUTION_EFFECT=NONE`, `PRODUCTION_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `COHORT_RESET=NO`, `WATERMARK_RESET=NO`.

## 2026-09-11 — P3 → P4 Shadow Intake V1

**Status: RESEARCH SHADOW INTAKE / NO READY OR EXECUTION AUTHORITY**

- Added `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` as a thin fail-closed bridge from accepted P3 causal-provenance routes into the already-running P4 Entry Planner and Entry Timing shadow evidence.
- P3 Natural Forward Acceptance is already complete; the bridge admits only routes with `PROVENANCE_GATE_PASS_SHADOW`, `p4_shadow_eligible=true`, `p2_promotable=true`, `READY_ALLOWED=false`, and `EXECUTION_EFFECT=NONE`.
- Planner identity is joined by exact `detection_id + primary_cell`; FAST/MEDIUM timing evidence additionally requires exact `signal_id + provenance_sha256` parity.
- Existing timing semantics remain unchanged: 15M structure owner + 5M execution refinement + 1H non-blocking context. The intake layer does not detect CHoCH/BOS or fetch Binance market data.
- SWING remains fail-closed as `P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER`; FAST/MEDIUM timing logic is not silently reused for SWING.
- Existing P4 cohorts and forward watermarks are read-only and are not reset or rewritten.
- Targeted validation: `10 passed`; current-runtime probe: `INTEGRITY=PASS`, `SOURCE_P3_ELIGIBLE=0`, `P4_INTAKE_ACCEPTED=0`, `P4_REVIEWABLE=0`, with the current route correctly `UPSTREAM_BLOCKED`.
- `PRODUCTION_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `COHORT_RESET=NO`, `WATERMARK_RESET=NO`.

## 2026-09-10 — Research Feed V2 consumer traverse ACL

**Status: PRODUCER-SIDE ACCESS HARDENING — NO STRATEGY / READY / ORDER AUTHORITY**

- Preserved `/mnt/spot` as a private producer-owned parent and granted only `u:bottrade-execute:--x` POSIX ACL so the BE service account can traverse to the stable V2 research contract.
- Kept `/mnt/spot/research/contracts` read-only to the consumer; no BE write permission is introduced anywhere under the Spot producer tree.
- Updated the publisher deployment harness to reassert the traverse-only ACL on future deployments and record `CONSUMER_TRAVERSE_ACL=bottrade-execute:--x:/mnt/spot` in deployment evidence.
- Added regression coverage forbidding a global `chmod 0755 /mnt/spot` relaxation.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `FUTURES_CHANGE=NO`.

## 2026-09-10 — Durable Research Signal Feed V2

**Status: SOURCE + FORWARD P4F CANARY PASS — AUTONOMOUS PUBLISHER REVIEWED — NO ORDER AUTHORITY**

- Added producer-owned `SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2` from immutable P4F pre-entry snapshots.
- Added stable `SPOT_V4_RESEARCH_SIGNAL_FEED_V2` publication at `/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json`, decoupled from versioned BS runtime paths.
- Added autonomous BS-owned `spot-v4-research-feed-v2.service` + timer and an exact-SHA deployment harness; publisher code/config are staged under `/mnt/spot/research/publisher` so BE never executes BS code.
- The publisher is network-isolated and order-blind. Its only mutable output is the persistent research contract directory; changing the active BS runtime path is handled through producer-side `source.env` without changing BE.
- Preserved immutable forward cutover `2026-09-09T05:52:09.803520Z` and deterministic source-signal deduplication.
- Runtime canary found 4 post-cutover signals (`MINAUSDT`, `PUMPUSDT`, `KMNOUSDT`, `SAHARAUSDT`), excluded 152 historical P4F rows, and rejected 0 rows; SAHARA appeared exactly once.
- Contract remains causal/pre-outcome and forbids outcome, highest-TP, MFE, MAE, future-candle and settlement leakage.
- Added explicit producer provenance (`producer_git_sha`, source/adapter versions, `generated_at`, `latest_signal_at`) and atomic publication.
- BOTTRADE-EXECUTE is a read-only contract consumer; it must not parse P4F internals or execute BS exporter code.
- Future incompatible changes require a new major contract with dual-publish and staged consumer migration before retirement of V2.
- `EXECUTION_EFFECT=NONE`, `CANONICAL_READY_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `FUTURES_CHANGE=NO`.

## 2026-09-10 — Strategy Matrix Promotion Registry + Arbitrator V1

**Status: DEPLOYED RESEARCH OBSERVER — NO READY / EXECUTION AUTHORITY**

- Added `SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1` over the existing Strategy Matrix shadow evidence stream.
- Froze four reviewed cells as downstream shadow `PROMOTION_CANDIDATE` metadata only: `FAST_MOMENTUM`, `MEDIUM_MOMENTUM`, `MEDIUM_TREND_FOLLOWING`, and `SWING_MOMENTUM`.
- Added conservative, outcome-blind arbitration. Unknown cells, multiple promotable strategy families, and same-family multi-lane conflicts fail closed instead of inventing ownership.
- The natural `TFUELUSDT` runtime case matched `FAST_MOMENTUM + MEDIUM_MOMENTUM` and correctly produced `LANE_CONFLICT_SHADOW`, `primary_cell=null`, `promotable=false`.
- Exact Git/runtime observer blob parity passed at `3c6dfd48bd572dabdd86680ef481b2ce0a685bc8`; runtime SHA-256 is `f89f361f6617e96ada90d2b410b3554c4e0e5882247aac8686ca96b7eefac5f0`.
- Installed an autonomous five-minute observer with `flock` collision protection and retained deployment receipt `deploy.receipt.20260910T090836Z.txt` under the research runtime directory.
- P3 Causal Provenance Gate remains mandatory before P4 15M/1H Entry Timing + Entry Planner; P4–P8 remain shadow/qualification stages before any P9 partial production cutover.
- `EXECUTION_EFFECT=NONE`, `READY_ALLOWED=false`, `PRODUCTION_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `READY_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `OUTCOME_USED_FOR_ARBITRATION=NO`.

## 2026-09-09 — Telegram Monitoring Context V5

**Status: ACTIVE PRESENTATION CANDIDATE — DEPLOY AFTER REGRESSION / DOC / EXACT-SHA GATES**

- Added `SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5` as a presentation-only successor for `🚀 PEMANTAUAN AWAL`.
- Added explicit detection timestamp in WIB alongside immutable detection/checkpoint price; Telegram delivery time is no longer ambiguous with market detection time.
- Added latest observation timestamp, opportunity age, current price and move since checkpoint.
- Added presentation lifecycle plus optional lane/strategy/profile fields when causally present.
- Added optional CHoCH/BOS/entry-trigger timeframe and timestamp rendering from stage-event/`structure_provenance` evidence only.
- Missing causal structure now renders `Struktur causal: BELUM TERSEDIA`; the formatter must not synthesize CHoCH/BOS from generic structure scores.
- Added compact human-readable waiting reason and explicit `Pemantauan, bukan signal entry` warning.
- Preserved `🔥 SIAP ENTRY` through the existing canonical READY formatter; entry zone, SL/invalidation, TP ladder, risk, R:R and trigger ownership are unchanged.
- Preserved one editable message per coin/topic/episode, delivery deduplication, debounce and delivery history.
- Added targeted regression coverage for detection time/age, missing-structure fail-closed behavior, causal structure rendering and presentation contract versioning.
- Synchronized `README.md`, `RELEASE_MANIFEST.md`, `docs/ARCHITECTURE.md`, `docs/SPOT_V4_0_0_UPGRADE_PLAN.md` and `docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`.
- `DOC_IMPACT=MATERIAL`, `STRATEGY_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `COHORT_RESET=NO`, `RISK_CHANGE=NO`, `ROOM_CHANGE=NO`, `SMC_CHANGE=NO`, `ANTI_CHASE_CHANGE=NO`, `PAPER_SETTLEMENT_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-08-19 — Promotion Bottleneck Forensic V3

**Status: ACTIVE SHADOW / RESEARCH — FORENSIC ONLY / NO STRATEGY CHANGE**

- Added `SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3` to test two narrow post-admission hypotheses without changing the active strategy: dynamic higher-low recomputation during persistent acceptance and exact final-trigger component attribution.
- Source review confirmed the current persistent-acceptance search freezes `structural_pullback` from the original generation's higher-low evidence for the entire acceptance window, while `_generation_at_acceptance()` later recomputes the higher-low at the accepted timestamp.
- The H1 comparator recomputes higher-low evidence on every closed 5M candle, respects the next-generation boundary and acceptance window, preserves EMA13 hold/opposing-volume requirements, then reruns the unchanged room/risk/support/SMC/anti-chase generation evaluator.
- The H2 audit decomposes `trigger_valid` into higher-low, persistent acceptance, configured volume acceleration and local chase, and records stored-vs-recomputed formula parity for TUT-like `TRIGGER_CONFIRMATION_REQUIRED` cases.
- Frozen research scope: primary false negatives `TUT/RED/LA/XAI`, mixed controls `ACE/EDEN/GPS`, room control `ONG`, and late-ready control `OPN`; overlapping tracker observations are deduplicated to symbol anchors rather than treated as independent opportunities.
- Added regression coverage for dynamic-HL rescue, no-lookahead next-generation boundary, rejection of explicitly pre-trigger pivots, volume-only/chase-only trigger attribution, inclusive before-+4% timing, and overlapping-observation deduplication.
- Added domain documentation in `docs/SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md`.
- VPS replay/test evidence is still required before any causal or promotion conclusion; software implementation alone is not strategy evidence.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`, `THRESHOLD_CHANGE=NO`.

## 2026-08-17 — Fair admission scheduler shadow V1

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` after Admission Latency Forensic V1 showed material pre-evaluation delay on large movers while room/risk/SMC/trigger thresholds remained unchanged.
- Source review confirmed RC1.1 formally admits every recent V4 discovery before the max-symbol slice but ranks legacy ARMED/WATCH stage ahead of movement; under a 60-symbol cap this can become a de-facto admission dependency during universe pressure.
- The shadow compares current top-60 selection against a same-budget fair selector with no additional Binance market-data calls and no READY creation.
- Fair-slot count is adaptive: `ceil(active_pool_count * cadence / target_coverage_minutes)`; remaining slots retain current RC1 priority ordering.
- Initial forward coverage target is 75 minutes, derived from the Admission Latency Forensic V1 >=20% mover episode p25 discovery-to-+4% time (`75.1056m`); this is a scheduler research target, not a trading threshold.
- At the observed pressure point of about 474 active unique symbols, the formula yields 32 fair slots and 28 priority slots while preserving the existing 60-symbol total budget.
- Research state/journal default to `/mnt/spot/ext/replay`; active runtime `paper/` state, Telegram, settlement, canonical READY and live-order safety are untouched.
- Added regression coverage for current watch-rank dominance, all-recent-discovery pool eligibility, 474/60/5/75 fair-slot math, no-duplicate same-budget selection, never-selected fairness, and zero execution effect.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-17 — THETA holdout and execution failure taxonomy V1

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1` after Direction Quality V1 validated cleanly but found no useful pre-READY discriminator beyond one of four direction failures.
- Freezes the validated Direction Quality V1 discovery contract and exact five zero-winner-false-reject rules, then evaluates newly matured THETA as a true holdout without refitting candidate rules.
- Adds a fail-closed execution taxonomy for exactly six original `REPAIR_LATE_OR_TIGHT_EXECUTION` rows plus the three mature partial-recovery rows SYN, MITO and SNDKB by exact signal ID.
- Records pre-READY EMA13 hold timing, entry-improvement diagnostics, baseline entry/SL/TP1, R:R, structure-anchor age, post-stop MFE, and stop-to-original-TP1 delay while making no causal claim.
- Does not resurrect fast-entry policy, does not promote stop widening/full-plan geometry, does not treat partial recovery as a win, and does not reconstruct unavailable microstructure history.
- Added regression coverage for frozen-rule integrity, THETA no-refit holdout semantics, 6+3 cohort accounting, timing attribution, partial-recovery separation and no-causal-geometry claims.
- Added domain documentation in `docs/SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1.md`.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-17 — READY direction-quality forensic V1

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1` after full-plan R2 proved that geometry repair is not discriminative enough: SNDK can convert to `TP1_FIRST` while PLUME still passes the same full-plan gates and remains `STOP_FIRST`.
- Froze the primary discovery cohort to the reconciled 10 `KEEP_RC1_WINNER_PATH` controls and 4 `DIRECTION_FAILURE_CANDIDATE` controls; cohort drift fails closed by default.
- Added pre-READY closed-candle quality features on 5M/15M/1H/4H, same-generation blocker-transition evidence, and explicit no-hindsight provenance.
- Added transparent single-flag and pair-conjunction audits that report direction failures rejected versus winner false rejections; candidate rules remain research-only and prefer `winner_false_rejected=0`.
- Historical order-book/trade-flow/microstructure evidence is not reconstructed when exact data is unavailable.
- Added regression coverage for frozen cohort integrity, closed-candle cutoff, EMA/volume/HL primitives, GENIUS-like blocker clearing, fresh-structure differentiation, feature counts, and candidate-rule winner preservation.
- Added domain documentation in `docs/SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1.md`.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-17 — Generation-anchored full-plan recompute R2

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2` after RR-corrected R1 proved that stop widening while preserving the old TP1 makes both observed compressed controls fail the existing `RR >= 2.0` contract.
- Recomputes the complete point-in-time plan for compressed candidates only: same-generation structural stop, `max(4%, 2R)` TP1 floor, existing mode TP cap, nearest-resistance target-room fit, existing risk cap, SMC direction, closed-frame freshness, and anti-chase.
- Added an explicit target-room gate so generic `room >= 4%` cannot admit a recomputed target that actually needs more room than the nearest active resistance provides.
- Historical live-book/exchange status is not reconstructed; same-timestamp market-guard provenance is inherited only from the frozen RC1 READY and remains marked non-exact for live-book replay.
- Non-compressed RC1 winners and ROBO-like valid structural stop + rearm cases are not rewritten.
- Added regression coverage for open-room pass, target-room fail-closed behavior, boundary equality, existing-failure preservation, explicit mode provenance, and incomplete input handling.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

## 2026-08-17 — Anchored invalidation RR fail-closed R1

**Status: ACTIVE SHADOW / RESEARCH — NO STRATEGY CHANGE**

- Added `SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1` after validation exposed a contract inconsistency in V1: anchored stop widening preserved the old TP1 and enforced risk cap, but did not fail closed when resulting `RR_TP1` fell below the existing canonical minimum `2.0`.
- The V1 structural diagnosis remains useful: SNDK is a compressed-stop candidate; ROBO is a valid structural stop followed by fresh generation/rearm.
- V1's apparent SNDK repair had `RR_TP1=1.649566`; the PLUME negative compressed control had `RR_TP1=1.554913`. Both are below canonical RR and therefore cannot be considered canonical-valid READY counterfactuals.
- R1 preserves V1 point-in-time same-generation support selection and lifecycle separation, but adds `REWARD_RISK_BELOW_MIN` / `REWARD_RISK_UNAVAILABLE` fail-closed eligibility before ordered replay.
- R1 preserves baseline entry and baseline canonical TP1; it does not silently move TP1 or relax RR to rescue a historical stop.
- Added targeted tests covering SNDK-like and PLUME-like RR failure, RR-valid controls, existing risk-cap preservation, separate model/schema versioning, and wrapper patch ownership.
- RC2 PAPER cutover remains `NOT PREPARED`; if R1 confirms the RR block, the next permitted research is full point-in-time target/room/plan recomputation, not blind stop widening.
- `EXECUTION_EFFECT=NONE`, `STRATEGY_CHANGE=NO`, `COHORT_RESET=NO`, `LIVE_ORDER_CHANGE=NO`, `PRODUCTION_GATE_CHANGE=NO`.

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
- Preserves RC1 `TP1_FIRST` rows as hard regression controls: any fast policy that takes over an RC1 `TP1_FIRST` and replays as `STOP_FIRST` rejects the candidate policy for successor design.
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
- Wrong-direction rejection remains a separate successor problem and must use point-in-time pre-entry rejection evidence before excluding those cases; hindsight outcome labels are not decision inputs.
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
- Added `docs/DOCUMENTATION_SYNC_POLICY.md`, modeled after the discipline already used in `bottradefuture` and made mandatory for Spot.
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
- Preserved the existing minimum room, risk/stop, SMC/CVD/freshness and anti-chase safety contracts.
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
- Added one-shot and 24–48h shadow acceptance with conversion and outcome tracking.
- Added non-destructive v3.3.27 → v3.3.28 evidence continuity.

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
- Added v3.3.25 local verifier, cohort, ZKC/ZAMA, MITO, and missed-mover harnesses.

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

- Replaced static full-market Main admission with dynamic nearest-rank liquidity admission plus an absolute safety floor.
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

## 2026-09-11 — Stable Research Settlement Feed V1

**Status: PRODUCER-OWNED POST-ENTRY CONTRACT / NO ORDER AUTHORITY**

- Added `SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1`, separate from causal pre-entry Research Feed V2.
- BS alone joins immutable P4F identity to `paper/settlements` and publishes finalized/scored/resolved post-cutover evidence.
- Published identity remains `source_signal_id` + `generation_id`; frozen-source fingerprint mismatch fails closed.
- `TP1_FIRST` maps to `TP1_PLUS` with canonical TP1 reference R; `STOP_FIRST` maps to `STOP_BEFORE_TP1` at `-1R`.
- Stable path: `/mnt/spot/research/contracts/spot_v4_research_settlement_feed_v1.json`.
- The outcome publisher must not mutate `SPOT_V4_RESEARCH_SIGNAL_FEED_V2`.
- `EXECUTION_EFFECT=NONE`, `CANONICAL_EXECUTION_ELIGIBLE=false`, `STRATEGY_CHANGE=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `FUTURES_CHANGE=NO`.

## SPOT V4 Telegram Initial Detection V1 — 2026-09-11

`SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1` adds an auxiliary `🔎 DETEKSI AWAL` observability topic sourced from the immutable forward high-mover tracker. It uses `symbol + episode_id` durable deduplication, first-activation `BOOTSTRAP_NO_BACKFILL`, and at-most-one provider attempt per episode to prevent Telegram spam. It is polled independently by the existing RC1.1 cadence and does not replace or mutate `🚀 PEMANTAUAN AWAL`, canonical `🔥 SIAP ENTRY`, discovery, strategy, risk, room, SMC, anti-chase, settlement, or Live-order policy. Full contract: `docs/SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1.md`.


### INITIAL_DETECTION_ACTIVE_CANARY_HOOK_V1 — 2026-09-11

The live RC1.1 cron enters through `spot_v4_paper_rearm_rc1_1_canary_v1.py`, which calls `RC11.BASE.main()` directly. The initial-detection notifier is therefore invoked explicitly and fail-open from that active wrapper before the existing paper-owner cycle. This is an observability routing correction only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`. Anti-spam remains `BOOTSTRAP_NO_BACKFILL` plus at-most-one provider attempt per `symbol + episode_id`.


### INITIAL_DETECTION_DECIMAL_PRICE_V1 — 2026-09-11

`🔎 DETEKSI AWAL` now renders immutable `checkpoint_price` as plain fixed-point decimal text and never scientific notation. Micro-priced symbols such as PEPE/SHIB therefore display `0.00000334` / `0.0000051` instead of `3.34e-06` / `5.1e-06`. The formatter change is presentation-only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ANTI_SPAM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_LATENCY_STRUCTURE_V1 — 2026-09-12

Initial detection delivery now prioritizes fresh episodes, defaults to 15 sends/cycle, and suppresses never-sent episodes older than 900s instead of emitting hours-late alerts. A separate internal causal 15m snapshot is recorded per `symbol+episode_id` using Binance Spot klines strictly closed before `first_discovered_at`, with existing `screener_v33.smc` owning pivot/CHoCH/BOS semantics. Historical Telegram messages are not backfilled. `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_ELLIOTT_WAVE_PROFILE_V1 — 2026-09-12

Spot V4 initial-detection research snapshots now include a deterministic, research-only Elliott-style state machine over causal closed 15M candles: `EW_PRE_RECLAIM`, `EW_W1_RECLAIM`, `EW_W2_FIB_0383`, `EW_W2_FIB_0500`, `EW_W2_DEEP`, `EW_W3_CANDIDATE`, `EW_INVALID`, and `EW_NO_SETUP`. The model anchors Wave-1 from the latest causal LL through the prior-LH reclaim and measures Wave-2 retracement from that LL to the post-reclaim impulse high. Fib 0.383/0.500 and early-structure profile tags are observability/replay metadata only. `DISCOVERY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ENTRY_PLANNER_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `RISK_CHANGE=NO`, `ROOM_CHANGE=NO`, `TELEGRAM_FORMAT_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1 — 2026-09-12

`DETEKSI AWAL` now uses an immutable price-time pair frozen in the exact first-discovery cycle: `first_discovered_at + first_discovered_price + first_discovered_change_24h_pct`. `checkpoint_price` remains a forward-audit checkpoint fact and is no longer presented as detection-time price. This fixes candle/provenance mismatch without changing discovery, strategy, Entry Planner, READY, risk, room, Telegram routing, or live-order behavior. See `docs/SPOT_V4_INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1.md`.


## 2026-09-12 — SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nAdded research-only Final Signal Contract V1 and Telegram Dry-Run Renderer V1 downstream of natural P4 reviewable evidence. No canonical READY, strategy, paper execution, Telegram send, cohort/watermark, or Live behavior changes. P8 Rise Profile, P12 Final Qualification, and P14 profile-specific exit remain NOT_CANONICAL and are never fabricated.

## 2026-09-12 — MTF Early-W3 Telegram V1

- Promoted the research MTF Early-W3 profile into Telegram **observability only** while forward evidence continues to accumulate.
- The existing canonical `DETEKSI AWAL` notifier runs first; the MTF scanner is launched afterward as a detached, flock-protected child, so canonical detection/READY latency is not increased.
- 15M is primary, 30M is derived locally as secondary context; first eligible states include W1 reclaim, W2 Fib 0.383-0.5, 15M refinement and W3 candidate.
- Pattern alerts reuse the `🔎 DETEKSI AWAL` topic but are explicitly labelled `POLA MTF` and `Belum signal entry`.
- Alert price and timestamp come from the same last closed 15M candle.
- Forward state records progression, MFE/MAE, +4/+8/+12/+20 timing, invalidation and 24h maturity.
- `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `RISK/ROOM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-09-12 — MTF Early-W3 Fast Cadence V1

- Reduced MTF pattern-observer revisit latency without adding work to canonical `DETEKSI AWAL` or READY.
- The existing five-minute paper-owner launch now starts a detached cadence runner that performs up to five target-60-second MTF cycles while holding the same non-blocking observer flock.
- Each cycle prefetches the exact V1-selected universe with a bounded thread pool (`6` workers default, hard cap `8`) and then executes the unchanged V1 state/dedupe/Telegram logic from the in-memory frame cache.
- Scan batch defaults to `100` symbols (current V1 hard cap). With the observed ~153 undiscovered symbols, a complete universe is covered within approximately two target one-minute cycles rather than 10–15 minutes under the old 60-symbol/five-minute schedule.
- Binance Spot klines cost 2 request weight each. A 100-symbol pass uses about 200 request weight, bounded well below the current 6000/minute Spot request-weight limit before other application traffic.
- One-time no-backfill bootstrap, setup identity, six-hour symbol cooldown, synchronized candle price/time, and forward evidence collection are unchanged.
- `CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY=NO`, `READY_DELAY_DEPENDENCY=NO`, `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`.

## MTF Lifecycle Telegram V2 — existing topics only

Spot V4 MTF observability now follows `DETEKSI AWAL -> PEMANTAUAN -> canonical SIAP ENTRY` without creating Telegram topics. DETECTION uses the existing DETEKSI AWAL route; MONITORING and research ENTRY_CANDIDATE use the existing PEMANTAUAN AWAL route; the existing SIAP ENTRY topic remains canonical READY-only. V2 evidence is isolated with `lifecycle_version=MTF_LIFECYCLE_V2` in separate V2 state/journal files. Same-setup destructive regression after W1/W2 is terminal V2 invalidation rather than silently reverting to an earlier stage. No READY, strategy, risk, room, or live-order policy is changed. See `docs/SPOT_V4_MTF_LIFECYCLE_TELEGRAM_V2.md`.


## MTF Lifecycle V2 state metadata persistence fix

V2 explicit model/schema metadata is now preserved by the shared atomic JSON writer; V1 defaults remain unchanged when metadata is absent. No Telegram routing, READY authority, risk, room, strategy, or live-order behavior changes.

## MTF Lifecycle V2 bootstrap no-backfill correction

Bootstrap-baseline setups no longer emit the same or lower lifecycle stage after bootstrap completes. They become Telegram-eligible only after a genuinely higher post-cutover stage appears. This fixes baseline leakage observed during root bootstrap validation. Routing remains on existing topics only; SIAP ENTRY remains canonical READY only. No strategy, READY, risk, room, or live-order mutation.

## P2/P3 deterministic ownership + native forward provenance repair — 2026-09-12

- Added Strategy Matrix Arbitrator V2 with explicit continuation-family compatibility and static outcome-blind owner precedence.
- Kept the promotion registry frozen; Pullback validation cells are not promoted to manufacture throughput.
- Added forward-only owner-bound native provenance registration and immutable research signal freezing.
- Required closed 15M CHoCH -> closed 15M BOS -> native 5M refinement after activation/registration; historical backfill remains forbidden.
- Added P3 V1.1 compatibility while retaining the externally visible `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1` contract for P4.
- Preserved `READY_ALLOWED=false`, `EXECUTION_EFFECT=NONE`, no PAPER/Telegram mutation, and LIVE hard block.
- CI also repairs two legacy dynamic-import tests so their `@dataclass` modules are registered in `sys.modules` before execution; product behavior is unchanged.
- Full-suite acceptance is differential against a normalized current `main` test harness: the repair must introduce zero new failures while unrelated baseline drift is handled separately.
- Controlled research deployment completed from exact merged SHA `f303e5900b552d9ff94ef5e3babc58c76fe538e4` with activation watermark `2026-09-12T09:03:28Z`; runtime blob parity, scheduler singleton checks, P3 V1.1 compatibility, and P3→P4 intake integrity passed. Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P2_P3_NATIVE_PROVENANCE_REPAIR-20260912T091442Z/deploy.receipt.txt`.


### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1

Spot V4 accepts active MTF_LIFECYCLE_V2 ENTRY_CANDIDATE evidence as bounded discovery and causal trigger requalification for the existing V4 shadow planner. It does not promote W3 directly to READY. Persistent acceptance, room >= 4%, support maturity, risk geometry, stop safety, SMC, data freshness, and anti-chase remain authoritative. Existing Telegram topics are unchanged: research stays in PEMANTAUAN and only the existing READY/paper path may emit SIAP ENTRY. No live-order capability is added.

### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYED

Controlled deployment of `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` is verified at feature merge `73bbcb308595f21751a300a3b2c96a80fd172784`. Exact runtime Git-object parity passed for bridge blob `15329b6cc5010a3ae0d06da20be9ed4c0a642257` and live-rearm blob `b99de69f53299c7f10a765cd95d5d7cc75778ed3`. Autonomous owner evidence at `2026-09-12T22:45:09.708687+00:00` recorded 3 active MTF ENTRY_CANDIDATE inputs, 3 bounded-universe additions, zero runtime/frame errors, and `LIVE_ORDER_CHANGE=NO`. Trigger requalification and READY qualification were both zero in that cycle; this is an observed cohort result, not a deployment failure. The bridge remains `TRIGGER_REQUALIFICATION_ONLY`: no direct W3-to-READY, no room/risk/support/SMC/anti-chase/persistent-acceptance relaxation. Full receipt and interpretation are in `docs/SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYMENT.md`.

### TARGET_AWARE_ROOM_SHADOW_V1

Target-aware room research V1 compares the active fixed 4% CONTINUATION_V4 room gate with a structural-risk-normalized rule that requires finite resistance room to support the existing minimum 2R. It is shadow-only: MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain production invariants; READY/risk/SMC/anti-chase/Telegram/live orders are unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1.md.

### TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYED

Research-only target-aware room shadow V1 deployed from merge 128fd5966a24b39c9d8d9e47a17ce09d5bfad66e with Git/runtime blob parity 01d1cac179b08d3840a3fd939811ba1283cfe4ea. Initial pre-READY comparison: 1831 evaluated, 1503 valid geometry, PASS_BOTH=214, BLOCK_BOTH=1247, WOULD_RESCUE_FIXED4=31, WOULD_REJECT_FIXED4=11. Production MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYMENT.md.

### MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1

MTF_LIFECYCLE_V2 ENTRY_CANDIDATE now uses coherent target-aware geometry: TP1 edge equals structural risk × 2R and finite resistance room must cover that TP1 edge. The change is MTF-only; legacy/non-MTF fixed-4% behavior remains unchanged. Persistent acceptance, support maturity, mode risk cap, stop safety, SMC, freshness, anti-chase, canonical READY ownership and live-order hard blocks remain authoritative. See docs/SPOT_V4_MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1.md.

### MTF_TARGET_AWARE_READY_RECOMPUTE_V1

After MTF target-aware TP1/room geometry is recomputed, the bridge now recomputes the existing shadow `strategy_ready_executable_shadow` bit when the resulting research plan is `COUNTERFACTUAL_READY` and trigger validity is present. This closes the stale pre-bridge strategy-ready state without bypassing `SPOT_V4_GENERATION_REARM_V2`; persistent acceptance, support maturity, risk/SL, SMC, freshness, anti-chase and canonical READY remain final gates. No direct MTF-to-READY or live-order authority is introduced.\n\n<!-- SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_20260914 -->
## 2026-09-14 — Wave1 Canonical Qualification V1

**Status: SOURCE IMPLEMENTED / PRE-DEPLOY — PAPER ONLY.**

- Adds `SPOT_V4_FINAL_QUALIFICATION_V1` for `FAST_MOMENTUM` and `MEDIUM_MOMENTUM` only.
- Adds `SPOT_V4_FINAL_SIGNAL_CONTRACT_V2` as the BS-owned canonical PAPER contract after P12 qualification.
- Preserves native `15M structure -> 5M execution refinement -> 1H context` and exact causal identity through P3/P4.
- Rise Profile V3 is joined by exact `detection_id`; negative/weak profile state soft-blocks only the current `signal_id` generation.
- Fresh generations remain independently requalifiable; no symbol blacklist or permanent opportunity terminal is introduced.
- P4 Acceptance and complete trade-plan evidence remain fail-closed. Current natural P4 is `WAIT_SAMPLE`, so canonical count is correctly zero.
- Runtime selection remains outcome-blind; historical hit-rate evidence is registry/research evidence only.
- `LIVE_EXECUTION=HARD_BLOCKED`, `BE_AUTHORITY_CHANGE=NO`, `BINANCE_ORDER_CHANGE=NO`, `MACRO_SCALP_V2_CHANGE=NO`.
- Targeted Wave1 regression: `7/7 PASS` before deployment.
- See `docs/SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1.md`.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## 2026-09-14 — Wave1 upstream WAIT taxonomy + scheduler ownership correction

- P12 now preserves `WAIT / P4_ROUTE_NOT_REVIEWABLE` for upstream-blocked Wave1 routes that have not yet acquired `signal_id` or causal provenance. Full identity validation remains mandatory once a route is actually P4-reviewable.
- This is fail-closed taxonomy correctness only; READY eligibility is not relaxed.
- Wave1 P12/FSC V2 scheduler ownership follows the verified `sentinelx` P3→P4 chain at +140s/+150s. Runtime output ownership is normalized to `sentinelx:sentinelx`.
- `LIVE_EXECUTION=HARD_BLOCKED`, `BE_AUTHORITY_CHANGE=NO`, `BINANCE_ORDER_CHANGE=NO`, `MACRO_SCALP_V2_CHANGE=NO`.


<!-- SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1_20260914 -->
## 2026-09-14 — P4 Historical Causal Replay V1

- Added read-only `SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1` to replay stored historical evidence through the current P3 provenance validator and P4 intake evaluator without reconstructing missing structure.
- First audit: 12 unique historical Arbitrator V2 routes, 10 Wave1 routes, planner coverage 11/12, exact signal/provenance coverage 1/12, strict P3 PASS 0, strict P4 reviewable 0; separate structural cohort has 47 provenance-bearing signals and 9 current-P3 PASS.
- The result diagnoses historical owner→native-signal/provenance continuity as the primary bottleneck; it does not prove P4 is too strict and does not relax P4.
- `RESEARCH_ONLY=YES`, `SELECTION_USES_OUTCOME=NO`, `HISTORICAL_STRUCTURE_RECONSTRUCTION=NO`, `READY_MUTATION=NO`, `LIVE_EXECUTION=HARD_BLOCKED`.
- See `docs/SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1.md`.

<!-- SPOT_V4_OWNER_CONTINUITY_V12_20260914 -->
## 2026-09-14 — Strategy Owner Native Provenance Continuity V1.2

- Historical P4 causal replay isolated the dominant pre-P4 bottleneck to owner → native signal/provenance continuity, not demonstrated P4 over-tightness.
- Added `SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2`: an immutable post-activation owner registration can keep observing native 15M CHoCH→BOS and 5M refinement after the transient latest-P2 route disappears.
- Current P2 still has precedence and any identity/safety drift fails closed. Pre-policy registrations are never revived; fallback requires exact policy marker + activation watermark parity.
- Original native-provenance V1 detector is unchanged. No P3/P4 threshold relaxation, no outcome-based terminal gate, no historical reconstruction/backfill, no READY/PAPER execution/Telegram/LIVE mutation.
- See `docs/SPOT_V4_STRATEGY_OWNER_CONTINUITY_V1_2.md`.

<!-- SPOT_V4_TP1_ROOM_DECOUPLING_V1_20260915 -->
## Spot V4 TP1 / resistance-room decoupling V1 — 2026-09-15

Corrected BS semantics: the hard 4% requirement is **TP1 distance from entry**, not minimum distance to nearest resistance. Finite resistance room is now observational context; only `INSIDE_ACTIVE_RESISTANCE` remains the S/R room hard block. TP1 >=4%, RR, risk cap, structural invalidation and anti-chase remain enforced. Exact historical replay with pinned freezer/planner dependencies: QTUM/C98/CELR become signal-time geometry/planner complete with TP1 >=4%; ZIL remains geometry-blocked inside active resistance. Planner Evidence Refresh V1.2 propagates that geometry blocker fail-closed and exact-joins P4 by detection/signal/provenance/cutoff while preserving baseline plans. No BE or Binance order change; LIVE remains hard-blocked. See `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1.md`.

## 2026-09-16 - SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM

- Expanded the exact Binance bStocks exclusion catalog to 75 assets.
- Preserved PAXG, XAUT, stablecoin and benchmark-proxy exclusions.
- Added filtering at high-mover observation and MTF Telegram tracker intake.
- Uses exact membership, not suffix-B matching.
- Fresh discovery excluded hits: 0.
- Fresh Telegram excluded leaks: 0.
- No Strategy Matrix, entry/exit, BE or LIVE-order mutation.

## 2026-09-16 — Fresh Generation Clearance Observer V1

- Added forward-only research observer linking causally verified `INSIDE_ACTIVE_RESISTANCE` planner blocks to natural incremental-generation checkpoints.
- Exact frozen-zone clearance is verified with closed Binance Spot candles and the existing ATR breakout buffer; accepted retest/persistent hold is observational only.
- Deployment watermark excludes pre-cutover blockers from official forward evidence.
- SYN is retained only as a pre-deploy reference: exact resistance cleared before a later fresh generation, which remained blocked by non-room safety gates.
- `READY_MUTATION=NO`, `PAPER_EXECUTION_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `BE_AUTHORITY_CHANGE=NO`.
- See `docs/SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1.md`.

## 2026-09-16 — SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_READY_TELEGRAM

- Closed the independent Multi-Strategy PAPER `SIAP ENTRY` bStocks bypass found after V2.
- Blocks exact excluded assets before Multi-Strategy signal creation and lifecycle settlement.
- Adds a final fail-closed guard in Telegram Lifecycle V2 dispatch and retry paths.
- Verified CRWVB/WDCB/PAXG/XAUT produce zero Telegram transport calls; ARB/MUBARAK/BTC remain valid controls.
- First scheduled post-patch cycle: 105 excluded Macro registrations skipped, 0 new excluded signals, 0 excluded READY Telegram deliveries.
- Restores Git provenance for the active Telegram Lifecycle V2 wrapper/common dispatcher that were previously runtime-only.
- No Strategy Matrix, entry/exit, BE, or LIVE-order mutation.

## 2026-10-03 — P6 A5 Account UI final acceptance

- Operator restart completed for `fresh-rotation-web.service`.
- `/account` and `/api/v2/account/performance` return HTTP 200.
- Account API reports `FRESH`, `decision_authority=NONE`, `execution_effect=NONE`.
- Existing `/`, `/health`, `/performance`, and `/api/v2/performance` remain HTTP 200.
- Deployment receipt updated to `ACTIVE_ACCEPTANCE_PASS`.
- Final status: `PASS_P6_A5_ACCOUNT_UI`.

## 2026-10-03 — Account Performance V1.1

- Removed current-price >= $1 as an admission rule for realized trade PnL.
- Closed trades are now selected from SELL fills in the active daily/weekly/monthly report windows.
- Low-priced assets are included when their closed-trade cost basis can be proven.
- Added read-only Binance Fiat Payments sell history (`transactionType=1`) as cash-out evidence.
- Fiat sell is reported as cash-out / WD-equivalent, never trading loss.
- Account UI now displays total Cash Out / WD including crypto withdrawal plus fiat sell.
- No BS/BE/READY/PAPER/Telegram execution authority changes.

## 2026-10-03 — Account Performance V1.1 empty Fiat history compatibility

- Live acceptance reached A2/A3.2 PASS and then failed while parsing an empty Fiat Payments period.
- Confirmed zero-row Fiat Payments responses are now accepted as empty history.
- Other undocumented non-list response shapes remain fail-closed.
- Deploy SHA `a4875a891108f6968c7153472c696985e157c05d`.
- Runtime tests 8/8 PASS; source/runtime parity 1/1 PASS.
- No service restart, scheduler change, or execution-authority mutation.


## 2026-10-03 — P7 ALERT-3 production closeout

- Activated Candidate Workspace Custom Signal Telegram + Lifecycle V1 at exact SHA `c102f0e82dc90b5240a355f9240f2f1bd80648b6`.
- Created the dedicated `Custom Signal` Telegram topic without reusing or mixing Signal Dev evaluation.
- Enabled the 60-second `spot-v4-custom-signal-v1.timer`; oneshot tracker result is `success`.
- `/api/v2/custom-signal/feed`, Account UI/API, health, and Candidate Workspace return HTTP 200 after cutover.
- Verified critical source/runtime parity 8/8 PASS and exact runtime symlink provenance.
- Preserved `decision_authority=NONE`, `execution_effect=NONE`, browser Binance connections = 0, and no LIVE-order mutation.
- Final receipt: `research/frix_ops/deployments/SPOT_V4_P7_ALERT3-c102f0e8-20261003T040004Z/deploy.receipt.txt`.
- Final status: `PASS_P7_ALERT3_PRODUCTION_CUTOVER`; P7 is COMPLETE.


## 2026-10-03 — P7 Live Monitor triggered alert visibility

- No new page: alert results remain on the existing Live Monitor.
- Live Monitor now excludes ARMED/CANCELLED/EXPIRED rows from the operator notification surface.
- Triggered PRICE/MOVE events render as `ALERT`.
- Triggered BS_ENTRY renders as `SIGNAL · BS ENTRY`.
- CUSTOM_PLAN OPEN/TP/INVALID/TARGETS_REACHED renders as `SIGNAL · CUSTOM`.
- Added a persistent latest-event banner and a 5-second in-page toast for new executed events.
- Preserved `decision_authority=NONE`, `execution_effect=NONE`, Signal Dev isolation, and all BS/BE/LIVE boundaries.


## 2026-10-03 — P7 Live Monitor triggered-alert production acceptance

- Deployed the existing Live Monitor alert-result UI at exact SHA `e4d65fdcb4b2c2bb4d031805bb4c331103978db5`.
- No new page was introduced.
- Triggered PRICE/MOVE render as `ALERT`; triggered BS_ENTRY as `SIGNAL · BS ENTRY`; Custom Plan lifecycle events as `SIGNAL · CUSTOM`.
- ARMED/CANCELLED/EXPIRED rows stay out of the Live triggered-result surface.
- Added persistent latest-event banner and 5-second toast.
- Verified health, Live, Account UI/API, Candidate Workspace, and Custom Signal feed HTTP 200.
- Verified exact source/runtime parity for five critical presentation/backend files.
- Preserved Custom Signal timer active+enabled, `decision_authority=NONE`, `execution_effect=NONE`, and no LIVE-order mutation.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_LIVE_ALERT-e4d65fdc-20261003T042259Z/deploy.receipt.txt`.


## 2026-10-03 — P7 active Live notification modal production acceptance

- Deployed exact SHA `2c310808c18d5b93e1951c4e8a464c2b961758ae` to both presentation and Custom Signal runtime.
- Live Monitor now shows only active notifications/signals; pre-trigger ARMED, CANCELLED, EXPIRED, and deleted rows are excluded.
- Candidate Workspace DELETE now syncs to the server as `presentation_hidden=true` without terminating underlying Custom Plan lifecycle/audit evidence.
- Each Live row opens a human-readable detail modal; no raw JSON is rendered.
- Custom Signal feed schema advanced to `1.1.0` with detail fields required by the modal.
- Verified Live, health, Account UI/API, Candidate Workspace, and feed HTTP 200; Custom Signal timer active+enabled; tracker result success.
- Verified source/runtime parity 8/8 PASS and preserved `decision_authority=NONE`, `execution_effect=NONE`, and no LIVE-order mutation.
- Receipt: `research/frix_ops/deployments/SPOT_V4_P7_LIVE_MODAL-2c310808-20261003T043614Z/deploy.receipt.txt`.

## 2026-10-04 — Weekly Macro M1 baseline publication

- Added SPOT_V4_MACRO_BASELINE_V1 validation and immutable weekly storage.
- Added stable content hashing, same-week freeze enforcement, active pointer,
  source/event provenance validation, and fail-closed publisher CLI.
- Weekly Macro state uses isolated research/spot_v4_weekly_macro_context_v1/.
  The legacy Macro/USDT.D namespace is explicitly forbidden.
- Trading authority remains unchanged: READY, Paper, Telegram, BE and LIVE
  order effects are all none.

## 2026-10-04 — Weekly Macro M2 event state

- Added SPOT_V4_MACRO_EVENT_STATE_V1 with stable event identity, cluster
  validation, consensus provenance and official-actual source authority.
- Added SCHEDULED / WAIT_OFFICIAL / OFFICIAL_ACTUAL lifecycle without
  substituting forecast or calendar estimates for missing official actual.
- Added DST-safe source-time normalization to UTC causal storage and WIB
  operator display.
- Surprise magnitude is separated from BTC-friendly interpretation; indicator
  direction is never inferred universally.
- No new timer/service and no READY, Paper, Telegram, BE or LIVE mutation.

## 2026-10-04 — Weekly Macro M3 reaction snapshots

- Added SPOT_V4_MACRO_REACTION_SNAPSHOT_V1.
- Reuses SOP_ANALYSIS_DATA_PACKET_V2 instead of creating another Binance BTC
  collector.
- Adds causal pre/post-event snapshots, source freshness/cutoff checks,
  policy-driven priced-in classification, reaction timing, and catalyst state.
- Rejects future evidence relative to the snapshot cutoff.
- No new service/timer and no READY, Paper, Telegram, BE, or LIVE mutation.

## 2026-10-04 — Weekly Macro M4 Current Macro Context

- Added SPOT_V4_CURRENT_MACRO_CONTEXT_V1.
- Unified Market Context is now schema 1.5.0 with shared
  current_macro_context plus per-opportunity macro_context_ref.
- Macro evidence is point-in-time causal; future evidence cannot be attached to
  an earlier market-context cycle.
- Macro stale/unavailable degrades only the additive macro plane and does not
  fail existing BTC/coin/relative-strength core completeness.
- No new service/timer and no READY, Paper, Telegram, BE, or LIVE mutation.

## 2026-10-04 — Weekly Macro M5 Live presentation

- Added bounded Current Macro Context to the existing Live Root payload.
- Window Context now displays macro/event/reaction/path/freshness evidence.
- Primary-4 cards show a compact shared macro annotation.
- Macro remains presentation-only: no selection, ranking, blocker, alert,
  READY, Paper, Telegram, BE or LIVE-order authority.
- No browser-side Binance fetch, new service or new timer was added.


## 2026-10-04 — Weekly Macro M5 root cutover handoff

- Added Git-versioned exact-SHA root cutover script for the M5 presentation.
- Cutover stages only exact Git blobs, verifies full presentation parity,
  switches the presentation symlink atomically and auto-rolls back on failure.
- The initial non-root attempt made no runtime change; production stays on the
  prior presentation until the explicit operator sudo command is run.


## 2026-10-04 — Weekly Macro M5 root Git ownership repair

- Fixed the root cutover preflight so a SentinelX-owned detached worktree is
  trusted only through process-local Git safe.directory.
- No root global Git config is written.
- The failed prior root invocation occurred before runtime cutover; production
  presentation and services remained unchanged.

## 2026-10-04 — Weekly Macro M5 production closeout

- Production presentation cut over successfully to exact SHA 75b2bfeee85c3f93c075461abb40e752cf696e41.
- Full presentation parity 40/40 PASS and Live/Candidate/Custom Signal endpoints remained healthy.
- Current Macro Context is now visible in Live presentation while retaining zero selector, READY, alert, Telegram, BE or LIVE-order authority.

## 2026-10-04 — Weekly Macro M6 Alert Context

- Reused the existing P7 Custom Signal evaluator to attach a frozen Current
  Macro Context only after an alert actually triggers.
- Triggered event notifications can include macro status, event risk and
  next-event context without granting macro trigger/ranking/READY authority.
- Macro-only changes do not create Telegram sends/edits and old triggered
  alerts are not retroactively backfilled.
- Added an exact-SHA root cutover for the two-file Custom Signal runtime with
  natural-timer acceptance and no service restart.

## 2026-10-04 — Weekly Macro M6 production closeout

- Production Custom Signal runtime cut over successfully to exact SHA
  2a88fec1b6ac917894eff4cc309777bcb1251a17.
- Natural timer acceptance and 2/2 runtime parity passed with no service restart.
- Forward alert evidence confirms post-trigger macro binding with zero trigger,
  READY, canonical Telegram, BE or LIVE-order authority.

## 2026-10-04 — Weekly Macro M7 Revision / Reforecast

- Added immutable operator/ChatGPT Weekly Macro revision publication.
- Added sequential revision parent identity/hash validation and active revision pointer.
- Current Macro Context 1.1.0 can consume an active revision causally.
- Added conservative REFORECAST_REQUIRED signaling without automatic REBASE.
- No new market collector, service, timer, alert engine, READY authority, BE path, or LIVE-order authority.

## 2026-10-04 — Weekly Macro M7 production closeout

- Deployed M7 revision/reforecast capability from exact SHA ebf6c3bb86dc9482f643787ea9a6423e685dd4f2.
- Runtime/source parity 3/3 and isolated immutable revision-chain smoke passed.
- Natural UMC cycle now emits Current Macro Context schema 1.1.0; no real revision was activated because the production Weekly Macro baseline remains inactive.

## 2026-10-04 — Weekly Macro M8 Accuracy Audit

- Added immutable post-week Weekly Macro accuracy auditing with separated DATA, TRANSMISSION, BTC reaction and technical/path metrics.
- Missing evidence remains UNAVAILABLE and overall combined accuracy scoring is forbidden.
- Added post-week timing, official-actual conflict, immutable publication and no-hindsight guards.
- No new collector, service, timer, alert engine, READY authority, BE path, or LIVE-order authority.

## 2026-10-04 — Weekly Macro M8 production closeout

- Deployed M8 accuracy-audit capability from exact SHA
  61164a8d89b56ef2d03f57a1222ab00fd5e32f23.
- Runtime/source parity 2/2 and isolated immutable audit smoke passed.
- No real production accuracy audit was published without a mature frozen
  Weekly Macro baseline/week.

## 2026-10-04 — Weekly Macro M9A Orchestrator Core

- Added dark-by-default, network-free Weekly Macro automation control plane.
- Added immutable run ledger, deterministic due jobs, flock locking,
  retry/dead-letter, reboot recovery and overdue-checkpoint classification.
- Integrated a fail-open local automation tick at the start of the existing
  Unified BS cadence without adding a timer/service/daemon.
- All M9 automation/publish flags remain disabled by default.

## 2026-10-04 — M9A expired weekly-preflight guard

- Prevented late Sunday startup after weekly_last_retry_wib from persisting an
  already-expired weekly preflight job.
- Excluded expired pending jobs from the operational next-due pointer.

## 2026-10-04 — Weekly Macro M9A final production closeout

- Controlled-deployed M9A from exact Git SHA 59cb6fe3aa275fc2c205335f7a97dc0640c03c05.
- Confirmed M9A targeted 17/17 PASS and relevant M1-M9A regression
  127/127 PASS.
- Confirmed runtime parity 3/3, direct disabled-mode smoke, and one natural
  Unified BS cycle with systemd success/exit 0.
- M9 automation remains dark: all flags off, zero network work, no automation
  state root, and no M1-M8/trading-authority mutation.
- Closed M9A. Next phase: M9B Weekly Source Packet / Verification.


## 2026-10-04 — Weekly Macro M9B Source Packet / Verification

- Added the data-only Weekly Macro source packet and deterministic verifier.
- Reused the existing SOP Analysis Data Packet V2 BTC collector instead of
  implementing another Binance collector.
- Added seven-day calendar, source provenance/freshness, historical-series,
  cross-market, event-cluster, completeness and weekend-blocking gates.
- Kept reasoning outputs null/REQUIRES_REASONING and all trading authority NONE.

## 2026-10-04 — Weekly Macro M9B final production closeout

- Controlled-deployed M9B from exact Git SHA f46ee6a2348761c137729c43cb18e29b1236452f.
- Confirmed targeted 24/24 PASS, relevant M1-M9B regression 151/151 PASS and
  runtime parity 2/2.
- Confirmed isolated immutable source-packet publish and live BTC collector
  reuse without creating a second Binance collector.
- Production source-packet publication remains intentionally off until verified
  seven-day calendar and cross-market source evidence is available.
- Closed M9B. Next phase: M9C Reasoning Bridge.


## 2026-10-04 — Weekly Macro M9C Reasoning Bridge

- Added immutable reasoning request/result/provider-envelope contracts.
- Added restricted external ChatGPT/operator bridge with zero provider-network
  calls inside M9C.
- Added deterministic result hash/cutoff/deadline and source/event provenance
  guards.
- Added existing M1 validation into a NOT_PUBLISHED baseline-candidate path.
- Kept API-native OpenAI execution behind a separate explicit approval boundary.
- Kept AUTO_PUBLISH and all trading authority disabled.

## 2026-10-04 — Weekly Macro M9C final production closeout

- Controlled-deployed M9C from exact Git SHA 3de712f6803594fa384cd7bb6c34a7f7b8d31916.
- Confirmed targeted 31/31 PASS, relevant M1-M9C regression 182/182 PASS and
  runtime parity 2/2.
- Confirmed isolated reasoning request/result/candidate bridge with zero
  provider-network calls and no M1 active pointer.
- Kept API-native execution outside M9C and AUTO_PUBLISH disabled.
- Closed M9C. Next phase: M9D Weekly Auto-Publish / Activation Verifier.


## 2026-10-04 — Weekly Macro M9D Auto-Publish / Activation Verifier

- Added exact candidate-specific canary authorization and guarded reuse of the
  existing M1 publisher.
- Added immutable baseline activation receipts and post-natural-cycle M4/UMC/M5
  verification.
- Added automatic active-pointer rollback on hard identity/authority mismatch.
- Integrated M9D into the existing M9A tick only behind the default-off
  SPOT_V4_MACRO_AUTO_PUBLISH flag.
- Kept broad auto-publish locked until a real canary is fully verified.

## 2026-10-04 — Weekly Macro M9D dark controlled deploy

- Controlled-deployed M9D from exact Git SHA 5a824eb4d170b19fd43be14fdb19429ed0000942.
- Confirmed targeted 30/30 PASS, relevant M1-M9D regression 212/212 PASS,
  runtime parity 3/3 and one natural Unified BS cycle.
- Kept all M9 flags off, AUTO_PUBLISH disabled and M1 active pointer absent.
- M9D remains canary-pending; broad auto-publish is still locked.


## 2026-10-05 — Live UI WIB + Macro Compact V1

- Normalized Macro Next Event display through the Asia/Jakarta presentation
  contract and explicit WIB suffix.
- Replaced raw Weekly Macro array stringification with a compact human-readable
  two-item summary plus remainder count.
- Humanized macro states only on the presentation surface.
- Kept API payloads, selection, blockers, READY, Paper, Telegram, BE and LIVE
  execution unchanged.


## 2026-10-05 — Live UI WIB + Macro Compact V1 production closeout

- Deployed exact SHA 20781e48e9461814fff7513fb2d3c4479aaafe42 as the
  immutable presentation release.
- Verified 40/40 presentation hash parity and all three production HTTP
  surfaces.
- Confirmed canonical API ISO timestamps and macro tokens remain unchanged
  while the browser projects WIB/human-readable labels.
- Confirmed Unified BS and Custom Signal timers stayed active/enabled and the
  retired Macro Shadow stayed inactive.
- No READY, Paper, canonical Telegram, BE or LIVE-order behavior changed.


## 2026-10-05 — Live UI Arti Istilah V2

- Replaced the flat glossary with a 12-group taxonomy aligned to canonical sector ownership.
- Added search, sector navigation, result count and responsive grouped layout.
- Added Weekly Macro M1–M9 terminology and explicit authority boundaries.
- Preserved legacy operator terms while clarifying unpromoted Strategy/Profile
  semantics.
- No API, selection, READY, Paper, Telegram, BE or LIVE-order behavior changed.


## 2026-10-05 — Live UI Arti Istilah V2 production closeout

- Deployed exact merge SHA `9ebc7c8cb0fad8ce5eddfb3d1644f216f6f45e38` as the immutable presentation release.
- Verified presentation Git/runtime parity **40/40 PASS** and all three
  production HTTP surfaces returned 200.
- Independently confirmed the glossary V2 static contract is active, including
  sector search/navigation and Weekly Macro M1–M9 terminology.
- Confirmed Custom Signal remained on
  `2a88fec1b6ac917894eff4cc309777bcb1251a17`.
- Confirmed Unified BS and Custom Signal timers remained active/enabled and
  retired Macro Shadow remained inactive/disabled.
- Confirmed current Macro Context remained presentation-only with
  decision_authority/ready_effect/execution_effect all NONE.
- No READY, Paper, canonical Telegram, BE or LIVE-order behavior changed.

## 2026-10-05 — Weekly Macro omitted-weekend-event reconciliation recovery

- Added a reconciliation-only M2 path for an official weekend event discovered
  after frozen M1 omitted it.
- Preserved normal M2 fail-closed behavior for unknown baseline events.
- Required verified official actual provenance and first-observed causal time.
- Preserved frozen baseline immutability and all trading-authority boundaries.
- M2/M3/M4/M7/M9D targeted regression: 82/82 PASS.


## 2026-10-05 — W41 OPEC official reconciliation state

- Deployed exact SHA 03b3371766b4135a5f1863066fadd3922a09b161 for
  reconciliation-only M2 recovery.
- Published immutable OPEC+ event state MES-d87e6bff216be48071c6e666 using
  official first-observed time and verified official actual.
- Kept frozen W41 baseline immutable.
- Left M3/M7/M9D pending until post-open causal transmission evidence exists.


## 2026-10-05 — Weekly Macro M9D real-canary COMPLETE

- Captured post-open OPEC reconciliation reaction evidence without inventing
  unavailable US2Y/US10Y cash-yield data.
- Natural Unified BS propagated the exact M3 reaction snapshot through M4/UMC.
- Deterministic M7 evaluation returned reforecast_required=false; no revision
  was fabricated or published.
- M9D activation verifier passed and persisted the real-canary verification.
- Broad auto-publish eligibility is unlocked, while all M9 environment flags
  remain disabled.
- M9D is COMPLETE; next phase is M9E Automatic M2.


## 2026-10-05 — Weekly Macro M9E Automatic M2

- Added deterministic T0 event dispatch jobs from the active frozen baseline.
- Added source-aware official polling for BEA international trade and Federal
  Reserve FOMC Minutes.
- Added automatic WAIT_OFFICIAL persistence with bounded retry.
- Reused existing M2 event-state builder/publisher for verified actuals.
- Unsupported publishers remain fail-closed; no generic inferred actual path.
- Integrated M9E into existing M9A tick behind default-OFF EVENT_AUTO.
- No new service/timer and no READY/Paper/Telegram/BE/LIVE change.

## 2026-10-05 — P7 Active Alert rehydrate + Custom edit

- Fixed Active Alert Queue disappearance caused by browser-local `localStorage` being the only list source.
- Custom Signal feed now exposes durable server `active_alerts` plus `alert_states`; Candidate Workspace rehydrates on load/open and periodically.
- Existing limits (50 cached rows / 20 armed / 8 active symbols) remain admission limits only and do not delete existing alerts.
- Added pencil edit for ARMED, never-triggered `CUSTOM_PLAN` rows.
- Edit modal supports normal fields and Advanced JSON while reusing strict Custom Plan validation and fresh-source checks.
- Added server action `EDIT` with independent `ARMED + trigger_count=0` guard; edits preserve public signal identity and increment `edit_revision`.
- No BS, Canonical READY, BE, Telegram-event, or LIVE-order authority changes.

## 2026-10-07 — MEDIUM/SWING lane-native foundation repair (#875)

- Added causal native HTF structure for MEDIUM/SWING qualification evidence with
  explicit 1H/4H/D1 provenance and closed-candle boundaries.
- Split execution invalidation from lane-native thesis invalidation; MEDIUM uses
  1H/4H thesis authority and SWING uses 4H/D1 thesis authority without widening
  the economic stop.
- Added persistent parent-thesis / fresh-child lifecycle semantics so a failed
  micro execution does not automatically terminate a healthy HTF thesis and a
  stale generation cannot be reused for re-entry.
- Added lane-aware entry timing, regime/remaining-move interpretation and
  lane-native target/exit research sidecars; these sidecars remain non-authoritative
  for Canonical READY unless explicitly promoted later.
- Preserved #865 support-safe stop, resistance, execution-readiness,
  momentum/flow and current-state revalidation gates.
- S9 causal replay/regression passed with 216 targeted/core tests, zero healthy
  control collapse and zero novel broad-regression failure/error versus main.
- S10 deployment policy remains exact merged SHA to canonical PAPER only;
  LIVE order execution stays disabled.


## 2026-10-07 — PR #916 S2 Parent Thesis Lifecycle promotion

- Promoted `SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1` to schema `1.1.0`.
- Parent Thesis becomes the canonical MEDIUM/SWING parent-state authority, while the consumer admission gate remains explicitly disconnected until PR #916 S4.
- Exact `opportunity_id + generation_id + market_context_id` evidence is required; missing or mismatched evidence fails closed.
- Thesis-timeframe closed-bar cutoff is now checked against the evaluation cutoff to prevent future evidence from preserving eligibility.
- Existing child-failure vs thesis-failure separation, fresh-generation re-entry, stale-generation rejection, and FAST isolation are preserved.
- No READY/PAPER/Telegram/BE/runtime deployment change in S2; LIVE remains disabled.

## 2026-10-07 — Global Taxonomy V2 Batch 26 source preparation

- Added eight official-source T2/T3 research proposals: AGLD, BOME, GMT, DEXE, GAS, EDU, FLOKI and BLUR.
- Expected source-cumulative proposal/review count is 209/209, crossing the 50% proposal-evidence milestone only.
- Added a fail-closed frozen-T1 membership / pending-status / T2-absence guard before runtime mutation.
- Kept canonical taxonomy coverage, T4/T5 and all trading authority unchanged.
- SentinelX recovered; frozen-T1 preflight, cutover syntax, 18 targeted tests, 227 broad CR/taxonomy tests (+1 skip), and 209/209 runtime source preview all passed. Cutover remains pending merge/exact SHA.

## 2026-10-07 — PR #916 S3 Lane Entry Timing promotion

- Promoted `SPOT_V4_LANE_ENTRY_TIMING_V1` to schema `1.1.0`.
- Lane Timing becomes the canonical MEDIUM/SWING timing-state authority while its downstream admission consumer remains explicitly disconnected until PR #916 S4.
- Preserved timing policy: MEDIUM `4H -> 1H -> 15M primary -> optional 5M precision`; SWING `D1/4H -> 1H -> 15M primary -> optional 5M precision`.
- Timing now requires an exact canonical active Parent Thesis for the same opportunity, generation, market context, lane, and thesis ID.
- Final Qualification evidence identity is fail-closed across opportunity, generation, market context, symbol, side, and lane.
- Explicit 5M opposition still blocks only the child execution attempt; it does not invalidate the Parent Thesis.
- No Phase-7/READY/PAPER/Telegram/BE/runtime deployment change in S3; FAST and LIVE remain unchanged.

## 2026-10-07 — Global Taxonomy V2 Batch 27 Fan Token tranche

- Added eight official Chiliz-source T2/T3 research proposals: ACM, ASR, ATM, BAR, CITY, JUV, OG and PSG.
- Classified the tranche as SOCIAL_CONSUMER based on documented fan voting, rewards, experiences and community engagement use.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Validation passed: 18 targeted tests, 232 broad CR/taxonomy tests (+1 skip), cutover syntax, and 217/217 runtime source preview.
- Proposal-evidence coverage reaches 53.58024691358024%; canonical resolution remains 8.148148148148149%.
- T4/T5 and all READY/PAPER/Telegram/BE/LIVE authority remain unchanged.


## 2026-10-07 — PR #916 S4 Canonical MEDIUM/SWING admission integration

- Connected canonical Parent Thesis and Lane Entry Timing to Phase-7/Phase-8 admission for MEDIUM/SWING.
- Phase-7 Target/Exit policy remains RESEARCH_ONLY; it may materialize a MEDIUM/SWING plan only when the exact current Parent Thesis and Lane Timing dependencies are eligible.
- Phase-8 independently revalidates the current Parent/Timing identity before first READY and rejects Phase7→Phase8 races.
- Exact admission identity is opportunity_id + generation_id + market_context_id + lane + parent_thesis_id + lane_entry_timing_id.
- FAST explicitly bypasses the new dependency and its immutable plan shape does not gain MEDIUM/SWING admission metadata.
- Already-emitted Canonical READY remains immutable and is not retroactively revoked by later Parent/Timing changes.
- Regime/Remaining Move, Lane-native Target/Exit policy, Strategy/Profile, PAPER settlement, Telegram, BE and LIVE execution remain unchanged.

## 2026-10-07 — Global Taxonomy V2 Batch 28 gaming/community tranche

- Added eight official/first-party-source T2/T3 proposals: BIGTIME, NXPC, HMSTR, ANIME, NOT, PORTAL, DOGS and PENGU.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Validation passed: 18 targeted tests, 237 broad CR/taxonomy tests (+1 skip), cutover syntax, and 225/225 runtime source preview.
- Proposal-evidence coverage reaches 55.55555555555556%; canonical resolution remains 8.148148148148149%.
- T4/T5 and all READY/PAPER/Telegram/BE/LIVE authority remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 29 AI/RWA/infra tranche

- Added eight official-project-source T2/T3 proposals: IO, AWE, PLUME, HUMA, KERNEL, LAYER, SAHARA and GPS.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Updated LAYER to current project positioning: L1/L2 scaling primary, restaking/infrastructure secondary.
- Hardened exact-SHA cutover acceptance so current batch symbols are explicitly verified; prevents a stale expected-symbol set inherited from older templates.
- Validation passed: 19 targeted tests, 243 broad CR/taxonomy tests (+1 skip), cutover syntax, and 233/233 runtime source preview.
- Proposal-evidence coverage reaches 57.53086419753086%; canonical resolution remains 8.148148148148149%.
- T4/T5 and all READY/PAPER/Telegram/BE/LIVE authority remain unchanged.


## 2026-10-07 — PR #916 S5 re-entry lifecycle negative controls

- Hardened SPOT_V4_MEDIUM_SWING_CANONICAL_ADMISSION_V1 from schema 1.0.0 to 1.1.0.
- A current child whose generation_id equals execution_failed_generation_id is rejected even if an inconsistent producer accidentally marks the parent canonical-eligible.
- fresh_generation_required=true receives an explicit fail-closed admission reason and cannot be bypassed by a malformed eligibility flag.
- Terminal Parent Thesis / new_thesis_required=true now exposes an explicit terminal-new-thesis admission reason.
- Fresh ALICE-style G2 re-entry remains valid when G1 failed, the same parent thesis survives, G2 is exact/current, and timing is open.
- PHA WAIT_15M_RESET and RLC WAIT_5M_MICRO_EXECUTION remain blocked while preserving lane-timing dependency state/reason provenance.
- FAST, Target/Exit policy, Regime/Room, Strategy/Profile, PAPER settlement, Telegram, BE and LIVE behavior remain unchanged.

## 2026-10-07 — Global Taxonomy V2 Batch 30 L1/storage/infra tranche

- Added eight official-project-source T2/T3 proposals: BERA, INIT, WAL, WCT, SKY, SOLV, MANTRA and S.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained Batch29 current-symbol acceptance hardening in both live guard and final acceptance.
- Validation passed: 19 targeted tests, 249 broad CR/taxonomy tests (+1 skip), cutover syntax, and 241/241 runtime source preview.
- Proposal-evidence coverage reaches 59.50617283950618%; canonical resolution remains 8.148148148148149%.
- T4/T5 and all READY/PAPER/Telegram/BE/LIVE authority remain unchanged.


## 2026-10-07 — PR #916 S6 full causal replay + regression

- Added frozen replay SPOT_V4_PR916_S6_CAUSAL_REPLAY_REGRESSION_V1.
- Replay binds the current PR #916 candidate source hashes to the existing #865 causal cohort, the #875 S9 frozen replay, and the PR #717 SWING forensic source.
- MEDIUM healthy ATOM remains eligible; PHA/RLC remain timing waits; ALICE stale G1 is rejected while fresh G2 is admitted; LSK terminal parent is rejected; ACE child failure remains a re-entry lifecycle state.
- FAST controls preserve #865 entry-quality decisions: SEI READY, NEIRO/PENGU WAIT_EXECUTION_READINESS, ACE WAIT_ACTIVE_RESISTANCE. Parent/Timing only bypasses for FAST and does not override those entry-quality gates.
- future_leakage_count=0, healthy_control_collapse_count=0, all_wait_collapse=false.
- Full executable regression: 191 PASS / 3 known pre-existing Phase-7 target-count failures / 0 skipped; novel S6 failures = 0.
- S6 is validation-only: no runtime, READY, PAPER, Telegram, BE, or LIVE mutation.

## 2026-10-07 — Global Taxonomy V2 Batch 31 wallet/payments/storage/oracle tranche

- Added eight official-project-source T2/T3 proposals: SFP, TWT, PUNDIX, JST, OGN, TLM, SC and WIN.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in both live guard and final acceptance.
- Validation passed: 19 targeted tests, 255 broad CR/taxonomy tests (+1 skip), cutover syntax, and 249/249 runtime source preview.
- Proposal-evidence coverage reaches 61.48148148148148%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 32 AI/DeFi/infra tranche

- Added eight official-project-source T2/T3 proposals: VANA, VIRTUAL, SOPH, SIGN, SPK, RESOLV, REZ and THE.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 261 broad CR/taxonomy tests (+1 skip), cutover syntax, and 257/257 runtime source preview.
- Proposal-evidence coverage reaches 63.456790123456784%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 33 AI/scaling/RWA tranche

- Added eight official-project-source T2/T3 proposals: 0G, AIGENSYN, COOKIE, ERA, FOGO, LUMIA, OPEN and PARTI.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Reconciled onto latest main after PR #916 MEDIUM/SWING parent-timing movement, then reran taxonomy/Capital Rotation regression.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 267 broad CR/taxonomy tests (+1 skip), cutover syntax, and 265/265 runtime source preview.
- Proposal-evidence coverage reaches 65.4320987654321%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 34 interoperability/staking/trading tranche

- Added eight official/issuer-source T2/T3 proposals: W, MOVE, HEMI, MTL, WBETH, QUICK, HAEDAL and AUCTION.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 273 broad CR/taxonomy tests (+1 skip), cutover syntax, and 273/273 runtime source preview.
- Proposal-evidence coverage reaches 67.4074074074074%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 35 fan/community/exchange tranche

- Added eight official-project/issuer-source T2/T3 proposals: ALPINE, LAZIO, PORTO, SANTOS, TKO, CVC, MBL and IQ.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Fan-token classifications use conservative SOCIAL_CONSUMER primary; TKO is exchange-ecosystem primary, CVC is Web3 identity infrastructure, MBL/IQ are consumer/community ecosystems.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 279 broad CR/taxonomy tests (+1 skip), cutover syntax, and 281/281 runtime source preview.
- Proposal-evidence coverage reaches 69.38271604938272%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 36 AI/infra/social/oracle tranche

- Added eight official first-party T2/T3 proposals: KITE, TOWNS, ZKP, BREV, SHELL, PROVE, ENSO and RED.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 285 broad CR/taxonomy tests (+1 skip), cutover syntax, and 289/289 runtime source preview.
- Proposal-evidence coverage reaches 71.35802469135803%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 37 perps/launchpad/AI/DePIN tranche

- Added eight official first-party T2/T3 proposals: ASTER, AVNT, PUMP, WLFI, SOMI, SAPIEN, NEWT and 2Z.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 291 broad CR/taxonomy tests (+1 skip), cutover syntax, and 297/297 runtime source preview.
- Proposal-evidence coverage reaches 73.33333333333333%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.


## 2026-10-07 — PR #916 S7 canonical MEDIUM/SWING Parent/Timing PAPER cutover

- Merged PR #916 and deployed exact merged SHA `61b4d212e365d2b9a74ad166236d87d002291165` to Spot V4 PAPER runtime.
- Exact source/runtime parity passed 10/10 and Python compile passed.
- Manual Unified BS acceptance passed with Parent Thesis 1.1.0 canonical authority, Lane Entry Timing 1.1.0 canonical authority, Phase7 1.4.0, and Phase8 2.5.0.
- Existing READY registry remained immutable: 2450 existing rows, 0 rewritten/deleted, 0 new during controlled acceptance.
- Signal Dev PAPER and Custom Signal acceptance passed; duplicate open symbol count remained 0.
- All three Spot V4 timers were restored active+enabled and one natural Unified BS cycle completed successfully.
- Natural closeout state contained no eligible MEDIUM/SWING Parent/Timing contexts yet; Phase7 remained 73 WAIT_FINAL_QUALIFICATION and Phase8 73 WAIT_TARGET_EXIT_PLAN. No threshold was weakened to manufacture a READY.
- Final runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PR916_PARENT_TIMING_CANONICAL-61b4d212-20261007T025829Z/deploy.receipt.txt`.
- BE and LIVE-order behavior remain unchanged.


## 2026-10-07 — Global Taxonomy V2 Batch 38 payments/infra/trading/meme tranche

- Added eight official first-party T2/T3 proposals: AMP, RAD, BANANA, XVG, CTK, ONG, TNSR and SHIB.
- Runtime preflight confirmed all eight are frozen-T1 PENDING symbols absent from production T2.
- Retained current-symbol acceptance hardening in live guard and final acceptance.
- Validation passed: 19 targeted tests, 297 broad CR/taxonomy tests (+1 skip), cutover syntax, and 305/305 runtime source preview.
- Proposal-evidence coverage reaches 75.30864197530865%; canonical resolution remains 8.148148148148149%.
- T4/T5 and READY/PAPER/Telegram/BE/LIVE remain unchanged.

### 2026-10-10 — P8 Web R03 trusted-stage closeout (Draft, no deploy)

- Verified root-owned Web release for exact source `795a8f571ffe66ce267432ee8cd6cab103c1815b` (the earlier `193178f...` staged release is superseded). Corrected real Candidate Workspace GET reconciliation membership and timestamp; no BS/Sonar/READY/PAPER/BE/LIVE authority change.
- Isolated checks: 9/9 nine-coin journal API, 17/17 targeted tests, 36/36 Chromium at four resolutions on final root-owned release, sandboxed lifespan and module-path trust PASS. Cold Workspace latency remains variable; monitor after cutover.
- Documented exact-SHA release proposal, four preexisting Web drop-ins, rollback SHA `b6d9700...`, and approval gate in `docs/operations/P8_WEB_R03_EXACT_SHA_RELEASE_APPROVAL_PACKET_20261010.md`; current Web stays old, no deploy or service restart. Frozen S7 trading gate unchanged.

### 2026-10-10 — P8 Web R03 preflight false-block correction (no deploy)

- Approved Web-only deploy attempt stopped safely during the old snapshot-backed /health 8-second timeout; root-owned R03 release was **not** activated and production remained old/active.
- Hardened **deployment helper only** to require two stable JSON FRESH probes within bounded 30-second individual deadlines, rather than treating any HTTP 200 as healthy; bounded post-restart FRESH smoke maintained. New script SHA256 `6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3`.
- Retested unprivileged preflight and staging nine-symbol smoke: PASS; root operator cutover **still pending**. See `docs/operations/P8_WEB_R03_PREFLIGHT_HEALTH_TIMEOUT_AND_SAFE_RETRY_20261010.md`.

### 2026-10-10 — P8 Web R03 production Web-only cutover verified

- Operator-approved and completed Web service-only deployment of exact source `795a8f571ffe66ce267432ee8cd6cab103c1815b` to root-owned presentation release/trusted Python; restart only `fresh-rotation-web.service`, with rollback backup retained.
- Independent live checks: current symlink and ExecStart SHA parity, health FRESH, 9/9 history APIs, 36/36 Chromium using real production GET, RLC/ALT membership correctly historical, observer journal artifacts updated after cutover; no browser write attempts or execution-authority changes.
- Root-only backup `/root/p8-web-r03-deploy-backup.36uJPNqL` maintained; no rollback required. Full S7 strict source failure remains unwaived; P6/S8, READY/PAPER/BE/LIVE unchanged.
- Production evidence and monitoring limitations documented in `docs/operations/P8_WEB_R03_PRODUCTION_CUTOVER_VERIFIED_20261010.md`.

### 2026-10-10 — P1 existing Web homepage V4 compact UI S1 (staged QA only)

- Git code commit `ca57baa8a611ff807152a30893aaf4565f7da9c0` revises only existing Live Monitor static assets + targeted old-layout tests: three equal-height panels on desktop, 10+10 visible movers, dual side copy icons and copy-all, no Delta Rank/State UI, compact one-column alert / two-column focused rows.
- Four viewport browser checks PASS, 38/38 targeted tests PASS; before/after screenshots retained privately on VPS (operator data, not public). No production deploy, Web restart, producer or trading mutation. See `docs/operations/P1_HOME_COMPACT_TRIO_S1_STAGING_ACCEPTANCE_20261010.md`.

### 2026-10-10 — P4 existing Candidate Workspace compact historical Sonar UX S2 (staging only)

- Commit `e010b6622a005a45353ab3622a5808db0e66f014` converts the existing raw-event-first timeline into ≤3 verified journal milestones and one conservative trader conclusion. Detailed full history/source filter/pagination preserved in an in-page overlay with X/Escape, focus handling and collapsible technical details.
- "Analisis Ulang" replaced with honest "Perbarui Data & Buka Detail"; does not run SOP or synthesize BUY/READY. No price shown without verified historical provenance, no cross-episode causal inference.
- Staging **80/80** relevant regression, **28/28** browser real-journal viewport cases, **3/3** data edge cases PASS; 4 matched before/after screenshot pairs saved privately on VPS. No production cutover or trading mutation.
- See `docs/operations/P4_COMPACT_SONAR_HISTORY_S2_STAGING_ACCEPTANCE_20261010.md`.

### 2026-10-10 — P4 S3 Step Indicator + OPEN modal on approved Primary-4 cards (staged)

- Root homepage V4 Primary-4 cards retain their exact layout, WHY/BLOCKER/NEXT and ARM ALERT. Added observational Step 1/2/3 badge from bounded retained Sonar/canonical history, not WATCH/WAIT/READY rank or proximity.
- OPEN now opens a lightweight same-page dialog with up to three verified historic milestones and one quick conclusion; Detail navigates existing same-symbol Candidate Workspace. Modal Perbarui Data only re-reads read-only current Workspace/journals, not trading SOP output. Escape/X/backdrop dismiss.
- Step 3 requires actual emitted historical canonical READY event with all four IDs, not PLAN_PENDING. 10 negative cases, 84 targeted regressions, four viewport live-journal browser acceptance and matched before/after screenshots PASS **in staging**.
- Exact source `0171365cdfd006fc2afb563c213387635edccd53`; no production deploy, no new service, no S7 waiver; see `docs/operations/P4_PRIMARY4_STEP_INDICATOR_OPEN_MODAL_S3_20261010.md`.

### 2026-10-10 — P1/P4 combined Web UI final staging gate and root-stage script (no cutover)

- Fixed real shared CSS version mismatch in Candidate Workspace; final exact UI source `bf16816b4c8df8f9f28926bfd076895eac61bb6b`. Existing six Web frontend assets only, no backend changes. S1 homepage, S2 compact Sonar, S3 Step/OPEN modal all remain integrated.
- Expanded scoped regression **319/319 PASS** and final-source browser P1 **4/4**, P4 S2 **28/28**, P4 S3 **4/4** PASS. Private screenshot comparison against Preview V4 and previous production captured.
- Added fail-closed root stage helper `scripts/ops/p4_s3_stage_exact_root_release.sh` (SHA256 `8839bee51816173ff82c316b48532dc360e8cdff8c8f5c7c4eee4cf160b96d`), requiring operator sudo. It stages only; does not flip production or restart the service.
- See `docs/operations/P1_P4_COMBINED_UI_FINAL_PREDEPLOY_AND_ROOT_STAGE_20261010.md` for exact SHA hashes, QA and operator command. Production remains R03; S7/P6/S8 and all trading authority unchanged.

### 2026-10-10 — Concurrent Macro Health release blocked prior P1/P4 staging; merged source QA

- Root staging for `bf16816...` correctly refused `UNEXPECTED_PRODUCTION_RELEASE` after independent `432eac...` Macro Health Git release went live. No P1/P4 cutover. Observed Macro Health active Web release was owned by `sentinelx` while Web service executes as root; provenance is Git release, but source tree is not root-controlled: ROOT TRUST FAIL.
- Integrates exact Macro Health presentation safeguards into prior compact P1/P4 source, preserving Source MACRO PARTIAL and event/clock verification. New exact source `3d9b57a30be1c9c86ed4fea2ca84902da738ba4d`, broad Web regression **321/321 PASS**, browser Macro negative cases and P1/P4 4+28+4 PASS on staging. New stage helper pins six changed assets to current Macro Health baseline and refuses untrusted active release. **No root stage, deployment, restart or trading mutation here.**
- See `docs/operations/P4_WEB_CONCURRENT_MACRO_HEALTH_CUTOVER_BLOCK_20261010.md`.


### 2026-10-10 — Macro P1 dc44 concurrent cutover; source trust remediation pending

- Current active Web source changed again to `dc44f6c469858cfd9b3bde4f53fbb198f5c7beae`; the previous 432-only root trust script correctly refused the changed target without mutation. Active service remains FRESH, but new release is sentinelx-owned with named ACLs while Web worker is root; **root trust NOT PASS**.
- New Macro P1 Git-patched staging source matches active Web files and backend, with one additional pinned bytecode cache. Existing P1/P4+Macro Health source `3d9b57a...` is **not deployable** against Macro P1 because the Web backend changed; no code deployment attempted.
- New current-release-only root ownership/ACL script is staged on VPS, SHA256 `73856a2f5261013ba44b0486f35da68d4b54494d8240ab206d551e8a818b77dd`; **NOT YET EXECUTED**. Need pause concurrent Web cutovers, operator run and independent receipt.
- See `docs/operations/P4_WEB_SECOND_CONCURRENT_MACRO_P1_ROOT_TRUST_BLOCK_20261010.md`.

### 2026-10-10 — Macro P1 + P1/P4 UI final staging acceptance

- Operator dc44 root hardening independently verified: root:root, ACL clear, Web PID unchanged and FRESH.
- Exact final UI code SHA 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e; six Web static source changes vs dc44, backend app.py and bytecode unchanged.
- Scoped regression 323/323 PASS; browser P1 4/4, Compact Sonar 28/28, Step/OPEN 4/4, Macro P1 DOM scenario PASS. Four before/after screenshot pairs reviewed privately on VPS.
- Root stage helper scripts/ops/p4_macro_p1_stage_exact_web_release_20261010.sh, SHA256 7d994e673c996e515c76b609680bc12456fc83326a1c8bad8640984ca3d23b63, stage only, NOT executed. NO production cutover, BS, READY, PAPER, BE, LIVE mutation.
- Canonical docs: docs/operations/P4_MACRO_P1_COMBINED_WEB_PREDEPLOY_20261010.md.

### 2026-10-10 — Root-stage final QA PASS, guarded Web-only cutover script pending operator

- Exact UI source 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e root-staged; independently audited 53 Web paths, 6 static deltas, exact Macro P1 app.py / pyc parity, root ownership and ACL.
- Root-release GET /health, /, /candidate, static assets, nine historical symbols and Live Root PASS; browser Macro P1, homepage 4/4, P4 history 28/28, Step/OPEN 4/4 PASS; scoped 323/323 regression and 4 cutover guard tests PASS.
- New Git control script scripts/ops/p4_macro_p1_controlled_web_cutover_20261010.sh SHA256 e5f16a7debd373d738a0d85755cf43ac49ed3637ac714fdf8851834dcd707eb9, modes preflight/deploy/rollback. Root preflight NOT RUN; production remains dc44 active/FRESH; cutover NOT RUN.
- Canonical documentation docs/operations/P4_MACRO_P1_ROOTSTAGE_FINAL_QA_AND_WEB_CUTOVER_GATE_20261010.md. No BS/Sonar/READY/PAPER/BE/LIVE mutation, no S7 waiver.

### 2026-10-10 — P4 S4 Alert pagination and Focused action geometry (source staging only)

- Exact source code commit `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`. Existing Live Alert font now equals Movers exactly (9px desktop, 8px narrow desktop, 10px mobile) with three alerts per page, Prev/Next and unchanged Detail. Desktop Alert height equals Movers height. Focused Edit/Hapus 32px controls inside proper table cell, without changing server operations.
- 327/327 Web scoped tests PASS; 4/4 real browser viewport PASS, read-only 9 active alerts over 3 pages, 20 mover rows and no JS/page overflow. Focused GET-only fixture private to VPS, modal opens verified; zero POST.
- Pinned Git root-stage helper `scripts/ops/p4_s4_compact_alert_pager_root_stage_20261010.sh` SHA256 `4873a2b072a9a32b5bb680d86cdcdbe91a1d9e426f64d3d8f16edd51f46e0edb`; stage-only, no cutover. Production remains source SHA `89243a2...`, FRESH. See `docs/operations/P4_S4_ALERT_PAGER_FOCUSED_ACTIONS_STAGING_QA_20261010.md`.

### 2026-10-10 — P4 S4 root-owned release final QA, controlled Web cutover queued

- Source e57ccb9c890efd6165e9f8552bc154d92e6f27ce root-staged, exact 53 Web source paths/4 UI static SHA changes, app.py/bytecode Macro P1 unchanged, root/ACL PASS. Production still 89243a2..., FRESH.
- Root-stage HTTP /health, home, Candidate Workspace, Live Root, 4 changed static SHA hashes, nine historic coins PASS. Browser 4/4 viewports, font Alert exactly Movers, 3-per-page pager, equal desktop panel heights and 32px Focused controls PASS. Earlier scoped 327/327 PASS.
- New Git script scripts/ops/p4_s4_compact_alert_pager_controlled_web_cutover_20261010.sh SHA256 972b5bbc3108c62d171e2b851d44499e13160d2b36d228b4f22af441ca89eeb5: preflight/deploy/rollback, exact SHA and immutable source gates, automatic rollback, 4/4 guard tests PASS. **Cutover not executed.** See docs/operations/P4_S4_FINAL_ROOTSTAGE_QA_AND_CONTROLLED_WEB_CUTOVER_20261010.md.

### 2026-10-10 — P4 S4 controlled Web production cutover PASS; browser acceptance complete

- Operator cutover receipt **PASS_P4_S4_CONTROLLED_WEB_CUTOVER**, exact production source **e57ccb9c890efd6165e9f8552bc154d92e6f27ce**; rollback **89243a2...** and root backup retained. One transient connection refusal during Web restart, then health twice FRESH and all runtime checks PASS. Trading mutation NO.
- Independent VPS audit: root-owned 53-file source, four static deltas, backend/pyc parity, ACL clear; Web PID 1277392 active/FRESH/NONE; active Macro/BS timers; no Web errors in 30-minute journal window.
- Live browser no-fixture GET-only QA at 1440/1200/768/390 **4/4 PASS**. Alert and mover exact font 9/8/9/10px, three alert cards/page, 20 server-returned alerts across seven pages; three top desktop panel heights equal; 10+10 movers; Edit/Hapus 32px dialogs open; no write requests, JS errors or overflow. See docs/operations/P4_S4_POSTCUTOVER_PRODUCTION_BROWSER_VERIFIED_20261010.md for receipt and private VPS evidence.
- Production Web-only PASS does **not** approve frozen S7/P6/S8 or alter BS/Sonar/READY/PAPER/BE/LIVE. PR #1065 remains Draft.

### 2026-10-10 — P2/P3 S5 Trade Decision Board six-column visual acceptance (source only)

- Exact Web source SHA `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`, baseline production S4 `e57ccb9...`. Six operator columns Coin/Lane, Action, WHY, NEXT, Current Evidence, Entry/SL/TP; no unverified plan geometry and P3 quote guard unchanged.
- Relevant 343/343 scoped tests PASS. Live GET frozen before/after browser 4/4 widths (1440,1200,768,390) PASS, desktop left-aligned six-column operator layout and responsive table-region scrolling. Eight matched screenshots/receipts private VPS.
- Pinned stage-only helper `scripts/ops/p23_s5_six_column_board_root_stage_20261010.sh` SHA256 `19411d7f3f42045fa828e0d30e7e1e6f5e8163847fa8cd451ff7dd1bc5c884cc`; requires root and current S4 baseline; stage-only NOT executed, Web cutover NOT executed. Canonical: `docs/operations/P23_S5_SIX_COLUMN_TRADING_LANE_BOARD_STAGED_ACCEPTANCE_20261010.md`.

### 2026-10-11 — P2/P3 S5 final root-owned QA PASS; controlled Web-only cutover queued

- Operator root staged exact UI code bfe8d3f3294b5b4186daf2ec3e7660015ab85abd against current production e57ccb9c890efd6165e9f8552bc154d92e6f27ce; independently PASS 53-file/4-static byte provenance, app.py and bytecode parity, root/ACL security.
- Direct GET from root-owned staged source /health, home, Candidate Workspace, Live Root, six static SHA256, nine retained-journal histories PASS. Browser four widths 1440/1200/768/390 PASS; previous 343/343 scoped regression PASS.
- Git versioned cutover helper scripts/ops/p23_s5_six_column_board_controlled_web_cutover_20261011.sh SHA256 aa1eb8b16a0c2679d078f2c3980c77bd9047c793361ec2e785550c5fe5aaac9c; preflight/deploy/rollback, four guard tests PASS, nonroot fail closed, verified source parity. Root preflight and deployment NOT RUN. See docs/operations/P23_S5_ROOTSTAGE_FINAL_QA_AND_WEB_ONLY_CUTOVER_20261011.md.

### 2026-10-11 — P2/P3 S5 controlled production Web cutover independently VERIFIED

- Operator reported PASS_P23_S5_CONTROLLED_WEB_CUTOVER on source bfe8d3f3294b5b4186daf2ec3e7660015ab85abd (rollback e57ccb9... and /root backup retained). Brief localhost curl refusal during only Web restart, followed by FRESH x2, six static hash parity, Live Root and nine histories PASS; trading mutation NO.
- Independent VPS: service PID 1414630, active/FRESH/NONE, 53 Web source files/4 pinned static delta, Macro P1 Web app/pyc unchanged, root/ACL secure, active existing trading timers and no Web journal error matches in last 30min window.
- **Live production browser no fixtures / GET-only**: six-column P2/P3 Board 4/4 widths, eight live sample rows all NO CANONICAL PLAN (none proven current READY), Lane/Action filters, no overflow/JS errors; S4 alert/Focused/Movers 4/4 widths; P4 four cards Step/OPEN/Detail 4/4; Sonar Compact History 28/28. See docs/operations/P23_S5_PRODUCTION_POSTCUTOVER_BROWSER_VERIFIED_20261011.md; private screenshots/receipts on VPS only.
- No backend order, BS/Sonar/READY/PAPER/BE/LIVE changes; frozen S7 unwaived; PR #1065 remains Draft.

### 2026-10-11 — P4/P8 Session 1: MBL, STRK, CHIP historical source-contract audit (documentation only)

- Live production Web source bfe8d3f3294b5b4186daf2ec3e7660015ab85abd, active/FRESH/NONE verified via SentinelX; remote main be283fa96341a3cee5fc2bfcd6877699e547f0b3. No runtime/code/scheduler/trading mutations.
- Bounded six-journal source map completed. MBL 12:21 Qualification BREAKOUT vs Sonar WAIT_RETEST; STRK 21:28 FAST re-detect vs Sonar WAIT_RECLAIM; CHIP 00:31 BREAKOUT → 00:33 DIRECT_ENTRY shadow → 00:35 WAIT_RETEST. Cross-source exact identity NOT proven.
- Source and projected history omit event prices. Do not copy audited prices into canonical/UI history without as-of historical candle provenance; historical READY never current READY. Targeted history regression 18/18 PASS.
- Sesi 2 can repair chronological presentation within existing P4 UI without building a new engine, modifying P6/S8, or deploying. Canonical audit: docs/operations/P4_P8_SESSION1_SOURCE_CONTRACT_MBL_STRK_CHIP_20261011.md.

### 2026-10-11 — P4/P8 S6 Historical Timeline source + four-viewport staging acceptance

- Exact Web source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, based on S5 production bfe8d3f3294b5b4186daf2ec3e7660015ab85abd; six existing static frontend files only, same app.py/bytecode, no prod mutation.
- EVENT ordinals chronological, not historical STEP, Sonar DIRECT_ENTRY shadow or READY/PAPER authority. MBL/STRK/CHIP deterministic fixtures PASS. Timestamp WIB minute, source/from→to/identities, T0 DATA_UNAVAILABLE, CURRENT BS read-only separate, pagination oldest→newest across loaded pages.
- Scoped regression 346/346 PASS, before/after staging Playwright four viewport 1440/1200/768/390 PASS, source price/null and cross-source fail closed. Root stage-only reviewed script pending operator; no Web cutover. Canonical docs: docs/operations/P4_P8_S6_HISTORICAL_TIMELINE_STAGED_ACCEPTANCE_20261011.md.

### 2026-10-11 — P4/P8 S6 root QA and cutover gate PASS (operator deployment pending)

- Exact reviewed source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, baseline S5 bfe8d3f3294b5b4186daf2ec3e7660015ab85abd. Operator staged root release; independent immutable 53 Web source/6 static byte hashes, Macro P1 backend/pyc parity, root/ACL PASS.
- Trusted Python root-owned staged HTTP health/live-root/workspace/six static SHA parity and nine journal GET PASS. MBL/STRK/CHIP fixture timeline, existing pagination and 4 browser viewports PASS; relevant regression 346/346.
- Exact controlled cutover/rollback helper scripts/ops/p4_p8_s6_historical_timeline_controlled_web_cutover_20261011.sh hash 29e2b0bf8f485cb5fec3fd03c2101ceb767ad39fa2784e941d6344dd3012011c, security guards 4/4 PASS, nonroot refused, pinned read-only preflight PASS. Root deployment not executed; operator instructions in docs/operations/P4_P8_S6_ROOT_RELEASE_QA_AND_CONTROLLED_WEB_CUTOVER_20261011.md.

### 2026-10-11 — P4/P8 S6 Historical Timeline Web production cutover independently verified

- Root operator reported PASS_P4_P8_S6_CONTROLLED_WEB_CUTOVER, exact source d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, S5 rollback bfe8d3f3294b5b4186daf2ec3e7660015ab85abd and root backup intact. Short localhost connection refusal during only-Web service restart, then dual FRESH and postcutover tests PASS, TRADING_MUTATION=NO.
- Independent production read-only audit: source 53 file/six static hash parity, Macro P1 app.py/pyc unchanged, root/ACL trusted, Web PID 1464262 active/FRESH/NONE with no further restart, existing BS/PAPER timers active.
- Live production no-fixture GET-only browser: S6 timeline 4/4 (1440,1200,768,390), MBL/STRK/CHIP modal, 80 CHIP chronological events/pagination, P2/P3 six-column Board 4/4, S4 upper trio 4/4, P4 STEP/OPEN 4/4, Sonar history 28/28 PASS. Older QA harness label assertion was updated to match intentional S6 T0 DATA_UNAVAILABLE wording; no Web code changed after cutover. Details: docs/operations/P4_P8_S6_PRODUCTION_POSTCUTOVER_VERIFIED_20261011.md.
- Source-backed historical T0 price and Sonar→Generation exact joins remain unavailable; current canonical READY/PAPER not inferred. Current Manual Entry Review next, no frozen S7 waiver or backend/trading changes; PR #1065 remains Draft.

### 2026-10-11 — P4/P8 M1 Current Manual Entry Review staged QA PASS; root gate pending

- Exact Web code commit b9ad1635326edfb3ac467834e625f4009ffef1bf, baseline production S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be; only existing candidate.html, candidate-workspace.js, candidate-workspace.css changed. Source-backend app.py/bytecode and BS/Sonar/READY/PAPER/BE/LIVE untouched.
- Candidate Workspace displays fresh closed 5M price, 5M/15M/1H close-to-close, backend-confirmed chart pivot/resistance observationally, 1H/4H BS structure only where available, BTC/USDT.D source freshness (including DEMO_KEY), source WHY/BLOCKER/NEXT and fail-closed RECHECK_REQUIRED. No synthetic BUY/SL/TP/READY.
- Scoped regression 351/351 PASS; staging four viewport browser 4/4 PASS, MBL/STRK/CHIP read-model 3/3 PASS, closed candle/stale/wrong symbol/future control PASS, cutover safety 4/4 PASS. Exact source and root-gate runbook docs/operations/P4_P8_M1_CURRENT_MANUAL_REVIEW_SOURCE_AND_RELEASE_GATE_20261011.md.
- Root stage-only helper (SHA256 4dc4b449707e711c17c9091dcffeb44d55eed9bf2fb6abead876464efdd161e5) and Web-only cutover/rollback helper (SHA256 afb3055ee78eaa7da9147a43701f619ab8abb5a22fc8fa1cb05c6cd68a392f33) prepared, not root-executed. Production still S6; frozen S7 unwaived, PR #1065 Draft.

### 2026-10-11 — P4/P8 M1B Current Review + Sonar modal UI refinement; source PASS, root stage pending

- Exact executable source cee42cc16e7e41e54b0a9df23cf5c53f38c09354; baseline active S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be. The earlier M1 b9ad163 root-staged release is superseded, NOT deployed, avoid two consecutive Web cutovers.
- Corrected nested Sonar modal scrollbar to one body-only scroll at desktop/mobile with fixed header/footer; 16s terminal failclosed Step DATA_UNAVAILABLE on stalled badge (late verified evidence only same symbol). Current Manual Review MBL/STRK/CHIP unchanged, no new READY/entry authority. Exactly 6 static file deltas of 53 Web source closure, app.py/pyc unchanged.
- 354/354 broad regression PASS, modal scroll browser 4/4, stalled badge fake-time browser PASS, M1 current review browser 4/4, three coin 3/3, cutover guards 4/4 PASS. Root-stage read-only source parity PASS; root stage and production Web cutover pending operator. Runbook: docs/operations/P4_P8_M1B_COMBINED_SONAR_MODAL_SCROLL_BADGE_ROOT_GATE_20261011.md.

### 2026-10-11 — M1B root-owned release independent QA PASS; controlled cutover pending operator

- Root operator supplied PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER. Independently verified exact SHA cee42cc16e7e41e54b0a9df23cf5c53f38c09354 and rollback S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be, 53 Web source paths/six pinned changed static hashes, unchanged Macro P1 app.py/bytecode, root owner/trust/ACL and live S6 FRESH. No production restart/cutover.
- Root-release trusted Python HTTP health/live-root/six served assets, nine symbol histories, and four current Workspace GET PASS. Browser from immutable root release: Current Manual Review 4/4 and MBL/STRK/CHIP 3/3, Sonar modal one scrollbar/16s fail-closed 4/4, S6 historical timeline/P2-P3 Board/Priority-4 STEP/OPEN 4/4, S4 upper trio 4/4. Focused Positions showed unavailable in staging, no active-row Edit/Stop test fabricated. Earlier broad source regression 354/354 PASS, controlled cutover safety guards 4/4 PASS.
- Exact pinned Web-only root preflight/deploy/rollback operator command documented in docs/operations/P4_P8_M1B_ROOT_RELEASE_QA_AND_CONTROLLED_CUTOVER_20261011.md; script SHA256 d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2. Root preflight/deploy NOT executed as of this record, production still S6. Frozen S7 unwaived, no trading mutation, PR #1065 Draft.

### 2026-10-11 — P4/P8 M1B controlled production Web cutover and end-to-end QA FINAL PASS

- Exact root-staged Git code cee42cc16e7e41e54b0a9df23cf5c53f38c09354 is now active Web production (rollback S6 d664c3428b4a3a5be096d33f5d6ea4ae2ae645be preserved). Operator PASS_P4_P8_M1B_CONTROLLED_WEB_CUTOVER and TRADING_MUTATION=NO, followed by independent active/FRESH Web PID 1495469, source 53/6 root parity, same backend app.py/pyc, two health checks.
- Live production read-only browser four widths 1440/1200/768/390 PASS for Current Manual Entry Review, historical 80-row pagination, modal single-scroll and failclosed 16s badge, Priority-4 STEP/OPEN, P2/P3 six-column Board, S4 Live Alert/Focused/Movers (Edit/Stop dialogs inspected no submit); MBL/STRK/CHIP 3/3; no fabricated READY, BUY, SL/TP. Source regression 354/354 PASS and 4/4 controlled cutover guards.
- Full canonical runtime evidence, source limitations and private screenshot paths: docs/operations/P4_P8_M1B_PRODUCTION_POSTCUTOVER_FINAL_VERIFIED_20261011.md. FINAL_STATUS=PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW. PR #1065 remains Draft/unmerged; frozen S7 unwaived, no BS/Sonar producer/Generation/PAPER/BE/LIVE changes.

## 2026-10-27 — Revert PR #1703 after owner existing-only governance gate
- Revert merged PR #1703 / `8aa468daec6e193314f8c9e68340c3a1a57e3dd4`.
- Mandatory canonical governance rejects three newly added runtime modules under the 24-Oct owner hard freeze.
- Attempted inert deployment was rolled back after one successful natural cycle; BS returned to `71b1c5f4f5f5d4c35106d616a27a9cec5134c208`, Web to `web-m36-coherence-5fd40ed9-20261026`.
- FAST 1m / SWING 1W observational flags were never enabled. PAPER/Telegram/BE/LIVE authority unchanged.
- Future repair must reuse existing module files in-place and pass governance + documentation-sync before merge/deploy.

## 2026-10-27 — M37 1m/1W existing-owner in-place repair
- Reimplements the reverted PR #1703 observation logic only inside existing runtime files; no new runtime module, service, timer, scheduler, or sidecar state owner.
- Optional FAST 1m and SWING 1W observations attach to the existing M19 packet and project read-only through existing M37 Candidate Reconciliation.
- Both runtime opt-ins remain OFF by default; READY/PAPER/Telegram/BE/LIVE authority is unchanged.
- Focused S1-S4/M19/M37/S11 regression and canonical governance are required before release.


### 2026-10-27 — M37 S6 inert production acceptance
- PR #1705 merged as `4ae15ca3d6e7310005ad114c8eab4fc5303f2459` and deployed through the existing Unified BS release pin plus existing Web pointer.
- Natural timer cycle completed success/0 in about 128s; Web FRESH; M21 retained canonical authority and live_order_change=false.
- FAST 1m and SWING 1W switches remain OFF, so no conditional observer request ran in the accepted cycle.
- Rollback receipt: `/opt/bottrade-spot/rollback/m37-inplace-4ae15ca3-20261027T020211Z`.


## 2026-10-27 — Bound M37 optional broker work below M19 parent timeout
- FAST 1m observer cap reduced from 3 to 2 and SWING 1W from 2 to 1.
- Combined optional UDS kline maximum is now 3 requests; with the existing 12s UDS timeout this is 36s worst-case broker wait by count, below the existing 60s M19 parent timeout.
- Both production observer flags remain OFF; no READY/PAPER/Telegram/BE/LIVE semantics changed.


### 2026-10-27 — M37 S7 broker-budget deployment acceptance
- PR #1707 merged/deployed as `0fbe6f5e19e4ea983833e40c9e4504fa4413578c`; natural Unified BS cycle completed success/0 in about 139s.
- FAST/SWING observer request cap is 2+1; both runtime flags remain OFF.
- Real UDS transport probe completed 5 requests in 6024.734ms with HTTP200; production G1B sender remains direct-mode / live_quota_governor=false, so observer activation remains HOLD.
- Rollback receipt: `/opt/bottrade-spot/rollback/m37-s7-budget-0fbe6f5e-20261027T022816Z`.


## 2026-10-27 — M36 discovery stagger V2 before FAST observer activation
- Natural baseline cycle with both observers OFF reproduced a 404.232s Pure+Fresh heavy collision.
- Existing stagger trigger tightened from Pure age 9m to 5.5m and proactive Fresh max-age from 8m to 3m; normal 12m freshness remains unchanged.
- Corrected S7 documentation: G1B production attestation is not a blocker for the current DEV public-market UDS observer path.
- FAST/SWING runtime flags remain OFF pending natural cadence acceptance.


### 2026-10-27 — M37 S8 stagger V2 first natural acceptance
- PR #1709 merged/deployed as `8e5ad3e782005fdac351fb6912be377aabf8eb12`.
- First natural V2 cycle completed success/0 in ~188s; Pure stayed fresh at age 11.244m while Fresh proactively refreshed at max-age 3m from 10.081m to ~0m.
- FAST/SWING flags remain OFF. FAST activation is waiting only for the next natural heavy-Pure cycle to prove no repeat Pure+Fresh collision.
- Corrected boundary retained: G1B production attestation is not a blocker for DEV observer activation.


### 2026-10-27 — M37 S9 FAST 1m controlled DEV activation accepted
- FAST 1m observer enabled on existing release `8e5ad3e782005fdac351fb6912be377aabf8eb12`; natural M19 evidence for SOLVUSDT projected to M37 as exact observation-only with no READY/PAPER/Telegram/BE/LIVE mutation.
- Steady FAST cycles completed success/0; latest sampled post-session cycle was 115.102s.
- SWING 1W was restored OFF because no exact SWING candidate existed and its attempted acceptance cycle failed upstream in Fresh Rotation before M19.
- Current boundary: FAST ON; SWING OFF / WAIT_NATURAL_EVIDENCE_SWING.


### 2026-10-27 — M37 S10 SWING lane natural-evidence audit
- Historical M19 ledger confirms 42 real SWING events (OSMOUSDT), including one QUALIFIED event on 24 Oct; the SWING path is not architecturally dead.
- No post-24-Oct lane-rule regression was found; the only relevant evidence-owner change was bounded concurrency with serial identity publication.
- Current OSMOUSDT returned under a new exact generation classified FAST/PULLBACK/PULLBACK_EXPANSION, proving lane ownership remains generation-specific rather than stale.
- No SWING rule was loosened. FAST remains ON; SWING remains OFF / WAIT_NATURAL_EVIDENCE_SWING.


## 2026-10-28 — ISSUE-OSMO closed with no code change

- Replayed exact OSMO `UO-8536483c261229ef7faa / UG-12f9790951868d6b84c1` on production release `eca183a9...`.
- Resistance did clear, but no exact causal boundary combined resistance PASS with valid execution structure. The closest sub-3% drift boundary still had 5M HH/LL and 15M LH/LL.
- Later 5M improvement occurred with 15M still LL and drift already >=3%; R1 anti-chase remains the correct independent blocker.
- ANIME initial-resistance negative control remained blocked.
- Outcome: `BLOCKED / NO CODE CHANGE`; no executable deploy or authority mutation.


## 2026-10-28 — ISSUE-TREE closed without trading code change

- Exact TREE `UO-194b60eb0c1816747db2 / UG-56b76fa724c5bd615960` reconstructed across 29 closed Binance Spot 5m boundaries using the deployed `eca183a9...` M13 owner.
- Contrary to the old persistent-WAIT hypothesis, S5 correctly identified HH/HL `EXECUTION_READY_NORMAL_RETEST` at 22:45Z, 22:50Z and later points after resistance PASS, still below the 3% drift ceiling.
- Six S4+S5 PASS/sub-3% boundaries retained only +0.220–1.151% remaining first-zone room; micro risk/independent M13 and M18 gates remained unqualified. When both gates later recovered at 00:35Z, drift was already +5.160% (R1 anti-chase).
- Numeric historic RS slopes were not in the old M9 event journal; S6 diagnostic is not asserted as exact full-chain replay. Production-source regression: **81 PASS**. No code patch/deploy, no READY/PAPER/Telegram/BE/LIVE mutation. `BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`.


## 2026-10-28 — ISSUE-NIL threshold-boundary replay closed (no code change)

- Exact NIL generation QIN `NO_REVIEWABLE_MATCH` is contract-consistent: 1H RS +0.93435 below FAST_PULLBACK +1.0 pp AND 5m EMA13 hold <4; 1H RS acceleration is evidence, not promoted Strategy Matrix authority.
- Production M13 replay confirms independent 15m LH/LL `WAIT_15M_STRUCTURE_RESET`; first-zone room +0.922% and effective R:R proxy 0.628R at 0.08924 reference.
- 20 selected QIN exact-generation cases, 18 valid same-window market-context, nine near 0.7–1.3pp RS: 24h outcome labels mixed both sides of rule; no systematic policy defect proven. Two stale M9 contexts excluded.
- Production-source VPS regression **98 PASS**, direct Strategy Matrix controls **8/8 PASS**. Receipt in stable ops audit root with SHA256 documented in Entry Quality closeout. No source/deploy/timer/READY/PAPER/Telegram/BE/LIVE change. Status `BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE`. ONT pending, not started.


## 2026-10-28 — ISSUE-ONT exact-episode replay closed (no code change)

- New ONT `UO-ea1db2bffa243473a793 / UG-3116ebf36a2fc6623d9a`: M18 correctly becomes ENTRYABLE at 0.0484; exact QIN matrix 11/11 rejection arrays replayed without any matching cell (1h RS +0.191932 pp <1.0 FAST_PULLBACK). M19 correctly WAIT_LANE_EVIDENCE; 15m LH/LL and active resistance independently fail entry timing.
- Old ONT `UO-651380710ae21dbee52b / UG-63279aab26d3b2891789`: current M13 closed-bar replay still DEEPER_STRUCTURAL_ANCHOR_CANDIDATE/HIGH_MICRO and 5m LH/LL; historical M18 WAIT_RETEST legitimate. No cross-episode identity join or retrospective READY.
- Same QIN cycle positive owners CVC FAST_BREAKOUT, ETHFI FAST_PULLBACK and ZEC MEDIUM_PULLBACK. Production-source VPS targeted tests **164 PASS**, six exact source parity PASS. Full receipt SHA in Entry Quality closeout.
- **Decision: BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE.** No policy/threshold adjustment, executable redeploy, PAPER, Telegram, BE, LIVE or READY mutation. MEDIUM/SWING/EXIT pending.


## 2026-10-28 — ISSUE-MEDIUM single-owner arbitration/quality closeout

- Corrected premise: MEDIUM does produce qualified and canonical READY signals; four exact OID+Generation chains INIT/BARD/SCR/SYN verified from 22–28 Oct, without relying on an M21 lane field.
- Frozen 09:00 UTC historical QIN: 374 FAST+MEDIUM collision events / 103 Generations. Existing V2 Arbitrator: 346 FAST owner, 28 incompatible-family no-owner; **374/374 exact replay PASS**. In 12 sampled Generations, 6/8 collision cases had supportive MEDIUM 4H/1H but only 2/8 jointly passed S4+S5; both were already FAST M19 qualified.
- DODO +25.28% and BANK +11.71% subsequent 4h highs are outcome labels, not proof of executable superior MEDIUM entry. 11/12 four-hour and 6/12 24-hour windows complete; no actual fill, close, hold-duration or paired lane expectancy established. INIT/HUMA latest market-context lag and BARD cross-context handoff explicitly recorded.
- Active-release relevant pytest **136 PASS**, 6/6 source parity, 3/3 direct owner controls; receipt and SHA256 in Entry Quality doc. **BLOCKED / NO DEFECT PROVEN / NO CODE CHANGE**. No threshold, priority, new owner, source deployment, READY/PAPER/Telegram/BE/LIVE effect. SWING/EXIT pending.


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
