# Capital Rotation V2 — Session 18 / E5A Small-N Baseline Audit

Date: 2026-10-08 (WIB). Scope: **one audit/fixture PR only**.
Roadmap authority: PR #965, E5. Base Git main:
`faf5ab4862f1d071eda1a63d587c81d830f2afe6`.
This is **research characterization**, not score calibration, cutover,
threshold tuning, or a claim that the Capital Rotation model is profitable.

## Existing source behavior (Sector Map 1.4.0)

From `screener_v33/spot_v4/capital_rotation_sector_map_v1.py`:

```python
c = min(observed_member_count / 8, 1.0)
breadth_score = breadth_raw * c
raw_strength = (
    0.40 * breadth_score
    + 0.25 * rs_percentile
    + 0.20 * acceleration_percentile
    + 0.15 * leader_density
)
sector_strength_score = raw_strength * c
```

**Finding:** the breadth contribution carries `c ** 2`; the other
contributions carry `c`. Adding another confidence multiplier or
shrinkage to the existing score would silently triple-penalize the
breadth component. This audit explicitly does **not** change the
existing formula, its weights, percentile definition or state rules.

## Frozen synthetic A/B — same return/RS features, different observed N

For comparability, fixture inputs set every observed coin's completed
30D return to +60%, previous return to 0%, RS30 to +5, and identical
positive trajectory. One sector gives RS/accel percentile 50.
Breadth raw = 90, leader density = 100. Formula:

```text
CURRENT E4 SCORE    = 36 * c^2 + 37.5 * c
SINGLE-PASS REFERENCE (RESEARCH ONLY) = 73.5 * c
```

| Observed N | Coverage c | Current E4 score | Single-pass comparator | Current state |
| ---: | ---: | ---: | ---: | --- |
| 1 | 0.125 | 5.25 | 9.1875 | ROTATING |
| 4 | 0.5 | 27.75 | 36.75 | ROTATING |
| 8 | 1 | 73.50 | 73.50 | ROTATING |
| 30 | 1 | 73.50 | 73.50 | ROTATING |
| 79 | 1 | 73.50 | 73.50 | ROTATING |

Negative control: 8 configured members with only 4 valid current returns
has exactly the same current score as 4 configured/observed members.
Without current returns (N=0), score=0 and
`sector_state=INSUFFICIENT_COVERAGE`. A small rotating sector can still
say `ROTATING` while score is heavily dampened; no hard state filter
should infer data confidence solely from that label.

Test file: `tests/test_spot_v4_capital_rotation_e5a_small_n_audit.py`.
These are **synthetic fixtures**, not a holdout, forward performance
metric, production measurement, or recommendation to change the score.

## Existing runtime observed via SentinelX (not a cutover)

Read-only inspection 2026-10-08 03:01–03:02 UTC:
`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1/`.

- `sector_map.json` UI wrapper still does not contain E4
  `alt_universe_benchmark` or sector
  `sector_excess_vs_alt_universe`. **E4 runtime NOT CUTOVER.**
- 20 sectors. Examples of production output configured/observed N:
  L1_SMART_CONTRACT 1/1, STORAGE 4/4, PRIVACY 8/8,
  AI_DATA_COMPUTE 30/30, L1_L2_SCALING 79/79.
- `deployment_receipt.json` reports deploy SHA
  `66dcdae53a985991277a5a367ebf66f4fad1022b`,
  dated 2026-10-06; that is an **older receipt**, not proof of E4
  deployment. Current main is newer than E4.
- 7D valid covered rows remain **unverified/frozen baseline 0/390**
  until DQ1A producer freshness audit; cannot fill missing with zero.

## Explicit exclusions and next gate

```text
CHANGE_ID=CAPITAL_ROTATION_V2_E5A_SMALL_N_AUDIT_20261008
CHANGE_TYPE=RESEARCH_TEST_DOC_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
SECTOR_SCORE_MUTATION=NO
STATE_MUTATION=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
HISTORICAL_BACKFILL=NO
```

Next: **E5B** separate one-PR session; expose
`small_n_confidence`, `effective_observed_n`,
`sample_coverage`, `shrinkage_reference`, and
`normalization_mode` as **observability fields only**; preserve
`SECTOR_STRENGTH_EQUAL`, `STATE_EQUAL`, `DOWNSTREAM_EQUAL`.
The multi-horizon source sample is non-random; DQ1/DQ2/DQ3 still own
freshness/representativeness. No scoring promotion is authorized.

## Test receipt (isolated, exact PR branch SHA)

```text
SOURCE_COMMIT_TESTED=18a508753ea57bc29fe77b4cb67cb24d39fabd3d
TEST_ENVIRONMENT=SentinelX connected host, ephemeral /tmp checkout
ISOLATION=source module copied byte-for-byte into temporary minimal package
TARGETED_E5A_PLUS_EXISTING_SECTOR_MAP=24 PASS / 0 FAIL
PYTEST_SYSTEM_ENV=UNAVAILABLE (no pytest/pandas in host system Python)
TEMP_PYTEST=installed only under disposable /tmp
FULL_REGRESSION=NOT_RUN (PR audit + fixture only)
PRODUCTION_RUNTIME_MUTATION=NO
RUNTIME_E4_CUTOVER=NO
```

This is **targeted test evidence**, not a claim that the 196-test
suite or autonomous scheduler was rerun. No production package,
Python environment, service or data was modified.
