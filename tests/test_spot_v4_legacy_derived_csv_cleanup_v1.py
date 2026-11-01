"""Offline reconstruction and deletion fixtures: no live S8 state touched."""
import importlib.util
import json
import os
from datetime import datetime,timezone
from pathlib import Path

from screener_v33.engine import flatten_for_csv
import pandas as pd

SRC=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_legacy_derived_csv_cleanup_v1.py"
spec=importlib.util.spec_from_file_location("s8_derived_csv",SRC)
app=importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
NOW=datetime(2026,11,1,tzinfo=timezone.utc)
OLD=datetime(2026,10,1,tzinfo=timezone.utc).timestamp()

def fixture(tmp_path):
 root=tmp_path/"s8_csv_fixture"/"discovery";root.mkdir(parents=True)
 ledger=tmp_path/"s8_csv_fixture"/"discovery_runs.jsonl"
 rows=[]
 for n in range(1,27):
  name=f"run_202610{n:02d}T120000Z"
  run=root/name;run.mkdir()
  recs=[{"symbol":"BTCUSDT","price":100.0,"gainer_diagnostic_member":True}]
  for stem in ("hasil_screener_v3_3","hasil_gainer_diagnostic_v3_3"):
   js=run/(stem+".json")
   csv=run/(stem+".csv")
   js.write_text(json.dumps(recs,indent=2,ensure_ascii=False))
   csv.write_text(pd.DataFrame([flatten_for_csv(x) for x in recs]).to_csv(index=False))
   os.utime(js,(OLD,OLD));os.utime(csv,(OLD,OLD))
  os.utime(run,(OLD,OLD))
  rows.append({"output_dir":str(run),"exit_code":0})
 ledger.write_text("".join(json.dumps(row)+"\n" for row in rows))
 return root,ledger

def test_dry_run_no_modification(tmp_path):
 r,l=fixture(tmp_path)
 before=(r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv").read_bytes()
 v=app.sweep(r,l,fixture=True,now=NOW,max_files=2)
 assert v["eligible_files"]==2 and v["deleted_files"]==0
 assert (r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv").read_bytes()==before
 assert not v["source_json_deleted"] and not v["ready_or_ledger_modified"]

def test_exact_derived_csv_deleted_json_retained(tmp_path):
 r,l=fixture(tmp_path)
 target=r/"run_20261001T120000Z"
 expected=(target/"hasil_screener_v3_3.json").read_bytes()
 v=app.sweep(r,l,fixture=True,execute=True,now=NOW,max_files=2)
 assert v["deleted_files"]==2 and v["errors"]==0
 assert (target/"hasil_screener_v3_3.json").read_bytes()==expected
 assert list(target.glob("*.csv"))==[]
 assert (r/"run_20261026T120000Z"/"hasil_screener_v3_3.csv").exists()

def test_mismatch_never_delete(tmp_path):
 r,l=fixture(tmp_path)
 target=r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv"
 target.write_text("not the exact pandas CSV\n");os.utime(target,(OLD,OLD))
 v=app.sweep(r,l,fixture=True,execute=True,now=NOW,max_files=2)
 assert v["errors"]==1 and v["deleted_files"]==2
 assert target.exists()
 assert (r/"run_20261001T120000Z"/"hasil_gainer_diagnostic_v3_3.csv").exists() is False

def test_hardlink_and_symlink_preserved(tmp_path):
 r,l=fixture(tmp_path)
 x=r/"run_20261001T120000Z"/"hasil_gainer_diagnostic_v3_3.csv"
 external=tmp_path/"external";external.write_text(x.read_text())
 x.unlink();x.symlink_to(external)
 other=r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv"
 link=tmp_path/"other";link.hardlink_to(other)
 v=app.sweep(r,l,fixture=True,execute=True,now=NOW,max_files=2)
 assert x.is_symlink() and other.exists()
 assert external.exists()
 assert (r/"run_20261002T120000Z"/"hasil_screener_v3_3.csv").exists() is False

def test_incomplete_ledger_blocks(tmp_path):
 r,l=fixture(tmp_path)
 l.write_text('{broken\n')
 try:app.sweep(r,l,fixture=True,execute=True,now=NOW)
 except ValueError:pass
 else:raise AssertionError("corrupt ledger accepted")
 assert (r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv").exists()

def test_uncompleted_run_protected(tmp_path):
 r,l=fixture(tmp_path)
 entries=[json.loads(x) for x in l.read_text().splitlines()]
 entries[0]["exit_code"]=1
 l.write_text("".join(json.dumps(x)+"\n" for x in entries))
 v=app.sweep(r,l,fixture=True,execute=True,now=NOW,max_files=2)
 assert (r/"run_20261001T120000Z"/"hasil_screener_v3_3.csv").exists()
 assert v["deleted_files"]==2

def test_invalid_custom_root_denied(tmp_path):
 r,l=fixture(tmp_path)
 try:app.sweep(tmp_path,l,fixture=False,now=NOW)
 except ValueError:pass
 else:raise AssertionError("production root bypassed")

def test_latest_24_runs_protected(tmp_path):
 r,l=fixture(tmp_path)
 app.sweep(r,l,fixture=True,execute=True,now=NOW,max_files=app.MAX_FILES)
 for name in ["run_20261026T120000Z","run_20261025T120000Z"]:
  assert (r/name/"hasil_screener_v3_3.csv").is_file()
