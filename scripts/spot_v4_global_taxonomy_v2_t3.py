from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t3 import build_t3_reviews, read_jsonl, write_t3_outputs


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Global Taxonomy V2 T3 review layer")
    parser.add_argument("--t2", type=Path, required=True)
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    t2 = json.loads(args.t2.read_text(encoding="utf-8"))
    reviews = read_jsonl(args.reviews)
    payload = build_t3_reviews(t2=t2, review_rows=reviews)
    payload["input_provenance"] = {
        "t2_path": str(args.t2),
        "t2_sha256": _sha256_file(args.t2),
        "reviews_path": str(args.reviews),
        "reviews_sha256": _sha256_file(args.reviews),
    }
    write_t3_outputs(payload, args.output_dir)

    print("MODEL=" + payload["model"])
    print("T2_PROPOSALS=" + str(payload["counts"]["t2_proposals"]))
    print("REVIEW_ACCEPTED=" + str(payload["counts"]["review_rows_accepted"]))
    print("REVIEW_REJECTED=" + str(payload["counts"]["review_rows_rejected"]))
    print("REVIEWED_SYMBOLS=" + str(payload["counts"]["reviewed_symbols"]))
    print("UNREVIEWED_PROPOSALS=" + str(payload["counts"]["unreviewed_proposals"]))
    print("PROPOSAL_REVIEW_COVERAGE_PCT=" + str(payload["coverage"]["proposal_review_coverage_pct"]))
    print("CANONICAL_RESOLUTION_COVERAGE_PCT=" + str(payload["coverage"]["canonical_universe_resolution_coverage_pct"]))
    print("CANONICAL_CLASSIFICATION_COVERAGE=" + str(payload["coverage"]["canonical_taxonomy_classification_coverage_pct"]))
    print("SOURCE_GAP=" + str(payload["source_gap"]))
    print("DECISION_AUTHORITY=" + payload["decision_authority"])
    print("OUTPUT=" + str(args.output_dir / "latest.json"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
