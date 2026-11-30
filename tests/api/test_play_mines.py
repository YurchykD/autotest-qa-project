import pytest
import requests
import allure
import json
import time

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

@pytest.mark.smoke
@allure.title("Play Mines game, cash out, and verify TRX_DOLLAR wallet balance change (MFA)")
def test_play_mines_with_cashout(api_base_url, user_pair, mfa_totp):
    """
    Test case: Play Mines game, cash out, and verify TRX_DOLLAR wallet balance change (MFA)
    Steps:
    1. Login with user credentials + MFA
    2. Fetch initial TRX_DOLLAR balance
    3. Create Mines game round
    4. Play tile 0 in Mines game
    5. Cash out from Mines game
    6. Fetch updated TRX_DOLLAR balance
    7. Validate that balance changed after game
    """
    user = user_pair["target"]
    email = user["email"]
    password = user["password"]

    unit = "TRX_DOLLAR"
    play_amount = 0.15
    position_to_play = [0]

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login (MFA)
    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=email,
        password=password,
        mfa_totp=mfa_totp,
        headers=headers,
    )

    # Step 2: Get initial TRX_DOLLAR balance
    with allure.step("Fetch initial TRX_DOLLAR balance"):
        response = session.get(f"{api_base_url}/user", headers=headers)
        allure.attach(response.text, name="User info", attachment_type=allure.attachment_type.JSON)
        assert response.status_code == 200

        wallets = response.json()["payload"]["wallets"]
        eth_wallet = next(w for w in wallets if w["unit"] == unit)
        initial_balance = eth_wallet["balance"]

        allure.attach(str(initial_balance), name="Initial TRX_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)

    # Step 3: Create game round
    with allure.step("Create Mines game round"):
        create_game_payload = {
            "gameParams": {
                "numberOfMines": 1,
                "positions": [],
                "quickGame": False
            },
            "walletParams": {
                "amount": play_amount,
                "unit": unit,
                "currency": "USD"
            }
        }
        response = session.post(f"{api_base_url}/originals/mines", json=create_game_payload, headers=headers)

        allure.attach(json.dumps(create_game_payload), name="Create game payload", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Create game response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        game_id = response.json()["payload"]["id"]

    # Step 4: Play tile [0]
    with allure.step("Play tile 0 in Mines game"):
        play_payload = {
            "betSlipId": game_id,
            "actionType": "mines-click-tile",
            "payload": {
                "position": position_to_play,
                "isMine": False
            }
        }
        response = session.post(f"{api_base_url}/originals/play", json=play_payload, headers=headers)

        allure.attach(json.dumps(play_payload), name="Play move payload", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Play move response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200

    # Step 5: Cash out
    with allure.step("Cash out from Mines game"):
        cashout_payload = {
            "betSlipId": game_id,
            "actionType": "mines-cashout"
        }
        response = session.post(f"{api_base_url}/originals/play", json=cashout_payload, headers=headers)

        allure.attach(json.dumps(cashout_payload), name="Cashout payload", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Cashout response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200
        assert response.json()["payload"]["status"] in ["won", "lost"]

    # Step 6: Check balance again
    time.sleep(1)  # Wait for balance update

    with allure.step("Fetch updated TRX_DOLLAR balance"):
        response = session.get(f"{api_base_url}/user", headers=headers)
        allure.attach(response.text, name="User info after cashout", attachment_type=allure.attachment_type.JSON)
        assert response.status_code == 200

        wallets = response.json()["payload"]["wallets"]
        eth_wallet = next(w for w in wallets if w["unit"] == unit)
        updated_balance = eth_wallet["balance"]

        allure.attach(str(updated_balance), name="Updated TRX_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)

    with allure.step("Validate that balance changed after game"):
        assert updated_balance != initial_balance, (
            f"Balance did not change. Initial: {initial_balance}, Updated: {updated_balance}"
        )
