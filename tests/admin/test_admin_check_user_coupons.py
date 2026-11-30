# test_admin_check_user_coupons.py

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


def _assert_coupon_shape(c: dict, expected_user_id: int):
    required = [
        "id",
        "amount",
        "code",
        "unit",
        "ip",
        "userCurrency",
        "userCurrencyAmount",
        "createdAt",
        "updatedAt",
        "userId",
        "User",
    ]
    for k in required:
        assert k in c, f"Missing '{k}' in coupon: {c}"

    assert isinstance(c["id"], int), f"id should be int: {c}"
    assert _is_number_like(c["amount"]), f"amount should be number-like: {c}"
    assert isinstance(c["code"], str) and c["code"], f"code invalid: {c}"
    assert isinstance(c["unit"], str) and c["unit"], f"unit invalid: {c}"
    assert c["ip"] is None or isinstance(c["ip"], str), f"ip invalid: {c}"
    assert isinstance(c["userCurrency"], str) and c["userCurrency"], f"userCurrency invalid: {c}"
    assert _is_number_like(c["userCurrencyAmount"]), f"userCurrencyAmount should be number-like: {c}"

    assert c["userId"] == expected_user_id, f"userId mismatch: {c}"

    u = c["User"]
    assert isinstance(u, dict) and "id" in u and "name" in u, f"User invalid: {c}"
    assert u["id"] == expected_user_id, f"User.id mismatch: {c}"
    assert isinstance(u["name"], str) and u["name"], f"User.name invalid: {c}"

    _parse_iso_z(c["createdAt"])
    _parse_iso_z(c["updatedAt"])


@allure.title("Admin user: check redeemed coupons page=1 payload and pagination metadata")
def test_admin_check_user_coupons(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/coupons-redeemed?page=1&size=10
    3) Validate response status (200 or 304) and payload structure
    4) Validate coupon fields (page=1 sample)
    5) Validate pagination metadata (totalCount >= len(data))

    Safety:
    - Read-only test (GET only)
    - Pagination exists, but this test validates page=1 as a stable smoke check
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Login
    # 2) GET coupons redeemed page=1
    with allure.step("2) GET /admin/user/{user_id}/coupons-redeemed?page=1&size=10"):
        url = f"{api_base_url}/admin/user/{user_id}/coupons-redeemed"
        params = {"page": 1, "size": 10}

        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (coupons-redeemed)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (coupons-redeemed)", allure.attachment_type.JSON)

        # Your example shows 304 Not Modified; in practice we should accept 200 or 304.
        assert r.status_code in (200, 304), f"Unexpected status: {r.status_code}, body={r.text}"

        body = r.json()
        _attach_json("coupons-redeemed response", body)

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

    # 4) Validate coupon items (sample)
    with allure.step("4) Validate coupon items (page=1 sample)"):
        for c in data[:20]:
            _assert_coupon_shape(c, expected_user_id=user_id)

    # 5) Pagination metadata
    with allure.step("5) Validate pagination metadata (totalCount >= len(data))"):
        assert total_count >= len(data), f"totalCount ({total_count}) < len(data) ({len(data)})"
