import json
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


@allure.title("Admin: settings GET -> PUT same payload (should return payload=true)")
def test_admin_check_settings(api_base_url, user_pair, mfa_totp, main_auth_session):
    session, headers = main_auth_session

    main = user_pair["main"]

    # 1) Login as main user

    # 2) GET settings
    with allure.step("GET /admin/settings"):
        resp = session.get(f"{api_base_url}/admin/settings", headers=headers)
        allure.attach(resp.text, "GET settings response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, dict), f"Expected payload dict, got: {type(payload)}"
        _attach_json("Settings payload (received)", payload)

    # (optional but safe) remove meta fields
    settings_only = {k: v for k, v in payload.items() if k not in ("id", "createdAt", "updatedAt")}

    # 3) PUT settings in expected wrapper
    with allure.step("PUT /admin/settings (save same payload)"):
        put_body = {"settings": settings_only}
        _attach_json("PUT settings request body", put_body)

        resp = session.put(f"{api_base_url}/admin/settings", json=put_body, headers=headers)
        allure.attach(resp.text, "PUT settings response", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        out = resp.json()
        assert out.get("payload") is True, f"Expected payload=true, got: {out}"
