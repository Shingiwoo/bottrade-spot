from pathlib import Path
ROOT=Path(__file__).parents[1]
CONF=(ROOT/'ops/systemd/development/zzzz-dev-public-market-data-only-20261024.conf').read_text()
def test_dev_mode_explicit():
 assert 'NONPRODUCTION RECOVERY' in CONF
 assert 'SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct' in CONF
 assert 'PrivateNetwork=no' in CONF
 assert 'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6' in CONF
 assert 'IPAddressDeny=\n' in CONF
 assert 'ExecStart=' not in CONF
def test_public_only_source():
 s=(ROOT/'screener_v33/spot_v4/s8_market_only_egress_contract_v1.py').read_text()
 assert 'data-api.binance.vision' in s and '/api/v3/klines' in s
def test_no_signed_orders_added_by_recovery():
 assert '/api/v3/order' not in CONF
 assert 'BINANCE_API_KEY' not in CONF
 assert 'BINANCE_API_SECRET' not in CONF
