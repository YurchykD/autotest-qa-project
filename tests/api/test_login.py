import requests
import allure
import json
import pytest

from tests.helpers.common import default_headers

@pytest.mark.smoke
@allure.title("Login with valid credentials + MFA (TOTP)")
def test_login_with_mfa(api_base_url, user_pair, mfa_totp):
    """
    Test case: Login with valid credentials + MFA (TOTP)
    Steps:
    1. Send POST /user/login-v2 with MFA code
    2. Check status 200
    3. Check payload contains token
    """
    user = user_pair["main"]

    payload = {
        "email": user["email"],
        "password": user["password"],
        "code": mfa_totp.now()
    }

    headers = default_headers()

    with allure.step("Send POST /user/login-v2 with MFA code"):
        response = requests.post(
            f"{api_base_url}/user/login-v2",
            json=payload,
            headers=headers
        )

        safe_payload = dict(payload)
        safe_payload["code"] = "***"

        allure.attach(
            json.dumps(safe_payload),
            name="Request payload (masked)",
            attachment_type=allure.attachment_type.JSON
        )
        allure.attach(
            response.text,
            name="Response body",
            attachment_type=allure.attachment_type.JSON
        )

        print("Status:", response.status_code)
        print("Body:", response.text)

    with allure.step("Check status 200"):
        assert response.status_code == 200

    with allure.step("Check payload contains token"):
        body = response.json()

        assert "payload" in body
        assert isinstance(body["payload"], dict)

        assert "token" in body["payload"]
        assert isinstance(body["payload"]["token"], str)
        assert len(body["payload"]["token"]) > 0

        token = body["payload"]["token"]
        assert token.count(".") == 2
