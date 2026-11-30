import json
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


@allure.title("Admin: Users by rank criteria + send email to MAIN user (preview errors empty)")
def test_admin_check_emails(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Health-check for admin email flow (safe recipient).

    1) Login (MFA) as main user
    2) GET /admin/users-by-criteria/rank?ranks=unranked,iron,bronze (validate structure only)
    3) POST /admin/email -> send ONLY to main user's email
       - validate payload.errors is empty
    """

    session, headers = main_auth_session

    main = user_pair["main"]
    main_email = main["email"]

    # 1) Login

    # 2) Users by criteria (do not depend on exact data)
    ranks = "unranked,iron,bronze"
    with allure.step(f"GET /admin/users-by-criteria/rank?ranks={ranks}"):
        url = f"{api_base_url}/admin/users-by-criteria/rank"
        resp = session.get(url, params={"ranks": ranks}, headers=headers)
        allure.attach(resp.text, "Users by criteria response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, list), f"Expected payload list, got: {type(payload)}"

        # Check structure on a small sample (env data can differ)
        for u in payload[:10]:
            assert isinstance(u, dict), f"Item is not dict: {u}"
            assert "id" in u, f"Missing id: {u}"
            assert "email" in u, f"Missing email: {u}"
            assert "name" in u, f"Missing name: {u}"
            assert "criteria" in u, f"Missing criteria: {u}"

        _attach_json("Users sample", payload[:10])

    # 3) Send email to MAIN user only
    with allure.step(f"POST /admin/email -> main user: {main_email}"):
        send_payload = {
            "emails": main_email,
            "subject": "hi",
            "title": "hi",
            "body": "hi",
            "options": {"replaceUserName": False},
        }
        _attach_json("Send email payload", send_payload)

        resp = session.post(f"{api_base_url}/admin/email", json=send_payload, headers=headers)
        allure.attach(resp.text, "Send email response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code} {resp.text}"

        data = resp.json()
        preview = data.get("payload")
        assert isinstance(preview, dict), f"Expected payload dict, got: {type(preview)}"

        errors = preview.get("errors")
        assert isinstance(errors, list), f"Expected errors list, got: {type(errors)}"
        assert errors == [], f"Expected no preview errors, got: {errors}"

        _attach_json("Email preview payload", preview)
