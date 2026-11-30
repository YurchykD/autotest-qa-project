import requests
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers


@allure.title("Change user password and revert it back using session cookies (MFA)")
def test_change_password(api_base_url, user_pair, mfa_totp):
    """
    Test case: Change user password and revert it back using session cookies (MFA)
    Steps:
    1. Login with original password + MFA
    2. Change password to new one (MFA required)
    3. Login with new password + MFA to confirm change
    4. Revert password back to original (MFA required)
    """
    user = user_pair["main"]
    original_password = user["password"]
    email = user["email"]
    new_password = "Test_123456"

    session = requests.Session()
    headers = default_headers()

    # Step 1: Log in with original password + MFA
    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=email,
        password=original_password,
        mfa_totp=mfa_totp,
        headers=headers,
    )

    # Step 2: Change password to new one (needs mfaCode)
    with allure.step("Change password to new one (MFA)"):
        change_payload = {
            "currentPassword": original_password,
            "newPassword": new_password,
            "confirmedNewPassword": new_password,
            "mfaCode": mfa_totp.now()
        }
        response = session.put(f"{api_base_url}/user/password", json=change_payload, headers=headers)

        safe_change_payload = dict(change_payload)
        safe_change_payload["mfaCode"] = "***"
        allure.attach(json.dumps(safe_change_payload), name="Change password payload (masked)", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Change password response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        assert response.json()["payload"] is True

    # Step 3: Log in with new password + MFA (new session)
    with allure.step("Login with new password + MFA to confirm change"):
        new_session = requests.Session()
        new_headers = default_headers()
        new_token = login_with_mfa(
            session=new_session,
            api_base_url=api_base_url,
            email=email,
            password=new_password,
            mfa_totp=mfa_totp,
            headers=new_headers,
        )
        assert new_headers.get("X-Token") == new_token

    # Step 4: Revert password back to original (needs mfaCode)
    with allure.step("Revert password back to original (MFA)"):
        revert_payload = {
            "currentPassword": new_password,
            "newPassword": original_password,
            "confirmedNewPassword": original_password,
            "mfaCode": mfa_totp.now()
        }
        response = new_session.put(f"{api_base_url}/user/password", json=revert_payload, headers=new_headers)

        safe_revert_payload = dict(revert_payload)
        safe_revert_payload["mfaCode"] = "***"
        allure.attach(json.dumps(safe_revert_payload), name="Revert password payload (masked)", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Revert password response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        assert response.json()["payload"] is True
