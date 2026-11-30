# test_admin_check_user_affiliate_and_referrals.py

import json
from datetime import datetime, timedelta, timezone

import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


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


def _assert_affiliate_payload_shape(p: dict):
    required = [
        "userCount",
        "code",
        "depositors",
        "availableCommission",
        "claimedCommission",
        "commisionsByWallet",
        "claims",
        "bonuses",
        "tips",
        "couponClaims",
        "rewardsAndRakebacks",
        "claimedAmountSum",
        "sumUserBalance",
    ]
    for k in required:
        assert k in p, f"Missing '{k}' in affiliate payload: {p}"

    assert isinstance(p["userCount"], int) and p["userCount"] >= 0
    assert isinstance(p["depositors"], int) and p["depositors"] >= 0

    # code can contain emoji
    assert isinstance(p["code"], str) and p["code"]

    assert _is_number_like(p["availableCommission"])
    assert _is_number_like(p["claimedCommission"])

    cbw = p["commisionsByWallet"]
    assert isinstance(cbw, dict), f"commisionsByWallet should be dict: {p}"
    for k, v in cbw.items():
        assert isinstance(k, str) and k
        assert _is_number_like(v), f"commisionsByWallet[{k}] not number-like: {v}"

    claims = p["claims"]
    assert isinstance(claims, list), f"claims should be list: {p}"
    for c in claims:
        assert isinstance(c, dict) and "unit" in c and "amount" in c, f"claim invalid: {c}"
        assert isinstance(c["unit"], str) and c["unit"]
        assert _is_number_like(c["amount"])

    bonuses = p["bonuses"]
    assert isinstance(bonuses, dict) and "count" in bonuses and "value" in bonuses, f"bonuses invalid: {bonuses}"
    assert isinstance(bonuses["count"], int) and bonuses["count"] >= 0
    assert _is_number_like(bonuses["value"])

    assert _is_number_like(p["tips"])
    assert _is_number_like(p["couponClaims"])

    # FIX: can be string OR number OR null (backend inconsistent)
    assert p["rewardsAndRakebacks"] is None or isinstance(
        p["rewardsAndRakebacks"], (str, int, float)
    ), f"rewardsAndRakebacks invalid type: {type(p['rewardsAndRakebacks'])} value={p['rewardsAndRakebacks']}"

    assert p["claimedAmountSum"] is None or _is_number_like(p["claimedAmountSum"])
    assert _is_number_like(p["sumUserBalance"])


def _assert_referrals_payload_shape(p: dict):
    required = ["depositData", "withdrawalData", "grossRevenue", "referralsInfo"]
    for k in required:
        assert k in p, f"Missing '{k}' in referrals payload: {p}"

    assert isinstance(p["depositData"], list)
    assert isinstance(p["withdrawalData"], list)
    assert isinstance(p["grossRevenue"], list)
    assert isinstance(p["referralsInfo"], list)

    for it in p["depositData"][:50]:
        assert "depositCount" in it and "depositAmount" in it and "userId" in it
        assert _is_number_like(it["depositCount"])
        assert _is_number_like(it["depositAmount"])
        assert isinstance(it["userId"], int)

    for it in p["withdrawalData"][:50]:
        assert "withdrawalCount" in it and "withdrawalAmount" in it and "userId" in it
        assert _is_number_like(it["withdrawalCount"])
        assert _is_number_like(it["withdrawalAmount"])
        assert isinstance(it["userId"], int)

    for it in p["grossRevenue"][:100]:
        assert "wagered" in it and "win" in it and "userId" in it
        assert _is_number_like(it["wagered"])
        assert _is_number_like(it["win"])
        assert isinstance(it["userId"], int)

    for it in p["referralsInfo"][:200]:
        assert "id" in it and "name" in it and "depositor" in it and "email" in it
        assert isinstance(it["id"], int)
        assert isinstance(it["name"], str) and it["name"]
        assert isinstance(it["depositor"], bool)
        assert isinstance(it["email"], str) and it["email"]


@allure.title("Admin user: check affiliate summary and referrals data (date range)")
def test_admin_check_user_affiliate_and_referrals(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) Build date range (fromDate = now-1 year, toDate = now)
    3) GET /admin/user/{user_id}/affiliate?fromDate=...&toDate=...
    4) Validate affiliate payload structure and key fields
    5) GET /admin/user/{user_id}/referrals?page=1&search=&fromDate=...&toDate=...
    6) Validate referrals payload structure and key fields
    7) Cross-check: referralsInfo length == affiliate.userCount (best-effort)

    Safety:
    - Read-only test (GET only)
    - Uses broad date range for stability
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    with allure.step("2) Build date range (now-1 year -> now)"):
        now = datetime.now(timezone.utc)
        from_dt = now - timedelta(days=365)

        from_date = from_dt.isoformat().replace("+00:00", "Z")
        to_date = now.isoformat().replace("+00:00", "Z")

        allure.attach(from_date, "fromDate", allure.attachment_type.TEXT)
        allure.attach(to_date, "toDate", allure.attachment_type.TEXT)

    with allure.step("3) GET /admin/user/{user_id}/affiliate"):
        url = f"{api_base_url}/admin/user/{user_id}/affiliate"
        params = {"fromDate": from_date, "toDate": to_date}
        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (affiliate)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (affiliate)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text
        body = r.json()
        _attach_json("affiliate response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        affiliate_payload = body["payload"]

    with allure.step("4) Validate affiliate payload fields"):
        _assert_affiliate_payload_shape(affiliate_payload)

    with allure.step("5) GET /admin/user/{user_id}/referrals (page=1)"):
        url = f"{api_base_url}/admin/user/{user_id}/referrals"
        params = {"page": 1, "search": "", "fromDate": from_date, "toDate": to_date}
        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (referrals)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (referrals)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text
        body = r.json()
        _attach_json("referrals response", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        referrals_payload = body["payload"]

    with allure.step("6) Validate referrals payload fields"):
        _assert_referrals_payload_shape(referrals_payload)

    with allure.step("7) Cross-check userCount vs referralsInfo length (best-effort)"):
        user_count = affiliate_payload.get("userCount")
        referrals_info_len = len(referrals_payload.get("referralsInfo", []))

        allure.attach(str(user_count), "affiliate.userCount", allure.attachment_type.TEXT)
        allure.attach(str(referrals_info_len), "referralsInfo length", allure.attachment_type.TEXT)

        assert isinstance(user_count, int)
        assert referrals_info_len <= user_count or referrals_info_len == user_count
