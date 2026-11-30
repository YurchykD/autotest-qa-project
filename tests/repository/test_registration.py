import requests
import allure
import json

from tests.helpers.data_factory import generate_numeric_uid


@allure.title("Register a new user with dynamic valid details")
def test_register(api_base_url):
    """
    Test case: Register a new user with dynamic valid details
    Steps:
    1. Generate unique user data (username and email)
    2. Send POST /user/register with user credentials
    3. Check status 200
    4. Check payload = true
    """
    uid = generate_numeric_uid(8)  # 8 digits, numeric
    username = f"autotest{uid}"
    email = f"autotest+{uid}@example.com"

    with allure.step("Generated user data"):
        allure.attach(uid, name="Generated numeric uid", attachment_type=allure.attachment_type.TEXT)
        allure.attach(email, name="Registered Email", attachment_type=allure.attachment_type.TEXT)
        allure.attach(username, name="Registered Username", attachment_type=allure.attachment_type.TEXT)

    payload = {
        "username": username,
        "email": email,
        "password": f"Qa_{uid}_Pass!",
    }

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "pytest-autotests-bot/1.0",
    }

    with allure.step("Send POST /user/register"):
        response = requests.post(
            f"{api_base_url}/user/register",
            json=payload,
            headers=headers,
        )

        safe_payload = dict(payload)
        safe_payload["password"] = "***"

        allure.attach(
            json.dumps(safe_payload, ensure_ascii=False, indent=2),
            name="Request payload (masked)",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            response.text,
            name=f"Response body (status {response.status_code})",
            attachment_type=allure.attachment_type.JSON,
        )

    with allure.step("Check status 200"):
        assert response.status_code == 200, f"{response.status_code} {response.text}"

    with allure.step("Check payload = true"):
        assert response.json() == {"payload": True}, f"Unexpected response: {response.text}"
