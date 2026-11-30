from tests.helpers.auth import get_mfa_code
from tests.ui.components.login_popup import LoginPopup
from playwright.sync_api import expect
import allure
import pytest
from tests.ui.components.header import Header

@pytest.mark.smoke
@allure.title("Login with valid credentials and 2FA code")
@allure.description("""
Test case: Login with valid credentials and 2FA code

Steps:
1. Open login pop-up
2. Enter valid username and password
3. Enter 2fa code
4. Click Confirm 2FA code button
5. Verify user is logged in
""")
def test_login_with_2fa(page, ui_base_url, user_pair, mfa_totp):
    user = user_pair["main"]
    header = Header(page)
    login = LoginPopup(page)

    with allure.step("Open home page"):
        page.goto(ui_base_url)

    with allure.step("Open login pop-up"):
        login.open_login_form()

    with allure.step("Enter valid username and password"):
        login.login(user["email"], user["password"])

    with allure.step("Enter 2fa code"):
        code = get_mfa_code(mfa_totp)

    with allure.step("Click Confirm 2FA code button"):
        login.submit_2fa(code)

    with allure.step("Verify user is logged in"):
        expect(header.profile_menu_btn).to_be_visible()