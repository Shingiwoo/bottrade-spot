# v3.3.33 VPS Acceptance

## Install

```bash
cd /home
sha256sum -c coin_screener_v3_3_33_hardened_package.zip.sha256
unzip -q coin_screener_v3_3_33_hardened_package.zip
cd /home/coin_screener_v3_3_33_package
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.lock.txt
```

## Config migration

```bash
cp -a /home/coin_screener_v3_3_32_package/.env .env
sed -i 's#telegram_delivery_v3332.json#telegram_delivery_v3333.json#' .env
chmod 600 .env

python scripts/migrate_state_v3332_to_v3333.py \
  --source-package /home/coin_screener_v3_3_32_package \
  --target-package /home/coin_screener_v3_3_33_package
```

Do not delete v3.3.32 state. Migration copies and archives target conflicts.

## Static acceptance

```bash
bash scripts/verify_v3333.sh 2>&1 | tee verify_v3333_vps.log
```

Expected:

```text
VERSION=3.3.33
UNIT_TEST_SUITE=274_PASS
V3333_SOURCE_CONTRACT=PASS
V3333_DOMAIN_CONTROLS=PASS
PASS_V3333_READY_QUALITY_REARM_TELEGRAM
```

## Telegram topics

Populate the family thread IDs in `.env`, then:

```bash
set -a
source .env
set +a
python scripts/telegram_test.py
```

This only tests the SYSTEM route. READY and outcome routes are tested by their actual event producers.

## Fresh shadow

Stop v3.3.32 shadow before starting the new version:

```bash
tmux kill-session -t shadow3332 2>/dev/null || true
pgrep -af '[s]hadow_acceptance_v3332.py' || true
```

Start a fresh v3.3.33 root:

```bash
tmux new-session -d -s shadow3333 bash -lc '
  cd /home/coin_screener_v3_3_33_package
  source .venv/bin/activate
  scripts/run_shadow_v3333.sh \
    --duration-hours 24 \
    --interval-minutes 15 \
    --output-root shadow_acceptance_v3333 \
    --max-symbols 400 \
    --workers 20 \
    --revalidation-workers 10 \
    2>&1 | tee -a shadow_acceptance_v3333.log
'
```

## Report

```bash
python scripts/smc_shadow_report_v3333.py \
  --shadow-root shadow_acceptance_v3333 \
  --output smc_shadow_report_v3333.json
```

The report must show current-window records separately. Do not combine older v3.3.32 READY records into the denominator.

## Production gate

Executor remains blocked until a larger current-window sample demonstrates acceptable geometry and outcome distribution. Runtime PASS alone is insufficient.
