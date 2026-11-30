def get_wallet_balance(session, api_base_url, wallet_unit, headers):
    """
    Returns wallet balance for given unit as float.

    Example units:
    - BTC_DOLLAR
    - ETH_DOLLAR
    - TRX_DOLLAR
    """
    response = session.get(f"{api_base_url}/user", headers=headers)
    assert response.status_code == 200, f"Failed to load user info: {response.text}"

    wallets = response.json()["payload"]["wallets"]
    wallet = next((w for w in wallets if w["unit"] == wallet_unit), None)

    assert wallet is not None, f"Wallet {wallet_unit} not found"

    return float(wallet["balance"])

def get_all_wallet_balances(session, api_base_url, headers) -> dict:
    """
    Returns dict like {"BTC_DOLLAR": 123.45, "ETH_DOLLAR": 67.89}
    """
    resp = session.get(f"{api_base_url}/user", headers=headers)
    assert resp.status_code == 200

    wallets = resp.json()["payload"]["wallets"]
    return {w["unit"]: float(w["balance"]) for w in wallets}
