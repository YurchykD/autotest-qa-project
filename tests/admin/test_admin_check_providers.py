import json
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


@allure.title("Admin: Providers list, provider details and idempotent save")
def test_admin_check_providers(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin providers endpoints basic health-check

    Preconditions:
    - Main user has admin access

    Steps:
    1. Login as main user (MFA)
    2. GET /admin/providers -> verify response is list and not empty
    3. GET /admin/providers/{id} -> verify provider details payload is valid
    4. PUT /admin/provider with the same data (idempotent save) -> verify success and data preserved

    Expected result:
    - All endpoints return 200 OK
    - Providers list returns non-empty array
    - Provider details contain required fields (id, identifier/title, active)
    - PUT returns provider payload with same id/identifier/active/localBlacklist (name checked if sent)
    """

    session, headers = main_auth_session

    main = user_pair["main"]

    # 1) Login

    # 2) Providers list
    with allure.step("GET /admin/providers (providers list)"):
        resp = session.get(f"{api_base_url}/admin/providers", headers=headers)
        allure.attach(resp.text, "Providers list response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        body = resp.json()
        providers = body.get("payload")
        assert isinstance(providers, list), f"Expected payload list, got: {type(providers)}"
        assert len(providers) > 0, "Providers list is empty"

        # Optional sanity-check on first provider
        first = providers[0]
        assert "id" in first and "identifier" in first and "active" in first, f"Bad provider item: {first}"

    provider_id = 96

    # 3) Provider details
    with allure.step(f"GET /admin/providers/{provider_id} (provider details)"):
        resp = session.get(f"{api_base_url}/admin/providers/{provider_id}", headers=headers)
        allure.attach(resp.text, "Provider details response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        details = resp.json().get("payload")
        assert isinstance(details, dict), f"Expected payload dict, got: {type(details)}"

        # required fields
        assert details.get("id") == provider_id, f"Provider id mismatch: {details.get('id')} != {provider_id}"
        assert details.get("identifier"), f"identifier missing: {details}"
        assert "active" in details, f"active missing: {details}"
        assert "localBlacklist" in details, f"localBlacklist missing: {details}"

        _attach_json("Parsed provider details", details)

    # 4) PUT idempotent save (safe payload)
    with allure.step("PUT /admin/provider (idempotent save - same data)"):
        put_payload = {
            "id": details["id"],
            "active": details["active"],
            "localBlacklist": details.get("localBlacklist", []),
        }

        if details.get("name") is not None:
            put_payload["name"] = details["name"]

        _attach_json("PUT payload (idempotent)", put_payload)

        resp = session.put(f"{api_base_url}/admin/provider", json=put_payload, headers=headers)
        allure.attach(resp.text, "PUT /admin/provider response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        saved = resp.json().get("payload")
        assert isinstance(saved, dict), f"Expected payload dict, got: {type(saved)}"

        # Verify core fields preserved
        assert saved.get("id") == details["id"]
        assert saved.get("identifier") == details.get("identifier")
        assert saved.get("active") == details.get("active")
        assert saved.get("localBlacklist") == details.get("localBlacklist")

        # name only if we sent it
        if "name" in put_payload:
            assert saved.get("name") == details.get("name")

        _attach_json("Saved provider payload", saved)
