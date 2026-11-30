import json
import requests
import allure
import pytest

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers
from tests.helpers.data_factory import generate_numeric_uid


def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def get_affiliate_user_count(session, api_base_url, headers) -> int:
    with allure.step("GET /user/affiliate (read userCount)"):
        resp = session.get(f"{api_base_url}/user/affiliate", headers=headers)
        allure.attach(resp.text, "Affiliate response", allure.attachment_type.JSON)

        assert resp.status_code == 200, (
            f"Affiliate endpoint failed: {resp.status_code} {resp.text}"
        )

        payload = (resp.json() or {}).get("payload") or {}
        user_count = payload.get("userCount")

        assert user_count is not None, f"userCount is missing in response: {resp.text}"
        return int(user_count)


@allure.title("Register user via affiliate code increases affiliate userCount by 1")
def test_register_via_affiliate_code_increases_usercount(api_base_url, user_pair, mfa_totp):
    """
    Test scenario:
    1. Login as affiliate (main) user
    2. Read affiliate statistics (userCount)
    3. Register a new user using affiliate code
    4. Read affiliate statistics again
    5. Verify that userCount increased by 1
    """
    main_headers = default_headers()
    reg_headers = default_headers()

    main_session = requests.Session()
    reg_session = requests.Session()

    # 1) Login as main user
    main_token = login_with_mfa(
        session=main_session,
        api_base_url=api_base_url,
        email=user_pair["main"]["email"],
        password=user_pair["main"]["password"],
        mfa_totp=mfa_totp,
        headers=main_headers,
    )
    assert main_headers.get("X-Token") == main_token

    # 2) userCount BEFORE
    with allure.step("Read affiliate userCount BEFORE registration"):
        before = get_affiliate_user_count(main_session, api_base_url, main_headers)
        allure.attach(str(before), "userCount BEFORE", allure.attachment_type.TEXT)

    # 3) Register new user with affiliate code
    uid = generate_numeric_uid(8)
    username = f"autotest{uid}"
    email = f"autotest+{uid}@example.com"
    reg_code = user_pair["main"]["code"]

    with allure.step("Register new user with affiliate code (separate session)"):
        payload = {
            "email": email,
            "username": username,
            "password": user_pair["main"]["password"],
            "code": reg_code,
        }

        resp = reg_session.post(
            f"{api_base_url}/user/register-v2",
            json=payload,
            headers=reg_headers,
        )

        safe_payload = dict(payload)
        safe_payload["password"] = "***"

        _attach_json("Registration payload (masked)", safe_payload)
        allure.attach(resp.text, "Registration response", allure.attachment_type.JSON)

        assert resp.status_code == 200, (
            f"Registration failed: {resp.status_code} {resp.text}"
        )

        body = resp.json()
        token = body.get("payload", {}).get("token")

        assert token, f"Registration token not found in response: {body}"
        assert isinstance(token, str)
        assert token.count(".") == 2

        reg_headers["X-Token"] = token

    # 4) userCount AFTER
    with allure.step("Read affiliate userCount AFTER registration"):
        after = get_affiliate_user_count(main_session, api_base_url, main_headers)
        allure.attach(str(after), "userCount AFTER", allure.attachment_type.TEXT)

    # 5) Assert increment
    with allure.step("Verify userCount increased by 1"):
        _attach_json(
            "userCount check",
            {"before": before, "after": after, "expected_after": before + 1},
        )

        assert after == before + 1, (
            f"userCount did not increase by 1. before={before}, after={after}"
        )