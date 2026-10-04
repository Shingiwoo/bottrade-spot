# Spot V4 — Parent Repair Exposure Audit V1 — preregistration

Status: **RESEARCH-ONLY / OUTCOME-BLIND / PRE-AUDIT**

## Why this audit exists

Timing Advisor V4 produced zero `EARLY_PARENT_REPAIR` exposures on its fresh holdout.

Before spending another predictive holdout, this audit asks a narrower operational question:

> Is the parent-repair state actually frequent enough, and does it usually arrive before or only after the canonical decision?

No trade outcome is read.

## Population and sampling

Frozen point-in-time dataset:

- 209 plan-bearing symbols;
- 107 have <10 minutes between decision anchor and canonical decision, so by construction they cannot satisfy the two-consecutive-5M stable-plan requirement;
- 102 symbols have >=10 minutes.

Audit cohort: deterministic stratified 48-symbol sample from those 102:

- 10–60m: all 22;
- 60m–6h: 12/36;
- 6h–12h: 7/15;
- >12h: 7/29.

Selection is SHA256 deterministic and does not inspect market outcome.

## Pre-decision exposure definitions

Stable plan:

```text
same canonical-valid plan fingerprint
on two consecutive closed-5M cutoffs
```

State exposure:

```text
12H adverse
+ 4H formally repaired
+ 1H supportive / non-adverse
+ 15M supportive / non-adverse
+ 5M supportive / non-adverse
```

Actionable exposure is stricter:

```text
state exposure
+ stable fingerprint still continuous
+ current price inside frozen entry zone
+ current canonical snapshot valid
```

This is still research telemetry. It does not produce READY or orders.

## Post-decision state-only audit

For sampled symbols that **formed a pre-decision stable plan but did not reach the full parent-repair state pre-decision**, scan up to +24h after the canonical decision at 15-minute cadence.

This phase only asks whether the trendline state eventually appears.

It explicitly does **not** assert:

- plan identity continuity;
- entry-zone validity;
- trade eligibility;
- or any outcome.

It is only a latency/rareness diagnostic.

## Forbidden data

The audit code and output must not compute or report:

- TP1 / SL first touch;
- MFE / MAE;
- PnL;
- hit +4/+10;
- win rate;
- expectancy.

## Decision use

The result may only answer:

1. Is stable-plan formation itself rare?
2. Is formal 4H repair under 12H adversity rare?
3. Does downstream alignment usually complete before or after canonical decision?
4. Is `EARLY_PARENT_REPAIR` frequent enough to justify another fresh predictive holdout?

It cannot justify canonical promotion.
