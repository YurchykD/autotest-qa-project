import json
import requests
import allure
import pytest

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers
from tests.helpers.wallet import get_all_wallet_balances
from tests.helpers.mines import play_one_mines_round


def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


@allure.title(
    "Claim rakeback: make Mines bet ($20) and claim reward "
    "(auto-detect unit) or skip if cooldown active"
)
def test_claim_rakeback_auto_unit(api_base_url, user_pair, mfa_totp):
    """
    Test case: Claim rakeback reward (autonomous)

    Preconditions:
    - Target user has sufficient balance to place a $20 bet
    - Rakeback feature is enabled for the user

    Steps:
    1. Login as target user with MFA
    2. Place a Mines bet with amount = $20 to generate rakeback
    3. Fetch all wallet balances BEFORE rakeback claim
    4. Attempt to claim rakeback via /user/claim-rakeback
       - If cooldown is active → skip test with remaining time
    5. Fetch all wallet balances AFTER rakeback claim
    6. Verify that wallet balance for the claimed unit
       increased exactly by the claimed rakeback amount

    Expected result:
    - Rakeback is successfully claimed and credited to the wallet,
      OR test is skipped due to active cooldown
    """

    session = requests.Session()
    headers = default_headers()

    target = user_pair["target"]

    # 1) Login
    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=target["email"],
        password=target["password"],
        mfa_totp=mfa_totp,
        headers=headers,
    )

    # 2) Make a Mines bet ($20) to generate rakeback
    with allure.step("Play one Mines round (bet $20) to generate rakeback"):
        bet_unit = "TRX_DOLLAR"
        bet_amount = 20
        game_id = play_one_mines_round(
            session=session,
            api_base_url=api_base_url,
            headers=headers,
            unit=bet_unit,
            amount=bet_amount,
            number_of_mines=1,
            position_to_play=[0],
            quick_game=False,
        )
        allure.attach(str(game_id), name="Mines betSlipId", attachment_type=allure.attachment_type.TEXT)

    # 3) Balances before (all units)
    with allure.step("Get all wallet balances BEFORE claim"):
        balances_before = get_all_wallet_balances(session, api_base_url, headers)
        _attach_json("Balances before (all units)", balances_before)

    # 4) Claim rakeback
    with allure.step("PUT /user/claim-rakeback"):
        resp = session.put(f"{api_base_url}/user/claim-rakeback", headers=headers)
        allure.attach(resp.text, name="Claim rakeback response", attachment_type=allure.attachment_type.JSON)

        try:
            body = resp.json()
        except Exception:
            pytest.fail(f"Non-JSON response: {resp.status_code} {resp.text}")

        message = body.get("message")
        payload = body.get("payload") or {}

        # Cooldown -> skip
        if message == "RAKEBACK_DELAY_EXPECTED":
            remaining = payload.get("remaining") if isinstance(payload, dict) else None
            _attach_json("Cooldown details", {"message": message, "remaining": remaining})
            pytest.skip(f"Rakeback cooldown active. Remaining: {remaining} minute(s)")

        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"
        assert isinstance(payload, dict), f"Unexpected payload: {resp.text}"

        claims = payload.get("claims") or []
        assert isinstance(claims, list) and len(claims) > 0, f"No claims returned: {resp.text}"

        first_claim = claims[0]
        assert isinstance(first_claim, dict), f"Unexpected claim item: {first_claim}"

        claim_unit = first_claim.get("unit")
        claim_amount = first_claim.get("amount")

        assert claim_unit, f"Claim unit missing in first claim: {first_claim}"
        assert claim_amount is not None, f"Claim amount missing in first claim: {first_claim}"

        claim_amount = float(claim_amount)
        assert claim_amount > 0, f"Claim amount is not positive: {claim_amount}"

        _attach_json(
            "Selected claim for verification (first claim)",
            {"unit": claim_unit, "amount": claim_amount, "all_claims": claims},
        )

    # 5) Balances after (all units)
    with allure.step("Get all wallet balances AFTER claim"):
        balances_after = get_all_wallet_balances(session, api_base_url, headers)
        _attach_json("Balances after (all units)", balances_after)

    # 6) Verify balance increased for the claim unit
    with allure.step(f"Verify balance increased for unit {claim_unit} by claimed amount"):
        before = balances_before.get(claim_unit)
        after = balances_after.get(claim_unit)

        assert before is not None, f"Wallet {claim_unit} not found BEFORE claim. Units: {list(balances_before.keys())}"
        assert after is not None, f"Wallet {claim_unit} not found AFTER claim. Units: {list(balances_after.keys())}"

        delta = after - before

        _attach_json(
            "Balance delta verification",
            {
                "unit": claim_unit,
                "before": before,
                "after": after,
                "delta": delta,
                "claimed_amount": claim_amount,
            },
        )

        # Float tolerance (same style as you used)
        tolerance = 1e-8

        assert abs(delta - claim_amount) <= tolerance, (
            f"Balance delta does not match claim amount.\n"
            f"unit={claim_unit}, before={before}, after={after}, delta={delta}, claimed={claim_amount}"
        )
