from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

import pytest

from spot_v4_web.adapter import OWNER, PAPER, Unavailable, digest, snapshot

NOW = datetime(2026, 9, 23, tzinfo=timezone.utc)
TS = NOW.isoformat()
ACTIVATION = (NOW - timedelta(hours=1)).isoformat()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


@pytest.fixture
def sources(tmp_path):
    root = tmp_path / "research"
    ready_root = root / "spot_v4_canonical_bs_plan_ready_v1"
    paper_root = root / "spot_v4_signal_dev_paper_v1"
    discovery = tmp_path / "discovery.json"
    plan = {
        "symbol": "TESTUSDT", "entry_plan": {"entry_reference": 10.0},
        "invalidation": {"structural_price": 9.0},
        "targets": [{"level": 1, "price": 12.0}],
        "exit_profile": "FULL_TP1_V1", "exit_plan": {"allocations": [{"fraction": 1.0}]},
        "lane": None, "strategy": None, "profile": None,
    }
    row = dict(signal_id="BSP-test", opportunity_id="UO-test", generation_id="UG-2",
               plan_hash=digest(plan), plan=plan, ready_owner=OWNER,
               canonical_ready=True, immutable=True, symbol="TESTUSDT")
    targets = [dict(t, label="TP1") for t in plan["targets"]]
    signal = {**{k: row[k] for k in ("signal_id","opportunity_id","generation_id","plan_hash","symbol")},
              "canonical_plan": plan, "model": PAPER, "decision_owner": OWNER,
              "canonical_ready": True, "immutable_plan": True, "retroactive_admission": False,
              "execution_effect": "PAPER_ONLY", "live_order_change": False,
              "ready_at": TS, "decision_at": TS, "observed_at": TS,
              "entry_reference": 10.0, "invalid_below": 9.0,
              "exit_profile": plan["exit_profile"], "exit_plan": plan["exit_plan"],
              "targets": targets, "targets_sha256": digest(targets),
              "state": "READY", "highest_tp_hit": 0,
              "trigger_count": 0, "trigger_signal_ids": [], "last_trigger_at": None,
              "position_state": "READY", "position_closed_at": None,
              "current_price": 10.2, "current_move_pct": 2.0,
              "mfe_pct": 2.5, "mae_pct": -1.0,
              "lane": None, "strategy_id": None}
    common = {"evaluated_at": TS}
    write(ready_root/"ready_feed.json", dict(common, ready_owner=OWNER, authority_mode="CANONICAL_ACTIVE",
          be_consumer_connected=False, live_order_change=False, signals=[row]))
    write(ready_root/"latest.json", dict(common, active_ready_owner=OWNER,
          contexts=[{"opportunity_id": "UO-test", "plan_status": "CANONICAL_READY", "reason_codes": []}]))
    write(root/"spot_v4_unified_opportunity_v1/latest.json", dict(common,
          model="SPOT_V4_UNIFIED_OPPORTUNITY_V1", opportunities=[{
              "symbol": "TESTUSDT", "opportunity_id": "UO-test", "fresh_rotation_top10": True,
              "fresh_rotation_rank": 1, "source_provenance": [{
                  "source": "FRESH_ROTATION", "observed_at": TS, "payload": {"total_score": 70}}]}]))
    write(root/"spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json", dict(common,
          status="PASS", source_ownership="BOTTRADE_SPOT_INTERNAL",
          external_market_intelligence_runtime_dependency=False, snapshot_path=str(discovery)))
    write(discovery, {"metadata": {"captured_at_utc": TS}, "candidates": [{"symbol":"TESTUSDT","total_score":70}]})
    write(paper_root/"activation.json", {"activated_at": ACTIVATION, "baseline_signal_count":11, "baseline_signals":{}})
    write(paper_root/"latest_status.json", dict(common, model=PAPER, decision_owner=OWNER, status="PASS",
          activation_watermark=ACTIVATION, execution_effect="PAPER_ONLY", live_order_change=False,
          signal_count=1, active_signal_count=1))
    write(paper_root/"signals/BSP-test.json", signal)
    return root, discovery, signal


def mutate(path, **changes):
    obj = json.loads(path.read_text())
    obj.update(changes)
    write(path, obj)


def test_fresh_projection_is_read_only_and_keeps_null_sectors(sources):
    root, discovery, signal = sources
    before = {p: p.read_bytes() for p in root.rglob("*.json")}
    data = snapshot(root, discovery, now=NOW)
    row = data["active_signals"][0]
    assert row["ui_status"] == "SIGNAL_READY"
    assert row["entry_reference"] == signal["entry_reference"]
    # P3 economic read model enriches target observations without modifying
    # canonical target geometry. No PAPER fill means execution metrics unknown.
    assert [{k: t[k] for k in ("level", "price", "label")} for t in row["targets"]] == signal["targets"]
    assert row["targets"][0]["plan_return_pct"] is None
    assert row["targets"][0]["plan_rr"] is None
    assert row["targets"][0]["execution_return_pct"] is None
    assert row["targets"][0]["execution_rr"] is None
    assert row["current_price"] == 10.2
    assert row["current_move_pct"] == 2.0
    assert row["mfe_pct"] == 2.5 and row["mae_pct"] == -1.0
    assert row["strategy_id"] is None and row["lane"] is None
    assert row["trigger_multiplier"] == 1
    assert row["trigger_label"] == "x1"
    assert row["has_repeat_trigger"] is False
    assert data["canonical_ready_count"] == 1
    assert data["rotation_candidates"] == []
    assert data["ui"]["rotation_ready_excluded_count"] == 1
    assert data["ui"]["rotation_candidate_count"] == 0
    assert before == {p:p.read_bytes() for p in root.rglob("*.json")}


@pytest.mark.parametrize("field,value", [
    ("generation_id","UG-other"), ("plan_hash","wrong"), ("entry_reference",11),
    ("invalid_below",8), ("exit_profile","OTHER"), ("retroactive_admission",True),
    ("decision_owner","LEGACY"), ("highest_tp_hit",-1), ("highest_tp_hit",20),
    ("ready_at",ACTIVATION), ("symbol","OTHERUSDT"),
])
def test_invalid_paper_never_becomes_active(sources, field, value):
    root, discovery, _ = sources
    mutate(root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json", **{field:value})
    with pytest.raises(Unavailable):
        snapshot(root, discovery, now=NOW)


def test_changed_targets_rejected_even_with_new_hash(sources):
    root, discovery, _ = sources
    targets = [{"level":1,"price":100,"label":"TP1"}]
    mutate(root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json",
           targets=targets, targets_sha256=digest(targets))
    with pytest.raises(Unavailable, match="TARGET_PLAN_MISMATCH"):
        snapshot(root, discovery, now=NOW)


def test_baseline_never_admitted(sources):
    root, discovery, _ = sources
    mutate(root/"spot_v4_signal_dev_paper_v1/activation.json", baseline_signals={"BSP-test":"old"})
    with pytest.raises(Unavailable, match="BASELINE"):
        snapshot(root, discovery, now=NOW)


def test_missing_and_corrupt_sources_never_fall_back(sources):
    root, discovery, _ = sources
    path = root/"spot_v4_signal_dev_paper_v1/latest_status.json"
    path.write_text("{bad json")
    with pytest.raises(Unavailable): snapshot(root, discovery, now=NOW)
    path.unlink()
    with pytest.raises(Unavailable): snapshot(root, discovery, now=NOW)


@pytest.mark.parametrize("minutes", [21, -2])
def test_stale_and_future_sources_rejected(sources, minutes):
    root, discovery, _ = sources
    with pytest.raises(Unavailable, match="STALE"):
        snapshot(root, discovery, now=NOW+timedelta(minutes=minutes))


def test_open_positions_are_distinct_from_observation_active(sources):
    root, discovery, _ = sources
    signal_path = root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json"

    mutate(
        signal_path,
        state="OPEN",
        position_state="OPEN",
        fill_at=TS,
        fill_price=10.0,
    )
    data = snapshot(root, discovery, now=NOW)
    assert len(data["active_signals"]) == 1
    assert len(data["observation_active_signals"]) == 1
    assert len(data["open_positions"]) == 1
    assert data["open_positions"][0]["signal_id"] == "BSP-test"
    assert data["observation_monitoring"] == []
    assert data["ui"]["open_position_count"] == 1
    assert data["ui"]["observation_active_count"] == 1
    assert data["ui"]["observation_monitoring_count"] == 0

    mutate(
        signal_path,
        state="OPEN",
        position_state="CLOSED_PRE_TP1_FAILURE",
        position_closed_at=TS,
        # Consumer must reconstruct same economic event as producer. A closed
        # status without this event is refused, never guessed as an exit.
        pre_tp1_failure_exit_at=TS,
        pre_tp1_failure_exit_reason="PRE_TP1_STALL_AFTER_PROGRESS_180M",
        pre_tp1_failure_exit_mode="STALL_AFTER_PROGRESS",
    )
    data = snapshot(root, discovery, now=NOW)
    assert len(data["active_signals"]) == 1
    assert data["open_positions"] == []
    assert len(data["observation_monitoring"]) == 1
    row = data["observation_monitoring"][0]
    assert row["position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert row["pre_tp1_failure_exit_reason"] == "PRE_TP1_STALL_AFTER_PROGRESS_180M"
    assert data["ui"]["open_position_count"] == 0
    assert data["ui"]["observation_active_count"] == 1
    assert data["ui"]["observation_monitoring_count"] == 1


def test_persisted_pre_tp1_close_without_causal_event_fails_closed(sources):
    root, discovery, _ = sources
    signal_path = root / "spot_v4_signal_dev_paper_v1/signals/BSP-test.json"
    mutate(signal_path, state="OPEN", fill_at=TS, fill_price=10.0,
           position_state="CLOSED_PRE_TP1_FAILURE", position_closed_at=TS)
    with pytest.raises(Unavailable, match="PAPER_ECONOMIC_STATE_MISMATCH"):
        snapshot(root, discovery, now=NOW)


def test_closed_is_terminal_and_history_survives(sources):
    root, discovery, _ = sources
    mutate(root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json",
           state="CLOSED", position_state="CLOSED", position_closed_at=TS,
           fill_at=TS, fill_price=10.0)
    mutate(root/"spot_v4_signal_dev_paper_v1/latest_status.json", active_signal_count=0)
    data=snapshot(root, discovery, now=NOW)
    assert data["active_signals"] == []
    assert data["signal_history"][0]["terminal"] is True


def test_count_race_blocks_inconsistent_snapshot(sources):
    root, discovery, _ = sources
    mutate(root/"spot_v4_signal_dev_paper_v1/latest_status.json", signal_count=2)
    with pytest.raises(Unavailable, match="IN_PROGRESS"):
        snapshot(root, discovery, now=NOW)


def test_empty_post_activation_cohort_is_valid(sources):
    root, discovery, _ = sources
    (root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json").unlink()
    mutate(root/"spot_v4_signal_dev_paper_v1/latest_status.json", signal_count=0, active_signal_count=0)
    data=snapshot(root, discovery, now=NOW)
    assert data["canonical_ready_count"] == 1 and not data["active_signals"]




def test_already_signaled_opportunity_is_hidden_even_if_current_p8_waits(sources):
    root, discovery, _ = sources
    mutate(
        root/"spot_v4_canonical_bs_plan_ready_v1/latest.json",
        contexts=[{
            "symbol": "TESTUSDT",
            "opportunity_id": "UO-test",
            "plan_status": "WAIT_TARGET_EXIT_PLAN",
            "reason_codes": ["PHASE7_NOT_COMPLETE"],
        }],
    )
    data = snapshot(root, discovery, now=NOW)
    assert data["rotation_candidates"] == []
    assert data["ui"]["rotation_ready_excluded_count"] == 1
    assert len(data["signal_history"]) == 1
    assert data["signal_history"][0]["opportunity_id"] == "UO-test"


def test_ready_exclusion_is_exact_opportunity_not_symbol_blacklist(sources):
    root, discovery, _ = sources

    # Same symbol, but a genuinely new opportunity must remain visible.
    write(root/"spot_v4_unified_opportunity_v1/latest.json", {
        "evaluated_at": TS,
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [{
            "symbol": "TESTUSDT",
            "opportunity_id": "UO-new",
            "fresh_rotation_top10": True,
            "fresh_rotation_rank": 1,
            "source_provenance": [{
                "source": "FRESH_ROTATION",
                "observed_at": TS,
                "payload": {"total_score": 70},
            }],
        }],
    })
    mutate(root/"spot_v4_canonical_bs_plan_ready_v1/latest.json",
           contexts=[{"symbol":"TESTUSDT","opportunity_id":"UO-old","plan_status":"CANONICAL_READY"}])

    data=snapshot(root, discovery, now=NOW)
    assert len(data["rotation_candidates"]) == 1
    row = data["rotation_candidates"][0]
    assert row["symbol"] == "TESTUSDT"
    assert row["opportunity_id"] == "UO-new"
    assert row["bs_dev"]["bs_plan_state"] is None
    assert data["ui"]["rotation_ready_excluded_count"] == 0


def test_rotation_candidates_refill_from_reserve_without_fabricating_identity(sources):
    root, discovery, _ = sources

    candidates = [
        {"symbol": "TESTUSDT", "total_score": 70},
        {"symbol": "KEEP1USDT", "total_score": 60},
        {"symbol": "KEEP2USDT", "total_score": 50},
    ]
    candidate_pool = [
        *candidates,
        {"symbol": "RESERVE1USDT", "total_score": 40, "status": "LOW_PRIORITY"},
    ]
    write(discovery, {
        "metadata": {"captured_at_utc": TS, "top_n": 3},
        "candidates": candidates,
        "candidate_pool": candidate_pool,
    })

    def fresh_opp(symbol, opportunity_id, rank, score):
        return {
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "fresh_rotation_top10": True,
            "fresh_rotation_rank": rank,
            "source_provenance": [{
                "source": "FRESH_ROTATION",
                "observed_at": TS,
                "payload": {"total_score": score},
            }],
        }

    write(root/"spot_v4_unified_opportunity_v1/latest.json", {
        "evaluated_at": TS,
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [
            fresh_opp("TESTUSDT", "UO-test", 1, 70),
            fresh_opp("KEEP1USDT", "UO-keep1", 2, 60),
            fresh_opp("KEEP2USDT", "UO-keep2", 3, 50),
        ],
    })
    write(root/"spot_v4_canonical_bs_plan_ready_v1/latest.json", {
        "evaluated_at": TS,
        "active_ready_owner": OWNER,
        "contexts": [
            {"opportunity_id": "UO-test", "plan_status": "CANONICAL_READY", "reason_codes": []},
            {"opportunity_id": "UO-keep1", "plan_status": "WAIT_TARGET_EXIT_PLAN", "reason_codes": []},
            {"opportunity_id": "UO-keep2", "plan_status": "WAIT_TARGET_EXIT_PLAN", "reason_codes": []},
        ],
    })

    data = snapshot(root, discovery, now=NOW)
    rows = data["rotation_candidates"]

    assert [row["symbol"] for row in rows] == [
        "KEEP1USDT", "KEEP2USDT", "RESERVE1USDT",
    ]
    assert [row["presentation_rank"] for row in rows] == [1, 2, 3]
    assert [row["source_rotation_rank"] for row in rows] == [2, 3, 4]

    reserve = rows[-1]
    assert reserve["presentation_scope"] == "FRESH_ROTATION_RESERVE"
    assert reserve["reserve_discovery"] is True
    assert reserve["canonical_identity_available"] is False
    assert reserve["opportunity_id"] is None
    assert reserve["bs_dev"]["bs_dev_state"] == "RESERVE_DISCOVERY"
    assert reserve["bs_dev"]["bs_plan_state"] is None
    assert reserve["bs_dev"]["research_tracking"] == "RESERVE_NOT_YET_UNIFIED"
    assert reserve["bs_dev"]["canonical_gate_bypassed"] is False

    assert data["ui"]["rotation_ready_excluded_count"] == 1
    assert data["ui"]["rotation_target_count"] == 3
    assert data["ui"]["rotation_reserve_pool_count"] == 1
    assert data["ui"]["rotation_reserve_backfill_count"] == 1
    assert data["ui"]["rotation_candidate_count"] == 3


def test_market_mover_v2_is_projected_read_only_to_web(sources):
    root, discovery, _ = sources
    payload = json.loads(discovery.read_text())
    payload["market_movers"] = {
        "model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
        "schema_version": "2.0.0",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "changes_admission": False,
        "changes_score": False,
        "multi_window_complete": True,
        "eligible_count": 2,
        "windows": {
            "1h": {
                "window": "1h",
                "available_count": 2,
                "complete": True,
                "fetch_error": None,
                "gainers": [{"symbol": "AAAUSDT", "change_1h_pct": 4.0}],
                "losers": [{"symbol": "BBBUSDT", "change_1h_pct": -3.0}],
            },
            "4h": {
                "window": "4h",
                "available_count": 2,
                "complete": True,
                "fetch_error": None,
                "gainers": [],
                "losers": [],
            },
            "24h": {
                "window": "24h",
                "available_count": 2,
                "complete": True,
                "fetch_error": None,
                "gainers": [],
                "losers": [],
            },
        },
    }
    write(discovery, payload)

    before = discovery.read_bytes()
    data = snapshot(root, discovery, now=NOW)

    assert data["market_movers"]["model"] == "SPOT_V4_MARKET_MOVER_ROTATION_V2"
    assert data["market_movers"]["decision_authority"] == "NONE"
    assert data["market_movers"]["windows"]["1h"]["gainers"][0]["symbol"] == "AAAUSDT"
    assert data["ui"]["market_mover_model"] == "SPOT_V4_MARKET_MOVER_ROTATION_V2"
    assert data["ui"]["market_mover_multi_window_complete"] is True
    assert discovery.read_bytes() == before


def test_unsafe_market_mover_payload_is_suppressed_from_web(sources):
    root, discovery, _ = sources
    payload = json.loads(discovery.read_text())
    payload["market_movers"] = {
        "model": "BAD",
        "decision_authority": "TRADING",
        "execution_effect": "LIVE",
        "changes_admission": True,
        "changes_score": True,
    }
    write(discovery, payload)

    data = snapshot(root, discovery, now=NOW)
    assert data["market_movers"] == {}
    assert data["ui"]["market_mover_model"] is None


def test_api_retries_only_transient_snapshot_commit_window(monkeypatch):
    from fastapi.testclient import TestClient
    import spot_v4_web.app as module

    calls = {"count": 0}

    def transient_then_fresh(_research, _discovery):
        calls["count"] += 1
        if calls["count"] < 3:
            raise Unavailable("CONSUMER_SNAPSHOT_IN_PROGRESS")
        return {"ui": {"status": "FRESH"}}

    monkeypatch.setattr(module, "snapshot", transient_then_fresh)
    monkeypatch.setattr(module, "TRANSIENT_SNAPSHOT_DELAY_SECONDS", 0)

    response = TestClient(module.app).get("/api/latest")
    assert response.status_code == 200
    assert response.json()["ui"]["status"] == "FRESH"
    assert calls["count"] == 3


def test_health_reports_updating_for_transient_snapshot_window(monkeypatch):
    from fastapi.testclient import TestClient
    import spot_v4_web.app as module

    def transient(_research, _discovery):
        raise Unavailable("CONSUMER_SNAPSHOT_IN_PROGRESS")

    # /health consumes the cached read-model boundary, not the underlying
    # snapshot function directly. Inject failure at the actual call site.
    def transient_cached():
        raise Unavailable("CONSUMER_SNAPSHOT_IN_PROGRESS")

    monkeypatch.setattr(module, "_snapshot_cached", transient_cached)
    response = TestClient(module.app).get("/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["status"] == "UPDATING"
    assert response.json()["detail"] == "CONSUMER_SNAPSHOT_IN_PROGRESS"


def test_snapshot_cache_serves_last_completed_generation_during_writer_update(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("generation-old",),
        "value": {
            "metadata": {"candidate_pool_n": 7},
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
            },
            "marker": "last-completed",
        },
    }
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("generation-new",))

    def source_stale_during_commit():
        raise Unavailable("SOURCE_STALE")

    monkeypatch.setattr(module, "_snapshot_with_transient_retry", source_stale_during_commit)

    result = module._snapshot_cached()

    assert result["marker"] == "last-completed"
    assert result["ui"]["status"] == "UPDATING"
    assert result["ui"]["presentation_snapshot_mode"] == "LAST_COMPLETED_CANONICAL"
    assert result["ui"]["update_reason"] == "SOURCE_STALE"
    assert result["ui"]["decision_authority"] == "NONE"
    assert result["ui"]["execution_effect"] == "NONE"
    assert cached["value"]["ui"]["status"] == "FRESH"


def test_snapshot_cache_absorbs_schema_race_only_when_generation_changed(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("generation-old",),
        "value": {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
            },
            "marker": "last-completed",
        },
    }
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("generation-new",))
    monkeypatch.setattr(
        module,
        "_snapshot_with_transient_retry",
        lambda: (_ for _ in ()).throw(KeyError("partial-generation")),
    )

    result = module._snapshot_cached()

    assert result["marker"] == "last-completed"
    assert result["ui"]["status"] == "UPDATING"
    assert result["ui"]["update_reason"] == "SOURCE_SCHEMA_INVALID:KeyError"


def test_snapshot_cache_fails_closed_after_commit_grace(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("generation-old",),
        "value": {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": (
                    datetime.now(timezone.utc)
                    - timedelta(seconds=module.SNAPSHOT_COMMIT_GRACE_SECONDS + 1)
                ).isoformat(),
            },
        },
    }
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("generation-new",))

    def source_stale_during_commit():
        raise Unavailable("SOURCE_STALE")

    monkeypatch.setattr(module, "_snapshot_with_transient_retry", source_stale_during_commit)

    with pytest.raises(Unavailable, match="SOURCE_STALE"):
        module._snapshot_cached()


def test_snapshot_cache_does_not_commit_value_if_fingerprint_changes_during_read(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("generation-old",),
        "value": {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
            },
            "marker": "last-completed",
        },
    }
    fingerprints = iter([
        ("generation-new-a",),
        ("generation-new-a",),
        ("generation-new-b",),
    ])
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: next(fingerprints))
    monkeypatch.setattr(
        module,
        "_snapshot_with_transient_retry",
        lambda: {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
            },
            "marker": "mixed-read-candidate",
        },
    )

    result = module._snapshot_cached()

    assert result["marker"] == "last-completed"
    assert result["ui"]["status"] == "UPDATING"
    assert result["ui"]["update_reason"] == module.SNAPSHOT_CHANGED_DURING_READ_REASON
    assert cached["value"]["marker"] == "last-completed"
    assert cached["fingerprint"] == ("generation-old",)


def test_snapshot_cache_commits_stable_new_generation(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("generation-old",),
        "value": {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
            },
            "marker": "last-completed",
        },
    }
    fresh = {
        "ui": {
            "status": "FRESH",
            "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        },
        "marker": "new-completed",
    }
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("generation-new",))
    monkeypatch.setattr(module, "_snapshot_with_transient_retry", lambda: fresh)

    result = module._snapshot_cached()

    assert result is fresh
    assert cached["value"] is fresh
    assert cached["fingerprint"] == ("generation-new",)


def test_api_failure_and_legacy_route_are_closed(sources, monkeypatch):
    from fastapi.testclient import TestClient
    import spot_v4_web.app as module
    root, discovery, _ = sources
    monkeypatch.setattr(module, "RESEARCH", root)
    monkeypatch.setattr(module, "DISCOVERY", discovery)
    client=TestClient(module.app)
    assert client.get("/").status_code == 200
    assert client.get("/performance").status_code == 200
    assert client.get("/observation").status_code == 200
    assert client.get("/static/runtime/active_signals.json").status_code == 404
    assert client.post("/api/latest").status_code == 405
    (root/"spot_v4_signal_dev_paper_v1/latest_status.json").unlink()
    response=client.get("/api/latest")
    assert response.status_code == 503
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["active_signals"] == []


def test_phase9e_root_blocker_and_chain_are_presentation_only(sources):
    root, discovery, _ = sources

    # Explainability applies to pre-signal candidates. Remove the existing
    # Signal Dev record so this opportunity can remain in Rotation Candidates.
    (root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json").unlink()
    mutate(root/"spot_v4_signal_dev_paper_v1/latest_status.json",
           signal_count=0, active_signal_count=0)

    write(root/"spot_v4_unified_invalidation_research_v1/latest.json", {
        "evaluated_at": TS,
        "contexts": [{
            "opportunity_id": "UO-test",
            "research_disposition": "WAIT_CONTEXT",
            "context_complete": False,
            "geometry_complete": False,
            "error_code": "PHASE3_UPSTREAM_CONTEXT_INCOMPLETE",
        }],
    })
    write(root/"spot_v4_unified_generation_requalification_v1/latest.json", {
        "evaluated_at": TS,
        "contexts": [{
            "opportunity_id": "UO-test",
            "lifecycle_state": "WAIT_GEOMETRY",
            "last_terminal_generation": None,
        }],
    })
    write(root/"spot_v4_final_entry_policy_v1/latest.json", {
        "evaluated_at": TS,
        "contexts": [{
            "opportunity_id": "UO-test",
            "entry_policy_status": "WAIT_GEOMETRY",
            "reason_codes": ["GEOMETRY_NOT_ENTRYABLE"],
        }],
    })
    write(root/"spot_v4_unified_final_qualification_v1/latest.json", {
        "evaluated_at": TS,
        "contexts": [{
            "opportunity_id": "UO-test",
            "qualification_status": "WAIT_ENTRY_POLICY",
            "reason_codes": ["PHASE5_NOT_ENTRYABLE"],
        }],
    })
    write(root/"spot_v4_final_target_exit_plan_v1/latest.json", {
        "evaluated_at": TS,
        "contexts": [{
            "opportunity_id": "UO-test",
            "target_exit_status": "WAIT_FINAL_QUALIFICATION",
            "reason_codes": ["PHASE6_NOT_QUALIFIED"],
        }],
    })
    mutate(root/"spot_v4_canonical_bs_plan_ready_v1/latest.json",
           contexts=[{
               "opportunity_id":"UO-test",
               "plan_status":"WAIT_TARGET_EXIT_PLAN",
               "reason_codes":["PHASE7_NOT_COMPLETE"],
           }])
    write(root/"spot_v4_blocker_taxonomy_research_v1/latest.json", {
        "model": "SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1",
        "evaluated_at": TS,
        "contexts": [{
            "model": "SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1",
            "opportunity_id": "UO-test",
            "plan_status": "WAIT_TARGET_EXIT_PLAN",
            "root_gate_phase": "P5",
            "root_origin_phase": "P4",
            "root_code": "GEOMETRY_NOT_ENTRYABLE",
            "root_label_id": "Geometri entry belum layak",
            "blocker_class": "RESEARCH",
            "canonical_block": True,
            "research_continuation": "CONTINUE",
            "taxonomy_known": True,
            "canonical_gate_bypassed": False,
            "propagation_chain": [
                {"phase":"P5","status":"WAIT_GEOMETRY","reason_codes":["GEOMETRY_NOT_ENTRYABLE"],"propagation_only":False},
                {"phase":"P6","status":"WAIT_ENTRY_POLICY","reason_codes":["PHASE5_NOT_ENTRYABLE"],"propagation_only":True},
                {"phase":"P7","status":"WAIT_FINAL_QUALIFICATION","reason_codes":["PHASE6_NOT_QUALIFIED"],"propagation_only":True},
                {"phase":"P8","status":"WAIT_TARGET_EXIT_PLAN","reason_codes":["PHASE7_NOT_COMPLETE"],"propagation_only":True},
            ],
        }],
    })

    data = snapshot(root, discovery, now=NOW)
    bs = data["rotation_candidates"][0]["bs_dev"]

    assert bs["root_blocker"]["phase"] == "P5"
    assert bs["root_blocker"]["origin_phase"] == "P4"
    assert bs["root_blocker"]["code"] == "GEOMETRY_NOT_ENTRYABLE"
    assert bs["root_blocker"]["blocker_class"] == "RESEARCH"
    assert [x["phase"] for x in bs["blocker_chain"]] == ["P5","P6","P7","P8"]
    assert bs["blocker_chain"][0]["codes"] == ["GEOMETRY_NOT_ENTRYABLE"]
    assert bs["blocker_chain"][-1]["codes"] == ["PHASE7_NOT_COMPLETE"]
    assert bs["research_tracking"] == "OBSERVE_ONLY_DOES_NOT_BYPASS_READY"
    assert bs["research_marker"] == "*R"
    assert bs["canonical_gate_bypassed"] is False
    assert bs["explainability_complete"] is True


def test_canonical_ready_is_not_repeated_in_rotation_candidates(sources):
    root, discovery, _ = sources
    data = snapshot(root, discovery, now=NOW)
    assert data["rotation_candidates"] == []
    assert data["candidates"] == []
    assert data["ui"]["rotation_ready_excluded_count"] == 1
    assert data["ui"]["rotation_candidate_count"] == 0
    assert len(data["active_signals"]) == 1
    assert data["active_signals"][0]["symbol"] == "TESTUSDT"

def test_canonical_lane_is_projected_without_frontend_inference(sources):
    root, discovery, _ = sources
    ready_path = root/"spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
    ready = json.loads(ready_path.read_text())
    ready_row = ready["signals"][0]
    plan = deepcopy(ready_row["plan"])
    plan["lane"] = "FAST"
    ready_row["plan"] = plan
    ready_row["plan_hash"] = digest(plan)
    write(ready_path, ready)

    signal_path = root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json"
    signal = json.loads(signal_path.read_text())
    signal["canonical_plan"] = plan
    signal["plan_hash"] = digest(plan)
    signal["lane"] = "FAST"
    write(signal_path, signal)

    data = snapshot(root, discovery, now=NOW)
    assert data["active_signals"][0]["lane"] == "FAST"
    assert data["signal_history"][0]["lane"] == "FAST"


def test_active_signal_trigger_projection_exposes_x2_without_trading_mutation(sources):
    root, discovery, _ = sources
    trigger_id = "BSP-trigger-repeat"
    mutate(
        root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json",
        trigger_count=1,
        trigger_signal_ids=[trigger_id],
        last_trigger_at=TS,
    )
    data = snapshot(root, discovery, now=NOW)
    row = data["active_signals"][0]
    assert row["trigger_count"] == 1
    assert row["trigger_multiplier"] == 2
    assert row["trigger_label"] == "x2"
    assert row["trigger_repeats"] == 1
    assert row["has_repeat_trigger"] is True
    assert row["last_trigger_at"] == TS


def test_active_signal_trigger_count_mismatch_fails_closed(sources):
    root, discovery, _ = sources
    mutate(
        root/"spot_v4_signal_dev_paper_v1/signals/BSP-test.json",
        trigger_count=2,
        trigger_signal_ids=["BSP-only-one-trigger"],
    )
    with pytest.raises(Unavailable, match="TRIGGER_COUNT_MISMATCH"):
        snapshot(root, discovery, now=NOW)


def test_active_signal_web_surface_contains_trigger_and_lane_badges():
    root = Path(__file__).resolve().parents[1]
    html = (root/"spot_v4_web/static/index.html").read_text()
    js = (root/"spot_v4_web/static/app.js").read_text()
    css = (root/"spot_v4_web/static/app.css").read_text()
    performance_html = (root/"spot_v4_web/static/performance.html").read_text()
    performance_js = (root/"spot_v4_web/static/performance.js").read_text()
    observation_html = (root/"spot_v4_web/static/observation.html").read_text()
    observation_js = (root/"spot_v4_web/static/observation.js").read_text()
    assert "<th>Trigger</th>" in html
    assert "<th>Lane</th>" in html
    assert "<th>Lane</th>" in performance_html
    assert 'id="laneFilter"' in performance_html
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/app.css?v=spot-live-ui-p3-s14-20261010" in html
    assert "/static/performance.js?v=10b5" in performance_html
    assert "/static/app.css?v=10a60" in performance_html
    assert "function triggerLabel(s)" in js
    assert "function canonicalLane(s)" in js
    assert "Lane: ${canonicalLane(s)}" in js
    assert "function openPositionRows(payload)" in js
    assert "function observationRows(payload)" in js
    assert "function renderObservationRows(payload)" in js
    assert 'id="observationRows"' not in html
    assert 'href="/observation"' in html
    # V4 gives Observation its own page; the root counter now summarizes
    # active PAPER, not a second observation table/counter in the root DOM.
    assert 'id="activeCount"' in html
    assert 'id="observationCount"' not in html
    assert "Open PAPER Positions" in html
    assert 'href="/observation">Observation</a>' in html
    assert 'id="observationHistory"' in observation_html
    assert 'id="stateFilter"' in observation_html
    assert 'id="laneFilter"' in observation_html
    assert 'id="ageFilter"' in observation_html
    assert 'id="cfFilter"' in observation_html
    assert 'id="pageSize"' in observation_html
    assert 'id="prevPage"' in observation_html
    assert 'id="nextPage"' in observation_html
    assert "/static/observation.js?v=10b4" in observation_html
    assert "/static/app.css?v=10a50" in observation_html
    # Observation pagination and filters are now server-side; the browser
    # composes the query but must not reclassify economic evidence locally.
    assert "function query()" in observation_js
    assert 'fetchJson("/api/v2/observation?" + query().toString())' in observation_js
    assert 'counterfactual: $("cfFilter").value || "all"' in observation_js
    assert "currentPage" in observation_js
    assert "pageSize" in observation_js
    assert 'href="/observation"' in performance_html
    assert "RESERVE DISCOVERY" in js
    assert "presentation_scope" in js
    assert 'id="gainerRows"' in html
    assert 'id="loserRows"' in html
    assert 'data-mover-window="1h"' in html
    assert 'data-mover-window="4h"' in html
    assert 'data-mover-window="24h"' in html
    assert "function renderMarketMovers(payload)" in js
    assert "moverWindow" in js
    assert ".mover-grid" in css
    assert "width: min(1680px, calc(100vw - 80px));" in css
    assert ".shell { width: calc(100vw - 32px); }" in css
    assert ".shell { width: calc(100vw - 20px); }" in css
    assert "@media (min-width: 1101px) and (max-width: 1500px)" in css
    assert "table { font-size: 8.9px; }" in css
    assert ".mover-card .table-wrap" in css
    assert "min-width:0 !important;" in css
    assert "table-layout:fixed;" in css
    assert ".mover-table th:nth-child(7)" in css
    assert ".mover-table td:nth-child(7)" in css
    # The retired 28% wide-column rule was replaced by V4 fixed responsive
    # comparison tables plus the narrow Focused table's local scroll guard.
    assert ".ops-trio .focused-position-table {" in css
    assert "min-width: 620px;" in css
    assert "function canonicalLane(s)" in performance_js
    # Performance lane is now a server-side read-only filter.
    assert 'lane: $("laneFilter") ? $("laneFilter").value : "all"' in performance_js
    assert 'fetch("/api/v2/performance?" + performanceQuery().toString()' in performance_js
    assert "lane-badge" in css
    assert ".lane-badge.fast" in css
    assert ".lane-badge.medium" in css
    assert ".lane-badge.swing" in css
    assert "trigger-badge" in css
    assert ".trigger-badge.repeat" in css


def test_expected_admission_rejects_do_not_mark_ui_degraded(sources):
    root, discovery, _ = sources
    status_path = root / "spot_v4_signal_dev_paper_v1/latest_status.json"
    mutate(
        status_path,
        status="PASS_WITH_BLOCKED_ROWS",
        rejected_count=21,
        lifecycle_error_count=0,
        rejected=[
            {"symbol": "ACMUSDT", "reasons": ["SONAR_DECISION_MISSING"]},
        ],
    )
    data = snapshot(root, discovery, now=NOW)
    assert data["ui"]["status"] == "FRESH"
    assert data["ui"]["blocked_signal_count"] == 21
    assert data["ui"]["lifecycle_error_count"] == 0
    assert data["ui"]["paper_status"] == "PASS_WITH_BLOCKED_ROWS"
    assert "admission gate" in data["ui"]["message"]
    assert "bukan lifecycle error" in data["ui"]["message"]


def test_actual_lifecycle_errors_still_mark_ui_degraded(sources):
    root, discovery, _ = sources
    status_path = root / "spot_v4_signal_dev_paper_v1/latest_status.json"
    mutate(
        status_path,
        status="PASS_WITH_BLOCKED_ROWS",
        rejected_count=0,
        lifecycle_error_count=2,
        lifecycle_errors=[{"symbol": "TESTUSDT", "error": "TEST_ERROR"}],
    )
    data = snapshot(root, discovery, now=NOW)
    assert data["ui"]["status"] == "DEGRADED"
    assert data["ui"]["blocked_signal_count"] == 0
    assert data["ui"]["lifecycle_error_count"] == 2
    assert "Lifecycle error terdeteksi (2)" in data["ui"]["message"]


def test_m36_cycle_coherence_detects_lagging_downstream(monkeypatch, tmp_path):
    import json
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "RESEARCH", tmp_path)

    rows = {
        "spot_v4_bs_pure_discovery_refresh_v1/latest.json": ("observed_at", "2026-10-26T13:19:50Z"),
        "spot_v4_fast_strength_ingress_v1/latest.json": ("evaluated_at", "2026-10-26T13:19:55Z"),
        "spot_v4_unified_opportunity_v1/latest.json": ("evaluated_at", "2026-10-26T13:20:08Z"),
        "spot_v4_unified_invalidation_research_v1/latest.json": ("evaluated_at", "2026-10-26T13:20:28Z"),
        "spot_v4_unified_generation_requalification_v1/latest.json": ("evaluated_at", "2026-10-26T13:21:28Z"),
        "spot_v4_final_entry_policy_v1/latest.json": ("evaluated_at", "2026-10-26T13:21:48Z"),
        "spot_v4_unified_final_qualification_v1/latest.json": ("evaluated_at", "2026-10-26T13:12:15Z"),
        "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json": ("evaluated_at", "2026-10-26T13:12:20Z"),
    }
    for rel, (key, value) in rows.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({key: value}), encoding="utf-8")
    fresh = tmp_path / "spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json"
    fresh.parent.mkdir(parents=True, exist_ok=True)
    fresh.write_text(
        json.dumps({"metadata": {"captured_at_utc": "2026-10-26T13:19:52Z"}}),
        encoding="utf-8",
    )

    state = module._canonical_cycle_coherence_state()
    assert state["coherent"] is False
    assert state["anchor"] == "2026-10-26T13:20:08Z"
    assert state["lagging"] == ["M19", "M21"]


def test_m36_cycle_coherence_accepts_completed_boundary(monkeypatch, tmp_path):
    import json
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "RESEARCH", tmp_path)

    rows = {
        "spot_v4_bs_pure_discovery_refresh_v1/latest.json": "2026-10-26T13:19:50Z",
        "spot_v4_fast_strength_ingress_v1/latest.json": "2026-10-26T13:19:55Z",
        "spot_v4_unified_opportunity_v1/latest.json": "2026-10-26T13:20:08Z",
        "spot_v4_unified_invalidation_research_v1/latest.json": "2026-10-26T13:20:28Z",
        "spot_v4_unified_generation_requalification_v1/latest.json": "2026-10-26T13:21:28Z",
        "spot_v4_final_entry_policy_v1/latest.json": "2026-10-26T13:21:48Z",
        "spot_v4_unified_final_qualification_v1/latest.json": "2026-10-26T13:22:13Z",
        "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json": "2026-10-26T13:22:18Z",
    }
    for rel, value in rows.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        key = "observed_at" if rel.endswith("spot_v4_bs_pure_discovery_refresh_v1/latest.json") else "evaluated_at"
        path.write_text(json.dumps({key: value}), encoding="utf-8")
    fresh = tmp_path / "spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json"
    fresh.parent.mkdir(parents=True, exist_ok=True)
    fresh.write_text(
        json.dumps({"metadata": {"captured_at_utc": "2026-10-26T13:19:52Z"}}),
        encoding="utf-8",
    )

    state = module._canonical_cycle_coherence_state()
    assert state["coherent"] is True
    assert state["lagging"] == []


def test_m36_snapshot_cache_holds_last_completed_while_cycle_is_partial(monkeypatch):
    import spot_v4_web.app as module

    cached = {
        "fingerprint": ("cycle-old",),
        "value": {
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
            },
            "marker": "last-completed",
        },
    }
    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", cached)
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("cycle-new",))
    monkeypatch.setattr(
        module,
        "_canonical_cycle_coherence_state",
        lambda: {
            "coherent": False,
            "anchor": "2026-10-26T13:20:08Z",
            "lagging": ["M19", "M21"],
            "timestamps": {},
        },
    )
    monkeypatch.setattr(
        module,
        "_snapshot_with_transient_retry",
        lambda: (_ for _ in ()).throw(
            AssertionError("partial cycle must not be rendered")
        ),
    )

    result = module._snapshot_cached()
    assert result["marker"] == "last-completed"
    assert result["ui"]["status"] == "UPDATING"
    assert result["ui"]["presentation_snapshot_mode"] == "LAST_COMPLETED_CANONICAL"
    assert result["ui"]["canonical_update_in_progress"] is True
    assert result["ui"]["update_reason"] == "CANONICAL_CYCLE_IN_PROGRESS:M19,M21"
    assert cached["value"]["ui"]["status"] == "FRESH"


def test_m36_snapshot_cache_fails_closed_if_partial_cycle_has_no_completed_cache(monkeypatch):
    import pytest
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("cycle-new",))
    monkeypatch.setattr(
        module,
        "_canonical_cycle_coherence_state",
        lambda: {
            "coherent": False,
            "anchor": "2026-10-26T13:20:08Z",
            "lagging": ["M19", "M21"],
            "timestamps": {},
        },
    )

    with pytest.raises(module.Unavailable, match=module.CANONICAL_CYCLE_IN_PROGRESS_REASON):
        module._snapshot_cached()


def test_m36_cycle_coherence_detects_discovery_ahead_of_m08(monkeypatch, tmp_path):
    import json
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "RESEARCH", tmp_path)

    def write(rel, payload):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    write("spot_v4_bs_pure_discovery_refresh_v1/latest.json",
          {"observed_at": "2026-10-26T13:31:28Z"})
    write("spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json",
          {"metadata": {"captured_at_utc": "2026-10-26T13:29:21Z"}})
    write("spot_v4_fast_strength_ingress_v1/latest.json",
          {"evaluated_at": "2026-10-26T13:29:22Z"})
    write("spot_v4_unified_opportunity_v1/latest.json",
          {"evaluated_at": "2026-10-26T13:29:23Z"})
    for rel, stamp in (
        ("spot_v4_unified_invalidation_research_v1/latest.json", "2026-10-26T13:29:40Z"),
        ("spot_v4_unified_generation_requalification_v1/latest.json", "2026-10-26T13:30:00Z"),
        ("spot_v4_final_entry_policy_v1/latest.json", "2026-10-26T13:30:10Z"),
        ("spot_v4_unified_final_qualification_v1/latest.json", "2026-10-26T13:30:20Z"),
        ("spot_v4_canonical_bs_plan_ready_v1/ready_feed.json", "2026-10-26T13:30:25Z"),
    ):
        write(rel, {"evaluated_at": stamp})

    state = module._canonical_cycle_coherence_state()
    assert state["coherent"] is False
    assert state["lagging"] == ["M08"]
    assert state["discovery_boundary"] == "2026-10-26T13:31:28Z"


def _set_standard_60_20_runner_state(
    root: Path,
    *,
    position_state: str,
    state: str,
    highest_tp_hit: int,
    first_hit_at: dict,
    accounting: dict,
) -> None:
    ready_path = root / "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
    ready_feed = json.loads(ready_path.read_text())
    ready = ready_feed["signals"][0]
    plan = ready["plan"]
    plan["targets"] = [
        {"level": 1, "price": 10.2},
        {"level": 2, "price": 10.5},
        {"level": 3, "price": 11.0},
    ]
    plan["exit_profile"] = "STANDARD_60_20_20_REFERENCE_V1"
    plan["exit_plan"] = {
        "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
        "allocations": [
            {"fraction": 0.6, "target_level": 1},
            {"fraction": 0.2, "target_level": 2},
        ],
        "target_allocation_sum": 0.8,
        "runner_fraction": 0.2,
        "allocation_sum": 1.0,
        "runner_allowed": True,
        "runner_activation_after_target_level": 2,
        "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
        "trailing_allowed": False,
        "break_even_auto_move_allowed": False,
        "forbidden_auto_stop_widening": True,
    }
    ready["plan_hash"] = digest(plan)
    write(ready_path, ready_feed)

    signal_path = root / "spot_v4_signal_dev_paper_v1/signals/BSP-test.json"
    signal = json.loads(signal_path.read_text())
    signal["canonical_plan"] = deepcopy(plan)
    signal["plan_hash"] = ready["plan_hash"]
    signal["exit_profile"] = plan["exit_profile"]
    signal["exit_plan"] = deepcopy(plan["exit_plan"])
    signal["targets"] = [
        dict(target, label=f"TP{target['level']}")
        for target in plan["targets"]
    ]
    signal["targets_sha256"] = digest(signal["targets"])
    signal["fill_at"] = TS
    signal["fill_price"] = 10.0
    signal["position_state"] = position_state
    signal["position_closed_at"] = None
    signal["state"] = state
    signal["highest_tp_hit"] = highest_tp_hit
    signal["first_hit_at"] = first_hit_at
    signal["paper_position_accounting"] = accounting
    signal["execution_geometry_at_fill"] = {
        "passed": True,
        "acceptance_checks": {"TP1_NET_OK": True},
    }
    write(signal_path, signal)


def test_p5b_partial_and_runner_remain_web_capital_active(sources):
    root, discovery, _ = sources
    partial_accounting = {
        "realized_fraction": 0.6,
        "remaining_fraction": 0.4,
        "runner_active": False,
        "realized_net_return_pct_on_initial_notional": 0.7,
    }
    _set_standard_60_20_runner_state(
        root,
        position_state="PARTIAL_TP1_60",
        state="TP1_HIT",
        highest_tp_hit=1,
        first_hit_at={"TP1": TS},
        accounting=partial_accounting,
    )
    data = snapshot(root, discovery, now=NOW)
    assert len(data["open_positions"]) == 1
    row = data["open_positions"][0]
    assert row["position_state"] == "PARTIAL_TP1_60"
    assert row["economic_position_state"] == "PARTIAL_TP1_60"
    assert row["paper_position_accounting"] == partial_accounting
    assert row["execution_tp1_qualified"] is True
    assert data["observation_monitoring"] == []
    assert data["ui"]["open_position_scope"] == "ECONOMIC_CAPITAL_ACTIVE_OPEN_PARTIAL_RUNNER"
    assert data["ui"]["open_position_count"] == 1

    runner_accounting = {
        "realized_fraction": 0.8,
        "remaining_fraction": 0.2,
        "runner_active": True,
        "realized_net_return_pct_on_initial_notional": 1.2,
        "runner_unrealized_net_return_pct": 3.0,
    }
    _set_standard_60_20_runner_state(
        root,
        position_state="RUNNER_ACTIVE_20",
        state="RUNNER_ACTIVE",
        highest_tp_hit=3,
        first_hit_at={"TP1": TS, "TP2": TS, "TP3": TS},
        accounting=runner_accounting,
    )
    data = snapshot(root, discovery, now=NOW)
    assert len(data["open_positions"]) == 1
    row = data["open_positions"][0]
    assert row["position_state"] == "RUNNER_ACTIVE_20"
    assert row["economic_position_state"] == "RUNNER_ACTIVE_20"
    assert row["paper_position_accounting"] == runner_accounting
    assert row["economic_terminal"] is False
    assert data["observation_monitoring"] == []
    assert data["ui"]["open_position_count"] == 1

def test_web_cold_start_waits_once_for_coherent_cycle(monkeypatch):
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("committed",))
    checks = iter(({"coherent": False, "lagging": ["M21"]}, {"coherent": True}))
    monkeypatch.setattr(module, "_canonical_cycle_coherence_state", lambda: next(checks))
    sleeps = []
    monkeypatch.setattr(module.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(
        module, "_snapshot_with_transient_retry",
        lambda: {"ui": {"status": "FRESH"}, "marker": "completed"},
    )
    payload = module._snapshot_cached()
    assert payload["marker"] == "completed"
    assert sleeps == [0.25]
    assert module._SNAPSHOT_CACHE["value"] is payload


def test_web_cold_start_does_not_bypass_persistent_partial_cycle(monkeypatch):
    import pytest
    import spot_v4_web.app as module

    monkeypatch.setattr(module, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(module, "_producer_fingerprint", lambda: ("partial",))
    monkeypatch.setattr(module, "_canonical_cycle_coherence_state", lambda: {"coherent": False, "lagging": ["M21"]})
    monkeypatch.setattr(module.time, "sleep", lambda _: None)
    monkeypatch.setattr(
        module, "_snapshot_with_transient_retry",
        lambda: (_ for _ in ()).throw(AssertionError("partial artifact read forbidden")),
    )
    with pytest.raises(module.Unavailable, match=module.CANONICAL_CYCLE_IN_PROGRESS_REASON):
        module._snapshot_cached()
