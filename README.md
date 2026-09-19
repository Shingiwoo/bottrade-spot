# BOTTRADE-SPOT

Binance Spot signal engine / producer (**BS**).

> **Normative trading rules do not live in this README.**  
> Canonical authority is defined under [docs/canonical/](docs/canonical/README.md).

## Current operating mode

```text
ACTIVE_STRATEGY = 4.0.0-rc1-paper
ACTIVE_RUNTIME  = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE  = PAPER_ONLY
LIVE_TRADING    = false
BLOCK_LIVE_ORDER= true
```

The active runtime is a frozen snapshot. A Git merge does not by itself change running behavior.

## Project boundary

```text
BOTTRADE-SPOT / BS
  decides WHAT is tradable
  + complete immutable trade plan
        ↓
BOTTRADE-EXECUTE / BE
  decides HOW that plan is executed
```

## Canonical navigation

- System contract: [docs/canonical/SYSTEM_CONTRACT.md](docs/canonical/SYSTEM_CONTRACT.md)
- Sector owners: [docs/canonical/SECTOR_REGISTRY.md](docs/canonical/SECTOR_REGISTRY.md)
- Global invariants: [docs/canonical/GLOBAL_INVARIANTS.md](docs/canonical/GLOBAL_INVARIANTS.md)
- Data contracts: [docs/canonical/DATA_CONTRACTS.md](docs/canonical/DATA_CONTRACTS.md)
- Change control: [docs/canonical/CHANGE_CONTROL.md](docs/canonical/CHANGE_CONTROL.md)
- Machine registry: [docs/canonical/canonical_registry.json](docs/canonical/canonical_registry.json)
- Architecture map: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Current release state: [RELEASE_MANIFEST.md](RELEASE_MANIFEST.md)
- Historical chronology: [CHANGELOG.md](CHANGELOG.md)

## Current research boundary

Research/shadow documents remain evidence only unless promoted through the canonical change-control lifecycle.

The currently preregistered P2 forward cohort remains frozen under its own evidence contract; governance work does not reset it or authorize P3.

## Source of truth

For what is actually running:

```text
deployed exact Git SHA
→ deployment receipt + runtime parity
→ current runtime evidence
```

For intended canonical rules in Git:

```text
docs/canonical/
→ reviewed implementation
→ release record
```

Pre-G0 top-level documentation is preserved in Git history and indexed at [docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md](docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md).
