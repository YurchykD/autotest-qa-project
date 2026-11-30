# test_admin_check_user_balance.py

import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN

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


def _as_decimal_str(value: Decimal) -> str:
    return format(value, "f")


def _pick_wallet(payload: list, preferred_unit: str = "BTC_DOLLAR") -> dict:
    for w in payload:
        if w.get("unit") == preferred_unit:
            return w
    assert payload, "Wallets payload is empty"
    return payload[0]


@allure.title("Admin user: check wallets list and balance update rules (increase forbidden, decrease allowed)")
def test_admin_check_user_balance(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{user_id}/wallets -> validate payload and pick one wallet
    3) PUT /admin/user/{user_id}/balance with increased newBalance -> expect 400 CANT_ADD_BALANCE
    4) PUT /admin/user/{user_id}/balance with decreased newBalance (small delta) -> expect 200
    5) GET /admin/user/{user_id}/wallets again -> ensure updated balance is shown

    Safety:
    - Increase must be rejected by backend (we assert it)
    - Decrease is one-way (cannot restore because add is forbidden)
    - Decrease runs only if balance is above a safe floor threshold
    """

    main_user = user_pair["main"]
    user_id = int(main_user["userId"])

    session, headers = main_auth_session

    with allure.step("2) GET /admin/user/{user_id}/wallets"):
        url_wallets = f"{api_base_url}/admin/user/{user_id}/wallets"
        r = session.get(url_wallets, headers=headers)

        allure.attach(r.url, "Request URL (wallets)", allure.attachment_type.TEXT)
        allure.attach(r.text, "Response (wallets)", allure.attachment_type.JSON)

        assert r.status_code == 200, r.text
        body = r.json()
        _attach_json("wallets response", body)

        assert "payload" in body and isinstance(body["payload"], list), f"Expected payload list: {body}"
        wallets = body["payload"]
        assert wallets, "Expected at least 1 wallet"

        wallet = _pick_wallet(wallets, preferred_unit="BTC_DOLLAR")
        wallet_id = int(wallet["id"])
        unit = wallet["unit"]
        original_balance = Decimal(str(wallet["balance"]))

    url_balance = f"{api_base_url}/admin/user/{user_id}/balance"

    with allure.step("3) PUT /admin/user/{user_id}/balance (increase) -> expect CANT_ADD_BALANCE"):
        increased_balance = (original_balance + Decimal("0.0001")).quantize(Decimal("0.0001"), rounding=ROUND_DOWN)
        inc_payload = {"newBalance": _as_decimal_str(increased_balance), "walletId": wallet_id, "unit": unit}

        r_inc = session.put(url_balance, headers=headers, json=inc_payload)

        allure.attach(json.dumps(inc_payload, indent=2), "Request body (increase)", allure.attachment_type.JSON)
        allure.attach(r_inc.text, "Response (increase)", allure.attachment_type.JSON)

        assert r_inc.status_code == 400, f"Expected 400, got {r_inc.status_code}: {r_inc.text}"
        inc_body = r_inc.json()
        assert inc_body.get("message") == "CANT_ADD_BALANCE", f"Unexpected error: {inc_body}"

    # === Decrease (always, but with floor guard) ===
    with allure.step("4) PUT /admin/user/{user_id}/balance (decrease small delta) -> expect 200"):
        delta = Decimal("0.0001")  # your preferred minimal decrease
        floor = Decimal("1")      # safety: never drain wallet below this

        if original_balance <= floor + delta:
            allure.attach(
                f"Skip decrease: balance={original_balance} <= floor+delta={floor + delta}",
                "Decrease skipped",
                allure.attachment_type.TEXT,
            )
            return  # safe exit

        decreased_balance = (original_balance - delta).quantize(Decimal("0.0001"), rounding=ROUND_DOWN)
        dec_payload = {"newBalance": _as_decimal_str(decreased_balance), "walletId": wallet_id, "unit": unit}

        r_dec = session.put(url_balance, headers=headers, json=dec_payload)

        allure.attach(json.dumps(dec_payload, indent=2), "Request body (decrease)", allure.attachment_type.JSON)
        allure.attach(r_dec.text, "Response (decrease)", allure.attachment_type.JSON)

        assert r_dec.status_code == 200, f"Expected 200, got {r_dec.status_code}: {r_dec.text}"
        dec_body = r_dec.json()
        _attach_json("decrease response", dec_body)

        updated_wallet = dec_body.get("payload", {})
        assert int(updated_wallet.get("id")) == wallet_id
        assert updated_wallet.get("unit") == unit
        assert int(updated_wallet.get("userId")) == user_id
        assert Decimal(str(updated_wallet.get("balance"))) == decreased_balance

    with allure.step("5) GET /admin/user/{user_id}/wallets again -> verify updated balance"):
        r2 = session.get(url_wallets, headers=headers)
        allure.attach(r2.text, "Response (wallets after)", allure.attachment_type.JSON)

        assert r2.status_code == 200, r2.text
        body2 = r2.json()
        wallets2 = body2.get("payload", [])

        found = [w for w in wallets2 if int(w.get("id")) == wallet_id]
        assert found, f"Wallet id={wallet_id} not found after update"

        new_balance_seen = Decimal(str(found[0]["balance"]))
        assert new_balance_seen == decreased_balance
