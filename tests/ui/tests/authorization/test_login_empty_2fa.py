from playwright.sync_api import expect
from tests.ui.components.login_popup import LoginPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Login with valid credentials but empty 2FA code")
@allure.description("""
Test case: Login with valid credentials but empty 2FA code

Steps:
1. Open login pop-up
2. Enter valid username and password
3. Click Confirm without entering 2FA code
4. Verify validation error is displayed
""")
def test_login_empty_2fa(page, ui_base_url, user_pair):
    user = user_pair["main"]

    with allure.step("Open login pop-up"):
        page.goto(ui_base_url)

    login = LoginPopup(page)

    with allure.step("Open login form"):
        login.open_login_form()

    with allure.step("Login with valid credentials"):
        login.login(user["name"], user["password"])

    with allure.step("Confirm without entering 2FA code"):
        login.confirm()

    with allure.step("Check validation error 'Code is a required field'"):
        expect(login.error_required_code).to_be_visible()