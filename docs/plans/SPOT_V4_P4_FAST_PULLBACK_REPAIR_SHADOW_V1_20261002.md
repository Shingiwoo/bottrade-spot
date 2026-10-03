# Spot V4 — P4 FAST_PULLBACK Repair Shadow V1

Status: **SOURCE READY / DEVELOPMENT FORENSIC COMPLETE / FORWARD HOLDOUT REQUIRED**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`
P3 dependency: `docs/plans/SPOT_V4_P3_EXPECTED_MOVE_CAPTURE_ALIGNMENT_V1_20261002.md`

## 1. Scope

P4.2 decomposes the immediate FAST_PULLBACK failure cluster without modifying
canonical admission, entry, target, exit, READY, PAPER, Telegram, BE, or LIVE
behavior.

Current R5 state at analysis time:

```text
FAST_PULLBACK registered = 18
decisive                 = 16
TP1_FIRST                = 2
STOP_FIRST               = 14
TP1 rate                 = 12.50%
R5 gate                  = WAIT_SAMPLE
minimum decisive         = 30
```

## 2. Target geometry is not the primary failure

For every decisive STOP_FIRST row the exact R4.1 MFE before structural stop was
checked against the FAST +4% floor.

```text
STOP_FIRST rows                = 14
STOP rows with MFE >= +4%      = 0
STOP rows with MFE >= +3%      = 0
fixed +4% TP1 counterfactual rescue = 0
```

Therefore changing current TP1 from `max(+4%, 2R)` to a fixed +4% would not
have rescued any of these failures.

P3 already showed the same directional conclusion: target ladders are long
enough; available move from the chosen entry is the weak point.

```text
TARGET_GEOMETRY_PRIMARY_FAILURE = NOT SUPPORTED
ENTRY_OR_SETUP_SELECTION_REPAIR = CANDIDATE
```

## 3. Development-only decomposition

The current cohort may be used to define hypotheses but not validate them.

### H0 — current FAST_PULLBACK

```text
decisive = 16
TP1 / STOP = 2 / 14
rate = 12.50%
```

### H1 — structural risk <= 2%

```text
decisive = 8
TP1 / STOP = 2 / 6
rate = 25.00%

risk > 2%:
TP1 / STOP = 0 / 8
```

All eight development rows with structural risk above 2% failed. This is a
hypothesis signal only. A 2% risk cap is **not** promoted from this cohort.

### H2 — risk <= 2% + 15M pullback with 1H leadership

Fixed causal definition:

```text
structural_risk_pct <= 2.0
coin_ret_15m_pct <= 0
coin_vs_btc_15m_pp <= 0
coin_vs_btc_1h_pp > 0
```

Development result:

```text
decisive = 4
TP1 / STOP = 2 / 2
rate = 50.00%
```

This captures the intended semantic idea of a short-term pullback while the 1H
relative-leadership thesis remains intact. The sample is far too small for a
rule change.

## 4. Room proxy finding

All 16 decisive development rows had the legacy 4H-high room proxy below +4%.

```text
room proxy < +4% = 16 / 16
room proxy used for canonical decision = 0 / 16
```

Both winners are inside that same bucket, so this proxy does not support a new
hard gate. P3's calibrated Expected Move / active-target-path distinction must
replace the assumption that the old 4H-high proxy is sufficient room evidence.

## 5. Independent forward contract

At exact-SHA deployment a new immutable P4 watermark is frozen.

Only FAST_PULLBACK rows whose canonical `decision_at` is strictly after that
watermark can count as independent holdout evidence.

The three hypotheses are frozen before the holdout begins:

```text
H0_CURRENT_ALL
H1_RISK_LE_2PCT
H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP
```

Each hypothesis requires:

```text
>= 30 independent decisive rows
and
TP1_FIRST rate >= 65%
```

Passing this research gate means **ready for review**, not automatic promotion.

Same development rows may not close the holdout gate and thresholds may not be
changed after the watermark merely to improve the result.

## 6. Repair interpretation

Current evidence supports this ordering:

```text
1. DO NOT repair target ladder first
2. DO NOT hard-gate on legacy room proxy
3. TEST entry/setup selection quality
4. TEST structural-risk <=2% as a forward shadow condition
5. TEST actual 15M pullback + preserved 1H relative leadership
6. retain current canonical FAST_PULLBACK until independent evidence closes
```

## 7. Implementation

```text
screener_v33/spot_v4/p4_fast_pullback_repair_shadow_v1.py
scripts/spot_v4_p4_fast_pullback_repair_shadow_v1.py
tests/test_spot_v4_p4_fast_pullback_repair_shadow_v1.py
```

Manual/bounded only. No scheduler is added.

Validation:

```text
focused tests = 6 / 6 PASS
py_compile = PASS
live VPS dry run = PASS_P4_FAST_PULLBACK_DECOMPOSITION
integrity failures = 0
```

## 8. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

Lane mutation = false
Strategy mutation = false
Profile mutation = false
Entry mutation = false
Qualification mutation = false
Target mutation = false
Exit mutation = false
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false

new scheduler = false
new market request = false
same-cohort tuning = false
```


## 9. Exact-SHA runtime closeout

```text
FINAL_STATUS = PASS_P4_FAST_PULLBACK_REPAIR_SHADOW_EXACT_SHA_CUTOVER
DEPLOY_SHA   = f38b7abe9fa7435e2fdec2aacf70311fa7f80f75
DEPLOYED_AT  = 2026-10-02T06:57:51.549203Z

source parity   = 2 / 2 PASS
focused tests   = 6 / 6 PASS
runtime compile = PASS
service restart = NO
scheduler change = NO
new market request = NO
```

Independent holdout watermark:

```text
2026-10-02T06:57:51.549203Z
```

Only FAST_PULLBACK rows with canonical `decision_at` strictly after this
timestamp may count.

Current holdout:

```text
H0_CURRENT_ALL
= 0 / 30 decisive

H1_RISK_LE_2PCT
= 0 / 30 decisive

H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP
= 0 / 30 decisive
```

Development cohort remains:

```text
H0 = 2 / 16 = 12.50%
H1 = 2 / 8  = 25.00%
H2 = 2 / 4  = 50.00%
```

These development rates are hypothesis-discovery evidence only.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P4_FAST_PULLBACK_REPAIR_SHADOW_V1-f38b7abe-20261002T065751Z/
deploy.receipt.json
```

## 10. Final P4 tranche state

```text
P4.1 continue R5 exact forward cohort        = ACTIVE
P4.2 FAST_PULLBACK failure decomposition     = COMPLETE
P4.3 canonical promotion before gate         = BLOCKED
P4.4 cell review                             = HOLDOUT COLLECTING

FAST_PULLBACK canonical change = NONE
target repair                 = NOT SUPPORTED
entry/setup repair hypothesis = ACTIVE RESEARCH ONLY
```


## 11. PR-F holdout collection repair — 2026-10-03

The frozen development hypotheses and watermark remain unchanged, but the
independent holdout source is moved off legacy R5.

```text
old:
R5 cohort_dataset.jsonl
    +
Canonical READY
    ↓
manual P4 snapshot

new:
existing Strategy Matrix cadence
    ↓
Strategy Forward Validation V1
    ↓
Canonical READY exact feature join
    ↓
P4 independent holdout
```

P4 schema:

```text
1.0.0 -> 1.1.0
```

No new scheduler, timer, market request, or decision authority is introduced.

Predeploy current-data dry-run:

```text
FAST_PULLBACK source registrations = 1,078
pre-watermark excluded             = 920
post-watermark holdout             = 158
H1 registered                      = 111
H2 registered                      = 24
source contract failures           = 0
integrity failures                 = 0
```

Current decisive holdout remains immature:

```text
H0 decisive = 1
H1 decisive = 0
H2 decisive = 0
```

Therefore:

```text
P4 research = KEEP
P4 holdout collection = REPAIRED
automatic promotion = NO
```

Full PR-F record:
`docs/releases/SPOT_V4_PR_F_FAST_PULLBACK_HOLDOUT_RESOLUTION_20261003.md`.
