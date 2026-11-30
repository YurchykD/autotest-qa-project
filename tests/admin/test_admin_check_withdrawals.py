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


def _iso_now_z():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _assert_nullable_str(value, field_name: str, ctx: str, allow_empty: bool = False):
    if value is None:
        return
    assert isinstance(value, str), f"{ctx} {field_name} must be str or None, got: {value!r}"
    if not allow_empty:
        assert value.strip(), f"{ctx} {field_name} must be non-empty string when present, got: {value!r}"


def _assert_non_empty_str(value, field_name: str, ctx: str):
    assert isinstance(value, str) and value.strip(), f"{ctx} {field_name} must be non-empty string, got: {value!r}"


def _assert_withdrawals_payload(payload: dict):
    """
    Validate response contract:
      payload = {"count": <str|int>, "rows": [..], "isThereNextPage": <bool>}
    """
    assert isinstance(payload, dict), f"Payload is not dict: {type(payload)}"
    assert "rows" in payload, "Missing payload.rows"
    assert "count" in payload, "Missing payload.count"
    assert "isThereNextPage" in payload, "Missing payload.isThereNextPage"

    rows = payload["rows"]
    assert isinstance(rows, list), f"rows should be list, got {type(rows)}"
    assert isinstance(payload["isThereNextPage"], bool), "isThereNextPage should be bool"

    count = payload["count"]
    assert isinstance(count, (int, str)), f"count should be int or str, got {type(count)}"
    if isinstance(count, str):
        assert count.isdigit(), f"count string is not numeric: {count!r}"

    # Validate first few rows if present
    for i, row in enumerate(rows[:10]):
        ctx = f"Row #{i}:"
        assert isinstance(row, dict), f"{ctx} is not dict"

        required = [
            "id",
            "value",
            "dollar",
            "status",
            "crypto",
            "address",
            "transactionId",
            "createdAt",
            "updatedAt",
            "userId",
            "txHash",
            "network",
            "userCurrency",
            "userCurrencyAmount",
            "name",
        ]
        missing = [k for k in required if k not in row]
        assert not missing, f"{ctx} missing keys: {missing}"

        assert isinstance(row["id"], int), f"{ctx} id must be int, got: {row['id']!r}"
        assert isinstance(row["value"], (int, float)), f"{ctx} value must be number, got: {row['value']!r}"
        assert isinstance(row["dollar"], (int, float)), f"{ctx} dollar must be number, got: {row['dollar']!r}"

        _assert_non_empty_str(row["status"], "status", ctx)
        _assert_non_empty_str(row["crypto"], "crypto", ctx)

        _assert_nullable_str(row.get("address"), "address", ctx, allow_empty=False)
        _assert_nullable_str(row.get("transactionId"), "transactionId", ctx, allow_empty=False)
        _assert_nullable_str(row.get("txHash"), "txHash", ctx, allow_empty=False)

        _assert_non_empty_str(row["createdAt"], "createdAt", ctx)
        _assert_non_empty_str(row["updatedAt"], "updatedAt", ctx)

        assert isinstance(row["userId"], int), f"{ctx} userId must be int, got: {row['userId']!r}"
        _assert_non_empty_str(row["network"], "network", ctx)
        _assert_non_empty_str(row["userCurrency"], "userCurrency", ctx)
        assert isinstance(row["userCurrencyAmount"], (int, float)), (
            f"{ctx} userCurrencyAmount must be number, got: {row['userCurrencyAmount']!r}"
        )

        _assert_nullable_str(row.get("name"), "name", ctx, allow_empty=False)


@allure.title("Admin withdrawals: list works and status filter works")
def test_admin_check_withdrawals(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin withdrawals list & filters

    Steps:
    1. Login as main user with MFA
    2. GET /admin/withdrawals/1 with status=All and date range (from fixed date to now)
       - Validate 200 OK and payload contract
    3. GET /admin/withdrawals/1 with status filters:
       - waiting, denied, pending, completed, rejected
       - Validate 200 OK and payload contract
       - If rows returned for a status, verify every row.status equals the requested status

    Expected result:
    - All requests return 200 OK
    - Response payload has valid structure (count/rows/isThereNextPage)
    - For each status filter, returned rows (if any) match that status
    """

    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login

    # дата може бути різною на тестінгу/стейджингу — лишаємо широкий інтервал
    from_date = "2020-01-01T00:00:00.000Z"
    to_date = _iso_now_z()

    def fetch(status: str):
        params = {
            "fromDate": from_date,
            "toDate": to_date,
            "status": status,
        }
        resp = session.get(f"{api_base_url}/admin/withdrawals/1", params=params, headers=headers)
        allure.attach(resp.url, name=f"Request URL (status={status})", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name=f"Withdrawals response (status={status})", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Withdrawals request failed for status={status}: {resp.status_code} {resp.text}"
        body = resp.json()
        payload = body.get("payload")
        assert payload is not None, f"No payload for status={status}: {body}"
        _assert_withdrawals_payload(payload)
        return payload

    # 2) status=All
    with allure.step("GET withdrawals with status=All"):
        payload_all = fetch("All")
        _attach_json(
            "Withdrawals summary (All)",
            {
                "rows_returned": len(payload_all.get("rows", [])),
                "count": payload_all.get("count"),
                "isThereNextPage": payload_all.get("isThereNextPage"),
                "fromDate": from_date,
                "toDate": to_date,
            },
        )

    # 3) Status filters
    statuses = ["waiting", "denied", "pending", "completed", "rejected"]
    for st in statuses:
        with allure.step(f"GET withdrawals with status={st} and validate filter"):
            payload = fetch(st)
            rows = payload.get("rows", [])

            if rows:
                mismatched = sorted({r.get("status") for r in rows if r.get("status") != st})
                assert not mismatched, f"Status filter mismatch for {st}. Found: {mismatched}"
