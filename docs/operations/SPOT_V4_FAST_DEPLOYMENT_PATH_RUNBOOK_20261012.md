# BOTTRADE-SPOT — Fast Deployment Path Runbook V1
Date: 2026-10-12 | Change ID: SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_V1_20261012 | DOCS ONLY / NO DEPLOY

Precedence: README Goal Lock, Final Architecture Freeze 2026-10-09, Sector Registry, System Contract, Change Control, actual Git/runtime SHA and operator rollback controls.

## 0. Single-operator standing release authorization (15 Oct 2026)

The owner has adopted [Single-Operator QA-to-Release Policy](../canonical/SINGLE_OPERATOR_QA_RELEASE_POLICY_V1_20261015.md). This newer canonical rule supersedes older procedural wording below requiring an independent reviewer, a second operator, Chat B/C handoff or repeated explicit approval for an already requested R1 observation-only Web deploy. Local exact-SHA PASS plus affected scope isolation, trust, tested rollback and runtime smoke = **GO**; deliver the change instead of circulating it for approvals. When Web HTML/CSS layout assets are unchanged, missing headless browser installation is recorded as `BROWSER_VISUAL_UNVERIFIED`, not a release stopper once deterministic static/DOM, API and negative tests pass. No paid CI.

This is NOT a blanket exemption for failed tests, root access restrictions, missing rollback or unsafe changes to trading writers. R2 still needs coherent backup/restore and actual writer safety. BE/LIVE funds/orders remain blocked without a separately explicit request and exchange protections. Do not open credentials. One owner can execute and close a release without another GitHub username. Three <=20-minute repair sub-sessions may form one owner-approved 60-minute work block.

## 1. Frozen system and active runtime

```
Binance Spot OHLCV/BTC/USDT.D/macro
 -> Unified BS Discovery (Pure BS, Fresh Rotation, FAST Strength, Sonar)
 -> Unified Opportunity (opportunity_id+episode_index)
 -> Market Context Phase2 (rotating snapshot market_context_id)
 -> FAST/MEDIUM/SWING, existing 14 strategy cells and SMC geometry
 -> Phase3 invalidation -> Generation -> Entry -> Qualification -> TP/SL/Exit
 -> ONE Canonical READY + immutable BS plan
    -> Signal Dev PAPER / Telegram / Web
    -> separately authorized BE handoff (not allowed by this document)
 -> existing Research, replay, outcome measurement and policy review
```

The architecture has 12 frozen logical component groups; 8 movement stages and 14 SMC chart pattern labels are observational, distinct from 14 Strategy Matrix cells. No new engine, scheduler, owner or service.

Git unit templates and recent nonsecret VPS checks: /home/coin_screener_v4_0_0_rc1_1/app contains legacy source; sibling research contains mutable state. spot-v4-unified-bs-v1.timer starts root oneshot spot-v4-unified-bs-v1.service approximately each 5 minutes; its orchestrator is scripts/spot_v4_strategy_matrix_shadow_v1.py. spot-v4-canonical-signal-dev-paper-v1.timer starts root PAPER consumer approximately once/minute. Templates reference secret EnvironmentFiles; do NOT open them. Runtime SHA and timer state must be reverified at release time, not assumed from Git.

PR #1131 modifies shared screener_v33/smc.py, Native HTF, Phase3/Generation, Unified Opportunity and existing root orchestration. Stage research-only receipt mode is scripts/spot_v4_unified_opportunity_v1.py --stage-receipts-only after Phase4. Stage WATCH does not authorize READY or old Stage carryover. Changing common root source is NOT an isolated hotpatch.

## 2. Deploy classification (one class per request)

| Class | Effective change | Gate/outcome |
|---|---|---|
| R0 ISOLATED | Git/worktree/offline causal replay and temporary state; no active source/writer | Exact SHA, targeted QA and reproducible receipt. DONE_ISOLATED_ACCEPTANCE, never 'deployed'. |
| R1 OBSERVATION | GET-only Web / isolated read-only presentation; no affected shared BS imports or trading state | Exact transitive file allowlist, GET safety/local DOM-CSS/API negative tests (real-browser visual optional if layout assets unchanged), trusted source and rollback; standing single-owner authorization supersedes repeated approval. No unrelated S8 producer gate. |
| R2 SHARED PAPER | Active root-run BS/Stage/SMC source, Phase2/3/Generation, READY or Signal Dev PAPER writers | Exact reviewed Git SHA, S7 and related tests, affected writer scope/quiescence, coherent backup and isolated restore of affected state, root-trusted code/venv, LIVE hard-block, explicit operator-approved reversible cutover, runtime SHA parity and natural cycle. |

Class depends on ACTUAL executable imports/state writes, not label 'research-only' or 'PAPER'. No broad stop of Futures, A2, Web or cron without verified affected write-path intersection.

## 3. Fast release transaction — seven steps

1. **Fix goal:** exact desired behavior, current main SHA, candidate SHA, active deployed SHA, rollback SHA.
2. **Bound scope:** R0/R1/R2, changed files AND transitive imports, affected writer/state owner only.
3. **Reuse proofs:** previous matching exact-SHA QA, accepted S7, P0.12B and snapshots; rerun only required changed-path regression. No paid GitHub Actions.
4. **Preflight once:** pinned root-trusted release and original timer state, clear state allowlist, restore/rollback proof and independent auto-resume. If sudo/root needed, prepare ONE exact SHA-verified command for operator; never access API keys, .env, secrets or token values.
5. **One cutover if allowed:** after verified QA and existing standing owner authorization pause ONLY identified affected jobs; drain and verify quiescence; atomic source switch; preserve ledger/dedup and unrelated running units. No indiscriminate tar/rsync over legacy app.
6. **Real acceptance:** verify interpreter and 6+ relevant module hashes, real next cycle, source timestamps, no duplicate PAPER/Telegram, WATCH-only Stage if event exists. If no natural event, WAIT_NATURAL_EVENT; never simulate a READY.
7. **Close/rollback:** deployed SHA + receipt + Git docs, or ONE PROVEN BLOCKER and ONE NEXT ACTION. Restore original affected timers and code if failure; do not restore stale ledger blindly.

Each repair sub-session remains <=20 minutes including tests and Git; owner authorizes one up-to-60-minute block formed of three sub-sessions. Stop repeating already finished audits and stop creating L3.10 or new validator phases without an actual defect. Chat B/C labels do not constitute permission gates.

## 4. Current SMC/L3 status: 2026-10-12

Main at creation 475ec18b48fa156688e994411281fe334368bac0; candidate Draft PR #1131 previously at 70258a96dcb35036ae17a23994607e130d960be5. Still requires live SHA recheck and independent production approval.

R0 sealed offline archive from Git 9e139f27cd059fe4ff0ce2841b7f98401fb01225: /mnt/spot/ext/tmp/spot-s8-p012c-l3-isolated-acceptance-20261012/spot-chatc-l3-pr1131-9e139f27cd05-source.tar.gz, 2851 files, 7,309,327 bytes, SHA256 1a8e096d62e61bbdf4898be85507d521960e679ba2f94140c2e6688f23db91f8. Source is NOT running and never extract directly into active app. Existing 461 PASS targeted acceptance from previous source SHA; no fresh deployment tests implied.

P0.12B operator 2755-file same-device coherent checkpoint + isolated restore PASS previously. Don't redo absent material scope change; it does not prove writer quiescence or off-device DR. P0.12C authentic current root cron: 10 root-user jobs/22 references, all 10 UNRESOLVED/opaque, 0 vetted executable, actual effective write-set UNATTESTED. Wider earlier cohort of 17 is not the same set. No proof of Spot intersection and no proof of separation. S8 SHARED R2 cutover = NO-GO.

**STOP more root cron marker/basename/resolver iterations.** Only useful next R2 action is authenticated scheduler owner/write-set disposition of affected jobs OR explicitly approved selective bounded maintenance of positively identified affected writers with drain, auto-resume and rollback. If no job can be identified, never stop global cron or overwrite shared code. Unrelated R1 observation may still proceed if actual import isolation proven.

## 5. Standard report

```
OBJECTIVE=
RELEASE_CLASS=R0|R1|R2
MAIN_SHA=; CANDIDATE_SHA=; ACTIVE_SHA=; DEPLOYED_SHA=
ACTUAL_AFFECTED_IMPORTS_AND_WRITERS=
REUSED_RECEIPTS=; TARGETED_TESTS=
ONE_PROVEN_BLOCKER=; ONE_OPERATOR_ACTION=
ROLLBACK_SHA=; RUNTIME_PARITY=; NATURAL_CYCLE=
PAPER_SAFE=; LIVE_ORDER_CHANGE=NO
FINAL=DONE_DEPLOYED_AND_VERIFIED|DONE_ISOLATED_ACCEPTANCE|BLOCKED_ONE_PROVEN_CAUSE
```

This runbook is documentation; it neither authorizes cutover nor mutates runtime, timers, READY, PAPER or LIVE.

## 6. Mandatory PAPER_NEW_EPOCH / PROD_LIVE selection (2026-10-12)

See [Permanent PAPER/LIVE Deployment Policy](../canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md) (`SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`).

- **PAPER_NEW_EPOCH:** fresh actual source confirms active PAPER positions=0 and active signals=0. Operator approves bounded archive of old SIGNAL DEV signal/trigger/journal state and creation of separate epoch under same owner, with no historical rewrite or old-signal admission. **Never reset Telegram public IDs and delivery dedup**, preserve history read-only and provide deterministic rollback. Use exact SHA and one real cycle. Do not redo all S8 state migration by habit; classify what actually changes.
- **PAPER_CONTINUOUS:** any active PAPER position/signal or non-zero state ambiguity. Preserve lifecycle. Never pretend that a zero active count from an earlier snapshot still applies.
- **PROD_LIVE:** any actual Binance/exchange funds, open orders, OMS execution or BE LIVE. Never reset live journal, accounts, orders or positions. Deploy reviewed exact SHA/tag with account/order reconciliation, idempotent restarts, protections/TP-SL and approved rollback. Refer to `Shingiwoo/bottrade`'s controlled-by-tag practice, not its paths/scripts.
- **Critical cross-reference:** Source Draft PR #1131's Stage WATCH recorder is an existing root-run shared BS import, so a PAPER ledger freeze does NOT by itself authorize applying that shared source. Determine real writer effect rather than running broad cron scans or inventing a new endless audit.
- Single blocker per session, targeted tests, 20 minutes, Git updates, and one exact operator command for privileged steps.

