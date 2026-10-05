# BS Focused Position Intelligence V1 — FPI-1 Focused Position Registry

Status: **IMPLEMENTED / PREDEPLOY VALIDATED / NOT WIRED TO PRODUCTION**  
Date: **2026-10-05**  
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI1**  
Parent freeze: `SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI0`

## Scope

FPI-1 implements the persistence boundary for operator-focused positions only.

Implemented module:

~~~text
spot_v4_web/focused_position_store.py
~~~

No evidence fusion, position intelligence, recommendation engine, Web API route,
UI panel, Telegram projection, BE integration or live order behavior is enabled
in this phase.

## Registry capabilities

~~~text
ADD
EDIT_METADATA
STOP_MONITORING
READ ACTIVE
READ ALL
READ HISTORY
READ EVENTS
GET BY focused_position_id
~~~

Two position classes are supported:

~~~text
WATCH_ONLY
ACTIVE_MANUAL_POSITION
~~~

WATCH_ONLY carries no trade truth. ACTIVE_MANUAL_POSITION requires actual
entry and mode and may carry operator invalidation/targets.

## Identity and one-active-symbol contract

Primary identity:

~~~text
focused_position_id = FP-<date>-<symbol>-<random suffix>
~~~

Canonical BS identities remain optional links only:

~~~text
linked_opportunity_id
linked_generation_id
linked_signal_id
linked_plan_hash
~~~

V1 invariant:

~~~text
one ACTIVE focused position per symbol
max ACTIVE focused positions = 12
~~~

After STOP_MONITORING the historical position remains stored and a new episode
for the same symbol may be added with a new focused_position_id.

## Persistence

State root is supplied by the caller. The store owns:

~~~text
registry.json
latest.json
events.jsonl
history.jsonl
audit.json
.registry.lock
~~~

Mutation path:

~~~text
exclusive flock
→ load + validate persisted registry
→ validate requested mutation
→ write temp
→ flush + fsync
→ os.replace
→ fsync directory where supported
→ release lock
~~~

JSON and JSONL artifacts are replaced atomically per file. Temporary files are
cleaned after completion/failure.

History is non-destructive:

~~~text
STOP_MONITORING != DELETE
~~~

## Input validation

ACTIVE_MANUAL_POSITION:

~~~text
symbol        required
actual_entry  required and > 0
mode          SCALP | HOLD | SCALP_HOLD
entry_at      timezone-aware ISO; defaults to ADD time
quantity      optional > 0
initial_invalidation optional > 0 and below entry
targets       optional, <=10, unique ascending, above entry
note          optional <=500 chars
manual_tag    optional <=64 chars
~~~

WATCH_ONLY:

~~~text
symbol required
trade-truth fields rejected
quantity rejected
metadata/identity links allowed
~~~

Unknown keys fail closed.

Entry corrections revalidate remaining invalidation/target geometry before
persistence.

## Authority boundary

Every position record freezes:

~~~text
authority                            = USER_MANUAL_POSITION_ADVISORY
decision_authority                   = NONE_CANONICAL
execution_effect                     = NONE
canonical_ready                      = false
automatic_promotion                  = false
ready_mutation                       = false
paper_mutation                       = false
canonical_telegram_signal_mutation   = false
be_mutation                          = false
live_order_change                    = false
~~~

Registry/list artifacts also declare advisory/no-execution authority.

## Audit semantics

Every material mutation emits:

~~~text
ADD
EDIT_METADATA
STOP_MONITORING
~~~

EDIT_METADATA records explicit old/new values for changed fields, including
actual-entry correction. STOP_MONITORING may record operator close metadata.

This phase does not calculate return, MFE, MAE, giveback, state or
recommendation. Those belong to later FPI phases.

## Validation

Exact branch validation on isolated VPS worktree:

~~~text
focused registry tests
= 18/18 PASS

python compile
= PASS

six-process same-symbol concurrency smoke
= 1 accepted
+ 5 DUPLICATE_ACTIVE_SYMBOL
+ active_count 1
= PASS

relevant Web/manual-alert/Sonar regression excluding known stale asset pins
= 31/31 PASS
= 3 deselected known stale asset-version assertions
~~~

The three deselected assertions were reproduced unchanged on exact parent main
`f5788fa29e5fdaf84e47fbc1c9396d87ae248494`:

~~~text
candidate-workspace.js expected alert3a1; current asset is alert3a3
app.js expected 10a40; current asset is glossary2a1
app.css expected 10a35; current HTML asset pin has advanced
~~~

They are pre-existing test drift and are not modified by FPI-1.

## Runtime/deployment boundary

~~~text
PRODUCTION_RUNTIME_CHANGE = NO
WEB_ROUTE_WIRING           = NO
UI_CHANGE                  = NO
SERVICE_CHANGE             = NO
TIMER_CHANGE               = NO
MI_CHANGE                  = NO
READY_MUTATION             = NO
PAPER_MUTATION             = NO
CANONICAL_TELEGRAM_MUTATION= NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
~~~

The implementation is intentionally left in Git until a later phase wires a
reviewed consumer. This avoids placing unused state mutation code into the
active presentation runtime.

## Acceptance

~~~text
atomic persistence         = PASS
strict validation          = PASS
restart persistence        = PASS
one active symbol V1       = PASS
history preserved          = PASS
entry correction audit     = PASS
bounded active capacity    = PASS
concurrency serialization  = PASS
canonical conflict         = NONE
~~~

Next phase: **FPI-2 Evidence Adapter**.
