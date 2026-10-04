# Spot V4 Weekly Macro — MACRO-M5 Live Presentation V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: b0b930668827514bb63f437d55ef0f5ad88aca51

## Scope

M5 exposes the M4 Current Macro Context on the existing Live Monitor surface.

Implemented:
- bounded current_macro_context projection into /api/v3/live-root;
- Window Context fields for macro status, next event, event risk, pre-priced
  state, reaction timing, catalyst state, transmission conflict, BTC path,
  alignment and freshness;
- compact macro annotation on each Primary-4 card;
- explicit AVAILABLE / STALE / UNAVAILABLE presentation state;
- presentation authority validation and fail-open unsafe-source behavior;
- immutable asset version bump for changed root JS/CSS.

Not implemented:
- candidate selection/ranking from macro;
- Quick Lens macro filtering;
- BLOCKER=MACRO;
- macro-driven alert condition;
- READY or execution mutation;
- a new browser/API market fetch;
- M6 alert context.

## Authority boundary

Macro data is read only from the same existing live-root payload. M5 does not
create a fifth selector or new screener.

The following code paths remain macro-free:
- Candidate Reconciliation / Primary-4 selection;
- Quick Lens matching;
- WHY / BLOCKER / NEXT normalization;
- K5/K6 blocker alert specification.

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

## Missing data

When M4 has no real production weekly baseline, Live displays macro as
UNAVAILABLE and the degradation reason remains visible. M5 does not fabricate
an event, countdown, consensus, actual, reaction or path.

## Source recheck

The current Binance developer documentation was rechecked before M5.
M5 adds no Binance REST/WebSocket endpoint and no browser-side Binance fetch.
Existing BS collectors remain the sole owners of the market data already
projected through Unified Market Context.

## Predeploy acceptance

PY_COMPILE=PASS
NODE_CHECK=PASS
M5_TARGETED=8/8 PASS
M5_PLUS_CURRENT_K2_K3_K4_K6_FUI7_PRESENTATION=32/32 PASS
EXISTING_LIVE_ROOT_ONLY=PASS
NO_BROWSER_MACRO_FETCH=PASS
NO_SELECTOR_MACRO_AUTHORITY=PASS
NO_BLOCKER_MACRO_AUTHORITY=PASS
NO_ALERT_MACRO_AUTHORITY=PASS


## Root-required production cutover handoff

The source implementation is merged in PR #768, but the first production
cutover attempt stopped safely before any symlink or service mutation because
`presentation/releases` is owned by root and SentinelX is non-root.

Observed after the blocked attempt:

```text
presentation/current = 1275ae8355685e323587f45508fb8a345393a3c1
fresh-rotation-web.service = active
/api/v3/live-root = HTTP 200
runtime mutation = NO
```

The canonical root-only cutover is now versioned in Git at:

```text
deploy/weekly_macro_m5/cutover.sh
```

The script:
- requires root and one exact 40-character Git SHA;
- requires the checked-out worktree HEAD to equal that SHA;
- rejects dirty source;
- stages exact Git blobs only;
- verifies every `spot_v4_web` file SHA256 before release;
- performs read-only M5 authority and payload preflight;
- creates immutable `presentation/releases/<SHA>`;
- atomically switches `presentation/current`;
- restarts only `fresh-rotation-web.service`;
- verifies M5 UI/API and the macro authority boundary;
- verifies Custom Signal and Unified BS timers remain unchanged;
- keeps legacy Macro Shadow inactive;
- auto-rolls back presentation on failed post-cutover acceptance;
- writes a durable deployment receipt.

`bash -n` and the non-root rc=77 guard pass. Production remains unchanged until
the operator explicitly runs the exact merged-SHA sudo command.

CUTOVER_STATUS=PENDING_OPERATOR_ROOT_COMMAND


## Root Git safe-directory repair

The first operator root invocation failed before cutover because Git correctly
classified the SentinelX-owned detached worktree as dubious ownership under
root.

The cutover script now resolves its repository path without invoking Git,
then injects an exact process-local Git safe.directory configuration through
GIT_CONFIG_COUNT/GIT_CONFIG_KEY_0/GIT_CONFIG_VALUE_0.

This does not write root global Git configuration and trusts only the exact
detached worktree used for the cutover. Exact-SHA and dirty-source guards are
preserved. The failed invocation made no runtime change.

## Final production closeout

Operator root cutover completed successfully.

DEPLOY_SHA=75b2bfeee85c3f93c075461abb40e752cf696e41
STARTED_AT=20261004T002941Z
OLD_PRESENTATION=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/1275ae8355685e323587f45508fb8a345393a3c1
CURRENT_PRESENTATION=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/75b2bfeee85c3f93c075461abb40e752cf696e41
STAGE_PARITY=40/40 PASS
RELEASE_PARITY=40/40 PASS
PRESENTATION_HASH_PARITY=40/40 PASS
READ_ONLY_M5_PREFLIGHT=PASS
M5_STATIC_CONTRACT=PASS
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
WEB_SERVICE=active/success/0
UNIFIED_BS_TIMER=active/enabled
CUSTOM_SIGNAL_TIMER=active/enabled
LEGACY_MACRO_SHADOW=inactive/disabled
CUSTOM_SIGNAL_RELEASE_UNCHANGED=YES
NEW_BROWSER_FETCH=NO
NEW_SERVICE=NO
NEW_TIMER=NO
PRIMARY4_SELECTION_AUTHORITY_CHANGE=NO
CANDIDATE_RANKING_CHANGE=NO
QUICK_LENS_MACRO_FILTER=NO
MACRO_BLOCKER_AUTHORITY=NO
ALERT_CONDITION_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_MACRO_M5_PRESENTATION_CUTOVER

Independent post-cutover verification at 2026-10-04T00:30:45Z confirmed:
- presentation/current resolves to the exact deploy SHA;
- Live Root remained SPOT_V4_LIVE_ROOT_COMPACT_V1;
- macro context remained UNAVAILABLE because no production weekly baseline is active;
- macro remained presentation-only with decision_authority/ready_effect/execution_effect all NONE;
- root payload remained below 500 KB;
- Custom Signal release remained unchanged;
- Unified BS and Custom Signal timers remained active/enabled;
- legacy Macro Shadow remained inactive/disabled.

Primary-4 symbols changed between the immediate cutover receipt and the later
verification because normal market/reconciliation cycles continued to advance.
This is not evidence of macro selection authority: M5 does not read macro inside
the Primary-4 selector, ranking, Quick Lens, blocker or alert-condition paths.

Runtime receipt:
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M5-75b2bfee-20261004T002941Z/deploy.receipt.txt

FINAL_STATUS=PASS_MACRO_M5_PRESENTATION_CUTOVER
MACRO_M5=COMPLETE
