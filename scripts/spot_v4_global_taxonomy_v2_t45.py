from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t45 import build_t45_canonical_registry, write_t45_outputs


def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--t1",required=True)
    ap.add_argument("--t3",required=True)
    ap.add_argument("--sector-framework",required=True)
    ap.add_argument("--anchor-policy",required=True)
    ap.add_argument("--output-dir",required=True)
    args=ap.parse_args()

    load=lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    payload=build_t45_canonical_registry(
        t1=load(args.t1),
        t3=load(args.t3),
        sector_framework=load(args.sector_framework),
        anchor_policy=load(args.anchor_policy),
    )
    out=Path(args.output_dir)
    write_t45_outputs(payload,out)
    print("MODEL="+payload["model"])
    for k,v in payload["counts"].items():
        print(k.upper()+"="+str(v))
    print("UNIVERSE_RESOLUTION_COVERAGE_PCT="+str(payload["coverage"]["universe_resolution_coverage_pct"]))
    print("TAXONOMY_CLASSIFICATION_COVERAGE="+str(payload["coverage"]["taxonomy_classification_coverage_pct"]))
    print("EXHAUSTIVE="+str(payload["exhaustive"]).upper())
    print("DECISION_AUTHORITY="+payload["decision_authority"])
    print("EXECUTION_EFFECT="+payload["execution_effect"])
    print("OUTPUT="+str(out/"latest.json"))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
