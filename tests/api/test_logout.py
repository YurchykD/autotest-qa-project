import pytest
import requests
import allure
import json
from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

@pytest.mark.smoke
@allure.title("Logout after successful login (MFA)")
def test_logout(api_base_url, user_pair, mfa_totp):
    """
    Test case: Logout after successful login (MFA)
    Steps:
    1. Login with valid credentials + MFA
    2. Send POST /user/logout
    3. Check status 200 on logout
    4. Check payload = 'Logged out'
    """
    user = user_pair["main"]

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login with MFA
    with allure.step("Login with valid credentials + MFA"):
        token = login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=user["email"],
            password=user["password"],
            mfa_totp=mfa_totp,
            headers=headers,
        )
        assert headers.get("X-Token") == token

    # Step 2: Logout using session cookies
    with allure.step("Send POST /user/logout"):
        logout_response = session.post(
            f"{api_base_url}/user/logout",
            headers=headers,
        )

        allure.attach(
            logout_response.text,
            name="Logout response",
            attachment_type=allure.attachment_type.JSON
        )

    # Step 3: Verify logout response
    with allure.step("Check status 200 on logout"):
        assert logout_response.status_code == 200

    with allure.step("Check payload = 'Logged out'"):
        assert logout_response.json() == {"payload": "Logged out"}
