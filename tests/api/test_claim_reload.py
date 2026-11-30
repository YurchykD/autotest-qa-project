import requests
import allure
import json

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

def get_wallet_balance(session, api_base_url, wallet_unit, headers):
    """Get balance for a specific wallet unit"""
    response = session.get(f"{api_base_url}/user", headers=headers)
    assert response.status_code == 200

    wallets = response.json()["payload"]["wallets"]
    wallet = next((w for w in wallets if w["unit"] == wallet_unit), None)
    assert wallet is not None, f"Wallet with unit {wallet_unit} not found"

    return float(wallet["balance"])


def get_available_reloads(session, api_base_url, headers, reload_unit):
    """Return all available reloads (status=created) for a given unit."""
    response = session.get(f"{api_base_url}/user/reload", headers=headers)
    assert response.status_code == 200
    payload = response.json()["payload"]
    reloads = payload.get("reloads", [])
    available = [r for r in reloads if r.get("status") == "created" and r.get("unit") == reload_unit]
    return payload, available


def get_created_admin_reloads(session, api_base_url, headers, user_id):
    """Return all admin reload records that are still created for the user."""
    response = session.get(
        f"{api_base_url}/api/v1/reloads",
        params={"userId": user_id},
        headers=headers,
    )

    allure.attach(response.url, name="Admin reloads request URL", attachment_type=allure.attachment_type.TEXT)
    allure.attach(response.text, name="Admin reloads response", attachment_type=allure.attachment_type.JSON)

    assert response.status_code == 200
    body = response.json()
    reloads = body.get("data", [])
    assert isinstance(reloads, list), f"Reloads data should be a list: {body}"

    return [r for r in reloads if r.get("status") == "created"]


def cancel_reload(session, api_base_url, headers, user_id, reload_id, mfa_totp):
    """Cancel one reload. Reload cancellation is intentionally per-reload."""
    cancel_payload = {"mfaCode": mfa_totp.now()}
    response = session.delete(
        f"{api_base_url}/api/v1/reloads/{user_id}/{reload_id}",
        json=cancel_payload,
        headers=headers,
    )

    safe_cancel_payload = dict(cancel_payload)
    safe_cancel_payload["mfaCode"] = "***"

    allure.attach(
        json.dumps({"userId": user_id, "reloadId": reload_id, **safe_cancel_payload}),
        name="Cancel reload payload (masked)",
        attachment_type=allure.attachment_type.JSON,
    )
    allure.attach(response.text, name=f"Cancel reload {reload_id} response", attachment_type=allure.attachment_type.JSON)

    assert response.status_code == 200
    payload = response.json().get("payload")
    assert payload == reload_id, f"Unexpected cancel payload. Expected {reload_id}, got {payload}"


def claim_reloads(session, api_base_url, headers, reload_unit):
    """Claim all currently available reloads for the provided unit."""
    claim_payload = {"unit": reload_unit}
    response = session.put(f"{api_base_url}/user/reload/claim", json=claim_payload, headers=headers)

    allure.attach(json.dumps(claim_payload), name="Claim reload payload", attachment_type=allure.attachment_type.JSON)
    allure.attach(response.text, name="Claim reload response", attachment_type=allure.attachment_type.JSON)

    assert response.status_code == 200
    return response.json()["payload"]


@allure.title("Claim the reload")
def test_claim_reload(api_base_url, user_pair, mfa_totp):
    """
    Test case:
    0. Cancel any previously created reloads one by one (with MFA)
    1. Create reload as admin user (with MFA)
    2. Get initial TRX_DOLLAR balance (after cleanup)
    3. Get available reloads
    4. Claim the reload
    5. Verify TRX_DOLLAR balance increased by reload amount (1)
    """
    user = user_pair["main"]
    email = user["email"]
    password = user["password"]
    user_id = user["userId"]

    reload_amount = 1
    reload_unit = "TRX"         # Base unit for creating reload
    wallet_unit = "TRX_DOLLAR"  # Wallet unit for balance check

    session = requests.Session()
    headers = default_headers()

    # Step 1: Login (MFA)
    with allure.step("Login with admin credentials + MFA"):
        login_with_mfa(
            session=session,
            api_base_url=api_base_url,
            email=email,
            password=password,
            mfa_totp=mfa_totp,
            headers=headers,
        )

    # Step 0: Cancel previously created reloads so the claim checks only this test's reload.
    with allure.step("Cancel previously created reloads one by one (if any)"):
        created_before = get_created_admin_reloads(session, api_base_url, headers, user_id)

        allure.attach(
            json.dumps({
                "created_before_cancel": len(created_before),
                "created_ids_before_cancel": [r.get("id") for r in created_before][:50],
            }),
            name="Reloads before cancel summary",
            attachment_type=allure.attachment_type.JSON
        )

        for reload_item in created_before:
            reload_id = reload_item.get("id")
            assert isinstance(reload_id, int), f"Reload id should be int: {reload_item}"
            cancel_reload(session, api_base_url, headers, user_id, reload_id, mfa_totp)

        created_after = get_created_admin_reloads(session, api_base_url, headers, user_id)
        allure.attach(
            json.dumps({
                "created_after_cancel": len(created_after),
                "created_ids_after_cancel": [r.get("id") for r in created_after][:50],
            }),
            name="Reloads after cancel summary",
            attachment_type=allure.attachment_type.JSON
        )
        assert not created_after, f"Created reloads still remain after cancel: {created_after}"

    # Step 2: Create reload as admin (MFA required)
    with allure.step("Create reload as admin user"):
        create_reload_payload = {
            "userId": user_id,
            "amount": reload_amount,
            "mfaCode": mfa_totp.now(),
            "unit": reload_unit
        }

        response = session.post(f"{api_base_url}/api/v1/reloads", json=create_reload_payload, headers=headers)

        safe_create_payload = dict(create_reload_payload)
        safe_create_payload["mfaCode"] = "***"

        allure.attach(json.dumps(safe_create_payload), name="Create reload payload (masked)", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Create reload response", attachment_type=allure.attachment_type.JSON)

        assert response.status_code == 200

    # Step 3: Get initial TRX_DOLLAR balance (after cleanup + before claim)
    with allure.step("Get initial TRX_DOLLAR balance"):
        initial_balance = get_wallet_balance(session, api_base_url, wallet_unit, headers)
        allure.attach(str(initial_balance), name="Initial TRX_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)

    # Step 4: Get available reloads
    with allure.step("Get available reloads from Rewards page"):
        reloads_payload, available_reloads = get_available_reloads(session, api_base_url, headers, reload_unit)

        allure.attach(json.dumps(reloads_payload), name="Available reloads response", attachment_type=allure.attachment_type.JSON)

        assert len(available_reloads) > 0, f"No available reloads found with unit {reload_unit}"

        allure.attach(
            json.dumps({
                "total_reloads": len(reloads_payload.get("reloads", [])),
                "available_reloads": len(available_reloads),
                "reloads": available_reloads[:5]
            }),
            name="Available reloads summary",
            attachment_type=allure.attachment_type.JSON
        )

    # Step 5: Claim the reload (now should only be the one created by this test)
    with allure.step("Claim the reload"):
        claim_payload = claim_reloads(session, api_base_url, headers, reload_unit)
        claims = claim_payload.get("claims", [])

        assert len(claims) > 0, "No claims were made"

        # Find the TRX_DOLLAR claim
        trx_claim = next((c for c in claims if c.get("unit") == wallet_unit), None)
        assert trx_claim is not None, f"No claim found for {wallet_unit}"

        # Expect exactly +1 now (since previously created reloads were cancelled earlier)
        assert trx_claim.get("amount") == reload_amount, (
            f"Claimed amount {trx_claim.get('amount')} does not match reload amount {reload_amount}"
        )

        allure.attach(json.dumps(claim_payload), name="Claim response details", attachment_type=allure.attachment_type.JSON)

    # Step 6: Verify balance increased by reload amount
    with allure.step("Verify TRX_DOLLAR balance increased by reload amount"):
        updated_balance = get_wallet_balance(session, api_base_url, wallet_unit, headers)
        allure.attach(str(updated_balance), name="Updated TRX_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)

        expected_balance = initial_balance + reload_amount
        balance_increase = updated_balance - initial_balance

        allure.attach(
            json.dumps({
                "initial_balance": initial_balance,
                "reload_amount": reload_amount,
                "expected_balance": expected_balance,
                "updated_balance": updated_balance,
                "balance_increase": balance_increase
            }),
            name="Balance verification details",
            attachment_type=allure.attachment_type.JSON
        )

        assert abs(updated_balance - expected_balance) < 0.01, (
            f"Balance did not increase correctly. "
            f"Initial: {initial_balance}, Expected: {expected_balance}, "
            f"Actual: {updated_balance}, Increase: {balance_increase}"
        )
