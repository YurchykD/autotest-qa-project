# test_switch_fiat_currency.py

import json
import time
import requests
import allure
import pytest

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

REQUEST_DELAY_SECONDS = 1


def wait_between_requests() -> None:
    with allure.step(f"Wait {REQUEST_DELAY_SECONDS}s before next request"):
        time.sleep(REQUEST_DELAY_SECONDS)


@pytest.mark.smoke
def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def switch_currency(session: requests.Session, api_base_url: str, currency: str, headers: dict) -> dict:
    """
    PUT /user/currency
    Expected response: {"payload": {..., "currency": "<CURRENCY>", ...}}
    """
    payload = {"currency": currency}

    with allure.step(f"Switch currency to {currency}: PUT /user/currency"):
        resp = session.put(
            f"{api_base_url}/user/currency",
            json=payload,
            headers=headers,
        )

        _attach_json("Switch currency request", payload)
        allure.attach(
            resp.text,
            f"Switch currency response ({currency})",
            allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, (
            f"Switch currency failed ({currency}): "
            f"{resp.status_code} {resp.text}"
        )

        data = resp.json()
        assert isinstance(data, dict) and "payload" in data, (
            f"Unexpected response shape: {resp.text}"
        )
        assert isinstance(data["payload"], dict), (
            f"Unexpected payload type: {resp.text}"
        )

        return data["payload"]


@allure.title("Switch fiat currency (multiple) on main account")
@pytest.mark.parametrize(
    "currency",
    ["TRY", "JPY", "NZD", "INR", "EUR", "CAD", "NOK", "PLN", "KRW", "USD"],
)
def test_switch_fiat_currency(api_base_url, user_pair, mfa_totp, currency):
    """
    Steps:
      1) Login main account (MFA)
      2) Switch to currency (PUT /user/currency)
      3) Verify response payload.currency == requested currency
    """
    session = requests.Session()
    headers = default_headers()

    # 1) Login via shared helper
    wait_between_requests()
    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=user_pair["main"]["email"],
        password=user_pair["main"]["password"],
        mfa_totp=mfa_totp,
        headers=headers,
    )

    # 2) Switch currency
    wait_between_requests()
    payload = switch_currency(session, api_base_url, currency, headers)

    # 3) Verify
    with allure.step(f"Verify currency switched to {currency}"):
        actual = payload.get("currency")
        _attach_json(
            "Currency verification",
            {"expected": currency, "actual": actual},
        )

        assert actual == currency, (
            f"Currency not switched. Expected {currency}, got {actual}"
        )

        # Optional sanity checks
        assert payload.get("email") == user_pair["main"]["email"]
        assert payload.get("id") == user_pair["main"]["userId"]
