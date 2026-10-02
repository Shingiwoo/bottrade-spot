# Spot V4 — P2 / A4 Exact Strategy-Profile Integration V2

Status: **SOURCE READY / RESEARCH ONLY / ZERO AUTHORITY**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## 1. Why A4 V2

A4 Phase A already existed from 2026-09-26. It integrated the old ready-feed
snapshot with F2 research annotations and A3.2 Expected Move, but it predates
the current exact-lineage program:

```text
R1 origin preservation
→ R2 exact lineage
→ R3 Strategy Owner V2
→ R4 exact 1m outcome
→ R4.1 frozen profile + target-depth evidence
→ R5 promotion cohort
```

Therefore P2 does not create Strategy/Profile semantics from scratch. It
modernizes A4 so the integration layer consumes already-frozen exact upstream
evidence and fails closed when exact support is absent.

## 2. Source contracts

A4 V2 reads:

```text
Strategy owner:
R3 forward_owners.jsonl
exact signal/opportunity/generation/generation-instance/
market-context/entry-plan identity required

Profile:
R4.1 frozen point-in-time profile
A4 V2 does not recompute or reclassify profile

Expected Move:
A3.2 support-aware calibration

Outcome observation:
R4.1 evaluation_dataset
whose first-edge semantics are parity checked against R4 exact 1m outcome
```

Outcome is attached only after frozen membership and is never used to select
Strategy/Profile or Expected Move evidence.

## 3. Explicit fallback contract

Expected Move selection order:

```text
1. exact lane + Strategy + Profile calibrated case contract
   → EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY

2. exact cell exists but no calibrated case contract
   → EXACT_CELL_MONITOR_NO_CASE_CONTRACT

3. exact cell unsupported but lane proxy has evidence
   → LANE_PROXY_FALLBACK_RESEARCH_ONLY

4. neither exact cell nor supported lane proxy
   → UNSUPPORTED_NO_EXPECTED_MOVE_EVIDENCE
```

All four states remain non-authoritative. A lane fallback never masquerades as
exact Strategy/Profile evidence.

## 4. Live-data dry run before merge

Using current VPS evidence:

```text
R4.1 registrations = 25
integrated          = 25
integrity failures  = 0

owner cells:
FAST_BREAKOUT   = 3
FAST_PULLBACK   = 19
MEDIUM_BREAKOUT = 1
MEDIUM_PULLBACK = 2

profiles:
FAST_EXPLOSIVE      = 3
PULLBACK_EXPANSION  = 20
UNSUPPORTED         = 2

Expected Move selection:
EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY = 20
EXACT_CELL_MONITOR_NO_CASE_CONTRACT     = 3
LANE_PROXY_FALLBACK_RESEARCH_ONLY       = 2

R4/R4.1 observed first edge:
TP1_FIRST    = 5
STOP_FIRST   = 18
WAIT_MATURITY = 2
```

The sparse Strategy problem is still visible: current exact forward owners cover
BREAKOUT/PULLBACK families only. A4 V2 does not invent MOMENTUM,
TREND_FOLLOWING, or REVERSAL semantics to fill empty cells.

## 5. Validation

```text
focused tests = 5 / 5 PASS
py_compile    = PASS
live VPS dry run = PASS_A4_V2_EXACT_INTEGRATION
integrity failures = 0
```

## 6. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

Strategy mutation = false
Profile mutation = false
Expected Move mode change = false
Target mutation = false
Exit mutation = false
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false

outcome feedback to membership = false
outcome feedback to Strategy = false
outcome feedback to Profile = false

new scheduler = false
new market request = false
```

## 7. P2 checkpoint

This closes the first P2 engineering tranche:

```text
P2.1 A4 exact integration source = READY
P2.2 explicit unsupported-cell fallbacks = READY
P2.3 R1/R2/R3 provenance remains upstream authority = PRESERVED
P2.4 R4 exact outcomes remain observation ground truth = PRESERVED
```

It does not solve missing Strategy families. That remains a separate semantics
research problem and must not be solved by relabelling existing BREAKOUT/PULLBACK
rows.


## 8. Governance / rollback contract

```text
PLAN:
ADD_EXACT_R3_R41_A32_RESEARCH_INTEGRATION_WITH_FAIL_CLOSED_FALLBACKS

SECTOR_OWNER:
RESEARCH_OBSERVABILITY

INPUT_CONTRACT_CHANGE:
additive research reads from R3, R4.1 and A3.2 only

OUTPUT_CONTRACT_CHANGE:
new A4 V2 research artifact only

REPLACED_RULE:
none

RETIRED_COMPONENT:
none

ROLLBACK:
remove A4 V2 module, runner and generated artifact;
do not alter R3, R4, R4.1, A3.2 or canonical READY/PAPER state
```


## 9. Exact-SHA runtime closeout

```text
FINAL_STATUS = PASS_P2_A4_EXACT_V2_CUTOVER
DEPLOY_SHA   = 2963a24cd50f193c2a359e42b88b4412ff80400b
DEPLOYED_AT  = 2026-10-02T05:44:02Z

source parity   = 2 / 2 PASS
focused tests   = 5 / 5 PASS
runtime compile = PASS
service restart = NO
scheduler change = NO
new market request = NO
```

Canonical A4 V2 artifact:

```text
evaluated_at       = 2026-10-02T05:44:03.261993Z
source registrations = 25
integrated rows      = 25
integrity failures   = 0

Expected Move evidence:
exact cell case contract = 20
exact cell monitor only  = 3
lane proxy fallback      = 2

owner cells:
FAST_BREAKOUT   = 3
FAST_PULLBACK   = 19
MEDIUM_BREAKOUT = 1
MEDIUM_PULLBACK = 2

profiles:
FAST_EXPLOSIVE     = 3
PULLBACK_EXPANSION = 20
UNSUPPORTED        = 2

observed first edge:
TP1_FIRST     = 5
STOP_FIRST    = 18
WAIT_MATURITY = 2
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P2_A4_EXACT_V2-2963a24c-20261002T054402Z/deploy.receipt.json
```

## 10. Final P2 integration state

```text
P2.1 A4 exact integration              = COMPLETE
P2.2 explicit unsupported-cell fallback = COMPLETE
P2.3 R1/R2/R3 provenance preserved      = COMPLETE
P2.4 R4 exact outcome observation        = COMPLETE

canonical Strategy/Profile authority = UNCHANGED
Expected Move production mode        = PRECALIBRATION / UNCHANGED
automatic promotion                  = NONE
```

Strategy-family coverage is deliberately not fabricated. Current exact forward
owner evidence still covers BREAKOUT/PULLBACK families only; missing MOMENTUM,
TREND_FOLLOWING and REVERSAL semantics remain unsupported rather than inferred.
