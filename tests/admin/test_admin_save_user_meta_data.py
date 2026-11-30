# tests/api/test_admin_save_user_meta_data.py
import json
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _flip_bool(v):
    assert isinstance(v, bool), f"Expected bool to flip, got {type(v)}"
    return not v


@allure.title("Admin user meta data: update flags then restore initial values")
def test_admin_save_user_meta_data(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Flow:
    1) Login as main user with MFA
    2) GET /admin/user/<id> and read payload.userMetaData
    3) PUT /admin/user-meta-data with flipped (opposite) values for:
        - allWithdrawalsNeedApprove
        - facilitateWithdrawals
        - facilitateTips
       Verify response payload reflects the changes
    4) PUT /admin/user-meta-data again with the initial values (restore)
       Verify response payload reflects restore

    Notes:
    - We avoid toggling 'banned' in automation to prevent accidental lockout.
    """

    main_user = user_pair["main"]
    user_id = main_user["userId"]

    session, headers = main_auth_session

    # 1) Login

    # 2) Read current user meta data
    with allure.step(f"GET /admin/user/{user_id} (read userMetaData)"):
        resp = session.get(f"{api_base_url}/admin/user/{user_id}", headers=headers)
        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "Admin user detail response", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"GET /admin/user/{user_id} failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, dict), f"Expected payload dict, got {type(payload)}"
        assert payload.get("id") == user_id, f"Detail id mismatch: expected {user_id}, got {payload.get('id')}"

        md = payload.get("userMetaData")
        assert isinstance(md, dict), f"Expected payload.userMetaData dict, got {type(md)}"
        for k in ["id", "userId", "allWithdrawalsNeedApprove", "facilitateWithdrawals", "facilitateTips"]:
            assert k in md, f"userMetaData missing key: {k}"

        assert md["userId"] == user_id, f"userMetaData.userId mismatch: expected {user_id}, got {md['userId']}"
        for k in ["allWithdrawalsNeedApprove", "facilitateWithdrawals", "facilitateTips"]:
            assert isinstance(md[k], bool), f"userMetaData.{k} must be bool, got {type(md[k])}"

        initial_md = {
            "id": md["id"],
            "userId": md["userId"],
            "allWithdrawalsNeedApprove": md["allWithdrawalsNeedApprove"],
            "facilitateWithdrawals": md["facilitateWithdrawals"],
            "facilitateTips": md["facilitateTips"],
        }

        _attach_json("Initial userMetaData (subset)", initial_md)

    # Prepare flipped values (opposite)
    updated_md = dict(initial_md)
    updated_md["allWithdrawalsNeedApprove"] = _flip_bool(initial_md["allWithdrawalsNeedApprove"])
    updated_md["facilitateWithdrawals"] = _flip_bool(initial_md["facilitateWithdrawals"])
    updated_md["facilitateTips"] = _flip_bool(initial_md["facilitateTips"])

    # 3) Update user meta data with opposite values
    with allure.step("PUT /admin/user-meta-data (flip flags)"):
        put_payload = {"userMetaData": updated_md}
        _attach_json("PUT payload (flip)", put_payload)

        resp = session.put(f"{api_base_url}/admin/user-meta-data", json=put_payload, headers=headers)
        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "PUT response (flip)", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"PUT /admin/user-meta-data failed: {resp.status_code} {resp.text}"

        body = resp.json()
        md_payload = body.get("payload")
        assert isinstance(md_payload, dict), f"Expected payload dict, got {type(md_payload)}"

        # Verify persisted changes
        assert md_payload.get("id") == initial_md["id"], f"id mismatch: {md_payload.get('id')} != {initial_md['id']}"
        assert md_payload.get("userId") == user_id, f"userId mismatch: {md_payload.get('userId')} != {user_id}"

        assert md_payload.get("allWithdrawalsNeedApprove") == updated_md["allWithdrawalsNeedApprove"]
        assert md_payload.get("facilitateWithdrawals") == updated_md["facilitateWithdrawals"]
        assert md_payload.get("facilitateTips") == updated_md["facilitateTips"]

        _attach_json(
            "Updated userMetaData (after flip)",
            {
                "id": md_payload.get("id"),
                "userId": md_payload.get("userId"),
                "allWithdrawalsNeedApprove": md_payload.get("allWithdrawalsNeedApprove"),
                "facilitateWithdrawals": md_payload.get("facilitateWithdrawals"),
                "facilitateTips": md_payload.get("facilitateTips"),
                "updatedAt": md_payload.get("updatedAt"),
            },
        )

    # 4) Restore initial values
    with allure.step("PUT /admin/user-meta-data (restore initial flags)"):
        restore_payload = {"userMetaData": initial_md}
        _attach_json("PUT payload (restore)", restore_payload)

        resp = session.put(f"{api_base_url}/admin/user-meta-data", json=restore_payload, headers=headers)
        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "PUT response (restore)", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"Restore PUT failed: {resp.status_code} {resp.text}"

        body = resp.json()
        md_payload = body.get("payload")
        assert isinstance(md_payload, dict), f"Expected payload dict, got {type(md_payload)}"

        assert md_payload.get("id") == initial_md["id"]
        assert md_payload.get("userId") == user_id

        assert md_payload.get("allWithdrawalsNeedApprove") == initial_md["allWithdrawalsNeedApprove"]
        assert md_payload.get("facilitateWithdrawals") == initial_md["facilitateWithdrawals"]
        assert md_payload.get("facilitateTips") == initial_md["facilitateTips"]

        _attach_json(
            "Restored userMetaData (final)",
            {
                "id": md_payload.get("id"),
                "userId": md_payload.get("userId"),
                "allWithdrawalsNeedApprove": md_payload.get("allWithdrawalsNeedApprove"),
                "facilitateWithdrawals": md_payload.get("facilitateWithdrawals"),
                "facilitateTips": md_payload.get("facilitateTips"),
                "updatedAt": md_payload.get("updatedAt"),
            },
        )
