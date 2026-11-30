import json
import requests
import allure
import pytest

from tests.helpers.auth import login_with_mfa
from tests.helpers.wallet import get_wallet_balance
from tests.helpers.mines import play_one_mines_round
from tests.helpers.common import default_headers


def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


@allure.title("Affiliate: claim commission in TRX_DOLLAR after referral bet")
def test_claim_commission(api_base_url, user_pair, mfa_totp):
    main = user_pair["main"]
    target = user_pair["target"]

    bet_unit = "TRX_DOLLAR"
    bet_amount = 20
    claim_wallet_unit = "TRX_DOLLAR"

    target_headers = default_headers()
    main_headers = default_headers()

    target_session = requests.Session()
    main_session = requests.Session()

    # 1) Login target
    target_token = login_with_mfa(
        session=target_session,
        api_base_url=api_base_url,
        email=target["email"],
        password=target["password"],
        mfa_totp=mfa_totp,
        headers=target_headers,
    )
    assert target_headers.get("X-Token") == target_token

    # 2) Ensure target has enough balance
    with allure.step("Ensure target has enough TRX_DOLLAR balance for $20 bet"):
        target_balance = get_wallet_balance(
            target_session,
            api_base_url,
            bet_unit,
            target_headers,
        )

        allure.attach(
            str(target_balance),
            name=f"Target balance ({bet_unit})",
            attachment_type=allure.attachment_type.TEXT,
        )

        if target_balance < bet_amount:
            pytest.skip(
                f"Target user has insufficient {bet_unit} balance for bet {bet_amount}. "
                f"Balance={target_balance}"
            )

    # 3) Target makes Mines bet
    with allure.step("Target: play one Mines round (bet $20 TRX_DOLLAR)"):
        game_id = play_one_mines_round(
            session=target_session,
            api_base_url=api_base_url,
            headers=target_headers,
            unit=bet_unit,
            amount=bet_amount,
            number_of_mines=1,
            position_to_play=[0],
            quick_game=False,
        )

        allure.attach(
            str(game_id),
            name="Target Mines betSlipId",
            attachment_type=allure.attachment_type.TEXT,
        )

    # 4) Login main user
    main_token = login_with_mfa(
        session=main_session,
        api_base_url=api_base_url,
        email=main["email"],
        password=main["password"],
        mfa_totp=mfa_totp,
        headers=main_headers,
    )
    assert main_headers.get("X-Token") == main_token

    # 5) Main balance before claim
    with allure.step("Main: get TRX_DOLLAR balance BEFORE claim"):
        balance_before = get_wallet_balance(
            main_session,
            api_base_url,
            claim_wallet_unit,
            main_headers,
        )

        allure.attach(
            str(balance_before),
            name=f"Main balance BEFORE ({claim_wallet_unit})",
            attachment_type=allure.attachment_type.TEXT,
        )

    # 6) Get available earnings
    with allure.step("Main: GET /user/affiliate (available commission)"):
        resp = main_session.get(
            f"{api_base_url}/user/affiliate",
            headers=main_headers,
        )

        allure.attach(
            resp.text,
            name="GET /user/affiliate response",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, (
            f"Failed to get affiliate data: {resp.status_code} {resp.text}"
        )

        affiliate_payload = resp.json()["payload"]
        commissions_by_wallet = affiliate_payload.get("commisionsByWallet") or {}
        available_for_wallet = commissions_by_wallet.get(claim_wallet_unit, 0)

        try:
            available_for_wallet = float(available_for_wallet)
        except Exception:
            pytest.fail(
                f"Unexpected commission amount type for {claim_wallet_unit}: "
                f"{available_for_wallet}"
            )

        _attach_json(
            "Affiliate commission snapshot (before claim)",
            {
                "availableCommission_total": affiliate_payload.get("availableCommission"),
                "claimedCommission_total": affiliate_payload.get("claimedCommission"),
                "commisionsByWallet": commissions_by_wallet,
                "selected_wallet_unit": claim_wallet_unit,
                "selected_wallet_available": available_for_wallet,
            },
        )

        if available_for_wallet <= 0:
            pytest.skip(
                f"No available commission for {claim_wallet_unit} to claim "
                f"(amount={available_for_wallet})."
            )

    # 7) Claim commission
    with allure.step("Main: PUT /user/claim-commission for TRX_DOLLAR"):
        claim_payload = {"walletUnit": claim_wallet_unit}

        resp = main_session.put(
            f"{api_base_url}/user/claim-commission",
            json=claim_payload,
            headers=main_headers,
        )

        allure.attach(
            json.dumps(claim_payload),
            name="Claim commission payload",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            resp.text,
            name="Claim commission response",
            attachment_type=allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, (
            f"Claim commission failed: {resp.status_code} {resp.text}"
        )

        claim_resp_payload = resp.json().get("payload") or {}
        _attach_json("Claim response payload", claim_resp_payload)

    # 8) Main balance after claim
    with allure.step("Main: get TRX_DOLLAR balance AFTER claim"):
        balance_after = get_wallet_balance(
            main_session,
            api_base_url,
            claim_wallet_unit,
            main_headers,
        )

        allure.attach(
            str(balance_after),
            name=f"Main balance AFTER ({claim_wallet_unit})",
            attachment_type=allure.attachment_type.TEXT,
        )

    # 9) Verify balance increased
    with allure.step("Verify TRX_DOLLAR balance increased by claimed commission amount"):
        delta = balance_after - balance_before

        _attach_json(
            "Balance delta verification",
            {
                "unit": claim_wallet_unit,
                "balance_before": balance_before,
                "balance_after": balance_after,
                "delta": delta,
                "expected_increase": available_for_wallet,
            },
        )

        assert abs(delta - available_for_wallet) < 0.01, (
            f"Balance did not increase by expected commission.\n"
            f"unit={claim_wallet_unit}, before={balance_before}, after={balance_after}, "
            f"delta={delta}, expected={available_for_wallet}"
        )
