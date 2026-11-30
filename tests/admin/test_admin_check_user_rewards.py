# test_admin_check_user_rewards.py

import json
from datetime import datetime, timezone

import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _parse_iso_z(dt: str) -> datetime:
    if dt.endswith("Z"):
        dt = dt[:-1] + "+00:00"
    return datetime.fromisoformat(dt).astimezone(timezone.utc)


def _is_number_like(v) -> bool:
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        try:
            float(v)
            return True
        except Exception:
            return False
    return False


def _is_json_value(v) -> bool:
    return v is None or isinstance(v, (dict, list, str, int, float, bool))


def _assert_reward_shape(rw: dict, expected_user_id: int):
    required = [
        "id",
        "kind",
        "amount",
        "unit",
        "payload",
        "userCurrency",
        "userCurrencyAmount",
        "createdAt",
        "updatedAt",
        "userId",
        "User",
    ]
    for k in required:
        assert k in rw, f"Missing '{k}' in reward: {rw}"

    assert isinstance(rw["id"], int), f"id should be int: {rw}"
    assert isinstance(rw["kind"], str) and rw["kind"], f"kind invalid: {rw}"
    assert _is_number_like(rw["amount"]), f"amount should be number-like: {rw}"
    assert isinstance(rw["unit"], str) and rw["unit"], f"unit invalid: {rw}"
    assert _is_json_value(rw["payload"]), f"payload should be a JSON value: {rw}"

    assert isinstance(rw["userCurrency"], str) and rw["userCurrency"], f"userCurrency invalid: {rw}"
    assert _is_number_like(rw["userCurrencyAmount"]), f"userCurrencyAmount should be number-like: {rw}"

    assert rw["userId"] == expected_user_id, f"userId mismatch: {rw}"

    u = rw["User"]
    assert isinstance(u, dict) and "id" in u and "name" in u, f"User invalid: {rw}"
    assert u["id"] == expected_user_id, f"User.id mismatch: {rw}"
    assert isinstance(u["name"], str) and u["name"], f"User.name invalid: {rw}"

    _parse_iso_z(rw["createdAt"])
    _parse_iso_z(rw["updatedAt"])


@allure.title("Admin user: check claimed rewards page=1 payload and pagination metadata")
def test_admin_check_user_rewards(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/rewards-claimed?page=1&size=10
    3) Validate response status (200 or 304) and payload structure
    4) Validate rewards fields (page=1 sample)
    5) Validate pagination metadata (totalCount >= len(data))

    Safety:
    - Read-only test (GET only)
    - Pagination exists, but this test validates page=1 as a stable smoke check
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Login
    # 2) GET rewards-claimed page=1
    with allure.step("2) GET /admin/user/{user_id}/rewards-claimed?page=1&size=10"):
        url = f"{api_base_url}/admin/user/{user_id}/rewards-claimed"
        params = {"page": 1, "size": 10}

        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (rewards-claimed)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (rewards-claimed)", allure.attachment_type.JSON)

        # Your example shows 304 Not Modified; accept 200 or 304 to avoid flakes.
        assert r.status_code in (200, 304), f"Unexpected status: {r.status_code}, body={r.text}"

        body = r.json()
        _attach_json("rewards-claimed response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

    # 3) Validate structure
    with allure.step("3) Validate payload structure"):
        assert "data" in payload and isinstance(payload["data"], list), f"Missing data list: {payload}"
        assert "totalCount" in payload, f"Missing totalCount: {payload}"

        data = payload["data"]
        total_count = int(payload["totalCount"]) if isinstance(payload["totalCount"], (str, int)) else payload["totalCount"]
        assert isinstance(total_count, int) and total_count >= 0, f"totalCount invalid: {payload['totalCount']}"

        if total_count > 0:
            assert len(data) > 0, "totalCount > 0 but data is empty on page=1"

    # 4) Validate reward items (sample)
    with allure.step("4) Validate reward items (page=1 sample)"):
        for rw in data[:20]:
            _assert_reward_shape(rw, expected_user_id=user_id)

    # 5) Pagination metadata
    with allure.step("5) Validate pagination metadata (totalCount >= len(data))"):
        assert total_count >= len(data), f"totalCount ({total_count}) < len(data) ({len(data)})"
