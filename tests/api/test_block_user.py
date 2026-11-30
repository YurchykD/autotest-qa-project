import requests
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers


@allure.title("Block and unblock a user, and verify status using session cookies (MFA)")
def test_block_user(api_base_url, user_pair, mfa_totp):
    """
    Test case: Block and unblock a user, and verify status using session cookies (MFA)
    Steps:
    1. Login with valid credentials + MFA
    2. Block target user
    3. Check that user is in blocked list
    4. Unblock target user
    5. Verify blocked users list is empty or user is removed
    """
    main_user = user_pair["main"]
    target_user = user_pair["target"]

    email = main_user["email"]
    password = main_user["password"]
    target_user_id = target_user["userId"]
    target_user_name = target_user["name"]

    session = requests.Session()
    headers = default_headers()

    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=email,
        password=password,
        mfa_totp=mfa_totp,
        headers=headers,
    )

    # 2) Block
    with allure.step(f"Block user '{target_user_name}'"):
        block_payload = {"userIdToBlocked": target_user_id}
        resp = session.post(
            f"{api_base_url}/user/block-user",
            json=block_payload,
            headers=headers,
        )

        allure.attach(
            json.dumps(block_payload, ensure_ascii=False, indent=2),
            name="Block payload",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            resp.text,
            name=f"Block response (status {resp.status_code})",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, f"Block failed: {resp.status_code} {resp.text}"

        block_response = (resp.json() or {}).get("payload")

        if isinstance(block_response, dict):
            if block_response.get("status") == "ALREADY_BLOCKED":
                pass
            else:
                assert block_response.get("blockedUserId") == target_user_id, (
                    f"Unexpected blockedUserId: {block_response}"
                )
        else:
            assert block_response is True, f"Unexpected payload: {block_response}"

    # 3) Check blocked list
    with allure.step("Check that user is in blocked list"):
        resp = session.get(f"{api_base_url}/user/blocked-users", headers=headers)

        allure.attach(
            resp.text,
            name=f"Blocked users response (status {resp.status_code})",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, f"Get blocked users failed: {resp.status_code} {resp.text}"
        blocked_users = (resp.json() or {}).get("payload") or []

        assert any(
            u.get("BlockedUser", {}).get("id") == target_user_id
            or u.get("BlockedUser", {}).get("name") == target_user_name
            for u in blocked_users
        ), f"User {target_user_name} not found in blocked list"

    # 4) Unblock
    with allure.step(f"Unblock user '{target_user_name}'"):
        unblock_payload = {"userIdToBlocked": target_user_id}
        resp = session.delete(
            f"{api_base_url}/user/unblock-user",
            json=unblock_payload,
            headers=headers,
        )

        allure.attach(
            json.dumps(unblock_payload, ensure_ascii=False, indent=2),
            name="Unblock payload",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            resp.text,
            name=f"Unblock response (status {resp.status_code})",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, f"Unblock failed: {resp.status_code} {resp.text}"

        unblocked = (resp.json() or {}).get("payload")

        if isinstance(unblocked, dict):
            assert unblocked.get("unblockedUserId") == target_user_id, (
                f"Unexpected unblocked payload: {unblocked}"
            )
        else:
            assert unblocked is True, f"Unexpected payload: {unblocked}"

    # 5) Verify removed
    with allure.step("Verify blocked users list is empty or user is removed"):
        resp = session.get(f"{api_base_url}/user/blocked-users", headers=headers)

        allure.attach(
            resp.text,
            name=f"Blocked users after unblock (status {resp.status_code})",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, f"Get blocked users after unblock failed: {resp.status_code} {resp.text}"
        blocked_users = (resp.json() or {}).get("payload") or []

        assert all(
            u.get("BlockedUser", {}).get("id") != target_user_id
            for u in blocked_users
        ), f"User {target_user_name} still present in blocked list"
