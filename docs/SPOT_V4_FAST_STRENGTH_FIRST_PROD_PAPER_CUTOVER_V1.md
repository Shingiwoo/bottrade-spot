# SPOT V4 FAST Strength-First Admission V1 — Prod Paper Cutover Plan

**Date:** 2026-09-28  
**Status:** IMPLEMENTATION-READY / PAPER-ONLY  
**Repository:** Shingiwoo/bottrade-spot  
**Scope:** FAST lane only  
**Live-order effect:** NONE  
**MEDIUM/SWING behavior change:** NONE  
**Primary objective:** change FAST from broad structure-driven signal production into a strength-first, quick-scalping lane that admits only current leaders detected before or during early expansion.

---

## 1. Executive decision

FAST must no longer mean:

> a symbol has a technically valid structure, therefore create a new FAST signal.

FAST must mean:

> a symbol is already showing current relative leadership, fresh/renewed attention, enough immediate flow and enough room for a quick move; only then may FAST qualification decide whether an entry is actionable.

Canonical direction:

```text
STRENGTH DISCOVERY
        ↓
LEADER / IGNITION DETECTION
        ↓
FAST QUALIFICATION
        ↓
ENTRY AUTHORITY
        ↓
PAPER SIGNAL
```

Not:

```text
GLOBAL STRUCTURE SCAN
        ↓
VALID STRUCTURE
        ↓
FAST SIGNAL
        ↓
HOPE FOR FOLLOW-THROUGH
```

The existing Micro Sonar, Major-Mover Precursor, Sonar Fast Qualification and Sonar Entry Decision components already implement most of the observation/qualification stack. The missing production step is to use a fresh actionable Sonar Entry Decision as an **admission gate for FAST paper signals**.

---

## 2. Evidence — current FAST quality is not acceptable for a quick-scalping lane

### 2.1 Audit window

Runtime audited:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Paper signal source:

```text
research/spot_v4_signal_dev_paper_v1/signals/*.json
```

Exact 24-hour observation window:

```text
2026-09-26 23:15:07 UTC
→
2026-09-27 23:15:07 UTC
```

Equivalent WIB:

```text
2026-09-27 06:15:07 WIB
→
2026-09-28 06:15:07 WIB
```

Classification rule for this audit:

- `TP1_PLUS`: `highest_tp_hit >= 1`;
- `INVALID_BEFORE_TP1`: terminal state INVALID with no TP1;
- `CLOSED_BEFORE_TP1`: paper position closed by PRE_TP1_FAILURE without TP1;
- `OPEN_NO_TP1`: still open at snapshot and no TP1.

This avoids misclassifying a signal that reached TP1 and later became INVALID.

### 2.2 All signal results

```text
ALL SIGNALS              = 100
TP1_PLUS                 = 21
INVALID_BEFORE_TP1       = 53
CLOSED_BEFORE_TP1        = 20
OPEN_NO_TP1              = 6
TP1_PLUS_RATE            = 21.00%
```

The operator observation “100 signals / 53 invalid” is therefore confirmed by runtime data.

### 2.3 FAST-only results

```text
FAST SIGNALS             = 95
TP1_PLUS                 = 20
INVALID_BEFORE_TP1       = 49
CLOSED_BEFORE_TP1        = 20
OPEN_NO_TP1              = 6

TP1_PLUS_RATE_ALL_FAST   = 21.05%
```

Resolved/closed FAST denominator:

```text
RESOLVED_OR_CLOSED_FAST  = 89
TP1_PLUS                 = 20
NO_TP1_CLOSED            = 69

TP1_PLUS_RATE_RESOLVED   = 22.47%
NO_TP1_RATE_RESOLVED     = 77.53%
```

This is the core problem.

For a lane whose intended job is fast scalping, a 77.53% resolved/closed no-TP1 rate means FAST is currently acting too much like a broad structural admission lane rather than a current-leader execution lane.

### 2.4 Main no-TP1 reasons

Among FAST rows without TP1:

```text
PRE_TP1_NO_FOLLOW_THROUGH_30M   = 31
RAW INVALID                     = 18
PRE_TP1_NO_FOLLOW_THROUGH_60M   = 16
OPEN_NO_TP1                     = 6
PRE_TP1_STALL_AFTER_PROGRESS    = 4
```

The dominant failure is therefore **lack of immediate follow-through**, not absence of a technically valid initial structure.

### 2.5 Burst behavior

One UTC hour in the audited window admitted:

```text
16 FAST signals in one hour
```

FAST should not require a fixed daily signal quota or hard cap, but this burst is evidence that admission is too permissive. Signal count should be an outcome of qualified leadership, not a target.


### 2.6 Multi-day canonical Signal Dev baseline

A second audit used a rolling 7-day query ending at the current runtime snapshot:

```text
NOW      = 2026-09-28 06:29:47 WIB
7D CUT   = 2026-09-21 06:29:47 WIB
```

However, the current canonical Signal Dev dataset only begins admitting rows at:

```text
EARLIEST CURRENT ADMISSION = 2026-09-23 16:46:47 WIB
OBSERVED DATA SPAN         = 109.58 hours ≈ 4.57 days
```

Therefore the runtime value `signal_count=534` must **not** be described as “534 FAST signals in seven complete days”.

Actual lane distribution for the current 534-signal cohort:

```text
ALL SIGNALS = 534

FAST        = 355
MEDIUM      = 24
SWING       = 12
UNKNOWN     = 143
```

FAST outcome classification:

```text
FAST TOTAL                 = 355
TP1_PLUS                   = 146
INVALID_BEFORE_TP1         = 174
CLOSED_BEFORE_TP1          = 25
OPEN_NO_TP1                = 10

NEVER_HIT_TP1_AT_SNAPSHOT  = 209 / 355 = 58.87%

RESOLVED_FAST              = 345
RESOLVED_NO_TP1            = 199
RESOLVED_TP1_PLUS          = 146

RESOLVED_NO_TP1_RATE       = 57.68%
RESOLVED_TP1_PLUS_RATE     = 42.32%
```

Important terminology:

- `174` are literally terminal `INVALID` before TP1.
- `25` additional FAST positions were closed by PRE_TP1_FAILURE without TP1.
- `10` were still open without TP1 at the audit snapshot.
- Therefore “200+ FAST that never hit TP1” is directionally correct **only when grouping all no-TP1 states**, but the resolved failure count is `199`, while the snapshot no-TP1 count including still-open positions is `209`.

Observed FAST production rate over the available 109.58-hour cohort is approximately:

```text
355 FAST / 4.57 days ≈ 77.7 FAST signals/day
534 ALL  / 4.57 days ≈ 116.9 signals/day
```

This strengthens the architectural conclusion: the current FAST lane is not selective enough for a quick-scalping/current-leader mandate.

No fixed daily quota should be introduced; the required repair is admission quality, not an arbitrary rate limiter.


---

## 3. Current runtime already has most required components

Current canonical paper runtime reports:

### Micro Sonar

```text
MODEL=SPOT_V4_MICRO_SONAR_OBSERVER_V1
SYMBOLS=351
MICRO_WATCH=144
BUILDING=39
EARLY_ARMED=15
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### Major-Mover Precursor

```text
MODEL=SPOT_V4_MAJOR_MOVER_PRECURSOR_V1
ROWS=356
PRE_HYPER_WATCH=2
HYPER_ARMED=0
IGNITION_READY=0
IGNITION_ACTIVE=1
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### Sonar Fast Qualification

```text
MODEL=SPOT_V4_SONAR_FAST_QUALIFICATION_V1
SELECTED=6
EARLY_ENTRY_VALID=0
BREAKOUT_CONFIRMATION=1
SECOND_LEG_ARMED=0
REACCEL_WATCH=0
WAIT_RETEST=1
WAIT_RECLAIM=4
CHASE=0
INVALID=0
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### Sonar Entry Decision

```text
MODEL=SPOT_V4_SONAR_ENTRY_DECISION_V1
DECISIONS=6
ACTIONABLE=1
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### Forward validation

```text
REGISTERED=3634
RESOLVED_180M=3303
ACTIONABLE_RESOLVED=93
PROMOTION_STATUS=FORWARD_COLLECTION_ONLY
AUTOMATIC_PROMOTION=FALSE
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### Root cause

The detection stack exists.

The qualification stack exists.

The actionable classification exists.

But all of it is still observational. The primary canonical paper admission path can create FAST signals without requiring a fresh actionable Sonar Entry Decision.

**Therefore Phase 1 should promote authority, not build another scanner.**

---

## 4. New FAST contract

### 4.1 FAST purpose

FAST is a **quick-scalping / current-leader lane**.

FAST should target symbols that can plausibly produce near-term follow-through because current strength and ignition are already visible.

FAST is not:

- a generic small-timeframe strategy;
- a fallback when BTC is weak;
- a lane for every symbol with a good structure;
- a repeated signal generator while the same setup remains technically valid;
- a late top-gainer chase lane.

FAST **may** trade an already-active major mover when a fresh/retest/reacceleration/second-leg scalp entry remains valid. Major-mover status does not automatically imply CHASE.

### 4.2 FAST must work in both BTC directions

FAST candidate discovery must be relative, not directional.

#### BTC rising

Candidate should outperform BTC, not merely rise with BTC.

Evidence preference:

```text
coin return > BTC return
RS 15M/1H positive or improving
RS 4H supportive
fresh volume / rank acceleration
immediate flow not deteriorating
```

#### BTC sideways

Candidate should show independent ignition:

```text
rank acceleration
price velocity
RVOL / quote-volume acceleration
positive RS
accepted structure
```

#### BTC correcting

Candidate should show resilience/outperformance:

```text
BTC down
coin flat/up or materially less weak
RS 15M/1H positive
downside-resilience evidence
no immediate-flow collapse
```

BTC correction is therefore **not the definition of FAST**. It is only one market condition in which relative leaders may become easier to identify.

Full market FAIL may reduce admission/sizing expectations, but FAST candidate discovery remains strength-first.

---

## 5. Target architecture

```text
BINANCE SPOT UNIVERSE
        │
        ├── Market Mover Memory 1H / 4H / 24H
        ├── Micro Observer 1M
        ├── Persistence 5M
        ├── Unified Attention Sonar
        ├── Fresh Rotation
        └── Major-Mover Precursor
                ↓
        STRENGTH-FIRST LEADER DETECTOR
                │
                ├── price velocity 1M / 5M
                ├── RVOL / quote-volume acceleration
                ├── rank velocity
                ├── RS vs BTC 15M / 1H / 4H
                ├── RS slope 15M / 1H / since detection
                ├── BTC downside resilience when applicable
                ├── OI reservoir 8H / 24H
                ├── OI decision impulse 15M / 1H
                ├── taker / spot immediate flow
                └── room + extension / chase state
                        ↓
               FAST QUALIFICATION
                        │
                        ├── 1H setup authority
                        ├── 15M entry structure
                        └── 5M precision execution
                        ↓
              SONAR ENTRY DECISION
                        │
               ACTIONABLE ONLY?
                  /           \
                YES            NO
                 │              │
      FAST PAPER ADMISSION   OBSERVABILITY
                 │          WAIT / CHASE /
                 │            INVALID
                 ↓
          CANONICAL PAPER
```

---

## 6. Evidence families — do not reduce FAST to one indicator

FAST admission must require multiple evidence families.

### A. Relative-strength family

Required conceptually:

- RS vs BTC 1H positive for current leadership;
- RS 15M not collapsing;
- RS 4H supportive when available;
- RS slope 15M and/or 1H improving;
- `RS since detection` must not be materially negative.

Hard principle:

> Strong static RS from an earlier pump may not preserve FAST authority when forward RS is deteriorating.

### B. Ignition / attention family

At least one meaningful current trigger:

- 1M/5M price velocity;
- quote-volume / RVOL acceleration;
- market-mover rank acceleration;
- fresh breakout acceptance;
- reclaim/retest acceptance;
- reacceleration / second-leg transition.

FAST must detect **transition**, not wait until the symbol is already vertical.

### C. Flow family

Separate:

```text
RESERVOIR
- OI build-up 8H / 24H / since base
- funding / positioning
- latent squeeze fuel

IMMEDIATE
- OI impulse 15M / 1H
- taker persistence
- spot buy / quote-volume persistence
- breakout-volume persistence
```

For an actionable FAST entry, immediate flow must have higher authority than reservoir flow.

Large OI reservoir with taker deterioration is WATCH, not FAST entry.

### D. Geometry / execution family

Required:

- 1H setup valid;
- 15M structure accepted;
- 5M execution trigger;
- not inside meaningful active resistance;
- enough room to canonical TP1 / quick-scalp target;
- not VERTICAL / CHASE;
- failed reclaim blocks admission.

### E. Market context family

BTC and USDT.D remain mandatory context.

Market context changes the strictness of strength requirements; it should not turn FAST into a “BTC-down only” lane.

---

## 7. Paper admission rule V1

Do not duplicate the whole qualification engine inside canonical paper.

Use the existing:

```text
SPOT_V4_SONAR_ENTRY_DECISION_V1
```

as the authority source.

Current actionable actions are already:

```text
DIRECT_ENTRY
BREAKOUT_CONFIRMATION
```

Phase-1 FAST admission should require:

```text
lane == FAST
AND
fresh sonar decision exists for symbol
AND
actionable_entry_shadow == true
AND
action in {DIRECT_ENTRY, BREAKOUT_CONFIRMATION}
AND
decision age <= configured freshness limit
AND
decision candidate identity/generation matches current candidate
AND
not already active for same symbol
AND
no terminal/rearm conflict
```

For FAST rows that fail this gate:

```text
DO NOT CREATE NEW FAST PAPER SIGNAL
DO NOT SEND FAST TELEGRAM SIGNAL
DO RECORD SUPPRESSION REASON
DO KEEP OBSERVABILITY
```

MEDIUM and SWING bypass this new gate unchanged.

---

## 8. Important integration correction

Current canonical paper sequence runs Micro Sonar / Major-Mover / Fast Qualification / Entry Decision as sidecars **after** the primary paper cycle.

That ordering is acceptable for observation, but not for admission authority.

For `PAPER_ENFORCE`, the authoritative FAST decision must be available **before a new FAST signal is admitted**.

Preferred implementation:

1. refresh/load Micro Sonar and bounded Major-Mover context;
2. run bounded Fast Qualification;
3. build Sonar Entry Decision;
4. freeze a cycle decision snapshot;
5. process canonical candidate admission;
6. for `lane=FAST`, join by symbol + generation/episode identity;
7. only admit actionable fresh decisions;
8. process lifecycle normally;
9. publish observability/Telegram after admission.

Do not make a second global deep scan. Qualification remains bounded to detected candidates.

---

## 9. Proposed configuration contract

Add explicit rollout mode:

```text
SPOT_V4_FAST_STRENGTH_FIRST_MODE=OFF|SHADOW|PAPER_ENFORCE
```

Recommended production-paper setting after replay/regression passes:

```text
SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE
```

Additional configuration:

```text
SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE=true
SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS=120
SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING=true
```

Thresholds used inside qualification remain calibration values, not universal market truths.

Do not promote one fixture-specific numeric threshold into a permanent canonical rule without forward evidence.

---

## 10. Failure policy

### FAST

When required strength/decision data is missing or stale in `PAPER_ENFORCE`:

```text
FAST admission = FAIL CLOSED / WAIT_DATA
```

Reason: a strength-first lane should not silently fall back to broad legacy structure admission.

### MEDIUM / SWING

```text
unchanged
```

### Live execution

```text
unchanged / blocked
```

This change is paper-only.

---

## 11. Same-symbol rearm policy

A failed FAST episode must not immediately create another new signal merely because the structure still looks valid.

Rearm requires new evidence, not time alone.

At least one of the following must materially change:

- new generation / episode identity;
- renewed RS slope;
- new accepted breakout;
- new reclaim/retest;
- fresh OI/taker impulse;
- new rank/velocity acceleration;
- second-leg / reacceleration state transition.

This directly targets repeated no-follow-through bursts.

---

## 12. Signal taxonomy

Only these are entry-authority states:

```text
DIRECT_ENTRY
BREAKOUT_CONFIRMATION
```

Internal observational states remain:

```text
WAIT_RETEST
WAIT_PULLBACK
WAIT_RECLAIM
CHASE
INVALID
```

They must not create a new public/paper FAST position.

`REACCEL_WATCH` remains WAIT until its retest/acceptance contract becomes actionable.


## 12A. Major-Mover FAST entry badge

FAST is allowed to enter a symbol that is already a recognized major mover, including patterns represented by QNT / ONE / LSK, **when the entry is still valid for a quick scalp**.

Being a major mover is not itself a rejection reason.

The correct distinction is:

~~~text
MAJOR MOVER + VALID SCALP ENTRY
→ FAST may admit

MAJOR MOVER + VERTICAL / CHASE
→ FAST must suppress / WAIT

MAJOR MOVER + FAILED RECLAIM
→ FAST must suppress / WAIT_RECLAIM

MAJOR MOVER + REACCEL / SECOND LEG + accepted retest
→ FAST may admit
~~~

This follows the SOP V2.1 distinction between **correct mover identification** and **valid entry location**.

### Badge

Any admitted FAST signal whose current decision is backed by Major-Mover / Pre-Hyper evidence should carry:

~~~text
⚡ MAJOR MOVER FAST
~~~

The badge is a presentation/provenance label, not an additional decision authority.

Recommended subtypes:

~~~text
FRESH_IGNITION
REACCELERATION
SECOND_LEG
SQUEEZE
CATALYST_BREAKOUT
~~~

Examples:

~~~text
QNTUSDT
FAST
⚡ MAJOR MOVER FAST · CATALYST_BREAKOUT

ONEUSDT
FAST
⚡ MAJOR MOVER FAST · SQUEEZE / REACCELERATION
~~~

### Badge eligibility

The badge may be attached only when:

~~~text
lane == FAST
AND
signal is actually admitted
AND
major_mover_precursor state is one of:
  HYPER_ARMED
  IGNITION_READY
  IGNITION_ACTIVE
  ACCELERATION
  REACCELERATION_READY
  SECOND_LEG
AND
entry decision is actionable
AND
chase == false
~~~

PRE_HYPER_WATCH alone is not enough for the badge on an entry signal.

### Badge must not bypass anti-chase

The badge must never convert:

~~~text
CHASE
VERTICAL
FAILED_RECLAIM
EXHAUSTION
~~~

into an entry.

A symbol can therefore be:

~~~text
MAJOR MOVER = YES
FAST ENTRY  = NO
~~~

or:

~~~text
MAJOR MOVER = YES
FAST ENTRY  = YES
BADGE       = ⚡ MAJOR MOVER FAST
~~~

### Signal payload

Persist provenance:

~~~json
{
  "fast_signal_badges": [
    {
      "code": "MAJOR_MOVER_FAST",
      "label": "⚡ MAJOR MOVER FAST",
      "subtype": "FRESH_IGNITION|REACCELERATION|SECOND_LEG|SQUEEZE|CATALYST_BREAKOUT",
      "source_model": "SPOT_V4_MAJOR_MOVER_PRECURSOR_V1",
      "source_state": "IGNITION_READY",
      "decision_id": "...",
      "entry_authority_changed": false
    }
  ]
}
~~~

UI / Telegram should show the badge next to the FAST lane label.

This allows operators to distinguish:

- ordinary strength-first FAST scalps;
- FAST entries on current major movers;
- late/vertical movers that were correctly detected but intentionally not entered.

---

## 13. Paper signal evidence payload

Every admitted FAST signal should persist an evidence block:

```json
{
  "fast_strength_first_v1": {
    "mode": "PAPER_ENFORCE",
    "decision_id": "...",
    "decision_at": "...",
    "decision_age_seconds": 0,
    "action": "DIRECT_ENTRY|BREAKOUT_CONFIRMATION",
    "decision_lane": "FRESH|SECOND_LEG|REACCEL",
    "candidate_stage": "...",
    "rs_15m_vs_btc_pp": 0,
    "rs_1h_vs_btc_pp": 0,
    "rs_4h_vs_btc_pp": 0,
    "rs_slope_15m_pp": 0,
    "rs_slope_1h_pp": 0,
    "oi_delta_1h_pct": 0,
    "oi_delta_8h_pct": 0,
    "oi_delta_24h_pct": 0,
    "taker_context": "...",
    "room_pct": 0,
    "chase": false,
    "source_models": []
  }
}
```

The exact schema may reuse current nested decision payload fields; avoid duplicated calculations.

The goal is forensic provenance: every FAST admission must answer **why this symbol was a current leader at admission time**.

---

## 14. Observability counters

Add per-cycle and rolling counters:

```text
fast_legacy_candidates
fast_strength_gate_checked
fast_strength_gate_admitted
fast_strength_gate_suppressed
fast_suppressed_wait_retest
fast_suppressed_wait_reclaim
fast_suppressed_chase
fast_suppressed_invalid
fast_suppressed_stale_decision
fast_suppressed_missing_decision
```

Outcome counters:

```text
fast_tp1_plus
fast_invalid_before_tp1
fast_pre_tp1_failure
fast_open_no_tp1
fast_mfe_30m
fast_mfe_60m
fast_mfe_180m
fast_mae_30m
fast_mae_60m
fast_mae_180m
fast_time_to_tp1
```

Keep comparison:

```text
LEGACY_FAST_WOULD_HAVE_ADMITTED
vs
STRENGTH_FIRST_ADMITTED
```

for audit even after paper enforcement.

---

## 15. Acceptance metrics

Baselines frozen by this document:

```text
24H:
FAST_24H_N                  = 95
FAST_TP1_PLUS_ALL           = 21.05%
FAST_RESOLVED_TP1_PLUS      = 22.47%
FAST_RESOLVED_NO_TP1        = 77.53%
FAST_INVALID_BEFORE_TP1     = 49
FAST_PRE_TP1_CLOSED         = 20

CURRENT MULTI-DAY COHORT (109.58h):
ALL_SIGNAL_COUNT            = 534
FAST_SIGNAL_COUNT           = 355
FAST_TP1_PLUS               = 146
FAST_INVALID_BEFORE_TP1     = 174
FAST_PRE_TP1_CLOSED         = 25
FAST_OPEN_NO_TP1            = 10
FAST_NEVER_TP1_SNAPSHOT     = 209
FAST_RESOLVED_NO_TP1        = 199
FAST_RESOLVED_TP1_RATE      = 42.32%
FAST_RESOLVED_NO_TP1_RATE   = 57.68%
```

Promotion quality must be evaluated on resolved outcomes, not raw signal count.

Initial paper objective:

- materially reduce no-follow-through FAST admissions;
- materially improve TP1+ precision versus 22.47% resolved baseline;
- reduce INVALID-before-TP1 versus 49/95 baseline;
- preserve early detection lead time;
- do not create a chase-rate increase;
- do not increase duplicate/rearm churn;
- no regression in MEDIUM/SWING;
- no live-order effect.

Signal-volume reduction is expected and is **not a failure** if precision and usable lead time improve.

No fixed “signals per day” target should be used.

---

## 16. Required tests

### Unit

1. FAST + fresh actionable DIRECT_ENTRY -> admit.
2. FAST + fresh actionable BREAKOUT_CONFIRMATION -> admit.
3. FAST + WAIT_RETEST -> suppress.
4. FAST + WAIT_RECLAIM -> suppress.
5. FAST + CHASE -> suppress.
6. FAST + INVALID -> suppress.
7. FAST + missing decision -> suppress in PAPER_ENFORCE.
8. FAST + stale decision -> suppress.
9. generation/episode mismatch -> suppress.
10. MEDIUM unaffected.
11. SWING unaffected.
12. one-symbol-one-position remains enforced.
13. failed FAST same-symbol rearm requires evidence transition.
14. live-order mutation remains impossible.

### Regression

- existing canonical paper regression;
- Sonar Fast Qualification tests;
- Sonar Entry Decision tests;
- Major-Mover Precursor tests;
- Telegram route tests;
- duplicate-owner tests;
- PRE_TP1_FAILURE lifecycle tests.

### Historical/replay

Replay the frozen audited 24H cohort and report:

```text
legacy FAST admissions
strength-first FAST admissions
legacy TP1+
strength-first TP1+
suppressed legacy winners
suppressed legacy losers
precision delta
recall delta
lead-time delta
MFE / MAE delta
chase delta
```

A suppression gate must prove it is removing false positives rather than merely reducing all activity.

---

## 17. Immediate prod-paper cutover sequence

### Phase 0 — freeze evidence

Persist this baseline and exact audit window.

### Phase 1 — implement authority bridge

Primary code touchpoints:

```text
screener_v33/spot_v4/sonar_fast_qualification_v1.py
screener_v33/spot_v4/sonar_entry_decision_v1.py
scripts/spot_v4_canonical_signal_dev_paper_v1.py
tests/
```

Prefer minimal change:

- do not redesign the detector;
- expose current decision snapshot before paper admission;
- add a FAST-only admission predicate;
- persist suppression provenance.

### Phase 2 — replay frozen 24H baseline

Run exact-window causal replay.

Do not tune on future candles.

### Phase 3 — PAPER_ENFORCE

Enable only:

```text
FAST
PAPER
```

Keep:

```text
MEDIUM unchanged
SWING unchanged
LIVE unchanged
```

### Phase 4 — forward validation

Compare current legacy-would-admit cohort against strength-first admitted cohort.

No automatic live promotion.

---

## 18. Rollback

Single-switch rollback:

```text
SPOT_V4_FAST_STRENGTH_FIRST_MODE=OFF
```

Rollback must restore legacy FAST paper admission without deleting detector observations or outcome history.

No database/state destructive migration is required.

---

## 19. Non-goals

This change does **not**:

- make all top gainers FAST entries;
- ban QNT/ONE/LSK-style major movers from FAST; valid non-chase scalp entries remain eligible and receive a dedicated Major-Mover FAST badge;
- turn Major-Mover Precursor into a BUY signal;
- require BTC to be falling;
- block FAST whenever BTC is falling;
- change MEDIUM/SWING;
- change target ladder globally;
- enable live orders;
- hard-code LSK/ONE/QNT fixture thresholds as universal rules.

---

## 20. Final architecture statement

The desired invariant is:

> **FAST is not “good structure found quickly.” FAST is “current market leader detected early, then technically qualified for a quick entry.”**

The production paper path should therefore enforce:

```text
DETECT STRENGTH FIRST
→ QUALIFY SECOND
→ EXECUTE FAST THIRD
```

This is the direct architectural repair for the observed 24H failure pattern.

---

## 21. Implementation evidence — 28 Sep 2026

Implementation is built from canonical Git base:

~~~text
BASE_SHA = 1ace396a7cf3b5658fdcfc22f640e22d7e3dae66
~~~

The admission bridge is SPOT_V4_FAST_STRENGTH_FIRST_ADMISSION_V1.

Production service configuration is Git-owned:

~~~text
SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE
SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE=true
SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS=120
SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING=true
~~~

The implementation deliberately adds one additional current-leader requirement
because forward evidence showed that raw Sonar actionable was not selective
enough. The normal path requires Sonar actionable, DIRECT_ENTRY or
BREAKOUT_CONFIRMATION, flow PASS, RS STRONG, decision_lane FRESH, and Micro
Sonar EARLY_ARMED.

Major-Mover FAST uses the same actionable/flow/RS requirements but eligible
Major-Mover precursor provenance may satisfy strength discovery even when the
normal Micro state is not EARLY_ARMED. No daily quota is used.

Stable Sonar decision episodes may be older than 120 seconds when their
decision snapshot is freshly re-evaluated. decision_at is episode identity;
evaluated_at is freshness authority.

### Validation

~~~text
FAST + Sonar targeted tests     = 28/28 PASS
Canonical Signal Dev harness    = 18/18 PASS
Phase9C consumer harness        = 4/4 PASS
~~~

### Frozen forward replay

Source: research/spot_v4_sonar_forward_validation_v1/latest.json
with ACTIONABLE_CALIBRATION_V1_2026-09-27.

~~~text
RAW SONAR ACTIONABLE
N                         = 45
+4% proxy                 = 2 / 45 = 4.44%
+3%                       = 4
+5%                       = 2
median MFE 30m            = 0.3326%
median MFE 60m            = 0.3356%
median MFE 180m           = 0.6116%
median MAE 30m            = -0.9239%
median MAE 60m            = -1.4381%
median MAE 180m           = -2.1194%
median time to +3%        = 105.963m

STRENGTH-FIRST ACTIONABLE
N                         = 6
+4% proxy                 = 2 / 6 = 33.33%
+3%                       = 2
+5%                       = 2
median MFE 30m            = 0.5362%
median MFE 60m            = 0.7921%
median MFE 180m           = 2.3449%
median MAE 30m            = -0.4791%
median MAE 60m            = -1.1935%
median MAE 180m           = -1.7703%
median time to +3%        = 72.500m

SUPPRESSED RAW ACTIONABLE
N                         = 39
suppressed +4% winners    = 0
+4% winner recall         = 100%
~~~

Limitations remain explicit: +4% is a 180-minute maximum-return proxy rather
than exact READY TP1 geometry; Sonar registrations are decision episodes rather
than one-to-one paper signals; and historical rows predate the new persisted
Major-Mover badge object. Post-cutover PAPER evidence remains required.
