import pytest

from research import spot_v4_parent_repair_exposure_audit_v1 as m


def test_audit_cohort_and_strata_are_frozen():
    assert len(m.FROZEN_AUDIT_SYMBOLS) == 48
    assert len(set(m.FROZEN_AUDIT_SYMBOLS)) == 48
    assert sum(int(x["sample"]) for x in m.STRATA.values()) == 48
    assert sum(int(x["population"]) for x in m.STRATA.values()) == 102


def test_outcome_metrics_are_explicitly_forbidden():
    for key in ("TP1_first", "SL_first", "MFE_24h", "MAE_24h", "first_event"):
        assert key in m.FORBIDDEN_OUTPUT_KEYS


def test_outcome_blind_guard_rejects_forbidden_payload():
    with pytest.raises(RuntimeError):
        m._assert_outcome_blind({"rows": [{"MFE_24h": 10.0}]})


def test_window_strata_contract():
    assert m._stratum(9.999) is None
    assert m._stratum(10) == "10_60"
    assert m._stratum(60) == "10_60"
    assert m._stratum(60.001) == "60_360"
    assert m._stratum(360.001) == "360_720"
    assert m._stratum(720.001) == "GT720"


def test_full_parent_repair_requires_complete_alignment():
    full = {
        "four_hour_formally_repaired": True,
        "setup_ready": True,
        "entry_ready": True,
        "execution_ready": True,
        "timeframes": {"12h": {"available": True, "adverse": True}},
    }
    assert m._full_parent_repair(full) is True
    incomplete = dict(full, setup_ready=False)
    assert m._full_parent_repair(incomplete) is False
