from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_incremental_rest import (
    import_sanitized_fiat_provenance,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import (
    AccountPerformanceV2Store,
)


def main() -> int:
    p = argparse.ArgumentParser(
        description="Import sanitized Binance fiat-sell provenance into Account Performance V2."
    )
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--provenance", type=Path, required=True)
    args = p.parse_args()

    payload = json.loads(args.provenance.read_text(encoding="utf-8"))
    with AccountPerformanceV2Store(args.db) as store:
        result = import_sanitized_fiat_provenance(store, payload)
        result["counts"] = store.counts()

    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
