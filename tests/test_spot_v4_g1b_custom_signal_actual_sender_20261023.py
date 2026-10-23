"""Never access Binance; no decision/lifecycle deviation."""
import json
from io import StringIO
from unittest.mock import patch
import pytest
import requests
from scripts import spot_v4_g1b_custom_signal_sender_receipt_v1 as telemetry


def test_single_original_get_headers_redacted_and_identical_response():
    result=requests.Response()
    result.status_code=200
    result._content=b'[[123]]'
    result.headers={"X-MBX-USED-WEIGHT-1M":"94","X-SECRET":"never log","X-MBX-USED-WEIGHT-10S":"3"}
    calls=[]
    def send(*a,**k):
        calls.append((a,k))
        return result
    output=StringIO()
    with patch.object(telemetry.requests,"get",side_effect=send),patch.object(telemetry.sys,"stderr",output):
        returned=telemetry.observed_klines_get(telemetry.ENDPOINT,params={"symbol":"PRIVATEUSDT","interval":"1m","limit":1000},timeout=15)
    assert returned is result
    assert len(calls)==1
    assert calls[0][1]["timeout"]==15
    doc=json.loads(output.getvalue().split(telemetry.MODEL+" ",1)[1])
    assert doc["used_weight_intervals"]=={"1m":94,"10s":3}
    assert doc["http_status"]==200 and doc["global_ip_admission_enabled"] is False
    for secret in ("PRIVATEUSDT","never log","123","api.binance.com"):
        assert secret not in output.getvalue()


@pytest.mark.parametrize("code,retry,expected",[(418,"10",10),(429,"45",45),(403,"BAD",None),(200,"30",None)])
def test_http_status_retry_metadata(code,retry,expected):
    result=requests.Response()
    result.status_code=code
    result.headers={"Retry-After":retry,"X-MBX-USED-WEIGHT-1M":"101"}
    m=telemetry.response_receipt(result)
    assert m["http_status"]==code
    assert m["retry_after_seconds"]==expected
    assert m["used_weight_intervals"]=={"1m":101}


def test_unreachable_preserves_error_and_single_attempt():
    original=requests.ConnectionError("unsafe internal url/key details")
    output=StringIO()
    with patch.object(telemetry.requests,"get",side_effect=original) as caller,patch.object(telemetry.sys,"stderr",output):
        with pytest.raises(requests.ConnectionError) as exc:
            telemetry.observed_klines_get(telemetry.ENDPOINT,params={"symbol":"HIDDEN"})
    assert exc.value is original
    assert caller.call_count==1
    assert "unsafe internal" not in output.getvalue()
    assert "HIDDEN" not in output.getvalue()
    assert '"outcome":"TRANSPORT_ERROR"' in output.getvalue()


def test_wrong_endpoint_denied_before_network():
    with patch.object(telemetry.requests,"get") as caller:
        with pytest.raises(ValueError):
            telemetry.observed_klines_get("https://api.binance.com/api/v3/order",params={})
    caller.assert_not_called()


def test_malformed_headers_fail_not_affect_market_payload():
    result=requests.Response()
    result.status_code=200
    result.headers={"X-MBX-USED-WEIGHT-1M":"not numeric","X-MBX-USED-WEIGHT-10S":"-5"}
    with patch.object(telemetry.requests,"get",return_value=result),patch.object(telemetry.sys,"stderr",StringIO()):
        assert telemetry.observed_klines_get(telemetry.ENDPOINT) is result
