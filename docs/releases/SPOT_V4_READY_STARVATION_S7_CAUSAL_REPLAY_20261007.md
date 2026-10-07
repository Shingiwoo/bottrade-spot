# Spot V4 Canonical READY Starvation — Session 7 Causal Replay

Date: 2026-10-07

## Scope

Session 7 validates the Session-3 through Session-6 READY-starvation repairs
without deploying them.

Candidate source was reconciled through current main
`6d70f155` during the session. The main drift was Global Taxonomy Batch49
cutover only and did not modify Qualification / Target-Exit / READY source.

## Frozen replay sources

Session 7 does not rewrite historical evidence.

It consumes:

- `research/spot_v4_signal_entry_quality_forensic_v1/S7_old_vs_new_causal_replay_v1.json` (#865);
- `research/fixtures/spot_v4_medium_swing_foundation_s9_replay_v1.json` (#875);
- `research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json` (#916).

A successor artifact is added:

`research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json`

with generator:

`research/spot_v4_ready_starvation_s7_causal_replay_v1.py`

and deterministic tests:

`tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py`.

The old PR916 frozen replay is intentionally unchanged. Re-running its old
generator against the current candidate differs in exactly one field:
the SHA256 for `canonical_bs_plan_ready_v1.py`. All replay decision payloads,
WAIT/PASS states, lineage states and future-leak flags remain identical.

## Replay controls

| Control | Lane | Historical/current replay verdict |
|---|---|---|
| ATOM #807 | MEDIUM | healthy control remains READY / canonical admission PASS |
| NOM #812 | MEDIUM | decision cut READY; later admission correctly WAITs on fresh resistance rejection |
| PHA #803 | SWING | invalidation/timing WAIT preserved |
| RLC #806 | SWING | bad-entry / bad-timing WAIT preserved |
| ALICE | SWING | stale G1 rejected; fresh G2 accepted on exact lineage |
| LSK | SWING | terminal parent thesis reuse rejected |

All six controls are future-leak free in the frozen evidence.

Required Session-7 replay outcomes: **11/11 PASS**.

```text
future leakage                    = 0
healthy control collapse          = 0
unexplained all-WAIT collapse     = false
ATOM healthy reachability         = PASS
PHA valid WAIT preserved          = PASS
RLC valid WAIT preserved          = PASS
NOM current-state revalidation    = PASS
ALICE exact fresh-generation path = PASS
LSK terminal-parent guard         = PASS
PR916 decision payload parity     = PASS
source feature parity             = PASS
```

## Current runtime controls

Read-only natural runtime checks were also used as observational controls.

At the symbol-level cut inspected during Session 7:

- ADX remained Phase-5 `WAIT_RETEST`;
- FIL remained `WAIT_THESIS_RESET`;
- MEGA remained `WAIT_GEOMETRY`;
- SCR and RAY remained `WAIT_RETEST`;
- MEME was absent from the current canonical packet and is therefore not
  claimed as a current replay result.

These natural rows do not override frozen causal evidence.

## #942 compatibility

PR #942 remains open and adds the Sonar-to-canonical-generation bridge.

A temporary merge of PR #942 onto the Session-7 candidate completed without
source conflicts.

`test_spot_v4_sonar_generation_request_v1.py`:

```text
11 / 11 PASS
```

The legacy `test_spot_v4_canonical_signal_dev_paper_v1.py` cannot currently
execute because its pytest fixtures `mod` / `runner_mod` are absent. The
same 27 fixture errors reproduce without PR #942, so they are not attributed to
the bridge or to PR #955.

## Regression

### Replay / core after latest-main reconcile

```text
243 PASS
1 deselected
```

The one deselected test is the historical PR916 exact-source-hash regeneration
test. It is superseded for the current candidate by the Session-7 successor
artifact; the old frozen artifact remains immutable.

### Broad non-web Spot-V4 regression

The installed test environment does not contain FastAPI/Starlette, so full
543-file collection stops on seven UI/web import errors.

A non-web executable selection ran 453 files:

```text
2943 PASS
11 FAIL
7 ERROR
1 deselected
```

The exact 11 failures + 7 errors were rerun on current main and reproduced
unchanged. Therefore:

```text
SESSION7_NOVEL_FAILURES = 0
```

Baseline debt includes:

- missing `pyarrow` in one H6 historical-provider test;
- missing pytest fixtures in Phase9C/Signal-Dev legacy tests;
- two legacy paper-lifecycle fixture geometry failures;
- one legacy paper-rearm expectation;
- seven Phase7 default-ladder fixtures that predate the canonical
  MEDIUM/SWING admission dependency.

These are not repaired in this bounded READY-starvation Session 7.

## Runtime safety snapshot

Latest read-only Phase-8 runtime cut:

```text
runtime schema                = 2.5.0
current opportunities         = 73
canonical_ready_current       = 0
canonical_ready_registry      = 2461
duplicate exact READY identity= 0
duplicate current READY symbol= 0
retroactive READY             = 0
duplicate_ready_owner         = false
active READY owner            = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
```

Runtime remains on the pre-PR955 source. Session 7 performs no runtime mutation.

## Session 7 verdict

```text
VERDICT=PASS_READY_STARVATION_S7_CAUSAL_REPLAY
FALSE_WAIT_REPAIRS_PRESERVED=YES
VALID_WAITS_PRESERVED=YES
FUTURE_LEAKAGE=0
HEALTHY_CONTROL_COLLAPSE=0
UNEXPLAINED_ALL_WAIT_COLLAPSE=NO
READY_FLOOD=NO
RETROACTIVE_READY=0
DUPLICATE_READY_OWNER=NO
PR942_COMPATIBILITY=PASS_WITH_BASELINE_SIGNAL_DEV_FIXTURE_GAP
RUNTIME_DEPLOYED=NO
LIVE_ORDER_CHANGE=NO
```

Session 8 remains the merge + exact-SHA canonical PAPER cutover session.
