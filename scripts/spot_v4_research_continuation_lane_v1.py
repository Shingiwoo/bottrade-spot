#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile
from datetime import UTC, datetime

from screener_v33.spot_v4.research_continuation_lane_v1 import run


def _read(path: Path) -> dict:
    value=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value,dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path,payload: dict) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix="."+path.name+".",text=True)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as handle:
            json.dump(payload,handle,ensure_ascii=False,indent=2,sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp,0o644)
        os.replace(tmp,path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument(
        "--taxonomy-state",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/research/"
            "spot_v4_blocker_taxonomy_research_v1/latest.json"
        ),
    )
    parser.add_argument(
        "--state-root",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/research/"
            "spot_v4_research_continuation_lane_v1"
        ),
    )
    args=parser.parse_args()

    prior_path=args.state_root/"latest.json"
    prior=_read(prior_path) if prior_path.is_file() else None
    result=run(
        taxonomy_state=_read(args.taxonomy_state),
        prior_state=prior,
        evaluated_at=datetime.now(UTC),
    )
    _atomic_json(args.state_root/"latest.json",result)
    summary={k:v for k,v in result.items() if k!="records"}
    _atomic_json(args.state_root/"latest_summary.json",summary)
    print(json.dumps(summary,ensure_ascii=False,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
