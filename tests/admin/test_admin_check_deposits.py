import pytest
import allure
import json
from datetime import datetime, timezone

pytestmark = pytest.mark.smoke

def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _iso_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _assert_deposits_payload(payload: dict):
    assert "rows" in payload and "count" in payload
    assert isinstance(payload["rows"], list)
    assert isinstance(payload["count"], int)

    for row in payload["rows"][:5]:
        assert "id" in row
        assert "value" in row
        assert "status" in row
        assert "crypto" in row
        assert "User" in row
        assert isinstance(row["User"], dict)
        assert "name" in row["User"]


@allure.title("Admin deposits: endpoint works")
def test_admin_check_deposits(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1. Login as main user
    2. GET deposits page 1 from fixed date to now
    3. Validate payload structure
    """

    user = user_pair["main"]

    session, headers = main_auth_session

    # Login

    from_date = "2024-12-31T23:00:00.000Z"
    to_date = _iso_now()

    with allure.step("GET /admin/deposits/1"):
        params = {
            "fromDate": from_date,
            "toDate": to_date,
        }

        resp = session.get(f"{api_base_url}/admin/deposits/1", params=params, headers=headers)

        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "Deposits response", allure.attachment_type.JSON)

        assert resp.status_code == 200
        payload = resp.json()["payload"]
        _assert_deposits_payload(payload)
