# test_admin_check_user_bets.py

import json
from datetime import datetime, timedelta, timezone

import allure
import pytest

pytestmark = pytest.mark.smoke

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


def _assert_bet_shape(b: dict, expected_user_id: int):
    required = [
        "id",
        "bet",
        "win",
        "game",
        "finished",
        "gameId",
        "actionId",
        "action",
        "userCurrencyAmount",
        "balanceBefore",
        "balanceAfter",
        "createdAt",
        "userId",
        "unit",
        "currency",
    ]
    for k in required:
        assert k in b, f"Missing '{k}' in bet: {b}"

    assert isinstance(b["id"], int)
    assert isinstance(b["bet"], (int, float))
    assert isinstance(b["win"], (int, float))
    assert isinstance(b["game"], str) and b["game"]
    assert b["finished"] is None or isinstance(b["finished"], bool), (
        f"finished must be bool or null: {b}"
    )
    assert isinstance(b["gameId"], str) and b["gameId"]
    assert isinstance(b["actionId"], str) and b["actionId"]
    assert isinstance(b["action"], str) and b["action"]
    assert isinstance(b["userCurrencyAmount"], (int, float))
    assert isinstance(b["balanceBefore"], (int, float))
    assert isinstance(b["balanceAfter"], (int, float))
    assert isinstance(b["unit"], str) and b["unit"]
    assert isinstance(b["currency"], str) and b["currency"]
    assert b["userId"] == expected_user_id

    _parse_iso_z(b["createdAt"])


@allure.title("Admin user: check bets history page=1 and statistics availability")
def test_admin_check_user_bets(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/bets/1?fromDate=...&toDate=...
    3) Validate response status, payload structure and bet fields (page=1 only)
    4) Validate bets are sorted by createdAt DESC (page=1)
    5) GET /admin/user/{user_id}/statistics for the same period
    6) Validate statistics payload exists and totalBets == totalCount

    Safety:
    - Read-only test (GET only)
    - Uses historical date range only
    - No pagination / no balance-changing actions
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    # 1) Login

    # date range (dynamic, stable)
    to_date = datetime.now(timezone.utc).date()
    from_date = (datetime.now(timezone.utc) - timedelta(days=365)).date()
    params = {"fromDate": from_date.isoformat(), "toDate": to_date.isoformat()}

    # 2) GET bets page=1
    with allure.step("GET /admin/user/{user_id}/bets/1"):
        url = f"{api_base_url}/admin/user/{user_id}/bets/1"
        r = session.get(url, headers=headers, params=params)

        allure.attach(r.url, "Request URL (bets page=1)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (bets page=1)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text

        body = r.json()
        _attach_json("bets page=1 response", body)

        assert "payload" in body and isinstance(body["payload"], dict)
        payload = body["payload"]

        assert "bets" in payload and isinstance(payload["bets"], list)
        assert "totalCount" in payload

        bets = payload["bets"]
        total_count = int(payload["totalCount"])

        assert total_count >= 0
        # If total_count > 0, page=1 should typically have some bets
        if total_count > 0:
            assert len(bets) > 0, "totalCount > 0 but page=1 bets list is empty"

    # 3) Validate bet objects (sample)
    with allure.step("Validate bet objects (page=1 sample)"):
        for b in bets[:20]:
            _assert_bet_shape(b, expected_user_id=user_id)

    # 4) Sorting check (page=1)
    with allure.step("Validate createdAt DESC ordering (page=1)"):
        if len(bets) >= 2:
            times = [_parse_iso_z(b["createdAt"]) for b in bets]
            for i in range(len(times) - 1):
                assert times[i] >= times[i + 1], "Page=1 not sorted DESC by createdAt"

    # 5) GET statistics
    with allure.step("GET /admin/user/{user_id}/statistics"):
        stat_url = f"{api_base_url}/admin/user/{user_id}/statistics"
        r2 = session.get(stat_url, headers=headers, params=params)

        allure.attach(r2.url, "Request URL (statistics)", allure.attachment_type.TEXT)
        allure.attach(r2.text, "Response (statistics)", allure.attachment_type.JSON)

        assert r2.status_code == 200, r2.text

        stat_body = r2.json()
        _attach_json("statistics response", stat_body)

        assert "payload" in stat_body and isinstance(stat_body["payload"], dict)
        assert "statistics" in stat_body["payload"] and isinstance(stat_body["payload"]["statistics"], dict)

        stats = stat_body["payload"]["statistics"]
        for k in ["totalBets", "betAmount", "winAmount"]:
            assert k in stats, f"Missing '{k}' in statistics: {stats}"

    # 6) Minimal consistency check (stable)
    with allure.step("Validate totalBets equals totalCount"):
        assert int(stats["totalBets"]) == total_count
