import allure


def finish_all_running_bonuses(
    session,
    api_base_url: str,
    user_id: int,
    headers: dict,
    mfa_totp,
):
    """
    Finishes all user bonuses with status `open` or `active`.

    Preconditions:
    - User is authenticated
    - MFA is available

    Used to ensure clean state before bonus-related tests.
    """

    with allure.step("Fetch user bonuses (precondition)"):
        resp = session.get(
            f"{api_base_url}/api/v1/bonuses?userId={user_id}",
            headers=headers,
        )
        allure.attach(
            resp.text,
            "Bonuses before cleanup",
            allure.attachment_type.JSON,
        )

        assert resp.status_code == 200, (
            f"Failed to fetch bonuses: {resp.status_code} {resp.text}"
        )

        bonuses = (resp.json() or {}).get("data") or []

    running_bonuses = [
        b for b in bonuses if b.get("status") in ("open", "active")
    ]

    if not running_bonuses:
        allure.attach(
            "No open/active bonuses found",
            "Precondition result",
            allure.attachment_type.TEXT,
        )
        return

    for bonus in running_bonuses:
        bonus_id = bonus.get("id")

        with allure.step(f"Finish running bonus id={bonus_id}"):
            payload = {
                "status": "finished",
                "mfaCode": mfa_totp.now(),
            }

            resp = session.patch(
                f"{api_base_url}/api/v1/bonuses/{bonus_id}",
                json=payload,
                headers=headers,
            )

            safe_payload = dict(payload)
            safe_payload["mfaCode"] = "***"

            allure.attach(
                str(safe_payload),
                f"Finish payload for bonus {bonus_id}",
                allure.attachment_type.JSON,
            )
            allure.attach(
                resp.text,
                f"Finish response for bonus {bonus_id} (status {resp.status_code})",
                allure.attachment_type.JSON,
            )

            assert resp.status_code == 200, (
                f"Failed to finish bonus {bonus_id}: "
                f"{resp.status_code} {resp.text}"
            )
