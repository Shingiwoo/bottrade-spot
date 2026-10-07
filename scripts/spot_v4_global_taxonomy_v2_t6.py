from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t6 import build_t6_primary_breadth_taxonomy


def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--canonical",required=True)
    ap.add_argument("--sector-framework",required=True)
    ap.add_argument("--output-dir",required=True)
    args=ap.parse_args()
    load=lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    out=build_t6_primary_breadth_taxonomy(
        canonical=load(args.canonical),
        sector_framework=load(args.sector_framework),
    )
    target=Path(args.output_dir)
    target.mkdir(parents=True,exist_ok=True)
    (target/"latest.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    (target/"primary_breadth_taxonomy.json").write_text(
        json.dumps(out["primary_breadth_taxonomy"],indent=2,sort_keys=True)+"\n",
        encoding="utf-8",
    )
    print("MODEL="+out["model"])
    for key,value in out["counts"].items():
        print(key.upper()+"="+str(value))
    for key,value in out["audits"].items():
        print("AUDIT_"+key.upper()+"="+json.dumps(value,sort_keys=True))
    print("TAXONOMY_EXHAUSTIVE="+str(out["taxonomy_exhaustive"]).upper())
    print("DECISION_AUTHORITY="+out["decision_authority"])
    print("EXECUTION_EFFECT="+out["execution_effect"])
    return 0


if __name__=="__main__":
    raise SystemExit(main())
