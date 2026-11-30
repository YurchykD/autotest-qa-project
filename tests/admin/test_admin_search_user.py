# tests/api/test_admin_search_user.py

import json

import pytest
import allure


@pytest.mark.smoke
def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _assert_str_or_none(v, field: str):
    assert (v is None) or isinstance(v, str), f"{field} must be str|null, got {type(v)}"


def _assert_bool(v, field: str):
    assert isinstance(v, bool), f"{field} must be bool, got {type(v)}"


def _assert_int(v, field: str):
    assert isinstance(v, int), f"{field} must be int, got {type(v)}"


def _assert_non_empty_str(v, field: str):
    assert isinstance(v, str) and v.strip(), f"{field} must be non-empty str, got {v!r}"


def _assert_wallet_item(w: dict, idx: int):
    assert isinstance(w, dict), f"wallet[{idx}] must be dict, got {type(w)}"
    for k in ["id", "balance", "unit", "createdAt", "updatedAt", "userId"]:
        assert k in w, f"wallet[{idx}] missing key: {k}"

    _assert_int(w["id"], f"wallet[{idx}].id")
    assert isinstance(w["balance"], (int, float)), f"wallet[{idx}].balance must be number, got {type(w['balance'])}"
    _assert_non_empty_str(w["unit"], f"wallet[{idx}].unit")
    _assert_non_empty_str(w["createdAt"], f"wallet[{idx}].createdAt")
    _assert_non_empty_str(w["updatedAt"], f"wallet[{idx}].updatedAt")
    _assert_int(w["userId"], f"wallet[{idx}].userId")


def _assert_user_list_item(u: dict):
    """
    Light + stable checks for /admin/users search results item.
    """
    assert isinstance(u, dict), f"user list item must be dict, got {type(u)}"

    # minimal keys that should exist
    for k in ["id", "email", "name", "role", "xp", "rank", "currency", "createdAt", "updatedAt", "wallets"]:
        assert k in u, f"user list item missing key: {k}"

    _assert_int(u["id"], "id")
    _assert_non_empty_str(u["email"], "email")
    _assert_non_empty_str(u["name"], "name")
    _assert_non_empty_str(u["role"], "role")

    # values often returned as strings
    assert isinstance(u["xp"], str), f"xp must be str, got {type(u['xp'])}"
    _assert_non_empty_str(u["rank"], "rank")
    _assert_non_empty_str(u["currency"], "currency")
    _assert_non_empty_str(u["createdAt"], "createdAt")
    _assert_non_empty_str(u["updatedAt"], "updatedAt")

    # booleans
    if "mfaEnabled" in u:
        _assert_bool(u["mfaEnabled"], "mfaEnabled")
    if "muted" in u:
        _assert_bool(u["muted"], "muted")
    if "locked" in u:
        _assert_bool(u["locked"], "locked")

    # nullable fields
    if "steam" in u:
        _assert_str_or_none(u["steam"], "steam")
    if "google" in u:
        _assert_str_or_none(u["google"], "google")

    wallets = u["wallets"]
    assert isinstance(wallets, list), f"wallets must be list, got {type(wallets)}"
    for i, w in enumerate(wallets[:10]):
        _assert_wallet_item(w, i)


def _assert_address_item(a: dict, idx: int):
    assert isinstance(a, dict), f"addresses[{idx}] must be dict"
    for k in ["id", "address", "kind"]:
        assert k in a, f"addresses[{idx}] missing key: {k}"
    _assert_int(a["id"], f"addresses[{idx}].id")
    _assert_non_empty_str(a["address"], f"addresses[{idx}].address")
    _assert_non_empty_str(a["kind"], f"addresses[{idx}].kind")


def _assert_user_detail_payload(p: dict):
    """
    Light + stable checks for /admin/user/{id} payload.
    """
    assert isinstance(p, dict), f"detail payload must be dict, got {type(p)}"

    for k in ["id", "email", "name", "role", "xp", "rank", "currency", "createdAt", "updatedAt"]:
        assert k in p, f"detail payload missing key: {k}"

    _assert_int(p["id"], "id")
    _assert_non_empty_str(p["email"], "email")
    _assert_non_empty_str(p["name"], "name")
    _assert_non_empty_str(p["role"], "role")
    assert isinstance(p["xp"], str), f"xp must be str, got {type(p['xp'])}"
    _assert_non_empty_str(p["rank"], "rank")
    _assert_non_empty_str(p["currency"], "currency")
    _assert_non_empty_str(p["createdAt"], "createdAt")
    _assert_non_empty_str(p["updatedAt"], "updatedAt")

    # optional but present in your example
    if "addresses" in p:
        assert isinstance(p["addresses"], list), f"addresses must be list, got {type(p['addresses'])}"
        for i, a in enumerate(p["addresses"][:15]):
            _assert_address_item(a, i)

    if "labels" in p:
        assert isinstance(p["labels"], list), f"labels must be list, got {type(p['labels'])}"

    # userMetaData contract
    if "userMetaData" in p:
        md = p["userMetaData"]
        assert isinstance(md, dict), f"userMetaData must be dict, got {type(md)}"
        for k in ["userId", "banned"]:
            assert k in md, f"userMetaData missing key: {k}"
        _assert_int(md["userId"], "userMetaData.userId")
        _assert_bool(md["banned"], "userMetaData.banned")


@allure.title("Admin users: search by id + open user page")
def test_admin_search_user(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Steps:
    1) Login as main user with MFA
    2) GET /admin/users?search=<main.userId>&searchType=id
       - verify 200
       - payload is list
       - list contains user with id == <main.userId>
    3) GET /admin/user/<main.userId>
       - verify 200
       - payload is dict and id matches
       - verify light contract

    Notes:
    - userId differs per env, provided by conftest.py
    """

    main_user = user_pair["main"]
    user_id = main_user["userId"]

    session, headers = main_auth_session

    # 1) Login

    # 2) Search user in admin by id
    with allure.step(f"GET /admin/users search by id={user_id}"):
        params = {"search": str(user_id), "searchType": "id"}
        resp = session.get(f"{api_base_url}/admin/users", params=params, headers=headers)

        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "Admin users search response", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"GET /admin/users failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, list), f"Expected payload list, got {type(payload)}"

        # light validation for first few items (if any)
        for item in payload[:5]:
            _assert_user_list_item(item)

        # find expected user
        found = [u for u in payload if isinstance(u, dict) and u.get("id") == user_id]
        assert found, f"User with id={user_id} not found in search results"

        user_row = found[0]
        _attach_json("Matched user row (from search)", user_row)

        # If conftest has stable fields - verify them
        if main_user.get("email"):
            assert user_row.get("email") == main_user["email"], (
                f"Email mismatch: expected {main_user['email']}, got {user_row.get('email')}"
            )
        if main_user.get("name"):
            assert user_row.get("name") == main_user["name"], (
                f"Name mismatch: expected {main_user['name']}, got {user_row.get('name')}"
            )

    # 3) Open user page
    with allure.step(f"GET /admin/user/{user_id}"):
        resp = session.get(f"{api_base_url}/admin/user/{user_id}", headers=headers)

        allure.attach(resp.url, "Request URL", allure.attachment_type.TEXT)
        allure.attach(resp.text, "Admin user detail response", allure.attachment_type.JSON)

        assert resp.status_code == 200, f"GET /admin/user/{user_id} failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, dict), f"Expected payload dict, got {type(payload)}"

        _assert_user_detail_payload(payload)
        assert payload.get("id") == user_id, f"Detail id mismatch: expected {user_id}, got {payload.get('id')}"

        # Verify again stable fields (if provided)
        if main_user.get("email"):
            assert payload.get("email") == main_user["email"], (
                f"Detail email mismatch: expected {main_user['email']}, got {payload.get('email')}"
            )
        if main_user.get("name"):
            assert payload.get("name") == main_user["name"], (
                f"Detail name mismatch: expected {main_user['name']}, got {payload.get('name')}"
            )

        _attach_json(
            "Admin user detail summary",
            {
                "id": payload.get("id"),
                "email": payload.get("email"),
                "name": payload.get("name"),
                "role": payload.get("role"),
                "rank": payload.get("rank"),
                "currency": payload.get("currency"),
                "wallets_count": len(payload.get("wallets", [])) if isinstance(payload.get("wallets"), list) else None,
                "addresses_count": len(payload.get("addresses", [])) if isinstance(payload.get("addresses"), list) else None,
            },
        )
