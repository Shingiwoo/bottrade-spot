# Spot V4 — Capital Rotation Sector Taxonomy V1.2 — Infrastructure — 2026-10-06

Status: **SOURCE VALIDATED / SHADOW ONLY / NON-EXHAUSTIVE**

## Scope

This tranche expands the existing partial Capital Rotation taxonomy with the explicitly approved **Infrastructure / Web3 Infra** membership:

```text
QNT
GTC
ZRO
SYN
GRT
FLUX
VTHO
AR
```

No other sector membership is invented in this tranche.

Validation for this tranche: isolated shadow acceptance PASS, isolated UI preview PASS, targeted regression 15 PASS / 1 SKIP, and full Capital Rotation regression 96 PASS / 1 SKIP.

The existing canonical seed sectors remain unchanged:

- L1 / L2
- AI / Data
- DeFi

## Runtime evidence before change

All eight Infrastructure symbols are currently active in the 405-symbol memory snapshot and were previously explicit unclassified symbols.

Existing classified active symbols:

```text
25 / 405 = 6.172839506172839%
```

## Isolated proposed-taxonomy measurement

Using the frozen current Capital Rotation memory snapshot:

```text
sectors                     = 4
active symbols              = 405
classified active symbols   = 33
unclassified active symbols = 372
global taxonomy coverage    = 8.148148148148149%

Infrastructure configured   = 8
Infrastructure observed     = 8
Infrastructure coverage     = 100%
Infrastructure state        = ROTATING
```

This does **not** mean the global taxonomy is complete.

```text
taxonomy_exhaustive     = false
promotion_eligible      = false
promotion_blocked_reason= NON_EXHAUSTIVE_TAXONOMY
```

## Source boundary

The wider UI plan requests broader taxonomy expansion, but it only names one explicit additional sector membership set in this tranche: Infrastructure / Web3 Infra.

Therefore this change adds only that set. Other sectors remain UNCLASSIFIED until their memberships are explicitly defined and approved.

## Deferred Phase B work

Not implemented in this tranche because the source requirement does not define a calculation contract or current producer fields for them:

- breadth 1H / 4H / 24H / 7D / 30D;
- excess strength vs ALT;
- capital-flow expanding/contracting state.

Those require an explicit causal data/metric contract before implementation.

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
