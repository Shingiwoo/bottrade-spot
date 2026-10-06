# Spot V4 — Capital Rotation UI Correctness V2 — 2026-10-06

Status: **SOURCE VALIDATED / SHADOW ONLY / PRODUCTION CUTOVER PENDING**

## Scope

This tranche repairs presentation truthfulness for the existing Capital Rotation V1 shadow UI.

It does not change Capital Rotation scoring, candidate selection, downstream qualification, Canonical READY, PAPER settlement, Telegram, BE, or LIVE execution.

## Runtime defect confirmed

The production payload can legitimately contain missing live evidence:

- live_rs_score = null
- oi_reservoir_score = null
- oi_impulse_score = null
- immediate_buy_flow_score = null
- room_score = null
- structure_trigger_score = null

The previous browser formatter used Number(null), which coerces null to numeric zero. As a result, unavailable evidence could render as 0 or a bearish/down arrow.

That was presentation-incorrect because:

- 0 means evidence exists and measured zero/weak;
- — means evidence is unavailable.

## Correctness contract

Capital Rotation UI V2 now preserves:

```text
null / undefined / empty = —
real numeric zero         = 0
real score below 40       = ↓
missing score             = —
```

ROTATION_POTENTIAL and IGNITION_NOW also expose their existing component_coverage metadata.

Example live acceptance:

```text
global taxonomy coverage   = 6.172839506172839%
sample                     = APTUSDT
ignition evidence coverage = 45%
missing ignition evidence  = live_rs_score, oi_impulse_score,
                             immediate_buy_flow_score,
                             structure_trigger_score
```

The score is not hidden; the UI makes the evidence completeness visible next to it.

## Taxonomy clarity

Sector cards now distinguish:

```text
Member coverage  = completeness inside the currently defined sector membership
Global taxonomy  = share of the active market universe covered by the taxonomy
```

Therefore a sector may correctly show Member coverage 100% while Global taxonomy remains about 6.2%.

The UI no longer labels both concepts simply as "Coverage".

## Layout corrections

Top Rotation Candidates uses a tighter Capital-Rotation-specific table width and cell spacing so the primary columns fit normal desktop widths more effectively.

Candidate Detail and Historical Replay now use consistent internal padding. The two panels keep aligned grid height while their content remains independent.

## Evidence coverage semantics

The UI reads existing producer fields only:

```text
rotation_components.component_coverage
rotation_components.missing_components
ignition_components.component_coverage
ignition_components.missing_components
```

No browser market fetch and no new score calculation are introduced.

## Acceptance

```text
JS syntax                         = PASS
targeted UI regression            = 27 PASS / 1 SKIP
full Capital Rotation regression   = 91 PASS / 1 SKIP
isolated real-runtime HTTP        = PASS
null vs real-zero formatter       = PASS
Global taxonomy                   = 6.172839506172839%
Decision authority                = NONE
Rotation score entry authority    = FALSE
```

## Authority boundary

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

Next tranche after production acceptance: taxonomy/Sector Map V2. Fundamental Capital Attractor remains a later separate research-only tranche.

## Root cutover acceptance hotfix

The first production cutover attempt for this UI revision reached presentation cutover successfully, then failed Step 11 because the cutover script still asserted the previous static cache-buster `capital-rotation.js?v=1`. The UI release correctly serves `v=2`.

Auto rollback restored the previous APP/presentation release.

The cutover HTTP acceptance was repaired to discover the Capital Rotation JS/CSS references from the exact served HTML rather than pinning a cache-buster version. It then verifies both served assets and checks the correctness contract:

- null-safe numeric formatter is present;
- component evidence coverage is present;
- sector member coverage wording is present.

Corrected Step 11 preview reproduction: PASS against real shadow runtime data.

Full Capital Rotation regression after the acceptance repair: 92 PASS / 1 SKIP.

## Asset-discovery regex hotfix

The second root cutover attempt reached Step 11 and returned `AssertionError: []` because the new asset-discovery regex was double-escaped inside the Python raw string.

The pattern was corrected from double escapes to the actual regex required for HTML asset references. A new executable regression applies the exact pattern to the checked-in Capital Rotation HTML and requires both:

- `/static/capital-rotation.css?v=2`
- `/static/capital-rotation.js?v=2`

Regex runtime reproduction: PASS.

Full Capital Rotation regression after the regex repair: 93 PASS / 1 SKIP.

The failed attempt again auto-rolled back APP and presentation before leaving production changed.
