import requests
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

@allure.title("Verify user info update (MFA)")
def test_verify_user_info(api_base_url, user_pair, mfa_totp):
    """
    Test case: Verify user info update (MFA)
    Steps:
    1. Login with valid credentials + MFA
    2. Send PUT /user/save-userinfo with updated user data
    3. Validate updated user info in response
    """
    user = user_pair["main"]
    email = user["email"]
    password = user["password"]

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login (MFA)
    with allure.step("Login with valid credentials + MFA"):
        login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=email,
            password=password,
            mfa_totp=mfa_totp,
            headers=headers,
        )

    # Step 2: Update user info
    user_info_payload = {
        "data": {
            "postcode": "90067",
            "address": "10250 Street",
            "city": "Kyiv",
            "country": "Ukraine",
            "dob": "1999-09-08T21:00:00.000Z",
            "lastName": "Doe",
            "firstName": "John"
        }
    }

    with allure.step("Send PUT /user/save-userinfo"):
        response = session.put(f"{api_base_url}/user/save-userinfo", json=user_info_payload, headers=headers)

        allure.attach(json.dumps(user_info_payload), name="User info payload", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Save user info response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        payload = response.json()["payload"]

    # Step 3: Validate the updated data
    with allure.step("Validate updated user info in response"):
        expected_data = user_info_payload["data"]
        for key, value in expected_data.items():
            assert payload[key] == value, f"{key} does not match: expected {value}, got {payload.get(key)}"
