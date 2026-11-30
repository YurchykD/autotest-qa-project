import json
import allure



# ---------- helpers ----------

def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _unwrap_payload(body):
    """
    Supports common API shapes:
      - {"payload": <list|dict>}
      - {"payload": {"items": [...]}}
      - {"payload": {"data": [...]}}
      - {"payload": {"reward": {...}}}
    """
    if not isinstance(body, dict):
        return body

    payload = body.get("payload", body)

    if isinstance(payload, dict):
        for key in ("items", "data", "results"):
            if key in payload:
                return payload[key]
        for key in ("reward", "item"):
            if key in payload and isinstance(payload[key], (dict, list)):
                return payload[key]

    return payload


def _assert_reward_full(item: dict, idx: int = 0):
    """Full reward contract used for GET-by-rank and post-update verification."""
    required = [
        "id",
        "rank",
        "xp",
        "ev",
        "levelUpBonus",
        "rakeback",
        "weeklyReward",
        "monthlyReward",
        "reloads",
        "vipHost",
        "levelUpBonusAmount",
        "createdAt",
        "updatedAt",
    ]
    missing = [k for k in required if k not in item]
    assert not missing, f"Reward #{idx} missing keys: {missing}. Actual keys: {list(item.keys())}"

    assert isinstance(item["id"], int)
    assert isinstance(item["rank"], str) and item["rank"]

    # Keeping the original expected types from your existing test
    assert isinstance(item["xp"], str)
    assert isinstance(item["ev"], str)
    assert isinstance(item["levelUpBonus"], str)
    assert isinstance(item["rakeback"], str)
    assert isinstance(item["weeklyReward"], str)
    assert isinstance(item["monthlyReward"], str)
    assert isinstance(item["reloads"], str)

    assert isinstance(item["vipHost"], bool)
    assert isinstance(item["levelUpBonusAmount"], int)
    assert isinstance(item["createdAt"], str)
    assert isinstance(item["updatedAt"], str)


def _assert_reward_list_item_min(item: dict, idx: int):
    """
    List endpoint often returns a summary object.
    Require only minimal keys and validate full contract only if it looks like full.
    """
    assert isinstance(item, dict), f"Reward list item #{idx} is not dict: {type(item)}"
    assert "id" in item, f"Reward list item #{idx} missing 'id'. Keys: {list(item.keys())}"
    assert isinstance(item["id"], int)

    # rank might be absent in some list summary variants; validate only if present
    if "rank" in item:
        assert isinstance(item["rank"], str) and item["rank"]

    # If the list already contains full fields, validate full contract too
    full_markers = {"xp", "ev", "levelUpBonus", "createdAt", "updatedAt"}
    if full_markers.issubset(set(item.keys())):
        _assert_reward_full(item, idx=idx)


def _pick_comparable_fields(reward: dict) -> dict:
    """
    Fields we expect to remain unchanged after a no-op update.
    If backend legitimately updates updatedAt on PUT, remove 'updatedAt' from this list.
    """
    keys = [
        "id",
        "rank",
        "xp",
        "ev",
        "levelUpBonus",
        "rakeback",
        "weeklyReward",
        "monthlyReward",
        "reloads",
        "vipHost",
        "levelUpBonusAmount",
        "createdAt",
        "updatedAt",
    ]
    return {k: reward.get(k) for k in keys}


# ---------- test ----------

@allure.title("Admin rewards: list + get by rank + update reward (no changes)")
@allure.description("""
Smoke test for Admin Rewards endpoints.

Steps:
1) Login as admin user with MFA
2) GET /rewards - verify 200 OK, payload is a list, validate minimal contract for first N items
3) GET /rewards/rank/unranked - verify 200 OK and full reward contract
4) PUT /rewards/{id} - send identical payload (no changes) and verify 200 OK
5) Re-GET /rewards/rank/unranked - verify reward has not changed after the no-op update

Expected Result:
- All endpoints return HTTP 200
- Rewards list endpoint returns a valid array payload
- Reward-by-rank endpoint returns a full reward object that matches the contract
- PUT request with unchanged payload succeeds
- No reward fields are modified after PUT (round-trip consistency)
""")
@allure.severity(allure.severity_level.NORMAL)
@allure.tag("admin", "rewards", "smoke", "contract")
@allure.feature("Admin Rewards")
@allure.story("No-op update should not change reward data")
def test_admin_check_rewards(api_base_url, user_pair, mfa_totp, main_auth_session):
    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login with MFA
    # 2) List rewards (allow summary objects)
    with allure.step("GET /rewards - verify list response and minimal contract"):
        resp = session.get(f"{api_base_url}/rewards", headers=headers)
        allure.attach(resp.text, name="GET /rewards raw", attachment_type=allure.attachment_type.JSON)
        assert resp.status_code == 200, f"GET /rewards failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = _unwrap_payload(body)

        assert payload is not None, f"No payload in /rewards response: {body}"
        assert isinstance(payload, list), f"Expected list payload, got {type(payload)}. Body: {body}"

        for idx, item in enumerate(payload[:25]):
            _assert_reward_list_item_min(item, idx)

        _attach_json(
            "Rewards list summary",
            {
                "count": len(payload),
                "sample": payload[:5],
            },
        )

    # 3) Get reward by rank (expect full object)
    rank_to_check = "unranked"
    with allure.step(f"GET /rewards/rank/{rank_to_check} - verify full reward contract"):
        resp = session.get(f"{api_base_url}/rewards/rank/{rank_to_check}", headers=headers)
        allure.attach(resp.text, name="GET /rewards/rank raw", attachment_type=allure.attachment_type.JSON)
        assert resp.status_code == 200, f"GET /rewards/rank/{rank_to_check} failed: {resp.status_code} {resp.text}"

        reward_body = resp.json()
        reward = _unwrap_payload(reward_body)

        assert reward is not None, f"No payload in /rewards/rank/{rank_to_check} response: {reward_body}"
        assert isinstance(reward, dict), f"Expected dict payload, got {type(reward)}. Body: {reward_body}"

        _assert_reward_full(reward, idx=0)
        assert reward["rank"] == rank_to_check, f"Expected rank '{rank_to_check}', got {reward.get('rank')}"

        reward_id = reward["id"]
        before_cmp = _pick_comparable_fields(reward)

        _attach_json("Selected reward (before PUT)", reward)

    # 4) PUT the same payload back (no changes)
    with allure.step(f"PUT /rewards/{reward_id} - send identical payload (no changes)"):
        _attach_json("PUT request body", reward)

        resp = session.put(f"{api_base_url}/rewards/{reward_id}", json=reward, headers=headers)
        allure.attach(resp.text, name="PUT /rewards raw", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"PUT /rewards/{reward_id} failed: {resp.status_code} {resp.text}"

        # Some APIs return summary after PUT. We will re-GET to verify no changes.

    # 5) Re-GET and verify nothing changed
    with allure.step(f"Re-GET /rewards/rank/{rank_to_check} - verify reward unchanged after PUT"):
        resp = session.get(f"{api_base_url}/rewards/rank/{rank_to_check}", headers=headers)
        allure.attach(resp.text, name="Re-GET /rewards/rank raw", attachment_type=allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Re-GET /rewards/rank/{rank_to_check} failed: {resp.status_code} {resp.text}"

        after_body = resp.json()
        after = _unwrap_payload(after_body)

        assert after is not None, f"No payload in re-GET response: {after_body}"
        assert isinstance(after, dict), f"Expected dict payload, got {type(after)}. Body: {after_body}"

        _assert_reward_full(after, idx=0)

        after_cmp = _pick_comparable_fields(after)
        _attach_json("Selected reward (after PUT)", after)

        assert after_cmp == before_cmp, (
            "Reward changed after PUT no-op.\n"
            f"Before: {before_cmp}\n"
            f"After:  {after_cmp}"
        )
