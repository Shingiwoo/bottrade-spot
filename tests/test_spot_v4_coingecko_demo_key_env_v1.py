from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_unified_bs_unit_loads_optional_secret_environment_file():
    text = (ROOT / "deploy" / "spot-v4-unified-bs-v1.service").read_text()
    assert "EnvironmentFile=-/etc/bottrade-spot/spot-v4-unified-bs.env" in text
    assert "COINGECKO_DEMO_API_KEY=" not in text


def test_coingecko_installer_is_secret_safe_and_verifies_demo_mode():
    text = (ROOT / "ops" / "install_spot_v4_coingecko_demo_key_v1.sh").read_text()
    assert 'read -r -s -p "CoinGecko Demo API key: "' in text
    assert "COINGECKO_DEMO_API_KEY=%s" in text
    assert "chmod 0600" in text
    assert "credential_mode" in text
    assert '"DEMO_KEY"' in text
    assert "FINAL_STATUS=PASS_COINGECKO_DEMO_KEY_INSTALLED" in text
