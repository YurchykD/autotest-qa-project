from dotenv import load_dotenv
load_dotenv()
from pathlib import Path
import os
import pytest
import pyotp
import requests
import allure
from playwright.sync_api import expect

from tests.helpers.auth import login_with_mfa, get_mfa_code
from tests.ui.components.login_popup import LoginPopup
from tests.ui.components.header import Header
from tests.helpers.common import default_headers


ENV_CHOICES = ("testing", "staging", "production")
SITE_CHOICES = ("site_a", "site_b")
PROJECT_ROOT = Path(__file__).resolve().parent
AUTH_STATE_PATH = PROJECT_ROOT / ".playwright" / ".auth" / "auth_state.json"

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()

    if rep.when == "call" and rep.failed:
        page = item.funcargs.get("page")
        if page:
            allure.attach(
                page.screenshot(),
                name="screenshot_on_failure",
                attachment_type=allure.attachment_type.PNG
            )

def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default=os.getenv("TEST_ENV", "testing"),
        choices=ENV_CHOICES,
        help="Choose environment: testing, staging, production",
    )
    parser.addoption(
        "--site",
        action="store",
        default=os.getenv("SITE", "site_a"),
        choices=SITE_CHOICES,
        help="Choose site: site_a, site_b",
    )


def _require(name: str) -> str:
    val = os.getenv(name)
    if val is None or val == "":
        raise RuntimeError(
            f"Missing required env var: {name}. "
            f"Set it in .env locally or GitHub Secrets in CI."
        )
    return val


def _get_site_or_env_value(site: str, env: str, suffix: str) -> str:
    site_key = f"{_site_env_prefix(site, env)}_{suffix}"
    env_key = f"{_env_prefix(env)}_{suffix}"
    return os.getenv(site_key) or _require(env_key)


def _env_prefix(env: str) -> str:
    return env.upper()


def _site_prefix(site: str) -> str:
    return site.upper()


def _site_env_prefix(site: str, env: str) -> str:
    return f"{_site_prefix(site)}_{_env_prefix(env)}"


@pytest.fixture(scope="session")
def selected_env(request):
    return request.config.getoption("--env").lower()


@pytest.fixture(scope="session")
def selected_site(request):
    return request.config.getoption("--site").lower()


@pytest.fixture(scope="session")
def api_base_url(request):
    env = request.config.getoption("--env").lower()
    site = request.config.getoption("--site").lower()
    prefix = _site_env_prefix(site, env)
    return _require(f"{prefix}_API_BASE_URL")


@pytest.fixture(scope="session")
def ui_base_url(request):
    env = request.config.getoption("--env").lower()
    site = request.config.getoption("--site").lower()
    prefix = _site_env_prefix(site, env)
    return _require(f"{prefix}_UI_BASE_URL")


@pytest.fixture(scope="session")
def user_pair(request):
    env = request.config.getoption("--env").lower()
    site = request.config.getoption("--site").lower()

    data = {
        "main": {
            "email": _get_site_or_env_value(site, env, "MAIN_EMAIL"),
            "password": _get_site_or_env_value(site, env, "MAIN_PASSWORD"),
            "name": _get_site_or_env_value(site, env, "MAIN_NAME"),
            "userId": int(_get_site_or_env_value(site, env, "MAIN_USER_ID")),
            "code": os.getenv(
                f"{_site_env_prefix(site, env)}_MAIN_CODE",
                os.getenv(f"{_env_prefix(env)}_MAIN_CODE", ""),
            ),
        },
        "target": {
            "email": _get_site_or_env_value(site, env, "TARGET_EMAIL"),
            "password": _get_site_or_env_value(site, env, "TARGET_PASSWORD"),
            "name": _get_site_or_env_value(site, env, "TARGET_NAME"),
            "userId": int(_get_site_or_env_value(site, env, "TARGET_USER_ID")),
        },
        "deposit_address": _get_site_or_env_value(site, env, "DEPOSIT_ADDRESS"),
    }

    return data


@pytest.fixture(scope="session")
def mfa_totp(request):
    env = request.config.getoption("--env").lower()

    key_map = {
        "testing": "MFA_TOTP_SECRET_TESTING",
        "staging": "MFA_TOTP_SECRET_STAGING",
        "production": "MFA_TOTP_SECRET_PRODUCTION",
    }

    env_key = key_map.get(env)
    if not env_key:
        raise RuntimeError(f"Unknown env '{env}'. Use: testing, staging, production")

    secret = os.getenv(env_key)
    if not secret:
        raise RuntimeError(f"{env_key} is not set (TOTP secret for {env})")

    return pyotp.TOTP(secret)


@pytest.fixture(scope="session")
def main_auth_headers(api_base_url, user_pair, mfa_totp):
    session = requests.Session()
    headers = default_headers()
    main_user = user_pair["main"]

    login_with_mfa(
        session=session,
        api_base_url=api_base_url,
        email=main_user["email"],
        password=main_user["password"],
        mfa_totp=mfa_totp,
        headers=headers,
    )

    return dict(headers)


@pytest.fixture(scope="function")
def main_auth_session(main_auth_headers):
    return requests.Session(), dict(main_auth_headers)

@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "no_viewport": True,
    }

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    return {
        **browser_type_launch_args,
        "args": [
            *browser_type_launch_args.get("args", []),
            "--start-maximized",
            "--window-size=1920,1080",
        ],
    }

@pytest.fixture(scope="session")
def auth_state(browser, ui_base_url, user_pair, mfa_totp):
    page = browser.new_page()
    user = user_pair["main"]

    page.goto(ui_base_url)

    login = LoginPopup(page)
    login.open_login_form()
    login.login(user["email"], user["password"])

    code = get_mfa_code(mfa_totp)
    login.submit_2fa(code)

    expect(Header(page).profile_menu_btn).to_be_visible()

    AUTH_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    page.context.storage_state(path=str(AUTH_STATE_PATH))

    page.close()

    return str(AUTH_STATE_PATH)


@pytest.fixture(scope="function")
def logged_in_page(browser, auth_state):
    context = browser.new_context(storage_state=auth_state)
    page = context.new_page()

    yield page

    context.close()
