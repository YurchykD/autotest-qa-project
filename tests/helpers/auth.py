import json
import allure


def login_with_mfa(session, api_base_url, email, password, mfa_totp, headers):
    payload = {
        "email": email,
        "password": password,
        "code": mfa_totp.now()
    }

    with allure.step("Login with MFA"):
        resp = session.post(
            f"{api_base_url}/user/login-v2",
            json=payload,
            headers=headers
        )

        safe = dict(payload)
        safe["password"] = "***"
        safe["code"] = "***"

        allure.attach(json.dumps(safe), "Login payload (masked)", allure.attachment_type.JSON)
        allure.attach(resp.text, "Login response", allure.attachment_type.JSON)

        assert resp.status_code == 200

        body = resp.json()
        token = body.get("payload", {}).get("token")

        assert token

        headers["X-Token"] = token

        return token


def get_mfa_code(mfa_totp):
    """Return current TOTP code"""
    return mfa_totp.now()