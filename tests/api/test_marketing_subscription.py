import requests
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

@allure.title("Marketing subscription: unsubscribe and subscribe back")
def test_marketing_subscription(api_base_url, user_pair, mfa_totp):
    """
    Test case: Marketing email subscription flow
    Preconditions:
    - User may be either subscribed or unsubscribed

    Steps:
    1. Login as main user
    2. Check current marketing subscription state
    3. If user is subscribed → unsubscribe
    4. Verify user is unsubscribed
    5. Subscribe back
    6. Verify user is subscribed again
    """
    user = user_pair["main"]
    email = user["email"]
    password = user["password"]

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login
    with allure.step("Login as main user"):
        login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=email,
            password=password,
            mfa_totp=mfa_totp,
            headers=headers,
        )

    # Step 2: Check current subscription state
    with allure.step("Check current marketing subscription state"):
        response = session.get(
            f"{api_base_url}/user/unsubscriptions",
            headers=headers
        )

        allure.attach(
            response.text,
            name="Unsubscriptions response",
            attachment_type=allure.attachment_type.JSON
        )

        assert response.status_code == 200

        unsubscriptions = response.json()["payload"]
        is_subscribed = len(unsubscriptions) == 0

        allure.attach(
            json.dumps({
                "is_subscribed": is_subscribed,
                "unsubscriptions": unsubscriptions
            }),
            name="Current subscription state",
            attachment_type=allure.attachment_type.JSON
        )

    # Step 3: Unsubscribe (only if currently subscribed)
    if is_subscribed:
        with allure.step("Unsubscribe from marketing emails"):
            unsubscribe_payload = {
                "isUnsubscribe": True,
                "reason": "It's not you, it's me"
            }

            response = session.put(
                f"{api_base_url}/user/update-subscribe-email",
                json=unsubscribe_payload,
                headers=headers
            )

            allure.attach(
                json.dumps(unsubscribe_payload),
                name="Unsubscribe payload",
                attachment_type=allure.attachment_type.JSON
            )
            allure.attach(
                response.text,
                name="Unsubscribe response",
                attachment_type=allure.attachment_type.JSON
            )

            assert response.status_code == 200
            assert response.json()["payload"] is True

    # Step 4: Verify user is unsubscribed
    with allure.step("Verify user is unsubscribed"):
        response = session.get(
            f"{api_base_url}/user/unsubscriptions",
            headers=headers
        )

        allure.attach(
            response.text,
            name="Unsubscriptions after unsubscribe",
            attachment_type=allure.attachment_type.JSON
        )

        assert response.status_code == 200
        assert len(response.json()["payload"]) > 0, (
            "User is still subscribed, expected unsubscribed"
        )

    # Step 5: Subscribe back
    with allure.step("Subscribe back to marketing emails"):
        subscribe_payload = {
            "isUnsubscribe": False,
            "reason": "spam"
        }

        response = session.put(
            f"{api_base_url}/user/update-subscribe-email",
            json=subscribe_payload,
            headers=headers
        )

        allure.attach(
            json.dumps(subscribe_payload),
            name="Subscribe payload",
            attachment_type=allure.attachment_type.JSON
        )
        allure.attach(
            response.text,
            name="Subscribe response",
            attachment_type=allure.attachment_type.JSON
        )

        assert response.status_code == 200
        assert response.json()["payload"] is True

    # Step 6: Verify user is subscribed again
    with allure.step("Verify user is subscribed again"):
        response = session.get(
            f"{api_base_url}/user/unsubscriptions",
            headers=headers
        )

        allure.attach(
            response.text,
            name="Unsubscriptions after subscribe",
            attachment_type=allure.attachment_type.JSON
        )

        assert response.status_code == 200
        assert response.json()["payload"] == [], (
            "User is still unsubscribed after subscribe"
        )
