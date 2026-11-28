import requests

from app.services.kite import KiteConfigurationError, raise_kite_error


def test_kite_error_preserves_safe_api_message():
    response = requests.Response()
    response.status_code = 403
    response._content = b'{"status":"error","error_type":"PermissionException","message":"Insufficient permission."}'
    try:
        raise_kite_error(response, "Kite historical-data request failed")
    except KiteConfigurationError as exc:
        assert str(exc) == "Kite historical-data request failed: PermissionException: Insufficient permission."
    else:
        raise AssertionError("Expected KiteConfigurationError")
