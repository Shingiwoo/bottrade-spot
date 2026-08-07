# Coin Screener v3.3.35 — VPS Acceptance

## 1. Install and verify

```bash
cd /home
unzip coin_screener_v3_3_35_hardened_package.zip
cd /home/coin_screener_v3_3_35_package

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt

bash scripts/verify_v3335.sh
```

## 2. Migrate state without deleting v3.3.34 evidence

```bash
python scripts/migrate_state_v3334_to_v3335.py \
  --source-package /home/coin_screener_v3_3_34_package \
  --target-package /home/coin_screener_v3_3_35_package
```

Required output:

```text
STATE_MIGRATION_V3334_TO_V3335=PASS
LIFECYCLE_PLAN_COUNT=0
LIFECYCLE_ACTIVE_IMPORTED=0
FORWARD_TRACKER_INITIALIZED=YES
SOURCE_STATE_DELETED=NO
```

Copy the existing `.env` separately and verify the six Telegram topic routes.
Do not delete or reset the v3.3.34 Telegram delivery store.

## 3. Start a fresh seven-day shadow

```bash
source .venv/bin/activate
python scripts/shadow_acceptance_v3335.py \
  --duration-hours 168 \
  --interval-minutes 15 \
  --output-root shadow_acceptance_v3335 \
  --max-symbols 400 \
  --workers 8 \
  --revalidation-workers 6
```

The default worker counts are intentionally bounded after the v3.3.34 OOM
incident. Do not restore 20/10 workers unless memory profiling proves adequate
headroom.

## 4. Resume safety

Before resuming an old v3.3.35 shadow whose `runs.jsonl` was written in full
format:

```bash
python scripts/compact_shadow_runs_v3335.py \
  --shadow-root shadow_acceptance_v3335
```

The compactor creates a backup and prints `SOURCE_EVIDENCE_DELETED=NO`.

## 5. Monitor

```bash
python scripts/continuous_coverage_monitor_v3335.py \
  --shadow-root shadow_acceptance_v3335

python scripts/smc_shadow_report_v3335.py \
  --shadow-root shadow_acceptance_v3335 \
  --output shadow_acceptance_v3335/smc_shadow_report_v3335.json

python scripts/spot_outcome_cohort_audit_v3335.py \
  --state shadow_acceptance_v3335/forward_high_mover_v3335.json \
  --output-dir shadow_acceptance_v3335/forward_audit
```

## Domain gates

```text
Observation duration                 >= 7 days
Mature high-mover episodes >=8%      >= 20
Mature READY outcomes                >= 15–20
Active/non-trading contamination     = 0
Stale READY                           = 0
Null-room READY                       = 0
One-candle premium READY              = 0
High-mover discovery recall          >= 85%
Discovered before first +4%           >= 70%
High-mover READY recall              >= 40%
READY TP1-first rate                 >= 60%
READY stop-first rate                <= 35%
```

A duration-only PASS is insufficient. Sample-count and data-integrity gates are
mandatory. Executor/live orders remain disabled.
