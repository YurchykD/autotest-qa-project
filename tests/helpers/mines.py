import json
import allure


def _attach(name: str, data):
    try:
        allure.attach(json.dumps(data, ensure_ascii=False, indent=2), name, allure.attachment_type.JSON)
    except Exception:
        allure.attach(str(data), name, allure.attachment_type.TEXT)


def play_one_mines_round(
    session,
    api_base_url,
    headers,
    unit,
    amount=0.15,
    number_of_mines=1,
    position_to_play=None,
    quick_game=False,
):
    if position_to_play is None:
        position_to_play = [0]

    # Create
    with allure.step("Create Mines game round"):
        create_game_payload = {
            "gameParams": {
                "numberOfMines": number_of_mines,
                "positions": [],
                "quickGame": quick_game
            },
            "walletParams": {
                "amount": amount,
                "unit": unit,
                "currency": "USD"
            }
        }

        resp = session.post(f"{api_base_url}/originals/mines", json=create_game_payload, headers=headers)

        _attach("Create game payload", create_game_payload)
        allure.attach(resp.text, name=f"Create game response (status {resp.status_code})", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Create Mines game failed: {resp.status_code} {resp.text}"
        create_payload = resp.json()["payload"]
        game_id = create_payload["id"]

    # Play
    with allure.step("Play one tile"):
        play_payload = {
            "betSlipId": game_id,
            "actionType": "mines-click-tile",
            "payload": {"position": position_to_play, "isMine": False}
        }

        resp = session.post(f"{api_base_url}/originals/play", json=play_payload, headers=headers)

        _attach("Play payload", play_payload)
        allure.attach(resp.text, name=f"Play response (status {resp.status_code})", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Play move failed: {resp.status_code} {resp.text}"

    # Cashout
    with allure.step("Cash out from Mines game"):
        cashout_payload = {"betSlipId": game_id, "actionType": "mines-cashout"}
        resp = session.post(f"{api_base_url}/originals/play", json=cashout_payload, headers=headers)

        _attach("Cashout payload", cashout_payload)
        allure.attach(resp.text, name=f"Cashout response (status {resp.status_code})", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Cashout failed: {resp.status_code} {resp.text}"
        status = resp.json()["payload"]["status"]
        assert status in ["won", "lost"], f"Unexpected game status: {status}"

    return game_id
