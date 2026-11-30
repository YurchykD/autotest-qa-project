# test_admin_check_user_reloads.py

import json
from datetime import datetime
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _is_iso_datetime(value: str) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except Exception:
        return False


@allure.title("Admin user: check user reloads list (/api/v1/reloads)")
def test_admin_check_user_reloads(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /api/v1/reloads?userId={main_user_id}
    3) Validate response shape and records:
       - data is a list (can be empty)
       - each record has required fields and valid types
       - createdAt/updatedAt/availableAt/expiredAt are ISO datetime strings

    Safety:
    - Read-only test (GET only)
    - No state changes
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    with allure.step("2) GET /api/v1/reloads?userId={user_id}"):
        url = f"{api_base_url}/api/v1/reloads"
        params = {"userId": user_id}
        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text
        body = r.json()
        _attach_json("reloads response", body)

        assert "data" in body, f"Missing 'data' in response: {body}"
        assert isinstance(body["data"], list), f"'data' must be list: {type(body['data'])}"

        records = body["data"]

    with allure.step("3) Validate reload record fields (best-effort, first 50)"):
        allowed_statuses = {"claimed", "skipped", "created", "cancelled"}  # backend can return "created"

        for item in records[:50]:
            assert isinstance(item, dict), f"Reload record must be dict: {item}"

            for k in [
                "id",
                "amount",
                "unit",
                "status",
                "createdByType",
                "createdById",
                "availableAt",
                "expiredAt",
                "createdAt",
                "updatedAt",
                "userId",
            ]:
                assert k in item, f"Missing '{k}' in reload record: {item}"

            assert isinstance(item["id"], int)
            assert isinstance(item["amount"], (int, float))
            assert isinstance(item["unit"], str) and item["unit"]

            #status can also be "created"
            assert isinstance(item["status"], str) and item["status"], f"Invalid status: {item['status']}"
            assert item["status"] in allowed_statuses, f"Unexpected status '{item['status']}'"

            assert isinstance(item["createdByType"], str) and item["createdByType"]
            assert item["createdById"] is None or isinstance(item["createdById"], int)

            assert isinstance(item["userId"], int)
            assert _is_iso_datetime(item["availableAt"]), f"availableAt is not ISO datetime: {item['availableAt']}"
            assert _is_iso_datetime(item["expiredAt"]), f"expiredAt is not ISO datetime: {item['expiredAt']}"
            assert _is_iso_datetime(item["createdAt"]), f"createdAt is not ISO datetime: {item['createdAt']}"
            assert _is_iso_datetime(item["updatedAt"]), f"updatedAt is not ISO datetime: {item['updatedAt']}"

            if "createdBy.name" in item:
                assert item["createdBy.name"] is None or isinstance(item["createdBy.name"], str)
            if "createdBy.id" in item:
                assert item["createdBy.id"] is None or isinstance(item["createdBy.id"], int)
