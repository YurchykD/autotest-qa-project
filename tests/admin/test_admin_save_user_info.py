# tests/api/test_admin_save_user_info.py

import copy
import json
import requests
import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _strip_unstable_fields(user: dict) -> dict:
    u = copy.deepcopy(user)

    # timestamps / tokens / secrets / volatile networking fields
    for k in [
        "createdAt",
        "updatedAt",
        "verificationToken",
        "secret2fa",
        "tempSecret2fa",
        "ip",
        "lastIp",
        "_id",
    ]:
        u.pop(k, None)

    # nested structures that usually are not meant to be PUT as-is
    u.pop("addresses", None)
    u.pop("affiliateInfo", None)
    u.pop("labels", None)

    # userMetaData can be read-only and cause validation issues if sent back.
    u.pop("userMetaData", None)

    return u


def _assert_put_ok(resp: requests.Response, step_name: str):
    allure.attach(resp.url, f"{step_name} Request URL", allure.attachment_type.TEXT)
    allure.attach(resp.text, f"{step_name} Response", allure.attachment_type.JSON)
    assert resp.status_code == 200, f"{step_name} failed: {resp.status_code} {resp.text}"

    body = resp.json()
    # API returns {"payload": true}
    assert isinstance(body, dict) and body.get("payload") is True, f"{step_name} expected payload=true, got: {body}"


@allure.title("Admin user: update user flags and restore back (locked must stay false)")
def test_admin_save_user_info(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/user/{main_user_id} -> save original payload
    3) PUT /admin/user with changed flags (BUT locked must stay False)
    4) PUT /admin/user back with original flags (locked still False)

    Safety:
    - NEVER set locked=True (would lock the user)
    - Restore original values at the end
    """

    main_user = user_pair["main"]
    user_id = main_user["userId"]

    session, headers = main_auth_session

    # 1) Login

    # 2) GET current user data
    with allure.step(f"GET /admin/user/{user_id} (original)"):
        resp = session.get(f"{api_base_url}/admin/user/{user_id}", headers=headers)
        allure.attach(resp.url, "GET user Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "GET user Response", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"GET /admin/user/{user_id} failed: {resp.status_code} {resp.text}"
        body = resp.json()
        original = body.get("payload")
        assert isinstance(original, dict), f"Expected payload dict, got {type(original)}"

        assert original.get("id") == user_id, f"Expected id={user_id}, got {original.get('id')}"
        assert original.get("locked") is False, "Precondition failed: user.locked is not False (must be False)"

        _attach_json("Original user payload", original)

    # Build safe payloads for PUT
    original_user_put = _strip_unstable_fields(original)

    # 3) Change a few boolean flags (safe), but keep locked False ALWAYS
    changed_user_put = copy.deepcopy(original_user_put)

    # Hard safety guard
    changed_user_put["locked"] = False
    original_user_put["locked"] = False

    # Toggle flags similar to your example (but reversible)
    # If some keys missing in some envs, just skip them.
    toggle_fields = [
        "muted",
        "hiddenMode",
        "depositor",
        "canWithdraw",
        "canBet",
        "canTip",
        "canClaimRewardsRakeback",
        "canClaimAffiliates",
        "emailConfirmed",
    ]

    for f in toggle_fields:
        if f in changed_user_put and isinstance(changed_user_put[f], bool):
            changed_user_put[f] = not changed_user_put[f]

    _attach_json("PUT changed user (safe subset)", changed_user_put)

    with allure.step("PUT /admin/user (apply changes, locked stays false)"):
        payload = {"user": changed_user_put}
        resp = session.put(f"{api_base_url}/admin/user", json=payload, headers=headers)
        _assert_put_ok(resp, "PUT apply changes")

    # Optional verification: re-GET and ensure locked is still false + fields applied (best-effort)
    with allure.step(f"GET /admin/user/{user_id} (verify after changes)"):
        resp = session.get(f"{api_base_url}/admin/user/{user_id}", headers=headers)
        allure.attach(resp.text, "GET verify Response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Verify GET failed: {resp.status_code} {resp.text}"
        after = resp.json().get("payload")
        assert isinstance(after, dict), "Verify GET: payload must be dict"
        assert after.get("locked") is False, "User got locked! locked must stay False"

    # 4) Restore original values (safe subset)
    _attach_json("PUT restore user (safe subset)", original_user_put)

    with allure.step("PUT /admin/user (restore original, locked stays false)"):
        payload = {"user": original_user_put}
        resp = session.put(f"{api_base_url}/admin/user", json=payload, headers=headers)
        _assert_put_ok(resp, "PUT restore original")

    # Final verification
    with allure.step(f"GET /admin/user/{user_id} (final verify)"):
        resp = session.get(f"{api_base_url}/admin/user/{user_id}", headers=headers)
        allure.attach(resp.text, "Final GET Response", allure.attachment_type.JSON)
        assert resp.status_code == 200, f"Final GET failed: {resp.status_code} {resp.text}"
        final_user = resp.json().get("payload")
        assert isinstance(final_user, dict), "Final GET: payload must be dict"
        assert final_user.get("locked") is False, "Final verify: locked must be False"

        # Best-effort: verify restored flags for those that exist and are boolean
        restored_mismatches = {}
        for f in toggle_fields:
            if f in original and isinstance(original.get(f), bool) and f in final_user:
                if final_user.get(f) != original.get(f):
                    restored_mismatches[f] = {"expected": original.get(f), "got": final_user.get(f)}

        if restored_mismatches:
            _attach_json("Restored mismatches (best-effort)", restored_mismatches)
            assert not restored_mismatches, f"Some fields were not restored: {restored_mismatches}"
