# Spot V4 Signal Planes V1

## Status

This contract separates Spot producer output into two data planes without changing the existing canonical READY contract.

```text
BOTTRADE-SPOT
     |
 Signal Plan
     |
     +-- RESEARCH SIGNAL --------> research_signal_feed.json
     |      Shadow / Paper             SIMULATE only
     |
     +-- CANONICAL READY --------> ready_feed.json
            qualified signal           existing contract
```

## Invariants

### Research plane

Research output is evidence, not execution permission.

Required envelope semantics:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

A research record MUST NOT authorize Binance Demo, Binance Testnet, or Live mutation.

The V1 exporter consumes the existing `SPOT_PAPER_SIGNAL_RESEARCH_V1` state and emits only a pre-execution whitelist. Mutable paper outcomes and broad source snapshots are intentionally excluded. In particular, fields such as MFE, MAE, terminal reason, highest TP hit, and other post-entry results are never exported.

The first implementation is:

```text
scripts/spot_v4_research_signal_feed_v1.py
```

Suggested runtime artifact:

```text
/home/coin_screener_v4_0_0_rc1_1/paper/research_signal_feed.json
```

The artifact is not activated by this source change.

### Canonical READY plane

The existing canonical adapter remains source-of-truth and is not renamed or mutated by Signal Planes V1:

```text
scripts/spot_v4_ready_feed_adapter_p4_v1.py

MODEL=SPOT_V4_CANONICAL_READY_FEED_ADAPTER_P4_V1
SCHEMA_VERSION=1.2.0

runtime artifact:
/home/coin_screener_v4_0_0_rc1_1/paper/ready_feed.json
```

The existing Bottrade-execute PR-14/PR-15 bridge depends on this contract. Backward compatibility is mandatory.

## Ownership boundary

Bottrade Spot owns:

- discovery and market context;
- strategy / rise-profile classification;
- entry planning and causal provenance;
- signal geometry and targets;
- whether an artifact is RESEARCH or CANONICAL READY.

Bottrade Execute owns:

- account routing;
- execution mode;
- sandbox provider selection;
- capital/risk/liquidity checks;
- duplicate and position ownership checks;
- whether exchange mutation is permitted.

A producer signal carries eligibility only. It never carries final execution authority.

## Unified executor routing

The intended downstream model is:

```text
ExecutionMode
  SIMULATE
  SANDBOX
  LIVE

SandboxProvider
  BINANCE_DEMO
  BINANCE_TESTNET
```

Demo and Testnet are providers under the same SANDBOX execution mode. They remain isolated at the account/credential/environment layer.

Research signals:

```text
RESEARCH -> SIMULATE only
```

Canonical READY signals:

```text
CANONICAL_READY -> SIMULATE or SANDBOX
```

Live:

```text
LIVE -> HARD BLOCK
```

## No changes in this contract

```text
canonical READY schema mutation = NO
canonical ready_feed path change = NO
strategy gate change             = NO
READY policy change              = NO
paper outcome mutation           = NO
Binance order activation         = NO
Live activation                  = NO
Futures change                   = NO
```

## Validation requirements before runtime activation

1. Unit tests for the research exporter pass.
2. Exported research rows contain no post-entry/outcome fields.
3. Research rows are simulation-only and non-executable.
4. Existing canonical READY adapter tests remain green.
5. Runtime deployment, if later approved, uses an exact Git SHA and writes a deployment receipt.
6. No automatic sandbox order activation is part of this change.
