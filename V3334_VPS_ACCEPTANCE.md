# v3.3.34 VPS Acceptance

## Stop and preserve rejected v3.3.33 shadow

```bash
cd /home/coin_screener_v3_3_33_package
tmux kill-session -t shadow3333 2>/dev/null || true
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
[ ! -d shadow_acceptance_v3333 ] || mv shadow_acceptance_v3333 "shadow_acceptance_v3333_rejected_${STAMP}"
```

Do not delete `.screener_state`.

## Install and migrate

```bash
cd /home
sha256sum -c coin_screener_v3_3_34_hardened_package.zip.sha256
unzip -q coin_screener_v3_3_34_hardened_package.zip
cd coin_screener_v3_3_34_package
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.lock.txt
python -m pip install 'pytest>=8,<9'
cp -a /home/coin_screener_v3_3_33_package/.env .env
sed -i 's/v3333/v3334/g' .env
python scripts/migrate_state_v3333_to_v3334.py \
  --source-package /home/coin_screener_v3_3_33_package \
  --target-package /home/coin_screener_v3_3_34_package
bash scripts/verify_v3334.sh
```

## Start a new shadow window

```bash
tmux new-session -d -s shadow3334 bash -lc '
  cd /home/coin_screener_v3_3_34_package
  source .venv/bin/activate
  set -a; source .env; set +a
  export PYTHONUNBUFFERED=1
  scripts/run_shadow_v3334.sh \
    --duration-hours 72 \
    --interval-minutes 15 \
    --output-root shadow_acceptance_v3334 \
    --max-symbols 400 \
    --workers 20 \
    --revalidation-workers 10 \
    2>&1 | tee -a shadow_acceptance_v3334.log
'
```

The new shadow root and lifecycle state must not import v3.3.33 READY state.
