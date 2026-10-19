from __future__ import annotations
"""R5 source-bound 34 immutable FAST READY Entry/SL support-band audit.

Offline reuses R2 exact public-candle-corrobated source receipts, no live orders,
no post-READY first-hit outcomes, and optional R4 three-range context.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_original_acceptance_attestation_r2 import load_split_acceptance_receipt
from research.bs_entry_sl_support_demand_base_r5 import MODEL, audit_entry_sl_structure_context

REG=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json")
R2=ROOT/"research/fixtures/bs_original_acceptance_attestation_r2_20261019.json"
R4=ROOT/"research/fixtures/bs_three_ranging_fallback_r4_real_samples_20261019.json"
DEST=ROOT/"research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json"
recs=load_split_acceptance_receipt(R2)
reg_bytes=REG.read_bytes()
registry_snapshot_changed=(sha256(reg_bytes).hexdigest()!=recs["original_registry_sha256"])
# The overall original registry is append-only in normal operation and its
# hash can change between days. Never reuse new records as substitutes:
# instead compare all exact frozen source identifiers + gate to R2 receipts.
from_source={r["signal_id"]:r for r in json.loads(reg_bytes)["ready_registry"]}
ranges=json.loads(R4.read_text())
byrange={r["signal_id"]:r for r in ranges["rows"]}
rows=[]
for e in recs["rows"]:
    signal=e["signal_id"]
    if signal not in from_source:raise ValueError("FROZEN_R2_ORIGINAL_SIGNAL_MISSING")
    r=from_source[signal]
    row=audit_entry_sl_structure_context(r,e,range_evidence=byrange.get(signal))
    rows.append(row)
if len(rows)!=34 or len({r["signal_id"] for r in rows})!=34:
    raise ValueError("EXACT_34_ONLY")
out={
 "model":MODEL,"authority":"RESEARCH_ONLY",
 "cohort":34,"source_original_R2_receipt_index_sha256":sha256(R2.read_bytes()).hexdigest(),
 "source_original_registry_sha256_at_R2":recs["original_registry_sha256"],
 "source_original_registry_sha256_at_R5":sha256(reg_bytes).hexdigest(),
 "whole_registry_hash_changed_since_R2":registry_snapshot_changed,
 "frozen_34_records_exact_R2_identity_and_gate_checked":True,
 "source_optional_R4_three_range_receipt_sha256":sha256(R4.read_bytes()).hexdigest(),
 "asof_time_policy":"SOURCE_R2_ATTESTED_AND_ORIGINAL_READY_EXACT_T0",
 "no_market_first_hit_outcome_read":True,
 "no_production_mutation":True,
 "counts_by_support_state":dict(Counter(r["support_zone_status"] for r in rows)),
 "counts_by_entry_sl_relation":dict(Counter(r["entry_sl_support_relationship"] for r in rows)),
 "counts_by_local_range_state":dict(Counter(r["range_evidence_state"] for r in rows)),
 "rows":rows,
}
full_rows=out.pop("rows")
groups=[]
for idx,(a,b) in enumerate(((0,17),(17,34)),1):
    filename=f"bs_entry_sl_support_demand_base_r5_part{idx}_20261019.json"
    packet={"model":out["model"],"part_index":idx,"rows":full_rows[a:b]}
    blob=(json.dumps(packet,indent=2,ensure_ascii=False)+"\n").encode()
    (DEST.parent/filename).write_bytes(blob)
    groups.append({"file":filename,"row_count":b-a,"sha256":sha256(blob).hexdigest()})
out["part_files"]=groups
out["total_rows"]=34
DEST.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print("ROWS",len(rows),"SUPPORT",out["counts_by_support_state"])
print("RELATIONSHIP",out["counts_by_entry_sl_relation"])
print("RANGE",out["counts_by_local_range_state"])
for row in full_rows:
 if row["symbol"] in ("GMXUSDT","GTCUSDT","AMPUSDT","EDUUSDT","LDOUSDT"):
  print("CASE",row["symbol"],row["signal_id"],"source",row["support_zone_status"],"riskrelation",row["entry_sl_support_relationship"],"rangestate",row["range_evidence_state"],"SLbelowzone",row["sl_distance_below_support_bottom_pct_of_entry"],"duration",row["source_zone_duration_bars"])
print("RECEIPT_BYTES",DEST.stat().st_size,"SHA",sha256(DEST.read_bytes()).hexdigest())
