def get_admin_user_object(session, api_base_url, headers, user_id):
    """
    Loads full admin user object (same as admin panel does),
    so it can be safely modified and PUT back.
    """
    candidates = [
        f"{api_base_url}/admin/user?id={user_id}",
        f"{api_base_url}/admin/user/{user_id}",
    ]

    last_resp = None
    for url in candidates:
        resp = session.get(url, headers=headers)
        last_resp = resp

        if resp.status_code == 200:
            data = resp.json()
            payload = data.get("payload")

            # Possible response shapes:
            # 1) {"payload": {"user": {...}}}
            # 2) {"payload": {...}}
            if isinstance(payload, dict):
                if "user" in payload and isinstance(payload["user"], dict):
                    return payload["user"]
                if "id" in payload:
                    return payload

    raise AssertionError(
        f"Failed to load admin user object. "
        f"Last status={last_resp.status_code}, body={last_resp.text}"
    )


def set_user_xp(session, api_base_url, headers, user_id, xp_value):
    """
    Safely sets user XP via admin API.
    """
    user = get_admin_user_object(session, api_base_url, headers, user_id)
    user["xp"] = str(xp_value)

    payload = {"user": user}

    response = session.put(
        f"{api_base_url}/admin/user",
        json=payload,
        headers=headers
    )

    assert response.status_code == 200, (
        f"Failed to update user XP. Status={response.status_code}, body={response.text}"
    )
    assert response.json()["payload"] is True
