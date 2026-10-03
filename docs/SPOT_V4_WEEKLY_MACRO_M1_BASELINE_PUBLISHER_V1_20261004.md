# Spot V4 Weekly Macro — MACRO-M1 Baseline Publisher V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Plan authority: docs/plans/SPOT_V4_WEEKLY_MACRO_CONTEXT_V1_20261003.md

## Scope

Implemented only MACRO-M1: SPOT_V4_MACRO_BASELINE_V1, validator, immutable
weekly freeze, SHA-256 content identity, active pointer, source manifest and
calendar provenance checks, plus restricted file publisher interface.

Not implemented in this session: M2 official actual/event updater, M3
transmission/reaction, M4 Unified Market Context integration, M5 Live UI, M6
Alert context, M7 revisions, or M8 post-week audit.

No Binance polling, BLS/BEA updater, new systemd timer/service, READY mutation,
Paper mutation, Telegram mutation, BE mutation or LIVE-order mutation is added.

## Safety properties

- isolated namespace research/spot_v4_weekly_macro_context_v1/ only;
- legacy research/spot_v4_macro_context_v1/ is rejected by code;
- frozen baseline cannot contain released official actual fields;
- same-week second baseline fails closed; correction belongs to future revision chain;
- exact republish is idempotent;
- older week cannot replace a newer active pointer;
- content hash is canonical JSON SHA-256 excluding only its own hash field;
- publication authority remains data-only.

## Source files

screener_v33/spot_v4/macro_baseline_v1.py
scripts/spot_v4_macro_baseline_validate_v1.py
scripts/spot_v4_macro_baseline_publish_v1.py
tests/test_spot_v4_macro_baseline_m1.py

## Predeploy evidence

PY_COMPILE=PASS
M1_TARGETED_TESTS=17/17 PASS

Deployment SHA, runtime parity and production receipt are appended only after
an exact-SHA controlled deployment.
