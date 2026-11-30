import requests
import time
import allure
import json
from datetime import datetime, timedelta, timezone

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

AMOUNT_DOLLAR = 20
WALLET_UNIT = "TRX_DOLLAR"


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

def _withdrawals_url(base_url: str, page: int, from_dt: datetime, to_dt: datetime, status: str = "All") -> str:
    return (
        f"{base_url}/admin/withdrawals/{page}"
        f"?fromDate={_iso(from_dt)}&toDate={_iso(to_dt)}&status={status}"
    )


def find_withdrawal_by_id(session, headers, withdrawal_id, base_url, from_dt, to_dt, pages_to_check=10):
    for page_num in range(1, pages_to_check + 1):
        url = _withdrawals_url(base_url, page_num, from_dt, to_dt, status="All")
        res = session.get(url, headers=headers)
        data = res.json()
        rows = data.get("payload", {}).get("rows", [])
        for tx in rows:
            if tx.get("id") == withdrawal_id:
                return tx
    return None


def wait_for_withdrawal_status_by_id(
    session,
    headers,
    withdrawal_id,
    base_url,
    from_dt,
    to_dt,
    expected_status="completed",
    max_wait=180,
    pages_to_check=10
):
    last_debug = None

    for _ in range(max_wait):
        for page_num in range(1, pages_to_check + 1):
            url = _withdrawals_url(base_url, page_num, from_dt, to_dt, status="All")
            res = session.get(url, headers=headers)

            try:
                data = res.json()
            except Exception:
                data = {"_raw": res.text}

            last_debug = {"url": url, "status": res.status_code, "body": data}

            rows = data.get("payload", {}).get("rows", []) if isinstance(data, dict) else []
            for tx in rows:
                if tx.get("id") == withdrawal_id and tx.get("status") == expected_status:
                    return tx

        time.sleep(2)

    allure.attach(json.dumps(last_debug, ensure_ascii=False), "wait_for_withdrawal_status debug (last response)", allure.attachment_type.JSON)
    raise TimeoutError(f"Withdrawal {withdrawal_id} didn't reach '{expected_status}' status in time")


def wait_for_deposit_completed(session, headers, expected_amount, base_url, max_wait=180):
    last_debug = None

    for _ in range(max_wait):
        res = session.get(f"{base_url}/user/deposits?page=1&size=10", headers=headers)

        try:
            data = res.json()
        except Exception:
            data = {"_raw": res.text}

        last_debug = {"status": res.status_code, "body": data}

        deposits = data.get("payload", {}).get("data", []) if isinstance(data, dict) else []
        for dep in deposits:
            try:
                dep_dollar = float(dep.get("dollar"))
            except Exception:
                dep_dollar = None

            if dep_dollar is not None and abs(dep_dollar - expected_amount) < 0.1 and dep.get("status") == "completed":
                return dep

        time.sleep(2)

    allure.attach(json.dumps(last_debug, ensure_ascii=False), "wait_for_deposit_completed debug (last response)", allure.attachment_type.JSON)
    raise TimeoutError("Deposit didn't reach 'completed' status in time")


@allure.title("Deposit funds via withdrawal to TRON address (wait for completed) (MFA)")
def test_deposit_tron_transfer(api_base_url, user_pair, mfa_totp):
    """
    Test case: Deposit funds via withdrawal to TRON address (wait for completed) (MFA)
    Steps:
    1. Login as sender with MFA
    2. Send withdrawal request with MFA
    3. Find withdrawal and approve if needed
    4. Wait for withdrawal to complete
    5. Login as receiver with MFA and wait for deposit to complete
    """
    sender = user_pair["main"]
    receiver = user_pair["target"]
    deposit_address = user_pair["deposit_address"]
    sender_session = requests.Session()
    receiver_session = requests.Session()
    sender_headers = default_headers()
    receiver_headers = default_headers()

    from_dt = datetime.now(timezone.utc) - timedelta(minutes=60)
    to_dt = datetime.now(timezone.utc) + timedelta(minutes=10)

    # Step 1: Login as sender (MFA)
    with allure.step("Login as sender with MFA"):
        login_with_mfa(
            session=sender_session,
            api_base_url=api_base_url,
            email=sender["email"],
            password=sender["password"],
            mfa_totp=mfa_totp,
            headers=sender_headers,
        )

    # Step 2: Make withdrawal (MFA required)
    with allure.step("Send withdrawal request with MFA"):
        withdrawal_payload = {
            "amount": AMOUNT_DOLLAR,
            "address": deposit_address,
            "walletUnit": WALLET_UNIT,
            "mfaCode": mfa_totp.now(),
            "feeLevel": "MEDIUM"
        }

        res = sender_session.post(
            f"{api_base_url}/payment/withdraw",
            json=withdrawal_payload,
            headers=sender_headers,
        )

        safe_payload = dict(withdrawal_payload)
        safe_payload["mfaCode"] = "***"
        allure.attach(json.dumps(safe_payload), "Withdrawal payload (masked)", allure.attachment_type.JSON)
        allure.attach(res.text, "Withdrawal response", allure.attachment_type.JSON)

        assert res.status_code == 200

        body = res.json()
        p = body.get("payload")

        withdrawal_id = None
        if isinstance(p, dict):
            withdrawal_id = p.get("id") or p.get("withdrawalId") or p.get("transactionId")

        if not withdrawal_id:
            found = None
            for page_num in range(1, 11):
                url = _withdrawals_url(api_base_url, page_num, from_dt, to_dt, status="All")
                admin_res = sender_session.get(url, headers=sender_headers)
                rows = admin_res.json().get("payload", {}).get("rows", [])
                for tx in rows:
                    if tx.get("address") == deposit_address and float(tx.get("dollar", 0)) == float(AMOUNT_DOLLAR):
                        found = tx
                        break
                if found:
                    break

            assert found, "Could not determine withdrawal_id from response or admin list"
            withdrawal_id = found["id"]

        allure.attach(str(withdrawal_id), "withdrawal_id", allure.attachment_type.TEXT)

    # Step 3: Approve withdrawal if needed
    with allure.step("Find withdrawal and approve if needed"):
        withdrawal = find_withdrawal_by_id(
            sender_session,
            sender_headers,
            withdrawal_id,
            api_base_url,
            from_dt,
            to_dt,
            pages_to_check=10,
        )
        assert withdrawal, f"Withdrawal id={withdrawal_id} not found in admin list"

        if withdrawal.get("status") == "waiting":
            approve_payload = {"withdrawalIds": [withdrawal_id]}
            approve_res = sender_session.put(
                f"{api_base_url}/admin/withdrawals/bulk-approve",
                json=approve_payload,
                headers=sender_headers,
            )
            allure.attach(json.dumps(approve_payload), "Approve payload", allure.attachment_type.JSON)
            allure.attach(approve_res.text, "Approve response", allure.attachment_type.JSON)
            assert approve_res.status_code == 200

    # Step 4: Wait for withdrawal to complete
    with allure.step("Wait for withdrawal to complete"):
        completed_tx = wait_for_withdrawal_status_by_id(
            sender_session,
            sender_headers,
            withdrawal_id,
            api_base_url,
            from_dt,
            to_dt,
            expected_status="completed",
            max_wait=180,
            pages_to_check=10
        )
        allure.attach(json.dumps(completed_tx), "Completed withdrawal", allure.attachment_type.JSON)

    # Step 5: Login as receiver and wait for deposit
    with allure.step("Login as receiver with MFA and wait for deposit to complete"):
        login_with_mfa(
            session=receiver_session,
            api_base_url=api_base_url,
            email=receiver["email"],
            password=receiver["password"],
            mfa_totp=mfa_totp,
            headers=receiver_headers,
        )

        deposit = wait_for_deposit_completed(
            receiver_session,
            receiver_headers,
            AMOUNT_DOLLAR,
            api_base_url,
            max_wait=180,
        )
        allure.attach(json.dumps(deposit), "Deposit info", allure.attachment_type.JSON)
