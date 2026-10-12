# BOTTRADE-SPOT — Permanent Deployment Policy: PAPER Epoch and Production LIVE V1

**Date:** 2026-10-12 WIB  
**Change ID:** `SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`  
**Scope:** Every future BOTTRADE-SPOT deployment/release; no change to running systems by this document.
**Primary source:** `Shingiwoo/bottrade-spot`. 
**Reference only:** `Shingiwoo/bottrade` repo, `AGENTS.md` and `deploy/vps/DEPLOY_MODES.md` / `controlled_deploy_by_tag.sh`: use exact-version deployment, **scoped** tests, explicit runtime acceptance and controlled rollback; DO NOT copy BotTrade's Docker paths, engine scripts or tag conventions blindly into Spot.
**Precedence:** README Goal Lock, Final Architecture Freeze, Sector Registry, System Contract, Change Control and S7/S8 protections; this policy clarifies a pragmatic PAPER release, NOT blanket authorization for source/trading mutation. Repo-wide no paid GitHub Actions and 20-minute engineering sessions remain in force.

## I. One release decision — 4 modes (must choose before auditing)

| Mode | Data/operational condition | Required state treatment | Minimal release proof |
|---|---|---|---|
| `RESEARCH_OFFLINE` (R0) | No active runtime code or state modified | Existing source fixtures, isolated temporary worktree only | Exact Git SHA + scoped tests; **not deployed** |
| `OBSERVATION_ISOLATED` (R1) | Web/GET/read-only source *truly independent* of BS/READY/PAPER executable imports and writable paths | No trading state migration | Scoped component QA, source/rollback parity, one smoke check |
| `PAPER_CONTINUOUS` (R2) | PAPER has active positions/signals OR its existing lifecycle must remain continuous | Keep entire active PAPER ledger/lifecycle/dedup; migrate in place with compatibility | Exact-SHA tests, affected-writer drain, compatible state, rollback and next cycle |
| `PAPER_NEW_EPOCH` (R2) | Fresh current check proves **zero active PAPER positions and zero active signals**, and owner explicitly approves a fresh epoch | Immutable archive legacy PAPER; new isolated activation watermark/epoch; retain historical read access and protect Telegram dedup/public IDs | Archive+manifest, fresh-state noncollision, no retroactive admission, real cycle + rollback |
| `PROD_LIVE` (R2+ BE boundary) | Any actual exchange trading/real money, or order authority enabled | **NEVER reset active order/position/ledger state**. Treat exchange as live source of truth and reconcile first | Exact immutable release/tag/SHA, approved maintenance, consistent DB/state backup, OMS/order/fill/reconciliation, idempotency, rollback and live postdeploy health |

The five modes above are classified by **actual side effects and affected imports**, not by file name, output labeled research, or the user's shorthand "PAPER". A Stage research-only recorder inside the existing root Unified BS orchestrator is **R2 executable impact even though its outputs are WATCH-only**. No mode silently modifies the trading strategy, READY owner, BE, LIVE or Binance order settings.

## II. PAPER_NEW_EPOCH — simple archival rollover, no historical rewrite

**Use only if current checked source status at cutover confirms active_position_count=0 AND active_signal_count=0.** Cross-check per-signal persisted objects/triggers and current lifecycle state; if contradictory or missing → use `PAPER_CONTINUOUS` or fix the one discrepancy. Do not assume a past screenshot remains current.

1. **Pin one exact vetted Git SHA** and record deployed old SHA, original active timer(s), state root and expected PAPER mode. Reuse applicable previous regression, S7/source QA and recovery tests if exact affected bytes/scope unchanged.
2. **Quiesce only the actual Signal Dev PAPER writer(s)** with a bounded and reversible operator-authorized pause, wait for oneshot and child drain. Do not stop global cron, unrelated Web/A2/Futures or every Spot timer. If shared Unified BS code or S8 root is also changed, its **own affected-writer/rollback contract still applies**. Paper rollover does not magically prove S8 shared-code cutover safe.
3. **Freeze old PAPER epoch**: snapshot existing Signal Dev signal/trigger journals, ledger, terminal files and activation watermark; make immutable/read-only or retain a verifiable versioned protected archive with per-file SHA manifest, original source SHA and cutoff. Preserve originals until the archive and isolated read/restore test PASS. **No delete, truncate, modify historical TP/SL or rewrite prior STOP_FIRST.** Record archive location and a stable epoch ID.
4. **Start a new PAPER cohort in a separate epoch namespace/state root** through the existing Signal Dev owner and existing scheduler (no new daemon/engine/scheduler); set **nonretroactive** activation watermark at cutover and ensure it admits only new exact canonical READY generations issued after it. Never replay terminal old signals as fresh, or reuse historical Generation/plan hash as new. If existing owner cannot select an isolated epoch without altering code, implement and test only the **smallest explicit owner integration**, never pretend that moving a directory alone creates valid configuration.
5. **Telegram state exception:** keep the existing public signal ID namespace, delivery/dedup and already-sent message mapping safely preserved or bridge them to the new epoch with a verified monotonic public ID allocator; do **not** reset these to empty, replay old sends or open private route/token contents. The new epoch must not emit old notifications again. Private metadata may be copied by a vetted operator-only helper without showing contents.
6. **Deploy exact SHA via Git-first trusted source**, selected release/rollback contract; do not extract tar into live app or mutate secret .env. Startup uses existing unit; check PAPER/LIVE hard blocks, import/module hashes and fresh epoch linkage.
7. **One native cycle + acceptance**: process exits 0, source hash parity PASS, PAPER active counts consistent, no duplicate public ID/Telegram delivery, no past READY admitted retroactively, previous epoch still readable. If no natural new signal, declare `DEPLOYED_WAIT_NATURAL_EVENT` rather than forcing a READY.
8. **Rollback** to previous exact source/epoch pointer and original timer state. Avoid rolling back to old ledger content over a newer active epoch; if the new epoch emitted any PAPER/Telegram updates, reconcile by epoch ID and delivery IDs before rollback. The archived history never becomes discarded test data.

**Recent reference only (must recheck immediately before cutover):** non-secret Signal Dev `latest_status.json` was read 2026-10-12 and reported `active_position_count=0`, `active_signal_count=0`, `terminal_signal_count=703`. This demonstrates PAPER rollover feasibility, NOT perpetual absence of positions or proof of shared-writer isolation. Preceding P0.12B reported a 2,755-file protected checkpoint + isolated restore PASS; reuse if relevant and still valid. Root crontab probes ending with 10 opaque jobs are not to be endlessly repeated. A missing proof of impact on the *exact changed writer path* requires one narrow disposition or a justified bounded release plan, not another generic scan.

## III. PROD_LIVE — materially stricter than PAPER

For real exchange/live funds, **fresh epoch is never a shortcut for existing positions or order authority**:
- Use `git branch -> tests -> commit -> reviewed exact SHA/tag -> verified immutable release -> controlled deployment -> runtime SHA parity -> health/reconciliation`; no mutable `main` head without pinning, direct VPS source editing, blind compose restart or undocumented tag.
- At T0 reconcile exchange account balances and **all live open orders, conditional orders, positions, fills and protective stop/TP orders** with local OMS/BE journal/state. The system must know who controls outstanding orders. Do not expose API key material; use exchange-provided summaries and redacted proofs.
- Protect database transactions/WAL, order-event journal, dedup/idempotency clientOrderId, external exchange IDs, capital/risk allocations, and delivery/notification IDs with an auditable consistent backup and an **isolated restoration drill** appropriate to the state changes. No ledger reset, no overwrite of more recent exchange fills on rollback.
- Apply **scoped** deployment to API/UI/engine/BS depending on actual executable changes; tests for touched domains only, but **full exchange/order reconciliation is mandatory** if execution/OMS is affected. Trading pause or drain includes the precise order-producing writer, its queue/inflight jobs and recovery path, not simply a running PID.
- Existing positions must remain managed/protected across deploy; ensure idempotent restart and no duplicate live order, cancel/replace or TP/SL placement. Explicit operator LIVE deployment authorization is required, separate from PAPER and source-only QA.
- Accept deploy only when versions, startup, exchange reconciliation, protective orders/SL/TP, health probes and relevant domain evidence PASS. If anything fails, use the exact rollback and **reconcile with exchange again**; never roll back an order ledger blindly.

`Shingiwoo/bottrade` is a useful **reference for by-tag controlled deployment and mode-scoped QA**, but it is a separate product/repo, not a license to run its deploy scripts against Spot or to infer that live is enabled here.

## IV. Stop audit paralysis — finish the deploy task

- **ONE defined outcome** (PAPER old-epoch archived/new-epoch active, or LIVE exact-version stable) → one affected dependency map → reuse accepted QA → one real targeted blocker maximum per session → one operator command if root is needed → controlled deployment → one observed cycle → DONE/rollback.
- **Do not make generic global cron classification a universal prerequisite** for an isolated PAPER epoch reset with no shared-writer/source intersection. A proven/shared affected writer remains an actual gate; unresolved unrelated jobs are follow-up, not automatic gate. If PR #1131 shared root code is deployed, do NOT claim isolated PAPER-only cutover from its WATCH-only semantics.
- Docs-only must not run unrelated pytest/full suite. Scopes that change no runtime are `DOCS_ONLY`, not "DEPLOYED". R1 UI-only tests stay UI-only; PAPER tests stay PAPER plus their actual imports; LIVE touches order tests and exchange reconciliation.
- If source is already reviewed/green, stop writing more Stage validators, staging archives, root basename scanners or PR chains. Finish real deployment once its *specific* owner/writer preconditions PASS, with the same 20-minute session rule.
- **No access to secrets** (API keys, tokens, .env/EnvironmentFile contents, SSH private keys, private Telegram routing); if privileged step requires sudo/root, prepare one vetted, exact-SHA, safely scoped **operator-run command**, not an unapproved root action.

## V. Short completion receipt

```
RELEASE_MODE=RESEARCH_OFFLINE|OBSERVATION_ISOLATED|PAPER_CONTINUOUS|PAPER_NEW_EPOCH|PROD_LIVE
APPROVED_OBJECTIVE=
GIT_RELEASE_SHA= ; DEPLOYED_SHA= ; PREVIOUS_SHA=
ACTIVE_PAPER_POSITION_COUNT= ; ACTIVE_PAPER_SIGNAL_COUNT=
PREVIOUS_EPOCH_ARCHIVE_HASH= ; NEW_EPOCH_ID= ; TELEGRAM_DEDUP_CONTINUITY=
AFFECTED_WRITERS_QUIESCENT= ; BACKUP_RESTORE= ; ROLLBACK_TARGET=
TARGETED_TESTS= ; ACTUAL_NEXT_CYCLE= ; EXCHANGE_ORDER_RECONCILIATION=NA|PASS|FAIL
LIVE_ORDER_AUTHORITY_CHANGE=NO|EXPLICITLY_APPROVED_SEPARATELY
RESULT=DOCS_ONLY|DONE_DEPLOYED_AND_VERIFIED|DEPLOYED_WAIT_NATURAL_EVENT|BLOCKED_ONE_PROVEN_CAUSE|ROLLED_BACK
```

This document itself **does not** freeze, move, reset, delete, alter, deploy or send anything. Any PAPER cohort reset needs a specific operator-approved run, state/archive manifest and one proven safe epoch-switch implementation. The stricter `PROD_LIVE` policy remains effective whenever real funds/orders are in scope.
