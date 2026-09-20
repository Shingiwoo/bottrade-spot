> **CORRECTED — 2026-09-20:** the earlier 3/3 result reused baseline TP1 to score later successor entries. With successor TP1 anchored to actual entry as `max(4%,2R)`, all three frozen profile rows are STOP_FIRST: 0/3 TP1 and 0/2 positive controls retained. Historical data below is retained as evidence of the old scoring defect. See `docs/SPOT_V4_P2_TARGET_GEOMETRY_CORRECTION_AND_INVALIDATION_V1.md`.

# Spot V4 — P2 Independent Historical Holdout V1

Status: **SUPERSEDED / CORRECTED HOLDOUT FAIL / P3 NOT AUTHORIZED**

Date: 2026-09-18

Baseline before this checkpoint:

```text
main@063319a1ef8fd4be085bce0a1653b6ed16367ed1
```

This checkpoint closes the generator-reproducibility dependency documented in
`SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`, opens the previously reserved
historical holdout exactly once, and preserves the existing P2 profile without
retuning.

## 1. Frozen profile under test

```text
PROFILE                  = CONFIRMED_HL_BOS_CONTINUATION
PROFILE_SPECIFIC_BLOCKER = POST_PUMP_RETRACE
BLOCKER_SCOPE             = PROFILE_ONLY
```

Frozen acceptance:

```text
minimum routed sample              >= 5
minimum successor TP1 rate         >= 80%
minimum positive-control retention >= 80%
```

No threshold or blocker was changed after holdout outcome was observed.

## 2. Exact Candidate V4 generator recovery

Candidate V4 was originally produced by temporary research source that was not
committed. SentinelX audit retained the exact write/edit/run sequence:

```text
audit 4685
  initial replay_v1.py source

audit 4693 / 4696 / 4699 / 4702 / 4707 / 4711
  ordered source edits

audit 4724
  exact Candidate V4 inline transform/run
```

The reconstructed base source is byte-for-byte consistent with the historical
Python bytecode metadata and code object:

```text
recovered source bytes = 24259
.pyc source size        = 24259
marshal parity          = EXACT
```

Frozen hashes:

```text
recovered base source
987ff6b6af4ce131758e52a3f34408d18b3bbf83209b40146e7078cae0f6e236

Candidate V4 reproducer
55d4e2348457067973cc4bc32a32bab38d730003caba72dc6735af499029c1b6

combined generator
691086f583c9fedaefb8c19a0896a93069e9aa0822b65f87afbe8f1849d256f8

Candidate V4 policy
ff4645f211e4240f4e4820eb9494f58334742d0cbdba4a23da71d3d26b94d95b
```

## 3. Development parity gate

Candidate V4 development artifact contains 99 rows.

With the original information cutoff reconstructed:

```text
PLAN_SELECTION_PARITY = 99 / 99
```

Archetype counts also match exactly:

```text
CONFIRMED_HL_BOS_CONTINUATION = 12
SWEEP_CHOCH_BOS               = 20
NO_TRADE                      = 67
```

Outcome-score parity is 97/99. Both score-only mismatches are MINA rows and
expose a historical replay-integrity defect in the original run: the request
used `decision + 24h` as kline `endTime/as_of` while execution occurred
before that future timestamp. A then-current/open 5m candle could therefore be
returned by Binance and accepted by the historical normalizer because the
future requested end was used as the closed-candle cutoff.

This does not change Candidate V4 plan selection:

```text
generator / entry-plan parity = 99 / 99
historical score parity       = 97 / 99
open-candle leakage           = score-only, 2 rows
```

Future replay must fail closed unless the evaluation horizon has fully elapsed,
or explicitly cap candles to an actual closed-candle observation time.

The reserved holdout is fully historical, so all 24h horizons were complete
before its one-time run.

## 4. Reserved holdout freeze

Exact cohort selector was recovered from SentinelX audit line 5088:

```text
strategy_id      = CONTINUATION_V4
strategy_version = 4.0.0-rc1-paper
decision_at      >= 2026-09-02T00:00:00Z
decision_at      <  2026-09-07T00:00:00Z
crypto-only      = canonical is_excluded_spot_symbol()
baseline         = decisive only
```

Frozen manifest:

```text
research/fixtures/spot_v4_p2_holdout_20260902_07_manifest_v1.json
```

Cohort:

```text
rows       = 39
STOP_FIRST = 26
TP1_FIRST  = 13
excluded   = 4
```

Hashes:

```text
manifest semantic SHA256
e8de6268918f8d079f4bb3fd6da852943350c92e3cdde4b8f8b6fac6ebfb558c

manifest file SHA256 at freeze
44caed911b5734de9d131d24fa87644e20edaea7cfebe3871b9762d48b9d48f8
```

## 5. Pre-provenance intake bridge

The 39 reserved rows predate native `structure_provenance` persistence.

Recovered `replay_v4()` already contains the causal fallback:

```text
native internal 5m BOS available
  -> native provenance

otherwise
  -> reconstruct_causal_arm(frame, decision)
```

The old outer `m.run()` skipped rows without native provenance before the
fallback could execute. A manifest-bounded research runner therefore calls the
exact recovered `replay_v4()` for each frozen ID.

```text
PLANNER_LOGIC_CHANGE  = NO
INTAKE_BRIDGE_ONLY     = YES
SELECTION_USES_OUTCOME = NO
```

Frozen runner SHA256:

```text
2ba1bb1da1269a63ba6a9e5d2c3e155148acef46f88d10ea8b5ba3b3e2504f29
```

Pre-holdout recovery tests:

```text
4 / 4 PASS
```

## 6. One-time holdout generator result

The frozen 39-row holdout was run once after source, runner and manifest hashes
were frozen.

```text
replay rows    = 39
integrity PASS = 39
integrity FAIL = 0
```

Archetype distribution:

```text
CONFIRMED_HL_BOS_CONTINUATION = 3
SWEEP_CHOCH_BOS               = 3
NO_TRADE                      = 33
```

Whole-cohort successor distribution is diagnostic only:

```text
TP1_FIRST  = 3
STOP_FIRST = 3
NO_TRADE   = 33
```

Holdout generator snapshot:

```text
94d0532a67d14af7692a5158d7f2dd094ef5163936adfb6c626be2cd7e09cad1
```

P2 acceptance remains profile-specific; the six executable Candidate V4 rows
are not pooled into one profile.

## 7. Frozen P2 profile result

The unchanged P2 V2 classifier was applied after the one-time generator run.

| Symbol | Baseline | Causal phase | Successor |
| --- | --- | --- | --- |
| ARUSDT | TP1_FIRST | ACTIVE_CONTINUATION | TP1_FIRST |
| NEARUSDT | STOP_FIRST | ACTIVE_CONTINUATION | TP1_FIRST |
| ZECUSDT | TP1_FIRST | ACTIVE_CONTINUATION | TP1_FIRST |

Profile-specific blocker hits:

```text
POST_PUMP_RETRACE = 0
```

Observed metrics:

```text
profile routed             = 3
successor TP1_FIRST        = 3 / 3 = 100%
positive controls          = 2
positive controls retained = 2 / 2 = 100%
baseline STOP profile rows = 1
baseline STOP repaired     = 1 / 1 = 100%
```

P2 V2 holdout snapshot:

```text
c9d1d64d36d1f95f5f1581008ba0a0b5d55c3dc15ac0abff4e4c0eaae9062f29
```

## 8. Verdict

Performance gates are positive, but the pre-registered minimum sample is not
met:

```text
minimum routed N            = 5
observed routed N           = 3

successor TP1 rate gate     = PASS
positive-control gate       = PASS
minimum sample gate         = FAIL
```

Therefore:

```text
P2_HOLDOUT_PERFORMANCE_FAIL = NO
P2_HOLDOUT_SAMPLE_PASS      = NO
P2_HOLDOUT_STATUS           = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED   = NO
PRODUCTION_PROMOTION        = NO
```

The result must not be converted into a PASS by lowering N from 5.

## 9. Next evidence gate

At least two additional independent
`CONFIRMED_HL_BOS_CONTINUATION` routed cases are required under the exact
frozen classifier.

Evidence order:

```text
1. separately pre-registered historical cohort not used to build P2
2. otherwise natural / forward evidence
```

The next cohort must be declared before profile outcomes are inspected.

Do not:

```text
retune the profile
change POST_PUMP_RETRACE
change 5/5 HL -> BOS geometry to force routes
merge SWEEP_CHOCH_BOS into this profile
rerun or redefine the 39-row holdout
authorize P3 from 3/3
```

## 10. Reproducible source

```text
research/spot_v4_entry_plan_quality_p0_replay_v1_recovered.py
research/spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py
research/spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v1.py
research/fixtures/spot_v4_p2_holdout_20260902_07_manifest_v1.json
tests/test_spot_v4_entry_plan_quality_p0_candidate_v4_recovery_v1.py
```

Runtime holdout outputs remain evidence on the VPS and are not production
configuration.

## 11. Validation

Branch-scoped validation before commit:

```text
Candidate V4 recovery / manifest guards = PASS
P2 Profile Characterization V2 tests    = PASS
documentation-sync checker tests        = PASS
targeted total                           = 16 / 16 PASS
git diff --check                         = PASS
```

The broader `test_spot_documentation_sync_policy.py` currently reports three
failures concerning the pre-existing RC1.1 documentation baseline, Telegram
status text, and strategy-cohort continuity text. The same three failures were
reproduced unchanged on exact `origin/main@063319a...`; they are therefore
baseline repository debt, not regressions introduced by this research branch.
They are not patched here because doing so would expand scope into unrelated
contracts.

## 12. Safety

```text
AUTHORITY                    = RESEARCH_ONLY
STRATEGY_MUTATION            = NO
READY_MUTATION               = NO
TELEGRAM_MUTATION            = NO
PAPER_EXECUTION_MUTATION     = NO
LIVE_ORDER_CHANGE            = NO
BE_AUTHORITY_CHANGE          = NO
PROFILE_THRESHOLD_CHANGE     = NO
GLOBAL_BLOCKER_PROMOTION     = NO
P3_IMPLEMENTATION_ALLOWED    = NO
PRODUCTION_PROMOTION         = NO
SERVICE_RESTART              = NO
```


## Replay integrity follow-up — 2026-09-18

The open-candle scoring defect disclosed by this holdout is closed for new
research replays by `SPOT_V4_REPLAY_INTEGRITY_HARDENING_V1`.

The original Candidate V4 / holdout artifacts are not rewritten. Their frozen
hashes and disclosed 99/99 plan-selection versus 97/99 outcome-score parity
remain historical evidence.

Future independent cohorts must use an explicit `replay_observed_at`, require
the full outcome horizon to have elapsed, and restrict candles to
`close_time <= replay_observed_at`.

P2 remains `HOLD_SAMPLE`.


## P2.2 next independent cohort — pre-registered 2026-09-18

No additional untouched historical `CONTINUATION_V4` cohort exists before the
already-consumed 2 September holdout.

The next evidence cohort is therefore pre-registered without inspecting
outcome:

```text
2026-09-18T00:00:00Z
→ 2026-09-19T00:00:00Z

earliest evaluation:
2026-09-20T00:00:00Z
```

The exact P2 profile and replay stack are frozen. A finalizer fails closed
before the evaluation gate and cannot open signal outcome fields early.

See `docs/SPOT_V4_P2_FORWARD_COHORT_PREREGISTRATION_V1.md`.
