# Spot V4 H4 Full Phase-A Historical Causal Replay Closeout

Date: 2026-09-26

Status: **PASS / H4 COMPLETE / H5 READY TO START**

## Scope

H4 Historical Causal Replay is complete for the frozen Phase-A TOP10 cohort
from 2024-01-01 through 2026-09-24.

The replay preserves the current research pipeline:

```text
H3 historical discovery
→ Unified Opportunity V1
→ Unified Market Context V1
→ Unified Invalidation Research V1
→ Unified Generation/Requalification V1
→ Final Entry Policy Research V1
→ Final Qualification Evidence V1
→ HISTORICAL_CAUSAL_ANCHOR freeze
```

The full run is built from 11 sequential checkpoint-continuous shards:

```text
2024Q1 → 2024Q2 → 2024Q3 → 2024Q4
→ 2025Q1 → 2025Q2 → 2025Q3 → 2025Q4
→ 2026Q1 → 2026Q2 → 2026Q3 partial through 2026-09-24
```

## 2026 closeout

```text
2026Q1 source snapshots = 2,160
2026Q1 processed        = 2,017
2026Q1 decisions        = 7,298
2026Q1 new anchors      = 19

2026Q2 source snapshots = 2,184
2026Q2 processed        = 2,044
2026Q2 decisions        = 7,910
2026Q2 new anchors      = 24

2026Q3 partial source snapshots = 2,064
2026Q3 partial processed        = 1,861
2026Q3 partial decisions        = 5,649
2026Q3 partial new anchors      = 23
```

Merged 2026:

```text
STATUS                          = PASS
SOURCE_SNAPSHOT_COUNT           = 6,408
PROCESSED_SNAPSHOT_COUNT        = 5,922
SKIPPED_INACTIVE                = 486
DECISION_ROWS                   = 20,857
HISTORICAL_CAUSAL_ANCHORS       = 66
UNIQUE_EXACT_GENERATION_ANCHORS = 66
EXACT_DUPLICATE_DECISION_ROWS   = 0
FUTURE_CUTOFF_VIOLATIONS        = 0
CHECKPOINT_CHAIN_VERIFIED       = true
CURRENT_PAIRLIST_USED           = false
FUTURE_SOURCE_READ              = false
OUTCOME_SOURCE_READ             = false
```

Merged 2026 artifact hashes:

```text
anchors_sha256 =
883121f7a05b8b3351b7d75a720c23d807d4cd81644e78f309f456f5798f953d

decision_ledger_sha256 =
f747b4aee38f35210d7a46c56ee2bc2ddff6b1c421b1a838747e94c67d340b08
```

## Full Phase-A result

```text
STATUS                              = PASS
TIMELINE_START                      = 2024-01-01T00:59:59.999Z
TIMELINE_END                        = 2026-09-24T23:59:59.999Z
SHARD_COUNT                         = 11

SOURCE_SNAPSHOT_COUNT               = 23,952
H3_SOURCE_SNAPSHOT_COUNT            = 23,952
SOURCE_COUNT_PARITY_WITH_H3         = PASS

PROCESSED_SNAPSHOT_COUNT            = 19,621
SKIPPED_INACTIVE_SNAPSHOT_COUNT     = 4,331
DECISION_ROWS                       = 63,430

HISTORICAL_CAUSAL_ANCHOR_COUNT      = 323
UNIQUE_EXACT_GENERATION_ANCHORS     = 323
ANCHOR_HASH_AUDIT_FAIL              = 0
FORBIDDEN_OUTCOME_KEY_HITS          = 0

EXACT_DUPLICATE_DECISION_ROWS       = 0
FUTURE_CUTOFF_VIOLATIONS            = 0
CHECKPOINT_CHAIN_VERIFIED           = true

CURRENT_PAIRLIST_USED               = false
FUTURE_SOURCE_READ                  = false
OUTCOME_SOURCE_READ                 = false
FULL_MARKET_PARITY                  = false
USDTD_POLICY                        = NOT_AVAILABLE_NON_BLOCKING
```

Full Phase-A artifact hashes:

```text
anchors_sha256 =
24f213c5d7d13bea98abe714fd25753ae7e371602734c122a58740c9659bbb44

decision_ledger_sha256 =
79ab9c6c1ccf146a5c2c4a102091c8edd8df2cabefc82a98c81e0dba9fd742bc
```

## Research-state distribution

Entry policy rows:

```text
ENTRYABLE_RESEARCH_CANDIDATE = 3,709
WAIT_GEOMETRY                = 9,073
WAIT_REBASE                  = 4
WAIT_REQUALIFICATION         = 5,755
WAIT_RETEST                  = 37,508
WAIT_THESIS_RESET            = 7,381
```

Strategy/Profile evidence rows:

```text
IDENTITY_EVIDENCE_VERIFIED = 607
NOT_AVAILABLE              = 59,721
WAIT_STRATEGY_PROFILE      = 3,102
```

Frozen anchor distribution:

```text
Lane:
FAST   = 268
MEDIUM = 54
SWING  = 1

Strategy:
PULLBACK = 301
BREAKOUT = 21
MOMENTUM = 1

Profile:
PULLBACK_EXPANSION = 301
FAST_EXPLOSIVE     = 15
SWING_EXPANSION    = 7
```

These distributions are replay evidence, not calibration conclusions. H4 does
not promote strategy weights or Expected Move parameters.

## Independent closeout audit

A separate post-merge audit verified:

- full source snapshot count equals H3 Phase-A count exactly;
- all 323 exact-generation anchor keys are unique;
- all 323 frozen anchor hashes re-compute correctly;
- no forbidden outcome key exists inside an H4 anchor;
- no future cutoff violation exists;
- no current pair list, future source or outcome source was used.

## Provenance

```text
REPLAY_SOURCE_GIT_SHA =
5b341bb4d04e062336f95bfa804a4e0fe2d55806

H4 replay script SHA256 =
06d456cff0965e5d1ab6b1e90bf3da7236084d9172c1bbacaf173e2e9157d911

H4 shard merger SHA256 =
7cded460eb3f5aa7dcef22d962c3c128b45d110de7964af5c2e415aec6dfe88a

VPS closeout receipt =
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h4_historical_causal_replay_v1/full_phase_a_qtr/H4_FULL_PHASE_A_CLOSEOUT_RECEIPT.txt

receipt SHA256 =
313d002864678c1cfedb8629c9bcc1699549e3e98fe0f46529e885c294ec9e42
```

Official Binance Spot API documentation and the public-data contract were
rechecked before the 2026 replay. Public Spot archive timestamps from
2025-01-01 onward remain documented as microseconds; H4 consumes the normalized
millisecond H2.3 representation.

## Safety / authority

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SCHEDULER_INSTALLED=false
```

Final VPS state:

```text
H4_PROCESS_RUNNING=NO
REPLAY_LOCK_PRESENT=NO
```

## Next phase

H4 is closed. The next permitted phase is:

```text
H5 LOOKAHEAD AUDIT
```

H5 must compare the same decision timestamp using:

1. full history logically truncated at `t`; and
2. a dataset physically ending at `t`.

Feature snapshot, discovery identity, lane, strategy/profile evidence and entry
plan must match. Any material difference is `LOOKAHEAD_FAIL` and must be
excluded from calibration.


Post-closeout documentation provenance:

```text
DOCUMENTATION_PR=371
DOCUMENTATION_MERGE_SHA=df188de83555c742f6e380e127554d0fb304d6f7
POST_CLOSEOUT_DOCUMENTATION_SYNC=PASS
```
