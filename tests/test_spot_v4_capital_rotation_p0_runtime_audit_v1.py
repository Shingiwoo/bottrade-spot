from __future__ import annotations

from datetime import UTC, datetime
import json

from scripts.spot_v4_capital_rotation_p0_runtime_audit_v1 import audit

NOW = datetime(2026, 10, 21, 4, 50, 0, tzinfo=UTC)


def _write(root, rel, obj):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def _fixtures(root, *, projected=False, missing_context=False):
    _write(root, "research/spot_v4_capital_rotation_v1/latest.json", {
        "model": "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1",
        "schema_version": "1.0.0",
        "evaluated_at": NOW.isoformat(),
        "source": {"memory_snapshot_at": "2026-10-05T23:59:59Z"},
        "authority": {"decision_authority": "NONE"},
        "sectors": [{"sector_id": "AI"}],
        "candidates": [
            {"symbol": "AAAUSDT", "live_context": {
                "live_rs_score": 75.0 if projected else None,
                "rank_velocity_score": 65.0,
                "room_score": None,
            }},
        ],
    })
    _write(root, "research/spot_v4_capital_rotation_v1/live_context.json", {
        "schema_version": "1.0.0", "rows": {},
    })
    if not missing_context:
        _write(root, "research/spot_v4_unified_market_context_v1/latest.json", {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "schema_version": "1.7.0",
            "contexts": [{
                "symbol": "AAAUSDT",
                "observed_at": "2026-10-21T04:49:30Z",
                "market_data_as_of": "2026-10-21T04:49:30Z",
                "causal_boundary_verified": True,
                "relative_strength": {"coin_vs_btc_1h_pct_points": 2.2},
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-21T04:44:59Z",
                    "btc_closed_bar_cutoff_at": "2026-10-21T04:44:59Z",
                },
            }],
        })


def test_audit_identifies_valid_upstream_not_projected(tmp_path):
    _fixtures(tmp_path)
    report = audit(tmp_path, now=NOW)
    assert report["status"] == "BLOCKED"
    assert report["rs_join"]["causal_valid_upstream_symbols"] == 1
    assert report["rs_join"]["valid_upstream_not_projected_count"] == 1
    assert report["evidence"]["non_null_counts"]["live_rs_score"] == 0
    assert report["evidence"]["coverage_pct"]["room_score"] == 0.0
    assert "VALID_UPSTREAM_RS_NOT_PROJECTED" in {
        issue["code"] for issue in report["issues"]
    }
    assert report["runtime"]["memory_snapshot_age_days"] > 15


def test_audit_does_not_claim_missing_rs_when_already_projected(tmp_path):
    _fixtures(tmp_path, projected=True)
    report = audit(tmp_path, now=NOW)
    assert report["rs_join"]["valid_upstream_not_projected_count"] == 0
    assert report["status"] == "REVIEW"  # old schema and old memory remain


def test_audit_missing_upstream_fails_closed(tmp_path):
    _fixtures(tmp_path, missing_context=True)
    report = audit(tmp_path, now=NOW)
    assert report["status"] == "BLOCKED"
    assert "UNIFIED_MARKET_CONTEXT_MISSING" in {
        issue["code"] for issue in report["issues"]
    }


def test_stale_upstream_rs_is_not_counted_as_current(tmp_path):
    _fixtures(tmp_path)
    report = audit(tmp_path, now=datetime(2026, 10, 22, tzinfo=UTC))
    assert report["rs_join"]["causal_valid_upstream_symbols"] == 0
    assert report["rs_join"]["valid_upstream_not_projected_count"] == 0
    assert report["rs_join"]["status_counts"]["STALE_REJECTED"] == 1


def test_read_only_and_no_trading_authority(tmp_path):
    _fixtures(tmp_path)
    before = (tmp_path / "research/spot_v4_capital_rotation_v1/latest.json").read_bytes()
    report = audit(tmp_path, now=NOW)
    after = (tmp_path / "research/spot_v4_capital_rotation_v1/latest.json").read_bytes()
    assert before == after
    assert report["decision_authority"] == "NONE"
    assert report["mode"] == "READ_ONLY"


def test_unrelated_umc_symbol_does_not_create_false_blocker(tmp_path):
    _fixtures(tmp_path, projected=True)
    upstream = tmp_path / "research/spot_v4_unified_market_context_v1/latest.json"
    payload = json.loads(upstream.read_text(encoding="utf-8"))
    extra = dict(payload["contexts"][0])
    extra["symbol"] = "OUTSIDEUSDT"
    payload["contexts"].append(extra)
    upstream.write_text(json.dumps(payload), encoding="utf-8")
    report = audit(tmp_path, now=NOW)
    assert report["rs_join"]["causal_valid_upstream_symbols"] == 2
    assert report["rs_join"]["causal_valid_candidate_overlap"] == 1
    assert report["rs_join"]["valid_upstream_not_projected_count"] == 0


def test_detect_legacy_producer_missing_umc_wiring(tmp_path):
    _fixtures(tmp_path)
    p = tmp_path / "app/scripts/spot_v4_capital_rotation_shadow_v1.py"
    p.parent.mkdir(parents=True)
    p.write_text("def f():\n    build_live_context(unified_sonar={})\n", encoding="utf-8")
    report = audit(tmp_path, now=NOW)
    assert report["active_producer"]["status"] == "LEGACY_NO_UMC_WIRING"
    assert len(report["active_producer"]["sha256"]) == 64
    assert "ACTIVE_PRODUCER_MISSING_UMC_WIRING" in {
        x["code"] for x in report["issues"]
    }


def test_detect_source_producer_with_umc_wiring(tmp_path):
    _fixtures(tmp_path, projected=True)
    p = tmp_path / "app/scripts/spot_v4_capital_rotation_shadow_v1.py"
    p.parent.mkdir(parents=True)
    p.write_text(
        "def f():\n"
        "    build_live_context(unified_sonar={}, unified_market_context={})\n",
        encoding="utf-8",
    )
    report = audit(tmp_path, now=NOW)
    assert report["active_producer"]["status"] == "CAUSAL_UMC_WIRED"
    assert "ACTIVE_PRODUCER_MISSING_UMC_WIRING" not in {
        x["code"] for x in report["issues"]
    }


def test_unavailable_source_producer_does_not_falsely_claim_legacy(tmp_path):
    _fixtures(tmp_path)
    report = audit(tmp_path, now=NOW)
    assert report["active_producer"]["status"] == "UNREADABLE_OR_MISSING"
    assert "ACTIVE_PRODUCER_MISSING_UMC_WIRING" not in {
        x["code"] for x in report["issues"]
    }
