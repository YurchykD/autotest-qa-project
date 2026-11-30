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


def _assert_stats_payload(payload: dict):
    assert isinstance(payload, dict)

    expected_numeric_keys = [
        "ggr", "ngr", "netWagered", "deposited", "withdrawn",
        "netReward", "netDepositBonus", "registeredUsers",
        "usersBalance", "couponsClaimed", "expectedValue",
        "adminTips", "affiliateCommissionUnclaimed",
        "affiliateCommissionClaimed", "netAffiliateCommission",
    ]

    for k in expected_numeric_keys:
        assert k in payload, f"Missing key: {k}"
        assert isinstance(payload[k], (int, float)), f"{k} is not numeric"


@allure.title("Admin dashboard: statistics endpoint works")
def test_admin_check_dashboard(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1. Login as main user
    2. GET statistics with noLabelsUsers=false
    3. GET statistics with noLabelsUsers=true
    4. Validate payload structure
    """

    user = user_pair["main"]

    session, headers = main_auth_session

    # Login

    from_date = "2025-01-22T23:00:00.000Z"
    to_date = _iso_now()

    for flag in ["false", "true"]:
        with allure.step(f"GET /admin/statistics (noLabelsUsers={flag})"):
            params = {
                "fromDate": from_date,
                "toDate": to_date,
                "includeLabels": "",
                "includeAffiliates": "",
                "excludeAffiliates": "",
                "noLabelsUsers": flag,
            }

            resp = session.get(f"{api_base_url}/admin/statistics", params=params, headers=headers)

            allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
            allure.attach(resp.text, "Statistics response", allure.attachment_type.JSON)

            assert resp.status_code == 200
            payload = resp.json()["payload"]
            _assert_stats_payload(payload)
