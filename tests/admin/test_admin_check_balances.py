import allure
import json
from datetime import datetime, timezone



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _iso_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _assert_balances_payload(payload: dict):
    """
    Validate response contract:
      payload = {"count": <int>, "rows": [ ... ]}
    rows items contain expected keys with correct types (values may differ).
    """
    assert isinstance(payload, dict), f"Payload is not dict: {type(payload)}"
    assert "count" in payload and "rows" in payload, f"Missing keys in payload: {payload.keys()}"

    count = payload["count"]
    rows = payload["rows"]

    assert isinstance(count, int), f"count should be int, got {type(count)}"
    assert isinstance(rows, list), f"rows should be list, got {type(rows)}"
    assert count >= len(rows), f"count ({count}) < rows returned ({len(rows)})"

    for i, row in enumerate(rows[:10]):
        assert isinstance(row, dict), f"Row #{i} is not dict"

        required = ["id", "balance", "unit", "createdAt", "updatedAt", "userId", "User"]
        missing = [k for k in required if k not in row]
        assert not missing, f"Row #{i} missing keys: {missing}"

        assert isinstance(row["id"], int)
        assert isinstance(row["balance"], (int, float)), f"balance should be number, got {type(row['balance'])}"
        assert isinstance(row["unit"], str) and row["unit"], "unit should be non-empty string"
        assert isinstance(row["createdAt"], str)
        assert isinstance(row["updatedAt"], str)
        assert isinstance(row["userId"], int)

        assert isinstance(row["User"], dict), f"User should be dict in row #{i}"
        assert "name" in row["User"], f"User.name missing in row #{i}"
        assert isinstance(row["User"]["name"], str)


@allure.title("Admin balances: newest wallets endpoint works (page 1, from date -> now)")
def test_admin_check_balances(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin newest wallets / balances list

    Preconditions:
    - Main user has admin permissions to view wallets

    Steps:
    1. Login as main user with MFA
    2. GET /admin/wallets/newest/1 with fromDate=2024-12-31T23:00:00.000Z and toDate=now (UTC)
    3. Verify 200 OK and payload contract:
       - payload.count is int
       - payload.rows is list
       - each row contains expected keys with correct types

    Expected result:
    - Endpoint returns 200 OK
    - Response structure is valid and contains wallet rows (may be empty depending on date range)
    """

    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login

    from_date = "2024-12-31T23:00:00.000Z"
    to_date = _iso_now()

    # 2) Request newest wallets page 1
    with allure.step("GET /admin/wallets/newest/1"):
        params = {"fromDate": from_date, "toDate": to_date}
        resp = session.get(f"{api_base_url}/admin/wallets/newest/1", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Admin balances response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Balances request failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert payload is not None, f"No payload in response: {body}"

        _assert_balances_payload(payload)

        _attach_json(
            "Balances summary",
            {
                "rows_returned": len(payload.get("rows", [])),
                "count_total": payload.get("count"),
                "fromDate": from_date,
                "toDate": to_date,
            },
        )
