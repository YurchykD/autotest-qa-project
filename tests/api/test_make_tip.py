import requests
import time
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

AMOUNT = 1
WALLET_UNIT = "TRX_DOLLAR"
TIP_TYPE = "marketing"


def wait_for_received_tip(session, headers, expected_from, expected_to, amount, tip_type, wallet_unit, base_url, max_wait=60):
    for _ in range(max_wait):
        res = session.get(f"{base_url}/user/tips?page=1&size=10", headers=headers)
        tips = res.json().get("payload", {}).get("data", [])
        for tip in tips:
            if (
                tip["amount"] == amount and
                tip["unit"] == wallet_unit and
                tip["type"] == tip_type and
                tip["FromUser"]["name"] == expected_from and
                tip["ToUser"]["name"] == expected_to
            ):
                return tip
        time.sleep(1)
    raise TimeoutError("Tip not found on receiver account")


@allure.title("Send tip from one user to another and verify reception (MFA)")
def test_make_tip(api_base_url, user_pair, mfa_totp):
    """
    Test case: Send tip from one user to another and verify reception (MFA)
    Steps:
    1. Login as sender with MFA
    2. Send tip to another user (MFA required)
    3. Login as receiver with MFA
    4. Verify that tip was received
    """
    sender = user_pair["main"]
    receiver = user_pair["target"]
    sender_session = requests.Session()
    receiver_session = requests.Session()
    sender_headers = default_headers()
    receiver_headers = default_headers()

    # Step 1: Login as sender (MFA)
    with allure.step("Login as sender with MFA"):
        login_with_mfa(
            session=sender_session,
            api_base_url=api_base_url,
            email=sender["email"],
            password=sender["password"],
            mfa_totp=mfa_totp,
            headers=sender_headers,
        )

    # Step 2: Send tip (MFA required)
    with allure.step("Send tip to another user (MFA)"):
        payload = {
            "username": receiver["name"],
            "amount": AMOUNT,
            "walletUnit": WALLET_UNIT,
            "mfaCode": mfa_totp.now(),
            "type": TIP_TYPE
        }

        res = sender_session.post(
            f"{api_base_url}/user/gift",
            json=payload,
            headers=sender_headers,
        )

        safe_payload = dict(payload)
        safe_payload["mfaCode"] = "***"

        allure.attach(json.dumps(safe_payload), "Gift payload (masked)", allure.attachment_type.JSON)
        allure.attach(res.text, "Gift response", allure.attachment_type.JSON)

        assert res.status_code == 200
        assert res.json().get("payload") is True

    # Step 3: Login as receiver (MFA)
    with allure.step("Login as receiver with MFA"):
        login_with_mfa(
            session=receiver_session,
            api_base_url=api_base_url,
            email=receiver["email"],
            password=receiver["password"],
            mfa_totp=mfa_totp,
            headers=receiver_headers,
        )

    # Step 4: Wait for and verify the tip
    with allure.step("Verify that tip was received"):
        received_tip = wait_for_received_tip(
            session=receiver_session,
            headers=receiver_headers,
            expected_from=sender["name"],
            expected_to=receiver["name"],
            amount=AMOUNT,
            tip_type=TIP_TYPE,
            wallet_unit=WALLET_UNIT,
            base_url=api_base_url
        )
        allure.attach(json.dumps(received_tip), "Received tip info", allure.attachment_type.JSON)
