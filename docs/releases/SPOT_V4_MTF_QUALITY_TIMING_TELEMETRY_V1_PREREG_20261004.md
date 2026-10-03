# Spot V4 — MTF Quality/Timing Telemetry V1 — preregistration

Status: **RESEARCH-ONLY / PRE-OUTCOME**
Date: **2026-10-04**

This is a new hypothesis after PR #560 was rejected as an entry-gate design.

The retained research components (parent-child structure, Trendline20 Close Body, Swing HiLo20) are **not entry gates** here. Existing BS canonical authority remains unchanged:

- 1H setup authority
- 15M primary entry structure
- 5M precision execution
- existing anti-chase / invalidation / target-risk rules
- `INSIDE_ACTIVE_RESISTANCE` remains the structural S/R hard block

Telemetry may only rank quality and identify a potentially better timing window. It cannot discard a canonical candidate. If no supportive earlier window exists, replay falls back to the frozen baseline owner plan.

The telemetry score is frozen before outcome:

- parent EARLY_VALIDATED: +1
- positive Trendline20 evidence: +1
- unresolved lower Trendline20 break: -1
- TV Swing HiLo20 R1 room >= existing 4% target contract: +1

Timing policy:

- scan causal closed 5M cutoffs between decision anchor and baseline decision;
- only windows already passing existing canonical BS rules are timing-eligible;
- choose highest telemetry score, earliest on tie;
- require score >=1 only to recommend an **earlier timing window**;
- otherwise use baseline plan;
- candidate recall must remain 100% by design.

Evidence cohorts:

1. Legacy OPN/INIT/DIA/NOM/SCR/ENSO = regression only, because outcomes are already known.
2. New 12-symbol holdout = deterministic SHA256 sort of outcome-blind plan-bearing symbols excluding the legacy six.

No READY/PAPER/Telegram/BE/live-order/runtime/service/timer mutation is allowed.
