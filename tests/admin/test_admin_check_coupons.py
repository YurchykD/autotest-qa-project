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


def _assert_coupon_item(item: dict, idx: int):
    required = [
        "id",
        "code",
        "amount",
        "uses",
        "used",
        "deleted",
        "unit",
        "mustBeDepositor",
        "underAffiliateCode",
        "wagered",
        "wageredDaysAgo",
        "createdAt",
        "updatedAt",
        "createdBy",
    ]
    missing = [k for k in required if k not in item]
    assert not missing, f"Coupon #{idx} missing keys: {missing}"

    assert isinstance(item["id"], int)
    assert isinstance(item["code"], str) and item["code"], "code must be non-empty string"
    assert isinstance(item["amount"], (int, float))
    assert isinstance(item["uses"], int)
    assert isinstance(item["used"], int)
    assert isinstance(item["deleted"], bool)
    assert isinstance(item["unit"], str) and item["unit"], "unit must be non-empty string"
    assert isinstance(item["mustBeDepositor"], bool)
    assert isinstance(item["underAffiliateCode"], str)
    assert isinstance(item["wagered"], (int, float))
    assert isinstance(item["wageredDaysAgo"], int)
    assert isinstance(item["createdAt"], str)
    assert isinstance(item["updatedAt"], str)
    assert isinstance(item["createdBy"], int)


@allure.title("Admin coupons: list endpoint works (from date -> now)")
def test_admin_check_coupons(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Coupons list smoke check

    Preconditions:
    - Main user has permissions to access coupons list endpoint

    Steps:
    1. Login as main user with MFA
    2. GET /coupon with fromDate=2024-12-31T23:00:00.000Z and toDate=now (UTC)
    3. Verify 200 OK and response contract:
       - payload is a list of coupons (can be empty)
       - each coupon item has required keys with expected types

    Expected result:
    - Endpoint returns 200 OK
    - Response payload is a list (may be empty depending on environment)
    - If coupons exist, their structure matches the API contract
    """

    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login

    from_date = "2024-12-31T23:00:00.000Z"
    to_date = _iso_now()

    # 2) GET /coupon
    with allure.step("GET /coupon"):
        params = {"fromDate": from_date, "toDate": to_date}
        resp = session.get(f"{api_base_url}/coupon", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Coupons response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Coupons request failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert payload is not None, f"No payload in response: {body}"
        assert isinstance(payload, list), f"Expected payload list, got {type(payload)}"

        # Validate first N items (light + stable)
        for idx, item in enumerate(payload[:25]):
            _assert_coupon_item(item, idx)

        _attach_json(
            "Coupons summary",
            {
                "fromDate": from_date,
                "toDate": to_date,
                "coupons_returned": len(payload),
                "sample_codes": [c.get("code") for c in payload[:10]],
            },
        )
