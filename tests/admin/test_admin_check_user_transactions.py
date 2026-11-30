# test_admin_check_user_transactions.py

import json
from datetime import datetime, timezone

import allure
import pytest

pytestmark = pytest.mark.smoke

def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _parse_iso_z(dt: str) -> datetime:
    # Example: "2026-01-29T18:01:08.510Z"
    if dt.endswith("Z"):
        dt = dt[:-1] + "+00:00"
    return datetime.fromisoformat(dt).astimezone(timezone.utc)


def _assert_tx_shape(tx: dict, expected_user_id: int):
    # Required keys
    required = [
        "id",
        "type",
        "actionId",
        "userId",
        "isDebit",
        "payload",
        "walletUnit",
        "amount",
        "balanceBefore",
        "balanceAfter",
        "createdAt",
    ]
    for k in required:
        assert k in tx, f"Transaction missing key '{k}': {tx}"

    assert isinstance(tx["id"], int), f"id should be int: {tx}"
    assert isinstance(tx["type"], str) and tx["type"], f"type should be non-empty str: {tx}"
    assert isinstance(tx["actionId"], str) and tx["actionId"], f"actionId should be non-empty str: {tx}"
    assert tx["userId"] == expected_user_id, f"userId mismatch: expected={expected_user_id}, got={tx['userId']}"
    assert isinstance(tx["isDebit"], bool), f"isDebit should be bool: {tx}"
    assert isinstance(tx["walletUnit"], str) and tx["walletUnit"], f"walletUnit should be non-empty str: {tx}"

    # These are strings in your example; keep it flexible but strict-ish
    for k in ["amount", "balanceBefore", "balanceAfter"]:
        assert isinstance(tx[k], str), f"{k} should be str: {tx}"

    # createdAt should parse
    _parse_iso_z(tx["createdAt"])


@allure.title("Admin user: check user transactions list and pagination")
def test_admin_check_user_transactions(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/transactions/{user_id}?page=1
    3) Validate response status, payload structure and transaction fields
    4) Validate transactions are sorted by createdAt DESC
    5) If next page exists → GET page=2 and validate pagination consistency

    Safety:
    - Read-only test (no data modification)
    - Pagination check is optional and does not affect user state
    """

    main_user = user_pair["main"]
    user_id = main_user["userId"]

    admin_session, headers = main_auth_session

    # 1) login as main user

    # 2) open user transactions page (page=1)
    with allure.step("GET /admin/transactions/<userId>?page=1"):
        url = f"{api_base_url}/admin/transactions/{user_id}?page=1"
        r = admin_session.get(url, headers=headers)

        allure.attach(r.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response", allure.attachment_type.JSON)

        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"

        body = r.json()
        _attach_json("transactions page=1 json", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

        assert "totalCount" in payload, f"Missing totalCount: {payload}"
        assert "data" in payload and isinstance(payload["data"], list), f"Missing data list: {payload}"
        assert "isThereNextPage" in payload and isinstance(
            payload["isThereNextPage"], bool
        ), f"Missing isThereNextPage bool: {payload}"

        # totalCount can be string or int depending on backend; accept both
        assert isinstance(payload["totalCount"], (str, int)), f"Unexpected totalCount type: {type(payload['totalCount'])}"

        data = payload["data"]
        assert len(data) > 0, "Expected at least 1 transaction on page=1"

    with allure.step("Validate transaction objects (sample)"):
        # Validate first N txs to keep test stable but meaningful
        sample = data[:10]
        for tx in sample:
            _assert_tx_shape(tx, expected_user_id=user_id)

    with allure.step("Validate createdAt ordering is non-increasing (best-effort)"):
        # Many APIs return newest first; if not, this will catch regressions.
        # Only check when we have enough entries.
        if len(data) >= 2:
            times = [_parse_iso_z(tx["createdAt"]) for tx in data[:20]]
            for i in range(len(times) - 1):
                assert times[i] >= times[i + 1], (
                    "Expected transactions sorted by createdAt desc (non-increasing). "
                    f"Index {i}: {times[i].isoformat()} < {times[i+1].isoformat()}"
                )

    # Optional: page=2 smoke check if API says there's a next page
    if body["payload"]["isThereNextPage"] is True:
        with allure.step("Optional: GET /admin/transactions/<userId>?page=2 (smoke)"):
            url2 = f"{api_base_url}/admin/transactions/{user_id}?page=2"
            r2 = admin_session.get(url2, headers=headers)

            allure.attach(r2.url, "Request URL (page=2)", allure.attachment_type.TEXT)
            allure.attach(r2.text, "Response (page=2)", allure.attachment_type.JSON)

            assert r2.status_code == 200, f"Expected 200 on page=2, got {r2.status_code}: {r2.text}"

            body2 = r2.json()
            _attach_json("transactions page=2 json", body2)

            payload2 = body2.get("payload", {})
            assert isinstance(payload2.get("data"), list), f"Missing data list on page=2: {body2}"
            assert len(payload2["data"]) > 0, "Expected some transactions on page=2 when isThereNextPage=True"

            # Basic sanity: first page and second page shouldn't start with the same transaction id
            first_id_p1 = body["payload"]["data"][0]["id"]
            first_id_p2 = payload2["data"][0]["id"]
            assert first_id_p1 != first_id_p2, "Page=1 and Page=2 start with same transaction id (pagination issue?)"
