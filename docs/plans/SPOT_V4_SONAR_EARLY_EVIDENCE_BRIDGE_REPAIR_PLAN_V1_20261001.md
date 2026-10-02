# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE REPAIR PLAN V1

Date: 2026-10-01  
Status: **PLANNED / DOCUMENTED / IMPLEMENTATION DEFERRED**  
Repository: Shingiwoo/bottrade-spot

Planning base:

~~~
GIT_MAIN_BASE = addd2f58c3bbfe2e184eb88ab71a0ab19b94b85c
CHANGE_TYPE = REPAIR PLAN / RESEARCH + PRESENTATION
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS_GATE_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_SIGNAL_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
~~~

This document freezes the repair intent derived from the operator review on 2026-10-01 so a future engineering session does not repeat the wrong implementation.

The operator problem is **not**:

~~~
"make external Sonar issue BUY/READY"
~~~

The operator problem is:

~~~
"the system already has useful early-mover evidence,
but the main Live workflow can fail to show that evidence early enough
or preserve it long enough for manual trading."
~~~

The repair therefore targets **lead-time, detection memory, causal joining, and handoff to the Live Trade Decision Board**.

---

## 1. Current source-of-truth

Before implementation, read these sources in this order:

1. latest Git main;
2. exact runtime presentation release + deployment receipt;
3. docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md;
4. docs/plans/SPOT_V4_LIVE_UI_ONE_SCREEN_COMPARISON_BOARD_V3_20261001.md;
5. docs/releases/SPOT_V4_SONAR_V2_COINSONAR_V1.md;
6. docs/canonical/DATA_CONTRACTS.md;
7. current runtime evidence under:
   - spot_v4_micro_sonar_observer_v1;
   - spot_v4_sonar_threshold_shadow_v1;
   - spot_v4_market_mover_forward_evidence_v1;
   - spot_v4_external_intelligence_shadow_v1;
8. SOP analytical methodology / SOP V2.1 principles relevant to NEXT_MOVER, Immediate Flow, anti-chase, causal evidence, and false-negative review.

If chat history disagrees with Git/runtime evidence, Git/runtime evidence wins.

---

## 2. Existing SonarV2 contract remains valid

PR #551 introduced CoinSonar V2 into External Intelligence Shadow.

Current repository contract:

~~~
route                  = /sonar-v2
API                    = /api/v2/external-intel
source_key             = COINSONAR_V2
source_family          = MICRO_ACCELERATION
BS relevance           = HIGH
BF relevance           = MEDIUM
decision_authority     = NONE
execution_effect       = NONE
automatic_promotion    = false
READY mutation         = false
PAPER mutation         = false
Telegram signal change = false
BE mutation            = false
LIVE order change      = false
~~~

Normalized CoinSonar evidence already includes:

~~~
micro_window_seconds
micro_price_change_pct
micro_volume_usdt
buy_volume_usdt
sell_volume_usdt
dominant_side
dominant_pct
alerts_this_hour
observed_at
observed_at_source
stable Telegram post identity
~~~

This safety contract must **not** be weakened.

External Sonar evidence is an early-warning / research input, not a trading authority.

---

## 3. Operator fixtures that exposed the gap

Two live fixtures must be preserved as repair fixtures.

### 3.1 HEMIUSDT

External CoinSonar evidence on 2026-10-01:

~~~
17:35:09 WIB
price            ~0.00648
micro window     5m
micro move       +1.7%
dominant side    BUYS 66%
24h change       +4.0%
alerts/hour      1

17:50:45 WIB
price            ~0.00656
micro window     1m
micro move       +0.6%
dominant side    BUYS 79%
24h change       +5.5%
alerts/hour      2

18:01:15 WIB
price            ~0.00662
micro window     1m
micro move       +0.8%
dominant side    BUYS 67%
24h change       +7.0%
alerts/hour      3
~~~

The operator TradingView screenshot around 18:02 WIB showed HEMI near 0.00662.

Current internal Micro Sonar retained state later showed HEMI as:

~~~
micro_state                  = EARLY_ARMED
rank_1m                      = 6
volume_ratio_vs_prior_median = ~2.13x
persistence_5m.ready         = true
persistence_5m.persistent_up = true
~~~

Important limitation:

> The retained internal history is bounded. It does not by itself prove the exact first internal detection timestamp for the current HEMI episode.

Therefore implementation must reconstruct episode timing from causal event data, not infer it from the current/latest snapshot.

### 3.2 MOVRUSDT

External evidence on 2026-10-01 repeatedly detected MOVR:

~~~
11:46:59 WIB
MICRO_ACCELERATION
price            ~2.131
1m move          +2.2%
24h              +60.1%
alerts/hour      4

11:57:26 WIB
MICRO_ACCELERATION
price            ~2.168
1m move          +3.6%
dominant side    BUYS 75%
alerts/hour      5

11:57:44 WIB
1.5% / 18s
alerts/hour      6

11:59:44 WIB
1.8% / 1m
BUYS 74%
alerts/hour      7

12:00:45 WIB
1.6% / 1m
alerts/hour      8

12:01:06 WIB
2.3% / 20s
alerts/hour      9
~~~

External detections continued later in the day.

Current internal state later showed:

~~~
Micro Sonar:
  micro_state = MICRO_WATCH

Threshold/Attention Sonar:
  sonar_state     = WATCH
  activity_state  = EXTENDED
  attention_score = 17
  change_24h_pct  = +74.31%
~~~

This demonstrates the operator problem:

~~~
useful early evidence existed
→ current system later knew MOVR was active/extended
→ but the main Live workflow did not preserve/present the useful early story
   as an operator-visible attention item.
~~~

---

## 4. Diagnosis

The repair must distinguish four questions:

~~~
1. Was the coin detected?
2. When was it first detected for the current episode?
3. Is it still an active/interesting mover now?
4. Is it currently actionable under canonical BS?
~~~

These are not equivalent.

Current failure modes include:

### A. Lead-time gap

An external micro-acceleration source may observe a meaningful pulse before the internal candidate/ranking stack surfaces the symbol prominently.

### B. Current-state overwrite

A current state such as:

~~~
NORMAL
WATCH
DECAY
EXTENDED
~~~

can obscure the more useful operator fact:

~~~
"this symbol had a strong ignition/persistence episode earlier."
~~~

### C. Handoff gap

A symbol may be:

~~~
external-detected
or
internal-detected
or
Market Mover
~~~

but absent from:

~~~
Trade Decision Board
Rotation Candidates
operator attention flow
~~~

### D. Authority confusion risk

A naive fix could incorrectly transform:

~~~
external detection
→ ENTRY NOW / READY
~~~

That is forbidden.

The correct repair is:

~~~
EARLY DETECTION
→ PRESERVE
→ JOIN CURRENT BS CONTEXT
→ SURFACE TO OPERATOR
→ canonical BS still decides actionability
~~~

---

## 5. Final repair architecture

Target architecture:

~~~
                    BINANCE / MARKET
                          │
            ┌─────────────┴─────────────┐
            │                           │
 INTERNAL MICRO SONAR            EXTERNAL SONARV2
 ATTENTION / FAST                CoinSonar / external feeds
            │                           │
            └─────────────┬─────────────┘
                          ▼
              EARLY EVIDENCE LEDGER V1
                          │
                first_seen / peak
                persistence / recency
                source-specific timing
                lead/lag
                current state
                          │
                          ▼
                   CURRENT BS JOIN
              structure / flow / RS
              anti-chase / room
              opportunity / generation
              current blocker / plan
                          │
                          ▼
               TRADE DECISION BOARD
                          │
                          ▼
                  CANDIDATE DETAIL
~~~

No new execution authority is introduced.

---

## 6. New research/read-model contract

Working name:

~~~
SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1
~~~

Authority:

~~~
READ_ONLY / RESEARCH-PRESENTATION
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
~~~

The bridge is allowed to influence **operator visibility/ranking annotation only**.

It is not allowed to mutate:

~~~
discovery authority
canonical opportunity identity
lane authority
strategy/profile authority
entry qualification
READY
PAPER
Telegram signals
BE
LIVE orders
~~~

---

## 7. Early Evidence Ledger V1

The implementation should create a bounded per-symbol/per-episode ledger.

Minimum conceptual fields:

~~~
symbol

external_first_seen_at
external_last_seen_at
external_peak_at
external_event_count
external_sources[]
external_event_types[]
external_peak_micro_move_pct
external_peak_alerts_this_hour
external_peak_dominant_side
external_peak_dominant_pct

internal_first_seen_at        nullable unless causally reconstructable
internal_last_seen_at
internal_peak_at
internal_peak_state
internal_peak_score/rank      when available
internal_current_state

market_mover_first_seen_at    when available
market_mover_current_rank     when available

bridge_first_seen_at
bridge_last_seen_at
evidence_age_sec

current_opportunity_id        nullable
current_generation_id         nullable
current_bs_present            true|false
current_bs_status
current_blocker
current_plan_available        true|false

lead_lag_external_vs_internal nullable
freshness_state
~~~

### Identity rule

Do not use symbol alone as a permanent episode identity.

When canonical identity exists:

~~~
symbol
+ opportunity_id
+ generation_id where applicable
~~~

When external evidence exists before canonical opportunity identity:

~~~
symbol
+ bounded early-evidence episode
+ stable source event identity
~~~

When a current canonical opportunity later appears, link causally; do not rewrite historical external event timestamps.

### Point-in-time rule

Every joined item must satisfy:

~~~
source_event_at <= bridge_observed_at
~~~

No future outcome, later TP hit, later MFE, or later lifecycle field may be used to reconstruct an earlier detection.

---

## 8. Episode / persistence behavior

The ledger must retain a useful early-detection memory even after the instantaneous state changes.

Required distinction:

~~~
CURRENT STATE
vs
PEAK EARLY STATE
vs
FIRST DETECTION
~~~

Example:

~~~
MOVR

First Detected     11:46
Peak Early State   MULTI-HIT MICRO_ACCELERATION
Peak Persistence   9 alerts/hour
Current State      EXTENDED
Current Action     NO ENTRY / WAIT RESET
~~~

Do not collapse that to:

~~~
MOVR = EXTENDED
~~~

because that destroys the operator-useful history.

### Bounded memory

The ledger must be bounded.

Initial implementation should use a time-bounded rolling retention appropriate to operator use, with exact value frozen in code/tests and documented.

Do not create an unbounded event history in the Live root.

---

## 9. External evidence admission into Trade Decision Board

The Trade Decision Board currently uses:

~~~
rotation_candidates
+ current valid ready_pending_positions
+ OPEN positions as rotation context
~~~

The repair may add:

~~~
+ early_evidence_candidates
~~~

but only as a **non-authoritative attention source**.

### Allowed external-only board status

If a symbol has fresh/persistent early evidence but no current BS candidate:

~~~
Mode   = FAST / WATCH context only
Status = WATCH or DETECTED
Next   = WAIT CURRENT BS QUALIFICATION
~~~

It must never become:

~~~
ENTRY NOW
NEAR ENTRY
READY
~~~

from external evidence alone.

### External + current BS join

If the symbol also has current BS evidence:

~~~
external early evidence
+
current BS structure/flow/RS/anti-chase/room
~~~

then the existing current-BS presentation rules may classify it as WATCH/NEAR/WAIT/etc.

Only the existing valid current plan geometry may produce:

~~~
ENTRY NOW
~~~

---

## 10. Trade Decision Board presentation

Do not add another large Sonar table to the root Live UI.

The one-screen V3 simplification remains valid.

The early-evidence bridge should appear as compact annotations inside the existing Trade Decision Board.

Examples:

~~~
HEMIUSDT / FAST
WATCH
External First 17:35
3 persistent micro alerts
Why: EXT↑ + BUY FLOW + current BS pending
Next: current BS qualification

MOVRUSDT / FAST
WATCH / EXTENDED
External Multi-Hit
Current BS: EXTENDED
Why: strong historical pulse, late now
Next: fresh reset / requalification
~~~

Suggested compact Why tokens:

~~~
EXT↑
INT↑
PERSIST✓
FLOW✓
RS↑
STRUCT✓
MOVER↑
~~~

Do not expose raw Telegram messages in the root table.

---

## 11. Candidate Detail repair

Candidate Detail must answer for every selected symbol:

~~~
Was this coin detected early?
By which layer?
When?
How persistent was it?
What is its current internal/BS condition?
Why is it not actionable yet?
What must happen next?
~~~

Recommended Sonar/Early Detection section:

~~~
02 SONAR / EARLY DETECTION

External Detected     YES
External First Seen   17:35 WIB
External Peak         MICRO_ACCELERATION
External Persistence  3 events

Internal Detected     YES / NO / UNKNOWN
Internal Peak         ...
Internal Current      ...

Current BS Candidate  YES / NO
Current Gate          ...
~~~

If exact internal first detection cannot be reconstructed:

~~~
Internal First Seen = NOT AVAILABLE
~~~

Do not invent a timestamp from current/latest state.

---

## 12. Market Movers mismatch audit

The bridge must explicitly audit:

~~~
Top Gainer / Top Loser
vs
External Early Detection
vs
Internal Sonar
vs
Rotation Candidate
vs
Trade Decision Board
~~~

For any liquid/fresh market mover absent from the Decision Board, Candidate Detail or an audit endpoint must be able to explain one of:

~~~
NO EARLY DETECTION
EARLY DETECTED · NO CURRENT BS CANDIDATE
EARLY DETECTED · CURRENT BS WAIT
EARLY DETECTED · EXTENDED / ANTI-CHASE
EARLY DETECTED · CURRENT PLAN AVAILABLE
STALE EXTERNAL EVIDENCE
LIQUIDITY / UNIVERSE EXCLUDED
~~~

The operator must not have to infer why a mover disappeared from the decision flow.

---

## 13. Ranking semantics

Do not create another opaque global score.

The Trade Decision Board keeps deterministic priority buckets.

Early evidence may affect ordering only after actionability safety.

Conceptual order:

~~~
1. current real-plan actionable
2. current BS near-entry
3. current BS watch + strong fresh early evidence
4. external/internal early-detected + waiting BS qualification
5. ordinary watch/building
6. wait
7. extended/invalid
~~~

Within the same bucket:

~~~
freshness
→ persistence
→ expected-start proximity
→ anti-chase
→ immediate flow
→ RS
→ structure
→ internal/external detection confluence
→ room
→ liquidity
→ source rank
~~~

This is presentation priority only.

---

## 14. SOP V2.1 alignment

The repair must preserve these principles:

~~~
NEXT_MOVER != POTENTIAL_MOVER

Immediate Flow
has higher near-term relevance than
Reservoir Flow

active ignition
can outrank latent fuel

anti-chase always applies

continuous discovery continues
while positions are open

false negatives must be measured

causal evidence only
no future outcome leakage
~~~

Therefore external micro acceleration is useful as:

~~~
early ignition / persistence evidence
~~~

but cannot substitute for:

~~~
current structure
current flow
current RS
anti-chase
entry geometry
canonical qualification
~~~

---

## 15. Required repair fixtures

### Positive fixture A — HEMIUSDT

Acceptance intent:

~~~
external early detection exists
→ ledger preserves first detection + persistence
→ operator can see HEMI as early-detected/watch
→ current BS state remains independent
→ no synthetic plan
~~~

### Positive fixture B — MOVRUSDT

Acceptance intent:

~~~
repeated external acceleration exists
→ ledger preserves multi-hit episode
→ later EXTENDED state does not erase early history
→ operator can see "detected early, extended now"
→ no late-chase promotion
~~~

### Negative controls

Do not validate only against HEMI/MOVR.

Freeze additional negative controls for:

~~~
single isolated external alert
sell-dominant/no-follow-through pulse
stale external alert
thin-liquidity symbol
already-extended mover
external event with no current BS support
~~~

The bridge should improve visibility without turning every external event into a high-priority candidate.

---

## 16. Forward evidence metrics

Before any authority change, collect forward evidence.

Minimum metrics:

~~~
external_detection_count
internal_detection_count
matched_detection_count

external_first_lead_ms
internal_first_lead_ms
external_vs_internal_lead_ms

board_surface_latency_ms

detected_then_plus4_2h
detected_then_plus4_6h
detected_then_plus8_6h

false_attention_rate
stale_attention_rate

external_detected_no_bs_count
external_detected_then_bs_count
external_detected_then_near_count
external_detected_then_ready_count

extended_at_surface_count
anti_chase_block_count
~~~

These are research/reporting metrics.

Do not use post-outcome fields to alter the already-frozen detection classification.

---

## 17. Performance constraints

The current Live UI simplification remains mandatory.

Do not add raw external event history to root payload.

Preferred implementation:

~~~
external collector / persisted state
        ↓
bounded bridge summary cache
        ↓
compact Trade Decision Board annotation
        ↓
per-symbol detail only on click
~~~

Performance requirements:

~~~
browser external-source connections = 0
raw Telegram feed on Live root      = NO
full event ledger on root           = NO
deep per-symbol evidence            = lazy
new scheduler                       = avoid unless proven necessary
Unified BS critical path            = must not block on external source
external source failure             = fail-open for BS / fail-closed for display freshness
~~~

---

## 18. Failure behavior

External data must never block canonical BS.

If external source is stale/unavailable:

~~~
BS continues normally
Trade Decision Board continues from internal sources
external evidence badge = STALE / UNAVAILABLE
no synthetic persistence
no cached event silently presented as fresh
~~~

If current BS identity changes:

~~~
old evidence episode retained historically
new current opportunity linked only if causal
no stale generation rebinding
~~~

---

## 19. Staged implementation — max 20 minutes per session

### SEB-0 — read-only timeline audit

- latest main / runtime / receipt;
- exact HEMI and MOVR causal timelines;
- map internal Sonar, threshold Sonar, Market Mover, Rotation, external intel, Decision Board;
- identify exact first point where each fixture stops being operator-visible;
- no mutation.

### SEB-1 — Early Evidence Ledger V1

- bounded ledger;
- stable source-event identity;
- first/last/peak/persistence fields;
- source freshness;
- no Decision Board integration yet;
- targeted tests.

### SEB-2 — current BS causal join

- link current opportunity/generation when available;
- no historical timestamp rewrite;
- no outcome reads;
- fail-closed stale identity behavior.

### SEB-3 — Trade Decision Board bridge

- add early-evidence candidate source;
- external-only = WATCH/DETECTED only;
- current BS may upgrade presentation according to existing rules;
- ENTRY remains current real plan only;
- no new root table.

### SEB-4 — Candidate Detail

- external first/peak/persistence;
- internal current/peak where causally available;
- current BS candidate/gate;
- clear reason when not surfaced/actionable.

### SEB-5 — mismatch audit

- Market Movers ↔ external ↔ internal ↔ Rotation ↔ Decision Board;
- reason codes for missing/suppressed movers;
- HEMI/MOVR fixtures;
- negative controls.

### SEB-6 — forward validation

- freeze activation watermark;
- collect lead-lag + false-attention metrics;
- no threshold tuning from the same forward cohort;
- verdict: KEEP_SHADOW / REPAIR / PROMOTE_PRESENTATION_ONLY / RETIRE.

### SEB-7 — exact-SHA deploy

Only after tests and review:

~~~
merge exact SHA
→ detached validation
→ immutable release
→ presentation/research-only cutover as scoped
→ parity
→ runtime acceptance
→ receipt
→ docs closeout
~~~

Stop after <=20 minutes per session and report DONE / NOT DONE.

---

## 20. Tests required

At minimum:

~~~
HEMI external first detection preserved
HEMI repeated alert persistence increments correctly

MOVR multi-hit episode preserved
MOVR current EXTENDED does not erase early peak

external-only symbol cannot become ENTRY
external-only symbol cannot become READY
external-only symbol cannot create PAPER
external source failure does not block BS

current valid READY still maps ENTRY NOW
stale READY still clears
OPEN position remains rotation context only

new generation does not reuse stale evidence identity
late HTTP response cannot overwrite current selected symbol

stale external event does not appear fresh
duplicate Telegram post does not increment persistence

market mover absent from BS receives explicit reason
candidate detail does not invent internal first-seen time
~~~

Regression must include existing Live V3, SonarV2, Candidate Detail, Market Movers, Rotation Candidates, Signal Performance, Observation, and canonical governance checks.

---

## 21. Explicit non-goals

This repair does **not** authorize:

~~~
external Sonar -> BUY
external Sonar -> READY
external Sonar -> PAPER
external Sonar -> Telegram signal
external Sonar -> BE
external Sonar -> LIVE order

global gate relaxation
anti-chase relaxation
new strategy thresholds
target/SL synthesis from external data
automatic position rotation
~~~

Do not solve operator visibility by weakening canonical trading safety.

---

## 22. Acceptance criteria

The repair is successful only when the system can answer, for HEMI/MOVR-class cases:

~~~
Did we detect it early?              YES / NO / UNKNOWN
Which layer detected it?             external / internal / both
When was first causal detection?     exact or NOT AVAILABLE
Was detection persistent?            yes/no + bounded count
What was the peak early state?       preserved
What is the current state now?       separate
Is there a current BS candidate?     yes/no
Is it actionable now?                yes/no
Why not?                             explicit current blocker
What must happen next?               explicit next condition
~~~

And the Live UI must be able to surface:

~~~
"detected early, not actionable yet"
~~~

without incorrectly producing:

~~~
"ENTRY NOW"
~~~

---

## 23. Next-session startup checklist

The next engineering chat must:

~~~
1. Read this document completely.
2. Read latest active handoff.
3. Read SonarV2/CoinSonar release contract.
4. Read canonical DATA_CONTRACTS.
5. Verify latest main SHA.
6. Verify current production runtime + receipt.
7. Re-audit HEMI and MOVR from raw causal timestamps.
8. Do not assume current/latest snapshot contains episode-first timing.
9. Execute SEB-0 only.
10. Do not change thresholds or READY authority in the audit session.
~~~

---

## 24. Final intent

The final operating relationship is:

~~~
External Sonar
= early evidence

Internal Sonar
= Binance-native early evidence

Current BS
= current qualification / actionability authority

Trade Decision Board
= operator attention surface

Candidate Detail
= explanation surface

READY / PAPER / BE
= unchanged authorities
~~~

The required improvement is **not more dashboards**.

It is:

~~~
detect earlier
→ remember correctly
→ join causally
→ surface clearly
→ keep authority boundaries intact
~~~


---

## SEB-0 closeout — 2026-10-01

SEB-0 is complete as a read-only causal timeline audit.

Canonical audit document:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB0_AUDIT_20261001.md
```

Accepted findings:

```text
SEB0_FINAL_STATUS = PASS_READ_ONLY_AUDIT

HEMI external source timeline = VERIFIED
MOVR external source timeline = VERIFIED

internal episode-first timestamp:
HEMI = NOT AVAILABLE CAUSALLY from retained Micro/Threshold state
MOVR = NOT AVAILABLE CAUSALLY from retained Micro/Threshold state

external source observed_at != runtime fetched_at
must remain separate

external intelligence:
persisted + /api/v2/external-intel
but NOT a Trade Decision Board source

internal Sonar:
can annotate an existing candidate
but does NOT originate a Trade Decision Board candidate

Candidate Detail:
does not currently join external intelligence
```

No threshold, anti-chase, canonical gate, READY, PAPER, Telegram, BE or LIVE behavior changed.

Next exact task:

```text
SEB-1 — EARLY EVIDENCE LEDGER V1
```

SEB-1 must preserve distinct clocks for source event time, runtime ingestion time and bridge first-seen time. Missing exact internal episode-first timestamps must remain null / NOT_AVAILABLE rather than reconstructed from latest state.


---

## SEB-1 closeout — 2026-10-01

`SEB-1 — Early Evidence Ledger V1` source implementation is complete and merged.

```text
implementation PR        = #563
implementation merge SHA = 1fa88cdb1bd2eefc09494909769a91ddf24b3721
targeted validation      = 20 / 20 PASS
live-data temp probe     = PASS
production runtime       = UNCHANGED
runtime activation       = DEFERRED_TO_SEB7
```

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB1_CLOSEOUT_20261001.md
```

SEB-1 now provides a bounded research ledger with stable episode identity,
separate source/runtime/bridge clocks, persistence and peak/current state.
Exact historical internal first-detection remains
`NOT_AVAILABLE_CAUSALLY` where it cannot be proven.

Current BS joining remains intentionally absent.

Next exact task:

```text
SEB-2 — current BS causal join
```


---

## SEB-2 closeout — 2026-10-01

`SEB-2 — current BS causal join` is complete and merged.

```text
implementation PR        = #567
implementation merge SHA = af7aafe6d35fbb9655b300a3709401f4c7f7f84a
schema                    = SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1@1.1.0
targeted/regression       = 83 / 83 PASS
post-main-sync core       = 20 / 20 PASS
live-data temp probe      = PASS
production runtime        = UNCHANGED
runtime activation        = DEFERRED_TO_SEB7
```

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB2_CLOSEOUT_20261001.md
```

SEB-2 freezes:

```text
current BS source freshness <= 15m
pre-opportunity causal lead <= 6h
generation instance = opportunity_id + generation_id + started_at
changed generation requires post-start evidence
qualification/plan join = exact opportunity_id + generation_id + symbol
symbol-only join = forbidden
future/outcome source read = forbidden
```

Trade Decision Board and Candidate Detail remain unchanged.

Next exact task:

```text
SEB-3 — Trade Decision Board bridge
```


---

## SEB-3 closeout — 2026-10-01

`SEB-3 — Trade Decision Board bridge` is complete and merged.

```text
implementation PR        = #570
implementation merge SHA = cde9c1124994f05cfb95533789f8986a9946fb05
validation                = 130 / 130 PASS
live-data temp probe      = PASS
production runtime        = UNCHANGED
runtime activation        = DEFERRED_TO_SEB7
```

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB3_CLOSEOUT_20261001.md
```

SEB-3 freezes:

```text
external-only = FAST + WATCH/DETECTED only
external-only NEAR ENTRY = FORBIDDEN
external-only ENTRY NOW = FORBIDDEN
ENTRY NOW = current real READY + valid geometry only
existing current candidate gets annotation, not duplicate row
OPEN symbol = no standalone early row
source failure = fail-open for canonical Board
Candidate Detail = unchanged
```

Next exact task:

```text
SEB-4 — Candidate Detail
```


---

## SEB-4 closeout — 2026-10-01

`SEB-4 — Candidate Detail` is complete and merged.

```text
implementation PR        = #578
implementation merge SHA = f23259eccc3350cba7aadcafc2de83da1bd50a95
validation                = 158 / 158 PASS
live HEMI/MOVR probe      = PASS
production runtime        = UNCHANGED
runtime activation        = DEFERRED_TO_SEB7
```

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB4_CLOSEOUT_20261001.md
```

SEB-4 freezes:

```text
Early Evidence-only Board row may open Candidate Detail
clickability != authority
selection identity includes episode_id
internal first-seen unknown remains NOT_AVAILABLE_CAUSALLY
peak state and current state remain separate
Early Evidence mirror READY != ENTRY NOW
ENTRY NOW still requires exact current real READY plan geometry
deep detail remains lazy
raw external history remains off root payload
```

Live HEMI exposed a mismatch for the next stage:

```text
bridge current_bs_status=CANONICAL_READY
bridge current_plan_available=true
bridge current_ready=true
but presentation current READY geometry was unavailable
```

SEB-4 deliberately reports:

```text
Entry Now=NO
READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

and does not synthesize geometry.

Next exact task:

```text
SEB-5 — mismatch audit
```


---

## SEB-5 closeout — 2026-10-02

`SEB-5 — mismatch audit` is complete as a read-only audit.

```text
SEB5_FINAL_STATUS = PASS_READ_ONLY_AUDIT_REPAIR_REQUIRED

audit packet =
/mnt/spot/ext/tmp/seb5_mismatch_audit_20261002

audit doc =
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB5_AUDIT_20261002.md

code mutation    = NO
runtime mutation = NO
```

Primary finding:

```text
Canonical BS READY != PAPER-active READY
```

HEMI does have valid canonical geometry:

```text
Entry   0.00637
Invalid 0.00626
TP1     0.00663
TP2     0.00690
TP3     0.00718
```

but its exact current signal was not admitted by PAPER:

```text
BSP-728cb4772399f040d8f064c4
PAPER gate_admitted=false
reason=SONAR_DECISION_MISSING
current FAST-strength episode=NONE
```

Therefore absence from `ready_pending_positions` is expected consumer-state
behavior, not missing canonical plan geometry.

The remaining defect is explanation-only:

```text
PRESENTATION_EXPLAINABILITY_HANDOFF_MISS
```

Candidate Detail currently sees canonical READY mirror state but not exact PAPER
admission/lifecycle state.

MOVR passed the identity and stale-rearm negative controls:

```text
current BS=WAIT_ENTRY_POLICY / PHASE5_NOT_ENTRYABLE
current Sonar=WAIT_RECLAIM
historical READY revalidation=SUPPRESSED
FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION=ACTIVE
old Early Evidence binding=ARCHIVED
new current opportunity rebind=CAUSAL
```

Current frozen Top-Mover audit:

```text
unique symbols = 44
explicit classifications = 44
unknown = 0
```

Do not advance directly to SEB-6.

Next exact task:

```text
SEB-5R — Consumer-State Mismatch Explanation Bridge
```


---

## SEB-5R closeout — 2026-10-02

`SEB-5R — Consumer-State Mismatch Explanation Bridge` is source-complete and validated.

```text
model = SPOT_V4_CONSUMER_STATE_EXPLANATION_V1
schema = 1.0.0

exact join =
signal_id
+ opportunity_id
+ generation_id
+ symbol

validation = 124 / 124 PASS
runtime activation = DEFERRED_TO_SEB7
```

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB5R_CLOSEOUT_20261002.md
```

HEMI now explains the SEB-5 mismatch without changing actionability:

```text
Canonical READY = YES
Canonical Geometry = AVAILABLE · NOT ENTRY AUTHORITY
PAPER Admission = SUPPRESSED
PAPER Reason = SONAR_DECISION_MISSING
Current FAST Episode = NONE
Entry Now = NO
```

The full canonical geometry is still not copied into an actionable Candidate
Detail plan. `ENTRY NOW` continues to require the existing exact current real
`ready_pending_positions` plan with valid geometry.

Historical/current identity mixing remains fail-closed. MOVR current
`WAIT_TARGET_EXIT_PLAN` cannot inherit an older pending/READY identity.

No discovery, threshold, anti-chase, qualification, READY, PAPER, Telegram, BE,
or LIVE behavior changed.

Next exact task:

```text
SEB-6 — forward validation
```

SEB-7 remains the exact-SHA production activation stage.


---

## SEB-6 source closeout — 2026-10-02

`SEB-6 — forward validation` is source-complete and preregistered.

Canonical closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB6_FORWARD_VALIDATION_20261002.md
```

New research-only model:

```text
SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1@1.0.0
```

Frozen rules:

```text
activation watermark is immutable
historical backfill as forward evidence = forbidden
same-cohort threshold tuning = forbidden
exact external anchor event price only
forward micro-sonar prices only
automatic promotion = false
```

The validator measures:

```text
external/internal detection lead-lag
board-eligible backend latency
+4% in 2h
+4% in 6h
+8% in 6h
false attention
stale attention
BS / near / READY progression
EXTENDED-at-surface
anti-chase block
```

No new scheduler is added. Source hooks into the existing external-intelligence
cycle after Early Evidence bridge PASS.

Isolated VPS anti-backfill acceptance:

```text
existing Early Evidence episodes = 352
registered as forward             = 0
verdict                           = KEEP_SHADOW
reason                            = WAIT_FORWARD_SAMPLE
```

The isolated watermark is test-only.

Production forward cohort remains:

```text
NOT STARTED
```

because runtime activation remains the responsibility of:

```text
SEB-7 — exact-SHA production activation
```

At SEB-7 the first successful validator cycle must create and persist the real
production activation watermark. Do not copy the isolated test watermark.


---

## SEB-7 predeploy checkpoint — 2026-10-02

The exact-SHA cutover harness is merged:

```text
PR=#588
DEPLOY_SHA=dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947
```

Detached validation and read-only runtime staging passed:

```text
targeted regression=61/61 PASS
core stage parity=6/6 PASS
web stage parity=21/21 PASS
presentation read-only preflight=PASS
```

Production runtime remains unchanged because root is required for the atomic
research + presentation cutover. SentinelX sudo policy does not authorize that
operation.

Root handoff:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB7_ROOT_CUTOVER_HANDOFF_20261002.md
```

SEB-7 remains incomplete until the receipt proves the exact-SHA cutover,
production activation watermark, runtime parity and safety gates.


### SEB-7 retry V2 note — 2026-10-02

First root attempt at `dd4fbc3c...` auto-rolled back after an over-strict
HTTP acceptance assertion required `entry_now is False` on a compact
Early-Evidence row that intentionally has no such field.

Runtime/trading logic was not the failure domain.

V2 acceptance validates the actual authority contract and forbids
`entry_now == true` while requiring all read-only mutation guards.

The failed-attempt watermark `2026-10-01T22:52:01.846050Z` is invalidated by
rollback and must not be reused. Retry creates a new forward watermark.


### SEB-7 retry V2 exact deployment identity

```text
PR=#590
DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40
PREDEPLOY=64/64 PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
ROOT_REQUIRED=YES
```

The retry must create a new forward activation watermark after the safe
rollback of the first attempt.


---

## SEB-7 final closeout — 2026-10-02

```text
SEB7_FINAL_STATUS=PASS
DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40

CORE_RUNTIME_HASH_PARITY=6/6 PASS
WEB_RUNTIME_HASH_PARITY=21/21 PASS

EARLY_EVIDENCE_RUNTIME=ACTIVE
FORWARD_VALIDATOR_RUNTIME=ACTIVE

PRODUCTION_FORWARD_WATERMARK=
2026-10-01T23:09:25.097436Z

WATERMARK_PERSISTENCE=PASS
HISTORICAL_BACKFILL_AS_FORWARD=NO

HTTP_AUTHORITY=PASS
UNIFIED_BS_TIMER=active
PAPER_TIMER=active
BE_TIMERS_ENABLED=0

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

SEB-0 through SEB-7 are complete.

The system now enters the normal forward evidence collection period.

Current state:

```text
KEEP_SHADOW
WAIT_FORWARD_SAMPLE
resolved_6h=0
review_min_resolved_6h=30
automatic_promotion=false
```

No same-cohort threshold tuning is permitted.
