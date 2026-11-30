import allure
import json



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _assert_journal_payload(payload: dict):
    """
    Contract check for /admin/journal response.
    Values may differ between environments.
    """
    assert isinstance(payload, dict), f"Payload is not dict: {type(payload)}"

    required_keys = [
        "initialBalance",
        "grossRevenue",
        "netRevennue",  # keep backend typo as-is
        "playerCashBack",
        "isInitBalanceEstimated",
        "closingBalance",
        "isClosingBalanceEstimated",
        "turnover",
        "depositBonus",
        "couponsClaimed",
        "deposit",
        "withdrawals",
    ]

    missing = [k for k in required_keys if k not in payload]
    assert not missing, f"Missing keys in journal payload: {missing}"

    # Types (closingBalance is string in your example)
    assert isinstance(payload["initialBalance"], (int, float))
    assert isinstance(payload["grossRevenue"], (int, float))
    assert isinstance(payload["netRevennue"], (int, float))
    assert isinstance(payload["playerCashBack"], (int, float))
    assert isinstance(payload["isInitBalanceEstimated"], bool)
    assert isinstance(payload["closingBalance"], (str, int, float))
    assert isinstance(payload["isClosingBalanceEstimated"], bool)
    assert isinstance(payload["turnover"], (int, float))
    assert isinstance(payload["depositBonus"], (int, float))
    assert isinstance(payload["couponsClaimed"], (int, float))
    assert isinstance(payload["deposit"], (int, float))
    assert isinstance(payload["withdrawals"], (int, float))


def _assert_journal_balance_by_user_payload(payload):
    """
    Contract check for /admin/journal-balance-by-user response:
      payload = [ {userId:int, name:str, balance:number}, ... ]
    """
    assert isinstance(payload, list), f"Payload is not list: {type(payload)}"

    for i, item in enumerate(payload[:20]):  # validate first 20 to keep it light
        assert isinstance(item, dict), f"Item #{i} is not dict"
        for k in ["userId", "name", "balance"]:
            assert k in item, f"Item #{i} missing key: {k}"

        assert isinstance(item["userId"], int), f"Item #{i} userId is not int"
        assert isinstance(item["name"], str), f"Item #{i} name is not str"
        assert isinstance(item["balance"], (int, float)), f"Item #{i} balance is not number"


@allure.title("Admin journal: endpoints work (/admin/journal and /admin/journal-balance-by-user)")
def test_admin_check_journal(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin journal endpoints smoke check

    Preconditions:
    - Main user has admin permissions

    Steps:
    1. Login as main user with MFA
    2. GET /admin/journal?fromDate=2025-01-30&toDate=2026-01-30
       - Verify 200 OK and payload structure
    3. GET /admin/journal-balance-by-user?fromDate=2025-01-30
       - Verify 200 OK and payload structure (list of users balances)

    Expected result:
    - Both endpoints return 200 OK
    - Responses have valid contract (required keys + expected types)
    - Data values may differ between environments (testing/staging)
    """

    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login

    # 2) /admin/journal
    with allure.step("GET /admin/journal (fixed dates)"):
        params = {"fromDate": "2025-01-30", "toDate": "2026-01-30"}
        resp = session.get(f"{api_base_url}/admin/journal", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL (/admin/journal)", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Response (/admin/journal)", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Journal request failed: {resp.status_code} {resp.text}"
        body = resp.json()
        payload = body.get("payload")
        assert payload is not None, f"No payload in /admin/journal response: {body}"

        _assert_journal_payload(payload)

        _attach_json(
            "Journal summary",
            {k: payload.get(k) for k in ["initialBalance", "closingBalance", "turnover", "deposit", "withdrawals"]},
        )

    # 3) /admin/journal-balance-by-user
    with allure.step("GET /admin/journal-balance-by-user (fromDate=2025-01-30)"):
        params = {"fromDate": "2025-01-30"}
        resp = session.get(f"{api_base_url}/admin/journal-balance-by-user", params=params, headers=headers)

        allure.attach(
            resp.url,
            name="Request URL (/admin/journal-balance-by-user)",
            attachment_type=allure.attachment_type.TEXT,
        )
        allure.attach(resp.text, name="Response (/admin/journal-balance-by-user)", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Journal balance-by-user request failed: {resp.status_code} {resp.text}"
        body = resp.json()
        payload = body.get("payload")
        assert payload is not None, f"No payload in /admin/journal-balance-by-user response: {body}"

        _assert_journal_balance_by_user_payload(payload)

        _attach_json(
            "Journal balance-by-user summary",
            {
                "users_returned": len(payload),
                "top5": payload[:5],
            },
        )
