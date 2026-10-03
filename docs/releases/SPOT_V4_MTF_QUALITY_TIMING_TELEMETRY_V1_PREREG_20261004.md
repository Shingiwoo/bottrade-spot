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


## Session 1 execution status

SESSION_STATUS = STOPPED_TIMEBOX_NO_OUTCOME

The first replay attempt used the frozen preregistration above and started the full 6-symbol regression + 12-symbol outcome-blind holdout scan.

Operational facts:

- preregistration was committed and pushed before replay at Git SHA `a4b080093fb564d749e58c2d9ae4a90f6f8ae467`;
- unit tests passed 3/3 before outcome;
- the serial replay remained healthy but CPU-bound while scanning 954 causal closed-5M cutoffs;
- project timebox was reached before completion;
- the replay process was explicitly terminated;
- no final result file was produced;
- no partial result is accepted as evidence;
- no score, cohort, threshold, or timing policy was changed after replay start.

Next session must resume from this exact preregistration. Any performance optimization must be semantics-preserving and committed before outcome.


## Session 2 pre-outcome execution optimization

The frozen research hypothesis, score, cohort selection, thresholds, timing policy, and authority remain unchanged.

Only replay execution is optimized:

- Binance frame fetch remains sequential;
- independent per-symbol CPU computation may use a process pool;
- worker count is capped at 3 on the 6-CPU VPS;
- `executor.map()` preserves frozen cohort/job order;
- semantic `result_sha256` excludes execution-worker metadata;
- no partial outcome from Session 1 exists or is reused.

This optimization is execution-only and must be committed/pushed before the next outcome replay starts.
