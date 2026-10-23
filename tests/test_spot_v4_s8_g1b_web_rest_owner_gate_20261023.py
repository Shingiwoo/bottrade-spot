"""Four focused security checks; no live Binance REST or governor bootstrap."""
import copy

import pytest

from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, OWNERS, REQUIRED_INVENTORY_OWNERS, trusted_policy,
)
from test_spot_v4_s8_real_ip_governor_core_20261023 import example_policy, gov, INFO, HEAD, T, params, req


def test_web_rest_is_mandatory_but_not_an_unrestricted_root_peer():
    p = example_policy()
    assert trusted_policy(p)
    assert "WEB_REST" in REQUIRED_INVENTORY_OWNERS
    assert 0 not in OWNERS


def test_pre_web_three_owner_attestation_rejected():
    p = example_policy()
    del p["release_sha_by_owner"]["WEB_REST"]
    del p["owner_cap_percent"]["WEB_REST"]
    del p["web_rest_egress"]
    assert not trusted_policy(p)


@pytest.mark.parametrize("delta",[
    {"web_rest_egress":{"service":"fresh-rotation-web.service","process_uid":0,
                        "public_rest_api_covered":True,
                        "shared_ip_admission_enforced":False}},
    {"web_rest_egress":{"service":"fresh-rotation-web.service","process_uid":978,
                        "public_rest_api_covered":True,
                        "shared_ip_admission_enforced":True}},
])
def test_web_rest_cannot_claim_covered_without_verified_owner_metadata(delta):
    p = example_policy()
    p.update(delta)
    assert not trusted_policy(p)
