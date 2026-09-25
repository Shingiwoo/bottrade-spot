#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from pathlib import Path

DEFAULT_MANIFEST=Path("/mnt/bottrade-data/metadata/manifests/futures_usdm_existing_cache_adoption_v1.json")

def inv(root: Path):
    out={}
    for p in root.rglob("*"):
        if p.is_file():
            st=p.stat()
            out[str(p.relative_to(root))]=(st.st_dev,st.st_ino,st.st_size)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--manifest",type=Path,default=DEFAULT_MANIFEST)
    args=ap.parse_args()
    if not args.manifest.is_file():
        print(json.dumps({"status":"MANIFEST_MISSING","manifest":str(args.manifest)},sort_keys=True))
        return 1
    m=json.loads(args.manifest.read_text())
    failures=[]
    checked=0
    for src in m.get("sources",[]):
        s=Path(src["source_path"]); d=Path(src["shared_path"])
        if not s.is_dir(): failures.append(f"SOURCE_MISSING:{s}"); continue
        if not d.is_dir(): failures.append(f"SHARED_MISSING:{d}"); continue
        a=inv(s); b=inv(d); checked+=len(a)
        if set(a)!=set(b):
            failures.append(f"FILESET_MISMATCH:{s}")
            continue
        for rel in a:
            if a[rel]!=b[rel]:
                failures.append(f"INODE_OR_SIZE_MISMATCH:{s}:{rel}")
                break
    result={
      "status":"PASS" if not failures else "FAIL",
      "manifest":str(args.manifest),
      "checked_files":checked,
      "failures":failures,
      "legacy_paths_preserved":bool(m.get("legacy_paths_preserved")),
      "adoption_mode":m.get("adoption_mode"),
      "ready_mutation":False,"paper_mutation":False,"be_mutation":False,"live_order_change":False
    }
    print(json.dumps(result,sort_keys=True))
    return 0 if not failures else 2

if __name__=="__main__":
    raise SystemExit(main())
