# Spot V4 — Four-Candidate Funnel, Reconciliation Guard and Proper Alert Workflow V1

Status: **IMPLEMENTED / PRODUCTION ACCEPTED / K1–K8 CLOSED**

Date: **2026-10-03**

Production acceptance: **2026-10-04**

Project: `Shingiwoo/bottrade-spot`

## Implementation closure — K1 through K8

The implementation described by this plan is production-accepted.

```text
K1  Candidate Reconciliation Read Model
    deploy SHA = a251aaecf316671e49a30a8df9306f1a8f6ed765

K2  Omission Guard + Primary Four
    deploy SHA = b2b6eb9714166df3809d5002ea6c92cc4b434c16

K3  Window-Aware Live Funnel
    deploy SHA = cc3b7fe6d9deb4ee0d201eb1d3726a68e2ba9836

K4  WHY / BLOCKER / NEXT
    deploy SHA = 36a97971a7bb627fad41b37cb204c92eba256a32

K5  One-Click Blocker Alert
    deploy SHA = edeb7b543bff13f6ac56672bb99abd8d4459b7ea

K6  Alert UX Truthfulness
    deploy SHA = ceaf74abb1c35ad6f7f71330fd95d5b946f48f26

K7  Optional enrichment
    not required for K1–K6 acceptance; no hard dependency added

K8  Production Acceptance
    final accepted runtime SHA = ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
    final status = PASS_K8_PRODUCTION_ACCEPTANCE
```

Final K8 acceptance confirmed:

```text
Primary shortlist slots                 = 4
protected candidate omitted silently   = 0
ONE/SAND/GLMR/AI regression            = PASS
weak-candidate padding                 = NO
WHY / BLOCKER / NEXT                   = PASS
Market Window historical prior         = YES
new WIB-only shadow                    = NO
one-click blocker alert                = YES
server-side durable evaluation reused  = YES
Telegram event-only                    = YES
ARMED sends Telegram                   = NO
Candidate Workspace deep-inspection    = YES
new decision score                     = NO
new timer/scheduler/alert engine/topic = NO
Canonical READY mutation               = NO
PAPER mutation                         = NO
BE mutation                            = NO
LIVE order mutation                    = NO
```

Final acceptance receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/SPOT_V4_K8_FINAL_ACCEPTANCE-ceaf74ab-20261003T221341Z/acceptance.receipt.txt`

This closure does not remove the historical plan sections below. They remain the
design and change-control record for the implementation.

## 1. Operator objective

The product objective is not another screener or another research page.

The operator workflow must become:

```text
OPEN LIVE MONITOR
      ↓
UNDERSTAND CURRENT MARKET / SESSION WINDOW
      ↓
SYSTEM RECONCILES ALL CURRENT BS + MARKET SOURCES
      ↓
SYSTEM PRESENTS FOUR PRIORITY CANDIDATE SLOTS
      ↓
OPEN ONLY THE CANDIDATES WORTH INSPECTING
      ↓
CANDIDATE WORKSPACE
      ↓
ENTRY / WAIT / SKIP

if WAIT:
      ↓
ONE-CLICK ALERT FROM CURRENT BLOCKER / NEXT CONDITION
      ↓
LEAVE THE CHART
      ↓
SERVER CONTINUES MONITORING
      ↓
WEB / TELEGRAM NOTIFIES ON ACTUAL REQUALIFICATION EVENT
      ↓
REOPEN CANDIDATE WORKSPACE
```

The system must reduce manual cross-checking. The operator must not need to remember
which symbols were already found by Pure BS, Fast Strength, recent READY,
Second Leg, Sonar, Market Movers or another discovery surface.

## 2. Non-negotiable shortlist size

The primary shortlist has **FOUR candidate slots**.

```text
PRIMARY_SHORTLIST_SLOTS = 4
```

This replaces prior examples that used 1–3 candidates.

Safety rule:

```text
DO NOT pad the four slots with weak candidates.
```

If only two or three candidates satisfy the presentation/reconciliation criteria,
the remaining slot(s) display:

```text
NO QUALIFIED CURRENT CANDIDATE
```

with the reason that no fourth candidate currently meets the required evidence.

## 3. Problem proven by ONE / SAND / GLMR / AI

A recent operator review exposed a product-level omission failure.

The VPS had already detected important movers:

```text
ONE
- Pure BS selected
- Fast Strength active before decay
- canonical READY existed
- later became invalid for fresh entry

SAND
- Pure BS selected
- Fast Strength active
- canonical READY existed
- later became heavily extended from the original entry

GLMR
- Pure BS selected
- Second Leg / strong Fast Strength context
- canonical READY existed
- current state moved to WAIT_RECLAIM

AI
- historically READY
- not a current selected / active main candidate
- old evidence should remain history context, not current priority
```

The failure mode was not discovery failure.

The failure mode was:

```text
broad discovery source
        ↓
premature narrowing
        ↓
current/recent BS evidence not reconciled
        ↓
already-detected movers omitted from the operator shortlist
```

This plan adds a mandatory reconciliation stage so a symbol cannot disappear
without an explicit current disposition.

## 4. Mandatory Candidate Reconciliation Guard

No primary shortlist may be produced directly from one discovery source.

Required union:

```text
BINANCE / MARKET-WIDE MOVERS
+
PURE BS CURRENT SELECTED
+
FRESH ROTATION CURRENT
+
FAST STRENGTH CURRENT / RECENT SAME OPPORTUNITY
+
SECOND_LEG / EARLY_ARMED / REQUALIFICATION STATES
+
CURRENT CANONICAL PLAN
+
RECENT RELEVANT CANONICAL READY
+
SONAR / EXTERNAL EARLY EVIDENCE
        ↓
EXACT-IDENTITY UNION + DEDUPE
        ↓
CANDIDATE_RECONCILIATION_GUARD
        ↓
CURRENT CAPTURABILITY
        ↓
FOUR-CANDIDATE SHORTLIST
```

Discovery source A must never silently erase candidate source B.

## 5. Protected candidate set

A symbol/opportunity enters the protected reconciliation set when at least one
current/recent exact-identity condition is true:

```text
Pure BS selected = true
OR Fresh Rotation current member
OR Fast Strength = ACTIVE / relevant RECENT same opportunity
OR state = SECOND_LEG / EARLY_ARMED / active requalification
OR current canonical plan exists
OR recent canonical READY belongs to the same still-relevant opportunity/lifecycle
```

Protected does **not** mean BUY.

Protected means:

> the candidate must receive an explicit current disposition before it can
> disappear from the operator view.

Allowed disposition:

```text
PRIORITY_NOW
NEAR_ENTRY
REENTRY_WATCH
WATCH_BUILDING
CAPTURED_BUT_EXTENDED
CURRENTLY_INVALID
STALE_OR_SUPERSEDED
HISTORY_ONLY
```

## 6. Omission Guard

Every protected candidate must end with either:

```text
INCLUDED_IN_PRIMARY_4
```

or:

```text
EXCLUDED_WITH_EXPLICIT_REASON
```

Minimum audit fields:

```text
symbol
opportunity_id
generation_id when available
source_membership[]
protected_reason[]
current_disposition
included_in_primary_4
exclusion_reason
evaluated_at
source_freshness
```

Forbidden:

```text
protected candidate
+
included_in_primary_4 = false
+
exclusion_reason = null
```

That state is a presentation/reconciliation defect.

## 7. Exact identity and recent READY policy

Do not keep a symbol protected forever merely because it was READY once.

Use lifecycle-aware identity.

```text
CURRENT READY
→ protected

same opportunity / active lifecycle / current requalification
→ protected

recent terminal move
→ CAPTURED_BUT_EXTENDED / CURRENTLY_INVALID context

old unrelated READY
→ HISTORY_ONLY
```

Forbidden:

```text
symbol-only historical READY join
nearest retrospective join
future outcome used to decide current inclusion
```

Prefer exact `opportunity_id` and `generation_id` where available.

## 8. Regression fixture: ONE / SAND / GLMR / AI

The implementation must include a deterministic regression fixture that proves
the omission guard.

Expected semantic result:

| Symbol | Expected reconciliation class | Primary-4 eligibility |
|---|---|---|
| ONE | CAPTURED_BUT_EXTENDED or CURRENTLY_INVALID after decay | only if current state later requalifies |
| SAND | CAPTURED_BUT_EXTENDED / CHASE | no fresh-entry priority while extended |
| GLMR | REENTRY_WATCH while WAIT_RECLAIM | eligible for watch / one-click reclaim alert |
| AI | HISTORY_ONLY when only old unrelated READY remains | not current primary priority |

The test is about **visibility and correct disposition**, not reproducing exact
future prices.

## 9. Historical WIB session prior — freeze current evidence, no new shadow merely for clock time

PR #582 documented these candidate activity priors:

```text
WINDOW A = 06:00–08:59 WIB
WINDOW B = 12:00–14:59 WIB
WINDOW C = 18:00–20:59 WIB
WINDOW D = 21:00–23:59 WIB
```

The source is the existing forward-high-mover dataset:

```text
/home/coin_screener_v4_0_0_rc1_1/state/forward_high_mover_v4.jsonl
```

A fresh VPS re-audit on 2026-10-03 used the same core episode idea
(exact symbol + first_4pct_at dedupe, then same-symbol 24h episode grouping).

Current evidence:

```text
raw resolved-file lines inspected       = 267,619
deduplicated +4% episodes, Sep-17+      = 1,989

A-D window episodes                     = 1,187
A-D share                               = 59.7%

A-D conditional >=8% continuation       = 47.9%
other-hours conditional >=8%            = 43.1%

A-D conditional >=10% continuation      = 33.4%
other-hours conditional >=10%           = 27.9%

A-D conditional >=20% continuation      = 8.6%
other-hours conditional >=20%           = 7.5%

full Aug-13+ episodes                    = 6,048
A-D full-period share                    = 61.1%
A-D conditional >=10%                   = 32.3%
other-hours conditional >=10%           = 29.0%
```

Disposition:

```text
HISTORICAL_SESSION_PRIOR = ACCEPTED_FOR_OPERATOR_CONTEXT
NEW_SHADOW_SOLELY_TO_REPROVE_CLOCK_WINDOWS = NO
```

The UI may use the existing A-D windows as an operational prior now.

Important distinction:

```text
SESSION PRIOR
= existing historical evidence

CURRENT WINDOW QUALITY
= live BTC / USDT.D / breadth / rotation / flow / volatility / macro context
```

The session prior must not become:

```text
outside A-D = automatic no-trade
inside A-D  = automatic trade
```

If a future PR proposes that window state becomes a new **canonical hard gate or
ranking authority**, that semantic authority change must follow canonical change
control. But no additional shadow is required merely to display/use the already
audited WIB prior in operator decision support.

## 10. Final Live Monitor information architecture

Live Monitor becomes the single candidate-finding surface.

```text
┌────────────────────────────────────────────────────────────┐
│ MARKET NOW                                                 │
│ BTC | USDT.D | REGIME | SESSION | WINDOW | BREADTH | ROT  │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│ QUICK LENS                                                 │
│ BEST NOW | NEAR ENTRY | ONE BLOCKER | EARLY FOLLOWER       │
│ HIGH ROOM | NON-CHASE | MULTI-SOURCE | EXTERNAL LEAD       │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│ FOUR PRIORITY CANDIDATES                                   │
│ action / stage / role / start / remaining / RS / flow      │
│ room / window / blocker / next / alert                     │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│ WATCH / REENTRY / CAPTURED MOVERS                          │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│ MARKET MOVERS / ROTATION UNIVERSE                          │
│ discovery / observational                                  │
└────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────┐
│ OPEN PAPER / ACTIVE NOTIFICATIONS                          │
└────────────────────────────────────────────────────────────┘
```

Candidate Workspace remains the focused deep-inspection page.

## 11. Market header / Window bar

Required visible fields:

```text
BTC
USDT.D
REGIME
CURRENT SESSION
TRADE WINDOW
BREADTH
ROTATION
BS FRESHNESS
OPEN COUNT
```

`TRADE WINDOW` presentation states:

```text
ACTIVE
SELECTIVE
WAIT
AVOID
```

For the first implementation this is a read-only operator interpretation of
existing evidence. It must not mutate canonical READY.

The window detail must explain evidence, for example:

```text
Session Prior    STRONG
BTC Regime       MIXED
Breadth          43%
Rotation         EARLY
Flow             IMPROVING
Volatility       NORMAL
Macro Risk       NORMAL
```

No opaque score.

## 12. Four-candidate read model

Required primary columns:

```text
Coin
Action
Stage
Start
Role
Remaining Move
RS
Flow
Room
Window
Blocker
Next
Alert
```

Optional compact annotations when available:

```text
Sector
External Lead
Source Agreement
Asset Quality
```

Do not promote past percentage gain over remaining move.

```text
PAST MOVE != REMAINING MOVE
```

## 13. Priority grouping

Use semantic groups, not a new unexplained 0–100 score:

```text
PRIORITY NOW      = four slots maximum
NEAR / WATCH
REENTRY WATCH
EARLY / BUILDING
CAPTURED MOVERS
NOT NOW
```

The source score/rank may remain visible as metadata, but it is not the final
operator shortlist authority.

## 14. Quick Lens

Required presentation filters:

```text
BEST NOW
NEAR ENTRY
ONE BLOCKER
EARLY FOLLOWER
HIGH ROOM
NON-CHASE
MULTI-SOURCE
EXTERNAL LEAD
```

Detailed filters may include:

```text
Action
Stage
Lane
Role
RS
Flow
Room
Freshness
Liquidity
Source
Window
Sector
```

Two direct operator filters:

```text
Hide CHASE
Hide NO ROOM
```

## 15. Why / Blocker / Next

Every current candidate must expose an operational explanation.

Example:

```text
WHY
RS strong · sector participation · room +18%

BLOCKER
15M reclaim not confirmed

NEXT
reclaim + hold
```

or:

```text
WHY
leader · flow strong · external confirmation

BLOCKER
CHASE / EXTENDED

NEXT
wait structural reset
```

Avoid generic final text such as only:

```text
wait canonical gate
```

when a more specific canonical blocker/next condition is already available.

## 16. Proper alert workflow — reuse current P7 server infrastructure

Do not build a second alert engine.

Current production already provides:

```text
durable server intake
server-side evaluation
Custom Signal timer
Telegram Custom Signal topic
Live active-notification feed
PRICE / MOVE / BS_ENTRY / CUSTOM_PLAN classes
```

This plan must reuse it.

The remaining product gap is **one-click BS-aware alert creation**.

## 17. One-click Blocker → Alert

A candidate row or Candidate Workspace shows:

```text
BLOCKER
CHASE

NEXT
healthy retest + revalidation

[ ARM ALERT ]
```

The UI translates the current blocker/next condition into a supported alert
condition set.

Initial operator presets:

```text
NEAR ENTRY
ENTRY NOW
BLOCKER CLEARED
CHASE RESET
RETEST READY
BREAKOUT CONFIRMED
CUSTOM
```

Examples:

| Current blocker | Suggested alert |
|---|---|
| CHASE / EXTENDED | CHASE RESET |
| WAIT_RETEST | RETEST READY |
| WAIT_RECLAIM | RECLAIM CONFIRMED |
| WAIT_BOS | BREAKOUT / BOS CONFIRMED |
| WAIT_15M_HL | 15M HL CONFIRMED |
| FLOW_WEAK | FLOW RECOVERY, only if existing evidence supports it |
| RS_WEAK | RS RECOVERY, only if existing evidence supports it |
| NO_ROOM | ROOM REOPENED / resistance clear, if causally representable |
| stale state | fresh BS revalidation / status transition |

The implementation should first map to conditions already supported by the
current server evaluator. Add a new alert condition only when a real evidence
gap is proven.

## 18. Alert UI must reflect actual production behavior

The current product has already moved beyond a browser-only evaluator.

Final UI wording must not mislead the operator with stale semantics such as:

```text
BROWSER LOCAL ALERTS
tab must remain open
```

when the armed alert is actually enrolled into durable server evaluation.

Target wording:

```text
ALERT CENTER
Server evaluated · Web + Telegram delivery
```

Show per alert:

```text
SERVER STATE
ARMED / TRIGGERED / CANCELLED / EXPIRED

DELIVERY
WEB
TELEGRAM
```

Creating/arming an alert must remain silent on Telegram.
Telegram is sent only after the server confirms an actual alert event.

## 19. Requalification notification

A proper alert must explain what changed.

Example:

```text
GTCUSDT · REQUALIFICATION

Previous:
CHASE

Trigger:
CHASE RESET

Current:
Stage     HEALTHY RETEST
RS        STRONG
Flow      POSITIVE
Room      +13.8%
Window    ACTIVE

BS:
NEAR ENTRY

Next:
5M acceptance

Canonical READY:
NO
```

A triggered alert is a call to re-evaluate. It is not automatic BUY authority.

## 20. Candidate Workspace boundary

Candidate Workspace remains:

```text
focused single-symbol deep inspection
5M / 15M / 1H and selectable TF
SnR
HH / HL / LH / LL
canonical BS detail
alert creation
```

Do not turn Candidate Workspace into another market-wide screener.

## 21. Sector Rotation + Asset Intelligence relationship

PR #716 documents:

```text
ASSET INTELLIGENCE
SECTOR ROTATION INTELLIGENCE
```

They are optional enrichment dependencies for this funnel.

Base reconciliation/four-candidate work must not wait for every future
Asset/Rotation field to exist.

When #716 evidence becomes available, it may add:

```text
sector
leader / follower / laggard role
rotation state
asset quality
liquidity quality
FDV / float / unlock caution
catalyst / security annotations
```

without creating a second shortlist owner.

## 22. Work-in-progress compatibility audit — 2026-10-03

Observed Git state before creating this plan:

```text
PR-A Performance Evidence Integrity
#718 / #719 = MERGED / CLOSED

PR-B Sonar Forward Review
#720 = MERGED / CLOSED

PR-C Trigger Multiplicity
#721 / #722 = MERGED / CLOSED

PR-D Phase10C Blocker Evaluation
= next P0 research item in operator backlog

PR #716 Asset Intelligence + Sector Rotation
= OPEN, documentation/research plan

PR #717 SWING lane-native invalidation forensic
= OPEN, documentation/research only
```

Compatibility conclusion:

```text
THIS DOCUMENTATION PR
= SAFE TO MERGE IN PARALLEL
```

Reason:
- this PR adds one new plan file only;
- no runtime file is changed;
- no canonical contract is changed;
- no research evaluator is changed;
- no scheduler is changed;
- no deployment is performed.

Future implementation parallelism:

| Current work | Conflict with Funnel implementation? | Rule |
|---|---|---|
| PR-D Phase10C blocker research | LOW | may run in parallel; Funnel consumes blocker result read-only |
| PR-E R1-R5 disposition | LOW | no UI ownership overlap expected |
| PR-F FAST_PULLBACK holdout | LOW | no UI ownership overlap; no new duplicate scheduler from Funnel |
| PR-G Sonar S3 | LOW | Funnel reads evidence only; do not mutate S3 |
| PR-H Sonar S4 | BLOCKED by PR-G, unrelated | do not couple Funnel delivery to S4 |
| PR-I scheduler cleanup | LOW | Funnel must not add research schedulers |
| PR-J legacy PR cleanup | NONE | repository housekeeping only |
| PR #716 | MEDIUM documentation dependency only | rebase before implementation; enrich later, do not duplicate its schemas |
| PR #717 | LOW | lane-invalidation research remains independent |

Implementation file conflicts must still be checked immediately before each code
PR because the Web presentation can move quickly.

## 23. Implementation phases

### K0 — Plan and no-conflict freeze

This documentation PR.

```text
runtime change = NO
```

### K1 — Candidate Reconciliation Read Model

Build a read-only server projection that:
- unions all required candidate sources;
- preserves exact identities/provenance;
- emits current disposition for every protected candidate;
- does not mutate source ranking or canonical BS.

### K2 — Omission Guard + Four Candidate Selector

Implement:
- explicit exclusion reason for every protected candidate not in primary four;
- four-slot primary shortlist;
- empty slot semantics instead of weak padding;
- deterministic ONE/SAND/GLMR/AI regression fixture.

### K3 — Window-Aware Live Funnel

Add:
- current WIB session prior;
- current window/context presentation;
- Quick Lens;
- Priority/Watch/Reentry/Captured/Not Now grouping;
- no new market fetch if existing data is sufficient.

No new shadow merely for WIB clock windows.

### K4 — Why / Blocker / Next

Normalize the human-readable operational reason from current BS evidence.

### K5 — One-Click Blocker Alert

Map current blocker/next into existing P7 server alert conditions.

No second alert engine.

### K6 — Alert UX Truthfulness

Update stale browser-local wording and show:
- server evaluation state;
- Web delivery;
- Telegram delivery;
- event-only Telegram semantics.

### K7 — Optional #716 Enrichment

Consume Sector Rotation / Asset Intelligence only after their contracts are
available. No hard dependency for K1–K6.

### K8 — Production acceptance + docs

Every code phase requires:
- exact merged Git SHA;
- focused tests + regression;
- runtime/source hash parity;
- current Live/Candidate Workspace HTTP acceptance;
- P7 alert/feed regression;
- deployment receipt;
- Git documentation update.

## 24. Acceptance criteria

The implementation is not complete until:

```text
PRIMARY_SHORTLIST_SLOTS = 4

protected candidate omitted without reason = 0

ONE/SAND/GLMR/AI reconciliation regression = PASS

Pure BS selected candidate can disappear silently = NO
Fast Strength active candidate can disappear silently = NO
Second Leg / Early Armed candidate can disappear silently = NO
same-opportunity recent READY can disappear silently = NO

old unrelated READY contaminates current priority = NO

Market Window displays existing historical prior = YES
new WIB-only shadow requirement = NO

Live operator can filter to four priority candidates = YES
Live operator can see Why / Blocker / Next = YES
Candidate Workspace remains deep-inspection owner = YES

one-click blocker alert = YES
server-side durable evaluation reused = YES
Telegram actual-event delivery preserved = YES
ARMED sends Telegram = NO

new decision score = NO
new canonical READY authority = NO
BE mutation = NO
LIVE order mutation = NO
```

## 25. Change-control declaration

```text
CHANGE_ID=SPOT_V4_FOUR_CANDIDATE_FUNNEL_RECONCILIATION_ALERT_V1_PLAN
PLAN=FOUR_CANDIDATE_WINDOW_AWARE_RECONCILIATION_AND_ALERT_WORKFLOW
SECTOR_OWNER=WEB_PRESENTATION_READ_MODEL + EXISTING_P7_ALERT_PRESENTATION
CHANGE_TYPE=DOCUMENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=docs/plans only
INDIRECTLY_AFFECTED=future Web candidate read-model and P7 alert UX
EXPLICITLY_UNCHANGED=Discovery producers, Opportunity authority, Lane, Strategy, Profile, Entry, Qualification, Target/Exit, Canonical READY, PAPER, Signal Dev, BE, LIVE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=NONE
SCHEMA_VERSION_AFTER=NONE
RESEARCH_EVIDENCE=PR582_WINDOW_AUDIT + 20261003_VPS_WINDOW_REAUDIT + ONE_SAND_GLMR_AI_RECONCILIATION_CASE
HOLDOUT=NOT_APPLICABLE_DOCUMENTATION_PLAN
FORWARD_VALIDATION=NOT_REQUIRED_FOR_EXISTING_WIB_SESSION_PRIOR_PRESENTATION
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=DELETE_DOCUMENTATION_PLAN
DEPLOY_SHA=NOT_APPLICABLE
RUNTIME_PARITY=NOT_APPLICABLE
DOCUMENTATION_UPDATED=YES
```

## 26. Explicit non-actions

```text
DO NOT create another market screener.
DO NOT create another alert engine.
DO NOT create another Telegram route unless current P7 route cannot satisfy the requirement.
DO NOT start a new shadow merely to re-prove A-D WIB windows.
DO NOT use window time as automatic BUY/NO-BUY authority.
DO NOT let external/Sonar evidence bypass BS.
DO NOT allow one discovery source to erase another source silently.
DO NOT use old READY forever by symbol only.
DO NOT pad the primary four with weak candidates.
DO NOT create a new opaque trade score.
DO NOT mutate BE or LIVE execution.
```

## 27. Final Live Monitor UI Design V1

This section freezes the intended **Live page presentation design** so implementation does not stop at backend reconciliation only.

The existing Live page is refined in place. Do not create another operator page.

### 27.1 Desktop information hierarchy

Target desktop layout:

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ BOTTRADE-SPOT · LIVE                                                       │
│ BTC | USDT.D | REGIME | SESSION | WINDOW | BREADTH | ROTATION | BS FRESH  │
│ 84,xxx | 6.xx | MIXED | C 18-20 | ACTIVE | 58% | BROAD ↑ | 34s           │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ QUICK LENS                                                                  │
│ [BEST NOW] [NEAR ENTRY] [ONE BLOCKER] [EARLY FOLLOWER] [HIGH ROOM]         │
│ [NON-CHASE] [MULTI-SOURCE] [EXTERNAL LEAD]                                 │
│ Filters: Lane ▾  Action ▾  Role ▾  Room ▾  Freshness ▾  Sector ▾           │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ FOUR PRIORITY CANDIDATES                                                     │
│                                                                              │
│ #1 EDUUSDT     NEAR ENTRY       EARLY FOLLOWER       WINDOW ACTIVE           │
│    Stage: EARLY EXP   Start: 15-30m    Remaining: +18%    Room: +21%         │
│    RS: STRONG ↑↑      Flow: IMPROVING ↑  Liq: GOOD    Asset: GOOD           │
│    Sources: BS✓ ROT✓ SONAR✓ EXT✓                                             │
│    WHY: broad rotation · strong RS · room healthy                            │
│    BLOCKER: 15M reclaim not confirmed                                       │
│    NEXT: reclaim + hold                                     [OPEN] [🔔]      │
│                                                                              │
│ #2 GUNUSDT     WATCH            FOLLOWER BUILDING      WINDOW ACTIVE          │
│    ...                                                                       │
│                                                                              │
│ #3 GLMRUSDT    REENTRY WATCH    SECOND LEG             WINDOW SELECTIVE       │
│    ... BLOCKER: WAIT_RECLAIM ...                           [OPEN] [🔔]       │
│                                                                              │
│ #4 -- NO QUALIFIED CURRENT CANDIDATE --                                     │
│    Reason: remaining candidates are CHASE / weak RS / no room / stale       │
└──────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────┬─────────────────────────────────┐
│ WATCH / REENTRY / CAPTURED MOVERS          │ ACTIVE ALERTS / NOTIFICATIONS  │
│ ONE  CAPTURED · INVALID/DECAY              │ GLMR  RECLAIM ALERT  ARMED      │
│ SAND CAPTURED · EXTENDED                   │ EDU   15M HL ALERT    ARMED      │
│ AI   HISTORY ONLY                          │ latest triggered event...        │
└────────────────────────────────────────────┴─────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ MARKET MOVERS / ROTATION UNIVERSE                                            │
│ 1H / 4H / 24H movers · sector · role · rotation · BS presence               │
│ discovery only; clicking a row opens/reveals reconciliation state           │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│ OPEN PAPER / ACTIVE POSITIONS                                                │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 27.2 Four priority cards are the visual focal point

The primary four should be cards/rows with stronger visual hierarchy than Market Movers.

Each card must answer in one scan:

```text
WHAT IS IT?
WHY IS IT HERE?
CAN I ENTER NOW?
IF NOT, WHAT BLOCKS IT?
WHAT EXACTLY SHOULD I WAIT FOR?
CAN I ARM AN ALERT WITHOUT MANUAL JSON?
```

Required first-line fields:

```text
symbol
action
stage
role
window
```

Required second-line fields:

```text
start horizon
remaining move
room
RS
flow
liquidity / asset-quality summary when available
```

Required operational footer:

```text
WHY
BLOCKER
NEXT
[OPEN CANDIDATE]
[ARM ALERT]
```

### 27.3 Action visual states

Use semantic states, not a numeric score.

```text
PRIORITY NOW
NEAR ENTRY
WATCH
REENTRY WATCH
CAPTURED / NOT NOW
HISTORY ONLY
```

The UI may use existing design-system colors/badges, but meaning must be consistent:

```text
green-ish emphasis   = actionable / ready-to-check
amber emphasis       = near / waiting on one condition
blue/neutral         = watch / building
muted gray           = captured/history
red/caution          = invalid / chase / no-room / risk
```

Do not use color alone; text label is mandatory.

### 27.4 Window header interaction

The Window chip must be clickable.

Collapsed:

```text
WINDOW: ACTIVE
Session C · 18:00-20:59 WIB
```

Expanded detail:

```text
SESSION PRIOR      STRONG
BTC REGIME         SUPPORTIVE / MIXED / RISK-OFF
USDT.D             RISING / FALLING / NEUTRAL
BREADTH            58%
ROTATION           BROAD / EARLY / NARROW
FLOW               IMPROVING
VOLATILITY         NORMAL
MACRO              NORMAL / EVENT RISK
NEXT RECHECK       next meaningful boundary
```

The historical session prior and current live-window quality must be visually separated.

### 27.5 Quick Lens interaction

Quick Lens uses toggle chips.

Examples:

```text
BEST NOW
NEAR ENTRY
ONE BLOCKER
EARLY FOLLOWER
HIGH ROOM
NON-CHASE
MULTI-SOURCE
EXTERNAL LEAD
```

Multiple lenses may be combined when semantically compatible.

The current filter state must be visible and resettable.

```text
Active filters:
EARLY FOLLOWER · NON-CHASE · ROOM >10%

[RESET]
```

### 27.6 Watch / Reentry / Captured section

This section prevents important BS discoveries from disappearing after they leave the primary four.

Example row:

```text
GLMRUSDT
REENTRY WATCH
Captured by: Pure BS · Fast Strength · READY
Current: WAIT_RECLAIM
Previous READY entry: available in detail
Fresh entry: NO
Next: reclaim + acceptance
[OPEN] [🔔 RECLAIM]
```

Captured mover example:

```text
SANDUSDT
CAPTURED BY BS ✓
Current: EXTENDED / CHASE
Fresh entry: NO
Move from original BS entry: visible when available
Reason excluded from primary four: EXTENDED
```

History-only example:

```text
AIUSDT
HISTORY ONLY
Old READY exists
No current Pure BS/Fast Strength/requalification support
```

### 27.7 Market Movers redesign

Market Movers remains discovery-oriented but gains reconciliation context.

Required columns:

```text
Symbol
1H
4H
24H
Sector / ecosystem when available
Role when available
BS presence
Current disposition
```

Example:

```text
ONE   +x%   +y%   +z%   L1/Infra   Leader   BS✓   CAPTURED_INVALID
```

A mover row must not look more authoritative than the Four Priority section.

### 27.8 Alert button behavior

Every candidate row/card gets an alert control.

Default click opens a compact contextual sheet/modal:

```text
ARM ALERT — GLMRUSDT

Current state:
REENTRY WATCH

Current blocker:
WAIT_RECLAIM

Suggested trigger:
RECLAIM CONFIRMED

Conditions:
✓ BS status / structure condition
✓ freshness
✓ optional price/zone condition if required

Expiry:
[2h] [4h] [6h] [12h] [custom]

Delivery:
✓ Web
✓ Telegram

[ARM ALERT]
```

Advanced/manual JSON stays behind an `Advanced` control.

### 27.9 Active alert presentation

Live Monitor must show only active/relevant alert state, not clutter the page with historical registrations.

Compact row:

```text
GLMRUSDT · RECLAIM CONFIRMED
ARMED 14:22 WIB · Server Evaluated · Telegram ON
```

Triggered row:

```text
GLMRUSDT · REQUALIFICATION
TRIGGERED 15:07 WIB
Previous: WAIT_RECLAIM
Current: NEAR ENTRY
[OPEN CANDIDATE]
```

### 27.10 Candidate Workspace handoff

Clicking `OPEN CANDIDATE` must carry the exact symbol/opportunity context.

Workspace does not re-run a separate market-wide shortlist.

It opens with:

```text
symbol
opportunity identity
current disposition
WHY
BLOCKER
NEXT
alert state
```

then displays the existing chart/evidence tools.

### 27.11 Mobile / narrow-screen behavior

On small screens, do not render the primary four as a wide table.

Use stacked candidate cards:

```text
#1 EDUUSDT
NEAR ENTRY · FOLLOWER · ACTIVE

Remaining +18%
Room +21%
RS STRONG
Flow IMPROVING

Blocker: 15M reclaim
Next: reclaim + hold

[OPEN] [🔔]
```

Order on mobile:

```text
Market Header
Quick Lens
Four Priority
Watch / Reentry
Active Alerts
Market Movers
Open Paper
```

Secondary metadata collapses behind `Details`.

### 27.12 Empty / degraded states

If one source is stale or unavailable, do not blank the whole page if the remaining read model is still valid.

Show explicit health:

```text
Fast Strength: STALE
Sonar: FRESH
Pure BS: FRESH
Market Movers: FRESH
```

Primary candidate inclusion must preserve provenance and indicate degraded evidence.

If reconciliation cannot be completed safely:

```text
PRIMARY SHORTLIST DEGRADED
Reason: exact BS candidate source unavailable
```

Do not silently fall back to a broad-market-only shortlist.

### 27.13 No duplicate operator surfaces

The following remain separate-purpose views:

```text
Live Monitor
= find / filter / prioritize / receive active notifications

Candidate Workspace
= inspect one candidate / arm alerts

SonarV2
= evidence / audit detail

Account
= capital/performance

Signal Performance
= cohort/economic evidence
```

Do not create a second "Candidate Finder" page. Candidate Finder behavior is the new role of the existing Live Monitor.

## 28. UI implementation acceptance

In addition to section 24:

```text
LIVE_PAGE_REDESIGN_IN_PLACE = YES
NEW_OPERATOR_PAGE = NO

FOUR_PRIORITY_VISUALLY_PRIMARY = YES
QUICK_LENS_VISIBLE = YES
WINDOW_BAR_VISIBLE = YES
WATCH_REENTRY_CAPTURED_VISIBLE = YES

WHY_VISIBLE = YES
BLOCKER_VISIBLE = YES
NEXT_VISIBLE = YES

ALERT_BUTTON_PER_CANDIDATE = YES
ALERT_DEFAULT_UX_NO_JSON_REQUIRED = YES
ADVANCED_JSON_STILL_AVAILABLE = YES

SERVER_EVALUATED_WORDING = YES
STALE_BROWSER_LOCAL_WORDING_REMOVED = YES

MOBILE_STACKED_PRIORITY_CARDS = YES
DEGRADED_SOURCE_STATE_EXPLICIT = YES

MARKET_MOVERS_REMAIN_DISCOVERY_ONLY = YES
CANDIDATE_WORKSPACE_DEEP_INSPECTION_OWNER = YES
```



## 2026-10-24 — S8 Pure BS pre-expansion selection repair (NOT DEPLOYED)

**Operator requirement:** prioritize *all* eligible coins showing early precursors before a major price expansion, not BMT specifically, while preserving FAST/MEDIUM/SWING canonical decision gates and monitoring after corrections. This is an in-place repair to an existing selector, **not** a new screener, score, READY path, service, or time-based alert.

### Verified cause and bounded remedy

- S8 native Pure-BS `spot_v4_bs_pure_discovery_refresh_v1/latest.json` snapshot contained **358 eligible**, capped to **60 selected**. Its existing sort ordered WATCH/ARMED provenance first and **maximum current-or-historical peak forward return descending** next. All 60 selected had a previous peak >5%; **80 ARMED candidates below a 4% previous peak were entirely omitted** from the selected cohort. This structurally biases the downstream Phase 1–8 universe toward already expanded coins. The source retained BMTUSDT at Pure-BS rank 1, while BMT remained Phase5 `WAIT_THESIS_RESET` after Phase4 thesis invalidation; the failure of READY is distinct from early detection.
- Existing script `scripts/spot_v4_bs_pure_discovery_refresh_v1.py` was minimally adjusted **within the same cap of 60**: PASS A reserves at most one-third of available slots for existing ARMED/WATCH observations with **both** current and past peak checkpoint-relative movement <4%, sorted by original WATCH/ARMED membership then earliest-observed recency; PASS B fills the remaining slots from the original legacy priority order. Unarmed observations cannot displace WATCH/ARMED. The <4% value is an **admission proxy only, not a verified stage, entry signal, or market suitability score**.
- The new cohort must pass **unchanged** Phase3 structural analysis → Phase4 generation/requalification → Phase5 entry guard → Phase6 market/risk qualification → Phase7 target geometry → canonical Phase8 READY, with BTC/USDT.D, 4% minimum room, and anti-chase preserved. No earlier `READY` is fabricated; Peak/current move remains visible for explanation, but historical peak alone no longer consumes all 60 slots.
- Existing no-new-system/no-extra-cap/source-parity contracts preserved: script and two existing Phase9C tests only. No new scan, job, table, endpoint, Web selection schema, strategy or executor.

### Source and test evidence

- New branch: `fix/s8-pure-bs-preexpansion-priority-20261024`. Prior incorrect READY-only draft PR **#1596 closed without merge**; it would have hidden pre-pump WATCH/NEAR candidates instead of repairing upstream selection.
- Isolated **3/3 regression functions PASS** using the real patched Python source on VPS with module imports stubbed, no production mutation: original selection semantics; early-armed coexistence with active candidates; unarmed must not displace an existing watch. Exact downstream source inspection found no strict consumer check on the selection_policy string: Unified Opportunity consumes only `selected` opportunities.
- **Executable read-only VPS snapshot replay of the exact patched Python source:** baseline main-branch source reproduced the production selected 60/60 **exactly**; patched source selected 60/60 consisting of **20 newly admitted early observational proxies** and **40 retained historical leaders** (20 displaced), preserved **11/11 current Canonical READY symbols**, introduced no duplicate symbols or generation identity. This is **not** evidence that the 20 new candidates satisfy market structure, room, volume, or entry policy. Validation on multi-day as-of snapshots, full integration, next-cycle READY parity, and actual Web response is still required before production release.

### Deployment / rollback status

**REPAIR CODE COMMITTED TO REVIEW BRANCH; DEPLOY NOT PERFORMED; VPS PRODUCTION NOT MODIFIED.** No merge, promotion or restart. MUST use existing immutable-release + rollback procedure. Record exact SHA, service health, candidate-cohort before/after, ready-owner parity, no LIVE/PAPER/BE change, and Web Priority-4 evidence before declaring PASS. If any canonical READY candidate is lost or early selected evidence cannot be processed safely, do not deploy or rollback. The bounded quota may need adjustment against measured false positives before production use. This document records a scoped work-in-progress, **not completed acceptance**.


### 2026-10-24 revision — REAL native pre-pump status, regression found: NO-GO

This supersedes the earlier **20 candidate <4% proxy** description above. That earlier variant was rejected after inspecting the same-cycle scanner `scan_incremental_v3_3.jsonl`: **19/20 proxy picks had no current main/pump setup** and `first_armed_at` was historical, not current. Never merge that earlier heuristic.

The branch now reads only the existing native scanner artifact `discovery_status.json.output_dir/hasil_screener_v3_3.json` from the **same completed scan cycle**. Validity requires a PASS run, an authorized direct child of the existing discovery run folder, no symlink, bounded size, observed/started/completed times within scanner/cycle age bounds, closed candle, market guard, data freshness, the scanner's existing `best_mode=PRE_PUMP_STRUCTURE_ARMED`, and current `status` in `ARMED`, `WAIT_TRIGGER`, or `PRE_PUMP_WATCH`. `AVOID_CHASE`, missing, inconsistent, or stale evidence cannot be promoted. This remains a Phase 1 discovery/watch priority only, not READY or a trade instruction.

**VPS current-data isolated test (snapshot 2026-10-24 03:41 UTC):**
- Four focused stdlib regression functions **4/4 PASS**.
- Exact main-branch baseline reproduced existing Pure BS selection **60/60**.
- Patched replay using real 03:35 UTC native scanner artifact selected **12/12** current pre-pump status names versus **2/12** in existing baseline; **10 promoted** and **10 displaced**, retaining original 60-slot cap.
- Existing canonical **12/12 READY** names remained selected.
- The replay staged a synthetic, time-consistent discovery-status metadata file because SentinelX is **not** authorized to read protected `bs/state`; this is **not live in-place production validation**.

**Blocking downstream regression — DEPLOY REJECTED:** Phase 5 current data shows **ATMUSDT** and **SHELLUSDT** among the ten displaced symbols are `ENTRYABLE_RESEARCH_CANDIDATE` with active generations; Phase 6 still reports `WAIT_LANE_EVIDENCE`, so neither is READY, but neither should lose monitoring by merely changing the Phase 1 cap. Therefore this PR **FAILS coverage preservation** despite 4/4 isolated tests and preserving READY 12/12. Do **not merge/deploy** until the existing selector's bounded admission preserves already-entryable plans **without introducing a cross-phase causal loop**, passes negative tests, and is verified with the exact production release/rollback gate. No application code has been deployed or restarted.

**Current status: BLOCKED / NO-GO; same issue remains open for repair in the existing owner, not a new system.**
