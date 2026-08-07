# v3.3.32 VPS Acceptance

## 1. Install dan migrasi

```bash
cd /home
sha256sum -c coin_screener_v3_3_32_hardened_package.zip.sha256
unzip -q coin_screener_v3_3_32_hardened_package.zip
cd /home/coin_screener_v3_3_32_package
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
cp -a /home/coin_screener_v3_3_31_package/.env .env
sed -i 's#telegram_delivery_v3331.json#telegram_delivery_v3332.json#' .env
python scripts/migrate_state_v3331_to_v3332.py \
  --source-package /home/coin_screener_v3_3_31_package \
  --target-package /home/coin_screener_v3_3_32_package
```

Expected:

```text
migration_status=PASS
runs_jsonl_merged=false
telegram_delivery_store_merged=false
```

## 2. Static/local verifier

```bash
bash scripts/verify_v3332.sh 2>&1 | tee verify_v3332_vps.log
```

Expected:

```text
UNIT_TEST_SUITE=264_PASS
PASS_COTI_PRE_PUMP_CONTROL_V3332
PASS_V3332_PRE_PUMP_SMC_SNR_TELEGRAM
```

## 3. Telegram connectivity

```bash
env \
  -u TELEGRAM_BOT_TOKEN \
  -u TELEGRAM_SPOT_BOT_TOKEN \
  -u TELEGRAM_TOKEN \
  -u TELEGRAM_CHAT_ID \
  -u TELEGRAM_SPOT_CHAT_ID \
  SCREENER_ENV_FILE=.env \
  python scripts/test_telegram_v3332.py
```

Expected `ok=true` and `detail=DELIVERED`.

## 4. Episode and quality controls

Run separately from shadow to avoid unnecessary API concurrency:

```bash
bash scripts/replay_episode_controls_v3332.sh \
  2>&1 | tee episode_controls_v3332_vps.log

bash scripts/replay_acceptance_cohort_v3332.sh \
  2>&1 | tee cohort_v3332_vps.log
```

Required preservation:

```text
EDU TARGET_FIRST
BEAMX TARGET_FIRST
OPN STOP_FIRST
MIRA/MITO positive controls pass
ADA/OP/LINK/CTSI/old EDU/CELR remain NO_READY
```

## 5. One-shot smoke test

```bash
scripts/run_shadow_v3332.sh \
  --once \
  --output-root shadow_acceptance_v3332 \
  --max-symbols 400 \
  --workers 20 \
  --revalidation-workers 10
```

Review:

```text
PRE_PUMP_WATCH count
PRE_PUMP_STRUCTURE_ARMED WAIT_TRIGGER count
MODE=NONE after fresh valid CHoCH→BOS
latest internal bearish READY count
nearest resistance room failures
Telegram duplicate rate
```

## 6. Shadow 24 hours

```bash
tmux kill-session -t shadow3332 2>/dev/null || true

tmux new-session -d -s shadow3332 bash -lc '
  cd /home/coin_screener_v3_3_32_package
  source .venv/bin/activate
  scripts/run_shadow_v3332.sh \
    --duration-hours 24 \
    --interval-minutes 15 \
    --output-root shadow_acceptance_v3332 \
    --max-symbols 400 \
    --workers 20 \
    --revalidation-workers 10 \
    2>&1 | tee -a shadow_acceptance_v3332.log
'
```

Acceptance targets:

```text
gainer diagnostic recall >= 90%
SMC/S&R evaluated on admitted diagnostics
fresh valid pre-pump structures no longer always MODE=NONE
READY with latest internal bearish = 0
READY with room < 4% = 0
READY after severe chase = 0
unchanged Telegram shadow alert repeat = 0
```

A 24-hour run with zero valid READY despite multiple confirmed movers is a recall failure and requires recalibration; it is not automatically considered safe success.
