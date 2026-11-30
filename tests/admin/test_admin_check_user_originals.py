# test_admin_check_user_originals.py

import json
from datetime import datetime, timedelta, timezone

import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _parse_iso_z(dt: str) -> datetime:
    # Example: "2026-01-29T17:45:26.621Z"
    if dt.endswith("Z"):
        dt = dt[:-1] + "+00:00"
    return datetime.fromisoformat(dt).astimezone(timezone.utc)


def _assert_record_shape(rec: dict, expected_user_id: str):
    required = [
        "userId",
        "createdAt",
        "status",
        "gameType",
        "roundId",
        "walletParamas",
        "remoteRoundId",
        "payload",
        "winnings",
        "profit",
        "amount",
        "multiplier",
    ]
    for k in required:
        assert k in rec, f"Record missing key '{k}': {rec}"

    assert str(rec["userId"]) == expected_user_id, (
        f"userId mismatch: expected={expected_user_id}, got={rec['userId']}"
    )
    assert isinstance(rec["status"], str) and rec["status"], f"status should be non-empty str: {rec}"
    assert isinstance(rec["gameType"], str) and rec["gameType"], f"gameType should be non-empty str: {rec}"
    assert isinstance(rec["roundId"], str) and rec["roundId"], f"roundId should be non-empty str: {rec}"

    # ✅ SOFT CHECK: remoteRoundId may be None OR non-empty string
    remote = rec.get("remoteRoundId")
    assert (
        remote is None or (isinstance(remote, str) and remote)
    ), f"remoteRoundId should be non-empty str or None: {rec}"

    created = _parse_iso_z(rec["createdAt"])
    assert isinstance(created, datetime)

    wp = rec["walletParamas"]
    assert isinstance(wp, dict), f"walletParamas should be dict: {rec}"
    for k in ["unit", "amount", "currency"]:
        assert k in wp, f"walletParamas missing '{k}': {rec}"
    assert isinstance(wp["unit"], str) and wp["unit"], f"walletParamas.unit invalid: {rec}"
    assert isinstance(wp["currency"], str) and wp["currency"], f"walletParamas.currency invalid: {rec}"
    assert isinstance(wp["amount"], (int, float)), f"walletParamas.amount should be number: {rec}"

    # payload can be dict or null-ish
    assert rec["payload"] is None or isinstance(rec["payload"], dict), f"payload should be dict or None: {rec}"

    assert isinstance(rec["winnings"], (int, float)), f"winnings should be number: {rec}"
    assert isinstance(rec["profit"], str), f"profit should be str (as in API example): {rec}"
    assert isinstance(rec["amount"], (int, float)), f"amount should be number: {rec}"
    assert isinstance(rec["multiplier"], (int, float)), f"multiplier should be number: {rec}"


@allure.title("Admin user: check originals bets history and pagination")
def test_admin_check_user_originals(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /originals/admin/bets/{user_id}?page=1&fromDate=...&toDate=...
    3) Validate response status, payload structure and bet record fields
    4) Validate records are sorted by createdAt DESC
    5) If multiple pages exist → GET page=2 and validate pagination consistency
    """
    main_user = user_pair["main"]
    user_id = str(main_user["userId"])  # API returns "218" as string

    admin_session, headers = main_auth_session

    # 1) login as main user

    to_date = datetime.now(timezone.utc).date()
    from_date = (datetime.now(timezone.utc) - timedelta(days=365)).date()

    params = {
        "page": 1,
        "fromDate": from_date.isoformat(),
        "toDate": to_date.isoformat(),
    }

    # 2) open originals admin bets page
    with allure.step("GET /originals/admin/bets/<userId>?page=1&fromDate=...&toDate=..."):
        url = f"{api_base_url}/originals/admin/bets/{user_id}"
        r = admin_session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response", allure.attachment_type.JSON)

        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"

        body = r.json()
        _attach_json("originals admin bets page=1 json", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        payload = body["payload"]

        for k in ["pages", "count", "records"]:
            assert k in payload, f"Missing '{k}' in payload: {payload}"

        assert isinstance(payload["pages"], int) and payload["pages"] >= 0, f"pages invalid: {payload}"
        assert isinstance(payload["count"], int) and payload["count"] >= 0, f"count invalid: {payload}"
        assert isinstance(payload["records"], list), f"records should be list: {payload}"

        records = payload["records"]
        assert len(records) > 0, "Expected at least 1 record on page=1 (try widening date range if flaky)"

    with allure.step("Validate record objects (sample)"):
        sample = records[:10]
        for rec in sample:
            _assert_record_shape(rec, expected_user_id=user_id)

    with allure.step("Validate createdAt ordering is non-increasing (best-effort)"):
        if len(records) >= 2:
            times = [_parse_iso_z(rec["createdAt"]) for rec in records[:20]]
            for i in range(len(times) - 1):
                assert times[i] >= times[i + 1], (
                    "Expected records sorted by createdAt desc (non-increasing). "
                    f"Index {i}: {times[i].isoformat()} < {times[i+1].isoformat()}"
                )

    # Optional: page=2 smoke check when there are multiple pages
    if body["payload"]["pages"] and body["payload"]["pages"] >= 2:
        with allure.step("Optional: GET /originals/admin/bets/<userId>?page=2 (smoke)"):
            params2 = dict(params)
            params2["page"] = 2
            r2 = admin_session.get(
                f"{api_base_url}/originals/admin/bets/{user_id}",
                headers=headers,
                params=params2,
            )

            allure.attach(r2.url, "Request URL (page=2)", allure.attachment_type.TEXT)
            allure.attach(r2.text, "Response (page=2)", allure.attachment_type.JSON)

            assert r2.status_code == 200, f"Expected 200 on page=2, got {r2.status_code}: {r2.text}"

            body2 = r2.json()
            _attach_json("originals admin bets page=2 json", body2)

            payload2 = body2.get("payload", {})
            assert isinstance(payload2.get("records"), list), f"Missing records list on page=2: {body2}"
            assert len(payload2["records"]) > 0, "Expected some records on page=2 when pages>=2"

            first_round_p1 = body["payload"]["records"][0].get("roundId")
            first_round_p2 = payload2["records"][0].get("roundId")
            assert first_round_p1 != first_round_p2, "Page=1 and Page=2 start with same roundId (pagination issue?)"
