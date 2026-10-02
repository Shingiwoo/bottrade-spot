from pathlib import Path\nfrom datetime import UTC, datetime

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    CredentialConfigurationError,
    build_config_only_snapshot,
    credential_status,
    evaluate_permission_payload,
    load_credentials_from_env,
    verify_live_permission_contract,
)


def safe_permissions(**overrides):
    p = {
        "ipRestrict": True,
        "enableReading": True,
        "enableWithdrawals": False,
        "enableInternalTransfer": False,
        "enableMargin": False,
        "enableFutures": False,
        "permitsUniversalTransfer": False,
        "enableVanillaOptions": False,
        "enableFixApiTrade": False,
        "enableFixReadOnly": True,
        "enableSpotAndMarginTrading": False,
        "enablePortfolioMarginTrading": False,
    }
    p.update(overrides)
    return p


def test_strict_read_only_permission_contract_passes_safe_payload():
    out = evaluate_permission_payload(safe_permissions())
    assert out["accepted"] is True
    assert out["status"] == "PASS_STRICT_READ_ONLY_PERMISSION_CONTRACT"
    assert out["order_create"] == "FORBIDDEN"
    assert out["transfer"] == "FORBIDDEN"


def test_trade_permission_fails_closed():
    out = evaluate_permission_payload(
        safe_permissions(enableSpotAndMarginTrading=True)
    )
    assert out["accepted"] is False
    assert (
        "FORBIDDEN_PERMISSION_ENABLED:enableSpotAndMarginTrading"
        in out["failures"]
    )


def test_unknown_future_true_permission_fails_closed():
    p = safe_permissions()
    p["enableFutureMagicTransfer"] = True
    out = evaluate_permission_payload(p)
    assert out["accepted"] is False
    assert (
        "UNKNOWN_TRUE_PERMISSION:enableFutureMagicTransfer"
        in out["failures"]
    )


def test_missing_permission_field_fails_closed():
    p = safe_permissions()
    p.pop("enableWithdrawals")
    out = evaluate_permission_payload(p)
    assert out["accepted"] is False
    assert "MISSING_PERMISSION_FIELD:enableWithdrawals" in out["failures"]


def test_ip_restriction_is_warning_not_permission_failure():
    out = evaluate_permission_payload(safe_permissions(ipRestrict=False))
    assert out["accepted"] is True
    assert "IP_RESTRICTION_NOT_ENABLED" in out["warnings"]


def test_credentials_are_never_exposed_in_config_snapshot():
    env = {
        "BINANCE_ACCOUNT_INTELLIGENCE_API_KEY": "api-key-secret-ish",
        "BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY": "super-secret",
    }
    out = build_config_only_snapshot(
        env,
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    text = str(out)
    assert "api-key-secret-ish" not in text
    assert "super-secret" not in text
    assert out["credential_contract"]["credential_pair_complete"] is True
    assert out["credential_contract"]["secret_value_exposed"] is False


def test_partial_credential_configuration_is_rejected():
    try:
        load_credentials_from_env({
            "BINANCE_ACCOUNT_INTELLIGENCE_API_KEY": "only-key",
        })
    except CredentialConfigurationError as exc:
        assert str(exc) == "PARTIAL_CREDENTIAL_CONFIGURATION"
    else:
        raise AssertionError("partial credential config should fail")


class FakeClient:
    def __init__(self, payload):
        self.payload = payload

    def get_api_restrictions(self):
        return self.payload


def test_live_verifier_uses_permission_payload_only():
    creds = AccountIntelligenceCredentials("api", "secret")
    out = verify_live_permission_contract(
        creds,
        client=FakeClient(safe_permissions()),
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["status"] == "PASS_A1_READ_ONLY_CONNECTION"
    assert out["permission_contract"]["accepted"] is True
    rendered = str(out)
    assert "'secret'" not in rendered
    assert "'api'" not in rendered
    assert out["credential_contract"]["secret_value_exposed"] is False


def test_installer_uses_canonical_binance_secret_zone():
    installer = (
        Path(__file__).resolve().parents[1]
        / "ops"
        / "install_spot_v4_binance_account_intelligence_key_v1.sh"
    ).read_text(encoding="utf-8")
    assert 'ENV_DIR="/data/binance"' in installer
    assert 'ENV_FILE="${ENV_DIR}/account-intelligence.env"' in installer
    assert "/etc/bottrade-spot" not in installer
    assert "install -d -o root -g root" not in installer
