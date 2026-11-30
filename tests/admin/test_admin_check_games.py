# tests/api/test_admin_check_games.py

import json

import allure



def _attach_json(name: str, obj):
    allure.attach(
        json.dumps(obj, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


def _assert_non_empty_str(value, field_name: str, ctx: str):
    assert isinstance(value, str) and value.strip(), f"{ctx} {field_name} must be non-empty string, got: {value!r}"


def _assert_nullable_str(value, field_name: str, ctx: str, allow_empty: bool = False):
    if value is None:
        return
    assert isinstance(value, str), f"{ctx} {field_name} must be str or None, got: {value!r}"
    if not allow_empty:
        assert value.strip(), f"{ctx} {field_name} must be non-empty string when present, got: {value!r}"


def _assert_game_item(game: dict, idx: int):
    ctx = f"Game #{idx}:"

    required = [
        "id",
        "title",
        "enabled",
        "identifier",
        "producer",
        "released",
        "searchable",
        "createdAt",
        "updatedAt",
        "providerId",
        "Provider",
    ]
    missing = [k for k in required if k not in game]
    assert not missing, f"{ctx} missing keys: {missing}"

    assert isinstance(game["id"], int), f"{ctx} id must be int, got: {game['id']!r}"
    _assert_non_empty_str(game["title"], "title", ctx)
    assert isinstance(game["enabled"], bool), f"{ctx} enabled must be bool, got: {game['enabled']!r}"
    _assert_non_empty_str(game["identifier"], "identifier", ctx)

    _assert_nullable_str(game.get("producer"), "producer", ctx, allow_empty=False)

    assert isinstance(game["released"], bool), f"{ctx} released must be bool, got: {game['released']!r}"
    assert isinstance(game["searchable"], bool), f"{ctx} searchable must be bool, got: {game['searchable']!r}"
    _assert_non_empty_str(game["createdAt"], "createdAt", ctx)
    _assert_non_empty_str(game["updatedAt"], "updatedAt", ctx)
    assert isinstance(game["providerId"], int), f"{ctx} providerId must be int, got: {game['providerId']!r}"

    provider = game["Provider"]
    assert isinstance(provider, dict), f"{ctx} Provider must be dict, got: {type(provider)}"

    # Provider contract:
    provider_required = ["id", "title", "identifier", "name", "active", "createdAt", "updatedAt"]
    p_missing = [k for k in provider_required if k not in provider]
    assert not p_missing, f"{ctx} Provider missing keys: {p_missing}"

    assert isinstance(provider["id"], int), f"{ctx} Provider.id must be int, got: {provider['id']!r}"
    _assert_non_empty_str(provider["title"], "Provider.title", ctx)
    _assert_non_empty_str(provider["identifier"], "Provider.identifier", ctx)


    _assert_nullable_str(provider.get("name"), "Provider.name", ctx, allow_empty=False)

    assert isinstance(provider["active"], bool), f"{ctx} Provider.active must be bool, got: {provider['active']!r}"


@allure.title("Admin games: list endpoint works (released=true, sortBy=popularity)")
def test_admin_check_games(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin games list smoke check

    Preconditions:
    - Main user has permissions to access admin games endpoint

    Steps:
    1. Login as main user with MFA
    2. GET /admin/games with params:
       - search=""
       - page=0
       - sortBy=popularity
       - released=true
    3. Verify 200 OK and response contract:
       - payload.games is a list (can be empty depending on environment)
       - validate structure for first N games
       - (optional) all returned games have released == True when released=true
    """

    user = user_pair["main"]

    session, headers = main_auth_session

    # 1) Login

    # 2) GET /admin/games
    with allure.step("GET /admin/games (released=true, sortBy=popularity)"):
        params = {
            "search": "",
            "page": 0,
            "sortBy": "popularity",
            "released": "true",
        }
        resp = session.get(f"{api_base_url}/admin/games", params=params, headers=headers)

        allure.attach(resp.url, name="Request URL", attachment_type=allure.attachment_type.TEXT)
        allure.attach(resp.text, name="Admin games response", attachment_type=allure.attachment_type.JSON)

        assert resp.status_code == 200, f"GET /admin/games failed: {resp.status_code} {resp.text}"

        body = resp.json()
        payload = body.get("payload")
        assert isinstance(payload, dict), f"Expected payload dict, got: {type(payload)}"

        games = payload.get("games")
        assert isinstance(games, list), f"Expected payload.games list, got: {type(games)}"

        # 3) Validate contract for first N games (light + stable)
        for idx, game in enumerate(games[:25]):
            assert isinstance(game, dict), f"Game #{idx} is not an object: {game!r}"
            _assert_game_item(game, idx)

            # since released=true filter used
            assert game.get("released") is True, (
                f"Game #{idx} returned with released!=True: {game.get('released')!r}"
            )

        _attach_json(
            "Games summary",
            {
                "returned": len(games),
                "sample_titles": [g.get("title") for g in games[:10]],
                "sample_identifiers": [g.get("identifier") for g in games[:10]],
                "sample_provider_names": [
                    (g.get("Provider") or {}).get("name") for g in games[:10]
                ],
            },
        )
