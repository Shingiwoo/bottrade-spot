from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, UTC
import json
from screener_v33.spot_v4.macro_baseline_v1 import publish_baseline
from screener_v33.spot_v4.macro_automation_v1 import build_due_job,persist_due_job,expire_overdue_jobs
from screener_v33.spot_v4.macro_event_dispatcher_v1 import automation_event_tick,schedule_m2_event_jobs
W42=Path(__file__).parents[1]/"research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json"
OLD=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")
def test_w42_dispatch_skips_old_revision_and_unapproved_adapters():
  with TemporaryDirectory() as d:
    root=Path(d)
    b=json.loads(W42.read_text())
    publish_baseline(b,state_root=root,activated_at=datetime(2026,10,11,17,2,tzinfo=UTC))
    (root/"macro_revision_active.json").write_text((OLD/"macro_revision_active.json").read_text())
    (root/"macro_calendar_overlay_active.json").write_text((OLD/"macro_calendar_overlay_active.json").read_text())
    (root/"automation").mkdir(exist_ok=True)
    (root/"automation/m9d_canary_verified.json").write_text('{"broad_auto_publish_unlocked":true}')
    def reject(*args,**kwargs):raise AssertionError("NO_NETWORK_FOR_UNSUPPORTED_EVENTS")
    out=automation_event_tick(state_root=root,now=datetime(2026,10,12,17,0,tzinfo=UTC),event_auto_enabled=True,http_get=reject)
    assert out["jobs_created"]==0,out
    assert out["network_call_count"]==0,out
    assert len(out["unsupported_event_ids"])==6,out
    assert out["source_adapter_coverage"]=="PARTIAL_UNSUPPORTED_EVENTS"
def test_expiry_idempotence_and_future_preservation():
  with TemporaryDirectory() as d:
    root=Path(d)
    now=datetime(2026,10,11,12,tzinfo=UTC)
    expired=build_due_job(job_type="M2_OFFICIAL_ACTUAL",week_id="2026-10-05/2026-10-11",
       due_at=now-timedelta(days=3),expires_at=now-timedelta(hours=1),event_id="OLD",checkpoint="T0")
    future=build_due_job(job_type="M2_OFFICIAL_ACTUAL",week_id="2026-10-12/2026-10-18",
       due_at=now+timedelta(days=3),expires_at=now+timedelta(days=3,hours=6),event_id="FUTURE",checkpoint="T0")
    persist_due_job(root,expired);persist_due_job(root,future)
    x=expire_overdue_jobs(root,now=now)
    assert x["expired_job_count"]==1
    assert x["expired_job_ids"]==[expired["job_id"]]
    exp=json.loads((root/"automation/job_states"/(expired["job_id"]+".json")).read_text())
    keep=json.loads((root/"automation/job_states"/(future["job_id"]+".json")).read_text())
    assert exp["status"]=="EXPIRED"
    assert keep["status"]=="PENDING"
    assert expire_overdue_jobs(root,now=now)["expired_job_count"]==0
    assert (root/"automation/expired_jobs"/(expired["job_id"]+".json")).exists()
