# BS Focused Position Intelligence V1 — FPI-6 Root Web UI

Status: **SOURCE COMPLETE / PREDEPLOY VALIDATED / ROOT CUTOVER PENDING**
Date: **2026-10-05**
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI6**
Base main: **f6109bd8a94c9f58e36889a6a751396ec2cd916b**

## Operator placement override

The original FPI plan recommended a desktop two-column Live Alert + Focused
Positions block below Primary-4. The operator explicitly changed the visual
priority using the supplied production screenshot.

FPI-6 therefore implements this exact root order:

~~~text
HEADER / MARKET STATUS
↓
LIVE ALERT / SIGNAL NOTIFICATIONS
↓
FOCUSED POSITIONS
↓
FOUR PRIORITY CANDIDATES
↓
WATCH / REENTRY / CAPTURED / NOT NOW
↓
MARKET MOVERS
↓
TRADE DECISION BOARD
↓
ROTATION CANDIDATES
↓
OPEN PAPER POSITIONS
~~~

Live Alert is moved, not duplicated. The latest coin alarm and currently
monitored manual positions are visible before the opportunity funnel.

## Focused Positions compact root panel

Columns:

~~~text
Coin
P/L
Type / Mode
Monitoring
Updated
~~~

The surface is labeled MANUAL POSITION · ADVISORY ONLY and remains separate
from Open PAPER Positions.

Root load does not run FPI deep evidence/state evaluation:

~~~text
deep_evidence_loaded = false
intelligence_status  = SHADOW_NOT_ROOT_LOADED
~~~

For ACTIVE_MANUAL_POSITION only, root may use the existing backend
SpotAlertPriceCache to display current price and P/L from actual manual entry.

~~~text
browser Binance connections = 0
focused refresh             = 30 seconds
~~~

WATCH_ONLY does not request current price from the compact list endpoint.

## Add Position modal

The root includes + Add Position.

Supported use cases:

~~~text
WATCH_ONLY
ACTIVE_MANUAL_POSITION
~~~

ACTIVE_MANUAL_POSITION inputs:

~~~text
symbol
actual_entry
mode = SCALP | HOLD | SCALP_HOLD
entry_at optional
quantity optional
user invalidation / SL optional
user targets optional
note optional
~~~

The modal is not a trade execution form.

~~~text
READY mutation = false
PAPER mutation = false
BE mutation = false
LIVE order change = false
~~~

## Compact API wiring

FPI-6 activates only:

~~~text
GET  /api/v2/focused-positions
POST /api/v2/focused-positions
~~~

POST uses the same-origin manual-action guard. GET returns
SPOT_V4_FOCUSED_POSITION_LIST_V1 with MANUAL_ADVISORY / NONE authority,
deep_evidence_loaded=false and browser_binance_connections=0.

FPI-7 detail endpoint/modal is intentionally not implemented in FPI-6.

## Persistence

The Web process uses:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_focused_position_intelligence_v1/
~~~

through FPI-1 FocusedPositionStore.

Manual focused records do not alter Open PAPER Positions count, Canonical READY,
Signal Dev PAPER, Canonical Telegram, BE, or LIVE orders.

## Validation

~~~text
FPI-6 targeted tests = 10/10 PASS
selected expanded regression = 103 PASS
1 deselected pre-existing stale assertion:
custom signal feed test expects schema 1.1.0
current main producer already emits schema 1.2.0
~~~

Additional validation:

~~~text
Python compile = PASS
app.js syntax = PASS
cutover.sh syntax = PASS
isolated HTTP root = PASS
isolated GET focused positions = PASS
isolated POST WATCH_ONLY = PASS
registry persistence = PASS
root order Live Alert -> Focused Positions -> Four Priority = PASS
~~~

## Production drift audit

Production presentation before FPI-6:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
account-ui-reporting-v2-b118cdb58db8d25118c3f04fdef066aa6c58c090
~~~

Git comparison of that production commit to FPI-6 parent main shows only three
additional source-only spot_v4_web files:

~~~text
focused_position_adapter.py
focused_position_state.py
focused_position_truth.py
~~~

The active root/app/static files otherwise match production source.

FPI-6 cutover therefore uses a surgical overlay instead of activating every
source-only FPI module.

## Cutover

Prepared root-only exact-SHA script:

~~~text
deploy/fpi6_root_web_ui/cutover.sh
~~~

It requires detached HEAD equal to the exact merged SHA, copies current
production presentation as rollback base, stages only app.py,
focused_position_store.py, index.html, app.js and app.css, rejects unexpected
presentation diff, verifies SHA256 parity, switches presentation/current,
restarts only fresh-rotation-web.service, performs HTTP acceptance and rolls
back automatically on failure.

Unified BS, PAPER services, Telegram tracker, BE and MI are not restarted.

## Authority boundary

~~~text
decision_authority                  = NONE_CANONICAL / MANUAL_ADVISORY surface
execution_effect                    = NONE
deep FPI state initial load         = NO
canonical READY mutation            = NO
PAPER mutation                      = NO
canonical Telegram mutation         = NO
BE mutation                         = NO
LIVE order change                   = NO
~~~

Next after runtime cutover: **FPI-7 Focused Detail Modal**.


## Cutover bootstrap repair — 2026-10-05

The first operator invocation of the merged FPI-6 cutover script exited
immediately with:

~~~text
fatal: not a git repository (or any of the parent directories): .git
~~~

Root cause:

~~~text
REPO_ROOT="$(git rev-parse --show-toplevel)"
~~~

was evaluated from the operator current working directory rather than from
the directory containing the cutover script.

The failure occurred before any presentation release, symlink, service, or
research-state mutation. Production remained on the previous presentation.

Repair:

~~~text
SCRIPT_DIR = directory containing cutover.sh
REPO_ROOT  = git -C "$SCRIPT_DIR" rev-parse --show-toplevel
~~~

A non-mutating FPI6_PREFLIGHT_ONLY=1 mode was also added so exact-SHA and
repo-root resolution can be tested safely from a non-Git working directory
before root cutover.

This is a deployment-bootstrap repair only. FPI-6 UI behavior and authority
boundaries are unchanged.

## Canonical cutover V2 — documentation-aligned repair

The earlier FPI-6 cutover implementation is superseded by V2.

V2 was rebuilt after reviewing the repository deployment governance and the latest proven presentation cutover patterns, including Documentation Sync Policy, Phase 9D, Final Live UI V3, Comparison No-Scroll, Weekly Macro M5, and the dedicated safe-directory regression.

### Why the earlier deploy attempts failed

Two operator attempts failed before runtime mutation:

1. repository discovery depended on the caller working directory;
2. root Git inspected a deployment worktree before an exact process-local safe-directory boundary was established.

Both failures were PRE-CUTOVER. Production stayed on the previous presentation and fresh-rotation-web.service remained active.

### Canonical V2 bootstrap

```text
ROOT_REQUIRED
→ exact 40-char SHA required
→ derive REPO with cd/pwd before first Git call
→ process-local safe.directory = exact REPO
→ verify Git top-level = REPO
→ verify HEAD = exact SHA
→ verify worktree and index clean
→ fetch origin/main
→ verify origin/main = exact SHA
→ verify cutover.sh blob belongs to exact SHA
```

V2 does not use root-global Git configuration and does not call git config --global.

### Exact Git staging

The earlier five-file surgical overlay is retired. V2 stages the full spot_v4_web tree from exact Git blobs:

```text
git archive <exact SHA> spot_v4_web
→ full STAGE_PARITY
→ read-only FPI-6 preflight
→ immutable release
→ full RELEASE_PARITY
→ atomic presentation/current switch
→ HTTP acceptance
→ full RUNTIME_SOURCE_PARITY
```

FPI-2/FPI-3/FPI-4 source files may exist in the immutable release because they are part of exact Git source, but FPI-6 root does not invoke their deep evidence/state path. Root contract remains deep_evidence_loaded=false.

### Atomic cutover and rollback

Rollback is created before the symlink switch. Cutover uses presentation/current.new followed by mv -Tf. If any post-cutover check fails, the previous presentation is restored and only fresh-rotation-web.service is restarted.

### Safety boundary

Before and after cutover V2 requires Unified BS timer, Canonical Signal Dev PAPER timer, and Custom Signal timer to remain active/enabled; BE enabled timers must remain zero; custom_signal/current must remain unchanged.

### Regression

```text
FPI-6 + canonical safe-directory/deploy regression = 99/99 PASS
bash syntax = PASS
Python compile = PASS
app.js syntax = PASS
global safe.directory mutation = forbidden
```

All older FPI-6 deploy commands are retired. A new deploy command may be generated only after this V2 is merged and the exact new main SHA is frozen.

## Cutover V2 stage-path variable repair — 2026-10-05

The first invocation of canonical cutover V2 exited before runtime mutation with:

```text
line 55: SHORT_: unbound variable
```

Root cause:

```bash
STAGE="..._$SHORT_$STAMP"
```

Under `set -u`, Bash parsed `$SHORT_` as the variable name `SHORT_`. That variable was not defined.

Repair:

```bash
STAGE="..._${SHORT}_${STAMP}"
```

The failure happened before deployment-directory creation, staging, release creation, symlink mutation, or service restart. Production presentation therefore remained unchanged.

Additional regression now:

- requires braces around adjacent stage-path variables;
- rejects the literal `$SHORT_` pattern;
- statically audits uppercase shell references against assigned variables;
- confirms no undefined uppercase shell variable remains;
- reruns FPI-6 + canonical deploy regression.

Validation after repair:

```text
undefined uppercase shell references = 0
FPI-6 relevant regression            = 100/100 PASS
bash syntax                           = PASS
```

All older FPI-6 deploy commands remain retired. A new exact main SHA is required after this repair merges.


## Production cutover closeout — 2026-10-05

FPI-6 Root Web UI is now **PRODUCTION ACTIVE / VERIFIED**.

Exact deployed SHA:

~~~text
911993c314a273331b21e915151c909b8cf9c34e
~~~

Active presentation:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
911993c314a273331b21e915151c909b8cf9c34e
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-911993c3-20261005T044218Z/deploy.receipt.txt
~~~

Rollback script:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-911993c3-20261005T044218Z/rollback.sh
~~~

Cutover evidence:

~~~text
CUTOVER_SCRIPT_EXACT_SHA = PASS
STAGE_PARITY             = 44/44 PASS
READ_ONLY_FPI6_PREFLIGHT = PASS
FPI6_ROOT_LAYOUT_CONTRACT= PASS
FPI6_STATIC_AND_COMPILE  = PASS
RELEASE_PARITY           = 44/44 PASS
HTTP_FPI6_ACCEPTANCE     = PASS
RUNTIME_SOURCE_PARITY    = 44/44 PASS
FINAL_STATUS             = PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER
~~~

Production UI order verified independently after cutover:

~~~text
Live Alert / Signal Notifications
↓
Focused Positions
↓
Four Priority Candidates
↓
...
Open PAPER Positions
~~~

The Live Alert panel occurs exactly once and Focused Positions occurs exactly
once.

Focused API production contract:

~~~text
model                       = SPOT_V4_FOCUSED_POSITION_LIST_V1
status                      = EMPTY
active_count                = 0
deep_evidence_loaded        = false
browser_binance_connections = 0
decision_authority          = MANUAL_ADVISORY
execution_effect            = NONE
canonical_ready_mutation    = false
paper_mutation              = false
be_mutation                 = false
live_order_change           = false
~~~

Live Alert continuity:

~~~text
model            = SPOT_V4_CUSTOM_SIGNAL_FEED_V1
schema_version   = 1.2.0
status           = ACTIVE
execution_effect = NONE
signal_dev_mixed = false
~~~

Open PAPER parity across cutover:

~~~text
before = 1
after  = 1
~~~

Service / scheduler safety after cutover:

~~~text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
~~~

Restart boundary:

~~~text
fresh-rotation-web.service = restarted
Unified BS                = not restarted
Signal Dev PAPER          = not restarted
Custom Signal             = not restarted
MI                        = not restarted
~~~

Final authority boundary remains unchanged:

~~~text
READY mutation                  = NO
PAPER mutation                  = NO
canonical Telegram mutation     = NO
BE mutation                     = NO
LIVE order change               = NO
deep FPI initial load           = NO
browser Binance connections     = 0
~~~

FPI-6 is therefore closed as **PRODUCTION ACTIVE / VERIFIED**.

Next phase remains **FPI-7 Focused Detail Modal**.


## FPI-6 presentation correction — desktop two-column + modal option help

Status: **SOURCE VALIDATED / PRODUCTION CUTOVER PENDING**

The operator clarified that the intended desktop layout is the original
two-column composition from the FPI plan, not a vertical desktop stack.

Correct presentation contract:

~~~text
DESKTOP
Live Alert / Signal Notifications | Focused Positions

Four Priority Candidates below the complete row

NARROW / MOBILE
Live Alert / Signal Notifications
↓
Focused Positions
↓
Four Priority Candidates
~~~

Implementation:

~~~text
.alert-focused-grid
display: grid
grid-template-columns: repeat(2, minmax(0, 1fr))

max-width: 980px
→ grid-template-columns: 1fr
~~~

The previous production vertical layout is therefore a presentation
misinterpretation and is superseded by this correction.

### Add Position modal option help

The operator also clarified that tooltip help applies to the two selectors
inside the Focused Position Add modal, not to the top navigation.

Tooltip-enabled fields:

~~~text
USE CASE
- ACTIVE_MANUAL_POSITION
- WATCH_ONLY

MODE
- HOLD
- SCALP
- SCALP_HOLD
~~~

Each option has its own help text. The currently selected option updates:

~~~text
select.title
help-button data-tooltip
help-button title
help-button aria-label
~~~

Help is available through hover and keyboard focus on the small help button.

The text explains operator intent and FPI boundaries only. It does not add
strategy logic, canonical authority, or execution behavior.

### Strengthened cutover acceptance

Deployment acceptance now requires all of the following:

~~~text
alert-focused-grid present
desktop two-column CSS present
mobile <=980px one-column breakpoint present
Use Case help control present
Mode help control present
selected-option helper JS present
~~~

A source-order-only check is no longer sufficient.

### Validation

~~~text
targeted UI/deploy regression = 25/25 PASS
relevant FPI-1..6 regression  = 104/104 PASS
isolated HTTP two-column      = PASS
isolated modal option help    = PASS
app.js syntax                 = PASS
cutover bash syntax           = PASS
~~~

Authority remains unchanged:

~~~text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
deep FPI initial load       = NO
~~~

## Two-column production closeout — 2026-10-05

The corrected FPI-6 presentation is now **PRODUCTION ACTIVE / VERIFIED**.

Exact deployed SHA:

~~~text
446ded907496182d0254d53de6c0e850b3a484d7
~~~

Active presentation:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
446ded907496182d0254d53de6c0e850b3a484d7
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-446ded90-20261005T051337Z/deploy.receipt.txt
~~~

Rollback script:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-446ded90-20261005T051337Z/rollback.sh
~~~

Cutover evidence:

~~~text
CUTOVER_SCRIPT_EXACT_SHA = PASS
STAGE_PARITY             = 44/44 PASS
READ_ONLY_FPI6_PREFLIGHT = PASS
FPI6_ROOT_LAYOUT_CONTRACT= PASS
FPI6_STATIC_AND_COMPILE  = PASS
RELEASE_PARITY           = 44/44 PASS
HTTP_FPI6_ACCEPTANCE     = PASS
RUNTIME_SOURCE_PARITY    = 44/44 PASS
FINAL_STATUS             = PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER
~~~

Independent production verification after cutover:

~~~text
DESKTOP_TWO_COLUMN           = PASS
MOBILE_STACK_BREAKPOINT      = PASS
MODAL_USE_CASE_MODE_TOOLTIPS = PASS
TOP_NAV_TOOLTIP              = NO
FOCUSED_ACTIVE_COUNT         = 0
OPEN_PAPER_COUNT             = 1
LIVE_ALERT_SCHEMA            = 1.2.0
~~~

Desktop production contract:

~~~text
Live Alert / Signal Notifications | Focused Positions
                                   |
Four Priority Candidates below the row
~~~

Narrow/mobile production contract:

~~~text
Live Alert / Signal Notifications
↓
Focused Positions
↓
Four Priority Candidates
~~~

Focused Position modal help is production active only for:

~~~text
USE CASE
- Active Manual Position
- Watch Only

MODE
- HOLD
- SCALP
- SCALP_HOLD
~~~

The selected option updates its help text. No top-navigation tooltip was added.

Runtime safety after cutover:

~~~text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
~~~

Authority boundary remains unchanged:

~~~text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
deep FPI initial load       = NO
browser Binance connections = 0
~~~

This closes the FPI-6 two-column presentation correction as **PRODUCTION ACTIVE / VERIFIED**.

## FPI-6 persistence hotfix — systemd write-path — 2026-10-05

Production Add Position initially returned:

~~~text
FOCUSED POSITION STORE UNAVAILABLE:OSError
~~~

Root cause was not form validation and not APEUSDT data.

The Web service runs with:

~~~text
ProtectSystem=strict
ProtectHome=read-only
~~~

and had an explicit write exception only for Custom Signal:

~~~text
ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1/intake
~~~

The Focused Position store path was therefore read-only inside the service mount namespace:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
~~~

This caused the FPI registry lock/JSON persistence path to fail with OSError.

### Hotfix

Add a dedicated systemd drop-in:

~~~text
deploy/spot-v4-focused-position-web-write.conf
~~~

with exactly one additional writable path:

~~~text
Environment=SPOT_V4_FOCUSED_POSITION_ROOT=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
ReadWritePaths=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
~~~

No broader research/home write permission is added.

Installer:

~~~text
deploy/fpi6_focused_store_write/install.sh
~~~

The installer is root-only, exact-SHA pinned, uses process-local safe.directory, verifies a clean reviewed source, creates rollback before mutation, restarts only fresh-rotation-web.service, and performs a service mount-namespace write probe with nsenter.

Safety acceptance also verifies Unified BS, Canonical Signal Dev PAPER, Custom Signal and BE timer boundaries.

Validation:

~~~text
focused store/systemd regression = 17/17 PASS
undefined installer shell vars   = 0
write path scope                 = exact focused root only
bash syntax                      = PASS
~~~

Authority remains unchanged:

~~~text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
~~~

## Focused store write-path production closeout — 2026-10-05

Status: **PRODUCTION ACTIVE / VERIFIED**

Hotfix deploy SHA:

~~~text
3d37de7f5e4a5fbf7924230823a2b3aaba429699
~~~

Effective systemd drop-in:

~~~text
/etc/systemd/system/fresh-rotation-web.service.d/97-focused-position-write.conf
~~~

Effective writable paths on fresh-rotation-web.service:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1/intake
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
~~~

Focused Position root is therefore writable inside the Web service sandbox while ProtectSystem=strict remains preserved.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_FOCUSED_STORE_WRITE-3d37de7f-20261005T052941Z/deploy.receipt.txt
~~~

Rollback script:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_FOCUSED_STORE_WRITE-3d37de7f-20261005T052941Z/rollback.sh
~~~

Verified evidence:

~~~text
DROPIN_SOURCE_PARITY          = PASS
SERVICE_NAMESPACE_WRITE_PROBE = PASS
FOCUSED_API_READ              = PASS
FINAL_STATUS                  = PASS_FPI6_FOCUSED_STORE_SYSTEMD_WRITE
~~~

Independent post-hotfix checks:

~~~text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
Focused API status                          = EMPTY
Focused active_count                        = 0
deep_evidence_loaded                        = false
browser_binance_connections                 = 0
~~~

Authority remains unchanged:

~~~text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
~~~

The Add Position persistence blocker is therefore closed. The operator may retry Start Monitoring for the intended manual position.

## Focused Position row actions — Edit + Stop Monitoring

Status: **SOURCE VALIDATED / PRODUCTION CUTOVER PENDING**

The compact Focused Positions table now provides two manual operator actions:

~~~text
Edit  ✎
Stop Monitoring  🗑
~~~

### Edit

Edit is intended to correct manual input mistakes without creating a new focused episode.

For ACTIVE_MANUAL_POSITION, editable fields are:

~~~text
actual_entry
mode
entry_at
quantity
initial_invalidation
targets
note
~~~

For WATCH_ONLY, only note is editable under the existing FPI-1 store contract.

The backend uses FocusedPositionStore.edit_metadata(). Every successful edit writes EDIT_METADATA event/history evidence. Symbol and position_type are not mutable in this UI.

Edit does not alter the exchange position and does not execute any order.

### Stop Monitoring / Hapus dari Monitoring

The trash action is intentionally **not hard delete**.

~~~text
ACTIVE
→ STOPPED
→ removed from active Focused table
→ registry/event/history retained
~~~

The backend uses FocusedPositionStore.stop_monitoring().

Stop reasons exposed in the confirmation dialog:

~~~text
ROTATE_TO_STRONGER_COIN
MANUAL_POSITION_CLOSED
NO_LONGER_INTERESTED
THESIS_INVALID
OTHER
~~~

The default reason is ROTATE_TO_STRONGER_COIN because the operator may move attention to a coin that ignites earlier.

The confirmation explicitly states:

~~~text
Stop Monitoring != SELL
Stop Monitoring != exchange close
Stop Monitoring != PAPER close
Stop Monitoring != BE instruction
~~~

Reason and optional note are persisted inside the existing close_note field. No FPI-1 registry schema migration is required.

### API

~~~text
PATCH /api/v2/focused-positions/{focused_position_id}
POST  /api/v2/focused-positions/{focused_position_id}/stop
~~~

Both routes use the existing same-origin manual-action guard.

Successful responses explicitly assert:

~~~text
history_preserved          = true
exchange_position_changed  = false
execution_effect           = NONE
canonical READY mutation   = false
PAPER mutation             = false
BE mutation                = false
LIVE order change          = false
~~~

### Validation

~~~text
targeted Edit/Stop regression = 27/27 PASS
relevant FPI-1..6 regression  = 108/108 PASS
app.py compile                 = PASS
app.js syntax                  = PASS
cutover bash syntax            = PASS
~~~

The FPI-6 exact-SHA cutover acceptance has also been strengthened to require the Action column, Edit dialog, Stop dialog, Edit/Stop JavaScript handlers, and related CSS before production activation can report PASS.

## Edit + Stop Monitoring production closeout — 2026-10-05

Status: **PRODUCTION ACTIVE / VERIFIED**

Exact deployed SHA:

~~~text
26a851408abda58a80f22b2fb4cfd543a313f3c0
~~~

Active presentation:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
26a851408abda58a80f22b2fb4cfd543a313f3c0
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-26a85140-20261005T081357Z/deploy.receipt.txt
~~~

Rollback script:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-26a85140-20261005T081357Z/rollback.sh
~~~

Cutover evidence:

~~~text
STAGE_PARITY          = 44/44 PASS
RELEASE_PARITY        = 44/44 PASS
HTTP_FPI6_ACCEPTANCE  = PASS
RUNTIME_SOURCE_PARITY = 44/44 PASS
FINAL_STATUS          = PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER
~~~

Independent production verification:

~~~text
EDIT_UI              = PASS
STOP_UI              = PASS
STOP_DEFAULT_REASON  = ROTATE_TO_STRONGER_COIN
FOCUSED_ACTIVE_COUNT = 2
~~~

Focused store persistence path remains writable inside the Web service sandbox:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_focused_position_intelligence_v1
~~~

Current row actions:

~~~text
Edit  ✎
Stop Monitoring  🗑
~~~

Edit remains a metadata-correction action backed by FPI-1 edit_metadata. Stop Monitoring remains ACTIVE -> STOPPED backed by FPI-1 stop_monitoring. Neither action is a hard delete.

Stop Monitoring remains explicitly non-executing:

~~~text
SELL                    = NO
exchange close          = NO
PAPER close             = NO
READY mutation          = NO
canonical Telegram      = NO CHANGE
BE mutation             = NO
LIVE order change       = NO
history preservation    = YES
~~~

Runtime safety after activation:

~~~text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
~~~

This closes the Edit + Stop Monitoring activation as **PRODUCTION ACTIVE / VERIFIED**.

## Focused Positions compact column layout + split WIB timestamp

Status: **SOURCE VALIDATED / PRODUCTION CUTOVER PENDING**

The operator requested tighter column proportions in the compact Focused Positions table, especially when the page is viewed at 80% browser zoom.

Final desktop column proportions:

~~~text
COIN        = 24%
P/L         = 14%
TYPE / MODE = 17%
MONITORING  = 18%
UPDATED     = 17%
ACTION      = 10%
~~~

The table minimum width is reduced from 790px to 660px and cell horizontal padding is reduced so six columns remain readable inside the right-side FPI panel without wasting width.

All non-coin columns are centered; the Coin column remains left-aligned.

### Updated timestamp

The Updated cell is now rendered as two fixed WIB lines:

~~~text
05/10/2026
15.16.47 WIB
~~~

The implementation uses Asia/Jakarta explicitly and formats date/time independently through `Intl.DateTimeFormat(...).formatToParts()` so output does not depend on browser punctuation conventions.

CSS uses tabular numerals for timestamp stability.

### Validation

~~~text
targeted UI/deploy regression = 29/29 PASS
relevant FPI-1..6 regression  = 110/110 PASS
isolated HTTP compact columns = PASS
isolated HTTP split WIB time  = PASS
app.js syntax                 = PASS
cutover bash syntax           = PASS
~~~

Cutover acceptance now requires the compact table width, split Updated cell CSS, helper JavaScript, and asset version fpi6a4 before production activation can report PASS.

Authority boundaries are unchanged.

## Focused Positions no-horizontal-scroll refinement — 2026-10-05

Status: **SOURCE VALIDATED / PRODUCTION CUTOVER PENDING**

The operator requested that the compact Focused Positions table fit inside the right-hand desktop panel without requiring horizontal scrolling at normal browser zoom.

Root cause of the residual scroll:

~~~text
focused-position-table-wrap overflow: auto
focused-position-table min-width: 660px
mobile focused-position-table min-width: 620px
~~~

These fixed minimum widths forced the table wider than the available right-column panel in some viewport/zoom combinations.

### Final no-scroll contract

~~~text
table width            = 100%
table min-width        = 0
wrapper overflow-x     = hidden
wrapper overflow-y     = auto
cell overflow-wrap     = anywhere
desktop horizontal scroll = NO
~~~

Existing column proportions remain:

~~~text
COIN        = 24%
P/L         = 14%
TYPE / MODE = 17%
MONITORING  = 18%
UPDATED     = 17%
ACTION      = 10%
~~~

Updated remains two-line WIB:

~~~text
05/10/2026
15.16.47 WIB
~~~

### Narrow/mobile behavior

For screens <=700px, the table remains width:100% without a forced minimum width. Font and horizontal padding are reduced. The Action buttons are stacked vertically and reduced to 24px width so Edit/Stop stay inside the Action cell instead of forcing horizontal overflow.

### Validation

~~~text
targeted UI/deploy regression       = 31/31 PASS
relevant FPI-1..6 regression        = 112/112 PASS
isolated HTTP no-scroll contract    = PASS
isolated HTTP two-line WIB          = PRESERVED
isolated HTTP Edit/Stop             = PRESERVED
app.js syntax                       = PASS
cutover bash syntax                 = PASS
~~~

Exact-SHA cutover acceptance now rejects the old 660px/620px minimum-width contracts and requires overflow-x:hidden, min-width:0, narrow-screen Action stacking, and the fpi6a5 asset version.

Authority boundaries remain unchanged.

## No-horizontal-scroll production closeout — 2026-10-05

Status: **PRODUCTION ACTIVE / VERIFIED**

Exact deployed SHA:

~~~text
476dfe5ec3e3a76a08d1c07ead2c1819ae5f8f9e
~~~

Active presentation:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
476dfe5ec3e3a76a08d1c07ead2c1819ae5f8f9e
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-476dfe5e-20261005T091451Z/deploy.receipt.txt
~~~

Rollback script:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FPI6_ROOT_WEB_UI-476dfe5e-20261005T091451Z/rollback.sh
~~~

Cutover evidence:

~~~text
STAGE_PARITY          = 44/44 PASS
RELEASE_PARITY        = 44/44 PASS
HTTP_FPI6_ACCEPTANCE  = PASS
RUNTIME_SOURCE_PARITY = 44/44 PASS
FINAL_STATUS          = PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER
~~~

Independent production verification:

~~~text
NO_HORIZONTAL_SCROLL_CONTRACT = PASS
UPDATED_TWO_LINE_WIB          = PRESERVED
EDIT_STOP_UI                  = PRESERVED
FOCUSED_ACTIVE_COUNT          = 2
~~~

Production responsive contract:

~~~text
table width        = 100%
table min-width    = 0
wrapper overflow-x = hidden
wrapper overflow-y = auto
forced 660px width = absent
forced 620px width = absent
~~~

For <=700px screens, font/padding are compacted and Edit/Stop buttons stack vertically at 24px width to avoid horizontal overflow.

Focused store write-path remains active and writable inside the Web service sandbox.

Runtime safety after activation:

~~~text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
~~~

Authority remains unchanged:

~~~text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
~~~

This closes the no-horizontal-scroll refinement as **PRODUCTION ACTIVE / VERIFIED**.
