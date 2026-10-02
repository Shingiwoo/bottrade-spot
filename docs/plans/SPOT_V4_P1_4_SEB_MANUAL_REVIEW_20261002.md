# Spot V4 — P1.4 Sonar Early Evidence Bridge Manual Review

Status: **MANUAL REVIEW COMPLETE / KEEP SHADOW AS ATTENTION ONLY**
Date: **2026-10-02**
Program: `SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002`

## 1. Decision question

The declared P1.4 gate was:

```text
resolved_6h >= 30
```

The review question is whether Sonar Early Evidence Bridge (SEB) has enough
forward evidence to justify any change in BS admission, READY, entry authority,
or execution.

This review is intentionally separate from presentation work such as Candidate
Workspace CW-1..CW-6.

## 2. Frozen review evidence

The runtime cohort was frozen for this manual review at:

```text
reviewed_at = 2026-10-02T08:04:00.048584Z
SEB activation watermark = 2026-10-01T23:09:25.097436Z
source evaluated_at = 2026-10-02T08:01:27.047885Z
source SHA256 = 4885673f23cdccf662c4abc48566d4676d91f315edcbf531659a222dc15b854b
```

Runtime review receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_p1_4_seb_manual_review_v1/
20261002T080400Z/review.json
```

Population:

```text
external detections = 181
internal matched    = 178
internal match rate = 98.34%

resolved 2h = 141
resolved 6h = 39
declared gate = 30
gate state = PASSED
```

## 3. Incremental timing value

Among matched detections:

```text
external -> internal lead
median = 3.8516 minutes
mean   = 4.6740 minutes

median board/surface latency
= 17.48 seconds
```

Interpretation:

- SEB does provide earlier attention than the internal detector.
- The incremental lead is measured in minutes, not tens of minutes or hours.
- The internal detector already matches more than 98% of external episodes.

Therefore the external layer has plausible operator-attention value, but the
incremental timing edge is not by itself evidence for entry authority.

## 4. Forward 6h outcome quality

Using one common mature 6h denominator:

```text
resolved 6h = 39

+4% within 2h = 7 / 39  = 17.95%
+4% within 6h = 15 / 39 = 38.46%
+8% within 6h = 3 / 39  = 7.69%

false attention at 6h
= 24 / 39
= 61.54%

median MFE = +2.5244%
median MAE = -2.2740%
```

This is not strong enough for promotion to BS admission, READY, or entry
authority.

## 5. Causal registration-time decomposition

Only fields already known at registration are valid candidates for future
selection research.

### External persistence at registration

```text
persistent at registration:
n = 8
+4% 2h = 4 / 8 = 50.00%
+4% 6h = 6 / 8 = 75.00%
+8% 6h = 1 / 8 = 12.50%
false attention = 2 / 8 = 25.00%
median MFE = +5.2362%

not persistent at registration:
n = 31
+4% 2h = 3 / 31 = 9.68%
+4% 6h = 9 / 31 = 29.03%
+8% 6h = 2 / 31 = 6.45%
false attention = 22 / 31 = 70.97%
median MFE = +1.9753%
```

Persistence is a promising causal feature, but **n=8 is too small** and this is
the same review cohort. It must not be promoted or threshold-tuned from these
rows.

### BS already present at registration

```text
BS present:
n = 17
+4% 6h = 8 / 17 = 47.06%

BS absent:
n = 22
+4% 6h = 7 / 22 = 31.82%
```

This is weaker separation than persistence and does not justify an authority
change.

## 6. Post-registration fields are not selection evidence

The following can describe downstream progression but cannot be used to select
the original early detection retrospectively:

```text
ready_first_seen_forward_at
extended_first_seen_forward_at
bs_first_seen_forward_at after registration
```

For example, READY-seen rows show better outcomes, but READY occurs after early
detection and therefore cannot be used as a causal SEB promotion feature.

## 7. Manual-review verdict

```text
VERDICT = KEEP_SHADOW_AS_ATTENTION_ONLY

PROMOTE_TO_BS_DECISION_AUTHORITY = NO
PROMOTE_TO_READY_AUTHORITY       = NO
PROMOTE_TO_ENTRY_AUTHORITY       = NO
AUTOMATIC_PROMOTION              = NO
```

Reason codes:

```text
EARLY_LEAD_EXISTS_BUT_INCREMENTAL
OVERALL_6H_PLUS4_PRECISION_BELOW_PROMOTION_QUALITY
FALSE_ATTENTION_MAJORITY
PERSISTENCE_SUBGROUP_PROMISING_BUT_LOW_N_AND_SAME_COHORT
NO_CAUSAL_DEFECT_REQUIRING_NEW_EARLY_DETECTION_SHADOW
```

The correct operational role remains:

```text
EARLY ATTENTION / PRESENTATION
!=
AUTOMATIC BUY
!=
BS ADMISSION AUTHORITY
!=
READY AUTHORITY
```

## 8. What is not changed

```text
Sonar threshold change = NO
BS admission change    = NO
Strategy/Profile change = NO
Entry policy change    = NO
READY mutation         = NO
PAPER mutation         = NO
Telegram mutation      = NO
BE mutation            = NO
LIVE order change      = NO
new scheduler          = NO
new early-detection shadow = NO
```

The active SEB cohort may continue collecting for observability, but P1.4 no
longer blocks the primary research roadmap. Any future attempt to promote a
persistent-only subset must be preregistered prospectively; the current 8-row
subset cannot validate itself.

## 9. Next core-BS task

P1.4 manual review is closed.

Next core-BS evidence task:

```text
P1.3 consumed-plan 1m forensic refresh
```

The P1.3 comparison source has advanced beyond the forensic snapshot used at
the prior closeout, so the exact Binance 1m adjudication must be refreshed
before interpreting current PRIMARY/REPEAT holdout progress.
