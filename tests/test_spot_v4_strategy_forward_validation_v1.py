from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

from screener_v33.spot_v4.strategy_forward_validation_v1 import run


def dump(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def plan(lane="FAST", strategy="BREAKOUT"):
    base = {
        "lane": lane,
        "strategy": None,
        "profile": None,
        "sector_authority": {"lane": {"authority": "CANONICAL_ACTIVE"}},
        "research_annotations": {
            "strategy_profile": {
                "authority": "RESEARCH_ANNOTATION",
                "status": "AVAILABLE_EXACT_IDENTITY",
                "used_for_decision": False,
                "lane": lane,
                "strategy_id": strategy,
                "evidence_as_of": "2026-09-24T08:00:00Z",
            }
        },
    }
    import hashlib
    raw=json.dumps(base,sort_keys=True,separators=(",",":")).encode()
    return base, hashlib.sha256(raw).hexdigest()


def prereg():
    return {
        "model": "SPOT_V4_STRATEGY_PROMOTION_AUDIT_V3",
        "schema_version": "3.0.0",
        "forward_validation_preregister": {
            "historical_backfill": False,
            "promotion_review_scope": [
                "FAST_BREAKOUT","FAST_MOMENTUM","MEDIUM_MOMENTUM","SWING_MOMENTUM"
            ],
            "minimum_decisive_exact_plan_outcomes_per_cell": 30,
            "minimum_tp1_first_rate_pct": 65,
            "automatic_promotion": False,
        },
        "post_lane_forward_freeze": [],
    }


def test_registers_only_post_activation_exact_identity(tmp_path):
    p, h = plan()
    activation=datetime(2026,9,24,8,0,tzinfo=UTC)
    dump(tmp_path/"prereg.json", prereg())
    dump(tmp_path/"ready.json", {
        "ready_owner":"SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode":"CANONICAL_ACTIVE",
        "signals":[{
            "signal_id":"BSP-new","generation_id":"UG-1","opportunity_id":"UO-1",
            "symbol":"ABCUSDT","ready_at":"2026-09-24T08:01:00Z",
            "plan_hash":h,"plan":p,
        }]
    })
    out=run(
        ready_feed_path=tmp_path/"ready.json",
        paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state",
        preregister_path=tmp_path/"prereg.json",
        observed_at=activation,
    )
    assert out["summary"]["registered_count"] == 0
    out=run(
        ready_feed_path=tmp_path/"ready.json",
        paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state",
        preregister_path=tmp_path/"prereg.json",
        observed_at=activation+timedelta(minutes=2),
    )
    assert out["summary"]["registered_count"] == 1
    assert out["registrations"][0]["strategy_cell"] == "FAST_BREAKOUT"


def test_tp1_and_stop_first_join_existing_paper(tmp_path):
    dump(tmp_path/"prereg.json", {
        **prereg(),
        "post_lane_forward_freeze":[
            ["BSP-a","AUSDT","UG-a","FAST","FAST_BREAKOUT","BREAKOUT","hash-a"],
            ["BSP-b","BUSDT","UG-b","FAST","FAST_BREAKOUT","BREAKOUT","hash-b"],
        ],
    })
    dump(tmp_path/"ready.json", {
        "ready_owner":"SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode":"CANONICAL_ACTIVE","signals":[]
    })
    dump(tmp_path/"paper/BSP-a.json", {
        "signal_id":"BSP-a","generation_id":"UG-a","plan_hash":"hash-a","fill_at":"2026-09-24T08:00:00Z",
        "first_hit_at":{"TP1":"2026-09-24T08:10:00Z"},"invalid_at":None,"state":"TP1_HIT"
    })
    dump(tmp_path/"paper/BSP-b.json", {
        "signal_id":"BSP-b","generation_id":"UG-b","plan_hash":"hash-b","fill_at":"2026-09-24T08:00:00Z",
        "first_hit_at":{"TP1":None},"invalid_at":"2026-09-24T08:05:00Z","state":"INVALID"
    })
    out=run(
        ready_feed_path=tmp_path/"ready.json", paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state", preregister_path=tmp_path/"prereg.json",
        observed_at=datetime(2026,9,24,8,20,tzinfo=UTC),
    )
    row=out["summary"]["by_cell"]["FAST_BREAKOUT"]
    assert row["decisive_count"] == 2
    assert row["tp1_first_count"] == 1
    assert row["stop_first_count"] == 1


def test_same_bar_ambiguity_is_non_decisive(tmp_path):
    dump(tmp_path/"prereg.json", {
        **prereg(),
        "post_lane_forward_freeze":[
            ["BSP-a","AUSDT","UG-a","FAST","FAST_BREAKOUT","BREAKOUT","hash-a"]
        ],
    })
    dump(tmp_path/"ready.json", {
        "ready_owner":"SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode":"CANONICAL_ACTIVE","signals":[]
    })
    dump(tmp_path/"paper/BSP-a.json", {
        "signal_id":"BSP-a","generation_id":"UG-a","plan_hash":"hash-a",
        "fill_at":"2026-09-24T08:00:00Z","first_hit_at":{"TP1":None},
        "invalid_at":"2026-09-24T08:05:00Z","state":"INVALID",
        "same_bar_ambiguity":{"uncredited_targets":["TP1"]}
    })
    out=run(
        ready_feed_path=tmp_path/"ready.json", paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state", preregister_path=tmp_path/"prereg.json",
        observed_at=datetime(2026,9,24,8,20,tzinfo=UTC),
    )
    row=out["summary"]["by_cell"]["FAST_BREAKOUT"]
    assert row["decisive_count"] == 0
    assert row["ambiguous_count"] == 1


def test_frozen_gate_requires_30_and_65_percent(tmp_path):
    frozen=[]
    for i in range(30):
        frozen.append([f"BSP-{i}",f"C{i}USDT",f"UG-{i}","FAST","FAST_BREAKOUT","BREAKOUT",f"hash-{i}"])
    pre=prereg(); pre["post_lane_forward_freeze"]=frozen
    dump(tmp_path/"prereg.json",pre)
    dump(tmp_path/"ready.json", {
        "ready_owner":"SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode":"CANONICAL_ACTIVE","signals":[]
    })
    for i in range(30):
        tp1=i<20
        dump(tmp_path/f"paper/BSP-{i}.json",{
            "signal_id":f"BSP-{i}","generation_id":f"UG-{i}","plan_hash":f"hash-{i}",
            "fill_at":"2026-09-24T08:00:00Z",
            "first_hit_at":{"TP1":"2026-09-24T08:10:00Z" if tp1 else None},
            "invalid_at":None if tp1 else "2026-09-24T08:05:00Z",
            "state":"TP1_HIT" if tp1 else "INVALID",
        })
    out=run(
        ready_feed_path=tmp_path/"ready.json", paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state", preregister_path=tmp_path/"prereg.json",
        observed_at=datetime(2026,9,24,9,0,tzinfo=UTC),
    )
    row=out["summary"]["by_cell"]["FAST_BREAKOUT"]
    assert row["decisive_count"] == 30
    assert row["tp1_first_rate_pct_decisive"] > 65
    assert row["gate_pass"] is True
    assert out["automatic_promotion"] is False
    assert out["strategy_mutation"] is False


def test_plan_hash_mismatch_never_counts_decisive(tmp_path):
    dump(tmp_path/"prereg.json", {
        **prereg(),
        "post_lane_forward_freeze":[
            ["BSP-a","AUSDT","UG-a","FAST","FAST_BREAKOUT","BREAKOUT","hash-a"]
        ],
    })
    dump(tmp_path/"ready.json", {
        "ready_owner":"SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode":"CANONICAL_ACTIVE","signals":[]
    })
    dump(tmp_path/"paper/BSP-a.json", {
        "signal_id":"BSP-a","generation_id":"UG-a","plan_hash":"DIFFERENT",
        "fill_at":"2026-09-24T08:00:00Z","first_hit_at":{"TP1":"2026-09-24T08:10:00Z"},
        "invalid_at":None,"state":"TP1_HIT"
    })
    out=run(
        ready_feed_path=tmp_path/"ready.json", paper_signals_dir=tmp_path/"paper",
        state_root=tmp_path/"state", preregister_path=tmp_path/"prereg.json",
        observed_at=datetime(2026,9,24,8,20,tzinfo=UTC),
    )
    row=out["summary"]["by_cell"]["FAST_BREAKOUT"]
    assert row["decisive_count"] == 0
    assert row["integrity_error_count"] == 1
