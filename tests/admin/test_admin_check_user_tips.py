# test_admin_check_user_tips.py

import json
from datetime import datetime, timedelta, timezone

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


def _assert_tip_shape(t: dict):
    required = [
        "id",
        "amount",
        "unit",
        "type",
        "userCurrency",
        "userCurrencyAmount",
        "createdAt",
        "updatedAt",
        "from",
        "to",
        "FromUser",
        "ToUser",
    ]
    for k in required:
        assert k in t, f"Missing '{k}' in tip: {t}"

    assert isinstance(t["id"], int), f"id should be int: {t}"
    assert _is_number_like(t["amount"]), f"amount should be number-like: {t}"
    assert isinstance(t["unit"], str) and t["unit"], f"unit invalid: {t}"
    assert isinstance(t["type"], str) and t["type"], f"type invalid: {t}"
    assert isinstance(t["userCurrency"], str) and t["userCurrency"], f"userCurrency invalid: {t}"
    assert _is_number_like(t["userCurrencyAmount"]), f"userCurrencyAmount should be number-like: {t}"

    assert isinstance(t["from"], int), f"from should be int: {t}"
    assert isinstance(t["to"], int), f"to should be int: {t}"

    fu = t["FromUser"]
    tu = t["ToUser"]
    assert isinstance(fu, dict) and "id" in fu and "name" in fu, f"FromUser invalid: {t}"
    assert isinstance(tu, dict) and "id" in tu and "name" in tu, f"ToUser invalid: {t}"
    assert isinstance(fu["id"], int) and isinstance(fu["name"], str), f"FromUser fields invalid: {t}"
    assert isinstance(tu["id"], int) and isinstance(tu["name"], str), f"ToUser fields invalid: {t}"

    _parse_iso_z(t["createdAt"])
    _parse_iso_z(t["updatedAt"])


@allure.title("Admin user: check tips history page=1 (date range) and pagination metadata")
def test_admin_check_user_tips(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) Build date range (fromDate = now-2 years, toDate = now)
    3) GET /admin/user/{user_id}/tips?fromDate=...&toDate=...&page=1&size=10
    4) Validate response status, payload structure and tips fields (page=1 only)
    5) Validate totalCount is present and >= len(data)
    6) Validate tips are sorted by createdAt DESC (page=1, best-effort)

    Safety:
    - Read-only test (GET only)
    - Pagination exists, but this test validates page=1 as a stable smoke check
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Login
    # 2) Build date range
    with allure.step("2) Build date range for tips query"):
        now = datetime.now(timezone.utc)
        from_dt = now - timedelta(days=365 * 2)

        # API expects ISO with Z (as in your example)
        from_date = from_dt.isoformat().replace("+00:00", "Z")
        to_date = now.isoformat().replace("+00:00", "Z")

        allure.attach(from_date, "fromDate", allure.attachment_type.TEXT)
        allure.attach(to_date, "toDate", allure.attachment_type.TEXT)

    # 3) GET tips page=1
    with allure.step("3) GET /admin/user/{user_id}/tips (page=1, size=10)"):
        url = f"{api_base_url}/admin/user/{user_id}/tips"
        params = {"fromDate": from_date, "toDate": to_date, "page": 1, "size": 10}

        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (tips)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (tips)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text

        body = r.json()
        _attach_json("tips response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

    # 4) Validate structure and fields
    with allure.step("4) Validate payload structure and tips fields (page=1)"):
        assert "data" in payload and isinstance(payload["data"], list), f"Missing data list: {payload}"
        assert "totalCount" in payload, f"Missing totalCount: {payload}"

        tips = payload["data"]
        total_count = int(payload["totalCount"]) if isinstance(payload["totalCount"], (str, int)) else payload["totalCount"]
        assert isinstance(total_count, int) and total_count >= 0, f"totalCount invalid: {payload['totalCount']}"

        # If totalCount > 0, page=1 should usually contain some items
        if total_count > 0:
            assert len(tips) > 0, "totalCount > 0 but data is empty on page=1"

        for t in tips[:20]:
            _assert_tip_shape(t)

    # 5) Validate pagination metadata
    with allure.step("5) Validate pagination metadata (totalCount >= len(data))"):
        assert total_count >= len(tips), f"totalCount ({total_count}) < len(data) ({len(tips)})"

    # 6) Sorting check (best-effort)
    with allure.step("6) Validate createdAt DESC ordering (page=1, best-effort)"):
        if len(tips) >= 2:
            times = [_parse_iso_z(t["createdAt"]) for t in tips]
            for i in range(len(times) - 1):
                assert times[i] >= times[i + 1], "Tips page=1 not sorted DESC by createdAt"
