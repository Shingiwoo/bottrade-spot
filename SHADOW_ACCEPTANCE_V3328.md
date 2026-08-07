# Shadow Acceptance v3.3.28

## One scan

```bash
python scripts/shadow_acceptance_v3328.py --once
```

## 24-hour observation

```bash
python scripts/shadow_acceptance_v3328.py \
  --duration-hours 24 \
  --interval-minutes 15 \
  --output-root shadow_acceptance_v3328
```

## 48-hour observation

Use `--duration-hours 48`.

## Artifacts

```text
shadow_acceptance_v3328/runs.jsonl
shadow_acceptance_v3328/ready_state.json
shadow_acceptance_v3328/shadow_summary_v3328.json
shadow_acceptance_v3328/run_<timestamp>/
shadow_acceptance_v3328/run_<timestamp>.log
```

The summary contains candidate-to-READY conversion, blocker/status distribution, ordered outcomes, and discovered positive controls by mode.
