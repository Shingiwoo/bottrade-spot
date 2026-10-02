# Spot V4 — P1.3 PRIMARY Consumed-Plan STOP Forensic V1

Status: **FORENSIC COMPLETE / EVIDENCE REPAIR SOURCE READY / NO CANONICAL RETRY RULE**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`
SOP basis: `SOP-ANALISIS-CRYPTO-v2.1.md`

## 1. Scope

P1.3 was opened to compare PRIMARY consumed-plan requalification failures against
TP1 controls without changing the trading policy.

The source comparison had naturally advanced from the roadmap checkpoint:

```text
roadmap snapshot:
PRIMARY decisive = 17
TP1 / STOP       = 8 / 9

latest snapshot before forensic:
PRIMARY frozen   = 27
PRIMARY decisive = 18
TP1 / STOP       = 8 / 10

REPEAT frozen    = 18
REPEAT decisive  = 13
TP1 / STOP       = 2 / 11
```

The comparison source observes outcome from sampled current prices. Before
testing a retry rule, P1.3 independently checked TP/STOP ordering against
Binance Spot closed 1-minute candle high/low for the frozen plan geometry.

## 2. Evidence-semantic defect found

The 45 frozen rows were re-audited over the bounded 12-hour outcome window.

Verified Binance 1m result:

```text
PRIMARY
rows              = 27
TP1_FIRST         = 11
STOP_FIRST        = 11
OPEN              = 5
verified decisive = 22
observer mismatch = 5

REPEAT
rows              = 18
TP1_FIRST         = 4
STOP_FIRST        = 13
OPEN              = 1
verified decisive = 17
observer mismatch = 4

TOTAL OBSERVER MISMATCH = 9 / 45
```

The most material sequence correction is PHAUSDT:

```text
entry = 0.0776
stop  = 0.0749616
TP1   = 0.0828768

snapshot observer = STOP_FIRST

Binance 1m:
first TP1 candle = 2026-09-30 09:07 UTC
first STOP candle = 2026-09-30 10:10 UTC

verified = TP1_FIRST
```

This proves the sampled-price shadow is useful for continuous observation but is
not sufficient as exact TP/STOP ordering ground truth.

The source shadow remains immutable for audit history. P1.3 adds a separate
candle-complete forensic overlay; it does not rewrite historical source rows.

## 3. Verified PRIMARY decomposition

Using the corrected 22 decisive PRIMARY rows:

```text
TP1_FIRST = 11
STOP_FIRST = 11
verified TP1 rate = 50.00%
```

Median causal feature comparison at frozen requalification:

| Feature | TP1_FIRST | STOP_FIRST |
|---|---:|---:|
| entry markup from baseline | 9.5367% | 6.1048% |
| hours since baseline decision | 16.2998h | 19.5547h |
| structural risk | 3.5894% | 2.3046% |
| target edge | 7.1788% | 4.6093% |
| nearest resistance room | 3.9356% | 2.5778% |
| RS slope 15m | +0.7949 pp | +1.0050 pp |
| RS slope 1h | +1.2290 pp | +1.7057 pp |
| taker buy ratio 15m | 0.5935 | 0.5808 |
| volume ratio 5m | 2.0636x | 2.0136x |
| volume ratio 15m | 2.7118x | 3.4263x |
| EMA13 15m extension | 3.3427% | 3.7878% |

No RS, flow, BTC-context, decision-action, or recovery-lane variable cleanly
separates the small development cohort.

The strongest same-cohort association is structural-risk / target-edge geometry:

```text
structural risk <= 3%
N = 10
TP1 / STOP = 2 / 8
TP1 rate = 20%

structural risk > 3%
N = 12
TP1 / STOP = 9 / 3
TP1 rate = 75%
```

This is **not** promoted as a rule. Risk and target edge are mechanically linked
(`target_edge=max(4%, 2*risk)`), and narrower risk may represent a tighter
structural stop rather than lower setup quality. Same-cohort threshold tuning is
forbidden.

## 4. P1.3 verdict

```text
P1.3_FORENSIC = COMPLETE
PRIMARY_RETRY_RULE = NOT_AUTHORIZED
GLOBAL_STOP_WIDENING = NOT_AUTHORIZED
RISK_THRESHOLD_CHANGE = NOT_AUTHORIZED

REPAIR_TARGET = OUTCOME_MEASUREMENT_SEMANTICS
METHOD = BINANCE_SPOT_1M_CANDLE_FORENSIC
SOURCE_SHADOW_REWRITE = NO
NEW_SCHEDULER = NO
```

The new manual forensic uses:

```text
TP touch   = 1m candle high >= frozen TP1
STOP touch = 1m candle low <= frozen structural invalidation

same 1m candle touches both
→ STOP_FIRST conservative
```

Historical 1m reconstruction is explicitly labelled **FORENSIC**, not forward
evidence.

## 5. Independent closure gate preregistration

The 22 PRIMARY and 17 REPEAT verified decisive rows are the development/forensic
cohort and cannot close a policy gate.

After exact-SHA activation an immutable holdout watermark will be frozen.

Only plans whose `fresh_frozen_at` is strictly after that watermark count.

```text
PRIMARY independent holdout:
required NEW verified decisive >= 30

REPEAT independent holdout:
required NEW verified decisive >= 30

same development cohort may not close policy gate
no threshold may be tuned after holdout begins
```

When both gates are reached, review can decide among:

```text
KEEP_CURRENT_REQUALIFICATION
REPAIR_ENTRY_GEOMETRY
REPAIR_INVALIDATION_GEOMETRY
PREREGISTER_NEW_TEST
RETIRE_REPEAT_REQUALIFICATION
```

Any candidate rule discovered in the current forensic must be evaluated
unchanged on the independent holdout.

## 6. Implementation

Additive research-only components:

```text
screener_v33/spot_v4/fast_consumed_plan_1m_forensic_v1.py
scripts/spot_v4_fast_consumed_plan_1m_forensic_v1.py
tests/test_spot_v4_fast_consumed_plan_1m_forensic_v1.py
```

The runner is manual/bounded. It adds no scheduler and no new persistent market
collector.

Validation:

```text
focused tests = 7 / 7 PASS
py_compile    = PASS
git diff --check = PASS
```

## 7. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
admission_change = false
quality_threshold_change = false
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false
new scheduler = false
```

## 8. Next

After exact-SHA deploy and one canonical manual audit receipt:

```text
P1.3 = COMPLETE / HOLDOUT COLLECTING
P1.4 = continues independently until >=30 resolved 6h
P2 = next engineering phase; no P1.3 retry rule before holdout closure
```


## 9. Exact-SHA runtime closeout

```text
FINAL_STATUS = PASS_P1_3_1M_FORENSIC_EXACT_SHA_CUTOVER
DEPLOY_SHA   = d3442e1ce104d3c7c0f7d8c01abb58cb89ad247f
DEPLOYED_AT  = 2026-10-02T05:19:29.953264Z

source parity   = 2 / 2 PASS
focused tests   = 7 / 7 PASS
runtime compile = PASS
service restart = NO
scheduler change = NO
```

Canonical manual forensic artifact:

```text
evaluated_at = 2026-10-02T05:19:56.525312Z

PRIMARY development forensic
rows      = 27
decisive  = 22
TP1/STOP  = 11 / 11
OPEN      = 5
observer mismatch = 5

REPEAT development forensic
rows      = 18
decisive  = 17
TP1/STOP  = 4 / 13
OPEN      = 1
observer mismatch = 4

total audited = 45
total mismatch = 9
```

Independent policy holdout watermark is frozen at:

```text
2026-10-02T05:19:29.953264Z
```

Only plans with `fresh_frozen_at` strictly after that timestamp can count.

Current holdout:

```text
PRIMARY new verified decisive = 0 / 30
REPEAT  new verified decisive = 0 / 30

policy_gate_state =
KEEP_COLLECTING_INDEPENDENT_FORWARD_HOLDOUT
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P1_3_1M_FORENSIC_V1-d3442e1c-20261002T051929Z/deploy.receipt.json
```

### Operational note

The manual runner emits a pandas `DeprecationWarning` around the Timedelta
constructor on the current runtime. The forensic run exits 0 and the resulting
artifact is valid. This is a non-blocking maintenance cleanup; it does not alter
P1.3 semantics and is intentionally not expanded into another repair during
this bounded session.

## 10. Final P1.3 state

```text
P1.3 forensic                = COMPLETE
1m evidence overlay          = ACTIVE MANUAL / BOUNDED
development cohort           = FROZEN FOR HYPOTHESIS DISCOVERY
independent holdout          = COLLECTING 0/30 + 0/30
canonical retry rule         = NONE
stop widening                = NONE
risk threshold mutation      = NONE
next policy review           = only after independent holdout gates
```
