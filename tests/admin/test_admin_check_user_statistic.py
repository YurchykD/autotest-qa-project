# test_admin_check_user_statistic.py

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _parse_iso_z(dt: str) -> datetime:
    # Example: "2026-01-29T18:01:08.505Z"
    if dt.endswith("Z"):
        dt = dt[:-1] + "+00:00"
    return datetime.fromisoformat(dt).astimezone(timezone.utc)


def _assert_amount_unit_list(items: Any, *, allow_empty: bool = True):
    assert isinstance(items, list), f"Expected list, got {type(items)}: {items}"
    if not allow_empty:
        assert len(items) > 0, "Expected non-empty list"

    for it in items:
        assert isinstance(it, dict), f"Expected dict item, got {type(it)}: {it}"
        assert "amount" in it and "unit" in it, f"Missing amount/unit keys: {it}"
        assert isinstance(it["amount"], (int, float)), f"amount should be number: {it}"
        assert isinstance(it["unit"], str) and it["unit"], f"unit should be non-empty str: {it}"


def _assert_reward_claims(items: Any):
    assert isinstance(items, list), f"Expected list, got {type(items)}: {items}"
    for it in items:
        assert isinstance(it, dict), f"Expected dict item, got {type(it)}: {it}"
        for k in ["amount", "kind", "unit"]:
            assert k in it, f"Missing '{k}' in reward claim: {it}"
        assert isinstance(it["amount"], (int, float)), f"amount should be number: {it}"
        assert isinstance(it["kind"], str) and it["kind"], f"kind should be non-empty str: {it}"
        assert isinstance(it["unit"], str) and it["unit"], f"unit should be non-empty str: {it}"


def _assert_reload_data(items: Any):
    assert isinstance(items, list), f"Expected list, got {type(items)}: {items}"
    for it in items:
        assert isinstance(it, dict), f"Expected dict item, got {type(it)}: {it}"
        for k in ["amount", "kind", "unit"]:
            assert k in it, f"Missing '{k}' in reloadData: {it}"
        assert isinstance(it["amount"], (int, float)), f"amount should be number: {it}"
        assert isinstance(it["kind"], str) and it["kind"], f"kind should be non-empty str: {it}"
        assert isinstance(it["unit"], str) and it["unit"], f"unit should be non-empty str: {it}"


def _assert_wallets(items: Any, expected_user_id: int):
    assert isinstance(items, list), f"wallets should be list: {items}"
    assert len(items) > 0, "Expected at least 1 wallet"

    for w in items:
        assert isinstance(w, dict), f"Wallet item should be dict: {w}"
        for k in ["id", "balance", "unit", "createdAt", "updatedAt", "userId"]:
            assert k in w, f"Wallet missing '{k}': {w}"

        assert isinstance(w["id"], int), f"wallet.id should be int: {w}"
        assert isinstance(w["balance"], (int, float)), f"wallet.balance should be number: {w}"
        assert isinstance(w["unit"], str) and w["unit"], f"wallet.unit should be non-empty str: {w}"
        assert w["userId"] == expected_user_id, f"wallet.userId mismatch: {w}"

        _parse_iso_z(w["createdAt"])
        _parse_iso_z(w["updatedAt"])


def _assert_rewards_data(obj: Any):
    assert isinstance(obj, dict), f"rewardsData should be dict: {obj}"

    # These are nullable fields in the example
    for k in ["rakebackWalletsInfo", "dailyRewardClaimable", "weeklyWalletInfo", "monthlyWalletInfo"]:
        assert k in obj, f"rewardsData missing '{k}': {obj}"

    assert "unlockedLevelupBonuses" in obj, f"rewardsData missing unlockedLevelupBonuses: {obj}"
    bonuses = obj["unlockedLevelupBonuses"]
    assert isinstance(bonuses, list), f"unlockedLevelupBonuses should be list: {bonuses}"

    for b in bonuses:
        assert isinstance(b, dict), f"bonus should be dict: {b}"
        for k in ["rank", "amount", "unit"]:
            assert k in b, f"bonus missing '{k}': {b}"
        assert isinstance(b["rank"], str) and b["rank"], f"rank should be non-empty str: {b}"
        assert isinstance(b["amount"], (int, float)), f"amount should be number: {b}"
        assert isinstance(b["unit"], str) and b["unit"], f"unit should be non-empty str: {b}"


def _assert_user_rewards(items: Any):
    assert isinstance(items, list), f"userRewards should be list: {items}"
    for it in items:
        assert isinstance(it, dict), f"userRewards item should be dict: {it}"
        for k in ["amount", "wallets", "type"]:
            assert k in it, f"userRewards missing '{k}': {it}"
        assert isinstance(it["amount"], (int, float)), f"userRewards.amount should be number: {it}"
        assert isinstance(it["type"], str) and it["type"], f"userRewards.type should be non-empty str: {it}"

        # wallets can be either dict or a JSON string (as in your example)
        assert isinstance(it["wallets"], (dict, str)), f"userRewards.wallets should be dict or str: {it}"
        if isinstance(it["wallets"], str):
            # best-effort: validate it's JSON
            try:
                json.loads(it["wallets"])
            except Exception as e:
                raise AssertionError(f"userRewards.wallets string is not valid JSON: {it['wallets']}") from e


def _assert_affiliate_unclaimed(obj: Any):
    assert isinstance(obj, dict), f"affiliateUnclaimed should be dict: {obj}"
    # Values can be numbers (usually)
    for k, v in obj.items():
        assert isinstance(k, str) and k, f"affiliateUnclaimed key invalid: {k}"
        assert v is None or isinstance(v, (int, float)), f"affiliateUnclaimed[{k}] should be number or null: {v}"


@allure.title("Admin user: check overview statistics payload integrity")
def test_admin_check_user_statistic(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/overview
    3) Validate response status and full payload structure
    4) Validate numeric summaries, rewards data, reload data and tips
    5) Validate wallets list and userId consistency

    Safety:
    - Read-only statistics verification
    - No balance-changing or reward-claiming actions performed
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    admin_session, headers = main_auth_session

    # 1) login as main user

    # 2) open admin user overview
    with allure.step("GET /admin/user/<userId>/overview"):
        url = f"{api_base_url}/admin/user/{user_id}/overview"
        r = admin_session.get(url, headers=headers)

        allure.attach(r.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response", allure.attachment_type.JSON)

        assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"

        body = r.json()
        _attach_json("admin user overview json", body)

        assert "payload" in body and isinstance(body["payload"], dict), f"Missing payload: {body}"
        p = body["payload"]

    with allure.step("Validate top-level payload keys exist"):
        expected_keys = [
            "wagered",
            "wins",
            "deposits",
            "withdrawals",
            "couponClaims",
            "affiliateClaims",
            "rewardsData",
            "tipsSent",
            "tipsReceived",
            "rewardClaims",
            "dailyAvailable",
            "rakebackAvailable",
            "affiliateUnclaimed",
            "userRewards",
            "expectedValue",
            "reloadData",
            "netReward",
            "netRewardPerCurrency",
            "wallets",
        ]
        for k in expected_keys:
            assert k in p, f"Missing '{k}' in payload: keys={list(p.keys())}"

    with allure.step("Validate amount/unit lists"):
        _assert_amount_unit_list(p["wagered"])
        _assert_amount_unit_list(p["wins"])
        _assert_amount_unit_list(p["couponClaims"])
        _assert_amount_unit_list(p["affiliateClaims"])
        _assert_amount_unit_list(p["tipsSent"])
        _assert_amount_unit_list(p["tipsReceived"])
        _assert_amount_unit_list(p["expectedValue"])

        # deposits/withdrawals have unit like "BTC" not "BTC_DOLLAR" but same shape
        _assert_amount_unit_list(p["deposits"])
        _assert_amount_unit_list(p["withdrawals"])

    with allure.step("Validate rewards / reload lists"):
        _assert_rewards_data(p["rewardsData"])
        _assert_reward_claims(p["rewardClaims"])
        _assert_reload_data(p["reloadData"])

    with allure.step("Validate misc objects"):
        assert isinstance(p["dailyAvailable"], dict), f"dailyAvailable should be dict: {p['dailyAvailable']}"
        assert isinstance(p["rakebackAvailable"], dict), f"rakebackAvailable should be dict: {p['rakebackAvailable']}"
        _assert_affiliate_unclaimed(p["affiliateUnclaimed"])
        _assert_user_rewards(p["userRewards"])

    with allure.step("Validate netReward fields (best-effort)"):
        # In your example netReward is a weird concatenated string — keep it loose but present.
        assert p["netReward"] is None or isinstance(p["netReward"], (str, int, float)), f"netReward unexpected: {p['netReward']}"
        assert isinstance(p["netRewardPerCurrency"], dict), f"netRewardPerCurrency should be dict: {p['netRewardPerCurrency']}"

    with allure.step("Validate wallets"):
        _assert_wallets(p["wallets"], expected_user_id=user_id)
