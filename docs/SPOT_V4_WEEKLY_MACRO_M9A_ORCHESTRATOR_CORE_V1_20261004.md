# Spot V4 Weekly Macro — M9A Orchestrator Core / Run Ledger V1

Status: IMPLEMENTED / VALIDATED / DARK-BY-DEFAULT
Date: 2026-10-04
Planning PR: #782
Planning merge SHA: 3f9dcbc52a9066f919cb350a58ca93587c9be4b7

## Scope

M9A implements only the automation control plane:
- SPOT_V4_MACRO_AUTOMATION_STATE_V1;
- SPOT_V4_MACRO_AUTOMATION_RUN_V1;
- SPOT_V4_MACRO_DUE_JOB_V1;
- job-state / retry / dead-letter persistence;
- deterministic due-job identity;
- bounded non-blocking flock single-writer;
- five-minute tick-bucket idempotency;
- reboot recovery from persisted pending jobs;
- overdue checkpoint classification;
- configurable Sunday WIB weekly preflight detection;
- feature flags, all disabled by default;
- fail-open integration before canonical Unified BS work.

M9A does not fetch sources, invoke a reasoning provider, publish M1/M2/M3/M7/M8,
or activate any baseline/revision.

## Runtime integration

Existing scheduler remains unchanged:

~~~text
spot-v4-unified-bs-v1.timer
OnCalendar=*-*-* *:00/5:00
~~~

Existing runner calls the M9A local sidecar before BS core:

~~~text
M9A local tick
→ Pure BS / Fresh Rotation / Unified BS stages
~~~

There is no new service or timer.

## Feature flags

All default false:

~~~text
SPOT_V4_MACRO_AUTOMATION_ENABLED=0
SPOT_V4_MACRO_WEEKLY_AUTO=0
SPOT_V4_MACRO_EVENT_AUTO=0
SPOT_V4_MACRO_REACTION_AUTO=0
SPOT_V4_MACRO_REFORECAST_AUTO=0
SPOT_V4_MACRO_POSTWEEK_AUTO=0
SPOT_V4_MACRO_AUTO_PUBLISH=0
~~~

With master automation disabled, the tick performs no filesystem mutation and
no network work.

## State root

Only the new control-plane namespace is used:

~~~text
research/spot_v4_weekly_macro_context_v1/automation/
  runs/
  due_jobs/
  job_states/
  dead_letter/
  locks/
  latest_automation_state.json
  latest_weekly_run.json
~~~

M1-M8 production pointers are not mutated by M9A.

## Scheduler behavior

Initial M9A scheduler can create a deterministic WEEKLY_PREFLIGHT due job when
weekly automation is explicitly enabled and the configured Sunday WIB preflight
time is reached.

The Sunday run ledger targets the upcoming Monday-Sunday week, not the week that
is ending.

Generic due-job persistence is already usable by later M9E/M9F phases without
changing the run-ledger/lock contract.

## Retry / recovery

Retry state is bounded and exponential. Reaching max_attempts creates an
immutable dead-letter record.

Reboot recovery reads persisted due-job and job-state files. Missed checkpoint
classification is explicit:

~~~text
RECOVERABLE_WITH_TIMESTAMPED_SOURCE
MISSED_NO_CAUSAL_SNAPSHOT
UNAVAILABLE
~~~

M9A never fabricates a causal checkpoint after downtime.

## Source / API review

SOP-ANALISIS-CRYPTO-v2.1 no-hindsight and UNAVAILABLE rules were rechecked.

Current Binance developer documentation was rechecked before implementation.
M9A adds no Binance endpoint and no collector. Idle/due scheduler work is local
state only.

## Validation

Targeted M9A:
15/15 PASS

Relevant M1-M9A + Unified Market Context + existing Unified-BS sidecar regression:
125/125 PASS

A separate old Phase9C test file reports missing pytest fixtures when executed
standalone; the same fixture dependency exists on pre-M9A main and is not an
M9A regression.

Python compile: PASS.
git diff --check: PASS.

## Resource evidence

Isolated local tick:

~~~text
idle enabled internal duration ≈ 0.947 ms
weekly-due internal duration   ≈ 2.062 ms
network_call_count             = 0
external_work_executed         = false
~~~

Whole Python process /usr/bin/time max RSS:
- idle: 76272 KB
- weekly due: 76496 KB
- observed due-vs-idle delta: 224 KB

Interpreter startup dominates wall-clock smoke timing; M9A internal work is
millisecond-scale.

## Authority boundary

~~~text
decision_authority = NONE
ready_effect       = NONE
execution_effect   = NONE

READY_MUTATION              = NO
PAPER_MUTATION              = NO
CANONICAL_TELEGRAM_MUTATION = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
~~~

M9B and later phases remain NOT DONE.

## Expired weekly-preflight guard

Before M9A closeout, an additional scheduler edge case was fixed: a Sunday tick
after the configured weekly_last_retry_wib no longer creates an already
expired WEEKLY_PREFLIGHT job. Expired persisted jobs are also excluded from
next_due_job_at.

This prevents stale overdue pointers after late startup/reboot. It does not
execute external work and does not change any M1-M8 pointer or authority.

Targeted M9A after repair: 17/17 PASS.
