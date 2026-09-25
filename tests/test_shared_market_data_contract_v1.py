from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "ops" / "shared_market_data" / "shared_market_data_contract_v1.json"
VERIFY_PATH = ROOT / "ops" / "shared_market_data" / "verify_shared_market_data_v1.py"

SPEC = importlib.util.spec_from_file_location("shared_market_data_verify_tested", VERIFY_PATH)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def test_contract_freezes_shared_path_and_storage_guards():
    c = _contract()
    assert c["contract_id"] == "SHARED_MARKET_DATA_CONTRACT_V1"
    assert c["shared_root"] == "/mnt/bottrade-data"
    assert c["storage_guard"]["shared_dataset_budget_gib"] == 60
    assert c["storage_guard"]["minimum_filesystem_free_gib"] == 120
    assert c["storage_guard"]["fail_closed"] is True


def test_contract_is_read_shared_write_controlled():
    c = _contract()
    assert c["access_policy"]["producer_write_only"] is True
    assert c["access_policy"]["consumers_read_only"] is True
    assert c["reader_group"] == "bottrade-data"
    assert set(c["reader_accounts"]) == {
        "bottrade-dev",
        "bottrade-execute",
        "alpha-coin",
        "sentinelx",
    }


def test_manifest_contract_has_integrity_and_provenance_fields():
    c = _contract()
    fields = set(c["manifest_contract"]["required_fields"])
    required = {
        "source_url",
        "source_sha256",
        "source_checksum_verified",
        "row_count",
        "first_open_time",
        "last_open_time",
        "causal_usage",
        "provenance",
    }
    assert required <= fields


def test_usdt_d_is_not_required_or_inferred_by_storage_contract():
    c = _contract()
    assert c["market_source"]["usdt_d_required"] is False


def test_verifier_fails_closed_when_bootstrap_is_missing():
    c = _contract()
    with tempfile.TemporaryDirectory() as tmp:
        missing = Path(tmp) / "not-created"
        result = MOD.verify(c, missing)
    assert result["status"] == "BOOTSTRAP_REQUIRED"
    assert result["failures"] == ["SHARED_ROOT_MISSING"]
