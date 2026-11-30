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


def _assert_withdrawal_shape(w: dict, expected_user_id: int):
    required = [
        "id",
        "value",
        "dollar",
        "status",
        "subStatus",
        "crypto",
        "address",
        "transactionId",
        "txHash",
        "network",
        "userCurrency",
        "userCurrencyAmount",
        "createdAt",
        "updatedAt",
        "userId",
    ]
    for k in required:
        assert k in w, f"Missing '{k}' in withdrawal: {w}"

    assert isinstance(w["id"], int), f"id should be int: {w}"

    # amounts can be int/float or string-number
    assert _is_number_like(w["value"]), f"value should be number-like: {w}"
    assert _is_number_like(w["dollar"]), f"dollar should be number-like: {w}"
    assert _is_number_like(w["userCurrencyAmount"]), f"userCurrencyAmount should be number-like: {w}"

    assert isinstance(w["status"], str) and w["status"], f"status invalid: {w}"
    assert w["subStatus"] is None or isinstance(w["subStatus"], str), f"subStatus invalid: {w}"

    assert isinstance(w["crypto"], str) and w["crypto"], f"crypto invalid: {w}"

    # These sometimes can be None depending on status/provider
    assert w["address"] is None or isinstance(w["address"], str), f"address invalid: {w}"
    assert w["transactionId"] is None or isinstance(w["transactionId"], str), f"transactionId invalid: {w}"
    assert w["txHash"] is None or isinstance(w["txHash"], str), f"txHash invalid: {w}"
    assert w["network"] is None or isinstance(w["network"], str), f"network invalid: {w}"

    assert w["userCurrency"] is None or isinstance(w["userCurrency"], str), f"userCurrency invalid: {w}"

    assert w["userId"] == expected_user_id, f"userId mismatch: expected={expected_user_id}, got={w['userId']}"

    _parse_iso_z(w["createdAt"])
    _parse_iso_z(w["updatedAt"])


@allure.title("Admin user: check withdrawals page=1 payload and fields")
def test_admin_check_user_withdrawals(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/withdrawals/1
    3) Validate response status and payload structure
    4) Validate withdrawal fields (page=1 sample)

    Safety:
    - Read-only test (GET only)
    - Pagination exists, but this test validates page=1 as a stable smoke check
    - No balance-changing actions
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session


    with allure.step("GET /admin/user/{user_id}/withdrawals/1"):
        url = f"{api_base_url}/admin/user/{user_id}/withdrawals/1"
        r = session.get(url, headers=headers)

        allure.attach(r.url, "Request URL (withdrawals page=1)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (withdrawals page=1)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text

        body = r.json()
        _attach_json("withdrawals page=1 response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

        assert "count" in payload and isinstance(payload["count"], int), f"Missing count int: {payload}"
        assert "rows" in payload and isinstance(payload["rows"], list), f"Missing rows list: {payload}"

        rows = payload["rows"]
        count = payload["count"]

        assert count >= 0
        if count > 0:
            assert len(rows) > 0, "count > 0 but rows is empty on page=1"

    with allure.step("Validate withdrawal objects (page=1 sample)"):
        for w in rows[:20]:
            _assert_withdrawal_shape(w, expected_user_id=user_id)
