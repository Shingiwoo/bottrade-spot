# v3.3.31 VPS Acceptance

## Verify

```bash
cd /home/coin_screener_v3_3_31_package
source .venv/bin/activate
bash scripts/verify_v3331.sh 2>&1 | tee verify_v3331_vps.log
```

Expected:

```text
UNIT_TEST_SUITE=255_PASS
PASS_V3331_SMC_SNR_GAINER_TELEGRAM
```

## Exact episode controls

```bash
bash scripts/replay_episode_controls_v3331.sh \
  2>&1 | tee episode_controls_v3331_vps.log
```

Required:

```text
EDU=TARGET_FIRST
BEAMX=TARGET_FIRST
OPN=STOP_FIRST
EPISODE_CONTROLS_EXIT_CODE=0
```

## Quality cohort

```bash
bash scripts/replay_acceptance_cohort_v3331.sh \
  2>&1 | tee cohort_v3331_vps.log
```

## Live/shadow

```bash
python scripts/shadow_acceptance_v3331.py \
  --duration-hours 24 \
  --interval-minutes 15 \
  --output-root shadow_acceptance_v3331 \
  --max-symbols 400 \
  --workers 20 \
  --revalidation-workers 10 \
  2>&1 | tee shadow_acceptance_v3331.log
```

Review:

```text
WAIT_FRESH_BULLISH_STRUCTURE
WAIT_RESISTANCE_BREAK_RETEST
NEAREST_RESISTANCE_ROOM_BELOW_MIN
smc_direction_conflict_total
snr_room_block_total
gainer_diagnostic_selected
```

Do not declare production-final from static tests or one scan.

## Migrate v3.3.30 state

Stop the v3.3.30 and v3.3.31 shadow processes before migration. Then run:

```bash
cd /home/coin_screener_v3_3_31_package
source .venv/bin/activate

python scripts/migrate_state_v3330_to_v3331.py \
  --source-package /home/coin_screener_v3_3_30_package \
  --target-package /home/coin_screener_v3_3_31_package
```

The migrator:

- archives the complete v3.3.30 shadow directory;
- merges `ready_state.json` and shadow lifecycle state;
- merges production lifecycle state when present;
- does not merge old `runs.jsonl` into v3.3.31 statistics;
- does not merge the old Telegram delivery fingerprint store.

Expected:

```text
"migration_status": "PASS"
```
