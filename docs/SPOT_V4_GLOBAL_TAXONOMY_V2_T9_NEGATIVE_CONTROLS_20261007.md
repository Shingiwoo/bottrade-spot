# Spot V4 — Global Taxonomy V2 — T9 Negative Controls — 2026-10-07

Status: **SOURCE T9 PASS / REAL NEGATIVE CONTROLS 5/5 PASS / EXHAUSTIVE FALSE**

## Purpose

T9 verifies that Global Taxonomy V2 sector breadth and leader-density logic fails safely under adverse taxonomy mutations and does not produce false historical sector strength from secondary memberships or pre-listing symbols.

T9 consumes a passing T8 artifact. It refuses to run if T8 is non-causal, not fully classified historically, uses multiple taxonomy versions, contains future outcome reads, or prematurely marks taxonomy exhaustive.

## T8 prerequisite gate

Required:

```text
T8_STATUS                         = PASS
HISTORY_MANIFEST_AUDIT           = PASS
TAXONOMY_FROZEN_SINGLE_VERSION   = TRUE
HISTORICAL_MARKET_NO_LOOKAHEAD   = TRUE
FUTURE_OUTCOME_READ_ANY          = FALSE
HISTORICAL_UNCLASSIFIED_MAX      = 0
TAXONOMY_EXHAUSTIVE              = FALSE
DECISION_AUTHORITY               = NONE
EXECUTION_EFFECT                 = NONE
T8_T9_TAXONOMY_SHA               = EXACT MATCH
```

## Negative controls

### 1. Secondary-context poisoning

All 390 canonical primary members are injected into a synthetic secondary context.

Expected result:

```text
sector breadth fingerprint unchanged
secondary membership has zero denominator effect
```

Real result:

```text
baseline = 3ea6cbe0ce57e8436f40d09da0516ae1b662f9185f2970234b7d275c2fa6a7ba
poison   = 3ea6cbe0ce57e8436f40d09da0516ae1b662f9185f2970234b7d275c2fa6a7ba
PASS
```

### 2. Duplicate-primary breadth inflation attempt

Real poison:

```text
symbol        = 0GUSDT
source sector = AI_DATA_COMPUTE
target sector = BTC_ECOSYSTEM
```

Expected: fail closed before false double-counted breadth.

Real rejection:

```text
T8_PRIMARY_DOUBLE_COUNT:0GUSDT:AI_DATA_COMPUTE:BTC_ECOSYSTEM
PASS
```

### 3. Explicitly excluded symbol inserted into primary breadth

Real poison:

```text
symbol        = ADBEBUSDT
target sector = AI_DATA_COMPUTE
```

Real rejection:

```text
T8_EXCLUDED_IN_PRIMARY
PASS
```

### 4. Cross-sector primary misclassification

Real poison:

```text
symbol        = ZRXUSDT
source sector = DEX_TRADING_PERPS
target sector = AI_DATA_COMPUTE
```

Expected: sector metrics fingerprint must change so the distortion is observable rather than silently accepted as equivalent.

Real result:

```text
baseline = 3ea6cbe0ce57e8436f40d09da0516ae1b662f9185f2970234b7d275c2fa6a7ba
poison   = ffd8806b66513b73e66decef09e757f5f0ecd8bc175e4c83d69a18bcaac5887e
DISTORTION_DETECTED = TRUE
PASS
```

### 5. Pre-listing primary relabel

Real poison at historical snapshot 2026-01-01:

```text
symbol        = AEROUSDT
source sector = DEX_TRADING_PERPS
target sector = AI_DATA_COMPUTE
```

AERO was not active at that historical snapshot. Changing its frozen primary classification must not change historical sector metrics.

Real result:

```text
baseline = c6fdc51f05f8a055cfd1fe22ed89456a9248e8c9ad9a1b5fa938912ad2bc0a36
poison   = c6fdc51f05f8a055cfd1fe22ed89456a9248e8c9ad9a1b5fa938912ad2bc0a36
PASS
```

## Real result

```text
EVALUATION_DAY              = 2026-10-05
PRELISTING_DAY              = 2026-01-01
HISTORY_SERIES              = 406
TAXONOMY_VERSION            = GLOBAL_TAXONOMY_V2_CANONICAL_20261007
TAXONOMY_SHA256             = e346deef5411a1cd9c86930537433b50a587047ca23d7ea952901e4155e52262
SOURCE_T8_REPLAY_SHA256      = 46f56ee986541c525edcf70dec4c6b8a12fb33a04ce294c59fad15f1521922e3

NEGATIVE_CONTROL_COUNT      = 5
NEGATIVE_CONTROL_PASS_COUNT = 5
NEGATIVE_CONTROLS_ALL_PASS  = TRUE
T9_STATUS                   = PASS
```

## Authority boundary

```text
taxonomy_exhaustive = FALSE
decision_authority  = NONE
execution_effect    = NONE

READY_MUTATION      = NO
PAPER_MUTATION      = NO
TELEGRAM_MUTATION   = NO
BE_MUTATION         = NO
LIVE_ORDER_CHANGE   = NO
NEW_SCHEDULER       = NO
```

## Validation closure

```text
T9_SYNTHETIC_REGRESSION             = 3 PASS
TARGETED_T6_T7_T8_T9_CR_REGRESSION = 42 PASS
FULL_CR_PLUS_TAXONOMY_REGRESSION   = 399 PASS / 1 SKIP
REAL_NEGATIVE_CONTROLS              = 5 / 5 PASS
```

## Next

T9 completes the negative-control gate. T10 may now evaluate the final exhaustive gate, but must still re-check all T1–T9 invariants before setting `taxonomy_exhaustive=true`.
