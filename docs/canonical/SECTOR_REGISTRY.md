# Sector Registry — BOTTRADE-SPOT

Status: **CANONICAL_ACTIVE**  
Governance contract: `G0_CANONICAL_GOVERNANCE_V1`

**FINAL ARCHITECTURE FREEZE:** [FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md](FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md).
This registry remains the **actual/current sector authority table**. The final
architecture defines permitted component groups only; it does not create owners,
promote Strategy/Profile, connect BE or override runtime evidence.
No new parallel decision owner, independent READY/PAPER path, or standalone
research/observation subsystem is permitted. Future improvements stay inside
these existing sectors and follow canonical change control.


## Authority rule

Each decision sector has exactly one active authority. Research/challenger
components may observe or propose alternatives but may not mutate an upstream
or peer-sector decision.

| Sector | Active BS authority | Output authority | Explicit non-authority |
|---|---|---|---|
| Universe | V4 exact crypto-membership gate | eligible Spot symbol universe | research selectors |
| Discovery | Unified BS discovery owner: Pure BS native + Fresh Rotation Top-10 internal modules | deduplicated discovery candidates + source provenance | independent Fresh Rotation scheduler / Strategy/Profile/Telegram |
| Opportunity | `SPOT_V4_UNIFIED_OPPORTUNITY_V1` | opportunity identity/lifecycle | Profile/Telegram |
| Market Context | `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1` | causal BTC/USDT.D/RS/regime context | Entry/Telegram |
| Lane | **Unified BS canonical Lane V1** | exact-generation `FAST|MEDIUM|SWING` + sector-authority metadata | symbol-only/reconstructed Lane / Telegram |
| Strategy | **UNPROMOTED for Unified BS V1** | explicit `null` + sector-authority metadata | Strategy Matrix research / legacy strategy |
| Profile | **UNPROMOTED** | explicit `null` + sector-authority metadata | profile/rise shadows |
| Entry | Unified BS final compiler adopting exact Phase-5 generation evidence | canonical entry + structural invalidation | research overlay / BE |
| Qualification | Unified BS final compiler adopting Phase-6 core qualification | canonical QUALIFIED decision | research strategy/profile/room annotations |
| Target | Unified BS final compiler adopting Phase-7 core target | canonical legal target ladder | research target extensions / BE |
| Exit | Unified BS final compiler adopting Phase-7 core exit policy | canonical exit-profile semantics | research runner policy / BE invention |
| READY / BS Plan | selected atomically by `SPOT_V4_READY_AUTHORITY_CUTOVER_V1` | immutable BS plan | Telegram/BE/research |
| Paper / Signal Dev | `SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1` consumes post-activation Canonical READY | paper lifecycle only | Fresh Rotation DEV qualification / BE / live orders |
| Presentation | `SPOT_V4_CANONICAL_PRESENTATION_V1` read-only UI plus existing Telegram Presentation V2 via canonical Signal Dev adapter | Indonesian presentation only; explicit topic/thread required; stale/corrupt canonical sources fail closed | trading decisions / legacy static snapshot fallback / generic General fallback |
| BE Handoff | existing consumer remains unchanged during Phase 8D; Unified READY feed initially disconnected | immutable plan transport after separate cutover | strategy/entry/target mutation |
| Exchange Execution | **outside BS** — `Shingiwoo/Bottrade-execute` | order mechanics only | BS thesis mutation |

## Discovery owner selection

Fresh Rotation Top-10 is an internal BS discovery module. It does not own a
parallel signal lifecycle. The Unified BS scheduler refreshes it as needed,
then Phase 1 merges it with Pure BS by symbol into one persistent opportunity
registry.

```text
PURE BS ───────────────┐
                       ├→ SPOT_V4_UNIFIED_OPPORTUNITY_V1
FRESH ROTATION TOP-10 ─┘
```

The Fresh Rotation scanner source is owned inside `bottrade-spot`; Unified BS no longer depends on a separate Market Intelligence runtime worktree. The legacy standalone `fresh-rotation-top10.timer` is retired after the ownership cutover. The legacy Signal Dev producer remains a separate Phase-9 consumer-retirement concern and is not discovery authority.

## READY owner selection

Before a valid Phase-8D cutover timestamp:

```text
READY OWNER = V4_RC1_PAPER_READY_OWNER
```

At/after a valid shared authority cutover:

```text
READY OWNER = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
LEGACY V4 READY OWNER = SUPERSEDED FOR NEW POST-CUTOVER READY
```

The authority state is non-retroactive and forbids duplicate READY ownership.

Historical legacy READY episodes remain historical. The legacy paper/lifecycle
engine may continue monitoring historical episodes, but it may not emit a new
canonical READY at/after the cutover timestamp.

## Lane promotion boundary

Lane is the first promoted sub-sector of the former Lane+Strategy pair. It is
adopted only from exact-generation Phase-6 evidence using the frozen
Arbitrator-V2 owner policy. Missing/stale/unverified Lane evidence waits
fail-closed. Strategy and Profile remain unpromoted.

## Unpromoted sector rule

A field whose sector is not canonically promoted is not filled from research or
legacy output merely to make a plan look complete.

```text
UNPROMOTED sector
→ canonical key remains explicit null
→ sector_authority marks UNPROMOTED
→ research may exist only as annotation
```

Promotion later requires its own evidence, holdout, forward validation and
explicit Git change-control.

## Current migration rule

The Unified BS Phase 1–8 pipeline may adopt exact causal evidence into its final
plan without granting authority to research overlays that produced unrelated
annotations.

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
