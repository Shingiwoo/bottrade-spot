#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

bash scripts/replay_episode_controls_v3332.sh
python scripts/validate_positive_mode_controls_v3332.py \
  --root "$ROOT" \
  --episode-controls acceptance_v3332_EPISODE_CONTROLS/episode_controls_v3332.json \
  "$@"
