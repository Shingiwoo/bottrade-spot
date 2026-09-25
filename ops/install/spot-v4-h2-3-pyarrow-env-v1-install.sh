#!/usr/bin/env bash
set -euo pipefail

R="/home/coin_screener_v4_0_0_rc1_1"
ENV="$R/research/h2_3_pyarrow_env_v1"
PYARROW_VERSION="25.0.1"
NUMPY_VERSION="2.5.3"

python3 -m venv "$ENV"
"$ENV/bin/python" -m pip install --disable-pip-version-check --no-cache-dir   "numpy==$NUMPY_VERSION" "pyarrow==$PYARROW_VERSION"

"$ENV/bin/python" - <<'PY'
import numpy,pyarrow
assert numpy.__version__=="2.5.3",numpy.__version__
assert pyarrow.__version__=="25.0.1",pyarrow.__version__
print("NUMPY_VERSION="+numpy.__version__)
print("PYARROW_VERSION="+pyarrow.__version__)
PY

"$ENV/bin/python" -m pip freeze > "$ENV/requirements.lock"
echo "ENV=$ENV"
echo "FINAL_STATUS=PASS_H2_3_PYARROW_ENV_V1"
