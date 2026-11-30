import allure
import json



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _assert_vault_accounts_payload(payload: dict):
    assert isinstance(payload, dict), f"Payload is not dict: {type(payload)}"
    assert "vaultAccounts" in payload, "Missing payload.vaultAccounts"
    assert "cryptoPrices" in payload, "Missing payload.cryptoPrices"
    assert "paging" in payload, "Missing payload.paging"

    vault_accounts = payload["vaultAccounts"]
    crypto_prices = payload["cryptoPrices"]
    paging = payload["paging"]

    assert isinstance(vault_accounts, list), f"vaultAccounts should be list, got {type(vault_accounts)}"
    assert isinstance(crypto_prices, dict), f"cryptoPrices should be dict, got {type(crypto_prices)}"
    assert isinstance(paging, dict), f"paging should be dict, got {type(paging)}"

    # cryptoPrices values should be numeric
    for k, v in crypto_prices.items():
        assert isinstance(k, str) and k, "cryptoPrices key must be non-empty string"
        assert isinstance(v, (int, float)), f"cryptoPrices[{k}] must be number, got {type(v)}"

    # Validate first few vault accounts if present
    for i, acc in enumerate(vault_accounts[:5]):
        assert isinstance(acc, dict), f"vaultAccounts[{i}] is not dict"
        assert "id" in acc and "name" in acc and "assets" in acc, f"vaultAccounts[{i}] missing keys"

        assert isinstance(acc["id"], str), f"vaultAccounts[{i}].id should be str"
        assert isinstance(acc["name"], str), f"vaultAccounts[{i}].name should be str"
        assert isinstance(acc["assets"], list), f"vaultAccounts[{i}].assets should be list"

        # Validate assets (unit str, total str numeric)
        for j, asset in enumerate(acc["assets"][:10]):
            assert isinstance(asset, dict), f"assets[{j}] is not dict"
            assert "unit" in asset and "total" in asset, f"assets[{j}] missing keys"
            assert isinstance(asset["unit"], str) and asset["unit"], "asset.unit must be non-empty string"
            assert isinstance(asset["total"], str), "asset.total should be string"
            # total may be "0" or "0.001" etc
            try:
                float(asset["total"])
            except Exception:
                raise AssertionError(f"asset.total is not numeric string: {asset['total']}")


def _assert_prefix_filtered(payload: dict, prefix: str):
    # Best-effort check: expect at least one account and that name contains prefix
    accounts = payload.get("vaultAccounts", [])
    if not accounts:
        return

    # Example: name "216_testing" contains prefix "216"
    mismatched = [a.get("name") for a in accounts if prefix not in (a.get("name") or "")]
    assert not mismatched, f"Some returned accounts do not match prefix '{prefix}': {mismatched}"


@allure.title("Admin wallets: vault accounts list, prefix search, and bulk sweep endpoint works")
def test_admin_check_wallets(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin vault wallets (accounts) and bulk sweep

    Preconditions:
    - Main user has admin access to vault endpoints

    Steps:
    1. Login as main user with MFA
    2. GET /admin/vault/accounts?size=40
       - Validate payload structure: vaultAccounts(list), cryptoPrices(dict), paging(dict)
    3. GET /admin/vault/accounts?size=40&prefix=216
       - Validate payload structure
       - If accounts returned, ensure their names contain "216" (best-effort)
    4. PUT /admin/bulk-sweep
       payload: {"amountUSD":"10","assetId":"TRX","feeLevel":"LOW"}
       - Validate response structure; values may vary (accountsFound can be 0)

    Expected result:
    - Endpoints return 200 OK
    - Responses have valid contract (types/keys)
    - Prefix search does not return unrelated accounts (best-effort)
    - Bulk sweep responds with payload containing accountsFound and errorCount (values may vary)
    """

    user = user_pair["main"]
    session, headers = main_auth_session

    # 1) Login

    # 2) Vault accounts list
    with allure.step("GET /admin/vault/accounts?size=40"):
        params = {"size": "40"}
        resp = session.get(f"{api_base_url}/admin/vault/accounts", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL (vault accounts)", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Vault accounts response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Vault accounts failed: {resp.status_code} {resp.text}"
        payload = resp.json().get("payload")
        assert payload is not None, "No payload in vault accounts response"

        _assert_vault_accounts_payload(payload)

        _attach_json(
            "Vault accounts summary",
            {
                "accounts_returned": len(payload.get("vaultAccounts", [])),
                "cryptoPrices_keys": list(payload.get("cryptoPrices", {}).keys()),
                "paging_keys": list(payload.get("paging", {}).keys()),
            },
        )

    # 3) Prefix search
    prefix = "216"
    with allure.step(f"GET /admin/vault/accounts?size=40&prefix={prefix}"):
        params = {"size": "40", "prefix": prefix}
        resp = session.get(f"{api_base_url}/admin/vault/accounts", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL (prefix search)", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Vault accounts prefix response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Prefix search failed: {resp.status_code} {resp.text}"
        payload = resp.json().get("payload")
        assert payload is not None, "No payload in prefix search response"

        _assert_vault_accounts_payload(payload)
        _assert_prefix_filtered(payload, prefix)

    # 4) Bulk sweep (response can vary; accountsFound may be 0)
    with allure.step("PUT /admin/bulk-sweep (best-effort contract check)"):
        sweep_payload = {
            "amountUSD": "10",
            "assetId": "TRX",
            "feeLevel": "LOW",
        }

        resp = session.put(f"{api_base_url}/admin/bulk-sweep", json=sweep_payload, headers=headers)

        _attach_json("Bulk sweep payload", sweep_payload)
        allure.attach(resp.text, name="Bulk sweep response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Bulk sweep failed: {resp.status_code} {resp.text}"
        payload = resp.json().get("payload")
        assert isinstance(payload, dict), f"Unexpected bulk sweep payload: {resp.text}"

        # Values can vary; just validate keys/types exist
        assert "errorCount" in payload, "bulk-sweep missing errorCount"
        assert "accountsFound" in payload, "bulk-sweep missing accountsFound"
        assert isinstance(payload["errorCount"], int), "errorCount should be int"
        assert isinstance(payload["accountsFound"], int), "accountsFound should be int"

        _attach_json("Bulk sweep summary", payload)
