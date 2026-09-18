# SPOT V4 Crypto-Only Scheduler / Fair Admission Boundary V1

## Status

```text
SCOPE                  = RC1 scheduler admission + Fair Admission Shadow
CLASSIFIER             = canonical exact-membership is_excluded_spot_symbol()
SUFFIX_HEURISTIC       = NO
RANKING_CHANGE         = NO
MAX_SYMBOLS_CHANGE     = NO
FAIRNESS_POLICY_CHANGE = NO
STRATEGY_CHANGE        = NO
READY_CHANGE           = NO
LIVE_ORDER_CHANGE      = NO
BE_AUTHORITY_CHANGE    = NO
HISTORICAL_DELETE      = NO
```

## Defect

Crypto-Only V1–V4 already block excluded assets at scanner, Telegram, persisted continuity, P3/P4 and READY boundaries. B3 Fair Admission Acceptance nevertheless found `RDDTBUSDT` in the RC1 scheduler point-in-time candidate ledger after the current crypto-only evidence cut. It was never current-selected but was selected by Fair Admission in seven paired cycles.

The source cause is earlier than strategy qualification but later than raw tracker persistence: both `build_rc1_universe()` and Fair Admission `build_eligible_pool()` reconstructed their active pool from persisted continuation observations without applying the canonical exact-membership classifier. A historical tracker row could therefore consume scheduler/fair research attention even though later safety boundaries would reject it.

## Repair

Both pool builders now execute:

```text
symbol
  -> canonical is_excluded_spot_symbol(symbol)
  -> excluded: skip before ranking / selection
  -> eligible crypto: continue unchanged
```

The helper comes from the current `screener_v33.config` exact-membership catalog. No `endswith("B")` or equivalent heuristic is introduced.

### RC1 owner

`scripts/spot_v4_paper_rearm_rc1.py` filters before constructing ranked rows. Therefore excluded assets cannot:

- receive a scheduler rank;
- consume one of the max-60 owner evaluation slots;
- enter `scheduler_selection_v1.jsonl`;
- receive Generation Episode Scheduler overlay through this path.

### Fair Admission Shadow

`scripts/spot_v4_fair_admission_scheduler_shadow_v1.py` filters before current-priority and fairness selection. Therefore excluded assets cannot consume fair slots or priority slots in new cycles. Existing fair state and historical journal rows remain retained for audit.

## Pre-merge regression

Focused regression covers RC1 owner, Generation Episode ledger, Fair Admission, and Crypto-Only V3/V4 boundaries.

```text
37 passed
```

Read-only probe against the live continuation tracker before source merge:

```text
canonical observation count = 395
raw excluded tracker rows    = 62
RC1 filtered active rows     = 326
RC1 excluded rows after gate = 0
Fair filtered active rows    = 326
Fair excluded after gate     = 0
RDDTB active RC1             = false
RDDTB active Fair            = false
ONE active RC1               = true
ARB active RC1               = true
```

The difference between raw and active counts is intentional. Persistence is retained; active admission is clean.

## Deployment boundary

Deployment must create an immutable forward watermark under:

```text
research/spot_v4_crypto_only_scheduler_fair_boundary_v1/forward_not_before.txt
```

Post-fix acceptance must use cycles strictly at/after this watermark. Historical `RDDTB` rows remain valid incident evidence and must not be removed from older ledgers merely to make B3 acceptance pass.

Runtime ownership is split:

1. RC1 owner script can be cut over under its existing owner lock without service/VPS restart.
2. Fair Admission journal/state are root-owned; its root scheduler entry must be repointed to a stable runtime script only after source merge. If root is required, use a separately reviewed exact command; do not mutate an unknown scheduler path.

## Acceptance

A valid post-fix cycle must show:

```text
RC1 scheduler excluded candidates = 0
Fair current selected excluded     = 0
Fair fair-selected excluded        = 0
crypto controls retained           = YES
READY / LIVE / BE mutation         = NO
```

Fair Admission itself remains research-only. This repair does not promote the fairness scheduler.


## Post-merge controlled deployment and natural acceptance — 2026-09-18

Source PR \`#122\` was merged into \`main\` as:

\`\`\`text
7af09c96b7a26eb29ba86b2ee05b83660c7e8799
\`\`\`

The RC1 runtime owner was cut over from exact merged-main bytes without service/VPS restart.

\`\`\`text
forward watermark = 2026-09-18T00:51:22Z
runtime owner sha256 =
7492b9db4a9409890218434bcbb10dec3fb980a39f6a4cea8ec0ec02fc948ee0

merged-main owner sha256 =
7492b9db4a9409890218434bcbb10dec3fb980a39f6a4cea8ec0ec02fc948ee0

hash parity = PASS
\`\`\`

Natural post-watermark cycles were then observed, rather than forcing a synthetic
scheduler write:

\`\`\`text
scheduler observed_at = 2026-09-18T01:40:11.795505Z
scheduler eligible    = 325
scheduler selected    = 60
scheduler excluded    = 0

fair observed_at       = 2026-09-18T01:45:01.634211Z
fair eligible pool     = 325
fair current selected  = 60
fair fair selected     = 60
current excluded       = 0
fair-selected excluded = 0
\`\`\`

Final B4 verdict:

\`\`\`text
SOURCE REGRESSION      = PASS (37/37)
MERGED MAIN            = PASS
RUNTIME HASH PARITY    = PASS
POST-WATERMARK NATURAL = PASS
EXCLUDED ACTIVE        = 0
STRATEGY CHANGE        = NO
READY CHANGE           = NO
LIVE ORDER CHANGE      = NO
BE AUTHORITY CHANGE    = NO
\`\`\`

Historical excluded tracker/journal rows remain retained as incident evidence.
Only new active admission is filtered.
