# BOTTRADE-SPOT — P8-S16 Historical Regression Contract Reconciliation

Date: **2026-10-10 WIB** (one bounded repair session, approx. 05:48–06:00 WIB).

**Status: TEST-CONTRACT REPAIR PASS / EXTENDED REGRESSION 500 PASS, 1 FAIL / RELEASE GATE BLOCKED / NO MAIN MERGE / NO DEPLOY.**

## Preconditions / frozen boundary

- Repo `Shingiwoo/bottrade-spot`, starting Draft #1060 `0f04a2a088933f40c8cd0b244e7ff3f0f0dba868`. Main `1b589bf4b06f613958e9875bc47627138b9cc4e6` at session read; P1 #1057/P2 #1058/P3 #1060 remain staged Draft (main ancestry already integrated to P3 in S15).
- Source of truth: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` and S14/S15 Git receipts. No new trading authority, service, schema or execution flow.
- All edits in this session affect only **historical pytest files and this release note**, not an application source file. Production loopback Web returned HTTP 200 before repair. No producer/BE/PAPER/READY/Telegram/scheduler modifications, no runtime reload.
- Dependencies installed into isolated QA target; tests run on temporary branch checkout outside the active runtime. No Binance exchange contract or order behavior changed; this test-only repair required no API modification.

## Why the prior 18 failures were not 18 current application defects

Prior S15 bounded 60-file run: **424 passed / 18 failed** (stop at #18); identical 18 failure IDs on P3 before and after merging main.

The tests still asserted retired versions or design phases. S16 updated their assertions to the **existing** V4 behavior, with semantic safeguards retained:

1. Candidate Workspace `candidate-workspace.js?v=p3-copy-evidence-v4-20261009`, `candidate-workspace.css?v=lwc1a2`; updated old alert3a1/lwc1a1 literals and server-evaluated P7 alert title, without removing backend-only Binance or no-execution checks.
2. ROOT `app.js`/`app.css` single paired `spot-live-ui-p3-s14-20261010` version, not old custom1a1/focused-link-detail-v1/10a35 tokens; older release scripts remain unchanged and still asserted for their historical internal safety guards.
3. Chart-only Workspace shows explicit `CURRENT PLAN GEOMETRY = NOT VERIFIED` and no Entry/SL/TP; keeps exact future plan identity gated, observational rows source-only, READY/PAPER source strict `require_exact_identity=1` and tuple-completeness test.
4. Existing `async deleteAlert(id)` is tested with `await` and a mock server-sync acknowledgment: ARMED cannot delete; failed DELETE sync retains row; successful DELETE removes terminal row. No extra production call.
5. Focused Positions responsive `ops-trio` scroll is local, keyboard-accessible with `role=region` and `tabindex=0`. Historical “no horizontal scroll anywhere” assertion superseded by P3-S14 visual collision repair; still asserts narrow table and safe action controls.
6. Custom Signal feed reflects the already present **schema 1.2.0** (Custom Plan V2), not 1.1.0; no schema implementation change.
7. BTC-resilience glossary and Rotation description assert current read-only/fail-closed meaning; Gainer/Loser copy checks current per-window top-10 icon/button, clipboard error manual-fallback contract. No trading/promotional authority changes.
8. Web Performance terminal fields: test signal fixture now includes explicit `execution_tp1_hit` based on fill, so TP1 percentage cannot be inferred from historical `highest_tp_hit` alone. Evidence test retains economic-position-state precedence over legacy position_state. Performance asset `performance.js?v=10b5` asserted.
9. Sonar read-only Live UI tests assert same-current V4 asset token instead of historical `10a40`/`10a35` while retaining pulse-only and mobile layout checks.
10. PAPER status: earlier test assumed the legacy RC1 owner must always be READY owner. Phase8D code and other tests explicitly support cutover. Updated invariant checks **exactly the active** `ready_authority_owner` (legacy or new), including matching `v4_paper_canonical_ready_owner` and `legacy_ready_owner_superseded` booleans. Paper ledger ownership still separately asserted; no activation or production authority modified.

## Test receipts

- Targeted migrated Workspace/Alert/Focused/BTC 10-file set: **103/103 PASS**.
- Performance/Observation/Sonar four-file subset: **25/25 PASS**.
- PAPER rearm specific suite: **12/12 PASS**.
- Final P1/P2/P3/FUI/Custom Plan focused selection: **234/234 PASS**.
- **Extended 60-file Web/Candidate/Focused/READY/Custom/PAPER selection: 500 passed, 1 failed (NOT PASS)**. The earlier S15 selection stopped at 18 fails with 424 passes, so these totals do not imply full-repo coverage or 76 code defects fixed.
- JS syntax check app.js and candidate-workspace.js: PASS; Python compile of app/reconciliation/tracker: PASS; `git diff --check`: PASS. **Application code files modified: 0.**
- Full project contains approximately 696 `tests/test_*.py` files; full-repository regression still NOT RUN.

## The unresolved **hard blocker** — S7 frozen replay

`tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly` remains FAIL. Forensic comparison shows the frozen replay payload/controls are otherwise consistent, but `source_manifest` does not reproduce. Two concrete changes matter:

- `research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json` **actual SHA256** `2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f`
- S7 frozen manifest **expected SHA256** `e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e`
- `candidate_source_sha256` contains seven hashes that differ from old frozen values; all **seven newly generated SHA values match the actual current source bytes**. Do not call this a resolved provenance issue; candidate-source drift does not justify silently accepting changed PR916 frozen evidence.

**Decision: leave exact frozen test FAIL.** Do NOT overwrite either fixture, remove the exact hash gate, loosen replay comparison, reset sample evidence, or promote any READY policy in S16. A later **separate causal provenance audit** must explain the PR916 fixture change from Git history/commit, determine whether frozen evidence needs an explicitly approved new immutable version, and rerun holdout/replay with reviewed hashes. This is outside UI source-only authorization.

## Remaining release gates

- S7 frozen checksum mismatch: open, non-waivable.
- Complete review and promote stacked PR #1057 → #1058 → #1060 only after proper owner approval and full dependency gates. S16 only alters tests/docs on P3 Draft.
- 696-file full project regression + exact approved-sha Chromium/release smoke still pending, as is a true natural READY executable quote/size/depth/freshness positive acceptance.
- Web-only production deployment receipt/runtime parity/rollback not claimed; production intentionally unchanged.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S16_HISTORICAL_TEST_RECONCILIATION_20261010
SECTOR_OWNER=WEB_PRESENTATION_QA
CHANGE_TYPE=PATCH_HISTORICAL_TEST_CONTRACTS_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=15_LEGACY_PYTEST_FILES,P8_RELEASE_RECEIPT
EXPLICITLY_UNCHANGED=BS_READY_STRATEGY_PROFILE,PAPER_RUNTIME,BE,LIVE_ORDERS,TELEGRAM,SCHEDULERS
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED_IMPLEMENTATION
SCHEMA_VERSION_AFTER=UNCHANGED_IMPLEMENTATION
RESEARCH_EVIDENCE=UNMODIFIED
HOLDOUT=NOT_REGENERATED
FORWARD_VALIDATION=NOT_RESTARTED
ROLLBACK_TARGET=0f04a2a088933f40c8cd0b244e7ff3f0f0dba868
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

Final verdict: **P8-S16 HISTORICAL-TEST REPAIR VERIFIED; P8 GLOBAL RELEASE BLOCKED BY S7 PROVENANCE MISMATCH.**
