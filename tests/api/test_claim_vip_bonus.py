import requests
import allure
import json

from tests.helpers.admin import set_user_xp
from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers
from tests.helpers.mines import play_one_mines_round
from tests.helpers.wallet import get_wallet_balance


@allure.title("VIP: claim level-up bonus after reaching next rank")
def test_claim_vip_bonus(api_base_url, user_pair, mfa_totp):
    """
    Test case:
    1. Login as main user
    2. Set user XP to 999 via admin API
    3. Play one Mines round (bet $1) -> gain +1 XP (reach 1000 XP)
    4. Verify level-up bonus appears in rewards (/user/reward/v2)
    5. Claim level-up bonus (/user/claim-reward)
    6. Verify wallet balance increased by claimed bonus amount
    """

    user = user_pair["main"]
    email = user["email"]
    password = user["password"]
    user_id = user["userId"]

    # We can bet in TRX, but bonus can be in any unit (e.g. TRX_DOLLAR)
    bet_unit = "TRX_DOLLAR"
    bet_amount = 1
    position_to_play = [0]

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login
    with allure.step("Login as main user"):
        token = login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=email,
            password=password,
            mfa_totp=mfa_totp,
            headers=headers,
        )
        assert headers.get("X-Token") == token

    # Step 2: Set XP to 999 via admin
    with allure.step("Set user XP to 999 via admin API"):
        set_user_xp(
            session=session,
            api_base_url=api_base_url,
            headers=headers,
            user_id=user_id,
            xp_value=999
        )

    # Step 3: Play one Mines round to gain XP
    with allure.step("Play one Mines round (bet $1) to gain XP"):
        game_id = play_one_mines_round(
            session=session,
            api_base_url=api_base_url,
            headers=headers,
            unit=bet_unit,
            amount=bet_amount,
            number_of_mines=1,
            position_to_play=position_to_play,
            quick_game=False
        )
        allure.attach(str(game_id), "Mines betSlipId", allure.attachment_type.TEXT)

    # Step 4: Get unlocked level-up bonus from rewards
    with allure.step("Get unlocked level-up bonus from /user/reward/v2"):
        response = session.get(f"{api_base_url}/user/reward/v2", headers=headers)
        allure.attach(response.text, "Rewards response", allure.attachment_type.JSON)

        assert response.status_code == 200
        rewards_payload = response.json()["payload"]

        bonuses = rewards_payload.get("unlockedLevelupBonuses", [])
        assert len(bonuses) > 0, "No unlockedLevelupBonuses found (bonus not unlocked)"

        # In case multiple bonuses exist, take the first one.
        bonus = bonuses[0]
        bonus_amount = float(bonus["amount"])
        bonus_unit = bonus["unit"]
        bonus_rank = bonus["rank"]

        allure.attach(
            json.dumps({
                "bonus_rank": bonus_rank,
                "bonus_unit": bonus_unit,
                "bonus_amount": bonus_amount,
                "all_bonuses": bonuses
            }),
            "Unlocked level-up bonus details",
            allure.attachment_type.JSON
        )

    # Step 5: Balance before claim (for bonus unit!)
    with allure.step(f"Get initial balance for bonus unit {bonus_unit}"):
        balance_before = get_wallet_balance(session, api_base_url, bonus_unit, headers)
        allure.attach(str(balance_before), f"Balance before ({bonus_unit})", allure.attachment_type.TEXT)

    # Step 6: Claim level-up bonus
    with allure.step("Claim level-up bonus"):
        claim_payload = {
            "kind": "levelUpBonus",
            "unit": bonus_unit,
            "rank": bonus_rank,
            "slug": "",
            "referenceId": ""
        }

        response = session.put(
            f"{api_base_url}/user/claim-reward",
            json=claim_payload,
            headers=headers
        )

        allure.attach(json.dumps(claim_payload), "Claim payload", allure.attachment_type.JSON)
        allure.attach(response.text, "Claim response", allure.attachment_type.JSON)

        assert response.status_code == 200

        claims = response.json()["payload"].get("claims", [])
        assert len(claims) > 0, "No claims returned"

        # Find claim for bonus_unit
        claimed = next((c for c in claims if c.get("unit") == bonus_unit), None)
        assert claimed is not None, f"No claim found for unit {bonus_unit}"

        claimed_amount = float(claimed["amount"])
        assert abs(claimed_amount - bonus_amount) < 0.001, (
            f"Claimed amount {claimed_amount} != expected bonus amount {bonus_amount}"
        )

    # Step 7: Verify balance increased by claimed bonus amount
    with allure.step("Verify balance increased by claimed bonus amount"):
        balance_after = get_wallet_balance(session, api_base_url, bonus_unit, headers)
        diff = balance_after - balance_before

        allure.attach(
            json.dumps({
                "bonus_unit": bonus_unit,
                "balance_before": balance_before,
                "balance_after": balance_after,
                "claimed_bonus_amount": claimed_amount,
                "difference": diff
            }),
            "Balance verification",
            allure.attachment_type.JSON
        )

        assert abs(diff - claimed_amount) < 0.01, (
            f"Balance did not increase correctly. Expected +{claimed_amount}, got +{diff}"
        )
