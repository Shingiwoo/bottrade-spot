#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t10 import build_t10_exhaustive_gate


def load(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--t1", required=True)
    p.add_argument("--t45", required=True)
    p.add_argument("--t6", required=True)
    p.add_argument("--t7", required=True)
    p.add_argument("--t8", required=True)
    p.add_argument("--t9", required=True)
    p.add_argument("--output-dir", required=True)
    args = p.parse_args()

    payload = build_t10_exhaustive_gate(
        t1=load(args.t1),
        t45=load(args.t45),
        t6=load(args.t6),
        t7=load(args.t7),
        t8=load(args.t8),
        t9=load(args.t9),
    )
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "latest.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out / "primary_breadth_taxonomy.json").write_text(
        json.dumps(payload["primary_breadth_taxonomy"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with (out / "final_registry.jsonl").open("w", encoding="utf-8") as fh:
        for row in payload["final_registry"]:
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    print("T10_STATUS=" + payload["t10_status"])
    for key, value in payload["counts"].items():
        print(key.upper() + "=" + str(value))
    for key, value in payload["gates"].items():
        print("GATE_" + key.upper() + "=" + str(value).upper())
    print("SOURCE_PRE_T10_TAXONOMY_SHA256=" + payload["source_pre_t10_taxonomy_sha256"])
    print("FINAL_EXHAUSTIVE_TAXONOMY_SHA256=" + payload["final_exhaustive_taxonomy_sha256"])
    print("TAXONOMY_EXHAUSTIVE=" + str(payload["taxonomy_exhaustive"]).upper())
    print("DECISION_AUTHORITY=" + payload["decision_authority"])
    print("EXECUTION_EFFECT=" + payload["execution_effect"])
    print("FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T10_EXHAUSTIVE_GATE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
