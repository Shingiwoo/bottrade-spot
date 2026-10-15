# R1 PR #1203 — WAL Cross-Day History Web Production Release

Date: 2026-10-15 (WIB). **FINAL: DONE_DEPLOYED_AND_VERIFIED_R1_WEB_ONLY**. This receipt does **not** attest R2 Native Stage/Pattern/Lane producer or three-goal program completion.

## Exact source and safety

- Git PR: [#1203](https://github.com/Shingiwoo/bottrade-spot/pull/1203), merged main commit `38fa38f8da52e68a5bb4c142e83e34db993c7db5`. Pinned source tree/release `3dd943e25c188d0944a4aaa26f1914fd3c894fa8`; resolved main merge conflicts only in CHANGELOG, preserving all existing Web source.
- Active Web service: `fresh-rotation-web.service`, localhost `127.0.0.1:8877`, PID **4004030** after controlled root cutover. Exact PID cwd verified at `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/3dd943e25c188d0944a4aaa26f1914fd3c894fa8`.
- Prior known-good Web release preserved for atomic symlink/restart rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/00f66adb26d98fe831c51b214eb7703c54347a3d` (prior PID 3951865).
- **55/55** Git-tracked Web files copied to a root-owned immutable candidate, SHA256 byte-parity proved, no nonroot write; source present only in dedicated Web release. Compared against prior deployed Web: exactly **four** paths changed—`app.py`, `static/candidate-workspace.js`, `static/candidate-workspace.css`, `static/candidate.html`. No changes to BS producer, PAPER, Telegram, BE, LIVE, scheduler, or root trading ledger.
- Standing `SINGLE_OPERATOR_QA_RELEASE_POLICY_V1_20261015` applies for isolated Web-only R1. No unrelated independent-review/second-approval gate; no paid CI, no credential/private key/`.env` content inspected.

## Source and real-data acceptance

- Exact integrated HEAD `3dd943e25c188d0944a4aaa26f1914fd3c894fa8`: 14/14 focused + static history compatibility pytest PASS, `node --check` PASS, canonical governance PASS, docs-sync PASS, diff/check PASS.
- Separate legacy `httpx`-dependent history suite could not collect in the available isolated QA interpreter (`ModuleNotFoundError: httpx`); **no claim that suite passed**. Direct candidate history endpoint and protected Web trusted-interpreter canary were exercised against real Legacy journals instead.
- Verified predeployment **WALUSDT** real 13-Oct WIB day filter: 117 retained journal events, 40 paged, historical timeline 15, genuine Sonar observation at **2026-10-13T07:18:12.971222Z** (`WAIT_RECLAIM → WAIT_RECLAIM`). Invalid calendar day returns 400; no fabricated BUY/READY.
- Trusted staged Web canary: historical date response, source labeling and no-READY assertions PASS.
- Post-switch production HTTP `/`, `/candidate`, `/health`, `/api/v3/live-root`, `/api/v2/candidate-workspace/WALUSDT/history?day=2026-10-13&limit=40` all 200. History API returned 40 rows, bounded 15 cross-day excerpts; new `selected_wib_day` correct, `historical_timeline_authority=OBSERVATION_ONLY`, no READY.
- Served `/static/candidate-workspace.js` SHA256 exactly matches immutable release. Candidate reconciliation 85 rows at this post-cutover sample, 0 canonical READY. Candidate counts are time-varying, not holdout fixed.
- Browser visual 390/768/1200/1440 **not executed on host**; responsive code/static contract unchanged in its existing main layouts, addition scoped to a scroll-bounded history section. Mark `BROWSER_VISUAL_UNVERIFIED`; no fabricated visual PASS.

## R2 remains separate and is NOT silently promoted

Read-only root audit in same session: S8 original Opportunity snapshot evaluated_at `2026-10-13T01:33:25Z` vs active Legacy `2026-10-15T08:45:23Z`; S8 Market Context version 1.7 vs Legacy 1.6; S8/Legacy original Generation snapshots similarly Oct13/Oct15. Active Legacy and PAPER timers were still running; active Web latest produced **0 current Native Stage, 0 Pattern**. R2 `--execute-once` execution had been blocked before VPS dispatch in prior session; this R1 Web deployment **does not run or bypass** that rejected operation.

**Next actual product gate:** bring source-authentic Native Stage/Pattern/Lane from a compatible running BS-owned cycle to the existing read-only Web API. Do not call 101 synthetic/security tests or S8 refresh alone a solution; do not join stale S8 snapshots to current Legacy symbols. No further speculative G2/T stages.

## Closing

`DONE=R1_WAL_CROSS_DAY_WEB_DEPLOYED`  
`TEST=14_PASS + TRUSTED_CANARY_PASS + ROOT_HTTP_PASS`  
`GIT=PR1203_MERGED`  
`VPS=WEB_PID_4004030_RELEASE_3DD943E`  
`ROLLBACK=00F66ADB_RELEASE_RETAINED`  
`R2_NATIVE=HOLD_STALE_DISTINCT_SOURCE_ROOT`  
`READY/PAPER/BE/LIVE=UNCHANGED`
