import requests
import allure
import json
import random
import string

from tests.helpers.auth import login_with_mfa
from tests.helpers.common import default_headers

def generate_coupon_code():
    """Generate a unique coupon code: 3 letters + 4 digits"""
    letters = ''.join(random.choices(string.ascii_lowercase, k=3))
    digits = ''.join(random.choices(string.digits, k=4))
    return f"{letters}{digits}"


def get_wallet_balance(session, api_base_url, wallet_unit, headers):
    """Get balance for a specific wallet unit"""
    response = session.get(f"{api_base_url}/user", headers=headers)
    assert response.status_code == 200
    
    wallets = response.json()["payload"]["wallets"]
    wallet = next((w for w in wallets if w["unit"] == wallet_unit), None)
    assert wallet is not None, f"Wallet with unit {wallet_unit} not found"
    
    return float(wallet["balance"])


@allure.title("Claim the coupon")
def test_claim_coupon(api_base_url, user_pair, mfa_totp):
    """
    Test case: Claim the coupon
    Steps:
    1. Login with admin credentials + MFA
    2. Generate unique coupon code
    3. Create coupon to claim in Admin Panel (with MFA)
    4. Get initial LTC_DOLLAR balance
    5. Redeem coupon
    6. Verify balance increased by coupon amount
    """
    user = user_pair["main"]
    email = user["email"]
    password = user["password"]
    
    coupon_amount = 1
    wallet_unit = "LTC_DOLLAR"
    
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
    
    # Step 2: Generate unique coupon code
    with allure.step("Generate unique coupon code"):
        coupon_code = generate_coupon_code()
        allure.attach(coupon_code, name="Generated coupon code", attachment_type=allure.attachment_type.TEXT)
    
    # Step 3: Create coupon (MFA required)
    with allure.step("Create coupon to claim in Admin Panel"):
        create_coupon_payload = {
            "code": coupon_code,
            "amount": coupon_amount,
            "uses": 1,
            "mfaCode": mfa_totp.now(),
            "walletUnit": wallet_unit,
            "mustBeDepositor": False,
            "underAffiliateCode": ""
        }
        
        response = session.post(f"{api_base_url}/coupon/create", json=create_coupon_payload, headers=headers)
        
        safe_create_payload = dict(create_coupon_payload)
        safe_create_payload["mfaCode"] = "***"
        
        allure.attach(json.dumps(safe_create_payload), name="Create coupon payload (masked)", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Create coupon response", attachment_type=allure.attachment_type.JSON)
        
        assert response.status_code == 200
        coupon_data = response.json()["payload"]
        assert coupon_data["code"] == coupon_code
        assert coupon_data["amount"] == coupon_amount
        assert coupon_data["unit"] == wallet_unit
        
        allure.attach(json.dumps(coupon_data), name="Created coupon data", attachment_type=allure.attachment_type.JSON)
    
    # Step 4: Get initial LTC balance
    with allure.step("Get initial LTC_DOLLAR balance"):
        initial_balance = get_wallet_balance(session, api_base_url, wallet_unit, headers)
        allure.attach(str(initial_balance), name="Initial LTC_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)
    
    # Step 5: Redeem coupon
    with allure.step("Redeem coupon"):
        redeem_payload = {
            "coupon": coupon_code,
            "walletUnit": wallet_unit
        }
        
        response = session.put(f"{api_base_url}/coupon/redeem", json=redeem_payload, headers=headers)
        
        allure.attach(json.dumps(redeem_payload), name="Redeem coupon payload", attachment_type=allure.attachment_type.JSON)
        allure.attach(response.text, name="Redeem coupon response", attachment_type=allure.attachment_type.JSON)
        
        assert response.status_code == 200
        assert response.json()["payload"] is True
    
    # Step 6: Verify balance increased by coupon amount
    with allure.step("Verify balance increased by coupon amount"):
        updated_balance = get_wallet_balance(session, api_base_url, wallet_unit, headers)
        allure.attach(str(updated_balance), name="Updated LTC_DOLLAR balance", attachment_type=allure.attachment_type.TEXT)
        
        expected_balance = initial_balance + coupon_amount
        balance_increase = updated_balance - initial_balance
        
        allure.attach(
            json.dumps({
                "initial_balance": initial_balance,
                "coupon_amount": coupon_amount,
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
        
        assert balance_increase >= coupon_amount, (
            f"Balance increase ({balance_increase}) is less than coupon amount ({coupon_amount})"
        )
