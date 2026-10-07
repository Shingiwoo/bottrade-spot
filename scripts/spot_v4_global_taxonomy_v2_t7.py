from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t7 import build_t7_confidence_provenance_audit


def load_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--canonical", required=True)
    parser.add_argument("--t2", required=True)
    parser.add_argument("--t3", required=True)
    parser.add_argument("--legacy-canonical-reviews", required=True)
    parser.add_argument("--anchor-policy", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    payload = build_t7_confidence_provenance_audit(
        canonical=load_json(args.canonical),
        t2=load_json(args.t2),
        t3=load_json(args.t3),
        legacy_review_rows=load_jsonl(args.legacy_canonical_reviews),
        anchor_policy=load_json(args.anchor_policy),
    )

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "latest.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with (out / "audited_registry.jsonl").open("w", encoding="utf-8") as fh:
        for row in payload["audited_registry"]:
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    print("T7_STATUS=" + payload["t7_status"])
    for key, value in payload["counts"].items():
        print(key.upper() + "=" + str(value))
    for key, value in payload["metrics"].items():
        print(key.upper() + "=" + str(value))
    for key, value in payload["gates"].items():
        print("GATE_" + key.upper() + "=" + str(value).upper())
    print("TAXONOMY_EXHAUSTIVE=" + str(payload["taxonomy_exhaustive"]).upper())
    print("DECISION_AUTHORITY=" + payload["decision_authority"])
    print("EXECUTION_EFFECT=" + payload["execution_effect"])
    return 0 if payload["t7_status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
