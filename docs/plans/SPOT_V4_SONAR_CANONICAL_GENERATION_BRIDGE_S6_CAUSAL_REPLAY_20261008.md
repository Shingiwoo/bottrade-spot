# SPOT V4 Sonar Canonical Generation Bridge — Session 6 Causal Replay

**Date:** 2026-10-08  
**PR:** #942  
**Scope:** Session 6 only — causal conversion replay  
**Runtime deployment:** NO

## 1. Purpose

Validate the S2-S5 Sonar -> canonical Generation -> Canonical READY -> FAST
Signal Dev PAPER path against the repository's existing forensic fixture
classes without future leakage.

This session does **not** use historical MFE/MAE/TP/SL to decide whether a
fixture is entryable. Historical outcomes remain annotation/evaluation data
only.

## 2. Sources re-read

Repository source facts used by the replay:

- `docs/plans/SPOT_V4_SONAR_TO_SIGNAL_CONVERSION_FORENSIC_V1_20261002.md`;
- `docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB5_AUDIT_20261002.md`;
- `docs/releases/SIGNAL_DEV_FAST_STALE_PLAN_REARM_GUARD_V1.md`;
- PR #942 S1-S5 source and closeouts;
- read-only runtime Sonar / FAST Strength / Unified BS / READY / Signal Dev
  snapshots.

Official Binance Spot API documentation was also rechecked. S6 does not change
order submission, signing, filters, request weight, market-data endpoints, or
exchange-facing execution semantics.

## 3. Historical fixture boundary

Historical evidence supports these classes:

~~~text
SAND  = positive exact-chain control
MANA  = late-promotion / clock-skew conversion gap
ENJ   = persistent identity/revalidation gap
MINA  = entryable -> final-qualification continuity gap
AXS   = early Sonar without early active Generation
HEMI  = Canonical READY but no current FAST episode/decision
MOVR  = current WAIT + historical READY must not rearm on later episode
ALGO  = Canonical READY correctly suppressed by FAST PAPER admission

COTI / PENDLE / PYTH / GRT
      = ARMED outcome controls that did not reach +4% in the frozen 6h window

ACT   = borderline outcome control; +4% only with high MAE
~~~

Important limitation:

The historical source does **not** prove that MANA/ENJ/MINA/AXS would have
passed all of today's current canonical gates at their historical timestamps.
S6 therefore does not relabel them as missed trades.

Instead S6 proves the narrower repair property:

~~~text
if exact current Sonar lineage exists
AND exact current FAST Strength episode exists
AND exact Unified Opportunity binding exists
AND all current Entry/Qualification/#865 gates pass
THEN the repaired path can reach fresh Canonical READY and PAPER admission
without bypassing those gates.
~~~

## 4. Replayed positive path

The deterministic replay uses the actual production functions for:

~~~text
S2 Sonar Generation Request producer
-> Phase 4 Generation
-> Phase 5 Entry Policy
-> Phase 6 Final Qualification
-> Phase 7 Target/Exit
-> Phase 8 Canonical READY
-> FAST Strength-First PAPER admission
~~~

Positive repair classes exercised:

| Fixture | Entry | Qualification | READY | PAPER |
|---|---|---|---|---|
| SAND | ENTRYABLE_RESEARCH_CANDIDATE | QUALIFIED_RESEARCH_CANDIDATE | CANONICAL_READY | PAPER_ELIGIBLE |
| MANA | ENTRYABLE_RESEARCH_CANDIDATE | QUALIFIED_RESEARCH_CANDIDATE | CANONICAL_READY | PAPER_ELIGIBLE |
| ENJ | ENTRYABLE_RESEARCH_CANDIDATE | QUALIFIED_RESEARCH_CANDIDATE | CANONICAL_READY | PAPER_ELIGIBLE |
| MINA | ENTRYABLE_RESEARCH_CANDIDATE | QUALIFIED_RESEARCH_CANDIDATE | CANONICAL_READY | PAPER_ELIGIBLE |
| AXS | ENTRYABLE_RESEARCH_CANDIDATE | QUALIFIED_RESEARCH_CANDIDATE | CANONICAL_READY | PAPER_ELIGIBLE |

All five use current synthetic replay identities derived only from causal inputs.
Historical outcome fields are not passed into any production decision function.

## 5. MANA clock-skew control

The S1 audit recorded a real class where current minute Sonar/FAST Strength can
advance before the latest 5-minute Unified Opportunity snapshot.

Replay:

~~~text
request episode = FSI-MANA-NEW
Unified Opportunity episode = FSI-MANA-OLD

-> WAIT_OPPORTUNITY_BINDING
-> request_ready = false
-> no symbol-only rebinding
~~~

After the next causal Unified Opportunity snapshot exposes the same episode:

~~~text
Unified Opportunity episode = FSI-MANA-NEW
-> GENERATION_REQUEST_CONSUMED
-> fresh Sonar-derived generation
~~~

This is the intended scheduler-clock behavior.

## 6. Negative controls

### HEMI

Historical source:

~~~text
Canonical READY exists
current FAST Strength episode = none
fresh Sonar decision = none
historical PAPER reason = SONAR_DECISION_MISSING
~~~

Replay remains suppressed.

### MOVR

Historical source:

~~~text
current Sonar = WAIT_RECLAIM
current opportunity != historical READY opportunity
historical READY predates current FAST episode
~~~

Replay remains suppressed with the stale-plan guard including:

~~~text
FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN
SONAR_NOT_ACTIONABLE
SONAR_ACTION_NOT_ENTRY
~~~

### ALGO

The historical Canonical READY continues to be a valid negative control:

~~~text
current Sonar = WAIT_RECLAIM
-> PAPER suppressed
~~~

No change turns ALGO into a PAPER entry.

### COTI / PENDLE / PYTH / GRT / ACT

Their documented later MFE/MAE is not an admission input.

S6 asserts that those future outcomes cannot manufacture:

~~~text
current actionable Sonar
exact generation request
fresh Generation
Canonical READY
PAPER admission
~~~

## 7. Current natural runtime control

Read-only runtime snapshot:

~~~text
Sonar evaluated_at = 2026-10-07T22:32:10.632783Z
current decision rows = 6
actionable current decisions = 0
~~~

Observed current controls included:

~~~text
KAVAUSDT = WAIT_RECLAIM
episode  = FSI-43fbf4995eee3e26dcba

ORDIUSDT = WAIT_RETEST
episode  = FSI-2955d0d0a86db96f99f4
~~~

Both remain PAPER-suppressed in replay.

There was no current actionable natural case in the frozen runtime snapshot.
S6 records this as `NOT_AVAILABLE`; no synthetic runtime success is claimed.

## 8. Duplicate controls

The replay verifies:

~~~text
same deterministic SAND replay
-> same generation identity
-> same Canonical READY signal identity

Signal Dev post_activation_rows:
first unseen signal -> one row
same signal in already_admitted -> zero rows
~~~

Result:

~~~text
duplicate_generation = 0
duplicate_signal = 0
~~~

## 9. Validation result

No package installation was performed.

~~~text
Python compile = PASS
S6_CAUSAL_REPLAY = PASS
S6_REPLAY_TEST_COUNT = 9
future_leakage = 0
duplicate_generation = 0
duplicate_signal = 0
runtime_deployment = NO
live_order_change = NO
~~~

Persistent machine-readable evidence:

`research/fixtures/spot_v4_sonar_canonical_generation_bridge_s6_causal_replay_v1.json`

Replay source:

`tests/test_spot_v4_sonar_canonical_generation_bridge_s6_replay.py`

## 10. S6 verdict

~~~text
POSITIVE_CANONICAL_PATH_REACHABLE_WHEN_CURRENT_GATES_PASS = YES
DIRECT_SONAR_READY_BYPASS = NO
DIRECT_SONAR_PAPER_BYPASS = NO
MANA_CLOCK_SKEW_FAIL_CLOSED = PASS
HEMI_MISSING_CURRENT_EPISODE_SUPPRESSED = PASS
MOVR_STALE_READY_REARM_BLOCKED = PASS
ALGO_WAIT_CONTROL_BLOCKED = PASS
HISTORICAL_OUTCOME_USED_FOR_SELECTION = NO
CURRENT_WAIT_CONTROLS_BLOCKED = PASS
CURRENT_NATURAL_ACTIONABLE_CASE = NOT_AVAILABLE
FUTURE_LEAKAGE = 0
DUPLICATE_GENERATION = 0
DUPLICATE_SIGNAL = 0
S6_FINAL_STATUS = PASS
~~~

## 11. Stop point

S6 is complete.

Not performed:

- S7 broad regression/governance across the wider affected surface;
- S8 merge/deploy/natural PAPER acceptance;
- runtime mutation or restart.

Next session must re-check `main` first, then begin S7 only.

## 12. Governance rerun

The PR body Change Manifest and root `RELEASE_MANIFEST.md` are both present
before this commit. This commit intentionally reruns canonical governance after
the prior workflow observed an empty PR body during a transient metadata update.

