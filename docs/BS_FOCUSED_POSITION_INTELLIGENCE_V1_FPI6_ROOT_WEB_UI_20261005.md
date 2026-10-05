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
