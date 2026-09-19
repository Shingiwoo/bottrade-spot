# Sector Registry — BOTTRADE-SPOT

Status: **CANONICAL_ACTIVE**
Governance contract: `G0_CANONICAL_GOVERNANCE_V1`

## Authority rule

Each decision sector has exactly one active authority. Research/challenger components may observe or propose alternatives but may not mutate an upstream or peer sector decision.

| Sector | Active BS authority | Output authority | Explicit non-authority |
|---|---|---|---|
| Universe | V4 exact crypto-membership gate | eligible Spot symbol universe | research selectors |
| Discovery | V4 native discovery | discovery/opportunity candidates | Strategy/Profile/Telegram |
| Opportunity | V4 tracker/admission/generation/rearm | opportunity + generation identity/lifecycle | Profile/Telegram |
| Market Context | V4 market-context path | BTC/USDT.D/RS/regime context | Entry/Telegram |
| Lane | current V4 paper routing | FAST/MEDIUM/SWING lane | Profile/Telegram |
| Strategy | current V4 RC1 paper strategy path | strategy family/thesis | Profile/Entry/Telegram |
| Profile | **no active canonical profile override** | reserved profile annotation contract | Rise Profile shadows |
| Entry | current V4 RC1 paper plan path | entry/trigger/invalidation geometry | Strategy/Profile/BE |
| Qualification | current V4 canonical PAPER qualification | READY/WAIT/BLOCK generation decision | Telegram/research |
| Target | current V4 dynamic target/paper plan path | target ladder | BE |
| Exit | current paper management policy | exit-profile identifier/management contract | BE policy invention |
| READY / BS Plan | V4 canonical READY owner | immutable BS plan | Telegram/BE/research |
| Presentation | V4 Telegram adapter | presentation only | all trading decisions |
| BE Handoff | canonical READY feed adapter | immutable plan transport | strategy/entry/targets |
| Exchange Execution | **outside BS** — `Shingiwoo/Bottrade-execute` | order mechanics only | BS thesis mutation |

## Current migration rule

G0 does not claim that all future modular owners are already deployed. Where the current V4 RC1 paper path still owns multiple sectors, it remains the single active runtime authority until a separately reviewed promotion replaces it.

Promotion rule:

```text
RESEARCH
→ QUALIFIED_RESEARCH
→ INDEPENDENT_HOLDOUT
→ FORWARD_VALIDATION
→ PROMOTION_CANDIDATE
→ CANONICAL_PENDING
→ CANONICAL_ACTIVE
```

A PASS test alone never grants authority.
