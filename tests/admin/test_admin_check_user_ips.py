# test_admin_check_user_ips.py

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


def _assert_ip_item_shape(item: dict, expected_user_id: int):
    required = [
        "id",
        "ip",
        "action",
        "userAgent",
        "userId",
        "location",
        "sessionID",
        "createdAt",
        "updatedAt",
        "session",
    ]
    for k in required:
        assert k in item, f"Missing '{k}' in ip item: {item}"

    assert isinstance(item["id"], int), f"id should be int: {item}"
    assert isinstance(item["ip"], str) and item["ip"], f"ip should be non-empty str: {item}"
    assert isinstance(item["action"], str) and item["action"] in {"login", "signup"}, f"action invalid: {item}"
    assert item["userId"] == expected_user_id, f"userId mismatch: {item}"

    ua = item["userAgent"]
    assert isinstance(ua, dict), f"userAgent should be dict: {item}"
    assert "os" in ua and "browser" in ua, f"userAgent missing os/browser: {item}"
    assert ua["os"] is None or isinstance(ua["os"], str), f"userAgent.os invalid: {item}"
    assert ua["browser"] is None or isinstance(ua["browser"], str), f"userAgent.browser invalid: {item}"

    loc = item["location"]
    assert loc is None or isinstance(loc, dict), f"location should be dict/None: {item}"
    if isinstance(loc, dict) and "country" in loc and loc["country"] is not None:
        country = loc["country"]
        assert isinstance(country, dict), f"location.country should be dict: {item}"
        # keep minimal, stable assertions
        assert "isoCode" in country, f"country.isoCode missing: {item}"
        assert country["isoCode"] is None or isinstance(country["isoCode"], str), f"country.isoCode invalid: {item}"

    assert item["sessionID"] is None or isinstance(item["sessionID"], str), f"sessionID invalid: {item}"
    assert item["session"] is None or isinstance(item["session"], dict), f"session invalid: {item}"

    _parse_iso_z(item["createdAt"])
    _parse_iso_z(item["updatedAt"])


@allure.title("Admin user: check user IPs filtering (all/login/signup) and payload shape")
def test_admin_check_user_ips(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/ips/1?filterBy=all
    3) Validate response status and payload structure (ips list + count)
    4) Validate IP items fields (sample)
    5) GET /admin/user/{user_id}/ips/1?filterBy=login -> validate all actions are 'login'
    6) GET /admin/user/{user_id}/ips/1?filterBy=signup -> validate all actions are 'signup'

    Notes:
    - Records may currently contain duplicates (known issue). This test does NOT fail on duplicates.

    Safety:
    - Read-only test (GET only)
    - Pagination exists, but this test validates page=1 as a stable smoke check
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Step login

    def _get_ips(filter_by: str):
        url = f"{api_base_url}/admin/user/{user_id}/ips/1"
        r = session.get(url, headers=headers, params={"filterBy": filter_by})

        allure.attach(r.url, f"Request URL (filterBy={filter_by})", allure.attachment_type.TEXT)
        allure.attach(r.text, f"Response (filterBy={filter_by})", allure.attachment_type.JSON)

        assert r.status_code == 200, f"filterBy={filter_by}: {r.text}"

        body = r.json()
        _attach_json(f"ips response (filterBy={filter_by})", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

        assert "ips" in payload and isinstance(payload["ips"], list), f"Missing ips list: {payload}"
        assert "count" in payload and isinstance(payload["count"], int), f"Missing count int: {payload}"

        return payload["ips"], payload["count"]

    # 2) filterBy=all
    with allure.step("GET IPs with filterBy=all"):
        ips_all, count_all = _get_ips("all")

    # 3) Validate payload structure
    with allure.step("Validate payload structure (filterBy=all)"):
        assert count_all >= 0
        if count_all > 0:
            assert len(ips_all) > 0

    # 4) Validate IP items fields
    with allure.step("Validate IP items fields (filterBy=all, sample)"):
        for it in ips_all[:20]:
            _assert_ip_item_shape(it, expected_user_id=user_id)

    # 5) filterBy=login
    with allure.step("GET IPs with filterBy=login"):
        ips_login, _ = _get_ips("login")
        for it in ips_login[:50]:
            _assert_ip_item_shape(it, expected_user_id=user_id)
            assert it["action"] == "login", f"Expected action=login for filterBy=login: {it}"

    # 6) filterBy=signup
    with allure.step("GET IPs with filterBy=signup"):
        ips_signup, _ = _get_ips("signup")
        for it in ips_signup[:50]:
            _assert_ip_item_shape(it, expected_user_id=user_id)
            assert it["action"] == "signup", f"Expected action=signup for filterBy=signup: {it}"
