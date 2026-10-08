# Capital Rotation V2 — DQ1A-OPS Operator Read-Only Evidence Command

Date (WIB): 2026-10-08. Follow-up to merged DQ1A document PR #991.
This is **one micro-PR** adding an isolated operator diagnostic and fixtures.
It is not DQ1B, does not modify production, and does not assert the 7D
coverage is now valid. DQ1A root-cause diagnosis remains BLOCKED until the
operator returns archive/scheduler evidence.

## Why operator execution is necessary

SentinelX `file_ops` rejects
`/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d`
with `path_not_allowed`. Do not change SentinelX agent allowlists and do
not tunnel around the permission boundary. The system owner may execute
the read-only diagnostic **directly over their own SSH/root terminal**.

The probe reuses the current reader's semantics without importing the
trading runtime: two month files containing the current and 8-day-earlier
data, completed UTC 1D closes with finite positive close, <=36h freshness,
and eight contiguous closed bars. Missing, stale and noncontiguous data
stay explicitly distinct. It does not output prices, trade data, secrets
or raw crontab lines.

### Pinned-commit operator command

After this PR is merged, substitute the **exact merge SHA** verified from
GitHub in place of `<MERGE_SHA>`, then run over the owner's SSH session:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch --quiet origin main &&
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1a_operator_audit_v1.py |
  sudo python3 -
```

The Git fetch only updates repository objects/refs. The Python command
is stdin-based; it does not deploy or install anything. It reads
`/mnt/bottrade-data`, permitted static producer control manifest keys,
and matching systemd timer **unit names** and root cron **SHA-256 line
fingerprints**. Nothing is written except terminal stdout; no full cron
lines, prices, order data, credentials or environment values are printed.
Do not paste unrelated private output.

The script can also be run as an unprivileged user if access was already
granted directly by the operator. Root is required **only for the locally
restricted archive**; do not elevate the SentinelX agent or change its
read policies.

## Output schema and interpretation

```text
model                                  = SPOT_V4_CAPITAL_ROTATION_DQ1A_OPERATOR_READ_ONLY_V1
archive_folder_universe_count          = scanned archived *USDT folders + fixed 4 sample symbols
taxonomy_t10_eligible_cohort_verified  = false (not the active 390 taxonomy)
status_counts                          = AVAILABLE / STALE_REJECTED / MISSING /
                                         INSUFFICIENT_CONTIGUOUS_HISTORY
latest_cutoff_distribution_top10       = closed candle cutoff and row count (not prices)
stale_age_seconds_median               = observed age only when stale data exists
samples                                = BTCUSDT / ETHUSDT / ONEUSDT / LSKUSDT
producer_control                       = allowlisted fields from control manifests
scheduler                              = matching timer names + hashed matching root cron lines
scheduler_provenance_verified          = false
authority                              = NONE; archive/trading mutations false
```

**Interpretation:** `NO_MATCH` or an empty list of timer hints does not
prove there is no scheduler. A fresh sample does not mean T10 7D coverage
has recovered. Timestamp cutoff and continuity must be cross-reconciled
with the actual producer and runtime before any DQ1B repair.

## Acceptance tests and safety

Synthetic tests in
`tests/test_spot_v4_capital_rotation_dq1a_operator_audit_v1.py`:

1. Eight completed daily bars across a month boundary, future bar excluded.
2. >36h stale rejected.
3. Missing daily close rejects contiguous-history requirement.
4. Missing files and future-only history remain MISSING.
5. Aggregation reveals only metadata, does not mutate gzip archives.
6. Naive evaluation time rejected.

```text
TESTED_HEAD_AT_INITIAL_RUN = 8472f74130dc192bd8a7e734b2bcba918cf4c53a
TESTS = 6 PASS / 0 FAIL
FULL_REPOSITORY_REGRESSION = NOT_RUN
PRODUCTION_RUNTIME_MUTATION = NO
ARCHIVE_MUTATION = NO
CRON_OR_SERVICE_MUTATION = NO
GIT_MAIN_AT_SESSION_START = 8d978eafe93c1c9e1b9e7b2dfe660cf1999e7e47
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
READY/PAPER/TELEGRAM/BE/LIVE_MUTATION = NO
```

**Next session:** consume the operator JSON output and verify producer
ownership, exact last D1 closed bar, 36h source age, 8-bar continuity,
scheduler/manifest and failure logs. Only if the root cause is sufficiently
established should DQ1B be implemented as its **own one-PR session**.
No data repair, producer start, scheduler change, calibration, or
deployment occurs in this PR.
