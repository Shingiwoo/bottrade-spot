# BOTTRADE-SPOT Architecture

Status: **CURRENT ARCHITECTURE MAP — NON-DUPLICATING**

Normative sector semantics are defined only in `docs/canonical/`. This file shows topology and active-vs-research separation; it does not redefine trading rules.

## Current topology

```text
                         BINANCE SPOT PUBLIC DATA
                                  │
                                  ▼
                          V4 NATIVE DISCOVERY
                                  │
                                  ▼
                    TRACKER / ADMISSION / GENERATION
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ▼                           ▼
        CANONICAL V4 RC1 PAPER PATH     RESEARCH / CHALLENGERS
        active decision authority       no READY authority
                    │                           │
                    ▼                           ├─ Strategy Matrix
             CANONICAL READY                    ├─ Rise Profile
                    │                           ├─ Entry/Timing research
            ┌───────┴────────┐                  ├─ Persistent Opportunity
            ▼                ▼                  └─ Exit/quality research
        Telegram        Immutable BS feed
                              │
                              ▼
                    BOTTRADE-EXECUTE (BE)
```

## Canonical target dependency graph

See [docs/canonical/SYSTEM_CONTRACT.md](canonical/SYSTEM_CONTRACT.md).

## Authority map

See [docs/canonical/SECTOR_REGISTRY.md](canonical/SECTOR_REGISTRY.md).

Important migration fact: the current V4 RC1 paper path still owns several sectors as one active runtime path. G0 does **not** pretend future modular owners are already deployed. Promotion must explicitly replace authority.

## Runtime versus Git

```text
Git reviewed state ≠ automatically deployed state
```

Running behavior is established by exact deployed SHA, deployment receipt and runtime parity. Repository HEAD may be newer because of documentation/research work.

## Research plane rule

Scheduled research components may collect evidence in production telemetry, but:

```text
RESEARCH DATA ≠ CANONICAL DECISION AUTHORITY
```

No research component may write canonical READY unless promoted under [CHANGE_CONTROL.md](canonical/CHANGE_CONTROL.md).

## BS → BE boundary

BS ends at the immutable plan. BE owns exchange mechanics only. See [docs/canonical/sectors/BE_HANDOFF.md](canonical/sectors/BE_HANDOFF.md).

## Historical architecture detail

Pre-G0 architecture text is preserved at the exact pre-G0 commit referenced in [archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md](archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md). Feature-specific historical/research documents remain under `docs/`.
