# test_admin_check_user_deposits.py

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


def _assert_deposit_shape(d: dict, expected_user_id: int):
    required = [
        "id",
        "value",
        "dollar",
        "status",
        "crypto",
        "transactionId",
        "from",
        "to",
        "txHash",
        "network",
        "createdAt",
        "updatedAt",
        "userId",
    ]
    for k in required:
        assert k in d, f"Missing '{k}' in deposit: {d}"

    assert isinstance(d["id"], int)
    assert isinstance(d["value"], (int, float))
    assert isinstance(d["dollar"], (int, float))
    assert isinstance(d["status"], str) and d["status"]
    assert isinstance(d["crypto"], str) and d["crypto"]
    assert isinstance(d["transactionId"], str) and d["transactionId"]
    assert isinstance(d["from"], str) and d["from"]
    assert isinstance(d["to"], str) and d["to"]
    assert isinstance(d["txHash"], str) and d["txHash"]
    assert isinstance(d["network"], str) and d["network"]
    assert d["userId"] == expected_user_id

    _parse_iso_z(d["createdAt"])
    _parse_iso_z(d["updatedAt"])


def _is_json_value(v):
    return v is None or isinstance(v, (dict, list, str, int, float, bool))


def _assert_bonus_shape(b: dict, expected_user_id: int):
    required = [
        "id",
        "type",
        "status",
        "payload",
        "depositPayload",
        "userId",
        "createdByType",
        "createdAt",
        "updatedAt",
    ]
    for k in required:
        assert k in b, f"Missing '{k}' in bonus: {b}"

    assert isinstance(b["id"], int)
    assert isinstance(b["type"], str) and b["type"]
    assert isinstance(b["status"], str) and b["status"]

    # payload (dict / list / string / etc.)
    assert _is_json_value(b["payload"]), f"payload should be a JSON value: {b['payload']}"

    # depositPayload: часто string або null, але інколи може бути object
    assert b["depositPayload"] is None or isinstance(b["depositPayload"], (str, dict)), (
        f"depositPayload should be str/dict/None: {b['depositPayload']}"
    )

    assert b["userId"] == expected_user_id
    assert isinstance(b["createdByType"], str) and b["createdByType"]

    _parse_iso_z(b["createdAt"])
    _parse_iso_z(b["updatedAt"])

@allure.title("Admin user: check deposits page=1 and bonuses list for user")
def test_admin_check_user_deposits(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/deposits/1
    3) Validate response status, payload structure and deposit fields (page=1 only)
    4) Validate deposits are sorted by createdAt DESC (page=1)
    5) GET /api/v1/bonuses?userId={user_id}
    6) Validate bonuses response and basic bonus fields

    Safety:
    - Read-only test (GET only)
    - No pagination iteration (page=1 smoke check)
    - No balance-changing actions
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Login

    # 2) GET deposits page=1
    with allure.step("GET /admin/user/{user_id}/deposits/1"):
        url = f"{api_base_url}/admin/user/{user_id}/deposits/1"
        r = session.get(url, headers=headers)

        allure.attach(r.url, "Request URL (deposits page=1)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (deposits page=1)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text

        body = r.json()
        _attach_json("deposits page=1 response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

        assert "count" in payload and isinstance(payload["count"], int), f"Missing count int: {payload}"
        assert "rows" in payload and isinstance(payload["rows"], list), f"Missing rows list: {payload}"

        rows = payload["rows"]
        count = payload["count"]

        assert count >= 0
        if count > 0:
            assert len(rows) > 0, "count > 0 but rows is empty on page=1"

    # 3) Validate deposits objects (sample)
    with allure.step("Validate deposit objects (page=1 sample)"):
        for d in rows[:20]:
            _assert_deposit_shape(d, expected_user_id=user_id)

    # 4) Sorting check (page=1)
    with allure.step("Validate createdAt DESC ordering (page=1)"):
        if len(rows) >= 2:
            times = [_parse_iso_z(d["createdAt"]) for d in rows]
            for i in range(len(times) - 1):
                assert times[i] >= times[i + 1], "Deposits page=1 not sorted DESC by createdAt"

    # 5) GET bonuses
    with allure.step("GET /api/v1/bonuses?userId={user_id}"):
        url2 = f"{api_base_url}/api/v1/bonuses"
        r2 = session.get(url2, headers=headers, params={"userId": user_id})

        allure.attach(r2.url, "Request URL (bonuses)", allure.attachment_type.TEXT)
        allure.attach(r2.text, "Response (bonuses)", allure.attachment_type.JSON)

        assert r2.status_code == 200, r2.text

        bonus_body = r2.json()
        _attach_json("bonuses response", bonus_body)

        assert "data" in bonus_body and isinstance(bonus_body["data"], list), f"Missing data list: {bonus_body}"
        bonuses = bonus_body["data"]

    # 6) Validate bonuses (sample)
    with allure.step("Validate bonuses objects (sample)"):
        for b in bonuses[:20]:
            _assert_bonus_shape(b, expected_user_id=user_id)

        # Optional: if bonus has depositPayload, it should contain depositId (basic sanity)
        for b in bonuses[:20]:
            dp = b.get("depositPayload")
            if isinstance(dp, str) and dp:
                assert "depositId" in dp, f"depositPayload does not mention depositId: {dp}"
