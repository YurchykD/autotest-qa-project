# test_check_deposit_bonus.py
import json
import requests
import allure

from tests.helpers.auth import login_with_mfa
from tests.helpers.finish_bonuses import finish_all_running_bonuses
from tests.helpers.common import default_headers

def _attach_json(name: str, data):
    try:
        allure.attach(json.dumps(data, ensure_ascii=False, indent=2), name, allure.attachment_type.JSON)
    except Exception:
        allure.attach(str(data), name, allure.attachment_type.TEXT)

@allure.title("Deposit bonus: create -> credit -> restrictions -> finish")
@allure.description(
    "Covers full DEPOSIT_BONUS flow:\n"
    "1) Login as main user\n"
    "2) Get latest completed deposit (admin deposits endpoint)\n"
    "3) Create deposit bonus for the user\n"
    "4) Verify bonus is created (admin bonuses list)\n"
    "5) Credit the bonus to a specific deposit\n"
    "6) Verify bonus appears for user (/user/bonuses) and is active\n"
    "7) Verify gift/tip is blocked while bonus is active\n"
    "8) Verify Mines bet is blocked (game not allowed for this bonus)\n"
    "9) Finish the bonus\n"
    "10) Verify bonus is finished (admin bonuses list)"
)
def test_check_deposit_bonus_flow(api_base_url, user_pair, mfa_totp):
    session = requests.Session()
    headers = default_headers()

    main_user = user_pair["main"]
    target_user = user_pair["target"]

    user_id = main_user["userId"]
    email = main_user["email"]
    password = main_user["password"]

    # ------------------------------------------------------------
    # 1) Login as main user
    # ------------------------------------------------------------
    with allure.step("1) Login as main user"):
        token = login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=email,
            password=password,
            mfa_totp=mfa_totp,
            headers=headers,
        )

        assert token
        assert headers.get("X-Token") == token

    with allure.step("PRECONDITION: Finish all open/active bonuses"):
        finish_all_running_bonuses(
            session=session,
            api_base_url=api_base_url,
            user_id=user_id,
            headers=headers,
            mfa_totp=mfa_totp,
        )

    # ------------------------------------------------------------
    # 2) Get user deposits info (admin endpoint) and pick latest completed deposit
    # ------------------------------------------------------------
    with allure.step("2) Get user deposits info and pick latest completed deposit"):
        url = f"{api_base_url}/admin/user/{user_id}/deposits/1"
        resp = session.get(url, headers=headers)
        allure.attach(resp.text, f"Deposits response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Failed to get deposits: {resp.status_code} {resp.text}"
        payload = resp.json().get("payload") or {}
        rows = payload.get("rows") or []
        assert rows, "No deposits returned for user"

        completed = [d for d in rows if d.get("status") == "completed" and d.get("id")]
        assert completed, "No completed deposits found"

        deposit = completed[0]  # API returns newest first in the provided example
        deposit_id = deposit["id"]
        deposit_dollar = float(deposit.get("dollar") or 0)
        deposit_crypto = (deposit.get("crypto") or "").upper()
        assert deposit_crypto, f"Deposit crypto is empty: {deposit}"

        unit = f"{deposit_crypto}_DOLLAR"
        _attach_json(
            "Selected deposit",
            {
                "deposit_id": deposit_id,
                "deposit_dollar": deposit_dollar,
                "deposit_crypto": deposit_crypto,
                "unit": unit,
                "raw": deposit,
            },
        )

    # ------------------------------------------------------------
    # 3) Create bonus
    # ------------------------------------------------------------
    with allure.step("3) Create deposit bonus"):
        create_payload = {
            "userId": user_id,
            "bonusPercentage": 100,
            "maxBetPerRound": 5,
            "mfaCode": mfa_totp.now(),
            "wageredRequirement": 1,
            "gameCategoryAllowed": "slots",
        }

        resp = session.post(f"{api_base_url}/api/v1/bonuses", json=create_payload, headers=headers)

        safe_payload = dict(create_payload)
        safe_payload["mfaCode"] = "***"
        _attach_json("Create bonus payload (masked)", safe_payload)
        allure.attach(resp.text, f"Create bonus response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code in (200, 201), f"Bonus creation failed: {resp.status_code} {resp.text}"
        created_bonus_payload = (resp.json() or {}).get("payload") or {}

        # basic contract checks (as per example)
        assert created_bonus_payload.get("gameCategoryAllowed") == "slots"
        assert created_bonus_payload.get("maxBetPerRound") == 5
        assert created_bonus_payload.get("wageredRequirement") == 1

    # ------------------------------------------------------------
    # 4) Check that bonus created (find newest 'created' DEPOSIT_BONUS matching parameters)
    # ------------------------------------------------------------
    with allure.step("4) Verify bonus is created and capture bonusId"):
        resp = session.get(f"{api_base_url}/api/v1/bonuses?userId={user_id}", headers=headers)
        allure.attach(resp.text, f"Bonuses list response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Failed to get bonuses list: {resp.status_code} {resp.text}"
        data = (resp.json() or {}).get("data") or []
        assert data, "Bonuses list is empty"

        candidates = []
        for b in data:
            if b.get("type") != "DEPOSIT_BONUS":
                continue
            if b.get("status") != "created":
                continue
            if b.get("bonusPercentage") != 100:
                continue
            p = b.get("payload") or {}
            if p.get("gameCategoryAllowed") != "slots":
                continue
            if p.get("maxBetPerRound") != 5:
                continue
            if p.get("wageredRequirement") != 1:
                continue
            candidates.append(b)

        assert candidates, "No matching newly created DEPOSIT_BONUS found"

        # take newest by id
        candidates.sort(key=lambda x: int(x.get("id") or 0), reverse=True)
        bonus = candidates[0]
        bonus_id = int(bonus["id"])

        _attach_json("Matched created bonus", bonus)

    # ------------------------------------------------------------
    # 5) Credit the bonus to deposit
    # ------------------------------------------------------------
    with allure.step("5) Credit bonus to selected deposit"):
        credit_payload = {
            "depositId": deposit_id,
            "bonusId": bonus_id,
            "userId": user_id,
            "mfaCode": mfa_totp.now(),
        }
        resp = session.post(f"{api_base_url}/api/v1/bonuses/deposit", json=credit_payload, headers=headers)

        safe_payload = dict(credit_payload)
        safe_payload["mfaCode"] = "***"
        _attach_json("Credit bonus payload (masked)", safe_payload)
        allure.attach(resp.text, f"Credit bonus response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Credit bonus failed: {resp.status_code} {resp.text}"

    # ------------------------------------------------------------
    # 6) Check that bonus shown on FE Transactions page (/user/bonuses)
    # ------------------------------------------------------------
    with allure.step("6) Verify bonus is visible for user and is active"):
        resp = session.get(f"{api_base_url}/user/bonuses?page=1&size=10", headers=headers)
        allure.attach(resp.text, f"/user/bonuses response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code in (200, 304), f"Failed to get /user/bonuses: {resp.status_code} {resp.text}"

        # On 304, server says "Not Modified"; still, most test runs won't have cache headers.
        # If 304 happens, re-fetch without cache headers.
        if resp.status_code == 304:
            no_cache_headers = dict(headers)
            no_cache_headers["Cache-Control"] = "no-cache"
            resp = session.get(f"{api_base_url}/user/bonuses?page=1&size=10", headers=no_cache_headers)
            allure.attach(resp.text, f"/user/bonuses (no-cache) response (status {resp.status_code})", allure.attachment_type.JSON)
            assert resp.status_code == 200, f"Failed to get /user/bonuses after 304: {resp.status_code} {resp.text}"

        payload = (resp.json() or {}).get("payload") or {}
        bonuses = payload.get("data") or []

        found = next((b for b in bonuses if int(b.get("id") or 0) == bonus_id), None)
        assert found, f"Bonus id={bonus_id} not found in /user/bonuses"

        assert found.get("type") == "DEPOSIT_BONUS"
        assert found.get("status") in ("open", "active"), (
    f"Expected bonus to be open/active after credit, got: {found.get('status')}"
)

        dp = found.get("depositPayload") or {}
        assert int(dp.get("depositId") or 0) == int(deposit_id), "depositId mismatch in depositPayload"
        assert dp.get("unit") == unit, f"Expected unit {unit}, got {dp.get('unit')}"

        # depositedAmount can differ slightly depending on rounding / backend, so compare loosely if present
        if "depositedAmount" in dp:
            assert float(dp["depositedAmount"]) > 0, "Expected depositedAmount > 0"

        _attach_json("Active bonus from /user/bonuses", found)

    # ------------------------------------------------------------
    # 7) Try to tip while bonus active (should be blocked)
    # ------------------------------------------------------------
    with allure.step("7) Verify tipping is blocked while bonus is active"):
        tip_payload = {
            "username": target_user["name"],
            "amount": 0.2,
            "walletUnit": unit,
            "mfaCode": mfa_totp.now(),
            "type": "marketing",
        }

        resp = session.post(f"{api_base_url}/user/gift", json=tip_payload, headers=headers)
        safe_tip = dict(tip_payload)
        safe_tip["mfaCode"] = "***"
        _attach_json("Tip payload (masked)", safe_tip)
        allure.attach(resp.text, f"Tip response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 403, f"Expected 403 when tipping with active bonus, got {resp.status_code}"
        msg = (resp.json() or {}).get("message")
        assert msg == "USER_HAS_BONUS_RUNNING", f"Unexpected error message: {msg}"

    # ------------------------------------------------------------
    # 8) Try to make bet in Mines (should be blocked)
    # ------------------------------------------------------------
    with allure.step("8) Verify Mines bet is blocked (game not allowed for this bonus)"):
        mines_payload = {
            "gameParams": {"numberOfMines": 2, "positions": [], "quickGame": False},
            "walletParams": {"amount": 1, "unit": unit, "currency": "USD"},
        }

        resp = session.post(f"{api_base_url}/originals/mines", json=mines_payload, headers=headers)
        _attach_json("Mines payload", mines_payload)
        allure.attach(resp.text, f"Mines response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 400, f"Expected 400 for Mines with slots-only bonus, got {resp.status_code}"
        msg = (resp.json() or {}).get("message") or ""
        assert "not allowed" in msg.lower(), f"Unexpected message: {msg}"

    # ------------------------------------------------------------
    # 9) Finish the bonus
    # ------------------------------------------------------------
    with allure.step("9) Finish the bonus"):
        finish_payload = {"status": "finished", "mfaCode": mfa_totp.now()}
        resp = session.patch(f"{api_base_url}/api/v1/bonuses/{bonus_id}", json=finish_payload, headers=headers)

        safe_finish = dict(finish_payload)
        safe_finish["mfaCode"] = "***"
        _attach_json("Finish bonus payload (masked)", safe_finish)
        allure.attach(resp.text, f"Finish bonus response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Failed to finish bonus: {resp.status_code} {resp.text}"

    # ------------------------------------------------------------
    # 10) Check that bonus is finished
    # ------------------------------------------------------------
    with allure.step("10) Verify bonus is finished in bonuses list"):
        resp = session.get(f"{api_base_url}/api/v1/bonuses?userId={user_id}", headers=headers)
        allure.attach(resp.text, f"Bonuses list (post-finish) response (status {resp.status_code})", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Failed to get bonuses list after finish: {resp.status_code} {resp.text}"
        data = (resp.json() or {}).get("data") or []

        finished = next((b for b in data if int(b.get("id") or 0) == bonus_id), None)
        assert finished, f"Bonus id={bonus_id} not found in bonuses list after finish"
        assert finished.get("status") == "finished", f"Expected finished status, got: {finished.get('status')}"

        _attach_json("Finished bonus", finished)
